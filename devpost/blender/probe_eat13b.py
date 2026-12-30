import bpy
import math
from mathutils import Vector, Quaternion

scene = bpy.context.scene
arm = bpy.data.objects["Cafeteria_Student_S3_Armature"]


def evaluate():
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    ev = arm.evaluated_get(dg)
    hand = ev.pose.bones["hand_r"]
    head = ev.pose.bones["head"]
    hw = ev.matrix_world @ hand.matrix.translation
    headw = ev.matrix_world @ head.matrix.translation
    fwd = (ev.matrix_world.to_3x3() @ head.matrix.to_3x3() @ Vector((0, -1, 0))).normalized()
    mouth = headw + fwd * 0.10 + Vector((0, 0, -0.06))
    return hw, mouth, (hw - mouth).length


def reset():
    scene.frame_set(36)
    bpy.context.view_layer.update()


reset()
hw, mouth, d0 = evaluate()
print("BASE dist", round(d0, 4), "hand", tuple(round(float(v), 3) for v in hw), "mouth", tuple(round(float(v), 3) for v in mouth), flush=True)
best = (d0, "none", 0.0, 0.0)
for bone_name in ("lowerarm_r", "upperarm_r", "clavicle_r"):
    pb = arm.pose.bones[bone_name]
    for axis_i, axis in enumerate(((1, 0, 0), (0, 1, 0), (0, 0, 1))):
        for ang in (-0.9, -0.6, -0.3, 0.3, 0.6, 0.9):
            reset()
            dq = Quaternion(axis, ang)
            pb.rotation_quaternion = dq @ pb.rotation_quaternion
            hw, mouth, d = evaluate()
            print("TRY", bone_name, "axis", axis_i, "ang", ang, "dist", round(d, 4), "hand", tuple(round(float(v), 2) for v in hw), flush=True)
            if d < best[0]:
                best = (d, bone_name, axis_i, ang)
print("BEST", best, flush=True)
reset()
