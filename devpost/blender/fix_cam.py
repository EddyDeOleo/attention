import bpy
from mathutils import Vector

ci = bpy.data.objects.get("Camera_ComedorInterior")
ci.location = (-13.6, -6.8, 1.6)
d = Vector((-11.0, 2.5, 0.7)) - Vector(ci.location)
ci.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
ci.data.lens = 24
bpy.ops.wm.save_as_mainfile(filepath=r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia_upgraded.blend")
print("CAM_FIXED", flush=True)
