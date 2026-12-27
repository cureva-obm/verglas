"""Разборка часов: студийная сцена, кадры 0..N-1 для прокрутки.  blender -b --python explode.py -- cam=d|m frames=0,10-20 res=WxH spp=24 out=dir
Собранные часы -> браслет уходит вверх и вниз -> детали расходятся по оси -> камера обходит механизм -> часы собираются задней крышкой к зрителю."""
import os as _os; _R=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
import bpy,sys,math,time,json,os,re,numpy as np
R=_R; sys.path.insert(0,R+'/blender'); os.chdir(R); import watch; from mathutils import Vector,Matrix
from timeline import keys,ss,ss5
A=dict(x.split('=') for x in sys.argv[sys.argv.index('--')+1:]); CAM=A.get('cam','d'); W,H=map(int,A.get('res','1600x900').split('x')); OUT=A.get('out','renders/explode'); os.makedirs(OUT,exist_ok=True); N=100
FR=[]
for q in A['frames'].split(','): p=q.split('-'); FR+=range(int(p[0]),int(p[-1])+1,int(A.get('step',1)))
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; ROOT=watch.build_watch(hi=True,dial=A.get('dial','burgundy'),case=A.get('case','gold')); bpy.context.view_layer.update()
# ---- группы: (что входит, смещение по оси в разобранном виде, начало ухода, подпись)
G=[('crystal',r'^Crystal',2.95,24),('bezel',r'^(Bezel|Rehaut)',2.28,27),('hands',r'^(HandS|HandCap)',1.86,30),('handm',r'^HandM',1.70,31),('handh',r'^HandH',1.54,32),('dial',r'^(Dial|Diamond|DiamondSeat|Prong|Index|TbRim|Emblem\.001)',1.08,34),
   ('tourb',r'^TourbillonBase',.50,37),('case',r'^(Case|CoinEdge|Lug|Crown)',-.10,0),('plate',r'^MainPlate',-.62,30),('wheels',r'^BackWheel',-.98,32),('bridge',r'^(Bridge|Cock|Screw|ScrewSlot|Jewel|JewelSetting|BalanceBack)',-1.36,34),('rotor',r'^Rotor$',-1.86,36),('back',r'^(BackGlass|BackRing|BackText|BScrews)',-2.44,38)]
def under(o,n):
    while o:
        if re.match(n,o.name): return True
        o=o.parent
    return False
E={k:bpy.data.objects.new('X_'+k,None) for k,*_ in G}; UP,DN=[bpy.data.objects.new(n,None) for n in ('X_up','X_dn')]
for e in (*E.values(),UP,DN): sc.collection.objects.link(e)
TB=bpy.data.objects['TourbillonBase']; MB=bpy.data.objects['MovementBack']; mw=lambda o:o.matrix_world.copy()
def give(o,e): m=mw(o); o.parent=e; o.matrix_parent_inverse=Matrix(); o.matrix_world=m
tops=[o for o in bpy.data.objects if o.parent in (ROOT,MB,TB) and not o.name.startswith('X_')]
for o in tops:
    n=o.name; y=(o.matrix_world@(sum((Vector(c) for c in o.bound_box),Vector())/8)).y if o.type=='MESH' else o.matrix_world.translation.y
    if o in (TB,MB): continue
    if o.parent is TB: g='dial' if n.startswith('TbRim') else 'tourb'
    elif o.parent is MB: g=next((k for k,p,*_ in G if k in('plate','wheels','bridge','rotor') and re.match(p,n)),'bridge')
    elif re.match(r'^(Link|EndLink|Pin)',n): give(o,UP if y>0 else DN); continue
    elif n.startswith('Clasp') or n=='Emblem.003': give(o,DN); continue
    elif re.match(r'^Screw',n): g='back'
    else: g=next((k for k,p,*_ in G if re.match(p,n)),None)
    if g is None: print('БЕЗ ГРУППЫ',n); g='case'
    give(o,E[g])
