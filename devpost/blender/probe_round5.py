import bpy
import numpy as np
from mathutils import Vector

def wz(o):
    zs = [(o.matrix_world @ v.co).z for v in o.data.vertices]
    return round(min(zs), 3), round(max(zs), 3)

floor = bpy.data.objects.get("Comedor_Floor")
print("FLOOR loc", tuple(round(float(v), 3) for v in floor.location), "worldZ", wz(floor), flush=True)
for prefix in ("Cafeteria_Table", "Cafeteria_Chair", "Cafeteria_DemoTray", "Cafeteria_DemoBowl", "Cafeteria_DemoCup"):
    o = next((x for x in bpy.context.scene.objects if x.name.startswith(prefix)), None)
    if o:
        print("OBJ", o.name, "loc", tuple(round(float(v), 3) for v in o.location), "worldZ", wz(o), flush=True)
for nm in ("Planter_Primaria_Front_Border", "Planter_Primaria_Front_Soil",
           "Planter_Kinder_Front_Border", "Planter_Kinder_Front_Soil", "Planter_Kinder_Front_Bench_A"):
    o = bpy.data.objects.get(nm)
    if o:
        ys = [(o.matrix_world @ Vector(c)).y for c in o.bound_box]
        print("PLANTER", nm, "locY", round(float(o.location.y), 2),
              "yRange", (round(min(ys), 2), round(max(ys), 2)), "dims", tuple(round(float(v), 2) for v in o.dimensions), flush=True)
print("PROBE5_DONE", flush=True)
