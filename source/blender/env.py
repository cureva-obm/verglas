"""Окружение: горы, небо, солнце, лёд озера."""
import bpy, math, numpy as np
from mathutils import Vector
def nodes(name):
    m=bpy.data.materials.new(name); m.use_nodes=True; return m,m.node_tree.nodes,m.node_tree.links,m.node_tree.nodes['Principled BSDF']
def N(n,t,**k):
    x=n.new(t)
    for a,b in k.items():
        if a.startswith('i_'): x.inputs[a[2:].replace('_',' ')].default_value=b
        else: setattr(x,a,b)
    return x
def math_(n,l,op,a,b=None,clamp=False):
    x=n.new('ShaderNodeMath'); x.operation=op; x.use_clamp=clamp
    for i,v in enumerate((a,b)):
        if v is None: continue
        if hasattr(v,'links'): l.new(v,x.inputs[i])
        else: x.inputs[i].default_value=v
    return x.outputs[0]
def rng(n,l,v,a,b,c=0.,d=1.,smooth=True):
    r=n.new('ShaderNodeMapRange'); r.interpolation_type='SMOOTHSTEP' if smooth else 'LINEAR'; l.new(v,r.inputs[0])
    for i,q in enumerate((a,b,c,d)): r.inputs[i+1].default_value=q
    return r.outputs[0]
def mixc(n,l,f,a,b):
    m=n.new('ShaderNodeMix'); m.data_type='RGBA'; l.new(f,m.inputs[0])
    for i,v in ((6,a),(7,b)):
        if hasattr(v,'links'): l.new(v,m.inputs[i])
        else: m.inputs[i].default_value=(*v,1)
    return m.outputs[2]
def noise(n,l,vec,scale,detail=6,rough=.55,dist=0.):
    t=N(n,'ShaderNodeTexNoise'); t.inputs['Scale'].default_value=scale; t.inputs['Detail'].default_value=detail; t.inputs['Roughness'].default_value=rough; t.inputs['Distortion'].default_value=dist; l.new(vec,t.inputs['Vector']); return t.outputs[0]
def rock_snow():
    m,n,l,p=nodes('RockSnow'); g=N(n,'ShaderNodeNewGeometry'); pos=g.outputs['Position']; s=N(n,'ShaderNodeSeparateXYZ'); l.new(g.outputs['Normal'],s.inputs[0]); q=N(n,'ShaderNodeSeparateXYZ'); l.new(pos,q.inputs[0])
    n1=noise(n,l,pos,.35,10,.62); n2=noise(n,l,pos,2.2,8,.6)
    v=math_(n,l,'ADD',s.outputs[2],math_(n,l,'MULTIPLY',math_(n,l,'SUBTRACT',n1,.5),.55)); v=math_(n,l,'ADD',v,math_(n,l,'MULTIPLY',math_(n,l,'SUBTRACT',n2,.5),.30)); v=math_(n,l,'ADD',v,math_(n,l,'MULTIPLY',q.outputs[2],.0007))
    # слоистость скал: на полках задерживается снег
    mp=N(n,'ShaderNodeMapping'); mp.inputs['Scale'].default_value=(.05,.05,1.1); mp.inputs['Rotation'].default_value=(.16,.10,0); l.new(pos,mp.inputs[0]); st=noise(n,l,mp.outputs[0],1.6,9,.65,.6); v=math_(n,l,'ADD',v,math_(n,l,'MULTIPLY',math_(n,l,'SUBTRACT',st,.5),.62)); f=rng(n,l,v,.545,.655)
    rock=mixc(n,l,rng(n,l,st,.3,.7),(.034,.035,.040),(.170,.165,.160)); rock=mixc(n,l,rng(n,l,n2,.35,.75),rock,(.085,.080,.077))
    l.new(mixc(n,l,f,rock,(.80,.84,.90)),p.inputs['Base Color']); l.new(rng(n,l,f,0,1,.86,.55),p.inputs['Roughness']); p.inputs['Specular IOR Level'].default_value=.3
    b=N(n,'ShaderNodeBump'); b.inputs['Distance'].default_value=.5; h=math_(n,l,'ADD',math_(n,l,'MULTIPLY',st,.7),n2); l.new(h,b.inputs['Height']); l.new(rng(n,l,f,0,1,.9,.16),b.inputs['Strength']); l.new(b.outputs[0],p.inputs['Normal']); return m
