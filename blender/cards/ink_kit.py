"""Attrezzi per le illustrazioni disegnate delle carte (SPEC §7.2, guida di stile §7).

Le creature guardano verso -Y, Z in alto. I materiali sono a tre toni con tratteggio nelle ombre; le
linee a inchiostro le fa Freestyle (`shoot`).
"""
import colorsys
import math
import os
import sys

import bmesh
import bpy
from mathutils import Euler, Matrix
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree

from styles import STYLES

# la variante in uso (`styles.py`), scelta da `draw_cards`; il pixel e il bagliore del neon li fa `finish.py`
STYLE = "classico"
GOLD = "f0b83a"
SIZE = (680, 951)


def trim(color):
    """Il colore di corna, spine e accessori: d'oro sulle statue di marmo."""
    return GOLD if STYLE == "marmo" else color


def neon(color):
    """Lo stesso colore, acceso come un tubo al neon."""
    h, s, _ = colorsys.rgb_to_hsv(*(int(color[i:i + 2], 16) / 255 for i in (0, 2, 4)))
    return (*rgb("%02x%02x%02x" % tuple(round(c * 255) for c in colorsys.hsv_to_rgb(h, min(1, s * 1.2) if s > 0.15 else 0.12, 1))), 1)


def rgb(h):
    """Esadecimale sRGB -> colore lineare."""
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return V([x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c])


def mix(a, b, t):
    t = max(0.0, min(1.0, t))
    return a * (1 - t) + b * t


