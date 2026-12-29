import bpy
import numpy as np
import os

BLEND_OUT = r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia_upgraded.blend"
GLB_OUT = r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia.glb"
TMP = r"C:\Users\User\StillPoint\devpost\blender\textures_final"
os.makedirs(TMP, exist_ok=True)

# images used by the World (HDRI) stay untouched: not exported to GLB
world_imgs = set()
if bpy.context.scene.world and bpy.context.scene.world.node_tree:
    for n in bpy.context.scene.world.node_tree.nodes:
        if hasattr(n, "image") and n.image:
            world_imgs.add(n.image.name)

replacement = {}
for img in list(bpy.data.images):
    if img.name == "Render Result" or img.name in world_imgs:
        continue
    w, h = img.size
    m = max(w, h)
    limit = 1024 if img.name.startswith("Poster") else 512
    if m <= limit:
        continue
    key = (os.path.basename(img.filepath_raw) if img.filepath_raw else img.name, w, h)
    if key in replacement:
        replacement[img.name] = replacement[key]
        print("DEDUP", img.name, "->", replacement[key].name, flush=True)
        continue
    nw, nh = max(1, int(w * limit / m)), max(1, int(h * limit / m))
    tmp = bpy.data.images.new(img.name + "_s512", w, h, alpha=True)
    tmp.colorspace_settings.name = img.colorspace_settings.name
    px = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    tmp.pixels.foreach_set(px)
    tmp.update()
    tmp.scale(nw, nh)
    path = os.path.join(TMP, tmp.name.replace("/", "_") + ".png")
    tmp.filepath_raw = path
    try:
        tmp.file_format = "PNG"
    except Exception:
        pass
    tmp.save()
    tmp.pack()
    replacement[img.name] = tmp
    replacement[key] = tmp
    print("NEW512", img.name, w, h, "->", nw, nh, "packedKB",
          len(tmp.packed_file.data) // 1024 if tmp.packed_file else 0, flush=True)

# rewire all material nodes to replacement images
for mat in bpy.data.materials:
    if not mat.use_nodes or not mat.node_tree:
        continue
    for n in mat.node_tree.nodes:
        if hasattr(n, "image") and n.image and n.image.name in replacement:
            n.image = replacement[n.image.name]

for img in list(bpy.data.images):
    if img.name in replacement and img.users == 0 and img.name not in world_imgs:
        bpy.data.images.remove(img)

bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
bpy.ops.export_scene.gltf(
    filepath=GLB_OUT, export_format="GLB", export_yup=True,
    export_apply=False, export_cameras=False, export_lights=False,
    export_materials="EXPORT", export_image_format="JPEG",
    export_image_quality=60,
    export_animations=True, export_animation_mode="ACTIONS", export_force_sampling=True)
print("FIXPACK2_DONE", flush=True)
