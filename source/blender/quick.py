import os as _os; _R=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
import sys,json; sys.path.insert(0,(_R+'/blender')); import comp,cv2,numpy as np
o=[]
for f in sys.argv[2:]:
    c,p=comp.load(f); j=json.load(open(f[:-4]+'.json')); o.append(comp.finish(c,p,j,comp.load_mist(f) if j['mode']!='above' else None)[...,::-1])
h=max(x.shape[0] for x in o); n=len(o); k=1 if n<4 and o[0].shape[1]>o[0].shape[0] else (2 if n<=6 and o[0].shape[1]>o[0].shape[0] else 3 if o[0].shape[1]>o[0].shape[0] else 6)
while len(o)%k: o.append(np.zeros_like(o[0]))
cv2.imwrite(sys.argv[1],np.vstack([np.hstack(o[i:i+k]) for i in range(0,len(o),k)]))
