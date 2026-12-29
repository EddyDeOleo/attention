import bpy
import os

BLEND_OUT = r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia_upgraded.blend"
GLB_OUT = r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia.glb"

n = 0
for o in bpy.context.scene.objects:
    if o.name == "Teacher" or o.name.startswith("Teacher."):
        print("SHIFT2", o.name, "y", round(float(o.location.y), 3), "->", round(float(o.location.y) - 8.0, 3), flush=True)
        o.location.y -= 8.0
        n += 1
print("TEACHER_SHIFTED", n, flush=True)
bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
bpy.ops.export_scene.gltf(
    filepath=GLB_OUT, export_format="GLB", export_yup=True,
    export_apply=True, export_cameras=False, export_lights=False,
    export_materials="EXPORT", export_image_format="JPEG",
    export_image_quality=85)
print("POLE2_EXPORTED MB=", round(os.path.getsize(GLB_OUT) / 1048576, 2), flush=True)
