"""Lo yacht all'ormeggio, l'obiettivo della città di mare (SPEC §2.1 e §3.1, #146): scafo, ponti, salone,
piscina a poppa, pontile, chiatta e la baia col faro. Le coordinate sono quelle di
`scenes/city/visual/yacht_goal.tscn`; la prua guarda il largo (+X), la poppa la strada.
Lancio: blender -b -P blender/models/yacht_goal.py
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import goal_kit as kit  # noqa: E402
from goal_kit import Sculpt  # noqa: E402

BUDGET = 40000
HULL, RED, NAVY, GOLD, DARK, TEAK = "plastic_white", "paint_tomato", "plastic_blue", "metal_gold", "window_pane", "deck_teak"
DECK = 3.0
# Le ordinate dello scafo: x, mezza larghezza in coperta, quanto si stringe sull'acqua, quota del bordo.
STATIONS = [(123.86, 7.1, 0.93, 4.05), (128.0, 7.32, 0.95, 4.05), (146.0, 7.38, 0.96, 4.05), (164.0, 7.32, 0.95, 4.05), (170.0, 6.98, 0.9, 4.12), (175.0, 6.25, 0.8, 4.3),
            (179.5, 5.05, 0.66, 4.55), (183.5, 3.3, 0.46, 4.85), (186.4, 1.5, 0.22, 5.15), (187.6, 0.28, 0.05, 5.35)]
SIDE = [(-0.5, 0.0), (0.5, 0.42), (0.72, 0.5), (2.5, 0.9), (2.72, 0.93), (None, 1.0)]  # quota, da stretto (0) a largo (1)
SIDE_MATS = [RED, GOLD, HULL, NAVY, HULL]


def hull():
    s = Sculpt(2)

    def at(station, y, k):
        x, half, low, top = station
        lean = 1.4 * max(0.0, (x - 176) / 11.6) * (k - 1.0)  # il tagliamare inclinato
        return (x + lean, top if y is None else y, half * (low + (1 - low) * k))

    for side in (-1, 1):
        for level, mat in enumerate(SIDE_MATS):
            (y0, k0), (y1, k1) = SIDE[level], SIDE[level + 1]
            rows = []
            for st in STATIONS:
                p, q = at(st, y0, k0), at(st, y1, k1)
                pair = [(p[0], p[1], side * p[2]), (q[0], q[1], side * q[2])]
                rows.append(pair if side < 0 else pair[::-1])
            s.sheet(rows, mat, smooth=40)
        # la murata vista da dentro, col capodibanda di legno
        inner = [[(x - 0.02, DECK - 0.02, side * max(0.02, half - 0.3)), (x - 0.02, top, side * max(0.02, half - 0.3))] for x, half, _, top in STATIONS]
        s.sheet([row[::-1] if side < 0 else row for row in inner], HULL, smooth=40)
        rail = []
        for x, half, _, top in STATIONS:
            row = [(x, top - 0.03, side * (half + 0.1)), (x, top + 0.09, side * (half + 0.06)), (x, top + 0.09, side * max(0, half - 0.36)), (x, top - 0.03, side * max(0, half - 0.4))]
            rail.append(row if side < 0 else row[::-1])
        s.sheet(rail, "wood_walnut", smooth=30)
        # lo specchio di poppa, aperto in mezzo per la passerella
        for level, mat in enumerate(SIDE_MATS):
            (y0, k0), (y1, k1) = SIDE[level], SIDE[level + 1]
            for (ya, ka), (yb, kb), gap in (((y0, k0), (y1 or DECK, k1), 0.0), ((DECK, k1), (4.05, k1), 1.7))[:2 if y1 is None else 1]:
                p, q = at(STATIONS[0], ya, ka), at(STATIONS[0], yb, kb)
                rows = [[(p[0], ya, side * gap), (q[0], yb, side * gap)], [(p[0], ya, side * p[2]), (q[0], yb, side * q[2])]]
                s.sheet(rows if side < 0 else rows[::-1], mat)
        s.box(124.0, 3.5, side * 4.4, 0.34, 1.12, 5.4, HULL, 0.06)
        s.box(124.0, 4.1, side * 4.4, 0.46, 0.12, 5.5, "wood_walnut", 0.04)
        for z in (3.1, 5.3):
            with s.at(123.82, 1.75, side * z, ry=-90):
                porthole(s, 0.42)
        # oblò
        for i in range(8):
            with s.at(130.5 + i * 4.6, 1.72, side * 7.28, ry=0 if side > 0 else 180, rx=3):
                porthole(s, 0.46)
        # le bitte e i parabordi
        for x in (127, 150, 168):
            s.lathe([(0.16, 0), (0.1, 0.1), (0.1, 0.26), (0.2, 0.32), (0.18, 0.42)], x, DECK, side * 6.75, "metal_steel", 8)
        for x in (134, 143, 152):
            s.rod((x, 3.9, side * 7.45), (x, 2.0, side * 7.5), 0.03, "paper_cream", 4)
            s.ball(x, 1.45, side * 7.55, (0.3, 0.62, 0.3), NAVY, 8, 6)
    # il nome non c'è: una stella d'oro a poppa e una per lato a prua
    with s.at(123.82, 2.05, 0, ry=-90):
        s.prism(kit.star(0.55), 0, 0.1, GOLD, bevel=0.03, caps="b")
    for side in (-1, 1):
        with s.at(177.2, 3.15, side * 5.78, ry=(0 if side > 0 else 180) + side * 16, rx=-14):
            s.prism(kit.star(0.7), -0.1, 0.16, GOLD, bevel=0.04, caps="b")
    return s


def porthole(s, r):
    s.lathe([(r, -0.05), (r, 0.06), (r * 0.8, 0.09)], 0, 0, 0, GOLD, 12, rx=90)
    s.lathe([(r * 0.74, 0), (r * 0.74, 0.1)], 0, 0, 0, DARK, 12, rx=90)


def planks():
    """Il ponte di teak: le doghe corrono lungo la nave."""
    s = Sculpt(3)
    y = DECK + 0.015
    s.prism([(124.15, -7.0), (155.9, -7.05), (155.9, 7.05), (124.15, 7.0)], y - 0.3, y, TEAK, axis="y", caps="b")
    s.prism([(155.9, 4.6), (164.1, 4.6), (164.1, 7.05), (155.9, 7.05)], y - 0.3, y, TEAK, axis="y", caps="b")
    s.prism([(155.9, -7.05), (164.1, -7.05), (164.1, -4.6), (155.9, -4.6)], y - 0.3, y, TEAK, axis="y", caps="b")
    bow = [(x, half - 0.25) for x, half, _, _ in STATIONS if x > 163]
    s.prism([(x, -z) for x, z in bow] + [(x, z) for x, z in bow[::-1]], y - 0.3, y, TEAK, axis="y", caps="b")
    s.box(139.4, 6.17, 0, 15.6, 0.04, 10.2, TEAK, 0, skip="-y")
    s.box(115.1, 0.08, 0, 6.1, 0.2, 5.1, TEAK, 0.03, skip="-y")
    s.box(119, 0.32, 11, 17.0, 0.48, 9.5, TEAK, 0.05, skip="-y")
    return s


def deckhouse(s, x0, x1, half, y0, y1, slant, mat=HULL, band=True, n=5, r=1.1):
    """Una cabina con gli angoli tondi e la fascia di vetro scuro tutt'attorno: `slant` inclina la prua."""
    def outline(grow=0.0, shift=0.0):
        pts = []
        for cx, cz, a0 in ((x1 - r, half - r, 0), (x0 + r, half - r, 90), (x0 + r, -half + r, 180), (x1 - r, -half + r, 270)):
            for i in range(n):
                a = math.radians(a0 + 90 * i / (n - 1))
                pts.append((cx + math.cos(a) * (r + grow) + (shift if cx > (x0 + x1) / 2 else 0), cz + math.sin(a) * (r + grow)))
        return pts

    rows = []
    h = y1 - y0
    for t in (0, 1):
        rows.append([(x, y0 + h * t, z) for x, z in outline(0, -slant * t)][::-1])
    s.sheet(rows, mat, closed=True, smooth=40)
    s.prism(outline(0, -slant), y1 - 0.01, y1, mat, axis="y", caps="b")
    if band:
        glass = []
        for t in (0.34, 0.8):
            glass.append([(x, y0 + h * t, z) for x, z in outline(0.035, -slant * t)][::-1])
        s.sheet(glass, DARK, closed=True, smooth=40)
        for t, w in ((0.32, 0.08), (0.82, 0.08)):
            trim = [[(x, y0 + h * t + dy, z) for x, z in outline(g, -slant * t)][::-1] for dy, g in ((-w, 0.0), (-w * 0.5, 0.08), (w * 0.5, 0.08), (w, 0.0))]
            s.sheet(trim, HULL if mat != HULL else NAVY, closed=True, smooth=30)


