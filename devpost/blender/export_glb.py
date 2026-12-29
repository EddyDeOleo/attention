import bpy

bpy.ops.export_scene.gltf(
    filepath=r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia.glb",
    export_format="GLB",
    export_yup=True,
    export_apply=True,
    export_cameras=False,
    export_lights=False,
    export_materials="EXPORT",
    export_image_format="JPEG",
    export_image_quality=85,
)
print("GLB_JPEG_DONE")
