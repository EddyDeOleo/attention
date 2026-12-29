import bpy
import bmesh
import numpy as np
import os
from mathutils import Vector, Matrix

BLEND_OUT = r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia_upgraded.blend"
GLB_OUT = r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia.glb"
TEX_DIR = r"C:\Users\User\StillPoint\devpost\blender\downloads\textures"
CHILD_GLB = r"C:\Users\User\StillPoint\devpost\blender\downloads\mpfb_out\child.glb"


def srgb_lin(hexcol):
    h = hexcol.lstrip("#")
    vals = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    return tuple(v ** 2.2 for v in vals)


def flat_mat(name, hexcol, roughness=0.65, metallic=0.0):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*srgb_lin(hexcol), 1.0)
    b.inputs["Roughness"].default_value = roughness
    b.inputs["Metallic"].default_value = metallic
    return m


def box(name, loc, dims, mat=None, rot=None):
    bpy.ops.mesh.primitive_cube_add(location=loc)
    o = bpy.context.active_object
    o.name = name
    o.dimensions = dims
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if rot is not None:
        o.rotation_euler = rot
    if mat:
        o.data.materials.append(mat)
    return o


def join_parts(parts, name, mat=None):
    parts = [p for p in parts if p]
    if not parts:
        return None
    bpy.ops.object.select_all(action="DESELECT")
    for p in parts:
        p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    out = bpy.context.active_object
    out.name = name
    if mat:
        for i in range(len(out.data.materials)):
            out.data.materials[i] = mat
        if not out.data.materials:
            out.data.materials.append(mat)
    return out


def remove_north_door():
    doors = bpy.data.objects.get("Doors_All")
    if not doors:
        return
    bm = bmesh.new()
    bm.from_mesh(doors.data)
    kill = [f for f in bm.faces
            if 13.95 <= f.calc_center_median().x <= 15.45
            and -18.6 <= f.calc_center_median().y <= -18.05
            and -0.1 <= f.calc_center_median().z <= 2.35]
    bmesh.ops.delete(bm, geom=kill, context="FACES_ONLY")
    bm.to_mesh(doors.data)
    bm.free()
    print("NORTH_DOOR_REMOVED faces=", len(kill), flush=True)


def seg_x(parts, yc, xa, xb, z0, z1):
    parts.append(box("KinderWallSeg", ((xa + xb) / 2, yc, (z0 + z1) / 2), (xb - xa, 0.3, z1 - z0)))


