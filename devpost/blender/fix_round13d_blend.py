import bpy
import os
import sys
import math
from mathutils import Vector, Matrix
from collections import deque

argv = sys.argv[sys.argv.index("--") + 1:]
BLEND = argv[0]
MODE = argv[1] if len(argv) > 1 else "export"
GLB_OUT = r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia_norig.glb"
HOOP_GLB = r"C:\Users\User\StillPoint\devpost\blender\downloads\hoop_1.glb"

bpy.ops.wm.open_mainfile(filepath=BLEND)


def bbox_world(o):
    corners = [o.matrix_world @ Vector(c) for c in o.bound_box]
    mn = Vector((min(c.x for c in corners), min(c.y for c in corners), min(c.z for c in corners)))
    mx = Vector((max(c.x for c in corners), max(c.y for c in corners), max(c.z for c in corners)))
    return mn, mx


def islands_of(o):
    me = o.data
    v2p = {}
    for p in me.polygons:
        for v in p.vertices:
            v2p.setdefault(v, []).append(p.index)
    seen = set()
    comps = []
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
        comps.append(comp)
    return comps


# ---------- 1. HOOPS ----------
for nm in ("Hoops_Posts", "Hoops_White", "Hoops_BlackBorder", "Hoops_RedSquare", "Hoops_Rims"):
    o = bpy.data.objects.get(nm)
    if o:
        bpy.data.objects.remove(o, do_unlink=True)
        print("HOOP_OLD_REMOVED", nm, flush=True)

before = set(bpy.context.scene.objects)
bpy.ops.import_scene.gltf(filepath=HOOP_GLB)
new_objs = [o for o in bpy.context.scene.objects if o not in before]
mesh_objs = [o for o in new_objs if o.type == "MESH"]
print("HOOP_IMPORTED", [o.name for o in new_objs], flush=True)
src = mesh_objs[0]
# bake world matrix into verts
mw = src.matrix_world.copy()
for v in src.data.vertices:
    v.co = mw @ v.co
src.data.update()
src.matrix_world = Matrix.Identity(4)
verts = [v.co for v in src.data.vertices]
base_z = min(v.z for v in verts)
front = [v for v in verts if v.y < -0.28]
rim_top_z = max(v.z for v in front)
rim_band = [v for v in front if v.z > rim_top_z - 0.06]
rc = Vector((0, 0, 0))
for v in rim_band:
    rc += v
rc /= len(rim_band)
rim_c = Vector((float(rc.x), float(rc.y), float(rim_top_z - 0.016)))
print("RIM_MEASURED center", tuple(round(float(x), 3) for x in rim_c), "base_z", round(base_z, 3), "rim_top", round(rim_top_z, 3), "band_n", len(rim_band), flush=True)
s = (3.05 - 0.02) / (rim_c.z - base_z)
print("HOOP_SCALE", round(s, 4), "result_height", round((max(v.z for v in verts) - base_z) * s, 2), flush=True)

extra_names = [o.name for o in new_objs if o.type != "MESH"]
west = src.copy()
west.name = "Hoop_West"
bpy.context.scene.collection.objects.link(west)
east = src.copy()
east.name = "Hoop_East"
bpy.context.scene.collection.objects.link(east)
bpy.data.objects.remove(src, do_unlink=True)
for nm in extra_names:
    if nm in bpy.data.objects:
        bpy.data.objects.remove(bpy.data.objects[nm], do_unlink=True)

def Rz(deg):
    a = math.radians(deg)
    return Matrix.Rotation(a, 4, "Z")

S = Matrix.Diagonal((s, s, s, 1.0))
west.matrix_world = Matrix.Translation(Vector((-1.65, 26.0, 3.05))) @ Rz(90) @ S @ Matrix.Translation(-rim_c)
east.matrix_world = Matrix.Translation(Vector((17.65, 26.0, 3.05))) @ Rz(-90) @ S @ Matrix.Translation(-rim_c)
bpy.context.view_layer.update()
for o in (west, east):
    mn, mx = bbox_world(o)
    rim_w = o.matrix_world @ rim_c
    print("HOOP_PLACED", o.name, "rim_world", tuple(round(float(v), 3) for v in rim_w), "bb", tuple(round(float(v), 2) for v in mn), tuple(round(float(v), 2) for v in mx), flush=True)

