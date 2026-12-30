import bpy
import os
import math
from mathutils import Vector, Matrix
import numpy as np
from collections import deque

BLEND_OUT = r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia_upgraded.blend"
OUT_DIR = r"C:\Users\User\StillPoint\devpost\blender"
CHAR_FILES = {
    "Teacher": "Teacher.glb",
    "Cafeteria_Teacher": "CafeTeacher.glb",
    "Cafeteria_Student_S1": "StudentS1.glb",
    "Cafeteria_Student_S2": "StudentS2.glb",
    "Cafeteria_Student_S3": "StudentS3.glb",
}
SEATED = ["Cafeteria_Student_S1", "Cafeteria_Student_S2", "Cafeteria_Student_S3"]


def find_eye_islands_local(me):
    v2p = {}
    for p in me.polygons:
        for v in p.vertices:
            v2p.setdefault(v, []).append(p.index)
    seen = set()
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
        islands.append(comp)
    return islands


def detect_eyes(me):
    verts = np.empty((len(me.vertices), 3), dtype=np.float32)
    me.vertices.foreach_get("co", verts.ravel())
    zmax = float(verts[:, 2].max())
    zmin = float(verts[:, 2].min())
    height = max(zmax - zmin, 1e-6)
    islands = find_eye_islands_local(me)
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
    cands.sort(key=lambda c: c[2][1])
    eyes = []
    for c in cands:
        if len(eyes) == 2:
            break
        if eyes and abs(c[2][2] - eyes[0][2][2]) > 0.05 * height:
            continue
        eyes.append(c)
    if len(eyes) != 2:
        print("EYE13_WARN", me.name, "eyesfound", len(eyes), flush=True)
        return None
    band = verts[verts[:, 2] > zmin + 0.82 * height]
    head_c = np.array([band[:, 0].mean(), band[:, 1].mean(), 0.0], dtype=np.float32)
    mid = (eyes[0][2] + eyes[1][2]) / 2
    fwd_h = np.array([mid[0] - head_c[0], mid[1] - head_c[1], 0.0], dtype=np.float32)
    n = np.linalg.norm(fwd_h)
    fwd_h = fwd_h / n if n > 1e-6 else np.array([0.0, -1.0, 0.0], dtype=np.float32)
    fwd = fwd_h + np.array([0.0, 0.0, -0.22], dtype=np.float32)
    fwd = fwd / np.linalg.norm(fwd)
    return eyes, verts, fwd


def make_eye_texture():
    img = bpy.data.images.get("EyeTexture")
    if img:
        bpy.data.images.remove(img)
    S = 512
    img = bpy.data.images.new("EyeTexture", S, S, alpha=False)
    yy, xx = np.mgrid[0:S, 0:S]
    cx = cy = (S - 1) / 2.0
    r = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / (S / 2.0)  # 0 center .. ~1.41 corners; eyeball rim ~1.0
    sclera = np.array([0.965, 0.945, 0.905, 1.0], dtype=np.float32)
    iris_outer = np.array([0.23, 0.11, 0.045, 1.0], dtype=np.float32)
    iris_inner = np.array([0.42, 0.25, 0.11, 1.0], dtype=np.float32)
    pupil = np.array([0.03, 0.022, 0.018, 1.0], dtype=np.float32)
    limbal = np.array([0.10, 0.05, 0.025, 1.0], dtype=np.float32)
    px = np.tile(sclera, (S, S, 1)).astype(np.float32)
    # iris disc r<=0.46 of half-size (maps to cosang>0.55 zone on projected disc), pupil r<=0.20
    t = np.clip(r / 0.46, 0.0, 1.0)[..., None]
    iris_grad = iris_inner[None, None, :] * (1 - t) + iris_outer[None, None, :] * t
    m_iris = (r <= 0.46)[..., None]
    px = np.where(m_iris, iris_grad, px)
    m_limb = ((r > 0.43) & (r <= 0.47))[..., None]
    px = np.where(m_limb, limbal[None, None, :], px)
    m_pup = (r <= 0.20)[..., None]
    px = np.where(m_pup, pupil[None, None, :], px)
    img.pixels.foreach_set(px.ravel().tolist())
    img.pack()
    print("EYETEX_CREATED", img.name, img.size[:], flush=True)
    return img


