const effects = [
  {
    "id": "burst",
    "name": "Burst",
    "group": "Motion",
    "description": "Scatter copies from one point.",
    "preset": "Scatter"
  },
  {
    "id": "gather",
    "name": "Gather",
    "group": "Motion",
    "description": "Pull scattered pieces back together.",
    "preset": "Reassemble"
  },
  {
    "id": "attract",
    "name": "Attract",
    "group": "Motion",
    "description": "Draw nearby objects into the centre.",
    "preset": ""
  },
  {
    "id": "repel",
    "name": "Repel",
    "group": "Motion",
    "description": "Push objects away from the core.",
    "preset": ""
  },
  {
    "id": "vortex",
    "name": "Vortex",
    "group": "Motion",
    "description": "Spin faster near the centre.",
    "preset": "Orbit"
  },
  {
    "id": "ring",
    "name": "Ring",
    "group": "Formations",
    "description": "Curve into a circular formation.",
    "preset": ""
  },
  {
    "id": "grid",
    "name": "Grid",
    "group": "Formations",
    "description": "Snap into evenly spaced rows.",
    "preset": ""
  },
  {
    "id": "helix",
    "name": "Helix",
    "group": "Formations",
    "description": "Wind into a rising spiral.",
    "preset": "Spiral reveal"
  },
  {
    "id": "wave",
    "name": "Wave",
    "group": "Motion",
    "description": "Send a ripple across a field.",
    "preset": ""
  },
  {
    "id": "bounce",
    "name": "Bounce",
    "group": "Motion",
    "description": "Squash and spring back on contact.",
    "preset": "Elastic landing"
  },
  {
    "id": "bend",
    "name": "Bend",
    "group": "Deformation",
    "description": "Curve a straight bar into an arc.",
    "preset": ""
  },
  {
    "id": "twist",
    "name": "Twist",
    "group": "Deformation",
    "description": "Rotate each layer a little further.",
    "preset": ""
  },
  {
    "id": "taper",
    "name": "Taper",
    "group": "Deformation",
    "description": "Narrow one end and widen the other.",
    "preset": ""
  },
  {
    "id": "collision",
    "name": "Collision",
    "group": "Physics",
    "description": "Bounce solid objects off each other.",
    "preset": ""
  },
  {
    "id": "soft-body",
    "name": "Soft Body",
    "group": "Physics",
    "description": "Compress on impact, then recover.",
    "preset": "Jelly drop"
  },
  {
    "id": "shatter",
    "name": "Shatter",
    "group": "Physics",
    "description": "Drop a fractured solid and scatter its pieces.",
    "preset": "Break apart"
  },
  {
    "id": "sparks",
    "name": "Sparks",
    "group": "Particles",
    "description": "Launch a spray of tiny embers.",
    "preset": "Gold sparks"
  },
  {
    "id": "shockwave",
    "name": "Shockwave",
    "group": "Particles",
    "description": "Send expanding rings across the ground.",
    "preset": "Mint ripples"
  },
  {
    "id": "neon",
    "name": "Neon",
    "group": "Lighting",
    "description": "Draw a bright line along a path.",
    "preset": "Neon ink"
  },
  {
    "id": "wiggle",
    "name": "Wiggle",
    "group": "Motion",
    "description": "Shake each copy with its own rhythm.",
    "preset": "Quick rattle"
  },
  {
    "id": "bloom",
    "name": "Bloom",
    "group": "Lighting",
    "description": "Spread light around bright highlights.",
    "preset": "Soft bloom"
  },
  {
    "id": "flare",
    "name": "Optical Flare",
    "group": "Lighting",
    "description": "Turn a bright point into streaks and lens ghosts.",
    "preset": "Blue anamorphic"
  },
  {
    "id": "sweep",
    "name": "Light Sweep",
    "group": "Lighting",
    "description": "Move a narrow highlight across a title.",
    "preset": "Pearl sweep"
  },
  {
    "id": "distort",
    "name": "Animated Distortion",
    "group": "Deformation",
    "description": "Pass moving noise through a mesh.",
    "preset": "Heat ripple"
  },
  {
    "id": "grade",
    "name": "Cinematic Grade",
    "group": "Lighting",
    "description": "Fade from neutral tones into Warm sunset.",
    "preset": "Teal and amber"
  },
  {
    "id": "typewriter",
    "name": "Typewriter",
    "group": "Text",
    "description": "Reveal a title one character at a time.",
    "preset": "Type on"
  },
  {
    "id": "fire",
    "name": "Fire",
    "group": "Nature",
    "description": "Send flickering flames up from the base.",
    "preset": "Campfire"
  },
  {
    "id": "smoke",
    "name": "Smoke",
    "group": "Nature",
    "description": "Let wisps of smoke curl and fade.",
    "preset": "Chimney smoke"
  },
  {
    "id": "lightning",
    "name": "Lightning",
    "group": "Nature",
    "description": "Trace a bolt with branching forks.",
    "preset": "Forked bolt"
  },
  {
    "id": "explosion",
    "name": "Explosion",
    "group": "Particles",
    "description": "Launch hot embers as the blast cools.",
    "preset": "Fireball"
  },
  {
    "id": "rain",
    "name": "Rain",
    "group": "Nature",
    "description": "Drive falling drops sideways in the wind.",
    "preset": "Downpour"
  },
  {
    "id": "snow",
    "name": "Snow",
    "group": "Nature",
    "description": "Let flakes drift gently as they fall.",
    "preset": "Snowfall"
  },
  {
    "id": "portal",
    "name": "Magical Portal",
    "group": "Magic",
    "description": "Open a spinning gate of light and sparks.",
    "preset": "Arcane gate"
  },
  {
    "id": "splash",
    "name": "Water Splash",
    "group": "Nature",
    "description": "Throw droplets above expanding ripples.",
    "preset": "Crown splash"
  },
  {
    "id": "waterfall",
    "name": "Waterfall",
    "group": "Nature",
    "description": "Drop streams of water into a cloud of foam.",
    "preset": "Cascade"
  },
  {
    "id": "tornado",
    "name": "Tornado",
    "group": "Nature",
    "description": "Spin a funnel of twisting wind.",
    "preset": "Twister"
  },
  {
    "id": "fireworks",
    "name": "Fireworks",
    "group": "Particles",
    "description": "Launch a rocket and fan out trails of colour.",
    "preset": "Starburst"
  },
  {
    "id": "healing",
    "name": "Magical Healing",
    "group": "Magic",
    "description": "Lift glowing crosses through a green spiral.",
    "preset": "Restore"
  },
  {
    "id": "linear-wipe",
    "name": "Linear Wipe",
    "group": "Transitions",
    "description": "Reveal a surface along a diagonal. Change Angle to turn the leading edge.",
    "preset": "Diagonal reveal"
  },
  {
    "id": "radial-wipe",
    "name": "Radial Wipe",
    "group": "Transitions",
    "description": "Sweep clockwise from the top. Change Angle to choose the starting point.",
    "preset": "Clock sweep"
  },
  {
    "id": "iris-wipe",
    "name": "Iris Wipe",
    "group": "Transitions",
    "description": "Expand an opening from the centre. The shape follows the proportions of your object.",
    "preset": "Open iris"
  },
  {
    "id": "venetian-blinds",
    "name": "Venetian Blinds",
    "group": "Transitions",
    "description": "Open parallel strips across a surface. Set Count for more strips or Angle to rotate them.",
    "preset": "Slatted reveal"
  },
  {
    "id": "block-dissolve",
    "name": "Block Dissolve",
    "group": "Transitions",
    "description": "Break a surface into vanishing tiles. Change Seed to shuffle the order or turn off Reverse to assemble the object.",
    "preset": "Pixel scatter"
  }
];
