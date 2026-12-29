import bpy
import bmesh
import numpy as np
import os

BLEND_OUT = r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia_upgraded.blend"
GLB_OUT = r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia.glb"

seen = set()
for o in bpy.context.scene.objects:
    if o.type != "MESH" or o.data.name in seen:
        continue
    leaf_idx = {i for i, m in enumerate(o.data.materials) if m and "leav" in m.name.lower()}
    if not leaf_idx:
        continue
    me = o.data
    n_leaf = sum(1 for p in me.polygons if p.material_index in leaf_idx)
    if n_leaf < 15000:
        continue
    seen.add(me.name)
    keep = 0.18 if n_leaf > 100000 else 0.30
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
    rng = np.random.default_rng(1234)
    dels = []
    for f in bm.faces:
        if f.material_index in leaf_idx and rng.random() > keep:
            dels.append(f)
    print("THIN2", me.name, "leaf faces", n_leaf, "delete", len(dels), flush=True)
    if dels:
        bmesh.ops.delete(bm, geom=dels, context="FACES_ONLY")
    bm.to_mesh(me); bm.free()

for m in list(bpy.data.materials):
    if m.users == 0:
        bpy.data.materials.remove(m)
bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
bpy.ops.export_scene.gltf(
    filepath=GLB_OUT, export_format="GLB", export_yup=True,
    export_apply=True, export_cameras=False, export_lights=False,
    export_materials="EXPORT", export_image_format="JPEG",
    export_image_quality=60)
print("FINAL_THIN2_DONE MB=", round(os.path.getsize(GLB_OUT) / 1048576, 2), flush=True)
