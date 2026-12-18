"""Attrezzi comuni agli script dei modelli: palette, scatole low-poly, export `.glb`.

Le regole sono quelle di SPEC §13: 1 unità = 1 m, origine alla base, fronte verso −Y
(la vista frontale di Blender, che in Godot diventa +Z), materiale `palette` senza
texture incorporata. Gli script si lanciano con `blender -b -P <script>`.
"""

import os

import bmesh
import bpy

import palette

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PALETTE_PNG = os.path.join(ROOT, "assets", "textures", "palette.png")


def path(*parts):
    """Percorso assoluto dalla radice del repo."""
    return os.path.join(ROOT, *parts)


def empty_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = "METRIC"
    bpy.context.scene.unit_settings.scale_length = 1.0


def palette_image():
    """La palette come immagine di Blender, caricata da `assets/textures/palette.png`."""
    image = bpy.data.images.get("palette.png")
    if image is None:
        image = bpy.data.images.load(PALETTE_PNG)
    return image


def palette_material():
    """Il materiale `palette`: Godot lo sostituisce con `palette.tres` all'import."""
    material = bpy.data.materials.get("palette")
    if material is not None:
        return material
    material = bpy.data.materials.new("palette")
    material.use_nodes = True
    nodes = material.node_tree.nodes
    shader = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    texture = nodes.new("ShaderNodeTexImage")
    texture.image = palette_image()
    texture.interpolation = "Closest"
    material.node_tree.links.new(texture.outputs["Color"], shader.inputs["Base Color"])
    return material


def add_box(bm, size, center, color):
    """Aggiunge a `bm` una scatola di lato `size` centrata in `center`, tutta del colore `color`."""
    result = bmesh.ops.create_cube(bm, size=1.0)
    verts = result["verts"]
    bmesh.ops.scale(bm, vec=size, verts=verts)
    bmesh.ops.translate(bm, vec=center, verts=verts)
    layer = bm.loops.layers.uv.verify()
    target = palette.uv(color)
    faces = {face for vert in verts for face in vert.link_faces}
    for face in faces:
        for loop in face.loops:
            loop[layer].uv = target


def mesh_object(name, parts, parent=None):
    """Un oggetto fatto di scatole: `parts` è una lista di (dimensioni, centro, colore)."""
    bm = bmesh.new()
    for size, center, color in parts:
        add_box(bm, size, center, color)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(palette_material())
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.parent = parent
    return obj


def box_object(name, size, location, color, parent=None):
    """Una scatola sola con l'origine al centro della base, posata in `location`."""
    obj = mesh_object(name, [(size, (0, 0, size[2] / 2), color)], parent)
    obj.location = location
    return obj


def export(glb, blend=None):
    """Esporta la scena in `.glb` (palette esclusa) e, se chiesto, salva il `.blend`."""
    os.makedirs(os.path.dirname(glb), exist_ok=True)
    if blend:
        os.makedirs(os.path.dirname(blend), exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=blend)
        bpy.ops.file.make_paths_relative()  # la palette resta trovabile da ogni clone del repo
        bpy.ops.wm.save_mainfile()
    bpy.ops.export_scene.gltf(
        filepath=glb,
        export_format="GLB",
        export_yup=True,
        export_apply=True,
        export_image_format="NONE",
    )
    print("Esportato", glb)
