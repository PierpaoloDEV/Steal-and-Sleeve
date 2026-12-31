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
from monsters import COLORS, HATS, INK, mob, monster, posed  # noqa: E402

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


def tetto(night=False):
    """Il tetto: tegole, comignoli, antenne e la città in fondo."""
    box("cielo", (30, 0.1, 24), flat("26306e" if night else "8fd2f0", glow=1), (0, 9, 6), bevel=0.01)
    if night:
        ball("luna", (2.2, 8.6, 8.4), 1.1, flat("ffe88a", glow=1))
        for x, z in ((-3.4, 9.2), (-1.8, 7.9), (0.2, 9.6), (-0.6, 8.7), (-3.9, 7.2), (3.9, 9.8)):
            ball("stella", (x, 8.6, z), 0.08, flat("fffaf0", glow=1))
    for x, z, q in () if night else ((-2.7, 8.3, 1.0), (2.9, 9.2, 0.8)):
        for dx, r in ((-0.9, 0.55), (0, 0.8), (0.9, 0.6)):
            ball("nuvola", (x + dx * q, 8.6, z + r * 0.3), r * q, flat("ffffff", glow=1))
    rng = random.Random(4)
    for i in range(9):
        h = rng.uniform(2.6, 5.2)
        x = -6.4 + i * 1.6
        box("palazzo", (1.7, 0.4, h), flat(rng.choice(["5a4a8a", "6a5a9a"] if night else ["f0a878", "e8c08a", "d98a7a"])), (x, 7, h / 2), bevel=0.02)
        for j in range(3):
            lit = rng.random() < 0.4
            box("finestra", (0.4, 0.1, 0.5), flat("ffe27a" if lit else "5f8fb8", glow=1 if lit else 0), (x + rng.choice((-0.4, 0.4)), 6.76, h - 0.6 - j * 0.85), bevel=0.01)
    clay = ["d9623a", "e27a48", "c9552c"]
    for j in range(11):
        for i in range(-7, 8):
            box("tegola", (0.86, 1.0, 0.16), flat(rng.choice(clay)), (i * 0.88 + (j % 2) * 0.44, 2.6 - j * 0.85, -0.04), (7, 0, 0), bevel=0.06)
    for x, h in ((-2.75, 2.3), (3.0, 1.7)):
        box("comignolo", (1.0, 0.9, h), flat("c98a6a"), (x, 1.7, h / 2), bevel=0.03)
        box("cappello", (1.25, 1.15, 0.2), flat("8f5a48"), (x, 1.7, h + 0.05), bevel=0.04)
    HATS["antenna"]((2.2, 2.0, 0.6), 2.2)
    HATS["antenna"]((-1.6, 2.4, 0.4), 1.7)


def washer(x, z=0.0, inside="3a4a78"):
    white, grey = flat("f4f6fb", coat=0.4), flat("a8b4cc", coat=0.5)
    box("lavatrice", (1.95, 1.3, 2.4), white, (x, 0.95, z + 1.2), bevel=0.07)
    box("cruscotto", (1.8, 0.06, 0.4), grey, (x, 0.29, z + 2.1), bevel=0.02)
    for q, c in ((-0.6, "e2382e"), (0.55, "ffd23a")):
        lathe("manopola", [(0, 0), (0.13, 0), (0.11, 0.1), (0, 0.1)], flat(c, coat=0.5), (x + q, 0.27, z + 2.1), (90, 0, 0), seg=20)
    lathe("oblo", [(0.56, 0), (0.76, 0), (0.7, 0.14), (0.56, 0.14), (0.56, 0)], grey, (x, 0.3, z + 1.05), (90, 0, 0))
    lathe("vetro", [(0, 0), (0.58, 0), (0, 0.1)], flat(inside, coat=0.8), (x, 0.29, z + 1.05), (90, 0, 0))


def lavanderia():
    """La lavanderia: le lavatrici in fila, detersivi, calzini stesi, bolle."""
    wall(high="bfe6e8", low="f4f6fb", line="4a90d9", at=2.6)
    floor("cfe3ea", "7fb0c9")
    for x, c in ((-2.1, "46b8a4"), (0.0, "f26a9c"), (2.1, "8f63ea")):
        washer(x, inside=c)
    for x, c, h in ((-2.5, "e2382e", 0.7), (-1.9, "ffd23a", 0.9), (0.2, "4fae5c", 0.75), (1.8, "4a90d9", 0.95), (2.4, "f0853a", 0.65)):
        lathe("flacone", [(0, 0), (0.24, 0), (0.26, h * 0.7), (0.1, h), (0, h)], flat(c, coat=0.6), (x, 0.9, 2.4))
        lathe("tappo", [(0, 0), (0.13, 0), (0.11, 0.18), (0, 0.18)], flat(PAPER), (x, 0.9, 2.4 + h))
    tube("corda", [(-6, 0.9, 6.5, 0.025), (0, 0.9, 6.15, 0.025), (6, 0.9, 6.5, 0.025)], flat(INK), seg=6)
    for x, c in ((-2.4, "e2382e"), (-1.5, "ffd23a"), (-0.5, "46b8a4"), (0.6, "f26a9c"), (1.6, "4a90d9"), (2.5, "f0853a")):
        tube("calzino", [(x, 0.85, 6.2, 0.17), (x, 0.85, 5.6, 0.16), (x + 0.12, 0.8, 5.35, 0.19), (x + 0.36, 0.75, 5.25, 0.15)], flat(c))
        tube("bordo", [(x, 0.85, 6.22, 0.185), (x, 0.85, 6.06, 0.185)], flat(PAPER), per=2)


def bubbles(spots):
    for x, y, z, r in spots:
        ball("bolla", (x, y, z), r, flat("d8f4ff", coat=0.9))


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


def umbrella(at, rot, color="e2382e", size=1.0):
    t = empty(at, rot, size)
    tube("asta", [(0, 0, -1.4, 0.05), (0, 0, 0.9, 0.05)], flat("8c4a2b"), per=2).parent = t
    lathe("ombrello", [(0, 0.95), (0.6, 0.82), (1.15, 0.45), (1.35, 0.05), (1.25, 0.08), (0, 0.6)], flat(color, coat=0.4), parent=t)


def balloons(at, hand, colors=("e2382e", "ffd23a", "4a90d9", "4fae5c", "f26a9c")):
    x, y, z = at
    for i, c in enumerate(colors):
        a = i * math.tau / len(colors)
        p = V((x + math.cos(a) * 0.75, y + math.sin(a) * 0.4, z + math.sin(a) * 0.6))
        ball("palloncino", p, (0.55, 0.5, 0.66), flat(c, coat=0.8))
        tube("spago", [(*(p - V((0, 0, 0.64))), 0.02), (*((p + V(hand)) / 2 + V((0, 0, -0.2))), 0.02), (*hand, 0.02)], flat(PAPER), seg=6)


def vacuum(at, rot, size=1.0):
    t = empty(at, rot, size)
    ball("aspirapolvere", (0, 0, 0.6), (0.75, 1.15, 0.55), flat("e2382e", coat=0.8)).parent = t
    ball("muso", (0, -0.75, 0.62), (0.5, 0.5, 0.42), flat("4a4460", coat=0.6)).parent = t
    for x in (-0.68, 0.68):
        lathe("ruota", [(0, -0.12), (0.42, -0.12), (0.42, 0.12), (0, 0.12)], flat("2c2838", coat=0.5), (x, 0.45, 0.42), (0, 90, 0), parent=t)
    tube("tubo", [(0, -1.1, 0.65, 0.14), (0.2, -1.8, 1.0, 0.13), (0.9, -2.0, 0.5, 0.13), (1.4, -2.0, 0.15, 0.13)], flat("6a6484", coat=0.5)).parent = t
    box("spazzola", (0.8, 0.3, 0.16), flat("4a4460"), (1.6, -2.0, 0.1), parent=t, bevel=0.04)


def chair(at, rot=(0, 0, 0), size=1.0, color="e2763a"):
    t = empty(at, rot, size)
    box("sedile", (1.15, 1.0, 0.14), flat(color, coat=0.4), (0, 0, 1.0), parent=t, bevel=0.05)
    box("schienale", (1.1, 0.12, 0.75), flat(color, coat=0.4), (0, 0.45, 1.9), parent=t, bevel=0.06)
    for x in (-0.45, 0.45):
        for y in (-0.4, 0.45):
            tube("gamba", [(x, y, 0, 0.05), (x, y, 2.0 if y > 0 else 1.0, 0.05)], flat("6a6484"), per=2, seg=8).parent = t


def crown(at, rot=(0, 0, 0), size=1.0):
    t = empty(at, rot, size)
    gold = flat("f7c23a", coat=0.9)
    lathe("corona", [(0.55, 0), (0.62, 0), (0.62, 0.32), (0.55, 0.32), (0.55, 0)], gold, parent=t)
    for i in range(7):
        a = i * math.tau / 7
        p = V((math.cos(a) * 0.58, math.sin(a) * 0.58, 0.25))
        tube("punta", [(*p, 0.16), (*(p * 1.05 + V((0, 0, 0.42))), 0.03)], gold, per=2).parent = t
        ball("gemma", p * 1.06 + V((0, 0, 0.5)), 0.08, flat("e2382e", coat=0.9)).parent = t


def shades(at, size=1.0, rot=(0, 0, 0)):
    t = empty(at, rot, size)
    for x in (-0.42, 0.42):
        lathe("lente", [(0, 0), (0.38, 0), (0.34, 0.08), (0, 0.1)], flat("2c2838", coat=0.9), (x, 0, 0), (90, 0, 0), parent=t)
    box("ponte", (0.3, 0.08, 0.1), flat("2c2838"), (0, -0.03, 0.08), parent=t, bevel=0.02)


def notes(spots, color="2c2838"):
    for x, y, z, r in spots:
        t = empty((x, y, z), (0, r, 0))
        for q in (0, 0.42):
            ball("nota", (q, 0, 0), (0.17, 0.08, 0.13), flat(color)).parent = t
            tube("gambo", [(q + 0.14, 0, 0, 0.03), (q + 0.14, 0, 0.6, 0.03)], flat(color), per=2, seg=6).parent = t
        box("barra", (0.46, 0.07, 0.13), flat(color), (0.35, 0, 0.6), parent=t, bevel=0.01)


def zeds(at, size=1.0):
    x, y, z = at
    for i in range(3):
        q = size * (0.13 + i * 0.05)
        c = V((x + i * 0.34 * size, y, z + i * 0.46 * size))
        corners = [c + V(p) * q for p in ((-1, 0, 1), (1, 0, 1), (-1, 0, -1), (1, 0, -1))]
        for u, v in zip(corners, corners[1:]):
            tube("zeta", [(*u, 0.055), (*v, 0.055)], flat("ffffff", glow=1), per=2, seg=8)


def strokes(at, angles, near, far, color="ffffff"):
    """Le lineette di uno scatto o di un urlo attorno a `at`."""
    c = V(at)
    for a in angles:
        d = V((math.cos(math.radians(a)), 0, math.sin(math.radians(a))))
        tube("lineetta", [(*(c + d * near), 0.045), (*(c + d * far), 0.045)], flat(color, glow=1), per=2, seg=6)


def bucket(at, rot=(0, 0, 0), size=1.0, color="e2563a"):
    t = empty(at, rot, size)
    lathe("secchio", [(0, 0), (0.42, 0), (0.55, 0.85), (0.48, 0.85), (0.38, 0.1), (0, 0.1)], flat(color, coat=0.5), parent=t)


def plant(at, size=1.0):
    t = empty(at, (0, 0, 0), size)
    lathe("vaso", [(0, 0), (0.42, 0), (0.6, 0.9), (0.5, 0.9), (0, 0.8)], flat("d9683c", coat=0.2), parent=t)
    tube("fusto", [(0, 0, 0.8, 0.07), (0.05, 0, 2.4, 0.05)], flat("7a5a34"), per=2).parent = t
    rows = []
    for i in range(16):
        a = i * 2.4
        z = 1.3 + i * 0.09
        d = V((math.cos(a), math.sin(a) * 0.7, 0.55))
        rows.append(((0.03, 0, z), d, V((0, 0, 1)), 1.0 - i * 0.02, 0.24, lambda q: k.mix(k.rgb("2f8a48"), k.rgb("7fd05a"), q)))
    k.feathers("foglie", rows, k.skin("foglie")).parent = t


def paper_stack(at, n, rot=0, seed=1):
    rng = random.Random(seed)
    for i in range(n):
        box("foglio", (1.0, 1.25, 0.09), flat(rng.choice([PAPER, "fff0cf", "e6ecf8"])), (at[0] + rng.uniform(-0.08, 0.08), at[1], at[2] + i * 0.1), (0, 0, rot + rng.uniform(-12, 12)), bevel=0.01)


# ---------------------------------------------------------------- le carte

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


def card_7():
    """Blatoffo del Pianerottolo: suona al vicino e fa finta di niente."""
    pianerottolo(-2.1)
    yield
    monster((1.1, -0.1, 0), 4.2, 2.1, "torre", "viola", spots="salvia", coat="strisce", eyes=((-0.34, 0.3, 0.36), (0.34, 0.3, 0.36)), open_=0.6, look=(0.6, -1, 0.35), iris="e8a81a",
            mouth="o", mouth_v=-0.4, head=("orecchie",), hands=((-1, (-0.35, 0.55, 2.7), "punta", 0.5), (1, (2.3, -0.8, 1.5), "aperta", 0.45)))
    return dict(target=(0.2, 0, 2.8), lens=73)


