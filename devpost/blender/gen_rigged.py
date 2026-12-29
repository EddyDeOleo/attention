import bpy, importlib, os, sys
from mathutils import Vector

ASSETS = r"C:\Users\User\StillPoint\devpost\blender\downloads\mpfb\assets"
OUTDIR = r"C:\Users\User\StillPoint\devpost\blender\downloads\mpfb_rigged"
os.makedirs(OUTDIR, exist_ok=True)
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete()
try:
    bpy.ops.preferences.addon_enable(module="bl_ext.user_default.mpfb")
except Exception as e:
    print("addon note", repr(e), flush=True)
base = next((m for m in list(sys.modules) if m.endswith(".mpfb") or m == "mpfb"), None)
if not base:
    raise SystemExit("MPFB not loaded")
HumanService = importlib.import_module(base + ".services.humanservice").HumanService
TargetService = importlib.import_module(base + ".services.targetservice").TargetService


def A(*p):
    return os.path.join(ASSETS, *p)


FINGER_RELAX = {}
for side, sgn in (("l", -1), ("r", 1)):
    for fng in ("index", "middle", "ring", "pinky"):
        for seg, amt in (("01", 0.1), ("02", 0.2), ("03", 0.35)):
            FINGER_RELAX[f"{fng}_{seg}_{side}"] = (0, 0, sgn * amt)
    FINGER_RELAX[f"thumb_01_{side}"] = (0, 0, sgn * 0.15)


def build_human(race, gender, age, height, skin_rel, garments, hair_rel):
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete()
    for a in list(bpy.data.actions):
        bpy.data.actions.remove(a)
    macro = TargetService.get_default_macro_info_dict()
    macro["race"] = {"asian": 0.10, "caucasian": 0.35, "african": 0.55}
    macro["race"].update(race)
    tot = sum(macro["race"].values()) or 1.0
    for r in macro["race"]:
        macro["race"][r] /= tot
    macro["gender"] = gender
    macro["age"] = age
    macro["height"] = height
    human = HumanService.create_human(macro_detail_dict=macro)
    HumanService.add_builtin_rig(human, "game_engine")
    for g in garments:
        HumanService.add_mhclo_asset(A(*g), human, material_type="GAMEENGINE", subdiv_levels=0,
                                     set_up_rigging=True, interpolate_weights=True,
                                     import_subrig=False, import_weights=False)
    if hair_rel:
        try:
            HumanService.add_mhclo_asset(A(*hair_rel), human, material_type="GAMEENGINE",
                                         subdiv_levels=0, set_up_rigging=True,
                                         interpolate_weights=True, import_subrig=False,
                                         import_weights=False)
        except Exception as e:
            print("HAIR_FAIL", hair_rel, repr(e), flush=True)
    if human.data.shape_keys:
        mix = human.shape_key_add(name="_bake", from_mix=True)
        coords = [v.co.copy() for v in mix.data]
        bpy.context.view_layer.objects.active = human
        bpy.ops.object.shape_key_remove(all=True)
        for i, v in enumerate(human.data.vertices):
            v.co = coords[i]
    HumanService.set_character_skin(A(*skin_rel), human, skin_type="GAMEENGINE")
    bpy.context.view_layer.objects.active = human
    for md in [m.name for m in human.modifiers if m.type == "MASK"]:
        try:
            bpy.ops.object.modifier_apply(modifier=md)
        except Exception:
            pass
    arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    return arm


def set_rot(pb, name, rot):
    if name in pb:
        pb[name].rotation_mode = "XYZ"
        pb[name].rotation_euler = rot


def key_action(arm, action_name, frames):
    """frames: list of (frame_no, {bone: rot_euler}, {bone: location})"""
    act = bpy.data.actions.new(action_name)
    arm.animation_data_create()
    arm.animation_data.action = act
    pb = arm.pose.bones
    for frame_no, rots, locs in frames:
        bpy.context.scene.frame_set(frame_no)
        for bn, rot in rots.items():
            set_rot(pb, bn, rot)
            if bn in pb:
                pb[bn].keyframe_insert("rotation_euler", frame=frame_no)
        for bn, loc in (locs or {}).items():
            if bn in pb:
                pb[bn].location = loc
                pb[bn].keyframe_insert("location", frame=frame_no)
    return act


def finger_base():
    return dict(FINGER_RELAX)


def teacher_actions(arm):
    base = {
        "upperarm_r": (0, 0, 0.75), "upperarm_l": (0, 0, -0.75),
        "lowerarm_r": (-0.85, 0, 0), "lowerarm_l": (-0.85, 0, 0),
        "spine_01": (0, 0, 0), "spine_03": (0, 0, 0), "head": (0, 0, 0), "neck_01": (0, 0, 0),
    }
    base.update(finger_base())
    idle = []
    for f, sx, hx in ((0, 0.0, 0.0), (48, 0.025, 0.015), (96, 0.0, 0.0)):
        r = dict(base)
        r["spine_01"] = (sx, 0, 0)
        r["head"] = (hx, 0, 0)
        idle.append((f, r, {"pelvis": (0, 0, 0.004 * (1 if f == 48 else 0))}))
    talk = []
    talk_keys = [
        (0, (0.0, 0.0, 0.75), -0.85, 0.0, 0.0),
        (18, (0.0, 0.0, 0.45), 0.9, 0.07, 0.05),
        (36, (0.0, 0.0, 0.55), 0.3, -0.03, -0.02),
        (54, (0.0, 0.0, 0.40), 1.15, 0.06, 0.07),
        (72, (0.0, 0.0, 0.75), -0.85, 0.0, 0.0),
    ]
    for f, ua_r, la_r, hx, sy in talk_keys:
        r = dict(base)
        r["upperarm_r"] = ua_r
        r["lowerarm_r"] = (la_r, 0, 0)
        r["head"] = (hx, 0, 0)
        r["spine_03"] = (0, sy, 0)
        talk.append((f, r, {}))
    key_action(arm, "Idle", idle)
    key_action(arm, "Talk", talk)


