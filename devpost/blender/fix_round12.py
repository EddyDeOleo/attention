import bpy
import os
from mathutils import Vector, Matrix
import numpy as np

exec(open(r"C:\Users\User\StillPoint\devpost\blender\apply_humans.py").read().split("\ndef main")[0])
exec(open(r"C:\Users\User\StillPoint\devpost\blender\fix_round9.py").read().split("\ndef main")[0])
exec(open(r"C:\Users\User\StillPoint\devpost\blender\fix_eyes.py").read().split("\ndef main")[0])

BLEND_OUT = r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia_upgraded.blend"
GLB_OUT = r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia.glb"
RIG_DIR = r"C:\Users\User\StillPoint\devpost\blender\downloads\mpfb_rigged"
rigged_body_meshes = []


def family_objs(prefix):
    return [o for o in bpy.context.scene.objects
            if o.name == prefix or o.name.startswith(prefix + ".")]


def evaluated_bbox(objs):
    dg = bpy.context.evaluated_depsgraph_get()
    mn = Vector((1e9, 1e9, 1e9))
    mx = Vector((-1e9, -1e9, -1e9))
    for o in objs:
        if o.type != "MESH":
            continue
        ev = o.evaluated_get(dg)
        for c in ev.bound_box:
            w = ev.matrix_world @ Vector(c)
            mn = Vector((min(mn.x, w.x), min(mn.y, w.y), min(mn.z, w.z)))
            mx = Vector((max(mx.x, w.x), max(mx.y, w.y), max(mx.z, w.z)))
    return mn, mx


def world_bbox(o):
    pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return mn, mx


def place_rigged(template_objs, prefix, old_objs, skin_hex, top_hex, bottom_hex, top_name, bottom_name, yaw_deg):
    omn, omx = group_bbox(old_objs)
    old_h = omx.z - omn.z
    yaw = yaw_deg
    tmn, tmx = evaluated_bbox(template_objs)
    th = tmx.z - tmn.z
    s = old_h / th if th > 1e-6 else 1.0
    center = Vector(((tmn.x + tmx.x) / 2, (tmn.y + tmx.y) / 2, tmn.z))
    loc = Vector(((omn.x + omx.x) / 2, (omn.y + omx.y) / 2, omn.z))
    base = Matrix.Translation(loc) @ Matrix.Rotation(np.radians(yaw), 4, "Z") @ Matrix.Diagonal((s, s, s, 1.0))
    arm_src = next((o for o in template_objs if o.type == "ARMATURE"), None)
    arm_copy = None
    if arm_src:
        arm_copy = arm_src.copy()
        arm_copy.data = arm_src.data.copy()
        bpy.context.scene.collection.objects.link(arm_copy)
        arm_copy.name = prefix + "_Armature"
        arm_copy.matrix_world = base @ Matrix.Translation(-center) @ arm_src.matrix_world
    placed = []
    for o in template_objs:
        if o.type != "MESH":
            continue
        c = o.copy()
        bpy.context.scene.collection.objects.link(c)
        c.name = prefix
        c.matrix_world = base @ Matrix.Translation(-center) @ o.matrix_world
        if arm_copy:
            for m in c.modifiers:
                if m.type == "ARMATURE":
                    m.object = arm_copy
        placed.append(c)
        if o.name.startswith("Human") and not any(k in o.name for k in ("casualsuit", "shoes", "hair", "ponytail", "short")):
            rigged_body_meshes.append(c)
    tint_garments(placed, top_hex, bottom_hex, top_name, bottom_name)
    flatten_skin(placed, skin_hex)
    print("PLACED_RIGGED", prefix, "yaw", round(yaw, 1), "scale", round(s, 3), "parts", len(placed), "arm", bool(arm_copy), flush=True)
    return placed


