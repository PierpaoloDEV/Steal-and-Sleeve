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
from ink_kit import V, ball, box, empty, flat, lathe, poster, tube  # noqa: E402
from monsters import COLORS, INK, monster, posed  # noqa: E402

PAPER = "fffaf0"


# ---------------------------------------------------------------- pezzi comuni

def wall(y=1.6, high="f3dfb8", low="7fa38c", line="b5583c", at=1.7):
    box("intonaco", (16, 0.2, 14), flat(high), (0, y + 0.12, 6), bevel=0.01)
    box("smalto", (16, 0.2, at), flat(low), (0, y + 0.06, at / 2), bevel=0.004)
    box("riga", (16, 0.06, 0.08), flat(line), (0, y - 0.04, at + 0.02), bevel=0.01)
    box("zoccolo", (16, 0.08, 0.24), flat("8f8478"), (0, y - 0.05, 0.12), bevel=0.015)


def floor(a="d9b48a", b="b98d66", y1=1.6, size=0.9):
    for i in range(-6, 7):
        for j in range(13):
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


def cortile(middle=True):
    """Il cortile coi bidoni: con `middle` il mostro sta in quello di mezzo."""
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
    if middle:
        bin_(0, 0, "4fae5c", "2f7d42", 1.3)
    trash((-1.9, -1.35, 0), 1.0)
    # la lisca e la buccia
    bone = flat(PAPER)
    t = empty((1.75, -1.7, 0.1), (90, 0, -20), 1.1)
    tube("lisca", [(-0.6, 0, 0, 0.04), (0.5, 0, 0, 0.04)], bone, per=2).parent = t
    for x in (-0.3, -0.05, 0.2):
        tube("spina", [(x, 0, -0.24, 0.03), (x + 0.06, 0, 0, 0.035), (x, 0, 0.24, 0.03)], bone, per=3).parent = t
    ball("testa", (0.66, 0, 0), (0.22, 0.06, 0.2), bone).parent = t


def trash(at, size=1.0):
    """Un sacco della spazzatura: largo in fondo, stretto dal laccio, col ciuffo aperto in cima."""
    t = empty(at, (0, 0, 0), size)
    bag, low = flat("7f8fb8", coat=0.6), flat("5f6d96")
    for x, y, z, w, h in ((0, 0, 0.42, 0.62, 0.42), (-0.3, -0.08, 0.3, 0.38, 0.3), (0.32, -0.05, 0.32, 0.36, 0.32), (0.02, 0, 0.72, 0.36, 0.34)):
        ball("sacco", (x, y, z), (w, 0.48, h), bag).parent = t
    for x in (-0.2, 0.04, 0.26):
        tube("piega", [(x * 1.7, -0.5, 0.5, 0.012), (x * 1.0, -0.42, 0.78, 0.022), (x * 0.4, -0.2, 1.0, 0.02)], low, seg=6).parent = t
    lathe("laccio", [(0, 0), (0.17, 0), (0.17, 0.09), (0, 0.09)], flat("ffd23a"), (0, 0, 1.0), parent=t)
    for a in (-52, -18, 18, 52):
        d = V((math.sin(math.radians(a)), 0, math.cos(math.radians(a))))
        tube("ciuffo", [(0, 0, 1.05, 0.07), (*(V((0, 0, 1.05)) + d * 0.2), 0.11), (*(V((0, 0, 1.05)) + d * 0.42), 0.04)], bag, squash=0.6).parent = t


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


def balcone(night=False):
    """Il balcone visto da fuori: gerani, panni stesi, il palazzo di fronte."""
    box("cielo", (30, 0.1, 24), flat("26306e" if night else "8fd2f0", glow=1), (0, 9, 6), bevel=0.01)
    if night:
        ball("luna", (-2.6, 8.6, 9.0), 0.85, flat("ffe88a", glow=1))
        for x, z in ((-0.4, 9.6), (1.2, 8.5), (2.9, 9.7), (3.6, 8.2), (-4.0, 7.6)):
            ball("stella", (x, 8.6, z), 0.08, flat("fffaf0", glow=1))
    for x, z, s in () if night else ((-3.2, 8.4, 1.0), (2.6, 9.3, 0.8)):
        for dx, r in ((-0.9, 0.55), (0, 0.8), (0.9, 0.6)):
            ball("nuvola", (x + dx * s, 8.6, z + r * 0.3), r * s, flat("ffffff", glow=1))
    box("palazzo", (16, 0.3, 9.6), flat("7a5a9a" if night else "f0a878"), (1, 6, 1.5), bevel=0.02)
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
    poster("ascensore", (-1.75, 2.86, 5.0), 1.3, (0, -5, 0), curl=0.5)


def shopping(at, seed=1):
    """La borsa della spesa."""
    x, y, z = at
    box("borsa", (0.95, 0.55, 0.95), flat("d9a35c"), (x, y, z), (0, 0, 6), bevel=0.05)
    green, bread = flat("5fb04a"), flat("e8a850")
    for q in (-0.25, 0.0, 0.22):
        tube("sedano", [(x + q, y, z + 0.3, 0.07), (x + q * 1.4, y - 0.05, z + 0.85, 0.05)], green, per=2, seg=8)
        ball("foglia", (x + q * 1.5, y - 0.05, z + 0.95), (0.16, 0.12, 0.17), green)
    tube("pane", [(x + 0.3, y + 0.1, z + 0.2, 0.13), (x + 0.5, y + 0.05, z + 1.15, 0.11)], bread, per=2)


def pianerottolo(door=-1.75):
    """Il pianerottolo: la porta di casa, il ritratto della nonna, l'ombrelliera."""
    wall(high="f3dfb8", low="6fa08c", line="b5583c")
    floor("e2bf94", "a9714e")
    frame, wood, panel = flat("fff0cf", coat=0.3), flat("8c4a2b", coat=0.4), flat("a85e36", coat=0.4)
    box("telaio", (2.7, 0.24, 5.0), frame, (door, 1.5, 2.5), bevel=0.05)
    box("anta", (2.2, 0.16, 4.7), wood, (door, 1.38, 2.35), bevel=0.03)
    for x in (-0.52, 0.52):
        for z, h in ((1.0, 1.3), (3.5, 1.7)):
            box("specchio", (0.8, 0.08, h), panel, (door + x, 1.28, z), bevel=0.045)
    brass = flat("f0b93a", coat=0.8)
    box("targa", (0.7, 0.06, 0.26), brass, (door, 1.27, 2.3), bevel=0.02)
    ball("pomello", (door + 0.88, 1.2, 2.2), 0.13, brass)
    lathe("spioncino", [(0, 0), (0.1, 0), (0.08, 0.06), (0, 0.05)], brass, (door, 1.3, 4.0), (90, 0, 0))
    side = 1 if door < 0 else -1
    box("placchetta", (0.3, 0.08, 0.44), frame, (door + side * 1.65, 1.48, 2.7), bevel=0.03)
    ball("campanello", (door + side * 1.65, 1.42, 2.7), (0.08, 0.06, 0.08), flat("e2382e", coat=0.6))
    poster("ritratto", (side * 1.75, 1.42, 4.75), 1.7, (0, 3, 0))
    poster("zerbino", (door + side * 0.5, -0.2, 0.03), 2.6, (-90, 0, 4))
    lathe("ombrelliera", [(0, 0), (0.36, 0), (0.42, 1.0), (0.36, 1.0), (0, 0.9)], flat("4a90d9", coat=0.5), (side * 2.6, 0.9, 0))
    tube("ombrello", [(side * 2.6, 0.9, 0.7, 0.13), (side * 2.7, 0.9, 1.7, 0.05), (side * 2.72, 0.9, 1.95, 0.05), (side * 2.55, 0.9, 2.08, 0.05), (side * 2.45, 0.9, 1.9, 0.05)], flat("e2382e", coat=0.4))


