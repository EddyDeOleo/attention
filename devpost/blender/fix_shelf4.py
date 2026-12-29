import bpy
import os
from mathutils import Vector

BLEND_OUT = r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia_upgraded.blend"
GLB_OUT = r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia.glb"


def world_bbox(o):
    pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return mn, mx


books = bpy.data.objects.get("Kinder_Books")
bins = bpy.data.objects.get("Kinder_Bins")
shelf = bpy.data.objects.get("Kinder_RealShelf")
smn, smx = world_bbox(shelf)
bmn, bmx = world_bbox(books)
books.scale.z *= 0.28 / (bmx.z - bmn.z)
bpy.context.view_layer.update()
bmn, bmx = world_bbox(books)
books.location.z += 0.364 - bmn.z
bpy.context.view_layer.update()
print("BOOKS_FIT4", world_bbox(books), flush=True)
bmn, bmx = world_bbox(bins)
bins.scale.z *= 0.8
bpy.context.view_layer.update()
bmn, bmx = world_bbox(bins)
bins.location.z += 0.661 - bmn.z
bpy.context.view_layer.update()
print("BINS_FIT4", world_bbox(bins), "shelf", (smn, smx), flush=True)


def diag_render(name, loc, target, lens=42):
    scene = bpy.context.scene
    cd = bpy.data.cameras.new(name)
    cam = bpy.data.objects.new(name, cd)
    scene.collection.objects.link(cam)
    cam.location = loc
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    cd.lens = lens
    scene.camera = cam
    scene.render.resolution_x = 1000
    scene.render.resolution_y = 750
    scene.render.filepath = r"C:\Users\User\StillPoint\devpost\blender\renders\\" + name + ".png"
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam, do_unlink=True)
    bpy.data.cameras.remove(cd)


diag_render("diag11_shelf4", (18.6, -22.0, 1.35), (21.15, -22.0, 0.55))
diag_render("diag11_gallery4", (12.4, 6.6, 1.6), (14.6, 10.4, 1.3), lens=35)
bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
bpy.ops.export_scene.gltf(
    filepath=GLB_OUT, export_format="GLB", export_yup=True,
    export_apply=True, export_cameras=False, export_lights=False,
    export_materials="EXPORT", export_image_format="JPEG",
    export_image_quality=85)
print("SHELF4_DONE MB=", round(os.path.getsize(GLB_OUT) / 1048576, 2), flush=True)
