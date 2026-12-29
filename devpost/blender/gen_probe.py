import bpy, sys, importlib, os
from mathutils import Vector

ZIP_PATH = r"C:\Users\User\StillPoint\devpost\blender\downloads\mpfb\mpfb2.zip"
ASSETS = r"C:\Users\User\StillPoint\devpost\blender\downloads\mpfb\assets"
OUTDIR = r"C:\Users\User\StillPoint\devpost\blender\downloads\mpfb_out"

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
    raise SystemExit("MPFB not loaded (run gen_humans first in same config)")
HumanService = importlib.import_module(base + ".services.humanservice").HumanService
TargetService = importlib.import_module(base + ".services.targetservice").TargetService


def A(*p):
    return os.path.join(ASSETS, *p)


macro = TargetService.get_default_macro_info_dict()
macro["race"] = {"asian": 0.1, "caucasian": 0.35, "african": 0.55}
macro["gender"] = 1.0
macro["age"] = 0.18
macro["height"] = 0.5
human = HumanService.create_human(macro_detail_dict=macro)
HumanService.add_builtin_rig(human, "game_engine")
HumanService.add_mhclo_asset(A("clothes", "male_casualsuit01", "male_casualsuit01.mhclo"),
                             human, material_type="GAMEENGINE", subdiv_levels=0,
                             set_up_rigging=True, interpolate_weights=True,
                             import_subrig=False, import_weights=False)
HumanService.add_mhclo_asset(A("hair", "short01", "short01.mhclo"), human,
                             material_type="GAMEENGINE", subdiv_levels=0,
                             set_up_rigging=True, interpolate_weights=True,
                             import_subrig=False, import_weights=False)
if human.data.shape_keys:
    mix = human.shape_key_add(name="_bake", from_mix=True)
    coords = [v.co.copy() for v in mix.data]
    bpy.context.view_layer.objects.active = human
    bpy.ops.object.shape_key_remove(all=True)
    for i, v in enumerate(human.data.vertices):
        v.co = coords[i]
HumanService.set_character_skin(A("skins", "young_african_male", "young_african_male.mhmat"),
                                human, skin_type="GAMEENGINE")
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
print("BONES_SAMPLE", [b.name for b in arm.data.bones if "arm" in b.name][:12], flush=True)
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode="POSE")
pb = arm.pose.bones
for bn in ("upperarm_r", "upperarm_l", "forearm_r", "forearm_l"):
    print("BONE", bn, bn in pb, flush=True)
if "upperarm_r" in pb:
    pb["upperarm_r"].rotation_mode = "XYZ"
    pb["upperarm_r"].rotation_euler = (0, 0, 0.75)
if "upperarm_l" in pb:
    pb["upperarm_l"].rotation_mode = "XYZ"
    pb["upperarm_l"].rotation_euler = (0, 0, -0.75)
for bn in ("forearm_r", "forearm_l"):
    if bn in pb:
        pb[bn].rotation_mode = "XYZ"
        pb[bn].rotation_euler = (0.12, 0, 0)
bpy.ops.object.mode_set(mode="OBJECT")

# render probe: front (from -Y) and side views
scene = bpy.context.scene
sun_data = bpy.data.lights.new("ProbeSun", "SUN")
sun = bpy.data.objects.new("ProbeSun", sun_data)
scene.collection.objects.link(sun)
sun.rotation_euler = (Vector((0.5, -0.4, -1)).to_track_quat("-Z", "Y")).to_euler()
world = bpy.data.worlds.new("ProbeWorld")
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.8, 0.85, 0.9, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 1.2
scene.render.engine = "BLENDER_EEVEE"
scene.render.image_settings.file_format = "PNG"
for label, loc in (("probe_front", (0, -3.2, 0.9)), ("probe_side", (3.2, 0, 0.9))):
    cam_data = bpy.data.cameras.new(label)
    cam = bpy.data.objects.new(label, cam_data)
    scene.collection.objects.link(cam)
    cam.location = loc
    d = Vector((0, 0, 0.85)) - Vector(loc)
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam
    scene.render.resolution_x = 640
    scene.render.resolution_y = 800
    scene.render.filepath = rf"C:\Users\User\StillPoint\devpost\blender\renders\{label}.png"
    bpy.ops.render.render(write_still=True)
    print("PROBE_RENDERED", label, flush=True)
