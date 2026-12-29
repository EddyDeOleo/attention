import bpy
import os
from mathutils import Vector
from collections import deque, Counter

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


def world_bbox(o, comp=None):
    pts = []
    if comp is None:
        pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
    else:
        vset = set()
        for pi in comp:
            vset.update(o.data.polygons[pi].vertices)
        for vi in vset:
            pts.append(o.matrix_world @ o.data.vertices[vi].co)
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return mn, mx


def fix_skin():
    fixed_mats = 0
    for m in bpy.data.materials:
        if m.name.startswith("Human.body") or m.name.startswith("FlatSkin") or m.name == "EyeMat_Gloss":
            m.blend_method = "OPAQUE"
            if m.use_nodes and m.node_tree:
                bsdf = m.node_tree.nodes.get("Principled BSDF")
                if bsdf:
                    a = bsdf.inputs.get("Alpha")
                    if a:
                        for lk in list(a.links):
                            m.node_tree.links.remove(lk)
                        a.default_value = 1.0
                        fixed_mats += 1
    print("SKIN_MATS_OPAQUE", fixed_mats, flush=True)
    eye_mat = bpy.data.materials.get("EyeMat_Gloss")
    fixed_meshes = 0
    for ob in bpy.context.scene.objects:
        if ob.type != "MESH" or not ob.data.name.startswith("base."):
            continue
        me = ob.data
        slots = [mm.name if mm else None for mm in me.materials]
        idxs = set(p.material_index for p in me.polygons)
        need = (None in slots) or len(slots) > 2 or max(idxs) >= len(slots) or (eye_mat and eye_mat.name not in slots)
        print("BODYCHK", ob.name, me.name, "slots=", slots, "idx=", sorted(idxs), "need=", need, flush=True)
        if need and eye_mat:
            skin_mat = me.materials[0] if me.materials and me.materials[0] else None
            eye_polys = set()
            for p in me.polygons:
                if 0 <= p.material_index < len(slots) and slots[p.material_index] == "EyeMat_Gloss":
                    eye_polys.add(p.index)
            if not eye_polys:
                print("BODYCHK_NO_EYE_POLYS", ob.name, flush=True)
                continue
            for _ in range(len(me.materials)):
                me.materials.pop(index=len(me.materials) - 1)
            me.materials.append(skin_mat)
            me.materials.append(eye_mat)
            arr = [1 if p.index in eye_polys else 0 for p in me.polygons]
            import numpy as _np
            me.polygons.foreach_set("material_index", _np.array(arr, dtype=_np.int32))
            fixed_meshes += 1
            print("BODY_REMAP", ob.name, "eye_polys=", len(eye_polys), flush=True)
    print("SKIN_MESHES_REMAPPED", fixed_meshes, flush=True)


def fix_patio():
    patio = bpy.data.objects.get("Ground_Patio")
    if not patio:
        return
    me = patio.data
    isl = islands_of(me)
    print("PATIO_ISLANDS", len(isl), flush=True)
    if len(isl) <= 1:
        print("PATIO_SINGLE_OK", flush=True)
        return
    infos = []
    for i, comp in enumerate(isl):
        mn, mx = world_bbox(patio, comp)
        infos.append((i, comp, mn, mx))
        print("PATIO_ISLAND", i, "faces", len(comp), "mn", tuple(round(float(v), 2) for v in mn),
              "mx", tuple(round(float(v), 2) for v in mx), flush=True)
    topz = max(mx.z for _, _, _, mx in infos)
    keep = None
    keep_area = -1
    for i, comp, mn, mx in infos:
        if abs(mx.z - topz) < 0.01:
            area = (mx.x - mn.x) * (mx.y - mn.y)
            if area > keep_area:
                keep_area = area
                keep = i
    print("PATIO_KEEP_ISLAND", keep, flush=True)
    if keep is None:
        return
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(me)
    del_faces = []
    for i, comp, mn, mx in infos:
        if i != keep:
            for pi in comp:
                del_faces.append(bm.faces[pi])
    bmesh.ops.delete(bm, geom=del_faces, context="FACES")
    bm.to_mesh(me)
    bm.free()
    me.update()
    print("PATIO_DEDUP_DONE", flush=True)


