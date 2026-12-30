import json
import struct
from collections import Counter

path = r"C:\Users\User\StillPoint\devpost\blender\StudentS3.glb"
d = open(path, "rb").read()
jl = struct.unpack("<I", d[12:16])[0]
g = json.loads(d[20:20 + jl])
off = 20 + jl
blen = struct.unpack("<I", d[off:off + 4])[0]
bin_data = d[off + 8:off + 8 + blen]


def acc_data(ai):
    a = g["accessors"][ai]
    bv = g["bufferViews"][a["bufferView"]]
    comp = {5121: "B", 5123: "H", 5125: "I", 5126: "f"}[a["componentType"]]
    ncomp = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]]
    start = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
    fmt = "<" + comp * ncomp * a["count"]
    stride = bv.get("byteStride")
    if stride and stride != struct.calcsize("<" + comp * ncomp):
        out = []
        step = stride
        sz = struct.calcsize("<" + comp * ncomp)
        for i in range(a["count"]):
            out.append(struct.unpack_from("<" + comp * ncomp, bin_data, start + i * step))
        return out
    vals = struct.unpack_from(fmt, bin_data, start)
    return [vals[i:i + ncomp] for i in range(0, len(vals), ncomp)]


skin = g["skins"][0]
jn = [g["nodes"][j].get("name") for j in skin["joints"]]
print("hand_r skin idx", jn.index("hand_r") if "hand_r" in jn else None, "njoints", len(jn))
for mi, m in enumerate(g["meshes"]):
    nm = m.get("name")
    for p in m["primitives"]:
        at = p["attributes"]
        if "JOINTS_0" in at:
            joints = acc_data(at["JOINTS_0"])
            weights = acc_data(at["WEIGHTS_0"]) if "WEIGHTS_0" in at else []
            c = Counter()
            wsum = Counter()
            for jv, wv in zip(joints, weights):
                for jj, ww in zip(jv, wv):
                    if ww > 0.001:
                        c[jj] += 1
                        wsum[jj] += ww
            top = c.most_common(3)
            print("MESH", nm, "topjoints", [(jn[t[0]] if t[0] < len(jn) else t[0], t[1], round(wsum[t[0]] / max(t[1], 1), 3)) for t in top])
# spoon node transform
for i, n in enumerate(g["nodes"]):
    if n.get("mesh") is not None and "Cube" in (g["meshes"][n["mesh"]].get("name") or ""):
        print("SPOON NODE", i, n.get("name"), "skin", n.get("skin"), "trans", n.get("translation"), "scale", n.get("scale"))
    if n.get("name") == "hand_r":
        print("HAND_R NODE", i, "trans", n.get("translation"))
