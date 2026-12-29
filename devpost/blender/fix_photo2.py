"""Fix pass: SE morning sun + brighter HDRI ambient, bus saturation,
rebuild trees/shrubs preserving leaf cards (thin by grid hash instead of
decimate), re-export GLB at JPEG q60."""
import bpy
import bmesh
import numpy as np
import os
from mathutils import Vector, Matrix

DL = r"C:\Users\User\StillPoint\devpost\blender\downloads"
BLEND_OUT = r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia_upgraded.blend"
GLB_OUT = r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia.glb"


def group_bbox(objs):
    mins = Vector((1e9, 1e9, 1e9))
    maxs = Vector((-1e9, -1e9, -1e9))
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
    mod.decimate_type = "COLLAPSE"
    mod.ratio = target / n
    mod.use_collapse_triangulate = True
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    print("DECIMATE", obj.name, n, "->", target, flush=True)
    bpy.ops.object.modifier_apply(modifier=mod.name)
    obj.select_set(False)


def delete_faces_by_material(me, leaf_idx, keep_leaf):
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.faces.ensure_lookup_table()
    dels = [f for f in bm.faces if (f.material_index in leaf_idx) != keep_leaf]
    if dels:
        bmesh.ops.delete(bm, geom=dels, context="FACES_ONLY")
    bm.to_mesh(me)
    bm.free()


def thin_leaves(obj, keep=0.09, cell=0.14):
    me = obj.data
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.faces.ensure_lookup_table()
    dels = []
    for f in bm.faces:
        c = f.calc_center_median()
        ix = int(np.floor(c.x / cell))
        iy = int(np.floor(c.y / cell))
        iz = int(np.floor(c.z / cell))
        h = ((ix * 73856093) ^ (iy * 19349663) ^ (iz * 83492791)) % 1000 / 1000.0
        if h > keep:
            dels.append(f)
    print("THIN_LEAVES", obj.name, "delete", len(dels), "of", len(bm.faces), flush=True)
    if dels:
        bmesh.ops.delete(bm, geom=dels, context="FACES_ONLY")
    bm.to_mesh(me)
    bm.free()


def split_and_thin(mesh_objs, wood_target, leaf_keep, leaf_cell):
    """Split each mesh into wood/leaves objects; decimate wood, thin leaves."""
    out = []
    for o in mesh_objs:
        if o.type != "MESH":
            continue
        leaf_idx = {i for i, m in enumerate(o.data.materials)
                    if m and "leav" in m.name.lower()}
        if not leaf_idx:
            decimate_to(o, wood_target + 9000)
            out.append(o)
            continue
        leaves = o.copy()
        leaves.data = o.data.copy()
        bpy.context.scene.collection.objects.link(leaves)
        delete_faces_by_material(leaves.data, leaf_idx, True)
        delete_faces_by_material(o.data, leaf_idx, False)
        decimate_to(o, wood_target)
        thin_leaves(leaves, keep=leaf_keep, cell=leaf_cell)
        out += [o, leaves]
    return out


