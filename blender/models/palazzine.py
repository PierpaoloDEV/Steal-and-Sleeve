"""Kit modulare delle palazzine che riempiono la strada (SPEC §3.1, guida di stile §1 e §8).

Un pezzo per nodo, tutti nello stesso `.glb`; `scripts/city/palazzine.gd` li mette in fila, li
impila e li fonde in una mesh sola. Il fronte è −Y, l'origine è al centro della base sul filo
della facciata (y = 0). I pezzi sono solo quello che sporge dal muro: il muro è la massa
dietro, che fa il codice. Il numero nel nome è la larghezza in metri:

- `ground_<l>_<a|b>`: piano terra alto 3,1 m; `a` portone e finestre, `b` bottega chiusa;
- `storey_<l>_<a|b|c>`: piano alto 2,95 m; `a` persiane, `b` balcone, `c` fioriere;
- `roof_<l>_pitched`, `roof_<l>_flat`: tetto a falde profondo 8,4 m, o cornicione;
- `edge`: lo spigolo tra una palazzina e l'altra, alto 1 m; `dormer` e `chimney` sul tetto.

Tre materiali sono segnaposto che il codice sostituisce coi colori del tema: `plaster_warm` il
muro, `paint_shop` persiane e portoni, `roof_slate` il tetto.
Lancio: blender -b -P blender/models/palazzine.py
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import bmesh  # noqa: E402
import bpy  # noqa: E402
import pipeline  # noqa: E402

GROUND, STOREY, DEPTH = 3.1, 2.95, 8.4
RISE = 1.9  # quanto sale il colmo sulla gronda
EAVE = 0.35  # quanto sporge la gronda
WALL, ACCENT, ROOF = "plaster_warm", "paint_shop", "roof_slate"
TRIM, PANE, DARK = "paint_cream", "window_pane", "plastic_dark"
# Budget di ogni pezzo, in triangoli (guida di stile §1).
BUDGET = {"ground": 1100, "storey": 1100, "roof": 400, "edge": 60, "dormer": 260, "chimney": 120}

pipeline.empty_scene()
made = []


def block(x, z, w, h, out, mat, bevel=0.015, back=0.0):
    """Un pezzo appoggiato al muro: centro x, base z, sporge `out` dal filo della facciata."""
    return pipeline.rbox((w, out + back, h), (x, (back - out) / 2, z + h / 2), bevel, mat, segments=1)


def finish(parts, name):
    """Unisce i pezzi e toglie le facce contro il muro, che non si vedono mai."""
    obj = pipeline.join(parts, name)
    if not name.startswith(("roof", "dormer", "chimney")):
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        hidden = [f for f in bm.faces if f.normal.y > 0.6 and f.calc_center_median().y > -0.02]
        bmesh.ops.delete(bm, geom=hidden, context="FACES")
        bm.to_mesh(obj.data)
        bm.free()
    count = sum(len(p.vertices) - 2 for p in obj.data.polygons)
    limit = BUDGET[name.split("_")[0]]
    if count > limit:
        raise SystemExit("%s: %d triangoli, il budget è %d" % (name, count, limit))
    made.append((name, count))
    return obj


def window(x, z, w, h, style, shutters=True):
    """Finestra con cornice spessa, architrave e davanzale; `style` cambia il contorno."""
    parts = [block(x, z, w - 0.1, h, 0.02, PANE, 0)]
    f = 0.1
    for side in (-1, 1):
        parts.append(block(x + side * (w - f) / 2, z, f, h, 0.09, TRIM))
    parts.append(block(x, z + h - 0.02, w + 0.16, 0.16, 0.14, TRIM, 0.02))
    parts.append(block(x, z - 0.1, w + 0.2, 0.12, 0.17, TRIM, 0.02))
    parts.append(block(x, z, 0.06, h, 0.06, TRIM, 0))
    if style != "b":
        parts.append(block(x, z + h * 0.58, w, 0.06, 0.06, TRIM, 0))
    if shutters:
        s = w * 0.4
        for side in (-1, 1):
            c = x + side * (w + s) / 2 + side * 0.02
            parts.append(block(c, z + 0.02, s, h - 0.04, 0.06, ACCENT))
            for k in (0.12, 0.55):
                parts.append(block(c, z + h * k, s * 0.66, h * 0.33, 0.085, ACCENT, 0))
    return parts


def flower_box(x, z, w):
    """Fioriera sul davanzale: cassetta, foglie e tre fiori grossi."""
    parts = [pipeline.rbox((w, 0.24, 0.2), (x, -0.24, z - 0.02), 0.02, "wood_dark", segments=1)]
    for k, r in ((-0.24, 0.17), (0.24, 0.15)):
        parts.append(pipeline.ball((w * 0.27, 0.14, r), (x + k * w, -0.25, z + 0.14), "plastic_leaf", 7, 4))
    for k in (-0.34, -0.05, 0.28):
        parts.append(pipeline.ball((0.09, 0.08, 0.08), (x + k * w, -0.37, z + 0.22), "plastic_pink", 5, 3))
    return parts


def balcony(x, w):
    """Balcone con la portafinestra: soletta spessa, mensole, ringhiera di pochi ferri grossi."""
    parts = window(x, 0.2, 1.1, 2.15, "b", True)
    out = 0.5
    parts.append(block(x, 0.0, w, 0.16, out, TRIM, 0.02))
    for side in (-1, 1):
        parts.append(block(x + side * (w / 2 - 0.3), -0.22, 0.16, 0.24, 0.34, TRIM, 0.02))
        parts.append(pipeline.rbox((0.05, out - 0.08, 0.07), (x + side * (w / 2 - 0.05), -out / 2, 1.05),
                                   0, DARK))
    parts.append(pipeline.rbox((w, 0.07, 0.07), (x, -out + 0.06, 1.05), 0.012, DARK, segments=1))
    n = max(4, round(w / 0.36))
    for i in range(n + 1):
        bar = x - w / 2 + 0.05 + i * (w - 0.1) / n
        parts.append(pipeline.rbox((0.045, 0.045, 0.88), (bar, -out + 0.06, 0.6), 0, DARK))
    return parts


def bays(w):
    """I centri delle finestre di una facciata larga `w`."""
    n = {1: 0, 2: 1, 3: 1, 4: 2, 5: 2, 6: 3, 7: 3, 8: 3}[w]
    return [(-w / 2 + w * (i + 0.5) / n) for i in range(n)]


def storey(w, style):
    parts = [block(0, 0, w, 0.16, 0.06, TRIM)]
    centers = bays(w)
    if not centers:  # la lesena col pluviale
        parts.append(block(0, 0, 0.12, STOREY, 0.12, "metal_copper", 0.02))
        parts.append(block(0, 1.4, 0.2, 0.1, 0.14, "metal_copper", 0.015))
        return parts
    if style == "b":
        wide = 2.2 if w < 6 else 2.8
        parts += balcony(0, wide)
        side = (w / 2 + wide / 2) / 2
        if w >= 6:
            for s in (-1, 1):
                parts += window(s * side, 1.12, 0.8, 1.4, "b", False)
        return parts
    for x in centers:
        if style == "a":
            parts += window(x, 1.12, 0.95, 1.4, "a", True)
        else:
            parts += window(x, 1.25, 1.35 if w > 2 else 1.1, 1.3, "c", False)
            parts += flower_box(x, 1.25, 1.35 if w > 2 else 1.1)
    return parts


def door(x, w=1.3):
    """Portone a due ante sotto un sopraluce, con la cornice spessa e la lampada accanto."""
    h = 2.2
    parts = [block(x, 0, w, h, 0.04, ACCENT, 0), block(x, h, w, 0.4, 0.02, PANE, 0)]
    for side in (-1, 1):
        parts.append(block(x + side * (w / 2 + 0.08), 0, 0.18, h + 0.42, 0.11, TRIM, 0.02))
        for z, tall in ((0.25, 0.7), (1.15, 0.85)):
            parts.append(block(x + side * w / 4, z, w / 2 - 0.2, tall, 0.075, ACCENT, 0.012))
        parts.append(pipeline.ball((0.045, 0.045, 0.045), (x + side * 0.08, -0.1, 1.05), "metal_brass", 6, 4))
    parts.append(block(x, h - 0.05, w, 0.1, 0.09, TRIM))
    parts.append(block(x, h + 0.4, w + 0.5, 0.18, 0.18, TRIM, 0.02))
    return parts


def closed_shop(x, w):
    """Bottega chiusa: serranda abbassata a fasce larghe, telaio e fascia senza scritte."""
    parts = [block(x, 0.12, w - 0.2, 2.2, 0.03, "metal_steel", 0)]
    for i in range(5):
        parts.append(block(x, 0.16 + i * 0.43, w - 0.24, 0.36, 0.06, "metal_steel"))
    for side in (-1, 1):
        parts.append(block(x + side * (w / 2 - 0.09), 0, 0.2, 2.4, 0.11, ACCENT, 0.02))
    parts.append(block(x, 2.34, w, 0.46, 0.12, ACCENT, 0.02))
    parts.append(block(x, 2.8, w + 0.12, 0.1, 0.2, TRIM, 0.02))
    parts.append(block(x, 2.44, w - 0.5, 0.26, 0.135, TRIM, 0))
    return parts


def ground(w, style):
    parts = []
    if w == 1:
        parts.append(block(0, 0, 1, 0.42, 0.05, "stone_grey"))
        parts.append(block(0, 0.42, 0.12, GROUND - 0.42, 0.12, "metal_copper", 0.02))
        return parts
    if style == "b":
        shops = {3: [(0, 2.5)], 4: [(-0.65, 2.3)], 5: [(-0.7, 3.1)], 6: [(-0.75, 4.0)],
                 7: [(-1.75, 3.0), (2.2, 2.2)], 8: [(-2.2, 3.1), (2.2, 3.1)]}[w]
        doors = {4: 1.25, 5: 1.75, 6: 2.2, 7: 0.5, 8: 0}
        for x, wide in shops:
            parts += closed_shop(x, wide)
        if w in doors:
            parts += door(doors[w], 0.9 if w < 6 or w == 7 else 1.0)
        return parts
    centers = bays(w)
    entry = {2: 0, 3: 0, 4: 1, 5: 1, 6: 1, 7: 1, 8: 0}[w]
    # Lo zoccolo si ferma ai lati del portone.
    for a, b in ((-w / 2, centers[entry] - 0.8), (centers[entry] + 0.8, w / 2)):
        parts.append(block((a + b) / 2, 0, b - a, 0.42, 0.05, "stone_grey"))
    for i, x in enumerate(centers):
        parts += door(x) if i == entry else window(x, 1.05, 0.95, 1.45, "a", True)
    return parts


def slab(points, w, mat):
    """Prisma lungo x con la sezione `points` (y, z), in senso orario visto da +x."""
    bm = bmesh.new()
    rings = [[bm.verts.new((s * w / 2, y, z)) for y, z in points] for s in (-1, 1)]
    n = len(points)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((rings[0][i], rings[0][j], rings[1][j], rings[1][i]))
    bm.faces.new(rings[0])
    bm.faces.new(rings[1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("slab")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("slab", mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(pipeline.material(mat))
    return obj


def height(y):
    """La quota della falda in `y`, dalla gronda davanti a quella dietro."""
    return RISE * (1 - abs(y - DEPTH / 2) / (DEPTH / 2))


def pitched(w):
    parts = [slab([(0, 0), (DEPTH / 2, RISE), (DEPTH, 0)], w - 0.02, WALL)]
    # Tre corsi di tegole a gradino sulla falda davanti, uno solo dietro (non si vede).
    ys = [-EAVE, 1.0, 2.6, DEPTH / 2 + 0.1]
    for i in range(3):
        a, b = ys[i], ys[i + 1] + (0.12 if i < 2 else 0)
        parts.append(slab([(a, height(a) + 0.02), (a, height(a) + 0.2), (b, height(b) + 0.1),
                           (b, height(b) - 0.02)], w, ROOF))
    a, b = DEPTH + EAVE, DEPTH / 2 - 0.1
    parts.append(slab([(a, height(a)), (a, height(a) + 0.14), (b, height(b) + 0.14), (b, height(b))], w, ROOF))
    parts.append(pipeline.rbox((w, 0.42, 0.2), (0, DEPTH / 2, RISE + 0.16), 0.05, ROOF, segments=1))
    # Cornicione sotto la gronda e grondaia.
    parts.append(block(0, -0.3, w, 0.26, 0.16, TRIM, 0.03))
    parts.append(pipeline.rbox((w, 0.16, 0.16), (0, -EAVE - 0.06, height(-EAVE) + 0.05), 0.04,
                               "metal_copper", segments=1))
    # Coppi grossi sulla falda, uno ogni metro.
    for i in range(w):
        x = -w / 2 + 0.5 + i
        parts.append(pipeline.rbox((0.2, 4.6, 0.12), (x, 1.92, height(1.92) + 0.17), 0, ROOF,
                                   rot=(math.degrees(math.atan2(RISE, DEPTH / 2)), 0, 0)))
    return parts


def flat(w):
    """Cornicione con le mensole e il muretto del terrazzo."""
    parts = [block(0, -0.28, w, 0.2, 0.08, TRIM), block(0, -0.08, w, 0.2, 0.2, TRIM, 0.03, 0.3)]
    parts.append(block(0, 0.1, w, 0.42, 0.03, WALL, 0.02, 0.2))
    parts.append(block(0, 0.5, w, 0.1, 0.1, TRIM, 0.02, 0.27))
    if w > 1:
        for i in range(w):
            parts.append(block(-w / 2 + 0.5 + i, -0.26, 0.16, 0.2, 0.17, TRIM, 0))
    return parts


for width in range(1, 9):
    styles = "a" if width == 1 else "ac" if width < 4 else "abc"
    for s in styles:
        finish(storey(width, s), "storey_%d_%s" % (width, s))
    for s in ("a" if width < 3 else "ab"):
        finish(ground(width, s), "ground_%d_%s" % (width, s))
    finish(pitched(width), "roof_%d_pitched" % width)
    finish(flat(width), "roof_%d_flat" % width)

finish([block(0, 0, 0.22, 1, 0.075, TRIM, 0.02)], "edge")

# Abbaino, posato sulla falda davanti: base alla quota del filo della facciata.
dormer = [pipeline.rbox((1.5, 2.2, 1.5), (0, 1.9, 1.05), 0.02, WALL, segments=1)]
dormer += [slab([(0.62, 1.75), (0.62, 1.92), (3.3, 2.05), (3.3, 1.88)], 1.8, ROOF)]
for piece in window(0, 0.0, 0.8, 0.8, "b", False):
    piece.location = (0, 0.8, 0.85)
    dormer.append(piece)
finish(dormer, "dormer")
finish([pipeline.rbox((0.6, 0.6, 1.7), (0, 3.0, 1.95), 0.03, WALL, segments=1),
        pipeline.rbox((0.8, 0.8, 0.18), (0, 3.0, 2.84), 0.03, TRIM, segments=1)], "chimney")

for name, count in made:
    print("%-20s %d" % (name, count))
pipeline.export(
    pipeline.path("assets", "models", "palazzine.glb"),
    pipeline.path("blender", "models", "palazzine.blend"),
)
