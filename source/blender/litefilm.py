"""Лёгкая копия вертикального фильма для Android и медленной сети: те же пакеты и те же кадры, картинка 576x1024, карта движения вдвое реже по каждой стороне.
python litefilm.py film   -> site/frames/ms/  + film.json m.lite, чёткие кадры для остановок site/frames/mq/NNN.webp (m.hq)
python litefilm.py parts  -> site/frames/parts-ms/ + parts.json m.lite"""
import os as _os; _R=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
import sys,os,io,json,hashlib,shutil; os.chdir(_R); sys.path.insert(0,'blender'); import numpy as np,cv2; from PIL import Image; from concurrent.futures import ProcessPoolExecutor as X
def half(a):
    """из четырёх клеток остаётся та, чью глубину разделяет большинство; при равенстве ближняя. На границе доверие берётся наименьшее"""
    h,w=a.shape[:2]; b=a[:h//2*2,:w//2*2].reshape(h//2,2,w//2,2,3).transpose(0,2,1,3,4).reshape(h//2,w//2,4,3).astype(int); q=(b[...,0]+0)//6; t=b[...,0]-q*6; n=(np.abs(q[...,None]-q[...,None,:])<=1).sum(-1); i=np.argmax(n*1000+q*4+t,-1)[...,None]
    o=np.take_along_axis(b,i[...,None],2)[:,:,0]; same=np.abs(q-np.take_along_axis(q,i,2))<=1; k=same.sum(-1)[...,None]; m=np.round((b[...,1:]*same[...,None]).sum(2)/k); o[...,1:]=np.clip(m,1,255); o[...,0]=np.take_along_axis(q,i,2)[...,0]*6+np.where(k[...,0]<4,t.min(-1),np.take_along_axis(t,i,2)[...,0]); return o.astype(np.uint8)
def one(x):
    b,s,m,size,q=x; im=cv2.imdecode(np.frombuffer(b[:s],np.uint8),1); d=cv2.imencode('.webp',cv2.resize(im,size,interpolation=cv2.INTER_AREA),[cv2.IMWRITE_WEBP_QUALITY,q])[1].tobytes()
    if not m: return d,b''
    a=np.array(Image.open(io.BytesIO(b[s:])).convert('RGB'))[...,::-1]; h=a.shape[0]//2; o=np.vstack([half(a[:h]),half(a[h:])]); f=io.BytesIO(); Image.fromarray(o[...,::-1]).save(f,'WEBP',lossless=True,quality=90,method=5,exact=True); return d,f.getvalue()
def run(C,src,dst,size,q):
    os.makedirs(dst,exist_ok=True); J=[]
    for i,p in enumerate(C['packs']):
        b=open(f"{src}/{C.get('tag') or 'p'}{i:02d}.webp",'rb').read(); o=0; M=p.get('m') or [0]*len(p['s'])
        for s,m in zip(p['s'],M): J.append((b[o:o+s+m],s,m,size,q)); o+=s+m
        assert o==len(b),(i,o,len(b))
    with X(4) as ex: R=list(ex.map(one,J,chunksize=8))
    tag='p'+hashlib.md5(b''.join(d+m for d,m in R)).hexdigest()[:4]+'-'; L=[]; n=0; mb=0
    for i,p in enumerate(C['packs']):
        r=R[n:n+len(p['f'])]; n+=len(r); b=b''.join(d+m for d,m in r); mb+=len(b)/1e6; open(f'{dst}/{tag}{i:02d}.webp','wb').write(b); L.append({'s':[len(d) for d,_ in r],**({'m':[len(m) for _,m in r]} if p.get('m') else {})})
    print(dst,'кадров',n,'МБ %.1f'%mb,'карты МБ %.1f'%(sum(len(m) for _,m in R)/1e6)); return {'w':size[0],'h':size[1],'tag':tag,'packs':L}
def save(P,J): json.dump(J,open(P+'.new','w'),separators=(',',':'),ensure_ascii=False); os.replace(P+'.new',P)
if __name__=='__main__':
    if sys.argv[1]=='film':
        P='site/js/film.json'; J=json.load(open(P)); C=J['m']; C['lite']=run(C,'site/frames/m','site/frames/ms',(576,1024),72); os.makedirs('site/frames/mq',exist_ok=True); H=[]
        for f in range(44,297,4):
            if 148<=f<=154: continue
            for g in (f,f+1,f-1):
                if any(g in p['f'] for p in C['packs']): H.append(g); shutil.copy(f'renders/web/m/{g:03d}.webp',f'site/frames/mq/{g:03d}.webp'); break
        C['hq']=H; save(P,J); print('чёткие',len(H),'МБ %.1f'%(sum(os.path.getsize(f'site/frames/mq/{g:03d}.webp') for g in H)/1e6))
    else: P='site/js/parts.json'; J=json.load(open(P)); J['m']['lite']=run(J['m'],'site/frames/parts-m','site/frames/parts-ms',(648,1152),74); save(P,J)
