import bpy
import os
from mathutils import Vector, Matrix
import numpy as np

exec(open(r"C:\Users\User\StillPoint\devpost\blender\apply_humans.py").read().split("\ndef main")[0])
exec(open(r"C:\Users\User\StillPoint\devpost\blender\fix_eyes.py").read().split("\ndef main")[0])

BLEND_OUT = r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia_upgraded.blend"
GLB_OUT = r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia.glb"
RIG_DIR = r"C:\Users\User\StillPoint\devpost\blender\downloads\mpfb_rigged"
new_bodies = []


def family(prefix):
    return [o for o in bpy.context.scene.objects if o.name == prefix or o.name.startswith(prefix + ".")]


def eval_bbox(objs):
    dg = bpy.context.evaluated_depsgraph_get()
    mn = Vector((1e9, 1e9, 1e9))
    mx = Vector((-1e9, -1e9, -1e9))
    for o in objs:
        if o.type != "MESH":
            continue
        ev = o.evaluated_get(dg)
        for c in ev.bound_box:
            w = ev.matrix_world @ Vector(c)
            mn = Vector((min(mn.x, w.x), min(mn.y, w.y), min(mn.z, w.z)))
            mx = Vector((max(mx.x, w.x), max(mx.y, w.y), max(mx.z, w.z)))
    return mn, mx


def set_action(arm, act):
    if not arm or not act:
        return
    if not arm.animation_data:
        arm.animation_data_create()
    arm.animation_data.action = act
    slots = list(getattr(act, "slots", []))
    if slots:
        try:
            arm.animation_data.action_slot = slots[0]
        except Exception:
            pass


def place(tpl_objs, tpl_arm, tpl_actions, prefix, loc, yaw_deg, target_h, skin_hex, top_hex, bottom_hex, top_name, bottom_name):
    # template posed height (frame 0 of first action)
    if tpl_actions:
        set_action(tpl_arm, tpl_actions[0])
    bpy.context.scene.frame_set(0)
    bpy.context.view_layer.update()
    tmn, tmx = eval_bbox(tpl_objs)
    th = tmx.z - tmn.z
    s = target_h / th if th > 1e-6 else 1.0
    center = Vector(((tmn.x + tmx.x) / 2, (tmn.y + tmx.y) / 2, tmn.z))
    print("TPL_POSED", prefix, "th", round(th, 3), "scale", round(s, 3), "center", tuple(round(float(v), 2) for v in center), flush=True)
    base = Matrix.Translation(Vector(loc)) @ Matrix.Rotation(np.radians(yaw_deg), 4, "Z") @ Matrix.Diagonal((s, s, s, 1.0))
    arm_copy = None
    if tpl_arm:
        arm_copy = tpl_arm.copy()
        arm_copy.data = tpl_arm.data.copy()
        bpy.context.scene.collection.objects.link(arm_copy)
        arm_copy.name = prefix + "_Armature"
        arm_copy.matrix_world = base @ Matrix.Translation(-center) @ tpl_arm.matrix_world
        # rename data to slot name when unique action slot matches first action
        if tpl_actions:
            slots = list(getattr(tpl_actions[0], "slots", []))
            if slots:
                want = slots[0].name_display
                if not any(d.name == want for d in bpy.data.armatures if d != arm_copy.data):
                    arm_copy.data.name = want
        for act in tpl_actions:
            set_action(arm_copy, act)
        if tpl_actions:
            set_action(arm_copy, tpl_actions[0])
    placed = []
    for o in tpl_objs:
        if o.type != "MESH":
            continue
        c = o.copy()
        bpy.context.scene.collection.objects.link(c)
        c.matrix_world = base @ Matrix.Translation(-center) @ o.matrix_world
        if arm_copy:
            for m in c.modifiers:
                if m.type == "ARMATURE":
                    m.object = arm_copy
        placed.append(c)
    # tint/flatten while template names intact, then rename
    tint_garments(placed, top_hex, bottom_hex, top_name, bottom_name)
    flatten_skin(placed, skin_hex)
    for c in placed:
        src = c.name
        c.name = prefix
        if src.startswith("Human") and not any(k in src for k in ("casualsuit", "shoes", "hair", "ponytail", "short")):
            new_bodies.append(c)
    print("PLACED2", prefix, "parts", len(placed), flush=True)
    return placed


