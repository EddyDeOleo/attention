"""Swap downloaded .fbx/.glb/.gltf/.obj models into the StillPoint school.

Drop files in this folder (devpost/blender/imports/). Naming hints:
  *bus*            -> TRAE bus slot (scaled to 8.2 m, yellow paint, blue stripe)
  *tree*           -> the 5 planter trees (scaled to ~4.4 m)
  *shrub*/*bush*   -> the 8 planter shrubs (scaled to 0.85 m)
  *teacher*        -> teacher slot (white top, dark pants)
  *student/human/man/woman/boy/girl/person* -> student slots in order
Anything else is ignored (logged). Armatured FBX humans: the Idle clip is
baked to a static mesh. Uniforms are tinted by material-name keywords
(skin/hair/shirt/top/pants/legs); bus body materials (non glass/tire/wheel)
become TRAE yellow.

MIXAMO (manual download, then drop files here):
  1. mixamo.com -> sign in -> Characters: search a name, e.g. "Remy" (young
     man), "Amy" (young woman), "Aj", "Kayla"; teacher: "Gabe" or "Marcus".
  2. Open the character, click Download (top right).
  3. In the download dialog: Format = FBX Binary (.fbx), Pose = pick a
     standing/idle animation (search the Animation panel for "Standing"
     or "Idle") or leave T-Pose, Skin = With Skin. Download.
  4. Repeat for 2-3 characters (this script cycles them across the 7
     student slots, scaled/tinted per slot). Optionally rename one file
     to include "teacher" so it lands in the teacher slot.
  5. Keep each .gltf with its .bin/textures folder together if you ever
     use glTF instead of FBX. Run this script (see header) — unclassified
     files are probe-imported: anything rigged/humanoid-shaped is treated
     as a student character automatically (Mixamo names like Remy.fbx work).

Run:
  blender --background Escuela_Grecia_upgraded.blend \
      --python apply_downloaded_assets.py -- [blend_out] [glb_out]
Defaults: overwrites the opened .blend and Escuela_Grecia.glb beside it.
"""
import bpy
import numpy as np
import os
import sys
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
BLEND_OUT = ARGS[0] if len(ARGS) > 0 else bpy.data.filepath
GLB_OUT = ARGS[1] if len(ARGS) > 1 else os.path.join(
    os.path.dirname(bpy.data.filepath), "Escuela_Grecia.glb")

TREE_SPOTS = [
    ("Tree_0_Crown", (10.55, -16.0, 0.45), 4.3, 20),
    ("Tree_2_Crown", (10.55, 8.0, 0.45), 4.6, 140),
    ("Tree_Comedor_Crown", (-13.0, 16.5, 0.45), 4.4, 260),
    ("Extra_Tree_Kinder_Crown", (17.95, -16.0, 0.45), 4.2, 75),
    ("Extra_Tree_Primaria_Crown", (17.95, 8.0, 0.45), 4.5, 310),
]
SHRUB_SPOTS = [
    ("Planter_Kinder_Front_Shrub_Front", (9.2, -17.35, 0.48)),
    ("Planter_Kinder_Front_Shrub_Back", (11.9, -14.65, 0.48)),
    ("Planter_Kinder_Back_Shrub_Front", (16.6, -17.35, 0.48)),
    ("Planter_Kinder_Back_Shrub_Back", (19.3, -14.65, 0.48)),
    ("Planter_Primaria_Front_Shrub_Front", (9.2, 6.65, 0.48)),
    ("Planter_Primaria_Front_Shrub_Back", (11.9, 9.35, 0.48)),
    ("Planter_Primaria_Back_Shrub_Front", (16.6, 6.65, 0.48)),
    ("Planter_Primaria_Back_Shrub_Back", (19.3, 9.35, 0.48)),
]
STUDENT_SPOTS = [
    ("Student_1", (-4.4, 3.1, 0.0), 1.24), ("Student_2", (-3.3, 3.1, 0.0), 1.30),
    ("Student_3", (-2.2, 3.1, 0.0), 1.19), ("Student_4", (-1.1, 3.1, 0.0), 1.34),
    ("Student_5", (1.1, 3.1, 0.0), 1.26), ("Student_6", (2.2, 3.1, 0.0), 1.21),
    ("Student_7", (3.3, 3.1, 0.0), 1.29),
]
TEACHER_SPOT = ("Teacher", (1.9, 4.7, 0.0), 1.68)
BUS_CENTER = (-4.2, -19.5, 0.0)


