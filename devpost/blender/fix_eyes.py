import bpy
import numpy as np
import os
from collections import deque

BLEND_OUT = r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia_upgraded.blend"
GLB_OUT = r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia.glb"
TEX_DIR = r"C:\Users\User\StillPoint\devpost\blender\downloads\textures"


def make_eye_material():
    old = bpy.data.materials.get("EyeMat_Gloss")
    if old:
        bpy.data.materials.remove(old)
    m = bpy.data.materials.new("EyeMat_Gloss")
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    attr = nt.nodes.new("ShaderNodeVertexColor")
    attr.layer_name = "EyeCol"
    nt.links.new(attr.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.22
    try:
        bsdf.inputs["Specular IOR Level"].default_value = 0.6
    except Exception:
        pass
    return m


def find_eye_islands(me):
    # connected components over polygons sharing vertices
    v2p = {}
    for p in me.polygons:
        for v in p.vertices:
            v2p.setdefault(v, []).append(p.index)
    seen = set()
    islands = []
    polys = me.polygons
    for p0 in polys:
        if p0.index in seen:
            continue
        comp = []
        q = deque([p0.index])
        seen.add(p0.index)
        while q:
            pi = q.popleft()
            comp.append(pi)
            for v in polys[pi].vertices:
                for pj in v2p[v]:
                    if pj not in seen:
                        seen.add(pj)
                        q.append(pj)
        islands.append(comp)
    return islands


def process_body_mesh(me, eye_mat):
    verts = np.empty((len(me.vertices), 3), dtype=np.float32)
    me.vertices.foreach_get("co", verts.ravel())
    zmax = float(verts[:, 2].max())
    zmin = float(verts[:, 2].min())
    height = max(zmax - zmin, 1e-6)
    islands = find_eye_islands(me)
    cands = []
    for comp in islands:
        vset = set()
        for pi in comp:
            vset.update(me.polygons[pi].vertices)
        if not (60 <= len(vset) <= 3000):
            continue
        pts = verts[list(vset)]
        cen = pts.mean(axis=0)
        zfrac = (cen[2] - zmin) / height
        if zfrac < 0.80:
            continue
        cands.append((comp, vset, cen, zfrac))
    # eyes: two candidates mirrored in x, similar z, most frontal (smallest y in template space)
    cands.sort(key=lambda c: c[2][1])
    eyes = []
    for c in cands:
        if len(eyes) == 2:
            break
        if eyes and abs(c[2][2] - eyes[0][2][2]) > 0.05 * height:
            continue
        eyes.append(c)
    if len(eyes) != 2:
        print("EYE_WARN islands=", len(islands), "cands=", [(tuple(round(float(v), 3) for v in c[2]), len(c[1])) for c in cands], flush=True)
        return 0
    # face-forward from head-band centroid -> eyes midpoint (self-calibrating per template),
    # tilted down ~24deg so iris/pupil land on the visible lower-front almond.
    band = verts[verts[:, 2] > zmin + 0.82 * height]
    head_c = np.array([band[:, 0].mean(), band[:, 1].mean(), 0.0], dtype=np.float32)
    mid = (eyes[0][2] + eyes[1][2]) / 2
    fwd_h = np.array([mid[0] - head_c[0], mid[1] - head_c[1], 0.0], dtype=np.float32)
    n = np.linalg.norm(fwd_h)
    fwd_h = fwd_h / n if n > 1e-6 else np.array([0.0, -1.0, 0.0], dtype=np.float32)
    print("EYE_FWD", me.name, tuple(round(float(v), 3) for v in fwd_h), flush=True)
    fwd = fwd_h + np.array([0.0, 0.0, -0.22], dtype=np.float32)
    fwd = fwd / np.linalg.norm(fwd)
    pupil_cos, iris_cos = 0.92, 0.55
    # ensure eye material slot
    slot = None
    for i, m in enumerate(me.materials):
        if m and m.name == "EyeMat_Gloss":
            slot = i
    if slot is None:
        me.materials.append(eye_mat)
        slot = len(me.materials) - 1
    # vertex color layer
    layer = me.color_attributes.get("EyeCol")
    if not layer:
        layer = me.color_attributes.new(name="EyeCol", type="FLOAT_COLOR", domain="POINT")
    cols = np.ones((len(me.vertices), 4), dtype=np.float32)
    pupil = np.array([0.05, 0.035, 0.025, 1.0], dtype=np.float32)
    iris = np.array([0.30, 0.16, 0.07, 1.0], dtype=np.float32)
    limbal = np.array([0.13, 0.08, 0.04, 1.0], dtype=np.float32)
    sclera = np.array([0.96, 0.93, 0.87, 1.0], dtype=np.float32)
    # one-time undo of previous oversized shifts (delta_mm from earlier run)
    UNDO = {"base.002": 11.7, "base.004": 12.04, "base.008": 9.95, "base.001": 11.49,
            "base.003": 11.7, "base.005": 12.04, "base.006": 9.95}
    if not me.get("eye_shift_fixed"):
        undo = UNDO.get(me.name, 0.0) / 1000.0
        if undo > 0:
            for comp, vset, cen0, zf in eyes:
                idxs = list(vset)
                verts[idxs] = verts[idxs] - fwd_h * undo
            print("EYE_UNDO", me.name, undo * 1000, "mm", flush=True)
    # shift eyeball islands forward if head-island geometry occludes their front
    vert_owner = {}
    for ii, comp in enumerate(islands):
        for pi in comp:
            for v in me.polygons[pi].vertices:
                vert_owner[v] = ii
    eye_island_ids = set()
    for comp, vset, cen, zfrac in eyes:
        for pi in comp:
            eye_island_ids.add(vert_owner[me.polygons[pi].vertices[0]])
    all_idx = np.arange(len(verts))
    shift_eyes = eyes if not me.get("eye_shift_fixed") else []
    for comp, vset, cen, zfrac in shift_eyes:
        rel = verts - cen
        along_all = rel @ fwd_h
        perp = np.linalg.norm(rel - np.outer(along_all, fwd_h), axis=1)
        eye_front = float(along_all[list(vset)].max())
        head_mask = np.array([(vert_owner.get(int(i), -1) not in eye_island_ids) for i in all_idx])
        occ = head_mask & (perp < 0.007) & (along_all > 0) & (np.abs(verts[:, 2] - cen[2]) < 0.010)
        occ_front = float(along_all[occ].max()) if occ.any() else -1e9
        delta = occ_front - eye_front + 0.0025
        if delta > 0:
            idxs = list(vset)
            verts[idxs] = verts[idxs] + fwd_h * delta
            print("EYE_SHIFT", me.name, "delta_mm", round(float(delta * 1000), 2), flush=True)
    me.vertices.foreach_set("co", verts.ravel())
    me["eye_shift_fixed"] = True
    total = 0
    for comp, vset, cen, zfrac in eyes:
        cen = cen + fwd_h * 0.0  # cen recomputed below from shifted verts
        cen = verts[list(vset)].mean(axis=0)
        pts = verts[list(vset)]
        radius = float(np.linalg.norm(pts - cen, axis=1).max())
        center = cen - fwd * (0.38 * radius)
        for vi in vset:
            d = verts[vi] - center
            ln = np.linalg.norm(d)
            if ln < 1e-8:
                continue
            cosang = float(np.dot(d / ln, fwd))
            if cosang > pupil_cos:
                cols[vi] = pupil
            elif cosang > iris_cos:
                cols[vi] = iris
            elif cosang > 0.15:
                cols[vi] = limbal
            else:
                cols[vi] = sclera
        for pi in comp:
            me.polygons[pi].material_index = slot
        total += len(comp)
        print("EYE_ISLAND center", tuple(round(float(v), 4) for v in center),
              "fwd", tuple(round(float(v), 2) for v in fwd), "polys", len(comp), flush=True)
    layer.data.foreach_set("color", cols.ravel())
    return total


def main():
    eye_mat = make_eye_material()
    meshes = {}
    for o in bpy.context.scene.objects:
        if o.type != "MESH":
            continue
        mats = [m.name if m else "" for m in o.data.materials]
        if any(mn.startswith("FlatSkin") or mn == "Human.body" or mn.startswith("Human.body.") for mn in mats):
            meshes[o.data.name] = o.data
    print("BODY_MESHES", len(meshes), list(meshes.keys()), flush=True)
    for name, me in meshes.items():
        print("PROCESS", name, flush=True)
        process_body_mesh(me, eye_mat)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
    print("EYES_DONE", flush=True)


main()
