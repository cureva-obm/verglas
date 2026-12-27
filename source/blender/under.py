# Подводная часть сцены (исполняется внутри scene.py)
import bmesh
w=bpy.data.worlds.new('Deep'); sc.world=w; w.use_nodes=True; n,l=w.node_tree.nodes,w.node_tree.links; bg=n['Background']; g=N(n,'ShaderNodeNewGeometry'); s=N(n,'ShaderNodeSeparateXYZ'); l.new(g.outputs['Incoming'],s.inputs[0]); up=math_(n,l,'MULTIPLY',s.outputs[2],-1.)
c1=mixc(n,l,rng(n,l,up,-.9,.15),(.0006,.004,.009),(.006,.040,.062)); c2=mixc(n,l,rng(n,l,up,.15,.95),c1,(.16,.62,.78)); lp=N(n,'ShaderNodeLightPath'); l.new(mixc(n,l,lp.outputs['Is Camera Ray'],c2,(0,0,0)),bg.inputs[0]); WBG=bg
# --- ледяной потолок
m=bpy.data.materials.new('Ceiling'); m.use_nodes=True; n,l=m.node_tree.nodes,m.node_tree.links; n.clear(); o_=n.new('ShaderNodeOutputMaterial'); e=n.new('ShaderNodeEmission'); g=N(n,'ShaderNodeNewGeometry'); pos=g.outputs['Position']; TW=N(n,'ShaderNodeValue'); sp=N(n,'ShaderNodeSeparateXYZ'); l.new(pos,sp.inputs[0])
r=math_(n,l,'SQRT',math_(n,l,'ADD',math_(n,l,'MULTIPLY',sp.outputs[0],sp.outputs[0]),math_(n,l,'MULTIPLY',sp.outputs[1],sp.outputs[1]))); nz=noise(n,l,pos,.8,8,.62,.5); rr=math_(n,l,'ADD',r,math_(n,l,'MULTIPLY',math_(n,l,'SUBTRACT',nz,.5),2.2)); hole=rng(n,l,rr,2.75,2.45)
def wavy(scale,seed):
    t=N(n,'ShaderNodeTexVoronoi',voronoi_dimensions='4D',feature='SMOOTH_F1'); t.inputs['Scale'].default_value=scale; q=N(n,'ShaderNodeTexNoise',noise_dimensions='3D'); q.inputs['Scale'].default_value=scale*.7; q.inputs['Detail'].default_value=3; l.new(pos,q.inputs['Vector']); a=N(n,'ShaderNodeVectorMath',operation='SCALE'); a.inputs['Scale'].default_value=.9/scale; l.new(q.outputs['Color'],a.inputs[0]); b=N(n,'ShaderNodeVectorMath',operation='ADD'); l.new(pos,b.inputs[0]); l.new(a.outputs[0],b.inputs[1]); l.new(b.outputs[0],t.inputs['Vector']); l.new(math_(n,l,'ADD',TW.outputs[0],seed),t.inputs['W']); return t.outputs['Distance']
