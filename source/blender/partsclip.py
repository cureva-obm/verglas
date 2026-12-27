"""Ролик разборки из готовых кадров сайта.  python partsclip.py d|m выход.mp4"""
import os as _os; _R=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
import sys,os,json,subprocess; os.chdir(_R); import cv2,numpy as np
cam,out=sys.argv[1:3]; J=json.load(open('site/js/parts.json')); C=J[cam]; D=f'site/frames/parts-{cam}'; w,h=C['w'],C['h']; F={}
for i,P in enumerate(C['packs']):
    b=open(f'{D}/p{i:02d}.webp','rb').read(); o=0
    for f,n in zip(P['f'],P['s']): F[f]=b[o:o+n]; o+=n
T=sorted(F); fps=24 if len(T)>150 else 12; p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{w}x{h}','-r',str(fps),'-i','-','-r','24','-c:v','libx264','-crf','17','-preset','fast','-pix_fmt','yuv420p','-movflags','+faststart',out],stdin=subprocess.PIPE)
hold=min(T,key=lambda f:abs(f-66))
for f in T:
    im=cv2.imdecode(np.frombuffer(F[f],np.uint8),1).tobytes()
    for _ in range(fps if f in (T[0],T[-1]) else int(fps*.8) if f==hold else 1): p.stdin.write(im)
p.stdin.close(); p.wait(); print(out,len(T),'кадров',os.path.getsize(out)//1000,'КБ')