def build_walls():
    for nm in ("Kinder_Body",):
        o = bpy.data.objects.get(nm)
        if o:
            bpy.data.objects.remove(o, do_unlink=True)
    parts = []
    # north wall (+Y, y=-18.55): two windows, no door
    seg_x(parts, -18.55, 7.4, 22.0, 0.0, 1.25)
    for xa, xb in ((7.4, 9.75), (11.25, 18.15), (19.65, 22.0)):
        seg_x(parts, -18.55, xa, xb, 1.25, 2.55)
    seg_x(parts, -18.55, 7.4, 22.0, 2.55, 3.2)
    # south wall (-Y, y=-25.45): door + two windows
    for xa, xb in ((7.4, 14.125), (15.275, 22.0)):
        seg_x(parts, -25.45, xa, xb, 0.0, 1.25)
    for xa, xb in ((7.4, 10.25), (11.75, 14.125), (15.275, 17.65), (19.15, 22.0)):
        seg_x(parts, -25.45, xa, xb, 1.25, 2.55)
    seg_x(parts, -25.45, 14.125, 15.275, 2.16, 2.55)
    seg_x(parts, -25.45, 7.4, 22.0, 2.55, 3.2)
    # west/east walls
    parts.append(box("KinderWallW", (7.55, -22.0, 1.6), (0.3, 6.6, 3.2)))
    parts.append(box("KinderWallE", (21.85, -22.0, 1.6), (0.3, 6.6, 3.2)))
    join_parts(parts, "Kinder_Walls", bpy.data.materials["Wall_Cream_PBR"])
    # pastel green wainscot inside
    green = flat_mat("Kinder_Wainscot_Green", "#9DBE9B", 0.8)
    wp = [box("WainsN", (14.7, -18.68, 0.55), (13.98, 0.04, 1.1)),
          box("WainsS1", (10.9, -25.32, 0.55), (6.4, 0.04, 1.1)),
          box("WainsS2", (18.5, -25.32, 0.55), (6.4, 0.04, 1.1)),
          box("WainsW", (7.72, -22.0, 0.55), (0.04, 6.56, 1.1)),
          box("WainsE", (21.68, -22.0, 0.55), (0.04, 6.56, 1.1))]
    join_parts(wp, "Kinder_Wainscot", green)
    # tiled floor (reuse comedor tile material)
    box("Kinder_Floor", (14.7, -22.0, 0.025), (14.0, 6.6, 0.05),
        bpy.data.materials.get("Comedor_Floor_Tile"))
    # louvered windows
    louvers = []
    for cx, wy in ((10.5, -18.55), (18.9, -18.55), (11.0, -25.45), (18.4, -25.45)):
        for zz in (1.37, 1.53, 1.69, 1.85, 2.01, 2.17, 2.33, 2.49):
            louvers.append(box("Louver", (cx, wy, zz), (1.42, 0.015, 0.17), rot=(0.65, 0, 0)))
    join_parts(louvers, "Kinder_Louvers", flat_mat("Louver_White", "#EDEAE2", 0.5, 0.2))
    print("KINDER_SHELL_DONE", flush=True)


def build_fence():
    iron = bpy.data.materials["Gate_Iron"]
    parts = []
    fy = -17.55
    for px in (7.6, 10.1, 12.6, 15.1, 17.6, 20.1, 21.8):
        parts.append(box("FencePost", (px, fy, 0.575), (0.06, 0.06, 1.15)))
    parts.append(box("FenceRailT", (14.7, fy, 1.08), (14.3, 0.04, 0.05)))
    parts.append(box("FenceRailM", (14.7, fy, 0.55), (14.3, 0.03, 0.04)))
    x = 7.75
    while x <= 21.65:
        parts.append(box("FencePicket", (round(x, 3), fy, 0.53), (0.022, 0.022, 1.02)))
        x += 0.18
    join_parts(parts, "Kinder_Fence", iron)
    print("FENCE_DONE", flush=True)


def make_chair_template(name, seat_hex):
    seat_m = flat_mat(name + "_Seat", seat_hex, 0.45)
    dark_m = flat_mat("ChildChair_Legs", "#33353A", 0.4, 0.6)
    parts = [box("CSeat", (0, 0, 0.29), (0.34, 0.34, 0.035), seat_m),
             box("CBack", (0, -0.16, 0.48), (0.34, 0.035, 0.4), seat_m)]
    for dx in (-0.14, 0.14):
        for dy in (-0.14, 0.14):
            parts.append(box("CLeg", (dx, dy, 0.135), (0.03, 0.03, 0.27), dark_m))
    tpl = join_parts(parts, name)
    bpy.ops.object.select_all(action="DESELECT")
    tpl.select_set(True)
    bpy.context.view_layer.objects.active = tpl
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return tpl


def place_copy(tpl, name, loc, yaw_deg):
    c = tpl.copy()
    bpy.context.scene.collection.objects.link(c)
    c.name = name
    c.location = loc
    c.rotation_euler = (0, 0, np.radians(yaw_deg))
    return c