def card_8():
    """Tafognac col Citofono Rotto: schiaccia tutti i tasti e si tappa un orecchio."""
    citofono()
    yield
    monster((-0.45, -0.1, 0), 3.5, 2.5, "patata", "salvia", eyes=((0, 0.28, 0.5),), open_=0.55, tilt=12, look=(0.45, -1, 0.1), iris="c9761f",
            mouth="storta", head=("orecchie",), hands=((1, (1.35, 0.6, 3.75), "punta", 0.5), (-1, (-1.95, -0.75, 2.5), "aperta", 0.42)), hat="cassetta")
    return dict(target=(0.1, 0, 2.5), lens=77)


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


def card_12():
    """Cicccobrax del Sottoscala: guai a chi gli tocca la scopa."""
    sottoscala()
    yield
    monster((-0.1, -0.3, 0), 3.7, 2.5, "uovo", "salvia", coat="pelo", eyes=((0, 0.24, 0.56),), open_=0.62, iris="e2762e",
            mouth="broncio", mouth_v=-0.4, mouth_w=0.45, head=("corno",), hands=((1, (1.6, -1.0, 2.0), "presa", 0.45), (-1, (-1.6, -0.9, 1.5), "aperta", 0.42)))
    broom((1.6, -1.15, 0.15), (0, 5, 0), 1.0)
    return dict(target=(0, 0, 2.7), lens=73)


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


def card_15():
    """Tatoffo il Brontolone: batte la scopa sul soffitto. Sopra c'è il tetto."""
    pianerottolo(1.75)
    yield
    chair((-0.5, -0.5, 0), (0, 0, 12), 1.15)
    with posed((-0.5, -0.6, 1.2), (0, -5, 0), 0.8):
        mob(3.6, 2.6, "pera", "salvia", 2, "urlo", (1.0, -0.8, 4.6, "presa", 0.55), (-1.7, -0.7, 2.4, "presa"), spots="ocra", open_=0.45, tilt=28, head=("ciuffo",), iris="e2382e")
    broom((0.4, -1.3, 7.3), (180, 6, 0), 1.0)
    strokes((0.45, -1.3, 7.2), (200, 225, 315, 340), 0.8, 1.2)
    return dict(target=(0, 0, 3.6), lens=66)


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


def card_18():
    """Rizzibrax dell'Assemblea: al punto uno era già così."""
    riunione()
    yield
    with posed((-1.7, -1.4, 2.35), (0, 82, 0), 0.8):
        mob(4.2, 2.3, "pera", "malva", 2, "oh", (0.6, -1.3, 1.4, "aperta"), None, spots="viola", open_="dorme", head=("orecchie",), tail=False)
    zeds((1.0, -1.6, 4.1), 1.2)
    ball("goccia", (1.35, -2.2, 1.65), (0.3, 0.2, 0.05), flat("9fe4ff", coat=0.9))
    return dict(target=(0, 0, 3.0), lens=72)


def card_19():
    """Plombadorso del Pianerottolo: le ferie le fa al terzo piano."""
    pianerottolo(-2.0)
    poster("viaggio", (0.1, 1.42, 4.9), 1.25, (0, -4, 0), curl=0.5)
    umbrella((-1.7, 0.3, 2.9), (0, -14, 0), "ffd23a", 1.5)
    yield
    box("telo", (2.6, 3.4, 0.06), flat("4a90d9"), (0.2, -0.9, 0.05), (0, 0, 4), bevel=0.02)
    for q in (-0.9, 0, 0.9):
        box("riga", (0.35, 3.42, 0.07), flat(PAPER), (0.2 + q, -0.9, 0.055), (0, 0, 4), bevel=0.01)
    with posed((0.2, -0.6, 0.0), (-14, 0, 0), 0.86):
        b, face = mob(3.7, 2.7, "uovo", "mattone", 2, "riso", (1.6, -0.9, 2.3, "presa"), (-1.75, -0.4, 1.0, "aperta"), belly="ffd0a0", legs="seduto", hat="bigodini")
        shades(face.at(0, 0.27, 0.42), 1.05)
        lathe("bicchiere", [(0, 0), (0.2, 0), (0.32, 0.6), (0.26, 0.6), (0, 0.5)], flat("ff9d5c", coat=0.8), (1.65, -1.2, 2.3))
        tube("cannuccia", [(1.65, -1.2, 2.5, 0.035), (1.85, -1.2, 3.25, 0.035)], flat("e2382e"), per=2, seg=6)
    return dict(target=(0, 0, 2.9), lens=71)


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


def card_21():
    """Fronenocchio in Ciabatte: la buccia di banana era lì da martedì."""
    cortile(middle=False)
    yield
    with posed((0.5, -0.7, 1.6), (0, -52, 10), 0.92):
        mob(3.8, 2.4, "pera", "viola", 2, "urlo", (1.7, -0.7, 3.4, "aperta", 0.5), (-1.7, -0.7, 2.8, "aperta", 0.5), spots="ocra", open_=1.0, pupil=0.26, head=("orecchie",), iris="2f9f5a")
    slipper((1.75, -1.4, 5.0), (0, 40, 0), "46b8a4", 0.8)
    slipper((-0.6, -1.5, 5.6), (0, -70, 0), "46b8a4", 0.9)
    for a in (0, 90, 180, 270):
        d = V((math.cos(math.radians(a)), math.sin(math.radians(a)) * 0.8, 0))
        p = V((1.7, -1.5, 0.3))
        tube("buccia", [(*p, 0.12), (*(p + d * 0.42 + V((0, 0, -0.08))), 0.1), (*(p + d * 0.75 + V((0, 0, -0.22))), 0.04)], flat("ffd23a"), squash=0.5)
    strokes((1.7, -1.4, 0.5), (20, 160, 60, 120), 0.7, 1.05)
    return dict(target=(0, 0, 3.0), lens=71)


def card_22():
    """Polmbamino senza Ascensore: con la spesa, davanti a tutte quelle scale."""
    scale()
    shopping((1.55, -0.75, 0.52))
    yield
    monster((-0.35, -0.2, 0), 3.0, 2.8, "uovo", "malva", spots="viola", eyes=((-0.28, 0.32, 0.4), (0.3, 0.36, 0.33)), open_=0.62, tilt=-16, look=(0.1, -1, 0.35),
            mouth="grande", mouth_w=0.36, mouth_h=0.2, mouth_v=-0.3, head=("spine",), hands=((1, (1.35, -0.8, 1.42), "presa", 0.42), (-1, (-1.75, -0.7, 0.95), "aperta", 0.4)))
    return dict(target=(0.15, 0, 2.2), lens=80)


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


def card_25():
    """Blaruldo senza Ascensore: si è attrezzato."""
    scale()
    yield
    tube("corda", [(0.5, -0.9, 9, 0.07), (0.45, -0.9, 5.2, 0.07), (0.3, -0.9, 3.0, 0.07), (0.7, -0.9, 0.6, 0.07), (0.4, -0.9, 0.1, 0.07)], flat("f0d9a0"))
    with posed((-0.1, -0.5, 1.9), (0, -16, 0), 0.9):
        b, face = mob(3.6, 2.5, "patata", "ocra", 2, "denti", (0.95, -0.9, 3.9, "presa", 0.55), (0.35, -1.35, 1.7, "presa", 0.4), spots="mattone", open_=0.9, look=(0.1, -1, 0.7), belly="fff3c0")
        lathe("casco", [(1.2, 0), (1.05, 0.5), (0.6, 0.85), (0, 0.95)], flat("e2382e", coat=0.7), face.top(0, -0.5))
        ball("lampada", face.top(0, -0.1) + V((0, -1.05, 0)), 0.22, flat("fff2a0", glow=1))
    return dict(target=(0.1, 0, 3.4), lens=69)


def card_26():
    """Mortto Mai Salutato: saluta sempre lui per primo."""
    ascensore()
    yield
    monster((-0.45, -0.2, 0), 3.7, 2.6, "fagiolo", "viola", spots="malva", eyes=((-0.32, 0.2, 0.42), (0.32, 0.2, 0.42)), open_=0.72, tilt=-24, look=(0.1, -1, 0.3), iris="2f9f8a", pupil=0.5,
            mouth="broncio", mouth_v=-0.38, mouth_w=0.35, nose="f26a9c", head=("orecchie",), hands=((-1, (-1.95, -0.8, 3.3), "aperta", 0.5), (1, (1.15, -0.8, 1.0), "aperta", 0.42)))
    ball("lacrima", (0.42, -1.36, 2.3), (0.09, 0.07, 0.16), flat("7fd0e8", coat=0.9))
    return dict(target=(-0.05, 0, 2.6), lens=74)


def card_27():
    """Spepone il Ficcanaso: abita al primo, guarda al quarto."""
    balcone()
    yield
    with posed((0.1, -1.7, -3.6), (0, 3, 0)):
        b, face = monster((0, 0, 0), 9.6, 1.9, "torre", "salvia", spots="malva", coat="strisce", eyes=((-0.42, 0.24, 0.42), (0.42, 0.24, 0.42)), open_=0.95, look=(0.5, -1, 0.1), iris="c9761f", mouth="sorriso", mouth_v=-0.3, mouth_w=0.6,
                          nose="ffd23a", head=("antenne",), legs=False, hands=((1, (1.5, -0.6, 5.6), "aperta", 0.5), (-1, (-1.5, -0.6, 5.6), "aperta", 0.5)))
    return dict(eye_at=(-0.8, -11.5, 2.4), target=(0, 0, 3.4), lens=69)


def card_28():
    """Gnobizilla il Moroso: qui non c'è nessuno."""
    cortile()
    yield
    with posed((0, 0.0, 0.75)):
        mob(3.2, 2.0, "uovo", "ocra", 2, "oh", (0.75, -1.05, 1.95, "presa"), (-0.75, -1.05, 1.95, "presa"), legs=False, open_=0.98, pupil=0.3, look=(0.7, -1, 0.1), iris="4a90d9")
    t = empty((0.05, -0.1, 4.15), (-10, 9, 0))
    box("coperchio", (2.3, 2.0, 0.26), flat("2f7d42", coat=0.3), parent=t, bevel=0.09)
    box("maniglia", (0.8, 0.2, 0.16), flat("4fae5c", coat=0.3), (0, -0.7, 0.2), parent=t, bevel=0.04)
    poster("bolletta", (1.75, -1.6, 0.05), 1.0, (-88, 0, -25), curl=0.5)
    poster("bolletta", (-0.6, -1.5, 1.4), 0.9, (0, 8, 0), curl=0.5)
    return dict(target=(0, 0, 2.7), lens=76)


def card_29():
    """Bronzzirello dell'Assemblea: ha portato due o tre appunti."""
    riunione()
    yield
    with posed((0, 0.1, 0.4)):
        mob(4.2, 2.6, "uovo", "viola", 3, "oh", (1.95, -1.0, 3.6, "aperta", 0.5), None, legs=False, open_=0.75, head=("ciuffo",), iris="e8a81a", look=(0, -1, 0.1))
    for x, n, r in ((-1.75, 22, 4), (-0.62, 13, -6), (0.55, 11, 5), (1.7, 7, -4)):
        paper_stack((x, -1.75, 1.6), n, r, n)
    for x, y, z, r in ((2.3, -1.2, 5.6, 30), (-2.0, -1.0, 5.3, -24), (0.9, -0.9, 6.0, 14)):
        box("foglio", (0.8, 0.03, 1.0), flat(PAPER), (x, y, z), (12, r, 10), bevel=0.01)
    return dict(target=(0, 0, 3.4), lens=70)


def card_30():
    """Taneldo il Moroso: travestito da geranio."""
    pianerottolo(-2.0)
    yield
    with posed((0.35, -0.3, 0), (0, 0, 0), 1.05):
        mob(3.9, 3.0, "uovo", "malva", 2, "oh", (0.55, -1.85, 1.25, "presa", 0.38), (-0.55, -1.85, 1.25, "presa", 0.38), open_=0.95, pupil=0.32, look=(-0.8, -1, 0.05), iris="2f9f5a", spots="viola")
    HATS["geranio"]((0.35, -2.4, 1.15), 1.25)
    return dict(target=(0.1, 0, 2.55), lens=75)


def card_31():
    """Gruccopone dell'Assemblea: vota per sé, per la zia e per il gatto."""
    riunione()
    yield
    with posed((-0.2, 0.0, 0.1), (0, 8, 14)):
        mob(4.3, 2.5, "patata", "ocra", 2, "riso", (1.4, -1.6, 3.4, "presa", 0.5), (-1.7, -1.2, 3.3, "presa", 0.5), legs=False, spots="viola", open_=0.6, tilt=14, head=("corna",), iris="e2382e", more=((-1.6, -1.4, 2.1, "presa", 0.38),))
    for x, y, z, r in ((1.1, -1.8, 3.75, 10), (-1.9, -1.4, 3.7, -18), (-1.8, -1.6, 2.4, 12)):
        for i in range(3):
            box("scheda", (0.62, 0.02, 0.8), flat(PAPER), (x + i * 0.12, y - i * 0.03, z), (0, r + i * 14, 0), bevel=0.005)
        tube("spunta", [(x + 0.1, y - 0.14, z + 0.05, 0.035), (x + 0.2, y - 0.14, z - 0.1, 0.035), (x + 0.42, y - 0.14, z + 0.22, 0.035)], flat("e2382e"), per=1, seg=6)
    t = empty((1.35, -1.6, 2.05), (0, 0, -8))
    box("urna", (1.35, 1.0, 1.0), flat("4a90d9", coat=0.4), parent=t, bevel=0.05)
    box("fessura", (0.7, 0.12, 0.04), flat(INK), (0, 0, 0.5), parent=t, bevel=0.01)
    ball("bollo", (0, -0.5, 0), (0.28, 0.04, 0.28), flat(PAPER)).parent = t
    return dict(target=(0, 0, 3.2), lens=70)


