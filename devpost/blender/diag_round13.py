import bpy
import sys
from mathutils import Vector

path = sys.argv[sys.argv.index("--") + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
# open the given blend instead of factory: handled by caller via --python-expr? use open_mainfile
bpy.ops.wm.open_mainfile(filepath=path)


def bbox(o):
    corners = [o.matrix_world @ Vector(c) for c in o.bound_box]
    mn = Vector((min(c.x for c in corners), min(c.y for c in corners), min(c.z for c in corners)))
    mx = Vector((max(c.x for c in corners), max(c.y for c in corners), max(c.z for c in corners)))
    return mn, mx


print("=== HOOP/Court objects ===", flush=True)
for o in bpy.context.scene.objects:
    ln = o.name.lower()
    if any(k in ln for k in ("hoop", "basket", "backboard", "rim_")):
        mn, mx = bbox(o)
        print("HOOPOBJ", o.type, o.name, "loc", tuple(round(float(v), 2) for v in o.location),
              "bb", tuple(round(float(v), 2) for v in mn), tuple(round(float(v), 2) for v in mx),
              "mats", [m.name if m else None for m in o.data.materials] if o.type == "MESH" else "-", flush=True)

print("=== Kinder shelf/books/walls ===", flush=True)
for o in bpy.context.scene.objects:
    ln = o.name.lower()
    if "kinder" in ln and any(k in ln for k in ("shelf", "book", "bin", "lunch", "box", "wall", "interior", "cubby", "cabinet")):
        mn, mx = bbox(o)
        print("KOBJ", o.type, o.name, "loc", tuple(round(float(v), 2) for v in o.location),
              "dim", tuple(round(float(v), 2) for v in o.dimensions),
              "bb", tuple(round(float(v), 2) for v in mn), tuple(round(float(v), 2) for v in mx), flush=True)

print("=== Standing student + nearby chairs ===", flush=True)
for o in bpy.context.scene.objects:
    if o.name.startswith("Cafeteria_Student_Standing"):
        mn, mx = bbox(o)
        print("STAND", o.name, "bb", tuple(round(float(v), 2) for v in mn), tuple(round(float(v), 2) for v in mx), flush=True)
# chairs near standing student: print all Cafeteria chair objects with bbox centers within 1.2m of standing center
target = None
for o in bpy.context.scene.objects:
    if o.name == "Cafeteria_Student_Standing":
        mn, mx = bbox(o)
        target = (mn + mx) / 2
if target:
    for o in bpy.context.scene.objects:
        ln = o.name.lower()
        if "chair" in ln and o.type == "MESH":
            mn, mx = bbox(o)
            c = (mn + mx) / 2
            if (c - target).length < 1.6:
                print("CHAIRNEAR", o.name, "c", tuple(round(float(v), 2) for v in c), "bb", tuple(round(float(v), 2) for v in mn), tuple(round(float(v), 2) for v in mx), flush=True)

print("=== Rigged bodies eye slots ===", flush=True)
for name in ("Teacher", "Cafeteria_Teacher", "Cafeteria_Student_S1", "Cafeteria_Student_S2", "Cafeteria_Student_S3"):
    o = bpy.data.objects.get(name)
    if not o:
        print("MISSING", name, flush=True)
        continue
    me = o.data
    print("BODY", name, "data", me.name, "mats", [m.name if m else None for m in me.materials],
          "uvlayers", [l.name for l in me.uv_layers], "verts", len(me.vertices), flush=True)
    arm = None
    for m in o.modifiers:
        if m.type == "ARMATURE":
            arm = m.object
    if arm and arm.animation_data:
        nla = [(t.name, t.mute, [(s.name, s.mute) for s in t.strips]) for t in arm.animation_data.nla_tracks]
        print(" ARM", arm.name, "nla", nla, "act", arm.animation_data.action.name if arm.animation_data.action else None, flush=True)
print("DIAG13_DONE", flush=True)
