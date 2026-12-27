import os as _os; _R=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
import bpy,sys,time,math,json; sys.path.insert(0,(_R+'/blender')); import env; from mathutils import Vector
a=sys.argv[sys.argv.index('--')+1:]; W,H,spp=int(a[1]),int(a[2]),int(a[3])
for z in a[4:]:
    az,sa,se=map(float,z.split('_')); bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; env.terrain(f'cache/polar_{az:.0f}.npy'); so,sd=env.sun(sa,se); env.sky(sd)
    bpy.ops.mesh.primitive_plane_add(size=1400); bpy.context.object.data.materials.append(env.ice_top())
    c=bpy.data.cameras.new('c'); co=bpy.data.objects.new('c',c); sc.collection.objects.link(co); sc.camera=co; co.location=(0,-10,3.4); co.rotation_euler=(Vector((0,60,13))-co.location).to_track_quat('-Z','Y').to_euler(); c.lens=30; c.clip_end=3000
    env.setup_render((W,H),spp); bpy.context.view_layer.update(); f=f'{a[0]}/env_{z}'; sc.render.filepath=f+'.exr'; json.dump(dict(cam=env.cam_dict(),sun=list(sd)),open(f+'.json','w')); t=time.time(); bpy.ops.render.render(write_still=True); print('ENV',z,'%.1f'%(time.time()-t),flush=True)
