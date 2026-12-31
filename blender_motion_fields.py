# SPDX-License-Identifier: GPL-3.0-or-later
"""Native Blender motion graphics. All distances are in world units."""
bl_info = dict(name="Blender Motion Fields", author="Motion Fields contributors",
               version=(1, 7, 0), blender=(5, 2, 0), category="Animation",
               location="3D Viewport > Sidebar > Motion Fields")
import bpy
from bpy.props import EnumProperty, FloatProperty, IntProperty, PointerProperty
from mathutils import Vector, Quaternion
from math import atan2, sin, cos, tau, sqrt, ceil, exp
from random import Random

MODES = ("BURST", "GATHER", "ATTRACT", "REPEL", "VORTEX", "RING", "GRID",
         "HELIX", "WAVE", "BOUNCE", "BEND", "TWIST", "TAPER")
FORM = {"RING", "GRID", "HELIX"}
DEFORM = {"BEND", "TWIST", "TAPER"}
FIELD = {"ATTRACT", "REPEL", "VORTEX"}

PHYSICS = ("COLLISION","SOFT_BODY","SHATTER")

def split_mesh(mesh, count, seed, owned):
    """Recursively clip the largest cell by a plane through its interior."""
    import bmesh
    rng=Random(seed)
    first=bmesh.new()
    first.from_mesh(mesh)
    cells=[first]
    try:
        if not first.faces or not all(e.is_manifold for e in first.edges):
            raise ValueError("Shatter needs a closed solid mesh")
        bmesh.ops.recalc_face_normals(first,faces=list(first.faces))
        if not all(e.is_convex or abs(e.calc_face_angle())<1e-5 for e in first.edges):
            raise ValueError("Shatter needs a convex solid")
        while len(cells)<count:
            cell=max(cells,key=lambda b:b.calc_volume())
            other=cell.copy()
            cells.append(other)
            center=sum((v.co for v in cell.verts),Vector())/len(cell.verts)
            normal=Vector([rng.gauss(0,1) for _ in range(3)]).normalized()
            for side,norm in ((cell,normal),(other,-normal)):
                bmesh.ops.bisect_plane(side,geom=[*side.verts,*side.edges,*side.faces],
                    plane_co=center,plane_no=norm,dist=1e-6,clear_outer=True)
                edges=[e for e in side.edges if e.is_boundary]
                caps=bmesh.ops.holes_fill(side,edges=edges,sides=0)["faces"]
                if len(caps)!=1 or not all(e.is_manifold for e in side.edges):
                    raise ValueError("Could not seal cut. Try another seed or a simpler convex solid")
                caps[0].smooth=False
                bmesh.ops.recalc_face_normals(side,faces=list(side.faces))
        for cell in cells:
            part=mesh.copy()
            owned.append(part)
            cell.to_mesh(part)
            part.update()
            yield part
    finally:
        for cell in cells:
            cell.free()

def physics_build(scene,sources,s):
    from mathutils import Matrix
    from array import array
    ctx=bpy.context
    win=ctx.window
    if not win or win.scene!=scene or ctx.mode!='OBJECT':
        raise ValueError("Use the active scene in Object Mode")
    mode=s.effect
    soft=mode=="SOFT_BODY"
    obstacle=s.obstacle
    sources=[o for o in sources if o!=obstacle]
    if not sources or any(o.type!='MESH' or not o.data.polygons for o in sources):
        raise ValueError("Select solid meshes to drop")
    if obstacle and (obstacle.type!='MESH' or obstacle.name not in scene.objects):
        raise ValueError("Pick a collider mesh in this scene")
    frames=s.duration+1
    vertices=sum(len(o.data.vertices) for o in sources)
    if soft and (vertices>4000 or vertices*frames>500000):
        raise ValueError("Use simpler soft meshes or fewer frames (4000 vertices, 500000 samples)")
    if mode=="SHATTER" and (vertices>50000 or len(sources)*s.pieces>128):
        raise ValueError("Use fewer than 50001 vertices and at most 128 pieces total")
    if len(sources)*frames*(s.pieces if mode=="SHATTER" else 1)>60000:
        raise ValueError("Reduce frames or object count")
    ctx.view_layer.update()
    dg=ctx.evaluated_depsgraph_get()
    meshes=[]
    objects=[]
    out=bpy.data.collections.new("MF "+mode.title())
    scene.collection.children.link(out)
    scratch=None
    def spawn(name,data):
        o=bpy.data.objects.new(name,data)
        objects.append(o)
        scratch.collection.objects.link(o)
        return o
    def rigid(o,passive=False):
        with ctx.temp_override(object=o,active_object=o,selected_objects=[o],selected_editable_objects=[o]):
            bpy.ops.rigidbody.object_add(type='PASSIVE' if passive else 'ACTIVE')
        rb=o.rigid_body
        rb.collision_shape='MESH' if passive else 'CONVEX_HULL'
        rb.use_margin=True
        rb.collision_margin=.001
        rb.restitution=s.restitution
        rb.friction=s.friction
        if not passive:
            rb.mass=s.mass
    try:
        inputs=[]
        for src in sources+([obstacle] if obstacle else []):
            ev=src.evaluated_get(dg)
            mesh=bpy.data.meshes.new_from_object(ev,depsgraph=dg)
            meshes.append(mesh)
            mesh.transform(ev.matrix_world)
            if ev.matrix_world.to_3x3().determinant()<0:
                mesh.flip_normals()
            if not mesh.vertices or not mesh.polygons:
                raise ValueError("Empty evaluated geometry")
            inputs.append((src.name,mesh))
        moving=inputs[:len(sources)]
        size=sum(len(m.vertices) for _,m in moving)
        if soft and (size>4000 or size*frames>500000) or mode=="SHATTER" and size>50000:
            raise ValueError("Simplify evaluated geometry before baking")
        scratch=bpy.data.scenes.new("MF Physics")
        scratch.render.fps=scene.render.fps
        scratch.render.fps_base=scene.render.fps_base
        scratch.frame_end=frames
        win.scene=scratch
        floor=bpy.data.meshes.new("MF Ground")
        meshes.append(floor)
        floor.from_pydata([(-1000,-1000,s.floor_z),(1000,-1000,s.floor_z),
                          (1000,1000,s.floor_z),(-1000,1000,s.floor_z)],[],[(0,1,2,3)])
        for name,mesh in [("Ground",floor)]+inputs[len(sources):]:
            static=spawn(name,mesh)
            if soft:
                static.modifiers.new("Contact","COLLISION")
                static.collision.thickness_outer=.03
                static.collision.damping=.5
            else:
                rigid(static,True)
        pairs=[]
        for j,(name,mesh) in enumerate(moving):
            parts=split_mesh(mesh,s.pieces,s.seed+j,meshes) if mode=='SHATTER' else [mesh]
            for part in parts:
                center=sum((v.co for v in part.vertices),Vector())/len(part.vertices)
                part.transform(Matrix.Translation(-center))
                proxy=part
                if mode=="SHATTER":
                    proxy=part.copy()
                    meshes.append(proxy)
                    proxy.transform(Matrix.Scale(.992,4))
                body=spawn("Sim",proxy)
                body.location=center
                body.location.z+=s.lift
                if soft:
                    part=part.copy()
                    meshes.append(part)
                dst=bpy.data.objects.new("MF "+name,part)
                out.objects.link(dst)
                dst.location=body.location
                dst.rotation_mode='QUATERNION'
                if soft:
                    mod=body.modifiers.new("MF Soft","SOFT_BODY")
                    mod.point_cache.frame_end=frames
                    cfg=mod.settings
                    cfg.use_goal=False
                    cfg.use_edges=True
                    cfg.use_stiff_quads=True
                    cfg.pull=cfg.push=s.stiffness
                    cfg.bend=s.bend
                    cfg.damping=s.damping
                    cfg.step_min=10
                    cfg.use_edge_collision=True
                    dst.shape_key_add(name="Basis",from_mix=False)
                    part.shape_keys.use_relative=False
                else:
                    rigid(body)
                pairs.append((body,dst))
        if not soft:
            world=scratch.rigidbody_world
            world.point_cache.frame_end=frames
            world.substeps_per_frame=12
            world.solver_iterations=20
        for f in range(1,frames+1):
            scratch.frame_set(f)
            dg=ctx.evaluated_depsgraph_get()
            for body,dst in pairs:
                ev=body.evaluated_get(dg)
                frame=s.start+f-1
                if soft:
                    keys=dst.data.shape_keys
                    if f>1:
                        key=dst.shape_key_add(name=f"Frame {frame}",from_mix=False)
                        key.interpolation='KEY_LINEAR'
                        coords=array('f',[0.])* (3*len(ev.data.vertices))
                        ev.data.vertices.foreach_get("co",coords)
                        key.data.foreach_set("co",coords)
                        keys.eval_time=key.frame
                    keys.keyframe_insert("eval_time",frame=frame)
                else:
                    rot=ev.matrix_world.to_quaternion()
                    rot.make_compatible(dst.rotation_quaternion)
                    dst.rotation_quaternion=rot
                    dst.location=ev.matrix_world.translation
                    dst.keyframe_insert("rotation_quaternion",frame=frame)
                    dst.keyframe_insert("location",frame=frame)
    except Exception:
        for o in list(out.objects):
            bpy.data.objects.remove(o,do_unlink=True)
        bpy.data.collections.remove(out)
        raise
    finally:
        if scratch:
            rb_collection=scratch.rigidbody_world.collection if scratch.rigidbody_world else None
            win.scene=scene
            for o in objects:
                bpy.data.objects.remove(o,do_unlink=True)
            bpy.data.scenes.remove(scratch)
            if rb_collection and not rb_collection.users:
                bpy.data.collections.remove(rb_collection)
        for mesh in meshes:
            if not mesh.users:
                bpy.data.meshes.remove(mesh)
    scene.frame_set(scene.frame_current,subframe=scene.frame_subframe)
    return out

