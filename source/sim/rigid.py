"""Физика льдин в Blender (Bullet). Кадр симуляции 1 = кадр таймлайна IMPACT-6."""
import os as _os; _R=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
import bpy,sys,math,time,numpy as np; sys.path.insert(0,(_R+'/blender')); import timeline as T; from mathutils import Matrix,Euler,Vector
D=np.load('cache/pieces.npz'); n=int(D['n']); cen=D['cen']; act=D['act']; F0=T.IMPACT-6; NF=64
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; sc.render.fps=24; sc.gravity=(0,0,-2.3); sc.frame_start=1; sc.frame_end=NF
bpy.ops.rigidbody.world_add(); w=sc.rigidbody_world; w.substeps_per_frame=24; w.solver_iterations=30; w.point_cache.frame_start=1; w.point_cache.frame_end=NF
def body(o,kind,shape='CONVEX_HULL',mass=1.):
    bpy.context.view_layer.objects.active=o; o.select_set(True); bpy.ops.rigidbody.object_add(); b=o.rigid_body; b.type=kind; b.collision_shape=shape; b.mass=mass; b.friction=.25; b.restitution=.15; b.use_margin=True; b.collision_margin=.004; o.select_set(False); return b
K0=.92
P=[]
for i in range(n):
    V=D[f'v{i}']; me=bpy.data.meshes.new('p'); me.from_pydata((V*[K0,K0,.96]).tolist(),[],[list(range(k,k+3)) for k in range(0,len(V)-2,3)]); o=bpy.data.objects.new(f'p{i}',me); sc.collection.objects.link(o); o.location=cen[i]; P.append(o)
    if act[i]:
        b=body(o,'ACTIVE'); b.linear_damping=.12; b.angular_damping=.25; r=math.hypot(*cen[i][:2]); t=max(2,int(round(4.6+r*2.3))); b.kinematic=True; b.keyframe_insert('kinematic',frame=1); b.keyframe_insert('kinematic',frame=t-1); b.kinematic=False; b.keyframe_insert('kinematic',frame=t)
    elif math.hypot(*cen[i][:2])<6: body(o,'PASSIVE')
# коллайдеры часов: корпус и сегменты браслета
root=[]
def col(verts,mat):
    me=bpy.data.meshes.new('c'); me.from_pydata(verts,[],[(0,1,2)]); o=bpy.data.objects.new('c',me); sc.collection.objects.link(o); b=body(o,'PASSIVE'); b.kinematic=True; b.friction=.05; root.append((o,mat))
cyl=[(math.cos(a)*1.02,math.sin(a)*1.02,z) for a in np.linspace(0,2*math.pi,24,endpoint=False) for z in (-.38,.1)]; col(cyl,Matrix.Translation((0,0,T.PIV)))
CZ,B,A,e=-1.42,1.32,1.8,2.6; S=18
for k in range(S):
    t=math.tau*k/S; c,s=math.cos(t),math.sin(t); y=A*math.copysign(abs(c)**(2/e),c); z=CZ+B*math.copysign(abs(s)**(2/e),s)
    if z>-.35: continue
    t2=t+.05; c2,s2=math.cos(t2),math.sin(t2); y2=A*math.copysign(abs(c2)**(2/e),c2); z2=CZ+B*math.copysign(abs(s2)**(2/e),s2); ang=math.atan2(z2-z,y2-y)
    col([(sx*.45,sy*.34,sz*.08) for sx in (-1,1) for sy in (-1,1) for sz in (-1,1)],Matrix.Translation((0,y,z+T.PIV))@Matrix.Rotation(ang,4,'X'))
for f in range(1,NF+1):
    (x,y,z),r=T.watch(F0+f-1); M=Matrix.Translation((x,y,z))@Euler([math.radians(q) for q in r],'XYZ').to_matrix().to_4x4()
    for o,m in root: q=M@m; o.location=q.translation; o.rotation_mode='QUATERNION'; o.rotation_quaternion=q.to_quaternion(); o.keyframe_insert('location',frame=f); o.keyframe_insert('rotation_quaternion',frame=f)
def field(kind,loc,strength,**k):
    e=bpy.data.objects.new('f',None); sc.collection.objects.link(e); e.location=loc; bpy.context.view_layer.objects.active=e; e.select_set(True); bpy.ops.object.forcefield_toggle(); e.select_set(False); e.field.type=kind; e.field.strength=strength
    for a,b in k.items(): setattr(e.field,a,b)
    return e
# выталкивание: поток вверх, действует только ниже уровня воды; вязкость воды
kv=dict(x.split('=') for x in sys.argv[sys.argv.index('--')+1:]) if '--' in sys.argv else {}; K=lambda k,d: float(kv.get(k,d))
u=field('WIND',(0,0,-6),K('buoy',7.),shape='PLANE',use_max_distance=True,distance_max=5.86,falloff_power=0,z_direction='POSITIVE',flow=.0); u.scale=(60,60,1)
d=field('DRAG',(0,0,-6),0,shape='PLANE',use_max_distance=True,distance_max=5.86,falloff_power=0,linear_drag=K('drag',1.2),quadratic_drag=K('qd',.6)) if K('drag',1.2) else None
b=field('FORCE',(0,0,-1.6),0,falloff_power=1.2,use_max_distance=True,distance_max=4.6); 
for f,s in ((1,0),(6,0),(8,K('imp',9.)),(13,K('imp',9.)*.6),(18,0),(NF,0)): b.field.strength=s; b.field.keyframe_insert('strength',frame=f)
b.keyframe_insert('location',frame=1)
t=time.time(); out=np.zeros((NF,n,7),np.float32)
for f in range(1,NF+1):
    sc.frame_set(f); dg=bpy.context.evaluated_depsgraph_get()
    for i,o in enumerate(P): m=o.evaluated_get(dg).matrix_world; q=m.to_quaternion(); out[f-1,i]=(*m.translation,*q)
np.savez(f'cache/rigid{kv.get("tag","")}.npz',x=out,f0=F0); a=out[:,act]; print('RIGID %.1fs'%(time.time()-t),'макс. высота',np.round(a[::8,:,2].max(1),2),'мин',np.round(a[::8,:,2].min(1),2),'в воздухе на 24/36/60:',[int((a[k,:,2]>.1).sum()) for k in (24,36,60)],'z конец квантили',np.round(np.quantile(a[-1,:,2],[.05,.25,.5,.75,.95]),2),'r',np.round(np.quantile(np.hypot(a[-1,:,0],a[-1,:,1]),[.5,.95]),1))
