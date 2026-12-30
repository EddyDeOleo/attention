import bpy
import os
from mathutils import Vector, Quaternion

BLEND_OUT = r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia_upgraded.blend"
OUT_DIR = r"C:\Users\User\StillPoint\devpost\blender"
SEATED_FILES = {
    "Cafeteria_Student_S1": "StudentS1.glb",
    "Cafeteria_Student_S2": "StudentS2.glb",
    "Cafeteria_Student_S3": "StudentS3.glb",
}
UA_PEAK = 1.2
LA_PEAK_AXIS = (0, 1, 0)
LA_PEAK = -0.3


def smoothstep(a, b, x):
    t = min(max((x - a) / (b - a), 0.0), 1.0)
    return t * t * (3 - 2 * t)


def envelope(f):
    return smoothstep(12, 30, f) * (1.0 - smoothstep(42, 66, f))


def apply_delta(prefix):
    arm = bpy.data.objects[prefix + "_Armature"]
    pb_ua = arm.pose.bones["upperarm_r"]
    pb_la = arm.pose.bones["lowerarm_r"]
    scene = bpy.context.scene
    for f in range(0, 97, 2):
        scene.frame_set(f)
        bpy.context.view_layer.update()
        e = envelope(f)
        if e > 0.001:
            pb_ua.rotation_quaternion = Quaternion((1, 0, 0), UA_PEAK * e) @ pb_ua.rotation_quaternion
            pb_la.rotation_quaternion = Quaternion(LA_PEAK_AXIS, LA_PEAK * e) @ pb_la.rotation_quaternion
        pb_ua.keyframe_insert(data_path="rotation_quaternion")
        pb_la.keyframe_insert(data_path="rotation_quaternion")
    scene.frame_set(1)
    print("EAT_DELTA_APPLIED", prefix, flush=True)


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
    for prefix in SEATED_FILES:
        apply_delta(prefix)
    diag_render("diag13c_s3_eat36", (-15.4, -3.1, 1.35), (-15.35, -1.1, 0.95), frame=36)
    diag_render("diag13c_s3_eat24", (-15.4, -3.1, 1.35), (-15.35, -1.1, 0.95), frame=24)
    # S2 (male, south table) side diag
    diag_render("diag13c_s2_eat36", (-10.9, -1.6, 1.35), (-10.75, 0.3, 0.95), frame=36)
    bpy.context.scene.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
    for prefix, fname in SEATED_FILES.items():
        objs = family(prefix)
        arm = bpy.data.objects.get(prefix + "_Armature")
        spoon = bpy.data.objects.get(prefix + "_Spoon")
        if spoon:
            objs = objs + [spoon]
        export_selection(os.path.join(OUT_DIR, fname), objs, arm)
    print("ROUND13C_DONE", flush=True)


main()
