"""Il castello sulla rupe, l'obiettivo della città di montagna (SPEC §2.1 e §3.1, #146): rampa, ponte
levatoio, mastio e torri, cortile del tesoro e le montagne innevate. Le coordinate sono quelle di
`scenes/city/visual/castle_goal.tscn`; il portone guarda la strada (−X).
Lancio: blender -b -P blender/models/castle_goal.py
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import goal_kit as kit  # noqa: E402
from goal_kit import Sculpt  # noqa: E402

BUDGET = 40000
STONE, GREY, DARK, ROOF, GOLD, WOOD, IRON = "stone_white", "stone_grey", "stone_dark", "paint_tomato", "metal_gold", "wood_walnut", "paint_night"
WARM, COBBLE = "window_warm", "cobble"
TOP = 5.0  # il piano della rupe


def merlons(s, a, b, y, mat=STONE, h=0.75, w=0.75, d=0.55, step=1.45):
    """Una fila di merli da `a` a `b` (punti (x, z)), sopra una cornice."""
    length = math.hypot(b[0] - a[0], b[1] - a[1])
    turn = -math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    with s.at((a[0] + b[0]) / 2, y, (a[1] + b[1]) / 2, ry=turn):
        s.box(0, 0.12, 0, length, 0.24, d + 0.2, GREY, 0.05)
        count = max(2, round(length / step))
        for i in range(count):
            x = -length / 2 + length * (i + 0.5) / count
            s.slab(x, 0.22, 0, w, h, d, mat, 0.07, skip="-y")


def tower(s, x, z, r, y0, y1, cone, windows=3, flag=None, n=14, face=-90):
    """Una torre tonda: zoccolo, anelli, corona di merli e tetto a cono."""
    s.lathe([(r * 1.14, y0), (r * 1.1, y0 + 0.7), (r, y0 + 0.9), (r * 0.97, y1 - 1.0), (r * 1.22, y1 - 0.35), (r * 1.22, y1 + 0.1)], x, 0, z, STONE, n)
    s.lathe([(r * 1.0, 0), (r * 1.06, 0.06), (r * 1.06, 0.24), (r * 1.0, 0.3)], x, y0 + (y1 - y0) * 0.55, z, GREY, n)
    count = 8
    for i in range(count):
        a = 2 * math.pi * i / count
        s.box(x + math.cos(a) * r * 1.13, y1 + 0.42, z + math.sin(a) * r * 1.13, 0.4, 0.7, r * 0.5, STONE, 0.06, ry=-math.degrees(a), skip="-y")
    s.lathe([(r * 0.96, 0), (r * 0.96, 0.9)], x, y1, z, STONE, n)
    s.lathe([(r * 1.38, 0.72), (r * 1.34, 0.86), (r * 0.98, cone * 0.3), (r * 0.52, cone * 0.62), (0, cone)], x, y1, z, ROOF, n, smooth=40)
    s.lathe([(r * 1.02, cone * 0.27), (r * 1.06, cone * 0.29), (r * 0.98, cone * 0.32)], x, y1, z, "plastic_terracotta", n)
    s.ball(x, y1 + cone + 0.1, z, 0.22, GOLD, 8, 5)
    if flag:
        s.flag(x, y1 + cone, z, 2.4, 1.9, flag, ry=125, r=0.05)
    for i in range(windows):
        with s.at(x, y0 + (y1 - y0) * (0.22 + 0.27 * i), z, ry=face + (0 if i % 2 == 0 else 34)):
            slit(s, r * 0.99)


def slit(s, z, w=0.42, h=1.15, pane=WARM):
    outer, inner = kit.arch(w + 0.3, h + 0.15, 5), kit.arch(w, h, 5)
    with s.at(0, 0, z - 0.12):
        s.ring(outer, inner, 0, 0.3, GREY, 0.04)
        s.add([(*p, 0.16) for p in inner], [list(range(len(inner)))], pane)


def bricks(s, spots, w, h, d=0.09, mat=GREY):
    """Pietre che sporgono qua e là dal muro, nel piano (x, y)."""
    for x, y in spots:
        k = s.rng.uniform(0.8, 1.25)
        s.box(x, y, 0.0, w * k, h, d * 2, mat, 0.05, skip="-z")


def banner(s, w, h, mat=ROOF):
    """Uno stendardo appeso, nel piano (x, y) con il bastone a y = 0."""
    s.rod((-w * 0.65, 0, 0.12), (w * 0.65, 0, 0.12), 0.06, GOLD, 6)
    s.prism([(-w / 2, -0.05), (-w / 2, -h), (0, -h + w * 0.35), (w / 2, -h), (w / 2, -0.05)], 0.07, 0.14, mat)
    s.prism([(-w / 2 + 0.12, -0.1), (-w / 2 + 0.12, -h + 0.3), (0, -h + w * 0.35 + 0.18), (w / 2 - 0.12, -h + 0.3), (w / 2 - 0.12, -0.1)], 0.13, 0.155, "plastic_glossy_yellow", caps="b")
    s.prism([(-w / 2 + 0.19, -0.11), (-w / 2 + 0.19, -h + 0.45), (0, -h + w * 0.35 + 0.28), (w / 2 - 0.19, -h + 0.45), (w / 2 - 0.19, -0.11)], 0.14, 0.17, mat, caps="b")
    with s.at(0, -h * 0.42, 0.16):
        s.prism(kit.star(w * 0.3), 0, 0.05, "plastic_glossy_yellow", caps="b")


def rock_base():
    """La rupe sotto il castello, col fossato davanti e i prati."""
    s = Sculpt(2)
    s.box(260, -0.1, 0, 299.6, 0.24, 420, "grass_alp", 0, skip="-y -x +x -z +z")
    # la rupe: un giro di roccia a facce, col bordo d'erba
    outline = [(132.3, -14.6), (132.3, -9), (132.3, -3), (132.3, 3), (132.3, 9), (132.3, 14.6), (138, 15), (145, 15), (152, 15), (159, 15), (166, 15), (172, 15), (176, 14.4),
               (176, 8), (176, 0), (176, -8), (176, -14.4), (172, -15), (166, -15), (159, -15), (152, -15), (145, -15), (138, -15)]
    cx, cz = 154.0, 0.0
    levels = ((-0.4, 2.6), (1.4, 1.9), (3.1, 0.9), (4.4, 0.75), (4.9, 0.1))
    rows = []
    for y, out in levels:
        row = []
        for i, (x, z) in enumerate(outline):
            d = math.hypot((x - cx) / 22, (z - cz) / 15)
            nx, nz = (x - cx) / 22 / d, (z - cz) / 15 / d
            front = x < 133 and abs(z) < 6
            k = out * (0.25 if front else 1.0) * s.rng.uniform(0.55, 1.45)
            row.append((x + nx * k, y + (s.rng.uniform(-0.25, 0.25) if 0 < y < 4.5 else 0), z + nz * k))
        rows.append(row)
    s.sheet(rows, "rock_grey", smooth=12, closed=True) if _outward(rows) else s.sheet([r[::-1] for r in rows], "rock_grey", smooth=12, closed=True)
    # il prato in cima, a strisce attorno alla fossa delle carte
    for x0, x1, z0, z1 in ((132.3, 155.7, -14.9, 14.9), (164.3, 176, -14.6, 14.6), (155.6, 164.4, -15.0, -4.8), (155.6, 164.4, 4.8, 15.0)):
        s.box((x0 + x1) / 2, 4.93, (z0 + z1) / 2, x1 - x0, 0.12, z1 - z0, "grass_alp", 0, skip="-y")
    for x, z, k in ((131.0, 12.6, 1.5), (130.4, -12.4, 1.7), (136, 17, 1.6), (146, -17.4, 1.8), (151, 17.6, 1.5), (128.9, 15.8, 1.0), (128.4, -15.6, 0.9), (160, 17.6, 1.7)):
        s.rock(x, k * 0.25, z, k, "rock_grey", 7, 5, 0.16)
    # il fossato
    s.box(129.2, 0.06, 0, 5.2, 0.06, 22.0, "water_lagoon", 0, skip="-y")
    for x in (126.4,):
        for i in range(12):
            s.rock(x + s.rng.uniform(-0.2, 0.2), 0.05, -10.5 + i * 1.9, (0.7, 0.35, 0.95), GREY, 6, 4, 0.1)
    return s


def _outward(rows):
    """Vero se la striscia chiusa, dal basso in alto, guarda in fuori (antioraria vista da sopra)."""
    ring = rows[0]
    return sum(p[0] * -q[2] + q[0] * p[2] for p, q in zip(ring, ring[1:] + ring[:1])) > 0


def way():
    """La rampa di pietra, il pianerottolo e il ponte levatoio."""
    s = Sculpt(3)
    # L'imbocco è più stretto: ai lati si aprono le ante del cancello, lunghe 2,2 m.
    s.prism([(110.9, -0.3), (112.45, -0.3), (112.45, 0.523), (111.0, 0.03)], -1.84, 1.84, STONE, bevel=0.04)
    s.prism([(112.4, -0.3), (127.2, -0.3), (127.2, 5.0), (125.6, 5.0), (112.4, 0.507)], -2.72, 2.72, STONE, bevel=0.04)
    s.prism([(111.05, 0.0), (112.4, 0.46), (112.4, 0.52), (111.05, 0.06)], -1.7, 1.7, COBBLE)
    s.prism([(112.39, 0.457), (125.6, 4.96), (127.25, 4.96), (127.25, 5.02), (125.6, 5.02), (112.39, 0.517)], -2.4, 2.4, COBBLE)
    for side in (-1, 1):
        s.prism([(112.4, 0.32), (125.7, 4.85), (127.3, 4.85), (127.3, 5.75), (125.5, 5.75), (112.4, 1.29)], side * 2.55 - 0.24, side * 2.55 + 0.24, STONE, bevel=0.06)
        for i in range(6):
            x = 112.95 + i * 2.44
            s.box(x, 1.18 + (x - 111.6) * 0.341, side * 2.55, 0.95, 0.4, 0.62, GREY, 0.08, rz=18.9)
        with s.at(0, 0, side * 2.73, ry=0 if side > 0 else 180):
            for x, y in ((117.5, 0.9), (120.4, 1.5), (122.4, 2.8), (124.8, 1.1), (125.6, 3.5), (119.6, 0.4)):
                bricks(s, [(x * side, y)], 0.8, 0.32)
            s.prism(kit.arch(2.2, 2.5, 6, 123.6 * side, -0.1), 0, 0.03, DARK, caps="b")
            s.ring(kit.arch(2.75, 2.78, 6, 123.6 * side, -0.1), kit.arch(2.2, 2.5, 6, 123.6 * side, -0.1), 0, 0.16, GREY, 0.04)
        # i pilastri all'imbocco, con le fiaccole
        s.slab(112.2, 0, side * 2.96, 0.95, 2.1, 0.95, STONE, 0.07, skip="-y")
        s.slab(112.2, 2.05, side * 2.96, 1.2, 0.24, 1.2, GREY, 0.06)
        brazier(s, 112.2, 2.28, side * 2.96, 0.8)
    # il ponte levatoio con le catene
    for i in range(9):
        s.box(127.2 + 0.3 + i * 0.6, 4.92, 0, 0.56, 0.17, 4.2, WOOD if i % 2 else "wood_dark", 0.035)
    for z in (-1.7, 1.7):
        s.box(129.7, 5.01, z, 5.4, 0.05, 0.2, IRON, 0.01)
        s.box(129.7, 4.74, z, 5.4, 0.2, 0.24, WOOD, 0.03)
    for side in (-1, 1):
        for x in (127.5, 129.6, 131.7):
            s.slab(x, 4.95, side * 2.0, 0.2, 1.15, 0.2, WOOD, 0.04)
            s.ball(x, 6.18, side * 2.0, 0.13, GOLD, 7, 5)
        for y in (5.5, 5.98):
            s.tube([(127.5 + 4.2 * i / 6, y - 0.14 * abs(math.sin(math.pi * i / 3)), side * 2.0) for i in range(7)], 0.045, "fabric_mustard", 5)
        chain(s, (127.5, 6.1, side * 2.0), (131.85, 10.0, side * 2.5))
    # il piazzale della consegna
    s.box(118.4, 0.1, 11.4, 13.0, 0.22, 10.0, COBBLE, 0.05, skip="-y")
    for x in (112.2, 124.6):
        for z in (6.7, 16.1):
            s.slab(x, 0, z, 0.5, 1.1, 0.5, STONE, 0.06, skip="-y")
            s.ball(x, 1.3, z, 0.28, GREY, 8, 5)
    for i in range(4):
        s.box(125.6, 0.35 + (0.68 if i == 3 else 0), 9.4 + (i % 3) * 1.45 + (0.7 if i == 3 else 0), 0.95, 0.7, 1.35, "thatch_straw", 0.12, ry=s.rng.uniform(-6, 6))
    return s


def chain(s, a, b, r=0.055):
    count = 9
    for i in range(count):
        t0, t1 = i / count, (i + 0.8) / count
        p = [a[k] + (b[k] - a[k]) * t0 for k in range(3)]
        q = [a[k] + (b[k] - a[k]) * t1 for k in range(3)]
        s.rod(p, q, r * (1.4 if i % 2 else 0.9), IRON, 5)


def brazier(s, x, y, z, k=1.0):
    with s.at(x, y, z, scale=k):
        s.lathe([(0.2, 0), (0.12, 0.12), (0.42, 0.42), (0.46, 0.5), (0.36, 0.5)], 0, 0, 0, IRON, 9)
        s.lathe([(0.3, 0.44), (0.36, 0.62), (0.16, 1.05), (0, 1.35)], 0, 0, 0, "plastic_orange", 7, smooth=70)
        s.lathe([(0.2, 0.5), (0.26, 0.7), (0.1, 1.2), (0, 1.6)], 0.05, 0, 0.03, "emissive_warm", 6, smooth=70)


def castle():
    s = Sculpt(4)
    # i corpi delle collisioni: due ali e il corpo sopra il passaggio
    for side in (-1, 1):
        s.box(140, 9.0, side * 5.4, 16, 8.0, 7.2, STONE, 0, skip="-y")
        s.box(140, 5.3, side * 9.05, 16.1, 0.8, 0.2, GREY, 0.05)
        s.box(132.0, 5.35, side * 5.5, 0.24, 0.8, 7.3, GREY, 0.05)
        s.box(148.0, 5.35, side * 5.5, 0.24, 0.8, 7.3, GREY, 0.05)
    s.box(140, 11.0, 0, 16, 4.0, 3.8, STONE, 0)
    s.box(131.96, 9.25, 0, 0.3, 0.26, 18.0, GREY, 0.06)
    s.box(148.04, 9.25, 0, 0.3, 0.26, 18.0, GREY, 0.06)
    merlons(s, (131.95, -7.6), (131.95, 7.6), 13.0)
    merlons(s, (148.05, -8.9), (148.05, 8.9), 13.0)
    for side in (-1, 1):
        merlons(s, (134.6, side * 9.0), (147.7, side * 9.0), 13.0)
    # facciata: portone ad arco, grata alzata, finestre e stendardi
    with s.at(132, TOP, 0, ry=-90):
        s.ring(kit.arch(4.7, 4.15, 8), kit.arch(3.5, 3.45, 8), -0.02, 0.32, GREY, 0.06)
        for i in range(7):  # la chiave d'arco e i conci
            a = math.pi * (i + 0.5) / 7
            s.box(math.cos(a) * 2.06, 1.75 + math.sin(a) * 2.02, 0.2, 0.52, 0.7 if i != 3 else 0.95, 0.44, STONE if i % 2 else GREY, 0.07, rz=math.degrees(a) - 90)
        for i in range(5):  # la grata
            x = -1.32 + i * 0.66
            s.box(x, 3.28, 0.0, 0.13, 0.9, 0.13, IRON, 0.03)
            s.rod((x, 2.86, 0), (x, 2.6, 0), 0.075, IRON, 4, 0.01)
        s.box(0, 3.15, 0.0, 3.3, 0.12, 0.12, IRON, 0.03)
        for side in (-1, 1):
            with s.at(side * 5.0, 3.55, 0.0):
                banner(s, 1.45, 3.1)
            for y in (5.15,):
                with s.at(side * 5.05, y, 0):
                    slit(s, 0.1, 0.8, 1.55)
            brazier_wall(s, side * 2.95, 2.1)
        bricks(s, [(-3.6, 1.3), (3.5, 0.9), (-3.4, 4.8), (3.7, 5.0), (-6.4, 1.4), (6.5, 2.2), (-6.4, 4.7), (6.4, 6.3), (-3.6, 7.2), (4.0, 7.3), (1.5, 7.3)], 0.85, 0.34)
    s.sale_sign(131.7, 10.8, 0, 5.2, 1.5, WOOD)
    # i fianchi e il retro
    for ry, z in ((0, 9.0), (180, -9.0)):
        with s.at(141, TOP, z, ry=ry):
            for i, x in enumerate((-4.2, 0, 4.2)):
                with s.at(x, 1.7, 0):
                    slit(s, 0.1, 0.75, 1.5)
                with s.at(x, 5.0, 0):
                    slit(s, 0.1, 0.75, 1.5)
                s.box(x + 2.1, 4.0, 0.2, 0.8, 8.0, 0.55, STONE, 0.08, skip="-z", taper=(0.9, 0.5))
            bricks(s, [(-5.2, 1.0), (-2.9, 4.0), (1.0, 4.1), (3.1, 1.2), (5.0, 4.3), (-1.1, 7.1), (3.3, 7.2)], 0.85, 0.34)
    with s.at(148, TOP, 0, ry=90):
        s.ring(kit.arch(4.6, 4.1, 8), kit.arch(3.5, 3.45, 8), -0.02, 0.3, GREY, 0.06)
        for side in (-1, 1):
            with s.at(side * 4.9, 3.6, 0):
                banner(s, 1.3, 2.9, "plastic_blue")
            for x in (2.9, 6.4):
                with s.at(side * x, 5.2, 0):
                    slit(s, 0.1, 0.75, 1.5)
        s.window(0, 5.0, 1.8, 1.9, GREY, WARM, None, sill=True, round_top=True, bars=(1, 1))
        bricks(s, [(-3.6, 1.0), (3.4, 2.0), (-6.9, 3.8), (6.8, 1.3), (1.9, 7.2), (-2.2, 4.8)], 0.85, 0.34)
    # le torri davanti e dietro
    tower(s, 132.6, -9.6, 2.15, TOP - 0.6, 16.4, 7.4, 3, "plastic_glossy_yellow")
    tower(s, 132.6, 9.6, 2.15, TOP - 0.6, 16.4, 7.4, 3, "plastic_glossy_yellow")
    tower(s, 149.0, -11.0, 1.8, TOP - 0.3, 14.8, 6.0, 2, None, 12, 90)
    tower(s, 149.0, 11.0, 1.8, TOP - 0.3, 14.8, 6.0, 2, None, 12, 90)
    # il mastio, più alto di tutto
    kx, kz = 140.8, 0.6
    s.slab(kx, 12.9, kz, 7.4, 8.4, 7.0, STONE, 0.12, skip="-y")
    s.slab(kx, 17.0, kz, 7.7, 0.28, 7.3, GREY, 0.07)
    for a, b in (((-3.75, -3.55), (3.75, -3.55)), ((3.75, 3.55), (-3.75, 3.55)), ((-3.75, 3.3), (-3.75, -3.3)), ((3.75, -3.3), (3.75, 3.3))):
        merlons(s, (kx + a[0], kz + a[1]), (kx + b[0], kz + b[1]), 21.2, h=0.85, w=0.8, step=1.6)
    s.slab(kx, 21.2, kz, 6.4, 1.1, 6.0, STONE, 0.05, skip="-y")
    s.hip_roof(kx, 22.3, kz, 6.4, 6.0, 5.6, ROOF, ridge=0.8, over=0.35, courses=6, soffit=GREY, cap="plastic_terracotta", cap_r=0.15)
    for x in (-0.4, 0.4):
        s.ball(kx + x, 28.05, kz, 0.24, GOLD, 8, 5)
    s.flag(kx, 27.8, kz, 3.4, 3.1, ROOF, ry=122, r=0.07)
    for ry, d in ((-90, 3.72), (90, 3.72), (0, 3.52), (180, 3.52)):
        with s.at(kx, 0, kz, ry=ry):
            for x in (-1.7, 1.7):
                with s.at(x, 14.4, 0):
                    slit(s, d + 0.1, 0.8, 1.6)
            with s.at(0, 18.0, 0):
                slit(s, d + 0.1, 1.2, 2.1)
            with s.at(0, 0, d):
                bricks(s, [(-2.6, 17.9), (2.4, 19.6), (-2.2, 20.3), (0.1, 13.9), (2.8, 16.2)], 0.85, 0.34)
    # una torretta a sbalzo sull'ala
    tower(s, 136.0, -6.4, 1.15, 12.4, 18.2, 4.6, 1, "plastic_blue", 10)
    s.gable_roof(141.5, 13.6, 6.0, 9.0, 4.4, 2.5, ROOF, over=0.35, courses=4, soffit=STONE, cap="plastic_terracotta")
    s.box(141.5, 13.3, 6.0, 8.6, 0.8, 4.2, STONE, 0)
    # il passaggio: pavimento, boiserie, scudi e torce
    s.box(140, TOP + 0.01, 0, 16.0, 0.03, 3.6, COBBLE, 0, skip="-y")
    s.box(140, TOP + 0.035, 0, 15.6, 0.03, 1.7, GOLD, 0, skip="-y")
    s.box(140, TOP + 0.045, 0, 15.6, 0.03, 1.46, "fabric_plum", 0, skip="-y")
    for side in (-1, 1):
        with s.at(140, TOP, side * 1.8, ry=0 if side < 0 else 180):
            s.box(0, 0.35, 0.03, 15.8, 0.7, 0.08, GREY, 0.03, skip="-z")
            for x in (-5.4, 0.0, 5.4):
                s.box(x, 2.0, 0.06, 0.5, 4.0, 0.14, GREY, 0.04, skip="-z")
            for x in (-2.7, 2.7):
                with s.at(x, 3.4, 0):
                    banner(s, 1.15, 2.1, ROOF if x < 0 else "plastic_blue")
            for x in (-4.2, 4.2, -1.1):
                brazier_wall(s, x, 2.0, 0.75)
    for x in (134.6, 140.0, 145.4):
        s.box(x, 8.85, 0, 0.45, 0.4, 3.6, WOOD, 0.05)
    return s


def brazier_wall(s, x, y, k=1.0):
    """Una fiaccola a muro, nel piano (x, y)."""
    with s.at(x, y, 0.05, scale=k):
        s.box(0, 0.05, 0.03, 0.2, 0.6, 0.08, IRON, 0.02)
        s.rod((0, -0.1, 0.05), (0, 0.25, 0.36), 0.06, WOOD, 6)
        s.lathe([(0.1, 0), (0.17, 0.1), (0.17, 0.16)], 0, 0.22, 0.36, IRON, 7)
        s.lathe([(0.12, 0), (0.17, 0.16), (0.08, 0.4), (0, 0.62)], 0, 0.34, 0.36, "emissive_warm", 6, smooth=70)


def chest(s, x, z, ry):
    with s.at(x, TOP, z, ry=ry):
        s.slab(0, 0, 0, 1.5, 0.62, 0.9, WOOD, 0.05)
        s.lathe([(0.42, -0.6), (0.52, -0.55), (0.52, 0.55), (0.42, 0.6)], 0, 0.66, 0, GOLD, 9, rz=90, squash=0.8)
        with s.at(0, 0.62, -0.42, rx=-62):
            s.prism([(-0.45, 0), (0.45, 0), (0.42, 0.22), (0.24, 0.38), (-0.24, 0.38), (-0.42, 0.22)], -0.75, 0.75, WOOD, axis="x", bevel=0.04)
        for dx in (-0.5, 0.5):
            s.box(dx, 0.31, 0, 0.14, 0.66, 0.96, GOLD, 0.03)
        s.box(0, 0.5, 0.47, 0.26, 0.3, 0.08, GOLD, 0.03)
        coins(s, 0, 0.62, 0.05, 0.55, 9)


def coins(s, x, y, z, spread, count):
    for _ in range(count):
        a, r = s.rng.uniform(0, 6.28), spread * math.sqrt(s.rng.uniform(0, 1))
        s.lathe([(0.13, 0), (0.13, 0.04)], x + math.cos(a) * r, y + 0.1 + (spread - r) * 0.4, z + math.sin(a) * r * 0.6, GOLD, 6, rx=s.rng.uniform(-40, 40), rz=s.rng.uniform(-40, 40))


def courtyard():
    """Il cortile del tesoro: la fossa delle carte, i forzieri e il trono."""
    s = Sculpt(5)
    y = TOP + 0.005
    for x, z, sx, sz in ((151.99, 0, 7.88, 18.3), (169.4, 0, 10.6, 18.3), (160.05, -6.9, 8.2, 4.6), (160.05, 6.9, 8.2, 4.6)):
        s.box(x, y, z, sx, 0.05, sz, COBBLE, 0, skip="-y")
    # la fossa col bordo di pietre d'oro e di roccia
    for x, sx, z, sz in ((155.9, 0.1, 0, 9.4), (164.1, 0.1, 0, 9.4), (160, 8.2, -4.7, 0.1), (160, 8.2, 4.7, 0.1)):
        s.box(x, 4.55, z, sx, 1.1, sz, DARK, 0)
    for i in range(6):
        for x in (155.65, 164.35):
            s.box(x, 5.06, -4.05 + i * 1.62, 0.62, 0.24, 1.56, GOLD if i % 2 else STONE, 0.07, skip="-y")
    for i in range(5):
        for z in (-4.92, 4.92):
            s.box(156.8 + i * 1.6, 5.06, z, 1.54, 0.24, 0.62, STONE if i % 2 else GOLD, 0.07, skip="-y")
    # le mura coi merli, i contrafforti e gli stendardi
    for side in (-1, 1):
        s.box(161.4, 7.4, side * 9.6, 27, 4.8, 0.9, STONE, 0, skip="-y")
        merlons(s, (149.6, side * 9.6), (174.8, side * 9.6), 9.75, h=0.7, w=0.85, step=1.9)
        with s.at(161.4, TOP, side * 9.15, ry=0 if side < 0 else 180):
            s.box(0, 0.3, 0.05, 26.4, 0.62, 0.14, GREY, 0.04, skip="-z")
            for i in range(5):
                x = -10.6 + i * 5.3
                s.box(x, 2.3, 0.14, 0.7, 4.6, 0.34, STONE, 0.06, skip="-z -y")
                if i < 4:
                    with s.at(x + 2.65, 4.1, 0):
                        banner(s, 1.35, 2.7, (ROOF, "plastic_blue", "plastic_purple", "plastic_green")[i])
                brazier_wall(s, x, 2.5)
        with s.at(161.4, TOP, side * 10.05, ry=0 if side > 0 else 180):
            bricks(s, [(-9, 1.2), (-5.5, 3.2), (-1.0, 1.8), (3.6, 3.4), (7.2, 1.0), (10.4, 2.9)], 0.9, 0.36)
    s.box(175, 7.4, 0, 0.9, 4.8, 20, STONE, 0, skip="-y")
    merlons(s, (175, -9.4), (175, 9.4), 9.75, h=0.7, w=0.85, step=1.9)
    with s.at(174.55, TOP, 0, ry=-90):
        for x in (-5.6, 5.6):
            with s.at(x, 4.1, 0):
                banner(s, 1.5, 2.9)
        s.prism(kit.arch(4.4, 4.7, 8), 0, 0.12, "fabric_plum", bevel=0.03)
        s.ring(kit.arch(4.9, 4.95, 8), kit.arch(4.3, 4.65, 8), 0, 0.26, GOLD, 0.05)
    # il trono su tre gradini
    for i in range(2):
        s.box(172.7, TOP + 0.09 + i * 0.16, 0, 3.6 - i * 0.8, 0.2, 4.6 - i * 0.9, "fabric_plum" if i else GREY, 0.05, skip="-y")
    with s.at(172.8, TOP + 0.3, 0, ry=-90):
        s.box(0, 0.5, 0.0, 1.9, 0.3, 1.3, GOLD, 0.06)
        s.box(0, 0.72, 0.03, 1.4, 0.22, 1.1, "fabric_burgundy", 0.08)
        for x in (-0.85, 0.85):
            s.box(x, 0.25, 0.45, 0.28, 0.5, 0.28, GOLD, 0.05)
            s.box(x, 0.98, 0.05, 0.28, 0.24, 1.15, GOLD, 0.07)
            s.ball(x, 1.2, 0.55, 0.2, GOLD, 8, 5)
        s.prism([(-0.95, 0.3), (0.95, 0.3), (0.95, 2.1), (0.62, 2.6), (0, 2.9), (-0.62, 2.6), (-0.95, 2.1)], -0.7, -0.45, GOLD, bevel=0.05)
        s.prism([(-0.68, 0.7), (0.68, 0.7), (0.68, 2.0), (0.42, 2.35), (0, 2.5), (-0.42, 2.35), (-0.68, 2.0)], -0.5, -0.38, "fabric_burgundy", bevel=0.05)
        with s.at(0, 1.75, -0.4):
            s.prism(kit.star(0.42), 0, 0.09, "plastic_glossy_yellow", bevel=0.02, caps="b")
    for x, z, ry in ((153, 6.6, 17.2), (154, -7, -22.9 + 180), (167, 7, 180 + 11.5), (168.4, -6.6, -11.5), (172, 5, -90)):
        chest(s, x, z, ry)
    for x, z, k in ((169.8, -3.6, 1.0), (170.2, 3.3, 0.8), (152.2, 3.6, 0.7), (166.0, -7.8, 0.8), (157, 7.9, 0.7)):
        s.lathe([(1.1 * k, 0), (0.75 * k, 0.28 * k), (0.32 * k, 0.55 * k), (0, 0.66 * k)], x, y, z, GOLD, 9, smooth=25)
        coins(s, x, y, z, 1.1 * k, 7)
    for x, z in ((151.2, -3.6), (151.2, 3.6), (170.4, -7.6), (170.4, 7.9)):
        s.slab(x, TOP, z, 0.7, 0.9, 0.7, GREY, 0.06, skip="-y") if x > 160 else None
        if x > 160:
            brazier(s, x, TOP + 0.88, z)
    return s


def peak(s, x, z, r, h, rock="rock_alpine", n=12, snow=0.5, base=-1.0):
    """Una montagna a creste, con la neve in cima che scende a denti."""
    ridge = [s.rng.uniform(0.92, 1.18) if i % 2 == 0 else s.rng.uniform(0.62, 0.8) for i in range(n)]
    lean = (s.rng.uniform(-0.1, 0.1) * r, s.rng.uniform(-0.1, 0.1) * r)

    def ring(t, wobble=0.0):
        row = []
        for i in range(n):
            a = 2 * math.pi * i / n
            k = t + (wobble if i % 2 else -wobble)
            d = r * (1 - k) ** 0.92 * (1 + (ridge[i] - 1) * (1 - k * 0.5))
            row.append((x + lean[0] * k + math.cos(a) * d, base + h * k, z + lean[1] * k - math.sin(a) * d))
        return row

    s.sheet([ring(0), ring(0.24), ring(snow, 0.07)], rock, smooth=14, closed=True)
    top = [ring(snow, 0.07), ring(0.8)]
    s.sheet(top, "snow_white", smooth=14, closed=True)
    tip = (x + lean[0], base + h, z + lean[1])
    points = top[-1] + [tip]
    s.add(points, [[i, (i + 1) % n, n] for i in range(n)], "snow_white", 14)


def peaks():
    """L'orizzonte: la scena gli toglie l'ombra, se no la sera le montagne spengono la città."""
    s = Sculpt(9)
    s.plain("hill_alpine", y=-0.5)
    for x, z, r, h in ((330, -100, 95, 96), (262, -82, 62, 58), (258, 78, 62, 54), (345, 112, 105, 104), (420, 6, 95, 46), (250, 150, 80, 62), (210, -165, 80, 60), (120, 288, 100, 90),
                       (90, -244, 100, 88), (-20, -224, 84, 68), (0, 250, 88, 75), (-150, -110, 90, 70), (-185, 0, 100, 88), (-150, 120, 90, 74)):
        peak(s, x, z, r, h)
    for x, z, rx, h, rz in ((215, -48, 36, 13, 34), (220, 34, 40, 15, 40), (236, -6, 34, 17, 30), (190, 78, 44, 12, 34), (180, -90, 46, 13, 34), (-90, -60, 44, 16, 60), (-100, 60, 46, 18, 60)):
        s.dome(x, z, rx, h, rz, "hill_alpine", 14)
    return s


def woods():
    s = Sculpt(10)
    # gli abeti: attorno alla rampa, sulla rupe e nel bosco
    for x, z, h in ((114.2, -7.0, 5.6), (117.6, -9.6, 7.0), (121.8, -7.6, 6.2), (112.8, -11.6, 6.6), (125.0, -11.8, 7.4), (119.6, -14.0, 6.6), (127.6, 17.6, 6.8), (121.0, 19.4, 7.2), (114.8, 18.9, 6.2),
                    (113.4, 5.6, 4.2), (127.6, -18.4, 6.4), (133, 20.5, 7.4), (140, 21.8, 6.6), (147, -21.4, 7.6), (139, -20.6, 6.8), (155, 22.5, 7.4), (163, -22, 7.2), (171, 21, 7.0)):
        s.fir(x, 0, z, h, snow="snow_white", n=7)
    for x, z, h in ((137.5, 12.6, 4.6), (142.4, 13.2, 5.2), (154.6, 12.8, 4.8), (163, 13.2, 5.2), (170.6, 12.6, 4.6), (138.6, -12.8, 5.0), (155.2, -12.9, 5.2), (164.4, -13.0, 4.8), (171.4, -12.7, 5.0)):
        s.fir(x, TOP - 0.1, z, h, snow="snow_white", n=6)
    for i in range(20):
        a = i * 2.399
        x, z = 214 + math.cos(a) * (6 + i * 1.3) * 1.0, -4 + math.sin(a) * (8 + i * 2.6)
        s.fir(x, 1.5, z, 8 + i % 4 * 1.2, n=5, tiers=2)
    return s


if __name__ == "__main__":
    kit.export("castle_goal", {"Rock": rock_base(), "Way": way(), "Castle": castle(), "Courtyard": courtyard(), "Woods": woods(), "Peaks": peaks()}, BUDGET)
