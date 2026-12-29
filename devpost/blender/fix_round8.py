import bpy
import numpy as np
import os
from mathutils import Vector, Matrix

BLEND_OUT = r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia_upgraded.blend"
GLB_OUT = r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia.glb"
TEX_DIR = r"C:\Users\User\StillPoint\devpost\blender\downloads\textures"
MPFB_OUT = r"C:\Users\User\StillPoint\devpost\blender\downloads\mpfb_out"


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


def join_parts(parts, name, mat=None, bake=False):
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
    if bake:
        bpy.ops.object.select_all(action="DESELECT")
        out.select_set(True)
        bpy.context.view_layer.objects.active = out
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return out


def rebuild_galleries():
    for o in list(bpy.context.scene.objects):
        if o.name.startswith("Gallery_"):
            bpy.data.objects.remove(o, do_unlink=True)
    sky = bpy.data.materials["Trim_SkyBlue_PBR"]
    slabm = bpy.data.materials["Roof_Slab_Sky_PBR"]
    cream = bpy.data.materials["Wall_Cream_PBR"]
    rail = flat_mat("Rail_White", "#E8ECEE", 0.35, metallic=0.8)
    for bname, cy, side in (("Primaria", 14.0, -1), ("Apoyo", 2.0, +1), ("Oficina", -10.0, -1)):
        face_y = cy + side * 3.6
        col_y = face_y + side * 0.56  # 0.70 m projection (was 1.05)
        x0, x1 = 8.6, 21.0
        L = x1 - x0
        cx = (x0 + x1) / 2
        slabs, sky_parts, cream_parts, rail_parts = [], [], [], []
        for z in (0.09, 3.29, 6.49, 9.69):
            slabs.append(box(f"{bname}_GalSlab", (cx, face_y + side * 0.32, z), (L + 0.3, 0.78, 0.18)))
        for x in np.linspace(x0 + 0.3, x1 - 0.3, 7):
            sky_parts.append(box(f"{bname}_GalCol", (float(x), col_y, 4.8), (0.3, 0.3, 9.6)))
        for zb in (3.0, 6.2, 9.3):
            sky_parts.append(box(f"{bname}_GalBeam", (cx, col_y, zb + 0.22), (L, 0.34, 0.45)))
        for z0 in (3.2, 6.4):
            cream_parts.append(box(f"{bname}_Parapet", (cx, col_y, z0 + 0.28), (L, 0.14, 0.55)))
            rail_parts.append(box(f"{bname}_RailTop", (cx, col_y, z0 + 1.08), (L, 0.05, 0.05)))
            rail_parts.append(box(f"{bname}_RailMid", (cx, col_y, z0 + 0.82), (L, 0.04, 0.04)))
            for x in np.arange(x0 + 0.4, x1, 0.85):
                rail_parts.append(box(f"{bname}_Baluster", (float(x), col_y, z0 + 0.815), (0.03, 0.03, 0.53)))
        join_parts(slabs, f"Gallery_Slabs_{bname}", slabm)
        join_parts(sky_parts, f"Gallery_Sky_{bname}", sky)
        join_parts(cream_parts, f"Gallery_Parapet_{bname}", cream)
        join_parts(rail_parts, f"Gallery_Rails_{bname}", rail)
        print("GALLERY_R3", bname, "col_y=", round(col_y, 2), flush=True)
    fence = bpy.data.objects.get("Kinder_Fence")
    if fence:
        fence.location.y -= 0.20
    for nm in ("Planter_Kinder_Front_Bench_A", "Planter_Kinder_Back_Bench_A"):
        b = bpy.data.objects.get(nm)
        if b:
            b.location.y = -16.6
    print("CORRIDOR_R3_DONE", flush=True)


