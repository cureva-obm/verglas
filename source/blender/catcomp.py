"""Цвет и свечение для фотографий каталога.  python catcomp.py папка имена|all -> <папка>/<имя>.png"""
import os as _os; _R=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
import sys,os,glob; sys.path.insert(0,(_R+'/blender')); import cv2,numpy as np,comp,OpenEXR
D=sys.argv[1]; L=[os.path.basename(p)[:-4] for p in sorted(glob.glob(D+'/*.exr'))] if sys.argv[2]=='all' else sys.argv[2].split(',')
for n in L:
    c=OpenEXR.File(f'{D}/{n}.exr',separate_channels=True).parts[0].channels; x=np.stack([next(v.pixels for k,v in c.items() if k.split('.')[-1]==q).astype(np.float32) for q in 'RGB'],-1)
    snow=n in('rime','nunatak','growler','sastrugi'); y=comp.bloom(x,.09 if not snow else .05,1.1 if not snow else 1.5); y=comp.grade(comp.clarity(y,.16,40),1.12 if snow else 1.18 if n=='window' else 1.0,contrast=1.18,sat=1.07,vig=.26,grain=.007,seed=3); cv2.imwrite(f'{D}/{n}.png',y[...,::-1])
