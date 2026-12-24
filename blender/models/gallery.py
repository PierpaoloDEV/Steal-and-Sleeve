"""La Galleria: passaggio coperto elegante, bordeaux e oro sotto una volta di vetro, e in fondo la piazza.

- `gallery_front`: pensilina e insegna dei negozi. `Wide` è disegnato largo 1 m e il codice lo allarga con la
  facciata; `Awning` prende il colore del negozio, gli ori sono in `Trim`;
- `gallery_street`: la via, nelle coordinate della città (y = −z di Godot, quindi si entra verso −Y). `Passage` tra
  gli edifici della strada principale, `Sign` il portale sull'imbocco (c'è da quando la via è aperta), `Beyond` la
  via, la piazza e la transenna col manifesto (`FairPoster`). I vetri sono a parte: non fanno ombra e si vedono solo da sotto.
Lancio: blender -b -P blender/models/gallery.py [-- gallery_front …]
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pipeline  # noqa: E402
import street_kit as kit  # noqa: E402
from street_kit import Batch  # noqa: E402

BUDGET = {"gallery_front": 1200, "gallery_street": 17500}
GOLD, WINE, STONE = "paint_gold", "fabric_burgundy", "stone_white"
AXIS = 114.0
EAVES, RIDGE, HALF = 7.0, 9.4, 4.75
TENT = (AXIS - 20.2, AXIS + 20.2, -162.4, -132.0)  # dove la domenica sta la Fiera (CrossStreet.fair_transform)


def gallery_front():
    wide = kit.group("Wide")
    b = Batch()
    b.prism([(0.0, 2.52), (0.0, 2.96), (-0.36, 2.92), (-0.66, 2.8), (-0.82, 2.62), (-0.82, 2.52)], -0.5, 0.5, "fabric_burgundy", "x")
    b.finish("Awning", wide)
    b = Batch()
    b.box((0, -0.42, 2.5), (1.0, 0.88, 0.06), GOLD, 0.015)
    b.box((0, -0.05, 3.0), (1.0, 0.12, 0.1), GOLD, 0.02)
    count = 16
    for i in range(count):  # la frangia d'oro
        x = -0.5 + (i + 0.5) / count
        b.prism([(x - 0.45 / count, 2.49), (x + 0.45 / count, 2.49), (x + 0.2 / count, 2.36), (x, 2.32), (x - 0.2 / count, 2.36)],
                -0.85, -0.82, GOLD)
    b.finish("Trim", wide)
    sign = kit.group("Sign", (0, -0.12, 3.5))
    b = Batch()
    b.prism(kit.rect(5.0, 0.95, 0, 0, 0.16), -0.05, 0.1, GOLD, "y", 0.03)
    b.prism(kit.rect(4.76, 0.72, 0, 0, 0.1), -0.075, -0.04, WINE)
    # Il ventaglio sopra l'insegna e due riccioli ai lati.
    fan = [(0.0, 0.46)] + [(math.cos(a) * 0.72, 0.46 + math.sin(a) * 0.46) for a in [i * math.pi / 8 for i in range(9)]]
    b.prism(fan[1:], -0.02, 0.1, GOLD, "y", 0.03)
    for i in range(5):
        a = math.pi * (i + 0.5) / 5
        b.prism([(math.cos(a) * 0.16, 0.48 + math.sin(a) * 0.1), (math.cos(a - 0.2) * 0.6, 0.48 + math.sin(a - 0.2) * 0.38),
                 (math.cos(a + 0.2) * 0.6, 0.48 + math.sin(a + 0.2) * 0.38)], -0.035, -0.01, WINE)
    for side in (-1, 1):
        b.prism(kit.circle(0.3, 12, side * 2.62, 0), -0.08, 0.1, GOLD, "y", 0.03)
        b.prism(kit.circle(0.15, 8, side * 2.62, 0), -0.1, -0.07, WINE)
    b.finish("Board", sign)


# --- pezzi della via ----------------------------------------------------------------------------

def vault(points=8, rise=RIDGE - EAVES, half=HALF, base=EAVES):
    """L'arco della volta: punti (x, z) dall'imposta a ovest a quella a est."""
    return [(-math.cos(math.pi * i / points) * half, base + math.sin(math.pi * i / points) * rise) for i in range(points + 1)]


def roof(b, y0, y1, bays):
    arc = vault()
    for i in range(bays + 1):
        y = y0 + (y1 - y0) * i / bays
        b.tube([(AXIS + x, y, z) for x, z in arc], 0.09 if i % 2 == 0 else 0.055, GOLD, 4, caps=False)
    for i in (2, 4, 6):
        x, z = arc[i]
        b.tube([(AXIS + x, y0, z), (AXIS + x, y1, z)], 0.07 if i == 4 else 0.04, GOLD, 4, caps=False)
    for side in (-1, 1):
        # Il cornicione che regge la volta: modanatura crema, filo d'oro.
        profile = [(0.0, 6.55), (0.22, 6.62), (0.3, 6.8), (0.46, 6.86), (0.46, 7.06), (0.0, 7.06)]
        b.prism([(AXIS + side * (5.0 - d), z) for d, z in profile], y0, y1, STONE)
        b.box((AXIS + side * 4.62, (y0 + y1) / 2, 6.72), (0.1, abs(y1 - y0), 0.08), GOLD)


def glazing(name, parent, y0, y1):
    b = Batch()
    arc = vault()
    b.sheet([[(AXIS + x, y0, z), (AXIS + x, y1, z)] for x, z in arc[:5]], "glass", (0.6, 0, -1))
    b.sheet([[(AXIS + x, y0, z), (AXIS + x, y1, z)] for x, z in arc[4:]], "glass", (-0.6, 0, -1))
    b.finish(name, parent)


def lunette(b, half, base, rise, panes=9, hub=0.28, y=0.0):
    """Rosone a ventaglio: spicchi di vetro colorato tra i raggi d'oro."""
    colors = ("plaster_sun", "plaster_sky", "plaster_coral")

    def at(a, k):
        return (math.cos(a) * half * k, base + math.sin(a) * rise * k)

    for i in range(panes):
        a0, a1 = math.pi * i / panes, math.pi * (i + 1) / panes
        am = (a0 + a1) / 2
        b.prism([at(a0, hub), at(a1, hub), at(a1, 0.64), at(a0, 0.64)], y - 0.02, y + 0.02, colors[i % 3])
        b.prism([at(a0, 0.64), at(a1, 0.64), at(a1, 0.98), at(am, 1.0), at(a0, 0.98)], y - 0.02, y + 0.02, colors[(i + 1) % 3])
    for i in range(1, panes):
        a = math.pi * i / panes
        p, q = at(a, hub), at(a, 1.0)
        b.tube([(p[0], y, p[1]), (q[0], y, q[1])], 0.045, GOLD, 4, caps=False)
    for k, r in ((hub, 0.05), (0.64, 0.045), (1.0, 0.1)):
        b.tube([(at(math.pi * i / 16, k)[0], y, at(math.pi * i / 16, k)[1]) for i in range(17)], r, GOLD, 4, caps=False)
    b.box((0, y, base), (half * 2, 0.16, 0.14), GOLD, 0.02)


