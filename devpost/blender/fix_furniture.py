import bpy
import numpy as np
import os
from mathutils import Vector

BLEND_OUT = r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia_upgraded.blend"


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


def join_parts(parts, name):
    parts = [p for p in parts if p]
    bpy.ops.object.select_all(action="DESELECT")
    for p in parts:
        p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    out = bpy.context.active_object
    out.name = name
    # bake transforms so copies can be placed by location alone
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return out


def make_gable(y_center, label):
    y0, y1 = y_center - 0.15, y_center + 0.15
    A = (-20, y0, 3.5); B = (-6, y0, 3.5); C = (-13, y0, 5.12)
    D = (-20, y1, 3.5); E = (-6, y1, 3.5); F = (-13, y1, 5.12)
    verts = [A, B, C, D, E, F]
    faces = [(0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)]
    me = bpy.data.meshes.new(label)
    me.from_pydata(verts, [], faces)
    me.update()
    o = bpy.data.objects.new(label, me)
    bpy.context.scene.collection.objects.link(o)
    o.data.materials.append(bpy.data.materials["Wall_Cream_PBR"])
    return o


def main():
    # remove sunken furniture copies/templates
    old = [o for o in bpy.context.scene.objects
           if o.name.startswith("Cafeteria_Table") or o.name.startswith("Cafeteria_Chair")]
    for o in old:
        bpy.data.objects.remove(o, do_unlink=True)
    print("OLD_FURNITURE_REMOVED", len(old), flush=True)

    wood = flat_mat("Cafeteria_Wood", "#8A5A33", 0.55)
    metal = bpy.data.materials["Gate_Iron"]
    parts = [box("TableTop", (0, 0, 0.74), (0.95, 3.4, 0.06))]
    for dx in (-0.38, 0.38):
        for dy in (-1.5, 1.5):
            parts.append(box("TableLeg", (dx, dy, 0.37), (0.07, 0.07, 0.71)))
    table = join_parts(parts, "Cafeteria_Table_Template")
    table.data.materials.append(wood)
    table.data.materials.append(metal)
    for p in table.data.polygons:
        p.material_index = 0 if p.center.z > 0.7 else 1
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

    for rx in (-17.2, -14.6, -12.0, -9.4):
        for ty in (-4.8, 0.0, 4.8):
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
    print("FURNITURE_R2_DONE", flush=True)

    # gable infills + raise west/east walls to roof underside
    make_gable(7.85, "Comedor_Gable_North")
    make_gable(-7.85, "Comedor_Gable_South")
    west = bpy.data.objects.get("Comedor_WestWall")
    if west:
        west.dimensions = (0.3, 16.0, 4.4)
        west.location = (-19.85, 0, 2.2)
        bpy.ops.object.select_all(action="DESELECT")
        west.select_set(True)
        bpy.context.view_layer.objects.active = west
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    lintel = bpy.data.objects.get("Comedor_EastLintel")
    if lintel:
        lintel.dimensions = (0.24, 15.6, 1.5)
        lintel.location = (-6.12, 0, 3.65)
        bpy.ops.object.select_all(action="DESELECT")
        lintel.select_set(True)
        bpy.context.view_layer.objects.active = lintel
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    print("GABLES_DONE", flush=True)

    # transparent light glass everywhere (interior reads through it)
    gm = bpy.data.materials.get("Glass_Dark")
    if gm and gm.use_nodes:
        b = gm.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (*srgb_lin("#A8C4D4"), 1.0)
        b.inputs["Alpha"].default_value = 0.38
        b.inputs["Roughness"].default_value = 0.12
        for attr, val in (("surface_render_method", "BLENDED"), ("blend_method", "BLEND")):
            try:
                setattr(gm, attr, val)
            except Exception:
                pass
    print("GLASS_DONE", flush=True)

    # pull gallery close-up camera back
    cam = bpy.data.objects.get("Camera_Gallery")
    if cam:
        cam.location = (0.5, 8.0, 2.6)
        d = Vector((13.0, 8.0, 3.2)) - Vector(cam.location)
        cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()

    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
    print("FURNITURE_R2_SAVED", flush=True)


main()