def card_32():
    """Spefognac senza Ascensore: schiaccia il tasto dal 1998."""
    ascensore()
    yield
    monster((-0.25, -0.1, 0), 4.0, 2.2, "patata", "ocra", spots="mattone", eyes=((-0.36, 0.26, 0.34), (0.32, 0.32, 0.42)), open_=0.8, tilt=16, look=(-0.5, -1, 0.05), iris="8a3fd0",
            mouth="grande", mouth_w=0.5, mouth_h=0.22, mouth_v=-0.4, head=("spine",), hands=((-1, (-1.75, 0.9, 3.1), "punta", 0.5), (1, (1.55, -0.9, 1.9), "presa", 0.45)))
    return dict(target=(0, 0, 2.8), lens=73)


def card_33():
    """Patzzinocchio col Citofono Rotto: "Non toccare" era scritto piccolo."""
    citofono(broken=True)
    sparks((1.0, -0.6, 3.9), 1.3)
    yield
    with posed((-0.55, -0.6, 0.55), (0, -8, 0), 0.95):
        mob(3.9, 2.4, "pera", "viola", 2, "urlo", (1.6, -0.5, 3.4, "aperta", 0.5), (-1.7, -0.6, 3.4, "aperta", 0.5), open_=1.0, pupil=0.2, head=("spine", "ciuffo"), spots="salvia", coat="strisce", iris="ffd23a")
    for x, z, s in ((-2.1, 4.9, 1), (-0.5, 6.3, 1), (-2.3, 2.3, 1), (1.2, 1.7, -1)):
        tube("saetta", [(x, -1.2, z, 0.02), (x + 0.22 * s, -1.2, z - 0.35, 0.07), (x - 0.05 * s, -1.2, z - 0.42, 0.07), (x + 0.2 * s, -1.2, z - 0.9, 0.01)], flat("fff04a", glow=1), per=1, seg=6)
    return dict(target=(0, 0, 3.2), lens=70)


def card_34():
    """Bumino del Pianerottolo: fa la ruota. Nessuno gliel'ha chiesta."""
    pianerottolo(1.75)
    yield
    with posed((1.5, -0.6, 3.6), (0, -118, 0), 0.92):
        mob(3.8, 2.4, "fagiolo", "malva", 2, "riso", (2.0, -0.4, 3.2, "aperta", 0.5), (-2.0, -0.4, 3.2, "aperta", 0.5), spots="ocra", open_=0.95, head=("antenne",), iris="4a90d9", tail=True)
    for r in (2.6, 2.9):
        tube("scia", [(-0.2 + r * math.cos(a), -0.8, 2.9 + r * math.sin(a), 0.04) for a in (2.0, 2.3, 2.6, 2.9)], flat("ffffff", glow=1), seg=6)
    return dict(target=(0, 0, 2.9), lens=68)


def card_35():
    """Riccognac senza Ascensore: il frigo va al quinto."""
    scale()
    yield
    with posed((-0.15, -0.5, 0), (0, 10, 24)):
        mob(3.4, 2.7, "fagiolo", "mattone", 2, "denti", (1.3, -0.6, 3.3, "presa", 0.5), (-1.45, -0.6, 3.3, "presa", 0.5), open_=0.4, tilt=-16, spots="ocra", iris="4a90d9")
    t = empty((-0.0, -0.1, 4.75), (0, 14, 20))
    box("frigo", (1.9, 1.5, 3.0), flat("d8f0f4", coat=0.6), parent=t, bevel=0.14)
    box("riga", (1.92, 1.52, 0.05), flat("5f6680"), (0, 0, 0.55), parent=t, bevel=0.01)
    for z in (0.95, 0.1):
        box("maniglia", (0.1, 0.14, 0.55), flat("8a94ac", coat=0.6), (-0.7, -0.8, z), parent=t, bevel=0.03)
    poster("gatto", (0.3, -0.79, -0.35), 0.75, (0, 6, 0), t)
    for x, z in ((-1.7, 2.9), (1.75, 2.6), (-1.95, 2.3)):
        ball("goccia", (x, -1.0, z), (0.09, 0.07, 0.16), flat("7fd0e8", coat=0.8))
    return dict(target=(0.05, 0, 3.0), lens=69)


def card_36():
    """Blaccotto del Sottoscala: dorme così, dice che fa bene alla schiena."""
    sottoscala()
    yield
    with posed((-0.2, -0.9, 6.0), (0, 180, 0)):
        mob(4.2, 2.3, "pera", "viola", 2, "riso", (0.45, -1.35, 1.9, "presa", 0.5), (-0.45, -1.35, 1.6, "presa", 0.5), open_="dorme", spots="malva", head=("orecchie",), coat="strisce")
    tube("trave", [(-5, -0.9, 6.15, 0.16), (5, -0.9, 6.15, 0.16)], flat("c98a4c"), per=2)
    zeds((0.95, -1.4, 1.2), 1.0)
    return dict(target=(0, 0, 3.4), lens=68)


def card_37():
    """Bulapone senza Ascensore: a scendere, però, è comodissimo."""
    scale()
    yield
    with posed((0.2, 0.85, 3.85), (0, 34, -16), 0.82):
        mob(3.5, 2.6, "uovo", "salvia", 2, "urlo", (1.9, -0.6, 3.0, "aperta", 0.5), (-1.9, -0.6, 3.3, "aperta", 0.5), legs="seduto", open_=0.98, spots="ocra", head=("ciuffo",), iris="8a3fd0")
    for z in (0.0, 0.5, 1.0):
        tube("scia", [(2.2, -0.4, 6.1 + z * 0.8, 0.045), (3.2, -0.4, 6.8 + z * 0.8, 0.045)], flat("ffffff", glow=1), per=2, seg=6)
    return dict(target=(0.25, 0, 4.0), lens=66)


def card_38():
    """Rizzizilla del Pianerottolo: campione di skateboard del terzo piano."""
    pianerottolo(1.9)
    yield
    with posed((-0.1, -0.8, 1.2), (0, -18, 14), 0.9):
        mob(3.7, 2.4, "patata", "mattone", 2, "riso", (1.8, -0.5, 2.6, "aperta", 0.5), (-1.8, -0.5, 3.0, "aperta", 0.5), open_=0.6, head=("corna",), spots="viola", belly="ffd0a0", iris="2f9f5a")
        ball("tavola", (0, -0.4, -0.12), (1.55, 0.5, 0.11), flat("46b8a4", coat=0.5))
        for x in (-0.95, 0.95):
            for y in (-0.75, -0.1):
                lathe("ruota", [(0, -0.1), (0.2, -0.1), (0.2, 0.1), (0, 0.1)], flat("ffd23a", coat=0.5), (x, y, -0.36), (90, 0, 0), seg=20)
    strokes((-1.4, -0.8, 0.3), (190, 210, 170), 0.6, 1.1)
    return dict(target=(0, 0, 3.0), lens=71)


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


def card_40():
    """Blarumino in Ciabatte: le pulizie prima finiscono, prima ricominciano."""
    bacheca()
    yield
    with posed((-0.2, -0.3, 0), (0, 0, 24)):
        vacuum((0, 0, 0), (0, 0, 0), 1.15)
        with posed((0, 0.15, 0.95), (0, 0, 0), 0.82):
            mob(3.4, 2.5, "uovo", "ocra", 2, "urlo", (0.7, -1.5, 1.6, "presa"), (-1.6, -0.6, 3.6, "presa", 0.5), legs="seduto", spots="mattone", open_=0.8, tilt=14, hat="bigodini", iris="8a3fd0")
            for s in (-1, 1):
                slipper((s * 0.95, -1.95, 0.45), (0, s * 10, 0), "f26a9c", 0.8)
    strokes((1.9, -0.8, 1.6), (10, 0, -10), 0.4, 0.95)
    return dict(target=(0, 0, 2.9), lens=71)


def card_41():
    """Rilauro del Pianerottolo: nella tromba delle scale abboccano solo ciabatte."""
    scale()
    yield
    with posed((-0.75, -0.6, 0), (0, 0, 22), 0.95):
        mob(3.5, 2.6, "pera", "salvia", 2, "riso", (1.05, -1.4, 2.0, "presa", 0.45), (0.2, -1.6, 1.4, "presa", 0.4), legs="seduto", spots="viola", open_=0.5, hat="zerbino", iris="c9761f")
    tube("canna", [(-0.2, -1.9, 1.3, 0.07), (0.9, -1.7, 3.2, 0.05), (2.0, -1.5, 4.9, 0.03)], flat("8c4a2b"))
    tube("lenza", [(2.0, -1.5, 4.9, 0.015), (2.05, -1.5, 2.6, 0.015)], flat(PAPER), per=2, seg=6)
    slipper((2.05, -1.5, 1.95), (0, 12, 0), "f0406a", 0.85)
    bucket((-2.2, -1.5, 0), (0, 0, 0), 0.9, "4a90d9")
    slipper((-2.2, -1.6, 0.9), (0, -20, 0), "ffd23a", 0.7)
    return dict(target=(0, 0, 2.75), lens=71)


def card_42():
    """Gnombatto del Sottoscala: ha trovato il cappello perfetto."""
    sottoscala()
    yield
    with posed((-0.2, -0.5, 0), (0, 9, 0)):
        b, face = mob(3.6, 2.5, "patata", "malva", 2, "boh", (1.8, -0.8, 2.5, "aperta", 0.5), (-1.8, -0.8, 2.3, "aperta", 0.5), open_=0.9, spots="ocra", iris="2f9fd0", tail=True)
        bucket(face.top(0, 1.0), (180, 0, 0), 2.6, "e2563a")
        tube("manico", [(-1.4, -0.5, 2.75, 0.045), (0, -1.75, 1.95, 0.045), (1.4, -0.5, 2.75, 0.045)], flat("c9cfdf"))
    strokes((-0.1, -1, 4.4), (30, 60, 120, 150), 1.6, 2.0)
    return dict(target=(0, 0, 2.8), lens=72)


def card_43():
    """Trurunocchio dell'Assemblea: dal fondo non si vedeva bene."""
    riunione()
    yield
    for x, z, a in ((0.1, 1.55, -7), (-0.1, 3.3, 8)):
        chair((x, -1.4, z), (0, a, 10 if z < 2 else -14), 0.85, "e2763a" if z < 2 else "4a90d9")
    with posed((-0.05, -1.5, 4.3), (0, -12, 0), 0.55):
        mob(3.4, 2.7, "uovo", "salvia", 3, "urlo", (2.0, -0.5, 3.0, "aperta", 0.5), (-2.0, -0.5, 2.2, "aperta", 0.5), open_=0.98, pupil=0.28, head=("antenne",), spots="mattone", iris="8a3fd0")
    return dict(eye_at=(-0.8, -11.5, 2.0), target=(0, 0, 3.8), lens=66)


def card_44():
    """Spezzibrax il Ficcanaso: lo zerbino ha gli occhi."""
    pianerottolo(-1.2)
    yield
    with posed((0.75, -0.9, -0.35), (0, 0, 0), 1.0):
        mob(1.9, 3.0, "uovo", "viola", 2, "riso", (1.9, -0.9, 0.55, "aperta", 0.4), (-1.9, -0.9, 0.55, "aperta", 0.4), legs=False, open_=0.85, look=(-0.4, -1, 0.35), iris="ffd23a", spots="salvia", mouth_v=-0.18)
        poster("zerbino", (0, -0.35, 2.0), 3.6, (-66, 5, 0), curl=0.2)
    return dict(eye_at=(-0.6, -9.5, 1.4), target=(0.3, 0, 1.7), lens=66)


def card_45():
    """Riccodorso del Sottoscala: concerto per pentole, ogni notte alle due."""
    sottoscala()
    yield
    with posed((0, 0.0, 0.3)):
        mob(3.7, 2.6, "pera", "ocra", 2, "urlo", (1.6, -1.0, 3.5, "presa", 0.5), (-1.5, -1.3, 2.7, "presa", 0.5), legs=False, open_=0.6, tilt=12, head=("spine",), spots="malva", iris="2f9f5a")
        for x, z, a in ((1.6, 3.9, 24), (-1.5, 3.0, -50)):
            t = empty((x, -1.3, z), (0, a, 0))
            tube("cucchiaio", [(0, 0, -0.4, 0.05), (0, 0, 0.7, 0.05)], flat("c98a3c"), per=2).parent = t
            ball("punta", (0, 0, 0.85), (0.16, 0.1, 0.24), flat("c98a3c")).parent = t
    for x, y, r, c in ((-1.35, -1.7, 0.95, "e2382e"), (0.1, -2.0, 1.15, "4a90d9"), (1.5, -1.75, 0.9, "46b8a4")):
        bucket((x, y, r * 0.9), (180, 0, 0), r * 1.15, c)
    lathe("coperchio", [(0, 0), (0.62, 0), (0.1, 0.16), (0, 0.16)], flat("f7c23a", coat=0.9), (2.35, -1.2, 2.1), (0, 14, 0))
    tube("asta", [(2.35, -1.2, 0, 0.04), (2.35, -1.2, 2.1, 0.04)], flat("5f6680"), per=2)
    notes(((-2.2, -1.2, 4.2, -14), (0.6, -1.2, 5.0, 10)), "fffaf0")
    return dict(target=(0, 0, 2.9), lens=70)


def card_46():
    """Blaruzilla del Pianerottolo: respira, trattieni, blocca il passaggio."""
    pianerottolo(1.9)
    yield
    poster("zerbino", (-0.1, -0.8, 0.06), 3.2, (-90, 0, 0))
    with posed((-0.1, -0.6, 1.0), (0, 0, 0), 0.92):
        mob(3.6, 2.6, "pera", "salvia", 3, "riso", (0.22, -0.8, 4.75, "presa", 0.52), (-0.22, -0.8, 4.65, "presa", 0.52), legs="seduto", open_="dorme", belly="d8f3e4")
    ball("ombra", (-0.1, -0.9, 0.08), (1.1, 0.7, 0.02), flat("5a3a2a"))
    for x in (-2.0, 1.9):
        lathe("candela", [(0, 0), (0.17, 0), (0.17, 0.8), (0, 0.8)], flat("f26a9c"), (x, -1.4, 0))
        ball("fiamma", (x, -1.4, 1.02), (0.1, 0.1, 0.2), flat("ffb02e", glow=1))
    return dict(target=(0, 0, 3.0), lens=69)


