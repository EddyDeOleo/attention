import json, os, urllib.request, zipfile, io

BASE = r"C:\Users\User\StillPoint\devpost\blender\downloads"
os.makedirs(BASE, exist_ok=True)
HDR = {"User-Agent": "StillPoint-build/1.0"}


def get_json(url):
    req = urllib.request.Request(url, headers=HDR)
    with urllib.request.urlopen(req, timeout=90) as r:
        return json.load(r)


def download(url, dest):
    if os.path.exists(dest) and os.path.getsize(dest) > 1000:
        print("SKIP", dest, os.path.getsize(dest))
        return dest
    req = urllib.request.Request(url, headers=HDR)
    with urllib.request.urlopen(req, timeout=300) as r, open(dest, "wb") as f:
        while True:
            chunk = r.read(1 << 20)
            if not chunk:
                break
            f.write(chunk)
    print("GOT", dest, os.path.getsize(dest))
    return dest


def ph_texture(asset, outdir):
    d = get_json(f"https://api.polyhaven.com/files/{asset}")
    os.makedirs(outdir, exist_ok=True)
    got = []
    for key, suffix in (("Diffuse", "diff"), ("Rough", "rough"), ("nor_gl", "nor")):
        try:
            entry = d[key]["1k"]["jpg"]
            url = entry["url"]
        except Exception as e:
            print("MISS", asset, key, e)
            continue
        dest = os.path.join(outdir, f"{asset}_{suffix}_1k.jpg")
        download(url, dest)
        got.append(dest)
    return got


def ph_hdri(asset, outdir, size="2k"):
    d = get_json(f"https://api.polyhaven.com/files/{asset}")
    try:
        url = d["hdri"][size]["hdr"]["url"]
    except Exception:
        url = d["hdri"]["1k"]["hdr"]["url"]
        size = "1k"
    dest = os.path.join(outdir, f"{asset}_{size}.hdr")
    download(url, dest)
    return dest


def ph_model(asset, outdir):
    d = get_json(f"https://api.polyhaven.com/files/{asset}")
    print(asset, "model keys:", list(d.keys()))
    os.makedirs(outdir, exist_ok=True)
    # prefer gltf 1k zip (contains .gltf + bin + textures), else fbx, else blend
    for fmt in ("gltf", "fbx", "blend"):
        if fmt not in d:
            continue
        for size in ("1k", "2k"):
            if size not in d[fmt]:
                continue
            entry = d[fmt][size]
            fmtkey = list(entry.keys())[0]
            info = entry[fmtkey]
            url = info.get("url")
            if not url:
                continue
            ext = url.rsplit(".", 1)[-1].split("?")[0]
            dest = os.path.join(outdir, f"{asset}_{size}.{ext}")
            try:
                download(url, dest)
                inc = info.get("include") or {}
                for rel, sub in inc.items():
                    subdest = os.path.join(outdir, asset, os.path.basename(rel))
                    os.makedirs(os.path.dirname(subdest), exist_ok=True)
                    try:
                        download(sub["url"], subdest)
                    except Exception as e:
                        print("  include FAIL", rel, e)
                return dest
            except Exception as e:
                print("  model dl FAIL", fmt, size, e)
    print("NO MODEL FILE for", asset)
    return None


manifest = {}
for asset in ["plastered_wall", "blue_plaster_weathered", "concrete_pavement",
              "corrugated_iron", "leafy_grass", "farm_soil", "metal_plate_02"]:
    try:
        manifest[asset] = ph_texture(asset, os.path.join(BASE, "textures", asset))
    except Exception as e:
        print("TEXTURE FAIL", asset, e)
        manifest[asset] = []

try:
    manifest["hdri_kiara"] = ph_hdri("kiara_3_morning", os.path.join(BASE, "hdri"))
except Exception as e:
    print("HDRI FAIL", e)

for asset in ["island_tree_01", "island_tree_02", "jacaranda_tree", "shrub_01", "shrub_03"]:
    try:
        manifest[asset] = ph_model(asset, os.path.join(BASE, "models"))
    except Exception as e:
        print("MODEL FAIL", asset, e)

try:
    manifest["bus_mint"] = download(
        "https://mint.gg/free-3d-models/download/yellow-school-bus.glb",
        os.path.join(BASE, "models", "yellow_school_bus_mint.glb"))
except Exception as e:
    print("BUS FAIL", e)

try:
    zpath = download(
        "https://opengameart.org/sites/default/files/ultimate_animated_character_pack_by_quaternius.zip",
        os.path.join(BASE, "quaternius_characters.zip"))
    outd = os.path.join(BASE, "quaternius")
    os.makedirs(outd, exist_ok=True)
    with zipfile.ZipFile(zpath) as z:
        names = z.namelist()
        print("HUMANS zip entries:", len(names))
        z.extractall(outd)
    manifest["humans"] = outd
except Exception as e:
    print("HUMANS FAIL", e)

with open(os.path.join(BASE, "manifest.json"), "w") as f:
    json.dump(manifest, f, indent=1, default=str)
print("DOWNLOADS_DONE")
