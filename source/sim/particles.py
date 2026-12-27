"""Капли, мелкие льдинки, пузыри, взвесь: лёгкая физика частиц. -> cache/particles.npz (позиции и радиусы по кадрам)"""
import numpy as np,sys; sys.path.insert(0,'blender'); import timeline as T
rng=np.random.default_rng(21); N=T.N; I=T.IMPACT
def rand_ring(n,r0,r1): t=rng.uniform(0,2*np.pi,n); r=rng.uniform(r0,r1,n); return r*np.cos(t),r*np.sin(t),t
# --- капли над льдом: баллистика из короны, кадры I-2 .. 156
nd=3400; x,y,t=rand_ring(nd,1.1,1.95); t0=I+rng.gamma(2.0,4.2,nd)-1; up=np.minimum(rng.gamma(6,.022,nd)*(1+.35*np.sin(5*t+.7)*np.cos(3*t+2)),.165); ou=rng.gamma(4,.013,nd); rad=np.clip(.0085*rng.pareto(2.1,nd)+.007,.007,.062); g=.0026; F=np.arange(I-2,158); drop=np.zeros((len(F),nd,4),np.float32)
for k,f in enumerate(F):
    a=f-t0; dr=np.exp(-.004/np.maximum(rad,.01)*np.maximum(a,0)*.5); z=up*a-.5*g*a*a; X=x+ou*a*np.cos(t)*(.5+.5*dr); Y=y+ou*a*np.sin(t)*(.5+.5*dr); ok=(a>0)&(z>-.02); drop[k]=np.c_[X,Y,z,rad*ok*np.clip(a/2,0,1)]
# --- мелкие льдинки: вылетают и потом плавают
ns=520; x,y,t=rand_ring(ns,.5,2.3); t0=I+rng.gamma(1.6,2.8,ns)-1; up=rng.gamma(5,.026,ns); ou=rng.gamma(4,.016,ns); size=np.clip(.030*rng.pareto(2.4,ns)+.025,.025,.17); spin=rng.normal(0,.16,(ns,3)); q0=rng.uniform(0,6.28,(ns,3)); shard=np.zeros((len(F),ns,7),np.float32); vz=up.copy(); p=np.c_[x,y,np.zeros(ns)-.05]; vx=ou*np.cos(t); vy=ou*np.sin(t); w=np.ones(ns)
for k,f in enumerate(F):
    for s in range(4):
        go=(f+s/4)>t0; h=.25; wet=p[:,2]<-.02
        vz=np.where(go,vz-h*g+h*wet*(.0075-.16*vz),vz); vx=np.where(go&wet,vx*(1-.05*h*4),vx); vy=np.where(go&wet,vy*(1-.05*h*4),vy); p[:,0]+=go*vx*h; p[:,1]+=go*vy*h; p[:,2]+=go*vz*h; on=(np.hypot(p[:,0],p[:,1])>2.75)&(p[:,2]<.02)&go; p[on,2]=.02; vx=np.where(on,vx*.9,vx); vy=np.where(on,vy*.9,vy); vz=np.where(on,0,vz); w=np.where(wet|on,w*.94,w)
    q0+=spin*w[:,None]*(f>t0)[:,None]; shard[k]=np.c_[p,q0,size*(f>t0-1)]
# --- пузыри: шлейф за часами + облако захваченного воздуха; всплытие по размеру, спиральное колебание
nb=7200; tb=np.concatenate([I+6+rng.gamma(2.2,11,3600),rng.uniform(I+30,232,3600)]); W=np.array([T.watch(f)[0] for f in range(N)]); src=np.array([W[int(min(max(q,0),N-1))] for q in tb]); late=np.clip((tb-150)/70,0,1)
sp=np.where(np.arange(nb)<3600,1.15,.95)*(1-.35*late); off=rng.normal(0,1,(nb,3))*np.c_[sp*.62,sp*.95,sp*.7]; rb=np.clip(.0125*rng.pareto(1.9,nb)+.008,.008,.13)*(1-.55*late); keep=rng.random(nb)>late*.55; rise=.05+.55*np.sqrt(rb); ph=rng.uniform(0,6.28,(nb,2)); wob=.10*np.sqrt(rb/.03)
FB=np.arange(I+4,262); bub=np.zeros((len(FB),nb,4),np.float32)
for k,f in enumerate(FB):
    a=np.maximum(f-tb,0); carry=np.minimum(a,14)*.10*(1-late*.5); z=src[:,2]+off[:,2]+.9-carry+np.maximum(a-6,0)*rise; X=src[:,0]+off[:,0]*(1+.012*a)+wob*np.sin(a*.33+ph[:,0]); Y=src[:,1]+off[:,1]*(1+.012*a)+wob*np.cos(a*.29+ph[:,1]); ok=keep&(f>tb)&(z<-.30); bub[k]=np.c_[X,Y,z,rb*ok*np.clip(a/3,0,1)]
# --- льдинки, медленно всплывающие вокруг часов под водой
ni=170; zi=rng.uniform(-50,-1,ni); x,y,t=rand_ring(ni,1.9,7.5); si=np.clip(.05*rng.pareto(2.0,ni)+.05,.05,.42); ice=np.c_[x,y,zi,rng.uniform(0,6.28,(ni,3)),si].astype(np.float32); icev=np.c_[rng.uniform(.004,.02,ni),rng.normal(0,.012,(ni,3))].astype(np.float32)
# --- взвесь
nm=9000; mz=rng.uniform(-64,-.6,nm); x,y,t=rand_ring(nm,.2,11); mote=np.c_[x,y,mz,np.clip(.0045*rng.pareto(2.6,nm)+.0035,.0035,.022)].astype(np.float32); motev=rng.normal(0,.0035,(nm,3)).astype(np.float32)
np.savez('cache/particles.npz',F=F,drop=drop,shard=shard,FB=FB,bub=bub,ice=ice,icev=icev,mote=mote,motev=motev); print('капли',nd,'льдинки',ns,'пузыри',nb,'макс. высота капель %.1f'%drop[...,2][drop[...,3]>0].max())
