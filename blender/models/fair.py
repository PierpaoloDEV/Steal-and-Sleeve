"""La Fiera del collezionismo: un tendone da circo rosso e crema a tre punte, con le bancarelle davanti.

- `fair_interior`: il tetto (`Tent`, si vede da dentro e da fuori), i teli a righe, le mantovane, le ghirlande e i
  dischi dipinti per terra (`Decor`), le campane (`Lamps`) e quello che fa luce (`Bulbs`, spento a Fiera chiusa).
  Origine al centro del tendone, 40,4 × 30,4 m; i muri pieni sono le scatole della scena. Gli scaffali stanno a
  2 cm dai teli: sotto 1,9 m niente sporge di più;
- `fair_facade`: le righe del telo davanti, attorno alla porta (x 18–19,2);
- `fair_front`: tutto quello che sta in piazza: mantovana, insegna, pennoni, ingresso e bancarelle. Origine a terra
  al centro della facciata, il fronte −Y guarda la piazza.
Lancio: blender -b -P blender/models/fair.py [-- fair_interior …]
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pipeline  # noqa: E402
import street_kit as kit  # noqa: E402
from street_kit import Batch  # noqa: E402

BUDGET = {"fair_interior": 9000, "fair_facade": 600, "fair_front": 11000}
RED, CREAM, GOLD = "fabric_tomato", "fabric_cream", "paint_gold"
STRIPE = 2.02
HALF_X, HALF_Y = 20.2, 15.2
EAVES = 4.0
PEAKS = (-12.12, 0.0, 12.12)
FLAGS = ("plastic_glossy_yellow", "plastic_blue", "plastic_pink", "plastic_green")


def stripe(i):
    """Il colore della riga `i`, da −X: la prima è rossa, e tetto, teli e mantovane vanno in pari."""
    return CREAM if i % 2 else RED


def roof_z(x, y):
    """Il telo tirato tra le tre punte e la gronda: falde che si incurvano verso l'alto."""
    near = min(abs(x - p) for p in PEAKS)
    ridge = 7.3 - 2.5 * math.sin(min(near / 6.06, 1.0) * math.pi / 2) ** 1.2
    hip = min(1.0, max(0.0, (HALF_X - abs(x)) / (HALF_X - PEAKS[2]))) ** 0.75
    side = (1.0 - min(1.0, abs(y) / HALF_Y)) ** 1.45
    return EAVES + ridge * hip * side


def tent_z(x, y):
    """La quota del telo com'è nel modello, dritto tra una cucitura e l'altra: lì si appende quello che pende."""
    i = min(int((x + HALF_X) / STRIPE), 19)
    x0 = -HALF_X + i * STRIPE
    j = max(k for k in range(len(ROWS) - 1) if ROWS[k] <= y)
    s, t = (x - x0) / STRIPE, (y - ROWS[j]) / (ROWS[j + 1] - ROWS[j])
    low, high = (roof_z(x0, r) * (1 - s) + roof_z(x0 + STRIPE, r) * s for r in (ROWS[j], ROWS[j + 1]))
    return low * (1 - t) + high * t


def panel(b, center, out, half, z0, z1, mat, swell=0.012):
    """Un telo del muro, appena gonfio al centro: `center` (x, y) sul muro, `out` la normale verso chi guarda."""
    ox, oy = out
    rows = []
    for z, k in ((z0, 0.4), ((z0 + z1) / 2, 1.0), (z1, 0.4)):
        row = []
        for t in (-1.0, -0.5, 0.0, 0.5, 1.0):
            d = 0.004 + swell * k * (1 - t * t)
            row.append((center[0] + ox * d - oy * half * t, center[1] + oy * d + ox * half * t, z))
        rows.append(row)
    b.sheet(rows, mat, (ox, oy, 0))


def scallop(b, p, q, z, drop, mat, out, trim=None):
    """Uno smerlo di mantovana tra `p` e `q` (x, y), alto `drop`, visto da `out`."""
    n = 6
    top, low = [], []
    for i in range(n + 1):
        t = i / n
        x, y = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
        belly = math.sin(math.pi * t)
        top.append((x, y, z))
        low.append((x + out[0] * 0.05 * belly, y + out[1] * 0.05 * belly, z - drop * (0.45 + 0.55 * belly)))
    b.sheet([top, low], mat, (out[0], out[1], 0))
    if trim:
        b.tube([(x + out[0] * 0.02, y + out[1] * 0.02, h) for x, y, h in low], 0.035, trim, 3, caps=False)


