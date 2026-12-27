# Charly in 3D

One rigged model of Charly the bee, with an animation for every pose and the props that belong to them. It looks
drawn: flat paint, uneven brush lines, 12 held drawings a second. No lights, gradients or shadows.

| File | What it is |
|---|---|
| `charly.glb` | the model, for the web and for game engines |
| `charly.blend` | the same model for Blender 5.3, with IK handles |
| `poses/<name>.png` | one still of each animation, transparent, with the cream edge for dark pages |
| `viewer.html` | turn the model, play each animation, show the skeleton |
| `face.svg` | Charly's drawn face; the model's face is made from these paths |

None of this is published: the site ships only `public/`.

## Use the model

An animation has the name of its pose: `wave`, `search`, `hive-ai`. `idle` and `walk` are extra, and `rest` is the
neutral pose with straight arms. Each prop hangs on its own bone and has size zero except in its own animation.

The face has eight shape keys: `BlinkR`, `BlinkL`, `BrowUpR`, `BrowUpL`, `BrowFrown`, `SmileWide`, `Happy` and
`MouthOpen`. `R` and `L` are Charly's own right and left.

The empty bones `SocketHandR`, `SocketHandL`, `SocketHat` and `SocketBack` are places to attach something.

To see it, serve this directory and open the viewer:

```bash
python3 -m http.server -d assets/brand/3d 8000    # then open http://localhost:8000/viewer.html
```

## Animate it in Blender

- Start a new animation from a copy of `rest`. In an empty one every prop appears at full size.
- Bone `Root` has a property `IK`. At 1, the handles `IK_Hand…` and `IK_Foot…` move the limbs, and elbows and
  knees follow. At 0, the animations play.
- Each bone says in `maxBendDegrees` how far it should bend. Blender does not enforce it.
- Keys are held (constant). Make them linear for a smooth motion.

## Change it

Do not edit the files above, except `face.svg`: these scripts write them. Each script names what it needs.

```bash
python3 scripts/build-charly-3d.py        # charly.glb
python3 scripts/check-charly-3d.py        # every limb is one solid; nothing clips in any drawing
python3 scripts/build-charly-blend.py     # charly.blend, compared joint by joint
node scripts/render-charly-poses.mjs      # poses/
```

Keep the head, the face and the wings as they are: the wings are nearly hexagons, with their corners.