FINISH = ("FLARE", "SWEEP", "DISTORT", "GRADE", "TYPEWRITER")
POST = {"BLOOM", "FLARE", "GRADE"}
LABELS = {"FLARE": "Optical Flare", "SWEEP": "Light Sweep",
          "DISTORT": "Animated Distortion", "GRADE": "Cinematic Grade",
          "TYPEWRITER": "Typewriter"}
LOOKS = {
    "TEAL": ((.965, 1.01, 1.025), (1.08, 1.015, .92)),
    "SUNSET": ((1.015, .98, .965), (1.12, 1.015, .87)),
    "MOON": ((.965, .98, 1.02), (.91, 1.01, 1.13)),
}


def finish_frame(scene, s):
    """Append a stage only to a private Motion Fields compositor."""
    tree = scene.compositing_node_group
    fresh = tree is None
    if fresh:
        tree = bpy.data.node_groups.new("MF Finish", "CompositorNodeTree")
        tree.interface.new_socket(name="Image", in_out='OUTPUT', socket_type='NodeSocketColor')
        src = tree.nodes.new("CompositorNodeRLayers")
        src.scene = scene
        out = tree.nodes.new("NodeGroupOutput")
        out.location.x = 350
        tree.links.new(src.outputs[0], out.inputs[0])
        tree["bmf_stack"] = 1
    elif tree.get("bmf_stack") != 1 or tree.users > 1:
        raise ValueError("Existing or shared compositor preserved. Use an empty compositor.")
    if any(n.get("bmf_stage") == s.effect for n in tree.nodes):
        raise ValueError("Stage already present. Edit its nodes or undo the last build.")
    out = next((n for n in tree.nodes if n.type == 'GROUP_OUTPUT' and n.is_active_output), None)
    if not out or not out.inputs.get("Image") or not out.inputs["Image"].is_linked:
        raise ValueError("Restore the connected Image output first")
    image = out.inputs["Image"].links[0].from_socket
    added = []

    def stage(kind, title, **values):
        nonlocal image
        node = tree.nodes.new("CompositorNode" + kind)
        added.append(node)
        node["bmf_stage"] = s.effect
        node.label = "MF " + title
        node.location = (out.location.x + (len(added)-1)*340, out.location.y)
        for key, value in values.items():
            node.inputs[key].default_value = value
        tree.links.new(image, node.inputs["Image"])
        image = node.outputs[0]
        return node

    try:
        if s.effect == "GRADE":
            lift, gain = LOOKS[s.look]
            balance = stage("ColorBalance", "Split tones", Factor=s.mix)
            for socket in balance.inputs:
                if socket.identifier in {"Color Lift", "Color Gain"}:
                    rgb = lift if socket.identifier == "Color Lift" else gain
                    socket.default_value = (*rgb, 1)
            stage("HueSat", "Saturation", Saturation=s.saturation, Factor=s.mix)
        else:
            opts = dict(Threshold=s.threshold, Strength=s.strength)
            if s.effect == "BLOOM":
                stage("Glare", "Bloom", Type="Bloom", Size=s.glow_size, **opts)
            else:
                stage("Glare", "Lens ghosts", Type="Ghosts", **opts)
                stage("Glare", "Anamorphic streaks", Type="Streaks", Streaks=2,
                      Tint=(*s.tint, 1), Fade=.93, **{"Streaks Angle": s.angle}, **opts)
        tree.links.new(image, out.inputs["Image"])
    except Exception:
        for node in added:
            tree.nodes.remove(node)
        if fresh:
            bpy.data.node_groups.remove(tree)
        raise
    out.location.x += 340*len(added)
    if fresh:
        scene.compositing_node_group = tree
    scene.render.use_compositing = True
    return tree


def sweep_material(original, s, start):
    mat = original.copy() if original else bpy.data.materials.new("Surface")
    mat.name = "MF Sweep " + mat.name
    tree = mat.node_tree
    out = tree.get_output_node('ALL')
    if not out:
        out = tree.nodes.new("ShaderNodeOutputMaterial")
    surface = out.inputs["Surface"]

    def node(kind, x, y=0):
        n = tree.nodes.new("ShaderNode" + kind)
        n.location = (out.location.x+x, out.location.y+y-500)
        return n

    uv = node("TexCoord", -1500)
    dot = node("VectorMath", -1280)
    dot.operation = 'DOT_PRODUCT'
    dot.inputs[1].default_value = (cos(s.angle), sin(s.angle), 0)
    tree.links.new(uv.outputs["Generated"], dot.inputs[0])
    diff = node("Math", -1080)
    diff.operation = 'SUBTRACT'
    tree.links.new(dot.outputs["Value"], diff.inputs[0])
    center = diff.inputs[1]
    bounds = (0, cos(s.angle), sin(s.angle), cos(s.angle)+sin(s.angle))
    for f, x in [(start, min(bounds)-s.width), (start+s.duration, max(bounds)+s.width)]:
        center.default_value = x
        center.keyframe_insert("default_value", frame=f)
    absolute = node("Math", -880)
    absolute.operation = 'ABSOLUTE'
    tree.links.new(diff.outputs[0], absolute.inputs[0])
    band = node("MapRange", -680)
    band.interpolation_type = 'SMOOTHSTEP'
    band.inputs["From Max"].default_value = s.width
    band.inputs["To Min"].default_value = s.energy
    band.inputs["To Max"].default_value = 0
    tree.links.new(absolute.outputs[0], band.inputs[0])
    light = node("Emission", -460)
    light.inputs["Color"].default_value = (*s.tint, 1)
    tree.links.new(band.outputs[0], light.inputs["Strength"])
    add = node("AddShader", -240)
    if surface.is_linked:
        tree.links.new(surface.links[0].from_socket, add.inputs[0])
    tree.links.new(light.outputs[0], add.inputs[1])
    tree.links.new(add.outputs[0], surface)
    return mat


TRANSITIONS = ("LINEAR_WIPE", "RADIAL_WIPE", "IRIS_WIPE", "VENETIAN_BLINDS", "BLOCK_DISSOLVE")
LABELS.update({key: key.replace("_", " ").title() for key in TRANSITIONS})


def transition_material(original, s, start):
    """Gate a copied surface with an animated threshold in local bounding-box space."""
    mat = original.copy() if original else bpy.data.materials.new("Surface")
    mat.name = "MF " + LABELS[s.effect] + " " + mat.name
    tree = mat.node_tree
    out = tree.get_output_node('ALL') or tree.nodes.new("ShaderNodeOutputMaterial")
    surface = out.inputs["Surface"]
    base = surface.links[0].from_socket if surface.is_linked else None

    def node(kind, column, row=0):
        n = tree.nodes.new("ShaderNode" + kind)
        n.location = (out.location.x + 200*column, out.location.y - 490 - 260*row)
        return n

    def math_node(op, a, b, col, row=0):
        n = node("Math", col, row)
        n.operation = op
        for socket, value in zip(n.inputs, (a, b)):
            if isinstance(value, (int, float)):
                socket.default_value = value
            else:
                tree.links.new(value, socket)
        return n.outputs[0]

    split = node("SeparateXYZ", -10)
    tree.links.new(node("TexCoord", -11).outputs["Generated"], split.inputs[0])
    x, y = (split.outputs[axis] for axis in s.plane)
    if s.effect == "BLOCK_DISSOLVE":
        xyz = node("CombineXYZ", -7)
        for i, coord in enumerate((x, y)):
            scaled = math_node("MULTIPLY", coord, s.count, -9, i)
            tree.links.new(math_node("FLOOR", scaled, 0, -8, i), xyz.inputs[i])
        xyz.inputs[2].default_value = s.seed
        noise = node("TexWhiteNoise", -6)
        tree.links.new(xyz.outputs[0], noise.inputs["Vector"])
        field = noise.outputs["Value"]
    else:
        u = math_node("SUBTRACT", x, .5, -9)
        v = math_node("SUBTRACT", y, .5, -9, 1)
        if s.effect == "IRIS_WIPE":
            a = math_node("MULTIPLY", u, u, -8)
            b = math_node("MULTIPLY", v, v, -8, 1)
            field = math_node("SQRT", math_node("ADD", a, b, -7), 0, -6)
            field = math_node("MULTIPLY", field, sqrt(2), -5)
        elif s.effect == "RADIAL_WIPE":
            theta = math_node("ARCTAN2", u, v, -8)
            phase = math_node("SUBTRACT", theta, s.angle, -7)
            field = math_node("FRACT", math_node("DIVIDE", phase, tau, -6), 0, -5)
        else:
            a, b = cos(s.angle), sin(s.angle)
            dx = math_node("MULTIPLY", u, a, -8)
            dy = math_node("MULTIPLY", v, b, -8, 1)
            dot = math_node("ADD", dx, dy, -7)
            unit = math_node("DIVIDE", dot, abs(a)+abs(b), -6)
            field = math_node("ADD", unit, .5, -5)
            if s.effect == "VENETIAN_BLINDS":
                field = math_node("FRACT", math_node("MULTIPLY", field, s.count, -4), 0, -3)

    progress = node("Value", -3, 1)
    progress.label = "Reveal"
    for t in (0, 1):
        progress.outputs[0].default_value = 1.001 if bool(t) != s.reverse else -.001
        progress.outputs[0].keyframe_insert("default_value", frame=start+t*s.duration)
    mask = math_node("LESS_THAN", field, progress.outputs[0], -2)
    mix = node("MixShader", -1)
    tree.links.new(mask, mix.inputs[0])
    tree.links.new(node("BsdfTransparent", -2, 1).outputs[0], mix.inputs[1])
    tree.links.new(base or node("BsdfPrincipled", -2, 2).outputs[0], mix.inputs[2])
    tree.links.new(mix.outputs[0], surface)
    return mat


