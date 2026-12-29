import bpy
import os
from mathutils import Vector
from collections import deque

# reuse helpers (FONT, draw_text, downscale3, make_image, set_poster_image, flat_mat, box, join_parts)
exec(open(r"C:\Users\User\StillPoint\devpost\blender\fix_round9.py").read().split("\ndef main")[0])

BLEND_OUT = r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia_upgraded.blend"
GLB_OUT = r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia.glb"


def shift_s3():
    n = 0
    for o in bpy.context.scene.objects:
        if o.name.startswith("Cafeteria_Student_S3"):
            o.location.x -= 0.06
            o.location.z += 0.015
            n += 1
    print("S3_SHIFTED_PARTS", n, flush=True)


def whiteboard_clean():
    arr = np.full((1008, 3072, 3), (0.98, 0.98, 0.96), dtype=np.float32)
    arr[:30, :] = (0.18, 0.49, 0.32); arr[-30:, :] = (0.18, 0.49, 0.32)
    arr[:, :30] = (0.18, 0.49, 0.32); arr[:, -30:] = (0.18, 0.49, 0.32)
    draw_text(arr, "HOY ES LUNES", 150, 60, 60, (0.12, 0.35, 0.30))
    draw_text(arr, "AEIOU", 150, 540, 60, (0.12, 0.20, 0.45))
    draw_text(arr, "abc 123", 1000, 624, 48, (0.25, 0.30, 0.42))
    img = make_image("PosterWhiteboard", downscale3(arr), "KinderWhiteboard.png")
    set_poster_image("Whiteboard_Mat", img)
    print("WHITEBOARD_CLEAN_DONE", img.size[0], img.size[1], flush=True)


def numbers_1024():
    arr = np.full((3840, 3072, 3), 0.99, dtype=np.float32)
    cols = [(0.8, 0.18, 0.14), (0.1, 0.38, 0.7), (0.1, 0.52, 0.24), (0.92, 0.62, 0.05), (0.5, 0.22, 0.68)]
    px = 90
    for r in range(5):
        for c in range(2):
            n = r * 2 + c + 1
            x0, y0 = c * 1536, r * 768
            tint = np.array(cols[n % 5], dtype=np.float32)
            arr[y0:y0 + 768, x0:x0 + 1536] = tint * 0.45 + arr[y0:y0 + 768, x0:x0 + 1536] * 0.55
            arr[y0:y0 + 768, x0 + 1488:x0 + 1536] = (0.35, 0.35, 0.35)
            arr[y0 + 720:y0 + 768, x0:x0 + 1536] = (0.35, 0.35, 0.35)
            s = str(n)
            gw = len(s) * 6 * px - px
            draw_text(arr, s, x0 + int((1536 - gw) / 2), y0 + 69, px, (0.08, 0.08, 0.1))
    img = make_image("PosterNumbers", downscale3(arr), "KinderNumbers.png")
    set_poster_image("Poster_Numbers_Mat", img)
    print("NUMBERS_1024_DONE", img.size[0], img.size[1], flush=True)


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


def window_trim():
    glass = bpy.data.objects.get("WindowGlass_All")
    if not glass:
        return
    me = glass.data
    verts = glass.matrix_world
    mat = flat_mat("Trim_White", "#F4F4EE", 0.5)
    parts = []
    block_cys = [14.0, 2.0, -10.0, -22.0]
    for comp in islands_of(me):
        pts = []
        vset = set()
        for pi in comp:
            vset.update(me.polygons[pi].vertices)
        for vi in vset:
            pts.append(verts @ me.vertices[vi].co)
        xs = [p.x for p in pts]; ys = [p.y for p in pts]; zs = [p.z for p in pts]
        mnx, mxx = min(xs), max(xs); mny, mxy = min(ys), max(ys); mnz, mxz = min(zs), max(zs)
        w, d, h = mxx - mnx, mxy - mny, mxz - mnz
        cx, cy, cz = (mnx + mxx) / 2, (mny + mxy) / 2, (mnz + mxz) / 2
        if h < 0.3 or w < 0.2:
            continue
        if d <= w:  # on +-Y face
            bc = min(block_cys, key=lambda b: abs(cy - b))
            fy = (mxy + 0.025) if cy >= bc else (mny - 0.025)
            parts.append(box("WT", (cx, fy, mxz + 0.035), (w + 0.12, 0.05, 0.07), mat))
            parts.append(box("WT", (cx, fy, mnz - 0.035), (w + 0.12, 0.05, 0.07), mat))
            parts.append(box("WT", (mnx - 0.035, fy, cz), (0.07, 0.05, h + 0.12), mat))
            parts.append(box("WT", (mxx + 0.035, fy, cz), (0.07, 0.05, h + 0.12), mat))
        else:  # on +-X face
            fx = (mxx + 0.025) if cx >= 14.8 else (mnx - 0.025)
            parts.append(box("WT", (fx, cy, mxz + 0.035), (0.05, d + 0.12, 0.07), mat))
            parts.append(box("WT", (fx, cy, mnz - 0.035), (0.05, d + 0.12, 0.07), mat))
            parts.append(box("WT", (fx, mny - 0.035, cz), (0.05, 0.07, h + 0.12), mat))
            parts.append(box("WT", (fx, mxy + 0.035, cz), (0.05, 0.07, h + 0.12), mat))
    join_parts(parts, "WindowTrim_White", mat)
    print("WINDOW_TRIM_PARTS", len(parts), flush=True)


