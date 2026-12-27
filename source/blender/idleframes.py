"""Парение у первого экрана: рендеры области вокруг часов -> вклейки поверх кадра INTRO, закольцованные.
python idleframes.py d|m [качество]   -> renders/web/<cam>/iNNN.webp (вклейки), mist.webp (где лежит туман), sil.webp (силуэты часов), idle в site/js/film.json"""
import os as _os; _R=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
import sys,os,glob; os.chdir(_R); sys.path.insert(0,'blender'); import json,cv2,numpy as np,comp,timeline as T
from PIL import Image
from concurrent.futures import ThreadPoolExecutor
cam=sys.argv[1]; Q=int(sys.argv[2]) if len(sys.argv)>2 and sys.argv[2].isdigit() else 82; K=3; N=T.IDLE_N; HQ='--hq' in sys.argv; D='renders/idle2' if HQ else 'renders/idle'; W=f'renders/web/{cam}q' if HQ else f'renders/web/{cam}'; FD='renders/hq' if HQ else 'renders/final'; os.makedirs(W,exist_ok=True); cv2.setNumThreads(1)   # --hq: тот же круг в 2560x1440
CB=dict(d=(.500,.835,.050,.835),m=(.235,.755,.135,.550))[cam]   # x0,x1,y0,y1 области рендера
base,P0=comp.load(f'{FD}/a{cam}{T.INTRO:03d}.exr'); J=json.load(open(f'renders/final/a{cam}{T.INTRO:03d}.json')); _p=f'{D}/p{cam}000.exr'; assert os.path.exists(_p) or '--part' in sys.argv; plate,PP=comp.load(_p) if os.path.exists(_p) else (base,P0); h,w=base.shape[:2]; eye=np.array(J['cam']['loc'],np.float32)
def sil(P,grow,soft): m=((np.linalg.norm(P-eye,axis=-1)<14)&(np.abs(P).sum(-1)>1e-6)).astype(np.float32); m=cv2.dilate(m,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*grow+1,)*2)) if grow else m; return cv2.GaussianBlur(m,(0,0),soft)
s=max(w,h)/1600; MG=round(70*s); FE=round(44*s); b=sil(P0,int(16*s),4*s)[...,None]; bg=base*(1-b)+plate*b   # чистый фон: кадр фильма, под часами рендер без часов
x0,x1,y0,y1=int(CB[0]*w)+2,int(CB[1]*w)-2,int(CB[2]*h)+2,int(CB[3]*h)-2; box=np.zeros((h,w),np.float32); box[y0+8:y1-8,x0+8:x1-8]=1; box=cv2.GaussianBlur(box,(0,0),3)
X0,X1,Y0,Y1=max(0,x0-MG)//2*2,min(w,x1+MG)//2*2,max(0,y0-MG)//2*2,min(h,y1+MG)//2*2
f=np.ones((Y1-Y0,X1-X0),np.float32); r=lambda n,a,b:np.clip(np.minimum((np.arange(n)+.5)/FE if a else 9,(n-np.arange(n)-.5)/FE if b else 9),0,1); fx=r(X1-X0,X0>0,X1<w); fy=r(Y1-Y0,Y0>0,Y1<h); f=(fx*fx*(3-2*fx))[None]*(fy*fy*(3-2*fy))[:,None]; AL=np.uint8(f*255+.5)
def real(i):
    c,P=comp.load(f'{D}/i{cam}{i:03d}.exr'); m=(sil(P,int(11*s),3*s)*box)[...,None]; im=comp.finish(bg*(1-m)+c*m,P,J)[Y0:Y1,X0:X1,::-1]; return im,sil(P,1,1.2*s)[Y0:Y1,X0:X1]
