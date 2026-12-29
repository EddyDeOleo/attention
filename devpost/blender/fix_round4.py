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


def rebuild_galleries():
    for o in list(bpy.context.scene.objects):
        if o.name.startswith("Gallery_"):
            bpy.data.objects.remove(o, do_unlink=True)
    for nm in ("Planter_Primaria_Front_Bench_A", "Planter_Primaria_Front_Bench_B",
               "Planter_Primaria_Back_Bench_A", "Planter_Primaria_Back_Bench_B",
               "Planter_Kinder_Front_Bench_B", "Planter_Kinder_Back_Bench_B"):
        o = bpy.data.objects.get(nm)
        if o:
            bpy.data.objects.remove(o, do_unlink=True)
    print("OLD_GALLERIES_BENCHES_REMOVED", flush=True)
    sky = bpy.data.materials["Trim_SkyBlue_PBR"]
    slabm = bpy.data.materials["Roof_Slab_Sky_PBR"]
    cream = bpy.data.materials["Wall_Cream_PBR"]
    rail = flat_mat("Rail_White", "#E8ECEE", 0.35, metallic=0.8)
    for bname, cy, side in (("Primaria", 14.0, -1), ("Apoyo", 2.0, +1), ("Oficina", -10.0, -1)):
        face_y = cy + side * 3.6
        col_y = face_y + side * 0.91  # 1.05 m projection, columns inset 0.14
        x0, x1 = 8.6, 21.0
        L = x1 - x0
        cx = (x0 + x1) / 2
        slabs, sky_parts, cream_parts, rail_parts = [], [], [], []
        for z in (0.09, 3.29, 6.49, 9.69):
            slabs.append(box(f"{bname}_GalSlab", (cx, face_y + side * 0.55, z), (L + 0.3, 1.2, 0.18)))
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
        print("GALLERY_R2", bname, "col_y=", round(col_y, 2), flush=True)


def fix_trees_and_leaves():
    groups = [
        (("Tree_2_Crown", "Extra_Tree_Primaria_Crown"), 0.40),
        (("Tree_0_Crown", "Extra_Tree_Kinder_Crown"), 0.58),
        (("Tree_Comedor_Crown",), 0.92),
    ]
    leaf_objs = []
    for prefixes, factor in groups:
        for o in list(bpy.context.scene.objects):
            if any(o.name == p or o.name.startswith(p + ".") for p in prefixes):
                o.scale = (o.scale.x * factor, o.scale.y * factor, o.scale.z * factor)
                if o.data.name.startswith("island_trees_01_blockout_cleaned.002"):
                    leaf_objs.append(o)
                print("TREE_SCALED", o.name, "x", factor, flush=True)
    # density clones of the leaf-heavy crown mesh, rotated/scaled slightly
    for o in leaf_objs:
        c = o.copy()
        bpy.context.scene.collection.objects.link(c)
        c.name = o.name + "D"
        c.rotation_euler = (c.rotation_euler.x, c.rotation_euler.y, c.rotation_euler.z + 0.55)
        c.scale = (c.scale.x * 1.06, c.scale.y * 1.06, c.scale.z * 1.06)
    print("LEAF_CLONES", len(leaf_objs), flush=True)
    # greener leaves: multiply diffuse toward green
    lm = bpy.data.materials.get("island_tree_01_leaves.001")
    if lm and lm.use_nodes:
        nt = lm.node_tree
        bsdf = nt.nodes.get("Principled BSDF")
        tex = next((n for n in nt.nodes if n.bl_idname == "ShaderNodeTexImage"), None)
        if bsdf and tex and not nt.nodes.get("LeafGreenMix"):
            mix = nt.nodes.new("ShaderNodeMixRGB")
            mix.name = "LeafGreenMix"
            mix.blend_type = "MULTIPLY"
            mix.inputs["Fac"].default_value = 1.0
            mix.inputs[2].default_value = (0.42, 0.95, 0.32, 1.0)
            for lk in list(nt.links):
                if lk.to_node == bsdf and lk.to_socket.name == "Base Color":
                    src = lk.from_socket
                    nt.links.remove(lk)
                    nt.links.new(src, mix.inputs[1])
                    break
            nt.links.new(mix.outputs["Color"], bsdf.inputs["Base Color"])
            print("LEAF_GREENED", flush=True)


