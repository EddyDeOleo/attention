import bpy
from mathutils import Vector

for o in bpy.context.scene.objects:
    if o.type != "MESH":
        continue
    if "Ground" in o.name or "Win" in o.name or "Door" in o.name or "Glass" in o.name:
        mats = [m.name if m else None for m in o.data.materials]
        print("PROBE_OBJ", o.name, "loc", tuple(round(float(v), 2) for v in o.location),
              "dim", tuple(round(float(v), 2) for v in o.dimensions), mats, flush=True)
for mn in ("Wall_Cream_PBR", "Trim_SkyBlue_PBR"):
    m = bpy.data.materials.get(mn)
    if m and m.use_nodes:
        for n in m.node_tree.nodes:
            if n.bl_idname == "ShaderNodeBump":
                print("BUMP", mn, "strength", n.inputs["Strength"].default_value,
                      "distance", n.inputs["Distance"].default_value, flush=True)
# S3 + nearest chairs bbox
def agg_bbox(names):
    cs = []
    for nm in names:
        o = bpy.data.objects.get(nm)
        if o and o.type == "MESH":
            cs += [o.matrix_world @ Vector(c) for c in o.bound_box]
    if not cs:
        return None
    mn = Vector((min(c.x for c in cs), min(c.y for c in cs), min(c.z for c in cs)))
    mx = Vector((max(c.x for c in cs), max(c.y for c in cs), max(c.z for c in cs)))
    return mn, mx


s3names = [o.name for o in bpy.context.scene.objects if o.name.startswith("Cafeteria_Student_S3")]
print("S3_BBOX", agg_bbox(s3names), flush=True)
chairs = [o.name for o in bpy.context.scene.objects if "Chair" in o.name and "Cafeteria" in o.name]
print("CAFE_CHAIRS", chairs[:8], "total", len(chairs), flush=True)
for cn in chairs[:48]:
    o = bpy.data.objects.get(cn)
    if o and abs(o.location.x + 15.2) < 1.2 and abs(o.location.y + 1.1) < 1.2:
        print("NEAR_CHAIR", cn, tuple(round(float(v), 3) for v in o.location), agg_bbox([cn]), flush=True)
scene = bpy.context.scene
cd = bpy.data.cameras.new("diag_s3")
cam = bpy.data.objects.new("diag_s3", cd)
scene.collection.objects.link(cam)
cam.location = (-14.0, -0.3, 1.3)
cam.rotation_euler = (Vector((-15.35, -1.1, 0.55)) - cam.location).to_track_quat("-Z", "Y").to_euler()
cd.lens = 40
scene.camera = cam
scene.render.resolution_x = 900
scene.render.resolution_y = 700
scene.render.filepath = r"C:\Users\User\StillPoint\devpost\blender\renders\diag_s3_chair.png"
bpy.ops.render.render(write_still=True)
print("DIAG_S3_RENDERED", flush=True)
