"""Run in Blender with --factory-startup -b -P demo.py -- NEW_FOLDER."""
import sys, bpy, random, math
from pathlib import Path
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).parent))
import blender_motion_fields as mf
out=Path(sys.argv[sys.argv.index("--")+1])
out.mkdir(parents=True,exist_ok=False)
if not hasattr(bpy.types.Scene,"bmf"):
    mf.register()
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.world=bpy.data.worlds.new("Midnight")
sc.world.color=(.008,.012,.036)
sc.render.engine='BLENDER_WORKBENCH'
sh=sc.display.shading
sh.light='STUDIO'
sh.color_type='MATERIAL'
sh.background_type='WORLD'
sh.show_specular_highlight=True
sh.show_cavity=True
sh.cavity_type='WORLD'
sc.display.render_aa='8'
sc.render.resolution_x=768
sc.render.resolution_y=432
sc.render.resolution_percentage=100
sc.render.fps=24
sc.frame_end=72
sc.view_settings.view_transform='Standard'
sc.render.filepath=str(out/'frames')+'/'
bpy.ops.object.camera_add(location=(0,-15,4))
cam=sc.camera=bpy.context.object
cam.rotation_euler=(-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.type='ORTHO'
cam.data.ortho_scale=11
def paint(name,col):
    mat=bpy.data.materials.new(name)
    mat.diffuse_color=(*col,1)
    return mat
gold=paint("Honey",(1,.49,.045))
mint=paint("Sea glass",(.05,.96,.74))
rose=paint("Coral",(1,.14,.24))
violet=paint("Iris",(.4,.21,1))
bpy.ops.mesh.primitive_uv_sphere_add(segments=64,ring_count=40)
egg=bpy.context.object
egg.name="Sunrise"
for v in egg.data.vertices:
    v.co.xy*=1-.17*v.co.z
    v.co.z*=1.38
egg.data.materials.append(gold)
bpy.ops.object.shade_smooth()
rng=random.Random(84)
sources=[]
for i in range(44):
    a=rng.random()*math.tau
    r=rng.uniform(2.6,4.9)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=rng.uniform(.06,.15),
        location=(r*math.cos(a),r*math.sin(a),rng.uniform(-1.8,1.8)))
    o=bpy.context.object
    o.name=f"Spark {i:02}"
    o.data.materials.append((mint,rose,violet,gold)[i%4])
    sources.append(o)
s=sc.bmf
s.effect='HELIX'
s.radius=2.1
s.turns=2.35
s.duration=56
s.trail=8
s.arc=.82
s.step=1
group=mf.build(sc,sources,s)
for o in sources:
    o.hide_render=True
    o.hide_set(True)
for o in group.objects:
    if o.type=='CURVE':
        o.data.materials.append(mint)
bpy.ops.object.select_all(action='DESELECT')
egg.select_set(True)
bpy.context.view_layer.objects.active=egg
sc.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(out/'Spiral.blend'))

