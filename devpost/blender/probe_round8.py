import bpy

for o in bpy.context.scene.objects:
    if "kinder" in o.name.lower():
        print("KINDER_OBJ", o.name, o.type,
              "loc", tuple(round(float(v), 2) for v in o.location),
              "dims", tuple(round(float(v), 2) for v in o.dimensions),
              "mesh", o.data.name if o.type == "MESH" else "-", flush=True)
for nm in ("Doors_All", "WindowFrames_All", "WindowGlass_All"):
    o = bpy.data.objects.get(nm)
    print("JOINED", nm, "polys=", len(o.data.polygons) if o else None, flush=True)
print("PROBE8_DONE", flush=True)