def smoothstep(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def tint_garment(me, top_hex, bot_hex, mat_name):
    top = srgb_lin(top_hex); bot = srgb_lin(bot_hex)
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
    m = bpy.data.materials.get(mat_name)
    if not m:
        m = bpy.data.materials.new(mat_name)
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


def import_tpl(fname):
    before = set(bpy.context.scene.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(MPFB_OUT, fname))
    return [o for o in bpy.context.scene.objects if o not in before and o.type == "MESH"]


def group_bbox(objs):
    cs = []
    for o in objs:
        for c in o.bound_box:
            cs.append(o.matrix_world @ Vector(c))
    mn = Vector((min(c.x for c in cs), min(c.y for c in cs), min(c.z for c in cs)))
    mx = Vector((max(c.x for c in cs), max(c.y for c in cs), max(c.z for c in cs)))
    return mn, mx


def place_standing(tpl, name, loc, facing, target_h):
    mn, mx = group_bbox(tpl)
    H = mx.z - mn.z
    s = target_h / H if H > 1e-6 else 1.0
    cx, cy = (mn.x + mx.x) / 2, (mn.y + mx.y) / 2
    yaw = float(np.degrees(np.arctan2(facing[0], -facing[1])))  # template front = -Y after import
    base = Matrix.Translation(Vector(loc)) @ Matrix.Rotation(np.radians(yaw), 4, "Z") @ Matrix.Diagonal((s, s, s, 1.0))
    inv = Matrix.Translation(Vector((-cx, -cy, -mn.z)))
    out = []
    for o in tpl:
        c = o.copy()
        bpy.context.scene.collection.objects.link(c)
        c.name = name
        c.matrix_world = base @ inv @ o.matrix_world
        out.append(c)
    return out


def place_seated(tpl, name, seat_loc, facing, target_h):
    mn, mx = group_bbox(tpl)
    s = target_h / 1.174  # standing-equivalent template height reference
    cx, cy = (mn.x + mx.x) / 2, (mn.y + mx.y) / 2
    contact_z = mn.z + 0.343 * (mx.z - mn.z)  # pelvis/seat plane fraction (diagnostic)
    yaw = float(np.degrees(np.arctan2(facing[0], -facing[1])))
    base = Matrix.Translation(Vector(seat_loc)) @ Matrix.Rotation(np.radians(yaw), 4, "Z") @ Matrix.Diagonal((s, s, s, 1.0))
    inv = Matrix.Translation(Vector((-cx, -cy, -contact_z)))
    out = []
    for o in tpl:
        c = o.copy()
        bpy.context.scene.collection.objects.link(c)
        c.name = name
        c.matrix_world = base @ inv @ o.matrix_world
        out.append(c)
    return out


def make_cafeteria_chair():
    wood = flat_mat("Cafeteria_Wood", "#A8743F", 0.55)
    metal = bpy.data.materials["Gate_Iron"]
    parts = [box("ChairSeat", (0, 0, 0.45), (0.44, 0.44, 0.04), wood),
             box("ChairBack", (0, -0.21, 0.72), (0.44, 0.04, 0.5), wood)]
    for dx in (-0.18, 0.18):
        for dy in (-0.18, 0.18):
            parts.append(box("ChairLeg", (dx, dy, 0.22), (0.035, 0.035, 0.44), metal))
    return join_parts(parts, "Cafeteria_Chair_Template", bake=True)


def make_meal_template(name, full):
    tray_m = flat_mat("Tray_Red", "#B5452F", 0.5)
    white_m = flat_mat("Plate_White", "#F5F2EA", 0.35)
    rice_m = flat_mat("Food_Rice", "#F7F3E8", 0.9)
    parts = [box("Tray", (0, 0, 0.009), (0.37, 0.27, 0.018), tray_m)]

    def cyl(nm, loc, r1, r2, dep, mat):
        bpy.ops.mesh.primitive_cone_add(vertices=18, radius1=r1, radius2=r2, depth=dep, location=loc)
        o = bpy.context.active_object
        o.name = nm
        o.data.materials.append(mat)
        parts.append(o)
        return o

    def mound(nm, loc, r, sz, mat):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc)
        o = bpy.context.active_object
        o.name = nm
        o.scale = (1.0, 1.0, sz)
        o.data.materials.append(mat)
        parts.append(o)
        return o

    cyl("Plate", (-0.07, 0.02, 0.025), 0.105, 0.115, 0.014, white_m)
    mound("Rice", (-0.07, 0.02, 0.045), 0.075, 0.55, rice_m)
    cyl("Cup", (-0.13, -0.09, 0.055), 0.032, 0.036, 0.085, white_m)
    cyl("Juice", (-0.13, -0.09, 0.095), 0.030, 0.030, 0.006, flat_mat("Food_Juice", "#E8942A", 0.3))
    steel = flat_mat("Utensil_Steel", "#B9BEC4", 0.35, 0.85)
    parts.append(box("ForkH", (0.16, -0.03, 0.022), (0.014, 0.11, 0.004), steel, rot=(0, 0, 0.4)))
    parts.append(box("ForkHead", (0.185, 0.035, 0.022), (0.026, 0.045, 0.003), steel, rot=(0, 0, 0.4)))
    if full:
        cyl("Bowl", (0.09, 0.04, 0.04), 0.055, 0.068, 0.045, white_m)
        mound("Stew", (0.09, 0.04, 0.062), 0.055, 0.5, flat_mat("Food_Beans", "#6B3A22", 0.7))
        ch = mound("Chicken", (-0.02, -0.075, 0.045), 0.055, 0.6, flat_mat("Food_Chicken", "#B06A2E", 0.55))
        ch.scale = (1.15, 0.8, 0.6)
        pm = flat_mat("Food_Plantain", "#E8C96A", 0.6)
        for i, dy in enumerate((-0.09, -0.06, -0.03)):
            cyl(f"Plantain{i}", (0.10 + 0.012 * i, dy, 0.030), 0.032, 0.032, 0.012, pm)
    return join_parts(parts, name, bake=True)


