import bpy
import os
from mathutils import Vector

BLEND_OUT = r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia_upgraded.blend"
GLB_OUT = r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia.glb"


def set_y_dims(o, new_y):
    d = o.dimensions
    o.dimensions = (d.x, new_y, d.z)
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)


def main():
    # --- ground furniture on floor top z=0.05 ---
    floor = bpy.data.objects.get("Comedor_Floor")
    floor.location.z = 0.02  # top at 0.05
    for o in bpy.context.scene.objects:
        if o.name.startswith("Cafeteria_Table"):
            o.location.z = 0.04  # leg bottoms (local min 0.01) rest at 0.05
        elif o.name.startswith("Cafeteria_Chair"):
            o.location.z = 0.05  # leg bottoms (local min 0.0) rest at 0.05
    for nm, dz in (("Cafeteria_DemoTray", -0.02), ("Cafeteria_DemoBowl", -0.02), ("Cafeteria_DemoCup", -0.02)):
        o = bpy.data.objects.get(nm)
        if o:
            o.location.z += dz
    print("GROUNDED_FLOOR_TOP_0.05", flush=True)

    # --- narrow planters for walkway clearance to gallery columns ---
    for base in ("Planter_Primaria_Front", "Planter_Primaria_Back"):
        set_y_dims(bpy.data.objects[base + "_Border"], 1.5)
        set_y_dims(bpy.data.objects[base + "_Soil"], 1.1)
    for base in ("Planter_Kinder_Front", "Planter_Kinder_Back"):
        set_y_dims(bpy.data.objects[base + "_Border"], 1.6)
        set_y_dims(bpy.data.objects[base + "_Soil"], 1.2)
        bench = bpy.data.objects.get(base + "_Bench_A")
        if bench:
            bench.location.y = -16.96  # reattach to narrowed south border edge
    print("PLANTERS_NARROWED", flush=True)

    # --- verification cameras that show grounded legs ---
    ci = bpy.data.objects.get("Camera_ComedorInterior")
    ci.location = (-18.4, -6.2, 2.4)
    d = Vector((-10.5, 2.5, 0.5)) - Vector(ci.location)
    ci.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    ci.data.lens = 26
    ce = bpy.data.objects.get("Camera_Comedor")
    if ce:
        ce.location = (2.5, 0, 1.15)
        d = Vector((-9.0, 0, 0.85)) - Vector(ce.location)
        ce.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
        ce.data.lens = 32
    print("CAMERAS_R5", flush=True)

    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
    bpy.ops.export_scene.gltf(
        filepath=GLB_OUT, export_format="GLB", export_yup=True,
        export_apply=True, export_cameras=False, export_lights=False,
        export_materials="EXPORT", export_image_format="JPEG",
        export_image_quality=60)
    print("ROUND5_DONE MB=", round(os.path.getsize(GLB_OUT) / 1048576, 2), flush=True)


main()
