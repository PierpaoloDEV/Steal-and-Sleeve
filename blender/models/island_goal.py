"""L'isola tropicale, l'obiettivo della città dei tropici (SPEC §2.1 e §3.1, #146): pontile, casa di paglia
su due piani di tetto, laguna con le carte, palme e il vulcano sullo sfondo. Le coordinate sono quelle di
`scenes/city/visual/island_goal.tscn`; la spiaggia (la mesh `island_sand.res`) resta nella scena, perché è
anche la collisione.
Lancio: blender -b -P blender/models/island_goal.py
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import gates  # noqa: E402
import goal_kit as kit  # noqa: E402
from gates import bamboo, hibiscus, torch  # noqa: E402
from goal_kit import Sculpt  # noqa: E402

BUDGET = 40000
STRAW, CANE, WOOD, LIGHT, RED, WARM = "thatch_straw", "bamboo", "wood_walnut", "wood_light", "paint_tomato", "window_warm"
SAND = 1.2  # il piano della spiaggia attorno alla casa


def thatch(s, x, z, sx, sz, y, h, top, courses=5, n=28, mat=STRAW, lip=0.45):
    """Un tetto di paglia a file sovrapposte, con la frangia: pianta a rettangolo tondo sx × sz alla
    gronda, stretta a `top` (0–1) in cima."""
    def outline(k, y0, fringe=0.0):
        row = []
        for i in range(n):
            a = 2 * math.pi * i / n
            c, d = math.cos(a), -math.sin(a)
            r = 1.0 / (abs(c) ** 4 + abs(d) ** 4) ** 0.25
            row.append((x + c * r * sx / 2 * k, y0 - (fringe if i % 2 else 0), z + d * r * sz / 2 * k))
        return row

    for i in range(courses):
        t0, t1 = i / courses, (i + 1) / courses
        curve = lambda t: 1 - (1 - top) * (t ** 0.85)  # noqa: E731 — la falda è appena concava
        k0, k1 = curve(t0), curve(t1)
        grow = lip / (sx / 2)
        s.sheet([outline(k0 * 0.9, y + h * t0 + 0.05), outline(k0 + grow * 0.7, y + h * t0 - 0.24, 0.2), outline(k0 + grow * 0.55, y + h * t0 + 0.02), outline(k1, y + h * t1)],
                mat, closed=True, smooth=32)
    under = outline(0.9, y + 0.05)
    s.add(under, [list(range(n))[::-1]], mat)  # il sottotetto, che si vede da sotto la gronda
    cap = outline(top, y + h)
    s.add(cap, [list(range(n))], mat)


def house():
    s = Sculpt(3)
    y = SAND
    # la pedana di assi e i gradini
    s.box(140, y + 0.02, 0, 16.6, 0.2, 14.6, LIGHT, 0.05, skip="-y")
    for x in (131.5, 148.5):
        s.box(x, y - 0.05, 0, 0.7, 0.16, 4.2, WOOD, 0.05, skip="-y")
    for side in (-1, 1):
        z = side * 4.4
        s.box(140, 2.85, z, 14, 3.1, 4.8, "wood_bleached", 0, skip="-y +y")
        # gli angoli di bambù e le traverse
        for x in (133, 147):
            for dz in (-2.4, 2.4):
                bamboo(s, (x, y, z + dz), (x, 4.4, z + dz), 0.15)
        for yy in (1.42, 4.2):
            bamboo(s, (133, yy, side * 6.86), (147, yy, side * 6.86), 0.1, n=5, step=2.2)
            for x in (132.92, 147.08):
                bamboo(s, (x, yy, side * 2.0), (x, yy, side * 6.8), 0.1, n=5, step=2.2)
        # le finestre con la ribalta di canne, sul mare
        with s.at(140, y, side * 6.8, ry=0 if side > 0 else 180):
            for x in (-4.4, 0, 4.4):
                shutter_window(s, x, 0.95, 1.9, 1.35, WARM if x == 0 else "window_pane")
            for x in (-2.2, 2.2):
                bamboo(s, (x, 0.2, 0.05), (x, 3.0, 0.05), 0.1, LIGHT, 5, 1.4)
        for x, ry in ((133, -90), (147, 90)):
            with s.at(x, y, z, ry=ry):
                shutter_window(s, 0, 0.95, 1.9, 1.35, WARM)
        # i pali del portico
        for x in (132.3, 147.7):
            for zz in (2.1, 6.8):
                bamboo(s, (x, y, side * zz), (x, 4.6, side * zz), 0.16)
                s.lathe([(0.2, 0), (0.22, 0.12), (0.2, 0.24)], x, 3.7, side * zz, "fabric_mustard", 7)
    # il tetto: due piani di paglia e il pennacchio
    s.box(140, 4.3, 0, 15.4, 0.16, 13.64, LIGHT, 0, skip="+y")
    thatch(s, 140, 0, 18.4, 16.4, 4.45, 4.1, 0.47, 6)
    s.box(140, 8.9, 0, 6.6, 1.5, 5.8, "wood_bleached", 0, skip="-y +y")
    for x in (-3.3, 3.3):
        for z in (-2.9, 2.9):
            bamboo(s, (140 + x, 8.3, z), (140 + x, 9.8, z), 0.15)
    for ry, d in ((-90, 3.32), (90, 3.32), (0, 2.92), (180, 2.92)):
        with s.at(140, 8.55, 0, ry=ry):
            for x in (-1.2, 1.2):
                s.ring(kit.rect(1.3, 0.95, x, 0.05), kit.rect(1.04, 0.7, x, 0.17), d, d + 0.12, CANE, 0.03)
                s.box(x, 0.52, d + 0.03, 1.04, 0.7, 0.02, WARM, 0, skip="-z")
    thatch(s, 140, 0, 9.8, 9.0, 9.75, 4.9, 0.09, 6, 22)
    s.lathe([(0.5, 0), (0.62, 0.2), (0.34, 0.75), (0.46, 0.95), (0, 1.9)], 140, 14.4, 0, STRAW, 9, smooth=30)
    s.lathe([(0.4, 0), (0.44, 0.12), (0.4, 0.24)], 140, 15.05, 0, RED, 9)
    s.flag(140, 16.0, 0, 2.9, 2.7, RED, ry=122, r=0.06)
    # il cartello, appeso a due pali con le fiaccole
    s.sale_sign(129.8, 4.95, 0, 5.4, 1.3, RED, 5)
    for z in (-3.1, 3.1):
        bamboo(s, (129.95, y - 0.2, z), (129.95, 6.0, z), 0.14)
        torch(s, 129.95, 6.0, z)
    s.tube([(129.9, 5.9 - 0.0 * i, -3.1 + 6.2 * i / 2) for i in range(3)], 0.07, WOOD, 5)
    for z in (-2.3, 0.0, 2.3):
        hibiscus(s, 129.72, 5.95, z, 0.3, "plastic_pink" if z else "plastic_glossy_yellow")
    # dentro il portico: stuoia, tavole da surf, lanterne e maschere
    s.box(140, y + 0.135, 0, 13.6, 0.04, 2.0, "fabric_mustard", 0, skip="-y")
    s.box(140, y + 0.145, 0, 13.4, 0.04, 1.6, "fabric_teal", 0, skip="-y")
    for i in range(9):
        s.box(134.2 + i * 1.45, y + 0.155, 0, 0.5, 0.04, 0.5, "fabric_mustard", 0, ry=45, skip="-y")
    for side in (-1, 1):
        with s.at(140, y, side * 2.0, ry=0 if side < 0 else 180):
            for x in (-6.8, -2.3, 2.3, 6.8):
                bamboo(s, (x, 0.1, 0.05), (x, 3.1, 0.05), 0.11, n=5, step=1.4)
            for yy in (0.95, 2.95):
                bamboo(s, (-6.9, yy, 0.05), (6.9, yy, 0.05), 0.07, LIGHT, 5, 2.4)
            for x, mat, band in ((-5.3, RED, "paper_cream"), (-3.7, "plastic_blue", "plastic_glossy_yellow"), (3.8, "plastic_glossy_yellow", RED), (5.3, "plastic_cyan", "paper_cream")):
                surfboard(s, x, 0.25, 0.17, 2.4, mat, band)
            for x in (0.0,):
                s.ring(kit.rect(1.5, 1.9, x, 1.05), kit.rect(1.22, 1.62, x, 1.19), 0, 0.12, CANE, 0.03)
                s.box(x, 2.0, 0.04, 1.22, 1.62, 0.02, "plastic_purple" if side > 0 else "plastic_blue", 0, skip="-z")
                with s.at(x, 2.0, 0.05):
                    s.prism(kit.star(0.42), 0, 0.05, "plastic_glossy_yellow", caps="b")
    for x, mat in ((134.6, "plastic_orange"), (138.2, "plastic_pink"), (141.8, "plastic_glossy_yellow"), (145.4, "plastic_orange")):
        s.rod((x, 4.25, 0), (x, 3.95, 0), 0.015, WOOD, 4)
        s.ball(x, 3.72, 0, (0.3, 0.26, 0.3), "emissive_warm", 10, 6)
        for dy in (-0.2, 0.2):
            s.lathe([(0.17, -0.03), (0.17, 0.03)], x, 3.72 + dy, 0, mat, 9)
    return s


def shutter_window(s, x, y, w, h, pane):
    """Finestra di canne con la ribalta aperta verso l'alto, nel piano (x, y)."""
    s.ring(kit.rect(w + 0.3, h + 0.3, x, y - 0.15), kit.rect(w, h, x, y), 0, 0.14, CANE, 0.04)
    s.box(x, y + h / 2, 0.03, w, h, 0.02, pane, 0, skip="-z")
    s.box(x, y + h / 2, 0.06, 0.07, h, 0.06, CANE, 0.015)
    with s.at(x, y + h + 0.16, 0.1, rx=-58):
        for i in range(5):
            s.box(-w / 2 + w * (i + 0.5) / 5, -h * 0.46, 0, w / 5 - 0.03, h * 0.92, 0.07, STRAW if i % 2 else LIGHT, 0.02)
    for side in (-1, 1):
        s.rod((x + side * w * 0.42, y + 0.1, 0.12), (x + side * w * 0.42, y + h * 0.72, 0.98), 0.03, WOOD, 4)
    s.box(x, y - 0.24, 0.2, w + 0.2, 0.22, 0.32, LIGHT, 0.04)
    for i in range(3):
        s.ball(x - w / 2 + w * (i + 0.5) / 3, y - 0.08, 0.22, (0.27, 0.16, 0.17), "palm_green" if i % 2 else "plastic_pink", 6, 3)


