"""Мягкие тени на циферблате от меток, камней и стенки корпуса: у диска нет вершин в середине, поэтому тени кладём картой.
python dialao.py cache/watch_ao.glb site/img/dial-ao.webp"""
import sys,json,struct,numpy as np,cv2; from embreex import rtcore_scene as rs; from embreex.mesh_construction import TriangleMesh
b=open(sys.argv[1],'rb').read(); n=struct.unpack('<I',b[12:16])[0]; J=json.loads(b[20:20+n]); B=b[28+n:]
def acc(i):
    a=J['accessors'][i]; v=J['bufferViews'][a['bufferView']]; t={5126:np.float32,5123:np.uint16,5121:np.uint8,5125:np.uint32}[a['componentType']]; k={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']]; return np.frombuffer(B,t,a['count']*k,v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,k)
MOV=('Hand','Tourbillon','Balance','Rotor'); T=[]; D=None
def walk(i,M,skip):
    global D
    q=J['nodes'][i]; m=np.eye(4)
    if 'matrix' in q: m=np.array(q['matrix']).reshape(4,4).T
    else:
        x,y,z,w=q.get('rotation',[0,0,0,1]); R=np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]]); m[:3,:3]=R*np.array(q.get('scale',[1,1,1])); m[:3,3]=q.get('translation',[0,0,0])
    M=M@m; skip=skip or q.get('name','').startswith(MOV)
    if 'mesh' in q and not skip:
        for p in J['meshes'][q['mesh']]['primitives']:
            k=J['materials'][p['material']]['name'].split('.')[0]; P=acc(p['attributes']['POSITION'])@M[:3,:3].T+M[:3,3]
            if k=='Dial': D=(P,acc(p['attributes']['TEXCOORD_0']))
            elif k!='Sapphire': T.append(P[acc(p['indices'])[:,0]].reshape(-1,3,3))
    for c in q.get('children',[]): walk(c,M,skip)
for r in J['scenes'][0]['nodes']: walk(r,np.eye(4),False)
T=np.concatenate(T).astype(np.float32); P,U=D; A=np.linalg.lstsq(np.c_[U,np.ones(len(U))],P[:,[0,2]],rcond=None)[0]; top=P[:,1].max(); print('развёртка, ошибка',np.abs(np.c_[U,np.ones(len(U))]@A-P[:,[0,2]]).max().round(5),'верх',top.round(4),'треугольников',len(T))
S=rs.EmbreeScene(); TriangleMesh(S,T); N,K,FAR=640,48,.42; g=(np.arange(N)+.5)/N; uv=np.stack(np.meshgrid(g,g),-1).reshape(-1,2); xz=np.c_[uv,np.ones(len(uv))]@A; ok=np.hypot(xz[:,0],xz[:,1])<.84; q=xz[ok]; o=np.c_[q[:,0],np.full(len(q),top+.0012),q[:,1]].astype(np.float32); s=np.zeros(len(q)); rot=np.random.default_rng(2).random(len(q))*2*np.pi
for i in range(K):
    r=np.sqrt((i+.5)/K); f=i*2.39996+rot; d=np.c_[np.cos(f)*r,np.full(len(q),np.sqrt(1-r*r)),np.sin(f)*r].astype(np.float32); t=S.run(o,d,query='DISTANCE'); s+=np.clip(t/FAR,0,1)**.7
M=np.ones(N*N,np.float32); M[ok]=s/K; M=cv2.GaussianBlur(M.reshape(N,N),(0,0),1.3); print('открытость',np.percentile(M[ok.reshape(N,N)],[1,5,50,95]).round(2)); cv2.imwrite(sys.argv[2],cv2.cvtColor(np.uint8(np.clip(M,0,1)*255+.5),cv2.COLOR_GRAY2BGR),[cv2.IMWRITE_WEBP_QUALITY,88])
