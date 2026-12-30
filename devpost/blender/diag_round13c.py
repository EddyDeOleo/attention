import bpy
import sys
from mathutils import Vector
from collections import deque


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
    out = []
    for comp in comps:
        vset = set()
        for pi in comp:
            vset.update(me.polygons[pi].vertices)
        pts = [o.matrix_world @ me.vertices[v].co for v in vset]
        mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
        mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
        mats = sorted(set((me.materials[me.polygons[pi].material_index].name if me.materials[me.polygons[pi].material_index] else None) for pi in comp))
        out.append((mn, mx, mats, len(vset)))
    return out


bpy.ops.wm.open_mainfile(filepath=r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia_norig.blend")
print("=== Shelf horizontal boards (dz small, wide) ===", flush=True)
for mn, mx, mats, nv in islands_of(bpy.data.objects["Kinder_RealShelf"]):
    if (mx.z - mn.z) < 0.04 and (mx.y - mn.y) > 0.8:
        print("BOARD bb", tuple(round(float(v), 3) for v in mn), tuple(round(float(v), 3) for v in mx), mats, flush=True)
print("=== Books islands ===", flush=True)
for i, (mn, mx, mats, nv) in enumerate(islands_of(bpy.data.objects["Kinder_Books"])):
    print("BOOK", i, "bb", tuple(round(float(v), 3) for v in mn), tuple(round(float(v), 3) for v in mx), mats, flush=True)
print("=== Bins islands ===", flush=True)
for i, (mn, mx, mats, nv) in enumerate(islands_of(bpy.data.objects["Kinder_Bins"])):
    print("BIN", i, "bb", tuple(round(float(v), 3) for v in mn), tuple(round(float(v), 3) for v in mx), mats, flush=True)
print("DIAG13C_DONE", flush=True)

# hoop GLB inspection
for gi, gp in enumerate((r"C:\Users\User\StillPoint\devpost\blender\downloads\hoop_1.glb", r"C:\Users\User\StillPoint\devpost\blender\downloads\hoop_2.glb"), 1):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=gp)
    print("=== HOOPFILE", gi, gp, "===", flush=True)
    for o in bpy.context.scene.objects:
        if o.type == "MESH":
            corners = [o.matrix_world @ Vector(c) for c in o.bound_box]
            mn = Vector((min(c.x for c in corners), min(c.y for c in corners), min(c.z for c in corners)))
            mx = Vector((max(c.x for c in corners), max(c.y for c in corners), max(c.z for c in corners)))
            print(" HOBJ", o.name, "bb", tuple(round(float(v), 2) for v in mn), tuple(round(float(v), 2) for v in mx),
                  "mats", [m.name if m else None for m in o.data.materials], "polys", len(o.data.polygons), flush=True)
print("HOOPINSPECT_DONE", flush=True)
