"""Le illustrazioni del set base, Mostri del Condominio (#228): i luoghi e una riga per ogni carta.

    blender -b --factory-startup -P blender/cards/set_con.py -- <cartella> 51 97 113
    uv run --with pillow blender/cards/finish.py <cartella> assets/cards/set_con 51 97 113

I numeri sono quelli stampati sulle carte (da 1 a 120). Ogni luogo ha il pavimento a z = 0 e il mostro
in piedi verso (0, 0, 0), che guarda -Y. La scena segue il titolo della carta: "dell'Assemblea" è alla
riunione, "col Citofono Rotto" ce l'ha col citofono.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
import ink_kit as k  # noqa: E402
from ink_kit import V, ball, box, empty, flat, lathe, tube  # noqa: E402
from monsters import INK, monster  # noqa: E402

PAPER = "fffaf0"


# ---------------------------------------------------------------- pezzi comuni

def wall(y=1.6, high="f3dfb8", low="7fa38c", line="b5583c", at=1.7):
    box("intonaco", (16, 0.2, 14), flat(high), (0, y + 0.12, 6), bevel=0.01)
    box("smalto", (16, 0.2, at), flat(low), (0, y + 0.06, at / 2), bevel=0.004)
    box("riga", (16, 0.06, 0.08), flat(line), (0, y - 0.04, at + 0.02), bevel=0.01)
    box("zoccolo", (16, 0.08, 0.24), flat("8f8478"), (0, y - 0.05, 0.12), bevel=0.015)


def floor(a="d9b48a", b="b98d66", y1=1.6, size=0.9):
    for i in range(-6, 7):
        for j in range(9):
            box("mattonella", (size - 0.02, size - 0.02, 0.1), flat(a if (i + j) % 2 else b), (i * size, y1 - (j + 0.5) * size, -0.05), bevel=0.012)


def letter(at, rot=(0, 0, 0), size=1.0, stamp="e2483c"):
    t = empty(at, rot, size)
    box("lettera", (0.62, 0.03, 0.4), flat(PAPER), parent=t, bevel=0.01)
    box("bollo", (0.11, 0.035, 0.13), flat(stamp), (0.21, -0.004, 0.09), parent=t, bevel=0.005)
    for z in (0.02, -0.06):
        box("scritta", (0.24, 0.035, 0.022), flat("8a86a0"), (-0.12, -0.004, z), parent=t, bevel=0.003)


def bulb(at, on=True):
    x, y, z = at
    tube("filo", [(x, y, z + 0.3, 0.025), (x, y, z + 6, 0.025)], flat(INK), per=2, seg=6)
    lathe("portalampada", [(0, 0.12), (0.1, 0.12), (0.1, 0.34), (0, 0.34)], flat("5a5468"), at)
    ball("lampadina", (x, y, z - 0.08), (0.2, 0.2, 0.25), flat("fff2a0", glow=1))


def handset(at, rot, size=1.0):
    t = empty(at, rot, size)
    black = flat("2c2838", coat=0.8)
    tube("cornetta", [(0, 0, -0.5, 0.1), (0, 0.1, 0, 0.1), (0, 0, 0.5, 0.1)], black).parent = t
    for z in (-0.52, 0.52):
        lathe("padiglione", [(0, 0), (0.2, 0), (0.22, 0.12), (0.13, 0.22), (0, 0.22)], black, (0, 0, z), (90, 0, 0), parent=t)


def cord(points, turns=26, r=0.075):
    """Il filo a molla della cornetta."""
    line = k.curve([(*p, 0.02) for p in points], 40)
    out = []
    for i, p in enumerate(line):
        a = i / len(line) * turns * math.tau
        out.append((p[0] + r * math.cos(a), p[1], p[2] + r * math.sin(a), 0.026))
    tube("filo", out, flat("2c2838", coat=0.4), per=3, seg=6)


def sparks(at, size=1.0, seed=3):
    rng = random.Random(seed)
    for a in (150, 95, 40, 205, -25, 260):
        d = V((math.cos(math.radians(a)), -0.1, math.sin(math.radians(a))))
        n = V((-d.z, 0, d.x)) * rng.choice((-0.12, 0.12))
        o = V(at)
        tube("scintilla", [(*(o + d * 0.3 * size), 0.07 * size), (*(o + (d * 0.55 + n) * size), 0.085 * size), (*(o + d * 1.0 * size), 0.01)], flat("fff04a", glow=1), per=1, seg=6)


# ---------------------------------------------------------------- i luoghi

def cassette():
    """L'androne con le cassette della posta."""
    wall(high="f6e3b6", low="6f9fb0", line="c9603c")
    floor("efd9b4", "a8705a")
    box("quadro", (5.4, 0.3, 2.9), flat("6b5a70"), (0.2, 1.45, 4.55), bevel=0.05)
    rng = random.Random(8)
    for i in range(5):
        for j in range(4):
            x, z = -1.9 + i * 1.05, 3.5 + j * 0.7
            c = flat(rng.choice(["c9cfdf", "b9c2d6", "d6dae6", "e8b63a"]), coat=0.5)
            box("cassetta", (0.96, 0.16, 0.62), c, (x, 1.24, z), bevel=0.03)
            box("fessura", (0.56, 0.05, 0.07), flat(INK), (x, 1.15, z + 0.15), bevel=0.01)
            box("nome", (0.42, 0.04, 0.12), flat(PAPER), (x - 0.1, 1.15, z - 0.12), bevel=0.01)
            ball("serratura", (x + 0.33, 1.15, z - 0.12), 0.045, flat("5a5468"))
            if rng.random() < 0.3:
                letter((x, 1.0, z + 0.2), (rng.uniform(40, 70), 0, rng.uniform(-12, 12)), 0.8)
    for x, y, r in ((-2.3, -1.4, 20), (1.9, -1.8, -35), (2.5, -0.6, 60)):
        letter((x, y, 0.04), (90, 0, r), 1.1)