def ascensore():
    """Le porte chiuse dell'ascensore guasto, col cartello."""
    wall(high="f0c98a", low="a8475a", line="6b2c3c")
    floor("f0dcc0", "7c5a72")
    steel, dark = flat("c4cad8", coat=0.5), flat("5f6680", coat=0.3)
    x = 0.55
    box("telaio", (4.0, 0.3, 5.3), dark, (x, 1.5, 2.65), bevel=0.05)
    for s in (-1, 1):
        box("porta", (1.66, 0.2, 4.7), steel, (x + s * 0.85, 1.36, 2.35), bevel=0.02)
        box("riga", (0.06, 0.06, 4.2), dark, (x + s * 0.45, 1.25, 2.35), bevel=0.01)
    box("quadrante", (1.9, 0.12, 0.42), flat("1d1a2a"), (x, 1.3, 5.05), bevel=0.04)
    for i in range(6):
        ball("piano", (x - 0.7 + i * 0.28, 1.22, 5.05), (0.09, 0.05, 0.09), flat("ff5a2e" if i == 2 else "7a6a5a", glow=1 if i == 2 else 0))
    box("pulsantiera", (0.5, 0.14, 0.95), steel, (-2.0, 1.45, 2.95), bevel=0.04)
    for z in (3.15, 2.75):
        lathe("tasto", [(0, 0), (0.14, 0), (0.13, 0.08), (0, 0.1)], flat("ff5a2e", glow=1), (-2.0, 1.38, z), (90, 0, 0))
    poster("ascensore", (1.35, 1.2, 3.75), 1.25, (0, 6, 0), curl=0.6)
    poster("pulizie", (-2.05, 1.42, 4.9), 1.15, (0, -4, 0), curl=0.5)


def sottoscala():
    """Il sottoscala: i gradini visti da sotto, scope, scatoloni e una lampadina."""
    wall(high="8f86b4", low="6f6796", line="4d466e", at=1.2)
    floor("8d7f92", "766a80")
    under, edge = flat("b09078"), flat("7d6250")
    for i in range(12):
        x = -4.6 + i * 0.8
        box("gradino", (0.84, 3.0, 5.0), under, (x, 0.9, 10.2 - i * 0.52), bevel=0.02)
        box("bordo", (0.86, 0.1, 0.16), edge, (x, -0.62, 7.76 - i * 0.52), bevel=0.02)
    box("scatolone", (1.5, 1.1, 1.2), flat("d9a35c"), (-2.4, 0.8, 0.6), (0, 0, 8), bevel=0.02)
    box("nastro", (0.24, 1.14, 1.22), flat("f0cf94"), (-2.4, 0.8, 0.6), (0, 0, 8), bevel=0.01)
    box("scatola", (1.0, 0.9, 0.8), flat("c98a4c"), (-2.55, 0.8, 1.62), (0, 0, -10), bevel=0.02)
    broom((2.55, 1.0, 0.0), (6, 8, 0), 1.0)
    lathe("secchio", [(0, 0), (0.42, 0), (0.55, 0.85), (0.48, 0.85), (0, 0.7)], flat("e2563a", coat=0.5), (2.35, -0.6, 0))
    tube("manico", [(1.82, -0.6, 0.8, 0.03), (2.35, -0.9, 0.35, 0.03), (2.88, -0.6, 0.8, 0.03)], flat("c9cfdf"))
    poster("gatto", (-2.1, 1.42, 3.7), 1.15, (0, -6, 0), curl=0.7)
    bulb((0.1, 0.0, 5.3))


def bacheca():
    """La bacheca dell'androne, coi fogli di tutti."""
    wall(high="f6e3b6", low="6f9fb0", line="c9603c")
    floor("efd9b4", "a8705a")
    box("cornice", (6.0, 0.16, 3.5), flat("8c4a2b", coat=0.3), (0.1, 1.5, 4.75), bevel=0.05)
    box("sughero", (5.6, 0.14, 3.1), flat("dba765"), (0.1, 1.45, 4.75), bevel=0.02)
    for name, x, z, w, a in (("silenzio", -2.05, 4.95, 1.25, -4), ("pallone", -0.75, 5.25, 1.05, 3), ("moroso", 0.75, 5.2, 1.2, -3), ("gatto", 2.1, 4.95, 1.2, 5)):
        poster(name, (x, 1.33, z), w, (0, a, 0), curl=0.5)
        ball("puntina", (x, 1.26, z + w * 0.6), 0.07, flat("e2382e", coat=0.8))


# ---------------------------------------------------------------- oggetti in mano

def broom(at, rot, size=1.0):
    t = empty(at, rot, size)
    tube("manico", [(0, 0, 0.7, 0.06), (0, 0, 3.6, 0.06)], flat("c98a3c", coat=0.3), per=2).parent = t
    box("testa", (0.95, 0.24, 0.2), flat("e2382e", coat=0.4), (0, 0, 0.68), parent=t, bevel=0.04)
    for i in range(9):
        x = (i - 4) * 0.11
        tube("setola", [(x, 0, 0.6, 0.06), (x * 1.3, 0, 0.0, 0.05)], flat("ffd23a"), per=2, seg=8).parent = t


def slippers(width, color, at=(0, 0, 0), pompon="fffaf0"):
    """Le ciabatte ai piedi di un mostro largo `width`."""
    s = width / 2.4
    for q in (-1, 1):
        x, y = at[0] + q * width * 0.27, at[1] - width * 0.82 * 0.24
        ball("suola", (x, y - 0.1 * s, 0.07), (0.5 * s, 0.76 * s, 0.09), flat(PAPER))
        ball("ciabatta", (x, y - 0.34 * s, 0.2 * s), (0.5 * s, 0.48 * s, 0.3 * s), flat(color, coat=0.2))
        ball("pompon", (x, y - 0.66 * s, 0.45 * s), 0.16 * s, flat(pompon))


def slipper(at, rot, color, size=1.0):
    t = empty(at, rot, size)
    ball("suola", (0, 0, 0), (0.36, 0.1, 0.8), flat(PAPER)).parent = t
    ball("ciabatta", (0, -0.12, 0.34), (0.37, 0.24, 0.44), flat(color, coat=0.2)).parent = t
    ball("pompon", (0, -0.36, 0.5), 0.14, flat(PAPER)).parent = t


def bills(spots):
    for x, y, z, w, rot in spots:
        poster("bolletta", (x, y, z), w, rot, curl=0.6)


def monster_hand(color):
    """La mano sinistra col braccio che torna alla spalla, per i saluti in primo piano: palmo verso di noi, dita in su."""
    top, low = (k.rgb(c) for c in COLORS[color])
    balls = [((0, 0, 0), (0.4, 0.2, 0.4))]
    tubes = [[(0.5, 1.7, -0.45, 0.2), (0.2, 0.9, -0.85, 0.17), (0.03, 0.15, -0.5, 0.2), (0, 0, -0.1, 0.24)], [(-0.2, 0, -0.1, 0.16), (-0.5, -0.05, 0.05, 0.14), (-0.66, -0.05, 0.25, 0.13)]]
    for a in (-24, 0, 24):
        d = V((math.sin(math.radians(a)), 0, math.cos(math.radians(a))))
        tubes.append([(*(d * 0.2), 0.17), (*(d * 0.6), 0.15), (*(d * 0.88), 0.14)])
    pad = k.rgb("fff3c0")
    k.body("mano", balls, tubes, lambda p, n: k.mix(k.mix(low, top, k.step(-0.6, 0.4, n.z)), pad, k.step(0.3, 0.24, V((p.x, 0, p.z)).length) * k.step(-0.2, -0.5, n.y)), k.skin("mano", coat=0.45), voxel=0.03, soft=6)


def coins(spots, seed=1):
    """Monete sparse: (x, y, z) del centro di ogni pila e quante."""
    rng = random.Random(seed)
    gold = flat("f7c23a", coat=0.9)
    for x, y, z, n in spots:
        for i in range(n):
            lathe("moneta", [(0, 0), (0.24, 0), (0.24, 0.07), (0, 0.07)], gold, (x + rng.uniform(-0.04, 0.04), y + rng.uniform(-0.04, 0.04), z + i * 0.08), (rng.uniform(-5, 5), rng.uniform(-5, 5), 0), seg=24)


def flowers(at, rot, size=1.0):
    t = empty(at, rot, size)
    lathe("carta", [(0, -0.7), (0.1, -0.7), (0.5, 0.3), (0.42, 0.3), (0, 0)], flat("7fd0e8"), parent=t)
    for x, y, z, c in ((0, 0, 0.62, "f0406a"), (-0.34, -0.1, 0.45, "ffd23a"), (0.34, -0.1, 0.46, "fffaf0"), (0.08, -0.32, 0.42, "ff7a2e")):
        for i in range(6):
            a = i * math.tau / 6
            ball("petalo", (x + math.cos(a) * 0.14, y - 0.05, z + math.sin(a) * 0.14), (0.11, 0.07, 0.11), flat(c)).parent = t
        ball("cuore", (x, y - 0.12, z), 0.08, flat("c26a1c")).parent = t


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


