"""Главная сцена. blender -b --python scene.py -- mode=above|under cam=d|m frames=0,10-20 res=WxH spp=32 out=dir"""
import os as _os; _R=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
import bpy,sys,math,time,json,os,numpy as np
R=_R; sys.path.insert(0,R+'/blender'); os.chdir(R)
import env,watch,timeline as T
from env import nodes,N,math_,rng,mixc,noise
from mathutils import Vector,Matrix,Euler,Quaternion
A=dict(x.split('=') for x in sys.argv[sys.argv.index('--')+1:]); MODE=A['mode']; CAM=A.get('cam','d'); W,H=map(int,A.get('res','1600x900').split('x')); SPP=int(A.get('spp',32)); OUT=A.get('out','renders/test'); os.makedirs(OUT,exist_ok=True)
FR=[]
for q in A['frames'].split(','):
    p=q.split('-'); FR+=range(int(p[0]),int(p[-1])+1,int(A.get('step',1)))
if 'frac' in A: K_=int(A['frac']); FR=[f+q/K_ for f in FR[:-1] for q in range(1,K_)]   # frac=3 frames=188-202: только настоящие трети между целыми кадрами, имена NNN_TT, TT в двенадцатых
tag=lambda f: f'{int(f):03d}'+(f'_{round((f-int(f))*12):02d}' if f%1 else '')
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; sc.render.fps=24
# ---------- инстансы одной сеткой ----------
def ico(sub):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub,radius=1); o=bpy.context.object; v=np.array([x.co for x in o.data.vertices],np.float32); f=np.array([p.vertices for p in o.data.polygons],np.int32); bpy.data.objects.remove(o); return v,f
def swarm(name,mat,V,F,X,smooth=True,old=None):
    """V: (n,k,3) вершины уже в мире; F: (m,3)"""
    if old: me=old.data; bpy.data.objects.remove(old); bpy.data.meshes.remove(me)
    n,k=V.shape[:2]; me=bpy.data.meshes.new(name)
    if n:
        f=(F[None]+np.arange(n,dtype=np.int32)[:,None,None]*k).reshape(-1,3); me.vertices.add(n*k); me.vertices.foreach_set('co',V.reshape(-1).astype(np.float32)); me.loops.add(f.size); me.loops.foreach_set('vertex_index',f.reshape(-1)); me.polygons.add(len(f)); me.polygons.foreach_set('loop_start',np.arange(0,f.size,3,dtype=np.int32)); me.polygons.foreach_set('use_smooth',np.full(len(f),smooth)); me.update(calc_edges=True)
    me.materials.append(mat); o=bpy.data.objects.new(name,me); sc.collection.objects.link(o); return o
def rot(e):
    c,s=np.cos(e),np.sin(e); a,b,g=c.T; x,y,z=s.T; return np.stack([np.stack([b*g,x*y*g-a*z,a*y*g+x*z],-1),np.stack([b*z,x*y*z+a*g,a*y*z-x*g],-1),np.stack([-y,x*b,a*b],-1)],1)
def shard_mesh(seed):
    r=np.random.default_rng(seed); import bmesh; bm=bmesh.new(); [bm.verts.new(p) for p in (r.normal(0,1,(14,3))*[1,.62,.30])]; g=bmesh.ops.convex_hull(bm,input=bm.verts); bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS'); bmesh.ops.triangulate(bm,faces=bm.faces); bm.verts.index_update(); v=np.array([x.co for x in bm.verts],np.float32); f=np.array([[y.index for y in p.verts] for p in bm.faces],np.int32); bm.free(); return v/1.6,f
SH=[shard_mesh(i) for i in range(9)]
def shards(name,mat,x,old=None):
    x=x[x[:,6]>1e-4]; V=[];F=[];b=0; M=rot(x[:,3:6])
    for i in range(len(x)): v,f=SH[i%9]; V.append((v*x[i,6])@M[i].T+x[i,:3]); F.append(f+b); b+=len(v)
    if not V: V=[np.zeros((3,3),np.float32)]; F=[np.array([[0,1,2]],np.int32)]
    return swarm(name,mat,np.vstack(V)[None],np.vstack(F),None,False,old)
