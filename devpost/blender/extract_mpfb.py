import zipfile, os

zpath = r"C:\Users\User\StillPoint\devpost\blender\downloads\mpfb\system_assets.zip"
out = r"C:\Users\User\StillPoint\devpost\blender\downloads\mpfb\assets"
os.makedirs(out, exist_ok=True)
with zipfile.ZipFile(zpath) as z:
    names = z.namelist()
    print("entries:", len(names))
    print("top sample:", names[:5])
    for n in names:
        ln = n.lower()
        if any(k in ln for k in ("shirt", "tshirt", "t-shirt", "pants", "trouser", "skirt", "shoes", "suit")) and ln.endswith(".mhclo"):
            print("GARMENT", n)
    for n in names:
        if n.lower().endswith(".mhmat") and ("young" in n.lower()):
            print("SKIN", n)
    want = ("skins/", "clothes/", "hair/", "eyes/", "teeth/")
    todo = [n for n in names if any(w in ("/" + n.lower()) for w in want) or any(n.lower().startswith(w) for w in want)]
    print("extracting", len(todo))
    for n in todo:
        z.extract(n, out)
print("EXTRACT_DONE", out)
