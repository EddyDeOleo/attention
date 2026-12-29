import bpy
import os
from mathutils import Vector
import numpy as np

exec(open(r"C:\Users\User\StillPoint\devpost\blender\apply_humans.py").read().split("\ndef main")[0])

BLEND_OUT = r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia_upgraded.blend"
GLB_OUT = r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia.glb"
CHARS = [
    ("Teacher", "#9C6B43", "#F2EFE9", "#232A36", "#241A12"),
    ("Cafeteria_Teacher", "#9C6B43", "#F2EFE9", "#232A36", "#241A12"),
    ("Cafeteria_Student_S1", "#7A4B2A", "#73B8D4", "#1B2A4A", "#241A12"),
    ("Cafeteria_Student_S2", "#8A5A38", "#73B8D4", "#1B2A4A", "#241A12"),
    ("Cafeteria_Student_S3", "#8A5A38", "#73B8D4", "#1B2A4A", "#7A5636"),
]


def family(prefix):
    return [o for o in bpy.context.scene.objects if o.name == prefix or o.name.startswith(prefix + ".")]


def role_of(ob):
    dn = ob.data.name.lower()
    if "casualsuit" in dn:
        return "suit"
    if "shoes" in dn:
        return "shoes"
    if "ponytail" in dn or "short" in dn or "hair" in dn:
        return "hair"
    return "body"


def retint_characters():
    for prefix, skin_hex, top_hex, bottom_hex, hair_hex in CHARS:
        objs = family(prefix)
        top = flat_mat(top_name_for(prefix, top_hex), top_hex, 0.7)
        bottom = flat_mat(bottom_name_for(prefix, bottom_hex), bottom_hex, 0.75)
        shoe_m = flat_mat("Uniform_Shoes", "#26221F", 0.5)
        hair_m = flat_mat("Hair_" + hair_hex.strip("#"), hair_hex, 0.8)
        skin_m = flat_mat("FlatSkin_" + skin_hex.strip("#"), skin_hex, 0.55)
        # waist split in world space over whole family
        mn, mx = group_bbox(objs)
        H = mx.z - mn.z
        waist = mn.z + 0.52 * H
        cx = (mn.x + mx.x) / 2
        for o in objs:
            r = role_of(o)
            if r == "suit":
                o.data = o.data.copy()
                o.data.materials.clear()
                o.data.materials.append(top)
                o.data.materials.append(bottom)
                mw = o.matrix_world
                for p in o.data.polygons:
                    cw = mw @ p.center
                    side_arm = abs(cw.x - cx) > 0.24 * H and cw.z > mn.z + 0.40 * H
                    p.material_index = 0 if (cw.z >= waist or side_arm) else 1
            elif r == "shoes":
                o.data = o.data.copy()
                o.data.materials.clear()
                o.data.materials.append(shoe_m)
            elif r == "hair":
                o.data = o.data.copy()
                o.data.materials.clear()
                o.data.materials.append(hair_m)
            else:
                if o.data.materials:
                    o.data.materials[0] = skin_m
                else:
                    o.data.materials.append(skin_m)
            print("RETINT", prefix, o.name, r, o.data.name, flush=True)


def top_name_for(prefix, hexcol):
    return "Teacher_White" if "Teacher" in prefix and "Student" not in prefix else "Uniform_Sky"


def bottom_name_for(prefix, hexcol):
    return "Teacher_Pants" if "Teacher" in prefix and "Student" not in prefix else "Uniform_Navy"


def probe_pose():
    arm = bpy.data.objects.get("Cafeteria_Student_S3_Armature")
    body = next((o for o in family("Cafeteria_Student_S3") if role_of(o) == "body"), None)
    print("PROBE_ARM", arm.name if arm else None, "parent", body.parent.name if body and body.parent else None, flush=True)
    print("PROBE_MODS", [(m.type, getattr(m, "object", None).name if getattr(m, "object", None) else None) for m in body.modifiers], flush=True)
    print("PROBE_VGROUPS", len(body.vertex_groups), [g.name for g in body.vertex_groups[:4]], flush=True)
    ad = arm.animation_data if arm else None
    print("PROBE_ACTION", ad.action.name if ad and ad.action else None,
          "slot", ad.action_slot.name_display if ad and getattr(ad, "action_slot", None) else None, flush=True)
    for fr in (0, 30):
        bpy.context.scene.frame_set(fr)
        dg = bpy.context.evaluated_depsgraph_get()
        ev_arm = arm.evaluated_get(dg)
        pb = ev_arm.pose.bones.get("thigh_r")
        print("PROBE_THIGH", fr, tuple(round(float(v), 3) for v in pb.rotation_euler) if pb else None, flush=True)
        ev_body = body.evaluated_get(dg)
        zs = [v.co.z for v in ev_body.data.vertices[:50]]
        print("PROBE_VERTS", fr, "sample_z", round(min(zs), 2), round(max(zs), 2), flush=True)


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
    retint_characters()
    probe_pose()
    diag_render("diag12_eat3", (-13.0, -2.6, 1.4), (-15.3, -1.1, 0.8), frame=30)
    arm = bpy.data.objects.get("Teacher_Armature")
    if arm and arm.animation_data:
        act = bpy.data.actions.get("Talk")
        arm.animation_data.action = act
        slots = list(getattr(act, "slots", []))
        if slots:
            arm.animation_data.action_slot = slots[0]
    diag_render("diag12_talk3", (1.9, -5.9, 1.5), (1.9, -3.29, 1.25), frame=18)
    if arm and arm.animation_data:
        act = bpy.data.actions.get("Idle")
        arm.animation_data.action = act
        slots = list(getattr(act, "slots", []))
        if slots:
            arm.animation_data.action_slot = slots[0]
    bpy.context.scene.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
    bpy.ops.export_scene.gltf(
        filepath=GLB_OUT, export_format="GLB", export_yup=True, export_apply=False,
        export_cameras=False, export_lights=False, export_materials="EXPORT",
        export_image_format="JPEG", export_image_quality=60,
        export_animations=True, export_animation_mode="ACTIONS", export_force_sampling=True)
    print("ROUND12D_DONE MB=", round(os.path.getsize(GLB_OUT) / 1048576, 2), flush=True)


main()
