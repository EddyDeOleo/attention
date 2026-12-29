import bpy
import numpy as np
import os
from mathutils import Vector, Matrix

BLEND_OUT = r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia_upgraded.blend"
GLB_OUT = r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia.glb"
TEX_DIR = r"C:\Users\User\StillPoint\devpost\blender\downloads\textures"
PH_DIR = r"C:\Users\User\StillPoint\devpost\blender\downloads\models_ph"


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


def rebuild_galleries_v3():
    for o in list(bpy.context.scene.objects):
        if o.name.startswith("Gallery_"):
            bpy.data.objects.remove(o, do_unlink=True)
    sky = bpy.data.materials["Trim_SkyBlue_PBR"]
    slabm = bpy.data.materials["Roof_Slab_Sky_PBR"]
    cream = bpy.data.materials["Wall_Cream_PBR"]
    patio = bpy.data.materials.get("Ground_Patio_PBR")
    rail = flat_mat("Rail_White", "#E8ECEE", 0.35, metallic=0.8)
    for bname, cy, side in (("Primaria", 14.0, -1), ("Apoyo", 2.0, +1), ("Oficina", -10.0, -1)):
        face_y = cy + side * 3.6
        x0, x1 = 8.6, 21.0
        L = x1 - x0
        cx = (x0 + x1) / 2
        # ground slab: wide terrace, flush pavement top at z=0.05
        box(f"Gallery_GroundSlab_{bname}", (cx, face_y + side * 0.70, 0.025), (L + 0.3, 1.45, 0.05), patio)
        slabs = [box(f"{bname}_Slab2", (cx, face_y + side * 0.70, 3.29), (L + 0.3, 1.45, 0.18)),
                 box(f"{bname}_Slab3", (cx, face_y + side * 0.32, 6.49), (L + 0.3, 0.78, 0.18)),
                 box(f"{bname}_SlabR", (cx, face_y + side * 0.32, 9.69), (L + 0.3, 0.78, 0.18))]
        join_parts(slabs, f"Gallery_Slabs_{bname}", slabm)
        sky_parts, cream_parts, rail_parts = [], [], []
        col_g = face_y + side * 1.15   # ground columns (wide terrace)
        col_u = face_y + side * 0.56   # upper columns (0.70 m projection)
        for x in np.linspace(x0 + 0.3, x1 - 0.3, 7):
            sky_parts.append(box(f"{bname}_ColG", (float(x), col_g, 1.6), (0.3, 0.3, 3.2)))
            sky_parts.append(box(f"{bname}_ColU", (float(x), col_u, 6.4), (0.3, 0.3, 6.4)))
        sky_parts.append(box(f"{bname}_BeamG", (cx, col_g, 3.07), (L, 0.34, 0.45)))
        for zb in (6.2, 9.3):
            sky_parts.append(box(f"{bname}_GalBeam", (cx, col_u, zb + 0.22), (L, 0.34, 0.45)))
        for z0 in (3.2, 6.4):
            cream_parts.append(box(f"{bname}_Parapet", (cx, col_u, z0 + 0.28), (L, 0.14, 0.55)))
            # solid end return panels closing gallery ends (wall -> corner column)
            for xe in (x0 + 0.07, x1 - 0.07):
                cream_parts.append(box(f"{bname}_EndPanel", (xe, face_y + side * 0.42, z0 + 0.54), (0.14, 0.85, 1.08)))
            rail_parts.append(box(f"{bname}_RailTop", (cx, col_u, z0 + 1.08), (L, 0.05, 0.05)))
            rail_parts.append(box(f"{bname}_RailMid", (cx, col_u, z0 + 0.82), (L, 0.04, 0.04)))
            for x in np.arange(x0 + 0.4, x1, 0.85):
                rail_parts.append(box(f"{bname}_Baluster", (float(x), col_u, z0 + 0.815), (0.03, 0.03, 0.53)))
        join_parts(sky_parts, f"Gallery_Sky_{bname}", sky)
        join_parts(cream_parts, f"Gallery_Parapet_{bname}", cream)
        join_parts(rail_parts, f"Gallery_Rails_{bname}", rail)
        print("GALLERY_V3", bname, "col_g=", round(col_g, 2), "col_u=", round(col_u, 2), flush=True)


