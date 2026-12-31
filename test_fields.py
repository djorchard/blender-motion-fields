import sys, bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
import blender_motion_fields as mf
mf.register()
sc=bpy.context.scene
s=sc.bmf
cube=bpy.data.objects["Cube"]
cube.location.x=1
sc.frame_set(1)
s.trail=6
s.copies=2
s.stagger=3
for m in mf.MODES:
    s.effect=m
    g=mf.build(sc,[cube],s)
    sc.frame_set(25)
    a=[o for o in g.objects if o.type=="MESH"]
    assert len(a)==2 and cube.animation_data is None and cube.location.x==1
    ob=a[0]
    if m in mf.DEFORM:
        assert abs(ob.modifiers[-1].factor)>.1
    else:
        assert len(g.objects)==4
        assert (ob.location-cube.location).length>.001,m
        assert all(o.data.bevel_factor_end>=o.data.bevel_factor_start for o in g.objects if o.type=='CURVE')
    sc.frame_set(49)
    if m=='RING':
        assert abs(ob.location.length-5)<.001
    if m=='ATTRACT':
        assert abs(ob.location.x-.36)<.001
    if m in {'BOUNCE','GATHER','WAVE'}:
        assert (ob.location-cube.location).length<.001
    print("PASS",m)
s.effect='REPEL'
s.radius=.25
g=mf.build(sc,[cube],s)
assert all(o.location.x==1 for o in g.objects if o.type=='MESH')
mf.unregister()