# ---------- материалы воды и льда ----------
def glass(name,ior,col=(1,1,1),rough=0.,absorb=None,dens=0.):
    m,n,l,p=nodes(name); p.inputs['Transmission Weight'].default_value=1; p.inputs['IOR'].default_value=ior; p.inputs['Base Color'].default_value=(*col,1); p.inputs['Roughness'].default_value=rough
    if absorb: v=N(n,'ShaderNodeVolumeAbsorption'); v.inputs['Color'].default_value=(*absorb,1); v.inputs['Density'].default_value=dens; l.new(v.outputs[0],n['Material Output'].inputs['Volume'])
    return m,n,l,p
def ice_glass(name='IceGlass',scale=1.,frost=.5,absorb=(.55,.86,.93),dens=.35,ior=1.31):
    """Прозрачный лёд с молочными внутренними трещинами и матовыми сколами."""
    m,n,l,p=glass(name,ior,(.93,.98,1),.03,absorb,dens); at=N(n,'ShaderNodeAttribute',attribute_name='rest'); g=N(n,'ShaderNodeNewGeometry'); tc=N(n,'ShaderNodeTexCoord'); v=tc.outputs['Object']
    a=noise(n,l,v,2.3*scale,9,.64,.7); b=noise(n,l,v,11*scale,7,.6); f=rng(n,l,a,.50,.70); l.new(math_(n,l,'ADD',math_(n,l,'MULTIPLY',f,.42*frost*2),.025),p.inputs['Roughness'])
    l.new(math_(n,l,'SUBTRACT',1,math_(n,l,'MULTIPLY',rng(n,l,a,.56,.76),.62*frost*2)),p.inputs['Transmission Weight']); l.new(mixc(n,l,f,(.93,.98,1),(.78,.88,.93)),p.inputs['Base Color'])
    bp=N(n,'ShaderNodeBump'); bp.inputs['Distance'].default_value=.05/scale; bp.inputs['Strength'].default_value=.38; l.new(math_(n,l,'ADD',a,math_(n,l,'MULTIPLY',b,.35)),bp.inputs['Height']); l.new(bp.outputs[0],p.inputs['Normal']); return m
WATER=glass('Water',1.333,absorb=(.45,.80,.88),dens=.30)[0]; DROP=glass('Droplet',1.333)[0]; ICE=ice_glass(); BUB=glass('Bubble',.752)[0]
# ---------- часы ----------
PIVOT=bpy.data.objects.new('Pivot',None); sc.collection.objects.link(PIVOT); WR=watch.build_watch(hi=True); WR.parent=PIVOT; WR.location=(0,0,T.PIV); PIVOT.rotation_mode='XYZ'
WC=bpy.data.collections['WATCH']; O=bpy.data.objects; BASE={k:O[k].rotation_euler.copy() for k in ('HandS','HandM','HandH','Tourbillon','Balance','Rotor','BalanceBack')}
def area(name,size,sy,e,col,only=True):
    l=bpy.data.lights.new(name,'AREA'); l.shape='RECTANGLE'; l.size=size; l.size_y=sy; l.energy=e; l.color=col; o=bpy.data.objects.new(name,l); sc.collection.objects.link(o)
    if only: o.light_linking.receiver_collection=WC
    o.visible_camera=False; o.visible_transmission=False; return o
def aim(o,p,t): o.location=p; o.rotation_euler=(Vector(t)-Vector(p)).to_track_quat('-Z','Y').to_euler()
cd=bpy.data.cameras.new('Cam'); CO=bpy.data.objects.new('Cam',cd); sc.collection.objects.link(CO); sc.camera=CO; cd.clip_start=.02; cd.clip_end=3000; cd.dof.use_dof=True; cd.sensor_fit='AUTO'; cd.dof.aperture_blades=9
P=np.load('cache/particles.npz'); PF=P['F']; PB=P['FB']; DROPS,SHARD,BUBS=P['drop'],P['shard'],P['bub']; S2=ico(2); S1=ico(1)
def spheres(name,mat,x,S,cam=None,old=None,squash=1.):
    x=x[x[:,3]>1e-4]; v,f=S; V=v[None]*x[:,None,3:4]*np.array([1,1,squash],np.float32)+x[:,None,:3]; return swarm(name,mat,V.astype(np.float32),f,None,True,old)
