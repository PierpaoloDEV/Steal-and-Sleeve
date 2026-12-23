"""Porta nel gioco un modello scaricato da un pacchetto libero (KayKit, Kenney, Quaternius...).

Questi pacchetti colorano tutto con una sola texture a caselle: ogni faccia punta alla casella
del suo colore. `recolor` legge la casella e dà alla faccia un materiale della libreria, poi
butta texture e UV: il modello resta con i soli materiali condivisi, come i nostri.
Prima di usarne uno: riga nel registro `docs/licenze.md`, originali e licenza in
`blender/external/<pacchetto>/`.
"""

import math

import bpy

import pipeline


def load(gltf):
    """Importa `gltf` e restituisce le sue mesh unite in un solo oggetto."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=gltf)
    new = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in new if o.type == "MESH"]
    for obj in meshes:
        world = obj.matrix_world.copy()
        obj.parent = None
        obj.matrix_world = world
    for obj in new:
        if obj.type != "MESH":
            bpy.data.objects.remove(obj)
    return pipeline.join(meshes, meshes[0].name)


def cell(mesh, polygon, grid):
    """La casella (colonna, riga dal basso) della texture su cui cade il centro della faccia."""
    uv = mesh.uv_layers.active.data
    count = len(polygon.loop_indices)
    u = sum(uv[i].uv[0] for i in polygon.loop_indices) / count
    v = sum(uv[i].uv[1] for i in polygon.loop_indices) / count
    return math.floor(u * grid[0]), math.floor(v * grid[1])


def recolor(obj, grid, colors):
    """Dà a ogni faccia il materiale `colors[casella]`; `grid` è (colonne, righe) della texture.

    Una casella senza materiale ferma lo script, così nessuna parte resta col colore sbagliato.
    """
    mesh = obj.data
    names = [colors.get(cell(mesh, p, grid)) for p in mesh.polygons]
    if None in names:
        missing = {cell(mesh, p, grid) for p, name in zip(mesh.polygons, names) if name is None}
        raise KeyError("Caselle senza materiale in '%s': %s" % (obj.name, sorted(missing)))
    order = sorted(set(names))
    mesh.materials.clear()
    for name in order:
        mesh.materials.append(pipeline.material(name))
    for polygon, name in zip(mesh.polygons, names):
        polygon.material_index = order.index(name)
    while mesh.uv_layers:
        mesh.uv_layers.remove(mesh.uv_layers[0])


def resize(obj, scale):
    """Porta il modello in metri: i pacchetti hanno una loro scala, più grande della nostra."""
    obj.scale = (scale, scale, scale)
    pipeline._activate(obj)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
