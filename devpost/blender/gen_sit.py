import bpy, sys, importlib, os
from mathutils import Vector

ASSETS = r"C:\Users\User\StillPoint\devpost\blender\downloads\mpfb\assets"
OUTDIR = r"C:\Users\User\StillPoint\devpost\blender\downloads\mpfb_out"
os.makedirs(OUTDIR, exist_ok=True)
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
FINGER_RELAX = {}
for side, sgn in (("l", -1), ("r", 1)):
    for fng in ("index", "middle", "ring", "pinky"):
        for seg, amt in (("01", 0.1), ("02", 0.2), ("03", 0.35)):
            FINGER_RELAX[f"{fng}_{seg}_{side}"] = (0, 0, sgn * amt)
    FINGER_RELAX[f"thumb_01_{side}"] = (0, 0, sgn * 0.15)


def A(*p):
    return os.path.join(ASSETS, *p)


macro = TargetService.get_default_macro_info_dict()
macro["race"] = {"asian": 0.1, "caucasian": 0.35, "african": 0.55}
macro["gender"] = 1.0
macro["age"] = 0.18
macro["height"] = 0.5
human = HumanService.create_human(macro_detail_dict=macro)
HumanService.add_builtin_rig(human, "game_engine")
for g in (("clothes", "male_casualsuit01", "male_casualsuit01.mhclo"),
          ("clothes", "shoes03", "shoes03.mhclo")):
    HumanService.add_mhclo_asset(A(*g), human, material_type="GAMEENGINE", subdiv_levels=0,
                                 set_up_rigging=True, interpolate_weights=True,
                                 import_subrig=False, import_weights=False)
try:
    HumanService.add_mhclo_asset(A("hair", "short01", "short01.mhclo"), human,
                                 material_type="GAMEENGINE", subdiv_levels=0,
                                 set_up_rigging=True, interpolate_weights=True,
                                 import_subrig=False, import_weights=False)
except Exception as e:
    print("HAIR_FAIL", repr(e), flush=True)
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
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
print("LEG_BONES", [b.name for b in arm.data.bones if any(k in b.name for k in ("thigh", "calf", "leg", "foot", "hip", "pelvis", "spine"))], flush=True)
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode="POSE")
pb = arm.pose.bones
# arms down (probe-verified), forearms slightly forward onto table
if "upperarm_r" in pb:
    pb["upperarm_r"].rotation_mode = "XYZ"; pb["upperarm_r"].rotation_euler = (0, 0, 0.75)
if "upperarm_l" in pb:
    pb["upperarm_l"].rotation_mode = "XYZ"; pb["upperarm_l"].rotation_euler = (0, 0, -0.75)
for bn in ("lowerarm_r", "lowerarm_l"):
    if bn in pb:
        pb[bn].rotation_mode = "XYZ"; pb[bn].rotation_euler = (-0.85, 0, 0)
for bn, rot in FINGER_RELAX.items():
    if bn in pb:
        pb[bn].rotation_mode = "XYZ"; pb[bn].rotation_euler = rot
# seated legs: thigh flexion + knee bend (signs are the probe guess)
for bn in ("thigh_r", "thigh_l"):
    if bn in pb:
        pb[bn].rotation_mode = "XYZ"; pb[bn].rotation_euler = (-1.5, 0, 0)
for bn in ("calf_r", "calf_l"):
    if bn in pb:
        pb[bn].rotation_mode = "XYZ"; pb[bn].rotation_euler = (1.5, 0, 0)
if "pelvis" in pb:
    pb["pelvis"].location = (0, 0.06, -0.42)
bpy.ops.object.mode_set(mode="OBJECT")

# diagnostic: seat box + render side/front
bpy.ops.mesh.primitive_cube_add(location=(0, 0.1, 0.225))
chair = bpy.context.active_object
chair.name = "DiagChair"
chair.dimensions = (0.44, 0.44, 0.45)
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
chair.data.materials.append(bpy.data.materials.new("DiagChairMat"))
scene = bpy.context.scene
sun_data = bpy.data.lights.new("DiagSun", "SUN")
sun = bpy.data.objects.new("DiagSun", sun_data)
scene.collection.objects.link(sun)
sun.rotation_euler = (Vector((0.5, -0.4, -1)).to_track_quat("-Z", "Y")).to_euler()
world = bpy.data.worlds.new("DiagWorld")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs[0].default_value = (0.8, 0.85, 0.9, 1)
bg.inputs[1].default_value = 1.2
scene.render.engine = "BLENDER_EEVEE"
scene.render.image_settings.file_format = "PNG"
for label, loc in (("sit_diag_side", (2.6, 0, 0.8)), ("sit_diag_front", (0, -2.8, 0.8))):
    cam_data = bpy.data.cameras.new(label)
    cam = bpy.data.objects.new(label, cam_data)
    scene.collection.objects.link(cam)
    cam.location = loc
    d = Vector((0, 0, 0.55)) - Vector(loc)
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam
    scene.render.resolution_x = 640
    scene.render.resolution_y = 800
    scene.render.filepath = rf"C:\Users\User\StillPoint\devpost\blender\renders\{label}.png"
    bpy.ops.render.render(write_still=True)
    print("DIAG_RENDERED", label, flush=True)

dg = bpy.context.evaluated_depsgraph_get()
for o in [x for x in bpy.data.objects if x.type == "MESH" and x.name != "DiagChair"]:
    ev = o.evaluated_get(dg)
    o.data = bpy.data.meshes.new_from_object(ev, depsgraph=dg)
    o.modifiers.clear()
    o.parent = None
    print("SIT_MESH", o.name, len(o.data.polygons), flush=True)
for o in list(bpy.data.objects):
    if o.type != "MESH" or o.name == "DiagChair":
        if o.type != "MESH":
            bpy.data.objects.remove(o, do_unlink=True)
bpy.data.objects.remove(bpy.data.objects["DiagChair"], do_unlink=True)
out = os.path.join(OUTDIR, "student_seated.glb")
bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", export_yup=True,
                          export_apply=True, export_animations=False)
print("SIT_GEN_DONE", out, flush=True)
