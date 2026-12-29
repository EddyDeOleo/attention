import bpy
from mathutils import Vector

def bbox(o):
    cs = [o.matrix_world @ Vector(c) for c in o.bound_box]
    mn = Vector((min(c.x for c in cs), min(c.y for c in cs), min(c.z for c in cs)))
    mx = Vector((max(c.x for c in cs), max(c.y for c in cs), max(c.z for c in cs)))
    return mn, mx

print("--- objects covering comedor center (-13,0) ---", flush=True)
for o in bpy.context.scene.objects:
    if o.type != "MESH":
        continue
    mn, mx = bbox(o)
    if mn.x <= -13 <= mx.x and mn.y <= 0 <= mx.y:
        print("COVER", o.name, "x", (round(mn.x, 2), round(mx.x, 2)),
              "y", (round(mn.y, 2), round(mx.y, 2)), "z", (round(mn.z, 3), round(mx.z, 3)),
              "hide_render=", o.hide_render, flush=True)
gp = bpy.data.objects.get("Ground_Patio")
if gp:
    mn, mx = bbox(gp)
    print("PATIO", gp.name, "z", (round(mn.z, 3), round(mx.z, 3)), "loc", tuple(round(float(v), 2) for v in gp.location), flush=True)
print("PROBE6_DONE", flush=True)