def card_47():
    """Frombamino il Brontolone: il pallone l'ha sequestrato. Ora però vuole giocare."""
    cortile(middle=False)
    poster("pallone", (0.05, 1.45, 5.7), 1.3, (0, -4, 0), curl=0.5)
    yield
    ball("pallone", (0, -0.6, 1.25), 1.25, flat("fffaf0", coat=0.4))
    for a, z in ((-90, 0.0), (-150, 0.45), (-30, 0.5), (-125, -0.75), (-55, -0.75), (-90, 0.95)):
        r = math.sqrt(max(0, 1 - min(1, abs(z)) ** 2))
        d = V((math.cos(math.radians(a)) * r, math.sin(math.radians(a)) * r, z)).normalized()
        ball("pezza", V((0, -0.6, 1.25)) + d * 1.2, (0.38, 0.38, 0.1), flat(INK), [math.degrees(q) for q in d.to_track_quat("Z", "Y").to_euler()])
    with posed((0, -0.55, 2.3), (0, 0, 0), 0.68):
        mob(3.2, 2.8, "uovo", "malva", 2, "muso", (0.8, -1.5, 1.0, "presa"), (-0.8, -1.5, 1.0, "presa"), legs="seduto", open_=0.42, tilt=28, head=("corno",), spots="viola", iris="ffd23a")
    return dict(target=(0, 0, 2.8), lens=73)


def card_48():
    """Bulamino Mai Salutato: con quattro mani, e niente."""
    cassette()
    yield
    with posed((0, -0.3, 0), (0, 5, 0)):
        mob(4.1, 2.3, "torre", "salvia", 2, "urlo", (1.9, -0.8, 4.3, "aperta", 0.56), (-1.9, -0.8, 4.3, "aperta", 0.56), spots="ocra", open_=0.8, tilt=-22, head=("ciuffo",), iris="8a3fd0", pupil=0.5,
            more=((2.1, -0.8, 2.3, "aperta", 0.42), (-2.1, -0.8, 2.3, "aperta", 0.42)))
    for x, z in ((2.35, 5.2), (-2.3, 5.2)):
        strokes((x * 0.8, -0.9, z - 0.7), (60, 90, 120), 0.75, 1.1)
    return dict(target=(0, 0, 2.95), lens=69)


def card_49():
    """Bubiffo senza Ascensore: lo aspetta. Ha portato il cuscino."""
    ascensore()
    yield
    with posed((-0.2, -0.6, 0), (0, 14, 0)):
        mob(3.4, 2.9, "uovo", "viola", 2, "oh", (1.1, -1.4, 0.9, "aperta", 0.4), (-1.5, -1.0, 0.7, "aperta", 0.4), legs="seduto", open_="dorme", spots="malva", head=("orecchie",))
        web = flat("fffaf0")
        for a in (100, 122, 145, 168):
            d = V((math.cos(math.radians(a)), 0, math.sin(math.radians(a))))
            tube("ragnatela", [(-0.7, -0.6, 2.9, 0.015), (*(V((-0.7, -0.6, 2.9)) + d * 1.7), 0.015)], web, per=1, seg=5)
        for r in (0.6, 1.1, 1.5):
            tube("ragnatela", [(-0.7 + r * math.cos(math.radians(a)), -0.6, 2.9 + r * math.sin(math.radians(a)), 0.013) for a in (100, 122, 145, 168)], web, per=1, seg=5)
    ball("cuscino", (1.35, -0.4, 2.35), (0.8, 0.45, 0.6), flat("ffd23a"), (0, 20, 0))
    zeds((0.6, -1.4, 4.1), 1.1)
    return dict(target=(0, 0, 2.7), lens=72)


def card_50():
    """Frozzignac il Brontolone: la nuvola è sua, personale."""
    tetto()
    yield
    with posed((0, -0.5, 0.1)):
        mob(3.5, 2.6, "uovo", "ocra", 2, "muso", (0.95, -1.3, 2.4, "presa"), (-1.5, -1.0, 0.8, "presa", 0.4), open_=0.42, tilt=26, spots="mattone", iris="4a90d9")
    umbrella((0.95, -1.6, 3.9), (0, 6, 0), "8f63ea", 0.8)
    grey = flat("8a94b4")
    for x, r, z in ((-1.1, 0.65, 0), (-0.3, 0.9, 0.2), (0.6, 0.85, 0.15), (1.4, 0.6, 0)):
        ball("nuvola", (x, -0.8, 6.2 + z), (r, r * 0.8, r * 0.8), grey)
    rng = random.Random(3)
    for i in range(22):
        x = rng.uniform(-1.7, 1.9)
        ball("pioggia", (x, -1.2 + rng.uniform(-0.6, 0.5), rng.uniform(0.6, 5.3)), (0.04, 0.04, 0.17), flat("4fb4ff", glow=1), (0, 8, 0))
    return dict(target=(0, 0, 3.4), lens=69)


def card_51():
    """Zumruzilla il Brontolone: brontola dal balcone."""
    balcone()
    yield
    monster((0, 0.15, 0.0), 4.5, 2.7, "fagiolo", "salvia", spots="ocra", eyes=((-0.32, 0.22, 0.42), (0.32, 0.22, 0.42)), open_=0.5, tilt=24, look=(0.1, -1, -0.25), iris="d9442e",
            mouth="broncio", mouth_v=-0.42, mouth_w=0.6, nose="1c6472", hands=((1, (1.0, -1.05, 1.88), "presa", 0.52), (-1, (-1.0, -1.05, 1.88), "presa", 0.52)), hat="geranio")
    return dict(eye_at=(-0.8, -11.5, 2.2), target=(0, 0, 3.3))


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


def card_55():
    """Gruzzildo il Ficcanaso: periscopio, bidone, pazienza."""
    cortile()
    yield
    with posed((0, 0.0, 0.55)):
        mob(3.2, 2.0, "uovo", "mattone", 1, "riso", (0.55, -1.25, 2.7, "presa"), (-0.8, -1.05, 2.15, "presa"), legs=False, open_=0.9, look=(0.2, -1, 0.5), iris="2fa86a", spots="ocra")
    steel = flat("8f9fc0", coat=0.7)
    tube("periscopio", [(0.55, -1.5, 3.0, 0.2), (0.55, -1.5, 5.7, 0.2)], steel, per=2)
    lathe("testa", [(0, 0), (0.24, 0), (0.42, 0.7), (0.34, 0.7), (0, 0.6)], steel, (0.55, -1.4, 5.8), (90, 0, 0))
    k.eye((0.55, -2.0, 5.8), 0.34, (-0.3, -1, 0), iris="2fa86a")
    box("coperchio", (2.0, 0.2, 1.7), flat("2f7d42", coat=0.3), (0, 1.1, 3.3), (-12, 0, 0), bevel=0.08)
    return dict(target=(0.05, 0, 3.2), lens=71)


def card_56():
    """Cicfopone dell'Assemblea: il verbale? L'ha digerito."""
    riunione()
    yield
    with posed((-0.1, -0.1, 0.4), (0, -6, 10), 1.08):
        mob(4.2, 2.8, "fagiolo", "salvia", "storti", "urlo", (1.3, -1.5, 2.5, "presa", 0.45), (-1.5, -1.3, 2.6, "presa", 0.45), legs=False, open_=0.6, spots="malva", head=("corno",), iris="e2382e", mouth_v=-0.3)
        chair((0.75, -2.0, 1.75), (30, 58, 20), 0.8)
    for x, z, a in ((-1.5, 4.0, 30), (-1.9, 3.3, -20), (1.9, 4.9, 50)):
        box("brandello", (0.5, 0.03, 0.4), flat(PAPER), (x, -1.7, z), (10, a, 20), bevel=0.01)
    return dict(target=(0, 0, 3.4), lens=69)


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


def card_58():
    """Sgralaldo senza Ascensore: due petardi e un po' di ottimismo."""
    scale()
    yield
    with posed((-0.2, -0.6, 2.7), (0, 22, 0), 0.82):
        b, face = mob(3.7, 2.4, "pera", "malva", 2, "urlo", (1.6, -0.6, 4.3, "presa", 0.55), (-1.8, -0.6, 1.9, "aperta", 0.48), open_=0.98, pupil=0.3, spots="viola", iris="2f9f5a")
        for s in (-1, 1):
            lathe("razzo", [(0, 0), (0.34, 0), (0.34, 1.4), (0.16, 1.9), (0, 2.1)], flat("e2382e" if s > 0 else "4a90d9", coat=0.6), (s * 1.45, 0.2, 1.0))
            tube("fiamma", [(s * 1.45, 0.2, 1.0, 0.3), (s * 1.45, 0.2, 0.3, 0.26), (s * 1.45, 0.2, -0.7, 0.03)], flat("ffb02e", glow=1))
            tube("cuore", [(s * 1.45, 0.05, 0.9, 0.16), (s * 1.45, 0.0, 0.3, 0.12), (s * 1.45, 0.05, -0.2, 0.02)], flat("fff2a0", glow=1))
        shades(face.at(0, 0.62, 0.12), 0.9, (-35, 0, 0))
    for x, y, r in ((-1.6, -0.6, 0.5), (-1.0, -0.9, 0.62), (-0.3, -0.7, 0.5), (-2.2, -0.8, 0.4), (0.4, -0.8, 0.35)):
        ball("fumo", (x, y, 0.4), r, flat("fffaf0"))
    return dict(target=(0, 0, 3.6), lens=67)


def card_59():
    """Rinetto in Ciabatte: le ha messe. Quasi bene."""
    ascensore()
    yield
    with posed((-0.1, -0.5, 4.75), (0, 176, 0), 0.95):
        mob(3.4, 2.5, "uovo", "ocra", 2, "riso", (1.45, -0.6, 4.7, "presa", 0.5), (-1.45, -0.6, 4.7, "presa", 0.5), open_=0.85, spots="salvia", iris="8a3fd0", tail=True)
        slippers(2.5, "e2382e")
    for x in (-1.35, 1.3):
        ball("suola", (x, -1.2, 0.08), (0.42, 0.7, 0.09), flat(PAPER))
        ball("ciabatta", (x, -1.45, 0.24), (0.42, 0.44, 0.28), flat("4a90d9", coat=0.2))
        ball("pompon", (x, -1.8, 0.42), 0.14, flat("ffd23a"))
    return dict(target=(0, 0, 2.85), lens=70)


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


def card_61():
    """Patrunocchio in Ciabatte: pavimento bagnato, carriera olimpica."""
    lavanderia()
    ball("pozza", (0.1, -1.2, 0.01), (2.6, 1.5, 0.02), flat("a9e0f4", coat=0.9))
    yield
    with posed((-0.2, -0.7, 0.1), (0, 20, -10), 0.95):
        mob(3.8, 2.3, "torre", "malva", 2, "riso", (2.0, -0.4, 3.0, "aperta", 0.52), (-2.0, -0.4, 3.6, "aperta", 0.52), open_="dorme", spots="viola", coat="strisce", hat="bigodini")
        slippers(2.3, "ffd23a", pompon="e2382e")
    bubbles(((-2.1, -1.3, 1.2, 0.26), (-1.7, -1.4, 0.6, 0.16), (2.2, -1.2, 1.7, 0.3), (2.0, -1.4, 0.7, 0.18), (1.5, -1.5, 5.0, 0.22), (-2.2, -1.2, 4.6, 0.18)))
    return dict(target=(0.1, 0, 2.9), lens=69)


def card_62():
    """Sgraccoffo col Citofono Rotto: hanno trovato una soluzione moderna."""
    citofono(broken=True)
    yield
    with posed((-1.4, -0.6, 0), (0, 0, 34), 0.72):
        mob(3.7, 2.4, "pera", "salvia", 2, "urlo", (1.0, -1.5, 2.2, "presa"), (-1.4, -0.7, 1.1, "aperta", 0.4), open_=0.7, spots="ocra", head=("orecchie",), iris="8a3fd0")
    with posed((1.45, -0.6, 0), (0, 0, -34), 0.78):
        mob(3.1, 2.7, "uovo", "mattone", 1, "oh", (1.5, -0.7, 1.0, "aperta", 0.4), (-1.35, -1.0, 2.7, "presa", 0.5), open_=0.9, look=(-0.6, -1, 0.1), head=("antenne",), iris="2f9f5a")
    for x, z, r in ((-0.35, 1.7, 70), (0.2, 2.25, -70)):
        lathe("barattolo", [(0, 0), (0.24, 0), (0.24, 0.5), (0.2, 0.5), (0.2, 0.05), (0, 0.05)], flat("c9cfdf", coat=0.8), (x, -1.9, z), (0, r, 0))
    tube("spago", [(-0.35, -1.9, 1.7, 0.03), (0.0, -1.95, 1.85, 0.03), (0.2, -1.9, 2.25, 0.03)], flat(INK), seg=6)
    return dict(target=(0, 0, 2.5), lens=72)


