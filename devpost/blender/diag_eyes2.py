import bpy
from mathutils import Vector

for nm in ("Student_4", "Cafeteria_Student_S3"):
    o = bpy.data.objects.get(nm)
    if o and o.type == "MESH":
        me = o.data
        print("BODYPROBE", nm, "slots", [m.name if m else None for m in me.materials],
              "vcols", [l.name for l in me.color_attributes], "uv", [l.name for l in me.uv_layers],
              "polys", len(me.polygons), flush=True)
        idx = {}
        for p in me.polygons:
            idx[p.material_index] = idx.get(p.material_index, 0) + 1
        print("BODYPROBE_IDX", nm, idx, flush=True)

scene = bpy.context.scene


def face_shot(label, part_name, cam_off):
    o = bpy.data.objects.get(part_name)
    cs = [o.matrix_world @ Vector(c) for c in o.bound_box]
    mn = Vector((min(c.x for c in cs), min(c.y for c in cs), min(c.z for c in cs)))
    mx = Vector((max(c.x for c in cs), max(c.y for c in cs), max(c.z for c in cs)))
    center = Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, mx.z - 0.10))
    print("FACE_CENTER", label, tuple(round(float(v), 3) for v in center), "top", round(float(mx.z), 3), flush=True)
    cd = bpy.data.cameras.new(label)
    cam = bpy.data.objects.new(label, cd)
    scene.collection.objects.link(cam)
    cam.location = center + Vector(cam_off)
    cam.rotation_euler = (center - cam.location).to_track_quat("-Z", "Y").to_euler()
    cd.lens = 50
    scene.camera = cam
    scene.render.resolution_x = 700
    scene.render.resolution_y = 700
    scene.render.filepath = rf"C:\Users\User\StillPoint\devpost\blender\renders\{label}.png"
    bpy.ops.render.render(write_still=True)
    print("FACE_RENDERED", label, flush=True)
    bpy.data.objects.remove(cam, do_unlink=True)
    bpy.data.cameras.remove(cd)


face_shot("eye_face_student", "Student_4", (0.0, 0.42, 0.05))
face_shot("eye_face_teacher", "Teacher", (0.0, -0.45, 0.05))
face_shot("eye_face_cafeS3", "Cafeteria_Student_S3", (0.42, 0.0, 0.05))