def rebuild_comedor():
    for o in list(bpy.context.scene.objects):
        if o.name.startswith(("Cafeteria_Table", "Cafeteria_Chair", "Cafeteria_DemoTray",
                              "Cafeteria_DemoBowl", "Cafeteria_DemoCup", "Cafeteria_TrayMeal")):
            bpy.data.objects.remove(o, do_unlink=True)
    wood = flat_mat("Cafeteria_Wood", "#A8743F", 0.55)
    metal = bpy.data.materials["Gate_Iron"]
    tparts = [box("TableTop", (0, 0, 0.74), (0.95, 3.4, 0.06), wood)]
    for dx in (-0.38, 0.38):
        for dy in (-1.5, 1.5):
            tparts.append(box("TableLeg", (dx, dy, 0.37), (0.07, 0.07, 0.71), metal))
    table = join_parts(tparts, "Cafeteria_Table_Template", bake=True)
    chair = make_cafeteria_chair()
    for rx in (-15.8, -10.2):
        for ty in (-4.8, 0.0, 4.8):
            t = table.copy()
            bpy.context.scene.collection.objects.link(t)
            t.name = "Cafeteria_Table"
            t.location = (rx, ty, 0.05)
            for sx in (-1, 1):
                for oy in (-1.1, 1.1):
                    c = chair.copy()
                    bpy.context.scene.collection.objects.link(c)
                    c.name = "Cafeteria_Chair"
                    c.location = (rx + sx * 0.74, ty + oy, 0.05)
                    c.rotation_euler = (0, 0, np.radians(sx * 90))  # backrest outward, seat faces table
    for tpl in (table, chair):
        bpy.data.objects.remove(tpl, do_unlink=True)
    print("COMEDOR_TABLES_R3", flush=True)
    # food trays (hero full tray at demo table + two simpler)
    hero = make_meal_template("TrayMeal_Full_Tpl", True)
    simple = make_meal_template("TrayMeal_Simple_Tpl", False)
    top_z = 0.82
    for tpl, nm, loc, yaw in ((hero, "Cafeteria_TrayMeal_Demo", (-10.42, 5.9, top_z), -90),
                              (simple, "Cafeteria_TrayMeal_1", (-10.0, 3.7, top_z), 90),
                              (simple, "Cafeteria_TrayMeal_2", (-15.45, -1.1, top_z), 90)):
        c = tpl.copy()
        bpy.context.scene.collection.objects.link(c)
        c.name = nm
        c.location = loc
        c.rotation_euler = (0, 0, np.radians(yaw))
    for tpl in (hero, simple):
        bpy.data.objects.remove(tpl, do_unlink=True)
    print("TRAYS_DONE", flush=True)
    # roof underside lift
    rm = bpy.data.materials.get("Paint_Red_PBR")
    if rm and rm.use_nodes:
        b = rm.node_tree.nodes["Principled BSDF"]
        try:
            b.inputs["Emission Color"].default_value = (0.30, 0.07, 0.05, 1.0)
            b.inputs["Emission Strength"].default_value = 0.35
        except Exception as e:
            print("ROOF_EMISSION_SKIP", repr(e), flush=True)
    print("ROOF_LIFT_DONE", flush=True)


