import bpy
import os
from mathutils import Vector, Matrix
import numpy as np

exec(open(r"C:\Users\User\StillPoint\devpost\blender\fix_eyes.py").read().split("\ndef main")[0])

BLEND_OUT = r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia_upgraded.blend"
GLB_OUT = r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia.glb"


def family(prefix):
    return [o for o in bpy.context.scene.objects if o.name == prefix or o.name.startswith(prefix + ".")]


def eval_bbox(objs):
    dg = bpy.context.evaluated_depsgraph_get()
    mn = Vector((1e9, 1e9, 1e9))
    mx = Vector((-1e9, -1e9, -1e9))
    for o in objs:
        if o.type != "MESH":
            continue
        ev = o.evaluated_get(dg)
        for c in ev.bound_box:
            w = ev.matrix_world @ Vector(c)
            mn = Vector((min(mn.x, w.x), min(mn.y, w.y), min(mn.z, w.z)))
            mx = Vector((max(mx.x, w.x), max(mx.y, w.y), max(mx.z, w.z)))
    return mn, mx


def set_action(arm_name, action_name):
    arm = bpy.data.objects.get(arm_name)
    if not arm:
        print("ARM_NOT_FOUND", arm_name, flush=True)
        return None
    if not arm.animation_data:
        arm.animation_data_create()
    act = bpy.data.actions.get(action_name)
    arm.animation_data.action = act
    print("ACTION_SET", arm_name, action_name, bool(act), flush=True)
    return arm


def rescale_seated(prefix, target_h=1.22):
    objs = family(prefix)
    mn, mx = eval_bbox(objs)
    h = mx.z - mn.z
    f = target_h / h if h > 1e-6 else 1.0
    anchor = Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, 0.0))
    M = Matrix.Translation(anchor) @ Matrix.Diagonal((f, f, f, 1.0)) @ Matrix.Translation(-anchor)
    arm = bpy.data.objects.get(prefix + "_Armature")
    for o in objs + ([arm] if arm else []):
        o.matrix_world = M @ o.matrix_world
    print("RESCALED_SEATED", prefix, "h_before", round(h, 3), "factor", round(f, 3), flush=True)


def iris_material():
    m = bpy.data.materials.get("EyeIris_Dark")
    if m:
        return m
    m = bpy.data.materials.new("EyeIris_Dark")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.014, 0.005, 0.0025, 1.0)
    b.inputs["Roughness"].default_value = 0.18
    if "Specular IOR Level" in b.inputs:
        b.inputs["Specular IOR Level"].default_value = 0.9
    return m


def fix_static_eyes():
    eye_mat = make_eye_material()
    imat = iris_material()
    n = 0
    for ob in bpy.context.scene.objects:
        if ob.type != "MESH":
            continue
        me = ob.data
        lay = me.color_attributes.get("EyeCol") if hasattr(me, "color_attributes") else None
        if not lay:
            continue
        names = [mm.name if mm else None for mm in me.materials]
        if "EyeIris_Dark" in names:
            continue
        none_idx = {i for i, nm in enumerate(names) if nm is None}
        if "EyeMat_Gloss" in names:
            eye_idx = names.index("EyeMat_Gloss")
        else:
            me.materials.append(eye_mat)
            eye_idx = len(me.materials) - 1
        cols = np.empty((len(me.vertices), 4), dtype=np.float32)
        lay.data.foreach_get("color", cols.ravel())
        dark = cols[:, 0] < 0.45
        arr = np.empty(len(me.polygons), dtype=np.int32)
        changed = 0
        for p in me.polygons:
            arr[p.index] = p.material_index
            if p.material_index == eye_idx or p.material_index in none_idx:
                arr[p.index] = eye_idx
                if float(dark[list(p.vertices)].mean()) > 0.5:
                    changed += 1
                    arr[p.index] = -1  # placeholder -> iris after append
        me.materials.append(imat)
        iris_idx = len(me.materials) - 1
        arr[arr == -1] = iris_idx
        me.polygons.foreach_set("material_index", arr)
        n += 1
        print("STATIC_EYE_FIX", ob.name, "eye_idx", eye_idx, "iris_polys", changed, flush=True)
    print("STATIC_EYE_FIX_MESHES", n, flush=True)


def diag_render(name, loc, target, lens=40, frame=None):
    if frame is not None:
        bpy.context.scene.frame_set(frame)
    scene = bpy.context.scene
    cd = bpy.data.cameras.new(name)
    cam = bpy.data.objects.new(name, cd)
    scene.collection.objects.link(cam)
    cam.location = loc
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    cd.lens = lens
    scene.camera = cam
    scene.render.resolution_x = 1100
    scene.render.resolution_y = 750
    scene.render.filepath = r"C:\Users\User\StillPoint\devpost\blender\renders\\" + name + ".png"
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam, do_unlink=True)
    bpy.data.cameras.remove(cd)


def main():
    set_action("Teacher_Armature", "Idle")
    set_action("Cafeteria_Teacher_Armature", "Idle")
    for s in ("S1", "S2", "S3"):
        set_action(f"Cafeteria_Student_{s}_Armature", "Eat")
    bpy.context.scene.frame_set(0)
    for s in ("S1", "S2", "S3"):
        rescale_seated(f"Cafeteria_Student_{s}")
    fix_static_eyes()
    diag_render("diag12_court2", (8, 20.8, 3.4), (8, 27.5, 0.6), lens=32)
    diag_render("diag12_eat", (-13.4, -0.2, 1.5), (-15.8, 1.1, 0.85), frame=30)
    set_action("Teacher_Armature", "Talk")
    diag_render("diag12_talk", (1.9, 2.9, 1.5), (1.9, 4.7, 1.25), frame=18)
    set_action("Teacher_Armature", "Idle")
    bpy.context.scene.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
    bpy.ops.export_scene.gltf(
        filepath=GLB_OUT, export_format="GLB", export_yup=True, export_apply=False,
        export_cameras=False, export_lights=False, export_materials="EXPORT",
        export_image_format="JPEG", export_image_quality=60,
        export_animations=True, export_animation_mode="ACTIONS", export_force_sampling=True)
    print("ROUND12B_DONE MB=", round(os.path.getsize(GLB_OUT) / 1048576, 2), flush=True)


main()
