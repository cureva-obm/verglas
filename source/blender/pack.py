"""Упаковка кадров для сайта: renders/web/<cam>/*.webp -> site/frames/<cam>/pNN.webp. В пакете несколько WebP подряд (файл открывается как первый кадр),
размеры кадров лежат в site/js/film.json. Меньше запросов к серверу, порядок пакетов = порядок загрузки.   python pack.py d|m"""
import os as _os; _R=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
import sys,os,glob,shutil,io; os.chdir(_R); sys.path.insert(0,'blender'); import json,numpy as np; from PIL import Image; from concurrent.futures import ThreadPoolExecutor; import motion
cam=sys.argv[1]; W=f'renders/web/{cam}'; S=f'site/frames/{cam}'; P='site/js/film.json'; J=json.load(open(P)); C=J[cam]; N=J['n']; I=J['intro']; miss=set(C['miss'])
name=lambda i,k: f'{int(i):03d}'+(f'-{round((i-int(i))*k)}' if i%1 else '')
ALL=[f for f in range(N) if f not in miss]; assert all(os.path.exists(f'{W}/{name(f,1)}.webp') for f in ALL)
near=lambda f: min(ALL,key=lambda x:(abs(x-f),x)); packs=[]; seen=set()
def put(fs,n,extra=0,k=1):
    fs=[f for f in fs if f not in seen]; seen.update(fs)
    for q in range(0,len(fs),n): packs.append((fs[q:q+n],extra,k))
put([f for f in ALL if f<=11],6); first=len(packs); put([f for f in ALL if f<=I],11); put([near(f) for f in range(I+4,N,16)]+[ALL[-1]],9); lead=len(packs)
A=[]; B=[]
for f in ALL:
    if f>I and f not in seen: (A if not A or f-A[-1]>=2 else B).append(f)
put(A,8); put(B,8,1)
for a,b,k in C.get('sub',[]): put([a+q/k for q in range((b-a)*k) if q%k],12,1,k)
for f in glob.glob(S+'/*.webp'): os.remove(f)
# карта движения каждого кадра: сверху сдвиг к следующему, снизу к предыдущему
O=[f for f,_ in motion.frames(cam)]; nx=dict(zip(O[:-1],O[1:])); pv=dict(zip(O[1:],O[:-1])); MD=f'renders/motion/{cam}/'; blank=None
def mot(f):
    z1=np.load(MD+f'{motion.tag(f)}-{motion.tag(nx[f])}.npz') if f in nx else None; z0=np.load(MD+f'{motion.tag(pv[f])}-{motion.tag(f)}.npz') if f in pv else None
    a,sa=(z1['ab'],z1['sa']) if z1 else (np.zeros_like(z0['ba']),[0,0,1e-3]); b,sb=(z0['ba'],z0['sb']) if z0 else (np.zeros_like(a),[0,0,1e-3]); q=io.BytesIO(); Image.fromarray(np.vstack([a,b])[...,::-1]).save(q,'WEBP',lossless=True,quality=80,method=4,exact=True); return q.getvalue(),[float(f'{v:.4g}') for v in (*sa,*sb)]
with ThreadPoolExecutor(4) as ex: MO=dict(zip(O,ex.map(mot,O)))
import hashlib; TAG='p'+hashlib.md5(b''.join(open(f'{W}/{name(f,k)}.webp','rb').read()+MO[f][0] for fs,x,k in packs for f in fs)).hexdigest()[:4]+'-'; C['tag']=TAG   # новое содержимое получает новое имя: кэш браузера не смешает старое с новым
L=[]
for i,(fs,x,k) in enumerate(packs):
    D=[open(f'{W}/{name(f,k)}.webp','rb').read() for f in fs]; M=[MO[f] for f in fs]; open(f'{S}/{TAG}{i:02d}.webp','wb').write(b''.join(d+m[0] for d,m in zip(D,M))); L.append({'f':fs,'s':[len(d) for d in D],'m':[len(m[0]) for m in M],'k':[m[1] for m in M],**({'x':1} if x else {})})
if 'idle' in C:   # парение у первого экрана: сначала настоящие кадры, потом доли
    K=C['idle']['k']; M=C['idle']['n']; Z=[]; o=[(i,0) for i in range(0,M,K)]+[(i,1) for i in range(M) if i%K]
    for x in (0,1):
        q=[i for i,e in o if e==x]
        for a in range(0,len(q),16):
            fs=q[a:a+16]; D=[open(f'{W}/i{f:03d}.webp','rb').read() for f in fs]; open(f'{S}/i{len(Z):02d}.webp','wb').write(b''.join(D)); Z.append({'f':fs,'s':[len(d) for d in D],**({'x':1} if x else {})})
    C['idle']['packs']=Z; [shutil.copy(f'{W}/{q}.webp',f'{S}/{q}.webp') for q in ('mist','sil','back')]; print(cam,'парение: пакетов',len(Z),'МБ %.1f'%(sum(map(sum,(p['s'] for p in Z)))/1e6))
for f in (I,128,260): shutil.copy(f'{W}/{near(f):03d}.webp',f'{S}/{f:03d}.webp')   # неподвижные кадры для версии без анимации
C['packs']=L; C['lead']=lead
C['flow']=1; import filmjson; filmjson.patch(lambda D: D[cam].update({k:C[k] for k in ('packs','lead','flow','idle','tag') if k in C})); print(cam,'карты МБ %.1f'%(sum(len(m[0]) for m in MO.values())/1e6),'пакетов',len(L),'начальных',lead,'кадров',sum(len(p['f']) for p in L),'МБ %.1f'%(sum(map(sum,(p['s'] for p in L)))/1e6),'наибольший %.2f'%(max(sum(p['s']) for p in L)/1e6))
