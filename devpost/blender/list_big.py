import bpy, sys
path = sys.argv[sys.argv.index("--") + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=path)
for img in bpy.data.images:
    if max(img.size) > 512:
        print("BIG", img.name, img.size[0], img.size[1])
print("TOTAL_IMAGES", len(bpy.data.images))