def surfboard(s, x, y, z, h, mat, band, lean=-4):
    outline = [(0, 0), (0.2, 0.18), (0.29, 0.6), (0.31, 1.2), (0.26, 1.8), (0.13, h - 0.1), (0, h), (-0.13, h - 0.1), (-0.26, 1.8), (-0.31, 1.2), (-0.29, 0.6), (-0.2, 0.18)]
    with s.at(x, y, z, rx=lean):
        s.prism(outline, -0.045, 0.045, mat, bevel=0.035)
        s.prism([(-0.075, 0.1), (0.075, 0.1), (0.075, h - 0.14), (-0.075, h - 0.14)], 0.04, 0.056, band, caps="b")


def pier():
    s = Sculpt(4)
    for i in range(6):
        s.box(111.25 + i * 0.43, 0.02 + i * 0.128, 0, 0.42, 0.12, 3.36, LIGHT if i % 2 else "wood_bleached", 0.03)
    for i in range(16):
        s.box(113.6 + i * 0.64, 0.68, 0, 0.61, 0.14, 3.4, ("wood_bleached", LIGHT, LIGHT)[i % 3], 0.03)
    for z in (-1.35, 1.35):
        s.box(118.5, 0.52, z, 10.2, 0.18, 0.22, WOOD, 0.04)
    for i in range(5):
        for z in (-1.75, 1.75):
            x = 113.7 + i * 2.4
            s.lathe([(0.15, -0.8), (0.14, 1.72), (0.18, 1.74), (0.18, 1.86), (0.08, 1.96)], x, 0, z, WOOD, 7)
            s.lathe([(0.17, 1.3), (0.19, 1.38), (0.17, 1.46)], x, 0, z, "fabric_mustard", 7)
            if i < 4:
                s.tube([(x + 2.4 * k / 5, 1.52 - 0.3 * math.sin(math.pi * k / 5), z) for k in range(6)], 0.045, "fabric_mustard", 5)
    torch(s, 113.7, 1.9, -1.75)
    torch(s, 113.7, 1.9, 1.75)
    # il motoscafo all'ormeggio
    with s.at(117.6, 0, -4.2):
        levels = ((0.02, 0.55, 0.9), (0.55, 0.86, 1.0), (0.75, 0.9, 1.0), (1.1, 1.0, 1.04))
        mats = (RED, "paper_cream", RED)
        stations = [(-2.6, 0.92), (-1.0, 1.0), (0.8, 0.96), (1.8, 0.68), (2.45, 0.28), (2.75, 0.02)]
        for side in (-1, 1):
            for k, mat in enumerate(mats):
                rows = []
                for x, half in stations:
                    pair = [(x * lv[2], lv[0] + (0.12 * max(0, x) / 2.7 if lv[0] > 0.5 else 0), side * half * lv[1]) for lv in (levels[k], levels[k + 1])]
                    rows.append(pair if side < 0 else pair[::-1])
                s.sheet(rows, mat, smooth=40)
        for k, mat in enumerate(mats):
            s.box(-2.66, (levels[k][0] + levels[k + 1][0]) / 2, 0, 0.08, levels[k + 1][0] - levels[k][0], 1.84 * levels[k][1], mat, 0)
        deck = [(x * 1.03, half * 0.98) for x, half in stations]
        s.prism([(x, -z) for x, z in deck if x > 0.3] + [(x, z) for x, z in deck[::-1] if x > 0.3], 1.1, 1.24, LIGHT, axis="y", bevel=0.04)
        s.box(-1.1, 0.7, 0, 3.0, 0.1, 1.8, LIGHT, 0)
        for x in (-1.9, -0.5):
            s.box(x, 0.9, 0, 0.62, 0.3, 1.5, "fabric_cream", 0.08)
            s.box(x - 0.32, 1.2, 0, 0.18, 0.55, 1.5, "fabric_cream", 0.08)
        s.prism([(0.35, 1.2), (0.75, 1.24), (0.45, 1.85), (0.36, 1.85)], -0.82, 0.82, "window_pane", bevel=0.02)
        s.box(-2.75, 0.95, 0, 0.42, 0.85, 0.5, "paint_night", 0.09)
        s.box(-2.75, 1.42, 0, 0.5, 0.26, 0.56, RED, 0.08)
    s.rod((118.4, 1.2, -3.35), (118.5, 1.4, -1.8), 0.03, "fabric_mustard", 4)
    return s