def step(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def toon(name, color=None, glow=0.0, shine=0.0, image=None, line=None):
    """Materiale da disegno: luce a tre gradini, ombra virata al viola, tratteggio nelle ombre.
    Ogni variante cambia le ombre o la tinta. line: il colore dei contorni al neon."""
    m = bpy.data.materials.new("MAT_" + name)
    m.line_color = neon(line or color or "ff4fd8")
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()

    def node(kind, **values):
        n = t.nodes.new("ShaderNode" + kind)
        for k, v in values.items():
            setattr(n, k, v)
        return n
    if image:
        a = node("TexImage")
        a.image = bpy.data.images.load(image)
        base = a.outputs["Color"]
    elif color is None:
        a = node("Attribute")
        a.attribute_name = "Col"
        base = a.outputs["Color"]
    else:
        a = node("RGB")
        a.outputs[0].default_value = (*rgb(color), 1)
        base = a.outputs[0]

    def ramp(source, stops):
        q = node("ValToRGB")
        q.color_ramp.interpolation = "CONSTANT"
        e = q.color_ramp.elements
        while len(e) < len(stops):
            e.new(0.5)
        for el, (at, v) in zip(e, stops):
            el.position, el.color = at, (v, v, v, 1)
        t.links.new(source, q.inputs[0])
        return q.outputs[0]

    def mixer(a, b, fac, blend="MIX"):
        q = node("Mix", data_type="RGBA", blend_type=blend)
        for sock, v in ((q.inputs[0], fac), (q.inputs[6], a), (q.inputs[7], b)):
            if isinstance(v, (float, tuple)):
                sock.default_value = v
            else:
                t.links.new(v, sock)
        return q.outputs[2]
    def screen(scale, rotation):
        """Coordinate dello schermo, ruotate e scalate: i segni restano fermi sul foglio."""
        q = node("Mapping")
        q.inputs["Scale"].default_value = (SIZE[0] / SIZE[1], 1, 0)
        t.links.new(co.outputs["Window"], q.inputs[0])
        turn = node("Mapping")
        turn.inputs["Rotation"].default_value = (0, 0, math.radians(rotation))
        t.links.new(q.outputs[0], turn.inputs[0])
        size = node("Mapping")
        size.inputs["Scale"].default_value = (scale[0], scale[1], 0)
        t.links.new(turn.outputs[0], size.inputs[0])
        return size.outputs[0]

    co = node("TexCoord")
    painted = color is None and not image
    if STYLE == "neon" and not glow:
        # notte: restano accesi la creatura e i contorni
        base = mixer(base, (0.02, 0.008, 0.07, 1), 0.45 if painted else 0.85)
    elif STYLE == "marmo" and painted:
        grey = node("HueSaturation")
        grey.inputs["Saturation"].default_value = 0.8
        t.links.new(base, grey.inputs["Color"])
        base = mixer(grey.outputs[0], (*rgb("f6f0e4"), 1), 0.46)
        vein = node("TexNoise")
        vein.inputs["Scale"].default_value, vein.inputs["Detail"].default_value, vein.inputs["Distortion"].default_value = 0.9, 5.0, 1.6
        t.links.new(co.outputs["Object"], vein.inputs["Vector"])
        base = mixer(base, (*rgb("8d86a0"), 1), ramp(vein.outputs[0], [(0.0, 0.0), (0.485, 0.55), (0.5, 0.0), (0.6, 0.3), (0.608, 0.0)]))
        shine = max(shine, 0.6)
    elif STYLE == "matita":
        # il pastello lascia vedere la carta tra un tratto e l'altro
        grain = node("TexNoise")
        grain.inputs["Scale"].default_value, grain.inputs["Detail"].default_value = 1.0, 3.0
        t.links.new(screen((14, 210), -38), grain.inputs["Vector"])
        base = mixer(base, (*rgb("fbfaf2"), 1), ramp(grain.outputs[0], [(0.0, 0.0), (0.45, 0.1), (0.54, 0.3), (0.62, 0.55)] if painted else [(0.0, 0.2), (0.45, 0.35), (0.54, 0.5), (0.62, 0.7)]))
        shine = 0.0
    out = node("OutputMaterial")
    em = node("Emission")
    t.links.new(em.outputs[0], out.inputs[0])
    if glow:
        t.links.new(base, em.inputs[0])
        em.inputs[1].default_value = 1.0 if STYLE == "matita" else 1.1
        return m
    d = node("BsdfDiffuse")
    d.inputs[0].default_value = (1, 1, 1, 1)
    s2 = node("ShaderToRGB")
    t.links.new(d.outputs[0], s2.inputs[0])
    # il bordo dell'ombra trema un po', come a pennello
    no = node("TexNoise")
    no.inputs["Scale"].default_value = 5.0
    t.links.new(co.outputs["Object"], no.inputs["Vector"])
    wob = node("Math", operation="MULTIPLY_ADD")
    t.links.new(no.outputs[0], wob.inputs[0])
    wob.inputs[1].default_value = 0.16
    wob.inputs[2].default_value = -0.08
    add = node("Math", operation="ADD")
    t.links.new(s2.outputs[0], add.inputs[0])
    t.links.new(wob.outputs[0], add.inputs[1])
    dark = mixer(base, (0.55, 0.5, 0.68, 1) if STYLE == "matita" else (0.34, 0.24, 0.5, 1), 1.0, "MULTIPLY")
    ink_color = (0.018, 0.01, 0.03, 1)
    if STYLE == "fumetto":
        # retino: puntini nella mezz'ombra, più scuri e più grossi nell'ombra piena
        cell = node("VectorMath", operation="FRACTION")
        t.links.new(screen((SIZE[1] / 13, SIZE[1] / 13), 45), cell.inputs[0])
        far = node("VectorMath", operation="DISTANCE")
        t.links.new(cell.outputs[0], far.inputs[0])
        far.inputs[1].default_value = (0.5, 0.5, 0)
        dot = node("Math", operation="LESS_THAN")
        t.links.new(far.outputs["Value"], dot.inputs[0])
        t.links.new(ramp(add.outputs[0], [(0.0, 0.3), (0.2, 0.36), (0.5, 0.0)]), dot.inputs[1])
        deep = ramp(add.outputs[0], [(0.0, 0.0), (0.2, 1.0)])
        col = mixer(mixer(dark, base, deep), mixer(mixer(dark, ink_color, 0.7), dark, deep), dot.outputs[0])
    else:
        tone = ramp(add.outputs[0], [(0.0, 0.0), (0.2, 0.5), (0.5, 1.0)])
        col = mixer(dark, base, tone)
        if STYLE in ("classico", "marmo", "matita"):
            # tratteggio a inchiostro solo dove e scuro
            wave = node("TexWave", bands_direction="DIAGONAL")
            wave.inputs["Scale"].default_value = 26.0
            wave.inputs["Distortion"].default_value = 1.2
            t.links.new(co.outputs["Window"], wave.inputs["Vector"])
            line_ = ramp(wave.outputs[0], [(0.0, 1.0), (0.24, 0.0)])
            shadow = ramp(add.outputs[0], [(0.0, 0.5), (0.2, 0.3), (0.5, 0.0)] if STYLE == "matita" else [(0.0, 0.5), (0.13, 0.0)])
            col = mixer(col, ink_color, mixer((0.0, 0.0, 0.0, 1), line_, shadow, "MIX"))
    if shine:
        g = node("BsdfGlossy")
        g.inputs["Roughness"].default_value = 0.22
        s3 = node("ShaderToRGB")
        t.links.new(g.outputs[0], s3.inputs[0])
        col = mixer(col, (1, 1, 1, 1), ramp(s3.outputs[0], [(0.0, 0.0), (0.75, min(shine, 0.85))]))
    t.links.new(col, em.inputs[0])
    return m


_flat = {}


def flat(color, coat=0.0, glow=0.0, **_):
    """Tinta unita: coat è quanto luccica, glow > 0 non prende ombre."""
    key = (color, coat, glow)
    if key not in _flat:
        _flat[key] = toon(color, color, glow, coat)
    return _flat[key]


def skin(name, coat=0.0, line=None):
    """Pelle dipinta punto per punto (attributo Col). line: il suo colore nei contorni al neon."""
    return toon(name, shine=coat, line=line)


def link(name, mesh, mat=None):
    o = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(o)
    if mat:
        mesh.materials.clear()
        mesh.materials.append(mat)
    return o


def smooth(mesh):
    mesh.shade_smooth()
    return mesh


def curve(pts, per=10):
    """Catmull-Rom su punti (x, y, z, raggio)."""
    pts = [tuple(p) for p in pts]
    if len(pts) < 3:
        a, b = pts
        return [tuple(a[k] + (b[k] - a[k]) * i / per for k in range(4)) for i in range(per + 1)]
    q = [tuple(2 * a - b for a, b in zip(pts[0], pts[1]))] + pts
    q.append(tuple(2 * a - b for a, b in zip(pts[-1], pts[-2])))
    out = []
    for i in range(1, len(q) - 2):
        for j in range(per):
            t = j / per
            out.append(tuple(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t
                                    + (3 * b - a - 3 * c + d) * t ** 3)
                             for a, b, c, d in zip(q[i - 1], q[i], q[i + 1], q[i + 2])))
    out.append(pts[-1])
    return out


