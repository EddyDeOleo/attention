import bpy
import os

BLEND_OUT = r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia_upgraded.blend"
GLB_OUT = r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia.glb"


def main():
    m = bpy.data.materials.get("EyeIris_Dark")
    if m and m.use_nodes:
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (0.010, 0.004, 0.002, 1.0)
        b.inputs["Roughness"].default_value = 0.30
        if "Specular IOR Level" in b.inputs:
            b.inputs["Specular IOR Level"].default_value = 0.35
        print("IRIS_TUNED", flush=True)
    e = bpy.data.materials.get("EyeMat_Gloss")
    if e and e.use_nodes:
        b = e.node_tree.nodes["Principled BSDF"]
        if "Roughness" in b.inputs:
            b.inputs["Roughness"].default_value = 0.35
        print("EYEMAT_TUNED", flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
    bpy.ops.export_scene.gltf(
        filepath=GLB_OUT, export_format="GLB", export_yup=True, export_apply=False,
        export_cameras=False, export_lights=False, export_materials="EXPORT",
        export_image_format="JPEG", export_image_quality=60,
        export_animations=True, export_animation_mode="ACTIONS", export_force_sampling=True)
    print("ROUND12N_DONE", flush=True)


main()
