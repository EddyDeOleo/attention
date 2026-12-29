import bpy
from mathutils import Vector

base = r"C:\Users\User\StillPoint\devpost\blender\downloads"

def report(tag):
    objs = [o for o in bpy.context.scene.objects]
    print("PROBE", tag, "objects:", len(objs))
    for o in objs:
        if o.type == "MESH":
            mats = [m.name if m else None for m in o.data.materials]
            print("  MESH", o.name, "polys=", len(o.data.polygons), "dims=",
                  tuple(round(float(v), 2) for v in o.dimensions), "mats=", mats)
        elif o.type == "ARMATURE":
            print("  ARM", o.name, "bones=", len(o.data.bones))
    print("  ACTIONS:", [a.name for a in bpy.data.actions][:20])
    print("  MATERIALS:", [m.name for m in bpy.data.materials][:30])

# tree01 (may be heavy)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=base + r"\models\island_tree_01_1k.gltf")
report("TREE01")
for img in bpy.data.images:
    print("  IMG", img.name, img.size[0], img.size[1])

# human fbx
bpy.ops.wm.read_factory_settings(use_empty=True)
fbx = base + r"\quaternius\Ultimate Animated Character Pack - Nov 2019\FBX\Casual_Male.fbx"
bpy.ops.import_scene.fbx(filepath=fbx)
report("CASUAL_MALE")
for arm in [o for o in bpy.context.scene.objects if o.type == "ARMATURE"]:
    if arm.animation_data and arm.animation_data.action:
        print("  ARM ACTION:", arm.animation_data.action.name)