OFF={k:(z,t) for k,_,z,t in G}; BASE={k:bpy.data.objects[k].rotation_euler.copy() for k in ('HandS','Tourbillon','Balance','Rotor','BalanceBack')}; WH=sorted([o for o in bpy.data.objects if o.name.startswith('BackWheel')],key=lambda o:o.name); WB=[o.rotation_euler.copy() for o in WH]
[setattr(x.inputs[1],'default_value',x.inputs[1].default_value*.4) for x in bpy.data.materials['Sapphire'].node_tree.nodes if x.type=='MATH']; bpy.data.materials['Dial'].node_tree.nodes['Principled BSDF'].inputs['Coat Weight'].default_value=.12   # меньше блика на стекле и лаке: виден циферблат
# ---- свет ходит вместе с камерой: золото всегда подано одинаково
NOG=bpy.data.collections.new('NoGlare')   # стекло и лак циферблата не ловят большие заливающие источники
for o in bpy.data.objects:
    if o.type=='MESH' and re.match(r'^(Crystal|BackGlass|Dial(\.|$))',o.name): NOG.objects.link(o)
ONLY=bpy.data.collections.new('DialLight'); [ONLY.objects.link(o) for o in NOG.objects if o.name.startswith('Dial')]
GLASS=bpy.data.collections.new('GlassLight'); [GLASS.objects.link(o) for o in NOG.objects if not o.name.startswith('Dial')]
RIG=bpy.data.objects.new('Rig',None); sc.collection.objects.link(RIG)
def area(p,to,s,sy,e,col,glare=True,only=False):
    l=bpy.data.lights.new('a','AREA'); l.shape='RECTANGLE'; l.size=s; l.size_y=sy; l.energy=e; l.color=col; o=bpy.data.objects.new('a',l); sc.collection.objects.link(o); o.parent=RIG; o.location=p; o.rotation_euler=(Vector(to)-Vector(p)).to_track_quat('-Z','Y').to_euler(); o.visible_camera=False
    if not glare: o.light_linking.receiver_collection=NOG; [setattr(q.light_linking,'link_state','EXCLUDE') for q in NOG.collection_objects]
    if only: o.light_linking.receiver_collection=only
    return o
area((-7,6,5),(0,0,0),6,5,1150,(1,.90,.76)); area((8,1.5,3),(0,0,0),1.6,10,720,(.72,.87,1),False); area((0,8.5,-3),(0,0,0),12,2.4,760,(.90,.95,1),False); area((0,-7.5,4.5),(0,0,0),11,1.4,330,(1,.78,.56)); area((0,1.5,12),(0,0,0),15,10,1250,(.80,.88,1),False); area((-3,4,9),(0,0,0),7,5,620,(1,.86,.76),only=ONLY); area((-9,-1,-4),(0,0,0),2.4,9,480,(.62,.82,1),False)
wd=bpy.data.worlds.new('w'); sc.world=wd; wd.use_nodes=True; wd.node_tree.nodes['Background'].inputs[0].default_value=(.030,.042,.055,1)
c=bpy.data.cameras.new('c'); CO=bpy.data.objects.new('c',c); sc.collection.objects.link(CO); sc.camera=CO; c.dof.use_dof=True; c.dof.aperture_blades=9
# фаска сапфира: без неё прозрачное стекло на тёмном фоне не видно
RIMS=[]
for k,rad,z in (('crystal',.846,.062),('back',.752,-.382)):
    cu=bpy.data.curves.new('Rim','CURVE'); cu.dimensions='3D'; cu.bevel_depth=.0105; cu.bevel_resolution=3; cu.resolution_u=48; sp=cu.splines.new('BEZIER'); sp.bezier_points.add(3); h=rad*.5523
    for q,(x,y) in enumerate(((rad,0),(0,rad),(-rad,0),(0,-rad))): b=sp.bezier_points[q]; b.co=(x,y,0); tx,ty=-y/rad*h,x/rad*h; b.handle_left=(x-tx,y-ty,0); b.handle_right=(x+tx,y+ty,0)
    sp.use_cyclic_u=True; m=bpy.data.materials.new('SapphireEdge'); m.use_nodes=True; P=m.node_tree.nodes['Principled BSDF']; P.inputs['Base Color'].default_value=(.75,.9,1,1); P.inputs['Roughness'].default_value=.16; P.inputs['Metallic'].default_value=1; P.inputs['Emission Color'].default_value=(.42,.72,1,1); P.inputs['Emission Strength'].default_value=.05; cu.materials.append(m); o=bpy.data.objects.new('Rim',cu); sc.collection.objects.link(o); o.parent=E[k]; o.location=(0,0,z); RIMS.append((o,k))
    bpy.ops.mesh.primitive_circle_add(vertices=96,radius=rad,fill_type='NGON'); o=bpy.context.object; o.name='Pane'; o.parent=E[k]; o.location=(0,0,z); m=bpy.data.materials.new('Pane'); m.use_nodes=True; n,l=m.node_tree.nodes,m.node_tree.links; tr,em,mx=n.new('ShaderNodeBsdfTransparent'),n.new('ShaderNodeEmission'),n.new('ShaderNodeMixShader'); em.inputs[0].default_value=(.35,.62,.80,1); em.inputs[1].default_value=.55; mx.inputs[0].default_value=.055; l.new(tr.outputs[0],mx.inputs[1]); l.new(em.outputs[0],mx.inputs[2]); l.new(mx.outputs[0],n['Material Output'].inputs[0]); m.cycles.emission_sampling='NONE'; o.data.materials.append(m); RIMS.append((o,k))
