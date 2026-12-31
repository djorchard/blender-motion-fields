# Motion design reference

The selection below groups useful animation jobs. It is a shortlist, not a market-share ranking. The Blender tools are independent implementations with narrower controls. No proprietary presets, code, art or file formats are included.

| Job | After Effects reference | Blender Motion Fields 1.7 |
| --- | --- | --- |
| Burst of light particles | CC Particle World, Trapcode Particular | Sparks with a seeded spray and lifespan |
| Concentric impact rings | Radio Waves | Shockwave and Mint ripples |
| Luminous line reveal | Stroke, Saber | Neon on a Blender curve |
| Highlight diffusion | Glow, Deep Glow | Bloom via compositor Glare |
| Irregular movement | Wiggle expression | Wiggle with a smooth start and stop |
| Quick starting points | Animation Composer, Motion | 38 editable presets |
| Fragmentation | Shatter | Seeded planar cuts with rigid proxies |
| Curved motion trails | Echo, animated strokes | Beveled path trails for moving copies |
| Repeating formations | CC RepeTile, Trapcode Form | Grid, Ring and Helix in 3D |
| Shape changes | CC Bend It, Twirl | Local mesh Bend and Twist |
| Highlight streaks | Optical Flares | Image-based lens ghosts and streaks |
| Travelling highlights | CC Light Sweep | Material emission band |
| Moving noise | Turbulent Displace | Mesh displacement driven by a moving texture |
| Colour finishing | Lumetri Color | Three split-tone grades |
| Title animation | Text animators | Typewriter text reveal and stagger |

## Procedural atmosphere

Fire and Smoke use native animated volume shaders, with four starting points for a campfire, torch, chimney plume and steam. They are built for short motion graphics shots without a fluid cache. See the [Blender volume guide](https://docs.blender.org/manual/en/latest/render/shader_nodes/shader/volume_principled.html) and [Adobe simulation effects overview](https://helpx.adobe.com/after-effects/desktop/apply-effects-and-animation-presets/list-of-effects/simulation-effects.html) for background.

## Weather and energy

Forked bolt uses recursively subdivided curves. Fireball combines cooling materials, textured clouds and arcing embers. Downpour and Snowfall use staggered paths through a bounded field. Arcane gate combines counter-rotating curves with small lights on spiral paths.

## Water and magic

Crown splash combines ballistic droplets with expanding ripples. Cascade layers moving curve segments over a water curtain. Twister spins curved strands at different speeds. Starburst traces coloured trails from a single launch. Restore combines luminous rings, rising crosses and spirals.

## Surface transitions

The five new effects use Blender shader math to reveal copied surfaces. [Adobe's transition reference](https://helpx.adobe.com/after-effects/desktop/apply-effects-and-animation-presets/list-of-effects/transition-effects.html) covers the original controls. [Boris FX](https://borisfx.com/blog/8-simple-transitions-in-after-effects-boris-fx/) discusses linear and radial wipes and block dissolves. Tutorials demonstrate [the three wipes](https://www.youtube.com/watch?v=VoyS7UsjZTY) and [blinds and block dissolves](https://www.youtube.com/watch?v=n1QCXCCl9-U). These examples informed the shortlist. The Blender versions operate per object, with a fixed centre for iris and radial wipes.

## Candidates for later releases

1. Easing curves and overshoot controls for timing edits, inspired by workflows such as Flow.
2. Camera occlusion and glint controls.
3. Noise dissolves and directional blur.
4. Per-letter position and rotation controls.

## Research

- [Adobe effect inventory](https://helpx.adobe.com/after-effects/desktop/apply-effects-and-animation-presets/effects-and-animation-presets/effect-list.html) and [Generate effects](https://helpx.adobe.com/after-effects/desktop/apply-effects-and-animation-presets/list-of-effects/generate-effects.html) for built-in effect families.
- [Adobe third-party directory](https://helpx.adobe.com/after-effects/desktop/work-with-other-applications/work-with-third-party-plug-ins/plug-ins.html) for the wider plugin ecosystem.
- [Maxon plugin roundup](https://www.maxon.net/en/article/best-after-effects-plugins) for example workflows. This is a vendor source.
- [Motion designer discussion](https://www.reddit.com/r/MotionDesign/comments/1vg2p3y) and [community discussion summary](https://mouzeclick.com/best-after-effects-plugins-reddit/) for qualitative popularity signals.
- [Motion Fields for After Effects](https://github.com/LaraSpacesMX/motion-fields) inspired the initial concept. This project is independent and has no affiliation with that extension.