def replace_characters():
    specs = [
        ("Teacher", "teacher_rigged.glb", "#9C6B43", "#F2EFE9", "#232A36", "Teacher_White", "Teacher_Pants", 0.0),
        ("Cafeteria_Teacher", "teacher_rigged.glb", "#9C6B43", "#F2EFE9", "#232A36", "Teacher_White", "Teacher_Pants", 61.0),
        ("Cafeteria_Student_S1", "student_seated_male_rigged.glb", "#7A4B2A", "#73B8D4", "#1B2A4A", "Uniform_Sky", "Uniform_Navy", 90.0),
        ("Cafeteria_Student_S2", "student_seated_male_rigged.glb", "#8A5A38", "#73B8D4", "#1B2A4A", "Uniform_Sky", "Uniform_Navy", -90.0),
        ("Cafeteria_Student_S3", "student_seated_female_rigged.glb", "#8A5A38", "#73B8D4", "#1B2A4A", "Uniform_Sky", "Uniform_Navy", -90.0),
    ]
    by_file = {}
    raw_all = []
    for prefix, fname, skin, top, bottom, tn, bn, yaw in specs:
        if fname not in by_file:
            raw = import_gltf(os.path.join(RIG_DIR, fname))
            raw_all.extend(raw)
            by_file[fname] = [o for o in raw if not o.name.startswith("Icosphere")]
            print("IMPORTED_TEMPLATE", fname, [o.name for o in by_file[fname]], flush=True)
        tpl = by_file[fname]
        old = family_objs(prefix)
        placed = place_rigged(tpl, prefix, old, skin, top, bottom, tn, bn, yaw)
        for o in old:
            bpy.data.objects.remove(o, do_unlink=True)
        print("REPLACED", prefix, "old_removed", len(old), flush=True)
    for o in raw_all:
        if o.name in bpy.data.objects:
            bpy.data.objects.remove(o, do_unlink=True)
    print("CHARACTERS_DONE", flush=True)


def iris_material():
    m = bpy.data.materials.get("EyeIris_Dark")
    if m:
        return m
    m = bpy.data.materials.new("EyeIris_Dark")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.014, 0.005, 0.0025, 1.0)
    b.inputs["Roughness"].default_value = 0.18
    if "Specular IOR Level" in b.inputs:
        b.inputs["Specular IOR Level"].default_value = 0.9
    m.blend_method = "OPAQUE"
    return m


def run_eye_pass_rigged():
    eye_mat = make_eye_material()
    for ob in rigged_body_meshes:
        try:
            process_body_mesh(ob.data, eye_mat)
            print("EYE_PASS_RIGGED", ob.name, ob.data.name, flush=True)
        except Exception as e:
            print("EYE_PASS_FAIL", ob.name, repr(e), flush=True)


def iris_split_all():
    imat = iris_material()
    count = 0
    for ob in bpy.context.scene.objects:
        if ob.type != "MESH":
            continue
        me = ob.data
        lay = me.color_attributes.get("EyeCol") if hasattr(me, "color_attributes") else None
        if not lay:
            continue
        print("IRIS_CANDIDATE", ob.name, me.name, [mm.name if mm else None for mm in me.materials], flush=True)
        names = [mm.name if mm else None for mm in me.materials]
        if "EyeMat_Gloss" not in names:
            continue
        cols = np.empty((len(me.vertices), 4), dtype=np.float32)
        lay.data.foreach_get("color", cols.ravel())
        dark = cols[:, 0] < 0.45
        if "EyeIris_Dark" not in names:
            me.materials.append(imat)
        iris_idx = len(me.materials) - 1
        changed = 0
        arr = np.empty(len(me.polygons), dtype=np.int32)
        for p in me.polygons:
            arr[p.index] = p.material_index
            if p.material_index == names.index("EyeMat_Gloss"):
                frac = float(dark[list(p.vertices)].mean()) if len(p.vertices) else 0.0
                if frac > 0.5:
                    arr[p.index] = iris_idx
                    changed += 1
        me.polygons.foreach_set("material_index", arr)
        count += 1
        print("IRIS_SPLIT", ob.name, me.name, "polys_to_iris=", changed, flush=True)
    print("IRIS_SPLIT_MESHES", count, flush=True)


def cyl_between(p1, p2, radius, mat, vertices=10):
    p1 = Vector(p1)
    p2 = Vector(p2)
    d = p2 - p1
    ln = d.length
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=ln, location=(p1 + p2) / 2)
    o = bpy.context.active_object
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = d.normalized().to_track_quat("Z", "Y")
    if mat:
        o.data.materials.append(mat)
    return o


