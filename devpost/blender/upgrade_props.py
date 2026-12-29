"""Foliage clusters, window frames, bleacher nosing, cafeteria table+tray,
student/teacher stand-ins, cameras. Run on Escuela_Grecia_upgraded.blend.
Saves blend + exports GLB."""
import bpy
import numpy as np
from mathutils import Vector, Matrix

BLEND_OUT = r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia_upgraded.blend"
GLB_OUT = r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia.glb"


def srgb(hexstr):
    h = hexstr.lstrip("#")
    vals = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    return tuple(v ** 2.2 for v in vals)


def flat_mat(name, hexcol, roughness=0.6, metallic=0.0):
    existing = bpy.data.materials.get(name)
    if existing:
        return existing
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*srgb(hexcol), 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    return mat


def deselect():
    bpy.ops.object.select_all(action="DESELECT")


def box(name, loc, dims, mat, rotz=0.0):
    bpy.ops.mesh.primitive_cube_add(location=loc)
    obj = bpy.context.active_object
    obj.name = name
    obj.dimensions = dims
    obj.rotation_euler = (0, 0, rotz)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if mat:
        obj.data.materials.append(mat)
    return obj


def sphere(name, loc, radius, mat, scale=(1, 1, 1), seg=14, rings=10):
    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=seg, ring_count=rings, radius=radius, location=loc)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    for p in obj.data.polygons:
        p.use_smooth = True
    if mat:
        obj.data.materials.append(mat)
    return obj


def cyl_between(name, p1, p2, r1, r2, mat, verts=10):
    p1, p2 = Vector(p1), Vector(p2)
    d = p2 - p1
    length = d.length
    bpy.ops.mesh.primitive_cone_add(
        vertices=verts, radius1=r1, radius2=r2, depth=length,
        location=(p1 + p2) / 2)
    obj = bpy.context.active_object
    obj.name = name
    obj.rotation_euler = Vector((0, 0, 1)).rotation_difference(d.normalized()).to_euler()
    for p in obj.data.polygons:
        p.use_smooth = True
    if mat:
        obj.data.materials.append(mat)
    return obj


def join_objects(objs, new_name):
    objs = [o for o in objs if o]
    if not objs:
        return None
    # bake every part's transform into its mesh first, so the joined object
    # sits at the origin with identity transform and placement stays simple
    for o in objs:
        deselect()
        o.select_set(True)
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    deselect()
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    out = bpy.context.active_object
    out.name = new_name
    return out


def leaf_card_mesh():
    """Pointed-oval leaf card with a raised center ridge (geometry silhouette,
    no alpha texture needed for glTF)."""
    verts = [(0, -0.15, 0), (-0.085, -0.02, 0.012), (0, 0.18, 0),
             (0.085, -0.02, 0.012), (0, 0.01, 0.035)]
    faces = [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)]
    me = bpy.data.meshes.new("LeafCard")
    me.from_pydata(verts, [], faces)
    me.update()
    return me


