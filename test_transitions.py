# SPDX-License-Identifier: GPL-3.0-or-later
"""Check transition masks, timing, source isolation and input validation."""
from pathlib import Path
import sys
import bpy
sys.path.insert(0, str(Path(__file__).parent))
import blender_motion_fields as mf

mf.register()
scene = bpy.context.scene
s = scene.bmf
cube = bpy.data.objects["Cube"]
mat = cube.active_material
before = len(mat.node_tree.nodes)
bpy.ops.object.text_add()
title = bpy.context.object
seen = set()
for name, props in mf.PRESETS.items():
    if props["effect"] not in mf.TRANSITIONS:
        continue
    scene.frame_set(7)
    assert bpy.ops.bmf.preset(name_key=name) == {'FINISHED'}
    seen.add(s.effect)
    s.stagger = 4
    for plane in ("XY", "XZ", "YZ"):
        s.plane = plane
        group = mf.build(scene, [title, cube], s)
        assert len(group.objects) == 2
        for i, ob in enumerate(group.objects):
            assert ob.data not in (cube.data, title.data)
            assert ob.active_material and ob.active_material != mat
            tree = ob.active_material.node_tree
            output = tree.get_output_node('ALL')
            assert output.inputs["Surface"].links[0].from_node.type == 'MIX_SHADER'
            progress = next(n for n in tree.nodes if n.label == 'Reveal')
            for t in (0, .5, 1):
                scene.frame_set(7 + 4*i + round(t*s.duration))
                value = progress.outputs[0].default_value
                assert abs(value - (1-t if s.reverse else t)) < .002
        s.reverse = not s.reverse
assert seen == set(mf.TRANSITIONS)
assert cube.active_material == mat and len(mat.node_tree.nodes) == before
assert not title.material_slots
for sources in ([], [scene.camera]):
    count = len(bpy.data.collections)
    try:
        mf.build(scene, sources, s)
    except ValueError:
        assert len(bpy.data.collections) == count
    else:
        raise AssertionError("Accepted invalid selection")
mf.unregister()