def build_furniture():
    yellow = make_chair_template("ChildChair_Yellow_Tpl", "#F2C230")
    black = make_chair_template("ChildChair_Black_Tpl", "#26262A")
    cx, cy = 14.7, -22.2
    # hexagonal group table
    bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=0.95, radius2=0.95, depth=0.06,
                                    location=(cx, cy, 0.52))
    top = bpy.context.active_object
    top.name = "Kinder_HexTableTop"
    top.data.materials.append(flat_mat("Kinder_Table_Yellow", "#F2C230", 0.45))
    bpy.ops.mesh.primitive_cone_add(vertices=18, radius1=0.09, radius2=0.09, depth=0.44,
                                    location=(cx, cy, 0.27))
    leg = bpy.context.active_object
    leg.name = "Kinder_HexTableLeg"
    leg.data.materials.append(bpy.data.materials["Gate_Iron"])
    bpy.ops.mesh.primitive_cone_add(vertices=18, radius1=0.34, radius2=0.34, depth=0.03,
                                    location=(cx, cy, 0.065))
    base = bpy.context.active_object
    base.name = "Kinder_HexTableBase"
    base.data.materials.append(bpy.data.materials["Gate_Iron"])
    # six child chairs around, alternating colors
    for i, ang in enumerate((30, 90, 150, 210, 270, 330)):
        th = np.radians(ang)
        px, py = cx + 1.22 * np.cos(th), cy + 1.22 * np.sin(th)
        fx, fy = -np.cos(th), -np.sin(th)
        yaw = float(np.degrees(np.arctan2(fx, fy)))
        tpl = yellow if i % 2 == 0 else black
        place_copy(tpl, "Kinder_ChildChair", (float(px), float(py), 0.05), yaw)
    # stack of 3 black chairs near back (west) wall
    for i in range(3):
        place_copy(black, "Kinder_StackedChair", (8.75, -24.35, 0.05 + 0.16 * i), 15 + 10 * i)
    for tpl in (yellow, black):
        if tpl.name in bpy.data.objects:
            bpy.data.objects.remove(tpl, do_unlink=True)
    print("HEX_TABLE_CHAIRS_DONE", flush=True)
    build_shelf()


def build_shelf():
    wood = bpy.data.materials.get("Cafeteria_Wood") or flat_mat("Cafeteria_Wood", "#8A5A33", 0.55)
    sx = 21.5
    parts = [box("ShelfSide", (sx, -23.68, 0.55), (0.35, 0.04, 1.0)),
             box("ShelfSide", (sx, -20.32, 0.55), (0.35, 0.04, 1.0)),
             box("ShelfTop", (sx, -22.0, 1.03), (0.35, 3.4, 0.04)),
             box("ShelfBot", (sx, -22.0, 0.07), (0.35, 3.4, 0.04)),
             box("ShelfMid", (sx, -22.0, 0.55), (0.32, 3.32, 0.03)),
             box("ShelfBack", (21.66, -22.0, 0.55), (0.02, 3.4, 1.0))]
    join_parts(parts, "Kinder_Bookshelf", wood)
    palette = ["#C0392B", "#2471A3", "#229954", "#F1C40F", "#CA6F1E", "#7D3C98"]
    book_mats = [flat_mat(f"Book_{i}", c, 0.7) for i, c in enumerate(palette)]
    rng = np.random.default_rng(11)
    books = []
    for shelf_z in (0.09, 0.565):
        y = -23.55
        while y < -20.55:
            th = float(rng.uniform(0.035, 0.065))
            bh = float(rng.uniform(0.26, 0.36))
            books.append(box("Book", (21.48, y + th / 2, shelf_z + bh / 2),
                             (0.22, th, bh), book_mats[int(rng.integers(0, len(book_mats)))]))
            y += th + float(rng.uniform(0.005, 0.03))
    join_parts(books, "Kinder_Books")
    bins = []
    bin_cols = [flat_mat("Bin_Red", "#C0392B", 0.5), flat_mat("Bin_Blue", "#2471A3", 0.5),
                flat_mat("Bin_Green", "#229954", 0.5)]
    bins.append(box("Bin", (21.48, -21.1, 0.70), (0.30, 0.5, 0.26), bin_cols[0]))
    bins.append(box("Bin", (21.48, -22.4, 0.70), (0.30, 0.5, 0.26), bin_cols[1]))
    bins.append(box("Bin", (21.2, -19.85, 0.18), (0.34, 0.5, 0.26), bin_cols[2]))
    bins.append(box("Bin", (21.2, -19.3, 0.18), (0.34, 0.5, 0.26), bin_cols[0]))
    join_parts(bins, "Kinder_Bins")
    print("SHELF_DONE", flush=True)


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
    "0": "01110 10001 10011 10101 11001 10001 01110", "1": "00100 01100 00100 00100 00100 00100 01110",
    "2": "01110 10001 00001 00110 01000 10000 11111", "3": "11111 00010 00100 00010 00001 10001 01110",
    "4": "00010 00110 01010 10010 11111 00010 00010", "5": "11111 10000 11110 00001 00001 10001 01110",
    "6": "00110 01000 10000 11110 10001 10001 01110", "7": "11111 00001 00010 00100 01000 01000 01000",
    "8": "01110 10001 10001 01110 10001 10001 01110", "9": "01110 10001 10001 01111 00001 00010 01100",
    "m": "00000 00000 11010 10101 10101 10101 10101", "i": "00100 00000 01100 00100 00100 00100 01110",
    "s": "00000 00000 01111 10000 01110 00001 11110", "t": "00100 00100 01110 00100 00100 00101 00110",
    "r": "00000 00000 10110 11001 10000 10000 10000", "a": "00000 00000 01110 00001 01111 10001 01111",
    "b": "10000 10000 11110 10001 10001 10001 11110", "j": "00010 00000 00110 00010 00010 10010 01100",
    "o": "00000 00000 01110 10001 10001 10001 01110",
}


