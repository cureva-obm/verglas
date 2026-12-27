"""Фотографии каталога для сайта: renders/catalog/<имя>.png -> site/img/cat/<имя>.webp (1600 точек), -m.webp (960) и -s.webp (480); window.png -> site/img/window.webp"""
import os as _os; _R=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
import os,sys,glob,cv2; os.chdir(_R); os.makedirs('site/img/cat',exist_ok=True); n=0
for p in sorted(glob.glob((sys.argv[1] if len(sys.argv)>1 else 'renders/catalog')+'/*.png')):
    k=os.path.basename(p)[:-4]; i=cv2.imread(p); w=lambda o,q,a: cv2.imwrite(o,a,[cv2.IMWRITE_WEBP_QUALITY,q])
    if k=='window': w('site/img/window.webp',86,i)
    else: w(f'site/img/cat/{k}.webp',80 if i.shape[1]>1200 else 84,i); w(f'site/img/cat/{k}-m.webp',82,i if i.shape[1]==960 else cv2.resize(i,(960,1200),interpolation=cv2.INTER_AREA)); w(f'site/img/cat/{k}-s.webp',82,cv2.resize(i,(480,600),interpolation=cv2.INTER_AREA))
    n+=1
print('готово',n)