def srgb_lin(hexcol):
    h = hexcol.lstrip("#")
    vals = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    return tuple(v ** 2.2 for v in vals)


def flat_mat(name, hexcol, roughness=0.65, metallic=0.0):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*srgb_lin(hexcol), 1.0)
    b.inputs["Roughness"].default_value = roughness
    b.inputs["Metallic"].default_value = metallic
    return m


def group_bbox(objs):
    mins = Vector((1e9, 1e9, 1e9)); maxs = Vector((-1e9, -1e9, -1e9))
    for o in objs:
        if o.type != "MESH":
            continue
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            mins = Vector((min(mins.x, w.x), min(mins.y, w.y), min(mins.z, w.z)))
            maxs = Vector((max(maxs.x, w.x), max(maxs.y, w.y), max(maxs.z, w.z)))
    return mins, maxs


def place_group(template_objs, name_prefix, loc, yaw_deg, target_h, extra_rot_z=0.0):
    mins, maxs = group_bbox(template_objs)
    h0 = maxs.z - mins.z
    s = target_h / h0 if h0 > 1e-6 else 1.0
    center = Vector(((mins.x + maxs.x) / 2, (mins.y + maxs.y) / 2, mins.z))
    base = Matrix.Translation(Vector(loc)) @ Matrix.Rotation(
        np.radians(yaw_deg + extra_rot_z), 4, "Z") @ Matrix.Diagonal((s, s, s, 1.0))
    out = []
    for o in template_objs:
        if o.type != "MESH":
            continue
        c = o.copy()
        bpy.context.scene.collection.objects.link(c)
        c.name = name_prefix
        c.matrix_world = base @ Matrix.Translation(-center) @ o.matrix_world
        out.append(c)
    return out


def import_any(path):
    before = set(bpy.context.scene.objects)
    ext = os.path.splitext(path)[1].lower()
    if ext in (".glb", ".gltf"):
        bpy.ops.import_scene.gltf(filepath=path)
    elif ext == ".fbx":
        bpy.ops.import_scene.fbx(filepath=path)
    elif ext == ".obj":
        bpy.ops.wm.obj_import(filepath=path)
    else:
        return []
    return [o for o in bpy.context.scene.objects if o not in before]


def bake_idle(objs):
    """If an armature with an Idle clip is present, bake that pose to static."""
    arm = next((o for o in objs if o.type == "ARMATURE"), None)
    meshes = [o for o in objs if o.type == "MESH"]
    if arm is not None and arm.animation_data:
        idle = next((a for a in bpy.data.actions if "idle" in a.name.lower()), None)
        if idle is not None:
            arm.animation_data.action = idle
            try:
                fr = idle.frame_range
                bpy.context.scene.frame_set(int((fr[0] + fr[1]) / 2))
            except Exception:
                pass
    if arm is None:
        return meshes
    dg = bpy.context.evaluated_depsgraph_get()
    for o in meshes:
        ev = o.evaluated_get(dg)
        o.data = bpy.data.meshes.new_from_object(ev, depsgraph=dg)
        o.modifiers.clear()
        o.parent = None
        bpy.ops.object.select_all(action="DESELECT")
        o.select_set(True)
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        o.select_set(False)
    for o in objs:
        if o.type != "MESH" and o.name in bpy.data.objects:
            bpy.data.objects.remove(o, do_unlink=True)
    for a in list(bpy.data.actions):
        bpy.data.actions.remove(a)
    return meshes


def decimate_over(objs, limit=60000):
    for o in objs:
        if o.type != "MESH":
            continue
        n = len(o.data.polygons)
        if n > limit:
            mod = o.modifiers.new("Decimate", "DECIMATE")
            mod.decimate_type = "COLLAPSE"; mod.ratio = limit / n
            mod.use_collapse_triangulate = True
            bpy.ops.object.select_all(action="DESELECT")
            o.select_set(True); bpy.context.view_layer.objects.active = o
            bpy.ops.object.modifier_apply(modifier=mod.name)
            o.select_set(False)