def draw_text(arr, s, x0, y0, px, color):
    cx = x0
    for ch in s:
        if ch == " ":
            cx += 4 * px
            continue
        g = FONT.get(ch)
        if g:
            rows = g.split()
            for r, row in enumerate(rows):
                for c, bit in enumerate(row):
                    if bit == "1":
                        arr[y0 + r * px:y0 + (r + 1) * px, cx + c * px:cx + (c + 1) * px] = color
        cx += 6 * px
    return cx - x0


def text_w(s, px):
    return len(s) * 6 * px - px


def make_image(name, arr, fname):
    h, w = arr.shape[0], arr.shape[1]
    img = bpy.data.images.get(name) or bpy.data.images.new(name, w, h, alpha=False)
    img.colorspace_settings.name = "sRGB"
    rgba = np.dstack([np.flipud(arr), np.ones((h, w), dtype=np.float32)])
    img.pixels.foreach_set(np.clip(rgba, 0, 1).astype(np.float32).ravel())
    img.update()
    img.filepath_raw = os.path.join(TEX_DIR, fname)
    img.file_format = "PNG"
    img.save()
    img.pack()
    print("POSTER_IMG", name, [round(float(v), 3) for v in list(img.pixels[:4])], flush=True)
    return img


def poster_mat(name, img):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.85
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    return m