def make_eye_tex_material(img):
    old = bpy.data.materials.get("EyeTexMat")
    if old:
        bpy.data.materials.remove(old)
    m = bpy.data.materials.new("EyeTexMat")
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.interpolation = "Linear"
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.16
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.5
    return m


def apply_eye_texture(obj, eye_mat):
    me = obj.data
    det = detect_eyes(me)
    if not det:
        return 0
    eyes, verts, fwd = det
    uv_layer = me.uv_layers.active
    if not uv_layer:
        uv_layer = me.uv_layers.new(name="UVMap")
    # ensure slot 1 is eye material
    while len(me.materials) < 2:
        me.materials.append(None)
    me.materials[1] = eye_mat
    F = Vector((float(fwd[0]), float(fwd[1]), float(fwd[2])))
    R = F.cross(Vector((0, 0, 1)))
    if R.length < 1e-6:
        R = F.cross(Vector((0, 1, 0)))
    R.normalize()
    U = R.cross(F).normalized()
    total = 0
    for comp, vset, cen0, zfrac in eyes:
        cen = verts[list(vset)].mean(axis=0)
        pts = verts[list(vset)]
        radius = float(np.linalg.norm(pts - cen, axis=1).max())
        center = cen - fwd * (0.38 * radius)
        C = Vector((float(center[0]), float(center[1]), float(center[2])))
        # map loop indices for uv
        for pi in comp:
            p = me.polygons[pi]
            p.material_index = 1
            for li in range(p.loop_total):
                vi = me.loops[p.loop_start + li].vertex_index
                rel = Vector((float(verts[vi][0]), float(verts[vi][1]), float(verts[vi][2]))) - C
                u = 0.5 + rel.dot(R) / (2.0 * radius)
                v = 0.5 + rel.dot(U) / (2.0 * radius)
                uv_layer.data[p.loop_start + li].uv = (min(max(u, 0.0), 1.0), min(max(v, 0.0), 1.0))
        total += len(comp)
    print("EYE13_APPLIED", obj.name, me.name, "polys", total, flush=True)
    return total


def set_action(arm, act):
    if not arm.animation_data:
        arm.animation_data_create()
    arm.animation_data.action = act
    slots = list(getattr(act, "slots", []))
    if slots:
        try:
            arm.animation_data.action_slot = slots[0]
        except Exception:
            pass


def varying_bones(captured_frames):
    frames = sorted(captured_frames.keys())
    if len(frames) < 2:
        return set()
    f0 = captured_frames[frames[0]]
    var = set()
    for f in frames[1:]:
        for name, m in captured_frames[f].items():
            if (m.translation - f0[name].translation).length > 1e-5 or (m.to_quaternion().rotation_difference(f0[name].to_quaternion())).angle > 1e-4:
                var.add(name)
    return var