def garden():
    s = Sculpt(5)
    # il giro di sassi attorno alla laguna, aperto dalla parte della casa
    for i in range(20):
        a = 2 * math.pi * (i + 0.5) / 20
        x, z = 160 + math.cos(a) * 5.15, math.sin(a) * 5.75
        if x < 157 and abs(z) < 2.6:
            continue
        k = s.rng.uniform(0.45, 0.8)
        s.rock(x, SAND + 0.02, z, (k * 1.1, k * 0.62, k), ("stone_grey", "rock_grey", "stone_white")[i % 3], 6, 4, 0.1)
    s.box(160, 0.03, 0, 8.4, 0.05, 9.4, "tile_pool", 0, skip="-y")
    # le lastre dal pontile alla casa e dalla casa alla laguna
    for x, z, k in ((124.8, 0.3, 0.62), (126.3, -0.4, 0.7), (127.9, 0.35, 0.64), (129.5, -0.2, 0.7), (150.0, 0.3, 0.62), (151.6, -0.35, 0.7), (153.2, 0.25, 0.62)):
        s.lathe([(k, 0), (k * 0.94, 0.05)], x, SAND, z, "stone_grey", 7, squash=0.85, ry=x * 50)
    # le palme, sulle collisioni della scena
    trunks = [(127.5, 7.5, 8.6, (-1.0, 1.6)), (128.5, -8.5, 9.4, (-1.4, -1.0)), (152.5, 9.5, 8.8, (0.6, 1.4)), (153.5, -9, 9.6, (0.4, -1.6)), (166, 14.5, 9.2, (1.2, 1.2)), (168, -6.5, 8.0, (1.8, -0.8)),
              (158, 13, 8.2, (-0.8, 1.5)), (160, -13.5, 9.0, (0.9, -1.4)), (146, -15.5, 9.8, (-0.6, -1.5)), (138, 15.5, 9.4, (-0.5, 1.6)), (171, -10.5, 8.8, (1.6, -1.0))]
    for x, z, h, lean in trunks:
        s.palm(x, SAND - 0.15, z, h, lean, leaves=7, size=3.6, leaf="palm_green", leaf2="plastic_leaf", r=0.21)
    # sdraio, ombrelloni di paglia e un falò
    for x, z, ry, mat in ((155.0, 6.9, 200, "fabric_tomato"), (157.2, 7.5, 185, "fabric_teal"), (163.4, 7.4, 172, "fabric_mustard"), (156.4, -7.3, -8, "fabric_teal"), (163.0, -7.4, 6, "fabric_tomato")):
        with s.at(x, SAND, z, ry=ry):
            for dx in (-0.36, 0.36):
                s.box(dx, 0.3, 0.05, 0.1, 0.1, 2.0, CANE, 0.03)
                for dz in (-0.75, 0.8):
                    s.box(dx, 0.13, dz, 0.1, 0.27, 0.1, CANE, 0.02, skip="-y")
            s.box(0, 0.42, -0.3, 0.78, 0.15, 1.3, mat, 0.06)
            s.box(0, 0.66, 0.72, 0.78, 0.15, 0.95, mat, 0.06, rx=-38)
    for x, z in ((165.6, 6.9), (154.0, -5.8)):
        bamboo(s, (x, SAND, z), (x, SAND + 2.7, z), 0.08, n=6)
        thatch(s, x, z, 3.4, 3.4, SAND + 2.15, 0.95, 0.12, 3, 14, lip=0.22)
    with s.at(170.5, SAND - 0.05, 3.0):
        for i in range(7):
            a = 2 * math.pi * i / 7
            s.rock(math.cos(a) * 0.75, 0.05, math.sin(a) * 0.75, (0.26, 0.2, 0.26), "stone_grey", 6, 4, 0.1)
        for i in range(4):
            a = math.pi * i / 4
            s.rod((math.cos(a) * 0.55, 0.05, math.sin(a) * 0.55), (-math.cos(a) * 0.12, 0.62, -math.sin(a) * 0.12), 0.08, WOOD, 5)
        s.lathe([(0.24, 0.2), (0.36, 0.5), (0.18, 1.0), (0, 1.45)], 0, 0, 0, "plastic_orange", 7, smooth=70)
        s.lathe([(0.16, 0.3), (0.24, 0.6), (0.1, 1.15), (0, 1.65)], 0.06, 0, 0.04, "emissive_warm", 6, smooth=70)
    for x, z, ry, mat, band in ((149.6, 10.6, 30, RED, "paper_cream"), (150.5, 11.0, 15, "plastic_cyan", "plastic_glossy_yellow"), (151.4, 11.2, -5, "plastic_glossy_yellow", RED)):
        with s.at(x, SAND - 0.3, z, ry=ry):
            surfboard(s, 0, 0, 0, 2.5, mat, band, 6)
    # le macchie di verde e i fiori
    for x, z, r in ((131.4, 9.0, 1.0), (149.5, -9.6, 1.0), (141.5, 9.4, 1.1), (137.4, -9.6, 1.1), (145.2, -10.2, 0.9), (131.0, -10.2, 0.9), (147.4, 9.6, 0.8), (173.0, -4.0, 0.9), (174.2, 9.4, 0.9)):
        s.bush(x, SAND - 0.1, z, r, "palm_green", "plastic_pink" if z > 0 else "plastic_glossy_yellow")
        for i in range(4):
            a = i * 1.571 + x
            s.frond((x, SAND + 0.5, z), a, 1.5 * r, 1.0 * r, "plastic_leaf", 0.42, 4)
    for x, z, k in ((122.6, 10.5, 1.0), (124.4, -12.6, 1.3), (176.5, -13, 1.4), (178.4, 4.5, 1.0), (152, 20.4, 1.2), (140, -20.6, 1.3), (166, 20.0, 0.9)):
        s.rock(x, 0.5, z, (k, k * 0.75, k), "rock_grey", 7, 5, 0.15)
    # le maschere di guardia accanto alla casa
    for z in (-6.2, 6.6):
        with s.at(130.4, SAND - 0.1, 0):
            gates.tiki(s, z, 2.0, 0.72)
    # la papera gonfiabile e la palla sulle carte
    s.donut(158.2, 1.12, -2.5, 0.6, 0.2, ("plastic_pink", "plastic_white"))
    s.ball(162.0, 1.3, 2.4, 0.34, "plastic_cyan", 10, 7)
    return s


