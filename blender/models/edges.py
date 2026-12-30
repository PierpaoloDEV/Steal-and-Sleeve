"""I tetti delle schiere ai bordi della città e la cima dei muretti accanto al cancello, uno stile per
tema (SPEC §3.1, #146). I muri restano le scatole della scena (sono anche le collisioni), con le facciate
disegnate da `assets/shaders/edge_facade.gdshader`: le case sono larghe `HOUSE` metri a partire dal centro
della schiera, sia lì sia qui.
Due modelli per tema: `edges_<tema>` con le schiere ferme, nelle coordinate della città, ed
`edges_home_<tema>` per le due dietro casa tua, che il codice sposta: ha l'origine al centro della schiera.
Lancio: blender -b -P blender/models/edges.py [-- province sea mountain tropical]
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import goal_kit as kit  # noqa: E402
from goal_kit import Sculpt  # noqa: E402
from island_goal import thatch  # noqa: E402

BUDGET = 12000
HOUSE = 10.0
TOP = 9.0
# centro x, centro z, lunghezza, profondità, giro (0 = lungo x, 90 = lungo z)
ROWS = [(20.5, -51.5, 73, 8, 0), (98, -51.5, 62, 8, 0), (84.5, 51.5, 49, 8, 0), (124, 51.5, 10, 8, 0), (-16, -39, 33, 8, 90),
        (24, 77.5, 60, 8, 90), (56, 77.5, 60, 8, 90), (40, 51.5, 24, 8, 0), (40, 103.5, 24, 8, 0)]


def houses(length):
    """I tratti (centro, larghezza) delle case di una schiera, contate dal centro."""
    cuts = [-length / 2] + [HOUSE * k for k in range(-20, 21) if abs(HOUSE * k) < length / 2 - 0.01] + [length / 2]
    parts = [((a + b) / 2, b - a) for a, b in zip(cuts, cuts[1:])]
    return parts


def chimney(s, x, y, z, h, mat, cap):
    s.slab(x, y, z, 0.8, h, 0.7, mat, 0.05, skip="-y")
    s.slab(x, y + h, z, 1.05, 0.2, 0.95, cap, 0.05)
    for dx in (-0.2, 0.2):
        s.lathe([(0.13, 0), (0.15, 0.4), (0.1, 0.42)], x + dx, y + h + 0.2, z, "plastic_terracotta", 6)


def terrace(s, x, y, w, d, wall, trim):
    """Un tetto piano col parapetto. Il bordo blu è un centimetro più grande: dove due tetti si toccano copre quello crema."""
    grow = 0.02 if trim == "plastic_blue" else 0.0
    for z in (-1, 1):
        s.box(x, y + 0.35, z * (d / 2 - 0.12), w, 0.7, 0.24, wall, 0, skip="-y")
        s.box(x, y + 0.74, z * (d / 2 - 0.12), w + 0.06 + grow, 0.14 + grow, 0.4 + grow, trim, 0)
    for k in (-1, 1):
        s.box(x + k * (w / 2 - 0.12), y + 0.35, 0, 0.24, 0.7, d - 0.4, wall, 0, skip="-y")
    s.box(x, y + 0.03, 0, w - 0.2, 0.06, d - 0.2, "stone_grey", 0, skip="-y")


def province(s, x, w, y, d, i):
    h = s.rng.uniform(2.0, 2.9)
    s.gable_roof(x, y + 0.05, 0, w - 0.72, d, h, "roof_terracotta", over=0.42, courses=3, cap="plastic_terracotta", soffit="plaster_warm")
    if w > 5:
        chimney(s, x + s.rng.uniform(-0.3, 0.3) * w, y + h * 0.35, s.rng.choice((-1, 1)) * d * 0.2, h * 0.65 + 0.7, "plaster_ochre", "paint_cream")


def sea(s, x, w, y, d, i):
    if i % 3 == 2 or w < 5:
        s.gable_roof(x, y + 0.05, 0, w - 0.72, d, 1.7, "roof_terracotta", over=0.42, courses=2, cap="plastic_terracotta", soffit="plaster_white")
        return
    terrace(s, x, y, w, d, "plaster_white", "plastic_blue" if i % 2 else "paint_cream")
    side = s.rng.choice((-1, 1))
    if i % 3 == 0:  # l'altana con la cupola azzurra
        s.slab(x + side * w * 0.2, y, 0, 3.0, 2.3, 3.0, "plaster_white", 0.08, skip="-y")
        s.lathe([(1.36, 0), (1.4, 0.2), (1.22, 0.85), (0.72, 1.35), (0, 1.55)], x + side * w * 0.2, y + 2.3, 0, "plastic_blue", 12, smooth=70)
        s.ball(x + side * w * 0.2, y + 3.95, 0, 0.16, "metal_gold", 7, 5)
    else:
        for k in range(5):  # la tenda a righe
            s.box(x + side * w * 0.16 + (k - 2) * 0.72, y + 2.3, 0, 0.72, 0.1, 3.2, "plastic_white" if k % 2 else "plastic_blue", 0, rx=8)
        for dx in (-1.7, 1.7):
            for dz in (-1.4, 1.4):
                s.rod((x + side * w * 0.16 + dx, y, dz), (x + side * w * 0.16 + dx, y + 2.3, dz), 0.06, "plastic_white", 5)


def mountain(s, x, w, y, d, i):
    h = s.rng.uniform(4.0, 5.2)
    s.gable_roof(x, y + 0.05, 0, w - 0.9, d, h, "roof_slate", over=0.55, courses=3, cap="snow_white", soffit="wood_light", cap_r=0.24)
    hx, hz = (w - 0.9) / 2 + 0.5, d / 2 + 0.55
    for side in (-1, 1):  # la neve in cima, col bordo a onde
        rows = [[], []]
        for k in range(9):
            px = x - side * hx + side * 2 * hx * k / 8
            t = 0.5 + (0.09 if k % 2 else -0.08)
            rows[0].append((px, y + 0.05 + h * t + 0.17, side * (hz * (1 - t) + 0.12)))
            rows[1].append((px, y + h + 0.28, 0))
        s.sheet(rows, "snow_white", smooth=50)
    if w > 5:
        chimney(s, x + s.rng.uniform(-0.28, 0.28) * w, y + h * 0.4, s.rng.choice((-1, 1)) * d * 0.2, h * 0.6 + 0.6, "stone_grey", "snow_white")


def tropical(s, x, w, y, d, i):
    if i % 3 == 1 and w > 5:
        terrace(s, x, y, w, d, "plaster_white", "plastic_cyan")
        if i % 2:
            s.palm(x + w * 0.2, y, 0.5, 3.2, (0.6, 0.3), leaves=5, size=2.0, r=0.13)
        s.ball(x - w * 0.22, y + 0.3, 0, (0.9, 0.6, 0.9), "palm_green", 6, 4, lumpy=0.08)
    elif i % 3 == 0 and w > 5:
        thatch(s, x, 0, w + 0.4, d + 0.9, y, 3.6, 0.2, 2, 14, lip=0.6)
    else:
        s.gable_roof(x, y + 0.05, 0, w - 0.72, d, 2.2, "roof_terracotta", over=0.42, courses=2, cap="plastic_terracotta", soffit="plaster_sun")


STYLES = {"province": province, "sea": sea, "mountain": mountain, "tropical": tropical}


def row(s, style, length, depth, y):
    for i, (x, w) in enumerate(houses(length)):
        STYLES[style](s, x, w, y, depth, i)


def hedge(s, style, z):
    """La cima dei due muri verdi (o di pietra) tra il cancello e le schiere: x 122, lunghi 40 metri."""
    if style in ("province", "tropical"):
        green = "plastic_leaf" if style == "province" else "palm_green"
        for i in range(20):
            s.ball(122 + s.rng.uniform(-0.1, 0.1), 2.9, z - 19 + i * 2, (0.86, s.rng.uniform(0.42, 0.62), 1.25), green, 6, 5, lumpy=0.07)
        for i in range(9):
            s.ball(121.3, s.rng.uniform(1.2, 3.1), z - 18.5 + i * 4.6 + s.rng.uniform(-0.8, 0.8), 0.19, "plastic_pink" if i % 2 else ("plastic_glossy_yellow" if style == "tropical" else "plastic_white"), 6, 4)
        return
    cap = "plastic_blue" if style == "sea" else "stone_grey"
    s.box(122, 3.08, z, 1.5, 0.2, 40.2, cap, 0.05)
    if style == "sea":
        for i in range(9):
            s.slab(122, 0, z - 20 + i * 5, 1.54, 3.3, 0.7, "plaster_white", 0, skip="-y")
            s.ball(122, 3.6, z - 20 + i * 5, 0.36, "plastic_blue", 9, 6)
    else:
        for i in range(20):
            s.slab(122, 3.15, z - 19 + i * 2, 1.2, 0.75, 1.05, "stone_white", 0, skip="-y")
            s.slab(122, 3.88, z - 19 + i * 2, 1.26, 0.16, 1.1, "snow_white", 0.06, skip="-y")


def edges(style):
    s = Sculpt(12)
    for x, z, length, depth, turn in ROWS:
        with s.at(x, 0, z, ry=turn):
            row(s, style, length, depth, TOP)
    for z in (-27.5, 27.5):
        hedge(s, style, z)
    return s


def home(style):
    s = Sculpt(21)
    # Il retrobottega arriva a pochi centimetri da questi muri: le gronde non devono sporgere.
    out = {"province": 0.47, "sea": 0.47, "mountain": 0.72, "tropical": 0.95}[style]
    with s.at(0, 0, 0, ry=90):
        row(s, style, 118.6, 8 - 2 * out, TOP / 2)
    reach = max(abs(v.x) for v in s.verts), max(abs(v.z) for v in s.verts)
    if reach[0] > 4.0 or reach[1] > 60.0:
        raise SystemExit("edges_home_%s: i tetti sporgono dall'edificio, %.2f × %.2f" % (style, *reach))
    return s


if __name__ == "__main__":
    asked = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else list(STYLES)
    for theme in asked:
        kit.export("edges_" + theme, {"Edges": edges(theme)}, BUDGET)
        kit.export("edges_home_" + theme, {"Edges": home(theme)}, BUDGET // 2)