def finish_objects(scene, sources, s):
    accepted = {"TYPEWRITER": {'FONT'}, "SWEEP": {'FONT','CURVE','MESH'},
                "DISTORT": {'MESH'}}.get(s.effect, {'MESH','CURVE','FONT'})
    if not sources or any(o.type not in accepted for o in sources):
        raise ValueError("Select " + " or ".join(sorted(accepted)) + " objects")
    if any(o.animation_data or o.data.animation_data for o in sources):
        raise ValueError("Use static sources without animation data")
    if s.effect in TRANSITIONS and any(
        slot.material and any(n.type == 'OUTPUT_MATERIAL' and n.is_active_output and
                              (n.target != 'ALL' or n.inputs["Volume"].is_linked)
                              for n in slot.material.node_tree.nodes)
        for o in sources for slot in o.material_slots
    ):
        raise ValueError("Use surface materials with a shared All output and no volume")
    if (s.effect == "SWEEP" or s.effect in TRANSITIONS) and any(
        slot.material and slot.material.node_tree and slot.material.node_tree.animation_data
        for o in sources for slot in o.material_slots
    ):
        raise ValueError("Use static materials without animated nodes")
    if s.effect == "TYPEWRITER":
        if any(not o.data.body.strip() for o in sources) or sum(len(o.data.body) for o in sources)>256:
            raise ValueError("Use nonempty titles up to 256 characters total")
    group = bpy.data.collections.new("MF " + LABELS[s.effect])
    scene.collection.children.link(group)

    def duplicate(src):
        ob = src.copy()
        ob.data = src.data.copy()
        group.objects.link(ob)
        ob.select_set(False)
        return ob

    for i, src in enumerate(sources):
        start = s.start+i*s.stagger
        if s.effect == "TYPEWRITER":
            text = src.data.body
            # One visible prefix per frame at most, with the last held indefinitely.
            steps = min(len(text), s.duration)
            for j in range(1, steps+1):
                ob = duplicate(src)
                ob.data.body = text[:ceil(j*len(text)/steps)]
                on = start+round(j*s.duration/steps)
                times = [(on-1, True), (on, False)]
                if j < steps:
                    times.append((start+round((j+1)*s.duration/steps), True))
                for frame, hidden in times:
                    for prop in ("hide_render", "hide_viewport"):
                        setattr(ob, prop, hidden)
                        ob.keyframe_insert(prop, frame=frame)
        elif s.effect == "SWEEP" or s.effect in TRANSITIONS:
            apply = sweep_material if s.effect == "SWEEP" else transition_material
            ob = duplicate(src)
            if not ob.material_slots:
                ob.data.materials.append(apply(None, s, start))
            else:
                for slot in ob.material_slots:
                    slot.material = apply(slot.material, s, start)
        else:
            ob = duplicate(src)
            tex = bpy.data.textures.new("MF Turbulence", type='CLOUDS')
            tex.noise_scale = s.noise_size
            tex.noise_depth = 2
            ctrl = bpy.data.objects.new("MF Noise position", None)
            ctrl.empty_display_size = .2
            group.objects.link(ctrl)
            mod = ob.modifiers.new("MF Distortion", 'DISPLACE')
            mod.texture = tex
            mod.texture_coords = 'OBJECT'
            mod.texture_coords_object = ctrl
            for t, amount in [(0, 0), (.5, s.strength), (1, 0)]:
                mod.strength = amount
                mod.keyframe_insert("strength", frame=start+t*s.duration)
            for t in (0, 1):
                ctrl.location.x = t*s.travel
                ctrl.keyframe_insert("location", frame=start+t*s.duration)
    scene.frame_set(scene.frame_current, subframe=scene.frame_subframe)
    return group


FX=("SPARKS","SHOCKWAVE","NEON","WIGGLE","BLOOM")
def fx_build(scene,sources,s):
    import bmesh
    m=s.effect
    if m in POST:
        return finish_frame(scene, s)
    if m in FINISH:
        return finish_objects(scene, sources, s)
    if m=="NEON" and (not sources or any(o.type!='CURVE' for o in sources)):
        raise ValueError("Select curve paths for Neon")
    if m=="WIGGLE" and (not sources or any(o.parent or o.constraints or o.type not in {'MESH','FONT','CURVE'} for o in sources)):
        raise ValueError("Select standalone mesh, curve or text objects")
    n=s.count if m in {"SPARKS","SHOCKWAVE"} else len(sources)
    if m=="WIGGLE" and n*(s.duration+1)>60000:
        raise ValueError("Reduce objects or duration")
    rng=Random(s.seed)
    group=bpy.data.collections.new("MF "+m.title())
    scene.collection.children.link(group)
    def key(obj,prop,value,f):
        setattr(obj,prop,value)
        obj.keyframe_insert(prop,frame=f)
    if m!="WIGGLE":
        mat=bpy.data.materials.new("MF Light")
        tree=mat.node_tree
        light=tree.nodes.new("ShaderNodeEmission")
        light.inputs[0].default_value=(*s.tint,1)
        light.inputs[1].default_value=s.energy
        tree.links.new(light.outputs[0],tree.nodes.get("Material Output").inputs[0])
        mat.diffuse_color=(*s.tint,1)
    if m=='SPARKS':
        mesh=bpy.data.meshes.new("MF Spark")
        bm=bmesh.new()
        bmesh.ops.create_icosphere(bm,subdivisions=1,radius=1)
        bm.to_mesh(mesh)
        bm.free()
        mesh.materials.append(mat)
    for i in range(n):
        start=s.start+i*s.stagger
        end=start+s.duration
        if m in {"WIGGLE","NEON"}:
            src=sources[i]
            ob=src.copy()
            ob.animation_data_clear()
            group.objects.link(ob)
            ob.select_set(False)
            if m=="WIGGLE":
                phases=[rng.random()*tau for _ in range(3)]
                for j in range(s.duration+1):
                    t=j/s.duration
                    v=t*tau*s.frequency
                    delta=Vector([sin(v+p)+.45*sin(1.73*v+2*p) for p in phases])
                    key(ob,"location",src.location+delta*s.strength*sin(t*tau/2),start+j)
                continue
            data=ob.data=src.data.copy()
            data.animation_data_clear()
            data.materials.clear()
            data.bevel_mode='ROUND'
            data.bevel_factor_start=0
            key(ob,"hide_render",True,start-1)
            key(ob,"hide_render",False,start)
            key(data,'bevel_factor_end',0,start)
            key(data,'bevel_factor_end',1,end)
        elif m=="SPARKS":
            ob=bpy.data.objects.new("MF Spark",mesh)
            group.objects.link(ob)
            a=rng.random()*tau
            z=rng.uniform(-.35,1)
            h=sqrt(1-z*z)
            delta=Vector((h*cos(a),h*sin(a),z))*s.radius*rng.uniform(.45,1)
            for j in range(9):
                t=j/8
                pos=scene.cursor.location+delta*t*(2-t)+Vector((0,0,s.gravity*t*(1-t)))
                key(ob,'location',pos,start+t*s.duration)
            for t,scale in [(0,0),(.12,rng.uniform(.6,1.5)),(.66,.5),(1,0)]:
                key(ob,'scale',(s.width*scale,)*3,start+t*s.duration)
            continue
        else:
            data=bpy.data.curves.new("MF Ring","CURVE")
            data.dimensions='3D'
            spline=data.splines.new("POLY")
            spline.points.add(95)
            for j,pt in enumerate(spline.points):
                a=tau*j/96
                pt.co=(cos(a),sin(a),0,1)
            spline.use_cyclic_u=True
            ob=bpy.data.objects.new("MF Wave",data)
            group.objects.link(ob)
            ob.location=scene.cursor.location
            key(ob,"scale",(0,)*3,start)
            key(ob,"scale",(s.radius,)*3,end)
            for t,v in [(0,1),(.45,.45),(1,0)]:
                key(data,'bevel_depth',s.width*v/s.radius,start+t*s.duration)
        data.materials.append(mat)
        if m=="NEON":
            data.bevel_depth=s.width
            for spline in data.splines:
                spline.material_index=0
    scene.frame_set(scene.frame_current,subframe=scene.frame_subframe)
    return group


VOLUMES = ("FIRE", "SMOKE")


