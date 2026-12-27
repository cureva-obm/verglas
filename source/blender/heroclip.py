"""Ролик первого экрана: вступление и круг парения.  python heroclip.py d|m выход.mp4"""
import os as _os; _R=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
import sys,os,json,subprocess; os.chdir(_R); import cv2,numpy as np
cam,out=sys.argv[1:3]; W=f'renders/web/{cam}'; J=json.load(open('site/js/film.json')); C=J[cam]; I=J['intro']; r=C['idle']['rect']; h,w=C['h'],C['w']; x,y=round(r[0]*w),round(r[1]*h); k=next((s[2] for s in C.get('sub',[]) if s[0]==0),1)
p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{w}x{h}','-r','24','-i','-','-c:v','libx264','-crf','17','-preset','fast','-pix_fmt','yuv420p','-movflags','+faststart',out],stdin=subprocess.PIPE)
for f in range(I):
    for q in range(k): n=f'{W}/{f:03d}'+(f'-{q}' if q else '')+'.webp'; p.stdin.write(cv2.imread(n).tobytes())
base=cv2.imread(f'{W}/{I:03d}.webp').astype(np.float32); B=cv2.imread(f'{W}/back.webp',-1).astype(np.float32); ph,pw=B.shape[:2]; a=B[...,3:]/255; clean=base.copy(); clean[y:y+ph,x:x+pw]=clean[y:y+ph,x:x+pw]*(1-a)+B[...,:3]*a
N=C['idle']['n']
for i in range(2*N):
    t=i/N*2*np.pi; P=cv2.imread(f'{W}/i{i%N:03d}.webp',-1).astype(np.float32); a=P[...,3:]/255; e=min(1,i/8,(2*N-1-i)/8+1); im=clean*e+base*(1-e); im[y:y+ph,x:x+pw]=im[y:y+ph,x:x+pw]*(1-a)+P[...,:3]*a
    z=1.0+.022*min(1,i/72)*(1-np.cos(t*.5))/2; M=cv2.getRotationMatrix2D((w/2,h/2),0,z); p.stdin.write(np.uint8(np.clip(cv2.warpAffine(im,M,(w,h),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE),0,255)+.5).tobytes())
p.stdin.close(); p.wait(); print(out,os.path.getsize(out)//1000,'КБ')