def make_canopy(name, center, radii, mats, seed=1, blob_count=6, card_count=42,
                card_scale=1.0, trunk_top=None, bark_mat=None):
    """Organic multi-cluster canopy: noise-displaced blobs + leaf cards,
    optionally with branch cylinders from trunk_top. Returns joined object."""
    rng = np.random.default_rng(seed)
    cx, cy, cz = center
    rx, ry, rz = radii
    parts = []
    blob_centers = []
    for i in range(blob_count):
        off = Vector((rng.uniform(-0.45, 0.45) * rx,
                      rng.uniform(-0.45, 0.45) * ry,
                      rng.uniform(-0.35, 0.4) * rz))
        bc = Vector(center) + off
        blob_centers.append(bc)
        k = rng.uniform(0.5, 0.78)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1.0, location=bc)
        blob = bpy.context.active_object
        blob.name = name + "_blob"
        ph1, ph2 = rng.uniform(0, 6.28), rng.uniform(0, 6.28)
        for v in blob.data.vertices:
            d = v.co.normalized()
            disp = 1.0 + 0.17 * np.sin(6.0 * d.x + ph1) * np.sin(5.0 * d.y + ph2) \
                        + 0.12 * np.sin(9.0 * d.z + ph1) \
                        + 0.07 * np.sin(11.0 * d.x * d.y + ph2)
            v.co = Vector((v.co.x * rx * k * disp,
                           v.co.y * ry * k * disp,
                           v.co.z * rz * k * disp))
        for p in blob.data.polygons:
            p.use_smooth = True
        blob.data.materials.append(mats[i % len(mats)])
        parts.append(blob)
    if trunk_top is not None and bark_mat is not None:
        for bc in blob_centers:
            target = Vector(trunk_top).lerp(bc, 0.72)
            parts.append(cyl_between(name + "_branch", trunk_top, target,
                                     0.055, 0.028, bark_mat, verts=7))
    template = leaf_card_mesh()
    card_mats = [flat_mat("LeafCard_Dark", "#3E6B28", 0.9),
                 flat_mat("LeafCard_Light", "#6B9A45", 0.9)]
    card_mat = card_mats[0]
    for i in range(card_count):
        d = Vector((rng.normal(), rng.normal(), rng.normal() * 0.8))
        if d.length < 1e-5:
            continue
        d.normalize()
        p = Vector(center) + Vector((d.x * rx * rng.uniform(0.7, 1.02),
                                     d.y * ry * rng.uniform(0.7, 1.02),
                                     d.z * rz * rng.uniform(0.7, 1.02)))
        card = bpy.data.objects.new(name + "_leaf", template.copy())
        bpy.context.scene.collection.objects.link(card)
        card.location = p
        card.rotation_euler = (rng.uniform(0, 3.14), rng.uniform(0, 3.14),
                               rng.uniform(0, 3.14))
        s = card_scale * rng.uniform(0.85, 1.55)
        card.scale = (s, s, s)
        cm = card_mats[i % 2]
        if cm.name not in [m.name if m else "" for m in card.data.materials]:
            card.data.materials.append(cm)
        parts.append(card)
    merged = join_objects(parts, name)
    return merged


def replace_foliage():
    leaf = bpy.data.materials["Leaf_PBR"]
    leaf_light = bpy.data.materials["LeafLight_PBR"]
    bark = bpy.data.materials["Bark_PBR"]
    for m in (leaf, leaf_light):
        try:
            m.use_backface_culling = False
        except Exception:
            pass
    crowns = ["Tree_0_Crown", "Tree_2_Crown", "Tree_Comedor_Crown",
              "Extra_Tree_Kinder_Crown", "Extra_Tree_Primaria_Crown"]
    trunk_for = {
        "Tree_0_Crown": "Tree_0_Trunk",
        "Tree_2_Crown": "Tree_2_Trunk",
        "Tree_Comedor_Crown": "Tree_Comedor_Trunk",
        "Extra_Tree_Kinder_Crown": "Extra_Tree_Kinder_Trunk",
        "Extra_Tree_Primaria_Crown": "Extra_Tree_Primaria_Trunk",
    }
    seed = 100
    for cname in crowns:
        old = bpy.data.objects.get(cname)
        if not old:
            continue
        center = Vector(old.matrix_world.translation)
        radii = Vector(old.dimensions) / 2.0
        trunk = bpy.data.objects.get(trunk_for[cname])
        trunk_top = None
        if trunk:
            trunk_top = Vector(trunk.matrix_world.translation) + Vector(
                (0, 0, trunk.dimensions.z / 2.0 - 0.15))
        bpy.data.objects.remove(old, do_unlink=True)
        seed += 17
        make_canopy(cname, center, radii, [leaf, leaf_light], seed=seed,
                    blob_count=6, card_count=44, card_scale=1.15,
                    trunk_top=trunk_top, bark_mat=bark)
        print("CANOPY", cname, "center", tuple(round(float(v), 2) for v in center))
    for obj in list(bpy.context.scene.objects):
        if "Shrub" in obj.name and obj.type == "MESH":
            center = Vector(obj.matrix_world.translation)
            radii = Vector(obj.dimensions) / 2.0
            oname = obj.name
            bpy.data.objects.remove(obj, do_unlink=True)
            seed += 31
            make_canopy(oname, center, radii * 1.06, [leaf_light, leaf], seed=seed,
                        blob_count=3, card_count=16, card_scale=0.75)
            print("SHRUB", oname)


