"""Кадры покоя в 2560x1440: когда зритель перестаёт листать, поверх кадра фильма проявляется этот, без смаза и вдвое чётче.
python hqframes.py d [качество]   renders/hq/*.exr -> site/frames/<cam>q/NNN.webp, список в site/js/film.json (hq)"""
import os as _os; _R=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
import sys,os,glob; os.chdir(_R); sys.path.insert(0,'blender'); import json,cv2,comp
cam=sys.argv[1]; Q=int(sys.argv[2]) if len(sys.argv)>2 else 84; R='renders/hq'; S=f'site/frames/{cam}q'; os.makedirs(S,exist_ok=True); H=[]; mb=0
for p in sorted(glob.glob(f'{R}/[au]{cam}[0-9][0-9][0-9].exr')):
    f=int(p[-7:-4])
    if 148<=f<=154: continue   # здесь кадр сводится из двух слоёв
    o=f'{S}/{f:03d}.webp'
    if not os.path.exists(o) or os.path.getmtime(o)<os.path.getmtime(p): cv2.imwrite(o,comp.frame(R,cam,f)[...,::-1],[cv2.IMWRITE_WEBP_QUALITY,Q])
    H.append(f); mb+=os.path.getsize(o)/1e6
Z='site/js/film.json'; G=json.load(open(Z)); G[cam]['hq']=sorted(set(H)); json.dump(G,open(Z+'.new','w'),separators=(',',':')); os.replace(Z+'.new',Z); print(cam,'кадров покоя',len(H),'МБ %.1f'%mb)
