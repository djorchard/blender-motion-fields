"""Check the four volume presets and optionally write a Cycles demo scene."""
from pathlib import Path
import sys
import bpy
from mathutils import Vector
sys.path.insert(0, str(Path(__file__).parent))
bpy.ops.wm.read_factory_settings(use_empty=True)
import blender_motion_fields as mf
mf.register()
sc = bpy.context.scene
sc.world = bpy.data.worlds.new("Midnight")
sc.world.node_tree.nodes.get("Background").inputs[0].default_value = (.008,.014,.03,1)
sc.render.engine = "CYCLES"
sc.cycles.samples = 8
sc.cycles.use_denoising = True
sc.cycles.max_bounces = 2
sc.cycles.volume_bounces = 0
sc.render.resolution_percentage = 100
sc.render.resolution_x = 960
sc.render.resolution_y = 480
sc.render.fps = 24
sc.frame_end = 72
sc.render.filepath = "//frames/"
s = sc.bmf
for i, name in enumerate(["Campfire","Torch","Chimney smoke","Steam"]):
    sc.frame_set(1)
    assert bpy.ops.bmf.preset(name_key=name)=={'FINISHED'}
    sc.cursor.location = ((i-1.5)*2.6, 0, 0)
    assert not bpy.context.selected_objects
    assert bpy.ops.bmf.build()=={'FINISHED'}
    obj = sc.collection.children[-1].objects[0]
    assert (obj.location-sc.cursor.location).length<.0001
    assert min(v.co.z for v in obj.data.vertices)==0
    assert abs(max(v.co.z for v in obj.data.vertices)-s.height)<.001
    tree = obj.active_material.node_tree
    assert next(n for n in tree.nodes if n.type=='OUTPUT_MATERIAL').inputs['Volume'].is_linked
    motion = next(n for n in tree.nodes if n.label=='Rising flow')
    for f in (0,.5,1):
        sc.frame_set(1+int(f*s.duration))
        assert abs(motion.inputs[1].default_value[2]+f*s.rise)<.001
    obj.name=name
sc.frame_set(1)
bpy.ops.object.camera_add(location=(0,-15,1.85))
cam=sc.camera=bpy.context.object
cam.rotation_euler=(Vector((0,0,1.85))-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.type='ORTHO'
cam.data.ortho_scale=10.7
for pos,power in [((3,-4,6),550),((2,3,4),900)]:
    bpy.ops.object.light_add(type='AREA',location=pos)
    lamp=bpy.context.object
    lamp.data.size=4
    lamp.data.energy=power
    lamp.rotation_euler=(Vector((2,0,1.6))-lamp.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.select_all(action='DESELECT')
print("PASS Fire and Smoke with four presets")
if "--" in sys.argv:
    target=Path(sys.argv[sys.argv.index("--")+1]).resolve()
    target.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.save_as_mainfile(filepath=str(target/"Volumes.blend"))