def corridor_adjust():
    def set_y_dims(o, new_y):
        d = o.dimensions
        o.dimensions = (d.x, new_y, d.z)
        bpy.ops.object.select_all(action="DESELECT")
        o.select_set(True)
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)

    for base in ("Planter_Primaria_Front", "Planter_Primaria_Back"):
        set_y_dims(bpy.data.objects[base + "_Border"], 1.15)
        set_y_dims(bpy.data.objects[base + "_Soil"], 0.8)
    for base in ("Planter_Kinder_Front", "Planter_Kinder_Back"):
        set_y_dims(bpy.data.objects[base + "_Border"], 1.25)
        set_y_dims(bpy.data.objects[base + "_Soil"], 0.95)
        bench = bpy.data.objects.get(base + "_Bench_A")
        if bench:
            bench.location.y = -16.45
    for o in bpy.context.scene.objects:
        if o.name.startswith(("Tree_2_Crown", "Extra_Tree_Primaria_Crown")):
            o.scale = (o.scale.x * 0.9, o.scale.y * 0.9, o.scale.z * 0.9)
    print("CORRIDOR_V3_DONE", flush=True)


def shift_seated_students():
    dirs = {"Cafeteria_Student_S1": (-0.07, 0), "Cafeteria_Student_S2": (0.07, 0), "Cafeteria_Student_S3": (-0.07, 0)}
    for o in bpy.context.scene.objects:
        for pref, (dx, dy) in dirs.items():
            if o.name == pref or o.name.startswith(pref + "."):
                o.location.x += dx
                o.location.y += dy
    print("SEATED_SHIFTED", flush=True)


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
    "o": "00000 00000 01110 10001 10001 10001 01110", "c": "00000 00000 01110 10000 10000 10001 01110",
}


def draw_text(arr, s, x0, y0, px, color):
    cx = x0
    for ch in s:
        if ch == " ":
            cx += 4 * px
            continue
        g = FONT.get(ch)
        if g:
            for r, row in enumerate(g.split()):
                for c, bit in enumerate(row):
                    if bit == "1":
                        arr[y0 + r * px:y0 + (r + 1) * px, cx + c * px:cx + (c + 1) * px] = color
        cx += 6 * px


