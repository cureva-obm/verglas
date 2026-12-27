"""Данные для сайта: положение циферблата в кадре, камера финального подлёта, глубина."""
import json,math,numpy as np,timeline as T
def proj(mode,W,H):
    o=[]
    for f in range(T.N):
        (x,y,z),r=T.watch(f); p,t,L,(sx,sy),foc,fs=T.camera(f,mode); fw=t-p; fw/=np.linalg.norm(fw); rt=np.cross(fw,[0,0,1]); rt/=np.linalg.norm(rt); up=np.cross(rt,fw); s=18/L; tx,ty=(s,s*H/W) if W>=H else (s*W/H,s); m=max(tx,ty)*2
        a,b,c=[math.radians(q) for q in r]; n=np.array([math.cos(c)*math.sin(b)*math.cos(a)+math.sin(c)*math.sin(a),math.sin(c)*math.sin(b)*math.cos(a)-math.cos(c)*math.sin(a),math.cos(b)*math.cos(a)]); d=np.array([x,y,z])+n*T.PIV-p; k=d@fw; u=((d@rt)/k-sx*m)/tx*.5+.5; v=.5-((d@up)/k-sy*m)/ty*.5; R=.846/k/tx*.5
        o.append([round(float(q),4) for q in (u,v,R)])
    f0=T.DIVE; cam=[[round(float(T.camera(f,mode)[0][1]*-1),4),round(18/T.camera(f,mode)[2],5),round(T.camera(f,mode)[3][1],4)] for f in range(f0,T.N)]; return dict(w=W,h=H,dial=o,dive=cam)
json.dump(dict(n=T.N,intro=T.INTRO,impact=T.IMPACT,cross=T.CROSS,deep=T.DEEP,dive=T.DIVE,piv=T.PIV,depth=[round(float(-T.watch(f)[0][2]),2) for f in range(T.N)],d=proj('d',1600,900),m=proj('m',810,1440)),open('../site/js/film.json','w'),separators=(',',':'))