def build_posters():
    os.makedirs(TEX_DIR, exist_ok=True)
    # ABC strip 1024x128
    arr = np.full((128, 1024, 3), 0.98, dtype=np.float32)
    pastel = [(0.98, 0.85, 0.84), (0.84, 0.96, 0.89), (0.84, 0.92, 0.98),
              (0.99, 0.97, 0.90), (0.99, 0.92, 0.82)]
    letters = "ABCDEFGHIJKLMNÑOPQRSTUVWXYZ"
    letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    bw = 1024 / 26
    for i, ch in enumerate(letters):
        x0 = int(i * bw)
        arr[:, x0:int((i + 1) * bw)] = pastel[i % len(pastel)]
        arr[:, int((i + 1) * bw) - 2:int((i + 1) * bw)] = (0.75, 0.75, 0.75)
        gw = 5 * 5
        draw_text(arr, ch, x0 + int((bw - gw) / 2), 44, 5, (0.15, 0.22, 0.32))
    abc_img = make_image("PosterABC", arr, "KinderABC.png")
    # number chart 512x640
    arr = np.full((640, 512, 3), 0.99, dtype=np.float32)
    cols = [(0.85, 0.25, 0.2), (0.15, 0.45, 0.75), (0.15, 0.6, 0.3), (0.95, 0.7, 0.1), (0.6, 0.3, 0.75)]
    for r in range(5):
        for c in range(2):
            n = r * 2 + c + 1
            x0, y0 = c * 256, r * 128
            arr[y0:y0 + 128, x0:x0 + 256] = np.array(cols[n % 5]) * 0.12 + arr[y0:y0 + 128, x0:x0 + 256] * 0.88
            arr[y0:y0 + 128, x0 + 253:x0 + 256] = (0.8, 0.8, 0.8)
            arr[y0 + 125:y0 + 128, x0:x0 + 256] = (0.8, 0.8, 0.8)
            s = str(n)
            gw = text_w(s, 11)
            draw_text(arr, s, x0 + int((256 - gw) / 2), y0 + 24, 11, cols[n % 5])
    num_img = make_image("PosterNumbers", arr, "KinderNumbers.png")
    # Mis trabajos board 640x320
    arr = np.full((320, 640, 3), (0.78, 0.62, 0.42), dtype=np.float32)
    rng = np.random.default_rng(3)
    speckle = rng.random((320, 640, 1)).astype(np.float32)
    arr = np.clip(arr * (0.9 + 0.2 * speckle), 0, 1)
    draw_text(arr, "Mis trabajos", 24, 18, 5, (0.25, 0.15, 0.08))
    paper_cols = [(0.98, 0.98, 0.96), (0.95, 0.97, 0.9), (0.97, 0.93, 0.85)]
    for i, (px0, py0, pw, ph) in enumerate([(30, 90, 130, 170), (200, 80, 120, 150),
                                           (360, 95, 140, 175), (510, 85, 110, 160),
                                           (120, 235, 150, 70), (330, 240, 160, 65)]):
        arr[py0:py0 + ph, px0:px0 + pw] = paper_cols[i % 3]
        for k in range(3):
            ly = py0 + 20 + k * 40
            arr[ly:ly + 6, px0 + 12:px0 + pw - 12 - k * 18] = (0.3, 0.45, 0.7)
        arr[py0 + ph - 22:py0 + ph - 14, px0 + 12:px0 + pw - 40] = (0.75, 0.3, 0.25)
    trab_img = make_image("PosterTrabajos", arr, "KinderTrabajos.png")
    # poster boards (thin boxes; texture on all faces, readable face toward room)
    box("Poster_ABC", (14.7, -18.67, 2.62), (6.0, 0.03, 0.55), poster_mat("Poster_ABC_Mat", abc_img))
    box("Poster_Numbers", (7.74, -23.5, 1.95), (0.03, 0.95, 1.15), poster_mat("Poster_Numbers_Mat", num_img))
    box("Poster_Trabajos", (7.74, -20.4, 1.9), (0.03, 2.4, 1.15), poster_mat("Poster_Trabajos_Mat", trab_img))
    print("POSTERS_DONE", flush=True)