rip=math_(n,l,'POWER',math_(n,l,'ADD',wavy(1.5,0.),math_(n,l,'MULTIPLY',wavy(3.7,7.),.35)),3.2); cr=N(n,'ShaderNodeTexVoronoi',voronoi_dimensions='2D',feature='DISTANCE_TO_EDGE'); cr.inputs['Scale'].default_value=.42; qn=N(n,'ShaderNodeTexNoise'); qn.inputs['Scale'].default_value=.7; qn.inputs['Detail'].default_value=8; l.new(pos,qn.inputs['Vector']); a=N(n,'ShaderNodeVectorMath',operation='SCALE'); a.inputs['Scale'].default_value=1.9; l.new(qn.outputs['Color'],a.inputs[0]); b=N(n,'ShaderNodeVectorMath',operation='ADD'); l.new(pos,b.inputs[0]); l.new(a.outputs[0],b.inputs[1]); l.new(b.outputs[0],cr.inputs['Vector']); crack=math_(n,l,'POWER',rng(n,l,cr.outputs['Distance'],.05,0.,smooth=False),2.5)
glow=math_(n,l,'EXPONENT',math_(n,l,'MULTIPLY',r,-.17)); icev=math_(n,l,'ADD',math_(n,l,'ADD',rng(n,l,nz,.3,.75,.35,1.15),math_(n,l,'MULTIPLY',crack,2.2)),math_(n,l,'MULTIPLY',rip,.5)); icec=N(n,'ShaderNodeVectorMath',operation='SCALE'); icec.inputs[0].default_value=(.10,.50,.62); l.new(math_(n,l,'MULTIPLY',icev,math_(n,l,'ADD',math_(n,l,'MULTIPLY',glow,1.5),.16)),icec.inputs['Scale'])
hc=N(n,'ShaderNodeVectorMath',operation='SCALE'); hc.inputs[0].default_value=(.62,1.0,1.06); l.new(math_(n,l,'ADD',math_(n,l,'MULTIPLY',rip,6.5),.75),hc.inputs['Scale']); l.new(mixc(n,l,hole,icec.outputs[0],hc.outputs[0]),e.inputs[0]); l.new(e.outputs[0],o_.inputs[0]); m.cycles.emission_sampling='NONE'
bpy.ops.mesh.primitive_plane_add(size=260,location=(0,0,-.27)); bpy.context.object.data.materials.append(m); bpy.context.object.name='Ceiling'
# --- свет
TOP=area('TopCool',4.2,4.2,1500,(.80,.89,1),only=False); GOLD=area('WarmGold',2.6,1.2,300,(1,.66,.34)); GOLD2=area('WarmStrip',.7,4,160,(1,.74,.46)); TEAL=area('TealRim',1.2,5,520,(.55,.74,1)); FACE=area('Face',3.2,3.2,150,(.86,.95,1))
sl=bpy.data.lights.new('Caustic','SPOT'); sl.energy=5200; sl.spot_size=math.radians(62); sl.spot_blend=.6; sl.shadow_soft_size=.06; sl.color=(.74,.90,1); sl.use_nodes=True; n,l=sl.node_tree.nodes,sl.node_tree.links; em=[x for x in n if x.type=='EMISSION'][0]; tc=N(n,'ShaderNodeTexCoord'); CW=N(n,'ShaderNodeValue'); v1=N(n,'ShaderNodeTexVoronoi',voronoi_dimensions='4D',feature='SMOOTH_F1'); v1.inputs['Scale'].default_value=9; l.new(tc.outputs['Normal'],v1.inputs['Vector']); l.new(CW.outputs[0],v1.inputs['W']); l.new(math_(n,l,'ADD',math_(n,l,'MULTIPLY',math_(n,l,'POWER',v1.outputs['Distance'],3.),7.),.18),em.inputs['Strength']); CAU=bpy.data.objects.new('Caustic',sl); sc.collection.objects.link(CAU)
# --- кристаллы
crng=np.random.default_rng(14); CRY=None
def crystal_mat(name,dens,frost,rough=.02):
    """Прозрачный лёд: чистые грани, цвет только за счёт толщины (поглощение), местами иней и сколы."""
    m,n,l,p=nodes(name); tc=N(n,'ShaderNodeTexCoord'); v=tc.outputs['Object']; a=noise(n,l,v,1.5,10,.68,.35); b=noise(n,l,v,7,8,.62); mp=N(n,'ShaderNodeMapping'); mp.inputs['Scale'].default_value=(1.,1.,.16); mp.inputs['Rotation'].default_value=(.3,.2,0); l.new(v,mp.inputs[0]); ve=noise(n,l,mp.outputs[0],3.4,9,.66,.25)
    f=rng(n,l,math_(n,l,'ADD',math_(n,l,'MULTIPLY',a,.6),math_(n,l,'MULTIPLY',ve,.4)),.50,.74); p.inputs['Base Color'].default_value=(.90,.97,1,1); l.new(math_(n,l,'SUBTRACT',1.,math_(n,l,'MULTIPLY',f,frost)),p.inputs['Transmission Weight']); l.new(rng(n,l,b,.45,.80,rough,.26),p.inputs['Roughness']); p.inputs['IOR'].default_value=1.32
    bp=N(n,'ShaderNodeBump'); bp.inputs['Distance'].default_value=.05; bp.inputs['Strength'].default_value=.20; l.new(math_(n,l,'ADD',b,math_(n,l,'MULTIPLY',ve,.8)),bp.inputs['Height']); l.new(bp.outputs[0],p.inputs['Normal'])
    ab=N(n,'ShaderNodeVolumeAbsorption'); ab.inputs['Color'].default_value=(.30,.76,.92,1); ab.inputs['Density'].default_value=dens; l.new(ab.outputs[0],n['Material Output'].inputs['Volume']); return m
