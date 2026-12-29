import bpy
from mathutils import Vector

for o in bpy.context.scene.objects:
    if o.name.startswith("Cafeteria_Table") or o.name.startswith("Cafeteria_Chair"):
        zs = [v.co.z for v in o.data.vertices] if o.type == "MESH" else []
        print("FURN", o.name, "loc=", tuple(round(float(v), 2) for v in o.location),
              "zrange=", (round(min(zs), 2), round(max(zs), 2)) if zs else None,
              "dims=", tuple(round(float(v), 2) for v in o.dimensions), flush=True)
        break
cnt_t = sum(1 for o in bpy.context.scene.objects if o.name.startswith("Cafeteria_Table"))
cnt_c = sum(1 for o in bpy.context.scene.objects if o.name.startswith("Cafeteria_Chair"))
print("COUNTS tables=", cnt_t, "chairs=", cnt_c, flush=True)
floor = bpy.data.objects.get("Comedor_Floor")
if floor:
    print("FLOOR loc", tuple(round(float(v), 2) for v in floor.location),
          "dims", tuple(round(float(v), 2) for v in floor.dimensions),
          "mats", [m.name if m else None for m in floor.data.materials], flush=True)
    m = floor.data.materials[0]
    for n in m.node_tree.nodes:
        if n.bl_idname == "ShaderNodeTexImage":
            img = n.image
            px = list(img.pixels[:16]) if img else []
            print("FLOOR_TEX", img.name if img else None, img.size[0] if img else 0,
                  "px0=", [round(float(v), 3) for v in px[:4]], flush=True)