def add_window(parts_frame, parts_glass, center, axis, w=1.5, h=1.3):
    """axis 'X': wall normal along X (west-facing). axis 'Y': normal along Y."""
    cx, cy, cz = center
    if axis == "X":
        parts_frame.append(box("WinFrame", (cx, cy, cz), (0.09, w, h), None))
        parts_glass.append(box("WinGlass", (cx - 0.035, cy, cz), (0.05, w - 0.16, h - 0.16), None))
        parts_frame.append(box("WinMullV", (cx - 0.05, cy, cz), (0.04, 0.06, h - 0.16), None))
        parts_frame.append(box("WinMullH", (cx - 0.05, cy, cz), (0.04, w - 0.16, 0.06), None))
        parts_frame.append(box("WinSill", (cx - 0.04, cy, cz - h / 2 - 0.03), (0.18, w + 0.12, 0.07), None))
    else:
        sgn = 1 if cy >= 0 else -1
        parts_frame.append(box("WinFrame", (cx, cy, cz), (w, 0.09, h), None))
        parts_glass.append(box("WinGlass", (cx, cy + sgn * 0.035, cz), (w - 0.16, 0.05, h - 0.16), None))
        parts_frame.append(box("WinMullV", (cx, cy + sgn * 0.05, cz), (0.06, 0.04, h - 0.16), None))
        parts_frame.append(box("WinMullH", (cx, cy + sgn * 0.05, cz), (w - 0.16, 0.04, 0.06), None))
        parts_frame.append(box("WinSill", (cx, cy + sgn * 0.04, cz - h / 2 - 0.03), (w + 0.12, 0.18, 0.07), None))


def add_windows_doors():
    frame_mat = flat_mat("Window_Frame", "#3A4249", roughness=0.45, metallic=0.65)
    glass_mat = bpy.data.materials["Glass_Dark"]
    door_mat = flat_mat("Door_Navy", "#22395E", roughness=0.5, metallic=0.35)
    frames, glass, doors = [], [], []
    # East buildings: west wall x=7.4, face normal -X
    buildings = [
        ("Kinder", -22.0, [1.9]),
        ("Oficina", -10.0, [1.7, 4.9, 8.1]),
        ("Apoyo", 2.0, [1.7, 4.9, 8.1]),
        ("Primaria", 14.0, [1.7, 4.9, 8.1]),
    ]
    for bname, cy, floors in buildings:
        for fz in floors:
            for wy in (cy - 2.4, cy, cy + 2.4):
                if fz == floors[0] and wy == cy:
                    continue  # door bay
                add_window(frames, glass, (7.38, wy, fz), "X")
        doors.append(box(bname + "_Door", (7.36, cy, 1.08), (0.08, 1.15, 2.16), None))
        doors.append(box(bname + "_DoorStep", (7.12, cy, 0.07), (0.55, 1.5, 0.14), None))
    # Comedor south/north faces (body y=+-8)
    for wy, ys in ((-8.02, -8), (8.02, 8)):
        for wx in (-16.5, -13.0, -9.5):
            add_window(frames, glass, (wx, wy, 2.3), "Y")
    # Guardhouse: west window + south door + roof slab overhang
    add_window(frames, glass, (3.23, -29.0, 1.7), "X", w=1.1, h=1.0)
    doors.append(box("Caseta_Door", (5.0, -30.78, 1.05), (1.0, 0.08, 2.1), None))
    roof = box("Caseta_Roof", (5.0, -29.0, 2.68), (4.1, 4.1, 0.16),
               bpy.data.materials["Roof_Slab_Sky_PBR"])
    fr = join_objects(frames, "WindowFrames_All")
    if fr:
        fr.data.materials.append(frame_mat)
    gl = join_objects(glass, "WindowGlass_All")
    if gl:
        gl.data.materials.append(glass_mat)
    dr = join_objects(doors, "Doors_All")
    if dr:
        dr.data.materials.append(door_mat)
    print("WINDOWS_DONE frames=", len(fr.data.polygons) if fr else 0)


def add_bleacher_nosing():
    strip_mat = flat_mat("Gradas_Nosing", "#33526B", roughness=0.6, metallic=0.2)
    parts = []
    for i in range(5):
        st = bpy.data.objects.get(f"Gradas_Step_{i}")
        if not st:
            continue
        top = st.matrix_world.translation.z + st.dimensions.z / 2.0
        fx = st.matrix_world.translation.x + st.dimensions.x / 2.0
        parts.append(box(f"Gradas_Nosing_{i}", (fx - 0.02, 26.0, top - 0.055),
                         (0.08, 11.0, 0.11), None))
    joined = join_objects(parts, "Gradas_Nosing_All")
    if joined:
        joined.data.materials.append(strip_mat)
    print("NOSING_DONE")