def grid_mesh(name,P,mat,uvn=None):
    r,c=P.shape[:2]; me=bpy.data.meshes.new(name); me.vertices.add(r*c); me.vertices.foreach_set('co',P.reshape(-1).astype(np.float32))
    i=np.arange(r*c).reshape(r,c); q=np.stack([i[:-1,:-1],i[:-1,1:],i[1:,1:],i[1:,:-1]],-1).reshape(-1,4)[:,::-1]; F=len(q); me.loops.add(F*4); me.polygons.add(F)
    me.loops.foreach_set('vertex_index',q.reshape(-1).astype(np.int32)); me.polygons.foreach_set('loop_start',np.arange(0,F*4,4,dtype=np.int32)); me.polygons.foreach_set('use_smooth',np.ones(F,bool)); me.update(calc_edges=True)
    if mat: me.materials.append(mat)
    o=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(o); return o
def terrain(path): return grid_mesh('Mountains',np.load(path),rock_snow())
def sun(az,el,energy=4.2,col=(1,.86,.70),angle=.9):
    l=bpy.data.lights.new('Sun','SUN'); l.energy=energy; l.color=col; l.angle=math.radians(angle); o=bpy.data.objects.new('Sun',l); bpy.context.scene.collection.objects.link(o)
    a,e=math.radians(az),math.radians(el); d=Vector((math.sin(a)*math.cos(e),math.cos(a)*math.cos(e),math.sin(e))); o.rotation_euler=d.to_track_quat('Z','Y').to_euler(); return o,d
def sky(sd,strength=1.0):
    """Холодное рассветное небо: градиент по высоте + тёплый ореол вокруг солнца + тонкие облака."""
    sc=bpy.context.scene; w=bpy.data.worlds.new('Sky'); sc.world=w; w.use_nodes=True; n,l=w.node_tree.nodes,w.node_tree.links; bg=n['Background']
    g=N(n,'ShaderNodeNewGeometry'); vm=N(n,'ShaderNodeVectorMath',operation='SCALE'); vm.inputs['Scale'].default_value=-1; l.new(g.outputs['Incoming'],vm.inputs[0]); d=vm.outputs[0]
    s=N(n,'ShaderNodeSeparateXYZ'); l.new(d,s.inputs[0]); dt=N(n,'ShaderNodeVectorMath',operation='DOT_PRODUCT'); l.new(d,dt.inputs[0]); dt.inputs[1].default_value=sd
    z=math_(n,l,'MAXIMUM',s.outputs[2],0.0); t=math_(n,l,'POWER',z,.55)
    base=mixc(n,l,t,(.62,.70,.80),(.055,.105,.20)); mp=N(n,'ShaderNodeMapping'); mp.inputs['Scale'].default_value=(1,1,3.4); l.new(d,mp.inputs[0]); c=noise(n,l,mp.outputs[0],2.1,9,.58,.4)
    base=mixc(n,l,math_(n,l,'MULTIPLY',rng(n,l,c,.46,.74),.75),base,(.62,.66,.72)); u=math_(n,l,'MAXIMUM',dt.outputs['Value'],0)
    a=N(n,'ShaderNodeMix'); a.data_type='RGBA'; a.blend_type='ADD'; l.new(math_(n,l,'MULTIPLY',math_(n,l,'POWER',u,9),.75),a.inputs[0]); l.new(base,a.inputs[6]); a.inputs[7].default_value=(1,.80,.58,1)
    b=N(n,'ShaderNodeMix'); b.data_type='RGBA'; b.blend_type='ADD'; b.clamp_factor=False; l.new(math_(n,l,'MULTIPLY',math_(n,l,'POWER',u,160),5.0),b.inputs[0]); l.new(a.outputs[2],b.inputs[6]); b.inputs[7].default_value=(1,.86,.66,1)
    l.new(b.outputs[2],bg.inputs[0]); bg.inputs[1].default_value=strength; return w