def cortile():
    """Il cortile coi bidoni: il mostro sta in quello di mezzo."""
    wall(high="e79a6c", low="c4704c", line="8d4632", at=1.2)
    rng = random.Random(2)
    for _ in range(26):
        box("mattone", (0.62, 0.06, 0.24), flat(rng.choice(["d8825a", "f0ab7e"])), (round(rng.uniform(-6, 6)) * 0.68, 1.6, 1.6 + rng.randrange(18) * 0.3), bevel=0.02)
    for x in (-2.3, 2.4):
        box("telaio", (1.5, 0.2, 1.9), flat("fff3da"), (x, 1.55, 5.6), bevel=0.04)
        box("vetro", (1.2, 0.1, 1.6), flat("ffe27a" if x > 0 else "6fa9c9", glow=1 if x > 0 else 0), (x, 1.46, 5.6), bevel=0.02)
        box("davanzale", (1.8, 0.4, 0.14), flat("fff3da"), (x, 1.4, 4.6), bevel=0.03)
    floor("b9b3bd", "a29ba9", size=1.3)
    for x, c, dark in ((-2.75, "4a90d9", "2f66a8"), (2.8, "f2c230", "c08a18")):
        bin_(x, 0.5, c, dark, 1.0)
        box("coperchio", (1.75, 1.5, 0.2), flat(dark, coat=0.3), (x, 0.5, 2.22), (6, 0, 0), bevel=0.07)
    bin_(0, 0, "4fae5c", "2f7d42", 1.3)
    ball("sacco", (-1.9, -1.35, 0.42), (0.62, 0.5, 0.5), flat("4a4560", coat=0.6))
    tube("nodo", [(-1.9, -1.35, 0.85, 0.12), (-1.85, -1.35, 1.1, 0.05), (-1.7, -1.4, 1.2, 0.14)], flat("4a4560", coat=0.6))
    # la lisca e la buccia
    bone = flat(PAPER)
    t = empty((1.75, -1.7, 0.1), (90, 0, -20), 1.1)
    tube("lisca", [(-0.6, 0, 0, 0.04), (0.5, 0, 0, 0.04)], bone, per=2).parent = t
    for x in (-0.3, -0.05, 0.2):
        tube("spina", [(x, 0, -0.24, 0.03), (x + 0.06, 0, 0, 0.035), (x, 0, 0.24, 0.03)], bone, per=3).parent = t
    ball("testa", (0.66, 0, 0), (0.22, 0.06, 0.2), bone).parent = t


def bin_(x, y, color, dark, s):
    body, trim = flat(color, coat=0.4), flat(dark, coat=0.3)
    o = lathe("bidone", [(0, 0.2), (0.82, 0.2), (1.02, 1.9), (0, 1.9)], body, (x, y, 0), (0, 0, 45), seg=4)
    o.data.shade_flat()
    o.scale = (s, s, s)
    o = lathe("orlo", [(0.9, 1.84), (1.14, 1.84), (1.14, 2.04), (0.9, 2.04), (0.9, 1.84)], trim, (x, y, 0), (0, 0, 45), seg=4)
    o.data.shade_flat()
    o.scale = (s, s, s)
    for q in (-0.5, 0.5):
        lathe("ruota", [(0, -0.09), (0.2, -0.09), (0.2, 0.09), (0, 0.09)], flat("3a3448"), (x + q * s, y - 0.58 * s, 0.2), (0, 90, 0), seg=24)


