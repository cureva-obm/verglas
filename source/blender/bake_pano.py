import os as _os; _R=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
import bpy,sys,time,math; sys.path.insert(0,(_R+'/blender')); import env; from mathutils import Euler
out,W,spp=sys.argv[-3],int(sys.argv[-2]),int(sys.argv[-1]); bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; env.terrain('cache/polar_final.npy'); so,sd=env.sun(*env.SUN); env.sky(sd)
m,n,l,p=env.nodes('lake'); p.inputs['Base Color'].default_value=(.02,.05,.065,1); p.inputs['Roughness'].default_value=.3; bpy.ops.mesh.primitive_plane_add(size=1400); bpy.context.object.data.materials.append(m)
c=bpy.data.cameras.new('c'); co=bpy.data.objects.new('c',c); sc.collection.objects.link(co); sc.camera=co; co.location=env.PC; co.rotation_euler=(math.pi/2,0,0); c.type='PANO'; c.panorama_type='EQUIRECTANGULAR'; c.clip_end=3000
c.latitude_min,c.latitude_max=map(math.radians,env.PB); c.longitude_min,c.longitude_max=map(math.radians,env.PL)
env.setup_render((W,int(W*(env.PB[1]-env.PB[0])/(env.PL[1]-env.PL[0]))),spp); sc.cycles.diffuse_bounces=3; sc.view_layers[0].use_pass_position=False; r=sc.render.image_settings; r.media_type='IMAGE'; r.file_format='OPEN_EXR'; r.color_depth='16'; r.exr_codec='ZIP'
sc.render.filepath=out; t=time.time(); bpy.ops.render.render(write_still=True); print('PANO %.1f'%(time.time()-t),flush=True)