def place_comedor_people():
    seated = import_tpl("student_seated.glb")
    for o in seated:
        if "casualsuit" in o.name.lower():
            o.data = o.data.copy()
            tint_garment(o.data, "#73B8D4", "#1B2A4A", "Uniform_VCol")
    place_seated(seated, "Cafeteria_Student_S1", (-9.48, 3.7, 0.517), (-1, 0), 1.26)
    place_seated(seated, "Cafeteria_Student_S2", (-10.92, 5.9, 0.517), (1, 0), 1.21)
    place_seated(seated, "Cafeteria_Student_S3", (-15.08, -1.1, 0.517), (-1, 0), 1.30)
    for o in seated:
        bpy.data.objects.remove(o, do_unlink=True)
    female = import_tpl("student_female.glb")
    for o in female:
        if "casualsuit" in o.name.lower():
            o.data = o.data.copy()
            tint_garment(o.data, "#73B8D4", "#1B2A4A", "Uniform_VCol")
    place_standing(female, "Cafeteria_Student_Standing", (-14.85, 0.9, 0.05), (-1, 0), 1.28)
    for o in female:
        bpy.data.objects.remove(o, do_unlink=True)
    teacher = import_tpl("teacher_male.glb")
    for o in teacher:
        if "casualsuit" in o.name.lower():
            o.data = o.data.copy()
            tint_garment(o.data, "#F2EFE9", "#232A36", "Teacher_VCol")
    place_standing(teacher, "Cafeteria_Teacher", (-13.3, 6.35, 0.05), (0, -1), 1.68)
    for o in teacher:
        bpy.data.objects.remove(o, do_unlink=True)
    print("COMEDOR_PEOPLE_DONE", flush=True)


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
            for r, row in enumerate(g.split()):
                for c, bit in enumerate(row):
                    if bit == "1":
                        arr[y0 + r * px:y0 + (r + 1) * px, cx + c * px:cx + (c + 1) * px] = color
        cx += 6 * px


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
    return img


def poster_mat(name, img):
    m = bpy.data.materials.get(name)
    if not m:
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.85
        tex = nt.nodes.new("ShaderNodeTexImage")
        nt.links.new(tex.outputs["Color"], nt.nodes["Principled BSDF"].inputs["Base Color"])
    for n in m.node_tree.nodes:
        if n.bl_idname == "ShaderNodeTexImage":
            n.image = img
    return m


def make_child_chair(name, seat_hex):
    seat_m = flat_mat(name + "_Seat", seat_hex, 0.45)
    dark_m = flat_mat("ChildChair_Legs", "#33353A", 0.4, 0.6)
    parts = [box("CSeat", (0, 0, 0.29), (0.34, 0.34, 0.035), seat_m),
             box("CBack", (0, -0.16, 0.48), (0.34, 0.035, 0.4), seat_m)]
    for dx in (-0.14, 0.14):
        for dy in (-0.14, 0.14):
            parts.append(box("CLeg", (dx, dy, 0.135), (0.03, 0.03, 0.27), dark_m))
    return join_parts(parts, name, bake=True)


