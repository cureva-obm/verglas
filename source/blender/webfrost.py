"""Текстуры инея для сайта из cache/frost_*.npz.
img/frost.webp: три серые плитки сверху вниз: высота льда с прожилками, время замерзания, мелкий кристаллический иней (не каналы: цветность в webp вдвое грубее).  img/edge.webp: маска кромки каталога."""
import os as _os; _R=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
import os; os.chdir(_R); import numpy as np,cv2
z=np.load('cache/frost_window.npz'); p=np.clip(z['p'],0,1); b=z['born'].copy(); H,W=p.shape; c=6; p=p[c:H-c,c:W-c]; b=b[c:H-c,c:W-c]; H,W=p.shape
ice=p>.5; d=cv2.distanceTransform(np.uint8(ice),cv2.DIST_L2,5); un=b<0; b[un]=0
# незамёрзшие просветы закрываются последними, время растекается от соседнего льда
k=cv2.GaussianBlur(np.where(un,0,b),(0,0),6); w=cv2.GaussianBlur((~un).astype(np.float32),(0,0),6); t=np.where(un,np.clip(k/np.maximum(w,1e-3),0,1)*.35+.65,b*.78); t=cv2.GaussianBlur(t.astype(np.float32),(0,0),.7)
# прожилки: лёд замерзал слоями, фронт роста оставляет рельеф
g=cv2.GaussianBlur(b.astype(np.float32),(0,0),.8); ridge=np.clip(1-d/9.,0,1); L=cv2.Laplacian(cv2.GaussianBlur(np.where(un,0,b).astype(np.float32),(0,0),1.6),cv2.CV_32F,ksize=5); L=L/np.percentile(np.abs(L[ice]),97); h=np.clip(.62*np.clip(d/7.,0,1)**.6+.30*np.clip(-L*.5+.35,0,1)+.12*ridge,0,1)*cv2.GaussianBlur(p,(0,0),.7)
r=np.random.default_rng(3); n=np.zeros((H,W),np.float32)     # крупа: ячейки Вороного нескольких размеров
for cells,a in ((9000,.5),(38000,.35),(120000,.25)):
    m=np.ones((H,W),np.uint8); m[r.integers(0,H,cells),r.integers(0,W,cells)]=0; q=cv2.distanceTransform(m,cv2.DIST_L2,5); n+=a*q/np.percentile(q,99)
n=np.clip(n,0,1); o=np.vstack([cv2.resize(q.astype(np.float32),(1536,864),interpolation=cv2.INTER_CUBIC) for q in (h,t,n)]); cv2.imwrite('site/img/frost.webp',np.uint8(np.clip(o,0,1)*255+.5),[cv2.IMWRITE_WEBP_QUALITY,86])
z=np.load('cache/frost_edge.npz'); p=np.clip(z['p'],0,1)[96:-4,44:-44]; h,w=p.shape; p=cv2.resize(p.astype(np.float32),(w*2,h*2),interpolation=cv2.INTER_CUBIC); p=np.clip((cv2.GaussianBlur(p,(0,0),1.1)-.35)/.3,0,1)
p[-6:]=1; a=np.dstack([np.full((*p.shape,3),255,np.uint8),np.uint8(p*255)]); cv2.imwrite('site/img/edge.webp',a,[cv2.IMWRITE_WEBP_QUALITY,60]); print(p.shape,[os.path.getsize(f'site/img/{x}.webp') for x in ('frost','edge')])
cv2.imwrite(os.environ.get('OUT','/tmp')+'/fx.png',np.uint8(np.clip(o,0,1)*255))
