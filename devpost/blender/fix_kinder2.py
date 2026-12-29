import bpy
import bmesh
from mathutils import Vector

BLEND_OUT = r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia_upgraded.blend"


def main():
    doors = bpy.data.objects.get("Doors_All")
    bm = bmesh.new()
    bm.from_mesh(doors.data)
    mw = doors.matrix_world
    kill = []
    for f in bm.faces:
        c = mw @ f.calc_center_median()
        if 13.95 <= c.x <= 15.45 and -18.6 <= c.y <= -18.05 and -0.1 <= c.z <= 2.35:
            kill.append(f)
    bmesh.ops.delete(bm, geom=kill, context="FACES_ONLY")
    loose = [v for v in bm.verts if not v.link_faces]
    bmesh.ops.delete(bm, geom=loose, context="VERTS")
    bm.to_mesh(doors.data)
    bm.free()
    print("NORTH_DOOR_REMOVED2 faces=", len(kill), flush=True)

    abc = bpy.data.objects.get("Poster_ABC")
    abc.location.y = -18.72
    for nm in ("Poster_Numbers", "Poster_Trabajos"):
        bpy.data.objects[nm].location.x = 7.68
    print("POSTERS_PROUD", flush=True)

    ci = bpy.data.objects.get("Camera_KinderInterior")
    ci.location = (20.4, -24.9, 1.3)
    d = Vector((10.0, -21.8, 1.15)) - Vector(ci.location)
    ci.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    ci.data.lens = 28

    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
    print("KINDER2_SAVED", flush=True)


main()