def rebuild_eat_smooth(prefix):
    arm = bpy.data.objects.get(prefix + "_Armature")
    if not arm or not arm.animation_data or not arm.animation_data.action:
        print("EAT_SKIP no arm/action", prefix, flush=True)
        return None
    old_act = arm.animation_data.action
    # remove NLA strips (clean evaluation)
    removed_nla = 0
    for tr in list(arm.animation_data.nla_tracks):
        arm.animation_data.nla_tracks.remove(tr)
        removed_nla += 1
    scene = bpy.context.scene
    f0, f1 = int(old_act.frame_range[0]), int(old_act.frame_range[1])
    captured = {}
    step = 3
    for f in range(f0, f1 + 1, step):
        scene.frame_set(f)
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        ev = arm.evaluated_get(dg)
        captured[f] = {pb.name: pb.matrix.copy() for pb in ev.pose.bones}
    if (f1 - f0) % step:
        scene.frame_set(f1)
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        ev = arm.evaluated_get(dg)
        captured[f1] = {pb.name: pb.matrix.copy() for pb in ev.pose.bones}
    var = varying_bones(captured)
    # new action, slot renamed to armature data name
    new_act = bpy.data.actions.new(name=prefix + "_EatSmooth")
    slots = list(getattr(new_act, "slots", []))
    for s in slots:
        try:
            s.name_display = arm.data.name
        except Exception:
            pass
    new_act.use_fake_user = True
    set_action(arm, new_act)
    # ensure euler mode on varying bones for keying simplicity
    for bname in var:
        pb = arm.pose.bones.get(bname)
        if pb and pb.rotation_mode not in ("XYZ", "QUATERNION"):
            pb.rotation_mode = "XYZ"
    for f in sorted(captured.keys()):
        scene.frame_set(f)
        for bname in var:
            pb = arm.pose.bones.get(bname)
            if pb and bname in captured[f]:
                pb.matrix = captured[f][bname]
        bpy.context.view_layer.update()
        for bname in var:
            pb = arm.pose.bones.get(bname)
            if not pb:
                continue
            mb = pb.matrix_basis
            pb.location = mb.translation
            pb.keyframe_insert(data_path="location")
            if pb.rotation_mode == "QUATERNION":
                pb.rotation_quaternion = mb.to_quaternion()
                pb.keyframe_insert(data_path="rotation_quaternion")
            else:
                pb.rotation_euler = mb.to_quaternion().to_euler(pb.rotation_mode)
                pb.keyframe_insert(data_path="rotation_euler")
            pb.scale = mb.to_scale()
            pb.keyframe_insert(data_path="scale")
    print("EAT_REBUILT", prefix, "old", old_act.name, "frames", f0, f1, "varying", len(var), "nla_removed", removed_nla, flush=True)
    if old_act and old_act != new_act:
        nm = old_act.name
        bpy.data.actions.remove(old_act)
        print("EAT_OLD_REMOVED", nm, flush=True)
    return new_act, None


def make_spoon(obj_name, arm):
    # simple spoon: handle box + flattened sphere bowl, joined, skinned to hand_r
    bpy.ops.mesh.primitive_cube_add(size=1)
    handle = bpy.context.active_object
    handle.name = obj_name + "_handle"
    handle.scale = (0.016, 0.115, 0.0035)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=1.0)
    bowl = bpy.context.active_object
    bowl.name = obj_name + "_bowl"
    bowl.scale = (0.020, 0.030, 0.007)
    bowl.location = (0.0, 0.082, 0.0)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bpy.ops.object.select_all(action="DESELECT")
    handle.select_set(True)
    bowl.select_set(True)
    bpy.context.view_layer.objects.active = handle
    bpy.ops.object.join()
    spoon = bpy.context.active_object
    spoon.name = obj_name
    # orient+place in armature (template) space along hand_r bone direction
    hb = arm.data.bones.get("hand_r")
    if not hb:
        print("SPOON_NO_HAND", obj_name, flush=True)
        return spoon
    head = Vector(hb.head_local)
    tail = Vector(hb.tail_local)
    direction = (tail - head).normalized()
    # spoon local +Y is length axis; build rotation from +Y to direction
    q = Vector((0, 1, 0)).rotation_difference(direction)
    # verts currently centered near origin (handle centered, bowl at +Y 0.082): shift so grip at hand head + dir*0.03
    origin = head + direction * 0.01
    offset = Vector((0, -0.02, 0))  # handle back end slightly behind origin
    M = Matrix.Translation(origin) @ q.to_matrix().to_4x4() @ Matrix.Translation(offset)
    for v in spoon.data.vertices:
        v.co = M @ v.co
    spoon.data.update()
    # vertex group hand_r weight 1
    vg = spoon.vertex_groups.new(name="hand_r")
    vg.add(list(range(len(spoon.data.vertices))), 1.0, "REPLACE")
    mod = spoon.modifiers.new(name="Armature", type="ARMATURE")
    mod.object = arm
    mat = bpy.data.materials.get("SpoonMetal")
    if not mat:
        mat = bpy.data.materials.new("SpoonMetal")
        mat.use_nodes = True
        b = mat.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (0.62, 0.63, 0.65, 1.0)
        b.inputs["Metallic"].default_value = 0.9
        b.inputs["Roughness"].default_value = 0.32
    spoon.data.materials.append(mat)
    # match body-part placement matrix so skinned spoon lands with the character
    body_name = obj_name.rsplit("_Spoon", 1)[0]
    body = bpy.data.objects.get(body_name)
    if body:
        spoon.matrix_world = body.matrix_world.copy()
    print("SPOON_MADE", obj_name, "arm", arm.name, "body_matched", body.name if body else None, flush=True)
    return spoon