def valance(b, wall, z, drop, count, trim=None, lift=0.06):
    """Mantovana lungo un muro intero: `wall` = (da, a, normale)."""
    (x0, y0), (x1, y1), out = wall
    for i in range(count):
        p = (x0 + (x1 - x0) * i / count + out[0] * lift, y0 + (y1 - y0) * i / count + out[1] * lift)
        q = (x0 + (x1 - x0) * (i + 1) / count + out[0] * lift, y0 + (y1 - y0) * (i + 1) / count + out[1] * lift)
        scallop(b, p, q, z, drop, CREAM if stripe(i) == RED else RED, out, trim)


def lerp_string(a, c, sag, n):
    out = []
    for i in range(n + 1):
        t = i / n
        out.append(tuple(a[k] + (c[k] - a[k]) * t - (sag * 4 * t * (1 - t) if k == 2 else 0) for k in range(3)))
    return out


# --- il tendone ---------------------------------------------------------------------------------

ROWS = (-15.2, -12.6, -9.8, -7.0, -4.5, -2.2, -0.5, 0.5, 2.2, 4.5, 7.0, 9.8, 12.6, 15.2)
RING = 8.3
LAMPS = [(x, y) for x in (-13.0, 0.0, 13.0) for y in (-7.0, 7.0)]
# Le telecamere della Fiera, da `Shop.camera_transforms` (un test controlla che ognuna abbia il suo palo).
CAMERAS = [(-19, 14), (19, 14), (0, -13.8), (-19, 0), (19, 0), (0, 14), (-10, -13.8), (10, -13.8)]
INSIDE = {"back": ((-20.0, 15.0), (20.0, 15.0), (0, -1)), "front": ((-20.0, -15.0), (17.9, -15.0), (0, 1)),
          "left": ((-20.0, -15.0), (-20.0, 15.0), (1, 0)), "right": ((20.0, -15.0), (20.0, 15.0), (-1, 0))}


def fair_interior():
    b = Batch()
    for i in range(20):
        x0, x1 = -HALF_X + i * STRIPE, -HALF_X + (i + 1) * STRIPE
        b.sheet([[(x, y, roof_z(x, y)) for x in (x0, x1)] for y in ROWS], stripe(i))
    # I teli di fianco visti da fuori, 4 mm fuori dal muro come i bordi di quelli davanti: in pari sfarfallano.
    for side in (-1, 1):
        for i in range(0, 16, 2):
            y = -15.0 + (i + 0.5) * 30 / 16
            b.sheet([[(side * 20.204, y - 0.9375, z), (side * 20.204, y + 0.9375, z)] for z in (0.0, 4.0)], RED, (side, 0, 0))
    # Le punte: cappuccio d'oro, asta e bandiera a coda di rondine.
    for i, x in enumerate(PEAKS):
        top = roof_z(x, 0)
        b.lathe([(0.5, -0.32), (0.26, 0.05), (0.12, 0.3)], (x, 0, top), GOLD, 10)
        b.tube([(x, 0, top), (x, 0, top + 2.9)], 0.05, GOLD, 5)
        b.ball((0.13, 0.13, 0.13), (x, 0, top + 2.95), GOLD, 6, 4)
        rows = []
        for z in (top + 2.75, top + 2.2, top + 1.65):
            rows.append([(x + 0.05 + 0.5 * k, 0.09 * math.sin(k * 1.9), z - 0.05 * k) for k in range(4)])
        rows[1][3] = (x + 1.1, 0.0, top + 2.1)
        b.sheet(rows, FLAGS[i])
    b.finish("Tent")

    b = Batch()
    for i in range(0, 20, 2):
        b_x = -19.19 + i * STRIPE
        panel(b, (max(-20 + 0.905, b_x) if i == 0 else b_x, 15.0), (0, -1), 0.905 if i == 0 else 1.01, 0.0, 4.0, RED)
    for side in (-1, 1):
        for i in range(0, 16, 2):
            panel(b, (side * 20.0, -15.0 + (i + 0.5) * 30 / 16), (-side, 0), 0.9375, 0.0, 4.0, RED)
    for name, count in (("back", 20), ("front", 19), ("left", 14), ("right", 14)):
        valance(b, INSIDE[name], 3.98, 0.62, count, GOLD)
    # Ghirlande dalle punte alla gronda, e un cerchio d'oro con la stella sotto ogni punta.
    for i, x in enumerate(PEAKS):
        top = RING
        b.hoop((x, 0, top), 0.7, 0.05, GOLD, "z", 12, 4)
        for turn in (0, 90):
            b.at(x, 0, top - 0.75, turn)
            b.prism(kit.star(0.5), -0.05, 0.05, FLAGS[i], "y", 0.02)
        b.at()
        b.tube([(x, 0, top - 0.3), (x, 0, roof_z(x, 0))], 0.02, GOLD, 3, caps=False)
        for dx in (-6.06, 6.06):
            for side in (-1, 1):
                b.bunting((x + 0.5 * math.copysign(1, dx), side * 0.4, top), (x + dx * 0.98, side * 14.6, tent_z(x + dx * 0.98, side * 14.6)), 0.7, 13, FLAGS, 0.5, i)
    # Dischi dipinti sul tavolato sotto le punte.
    for x in PEAKS:
        for r, mat, z in ((2.7, RED, 0.018), (2.45, CREAM, 0.021), (2.2, RED, 0.024)):
            b.flat(kit.circle(r, 24, x, 0), z, mat)
        b.flat(kit.star(1.9, x, 0), 0.027, CREAM)
    b.finish("Decor")

    b = Batch()
    for x, y in LAMPS:
        b.tube([(x, y, 5.1), (x, y, tent_z(x, y))], 0.02, "plastic_dark", 4, caps=False)
        b.lathe([(0.46, -0.03), (0.48, 0.0), (0.38, 0.16), (0.14, 0.32), (0.08, 0.42)], (x, y, 4.75), "plastic_glossy_yellow", 10)
    for x, y in CAMERAS:  # i pali delle telecamere: la loro piastra sta a 3 m, il telo più su
        top = tent_z(x, y)
        b.tube([(x, y, 3.0), (x, y, top - 0.08), (x, y, top)], (0.03, 0.03, 0.09), "plastic_dark", 4, caps=False)
    for a, c, n in STRINGS:
        b.tube(lerp_string(a, c, 0.55, n), 0.014, "plastic_dark", 3, caps=False)
    b.finish("Lamps")
    b = Batch()
    for x, y in LAMPS:
        b.ball((0.2, 0.2, 0.17), (x, y, 4.75), "emissive_warm", 8, 5)
    for a, c, n in STRINGS:
        for p in lerp_string(a, c, 0.55, n)[1:-1]:
            b.ball((0.075, 0.075, 0.09), (p[0], p[1], p[2] - 0.09), "emissive_warm", 5, 3)
    b.finish("Bulbs")


