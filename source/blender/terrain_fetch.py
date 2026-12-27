"""Рельеф вокруг Эшинензе (Terrain Tiles on AWS) -> высоты в метрах, сетка .npy"""
import math, sys, numpy as np, cv2, urllib.request, concurrent.futures as cf
LAT,LON,Z,R=46.4985,7.7275,14,4; out=sys.argv[1]
n=2**Z; fx=(LON+180)/360*n; fy=(1-math.asinh(math.tan(math.radians(LAT)))/math.pi)/2*n; X,Y=int(fx),int(fy)
def get(t):
    for k in range(4):
        try: b=urllib.request.urlopen(f'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{Z}/{t[0]}/{t[1]}.png',timeout=20).read(); break
        except Exception as e: err=e
    im=cv2.imdecode(np.frombuffer(b,np.uint8),1)[...,::-1].astype(np.float32); return t,im[...,0]*256+im[...,1]+im[...,2]/256-32768
T=[(x,y) for x in range(X-R,X+R+1) for y in range(Y-R,Y+R+1)]; H=np.zeros(((2*R+1)*256,)*2,np.float32)
with cf.ThreadPoolExecutor(12) as ex:
    for (x,y),h in ex.map(get,T): i,j=y-Y+R,x-X+R; H[i*256:i*256+256,j*256:j*256+256]=h
mpp=40075016.7*math.cos(math.radians(LAT))/n/256; cx,cy=(fx-X+R)*256,(fy-Y+R)*256
np.savez(out,H=H,mpp=mpp,cx=cx,cy=cy); print(H.shape,'м/пикс %.2f'%mpp,'высоты',H.min(),H.max(),'озеро',H[int(cy),int(cx)])
g=cv2.GaussianBlur(H,(0,0),1); gx=np.gradient(g,axis=1)/mpp; gy=np.gradient(g,axis=0)/mpp; s=np.clip((1+gx*.7+gy*.7)/np.sqrt(1+gx**2+gy**2)*.6,0,1)
im=cv2.cvtColor(np.uint8(s*255),cv2.COLOR_GRAY2BGR); lake=np.abs(H-H[int(cy),int(cx)])<1.5; im[lake]=(220,120,40); cv2.circle(im,(int(cx),int(cy)),8,(0,0,255),2); cv2.imwrite(sys.argv[2],cv2.resize(im,(1000,1000),interpolation=cv2.INTER_AREA))
