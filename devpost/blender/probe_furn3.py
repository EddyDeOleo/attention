import bpy
import numpy as np
from mathutils import Vector

for prefix in ("Cafeteria_Table", "Cafeteria_Chair"):
    o = next((x for x in bpy.context.scene.objects if x.name.startswith(prefix)), None)
    if not o:
        print("MISSING", prefix, flush=True)
        continue
    mw = o.matrix_world
    zs = np.array([(mw @ v.co).z for v in o.data.vertices])
    print(prefix, o.name, "verts=", len(zs), "polys=", len(o.data.polygons),
          "zmin=", round(float(zs.min()), 3), "zmax=", round(float(zs.max()), 3),
          "frac_z_lt_0.2=", round(float((zs < 0.2).mean()), 3),
          "mats=", [m.name if m else None for m in o.data.materials],
          "hide_render=", o.hide_render, "scale=", tuple(round(float(v), 3) for v in o.scale),
          flush=True)
    # face material distribution
    from collections import Counter
    print("  face_mats=", Counter(p.material_index for p in o.data.polygons), flush=True)