def fix_glass():
    gm = bpy.data.materials.get("Glass_Dark")
    if gm and gm.use_nodes:
        b = gm.node_tree.nodes["Principled BSDF"]
        b.inputs["Alpha"].default_value = 0.12
        b.inputs["Roughness"].default_value = 0.06
        print("GLASS_CLEAR", flush=True)


def vcol_material(name, roughness=0.7):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = roughness
    vc = nt.nodes.new("ShaderNodeVertexColor")
    vc.layer_name = "Col"
    nt.links.new(vc.outputs["Color"], bsdf.inputs["Base Color"])
    return m


def smoothstep(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def fix_uniform_seams():
    student_top = srgb_lin("#73B8D4"); student_bot = srgb_lin("#1B2A4A")
    teacher_top = srgb_lin("#F2EFE9"); teacher_bot = srgb_lin("#232A36")
    mesh_colors = {}
    for o in bpy.context.scene.objects:
        if o.type == "MESH" and "casualsuit" in o.data.name.lower():
            is_teacher = o.name.startswith("Teacher")
            mesh_colors[o.data.name] = (teacher_top, teacher_bot) if is_teacher else (student_top, student_bot)
    for mesh_name, (top, bot) in mesh_colors.items():
        me = bpy.data.meshes[mesh_name]
        is_teacher = any(m and m.name == "Teacher_White" for m in me.materials)
        if is_teacher:
            top, bot = teacher_top, teacher_bot
        xs = [v.co.x for v in me.vertices]; zs = [v.co.z for v in me.vertices]
        zmin, zmax = min(zs), max(zs); H = zmax - zmin
        cx = (min(xs) + max(xs)) / 2
        waist = zmin + 0.52 * H
        attr = me.color_attributes.get("Col") or me.color_attributes.new(name="Col", domain="POINT", type="FLOAT_COLOR")
        for i, v in enumerate(me.vertices):
            w_waist = smoothstep(waist - 0.07 * H, waist + 0.07 * H, v.co.z)
            sleeve_x = smoothstep(0.20 * H, 0.26 * H, abs(v.co.x - cx))
            sleeve_z = smoothstep(zmin + 0.36 * H, zmin + 0.46 * H, v.co.z)
            w = max(w_waist, sleeve_x * sleeve_z)
            attr.data[i].color = (bot[0] + (top[0] - bot[0]) * w,
                                  bot[1] + (top[1] - bot[1]) * w,
                                  bot[2] + (top[2] - bot[2]) * w, 1.0)
        me.materials.clear()
        me.materials.append(vcol_material("Teacher_VCol" if is_teacher else "Uniform_VCol"))
        for p in me.polygons:
            p.material_index = 0
        print("VCOL_SEAM_SOFTENED", mesh_name, flush=True)


def fix_camera():
    ci = bpy.data.objects.get("Camera_ComedorInterior")
    if ci:
        ci.location = (-13.6, -6.8, 1.6)
        d = Vector((-12.2, 3.5, 0.85)) - Vector(ci.location)
        ci.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
        ci.data.lens = 26
        print("INTERIOR_CAM_AISLE", flush=True)


def main():
    rebuild_galleries()
    fix_trees_and_leaves()
    fix_glass()
    fix_uniform_seams()
    fix_camera()
    for m in list(bpy.data.materials):
        if m.users == 0:
            bpy.data.materials.remove(m)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
    bpy.ops.export_scene.gltf(
        filepath=GLB_OUT, export_format="GLB", export_yup=True,
        export_apply=True, export_cameras=False, export_lights=False,
        export_materials="EXPORT", export_image_format="JPEG",
        export_image_quality=60)
    print("ROUND4_DONE MB=", round(os.path.getsize(GLB_OUT) / 1048576, 2), flush=True)


main()

