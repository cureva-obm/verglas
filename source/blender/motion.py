"""Точное движение картинки между соседними кадрами фильма: карта для видеокарты, по которой сайт строит любую промежуточную фазу.
Для пикселя известна точка сцены (проход позиции), для кадра известны камера, поза часов, фаза ротора и турбийона, поэтому сдвиг считается геометрией.
Лёд, вода и брызги движутся сами: там сдвиг досчитывает оптический поток.
python motion.py d|m [кадры через запятую]  -> renders/motion/<cam>/<a>.webp: сверху сдвиг к следующему кадру, снизу к предыдущему (R=dx, G=dy, B=близость с шагом 6 + доверие 0..5)"""
import os as _os; _R=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
import sys,os,json; sys.path.insert(0,(_R+'/blender')); import numpy as np,cv2,comp; from scipy.spatial import cKDTree; from scipy import ndimage
ROOT=(_R+'/'); R=ROOT+'renders/final'
def surface():
    """точки поверхности часов с пометкой подвижного узла, в системе циферблата Blender"""
    import struct; b=open(ROOT+'cache/watch_ao.glb','rb').read(); n=struct.unpack('<I',b[12:16])[0]; J=json.loads(b[20:20+n]); B=b[28+n:]; P=[]; L=[]; org={}
    def acc(i): a=J['accessors'][i]; v=J['bufferViews'][a['bufferView']]; t={5126:np.float32,5123:np.uint16,5125:np.uint32}[a['componentType']]; k={'SCALAR':1,'VEC3':3}[a['type']]; return np.frombuffer(B,t,a['count']*k,v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,k)
    def walk(i,M,lab):
        q=J['nodes'][i]; m=np.eye(4); x,y,z,w=q.get('rotation',[0,0,0,1]); m[:3,:3]=np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])*np.array(q.get('scale',[1,1,1])); m[:3,3]=q.get('translation',[0,0,0]); M=M@m
        for k,t in ((1,'Rotor'),(2,'Tourbillon')):
            if q.get('name')==t: lab=k; org[k]=M[:3,3]
        if 'mesh' in q:
            for p in J['meshes'][q['mesh']]['primitives']:
                V=acc(p['attributes']['POSITION'])@M[:3,:3].T+M[:3,3]; T=V[acc(p['indices'])[:,0].astype(int)].reshape(-1,3,3); ar=np.linalg.norm(np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]),axis=1)/2; rep=np.minimum(np.ceil(ar/.0012).astype(int),400); T=np.repeat(T,rep,0); r=np.random.default_rng(1).random((len(T),2)); f=r.sum(1)>1; r[f]=1-r[f]; P.append(T[:,0]+(T[:,1]-T[:,0])*r[:,:1]+(T[:,2]-T[:,0])*r[:,1:]); L.append(np.full(len(T),lab))
        for c in q.get('children',[]): walk(c,M,lab)
    for r in J['scenes'][0]['nodes']: walk(r,np.eye(4),0)
    g=lambda v: np.stack([v[...,0],-v[...,2],v[...,1]],-1); return g(np.concatenate(P)),np.concatenate(L),{k:g(v) for k,v in org.items()}
def spin(k,f): return .9*np.sin(f*.055)+np.radians(f*1.6) if k==1 else -2*np.pi*f/24/8
def pose(j): O,X,Y=[np.array(q,float) for q in j['dial']]; x=(X-O)/np.linalg.norm(X-O); y=(Y-O); y-=x*(x@y); y/=np.linalg.norm(y); return np.stack([x,y,np.cross(x,y)],1),O
def proj(P,cam,h,w):
    v=(P-np.array(cam['loc']))@np.array(cam['rot']); z=np.maximum(-v[...,2],2e-2); L=max(cam['tx'],cam['ty'])*2
    return np.stack([(v[...,0]/z-cam.get('sx',0)*L)/cam['tx']*.5+.5,(1-(v[...,1]/z-cam.get('sy',0)*L)/cam['ty'])*.5],-1),z
def tag(f): i=int(f); return f'{i:03d}'+(f'_{round((f-i)*12):02d}' if f%1 else '')
class Frame:
    def __init__(s,cam,f,gw,W,layer=None):
        q_=layer or ('a' if f<151 else 'u'); n=f'{R}/{q_}{cam}{tag(f)}'; s.f=f; s.j=json.load(open(n+'.json')); p=comp.load(n+'.exr')[1]; h,w=p.shape[:2]; s.gw=gw; s.gh=round(gw*h/w); yy=((np.arange(s.gh)+.5)*h/s.gh).astype(int); xx=((np.arange(gw)+.5)*w/gw).astype(int); s.p=p[yy][:,xx].astype(float); s.sky=np.abs(s.p).sum(-1)<1e-6
        s.R,s.O=pose(s.j); T,L,_=W; q=(s.p-s.O)@s.R; d,i=T.query(q.reshape(-1,3),distance_upper_bound=.05 if q_=='a' else .17,workers=1); s.on=(np.isfinite(d)).reshape(s.gh,s.gw)&~s.sky; s.lab=np.where(np.isfinite(d),L[np.minimum(i,len(L)-1)],0).reshape(s.gh,s.gw); s.q=q
