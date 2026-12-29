import bpy
import numpy as np
from collections import deque


def island_ids(me):
    v2p = {}
    for p in me.polygons:
        for v in p.vertices:
            v2p.setdefault(v, []).append(p.index)
    seen = set()
    vert_island = {}
    islands = []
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
        idx = len(islands)
        islands.append(comp)
        for pi in comp:
            for v in me.polygons[pi].vertices:
                vert_island[v] = idx
    return islands, vert_island


for mesh_name in ("base.008", "base.003", "base.004"):
    me = bpy.data.meshes.get(mesh_name)
    verts = np.empty((len(me.vertices), 3), dtype=np.float32)
    me.vertices.foreach_get("co", verts.ravel())
    islands, vert_island = island_ids(me)
    print("MESH", mesh_name, "islands", len(islands), flush=True)
    # eye centers from 308-vert islands in head band (reuse detection)
    zmax = float(verts[:, 2].max())
    eyes = []
    for comp in islands:
        vset = set()
        for pi in comp:
            vset.update(me.polygons[pi].vertices)
        if 200 <= len(vset) <= 800:
            cen = verts[list(vset)].mean(axis=0)
            if cen[2] > zmax - 0.25 and abs(cen[0]) > 0.015:
                eyes.append((cen, len(vset), comp[0]))
    for cen, nv, _ in eyes:
        print(" EYE_CEN", tuple(round(float(v), 4) for v in cen), "verts", nv, flush=True)
        d = np.linalg.norm(verts - cen, axis=1)
        near = np.where(d < 0.022)[0]
        from collections import Counter
        owners = Counter(vert_island[int(v)] for v in near)
        print("  NEAR_OWNER_COUNTS", dict(owners), flush=True)
        # frontmost verts near eye (min y side): owner?
        front = near[np.argsort(verts[near][:, 1])[:12]]
        print("  FRONT12_OWNERS", [vert_island[int(v)] for v in front], "y", [round(float(verts[v][1]), 4) for v in front], flush=True)
    for i, comp in enumerate(islands):
        vset = set()
        for pi in comp:
            vset.update(me.polygons[pi].vertices)
        if len(vset) >= 200:
            cen = verts[list(vset)].mean(axis=0)
            print(" ISLAND", i, "verts", len(vset), "cen", tuple(round(float(v), 3) for v in cen), flush=True)