def main():
    specs = [
        ("Teacher", "teacher_rigged.glb", 0.0, "#9C6B43", "#F2EFE9", "#232A36", "Teacher_White", "Teacher_Pants"),
        ("Cafeteria_Teacher", "teacher_rigged.glb", 61.0, "#9C6B43", "#F2EFE9", "#232A36", "Teacher_White", "Teacher_Pants"),
        ("Cafeteria_Student_S1", "student_seated_male_rigged.glb", 90.0, "#7A4B2A", "#73B8D4", "#1B2A4A", "Uniform_Sky", "Uniform_Navy"),
        ("Cafeteria_Student_S2", "student_seated_male_rigged.glb", -90.0, "#8A5A38", "#73B8D4", "#1B2A4A", "Uniform_Sky", "Uniform_Navy"),
        ("Cafeteria_Student_S3", "student_seated_female_rigged.glb", -90.0, "#8A5A38", "#73B8D4", "#1B2A4A", "Uniform_Sky", "Uniform_Navy"),
    ]
    targets = {}
    for prefix, fname, yaw, skin, top, bottom, tn, bn in specs:
        old = family(prefix)
        omn, omx = group_bbox(old)
        targets[prefix] = (Vector(((omn.x + omx.x) / 2, (omn.y + omx.y) / 2, omn.z)), omx.z - omn.z)
        print("TARGET", prefix, tuple(round(float(v), 2) for v in targets[prefix][0]), "h", round(omx.z - omn.z, 2), flush=True)
        arm_old = bpy.data.objects.get(prefix + "_Armature")
        for o in old + ([arm_old] if arm_old else []):
            bpy.data.objects.remove(o, do_unlink=True)
    by_file = {}
    raw_all = []
    for prefix, fname, yaw, skin, top, bottom, tn, bn in specs:
        if fname not in by_file:
            before_actions = set(bpy.data.actions)
            raw = import_gltf(os.path.join(RIG_DIR, fname))
            raw_all.extend(raw)
            tpl = [o for o in raw if not o.name.startswith("Icosphere")]
            tpl_arm = next((o for o in tpl if o.type == "ARMATURE"), None)
            new_actions = [a for a in bpy.data.actions if a not in before_actions]
            by_file[fname] = (tpl, tpl_arm, new_actions)
            print("TPL", fname, "actions", [a.name for a in new_actions], flush=True)
        tpl, tpl_arm, tpl_actions = by_file[fname]
        loc, th_old = targets[prefix]
        # seated target height: posed seated height should match old posed; old bbox was bind-based, use posed ratio via tpl th at place time with target = old_h * (tpl_pos_h/tpl_bind_h) approx: use th_old directly (template posed measured inside place)
        place(tpl, tpl_arm, tpl_actions, prefix, loc, yaw, th_old, skin, top, bottom, tn, bn)
    for o in raw_all:
        if o.name in bpy.data.objects:
            bpy.data.objects.remove(o, do_unlink=True)
    # eyes on new bodies
    eye_mat = make_eye_material()
    for ob in new_bodies:
        try:
            process_body_mesh(ob.data, eye_mat)
            print("EYE2", ob.name, ob.data.name, flush=True)
        except Exception as e:
            print("EYE2_FAIL", ob.name, repr(e), flush=True)
    # iris split for new bodies (append iris slot)
    imat = bpy.data.materials.get("EyeIris_Dark")
    if not imat:
        imat = bpy.data.materials.new("EyeIris_Dark")
        imat.use_nodes = True
        b = imat.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (0.014, 0.005, 0.0025, 1.0)
        b.inputs["Roughness"].default_value = 0.18
    for ob in new_bodies:
        me = ob.data
        lay = me.color_attributes.get("EyeCol")
        if not lay:
            continue
        names = [mm.name if mm else None for mm in me.materials]
        if "EyeIris_Dark" in names:
            continue
        cols = np.empty((len(me.vertices), 4), dtype=np.float32)
        lay.data.foreach_get("color", cols.ravel())
        dark = cols[:, 0] < 0.45
        eye_idx = names.index("EyeMat_Gloss") if "EyeMat_Gloss" in names else None
        me.materials.append(imat)
        iris_idx = len(me.materials) - 1
        changed = 0
        arr = np.empty(len(me.polygons), dtype=np.int32)
        for p in me.polygons:
            arr[p.index] = p.material_index
            if eye_idx is not None and p.material_index == eye_idx and float(dark[list(p.vertices)].mean()) > 0.5:
                arr[p.index] = iris_idx
                changed += 1
        me.polygons.foreach_set("material_index", arr)
        print("IRIS2", ob.name, "polys", changed, flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
    bpy.ops.export_scene.gltf(
        filepath=GLB_OUT, export_format="GLB", export_yup=True, export_apply=False,
        export_cameras=False, export_lights=False, export_materials="EXPORT",
        export_image_format="JPEG", export_image_quality=60,
        export_animations=True, export_animation_mode="ACTIONS", export_force_sampling=True)
    print("ROUND12F_DONE MB=", round(os.path.getsize(GLB_OUT) / 1048576, 2), flush=True)


main()