def awning(s, x0, x1, half, y, h, mat, r=1.2, n=4, edge=None):
    """Un ponte che sporge: soletta tonda negli angoli con il bordo smussato."""
    pts = []
    for cx, cz, a0 in ((x1 - r, half - r, 0), (x0 + r, half - r, 90), (x0 + r, -half + r, 180), (x1 - r, -half + r, 270)):
        for i in range(n):
            a = math.radians(a0 + 90 * i / (n - 1))
            pts.append((cx + math.cos(a) * r, cz + math.sin(a) * r))
    s.prism(pts, y - h, y, mat, axis="y", bevel=0.08, smooth=40)
    if edge:
        s.sheet([[(x + (0.03 if x > (x0 + x1) / 2 else -0.03), y - h * k, z * (1 + 0.03 / half)) for x, z in pts[::-1]] for k in (0.72, 0.28)], edge, closed=True, smooth=40)
    return pts


def cabins():
    s = Sculpt(4)
    # il salone: due ali attorno al passaggio, con le vetrate
    for side in (-1, 1):
        z = side * 3.45
        s.box(140, 4.45, z, 15.0, 2.9, 3.1, HULL, 0.12, skip="-y +y")
        with s.at(140, DECK, side * 5.0, ry=0 if side > 0 else 180):
            for i in range(5):
                s.window(-6.0 + i * 3.0, 0.75, 2.1, 1.45, HULL, "window_warm" if i in (1, 3) else DARK, None, sill=False, bars=(1, 0), deep=0.1, t=0.1)
            s.box(0, 0.32, 0.03, 15.05, 0.16, 0.08, NAVY, 0.02)
        for x, ry in ((132.5, -90), (147.5, 90)):
            with s.at(x, DECK, z, ry=ry):
                s.window(0, 0.45, 1.5, 1.95, HULL, "window_warm", None, sill=False, round_top=True, bars=(1, 1), deep=0.12)
        for x in (132.2, 147.8):
            s.rod((x, DECK, side * 5.4), (x, 5.9, side * 5.4), 0.09, HULL, 8)
    # dentro: divani, boiserie e plafoniere
    for side in (-1, 1):
        with s.at(140, DECK, side * 1.9, ry=0 if side < 0 else 180):
            s.box(0, 0.5, 0.03, 14.9, 1.0, 0.06, "wood_walnut", 0.02, skip="-z")
            s.box(0, 1.03, 0.05, 14.9, 0.08, 0.1, GOLD, 0.02, skip="-z")
            for x in (-5.5, 5.5):
                with s.at(x, 1.85, 0.03):
                    porthole(s, 0.42)
            for x in (-2.6, 2.6):
                s.ring(kit.rect(0.98, 1.24, x, 1.24), kit.rect(0.78, 1.04, x, 1.34), 0.0, 0.08, GOLD, 0.02)
                s.box(x, 1.86, 0.03, 0.78, 1.04, 0.02, "plastic_red" if x > 0 else "plastic_blue", 0, skip="-z")
                with s.at(x, 1.86, 0.04):
                    s.prism(kit.star(0.27), 0, 0.03, "plastic_glossy_yellow", caps="b")
        z = side * 1.55
        s.box(139, 3.16, z, 4.0, 0.3, 0.6, HULL, 0.05, skip="-y")
        for i in range(3):
            s.box(137.72 + i * 1.28, 3.4, z - side * 0.03, 1.24, 0.24, 0.58, "fabric_petrol", 0.08)
            s.box(137.72 + i * 1.28, 3.72, side * 1.76, 1.2, 0.5, 0.2, "fabric_petrol", 0.08)
        s.box(137.5, 3.64, side * 1.62, 0.42, 0.36, 0.16, "fabric_mustard", 0.06, rx=side * 12)
        s.box(140.4, 3.64, side * 1.62, 0.42, 0.36, 0.16, "fabric_tomato", 0.06, rx=side * 12)
    for x in (135, 140, 145):
        s.lathe([(0.34, 0), (0.34, 0.05)], x, 5.79, 0, "emissive_warm", 10)
        s.lathe([(0.42, 0.02), (0.42, 0.07)], x, 5.78, 0, GOLD, 10)
    awning(s, 131.0, 149.0, 5.85, 6.16, 0.34, HULL, edge=NAVY)
    # secondo ponte, con le scialuppe
    deckhouse(s, 134.2, 144.8, 3.55, 6.16, 8.55, 0.9)
    awning(s, 132.8, 146.6, 4.3, 8.82, 0.28, HULL, edge=RED)
    s.rail([(131.3, 3.0), (131.3, 5.5), (148.7, 5.5), (148.7, -5.5), (131.3, -5.5), (131.3, -3.0)], 6.16, "metal_steel", 0.95, 1.7)
    for side in (-1, 1):
        with s.at(139.5, 6.5, side * 4.72):
            s.ball(0, 0.22, 0, (2.0, 0.42, 0.55), HULL, 12, 6)
            s.ball(0, 0.42, 0, (1.8, 0.42, 0.5), "plastic_orange", 12, 6)
            for x in (-1.2, 1.2):
                s.box(x, -0.12, 0, 0.14, 0.5, 0.7, "metal_steel", 0.03)
                s.tube([(x, -0.3, -side * 0.62), (x, 1.05, -side * 0.62), (x, 1.32, -side * 0.35), (x, 1.32, side * 0.1)], 0.05, HULL, 5)
        s.donut(133.4, 7.25, side * 3.62, 0.36, 0.1, (RED, HULL), upright=True)
    # la plancia e il ponte sole
    deckhouse(s, 136.4, 143.6, 2.7, 8.82, 10.8, 0.7)
    awning(s, 135.4, 145.2, 3.2, 11.06, 0.26, HULL, edge=NAVY)
    s.rail([(133.2, 0), (133.2, 3.9), (135.9, 3.9)], 8.82, "metal_steel", 0.9, 1.3)
    s.rail([(133.2, 0), (133.2, -3.9), (135.9, -3.9)], 8.82, "metal_steel", 0.9, 1.3)
    # il fumaiolo rosso con la stella, che si vede dalla porta del negozio
    with s.at(140.4, 11.0, 0, rz=9):
        s.lathe([(1.95, 0), (1.95, 0.35), (1.7, 0.5), (1.55, 3.0)], 0, 0, 0, RED, 16, squash=0.78)
        s.lathe([(1.62, 3.0), (1.6, 3.55)], 0, 0, 0, HULL, 16, squash=0.78)
        s.lathe([(1.58, 3.55), (1.54, 4.2), (1.3, 4.24), (1.28, 3.9)], 0, 0, 0, "paint_night", 16, squash=0.78)
        for ry in (-90, 90):
            with s.at(0, 1.75, 0, ry=ry):
                s.prism(kit.star(0.95), 1.3, 1.78, GOLD, bevel=0.05, caps="b")
    # l'albero coi radar
    with s.at(143.6, 11.0, 0):
        s.lathe([(0.42, 0), (0.32, 3.4), (0.2, 6.6), (0.12, 9.4)], 0, 0, 0, HULL, 8)
        for y, w in ((4.3, 2.0), (6.6, 1.4)):
            s.box(0, y, 0, 0.18, 0.16, w * 2, HULL, 0.04)
            for side in (-1, 1):
                s.lathe([(0.2, 0), (0.42, 0.18), (0.5, 0.5), (0.36, 0.85), (0, 1.0)], 0, y, side * w * 0.92, HULL if y < 5 else RED, 10, smooth=180)
        s.box(-0.5, 3.0, 0, 0.3, 0.3, 2.5, RED, 0.06, ry=20)
        s.rod((-0.4, 2.6, 0), (-0.4, 3.0, 0), 0.08, "metal_steel", 6)
        s.flag(0, 9.2, 0, 2.6, 2.6, RED, ry=140, r=0.05)
    # il gran pavese, dalla cima dell'albero ai bordi
    mats = (RED, "plastic_glossy_yellow", NAVY, HULL, "plastic_green")
    for z in (-6.9, 6.9):
        s.pennants((143.6, 19.6, 0), (124.6, 4.3, z), mats, count=13, size=0.8, sag=0.8)
        s.pennants((143.6, 19.6, 0), (152.2, 4.3, z), mats[::-1], count=9, size=0.8, sag=0.5)
    s.sale_sign(131.2, 7.0, 0, 5.6, 1.5, RED)
    return s


