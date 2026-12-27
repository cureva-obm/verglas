"""Фотографии каталога: каждая модель в своём льду.  blender -b --python catalog.py -- id=polynya,frazil|all res=1080x1350 spp=48 out=dir
crystal: часы среди ледяных кристаллов; snow: в снегу под низким солнцем; ice: вмёрзли в чёрный лёд озера."""
import os as _os; _R=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
import bpy,bmesh,sys,math,time,os,re,numpy as np
R=_R; sys.path.insert(0,R+'/blender'); os.chdir(R); import env,watch; from env import nodes,N,math_,rng,mixc,noise; from mathutils import Vector,Matrix,Euler
A=dict(x.split('=') for x in sys.argv[sys.argv.index('--')+1:]); W,H=map(int,A.get('res','1080x1350').split('x')); OUT=A.get('out','renders/catalog'); os.makedirs(OUT,exist_ok=True)
P=dict(polynya=('burgundy','gold','crystal',0),frazil=('glacier','steel','crystal',1),brinicle=('obsidian','black','crystal',2),firn=('ivory','gold','crystal',3),rime=('glacier','gold','snow',0),nunatak=('obsidian','steel','snow',1),growler=('burgundy','black','snow',2),sastrugi=('ivory','black','snow',3),nilas=('burgundy','steel','ice',0),moulin=('glacier','black','ice',1),serac=('obsidian','gold','ice',2),neve=('ivory','steel','ice',3),window=('burgundy','gold','crystal',1))
src=open('blender/under.py').read(); CRYSRC=src[src.index('crng=np.random'):src.index('if max(FR)>=196:')]
def area(p,t,s,sy,e,col,only=None,cam=False):
    l=bpy.data.lights.new('a','AREA'); l.shape='RECTANGLE'; l.size=s; l.size_y=sy; l.energy=e; l.color=col; o=bpy.data.objects.new('a',l); sc.collection.objects.link(o); o.location=p; o.rotation_euler=(Vector(t)-Vector(p)).to_track_quat('-Z','Y').to_euler(); o.visible_camera=cam; o.visible_transmission=False
    if only: o.light_linking.receiver_collection=only
    return o
def world(top,low,s=1.):
    w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; n,l=w.node_tree.nodes,w.node_tree.links; g=N(n,'ShaderNodeNewGeometry'); q=N(n,'ShaderNodeSeparateXYZ'); l.new(g.outputs['Incoming'],q.inputs[0]); l.new(mixc(n,l,rng(n,l,math_(n,l,'MULTIPLY',q.outputs[2],-1.),-.25,.6),low,top),n['Background'].inputs[0]); n['Background'].inputs[1].default_value=s
def cam(p,t,lens,f,foc,roll=0.):
    c=bpy.data.cameras.new('c'); o=bpy.data.objects.new('c',c); sc.collection.objects.link(o); sc.camera=o; c.lens=lens; c.sensor_fit='VERTICAL'; c.sensor_height=36; o.location=p; o.rotation_euler=((Vector(t)-Vector(p)).to_track_quat('-Z','Y')@Euler((0,0,math.radians(roll))).to_quaternion()).to_euler(); c.dof.use_dof=True; c.dof.aperture_fstop=f; c.dof.focus_distance=(Vector(foc)-Vector(p)).length; c.dof.aperture_blades=9; c.shift_x=SHIFT; return o
def sheet(name,fn,mat,sx=16,sy=16,n=420,cy=3.):
    x=np.linspace(-sx/2,sx/2,n); y=np.linspace(-sy/2+cy,sy/2+cy,n); X,Y=np.meshgrid(x,y); return env.grid_mesh(name,np.stack([X,Y,fn(X,Y)],-1),mat)
def fbm(X,Y,seed,f0,oct_=6,g=.5):
    r=np.random.default_rng(seed); o=np.zeros_like(X); a=1.; f=f0
    for _ in range(oct_):
        for k in range(5): t=r.uniform(0,math.tau); o+=a*np.sin((X*math.cos(t)+Y*math.sin(t))*f*r.uniform(.7,1.4)+r.uniform(0,9))/5
        a*=g; f*=1.95
    return o
