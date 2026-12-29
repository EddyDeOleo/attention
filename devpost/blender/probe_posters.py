import bpy
from mathutils import Vector

for nm in ("Poster_ABC", "Poster_Numbers", "Poster_Trabajos", "Kinder_Walls"):
    o = bpy.data.objects.get(nm)
    if not o:
        print("MISSING", nm, flush=True)
        continue
    cs = [o.matrix_world @ Vector(c) for c in o.bound_box]
    mn = Vector((min(c.x for c in cs), min(c.y for c in cs), min(c.z for c in cs)))
    mx = Vector((max(c.x for c in cs), max(c.y for c in cs), max(c.z for c in cs)))
    print("POSTER", nm, "loc", tuple(round(float(v), 3) for v in o.location),
          "x", (round(mn.x, 3), round(mx.x, 3)), "y", (round(mn.y, 2), round(mx.y, 2)),
          "z", (round(mn.z, 2), round(mx.z, 2)), flush=True)
print("PROBE_POSTERS_DONE", flush=True)