def plume(scene, s):
    """Build a cache-free volume in local coordinates, anchored at the cursor."""
    import bmesh
    fire = s.effect == "FIRE"
    name = "MF " + s.effect.title()
    mat = bpy.data.materials.new(name)
    tree = mat.node_tree
    tree.nodes.clear()
    nodes, links = tree.nodes, tree.links

    def node(kind, x, y, label):
        n = nodes.new("ShaderNode" + kind)
        n.location = (x * 215, y * 190)
        n.label = label
        return n

    def put(socket, value):
        if isinstance(value, bpy.types.NodeSocket):
            links.new(value, socket)
        else:
            socket.default_value = value

    def op(kind, a, b, x, y, label):
        n = node("Math", x, y, label)
        n.operation = kind
        put(n.inputs[0], a)
        put(n.inputs[1], b)
        return n.outputs[0]

    def window(value, lo, hi, x, y, label):
        n = node("MapRange", x, y, label)
        n.interpolation_type = 'SMOOTHSTEP'
        put(n.inputs[0], value)
        n.inputs[1].default_value = lo
        n.inputs[2].default_value = hi
        return n.outputs[0]

    coords = node("TexCoord", 0, 0, "Local coordinates").outputs["Generated"]
    split = node("SeparateXYZ", 1, -2, "Height")
    put(split.inputs[0], coords)
    z = split.outputs[2]
    radial = node("VectorMath", 2, -2, "Horizontal distance")
    radial.operation = 'DISTANCE'
    put(radial.inputs[0], coords)
    axis = node("CombineXYZ", 1, -3.5, "Centre line")
    axis.inputs[0].default_value = axis.inputs[1].default_value = .5
    put(axis.inputs[2], z)
    put(radial.inputs[1], axis.outputs[0])
    distance = radial.outputs["Value"]

    motion = node("VectorMath", 1, 2, "Rising flow")
    motion.operation = 'ADD'
    put(motion.inputs[0], coords)
    shift = motion.inputs[1]
    for t in (0, 1):
        shift.default_value = (-s.drift*t, s.seed*.137, -s.rise*t)
        shift.keyframe_insert("default_value", frame=s.start+t*s.duration)
    for layer in tree.animation_data.action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for curve in bag.fcurves:
                    for point in curve.keyframe_points:
                        point.interpolation = 'LINEAR'
    noise = node("TexNoise", 2, 3, "Rolling turbulence")
    put(noise.inputs["Vector"], motion.outputs[0])
    noise.inputs["Scale"].default_value = s.detail_scale
    noise.inputs["Detail"].default_value = 3.5
    noise.inputs["Distortion"].default_value = .38
    variation = op('SUBTRACT', noise.outputs["Fac"], .5, 3, 3, "Centre noise")
    eddies = op('MULTIPLY', variation, s.turbulence, 4, 3, "Eddy size")
    taper = op('MULTIPLY', z, -.35 if fire else .25, 3, 0, "Taper or expand")
    width = op('ADD', taper, .275 if fire else .085, 4, 0, "Column width")
    if not fire:
        dissipate = window(z, .46, 1, 3, -5, "High wisps")
        loss = op('MULTIPLY', dissipate, .40, 4, -7, "Dissipation")
        width = op('SUBTRACT', width, loss, 5, -8, "Soft crown")
    edge = op('SUBTRACT', width, distance, 5, 0, "Profile")
    body = op('ADD', edge, eddies, 6, 1, "Billows")
    core = window(body, -.06, .26 if fire else .33, 7, 1, "Soft edge")
    base = window(z, 0, .08, 4, -2, "Base fade")
    tip = window(z, 1, .56 if fire else .51, 5, -4, "Top fade")
    rim = window(distance, .49, .33, 5, -6, "Side fade")
    envelope = op('MULTIPLY', base, tip, 6, -2, "Ends")
    mask = op('MULTIPLY', envelope, rim, 7, -2, "Bounds")
    density = op('MULTIPLY', core, mask, 8, 1, "Volume mask")
    shader = node("VolumePrincipled", 11, 1, "Flame" if fire else "Smoke")
    shader.inputs["Density Attribute"].default_value = ""
    shader.inputs["Color"].default_value = (*s.tint, 1)
    put(shader.inputs["Density"], op('MULTIPLY', density, s.density, 9, 1, "Density"))
    if fire:
        palette = node("ValToRGB", 9, -2, "Heat colours")
        ramp = palette.color_ramp
        ramp.elements[0].color = (.68, .004, .001, 1)
        ramp.elements[1].color = (1, .87, .36, 1)
        ramp.elements.new(.38).color = (*s.tint, 1)
        put(palette.inputs[0], density)
        put(shader.inputs["Emission Color"], palette.outputs[0])
        put(shader.inputs["Emission Strength"],
            op('MULTIPLY', density, s.energy, 9, -5, "Brightness"))
    out = node("OutputMaterial", 13, 1, "Volume output")
    put(out.inputs["Volume"], shader.outputs[0])

    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts:
        v.co.x *= s.plume_width
        v.co.y *= s.plume_width
        v.co.z = (v.co.z+.5)*s.height
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    mesh.materials.append(mat)
    group = bpy.data.collections.new(name)
    scene.collection.children.link(group)
    ob = bpy.data.objects.new(name, mesh)
    group.objects.link(ob)
    ob.location = scene.cursor.location
    ob.display_type = 'WIRE'
    scene.frame_set(scene.frame_current, subframe=scene.frame_subframe)
    return group



ELEMENTS = ("LIGHTNING", "EXPLOSION", "RAIN", "SNOW", "PORTAL")
NATURAL = ("SPLASH", "WATERFALL", "TORNADO", "FIREWORKS", "HEALING")
LABELS.update(SPLASH="Water Splash", HEALING="Magical Healing")
LABELS["PORTAL"] = "Magical Portal"


