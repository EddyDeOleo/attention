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
    out = []
    for i in range(a["count"]):
        out.append(struct.unpack_from("<" + comp * ncomp, bin_data, start + i * (stride or sz)))
    return out


skin_joints = g["skins"][0]["joints"]
joint_names = {j: g["nodes"][j].get("name") for j in skin_joints}
for anim in g["animations"]:
    if "S3" not in anim.get("name", ""):
        continue
    print("ANIM", anim["name"], "channels", len(anim["channels"]))
    for ch in anim["channels"]:
        node = ch["target"]["node"]
        nm = joint_names.get(node, g["nodes"][node].get("name"))
        if nm in ("lowerarm_r", "upperarm_r", "hand_r", "clavicle_r", "head", "spine_03"):
            samp = anim["samplers"][ch["sampler"]]
            vals = acc_vals(samp["output"])
            flat = [v for t in vals for v in t]
            print(" CH", nm, ch["target"]["path"], "keys", len(vals), "range", round(min(flat), 3), round(max(flat), 3))
