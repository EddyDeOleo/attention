import bpy
from mathutils import Vector

scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE"
scene.render.film_transparent = False
cam_data = bpy.data.cameras.new("TableClose")
cam = bpy.data.objects.new("TableClose", cam_data)
scene.collection.objects.link(cam)
cam.location = (-9.2, -2.8, 1.7)
d = Vector((-12.0, 0.2, 0.6)) - Vector(cam.location)
cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
cam_data.lens = 35
scene.camera = cam
scene.render.resolution_x = 1000
scene.render.resolution_y = 750
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "JPEG"
scene.render.image_settings.quality = 90
scene.render.filepath = r"C:\Users\User\StillPoint\devpost\blender\renders\table_close.jpg"
bpy.ops.render.render(write_still=True)
print("TABLE_CLOSE_DONE", flush=True)
