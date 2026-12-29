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


def board_surfaces(shelf):
    me = shelf.data
    zs = []
    for p in me.polygons:
        if p.normal.z > 0.9:
            c = shelf.matrix_world @ p.center
            zs.append(c.z)
    clusters = {}
    for z in zs:
        k = round(z / 0.04)
        clusters.setdefault(k, []).append(z)
    surfaces = sorted(min(v) for v in clusters.values())
    return surfaces


shelf = bpy.data.objects.get("Kinder_RealShelf")
books = bpy.data.objects.get("Kinder_Books")
bins = bpy.data.objects.get("Kinder_Bins")
smn, smx = world_bbox(shelf)
surfaces = board_surfaces(shelf)
print("BOARD_SURFACES", [round(s, 3) for s in surfaces], "shelf_z", round(smn.z, 3), round(smx.z, 3), flush=True)
interior = [s for s in surfaces if s < smx.z - 0.04]
print("INTERIOR_BOARDS", [round(s, 3) for s in interior], flush=True)
s0 = interior[0]
s1 = interior[1] if len(interior) > 1 else smx.z - 0.08
level_h = s1 - s0
bmn, bmx = world_bbox(books)
bh = bmx.z - bmn.z
books.scale.z *= (level_h * 0.9) / bh
bpy.context.view_layer.update()
bmn, bmx = world_bbox(books)
books.location.z += (s0 + 0.005) - bmn.z
bpy.context.view_layer.update()
print("BOOKS_FIT", world_bbox(books), flush=True)
bmn, bmx = world_bbox(bins)
bsz = bmx - bmn
target_cx = smx.x - 0.06 - bsz.x / 2
sc = (smn + smx) / 2
bins.location.x += target_cx - (bmn.x + bmx.x) / 2
bins.location.y += sc.y - (bmn.y + bmx.y) / 2
bins.location.z += (s1 + 0.005) - bmn.z
bpy.context.view_layer.update()
print("BINS_FIT", world_bbox(bins), flush=True)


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


diag_render("diag11_shelf2", (18.6, -22.0, 1.35), (21.15, -22.0, 0.55))
diag_render("diag11_gallery2", (14.8, 5.2, 1.5), (14.8, 10.35, 1.25))
bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
bpy.ops.export_scene.gltf(
    filepath=GLB_OUT, export_format="GLB", export_yup=True,
    export_apply=True, export_cameras=False, export_lights=False,
    export_materials="EXPORT", export_image_format="JPEG",
    export_image_quality=85)
print("SHELF2_DONE MB=", round(os.path.getsize(GLB_OUT) / 1048576, 2), flush=True)
