"""Attrezzi comuni agli script dei modelli: materiali della libreria, scatole smussate, export `.glb`.

Le regole sono quelle di SPEC §13 e della guida di stile (`docs/art-style.md` §1 e §3):
1 unità = 1 m, origine alla base, fronte verso −Y (la vista frontale di Blender, che in
Godot diventa +Z), bevel e *Shade smooth by angle* su ogni scatola, ogni parte con un
materiale chiamato come uno della libreria `assets/materials/`. Gli script si lanciano
con `blender -b -P <script>`.
"""

import math
import os
import re

import bpy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIBRARY = os.path.join(ROOT, "assets", "materials")


def path(*parts):
    """Percorso assoluto dalla radice del repo."""
    return os.path.join(ROOT, *parts)


def empty_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = "METRIC"
    bpy.context.scene.unit_settings.scale_length = 1.0


def library_names():
    """I nomi dei materiali della libreria, cioè i `.tres` di `assets/materials/`."""
    return sorted(f[:-5] for f in os.listdir(LIBRARY) if f.endswith(".tres"))


def _read_tres(name):
    """Colore, ruvidità, metallo ed emissione di `assets/materials/<name>.tres`."""
    file = os.path.join(LIBRARY, name + ".tres")
    if not os.path.exists(file):
        raise KeyError("Il materiale '%s' non è nella libreria %s: scegli tra %s"
                       % (name, LIBRARY, ", ".join(library_names())))
    values = {}
    with open(file, encoding="utf-8") as f:
        for line in f:
            match = re.match(r"(\w+) = (.+)", line.strip())
            if match:
                values[match.group(1)] = match.group(2)

    def color(key, default):
        if key not in values:
            return default
        return tuple(float(x) for x in re.findall(r"[-\d.]+", values[key]))

    return {
        "albedo": color("albedo_color", (1, 1, 1, 1)),
        "roughness": float(values.get("roughness", 1)),
        "metallic": float(values.get("metallic", 0)),
        "clearcoat": float(values.get("clearcoat", 0)) if "clearcoat_enabled" in values else 0,
        "emission": color("emission", None) if "emission_enabled" in values else None,
        "energy": float(values.get("emission_energy_multiplier", 1)),
    }


def _linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def material(name):
    """Il materiale `name` della libreria, con l'aspetto del `.tres` per vederlo in Blender.

    In Godot conta solo il nome: all'import diventa `assets/materials/<name>.tres`.
    """
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    look = _read_tres(name)
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    shader = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    r, g, b, a = look["albedo"]
    shader.inputs["Base Color"].default_value = (_linear(r), _linear(g), _linear(b), 1)
    shader.inputs["Alpha"].default_value = a
    shader.inputs["Roughness"].default_value = look["roughness"]
    shader.inputs["Metallic"].default_value = look["metallic"]
    shader.inputs["Coat Weight"].default_value = look["clearcoat"]
    if look["emission"]:
        er, eg, eb = look["emission"][:3]
        shader.inputs["Emission Color"].default_value = (_linear(er), _linear(eg), _linear(eb), 1)
        shader.inputs["Emission Strength"].default_value = look["energy"]
    return mat


def _activate(obj):
    for other in bpy.context.selected_objects:
        other.select_set(False)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)


def rbox(size, center, bevel, mat, segments=3):
    """Scatola smussata di lato `size` centrata in `center`, con il materiale `mat` (un nome).

    `bevel` è il raggio dello smusso (tabella della guida di stile §1); 0 per uno spigolo
    vivo, solo per le scatole di collisione. Il bevel non cambia l'ingombro.
    """
    bpy.ops.mesh.primitive_cube_add(size=1)
    obj = bpy.context.active_object
    obj.scale = size
    obj.location = center
    bpy.ops.object.transform_apply(location=True, scale=True)
    if bevel > 0:
        mod = obj.modifiers.new("bevel", "BEVEL")
        mod.width = bevel
        mod.segments = segments
        mod.use_clamp_overlap = True
        bpy.ops.object.modifier_apply(modifier=mod.name)
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(35))
    obj.data.materials.append(material(mat))
    return obj


def join(objs, name, parent=None):
    """Unisce `objs` in un solo oggetto `name` (un materiale per superficie in Godot)."""
    _activate(objs[0])
    for obj in objs[1:]:
        obj.select_set(True)
    bpy.ops.object.join()
    obj = bpy.context.active_object
    obj.name = name
    obj.data.name = name
    obj.parent = parent
    return obj


def box_object(name, size, location, mat, bevel=0.0, parent=None):
    """Una scatola sola con l'origine al centro della base, posata in `location`."""
    obj = rbox(size, (0, 0, size[2] / 2), bevel, mat)
    obj.name = name
    obj.data.name = name
    obj.location = location
    obj.parent = parent
    return obj


def triangles():
    """Triangoli di tutte le mesh visibili (le collisioni `-colonly` non contano)."""
    return sum(
        sum(len(p.vertices) - 2 for p in obj.data.polygons)
        for obj in bpy.data.objects
        if obj.type == "MESH" and not obj.name.endswith("-colonly")
    )


def export(glb, blend=None):
    """Esporta la scena in `.glb` (nessuna immagine dentro) e, se chiesto, salva il `.blend`."""
    os.makedirs(os.path.dirname(glb), exist_ok=True)
    if blend:
        os.makedirs(os.path.dirname(blend), exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=blend)
    bpy.ops.export_scene.gltf(
        filepath=glb,
        export_format="GLB",
        export_yup=True,
        export_apply=True,
        export_image_format="NONE",
    )
    print("Esportato", glb, "-", triangles(), "triangoli")
