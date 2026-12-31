# Blender Motion Fields

[Open the interactive gallery](https://djorchard.github.io/blender-motion-fields/) to preview each effect separately, search by preset and download individual GIFs or MP4s.

[Watch all 43 effects in Blender Motion Fields 1.7](https://github.com/djorchard/blender-motion-fields/releases/download/v1.7.0/Motion-Fields-43.mp4) (86 seconds, labelled MP4)

Create motion graphics and bake physics in Blender 5.2. Choose from 43 effects and 38 presets in the 3D Viewport sidebar. The generated scenes play without the add-on.

![Five surface transitions on a ringed planet](transitions.gif)

![Water splash, waterfall, tornado, fireworks and magical healing](nature.gif)

![Lightning, explosion, rain, snow and a magical portal](elements.gif)

![Campfire, Torch, Chimney smoke and Steam in Cycles](volumes.gif)

![Rigid cube, soft ball and fractured solid dropping onto a plane](physics.gif)

![Animated title, lens flare, light sweep and turbulent mesh](finish.gif)

## Install

1. Download [blender_motion_fields.py](https://github.com/djorchard/blender-motion-fields/releases/latest/download/blender_motion_fields.py). Use the single Python file.
2. In Blender 5.2, open Edit > Preferences > Add-ons. Use the top right menu > Install from Disk, choose the file and enable Blender Motion Fields.
3. In Object Mode press N in the 3D Viewport and open Motion Fields.

For Codex, extract the [optional skill ZIP](https://github.com/djorchard/blender-motion-fields/releases/download/v1.7.0/blender-motion-fields-skill.zip) into your skills directory. Keep the blender-motion-fields folder and its scripts together.

## First animation

In a new scene move the 3D cursor above the cube. Pick Load Preset > Gold sparks and click Create Sparks. Play from the frame where you loaded the preset. Use Rendered shading for emission. Choose Soft bloom and click Create Bloom to add glow to the final render in a scene with an empty compositor.

For the demo above, try Jelly drop on a subdivision 2 icosphere or Break apart on a cube. Click Bake Physics and hide the original object in the viewport and render. The simulation floor is invisible. Add a plane at Z 0 to catch shadows.

Presets load controls, clear previous options and use the current frame as the start. They leave existing results alone. Each build creates a collection except the three compositor effects, which share a Motion Fields node tree. Undo a build before tuning it, or keep the collection for layering. Extend the timeline to include the start, duration, stagger per extra object and trail length.

## Effect guide

| Effect | Input and result |
| --- | --- |
| Water Splash | Throw droplets above a crown of curved jets and expanding ripples. |
| Waterfall | Layer falling highlights and animated foam over a continuous curtain. |
| Tornado | Spin a funnel with more rotation near its base. |
| Fireworks | Launch a rocket that opens into a sphere of falling trails. |
| Magical Healing | Raise glowing crosses through three spirals of light. |
| Lightning | Draw a forked bolt downward to the cursor. Edit individual branches as curves. |
| Explosion | Expand a fireball, scatter embers and cool the cloud to ash. |
| Rain | Animate slanted drops with adjustable drift and fall speed. |
| Snow | Let flakes drift sideways as they fall. |
| Magical Portal | Open and close a gate of rotating filaments and spiralling motes. |
| Fire | Animate a glowing Campfire or a narrow Torch at the 3D cursor. |
| Smoke | Make a rising plume with Chimney smoke or lighter Steam. |
| Sparks | Emit glowing particles at the 3D cursor. Use seed to repeat a spray. |
| Shockwave | Expanding XY rings from the cursor. Set stagger above zero for distinct waves. |
| Neon | Draw a luminous copy of a selected curve along its path. |
| Wiggle | Add seeded oscillation to copies of standalone objects. |
| Bloom | Diffuse bright highlights in the compositor. |
| Optical Flare | Generate lens ghosts and angled streaks from bright pixels. Use an emissive object above the threshold. |
| Light Sweep | Add a moving emission band to material copies. Angle follows the local generated XY plane. |
| Animated Distortion | Displace a dense mesh with travelling noise. It returns to its original shape at the end. |
| Cinematic Grade | Mix a split-tone look and saturation adjustment. Choose Teal and amber, Warm sunset or Moonlight. |
| Typewriter | Reveal editable text in timed steps. Set Stagger to offset multiple titles. |
| Burst, Gather | Scatter copies outward or pull them back to their source positions. |
| Attract, Repel, Vortex | Move sources inside the radius around the cursor. Falloff is quadratic. |
| Ring, Grid, Helix | Arrange copies around the cursor. Approach turns bend the incoming paths. |
| Wave, Bounce | Pulse vertically or squash and rebound. Use bottom origins for bouncing. |
| Bend, Twist, Taper | Deform subdivided meshes along local Z. |
| Collision | Bake rigid convex hulls with mass, restitution, friction and an optional static mesh. |
| Soft Body | Bake spring deformation against the floor or a static mesh as absolute shape keys. |
| Shatter | Cut closed convex solids into sealed pieces and simulate the pieces together. |

### Surface transitions

Select static text, curves or meshes. Load a preset, choose the local plane and build. Hide the original objects in both the viewport and render so they do not cover the animated copies. Preview in Cycles Rendered view. Use XY for flat text and XZ for a standing object facing the Y axis. Reverse swaps entry and exit. Delay per object staggers the selection by name.

| Effect | Preset | What to adjust |
| --- | --- | --- |
| Linear Wipe | Diagonal reveal | Angle sets the direction. |
| Radial Wipe | Clock sweep | Angle sets the start of the clockwise sweep. |
| Iris Wipe | Open iris | The opening follows the proportions of the local bounds. |
| Venetian Blinds | Slatted reveal | Count sets the number of strips. Angle turns them. |
| Block Dissolve | Pixel scatter | Count sets tiles per axis. Seed changes the order. This preset starts visible. |

Each copy uses a Transparent BSDF and a keyed Reveal value in its material. Use static surface shaders with a shared All output. These masks follow each object's generated coordinates. For a single wipe across a whole shot, use a textured plane, or place a second image behind it for a transition between images.

### Weather, energy and magic

Place the 3D cursor in Object Mode. Load a preset, adjust its controls and click Create. No selection is needed. Try Soft bloom after building a luminous effect in a fresh scene. Render in Cycles to see animated emission.

| Preset | Setup |
| --- | --- |
| Crown splash | Set the cursor at the water surface. Count sets the number of droplets. |
| Cascade | Set the cursor at the bottom of the waterfall. Height controls the drop. |
| Twister | Place the cursor at ground level. Turns controls the spin and direction. |
| Starburst | Place the cursor at the launch point. Height sets the burst centre and Gravity bends the trails. |
| Restore | Place the cursor at the feet of the subject. Radius controls the healing aura. |
| Forked bolt | Put the cursor at the strike point. Set Height, Branches and Jaggedness. |
| Fireball | Centre the cursor on the blast. Leave room for the embers to fall. Count changes the number of embers. |
| Downpour | The cursor is the bottom centre of a square field. Radius sets half the field width. Drift sets sideways travel per fall in scene units. |
| Snowfall | Sway adds a gentle oscillation. Fall cycles sets the approximate number of descents over the duration. |
| Arcane gate | Face the vertical XZ ring from the Y axis. Radius sets its size and Turns controls the spin. |

The weather effects reuse meshes and animate each object separately. Start with a small count in dense scenes. Drops and flakes reset invisibly at the edges. The explosion, weather and portal are visual effects without collision response, accumulation or teleportation. Rebuild after changing the seed to try a different pattern.

The water, wind and healing effects are visual animations. They do not simulate fluid interactions, apply forces or change player health. To view Restore, face the vertical crosses from the Y axis.

### Fire and smoke

Place the 3D cursor at the base of the effect. In Object Mode, load Campfire, Torch, Chimney smoke or Steam and click Create Fire or Create Smoke. No selection is needed. Use Cycles and render a frame. Light smoke from the side or behind against a darker background. The wire box marks the volume in solid view.

Adjust Height and Diameter to frame the plume. Rise and Drift move noise through the volume over the chosen duration. Negative drift reverses horizontal flow. The seed varies the starting pattern. Emission controls flame brightness. Density changes the thickness. Each build creates a separate mesh with an editable material. The plume stays present and holds its first and last poses outside the animation range.

These procedural volumes require no simulation cache. They do not react to objects, wind fields or collisions. Volumes can cost more to render than surface effects. Preview with a small frame size first.

### Finish a shot

1. Select a static text object. Load Type on and build. Hide the source for both viewport and render. The first letter appears after the start frame. For a steady left edge use left alignment. The effect uses timed copies of text prefixes, up to 256 input characters total.
2. Select a different mesh or title for Pearl sweep. Use a subdivided mesh for Heat ripple. Hide the originals. These effects expect static sources.
3. Add Blue anamorphic, Soft bloom and a grade in that order for the demo look. These affect the entire image. Inspect a final render in Cycles, since solid view skips materials and compositing.
4. Each compositor stage can be added once. Edit the resulting nodes to tune the effect. Motion Fields preserves unrelated or shared graphs and appends only to its own 1.3 stack. A standalone Bloom graph from 1.2 stays untouched.

### Practical limits

Use local static meshes with applied transforms. Most motion tools share the source mesh. Make the mesh single-user before changing its geometry. Text and curves work for transform effects. Avoid animated modifiers, parents, rigs and constraints. Shape and position are sampled at build time.

Physics runs in a temporary scene. Lift is added to the source height. Select interacting rigid bodies together. Separate bakes and separate soft bodies do not interact. Use at most 4000 soft vertices and 500000 vertex samples. Shatter pre-cuts 2 to 64 fragments per solid, up to 128 total. It does not detect stress or fracture thresholds. A small collision proxy inset limits premature separation. Inspect fast impacts for penetration. Native bakes can block the UI, so start with a short duration.

### Scripting

With the add-on enabled, run in Blender's Python console.

~~~python
import bpy, blender_motion_fields as mf
scene = bpy.context.scene
bpy.ops.bmf.preset(name_key="Mint ripples")
scene.bmf.radius = 2.5
collection = mf.build(scene, [], scene.bmf)
~~~

### Demos and tests

From the repository root, run each command in a separate process. The demo output directories must be new. The physics test also generates the sample scene when given an output folder.

~~~sh
blender -b --factory-startup --python-exit-code 1 -P demo.py -- spiral-demo
blender -b --factory-startup --python-exit-code 1 -P test_physics.py -- physics-demo
blender -b --factory-startup --python-exit-code 1 -P test_fields.py
blender -b --factory-startup --python-exit-code 1 -P test_fx.py
blender -b --factory-startup --python-exit-code 1 -P test_finish.py -- finish-demo
blender -b --factory-startup finish-demo/Finish.blend -a
blender -b --factory-startup --python-exit-code 1 -P test_volumes.py -- volume-demo
blender -b --factory-startup volume-demo/Volumes.blend -a
blender -b --factory-startup --python-exit-code 1 -P test_elements.py
blender -b --factory-startup --python-exit-code 1 -P test_nature.py
blender -b --factory-startup --python-exit-code 1 -P test_transitions.py
~~~

Tested in Blender 5.2 LTS background mode on Windows. Interactive sidebar layout and other platforms have not been tested. [Effect research and future directions](EFFECTS.md).

## License

Free and open source under [GPL-3.0-or-later](LICENSE). No subscription, external libraries or Adobe installation required. This is an independent Blender tool. It includes no third-party plugin code.