def cantina():
    """La cantina con la caldaia."""
    wall(high="a7a0c8", low="8880ad", line="5d5680", at=1.0)
    rng = random.Random(5)
    for _ in range(30):
        box("pietra", (rng.uniform(0.5, 0.9), 0.06, 0.32), flat(rng.choice(["978fbb", "b8b1d6"])), (rng.uniform(-5, 5), 1.6, 1.4 + rng.randrange(16) * 0.38), bevel=0.05)
    floor("8d879e", "7a748c", size=1.3)
    red, iron = flat("d9553c", coat=0.5), flat("6a6484", coat=0.4)
    lathe("caldaia", [(0, 0.3), (0.9, 0.3), (1.0, 0.5), (1.0, 3.2), (0.8, 3.6), (0, 3.7)], red, (2.35, 0.85, 0))
    for z in (0.95, 2.95):
        lathe("fascia", [(0.98, z), (1.06, z), (1.06, z + 0.16), (0.98, z + 0.16), (0.98, z)], iron, (2.35, 0.85, 0))
    lathe("sportello", [(0, 0), (0.46, 0), (0.46, 0.12), (0, 0.12)], iron, (2.05, -0.15, 1.65), (90, 0, -16))
    lathe("fuoco", [(0, 0), (0.32, 0), (0.32, 0.05), (0, 0.05)], flat("ffb02e", glow=1), (2.02, -0.27, 1.65), (90, 0, -16))
    lathe("manometro", [(0, 0), (0.26, 0), (0.26, 0.1), (0, 0.1)], flat(PAPER), (2.05, -0.12, 2.62), (90, 0, -16))
    tube("lancetta", [(2.03, -0.24, 2.6, 0.03), (2.16, -0.21, 2.76, 0.015)], flat("e2382e"), per=2, seg=6)
    pipe = flat("d9a04a", coat=0.6)
    tube("tubo", [(2.35, 0.9, 3.5, 0.19), (2.35, 0.95, 5.2, 0.19), (1.9, 1.0, 5.7, 0.19), (-1, 1.0, 5.75, 0.19), (-6, 1.0, 5.7, 0.19)], pipe)
    tube("tubo", [(-6, 1.2, 5.1, 0.13), (6, 1.2, 5.15, 0.13)], flat("7fb0c9", coat=0.5))
    for x in (-2.6, 0.4):
        lathe("giunto", [(0, -0.16), (0.28, -0.16), (0.28, 0.16), (0, 0.16)], iron, (x, 1.0, 5.75), (0, 90, 0))
    box("mensola", (2.3, 0.6, 0.12), flat("a8693c"), (-2.6, 1.25, 3.1), bevel=0.02)
    for x, c, h in ((-3.35, "e2563a", 0.62), (-2.8, "f2c230", 0.5), (-2.25, "6fb04a", 0.66), (-1.75, "e2563a", 0.46)):
        lathe("barattolo", [(0, 0), (0.22, 0), (0.24, h - 0.1), (0.17, h), (0, h)], flat(c, coat=0.8), (x, 1.15, 3.16))
        lathe("tappo", [(0, h), (0.2, h), (0.2, h + 0.1), (0, h + 0.1)], flat(PAPER), (x, 1.15, 3.16))
    web = flat("e8e4f4")
    for a in (0, 22, 45, 68, 90):
        d = V((math.cos(math.radians(a)), 0, -math.sin(math.radians(a))))
        tube("ragnatela", [(-3.1, 1.4, 7.0, 0.015), (*(V((-3.1, 1.4, 7.0)) + d * 1.7), 0.015)], web, per=1, seg=5)
    bulb((0.95, 0.2, 6.5))


