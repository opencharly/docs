# Charly in 3D

One model of Charly the bee with a skeleton inside, an animation for every pose of the brand, and the props that
belong to them. It looks drawn: flat paint, uneven brush lines, 12 pictures a second, each held until the next. No
lights, gradients or shadows.

| File | What it is |
|---|---|
| `charly.glb` | the model, for a web page or a game engine |
| `charly.blend` | the same model for Blender 5.3 |
| `poses/<name>.png` | a still of each animation except `rest`, transparent, with a cream edge for dark pages |
| `viewer.html` | a page that turns the model, plays each animation and shows the skeleton |

None of this is published: the site ships only `public/`.

## Use the model

**Animations.** The names are the file names in `poses/`, and `rest`, a neutral stand with the arms out. `search` is
Charly with the magnifier. `idle`, `walk` and `rest` are the three that show no pose of the brand.

**Props.** Each prop hangs on its own bone. Every animation shrinks the props it does not use to size zero.

**Face.** Eight shape keys change it: `BlinkR`, `BlinkL`, `BrowUpR`, `BrowUpL`, `BrowFrown`, `SmileWide`, `Happy` and
`MouthOpen`. `R` and `L` are Charly's own right and left, here and in every bone name.

**Your own objects.** Make them children of the bones `SocketHandR`, `SocketHandL`, `SocketHat` or `SocketBack`.
In `charly.glb`, one unit is about half of Charly's height, Y is up and Charly faces +Z. `cook`, `graduate` and
`hardhat` show a hat of their own.

**See it.** From the root of the repository, with internet access (the viewer loads three.js from a CDN):

```bash
python3 -m http.server -b 127.0.0.1 -d assets/brand/3d 8000    # then open http://127.0.0.1:8000/viewer.html
```

## Make an animation in Blender

1. Open `charly.blend` and save it under another name: `scripts/build-charly-blend.py` overwrites `charly.blend`.
2. Select the object `CharlyRig`. In the Action Editor, choose the action `rest`, duplicate it and rename the copy.
   Turn on its *Fake User* (the shield), or Blender drops the copy when you save while another action is chosen. Do not
   start from an empty action: nothing shrinks the props there.
3. The face plays its own part of an action. Select the object `CharlyFace`, switch the Action Editor to *Shape Key*
   and choose the same copy there.
4. In Pose Mode, select the bone `Root` and set its custom property `IK` from 0 to 1. Set it, do not key it. Four
   handles now lead the hands and feet: the bones `IK_HandL`, `IK_HandR`, `IK_FootL` and `IK_FootR`.
5. Move a handle and key its location, once at the start and once where it should arrive. The elbow or knee follows. To
   turn an elbow or knee, move the matching handle `Pole_HandL`, `Pole_HandR`, `Pole_FootL` or `Pole_FootR`.
6. Set the scene's end frame to the end of your animation and play it, with `IK` still at 1.
7. Save the file. To export, with `IK` still at 1: *File > Export > glTF 2.0*, *Animation mode: Active Actions*, under a
   name of its own, never `charly.glb`. The export holds this one animation, written into the bones, and works without
   the handles. It is named `Animation`; *Merged Animation Name* in the export options changes that.

To play a supplied animation, set `IK` to 0, then choose its action on `CharlyRig` and on `CharlyFace`, and
set the scene's end frame to the last frame of the action. While `IK` is 1, the handles hold the hands and feet in
place. The scene runs at 24 frames a second.

Most bones of the body have a property `maxBendDegrees`: how far the bone should bend. Blender does not enforce it. The
supplied animations have constant keys, which hold each picture. Linear keys move smoothly.

An animation that belongs in `charly.glb` is a function in `scripts/build-charly-3d.py`, beside the others.

## Change the model

Scripts write `charly.glb`, `charly.blend` and `poses/`: an edit in one of these is lost. `viewer.html` and this
page are edited by hand.

- **The face** is the one of the flat drawings. Draw it in `scripts/trace-brand.py`, where `BROWS`, `OPEN`, `NOSE` and
  `SMILE` hold its shapes, and run that script as its first lines say, with its own packages. It puts the face on every
  flat figure, and `scripts/check-brand.mjs` checks them. Then run the four scripts below: the first takes the face from
  `public/brand/head.svg`. Keep the parts in number and order, because it finds each one by its place: two brows, the
  right eye (white, pupil, lid), the left eye (the same three), the nose, the corner of the smile, the smile. A new
  smile changes `SmileWide` with it. The open mouth of `MouthOpen` is drawn in `build-charly-3d.py`, so compare the two
  after a new smile.
- **The rest of the model:** edit `scripts/build-charly-3d.py`.

Install once, then run all four from the root of the repository, in this order:

```bash
pip install numpy scipy scikit-image shapely mapbox_earcut svgpathtools bpy
npm ci && npm i --no-save three@0.170.0 playwright-core@1

python3 scripts/build-charly-3d.py        # writes charly.glb
python3 scripts/check-charly-3d.py        # 2 to 5 minutes; fails if a limb is not one solid, or if parts clip
python3 scripts/build-charly-blend.py     # writes charly.blend and compares its joints with the build script
CHROME=/usr/bin/google-chrome node scripts/render-charly-poses.mjs      # writes poses/; CHROME is your Chrome
```

`charly.glb` comes out the same every time. `poses/` does too with the same Chrome; another one draws the edges a little
differently. `charly.blend` never does, even without a change.

The head, the face and the nearly hexagonal wings are what makes this Charly. Change them only when the brand's own
drawings change.