def column(b, x, y):
    """Colonna 0,5 × 0,5 come la sua collisione: base, fusto, capitello d'oro."""
    b.at(x, y, 0)
    b.box((0, 0, 0.3), (0.54, 0.54, 0.6), WINE, 0.04, skip="b")
    b.box((0, 0, 0.64), (0.5, 0.5, 0.08), GOLD, 0.02)
    b.lathe([(0.23, 0.68), (0.2, 0.8), (0.18, 6.0)], (0, 0, 0), STONE, 8, caps=False)
    b.lathe([(0.2, 5.92), (0.22, 6.0), (0.2, 6.08), (0.32, 6.4)], (0, 0, 0), GOLD, 8, caps=False)
    b.box((0, 0, 6.48), (0.62, 0.62, 0.16), STONE, 0.03)
    b.at()


def chandelier(b, y):
    b.at(AXIS, y, 0)
    b.tube([(0, 0, RIDGE), (0, 0, 6.5)], 0.03, GOLD, 4, caps=False)
    b.lathe([(0.02, 6.35), (0.14, 6.5), (0.05, 6.66), (0.1, 6.95), (0.03, 7.1)], (0, 0, 0), GOLD, 8, caps=False)
    b.hoop((0, 0, 6.62), 0.62, 0.035, GOLD, "z", 8, 3)
    for i in range(4):
        a = math.pi / 4 + i * math.pi / 2
        x, z = math.cos(a) * 0.62, math.sin(a) * 0.62
        b.tube([(0, 0, 6.5), (x, z, 6.62)], 0.025, GOLD, 3, caps=False)
        b.ball((0.2, 0.2, 0.2), (x, z, 6.84), "emissive_warm", 7, 4)
    b.at()


