import json
import struct
import sys

path = sys.argv[1]
data = open(path, "rb").read()
jlen = struct.unpack("<I", data[12:16])[0]
g = json.loads(data[20:20 + jlen])
print("file", path)
for mi, m in enumerate(g.get("meshes", [])):
    nm = m.get("name", "")
    if "Spoon" in nm or "spoon" in nm:
        print("MESH", mi, nm, "prims", len(m["primitives"]))
        for p in m["primitives"]:
            at = p["attributes"]
            print(" prim attrs", at)
            for k in ("JOINTS_0", "WEIGHTS_0"):
                if k in at:
                    acc = g["accessors"][at[k]]
                    print("  ", k, "count", acc["count"], "type", acc["type"], "comp", acc["componentType"], "min", acc.get("min"), "max", acc.get("max"))
print("skins", len(g.get("skins", [])))
for si, sk in enumerate(g.get("skins", [])):
    names = [g["nodes"][j].get("name") for j in sk["joints"]]
    print("SKIN", si, "joints", len(names), "skeleton", sk.get("skeleton"))
    if "hand_r" in names:
        print(" hand_r joint index in skin:", names.index("hand_r"))
node_names = [n.get("name") for n in g["nodes"]]
for i, n in enumerate(g["nodes"]):
    if n.get("mesh") is not None:
        mesh_name = g["meshes"][n["mesh"]].get("name")
        if mesh_name and "Spoon" in mesh_name:
            print("NODE spoon", i, n.get("name"), "mesh", n["mesh"], "skin", n.get("skin"), "matrix/t/r/s", n.get("translation"), n.get("rotation"), n.get("scale"))