DYN={}
if MODE=='above':
    env.terrain_baked('cache/polar_final.npy',R+'/cache/'+A.get('pano','pano.exr'),int(A.get('land',1))); so,sd=env.sun(*env.SUN); env.sky(sd); FG=env.fog_group(sd); env.fog_world(FG); env.fog_material(bpy.data.materials['MountainsBaked'],FG); top=env.ice_top(); env.fog_material(top,FG); FX=bool(max(FR)>=T.IMPACT-6)
    # плоскость льда с вырезом под плиты
    n_=160; r1=13.0; ang=np.linspace(0,2*np.pi,n_,endpoint=False); me=bpy.data.meshes.new('Lake'); r0=r1 if FX else .0; rr=[max(r0,.001),30,120,900]; Vv=[(r*math.cos(t),r*math.sin(t),.0027) for r in rr for t in ang]; me.from_pydata(Vv,[],[(j*n_+i,j*n_+(i+1)%n_,(j+1)*n_+(i+1)%n_,(j+1)*n_+i)[::-1] for j in range(3) for i in range(n_)]); me.materials.append(top); lake=bpy.data.objects.new('Lake',me); sc.collection.objects.link(lake)
    if FX:
        D=np.load('cache/pieces.npz'); RB=np.load('cache/rigid.npz'); RX=RB['x']; RF=int(RB['f0']); rest=env.ice_top(rest=True); env.fog_material(rest,FG); side=ice_glass('IceSide',1.6,.62,(.45,.82,.90),.9); PCS=[]
        for i in range(int(D['n'])):
            k,z=D['m'][i]; V=D[f'v{i}']; F=[list(range(k))]+[list(range(k*(z-1),k*z))[::-1]]+[[j*k+q,j*k+(q+1)%k,(j+1)*k+(q+1)%k,(j+1)*k+q][::-1] for j in range(z-1) for q in range(k)]
            me=bpy.data.meshes.new('Plate'); me.from_pydata(V.tolist(),[],F); me.materials.append(rest); me.materials.append(side); mi=np.ones(len(F),np.int32); mi[0]=0; me.polygons.foreach_set('material_index',mi); a=me.attributes.new('rest','FLOAT_VECTOR','POINT'); a.data.foreach_set('vector',(V+D['cen'][i]).astype(np.float32).reshape(-1)); me.polygons.foreach_set('use_smooth',[False,False]+[True]*(len(F)-2)); me.update()
            o=bpy.data.objects.new('Plate',me); sc.collection.objects.link(o); o.rotation_mode='QUATERNION'; rq=np.random.default_rng(900+i); rd=math.hypot(*D['cen'][i][:2]); tc_=D[f't{i}']; tc_=tc_+tc_/np.linalg.norm(tc_,axis=1,keepdims=True)*.016; PCS.append((o,D['cen'][i],bool(D['act'][i]),(tc_,V[:k,:2].copy(),T.IMPACT-2.2+rd*1.1+rq.uniform(-1.6,1.6)*min(1,rd/2),k)))
        me=bpy.data.meshes.new('Under'); me.from_pydata([(x*r,y*r,-.175) for r in (4.15,16) for x,y in zip(np.cos(ang),np.sin(ang))],[],[(i,(i+1)%n_,n_+(i+1)%n_,n_+i)[::-1] for i in range(n_)]); m,n,l,p=nodes('DarkWater'); p.inputs['Base Color'].default_value=(.004,.022,.032,1); p.inputs['Roughness'].default_value=.02; p.inputs['IOR'].default_value=1.333; me.materials.append(m); o=bpy.data.objects.new('Under',me); sc.collection.objects.link(o)
        m,n,l,p=nodes('Abyss'); p.inputs['Base Color'].default_value=(.004,.03,.045,1); p.inputs['Emission Color'].default_value=(.004,.045,.065,1); p.inputs['Emission Strength'].default_value=.6; bpy.ops.mesh.primitive_plane_add(size=40,location=(0,0,-6)); bpy.context.object.data.materials.append(m)
    if FX:   # у льда ключевой свет встаёт прямо в отражение: гасим блик на стекле и лаке циферблата
        [setattr(x.inputs[1],'default_value',.03) for x in bpy.data.materials['Sapphire'].node_tree.nodes if x.type=='MATH']; bpy.data.materials['Dial'].node_tree.nodes['Principled BSDF'].inputs['Coat Weight'].default_value=.04
    KEY=area('KeyWarm',5,5,900,(1,.80,.58)); FILL=area('StripCool',1.1,7,420,(.72,.86,1)); RIM=area('TopSoft',5,2.4,420,(.92,.96,1)); LOW=area('LowWarm',6,1.0,150,(1,.74,.48))