def kinder_polish():
    # ceiling (matte off-white, just under roof)
    if not bpy.data.objects.get("Kinder_Ceiling"):
        box("Kinder_Ceiling", (14.7, -22.0, 3.14), (13.98, 6.56, 0.04),
            flat_mat("Kinder_CeilingMat", "#EFE9DC", 0.95))
    # --- posters v2: bigger, stronger contrast ---
    for nm in ("Poster_ABC", "Poster_Numbers", "Poster_Trabajos"):
        o = bpy.data.objects.get(nm)
        if o:
            bpy.data.objects.remove(o, do_unlink=True)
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
    abc_img = make_image("PosterABC", arr, "KinderABC.png")
    arr = np.full((640, 512, 3), 0.99, dtype=np.float32)
    cols = [(0.85, 0.25, 0.2), (0.15, 0.45, 0.75), (0.15, 0.6, 0.3), (0.95, 0.7, 0.1), (0.6, 0.3, 0.75)]
    for r in range(5):
        for c in range(2):
            n = r * 2 + c + 1
            x0, y0 = c * 256, r * 128
            arr[y0:y0 + 128, x0:x0 + 256] = np.array(cols[n % 5]) * 0.22 + arr[y0:y0 + 128, x0:x0 + 256] * 0.78
            arr[y0:y0 + 128, x0 + 253:x0 + 256] = (0.65, 0.65, 0.65)
            arr[y0 + 125:y0 + 128, x0:x0 + 256] = (0.65, 0.65, 0.65)
            s = str(n)
            gw = len(s) * 6 * 13 - 13
            draw_text(arr, s, x0 + int((256 - gw) / 2), y0 + 18, 13, cols[n % 5])
    num_img = make_image("PosterNumbers", arr, "KinderNumbers.png")
    arr = np.full((320, 640, 3), (0.78, 0.62, 0.42), dtype=np.float32)
    rng = np.random.default_rng(3)
    speckle = rng.random((320, 640, 1)).astype(np.float32)
    arr = np.clip(arr * (0.9 + 0.2 * speckle), 0, 1)
    draw_text(arr, "Mis trabajos", 24, 16, 7, (0.22, 0.12, 0.06))
    paper_cols = [(0.99, 0.99, 0.97), (0.96, 0.98, 0.92), (0.98, 0.94, 0.86)]
    for i, (px0, py0, pw, ph) in enumerate([(30, 95, 130, 170), (200, 85, 120, 150),
                                           (360, 100, 140, 175), (510, 90, 110, 160),
                                           (120, 240, 150, 70), (330, 245, 160, 65)]):
        arr[py0:py0 + ph, px0:px0 + pw] = paper_cols[i % 3]
        for k in range(3):
            ly = py0 + 20 + k * 40
            arr[ly:ly + 7, px0 + 12:px0 + pw - 12 - k * 18] = (0.25, 0.42, 0.72)
        arr[py0 + ph - 22:py0 + ph - 14, px0 + 12:px0 + pw - 40] = (0.78, 0.25, 0.2)
    trab_img = make_image("PosterTrabajos", arr, "KinderTrabajos.png")
    box("Poster_ABC", (14.7, -18.72, 2.55), (6.2, 0.03, 0.7), poster_mat("Poster_ABC_Mat", abc_img))
    box("Poster_Numbers", (7.72, -23.3, 1.95), (0.03, 1.3, 1.5), poster_mat("Poster_Numbers_Mat", num_img))
    box("Poster_Trabajos", (7.72, -20.2, 1.9), (0.03, 2.8, 1.3), poster_mat("Poster_Trabajos_Mat", trab_img))
    # --- whiteboard on east wall ---
    arr = np.full((256, 640, 3), (0.97, 0.97, 0.94), dtype=np.float32)
    arr[:10, :] = (0.18, 0.49, 0.32); arr[-10:, :] = (0.18, 0.49, 0.32)
    arr[:, :10] = (0.18, 0.49, 0.32); arr[:, -10:] = (0.18, 0.49, 0.32)
    draw_text(arr, "ABC abc", 30, 30, 7, (0.12, 0.2, 0.45))
    draw_text(arr, "123 456", 30, 120, 7, (0.12, 0.2, 0.45))
    yy, xx = np.mgrid[0:256, 0:640]
    arr[(xx - 540) ** 2 + (yy - 70) ** 2 < 30 ** 2] = (0.98, 0.8, 0.2)  # sun
    arr[150:210, 470:560] = (0.8, 0.65, 0.45)  # house body
    for k in range(5):
        arr[150 - 8 * k:150 - 8 * (k + 1) + 8, 460 + 10 * k:570 - 10 * k] = (0.75, 0.3, 0.2)
    arr[(xx - 360) ** 2 + (yy - 180) ** 2 < 24 ** 2] = (0.85, 0.25, 0.2)  # apple
    arr[140:158, 356:364] = (0.4, 0.25, 0.12)
    wb_img = make_image("PosterWhiteboard", arr, "KinderWhiteboard.png")
    box("Kinder_Whiteboard", (21.66, -22.0, 2.05), (0.04, 3.2, 1.05), poster_mat("Whiteboard_Mat", wb_img))
    print("KINDER_POSTERS2_DONE", flush=True)
    kinder_furniture2()