def card_5():
    """Spegabrax il Ficcanaso: col binocolo dal balcone."""
    balcone()
    yield
    monster((0, 0.15, 0), 4.3, 2.8, "patata", "malva", spots="ocra", eyes=((-0.3, 0.3, 0.4), (0.3, 0.3, 0.4)), open_=0.95, iris="2fa86a",
            mouth="sorriso", mouth_v=-0.42, mouth_w=0.45, head=("antenne",), hands=((1, (0.75, -1.75, 2.85), "presa", 0.5), (-1, (-1.0, -1.75, 2.85), "presa", 0.5)))
    black = flat("2c2838", coat=0.8)
    for x in (-0.5, 0.28):
        lathe("binocolo", [(0, 0), (0.3, 0), (0.42, 0.75), (0.36, 0.75), (0.34, 0.68), (0, 0.68)], black, (x, -1.35, 3.25), (90, 0, 0))
        lathe("lente", [(0, 0), (0.34, 0), (0, 0.06)], flat("7fd0e8", coat=0.9), (x, -2.03, 3.25), (90, 0, 0))
    box("ponte", (0.5, 0.3, 0.2), black, (-0.11, -1.7, 3.25), bevel=0.04)
    return dict(target=(0, 0, 3.2), eye_at=(-0.8, -11.5, 2.4))


def card_7():
    """Blatoffo del Pianerottolo: suona al vicino e fa finta di niente."""
    pianerottolo(-2.1)
    yield
    monster((1.1, -0.1, 0), 4.2, 2.1, "torre", "viola", spots="salvia", coat="strisce", eyes=((-0.34, 0.3, 0.36), (0.34, 0.3, 0.36)), open_=0.6, look=(0.6, -1, 0.35), iris="e8a81a",
            mouth="o", mouth_v=-0.4, head=("orecchie",), hands=((-1, (-0.35, 0.55, 2.7), "punta", 0.5), (1, (2.3, -0.8, 1.5), "aperta", 0.45)))
    return dict(target=(0.2, 0, 2.8), lens=73)


def card_9():
    """Blafotto il Moroso: le bollette lo inseguono."""
    cassette()
    bills(((-2.0, -0.6, 4.6, 0.85, (0, -24, 14)), (1.9, -0.5, 5.3, 0.8, (10, 18, -12)), (2.2, -0.9, 3.5, 0.85, (0, -14, -18)), (-1.5, -1.9, 0.05, 1.0, (-88, 0, 20)), (1.3, -2.1, 0.05, 1.0, (-88, 0, -30))))
    yield
    monster((0, -0.2, 0), 4.0, 2.5, "pera", "ocra", eyes=((-0.42, 0.25, 0.4), (0.42, 0.25, 0.4)), open_=0.98, look=(0.9, -1, 0.25), iris="4a90d9", pupil=0.28,
            mouth="grande", mouth_w=0.6, mouth_h=0.2, mouth_v=-0.42, head=("ciuffo",), hands=((-1, (-1.35, -1.15, 1.7), "presa", 0.46), (1, (1.45, -1.0, 2.0), "aperta", 0.46)))
    bills(((-1.35, -1.5, 1.75, 1.0, (0, -12, 0)),))
    for x, z in ((-1.35, 3.8), (1.2, 3.95), (-1.3, 3.25)):
        ball("goccia", (x, -0.8, z), (0.09, 0.07, 0.15), flat("7fd0e8", coat=0.8))
    return dict(target=(0.1, 0, 2.75))


def card_12():
    """Cicccobrax del Sottoscala: guai a chi gli tocca la scopa."""
    sottoscala()
    yield
    monster((-0.1, -0.3, 0), 3.7, 2.5, "uovo", "salvia", coat="pelo", eyes=((0, 0.24, 0.56),), open_=0.62, iris="e2762e",
            mouth="broncio", mouth_v=-0.4, mouth_w=0.45, head=("corno",), hands=((1, (1.6, -1.0, 2.0), "presa", 0.45), (-1, (-1.6, -0.9, 1.5), "aperta", 0.42)))
    broom((1.6, -1.15, 0.15), (0, 5, 0), 1.0)
    return dict(target=(0, 0, 2.7), lens=73)


def card_16():
    """Zumlalauro in Ciabatte: è uscito a prendere il giornale. Ieri."""
    pianerottolo(1.75)
    yield
    monster((-0.4, -0.3, 0), 3.7, 2.7, "uovo", "malva", spots="viola", coat="strisce", eyes=((-0.32, 0.28, 0.4), (0.32, 0.28, 0.4)), open_=0.3, iris="4a90d9",
            mouth="storta", mouth_v=-0.3, mouth_w=0.4, hands=((1, (1.25, -1.15, 2.2), "presa", 0.45), (-1, (-1.65, -0.9, 0.95), "presa", 0.4)), hat="bigodini")
    slippers(2.7, "46b8a4", (-0.4, -0.3, 0))
    lathe("tazza", [(0, 0), (0.3, 0), (0.34, 0.6), (0.28, 0.6), (0, 0.5)], flat("fffaf0", coat=0.6), (1.25, -1.45, 2.15))
    for x in (1.15, 1.38):
        tube("vapore", [(x, -1.45, 2.95, 0.03), (x + 0.08, -1.45, 3.12, 0.035), (x - 0.04, -1.45, 3.3, 0.035), (x + 0.05, -1.45, 3.5, 0.02)], flat("ffffff", glow=1), seg=6)
    return dict(target=(-0.05, 0, 2.5), lens=74)


def card_26():
    """Mortto Mai Salutato: saluta sempre lui per primo."""
    ascensore()
    yield
    monster((-0.45, -0.2, 0), 3.7, 2.6, "fagiolo", "viola", spots="malva", eyes=((-0.32, 0.2, 0.42), (0.32, 0.2, 0.42)), open_=0.72, tilt=-24, look=(0.1, -1, 0.3), iris="2f9f8a", pupil=0.5,
            mouth="broncio", mouth_v=-0.38, mouth_w=0.35, nose="f26a9c", head=("orecchie",), hands=((-1, (-1.95, -0.8, 3.3), "aperta", 0.5), (1, (1.15, -0.8, 1.0), "aperta", 0.42)))
    ball("lacrima", (0.42, -1.36, 2.3), (0.09, 0.07, 0.16), flat("7fd0e8", coat=0.9))
    return dict(target=(-0.05, 0, 2.6), lens=74)


def card_32():
    """Spefognac senza Ascensore: schiaccia il tasto dal 1998."""
    ascensore()
    yield
    monster((-0.25, -0.1, 0), 4.0, 2.2, "patata", "ocra", spots="mattone", eyes=((-0.36, 0.26, 0.34), (0.32, 0.32, 0.42)), open_=0.8, tilt=16, look=(-0.5, -1, 0.05), iris="8a3fd0",
            mouth="grande", mouth_w=0.5, mouth_h=0.22, mouth_v=-0.4, head=("spine",), hands=((-1, (-1.75, 0.9, 3.1), "punta", 0.5), (1, (1.55, -0.9, 1.9), "presa", 0.45)))
    return dict(target=(0, 0, 2.8), lens=73)


def card_52():
    """Rizzirello in Ciabatte: porta giù la spazzatura in tenuta da casa."""
    cortile(middle=False)
    poster("differenziata", (0.0, 1.45, 5.4), 1.35, (0, -3, 0), curl=0.5)
    yield
    monster((0.1, -0.3, 0), 3.9, 2.4, "pera", "salvia", spots="ocra", eyes=((-0.42, 0.28, 0.36), (0, 0.42, 0.36), (0.42, 0.28, 0.36)), open_=0.55, iris="d9442e",
            mouth="sorriso", mouth_v=-0.42, mouth_w=0.5, head=("antenne",), hands=((1, (1.55, -1.0, 1.75), "presa", 0.45), (-1, (-1.3, -0.9, 2.9), "aperta", 0.5)))
    slippers(2.4, "f26a9c", (0.1, -0.3, 0), "ffd23a")
    trash((1.55, -1.25, 0.35), 1.15)
    return dict(target=(0, 0, 2.75), lens=73)


