"""Единый таймлайн: часы, камера, события. Кадры 0..N-1. Используется симуляциями, рендером и сайтом."""
import math
import numpy as np
N=310; INTRO=44; IMPACT=110; CROSS=(148,156); DEEP=236; DIVE=276
PIV=.95   # центр вращения часов: смещение корпуса вдоль оси Z
def ss(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def ss5(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t**3*(t*(t*6-15)+10)
def keys(K,f):
    """Монотонная кубическая интерполяция (без перелётов) по ключам {кадр: значение}."""
    x=np.array(sorted(K),float); y=np.array([K[k] for k in sorted(K)],float); h=np.diff(x); d=np.diff(y)/h; m=np.zeros_like(y)
    for i in range(1,len(x)-1):
        if d[i-1]*d[i]>0: w1,w2=2*h[i]+h[i-1],h[i]+2*h[i-1]; m[i]=(w1+w2)/(w1/d[i-1]+w2/d[i])
    f=min(max(f,x[0]),x[-1]); i=min(max(np.searchsorted(x,f,side='right')-1,0),len(h)-1); t=(f-x[i])/h[i]
    return (2*t**3-3*t*t+1)*y[i]+(t**3-2*t*t+t)*h[i]*m[i]+(-2*t**3+3*t*t)*y[i+1]+(t**3-t*t)*h[i]*m[i+1]
# --- вертикальное движение: зависание -> g -> замедленная съёмка -> вязкое погружение
Z0=8.4; ZI=1.80; F0=58; ZEND=-52.0
def _build():
    v=np.zeros(N+1); a=2*(Z0-ZI)/(IMPACT-F0)**2
    for f in range(N+1):
        if f<F0: v[f]=0
        elif f<IMPACT: v[f]=a*(f-F0)
    vi=a*(IMPACT-F0)
    for f in range(IMPACT,N+1):
        slow=vi*(1-ss(IMPACT-1,IMPACT+7,f))+.118*ss(IMPACT-1,IMPACT+7,f)      # рапид на ударе
        v[f]=slow if f<150 else slow+(1.0-.118)*ss(150,186,f)                 # разгон погружения
    sink=1-ss5(196,258,np.arange(N+1)); v[150:]*=sink[150:]
    z=Z0-np.concatenate([[0],np.cumsum(v)[:-1]]); k=(z[150]-ZEND)/(z[150]-z[-1]); z[150:]=z[150]+(z[150:]-z[150])*(1+(k-1)*ss5(150,250,np.arange(150,N+1))); return z
_Z=_build()
def watch(f):
    """-> (позиция центра, (rx,ry,rz) в градусах). rx=90: циферблат в камеру."""
    i=int(min(max(f,0),N-1)); t=f-i; z=_Z[i]*(1-t)+_Z[min(i+1,N)]*t
    if f<=INTRO: z+=.10*math.sin(f/INTRO*math.pi)
    yaw=keys({0:-40,INTRO:-16,58:4,84:196,IMPACT:338,130:352,150:372,178:446,188:466,214:648,232:702,250:716,DIVE:720,N:720},f)
    pitch=keys({0:90,INTRO:86,70:80,95:74,IMPACT:66,128:58,150:66,175:100,205:78,235:90,DIVE:90,N:90},f)
    roll=keys({0:-7,INTRO:4,75:-10,IMPACT:-13,135:-20,160:6,190:18,215:-10,245:0,N:0},f)
    x=keys({0:0,150:0,190:.5,220:-.3,250:0,N:0},f); return (x,0.,z),(pitch,roll,yaw)
IDLE_T=8.; IDLE_N=64   # парение у первого экрана: замкнутый круг, начинается и кончается ровно в позе кадра INTRO
def idle(u):
    """u: доля круга 0..1 -> (позиция, поворот). Скорости разных осей сдвинуты по фазе, чтобы движение не читалось маятником."""
    (x,y,z),(p,r,w)=watch(INTRO); q=2*math.pi*u; s=lambda a,k=1: math.sin(k*q+a)-math.sin(a)
    return (x+.035*s(.6),y,z+.105*s(-.5)),(p+2.2*s(.9),r-2.6*s(-.35),w+25*s(0)+3.5*s(0,2))
def camera(f,mode='d'):
    """-> позиция, цель, фокусное (сенсор 36 мм по длинной стороне), сдвиг кадра (доля), фокус-дистанция, f-stop"""
    (wx,_,wz),_r=watch(f); m=mode=='m'
    dist=keys({0:17.5,INTRO:9.6,62:9.2,90:10.6,IMPACT:10.0,132:8.0,150:6.6,165:7.4,182:5.4,196:5.6,214:3.9,232:8.0,250:8.9,DIVE:8.3,N-1:1.18},f)
    ang=keys({0:-15,INTRO:0,IMPACT:2,150:0,184:52,212:22,250:0,N:0},f)*math.pi/180
    if m: dist*=keys({0:1.10,INTRO:1.13,IMPACT:1.10,150:1.1,206:1.05,250:1.12,DIVE:1.12,N-1:1.0},f)
    follow=wz
    if f<150: camz=keys({0:7.0,INTRO:8.9,62:8.7,80:6.6,96:3.3,IMPACT:1.55,130:1.35,140:.86,145:.34,147:.17,148:.13,149:.095,150:.06},f)
    if f<150: tz=keys({0:8.9,INTRO:8.12,58:8.05,150:-.55,151:-.65},f) if f<=58 or f>=150 else wz-keys({58:.35,84:.75,99:.80,IMPACT:.25,118:-.55,126:-1.30,140:-2.45,150:-2.72},f)
    else: camz=keys({149:.095,150:.06,151:.022,152:-.016,153:-.055,154:-.105,155:-.19,156:-.36,157:-.64,163:follow+1.2,180:follow+.9,206:follow-.5,232:follow+.4,252:follow+.1,DIVE:follow+.02,N-1:follow},f); tz=keys({150:-.55,154:-1.6,165:follow+.1,206:follow+.1,250:follow+.35,DIVE:follow+.10,N-1:follow},f)
    pos=np.array([wx*ss(150,200,f)-dist*math.sin(ang),-dist*math.cos(ang),camz]); tgt=np.array([wx*ss(150,200,f),0,tz])
    if 150<f<DIVE:   # макропролёт: взгляд переходит на корпус
        a,b,c=[math.radians(q) for q in _r]; k=.95*PIV*ss(168,186,f)*(1-ss(214,238,f)); n=np.array([math.cos(c)*math.sin(b)*math.cos(a)+math.sin(c)*math.sin(a),math.sin(c)*math.sin(b)*math.cos(a)-math.cos(c)*math.sin(a),math.cos(b)*math.cos(a)]); tgt=tgt+n*k; pos=pos+n*k*.8
    if f>DIVE: tgt[1]=-PIV*ss5(DIVE,DIVE+14,f)
    if f>DIVE: pos[1]-=PIV*ss5(DIVE,N-1,f)*.95
    lens=keys({0:31,INTRO:37,IMPACT:33,150:30,182:40,214:46,232:36,DIVE:38,N-1:40},f)
    sx=keys({0:.0,INTRO:-.17,70:-.10,96:0,IMPACT:0,230:0,250:0,DIVE:0,N:0},f); sy=0.
    if m: sx=0.; sy=keys({0:-.10,INTRO:-.13,80:-.05,IMPACT:.02,150:0,230:0,246:-.10,DIVE:-.08,N-1:0},f); lens*=keys({0:.98,INTRO:1.0,IMPACT:1.0,N:1.0},f)
    foc=float(np.linalg.norm(pos-np.array([wx,-.6,wz]))); 
    if IMPACT-6<f<150: foc=foc*(1-ss(128,140,f))+float(np.linalg.norm(pos-np.array([0,-1.2,0])))*ss(128,140,f)
    fs=keys({0:1.0,INTRO:.75,96:.9,IMPACT:1.4,150:1.4,190:.8,206:.55,232:1.4,DIVE:1.6,N-1:2.8},f); return pos,tgt,lens,(sx,sy),max(foc,.4),fs
def cross_z(f): return float(camera(f)[0][2])   # высота объектива над водой: нужна сборке для линии воды
def depth_m(f): return max(0.,-watch(f)[0][2]*3.9)
if __name__=='__main__':
    for f in range(0,N,10): (x,y,z),r=watch(f); p,t,l,s,fo,fs=camera(f); print(f,'z %.2f'%z,'rot',[round(q) for q in r],'cam',np.round(p,2),'tgt',np.round(t,2),'L%.0f'%l)
