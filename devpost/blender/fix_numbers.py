import bpy
import numpy as np
import os

TEX_DIR = r"C:\Users\User\StillPoint\devpost\blender\downloads\textures"
DIGITS = {
    "1": "00100 01100 00100 00100 00100 00100 01110", "2": "01110 10001 00001 00110 01000 10000 11111",
    "3": "11111 00010 00100 00010 00001 10001 01110", "4": "00010 00110 01010 10010 11111 00010 00010",
    "5": "11111 10000 11110 00001 00001 10001 01110", "6": "00110 01000 10000 11110 10001 10001 01110",
    "7": "11111 00001 00010 00100 01000 01000 01000", "8": "01110 10001 10001 01110 10001 10001 01110",
    "9": "01110 10001 10001 01111 00001 00010 01100", "0": "01110 10001 10011 10101 11001 10001 01110",
}


def draw(arr, s, x0, y0, px, color):
    cx = x0
    for ch in s:
        g = DIGITS.get(ch)
        if g:
            for r, row in enumerate(g.split()):
                for c, bit in enumerate(row):
                    if bit == "1":
                        arr[y0 + r * px:y0 + (r + 1) * px, cx + c * px:cx + (c + 1) * px] = color
        cx += 6 * px


arr = np.full((640, 512, 3), 0.99, dtype=np.float32)
cols = [(0.8, 0.18, 0.14), (0.1, 0.38, 0.7), (0.1, 0.52, 0.24), (0.92, 0.62, 0.05), (0.5, 0.22, 0.68)]
for r in range(5):
    for c in range(2):
        n = r * 2 + c + 1
        x0, y0 = c * 256, r * 128
        arr[y0:y0 + 128, x0:x0 + 256] = np.array(cols[n % 5]) * 0.45 + arr[y0:y0 + 128, x0:x0 + 256] * 0.55
        arr[y0:y0 + 128, x0 + 248:x0 + 256] = (0.35, 0.35, 0.35)
        arr[y0 + 120:y0 + 128, x0:x0 + 256] = (0.35, 0.35, 0.35)
        s = str(n)
        px = 16
        gw = len(s) * 6 * px - px
        draw(arr, s, x0 + int((256 - gw) / 2), y0 + 10, px, (0.08, 0.08, 0.1))

old = bpy.data.images.get("PosterNumbers")
if old:
    bpy.data.images.remove(old)
img = bpy.data.images.new("PosterNumbers", 512, 640, alpha=False)
img.colorspace_settings.name = "sRGB"
rgba = np.dstack([np.flipud(arr), np.ones((640, 512), dtype=np.float32)])
img.pixels.foreach_set(np.clip(rgba, 0, 1).astype(np.float32).ravel())
img.update()
img.filepath_raw = os.path.join(TEX_DIR, "KinderNumbers.png")
img.file_format = "PNG"
img.save()
img.pack()
m = bpy.data.materials.get("Poster_Numbers_Mat")
for n in m.node_tree.nodes:
    if n.bl_idname == "ShaderNodeTexImage":
        n.image = img
bpy.ops.wm.save_as_mainfile(filepath=r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia_upgraded.blend")
print("NUMBERS_V3_DONE", flush=True)
