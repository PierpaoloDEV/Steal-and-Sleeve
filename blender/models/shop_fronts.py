"""Quello che sporge dalle facciate dei negozi, livelli 1–6: insegne, tende, arredo del marciapiede.

Un `.glb` per livello: `Trim` c'è sempre (cornicione, davanzali), poi tre varianti ciascuno di
`Sign0…2` (insegna e insegna a bandiera), `Awning0…2` (tende) e `Decor0…2` (dehors, fioriere,
parcheggetto delle bici). In gioco se ne vede una per tipo: la sceglie `StreetFront`, così due negozi
vicini dello stesso livello non sono uguali. Origine e fronte come nelle facciate.
L'arredo porta le sue collisioni e lascia libera la porta, dove si apre il battente e si fermano i corrieri.
Lancio: blender -b -P blender/models/shop_fronts.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pipeline  # noqa: E402
import shop_kit as kit  # noqa: E402
from shop_facades import WINDOWS  # noqa: E402
from shop_kit import LEVELS, box  # noqa: E402

# Il riquadro del nome: larghezza, altezza, quota del centro (le stesse in `shop_front_l<n>.tscn`).
SIGNS = {1: (4.6, 0.56, 2.82), 2: (5.6, 0.6, 2.84), 3: (6.2, 0.62, 2.85), 4: (7.4, 0.68, 2.88),
         5: (7.6, 0.7, 2.9), 6: (11.0, 1.25, 5.25)}
TABLES = {1: 2, 2: 2, 3: 3, 4: 3, 5: 4, 6: 4}
PLANTERS = {1: 2, 2: 3, 3: 3, 4: 4, 5: 4, 6: 5}
BIKES = {1: 2, 2: 3, 3: 3, 4: 4, 5: 4, 6: 6}
# Quanto può pesare un negozio visto da fuori, facciata compresa: qui la parte che sporge.
BUDGET = {1: 5000, 2: 5500, 3: 6000, 4: 6500, 5: 7000, 6: 7500}
Y = -0.5  # la fila dell'arredo, tra la vetrina e chi passa


def spread(a, b, n):
    return [(a + b) / 2] if n == 1 else [a + (b - a) * i / (n - 1) for i in range(n)]


def trim(level):
    look = LEVELS[level]
    outer = look["half"] + kit.WALL
    parts = [box(0, 2.94, 2 * outer, 0.1, -0.13, 0, look["trim"], 0.02),
             box(0, 3.03, 2 * outer, 0.09, -0.2, 0, look["trim"], 0.02)]
    for x, z, w, _ in WINDOWS[level]:
        parts.append(box(x, z - 0.07, w + 0.16, 0.09, -0.15, 0, look["trim"], 0.02))
        if level in (3, 5):
            for side in (-1, 1):
                parts.append(box(x + side * (w / 2 - 0.2), z - 0.24, 0.12, 0.18, -0.1, 0, look["trim"]))
    if level == 5:
        # Colonnine d'oro tra le vetrine.
        row = WINDOWS[level]
        for (x, _, w, _), (x2, _, w2, _) in zip(row, row[1:]):
            c = (x + w / 2 + x2 - w2 / 2) / 2
            parts.append(pipeline.lathe([(0.15, 0), (0.15, 0.3), (0.1, 0.36), (0.085, 2.0), (0.14, 2.1), (0.14, 2.3)],
                                        (c, -0.06, 0), look["trim"], 10))
    if level == 6:
        parts.append(box(0, 6.42, 2 * outer, 0.2, -0.22, 0, "paint_shop_6", 0.03))
    return parts


def dehors(level, a, b):
    parts, boxes = [], []
    for x in spread(a + 0.95, b - 1.75, TABLES[level]):
        more, walls = kit.table(x, Y, level)
        parts += more
        boxes += walls
    more, walls = kit.easel(b - 0.35, Y, level)
    return parts + more, boxes + walls


def flowers(level, a, b):
    parts, boxes = [], []
    n = PLANTERS[level]
    for i, x in enumerate(spread(a + 1.0, b - 1.6, n)):
        more, walls = kit.planter(x, Y, 1.5, level, i + level)
        parts += more
        boxes += walls
    more, walls = kit.topiary(b - 0.3, Y, level)
    return parts + more, boxes + walls


def parking(level, a, b):
    n = BIKES[level]
    parts, boxes = kit.bike_park(b - 1.6 - (n - 1) * 1.75, Y, n, level)
    more, walls = kit.park_sign(b - 0.3, Y)
    parts += more
    boxes += walls
    left = b - 1.6 - (n - 1) * 1.75 - 1.3
    if left > a + 0.4:
        more, walls = kit.topiary(left, Y, level)
        parts += more
        boxes += walls
    return parts, boxes


def front(level):
    look = LEVELS[level]
    half = look["half"]
    a, b = -half, kit.door_span(half)[0] - 0.4
    heavy = kit.count(pipeline.join(trim(level), "Trim"))
    w, h, z = SIGNS[level]
    for i in range(3):
        parts = kit.sign(level, i, w, h, z)
        parts += kit.blade(level, i, -(half - 0.15), 2.95 if level < 6 else 3.65)
        signs = pipeline.join(parts, "Sign%d" % i)
        parts = []
        if level == 6:
            parts = kit.canopy(-1.2, 17.0, i)
        else:
            for x, _, wide, _ in WINDOWS[level]:
                parts += kit.awning(x, wide + 0.24, i, look["fabric"], look["metal"])
        shade = pipeline.join(parts, "Awning%d" % i)
        parts, boxes = (dehors, flowers, parking)[i](level, a, b)
        decor = pipeline.join(parts, "Decor%d" % i)
        print("fronte %d variante %d: insegna %d, tende %d, arredo %d" %
              (level, i, kit.count(signs), kit.count(shade), kit.count(decor)))
        kit.collisions(decor, boxes)
    for kinds in ("Sign", "Awning", "Decor"):
        heavy += max(kit.count(pipeline.bpy.data.objects[kinds + str(i)]) for i in range(3))
    print("fronte %d, al massimo: %d triangoli" % (level, heavy))
    if heavy > BUDGET[level]:
        raise SystemExit("Fronte %d: il budget è %d" % (level, BUDGET[level]))


for number in LEVELS:
    pipeline.empty_scene()
    front(number)
    name = "shop_front_l%d" % number
    pipeline.export(pipeline.path("assets", "models", name + ".glb"),
                    pipeline.path("blender", "models", name + ".blend"))