def add_tube(bm, pts, per=10, seg=20, squash=1.0):
    """Tubo a sezione variabile con le punte tonde."""
    c = curve(pts, per)
    pos = [V(p[:3]) for p in c]
    rad = [max(p[3], 0.002) for p in c]
    tan = [(pos[min(i + 1, len(pos) - 1)] - pos[max(i - 1, 0)]).normalized() for i in range(len(pos))]
    rings = [(pos[0] - tan[0] * rad[0] * math.sin(a), rad[0] * math.cos(a), tan[0]) for a in (1.35, 1.0, 0.6, 0.3)]
    rings += list(zip(pos, rad, tan))
    rings += [(pos[-1] + tan[-1] * rad[-1] * math.sin(a), rad[-1] * math.cos(a), tan[-1]) for a in (0.3, 0.6, 1.0, 1.35)]
    up = V((0, 0, 1)) if abs(tan[0].z) < 0.9 else V((1, 0, 0))
    prev = None
    first = None
    for p, r, t in rings:
        up = (up - t * up.dot(t)).normalized()
        side = t.cross(up)
        ring = [bm.verts.new(p + (side * math.cos(k * math.tau / seg) + up * math.sin(k * math.tau / seg) * squash) * r)
                for k in range(seg)]
        if prev:
            for k in range(seg):
                bm.faces.new((prev[k], prev[(k + 1) % seg], ring[(k + 1) % seg], ring[k]))
        else:
            first = ring
        prev = ring
    bm.faces.new(first[::-1])
    bm.faces.new(prev)