def card_54():
    """Spebizilla il Brontolone: il pallone non torna indietro."""
    cortile(middle=False)
    poster("pallone", (0.05, 1.45, 5.3), 1.45, (0, 4, 0), curl=0.5)
    yield
    monster((-0.1, -0.3, 0), 3.8, 2.8, "fagiolo", "mattone", spots="ocra", eyes=((-0.3, 0.24, 0.4), (0.3, 0.24, 0.4)), open_=0.48, tilt=28, iris="ffb52e",
            mouth="broncio", mouth_v=-0.36, mouth_w=0.6, head=("corna",), hands=((1, (1.6, -1.1, 2.55), "presa", 0.48), (-1, (-1.55, -0.95, 1.2), "presa", 0.42)))
    # il pallone, forato
    t = empty((1.6, -1.55, 2.75), (0, 12, 0), 1.0)
    ball("pallone", (0, 0, 0), (0.55, 0.45, 0.42), flat("fffaf0", coat=0.4)).parent = t
    for x, z in ((0, 0), (-0.38, 0.14), (0.38, 0.12), (0.12, -0.3)):
        ball("pezza", (x, -0.41 + abs(x) * 0.32 + abs(z) * 0.4, z), (0.13, 0.05, 0.11), flat(INK)).parent = t
    for a in (55, 80, 105):
        d = V((math.cos(math.radians(a)), 0, math.sin(math.radians(a))))
        tube("aria", [(*(V((1.6, -1.6, 2.75)) + d * 0.62), 0.03), (*(V((1.6, -1.6, 2.75)) + d * 0.95), 0.03)], flat("ffffff", glow=1), per=2, seg=6)
    return dict(target=(0, 0, 2.7), lens=73)


def card_57():
    """Blanebrax del Sottoscala: abita in uno scatolone, con vista scopa."""
    sottoscala()
    yield
    monster((0, -0.3, 0.9), 3.1, 2.3, "uovo", "mattone", eyes=((-0.42, 0.2, 0.3), (0.0, 0.32, 0.38), (0.42, 0.2, 0.3)), open_=0.95, iris="2f9fd0", pupil=0.3,
            mouth="grande", mouth_w=0.5, mouth_h=0.18, mouth_v=-0.2, head=("orecchie",), legs=False, hands=((1, (1.15, -1.3, 2.1), "presa", 0.4), (-1, (-1.15, -1.3, 2.1), "presa", 0.4)))
    card, dark = flat("e0ab64"), flat("b98040")
    box("davanti", (3.0, 0.1, 1.9), card, (0, -1.45, 0.96), bevel=0.02)
    box("nastro", (0.3, 0.12, 1.9), flat("f5d9a4"), (0, -1.46, 0.96), bevel=0.01)
    for s in (-1, 1):
        box("lato", (0.1, 2.3, 1.9), dark, (s * 1.5, -0.3, 0.96), bevel=0.02)
        box("aletta", (0.75, 2.2, 0.06), card, (s * 1.8, -0.35, 1.75), (0, s * 32, 0), bevel=0.01)
    return dict(target=(0, 0, 2.55), lens=73)


def card_65():
    """Zumnocchio il Moroso: quello sul manifesto non è lui."""
    bacheca()
    yield
    monster((-0.55, -0.4, 0), 3.4, 2.3, "uovo", "viola", eyes=((-0.32, 0.3, 0.4), (0.32, 0.3, 0.4)), open_=0.75, look=(-0.9, -1, 0.1), iris="e2382e",
            mouth="storta", mouth_v=-0.32, mouth_w=0.4, head=("orecchie", "corna"), hands=((1, (1.1, -0.9, 2.75), "aperta", 0.5), (-1, (-1.75, -0.9, 0.9), "presa", 0.42)))
    for x, y in ((1.3, -1.4), (1.75, -1.1), (0.95, -1.75), (2.1, -1.6)):
        lathe("moneta", [(0, 0), (0.2, 0), (0.2, 0.06), (0, 0.06)], flat("f7c23a", coat=0.9), (x, y, 0.0))
    return dict(target=(0, 0, 3.0), lens=69)


def card_73():
    """Ploneldo del Pianerottolo: oggi le scale toccavano a te."""
    pianerottolo(1.75)
    poster("pulizie", (-0.2, 1.42, 4.95), 1.15, (0, 5, 0), curl=0.5)
    yield
    monster((-0.3, -0.3, 0), 3.8, 2.6, "pera", "malva", spots="salvia", eyes=((-0.42, 0.28, 0.38), (0.42, 0.28, 0.38)), open_=0.55, tilt=20, iris="2f9f5a",
            mouth="grande", mouth_w=0.6, mouth_h=0.3, mouth_v=-0.44, head=("orecchie",), hands=((-1, (-1.75, -1.0, 2.1), "presa", 0.45), (1, (1.4, -1.0, 2.7), "punta", 0.5)))
    broom((-1.75, -1.15, 0.1), (0, -5, 0), 1.0)
    return dict(target=(-0.05, 0, 2.75), lens=73)


def card_84():
    """Trulauro del Sottoscala: gira con la lanterna e conta gli scatoloni."""
    sottoscala()
    yield
    monster((0, -0.3, 0), 4.0, 2.3, "torre", "viola", spots="malva", coat="strisce", eyes=((-0.4, 0.2, 0.32), (0.4, 0.2, 0.32), (0, 0.5, 0.3)), open_=0.9, iris="ffb52e", pupil=0.3,
            mouth="grande", mouth_w=0.62, mouth_h=0.34, mouth_v=-0.42, head=("corna",), hands=((-1, (-1.75, -1.1, 3.0), "presa", 0.5), (1, (1.5, -0.9, 1.5), "aperta", 0.45)))
    iron = flat("4a4460", coat=0.4)
    x, y, z = -1.75, -1.3, 2.05
    lathe("base", [(0, 0), (0.36, 0), (0.36, 0.12), (0, 0.12)], iron, (x, y, z - 0.42))
    lathe("vetro", [(0, 0), (0.26, 0), (0.3, 0.3), (0.26, 0.6), (0, 0.6)], flat("ffe27a", glow=1), (x, y, z - 0.3))
    lathe("tetto", [(0, 0), (0.38, 0), (0.12, 0.26), (0, 0.26)], iron, (x, y, z + 0.3))
    tube("manico", [(x - 0.2, y, z + 0.5, 0.035), (x, y, z + 0.95, 0.035), (x + 0.2, y, z + 0.5, 0.035)], iron)
    return dict(target=(0, 0, 2.85), lens=73)


def card_87():
    """Mornerello il Moroso: le bollette? Buonissime."""
    cassette()
    bills(((-1.9, -1.6, 0.05, 1.0, (-88, 0, 25)), (1.8, -1.7, 0.05, 1.0, (-88, 0, -20)), (2.05, -0.7, 4.9, 0.8, (0, 20, -10))))
    yield
    monster((0, -0.2, 0), 4.2, 2.9, "fagiolo", "salvia", spots="viola", eyes=((-0.3, 0.32, 0.42), (0.3, 0.32, 0.42)), open_=0.68, look=(0, -1, 0.2), iris="c9761f",
            mouth="grande", mouth_w=0.6, mouth_h=0.3, mouth_v=-0.32, head=("corno",), hands=((1, (1.6, -1.1, 3.1), "presa", 0.5), (-1, (-1.75, -1.0, 2.6), "presa", 0.48)))
    bills(((0.12, -1.75, 1.75, 0.85, (-12, 8, 0)), (1.65, -1.45, 3.3, 0.95, (0, 14, 0)), (-1.75, -1.35, 2.75, 0.95, (0, -16, 0))))
    return dict(target=(0.05, 0, 2.85), lens=72)


def card_90():
    """Frozzilauro in Ciabatte: una ai piedi, l'altra in volo."""
    bacheca()
    yield
    monster((-0.15, -0.4, 0), 4.0, 2.7, "uovo", "mattone", coat="pelo", eyes=((-0.34, 0.28, 0.4), (0.34, 0.28, 0.4)), open_=0.55, tilt=28, iris="ffb52e",
            mouth="grande", mouth_w=0.62, mouth_h=0.28, mouth_v=-0.36, head=("corna",), hands=((1, (1.75, -1.0, 3.75), "presa", 0.5), (-1, (-1.75, -0.95, 1.6), "presa", 0.44)))
    slippers(2.7, "4a90d9", (-0.15, -0.4, 0))
    slipper((1.85, -1.3, 4.25), (0, 28, 0), "4a90d9", 1.0)
    return dict(target=(0, 0, 3.05), lens=69)


