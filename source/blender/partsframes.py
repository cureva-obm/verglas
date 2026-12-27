"""Кадры сцены «часы разбираются»: EXR с прозрачностью -> фон раздела, свечение, цвет -> WebP; между кадрами половинные шаги по оптическому потоку.
python partsframes.py d|m [качество]  -> site/frames/parts-<cam>/pNN.webp и js/parts.json (+ точки подписей)"""
import os as _os; _R=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
import sys,os,glob,io; os.chdir(_R); sys.path.insert(0,'blender'); import json,cv2,numpy as np,comp,OpenEXR
from concurrent.futures import ThreadPoolExecutor
cam=sys.argv[1]; Q=int(sys.argv[2]) if len(sys.argv)>2 else 84; N=100; D=os.environ.get('D','renders/explode'); O=f'site/frames/parts-{cam}'; os.makedirs(O,exist_ok=True); cv2.setNumThreads(1); have=[f for f in range(N) if os.path.exists(f'{D}/x{cam}{f:03d}.exr')]; print(cam,'готово',len(have),'из',N)
def load(f): c=OpenEXR.File(f'{D}/x{cam}'+(f if isinstance(f,str) else f'{f:03d}')+'.exr',separate_channels=True).parts[0].channels; g=lambda k:next(v.pixels for n,v in c.items() if n.split('.')[-1]==k).astype(np.float32); return np.stack([g(k) for k in 'RGBA'],-1)
def bg(h,w):   # тёмная вода с мягким светом за часами
    yy,xx=np.mgrid[0:h,0:w].astype(np.float32); r=np.hypot((xx/w-.54)/.60,(yy/h-.50)/.66) if w>h else np.hypot((xx/w-.5)/.95,(yy/h-.46)/.52); t=np.clip(1-r,0,1)**1.7; return np.array([.0046,.0074,.0096],np.float32)+t[...,None]*np.array([.013,.044,.058],np.float32)
def shot(f): x=load(f); h,w=x.shape[:2]; return comp.grade(comp.bloom(x[...,:3]+bg(h,w)*(1-x[...,3:]),.085),1.0,contrast=1.12,sat=1.05,vig=0,grain=.004,seed=int(str(f)[:3]))[...,::-1]
with ThreadPoolExecutor(3) as ex: R=dict(zip(have,ex.map(shot,have)))
enc=lambda im: cv2.imencode('.webp',im,[cv2.IMWRITE_WEBP_QUALITY,Q])[1].tobytes()
def warp(im,fl,t): h,w=im.shape[:2]; yy,xx=np.mgrid[0:h,0:w].astype(np.float32); return cv2.remap(im,xx-fl[...,0]*t,yy-fl[...,1]*t,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
def mid(a):    # половина шага там, где соседние кадры готовы и поток надёжен
    b=a+1; p=f'{D}/x{cam}{a:03d}h.exr'
    if os.path.exists(p): return enc(shot(f'{a:03d}h'))
    if b not in R: return None
    A,B=R[a],R[b]; ga,gb=[cv2.cvtColor(q,cv2.COLOR_BGR2GRAY) for q in (A,B)]; F=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); x,y=warp(A,F.calc(ga,gb,None),.5),warp(B,F.calc(gb,ga,None),.5); bad=(np.abs(cv2.GaussianBlur(x-y,(0,0),1.2)).max(-1)>40).mean()*100
    return None if bad>1.2 else enc(np.uint8(np.clip((x+y)/2,0,255)+.5))
with ThreadPoolExecutor(3) as ex: E=dict(zip(have,ex.map(lambda f:enc(R[f]),have))); half=len(have)==N; H=dict(zip(have,ex.map(mid,have))) if half else {}
nomid=[a for a in have[:-1] if half and H.get(a) is None]; [E.__setitem__(a+.5,h) for a,h in H.items() if h]
co=[f for f in have if f%8==0 or f==have[-1]]; order=co+[f for f in have if f not in co]; P=[]
def put(fs,x=0):
    for q in range(0,len(fs),10): g=fs[q:q+10]; P.append(dict(f=g,s=[len(E[f]) for f in g],**({'x':1} if x else {})))
put(co); lead=len(P); put(order[len(co):]); put([f for f in sorted(E) if f%1],1)
for q in glob.glob(O+'/*.webp'): os.remove(q)
for i,p in enumerate(P): open(f'{O}/p{i:02d}.webp','wb').write(b''.join(E[f] for f in p['f']))
open(f'{O}/open.webp','wb').write(E[min(have,key=lambda f:abs(f-66))]); open(f'{O}/back.webp','wb').write(E[have[-1]])
h,w=R[have[0]].shape[:2]; J='site/js/parts.json'; G=json.load(open(J)) if os.path.exists(J) else {}; L=json.load(open(f'renders/explode/labels_{cam}.json')); G.update(n=N,intro=-1); G[cam]=dict(w=w,h=h,miss=[f for f in range(N) if f not in have],packs=P,lead=lead,labels={k:[[round(L[f][k][0],4),round(L[f][k][1],4)] for f in range(N)] for k in L[0]},**({'sub':[[0,N-1,2]]} if half else {})); json.dump(G,open(J,'w'),separators=(',',':'))
c=R[have[0]]; print('углы',[tuple(int(v) for v in c[y,x][::-1]) for y,x in ((4,4),(4,-4),(-4,4),(-4,-4))],'без половин',nomid,'МБ %.1f'%(sum(map(len,E.values()))/1e6),'пакетов',len(P))
