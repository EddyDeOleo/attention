import bpy, json, sys
from mathutils import Vector

out_path = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "inspect.json"

def mat_summary(m):
    info = {"name": m.name, "use_nodes": bool(m.use_nodes)}
    if m.use_nodes and m.node_tree:
        types = []
        for n in m.node_tree.nodes:
            types.append(n.bl_idname)
            if n.bl_idname == "ShaderNodeBsdfPrincipled":
                for inp in n.inputs:
                    if inp.name in ("Base Color", "Roughness", "Metallic"):
                        try:
                            dv = inp.default_value
                            info[inp.name] = [round(float(x), 3) for x in dv] if hasattr(dv, "__len__") else round(float(dv), 3)
                        except Exception:
                            pass
        info["nodes"] = types
    return info

objects = []
for o in bpy.context.scene.objects:
    rec = {
        "name": o.name,
        "type": o.type,
        "parent": o.parent.name if o.parent else None,
        "loc": [round(float(x), 2) for x in o.location],
        "world_loc": [round(float(x), 2) for x in o.matrix_world.translation],
        "scale": [round(float(x), 3) for x in o.scale],
        "dims": [round(float(x), 2) for x in o.dimensions],
    }
    if o.type == "MESH":
        me = o.data
        rec["verts"] = len(me.vertices)
        rec["polys"] = len(me.polygons)
        rec["materials"] = [m.name if m else None for m in me.materials]
        rec["uv_layers"] = [l.name for l in me.uv_layers]
        rec["mesh_name"] = me.name
        # world bounding box
        corners = [o.matrix_world @ Vector(c) for c in o.bound_box]
        rec["bbox_min"] = [round(min(c[i] for c in corners), 2) for i in range(3)]
        rec["bbox_max"] = [round(max(c[i] for c in corners), 2) for i in range(3)]
    objects.append(rec)

scene = bpy.context.scene
data = {
    "objects": objects,
    "materials": [mat_summary(m) for m in bpy.data.materials],
    "collections": [c.name for c in bpy.data.collections],
    "unit_system": scene.unit_settings.system,
    "unit_scale": scene.unit_settings.scale_length,
    "engine": scene.render.engine,
    "resolution": [scene.render.resolution_x, scene.render.resolution_y],
    "camera": scene.camera.name if scene.camera else None,
    "world": scene.world.name if scene.world else None,
    "blend_file": bpy.data.filepath,
}
world_info = {}
if scene.world and scene.world.use_nodes:
    for n in scene.world.node_tree.nodes:
        world_info[n.bl_idname] = n.name
data["world_nodes"] = world_info

with open(out_path, "w", encoding="utf-8") as f:
    json.dump(data, f, indent=1, ensure_ascii=False)
print("INSPECT_WROTE", out_path, "objects=", len(objects))