def disc(cx, cy, z, radius, depth, mat, vertices=40):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=(cx, cy, z))
    o = bpy.context.active_object
    if mat:
        o.data.materials.append(mat)
    return o


def build_court():
    cx, cy = 8.0, 26.0
    W, H = 22.0, 14.0
    turq = flat_mat("Court_Turquoise", "#35B5B5", 0.85)
    blue = flat_mat("Court_KeyBlue", "#2F6DB3", 0.85)
    coral = flat_mat("Court_Coral", "#E2635A", 0.85)
    white = flat_mat("Court_White", "#F5F5F0", 0.6)
    black = flat_mat("Court_Black", "#1A1A1A", 0.6)
    red = flat_mat("Court_Red", "#C0272D", 0.6)
    orange = flat_mat("Court_RimOrange", "#E8641C", 0.4)
    beige = flat_mat("Court_ConcreteBeige", "#C9BBA3", 0.9)
    bpy.context.scene.cursor.location = (0, 0, 0)
    # base turquoise, top at +0.02
    base = box("CourtBase", (cx, cy, 0.0), (W, H, 0.04), turq)
    # coral border frame (inset 0.4, band 0.5, top 0.03)
    coral_parts = [
        box("CB", (cx, cy + H / 2 - 0.65, 0.025), (W - 0.8, 0.5, 0.01), coral),
        box("CB", (cx, cy - H / 2 + 0.65, 0.025), (W - 0.8, 0.5, 0.01), coral),
        box("CB", (cx - W / 2 + 0.65, cy, 0.025), (0.5, H - 1.8, 0.01), coral),
        box("CB", (cx + W / 2 - 0.65, cy, 0.025), (0.5, H - 1.8, 0.01), coral),
    ]
    join_parts(coral_parts, "Court_CoralBorder", coral)
    # blue keys
    key_len, key_w = 5.8, 4.9
    blue_parts = [
        box("Key", (cx - W / 2 + 0.9 + key_len / 2, cy, 0.025), (key_len, key_w, 0.01), blue),
        box("Key", (cx + W / 2 - 0.9 - key_len / 2, cy, 0.025), (key_len, key_w, 0.01), blue),
    ]
    join_parts(blue_parts, "Court_BlueKeys", blue)
    # white lines (top 0.0375): boundary inset 0.9, center line, key outlines, center circle ring
    wl = []
    bx0, bx1 = cx - W / 2 + 0.9, cx + W / 2 - 0.9
    by0, by1 = cy - H / 2 + 0.9, cy + H / 2 - 0.9
    wl.append(box("WL", (cx, by1, 0.0325), (bx1 - bx0, 0.12, 0.005), white))
    wl.append(box("WL", (cx, by0, 0.0325), (bx1 - bx0, 0.12, 0.005), white))
    wl.append(box("WL", (bx0, cy, 0.0325), (0.12, by1 - by0, 0.005), white))
    wl.append(box("WL", (bx1, cy, 0.0325), (0.12, by1 - by0, 0.005), white))
    wl.append(box("WL", (cx, cy, 0.0325), (0.12, by1 - by0, 0.005), white))
    for sgn in (-1, 1):
        kx = cx + sgn * (W / 2 - 0.9 - key_len / 2)
        wl.append(box("WL", (kx, cy + key_w / 2, 0.0325), (key_len, 0.12, 0.005), white))
        wl.append(box("WL", (kx, cy - key_w / 2, 0.0325), (key_len, 0.12, 0.005), white))
        ex = kx + sgn * key_len / 2
        wl.append(box("WL", (ex, cy, 0.0325), (0.12, key_w, 0.005), white))
    wl.append(disc(cx, cy, 0.030, 1.8, 0.005, white))
    wl.append(disc(cx, cy, 0.035, 1.55, 0.005, turq))
    join_parts(wl, "Court_WhiteLines", white)
    # hoops
    white_parts = []
    black_parts = []
    red_parts = []
    orange_parts = []
    beige_parts = []
    for sgn in (-1, 1):  # -1 west hoop facing +X, +1 east hoop facing -X
        bx = cx + sgn * (W / 2 - 1.2)
        face = -sgn  # direction board faces (toward court center)
        post_base = Vector((bx - face * -1.6, cy, 0.0))
        post_top = Vector((bx - face * 0.15, cy, 3.62))
        beige_parts.append(cyl_between(post_base, post_top, 0.17, beige, vertices=4))
        brace_top = Vector((bx - face * 0.15, cy, 3.62))
        brace_bot = Vector((bx - face * -1.6, cy, 1.1))
        beige_parts.append(cyl_between(brace_bot, brace_top + Vector((0, 0, -0.55)), 0.09, beige, vertices=4))
        # backboard white + black border behind
        white_parts.append(box("Board", (bx, cy, 3.42), (0.05, 1.8, 1.05), white))
        black_parts.append(box("BoardBorder", (bx - face * 0.035, cy, 3.42), (0.02, 1.92, 1.17), black))
        # red shooter square on front face
        fx = bx + face * 0.035
        red_parts.append(box("Sq", (fx, cy, 3.35 + 0.225), (0.012, 0.59, 0.05), red))
        red_parts.append(box("Sq", (fx, cy, 3.35 - 0.225), (0.012, 0.59, 0.05), red))
        red_parts.append(box("Sq", (fx, cy + 0.295, 3.35), (0.012, 0.05, 0.45), red))
        red_parts.append(box("Sq", (fx, cy - 0.295, 3.35), (0.012, 0.05, 0.45), red))
        # rim torus + net strands
        rim_c = Vector((bx + face * 0.38, cy, 3.05))
        bpy.ops.mesh.primitive_torus_add(major_radius=0.228, minor_radius=0.016,
                                         major_segments=24, minor_segments=8, location=rim_c)
        rim = bpy.context.active_object
        rim.data.materials.append(orange)
        orange_parts.append(rim)
        for i in range(8):
            import math as _m
            a = i * _m.pi / 4
            top = rim_c + Vector((0.225 * _m.cos(a), 0.225 * _m.sin(a), -0.02))
            bot = rim_c + Vector((0.13 * _m.cos(a + 0.39), 0.13 * _m.sin(a + 0.39), -0.40))
            white_parts.append(cyl_between(top, bot, 0.008, white, vertices=6))
        bpy.ops.mesh.primitive_torus_add(major_radius=0.13, minor_radius=0.008,
                                         major_segments=16, minor_segments=6,
                                         location=rim_c + Vector((0, 0, -0.40)))
        botring = bpy.context.active_object
        botring.data.materials.append(white)
        white_parts.append(botring)
    join_parts(white_parts, "Hoops_White", white)
    join_parts(black_parts, "Hoops_BlackBorder", black)
    join_parts(red_parts, "Hoops_RedSquare", red)
    join_parts(orange_parts, "Hoops_Rims", orange)
    join_parts(beige_parts, "Hoops_Posts", beige)
    print("COURT_DONE", flush=True)


