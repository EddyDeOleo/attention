import bpy
from mathutils import Vector, Quaternion

scene = bpy.context.scene
arm = bpy.data.objects["Cafeteria_Student_S3_Armature"]
pb_ua = arm.pose.bones["upperarm_r"]
pb_la = arm.pose.bones["lowerarm_r"]
pb_cl = arm.pose.bones["clavicle_r"]
pb_hd = arm.pose.bones["hand_r"]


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


best = (9.9, None)
for ua_ang in (0.6, 0.9, 1.2):
    for la_axis_i, la_axis in enumerate(((1, 0, 0), (0, 1, 0), (0, 0, 1))):
        for la_ang in (-0.9, -0.6, -0.3, 0.3, 0.6, 0.9):
            reset()
            pb_ua.rotation_quaternion = Quaternion((1, 0, 0), ua_ang) @ pb_ua.rotation_quaternion
            pb_la.rotation_quaternion = Quaternion(la_axis, la_ang) @ pb_la.rotation_quaternion
            hw, mouth, d = evaluate()
            if d < best[0]:
                best = (d, (ua_ang, la_axis_i, la_ang, tuple(round(float(v), 3) for v in hw)))
    reset()
    pb_ua.rotation_quaternion = Quaternion((1, 0, 0), ua_ang) @ pb_ua.rotation_quaternion
    hw, mouth, d = evaluate()
    print("UA_ONLY", ua_ang, "dist", round(d, 4), "hand", tuple(round(float(v), 3) for v in hw), flush=True)
print("BEST_COMBO", best, flush=True)
reset()
