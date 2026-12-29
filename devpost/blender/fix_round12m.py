import bpy
import os

BLEND_OUT = r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia_upgraded.blend"
GLB_OUT = r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia.glb"


def main():
    n = 0
    for ob in bpy.context.scene.objects:
        if ob.type != "MESH":
            continue
        if not any(m.type == "ARMATURE" for m in ob.modifiers):
            continue
        me = ob.data
        lay = me.color_attributes.get("EyeCol") if hasattr(me, "color_attributes") else None
        if lay:
            me.color_attributes.remove(lay)
            n += 1
            print("EYECOL_REMOVED", ob.name, me.name, flush=True)
    print("EYECOL_REMOVED_COUNT", n, flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
    bpy.ops.export_scene.gltf(
        filepath=GLB_OUT, export_format="GLB", export_yup=True, export_apply=False,
        export_cameras=False, export_lights=False, export_materials="EXPORT",
        export_image_format="JPEG", export_image_quality=60,
        export_animations=True, export_animation_mode="ACTIONS", export_force_sampling=True)
    print("ROUND12M_DONE MB=", round(os.path.getsize(GLB_OUT) / 1048576, 2), flush=True)


main()
