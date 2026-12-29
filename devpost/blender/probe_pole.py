import bpy
from mathutils import Vector

for o in bpy.context.scene.objects:
    if o.name.startswith("Flag") or o.name.startswith("Student_") and o.name.count(".") == 0:
        fwd = o.matrix_world.to_3x3() @ Vector((0, -1, 0))
        print("OBJ", o.name, "loc", tuple(round(float(v), 3) for v in o.location),
              "fwd(-Y)", tuple(round(float(v), 2) for v in fwd), flush=True)
for o in bpy.context.scene.objects:
    if o.type == "CAMERA":
        print("CAM", o.name, tuple(round(float(v), 2) for v in o.location), flush=True)
