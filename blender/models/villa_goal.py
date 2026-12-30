"""La villa sulla collinetta, l'obiettivo della cittadina di provincia (SPEC §2.1, #146): casa, atrio,
giardino con la piscina, siepi, vialetto e le colline dietro. Le coordinate sono quelle di
`scenes/city/visual/villa_hill.tscn`: le collisioni restano nella scena, qui c'è solo quello che si vede.
Lancio: blender -b -P blender/models/villa_goal.py
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import goal_kit as kit  # noqa: E402
from goal_kit import Sculpt  # noqa: E402

BUDGET = 40000
WALL, TRIM, ROOF, GREEN, GOLD = "plaster_villa", "paint_cream", "roof_terracotta", "plastic_leaf", "metal_gold"
STONE, WOOD, WARM, PANE = "stone_white", "wood_walnut", "window_warm", "window_pane"
GROUND = 8.0  # il pianoro

# La mezzeria del vialetto (la curva `Driveway` della scena).
DRIVEWAY = [(110.00, 0.01, 0.00), (111.00, 0.02, -0.06), (111.99, 0.15, 0.05), (112.82, 0.38, 0.59), (113.35, 0.64, 1.42), (113.70, 0.89, 2.36),
            (113.99, 1.15, 3.32), (114.27, 1.40, 4.28), (114.56, 1.66, 5.23), (114.90, 1.92, 6.17), (115.39, 2.18, 7.04), (116.31, 2.41, 7.14),
            (117.07, 2.67, 6.50), (117.69, 2.93, 5.71), (118.23, 3.19, 4.87), (118.73, 3.44, 4.00), (119.18, 3.70, 3.11), (119.53, 3.95, 2.18),
            (119.82, 4.21, 1.22), (120.08, 4.46, 0.25), (120.33, 4.72, -0.71), (120.60, 4.97, -1.68), (120.90, 5.23, -2.63), (121.27, 5.48, -3.56),
            (121.77, 5.74, -4.42), (122.38, 6.00, -5.21), (123.09, 6.25, -5.92), (123.92, 6.51, -6.47), (124.89, 6.76, -6.67), (125.74, 7.01, -6.19),
            (126.30, 7.27, -5.37), (126.77, 7.52, -4.49), (127.21, 7.77, -3.59), (127.67, 7.96, -2.70), (128.20, 8.00, -1.85), (128.90, 8.00, -1.15),
            (129.74, 8.00, -0.60), (130.66, 8.00, -0.21), (131.64, 8.00, -0.02)]
# Il pilastrino nella punta del primo tornante; la sua collisione è `Limits/Turn` nella scena.
TURN = (116.2, 5.35)
# Il profilo della collina lontano dal vialetto: x → quota.
SLOPE = [(111, 0.01), (113, 0.29), (115, 1.09), (117, 2.34), (119, 3.81), (121, 5.31), (123, 6.63), (125, 7.56), (127, 7.95), (129, 8.0)]


def hill(x):
    for (x0, y0), (x1, y1) in zip(SLOPE, SLOPE[1:]):
        if x <= x1:
            return y0 + (y1 - y0) * max(0.0, (x - x0) / (x1 - x0))
    return GROUND


def flower_box(s, x, y, w, flower="plastic_red"):
    s.box(x, y, 0.27, w, 0.22, 0.3, "plastic_terracotta", 0.03, skip="-z")
    for i in range(4):
        s.ball(x - w / 2 + w * (i + 0.5) / 4, y + 0.17, 0.28, (w * 0.15, 0.14, 0.15), GREEN if i % 2 else flower, 6, 4)


def quoins(s, x, z, y0, y1, side_x, side_z):
    """I cantonali: conci alternati lungo uno spigolo della casa."""
    count = round((y1 - y0) / 0.62)
    step = (y1 - y0) / count
    for i in range(count):
        long_x = i % 2 == 0
        sx, sz = (0.78, 0.5) if long_x else (0.5, 0.78)
        s.box(x - side_x * (sx / 2 - 0.08), y0 + step * (i + 0.5), z - side_z * (sz / 2 - 0.08), sx, step - 0.05, sz, TRIM, 0.04, skip="-y +y")


def house():
    s = Sculpt(3)
    # i muri, sugli stessi volumi delle collisioni
    for side in (-1, 1):
        s.box(140, 11.5, side * 4.1, 16, 7, 3.8, WALL, 0, skip="-y +y")
    s.box(140, 13.1, 0, 16, 3.8, 4.4, WALL, 0, skip="+y")
    s.box(132.2, 9.65, -1.6, 0.4, 3.3, 1.2, WALL, 0)
    s.box(132.2, 9.65, 1.6, 0.4, 3.3, 1.2, WALL, 0)
    s.box(147.8, 9.65, -1.8, 0.4, 3.3, 0.8, WALL, 0)
    s.box(147.8, 9.65, 1.8, 0.4, 3.3, 0.8, WALL, 0)
    s.box(132.2, 11.05, 0, 0.4, 0.5, 2.1, WALL, 0)
    s.box(147.8, 11.05, 0, 0.4, 0.5, 2.9, WALL, 0)
    # zoccolo di pietra, marcapiano e cornicione
    for y, h, out, mat in ((8.28, 0.56, 0.1, STONE), (11.72, 0.24, 0.12, TRIM), (14.86, 0.36, 0.22, TRIM)):
        gap_front, gap_back = (1.0, 1.4) if y < 9 else (0, 0)
        for side in (-1, 1):
            s.box(140, y, side * (6 + out / 2), 16 + out * 2, h, out, mat, 0.03, skip="-y" if y < 9 else "")
            for x, gap in ((132 - out / 2, gap_front), (148 + out / 2, gap_back)):
                if gap or side > 0:
                    z0, z1 = (gap, 6 + out) if gap else (-6 - out, 6 + out)
                    s.box(x, y, side * (z0 + z1) / 2, out, h, z1 - z0, mat, 0.03)
    for x, sx in ((132, -1), (148, 1)):
        for sz in (-1, 1):
            quoins(s, x, sz * 6, 8.58, 14.68, sx, sz)
    # tetto, frontone, abbaini e comignoli
    s.hip_roof(140, 15.05, 0, 16, 12, 3.5, ROOF, over=0.8, courses=7, cap_r=0.16)
    s.gable_roof(134.2, 15.0, 0, 5.4, 7.4, 2.15, ROOF, over=0.42, courses=5, cap_r=0.14)
    with s.at(131.17, 15.95, 0, ry=-90):
        s.lathe([(0.66, 0), (0.66, 0.1), (0.5, 0.16)], 0, 0, 0, TRIM, 14, rx=90)
        s.prism(kit.star(0.44), 0.12, 0.24, GOLD, bevel=0.03)
    for x, z, h in ((144.6, 3.6, 2.7), (145.4, -3.4, 2.4)):
        s.slab(x, 15.9, z, 0.95, h, 0.95, "plaster_warm", 0.05)
        s.slab(x, 15.9 + h, z, 1.25, 0.2, 1.25, TRIM, 0.05)
        for dz in (-0.24, 0.24):
            s.lathe([(0.17, 0), (0.2, 0.4), (0.15, 0.5)], x, 16.1 + h, z + dz, "plastic_terracotta", 8)
    # il belvedere, che si vede da tutta la strada
    tx, tz = 140.6, -1.4
    s.slab(tx, 15.4, tz, 4.0, 3.1, 4.0, WALL, 0.05)
    s.slab(tx, 18.42, tz, 4.45, 0.26, 4.45, TRIM, 0.06)
    for sx in (-1, 1):
        for sz in (-1, 1):
            s.slab(tx + sx * 1.66, 18.6, tz + sz * 1.66, 0.62, 2.35, 0.62, WALL, 0.05, skip="-y +y")
    for ry in (0, 90, 180, 270):
        with s.at(tx, 0, tz, ry=ry):
            s.box(0, 19.0, 1.86, 2.8, 0.75, 0.2, TRIM, 0.04)
            outline = [(-1.4, 20.95), (-1.4, 20.1)] + [(math.cos(math.pi - math.pi * i / 6) * 1.34, 20.0 + math.sin(math.pi * i / 6) * 0.62) for i in range(7)] + [(1.4, 20.1), (1.4, 20.95)]
            s.prism(outline, 1.55, 1.95, WALL)
            s.lathe([(0.52, 0), (0.52, 0.1), (0.4, 0.14)], 0, 17.0, 2.0, TRIM, 12, rx=90)
            s.lathe([(0.38, 0), (0.38, 0.03)], 0, 17.0, 2.13, WARM, 12, rx=90)
    s.box(tx, 18.7, tz, 3.4, 0.05, 3.4, "wood_light", 0)
    s.slab(tx, 20.95, tz, 4.4, 0.24, 4.4, TRIM, 0.06)
    s.hip_roof(tx, 21.25, tz, 4, 4, 1.75, ROOF, ridge=0.02, over=0.5, courses=4, cap_r=0.12)
    s.flag(tx, 22.8, tz, 2.9, 2.4, "paint_tomato", ry=118, r=0.06)
    # facciata sulla strada: porta, portico, finestre
    with s.at(132, GROUND, 0, ry=-90):
        door = kit.arch(2.06, 2.72)
        s.ring(kit.arch(2.9, 3.05), door, 0.0, 0.22, TRIM, 0.04, back=True)
        # Il vano nel muro è squadrato (2 × 2,8 m): sopra l'arco lo chiude un timpano, dietro ai cardini.
        (x0, y0), (x1, y1) = door[2:4]
        side_y = y0 + (y1 - y0) * (x0 - 1.0) / (x0 - x1)
        s.prism([(1.0, 2.8), (-1.0, 2.8), (-1.0, side_y)] + door[3:-1][::-1] + [(1.0, side_y)], -0.16, -0.07, WALL)
        for side in (-1, 1):  # le ante aperte verso il portico
            with s.at(side * 1.0, 0, -0.06, ry=side * 82):
                s.box(-side * 0.5, 1.32, 0, 0.98, 2.6, 0.09, WOOD, 0.025)
                for y in (0.75, 1.95):
                    s.box(-side * 0.5, y, side * 0.05, 0.66, 0.8, 0.07, "wood_light", 0.03)
                s.ball(-side * 0.86, 1.3, side * 0.12, 0.08, GOLD, 8, 5)
        for x in (-4.55, 4.55):
            s.window(x, 1.0, 1.25, 1.75, TRIM, WARM, GREEN, bars=(1, 2), head=True)
            flower_box(s, x, 0.84, 1.5)
            s.window(x, 4.55, 1.15, 1.6, TRIM, WARM if x < 0 else PANE, GREEN, bars=(1, 1), head=True)
        for x in (-1.95, 1.95):  # le lanterne ai lati della porta
            s.box(x, 2.35, 0.12, 0.16, 0.34, 0.2, "paint_night", 0.03)
            s.lathe([(0.1, 0), (0.17, 0.08), (0.2, 0.42), (0, 0.6)], x, 2.0, 0.34, "emissive_warm", 6)
            s.lathe([(0.25, 0), (0.05, 0.2), (0, 0.26)], x, 2.42, 0.34, "paint_night", 6)
        # la tettoia del portico coi vasi
        s.box(0, 3.32, 1.15, 6.6, 0.3, 2.5, TRIM, 0.06)
        s.box(0, 3.56, 1.2, 6.95, 0.16, 2.75, STONE, 0.05)
        for x in (-3.0, 3.0):
            s.lathe([(0.12, 0), (0.24, 0.05), (0.34, 0.3), (0.4, 0.36)], x, 3.64, 2.1, "plastic_terracotta", 9)
            s.ball(x, 4.16, 2.1, (0.36, 0.3, 0.36), GREEN, 8, 5, lumpy=0.06)
        # gradino largo davanti alla porta
        s.slab(0, -0.12, 1.25, 6.4, 0.18, 2.9, STONE, 0.05, skip="-y")
    for z in (-2.6, 2.6):  # le colonne
        s.slab(130.3, GROUND, z, 0.72, 0.24, 0.72, STONE, 0.05, skip="-y")
        s.lathe([(0.31, 0.24), (0.31, 0.34), (0.25, 0.4), (0.24, 1.3), (0.2, 2.72), (0.29, 2.8), (0.29, 2.9)], 130.3, GROUND, z, "creature_marble", 12)
        s.slab(130.3, 10.9, z, 0.66, 0.28, 0.66, STONE, 0.04, skip="+y")
    s.sale_sign(131.85, 13.2, 0, 6.6, 1.7)
    # i fianchi
    for ry, z in ((0, 6), (180, -6)):
        with s.at(140, GROUND, z, ry=ry):
            for i, x in enumerate((-5.6, 0, 5.6)):
                s.window(x, 1.05, 1.2, 1.7, TRIM, WARM if i == 1 else PANE, GREEN, bars=(1, 1), head=True)
                s.window(x, 4.5, 1.15, 1.6, TRIM, WARM if (i + (ry > 0)) % 2 else PANE, GREEN, bars=(1, 1), head=True)
                if i != 1:
                    flower_box(s, x, 0.88, 1.45, "plastic_pink")
    # il retro sul giardino: portafinestra, porte ad arco e pergola
    with s.at(148, GROUND, 0, ry=90):
        s.ring(kit.rect(3.4, 3.05), kit.rect(2.8, 2.8), 0.0, 0.2, TRIM, 0.04)
        for x in (-4.2, 4.2):
            s.window(x, 0.16, 1.7, 2.6, TRIM, WARM, None, sill=False, round_top=True, bars=(1, 2))
            s.window(x, 4.5, 1.2, 1.6, TRIM, PANE, GREEN, bars=(1, 1), head=True)
        s.window(0, 4.35, 2.2, 1.75, TRIM, WARM, GREEN, bars=(3, 1), head=True)
        for x in (-5.2, -2.6, 2.6, 5.2):
            s.box(x, 3.2, 0.12, 0.3, 0.9, 0.24, WOOD, 0.03)
            s.rod((x, 2.85, 0.15), (x, 3.42, 1.35), 0.09, WOOD, 6)
        for z in (0.9, 2.05):
            s.box(0, 3.48, z, 11.6, 0.2, 0.2, WOOD, 0.03)
        for i in range(9):
            s.box(-5.2 + i * 1.3, 3.66, 1.2, 0.15, 0.17, 2.6, "wood_light", 0.03)
        for i in range(10):
            s.ball(-5.3 + i * 1.18, 3.84 + 0.06 * (i % 3), 0.75 + 0.8 * (i % 2), (0.62, 0.26, 0.5), GREEN if i % 3 else "palm_green", 7, 4, lumpy=0.08)
        for i in range(7):
            s.lathe([(0, 0), (0.13, 0.12), (0.16, 0.32), (0.05, 0.42)], -4.8 + i * 1.6, 3.12, 1.0 + 0.7 * (i % 2), "plastic_purple", 6)
    return s


def hall():
    s = Sculpt(5)
    s.box(140, GROUND + 0.01, 0, 15.9, 0.03, 4.4, "floor_villa", 0, skip="-y")
    s.box(140, GROUND + 0.035, 0, 15.4, 0.03, 1.7, "metal_gold", 0, skip="-y")
    s.box(140, GROUND + 0.045, 0, 15.4, 0.03, 1.46, "fabric_burgundy", 0, skip="-y")
    s.box(140, 11.17, 0, 15.2, 0.06, 4.4, "plaster_ceiling", 0, skip="+y")
    for side in (-1, 1):
        with s.at(140, GROUND, side * 2.2, ry=0 if side < 0 else 180):
            s.box(0, 2.0, 0.02, 15.2, 2.4, 0.04, "fabric_petrol", 0, skip="-z")
            s.box(0, 0.45, 0.04, 15.2, 0.9, 0.07, TRIM, 0.02, skip="-z -y")
            s.box(0, 0.93, 0.05, 15.2, 0.1, 0.12, TRIM, 0.03, skip="-z")
            s.box(0, 3.06, 0.08, 15.2, 0.24, 0.17, TRIM, 0.05, skip="-z +y")
            for x in (-7.2, -2.5, 2.5, 7.2):
                s.box(x, 1.55, 0.07, 0.42, 2.9, 0.14, TRIM, 0.03, skip="-z -y +y")
                s.box(x, 2.8, 0.1, 0.56, 0.2, 0.2, GOLD, 0.03, skip="-z")
            # le carte più belle, in cornice
            for i, (x, mat, mark) in enumerate(((-4.85, "plastic_blue", 0.34), (0, "plastic_red", 0.44), (4.85, "plastic_purple", 0.34))):
                w, h = (1.2, 1.56) if x == 0 else (0.98, 1.3)
                s.ring(kit.rect(w + 0.26, h + 0.26, x, 1.92 - h / 2 - 0.13), kit.rect(w, h, x, 1.92 - h / 2), 0.02, 0.14, GOLD, 0.03)
                s.box(x, 1.92, 0.07, w, h, 0.02, "paper_cream", 0, skip="-z")
                s.box(x, 1.92, 0.08, w - 0.16, h - 0.16, 0.03, mat, 0, skip="-z")
                with s.at(x, 1.92, 0.1):
                    s.prism(kit.star(mark), 0, 0.03, "plastic_glossy_yellow", caps="b")
    # il lampadario, attorno alla luce della scena
    s.rod((140, 11.15, 0), (140, 10.62, 0), 0.03, GOLD, 6)
    s.lathe([(0.02, -0.3), (0.12, -0.2), (0.06, 0), (0.16, 0.12), (0.03, 0.3)], 140, 10.55, 0, GOLD, 8)
    for i in range(6):
        a = i * math.pi / 3
        x, z = 140 + math.cos(a) * 0.72, math.sin(a) * 0.72
        s.tube([(140, 10.5, 0), (140 + math.cos(a) * 0.4, 10.38, math.sin(a) * 0.4), (x, 10.5, z)], 0.025, GOLD, 5)
        s.lathe([(0.1, 0), (0.06, 0.04)], x, 10.5, z, GOLD, 7)
        s.lathe([(0.05, 0), (0.075, 0.09), (0, 0.24)], x, 10.54, z, "emissive_warm", 7)
    return s


def pine_and_topiary(s):
    for x, z, h in ((128, -15, 8.4), (136, -14, 7.2), (138, 16, 8.6), (150, -12, 7.0), (150, 12, 7.4)):
        s.umbrella_pine(x, GROUND, z, h, "plastic_leaf", "palm_green")
    # le siepi scolpite coi semi delle carte
    shapes = {"heart": [(0, -0.95), (0.62, -0.32), (0.95, 0.2), (0.86, 0.62), (0.5, 0.82), (0.16, 0.7), (0, 0.42), (-0.16, 0.7), (-0.5, 0.82), (-0.86, 0.62), (-0.95, 0.2), (-0.62, -0.32)],
              "diamond": [(0, -1.05), (0.4, -0.45), (0.8, 0), (0.4, 0.45), (0, 1.05), (-0.4, 0.45), (-0.8, 0), (-0.4, -0.45)],
              "spade": [(0, 1.0), (-0.42, 0.45), (-0.86, 0.02), (-0.84, -0.4), (-0.5, -0.6), (-0.12, -0.42), (-0.3, -0.95), (0.3, -0.95), (0.12, -0.42), (0.5, -0.6), (0.84, -0.4), (0.86, 0.02), (0.42, 0.45)],
              "star": kit.star(1.1, inner=0.5)}
    for x, z, kind in ((158, -13, "heart"), (167, -11, "spade"), (159, 13.5, "diamond"), (168, 11, "star")):
        s.lathe([(0.5, 0), (0.62, 0.5), (0.7, 0.56), (0.7, 0.68), (0.56, 0.68)], x, GROUND, z, "plastic_terracotta", 10)
        s.lathe([(0.56, 0.6), (0, 0.66)], x, GROUND, z, WOOD, 10)
        s.rod((x, GROUND + 0.6, z), (x, GROUND + 1.6, z), 0.09, WOOD, 6)
        with s.at(x, GROUND + 2.3, z, ry=math.degrees(math.atan2(160 - x, -z)), scale=0.95):
            s.prism(shapes[kind], -0.3, 0.3, "plastic_leaf", bevel=0.16, smooth=70)


def garden():
    s = Sculpt(7)
    y = GROUND
    # il lastricato attorno alla casa e alla piscina
    s.box(151.8, y + 0.015, 0, 7.6, 0.05, 11.6, "paving_villa", 0.02, skip="-y")
    s.box(160, y + 0.015, 5.9, 11.0, 0.05, 1.9, "paving_villa", 0.02, skip="-y")
    s.box(160, y + 0.015, -5.9, 11.0, 0.05, 1.9, "paving_villa", 0.02, skip="-y")
    s.box(165.7, y + 0.015, 0, 2.6, 0.05, 13.6, "paving_villa", 0.02, skip="-y")
    # la vasca: piastrelle e bordo di pietra tonda
    for x, sx, z, sz in ((156.04, 0.12, 0, 8.8), (163.96, 0.12, 0, 8.8), (160, 7.8, -4.46, 0.12), (160, 7.8, 4.46, 0.12)):
        s.box(x, y - 0.24, z, sx, 0.5, sz, "tile_pool", 0)
    s.box(160, y - 0.45, 0, 7.9, 0.06, 8.9, "tile_pool", 0, skip="-y")
    for x in (155.8, 164.2):
        for i in range(6):
            s.box(x, y - 0.02, -4.17 + i * 1.667, 0.72, 0.26, 1.63, STONE, 0.07, skip="-y")
    for z in (-4.7, 4.7):
        for i in range(5):
            s.box(156.9 + i * 1.55, y - 0.02, z, 1.51, 0.26, 0.72, STONE, 0.07, skip="-y")
    for i in range(2):
        s.box(156.35 + i * 0.45, y - 0.2 - i * 0.16, 3.9, 0.5, 0.3, 1.2, STONE, 0.05)
    # il trampolino e la scaletta
    s.box(165.6, y + 0.35, -1.7, 1.1, 0.7, 0.85, "paint_tomato", 0.06, skip="-y")
    s.box(164.6, y + 0.75, -1.7, 3.0, 0.1, 0.62, "plastic_white", 0.04)
    for z in (1.7, 2.35):
        s.tube([(163.75, y - 0.35, z), (163.75, y + 0.6, z), (163.95, y + 0.86, z), (164.35, y + 0.86, z), (164.55, y + 0.6, z), (164.55, y + 0.05, z)], 0.045, "metal_steel", 6)
    # lettini, ombrelloni e giochi
    for x, z, ry, mat in ((158.2, 6.5, 8, "fabric_tomato"), (162.2, 6.6, -6, "fabric_sky"), (158.0, -6.5, 172, "fabric_mustard"), (162.0, -6.6, 186, "fabric_tomato")):
        with s.at(x, y + 0.03, z, ry=ry):
            for dx in (-0.36, 0.36):
                s.box(dx, 0.3, 0.05, 0.1, 0.1, 2.0, "wood_light", 0.03)
                for dz in (-0.75, 0.8):
                    s.box(dx, 0.13, dz, 0.1, 0.27, 0.1, "wood_light", 0.02, skip="-y")
            s.box(0, 0.42, -0.3, 0.78, 0.15, 1.3, mat, 0.06)
            s.box(0, 0.66, 0.72, 0.78, 0.15, 0.95, mat, 0.06, rx=-38)
            s.box(0, 0.92, 0.88, 0.5, 0.14, 0.26, "fabric_cream", 0.06, rx=-38)
    for x, z, mats in ((165.9, 6.6, ("fabric_tomato", "fabric_cream")), (154.4, -7.4, ("fabric_petrol", "fabric_cream"))):
        s.lathe([(0.4, 0), (0.36, 0.14), (0.08, 0.2)], x, y, z, STONE, 10)
        s.rod((x, y + 0.1, z), (x, y + 2.75, z), 0.05, "wood_light", 6)
        s.parasol(x, y + 2.1, z, 1.75, 0.75, mats)
    s.lathe([(0.45, 0.62), (0.45, 0.7)], 165.9, y, 6.6, "wood_light", 12)
    # la papera e la ciambella, posate sulle carte
    with s.at(158.6, y + 0.12, -2.9, ry=35):
        s.ball(0, 0.18, 0, (0.62, 0.36, 0.46), "plastic_glossy_yellow", 10, 6)
        s.ball(0.42, 0.68, 0, 0.3, "plastic_glossy_yellow", 9, 6)
        s.ball(0.72, 0.64, 0, (0.18, 0.07, 0.15), "plastic_orange", 7, 4)
        s.ball(-0.6, 0.42, 0, (0.22, 0.14, 0.18), "plastic_glossy_yellow", 7, 4)
        for dz in (-0.16, 0.16):
            s.ball(0.6, 0.78, dz, 0.055, "paint_night", 6, 4)
    s.donut(162.2, y + 0.2, 2.9, 0.55, 0.2, ("plastic_red", "plastic_white"))
    pine_and_topiary(s)
    # le aiuole lungo la casa e il giardino
    for x, z in ((149.4, -7.2), (149.4, 7.2), (133.5, 7.2), (137.0, 7.3), (143.0, 7.3), (133.5, -7.2), (137.0, -7.3), (143.0, -7.3), (130.2, 5.2), (130.2, -5.4)):
        s.bush(x, y - 0.05, z, 0.85, GREEN, "plastic_pink" if z > 0 else "plastic_glossy_yellow")
    # i cipressi: filari davanti alla siepe e sul pendio
    for i in range(7):
        for z in (-20.4, 20.4):
            s.cypress(135.5 + i * 5.4 + (0.7 if z > 0 else 0), y, z, 6.6 + (i * 37 % 5) * 0.35)
    for z in (-15.5, -9.5, -4, 4, 9.5, 15.5):
        s.cypress(170.3, y, z, 5.2)
    for x, z, h in ((124.5, -13.2, 6.0), (121.5, -15.5, 5.4), (118.4, -17.8, 5.0), (124.5, 14.0, 6.0), (121.5, 16.2, 5.4), (118.4, 18.2, 5.0)):
        s.cypress(x, hill(x) - 0.15, z, h)
    for x, z, r, flower in ((116.4, -9.5, 0.9, "plastic_pink"), (119.8, -10.6, 1.0, "plastic_glossy_yellow"), (117.0, 10.6, 0.9, "plastic_glossy_yellow"), (120.4, 11.0, 1.0, "plastic_pink"),
                            (125.8, 7.0, 0.9, "plastic_pink"), (125.2, 3.6, 0.8, "plastic_glossy_yellow")):
        s.bush(x, hill(x) - 0.12, z, r, GREEN, flower)
    for x, z, k in ((114.6, -7.8, 0.7), (122.8, 8.4, 0.8), (113.9, 9.2, 0.6), (120.9, -8.0, 0.55), (123.6, 0.4, 0.5)):
        s.rock(x, hill(x) + 0.05, z, k, "stone_grey")
    return s


def hedges():
    """Le siepi del confine: una sola striscia dal dorso tondo che segue il pendio."""
    s = Sculpt(9)

    def strip(points, w=1.3):
        rows = []
        for (x, z, low, high), (dx, dz) in points:
            half = w / 2
            shape = [(-half, low), (-half, high - 0.42), (-half * 0.8, high - 0.12), (-half * 0.35, high), (half * 0.35, high), (half * 0.8, high - 0.12), (half, high - 0.42), (half, low)]
            rows.append([(x + dx * u, v, z + dz * u) for u, v in shape])
        s.sheet(rows, "plastic_leaf", smooth=60)
        s.add(rows[0], [list(range(8))[::-1]], "plastic_leaf")
        s.add(rows[-1], [list(range(8))], "plastic_leaf")

    for side in (-1, 1):
        xs = [110, 112, 114, 116, 118, 120, 122, 124, 126, 129, 134, 172.6]
        path = [(x, 22.0 * side, hill(x) - 0.4, hill(x) + (2.5 if x < 131 else 2.7)) for x in xs]
        strip([(p, (0, -1)) for p in path])
        for x in (110, 131):
            s.slab(x, hill(x) - 0.3, 22 * side, 1.5, 3.2, 1.5, STONE, 0.08, skip="-y")
            s.slab(x, hill(x) + 2.9, 22 * side, 1.8, 0.24, 1.8, TRIM, 0.07)
            s.ball(x, hill(x) + 3.55, 22 * side, 0.5, STONE, 10, 6)
    strip([((172.0, z, 7.6, 10.7), (1, 0)) for z in (-22.5, 22.5)])
    return s


def driveway():
    """Il vialetto lastricato, coi cordoli di pietra che lo accompagnano nelle curve."""
    s = Sculpt(11)

    def beside(i, off, up):
        p = DRIVEWAY[i]
        a, b = DRIVEWAY[max(i - 1, 0)], DRIVEWAY[min(i + 1, len(DRIVEWAY) - 1)]
        dx, dz = b[0] - a[0], b[2] - a[2]
        k = math.hypot(dx, dz)
        return (p[0] - dz / k * off, p[1] + up, p[2] + dx / k * off)

    def folded(i, side):
        """All'interno del tornante il cordolo si ripiegherebbe su se stesso: lì finirebbe sul lastricato."""
        x, _, z = beside(i, side * 1.68, 0)
        for (ax, _, az), (bx, _, bz) in zip(DRIVEWAY, DRIVEWAY[1:]):
            dx, dz = bx - ax, bz - az
            t = max(0.0, min(1.0, ((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz)))
            if math.hypot(x - ax - dx * t, z - az - dz * t) < 1.55:
                return True
        return False

    n = len(DRIVEWAY)
    s.sheet([[beside(i, off, up) for off, up in ((-1.34, 0.12), (0, 0.13), (1.34, 0.12))] for i in range(n)], "paving_villa")
    for side in (-1, 1):
        shape = [(1.68, -0.3), (1.66, 0.17), (1.58, 0.25), (1.4, 0.25), (1.31, 0.18), (1.3, -0.1)]
        start, stop = 3 if side < 0 else 5, n - 3  # prima si aprono le ante del cancello
        def row(i, to=None, lift=0.0):
            dx, dz = (0, 0) if to is None else (to[0] - beside(i, side * 1.49, 0)[0], to[1] - beside(i, side * 1.49, 0)[2])
            points = [beside(i, side * off, up) for off, up in (shape[::-1] if side > 0 else shape)]
            return [(x + dx, y + lift, z + dz) for x, y, z in points]

        inside = [i for i in range(start, stop) if folded(i, side) and 5 < i < 17]
        if inside:  # i due bracci del tornante entrano nel pilastrino, sopra l'erba
            s.sheet([row(i) for i in range(start, inside[0] - 1)] + [row(inside[0] - 1, None, 0.35), row(inside[0] - 1, TURN, 0.9)], STONE, smooth=50)
            s.sheet([row(inside[-1] + 1, TURN)] + [row(i) for i in range(inside[-1] + 1, stop)], STONE, smooth=50)
        else:
            s.sheet([row(i) for i in range(start, stop)], STONE, smooth=50)
        for i in (start, stop - 1):
            p = beside(i, side * 1.45, 0)
            s.lathe([(0.26, 0), (0.24, 0.42), (0.1, 0.5)], p[0], p[1] - 0.1, p[2], STONE, 9)
            s.ball(p[0], p[1] + 0.56, p[2], 0.2, STONE, 8, 5)
    s.lathe([(0.6, 0), (0.58, 0.3), (0.46, 0.42), (0.44, 2.1), (0.56, 2.18), (0.56, 2.34), (0.2, 2.46)], TURN[0], 1.3, TURN[1], STONE, 12)
    s.ball(TURN[0], 3.98, TURN[1], 0.3, STONE, 10, 6)
    return s


# Nella città tutto sta 12 m più a est. Le colline restano fuori dalle traverse e dalla piazza della Fiera (z da -121,5
# a 165): lo controlla test/city/backdrop_test.gd.
HILLS = [(236, -40, 52, 21, 46, "hill_near"), (246, 4, 44, 25, 58, "hill_near"), (268, 40, 60, 27, 56, "hill_far"), (228, 74, 46, 17, 42, "hill_near"), (292, -92, 70, 34, 64, "hill_far"),
         (224, -104, 44, 15, 40, "hill_near"), (300, 110, 80, 32, 60, "hill_far"), (150, 226, 120, 34, 56, "hill_far"), (40, 228, 104, 27, 58, "hill_near"), (150, -170, 100, 28, 54, "hill_far"),
         (30, -186, 112, 25, 60, "hill_near"), (-120, -70, 56, 24, 90, "hill_near"), (-150, 60, 60, 30, 110, "hill_far"), (-90, 150, 70, 20, 60, "hill_near")]


def backdrop():
    """Le colline di provincia tutt'attorno: cipressi in fila e un borgo col campanile."""
    s = Sculpt(13)
    s.plain("hill_near")
    for hill_ in HILLS:
        s.dome(*hill_)
    for x, z in ((206, -22), (209, -26), (212, -30), (216, -35), (221, -41), (206, 22), (210, 27), (214, 33), (204, 0), (204, 6), (212, -70), (216, -76), (214, 62), (218, 68),
                 (-78, -60), (-80, -54), (-83, -47), (-104, 20), (-106, 28), (-108, 36)):
        s.cypress(x, dome_height(x, z) - 0.4, z, 6.5 + s.rng.uniform(-0.8, 1.2))
    # un borgo col campanile
    y = dome_height(238, -44)
    for dx, dz, w, h, mat in ((0, 0, 6, 5, "plaster_warm"), (4, 7, 7, 4, "plaster_ochre"), (2, -8, 6, 6, "plaster_rose"), (-6, 11, 5, 4, "plaster_white")):
        s.slab(238 + dx, y - 3, -44 + dz, w, h + 3, w, mat, 0)
        s.hip_roof(238 + dx, y + h + 0.1, -44 + dz, w, w, 2.0, ROOF, ridge=0.02, over=0.5, courses=2)
    s.slab(243, y - 3, -46, 3.2, 17, 3.2, "plaster_warm", 0.05)
    s.slab(243, y + 13.9, -46, 3.8, 0.4, 3.8, TRIM, 0.05)
    s.hip_roof(243, y + 14.4, -46, 3.2, 3.2, 3.6, ROOF, ridge=0.02, over=0.3, courses=3)
    return s


def dome_height(x, z):
    best = 0.0
    levels = ((0.0, 1.0), (0.28, 0.93), (0.55, 0.68), (0.8, 0.3), (1.0, -0.04))
    for cx, cz, rx, h, rz, _ in HILLS:
        r = math.hypot((x - cx) / rx, (z - cz) / rz)
        for (r0, k0), (r1, k1) in zip(levels, levels[1:]):
            if r0 <= r < r1:
                best = max(best, h * (k0 + (k1 - k0) * (r - r0) / (r1 - r0)))
    return best


if __name__ == "__main__":
    kit.export("villa_goal", {"House": house(), "Hall": hall(), "Garden": garden(), "Hedges": hedges(), "Road": driveway(), "Backdrop": backdrop()}, BUDGET)