def balcone():
    """Il balcone visto da fuori: gerani, panni stesi, il palazzo di fronte."""
    box("cielo", (30, 0.1, 24), flat("8fd2f0", glow=1), (0, 9, 6), bevel=0.01)
    for x, z, s in ((-3.2, 8.4, 1.0), (2.6, 9.3, 0.8)):
        for dx, r in ((-0.9, 0.55), (0, 0.8), (0.9, 0.6)):
            ball("nuvola", (x + dx * s, 8.6, z + r * 0.3), r * s, flat("ffffff", glow=1))
    box("palazzo", (16, 0.3, 9.6), flat("f0a878"), (1, 6, 1.5), bevel=0.02)
    box("tetto", (16.6, 0.8, 0.4), flat("c9603c"), (1, 5.8, 6.4), bevel=0.05)
    for i in range(-3, 5):
        for j in range(3):
            x, z = i * 1.75 + 0.3, 0.4 + j * 2.1
            box("telaio", (1.0, 0.1, 1.4), flat("fff3da"), (x, 5.8, z), bevel=0.02)
            box("vetro", (0.76, 0.1, 1.16), flat("ffe27a" if (i * 3 + j) % 4 == 0 else "5f8fb8", glow=1 if (i * 3 + j) % 4 == 0 else 0), (x, 5.74, z), bevel=0.02)
            box("persiana", (0.36, 0.08, 1.4), flat("4f9a6a"), (x - 0.72, 5.74, z), bevel=0.02)
    box("soletta", (16, 2.6, 0.3), flat("e9dcc4"), (0, 0.3, -0.15), bevel=0.03)
    box("fronte", (16, 0.14, 0.5), flat("f6ecd8"), (0, -1.05, -0.2), bevel=0.03)
    iron = flat("3f5a52", coat=0.4)
    tube("ringhiera", [(-8, -0.95, 1.75, 0.1), (8, -0.95, 1.75, 0.1)], iron, per=2)
    tube("ringhiera", [(-8, -0.95, 0.2, 0.06), (8, -0.95, 0.2, 0.06)], iron, per=2)
    for i in range(-11, 12):
        x = i * 0.36
        tube("ferro", [(x, -0.95, 0.2, 0.035), (x, -0.95, 1.75, 0.035)], iron, per=2, seg=8)
    for x, c in ((-2.5, "f0406a"), (2.55, "ff7a2e")):
        box("fioriera", (1.5, 0.5, 0.42), flat("c9683c"), (x, -1.3, 1.62), bevel=0.05)
        rng = random.Random(int(x * 10))
        for i in range(13):
            ball("foglia", (x + rng.uniform(-0.72, 0.72), -1.3 + rng.uniform(-0.25, 0.2), 1.92 + rng.uniform(0, 0.22)), (0.2, 0.16, 0.13), flat("4fa84a"), (0, rng.uniform(-40, 40), 0))
        for i in range(7):
            ball("fiore", (x - 0.66 + i * 0.22, -1.42 + rng.uniform(-0.1, 0.1), 2.16 + rng.uniform(0, 0.24)), 0.13, flat(c))
    # panni stesi
    tube("corda", [(-6, 0.9, 6.3, 0.025), (0, 0.9, 6.0, 0.025), (6, 0.9, 6.3, 0.025)], flat(PAPER), seg=6)
    for x, c, w, h in ((-2.5, "f2c230", 0.95, 1.2), (-1.25, PAPER, 0.62, 0.75), (1.35, "e2563a", 0.62, 0.95), (2.45, "7fd0e8", 1.0, 1.25)):
        box("panno", (w, 0.06, h), flat(c), (x, 0.88, 6.08 - h / 2), (0, random.Random(x).uniform(-4, 4), 0), bevel=0.03)
        for q in (-0.35, 0.35):
            box("molletta", (0.07, 0.12, 0.2), flat("c98a3c"), (x + q * w, 0.86, 6.12), bevel=0.015)


def riunione():
    """La riunione di condominio."""
    wall(high="cfe3c4", low="b98a5a", line="7d5230", at=1.9)
    floor("d8c0a0", "c4a884")
    box("lavagna", (4.7, 0.12, 2.5), flat("a8693c"), (0.25, 1.5, 4.95), bevel=0.04)
    box("foglio", (4.4, 0.1, 2.2), flat(PAPER), (0.25, 1.44, 4.95), bevel=0.02)
    pen, red = flat("3f66c9"), flat("e2382e")
    rng = random.Random(9)
    for j in range(4):
        z = 5.72 - j * 0.42
        tube("punto", [(-1.65, 1.36, z, 0.05), (-1.55, 1.36, z, 0.05)], red, per=2, seg=6)
        n = rng.randint(9, 14)
        tube("riga", [(-1.35 + i * 0.21, 1.36, z + rng.uniform(-0.07, 0.07), 0.03) for i in range(n)], pen, per=4, seg=6)
    for a, b in (((-1.4, 4.62), (1.2, 5.2)), ((-1.3, 5.2), (1.3, 4.6))):
        tube("no", [(a[0], 1.33, a[1], 0.045), (b[0], 1.33, b[1], 0.045)], red, per=2, seg=6)
    for x in (-2.9, 2.9):
        box("schienale", (1.0, 0.12, 0.8), flat("e2763a", coat=0.4), (x, 0.7, 2.3), bevel=0.08)
        for q in (-0.4, 0.4):
            tube("gamba", [(x + q, 0.75, 0, 0.04), (x + q, 0.75, 2.4, 0.04)], flat("6a6484"), per=2, seg=8)
    box("tavolo", (7.5, 1.5, 0.18), flat("c98a4c", coat=0.5), (0, -1.5, 1.45), bevel=0.05)
    box("fronte", (7.2, 0.12, 1.4), flat("a8693c"), (0, -1.9, 0.7), bevel=0.02)
    for x, y, r in ((-1.75, -1.75, 14), (-1.35, -1.5, -22), (1.9, -1.8, -9)):
        t = empty((x, y, 1.56), (0, 0, r))
        box("verbale", (0.72, 0.95, 0.02), flat(PAPER), parent=t, bevel=0.005)
        for q in range(5):
            box("testo", (0.5, 0.05, 0.02), flat("8a86a0"), (0, 0.3 - q * 0.14, 0.012), parent=t, bevel=0.002)