def spread(k,f):   # 0 собрано, 1 разошлись; у каждой детали свой момент
    z,t=OFF[k]; a=ss5(t,t+24,f); order=abs(z)/2.95; b=ss5(77+(1-order)*4,93+(1-order)*3,f); return a*(1-b)
def set_frame(f):
    for k,e in E.items(): e.location=(0,0,OFF[k][0]*spread(k,f))
    m=CAM=='m'; b=(ss5(4,24 if m else 30,f)-ss5(84,98,f)); k=9. if m else 5.8; UP.location=(0,k*b,-1.1*b); DN.location=(0,-k*b,-1.1*b); [setattr(o,'hide_render',bool(b>.995)) for e in (UP,DN) for o in e.children_recursive]; UP.rotation_euler=(-.55*b,0,0); DN.rotation_euler=(.55*b,0,0)
    for o,k in RIMS: o.hide_render=bool(spread(k,f)<.03)
    s=f/24; tau=math.tau; q=lambda n,a: setattr(bpy.data.objects[n],'rotation_euler',(BASE[n].x,BASE[n].y,BASE[n].z+a)); q('HandS',-tau*s/60*4); q('Tourbillon',-tau*f/90); w=1.9*math.sin(f*.42); q('Balance',w); q('BalanceBack',-w); q('Rotor',keys({0:0,40:.3,70:1.5,88:3.4,99:4.0},f))
    for i,o in enumerate(WH): o.rotation_euler=(WB[i].x,WB[i].y,WB[i].z+(1 if i%2 else -1)*f*.022*(1+.35*(i%3)))
    if CAM=='d':
        az=keys({0:20,28:38,58:57,76:66,99:152},f); el=keys({0:9,58:15,76:17,99:12},f); D=keys({0:9.6,28:10.6,58:12.0,76:11.7,99:9.4},f); tz=keys({0:-.45,40:.0,58:.32,76:.32,99:-.35},f); up=Vector((0,1,0)); a,e=math.radians(az),math.radians(el); d=Vector((math.sin(a)*math.cos(e),math.sin(e),math.cos(a)*math.cos(e))); lens=62; sx=keys({0:-.10,30:0,76:0,99:-.12},f); sy=0
        roll=keys({0:0,58:-7,76:-7,99:0},f)
    else:   # телефон: ось стоит вертикально, стекло сверху, крышка снизу
        t=ss5(12,48,f)*(1-ss5(78,97,f)); az=keys({0:20,46:26,76:52,99:152},f); el=keys({0:9,76:14,99:12},f); a,e=math.radians(az),math.radians(el); d0=Vector((math.sin(a)*math.cos(e),math.sin(e),math.cos(a)*math.cos(e))); z=math.radians(keys({0:30,76:26},f)); g=math.radians(keys({0:-90,40:-78,76:-40,99:-10},f)); d1=Vector((math.cos(z)*math.cos(g),math.cos(z)*math.sin(g),math.sin(z))); d=d0.slerp(d1,t) if t<1 else d1; up=Vector((0,1,0)).slerp(Vector((0,0,1)),t) if t>0 else Vector((0,1,0)); D=keys({0:12.2,46:12.3,76:12.0,99:11.8},f); tz=keys({0:-.45,46:.32,76:.32,99:-.35},f); lens=62; sx=0; sy=keys({0:.0,99:.0},f); roll=0
    T=Vector((0,0,tz)); p=T+d.normalized()*D; bk=d.normalized(); r=up.cross(bk).normalized(); u=bk.cross(r); M=Matrix((r,u,bk)).transposed()@Matrix.Rotation(math.radians(roll),3,'Z'); CO.matrix_world=Matrix.Translation(p)@M.to_4x4(); RIG.matrix_world=Matrix.Translation(T)@Matrix((r,u,bk)).transposed().to_4x4(); c.lens=lens; c.shift_x=sx; c.shift_y=sy
    c.dof.focus_distance=D-.6*math.cos(math.radians(az)) if CAM=='d' else D-.3; c.dof.aperture_fstop=keys({0:1.6,30:2.4,58:4.0,76:4.0,99:1.8},f)
