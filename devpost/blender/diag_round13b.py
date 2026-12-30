import bpy
import sys
from mathutils import Vector
from collections import deque

path = sys.argv[sys.argv.index("--") + 1]
bpy.ops.wm.open_mainfile(filepath=path)


def bbox(o):
    corners = [o.matrix_world @ Vector(c) for c in o.bound_box]
    mn = Vector((min(c.x for c in corners), min(c.y for c in corners), min(c.z for c in corners)))
    mx = Vector((max(c.x for c in corners), max(c.y for c in corners), max(c.z for c in corners)))
    return mn, mx


print("=== ALL Kinder objects ===", flush=True)
for o in bpy.context.scene.objects:
    if o.name.startswith("Kinder"):
        mn, mx = bbox(o) if o.type == "MESH" else (o.location, o.location)
        print("K", o.type, o.name, "loc", tuple(round(float(v), 2) for v in o.location),
              "dim", tuple(round(float(v), 2) for v in o.dimensions),
              "bb", tuple(round(float(v), 2) for v in mn), tuple(round(float(v), 2) for v in mx),
              "mats", [m.name if m else None for m in o.data.materials] if o.type == "MESH" else "-", flush=True)

print("=== Kinder_Walls islands ===", flush=True)
o = bpy.data.objects.get("Kinder_Walls")
if o and o.type == "MESH":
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
    for i, comp in enumerate(comps):
        vset = set()
        for pi in comp:
            vset.update(me.polygons[pi].vertices)
        pts = [o.matrix_world @ me.vertices[v].co for v in vset]
        mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
        mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
        mats = sorted(set(me.polygons[pi].material_index for pi in comp))
        print("WALLISLAND", i, "verts", len(vset), "bb", tuple(round(float(v), 2) for v in mn), tuple(round(float(v), 2) for v in mx), "matidx", mats, flush=True)

print("=== Shelf islands (boards) ===", flush=True)
for nm in ("Kinder_RealShelf", "Kinder_Books", "Kinder_Bins"):
    o = bpy.data.objects.get(nm)
    if not o or o.type != "MESH":
        continue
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
    print(nm, "islands", len(comps), flush=True)
    for i, comp in enumerate(comps):
        vset = set()
        for pi in comp:
            vset.update(me.polygons[pi].vertices)
        pts = [o.matrix_world @ me.vertices[v].co for v in vset]
        mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
        mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
        mats = sorted(set((me.materials[me.polygons[pi].material_index].name if me.materials[me.polygons[pi].material_index] else None) for pi in comp))
        print(" ISL", nm, i, "bb", tuple(round(float(v), 2) for v in mn), tuple(round(float(v), 2) for v in mx), "mats", mats, flush=True)
print("DIAG13B_DONE", flush=True)
