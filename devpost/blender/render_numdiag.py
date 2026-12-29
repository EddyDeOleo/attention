import bpy
from mathutils import Vector

scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE"
scene.render.film_transparent = False
cam_data = bpy.data.cameras.new("NumDiag")
cam = bpy.data.objects.new("NumDiag", cam_data)
scene.collection.objects.link(cam)
cam.location = (11.5, -23.3, 1.95)
d = Vector((7.7, -23.3, 1.95)) - Vector(cam.location)
cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
cam_data.lens = 35
scene.camera = cam
scene.render.resolution_x = 700
scene.render.resolution_y = 700
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.filepath = r"C:\Users\User\StillPoint\devpost\blender\renders\num_diag.png"
bpy.ops.render.render(write_still=True)
print("NUMDIAG_DONE", flush=True)