def diamond(r, y, z, mat, b, x=AXIS):
    b.flat([(x - r, y), (x, y - r), (x + r, y), (x, y + r)], z, mat)


def floor(b, y0, y1, step, size):
    """Marmo intarsiato: due bande lungo i lati, rombi e quadrotti in mezzo."""
    mid, tall = (y0 + y1) / 2, abs(y1 - y0)
    b.flat(kit.rect(10.0, tall, AXIS, mid), 0.03, "tile_cream")
    for side in (-1, 1):
        for d, w, mat in ((4.05, 0.36, "tile_green"), (3.72, 0.1, "tile_terracotta")):
            b.flat(kit.rect(w, tall, AXIS + side * d, mid), 0.034, mat)
    count = round(tall / step)
    for i in range(count):
        y = y0 - (i + 0.5) * tall / count
        a, c = ("tile_terracotta", "tile_green") if i % 2 else ("tile_green", "tile_terracotta")
        for r, z, mat in ((size, 0.034, a), (size * 0.76, 0.037, "tile_cream"), (size * 0.6, 0.04, c)):
            diamond(r, y, z, mat, b)
        for side in (-1, 1):
            diamond(0.42, y - tall / count / 2, 0.034, "tile_terracotta", b, AXIS + side * size * 0.75)
            for k in range(2):
                diamond(0.18, y - tall / count * (0.25 + 0.5 * k), 0.038, "tile_cream", b, AXIS + side * 4.05)


def planter(b, y):
    b.at(AXIS, y, 0)
    b.box((0, 0, 0.06), (0.94, 2.44, 0.12), GOLD, 0.03, skip="b")
    b.box((0, 0, 0.34), (0.86, 2.36, 0.5), WINE, 0.05, skip="b")
    b.box((0, 0, 0.58), (0.98, 2.48, 0.1), GOLD, 0.03)
    for side in (0, 180):
        b.at(AXIS, y, 0, 90 + side)
        for i in range(3):
            b.prism(kit.circle(0.14, 8, -0.75 + i * 0.75, 0.34), -0.46, -0.42, GOLD)
    b.at(AXIS, y, 0)
    b.box((0, 0, 0.61), (0.84, 2.3, 0.06), "wood_dark")
    # In mezzo un cono a spirale, ai lati due palle doppie.
    b.lathe([(0.4, 0.66), (0.42, 0.8), (0.3, 1.1), (0.34, 1.16), (0.2, 1.5), (0.23, 1.56), (0.09, 1.86), (0.0, 1.98)],
            (0, 0, 0), "plastic_leaf", 10)
    for s in (-1, 1):
        b.ball((0.38, 0.38, 0.35), (0, s * 0.76, 0.94), "palm_green", 8, 5)
        b.ball((0.23, 0.23, 0.22), (0, s * 0.76, 1.42), "palm_green", 8, 5)
        for i in range(4):
            a = i * math.pi / 2 + 0.4
            b.ball((0.07, 0.07, 0.07), (math.cos(a) * 0.34, s * 0.76 + math.sin(a) * 0.34, 1.0), "plastic_pink", 5, 3)
    b.at()