def geo(a,b,W):
    q=a.q.copy()
    for k,o in W[2].items():
        m=a.on&(a.lab==k); t=spin(k,b.f)-spin(k,a.f); v=q[m]-o; q[m]=np.stack([v[:,0]*np.cos(t)-v[:,1]*np.sin(t),v[:,0]*np.sin(t)+v[:,1]*np.cos(t),v[:,2]],-1)+o
    far=np.array(a.j['cam']['loc'])+comp.rays(a.j['cam'],a.gh,a.gw)*900; P=np.where(a.sky[...,None],far,a.p); Q=np.where(a.on[...,None],q@b.R.T+b.O,P); u,z=proj(P,a.j['cam'],a.gh,a.gw); v,_=proj(Q,b.j['cam'],a.gh,a.gw); return (v-u).astype(np.float32),(1/z).astype(np.float32)
def inside(F,z,x):
    """над водой: клетки внутри часов, не узнанные как поверхность часов, движутся вместе с часами, иначе на браслете остаются точки"""
    m=cv2.morphologyEx(x.on.astype(np.uint8),cv2.MORPH_CLOSE,np.ones((3,3),np.uint8)).astype(bool)&~x.on
    if m.any(): i=ndimage.distance_transform_edt(~x.on,return_distances=False,return_indices=True); F,z=F.copy(),z.copy(); F[m]=F[i[0][m],i[1][m]]; z[m]=z[i[0][m],i[1][m]]
    return F,z
def particles(F,z,x):
    """пыль мельче пяти клеток движется вместе с фоном, мелкие пузыри перед часами вместе с часами, остальные летят сами, но без каймы: квадратиков не остаётся"""
    off=~x.sky&~x.on; n,l,st,_=cv2.connectedComponentsWithStats(off.astype(np.uint8),connectivity=8); on=np.zeros(n); bg=np.zeros(n)
    for dy,dx in ((0,1),(0,-1),(1,0),(-1,0)): q=np.roll(l,(dy,dx),(0,1)); m=q>0; on+=np.bincount(q[m&x.on],minlength=n); bg+=np.bincount(q[m&x.sky],minlength=n)
    ar=st[:,4]; att=(on>bg)&(ar<40); att[0]=False; dust=~att&(ar<5); dust[0]=False; F,z=F.copy(),z.copy(); m=att[l]
    if m.any() and x.on.any(): i=ndimage.distance_transform_edt(~x.on,return_distances=False,return_indices=True); F[m]=F[i[0][m],i[1][m]]; z[m]=z[i[0][m],i[1][m]]
    m=dust[l]
    if m.any() and x.sky.any(): i=ndimage.distance_transform_edt(~x.sky,return_distances=False,return_indices=True); F[m]=F[i[0][m],i[1][m]]; z[m]=z[x.sky].min()
    return F,z,x.on|att[l]
def trust(z):
    """доверие к клетке: у границы глубины и у края экрана падает до нуля, там решает второй кадр"""
    h,w=z.shape; a=np.pad(z,3,constant_values=-1.); s=t=0
    for dy in range(-3,4):
        for dx in range(-3,4):
            g=np.exp(-(dy*dy+dx*dx)/(2*1.5**2)); q=a[3+dy:3+dy+h,3+dx:3+dx+w]; s=s+g*(np.abs(q-z)<.12*np.maximum(q,z)+.012*z.max()); t+=g
    return np.clip((s/t-.5)/.42,0,1)
