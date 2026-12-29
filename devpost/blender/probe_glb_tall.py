import bpy, sys
from mathutils import Vector

path = sys.argv[sys.argv.index("--") + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=path)
for o in bpy.context.scene.objects:
    if o.type != "MESH":
        continue
    zs = [(o.matrix_world @ v.co).z for v in o.data.vertices]
    if zs and max(zs) > 10.0:
        print("GLB_TALL", o.name, "maxz=", round(max(zs), 2), "minz=", round(min(zs), 2),
              "loc", tuple(round(float(v), 2) for v in o.matrix_world.translation), flush=True)
print("GLB_TALL_PROBE_DONE", flush=True)
