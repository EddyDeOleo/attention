import bpy
import os

BLEND_OUT = r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia_upgraded.blend"
GLB_OUT = r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia.glb"
# armature object name -> list of (source action name, clone name)
PLAN = {
    "Teacher_Armature": [("Idle", "Teacher_Idle"), ("Talk", "Teacher_Talk")],
    "Cafeteria_Teacher_Armature": [("Idle", "CafeTeacher_Idle"), ("Talk", "CafeTeacher_Talk")],
    "Cafeteria_Student_S1_Armature": [("Eat.002", "S1_Eat")],
    "Cafeteria_Student_S2_Armature": [("Eat.002", "S2_Eat")],
    "Cafeteria_Student_S3_Armature": [("Eat.003", "S3_Eat")],
}


def find_action(name):
    a = bpy.data.actions.get(name)
    if a:
        return a
    # fall back: unique action whose name starts with the base name
    base = name.split(".")[0]
    cands = [x for x in bpy.data.actions if x.name.startswith(base)]
    return cands[0] if len(cands) == 1 else None


def clone_for(arm, src, clone_name):
    act = src.copy()
    act.name = clone_name
    slots = list(getattr(act, "slots", []))
    for s in slots:
        try:
            s.name_display = arm.data.name
        except Exception as e:
            print("SLOT_RENAME_FAIL", clone_name, repr(e), flush=True)
    print("CLONED", clone_name, "from", src.name, "slot->data", arm.data.name, "slots", len(slots), flush=True)
    return act


def set_action(arm, act):
    if not arm.animation_data:
        arm.animation_data_create()
    arm.animation_data.action = act
    slots = list(getattr(act, "slots", []))
    if slots:
        try:
            arm.animation_data.action_slot = slots[0]
        except Exception:
            pass


def main():
    clones = {}
    for arm_name, jobs in PLAN.items():
        arm = bpy.data.objects.get(arm_name)
        if not arm:
            print("ARM_MISSING", arm_name, flush=True)
            continue
        made = []
        for src_name, clone_name in jobs:
            src = find_action(src_name)
            if not src:
                print("SRC_MISSING", src_name, flush=True)
                continue
            made.append((clone_name, clone_for(arm, src, clone_name)))
        # primary action = first job's clone
        if made:
            set_action(arm, made[0][1])
            clones[arm_name] = made
    # remove originals now unreferenced by clones' sources (keep clones)
    keep = set()
    for made in clones.values():
        for _, act in made:
            keep.add(act.name)
    for a in list(bpy.data.actions):
        if a.name not in keep and (a.name.startswith("Idle") or a.name.startswith("Talk") or a.name.startswith("Eat")):
            nm = a.name
            bpy.data.actions.remove(a)
            print("REMOVED_ORIG", nm, flush=True)
    # verify evaluation: posed bbox via verts at frame 30 for S3 teacher talk at 18
    bpy.context.scene.frame_set(30)
    bpy.context.view_layer.update()
    arm = bpy.data.objects.get("Cafeteria_Student_S3_Armature")
    if arm:
        pb = arm.pose.bones.get("thigh_r")
        print("VERIFY_S3_THIGH_F30", tuple(round(float(v), 3) for v in pb.rotation_euler) if pb else None, flush=True)
    bpy.context.scene.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
    bpy.ops.export_scene.gltf(
        filepath=GLB_OUT, export_format="GLB", export_yup=True, export_apply=False,
        export_cameras=False, export_lights=False, export_materials="EXPORT",
        export_image_format="JPEG", export_image_quality=60,
        export_animations=True, export_animation_mode="ACTIONS", export_force_sampling=True)
    print("ROUND12K_DONE MB=", round(os.path.getsize(GLB_OUT) / 1048576, 2), flush=True)


main()
