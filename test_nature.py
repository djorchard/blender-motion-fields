# SPDX-License-Identifier: GPL-3.0-or-later
"""Check the water, tornado, fireworks and healing presets in factory Blender."""
from pathlib import Path
import sys
import bpy
sys.path.insert(0, str(Path(__file__).parent))
import blender_motion_fields as mf

mf.register()
scene = bpy.context.scene
scene.cursor.location = (1, 2, 3)
bpy.ops.object.select_all(action='DESELECT')
s = scene.bmf
seen = set()


def open_segments(group):
    return [ob for ob in group.objects if ob.type == 'CURVE'
            and ob.data.bevel_factor_end > ob.data.bevel_factor_start + .001]


for name, preset in mf.PRESETS.items():
    mode = preset["effect"]
    if mode not in mf.NATURAL:
        continue
    scene.frame_set(10)
    assert bpy.ops.bmf.preset(name_key=name) == {'FINISHED'}
    assert s.start == 10 and s.effect == mode
    assert bpy.ops.bmf.build() == {'FINISHED'}
    seen.add(mode)
    group = scene.collection.children[-1]
    scene.frame_set(10+s.duration//2)
    first = group.objects[0]
    if mode == 'SPLASH':
        drops = [o for o in group.objects if o.type=='MESH']
        assert len(drops)==s.count and max(o.location.z for o in drops)>4
        assert first.scale.x>.5 and first.data.bevel_depth>0
        scene.frame_set(10+s.duration)
        assert all(o.scale.length<.001 for o in drops)
    elif mode == 'WATERFALL':
        streams = [o for o in open_segments(group) if o.name.startswith('Cascade')]
        assert streams and any(o.scale.x>.01 for o in group.objects if o.type=='MESH')
        assert streams[0].data.splines[0].points[0].co.z > 4
    elif mode == 'TORNADO':
        assert len(group.objects)==s.count and abs(first.rotation_euler.z)>1
        assert max(o.data.splines[0].points[-1].co.z for o in group.objects)>4
    elif mode == 'FIREWORKS':
        assert len(open_segments(group))==s.count
        assert first.data.bevel_factor_start==1
        scene.frame_set(10+s.duration)
        assert not open_segments(group)
    elif mode == 'HEALING':
        assert any(o.name.startswith("Plus") and len(o.data.splines)==2
                   and o.scale.x>.01 for o in group.objects)
        assert len(open_segments(group))>=6
    if mode in {'WATERFALL','TORNADO'}:
        scene.frame_set(11+s.duration)
        assert all(o.hide_render for o in group.objects)
    print("PASS", mode)
assert seen==set(mf.NATURAL)
mf.unregister()