CRY=crystal_mat('Crystal',.55,.45); CRYF=crystal_mat('CrystalFar',.42,.60,.05)
# внутренние трещины: полупрозрачные вуали внутри льда
m=bpy.data.materials.new('Veil'); m.use_nodes=True; n,l=m.node_tree.nodes,m.node_tree.links; n.clear(); o_=n.new('ShaderNodeOutputMaterial'); tr=n.new('ShaderNodeBsdfTransparent'); gl=n.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value=.22; gl.inputs['Color'].default_value=(.86,.97,1,1); tl=n.new('ShaderNodeBsdfTranslucent'); tl.inputs['Color'].default_value=(.80,.95,1,1); ms=n.new('ShaderNodeMixShader'); ms.inputs[0].default_value=.55; l.new(gl.outputs[0],ms.inputs[1]); l.new(tl.outputs[0],ms.inputs[2]); tc=N(n,'ShaderNodeTexCoord'); a=noise(n,l,tc.outputs['Object'],2.6,10,.70,.9); mx=n.new('ShaderNodeMixShader'); l.new(math_(n,l,'MULTIPLY',rng(n,l,a,.52,.74),.62),mx.inputs[0]); l.new(tr.outputs[0],mx.inputs[1]); l.new(ms.outputs[0],mx.inputs[2]); l.new(mx.outputs[0],o_.inputs[0]); VEIL=m
def crystal(base,dir_,L,R,mat,tip=.30,seed=0):
    q=np.random.default_rng(seed); ns=6; a=np.sort(np.arange(ns)*math.tau/ns+q.uniform(-.24,.24,ns)); rad=R*q.uniform(.78,1.18,ns); P=[]
    for z,k in ((-.06*L,.90),(.25*L,1.0),((1-tip)*L,.86)): P+=[(rad[i]*k*math.cos(a[i]),rad[i]*k*math.sin(a[i]),z+(q.uniform(-.10,.10)*L*tip if z>.5*L else 0)) for i in range(ns)]
    P+=[(q.uniform(-.25,.25)*R,q.uniform(-.25,.25)*R,L),(q.uniform(-.45,.45)*R,q.uniform(-.45,.45)*R,L*q.uniform(.93,.975))]
    bm=bmesh.new(); [bm.verts.new(p) for p in P]; h=bmesh.ops.convex_hull(bm,input=bm.verts); bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS'); bmesh.ops.dissolve_limit(bm,angle_limit=.05,verts=bm.verts,edges=bm.edges); bmesh.ops.bevel(bm,geom=bm.edges[:],offset=.022*R+.008,segments=2,affect='EDGES',profile=.5,clamp_overlap=True); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); me=bpy.data.meshes.new('Crystal'); bm.to_mesh(me); bm.free(); me.materials.append(mat)
    o=bpy.data.objects.new('Crystal',me); sc.collection.objects.link(o); o.location=base; o.rotation_euler=Vector(dir_).to_track_quat('Z','Y').to_euler()
    if R>.3:      # трещины держим внутри грани, чтобы не выходили наружу
        Vv=[];Ff=[]
        for i in range(2 if R<.8 else 4):
            zc=q.uniform(.12,(1-tip)*.92)*L; t=q.uniform(0,math.tau); nrm=Vector((math.cos(t),math.sin(t),q.uniform(.3,1.6))).normalized(); u=nrm.orthogonal().normalized(); vv=nrm.cross(u); k0=len(Vv); r0=R*.62
            for j in range(18): c_,s_=math.cos(math.tau*j/18),math.sin(math.tau*j/18); pt=(u*c_+vv*s_); hr=math.hypot(pt.x,pt.y); pt=pt*(r0/max(hr,.42))*q.uniform(.86,1.); Vv.append((pt.x,pt.y,zc+pt.z))
            Ff.append(list(range(k0,k0+18)))
        mv=bpy.data.meshes.new('Veil'); mv.from_pydata(Vv,[],Ff); mv.materials.append(VEIL); ov=bpy.data.objects.new('Veil',mv); sc.collection.objects.link(ov); ov.location=o.location; ov.rotation_euler=o.rotation_euler; ov.visible_shadow=False
    return o