def setup_render(res,spp,passes=True,exr=None):
    sc=bpy.context.scene; r=sc.render; r.engine='CYCLES'; c=sc.cycles; c.device='CPU'; c.samples=spp; c.use_adaptive_sampling=True; c.adaptive_threshold=.04; c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'; c.denoising_input_passes='RGB_ALBEDO_NORMAL'; c.denoising_prefilter='FAST'
    c.max_bounces=10; c.diffuse_bounces=2; c.glossy_bounces=4; c.transmission_bounces=8; c.transparent_max_bounces=12; c.caustics_reflective=False; c.caustics_refractive=False; c.sample_clamp_indirect=6; c.blur_glossy=.4
    r.resolution_x,r.resolution_y=res; r.resolution_percentage=100; r.use_persistent_data=True; r.film_transparent=False
    v=sc.view_layers[0]; v.use_pass_position=True; r.image_settings.media_type='MULTI_LAYER_IMAGE' if hasattr(r.image_settings,'media_type') else r.image_settings.media_type; r.image_settings.file_format='OPEN_EXR_MULTILAYER'; r.image_settings.color_depth='16'; r.image_settings.exr_codec='ZIPS'
def cam_dict(sc=None):
    sc=sc or bpy.context.scene; co=sc.camera; m=co.matrix_world; rx,ry=sc.render.resolution_x,sc.render.resolution_y; f=co.data.lens; s=co.data.sensor_width/2/f; tx,ty=(s,s*ry/rx) if rx>=ry else (s*rx/ry,s)
    return dict(loc=list(m.translation),rot=[list(r[:3]) for r in m.to_3x3().normalized()],tx=tx,ty=ty)
