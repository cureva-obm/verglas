"""Доли кадра для вступления (0..44): камера плывёт медленно, целых кадров мало. Досчитываются по оптическому потоку между настоящими рендерами.
python introframes.py d|m [качество]   -> renders/web/<cam>/000-1.webp ..., отметка sub в site/js/film.json"""
import os as _os; _R=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
import sys,os; os.chdir(_R); import json,cv2,numpy as np
cam=sys.argv[1]; Q=int(sys.argv[2]) if len(sys.argv)>2 else 80; RG=[[0,18,2],[18,44,4]]; MA=f'renders/master/{cam}'; cv2.setNumThreads(2); flow=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); C={}
def warp(im,fl,t): h,w=im.shape[:2]; yy,xx=np.mgrid[0:h,0:w].astype(np.float32); return cv2.remap(im,xx-fl[...,0]*t,yy-fl[...,1]*t,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
def pair(a):
    if a not in C:
        C.clear(); A,B=[cv2.imread(f'{MA}/{f:03d}.png') for f in (a,a+2)]; g=[cv2.cvtColor(x,cv2.COLOR_BGR2GRAY) for x in (A,B)]; C[a]=(A,B,flow.calc(g[0],g[1],None),flow.calc(g[1],g[0],None))
    return C[a]
n=0
for a,b,k in RG:
    for f in range(a,b):
        for q in range(1,k):
            e=f//2*2; A,B,F,G=pair(e); t=(f+q/k-e)/2; cv2.imwrite(f'renders/web/{cam}/{f:03d}-{q}.webp',np.uint8(np.clip(warp(A,F,t)*(1-t)+warp(B,G,1-t)*t,0,255)+.5),[cv2.IMWRITE_WEBP_QUALITY,Q]); n+=1
P='site/js/film.json'; J=json.load(open(P)); J[cam]['sub']=RG+[r for r in J[cam].get('sub',[]) if r[0]>=44]; json.dump(J,open(P,'w'),separators=(',',':')); print(cam,'долей',n,J[cam]['sub'])
