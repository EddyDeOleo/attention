import bpy

exec(open(r"C:\Users\User\StillPoint\devpost\blender\fix_round9.py").read().split("\ndef main")[0])

arr = np.full((1008, 3072, 3), (0.98, 0.98, 0.96), dtype=np.float32)
arr[:30, :] = (0.18, 0.49, 0.32); arr[-30:, :] = (0.18, 0.49, 0.32)
arr[:, :30] = (0.18, 0.49, 0.32); arr[:, -30:] = (0.18, 0.49, 0.32)
draw_text(arr, "HOY ES LUNES", 90, 70, 44, (0.12, 0.35, 0.30))
draw_text(arr, "AEIOU", 90, 470, 56, (0.12, 0.20, 0.45))
draw_text(arr, "abc 123", 1500, 610, 36, (0.25, 0.30, 0.42))
img = make_image("PosterWhiteboard", downscale3(arr), "KinderWhiteboard.png")
set_poster_image("Whiteboard_Mat", img)
print("WB2_DONE", img.size[0], img.size[1], flush=True)
bpy.ops.wm.save_as_mainfile(filepath=r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia_upgraded.blend")
