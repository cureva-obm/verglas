"""Композитинг: атмосфера и вода по проходу позиции, свечение, цветокоррекция, зерно."""
import numpy as np, cv2, OpenEXR
def load(p):
    ch={}
    for part in OpenEXR.File(p,separate_channels=True).parts:
        for k,c in part.channels.items(): ch[k.split('.',1)[1]]=c.pixels
    g=lambda n,k:np.stack([ch[f'{n}.{q}'] for q in k],-1).astype(np.float32); return g('Combined','RGB'),g('Position','XYZ')
def aces(x):   # фильмическая кривая (Hill ACES fit)
    A=np.array([[.59719,.35458,.04823],[.076,.90834,.01566],[.0284,.13383,.83777]],np.float32); B=np.array([[1.60475,-.53108,-.07367],[-.10208,1.10813,-.00605],[-.00327,-.07276,1.07602]],np.float32)
    v=x@A.T; v=(v*(v+.0245786)-.000090537)/(v*(.983729*v+.4329510)+.238081); return np.clip(v@B.T,0,1)
def srgb(c): return np.where(c<=.0031308,c*12.92,1.055*np.power(np.maximum(c,1e-8),1/2.4)-.055)
def bloom(x,amt=.10,th=1.1):
    h,w=x.shape[:2]; s=w/1600; b=np.maximum(x-th,0); b=np.minimum(b,12); o=np.zeros_like(x)
    for r,k in ((3,.45),(9,.28),(28,.17),(80,.10)):
        d=max(1,int(r*s/3)); q=cv2.resize(b,(max(2,w//d),max(2,h//d)),interpolation=cv2.INTER_AREA); q=cv2.GaussianBlur(q,(0,0),max(.6,r*s/d)); o+=k*cv2.resize(q,(w,h),interpolation=cv2.INTER_LINEAR)
    return x+o*amt*10*.35
def grade(x,exp=1.0,sat=1.0,lift=(0,0,0),gain=(1,1,1),vig=.28,grain=.010,seed=0,contrast=1.0):
    h,w=x.shape[:2]; x=x*exp*np.array(gain,np.float32)+np.array(lift,np.float32); yy,xx=np.mgrid[0:h,0:w].astype(np.float32); r=np.hypot((xx/w-.5)*2,(yy/h-.5)*2)/1.414; x=x*(1-vig*r**2.2)[...,None]
    y=srgb(aces(np.maximum(x,0))); L=(y@np.array([.2126,.7152,.0722],np.float32))[...,None]; y=L+(y-L)*sat
    if contrast!=1: y=np.clip(y,0,1); y=y+(contrast-1)*(y-.5)*4*y*(1-y)
    if grain: rs=np.random.default_rng(9000+round(seed*12) if seed%1 else int(seed)); g=cv2.GaussianBlur(rs.standard_normal((h,w)).astype(np.float32),(0,0),.8)*1.7; y=y+(g*grain*(.4+.6*(1-np.clip(L[...,0],0,1))))[...,None]
    return np.uint8(np.clip(y,0,1)*255+.5)
def rays(cam,h,w):
    """cam: dict loc, rot (3x3, камера->мир), tx, ty (тангенсы половин углов)"""
    yy,xx=np.mgrid[0:h,0:w].astype(np.float32); L=max(cam['tx'],cam['ty'])*2; x=((xx+.5)/w*2-1)*cam['tx']+cam.get('sx',0)*L; y=(1-(yy+.5)/h*2)*cam['ty']+cam.get('sy',0)*L; d=np.stack([x,y,-np.ones_like(x)],-1)@np.array(cam['rot'],np.float32).T
    return d/np.linalg.norm(d,axis=-1,keepdims=True)
def atmos(c,p,cam,sd,dens=.0040,fall=.030,ground=.010,gfall=.35,sunc=(1.55,1.12,.76),amb=(.40,.50,.64),far=900.):
    """Дымка: крупный слой + приземный туман над льдом, рассеяние вперёд к солнцу (Хеньи–Гринштейн)."""
    h,w=c.shape[:2]; r=rays(cam,h,w); o=np.array(cam['loc'],np.float32); d=np.linalg.norm(p-o,axis=-1); sky=np.abs(p).sum(-1)<1e-6; d=np.where(sky,far,np.minimum(d,far)); z=r[...,2]; z=np.where(np.abs(z)<1e-4,1e-4,z)
    def tau(D,H): return D*np.exp(-H*max(o[2],0))*(1-np.exp(-np.clip(H*z*d,-30,60)))/(H*z)
    t=tau(dens,fall)+np.where(d>9,tau(ground,gfall),0)*np.clip((d-9)/40,0,1); T=np.exp(-np.clip(t,0,30)); mu=np.clip(r@np.array(sd,np.float32),-1,1)
    hg=lambda g:(1-g*g)/(1+g*g-2*g*mu)**1.5; ph=.55*hg(.55)+.10*hg(.88); L=np.array(amb,np.float32)*.9+np.array(sunc,np.float32)*(ph*.16)[...,None]
    return c*T[...,None]+L*(1-T)[...,None]

LUM=np.array([.2126,.7152,.0722],np.float32)
def clarity(x,amt,r):
    """Локальный контраст: объём гор и льда без пережога."""
    L=np.log(np.maximum(x@LUM,1e-4)); h,w=L.shape; d=4; b=cv2.GaussianBlur(cv2.resize(L,(w//d,h//d),interpolation=cv2.INTER_AREA),(0,0),r*max(w,h)/1600/d); return x*np.exp(np.clip(L-cv2.resize(b,(w,h),interpolation=cv2.INTER_LINEAR),-1.2,1.2)*amt)[...,None]
def tone(x,sh,hi):
    """Холодные тени, тёплый свет; золото и циферблат не трогаем."""
    L=(x@LUM)[...,None]; t=np.clip(L/(L+.32),0,1); warm=np.clip(((x[...,:1]-x[...,2:])/np.maximum(x[...,:1],1e-3)-.28)/.25,0,1); k=np.array(sh,np.float32)*(1-t)+np.array(hi,np.float32)*t; return x*(k*(1-warm)+np.array([1.06,.99,.90],np.float32)*warm)
def sky_nd(x,a=.42):
    h=x.shape[0]; t=np.clip(1-np.linspace(0,1,h,dtype=np.float32)/.42,0,1); t=t*t*(3-2*t); return x*(1-a*t)[:,None,None]
def calm_edge(c,p,watch):
    """у смазанного движением края часов шумоподавление оставляет крапинки: в узкой полосе вдоль контура берём медиану соседей"""
    k=c.shape[1]/1600; on=(np.linalg.norm(p-np.array(watch,np.float32),axis=-1)<2.6).astype(np.uint8); r=max(3,int(9*k))|1; e=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*r+1,2*r+1)); on=cv2.medianBlur(on,5); b=cv2.GaussianBlur((cv2.dilate(on,e)-cv2.erode(on,e)).astype(np.float32),(0,0),2.)[...,None]
    c=np.ascontiguousarray(c[...,:3]).astype(np.float32); m=cv2.medianBlur(cv2.medianBlur(c,5),5); d=np.abs(c-m).sum(-1,keepdims=True)/(m.sum(-1,keepdims=True)+.05); return c+(m-c)*b*np.clip((d-.06)/.12,0,1)
def finish(c,p,j,mist=None):
    f=j['f']
    if j['mode']=='above' and f>=46: c=calm_edge(c,p,j['watch'])
    if j['mode']=='above': y=np.maximum(clarity(sky_nd(c),.38,55)-np.array([.024,.021,.018],np.float32),0); return grade(bloom(tone(y,(.80,.97,1.24),(1.05,1.0,.95)),.10),1.12,contrast=1.32,sat=1.12,seed=f,vig=.34)
    y=gold(under(c,p,j,mist),p,j['watch']); return finish_under(stones(y,j) if f>=214 else y,f)
from numba import njit, prange
@njit(parallel=True,fastmath=True,cache=True)
def _shafts(o,r,D,tex,f,S):
    h,w=D.shape; n=tex.shape[0]; out=np.zeros((h,w),np.float32); tx,ty=.16,.10
    for i in prange(h):
        for j in range(w):
            dmax=min(D[i,j],34.); acc=0.; ds=dmax/S; jit=(np.sin(i*12.9898+j*78.233)*43758.5453)%1.
            for k in range(S):
                s=(k+jit)*ds; x=o[0]+r[i,j,0]*s; y=o[1]+r[i,j,1]*s; z=o[2]+r[i,j,2]*s
                if z>-.2: break
                u=x-z*tx-(-z*tx)*1.0; v=y; rad=np.sqrt(x*x+y*y); a=np.exp(-(rad/(2.3+.095*-z))**2)*1.0+.05*np.exp(-rad/16)
                ex=1./(1.+.075*-z); p=((x+z*.05)*ex*.15+f*.0009)%1.*n; q=((y+z*.03)*ex*.15+.3)%1.*n; pi=int(p); qi=int(q); fu=p-pi; fv=q-qi; pj=(pi+1)%n; qj=(qi+1)%n; pi%=n; qi%=n
                t=(tex[qi,pi]*(1-fu)+tex[qi,pj]*fu)*(1-fv)+(tex[qj,pi]*(1-fu)+tex[qj,pj]*fu)*fv
                acc+=a*t*np.exp(z*.021-s*.075)*ds
            out[i,j]=acc
    return out
_tex=None
def shaft_tex(n=512):
    global _tex
    if _tex is None:
        r=np.random.default_rng(4); t=np.zeros((n,n),np.float32)
        for s,a in ((22,.6),(9,1.),(4,.75),(2,.35)): t+=a*_nz(cv2.GaussianBlur(np.tile(r.standard_normal((n,n)).astype(np.float32),(3,3)),(0,0),s)[n:2*n,n:2*n])
        t=_nz(t); _tex=np.clip(t*.75+.15,0,None)**2.4*.8
    return _tex
def _nz(x): return (x-x.mean())/x.std()
def load_mist(p):
    for part in OpenEXR.File(p,separate_channels=True).parts:
        for k,c in part.channels.items():
            if '.Mist.' in k: return c.pixels.astype(np.float32)
def under(c,p,j,mist=None):
    h,w=c.shape[:2]; f=j['f']; cam=j['cam']; r=rays(cam,h,w).astype(np.float32); o=np.array(cam['loc'],np.float32); D=np.clip(mist,0,1)*80.; Df=np.minimum(D,60.)
    K=np.array([.095,.036,.022],np.float32); Da=Df-4.5*(1-np.exp(-Df/4.5)); T=np.exp(-K*Da[...,None])   # вблизи вода почти не красит: золото остаётся тёплым
    fd=np.clip((D-26)/30,0,1); T=T*(1-fd*fd*(3-2*fd))[...,None]   # дальний край потолка тонет в толще без линии горизонта
    c=c.copy(); gm=np.maximum(c[...,1]-np.maximum(c[...,0],c[...,2]),0); c[...,1]-=.8*gm; c[...,0]+=.45*gm   # зелёный отлив на золоте
    z=o[2]; env_=np.exp(z*.030); rz=r[...,2]
    deep=np.array([.0008,.0048,.0125],np.float32); lit=np.array([.0045,.060,.128],np.float32); C=deep+lit*(env_*(.16+.84*np.clip(rz*.5+.5,0,1)**2.2)*1.0)[...,None]; C*=(.55+.45*np.exp(-(np.hypot(r[...,0]-0,np.minimum(rz,0)*1.2)/.75)**2))[...,None]
    Kf=np.array([.055,.046,.042],np.float32); x=c*T+C*(1-np.exp(-Kf*Df[...,None])); q=2; sh=_shafts(o,r[::q,::q],Df[::q,::q].copy(),shaft_tex(),float(f),56); sh=cv2.resize(cv2.GaussianBlur(sh,(0,0),max(1.3,3.2*w/1600)),(w,h),interpolation=cv2.INTER_LINEAR)
    x=x+sh[...,None]*np.array([.015,.080,.135],np.float32)*(.50+.45*np.exp(z*.02)); return x
def project(P,cam,h,w):
    v=(np.array(P)-np.array(cam['loc']))@np.array(cam['rot']); z=-v[2]; L=max(cam['tx'],cam['ty'])*2; return ((v[0]/z-cam.get('sx',0)*L)/cam['tx']*.5+.5)*w,(1-(v[1]/z-cam.get('sy',0)*L)/cam['ty'])*.5*h,w*.5/cam['tx']/z
def stones(x,j):
    """Игра бриллиантов на дальнем плане: грани меньше пикселя не успевают вспыхнуть в рендере, добавляем их по точному положению камней."""
    f=j['f']; O,X,Y=[np.array(q) for q in j['dial']]; ex,ey=X-O,Y-O; n=np.cross(ex,ey); vis=n@(np.array(j['cam']['loc'])-O); vis/=np.linalg.norm(np.array(j['cam']['loc'])-O); h,w=x.shape[:2]
    if vis<.35: return x
    x=x.copy()
    for k in range(12):
        a=2*np.pi*k/12; cx,cy,s=project(O+(ex*np.cos(a)+ey*np.sin(a))*.716-n*.028,j['cam'],h,w); r=.031*s*.96; g=1-np.clip((r-9)/12,0,1)
        if g<=0 or r<1.2 or not(r<cx<w-r and r<cy<h-r): continue
        x0,x1,y0,y1=max(int(cx-r-2),0),min(int(cx+r+3),w),max(int(cy-r-2),0),min(int(cy+r+3),h); yy,xx=np.mgrid[y0:y1,x0:x1].astype(np.float32); dx,dy=(xx-cx)/r,(yy-cy)/r; q=np.hypot(dx,dy); t=np.arctan2(dy,dx); m=np.clip((1-q)*r+.3,0,1)*g
        fa=np.floor((t/(2*np.pi)+.5)*8).astype(int)+8*(q>.42); ph=np.sin(fa*12.9898+k*78.233)*43758.5453; ph=(ph-np.floor(ph))*2*np.pi; sp=.05+.05*((fa*7+k)%5); b=np.maximum(np.sin(f*sp+ph),0)**6
        tint=np.stack([.86+.28*np.sin(ph*2),.92+.16*np.sin(ph*3+1),1.0+.22*np.sin(ph*5+2)],-1); col=(.10+b*3.1)[...,None]*tint; x[y0:y1,x0:x1]=x[y0:y1,x0:x1]*(1-.55*m[...,None])+col*m[...,None]
    return x
def gold(x,p,c0):
    """Пересвеченное золото остаётся золотом: мягко сжимаем света на самих часах и тянем их к шампанскому."""
    d=np.linalg.norm(p-np.array(c0,np.float32),axis=-1); m=cv2.GaussianBlur(np.clip((3.05-d)/.25,0,1),(0,0),1.); L=(x@LUM)[...,None]; k=np.clip((L-.30)/(L+.45),0,1)*m[...,None]; return x*(1+(np.array([.97,.74,.43],np.float32)/(1+.42*L)-1)*k)
def finish_under(x,f): 
    st=lambda a,b:float(np.clip((f-a)/(b-a),0,1)); trim=(1-.42*st(201,205)*(1-st(208,212)))*(1-.24*st(172,180)*(1-st(198,203)))   # грань корпуса встаёт прямо к свету
    return grade(bloom(x*trim,.15,.85),1.12,contrast=1.16,sat=1.05,gain=(1.0,1.0,1.0),seed=f,vig=.42,grain=.011)

def cross(up,dn,ju,jd):
    """Переход через поверхность: волна на объективе, снизу подводный кадр, сверху озеро, между ними мениск с преломлением."""
    h,w=up.shape[:2]; f=ju['f']; cz=ju['lens_z']; r=rays(ju['cam'],h,w); a=np.arctan2(r[...,0],r[...,1]); W=np.linspace(0,1,w)[None]*w/900.; t=f*.55
    wave=.030*np.sin(W*4.1+t*1.1)+.016*np.sin(W*9.7-t*1.7+1.)+.007*np.sin(W*21.+t*2.3+2.); s=r[...,2]+cz/.30+wave.astype(np.float32); px=1./(np.abs(np.gradient(s,axis=0)).mean()+1e-6)*1.; d=s*px*900./h   # расстояние до линии воды в условных пикселях
    m=np.clip(.5+d/2.2,0,1); m=(m*m*(3-2*m))[...,None]
    yy,xx=np.mgrid[0:h,0:w].astype(np.float32); k=np.exp(-np.maximum(-d,0)/26.)*np.exp(-np.maximum(d,0)/10.); sh=k*46*h/900.; wob=(np.sin(xx/w*37+t)*6*k*h/900.).astype(np.float32); U=up.astype(np.float32)/255; D=dn.astype(np.float32)/255
    U=cv2.remap(U,(xx+wob).astype(np.float32),(yy-sh*.6).astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT); D=cv2.remap(D,(xx+wob*1.6).astype(np.float32),(yy+sh).astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
    y=U*m+D*(1-m); dark=np.exp(-((d+7)/6.5)**2)*.62; lite=np.exp(-((d+1.2)/1.5)**2)*.55+np.exp(-((d+17)/4.)**2)*.16; y=y*(1-dark)[...,None]+lite[...,None]*np.array([.72,.92,1.],np.float32)*(.55+.45*np.sin(xx/w*23+t*1.3)[...,None]); return np.uint8(np.clip(y,0,1)*255+.5)
def frame(dir_,cam,f):
    """Готовый кадр (RGB uint8) из рендеров; в зоне перехода сводит два слоя."""
    import os,json
    n=f'{int(f):03d}'+(f'_{round((f-int(f))*12):02d}' if f%1 else ''); A,B=[f'{dir_}/{q}{cam}{n}' for q in 'au']; o=[]
    for q in ((A,) if f<148 else (B,) if f>154 else (A,B)):
        if os.path.exists(q+'.exr'): c,p=load(q+'.exr'); j=json.load(open(q+'.json')); o.append((finish(c,p,j,load_mist(q+'.exr') if j['mode']!='above' else None),j))
    if len(o)==2: return cross(o[0][0],o[1][0],o[0][1],o[1][1])
    return o[0][0] if o else None
