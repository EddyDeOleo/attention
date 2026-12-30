import json
import struct

path = r"C:\Users\User\StillPoint\devpost\blender\StudentS3.glb"
d = open(path, "rb").read()
jl = struct.unpack("<I", d[12:16])[0]
g = json.loads(d[20:20 + jl])
off = 20 + jl
blen = struct.unpack("<I", d[off:off + 4])[0]
bin_data = d[off + 8:off + 8 + blen]


def acc_vals(ai):
    a = g["accessors"][ai]
    bv = g["bufferViews"][a["bufferView"]]
    comp = {5121: "B", 5123: "H", 5125: "I", 5126: "f"}[a["componentType"]]
    ncomp = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]]
    start = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
    stride = bv.get("byteStride")
    sz = struct.calcsize("<" + comp * ncomp)
    return [struct.unpack_from("<" + comp * ncomp, bin_data, start + i * (stride or sz)) for i in range(a["count"])]


for anim in g["animations"]:
    if "S3" not in anim.get("name", ""):
        continue
    print("ANIM", anim["name"])
    for ch in anim["channels"]:
        nm = g["nodes"][ch["target"]["node"]].get("name")
        if nm == "hand_r" and ch["target"]["path"] in ("rotation", "translation"):
            samp = anim["samplers"][ch["sampler"]]
            times = [t[0] for t in acc_vals(samp["input"])]
            vals = acc_vals(samp["output"])
            print(" CH", ch["target"]["path"], "interp", samp.get("interpolation"), "t0..tn", round(times[0], 3), round(times[-1], 3), "n", len(times))
            for idx in (0, 24, 36, 48, 72, 96):
                if idx < len(vals):
                    print("   key", idx, "t", round(times[idx], 2), "val", tuple(round(float(x), 3) for x in vals[idx]))