def elements(scene, s):
    """Local 3D paths and shared meshes with native animation curves."""
    import bmesh
    rng = Random(s.seed)
    m = s.effect
    label = "MF " + LABELS.get(m, m.title())
    group = bpy.data.collections.new(label)
    scene.collection.children.link(group)
    origin = scene.cursor.location.copy()
    span = s.duration
    hue = tuple(s.tint)
    meshes = {}

    def key(ob, prop, t, value):
        setattr(ob, prop, value)
        ob.keyframe_insert(prop, frame=s.start + span*t)

    def size(ob, t, value):
        key(ob, "scale", t, (value,)*3)

    def linear(ob, resets=()):
        for layer in ob.animation_data.action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for curve in bag.fcurves:
                        for pt in curve.keyframe_points:
                            pt.interpolation = 'LINEAR'
                            # Hold the lower edge until the invisible reset.
                            if curve.data_path == "location" and any(
                                    abs(pt.co.x-frame) < .001 for frame in resets):
                                pt.interpolation = 'CONSTANT'

    def paint(name, color, power):
        mat = bpy.data.materials.new(name)
        mat.diffuse_color = (*color, 1)
        shader = mat.node_tree.nodes.get("Principled BSDF")
        shader.inputs["Base Color"].default_value = (*color, 1)
        shader.inputs["Emission Color"].default_value = (*color, 1)
        shader.inputs["Emission Strength"].default_value = power
        return mat

    def link(name, data):
        ob = bpy.data.objects.new(name, data)
        group.objects.link(ob)
        ob.location = origin
        return ob

    def dot(name, mat, detail=1):
        cache_key = (mat, detail)
        if cache_key not in meshes:
            data = bpy.data.meshes.new(name)
            bm = bmesh.new()
            bmesh.ops.create_icosphere(bm, subdivisions=detail, radius=1)
            if name == "Fireball":
                for vertex in bm.verts:
                    x, y, z = vertex.co
                    vertex.co *= 1 + .14*sin(6*x+3*y)*cos(8*z-4*y) + .05*cos(14*y-12*x)
                bm.normal_update()
            bm.to_mesh(data)
            bm.free()
            for face in data.polygons:
                face.use_smooth = True
            data.materials.append(mat)
            meshes[cache_key] = data
        return link(name, meshes[cache_key])

    def strand(name, points, mat, thickness, taper=False):
        data = bpy.data.curves.new(name, 'CURVE')
        data.dimensions = '3D'
        data.bevel_depth = thickness
        data.bevel_resolution = 2
        data.materials.append(mat)
        spline = data.splines.new('POLY')
        spline.points.add(len(points)-1)
        for i, (pt, pos) in enumerate(zip(spline.points, points)):
            pt.co = (*pos, 1)
            if taper:
                pt.radius = max(.02, 1-i/(len(points)-1))
        return link(name, data)

    main = paint(label, hue, s.energy)
    if m in NATURAL:
        foam = paint("Highlight", tuple(.7+.3*v for v in hue), s.energy*1.2)

        def segment(ob, start, length, tail=.24):
            # Reveal the head first, then let the tail catch up along the same path.
            data = ob.data
            for prop, a, b in (("bevel_factor_end",0,1-tail),("bevel_factor_start",tail,1)):
                key(data,prop,start+a*length,0)
                key(data,prop,start+b*length,1)
            linear(data)

        def ring(radius, z, start, length, thickness):
            line = strand("Ripple", [(radius*cos(tau*i/96),radius*sin(tau*i/96),0)
                                     for i in range(97)], main, thickness)
            line.location.z += z
            for t, scale, depth in [(0,.12,0),(.18,.45,1),(.7,.92,.55),(1,1,0)]:
                size(line,start+t*length,scale)
                key(line.data,"bevel_depth",start+t*length,thickness*depth)

        if m == "SPLASH":
            for i in range(3):
                ring(s.radius*(1.18-.09*i),0,.09*i,.78,s.width*.46)
            for i in range(s.count):
                a = tau*(i+rng.random())/s.count
                axis = Vector((cos(a),sin(a),0))
                height = s.height*rng.uniform(.36,1)
                reach = s.radius*rng.uniform(.56,1.09)
                start = rng.uniform(0,.09)
                length = rng.uniform(.62,.87)
                def arc(t):
                    return axis*(reach*(.13+.87*t))+Vector((0,0,height*4*t*(1-t)))
                if i%3 == 0:
                    jet = strand("Crown", [arc(k/24) for k in range(25)], main,
                                 s.width*1.32,True)
                    segment(jet,start,length,.32)
                bead = dot("Droplet",foam if i%4==0 else main,2)
                r = s.width*rng.uniform(.58,1.42)
                for k in range(13):
                    t = k/12
                    key(bead,"location",start+t*length,origin+arc(t))
                    size(bead,start+t*length,r*min(1,6*t,7*(1-t)))
        elif m == "WATERFALL":
            # A continuous curtain under the faster, short-lived highlights.
            curtain = paint("Deep water",tuple(c*.38 for c in hue),s.energy*.68)
            for n in range(42):
                x = s.radius*(n/20.5-1)
                path = [(x+.045*sin(n+8*i/32),.56-.88*i/32,
                         s.height*(1-(i/32)**2)) for i in range(33)]
                strand("Water sheet",path,curtain,max(s.radius/40,s.width))
            for j in range(s.count):
                x = rng.uniform(-s.radius,s.radius)
                y = rng.uniform(-.52,.52)
                points = []
                for i in range(33):
                    f = i/32
                    points.append((x+.065*sin(9*f+j), y-.9*f, s.height*(1-f*f)))
                fall = strand("Cascade",points,foam if j%7==0 else main,
                              s.width*rng.uniform(.45,1.3))
                phase = rng.uniform(-.32,.96)
                segment(fall,phase,.36,.35)
                mist = dot("Foam",foam,2)
                for k in range(9):
                    t = k/8
                    time = phase+.22+.14*t
                    key(mist,"location",time,origin+Vector((x+.26*sin(j)*t,
                        y-.9-.65*t, .45*4*t*(1-t))))
                    size(mist,time,1.55*s.width*sin(t*tau*.5))
        elif m == "TORNADO":
            for j in range(s.count):
                phase = rng.random()*tau
                low = rng.uniform(0,.87)
                reach = rng.uniform(.13,.32)
                path = []
                for i in range(45):
                    f = i/44
                    h = low+min(1-low,reach)*f
                    a = phase+f*tau*.71
                    r = s.radius*(.072+.88*h**1.9)
                    path.append((r*cos(a)+.14*s.radius*sin(5*h),r*sin(a),s.height*h))
                wisp = strand("Funnel",path,foam if j%8==0 else main,
                              s.width*rng.uniform(.52,1.55),True)
                velocity = s.turns*(1.35-low*.58)
                for t in (0,1):
                    key(wisp,"rotation_euler",t,(0,0,tau*t*velocity))
                linear(wisp)
        elif m == "FIREWORKS":
            rose = paint("Rose",(1,.05,.23),s.energy)
            sky = paint("Sky",(.035,.44,1),s.energy)
            launch = strand("Launch",[(0,0,0),(0,0,s.height)],foam,s.width*1.4)
            segment(launch,0,.25,.27)
            for j in range(s.count):
                z = rng.uniform(-1,1)
                a = rng.random()*tau
                ray = Vector((cos(a)*sqrt(1-z*z),sin(a)*sqrt(1-z*z),z))
                ray *= s.radius*rng.uniform(.55,1)
                pts = []
                for i in range(31):
                    f = i/30
                    pts.append(ray*(1-(1-f)**2)+Vector((0,0,s.height-s.gravity*f*f)))
                color = (main,main,rose,sky,foam)[j%5]
                tail = strand("Star trail",pts,color,s.width*rng.uniform(.4,1),True)
                # Use sample spacing so the trails slow towards their tips.
                tail.data.bevel_factor_mapping_start = 'RESOLUTION'
                tail.data.bevel_factor_mapping_end = 'RESOLUTION'
                segment(tail,.24,rng.uniform(.55,.76),.31)
        else:
            for i in range(3):
                ring(s.radius,.03*i,i*.13,.72,s.width)
                path = []
                for k in range(101):
                    h = k/100
                    a = tau*(i/3+s.turns*h)
                    r = s.radius*(.95-.55*h)
                    path.append((r*cos(a)+.14*s.radius*sin(5*h),r*sin(a),s.height*h))
                segment(strand("Healing spiral",path,main,s.width*.6),0,1,.38)
            for j in range(s.count):
                a = rng.uniform(0,tau)
                r = s.radius*rng.uniform(.32,.92)
                start = rng.random()*.43
                extent = rng.uniform(.35,.57)
                if j%3:
                    charm = dot("Healing light",foam,2)
                else:
                    charm = strand("Plus",[(-1,0,0),(1,0,0)],main,.29)
                    cross = charm.data.splines.new('POLY')
                    cross.points.add(1)
                    cross.points[0].co=(0,0,-1,1)
                    cross.points[1].co=(0,0,1,1)
                for i in range(9):
                    f = i/8
                    theta = a+f*s.turns*.65
                    key(charm,"location",start+extent*f,origin+Vector((
                        r*cos(theta),r*sin(theta),s.height*f)))
                    size(charm,start+extent*f,s.width*(1 if j%3 else 4.3)*sin(f*tau*.5))
        if m in {"WATERFALL","TORNADO"}:
            for ob in group.objects:
                for prop in ("hide_render","hide_viewport"):
                    for frame, hidden in [(-1,True),(0,False),(span,False),(span+1,True)]:
                        key(ob,prop,frame/span,hidden)
        scene.frame_set(scene.frame_current,subframe=scene.frame_subframe)
        return group


    if m == "LIGHTNING":
        def bolt(a, b, steps, amount):
            pts = [a, b]
            for _ in range(steps):
                new = [pts[0]]
                for u, v in zip(pts, pts[1:]):
                    offset = Vector((rng.uniform(-1,1), rng.uniform(-.35,.35), 0))
                    new.extend([(u+v)*.5 + offset*amount, v])
                pts, amount = new, amount*.57
            return pts

        spine = bolt(Vector((0,0,s.height)), Vector(), 6, s.height*s.jagged)
        for j in range(s.forks+1):
            if j:
                idx = rng.randint(6, 48)
                root = spine[idx]
                length = min(root.z, s.height*rng.uniform(.12,.38))
                end = root + Vector(((-1)**j*length*rng.uniform(.58,1.3),0,-length))
                path = bolt(root, end, 4, length*s.jagged)
                delay = idx/64*.28
            else:
                path, delay = spine, 0
            width = s.width*(.52 if j else 1)
            curve = strand("Branch" if j else "Bolt", path, main, width, bool(j)).data
            for t, v in [(delay,0), (delay+(.15 if j else .28),1)]:
                key(curve,"bevel_factor_end",t,v)
            for t, v in [(0,0),(.13,1),(.45,.58),(.61,1),(.84,.45),(1,0)]:
                key(curve,"bevel_depth",t,width*v)
    elif m in {"RAIN", "SNOW"}:
        rain = m == "RAIN"
        for i in range(s.count):
            ob = dot("Drop" if rain else "Flake", main)
            x, y = (rng.uniform(-s.radius,s.radius) for _ in range(2))
            phase = rng.random()
            speed = s.fall*rng.uniform(.82,1.18)
            radius = s.width*rng.uniform(.48,1.15)
            shape = Vector((radius,radius,s.streak if rain else radius))
            if rain:
                ob.rotation_euler.y = -atan2(s.drift,s.height)
            resets = []
            for k in range(int(phase+speed)+1):
                # Each cycle fades at the upper and lower bounds before wrapping.
                lo = max(0., phase-k)
                hi = min(1., phase+speed-k)
                if hi <= lo:
                    continue
                samples = 1 if rain else 10
                for step in range(samples+1):
                    f = lo+(hi-lo)*step/samples
                    t = (f+k-phase)/speed
                    if step==samples and hi==1:
                        t -= min(.04/span,(hi-lo)/speed*.05)
                        resets.append(s.start+t*span)
                    wobble = 0 if rain else s.sway*sin(tau*(f*1.4+phase))
                    key(ob,"location",t,origin+Vector((x+s.drift*(f-.5)+wobble,
                                                       y,s.height*(1-f))))
                for f in sorted({lo,hi,*[f for f in (.09,.91) if lo<f<hi]}):
                    t = (f+k-phase)/speed
                    if f==1:
                        t -= min(.04/span,(hi-lo)/speed*.05)
                    fade = min(1,f/.09,(1-f)/.09)
                    key(ob,"scale",t,shape*fade)
            linear(ob, resets)
            for prop in ("hide_render","hide_viewport"):
                for f,v in [(-1,True),(0,False),(span,False),(span+1,True)]:
                    key(ob,prop,f/span,v)
    elif m == "EXPLOSION":
        # Each shared material cools from luminous orange to dark ash.
        for layer in range(3):
            mat = main if layer==0 else paint("Hot cloud",hue,s.energy)
            bs = mat.node_tree.nodes.get("Principled BSDF")
            for t, col in [(.06,(1,.69,.18)),(.21,hue),
                           (.38,(.85,.044,.003)),(.57,(.055,.042,.067))]:
                for slot in ("Emission Color", "Base Color"):
                    key(bs.inputs[slot],"default_value",t+layer*.055,(*col,1))
            # Break up the luminous core with a local noise mask.
            tree = mat.node_tree
            noise = tree.nodes.new("ShaderNodeTexNoise")
            noise.location = (-760, -260)
            noise.inputs["Scale"].default_value = 3.8
            noise.inputs["Detail"].default_value = 4
            mask = tree.nodes.new("ShaderNodeMath")
            mask.operation = 'POWER'
            mask.location = (-520,-260)
            mask.inputs[1].default_value = 2.2
            tree.links.new(noise.outputs["Fac"],mask.inputs[0])
            heat = tree.nodes.new("ShaderNodeMath")
            heat.operation = 'MULTIPLY'
            heat.location = (-310,-260)
            tree.links.new(mask.outputs[0],heat.inputs[0])
            for t, power in [(.06,7),(.21,3),(.38,1),(.57,0)]:
                key(heat.inputs[1],"default_value",t+layer*.055,power*s.energy)
            tree.links.new(heat.outputs[0],bs.inputs["Emission Strength"])
            for j in range(8):
                ob = dot("Fireball",mat,4)
                ob.rotation_euler = (j*.82,layer*1.4,j*1.4)
                a = tau*(j+rng.random()*.65)/8
                direction = Vector((cos(a),rng.uniform(-.55,.55),sin(a)))*s.radius*(.48-.16*layer)
                r = s.radius*rng.uniform(.19,.31)
                for t, spread, rise, scale in [(0,0,0,0),(.14,.62,0,.84),
                        (.32,1,.04,1),(.59,1.23,.18,.77),(.83,1.28,.34,.42),(1,1.33,.5,0)]:
                    key(ob,"location",t,origin+direction*spread+Vector((0,0,rise*s.radius)))
                    size(ob,t,r*scale)
        ember = paint("Embers",(1,.42,.025),s.energy)
        for j in range(s.count):
            ob = dot("Ember",ember)
            a = rng.random()*tau
            d = Vector((cos(a),rng.uniform(-.55,.55),sin(a)))*s.radius*rng.uniform(.58,1.16)
            r = s.width*rng.uniform(.5,1.5)
            ob.rotation_euler = d.to_track_quat("Z","Y").to_euler()
            for t in (0,.12,.32,.56,.8,1):
                key(ob,"location",t,origin+d*(1-(1-t)**4)+Vector((0,0,-s.gravity*t*t)))
                v = r*min(1,t*10)*(1-t*t)
                key(ob,"scale",t,(v,v,v*(1+6*(1-t)**3)))
    else:
        accent = paint("Gate rim",tuple(.7+.3*x for x in hue),s.energy)
        for j in range(7):
            points = []
            for i in range(161):
                a = tau*i/160
                r = s.radius*(1+.023*j+.035*sin(a*(3+j)+j))
                points.append((r*cos(a),s.radius*.05*sin(4*a+j),r*sin(a)))
            ring = strand("Gate rim",points,main if j else accent,s.width/(1+j*.43))
            for t in (0,1):
                key(ring,"rotation_euler",t,(0,tau*t*s.turns*(-1)**j*(1+j*.12),0))
            linear(ring)
            for t,v in [(0,0),(.27,1.06),(.38,1),(.83,1),(1,0)]:
                size(ring,t,v)
        for i in range(s.count):
            ob = dot("Gate mote",accent if i%4==0 else main)
            phase = rng.random()
            a = rng.random()*tau
            # Fade out before each mote starts a new spiral.
            reset = 1-phase
            times = {j/24 for j in range(25)}
            times.update((max(0,reset-.04/span),reset))
            for t in sorted(times):
                f = (phase+t)%1
                theta = a+t*tau*s.turns
                open_factor = min(1,t/.28,(1-t)/.17)
                r = s.radius*(.14+f)*open_factor
                key(ob,"location",t,origin+Vector((r*cos(theta),-.55*r*sin(tau*f),r*sin(theta))))
                size(ob,t,0 if abs(t-reset)<=.041/span else s.width*1.25*sin(f*tau*.5)*open_factor)
    scene.frame_set(scene.frame_current,subframe=scene.frame_subframe)
    return group



