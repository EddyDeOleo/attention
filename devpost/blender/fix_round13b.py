import bpy
import os
from mathutils import Vector

BLEND_OUT = r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia_upgraded.blend"
OUT_DIR = r"C:\Users\User\StillPoint\devpost\blender"
RIG_DIR = r"C:\Users\User\StillPoint\devpost\blender\downloads\mpfb_rigged"
CHAR_FILES = {
    "Teacher": "Teacher.glb",
    "Cafeteria_Teacher": "CafeTeacher.glb",
    "Cafeteria_Student_S1": "StudentS1.glb",
    "Cafeteria_Student_S2": "StudentS2.glb",
    "Cafeteria_Student_S3": "StudentS3.glb",
}
SEATED_TPL = {
    "Cafeteria_Student_S1": "student_seated_male_rigged.glb",
    "Cafeteria_Student_S2": "student_seated_male_rigged.glb",
    "Cafeteria_Student_S3": "student_seated_female_rigged.glb",
}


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


def capture_template_eat(tpl_file):
    before_objs = set(bpy.context.scene.objects)
    before_acts = set(bpy.data.actions)
    bpy.ops.import_scene.gltf(filepath=os.path.join(RIG_DIR, tpl_file))
    new_objs = [o for o in bpy.context.scene.objects if o not in before_objs]
    tpl_arm = next((o for o in new_objs if o.type == "ARMATURE"), None)
    new_acts = [a for a in bpy.data.actions if a not in before_acts]
    print("TPL_IMPORT", tpl_file, "arm", tpl_arm.name if tpl_arm else None, "acts", [a.name for a in new_acts], flush=True)
    captured = {}
    scene = bpy.context.scene
    f1 = 96
    for f in range(0, f1 + 1, 3):
        scene.frame_set(f)
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        ev = tpl_arm.evaluated_get(dg)
        captured[f] = {pb.name: pb.matrix.copy() for pb in ev.pose.bones}
    result = (captured, new_objs, new_acts)
    return result


def varying_bones(captured):
    frames = sorted(captured.keys())
    f0 = captured[frames[0]]
    var = set()
    for f in frames[1:]:
        for name, m in captured[f].items():
            if (m.translation - f0[name].translation).length > 1e-5 or (m.to_quaternion().rotation_difference(f0[name].to_quaternion())).angle > 1e-4:
                var.add(name)
    return var


def rebuild_from_capture(prefix, captured):
    arm = bpy.data.objects.get(prefix + "_Armature")
    # delete wrong smooth action if present
    old = bpy.data.actions.get(prefix + "_EatSmooth")
    if old:
        nm = old.name
        bpy.data.actions.remove(old)
        print("REMOVED_WRONG_SMOOTH", nm, flush=True)
    # ensure no NLA on placed armature
    if arm.animation_data:
        for tr in list(arm.animation_data.nla_tracks):
            arm.animation_data.nla_tracks.remove(tr)
    new_act = bpy.data.actions.new(name=prefix + "_EatSmooth")
    for s in list(getattr(new_act, "slots", [])):
        try:
            s.name_display = arm.data.name
        except Exception:
            pass
    new_act.use_fake_user = True
    set_action(arm, new_act)
    var = varying_bones(captured)
    for bname in var:
        pb = arm.pose.bones.get(bname)
        if pb and pb.rotation_mode not in ("XYZ", "QUATERNION"):
            pb.rotation_mode = "XYZ"
    scene = bpy.context.scene
    for f in sorted(captured.keys()):
        scene.frame_set(f)
        for bname in var:
            pb = arm.pose.bones.get(bname)
            if pb and bname in captured[f]:
                pb.matrix = captured[f][bname]
        bpy.context.view_layer.update()
        for bname in var:
            pb = arm.pose.bones.get(bname)
            if not pb:
                continue
            mb = pb.matrix_basis
            pb.location = mb.translation
            pb.keyframe_insert(data_path="location")
            if pb.rotation_mode == "QUATERNION":
                pb.rotation_quaternion = mb.to_quaternion()
                pb.keyframe_insert(data_path="rotation_quaternion")
            else:
                pb.rotation_euler = mb.to_quaternion().to_euler(pb.rotation_mode)
                pb.keyframe_insert(data_path="rotation_euler")
            pb.scale = mb.to_scale()
            pb.keyframe_insert(data_path="scale")
    print("EAT_REBUILT2", prefix, "varying", len(var), flush=True)
    return new_act


def diag_render(name, loc, target, frame, lens=45):
    scene = bpy.context.scene
    scene.frame_set(frame)
    cd = bpy.data.cameras.new(name)
    cam = bpy.data.objects.new(name, cd)
    scene.collection.objects.link(cam)
    cam.location = loc
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    cd.lens = lens
    scene.camera = cam
    scene.render.resolution_x = 900
    scene.render.resolution_y = 700
    scene.render.filepath = r"C:\Users\User\StillPoint\devpost\blender\renders\\" + name + ".png"
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam, do_unlink=True)
    bpy.data.cameras.remove(cd)


def family(prefix):
    return [o for o in bpy.context.scene.objects if o.name == prefix or o.name.startswith(prefix + ".")]


def export_selection(path, objs, arm):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        if o:
            o.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.export_scene.gltf(
        filepath=path, export_format="GLB", export_yup=True, export_apply=False,
        export_cameras=False, export_lights=False, export_materials="EXPORT",
        export_image_format="JPEG", export_image_quality=60,
        export_animations=True, export_animation_mode="ACTIONS", export_force_sampling=True,
        use_selection=True)
    print("CHAR_EXPORTED", path, round(os.path.getsize(path) / 1048576, 2), "MB", flush=True)


def main():
    scene = bpy.context.scene
    for prefix, tpl in SEATED_TPL.items():
        captured, tpl_objs, tpl_acts = capture_template_eat(tpl)
        # hand-to-mouth check: hand_r world pos vs head at each captured frame (template space)
        arm_name = prefix + "_Armature"
        # rebuild on placed armature from captured matrices
        rebuild_from_capture(prefix, captured)
        # cleanup template objects and actions
        for o in tpl_objs:
            if o.name in bpy.data.objects:
                bpy.data.objects.remove(o, do_unlink=True)
        for a in tpl_acts:
            if a.name in bpy.data.actions and a.users == 0:
                bpy.data.actions.remove(a)
        print("TPL_CLEANED", prefix, flush=True)
    scene.frame_set(1)
    # diag renders S3 with spoon at several frames
    for fr in (24, 36, 48):
        diag_render("diag13b_s3_eat" + str(fr), (-15.4, -3.1, 1.35), (-15.35, -1.1, 0.95), frame=fr)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
    for prefix, fname in CHAR_FILES.items():
        objs = family(prefix)
        arm = bpy.data.objects.get(prefix + "_Armature")
        spoon = bpy.data.objects.get(prefix + "_Spoon")
        if spoon:
            objs = objs + [spoon]
        export_selection(os.path.join(OUT_DIR, fname), objs, arm)
    print("ROUND13B_DONE", flush=True)


main()