def ice_top(rest=False):
    """Лёд озера: зеркальная корка, под ней трещины и пузыри на нескольких глубинах (параллакс по преломлённому лучу), наст."""
    m,n,l,p=nodes('PlateIce' if rest else 'LakeIce'); g=N(n,'ShaderNodeNewGeometry'); pos=N(n,'ShaderNodeAttribute',attribute_name='rest').outputs['Vector'] if rest else g.outputs['Position']
    inc=N(n,'ShaderNodeVectorMath',operation='SCALE'); inc.inputs['Scale'].default_value=-1; l.new(g.outputs['Incoming'],inc.inputs[0])
    rf=N(n,'ShaderNodeVectorMath',operation='REFRACT'); l.new(inc.outputs[0],rf.inputs[0]); rf.inputs[1].default_value=(0,0,1); rf.inputs['Scale'].default_value=1/1.31
    sp=N(n,'ShaderNodeSeparateXYZ'); l.new(rf.outputs[0],sp.inputs[0]); nz=math_(n,l,'MAXIMUM',math_(n,l,'MULTIPLY',sp.outputs[2],-1),.25)
    def at(depth):
        s=N(n,'ShaderNodeVectorMath',operation='SCALE'); l.new(rf.outputs[0],s.inputs[0]); l.new(math_(n,l,'DIVIDE',depth,nz),s.inputs['Scale']); a=N(n,'ShaderNodeVectorMath',operation='ADD'); l.new(pos,a.inputs[0]); l.new(s.outputs[0],a.inputs[1])
        f=N(n,'ShaderNodeVectorMath',operation='MULTIPLY'); l.new(a.outputs[0],f.inputs[0]); f.inputs[1].default_value=(1,1,0); return f.outputs[0]
    def crack(vec,scale,w,warp,seed):
        o=N(n,'ShaderNodeVectorMath',operation='ADD'); l.new(vec,o.inputs[0]); o.inputs[1].default_value=(seed*13.7,seed*7.1,0)
        nn=N(n,'ShaderNodeTexNoise'); nn.inputs['Scale'].default_value=scale*1.6; nn.inputs['Detail'].default_value=7; l.new(o.outputs[0],nn.inputs['Vector']); q=N(n,'ShaderNodeVectorMath',operation='SCALE'); q.inputs['Scale'].default_value=warp/scale; l.new(nn.outputs['Color'],q.inputs[0]); a=N(n,'ShaderNodeVectorMath',operation='ADD'); l.new(o.outputs[0],a.inputs[0]); l.new(q.outputs[0],a.inputs[1])
        v=N(n,'ShaderNodeTexVoronoi'); v.voronoi_dimensions='2D'; v.feature='DISTANCE_TO_EDGE'; v.inputs['Scale'].default_value=scale; l.new(a.outputs[0],v.inputs['Vector']); wd=math_(n,l,'MULTIPLY',rng(n,l,nn.outputs[0],.35,.65),w); return math_(n,l,'POWER',math_(n,l,'SUBTRACT',1,math_(n,l,'DIVIDE',v.outputs['Distance'],math_(n,l,'ADD',wd,w*.15),),True),1.6)
    big=noise(n,l,pos,.035,8,.6,.5); mid=noise(n,l,pos,.45,9,.62)
    acc=None
    for dep,sc,w,wp,amp,sd_ in ((.015,.13,.0016,.9,.85,1),(.10,.13,.010,.9,.22,1),(.05,.42,.0035,.8,.50,2),(.22,.42,.030,.8,.13,2),(.34,.9,.022,1.1,.16,4),(.6,.24,.05,1.2,.10,5)):
        c=math_(n,l,'MULTIPLY',crack(at(dep),sc,w*sc*8,wp,sd_),amp); acc=c if acc is None else math_(n,l,'ADD',acc,c)
    for dep,sc,r0,amp,sd_ in ((.08,3.6,.10,.55,1),(.20,2.2,.13,.40,2),(.40,1.5,.15,.22,3)):   # вмёрзшие пузыри
        v=N(n,'ShaderNodeTexVoronoi'); v.voronoi_dimensions='2D'; v.inputs['Scale'].default_value=sc; l.new(at(dep),v.inputs['Vector']); d=v.outputs['Distance']; ring=math_(n,l,'MULTIPLY',rng(n,l,d,r0,r0*.55),rng(n,l,d,r0*.2,r0*.8,.35,1)); acc=math_(n,l,'ADD',acc,math_(n,l,'MULTIPLY',ring,math_(n,l,'MULTIPLY',rng(n,l,noise(n,l,at(dep),.16,4),.50,.62),amp)))
    cloud=math_(n,l,'MULTIPLY',rng(n,l,noise(n,l,at(.3),.22,9,.62,.8),.42,.78),.20); acc=math_(n,l,'ADD',acc,cloud)
    snow=rng(n,l,math_(n,l,'ADD',math_(n,l,'MULTIPLY',big,.72),math_(n,l,'MULTIPLY',mid,.34)),.585,.665); m.node_tree.nodes.active=None
    deep=mixc(n,l,rng(n,l,big,.3,.7),(.0035,.017,.026),(.008,.040,.052)); body=mixc(n,l,math_(n,l,'MINIMUM',acc,1),deep,(.50,.66,.74)); l.new(mixc(n,l,snow,body,(.78,.82,.88)),p.inputs['Base Color'])
    l.new(math_(n,l,'ADD',rng(n,l,mid,.30,.70,.035,.16),math_(n,l,'MULTIPLY',snow,.55)),p.inputs['Roughness']); p.inputs['IOR'].default_value=1.31; p.inputs['Specular IOR Level'].default_value=.62
    b=N(n,'ShaderNodeBump'); b.inputs['Distance'].default_value=.03; b.inputs['Strength'].default_value=.35; l.new(math_(n,l,'ADD',math_(n,l,'MULTIPLY',mid,.6),math_(n,l,'MULTIPLY',snow,math_(n,l,'ADD',.6,math_(n,l,'MULTIPLY',noise(n,l,pos,3.5,8),.8)))),b.inputs['Height']); l.new(b.outputs[0],p.inputs['Normal']); return m