def plinths():
    sky = bpy.data.materials.get("Trim_SkyBlue_PBR")
    parts = []
    for cx, cy, L, W in ((14.8, 14.0, 12.4, 7.2), (14.8, 2.0, 12.4, 7.2), (14.8, -10.0, 12.4, 7.2), (14.7, -22.0, 14.0, 7.2)):
        parts.append(box("Plinth", (cx, cy + W / 2 + 0.045, 0.10), (L + 0.27, 0.09, 0.20)))
        parts.append(box("Plinth", (cx, cy - W / 2 - 0.045, 0.10), (L + 0.27, 0.09, 0.20)))
        parts.append(box("Plinth", (cx - L / 2 - 0.045, cy, 0.10), (0.09, W + 0.27, 0.20)))
        parts.append(box("Plinth", (cx + L / 2 + 0.045, cy, 0.10), (0.09, W + 0.27, 0.20)))
    join_parts(parts, "Plinth_Strips", sky)
    print("PLINTHS_DONE", flush=True)


def strengthen_bump():
    for mn in ("Wall_Cream_PBR", "Trim_SkyBlue_PBR", "Ground_Patio_PBR"):
        m = bpy.data.materials.get(mn)
        if not m or not m.use_nodes:
            continue
        nt = m.node_tree
        bsdf = nt.nodes.get("Principled BSDF")
        if not bsdf:
            continue
        inp = bsdf.inputs["Normal"]
        link = inp.links[0] if inp.links else None
        print("MAT_NODES", mn, [n.bl_idname for n in nt.nodes], "normal_link", link.from_node.bl_idname if link else None, flush=True)
        if link and link.from_node.bl_idname != "ShaderNodeBump":
            src = link.from_socket
            nt.links.remove(link)
            bump = nt.nodes.new("ShaderNodeBump")
            bump.inputs["Strength"].default_value = 0.4
            bump.inputs["Distance"].default_value = 0.05
            nt.links.new(src, bump.inputs["Height"])
            nt.links.new(bump.outputs["Normal"], inp)


def remove_court_lines():
    victims = []
    for o in list(bpy.context.scene.objects):
        if o.type != "MESH":
            continue
        d = o.dimensions
        if max(d.x, d.y) > 2.0 and d.z < 0.08 and "Ground" not in o.name and "Slab" not in o.name and "Gallery" not in o.name:
            print("THIN_OBJ", o.name, tuple(round(float(v), 2) for v in d), tuple(round(float(v), 2) for v in o.location), flush=True)
            if "Cancha" in o.name or any(k in o.name for k in ("Line", "Court", "Mark")):
                victims.append(o.name)
    for nm in victims:
        print("REMOVED_LINE", nm, flush=True)
        bpy.data.objects.remove(bpy.data.objects[nm], do_unlink=True)


def diag_s3():
    scene = bpy.context.scene
    cd = bpy.data.cameras.new("diag_s3b")
    cam = bpy.data.objects.new("diag_s3b", cd)
    scene.collection.objects.link(cam)
    cam.location = (-14.0, -0.3, 1.3)
    cam.rotation_euler = (Vector((-15.35, -1.1, 0.55)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    cd.lens = 40
    scene.camera = cam
    scene.render.resolution_x = 900
    scene.render.resolution_y = 700
    scene.render.filepath = r"C:\Users\User\StillPoint\devpost\blender\renders\diag_s3_chair.png"
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam, do_unlink=True)
    bpy.data.cameras.remove(cd)


def main():
    shift_s3()
    whiteboard_clean()
    numbers_1024()
    window_trim()
    plinths()
    strengthen_bump()
    remove_court_lines()
    diag_s3()
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
    bpy.ops.export_scene.gltf(
        filepath=GLB_OUT, export_format="GLB", export_yup=True,
        export_apply=True, export_cameras=False, export_lights=False,
        export_materials="EXPORT", export_image_format="JPEG",
        export_image_quality=85)
    print("ROUND10_DONE MB=", round(os.path.getsize(GLB_OUT) / 1048576, 2), flush=True)


main()