def downscale3(arr):
    h, w = arr.shape[0], arr.shape[1]
    return arr.reshape(h // 3, 3, w // 3, 3, 3).mean(axis=(1, 3))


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


def posters_hires():
    # ABC strip (supersampled, pre-rotated for cube south face as before)
    arr = np.full((384, 3072, 3), 0.98, dtype=np.float32)
    pastel = [(0.96, 0.72, 0.70), (0.62, 0.88, 0.72), (0.60, 0.80, 0.96),
              (0.98, 0.90, 0.62), (0.98, 0.80, 0.55)]
    letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    bw = 3072 / 26
    for i, ch in enumerate(letters):
        x0 = int(i * bw)
        arr[:, x0:int((i + 1) * bw)] = pastel[i % len(pastel)]
        arr[:, int((i + 1) * bw) - 6:int((i + 1) * bw)] = (0.55, 0.55, 0.55)
        gw = 5 * 21
        draw_text(arr, ch, x0 + int((bw - gw) / 2), 114, 21, (0.10, 0.15, 0.25))
    abc_img = make_image("PosterABC", np.rot90(downscale3(arr), k=1), "KinderABC.png")
    set_poster_image("Poster_ABC_Mat", abc_img)
    # numbers chart
    arr = np.full((1920, 1536, 3), 0.99, dtype=np.float32)
    cols = [(0.8, 0.18, 0.14), (0.1, 0.38, 0.7), (0.1, 0.52, 0.24), (0.92, 0.62, 0.05), (0.5, 0.22, 0.68)]
    for r in range(5):
        for c in range(2):
            n = r * 2 + c + 1
            x0, y0 = c * 768, r * 384
            arr[y0:y0 + 384, x0:x0 + 768] = np.array(cols[n % 5]) * 0.45 + arr[y0:y0 + 384, x0:x0 + 768] * 0.55
            arr[y0:y0 + 384, x0 + 744:x0 + 768] = (0.35, 0.35, 0.35)
            arr[y0 + 360:y0 + 384, x0:x0 + 768] = (0.35, 0.35, 0.35)
            s = str(n)
            px = 45
            gw = len(s) * 6 * px - px
            draw_text(arr, s, x0 + int((768 - gw) / 2), y0 + 45, px, (0.08, 0.08, 0.1))
    num_img = make_image("PosterNumbers", downscale3(arr), "KinderNumbers.png")
    set_poster_image("Poster_Numbers_Mat", num_img)
    # Mis trabajos
    arr = np.full((960, 1920, 3), (0.78, 0.62, 0.42), dtype=np.float32)
    rng = np.random.default_rng(3)
    speckle = rng.random((960, 1920, 1)).astype(np.float32)
    arr = np.clip(arr * (0.9 + 0.2 * speckle), 0, 1)
    draw_text(arr, "Mis trabajos", 72, 48, 21, (0.22, 0.12, 0.06))
    paper_cols = [(0.99, 0.99, 0.97), (0.96, 0.98, 0.92), (0.98, 0.94, 0.86)]
    for i, (px0, py0, pw, ph) in enumerate([(90, 285, 390, 510), (600, 255, 360, 450),
                                           (1080, 300, 420, 525), (1530, 270, 330, 480),
                                           (360, 720, 450, 210), (990, 735, 480, 195)]):
        arr[py0:py0 + ph, px0:px0 + pw] = paper_cols[i % 3]
        for k in range(3):
            ly = py0 + 60 + k * 120
            arr[ly:ly + 20, px0 + 36:px0 + pw - 36 - k * 54] = (0.25, 0.42, 0.72)
        arr[py0 + ph - 66:py0 + ph - 42, px0 + 36:px0 + pw - 120] = (0.78, 0.25, 0.2)
    trab_img = make_image("PosterTrabajos", downscale3(arr), "KinderTrabajos.png")
    set_poster_image("Poster_Trabajos_Mat", trab_img)
    print("POSTERS_HIRES_DONE", flush=True)


def whiteboard_upgrade():
    arr = np.full((768, 1920, 3), (0.97, 0.97, 0.94), dtype=np.float32)
    arr[:24, :] = (0.18, 0.49, 0.32); arr[-24:, :] = (0.18, 0.49, 0.32)
    arr[:, :24] = (0.18, 0.49, 0.32); arr[:, -24:] = (0.18, 0.49, 0.32)
    draw_text(arr, "HOY ES LUNES", 90, 70, 24, (0.12, 0.35, 0.3))
    draw_text(arr, "AEIOU", 90, 210, 54, (0.12, 0.2, 0.45))
    draw_text(arr, "abc 123", 90, 480, 36, (0.2, 0.25, 0.4))
    yy, xx = np.mgrid[0:768, 0:1920]
    arr[(xx - 1620) ** 2 + (yy - 210) ** 2 < 90 ** 2] = (0.98, 0.8, 0.2)  # sun
    arr[450:630, 1410:1680] = (0.8, 0.65, 0.45)  # house body
    for k in range(6):
        arr[450 - 30 * k:450 - 30 * (k + 1) + 30, 1380 + 30 * k:1710 - 30 * k] = (0.75, 0.3, 0.2)
    arr[540:630, 1500:1590] = (0.45, 0.28, 0.15)  # door
    arr[(xx - 1080) ** 2 + (yy - 540) ** 2 < 72 ** 2] = (0.85, 0.25, 0.2)  # apple
    arr[420:470, 1072:1088] = (0.4, 0.25, 0.12)
    wb_img = make_image("PosterWhiteboard", downscale3(arr), "KinderWhiteboard.png")
    set_poster_image("Whiteboard_Mat", wb_img)
    wood = flat_mat("BoardFrame_Wood", "#7A4E2A", 0.6)
    parts = [box("WBF_V", (21.63, -23.64, 2.05), (0.05, 0.09, 1.19), wood),
             box("WBF_V", (21.63, -20.36, 2.05), (0.05, 0.09, 1.19), wood),
             box("WBF_H", (21.63, -22.0, 2.60), (0.05, 3.36, 0.09), wood),
             box("WBF_H", (21.63, -22.0, 1.50), (0.05, 3.36, 0.09), wood),
             box("WBTray", (21.56, -22.0, 1.44), (0.12, 3.0, 0.03), flat_mat("Tray_Metal", "#8A9099", 0.4, 0.7))]
    for nm, mc, my in (("MarkerR", "#C0392B", -22.7), ("MarkerB", "#2471A3", -22.45)):
        bpy.ops.mesh.primitive_cone_add(vertices=10, radius1=0.011, radius2=0.011, depth=0.13,
                                        location=(21.56, my, 1.478))
        o = bpy.context.active_object
        o.name = nm
        o.rotation_euler = (np.radians(90), 0, 0)
        o.data.materials.append(flat_mat(nm + "_Mat", mc, 0.5))
        parts.append(o)
    parts.append(box("Eraser", (21.56, -21.4, 1.472), (0.05, 0.13, 0.028), flat_mat("Eraser_Felt", "#3A3A3E", 0.9)))
    parts.append(box("EraserTop", (21.56, -21.4, 1.492), (0.05, 0.13, 0.012), wood))
    join_parts(parts, "Kinder_WhiteboardFrame")
    print("WHITEBOARD_UPGRADED", flush=True)


def ceiling_warm():
    m = bpy.data.materials.get("Kinder_CeilingMat")
    if m and m.use_nodes:
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (*srgb_lin("#F8F3E7"), 1.0)
        try:
            b.inputs["Emission Color"].default_value = (0.40, 0.35, 0.27, 1.0)
            b.inputs["Emission Strength"].default_value = 0.22
        except Exception:
            pass
    print("CEILING_WARM", flush=True)


def desk_angle():
    desk = bpy.data.objects.get("Kinder_TeacherDesk")
    if desk:
        desk.rotation_euler.z -= np.radians(12)
    chair = bpy.data.objects.get("Kinder_TeacherChair")
    if chair:
        chair.rotation_euler.z -= np.radians(12)
    print("DESK_ANGLED", flush=True)


def import_ph(mid):
    before = set(bpy.context.scene.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(PH_DIR, mid, mid + ".gltf"))
    return [o for o in bpy.context.scene.objects if o not in before and o.type == "MESH"]


def model_bbox(objs):
    cs = []
    for o in objs:
        for c in o.bound_box:
            cs.append(o.matrix_world @ Vector(c))
    mn = Vector((min(c.x for c in cs), min(c.y for c in cs), min(c.z for c in cs)))
    mx = Vector((max(c.x for c in cs), max(c.y for c in cs), max(c.z for c in cs)))
    return mn, mx


def place_model(objs, prefix, loc, yaw_deg, scale):
    mn, mx = model_bbox(objs)
    cx, cy = (mn.x + mx.x) / 2, (mn.y + mx.y) / 2
    if isinstance(scale, (int, float)):
        s = (scale, scale, scale)
    else:
        s = scale
    base = (Matrix.Translation(Vector(loc)) @ Matrix.Rotation(np.radians(yaw_deg), 4, "Z")
            @ Matrix.Diagonal((s[0], s[1], s[2], 1.0)))
    inv = Matrix.Translation(Vector((-cx, -cy, -mn.z)))
    out = []
    for o in objs:
        c = o.copy()
        bpy.context.scene.collection.objects.link(c)
        c.name = prefix
        c.matrix_world = base @ inv @ o.matrix_world
        out.append(c)
    return out


def uniform_scale_for(objs, target, axis="xy"):
    mn, mx = model_bbox(objs)
    dims = mx - mn
    cur = max(dims.x, dims.y) if axis == "xy" else dims.z
    return target / cur if cur > 1e-6 else 1.0


def rot_xy(x, y, yaw_deg):
    th = np.radians(yaw_deg)
    return (x * np.cos(th) - y * np.sin(th), x * np.sin(th) + y * np.cos(th))


def place_real_food():
    for o in list(bpy.context.scene.objects):
        if o.name.startswith("Cafeteria_TrayMeal"):
            bpy.data.objects.remove(o, do_unlink=True)
    tray_m = flat_mat("Tray_Red", "#B5452F", 0.5)
    plate = import_ph("carved_wooden_plate")
    bowl = import_ph("wooden_bowl_02")
    apple = import_ph("food_apple_01")
    banana = import_ph("bananas")
    spoon = import_ph("wooden_spoon")
    s_plate = uniform_scale_for(plate, 0.24)
    s_bowl = uniform_scale_for(bowl, 0.15)
    s_apple = uniform_scale_for(apple, 0.075)
    s_banana = uniform_scale_for(banana, 0.19)
    s_spoon = uniform_scale_for(spoon, 0.19)
    stew_m = flat_mat("Food_Beans", "#6B3A22", 0.7)

    def tray_base(center, yaw):
        box("Cafeteria_TrayBase", (center[0], center[1], center[2] + 0.009), (0.37, 0.27, 0.018),
            tray_m, rot=(0, 0, np.radians(yaw)))

    def item(tpl, s, tray_c, yaw, ox, oy, z, extra_yaw=0.0, prefix="Cafeteria_Food"):
        dx, dy = rot_xy(ox, oy, yaw)
        place_model(tpl, prefix, (tray_c[0] + dx, tray_c[1] + dy, z), yaw + extra_yaw, s)

    top = 0.838
    # hero demo tray (full meal)
    c = (-10.42, 5.9, 0.82); yw = -90
    tray_base(c, yw)
    item(plate, s_plate, c, yw, -0.07, 0.01, top)
    item(banana, s_banana, c, yw, -0.07, 0.01, top + 0.018, 20)
    item(bowl, s_bowl, c, yw, 0.10, 0.04, top)
    bx, by = rot_xy(0.10, 0.04, yw)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.055, location=(c[0] + bx, c[1] + by, top + 0.045))
    stew = bpy.context.active_object
    stew.name = "Cafeteria_StewMound"
    stew.scale = (1.0, 1.0, 0.5)
    stew.data.materials.append(stew_m)
    item(apple, s_apple, c, yw, 0.11, -0.08, top)
    item(spoon, s_spoon, c, yw, 0.03, -0.10, top + 0.004, 15)
    # tray 1 (simple): plate + apple on it + spoon
    c = (-10.0, 3.7, 0.82); yw = 90
    tray_base(c, yw)
    item(plate, s_plate, c, yw, -0.06, 0.0, top)
    item(apple, s_apple, c, yw, -0.06, 0.0, top + 0.02)
    item(spoon, s_spoon, c, yw, 0.05, -0.08, top + 0.004, -10)
    # tray 2: bowl + bananas + spoon
    c = (-15.45, -1.1, 0.82); yw = 90
    tray_base(c, yw)
    item(bowl, s_bowl, c, yw, 0.08, 0.02, top)
    item(banana, s_banana, c, yw, -0.07, -0.02, top + 0.004, -15)
    item(spoon, s_spoon, c, yw, 0.02, -0.10, top + 0.004, 25)
    for tpl in (plate, bowl, apple, banana, spoon):
        for o in tpl:
            bpy.data.objects.remove(o, do_unlink=True)
    print("REAL_FOOD_DONE", flush=True)


