"""Геометрия разлома: Вороной со сгущением к точке удара, зазубренные стыкующиеся края. -> cache/pieces.npz"""
import numpy as np
from scipy.spatial import Voronoi
rng=np.random.default_rng(11); TH=.25; R_ACT=3.05; R_ALL=15.
def hashn(p,s):
    return np.sin(p[...,0]*127.1*.11+p[...,1]*311.7*.09+p[...,2]*74.7*.13+s*19.19)
def noise(p,f,s=0):   # гладкий псевдошум суммой синусов: одинаков на общих гранях
    v=0;a=1
    for k in range(5):
        c,q=np.cos(k*1.9+s),np.sin(k*1.9+s); x=p[...,0]*c+p[...,1]*q; y=-p[...,0]*q+p[...,1]*c
        v=v+a*(np.sin(x*f+1.7*np.sin(y*f*.7+s+k)+p[...,2]*f*.9)*np.cos(y*f*1.13+1.3*np.sin(x*f*.6+k*2.1)+p[...,2]*f*.6)); f*=1.9; a*=.55
    return v/2
pts=[]
for r,n,jr in ((.0,1,0),(.30,8,.10),(.62,15,.14),(1.02,24,.17),(1.48,31,.20),(2.02,36,.24),(2.70,38,.30),(3.55,34,.38),(4.7,30,.55),(6.4,28,.8),(8.8,26,1.1),(11.8,25,1.4),(15.5,24,1.6)):
    p0=rng.uniform(0,6.28)
    for k in range(n): t=p0+2*np.pi*(k+rng.uniform(-.36,.36))/n; q=r+rng.uniform(-jr,jr)*1.25; pts.append((q*np.cos(t),q*np.sin(t)))
pts=np.array(pts)
V=Voronoi(np.vstack([pts,[[60,0],[-60,0],[0,60],[0,-60]]])); out=[]; cen=[]; act=[]
for i in range(len(pts)):
    reg=V.regions[V.point_region[i]]
    if -1 in reg or not reg: continue
    P=V.vertices[reg]; c0=P.mean(0); P=P[np.argsort(np.arctan2(*(P-c0).T[::-1]))]
    if np.hypot(*c0)>R_ALL or np.abs(P).max()>22: continue
    seg=.055+.03*np.hypot(*c0) if np.hypot(*c0)<4 else .30; loop=[]
    for A,B in zip(P,np.roll(P,-1,0)):
        n=max(1,int(np.hypot(*(B-A))/seg)); loop+= [A+(B-A)*t/n for t in range(n)]
    L=np.array(loop); top0=None; Z=[0,-.014,-.07,-.13,-.19,-TH+.016,-TH]; rings=[]
    amp=.030+.012*min(np.hypot(*c0),6); fr=4.2/(1+.12*np.hypot(*c0))
    for j,z in enumerate(Z):
        q=np.c_[L,np.full(len(L),z*1.6)]; d=np.c_[noise(q,fr,1),noise(q,fr,4)]*amp; X=L+d; top0=X.copy() if j==0 else top0; X=X+(c0-X)*(.012 if j in (0,len(Z)-1) else .002)/max(np.hypot(*(L-c0).T).mean(),.05); rings.append(np.c_[X,np.full(len(L),z)+(0 if j==0 else noise(q*[1,1,0],3,8)*.02*(j==len(Z)-1))])
    W=np.vstack(rings); c=np.r_[W[:,:2].mean(0),-TH/2]; out.append((W-c,len(L),len(Z),top0-c[:2])); cen.append(c); act.append(np.hypot(*c[:2])<R_ACT)
np.savez('cache/pieces.npz',n=len(out),cen=np.array(cen),act=np.array(act),**{f'v{i}':o[0] for i,o in enumerate(out)},**{f't{i}':o[3] for i,o in enumerate(out)},m=np.array([(o[1],o[2]) for o in out])); print('осколков',len(out),'подвижных',sum(act))
