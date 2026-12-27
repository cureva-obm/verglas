import os as _os; _R=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
import sys; sys.path.insert(0,(_R+'/blender')); import comp,cv2,numpy as np   # quickf.py OUT dir cam cols f1 f2 ...
o=[comp.frame(sys.argv[2],sys.argv[3],int(f)) for f in sys.argv[5:]]; o=[x[...,::-1] for x in o if x is not None]; k=int(sys.argv[4])
while len(o)%k: o.append(np.zeros_like(o[0]))
cv2.imwrite(sys.argv[1],np.vstack([np.hstack(o[i:i+k]) for i in range(0,len(o),k)]))