def place_real_shelf():
    for nm in ("Kinder_Bookshelf", "Kinder_Books", "Kinder_Bins"):
        o = bpy.data.objects.get(nm)
        if o:
            bpy.data.objects.remove(o, do_unlink=True)
    shelf = import_ph("Shelf_01")
    # squash-scale to preschool size: width 1.35 m, height 1.08 m, depth ~0.35 m; front (-Y native) -> -X world
    place_model(shelf, "Kinder_RealShelf", (21.5, -22.0, 0.05), -90, (1.35, 1.35, 0.52))
    for o in shelf:
        bpy.data.objects.remove(o, do_unlink=True)
    # books on three lower tiers + bins on fourth (tier board tops approx z .18/.40/.61, bins .83)
    palette = ["#C0392B", "#2471A3", "#229954", "#F1C40F", "#CA6F1E", "#7D3C98"]
    book_mats = [flat_mat(f"Book_{i}", c, 0.7) for i, c in enumerate(palette)]
    rng = np.random.default_rng(11)
    books = []
    for base_z in (0.18, 0.40, 0.61):
        y = -22.55
        while y < -21.5:
            th = float(rng.uniform(0.03, 0.055))
            bh = float(rng.uniform(0.14, 0.19))
            books.append(box("Book", (21.48, y + th / 2, base_z + bh / 2), (0.20, th, bh),
                             book_mats[int(rng.integers(0, len(book_mats)))]))
            y += th + float(rng.uniform(0.005, 0.025))
    join_parts(books, "Kinder_Books")
    bin_mats = [flat_mat("Bin_Red", "#C0392B", 0.5), flat_mat("Bin_Blue", "#2471A3", 0.5)]
    bins = [box("Bin", (21.48, -22.35, 0.89), (0.22, 0.45, 0.15), bin_mats[0]),
            box("Bin", (21.48, -21.75, 0.89), (0.22, 0.45, 0.15), bin_mats[1])]
    join_parts(bins, "Kinder_Bins")
    print("REAL_SHELF_DONE", flush=True)


def main():
    rebuild_galleries_v3()
    corridor_adjust()
    shift_seated_students()
    place_real_food()
    posters_hires()
    whiteboard_upgrade()
    ceiling_warm()
    desk_angle()
    place_real_shelf()
    # kinder interior camera: SW corner looking NE (shows shelf + table + ABC strip)
    ci = bpy.data.objects.get("Camera_KinderInterior")
    if ci:
        ci.location = (9.2, -24.8, 1.3)
        d = Vector((17.0, -21.2, 0.95)) - Vector(ci.location)
        ci.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
        ci.data.lens = 28
    for m in list(bpy.data.materials):
        if m.users == 0:
            bpy.data.materials.remove(m)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
    bpy.ops.export_scene.gltf(
        filepath=GLB_OUT, export_format="GLB", export_yup=True,
        export_apply=True, export_cameras=False, export_lights=False,
        export_materials="EXPORT", export_image_format="JPEG",
        export_image_quality=85)
    print("ROUND9_DONE MB=", round(os.path.getsize(GLB_OUT) / 1048576, 2), flush=True)


main()



