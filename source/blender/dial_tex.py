"""Текстуры циферблата: цвет (фюме + печать), нормали (гильоше), шероховатость."""
import numpy as np, cv2, sys, os
from PIL import Image, ImageDraw, ImageFont
out=sys.argv[1]; N=int(sys.argv[2]) if len(sys.argv)>2 else 4096
os.makedirs(out,exist_ok=True)
y,x=np.mgrid[0:N,0:N].astype(np.float32); u=(x+.5)/N*2-1; v=1-(y+.5)/N*2
r=np.hypot(u,v); th=np.arctan2(v,u)
# фланке-гильоше: волны от центра, амплитуда растёт к краю
h=np.sin(120*th+5.2*np.sin(r*46))*np.clip(r*2.6,0,1)
h+=.35*np.sin(r*46*1.0+np.pi/2)
h*=np.clip((.765-r)/.02,0,1)*np.clip((r-.055)/.02,0,1)
ring=(r>.785)&(r<.955); h=np.where(ring,.45*np.sin(r*900),h)   # азюраж на часовом кольце
h=cv2.GaussianBlur(h.astype(np.float32),(0,0),N/4096*.9)
s=N/4096*5.0; gx=cv2.Sobel(h,cv2.CV_32F,1,0,ksize=3)/8*s; gy=cv2.Sobel(h,cv2.CV_32F,0,1,ksize=3)/8*s
nz=1/np.sqrt(gx*gx+gy*gy+1); nrm=np.stack([-gx*nz,gy*nz,nz],-1)
Image.fromarray(np.uint8(np.clip(nrm*.5+.5,0,1)*255)).save(f'{out}/dial_normal.png')
def srgb(c): c=np.clip(c,0,1); return np.where(c<=.0031308,c*12.92,1.055*c**(1/2.4)-.055)
def dial(name,c0,c1,ink):
    t=np.clip((r-.10)/.72,0,1); t=t*t*(3-2*t)
    col=np.array(c0)*(1-t)[...,None]+np.array(c1)*t[...,None]
    im=Image.fromarray(np.uint8(srgb(col)*255)); d=ImageDraw.Draw(im); C=N/2; k=tuple(int(255*q) for q in srgb(np.array(ink)))
    def tick(a,r0,r1,w):
        ca,sa=np.sin(a),-np.cos(a); px,py=-sa,ca; w=w*N/2; p=[]
        for R,sg in ((r0,1),(r1,1),(r1,-1),(r0,-1)): p.append((C+R*C*ca+sg*w*px,C+R*C*sa+sg*w*py))
        d.polygon(p,fill=k)
    for i in range(300):
        a=i*2*np.pi/300
        if i%25==0: tick(a,.865,.93,.0045)
        elif i%5==0: tick(a,.885,.93,.0026)
        else: tick(a,.908,.93,.0011)
    F='/usr/share/fonts/opentype/inter/InterDisplay-Medium.otf'
    f=ImageFont.truetype(F,int(N*.0155))
    for m in range(5,65,5):
        a=m*2*np.pi/60; t=Image.new('L',(int(N*.06),)*2,0); td=ImageDraw.Draw(t); td.text((t.width/2,t.height/2),f'{m:02d}',font=f,fill=255,anchor='mm')
        t=t.rotate(-np.degrees(a)+(180 if 15<m<45 else 0),resample=Image.BICUBIC); px=C+.836*C*np.sin(a); py=C-.836*C*np.cos(a)
        im.paste(k,(int(px-t.width/2),int(py-t.height/2)),t)
    def spaced(txt,cy,size,gap):
        f=ImageFont.truetype(F,int(N*size)); w=[f.getlength(c) for c in txt]; g=N*gap; X=C-(sum(w)+g*(len(txt)-1))/2
        for c,q in zip(txt,w): d.text((X,C-cy*C),c,font=f,fill=k,anchor='lm'); X+=q+g
    spaced('AUTOMATIC',.315,.0165,.0062); spaced('TOURBILLON',.262,.0098,.0046)
    im.save(f'{out}/dial_{name}.png')
gold=(.80,.60,.38); ivory=(.80,.76,.68); silver=(.72,.75,.78)
dial('burgundy',(.30,.012,.030),(.020,.0015,.004),gold)
if '--all' in sys.argv:
    dial('obsidian',(.030,.030,.034),(.004,.004,.005),gold)
    dial('glacier',(.10,.33,.46),(.006,.030,.060),silver)
    dial('ivory',(.80,.76,.67),(.60,.54,.44),(.10,.07,.05))