def add_cafeteria_table():
    white = bpy.data.materials["Paint_White_PBR"]
    steel = bpy.data.materials["Flagpole_Steel"]
    red = bpy.data.materials["Paint_Red_PBR"]
    parts = [box("Cafeteria_Table_Top", (-5.5, 0.0, 0.75), (1.4, 0.8, 0.05), white)]
    for dx in (-0.6, 0.6):
        for dy in (-0.3, 0.3):
            parts.append(cyl_between("Cafeteria_Table_Leg", (-5.5 + dx, dy, 0.02),
                                     (-5.5 + dx, dy, 0.73), 0.028, 0.028, steel, verts=8))
    parts.append(box("Cafeteria_Tray", (-5.62, 0.08, 0.79), (0.37, 0.27, 0.025), red))
    parts.append(cyl_between("Cafeteria_Bowl", (-5.68, 0.05, 0.80), (-5.68, 0.05, 0.865),
                             0.085, 0.095, white, verts=14))
    parts.append(cyl_between("Cafeteria_Cup", (-5.52, 0.16, 0.80), (-5.52, 0.16, 0.89),
                             0.033, 0.038, white, verts=12))
    join_objects(parts, "Cafeteria_Table_Tray")
    print("TABLE_DONE")


def make_person(name, loc, yaw_deg, height, skin, hair, shirt, pants, skirt=False):
    """Clean low-poly stand-in facing +Y (front). Local origin at feet."""
    H = height
    parts = []
    for sx in (-1, 1):
        if skirt:
            parts.append(cyl_between("Leg", (sx * 0.085 * H, 0, 0.44 * H),
                                     (sx * 0.09 * H, 0, 0.02 * H), 0.040 * H, 0.032 * H, skin, verts=8))
            parts.append(cyl_between("Sock", (sx * 0.09 * H, 0, 0.055 * H),
                                     (sx * 0.09 * H, 0, 0.13 * H), 0.036 * H, 0.038 * H,
                                     pants["sock"], verts=8))
        else:
            parts.append(cyl_between("Leg", (sx * 0.085 * H, 0, 0.52 * H),
                                     (sx * 0.09 * H, 0, 0.07 * H), 0.052 * H, 0.040 * H, pants["mat"], verts=8))
        parts.append(box("Shoe", (sx * 0.09 * H, 0.035 * H, 0.028 * H),
                         (0.085 * H, 0.17 * H, 0.055 * H), pants["shoe"]))
    if skirt:
        bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=0.16 * H, radius2=0.115 * H,
                                        depth=0.15 * H, location=(0, 0, 0.47 * H))
        sk = bpy.context.active_object
        sk.name = "Skirt"
        sk.scale = (1.0, 0.82, 1.0)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        sk.data.materials.append(pants["mat"])
        parts.append(sk)
    bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=0.118 * H, radius2=0.138 * H,
                                    depth=0.30 * H, location=(0, 0, 0.65 * H))
    torso = bpy.context.active_object
    torso.name = "Torso"
    torso.scale = (1.12, 0.78, 1.0)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    torso.data.materials.append(shirt)
    parts.append(torso)
    for sx in (-1, 1):
        sh = (sx * 0.15 * H, 0, 0.77 * H)
        el = (sx * 0.185 * H, 0.005 * H, 0.60 * H)
        ha = (sx * 0.195 * H, 0.01 * H, 0.435 * H)
        parts.append(cyl_between("ArmUpper", sh, el, 0.050 * H, 0.042 * H, shirt, verts=8))
        parts.append(cyl_between("ArmFore", el, ha, 0.037 * H, 0.030 * H, skin, verts=8))
        parts.append(sphere("Hand", ha, 0.038 * H, skin, seg=10, rings=8))
    parts.append(cyl_between("Neck", (0, 0, 0.78 * H), (0, 0, 0.845 * H), 0.040 * H, 0.042 * H, skin, verts=8))
    parts.append(sphere("Head", (0, 0.004 * H, 0.918 * H), 0.088 * H, skin,
                        scale=(0.92, 0.98, 1.12)))
    parts.append(sphere("Hair", (0, -0.020 * H, 0.948 * H), 0.094 * H, hair,
                        scale=(0.96, 1.02, 1.06)))
    if skirt:
        parts.append(cyl_between("Ponytail", (0, -0.085 * H, 0.96 * H),
                                 (0, -0.15 * H, 0.74 * H), 0.036 * H, 0.020 * H, hair, verts=8))
    person = join_objects(parts, name)
    # join keeps the active part's transform as the frame (leg cylinders are
    # rotated ~180deg), so set the full world matrix instead of overwriting
    # rotation_euler, which would flip the figure upside down.
    person.matrix_world = Matrix.Translation(Vector(loc)) @ Matrix.Rotation(
        np.radians(yaw_deg), 4, "Z")
    return person