# Le file di lampadine tra le stelle delle tre punte e, ai due capi, legate in cima ai pali delle telecamere.
END = 18.97
TIE = tent_z(END, 0) - 0.09
STRINGS = [((-END, 0, TIE), (-12.6, 0, 7.7), 8), ((-11.64, 0, 7.7), (-0.48, 0, 7.7), 12),
           ((0.48, 0, 7.7), (11.64, 0, 7.7), 12), ((12.6, 0, 7.7), (END, 0, TIE), 8)]


def fair_facade():
    b = Batch()
    for i in range(0, 20, 2):
        x0, x1 = -20.2 + i * STRIPE, min(-20.2 + (i + 1) * STRIPE, 17.95)
        panel(b, ((x0 + x1) / 2, -15.2), (0, -1), (x1 - x0) / 2, 0.0, 4.0, RED, 0.035)
        a, c = max(x0, -20.0), x1
        panel(b, ((a + c) / 2, -15.0), (0, 1), (c - a) / 2, 0.0, 4.0, RED)
    b.finish("Stripes")


# --- la piazza ----------------------------------------------------------------------------------

def pole(b, x, flag):
    """Pennone a righe, 9,4 m, con la bandiera."""
    b.at(x, -0.25, 0)
    b.lathe([(0.24, 0), (0.24, 0.12), (0.13, 0.22)], (0, 0, 0), GOLD, 8)
    for i in range(9):
        b.lathe([(0.075, 0.2 + i), (0.075, 1.2 + i)], (0, 0, 0), stripe(i), 6, caps=False)
    b.ball((0.18, 0.18, 0.18), (0, 0, 9.32), GOLD, 8, 5)
    b.sheet([[(0.06, 0, 9.0), (0.65, -0.1, 8.9), (1.25, 0.05, 8.72), (1.8, 0, 8.5)],
             [(0.06, 0, 8.0), (0.65, -0.1, 8.12), (1.25, 0.05, 8.3), (1.8, 0, 8.5)]], flag)
    b.at()