PC=(0.,-10.,4.); PL=(-62.,62.); PB=(-14.,48.); SUN=(-10.,17.)
def terrain_baked(path,img,land=1):
    P=np.load(path); P=P[np.r_[0:P.shape[0]-1:land,P.shape[0]-1]][:,np.r_[0:P.shape[1]-1:land,P.shape[1]-1]] if land>1 else P; o=grid_mesh('Mountains',P,None); me=o.data; me.materials.clear(); m=bpy.data.materials.new('MountainsBaked'); m.use_nodes=True; n,l=m.node_tree.nodes,m.node_tree.links; n.clear(); out=n.new('ShaderNodeOutputMaterial'); e=n.new('ShaderNodeEmission'); t=n.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(img); t.extension='EXTEND'; t.interpolation='Linear'; l.new(t.outputs[0],e.inputs[0]); l.new(e.outputs[0],out.inputs[0]); m.cycles.emission_sampling='NONE'; me.materials.append(m)
    v=P.reshape(-1,3)-np.array(PC,np.float32); u=(np.degrees(np.arctan2(v[:,0],v[:,1]))-PL[0])/(PL[1]-PL[0]); w=(np.degrees(np.arctan2(v[:,2],np.hypot(v[:,0],v[:,1])))-PB[0])/(PB[1]-PB[0]); uv=np.stack([u,w],-1).astype(np.float32)
    k=np.empty(len(me.loops),np.int32); me.loops.foreach_get('vertex_index',k); L=me.uv_layers.new(name='pano'); L.data.foreach_set('uv',uv[k].reshape(-1)); return o

