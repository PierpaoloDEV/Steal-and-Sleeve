"""La piazzetta all'inizio della strada (SPEC §3.1, §9.8, #146), uno stile per tema: selciato ad
anelli attorno all'aiuola della Statua, marciapiede sotto le case, alberi, panchine e tavolini. Origine al
centro della piazza, a terra; +X è la strada. Le case attorno le fa il codice (`City`); le collisioni di
alberi, panchine e tavolini sono in `west_square.tscn`: se sposti qualcosa qui, spostalo anche lì.
Lancio: blender -b -P blender/models/west_square.py [-- province sea mountain tropical]
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import goal_kit as kit  # noqa: E402
from gates import hibiscus  # noqa: E402
from goal_kit import Sculpt  # noqa: E402

BUDGET = 12000
HALF_X, HALF_Z = 15.0, 14.0
WALK = 2.0  # quanto è largo il marciapiede sotto le case
MOUTH = 7.5  # mezza larghezza della strada che ci entra
WALK_TOP = 0.05
TREES = [(x, z) for x in (-9.6, 9.0) for z in (-8.8, 8.8)]
BENCH_R, BENCHES = 6.0, (45, 135, 225, 315)
TABLES = [(-2.6, -9.6), (2.6, -9.6)]
TUBS = [(-12.3, -3.6), (-12.3, 3.6), (-3.0, 11.4), (3.0, 11.4)]
# fondo, anelli chiari, anello colorato, marciapiede
FLOORS = {
    "province": ("cobble", "paving_villa", "plastic_terracotta", "stone_grey"),
    "sea": ("paving_villa", "stone_white", "plastic_blue", "stone_white"),
    "mountain": ("cobble", "stone_white", "stone_dark", "stone_grey"),
    "tropical": ("sand_light", "plaster_white", "plastic_cyan", "plastic_terracotta"),
}


def ring(s, r0, r1, y, mat, a0=0.0, a1=360.0, n=32):
    """Un anello piatto (o uno spicchio) che guarda in alto."""
    points = []
    for i in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * i / n)
        points += [(math.cos(a) * r, y, -math.sin(a) * r) for r in (r0, r1)]
    s.add(points, [[2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2] for i in range(n)], mat)


def flat(s, x0, z0, x1, z1, y, mat):
    s.add([(x0, y, z1), (x1, y, z1), (x1, y, z0), (x0, y, z0)], [[0, 1, 2, 3]], mat)


def floor(s, style):
    base, light, color, walk = FLOORS[style]
    inner_x, inner_z = HALF_X - WALK, HALF_Z - WALK
    flat(s, -inner_x, -inner_z, HALF_X - 1.0, inner_z, 0.014, base)
    ring(s, 2.0, 3.5, 0.02, light)
    ring(s, 3.5, 3.8, 0.02, color)
    ring(s, 7.3, 7.6, 0.02, color)
    ring(s, 7.6, 8.1, 0.02, light)
    for i in range(16):  # la rosa dei venti: raggi lunghi e corti
        a = math.radians(i * 22.5)
        far, wide = (7.3, 0.34) if i % 2 == 0 else (5.6, 0.2)
        d, side = (math.cos(a), -math.sin(a)), (math.sin(a), math.cos(a))
        s.add([(d[0] * 3.8 + side[0] * wide, 0.02, d[1] * 3.8 + side[1] * wide), (d[0] * far, 0.02, d[1] * far),
               (d[0] * 3.8 - side[0] * wide, 0.02, d[1] * 3.8 - side[1] * wide)], [[0, 1, 2]], light if i % 2 == 0 else color)
    # la soglia tra l'asfalto e il selciato
    flat(s, HALF_X - 1.0, -MOUTH + WALK, HALF_X - 0.4, MOUTH - WALK, 0.02, light)
    # il marciapiede sui tre lati e sulle spalle della strada
    y, h = WALK_TOP / 2, WALK_TOP
    s.box(-HALF_X + WALK / 2, y, 0, WALK, h, 2 * HALF_Z, walk, 0.015, skip="-y")
    for k in (-1, 1):
        s.box(WALK / 2, y, k * (HALF_Z - WALK / 2), 2 * HALF_X - WALK, h, WALK, walk, 0.015, skip="-y")
        deep = HALF_Z - WALK - (MOUTH - WALK)
        s.box(HALF_X - WALK / 2, y, k * (MOUTH - WALK + deep / 2), WALK, h, deep, walk, 0.015, skip="-y")


def bed(s, style):
    """L'aiuola in mezzo: bassa, così sparisce sotto quella del monumento."""
    s.lathe([(2.2, 0), (2.2, 0.12), (2.06, 0.14), (2.0, 0.1), (1.4, 0.16), (0, 0.18)], 0, 0, 0, "stone_white", 24, smooth=30)
    s.lathe([(2.02, 0.135), (1.4, 0.18), (0, 0.2)], 0, 0, 0, "plastic_leaf" if style != "tropical" else "palm_green", 24, smooth=60)
    flowers = {"province": ("plastic_red", "plastic_white"), "sea": ("plastic_blue", "plastic_white"),
               "mountain": ("plastic_purple", "plastic_white"), "tropical": ("plastic_pink", "plastic_glossy_yellow")}[style]
    for i in range(20):
        a = 2 * math.pi * i / 20
        s.ball(math.cos(a) * 1.78, 0.17, math.sin(a) * 1.78, 0.075, flowers[i % 2], 6, 4)