def kinder_furniture2():
    wood = flat_mat("Cafeteria_Wood", "#A8743F", 0.55)
    darkwood = flat_mat("Desk_DarkWood", "#7A4E2A", 0.6)
    # teacher desk + chair in front of whiteboard (east wall)
    parts = [box("DeskTop", (20.55, -22.0, 0.74), (0.62, 1.3, 0.05), wood),
             box("DeskSide", (20.28, -22.0, 0.39), (0.05, 1.2, 0.68), wood),
             box("DeskSide", (20.82, -22.0, 0.39), (0.05, 1.2, 0.68), wood),
             box("DeskDrawer", (20.30, -22.0, 0.58), (0.04, 1.0, 0.2), darkwood),
             box("DeskPaper", (20.5, -22.15, 0.772), (0.30, 0.40, 0.008), flat_mat("Paper_White", "#FAFAF7", 0.9), rot=(0, 0, 0.2)),
             box("DeskBook", (20.62, -21.75, 0.78), (0.22, 0.30, 0.03), flat_mat("Book_Red", "#C0392B", 0.7), rot=(0, 0, -0.15))]
    join_parts(parts, "Kinder_TeacherDesk")
    tchair = make_child_chair("TeacherChair_Wood_Tpl", "#8A5A33")
    tc = tchair.copy()
    bpy.context.scene.collection.objects.link(tc)
    tc.name = "Kinder_TeacherChair"
    tc.location = (21.12, -22.0, 0.05)
    tc.scale = (1.4, 1.4, 1.4)
    tc.rotation_euler = (0, 0, np.radians(90))
    bpy.data.objects.remove(tchair, do_unlink=True)
    # colorful floor mat (SW corner)
    arr = np.full((192, 256, 3), 0.95, dtype=np.float32)
    cells = [(0.85, 0.3, 0.25), (0.98, 0.8, 0.2), (0.2, 0.5, 0.8), (0.25, 0.65, 0.35)]
    for r in range(3):
        for c in range(4):
            arr[r * 64:(r + 1) * 64, c * 64:(c + 1) * 64] = cells[(r * 4 + c) % 4]
    mat_img = make_image("KinderMat", arr, "KinderMat.png")
    box("Kinder_FloorMat", (8.95, -24.2, 0.062), (1.9, 1.3, 0.025), poster_mat("FloorMat_Mat", mat_img))
    # cubby unit on west wall under Mis trabajos board
    cx = 7.88
    frame = [box("CubBack", (7.73, -20.4, 0.45), (0.03, 2.4, 0.8)),
             box("CubTop", (cx, -20.4, 0.85), (0.3, 2.4, 0.04)),
             box("CubBot", (cx, -20.4, 0.07), (0.3, 2.4, 0.04)),
             box("CubMid", (cx, -20.4, 0.45), (0.28, 2.4, 0.03)),
             box("CubDiv", (cx, -21.2, 0.45), (0.28, 0.03, 0.78)),
             box("CubDiv", (cx, -19.6, 0.45), (0.28, 0.03, 0.78))]
    join_parts(frame, "Kinder_Cubby", wood)
    bin_mats = [flat_mat("CubBin_Red", "#C0392B", 0.5), flat_mat("CubBin_Blue", "#2471A3", 0.5),
                flat_mat("CubBin_Green", "#229954", 0.5), flat_mat("CubBin_Yellow", "#F1C40F", 0.5)]
    bins = []
    for i, (by, bz) in enumerate(((-21.8, 0.26), (-20.4, 0.26), (-19.0, 0.64), (-21.8, 0.64))):
        bins.append(box("CubBin", (7.84, by, bz), (0.24, 0.62, 0.3), bin_mats[i % 4]))
    for by in (-20.4, -19.0):
        for k in range(3):
            bins.append(box("CubBook", (7.88, by - 0.18 + k * 0.16, 0.68), (0.2, 0.05, 0.3),
                            bin_mats[(k + 1) % 4]))
    join_parts(bins, "Kinder_CubbyBins")
    # paper sheets + crayons/pencils on hex table
    props = []
    paper_m = flat_mat("Paper_White", "#FAFAF7", 0.9)
    for dx, dy, yw in ((-0.3, 0.2, 0.3), (0.25, 0.3, -0.4), (0.35, -0.25, 0.9), (-0.15, -0.35, 2.2)):
        props.append(box("Sheet", (14.7 + dx, -22.2 + dy, 0.555), (0.3, 0.22, 0.004), paper_m, rot=(0, 0, yw)))
    cray_cols = ["#C0392B", "#2471A3", "#229954", "#F1C40F", "#CA6F1E"]
    for i, (dx, dy, yw) in enumerate([(-0.1, 0.35, 0.5), (0.05, 0.42, 1.2), (-0.35, -0.1, 2.0),
                                      (0.4, 0.05, 2.8), (0.0, -0.45, 1.7)]):
        bpy.ops.mesh.primitive_cone_add(vertices=10, radius1=0.008, radius2=0.008, depth=0.09,
                                        location=(14.7 + dx, -22.2 + dy, 0.562))
        o = bpy.context.active_object
        o.name = "Crayon"
        o.rotation_euler = (np.radians(90), 0, yw)
        o.data.materials.append(flat_mat(f"Crayon_{i}", cray_cols[i], 0.6))
        props.append(o)
    for dx, dy, yw in ((0.3, -0.35, 0.8), (-0.42, 0.05, 2.4)):
        bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=0.007, radius2=0.007, depth=0.15,
                                        location=(14.7 + dx, -22.2 + dy, 0.562))
        o = bpy.context.active_object
        o.name = "Pencil"
        o.rotation_euler = (np.radians(90), 0, yw)
        o.data.materials.append(flat_mat("Pencil_Yellow", "#F1C40F", 0.6))
        props.append(o)
    join_parts(props, "Kinder_TableProps")
    # recolor hex chairs (yellow / light-blue / wood) + yellow stack
    for o in list(bpy.context.scene.objects):
        if o.name.startswith(("Kinder_ChildChair", "Kinder_StackedChair")):
            bpy.data.objects.remove(o, do_unlink=True)
    tpl_y = make_child_chair("ChildChair_Yellow_Tpl", "#F2C230")
    tpl_b = make_child_chair("ChildChair_LightBlue_Tpl", "#7FB3D5")
    tpl_w = make_child_chair("ChildChair_Wood_Tpl", "#B08968")
    cx2, cy2 = 14.7, -22.2
    tpl_seq = [tpl_y, tpl_b, tpl_w, tpl_y, tpl_b, tpl_y]
    for i, ang in enumerate((30, 90, 150, 210, 270, 330)):
        th = np.radians(ang)
        px, py = cx2 + 1.22 * np.cos(th), cy2 + 1.22 * np.sin(th)
        yaw = float(np.degrees(np.arctan2(-np.cos(th), -np.sin(th))))
        c = tpl_seq[i].copy()
        bpy.context.scene.collection.objects.link(c)
        c.name = "Kinder_ChildChair"
        c.location = (float(px), float(py), 0.05)
        c.rotation_euler = (0, 0, np.radians(yaw))
    for i in range(3):
        c = tpl_y.copy()
        bpy.context.scene.collection.objects.link(c)
        c.name = "Kinder_StackedChair"
        c.location = (8.75, -24.35, 0.05 + 0.16 * i)
        c.rotation_euler = (0, 0, np.radians(15 + 10 * i))
    for tpl in (tpl_y, tpl_b, tpl_w):
        bpy.data.objects.remove(tpl, do_unlink=True)
    print("KINDER_FURNITURE2_DONE", flush=True)


def main():
    rebuild_galleries()
    rebuild_comedor()
    place_comedor_people()
    kinder_polish()
    for m in list(bpy.data.materials):
        if m.users == 0:
            bpy.data.materials.remove(m)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
    bpy.ops.export_scene.gltf(
        filepath=GLB_OUT, export_format="GLB", export_yup=True,
        export_apply=True, export_cameras=False, export_lights=False,
        export_materials="EXPORT", export_image_format="JPEG",
        export_image_quality=85)
    print("ROUND8_DONE MB=", round(os.path.getsize(GLB_OUT) / 1048576, 2), flush=True)


main()




