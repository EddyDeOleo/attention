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


shelf = bpy.data.objects.get("Kinder_RealShelf")
books = bpy.data.objects.get("Kinder_Books")
bins = bpy.data.objects.get("Kinder_Bins")
me = shelf.data
cands = []
for p in me.polygons:
    if p.normal.z > 0.9 and p.area > 0.04:
        c = shelf.matrix_world @ p.center
        cands.append(round(c.z, 3))
from collections import Counter
cnt = Counter(cands)
surfaces = sorted(z for z, n in cnt.items() if n >= 2)
print("LARGE_BOARD_SURFACES", surfaces, flush=True)
smn, smx = world_bbox(shelf)
interior = [s for s in surfaces if smn.z + 0.05 < s < smx.z - 0.05]
print("INTERIOR", interior, flush=True)
f0 = interior[0]
f1 = interior[1] if len(interior) > 1 else smx.z - 0.1
tier_h = f1 - f0
bmn, bmx = world_bbox(books)
books.scale.z *= (tier_h * 0.88) / (bmx.z - bmn.z)
bpy.context.view_layer.update()
bmn, bmx = world_bbox(books)
books.location.z += (f0 + 0.005) - bmn.z
bpy.context.view_layer.update()
print("BOOKS_FIT3", world_bbox(books), flush=True)
bmn, bmx = world_bbox(bins)
bsz = bmx - bmn
target_cx = smx.x - 0.06 - bsz.x / 2
sc = (smn + smx) / 2
bins.location.x += target_cx - (bmn.x + bmx.x) / 2
bins.location.y += sc.y - (bmn.y + bmx.y) / 2
bins.location.z += (f1 + 0.005) - bmn.z
bpy.context.view_layer.update()
print("BINS_FIT3", world_bbox(bins), flush=True)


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


diag_render("diag11_shelf3", (19.0, -22.0, 1.2), (21.15, -22.0, 0.5))
diag_render("diag11_gallery3", (14.8, 8.0, 1.5), (14.8, 10.4, 1.25))
bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
bpy.ops.export_scene.gltf(
    filepath=GLB_OUT, export_format="GLB", export_yup=True,
    export_apply=True, export_cameras=False, export_lights=False,
    export_materials="EXPORT", export_image_format="JPEG",
    export_image_quality=85)
print("SHELF3_DONE MB=", round(os.path.getsize(GLB_OUT) / 1048576, 2), flush=True)