def planter(s, x, z, style):
    """L'aiuola quadrata dell'albero, col bordo per sedersi."""
    edge = {"province": "stone_white", "sea": "plaster_white", "mountain": "stone_grey", "tropical": "wood_light"}[style]
    for k in (-1, 1):
        s.box(x, 0.24, z + k * 0.88, 2.0, 0.48, 0.24, edge, 0.04, skip="-y")
        s.box(x + k * 0.88, 0.24, z, 0.24, 0.48, 1.52, edge, 0, skip="-y")
    s.box(x, 0.34, z, 1.56, 0.12, 1.56, "snow_white" if style == "mountain" else "plastic_leaf", 0, skip="-y")
    i = TREES.index((x, z))
    if style == "province":
        s.tree(x, 0.36, z, 4.8, "plastic_leaf", light="plastic_green")
    elif style == "sea":
        s.umbrella_pine(x, 0.36, z, 4.9, "plastic_leaf", light="plastic_green")
    elif style == "mountain":
        s.fir(x, 0.36, z, 5.6, snow="snow_white")
    else:
        s.palm(x, 0.36, z, 4.6, (-0.7 if x > 0 else 0.7, 0.3 if z < 0 else -0.3), leaves=7, size=2.3)
        for k in range(3):
            hibiscus(s, x + 0.45 * math.cos(k * 2.1 + i), 0.55, z + 0.45 * math.sin(k * 2.1 + i), 0.2, "plastic_pink" if k % 2 else "plastic_orange")
        return
    if style != "mountain":
        for k in range(8):
            a = k * math.pi / 4 + 0.3
            s.ball(x + 0.58 * math.cos(a), 0.44, z + 0.58 * math.sin(a), 0.1, "plastic_white" if k % 2 else ("plastic_blue" if style == "sea" else "plastic_pink"), 6, 4)


