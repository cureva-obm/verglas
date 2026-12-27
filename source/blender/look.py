import os as _os; _R=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
import bpy, sys, math, time
sys.path.insert(0, (_R+'/blender')); import watch; from mathutils import Vector
a=sys.argv[sys.argv.index('--')+1:]; out=a[0]; views=a[1].split(','); res=int(a[2]); spp=int(a[3]); kw=dict(x.split('=') for x in a[4:]); NAME=kw.pop('name',None)
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
t=time.time(); w=watch.build_watch(**kw); print('BUILD %.1fs objs %d'%(time.time()-t,len(bpy.data.objects)))
def area(loc,size,e,col,to=(0,0,-.3),sy=None):
    l=bpy.data.lights.new('a','AREA'); l.shape='RECTANGLE'; l.size=size; l.size_y=sy or size; l.energy=e; l.color=col; o=bpy.data.objects.new('a',l); sc.collection.objects.link(o); o.location=loc; o.rotation_euler=(Vector(to)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
area((-4,3,5),3,420,(1,.93,.84)); area((5,-1,3),1.2,300,(.75,.87,1),sy=5); area((0,-5,1.5),5,120,(1,1,1),sy=1); area((3,3,-5),4,350,(1,.95,.9)); area((-5,-2,-3),2,200,(.8,.9,1),sy=5)
if NAME: area((-7,1.5,6),4,520,(1,.96,.90),sy=7); area((1.5,7,4),6,260,(1,.97,.93),sy=2); area((4.5,1,-4),1.5,260,(.86,.93,1),sy=6)
wd=bpy.data.worlds.new('w'); sc.world=wd; wd.use_nodes=True; wd.node_tree.nodes['Background'].inputs[0].default_value=(.012,.014,.018,1)
V={'shop':((-3.1,.9,7.6),(.02,-.02,-.72),78),'cback':((-1.15,.75,-3.9),(0,0,-.30),62),'hero':((2.4,-3.4,6.2),(0,-.15,-.55),62),'front':((0,-.6,9),(0,0,0),75),'back':((-2.2,1.6,-6.4),(0,.0,-.5),40),'macro':((.55,-1.75,1.55),(0,-.25,-.05),62),'side':((6.5,-1.2,1.6),(0,0,-1.0),62),'mark':((-.15,1.5,1.2),(.1,.62,0),110),'backm':((.4,-.9,-2.6),(0,0,-.33),62)}
c=bpy.data.cameras.new('c'); co=bpy.data.objects.new('c',c); sc.collection.objects.link(co); sc.camera=co
sc.render.engine='CYCLES'; sc.render.film_transparent=bool(NAME); sc.render.image_settings.color_mode='RGBA' if NAME else 'RGB'; cy=sc.cycles; cy.samples=spp; cy.use_denoising=True; cy.denoiser='OPENIMAGEDENOISE'; cy.adaptive_threshold=.03; cy.max_bounces=12; cy.transmission_bounces=10; cy.transparent_max_bounces=12; cy.caustics_reflective=False; cy.caustics_refractive=True
sc.render.resolution_x=sc.render.resolution_y=res; sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'; sc.render.use_persistent_data=True
def upright(p,to):
    from mathutils import Matrix
    b=(Vector(p)-Vector(to)).normalized(); r=Vector((0,1,0)).cross(b).normalized(); return Matrix((r,b.cross(r),b)).transposed().to_euler()
for v in views:
    p,to,f=V[v]; co.location=p; c.lens=f; up='Y'; co.rotation_euler=(Vector(to)-Vector(p)).to_track_quat('-Z','Y').to_euler() if v not in ('shop','cback') else upright(p,to); sc.render.filepath=f'{out}/{NAME or v}.png'; t=time.time(); bpy.ops.render.render(write_still=True); print('VIEW %s %.1fs'%(v,time.time()-t),flush=True)