def portal(b):
    """L'ingresso: lesene bordeaux, trave col nome, rosone e il grande orologio."""
    b.at(AXIS, -7.62, 0, 180)
    for side in (-1, 1):
        x = side * 4.82
        b.box((x, 0.12, 0.35), (0.36, 0.5, 0.7), STONE, 0.04, skip="b")
        b.box((x, 0.12, 2.1), (0.28, 0.4, 2.9), WINE, 0.04)
        b.box((x, 0.12, 0.78), (0.34, 0.46, 0.12), GOLD, 0.02)
        b.box((x, 0.12, 3.5), (0.36, 0.5, 0.18), GOLD, 0.03)
    b.box((0, 0.1, 4.12), (10.0, 0.34, 1.0), WINE, 0.05)
    for z, h in ((3.6, 0.14), (4.64, 0.18)):
        b.box((0, 0.08, z), (10.0, 0.46, h), GOLD, 0.03)
    for side in (-1, 1):
        for r, y0, mat in ((0.34, -0.12, GOLD), (0.2, -0.15, WINE)):
            b.prism(kit.star(r, side * 3.4, 4.12, 0.5, 8), y0, -0.05, mat)
    lunette(b, 4.7, 4.74, 2.5, 11, 0.3, 0.1)
    # L'orologio sta davanti al rosone.
    b.lathe([(1.0, 0.16), (1.04, 0.0), (1.0, -0.14), (0.88, -0.18)], (0, 0.06, 5.72), GOLD, 24, "y")
    b.prism(kit.circle(0.86, 24, 0, 5.72), -0.15, -0.1, "paint_cream")
    for i in range(12):
        a = i * math.pi / 6
        r0, w = (0.6, 0.035) if i % 3 else (0.54, 0.055)
        c, s = math.cos(a), math.sin(a)
        b.decal([(c * r0 - s * w, 5.72 + s * r0 + c * w), (c * 0.76 - s * w, 5.72 + s * 0.76 + c * w),
                 (c * 0.76 + s * w, 5.72 + s * 0.76 - c * w), (c * r0 + s * w, 5.72 + s * r0 - c * w)], -0.155, WINE)
    for angle, long, w in ((math.radians(125), 0.42, 0.06), (math.radians(60), 0.64, 0.04)):
        c, s = math.cos(angle), math.sin(angle)
        b.prism([(-c * 0.1 - s * w, 5.72 - s * 0.1 + c * w), (c * long, 5.72 + s * long), (-c * 0.1 + s * w, 5.72 - s * 0.1 - c * w)],
                -0.19, -0.16, WINE)
    b.lathe([(0.08, -0.2), (0.08, -0.16)], (0, 0, 5.72), GOLD, 8, "y")
    b.at()


def arcade(b, x, y, turn, length, bay=5.4):
    """Portico cieco sui muri della piazza: lesene, archi chiusi e un cornicione."""
    b.at(x, y, 0, turn)
    b.box((0, -0.06, 0.3), (length, 0.14, 0.6), "stone_grey", skip="br")
    b.box((0, -0.12, 8.8), (length, 0.42, 0.4), STONE, skip="r")
    b.box((0, -0.08, 5.3), (length, 0.26, 0.24), STONE, skip="r")
    count = round(length / bay)
    step = length / count
    for i in range(count + 1):
        px = -length / 2 + i * step
        b.box((px, -0.08, 4.4), (0.6, 0.2, 8.4), STONE, skip="btr")
        b.box((px, -0.1, 4.75), (0.8, 0.28, 0.2), GOLD, skip="r")
    for i in range(count):
        px = -length / 2 + (i + 0.5) * step
        for w, d, mat in ((1.62, -0.03, STONE), (1.36, -0.05, "tile_terracotta" if i % 2 else "tile_green")):
            arch = [(px - w, 0.6), (px + w, 0.6)] + [(px + math.cos(a) * w, 3.1 + math.sin(a) * w)
                                                      for a in [k * math.pi / 10 for k in range(11)]]
            b.decal(arch, d, mat)
        for w, h, d, mat in ((1.7, 2.0, -0.03, STONE), (1.4, 1.7, -0.05, "window_pane")):
            b.decal(kit.rect(w, h, px, 7.0), d, mat)
        b.decal(kit.rect(0.09, 1.7, px, 7.0), -0.055, STONE)
        b.decal(kit.rect(1.4, 0.09, px, 7.1), -0.055, STONE)
    b.at()


