import bpy
import os
from mathutils import Vector

RIG = r"C:\Users\User\StillPoint\devpost\blender\downloads\mpfb_rigged"


def import_tpl(fname):
    before = set(bpy.context.scene.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(RIG, fname))
    return [o for o in bpy.context.scene.objects if o not in before]


def clear_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete()


def bone_world(arm, dg, name):
    ev = arm.evaluated_get(dg)
    pb = ev.pose.bones[name]
    return ev.matrix_world @ pb.head


def set_pose(arm, rots):
    pb = arm.pose.bones
    for bn in ("upperarm_r", "lowerarm_r", "upperarm_l", "lowerarm_l", "thigh_r", "thigh_l", "calf_r", "calf_l", "head", "spine_02"):
        if bn in pb:
            pb[bn].rotation_mode = "XYZ"
            pb[bn].rotation_euler = (0, 0, 0)
    if "pelvis" in pb:
        pb["pelvis"].location = (0, 0, 0)
    for bn, rot in rots.items():
        pb[bn].rotation_mode = "XYZ"
        pb[bn].rotation_euler = rot


# seated male: seated base fixed, scan lowerarm_r X x upperarm_r Z
clear_scene()
objs = import_tpl("student_seated_male_rigged.glb")
arm = next(o for o in objs if o.type == "ARMATURE")
base = {"upperarm_l": (0, 0, -0.75), "lowerarm_l": (-0.85, 0, 0),
        "thigh_r": (-1.5, 0, 0), "thigh_l": (-1.5, 0, 0),
        "calf_r": (1.5, 0, 0), "calf_l": (1.5, 0, 0)}
if "pelvis" in arm.pose.bones:
    arm.pose.bones["pelvis"].location = (0, 0.06, -0.42)
print("SEATED_SCAN (ua_z, la_x) -> hand-head offset, dist_to_mouth(est head+ (0,-0.09,-0.06))", flush=True)
mouth_off = Vector((0, -0.09, -0.06))
best = []
for ua_z in (0.75, 0.45):
    for la_x in (-2.2, -1.6, -0.85, -0.3, 0.3, 0.8, 1.2, 1.6):
        rots = dict(base)
        rots["upperarm_r"] = (0, 0, ua_z)
        rots["lowerarm_r"] = (la_x, 0, 0)
        set_pose(arm, rots)
        if "pelvis" in arm.pose.bones:
            arm.pose.bones["pelvis"].location = (0, 0.06, -0.42)
        dg = bpy.context.evaluated_depsgraph_get()
        hp = bone_world(arm, dg, "hand_r")
        hd = bone_world(arm, dg, "head")
        off = hp - hd
        d = (hp - (hd + mouth_off)).length
        best.append((d, ua_z, la_x))
        print("SCAN_EAT", ua_z, la_x, "off", tuple(round(float(v), 2) for v in off), "dist", round(d, 3), flush=True)
best.sort()
print("BEST_EAT", best[:3], flush=True)

# teacher standing: scan gesture combos (hand height + forward)
clear_scene()
objs = import_tpl("teacher_rigged.glb")
arm = next(o for o in objs if o.type == "ARMATURE")
print("TALK_SCAN (ua_z, la_x) -> hand offset from head", flush=True)
best2 = []
for ua_z in (0.75, 0.45, 0.2, 0.0):
    for la_x in (-0.85, -1.5, -2.0):
        set_pose(arm, {"upperarm_l": (0, 0, -0.75), "lowerarm_l": (-0.85, 0, 0),
                       "upperarm_r": (0, 0, ua_z), "lowerarm_r": (la_x, 0, 0)})
        dg = bpy.context.evaluated_depsgraph_get()
        hp = bone_world(arm, dg, "hand_r")
        hd = bone_world(arm, dg, "head")
        off = hp - hd
        # want hand ~0.45 below head, 0.35 forward (-Y is facing), near center x
        score = abs(off.z + 0.45) + abs(off.y + 0.35) * 1.5 + abs(off.x + 0.10)
        best2.append((score, ua_z, la_x))
        print("SCAN_TALK", ua_z, la_x, "off", tuple(round(float(v), 2) for v in off), "score", round(score, 3), flush=True)
best2.sort()
print("BEST_TALK", best2[:3], flush=True)
print("PROBE_ANIM_DONE", flush=True)
