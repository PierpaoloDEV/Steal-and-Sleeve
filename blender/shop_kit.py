"""I pezzi delle facciate dei negozi (`models/shop_facades.py`, `models/shop_fronts.py`): muri coi
vani, vetrine, insegne, tende e arredo del marciapiede.

Il fronte è −Y e il filo della facciata è y = 0: quello che sporge ha y negativa. `half` è metà
della larghezza interna del negozio (`ShopData.size`), il muro finisce 0,2 m più in là.
"""

import math

import bmesh
import bpy

import pipeline

WALL = 0.2  # spessore del muro (Shop.WALL_THICKNESS)
RECESS = 0.16  # quanto è fonda una vetrina: dietro resta il muro interno
OUT = 0.045  # quanto può sporgere la facciata: di più lo fa la scena del fronte
DOOR_TOP = 2.2
FASCIA = (2.36, 2.92)  # la fascia colorata sopra porta e vetrine

# L'aspetto di ogni livello (guida di stile §5): materiali e misure.
LEVELS = {
    1: dict(half=4.0, top=3.02, wall="plaster_warm", inside="plaster_warm", paint="paint_shop",
            fabric="fabric_shop", trim="wood_light", plinth="stone_grey", frame="wood_light",
            back="paper_cream", metal="plastic_dark"),
    2: dict(half=5.0, top=3.02, wall="plaster_warm", inside="plaster_warm", paint="paint_shop_2",
            fabric="fabric_shop_2", trim="paint_cream", plinth="wood_light", frame="plastic_glossy_cream",
            back="paper_cream", metal="metal_steel"),
    3: dict(half=6.0, top=3.02, wall="wood_dark", inside="plaster_warm", paint="paint_shop_3",
            fabric="fabric_shop_3", trim="paint_cream", plinth="paint_shop_3", frame="paint_cream",
            back="fabric_cream", metal="metal_brass"),
    4: dict(half=7.0, top=3.02, wall="paint_shop_4", inside="plaster_white", paint="paint_shop_4",
            fabric="fabric_shop_4", trim="paint_steel", plinth="stone_dark", frame="paint_steel",
            back="plaster_white", metal="metal_steel"),
    5: dict(half=9.0, top=3.02, wall="wood_dark", inside="plaster_warm", paint="paint_shop_5",
            fabric="fabric_shop_5", trim="paint_gold", plinth="stone_dark", frame="paint_gold",
            back="fabric_shop_5", metal="paint_gold"),
    6: dict(half=10.0, top=6.62, wall="paint_night", inside="plaster_white", paint="paint_shop_6",
            fabric="fabric_shop_6", trim="paint_steel", plinth="stone_dark", frame="paint_steel",
            back="plastic_grey", metal="metal_steel"),
}

PACKS = ["plastic_red", "plastic_blue", "plastic_leaf", "plastic_purple", "plastic_orange",
         "plastic_cyan", "plastic_magenta", "plastic_glossy_yellow"]


def door_span(half):
    """Il vano della porta: da `half - 2` al cardine, `half - 0.8`."""
    return half - 2.0, half - 0.8


# --- forme ------------------------------------------------------------------------------------

def box(x, z, w, h, y0, y1, mat, bevel=0.012):
    """Scatola smussata: centro x, base z, da y0 (davanti) a y1."""
    return pipeline.rbox((w, y1 - y0, h), (x, (y0 + y1) / 2, z + h / 2), bevel, mat, segments=1)