have=[i for i in range(N) if os.path.exists(f'{D}/i{cam}{i:03d}.exr')]; assert len(have)==N or '--part' in sys.argv,f'готово {len(have)} из {N}'
with ThreadPoolExecutor(3) as ex: R=dict(zip(have,ex.map(real,have)))
ref=comp.finish(base,P0,J)[Y0:Y1,X0:X1,::-1]; e=np.abs(R[0][0].astype(int)-ref).mean(-1); print('стык с кадром фильма: среднее %.2f, по краю %.2f'%(e.mean(),np.concatenate([e[:44].ravel(),e[-44:].ravel(),e[:,:44].ravel(),e[:,-44:].ravel()]).mean()))
def warp(im,fl,t): hh,ww=im.shape[:2]; yy,xx=np.mgrid[0:hh,0:ww].astype(np.float32); return cv2.remap(im,xx-fl[...,0]*t,yy-fl[...,1]*t,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
# чистый фон под часами: среднее по всем позам там, где часов нет (вместе с их мягким свечением), остальное из рендера без часов
clean=comp.finish(bg,P0,J)[Y0:Y1,X0:X1,::-1].astype(np.float32); acc=clean*.02; wt=np.full(clean.shape[:2],.02,np.float32)
for i in have: q=1-cv2.GaussianBlur(cv2.dilate((R[i][1]>.02).astype(np.float32),np.ones((9,9))),(0,0),4); acc+=R[i][0]*q[...,None]; wt+=q
back=np.uint8(np.clip(acc/wt[...,None],0,255)+.5); Image.fromarray(np.dstack([back[...,::-1],AL])).save(f'{W}/back.webp',quality=88,method=5)
def alpha_of(i):   # часы непрозрачны с запасом 4 px, дальше свечение плавно уходит в фон
    d=cv2.distanceTransform(np.uint8(R[i][1]<.05),cv2.DIST_L2,5)/s; t=np.clip(1-(d-4)/44,0,1); return cv2.GaussianBlur(t*t*(3-2*t),(0,0),1.5)*f
def save(n,im,a): Image.fromarray(np.dstack([im[...,::-1],np.uint8(np.clip(a,0,1)*255+.5)])).save(f'{W}/i{n:03d}.webp',quality=Q,alpha_quality=70,method=4)
for q in glob.glob(W+'/i[0-9]*.webp'): os.remove(q)
AA={i:alpha_of(i) for i in have}
def seg(i):
    save(i*K,R[i][0],AA[i]); j=(i+1)%N
    if j not in R: return
    A,B=R[i][0],R[j][0]; F=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); ga,gb=[cv2.cvtColor(q,cv2.COLOR_BGR2GRAY) for q in (A,B)]; u,v=F.calc(ga,gb,None),F.calc(gb,ga,None)
    for k in range(1,K): t=k/K; save(i*K+k,np.uint8(np.clip(warp(A,u,t)*(1-t)+warp(B,v,1-t)*t,0,255)+.5),AA[i]*(1-t)+AA[j]*t)
with ThreadPoolExecutor(3) as ex: list(ex.map(seg,have))
if HQ:   # туман и силуэты уже есть от обычного круга; вклейки сразу пакуем: сначала настоящие кадры, потом доли
    import shutil; S=f'site/frames/{cam}q'; os.makedirs(S,exist_ok=True); [os.remove(q) for q in glob.glob(S+'/i*.webp')]; L=[i for i in range(0,N*K,K)]+[i for i in range(N*K) if i%K]; P=[]
    for a in range(0,len(L),8): g=L[a:a+8]; B=[open(f'{W}/i{i:03d}.webp','rb').read() for i in g]; open(f'{S}/i{len(P):02d}.webp','wb').write(b''.join(B)); P.append(dict(f=g,s=[len(q) for q in B]))
    shutil.copy(f'{W}/back.webp',f'{S}/back.webp'); Z='site/js/film.json'; G=json.load(open(Z)); G[cam]['idleq']=dict(rect=[round(q,5) for q in (X0/w,Y0/h,(X1-X0)/w,(Y1-Y0)/h)],packs=P); json.dump(G,open(Z+'.new','w'),separators=(',',':')); os.replace(Z+'.new',Z); print(cam,'круг 2560: пакетов',len(P),'МБ %.1f'%(sum(sum(p['s']) for p in P)/1e6),'вклейка',X1-X0,Y1-Y0); sys.exit()
# силуэты часов: туман уходит за них.  8x8 плиток, по одной на настоящий кадр
tw,th=round((X1-X0)*.25),round((Y1-Y0)*.25); S=np.zeros((8*th,8*tw),np.float32)
for i in have: S[i//8*th:i//8*th+th,i%8*tw:i%8*tw+tw]=cv2.resize(R[i][1],(tw,th),interpolation=cv2.INTER_AREA)
alpha=lambda a,rgb=(255,255,255): np.dstack([np.full((*a.shape,3),rgb,np.uint8),np.uint8(np.clip(a,0,1)*255+.5)]); cv2.imwrite(f'{W}/sil.webp',alpha(S),[cv2.IMWRITE_WEBP_QUALITY,70])
# где лежит туман: у кромки озера и по низу склонов, гуще вдали; вблизи камеры чисто
d=np.linalg.norm(PP-eye,axis=-1); sky=np.abs(PP).sum(-1)<1e-6; z=np.where(sky,60,np.maximum(PP[...,2],0)); far=np.clip((d-14)/70,0,1); far=far*far*(3-2*far); m=np.where(sky,.0,far*(np.exp(-z/7.)*.85+np.exp(-z/26.)*.35)); m=cv2.GaussianBlur(m.astype(np.float32),(0,0),9*s); mw=480 if w>h else 300; cv2.imwrite(f'{W}/mist.webp',alpha(cv2.resize(m,(mw,round(mw*h/w)),interpolation=cv2.INTER_AREA)),[cv2.IMWRITE_WEBP_QUALITY,80])
Z='site/js/film.json'; G=json.load(open(Z)); G[cam]['idle']=dict(n=N*K,k=K,t=T.IDLE_T,rect=[round(q,5) for q in (X0/w,Y0/h,(X1-X0)/w,(Y1-Y0)/h)],px=[X1-X0,Y1-Y0]); json.dump(G,open(Z+'.new','w'),separators=(',',':')); os.replace(Z+'.new',Z)
sz=[os.path.getsize(q) for q in glob.glob(W+'/i[0-9]*.webp')]; print(cam,'вклеек',len(sz),'МБ %.1f'%(sum(sz)/1e6),'прямоугольник',X0,Y0,X1,Y1)
