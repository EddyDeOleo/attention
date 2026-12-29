import bpy
from mathutils import Vector

FWD_LOCAL = {}
scene = bpy.context.scene


def face_shot(label, part_name):
    o = bpy.data.objects.get(part_name)
    cs = [o.matrix_world @ Vector(c) for c in o.bound_box]
    mn = Vector((min(c.x for c in cs), min(c.y for c in cs), min(c.z for c in cs)))
    mx = Vector((max(c.x for c in cs), max(c.y for c in cs), max(c.z for c in cs)))
    center = Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, mx.z - 0.10))
    lf = FWD_LOCAL.get(o.data.name, (0.0, -1.0, 0.0))
    fwd = o.matrix_world.to_3x3() @ Vector(lf)
    fwd.z = 0.0
    fwd.normalize()
    print("SHOT", label, "mesh", o.data.name, "fwd_world", tuple(round(float(v), 2) for v in fwd), flush=True)
    cd = bpy.data.cameras.new(label)
    cam = bpy.data.objects.new(label, cd)
    scene.collection.objects.link(cam)
    cam.location = center + fwd * 0.40 + Vector((0, 0, 0.05))
    cam.rotation_euler = (center - cam.location).to_track_quat("-Z", "Y").to_euler()
    cd.lens = 50
    scene.camera = cam
    scene.render.resolution_x = 700
    scene.render.resolution_y = 700
    scene.render.filepath = rf"C:\Users\User\StillPoint\devpost\blender\renders\{label}.png"
    bpy.ops.render.render(write_still=True)
    print("SHOT_DONE", label, flush=True)
    bpy.data.objects.remove(cam, do_unlink=True)
    bpy.data.cameras.remove(cd)


face_shot("eye_good_student", "Student_4")
face_shot("eye_good_teacher", "Teacher")
face_shot("eye_good_cafeS3", "Cafeteria_Student_S3")
face_shot("eye_good_kinder", "KinderChild_1")