def snow_mat():
    m,n,l,p=nodes('Snow'); g=N(n,'ShaderNodeNewGeometry'); v=g.outputs['Position']; p.inputs['Base Color'].default_value=(.86,.90,.96,1); p.inputs['Roughness'].default_value=.55; p.inputs['Subsurface Weight'].default_value=1; p.inputs['Subsurface Radius'].default_value=(.35,.55,.9); p.inputs['Subsurface Scale'].default_value=.12; p.inputs['Specular IOR Level'].default_value=.35
    b=N(n,'ShaderNodeBump'); b.inputs['Distance'].default_value=.02; b.inputs['Strength'].default_value=.6; l.new(math_(n,l,'ADD',noise(n,l,v,38,6,.7),math_(n,l,'MULTIPLY',noise(n,l,v,130,3,.7),.5)),b.inputs['Height']); l.new(b.outputs[0],p.inputs['Normal'])
    sp=N(n,'ShaderNodeTexVoronoi'); sp.inputs['Scale'].default_value=95; l.new(v,sp.inputs['Vector']); q=N(n,'ShaderNodeSeparateColor'); l.new(sp.outputs['Color'],q.inputs[0]); l.new(math_(n,l,'MULTIPLY',rng(n,l,q.outputs[0],.965,.99),1.),p.inputs['Coat Weight']); p.inputs['Coat Roughness'].default_value=.08; return m
def bits(q,cen,sz,mat,sig=.55,nv=9):   # крупинки: выпуклые кусочки в точках cen
    me=bpy.data.meshes.new('Bits'); V=[];F=[]
    for c in cen:
        s=sz*q.lognormal(0,sig); a=len(V); bm=bmesh.new(); [bm.verts.new(p) for p in q.normal(0,1,(nv,3))*[1,.85,.65]*s]; bmesh.ops.convex_hull(bm,input=bm.verts); bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS'); bm.verts.index_update(); V+=[tuple(np.array(c)+np.array(v.co)) for v in bm.verts]; F+=[tuple(a+v.index for v in f.verts) for f in bm.faces]; bm.free()
    me.from_pydata(V,[],F); me.materials.append(mat); o=bpy.data.objects.new('Bits',me); sc.collection.objects.link(o); return o
