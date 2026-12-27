import os as _os; _R=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
import bpy,sys; sys.path.insert(0,(_R+'/blender')); import watch
out=sys.argv[-1]; bpy.ops.wm.read_factory_settings(use_empty=True); r=watch.build_watch(hi=False,proc=False)
dg=bpy.context.evaluated_depsgraph_get(); print('TRIS',sum(len(o.data.loop_triangles) or (o.data.calc_loop_triangles() or len(o.data.loop_triangles)) for o in bpy.data.objects if o.type=='MESH'),'objs',len(bpy.data.objects))
# объединяем неподвижные части по материалам, подвижные узлы сохраняем
mov={'HandH','HandM','HandS','Tourbillon','Balance','Rotor','BalanceBack'}; import collections; G=collections.defaultdict(list)
def anchor(o):
    while o and o.name not in mov: o=o.parent
    return o
bpy.context.view_layer.update()
for o in list(bpy.data.objects):
    if o.type=='MESH': G[(anchor(o) or r).name].append(o)
for k,L in G.items():
    p=bpy.data.objects[k]; bpy.ops.object.select_all(action='DESELECT')
    for o in L: o.data=o.data.copy(); m=o.matrix_world.copy(); o.parent=None; o.matrix_world=m; o.select_set(True)
    bpy.context.view_layer.objects.active=L[0]; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); bpy.ops.object.join(); j=bpy.context.object; j.name=k+'_mesh'; m=j.matrix_world.copy(); j.parent=p; j.matrix_parent_inverse=p.matrix_world.inverted(); j.matrix_world=m
for o in list(bpy.data.objects):
    if o.type=='EMPTY' and o.name not in mov and o!=r and not o.children: bpy.data.objects.remove(o)
# затенение в щелях и под корпусом: для каждой вершины с её нормалью считаем, сколько неба ей видно (трассирует embree, blender/ao.py)
import numpy as np,subprocess,os
bpy.context.view_layer.update(); M=[o for o in bpy.data.objects if o.type=='MESH']; TT=[]; PP=[]; NN=[]; n0=0; span=[]
for o in M:
    m=o.data; m.calc_loop_triangles(); w=np.array(o.matrix_world); co=np.empty(len(m.vertices)*3,np.float32); m.vertices.foreach_get('co',co); co=co.reshape(-1,3)@w[:3,:3].T+w[:3,3]
    vi=np.empty(len(m.loops),np.int32); m.loops.foreach_get('vertex_index',vi); no=np.empty(len(m.loops)*3,np.float32); m.corner_normals.foreach_get('vector',no); no=no.reshape(-1,3)@np.linalg.inv(w[:3,:3]); no/=np.maximum(np.linalg.norm(no,axis=1,keepdims=True),1e-9)
    t=np.empty(len(m.loop_triangles)*3,np.int32); m.loop_triangles.foreach_get('vertices',t); mi=np.empty(len(m.loop_triangles),np.int32); m.loop_triangles.foreach_get('material_index',mi); glass=np.array([bool(q and q.name.startswith('Sapphire')) for q in m.materials] or [False]); t=t.reshape(-1,3)[~glass[np.minimum(mi,len(glass)-1)]]
    TT.append(co[t]); PP.append(co[vi]); NN.append(no); span.append((o,n0,n0+len(vi))); n0+=len(vi)
os.makedirs((_R+'/cache'),exist_ok=True); Z=(_R+'/cache/ao_'); np.savez(Z+'in.npz',t=np.concatenate(TT).astype(np.float32),p=np.concatenate(PP).astype(np.float32),n=np.concatenate(NN).astype(np.float32)); subprocess.run([os.environ.get('PYAO','python3'),(_R+'/blender/ao.py'),Z+'in.npz',Z+'out.npy'],check=True); AO=np.load(Z+'out.npy')
for o,a,b in span:
    c=o.data.color_attributes.new('AO','BYTE_COLOR','CORNER'); v=np.ones((b-a,4),np.float32); v[:,:3]=AO[a:b,None]; c.data.foreach_set('color',v.ravel()); o.data.color_attributes.active_color=c; o.data.color_attributes.render_color_index=o.data.color_attributes.find('AO')
bpy.ops.export_scene.gltf(filepath=out,export_format='GLB',export_yup=True,export_apply=False,export_image_format='WEBP',export_image_quality=88,export_tangents=False,export_vertex_color='ACTIVE',export_all_vertex_colors=False)
# у текстур циферблата одна развёртка: экспортёр пишет texCoord -1, оптимизатор из-за этого её выбрасывает
b=open(out,'rb').read().replace(b'"texCoord":-1',b'"texCoord":0 '); open(out,'wb').write(b)
