import bpy
import numpy as np
import os

TEX_DIR = r"C:\Users\User\StillPoint\devpost\blender\downloads\textures"
BLEND_OUT = r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia_upgraded.blend"

FONT = {
    "A": "01110 10001 10001 11111 10001 10001 10001", "B": "11110 10001 10001 11110 10001 10001 11110",
    "C": "01110 10001 10000 10000 10000 10001 01110", "D": "11100 10010 10001 10001 10001 10010 11100",
    "E": "11111 10000 10000 11110 10000 10000 11111", "F": "11111 10000 10000 11110 10000 10000 10000",
    "G": "01110 10001 10000 10111 10001 10001 01111", "H": "10001 10001 10001 11111 10001 10001 10001",
    "I": "01110 00100 00100 00100 00100 00100 01110", "J": "00111 00010 00010 00010 00010 10010 01100",
    "K": "10001 10010 10100 11000 10100 10010 10001", "L": "10000 10000 10000 10000 10000 10000 11111",
    "M": "10001 11011 10101 10101 10001 10001 10001", "N": "10001 11001 10101 10011 10001 10001 10001",
    "O": "01110 10001 10001 10001 10001 10001 01110", "P": "11110 10001 10001 11110 10000 10000 10000",
    "Q": "01110 10001 10001 10001 10101 10010 01101", "R": "11110 10001 10001 11110 10100 10010 10001",
    "S": "01111 10000 10000 01110 00001 00001 11110", "T": "11111 00100 00100 00100 00100 00100 00100",
    "U": "10001 10001 10001 10001 10001 10001 01110", "V": "10001 10001 10001 10001 10001 01010 00100",
    "W": "10001 10001 10001 10101 10101 10101 01010", "X": "10001 01010 00100 00100 00100 01010 10001",
    "Y": "10001 10001 01010 00100 00100 00100 00100", "Z": "11111 00001 00010 00100 01000 10000 11111",
    "1": "00100 01100 00100 00100 00100 00100 01110", "2": "01110 10001 00001 00110 01000 10000 11111",
    "3": "11111 00010 00100 00010 00001 10001 01110", "4": "00010 00110 01010 10010 11111 00010 00010",
    "5": "11111 10000 11110 00001 00001 10001 01110", "6": "00110 01000 10000 11110 10001 10001 01110",
    "7": "11111 00001 00010 00100 01000 01000 01000", "8": "01110 10001 10001 01110 10001 10001 01110",
    "9": "01110 10001 10001 01111 00001 00010 01100", "0": "01110 10001 10011 10101 11001 10001 01110",
}


def draw_text(arr, s, x0, y0, px, color):
    cx = x0
    for ch in s:
        g = FONT.get(ch)
        if g:
            for r, row in enumerate(g.split()):
                for c, bit in enumerate(row):
                    if bit == "1":
                        arr[y0 + r * px:y0 + (r + 1) * px, cx + c * px:cx + (c + 1) * px] = color
        cx += 6 * px


def make_image(name, arr, fname):
    old = bpy.data.images.get(name)
    if old:
        bpy.data.images.remove(old)
    h, w = arr.shape[0], arr.shape[1]
    img = bpy.data.images.new(name, w, h, alpha=False)
    img.colorspace_settings.name = "sRGB"
    rgba = np.dstack([np.flipud(arr), np.ones((h, w), dtype=np.float32)])
    img.pixels.foreach_set(np.clip(rgba, 0, 1).astype(np.float32).ravel())
    img.update()
    img.filepath_raw = os.path.join(TEX_DIR, fname)
    img.file_format = "PNG"
    img.save()
    img.pack()
    return img


def set_poster_image(mat_name, img):
    m = bpy.data.materials.get(mat_name)
    if m:
        for n in m.node_tree.nodes:
            if n.bl_idname == "ShaderNodeTexImage":
                n.image = img


def main():
    # ABC strip: pre-rotate 90deg (cube -Y face UV runs rotated)
    arr = np.full((128, 1024, 3), 0.98, dtype=np.float32)
    pastel = [(0.96, 0.72, 0.70), (0.62, 0.88, 0.72), (0.60, 0.80, 0.96),
              (0.98, 0.90, 0.62), (0.98, 0.80, 0.55)]
    letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    bw = 1024 / 26
    for i, ch in enumerate(letters):
        x0 = int(i * bw)
        arr[:, x0:int((i + 1) * bw)] = pastel[i % len(pastel)]
        arr[:, int((i + 1) * bw) - 2:int((i + 1) * bw)] = (0.55, 0.55, 0.55)
        gw = 5 * 7
        draw_text(arr, ch, x0 + int((bw - gw) / 2), 38, 7, (0.10, 0.15, 0.25))
    arr_r = np.rot90(arr, k=1)
    abc_img = make_image("PosterABC", arr_r, "KinderABC.png")
    set_poster_image("Poster_ABC_Mat", abc_img)
    print("ABC_ROTATED", arr_r.shape, flush=True)
    # numbers: stronger contrast
    arr = np.full((640, 512, 3), 0.99, dtype=np.float32)
    cols = [(0.8, 0.18, 0.14), (0.1, 0.38, 0.7), (0.1, 0.52, 0.24), (0.92, 0.62, 0.05), (0.5, 0.22, 0.68)]
    for r in range(5):
        for c in range(2):
            n = r * 2 + c + 1
            x0, y0 = c * 256, r * 128
            arr[y0:y0 + 128, x0:x0 + 256] = np.array(cols[n % 5]) * 0.30 + arr[y0:y0 + 128, x0:x0 + 256] * 0.70
            arr[y0:y0 + 128, x0 + 250:x0 + 256] = (0.45, 0.45, 0.45)
            arr[y0 + 122:y0 + 128, x0:x0 + 256] = (0.45, 0.45, 0.45)
            s = str(n)
            gw = len(s) * 6 * 15 - 15
            draw_text(arr, s, x0 + int((256 - gw) / 2), y0 + 16, 15, tuple(v * 0.75 for v in cols[n % 5]))
    num_img = make_image("PosterNumbers", arr, "KinderNumbers.png")
    set_poster_image("Poster_Numbers_Mat", num_img)
    print("NUMBERS_V2", flush=True)
    # roof underside lift a touch more
    rm = bpy.data.materials.get("Paint_Red_PBR")
    if rm and rm.use_nodes:
        b = rm.node_tree.nodes["Principled BSDF"]
        try:
            b.inputs["Emission Strength"].default_value = 0.6
        except Exception:
            pass
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
    print("KINDER4_SAVED", flush=True)


main()
