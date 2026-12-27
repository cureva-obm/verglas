"""Настоящие промежуточные кадры (scene.py frac=2|3) -> кадры сайта renders/web/<cam>/NNN-q.webp и список участков sub в site/js/film.json.
В список попадает только промежуток между целыми кадрами, где готовы все доли.   python subreal.py d|m [качество]"""
import os as _os; _R=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
import sys,os,json; os.chdir(_R); sys.path.insert(0,'blender'); import cv2,comp; from motion import tag; from concurrent.futures import ProcessPoolExecutor as X
cam=sys.argv[1]; Q=int(sys.argv[2]) if len(sys.argv)>2 else 80; R='renders/final'; WE=f'renders/web/{cam}'; P='site/js/film.json'
def one(x):
    f,q,k=x; n=f'{WE}/{f:03d}-{q}.webp'; s=f'{R}/u{cam}{tag(f+q/k)}.exr'
    if not os.path.exists(n) or os.path.getmtime(n)<os.path.getmtime(s): cv2.setNumThreads(1); cv2.imwrite(n,comp.frame(R,cam,f+q/k)[...,::-1],[cv2.IMWRITE_WEBP_QUALITY,Q]); return 1
    return 0
if __name__=='__main__':
    J=json.load(open(P)); miss=set(J[cam]['miss']); G=[]
    for f in range(155,J['n']-1):
        k=next((k for k in (3,2) if f not in miss and f+1 not in miss and all(os.path.exists(f'{R}/u{cam}{tag(f+q/k)}.exr') for q in range(1,k))),0)
        if k: G[-1].__setitem__(1,f+1) if G and G[-1][1]==f and G[-1][2]==k else G.append([f,f+1,k])
    with X(3) as p: n=sum(p.map(one,[(f,q,k) for a,b,k in G for f in range(a,b) for q in range(1,k)]))
    import filmjson; filmjson.patch(lambda J: J[cam].update(sub=[s for s in J[cam]['sub'] if s[0]==148]+G)); print(cam,'участки',G,'новых',n)
