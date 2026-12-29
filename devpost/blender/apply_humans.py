import bpy
import numpy as np
import os
from mathutils import Vector, Matrix

OUT = r"C:\Users\User\StillPoint\devpost\blender\downloads\mpfb_out"
BLEND_OUT = r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia_upgraded.blend"
GLB_OUT = r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia.glb"


def srgb_lin(hexcol):
    h = hexcol.lstrip("#")
    vals = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    return tuple(v ** 2.2 for v in vals)


def flat_mat(name, hexcol, roughness=0.7):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*srgb_lin(hexcol), 1.0)
    b.inputs["Roughness"].default_value = roughness
    return m


def group_bbox(objs):
    mins = Vector((1e9, 1e9, 1e9)); maxs = Vector((-1e9, -1e9, -1e9))
    for o in objs:
        if o.type != "MESH":
            continue
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            mins = Vector((min(mins.x, w.x), min(mins.y, w.y), min(mins.z, w.z)))
            maxs = Vector((max(maxs.x, w.x), max(maxs.y, w.y), max(maxs.z, w.z)))
    return mins, maxs


def place_group(template_objs, name_prefix, loc, yaw_deg, target_h):
    mins, maxs = group_bbox(template_objs)
    h0 = maxs.z - mins.z
    s = target_h / h0 if h0 > 1e-6 else 1.0
    center = Vector(((mins.x + maxs.x) / 2, (mins.y + maxs.y) / 2, mins.z))
    base = Matrix.Translation(Vector(loc)) @ Matrix.Rotation(
        np.radians(yaw_deg), 4, "Z") @ Matrix.Diagonal((s, s, s, 1.0))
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


def facing_yaw_deg(objs):
    """Yaw rotating the figure's front (nose-side of head verts) to +Y."""
    mn, mx = group_bbox(objs)
    h = mx.z - mn.z
    body = None
    for o in objs:
        if o.type == "MESH" and ("body" in o.name.lower() or o.name == "Human"):
            body = o
            break
    if body is None:
        body = next((o for o in objs if o.type == "MESH"), None)
    if body is None:
        return 0.0
    mw = body.matrix_world
    head = []
    for v in body.data.vertices:
        w = mw @ v.co
        if w.z > mn.z + 0.82 * h:
            head.append(w)
    if not head:
        return 0.0
    c = sum(head, Vector((0, 0, 0))) / len(head)
    nose = max(head, key=lambda w: (w - c).xy.length)
    f = Vector((nose.x - c.x, nose.y - c.y, 0))
    if f.length < 1e-6:
        return 0.0
    f.normalize()
    return float(np.degrees(np.arctan2(f.x, f.y)))


def tint_garments(objs, top_hex, bottom_hex, top_name, bottom_name):
    top = flat_mat(top_name, top_hex, 0.7)
    bottom = flat_mat(bottom_name, bottom_hex, 0.75)
    shoe_m = flat_mat("Uniform_Shoes", "#26221F", 0.5)
    mn, mx = group_bbox(objs)
    H = mx.z - mn.z
    waist = mn.z + 0.52 * H
    for o in objs:
        if o.type != "MESH":
            continue
        lname = o.name.lower()
        if "casualsuit" in lname or "suit" in lname:
            o.data = o.data.copy()
            o.data.materials.clear()
            o.data.materials.append(top)
            o.data.materials.append(bottom)
            mw = o.matrix_world
            for p in o.data.polygons:
                cw = mw @ p.center
                side_arm = abs(cw.x - (mn.x + mx.x) / 2) > 0.24 * H and cw.z > mn.z + 0.40 * H
                p.material_index = 0 if (cw.z >= waist or side_arm) else 1
        elif "shoes" in lname:
            o.data = o.data.copy()
            o.data.materials.clear()
            o.data.materials.append(shoe_m)


def flatten_skin(objs, hexcol):
    """Replace the body skin texture with a clean flat tone (demo distance)."""
    mat = flat_mat("FlatSkin_" + hexcol.strip("#"), hexcol, 0.55)
    for o in objs:
        if o.type != "MESH":
            continue
        lname = o.name.lower()
        if "suit" in lname or "shoes" in lname or "hair" in lname or "ponytail" in lname or "short" in lname:
            continue
        o.data = o.data.copy()
        if o.data.materials:
            o.data.materials[0] = mat
        else:
            o.data.materials.append(mat)


def main():
    old = [o for o in bpy.context.scene.objects
           if o.name.startswith("Student_") or o.name.startswith("Teacher")]
    for o in old:
        bpy.data.objects.remove(o, do_unlink=True)
    print("OLD_PEOPLE_REMOVED", len(old), flush=True)

    male = import_gltf(os.path.join(OUT, "student_male.glb"))
    female = import_gltf(os.path.join(OUT, "student_female.glb"))
    tint_garments(male, "#73B8D4", "#1B2A4A", "Uniform_Sky", "Uniform_Navy")
    tint_garments(female, "#73B8D4", "#1B2A4A", "Uniform_Sky", "Uniform_Navy")
    # templates face -Y after GLB round-trip (verified: yaw0 hero showed faces);
    # students yaw 180 (face pole +Y), teacher yaw 0 (face students -Y)
    flatten_skin(male, "#7A4B2A")
    flatten_skin(female, "#8A5A38")
    yaw_m = 180.0
    yaw_f = 180.0
    print("FACING_YAW hardcoded students=180 teacher=0", flush=True)
    slots = [
        ("Student_1", male, yaw_m, (-4.4, 3.1, 0.0), 1.24),
        ("Student_2", female, yaw_f, (-3.3, 3.1, 0.0), 1.30),
        ("Student_3", male, yaw_m, (-2.2, 3.1, 0.0), 1.19),
        ("Student_4", female, yaw_f, (-1.1, 3.1, 0.0), 1.34),
        ("Student_5", female, yaw_f, (1.1, 3.1, 0.0), 1.26),
        ("Student_6", male, yaw_m, (2.2, 3.1, 0.0), 1.21),
        ("Student_7", male, yaw_m, (3.3, 3.1, 0.0), 1.29),
    ]
    for sname, tpl, yaw, loc, h in slots:
        place_group(tpl, sname, loc, yaw, h)
        print("PLACED", sname, loc, h, flush=True)
    teacher = import_gltf(os.path.join(OUT, "teacher_male.glb"))
    tint_garments(teacher, "#F2EFE9", "#232A36", "Teacher_White", "Teacher_Pants")
    flatten_skin(teacher, "#9C6B43")
    yaw_t = 0.0
    place_group(teacher, "Teacher", (1.9, 4.7, 0.0), yaw_t, 1.68)
    print("PLACED Teacher yaw=", round(yaw_t, 1), flush=True)
    for tpl in (male, female, teacher):
        for o in tpl:
            if o.name in bpy.data.objects:
                bpy.data.objects.remove(o, do_unlink=True)
    for m in list(bpy.data.materials):
        if m.users == 0:
            bpy.data.materials.remove(m)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
    bpy.ops.export_scene.gltf(
        filepath=GLB_OUT, export_format="GLB", export_yup=True,
        export_apply=True, export_cameras=False, export_lights=False,
        export_materials="EXPORT", export_image_format="JPEG",
        export_image_quality=60)
    print("HUMANS_DONE MB=", round(os.path.getsize(GLB_OUT) / 1048576, 2), flush=True)


main()