def far():
    """Il vulcano, le isolette e la costa dietro la città."""
    s = Sculpt(6)
    s.plain("hill_jungle", y=-0.5)
    vx, vz = 330.0, -34.0
    n = 16
    ridge = [s.rng.uniform(0.9, 1.12) if i % 2 == 0 else s.rng.uniform(0.72, 0.86) for i in range(n)]

    def ring(r, y, k=1.0, wobble=0.0):
        return [(vx + math.cos(2 * math.pi * i / n) * r * (1 + (ridge[i] - 1) * k), y + (wobble if i % 2 else -wobble), vz - math.sin(2 * math.pi * i / n) * r * (1 + (ridge[i] - 1) * k)) for i in range(n)]

    s.sheet([ring(108, -1), ring(78, 14), ring(54, 32, 1, 3)], "hill_jungle", smooth=18, closed=True)
    s.sheet([ring(54, 32, 1, 3), ring(34, 54, 0.9), ring(23, 72, 0.6), ring(20, 74, 0.5)], "rock_volcano", smooth=18, closed=True)
    s.sheet([ring(20, 74, 0.5), ring(15, 66, 0.4)], "plastic_orange", smooth=18, closed=True)
    s.add(ring(15.2, 67, 0.4), [list(range(n))], "emissive_warm")
    for a, w in ((2.5, 5.0), (3.6, 4.0)):  # due colate
        pts = [(24, 72), (35, 54), (50, 35), (62, 25)]
        rows = []
        for i, (r, y) in enumerate(pts):
            half = w * (0.5 + 0.12 * i) / r
            rows.append([(vx + math.cos(a + k * half) * (r * 1.08 + 0.8), y + 1.4, vz - math.sin(a + k * half) * (r * 1.08 + 0.8)) for k in (-1, 0, 1)])
        s.sheet(rows, "plastic_orange", smooth=60)
    for i, (dx, dy, dz, r) in enumerate(((0, 82, 0, 11), (7, 92, -3, 13), (15, 104, -8, 15), (26, 116, -14, 17), (1, 88, 6, 9))):
        s.ball(vx + dx, dy, vz + dz, (r, r * 0.75, r), "plaster_white", 10, 7, lumpy=0.05)
    for x, z, rx, h, rz in ((235, 62, 26, 15, 20), (250, -92, 30, 18, 24), (420, 110, 70, 34, 60), (300, 170, 60, 26, 46), (205, -52, 11, 5, 9),
                            (-110, -80, 70, 28, 90), (-150, 50, 60, 36, 110), (-80, 160, 70, 24, 60), (30, 231, 102, 34, 60), (30, -200, 90, 28, 60)):
        s.dome(x, z, rx * 1.35, h * 0.16, rz * 1.35, "sand_light", 14) if x > 180 else None
        s.dome(x, z, rx, h, rz, "hill_jungle", 14)
    for x, y, z in ((228, 9, 50), (240, 12, 56), (226, 7, 70), (243, 13, -84), (258, 14, -96), (238, 10, -98), (203, 3.8, -50), (209, 3.4, -55), (201, 3.0, -57)):
        s.palm(x, y - 1, z, 9, (1.5, 0.8), leaves=6, size=4.6, r=0.3)
    return s


if __name__ == "__main__":
    kit.export("island_goal", {"House": house(), "Pier": pier(), "Garden": garden(), "Far": far()}, BUDGET)
