import bpy
import os

BLEND_OUT = r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia_upgraded.blend"
GLB_OUT = r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia.glb"
RIG_DIR = r"C:\Users\User\StillPoint\devpost\blender\downloads\mpfb_rigged"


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


def clone_for(arm, src, clone_name):
    act = src.copy()
    act.name = clone_name
    act.use_fake_user = True
    slots = list(getattr(act, "slots", []))
    for s in slots:
        try:
            s.name_display = arm.data.name
        except Exception as e:
            print("SLOT_RENAME_FAIL", clone_name, repr(e), flush=True)
    print("CLONED_TALK", clone_name, "from", src.name, "slots", [s.name_display for s in slots], flush=True)
    return act


def main():
    before = set(bpy.data.actions)
    raw = []
    bpy.ops.import_scene.gltf(filepath=os.path.join(RIG_DIR, "teacher_rigged.glb"))
    raw = [o for o in bpy.context.scene.objects if o.name.startswith("Human") or o.name.startswith("Icosphere")]
    src_idle = bpy.data.actions.get("Idle")
    src_talk = bpy.data.actions.get("Talk")
    print("SRC", src_idle.name if src_idle else None, src_talk.name if src_talk else None, flush=True)
    for arm_name, idle_name, talk_name in (
        ("Teacher_Armature", "Teacher_Idle2", "Teacher_Talk2"),
        ("Cafeteria_Teacher_Armature", "CafeTeacher_Idle2", "CafeTeacher_Talk2"),
    ):
        arm = bpy.data.objects.get(arm_name)
        if not arm or not src_idle or not src_talk:
            print("SKIP", arm_name, flush=True)
            continue
        idle_c = clone_for(arm, src_idle, idle_name)
        talk_c = clone_for(arm, src_talk, talk_name)
        set_action(arm, idle_c)
        # NLA strip for Talk so NLA_TRACKS/ACTIONS exporters both see it
        if not arm.animation_data.nla_tracks:
            arm.animation_data.nla_tracks.new()
        track = arm.animation_data.nla_tracks.new()
        track.name = talk_name
        strip = track.strips.new(talk_name, 0, talk_c)
        strip.frame_start = 0
        print("NLA_STRIP", arm_name, talk_name, flush=True)
    for o in raw:
        if o.name in bpy.data.objects:
            bpy.data.objects.remove(o, do_unlink=True)
    for a in (src_idle, src_talk):
        if a and a.users == 0:
            nm = a.name
            bpy.data.actions.remove(a)
            print("REMOVED_SRC", nm, flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
    bpy.ops.export_scene.gltf(
        filepath=GLB_OUT, export_format="GLB", export_yup=True, export_apply=False,
        export_cameras=False, export_lights=False, export_materials="EXPORT",
        export_image_format="JPEG", export_image_quality=60,
        export_animations=True, export_animation_mode="ACTIONS", export_force_sampling=True)
    print("ROUND12L_DONE MB=", round(os.path.getsize(GLB_OUT) / 1048576, 2), flush=True)


main()
