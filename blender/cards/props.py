"""Oggetti di scena che vanno bene per ogni set: quelli di un set solo stanno nel suo file."""
import math
import random

import ink_kit as k
from ink_kit import V, ball, box, empty, flat, lathe, tube
from monsters import INK

PAPER = "fffaf0"


def bulb(at, on=True):
    x, y, z = at
    tube("filo", [(x, y, z + 0.3, 0.025), (x, y, z + 6, 0.025)], flat(INK), per=2, seg=6)
    lathe("portalampada", [(0, 0.12), (0.1, 0.12), (0.1, 0.34), (0, 0.34)], flat("5a5468"), at)
    ball("lampadina", (x, y, z - 0.08), (0.2, 0.2, 0.25), flat("fff2a0", glow=1))


def sparks(at, size=1.0, seed=3):
    rng = random.Random(seed)
    for a in (150, 95, 40, 205, -25, 260):
        d = V((math.cos(math.radians(a)), -0.1, math.sin(math.radians(a))))
        n = V((-d.z, 0, d.x)) * rng.choice((-0.12, 0.12))
        o = V(at)
        tube("scintilla", [(*(o + d * 0.3 * size), 0.07 * size), (*(o + (d * 0.55 + n) * size), 0.085 * size), (*(o + d * 1.0 * size), 0.01)], flat("fff04a", glow=1), per=1, seg=6)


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


def bubbles(spots):
    for x, y, z, r in spots:
        ball("bolla", (x, y, z), r, flat("d8f4ff", coat=0.9))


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


def coins(spots, seed=1):
    """Monete sparse: (x, y, z) del centro di ogni pila e quante."""
    rng = random.Random(seed)
    gold = flat("f7c23a", coat=0.9)
    for x, y, z, n in spots:
        for i in range(n):
            lathe("moneta", [(0, 0), (0.24, 0), (0.24, 0.07), (0, 0.07)], gold, (x + rng.uniform(-0.04, 0.04), y + rng.uniform(-0.04, 0.04), z + i * 0.08), (rng.uniform(-5, 5), rng.uniform(-5, 5), 0), seg=24)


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
