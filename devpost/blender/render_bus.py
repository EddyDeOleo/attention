import bpy
from mathutils import Vector

scene = bpy.context.scene
cam_data = bpy.data.cameras.new("Temp_BusCam")
cam = bpy.data.objects.new("Temp_BusCam", cam_data)
scene.collection.objects.link(cam)
cam.location = (3.5, -25.0, 2.0)
cam_data.lens = 35
d = Vector((-4.2, -19.5, 1.6)) - Vector(cam.location)
cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
scene.camera = cam
scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x = 1280
scene.render.resolution_y = 800
scene.render.filepath = r"C:\Users\User\StillPoint\devpost\blender\renders\bus.png"
bpy.ops.render.render(write_still=True)
print("BUS_RENDER_DONE")
