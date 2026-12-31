# SPDX-License-Identifier: GPL-3.0-or-later
"""Run in a disposable Blender factory session."""
import sys
from pathlib import Path
import bpy


sys.path.insert(0, str(Path(__file__).parent))
import blender_motion_fields as mf

mf.register()
scene = bpy.context.scene
scene.cursor.location = (1, 2, 3)
origin = scene.cursor.location.copy()
bpy.ops.object.select_all(action="DESELECT")
settings = scene.bmf
seen = set()

for name, preset in mf.PRESETS.items():
    mode = preset["effect"]
    if mode not in mf.ELEMENTS:
        continue
    seen.add(mode)
    scene.frame_set(7)
    assert bpy.ops.bmf.preset(name_key=name) == {"FINISHED"}
    assert settings.effect == mode
    settings.duration = 39
    if mode in ("RAIN", "SNOW"):
        settings.count = 36
    assert bpy.ops.bmf.build() == {"FINISHED"}
    group = scene.collection.children[-1]
    first = group.objects[0]
    scene.frame_set(23)
    if mode == "LIGHTNING":
        assert len(group.objects) == settings.forks + 1
        spine = first.data.splines[0].points
        assert abs(spine[0].co.z - settings.height) < 1e-5
        assert spine[-1].co.z == 0 and first.data.bevel_depth > 0
        assert all(any((o.data.splines[0].points[0].co - p.co).length < 1e-5
                       for p in spine) for o in list(group.objects)[1:])
    elif mode in ("RAIN", "SNOW"):
        assert len(group.objects) == settings.count
        assert len({o.data for o in group.objects}) == 1
        # Distinguish the rapid wrap from a drop drifting upwards or pausing.
        scene.frame_set(7)
        last = [o.location.z for o in group.objects]
        for frame in range(8, 47):
            scene.frame_set(frame)
            for i, ob in enumerate(group.objects):
                delta = ob.location.z - last[i]
                assert delta < 0 or delta > .7 * settings.height, (i, frame, delta)
                assert -.001 <= ob.location.z - origin.z <= settings.height + .001
                last[i] = ob.location.z
        scene.frame_set(47)
        assert all(o.hide_render for o in group.objects)
    elif mode == "EXPLOSION":
        assert len(group.objects) == 24 + settings.count
        assert (first.location-origin).length > .1 and first.scale.x > 0
        scene.frame_set(46)
        assert all(o.scale.length < .0001 for o in group.objects)
    elif mode == "PORTAL":
        assert len(group.objects) == 7 + settings.count
        assert first.scale.x > .9 and abs(first.rotation_euler.y) > .1
        scene.frame_set(46)
        assert all(o.scale.length < .0001 for o in group.objects)
    print("PASS", mode)

assert seen == set(mf.ELEMENTS)
mf.unregister()