def add_ball(bm, at, size, rot=(0, 0, 0), sub=4):
    size = V((size,) * 3) if isinstance(size, (int, float)) else V(size)
    mat = Matrix.Translation(V(at)) @ Euler([math.radians(a) for a in rot]).to_matrix().to_4x4() @ Matrix.Diagonal((*size, 1))
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0, matrix=mat)


def mesh_of(bm, name="m"):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m = bpy.data.meshes.new(name)
    bm.to_mesh(m)
    bm.free()
    return smooth(m)


def tube(name, pts, mat, per=10, seg=20, squash=1.0):
    bm = bmesh.new()
    add_tube(bm, pts, per, seg, squash)
    return link(name, mesh_of(bm), mat)


def ball(name, at, size, mat, rot=(0, 0, 0)):
    bm = bmesh.new()
    add_ball(bm, at, size, rot)
    return link(name, mesh_of(bm), mat)


def box(name, size, mat, at=(0, 0, 0), rot=(0, 0, 0), bevel=0.04, parent=None):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((*size, 1)))
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=min(bevel, min(size) * 0.45), segments=3, affect="EDGES", profile=0.5)
    return place(link(name, mesh_of(bm), mat), at, rot, parent)


def lathe(name, profile, mat, at=(0, 0, 0), rot=(0, 0, 0), seg=48, parent=None):
    """Solido di rotazione: profilo (raggio, z)."""
    bm = bmesh.new()
    prev = None
    for r, z in profile:
        ring = [bm.verts.new((max(r, 0.001) * math.cos(k * math.tau / seg), max(r, 0.001) * math.sin(k * math.tau / seg), z))
                for k in range(seg)]
        if prev:
            for k in range(seg):
                bm.faces.new((prev[k], prev[(k + 1) % seg], ring[(k + 1) % seg], ring[k]))
        prev = ring
    o = link(name, mesh_of(bm), mat)
    b = o.modifiers.new("b", "BEVEL")
    b.width, b.segments, b.limit_method = 0.03, 3, "ANGLE"
    return place(o, at, rot, parent)


def place(o, at, rot, parent=None):
    o.location = at
    o.rotation_euler = [math.radians(a) for a in rot]
    if parent:
        o.parent = parent
    return o


def empty(at, rot=(0, 0, 0), scale=1.0):
    o = bpy.data.objects.new("pivot", None)
    bpy.context.scene.collection.objects.link(o)
    o.scale = (scale,) * 3
    return place(o, at, rot)


def paint(mesh, fn):
    a = mesh.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    data = []
    for v in mesh.vertices:
        data += [*fn(v.co, v.normal), 1.0]
    a.data.foreach_set("color", data)


def body(name, balls, tubes, color, mat, voxel=0.03, soft=10, mouths=()):
    """Fonde palle e tubi in una pelle sola, scava le bocche, la dipinge punto per punto.

    mouths: (centro, misure, rotazione) di ellissoidi scavati; dentro il colore è bocca.
    """
    bm = bmesh.new()
    for b in balls:
        add_ball(bm, *b)
    for t in tubes:
        add_tube(bm, t)
    o = link(name, mesh_of(bm))
    r = o.modifiers.new("r", "REMESH")
    r.mode, r.voxel_size = "VOXEL", voxel
    s = o.modifiers.new("s", "SMOOTH")
    s.factor, s.iterations = 0.5, soft
    cutters = []
    for at, size, rot in mouths:
        c = ball("cut", at, size, None, rot)
        c.hide_render = True
        cutters.append(c)
        k = o.modifiers.new("k", "BOOLEAN")
        k.operation, k.object, k.solver = "DIFFERENCE", c, "EXACT"
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    mesh = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    o.modifiers.clear()
    o.data = smooth(mesh)
    inv = []
    for (at, size, rot), c in zip(mouths, cutters):
        size = V((size,) * 3) if isinstance(size, (int, float)) else V(size)
        m = Matrix.Translation(V(at)) @ Euler([math.radians(a) for a in rot]).to_matrix().to_4x4() @ Matrix.Diagonal((*size, 1))
        inv.append(m.inverted())
        bpy.data.objects.remove(c)
    inside, throat = rgb("a8324a"), rgb("3a0d1c")

    def full(p, n):
        for m in inv:
            q = m @ p
            if q.length < 1.012:
                return mix(inside, throat, step(0.2, 0.9, q.y))
        return color(p, n)
    paint(mesh, full)
    mesh.materials.clear()
    mesh.materials.append(mat)
    return o