def card_104():
    """Patrupone del Pianerottolo: ritira i pacchi di tutto il palazzo."""
    pianerottolo()
    yield
    monster((0.35, -0.3, 0), 4.7, 2.5, "torre", "malva", spots="ocra", eyes=((-0.42, 0.24, 0.3), (0.0, 0.36, 0.38), (0.42, 0.24, 0.3)), open_=0.8, iris="4a90d9",
            mouth="grande", mouth_w=0.6, mouth_h=0.3, mouth_v=-0.42, head=("spine",),
            hands=((-1, (-1.5, -1.0, 3.7), "presa", 0.55), (1, (2.15, -1.0, 3.5), "presa", 0.55), (-1, (-1.25, -1.2, 1.55), "presa", 0.38), (1, (1.95, -1.15, 1.5), "presa", 0.38)))
    for x, y, z, w, h, a, c, tape in ((-1.5, -1.35, 4.25, 1.05, 0.8, -10, "e0ab64", "e2382e"), (2.1, -1.35, 4.1, 0.9, 0.95, 12, "4a90d9", "ffd23a"), (-1.3, -1.6, 1.55, 1.1, 0.95, 8, "4fae5c", "fffaf0"), (1.95, -1.55, 1.5, 1.0, 0.8, -8, "e0ab64", "46b8a4")):
        t = empty((x, y, z), (0, a, 0))
        box("pacco", (w, 0.6, h), flat(c), parent=t, bevel=0.03)
        box("nastro", (0.16, 0.63, h + 0.02), flat(tape), parent=t, bevel=0.01)
        box("nastro", (w + 0.02, 0.63, 0.16), flat(tape), parent=t, bevel=0.01)
    return dict(target=(0.2, 0, 3.0), lens=68)


def card_114():
    """Rirulauro il Moroso: 4.000 telefonate all'amministratore, seduto sulle bollette."""
    bacheca()
    rng = random.Random(6)
    for i in range(26):
        a = rng.uniform(0, math.tau)
        d = rng.uniform(1.3, 2.7)
        poster("bolletta", (math.cos(a) * d, -0.6 + math.sin(a) * d * 0.5, 0.05 + 0.55 * max(0, 2.4 - d) * rng.random() + i * 0.004), 1.0, (-85 + rng.uniform(-14, 14), 0, rng.uniform(0, 360)), curl=0.3)
    yield
    monster((0, -0.3, 0.3), 4.9, 3.1, "fagiolo", "malva", spots="viola", eyes=((-0.34, 0.24, 0.42), (0.34, 0.24, 0.42), (0.0, 0.6, 0.28)), open_=0.62, tilt=22, iris="ffb52e", pupil=0.34,
            mouth="grande", mouth_w=0.66, mouth_h=0.36, mouth_v=-0.36, head=("corna",), hands=((1, (1.85, -0.85, 3.5), "presa", 0.52), (-1, (-2.0, -1.0, 2.2), "presa", 0.45)))
    handset((1.8, -1.1, 3.6), (0, -8, 0), 1.25)
    cord([(1.9, -1.1, 2.9), (1.6, -1.6, 1.6), (0.2, -1.8, 1.0), (-1.4, -1.5, 1.4)], 40)
    t = empty((-2.0, -1.5, 1.75), (6, -6, 8), 1.0)
    red = flat("e2382e", coat=0.7)
    box("telefono", (1.3, 0.8, 0.5), red, parent=t, bevel=0.12)
    lathe("disco", [(0, 0), (0.34, 0), (0.32, 0.08), (0, 0.1)], flat(PAPER, coat=0.4), (0, -0.4, 0.05), (90, 0, 0), parent=t)
    for i in range(8):
        a = i * math.tau / 8
        ball("foro", (math.cos(a) * 0.22, -0.5, 0.05 + math.sin(a) * 0.22), 0.045, flat(INK)).parent = t
    for x in (-0.4, 0.4):
        box("forcella", (0.16, 0.4, 0.3), red, (x, 0, 0.35), parent=t, bevel=0.05)
    return dict(target=(0, 0, 3.2), lens=66)


def card_115():
    """Truzzignac Mai Salutato: sente i tuoi passi dal quinto piano."""
    scale()
    yield
    b, face = monster((-0.1, -0.3, 0), 4.3, 2.6, "pera", "ocra", spots="malva", eyes=((-0.4, 0.22, 0.38), (0.4, 0.22, 0.38)), open_=0.8, look=(0.35, -1, 0.9), iris="2f9f8a",
                      mouth="o", mouth_v=-0.45, head=("ciuffo",), hands=((1, (1.75, -0.75, 3.55), "aperta", 0.52), (-1, (-1.7, -0.95, 1.4), "aperta", 0.44)))
    for s in (-1, 1):
        c = face.c + V((s * 1.15, 0.05, 0.75))
        t = empty(c, (0, s * 24, -s * 12), 1.0)
        ball("orecchio", (0, 0, 0.2), (0.62, 0.2, 0.95), flat("f5b52e", coat=0.4)).parent = t
        ball("dentro", (0, -0.13, 0.18), (0.42, 0.13, 0.7), flat("f59ab8")).parent = t
    for i in range(3):
        r = 0.4 + i * 0.28
        tube("suono", [(1.45 + r * math.cos(a), -0.8, 5.0 + r * math.sin(a), 0.045) for a in (0.2, 0.55, 0.9, 1.25)], flat("e2382e", glow=1), seg=6)
    return dict(target=(0.1, 0, 3.05), lens=69)


def card_117():
    """Spelamino dell'Assemblea: lo zerbino dice benvenuti, lui no."""
    pianerottolo(1.75)
    poster("assemblea", (-0.1, 1.42, 4.9), 1.25, (0, -4, 0), curl=0.5)
    yield
    monster((-0.2, -0.4, 0), 4.7, 3.0, "patata", "salvia", coat="pelo", eyes=((-0.4, 0.2, 0.36), (0.02, 0.3, 0.44), (0.42, 0.2, 0.34)), open_=0.5, tilt=20, iris="e2382e", pupil=0.32,
            mouth="grande", mouth_w=0.64, mouth_h=0.3, mouth_v=-0.42, head=("corna",), hands=((1, (1.75, -1.55, 3.2), "aperta", 0.52), (-1, (-1.75, -1.35, 1.75), "presa", 0.42)))
    poster("zerbino", (-1.45, -2.3, 1.72), 1.8, (0, -9, 0))
    return dict(target=(0, 0, 3.1), lens=67)


def card_118():
    """Grunebrax il Ficcanaso: annaffia i gerani alle tre di notte, sopra il balcone di sotto."""
    balcone(night=True)
    yield
    monster((-0.3, 0.15, 0), 5.0, 2.9, "fagiolo", "viola", spots="salvia", eyes=((-0.34, 0.2, 0.4), (0.34, 0.2, 0.4), (0.0, 0.56, 0.34)), open_=0.9, look=(0.45, -1, -0.45), iris="ffd23a", pupil=0.32,
            mouth="sorriso", mouth_v=-0.32, mouth_w=0.62, nose="f26a9c", head=("antenne",), hands=((1, (1.2, -1.45, 3.35), "presa", 0.52), (-1, (-1.35, -1.05, 1.9), "presa", 0.48)))
    tin = flat("46b8a4", coat=0.7)
    t = empty((1.35, -1.75, 3.1), (0, 24, 0), 0.8)
    lathe("annaffiatoio", [(0, -0.4), (0.42, -0.4), (0.36, 0.4), (0.3, 0.4), (0, 0.3)], tin, parent=t)
    tube("becco", [(0.3, 0, -0.2, 0.12), (0.7, 0, 0.1, 0.09), (0.95, 0, 0.42, 0.08)], tin).parent = t
    ball("rosetta", (1.0, 0, 0.48), (0.2, 0.2, 0.13), tin, (0, 40, 0)).parent = t
    tube("manico", [(-0.32, 0, 0.3, 0.05), (-0.75, 0, 0.35, 0.05), (-0.7, 0, -0.2, 0.05), (-0.38, 0, -0.25, 0.05)], tin).parent = t
    for i in range(7):
        x = 2.12 + (i % 3) * 0.13
        ball("acqua", (x, -1.8, 2.9 - i * 0.13), (0.055, 0.05, 0.15), flat("9fe4ff", glow=1))
    return dict(eye_at=(-0.8, -11.5, 2.4), target=(0.1, 0, 3.35), lens=67)