def diag_render(name, loc, target, frame, lens=45):
    scene = bpy.context.scene
    scene.frame_set(frame)
    cd = bpy.data.cameras.new(name)
    cam = bpy.data.objects.new(name, cd)
    scene.collection.objects.link(cam)
    cam.location = loc
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    cd.lens = lens
    scene.camera = cam
    scene.render.resolution_x = 900
    scene.render.resolution_y = 700
    scene.render.filepath = r"C:\Users\User\StillPoint\devpost\blender\renders\\" + name + ".png"
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam, do_unlink=True)
    bpy.data.cameras.remove(cd)


def export_selection(path, objs, arm):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        if o:
            o.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.export_scene.gltf(
        filepath=path, export_format="GLB", export_yup=True, export_apply=False,
        export_cameras=False, export_lights=False, export_materials="EXPORT",
        export_image_format="JPEG", export_image_quality=60,
        export_animations=True, export_animation_mode="ACTIONS", export_force_sampling=True,
        use_selection=True)
    print("CHAR_EXPORTED", path, round(os.path.getsize(path) / 1048576, 2), "MB", flush=True)


def family(prefix):
    return [o for o in bpy.context.scene.objects if o.name == prefix or o.name.startswith(prefix + ".")]


def main():
    img = make_eye_texture()
    eye_mat = make_eye_tex_material(img)
    spoons = {}
    # seated first: rebuild eat + spoon (before eye pass so captures are clean)
    for prefix in SEATED:
        rebuilt = rebuild_eat_smooth(prefix)
        arm = bpy.data.objects.get(prefix + "_Armature")
        if arm:
            sp = make_spoon(prefix + "_Spoon", arm)
            spoons[prefix] = sp
    # eyes on all 5 bodies
    for prefix in CHAR_FILES:
        o = bpy.data.objects.get(prefix)
        if o and o.type == "MESH":
            apply_eye_texture(o, eye_mat)
        else:
            print("EYE13_BODY_MISSING", prefix, flush=True)
    # diag: S3 eating with spoon at peak (frame 30 of 0..96) and mid-raise (15)
    diag_render("diag13_s3_eat30", (-15.4, -3.1, 1.35), (-15.35, -1.1, 0.95), frame=30)
    diag_render("diag13_s3_eat15", (-15.4, -3.1, 1.35), (-15.35, -1.1, 0.95), frame=15)
    bpy.context.scene.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
    # export char GLBs
    for prefix, fname in CHAR_FILES.items():
        objs = family(prefix)
        arm = bpy.data.objects.get(prefix + "_Armature")
        if prefix in spoons and spoons[prefix]:
            objs = objs + [spoons[prefix]]
        export_selection(os.path.join(OUT_DIR, fname), objs, arm)
    print("ROUND13_DONE", flush=True)


main()
