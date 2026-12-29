import json, os, urllib.request

BASE = r"C:\Users\User\StillPoint\devpost\blender\downloads\models_ph"
IDS = ["wooden_bowl_02", "wooden_spoon", "food_apple_01", "bananas", "carved_wooden_plate", "Shelf_01"]
os.makedirs(BASE, exist_ok=True)
for mid in IDS:
    try:
        with urllib.request.urlopen(f"https://api.polyhaven.com/files/{mid}", timeout=60) as r:
            data = json.load(r)
        inc = data["gltf"]["1k"]["gltf"]["include"]
        outdir = os.path.join(BASE, mid)
        os.makedirs(outdir, exist_ok=True)
        for rel, meta in inc.items():
            dest = os.path.join(outdir, rel.replace("/", os.sep))
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            if not os.path.exists(dest):
                urllib.request.urlretrieve(meta["url"], dest)
            print("OK", mid, rel, flush=True)
    except Exception as e:
        print("FAIL", mid, repr(e), flush=True)
print("DL_PH_DONE", flush=True)