def bench(s, angle, style):
    """Una panchina che guarda la Statua."""
    a = math.radians(angle)
    wood = {"province": "wood_light", "sea": "plastic_blue", "mountain": "wood_walnut", "tropical": "bamboo"}[style]
    with s.at(math.cos(a) * BENCH_R, 0.02, -math.sin(a) * BENCH_R, ry=angle - 90):
        for i in range(3):
            s.box(0, 0.46, 0.17 - i * 0.18, 1.8, 0.07, 0.15, wood, 0.02)
        for i in range(2):
            s.box(0, 0.68 + i * 0.2, 0.32 + i * 0.05, 1.8, 0.15, 0.06, wood, 0.02, rx=12)
        for x in (-0.66, 0.66):
            s.slab(x, 0, 0, 0.12, 0.43, 0.5, "paint_night", 0.03)
            s.box(x, 0.72, 0.37, 0.09, 0.56, 0.07, "paint_night", 0.02, rx=12)
        if style == "mountain":
            s.box(0.1, 0.51, 0.02, 1.2, 0.07, 0.4, "snow_white", 0.03)


def table(s, x, z, style):
    """Un tavolino con due sedie e l'ombrellone."""
    colors = {"province": ("plastic_red", "plastic_white"), "sea": ("plastic_blue", "plastic_white"),
              "mountain": ("plastic_red", "plastic_cream"), "tropical": ("plastic_orange", "plastic_glossy_yellow")}[style]
    s.lathe([(0.3, 0.02), (0.28, 0.07), (0.05, 0.1), (0.045, 0.7)], x, 0, z, "paint_night", 9)
    s.lathe([(0.5, 0.7), (0.52, 0.73), (0.5, 0.77), (0, 0.77)], x, 0, z, "plastic_white", 14, smooth=40)
    s.rod((x, 0.7, z), (x, 2.75, z), 0.035, "plastic_white", 6)
    s.parasol(x, 2.35, z, 1.45, 0.55, colors)
    for k in (-1, 1):
        cx = x + k * 0.95
        s.box(cx, 0.45, z, 0.44, 0.07, 0.44, colors[0], 0.03)
        s.box(cx + k * 0.2, 0.75, z, 0.06, 0.32, 0.42, colors[0], 0.03, rz=-k * 8)
        for dx in (-0.17, 0.17):
            for dz in (-0.17, 0.17):
                s.rod((cx + dx, 0.02, z + dz), (cx + dx, 0.43, z + dz), 0.022, "paint_night", 5)
    s.lathe([(0.045, 0.77), (0.055, 0.88), (0, 0.88)], x + 0.22, 0, z + 0.12, "plastic_white", 8)


def tub(s, x, z, style):
    """Un vaso grande sotto le case."""
    pot = {"province": "plastic_terracotta", "sea": "plastic_white", "mountain": "wood_walnut", "tropical": "plastic_cyan"}[style]
    y = WALK_TOP if abs(x) > HALF_X - WALK or abs(z) > HALF_Z - WALK else 0.0
    s.lathe([(0.34, 0), (0.46, 0.5), (0.52, 0.52), (0.52, 0.62), (0.42, 0.62), (0.4, 0.55), (0, 0.55)], x, y, z, pot, 12, smooth=40)
    if style == "province":
        s.cypress(x, y + 0.5, z, 2.3)
    elif style == "sea":
        s.bush(x, y + 0.5, z, 0.52, "plastic_green", "plastic_magenta")
    elif style == "mountain":
        s.fir(x, y + 0.4, z, 1.9, snow="snow_white", n=8)
    else:
        for i in range(7):
            s.frond((x, y + 0.55, z), i * 2 * math.pi / 7, 1.0, 0.8, "palm_green", 0.45, 4)
        hibiscus(s, x, y + 0.95, z, 0.24)


def square(style):
    s = Sculpt(31)
    floor(s, style)
    bed(s, style)
    for x, z in TREES:
        planter(s, x, z, style)
    for angle in BENCHES:
        bench(s, angle, style)
    for x, z in TABLES:
        table(s, x, z, style)
    for x, z in TUBS:
        tub(s, x, z, style)
    return s


if __name__ == "__main__":
    asked = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else list(FLOORS)
    for theme in asked:
        kit.export("west_square_" + theme, {"Square": square(theme)}, BUDGET)