def tint_uniform(objs, shirt_hex, pants_hex):
    shirt = flat_mat("DL_UniformTop", shirt_hex, 0.7)
    pants = flat_mat("DL_UniformBottom", pants_hex, 0.75)
    hairm = flat_mat("DL_Hair", "#241A12", 0.8)
    skinm = flat_mat("DL_Skin", "#8D5A3B", 0.55)
    rules = (("shirt", shirt), ("top", shirt), ("pant", pants), ("legs", pants),
             ("hair", hairm), ("skin", skinm))
    for o in objs:
        if o.type != "MESH":
            continue
        o.data = o.data.copy()
        for i, slot in enumerate(list(o.data.materials)):
            if not slot:
                continue
            for key, mat in rules:
                if key in slot.name.lower():
                    o.data.materials[i] = mat
                    break


def tint_bus(objs):
    yellow = flat_mat("DL_BusYellow", "#F5C400", 0.3, metallic=0.15)
    keep = ("glass", "window", "tire", "tyre", "wheel", "rim", "light", "trim")
    for o in objs:
        if o.type != "MESH":
            continue
        o.data = o.data.copy()
        for i, slot in enumerate(list(o.data.materials)):
            if not slot:
                continue
            if not any(k in slot.name.lower() for k in keep):
                o.data.materials[i] = yellow
    # blue side stripes matching the shipped scene
    stripe = flat_mat("DL_BusStripe", "#17508F", 0.35, metallic=0.15)
    for sy in (-1.24, 1.24):
        bpy.ops.mesh.primitive_cube_add(location=(BUS_CENTER[0], BUS_CENTER[1] + sy, 1.25))
        s = bpy.context.active_object
        s.name = "Bus_TRAE_Stripe"
        s.dimensions = (7.4, 0.04, 0.32)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        s.data.materials.append(stripe)


def delete_matching(pred):
    for o in [o for o in bpy.context.scene.objects if pred(o.name)]:
        bpy.data.objects.remove(o, do_unlink=True)


