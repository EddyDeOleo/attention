import bpy, sys, importlib, os

ASSETS = r"C:\Users\User\StillPoint\devpost\blender\downloads\mpfb\assets"
OUT = r"C:\Users\User\StillPoint\devpost\blender\downloads\mpfb_out\child.glb"
os.makedirs(os.path.dirname(OUT), exist_ok=True)
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete()
try:
    bpy.ops.preferences.addon_enable(module="bl_ext.user_default.mpfb")
except Exception as e:
    print("addon note", repr(e), flush=True)
try:
    importlib.import_module("bl_ext.user_default.mpfb")
except Exception as e:
    print("import note", repr(e), flush=True)
base = next((m for m in list(sys.modules) if m.endswith(".mpfb") or m == "mpfb"), None)
if not base:
    raise SystemExit("MPFB not loaded")
HumanService = importlib.import_module(base + ".services.humanservice").HumanService
TargetService = importlib.import_module(base + ".services.targetservice").TargetService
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


def A(*p):
    return os.path.join(ASSETS, *p)


macro = TargetService.get_default_macro_info_dict()
macro["race"] = {"asian": 0.1, "caucasian": 0.4, "african": 0.5}
macro["gender"] = 1.0
macro["age"] = 0.07
macro["height"] = 0.32
macro["muscle"] = 0.35
macro["weight"] = 0.45
human = HumanService.create_human(macro_detail_dict=macro)
HumanService.add_builtin_rig(human, "game_engine")
for g in (("clothes", "male_casualsuit05", "male_casualsuit05.mhclo"),
          ("clothes", "shoes03", "shoes03.mhclo")):
    HumanService.add_mhclo_asset(A(*g), human, material_type="GAMEENGINE", subdiv_levels=0,
                                 set_up_rigging=True, interpolate_weights=True,
                                 import_subrig=False, import_weights=False)
try:
    HumanService.add_mhclo_asset(A("hair", "short03", "short03.mhclo"), human,
                                 material_type="GAMEENGINE", subdiv_levels=0,
                                 set_up_rigging=True, interpolate_weights=True,
                                 import_subrig=False, import_weights=False)
    print("CHILD_HAIR_OK", flush=True)
except Exception as e:
    print("CHILD_HAIR_FAIL", repr(e), flush=True)
if human.data.shape_keys:
    mix = human.shape_key_add(name="_bake", from_mix=True)
    coords = [v.co.copy() for v in mix.data]
    bpy.context.view_layer.objects.active = human
    bpy.ops.object.shape_key_remove(all=True)
    for i, v in enumerate(human.data.vertices):
        v.co = coords[i]
HumanService.set_character_skin(A("skins", "young_african_male", "young_african_male.mhmat"),
                                human, skin_type="GAMEENGINE")
bpy.context.view_layer.objects.active = human
for md in [m.name for m in human.modifiers if m.type == "MASK"]:
    try:
        bpy.ops.object.modifier_apply(modifier=md)
    except Exception:
        pass
arm = next((o for o in bpy.data.objects if o.type == "ARMATURE"), None)
if arm:
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="POSE")
    pb = arm.pose.bones
    if "upperarm_r" in pb:
        pb["upperarm_r"].rotation_mode = "XYZ"; pb["upperarm_r"].rotation_euler = (0, 0, 0.75)
    if "upperarm_l" in pb:
        pb["upperarm_l"].rotation_mode = "XYZ"; pb["upperarm_l"].rotation_euler = (0, 0, -0.75)
    for bn in ("lowerarm_r", "lowerarm_l"):
        if bn in pb:
            pb[bn].rotation_mode = "XYZ"; pb[bn].rotation_euler = (0.10, 0, 0)
    for bn, rot in FINGER_RELAX.items():
        if bn in pb:
            pb[bn].rotation_mode = "XYZ"; pb[bn].rotation_euler = rot
    bpy.ops.object.mode_set(mode="OBJECT")
dg = bpy.context.evaluated_depsgraph_get()
for o in [x for x in bpy.data.objects if x.type == "MESH"]:
    ev = o.evaluated_get(dg)
    o.data = bpy.data.meshes.new_from_object(ev, depsgraph=dg)
    o.modifiers.clear()
    o.parent = None
    print("CHILD_MESH", o.name, len(o.data.polygons), flush=True)
for o in list(bpy.data.objects):
    if o.type != "MESH":
        bpy.data.objects.remove(o, do_unlink=True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format="GLB", export_yup=True,
                          export_apply=True, export_animations=False)
print("CHILD_GEN_DONE", OUT, flush=True)
