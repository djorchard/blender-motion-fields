import bpy,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
import blender_motion_fields as mf
mf.register()
sc=bpy.context.scene
s=sc.bmf
s.duration=72

cube=bpy.context.object
cube.location=(-4,0,0)
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2)
ball=bpy.context.object
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,location=(4,0,0))
egg=bpy.context.object
egg.scale=(.85,.85,1.2)
for mode,src in zip(mf.PHYSICS,[cube,ball,egg]):
    s.effect=mode
    group=mf.build(sc,[src],s)
    src.hide_render=True
    src.hide_set(True)
    bounds={}
    for f in [1,12,17,20,22,23,24,26,48,73]:
        sc.frame_set(f)
        pts=[ev.matrix_world@v.co for o in group.objects for ev in [o.evaluated_get(bpy.context.evaluated_depsgraph_get())] for v in ev.data.vertices]
        bounds[f]=(round(min(v.z for v in pts),3),round(max(v.z for v in pts),3),round(max(v.x for v in pts)-min(v.x for v in pts),3))


    print(mode,bounds)
    assert len(bpy.data.scenes)==1 and sc.rigidbody_world is None
    assert bounds[1][0]>1 and abs(bounds[73][0])<.06
    if mode=="SOFT_BODY":
        assert bounds[26][1]<1.6 and bounds[48][1]>1.8
    if mode=="SHATTER":
        import bmesh
        def volume(ob):
            bm=bmesh.new()
            bm.from_mesh(ob.data)
            assert all(e.is_manifold for e in bm.edges)
            v=bm.calc_volume()*abs(ob.matrix_world.to_3x3().determinant())
            bm.free()
            return v
        assert len(group.objects)==s.pieces and bounds[73][2]>3
        assert abs(sum(volume(o) for o in group.objects)-volume(src))<.0001
    mat=bpy.data.materials.new(mode)
    mat.diffuse_color={'COLLISION':(.08,.55,.96,1),'SOFT_BODY':(.12,.94,.56,1),'SHATTER':(1,.42,.04,1)}[mode]
    for o in group.objects:
        o.data.materials.clear()
        o.data.materials.append(mat)

if "--" in sys.argv:
    out=Path(sys.argv[sys.argv.index("--")+1])
    out.mkdir(parents=True,exist_ok=False)
    bpy.ops.mesh.primitive_plane_add(size=100)
    floor=bpy.context.object
    mat=bpy.data.materials.new("Floor")
    mat.diffuse_color=(.035,.048,.085,1)
    floor.data.materials.append(mat)
    from mathutils import Vector
    cam=sc.camera
    cam.location=(0,-20,6)
    cam.rotation_euler=(Vector((0,0,1.6))-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.type='ORTHO'
    cam.data.ortho_scale=16
    sc.render.engine='BLENDER_WORKBENCH'
    sh=sc.display.shading
    sh.color_type='MATERIAL'
    sh.show_cavity=True
    sh.cavity_type='WORLD'
    sh.show_shadows=True
    sc.display.render_aa='8'
    sc.render.resolution_x=960
    sc.render.resolution_y=400
    sc.render.resolution_percentage=100
    sc.render.filepath=str(out/'frames')+'/'
    sc.frame_end=73
    sc.frame_set(1)
    sc.view_settings.view_transform='Standard'
    bpy.ops.object.select_all(action='DESELECT')
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'Physics.blend'))
# Verify a custom passive collider and two moving bodies in a single bake.
sc.frame_set(1)
s.effect="COLLISION"
s.lift=0
s.restitution=0
bpy.ops.mesh.primitive_cube_add(location=(0,0,.5))
ledge=bpy.context.object
ledge.scale=(4,4,.5)
s.obstacle=ledge
bpy.ops.mesh.primitive_cube_add(size=1,location=(0,0,2))
low=bpy.context.object
bpy.ops.mesh.primitive_cube_add(size=1,location=(0,0,4))
high=bpy.context.object
low.select_set(True)
assert bpy.ops.bmf.build()=={'FINISHED'}
sc.frame_set(73)
heights=sorted(o.location.z for o in sc.collection.children[-1].objects)
print("Stack",heights)
assert len(heights)==2 and abs(heights[0]-1.5)<.05 and abs(heights[1]-2.5)<.05
s.obstacle=None
s.effect="SHATTER"
bpy.ops.mesh.primitive_plane_add()
before=set(bpy.data.collections)
try:
    mf.build(sc,[bpy.context.object],s)
except ValueError as exc:
    assert "closed" in str(exc)
else:
    raise AssertionError("Open surface accepted")
assert set(bpy.data.collections)==before and bpy.context.scene==sc
print("Cleanup OK")
