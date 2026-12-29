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
        for si, mm in enumerate(list(me.materials)):
            if mm is None:
                me.materials[si] = iris
                n += 1
                print("NONE_SLOT_FIXED", ob.name, si, flush=True)
    print("NONE_SLOTS_FIXED", n, flush=True)
    if iris and iris.use_nodes:
        b = iris.node_tree.nodes["Principled BSDF"]
        if "Specular IOR Level" in b.inputs:
            b.inputs["Specular IOR Level"].default_value = 0.5
            print("IRIS_SPEC_DEFAULT", flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
    bpy.ops.export_scene.gltf(
        filepath=GLB_OUT, export_format="GLB", export_yup=True, export_apply=False,
        export_cameras=False, export_lights=False, export_materials="EXPORT",
        export_image_format="JPEG", export_image_quality=60,
        export_animations=True, export_animation_mode="ACTIONS", export_force_sampling=True)
    print("ROUND12P_DONE", flush=True)


main()
