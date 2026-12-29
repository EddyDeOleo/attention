import bpy
import numpy as np
from collections import deque


def islands(me):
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


for mesh_name in ("base.003", "base.004"):
    me = bpy.data.meshes.get(mesh_name)
    verts = np.empty((len(me.vertices), 3), dtype=np.float32)
    me.vertices.foreach_get("co", verts.ravel())
    comps = islands(me)
    print("MESH", mesh_name, "islands", len(comps), "vert_range y", round(float(verts[:, 1].min()), 3), round(float(verts[:, 1].max()), 3), flush=True)
    for comp in comps:
        vset = set()
        for pi in comp:
            vset.update(me.polygons[pi].vertices)
        if not (60 <= len(vset) <= 3000):
            continue
        pts = verts[list(vset)]
        cen = pts.mean(axis=0)
        if cen[2] < verts[:, 2].max() - 0.25:
            continue
        radius = float(np.linalg.norm(pts - cen, axis=1).max())
        print(" ISLAND verts", len(vset), "cen", tuple(round(float(v), 4) for v in cen),
              "radius", round(radius, 4), "pts_y_range", round(float(pts[:, 1].min()), 4), round(float(pts[:, 1].max()), 4),
              "pts_z_range", round(float(pts[:, 2].min()), 4), round(float(pts[:, 2].max()), 4), flush=True)
        for fwd in (np.array([0.0, -1.0, 0.0], dtype=np.float32), np.array([0.0, 1.0, 0.0], dtype=np.float32)):
            center = cen - fwd * (0.38 * radius)
            d = pts - center
            ln = np.linalg.norm(d, axis=1)
            cosang = (d / ln[:, None]) @ fwd
            print("   fwd", tuple(fwd), "max_cos", round(float(cosang.max()), 3),
                  "n>0.82:", int((cosang > 0.82).sum()), "n>0.965:", int((cosang > 0.965).sum()), flush=True)