def sign(b):
    """L'insegna da luna park: cartello bordeaux con la gobba, stella in cima e ventagli ai lati."""
    def board(grow):
        w, h = 6.5 + grow, 0.8 + grow
        hump = [(math.cos(a) * (2.6 + grow), 0.55 + math.sin(a) * (1.15 + grow)) for a in [math.pi * i / 10 for i in range(11)]]
        return [(-w, -h), (w, -h), (w + 0.25, 0), (w, h)] + [p for p in hump if p[1] > h] + [(-w, h), (-w - 0.25, 0)]

    b.at(0, -0.3, 5.0)
    b.prism(board(0.2), -0.06, 0.1, GOLD, "y", 0.04)
    b.prism(board(0.0), -0.12, -0.04, "fabric_burgundy")
    b.prism(kit.star(0.62, 0, 1.36), -0.24, -0.1, "plastic_glossy_yellow", "y", 0.05)
    for side in (-1, 1):
        for i in range(5):  # mezzo sole a righe
            a0, a1 = -math.pi / 2 + i * math.pi / 5, -math.pi / 2 + (i + 1) * math.pi / 5
            b.prism([(side * 6.7, 0), (side * (6.7 + math.cos(a0) * 1.2), math.sin(a0) * 1.2), (side * (6.7 + math.cos(a1) * 1.2), math.sin(a1) * 1.2)],
                    -0.02, 0.08, (RED, CREAM)[i % 2])
        b.prism(kit.star(0.22, side * 6.2, 0), -0.17, -0.1, "plastic_glossy_yellow")
        b.box((side * 4.5, 0.12, -1.0), (0.16, 0.12, 1.2), GOLD, 0.02)
    b.at()


def sign_bulbs(b):
    b.at(0, -0.3, 5.0)
    spots = [(-6.4 + i * 0.985, s * 0.91) for i in range(14) for s in (-1, 1) if s < 0 or abs(-6.4 + i * 0.985) > 2.7]
    spots += [(math.cos(a) * 2.7, 0.55 + math.sin(a) * 1.26) for a in [math.pi * (i + 0.8) / 9.6 for i in range(9)]]
    for x, z in spots:
        b.ball((0.1, 0.08, 0.1), (x, -0.13, z), "emissive_warm", 6, 4)
    b.at()


def entrance(b):
    """L'ingresso: baldacchino a punta su due pali, tende raccolte e tappeto col bordo d'oro."""
    x = 18.6
    b.at(x, 0, 0)
    b.box((0, -4, 0.045), (1.8, 8, 0.02), "fabric_red")
    for side in (-1, 1):
        b.box((side * 0.8, -4, 0.052), (0.08, 8, 0.02), GOLD)
        px = side * 1.42
        b.lathe([(0.16, 0), (0.16, 0.1), (0.08, 0.16)], (px, -2.3, 0), GOLD, 8)
        for i in range(6):
            b.lathe([(0.065, 0.1 + i * 0.48), (0.065, 0.1 + (i + 1) * 0.48)], (px, -2.3, 0), stripe(i), 6, caps=False)
        b.ball((0.12, 0.12, 0.12), (px, -2.3, 3.05), GOLD, 6, 4)
        # Tenda raccolta di fianco alla porta, stretta in vita dal cordone.
        for i, (z0, w0, z1, w1) in enumerate(((3.0, 0.55, 1.9, 0.4), (1.9, 0.4, 1.3, 0.2), (1.3, 0.2, 0.06, 0.44))):
            rows = []
            for z, w in ((z0, w0), (z1, w1)):
                rows.append([(side * (0.82 + w * t), -0.12 - 0.09 * (j % 2), z) for j, t in enumerate((0, 0.25, 0.5, 0.75, 1.0))])
            b.sheet(rows, "fabric_burgundy", (0, -1, 0))
        b.box((side * 0.93, -0.18, 1.3), (0.28, 0.16, 0.1), GOLD, 0.02)
    # Quattro falde verso la punta, coi soliti smerli.
    apex = (0, -1.2, 4.7)
    corners = [(-1.55, -2.4), (1.55, -2.4), (1.55, -0.08), (-1.55, -0.08)]
    for i in range(4):
        p, q = corners[i], corners[(i + 1) % 4]
        out = ((0, -1), (1, 0), (0, 1), (-1, 0))[i]
        n = 4
        for k in range(n):
            a = [p[j] + (q[j] - p[j]) * k / n for j in (0, 1)]
            c = [p[j] + (q[j] - p[j]) * (k + 1) / n for j in (0, 1)]
            rows = [[(apex[0] + (e[0] - apex[0]) * f, apex[1] + (e[1] - apex[1]) * f, h) for e in (a, c)] for f, h in ((1, 3.0), (0.5, 3.6), (0.03, 4.7))]
            b.sheet(rows, stripe(k + i))
            if i != 2:
                scallop(b, a, c, 3.0, 0.3, stripe(k + i + 1), out)
                scallop(b, c, a, 3.0, 0.3, stripe(k + i + 1), (-out[0], -out[1]))
    b.tube([(0, -1.2, 4.6), (0, -1.2, 5.6)], 0.035, GOLD, 5)
    b.sheet([[(0.03, -1.2, 5.55), (0.7, -1.2, 5.3)], [(0.03, -1.2, 5.05), (0.7, -1.2, 5.3)]], "plastic_glossy_yellow")
    b.at()


