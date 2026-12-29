import bpy
import os
from collections import deque
from mathutils import Vector

BLEND_OUT = r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia_upgraded.blend"
GLB_OUT = r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia.glb"


def islands_of(me):
    v2p = {}
    for p in me.polygons:
        for v in p.vertices:
            v2p.setdefault(v, []).append(p.index)
    seen = set()
    out = []
    for p0 in me.polygons:
        if p0.index in seen:
            continue
        comp = []
        q = deque([p0.index])
        seen.add(p0.index)
        while q:
            pi = q.popleft()
            comp.append(pi)
            for v in me.polygons[pi].vertices:
                for pj in v2p[v]:
                    if pj not in seen:
                        seen.add(pj)
                        q.append(pj)
        out.append(comp)
    return out


def world_bbox(o, comp):
    pts = []
    vset = set()
    for pi in comp:
        vset.update(o.data.polygons[pi].vertices)
    for vi in vset:
        pts.append(o.matrix_world @ o.data.vertices[vi].co)
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return mn, mx


doors = bpy.data.objects.get("Doors_All")
frames = bpy.data.objects.get("WindowFrames_All")
glass = bpy.data.objects.get("WindowGlass_All")
door_boxes = []
for comp in islands_of(doors.data):
    mn, mx = world_bbox(doors, comp)
    if mx.z < 2.6 and (mx.x - mn.x) > 0.3:
        door_boxes.append((mn, mx))

f_isl = islands_of(frames.data)
moved = 0
inv = frames.matrix_world.inverted()
for fi, comp in enumerate(f_isl):
    mn, mx = world_bbox(frames, comp)
    if mx.z >= 2.6 or (mx.z - mn.z) < 0.05:
        continue
    if (mx.y - mn.y) >= 0.35:
        continue
    fcx = (mn.x + mx.x) / 2
    fcy = (mn.y + mx.y) / 2
    for dmn, dmx in door_boxes:
        if (dmx.y - dmn.y) >= 0.35 or abs(fcy - ((dmn.y + dmx.y) / 2)) >= 0.35:
            continue
        ox = min(mx.x, dmx.x) - max(mn.x, dmn.x)
        oz = min(mx.z, dmx.z) - max(mn.z, dmn.z)
        if ox > 0.01 and oz > 0.01:
            dw = dmx.x - dmn.x
            fw = mx.x - mn.x
            factor = 0.72
            direction = -1.0 if fcx < 14.8 else 1.0
            shift = direction * (dw / 2 + fw * factor / 2 + 0.12 - abs(fcx - ((dmn.x + dmx.x) / 2)))
            vset = set()
            for pi in comp:
                vset.update(frames.data.polygons[pi].vertices)
            for vi in vset:
                w = frames.matrix_world @ frames.data.vertices[vi].co
                w.x = fcx + (w.x - fcx) * factor + shift
                frames.data.vertices[vi].co = inv @ w
            moved += 1
            print("FRAME_MOVED", fi, "cx", round(fcx, 2), "shift", round(shift, 2), flush=True)
            break
frames.data.update()
print("FRAMES_FIXED_COUNT", moved, flush=True)
# verify: remaining overlaps frames-vs-doors and glass-vs-doors
for label, obj in (("FRAMES", frames), ("GLASS", glass)):
    bad = 0
    for comp in islands_of(obj.data):
        mn, mx = world_bbox(obj, comp)
        if mx.z >= 2.6 or (mx.y - mn.y) >= 0.35:
            continue
        fcy = (mn.y + mx.y) / 2
        for dmn, dmx in door_boxes:
            if (dmx.y - dmn.y) >= 0.35 or abs(fcy - ((dmn.y + dmx.y) / 2)) >= 0.35:
                continue
            ox = min(mx.x, dmx.x) - max(mn.x, dmn.x)
            oz = min(mx.z, dmx.z) - max(mn.z, dmn.z)
            if ox > 0.01 and oz > 0.01:
                bad += 1
    print("REMAINING_OVERLAPS", label, bad, flush=True)


def diag_render(name, loc, target, lens=35):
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


diag_render("diag11_gallery5", (10.5, 7.6, 1.7), (14.8, 10.4, 1.3))
bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
bpy.ops.export_scene.gltf(
    filepath=GLB_OUT, export_format="GLB", export_yup=True,
    export_apply=True, export_cameras=False, export_lights=False,
    export_materials="EXPORT", export_image_format="JPEG",
    export_image_quality=85)
print("FRAMES_DONE MB=", round(os.path.getsize(GLB_OUT) / 1048576, 2), flush=True)