def main():
    files = []
    for root, _dirs, names in os.walk(HERE):
        for n in names:
            if os.path.splitext(n)[1].lower() in (".glb", ".gltf", ".fbx", ".obj"):
                files.append(os.path.join(root, n))
    files.sort()
    print("IMPORTS_FOUND", files, flush=True)
    if not files:
        print("IMPORTS_EMPTY nothing to do (drop .fbx/.glb files in this folder)", flush=True)
        return
    by_kind = {"bus": [], "tree": [], "shrub": [], "teacher": [], "student": []}
    unknown = []
    for f in files:
        ln = f.lower()
        if "bus" in ln or "coach" in ln:
            by_kind["bus"].append(f)
        elif "teacher" in ln:
            by_kind["teacher"].append(f)
        elif "shrub" in ln or "bush" in ln:
            by_kind["shrub"].append(f)
        elif "tree" in ln:
            by_kind["tree"].append(f)
        elif any(k in ln for k in ("student", "human", "person", "man", "woman", "boy", "girl")):
            by_kind["student"].append(f)
        else:
            unknown.append(f)
    # probe-import unclassified files (e.g. Mixamo "Remy.fbx"): rigged or
    # humanoid-proportioned meshes are treated as student characters
    for f in unknown:
        objs = import_any(f)
        meshes = [o for o in objs if o.type == "MESH"]
        is_person = any(o.type == "ARMATURE" for o in objs)
        if not is_person and meshes:
            mn, mx = group_bbox(meshes)
            h = mx.z - mn.z
            wd = max(mx.x - mn.x, mx.y - mn.y)
            is_person = h > 1e-6 and h > 2.2 * wd
        for o in objs:
            if o.name in bpy.data.objects:
                bpy.data.objects.remove(o, do_unlink=True)
        if is_person:
            by_kind["student"].append(f)
            print("IMPORTS_HEURISTIC_PERSON", f, flush=True)
        else:
            print("IMPORTS_SKIP unclassified", f, flush=True)
    print("IMPORTS_CLASSIFIED", {k: len(v) for k, v in by_kind.items()}, flush=True)

    if by_kind["tree"]:
        delete_matching(lambda n: n.startswith(
            ("Tree_0_Crown", "Tree_2_Crown", "Tree_Comedor_Crown",
             "Extra_Tree_Kinder_Crown", "Extra_Tree_Primaria_Crown")))
        template = bake_idle(import_any(by_kind["tree"][0]))
        decimate_over(template)
        for cname, loc, height, yaw in TREE_SPOTS:
            place_group(template, cname, loc, yaw, height)
        for o in template:
            if o.name in bpy.data.objects:
                bpy.data.objects.remove(o, do_unlink=True)
        print("IMPORTS_TREES_DONE", flush=True)

    if by_kind["shrub"]:
        delete_matching(lambda n: "_Shrub_" in n)
        template = bake_idle(import_any(by_kind["shrub"][0]))
        decimate_over(template)
        for i, (sname, loc) in enumerate(SHRUB_SPOTS):
            place_group(template, sname, loc, [10, 95, 180, 265, 40, 130, 220, 310][i], 0.85)
        for o in template:
            if o.name in bpy.data.objects:
                bpy.data.objects.remove(o, do_unlink=True)
        print("IMPORTS_SHRUBS_DONE", flush=True)

    if by_kind["bus"]:
        delete_matching(lambda n: n.startswith("Bus_"))
        template = bake_idle(import_any(by_kind["bus"][0]))
        tint_bus(template)
        mins, maxs = group_bbox(template)
        dims = maxs - mins
        long_axis_y = dims.y > dims.x
        length = max(dims.x, dims.y)
        s_h = 3.11 / dims.z if dims.z > 1e-6 else 1.0
        s_l = 8.2 / length if length > 1e-6 else 1.0
        place_group(template, "Bus_TRAE", BUS_CENTER, 0, 3.11,
                    extra_rot_z=90.0 if long_axis_y else 0.0)
        for o in template:
            if o.name in bpy.data.objects:
                bpy.data.objects.remove(o, do_unlink=True)
        print("IMPORTS_BUS_DONE scale_h=", round(s_h, 2), "scale_l=", round(s_l, 2), flush=True)

    # prefer character files over animation-only variants when both present
    anim_keys = ("idle", "standing", "walk", "run", "sit", "tpose", "t-pose", "jump", "dance")
    non_anim = [f for f in by_kind["student"]
                if not any(k in os.path.basename(f).lower() for k in anim_keys)]
    student_files = non_anim if non_anim else list(by_kind["student"])
    if student_files or by_kind["teacher"]:
        delete_matching(lambda n: n.startswith("Student_") or n == "Teacher")
        used = 0
        for sname, loc, height in STUDENT_SPOTS:
            objs = bake_idle(import_any(student_files[used % len(student_files)]))
            tint_uniform(objs, "#7FB2DD", "#1E2E52")
            place_group(objs, sname, loc, 180.0, height)
            for o in objs:
                if o.name in bpy.data.objects:
                    bpy.data.objects.remove(o, do_unlink=True)
            used += 1
            print("IMPORTS_STUDENT_PLACED", sname,
                  student_files[(used - 1) % len(student_files)], flush=True)
        if by_kind["teacher"]:
            objs = bake_idle(import_any(by_kind["teacher"][0]))
            tint_uniform(objs, "#F0EDE6", "#333A42")
            place_group(objs, TEACHER_SPOT[0], TEACHER_SPOT[1], 0.0, TEACHER_SPOT[2])
            for o in objs:
                if o.name in bpy.data.objects:
                    bpy.data.objects.remove(o, do_unlink=True)
            print("IMPORTS_TEACHER_DONE", flush=True)

    for img in list(bpy.data.images):
        if max(img.size) > 1024 and img.name != "Render Result":
            s = 1024 / max(img.size)
            img.scale(max(1, int(img.size[0] * s)), max(1, int(img.size[1] * s)))
    for m in list(bpy.data.materials):
        if m.users == 0:
            bpy.data.materials.remove(m)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
    bpy.ops.export_scene.gltf(
        filepath=GLB_OUT, export_format="GLB", export_yup=True,
        export_apply=True, export_cameras=False, export_lights=False,
        export_materials="EXPORT", export_image_format="JPEG",
        export_image_quality=60)
    print("IMPORTS_APPLY_DONE", BLEND_OUT, GLB_OUT, flush=True)


main()


