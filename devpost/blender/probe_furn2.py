import bpy
from mathutils import Vector

def world_bbox(o):
    cs = [o.matrix_world @ Vector(c) for c in o.bound_box]
    mn = Vector((min(c.x for c in cs), min(c.y for c in cs), min(c.z for c in cs)))
    mx = Vector((max(c.x for c in cs), max(c.y for c in cs), max(c.z for c in cs)))
    return mn, mx

n = 0
for o in bpy.context.scene.objects:
    if o.name.startswith("Cafeteria_Table") and n < 3:
        mn, mx = world_bbox(o)
        print("TABLE", o.name, "loc", tuple(round(float(v), 2) for v in o.location),
              "scale", tuple(round(float(v), 2) for v in o.scale),
              "worldZ", round(mn.z, 2), round(mx.z, 2),
              "worldXY", (round(mn.x, 1), round(mx.x, 1), round(mn.y, 1), round(mx.y, 1)), flush=True)
        n += 1
n = 0
for o in bpy.context.scene.objects:
    if o.name.startswith("Cafeteria_Chair") and n < 3:
        mn, mx = world_bbox(o)
        print("CHAIR", o.name, "loc", tuple(round(float(v), 2) for v in o.location),
              "rotZ", round(float(o.rotation_euler.z), 2),
              "worldZ", round(mn.z, 2), round(mx.z, 2), flush=True)
        n += 1
cam = bpy.data.objects.get("Camera_ComedorInterior")
print("CAM", tuple(round(float(v), 2) for v in cam.location), flush=True)
