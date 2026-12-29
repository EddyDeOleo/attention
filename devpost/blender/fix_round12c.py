import bpy
import os
from mathutils import Vector, Matrix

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


def assign_action(arm, action_name):
    act = bpy.data.actions.get(action_name)
    if not act:
        print("ACTION_MISSING", action_name, flush=True)
        return
    if not arm.animation_data:
        arm.animation_data_create()
    arm.animation_data.action = act
    slots = list(getattr(act, "slots", []))
    print("ACTION_SLOTS", action_name, len(slots), [getattr(s, "name_display", "?") for s in slots], flush=True)
    if slots:
        try:
            arm.animation_data.action_slot = slots[0]
            print("SLOT_SET", action_name, slots[0].name_display, flush=True)
        except Exception as e:
            print("SLOT_FAIL", action_name, repr(e), flush=True)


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
    arms = {
        "Cafeteria_Student_S1_Armature": "Eat",
        "Cafeteria_Student_S2_Armature": "Eat",
        "Cafeteria_Student_S3_Armature": "Eat",
        "Teacher_Armature": "Idle",
        "Cafeteria_Teacher_Armature": "Idle",
    }
    for aname, act in arms.items():
        arm = bpy.data.objects.get(aname)
        if arm:
            assign_action(arm, act)
        else:
            print("ARM_NOT_FOUND", aname, flush=True)
    bpy.context.scene.frame_set(0)
    # verify + rescale seated by posed height
    for prefix in ("Cafeteria_Student_S1", "Cafeteria_Student_S2", "Cafeteria_Student_S3"):
        objs = family(prefix)
        mn, mx = eval_bbox(objs)
        h = mx.z - mn.z
        print("POSED_BBOX", prefix, "h", round(h, 3), "mn", tuple(round(float(v), 2) for v in mn), "mx", tuple(round(float(v), 2) for v in mx), flush=True)
        f = 1.22 / h if h > 1e-6 else 1.0
        anchor = Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, 0.0))
        M = Matrix.Translation(anchor) @ Matrix.Diagonal((f, f, f, 1.0)) @ Matrix.Translation(-anchor)
        arm = bpy.data.objects.get(prefix + "_Armature")
        for o in objs + ([arm] if arm else []):
            o.matrix_world = M @ o.matrix_world
        print("RESCALED2", prefix, "factor", round(f, 3), flush=True)
    # teacher world center for diag placement
    tmn, tmx = eval_bbox(family("Teacher"))
    tc = (tmn + tmx) / 2
    print("TEACHER_CENTER", tuple(round(float(v), 2) for v in tc), "h", round(tmx.z - tmn.z, 2), flush=True)
    diag_render("diag12_eat2", (-13.2, -0.4, 1.5), (-15.8, 1.1, 0.85), frame=30)
    assign_action(bpy.data.objects["Teacher_Armature"], "Talk")
    diag_render("diag12_talk2", (tc.x, tc.y - 2.6, 1.5), (tc.x, tc.y, 1.25), frame=18)
    assign_action(bpy.data.objects["Teacher_Armature"], "Idle")
    bpy.context.scene.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
    bpy.ops.export_scene.gltf(
        filepath=GLB_OUT, export_format="GLB", export_yup=True, export_apply=False,
        export_cameras=False, export_lights=False, export_materials="EXPORT",
        export_image_format="JPEG", export_image_quality=60,
        export_animations=True, export_animation_mode="ACTIONS", export_force_sampling=True)
    print("ROUND12C_DONE MB=", round(os.path.getsize(GLB_OUT) / 1048576, 2), flush=True)


main()
