import bpy
from mathutils import Vector

scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE"
scene.render.film_transparent = False
cam_data = bpy.data.cameras.new("TableSide")
cam = bpy.data.objects.new("TableSide", cam_data)
scene.collection.objects.link(cam)
cam.location = (-8.6, 0.4, 0.75)
d = Vector((-12.5, 0.0, 0.55)) - Vector(cam.location)
cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
cam_data.lens = 32
scene.camera = cam
scene.render.resolution_x = 1100
scene.render.resolution_y = 700
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "JPEG"
scene.render.image_settings.quality = 90
scene.render.filepath = r"C:\Users\User\StillPoint\devpost\blender\renders\table_side.jpg"
bpy.ops.render.render(write_still=True)
print("TABLE_SIDE_DONE", flush=True)