def paving(b, x0, x1, y0, y1, z, mat):
    """Un pezzo di pavimento della piazza: dove si monta il tendone scende sotto il suo tavolato."""
    a, c, d, e = TENT
    cx0, cx1, cy0, cy1 = max(x0, a), min(x1, c), max(y0, d), min(y1, e)
    if cx0 >= cx1 or cy0 >= cy1:
        parts = [(x0, x1, y0, y1, z)]
    else:
        parts = [(x0, cx0, y0, y1, z), (cx1, x1, y0, y1, z), (cx0, cx1, y0, cy0, z), (cx0, cx1, cy1, y1, z), (cx0, cx1, cy0, cy1, z - 0.028)]
    for u0, u1, v0, v1, h in parts:
        if u1 - u0 > 0.001 and v1 - v0 > 0.001:
            b.flat([(u0, v0), (u1, v0), (u1, v1), (u0, v1)], h, mat)


def square(b):
    paving(b, AXIS - 26, AXIS + 26, -165.0, -121.5, 0.03, "tile_cream")
    for i in range(13):
        for j in range(11):
            if (i + j) % 2:
                x, y = AXIS - 24 + i * 4, -123.5 - j * 3.95
                paving(b, x - 1.95, x + 1.95, y - 1.93, y + 1.93, 0.034, "stone_peach")
    for w, d, x, y in ((52, 0.5, 0, -121.8), (52, 0.5, 0, -164.7), (0.5, 43.5, -25.7, -143.25), (0.5, 43.5, 25.7, -143.25)):
        b.flat(kit.rect(w, d, AXIS + x, y), 0.038, "tile_terracotta")


def fair_poster(b):
    """Il manifesto della Fiera: un tendone in miniatura che fa da cornice alle parole."""
    red, cream = "fabric_tomato", "fabric_cream"
    for side in (-1, 1):
        x = side * 2.1
        b.box((x, 0, 0.1), (0.5, 0.6, 0.2), "stone_grey", 0.04, skip="b")
        for i in range(8):
            b.lathe([(0.1, 0.2 + i * 0.44), (0.1, 0.2 + (i + 1) * 0.44)], (x, 0, 0), (red, cream)[i % 2], 8, caps=False)
        b.ball((0.17, 0.17, 0.17), (x, 0, 3.8), GOLD, 8, 6)
    b.box((0, 0, 2.3), (4.4, 0.1, 2.2), "paper_cream", 0.02)
    for z in (1.24, 3.36):
        b.box((0, 0, z), (4.5, 0.18, 0.16), GOLD, 0.03)
    # Il tetto a spicchi, due falde curve verso la punta, coi smerli.
    count = 10
    for i in range(count):
        t0, t1 = -1 + 2 * i / count, -1 + 2 * (i + 1) / count
        rows = [[(t * 2.6 * k, -0.42 * k - 0.02, z) for t in (t0, t1)] for k, z in ((1, 3.42), (0.55, 3.86), (0.22, 4.4), (0.04, 5.0))]
        mat = (red, cream)[i % 2]
        for back in (1, -1):
            b.sheet([[(x, y * back, z) for x, y, z in row] for row in rows], mat, (0, -back, 1))
            c, r = (t0 + t1) / 2 * 2.6, 2.6 / count
            b.sheet([[(c - r, -0.44 * back, 3.42), (c + r, -0.44 * back, 3.42)],
                     [(c - r * 0.75, -0.46 * back, 3.24), (c + r * 0.75, -0.46 * back, 3.24)],
                     [(c - r * 0.2, -0.46 * back, 3.16), (c + r * 0.2, -0.46 * back, 3.16)]], (cream, red)[i % 2])
    for side in (-1, 1):
        b.sheet([[(side * 2.6 * k, -0.44 * k, z), (side * 2.6 * k, 0.44 * k, z)] for k, z in ((1, 3.42), (0.55, 3.86), (0.22, 4.4), (0.04, 5.0))],
                red, (side, 0, 1))
    b.tube([(0, 0, 4.9), (0, 0, 5.6)], 0.03, GOLD, 5)
    b.sheet([[(0.02, 0, 5.58), (0.4, 0.05, 5.5), (0.78, 0, 5.36)], [(0.02, 0, 5.1), (0.4, 0.05, 5.24), (0.78, 0, 5.36)]], "plastic_glossy_yellow")
    # Stelle e carte agli angoli, lontane dalle parole.
    for x, z, mat in ((-1.85, 3.0, red), (1.85, 3.0, red), (0, 1.52, GOLD)):
        b.prism(kit.star(0.2, x, z), -0.08, -0.05, mat)
    for side in (-1, 1):
        for i, mat in enumerate(("plastic_blue", "plastic_glossy_yellow", red)):
            a = math.radians((1 - i) * 20) - side * 0.1
            pts = [(side * 1.55 + px * math.cos(a) - (pz + 0.25) * math.sin(a), 1.3 + px * math.sin(a) + (pz + 0.25) * math.cos(a))
                   for px, pz in kit.rect(0.3, 0.44)]
            b.prism(pts, -0.075 - i * 0.012, -0.05, mat)


