import bpy
from mathutils import Vector

scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE"
scene.render.film_transparent = False
# hide only the comedor tile floor: furniture grounding becomes visible against patio
fl = bpy.data.objects.get("Comedor_Floor")
fl.hide_render = True
cam_data = bpy.data.cameras.new("Diag")
cam = bpy.data.objects.new("Diag", cam_data)
scene.collection.objects.link(cam)
cam.location = (-18.4, -6.2, 2.4)
d = Vector((-10.5, 2.5, 0.5)) - Vector(cam.location)
cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
cam_data.lens = 26
scene.camera = cam
scene.render.resolution_x = 1000
scene.render.resolution_y = 700
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "JPEG"
scene.render.image_settings.quality = 88
scene.render.filepath = r"C:\Users\User\StillPoint\devpost\blender\renders\diag_nofloor.jpg"
bpy.ops.render.render(write_still=True)
print("DIAG_DONE", flush=True)
