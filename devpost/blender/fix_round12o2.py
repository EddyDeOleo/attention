import bpy
import os

BLEND_OUT = r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia_upgraded.blend"
GLB_OUT = r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia.glb"


def main():
    iris = bpy.data.materials.get("EyeIris_Dark")
    n = 0
    for ob in bpy.context.scene.objects:
        if ob.type != "MESH":
            continue
        me = ob.data
        names = [mm.name if mm else None for mm in me.materials]
        if "EyeMat_Gloss" not in names:
            continue
        eye_idx = names.index("EyeMat_Gloss")
        if "EyeIris_Dark" not in names:
            me.materials.append(iris)
            names = [mm.name if mm else None for mm in me.materials]
        iris_idx = names.index("EyeIris_Dark")
        changed = 0
        for p in me.polygons:
            if p.material_index == eye_idx:
                p.material_index = iris_idx
                changed += 1
        if changed:
            n += 1
            print("EYE_STATIC_DARK", ob.name, changed, flush=True)
    print("EYE_STATIC_DARK_MESHES", n, flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
    bpy.ops.export_scene.gltf(
        filepath=GLB_OUT, export_format="GLB", export_yup=True, export_apply=False,
        export_cameras=False, export_lights=False, export_materials="EXPORT",
        export_image_format="JPEG", export_image_quality=60,
        export_animations=True, export_animation_mode="ACTIONS", export_force_sampling=True)
    print("ROUND12O2_DONE", flush=True)


main()