class BMF_Settings(bpy.types.PropertyGroup):
    effect: EnumProperty(name="Effect", items=[(m,LABELS.get(m,m.title()),m.title()) for m in MODES+PHYSICS+FX+FINISH+VOLUMES+ELEMENTS+NATURAL+TRANSITIONS])
    plane: EnumProperty(name="Local plane", items=[(p,p,"") for p in ("XY","XZ","YZ")])
    reverse: bpy.props.BoolProperty(name="Reverse", default=False)
    forks: IntProperty(name="Branches",default=9,min=0,max=48)
    jagged: FloatProperty(name="Jaggedness",default=.22,min=.01,max=.5)
    fall: FloatProperty(name="Fall cycles",default=1.5,min=.1,max=8)
    streak: FloatProperty(name="Drop half length",default=.16,min=.001)
    sway: FloatProperty(name="Sway",default=.22,min=0,max=5)
    height: FloatProperty(name="Height", default=3.5, min=.05, max=100)
    plume_width: FloatProperty(name="Diameter", default=2.8, min=.05, max=100)
    rise: FloatProperty(name="Rise in heights", default=1.5, min=.01, max=50)
    drift: FloatProperty(name="Drift in widths", default=.15, min=-10, max=10)
    detail_scale: FloatProperty(name="Noise scale", default=4, min=.1, max=30)
    turbulence: FloatProperty(name="Turbulence", default=.95, min=0, max=3)
    density: FloatProperty(name="Density", default=2, min=0, max=50)
    look: EnumProperty(name="Look", items=[("TEAL","Teal and amber",""),("SUNSET","Sunset",""),("MOON","Moonlight","")])
    mix: FloatProperty(name="Mix",default=.75,min=0,max=1)
    saturation: FloatProperty(name="Saturation",default=1.08,min=0,max=2)
    angle: FloatProperty(name="Angle",subtype='ANGLE',default=0)
    noise_size: FloatProperty(name="Noise size",default=.45,min=.001)
    travel: FloatProperty(name="Travel",default=1.5)
    tint: bpy.props.FloatVectorProperty(name="Tint",subtype='COLOR',default=(1,.48,.06),min=0,max=1)
    energy: FloatProperty(name="Emission",default=4,min=0,max=100)
    glow_size: FloatProperty(name="Bloom size",default=.5,min=0,max=1)
    threshold: FloatProperty(name="Threshold",default=1.3,min=0)
    frequency: FloatProperty(name="Cycles",default=3,min=.1,max=50)
    count: IntProperty(name="Count",default=12,min=1,max=512)
    gravity: FloatProperty(name="Arc height factor",default=2,min=0,max=50)
    width: FloatProperty(name="Thickness",default=.045,min=.001)
    lift: FloatProperty(name="Drop height",default=3,min=0,max=100)
    floor_z: FloatProperty(name="Floor Z",default=0)
    obstacle: PointerProperty(name="Static collider",type=bpy.types.Object,poll=lambda self,o:o.type=='MESH')
    mass: FloatProperty(name="Mass per body",default=1,min=.01,max=1000)
    friction: FloatProperty(name="Friction",default=.5,min=0,max=1)
    restitution: FloatProperty(name="Restitution",default=.45,min=0,max=1)
    stiffness: FloatProperty(name="Spring stiffness",default=.42,min=.01,max=.999)
    bend: FloatProperty(name="Bending",default=.25,min=0,max=10)
    damping: FloatProperty(name="Damping",default=2,min=0,max=50)
    pieces: IntProperty(name="Pieces per source",default=12,min=2,max=64)
    start: IntProperty(name="First frame", default=1, min=0)
    duration: IntProperty(name="Frames per object", default=48, min=4,max=1200)
    stagger: IntProperty(name="Delay per object", default=0,min=0,max=100)
    copies: IntProperty(name="Copies per source", default=1,min=1,max=512)
    radius: FloatProperty(name="Radius",default=5,min=.001)
    strength: FloatProperty(name="Strength",default=1,min=0,max=10)
    turns: FloatProperty(name="Turns",default=1, min=-10,max=10)
    arc: FloatProperty(name="Approach turns",default=0,min=-3,max=3)
    seed: IntProperty(name="Seed",default=42)
    squash: FloatProperty(name="Squash",default=.25,min=0,max=.8)
    step: IntProperty(name="Key spacing",default=2,min=1,max=12)
    trail: IntProperty(name="Trail frames",default=0,min=0,max=120)

