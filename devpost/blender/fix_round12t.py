import bpy
import os

OUT_DIR = r"C:\Users\User\StillPoint\devpost\blender"
NORIG_BLEND = r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia_norig.blend"
CHARS = [
    ("Teacher", "Teacher.glb"),
    ("Cafeteria_Teacher", "CafeTeacher.glb"),
    ("Cafeteria_Student_S1", "StudentS1.glb"),
    ("Cafeteria_Student_S2", "StudentS2.glb"),
    ("Cafeteria_Student_S3", "StudentS3.glb"),
]


def family(prefix):
    return [o for o in bpy.context.scene.objects if o.name == prefix or o.name.startswith(prefix + ".")]


def export_glb(path, use_selection=False):
    bpy.ops.export_scene.gltf(
        filepath=path, export_format="GLB", export_yup=True, export_apply=False,
        export_cameras=False, export_lights=False, export_materials="EXPORT",
        export_image_format="JPEG", export_image_quality=60,
        export_animations=True, export_animation_mode="ACTIONS", export_force_sampling=True,
        use_selection=use_selection)
    print("EXPORTED", path, round(os.path.getsize(path) / 1048576, 2), "MB", flush=True)


def main():
    for prefix, fname in CHARS:
        objs = family(prefix)
        arm = bpy.data.objects.get(prefix + "_Armature")
        bpy.ops.object.select_all(action="DESELECT")
        for o in objs + ([arm] if arm else []):
            o.select_set(True)
        bpy.context.view_layer.objects.active = arm
        export_glb(os.path.join(OUT_DIR, fname), use_selection=True)
        print("CHAR_DONE", prefix, flush=True)
    # remove rigged families + actions, save copy as norig main blend
    for prefix, _ in CHARS:
        arm = bpy.data.objects.get(prefix + "_Armature")
        for o in family(prefix) + ([arm] if arm else []):
            bpy.data.objects.remove(o, do_unlink=True)
    for a in list(bpy.data.actions):
        if a.name.startswith(("Teacher_", "CafeTeacher_", "S1_Eat", "S2_Eat", "S3_Eat", "Idle", "Talk", "Eat")):
            nm = a.name
            bpy.data.actions.remove(a)
            print("ACTION_REMOVED", nm, flush=True)
    bpy.ops.object.select_all(action="DESELECT")
    bpy.ops.wm.save_as_mainfile(filepath=NORIG_BLEND)
    export_glb(os.path.join(OUT_DIR, "Escuela_Grecia_norig.glb"), use_selection=False)
    print("ROUND12T_DONE", flush=True)


main()
