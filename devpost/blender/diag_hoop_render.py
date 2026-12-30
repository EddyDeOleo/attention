import bpy
import sys
import os
from mathutils import Vector

for gi, gp in enumerate((r"C:\Users\User\StillPoint\devpost\blender\downloads\hoop_1.glb", r"C:\Users\User\StillPoint\devpost\blender\downloads\hoop_2.glb"), 1):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=gp)
    scene = bpy.context.scene
    # ground
    bpy.ops.mesh.primitive_plane_add(size=20)
    ground = bpy.context.active_object
    ground.name = "Ground"
    # sun
    ld = bpy.data.lights.new("Sun", "SUN")
    ld.energy = 4
    lo = bpy.data.objects.new("Sun", ld)
    scene.collection.objects.link(lo)
    lo.rotation_euler = (0.9, 0.2, 0.6)
    # world
    w = bpy.data.worlds.new("W")
    scene.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.55, 0.65, 0.8, 1.0)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.7
    # camera front-right
    cd = bpy.data.cameras.new("C")
    cam = bpy.data.objects.new("C", cd)
    scene.collection.objects.link(cam)
    cam.location = (2.4, -3.0, 1.7)
    cam.rotation_euler = (Vector((0, 0, 0.95)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    cd.lens = 42
    scene.camera = cam
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 24
    scene.render.resolution_x = 800
    scene.render.resolution_y = 600
    scene.render.filepath = r"C:\Users\User\StillPoint\devpost\blender\renders\hoop_diag_" + str(gi) + ".png"
    bpy.ops.render.render(write_still=True)
    print("RENDERED", gi, os.path.exists(scene.render.filepath), flush=True)
print("HOOPRENDER_DONE", flush=True)