def position(m, t, p, offset, direction, i, n, s):
    u=t*t*(3-2*t)
    r=s.radius
    d=offset.length
    unit=offset.normalized() if d>1e-6 else direction.normalized()
    w=max(0,1-d/r)**2
    a=tau*i/n
    h=i/max(1,n-1)
    k=s.strength
    if m=="BURST" or m=="GATHER":
        v=t if m=="BURST" else 1-t
        return p+r*k*(direction*(2*v-v*v)+Vector((0,0,1.6*v*(1-v))))
    if m=="ATTRACT":
        return p-offset*min(1,k*w)*u
    if m=="REPEL":
        return p+unit*r*k*w*u
    if m=="VORTEX":
        return p-offset+Quaternion((0,0,1),tau*s.turns*k*w*u)@offset
    if m in FORM:
        if m=="GRID":
            cols=ceil(sqrt(n))
            rows=ceil(n/cols)
            dest=Vector((i%cols-(cols-1)/2,i//cols-(rows-1)/2,0))*2*r/max(1,cols-1)
        else:
            if m=="HELIX":
                a=tau*h*s.turns
            dest=Vector((cos(a),sin(a),2*h-1 if m=="HELIX" else 0))*r
        if s.arc and offset.xy.length and dest.xy.length:
            from math import atan2
            angle=atan2(offset.y,offset.x)
            delta=(atan2(dest.y,dest.x)-angle+tau/2)%tau-tau/2
            angle+=(delta+tau*s.arc)*u
            rad=offset.xy.length*(1-u)+dest.xy.length*u
            return p-offset+Vector((rad*cos(angle),rad*sin(angle),offset.z*(1-u)+dest.z*u))
        return p+(dest-offset)*u
    if m=="WAVE":
        return p+Vector((0,0,k*sin(tau*(t*s.turns-d/r))*sin(t*tau/2)))
    if m=="BOUNCE":
        return p+Vector((0,0,r*k*abs(sin(3*tau*t/2))*exp(-2.5*t)))
    return p

def build(scene, sources, s):
    m=s.effect
    if m in ELEMENTS+NATURAL:
        return elements(scene,s)
    if m in VOLUMES:
        return plume(scene,s)
    sources=sorted(sources,key=lambda o:o.name)
    if m in TRANSITIONS:
        return finish_objects(scene,sources,s)
    if m in FX+FINISH:
        return fx_build(scene,sources,s)
    if m in PHYSICS:
        return physics_build(scene,sources,s)
    if not sources or any(o.type not in {'MESH','CURVE','FONT'} for o in sources):
        raise ValueError("Select static mesh, curve or text objects in Object Mode")
    if any(o.data.shape_keys or o.constraints or o.parent or
           any(mod.type=='ARMATURE' for mod in o.modifiers) for o in sources):
        raise ValueError("Use standalone static geometry without rigs, parents, constraints or shape keys")
    if m in DEFORM and any(o.type!='MESH' for o in sources):
        raise ValueError("Deformers require subdivided meshes")
    n=len(sources)*s.copies
    step=min(s.step,max(1,s.duration//(12 if m=='BOUNCE' else 4)))
    if m in {'VORTEX','WAVE'}:
        step=min(step,max(1,int(s.duration/(12*max(1,abs(s.turns)*(s.strength if m=='VORTEX' else 1))))))
    if n>1024 or n*(1+ceil(s.duration/step))>60000:
        raise ValueError("Reduce copies or duration for this bake")
    center=scene.cursor.location.copy()
    rng=Random(s.seed)
    group=bpy.data.collections.new("MF "+m.title())
    scene.collection.children.link(group)
    try:
        for i in range(n):
            src=sources[i%len(sources)]
            ob=src.copy()
            group.objects.link(ob)
            ob.animation_data_clear()
            ob.name="MF %03d %s"%(i+1,src.name)
            ob.hide_render=False
            ob.hide_viewport=False
            ob.hide_set(False)
            ob.select_set(False)
            p=src.location.copy()
            base=src.scale.copy()
            z=rng.uniform(-1,1)
            a=rng.random()*tau
            q=sqrt(1-z*z)
            direction=Vector((q*cos(a),q*sin(a),z))*rng.uniform(.55,1)
            begin=s.start+i*s.stagger
            if m in DEFORM:
                mod=ob.modifiers.new("MF "+m.title(),'SIMPLE_DEFORM')
                mod.deform_method=m
                mod.deform_axis='Z'
            points=[]
            for f in [*range(0,s.duration,step),s.duration]:
                t=f/s.duration
                frame=begin+f
                ob.location=position(m,t,p,p-center,direction,i,n,s)
                if m in DEFORM:
                    mod.factor=s.strength*sin(t*tau/2)*(1 if m=="TAPER" else tau*s.turns)
                    mod.keyframe_insert("factor",frame=frame)
                else:
                    ob.keyframe_insert("location",frame=frame)
                    points.append((frame,ob.location.copy()+ob.delta_location))
                if m=="BOUNCE":
                    compression=s.squash*(1-abs(sin(3*tau*t/2)))**4*exp(-2.5*t)*(1-t)
                    v=1-compression
                    ob.scale=(base.x/sqrt(v),base.y/sqrt(v),base.z*v)
                    ob.keyframe_insert("scale",frame=frame)
            if s.trail and m not in DEFORM:
                trail_curve(group,points,s)
        scene.frame_set(scene.frame_current,subframe=scene.frame_subframe)
        return group
    except Exception:
        for obj in list(group.objects):
            bpy.data.objects.remove(obj,do_unlink=True)
        bpy.data.collections.remove(group)
        raise

def trail_curve(group,points,s):
    data=bpy.data.curves.new("MF Trail",'CURVE')
    data.dimensions='3D'
    data.bevel_depth=.006*s.radius
    data.bevel_resolution=2
    data.bevel_factor_mapping_start='SPLINE'
    data.bevel_factor_mapping_end='SPLINE'
    spline=data.splines.new('POLY')
    spline.points.add(len(points)-1)
    distances=[0.]
    for i,(frame,p) in enumerate(points):
        spline.points[i].co=(*p,1.)
        if i:
            distances.append(distances[-1]+(p-points[i-1][1]).length)
    group.objects.link(bpy.data.objects.new("MF Trail",data))
    for (frame,p),dist in zip(points,distances):
        data.bevel_factor_end=dist/max(1e-9,distances[-1])
        data.keyframe_insert("bevel_factor_end",frame=frame)
        data.bevel_factor_start=data.bevel_factor_end
        data.keyframe_insert("bevel_factor_start",frame=frame+s.trail)

class BMF_OT_build(bpy.types.Operator):
    bl_idname="bmf.build"
    bl_label="Bake Animated Copies"
    bl_options={'REGISTER','UNDO'}
    @classmethod
    def poll(cls,c):
        return c.mode=='OBJECT' and (bool(c.selected_objects) or c.scene.bmf.effect in ELEMENTS+NATURAL or c.scene.bmf.effect in {'SPARKS','SHOCKWAVE','BLOOM','FLARE','GRADE','FIRE','SMOKE'})
    def execute(self,c):
        try:
            s=c.scene.bmf
            group=build(c.scene,c.selected_objects,s)
        except ValueError as e:
            self.report({'ERROR'},str(e))
            return {'CANCELLED'}
        if s.effect in FX+FINISH+VOLUMES+ELEMENTS+NATURAL+TRANSITIONS:
            self.report({'INFO'},group.name+" created")
            return {'FINISHED'}
        if s.effect in PHYSICS:
            self.report({'INFO'},f"{group.name} ends at frame {s.start+s.duration}. Sources kept visible.")
            return {'FINISHED'}
        end=s.start+s.duration+(len(c.selected_objects)*s.copies-1)*s.stagger
        self.report({'INFO'},f"{group.name} ends at frame {end+s.trail}. Sources kept visible.")
        return {'FINISHED'}

PRESETS={
    "Diagonal reveal":dict(effect="LINEAR_WIPE",angle=.55,duration=32),
    "Clock sweep":dict(effect="RADIAL_WIPE",duration=32),
    "Open iris":dict(effect="IRIS_WIPE",duration=32),
    "Slatted reveal":dict(effect="VENETIAN_BLINDS",angle=1.57079633,count=10,duration=32),
    "Pixel scatter":dict(effect="BLOCK_DISSOLVE",count=22,duration=32,reverse=True),
    "Crown splash":dict(effect="SPLASH",radius=2.6,height=2.25,width=.064,count=60,
                        duration=40,tint=(.02,.52,1),energy=1.15),
    "Cascade":dict(effect="WATERFALL",radius=1.85,height=4.5,width=.065,count=220,
                   duration=48,tint=(.025,.44,.85),energy=.85),
    "Twister":dict(effect="TORNADO",radius=2.5,height=5,width=.076,count=115,
                   turns=1.55,duration=60,tint=(.29,.52,.78),energy=.45),
    "Starburst":dict(effect="FIREWORKS",radius=2.6,height=3.5,width=.026,count=108,
                    gravity=1.1,duration=48,tint=(1,.42,.025),energy=6),
    "Restore":dict(effect="HEALING",radius=1.8,height=3.7,width=.045,count=39,
                   turns=1.4,duration=60,tint=(.045,1,.41),energy=3.1),

    "Forked bolt":dict(effect="LIGHTNING",height=5,width=.031,duration=28,energy=8,tint=(.15,.45,1)),
    "Fireball":dict(effect="EXPLOSION",count=80,radius=3,width=.042,duration=48,
                    energy=3.8,gravity=1.6,tint=(1,.16,.007)),
    "Downpour":dict(effect="RAIN",count=260,height=5,radius=3.25,width=.012,streak=.135,
                    duration=60,drift=1.35,fall=3,energy=.95,tint=(.27,.61,1)),
    "Snowfall":dict(effect="SNOW",count=215,height=5,radius=3.2,width=.044,duration=96,
                    sway=.29,drift=.38,fall=.72,energy=1.1,tint=(.76,.91,1)),
    "Arcane gate":dict(effect="PORTAL",count=110,radius=2,width=.038,turns=1.2,duration=72,
                       energy=3.6,tint=(.27,.045,1)),

    "Campfire":dict(effect="FIRE",duration=72,energy=9,density=.35,tint=(1,.14,.006),rise=2.8),
    "Torch":dict(effect="FIRE",duration=72,energy=17,density=.5,tint=(1,.33,.025),
                 height=3,plume_width=1.55,rise=3.6,seed=76,drift=.04,turbulence=.75),
    "Chimney smoke":dict(effect="SMOKE",duration=96,tint=(.47,.53,.65),density=2.7,
                        height=4,plume_width=3.1,rise=1.3,drift=.26,turbulence=.78),
    "Steam":dict(effect="SMOKE",duration=72,tint=(.92,.96,1),density=1.15,
                 height=3,plume_width=2.4,rise=1.65,seed=8,detail_scale=5.5,turbulence=.92),

    "Blue anamorphic":dict(effect="FLARE",threshold=1.8,strength=.48,tint=(.24,.64,1)),
    "Pearl sweep":dict(effect="SWEEP",angle=.35,width=.12,duration=30,energy=3,tint=(1,.86,.65)),
    "Heat ripple":dict(effect="DISTORT",strength=.32,duration=40),
    "Teal and amber":dict(effect="GRADE",look="TEAL"),
    "Warm sunset":dict(effect="GRADE",look="SUNSET",mix=.68),
    "Moonlight":dict(effect="GRADE",look="MOON",saturation=.78),
    "Type on":dict(effect="TYPEWRITER",duration=24,stagger=12),
    "Gold sparks":dict(effect="SPARKS",count=55,radius=4.3,width=.041,duration=32,gravity=3),
    "Mint ripples":dict(effect="SHOCKWAVE",count=2,stagger=3,radius=3.4,duration=15,tint=(.15,1,.77)),
    "Neon ink":dict(effect="NEON",duration=36,width=.025,tint=(.08,.4,1),energy=6),
    "Quick rattle":dict(effect="WIGGLE",frequency=3,strength=.08,duration=18),
    "Soft bloom":dict(effect="BLOOM",strength=.45,threshold=1.7),
    "Spiral reveal":dict(effect="HELIX",turns=2.35,arc=.82,radius=2.1,duration=56,trail=8,step=1),
    "Elastic landing":dict(effect="BOUNCE",radius=2,squash=.4,step=1),
    "Jelly drop":dict(effect="SOFT_BODY",duration=72),
    "Break apart":dict(effect="SHATTER",pieces=12,duration=72),
    "Scatter":dict(effect="BURST",copies=24,stagger=1,radius=3),
    "Reassemble":dict(effect="GATHER",copies=24,stagger=1,radius=3),
    "Orbit":dict(effect="VORTEX",radius=10,turns=2,step=1,trail=6),
}

class BMF_OT_preset(bpy.types.Operator):
    bl_idname="bmf.preset"
    bl_label="Load Motion Fields Preset"
    bl_options={'UNDO'}
    name_key: bpy.props.StringProperty()
    def execute(self,c):
        if self.name_key not in PRESETS:
            return {'CANCELLED'}
        settings=c.scene.bmf
        for prop in BMF_Settings.__annotations__:
            settings.property_unset(prop)
        settings.start=max(0,c.scene.frame_current)
        for prop,value in PRESETS[self.name_key].items():
            setattr(settings,prop,value)
        return {'FINISHED'}

class BMF_MT_presets(bpy.types.Menu):
    bl_label="Load Preset"
    bl_idname="BMF_MT_presets"
    def draw(self,c):
        for key in PRESETS:
            self.layout.operator("bmf.preset",text=key).name_key=key


class BMF_PT_panel(bpy.types.Panel):
    bl_label="Motion Fields"
    bl_idname="BMF_PT_panel"
    bl_space_type="VIEW_3D"
    bl_region_type="UI"
    bl_category="Motion Fields"
    def draw(self,c):
        l=self.layout
        s=c.scene.bmf
        m=s.effect
        l.menu("BMF_MT_presets",icon="PRESET")
        l.prop(s,"effect")
        if m in ELEMENTS+NATURAL:
            controls = {"SPLASH": ("radius","height","count"),
                        "WATERFALL": ("radius","height","count"),
                        "TORNADO": ("radius","height","count","turns"),
                        "FIREWORKS": ("radius","height","count","gravity"),
                        "HEALING": ("radius","height","count","turns"),
                        "LIGHTNING": ("height","jagged","forks"),
                        "EXPLOSION": ("radius","count","gravity"),
                        "RAIN": ("height","radius","count","fall","drift","streak"),
                        "SNOW": ("height","radius","count","fall","drift","sway"),
                        "PORTAL": ("radius","count","turns")}
            l.label(text="Origin at 3D cursor")
            for prop in ("start","duration",*controls[m],"width","seed","tint","energy"):
                l.prop(s,prop)
            l.operator("bmf.build",text="Create "+LABELS.get(m,m.title()))
            return
        if m in VOLUMES:
            l.label(text="3D cursor base. Use Rendered view.")
            for prop in ("start","duration","height","plume_width","rise","drift",
                         "detail_scale","turbulence","seed","tint","density"):
                l.prop(s,prop)
            if m=="FIRE":
                l.prop(s,"energy")
            else:
                l.label(text="Smoke needs scene lighting")
            l.operator("bmf.build",text="Create "+m.title())
            return
        if m in TRANSITIONS:
            for prop in ("start","duration","stagger","plane","reverse"):
                l.prop(s,prop)
            if m in {"LINEAR_WIPE","RADIAL_WIPE","VENETIAN_BLINDS"}:
                l.prop(s,"angle")
            if m in {"VENETIAN_BLINDS","BLOCK_DISSOLVE"}:
                l.prop(s,"count")
            if m == "BLOCK_DISSOLVE":
                l.prop(s,"seed")
            l.label(text="Hide originals. Use Rendered view.")
            l.operator("bmf.build",text="Create "+LABELS[m])
            return
        if m in FX+FINISH:
            controls={"FLARE":("threshold","strength","angle","tint"),
                      "GRADE":("look","mix","saturation"),"TYPEWRITER":(),
                      "SWEEP":("angle","width","energy","tint"),
                      "DISTORT":("noise_size","strength","travel"),
                      "BLOOM":("threshold","strength","glow_size"),"WIGGLE":("frequency","strength","seed"),
                      "NEON":("tint","energy","width"),"SHOCKWAVE":("count","radius","width","energy","tint"),
                      "SPARKS":("count","seed","radius","gravity","width","energy","tint")}
            if m in {"SPARKS","SHOCKWAVE"}:
                l.label(text="Origin at 3D cursor")
            if m not in POST:
                for prop in ("start","duration","stagger"):
                    l.prop(s,prop)
            for prop in controls[m]:
                l.prop(s,prop)
            if m in FINISH and m not in POST:
                l.label(text="Hide originals after building")
            l.operator("bmf.build",text="Create "+LABELS.get(m,m.title()))
            return
        if m in PHYSICS:
            for prop in ("start","duration","lift","floor_z","obstacle"):
                l.prop(s,prop)
            for prop in (("stiffness","bend","damping") if m=="SOFT_BODY" else ("mass","friction","restitution")):
                l.prop(s,prop)
            if m=="SHATTER":
                l.prop(s,"pieces")
                l.prop(s,"seed")
                l.label(text="Closed convex solids only")
            l.operator("bmf.build",text="Bake Physics",icon='ACTION')
            l.label(text="Invisible floor. Hide sources after bake.")
            return
        if m in FIELD|FORM|{"WAVE"}:
            l.label(text="Center at 3D cursor",icon='PIVOT_CURSOR')
        for prop in ("start","duration","stagger","step"):
            l.prop(s,prop)
        if m not in DEFORM:
            l.prop(s,"copies")
            l.prop(s,"radius")
            l.prop(s,"trail")
        if m in FORM:
            l.prop(s,"arc")
        if m not in FORM:
            l.prop(s,"strength")
        if m in {"HELIX","VORTEX","WAVE","BEND","TWIST"}:
            l.prop(s,"turns")
        if m in {"BURST","GATHER","REPEL"}:
            l.prop(s,"seed")
        if m=="BOUNCE":
            l.prop(s,"squash")
        l.operator("bmf.build",icon='ACTION')
        l.label(text="Sources stay visible. Hide as needed.")

classes=(BMF_Settings,BMF_OT_build,BMF_OT_preset,BMF_MT_presets,BMF_PT_panel)
def register():
    for c in classes:
        bpy.utils.register_class(c)
    bpy.types.Scene.bmf=PointerProperty(type=BMF_Settings)
def unregister():
    del bpy.types.Scene.bmf
    for c in reversed(classes):
        bpy.utils.unregister_class(c)
if __name__=="__main__":
    register()
