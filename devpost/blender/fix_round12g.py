import bpy
import os
from mathutils import Vector, Matrix
import numpy as np

BLEND_OUT = r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia_upgraded.blend"
GLB_OUT = r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia.glb"
# old static posed bottom-centers (Blender m) from Lens round-11 bounds
TARGETS = {
    "Cafeteria_Student_S1": Vector((-9.55, 3.70, 0.14)),
    "Cafeteria_Student_S2": Vector((-10.85, 5.90, 0.16)),
    "Cafeteria_Student_S3": Vector((-15.21, -1.10, 0.15)),
}


def family(prefix):
    return [o for o in bpy.context.scene.objects if o.name == prefix or o.name.startswith(prefix + ".")]


def verts_bbox(objs):
    dg = bpy.context.evaluated_depsgraph_get()
    mn = Vector((1e9, 1e9, 1e9))
    mx = Vector((-1e9, -1e9, -1e9))
    for o in objs:
        if o.type != "MESH":
            continue
        ev = o.evaluated_get(dg)
        mw = ev.matrix_world
        for v in ev.data.vertices:
            w = mw @ v.co
            mn = Vector((min(mn.x, w.x), min(mn.y, w.y), min(mn.z, w.z)))
            mx = Vector((max(mx.x, w.x), max(mx.y, w.y), max(mx.z, w.z)))
    return mn, mx


def clone_action_for(arm, src_action, new_name):
    act = src_action.copy()
    act.name = new_name
    slots = list(getattr(act, "slots", []))
    renamed = False
    for s in slots:
        try:
            s.name_display = arm.data.name
            renamed = True
        except Exception as e:
            print("SLOT_RENAME_FAIL", new_name, repr(e), flush=True)
    if not arm.animation_data:
        arm.animation_data_create()
    arm.animation_data.action = act
    if slots:
        try:
            arm.animation_data.action_slot = slots[0]
        except Exception:
            pass
    print("CLONED_ACTION", new_name, "slot_renamed", renamed, "dataname", arm.data.name, flush=True)
    return act


def align_seated():
    src_eat = bpy.data.actions.get("Eat.002") or bpy.data.actions.get("Eat")
    src_eat_f = bpy.data.actions.get("Eat.003") or bpy.data.actions.get("Eat.001")
    for prefix, target in TARGETS.items():
        arm = bpy.data.objects.get(prefix + "_Armature")
        if not arm:
            print("ARM_MISSING", prefix, flush=True)
            continue
        src = src_eat_f if prefix.endswith("S3") else src_eat
        clone_action_for(arm, src, prefix + "_Eat")
        bpy.context.scene.frame_set(0)
        bpy.context.view_layer.update()
        objs = family(prefix)
        mn, mx = verts_bbox(objs)
        bc = Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, mn.z))
        delta = target - bc
        print("ALIGN", prefix, "posed_bc", tuple(round(float(v), 2) for v in bc), "delta", tuple(round(float(v), 2) for v in delta), flush=True)
        M = Matrix.Translation(delta)
        for o in objs + [arm]:
            o.matrix_world = M @ o.matrix_world


def iris_reclassify():
    n = 0
    for ob in bpy.context.scene.objects:
        if ob.type != "MESH":
            continue
        me = ob.data
        lay = me.color_attributes.get("EyeCol") if hasattr(me, "color_attributes") else None
        if not lay:
            continue
        names = [mm.name if mm else None for mm in me.materials]
        if "EyeIris_Dark" not in names or "EyeMat_Gloss" not in names:
            continue
        eye_idx = names.index("EyeMat_Gloss")
        iris_idx = names.index("EyeIris_Dark")
        cols = np.empty((len(me.vertices), 4), dtype=np.float32)
        lay.data.foreach_get("color", cols.ravel())
        dark = cols[:, 0] < 0.45
        arr = np.empty(len(me.polygons), dtype=np.int32)
        changed = 0
        for p in me.polygons:
            arr[p.index] = p.material_index
            if p.material_index == eye_idx and float(dark[list(p.vertices)].mean()) > 0.2:
                arr[p.index] = iris_idx
                changed += 1
        if changed:
            me.polygons.foreach_set("material_index", arr)
            n += 1
            print("IRIS_RECLASS", ob.name, changed, flush=True)
    print("IRIS_RECLASS_MESHES", n, flush=True)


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
    align_seated()
    iris_reclassify()
    diag_render("diag12_s1", (-7.6, 4.4, 1.35), (-9.55, 3.7, 0.85), frame=30)
    bpy.context.scene.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
    bpy.ops.export_scene.gltf(
        filepath=GLB_OUT, export_format="GLB", export_yup=True, export_apply=False,
        export_cameras=False, export_lights=False, export_materials="EXPORT",
        export_image_format="JPEG", export_image_quality=60,
        export_animations=True, export_animation_mode="ACTIONS", export_force_sampling=True)
    print("ROUND12G_DONE MB=", round(os.path.getsize(GLB_OUT) / 1048576, 2), flush=True)


main()