def card_63():
    """Trucconocchio il Ficcanaso: dal muro si sente meglio."""
    pianerottolo(1.9)
    yield
    with posed((-3.0, -0.5, 3.4), (0, 84, 0), 0.92):
        mob(4.0, 2.4, "patata", "viola", "storti", "riso", (1.8, -0.8, 2.6, "aperta", 0.5), (-1.8, -0.9, 2.4, "presa", 0.5), open_=0.9, spots="ocra", look=(0.3, -1, 0.2), nose="ffd23a", head=("antenne",), iris="2fa86a", tail=True)
    t = empty((-0.75, -1.6, 5.65), (0, -12, 0))
    box("taccuino", (0.8, 0.08, 1.0), flat("e2382e"), parent=t, bevel=0.02)
    box("pagina", (0.7, 0.09, 0.9), flat(PAPER), (0, -0.01, -0.03), parent=t, bevel=0.01)
    for q in range(4):
        box("riga", (0.5, 0.1, 0.05), flat("8a86a0"), (0, -0.015, 0.25 - q * 0.17), parent=t, bevel=0.003)
    return dict(target=(-0.1, 0, 3.3), lens=69)


def card_64():
    """Patccozilla dell'Assemblea: chiede la parola, con quattro mani."""
    riunione()
    yield
    monster((0, 0, 0), 4.6, 2.5, "torre", "ocra", spots="mattone", coat="strisce", eyes=((-0.42, 0.28, 0.28), (0.02, 0.42, 0.36), (0.44, 0.26, 0.28)), iris="7a3fd0",
            mouth="grande", mouth_w=0.55, mouth_h=0.3, mouth_v=-0.42, head=("antenne",), legs=False,
            hands=((1, (1.85, -0.5, 4.5), "aperta", 0.55), (-1, (-1.85, -0.45, 4.0), "aperta", 0.55), (1, (1.25, -1.35, 1.75), "presa", 0.38), (-1, (-0.95, -1.35, 1.75), "presa", 0.38)))
    return dict(target=(0.05, 0, 3.35))


def card_65():
    """Zumnocchio il Moroso: quello sul manifesto non è lui."""
    bacheca()
    yield
    monster((-0.55, -0.4, 0), 3.4, 2.3, "uovo", "viola", eyes=((-0.32, 0.3, 0.4), (0.32, 0.3, 0.4)), open_=0.75, look=(-0.9, -1, 0.1), iris="e2382e",
            mouth="storta", mouth_v=-0.32, mouth_w=0.4, head=("orecchie", "corna"), hands=((1, (1.1, -0.9, 2.75), "aperta", 0.5), (-1, (-1.75, -0.9, 0.9), "presa", 0.42)))
    for x, y in ((1.3, -1.4), (1.75, -1.1), (0.95, -1.75), (2.1, -1.6)):
        lathe("moneta", [(0, 0), (0.2, 0), (0.2, 0.06), (0, 0.06)], flat("f7c23a", coat=0.9), (x, y, 0.0))
    return dict(target=(0, 0, 3.0), lens=69)


def card_66():
    """Riccomino il Ficcanaso: si cala dal balcone di sopra per salutare. Per sapere."""
    balcone()
    yield
    with posed((-0.2, -0.6, 8.4), (0, 184, 0), 1.05):
        monster((0, 0, 0), 5.0, 2.6, "torre", "malva", spots="salvia", belly="ffe2b0", eyes=((-0.4, 0.26, 0.42), (0.4, 0.26, 0.42)), open_=0.95, look=(0.3, -1, 0.1), iris="2fa86a", pupil=0.36,
                mouth="sorriso", mouth_v=-0.4, mouth_w=0.6, nose="ffd23a", head=("orecchie",), hands=((1, (1.8, -0.8, 5.1), "aperta", 0.55), (-1, (-1.75, -0.8, 4.4), "aperta", 0.55)))
    return dict(eye_at=(-0.8, -11.5, 2.4), target=(0, 0, 3.6), lens=67)


def card_67():
    """Sgrazziffo in Ciabatte: la vasca di casa era occupata. Da lui."""
    lavanderia()
    yield
    with posed((0, -0.8, 0.5)):
        b, face = mob(3.5, 2.6, "uovo", "ocra", 2, "riso", (1.7, -0.8, 2.8, "aperta", 0.5), (-1.6, -1.1, 2.0, "presa", 0.45), legs=False, open_=0.6, spots="malva", iris="4a90d9")
        lathe("cuffia", [(1.05, 0), (1.12, 0.12), (0.95, 0.55), (0.5, 0.85), (0, 0.92)], flat("f26a9c", coat=0.6), face.top(0, -0.55))
        tube("spazzola", [(-1.6, -1.35, 1.6, 0.06), (-1.6, -1.35, 2.9, 0.06)], flat("c98a3c"), per=2)
        box("setole", (0.34, 0.24, 0.6), flat(PAPER), (-1.6, -1.45, 3.05), bevel=0.05)
    lathe("tinozza", [(0, 0), (1.55, 0), (1.95, 1.5), (1.8, 1.5), (0, 1.3)], flat("4a90d9", coat=0.5), (0, -0.8, 0))
    rng = random.Random(7)
    for i in range(24):
        a = i * math.tau / 24
        r = rng.uniform(0.25, 0.45)
        ball("schiuma", (math.cos(a) * 1.65, -0.8 + math.sin(a) * 1.6, 1.55 + rng.uniform(-0.05, 0.15)), r, flat("fffaf0", coat=0.4))
    # la paperella
    duck = flat("ffd23a", coat=0.7)
    ball("papera", (0.75, -2.3, 1.95), (0.36, 0.26, 0.24), duck)
    ball("testa", (0.95, -2.35, 2.28), 0.21, duck)
    ball("becco", (1.15, -2.42, 2.26), (0.13, 0.09, 0.06), flat("f0703a"))
    ball("occhio", (1.0, -2.54, 2.34), 0.04, flat(INK))
    bubbles(((-2.0, -1.3, 3.6, 0.28), (2.1, -1.3, 4.4, 0.2), (1.9, -1.3, 1.9, 0.16)))
    for s in (-1, 1):
        ball("suola", (s * 0.33 + 1.75, -2.5, 0.05), (0.28, 0.5, 0.07), flat(PAPER))
        ball("ciabatta", (s * 0.33 + 1.75, -2.7, 0.18), (0.28, 0.3, 0.2), flat("46b8a4"))
    return dict(target=(0, 0, 2.7), lens=71)


def card_68():
    """Rifopone il Moroso: ultima possibilità, il porcellino."""
    ascensore()
    yield
    with posed((-0.2, -0.3, 0)):
        mob(3.7, 2.8, "fagiolo", "viola", 2, "denti", (1.75, -0.8, 4.0, "presa", 0.55), (-1.3, -1.4, 0.9, "aperta", 0.4), legs="seduto", open_=0.6, tilt=-18, look=(0.1, -1, -0.6), spots="ocra", iris="e2382e")
    t = empty((1.6, -1.2, 4.1), (0, 30, 0), 1.0)
    tube("manico", [(0, 0, -0.7, 0.07), (0, 0, 0.9, 0.07)], flat("c98a3c"), per=2).parent = t
    box("martello", (1.0, 0.42, 0.42), flat("8f9fc0", coat=0.7), (0, 0, 1.0), parent=t, bevel=0.06)
    pink = flat("ff9ab8", coat=0.8)
    ball("porcellino", (0.35, -2.4, 0.7), (0.75, 0.6, 0.55), pink)
    lathe("grugno", [(0, 0), (0.24, 0), (0.24, 0.2), (0, 0.2)], pink, (0.35, -2.9, 0.75), (90, 0, 0))
    for s in (-1, 1):
        ball("narice", (0.35 + s * 0.09, -3.12, 0.75), 0.04, flat(INK))
        k.eye((0.35 + s * 0.3, -2.85, 1.02), 0.15, (0, -1, 0.5), iris="4a90d9")
        ball("orecchio", (0.35 + s * 0.42, -2.45, 1.22), (0.16, 0.1, 0.2), pink)
        ball("zampa", (0.35 + s * 0.4, -2.7, 0.15), 0.17, pink)
    ball("goccia", (0.95, -2.8, 1.35), (0.07, 0.06, 0.13), flat("7fd0e8", coat=0.8))
    return dict(target=(0, 0, 2.7), lens=71)


def card_69():
    """Patruffo il Ficcanaso: guarda le stelle. Quelle al secondo piano."""
    tetto(night=True)
    yield
    with posed((0.6, -0.5, 0.1), (0, 0, -44)):
        mob(3.7, 2.5, "patata", "mattone", 2, "riso", (0.9, -1.6, 2.2, "presa"), (-0.9, -1.7, 2.5, "presa", 0.5), open_=0.7, spots="ocra", iris="ffd23a", head=("ciuffo",), tail=True)
    t = empty((-0.65, -1.9, 2.75), (0, -112, 0), 1.0)
    lathe("cannocchiale", [(0, -0.6), (0.2, -0.6), (0.24, 0.5), (0.32, 0.5), (0.36, 1.7), (0.3, 1.7), (0, 1.6)], flat("4a90d9", coat=0.7), parent=t)
    for z in (0.45, 1.6):
        lathe("anello", [(0.3, 0), (0.4, 0), (0.4, 0.14), (0.3, 0.14), (0.3, 0)], flat("f7c23a", coat=0.9), (0, 0, z), parent=t)
    for a in (-0.7, 0.1, 0.8):
        tube("treppiede", [(-0.9, -1.9, 2.6, 0.06), (-0.9 + a, -2.0 + abs(a) * 0.4, 0.1, 0.05)], flat("c98a3c"), per=2)
    return dict(target=(-0.1, 0, 2.9), lens=70)


def card_70():
    """Cicmbaldo senza Ascensore: ventidue palloncini. Ne bastavano venti."""
    scale()
    yield
    with posed((0.0, -0.5, 1.5), (0, 7, 0), 0.8):
        mob(3.4, 2.8, "uovo", "salvia", 2, "oh", (0.5, -0.9, 4.0, "presa", 0.55), (-1.8, -0.6, 2.4, "aperta", 0.5), open_=0.98, pupil=0.3, look=(0, -1, -0.5), spots="viola", iris="c9761f")
    balloons((0.0, -0.7, 6.3), (0.65, -1.2, 4.75))
    balloons((0.9, -0.3, 6.9), (0.65, -1.2, 4.75), ("8f63ea", "f0853a", "46b8a4"))
    ball("ombra", (0, -0.7, 0.01), (1.1, 0.6, 0.02), flat("6a3a34"))
    return dict(target=(0, 0, 3.9), lens=64)


def card_71():
    """Rimbarello in Ciabatte: taglia unica."""
    scale()
    yield
    ball("suola", (0, -1.2, 0.2), (1.75, 2.6, 0.24), flat(PAPER))
    with posed((0, 0.1, 0.35), (0, 0, 0), 0.92):
        mob(3.7, 2.7, "fagiolo", "malva", 2, "riso", (1.9, -0.6, 3.9, "aperta", 0.52), (-1.8, -0.9, 1.8, "presa", 0.45), legs=False, open_=0.75, spots="salvia", head=("antenne",), iris="4a90d9")
    ball("ciabatta", (0, -1.9, 0.75), (1.8, 1.6, 1.15), flat("4a90d9", coat=0.2))
    ball("pompon", (0, -3.1, 1.7), 0.5, flat("ffd23a"))
    strokes((2.0, -1.4, 0.8), (0, 15, -12), 0.2, 0.7)
    return dict(target=(0, 0, 2.7), lens=68)


def card_72():
    """Tafotto senza Ascensore: con le buone non si apre."""
    ascensore()
    yield
    with posed((-0.75, -0.7, 0.35), (0, -20, 48), 0.92):
        mob(3.7, 2.6, "pera", "ocra", 2, "denti", (0.55, -1.9, 2.6, "presa", 0.5), (-0.55, -1.9, 2.6, "presa", 0.5), open_=0.35, tilt=20, spots="mattone", head=("spine",), iris="8a3fd0", tail=True)
    lathe("ventosa", [(0, 0.75), (0.16, 0.7), (0.3, 0.45), (0.75, 0), (0, 0)], flat("e2382e", coat=0.6), (1.6, 0.2, 3.4), (0, -70, 25))
    tube("manico", [(1.1, 0.0, 3.35, 0.1), (0.1, -2.1, 2.9, 0.1)], flat("c98a3c"), per=2)
    strokes((1.7, -0.6, 3.4), (60, 30, 0, -30, -60), 0.75, 1.15)
    for x, z in ((-2.0, 4.6), (-0.6, 5.0), (-2.4, 3.6)):
        ball("goccia", (x, -1.2, z), (0.1, 0.08, 0.17), flat("7fd0e8", coat=0.8))
    return dict(target=(0, 0, 2.9), lens=70)


def card_73():
    """Ploneldo del Pianerottolo: oggi le scale toccavano a te."""
    pianerottolo(1.75)
    poster("pulizie", (-0.2, 1.42, 4.95), 1.15, (0, 5, 0), curl=0.5)
    yield
    monster((-0.3, -0.3, 0), 3.8, 2.6, "pera", "malva", spots="salvia", eyes=((-0.42, 0.28, 0.38), (0.42, 0.28, 0.38)), open_=0.55, tilt=20, iris="2f9f5a",
            mouth="grande", mouth_w=0.6, mouth_h=0.3, mouth_v=-0.44, head=("orecchie",), hands=((-1, (-1.75, -1.0, 2.1), "presa", 0.45), (1, (1.4, -1.0, 2.7), "punta", 0.5)))
    broom((-1.75, -1.15, 0.1), (0, -5, 0), 1.0)
    return dict(target=(-0.05, 0, 2.75), lens=73)


