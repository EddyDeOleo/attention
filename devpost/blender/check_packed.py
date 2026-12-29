import bpy
total = 0
for img in bpy.data.images:
    packed = None
    try:
        packed = len(img.packed_file.data) if img.packed_file else 0
    except Exception as e:
        packed = -1
    total += max(packed or 0, 0)
    print("IMG", img.name, img.size[0], "x", img.size[1], "packedKB=", round((packed or 0) / 1024, 1), "filepath=", img.filepath)
print("PACKED_TOTAL_MB", round(total / 1048576, 2))
print("MATS", len(bpy.data.materials))
