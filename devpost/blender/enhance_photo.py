"""Photo upgrade pass on Escuela_Grecia_upgraded.blend:
- real Poly Haven CC0 1K PBR sets on architecture (multiply-tinted)
- Kiara morning HDRI world (+ keep crisp Sun)
- scanned island trees + shrubs replace procedural canopies (decimated)
- Mint CC0 yellow school bus replaces block bus (+ blue stripe)
- Quaternius CC0 characters (Idle-baked, uniform-tinted) replace mannequins
Saves blend, exports JPEG-texture GLB."""
import bpy
import numpy as np
import os
from mathutils import Vector, Matrix

DL = r"C:\Users\User\StillPoint\devpost\blender\downloads"
BLEND_OUT = r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia_upgraded.blend"
GLB_OUT = r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia.glb"
HDRI_ROT_Z = 0.0


def srgb_lin(hexcol):
    h = hexcol.lstrip("#")
    vals = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    return tuple(v ** 2.2 for v in vals)


def load_img(path, colorspace="sRGB"):
    img = bpy.data.images.load(path)
    img.colorspace_settings.name = colorspace
    return img


def img_mean_linear(img):
    """Mean color (linear) sampled from image pixels."""
    w, h = img.size
    px = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    px = px.reshape(h, w, 4)[:, :, :3]
    step = max(1, w // 64)
    samp = px[::step, ::step].reshape(-1, 3).astype(np.float64)
    # pixels buffer is in image colorspace-linear already for sRGB images
    # (Blender stores scene-linear); approximate mean in stored space
    return tuple(float(np.clip(v, 0.004, 4.0)) for v in samp.mean(axis=0))


def photo_pbr(mat_name, asset, tint_hex=None, map_scale=1.0, metallic=0.0,
              rough_scale=1.0, normal_strength=0.8, extra_dark=1.0):
    mat = bpy.data.materials.get(mat_name)
    if mat is None:
        mat = bpy.data.materials.new(mat_name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = metallic
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    base_dir = os.path.join(DL, "textures", asset)
    diff = load_img(os.path.join(base_dir, f"{asset}_diff_1k.jpg"), "sRGB")
    rough = load_img(os.path.join(base_dir, f"{asset}_rough_1k.jpg"), "Non-Color")
    nor = load_img(os.path.join(base_dir, f"{asset}_nor_1k.jpg"), "Non-Color")
    texcoord = nt.nodes.new("ShaderNodeTexCoord")
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (map_scale, map_scale, map_scale)
    nt.links.new(texcoord.outputs["UV"], mapping.inputs["Vector"])
    tex_d = nt.nodes.new("ShaderNodeTexImage")
    tex_d.image = diff
    nt.links.new(mapping.outputs["Vector"], tex_d.inputs["Vector"])
    if tint_hex is not None:
        mean = img_mean_linear(diff)
        target = srgb_lin(tint_hex)
        tint = tuple(
            float(np.clip((target[i] / mean[i]) * extra_dark, 0.05, 3.0))
            for i in range(3))
        mix = nt.nodes.new("ShaderNodeMixRGB")
        mix.blend_type = "MULTIPLY"
        mix.inputs["Fac"].default_value = 1.0
        mix.inputs["Color2"].default_value = (*tint, 1.0)
        nt.links.new(tex_d.outputs["Color"], mix.inputs["Color1"])
        nt.links.new(mix.outputs["Color"], bsdf.inputs["Base Color"])
        print("TINT", mat_name, "mean=", tuple(round(v, 3) for v in mean),
              "tint=", tuple(round(v, 2) for v in tint))
    else:
        nt.links.new(tex_d.outputs["Color"], bsdf.inputs["Base Color"])
    tex_r = nt.nodes.new("ShaderNodeTexImage")
    tex_r.image = rough
    nt.links.new(mapping.outputs["Vector"], tex_r.inputs["Vector"])
    if rough_scale != 1.0:
        mul = nt.nodes.new("ShaderNodeMath")
        mul.operation = "MULTIPLY"
        mul.inputs[1].default_value = rough_scale
        nt.links.new(tex_r.outputs["Color"], mul.inputs[0])
        nt.links.new(mul.outputs["Value"], bsdf.inputs["Roughness"])
    else:
        nt.links.new(tex_r.outputs["Color"], bsdf.inputs["Roughness"])
    tex_n = nt.nodes.new("ShaderNodeTexImage")
    tex_n.image = nor
    nt.links.new(mapping.outputs["Vector"], tex_n.inputs["Vector"])
    nrm = nt.nodes.new("ShaderNodeNormalMap")
    nrm.inputs["Strength"].default_value = normal_strength
    nt.links.new(tex_n.outputs["Color"], nrm.inputs["Color"])
    nt.links.new(nrm.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def apply_photo_materials():
    photo_pbr("Wall_Cream_PBR", "plastered_wall", tint_hex="#E8DC9D", map_scale=1.36)
    photo_pbr("Trim_SkyBlue_PBR", "blue_plaster_weathered", tint_hex="#73B8D4", map_scale=1.36)
    photo_pbr("Roof_Slab_Sky_PBR", "blue_plaster_weathered", tint_hex="#73B8D4",
              map_scale=1.36, rough_scale=0.85)
    photo_pbr("Ground_Patio_PBR", "concrete_pavement", map_scale=1.2)
    photo_pbr("Cancha_PBR", "concrete_pavement", tint_hex="#6FA8C8", map_scale=1.2)
    photo_pbr("Gradas_Riser_PBR", "concrete_pavement", tint_hex="#9AA0A4", map_scale=0.5)
    photo_pbr("Comedor_Roof_PBR", "corrugated_iron", tint_hex="#A8322D",
              map_scale=2.0, metallic=0.55, rough_scale=1.1, normal_strength=1.0)
    photo_pbr("Grass_PBR", "leafy_grass", map_scale=0.8)
    photo_pbr("Soil_PBR", "farm_soil", map_scale=0.75)
    photo_pbr("Flagpole_Steel", "metal_plate_02", map_scale=2.0, metallic=1.0,
              rough_scale=0.75)
    photo_pbr("Gate_Iron", "metal_plate_02", tint_hex="#232527", map_scale=2.0,
              metallic=0.9, rough_scale=1.15)
    print("PHOTO_MATERIALS_DONE")


def setup_hdri_world():
    scene = bpy.context.scene
    world = scene.world or bpy.data.worlds.new("World")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 1.0
    env = nt.nodes.new("ShaderNodeTexEnvironment")
    img = load_img(os.path.join(DL, "hdri", "kiara_3_morning_2k.hdr"))
    env.image = img
    texcoord = nt.nodes.new("ShaderNodeTexCoord")
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Rotation"].default_value = (0, 0, HDRI_ROT_Z)
    nt.links.new(texcoord.outputs["Generated"], mapping.inputs["Vector"])
    nt.links.new(mapping.outputs["Vector"], env.inputs["Vector"])
    nt.links.new(env.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    print("HDRI_WORLD_DONE")


def group_bbox(objs):
    mins = Vector((1e9, 1e9, 1e9))
    maxs = Vector((-1e9, -1e9, -1e9))
    for o in objs:
        if o.type != "MESH":
            continue
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            mins = Vector((min(mins.x, w.x), min(mins.y, w.y), min(mins.z, w.z)))
            maxs = Vector((max(maxs.x, w.x), max(maxs.y, w.y), max(maxs.z, w.z)))
    return mins, maxs


def decimate_to(obj, target):
    n = len(obj.data.polygons)
    if n <= target:
        return
    mod = obj.modifiers.new("Decimate", "DECIMATE")
    mod.decimate_type = "COLLAPSE"
    mod.ratio = target / n
    mod.use_collapse_triangulate = True
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    print("DECIMATE", obj.name, n, "->", target, flush=True)
    bpy.ops.object.modifier_apply(modifier=mod.name)
    obj.select_set(False)


def fix_alpha_materials(objs):
    for o in objs:
        if o.type != "MESH":
            continue
        for m in o.data.materials:
            if m and m.use_nodes:
                try:
                    m.use_backface_culling = False
                except Exception:
                    pass
                for attr, val in (("surface_render_method", "DITHERED"), ("blend_method", "CLIP")):
                    try:
                        setattr(m, attr, val)
                    except Exception:
                        pass


def place_group(template_objs, name_prefix, loc, yaw_deg, target_h,
                extra_rot_z=0.0):
    """Duplicate template group (shared mesh data) scaled/oriented into place."""
    mins, maxs = group_bbox(template_objs)
    h0 = maxs.z - mins.z
    s = target_h / h0 if h0 > 1e-6 else 1.0
    base = Matrix.Translation(Vector(loc)) @ Matrix.Rotation(
        np.radians(yaw_deg + extra_rot_z), 4, "Z") @ Matrix.Diagonal((s, s, s, 1.0))
    # shift so template bbox min-z sits on loc.z and center-x/y on loc.xy
    center = Vector(((mins.x + maxs.x) / 2, (mins.y + maxs.y) / 2, mins.z))
    out = []
    for o in template_objs:
        if o.type != "MESH":
            continue
        c = o.copy()
        bpy.context.scene.collection.objects.link(c)
        c.name = name_prefix
        c.matrix_world = base @ Matrix.Translation(-center) @ o.matrix_world
        out.append(c)
    return out


def import_gltf(path):
    before = set(bpy.context.scene.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    return [o for o in bpy.context.scene.objects if o not in before]


def delete_objects(objs):
    for o in list(objs):
        if o and o.name in bpy.data.objects:
            bpy.data.objects.remove(o, do_unlink=True)


def swap_trees():
    spots = [
        ("Tree_0_Trunk", "Tree_0_Crown", 4.3, 20),
        ("Tree_2_Trunk", "Tree_2_Crown", 4.6, 140),
        ("Tree_Comedor_Trunk", "Tree_Comedor_Crown", 4.4, 260),
        ("Extra_Tree_Kinder_Trunk", "Extra_Tree_Kinder_Crown", 4.2, 75),
        ("Extra_Tree_Primaria_Trunk", "Extra_Tree_Primaria_Crown", 4.5, 310),
    ]
    old_all = []
    spot_data = []
    for trunk_name, crown_name, height, yaw in spots:
        trunk = bpy.data.objects.get(trunk_name)
        crown = bpy.data.objects.get(crown_name)
        if trunk:
            w = trunk.matrix_world.translation
            spot_data.append((crown_name, (w.x, w.y, 0.45), height, yaw))
            old_all += [trunk, crown]
    t1 = import_gltf(os.path.join(DL, "models", "island_tree_01_1k.gltf"))
    for o in t1:
        if o.type == "MESH":
            decimate_to(o, 14000)
    fix_alpha_materials(t1)
    t2 = import_gltf(os.path.join(DL, "models", "island_tree_02_1k.gltf"))
    for o in t2:
        if o.type == "MESH":
            decimate_to(o, 14000)
    fix_alpha_materials(t2)
    templates = [t1, t2, t1, t2, t1]
    for (crown_name, loc, height, yaw), template in zip(spot_data, templates):
        place_group(template, crown_name, loc, yaw, height)
        print("TREE_PLACED", crown_name, loc, flush=True)
    for o in t1 + t2:
        if o.type == "MESH":
            bpy.data.objects.remove(o, do_unlink=True)
    delete_objects(old_all)
    print("TREES_DONE")


def swap_shrubs():
    spots = []
    old_all = []
    for o in list(bpy.context.scene.objects):
        if "_Shrub_" in o.name and o.type == "MESH":
            # procedural canopies were joined with baked transforms (object at
            # origin) — use world bbox center instead of object location
            mn, mx = group_bbox([o])
            spots.append((o.name, ((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, 0.48)))
            old_all.append(o)
    s1 = import_gltf(os.path.join(DL, "models", "shrub_01_1k.gltf"))
    for o in s1:
        if o.type == "MESH":
            decimate_to(o, 4000)
    fix_alpha_materials(s1)
    s3 = import_gltf(os.path.join(DL, "models", "shrub_03_1k.gltf"))
    for o in s3:
        if o.type == "MESH":
            decimate_to(o, 4000)
    fix_alpha_materials(s3)
    yaws = [10, 95, 180, 265, 40, 130, 220, 310]
    for i, (sname, loc) in enumerate(spots):
        template = s1 if i % 2 == 0 else s3
        place_group(template, sname, loc, yaws[i % len(yaws)], 0.85)
        print("SHRUB_PLACED", sname, loc, flush=True)
    for o in s1 + s3:
        if o.type == "MESH":
            bpy.data.objects.remove(o, do_unlink=True)
    delete_objects(old_all)
    print("SHRUBS_DONE")


def swap_bus():
    old_all = [o for o in bpy.context.scene.objects if o.name.startswith("Bus_")]
    bus = import_gltf(os.path.join(DL, "models", "yellow_school_bus_mint.glb"))
    mins, maxs = group_bbox(bus)
    print("BUS_NATIVE_DIMS", tuple(round(float(maxs[i] - mins[i]), 2) for i in range(3)), flush=True)
    placed = place_group(bus, "Bus_TRAE", (-4.2, -19.5, 0.0), 0, 3.11, extra_rot_z=90.0)
    for o in bus:
        if o.type == "MESH":
            bpy.data.objects.remove(o, do_unlink=True)
    # TRAE blue side stripes
    stripe_mat = bpy.data.materials.new("TRAE_Stripe_Blue")
    stripe_mat.use_nodes = True
    b = stripe_mat.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*srgb_lin("#17508F"), 1.0)
    b.inputs["Roughness"].default_value = 0.35
    b.inputs["Metallic"].default_value = 0.15
    for sy in (-1.24, 1.24):
        bpy.ops.mesh.primitive_cube_add(location=(-4.2, -19.5 + sy, 1.25))
        s = bpy.context.active_object
        s.name = "Bus_TRAE_Stripe"
        s.dimensions = (7.4, 0.04, 0.32)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        s.data.materials.append(stripe_mat)
    delete_objects(old_all)
    print("BUS_DONE placed=", len(placed), flush=True)


FBX_DIR = os.path.join(
    DL, "quaternius", "Ultimate Animated Character Pack - Nov 2019", "FBX")


def flat_mat2(name, hexcol, roughness=0.65):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*srgb_lin(hexcol), 1.0)
    b.inputs["Roughness"].default_value = roughness
    b.inputs["Metallic"].default_value = 0.0
    return m


def bake_character(fbx_name):
    """Import FBX, bake Idle pose into static meshes + object-linked tint slots."""
    before = set(bpy.context.scene.objects)
    bpy.ops.import_scene.fbx(filepath=os.path.join(FBX_DIR, fbx_name))
    new = [o for o in bpy.context.scene.objects if o not in before]
    arm = next((o for o in new if o.type == "ARMATURE"), None)
    meshes = [o for o in new if o.type == "MESH"]
    if arm is not None and arm.animation_data:
        idle = None
        for a in bpy.data.actions:
            if "idle" in a.name.lower():
                idle = a
                break
        if idle is not None:
            arm.animation_data.action = idle
            try:
                fr = idle.frame_range
                bpy.context.scene.frame_set(int((fr[0] + fr[1]) / 2))
            except Exception as e:
                print("idle frame fallback", e)
    dg = bpy.context.evaluated_depsgraph_get()
    for o in meshes:
        ev = o.evaluated_get(dg)
        baked = bpy.data.meshes.new_from_object(ev, depsgraph=dg)
        o.data = baked
        o.modifiers.clear()
        # detach from armature parenting, bake world transform into verts
        o.parent = None
        bpy.ops.object.select_all(action="DESELECT")
        o.select_set(True)
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        o.select_set(False)
    for o in new:
        if o.type != "MESH" and o.name in bpy.data.objects:
            bpy.data.objects.remove(o, do_unlink=True)
    for a in list(bpy.data.actions):
        bpy.data.actions.remove(a)
    return meshes


def tint_character(objs, skin_hex, hair_hex, shirt_hex, pants_hex):
    skin = flat_mat2("HumanSkin_" + skin_hex.strip("#"), skin_hex, 0.55)
    hairm = flat_mat2("HumanHair_" + hair_hex.strip("#"), hair_hex, 0.8)
    shirt = flat_mat2("UniformTop_" + shirt_hex.strip("#"), shirt_hex, 0.7)
    pants = flat_mat2("UniformBottom_" + pants_hex.strip("#"), pants_hex, 0.75)
    mapping = (("skin", skin), ("face", None), ("hair", hairm),
               ("shirt", shirt), ("top", shirt), ("body_top", shirt),
               ("pant", pants), ("belt", None))
    for o in objs:
        if o.type != "MESH":
            continue
        o.data = o.data.copy()
        for i, slot in enumerate(list(o.data.materials)):
            if slot is None:
                continue
            lname = slot.name.lower()
            for key, mat in mapping:
                if key in lname and mat is not None:
                    o.data.materials[i] = mat
                    break


def facing_yaw(objs):
    """Yaw (deg) rotating the figure's front (Face-material centroid offset)
    to +Y. Falls back to 0 when no Face material is found."""
    for o in objs:
        if o.type != "MESH":
            continue
        face_idx = None
        skin_idx = None
        for i, m in enumerate(o.data.materials):
            if m and "face" in m.name.lower():
                face_idx = i
            if m and "skin" in m.name.lower():
                skin_idx = i
        if face_idx is None:
            continue
        cents = []
        top = [v.co for v in o.data.vertices if v.co.z > 0.82 * max(
            (vv.co.z for vv in o.data.vertices), default=1.0)]
        if not top:
            continue
        hc = sum(top, Vector((0, 0, 0))) / len(top)
        for p in o.data.polygons:
            if p.material_index == face_idx:
                cents.append(p.center)
        if not cents:
            continue
        fc = sum(cents, Vector((0, 0, 0))) / len(cents)
        f = Vector((fc.x - hc.x, fc.y - hc.y, 0))
        if f.length < 1e-6:
            continue
        return float(np.degrees(np.arctan2(f.x, f.y)))
    return 0.0


def swap_people():
    old_all = [o for o in bpy.context.scene.objects
               if o.name.startswith("Student_") or o.name == "Teacher"]
    spots = [
        ("Student_1", "Casual_Male.fbx", (-4.4, 3.1, 0.0), 1.24, "#8D5A3B", "#1C1712", False),
        ("Student_2", "Casual_Female.fbx", (-3.3, 3.1, 0.0), 1.30, "#6E452B", "#241A12", False),
        ("Student_3", "Casual2_Male.fbx", (-2.2, 3.1, 0.0), 1.19, "#A9744F", "#1C1712", False),
        ("Student_4", "Casual2_Female.fbx", (-1.1, 3.1, 0.0), 1.34, "#5C3A26", "#191512", False),
        ("Student_5", "Casual3_Female.fbx", (1.1, 3.1, 0.0), 1.26, "#8D5A3B", "#3A2A1C", False),
        ("Student_6", "Casual3_Male.fbx", (2.2, 3.1, 0.0), 1.21, "#6E452B", "#1C1712", False),
        ("Student_7", "BaseCharacter.fbx", (3.3, 3.1, 0.0), 1.29, "#A9744F", "#241A12", False),
        ("Teacher", "Doctor_Male_Young.fbx", (1.9, 4.7, 0.0), 1.68, "#6E452B", "#2A1E14", True),
    ]
    for name, fbx, loc, target_h, skin_hex, hair_hex, is_teacher in spots:
        objs = bake_character(fbx)
        shirt_hex = "#F0EDE6" if is_teacher else "#7FB2DD"
        pants_hex = "#333A42" if is_teacher else "#1E2E52"
        tint_character(objs, skin_hex, hair_hex, shirt_hex, pants_hex)
        yaw0 = facing_yaw(objs)
        yaw = yaw0 + (180.0 if is_teacher else 0.0)
        placed = place_group(objs, name, loc, yaw, target_h)
        for o in objs:
            if o.name in bpy.data.objects and o.type == "MESH":
                bpy.data.objects.remove(o, do_unlink=True)
        print("PERSON_PLACED", name, fbx, "yaw0=", round(yaw0, 1), flush=True)
    delete_objects(old_all)
    print("PEOPLE_DONE")


def downscale_images():
    for img in list(bpy.data.images):
        w, h = img.size
        m = max(w, h)
        if m > 1024:
            s = 1024 / m
            img.scale(max(1, int(w * s)), max(1, int(h * s)))
            print("DOWNSCALED", img.name, w, h)
    print("IMAGES_OK")


def add_bus_camera():
    if bpy.data.objects.get("Camera_Bus"):
        return
    cam_data = bpy.data.cameras.new("Camera_Bus")
    cam = bpy.data.objects.new("Camera_Bus", cam_data)
    bpy.context.scene.collection.objects.link(cam)
    cam.location = (3.5, -25.0, 2.0)
    cam_data.lens = 35
    d = Vector((-4.2, -19.5, 1.6)) - Vector(cam.location)
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    print("BUS_CAMERA_DONE")


def main():
    apply_photo_materials()
    setup_hdri_world()
    swap_trees()
    swap_shrubs()
    swap_bus()
    swap_people()
    add_bus_camera()
    downscale_images()
    for m in list(bpy.data.materials):
        if m.users == 0:
            bpy.data.materials.remove(m)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
    print("PHOTO_BLEND_SAVED", flush=True)
    bpy.ops.export_scene.gltf(
        filepath=GLB_OUT, export_format="GLB", export_yup=True,
        export_apply=True, export_cameras=False, export_lights=False,
        export_materials="EXPORT", export_image_format="JPEG",
        export_image_quality=85)
    print("PHOTO_GLB_DONE", GLB_OUT, flush=True)


main()