def pool():
    s = Sculpt(5)
    for x, sx, z, sz in ((156.02, 0.1, 0, 9.0), (163.98, 0.1, 0, 9.0), (160, 8.0, -4.5, 0.1), (160, 8.0, 4.5, 0.1)):
        s.box(x, 2.58, z, sx, 0.72, sz, "tile_pool", 0)  # fin sotto il bordo bianco
    s.box(160, 2.12, 0, 8.2, 0.06, 9.2, "tile_pool", 0, skip="-y")
    for z in (-4.68, 4.68):
        s.box(160, 3.02, z, 9.0, 0.16, 0.46, HULL, 0.06, skip="-y")
    for x in (155.8, 164.2):
        s.box(x, 3.02, 0, 0.46, 0.16, 8.9, HULL, 0.06, skip="-y")
    for z in (1.7, 2.35):
        s.tube([(163.8, 2.6, z), (163.8, 3.6, z), (164.0, 3.85, z), (164.4, 3.85, z), (164.6, 3.6, z), (164.6, 3.0, z)], 0.045, "metal_steel", 6)
    # sdraio lungo i bordi e sul ponte di prua
    for x, z, ry, mat in ((158, 6.05, 90, "fabric_sky"), (161.6, 6.05, 90, "fabric_tomato"), (158, -6.05, 90, "fabric_mustard"), (161.6, -6.05, 90, "fabric_sky")):
        with s.at(x, DECK + 0.02, z, ry=ry):
            s.box(0, 0.22, 0.05, 0.74, 0.12, 2.0, "wood_light", 0.04)
            s.box(0, 0.35, -0.3, 0.7, 0.15, 1.3, mat, 0.06)
            s.box(0, 0.56, 0.68, 0.7, 0.15, 0.85, mat, 0.06, rx=-36)
    for x, z, mats in ((151.8, 5.6, ("plastic_blue", "fabric_cream")), (151.8, -5.6, (RED, "fabric_cream")), (167.2, -5.2, (RED, "fabric_cream"))):
        s.lathe([(0.36, 0), (0.3, 0.14), (0.08, 0.2)], x, DECK, z, HULL, 10)
        s.rod((x, DECK, z), (x, DECK + 2.6, z), 0.05, "metal_steel", 6)
        s.parasol(x, DECK + 2.05, z, 1.45, 0.6, mats)
        s.lathe([(0.42, 0.6), (0.42, 0.68)], x, DECK, z, "wood_light", 12)
    # l'elisuperficie con la stella, a prua
    s.lathe([(3.4, 0), (3.4, 0.03)], 173.2, DECK + 0.015, 0, NAVY, 24)
    s.lathe([(3.1, 0), (3.1, 0.02)], 173.2, DECK + 0.035, 0, HULL, 24)
    s.lathe([(2.85, 0), (2.85, 0.02)], 173.2, DECK + 0.045, 0, NAVY, 24)
    with s.at(173.2, DECK + 0.06, 0, rx=-90, rz=-90):
        s.prism(kit.star(2.2), 0, 0.02, "plastic_glossy_yellow", caps="b")
    s.lathe([(0.5, 0), (0.42, 0.3), (0.42, 0.6), (0.55, 0.7), (0.3, 0.8)], 182.4, DECK, 0, "metal_steel", 10)
    s.flag(186.6, 5.2, 0, 2.6, 1.5, "plastic_glossy_yellow", ry=30, r=0.04)
    # giochi in piscina
    s.donut(158.4, 3.02, -2.6, 0.62, 0.2, ("plastic_pink", HULL))
    s.donut(162.0, 3.02, 2.7, 0.55, 0.19, (RED, HULL))
    s.ball(160.6, 3.2, -3.1, 0.34, "plastic_glossy_yellow", 10, 7)
    return s


