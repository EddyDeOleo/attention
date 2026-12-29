import bpy
import numpy as np
from mathutils import Vector

BLEND_OUT = r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia_upgraded.blend"
TILE_PNG = r"C:\Users\User\StillPoint\devpost\blender\downloads\textures\ComedorTile.png"


def look_at(obj, target):
    d = Vector(target) - Vector(obj.location)
    obj.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


def regen_tile():
    size = 512
    arr = np.full((size, size, 3), 0.93, dtype=np.float32)
    rng = np.random.default_rng(5)
    noise = rng.random((size // 32, size // 32)).astype(np.float32)
    big = np.repeat(np.repeat(noise, 32, axis=0), 32, axis=1)[:size, :size]
    arr *= (0.95 + 0.08 * big)[:, :, None]
    for k in range(0, size, 128):
        arr[max(0, k - 2):k + 2, :, :] *= 0.45
        arr[:, max(0, k - 2):k + 2, :] *= 0.45
    img = bpy.data.images.get("ComedorTile2") or bpy.data.images.new("ComedorTile2", size, size, alpha=False)
    img.colorspace_settings.name = "sRGB"
    rgba = np.dstack([np.flipud(arr), np.ones((size, size), dtype=np.float32)])
    img.pixels.foreach_set(rgba.astype(np.float32).ravel())
    img.update()
    img.filepath_raw = TILE_PNG
    img.file_format = "PNG"
    img.save()
    img.pack()
    print("TILE_PX2", [round(float(v), 3) for v in list(img.pixels[:4])], flush=True)
    return img


def main():
    img = regen_tile()
    mat = bpy.data.materials.get("Comedor_Floor_Tile")
    if mat and mat.use_nodes:
        for n in mat.node_tree.nodes:
            if n.bl_idname == "ShaderNodeTexImage":
                n.image = img
            if n.bl_idname == "ShaderNodeMapping":
                n.inputs["Scale"].default_value = (7, 7, 1)
    # interior fill lights (render-only; GLB export excludes lights)
    for i, lx in enumerate((-16.5, -13.0, -9.5)):
        nm = f"Comedor_Light_{i}"
        lo = bpy.data.objects.get(nm)
        if not lo:
            ld = bpy.data.lights.new(nm, "AREA")
            ld.energy = 700
            ld.shape = "RECTANGLE"
            ld.size = 9
            ld.size_y = 3
            lo = bpy.data.objects.new(nm, ld)
            bpy.context.scene.collection.objects.link(lo)
            lo.location = (lx, 0, 3.3)
            lo.rotation_euler = (0, 0, 0)
        lo.data.use_shadow = False
        lo.data.energy = 900
    # camera tweaks
    ov = bpy.data.objects.get("Camera_Overview")
    if ov:
        ov.location = (38, 46, 34)
        look_at(ov, (0, 0, 1))
    ga = bpy.data.objects.get("Camera_Gallery")
    if ga:
        ga.location = (3.0, 8.0, 4.0)
        look_at(ga, (12.0, 9.9, 4.4))
    ci = bpy.data.objects.get("Camera_ComedorInterior")
    if ci:
        ci.location = (-8.6, 0.4, 0.75)
        look_at(ci, (-12.5, 0.0, 0.55))
        ci.data.lens = 32
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
    print("FINAL_FIX_SAVED", flush=True)


main()
