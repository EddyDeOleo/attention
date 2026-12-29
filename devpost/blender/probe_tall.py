import bpy
from mathutils import Vector

for o in bpy.context.scene.objects:
    if o.type != "MESH":
        continue
    zs = [(o.matrix_world @ Vector(c)).z for c in o.bound_box]
    if max(zs) > 10.0:
        print("TALL", o.name, "maxz=", round(max(zs), 2),
              "loc", tuple(round(float(v), 2) for v in o.location),
              "scale", tuple(round(float(v), 2) for v in o.scale), flush=True)
print("TALL_PROBE_DONE", flush=True)
