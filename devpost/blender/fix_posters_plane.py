import bpy
import os
from mathutils import Vector, Matrix

BLEND_OUT = r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia_upgraded.blend"


def plane_poster(name, loc, w, h, mat, basis_rows):
    bpy.ops.mesh.primitive_plane_add(size=2.0, location=loc)
    o = bpy.context.active_object
    o.name = name
    m = Matrix(basis_rows)
    o.matrix_world = Matrix.Translation(Vector(loc)) @ m @ Matrix.Diagonal((w / 2, h / 2, 1.0, 1.0))
    o.data.materials.append(mat)
    return o


def main():
    for nm in ("Poster_Numbers", "Kinder_Whiteboard"):
        o = bpy.data.objects.get(nm)
        if o:
            bpy.data.objects.remove(o, do_unlink=True)
    # numbers chart: plane facing +X (into room from west wall), texture right = +Y, up = +Z
    plane_poster("Poster_Numbers", (7.71, -23.3, 1.95), 1.3, 1.5,
                 bpy.data.materials["Poster_Numbers_Mat"],
                 ((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
    # whiteboard: plane facing -X (into room from east wall), texture right = -Y, up = +Z
    plane_poster("Kinder_Whiteboard", (21.67, -22.0, 2.05), 3.2, 1.05,
                 bpy.data.materials["Whiteboard_Mat"],
                 ((0, 0, -1, 0), (-1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
    print("PLANES_DONE", flush=True)

    # diagnostic close-ups (temporary cameras, removed before save)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.image_settings.file_format = "PNG"
    tmp = []
    for label, loc, tgt in (("num_diag2", (11.5, -23.3, 1.95), (7.7, -23.3, 1.95)),
                            ("wb_diag", (17.5, -22.0, 2.05), (21.7, -22.0, 2.05))):
        cd = bpy.data.cameras.new(label)
        cam = bpy.data.objects.new(label, cd)
        scene.collection.objects.link(cam)
        tmp.append(cam)
        cam.location = loc
        d = Vector(tgt) - Vector(loc)
        cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
        cd.lens = 35
        scene.camera = cam
        scene.render.resolution_x = 700
        scene.render.resolution_y = 700
        scene.render.resolution_percentage = 100
        scene.render.filepath = rf"C:\Users\User\StillPoint\devpost\blender\renders\{label}.png"
        bpy.ops.render.render(write_still=True)
        print("DIAG2_RENDERED", label, flush=True)
    for cam in tmp:
        bpy.data.objects.remove(cam, do_unlink=True)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
    print("PLANES_SAVED", flush=True)


main()