def card_2():
    """Trunerello col Citofono Rotto: ai tasti ci arriva solo con gli scatoloni."""
    citofono()
    yield
    for x, z, w, a, c in ((0.75, 0.6, 1.9, 4, "e0ab64"), (0.8, 1.6, 1.5, -7, "c98a4c")):
        box("scatolone", (w, 1.3, 1.1 if z < 1 else 0.85), flat(c), (x, -0.5, z), (0, 0, a), bevel=0.03)
        box("nastro", (0.22, 1.33, 1.12 if z < 1 else 0.87), flat("f5d9a4"), (x, -0.5, z), (0, 0, a), bevel=0.01)
    with posed((0.75, -0.5, 2.0), (0, 8, 0), 0.62):
        monster((0, 0, 0), 3.0, 2.6, "uovo", "ocra", spots="mattone", eyes=((0, 0.28, 0.62),), open_=0.95, look=(0.7, -1, 0.5), iris="2f9f5a",
                mouth="grande", mouth_v=-0.42, mouth_w=0.4, mouth_h=0.2, head=("antenne",), hands=((1, (1.5, -0.2, 3.5), "punta", 0.5), (-1, (-1.8, -0.7, 1.9), "aperta", 0.45)), tail=True)
    return dict(target=(0.1, 0, 2.75), lens=74)


def card_3():
    """Brontomino col Citofono Rotto: "Pronto?" Da un'ora."""
    citofono()
    yield
    with posed((-0.55, -0.6, 0), (0, 0, 52)):
        monster((0, 0, 0), 4.2, 2.5, "pera", "viola", spots="salvia", belly="c9f0d8", eyes=((-0.42, 0.24, 0.38), (0.42, 0.24, 0.38)), open_=0.6, look=(-0.5, -1, 0.1), iris="ffb52e",
                mouth="grande", mouth_w=0.6, mouth_h=0.34, mouth_v=-0.44, head=("corno", "orecchie"), hands=((-1, (-1.5, -0.7, 1.35), "aperta", 0.48), (1, (1.2, -1.5, 1.2), "presa", 0.42)), tail=True)
    for i, z in enumerate((3.35, 3.0, 2.65)):
        tube("urlo", [(1.05, -1.6, z, 0.045), (1.55, -1.6, z + (1 - i) * 0.18, 0.045)], flat("ffffff", glow=1), per=2, seg=6)
    return dict(target=(0, 0, 2.85), lens=72)


def card_4():
    """Gnonocchio il Brontolone: seduto in fondo alle scale, col muso lungo."""
    scale()
    yield
    monster((0, -0.5, 0), 3.0, 2.9, "uovo", "mattone", belly=None, spots="ocra", eyes=((-0.34, 0.24, 0.42), (0.34, 0.24, 0.42)), open_=0.42, tilt=26, look=(0, -1, -0.3), iris="2f9f5a",
            mouth="broncio", mouth_v=-0.22, mouth_w=0.6, head=("ciuffo",), legs="seduto", hands=((1, (0.95, -1.7, 0.95), "presa", 0.42), (-1, (-0.95, -1.7, 0.95), "presa", 0.42)))
    return dict(eye_at=(-1.6, -11, 1.2), target=(0, 0, 2.15), lens=80)


def card_6():
    """Sgramino senza Ascensore: crollato al terzo piano. Ne mancano due."""
    scale()
    yield
    with posed((0.1, 0.4, 0.95), (-72, 0, 12)):
        monster((0, 0, -2.1), 3.9, 2.4, "fagiolo", "malva", spots="ocra", eyes=((-0.34, 0.24, 0.4), (0.34, 0.24, 0.4)), open_=0.35, tilt=-18, look=(0.2, -1, 0), iris="4a90d9",
                mouth="grande", mouth_w=0.45, mouth_h=0.26, mouth_v=-0.36, head=("corna",), hands=((1, (2.0, 0.1, 1.2), "aperta", 0.5), (-1, (-2.0, 0.1, 0.6), "aperta", 0.5)))
    for x, y in ((-1.5, 0.9), (1.55, 1.1), (-1.8, 0.2)):
        ball("goccia", (x, y, 0.6), (0.1, 0.1, 0.15), flat("7fd0e8", coat=0.8))
    return dict(eye_at=(-0.5, -7.5, 9.5), target=(0.1, 1.3, 0.55), lens=80)


def card_10():
    """Blazzignac col Citofono Rotto: impigliato nel filo, a testa in giù."""
    citofono()
    sparks((2.0, 0.6, 5.4), 0.9)
    yield
    with posed((-0.4, -0.5, 6.0), (0, 172, 0)):
        monster((0, 0, 0), 4.0, 2.5, "patata", "salvia", spots="malva", belly="ffc9d8", eyes=((-0.36, 0.26, 0.4), (0.34, 0.3, 0.34)), open_=0.98, look=(0.4, -1, 0.3), iris="c9761f", pupil=0.28,
                mouth="grande", mouth_w=0.5, mouth_h=0.28, mouth_v=-0.4, head=("orecchie",), hands=((1, (1.8, -0.7, 3.6), "aperta", 0.5), (-1, (-1.5, -0.8, 3.9), "aperta", 0.5)))
    cord([(-0.7, -0.6, 8.6), (-0.8, -0.9, 6.4), (0.5, -1.5, 5.1), (-1.5, -1.2, 4.4), (0.6, -1.6, 3.9), (2.0, 0.6, 3.6)], 70)
    handset((1.55, -1.2, 1.35), (0, 38, 0), 1.0)
    return dict(target=(0, 0, 3.6), lens=68)


def card_11():
    """Grucconocchio dell'Assemblea: discute col vicino. Il vicino e lo stesso di sempre."""
    riunione()
    yield
    with posed((-1.35, 0, 0.2), (0, 6, 48), 0.86):
        monster((0, 0, 0), 4.4, 2.2, "torre", "mattone", spots="ocra", coat="strisce", eyes=((-0.4, 0.3, 0.34), (0.4, 0.3, 0.34)), open_=0.55, tilt=24, iris="2f9fd0",
                mouth="grande", mouth_w=0.62, mouth_h=0.4, mouth_v=-0.42, head=("spine",), legs=False, hands=((1, (1.0, -1.7, 3.3), "punta", 0.5), (-1, (-0.9, -1.4, 1.9), "presa", 0.42)))
    with posed((1.55, 0, 0.2), (0, -5, -48), 0.8):
        monster((0, 0, 0), 3.6, 2.6, "uovo", "salvia", eyes=((0, 0.3, 0.6),), open_=0.5, tilt=0, iris="e2382e", belly=None,
                mouth="broncio", mouth_v=-0.36, mouth_w=0.5, head=("corno",), legs=False, hands=((-1, (-1.4, -1.2, 1.9), "presa", 0.45), (1, (1.2, -1.4, 2.0), "presa", 0.45)), seed=4)
    return dict(target=(0.05, 0, 3.2), lens=70)


def card_13():
    """Blambapone del Pianerottolo: il pianerottolo è suo. Tutto."""
    pianerottolo()
    yield
    with posed((0.5, -0.8, -1.5), (0, -7, -8), 1.62):
        monster((0, 0, 0), 3.8, 2.9, "uovo", "malva", spots="viola", eyes=((-0.34, 0.26, 0.36), (0.02, 0.4, 0.42), (0.38, 0.24, 0.34)), open_=0.62, iris="2f9f5a",
                mouth="sorriso", mouth_v=-0.22, mouth_w=0.7, head=("corna",), legs=False, hands=((-1, (-1.5, -1.0, 2.6), "aperta", 0.5),))
    return dict(eye_at=(-0.6, -11.5, 2.4), target=(0.35, 0, 3.35), lens=82)


def card_14():
    """Bronbidorso il Ficcanaso: passava di qui per caso. Come sempre."""
    pianerottolo(-0.9)
    yield
    with posed((3.0, -0.9, 0.2), (0, -30, -14), 1.1):
        monster((0, 0, 0), 4.0, 2.3, "patata", "ocra", spots="salvia", eyes=((-0.36, 0.3, 0.44), (0.36, 0.3, 0.44)), open_=0.95, look=(-0.7, -1, 0.1), iris="8a3fd0", pupil=0.34,
                mouth="o", mouth_v=-0.36, nose="e2563a", head=("antenne",), hands=((-1, (-1.7, -0.6, 1.5), "aperta", 0.45),))
    return dict(target=(0.1, 0, 2.95), lens=70)