def pier():
    s = Sculpt(6)
    s.box(111.75, 0.0, 0, 1.1, 0.2, 5.1, "stone_white", 0.03, rz=8, skip="-y")
    for x in (112.6, 117.6):
        for z in (-2.42, 2.42):
            s.lathe([(0.2, -0.8), (0.2, 1.12), (0.24, 1.14), (0.24, 1.3), (0.1, 1.42)], x, 0, z, "wood_walnut", 8)
            s.lathe([(0.235, 0.78), (0.25, 0.86), (0.235, 0.94)], x, 0, z, HULL, 8)
    for z in (-2.42, 2.42):
        for y, r in ((1.08, 0.055), (0.62, 0.04)):
            s.tube([(112.6 + 5 * i / 8, y - 0.16 * math.sin(math.pi * i / 8), z) for i in range(9)], r, "fabric_mustard", 5)
        with s.at(115.1, 0.68, z + (0.07 if z > 0 else -0.07)):
            s.donut(0, 0, 0, 0.36, 0.1, (RED, HULL), upright=True)
    # la passerella
    a, b = (117.45, 0.1), (124.25, 2.98)
    angle = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    length = math.hypot(b[0] - a[0], b[1] - a[1])
    with s.at((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + 0.02, 0, rz=angle):
        s.box(0, 0, 0, length, 0.12, 3.0, RED, 0.03)
        for i in range(12):
            s.box(-length / 2 + length * (i + 0.5) / 12, 0.07, 0, 0.1, 0.05, 2.7, HULL, 0.02, skip="-y")
        for z in (-1.55, 1.55):
            s.box(0, 0.02, z, length, 0.3, 0.12, HULL, 0.04)
            for i in range(5):
                x = -length / 2 + 0.25 + (length - 0.5) * i / 4
                s.rod((x, 0.1, z), (x + 0.4, 1.12, z), 0.045, HULL, 6)
                s.ball(x + 0.41, 1.16, z, 0.075, GOLD, 6, 4)
            for up in (0.55, 1.05):
                s.rod((-length / 2 + 0.45 * up + 0.2, up, z), (length / 2 + 0.4 * up - 0.3, up, z), 0.035, "metal_steel", 5)
    # la chiatta per la consegna del veicolo
    for z in (6.2, 15.8):
        for i in range(4):
            with s.at(112.6 + i * 4.3, 0.22, z):
                s.donut(0, 0, 0, 0.34, 0.15, ("rubber_dark",), n=10, m=6, upright=True)
    for x in (111, 127):
        for z in (6.8, 15.2):
            s.lathe([(0.2, 0), (0.13, 0.1), (0.13, 0.34), (0.26, 0.4), (0.22, 0.52)], x, 0.55, z, NAVY, 8)
    for i in range(6):
        s.box(112.2 + i * 2.75, 0.575, 6.6, 1.35, 0.03, 0.4, "plastic_glossy_yellow", 0, skip="-y")
        s.box(112.2 + i * 2.75, 0.575, 15.4, 1.35, 0.03, 0.4, "plastic_glossy_yellow", 0, skip="-y")
    # gabbiani sui pali
    return s


def sailboat(s, x, z, k, mat, ry):
    with s.at(x, 0, z, ry=ry, scale=k):
        s.prism([(-1.6, 0.8), (-1.3, 0), (1.5, 0), (2.4, 0.95)], -0.6, 0.6, mat, bevel=0.15)
        s.rod((0.2, 0.7, 0), (0.2, 6.2, 0), 0.07, "wood_light", 5)
        s.prism([(-1.8, 1.3), (0.05, 1.3), (0.05, 5.9)], -0.03, 0.03, "paper_cream")
        s.prism([(0.4, 1.4), (2.1, 1.3), (0.4, 5.3)], -0.03, 0.03, "fabric_tomato")


def bay():
    """Quello che c'è attorno: il faro, le vele, le isolette e la costa dietro la città."""
    s = Sculpt(8)
    s.plain("hill_near", y=-0.5)
    # il faro sugli scogli, sul lato libero dalla nave
    fx, fz = 222.0, -17.0
    for dx, dz, k in ((0, 0, 7.5), (6, 3, 4.5), (-6, 2, 4), (3, -6, 4.5), (-3, 6, 3.2)):
        s.rock(fx + dx, 0.3, fz + dz, (k, k * 0.5, k), "rock_grey", 9, 6, 0.12)
    r = [(3.0, 3.0), (2.75, 7.4), (2.5, 11.8), (2.25, 16.2), (2.05, 20.6)]
    for i in range(4):
        s.lathe([(r[i][0], r[i][1]), (r[i + 1][0], r[i + 1][1])], fx, 0, fz, RED if i % 2 == 0 else HULL, 14)
    s.lathe([(2.05, 20.6), (3.0, 21.0), (3.0, 21.5)], fx, 0, fz, HULL, 14)
    s.lathe([(1.6, 21.5), (1.6, 24.0)], fx, 0, fz, "emissive_warm", 10)
    for i in range(5):
        a = 2 * math.pi * i / 5
        s.rod((fx + math.cos(a) * 1.65, 21.5, fz + math.sin(a) * 1.65), (fx + math.cos(a) * 1.65, 24.1, fz + math.sin(a) * 1.65), 0.14, "paint_night", 4)
    s.lathe([(2.3, 24.0), (2.1, 24.5), (0.4, 26.4), (0, 27.2)], fx, 0, fz, RED, 14)
    for x, z, k, mat, ry in ((205, 34, 1.9, HULL, 20), (246, 60, 2.4, NAVY, -30), (238, -62, 2.2, HULL, 200), (290, 18, 3.0, RED, 10), (196, -44, 1.6, RED, 160)):
        sailboat(s, x, z, k, mat, ry)
    for x, z, rx, h, rz, mat in ((420, -140, 90, 34, 60, "hill_far"), (470, 90, 120, 42, 90, "hill_far"), (360, 210, 70, 26, 60, "hill_near"),
                                 (-110, -90, 70, 26, 90, "hill_near"), (-150, 40, 60, 34, 110, "hill_far"), (-80, 150, 70, 22, 60, "hill_near"), (20, 231, 92, 30, 60, "hill_far"), (20, -190, 90, 26, 60, "hill_far")):
        s.dome(x, z, rx, h, rz, mat, 12)
    # le case bianche sulla costa
    for i, (x, z) in enumerate(((360, 188), (368, 200), (352, 206), (366, 214))):
        w = 7 + i % 3 * 2
        s.slab(x, 6, z, w, 16 + i % 2 * 4, w, "plaster_white", 0)
        s.hip_roof(x, 22 + i % 2 * 4 + 0.2, z, w, w, 2.6, "roof_terracotta", ridge=0.02, over=0.6, courses=2)
    return s


if __name__ == "__main__":
    kit.export("yacht_goal", {"Hull": hull(), "Planks": planks(), "Cabins": cabins(), "Pool": pool(), "Pier": pier(), "Bay": bay()}, BUDGET)
