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
            match = re.match(r"([\w/]+) = (.+)", line.strip())
            if match:
                values[match.group(1)] = match.group(2)

    def color(key, default):
        if key not in values:
            return default
        return tuple(float(x) for x in re.findall(r"[-\d.]+", values[key]))

    # Un ShaderMaterial (la pelle) dice il colore da mostrare in Blender in `metadata/preview_color`.
    albedo = color("albedo_color", color("metadata/preview_color", (1, 1, 1, 1)))
    return {
        "albedo": albedo + (1,) * (4 - len(albedo)),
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


def rbox(size, center, bevel, mat, segments=3, rot=(0, 0, 0)):
    """Scatola smussata di lato `size` centrata in `center`, con il materiale `mat` (un nome).

    `bevel` è il raggio dello smusso (tabella della guida di stile §1); 0 per uno spigolo
    vivo, solo per le scatole di collisione. Il bevel non cambia l'ingombro. `rot` la gira
    (gradi) attorno al suo centro.
    """
    bpy.ops.mesh.primitive_cube_add(size=1)
    obj = bpy.context.active_object
    obj.scale = size
    bpy.ops.object.transform_apply(scale=True)
    if bevel > 0:
        mod = obj.modifiers.new("bevel", "BEVEL")
        mod.width = bevel
        mod.segments = segments
        mod.use_clamp_overlap = True
        bpy.ops.object.modifier_apply(modifier=mod.name)
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(35))
    obj.data.materials.append(material(mat))
    _place(obj, center, rot)
    return obj


def _place(obj, location, rot=(0, 0, 0)):
    obj.rotation_euler = [math.radians(a) for a in rot]
    obj.location = location
    _activate(obj)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)


def ball(radii, center, mat, segments=32, rings=16, rot=(0, 0, 0)):
    """Ellissoide liscio di semiassi `radii` (teste, mani, nasi)."""
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=rings, radius=1)
    obj = bpy.context.active_object
    obj.scale = radii
    bpy.ops.object.transform_apply(scale=True)
    obj.data.materials.append(material(mat))
    obj.data.shade_smooth()
    _place(obj, center, rot)
    return obj


def capsule(radius, length, center, mat, rot=(0, 0, 0), squash_y=1.0, segments=24, rings=12):
    """Capsula liscia lungo Z (braccia, gambe, busto a fagiolo): `length` è il tratto dritto
    tra le due semisfere, `squash_y` la schiaccia davanti-dietro."""
    import bmesh
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=rings, radius=radius)
    obj = bpy.context.active_object
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    for v in bm.verts:
        if v.co.z > 1e-4:
            v.co.z += length / 2
        elif v.co.z < -1e-4:
            v.co.z -= length / 2
        v.co.y *= squash_y
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.materials.append(material(mat))
    obj.data.shade_smooth()
    _place(obj, center, rot)
    return obj


def lathe(profile, center, mat, segments=16, squash_y=1.0, rot=(0, 0, 0)):
    """Solido di rotazione liscio attorno a Z (corpi delle creature, corna): `profile` è la
    lista dei punti (raggio, quota) dal basso in alto; il primo e l'ultimo si chiudono sull'asse.
    `squash_y` lo schiaccia davanti-dietro."""
    import bmesh
    bm = bmesh.new()
    rings = []
    for radius, z in profile:
        ring = []
        for i in range(segments):
            a = 2 * math.pi * i / segments
            ring.append(bm.verts.new((math.cos(a) * radius, math.sin(a) * radius * squash_y, z)))
        rings.append(ring)
    for lower, upper in zip(rings, rings[1:]):
        for i in range(segments):
            j = (i + 1) % segments
            bm.faces.new((lower[i], lower[j], upper[j], upper[i]))
    bottom = bm.verts.new((0, 0, profile[0][1]))
    top = bm.verts.new((0, 0, profile[-1][1]))
    for i in range(segments):
        j = (i + 1) % segments
        bm.faces.new((bottom, rings[0][j], rings[0][i]))
        bm.faces.new((top, rings[-1][i], rings[-1][j]))
    mesh = bpy.data.meshes.new("lathe")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("lathe", mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(material(mat))
    obj.data.shade_smooth()
    _place(obj, center, rot)
    return obj


def cut(obj, axis, values):
    """Taglia la mesh con piani perpendicolari all'asse `axis` (0 X, 1 Y, 2 Z) alle quote
    `values`: servono bordi netti dove finisce un grembiule o una fascia."""
    import bmesh
    from mathutils import Vector
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    normal = Vector([1.0 if i == axis else 0.0 for i in range(3)])
    for value in values:
        co = Vector((0, 0, 0))
        co[axis] = value
        geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
        bmesh.ops.bisect_plane(bm, geom=geom, plane_co=co, plane_no=normal)
    bm.to_mesh(obj.data)
    bm.free()


def shell(src, grow, keep, mat, thickness=0.01):
    """Una pelle sopra `src`: copia ingrandita di `grow`, solo le facce dove `keep(centro)` è
    vero, con spessore (grembiuli, fasce, cupole dei cappellini)."""
    import bmesh
    from mathutils import Vector
    obj = src.copy()
    obj.data = src.data.copy()
    obj.data.materials.clear()
    obj.data.materials.append(material(mat))
    bpy.context.collection.objects.link(obj)
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    center = sum((v.co for v in bm.verts), Vector()) / len(bm.verts)
    for v in bm.verts:
        v.co = center + (v.co - center) * grow
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if not keep(f.calc_center_median())], context="FACES")
    bm.to_mesh(obj.data)
    bm.free()
    if thickness:
        mod = obj.modifiers.new("solid", "SOLIDIFY")
        mod.thickness = thickness
        mod.offset = 1
        _activate(obj)
        bpy.ops.object.modifier_apply(modifier=mod.name)
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(60))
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
    """Triangoli di tutte le mesh visibili (le collisioni `-colonly` e `-convcolonly` non contano)."""
    return sum(
        sum(len(p.vertices) - 2 for p in obj.data.polygons)
        for obj in bpy.data.objects
        if obj.type == "MESH" and not obj.name.endswith("colonly")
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


def build_all(builders, budget):
    """Costruisce ed esporta un modello per funzione, col nome della funzione. Si ferma se uno supera
    i triangoli di `budget`. Dopo `--` sulla riga di comando si scrivono i soli nomi da rifare."""
    import sys
    chosen = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    for build in builders:
        name = build.__name__
        if chosen and name not in chosen:
            continue
        empty_scene()
        build()
        if triangles() > budget[name]:
            raise SystemExit("%s: %d triangoli, il budget è %d" % (name, triangles(), budget[name]))
        export(path("assets", "models", name + ".glb"), path("blender", "models", name + ".blend"))