def citofono(broken=False):
    """Il portone col citofono."""
    wall(high="f0c08a", low="a8475a", line="6b2c3c")
    floor("e6d2b5", "8f6a78")
    box("portone", (2.3, 0.2, 6.2), flat("3f7d6a", coat=0.4), (-2.9, 1.5, 3.1), bevel=0.05)
    box("vetro", (1.5, 0.1, 3.4), flat("a9e0e6", coat=0.6), (-2.9, 1.38, 4.1), bevel=0.04)
    for z in (3.2, 4.3, 5.2):
        box("traversa", (1.6, 0.1, 0.09), flat("2f5f50"), (-2.9, 1.32, z), bevel=0.01)
    ball("pomolo", (-1.95, 1.25, 2.5), 0.14, flat("f0b93a", coat=0.8))
    # il citofono, enorme
    t = empty((1.85, 1.35, 4.1), (0, 9 if broken else 0, 0))
    box("piastra", (2.0, 0.26, 3.9), flat("b4bccf", coat=0.6), parent=t, bevel=0.08)
    for q in range(6):
        box("griglia", (1.1, 0.06, 0.07), flat(INK), (0, -0.14, 1.62 - q * 0.13), parent=t, bevel=0.01)
    for j in range(5):
        for i in (-1, 1):
            x, z = i * 0.48, 0.55 - j * 0.5
            box("targhetta", (0.52, 0.05, 0.28), flat(PAPER), (x - 0.14, -0.14, z), parent=t, bevel=0.02)
            box("nome", (0.34, 0.03, 0.04), flat("8a86a0"), (x - 0.14, -0.17, z), parent=t, bevel=0.003)
            lit = (i + j) % 3 == 0
            lathe("tasto", [(0, 0), (0.13, 0), (0.12, 0.08), (0, 0.1)], flat("ff5a2e" if lit else "ffd23a", glow=1 if lit else 0, coat=0.4), (x + 0.3, -0.13, z), (90, 0, 0), seg=20, parent=t)


def scale():
    """La rampa delle scale: il mostro sta sul pianerottolo, i gradini salgono dietro."""
    wall(y=3.0, high="f2e2c0", low="6f8fb0")
    floor("e6d2b5", "9a5f4d", y1=3.0)
    marble, riser = flat("f1ece2", coat=0.4), flat("b9a58c")
    for i in range(13):
        x, z = -2.9 + i * 0.52, (i + 1) * 0.36
        box("alzata", (0.54, 1.7, z), riser, (x + 0.02, 2.1, z / 2), bevel=0.01)
        box("pedata", (0.64, 1.8, 0.09), marble, (x, 2.08, z), bevel=0.03)
        tube("ferro", [(x, 1.24, z, 0.035), (x, 1.24, z + 1.2, 0.035)], flat("3a3448"), per=2, seg=8)
        ball("nodo", (x, 1.24, z + 0.65), (0.075, 0.075, 0.1), flat("e8b23c", coat=0.6))
    rail = lambda x: (x, 1.24, (x + 2.9) * 0.692 + 1.6)  # noqa: E731
    tube("corrimano", [(*rail(-3.2), 0.1), (*rail(1), 0.1), (*rail(4.5), 0.1)], flat("9a4a26", coat=0.7))
    # il cartello che spiega tutto
    t = empty((-1.75, 2.85, 5.0), (0, -5, 0))
    box("cartello", (1.9, 0.08, 1.35), flat(PAPER), parent=t, bevel=0.02)
    box("ascensore", (0.62, 0.05, 0.8), flat("8a94ac"), (-0.45, -0.05, 0), parent=t, bevel=0.02)
    box("porte", (0.03, 0.05, 0.8), flat(INK), (-0.45, -0.08, 0), parent=t, bevel=0.005)
    for s in (1, -1):
        tube("croce", [(-0.88, -0.12, s * 0.48, 0.05), (-0.02, -0.12, -s * 0.48, 0.05)], flat("e2382e"), per=2, seg=8).parent = t
    for z in (0.25, 0.05, -0.15):
        box("scritta", (0.6, 0.05, 0.06), flat("8a86a0"), (0.5, -0.05, z), parent=t, bevel=0.005)