if max(FR)>=196:
    k=0
    for x,y,L,R_,tx,ty in ((-1.7,8.2,14.6,1.75,-.10,.03),(1.2,9.4,17.2,2.15,.05,.02),(-4.4,9.0,12.6,1.55,-.24,.05),(4.6,8.4,13.6,1.55,.20,0),(.2,6.6,11.6,1.0,-.02,-.03),(3.0,7.2,12.2,.95,.10,-.02),(-3.0,7.0,11.8,.90,-.15,-.02),(-8.0,10.5,13.6,1.8,-.34,.0),(8.8,11,15.0,1.9,.32,.1),(-11.5,13,15.5,2.2,-.36,0),(12.5,14,17,2.3,.36,0)): k+=1; crystal((x,y,-65),(tx,ty,1),L,R_,CRYF,.26,k)
    for x,y,L,R_,tx,ty in ((-6.3,3.6,12.2,1.0,-.26,.0),(-5.2,4.6,13.4,1.05,-.14,.04),(-7.6,1.8,10.6,1.05,-.42,-.08),(6.2,3.4,11.8,.95,.28,.0),(5.4,5.0,13.8,1.0,.15,.05),(7.8,2.0,11.2,1.0,.44,-.05),(-4.3,1.9,8.6,.62,-.30,-.05),(4.4,1.6,8.9,.66,.32,-.08),(-3.4,3.2,11.5,.72,-.16,0),(3.5,3.4,11.2,.70,.17,.02)): k+=1; crystal((x,y,-65),(tx,ty,1),L,R_,CRY,.30,k)
    for i in range(26):
        t=math.tau*i/26+crng.uniform(-.1,.1); rr_=crng.uniform(.35,1.9); L=crng.uniform(3.2,6.6)*(1.15-.32*rr_); k+=1; crystal((rr_*math.cos(t),.6+rr_*math.sin(t),-61.6),(math.cos(t)*(.18+.24*rr_),math.sin(t)*(.18+.24*rr_),1),L,crng.uniform(.17,.42),CRY,.34,100+k)
    for i in range(22):
        sd_=-1 if i%2 else 1; x=sd_*crng.uniform(2.4,7.2); y=crng.uniform(-3.6,.6); k+=1; crystal((x,y,-62.5),(sd_*crng.uniform(.10,.5),crng.uniform(-.35,.05),1),crng.uniform(3.0,6.6),crng.uniform(.22,.60),CRY,.36,200+k)
    for i,(x,y,z,e,c) in enumerate(((-3.2,6.6,-52,900,(.60,.88,1)),(3.8,6.8,-50,950,(.60,.88,1)),(.3,14.5,-48,4200,(.60,.88,1)),(-6.5,2.2,-52,900,(.56,.88,1)),(6.8,2.2,-52,900,(.56,.88,1)),(-1.4,2.4,-57.0,900,(1,.58,.26)),(1.9,2.0,-57.4,950,(1,.58,.26)),(-5.6,.6,-58.5,420,(1,.62,.32)),(5.8,.4,-58.5,420,(1,.62,.32)))):
        q=bpy.data.lights.new('Glow','POINT'); q.energy=e; q.color=c; q.shadow_soft_size=.5; o=bpy.data.objects.new('Glow',q); o.location=(x,y,z); o.visible_camera=False; o.visible_transmission=False; sc.collection.objects.link(o)
