import bpy
for m in bpy.data.materials:
    print("MAT", repr(m.name), "users=", m.users)
