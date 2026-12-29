"""Upgrade blockout flat materials -> packed procedural PBR texture maps (<=1024),
box-projected UVs at real texel density, Nishita 8am sky + matching sun.
Run: blender --background Escuela_work.blend --python upgrade_materials.py
Saves back to the same .blend."""
import bpy
import numpy as np
from mathutils import Vector

rng_global = np.random.default_rng(20261226)


def tile_noise(h, w, seed, waves=110, kmax=64, power=1.6):
    """Perfectly tileable smooth noise: sum of integer-frequency sine waves."""
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    out = np.zeros((h, w), dtype=np.float32)
    amp_sum = 0.0
    for _ in range(waves):
        kx = int(rng.integers(-kmax, kmax + 1))
        ky = int(rng.integers(-kmax, kmax + 1))
        if kx == 0 and ky == 0:
            continue
        k = max(1.0, float(np.hypot(kx, ky)))
        amp = 1.0 / (k ** power)
        phase = rng.uniform(0, 2 * np.pi)
        out += amp * np.sin(2 * np.pi * (kx * xx / w + ky * yy / h) + phase)
        amp_sum += amp
    out /= max(amp_sum, 1e-6)
    out = out / (np.std(out) + 1e-9) * 0.5 + 0.5
    return np.clip(out, 0, 1)


def tile_blur(a, sigma):
    """Tileable Gaussian blur via FFT."""
    if sigma <= 0:
        return a
    fy = np.fft.fftfreq(a.shape[0])[:, None]
    fx = np.fft.fftfreq(a.shape[1])[None, :]
    g = np.exp(-(fx * fx + fy * fy) / (2 * (sigma / a.shape[1]) ** 2))
    return np.real(np.fft.ifft2(np.fft.fft2(a) * g)).astype(np.float32)


def height_to_normal(height, strength=1.0):
    dx = np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)
    dy = np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)
    n = np.dstack([-dx * strength, dy * strength, np.ones_like(height)])
    ln = np.linalg.norm(n, axis=2, keepdims=True) + 1e-9
    n = n / ln
    return (n * 0.5 + 0.5).astype(np.float32)


import os

TEX_DIR = r"C:\Users\User\StillPoint\devpost\blender\textures"
os.makedirs(TEX_DIR, exist_ok=True)


def make_image(name, rgb, colorspace="sRGB"):
    """rgb: HxWx3 float32 0..1 linear (row 0 = top). Saves PNG (<=1024) + packs it.
    sRGB images get proper linear->sRGB encoding before the pixel write."""
    if colorspace == "sRGB":
        rgb = np.where(rgb <= 0.0031308, rgb * 12.92,
                       1.055 * np.power(np.clip(rgb, 0, None), 1 / 2.4) - 0.055)
        rgb = np.clip(rgb, 0, 1)
    h, w = rgb.shape[:2]
    img = bpy.data.images.new(name, w, h, alpha=False)
    img.colorspace_settings.name = colorspace  # before pixels: assigning after clears the buffer
    rgba = np.dstack([np.flipud(rgb), np.ones((h, w), dtype=np.float32)])
    img.pixels.foreach_set(rgba.astype(np.float32).ravel())
    img.update()
    path = os.path.join(TEX_DIR, name + ".png")
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    img.filepath_raw = "//textures/" + name + ".png"
    img.pack()
    return img


def srgb(hexstr):
    """#RRGGBB -> linear RGB tuple (Blender Principled base color is linear;
    texture images flagged sRGB handle their own conversion)."""
    h = hexstr.lstrip("#")
    vals = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    return tuple(v ** 2.2 for v in vals)


def stucco_maps(name, hexcol, size=512, seed=11, rough_lo=0.78, rough_hi=0.95,
                grain=0.10, blotch=0.07):
    base = np.array(srgb(hexcol), dtype=np.float32)
    fine = tile_noise(size, size, seed, waves=160, kmax=110, power=1.7)
    coarse = tile_noise(size, size, seed + 5, waves=36, kmax=10, power=1.3)
    shade = (1 - blotch) + blotch * 2 * coarse - grain + grain * 2 * fine
    diffuse = np.clip(base[None, None, :] * shade[:, :, None], 0, 1)
    rough = (rough_lo + (rough_hi - rough_lo) * fine).astype(np.float32)
    normal = height_to_normal(fine, strength=0.55)
    return (make_image(name + "_Base", diffuse, "sRGB"),
            make_image(name + "_Rough", rough[:, :, None].repeat(3, 2), "Non-Color"),
            make_image(name + "_Normal", normal, "Non-Color"))