def shoot(pid):
    global sc,SHIFT
    SHIFT=-.20 if pid=='window' else 0.   # для окна часы стоят правее: слева подпись
    dial,case,kind,k=P[pid]; bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; root=watch.build_watch(hi=True,dial=dial,case=case); WC=bpy.data.collections['WATCH']; piv=bpy.data.objects.new('P',None); sc.collection.objects.link(piv); root.parent=piv; bpy.data.objects['HandS'].rotation_euler.z-=1.1*k; bpy.data.objects['Tourbillon'].rotation_euler.z-=.7*k
    dark=dial in('obsidian',) or case=='black'; [setattr(x.inputs[1],'default_value',x.inputs[1].default_value*.45) for x in bpy.data.materials['Sapphire'].node_tree.nodes if x.type=='MATH']
    if kind=='crystal':
        ns=dict(globals(),sc=sc,FR=[300]); exec(CRYSRC,ns); crystal,CR,CF=ns['crystal'],ns['CRY'],ns['CRYF']; q=np.random.default_rng(40+k); yaw=(-24,20,-14,28)[k]; piv.rotation_euler=(math.radians(82),math.radians((5,-6,4,-5)[k]),math.radians(yaw)); piv.location=(0,0,.25)
        tint=((.10,.30,.40),(.12,.36,.46),(.05,.14,.22),(.18,.36,.42))[k]; world(tuple(1.1*c for c in tint),(.004,.012,.018),.55); s=0
        for i in range(9): s+=1; x=-4.6+i*1.15+q.uniform(-.3,.3); crystal((x,3.2+q.uniform(-.6,1.6),-4.4),(x*.09,.06,1),q.uniform(6.2,9.8),q.uniform(.55,.95),CF,.30,s+70*k)
        for i in range(8): s+=1; sd=-1 if i%2 else 1; x=sd*q.uniform(1.7,3.4); crystal((x,q.uniform(.6,2.2),-3.8),(sd*q.uniform(.12,.42),q.uniform(-.1,.2),1),q.uniform(3.4,5.8),q.uniform(.26,.52),CR,.34,s+70*k)
        if pid=='window':
            for i in range(16): s+=1; sd=-1 if i%3 else 1; x=sd*q.uniform(3.2,9.5)-(1.2 if sd<0 else 0); crystal((x,q.uniform(.4,4.2),-4.2),(sd*q.uniform(.05,.34),q.uniform(-.1,.15),1),q.uniform(4.2,8.6),q.uniform(.40,.95),CF if i%2 else CR,.32,s+70*k)
        for i in range(20): s+=1; x=q.uniform(-2.7,2.7); y=q.uniform(-2.0,-.2) if abs(x)>.9 else q.uniform(-1.7,-.9); crystal((x,y,-3.0),(x*.20,-.22,1),q.uniform(1.1,1.9)*(1.25 if abs(x)>1.2 else .85),q.uniform(.13,.27),CR,.38,s+70*k)
        m=bpy.data.materials.new('Back'); m.use_nodes=True; n,l=m.node_tree.nodes,m.node_tree.links; e=n.new('ShaderNodeEmission'); g=N(n,'ShaderNodeNewGeometry'); sp=N(n,'ShaderNodeSeparateXYZ'); l.new(g.outputs['Position'],sp.inputs[0]); r2=math_(n,l,'ADD',math_(n,l,'POWER',math_(n,l,'MULTIPLY',sp.outputs[0],.17),2.),math_(n,l,'POWER',math_(n,l,'MULTIPLY',math_(n,l,'SUBTRACT',sp.outputs[2],1.2),.15),2.)); mp=N(n,'ShaderNodeMapping'); mp.inputs['Scale'].default_value=(.8,1,.12); l.new(g.outputs['Position'],mp.inputs[0]); l.new(mixc(n,l,math_(n,l,'EXPONENT',math_(n,l,'MULTIPLY',r2,-1.)),tuple(.12*c for c in tint),tuple((2.6 if pid=='window' else 1.5)*c for c in tint)),e.inputs[0]); l.new(rng(n,l,noise(n,l,mp.outputs[0],1.,5,.6),.3,.7,.55,1.25),e.inputs[1]); l.new(e.outputs[0],n['Material Output'].inputs[0]); bpy.ops.mesh.primitive_plane_add(size=1,location=(0,9,0),rotation=(math.pi/2,0,0)); o=bpy.context.object; o.scale=(34,30,1); o.data.materials.append(m); m.cycles.emission_sampling='NONE'
        area((-5,-6,5),(0,0,0),4,4,620,(1,.90,.76),WC); area((5.5,-3.5,1.5),(0,0,0),1.1,7,330,(.72,.88,1),WC); area((0,2.5,7),(0,0,0),6,2,420,(.85,.93,1)); area((-3,-7,-3),(0,0,0),7,1.2,150,(1,.74,.50),WC); area((4,1.5,-2.5),(0,1.5,1),1.5,1.5,260,(1,.60,.30) if k in(0,3) else (.5,.8,1)); area((0,-9,6),(0,0,0),9,5,300 if dark else 170,(.86,.93,1),WC)
        cam(((-1.0,1.1,-.6,1.2)[k],-10.8,(.6,.2,1.0,.4)[k]),(0,0,-.02),84 if pid=='window' else (66,68,64,68)[k],1.5,(0,-1,.25),(3,-3,2,-2)[k]); exp=1.0
    elif kind=='snow':
        yaw=(22,-26,16,-20)[k]; piv.rotation_euler=(math.radians((62,66,58,64)[k]),math.radians((10,-12,14,-9)[k]),math.radians(yaw)); piv.location=(0,0,.10); q=np.random.default_rng(80+k)
        def gnd(X,Y): z=-1.02+.26*fbm(X,Y,5+k,.42,3)+.05*fbm(X,Y,9+k,2.1,5)+.10*np.clip(Y-1.5,0,9)**1.15; r=np.hypot(X,Y+.4); z+=.16*np.exp(-((r-1.15)/.40)**2)*(1+.6*fbm(X,Y,20+k,2.2,3)); return z
        SN=snow_mat(); sheet('Drift',gnd,SN,18,22,560,6); xy=q.normal(0,1,(420,2))*[1.0,.75]+[0,-1.0]; bits(q,np.c_[xy,gnd(xy[:,0],xy[:,1])+.004],.013,SN); sun=[(-62,16),(58,14),(-48,12),(70,18)][k]; env.sun(sun[0]+(0),sun[1],8.5 if k!=2 else 6.5,(1,.80,.60),1.2)
        sky=[((.20,.36,.55),(.66,.72,.80)),((.10,.18,.30),(.46,.54,.66)),((.16,.20,.34),(.74,.60,.58)),((.22,.34,.48),(.80,.80,.80))][k]; world(*sky,1.0)
        area((-4,-7,6),(0,0,0),5,4,420,(1,.92,.80),WC); area((6,-3,2),(0,0,0),1.2,7,260,(.74,.88,1),WC); area((0,-9,2),(0,0,0),8,4,240 if dark else 120,(.92,.95,1),WC)
        cam(((-1.3,1.5,-1.0,1.4)[k],-10.2,(3.6,3.0,4.2,3.2)[k]),(0,0,-.02),(66,68,64,68)[k],1.6,(0,-1,.3),(-4,4,-3,3)[k]); exp=.92
    else:
        yaw=(-18,24,-28,16)[k]; piv.rotation_euler=(math.radians((7,9,6,8)[k]),math.radians((-6,7,5,-7)[k]),math.radians(yaw)); piv.location=(0,0,.17); q=np.random.default_rng(120+k)
        m=env.ice_top(); mp=[x for x in m.node_tree.nodes if x.type=='NEW_GEOMETRY'][0]; n,l=m.node_tree.nodes,m.node_tree.links; vm=N(n,'ShaderNodeVectorMath',operation='MULTIPLY_ADD'); vm.inputs[1].default_value=(3.4,3.4,3.4); vm.inputs[2].default_value=((11.3,4.2,0),(-7.1,21.5,0),(31.,-9.4,0),(3.7,-28.,0))[k]; T=[(x.from_socket,x.to_socket) for x in l if x.from_node==mp and x.from_socket.name=='Position']; [l.new(vm.outputs[0],b) for a,b in T]; l.new(mp.outputs['Position'],vm.inputs[0])
        sheet('Ice',lambda X,Y:-.02+.010*fbm(X,Y,3+k,1.1,4)+.035*np.exp(-((np.hypot(X,Y)-1.12)/.10)**2),m,26,26,520,4); IG,_,_,pp=nodes('Chip'); pp.inputs['Transmission Weight'].default_value=1; pp.inputs['IOR'].default_value=1.31; pp.inputs['Roughness'].default_value=.06
        SN=snow_mat()
        for nn,sz,mt,sg in ((46,.040,IG,.20),(1500,.0095,SN,.42)):
            t=q.uniform(0,math.tau,nn); rr=1.06+np.abs(q.normal(0,sg,nn)); bits(q,np.c_[rr*np.cos(t),rr*np.sin(t),np.full(nn,.004)],sz,mt)
        world(((.16,.26,.36),(.12,.24,.34),(.20,.24,.32),(.24,.32,.40))[k],(.02,.035,.05),.8); area((-4.5,4.5,6.5),(0,0,0),4,4,560,(1,.90,.78)); area((5.5,2,4),(0,0,0),1.2,8,300,(.70,.87,1)); area((0,-6,7),(0,0,0),7,3,260 if dark else 150,(.92,.96,1),WC); area((1,9,3.2),(0,0,0),10,1.6,420,(.62,.84,1))
        cam(((-1.2,1.4,-1.6,1.0)[k],-5.3,(6.5,6.1,6.3,6.9)[k]),((0,.05,0))[:3],(62,64,60,64)[k],1.8,(0,-.5,.25),(-8,9,-6,7)[k]); exp=1.05
    sc.render.engine='CYCLES'; cy=sc.cycles; cy.device='CPU'; cy.samples=int(A.get('spp',48)); cy.use_adaptive_sampling=True; cy.adaptive_threshold=.05; cy.use_denoising=True; cy.denoiser='OPENIMAGEDENOISE'; cy.max_bounces=12; cy.transmission_bounces=10; cy.transparent_max_bounces=12; cy.caustics_reflective=False; cy.caustics_refractive=False; cy.sample_clamp_indirect=6; cy.blur_glossy=.4
    r=sc.render; r.resolution_x,r.resolution_y=W,H; r.image_settings.file_format='OPEN_EXR'; r.image_settings.color_mode='RGB'; r.image_settings.color_depth='16'; r.filepath=f'{OUT}/{pid}.exr'; t=time.time(); bpy.ops.render.render(write_still=True); print('FRAME',r.filepath,'%.1fs'%(time.time()-t),flush=True)
for pid in (P if A['id']=='all' else A['id'].split(',')):
    if A.get('force') or not os.path.exists(f'{OUT}/{pid}.exr'): shoot(pid)