def shopping(at, seed=1):
    """La borsa della spesa."""
    x, y, z = at
    box("borsa", (0.95, 0.55, 0.95), flat("d9a35c"), (x, y, z), (0, 0, 6), bevel=0.05)
    green, bread = flat("5fb04a"), flat("e8a850")
    for q in (-0.25, 0.0, 0.22):
        tube("sedano", [(x + q, y, z + 0.3, 0.07), (x + q * 1.4, y - 0.05, z + 0.85, 0.05)], green, per=2, seg=8)
        ball("foglia", (x + q * 1.5, y - 0.05, z + 0.95), (0.16, 0.12, 0.17), green)
    tube("pane", [(x + 0.3, y + 0.1, z + 0.2, 0.13), (x + 0.5, y + 0.05, z + 1.15, 0.11)], bread, per=2)


# ---------------------------------------------------------------- le carte

def card_8():
    """Tafognac col Citofono Rotto: schiaccia tutti i tasti e si tappa un orecchio."""
    citofono()
    yield
    monster((-0.45, -0.1, 0), 3.5, 2.5, "patata", "salvia", eyes=((0, 0.28, 0.5),), open_=0.55, tilt=12, look=(0.45, -1, 0.1), iris="c9761f",
            mouth="storta", head=("orecchie",), hands=((1, (1.35, 0.6, 3.75), "punta", 0.5), (-1, (-1.95, -0.75, 2.5), "aperta", 0.42)), hat="cassetta")
    return dict(target=(0.1, 0, 2.5), lens=77)


def card_22():
    """Polmbamino senza Ascensore: con la spesa, davanti a tutte quelle scale."""
    scale()
    shopping((1.55, -0.75, 0.52))
    yield
    monster((-0.35, -0.2, 0), 3.0, 2.8, "uovo", "malva", spots="viola", eyes=((-0.28, 0.32, 0.4), (0.3, 0.36, 0.33)), open_=0.62, tilt=-16, look=(0.1, -1, 0.35),
            mouth="grande", mouth_w=0.36, mouth_h=0.2, mouth_v=-0.3, head=("spine",), hands=((1, (1.35, -0.8, 1.42), "presa", 0.42), (-1, (-1.75, -0.7, 0.95), "aperta", 0.4)))
    return dict(target=(0.15, 0, 2.2), lens=80)


def card_51():
    """Zumruzilla il Brontolone: brontola dal balcone."""
    balcone()
    yield
    monster((0, 0.15, 0.0), 4.5, 2.7, "fagiolo", "salvia", spots="ocra", eyes=((-0.32, 0.22, 0.42), (0.32, 0.22, 0.42)), open_=0.5, tilt=24, look=(0.1, -1, -0.25), iris="d9442e",
            mouth="broncio", mouth_v=-0.42, mouth_w=0.6, nose="1c6472", hands=((1, (1.0, -1.05, 1.88), "presa", 0.52), (-1, (-1.0, -1.05, 1.88), "presa", 0.52)), hat="geranio")
    return dict(eye_at=(-0.8, -11.5, 2.2), target=(0, 0, 3.3))


def card_64():
    """Patccozilla dell'Assemblea: chiede la parola, con quattro mani."""
    riunione()
    yield
    monster((0, 0, 0), 4.6, 2.5, "torre", "ocra", spots="mattone", coat="strisce", eyes=((-0.42, 0.28, 0.28), (0.02, 0.42, 0.36), (0.44, 0.26, 0.28)), iris="7a3fd0",
            mouth="grande", mouth_w=0.55, mouth_h=0.3, mouth_v=-0.42, head=("antenne",), legs=False,
            hands=((1, (1.85, -0.5, 4.5), "aperta", 0.55), (-1, (-1.85, -0.45, 4.0), "aperta", 0.55), (1, (1.25, -1.35, 1.75), "presa", 0.38), (-1, (-0.95, -1.35, 1.75), "presa", 0.38)))
    return dict(target=(0.05, 0, 3.35))


def card_89():
    """Sgrarunocchio senza Ascensore: stremato sul primo gradino."""
    scale()
    yield
    monster((0.1, -0.2, 0), 3.9, 2.2, "pera", "mattone", spots="ocra", lean=-0.25, eyes=((-0.42, 0.3, 0.36), (0.42, 0.3, 0.36)), open_=0.42, tilt=-14, look=(0, -1, -0.1), iris="2f9f5a",
            mouth="grande", mouth_w=0.6, mouth_h=0.34, mouth_v=-0.42, head=("corna",), hands=((1, (1.75, 0.9, 3.35), "presa", 0.52), (-1, (-1.55, -0.95, 1.2), "aperta", 0.48)), hat="zerbino")
    return dict(target=(0.2, 0, 2.7), lens=75)


