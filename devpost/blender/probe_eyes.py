import bpy
from mathutils import Vector

for o in bpy.context.scene.objects:
    if "eye" in o.name.lower():
        mats = [m.name if m else None for m in o.data.materials] if o.type == "MESH" else []
        print("EYEOBJ", o.name, o.type, "loc", tuple(round(float(v), 3) for v in o.location),
              "mats", mats, "uvlayers", [l.name for l in o.data.uv_layers] if o.type == "MESH" else [], flush=True)
for base in ("Student_4", "Teacher", "Cafeteria_Student_S3", "Kinder_Child_1"):
    for o in bpy.context.scene.objects:
        if o.name == base or o.name.startswith(base + "."):
            mats = [m.name if m else None for m in o.data.materials] if o.type == "MESH" else []
            print("PART", o.name, mats, flush=True)
scene = bpy.context.scene
for label, loc, tgt in (("eye_diag_student", (-1.1, -4.5, 1.55), (-1.1, -4.98, 1.42)),
                        ("eye_diag_teacher", (1.9, -2.65, 1.72), (1.9, -3.16, 1.58))):
    cd = bpy.data.cameras.new(label)
    cam = bpy.data.objects.new(label, cd)
    scene.collection.objects.link(cam)
    cam.location = loc
    cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    cd.lens = 55
    scene.camera = cam
    scene.render.resolution_x = 800
    scene.render.resolution_y = 800
    scene.render.filepath = rf"C:\Users\User\StillPoint\devpost\blender\renders\{label}.png"
    bpy.ops.render.render(write_still=True)
    print("EYE_DIAG_RENDERED", label, flush=True)
    bpy.data.objects.remove(cam, do_unlink=True)
    bpy.data.cameras.remove(cd)