def grey_concrete_material():
    src = bpy.data.materials.get("Ground_Patio_PBR")
    m = src.copy()
    m.name = "Perimeter_Grey_PBR"
    if m.use_nodes:
        nt = m.node_tree
        bsdf = nt.nodes.get("Principled BSDF")
        bc = bsdf.inputs["Base Color"]
        src_sock = bc.links[0].from_socket if bc.links else None
        if src_sock:
            for lk in list(bc.links):
                nt.links.remove(lk)
            mix = nt.nodes.new("ShaderNodeMixRGB")
            mix.blend_type = "MULTIPLY"
            mix.inputs["Fac"].default_value = 1.0
            mix.inputs["Color1"].default_value = (1, 1, 1, 1)
            mix.inputs["Color2"].default_value = (0.30, 0.30, 0.31, 1.0)
            nt.links.new(src_sock, mix.inputs["Color1"])
            nt.links.new(mix.outputs["Color"], bc)
    return m


def fix_perimeter():
    grey = grey_concrete_material()
    cream = bpy.data.materials.get("Wall_Cream_PBR")
    walls = [o for o in bpy.context.scene.objects if o.type == "MESH" and o.name.startswith("Wall_")]
    parts = []
    for w in walls:
        print("WALL_FOUND", w.name, tuple(round(float(v), 2) for v in w.dimensions), flush=True)
        if w.data.materials:
            w.data.materials[0] = grey
        mn, mx = world_bbox(w)
        cx, cy = (mn.x + mx.x) / 2, (mn.y + mx.y) / 2
        top = mx.z
        height = mx.z - mn.z
        along_x = (mx.x - mn.x) >= (mx.y - mn.y)
        if along_x:
            L = mx.x - mn.x
            face_y = mn.y if cy > 0 else mx.y
            ny = -1.0 if cy > 0 else 1.0
            n_pil = 0
            x = mn.x + 1.2
            while x < mx.x - 1.0:
                parts.append(box("Pil", (x, face_y + ny * 0.09, mn.z + height / 2), (0.45, 0.18, height), cream))
                n_pil += 1
                x += 4.0
            parts.append(box("Cap", (cx, cy, top + 0.09), (L + 0.3, 0.55, 0.18), cream))
        else:
            L = mx.y - mn.y
            face_x = mn.x if cx > 0 else mx.x
            nx = -1.0 if cx > 0 else 1.0
            n_pil = 0
            y = mn.y + 1.2
            while y < mx.y - 1.0:
                parts.append(box("Pil", (face_x + nx * 0.09, y, mn.z + height / 2), (0.18, 0.45, height), cream))
                n_pil += 1
                y += 4.0
            parts.append(box("Cap", (cx, cy, top + 0.09), (0.55, L + 0.3, 0.18), cream))
        print("WALL_RECOLORED", w.name, "pilasters", n_pil, flush=True)
    if parts:
        join_parts(parts, "Perimeter_Pilasters_Caps", cream)
    print("PERIMETER_DONE", flush=True)


