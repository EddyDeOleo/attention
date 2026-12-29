import bpy, numpy as np, os

out = r"C:\Users\User\StillPoint\devpost\blender\textures"
os.makedirs(out, exist_ok=True)

# A: foreach_set + update + save
img = bpy.data.images.new("ProbeA", 4, 4, alpha=False)
arr = np.tile(np.array([0.8, 0.2, 0.1], dtype=np.float32), (4, 4, 1))
rgba = np.dstack([arr, np.ones((4, 4), dtype=np.float32)])
img.pixels.foreach_set(rgba.ravel())
print("A pre-save pixel0:", list(img.pixels[:4]))
img.update()
print("A post-update pixel0:", list(img.pixels[:4]))
img.filepath_raw = os.path.join(out, "ProbeA.png")
img.file_format = "PNG"
img.save()
print("A saved")

# B: save_render
img2 = bpy.data.images.new("ProbeB", 4, 4, alpha=False)
img2.pixels.foreach_set(rgba.ravel())
img2.update()
scene = bpy.context.scene
img2.save_render(os.path.join(out, "ProbeB.png"), scene)
print("B saved, pixel0:", list(img2.pixels[:4]))

# C: float_buffer True + save
img3 = bpy.data.images.new("ProbeC", 4, 4, alpha=False, float_buffer=True)
img3.pixels.foreach_set(rgba.ravel())
img3.update()
print("C pre-save pixel0:", list(img3.pixels[:4]))
img3.filepath_raw = os.path.join(out, "ProbeC.png")
img3.file_format = "PNG"
img3.save()
print("C saved")
