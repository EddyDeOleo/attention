import bpy
from mathutils import Vector

scene = bpy.context.scene
for label, camloc, tgt in (
    ("eye_tight_s3", (-15.33, -1.1, 1.17), (-15.09, -1.1, 1.16)),
    ("eye_tight_student", (-1.1, -4.62, 1.20), (-1.1, -4.86, 1.19)),
):
    cd = bpy.data.cameras.new(label)
    cam = bpy.data.objects.new(label, cd)
    scene.collection.objects.link(cam)
    cam.location = camloc
    cam.rotation_euler = (Vector(tgt) - Vector(camloc)).to_track_quat("-Z", "Y").to_euler()
    cd.lens = 70
    scene.camera = cam
    scene.render.resolution_x = 900
    scene.render.resolution_y = 900
    scene.render.filepath = rf"C:\Users\User\StillPoint\devpost\blender\renders\{label}.png"
    bpy.ops.render.render(write_still=True)
    print("TIGHT_DONE", label, flush=True)
    bpy.data.objects.remove(cam, do_unlink=True)
    bpy.data.cameras.remove(cd)
