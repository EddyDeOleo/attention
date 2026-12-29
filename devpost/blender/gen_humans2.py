import bpy, sys, importlib, os

ASSETS = r"C:\Users\User\StillPoint\devpost\blender\downloads\mpfb\assets"
OUTDIR = r"C:\Users\User\StillPoint\devpost\blender\downloads\mpfb_out"
os.makedirs(OUTDIR, exist_ok=True)

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete()
try:
    bpy.ops.preferences.addon_enable(module="bl_ext.user_default.mpfb")
except Exception as e:
    print("addon enable note", repr(e), flush=True)
try:
    importlib.import_module("bl_ext.user_default.mpfb")
except Exception as e:
    print("mpfb import note", repr(e), flush=True)
base = next((m for m in list(sys.modules) if m.endswith(".mpfb") or m == "mpfb"), None)
if not base:
    raise SystemExit("MPFB not loaded")
HumanService = importlib.import_module(base + ".services.humanservice").HumanService
TargetService = importlib.import_module(base + ".services.targetservice").TargetService
print("MPFB_BASE", base, flush=True)
RACES = ("asian", "caucasian", "african")


def A(*p):
    return os.path.join(ASSETS, *p)


FINGER_RELAX = {
    "index_01_l": (0, 0, -0.1), "index_02_l": (0, 0, -0.2), "index_03_l": (0, 0, -0.35),
    "middle_01_l": (0, 0, -0.1), "middle_02_l": (0, 0, -0.2), "middle_03_l": (0, 0, -0.35),
    "ring_01_l": (0, 0, -0.1), "ring_02_l": (0, 0, -0.2), "ring_03_l": (0, 0, -0.5),
    "pinky_01_l": (0, 0, -0.15), "pinky_02_l": (0, 0, -0.3), "pinky_03_l": (0, 0, -0.6),
    "thumb_01_l": (0, 0, -0.15), "thumb_02_l": (0, 0, -0.25), "thumb_03_l": (0, 0, -0.35),
    "index_01_r": (0, 0, 0.1), "index_02_r": (0, 0, 0.2), "index_03_r": (0, 0, 0.35),
    "middle_01_r": (0, 0, 0.1), "middle_02_r": (0, 0, 0.2), "middle_03_r": (0, 0, 0.35),
    "ring_01_r": (0, 0, 0.1), "ring_02_r": (0, 0, 0.2), "ring_03_r": (0, 0, 0.5),
    "pinky_01_r": (0, 0, 0.15), "pinky_02_r": (0, 0, 0.3), "pinky_03_r": (0, 0, 0.6),
    "thumb_01_r": (0, 0, 0.15), "thumb_02_r": (0, 0, 0.25), "thumb_03_r": (0, 0, 0.35),
}


def make_template(name, race, gender, age, height, skin_rel, garments, hair_rel=None):
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete()
    for a in list(bpy.data.actions):
        bpy.data.actions.remove(a)
    macro = TargetService.get_default_macro_info_dict()
    macro["race"] = {r: 0.0 for r in RACES}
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
        except Exception as e:
            print("MASK_SKIP", md, repr(e), flush=True)
    arm = next((o for o in bpy.data.objects if o.type == "ARMATURE"), None)
    if arm:
        bpy.context.view_layer.objects.active = arm
        bpy.ops.object.mode_set(mode="POSE")
        pb = arm.pose.bones
        # bind pose is A-pose (arms ~45deg out); rotate down to sides (probe-verified)
        if "upperarm_r" in pb:
            pb["upperarm_r"].rotation_mode = "XYZ"
            pb["upperarm_r"].rotation_euler = (0, 0, 0.75)
        if "upperarm_l" in pb:
            pb["upperarm_l"].rotation_mode = "XYZ"
            pb["upperarm_l"].rotation_euler = (0, 0, -0.75)
        for bn in ("lowerarm_r", "lowerarm_l"):
            if bn in pb:
                pb[bn].rotation_mode = "XYZ"
                pb[bn].rotation_euler = (0.10, 0, 0)
        for bn, rot in FINGER_RELAX.items():
            if bn in pb:
                pb[bn].rotation_mode = "XYZ"
                pb[bn].rotation_euler = rot
        bpy.ops.object.mode_set(mode="OBJECT")
    dg = bpy.context.evaluated_depsgraph_get()
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    for o in meshes:
        ev = o.evaluated_get(dg)
        o.data = bpy.data.meshes.new_from_object(ev, depsgraph=dg)
        o.modifiers.clear()
        o.parent = None
        print("BAKED2", o.name, len(o.data.polygons), flush=True)
    for o in list(bpy.data.objects):
        if o.type != "MESH":
            bpy.data.objects.remove(o, do_unlink=True)
    out = os.path.join(OUTDIR, name + ".glb")
    bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", export_yup=True,
                              export_apply=True, export_animations=False)
    print("GEN2_DONE", name, out, flush=True)


make_template("student_male",
              {"african": 0.55, "caucasian": 0.35, "asian": 0.10},
              gender=1.0, age=0.18, height=0.5,
              skin_rel=("skins", "young_african_male", "young_african_male.mhmat"),
              garments=[("clothes", "male_casualsuit01", "male_casualsuit01.mhclo"),
                        ("clothes", "shoes03", "shoes03.mhclo")],
              hair_rel=("hair", "short01", "short01.mhclo"))
make_template("student_female",
              {"african": 0.45, "caucasian": 0.45, "asian": 0.10},
              gender=0.0, age=0.18, height=0.5,
              skin_rel=("skins", "young_african_female", "young_african_female.mhmat"),
              garments=[("clothes", "female_casualsuit01", "female_casualsuit01.mhclo"),
                        ("clothes", "shoes03", "shoes03.mhclo")],
              hair_rel=("hair", "ponytail01", "ponytail01.mhclo"))
make_template("teacher_male",
              {"african": 0.50, "caucasian": 0.40, "asian": 0.10},
              gender=1.0, age=0.55, height=0.8,
              skin_rel=("skins", "young_caucasian_male", "young_caucasian_male.mhmat"),
              garments=[("clothes", "male_casualsuit01", "male_casualsuit01.mhclo"),
                        ("clothes", "shoes03", "shoes03.mhclo")],
              hair_rel=("hair", "short02", "short02.mhclo"))
print("ALL_TEMPLATES2_DONE", flush=True)
