"""Сборка: EXR -> мастер-кадры PNG (renders/master/<cam>) -> кадры сайта WebP. Недостающие кадры досчитываются по оптическому потоку,
но только там, где поток надёжен (gate): остальные на сайт не попадают, плеер переходит между настоящими кадрами. Список пропусков пишется в site/js/film.json.
python assemble.py d|m [качество]"""
import os as _os; _R=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
import sys,os,glob; os.chdir(_R); sys.path.insert(0,'blender'); import json,cv2,numpy as np,comp,timeline as T
cam=sys.argv[1]; Q=int(sys.argv[2]) if len(sys.argv)>2 else 80; R='renders/final'; MA=f'renders/master/{cam}'; WE=f'renders/web/{cam}'; os.makedirs(MA,exist_ok=True); os.makedirs(WE,exist_ok=True); cv2.setNumThreads(2)
src=lambda f:[p for p in (f'{R}/{q}{cam}{f:03d}.exr' for q in ('a' if f<148 else 'u' if f>154 else 'au')) if os.path.exists(p)]
def ready(f):   # в зоне перехода нужны оба слоя
    s=src(f); return len(s)>=(2 if 148<=f<=154 else 1)
def put(f,im): cv2.imwrite(f'{WE}/{f:03d}.webp',im,[cv2.IMWRITE_WEBP_QUALITY,Q])
n=0; new=set()
for f in range(T.N):
    m=f'{MA}/{f:03d}.png'
    if ready(f) and (not os.path.exists(m) or os.path.getmtime(m)<max(map(os.path.getmtime,src(f)))): im=comp.frame(R,cam,f)[...,::-1]; cv2.imwrite(m,im,[cv2.IMWRITE_PNG_COMPRESSION,3]); put(f,im); new.add(f); n+=1
have=[f for f in range(T.N) if os.path.exists(f'{MA}/{f:03d}.png')]; HS=set(have); mark=f'{MA}/interp.txt'; done=dict(l.split() for l in open(mark)) if os.path.exists(mark) else {}
flow=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
def warp(im,fl,t):
    h,w=im.shape[:2]; yy,xx=np.mgrid[0:h,0:w].astype(np.float32); return cv2.remap(im,xx-fl[...,0]*t,yy-fl[...,1]*t,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
def mid(a,b,t):
    g=[cv2.cvtColor(x,cv2.COLOR_BGR2GRAY) for x in (a,b)]; F=flow.calc(g[0],g[1],None); B=flow.calc(g[1],g[0],None); return np.uint8(np.clip(warp(a,F,t)*(1-t)+warp(b,B,1-t)*t,0,255)+.5)
def gate(a,b):   # доля пикселей, где встречные прогнозы середины расходятся, %
    a,b=[cv2.GaussianBlur(cv2.resize(x,(480,int(480*x.shape[0]/x.shape[1])),interpolation=cv2.INTER_AREA),(0,0),.8) for x in (a,b)]; g=[cv2.cvtColor(x,cv2.COLOR_BGR2GRAY) for x in (a,b)]; fl=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_FAST)
    return float((np.abs(warp(a,fl.calc(g[0],g[1],None),.5)-warp(b,fl.calc(g[1],g[0],None),.5)).max(-1)>38).mean()*100)
k=0; O={}; BAD=[]
if len(have)>1:
    for f in range(have[0],have[-1]):
        if f in HS: continue
        a=max(x for x in have if x<f); b=min(x for x in have if x>f); key=f'{a}-{b}'
        if b-a>4: continue
        was=done.get(str(f)); fresh=a not in new and b not in new
        if fresh and was=='x'+key: O[str(f)]=was; BAD.append(f); continue
        if fresh and was==key and os.path.exists(f'{WE}/{f:03d}.webp'): O[str(f)]=key; continue
        A,B=cv2.imread(f'{MA}/{a:03d}.png'),cv2.imread(f'{MA}/{b:03d}.png')
        if gate(A,B)>3.5: O[str(f)]='x'+key; BAD.append(f); continue
        O[str(f)]=key; put(f,mid(A,B,(f-a)/(b-a))); k+=1
open(mark,'w').write('\n'.join(f'{a} {b}' for a,b in O.items()))
ok=HS|{int(f) for f,v in O.items() if v[0]!='x'}; miss=[f for f in range(T.N) if f not in ok]
for f in miss:
    if os.path.exists(f'{WE}/{f:03d}.webp'): os.remove(f'{WE}/{f:03d}.webp')
P='site/js/film.json'; import filmjson; filmjson.patch(lambda J: J[cam].update(miss=miss))
print(cam,'пропусков',len(miss),'из них ждут рендера',BAD); print(cam,'рендер',len(have),'новых',n,'досчитано',k,'размер МБ %.1f'%(sum(os.path.getsize(p) for p in glob.glob(WE+'/*.webp'))/1e6))