def card_74():
    """Morbitto del Sottoscala: cercava solo una lampadina."""
    sottoscala()
    yield
    with posed((-0.1, -0.5, 0), (0, -8, 0)):
        mob(3.9, 2.6, "patata", "salvia", "storti", "urlo", (1.7, -0.9, 3.5, "aperta", 0.52), (-1.6, -1.0, 1.9, "aperta", 0.45), open_=0.9, pupil=0.3, spots="malva", head=("corno",), iris="ffb52e")
        rng = random.Random(3)
        pts = [(math.cos(a * 0.7) * (1.5 - abs(a - 14) * 0.012), -0.2 - 1.35 * abs(math.sin(a * 0.35 + 0.8)), 0.5 + a * 0.125, 0.03) for a in range(0, 28)]
        tube("filo", pts, flat("2f7d42"), seg=6)
        for i, p in enumerate(pts):
            ball("lucina", (p[0], p[1] - 0.1, p[2]), (0.12, 0.12, 0.16), flat(("ff5a4a", "ffe14a", "6fd0ff", "8fff8a", "ff8ad0")[i % 5], glow=1))
    return dict(target=(0, 0, 2.9), lens=71)


def card_75():
    """Sgranezilla del Sottoscala: ci sta. Basta non respirare."""
    sottoscala()
    yield
    box("soffitto", (7, 2.2, 0.5), flat("b09078"), (0, -0.6, 3.05), (0, 4, 0), bevel=0.03)
    box("bordo", (7, 0.1, 0.52), flat("7d6250"), (0, -1.72, 3.05), (0, 4, 0), bevel=0.02)
    with posed((0, -0.8, 0), (0, 0, 0), (1.35, 1.0, 0.8)):
        mob(3.5, 3.0, "uovo", "malva", 2, "muso", (1.75, -1.0, 0.8, "aperta", 0.4), (-1.75, -1.0, 0.8, "aperta", 0.4), open_=0.5, tilt=-20, look=(0, -1, 0.5), spots="ocra", iris="2f9f5a")
    strokes((0, -1.9, 2.9), (170, 160, 20, 10), 2.0, 2.4)
    return dict(target=(0, 0, 2.6), lens=69)


def card_76():
    """Spenetto del Pianerottolo: record del palazzo, undici giri."""
    pianerottolo(-2.0)
    yield
    with posed((0.2, -0.5, 0), (0, 12, 0)):
        mob(4.0, 2.2, "torre", "ocra", 2, "riso", (1.7, -0.6, 4.3, "aperta", 0.56), (-1.7, -0.6, 4.3, "aperta", 0.56), open_=0.7, spots="viola", coat="strisce", head=("ciuffo",), iris="2f9fd0")
        for z, c, a in ((1.75, "e2382e", 9), (2.15, "46b8a4", -7)):
            t = empty((0, 0, z), (0, a, 0))
            tube("cerchio", [(math.cos(i * math.tau / 24) * 1.75, math.sin(i * math.tau / 24) * 1.5, 0, 0.09) for i in range(25)], flat(c, coat=0.6), per=3, seg=10).parent = t
    for z in (1.5, 2.2):
        tube("scia", [(2.35, -1.0, z, 0.04), (2.6, -0.8, z + 0.12, 0.04), (2.7, -0.4, z + 0.2, 0.04)], flat("ffffff", glow=1), seg=6)
    return dict(target=(0.3, 0, 2.9), lens=66)


def card_77():
    """Zumrudorso Mai Salutato: ha provato con lo striscione."""
    tetto()
    yield
    with posed((0, -0.4, 0.1)):
        mob(4.2, 2.6, "pera", "malva", 2, "urlo", (1.75, -0.9, 4.0, "presa", 0.55), (-1.75, -0.9, 4.0, "presa", 0.55), open_=0.8, tilt=-22, pupil=0.5, spots="salvia", head=("orecchie",), iris="4a90d9")
    for x in (-1.85, 1.85):
        tube("asta", [(x, -1.5, 3.0, 0.06), (x, -1.5, 6.4, 0.06)], flat("c98a3c"), per=2)
    box("striscione", (3.7, 0.06, 1.35), flat(PAPER), (0, -1.5, 5.65), bevel=0.02)
    # una mano che saluta e un cuore: niente parole
    yellow = flat("ffd23a")
    ball("palmo", (-0.75, -1.56, 5.5), (0.3, 0.05, 0.3), yellow)
    for a in (-35, -12, 12, 35):
        d = V((math.sin(math.radians(a)), 0, math.cos(math.radians(a))))
        tube("dito", [(*(V((-0.75, -1.56, 5.5)) + d * 0.2), 0.08), (*(V((-0.75, -1.56, 5.5)) + d * 0.52), 0.07)], yellow, per=2, squash=0.6)
    red = flat("e2382e")
    for s in (-1, 1):
        tube("cuore", [(0.75, -1.57, 5.3, 0.1), (0.75 + s * 0.26, -1.57, 5.62, 0.17), (0.75 + s * 0.14, -1.57, 5.86, 0.15), (0.75, -1.57, 5.72, 0.1)], red, squash=0.6)
    ball("cuore", (0.75, -1.56, 5.58), (0.24, 0.05, 0.2), red)
    return dict(target=(0, 0, 3.6), lens=67)


def card_78():
    """Fronelauro il Moroso: in tasca c'era qualcosa. Forse."""
    cassette()
    yield
    with posed((0, -0.5, 4.9), (0, 188, 0), 0.98):
        mob(3.7, 2.5, "fagiolo", "mattone", 2, "oh", (1.3, -0.7, 4.85, "aperta", 0.5), (-1.3, -0.7, 4.95, "aperta", 0.5), open_=0.98, pupil=0.3, spots="malva", iris="4a90d9", tail=True)
    coins(((-0.6, -1.7, 0, 2), (0.3, -2.0, 0, 1), (0.9, -1.6, 0, 1)))
    ball("bottone", (-0.1, -2.2, 0.06), (0.16, 0.16, 0.05), flat("4a90d9"))
    for x, z, a in ((0.95, 3.4, 20), (1.35, 2.3, 60), (-1.5, 3.0, -40)):
        ball("moneta", (x, -1.5, z), (0.22, 0.06, 0.22), flat("f7c23a", coat=0.9), (0, 0, a))
    return dict(target=(0, 0, 2.8), lens=70)


def card_79():
    """Plotomino il Brontolone: il programma delicati era un inganno."""
    lavanderia()
    yield
    white, grey = flat("f4f6fb", coat=0.4), flat("a8b4cc", coat=0.5)
    box("lavatrice", (4.6, 1.6, 5.0), white, (0, -0.2, 2.5), bevel=0.15)
    box("cruscotto", (4.2, 0.1, 0.65), grey, (0, -1.02, 4.5), bevel=0.04)
    for x, c in ((-1.6, "e2382e"), (-1.0, "ffd23a"), (1.5, "4fae5c")):
        lathe("manopola", [(0, 0), (0.22, 0), (0.18, 0.16), (0, 0.16)], flat(c, coat=0.5), (x, -1.05, 4.5), (90, 0, 0), seg=20)
    lathe("oblo", [(1.45, 0), (1.85, 0), (1.75, 0.3), (1.45, 0.3), (1.45, 0)], grey, (0, -1.0, 2.2), (90, 0, 0))
    lathe("buio", [(0, 0), (1.46, 0), (1.46, 0.03), (0, 0.03)], flat("2c3a6a"), (0, -1.01, 2.2), (90, 0, 0))
    with posed((0, -0.75, 0.75), (0, 0, 0), 0.95):
        mob(2.7, 2.5, "uovo", "viola", 2, "muso", (1.75, -1.3, 0.7, "aperta", 0.45), (-1.75, -1.3, 1.1, "aperta", 0.45), legs=False, open_=0.42, tilt=26, spots="salvia", belly=None, iris="ffd23a")
        tube("calzino", [(0.35, -1.05, 2.72, 0.16), (0.7, -1.2, 2.45, 0.16), (1.0, -1.15, 2.15, 0.17)], flat("e2382e"))
    bubbles(((-1.9, -1.8, 0.6, 0.3), (-1.4, -2.0, 0.3, 0.22), (1.8, -1.9, 0.4, 0.28), (1.2, -2.1, 0.2, 0.18), (2.2, -1.6, 3.4, 0.22), (-2.2, -1.6, 3.9, 0.18), (0.4, -2.1, 0.25, 0.24)))
    return dict(target=(0, 0, 2.7), lens=72)


def card_80():
    """Rinepone del Pianerottolo: le pizze del quarto piano non arrivano mai."""
    pianerottolo(-1.9)
    yield
    with posed((0.2, -0.4, 0), (0, -6, 12)):
        mob(3.9, 2.8, "fagiolo", "mattone", 3, "urlo", (1.75, -1.1, 3.1, "presa", 0.52), (-1.5, -1.3, 1.0, "presa", 0.38), open_=0.7, spots="ocra", head=("corna",), iris="2f9f5a", mouth_v=-0.32)
    for i in range(6):
        t = empty((-1.35, -1.75, 1.05 + i * 0.24), (0, 3 * (-1) ** i, i * 7))
        box("cartone", (1.6, 1.3, 0.2), flat("fff0cf" if i % 2 else "e8c08a"), parent=t, bevel=0.02)
        box("bollo", (0.5, 0.04, 0.1), flat("e2382e"), (0, -0.65, 0), parent=t, bevel=0.01)
    t = empty((1.45, -1.75, 3.75), (0, 24, 0), 1.2)
    bm_pts = [(0, 0, -0.75, 0.03), (0, 0, -0.2, 0.28), (0, 0, 0.35, 0.5)]
    cheese = tube("pizza", bm_pts, flat("ffc94a"), per=4, squash=0.28)
    cheese.parent, cheese.rotation_euler.z = t, math.pi / 2
    tube("crosta", [(-0.48, 0, 0.42, 0.13), (0, 0, 0.56, 0.15), (0.48, 0, 0.42, 0.13)], flat("c9803a")).parent = t
    for x, z in ((-0.12, -0.15), (0.16, 0.12), (-0.18, 0.25)):
        ball("salame", (x, -0.13, z), (0.12, 0.04, 0.12), flat("d9382e")).parent = t
    return dict(target=(0.05, 0, 2.8), lens=71)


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


def card_82():
    """Patccotto il Brontolone: al piano di sopra provano la tarantella."""
    balcone(night=True)
    yield
    with posed((0, 0.1, 0.4), (0, -5, 0)):
        mob(4.2, 2.8, "uovo", "mattone", 2, "muso", (1.35, -0.75, 3.7, "aperta", 0.5), (-1.35, -0.75, 3.7, "aperta", 0.5), open_=0.35, tilt=24, spots="viola", iris="ffd23a")
        for s in (-1, 1):
            ball("cuscino", (s * 1.3, -0.7, 2.95), (0.5, 0.62, 0.85), flat(PAPER), (0, s * 12, 0))
            ball("righe", (s * 1.32, -0.75, 2.95), (0.51, 0.25, 0.86), flat("7fd0e8"), (0, s * 12, 0))
    notes(((-2.2, -1.1, 5.9, -12), (-0.4, -1.1, 6.5, 8), (1.4, -1.1, 6.0, 16), (2.0, -1.1, 4.9, -8), (-2.4, -1.1, 4.7, 14)), "ffd23a")
    return dict(eye_at=(-0.8, -11.5, 2.4), target=(0, 0, 3.6), lens=68)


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


def card_85():
    """Cicccodorso del Sottoscala: palestra aperta ventiquattr'ore, soci uno."""
    sottoscala()
    yield
    with posed((0, -0.4, 0)):
        mob(3.7, 2.8, "pera", "ocra", 2, "denti", (1.2, -0.8, 4.4, "presa", 0.55), (-1.2, -0.8, 4.4, "presa", 0.55), open_=0.5, tilt=18, spots="mattone", iris="8a3fd0")
        lathe("fascia", [(0.86, 0), (0.98, 0), (0.98, 0.26), (0.86, 0.26), (0.86, 0)], flat("e2382e"), (0, 0, 3.25))
    tube("bilanciere", [(-2.0, -1.3, 4.4, 0.07), (0, -1.3, 4.6, 0.07), (2.0, -1.3, 4.4, 0.07)], flat("8f9fc0", coat=0.7))
    for s in (-1, 1):
        bucket((s * 1.5, -1.3, 4.45), (0, s * 90, 0), 0.85, "4a90d9")
        tube("asta", [(s * 1.5, -1.3, 4.42, 0.06), (s * 2.3, -1.3, 4.38, 0.06)], flat("8f9fc0"), per=2)
    for x, z in ((-1.3, 3.3), (1.35, 3.1), (1.6, 2.5)):
        ball("goccia", (x, -1.3, z), (0.09, 0.07, 0.16), flat("7fd0e8", coat=0.8))
    return dict(target=(0, 0, 2.95), lens=67)


def card_86():
    """Morganocchio in Ciabatte: giocoliere, quando il millepiedi del terzo presta le scarpe."""
    tetto()
    yield
    with posed((0, -0.5, 0.1), (0, 5, 0)):
        mob(3.6, 2.6, "patata", "viola", 2, "riso", (1.7, -1.0, 2.7, "aperta", 0.5), (-1.7, -1.0, 2.4, "aperta", 0.5), open_=0.95, look=(0.1, -1, 0.9), spots="malva", head=("spine",), iris="2f9f5a")
    for i, c in enumerate(("e2382e", "ffd23a", "46b8a4", "f26a9c", "4a90d9", "f0853a", "4fae5c")):
        a = math.radians(-8 + i * 32.7)
        slipper((math.cos(a) * 1.95, -1.3, 3.6 + math.sin(a) * 2.3), (0, i * 57, 0), c, 0.62)
    return dict(target=(0, 0, 3.4), lens=68)