def samp(im,x,y): h,w=im.shape[:2]; return cv2.remap(im,(x*w-.5).astype(np.float32),(y*h-.5).astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
def grid(h,w): y,x=np.mgrid[0:h,0:w].astype(np.float32); return (x+.5)/w,(y+.5)/h
def refine(A,B,F,keep=None):
    """добавка оптическим потоком там, где она заметно уменьшает расхождение"""
    sz=(480,round(480*A.shape[0]/A.shape[1])) if A.shape[1]>A.shape[0] else (round(480*A.shape[1]/A.shape[0]),480); a,b=[cv2.resize(x,sz,interpolation=cv2.INTER_AREA) for x in (A,B)]; x,y=grid(sz[1],sz[0]); G=samp(F,x,y); w=samp(b,x+G[...,0],y+G[...,1]); D=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); g=[cv2.cvtColor(q,cv2.COLOR_BGR2GRAY) for q in (a,w)]; r=cv2.medianBlur(D.calc(g[0],g[1],None),5)/np.float32(sz)
    G2=samp(G,x+r[...,0],y+r[...,1])+r; w2=samp(b,x+G2[...,0],y+G2[...,1]); e=lambda q: cv2.GaussianBlur(np.abs(q.astype(np.float32)-a).mean(-1),(0,0),3.5); m=np.clip((e(w)-e(w2)-1.2)/3.,0,1)*(np.hypot(*(r*np.float32(sz)).transpose(2,0,1))<28)
    if keep is not None: m=m*(1-cv2.resize(keep.astype(np.float32),sz,interpolation=cv2.INTER_LINEAR))
    m=cv2.GaussianBlur(m.astype(np.float32),(0,0),1.5)[...,None]; return cv2.resize(G*(1-m)+G2*m,(F.shape[1],F.shape[0]),interpolation=cv2.INTER_AREA)
def dilate(F,z,n=2,core=None):
    """кромка переднего плана забирает с собой полоску фона: край часов остаётся чистым"""
    F,z=F.copy(),z.copy(); h,w=z.shape; core=np.ones((h,w),bool) if core is None else core.copy()
    for _ in range(n):
        F0,z0,c0=F.copy(),z.copy(),core.copy()
        for dy,dx in ((0,1),(0,-1),(1,0),(-1,0),(1,1),(1,-1),(-1,1),(-1,-1)):
            zs=np.roll(z0,(dy,dx),(0,1)); m=(zs>z*1.12)&(zs>z0*1.12)&np.roll(c0,(dy,dx),(0,1))
            if dy>0: m[:dy]=False
            if dy<0: m[dy:]=False
            if dx>0: m[:,:dx]=False
            if dx<0: m[:,dx:]=False
            F[m]=np.roll(F0,(dy,dx),(0,1))[m]; z[m]=zs[m]; core[m]=True
    return F,z
def settle(F,z,core=None,r=4,gap=1.35):
    """размытый край близкого предмета даёт в проходе позиции случайные клетки: у каждой клетки берём ту глубину, которой вокруг большинство, вместе с её движением"""
    k=2*r+1; y,x=np.ogrid[-r:r+1,-r:r+1]; K=(x*x+y*y<=r*r+r).astype(np.uint8); hi=cv2.dilate(z,K); lo=cv2.erode(z,K); edge=hi>lo*gap; mid=np.sqrt(hi*lo); fg=(z>mid).astype(np.float32); n=cv2.filter2D(fg,-1,K.astype(np.float32)/K.sum(),borderType=cv2.BORDER_REPLICATE)
    want=n>.5; bad=edge&(want!=(fg>0)); F,z=F.copy(),z.copy(); F0,z0=F.copy(),z.copy(); c0=None if core is None else core.copy(); h,w=z.shape
    for i,j in zip(*np.where(bad)):
        a,b,c,d=max(i-r,0),min(i+r+1,h),max(j-r,0),min(j+r+1,w); q=(z0[a:b,c:d]>mid[i,j])==want[i,j]; u,v=np.where(q&~bad[a:b,c:d]) if (q&~bad[a:b,c:d]).any() else np.where(q); m=np.argmin((u+a-i)**2+(v+c-j)**2); y1,x1=u[m]+a,v[m]+c; F[i,j]=F0[y1,x1]; z[i,j]=z0[y1,x1]
        if core is not None: core[i,j]=c0[y1,x1]
    return F,z
def encode(F,z):
    h,w=z.shape; px=np.array([1600,1600*h/w] if w>h else [1600*w/h,1600]); s=np.maximum(np.percentile(np.abs(F).reshape(-1,2),99.6,axis=0),127*.4/px); zm=float(z.max()); o=np.empty(z.shape+(3,),np.uint8); o[...,2]=np.clip(np.round(F[...,0]/s[0]*127)+128,1,255); o[...,1]=np.clip(np.round(F[...,1]/s[1]*127)+128,1,255); o[...,0]=np.minimum(np.round(np.sqrt(z/zm)*252/6)*6,246)+np.round(trust(z)*5); return o,[float(s[0]),float(s[1]),zm]
GW={'d':320,'m':180}
def image(cam,f,k=1):
    n=f'{ROOT}renders/web/{cam}/{int(f):03d}'+(f'-{round((f-int(f))*k)}' if f%1 else '')+'.webp'; return cv2.imread(n)
