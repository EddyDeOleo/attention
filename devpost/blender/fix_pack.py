import bpy
import os

BLEND_OUT = r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia_upgraded.blend"
GLB_OUT = r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia.glb"
TMP = r"C:\Users\User\StillPoint\devpost\blender\textures_final"
os.makedirs(TMP, exist_ok=True)

for img in list(bpy.data.images):
    if img.name == "Render Result":
        continue
    w, h = img.size
    m = max(w, h)
    if m <= 512:
        continue
    before = len(img.packed_file.data) if img.packed_file else 0
    img.scale(max(1, int(w * 512 / m)), max(1, int(h * 512 / m)))
    path = os.path.join(TMP, img.name.replace("/", "_") + ".png")
    img.filepath_raw = path
    try:
        img.file_format = "PNG"
    except Exception:
        pass
    img.save()
    img.pack()
    after = len(img.packed_file.data) if img.packed_file else 0
    print("REPACK", img.name, w, h, "->512 packedKB", before // 1024, "->", after // 1024, flush=True)

bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
bpy.ops.export_scene.gltf(
    filepath=GLB_OUT, export_format="GLB", export_yup=True,
    export_apply=True, export_cameras=False, export_lights=False,
    export_materials="EXPORT", export_image_format="JPEG",
    export_image_quality=60)
print("FIXPACK_DONE", flush=True)