# i due colori delle palpebre della creatura che si sta facendo
LID = [V((1, 1, 1)), V((0, 0, 0))]


def lids(a, b="1c1424"):
    LID[0], LID[1] = rgb(a), rgb(b)


def eye(at, r, look, lid=None, open_=0.5, tilt=0.0, iris="3b2a4a", lower=0.0, pupil=0.5):
    """Occhio lucido: bianco, iride, pupilla, due riflessi e palpebra. open_ 1 = spalancato."""
    at, look = V(at), V(look).normalized()
    q = look.to_track_quat("-Y", "Z").to_matrix().to_4x4()
    base = Matrix.Translation(at) @ q
    ball("eye", at, r, flat("fbf7ee", coat=1.0))

    def cap(radius, angle, mat):
        bm = bmesh.new()
        seg, rings = 40, 10
        prev = [bm.verts.new(base @ V((0, -radius, 0)))]
        for i in range(1, rings + 1):
            a = angle * i / rings
            ring = [bm.verts.new(base @ (V((math.sin(a) * math.cos(k * math.tau / seg), -math.cos(a), math.sin(a) * math.sin(k * math.tau / seg))) * radius))
                    for k in range(seg)]
            for k in range(seg):
                if i == 1:
                    bm.faces.new((prev[0], ring[k], ring[(k + 1) % seg]))
                else:
                    bm.faces.new((prev[k], ring[k], ring[(k + 1) % seg], prev[(k + 1) % seg]))
            prev = ring
        link("iris", mesh_of(bm), mat)
    cap(r * 1.008, pupil * 1.25, flat("1c1424", coat=1.0))
    cap(r * 1.014, pupil * 1.1, flat(iris, coat=1.0))
    cap(r * 1.02, pupil * 0.66, flat("120c18", coat=1.0))
    for x, z, s in ((-0.3, 0.34, 0.15), (0.22, -0.2, 0.07)):
        d = V((x, -1, z)).normalized()
        ball("glint", base @ (d * r * 0.98), r * s, flat("ffffff", glow=2.5))
    if lid is None:
        return
    for sign, amount in ((1, open_), (-1, 1 - lower)):
        if amount >= 0.98:
            continue
        # la palpebra copre tutto quello che sta sopra un piano per il centro, inclinato
        ang = math.radians(75 * amount - 5 if sign > 0 else 78 * amount)
        nrm = V((math.sin(math.radians(tilt)) * 0.9, math.sin(ang), math.cos(ang) * 1.0)).normalized()
        if sign < 0:
            nrm.z = -nrm.z
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=5, radius=r * 1.09)
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, 0), plane_no=nrm, clear_inner=True)
        bmesh.ops.transform(bm, matrix=base, verts=bm.verts)
        o = link("lid", mesh_of(bm), lid)
        paint(o.data, lambda p, n: mix(LID[0], LID[1], 0.25))
        w = o.modifiers.new("s", "SOLIDIFY")
        w.thickness, w.offset = r * 0.09, 0