def apply_static_modifiers():
    dg = bpy.context.evaluated_depsgraph_get()
    n = 0
    for o in list(bpy.context.scene.objects):
        if o.type != "MESH":
            continue
        if any(m.type == "ARMATURE" for m in o.modifiers):
            continue
        if o.modifiers:
            ev = o.evaluated_get(dg)
            o.data = bpy.data.meshes.new_from_object(ev, depsgraph=dg)
            o.modifiers.clear()
            n += 1
    print("STATIC_MODS_APPLIED", n, flush=True)


def diag_render(name, loc, target, lens=40, frame=None):
    if frame is not None:
        bpy.context.scene.frame_set(frame)
    scene = bpy.context.scene
    cd = bpy.data.cameras.new(name)
    cam = bpy.data.objects.new(name, cd)
    scene.collection.objects.link(cam)
    cam.location = loc
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    cd.lens = lens
    scene.camera = cam
    scene.render.resolution_x = 1100
    scene.render.resolution_y = 750
    scene.render.filepath = r"C:\Users\User\StillPoint\devpost\blender\renders\\" + name + ".png"
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam, do_unlink=True)
    bpy.data.cameras.remove(cd)


def main():
    replace_characters()
    run_eye_pass_rigged()
    iris_split_all()
    build_court()
    fix_perimeter()
    apply_static_modifiers()
    diag_render("diag12_court", (8, 10, 13), (8, 26, 1), lens=35)
    diag_render("diag12_wall", (23, 28.5, 3.2), (29.8, 35.0, 1.3))
    diag_render("diag12_eat", (-13.6, 0.0, 1.4), (-15.8, 1.1, 0.85), frame=30)
    bpy.context.scene.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
    bpy.ops.export_scene.gltf(
        filepath=GLB_OUT, export_format="GLB", export_yup=True, export_apply=False,
        export_cameras=False, export_lights=False, export_materials="EXPORT",
        export_image_format="JPEG", export_image_quality=60,
        export_animations=True, export_animation_mode="ACTIONS", export_force_sampling=True)
    print("ROUND12_DONE MB=", round(os.path.getsize(GLB_OUT) / 1048576, 2), flush=True)


main()



