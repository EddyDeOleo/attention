import bpy
from mathutils import Vector

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=r"C:\Users\User\StillPoint\devpost\blender\downloads\models_ph\Shelf_01\Shelf_01.gltf")
objs = [o for o in bpy.context.scene.objects if o.type == "MESH"]
for o in objs:
    cs = [o.matrix_world @ Vector(c) for c in o.bound_box]
    mn = Vector((min(c.x for c in cs), min(c.y for c in cs), min(c.z for c in cs)))
    mx = Vector((max(c.x for c in cs), max(c.y for c in cs), max(c.z for c in cs)))
    print("SHELF_OBJ", o.name, "size", tuple(round(float(mx[i] - mn[i]), 3) for i in range(3)),
          "min", tuple(round(float(v), 3) for v in mn), flush=True)
scene = bpy.context.scene
sun_data = bpy.data.lights.new("S", "SUN")
sun = bpy.data.objects.new("S", sun_data)
scene.collection.objects.link(sun)
sun.rotation_euler = (Vector((0.5, -0.4, -1)).to_track_quat("-Z", "Y")).to_euler()
world = bpy.data.worlds.new("W")
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[1].default_value = 1.2
scene.render.engine = "BLENDER_EEVEE"
scene.render.image_settings.file_format = "PNG"
for label, loc in (("shelf_diag_front", (0, -2.2, 0.9)), ("shelf_diag_side", (2.2, 0, 0.9))):
    cd = bpy.data.cameras.new(label)
    cam = bpy.data.objects.new(label, cd)
    scene.collection.objects.link(cam)
    cam.location = loc
    d = Vector((0, 0, 0.6)) - Vector(loc)
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam
    scene.render.resolution_x = 700
    scene.render.resolution_y = 700
    scene.render.filepath = rf"C:\Users\User\StillPoint\devpost\blender\renders\{label}.png"
    bpy.ops.render.render(write_still=True)
    print("SHELF_DIAG_RENDERED", label, flush=True)
