import bpy
import os
from mathutils import Vector

BLEND_OUT = r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia_upgraded.blend"
GLB_OUT = r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia.glb"


def box(name, loc, dims, mat=None):
    bpy.ops.mesh.primitive_cube_add(location=loc)
    o = bpy.context.active_object
    o.name = name
    o.dimensions = dims
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if mat:
        o.data.materials.append(mat)
    return o


def main():
    old = bpy.data.objects.get("Comedor_Base")
    mat = old.data.materials[0] if old and old.data.materials else bpy.data.materials.get("Paint_Ochre_PBR")
    print("BASE_MAT", mat.name if mat else None, flush=True)
    if old:
        bpy.data.objects.remove(old, do_unlink=True)
    parts = [
        box("BaseW", (-19.85, 0, 0.475), (0.35, 16.1, 0.95)),
        box("BaseE", (-6.15, 0, 0.475), (0.35, 16.1, 0.95)),
        box("BaseN1", (-16.95, 7.85, 0.475), (6.2, 0.35, 0.95)),
        box("BaseN2", (-9.05, 7.85, 0.475), (6.2, 0.35, 0.95)),
        box("BaseS1", (-16.95, -7.85, 0.475), (6.2, 0.35, 0.95)),
        box("BaseS2", (-9.05, -7.85, 0.475), (6.2, 0.35, 0.95)),
    ]
    bpy.ops.object.select_all(action="DESELECT")
    for p in parts:
        p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    base = bpy.context.active_object
    base.name = "Comedor_Base"
    if mat:
        base.data.materials.clear()
        base.data.materials.append(mat)
    print("BASE_HOLLOWED", flush=True)

    ci = bpy.data.objects.get("Camera_ComedorInterior")
    ci.location = (-18.4, -6.2, 2.4)
    d = Vector((-10.5, 2.5, 0.5)) - Vector(ci.location)
    ci.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    ci.data.lens = 26
    ce = bpy.data.objects.get("Camera_Comedor")
    ce.location = (2.5, 0, 1.6)
    d = Vector((-9.0, 0, 0.8)) - Vector(ce.location)
    ce.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    ce.data.lens = 32
    print("CAMERAS_R7", flush=True)

    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
    bpy.ops.export_scene.gltf(
        filepath=GLB_OUT, export_format="GLB", export_yup=True,
        export_apply=True, export_cameras=False, export_lights=False,
        export_materials="EXPORT", export_image_format="JPEG",
        export_image_quality=60)
    print("ROUND7_DONE MB=", round(os.path.getsize(GLB_OUT) / 1048576, 2), flush=True)


main()
