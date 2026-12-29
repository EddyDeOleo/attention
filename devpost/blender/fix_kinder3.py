import bpy

for nm in ("Poster_Numbers", "Poster_Trabajos"):
    bpy.data.objects[nm].location.x = 7.72
bpy.ops.wm.save_as_mainfile(filepath=r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia_upgraded.blend")
print("POSTERS_PROUD2", flush=True)
