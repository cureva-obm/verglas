"""Тяжёлые данные проекта в сжатом виде, чтобы они помещались в репозиторий.
python blender/archive.py pack ПАПКА    -> сжимает cache/water и renders/master в ПАПКА/water, ПАПКА/master
python blender/archive.py unpack ПАПКА  -> возвращает их на место, после этого работают assemble.py, pack.py и сцена разлома
Вода: координаты округлены до 0,00001 (часы в сцене размером около 2). Кадры: WebP без потерь."""
import sys,os,glob,lzma,struct; os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import numpy as np,cv2; from concurrent.futures import ThreadPoolExecutor as X
Q=1e-5; zig=lambda x:((x<<1)^(x>>31)).astype(np.uint32); zag=lambda u:((u>>1)^(~(u&1)+1)).astype(np.int32)
def planes(a): return b''.join(zig(a[:,k]).view(np.uint8).reshape(-1,4)[:,j].tobytes() for k in range(3) for j in range(4))
def back(b,n): return np.stack([zag(np.stack([np.frombuffer(b,np.uint8,n,(k*4+j)*n) for j in range(4)],1).copy().view(np.uint32)[:,0]) for k in range(3)],1)
def water_in(f,o):
    if os.path.exists(o): return
    d=np.load(f); v=np.round(d['v'].astype(np.float64)/Q).astype(np.int32); t=d['f'].astype(np.int32); dv=np.diff(v,axis=0,prepend=np.zeros((1,3),np.int32)).astype(np.int32); g=np.stack([np.diff(t[:,0],prepend=np.int32(0)),t[:,1]-t[:,0],t[:,2]-t[:,0]],1).astype(np.int32)
    open(o+'.tmp','wb').write(struct.pack('<II',len(v),len(t))+lzma.compress(planes(dv)+planes(g),preset=6)); os.replace(o+'.tmp',o)
def water_out(f,o):
    b=open(f,'rb').read(); n,m=struct.unpack('<II',b[:8]); b=lzma.decompress(b[8:]); v=np.cumsum(back(b[:12*n],n),axis=0,dtype=np.int64); g=back(b[12*n:],m); a=np.cumsum(g[:,0],dtype=np.int64); np.savez_compressed(o,v=(v*Q).astype(np.float32),f=np.stack([a,a+g[:,1],a+g[:,2]],1).astype(np.int32))
def pic(f,o):
    if not os.path.exists(o): im=cv2.imread(f); e=cv2.imencode('.webp' if o.endswith('webp') else '.png',im,[cv2.IMWRITE_WEBP_QUALITY,101] if o.endswith('webp') else [])[1]; open(o,'wb').write(e.tobytes())
if __name__=='__main__':
    P=sys.argv[2]; pack=sys.argv[1]=='pack'; J=[]
    for a,b,x,y,fn in [('cache/water',P+'/water','npz','xz',(water_in,water_out)),('renders/master/d',P+'/master/d','png','webp',(pic,pic)),('renders/master/m',P+'/master/m','png','webp',(pic,pic))]:
        s,o,i,j=(a,b,x,y) if pack else (b,a,y,x); os.makedirs(o,exist_ok=True); J+=[(fn[0 if pack else 1],f,f'{o}/{os.path.basename(f).rsplit(".",1)[0]}.{j}') for f in sorted(glob.glob(f'{s}/*.{i}'))]
    with X(4) as ex: n=len(list(ex.map(lambda q:q[0](q[1],q[2]),J))); print('готово файлов:',n)
