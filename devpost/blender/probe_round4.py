import bpy
from mathutils import Vector
from collections import Counter

def bbox(o):
    cs = [o.matrix_world @ Vector(c) for c in o.bound_box]
    mn = Vector((min(c.x for c in cs), min(c.y for c in cs), min(c.z for c in cs)))
    mx = Vector((max(c.x for c in cs), max(c.y for c in cs), max(c.z for c in cs)))
    return mn, mx

print("--- GALLERIES ---", flush=True)
for o in bpy.context.scene.objects:
    if o.name.startswith("Gallery"):
        mn, mx = bbox(o)
        print("GAL", o.name, "x", round(mn.x, 2), round(mx.x, 2), "y", round(mn.y, 2), round(mx.y, 2), "z", round(mn.z, 2), round(mx.z, 2), flush=True)

print("--- TREES/SHRUBS/PLANTERS ---", flush=True)
for o in bpy.context.scene.objects:
    ln = o.name.lower()
    if any(k in ln for k in ("tree", "shrub", "planter")) and o.type == "MESH":
        mn, mx = bbox(o)
        mats = [m.name if m else None for m in o.data.materials]
        print("VEG", o.name, "loc", tuple(round(float(v), 2) for v in o.location),
              "size", tuple(round(float(mx[i] - mn[i]), 2) for i in range(3)),
              "yminmax", (round(mn.y, 2), round(mx.y, 2)), "polys", len(o.data.polygons),
              "mesh", o.data.name, "mats", mats, flush=True)

print("--- LEAF MATERIALS ---", flush=True)
for m in bpy.data.materials:
    if any(k in m.name.lower() for k in ("leaf", "tree", "wood", "bark", "foliage")):
        info = []
        if m.use_nodes:
            for n in m.node_tree.nodes:
                if n.bl_idname in ("ShaderNodeMix", "ShaderNodeMixRGB"):
                    try:
                        info.append(("mixA", tuple(round(float(v), 3) for v in n.inputs[6].default_value[:3])))
                    except Exception:
                        pass
                    try:
                        info.append(("mixB", tuple(round(float(v), 3) for v in n.inputs[7].default_value[:3])))
                    except Exception:
                        pass
                if n.bl_idname == "ShaderNodeTexImage" and n.image:
                    info.append(("tex", n.image.name, n.image.size[0]))
        print("MAT", m.name, info, flush=True)

print("--- GARMENT MESHES ---", flush=True)
seen = {}
for o in bpy.context.scene.objects:
    if o.type == "MESH" and "casualsuit" in o.data.name.lower():
        seen.setdefault(o.data.name, []).append(o.name)
for mn_, users in seen.items():
    me = bpy.data.meshes[mn_]
    zs = [v.co.z for v in me.vertices]
    print("GARMENT", mn_, "users=", len(users), "sample=", users[:2], "polys=", len(me.polygons),
          "zrange=", (round(min(zs), 3), round(max(zs), 3)),
          "mats=", [m.name if m else None for m in me.materials], flush=True)
print("PROBE4_DONE", flush=True)
