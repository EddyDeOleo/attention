import bpy

bpy.ops.export_scene.gltf(
    filepath=r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia_q38.glb",
    export_format="GLB", export_yup=True, export_apply=True,
    export_cameras=False, export_lights=False, export_materials="EXPORT",
    export_image_format="JPEG", export_image_quality=38)
print("Q38_DONE")
