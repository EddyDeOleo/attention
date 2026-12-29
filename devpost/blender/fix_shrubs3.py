import bpy
import bmesh
import numpy as np
import os

BLEND_OUT = r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia_upgraded.blend"
GLB_OUT = r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia.glb"


def thin_mesh(me, keep, seed=99):
    leaf_idx = {i for i, m in enumerate(me.materials) if m and "leav" in m.name.lower()}
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
    rng = np.random.default_rng(seed)
    dels = [f for f in bm.faces
            if f.material_index in leaf_idx and rng.random() > keep]
    print("THIN3B", me.name, "delete", len(dels), "of", len(bm.faces), flush=True)
    if dels:
        bmesh.ops.delete(bm, geom=dels, context="FACES_ONLY")
    bm.to_mesh(me); bm.free()


# 1) trees: modest extra thinning of the shared leaf mesh
tree_leaf_meshes = {}
for o in bpy.context.scene.objects:
    if o.type != "MESH" or "_Shrub_" in o.name:
        continue
    if any(m and "leav" in m.name.lower() for m in o.data.materials):
        tree_leaf_meshes[o.data.name] = o.data
for me in tree_leaf_meshes.values():
    thin_mesh(me, 0.6, seed=42)

# 2) shrubs: give them their own copies, thinned much harder (+ wood decimate)
copies = {}
for o in bpy.context.scene.objects:
    if o.type != "MESH" or "_Shrub_" not in o.name:
        continue
    if o.data.name not in copies:
        copies[o.data.name] = o.data.copy()
    o.data = copies[o.data.name]
for me in copies.values():
    is_leaf = any(m and "leav" in m.name.lower() for m in me.materials)
    if is_leaf:
        thin_mesh(me, 0.15, seed=7)
    else:
        n = len(me.polygons)
        if n > 1500:
            # find an object using it to apply modifier
            obj = next(o for o in bpy.context.scene.objects if o.type == "MESH" and o.data == me)
            mod = obj.modifiers.new("Decimate", "DECIMATE")
            mod.decimate_type = "COLLAPSE"; mod.ratio = 1500 / n
            mod.use_collapse_triangulate = True
            bpy.ops.object.select_all(action="DESELECT")
            obj.select_set(True); bpy.context.view_layer.objects.active = obj
            bpy.ops.object.modifier_apply(modifier=mod.name)
            obj.select_set(False)
            print("SHRUB_WOOD_DEC", me.name, n, "->1500", flush=True)

bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
bpy.ops.export_scene.gltf(
    filepath=GLB_OUT, export_format="GLB", export_yup=True,
    export_apply=True, export_cameras=False, export_lights=False,
    export_materials="EXPORT", export_image_format="JPEG",
    export_image_quality=60)
print("SHRUBS3_DONE MB=", round(os.path.getsize(GLB_OUT) / 1048576, 2), flush=True)