else:
    exec(open('blender/under.py').read())
IDLE='idle' in A   # frames = номера 0..IDLE_N-1 на круге парения, камера стоит в кадре INTRO
def pose(f):
    u=f/T.IDLE_N if IDLE else 0.; f=T.INTRO if IDLE else f; (x,y,z),r=T.idle(u) if IDLE else T.watch(f); PIVOT.location=(x,y,z); PIVOT.rotation_euler=[math.radians(q) for q in r]
    s=f/24; O['HandS'].rotation_euler.z=BASE['HandS'].z-math.tau*(math.floor(s*8)/8)/60; O['Tourbillon'].rotation_euler.z=BASE['Tourbillon'].z-math.tau*s/8; b=math.radians(130)*math.sin(s*math.tau*1.1); O['Balance'].rotation_euler.z=b; O['BalanceBack'].rotation_euler.z=-b; O['Rotor'].rotation_euler.z=.9*math.sin(f*.055)+math.radians(f*1.6)
    if IDLE: q=math.tau*u; O['Tourbillon'].rotation_euler.z-=q; b=math.radians(130)*math.sin(s*math.tau*1.1+4*q); O['Balance'].rotation_euler.z=b; O['BalanceBack'].rotation_euler.z=-b
    p,t,L,(sx,sy),foc,fs=T.camera(f,CAM); CO.location=p; CO.rotation_euler=Vector(t-p).to_track_quat('-Z','Y').to_euler('XYZ',CO.rotation_euler); cd.lens=L; cd.shift_x=sx; cd.shift_y=sy; cd.dof.focus_distance=foc; cd.dof.aperture_fstop=fs*A_FS; return Vector((x,y,z)),Vector(p),p
