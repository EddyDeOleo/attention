import bpy
import math
from mathutils import Vector

scene = bpy.context.scene
arm = bpy.data.objects["Cafeteria_Student_S3_Armature"]
scene.frame_set(36)
bpy.context.view_layer.update()


def evaluate():
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    ev = arm.evaluated_get(dg)
    hand = ev.pose.bones["hand_r"]
    head = ev.pose.bones["head"]
    hw = ev.matrix_world @ hand.matrix.translation
    headw = ev.matrix_world @ head.matrix.translation
    # mouth approx: head bone origin + forward (head bone -Y? use head matrix Y axis) *0.10, down a bit
    fwd = (ev.matrix_world.to_3x3() @ head.matrix.to_3x3() @ Vector((0, -1, 0))).normalized()
    mouth = headw + fwd * 0.10 + Vector((0, 0, -0.06))
    return hw, mouth, (hw - mouth).length


base_hw, base_mouth, base_d = evaluate()
print("BASE36 hand", tuple(round(float(v), 3) for v in base_hw), "mouth", tuple(round(float(v), 3) for v in base_mouth), "dist", round(base_d, 4), flush=True)
pb_la = arm.pose.bones["lowerarm_r"]
pb_ua = arm.pose.bones["upperarm_r"]
pb_cl = arm.pose.bones["clavicle_r"]
print("MODES la", pb_la.rotation_mode, "ua", pb_ua.rotation_mode, "cl", pb_cl.rotation_mode, flush=True)
print("BASE_ROT la", tuple(round(float(v), 3) for v in pb_la.rotation_euler), "ua", tuple(round(float(v), 3) for v in pb_ua.rotation_euler), flush=True)
best = (base_d, 0.0, 0.0, 0.0)
for adx in (0.2, 0.4, 0.6, 0.8, 1.0):
    for alz in (0.0, 0.3, 0.6):
        for alz2 in (0.0,):
            pb_la.rotation_euler.x = arm.pose.bones["lowerarm_r"].rotation_euler.x  # noop placeholder
            # read current evaluated-pose values from action by resetting below
            scene.frame_set(36)
            bpy.context.view_layer.update()
            pb_la.rotation_euler.x += adx
            pb_ua.rotation_euler.z += alz
            pb_cl.rotation_euler.z += alz2
            hw, mouth, d = evaluate()
            print("TRY la_x+", adx, "ua_z+", alz, "dist", round(d, 4), "hand", tuple(round(float(v), 2) for v in hw), flush=True)
            if d < best[0]:
                best = (d, adx, alz, alz2)
print("BEST", best, flush=True)
scene.frame_set(36)
