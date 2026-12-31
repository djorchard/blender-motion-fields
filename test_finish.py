"""Validate the finishing effects and optionally save a standalone demo."""
import bpy
import sys
from pathlib import Path
from math import pi, cos, sin
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).parent))
bpy.ops.wm.read_factory_settings(use_empty=True)
import blender_motion_fields as mf
mf.register()
scene=bpy.context.scene
s=scene.bmf
scene.render.engine="CYCLES"
scene.cycles.samples=4
scene.cycles.max_bounces=2
scene.render.resolution_x=800
scene.render.resolution_y=400
scene.render.resolution_percentage=100
scene.render.fps=24
scene.frame_end=72
scene.world=bpy.data.worlds.new("Midnight")
scene.world.color=(.009,.018,.05)
bpy.ops.object.camera_add(location=(0,0,10))
scene.camera=bpy.context.object
scene.camera.data.type="ORTHO"
scene.camera.data.ortho_scale=10
bpy.ops.object.light_add(type="AREA",location=(-3,3,5))
light=bpy.context.object
light.data.energy=650
light.data.size=5
light.rotation_euler=(-light.location).to_track_quat('-Z','Y').to_euler()

def surface(ob,color,power=0):
    mat=bpy.data.materials.new("Ink")
    bs=mat.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value=(*color,1)
    bs.inputs["Emission Color"].default_value=(*color,1)
    bs.inputs["Emission Strength"].default_value=power
    ob.data.materials.append(mat)
    return mat

def run(name,frame,objects=(),**options):
    scene.frame_set(frame)
    assert bpy.ops.bmf.preset(name_key=name)=={'FINISHED'}
    for prop,val in options.items():
        setattr(s,prop,val)
    return mf.build(scene,list(objects),s)

def title(text,loc,size):
    bpy.ops.object.text_add(location=loc)
    ob=bpy.context.object
    ob.data.body=text
    ob.data.size=size
    ob.data.extrude=.025
    ob.data.bevel_depth=.006
    return ob

def hide(ob):
    ob.hide_render=ob.hide_viewport=True

sub=title("F I E L D S    /    1 . 3",(-1.2,-.84,0),.35)
surface(sub,(.3,.87,1),.45)
typed=run("Type on",1,[sub])
hide(sub)
for frame in range(1,27):
    scene.frame_set(frame)
    visible=[ob for ob in typed.objects if not ob.hide_render]
    assert len(visible)==int(frame>1)
    if frame>=25:
        assert visible[0].data.body==sub.data.body

main=title("MOTION",(-1.28,-.31,0),1.38)
original=surface(main,(.54,.73,.91),.18)
sweep=run("Pearl sweep",19,[main],duration=42,energy=5)
assert main.active_material==original and sweep.objects[0].active_material!=original
hide(main)
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=5,radius=1.32,location=(-3,0,0))
orb=bpy.context.object
surface(orb,(.055,.39,.64))
bpy.ops.object.shade_smooth()
result=run("Heat ripple",1,[orb],duration=70,strength=.48,travel=2)
hide(orb)
ball=next(o for o in result.objects if o.type=='MESH')
assert not orb.modifiers
for f in (1,36,71):
    scene.frame_set(f)
    ev=ball.evaluated_get(bpy.context.evaluated_depsgraph_get())
    delta=max((v.co-w.co).length for v,w in zip(ev.data.vertices,orb.data.vertices))
    assert (delta>.05 if f==36 else delta<1e-5)

bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3,radius=.085)
point=bpy.context.object
surface(point,(1,.58,.17),35)
for f in range(1,73):
    a=pi*(1-(f-1)/71)

    point.location=(-3+1.48*cos(a),1.48*sin(a),1.5)
    point.keyframe_insert("location",frame=f)

custom=bpy.data.node_groups.new("Existing","CompositorNodeTree")
scene.compositing_node_group=custom
try:
    run("Blue anamorphic",1)
except ValueError:
    assert scene.compositing_node_group==custom and not custom.nodes
else:
    raise AssertionError("Overwrote compositor")
scene.compositing_node_group=None
bpy.data.node_groups.remove(custom)
for preset, look in [("Moonlight","MOON"), ("Warm sunset","SUNSET")]:
    temp=run(preset,1)
    gain=next(i for n in temp.nodes for i in n.inputs if i.identifier=="Color Gain")
    assert (Vector(gain.default_value[:3])-Vector(mf.LOOKS[look][1])).length<.00001
    scene.compositing_node_group=None
    bpy.data.node_groups.remove(temp)
tree=run("Blue anamorphic",1)
assert run("Soft bloom",1)==tree
assert run("Teal and amber",1)==tree
assert {n.get("bmf_stage") for n in tree.nodes}=={None,"FLARE","GRADE","BLOOM"}
assert len(tree.links)==6
assert any(i.identifier=="Color Gain" and i.default_value[0]>1 for n in tree.nodes for i in n.inputs)
scene.frame_set(1)
bpy.ops.object.select_all(action='DESELECT')
print("PASS all five finishing effects")
if "--" in sys.argv:
    target=Path(sys.argv[sys.argv.index("--")+1]).resolve()
    target.mkdir(parents=True,exist_ok=False)
    scene.render.filepath="//frames/"
    bpy.ops.wm.save_as_mainfile(filepath=str(target/"Finish.blend"))
