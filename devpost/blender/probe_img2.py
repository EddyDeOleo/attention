import bpy, numpy as np, os

out = r"C:\Users\User\StillPoint\devpost\blender\textures"

img = bpy.data.images.new("ProbeD", 512, 512, alpha=False)
arr = np.tile(np.array([0.8, 0.7, 0.35], dtype=np.float32), (512, 512, 1))
rgba = np.dstack([np.flipud(arr), np.ones((512, 512), dtype=np.float32)])
img.pixels.foreach_set(rgba.astype(np.float32).ravel())
print("D pre pixel0:", list(img.pixels[:4]))
img.colorspace_settings.name = "sRGB"
img.update()
print("D post pixel0:", list(img.pixels[:4]))
img.filepath_raw = os.path.join(out, "ProbeD.png")
img.file_format = "PNG"
img.save()
print("D saved")
print("D post-save pixel0:", list(img.pixels[:4]))
