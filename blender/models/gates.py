"""I cancelli in fondo alla strada, uno per tema (SPEC §3.1, #146): villa, yacht, castello e isola, e il
cartellone a termometro con il cartello dell'agente. Le collisioni sono in `scenes/city/visual/gate_base.tscn`:
origine a terra in mezzo alla strada, la strada guarda −X. Ogni cancello ha il telaio fermo (`gate_<tema>`) e
un'anta (`gate_<tema>_leaf`) col cardine nell'origine, lunga 2,22 m verso +Z: la destra è la stessa girata di 180°.
Lancio: blender -b -P blender/models/gates.py [-- gate_villa gate_board …]
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import goal_kit as kit  # noqa: E402
from goal_kit import Sculpt  # noqa: E402

IRON, GOLD, STONE, CREAM, WOOD = "paint_night", "metal_gold", "stone_white", "paint_cream", "wood_walnut"
LEAF = 2.22  # la larghezza di un'anta


def both(build, s):
    """Il lato nord e, allo specchio, il lato sud."""
    build(s)
    with s.mirror_z():
        build(s)


def lantern(s, x, y, z, k=1.0, mat=IRON):
    with s.at(x, y, z, scale=k):
        s.lathe([(0.1, 0), (0.2, 0.04), (0.2, 0.1)], 0, 0, 0, mat, 6)
        s.lathe([(0.17, 0.1), (0.24, 0.5)], 0, 0, 0, "emissive_warm", 6, smooth=1)
        for i in range(6):
            a = math.pi * i / 3
            s.rod((math.cos(a) * 0.18, 0.08, math.sin(a) * 0.18), (math.cos(a) * 0.255, 0.52, math.sin(a) * 0.255), 0.022, mat, 4)
        s.lathe([(0.33, 0.5), (0.3, 0.56), (0.12, 0.74), (0.05, 0.78), (0.07, 0.86), (0, 0.92)], 0, 0, 0, mat, 6)


# --- la villa: pietra chiara, ferro battuto e oro -------------------------------------------------
def gate_villa():
    s = Sculpt(2)

    def side(s):
        # il pilastro grande a conci
        s.slab(0, 0, -7.1, 1.0, 0.36, 1.0, STONE, 0.05, skip="-y")
        for i in range(4):
            k = 0.82 if i % 2 == 0 else 0.74
            s.slab(0, 0.36 + i * 0.66, -7.1, k, 0.62, k, "plaster_warm" if i % 2 else CREAM, 0.05, skip="-y +y")
        s.slab(0, 0.3, -7.1, 0.62, 2.75, 0.62, "stone_grey", 0, skip="-y +y")
        s.slab(0, 3.0, -7.1, 1.05, 0.2, 1.05, STONE, 0.06)
        s.lathe([(0.3, 0), (0.18, 0.1), (0.2, 0.16)], 0, 3.2, -7.1, STONE, 10)
        s.ball(0, 3.62, -7.1, 0.34, GOLD, 12, 8)
        # il pilastro del cancello, con la lanterna
        s.slab(0, 0, -2.55, 0.7, 0.32, 0.7, STONE, 0.05, skip="-y")
        s.slab(0, 0.32, -2.55, 0.55, 2.5, 0.55, CREAM, 0.05, skip="-y +y")
        for x in (-0.285, 0.285):
            s.box(x, 1.55, -2.55, 0.04, 1.9, 0.32, "plaster_warm", 0.015)
        s.slab(0, 2.82, -2.55, 0.78, 0.2, 0.78, STONE, 0.05)
        lantern(s, 0, 3.02, -2.55, 0.95)
        # il muretto e la cancellata
        s.slab(0, 0, -4.76, 0.36, 0.62, 3.75, CREAM, 0.04, skip="-y")
        s.slab(0, 0.6, -4.76, 0.46, 0.13, 3.75, STONE, 0.04)
        for y in (0.95, 2.05):
            s.box(0, y, -4.76, 0.08, 0.09, 3.8, IRON, 0.02)
        for i in range(9):
            z = -6.42 + i * 0.415
            s.rod((0, 0.7, z), (0, 2.36, z), 0.034, IRON, 6)
            s.lathe([(0.075, 0), (0.09, 0.07), (0, 0.3)], 0, 2.34, z, GOLD, 5)
        for i in range(4):
            z = -6.0 + i * 0.83
            s.tube([(0, 1.5 + math.sin(a * math.pi / 5) * 0.24, z + math.cos(a * math.pi / 5) * 0.17) for a in range(11)], 0.026, IRON, 4)
            s.ball(0, 1.5, z, 0.06, GOLD, 6, 4)

    both(side, s)
    # l'arco di ferro sopra le ante, con la stella
    for r, up in ((0.05, 0.0), (0.035, 0.22)):
        s.tube([(0, 3.25 + up + math.sin(math.pi * i / 12) * 0.5, -2.35 + 4.7 * i / 12) for i in range(13)], r, IRON, 6)
    for i in range(1, 12):
        z, y = -2.35 + 4.7 * i / 12, 3.25 + math.sin(math.pi * i / 12) * 0.5
        if i != 6:
            s.rod((0, y, z), (0, y + 0.22, z), 0.022, IRON, 4)
    with s.at(0, 3.9, 0, ry=90, scale=0.62):
        s.lathe([(0.52, -0.07), (0.52, 0.07)], 0, 0, 0, IRON, 16, rx=90)
        for flip in (0, 180):
            with s.at(ry=flip):
                s.prism(kit.star(0.42), 0.06, 0.15, GOLD, bevel=0.03, caps="b")
    return s


def gate_villa_leaf():
    s = Sculpt(2)

    def top(z):
        return 2.05 + 0.5 * math.sin(math.pi / 2 * z / LEAF)

    s.box(0, 1.25, 0.06, 0.1, 2.3, 0.1, IRON, 0.02)
    # sotto è rialzata: aprendosi passa sopra il vialetto che sale
    s.box(0, 1.5, LEAF - 0.06, 0.1, 2.35, 0.1, IRON, 0.02)
    for y in (0.36, 1.02):
        s.box(0, y, LEAF / 2, 0.09, 0.1, LEAF - 0.1, IRON, 0.02)
    s.tube([(0, top(LEAF * i / 6), LEAF * i / 6) for i in range(7)], 0.055, IRON, 6)
    s.box(0, 0.69, LEAF / 2, 0.04, 0.58, LEAF - 0.2, IRON, 0.01)
    for x in (-0.03, 0.03):
        for z in (0.62, 1.62):
            s.box(x, 0.69, z, 0.03, 0.4, 0.72, GOLD, 0.01)
    for i in range(1, 6):
        z = LEAF * i / 6
        if i == 3:
            s.rod((0, 1.02, z), (0, 1.12, z), 0.032, IRON, 6)
            s.rod((0, 1.98, z), (0, top(z), z), 0.032, IRON, 6)
        else:
            s.rod((0, 1.02, z), (0, top(z) + 0.1, z), 0.032, IRON, 6)
        s.lathe([(0.07, 0), (0.085, 0.06), (0, 0.27)], 0, top(z) + 0.06, z, GOLD, 5)
    with s.at(0, 1.55, LEAF / 2, ry=90):
        s.lathe([(0.46, -0.05), (0.46, 0.05)], 0, 0, 0, IRON, 14, rx=90)
        for flip in (0, 180):
            with s.at(ry=flip):
                s.prism(kit.star(0.36), 0.04, 0.11, GOLD, bevel=0.025, caps="b")
    return s


# --- lo yacht: assi bianche, righe blu, corda e salvagenti ------------------------------------------
def gate_sea():
    s = Sculpt(3)

    def side(s):
        for z, r, h in ((-7.1, 0.42, 3.0), (-2.55, 0.31, 2.8)):
            s.lathe([(r * 1.22, 0), (r * 1.22, 0.22), (r * 1.08, 0.3)], 0, 0, z, "plastic_blue", 12)
            for i in range(5):
                a, b = 0.3 + (h - 0.3) * i / 5, 0.3 + (h - 0.3) * (i + 1) / 5
                s.lathe([(r, a), (r, b)], 0, 0, z, "paint_tomato" if i % 2 else "plastic_white", 12)
            s.lathe([(r * 1.2, 0), (r * 1.25, 0.08), (r * 1.2, 0.18), (r * 0.7, 0.24)], 0, h, z, "plastic_blue", 12)
        s.ball(0, 3.52, -7.1, 0.36, "plastic_white", 12, 8)
        lantern(s, 0, 3.02, -2.55, 1.0, "plastic_blue")
        # la staccionata di assi con la corda
        for y in (0.6, 1.7):
            s.box(0.06, y, -4.76, 0.07, 0.16, 3.8, "plastic_blue", 0.025)
        for i in range(8):
            z = -6.34 + i * 0.45
            top = 2.12 + (0.14 if i % 2 else 0)
            s.prism([(z - 0.17, 0.12), (z + 0.17, 0.12), (z + 0.17, top), (z, top + 0.2), (z - 0.17, top)], -0.05, 0.03, "plastic_white", axis="x", bevel=0.02)
        for a, b in ((-6.72, -4.82), (-4.82, -2.86)):
            s.tube([(-0.12, 2.38 - 0.42 * math.sin(math.pi * i / 6), a + (b - a) * i / 6) for i in range(7)], 0.055, "fabric_mustard", 6)
        s.box(0, 1.2, -4.82, 0.18, 2.5, 0.18, "wood_light", 0.03)
        s.ball(0, 2.5, -4.82, 0.15, "plastic_blue", 8, 5)
        # àncora, gomene e un gabbiano
        s.lathe([(0.34, 0), (0.36, 0.1), (0.34, 0.2), (0.36, 0.3), (0.3, 0.38), (0.12, 0.38), (0.12, 0.05)], -0.72, 0, -6.6, "fabric_mustard", 12)

    both(side, s)
    gull(s, 0, 3.86, 7.1, 200)
    # l'arco leggero con la bandierine nautiche
    s.tube([(0, 3.95 + math.sin(math.pi * i / 10) * 0.5, -2.55 + 5.1 * i / 10) for i in range(11)], 0.07, "plastic_white", 7)
    for i in range(1, 10):
        z, y = -2.55 + 5.1 * i / 10, 3.95 + math.sin(math.pi * i / 10) * 0.5
        mat = ("paint_tomato", "plastic_blue", "plastic_glossy_yellow")[i % 3]
        tri = [(0, y - 0.03, z - 0.19), (0, y - 0.03, z + 0.19), (0, y - 0.44, z)]
        s.add([(-0.02, *p[1:]) for p in tri] + [(0.02, *p[1:]) for p in tri], [[0, 2, 1][::-1], [3, 4, 5][::-1]], mat, 1)
    with s.at(0, 4.96, 0, ry=90):
        anchor(s)
    return s


def anchor(s, mat=GOLD):
    s.box(0, 0.02, 0, 0.11, 0.78, 0.11, mat, 0.03)
    s.box(0, 0.26, 0, 0.46, 0.1, 0.1, mat, 0.03)
    s.tube([(math.cos(a) * 0.12, 0.52 + math.sin(a) * 0.12, 0) for a in [i * math.pi / 4 for i in range(9)]], 0.035, mat, 5)
    s.tube([(math.cos(math.pi + math.pi * i / 8) * 0.4, -0.1 + math.sin(math.pi + math.pi * i / 8) * 0.3, 0) for i in range(9)], [0.02, 0.06, 0.06, 0.06, 0.07, 0.06, 0.06, 0.06, 0.02], mat, 6)


def gull(s, x, y, z, ry=0, wings=False):
    with s.at(x, y, z, ry=ry):
        s.ball(0, 0.2, 0, (0.15, 0.14, 0.27), "plastic_white", 8, 5)
        s.ball(0, 0.4, 0.2, 0.115, "plastic_white", 7, 5)
        s.lathe([(0.045, 0), (0, 0.16)], 0, 0.39, 0.29, "plastic_orange", 5, rx=95)
        s.box(0, 0.23, -0.3, 0.14, 0.04, 0.2, "plastic_grey", 0.015, rx=10)
        for side in (-1, 1):
            if not wings:
                s.ball(side * 0.12, 0.24, -0.06, (0.06, 0.1, 0.25), "plastic_grey", 6, 4)
            s.rod((side * 0.06, 0.1, 0), (side * 0.06, 0, 0.02), 0.018, "plastic_orange", 4)
            s.ball(side * 0.085, 0.43, 0.26, 0.022, "paint_night", 5, 3)


def gate_sea_leaf():
    s = Sculpt(3)
    s.box(0, 1.37, 0.08, 0.12, 2.31, 0.14, "plastic_blue", 0.03)
    s.box(0, 1.37, LEAF - 0.08, 0.12, 2.31, 0.14, "plastic_blue", 0.03)
    for y in (0.32, 2.42):
        s.box(0, y, LEAF / 2, 0.12, 0.16, LEAF, "plastic_blue", 0.03)
    for i in range(5):
        s.box(0, 1.3, 0.32 + i * 0.395, 0.06, 2.1, 0.35, "plastic_white", 0.02, skip="-y +y")
    with s.at(0, 1.35, LEAF / 2, ry=90):
        s.donut(0, 0, 0, 0.5, 0.15, ("paint_tomato", "plastic_white", ), n=16, m=8, upright=True)
    for i in range(4):
        a = math.pi / 4 + i * math.pi / 2
        s.box(0, 1.35 + math.sin(a) * 0.52, LEAF / 2 + math.cos(a) * 0.52, 0.34, 0.1, 0.1, "fabric_mustard", 0.03, rx=math.degrees(-a))
    return s


# --- il castello: torrette di pietra, legno e borchie -----------------------------------------------
def gate_mountain():
    s = Sculpt(4)

    def side(s):
        for z, r, h in ((-7.1, 0.5, 3.0), (-2.62, 0.36, 2.95)):
            s.lathe([(r * 1.18, 0), (r * 1.12, 0.3), (r, 0.4), (r * 0.96, h), (r * 1.25, h + 0.22), (r * 1.25, h + 0.42)], 0, 0, z, STONE, 10)
            s.lathe([(r * 1.62, h + 0.4), (r * 1.5, h + 0.48), (r * 0.7, h + 0.48 + r * 1.5), (0, h + 0.48 + r * 3.2)], 0, 0, z, "paint_tomato", 10)
            s.ball(0, h + 0.5 + r * 3.2, z, 0.09, GOLD, 7, 5)
            for i in range(5):
                a = i * 2.4 + z
                y = 0.6 + i * 0.5
                s.box(-abs(math.cos(a)) * r * 0.93, y, z + math.sin(a) * r * 0.9, 0.2, 0.2, 0.3, "stone_grey", 0.05, ry=math.degrees(math.asin(max(-1, min(1, math.sin(a) * 0.9)))) + 0)
        s.box(-0.33, 1.95, -2.62, 0.1, 0.55, 0.17, IRON, 0.02)
        s.box(-0.47, 1.95, -7.1, 0.1, 0.65, 0.2, IRON, 0.02)
        # il muro coi merli
        s.slab(0, 0, -4.8, 0.5, 0.3, 3.7, "stone_grey", 0.05, skip="-y")
        s.slab(0, 0.3, -4.8, 0.38, 1.5, 3.7, STONE, 0.03, skip="-y")
        s.slab(0, 1.78, -4.8, 0.5, 0.14, 3.7, "stone_grey", 0.04)
        for i in range(5):
            s.slab(0, 1.9, -6.35 + i * 0.77, 0.42, 0.52, 0.44, STONE, 0.05, skip="-y")
        for z, y, w in ((-6.1, 0.65, 0.5), (-5.2, 1.3, 0.42), (-4.4, 0.8, 0.55), (-3.4, 1.4, 0.45), (-3.6, 0.6, 0.4)):
            s.box(-0.18, y, z, 0.1, 0.24, w, "stone_grey", 0.04)
        # lo stemma con la stella
        with s.at(-0.24, 1.18, -5.75 + 0.95, ry=-90):
            pass

    both(side, s)
    for z in (-4.8, 4.8):
        with s.at(-0.2, 1.15, z, ry=-90):
            shield(s, 1.0)
    # la trave di pietra ad arco, bassa e sottile, con le catene
    s.tube([(0, 3.7 + math.sin(math.pi * i / 10) * 0.75, -2.35 + 4.7 * i / 10) for i in range(11)], 0.075, WOOD, 6)
    with s.at(0, 4.5, 0, ry=-90):
        for flip in (0, 180):
            with s.at(ry=flip):
                shield(s, 1.15)
    return s


def shield(s, k):
    outline = [(-0.36, 0.42), (-0.36, 0.0), (-0.24, -0.28), (0, -0.48), (0.24, -0.28), (0.36, 0.0), (0.36, 0.42)]
    with s.at(scale=k):
        s.prism(outline, 0, 0.08, GOLD, bevel=0.025)
        s.prism([(x * 0.82, y * 0.82 + 0.01) for x, y in outline], 0.05, 0.12, "paint_tomato", bevel=0.02, caps="b")
        with s.at(0, 0.04, 0.1):
            s.prism(kit.star(0.22), 0, 0.06, "plastic_glossy_yellow", bevel=0.015, caps="b")


def gate_mountain_leaf():
    s = Sculpt(4)

    def top(z):
        return 2.1 + 0.45 * math.sin(math.pi / 2 * z / LEAF)

    for i in range(5):
        z0, z1 = LEAF * i / 5 + 0.02, LEAF * (i + 1) / 5 - 0.02
        s.prism([(z0, 0.2), (z1, 0.2), (z1, top(z1)), (z0, top(z0))], -0.07, 0.07, WOOD if i % 2 else "wood_dark", axis="x", bevel=0.025)
    for y in (0.5, 1.75):
        s.box(0, y, LEAF / 2, 0.22, 0.2, LEAF - 0.02, IRON, 0.03)
        for x in (-0.12, 0.12):
            for i in range(5):
                s.ball(x, y, LEAF * (i + 0.5) / 5, 0.055, GOLD, 6, 4)
    for x in (-0.12, 0.12):
        s.tube([(x, 1.12 + math.sin(a) * 0.17, LEAF - 0.35 + math.cos(a) * 0.17) for a in [k * math.pi / 5 for k in range(11)]], 0.035, GOLD, 5)
    return s


# --- l'isola: bambù, paglia e maschere tiki ---------------------------------------------------------
def bamboo(s, a, b, r=0.09, mat="bamboo", n=7, step=1.0):
    """Una canna con un nodo ogni `step` metri."""
    from mathutils import Vector
    a, b = Vector(a), Vector(b)
    count = max(2, round((b - a).length / step))
    path, radii = [], []
    for i in range(count):
        for t, k in ((0.0, 1.2), (0.12, 0.92)):
            path.append(a.lerp(b, (i + t) / count))
            radii.append(r * k)
    path.append(b)
    radii.append(r * 1.12)
    s.tube(path, radii, mat, n, smooth=60)


def tiki(s, z, h, k=1.0):
    """Una maschera di legno che guarda la strada (−X)."""
    with s.at(0, 0, z, ry=-90, scale=k):
        s.lathe([(0.42, 0), (0.46, 0.3), (0.4, 1.2), (0.46, 2.1), (0.4, h / k)], 0, 0, 0, "wood_light", 9)
        for side in (-1, 1):
            s.ball(side * 0.17, 1.88, 0.37, (0.15, 0.13, 0.09), "plastic_white", 8, 5)
            s.ball(side * 0.17, 1.86, 0.44, (0.06, 0.07, 0.05), IRON, 6, 4)
            s.box(side * 0.19, 2.1, 0.4, 0.34, 0.1, 0.16, "paint_tomato", 0.03, rz=side * 14)
            s.ball(side * 0.46, 1.7, 0.05, (0.1, 0.2, 0.12), "wood_walnut", 6, 4)
        s.box(0, 1.6, 0.46, 0.17, 0.44, 0.18, "wood_walnut", 0.05, taper=(0.6, 0.6))
        s.box(0, 1.16, 0.41, 0.56, 0.3, 0.14, IRON, 0.06)
        for i in range(4):
            s.box(-0.18 + i * 0.12, 1.24, 0.48, 0.09, 0.12, 0.06, "plastic_white", 0.015)
        s.box(0, 0.6, 0.42, 0.4, 0.1, 0.1, "plastic_glossy_yellow", 0.03)
        s.box(0, 0.42, 0.43, 0.55, 0.1, 0.1, "paint_tomato", 0.03)


def thatch_cap(s, x, y, z, r, h, n=10):
    s.lathe([(r * 0.7, 0.05), (r, -0.12), (r * 0.62, h * 0.42), (r * 0.7, h * 0.36), (r * 0.34, h * 0.78), (0, h)], x, y, z, "thatch_straw", n, smooth=40)


def torch(s, x, y, z):
    s.lathe([(0.1, 0), (0.17, 0.3), (0.2, 0.32), (0.16, 0.36)], x, y, z, "wood_walnut", 7)
    s.lathe([(0.1, 0), (0.17, 0.14), (0.09, 0.36), (0, 0.6)], x, y + 0.3, z, "emissive_warm", 6, smooth=70)
    s.lathe([(0.12, 0), (0.2, 0.12), (0.1, 0.24)], x, y + 0.28, z, "plastic_orange", 6, smooth=70)


def gate_tropical():
    s = Sculpt(6)

    def side(s):
        tiki(s, -7.1, 2.85)
        thatch_cap(s, 0, 2.95, -7.1, 0.95, 0.95)
        for dx, dz in ((-0.13, -0.13), (0.13, -0.13), (0, 0.13)):
            bamboo(s, (dx, 0, -2.55 + dz), (dx, 2.95, -2.55 + dz), 0.13)
        for y in (0.8, 2.3):
            s.lathe([(0.3, 0), (0.32, 0.08), (0.3, 0.16)], 0, y, -2.55, "fabric_mustard", 8)
        torch(s, 0, 2.95, -2.55)
        # la palizzata di canne legate
        for i in range(12):
            z = -6.45 + i * 0.315
            bamboo(s, (0, 0, z), (0, 2.1 + 0.28 * math.sin(i * 1.9), z), 0.12, "bamboo" if i % 3 else "wood_light", 6)
        for y in (0.65, 1.75):
            for x in (-0.15, 0.15):
                bamboo(s, (x, y, -6.7), (x, y, -2.85), 0.07, "wood_light", 5)
        for z in (-5.8, -3.6):
            hibiscus(s, -0.24, 1.75, z, 0.27)
            for k in (-1, 1):
                s.ball(-0.18, 1.72, z + k * 0.36, (0.05, 0.13, 0.26), "palm_green", 6, 4, rx=k * 14)

    both(side, s)
    # l'arco di canne con la ghirlanda
    bamboo(s, (0, 3.75, -2.8), (0, 3.75, 2.8), 0.1)
    s.tube([(-0.05, 3.72 - 0.42 * math.sin(math.pi * i / 12), -2.45 + 4.9 * i / 12) for i in range(13)], 0.06, "palm_green", 5)
    for i in range(1, 12):
        hibiscus(s, -0.12, 3.72 - 0.42 * math.sin(math.pi * i / 12), -2.45 + 4.9 * i / 12, 0.19, ("plastic_pink", "plastic_glossy_yellow", "plastic_red")[i % 3])
    for z in (-2.55, 2.55):
        bamboo(s, (0.16, 2.9, z), (0.16, 3.95, z), 0.09)
    return s


def hibiscus(s, x, y, z, r, mat="plastic_pink"):
    for i in range(5):
        a = 2 * math.pi * i / 5
        s.ball(x, y + math.sin(a) * r * 0.55, z + math.cos(a) * r * 0.55, (r * 0.2, r * 0.42, r * 0.5), mat, 5, 3, rx=math.degrees(-a))
    s.ball(x - r * 0.25, y, z, r * 0.24, "plastic_glossy_yellow", 5, 3)


def gate_tropical_leaf():
    s = Sculpt(6)
    for z, low in ((0.1, 0.08), (LEAF - 0.1, 0.3)):
        bamboo(s, (0, low, z), (0, 2.55, z), 0.095)
    for y in (0.35, 1.3, 2.25):
        bamboo(s, (0, y, 0.1), (0, y, LEAF - 0.1), 0.085)
    for y0, y1 in ((0.35, 1.3), (1.3, 2.25)):
        bamboo(s, (0.05, y0, 0.12), (0.05, y1, LEAF - 0.12), 0.055, "wood_light", 5)
        bamboo(s, (-0.05, y1, 0.12), (-0.05, y0, LEAF - 0.12), 0.055, "wood_light", 5)
    for y in (0.35, 1.3, 2.25):
        for z in (0.1, LEAF - 0.1):
            s.lathe([(0.12, -0.09), (0.135, 0), (0.12, 0.09)], 0, y, z, "fabric_mustard", 7)
    for x, flip in ((-0.12, 0), (0.12, 180)):
        with s.at(x, 1.3, LEAF / 2, ry=flip):
            hibiscus(s, 0, 0, 0, 0.42)
    return s


# --- cartellone e cartello --------------------------------------------------------------------------
TUBE = -0.66  # la x della colonnina (il nodo Fill della scena)


def gate_board():
    """Il cartellone a termometro: guarda +Z, la colonnina va da 1,05 a 2,91 m."""
    s = Sculpt(8)
    for x in (-0.98, 0.98):
        s.slab(x, 0, -0.06, 0.2, 3.9, 0.2, WOOD, 0.04, skip="-y")
        s.slab(x, 0, -0.06, 0.42, 0.14, 0.62, STONE, 0.05, skip="-y")
        s.ball(x, 3.9, -0.06, 0.14, GOLD, 9, 6)
    s.box(0, 2.1, 0, 2.12, 3.35, 0.12, "paper_cream", 0.03)
    s.ring(kit.rect(2.36, 3.6, 0, 0.3), kit.rect(2.06, 3.3, 0, 0.45), -0.08, 0.13, "paint_tomato", 0.04, back=True)
    s.box(0, 2.93, 0.065, 1.9, 0.045, 0.03, "paint_tomato", 0.01, skip="-z")
    # una tettoia a righe, col bordo a onde
    for i in range(6):
        x = -1.2 + 0.4 * (i + 0.5)
        mat = "paint_tomato" if i % 2 == 0 else "plastic_white"
        s.box(x, 4.02, 0.16, 0.4, 0.07, 0.62, mat, 0, rx=24)
        s.lathe([(0.2, -0.035), (0.2, 0.035)], x, 3.9, 0.445, mat, 10, rx=90)
    # il termometro: vetro, tacche, bulbo
    bottom, top = 1.05, 2.91
    s.box(TUBE, (bottom + top) / 2 + 0.05, 0.07, 0.44, top - bottom + 0.3, 0.03, "plastic_white", 0.015, skip="-z")
    s.ring(kit.rect(0.44, top - bottom + 0.22, TUBE, bottom - 0.1), kit.rect(0.31, top - bottom + 0.1, TUBE, bottom - 0.04), 0.06, 0.17, "metal_steel", 0.02)
    s.ball(TUBE, 0.84, 0.13, (0.3, 0.3, 0.17), "plastic_red", 14, 8)
    s.lathe([(0.36, -0.02), (0.36, 0.03)], TUBE, 0.84, 0.07, "metal_steel", 16, rx=90)
    s.ball(TUBE - 0.09, 0.94, 0.26, (0.06, 0.08, 0.03), "plastic_white", 6, 4, rz=-30)
    for i in range(11):
        y = bottom + (top - bottom) * i / 10
        big = i % 5 == 0
        s.box(TUBE + 0.3 + (0.06 if big else 0.03), y, 0.075, 0.2 if big else 0.12, 0.04 if big else 0.026, 0.03, "paint_night", 0.008, skip="-z")
    with s.at(0.42, 0.98, 0.06):
        s.prism(kit.star(0.3), 0, 0.09, "plastic_glossy_yellow", bevel=0.03, caps="b")
    return s


def evening_sign():
    """Il cavalletto dell'agente: guarda +Z, le parole le scrive la scena."""
    s = Sculpt(9)
    with s.at(0, 1.0, 0, rx=-6.9):
        s.box(0, 0, 0, 1.06, 0.72, 0.04, "paper_cream", 0.01)
        s.ring(kit.rect(1.24, 0.9, 0, -0.45), kit.rect(1.0, 0.66, 0, -0.33), -0.04, 0.05, "wood_light", 0.025, back=True)
        s.box(0, 0.49, 0, 0.36, 0.12, 0.08, "paint_tomato", 0.03)
        for x in (-0.54, 0.54):
            s.box(x, -0.7, 0, 0.1, 0.72, 0.08, "wood_light", 0.025)
    for x in (-0.4, 0.4):
        s.rod((x, 0, -0.52), (x, 1.36, -0.05), 0.045, "wood_walnut", 6)
    return s


BUDGET = {"gate_villa": 6000, "gate_sea": 6000, "gate_mountain": 6000, "gate_tropical": 9000, "gate_villa_leaf": 1500, "gate_sea_leaf": 1500, "gate_mountain_leaf": 1500,
          "gate_tropical_leaf": 1800, "gate_board": 1800, "evening_sign": 600}

if __name__ == "__main__":
    chosen = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else list(BUDGET)
    for name in chosen:
        kit.export(name, {name: globals()[name]()}, BUDGET[name])