FOG=[]   # узлы с положением камеры, обновляются каждый кадр
def fog_group(sd,dens=.0027,fall=.026,ground=.0085,gfall=.30,sunc=(1.50,1.04,.66),amb=(.27,.375,.53)):
    g=bpy.data.node_groups.new('Fog','ShaderNodeTree'); I=g.interface; I.new_socket('P',in_out='INPUT',socket_type='NodeSocketVector'); I.new_socket('T',in_out='OUTPUT',socket_type='NodeSocketFloat'); I.new_socket('L',in_out='OUTPUT',socket_type='NodeSocketColor'); n,l=g.nodes,g.links; gi=n.new('NodeGroupInput'); go=n.new('NodeGroupOutput'); cam=n.new('ShaderNodeCombineXYZ'); FOG.append(cam)
    v=N(n,'ShaderNodeVectorMath',operation='SUBTRACT'); l.new(gi.outputs[0],v.inputs[0]); l.new(cam.outputs[0],v.inputs[1]); ln=N(n,'ShaderNodeVectorMath',operation='LENGTH'); l.new(v.outputs[0],ln.inputs[0]); d=math_(n,l,'MINIMUM',ln.outputs['Value'],900.); nm=N(n,'ShaderNodeVectorMath',operation='NORMALIZE'); l.new(v.outputs[0],nm.inputs[0]); sx=N(n,'ShaderNodeSeparateXYZ'); l.new(nm.outputs[0],sx.inputs[0]); cz=N(n,'ShaderNodeSeparateXYZ'); l.new(cam.outputs[0],cz.inputs[0]); oz=math_(n,l,'MAXIMUM',cz.outputs[2],0.)
    zz=sx.outputs[2]; za=math_(n,l,'MULTIPLY',math_(n,l,'MAXIMUM',math_(n,l,'ABSOLUTE',zz),1e-3),math_(n,l,'SUBTRACT',math_(n,l,'MULTIPLY',math_(n,l,'GREATER_THAN',zz,0.),2.),1.))
    def tau(D,H): h=math_(n,l,'MULTIPLY',za,H); e=math_(n,l,'EXPONENT',math_(n,l,'MINIMUM',math_(n,l,'MULTIPLY',math_(n,l,'MULTIPLY',h,d),-1.),40.)); return math_(n,l,'MULTIPLY',math_(n,l,'DIVIDE',math_(n,l,'SUBTRACT',1.,e),h),math_(n,l,'MULTIPLY',math_(n,l,'EXPONENT',math_(n,l,'MULTIPLY',oz,-H)),D))
    t=math_(n,l,'ADD',tau(dens,fall),math_(n,l,'MULTIPLY',tau(ground,gfall),rng(n,l,d,10,60))); l.new(math_(n,l,'EXPONENT',math_(n,l,'MULTIPLY',math_(n,l,'MAXIMUM',t,0.),-1.)),go.inputs['T'])
    dt=N(n,'ShaderNodeVectorMath',operation='DOT_PRODUCT'); l.new(nm.outputs[0],dt.inputs[0]); dt.inputs[1].default_value=sd; mu=dt.outputs['Value']
    hg=lambda q: math_(n,l,'DIVIDE',1-q*q,math_(n,l,'POWER',math_(n,l,'SUBTRACT',1+q*q,math_(n,l,'MULTIPLY',mu,2*q)),1.5)); ph=math_(n,l,'MULTIPLY',math_(n,l,'ADD',math_(n,l,'MULTIPLY',hg(.55),.55),math_(n,l,'MULTIPLY',hg(.86),.085)),.155)
    a=N(n,'ShaderNodeVectorMath',operation='SCALE'); a.inputs[0].default_value=sunc; l.new(ph,a.inputs['Scale']); b=N(n,'ShaderNodeVectorMath',operation='ADD'); l.new(a.outputs[0],b.inputs[0]); b.inputs[1].default_value=amb; l.new(b.outputs[0],go.inputs['L']); return g
def fog_material(m,g):
    n,l=m.node_tree.nodes,m.node_tree.links; out=[x for x in n if x.type=='OUTPUT_MATERIAL'][0]; k=out.inputs['Surface'].links[0].from_socket; q=n.new('ShaderNodeGroup'); q.node_tree=g; ge=n.new('ShaderNodeNewGeometry'); l.new(ge.outputs['Position'],q.inputs[0]); e=n.new('ShaderNodeEmission'); l.new(q.outputs['L'],e.inputs[0]); x=n.new('ShaderNodeMixShader'); l.new(q.outputs['T'],x.inputs[0]); l.new(e.outputs[0],x.inputs[1]); l.new(k,x.inputs[2]); l.new(x.outputs[0],out.inputs['Surface']); m.cycles.emission_sampling='NONE'
def fog_world(g):
    w=bpy.context.scene.world; n,l=w.node_tree.nodes,w.node_tree.links; bg=n['Background']; k=bg.inputs[0].links[0].from_socket; ge=n.new('ShaderNodeNewGeometry'); s=n.new('ShaderNodeVectorMath'); s.operation='SCALE'; s.inputs['Scale'].default_value=-900; l.new(ge.outputs['Incoming'],s.inputs[0]); q=n.new('ShaderNodeGroup'); q.node_tree=g; l.new(s.outputs[0],q.inputs[0]); m=n.new('ShaderNodeMix'); m.data_type='RGBA'; m.clamp_factor=False; l.new(q.outputs['T'],m.inputs[0]); l.new(q.outputs['L'],m.inputs[6]); l.new(k,m.inputs[7]); l.new(m.outputs[2],bg.inputs[0])
def fog_cam(p):
    for c in FOG:
        for i in range(3): c.inputs[i].default_value=p[i]