def card_87():
    """Mornerello il Moroso: le bollette? Buonissime."""
    cassette()
    bills(((-1.9, -1.6, 0.05, 1.0, (-88, 0, 25)), (1.8, -1.7, 0.05, 1.0, (-88, 0, -20)), (2.05, -0.7, 4.9, 0.8, (0, 20, -10))))
    yield
    monster((0, -0.2, 0), 4.2, 2.9, "fagiolo", "salvia", spots="viola", eyes=((-0.3, 0.32, 0.42), (0.3, 0.32, 0.42)), open_=0.68, look=(0, -1, 0.2), iris="c9761f",
            mouth="grande", mouth_w=0.6, mouth_h=0.3, mouth_v=-0.32, head=("corno",), hands=((1, (1.6, -1.1, 3.1), "presa", 0.5), (-1, (-1.75, -1.0, 2.6), "presa", 0.48)))
    bills(((0.12, -1.75, 1.75, 0.85, (-12, 8, 0)), (1.65, -1.45, 3.3, 0.95, (0, 14, 0)), (-1.75, -1.35, 2.75, 0.95, (0, -16, 0))))
    return dict(target=(0.05, 0, 2.85), lens=72)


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


def card_89():
    """Sgrarunocchio senza Ascensore: stremato sul primo gradino."""
    scale()
    yield
    monster((0.1, -0.2, 0), 3.9, 2.2, "pera", "mattone", spots="ocra", lean=-0.25, eyes=((-0.42, 0.3, 0.36), (0.42, 0.3, 0.36)), open_=0.42, tilt=-14, look=(0, -1, -0.1), iris="2f9f5a",
            mouth="grande", mouth_w=0.6, mouth_h=0.34, mouth_v=-0.42, head=("corna",), hands=((1, (1.75, 0.9, 3.35), "presa", 0.52), (-1, (-1.55, -0.95, 1.2), "aperta", 0.48)), hat="zerbino")
    return dict(target=(0.2, 0, 2.7), lens=75)


def card_90():
    """Frozzilauro in Ciabatte: una ai piedi, l'altra in volo."""
    bacheca()
    yield
    monster((-0.15, -0.4, 0), 4.0, 2.7, "uovo", "mattone", coat="pelo", eyes=((-0.34, 0.28, 0.4), (0.34, 0.28, 0.4)), open_=0.55, tilt=28, iris="ffb52e",
            mouth="grande", mouth_w=0.62, mouth_h=0.28, mouth_v=-0.36, head=("corna",), hands=((1, (1.75, -1.0, 3.75), "presa", 0.5), (-1, (-1.75, -0.95, 1.6), "presa", 0.44)))
    slippers(2.7, "4a90d9", (-0.15, -0.4, 0))
    slipper((1.85, -1.3, 4.25), (0, 28, 0), "4a90d9", 1.0)
    return dict(target=(0, 0, 3.05), lens=69)


def card_91():
    """Gnolanocchio Mai Salutato: segnala con le bandierine, come in mare."""
    balcone()
    yield
    with posed((0, 0.1, 0.35), (0, -7, 0)):
        mob(4.0, 2.7, "fagiolo", "ocra", 2, "oh", (1.8, -0.8, 3.9, "presa", 0.55), (-1.5, -0.9, 3.0, "presa", 0.52), open_=0.9, spots="viola", tilt=-18, pupil=0.5, iris="2f9f8a", hat="cassetta")
    for x, z, a in ((1.55, 4.4, -28), (-1.65, 3.75, -30)):
        t = empty((x, -1.3, z), (0, a, 0))
        tube("asta", [(0, 0, -0.6, 0.05), (0, 0, 2.0, 0.05)], flat("c98a3c"), per=2).parent = t
        box("rosso", (1.1, 0.05, 0.5), flat("e2382e"), (0.58, 0, 1.7), parent=t, bevel=0.01)
        box("giallo", (1.1, 0.05, 0.5), flat("ffd23a"), (0.58, 0, 1.2), parent=t, bevel=0.01)
    return dict(eye_at=(-0.8, -11.5, 2.4), target=(0, 0, 3.6), lens=67)


def card_92():
    """Bulalauro il Moroso: cavalca il debito."""
    scale()
    yield
    with posed((-0.1, -0.9, 1.5), (30, 20, 8)):
        o = poster("bolletta", (0, 0, 0), 3.0, (-90, 0, 90), curl=0.25)
        with posed((0, 0, 0.05), (-26, -12, 0), 0.88):
            mob(3.6, 2.4, "pera", "malva", 2, "urlo", (2.0, -0.4, 2.7, "aperta", 0.52), (-2.0, -0.4, 3.2, "aperta", 0.52), open_=0.9, spots="ocra", head=("ciuffo",), iris="4a90d9")
    for z in (0.5, 1.0, 1.5):
        tube("scia", [(-2.6, -1.2, z + 1.7, 0.045), (-1.9, -1.2, z + 1.4, 0.045)], flat("ffffff", glow=1), per=2, seg=6)
    coins(((-1.6, -1.8, 0, 1), (1.9, -1.9, 0, 2), (0.6, -2.3, 0, 1)))
    return dict(target=(0, 0, 3.1), lens=69)


def card_93():
    """Morrudorso dell'Assemblea: silenzio in cortile. E anche sulle scale."""
    riunione()
    yield
    with posed((0, 0, 0.4)):
        b, face = mob(4.4, 2.8, "uovo", "salvia", 2, "urlo", (1.8, -1.0, 4.2, "presa", 0.55), (-1.6, -1.3, 1.6, "aperta", 0.42), legs=False, open_=0.5, tilt=22, spots="viola", iris="e2382e")
        wool = flat("fffaf0")
        for s in (-1, 1):
            for i in range(6):
                ball("ricciolo", face.c + V((s * (1.05 + 0.12 * (i > 1)), -0.35, 1.15 - i * 0.42)), (0.34, 0.36, 0.26), wool)
        for i in range(5):
            ball("ricciolo", face.top((i - 2) * 0.24, 0.05) + V((0, -0.2, 0)), (0.36, 0.42, 0.28), wool)
    t = empty((1.75, -1.4, 4.75), (0, -38, 0), 1.1)
    tube("manico", [(0, 0, -0.6, 0.08), (0, 0, 0.8, 0.08)], flat("a8693c", coat=0.4), per=2).parent = t
    lathe("mazza", [(0, -0.6), (0.36, -0.6), (0.36, -0.42), (0.28, -0.4), (0.28, 0.4), (0.36, 0.42), (0.36, 0.6), (0, 0.6)], flat("8c4a2b", coat=0.5), (0, 0, 0.85), (0, 90, 0), parent=t)
    return dict(target=(0.1, 0, 3.5), lens=68)


def card_94():
    """Taladorso Mai Salutato: festa a sorpresa. La sorpresa è che non è venuto nessuno."""
    riunione()
    yield
    with posed((0, 0, 0.2)):
        b, face = mob(4.2, 2.6, "pera", "viola", 2, "muso", (1.2, -1.45, 1.55, "presa", 0.42), (-1.5, -1.3, 1.6, "aperta", 0.42), legs=False, open_=0.6, tilt=-26, pupil=0.5, spots="malva", iris="4a90d9")
        lathe("cappellino", [(0, 1.3), (0.5, 0), (0.44, 0), (0, 1.1)], flat("ffd23a"), face.top(0, -0.08))
        ball("pompon", face.top(0, 1.25), 0.17, flat("e2382e"))
        for z, r in ((0.3, 0.42), (0.65, 0.28)):
            lathe("riga", [(r, 0), (r + 0.03, 0), (r - 0.02, 0.12), (r - 0.05, 0.12), (r, 0)], flat("e2382e"), face.top(0, z - 0.08))
    lathe("torta", [(0, 0), (0.75, 0), (0.75, 0.55), (0, 0.55)], flat("ff9ab8"), (0.35, -1.7, 1.55))
    lathe("panna", [(0, 0.55), (0.8, 0.5), (0.8, 0.68), (0, 0.72)], flat(PAPER), (0.35, -1.7, 1.55))
    for x in (-0.05, 0.35, 0.75):
        tube("candelina", [(x, -1.9, 2.2, 0.05), (x, -1.9, 2.6, 0.05)], flat("4a90d9"), per=2, seg=8)
        ball("fiamma", (x, -1.9, 2.72), (0.06, 0.06, 0.12), flat("ffb02e", glow=1))
    balloons((-1.55, -0.4, 5.3), (-1.6, -1.6, 1.9), ("e2382e", "46b8a4", "ffd23a"))
    return dict(target=(0, 0, 3.6), lens=68)


def card_95():
    """Gnogamino dell'Assemblea: approvato all'unanimità, tre voti su tre. Tutti suoi."""
    riunione()
    yield
    for x, y, s, a, c, sd in ((-1.65, 0.1, 0.84, 10, "mattone", 1), (1.65, 0.1, 0.84, -10, "mattone", 2), (0, -0.5, 1.0, 0, "mattone", 3)):
        with posed((x, y, 0.35), (0, a * 0.6, a), s):
            mob(4.2, 2.2, "torre", c, 2, "urlo", (1.0 if x <= 0 else 1.3, -0.8, 5.3, "aperta", 0.58), None, legs=False, open_=0.7, tilt=12, spots="ocra", coat="strisce", head=("corno",), iris="2f9fd0", seed=sd)
    return dict(target=(0, 0, 3.7), lens=66)


def card_96():
    """Bronforello in Ciabatte: sonnambulo dal 2011. Mai caduto. Quasi."""
    tetto(night=True)
    yield
    with posed((-0.1, -0.6, 0.1), (0, 6, 40)):
        mob(4.0, 2.5, "pera", "malva", 2, "oh", (0.75, -2.5, 2.7, "aperta", 0.52), (-0.75, -2.5, 2.7, "aperta", 0.52), open_="dorme", spots="viola")
        slippers(2.5, "46b8a4", pompon="ffd23a")
        # il berretto da notte
        tube("berretto", [(0, 0, 3.55, 0.82), (0.15, 0.1, 4.1, 0.6), (0.7, 0.2, 4.5, 0.32), (1.3, 0.1, 4.0, 0.12)], flat("4a90d9"))
        ball("pompon", (1.35, 0.1, 3.8), 0.2, flat(PAPER))
        lathe("bordo", [(0.78, 0), (0.98, 0), (0.98, 0.26), (0.78, 0.26), (0.78, 0)], flat(PAPER), (0, 0, 3.35))
    ball("bolla", (0.35, -2.4, 2.55), 0.33, flat("d8f4ff", coat=0.9))
    zeds((0.9, -1.4, 4.9), 1.1)
    return dict(target=(0.3, 0, 3.0), lens=67)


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


def card_98():
    """Bronccoldo il Ficcanaso: col bicchiere sulla porta si sente anche il frigo."""
    pianerottolo(-1.9)
    yield
    with posed((0.75, 0.0, 0), (0, -12, -62), 1.1):
        monster((0, 0, 0), 3.9, 2.4, "pera", "ocra", spots="viola", coat="strisce", eyes=((-0.44, 0.28, 0.4), (0.44, 0.28, 0.4)), open_=0.75, look=(0.85, -0.6, 0.3), iris="2f9fd0",
                mouth="sorriso", mouth_v=-0.42, mouth_w=0.6, nose="e2563a", head=("ciuffo",), hands=((-1, (-0.6, -1.5, 3.2), "presa", 0.5), (1, (1.35, -0.6, 1.15), "aperta", 0.44)), tail=True)
    lathe("bicchiere", [(0, 0), (0.26, 0), (0.36, 0.75), (0.3, 0.75), (0, 0.1)], flat("bfeaf2", coat=0.9), (-1.05, -0.4, 3.65), (0, -90, -20))
    return dict(target=(0.05, 0, 2.8), lens=72)


def card_99():
    """Trubinocchio Mai Salutato: la pianta almeno ascolta."""
    pianerottolo(-2.0)
    yield
    with posed((-0.35, -0.3, 0), (0, 12, 22)):
        mob(3.9, 2.6, "fagiolo", "viola", 2, "riso", (1.7, -0.9, 2.9, "aperta", 0.5), (1.2, -1.7, 1.7, "aperta", 0.42), open_="dorme", spots="salvia", head=("orecchie",))
    plant((1.4, -1.35, 0), 1.35)
    k.eye((1.25, -2.1, 0.75), 0.17, (-0.5, -1, 0.3), iris="2f9f5a")
    k.eye((1.65, -2.1, 0.75), 0.17, (-0.5, -1, 0.3), iris="2f9f5a")
    for x, z, s in ((0.3, 4.9, 0.7), (0.75, 5.6, 1.0)):
        for q in (-1, 1):
            tube("cuore", [(x, -1.3, z - 0.22 * s, 0.08 * s), (x + q * 0.24 * s, -1.3, z + 0.08 * s, 0.15 * s), (x + q * 0.13 * s, -1.3, z + 0.28 * s, 0.13 * s), (x, -1.3, z + 0.16 * s, 0.09 * s)], flat("e2382e", coat=0.6))
        ball("cuore", (x, -1.3, z + 0.05 * s), (0.2 * s, 0.13 * s, 0.17 * s), flat("e2382e", coat=0.6))
    return dict(target=(0.1, 0, 2.9), lens=71)


def card_100():
    """Bubibrax il Brontolone: capriccio delle 18:30, puntualissimo."""
    ascensore()
    yield
    with posed((0, -2.7, 0.95), (-80, 0, 0), 0.98):
        mob(3.6, 2.7, "uovo", "mattone", 2, "urlo", (2.0, -0.2, 3.7, "presa", 0.55), (-2.0, -0.5, 3.0, "presa", 0.55), open_=0.2, tilt=24, look=(0, -1, 0.9), spots="ocra", head=("corna",), belly=None, tail=True)
    for s in (-1, 1):
        for i in range(3):
            ball("lacrima", (s * (1.3 + i * 0.12), -0.3 - i * 0.55, 1.9), (0.09, 0.08, 0.16), flat("7fd0e8", coat=0.9), (0, s * (30 + i * 25), 0))
    strokes((-2.0, -0.4, 1.7), (110, 140, 170), 0.5, 0.85)
    strokes((2.0, -0.2, 1.7), (70, 40, 10), 0.5, 0.85)
    return dict(eye_at=(-0.4, -8.8, 9.5), target=(0, 0.1, 0.9), lens=80)