def fix_windows():
    doors = bpy.data.objects.get("Doors_All")
    glass = bpy.data.objects.get("WindowGlass_All")
    frames = bpy.data.objects.get("WindowFrames_All")
    if not doors or not glass:
        return
    door_boxes = []
    for comp in islands_of(doors.data):
        mn, mx = world_bbox(doors, comp)
        if mx.z < 2.6 and (mx.x - mn.x) > 0.3:
            door_boxes.append((mn, mx))
    glass_isl = islands_of(glass.data)
    glass_boxes = [world_bbox(glass, c) for c in glass_isl]
    frame_isl = islands_of(frames.data) if frames else []
    frame_boxes = [world_bbox(frames, c) for c in frame_isl] if frames else []
    moves = {}  # glass island idx -> (cx, factor, shift)
    for wi, (wmn, wmx) in enumerate(glass_boxes):
        if wmx.z >= 2.6 or (wmx.x - wmn.x) <= 0.3 or (wmx.z - wmn.z) <= 0.4:
            continue
        if (wmx.y - wmn.y) >= 0.35:
            continue
        wcx = (wmn.x + wmx.x) / 2
        wcy = (wmn.y + wmx.y) / 2
        for dmn, dmx in door_boxes:
            if (dmx.y - dmn.y) >= 0.35 or abs(wcy - ((dmn.y + dmx.y) / 2)) >= 0.35:
                continue
            ox = min(wmx.x, dmx.x) - max(wmn.x, dmn.x)
            oz = min(wmx.z, dmx.z) - max(wmn.z, dmn.z)
            if ox > 0.01 and oz > 0.01:
                dw = dmx.x - dmn.x
                ww = wmx.x - wmn.x
                factor = 0.72
                direction = -1.0 if wcx < 14.8 else 1.0
                shift = direction * (dw / 2 + ww * factor / 2 + 0.12 - abs(wcx - ((dmn.x + dmx.x) / 2)))
                moves[wi] = (wcx, factor, shift)
                print("WIN_MOVE", wi, "from_cx", round(wcx, 2), "shift", round(shift, 2), "factor", factor, flush=True)
                break
    if not moves:
        print("WIN_MOVES_NONE", flush=True)
        return

    def apply_moves(obj, isl_list, boxes):
        inv = obj.matrix_world.inverted()
        changed = 0
        for idx, (cx, factor, shift) in moves.items():
            # find matching island: same idx for glass; nearest centroid for frames
            targets = []
            if obj is glass:
                targets = [idx]
            elif obj is frames:
                gmn, gmx = boxes[idx]
                gc = Vector(((gmn.x + gmx.x) / 2, (gmn.y + gmx.y) / 2, (gmn.z + gmx.z) / 2))
                best, bestd = None, 1e9
                for fi, (fmn, fmx) in enumerate(frame_boxes):
                    fc = Vector(((fmn.x + fmx.x) / 2, (fmn.y + fmx.y) / 2, (fmn.z + fmx.z) / 2))
                    d = (fc - gc).length
                    if d < bestd:
                        bestd, best = d, fi
                if best is not None and bestd < 0.6:
                    targets = [best]
            for ti in targets:
                vset = set()
                for pi in isl_list[ti]:
                    vset.update(obj.data.polygons[pi].vertices)
                for vi in vset:
                    w = obj.matrix_world @ obj.data.vertices[vi].co
                    w.x = cx + (w.x - cx) * factor + shift
                    obj.data.vertices[vi].co = inv @ w
                changed += 1
        obj.data.update()
        return changed

    print("GLASS_MOVED", apply_moves(glass, glass_isl, glass_boxes), flush=True)
    if frames:
        print("FRAMES_MOVED", apply_moves(frames, frame_isl, frame_boxes), flush=True)
    # rebuild trim from moved windows
    old = bpy.data.objects.get("WindowTrim_White")
    if old:
        bpy.data.objects.remove(old, do_unlink=True)
    src = open(r"C:\Users\User\StillPoint\devpost\blender\fix_round10.py").read().split("\ndef main")[0]
    exec(src, globals())
    window_trim()
    print("WIN_FIX_DONE", flush=True)


