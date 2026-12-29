import bpy
import bmesh
import numpy as np
import os

BLEND_OUT = r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia_upgraded.blend"
GLB_OUT = r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia.glb"


def thin_mesh(me, keep=0.55, cell=0.16):
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
    dels = []
    for f in bm.faces:
        c = f.calc_center_median()
        ix = int(np.floor(c.x / cell)); iy = int(np.floor(c.y / cell)); iz = int(np.floor(c.z / cell))
        h = ((ix * 73856093) ^ (iy * 19349663) ^ (iz * 83492791)) % 1000 / 1000.0
        if h > keep:
            dels.append(f)
    print("THIN_FINAL", me.name, "del", len(dels), "of", len(bm.faces), flush=True)
    if dels:
        bmesh.ops.delete(bm, geom=dels, context="FACES_ONLY")
    bm.to_mesh(me); bm.free()


seen = set()
for o in bpy.context.scene.objects:
    if o.type != "MESH" or o.data.name in seen:
        continue
    leaf_mats = {i for i, m in enumerate(o.data.materials) if m and "leav" in m.name.lower()}
    if not leaf_mats:
        continue
    seen.add(o.data.name)
    # thin only leaf-material faces: temporarily delete others? instead thin all faces of leaf meshes:
    thin_mesh(o.data, keep=0.55, cell=0.16 if "Crown" in o.name or "Tree" in o.name else 0.09)

for img in list(bpy.data.images):
    w, h = img.size
    m = max(w, h)
    if m > 512 and img.name != "Render Result":
        img.scale(max(1, int(w * 512 / m)), max(1, int(h * 512 / m)))
        print("DOWN512_ALL", img.name, w, h, flush=True)

for m in list(bpy.data.materials):
    if m.users == 0:
        bpy.data.materials.remove(m)
bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
bpy.ops.export_scene.gltf(
    filepath=GLB_OUT, export_format="GLB", export_yup=True,
    export_apply=True, export_cameras=False, export_lights=False,
    export_materials="EXPORT", export_image_format="JPEG",
    export_image_quality=60)
print("FINAL_SIZE_MB", round(os.path.getsize(GLB_OUT) / 1048576, 2), flush=True)
print("FINAL_SIZE_DONE", flush=True)
