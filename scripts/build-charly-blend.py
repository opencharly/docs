#!/usr/bin/env python3
"""Makes assets/brand/3d/charly.blend from charly.glb, and checks it.

    pip install bpy          # Blender 5.3 as a Python module; plus what build-charly-3d.py needs
    python3 scripts/build-charly-blend.py [out.blend]

It imports the rig, adds IK handles for hands and feet, and moves the props to a collection of their own. The bone
Root has a property IK: 0 plays the animations, 1 gives the hands and feet to the handles. The check compares every
joint with the generator, on several drawings of every animation. Exit code 1 if one is elsewhere."""
import importlib.util, math, sys
sys.dont_write_bytecode = True
from pathlib import Path
import bpy
from mathutils import Vector
HOME = Path(__file__).resolve().parent.parent/'assets/brand/3d'; OUT = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else HOME/'charly.blend'
bpy.ops.wm.read_factory_settings(use_empty=False)
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
bpy.context.scene.render.fps = 24             # before import, so clip timing is right
bpy.ops.import_scene.gltf(filepath=str(HOME/'charly.glb'), bone_heuristic='FORTUNE')
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); arm.name = arm.data.name = 'CharlyRig'
sc = bpy.context.scene; bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode='EDIT'); eb = arm.data.edit_bones; H = {b.name: b.head.copy() for b in eb}
CH = {'Foot': ('Leg', 'Shin', 'Foot', Vector((0, -.6, 0))), 'Hand': ('Arm', 'Forearm', 'Hand', Vector((0, .6, -.1)))}   # Blender space: -Y is forward
for k, (a, b, c, off) in CH.items():
    for s in 'RL':
        for nm, p in ((f'IK_{k}{s}', H[c+s]), (f'Pole_{k}{s}', H[b+s]+off)):
            e = eb.new(nm); e.head = p; e.tail = p+Vector((0, 0, .12)); e.use_deform = False; e.parent = eb['Root']
bpy.ops.object.mode_set(mode='POSE'); pb = arm.pose.bones; pb['Root']['IK'] = 0.; pb['Root'].id_properties_ui('IK').update(min=0, max=1, description='0 = animation clips, 1 = IK handles')
for k, (a, b, c, _) in CH.items():
    for s in 'RL':
        con = pb[b+s].constraints.new('IK'); con.target = con.pole_target = arm; con.subtarget = f'IK_{k}{s}'; con.pole_subtarget = f'Pole_{k}{s}'; con.chain_count = 2; con.use_stretch = False
        d = con.driver_add('influence').driver; d.type = 'AVERAGE'; v = d.variables.new(); v.targets[0].id = arm; v.targets[0].data_path = 'pose.bones["Root"]["IK"]'
        for n in (f'IK_{k}{s}', f'Pole_{k}{s}'): pb[n].color.palette = 'THEME01' if s == 'R' else 'THEME04'
# pole angles: pick, per limb, the angle that leaves the rest pose unchanged
act = bpy.data.actions['idle']
if arm.animation_data:
    arm.animation_data.action = None
    for t in arm.animation_data.nla_tracks: t.mute = True
for b in pb: b.matrix_basis.identity()
def at(n): return (arm.matrix_world@pb[n].matrix).translation.copy()
bpy.context.view_layer.update(); rest = {b.name: at(b.name) for b in pb}; pb['Root']['IK'] = 1.; arm.update_tag()
for k, (a, b, c, _) in CH.items():
    for s in 'RL':
        con = pb[b+s].constraints[0]
        def err(x): con.pole_angle = math.radians(x); bpy.context.view_layer.update(); return (at(b+s)-rest[b+s]).length+(at(c+s)-rest[c+s]).length
        x = min(range(-180, 180, 5), key=err); step = 2.5
        while step > .01: x = min((x-step, x, x+step), key=err); step /= 2
        err(x)
pb['Root']['IK'] = 0.; arm.update_tag()
if arm.animation_data:
    arm.animation_data.action = act
    arm.animation_data.action_slot = next(x for x in bpy.data.actions['idle'].slots if x.target_id_type in ('OBJECT', 'UNSPECIFIED'))
pc = arm.data.collections.new('Props'); [pc.assign(arm.data.bones[n.name]) for n in pb if n.name[:4] == 'Prop']; pc.is_visible = False
pm = bpy.data.collections.new('Props'); sc.collection.children.link(pm)
for o in [o for o in bpy.data.objects if o.type == 'MESH' and 'Prop'+o.name in pb]:
    for c_ in list(o.users_collection): c_.objects.unlink(o)
    pm.objects.link(o)
col = arm.data.collections.new('IK handles'); [col.assign(arm.data.bones[n.name]) for n in pb if n.name[:3] == 'IK_' or n.name[:5] == 'Pole_']
next(o for o in bpy.data.objects if o.type == 'MESH' and o.data.shape_keys).name = 'CharlyFace'
bpy.ops.object.mode_set(mode='OBJECT'); arm.show_in_front = True; arm.data.display_type = 'OCTAHEDRAL'
for scr in bpy.data.screens:
    for ar in scr.areas:
        for sp in ar.spaces:
            if sp.type == 'VIEW_3D': sp.shading.type = 'MATERIAL'; sp.shading.show_backface_culling = True
sc.view_settings.view_transform = 'Standard'     # keep the brand colours exact
sc.frame_start, sc.frame_end = 0, 95; sc.frame_set(0)
bpy.context.preferences.filepaths.save_version = 0     # no .blend1 beside it
bpy.ops.wm.save_as_mainfile(filepath=str(OUT), compress=True)

# --- check: the clips in Blender against the generator's own joints
spec = importlib.util.spec_from_file_location('build', Path(__file__).with_name('build-charly-3d.py')); build = importlib.util.module_from_spec(spec); spec.loader.exec_module(build)
ad = arm.animation_data; worst = (0., ''); n = 0
for name, fn, dur, keys in build.CLIPS:
    act = bpy.data.actions[name]; ad.action = act; ad.action_slot = next(x for x in act.slots if x.target_id_type == 'OBJECT')
    for k in {0, keys//3, 2*keys//3}:
        P, W = fn(k/keys), {}; sc.frame_set(2*k); n += 1
        for j, p, x in build.J:
            if j[:4] == 'Prop': continue
            R = P.get(j, build.I); t = x-(build.POS[p] if p else 0)+P.get(j+'T', 0); W[j] = (R, t) if p is None else (W[p][0]*R, W[p][0].apply(t)+W[p][1])
            if j[:7] == 'Antenna' and '-Antenna'+j[-1] in P: continue          # folded away under a hat
            x, y, z = W[j][1]; worst = max(worst, ((at(j)-Vector((x, -z, y))).length, f'{name} {j}'))
ok = worst[0] < .001 and len(bpy.data.actions) == len(build.CLIPS)
print(f'{len(bpy.data.actions)} animations, {n} drawings compared, largest joint difference {worst[0]:.5f} ({worst[1]}):', 'ok' if ok else 'WRONG'); sys.exit(not ok)
