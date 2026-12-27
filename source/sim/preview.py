import os as _os; _R=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
import bpy,sys,math,time,numpy as np; sys.path.insert(0,(_R+'/blender')); import env,timeline as T; from mathutils import Vector
a=sys.argv[sys.argv.index('--')+1:]; W,out=a[0],a[1]
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; so,sd=env.sun(-40,35,4); env.sky(sd); m,n,l,p=env.nodes('w'); p.inputs['Base Color'].default_value=(.25,.45,.6,1); p.inputs['Roughness'].default_value=.1; m2,n,l,p=env.nodes('i'); p.inputs['Base Color'].default_value=(.8,.85,.9,1)
R=np.load('cache/rigid.npz')['x']; D=np.load('cache/pieces.npz'); c=bpy.data.cameras.new('c'); co=bpy.data.objects.new('c',c); sc.collection.objects.link(co); sc.camera=co; env.setup_render((560,315),6); sc.render.image_settings.media_type='IMAGE'; sc.render.image_settings.file_format='PNG'
P=[]
for i in range(int(D['n'])):
    k,z=D['m'][i]; F=[list(range(k))]+[list(range(k*(z-1),k*z))[::-1]]+[[j*k+q,j*k+(q+1)%k,(j+1)*k+(q+1)%k,(j+1)*k+q][::-1] for j in range(z-1) for q in range(k)]; me=bpy.data.meshes.new('p'); me.from_pydata(D[f'v{i}'].tolist(),[],F); me.materials.append(m2); o=bpy.data.objects.new('p',me); sc.collection.objects.link(o); o.rotation_mode='QUATERNION'; P.append(o)
wo=None
for f in map(int,a[2:]):
    if wo: bpy.data.objects.remove(wo)
    d=np.load(f'{W}/{f:03d}.npz'); me=bpy.data.meshes.new('w'); me.from_pydata(d['v'],[],d['f']); me.materials.append(m); me.polygons.foreach_set('use_smooth',np.ones(len(me.polygons),bool)); wo=bpy.data.objects.new('w',me); sc.collection.objects.link(wo)
    for i,o in enumerate(P): o.location=R[f-104,i,:3]; o.rotation_quaternion=R[f-104,i,3:]
    p,t,L,s,_,_=T.camera(f); p=np.array([0,-9.5,3.2]); t=np.array([0,0,.6]); co.location=p; co.rotation_euler=Vector(t-p).to_track_quat('-Z','Y').to_euler(); c.lens=L; sc.render.filepath=f'{out}/p{f}.png'; bpy.ops.render.render(write_still=True)
