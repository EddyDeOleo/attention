import bpy
import os
from mathutils import Vector, Matrix

BLEND_OUT = r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia_upgraded.blend"
GLB_OUT = r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia.glb"


def family(prefix):
    return [o for o in bpy.context.scene.objects if o.name == prefix or o.name.startswith(prefix + ".")]


def verts_bbox(objs):
    dg = bpy.context.evaluated_depsgraph_get()
    mn = Vector((1e9, 1e9, 1e9))
    mx = Vector((-1e9, -1e9, -1e9))
    for o in objs:
        if o.type != "MESH":
            continue
        ev = o.evaluated_get(dg)
        for v in ev.data.vertices:
            w = ev.matrix_world @ v.co
            mn = Vector((min(mn.x, w.x), min(mn.y, w.y), min(mn.z, w.z)))
            mx = Vector((max(mx.x, w.x), max(mx.y, w.y), max(mx.z, w.z)))
    return mn, mx


def diag_render(name, loc, target, lens=40, frame=None):
    if frame is not None:
        bpy.context.scene.frame_set(frame)
    scene = bpy.context.scene
    cd = bpy.data.cameras.new(name)
    cam = bpy.data.objects.new(name, cd)
    scene.collection.objects.link(cam)
    cam.location = loc
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    cd.lens = lens
    scene.camera = cam
    scene.render.resolution_x = 1100
    scene.render.resolution_y = 750
    scene.render.filepath = r"C:\Users\User\StillPoint\devpost\blender\renders\\" + name + ".png"
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam, do_unlink=True)
    bpy.data.cameras.remove(cd)


def main():
    prefix = "Cafeteria_Student_S1"
    objs = family(prefix)
    mn, mx = verts_bbox(objs)
    c = Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, 0.0))
    M = Matrix.Translation(c) @ Matrix.Rotation(3.14159265, 4, "Z") @ Matrix.Translation(-c)
    arm = bpy.data.objects.get(prefix + "_Armature")
    for o in objs + ([arm] if arm else []):
        o.matrix_world = M @ o.matrix_world
    print("S1_ROTATED180 center", tuple(round(float(v), 2) for v in c), flush=True)
    diag_render("diag12_s1b", (-7.6, 4.4, 1.35), (-9.55, 3.7, 0.85), frame=30)
    diag_render("diag12_s2", (-8.7, 5.0, 1.35), (-10.85, 5.9, 0.85), frame=30)
    bpy.context.scene.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
    bpy.ops.export_scene.gltf(
        filepath=GLB_OUT, export_format="GLB", export_yup=True, export_apply=False,
        export_cameras=False, export_lights=False, export_materials="EXPORT",
        export_image_format="JPEG", export_image_quality=60,
        export_animations=True, export_animation_mode="ACTIONS", export_force_sampling=True)
    print("ROUND12H_DONE MB=", round(os.path.getsize(GLB_OUT) / 1048576, 2), flush=True)


main()