def card_97():
    """Blaccognac il Brontolone: gli hanno sbagliato la differenziata."""
    cortile()
    yield
    monster((0, 0.05, 1.55), 3.7, 2.05, "uovo", "malva", coat="pelo", eyes=((-0.34, 0.34, 0.34), (0.34, 0.34, 0.34)), open_=0.48, tilt=26, look=(0, -1, -0.05), iris="2f9f5a",
            mouth="grande", mouth_w=0.62, mouth_h=0.22, mouth_v=-0.26, head=("corna",), legs=False, hands=((1, (1.95, -0.7, 4.2), "aperta", 0.5), (-1, (-1.35, -1.0, 2.75), "presa", 0.45)))
    ball("banana", (0.35, -0.25, 5.17), (0.3, 0.24, 0.14), flat("ffd23a"))
    for a in (-30, 40, 160, 230):
        d = V((math.cos(math.radians(a)), math.sin(math.radians(a)) * 0.8, 0))
        p = V((0.35, -0.25, 5.25))
        tube("buccia", [(*p, 0.13), (*(p + d * 0.42 + V((0, 0, 0.02))), 0.11), (*(p + d * 0.68 + V((0, 0, -0.3))), 0.04)], flat("ffd23a"), squash=0.5)
    return dict(target=(0.05, 0, 3.2))


def card_105():
    """Morldo dell'Assemblea: l'amministratore, con la campanella."""
    riunione()
    yield
    monster((0, 0, 0.55), 4.5, 3.0, "fagiolo", "viola", eyes=((-0.3, 0.36, 0.42), (0.3, 0.36, 0.42)), open_=0.7, tilt=18, iris="e8a81a",
            mouth="grande", mouth_w=0.6, mouth_h=0.3, mouth_v=-0.24, head=("ciuffo",), legs=False,
            hands=((1, (1.85, -0.9, 3.55), "presa", 0.5), (-1, (-1.2, -1.45, 1.85), "presa", 0.45)))
    gold = flat("f7c23a", coat=0.9)
    t = empty((1.95, -1.1, 3.95), (0, 24, 0), 1.15)
    tube("manico", [(0, 0, -0.45, 0.08), (0, 0, 0.1, 0.08)], flat("9a4a26", coat=0.5), per=2).parent = t
    lathe("campanella", [(0, 0.1), (0.14, 0.12), (0.2, 0.4), (0.36, 0.66), (0.4, 0.78), (0.3, 0.78), (0, 0.5)], gold, parent=t)
    ball("battaglio", (0, 0, 0.8), 0.11, flat("9a4a26"), ).parent = t
    for a in (35, 60, 85):
        d = V((math.cos(math.radians(a)), 0, math.sin(math.radians(a))))
        p = V((2.05, -1.2, 4.35))
        tube("din", [(*(p + d * 0.85), 0.05), (*(p + d * 1.15), 0.05)], flat("ffd23a", glow=1), per=2, seg=8)
    # occhiali e cravatta da amministratore
    tie = flat("e2382e", coat=0.3)
    tube("cravatta", [(0, -1.08, 2.36, 0.15), (0, -1.1, 2.22, 0.08), (0.03, -1.12, 1.9, 0.2), (0.0, -1.12, 1.6, 0.2)], tie, squash=0.5)
    return dict(target=(0.2, 0, 3.5))


def card_113():
    """Trurupone col Citofono Rotto: cinque occhi, tre cornette, nessuno risponde."""
    citofono(broken=True)
    sparks((2.0, 0.6, 5.4), 1.1)
    yield
    monster((-0.3, -0.3, 0), 4.7, 2.9, "patata", "mattone", spots="ocra", eyes=((-0.45, 0.2, 0.3), (0.0, 0.28, 0.42), (0.46, 0.18, 0.3), (-0.26, 0.62, 0.24), (0.28, 0.62, 0.24)), open_=0.95, iris="1f8fd0", pupil=0.3,
            mouth="grande", mouth_w=0.66, mouth_h=0.34, mouth_v=-0.4, head=("spine",),
            hands=((1, (1.75, -0.9, 3.7), "presa", 0.52), (-1, (-2.0, -0.75, 4.15), "presa", 0.55), (-1, (-1.8, -1.0, 1.75), "presa", 0.36), (1, (1.7, -1.0, 1.7), "aperta", 0.34)))
    handset((1.75, -1.15, 3.75), (0, 25, 0), 1.0)
    handset((-2.0, -1.0, 4.2), (0, -20, 0), 1.0)
    handset((-1.8, -1.25, 1.8), (0, 60, 0), 1.0)
    cord([(1.6, -1.1, 3.25), (2.0, -0.8, 2.3), (2.3, 0.2, 2.6), (2.0, 1.0, 3.2)], 20)
    cord([(-2.15, -1.0, 3.7), (-1.75, -1.6, 2.3), (0.2, -1.75, 1.3), (1.9, -0.8, 1.9), (2.3, 0.4, 2.9)], 44)
    return dict(target=(0.0, 0, 3.05), lens=66)


