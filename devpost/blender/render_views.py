import bpy, os

OUT = r"C:\Users\User\StillPoint\devpost\blender\renders"
os.makedirs(OUT, exist_ok=True)
scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE"
scene.render.film_transparent = False

views = [
    ("Camera_Hero_StudentLine", "hero_student_line", 900, 1200),
    ("Camera_Overview", "overview", 1280, 800),
    ("Camera_Kinder", "kinder", 1280, 800),
    ("Camera_Comedor", "comedor", 1280, 800),
]
for cam_name, label, w, h in views:
    cam = bpy.data.objects.get(cam_name)
    if not cam:
        print("MISSING CAM", cam_name)
        continue
    scene.camera = cam
    scene.render.resolution_x = w
    scene.render.resolution_y = h
    scene.render.resolution_percentage = 100
    scene.render.filepath = os.path.join(OUT, label + ".png")
    bpy.ops.render.render(write_still=True)
    print("RENDERED", label)
print("RENDERS_DONE")
