"""Реальный рельеф -> детализация (гребни, гидроэрозия) -> полярная сетка под камеру.
Мир: +Y направление взгляда, z=0 поверхность озера, 1 км = KM единиц."""
import numpy as np, cv2, sys, time
from numba import njit, prange
VZ=.86; SH=int(sys.argv[8]) if len(sys.argv)>8 else 340; KM=88.0; az=float(sys.argv[1]); out=sys.argv[2]; NA=int(sys.argv[3]); NR=int(sys.argv[4]); drops=int(sys.argv[5]) if len(sys.argv)>5 else 700000
D=np.load('cache/terrain.npz'); H=D['H']; mpp=float(D['mpp']); px,py=(float(sys.argv[6]),float(sys.argv[7])) if len(sys.argv)>7 else (1112.,1272.)
@njit(cache=True)
def hsh(i,j,s):
    n=(i*374761393+j*668265263+s*1274126177)&0xffffffff; n=((n^(n>>13))*1274126177)&0xffffffff; return ((n^(n>>16))&0xffffff)/16777215.0
@njit(cache=True)
def vn(x,y,s):
    i=int(np.floor(x)); j=int(np.floor(y)); u=x-i; v=y-j; u=u*u*u*(u*(u*6-15)+10); v=v*v*v*(v*(v*6-15)+10)
    a=hsh(i,j,s); b=hsh(i+1,j,s); c=hsh(i,j+1,s); d=hsh(i+1,j+1,s); return (a+(b-a)*u)+((c+(d-c)*u)-(a+(b-a)*u))*v
@njit(cache=True)
def ridged(x,y,o,s):
    a=1.;t=0.;w=1.;n=0.
    for k in range(o):
        q=1-abs(2*vn(x,y,s+k)-1); q=q*q*w; w=min(1.,max(0.,q*1.8)); t+=q*a; n+=a; a*=.5; x,y=(x*1.6+y*1.2)+17.3,(-x*1.2+y*1.6)+9.1
    return t/n
@njit(cache=True)
def fbm(x,y,o,s):
    a=1.;t=0.;n=0.
    for k in range(o): t+=(2*vn(x,y,s+k)-1)*a; n+=a; a*=.5; x,y=(x*1.6+y*1.2)+5.7,(-x*1.2+y*1.6)+3.3
    return t/n
@njit(parallel=True,cache=True)
def detail(h,cell,lake):
    n,m=h.shape; o=h.copy()
    for i in prange(1,n-1):
        for j in range(1,m-1):
            gx=(h[i,j+1]-h[i,j-1])/(2*cell); gy=(h[i+1,j]-h[i-1,j])/(2*cell); s=np.sqrt(gx*gx+gy*gy); x=j*cell; y=i*cell
            wx=x+60*fbm(x/300,y/300,3,50); wy=y+60*fbm(x/300,y/300,3,60)
            k=min(1.,max(0.,(s-.25)/.9)); o[i,j]=h[i,j]+(ridged(wx/520,wy/520,8,1)-.42)*(70+230*k)*min(1.,max(0.,(h[i,j]-lake)/220))
    return o