LAB={'crystal':(0,.86,.08),'bezel':(0,1.0,.03),'handm':(0,.45,.03),'dial':(0,.81,-.05),'tourb':(0,-.18,-.12),'case':(0,1.0,-.17),'bridge':(0,.76,-.32),'rotor':(0,-.75,-.40),'back':(0,-.93,-.36)}
def labels(f):
    from bpy_extras.object_utils import world_to_camera_view as wc
    o={}
    for k,p in LAB.items(): v=wc(sc,CO,Vector(p)+E[k].location); o[k]=[round(v.x,4),round(1-v.y,4)]
    return o
sc.render.engine='CYCLES'; cy=sc.cycles; cy.device='CPU'; cy.samples=int(A.get('spp',24)); cy.use_adaptive_sampling=True; cy.adaptive_threshold=.035; cy.use_denoising=True; cy.denoiser='OPENIMAGEDENOISE'; cy.denoising_prefilter='FAST'; cy.max_bounces=10; cy.glossy_bounces=6; cy.transmission_bounces=8; cy.transparent_max_bounces=10; cy.caustics_reflective=False; cy.caustics_refractive=False; cy.sample_clamp_indirect=6; cy.blur_glossy=.4; r=sc.render; r.film_transparent=True; cy.film_transparent_glass=True; cy.film_transparent_roughness=.05; r.resolution_x,r.resolution_y=W,H; r.use_persistent_data=True; r.image_settings.file_format='OPEN_EXR'; r.image_settings.color_mode='RGBA'; r.image_settings.color_depth='16'; r.image_settings.exr_codec='ZIPS'
if A.get('save'): set_frame(FR[0]); bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(A['save']),compress=True); FR=[]
if A.get('labels'): L=[]; [(set_frame(f),bpy.context.view_layer.update(),L.append(labels(f))) for f in range(N)]; json.dump(L,open(f'{OUT}/labels_{CAM}.json','w')); FR=[]
for f in FR:
    hf=.5 if A.get('half') else 0; fn=f'{OUT}/x{CAM}{f:03d}'+('h' if hf else '')   # half=1: настоящий кадр посередине между f и f+1
    if os.path.exists(fn+'.exr') and not A.get('force'): continue
    t=time.time(); set_frame(f+hf); bpy.context.view_layer.update(); r.filepath=fn+'_tmp.exr'; bpy.ops.render.render(write_still=True); os.replace(fn+'_tmp.exr',fn+'.exr'); print('FRAME',fn,'%.1fs'%(time.time()-t),flush=True)