def add_people():
    skin_mats = [flat_mat("Skin_1", "#8D5A3B", 0.55), flat_mat("Skin_2", "#6E452B", 0.55),
                 flat_mat("Skin_3", "#A9744F", 0.55), flat_mat("Skin_4", "#5C3A26", 0.55)]
    hair_mat = flat_mat("Hair_Dark", "#1C1712", 0.8)
    hair_brown = flat_mat("Hair_Brown", "#3A2A1C", 0.8)
    shirt = flat_mat("Uniform_Shirt", "#7FB2DD", 0.7)
    pants = {"mat": flat_mat("Uniform_Navy", "#1E2E52", 0.8),
             "shoe": flat_mat("Shoe_Black", "#211D1B", 0.45),
             "sock": flat_mat("Sock_White", "#EDEAE2", 0.8)}
    # line south of flagpole (0,8), facing +Y toward it; gap |x|<1.1 at camera
    xs = [-4.4, -3.3, -2.2, -1.1, 1.1, 2.2, 3.3]
    heights = [1.24, 1.30, 1.19, 1.34, 1.26, 1.21, 1.29]
    for i, (x, h) in enumerate(zip(xs, heights)):
        skirt = i in (1, 4)
        make_person(f"Student_{i+1}", (x, 3.1, 0.0), 0.0, h,
                    skin_mats[i % 4], hair_brown if i % 3 == 0 else hair_mat,
                    shirt, pants, skirt=skirt)
    teacher_pants = {"mat": flat_mat("Teacher_Pants", "#333A42", 0.75),
                     "shoe": pants["shoe"], "sock": pants["sock"]}
    make_person("Teacher", (1.9, 4.7, 0.0), 180.0, 1.68,
                skin_mats[1], hair_brown, flat_mat("Teacher_Shirt", "#F0EDE6", 0.65),
                teacher_pants, skirt=False)
    print("PEOPLE_DONE students=7 teacher=1")


def look_at(obj, target):
    d = Vector(target) - Vector(obj.location)
    obj.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


def add_cameras():
    specs = [
        ("Camera_Hero_StudentLine", (0.0, -0.4, 1.4), (0.0, 8.0, 2.2), 22),
        ("Camera_Overview", (0.0, -36.0, 22.0), (0.0, 6.0, 0.0), 35),
        ("Camera_Kinder", (1.0, -16.0, 1.5), (13.0, -16.0, 2.2), 35),
        ("Camera_Comedor", (2.5, 0.0, 1.6), (-8.0, 0.0, 1.8), 35),
    ]
    hero = None
    for cname, loc, tgt, lens in specs:
        cam_data = bpy.data.cameras.new(cname)
        cam = bpy.data.objects.new(cname, cam_data)
        bpy.context.scene.collection.objects.link(cam)
        cam.location = loc
        cam_data.lens = lens
        look_at(cam, tgt)
        if hero is None:
            hero = cam
    bpy.context.scene.camera = hero
    print("CAMERAS_DONE")


def main():
    replace_foliage()
    add_windows_doors()
    add_bleacher_nosing()
    add_cafeteria_table()
    add_people()
    add_cameras()
    # drop orphaned flat blockout materials
    for m in list(bpy.data.materials):
        if m.users == 0 and m.name not in ("Leaf_PBR",) and not m.name.endswith("_PBR"):
            bpy.data.materials.remove(m)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
    print("PROPS_DONE saved blend")
    bpy.ops.export_scene.gltf(filepath=GLB_OUT, export_format="GLB", export_yup=True,
                              export_apply=True, export_cameras=False, export_lights=False,
                              export_materials="EXPORT", export_image_format="AUTO",
                              export_image_quality=90)
    print("GLB_DONE", GLB_OUT)


main()




