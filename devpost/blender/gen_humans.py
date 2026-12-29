"""Generate realistic MakeHuman (MPFB2) templates headless, static bake.
Run: BLENDER_USER_CONFIG=<ws>/blender_user_config blender --background --factory-startup
     --python gen_humans.py -- <mpfb2.zip> <assets_root> <outdir>
Based on the public example workflow (vsim make-human.py): create_human with
macro overrides, game_engine rig, GAMEENGINE clothes/skin, bake shape keys,
bake evaluated pose (relaxed fingers), export static GLB per template."""
import bpy, sys, importlib, os

argv = sys.argv[sys.argv.index("--") + 1:]
ZIP_PATH, ASSETS, OUTDIR = argv[0], argv[1], argv[2]
os.makedirs(OUTDIR, exist_ok=True)

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete()
try:
    bpy.ops.extensions.package_install_files(filepath=ZIP_PATH, enable_on_install=True, repo="user_default")
except Exception as e:
    print("install note:", repr(e))
base = next((m for m in list(sys.modules) if m.endswith(".mpfb") or m == "mpfb"), None)
if not base:
    raise SystemExit("MPFB not loaded")
HumanService = importlib.import_module(base + ".services.humanservice").HumanService
TargetService = importlib.import_module(base + ".services.targetservice").TargetService
print("MPFB_BASE", base, flush=True)
RACES = ("asian", "caucasian", "african")


def A(*parts):
    return os.path.join(ASSETS, *parts)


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
    print("MACRO", name, macro, flush=True)
    human = HumanService.create_human(macro_detail_dict=macro)
    HumanService.add_builtin_rig(human, "game_engine")
    for g in garments:
        HumanService.add_mhclo_asset(A(*g), human, material_type="GAMEENGINE", subdiv_levels=0,
                                     set_up_rigging=True, interpolate_weights=True,
                                     import_subrig=False, import_weights=False)
        print("CLOTHES", g, flush=True)
    if hair_rel:
        try:
            HumanService.add_mhclo_asset(A(*hair_rel), human, material_type="GAMEENGINE",
                                         subdiv_levels=0, set_up_rigging=True,
                                         interpolate_weights=True, import_subrig=False,
                                         import_weights=False)
            print("HAIR_OK", hair_rel, flush=True)
        except Exception as e:
            print("HAIR_FAIL", hair_rel, repr(e), flush=True)
    if human.data.shape_keys:
        mix = human.shape_key_add(name="_bake", from_mix=True)
        coords = [v.co.copy() for v in mix.data]
        bpy.context.view_layer.objects.active = human
        bpy.ops.object.shape_key_remove(all=True)
        for i, v in enumerate(human.data.vertices):
            v.co = coords[i]
        print("BAKED_KEYS", len(coords), flush=True)
    HumanService.set_character_skin(A(*skin_rel), human, skin_type="GAMEENGINE")
    print("SKIN_OK", skin_rel, flush=True)
    # apply mask modifiers (hide body under clothes)
    bpy.context.view_layer.objects.active = human
    for md in [m.name for m in human.modifiers if m.type == "MASK"]:
        try:
            bpy.ops.object.modifier_apply(modifier=md)
        except Exception as e:
            print("MASK_SKIP", md, repr(e), flush=True)
    # relax fingers in pose, then bake evaluated static meshes
    arm = next((o for o in bpy.data.objects if o.type == "ARMATURE"), None)
    if arm:
        bpy.context.view_layer.objects.active = arm
        bpy.ops.object.mode_set(mode="POSE")
        pb = arm.pose.bones
        curl = {"01": -0.25, "02": -0.55, "03": -0.45}
        for side in ("l", "r"):
            for fng in ("index", "middle", "ring", "pinky"):
                for seg, amt in curl.items():
                    bn = f"{fng}_{seg}_{side}"
                    if bn in pb:
                        pb[bn].rotation_mode = "XYZ"
                        pb[bn].rotation_euler = (0, 0, amt)
        bpy.ops.object.mode_set(mode="OBJECT")
    else:
        print("NO_ARMATURE", flush=True)
    dg = bpy.context.evaluated_depsgraph_get()
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    for o in meshes:
        ev = o.evaluated_get(dg)
        o.data = bpy.data.meshes.new_from_object(ev, depsgraph=dg)
        o.modifiers.clear()
        o.parent = None
        print("BAKED_MESH", o.name, "polys=", len(o.data.polygons),
              "mats=", [m.name if m else None for m in o.data.materials], flush=True)
    for o in list(bpy.data.objects):
        if o.type != "MESH":
            bpy.data.objects.remove(o, do_unlink=True)
    out = os.path.join(OUTDIR, name + ".glb")
    bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", export_yup=True,
                              export_apply=True, export_animations=False)
    print("GEN_DONE", name, out, flush=True)


make_template("student_male",
              {"african": 0.55, "caucasian": 0.35, "asian": 0.10},
              gender=1.0, age=0.18, height=0.5,
              skin_rel=("skins", "young_african_male", "young_african_male.mhmat"),
              garments=[("clothes", "male_casualsuit05", "male_casualsuit05.mhclo"),
                        ("clothes", "shoes03", "shoes03.mhclo")],
              hair_rel=("hair", "short01", "short01.mhclo"))
make_template("student_female",
              {"african": 0.45, "caucasian": 0.45, "asian": 0.10},
              gender=0.0, age=0.18, height=0.5,
              skin_rel=("skins", "young_african_female", "young_african_female.mhmat"),
              garments=[("clothes", "female_casualsuit02", "female_casualsuit02.mhclo"),
                        ("clothes", "shoes03", "shoes03.mhclo")],
              hair_rel=("hair", "ponytail01", "ponytail01.mhclo"))
make_template("teacher_male",
              {"african": 0.50, "caucasian": 0.40, "asian": 0.10},
              gender=1.0, age=0.55, height=0.8,
              skin_rel=("skins", "young_caucasian_male", "young_caucasian_male.mhmat"),
              garments=[("clothes", "male_casualsuit01", "male_casualsuit01.mhclo"),
                        ("clothes", "shoes03", "shoes03.mhclo")],
              hair_rel=("hair", "short02", "short02.mhclo"))
print("ALL_TEMPLATES_DONE", flush=True)
