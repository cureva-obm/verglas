"""Ровный ход прокрутки: чем быстрее движется картинка на этом участке фильма, тем больше прокрутки ему отдано. Без изломов скорости.
python pace.py [экранов]  -> pace в site/js/film.json: сколько экранов прокрутки пройдено к каждому кадру, начиная с кадра intro"""
import os as _os; _R=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
import sys,os,json,cv2,numpy as np; from concurrent.futures import ThreadPoolExecutor as X; os.chdir(_R); LEN=float(sys.argv[1]) if len(sys.argv)>1 else 9.2; P='site/js/film.json'; J=json.load(open(P)); N=J['n']; I=J['intro']; cv2.setNumThreads(1)
g=lambda f: cv2.cvtColor(cv2.resize(cv2.imread(f'renders/web/d/{f:03d}.webp'),(480,270),interpolation=cv2.INTER_AREA),cv2.COLOR_BGR2GRAY)
with X(4) as p: G=list(p.map(g,range(N)))
def sp(i): w=cv2.DISOpticalFlow_create(1).calc(G[i],G[i+1],None); v=np.hypot(w[...,0],w[...,1])*1600/480; return .5*v.mean()+.5*np.percentile(v,90)
with X(4) as p: v=np.array(list(p.map(sp,range(N-1))))
def soft(a,s): k=np.arange(-int(4*s),int(4*s)+1); q=np.exp(-(k/s)**2/2); return np.convolve(np.pad(a,len(k)//2,'edge'),q/q.sum(),'valid')
w=soft((np.maximum(soft(v,3.2),2.5)/25)**.6,6.); w[-12:]/=np.maximum(.22,np.sqrt(np.arange(11.5,0,-1)/12)); c=np.concatenate([[0],np.cumsum(w[I:])])   # у циферблата камера мягко останавливается: дальше она отъезжает уже в 3D
J['pace']=[round(float(x),4) for x in c/c[-1]*LEN]
sys.path.insert(0,'blender'); import filmjson; filmjson.patch(lambda D: D.update(pace=J['pace'])); q=np.diff(J['pace']); print('кадров на экран: от %.0f до %.0f'%(1/q.max(),1/q.min()),'длина',LEN)
