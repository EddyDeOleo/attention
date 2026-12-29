import json, urllib.request

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "StillPoint-build/1.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)

ids = ["plastered_wall", "blue_plaster_weathered", "concrete_pavement",
       "corrugated_iron", "leafy_grass", "farm_soil", "metal_plate_02",
       "kiara_3_morning", "hausdorf_clear_sky", "island_tree_01",
       "island_tree_02", "island_tree_03", "jacaranda_tree", "shrub_01",
       "shrub_03", "tree_small_02"]
for i in ids:
    try:
        d = get(f"https://api.polyhaven.com/files/{i}")
        print("===", i)
        print("   keys:", list(d.keys())[:8])
        # texture-style
        for k, v in list(d.items())[:6]:
            if isinstance(v, dict):
                sizes = list(v.keys())
                print("   ", k, "->", sizes[:6])
                for s in sizes[:3]:
                    vv = v.get(s)
                    if isinstance(vv, dict):
                        print("      ", s, list(vv.items())[:2])
        # model-style nested
        for k, v in d.items():
            if isinstance(v, dict) and k not in ("diffuse", "roughness", "normal", "ao", "arm"):
                sub = list(v.keys())[:5]
                print("   *", k, sub)
    except Exception as e:
        print("===", i, "FAIL", e)