def feather(bm, at, along, normal, length, width, layer, color, bend=0.15, sharp=False):
    """Una penna: foglia curva, più chiara in punta."""
    along, normal = V(along).normalized(), V(normal)
    normal = (normal - along * normal.dot(along)).normalized()
    side = along.cross(normal)
    rows = 9
    prev = None
    for i in range(rows + 1):
        t = i / rows
        w = width * (1 - t) ** 0.75 if sharp else width * (math.sin(math.pi * min(1, (t * 0.86 + 0.1))) ** 0.7)
        c = V(at) + along * length * t + normal * bend * length * math.sin(t * 2.2)
        ring = [bm.verts.new(c + side * w * s - normal * abs(s) * width * 0.3) for s in (-1, -0.5, 0, 0.5, 1)]
        for v, s in zip(ring, (-1, -0.5, 0, 0.5, 1)):
            col = color(t) * (0.86 if s == 0 else 1.0)
            v[layer] = (*col, 1)
        if prev:
            for k in range(4):
                bm.faces.new((prev[k], prev[k + 1], ring[k + 1], ring[k]))
        prev = ring


def feathers(name, rows, mat, sharp=False):
    """rows: elenco di (punto, verso, normale, lunghezza, larghezza, colore(t))."""
    bm = bmesh.new()
    layer = bm.verts.layers.float_color.new("Col")
    for at, along, normal, length, width, color in rows:
        feather(bm, at, along, normal, length, width, layer, color, sharp=sharp)
    m = bpy.data.meshes.new(name)
    bm.to_mesh(m)
    bm.free()
    o = link(name, smooth(m), mat)
    s = o.modifiers.new("s", "SOLIDIFY")
    s.thickness = 0.015
    return o


def smile(o, pts, r, mat, lift=0.0):
    """Una riga di bocca appoggiata sulla pelle: i punti si proiettano verso +Y."""
    bvh = BVHTree.FromPolygons([v.co for v in o.data.vertices], [p.vertices[:] for p in o.data.polygons])
    out = []
    for x, y, z in pts:
        hit = bvh.ray_cast(V((x, y, z)), V((0, 1, 0)))
        p = hit[0] + V((0, -lift, 0)) if hit[0] else V((x, y, z))
        out.append((*p, r))
    out[0] = (*out[0][:3], r * 0.5)
    out[-1] = (*out[-1][:3], r * 0.5)
    return tube("mouth", out, mat)


def ink(creature):
    """Linee a inchiostro: contorno grosso della creatura, tratto più fine per la scena."""
    s, v = bpy.context.scene, bpy.context.view_layer
    s.render.use_freestyle = v.use_freestyle = True
    f = v.freestyle_settings
    f.crease_angle = math.radians(125)
    while f.linesets:
        f.linesets.remove(f.linesets[0])
    col = bpy.data.collections.new("creatura")
    s.collection.children.link(col)
    for o in creature:
        col.objects.link(o)
    k = s.render.resolution_x / 1024 * {"fumetto": 1.4, "pixel": 1.7, "neon": 1.15, "matita": 0.8}.get(STYLE, 1.0)
    for name, width, inside in (("creatura", 4.6, True), ("scena", 2.4, False)):
        ls = f.linesets.new(name)
        ls.select_silhouette = ls.select_border = ls.select_crease = True
        ls.select_by_collection = True
        ls.collection = col
        ls.collection_negation = "INCLUSIVE" if inside else "EXCLUSIVE"
        st = ls.linestyle or bpy.data.linestyles.new(name)
        ls.linestyle = st
        st.color, st.thickness = (0.035, 0.018, 0.05), width * k
        t = st.thickness_modifiers.new("punta", "ALONG_STROKE")
        t.mapping, t.value_min, t.value_max = "CURVE", 0.0, width * k
        c = t.curve.curves[0]
        c.points[0].location, c.points[1].location = (0, 0.35), (1, 0.2)
        c.points.new(0.45, 1.0)
        t.curve.update()
        g = st.geometry_modifiers.new("mano", "PERLIN_NOISE_1D")
        g.frequency, g.amplitude = 8, 1.6 * k
        st.use_chaining = True
        if STYLE == "neon":
            glow = st.color_modifiers.new("neon", "MATERIAL")
            glow.material_attribute = "LINE"
        elif STYLE == "matita":
            # due passate di matita che non combaciano
            st.chaining, st.rounds = "SKETCHY", 2
            st.color, st.alpha, g.amplitude = (0.06, 0.055, 0.08), 0.8, 4.0 * k