def card_101():
    """Buccobrax Mai Salutato: l'angelo di neve, senza neve."""
    cortile(middle=False)
    yield
    with posed((0, -2.5, 0.7), (-84, 0, 0), 0.95):
        mob(3.7, 2.5, "fagiolo", "salvia", 2, "riso", (2.1, 0.2, 2.9, "aperta", 0.5), (-2.1, 0.2, 2.3, "aperta", 0.5), open_=0.8, look=(0, -1, 0), spots="ocra", head=("antenne",), iris="c9761f")
    for r in (2.45, 2.7):
        for s in (-1, 1):
            tube("scia", [(s * r * math.cos(a), -1.0 + r * math.sin(a), 0.05, 0.04) for a in (-0.35, 0.0, 0.35)], flat("ffffff", glow=1), seg=6)
    return dict(eye_at=(-0.4, -7.6, 10.5), target=(0, 0.2, 0.7), lens=82)


def card_102():
    """Speffo il Ficcanaso: è solo un lenzuolo. Coi denti."""
    lavanderia()
    yield
    with posed((-0.1, -0.6, 0), (0, -5, 0), 1.08):
        b, face = mob(4.1, 2.8, "pera", "lenzuolo", 2, "riso", (1.7, -1.0, 2.5, "aperta", 0.5), (-1.7, -1.0, 3.1, "aperta", 0.5), open_=0.98, belly=None, look=(0.6, -1, 0.1), iris="8a3fd0", pupil=0.34, nose="f26a9c")
        lathe("orlo", [(1.0, 1.9), (1.45, 1.0), (1.75, 0.3), (1.62, 0.3), (1.3, 1.0), (1.0, 1.9)], flat("fffaf0"))
        for i, (x, z) in enumerate(((-0.75, 1.3), (0.2, 1.05), (0.95, 1.4), (-0.3, 0.6), (0.75, 0.6), (-1.2, 0.65))):
            y = -(1.32 + (1.4 - z) * 0.33) * math.sqrt(max(0.1, 1 - (x / 1.75) ** 2))
            ball("fiorellino", (x, y, z), (0.17, 0.08, 0.17), flat(("4a90d9", "f26a9c", "ffd23a")[i % 3]))
        box("molletta", (0.12, 0.2, 0.4), flat("e2382e"), face.top(-0.35, 0.12), (0, -18, 0), bevel=0.03)
        box("molletta", (0.12, 0.2, 0.4), flat("4fae5c"), face.top(0.4, 0.12), (0, 18, 0), bevel=0.03)
    return dict(target=(0, 0, 2.9), lens=69)


def card_103():
    """Zumccotto del Sottoscala: il pavimento è freddo, il soffitto no."""
    sottoscala()
    yield
    with posed((0, -1.4, 7.2), (0, 180, 0), 1.0):
        monster((0, 0, 0), 4.3, 2.9, "fagiolo", "mattone", spots="viola", coat="strisce", eyes=((-0.4, 0.12, 0.34), (0.4, 0.12, 0.34), (-0.2, 0.52, 0.27), (0.2, 0.52, 0.27)), open_=0.85, iris="ffd23a", pupil=0.3,
                mouth="grande", mouth_w=0.6, mouth_h=0.28, mouth_v=-0.42, legs=False,
                hands=((1, (2.3, -0.6, 0.6), "aperta", 0.45), (-1, (-2.3, -0.6, 0.6), "aperta", 0.45), (1, (2.4, -0.7, 2.2), "aperta", 0.5), (-1, (-2.4, -0.7, 2.2), "aperta", 0.5), (1, (1.5, -0.8, 4.9), "aperta", 0.55), (-1, (-1.5, -0.8, 4.9), "aperta", 0.55)))
    return dict(target=(0, 0, 3.7), lens=66)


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


def card_106():
    """Brontoldo del Sottoscala: Sua Maestà riceve tra uno scatolone e l'altro."""
    sottoscala()
    yield
    for x, y, z, w, h, c in ((0, 0.3, 0.55, 3.4, 1.1, "d9a35c"), (0, 0.9, 2.2, 2.6, 2.4, "c98a4c"), (-1.55, -0.1, 1.5, 0.7, 0.9, "e0ab64"), (1.55, -0.1, 1.5, 0.7, 0.9, "e0ab64")):
        box("trono", (w, 1.6 if z < 2 else 0.8, h), flat(c), (x, y, z), bevel=0.03)
    with posed((0, -0.4, 1.0)):
        b, face = mob(4.0, 2.7, "pera", "viola", 3, "riso", (1.8, -1.0, 2.3, "presa", 0.48), (-1.6, -1.1, 1.2, "presa", 0.42), legs="seduto", open_=0.5, tilt=12, spots="malva", belly="ffe2b0", iris="ffd23a")
        crown(face.top(0, -0.12), (0, 8, 0), 1.25)
        tube("mantello", [(-1.25, -0.2, 2.2, 0.26), (-0.6, -1.05, 1.95, 0.26), (0, -1.25, 1.88, 0.26), (0.6, -1.05, 1.95, 0.26), (1.25, -0.2, 2.2, 0.26)], flat("fffaf0"))
        for x in (-0.8, -0.3, 0.3, 0.8):
            ball("macchia", (x, -1.35 + abs(x) * 0.3, 1.98), (0.06, 0.05, 0.1), flat(INK))
    broom((1.8, -1.6, 6.0), (180, 4, 0), 1.0)
    return dict(target=(0, 0, 3.4), lens=67)


def card_107():
    """Burupone il Moroso: mai visto quello del manifesto, giura il signore coi baffi."""
    bacheca()
    yield
    with posed((-0.1, -0.5, 0), (0, 4, 0), 1.05):
        b, face = mob(4.1, 2.8, "fagiolo", "viola", 2, "boh", (1.7, -0.9, 2.6, "aperta", 0.5), (-1.55, -1.1, 1.3, "presa", 0.42), open_=0.65, look=(0.7, -1, 0.1), spots="malva", head=("orecchie",), iris="e2382e")
        c = face.at(0, 0.3, 0.42)
        black = flat("2c2838", coat=0.8)
        for s in (-1, 1):
            lathe("montatura", [(0.44, 0), (0.54, 0), (0.54, 0.1), (0.44, 0.1), (0.44, 0)], black, c + V((s * 0.52, -0.05, 0)), (90, 0, 0))
            tube("baffo", [(*(c + V((0, -0.1, -0.72))), 0.17), (*(c + V((s * 0.42, -0.08, -0.7))), 0.16), (*(c + V((s * 0.85, 0.1, -0.52))), 0.03)], black)
        ball("nasone", c + V((0, -0.22, -0.32)), (0.24, 0.3, 0.32), flat("ffb48a", coat=0.4))
        lathe("cappello", [(0, 0.95), (0.7, 0.9), (0.8, 0.1), (1.35, 0.05), (1.35, -0.08), (0, -0.08)], flat("a8693c"), face.top(0, -0.1), (6, -8, 0))
        lathe("nastro", [(0.78, 0.1), (0.84, 0.1), (0.82, 0.34), (0.76, 0.34), (0.78, 0.1)], flat("e2382e"), face.top(0, -0.1), (6, -8, 0))
    return dict(target=(0, 0, 3.0), lens=68)


def card_108():
    """Rizzipone il Brontolone: litiga da solo, e perde."""
    cortile(middle=False)
    yield
    with posed((0, -0.4, 0)):
        k.body("tronco", [((0, 0, 1.35), (1.45, 1.1, 1.3)), ((-0.62, -0.75, 0.18), (0.42, 0.6, 0.22)), ((0.62, -0.75, 0.18), (0.42, 0.6, 0.22))],
               [], lambda p, n: k.mix(k.rgb("9c2566"), k.rgb("f26a9c"), k.step(-0.6, 0.4, n.z)) if (p.x / 0.8) ** 2 + ((p.z - 1.2) / 0.85) ** 2 > 1 or n.y > -0.2 else k.rgb("ffe2b0"), k.skin("tronco", coat=0.4), voxel=0.035)
    with posed((-0.85, -0.45, 1.3), (0, -20, 26), 0.86):
        mob(3.6, 1.9, "torre", "malva", 2, "urlo", None, (-1.7, -0.7, 1.4, "presa", 0.4), legs=False, belly=None, open_=0.5, tilt=26, look=(0.6, -1, 0), head=("corno",), iris="ffd23a")
    with posed((0.85, -0.45, 1.3), (0, 20, -26), 0.86):
        mob(3.4, 1.9, "torre", "malva", 1, "urlo", (1.7, -0.7, 1.4, "presa", 0.4), None, legs=False, belly=None, open_=0.5, look=(-0.6, -1, 0), head=("corna",), iris="2f9f5a", seed=4)
    for x, z in ((-0.12, 4.9), (0.2, 5.4), (0.0, 5.95)):
        tube("saetta", [(x, -1.2, z + 0.4, 0.02), (x + 0.2, -1.2, z + 0.1, 0.07), (x - 0.05, -1.2, z + 0.05, 0.07), (x + 0.1, -1.2, z - 0.3, 0.01)], flat("fff04a", glow=1), per=1, seg=6)
    return dict(target=(0, 0, 3.1), lens=69)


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


def card_110():
    """Trutodorso col Citofono Rotto: otto secondi in sella, record di quartiere."""
    citofono(broken=True)
    sparks((2.1, 0.6, 5.7), 0.9)
    yield
    handset((0.1, -0.9, 2.0), (0, 68, 14), 2.9)
    cord([(1.6, -0.9, 1.0), (2.3, -0.6, 1.8), (1.9, 0.4, 2.8), (2.2, 0.9, 3.4)], 26, 0.13)
    with posed((0.05, -0.8, 1.75), (0, -14, 12), 0.95):
        b, face = mob(3.7, 2.6, "pera", "mattone", 2, "urlo", (0.7, -1.3, 1.1, "presa", 0.42), (-1.7, -0.6, 4.0, "aperta", 0.55), legs="seduto", open_=0.8, spots="ocra", iris="2f9f5a", tail=True)
        straw = flat("e0a860")
        lathe("cappello", [(0, 0.8), (0.55, 0.85), (0.72, 0.1), (1.5, 0.28), (1.5, 0.16), (0.7, -0.05), (0, -0.05)], straw, face.top(0, -0.1), (8, -10, 0))
        lathe("nastro", [(0.7, 0.1), (0.78, 0.1), (0.72, 0.34), (0.66, 0.34), (0.7, 0.1)], flat("e2382e"), face.top(0, -0.1), (8, -10, 0))
    strokes((-1.9, -1.2, 1.4), (170, 195, 220), 0.4, 0.9)
    return dict(target=(0, 0, 3.4), lens=66)


def card_111():
    """Blaladorso col Citofono Rotto: sinfonia per dodici campanelli."""
    citofono()
    yield
    with posed((-0.75, -0.3, 0), (0, 6, 24)):
        mob(4.6, 2.4, "torre", "viola", 4, "riso", (1.9, -0.5, 4.9, "punta", 0.58), (-1.9, -0.8, 4.5, "presa", 0.56), open_="dorme", spots="malva", coat="strisce", head=("ciuffo",),
            more=((2.1, -0.6, 3.6, "punta", 0.48), (2.0, -0.7, 2.4, "punta", 0.4), (-1.8, -0.9, 2.6, "aperta", 0.44)))
    tube("bacchetta", [(-2.3, -1.6, 4.4, 0.05), (-2.0, -1.6, 5.8, 0.025)], flat(PAPER), per=2)
    tube("farfallino", [(-0.95, -1.75, 2.75, 0.2), (-0.6, -1.85, 2.72, 0.07), (-0.25, -1.75, 2.75, 0.2)], flat("e2382e"), per=3)
    notes(((-1.1, -1.2, 6.2, -10), (0.3, -1.2, 6.7, 12), (1.7, -1.2, 6.5, -6), (-2.4, -1.2, 6.7, 14)))
    return dict(target=(0.05, 0, 3.6), lens=66)


def card_112():
    """Cicfognac senza Ascensore: se non sale lui, lo porto su io."""
    scale()
    yield
    with posed((-0.05, -0.5, 0)):
        mob(3.5, 3.2, "fagiolo", "salvia", 2, "urlo", (1.55, -0.6, 4.0, "aperta", 0.55), (-1.55, -0.6, 4.0, "aperta", 0.55), open_=0.45, tilt=24, coat="pelo", iris="e2382e")
    steel, dark = flat("c4cad8", coat=0.6), flat("5f6680", coat=0.3)
    t = empty((0, -0.6, 5.7), (0, -7, 6))
    box("cabina", (3.5, 1.9, 3.0), dark, parent=t, bevel=0.08)
    for s in (-1, 1):
        box("porta", (1.45, 0.1, 2.5), steel, (s * 0.76, -0.95, -0.05), parent=t, bevel=0.02)
    box("quadrante", (1.4, 0.12, 0.26), flat("1d1a2a"), (0, -0.97, 1.36), parent=t, bevel=0.03)
    for i in range(4):
        ball("piano", (-0.45 + i * 0.3, -1.05, 1.36), (0.07, 0.04, 0.07), flat("ff5a2e", glow=1)).parent = t
    poster("ascensore", (0.75, -1.02, 0.1), 1.05, (0, 6, 0), t, curl=0.4)
    for x in (-0.6, 0.3):
        tube("cavo", [(x, 0, 1.5, 0.06), (x + 0.3, 0, 2.3, 0.06), (x - 0.3, -0.3, 2.9, 0.06)], flat(INK)).parent = t
    return dict(target=(0, 0, 3.6), lens=64)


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