def make_pbr(name, maps, metallic=0.0, rough_fallback=0.85, coat=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = rough_fallback
    if coat > 0 and "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = 0.25
    if maps:
        base_img, rough_img, normal_img = maps
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = base_img
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        if rough_img:
            tex_r = nt.nodes.new("ShaderNodeTexImage")
            tex_r.image = rough_img
            tex_r.image.colorspace_settings.name = "Non-Color"
            nt.links.new(tex_r.outputs["Color"], bsdf.inputs["Roughness"])
        if normal_img:
            tex_n = nt.nodes.new("ShaderNodeTexImage")
            tex_n.image = normal_img
            tex_n.image.colorspace_settings.name = "Non-Color"
            nrm = nt.nodes.new("ShaderNodeNormalMap")
            nrm.inputs["Strength"].default_value = 0.85
            nt.links.new(tex_n.outputs["Color"], nrm.inputs["Color"])
            nt.links.new(nrm.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def flat_pbr(name, hexcol, roughness=0.6, metallic=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*srgb(hexcol), 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    return mat


def ground_maps(size=1024):
    fine = tile_noise(size, size, 31, waves=170, kmax=130, power=1.8)
    coarse = tile_noise(size, size, 37, waves=40, kmax=9, power=1.4)
    stain = tile_noise(size, size, 41, waves=60, kmax=22, power=1.1)
    height = 0.55 * fine + 0.45 * coarse
    # expansion joints: dark groove lines every half tile (3 m at 6 m tile)
    yy, xx = np.mgrid[0:size, 0:size]
    joint_x = np.minimum(xx % (size // 2), (size // 2) - (xx % (size // 2)))
    joint_y = np.minimum(yy % (size // 2), (size // 2) - (yy % (size // 2)))
    joint = np.minimum(joint_x, joint_y) < 3
    height = height.copy()
    height[joint] -= 0.35
    gray = np.array(srgb("#B8B4AC"), dtype=np.float32)
    shade = 0.90 + 0.14 * coarse + 0.06 * fine - 0.10 * np.clip(stain - 0.62, 0, None) * 2
    diffuse = np.clip(gray[None, None, :] * shade[:, :, None], 0, 1)
    diffuse[joint] *= 0.62
    rough = np.clip(0.86 + 0.10 * fine - 0.05 * coarse, 0, 1).astype(np.float32)
    rough[joint] = 0.97
    normal = height_to_normal(height, strength=0.8)
    return (make_image("Ground_Base", diffuse, "sRGB"),
            make_image("Ground_Rough", rough[:, :, None].repeat(3, 2), "Non-Color"),
            make_image("Ground_Normal", normal, "Non-Color"))


def corrugated_maps(size=512, hexcol="#A8322D"):
    base = np.array(srgb(hexcol), dtype=np.float32)
    period = 16.0  # px per corrugation channel (~0.18 m at 5.76 m tile)
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    wave = 0.5 + 0.5 * np.sin(2 * np.pi * yy / period)
    height = wave.copy()
    seam = (xx % 128) < 2
    height[seam] -= 0.25
    fine = tile_noise(size, size, 53, waves=150, kmax=120, power=1.9)
    coarse = tile_noise(size, size, 59, waves=34, kmax=8, power=1.3)
    shade = 0.86 + 0.20 * wave + 0.05 * fine + 0.07 * (coarse - 0.5)
    diffuse = np.clip(base[None, None, :] * shade[:, :, None], 0, 1)
    # faint rusty weathering streaks
    streak = tile_noise(size, size, 61, waves=90, kmax=44, power=2.2)
    rusty = np.clip(streak - 0.68, 0, None) * 1.6
    diffuse[:, :, 0] = np.clip(diffuse[:, :, 0] + rusty * 0.10, 0, 1)
    diffuse[:, :, 1] = np.clip(diffuse[:, :, 1] - rusty * 0.05, 0, 1)
    diffuse[seam] *= 0.8
    rough = np.clip(0.42 + 0.22 * (1 - wave) + 0.12 * fine + rusty * 0.3, 0, 1)
    normal = height_to_normal(height + 0.08 * fine, strength=1.4)
    return (make_image("Corrugated_Base", diffuse, "sRGB"),
            make_image("Corrugated_Rough", rough[:, :, None].repeat(3, 2).astype(np.float32), "Non-Color"),
            make_image("Corrugated_Normal", normal, "Non-Color"))


def organic_maps(name, hexcol, size=512, seed=71, rough=0.95, streak_x=False):
    base = np.array(srgb(hexcol), dtype=np.float32)
    if streak_x:
        fine = tile_noise(size, size, seed, waves=120, kmax=20, power=1.5)
    else:
        fine = tile_noise(size, size, seed, waves=170, kmax=130, power=1.9)
    coarse = tile_noise(size, size, seed + 3, waves=40, kmax=10, power=1.3)
    height = 0.6 * fine + 0.4 * coarse
    shade = 0.82 + 0.30 * coarse + 0.12 * fine
    diffuse = np.clip(base[None, None, :] * shade[:, :, None], 0, 1)
    rough_arr = np.clip(rough - 0.06 + 0.10 * fine, 0, 1).astype(np.float32)
    normal = height_to_normal(height, strength=0.9)
    return (make_image(name + "_Base", diffuse, "sRGB"),
            make_image(name + "_Rough", rough_arr[:, :, None].repeat(3, 2), "Non-Color"),
            make_image(name + "_Normal", normal, "Non-Color"))


def build_materials():
    M = {}
    M["cream"] = make_pbr("Wall_Cream_PBR", stucco_maps("StuccoCream", "#E8DC9D", seed=11))
    M["sky"] = make_pbr("Trim_SkyBlue_PBR", stucco_maps("StuccoSky", "#73B8D4", seed=23))
    M["sky_roof"] = make_pbr("Roof_Slab_Sky_PBR", stucco_maps(
        "RoofSky", "#73B8D4", seed=29, rough_lo=0.55, rough_hi=0.8, grain=0.06))
    M["ground"] = make_pbr("Ground_Patio_PBR", ground_maps())
    M["corrugated"] = make_pbr("Comedor_Roof_PBR", corrugated_maps(), metallic=0.55)
    M["cancha"] = make_pbr("Cancha_PBR", stucco_maps(
        "CanchaBlue", "#6FA8C8", size=1024, seed=43, rough_lo=0.7, rough_hi=0.92, blotch=0.12))
    M["riser"] = make_pbr("Gradas_Riser_PBR", stucco_maps(
        "RiserConcrete", "#9AA0A4", size=512, seed=47, rough_lo=0.82, rough_hi=0.96))
    M["soil"] = make_pbr("Soil_PBR", organic_maps("Soil", "#4A3826", seed=71))
    M["grass"] = make_pbr("Grass_PBR", organic_maps("Grass", "#4E7A35", seed=79, rough=0.97))
    M["bark"] = make_pbr("Bark_PBR", organic_maps("Bark", "#6B4A2F", seed=83, streak_x=True))
    M["leaf"] = make_pbr("Leaf_PBR", organic_maps("Leaf", "#3E6B28", seed=89, rough=0.9))
    M["leaf_light"] = make_pbr("LeafLight_PBR", organic_maps("LeafLight", "#5C8A3C", seed=97, rough=0.9))
    M["red_paint"] = make_pbr("Paint_Red_PBR", stucco_maps(
        "PaintRed", "#A8322D", seed=101, rough_lo=0.5, rough_hi=0.72, grain=0.05))
    M["blue_paint"] = make_pbr("Paint_Blue_PBR", stucco_maps(
        "PaintBlue", "#2E5FA3", seed=103, rough_lo=0.5, rough_hi=0.72, grain=0.05))
    M["white_paint"] = make_pbr("Paint_White_PBR", stucco_maps(
        "PaintWhite", "#EDEAE2", seed=107, rough_lo=0.55, rough_hi=0.78, grain=0.05))
    M["ochre"] = make_pbr("Base_Ochre_PBR", stucco_maps(
        "BaseOchre", "#C8A35C", seed=109, rough_lo=0.8, rough_hi=0.95))
    M["steel"] = flat_pbr("Flagpole_Steel", "#C9CDD2", roughness=0.34, metallic=1.0)
    M["iron"] = flat_pbr("Gate_Iron", "#17181A", roughness=0.48, metallic=0.85)
    _by = stucco_maps("BusYellow", "#EEA90C", seed=113, rough_lo=0.16, rough_hi=0.3,
                      grain=0.02, blotch=0.02)
    M["bus_yellow"] = make_pbr("TRAE_Yellow_PBR", (_by[0], _by[1], None),
                               metallic=0.15, coat=0.7)
    _bb = stucco_maps("BusBlue", "#17508F", seed=127, rough_lo=0.18, rough_hi=0.32,
                      grain=0.02, blotch=0.02)
    M["bus_blue"] = make_pbr("TRAE_Blue_PBR", (_bb[0], _bb[1], None),
                             metallic=0.15, coat=0.7)
    M["glass"] = flat_pbr("Glass_Dark", "#10181D", roughness=0.12, metallic=0.0)
    M["tire"] = make_pbr("Tire_PBR", organic_maps("Rubber", "#1B1B1C", seed=131, rough=0.93))
    M["flag_red"] = make_pbr("Flag_Red_PBR", stucco_maps(
        "FlagRed", "#B03030", seed=137, rough_lo=0.8, rough_hi=0.92, grain=0.04, blotch=0.03))
    M["flag_blue"] = make_pbr("Flag_Blue_PBR", stucco_maps(
        "FlagBlue", "#24377E", seed=139, rough_lo=0.8, rough_hi=0.92, grain=0.04, blotch=0.03))
    M["leaf_light"].use_fake_user = True  # unused by blockout; props step needs it
    return M


def box_project_uv(obj, tile):
    """World-space box-projected UVs (tile = metres per texture repeat)."""
    me = obj.data
    if not me.uv_layers:
        me.uv_layers.new(name="UVMap")
    uv = me.uv_layers.active.data
    mw = obj.matrix_world
    for poly in me.polygons:
        n = poly.normal
        axis = int(np.argmax(np.abs([n.x, n.y, n.z])))
        others = [i for i in range(3) if i != axis]
        if axis == 1:
            others = [0, 2]
        for li in poly.loop_indices:
            v = me.vertices[me.loops[li].vertex_index].co
            w = mw @ v
            uv[li].uv = (w[others[0]] / tile, w[others[1]] / tile)


SLOT_MAP_KEYS = [
    ("Wall_Cream", "cream", 3.0),
    ("Trim_SkyBlue", "sky", 3.0),
    ("_Body", "cream", 3.0),
    ("_Roof", "sky_roof", 3.0),
    ("_Slab", "sky_roof", 3.0),
    ("Patio_Concrete", "ground", 6.0),
    ("Roof_Red", "corrugated", 5.76),
    ("Pole_Steel", "steel", 1.0),
    ("Gate_Black", "iron", 1.0),
    ("Soil", "soil", 1.2),
    ("Grass", "grass", 2.0),
    ("Tree_Trunk", "bark", 1.0),
    ("Tire", "tire", 1.0),
    ("TRAE_Yellow", "bus_yellow", 4.0),
    ("TRAE_Blue", "bus_blue", 4.0),
    ("TRAE_Black", "glass", 1.0),
    ("Base_Red", "red_paint", 1.5),
    ("Base_Blue", "blue_paint", 1.5),
    ("Base_White", "white_paint", 1.5),
    ("Base_Ochre", "ochre", 3.0),
    ("Shrub_Leaf", "leaf", 1.0),
    ("Tree_Leaf", "leaf", 1.5),
]


def base_name(name):
    return name[:-4] if name.endswith(".001") else name


def assign_materials(M):
    done_uv = set()
    for obj in bpy.context.scene.objects:
        if obj.type != "MESH":
            continue
        name = obj.name
        # object-level overrides
        override = None
        tile = None
        if name == "Ground_Patio":
            override, tile = M["ground"], 6.0
        elif name == "Cancha_Floor":
            override, tile = M["cancha"], 6.0
        elif name.startswith("Gradas_"):
            override, tile = M["riser"], 1.5
        elif name.startswith("Comedor_Roof"):
            override, tile = M["corrugated"], 5.76
        elif name == "Flagpole":
            override, tile = M["steel"], 1.0
        elif name.startswith("Flag_TL") or name.startswith("Flag_BR"):
            override, tile = M["flag_blue"], 0.4
        elif name.startswith("Flag_TR") or name.startswith("Flag_BL"):
            override, tile = M["flag_red"], 0.4
        elif name.startswith("Flag_Cross"):
            override, tile = M["white_paint"], 0.4
        elif name.startswith("FlagBase_Lower_Red"):
            override, tile = M["red_paint"], 1.5
        elif name.startswith("FlagBase_Lower_Blue"):
            override, tile = M["blue_paint"], 1.5
        elif name.startswith("FlagBase_Cap"):
            override, tile = M["white_paint"], 1.5
        elif name.startswith("Bus_"):
            if "Wheel" in name:
                override, tile = M["tire"], 1.0
            elif "Windows" in name:
                override, tile = M["glass"], 1.0
            elif "Stripe" in name:
                override, tile = M["bus_blue"], 4.0
            else:
                override, tile = M["bus_yellow"], 4.0
        elif name.startswith("Gate_"):
            override, tile = M["iron"], 1.0
        me = obj.data
        for i, slot in enumerate(list(me.materials)):
            if slot is None:
                continue
            bn = slot.name
            if override is not None:
                me.materials[i] = override
                continue
            for key, mkey, ttile in SLOT_MAP_KEYS:
                if key in bn:
                    me.materials[i] = M[mkey]
                    if tile is None:
                        tile = ttile
                    break
        skip_uv = any(s in name for s in ("Crown", "Shrub", "Trunk", "Wheel"))
        if tile is not None and not skip_uv and me.name not in done_uv:
            if me.users > 1:
                obj.data = me.copy()
                me = obj.data
            box_project_uv(obj, tile)
            done_uv.add(me.name)


def setup_sky():
    scene = bpy.context.scene
    world = scene.world or bpy.data.worlds.new("World")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.85
    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = "MULTIPLE_SCATTERING"  # Nishita physical sky (Blender 5.x name)
    sky.altitude = 0.0
    sky.sun_elevation = np.radians(30.0)
    sky.sun_rotation = np.radians(105.0)
    for attr, val in (("air_density", 1.0), ("dust_density", 2.0), ("ozone_density", 3.0)):
        if hasattr(sky, attr):
            try:
                setattr(sky, attr, val)
            except Exception as e:
                print("sky attr skipped", attr, e)
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    # crisp morning sun from ESE (azimuth 105 deg from north, elevation 30 deg)
    el = np.radians(30.0)
    az = np.radians(105.0)
    sun_dir = Vector((np.cos(el) * np.sin(az), np.cos(el) * np.cos(az), np.sin(el)))
    light_data = bpy.data.lights.new("Sun_8AM", "SUN")
    light_data.energy = 3.4
    light_data.color = (1.0, 0.94, 0.85)
    light_data.angle = np.radians(0.6)
    sun = bpy.data.objects.new("Sun_8AM", light_data)
    scene.collection.objects.link(sun)
    sun.rotation_euler = (-sun_dir).to_track_quat("-Z", "Y").to_euler()
    print("SKY_SETUP sun_dir=", tuple(round(float(v), 3) for v in sun_dir))


def main():
    M = build_materials()
    assign_materials(M)
    setup_sky()
    bpy.ops.wm.save_as_mainfile(
        filepath=r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia_upgraded.blend")
    print("MATERIALS_DONE saved upgraded blend")


main()




