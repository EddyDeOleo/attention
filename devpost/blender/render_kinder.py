import bpy, os

OUT = r"C:\Users\User\StillPoint\devpost\blender\renders"
os.makedirs(OUT, exist_ok=True)
scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE"
scene.render.film_transparent = False
scene.render.image_settings.file_format = "JPEG"
scene.render.image_settings.quality = 90
# soft interior fill for verification render only (not saved)
if not bpy.data.objects.get("Kinder_RenderLight"):
    ld = bpy.data.lights.new("Kinder_RenderLight", "AREA")
    ld.energy = 500
    ld.shape = "RECTANGLE"
    ld.size = 10
    ld.size_y = 4
    ld.use_shadow = False
    lo = bpy.data.objects.new("Kinder_RenderLight", ld)
    scene.collection.objects.link(lo)
    lo.location = (14.7, -22.0, 3.0)
for cam_name, label in (("Camera_Kinder", "kinder"), ("Camera_KinderInterior", "kinder_interior")):
    cam = bpy.data.objects.get(cam_name)
    if not cam:
        print("MISSING", cam_name, flush=True)
        continue
    scene.camera = cam
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 800
    scene.render.resolution_percentage = 100
    scene.render.filepath = os.path.join(OUT, label + ".jpg")
    bpy.ops.render.render(write_still=True)
    print("RENDERED", label, flush=True)
print("KINDER_RENDERS_DONE", flush=True)