def stall(b, x, kind, color):
    """Bancarella 2,4 × 1,2 m col tettuccio a righe: `kind` dice cosa vende."""
    b.at(x, -3.2, 0)
    b.box((0, 0, 0.5), (2.3, 1.1, 0.94), color, 0.04, skip="b")
    for i in range(6):
        b.prism([(-1.15 + i * 0.383, 0.92), (-0.767 + i * 0.383, 0.92), (-0.8 + i * 0.383, 0.72), (-0.958 + i * 0.383, 0.62), (-1.117 + i * 0.383, 0.72)],
                -0.58, -0.545, stripe(i))
    b.prism(kit.star(0.2, 0, 0.34), -0.58, -0.54, "plastic_glossy_yellow")
    b.box((0, 0, 1.0), (2.46, 1.26, 0.08), "wood_light", 0.025)
    for sx in (-1.1, 1.1):
        for sy in (-0.5, 0.5):
            b.box((sx, sy, 1.62), (0.07, 0.07, 1.2), CREAM, skip="bt")
    n = 8
    for i in range(n):
        x0, x1 = -1.36 + i * 2.72 / n, -1.36 + (i + 1) * 2.72 / n
        b.sheet([[(t, y, z) for t in (x0, x1)] for y, z in ((-0.86, 2.22), (-0.45, 2.5), (0, 2.6), (0.45, 2.5), (0.86, 2.22))], (color if i % 2 else CREAM))
        for y in (-0.86, 0.86):
            b.sheet([[(x0, y, 2.22), (x1, y, 2.22)], [(x0 + 0.05, y, 2.06), (x1 - 0.05, y, 2.06)], [(x0 + 0.13, y, 2.0), (x1 - 0.13, y, 2.0)]],
                    CREAM if i % 2 else color)
    if kind == "popcorn":
        b.box((0, 0.05, 1.12), (0.9, 0.7, 0.16), "plastic_red", 0.02)
        b.box((0, 0.05, 1.78), (0.96, 0.76, 0.14), "plastic_red", 0.03)
        for sx in (-0.42, 0.42):
            for sy in (-0.27, 0.37):
                b.box((sx, sy, 1.46), (0.05, 0.05, 0.54), GOLD, skip="bt")
        b.ball((0.38, 0.28, 0.24), (0, 0.05, 1.24), "plastic_glossy_cream", 8, 5)
        for i in range(4):
            px = (-0.95, -0.66, 0.66, 0.95)[i]
            b.lathe([(0.09, 0), (0.13, 0.3)], (px, -0.25, 1.04), stripe(i), 6)
            b.ball((0.15, 0.15, 0.1), (px, -0.25, 1.36), "plastic_glossy_yellow", 6, 4)
    elif kind == "cards":
        for i in range(6):
            px = -0.9 + i * 0.36
            b.box((px, -0.1, 1.27), (0.3, 0.03, 0.42), FLAGS[i % 4], rot=(-18, 0, 0))
            b.box((px, -0.118, 1.27), (0.2, 0.02, 0.26), "paper_white", rot=(-18, 0, 0))
        for i in range(3):
            b.box((-0.7 + i * 0.7, 0.32, 1.2), (0.5, 0.34, 0.34), FLAGS[(i + 1) % 4], 0.02)
        for i in range(4):
            b.box((-0.75 + i * 0.5, -0.42, 1.07), (0.34, 0.22, 0.05), FLAGS[(i + 2) % 4])
    elif kind == "balloons":
        b.box((0, 0.1, 1.2), (0.4, 0.4, 0.34), "plastic_blue", 0.03)
        for i in range(8):
            a = i * math.pi / 4
            r, z = (0.75, 3.15) if i % 2 else (0.4, 3.55)
            px, py = math.cos(a) * r, 0.1 + math.sin(a) * r * 0.8
            b.ball((0.27, 0.27, 0.32), (px, py, z), FLAGS[i % 4] if i % 3 else "plastic_red", 7, 5)
            b.tube([(px, py, z - 0.3), (px * 0.3, 0.1, 2.5)], 0.01, "paper_white", 3, caps=False)
        for i in range(3):
            b.ball((0.14, 0.14, 0.17), (-0.85 + i * 0.85 + (0.12 if i == 1 else 0), -0.3, 1.22), FLAGS[i], 6, 4)
    elif kind == "candy":
        for i in range(5):
            px = -0.84 + i * 0.42
            b.lathe([(0.012, 0), (0.05, 0.28)], (px, -0.2, 1.04), "paper_cream", 5)
            b.ball((0.19, 0.17, 0.23), (px, -0.2, 1.5), ("fabric_pink", "plaster_sky")[i % 2], 7, 5)
        b.lathe([(0.34, 0), (0.42, 0.22), (0.36, 0.24)], (-0.5, 0.3, 1.04), "paint_steel", 10)
        for i, mat in enumerate(("plastic_red", "plastic_glossy_yellow", "plastic_green")):
            b.lathe([(0.12, 0), (0.12, 0.3)], (0.2 + i * 0.32, 0.3, 1.04), "glass_clear", 8)
            b.lathe([(0.1, 0.01), (0.1, 0.2)], (0.2 + i * 0.32, 0.3, 1.04), mat, 6)
            b.lathe([(0.13, 0.29), (0.13, 0.35)], (0.2 + i * 0.32, 0.3, 1.04), GOLD, 8)
    else:  # il tiro a segno
        for i in range(3):
            for r, d, mat in ((0.3, 0.32, RED), (0.21, 0.3, "paper_white"), (0.11, 0.28, RED)):
                b.lathe([(r, 0.0), (r, 0.06)], (-0.72 + i * 0.72, d, 1.46), mat, 12, "y")
        for i in range(6):
            level, k = (0, i) if i < 3 else (1, i - 3) if i < 5 else (2, 0)
            b.lathe([(0.08, 0), (0.08, 0.17)], (-0.8 + k * 0.18 + level * 0.09, -0.28, 1.04 + level * 0.175), FLAGS[i % 4], 7)
        for i in range(3):
            b.ball((0.08, 0.08, 0.08), (0.5 + i * 0.2, -0.32, 1.12), "plastic_red", 6, 4)
    b.at()


