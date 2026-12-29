import bpy
import bmesh
import numpy as np
import os
from mathutils import Vector, Matrix

DL = r"C:\Users\User\StillPoint\devpost\blender\downloads"
BLEND_OUT = r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia_upgraded.blend"
GLB_OUT = r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia.glb"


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


def decimate_to(obj, target):
    n = len(obj.data.polygons)
    if n <= target:
        return
    mod = obj.modifiers.new("Decimate", "DECIMATE")
    mod.decimate_type = "COLLAPSE"; mod.ratio = target / n
    mod.use_collapse_triangulate = True
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True); bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier=mod.name)
    obj.select_set(False)


def delete_faces_by_material(me, leaf_idx, keep_leaf):
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
    dels = [f for f in bm.faces if (f.material_index in leaf_idx) != keep_leaf]
    if dels:
        bmesh.ops.delete(bm, geom=dels, context="FACES_ONLY")
    bm.to_mesh(me); bm.free()


def thin_leaves(obj, keep=0.30, cell=0.09):
    me = obj.data
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
    dels = []
    for f in bm.faces:
        c = f.calc_center_median()
        ix = int(np.floor(c.x / cell)); iy = int(np.floor(c.y / cell)); iz = int(np.floor(c.z / cell))
        h = ((ix * 73856093) ^ (iy * 19349663) ^ (iz * 83492791)) % 1000 / 1000.0
        if h > keep:
            dels.append(f)
    if dels:
        bmesh.ops.delete(bm, geom=dels, context="FACES_ONLY")
    bm.to_mesh(me); bm.free()


def split_and_thin(mesh_objs):
    out = []
    for o in mesh_objs:
        if o.type != "MESH":
            continue
        leaf_idx = {i for i, m in enumerate(o.data.materials) if m and "leav" in m.name.lower()}
        if not leaf_idx:
            decimate_to(o, 12000)
            out.append(o)
            continue
        leaves = o.copy(); leaves.data = o.data.copy()
        bpy.context.scene.collection.objects.link(leaves)
        delete_faces_by_material(leaves.data, leaf_idx, True)
        delete_faces_by_material(o.data, leaf_idx, False)
        decimate_to(o, 2500)
        thin_leaves(leaves)
        out += [o, leaves]
    return out


def import_gltf(path):
    before = set(bpy.context.scene.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    return [o for o in bpy.context.scene.objects if o not in before]


def main():
    old = [o for o in bpy.context.scene.objects if "_Shrub_" in o.name]
    for o in old:
        bpy.data.objects.remove(o, do_unlink=True)
    print("DELETED_OLD_SHRUB_OBJS", len(old), flush=True)
    templates = []
    for gltf_name in ("shrub_01_1k.gltf", "shrub_03_1k.gltf"):
        src = import_gltf(os.path.join(DL, "models", gltf_name))
        templates.append(split_and_thin(src))
    spots = [
        ("Planter_Kinder_Front_Shrub_Front", (9.2, -17.35, 0.48)),
        ("Planter_Kinder_Front_Shrub_Back", (11.9, -14.65, 0.48)),
        ("Planter_Kinder_Back_Shrub_Front", (16.6, -17.35, 0.48)),
        ("Planter_Kinder_Back_Shrub_Back", (19.3, -14.65, 0.48)),
        ("Planter_Primaria_Front_Shrub_Front", (9.2, 6.65, 0.48)),
        ("Planter_Primaria_Front_Shrub_Back", (11.9, 9.35, 0.48)),
        ("Planter_Primaria_Back_Shrub_Front", (16.6, 6.65, 0.48)),
        ("Planter_Primaria_Back_Shrub_Back", (19.3, 9.35, 0.48)),
    ]
    yaws = [10, 95, 180, 265, 40, 130, 220, 310]
    for i, (sname, loc) in enumerate(spots):
        place_group(templates[i % 2], sname, loc, yaws[i], 0.85)
        print("SHRUB3_PLACED", sname, loc, flush=True)
    for t in templates:
        for o in t:
            if o.name in bpy.data.objects:
                bpy.data.objects.remove(o, do_unlink=True)
    for m in list(bpy.data.materials):
        if m.users == 0:
            bpy.data.materials.remove(m)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
    bpy.ops.export_scene.gltf(
        filepath=GLB_OUT, export_format="GLB", export_yup=True,
        export_apply=True, export_cameras=False, export_lights=False,
        export_materials="EXPORT", export_image_format="JPEG",
        export_image_quality=60)
    print("SHRUBFIX_DONE", flush=True)


main()
