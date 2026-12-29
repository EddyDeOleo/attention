import bpy
import numpy as np

BLEND_OUT = r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia_upgraded.blend"
TILE_PNG = r"C:\Users\User\StillPoint\devpost\blender\downloads\textures\ComedorTile.png"


def srgb_lin(hexcol):
    h = hexcol.lstrip("#")
    vals = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    return tuple(v ** 2.2 for v in vals)


def make_tile_image():
    size = 512
    arr = np.full((size, size, 3), 0.93, dtype=np.float32)
    rng = np.random.default_rng(5)
    noise = rng.random((size // 32, size // 32)).astype(np.float32)
    big = np.repeat(np.repeat(noise, 32, axis=0), 32, axis=1)[:size, :size]
    arr *= (0.95 + 0.08 * big)[:, :, None]
    for k in range(0, size, 128):
        arr[max(0, k - 2):k + 2, :, :] *= 0.6
        arr[:, max(0, k - 2):k + 2, :] *= 0.6
    img = bpy.data.images.new("ComedorTile2", size, size, alpha=False)
    img.colorspace_settings.name = "sRGB"
    rgba = np.dstack([np.flipud(arr), np.ones((size, size), dtype=np.float32)])
    img.pixels.foreach_set(rgba.astype(np.float32).ravel())
    img.update()
    img.filepath_raw = TILE_PNG
    img.file_format = "PNG"
    img.save()
    img.pack()
    # verify pixels survived the save/pack
    px = list(img.pixels[:4])
    print("TILE_PX", [round(float(v), 3) for v in px], "packed=", img.packed_file is not None, flush=True)
    return img


def main():
    img = make_tile_image()
    mat = bpy.data.materials.get("Comedor_Floor_Tile")
    if mat and mat.use_nodes:
        for n in mat.node_tree.nodes:
            if n.bl_idname == "ShaderNodeTexImage":
                n.image = img
    wood = bpy.data.materials.get("Cafeteria_Wood")
    if wood and wood.use_nodes:
        wood.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (
            *srgb_lin("#A8743F"), 1.0)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
    print("INTERIOR_FIX_SAVED", flush=True)


main()
