"""Всплеск в проруби (Mantaflow FLIP). Кадр 1 = IMPACT-6. Экспорт поверхностей в cache/water/NNN.npz"""
import os as _os; _R=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
import bpy,sys,math,time,os,numpy as np; sys.path.insert(0,(_R+'/blender')); import timeline as T; from mathutils import Matrix,Euler
a=sys.argv[sys.argv.index('--')+1:]; RES,NF,cache,out=int(a[0]),int(a[1]),a[2],a[3]; F0=T.IMPACT-6; os.makedirs(out,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; sc.render.fps=24; sc.gravity=(0,0,-1.55); sc.frame_start=1; sc.frame_end=NF
def mod(o,t): m=o.modifiers.new('f','FLUID'); m.fluid_type=t; return m
bpy.ops.mesh.primitive_cube_add(size=1,location=(0,0,.75)); d=bpy.context.object; d.scale=(8.4,8.4,5.5); s=mod(d,'DOMAIN').domain_settings; s.domain_type='LIQUID'; s.resolution_max=RES; s.cache_directory=cache; s.cache_type='ALL'; s.cache_frame_start=1; s.cache_frame_end=NF
s.use_mesh=True; s.mesh_scale=2; s.mesh_generator='IMPROVED'; s.mesh_particle_radius=1.6; s.mesh_smoothen_pos=2; s.mesh_smoothen_neg=1; s.mesh_concave_lower=.6; s.mesh_concave_upper=3.0
s.use_flip_particles=True; s.flip_ratio=.97; s.particle_randomness=.12; s.particle_number=2; s.particle_max=16; s.particle_min=8; s.timesteps_max=4; s.timesteps_min=1; s.cfl_condition=3.0; s.use_diffusion=True; s.surface_tension=.02; s.viscosity_base=1; s.viscosity_exponent=5
for b in ('front','back','left','right','top'): setattr(s,f'use_collision_border_{b}',False)
bpy.ops.mesh.primitive_cube_add(size=1,location=(0,0,-1.05)); w=bpy.context.object; w.scale=(8.3,8.3,1.80); f=mod(w,'FLOW').flow_settings; f.flow_type='LIQUID'; f.flow_behavior='GEOMETRY'
# лёд с прорубью неровной формы
rng=np.random.default_rng(5); n=96; V=[];F=[]
for i in range(n):
    t=math.tau*i/n; r=2.55+.28*math.sin(3*t+1)+.18*math.sin(7*t)+.10*math.sin(17*t+2); c,q=math.cos(t),math.sin(t); V+=[(r*c,r*q,-.25),(r*c,r*q,0.),(6.2*c,6.2*q,0.),(6.2*c,6.2*q,-.25)]
for i in range(n):
    A,B=4*i,4*((i+1)%n)
    for k in range(4): F.append((A+k,B+k,B+(k+1)%4,A+(k+1)%4))
me=bpy.data.meshes.new('ice'); me.from_pydata(V,[],F); ic=bpy.data.objects.new('ice',me); sc.collection.objects.link(ic); bpy.context.view_layer.objects.active=ic; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.normals_make_consistent(inside=False); bpy.ops.object.mode_set(mode='OBJECT')
e=mod(ic,'EFFECTOR').effector_settings; e.effector_type='COLLISION'; e.surface_distance=.0
# часы: корпус + браслет одним замкнутым телом
bpy.ops.mesh.primitive_cylinder_add(radius=1.03,depth=.50,vertices=40,location=(0,0,T.PIV-.14)); parts=[bpy.context.object]; CZ,B,A,ee=-1.42,1.32,1.8,2.6; V=[];F=[]; m=44
for k in range(m):
    t=math.tau*k/m; c,q=math.cos(t),math.sin(t); y=A*math.copysign(abs(c)**(2/ee),c); z=CZ+B*math.copysign(abs(q)**(2/ee),q); R=math.hypot(y,z-CZ); ny,nz=y/R,(z-CZ)/R; W=.44
    V+=[(sx*W,y+ny*o,z+nz*o+T.PIV) for sx,o in ((-1,-.09),(-1,.09),(1,.09),(1,-.09))]
for k in range(m):
    P,Q=4*k,4*((k+1)%m)
    for j in range(4): F.append((P+j,P+(j+1)%4,Q+(j+1)%4,Q+j))
me=bpy.data.meshes.new('band'); me.from_pydata(V,[],F); bd=bpy.data.objects.new('band',me); sc.collection.objects.link(bd); bpy.context.view_layer.objects.active=bd; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.normals_make_consistent(inside=False); bpy.ops.object.mode_set(mode='OBJECT'); parts.append(bd)
off=[Matrix.Translation(parts[0].location),Matrix()]
for o,L in zip(parts,off):
    e=mod(o,'EFFECTOR').effector_settings; e.effector_type='COLLISION'; e.subframes=3; o.rotation_mode='QUATERNION'
    for fr in range(1,NF+1):
        (x,y,z),r=T.watch(F0+fr-1); M=Matrix.Translation((x,y,z))@Euler([math.radians(q) for q in r],'XYZ').to_matrix().to_4x4()@L; o.location=M.translation; o.rotation_quaternion=M.to_quaternion(); o.keyframe_insert('location',frame=fr); o.keyframe_insert('rotation_quaternion',frame=fr)
    for c in o.animation_data.action.layers[0].strips[0].channelbags[0].fcurves if hasattr(o.animation_data.action,'layers') else o.animation_data.action.fcurves:
        for k in c.keyframe_points: k.interpolation='LINEAR'
# корона: сплошная пелена с неровной кромкой + отдельные струи
g2=np.random.default_rng(3); J=40
for i in range(J+16):
    jet=i>=J; t=math.tau*(i+g2.uniform(-.2,.2))/J if not jet else g2.uniform(0,math.tau); r=1.62+.10*math.sin(3*t)+(g2.uniform(-.3,.1) if jet else 0); w0=.34 if not jet else .16; th=.085 if not jet else .13
    wave=.5+.5*math.sin(5*t+.7)*math.cos(3*t+2); up=(2.35+1.15*wave+g2.uniform(-.25,.35)) if not jet else g2.uniform(3.0,4.5); ou=(1.05+.35*wave) if not jet else g2.uniform(.5,1.5); f0=(6+int(3*(1-wave))) if not jet else int(g2.integers(6,12)); f1=f0+(9 if not jet else int(g2.integers(4,8)))
    bpy.ops.mesh.primitive_cube_add(size=1,location=(r*math.cos(t),r*math.sin(t),-.10),rotation=(0,.42,t)); o=bpy.context.object; o.scale=(th,w0,.16); f=mod(o,'FLOW').flow_settings; f.flow_type='LIQUID'; f.flow_behavior='INFLOW'; f.use_initial_velocity=True; f.velocity_factor=0; f.velocity_coord=(ou*math.cos(t),ou*math.sin(t),up)
    f.use_inflow=False; f.keyframe_insert('use_inflow',frame=1); f.use_inflow=True; f.keyframe_insert('use_inflow',frame=f0); f.use_inflow=False; f.keyframe_insert('use_inflow',frame=f1)
bpy.context.view_layer.objects.active=d; [o.select_set(o==d) for o in sc.objects]; t=time.time(); bpy.ops.fluid.bake_all(); print('BAKE %.1fs'%(time.time()-t),flush=True); h=[]
for fr in range(1,NF+1):
    sc.frame_set(fr); ev=d.evaluated_get(bpy.context.evaluated_depsgraph_get()); me=ev.to_mesh(); nv=len(me.vertices); co=np.empty(nv*3,np.float32); me.vertices.foreach_get('co',co); co=co.reshape(-1,3)*np.array(d.scale,np.float32)+np.array(d.location,np.float32); me.calc_loop_triangles(); tr=np.empty(len(me.loop_triangles)*3,np.int32); me.loop_triangles.foreach_get('vertices',tr); np.savez(f'{out}/{F0+fr-1:03d}.npz',v=co,f=tr.reshape(-1,3)); h.append((nv,round(float(co[:,2].max()),2))); ev.to_mesh_clear()
print('WATER',h[::6],'%.0fs'%(time.time()-t))