def fair_fence(b):
    """La transenna che chiude la piazza quando la Fiera non c'è, da una colonna all'altra: assi a strisce
    con la punta tonda, alte quanto basta a non scavalcarle, e il manifesto nel mezzo."""
    red, cream = "fabric_tomato", "fabric_cream"
    for side in (-1, 1):
        for i in range(6):
            x = side * (2.42 + i * 0.4)
            top = 2.05 + 0.12 * (i % 2)
            pts = [(x - 0.18, 0.12), (x + 0.18, 0.12), (x + 0.18, top), (x + 0.09, top + 0.15), (x - 0.09, top + 0.15), (x - 0.18, top)]
            b.prism(pts, -0.03, 0.03, (red, cream)[i % 2])
        for z in (0.5, 1.7):
            b.box((side * 3.4, 0.07, z), (2.5, 0.07, 0.14), GOLD)
        b.prism(kit.star(0.24, side * 3.42, 1.12), -0.1, -0.03, "plastic_glossy_yellow")
    # sotto il manifesto, tra i due pali
    for i in range(10):
        x = -1.8 + i * 0.4
        b.box((x, 0.02, 0.66), (0.36, 0.06, 1.08), (red, cream)[i % 2])


def gallery_street():
    passage = kit.group("Passage")
    b = Batch()
    floor(b, -7.5, -55.5, 4.0, 1.7)
    b.finish("PassageFloor", passage)
    b = Batch()
    roof(b, -15.9, -55.5, 8)
    b.at(AXIS, -15.9, 0, 180)
    lunette(b, HALF, EAVES, RIDGE - EAVES, 7, 0.3)
    b.at()
    for z in (16, 25.9, 35.8, 45.7):
        for side in (-1, 1):
            column(b, AXIS + side * 4.65, -z)
    for z in (20.95, 30.85, 40.75):
        chandelier(b, -z)
    b.finish("PassageDecor", passage)
    glazing("PassageGlass", passage, -15.9, -55.5)
    b = Batch()
    portal(b)
    b.finish("Sign")
    beyond = kit.group("Beyond")
    b = Batch()
    floor(b, -55.5, -121.5, 4.4, 2.2)
    square(b)
    b.finish("BeyondFloor", beyond)
    b = Batch()
    roof(b, -55.5, -121.5, 12)
    b.at(AXIS, -121.45, 0, 180)
    lunette(b, HALF, EAVES, RIDGE - EAVES, 7, 0.3)
    b.at()
    for z in (55.8, 76.5, 98.5, 121):
        for side in (-1, 1):
            column(b, AXIS + side * 4.95, -z)
    for z in range(60, 116, 11):
        chandelier(b, -z)
    for z in (65.5, 87.5, 109.5):
        planter(b, -z)
    b.finish("BeyondDecor", beyond)
    glazing("BeyondGlass", beyond, -55.5, -121.5)
    b = Batch()
    arcade(b, 88.0, -143.25, 90, 43.5)
    arcade(b, 140.0, -143.25, -90, 43.5)
    arcade(b, AXIS, -165.0, 180, 52.0)
    b.finish("Arcade", beyond)
    b = Batch()
    fair_poster(b)
    fair_fence(b)
    # Guarda la Galleria: il fronte dei modelli è −Y, chi arriva viene da +Y.
    b.finish("FairPoster", beyond, (AXIS, -121.1, 0)).rotation_euler[2] = math.pi


if __name__ == "__main__":
    pipeline.build_all([gallery_front, gallery_street], BUDGET)
