import bpy

BLEND_OUT = r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia_upgraded.blend"
GLB_OUT = r"C:\Users\User\StillPoint\devpost\blender\Escuela_Grecia.glb"


def tint_material(mat, rgb):
    if not mat or not mat.use_nodes:
        return
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    if not bsdf:
        return
    src = None
    for link in nt.links:
        if link.to_node == bsdf and link.to_socket.name == "Base Color":
            src = link.from_socket
            break
    if src is None:
        return
    # avoid stacking twice if re-run: only insert if last node isn't our mix
    if src.node.bl_idname == "ShaderNodeMixRGB" and src.node.blend_type == "MULTIPLY":
        src.node.inputs["Color2"].default_value = (*rgb, 1.0)
        print("RETINT", mat.name, rgb, flush=True)
        return
    mix = nt.nodes.new("ShaderNodeMixRGB")
    mix.blend_type = "MULTIPLY"
    mix.inputs["Fac"].default_value = 1.0
    mix.inputs["Color2"].default_value = (*rgb, 1.0)
    nt.links.new(src, mix.inputs["Color1"])
    nt.links.new(mix.outputs["Color"], bsdf.inputs["Base Color"])
    print("TINT2", mat.name, rgb, flush=True)


for m in bpy.data.materials:
    ln = m.name.lower()
    if "island_tree_01_leaves" in ln or "shrub_01_leaves" in ln or "shrub" in ln and "leav" in ln:
        tint_material(m, (0.50, 0.62, 0.42))
    elif "island_tree_01" in ln or "shrub_01" in ln:
        tint_material(m, (0.30, 0.21, 0.12))

bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
bpy.ops.export_scene.gltf(
    filepath=GLB_OUT, export_format="GLB", export_yup=True,
    export_apply=True, export_cameras=False, export_lights=False,
    export_materials="EXPORT", export_image_format="JPEG",
    export_image_quality=48)
print("TINTFIX_DONE", flush=True)