FC={}; TEST=None   # (полоса, радиус) для сравнений
def band(a):
    """ширина полосы фона у кромки и радиус выравнивания границы; подобрано сравнением с настоящими рендерами: осколки и брызги, пузыри, близкий браслет, циферблат"""
    return next(v for t,v in ((112,(2,0)),(148,(0,3)),(154,(2,0)),(181,(4,0)),(186,(2,0)),(204,(0,3)),(233,(1,3)),(284,(2,0)),(999,(4,0))) if a<t)
def frame(cam,f,gw,W,q):
    k=(cam,f,q)
    if k not in FC:
        if len(FC)>3: FC.pop(next(iter(FC)))
        FC[k]=Frame(cam,f,gw,W,q)
    return FC[k]
def pair(cam,a,b,W,A,B):
    """карты a->b и b->a"""
    ex=lambda f,q: os.path.exists(f'{R}/{q}{cam}{tag(f)}.exr'); q='a' if b<148.01 else 'u' if a>=154 else None; gw=GW[cam]; gh=round(gw*A.shape[0]/A.shape[1])
    if q is None or not(ex(a,q) and ex(b,q)):   # линия воды или досчитанный кадр: только поток
        F0=np.zeros((gh,gw,2),np.float32); z=np.full((gh,gw),.1,np.float32); return (flowonly(A,B,gh,gw),z),(flowonly(B,A,gh,gw),z)
    fa,fb=frame(cam,a,gw,W,q),frame(cam,b,gw,W,q); o=[]
    for x,y,I,K in ((fa,fb,A,B),(fb,fa,B,A)):
        F,z=geo(x,y,W)
        if q=='a' and b>=60: F=refine(I,K,F,x.on)
        core=None
        if q=='a': F,z=inside(F,z,x)
        if q=='u': F,z,core=particles(F,z,x)
        n,r=TEST or band(a)
        if r: F,z=settle(F,z,core,r)
        o.append(dilate(F,z,n,core))
    return o
def flowonly(A,B,gh,gw):
    sz=(gw*2,gh*2); g=[cv2.cvtColor(cv2.resize(x,sz,interpolation=cv2.INTER_AREA),cv2.COLOR_BGR2GRAY) for x in (A,B)]; r=cv2.medianBlur(cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM).calc(g[0],g[1],None),5)/np.float32(sz); return cv2.GaussianBlur(cv2.resize(r,(gw,gh),interpolation=cv2.INTER_AREA),(0,0),1.2)

# ---- сборка карт для всего фильма
def frames(cam):
    """кадры, которые идут на сайт: целые, настоящие половинки и фазы перехода через воду"""
    J=json.load(open(ROOT+'site/js/film.json')); miss=set(J[cam]['miss']); L=[(f,1) for f in range(J['n']) if f not in miss]
    for a,b,k in J[cam].get('sub',[]): L+=[(a+q/k,k) for q in range((b-a)*k) if q%k]
    return sorted(L)
def job(x):
    cam,ch=x; global W_
    if W_ is None: P,L,o=surface(); W_=(cKDTree(P),L,o); cv2.setNumThreads(1)
    D=f'{ROOT}renders/motion/{cam}'; n=0; im={}
    for (a,ka),(b,kb) in ch:
        fn=f'{D}/{tag(a)}-{tag(b)}.npz'; src=[f'{R}/{q}{cam}{tag(f)}.exr' for q in 'au' for f in (a,b)]+[__file__]
        if os.path.exists(fn) and os.path.getmtime(fn)>max((os.path.getmtime(q) for q in src[:-1] if os.path.exists(q)),default=0) and 'force' not in sys.argv: continue
        for f,k in ((a,ka),(b,kb)):
            if f not in im:
                if len(im)>2: im.pop(next(iter(im)))
                im[f]=image(cam,f,k)
        (Fa,za),(Fb,zb)=pair(cam,a,b,W_,im[a],im[b]); ia,sa=encode(Fa,za); ib,sb=encode(Fb,zb); np.savez(fn[:-4]+'.tmp.npz',ab=ia,ba=ib,sa=sa,sb=sb); os.replace(fn[:-4]+'.tmp.npz',fn); n+=1
    return n
W_=None
if __name__=='__main__':
    from concurrent.futures import ProcessPoolExecutor as X
    cam=sys.argv[1]; os.makedirs(f'{ROOT}renders/motion/{cam}',exist_ok=True); L=frames(cam); Q=list(zip(L[:-1],L[1:])); C=[Q[i:i+10] for i in range(0,len(Q),10)]
    with X(int(os.environ.get('N','3'))) as p: n=sum(p.map(job,[(cam,c) for c in C]))
    print(cam,'пар',len(Q),'посчитано',n)
