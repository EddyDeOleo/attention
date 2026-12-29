import bpy
import bmesh
import numpy as np
from mathutils import Vector, Matrix

BLEND_OUT = r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia_upgraded.blend"


def group_bbox(objs):
    mins = Vector((1e9, 1e9, 1e9)); maxs = Vector((-1e9, -1e9, -1e9))
    for o in objs:
        if o.type != "MESH":
            continue
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            mins = Vector((min(mins.x, w.x), min(mins.y, w.y), min(mins.z, w.z)))
            maxs = Vector((max(maxs.x, w.x), max(maxs.y, w.y), max(maxs.z, w.z)))
    return mins, maxs


def place_group(template_objs, name_prefix, loc, yaw_deg, target_h):
    mins, maxs = group_bbox(template_objs)
    h0 = maxs.z - mins.z
    s = target_h / h0 if h0 > 1e-6 else 1.0
    center = Vector(((mins.x + maxs.x) / 2, (mins.y + maxs.y) / 2, mins.z))
    base = Matrix.Translation(Vector(loc)) @ Matrix.Rotation(
        np.radians(yaw_deg), 4, "Z") @ Matrix.Diagonal((s, s, s, 1.0))
    out = []
    for o in template_objs:
        if o.type != "MESH":
            continue
        c = o.copy()
        bpy.context.scene.collection.objects.link(c)
        c.name = name_prefix
        c.matrix_world = base @ Matrix.Translation(-center) @ o.matrix_world
        out.append(c)
    return out


def main():
    # thin the shared tree leaf mesh (rng thinning, keeps card shapes)
    seen = set()
    for o in bpy.context.scene.objects:
        if o.type != "MESH" or o.data.name in seen:
            continue
        leaf_idx = {i for i, m in enumerate(o.data.materials) if m and "leav" in m.name.lower()}
        if not leaf_idx:
            continue
        me = o.data
        n_leaf = sum(1 for p in me.polygons if p.material_index in leaf_idx)
        if n_leaf < 20000:
            continue
        seen.add(me.name)
        bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
        rng = np.random.default_rng(77)
        dels = [f for f in bm.faces
                if f.material_index in leaf_idx and rng.random() > 0.5]
        print("THIN2_R3", me.name, "leaf", n_leaf, "delete", len(dels), flush=True)
        if dels:
            bmesh.ops.delete(bm, geom=dels, context="FACES_ONLY")
        bm.to_mesh(me); bm.free()

    # replace flat vine shrubs with scaled tree-template bushes inside soil beds
    old = [o for o in bpy.context.scene.objects if "_Shrub_" in o.name]
    for o in old:
        bpy.data.objects.remove(o, do_unlink=True)
    template = [o for o in bpy.context.scene.objects if o.name.startswith("Tree_0_Crown")]
    print("SHRUB_TEMPLATE_OBJS", [o.name for o in template], flush=True)
    mn, mx = group_bbox(template)
    dims = mx - mn
    s_fit = min(0.8 / dims.z if dims.z > 1e-6 else 9, 1.05 / max(dims.x, dims.y))
    target_h = float(dims.z * s_fit)
    print("SHRUB_FIT2 dims=", tuple(round(float(v), 2) for v in dims),
          "scale=", round(s_fit, 3), "target_h=", round(target_h, 2), flush=True)
    spots = [
        ("Planter_Kinder_Front_Shrub_Front", (9.4, -16.0, 0.48)),
        ("Planter_Kinder_Front_Shrub_Back", (11.7, -16.0, 0.48)),
        ("Planter_Kinder_Back_Shrub_Front", (16.8, -16.0, 0.48)),
        ("Planter_Kinder_Back_Shrub_Back", (19.1, -16.0, 0.48)),
        ("Planter_Primaria_Front_Shrub_Front", (9.4, 8.0, 0.48)),
        ("Planter_Primaria_Front_Shrub_Back", (11.7, 8.0, 0.48)),
        ("Planter_Primaria_Back_Shrub_Front", (16.8, 8.0, 0.48)),
        ("Planter_Primaria_Back_Shrub_Back", (19.1, 8.0, 0.48)),
    ]
    yaws = [10, 95, 180, 265, 40, 130, 220, 310]
    for i, (sname, loc) in enumerate(spots):
        place_group(template, sname, loc, yaws[i], target_h)
        print("SHRUB_R3B_PLACED", sname, loc, flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
    print("SHRUBS_R3B_DONE", flush=True)


main()