if max(FR)>=196:
    for nm_,p_,t_,sz,e,c in (('CTop',(-3,2,-37),(0,7,-54),(16,9),2300,(.66,.90,1)),('CRimL',(-15,9,-46),(0,7,-54),(3,16),1700,(.60,.88,1)),('CRimR',(15,11,-44),(1,7,-52),(3,16),1700,(.60,.88,1)),('CWarm',(5.5,-3.5,-60),(1.5,4,-54),(5,2.0),780,(1,.60,.28))):
        o=area(nm_,sz[0],sz[1],e,c,only=False); aim(o,p_,t_)
if max(FR)>=196:   # светящийся фон, который видят только преломлённые лучи: грани получают глубину и рисунок
    m=bpy.data.materials.new('Back'); m.use_nodes=True; n,l=m.node_tree.nodes,m.node_tree.links; n.clear(); o_=n.new('ShaderNodeOutputMaterial'); e=n.new('ShaderNodeEmission'); g=N(n,'ShaderNodeNewGeometry'); pos=g.outputs['Position']; sp=N(n,'ShaderNodeSeparateXYZ'); l.new(pos,sp.inputs[0]); mp=N(n,'ShaderNodeMapping'); mp.inputs['Scale'].default_value=(.30,.30,.05); l.new(pos,mp.inputs[0]); st=rng(n,l,noise(n,l,mp.outputs[0],1.,5,.6),.40,.68,.04,1.); hz=rng(n,l,sp.outputs[2],-66,-42,.10,1.)
    dx=math_(n,l,'POWER',math_(n,l,'MULTIPLY',math_(n,l,'SUBTRACT',sp.outputs[0],1.5),.16),2.); dz=math_(n,l,'POWER',math_(n,l,'MULTIPLY',math_(n,l,'ADD',sp.outputs[2],58.),.20),2.); wm=math_(n,l,'EXPONENT',math_(n,l,'MULTIPLY',math_(n,l,'ADD',dx,dz),-1.)); l.new(mixc(n,l,math_(n,l,'MULTIPLY',wm,.85),(.34,.72,.90),(1.,.58,.27)),e.inputs[0]); l.new(math_(n,l,'MULTIPLY',math_(n,l,'ADD',math_(n,l,'MULTIPLY',st,hz),math_(n,l,'MULTIPLY',wm,.7)),1.5),e.inputs[1]); l.new(e.outputs[0],o_.inputs[0])
    bpy.ops.mesh.primitive_plane_add(size=1,location=(0,24,-52),rotation=(math.pi/2,0,0)); o=bpy.context.object; o.scale=(80,40,1); o.data.materials.append(m); o.visible_camera=False; o.visible_diffuse=False; o.visible_glossy=False; o.visible_shadow=False; m.cycles.emission_sampling='NONE'
