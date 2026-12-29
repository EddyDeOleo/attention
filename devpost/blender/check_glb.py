import bpy, sys
from mathutils import Vector

path = sys.argv[sys.argv.index("--") + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=path)

objs = [o for o in bpy.context.scene.objects if o.type == "MESH"]
tris = 0
mins = Vector((1e9, 1e9, 1e9))
maxs = Vector((-1e9, -1e9, -1e9))
for o in objs:
    tris += len(o.data.polygons)
    for c in o.bound_box:
        w = o.matrix_world @ Vector(c)
        mins = Vector((min(mins.x, w.x), min(mins.y, w.y), min(mins.z, w.z)))
        maxs = Vector((max(maxs.x, w.x), max(maxs.y, w.y), max(maxs.z, w.z)))
print("GLB_OBJECTS", len(objs))
print("GLB_POLYS", tris)
print("GLB_BBOX_MIN", tuple(round(float(v), 2) for v in mins))
print("GLB_BBOX_MAX", tuple(round(float(v), 2) for v in maxs))
print("GLB_DIMS", tuple(round(float(maxs[i] - mins[i]), 2) for i in range(3)))
for o in objs:
    if o.name.startswith("Flagpole"):
        print("FLAGPOLE_DIMS", o.name, tuple(round(float(v), 2) for v in o.dimensions))
    if o.name.startswith("Student") or o.name == "Teacher":
        print("PERSON", o.name, "loc", tuple(round(float(v), 2) for v in o.matrix_world.translation),
              "dims", tuple(round(float(v), 2) for v in o.dimensions))
imgs = [(i.name, i.size[0], i.size[1]) for i in bpy.data.images if i.name != "Render Result"]
print("GLB_IMAGES", len(imgs), "max=", max((max(w, h) for _, w, h in imgs), default=0))
print("GLB_MATERIALS", len(bpy.data.materials))
cams = [o.name for o in bpy.context.scene.objects if o.type == "CAMERA"]
lights = [o.name for o in bpy.context.scene.objects if o.type == "LIGHT"]
print("GLB_CAMERAS", cams, "GLB_LIGHTS", lights)
