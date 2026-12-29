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


def thin_leaves(obj, keep, cell):
    me = obj.data
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
    dels = []
    for f in bm.faces:
        c = f.calc_center_median()
        ix = int(np.floor(c.x / cell)); iy = int(np.floor(c.y / cell)); iz = int(np.floor(c.z / cell))
        h = ((ix * 73856093) ^ (iy * 19349663) ^ (iz * 83492791)) % 1000 / 1000.0
        if h > keep:
            dels.append(f)
    print("THIN", obj.name, "del", len(dels), "of", len(bm.faces), flush=True)
    if dels:
        bmesh.ops.delete(bm, geom=dels, context="FACES_ONLY")
    bm.to_mesh(me); bm.free()


def split_and_thin(mesh_objs, wood_target, leaf_keep, leaf_cell):
    out = []
    for o in mesh_objs:
        if o.type != "MESH":
            continue
        leaf_idx = {i for i, m in enumerate(o.data.materials) if m and "leav" in m.name.lower()}
        if not leaf_idx:
            decimate_to(o, wood_target + 9000)
            out.append(o)
            continue
        leaves = o.copy(); leaves.data = o.data.copy()
        bpy.context.scene.collection.objects.link(leaves)
        delete_faces_by_material(leaves.data, leaf_idx, True)
        delete_faces_by_material(o.data, leaf_idx, False)
        decimate_to(o, wood_target)
        thin_leaves(leaves, leaf_keep, leaf_cell)
        out += [o, leaves]
    return out


def import_gltf(path):
    before = set(bpy.context.scene.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    return [o for o in bpy.context.scene.objects if o not in before]


def tint_material(mat, rgb):
    """Multiply diffuse by rgb (linear tint) via MixRGB before Principled."""
    if not mat or not mat.use_nodes:
        return
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    if not bsdf:
        return
    src = None
    for link in nt.links:
        if link.to_node == bsdf and link.to_socket.name == "Base Color":
            src = link.from_socket
            break
    if src is None:
        return
    mix = nt.nodes.new("ShaderNodeMixRGB")
    mix.blend_type = "MULTIPLY"
    mix.inputs["Fac"].default_value = 1.0
    mix.inputs["Color2"].default_value = (*rgb, 1.0)
    nt.links.new(src, mix.inputs["Color1"])
    nt.links.new(mix.outputs["Color"], bsdf.inputs["Base Color"])
    print("TINTED", mat.name, rgb, flush=True)


def main():
    # trees rebuild (denser leaves)
    prefixes = ("Tree_0_Crown", "Tree_2_Crown", "Tree_Comedor_Crown",
                "Extra_Tree_Kinder_Crown", "Extra_Tree_Primaria_Crown")
    old_trees = [o for o in bpy.context.scene.objects
                 if any(o.name.startswith(p) for p in prefixes)]
    src = import_gltf(os.path.join(DL, "models", "island_tree_01_1k.gltf"))
    template = split_and_thin(src, wood_target=9000, leaf_keep=0.22, leaf_cell=0.16)
    for o in old_trees:
        bpy.data.objects.remove(o, do_unlink=True)
    spots = [
        ("Tree_0_Crown", (10.55, -16.0, 0.45), 4.3, 20),
        ("Tree_2_Crown", (10.55, 8.0, 0.45), 4.6, 140),
        ("Tree_Comedor_Crown", (-13.0, 16.5, 0.45), 4.4, 260),
        ("Extra_Tree_Kinder_Crown", (17.95, -16.0, 0.45), 4.2, 75),
        ("Extra_Tree_Primaria_Crown", (17.95, 8.0, 0.45), 4.5, 310),
    ]
    for cname, loc, height, yaw in spots:
        place_group(template, cname, loc, yaw, height)
    for o in template:
        if o.name in bpy.data.objects:
            bpy.data.objects.remove(o, do_unlink=True)
    print("TREES3_DONE", flush=True)

    # shrubs rebuild (shrub_01 only, compact)
    old_shrubs = [o for o in bpy.context.scene.objects if "_Shrub_" in o.name]
    for o in old_shrubs:
        bpy.data.objects.remove(o, do_unlink=True)
    src = import_gltf(os.path.join(DL, "models", "shrub_01_1k.gltf"))
    stemplate = split_and_thin(src, wood_target=2500, leaf_keep=0.35, leaf_cell=0.09)
    sspots = [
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
    for i, (sname, loc) in enumerate(sspots):
        place_group(stemplate, sname, loc, yaws[i], 0.85)
    for o in stemplate:
        if o.name in bpy.data.objects:
            bpy.data.objects.remove(o, do_unlink=True)
    print("SHRUBS3_DONE", flush=True)

    # deepen bark + richen leaves
    for m in bpy.data.materials:
        ln = m.name.lower()
        if "island_tree_01_leaves" in ln or "shrub_01_leaves" in ln:
            tint_material(m, (0.72, 0.82, 0.62))
        elif "island_tree_01" in ln or "shrub_01" in ln:
            tint_material(m, (0.52, 0.40, 0.28))

    # downscale wall/ground-detail textures to 512 for GLB size (originals kept in downloads/)
    prefixes512 = ("plastered_wall", "blue_plaster_weathered", "leafy_grass",
                   "farm_soil", "metal_plate_02")
    for img in list(bpy.data.images):
        if any(img.name.startswith(p) for p in prefixes512) and max(img.size) > 512:
            img.scale(512, 512)
            print("DOWN512", img.name, flush=True)

    for m in list(bpy.data.materials):
        if m.users == 0:
            bpy.data.materials.remove(m)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
    bpy.ops.export_scene.gltf(
        filepath=GLB_OUT, export_format="GLB", export_yup=True,
        export_apply=True, export_cameras=False, export_lights=False,
        export_materials="EXPORT", export_image_format="JPEG",
        export_image_quality=55)
    print("FIX3_DONE", GLB_OUT, flush=True)


main()