MIR=area('Mirror',4,4,1,(1,.95,.88)); FRONT=area('Front',5,5,1,(1,.93,.84)); SPK=[area('Spark',.42,.42,1,c) for c in ((1,.95,.88),(.86,.95,1),(1,.92,.80),(.9,.97,1),(1,1,1))]; SAP=[x for x in bpy.data.materials['Sapphire'].node_tree.nodes if x.type=='MATH'][0]
MOTE=bpy.data.materials.new('Mote'); MOTE.use_nodes=True; MOTE.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.7,.85,.9,1); MOTE.node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value=(.35,.75,.85,1); MOTE.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=.22
BUBM=glass('AirBubble',.752)[0]
def under_frame(f,p,w,cv):
    fin=float(T.ss(222,250,f))
    if p[2]>-.42: CO.location.z=-.42
    cv=CO.location.copy(); fwd=(w-cv).normalized(); right=fwd.cross(Vector((0,0,1))).normalized(); up=right.cross(fwd); q=lambda a,b,c: w+right*a+up*b-fwd*c; d=-w.z; k=math.exp(-d*.0135); warm=float(T.ss(170,250,f)); dive=float(T.ss(T.DIVE,T.N-1,f)); mac=float(T.ss(186,202,f)*(1-T.ss(222,238,f)))
    aim(TOP,w+Vector((.6,.8,7.5)),w); TOP.data.energy=(900*k+240)*(1-.70*mac)*(1-.62*fin); aim(CAU,w+Vector((.8,-1.0,9.0)),w); sl.energy=3600*k+700; aim(GOLD,q(3.6,-2.0,2.4),w); GOLD.data.energy=(190+360*warm)*(1-.70*mac); aim(GOLD2,q(-3.4,-.4,1.9),w); GOLD2.data.energy=(80+200*warm)*(1-.62*mac); aim(TEAL,q(-3.2,1.2,-2.6),w); TEAL.data.energy=360*(1-.55*float(T.ss(163,172,f)))*(1-.75*mac); aim(FACE,q(-1.6,4.2,4.4),w); FACE.data.energy=(140+90*warm)*(1-.62*mac)-60*dive
    aim(FRONT,q(.6,1.6,7.),w); FRONT.data.energy=1+230*fin; SAP.inputs[1].default_value=.11*(1-.85*mac)
    for i,(o,(x_,y_,z_)) in enumerate(zip(SPK,((-2.3,2.6,5.2),(2.8,1.5,5.0),(1.2,3.6,4.6),(-3.1,-.6,5.4),(.3,-2.6,5.6)))): aim(o,q(x_+.25*math.sin(f*.05+i),y_,z_),w); o.data.energy=(14+105*fin)*(1-min(1,max(0,(f-296)/4)))   # вблизи лампы отражались бы в стекле квадратами
    # софтбокс, который всегда стоит там, где его отражает циферблат или механизм
    nn_=PIVOT.rotation_euler.to_matrix()@Vector((0,0,1)); vv_=(cv-w).normalized(); dt_=nn_.dot(vv_); nn_=nn_ if dt_>0 else -nn_; rf=(2*abs(dt_)*nn_-vv_).normalized(); aim(MIR,w+rf*5.5+up*1.1+right*.8,w); MIR.data.energy=.5+(62 if dt_>0 else 95)*float(T.ss(.12,.5,abs(dt_))*T.ss(170,182,f)*(1-T.ss(226,242,f)))
    TW.outputs[0].default_value=f*.045; CW.outputs[0].default_value=f*.040; WBG.inputs[1].default_value=.40+.75*math.exp(-d*.030)
    if 'bub' in DYN: o=DYN.pop('bub'); me=o.data; bpy.data.objects.remove(o); bpy.data.meshes.remove(me)
    for kk in ('ice','mote'):
        if kk in DYN: o=DYN.pop(kk); me=o.data; bpy.data.objects.remove(o); bpy.data.meshes.remove(me)
    near=lambda x,rz: x[(np.abs(x[:,2]-cv.z)<rz)&(np.linalg.norm(x[:,:3]-np.array(cv),axis=1)>.55+x[:,3]*4)]
    j=f-int(PB[0])
    if 0<=j<len(PB): i_=int(j); t_=j-i_; b=near(BUBS[i_] if t_<1e-6 else BUBS[i_]*(1-t_)+BUBS[min(i_+1,len(BUBS)-1)]*t_,17); big=b[b[:,3]>.03]; DYN['bub']=spheres('Bubbles',BUBM,b,S2,squash=.86)
    ic=P['ice'].copy(); v=P['icev']; a=f-150; ic[:,2]=np.minimum(ic[:,2]+v[:,0]*a,-.45); ic[:,3:6]+=v[:,1:]*a; ic=ic[(np.abs(ic[:,2]-cv.z)<16)&(np.linalg.norm(ic[:,:3]-np.array(cv),axis=1)>1.4+ic[:,6]*3)&(np.linalg.norm(ic[:,:3]-np.array(w),axis=1)>2.3)]; DYN['ice']=shards('Floes',ICE,ic)
    mo=P['mote'].copy(); mo[:,:3]+=P['motev']*a; DYN['mote']=spheres('Motes',MOTE,near(mo,13),S1)
sc.world.mist_settings.start=0; sc.world.mist_settings.depth=80; sc.world.mist_settings.falloff='LINEAR'; sc.view_layers[0].use_pass_mist=True
