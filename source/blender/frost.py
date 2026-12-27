"""Морозный узор на стекле: рост ледяных дендритов (фазовое поле Кобаяси) от краёв окна.
python frost.py имя ширина высота шаги край(all|bottom) -> cache/frost_<имя>.npz: p (лёд 0..1), born (когда замёрзло, 0..1)"""
import os as _os; _R=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
import sys,os,time; os.chdir(_R); import numpy as np; from numba import njit,prange,set_num_threads
NAME,W,H,STEPS,EDGE=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]),sys.argv[5]; set_num_threads(2)
DX=.03; DT=2.0e-4; TAU=3e-4; EPS=.010; DEL=.040; J=6.; ALPHA=.9; GAM=10.; K=float(sys.argv[6]) if len(sys.argv)>6 else 1.6; AN=.010
@njit(parallel=True,fastmath=True,cache=True)
def run(p,T,ang,born,steps,s0,seed):
    H,W=p.shape; A=np.zeros_like(p); B=np.zeros_like(p); E2=np.zeros_like(p); q=p.copy(); T2=T.copy(); i2=1/(2*DX); ih=1/(DX*DX)
    for s in range(steps):
        for y in prange(1,H-1):
            for x in range(1,W-1):
                gx=(p[y,x+1]-p[y,x-1])*i2; gy=(p[y+1,x]-p[y-1,x])*i2
                if gx*gx+gy*gy<1e-12: A[y,x]=0; B[y,x]=0; E2[y,x]=EPS*EPS; continue
                a=J*(np.arctan2(gy,gx)-ang[y,x]); e=EPS*(1+DEL*np.cos(a)); d=-EPS*J*DEL*np.sin(a); A[y,x]=e*d*gx; B[y,x]=-e*d*gy; E2[y,x]=e*e
        for y in prange(2,H-2):
            v=(seed+(s0+s)*7919+y*104729)%2147483647
            for x in range(2,W-2):
                c=p[y,x]; v=(v*48271)%2147483647
                lap=(2*(p[y,x+1]+p[y,x-1]+p[y+1,x]+p[y-1,x])+p[y+1,x+1]+p[y+1,x-1]+p[y-1,x+1]+p[y-1,x-1]-12*c)*ih/3
                dv=(E2[y,x+1]-E2[y,x-1])*i2*(p[y,x+1]-p[y,x-1])*i2+(E2[y+1,x]-E2[y-1,x])*i2*(p[y+1,x]-p[y-1,x])*i2+E2[y,x]*lap
                m=ALPHA/np.pi*np.arctan(GAM*(1.-T[y,x])); r=c*(1-c)
                n=c+DT/TAU*((A[y+1,x]-A[y-1,x])*i2+(B[y,x+1]-B[y,x-1])*i2+dv+r*(c-.5+m)+AN*r*(v/1073741823.5-1.)*ALPHA)
                q[y,x]=n
                if n>.5 and born[y,x]<0: born[y,x]=s0+s
                lt=(2*(T[y,x+1]+T[y,x-1]+T[y+1,x]+T[y-1,x])+T[y+1,x+1]+T[y+1,x-1]+T[y-1,x+1]+T[y-1,x-1]-12*T[y,x])*ih/3
                T2[y,x]=T[y,x]+DT*lt+K*(n-c)
        p,q=q,p; T,T2=T2,T
    return p,T
r=np.random.default_rng(11); p=np.zeros((H,W)); T=np.zeros((H,W)); yy,xx=np.mgrid[0:H,0:W].astype(np.float64); per=[]
# зародыши по краю; ориентация решётки своя у каждого и плавно изгибается, поэтому ветви загибаются, как папоротник на окне
if EDGE=='bottom':   # по неровному сугробу: деревца инея выходят разной высоты
    hx=lambda x: 10+.5*46*(1+np.sin(x*.0061+1.)*.55+np.sin(x*.0147+4.)*.3+np.sin(x*.037)*.15); p[yy>H-hx(xx)]=1; per=[(x,H-hx(x)) for x in np.cumsum(r.gamma(3.2,17,W//40))]
else:
    for n,f in ((W,lambda t:(t,4)),(W,lambda t:(t,H-4)),(H,lambda t:(4,t)),(H,lambda t:(W-4,t))): per+=[f(t) for t in np.cumsum(r.uniform(30,110,n//50))]
    per+=[(r.uniform(.1,.9)*W,r.uniform(.1,.9)*H) for _ in range(W*H//60000)]
per=[(x,y) for x,y in per if 3<x<W-3 and 3<y<H-3]; best=np.full((H,W),1e18); ang=np.zeros((H,W))
for x,y in per:
    rr=r.uniform(2.5,4.5); d=(xx-x)**2+(yy-y)**2; p[d<rr*rr]=1; m=d<best; best[m]=d[m]; ang[m]=r.uniform(0,np.pi/3)
b=lambda f,ph: np.sin(xx*f+ph)*np.cos(yy*f*1.3+ph*2); ang+=.55*b(.0065,1.3)+.35*b(.015,4.1)
born=np.where(p>.5,0.,-1.); t=time.time(); n=0
while n<STEPS: k=min(200,STEPS-n); p,T=run(p,T,ang,born,k,n,9173); n+=k; print(n,'%.1fs'%(time.time()-t),'лёд %.2f'%(p>.5).mean(),flush=True)
np.savez_compressed(f'cache/frost_{NAME}.npz',p=p.astype(np.float32),born=np.where(born<0,-1,born/STEPS).astype(np.float32))