def import_gltf(path):
    before = set(bpy.context.scene.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    return [o for o in bpy.context.scene.objects if o not in before]


def fix_lighting():
    scene = bpy.context.scene
    el = np.radians(36.0)
    az = np.radians(135.0)
    sun_dir = Vector((np.cos(el) * np.sin(az), np.cos(el) * np.cos(az), np.sin(el)))
    sun = bpy.data.objects.get("Sun_8AM")
    if sun:
        sun.data.energy = 3.6
        sun.rotation_euler = (-sun_dir).to_track_quat("-Z", "Y").to_euler()
    world = scene.world
    if world and world.use_nodes:
        for n in world.node_tree.nodes:
            if n.bl_idname == "ShaderNodeBackground":
                n.inputs["Strength"].default_value = 1.7
            if n.bl_idname == "ShaderNodeMapping":
                n.inputs["Rotation"].default_value = (0, 0, 2.6)
    print("LIGHTING_FIX_DONE sun_dir=", tuple(round(float(v), 3) for v in sun_dir), flush=True)


def fix_bus_color():
    for o in bpy.context.scene.objects:
        if not o.name.startswith("Bus_TRAE") or o.type != "MESH":
            continue
        for m in o.data.materials:
            if not m or not m.use_nodes or m.name == "TRAE_Stripe_Blue":
                continue
            nt = m.node_tree
            bsdf = nt.nodes.get("Principled BSDF")
            if not bsdf:
                continue
            src = None
            for link in nt.links:
                if link.to_node == bsdf and link.to_socket.name == "Base Color":
                    src = link.from_socket
                    break
            if src is None:
                continue
            hs = nt.nodes.new("ShaderNodeHueSaturation")
            hs.inputs["Saturation"].default_value = 2.4
            hs.inputs["Value"].default_value = 1.05
            nt.links.new(src, hs.inputs["Color"])
            nt.links.new(hs.outputs["Color"], bsdf.inputs["Base Color"])
            print("BUS_HUE_FIX", m.name, flush=True)
            break


def rebuild_trees():
    prefixes = ("Tree_0_Crown", "Tree_2_Crown", "Tree_Comedor_Crown",
                "Extra_Tree_Kinder_Crown", "Extra_Tree_Primaria_Crown")
    old = [o for o in bpy.context.scene.objects
           if any(o.name.startswith(p) for p in prefixes)]
    template_src = import_gltf(os.path.join(DL, "models", "island_tree_01_1k.gltf"))
    template = split_and_thin(template_src, wood_target=9000, leaf_keep=0.10, leaf_cell=0.16)
    for o in template:
        if o.type == "MESH":
            try:
                pass
            except Exception:
                pass
    spots = [
        ("Tree_0_Crown", (10.55, -16.0, 0.45), 4.3, 20),
        ("Tree_2_Crown", (10.55, 8.0, 0.45), 4.6, 140),
        ("Tree_Comedor_Crown", (-13.0, 16.5, 0.45), 4.4, 260),
        ("Extra_Tree_Kinder_Crown", (17.95, -16.0, 0.45), 4.2, 75),
        ("Extra_Tree_Primaria_Crown", (17.95, 8.0, 0.45), 4.5, 310),
    ]
    for cname, loc, height, yaw in spots:
        place_group(template, cname, loc, yaw, height)
        print("TREE2_PLACED", cname, flush=True)
    for o in template:
        if o.name in bpy.data.objects:
            bpy.data.objects.remove(o, do_unlink=True)
    for o in old:
        if o.name in bpy.data.objects:
            bpy.data.objects.remove(o, do_unlink=True)
    print("TREES2_DONE", flush=True)


def rebuild_shrubs():
    old = [o for o in bpy.context.scene.objects
           if "_Shrub_" in o.name and o.type == "MESH"]
    spots = []
    for o in old:
        mn, mx = group_bbox([o])
        spots.append((o.name, ((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, 0.48)))
    templates = []
    for gltf_name in ("shrub_01_1k.gltf", "shrub_03_1k.gltf"):
        src = import_gltf(os.path.join(DL, "models", gltf_name))
        templates.append(split_and_thin(src, wood_target=2500, leaf_keep=0.30, leaf_cell=0.09))
    yaws = [10, 95, 180, 265, 40, 130, 220, 310]
    for i, (sname, loc) in enumerate(spots):
        place_group(templates[i % 2], sname, loc, yaws[i % len(yaws)], 0.85)
        print("SHRUB2_PLACED", sname, loc, flush=True)
    for t in templates:
        for o in t:
            if o.name in bpy.data.objects:
                bpy.data.objects.remove(o, do_unlink=True)
    for o in old:
        if o.name in bpy.data.objects:
            bpy.data.objects.remove(o, do_unlink=True)
    print("SHRUBS2_DONE", flush=True)


def main():
    fix_lighting()
    fix_bus_color()
    rebuild_trees()
    rebuild_shrubs()
    for m in list(bpy.data.materials):
        if m.users == 0:
            bpy.data.materials.remove(m)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
    print("FIX_BLEND_SAVED", flush=True)
    bpy.ops.export_scene.gltf(
        filepath=GLB_OUT, export_format="GLB", export_yup=True,
        export_apply=True, export_cameras=False, export_lights=False,
        export_materials="EXPORT", export_image_format="JPEG",
        export_image_quality=60)
    print("FIX_GLB_DONE", GLB_OUT, flush=True)


main()

