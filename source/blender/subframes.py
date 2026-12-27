"""Промежуточные фазы перехода через воду (148..153, шаг 1/4): слои досчитываются по отдельности, линия воды строится заново для каждой фазы.
python subframes.py d|m [качество]   -> renders/web/<cam>/148-1.webp ... 152-3.webp, отметка sub в site/js/film.json"""
import os as _os; _R=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
import sys,os; os.chdir(_R); sys.path.insert(0,'blender'); import json,cv2,numpy as np,comp,timeline as T
cam=sys.argv[1]; Q=int(sys.argv[2]) if len(sys.argv)>2 else 80; R='renders/final'; A,B,N=148,153,4; cv2.setNumThreads(2); flow=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
def layer(q,f): n=f'{R}/{q}{cam}{f:03d}'; c,p=comp.load(n+'.exr'); j=json.load(open(n+'.json')); return comp.finish(c,p,j,comp.load_mist(n+'.exr') if j['mode']!='above' else None),j
def warp(im,fl,t): h,w=im.shape[:2]; yy,xx=np.mgrid[0:h,0:w].astype(np.float32); return cv2.remap(im,xx-fl[...,0]*t,yy-fl[...,1]*t,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
def flows(a,b): g=[cv2.cvtColor(x,cv2.COLOR_RGB2GRAY) for x in (a,b)]; return flow.calc(g[0],g[1],None),flow.calc(g[1],g[0],None)
def lerp(a,b,t):
    if isinstance(a,dict): return {k:lerp(a[k],b[k],t) for k in a}
    if isinstance(a,(int,float)) and not isinstance(a,bool): return a*(1-t)+b*t
    if isinstance(a,list) and a and not isinstance(a[0],str): return [lerp(x,y,t) for x,y in zip(a,b)]
    return a
L={f:(layer('a',f),layer('u',f)) for f in range(A,B+1)}
for f in range(A,B):
    (u0,ju0),(d0,jd0)=L[f]; (u1,ju1),(d1,jd1)=L[f+1]; FU,BU=flows(u0,u1); FD,BD=flows(d0,d1)
    for k in range(1,N):
        t=k/N; mix=lambda a,b,F,G: np.uint8(np.clip(warp(a,F,t)*(1-t)+warp(b,G,1-t)*t,0,255)+.5); ju,jd=lerp(ju0,ju1,t),lerp(jd0,jd1,t); ju['f']=jd['f']=f+t; ju['lens_z']=jd['lens_z']=T.cross_z(f+t)
        cv2.imwrite(f'renders/web/{cam}/{f}-{k}.webp',comp.cross(mix(u0,u1,FU,BU),mix(d0,d1,FD,BD),ju,jd)[...,::-1],[cv2.IMWRITE_WEBP_QUALITY,Q])
P='site/js/film.json'; import filmjson; filmjson.patch(lambda J: J[cam].update(sub=[r for r in J[cam].get('sub',[]) if r[0]!=A]+[[A,B,N]])); print(cam,'фаз',(B-A)*(N-1))
