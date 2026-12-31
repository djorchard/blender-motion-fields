"""Smoke tests on a disposable factory scene."""
from pathlib import Path
import sys
import bpy
sys.path.insert(0,str(Path(__file__).parent))
import blender_motion_fields as mf
mf.register()
scene=bpy.context.scene
scene.frame_set(7)
s=scene.bmf
for name,chosen in mf.PRESETS.items():
    assert bpy.ops.bmf.preset(name_key=name)=={'FINISHED'}
    assert s.start==7 and s.effect==chosen['effect']
    if s.effect not in mf.FX:
        continue
    if s.effect=='NEON':
        bpy.ops.curve.primitive_bezier_curve_add()
    source=bpy.context.object
    group=mf.build(scene,[source],s)
    if s.effect=='BLOOM':
        assert scene.compositing_node_group==group
        try:
            mf.build(scene,[],s)
        except ValueError:
            pass
        else:
            raise AssertionError("Compositor replaced")
        continue
    ob=group.objects[0]
    scene.frame_set(7+s.duration//2)
    if s.effect=='NEON':
        assert .1<ob.data.bevel_factor_end<.9 and source.data.bevel_depth==0
    elif s.effect=='WIGGLE':
        assert (ob.location-source.location).length>.001
    else:
        assert len(group.objects)==s.count and ob.scale.x>0
        scene.frame_set(7+s.duration)
        assert ob.scale.x==0 or ob.data.bevel_depth==0
    scene.frame_set(7)
print("PASS",len(mf.PRESETS),"presets and",len(mf.FX),"effects")
mf.unregister()
