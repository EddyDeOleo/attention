import bpy
import numpy as np
import os
from mathutils import Vector

BLEND_OUT = r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia_upgraded.blend"
GLB_OUT = r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia.glb"


def srgb_lin(hexcol):
    h = hexcol.lstrip("#")
    vals = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    return tuple(v ** 2.2 for v in vals)


def flat_mat(name, hexcol, roughness=0.6, metallic=0.0):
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


def box(name, loc, dims, mat=None):
    bpy.ops.mesh.primitive_cube_add(location=loc)
    o = bpy.context.active_object
    o.name = name
    o.dimensions = dims
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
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


def add_window_y(frame_parts, glass_parts, x, face_y, side, zc, w=1.5, h=1.3):
    """Window on a Y-facing wall (normal = side * +Y)."""
    frame_parts.append(box("WinFrame", (x, face_y + side * 0.02, zc), (w, 0.09, h)))
    glass_parts.append(box("WinGlass", (x, face_y + side * 0.055, zc), (w - 0.16, 0.05, h - 0.16)))
    frame_parts.append(box("WinMullV", (x, face_y + side * 0.07, zc), (0.06, 0.04, h - 0.16)))
    frame_parts.append(box("WinMullH", (x, face_y + side * 0.07, zc), (w - 0.16, 0.04, 0.06)))
    frame_parts.append(box("WinSill", (x, face_y + side * 0.05, zc - h / 2 - 0.03), (w + 0.12, 0.18, 0.07)))


def gallery(bname, cy, side, frames, glass, doors):
    """Recessed gallery on the side*Y face of a 3-story block."""
    sky = bpy.data.materials["Trim_SkyBlue_PBR"]
    slabm = bpy.data.materials["Roof_Slab_Sky_PBR"]
    cream = bpy.data.materials["Wall_Cream_PBR"]
    rail = flat_mat("Rail_White", "#E8ECEE", 0.35, metallic=0.8)
    face_y = cy + side * 3.6
    outer_y = face_y + side * 1.8
    x0, x1 = 8.6, 21.0
    L = x1 - x0
    cx = (x0 + x1) / 2
    col_y = outer_y - side * 0.15
    slabs, sky_parts, cream_parts, rail_parts = [], [], [], []
    for z in (0.09, 3.29, 6.49, 9.69):
        slabs.append(box(f"{bname}_GalSlab", (cx, face_y + side * 0.95, z), (L + 0.3, 2.1, 0.18)))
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
    # windows + doors on the wall face inside the gallery
    for zc in (1.9, 5.1, 8.3):
        for x in np.linspace(x0 + 1.4, x1 - 1.4, 5):
            add_window_y(frames, glass, float(x), face_y, side, zc)
    for dx in (x0 + 1.6, cx, x1 - 1.6):
        doors.append(box(f"{bname}_Door", (float(dx), face_y + side * 0.04, 1.08), (1.15, 0.08, 2.16)))
    join_parts(slabs, f"Gallery_Slabs_{bname}", slabm)
    join_parts(sky_parts, f"Gallery_Sky_{bname}", sky)
    join_parts(cream_parts, f"Gallery_Parapet_{bname}", cream)
    join_parts(rail_parts, f"Gallery_Rails_{bname}", rail)
    print("GALLERY_DONE", bname, "side", side, flush=True)


