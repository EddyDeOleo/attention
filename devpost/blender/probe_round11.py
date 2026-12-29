import bpy
import numpy as np
from collections import Counter, deque
from mathutils import Vector


def mat_info(m):
    if m is None:
        return "None"
    out = [m.name, "blend=" + str(getattr(m, "blend_method", "?"))]
    if m.use_nodes and m.node_tree:
        bsdf = m.node_tree.nodes.get("Principled BSDF")
        if bsdf:
            a = bsdf.inputs.get("Alpha")
            if a:
                lnk = a.links[0].from_node.bl_idname if a.links else "unlinked"
                out.append(f"alpha={a.default_value:.3f}({lnk})")
            bc = bsdf.inputs.get("Base Color")
            if bc and bc.links:
                out.append("base=" + bc.links[0].from_node.bl_idname)
    return " ".join(out)


print("=== SKIN / BODY MESHES ===", flush=True)
for ob in bpy.context.scene.objects:
    if ob.type != "MESH" or not ob.name.startswith("base."):
        continue
    me = ob.data
    slots = [m.name if m else None for m in me.materials]
    idx_hist = Counter(p.material_index for p in me.polygons)
    print("BODY", ob.name, "slots=", slots, "idx_hist=", dict(idx_hist), flush=True)
for m in bpy.data.materials:
    if "Skin" in m.name or "FlatSkin" in m.name or "EyeMat" in m.name or "Human.body" in m.name:
        print("MAT", mat_info(m), flush=True)

print("=== FLOOR PLANES (top z near 0) ===", flush=True)
for o in bpy.context.scene.objects:
    if o.type != "MESH":
        continue
    d = o.dimensions
    if max(d.x, d.y) > 4.0 and d.z < 0.6:
        top = o.location.z + d.z / 2
        if abs(top) < 0.35:
            print("FLOORCAND", o.name, "loc", tuple(round(float(v), 2) for v in o.location),
                  "dim", tuple(round(float(v), 2) for v in d), "topz=", round(top, 3), flush=True)


def islands_of(me):
    v2p = {}
    for p in me.polygons:
        for v in p.vertices:
            v2p.setdefault(v, []).append(p.index)
    seen = set()
    out = []
    for p0 in me.polygons:
        if p0.index in seen:
            continue
        comp = []
        q = deque([p0.index])
        seen.add(p0.index)
        while q:
            pi = q.popleft()
            comp.append(pi)
            for v in me.polygons[pi].vertices:
                for pj in v2p[v]:
                    if pj not in seen:
                        seen.add(pj)
                        q.append(pj)
        out.append(comp)
    return out


def world_bbox(o, comp):
    pts = []
    vset = set()
    for pi in comp:
        vset.update(o.data.polygons[pi].vertices)
    for vi in vset:
        pts.append(o.matrix_world @ o.data.vertices[vi].co)
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return mn, mx


print("=== DOOR/WINDOW OVERLAPS (ground floor) ===", flush=True)
doors = bpy.data.objects.get("Doors_All")
glass = bpy.data.objects.get("WindowGlass_All")
if doors and glass:
    door_boxes = []
    for i, comp in enumerate(islands_of(doors.data)):
        mn, mx = world_bbox(doors, comp)
        if mx.z < 2.6 and (mx.x - mn.x) > 0.3:
            door_boxes.append((mn, mx))
    win_boxes = []
    for i, comp in enumerate(islands_of(glass.data)):
        mn, mx = world_bbox(glass, comp)
        if mx.z < 2.6 and (mx.x - mn.x) > 0.3 and (mx.z - mn.z) > 0.4:
            win_boxes.append((i, mn, mx))
    print("GROUND_DOORS", len(door_boxes), "GROUND_WINDOWS", len(win_boxes), flush=True)
    for wi, wmn, wmx in win_boxes:
        for di, (dmn, dmx) in enumerate(door_boxes):
            # same wall: both thin in Y (depth<0.35) and y-faces close
            if (wmx.y - wmn.y) < 0.35 and (dmx.y - dmn.y) < 0.35 and abs(((wmn.y + wmx.y) / 2) - ((dmn.y + dmx.y) / 2)) < 0.35:
                ox = min(wmx.x, dmx.x) - max(wmn.x, dmn.x)
                oz = min(wmx.z, dmx.z) - max(wmn.z, dmn.z)
                if ox > 0.01 and oz > 0.01:
                    print("OVERLAP win", wi, "door", di, "ox=", round(ox, 3), "oz=", round(oz, 3),
                          "win_cx=", round((wmn.x + wmx.x) / 2, 2), "door_cx=", round((dmn.x + dmx.x) / 2, 2),
                          "win_cy=", round((wmn.y + wmx.y) / 2, 2), "win_z=", round(wmn.z, 2), round(wmx.z, 2), flush=True)

print("=== KINDER SHELF + PROPS ===", flush=True)
for o in bpy.context.scene.objects:
    if o.type != "MESH":
        continue
    ln = o.name.lower()
    if any(k in ln for k in ("shelf", "book", "bin", "cubby")):
        loc = o.matrix_world.translation
        print("SHELF_OBJ", o.name, "loc", tuple(round(float(v), 2) for v in loc),
              "dim", tuple(round(float(v), 2) for v in o.dimensions), flush=True)
print("PROBE11_DONE", flush=True)