def poster(name, at, width, rot=(0, 0, 0), parent=None, curl=0.0):
    """Un foglio disegnato in Inkscape (`posters/manifesti.svg`), rivolto verso -Y e centrato in `at`.
    `curl` arriccia l'angolo in basso a destra."""
    mat = toon(name, image=os.path.join(os.path.dirname(os.path.abspath(__file__)), "posters", name + ".png"))
    pixels = next(n for n in mat.node_tree.nodes if n.type == "TEX_IMAGE").image.size
    height = width * pixels[1] / pixels[0]
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UV")
    n = 12
    rows = [[bm.verts.new(((i / n - 0.5) * width, -curl * width * max(0, i / n - j / n - 0.35) ** 2, (j / n - 0.5) * height)) for i in range(n + 1)] for j in range(n + 1)]
    for j in range(n):
        for i in range(n):
            f = bm.faces.new((rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]))
            for loop, (u, v) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))):
                loop[uv].uv = (u / n, v / n)
    o = link("manifesto", smooth(mesh_of(bm)), mat)
    o.location, o.rotation_euler, o.parent = at, [math.radians(a) for a in rot], parent
    return o


def shoot(path, creature, eye_at, target, lens, sun=(0.45, 0.7, -0.7)):
    """Due immagini con la stessa inquadratura: `path`.png e `path`_mask.png, che dice dov'è la
    creatura (serve a `finish.py` per quella che esce dalla finestra)."""
    s = bpy.context.scene
    d = bpy.data.cameras.new("CAM")
    d.lens, d.sensor_fit = lens, "HORIZONTAL"
    c = bpy.data.objects.new("CAM", d)
    s.collection.objects.link(c)
    c.location = eye_at
    c.rotation_euler = (V(target) - V(eye_at)).to_track_quat("-Z", "Y").to_euler()
    s.camera = c
    w = bpy.data.worlds.new("W")
    s.world = w
    w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value = (1, 1, 1, 1)
    bg.inputs[1].default_value = 0.12
    k = bpy.data.lights.new("SOLE", "SUN")
    k.energy, k.angle = 2.9, 0.02
    o = bpy.data.objects.new("SOLE", k)
    s.collection.objects.link(o)
    o.rotation_euler = V(sun).to_track_quat("-Z", "Y").to_euler()
    s.render.engine = "BLENDER_EEVEE"
    s.eevee.taa_render_samples = 24
    s.render.resolution_x, s.render.resolution_y = SIZE
    s.view_settings.view_transform = "Standard"
    s.render.image_settings.file_format = "PNG"
    s.render.image_settings.color_mode = "RGBA"
    s.render.film_transparent = True
    ink(creature)
    s.render.filepath = path + ".png"
    bpy.ops.render.render(write_still=True)
    for o in s.objects:
        if o.type == "MESH" and o not in creature:
            o.is_holdout = True
    s.render.use_freestyle = False
    s.eevee.taa_render_samples = 4
    s.render.filepath = path + "_mask.png"
    bpy.ops.render.render(write_still=True)


def draw_cards(code, cards):
    """Disegna i numeri scritti dopo `--`: cartella, poi le carte. `cards` ha le funzioni `card_<n>`: quello
    che creano prima di `yield` è lo sfondo, dopo è la creatura. CARD_STYLE prova un'altra variante."""
    global STYLE
    STYLE = os.environ.get("CARD_STYLE") or STYLES[code]
    folder, *numbers = sys.argv[sys.argv.index("--") + 1:]
    for number in map(int, numbers):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        _flat.clear()
        make = cards["card_%d" % number]()
        next(make)
        before = set(bpy.context.scene.objects)
        shot = dict(eye_at=(-0.8, -11.5, 3.3), target=(0, 0, 2.9), lens=70)
        try:
            next(make)
        except StopIteration as end:
            shot.update(end.value)
        creature = [o for o in bpy.context.scene.objects if o not in before and o.type != "EMPTY"]
        shoot(os.path.join(os.path.abspath(folder), "%03d" % number), creature, **shot)
        print("FATTO", number)