def card_17():
    """Gnogabrax in Ciabatte: legge il giornale sul tuo zerbino."""
    pianerottolo(1.4)
    yield
    with posed((0, -0.7, 0), (0, 0, -10)):
        monster((0, 0, 0), 3.5, 2.7, "pera", "salvia", spots="viola", eyes=((-0.44, 0.34, 0.38), (0.44, 0.34, 0.38)), open_=0.5, look=(0, -1, -0.5), iris="c9761f",
                mouth="storta", mouth_v=-0.2, mouth_w=0.4, legs="seduto", hands=((1, (1.05, -1.65, 1.75), "presa", 0.45), (-1, (-1.05, -1.65, 1.75), "presa", 0.45)), hat="bigodini")
        for s in (-1, 1):
            slipper((s * 1.0, -2.05, 0.42), (0, s * 10, 0), "f0406a", 0.85)
            t = empty((s * 0.52, -1.85, 1.55), (0, 0, s * 16))
            box("giornale", (1.05, 0.03, 1.35), flat(PAPER), parent=t, bevel=0.01)
            box("titolo", (0.8, 0.04, 0.16), flat(INK), (0, -0.01, 0.5), parent=t, bevel=0.005)
            for q in range(4):
                box("riga", (0.8, 0.04, 0.05), flat("8a86a0"), (0, -0.01, 0.24 - q * 0.14), parent=t, bevel=0.003)
            box("foto", (0.5, 0.04, 0.3), flat("ffd23a" if s < 0 else "46b8a4"), (0, -0.012, -0.44), parent=t, bevel=0.005)
    return dict(eye_at=(-0.6, -11.5, 2.6), target=(0, 0, 2.35), lens=77)


def card_20():
    """Trunedorso il Brontolone: piccolo, ma lo sentono fino al sesto piano."""
    cortile()
    box("coperchio", (2.25, 1.95, 0.24), flat("2f7d42", coat=0.3), (0, 0, 2.78), bevel=0.08)
    yield
    with posed((0, -0.1, 2.9), (0, 0, 0), 0.6):
        monster((0, 0, 0), 3.4, 2.9, "uovo", "viola", coat="pelo", eyes=((-0.32, 0.26, 0.44), (0.32, 0.26, 0.44)), open_=0.45, tilt=30, iris="ffd23a",
                mouth="grande", mouth_w=0.72, mouth_h=0.44, mouth_v=-0.36, head=("corna",), hands=((1, (1.75, -0.6, 3.7), "presa", 0.5), (-1, (-1.75, -0.6, 3.7), "presa", 0.5)))
    for a in (30, 62, 90, 118, 150):
        d = V((math.cos(math.radians(a)), 0, math.sin(math.radians(a))))
        c = V((0, -0.2, 4.1))
        tube("urlo", [(*(c + d * 1.75), 0.05), (*(c + d * 2.15), 0.05)], flat("ffffff", glow=1), per=2, seg=6)
    return dict(eye_at=(-0.8, -11.0, 0.9), target=(0, 0, 3.15), lens=74)


def card_23():
    """Gruzilla del Sottoscala: sono in tre, l'affitto lo paga uno."""
    sottoscala()
    yield
    with posed((-1.05, -0.9, 0), (0, 0, 8), 0.62):
        monster((0, 0, 0), 3.2, 2.3, "pera", "salvia", eyes=((-0.42, 0.26, 0.42), (0.42, 0.26, 0.42)), open_=0.8, iris="d9442e", mouth="sorriso", mouth_v=-0.42, mouth_w=0.5, head=("antenne",),
                hands=((-1, (-1.5, -0.7, 2.5), "aperta", 0.45), (1, (1.2, -0.8, 1.0), "presa", 0.42)))
    with posed((1.05, -0.8, 0), (0, 0, -10), 0.72):
        monster((0, 0, 0), 2.9, 2.8, "uovo", "mattone", spots="ocra", belly=None, eyes=((0, 0.26, 0.62),), open_=0.6, iris="2f9fd0", mouth="grande", mouth_v=-0.4, mouth_w=0.45, mouth_h=0.24, head=("spine",),
                hands=((-1, (-1.6, -0.6, 1.1), "presa", 0.42), (1, (1.7, -0.6, 2.4), "aperta", 0.45)), seed=5)
    with posed((0.0, -0.4, 2.1), (0, -6, 0), 0.66):
        monster((0, 0, 0), 3.4, 2.4, "torre", "malva", coat="strisce", spots="viola", eyes=((-0.4, 0.22, 0.32), (0.4, 0.22, 0.32), (0, 0.5, 0.3)), open_=0.9, iris="2f9f5a", mouth="grande", mouth_v=-0.42, mouth_w=0.5, mouth_h=0.26, head=("corna",),
                hands=((-1, (-1.9, -0.6, 2.9), "aperta", 0.5), (1, (1.9, -0.6, 2.9), "aperta", 0.5)), seed=7)
    return dict(target=(0, 0, 2.7), lens=73)


def card_24():
    """Morlatto il Moroso: se ne va in punta di piedi, col malloppo."""
    cassette()
    yield
    with posed((0.25, -0.6, 0.1), (0, -9, -56)):
        monster((0, 0, 0), 3.9, 2.3, "pera", "viola", spots="malva", eyes=((-0.42, 0.28, 0.38), (0.42, 0.28, 0.38)), open_=0.7, look=(0.9, -0.75, 0), iris="ffd23a", pupil=0.34,
                mouth="sorriso", mouth_v=-0.42, mouth_w=0.6, head=("orecchie",), hands=((-1, (-0.8, -1.6, 2.7), "aperta", 0.48), (1, (0.95, 0.6, 3.0), "presa", 0.5)), tail=True)
    sack = flat("d9b06a")
    ball("sacco", (1.75, -0.3, 2.75), (0.78, 0.66, 0.8), sack)
    tube("collo", [(1.35, -0.6, 3.4, 0.24), (1.2, -0.7, 3.62, 0.12), (1.08, -0.8, 3.9, 0.26)], sack)
    lathe("toppa", [(0, 0), (0.34, 0), (0.34, 0.06), (0, 0.06)], flat("f7c23a", coat=0.8), (1.75, -0.93, 2.75), (90, 0, 0))
    coins(((2.0, -1.5, 0, 2), (2.45, -1.0, 0, 1), (1.45, -1.9, 0, 1), (2.2, -2.0, 0, 1)))
    ball("moneta", (2.1, -1.1, 1.6), (0.24, 0.06, 0.24), flat("f7c23a", coat=0.9), (0, 0, 30))
    return dict(target=(0.15, 0, 2.7), lens=73)


def card_39():
    """Morgnac Mai Salutato: stavolta non puoi non vederlo."""
    ascensore()
    yield
    monster((0.5, -0.4, 0), 4.2, 2.7, "fagiolo", "ocra", spots="mattone", belly="fff3c0", eyes=((-0.34, 0.22, 0.42), (0.34, 0.22, 0.42)), open_=0.98, look=(-0.1, -1, 0.05), iris="2f9f8a", pupil=0.5,
            mouth="grande", mouth_v=-0.36, mouth_w=0.6, mouth_h=0.26, head=("ciuffo",), hands=((1, (1.8, -0.8, 1.3), "aperta", 0.44),))
    with posed((-1.3, -3.2, 2.55), (0, -8, 0), 1.45):
        # la mano che saluta, vicinissima
        monster_hand("ocra")
    return dict(eye_at=(-0.2, -8.2, 1.5), target=(0.05, 0, 2.75), lens=46)


def card_53():
    """Morrupone Mai Salutato: ciao. Ciao! CIAO!"""
    pianerottolo(-2.1)
    yield
    with posed((1.2, 0.2, 0), (0, 0, 128), 1.18):
        monster((0, 0, 0), 4.0, 2.4, "torre", "salvia", spots="viola", coat="strisce", eyes=((-0.4, 0.26, 0.36), (0.4, 0.26, 0.36)), open_=0.4, iris="ffd23a", mouth="broncio", mouth_v=-0.42, mouth_w=0.4, head=("corna",),
                hands=((-1, (-1.3, -0.8, 1.4), "presa", 0.42), (1, (1.3, -0.8, 1.4), "presa", 0.42)), tail=True)
    with posed((-0.95, -1.5, 0), (0, 5, 16), 0.62):
        monster((0, 0, 0), 3.1, 2.7, "uovo", "malva", eyes=((-0.34, 0.26, 0.5), (0.34, 0.26, 0.5)), open_=0.8, tilt=-22, look=(0.5, -1, 0.7), iris="4a90d9", pupil=0.52, mouth="grande", mouth_v=-0.42, mouth_w=0.45, mouth_h=0.24, head=("antenne",),
                hands=((1, (1.7, -0.6, 3.6), "aperta", 0.5), (-1, (-1.9, -0.6, 3.2), "aperta", 0.5)))
    return dict(target=(0.15, 0, 2.8), lens=71)