def fix_shelf():
    shelf = bpy.data.objects.get("Kinder_RealShelf")
    books = bpy.data.objects.get("Kinder_Books")
    bins = bpy.data.objects.get("Kinder_Bins")
    cubby = bpy.data.objects.get("Kinder_Cubby")
    cubby_bins = bpy.data.objects.get("Kinder_CubbyBins")
    if shelf:
        print("SHELF_BEFORE", world_bbox(shelf), flush=True)
        shelf.rotation_euler.z += 1.5707963
        bpy.context.view_layer.update()
        mn, mx = world_bbox(shelf)
        c = (mn + mx) / 2
        shelf.location.x += 21.15 - c.x
        shelf.location.y += -22.0 - c.y
        shelf.location.z += 0.02 - mn.z
        bpy.context.view_layer.update()
        smn, smx = world_bbox(shelf)
        print("SHELF_AFTER", (smn, smx), flush=True)
    else:
        smn = smx = None
    if shelf and books:
        bmn, bmx = world_bbox(books)
        bsz = bmx - bmn
        sc = (smn + smx) / 2
        target_cx = smx.x - 0.06 - bsz.x / 2
        target_minz = smn.z + 0.10
        books.location.x += target_cx - (bmn.x + bmx.x) / 2
        books.location.y += sc.y - (bmn.y + bmx.y) / 2
        books.location.z += target_minz - bmn.z
        bpy.context.view_layer.update()
        print("BOOKS_AFTER", world_bbox(books), flush=True)
    if shelf and bins:
        bmn, bmx = world_bbox(bins)
        bsz = bmx - bmn
        sc = (smn + smx) / 2
        target_cx = smx.x - 0.06 - bsz.x / 2
        target_minz = smn.z + 0.52
        bins.location.x += target_cx - (bmn.x + bmx.x) / 2
        bins.location.y += sc.y - (bmn.y + bmx.y) / 2
        bins.location.z += target_minz - bmn.z
        bpy.context.view_layer.update()
        print("BINS_AFTER", world_bbox(bins), flush=True)
    if cubby and cubby_bins:
        cmn, cmx = world_bbox(cubby)
        bmn, bmx = world_bbox(cubby_bins)
        if bmx.x > cmx.x:
            cubby_bins.location.x -= (bmx.x - cmx.x) + 0.01
            bpy.context.view_layer.update()
            print("CUBBYBINS_CLAMPED", world_bbox(cubby_bins), "cubby_maxx", cmx.x, flush=True)
    print("SHELF_FIX_DONE", flush=True)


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


def main():
    fix_skin()
    fix_patio()
    fix_windows()
    fix_shelf()
    diag_render("diag11_shelf", (18.6, -22.0, 1.35), (21.15, -22.0, 0.55))
    diag_render("diag11_gallery", (4.0, 10.35, 1.5), (13.0, 10.35, 1.3))
    diag_render("diag11_teacher", (-11.7, 5.3, 1.55), (-13.3, 6.49, 1.5))
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
    bpy.ops.export_scene.gltf(
        filepath=GLB_OUT, export_format="GLB", export_yup=True,
        export_apply=True, export_cameras=False, export_lights=False,
        export_materials="EXPORT", export_image_format="JPEG",
        export_image_quality=85)
    print("ROUND11_DONE MB=", round(os.path.getsize(GLB_OUT) / 1048576, 2), flush=True)


main()