@njit(cache=True)
def erode(h,N,seed,cell):
    np.random.seed(seed); n,m=h.shape
    for d in range(N):
        x=np.random.random()*(m-4)+1; y=np.random.random()*(n-4)+1; dx=dy=0.; v=1.; w=1.; sed=0.
        for s in range(70):
            i=int(y); j=int(x); u=x-j; t=y-i; a=h[i,j]; b=h[i,j+1]; c=h[i+1,j]; e=h[i+1,j+1]
            gx=(b-a)*(1-t)+(e-c)*t; gy=(c-a)*(1-u)+(e-b)*u; z=a*(1-u)*(1-t)+b*u*(1-t)+c*(1-u)*t+e*u*t
            dx=dx*.08-gx*.92; dy=dy*.08-gy*.92; L=np.sqrt(dx*dx+dy*dy)
            if L<1e-9: break
            dx/=L; dy/=L; X=x+dx; Y=y+dy
            if X<1 or Y<1 or X>=m-3 or Y>=n-3: break
            I=int(Y); J=int(X); U=X-J; V=Y-I; z2=h[I,J]*(1-U)*(1-V)+h[I,J+1]*U*(1-V)+h[I+1,J]*(1-U)*V+h[I+1,J+1]*U*V; dh=z2-z
            cap=max(-dh/cell,.02)*v*w*6
            if sed>cap or dh>0: q=min(dh,sed) if dh>0 else (sed-cap)*.3; sed-=q
            else: q=-min((cap-sed)*.3,-dh*.6); sed-=q
            h[i,j]+=q*(1-u)*(1-t); h[i,j+1]+=q*u*(1-t); h[i+1,j]+=q*(1-u)*t; h[i+1,j+1]+=q*u*t
            v=np.sqrt(max(0.,v*v-dh/cell*2)); v=min(v,6.); w*=.985; x=X; y=Y
@njit(parallel=True,cache=True)
def polar(h,cell,ox,oy,ca,sa,A,Rr,KMu,lake,cyw,VZ):
    P=np.empty((len(Rr),len(A),3),np.float32); n,m=h.shape
    for i in prange(len(Rr)):
        for j in range(len(A)):
            wx=Rr[i]*np.sin(A[j]); wy=cyw+Rr[i]*np.cos(A[j]); mx=wx/KMu*1000; my=wy/KMu*1000
            e=my*sa+mx*ca; s=-(my*ca-mx*sa); X=min(max(ox+e/cell,1.),m-3.); Y=min(max(oy+s/cell,1.),n-3.)   # север вверх
            I=int(Y); J=int(X); U=X-J; V=Y-I; z=(h[I,J]*(1-U)*(1-V)+h[I,J+1]*U*(1-V)+h[I+1,J]*(1-U)*V+h[I+1,J+1]*U*V)-lake
            f=min(1.,max(0.,z/25)); z+=f*((ridged(mx/38,my/38,6,7)-.4)*17+fbm(mx/9,my/9,4,11)*2.2)
            P[i,j,0]=wx; P[i,j,1]=wy; P[i,j,2]=z*KMu/1000*VZ
    return P
t=time.time(); half=560; c=H[int(py)-half:int(py)+half,int(px)-half+SH:int(px)+half+SH].copy(); ox,oy=(half-SH+px%1),(half+py%1)
lake=float(np.median(c[int(oy)-3:int(oy)+3,int(ox)-3:int(ox)+3])); mask=(np.abs(c-lake)<1.2).astype(np.uint8); _,lb=cv2.connectedComponents(mask); mask=(lb==lb[int(oy),int(ox)]).astype(np.float32)
c=cv2.medianBlur(c,5); f=2.6; h=cv2.resize(c,None,fx=f,fy=f,interpolation=cv2.INTER_CUBIC); h=cv2.GaussianBlur(h,(0,0),3.0); cell=mpp/f; ox*=f; oy*=f
mk=cv2.GaussianBlur(cv2.resize(mask,h.shape[::-1],interpolation=cv2.INTER_LINEAR),(0,0),5)
h=detail(h.astype(np.float64),cell,lake); erode(h,drops,3,cell); h=.75*h+.25*cv2.GaussianBlur(h,(0,0),1.0)
yy,xx=np.mgrid[0:h.shape[0],0:h.shape[1]]; w=np.clip(mk*2.2,0,1); h=h*(1-w)+(lake-14)*w; h=np.where(w<.98,np.maximum(h,lake-14),h)
print('рельеф %.1f c'%(time.time()-t),h.shape,'озеро',lake)
a=np.radians(az); ca,sa=np.cos(a),np.sin(a); A=np.radians(np.linspace(-62,62,NA)); Rr=np.geomspace(16,640,NR); P=polar(h,cell,ox,oy,ca,sa,A,Rr,KM,lake,-10.,VZ)
np.save(out,P); print('сетка',P.shape,'z max %.0f'%P[...,2].max(),'%.1f c'%(time.time()-t))