def tile_material():
    import numpy as _np
    size = 512
    arr = _np.full((size, size, 3), 0.92, dtype=_np.float32)
    # faint warm variation + grout lines every 128 px (4x4 tiles)
    rng = _np.random.default_rng(5)
    noise = rng.random((size // 32, size // 32)).astype(_np.float32)
    big = _np.repeat(_np.repeat(noise, 32, axis=0), 32, axis=1)[:size, :size]
    arr *= (0.94 + 0.09 * big)[:, :, None]
    arr[128:, :, 1] *= 0.99
    for k in range(0, size, 128):
        arr[max(0, k - 2):k + 2, :, :] *= 0.55
        arr[:, max(0, k - 2):k + 2, :] *= 0.55
    img = bpy.data.images.new("ComedorTile", size, size, alpha=False)
    img.colorspace_settings.name = "sRGB"
    rgba = _np.dstack([_np.flipud(arr), _np.ones((size, size), dtype=_np.float32)])
    img.pixels.foreach_set(rgba.astype(_np.float32).ravel())
    img.update()
    mat = bpy.data.materials.new("Comedor_Floor_Tile")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.35
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (12, 12, 1)
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


def build_comedor(frames, glass):
    cream = bpy.data.materials["Wall_Cream_PBR"]
    # remove solid body + old placeholder table
    for nm in ("Comedor_Body", "Cafeteria_Table_Tray"):
        o = bpy.data.objects.get(nm)
        if o:
            bpy.data.objects.remove(o, do_unlink=True)
    walls = []
    # west wall
    walls.append(box("Comedor_WestWall", (-19.85, 0, 1.8), (0.3, 16.0, 3.6)))
    # east wall: sill + lintel strips, glass bays between existing columns
    walls.append(box("Comedor_EastSill", (-6.12, 0, 0.55), (0.24, 15.6, 1.1)))
    walls.append(box("Comedor_EastLintel", (-6.12, 0, 3.25), (0.24, 15.6, 0.7)))
    for gy in (-6, -2, 2, 6):
        glass.append(box("Comedor_EastGlass", (-6.12, gy, 2.0), (0.06, 3.5, 1.8)))
        frames.append(box("Comedor_EastFrameT", (-6.12, gy, 2.95), (0.1, 3.6, 0.1)))
        frames.append(box("Comedor_EastFrameB", (-6.12, gy, 1.05), (0.1, 3.6, 0.1)))
    # north/south end walls with centered doors + windows
    for sgn, label in ((1, "North"), (-1, "South")):
        wy = sgn * 7.85
        # bottom band (excluding door span)
        walls.append(box(f"Comedor_{label}WallBL", (-16.93, wy, 0.65), (6.15, 0.3, 1.3)))
        walls.append(box(f"Comedor_{label}WallBR", (-9.07, wy, 0.65), (6.15, 0.3, 1.3)))
        # mid band segments between windows/door
        for (xa, xb) in ((-20, -18.25), (-16.35, -13.85), (-12.15, -9.65), (-7.75, -6)):
            walls.append(box(f"Comedor_{label}WallMid", ((xa + xb) / 2, wy, 2.0), (xb - xa, 0.3, 1.4)))
        # top band full length (covers door head at 2.4)
        walls.append(box(f"Comedor_{label}WallTop", (-13, wy, 3.0), (14.0, 0.3, 1.2)))
        walls.append(box(f"Comedor_{label}DoorHead", (-13, wy, 2.55), (1.7, 0.3, 0.3)))
        for wx in (-17.3, -8.7):
            glass.append(box(f"Comedor_{label}Glass", (wx, wy, 2.0), (1.9, 0.06, 1.4)))
            frames.append(box(f"Comedor_{label}WinSill", (wx, wy + sgn * 0.08, 1.26), (2.1, 0.24, 0.08)))
    join_parts(walls, "Comedor_Walls", cream)
    # tiled floor
    floor = box("Comedor_Floor", (-13, 0, 0.03), (13.6, 15.4, 0.06), tile_material())
    print("COMEDOR_SHELL_DONE", flush=True)
    return floor


def build_furniture():
    wood = flat_mat("Cafeteria_Wood", "#8A5A33", 0.55)
    metal = bpy.data.materials["Gate_Iron"]
    # one long table template at origin (top along Y)
    parts = [box("TableTop", (0, 0, 0.74), (0.95, 3.4, 0.06))]
    for dx in (-0.38, 0.38):
        for dy in (-1.5, 1.5):
            parts.append(box("TableLeg", (dx, dy, 0.37), (0.07, 0.07, 0.71)))
    table = join_parts(parts, "Cafeteria_Table_Template")
    table.data.materials.append(wood)
    table.data.materials.append(metal)
    # assign: slot0 = top (first mesh) - rebuild slots by face z instead
    # simpler: top gets wood (slot created first), legs metal via second slot already appended;
    # assign per-face: faces with center z>0.7 -> wood(0), else metal(1)
    for p in table.data.polygons:
        p.material_index = 0 if p.center.z > 0.7 else 1
    # one chair template
    cparts = [box("ChairSeat", (0, 0, 0.45), (0.44, 0.44, 0.04)),
              box("ChairBack", (0, -0.21, 0.72), (0.44, 0.04, 0.5))]
    for dx in (-0.18, 0.18):
        for dy in (-0.18, 0.18):
            cparts.append(box("ChairLeg", (dx, dy, 0.22), (0.035, 0.035, 0.44)))
    chair = join_parts(cparts, "Cafeteria_Chair_Template")
    chair.data.materials.append(wood)
    chair.data.materials.append(metal)
    for p in chair.data.polygons:
        p.material_index = 0 if p.center.z > 0.4 else 1

    rows_x = [-17.2, -14.6, -12.0, -9.4]
    tables_y = [-4.8, 0.0, 4.8]
    for rx in rows_x:
        for ty in tables_y:
            t = table.copy()
            bpy.context.scene.collection.objects.link(t)
            t.name = "Cafeteria_Table"
            t.location = (rx, ty, 0.06)
            for sx in (-1, 1):
                for oy in (-1.1, 1.1):
                    c = chair.copy()
                    bpy.context.scene.collection.objects.link(c)
                    c.name = "Cafeteria_Chair"
                    c.location = (rx + sx * 0.72, ty + oy, 0.06)
                    c.rotation_euler = (0, 0, np.radians(-90 * sx))
    for tpl in (table, chair):
        if tpl.name in bpy.data.objects:
            bpy.data.objects.remove(tpl, do_unlink=True)
    # demo tray on front table near north entrance (row x=-12, table y=4.8)
    traym = bpy.data.materials["Paint_Red_PBR"]
    whitem = bpy.data.materials["Paint_White_PBR"]
    box("Cafeteria_DemoTray", (-12.0, 4.8, 0.84), (0.37, 0.27, 0.025), traym)
    bpy.ops.mesh.primitive_cone_add(vertices=14, radius1=0.085, radius2=0.095, depth=0.06,
                                    location=(-12.06, 4.77, 0.885))
    bowl = bpy.context.active_object; bowl.name = "Cafeteria_DemoBowl"
    bowl.data.materials.append(whitem)
    bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=0.033, radius2=0.038, depth=0.09,
                                    location=(-11.88, 4.88, 0.90))
    cup = bpy.context.active_object; cup.name = "Cafeteria_DemoCup"
    cup.data.materials.append(whitem)
    print("FURNITURE_DONE", flush=True)


def look_at(obj, target):
    d = Vector(target) - Vector(obj.location)
    obj.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


def add_cameras():
    specs = [
        ("Camera_Gallery", (3.5, 8.0, 2.3), (13.0, 8.2, 3.4), 35),
        ("Camera_ComedorInterior", (-13.0, -6.6, 1.7), (-13.0, 5.0, 1.1), 28),
    ]
    for cname, loc, tgt, lens in specs:
        if bpy.data.objects.get(cname):
            continue
        cam_data = bpy.data.cameras.new(cname)
        cam = bpy.data.objects.new(cname, cam_data)
        bpy.context.scene.collection.objects.link(cam)
        cam.location = loc
        cam_data.lens = lens
        look_at(cam, tgt)
    print("ARCH_CAMERAS_DONE", flush=True)


def main():
    # remove old west-facing windows/doors (joined groups from props pass)
    for nm in ("WindowFrames_All", "WindowGlass_All", "Doors_All"):
        o = bpy.data.objects.get(nm)
        if o:
            bpy.data.objects.remove(o, do_unlink=True)
    print("OLD_WINDOWS_REMOVED", flush=True)
    frames, glass, doors = [], [], []
    gallery("Primaria", 14.0, -1, frames, glass, doors)
    gallery("Apoyo", 2.0, +1, frames, glass, doors)
    gallery("Oficina", -10.0, -1, frames, glass, doors)
    # Kinder: windows+door on +Y face; entrance + window on -Y face
    for x in (10.5, 18.9):
        add_window_y(frames, glass, x, -18.4, +1, 1.9)
    doors.append(box("Kinder_DoorNorth", (14.7, -18.36, 1.08), (1.15, 0.08, 2.16)))
    doors.append(box("Kinder_DoorSouth", (14.7, -25.64, 1.08), (1.15, 0.08, 2.16)))
    add_window_y(frames, glass, 11.0, -25.6, -1, 1.9)
    add_window_y(frames, glass, 18.4, -25.6, -1, 1.9)
    # caseta re-add (was in deleted joined groups): west window + south door
    frames.append(box("Caseta_Frame", (3.23, -29.0, 1.7), (0.09, 1.1, 1.0)))
    glass.append(box("Caseta_Glass", (3.19, -29.0, 1.7), (0.05, 0.94, 0.84)))
    doors.append(box("Caseta_Door", (5.0, -30.78, 1.05), (1.0, 0.08, 2.1)))
    build_comedor(frames, glass)
    build_furniture()
    add_cameras()
    join_parts(frames, "WindowFrames_All", bpy.data.materials.get("Window_Frame") or flat_mat("Window_Frame", "#3A4249", 0.45, 0.65))
    join_parts(glass, "WindowGlass_All", bpy.data.materials["Glass_Dark"])
    join_parts(doors, "Doors_All", bpy.data.materials.get("Door_Navy") or flat_mat("Door_Navy", "#22395E", 0.5, 0.35))
    for m in list(bpy.data.materials):
        if m.users == 0:
            bpy.data.materials.remove(m)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
    bpy.ops.export_scene.gltf(
        filepath=GLB_OUT, export_format="GLB", export_yup=True,
        export_apply=True, export_cameras=False, export_lights=False,
        export_materials="EXPORT", export_image_format="JPEG",
        export_image_quality=60)
    print("ARCH_DONE MB=", round(os.path.getsize(GLB_OUT) / 1048576, 2), flush=True)


main()


