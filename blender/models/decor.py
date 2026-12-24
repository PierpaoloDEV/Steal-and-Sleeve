"""Gli arredi dei temi lungo la strada (SPEC §3.1, #146), nelle coordinate della città e negli stessi
posti di prima: per il mare casse, boe e gabbiani; per la montagna abeti in vaso, legna e slitta; per i
tropici le palme (sulle collisioni di `tropical_decor.tscn`) coi fiori. In più i gabbiani e i pappagalli
che volano in cerchio, con l'origine al centro del giro.
Lancio: blender -b -P blender/models/decor.py [-- sea mountain tropical gulls parrots]
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import goal_kit as kit  # noqa: E402
from gates import gull, hibiscus  # noqa: E402
from goal_kit import Sculpt  # noqa: E402

BUDGET = 12000
WALK = 0.04  # il marciapiede


def crate(s, x, y, z, w, h, d, ry=0.0, fill=None):
    with s.at(x, y, z, ry=ry):
        for i in range(3):
            for side in (-1, 1):
                s.box(0, h * (i + 0.5) / 3, side * d / 2, w, h / 3 - 0.04, 0.05, "wood_light", 0.012)
                s.box(side * w / 2, h * (i + 0.5) / 3, 0, 0.05, h / 3 - 0.04, d, "wood_light", 0.012)
        for sx in (-1, 1):
            for sz in (-1, 1):
                s.box(sx * w / 2, h / 2, sz * d / 2, 0.09, h + 0.02, 0.09, "wood_walnut", 0.015)
        s.box(0, h * 0.72, 0, w - 0.06, 0.04, d - 0.06, "wood_walnut", 0)
        for i in range(6 if fill else 0):
            s.ball(s.rng.uniform(-0.32, 0.32) * w, h * 0.8, s.rng.uniform(-0.3, 0.3) * d, s.rng.uniform(0.1, 0.14), fill, 7, 5)


def buoy(s, x, y, z, r, mat, band="plastic_white"):
    s.ball(x, y + r, z, r, mat, 10, 7)
    s.lathe([(r * 0.9, -r * 0.3), (r * 1.03, 0), (r * 0.9, r * 0.3)], x, y + r, z, band, 10, smooth=70)
    s.lathe([(r * 0.3, 0), (r * 0.26, r * 0.4), (0, r * 0.42)], x, y + r * 1.9, z, "paint_night", 7)


def rope_coil(s, x, y, z, r):
    for i in range(3):
        s.tube([(x + math.cos(a) * (r - i * 0.02), y + 0.05 + i * 0.08, z + math.sin(a) * (r - i * 0.02)) for a in [k * math.pi / 5 for k in range(11)]], 0.045, "fabric_mustard", 5)


def sea():
    s = Sculpt(1)
    # le casse del pesce con la rete e le boe
    crate(s, 36.6, WALK, 6.75, 0.8, 0.5, 0.6, 4, "plastic_orange")
    crate(s, 36.65, WALK + 0.52, 6.78, 0.8, 0.45, 0.6, -7, "plastic_sky")
    buoy(s, 37.5, WALK, 6.75, 0.32, "plastic_red")
    buoy(s, 37.2, WALK, 6.35, 0.2, "plastic_glossy_yellow")
    # la bitta, il salvagente e la cima
    s.lathe([(0.26, 0), (0.24, 0.08), (0.15, 0.14), (0.14, 0.46), (0.25, 0.52), (0.25, 0.62), (0.12, 0.7), (0, 0.71)], 66, WALK, 6.1, "plastic_blue", 10, smooth=50)
    rope_coil(s, 66.6, WALK, 6.4, 0.27)
    with s.at(65.3, WALK, 6.75):
        s.slab(0, 0, 0, 0.12, 1.75, 0.12, "plastic_white", 0.03)
        s.slab(0, 0, 0, 0.5, 0.1, 0.4, "stone_grey", 0.03)
        s.donut(0, 1.25, -0.12, 0.3, 0.085, ("plastic_red", "plastic_white"), 12, 6, upright=True)
    # il barile coi remi e le nasse
    s.lathe([(0.27, 0), (0.33, 0.3), (0.34, 0.45), (0.33, 0.6), (0.27, 0.9), (0.23, 0.9), (0.22, 0.8), (0, 0.8)], 89.4, WALK, -6.8, "wood_walnut", 10)
    for y in (0.2, 0.7):
        s.lathe([(0.32, -0.04), (0.35, 0), (0.32, 0.04)], 89.4, WALK + y, -6.8, "plastic_blue", 10)
    for dx, lean, mat in ((-0.08, -0.16, "plastic_red"), (0.1, 0.12, "plastic_blue")):
        s.rod((89.4 + dx, 0.5, -6.8), (89.4 + dx + lean, 2.0, -7.1), 0.035, "wood_light", 6)
        s.box(89.4 + dx + lean * 1.12, 2.2, -7.14, 0.18, 0.55, 0.05, mat, 0.02, rz=-lean * 25)
    crate(s, 88.5, WALK, -6.8, 0.8, 0.5, 0.6, 6, "plastic_red")
    buoy(s, 88.4, WALK + 0.42, -6.8, 0.2, "plastic_orange")
    # i gabbiani sui lampioni
    for x, z, ry in ((10.5, 5.8, 200), (36, -5.8, 30), (69, 5.8, 150), (88, -5.8, -20), (106, 5.7, 190)):
        gull(s, x, 4.1, z, ry)
    return s


def planter(s, x, z, h):
    s.lathe([(0.3, 0), (0.38, 0.42), (0.44, 0.44), (0.44, 0.56), (0.36, 0.56), (0.34, 0.48), (0, 0.48)], x, WALK, z, "plastic_terracotta", 10)
    s.lathe([(0.345, 0.2), (0.375, 0.26), (0.365, 0.32)], x, WALK, z, "plastic_red", 10)
    s.fir(x, WALK + 0.42, z, h, snow="snow_white", n=9)
    for i in range(7):  # le palline
        a, t = i * 2.4, 0.2 + 0.09 * i
        r = h * 0.25 * (1 - t * 0.85)
        s.ball(x + math.cos(a) * r, WALK + 0.42 + h * t, z + math.sin(a) * r, 0.06, "plastic_red" if i % 2 else "metal_gold", 6, 4)


def mountain():
    s = Sculpt(2)
    for x, z, h in ((15.3, 6.1, 2.6), (15.3, -6.1, 2.4), (37.3, 6.3, 2.5), (67.1, 6.0, 2.6), (89.3, -6.3, 2.4)):
        planter(s, x, z, h)
    # la catasta di legna con la neve
    with s.at(90.4, WALK, -6.75):
        for side in (-1, 1):
            s.box(side * 0.86, 0.55, 0, 0.1, 1.1, 0.5, "wood_walnut", 0.02)
        for r in range(4):
            for i in range(6 - r % 2):
                x = (i - (5 - r % 2) / 2) * 0.27
                s.lathe([(0.0, -0.27), (0.125, -0.27), (0.13, 0.27), (0, 0.27)], x, 0.14 + r * 0.235, 0, "wood_light" if (i + r) % 3 else "wood_walnut", 7, rx=90)
        s.prism([(-0.98, 1.08), (0.98, 1.08), (0.92, 1.24), (0.3, 1.29), (-0.4, 1.25), (-0.92, 1.24)], -0.36, 0.36, "snow_white", bevel=0.05)
    # la slitta appoggiata al muro
    with s.at(38.2, WALK, 7.2, rx=12):
        for dx in (-0.2, 0.2):
            s.tube([(dx, 0.02, -0.06), (dx, 0.5, 0), (dx, 1.05, 0), (dx, 1.3, -0.08), (dx, 1.38, -0.22)], 0.03, "plastic_red", 6)
        for y in (0.3, 0.52, 0.74, 0.96):
            s.box(0, y, -0.05, 0.52, 0.16, 0.04, "wood_light", 0.015)
    return s


def tropical():
    s = Sculpt(3)
    trunks = ((14, 5.9, 6.0), (14, -5.9, 5.6), (37.2, 5.9, 6.4), (37.2, -5.9, 5.8), (66.5, 5.9, 6.6), (57.2, -5.9, 5.7), (87, 5.9, 6.1), (89.4, -5.9, 5.9), (108.6, 5.9, 6.3), (105, -5.9, 5.6))
    for i, (x, z, h) in enumerate(trunks):
        side = 1 if z > 0 else -1
        s.palm(x, 0, z, h, (0.5 if i % 2 else -0.5, -side * 0.5), leaves=7, size=2.6, leaf2="plastic_leaf", r=0.17)
        # l'aiuola: un giro di sassi, le foglie basse e gli ibischi
        for k in range(8):
            a = k * math.pi / 4 + 0.2
            s.rock(x + math.cos(a) * 0.46, WALK, z + math.sin(a) * 0.46, (0.14, 0.1, 0.12), "stone_white" if k % 2 else "stone_grey", 6, 4, 0.08)
        s.lathe([(0.42, 0), (0.3, 0.07), (0, 0.09)], x, WALK, z, "wood_walnut", 8)
        for k in range(4):
            s.frond((x, WALK + 0.05, z), k * 1.571 + i, 0.62, 0.55, "palm_green", 0.4, 3)
        for k in range(2):
            a = k * 3.1 + i
            hibiscus(s, x + math.cos(a) * 0.3, WALK + 0.42, z + math.sin(a) * 0.3, 0.13, ("plastic_pink", "plastic_glossy_yellow", "plastic_red")[(k + i) % 3])
    return s


def flyer(s, radius, y, angle, span, body, tips, beak, tail=None):
    """Un uccello in volo sul cerchio, ad `angle` gradi: va verso +z locale, inclinato in virata."""
    with s.at(0, 0, 0, ry=angle):
        with s.at(radius, y, 0, rz=16):
            s.ball(0, 0, 0, (span * 0.09, span * 0.08, span * 0.21), body, 8, 5)
            s.ball(0, span * 0.06, span * 0.2, span * 0.075, body, 7, 5)
            s.lathe([(span * 0.035, 0), (0, span * 0.1)], 0, span * 0.05, span * 0.26, beak, 5, rx=95)
            s.prism([(-span * 0.05, -span * 0.12), (span * 0.05, -span * 0.12), (span * 0.09, -span * (0.62 if tail else 0.36)), (-span * 0.09, -span * (0.62 if tail else 0.36))], -0.02, 0.02, tail or body, axis="y")
            for side in (-1, 1):
                for x0, x1, y0, y1, w0, w1, mat in ((0.05, 0.28, 0.0, 0.1, 0.2, 0.17, body), (0.28, 0.56, 0.1, 0.05, 0.17, 0.05, tips)):
                    row = [(side * x0 * span, y0 * span, w0 * span * 0.5), (side * x0 * span, y0 * span, -w0 * span * 0.5)]
                    out = [(side * x1 * span, y1 * span, w1 * span * 0.5 - 0.03 * span), (side * x1 * span, y1 * span, -w1 * span * 0.5 - 0.03 * span)]
                    s.sheet([row, out], mat)
                    s.sheet([out, row], mat)


def gulls():
    s = Sculpt(4)
    for r, y, a in ((17, 0, 0), (15.5, 1.4, 16), (18.4, -0.8, 31), (12, 2.6, 150), (14, 1.2, 172), (20, 3.4, 255)):
        flyer(s, r, y, a, 1.7, "plastic_white", "plastic_grey", "plastic_orange")
    return s


def parrots():
    s = Sculpt(5)
    colors = (("plastic_red", "plastic_blue", "plastic_glossy_yellow"), ("plastic_cyan", "plastic_glossy_yellow", "plastic_orange"), ("plastic_green", "plastic_red", "plastic_blue"))
    for i, (r, y, a) in enumerate(((13, 0, 0), (11.8, 1.0, 15), (14.2, 0.6, 28), (10, 2.0, 170), (12, 2.8, 188))):
        body, tips, tail = colors[i % 3]
        flyer(s, r, y, a, 1.35, body, tips, "paint_night", tail)
    return s


if __name__ == "__main__":
    asked = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["sea", "mountain", "tropical", "gulls", "parrots"]
    for name in asked:
        made = globals()[name]()
        kit.export(name if name in ("gulls", "parrots") else name + "_decor", {name.capitalize(): made}, BUDGET)
