import bpy
import os
from mathutils import Vector, Matrix
import numpy as np

exec(open(r"C:\Users\User\StillPoint\devpost\blender\apply_humans.py").read().split("\ndef main")[0])
exec(open(r"C:\Users\User\StillPoint\devpost\blender\fix_eyes.py").read().split("\ndef main")[0])

BLEND_OUT = r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia_upgraded.blend"
GLB_OUT = r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia.glb"
RIG_DIR = r"C:\Users\User\StillPoint\devpost\blender\downloads\mpfb_rigged"


def family(prefix):
    return [o for o in bpy.context.scene.objects if o.name == prefix or o.name.startswith(prefix + ".")]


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


def reset_seated_actions():
    # remove clones, restore original Eat actions on seated armatures
    for a in list(bpy.data.actions):
        if a.name.startswith("Cafeteria_Student_"):
            nm = a.name
            bpy.data.actions.remove(a)
            print("REMOVED_CLONE", nm, flush=True)
    mapping = {
        "Cafeteria_Student_S1_Armature": "Eat.002",
        "Cafeteria_Student_S2_Armature": "Eat.002",
        "Cafeteria_Student_S3_Armature": "Eat.003",
    }
    for aname, act_name in mapping.items():
        arm = bpy.data.objects.get(aname)
        act = bpy.data.actions.get(act_name)
        if arm and act:
            set_action(arm, act)
            print("RESET_ACTION", aname, act_name, flush=True)


