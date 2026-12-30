import bpy
import os

OUT_DIR = r"C:\Users\User\StillPoint\devpost\blender"
CHAR_FILES = {
    "Teacher": "Teacher.glb",
    "Cafeteria_Teacher": "CafeTeacher.glb",
    "Cafeteria_Student_S1": "StudentS1.glb",
    "Cafeteria_Student_S2": "StudentS2.glb",
    "Cafeteria_Student_S3": "StudentS3.glb",
}


def family(prefix):
    return [o for o in bpy.context.scene.objects if o.name == prefix or o.name.startswith(prefix + ".")]


def export_selection(path, objs, arm):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        if o:
            o.select_set(True)
    if arm:
        arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.export_scene.gltf(
        filepath=path, export_format="GLB", export_yup=True, export_apply=False,
        export_cameras=False, export_lights=False, export_materials="EXPORT",
        export_image_format="JPEG", export_image_quality=60,
        export_animations=True, export_animation_mode="ACTIONS", export_force_sampling=True,
        use_selection=True)
    print("CHAR_EXPORTED", path, round(os.path.getsize(path) / 1048576, 2), "MB", flush=True)


def main():
    for prefix, fname in CHAR_FILES.items():
        objs = family(prefix)
        arm = bpy.data.objects.get(prefix + "_Armature")
        spoon = bpy.data.objects.get(prefix + "_Spoon")
        if spoon:
            objs = objs + [spoon]
        print("EXPORT_SEL", prefix, "objs", [o.name for o in objs], "arm", arm.name if arm else None, flush=True)
        export_selection(os.path.join(OUT_DIR, fname), objs, arm)
    print("ROUND13E_DONE", flush=True)


main()
