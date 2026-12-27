"""Открытость неба для вершин модели: косинусные лучи по полусфере, дальность ограничена. python ao.py in.npz out.npy"""
import sys,numpy as np,trimesh; from trimesh.ray.ray_pyembree import RayMeshIntersector
Z=np.load(sys.argv[1]); T,P,N=Z['t'],Z['p'],Z['n']; m=trimesh.Trimesh(T.reshape(-1,3),np.arange(len(T)*3).reshape(-1,3),process=False); R=RayMeshIntersector(m,scale_to_box=False); FAR=.55; K=96
k=np.round(np.hstack([P*4000,N*60])).astype(np.int64); _,first,inv=np.unique(k,axis=0,return_index=True,return_inverse=True); p,n=P[first],N[first]; print('точек',len(p),'треугольников',len(T))
a=np.where(np.abs(n[:,:1])>.8,[[0.,1.,0.]],[[1.,0.,0.]]); u=np.cross(n,a); u/=np.linalg.norm(u,axis=1,keepdims=True); v=np.cross(n,u); o=np.zeros(len(p)); rot=np.random.default_rng(1).random(len(p))*2*np.pi
for i in range(K):
    r=np.sqrt((i+.5)/K); h=np.sqrt(1-r*r); f=i*2.39996+rot; d=(u*(np.cos(f)*r)[:,None]+v*(np.sin(f)*r)[:,None]+n*h); q=p+n*.0022+d*.0008
    loc,ir,_=R.intersects_location(q,d,multiple_hits=False); w=np.ones(len(p)); w[ir]=np.clip(np.linalg.norm(loc-q[ir],axis=1)/FAR,0,1)**.8; o+=w
o=o/K; print('открытость: среднее %.2f'%o.mean(),np.percentile(o,[5,25,50,75,95]).round(2)); np.save(sys.argv[2],o[inv.ravel()].astype(np.float32))