def card_60():
    """Zumtorello dell'Assemblea: ha chiesto la parola nel 2009 e non l'ha più ridata."""
    riunione()
    yield
    with posed((0, -1.4, 1.54), (0, -4, 14), 0.92):
        monster((0, 0, 0), 3.9, 2.2, "pera", "mattone", belly="ffd0a0", eyes=((-0.42, 0.3, 0.36), (0, 0.44, 0.34), (0.42, 0.3, 0.36)), open_=0.7, tilt=14, iris="2f9f5a",
                mouth="grande", mouth_w=0.6, mouth_h=0.3, mouth_v=-0.42, head=("corno",), hands=((-1, (-1.7, -0.7, 3.8), "punta", 0.5), (1, (1.0, -1.35, 2.05), "presa", 0.46)))
        t = empty((0.42, -1.2, 2.3), (0, 0, 0), 1.25)
        lathe("megafono", [(0, 0), (0.12, 0), (0.18, 0.5), (0.5, 1.05), (0.44, 1.05), (0, 0.6)], flat("fffaf0", coat=0.5), (0, 0, 0), (0, 68, -28), parent=t)
        lathe("bordo", [(0.46, 1.0), (0.55, 1.0), (0.55, 1.12), (0.46, 1.12), (0.46, 1.0)], flat("e2382e", coat=0.5), (0, 0, 0), (0, 68, -28), parent=t)
    return dict(eye_at=(-0.8, -11.5, 0.9), target=(0, 0, 3.4), lens=70)


def card_66():
    """Riccomino il Ficcanaso: si cala dal balcone di sopra per salutare. Per sapere."""
    balcone()
    yield
    with posed((-0.2, -0.6, 8.4), (0, 184, 0), 1.05):
        monster((0, 0, 0), 5.0, 2.6, "torre", "malva", spots="salvia", belly="ffe2b0", eyes=((-0.4, 0.26, 0.42), (0.4, 0.26, 0.42)), open_=0.95, look=(0.3, -1, 0.1), iris="2fa86a", pupil=0.36,
                mouth="sorriso", mouth_v=-0.4, mouth_w=0.6, nose="ffd23a", head=("orecchie",), hands=((1, (1.8, -0.8, 5.1), "aperta", 0.55), (-1, (-1.75, -0.8, 4.4), "aperta", 0.55)))
    return dict(eye_at=(-0.8, -11.5, 2.4), target=(0, 0, 3.6), lens=67)


def card_81():
    """Mornebrax Mai Salutato: aveva portato i fiori."""
    bacheca()
    yield
    with posed((-0.1, -0.7, 0), (0, 0, 20)):
        monster((0, 0, 0), 3.9, 2.9, "fagiolo", "salvia", coat="pelo", eyes=((-0.34, 0.2, 0.44), (0.34, 0.2, 0.44)), open_=0.62, tilt=-28, look=(-0.3, -1, 0.35), iris="4a90d9", pupil=0.55,
                mouth="broncio", mouth_v=-0.4, mouth_w=0.35, nose="f26a9c", legs="seduto", hands=((1, (1.05, -1.75, 1.75), "presa", 0.42), (-1, (-1.85, -0.9, 0.7), "aperta", 0.4)))
        flowers((1.05, -1.95, 2.2), (6, 14, 0), 1.05)
        ball("lacrima", (-0.62, -1.4, 2.45), (0.1, 0.08, 0.18), flat("7fd0e8", coat=0.9))
    return dict(eye_at=(-0.8, -11.5, 2.9), target=(0.05, 0, 2.75), lens=71)


def card_88():
    """Zumzzignac col Citofono Rotto: l'ha aggiustato. A morsi."""
    citofono(broken=True)
    sparks((2.2, -0.9, 4.6), 1.0)
    yield
    with posed((-0.35, -0.6, -0.4), (0, 10, 34), 1.15):
        monster((0, 0, 0), 4.3, 2.8, "uovo", "viola", coat="pelo", eyes=((-0.36, 0.34, 0.4), (0.36, 0.34, 0.4)), open_=0.5, tilt=26, iris="e2382e", pupil=0.32,
                mouth="grande", mouth_w=0.7, mouth_h=0.4, mouth_v=-0.22, head=("corna",), hands=((1, (1.55, -1.5, 2.7), "presa", 0.48), (-1, (-1.75, -0.5, 1.5), "aperta", 0.44)))
        t = empty((1.0, -1.75, 2.35), (0, 62, -14), 0.62)
        box("piastra", (1.4, 0.3, 2.6), flat("b4bccf", coat=0.6), parent=t, bevel=0.08)
        for j in range(4):
            for i in (-1, 1):
                lathe("tasto", [(0, 0), (0.15, 0), (0.14, 0.08), (0, 0.1)], flat("ff5a2e" if (i + j) % 3 == 0 else "ffd23a", coat=0.4), (i * 0.34, -0.15, 0.9 - j * 0.5), (90, 0, 0), seg=20, parent=t)
    return dict(target=(0.1, 0, 3.0), lens=68)


def card_98():
    """Bronccoldo il Ficcanaso: col bicchiere sulla porta si sente anche il frigo."""
    pianerottolo(-1.9)
    yield
    with posed((0.75, 0.0, 0), (0, -12, -62), 1.1):
        monster((0, 0, 0), 3.9, 2.4, "pera", "ocra", spots="viola", coat="strisce", eyes=((-0.44, 0.28, 0.4), (0.44, 0.28, 0.4)), open_=0.75, look=(0.85, -0.6, 0.3), iris="2f9fd0",
                mouth="sorriso", mouth_v=-0.42, mouth_w=0.6, nose="e2563a", head=("ciuffo",), hands=((-1, (-0.6, -1.5, 3.2), "presa", 0.5), (1, (1.35, -0.6, 1.15), "aperta", 0.44)), tail=True)
    lathe("bicchiere", [(0, 0), (0.26, 0), (0.36, 0.75), (0.3, 0.75), (0, 0.1)], flat("bfeaf2", coat=0.9), (-1.05, -0.4, 3.65), (0, -90, -20))
    return dict(target=(0.05, 0, 2.8), lens=72)


def card_109():
    """Grularello il Moroso: i soldi ce li ha. È seduto sopra."""
    cantina()
    rng = random.Random(12)
    spots = []
    for i in range(60):
        a, d = rng.uniform(0, math.tau), rng.uniform(0.6, 2.7)
        spots.append((math.cos(a) * d, -0.7 + math.sin(a) * d * 0.75, max(0, 1.15 - d * 0.42) * rng.uniform(0.7, 1), rng.randint(1, 3)))
    ball("mucchio", (0, -0.5, 0), (2.3, 1.7, 1.0), flat("d99a22", coat=0.6))
    yield
    coins(spots, 3)
    with posed((0, -0.5, 0.95), (0, 0, -8), 0.95):
        monster((0, 0, 0), 4.0, 3.1, "uovo", "malva", spots="ocra", eyes=((-0.4, 0.3, 0.36), (0.0, 0.36, 0.42), (0.4, 0.3, 0.36)), open_=0.55, tilt=14, look=(0, -1, -0.2), iris="2f9f5a",
                mouth="grande", mouth_w=0.66, mouth_h=0.28, mouth_v=-0.2, head=("corna",), legs="seduto", hands=((1, (1.9, -0.8, 2.6), "presa", 0.48), (-1, (-1.5, -1.2, 1.3), "presa", 0.42)))
        ball("moneta", (1.95, -1.1, 3.05), (0.42, 0.09, 0.42), flat("f7c23a", coat=0.9), (0, 0, 10))
        ball("rilievo", (1.95, -1.18, 3.05), (0.26, 0.06, 0.26), flat("ffe07a", coat=0.9), (0, 0, 10))
    return dict(eye_at=(-1.0, -11.0, 5.2), target=(0, 0, 2.7), lens=68)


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