def set_frame(f):
    PIVOT.animation_data_clear(); CO.animation_data_clear(); sc.render.use_motion_blur=BLUR>0
    if BLUR>0:
        for t in (f-.5,f,f+.5):
            pose(t)
            for o in (PIVOT,CO): o.keyframe_insert('location',frame=t); o.keyframe_insert('rotation_euler',frame=t)
        sc.render.motion_blur_shutter=BLUR; sc.frame_set(int(f),subframe=f-int(f))
    w,cv,p=pose(f); (x,y,z)=w; r=T.watch(f)[1]; env.fog_cam(p); [setattr(o,'hide_render',True) for o in WC.all_objects] if 'plate' in A else None
    if MODE=='above':
        if CO.location.z<.07: CO.location.z=.07; cv=CO.location.copy()
        fwd=(w-cv).normalized(); right=fwd.cross(Vector((0,0,1))).normalized(); up=right.cross(fwd); q=lambda a,b,c: w+right*a+up*b-fwd*c
        aim(KEY,q(-6.5,4.2,4.5),w); aim(FILL,q(5.2,.6,3.4),w); aim(RIM,q(.5,7,-1.2),w); aim(LOW,q(0,-5.5,3.5),w)
        for k in ('water','drops','shards'):
            if k in DYN: o=DYN.pop(k); me=o.data; bpy.data.objects.remove(o); bpy.data.meshes.remove(me)
        if FX:
            i=min(max(f-RF,0),len(RX)-1); d=np.load(f'cache/{A.get("water","water")}/{min(max(f,T.IMPACT-6),155):03d}.npz'); DYN['water']=swarm('Water',WATER,d['v'][None],d['f'],None,True)
            j=f-int(PF[0])
            if 0<=j<len(PF): DYN['drops']=spheres('Drops',DROP,DROPS[j],S2); DYN['shards']=shards('Shards',ICE,SHARD[j])
            for k,(o,c,act,mi) in enumerate(PCS):
                rad=math.hypot(c[0],c[1]); t0,t1,to,nk=mi; u=min(max((f-to)/4,0),1)   # до прихода трещины верх плит сомкнут без шва
                if o.get('u',-1.)!=u:
                    q=np.empty(len(o.data.vertices)*3,np.float32); o.data.vertices.foreach_get('co',q); q=q.reshape(-1,3); q[:nk,:2]=t0*(1-u)+t1*u; o.data.vertices.foreach_set('co',q.reshape(-1)); o['u']=u; o.data.update()
                ub=min(max((f-(T.IMPACT-2+rad*.55))/4,0),1); ub=ub*ub*(3-2*ub); zj=(k*37%299)/299*.0022*(1-u); o.location=Vector(c).lerp(Vector(RX[i,k,:3]),ub)+Vector((0,0,zj)); o.rotation_quaternion=Quaternion((1,0,0,0)).slerp(Quaternion(RX[i,k,3:]),ub); moved=ub*(abs(RX[i,k,2]-c[2])+np.linalg.norm(RX[i,k,:2]-c[:2]))>.02
                if act and o.data.polygons[0].material_index!=(1 if moved else 0): o.data.polygons[0].material_index=1 if moved else 0; o.data.update()
                if not act:   # внешние плиты: волна трещин и подвижка
                    a=f-(T.IMPACT+(rad-3)*1.25); 
                    if a>0:
                        rs=np.random.default_rng(k); amp=math.exp(-(rad-3)/4.2); e=1-math.exp(-a/7); heave=amp*.16*math.exp(-a/16)*math.sin(a*.32); tilt=amp*e; o.location=(c[0]*(1+.012*tilt),c[1]*(1+.012*tilt),c[2]+heave+rs.uniform(-.05,.03)*tilt); ax=Vector((-c[1],c[0],0)).normalized(); o.rotation_quaternion=Quaternion(ax,-rs.uniform(.02,.13)*tilt)@Quaternion((0,0,1),rs.uniform(-.03,.03)*tilt)
                    else: o.location=(c[0],c[1],c[2]+zj); o.rotation_quaternion=(1,0,0,0)
    else: under_frame(f,p,w,cv)
A_FS=float(A.get('fs',1.0)); BLUR=float(A.get('blur',0)); env.setup_render((W,H),SPP); sc.cycles.max_bounces=12; sc.cycles.transmission_bounces=10; sc.cycles.transparent_max_bounces=14; sc.cycles.seed=0
if 'crop' in A: sc.render.use_border=True; sc.render.border_min_x,sc.render.border_max_x,sc.render.border_min_y,sc.render.border_max_y=map(float,A['crop'].split(','))
if MODE=='above' and min(FR)<T.IMPACT-6 and max(FR)>=T.IMPACT-6: print('ВНИМАНИЕ: разбейте диапазон на кадры до и после разлома')
if A.get('save'): set_frame(FR[0]); bpy.context.view_layer.update(); bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(A['save']),compress=True); FR=FR if A.get('render') else []
for f in FR:
    fn=f'{OUT}/{"p" if "plate" in A else "i" if IDLE else MODE[0]}{CAM}{tag(f)}'
    if os.path.exists(fn+'.exr') and not A.get('force'): continue
    t=time.time(); set_frame(f); bpy.context.view_layer.update(); x,y,z=PIVOT.location; M=PIVOT.matrix_world@Matrix.Translation((0,0,T.PIV)); c=env.cam_dict(); c['sx'],c['sy']=cd.shift_x,cd.shift_y
    json.dump(dict(f=T.INTRO if IDLE else f,mode=MODE,cam=c,sun=list(sd) if MODE=='above' else [0,0,1],watch=[x,y,z],lens_z=T.cross_z(f),dial=[list(M@Vector(q)) for q in ((0,0,0),(1,0,0),(0,1,0))]),open(fn+'.json','w')); sc.render.filepath=fn+'_tmp.exr'; bpy.ops.render.render(write_still=True); os.replace(fn+'_tmp.exr',fn+'.exr'); print('FRAME',fn,'%.1fs'%(time.time()-t),flush=True)