def replace_teachers():
    specs = [
        ("Teacher", 0.0, "#9C6B43", "#F2EFE9", "#232A36", "Teacher_White", "Teacher_Pants"),
        ("Cafeteria_Teacher", 61.0, "#9C6B43", "#F2EFE9", "#232A36", "Teacher_White", "Teacher_Pants"),
    ]
    targets = {}
    for prefix, yaw, skin, top, bottom, tn, bn in specs:
        old = family(prefix)
        omn, omx = group_bbox(old)
        targets[prefix] = (Vector(((omn.x + omx.x) / 2, (omn.y + omx.y) / 2, omn.z)), omx.z - omn.z, yaw, skin, top, bottom, tn, bn)
        arm_old = bpy.data.objects.get(prefix + "_Armature")
        for o in old + ([arm_old] if arm_old else []):
            bpy.data.objects.remove(o, do_unlink=True)
        print("TEACHER_CLEARED", prefix, flush=True)
    before_actions = set(bpy.data.actions)
    raw = import_gltf(os.path.join(RIG_DIR, "teacher_rigged.glb"))
    tpl = [o for o in raw if not o.name.startswith("Icosphere")]
    tpl_arm = next((o for o in tpl if o.type == "ARMATURE"), None)
    tpl_actions = [a for a in bpy.data.actions if a not in before_actions]
    print("TPL_TEACHER_ACTIONS", [a.name for a in tpl_actions], flush=True)
    # posed height at frame0 of first action
    idle = next((a for a in tpl_actions if a.name.startswith("Idle")), tpl_actions[0] if tpl_actions else None)
    if tpl_arm and idle:
        set_action(tpl_arm, idle)
    bpy.context.scene.frame_set(0)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    mn = Vector((1e9, 1e9, 1e9))
    mx = Vector((-1e9, -1e9, -1e9))
    for o in tpl:
        if o.type != "MESH":
            continue
        ev = o.evaluated_get(dg)
        for c in ev.bound_box:
            w = ev.matrix_world @ Vector(c)
            mn = Vector((min(mn.x, w.x), min(mn.y, w.y), min(mn.z, w.z)))
            mx = Vector((max(mx.x, w.x), max(mx.y, w.y), max(mx.z, w.z)))
    th = mx.z - mn.z
    center = Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, mn.z))
    print("TPL_TEACHER_TH", round(th, 3), flush=True)
    new_bodies = []
    for prefix, loc, yaw_deg, skin, top_hex, bottom_hex, tn, bn in [(p, t[0], t[2], t[3], t[4], t[5], t[6], t[7]) for p, t in targets.items()]:
        target_h = targets[prefix][1]
        s = target_h / th if th > 1e-6 else 1.0
        base = Matrix.Translation(loc) @ Matrix.Rotation(np.radians(yaw_deg), 4, "Z") @ Matrix.Diagonal((s, s, s, 1.0))
        arm_copy = tpl_arm.copy()
        arm_copy.data = tpl_arm.data.copy()
        bpy.context.scene.collection.objects.link(arm_copy)
        arm_copy.name = prefix + "_Armature"
        arm_copy.matrix_world = base @ Matrix.Translation(-center) @ tpl_arm.matrix_world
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
        for o in tpl:
            if o.type != "MESH":
                continue
            c = o.copy()
            bpy.context.scene.collection.objects.link(c)
            c.matrix_world = base @ Matrix.Translation(-center) @ o.matrix_world
            for m in c.modifiers:
                if m.type == "ARMATURE":
                    m.object = arm_copy
            placed.append(c)
        tint_garments(placed, top_hex, bottom_hex, tn, bn)
        flatten_skin(placed, skin)
        for c in placed:
            src = c.name
            c.name = prefix
            if src.startswith("Human") and not any(k in src for k in ("casualsuit", "shoes", "hair", "ponytail", "short")):
                new_bodies.append(c)
        print("TEACHER_REPLACED", prefix, "scale", round(s, 3), flush=True)
    for o in raw:
        if o.name in bpy.data.objects:
            bpy.data.objects.remove(o, do_unlink=True)
    # eyes + iris (frac>0.2 rule so pupil centers go dark)
    eye_mat = make_eye_material()
    imat = bpy.data.materials.new("EyeIris_Dark2") if not bpy.data.materials.get("EyeIris_Dark") else bpy.data.materials.get("EyeIris_Dark")
    if not imat.use_nodes:
        imat.use_nodes = True
    b = imat.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.014, 0.005, 0.0025, 1.0)
    b.inputs["Roughness"].default_value = 0.18
    for ob in new_bodies:
        try:
            process_body_mesh(ob.data, eye_mat)
        except Exception as e:
            print("EYE_FAIL", ob.name, repr(e), flush=True)
            continue
        me = ob.data
        lay = me.color_attributes.get("EyeCol")
        if not lay:
            continue
        names = [mm.name if mm else None for mm in me.materials]
        if "EyeIris_Dark" not in names:
            me.materials.append(imat)
        iris_idx = names.index("EyeIris_Dark") if "EyeIris_Dark" in names else len(me.materials) - 1
        eye_idx = names.index("EyeMat_Gloss") if "EyeMat_Gloss" in names else None
        cols = np.empty((len(me.vertices), 4), dtype=np.float32)
        lay.data.foreach_get("color", cols.ravel())
        dark = cols[:, 0] < 0.45
        arr = np.empty(len(me.polygons), dtype=np.int32)
        changed = 0
        for p in me.polygons:
            arr[p.index] = p.material_index
            if eye_idx is not None and p.material_index == eye_idx and float(dark[list(p.vertices)].mean()) > 0.2:
                arr[p.index] = iris_idx
                changed += 1
        me.polygons.foreach_set("material_index", arr)
        print("TEACHER_EYES", ob.name, changed, flush=True)


def main():
    reset_seated_actions()
    replace_teachers()
    bpy.context.scene.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
    bpy.ops.export_scene.gltf(
        filepath=GLB_OUT, export_format="GLB", export_yup=True, export_apply=False,
        export_cameras=False, export_lights=False, export_materials="EXPORT",
        export_image_format="JPEG", export_image_quality=60,
        export_animations=True, export_animation_mode="ACTIONS", export_force_sampling=True)
    print("ROUND12J_DONE MB=", round(os.path.getsize(GLB_OUT) / 1048576, 2), flush=True)


main()