def seated_base():
    base = {
        "upperarm_r": (0, 0, 0.75), "upperarm_l": (0, 0, -0.75),
        "lowerarm_r": (-0.85, 0, 0), "lowerarm_l": (-0.85, 0, 0),
        "thigh_r": (-1.5, 0, 0), "thigh_l": (-1.5, 0, 0),
        "calf_r": (1.5, 0, 0), "calf_l": (1.5, 0, 0),
        "spine_01": (0, 0, 0), "spine_02": (0, 0, 0), "head": (0, 0, 0),
    }
    base.update(finger_base())
    return base


def eat_action(arm):
    base = seated_base()
    pelvis_loc = {"pelvis": (0, 0.06, -0.42)}
    keys = [
        (0, -0.85, 0.0, 0.0, 0.0, 0.75),
        (14, -0.05, 0.18, 0.06, 0.04, 0.70),
        (30, 1.6, 0.24, 0.09, 0.06, 0.75),
        (42, 1.5, 0.22, 0.08, 0.06, 0.75),
        (58, -0.3, 0.05, 0.02, 0.01, 0.75),
        (96, -0.85, 0.0, 0.0, 0.0, 0.75),
    ]
    frames = []
    for f, la_r, hx, sx, sy, ua_z in keys:
        r = dict(base)
        r["lowerarm_r"] = (la_r, 0, 0)
        r["upperarm_r"] = (0, 0, ua_z)
        r["head"] = (hx, 0, 0)
        r["spine_02"] = (sx, 0, 0)
        r["spine_01"] = (sy, 0, 0)
        frames.append((f, r, dict(pelvis_loc)))
    key_action(arm, "Eat", frames)


def diag_frame(arm, frame_no, label, loc, target):
    bpy.context.scene.frame_set(frame_no)
    scene = bpy.context.scene
    cd = bpy.data.cameras.new(label)
    cam = bpy.data.objects.new(label, cd)
    scene.collection.objects.link(cam)
    cam.location = loc
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    cd.lens = 40
    sun_data = bpy.data.lights.new(label + "Sun", "SUN")
    sun = bpy.data.objects.new(label + "Sun", sun_data)
    scene.collection.objects.link(sun)
    sun.rotation_euler = (Vector((0.5, -0.4, -1)).to_track_quat("-Z", "Y")).to_euler()
    world = bpy.data.worlds.new(label + "World")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.8, 0.85, 0.9, 1)
    bg.inputs[1].default_value = 1.2
    scene.camera = cam
    scene.render.resolution_x = 640
    scene.render.resolution_y = 800
    scene.render.filepath = rf"C:\Users\User\StillPoint\devpost\blender\renders\{label}.png"
    bpy.ops.render.render(write_still=True)
    print("DIAG_DONE", label, flush=True)
    bpy.data.objects.remove(cam, do_unlink=True)
    bpy.data.cameras.remove(cd)


def export_template(name, arm):
    out = os.path.join(OUTDIR, name + ".glb")
    bpy.ops.export_scene.gltf(
        filepath=out, export_format="GLB", export_yup=True, export_apply=False,
        export_animations=True, export_animation_mode="ACTIONS",
        export_force_sampling=True, export_frame_range=False)
    print("RIGGED_DONE", name, out, os.path.getsize(out), flush=True)


# --- teacher ---
arm = build_human({"african": 0.50, "caucasian": 0.40, "asian": 0.10}, 1.0, 0.55, 0.8,
                  ("skins", "young_caucasian_male", "young_caucasian_male.mhmat"),
                  [("clothes", "male_casualsuit01", "male_casualsuit01.mhclo"),
                   ("clothes", "shoes03", "shoes03.mhclo")],
                  ("hair", "short02", "short02.mhclo"))
teacher_actions(arm)
diag_frame(arm, 18, "rig2_talk_f18", (0, -2.8, 1.2), (0, 0, 1.2))
export_template("teacher_rigged", arm)

# --- seated male (gen_sit params) ---
arm = build_human({"african": 0.55, "caucasian": 0.35, "asian": 0.10}, 1.0, 0.18, 0.5,
                  ("skins", "young_african_male", "young_african_male.mhmat"),
                  [("clothes", "male_casualsuit01", "male_casualsuit01.mhclo"),
                   ("clothes", "shoes03", "shoes03.mhclo")],
                  ("hair", "short01", "short01.mhclo"))
eat_action(arm)
diag_frame(arm, 30, "rig2_eat_f30", (2.6, 0, 0.8), (0, 0, 0.55))
export_template("student_seated_male_rigged", arm)

# --- seated female ---
arm = build_human({"african": 0.45, "caucasian": 0.45, "asian": 0.10}, 0.0, 0.18, 0.5,
                  ("skins", "young_african_female", "young_african_female.mhmat"),
                  [("clothes", "female_casualsuit02", "female_casualsuit02.mhclo"),
                   ("clothes", "shoes03", "shoes03.mhclo")],
                  ("hair", "ponytail01", "ponytail01.mhclo"))
eat_action(arm)
export_template("student_seated_female_rigged", arm)
print("ALL_RIGGED_DONE", flush=True)