def _mesh(bm, mat):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("part")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("part", mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(pipeline.material(mat))
    return obj


def _extrude(rings, mat):
    bm = bmesh.new()
    loops = [[bm.verts.new(p) for p in ring] for ring in rings]
    n = len(loops[0])
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((loops[0][i], loops[0][j], loops[1][j], loops[1][i]))
    bm.faces.new(loops[0])
    bm.faces.new(loops[1])
    return _mesh(bm, mat)


def plate(points, y0, y1, mat):
    """Sagoma piatta disegnata sul fronte, punti (x, z), spessa da y0 a y1."""
    return _extrude([[(x, y, z) for x, z in points] for y in (y0, y1)], mat)


def side_plate(points, x0, x1, mat):
    """Sagoma disegnata di fianco, punti (y, z), larga da x0 a x1."""
    return _extrude([[(x, y, z) for y, z in points] for x in (x0, x1)], mat)


def pane(x, z, w, h, y, mat):
    """Un rettangolo solo, che guarda verso la strada."""
    bm = bmesh.new()
    a, b = x - w / 2, x + w / 2
    bm.faces.new([bm.verts.new(p) for p in ((a, y, z), (b, y, z), (b, y, z + h), (a, y, z + h))])
    mesh = bpy.data.meshes.new("pane")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("pane", mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(pipeline.material(mat))
    return obj


def rod(p0, p1, r, mat, sides=6):
    """Tubo dritto da p0 a p1."""
    from mathutils import Vector
    a, b = Vector(p0), Vector(p1)
    bpy.ops.mesh.primitive_cylinder_add(vertices=sides, radius=r, depth=(b - a).length)
    obj = bpy.context.active_object
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = (b - a).to_track_quat("Z", "Y")
    obj.location = (a + b) / 2
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    obj.rotation_mode = "XYZ"
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(61))
    obj.data.materials.append(pipeline.material(mat))
    return obj


def hoop(center, radius, tube, mat, rot=(90, 0, 0), sides=16):
    """Anello (ruote, neon tondi)."""
    bpy.ops.mesh.primitive_torus_add(major_radius=radius, minor_radius=tube, major_segments=sides,
                                     minor_segments=5, location=center,
                                     rotation=[math.radians(a) for a in rot])
    obj = bpy.context.active_object
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    obj.data.shade_smooth()
    obj.data.materials.append(pipeline.material(mat))
    return obj


def star(x, z, r, y0, y1, mat):
    points = []
    for i in range(10):
        a = math.pi / 2 + i * math.pi / 5
        k = r if i % 2 == 0 else r * 0.5
        points.append((x + math.cos(a) * k, z + math.sin(a) * k))
    return plate(points, y0, y1, mat)


def disc(x, z, r, y0, y1, mat, sides=14, start=0.0, turn=2 * math.pi):
    """Disco, o settore di disco con `turn` meno di un giro (mezzelune)."""
    full = turn >= 2 * math.pi - 1e-6
    count = sides if full else sides + 1
    return plate([(x + math.cos(start + turn * i / sides) * r, z + math.sin(start + turn * i / sides) * r)
                  for i in range(count)], y0, y1, mat)


# --- facciata ---------------------------------------------------------------------------------

def wall(x0, x1, z0, z1, y0, y1, openings, mat):
    """Muro pieno da y0 a y1 coi vani `openings` (x0, x1, z0, z1), chiuso anche dentro i vani."""
    xs = sorted({x0, x1, *(v for o in openings for v in o[:2])})
    zs = sorted({z0, z1, *(v for o in openings for v in o[2:])})

    def solid(i, k):
        if not (0 <= i < len(xs) - 1 and 0 <= k < len(zs) - 1):
            return False
        cx, cz = (xs[i] + xs[i + 1]) / 2, (zs[k] + zs[k + 1]) / 2
        return not any(o[0] < cx < o[1] and o[2] < cz < o[3] for o in openings)

    bm = bmesh.new()
    made = {}

    def vert(i, k, y):
        key = (i, k, y)
        if key not in made:
            made[key] = bm.verts.new((xs[i], y, zs[k]))
        return made[key]

    for i in range(len(xs) - 1):
        for k in range(len(zs) - 1):
            if not solid(i, k):
                continue
            for y in (y0, y1):
                bm.faces.new((vert(i, k, y), vert(i + 1, k, y), vert(i + 1, k + 1, y), vert(i, k + 1, y)))
            for di, dk, a, b in ((-1, 0, (i, k), (i, k + 1)), (1, 0, (i + 1, k), (i + 1, k + 1)),
                                 (0, -1, (i, k), (i + 1, k)), (0, 1, (i, k + 1), (i + 1, k + 1))):
                if not solid(i + di, k + dk):
                    bm.faces.new((vert(*a, y0), vert(*b, y0), vert(*b, y1), vert(*a, y1)))
    return _mesh(bm, mat)


def pack(x, z, h, color, y=0.09, tilt=0.0):
    """Bustina gigante da vetrina: corpo, saldature in alto e in basso, etichetta crema."""
    w = h * 0.68
    parts = [pipeline.rbox((w, 0.05, h), (x, y, z + h / 2), 0.012, color, segments=1, rot=(0, tilt, 0))]
    parts.append(pipeline.rbox((w + 0.02, 0.03, h * 0.09), (x, y, z + h * 0.95), 0, "metal_steel"))
    parts.append(star(x, z + h * 0.47, h * 0.2, y - 0.045, y - 0.02, "paper_cream"))
    return parts


def crate(x, z, w, h, color, y=0.095):
    """Box di bustine: scatola col coperchio crema e una fascia."""
    return [box(x, z, w, h * 0.9, y - 0.045, y + 0.045, color),
            box(x, z + h * 0.72, w + 0.03, h * 0.28, y - 0.055, y + 0.05, "paint_cream"),
            star(x, z + h * 0.36, h * 0.2, y - 0.055, y - 0.04, "paper_cream")]


def card(x, z, h, color, y=0.12):
    """Carta gigante appesa al fondo: bordo crema, campo di colore e una creatura tonda."""
    w = h * 0.7
    return [box(x, z, w, h, y - 0.015, y + 0.015, "paint_cream", 0.01),
            box(x, z + h * 0.32, w * 0.84, h * 0.58, y - 0.025, y, color, 0),
            pipeline.ball((w * 0.25, 0.03, w * 0.25), (x, y - 0.03, z + h * 0.58), "plastic_glossy_cream", 10, 6),
            box(x, z + h * 0.1, w * 0.84, h * 0.14, y - 0.022, y, "plastic_grey", 0)]


def showcase(x, z, w, h, level, shift, mullions=0, transom=False, arch=False):
    """Vetrina incassata: fondo, ripiano con la merce, vetro e cornice spessa."""
    look = LEVELS[level]
    f = 0.1
    parts = [pane(x, z, w, h, RECESS - 0.005, look["back"])]
    parts.append(box(x, z, w, 0.14, 0.03, RECESS, "wood_light" if level < 3 else look["paint"]))
    # La merce: carte appese in alto, bustine e box sul ripiano. Pochi pezzi grossi.
    count = max(3, round(w / 0.62))
    floor = z + 0.14
    room = h - 0.14 - f
    for i in range(count):
        cx = x - w / 2 + w * (i + 0.5) / count
        color = PACKS[(i * 3 + shift) % len(PACKS)]
        kind = (i + shift) % 3
        tall = min(room * 0.62, 0.72)
        if level >= 4 and kind == 1:
            parts += crate(cx, floor, 0.44, 0.34, color)
            parts += crate(cx, floor + 0.35, 0.36, 0.28, PACKS[(i + shift + 3) % len(PACKS)])
        elif kind == 1:
            parts += card(cx, floor + 0.12, min(room * 0.78, 0.95), color)
        else:
            parts += pack(cx, floor, tall if kind == 0 else tall * 0.8, color)
    parts.append(pane(x, z, w, h, 0.02, "glass_clear"))
    for side in (-1, 1):
        parts.append(box(x + side * (w - f) / 2, z, f, h, -OUT, 0.06, look["frame"]))
    parts.append(box(x, z + h - f, w, f, -OUT, 0.06, look["frame"]))
    parts.append(box(x, z, w, f, -OUT, 0.06, look["frame"]))
    for i in range(mullions):
        cx = x - w / 2 + w * (i + 1) / (mullions + 1)
        parts.append(box(cx, z + f, 0.07, h - 2 * f, -OUT * 0.8, 0.05, look["frame"], 0))
    if transom:
        parts.append(box(x, z + h * 0.76, w - 2 * f, 0.06, -OUT * 0.8, 0.05, look["frame"], 0))
    if arch:
        rise = min(0.42, w * 0.3)
        a = w / 2 - f * 0.5
        top = z + h - f * 0.5
        for side in (-1, 1):
            curve = [(x + side * math.cos(t * math.pi / 12) * a, top - rise + math.sin(t * math.pi / 12) * rise)
                     for t in range(7)]
            parts.append(plate(curve + [(x + side * a, top)], -OUT * 0.9, 0.05, look["paint"]))
    return parts


def lamp(x, z, out, metal):
    """Lampada a collo d'oca sopra l'insegna."""
    return [rod((x, 0, z), (x, -out * 0.7, z + 0.16), 0.022, metal),
            rod((x, -out * 0.7, z + 0.16), (x, -out, z + 0.06), 0.022, metal),
            pipeline.lathe([(0.14, -0.1), (0.12, -0.04), (0.05, 0.05)], (x, -out, z), metal, 10),
            pipeline.ball((0.065, 0.065, 0.05), (x, -out, z - 0.1), "emissive_warm", 8, 5)]


# --- tende ------------------------------------------------------------------------------------

AWNING_TOP, AWNING_LOW, AWNING_OUT = 2.38, 2.08, 0.9


def _strips(x, w, step=0.42):
    n = max(3, round(w / step))
    n += 1 - n % 2  # dispari: comincia e finisce col colore del negozio
    for i in range(n):
        yield i, x - w / 2 + w * i / n, x - w / 2 + w * (i + 1) / n


def _scallop(a, b, mat):
    c, r = (a + b) / 2, (b - a) / 2
    points = [(a, AWNING_LOW + 0.03), (b, AWNING_LOW + 0.03)]
    points += [(c + math.cos(-t * math.pi / 4) * r, AWNING_LOW - 0.09 + math.sin(-t * math.pi / 4) * 0.09)
               for t in range(5)]
    return plate(points, -AWNING_OUT - 0.025, -AWNING_OUT, mat)


def awning(x, w, style, fabric, metal):
    """Tenda da sole: 0 a righe con la smerlatura, 1 bombata, 2 tinta unita col bordo dritto."""
    parts = []
    if style == 1:
        arc = [(-AWNING_OUT * math.sin(t * math.pi / 10), AWNING_LOW - 0.05 + 0.36 * math.cos(t * math.pi / 10))
               for t in range(6)]
        for i, a, b in _strips(x, w, 0.6):
            mat = fabric if i % 2 == 0 else "fabric_cream"
            parts.append(side_plate(arc + [(0, arc[-1][1])], a, b, mat))
        parts.append(box(x, AWNING_LOW - 0.1, w + 0.02, 0.07, -AWNING_OUT - 0.02, -AWNING_OUT + 0.03, "fabric_cream"))
        return parts
    slope = [(0, AWNING_TOP), (-AWNING_OUT, AWNING_LOW + 0.04), (-AWNING_OUT, AWNING_LOW), (0, AWNING_TOP - 0.08)]
    if style == 0:
        for i, a, b in _strips(x, w):
            mat = fabric if i % 2 == 0 else "fabric_cream"
            parts.append(side_plate(slope, a, b, mat))
            parts.append(_scallop(a, b, mat))
    else:
        parts.append(side_plate(slope, x - w / 2, x + w / 2, fabric))
        parts.append(box(x, AWNING_LOW - 0.16, w, 0.2, -AWNING_OUT - 0.03, -AWNING_OUT, fabric, 0))
        parts.append(box(x, AWNING_LOW - 0.17, w, 0.05, -AWNING_OUT - 0.045, -AWNING_OUT + 0.01, "fabric_cream", 0))
    for side in (-1, 1):
        at = x + side * (w / 2 - 0.05)
        parts.append(rod((at, 0, AWNING_LOW - 0.12), (at, -AWNING_OUT + 0.04, AWNING_LOW), 0.018, metal))
    return parts


def canopy(x, w, style):
    """Pensilina del Megastore, spessa e squadrata: bordo a strisce, giallo pieno o col neon."""
    z, out = 2.42, 0.95
    parts = [box(x, z, w, 0.12, -out, 0, "metal_steel", 0.02)]
    if style == 0:
        n = round(w / 0.5)
        for i in range(n):
            a = x - w / 2 + w * i / n
            step = w / n
            mat = "paint_shop_6" if i % 2 == 0 else "paint_night"
            parts.append(box(a + step / 2, z - 0.06, step, 0.3, -out - 0.05, -out, mat, 0))
    elif style == 1:
        parts.append(box(x, z - 0.06, w, 0.34, -out - 0.06, -out, "paint_shop_6", 0.02))
        for i in range(round(w / 1.1)):
            parts.append(star(x - w / 2 + 0.55 + i * (w - 1.1) / (round(w / 1.1) - 1), z + 0.11, 0.13,
                              -out - 0.085, -out - 0.05, "paint_night"))
    else:
        parts.append(box(x, z - 0.06, w, 0.34, -out - 0.05, -out, "paint_night", 0.02))
        for h in (0.03, 0.2):
            parts.append(rod((x - w / 2 + 0.1, -out - 0.08, z + h), (x + w / 2 - 0.1, -out - 0.08, z + h),
                             0.024, "emissive_neon", 5))
    for i in range(3):
        at = x + (i - 1) * (w / 2 - 0.4)
        parts.append(rod((at, 0, z + 0.62), (at, -out + 0.1, z + 0.1), 0.025, "metal_steel"))
    return parts


# --- insegne ----------------------------------------------------------------------------------

def sign(level, style, w, h, z):
    """Insegna col posto per il nome: `z` è il centro. 0 squadrata, 1 coi capi tondi, 2 con lo
    stemma in cima; in fondo a sinistra l'insegna a bandiera, che si legge camminando."""
    look = LEVELS[level]
    frame = {1: "wood_light", 2: "paint_cream", 3: "wood_dark", 4: "paint_steel", 5: "paint_gold", 6: "paint_steel"}[level]
    panel = {4: "emissive_sign", 6: "paint_night"}.get(level, look["paint"])
    t, out = 0.09 if level < 6 else 0.12, 0.2
    parts = []
    if style == 1:
        r = h / 2
        def pill(grow, y0, y1, mat):
            k = r + grow
            points = [(w / 2 - r + math.cos(a) * k, z + math.sin(a) * k)
                      for a in [math.pi * (i / 8 - 0.5) for i in range(9)]]
            points += [(-w / 2 + r + math.cos(a) * k, z + math.sin(a) * k)
                       for a in [math.pi * (i / 8 + 0.5) for i in range(9)]]
            return plate(points, y0, y1, mat)
        parts += [pill(t, -out, 0, frame), pill(0, -out - 0.02, -out + 0.02, panel)]
    else:
        parts.append(box(0, z - h / 2 - t, w + 2 * t, h + 2 * t, -out, 0, frame, 0.025))
        parts.append(box(0, z - h / 2, w, h, -out - 0.02, -out + 0.02, panel, 0.01))
    if style == 2:
        r = h * 0.62
        parts.append(disc(0, z + h / 2 + t * 0.4, r, -out + 0.01, 0, frame, 10, 0, math.pi))
        parts.append(disc(0, z + h / 2 + t * 0.4, r - t, -out - 0.01, -out + 0.02, look["paint"], 10, 0, math.pi))
        parts.append(star(0, z + h / 2 + t + r * 0.36, r * 0.42, -out - 0.045, -out, "paper_cream" if level < 5 else "paint_gold"))
    if level == 5 or level == 6:
        # Lampadine tutt'attorno (livello 5), tubo al neon (Megastore).
        a, b = w / 2 + t / 2, h / 2 + t / 2
        if level == 5:
            n = round(w / 0.62)
            for i in range(n + 1):
                for side in (-1, 1):
                    if style == 1 and i in (0, n):
                        continue
                    if style == 2 and side == 1 and abs(-a + 2 * a * i / n) < h * 0.62:
                        continue
                    parts.append(pipeline.ball((0.045, 0.045, 0.045), (-a + 2 * a * i / n, -out - 0.02, z + side * b),
                                               "emissive_warm", 6, 4))
        else:
            c = a if style != 1 else w / 2 - h / 2
            for side in (-1, 1):
                parts.append(rod((-c, -out - 0.05, z + side * b), (c, -out - 0.05, z + side * b), 0.035, "emissive_neon", 5))
                if style != 1:
                    parts.append(rod((side * c, -out - 0.05, z - b), (side * c, -out - 0.05, z + b), 0.035, "emissive_neon", 5))
    if level <= 3 and style != 2:
        for i in range(level + 1):
            parts += lamp(-w / 2 + w * (i + 0.5) / (level + 1), z + h / 2 + 0.2, 0.5, look["metal"])
    elif level <= 3:
        for side in (-1, 1):
            parts += lamp(side * w * 0.36, z + h / 2 + 0.2, 0.5, look["metal"])
    return parts


def blade(level, style, x, z):
    """Insegna a bandiera, di taglio sul muro: carta, moneta o bustina."""
    look = LEVELS[level]
    k = 1.0 if level < 6 else 1.7
    y = -0.2 - 0.32 * k
    lit = "emissive_sign" if level == 4 else "emissive_neon" if level == 6 else "paint_cream"
    parts = [rod((x, 0, z + 0.5 * k), (x, y - 0.3 * k, z + 0.5 * k), 0.025 * k, look["metal"])]

    def turned(points, half, mat):
        return side_plate([(y + a * k, z + b * k) for a, b in points], x - half, x + half, mat)

    def ring(r, sides=14):
        return [(math.cos(2 * math.pi * i / sides) * r, math.sin(2 * math.pi * i / sides) * r) for i in range(sides)]

    def star5(r):
        return [(math.cos(math.pi / 2 + i * math.pi / 5) * (r if i % 2 == 0 else r / 2),
                 math.sin(math.pi / 2 + i * math.pi / 5) * (r if i % 2 == 0 else r / 2)) for i in range(10)]

    def rect(w, h, c=0.05):
        a, b = w / 2, h / 2
        return [(-a + c, -b), (a - c, -b), (a, -b + c), (a, b - c), (a - c, b), (-a + c, b), (-a, b - c), (-a, -b + c)]

    if style == 0:
        parts += [turned(rect(0.58, 0.82), 0.05, lit), turned(rect(0.44, 0.68), 0.065, look["paint"]),
                  turned(star5(0.18), 0.08, "paper_cream")]
    elif style == 1:
        parts += [turned(ring(0.4), 0.05, lit), turned(ring(0.32), 0.065, look["paint"]),
                  turned([(0, 0.2), (0.14, 0), (0, -0.2), (-0.14, 0)], 0.08, "paper_cream")]
    else:
        parts += [turned(rect(0.54, 0.8, 0.03), 0.06, look["paint"]), turned(rect(0.58, 0.1, 0.0), 0.05, "metal_steel"),
                  turned(star5(0.17), 0.075, "paper_cream")]
        parts[-2].location.z = 0.36 * k
        pipeline._place(parts[-2], parts[-2].location)
    for side in (-1, 1):
        parts.append(rod((x, y + side * 0.17 * k, z + 0.36 * k), (x, y + side * 0.17 * k, z + 0.5 * k), 0.014 * k, look["metal"]))
    return parts


# --- arredo del marciapiede -------------------------------------------------------------------

DECOR = {  # legno o metallo delle strutture, colore delle sedute, vasi
    1: ("wood_light", "paint_shop", "plastic_terracotta"),
    2: ("plastic_glossy_cream", "paint_shop_2", "plastic_glossy_cream"),
    3: ("wood_dark", "paint_shop_3", "paint_cream"),
    4: ("paint_steel", "paint_shop_4", "plastic_grey"),
    5: ("paint_gold", "paint_shop_5", "stone_dark"),
    6: ("paint_steel", "paint_shop_6", "paint_night"),
}


def table(x, y, level):
    """Tavolino tondo con due sedie e una partita lasciata a metà."""
    frame, seat, _ = DECOR[level]
    parts = [pipeline.lathe([(0.33, 0.73), (0.34, 0.76), (0.32, 0.79)], (x, y, 0), seat, 14),
             pipeline.lathe([(0.2, 0.0), (0.18, 0.06), (0.045, 0.12), (0.045, 0.74)], (x, y, 0), frame, 10)]
    for i, (dx, dy, turn) in enumerate(((-0.12, -0.05, 15), (0.02, -0.1, -8), (0.13, 0.06, 40))):
        parts.append(pipeline.rbox((0.09, 0.13, 0.012), (x + dx, y + dy, 0.797), 0, PACKS[i * 2], rot=(0, 0, turn)))
    for side in (-1, 1):
        cx = x + side * 0.6
        parts.append(pipeline.rbox((0.4, 0.4, 0.06), (cx, y, 0.46), 0.02, seat, segments=1))
        parts.append(pipeline.rbox((0.05, 0.4, 0.3), (cx + side * 0.2, y, 0.8), 0.02, seat, segments=1, rot=(0, side * 8, 0)))
        for a in (-1, 1):
            for b in (-1, 1):
                parts.append(pipeline.rbox((0.045, 0.045, 0.46), (cx + a * 0.16, y + b * 0.16, 0.23), 0, frame))
            parts.append(pipeline.rbox((0.045, 0.045, 0.34), (cx + side * 0.18, y + a * 0.16, 0.62), 0, frame))
    return parts, [((1.64, 0.62, 0.95), (x, y, 0.475))]


def easel(x, y, level):
    """Cavalletto con una carta disegnata."""
    frame, seat, _ = DECOR[level]
    parts = []
    for side in (-1, 1):
        parts.append(pipeline.rbox((0.58, 0.04, 0.95), (x, y + side * 0.13, 0.47), 0.012, frame, segments=1, rot=(side * 14, 0, 0)))
    front = [pipeline.rbox((0.46, 0.03, 0.76), (x, y - 0.158, 0.49), 0.01, "paper_cream", segments=1, rot=(-14, 0, 0)),
             pipeline.rbox((0.36, 0.03, 0.4), (x, y - 0.158, 0.57), 0, seat, rot=(-14, 0, 0))]
    front.append(pipeline.ball((0.11, 0.03, 0.11), (x, y - 0.17, 0.58), "plastic_glossy_cream", 10, 6))
    return parts + front, [((0.6, 0.5, 0.95), (x, y, 0.475))]


def planter(x, y, w, level, seed):
    """Fioriera bassa: cassetta spessa, cespugli a palla e fiori grossi."""
    frame, _, pot = DECOR[level]
    parts = [pipeline.rbox((w, 0.46, 0.42), (x, y, 0.21), 0.03, pot, segments=1),
             pipeline.rbox((w + 0.06, 0.52, 0.08), (x, y, 0.42), 0.02, frame, segments=1)]
    n = max(2, round(w / 0.36))
    for i in range(n):
        cx = x - w / 2 + w * (i + 0.5) / n
        r = (0.2, 0.27, 0.22)[(i * 2 + seed) % 3]
        parts.append(pipeline.ball((0.25, 0.22, r), (cx, y + (0.04 if i % 2 else -0.03), 0.48 + r * 0.35),
                                   ("fir_green", "palm_green")[(i + seed) % 2], 7, 5, rot=(0, 0, i * 37)))
        color = ("plastic_pink", "plastic_glossy_yellow", "plastic_white")[(i + seed) % 3]
        for dx, dy, up in ((-0.07, -0.13, 1.1), (0.08, -0.02, 1.36)):
            parts.append(pipeline.ball((0.085, 0.085, 0.06), (cx + dx, y + dy, 0.48 + r * up), color, 6, 4))
    return parts, [((w + 0.06, 0.52, 0.8), (x, y, 0.4))]


def topiary(x, y, level):
    """Vaso con l'alberello a due palle."""
    frame, _, pot = DECOR[level]
    parts = [pipeline.lathe([(0.25, 0.0), (0.25, 0.08), (0.19, 0.09), (0.24, 0.38), (0.27, 0.38), (0.27, 0.46), (0.2, 0.46)], (x, y, 0), pot, 10),
             rod((x, y, 0.4), (x, y, 1.3), 0.035, "wood_dark"),
             pipeline.ball((0.3, 0.3, 0.28), (x, y, 0.82), "fir_green", 10, 7),
             pipeline.ball((0.21, 0.21, 0.2), (x, y, 1.28), "fir_green", 10, 7)]
    return parts, [((0.54, 0.54, 1.45), (x, y, 0.725))]


def bike(x, y, color):
    """Bicicletta di lato, parcheggiata lungo la vetrina."""
    parts = []
    for side in (-1, 1):
        parts.append(hoop((x + side * 0.5, y, 0.34), 0.29, 0.045, "rubber_dark"))
        parts.append(disc(x + side * 0.5, 0.34, 0.06, y - 0.05, y + 0.05, "metal_steel", 8))
        parts.append(rod((x + side * 0.5, y, 0.07), (x + side * 0.5, y, 0.61), 0.012, "metal_steel", 4))
        parts.append(rod((x + side * 0.5 - 0.27, y, 0.34), (x + side * 0.5 + 0.27, y, 0.34), 0.012, "metal_steel", 4))
    a, b, c, d = (-0.5, 0.34), (-0.06, 0.36), (0.36, 0.78), (-0.2, 0.78)
    for p, q in ((a, b), (b, c), (d, c), (b, d), (a, d), (c, (0.5, 0.34))):
        parts.append(rod((x + p[0], y, p[1]), (x + q[0], y, q[1]), 0.032, color))
    parts.append(rod((x - 0.2, y, 0.76), (x - 0.23, y, 0.92), 0.022, "metal_steel"))
    parts.append(pipeline.ball((0.15, 0.08, 0.05), (x - 0.24, y, 0.95), "rubber_dark", 8, 5))
    parts.append(rod((x + 0.36, y, 0.76), (x + 0.33, y, 1.0), 0.022, "metal_steel"))
    parts.append(rod((x + 0.33, y - 0.24, 1.0), (x + 0.33, y + 0.24, 1.0), 0.028, "rubber_dark"))
    parts.append(pipeline.rbox((0.24, 0.3, 0.2), (x + 0.52, y, 0.86), 0.02, "wood_light", segments=1))
    return parts


def bike_park(x, y, count, level):
    """Parcheggetto: rastrelliera di archi, una bici sì e una no, e il palo con la P."""
    frame, seat, _ = DECOR[level]
    parts, boxes = [], []
    step = 1.75
    for i in range(count):
        cx = x + i * step
        for a, b in (((-0.3, 0), (-0.3, 0.6)), ((-0.3, 0.6), (-0.16, 0.76)), ((-0.16, 0.76), (0.16, 0.76)),
                     ((0.16, 0.76), (0.3, 0.6)), ((0.3, 0.6), (0.3, 0))):
            parts.append(rod((cx + a[0], y + 0.16, a[1]), (cx + b[0], y + 0.16, b[1]), 0.035, frame))
        if i % 3 != 2:
            parts += bike(cx, y - 0.06, seat if i % 2 == 0 else PACKS[(level + i) % len(PACKS)])
            boxes.append(((1.6, 0.5, 1.0), (cx, y, 0.5)))
        else:
            boxes.append(((0.7, 0.2, 0.8), (cx, y + 0.16, 0.4)))
    return parts, boxes


def park_sign(x, y):
    """Palo col cartello blu del parcheggio: la P è un segnale, non una parola da tradurre."""
    parts = [rod((x, y, 0), (x, y, 1.75), 0.035, "metal_steel"),
             box(x, 1.32, 0.46, 0.46, y - 0.075, y - 0.035, "plastic_white", 0.015),
             box(x, 1.35, 0.4, 0.4, y - 0.085, y - 0.04, "plastic_blue", 0.01)]
    for dx, dz, w, h in ((-0.08, 0.07, 0.06, 0.26), (0.02, 0.27, 0.16, 0.06), (0.02, 0.16, 0.16, 0.06), (0.08, 0.16, 0.06, 0.17)):
        parts.append(box(x + dx, 1.35 + dz, w, h, y - 0.095, y - 0.06, "plastic_white", 0))
    return parts, [((0.16, 0.16, 1.8), (x, y, 0.9))]


# --- fine -------------------------------------------------------------------------------------

def count(obj):
    return sum(len(p.vertices) - 2 for p in obj.data.polygons)


def collisions(obj, boxes):
    """Scatole di collisione figlie di `obj`: in Godot spariscono con lui."""
    for i, (size, center) in enumerate(boxes):
        body = pipeline.rbox(size, center, 0, "plastic_grey")
        body.name = body.data.name = "%sBody%d-convcolonly" % (obj.name, i)
        body.parent = obj