def card_116():
    """Ploruzilla il Ficcanaso: legge la posta degli altri con la lente."""
    cassette()
    yield
    monster((-0.35, -0.2, 0), 4.2, 2.6, "uovo", "viola", spots="malva", eyes=((-0.32, 0.36, 0.36), (0.34, 0.34, 0.46)), open_=0.92, look=(0.15, -1, -0.3), iris="2fa86a", pupil=0.34,
            mouth="sorriso", mouth_v=-0.3, mouth_w=0.5, nose="f26a9c", head=("orecchie",),
            hands=((1, (1.3, -1.35, 2.75), "presa", 0.46), (-1, (-1.85, -1.3, 1.35), "presa", 0.42)), hat="bigodini")
    gold = flat("f7c23a", coat=0.8)
    t = empty((1.32, -1.6, 3.55), (0, 8, 0), 1.0)
    lathe("lente", [(0.46, -0.06), (0.58, -0.06), (0.58, 0.06), (0.46, 0.06), (0.46, -0.06)], gold, rot=(90, 0, 0), parent=t)
    lathe("vetro", [(0, -0.02), (0.47, -0.02), (0.47, 0.02), (0, 0.02)], flat("d3f3fa", coat=0.8), rot=(90, 0, 0), parent=t)
    tube("riflesso", [(-0.25, -0.05, 0.05, 0.035), (-0.05, -0.05, 0.27, 0.035)], flat("ffffff", glow=1), per=2, seg=6).parent = t
    tube("manico", [(0, 0, -0.56, 0.08), (0, 0, -1.15, 0.1)], flat("9a4a26", coat=0.5), per=2).parent = t
    t = empty((-1.6, -1.6, 1.75), (-14, -8, 0), 0.95)
    box("foglio", (1.15, 0.04, 1.35), flat(PAPER), parent=t, bevel=0.01)
    for q in range(5):
        box("riga", (0.8, 0.05, 0.05), flat("8a86a0"), (0, -0.01, 0.42 - q * 0.17), parent=t, bevel=0.003)
    tube("cuore", [(-0.14, -0.04, -0.45, 0.06), (0, -0.04, -0.55, 0.06), (0.14, -0.04, -0.45, 0.06)], flat("e2382e"), per=3, seg=8).parent = t
    return dict(target=(-0.05, 0, 2.85))


def card_120():
    """Morzzignac col Citofono Rotto: il re della cantina, si è portato via il citofono."""
    cantina()
    yield
    monster((-0.35, -0.3, 0), 5.1, 3.1, "fagiolo", "ocra", coat="pelo", eyes=((-0.42, 0.18, 0.4), (0.42, 0.18, 0.4), (0.0, 0.52, 0.34)), open_=0.8, tilt=14, iris="e2382e", pupil=0.32,
            mouth="grande", mouth_w=0.7, mouth_h=0.36, mouth_v=-0.4, head=("corna",),
            hands=((1, (1.75, -1.15, 3.1), "presa", 0.5), (-1, (-2.05, -0.8, 4.35), "presa", 0.54)), hat="antenna")
    handset((-2.05, -1.05, 4.45), (0, -24, 0), 1.15)
    t = empty((1.55, -1.75, 2.45), (4, -12, -6), 0.8)
    box("piastra", (1.5, 0.3, 2.3), flat("b4bccf", coat=0.6), parent=t, bevel=0.08)
    for q in range(4):
        box("griglia", (0.8, 0.06, 0.07), flat(INK), (0, -0.16, 0.88 - q * 0.13), parent=t, bevel=0.01)
    for j in range(3):
        for i in (-1, 1):
            lathe("tasto", [(0, 0), (0.15, 0), (0.14, 0.08), (0, 0.1)], flat("ff5a2e" if (i + j) % 3 == 0 else "ffd23a", coat=0.4), (i * 0.35, -0.15, 0.1 - j * 0.42), (90, 0, 0), seg=20, parent=t)
    cord([(-2.2, -1.05, 3.9), (-1.7, -1.6, 2.4), (0.0, -1.95, 1.4), (1.3, -1.7, 1.6)], 46)
    sparks((2.25, -1.6, 3.5), 0.85)
    return dict(target=(-0.05, 0, 3.25), lens=62)


def draw(folder, number):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    k._flat.clear()
    make = globals()["card_%d" % number]()
    next(make)
    before = set(bpy.context.scene.objects)
    shot = dict(eye_at=(-0.8, -11.5, 3.3), target=(0, 0, 2.9), lens=70)
    try:
        next(make)
    except StopIteration as end:
        shot.update(end.value)
    creature = [o for o in bpy.context.scene.objects if o not in before and o.type != "EMPTY"]
    k.shoot(os.path.join(os.path.abspath(folder), "%03d" % number), creature, **shot)
    print("FATTO", number)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:]
    for n in args[1:]:
        draw(args[0], int(n))