def smoothstep(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def tint_child(me):
    top = srgb_lin("#D64541"); bot = srgb_lin("#2C3E70")
    xs = [v.co.x for v in me.vertices]; zs = [v.co.z for v in me.vertices]
    zmin, zmax = min(zs), max(zs); H = zmax - zmin
    cx = (min(xs) + max(xs)) / 2
    waist = zmin + 0.52 * H
    attr = me.color_attributes.get("Col") or me.color_attributes.new(name="Col", domain="POINT", type="FLOAT_COLOR")
    for i, v in enumerate(me.vertices):
        w = max(smoothstep(waist - 0.07 * H, waist + 0.07 * H, v.co.z),
                smoothstep(0.20 * H, 0.26 * H, abs(v.co.x - cx)) * smoothstep(zmin + 0.36 * H, zmin + 0.46 * H, v.co.z))
        attr.data[i].color = (bot[0] + (top[0] - bot[0]) * w,
                              bot[1] + (top[1] - bot[1]) * w,
                              bot[2] + (top[2] - bot[2]) * w, 1.0)
    m = bpy.data.materials.new("Child_VCol")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.7
    vc = nt.nodes.new("ShaderNodeVertexColor")
    vc.layer_name = "Col"
    nt.links.new(vc.outputs["Color"], nt.nodes["Principled BSDF"].inputs["Base Color"])
    me.materials.clear()
    me.materials.append(m)
    for p in me.polygons:
        p.material_index = 0


def place_children():
    if not os.path.exists(CHILD_GLB):
        print("CHILD_SKIP no template", flush=True)
        return
    before = set(bpy.context.scene.objects)
    bpy.ops.import_scene.gltf(filepath=CHILD_GLB)
    tpl = [o for o in bpy.context.scene.objects if o not in before and o.type == "MESH"]
    for o in tpl:
        if "casualsuit" in o.name.lower():
            o.data = o.data.copy()
            tint_child(o.data)
    # template bbox/height
    def group_h(objs):
        zs = []
        for o in objs:
            for c in o.bound_box:
                zs.append((o.matrix_world @ Vector(c)).z)
        return max(zs) - min(zs), min(zs)
    H, z0 = group_h(tpl)
    spots = [
        ("KinderChild_1", (15.37, -21.03, 0.05), 210.0, 1.04),
        ("KinderChild_2", (20.65, -22.9, 0.05), 90.0, 0.97),
    ]
    for name, loc, yaw, target_h in spots:
        s = target_h / H if H > 1e-6 else 1.0
        base = Matrix.Translation(Vector(loc)) @ Matrix.Rotation(np.radians(yaw), 4, "Z") @ Matrix.Diagonal((s, s, s, 1.0))
        # center template at its footprint center, base at z0
        cs = []
        for o in tpl:
            for c in o.bound_box:
                cs.append(o.matrix_world @ Vector(c))
        cx = (min(c.x for c in cs) + max(c.x for c in cs)) / 2
        cy = (min(c.y for c in cs) + max(c.y for c in cs)) / 2
        inv = Matrix.Translation(Vector((-cx, -cy, -z0)))
        for o in tpl:
            c = o.copy()
            bpy.context.scene.collection.objects.link(c)
            c.name = name
            c.matrix_world = base @ inv @ o.matrix_world
        print("CHILD_PLACED", name, loc, target_h, flush=True)
    for o in tpl:
        if o.name in bpy.data.objects:
            bpy.data.objects.remove(o, do_unlink=True)


def add_camera():
    nm = "Camera_KinderInterior"
    if bpy.data.objects.get(nm):
        return
    cam_data = bpy.data.cameras.new(nm)
    cam = bpy.data.objects.new(nm, cam_data)
    bpy.context.scene.collection.objects.link(cam)
    cam.location = (9.0, -24.7, 1.25)
    d = Vector((16.0, -20.8, 0.95)) - Vector(cam.location)
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    cam_data.lens = 28
    print("KINDER_CAM_DONE", flush=True)


def main():
    remove_north_door()
    build_walls()
    build_fence()
    build_furniture()
    build_posters()
    place_children()
    add_camera()
    for m in list(bpy.data.materials):
        if m.users == 0:
            bpy.data.materials.remove(m)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
    bpy.ops.export_scene.gltf(
        filepath=GLB_OUT, export_format="GLB", export_yup=True,
        export_apply=True, export_cameras=False, export_lights=False,
        export_materials="EXPORT", export_image_format="JPEG",
        export_image_quality=85)
    print("KINDER_DONE MB=", round(os.path.getsize(GLB_OUT) / 1048576, 2), flush=True)


main()