# ---------- 2. KINDER WAINSCOT INWARD OFFSET ----------
wsc = bpy.data.objects.get("Kinder_Wainscot")
if wsc:
    mw = wsc.matrix_world.copy()
    inv = mw.inverted()
    moved = 0
    for v in wsc.data.vertices:
        w = mw @ v.co
        cx = min(max(w.x, 7.72), 21.68)
        cy = min(max(w.y, -25.32), -18.68)
        if abs(cx - w.x) > 1e-9 or abs(cy - w.y) > 1e-9:
            moved += 1
        v.co = inv @ Vector((cx, cy, w.z))
    wsc.data.update()
    print("WAINSCOT_CLAMPED verts_moved", moved, flush=True)

# ---------- 3. BOOKS/BINS RESEAT ----------
ROW_DELTA = {0.464: 0.046, 0.560: 0.243}
reseat_counts = {}
for nm, default_delta in (("Kinder_Books", None), ("Kinder_Bins", -0.005)):
    o = bpy.data.objects.get(nm)
    if not o:
        continue
    mw = o.matrix_world.copy()
    inv3 = mw.to_3x3().inverted()
    for comp in islands_of(o):
        vset = set()
        for pi in comp:
            vset.update(o.data.polygons[pi].vertices)
        zbot = min((mw @ o.data.vertices[v].co).z for v in vset)
        key = round(float(zbot), 3)
        dz = ROW_DELTA.get(key, 0.0) if default_delta is None else default_delta
        if abs(dz) < 1e-9:
            continue
        dl = inv3 @ Vector((0, 0, dz))
        for v in vset:
            o.data.vertices[v].co += dl
        reseat_counts[(nm, key, dz)] = reseat_counts.get((nm, key, dz), 0) + 1
    o.data.update()
for k in sorted(reseat_counts):
    print("RESEAT_SUM", k, reseat_counts[k], flush=True)

# ---------- 4. STANDING STUDENT SHIFT ----------
shift = Matrix.Translation(Vector((0.45, -0.25, 0.0)))
moved_names = []
for o in list(bpy.context.scene.objects):
    if o.name.startswith("Cafeteria_Student_Standing"):
        o.matrix_world = shift @ o.matrix_world
        moved_names.append(o.name)
bpy.context.view_layer.update()
print("STANDING_SHIFTED", moved_names, flush=True)
# overlap check vs chairs
standing_bb = []
for o in bpy.context.scene.objects:
    if o.name.startswith("Cafeteria_Student_Standing"):
        standing_bb.append(bbox_world(o))
for o in bpy.context.scene.objects:
    if o.type == "MESH" and "chair" in o.name.lower():
        mn, mx = bbox_world(o)
        for smn, smx in standing_bb:
            if mn.x < smx.x and mx.x > smn.x and mn.y < smx.y and mx.y > smn.y and mn.z < smx.z and mx.z > smn.z:
                print("STILL_OVERLAP", o.name, flush=True)
print("STANDING_OVERLAP_CHECK_DONE", flush=True)

bpy.ops.wm.save_as_mainfile(filepath=BLEND)
print("SAVED", BLEND, flush=True)

if MODE == "export":
    bpy.ops.object.select_all(action="SELECT")
    bpy.context.view_layer.objects.active = bpy.data.objects.get("Hoop_West")
    bpy.ops.export_scene.gltf(
        filepath=GLB_OUT, export_format="GLB", export_yup=True, export_apply=False,
        export_cameras=False, export_lights=False, export_materials="EXPORT",
        export_image_format="JPEG", export_image_quality=60,
        export_animations=True, export_animation_mode="ACTIONS", export_force_sampling=True,
        use_selection=False)
    print("MAIN_GLb_EXPORTED", GLB_OUT, round(os.path.getsize(GLB_OUT) / 1048576, 2), "MB", flush=True)
print("ROUND13D_DONE", MODE, flush=True)