STALLS = ((-15.0, "balloons", "plastic_blue"), (-10.5, "popcorn", "plastic_red"), (-6.0, "cards", "plastic_green"),
          (6.0, "candy", "plastic_pink"), (10.5, "target", "plastic_glossy_yellow"))


def fair_front():
    b = Batch()
    for i in range(20):
        x0 = -20.2 + i * STRIPE
        scallop(b, (x0, -0.08), (x0 + STRIPE, -0.08), 4.04, 0.9, CREAM if stripe(i) == RED else RED, (0, -1), GOLD)
    b.box((0, -0.06, 4.04), (40.4, 0.14, 0.12), GOLD, 0.02)
    for x, flag in ((-20, "plastic_blue"), (-10, "plastic_pink"), (10, "plastic_glossy_yellow"), (20, "plastic_blue")):
        pole(b, x, flag)
    entrance(b)
    sign(b)
    # Le ghirlande dai pennoni all'insegna.
    for side in (-1, 1):
        b.bunting((side * 20, -0.25, 9.0), (side * 10, -0.25, 9.0), 1.3, 12, FLAGS, 0.55)
        b.bunting((side * 10, -0.25, 9.0), (side * 6.6, -0.35, 6.0), 0.5, 6, FLAGS, 0.5, 1)
    b.finish("Front")
    b = Batch()
    sign_bulbs(b)
    b.finish("SignBulbs")
    b = Batch()
    for x, kind, color in STALLS:
        stall(b, x, kind, color)
    stalls = b.finish("Stalls")
    for i, (x, _, _) in enumerate(STALLS):
        kit.body(stalls, "Stall%d" % i, (2.46, 1.26, 2.6), (x, -3.2, 1.3))


if __name__ == "__main__":
    pipeline.build_all([fair_interior, fair_facade, fair_front], BUDGET)
