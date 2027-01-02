"""Le illustrazioni delle cinque Leggendarie uniche (#290), quelle nelle teche delle stanze segrete.

    uv run --no-project --with pillow blender/cards/make.py UNI <cartella> 1-5

Sono tutte ambientate in una stanza segreta di notte, viola e oro come la cornice di queste carte. Ogni
luogo ha il pavimento a z = 0 e il protagonista verso (0, 0, 0), che guarda -Y. La scena è quella della
frase buffa dell'Album. Il vetro è solo bordi e riflessi: il disegno non ha trasparenze.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ink_kit as k  # noqa: E402
import monsters  # noqa: E402
from ink_kit import V, ball, box, empty, flat, lathe, tube  # noqa: E402
from monsters import INK, monster, posed  # noqa: E402
from props import crown, slippers, strokes  # noqa: E402
from set_par import view  # noqa: E402

monsters.COLORS.update({
    "turchese": ("3fd0c0", "1a6a84"), "corallo": ("ff7d5c", "a8304a"), "notte": ("5c78e8", "2a2c84"), "lime": ("a8d84a", "3f8048"), "orchidea": ("c070f0", "5a2a9c"),
})
GOLD, WHITE, RED, STEEL = "f7c23a", "fffaf0", "d8304a", "c4cad8"
LIGHT = "fff3c4"


def gold():
    return flat(GOLD, coat=0.9)


# ---------------------------------------------------------------- la stanza

def stanza(wall="5a3f96", glow="8a62c4", stones=("664aa6", "9a74d2"), floor_=("8c5a3c", "74482f"), lamp=0.0):
    """Muro di pietre viola con la macchia di luce del faretto, pavimento di assi."""
    box("muro", (16, 0.2, 14), flat(wall), (0, 2.6, 6), bevel=0.01)
    ball("luce", (lamp, 2.5, 3.9), (3.1, 0.06, 3.5), flat(glow))
    rng = random.Random(8)
    for i in range(22):
        x, z = rng.uniform(-4.4, 4.4), rng.uniform(0.9, 8.5)
        inside = ((x - lamp) / 3.1) ** 2 + ((z - 3.9) / 3.5) ** 2 < 0.8
        box("pietra", (rng.uniform(0.6, 1.1), 0.1, rng.uniform(0.3, 0.48)), flat(stones[inside]), (x, 2.42, z), bevel=0.09)
    for i in range(-7, 8):
        box("asse", (0.86, 9, 0.2), flat(floor_[i % 2]), (i * 0.88, -1.6, -0.1), bevel=0.03)
    box("zoccolo", (16, 0.16, 0.5), flat("3a2468"), (0, 2.38, 0.25), bevel=0.05)


def shine(at, length=1.0, angle=35, r=0.05):
    """Il riflesso sul vetro: due righe bianche."""
    d = V((math.cos(math.radians(90 - angle)), 0, math.sin(math.radians(90 - angle))))
    for i, n in ((0, 1.0), (1, 0.55)):
        p = V(at) + V((i * 0.24, 0, -i * 0.1))
        tube("riflesso", [(*p, r), (*(p + d * length * n), r)], flat("ffffff", glow=1), per=2, seg=6)


def glitter(spots):
    """Luccichii a quattro punte: (x, y, z, misura)."""
    for x, y, z, s in spots:
        for a, n in ((0, 1.0), (90, 0.7)):
            d = V((math.sin(math.radians(a)), 0, math.cos(math.radians(a)))) * s * n
            p = V((x, y, z))
            tube("luccichio", [(*(p - d), 0.01), (*p, 0.3 * s), (*(p + d), 0.01)], flat(LIGHT, glow=1), per=4, seg=6)


def glass_case(at, w, d, h, rim=0.07):
    """Una teca squadrata: base d'oro, spigoli e riflessi."""
    x, y, z = at
    box("base", (w + 0.3, d + 0.3, 0.28), gold(), (x, y, z), bevel=0.06)
    edge = flat("bfe6f4", coat=0.9)
    for u in (-1, 1):
        for v in (-1, 1):
            tube("spigolo", [(x + u * w / 2, y + v * d / 2, z, rim), (x + u * w / 2, y + v * d / 2, z + h, rim)], edge, per=2, seg=8)
        tube("spigolo", [(x + u * w / 2, y - d / 2, z + h, rim), (x + u * w / 2, y + d / 2, z + h, rim)], edge, per=2, seg=8)
        tube("spigolo", [(x - w / 2, y + u * d / 2, z + h, rim), (x + w / 2, y + u * d / 2, z + h, rim)], edge, per=2, seg=8)


def padlock(at, size=1.0, color=GOLD, rot=(0, 0, 0)):
    t = empty(at, rot, size)
    box("lucchetto", (0.62, 0.3, 0.52), flat(color, coat=0.8), (0, 0, 0), parent=t, bevel=0.1)
    tube("arco", [(-0.19, 0, 0.2, 0.065), (-0.19, 0, 0.45, 0.065), (0, 0, 0.62, 0.065), (0.19, 0, 0.45, 0.065), (0.19, 0, 0.2, 0.065)], flat(STEEL, coat=0.8)).parent = t
    ball("toppa", (0, -0.16, 0.03), (0.075, 0.04, 0.075), flat(INK)).parent = t
    box("toppa", (0.06, 0.05, 0.16), flat(INK), (0, -0.16, -0.08), parent=t, bevel=0.01)


def key(at, rot, size=1.0, color=GOLD):
    """Appesa per l'anello, che sta nell'origine."""
    t = empty(at, rot, size)
    m = flat(color, coat=0.9)
    ring = [(0.2 * math.cos(a * math.tau / 10), 0, 0.2 * math.sin(a * math.tau / 10) - 0.2, 0.06) for a in range(11)]
    tube("anello", ring, m, per=3, seg=10).parent = t
    tube("gambo", [(0, 0, -0.4, 0.055), (0, 0, -1.0, 0.055)], m, per=2, seg=10).parent = t
    for z, n in ((-0.78, 0.2), (-0.95, 0.27)):
        box("dente", (n, 0.08, 0.1), m, (n / 2, 0, z), parent=t, bevel=0.015)


def chain(points, size=0.17):
    """Una catena di anelli alternati lungo i punti (x, y, z)."""
    path = [V(p[:3]) for p in k.curve([(*p, 1) for p in points], 24)]
    links, last = [path[0]], path[0]
    for p in path:
        if (p - last).length >= size * 1.55:
            links.append(p)
            last = p
    metal = flat(STEEL, coat=0.8)
    for i in range(len(links) - 1):
        a, b = links[i], links[i + 1]
        way = (b - a).normalized()
        side = way.cross(V((0, 1, 0))).normalized() if i % 2 else V((0, -1, 0))
        c = (a + b) / 2
        ring = [(*(c + way * math.cos(q * math.tau / 8) * size * 1.15 + side * math.sin(q * math.tau / 8) * size * 0.72), 0.048) for q in range(9)]
        tube("anello", ring, metal, per=3, seg=8)


# ---------------------------------------------------------------- le carte

def curtain(x0, x1, y, z, color=RED, folds=7):
    for i in range(folds):
        x = x0 + (x1 - x0) * (i + 0.5) / folds
        r = abs(x1 - x0) / folds * 0.62
        tube("tenda", [(x, y, z, r * 0.8), (x + 0.03, y - 0.05, z * 0.5, r), (x, y, 0.1, r * 1.15)], flat(color if i % 2 else "b82042", coat=0.15), per=5, seg=14)


def card_1():
    """Sgraffilauro Copia Unica: ne esiste una sola al mondo. Dietro la tenda c'è l'altra."""
    stanza(lamp=-0.5)
    # la copia sbircia da dietro la tenda
    with posed((1.55, 1.15, 0.25), (0, 7, 0), 0.86):
        monster((0, 0, 0), 4.6, 2.5, "fagiolo", "orchidea", spots="ocra", eyes=((-0.34, 0.26, 0.42), (0.34, 0.26, 0.42)), open_=1.0, look=(-0.35, -1, 0), iris="ffb52e", pupil=0.3,
                mouth="o", mouth_v=-0.36, head=("corna",), legs=False, hands=())
        crown((0, 0, 4.5), (0, 8, 0), 0.9)
    tube("bastone", [(0.9, 0.65, 6.75, 0.09), (5.0, 0.65, 6.75, 0.09)], gold(), per=2)
    curtain(1.75, 4.1, 0.6, 6.7)
    lathe("podio", [(0, 0), (1.75, 0), (1.75, 0.5), (0, 0.5)], flat("3a2468"), (-0.65, -0.6, 0))
    lathe("bordo", [(1.6, 0.44), (1.85, 0.44), (1.85, 0.6), (1.6, 0.6)], gold(), (-0.65, -0.6, 0))
    yield
    with posed((-0.65, -0.6, 0.58)):
        monster((0, 0, 0), 4.3, 2.5, "fagiolo", "orchidea", spots="ocra", eyes=((-0.34, 0.26, 0.42), (0.34, 0.26, 0.42)), open_=0.52, tilt=-14, iris="ffb52e", pupil=0.36,
                mouth="sorriso", mouth_w=0.66, mouth_v=-0.34, head=("corna",), hands=((1, (1.45, -1.15, 1.75), "presa", 0.5), (-1, (-1.35, -0.75, 4.0), "punta", 0.55)))
        crown((0, 0, 4.2), (0, -6, 0), 0.95)
    glitter(((-1.95, -1.8, 2.75, 0.26), (0.62, -1.8, 4.75, 0.24)))
    return view((0.0, 0, 2.15), 73)


def card_2():
    """Tecamino Sotto Vetro: trent'anni sotto una campana, appannata dove vuole lui."""
    stanza(lamp=0)
    lathe("piede", [(0, 0), (2.5, 0), (2.5, 0.2), (2.25, 0.5), (0, 0.5)], flat("7a4428", coat=0.4), (0, 0, 0))
    lathe("orlo", [(2.15, 0.48), (2.38, 0.48), (2.38, 0.66), (2.15, 0.66)], gold())
    yield
    with posed((0, 0.1, 0.5)):
        monster((0, 0, 0), 4.1, 3.0, "pera", "turchese", spots="lime", eyes=((-0.36, 0.3, 0.44), (0.36, 0.3, 0.44)), open_=0.6, look=(0.25, -1, -0.1), iris="e8483a", pupil=0.36,
                mouth="o", mouth_v=-0.42, head=("antenne",), hands=((1, (1.45, -1.3, 2.5), "aperta", 0.5), (-1, (-1.15, -1.35, 1.25), "punta", 0.42)))
        slippers(3.0, RED)
    # la campana: il profilo, il pomo e i riflessi
    glass = flat("c8ecf8", coat=0.9)
    arc = [(-2.2, 0.66), (-2.2, 3.6), (-1.75, 5.0), (-0.8, 5.75), (0, 5.9), (0.8, 5.75), (1.75, 5.0), (2.2, 3.6), (2.2, 0.66)]
    tube("campana", [(x, 0, z, 0.06) for x, z in arc], glass, seg=8)
    ball("pomo", (0, 0, 6.12), 0.24, gold())
    shine((1.25, -1.9, 4.35), 0.95, -28)
    # l'alito sul vetro, con una faccina disegnata col dito
    ball("appannato", (-0.72, -2.05, 1.72), (1.06, 0.03, 0.82), flat("d4eef8", glow=1))
    for x, z, n in ((-1.5, 0.95, 0.35), (-0.95, 0.85, 0.5), (-0.2, 0.95, 0.3)):
        tube("goccia", [(x, -2.06, z + 0.15, 0.05), (x, -2.06, z - n * 0.5, 0.05), (x, -2.06, z - n, 0.085)], flat("d4eef8", glow=1), seg=8)
    line = flat("3f8fb0")
    for x in (-0.95, -0.5):
        ball("faccina", (x, -2.12, 1.98), (0.08, 0.03, 0.14), line)
    tube("faccina", [(-1.2, -2.12, 1.6, 0.05), (-0.72, -2.12, 1.32, 0.06), (-0.24, -2.12, 1.6, 0.05)], line, seg=6)
    return view((0, 0, 2.5), 70)


def card_3():
    """Serrabrax dei Sette Lucchetti: le chiavi le ha in testa, appese alle corna."""
    stanza(lamp=0.2)
    lathe("cassaforte", [(0, -0.2), (2.5, -0.2), (2.5, 0.15), (2.15, 0.25), (0, 0.25)], flat("7886a8", coat=0.5), (0.2, 2.2, 4.1), (90, 0, 0))
    for i in range(10):
        a = i * math.tau / 10
        ball("bullone", (0.2 + math.cos(a) * 2.28, 1.9, 4.1 + math.sin(a) * 2.28), 0.14, gold())
    yield
    monster((0, -0.2, 0), 4.7, 3.0, "uovo", "corallo", eyes=((-0.36, 0.3, 0.42), (0.36, 0.3, 0.42)), open_=0.95, tilt=-16, look=(0.3, -1, -0.45), iris="2f8fd0", pupil=0.3,
            mouth="storta", mouth_w=0.42, mouth_v=-0.14, hands=((1, (1.95, -1.3, 2.75), "aperta", 0.5), (-1, (-1.95, -1.3, 2.75), "aperta", 0.5)))
    for s in (-1, 1):
        tube("corno", [(s * 0.75, -0.2, 4.35, 0.27), (s * 1.3, -0.3, 4.75, 0.2), (s * 1.75, -0.4, 5.3, 0.13), (s * 1.72, -0.45, 5.75, 0.03)], flat("ffe9b8", coat=0.4))
    for x, z, r, c in ((-1.42, 4.95, -14, GOLD), (-1.68, 5.28, 12, STEEL), (1.18, 4.75, 12, STEEL), (1.48, 4.98, -8, GOLD), (1.74, 5.34, -20, "ff8a5a")):
        key((x, -0.66, z), (0, r, 0), 1.0, c)
    chain(((-1.5, -0.55, 2.3), (-0.8, -1.5, 1.75), (0, -1.72, 1.55), (0.8, -1.5, 1.75), (1.5, -0.55, 2.3)))
    chain(((-1.4, -0.6, 0.75), (-0.7, -1.5, 1.0), (0, -1.68, 1.1), (0.7, -1.5, 1.0), (1.4, -0.6, 0.75)))
    for x, y, z, r, c in ((-1.02, -1.5, 1.62, 12, GOLD), (-0.35, -1.85, 1.28, 5, "e2763a"), (0.35, -1.85, 1.28, -5, GOLD), (1.02, -1.5, 1.62, -12, "58b0d8"),
                          (-0.72, -1.72, 0.66, 8, "58b0d8"), (0.0, -1.95, 0.68, 0, "c070f0"), (0.72, -1.72, 0.66, -8, GOLD)):
        padlock((x, y, z), 0.72, c, (0, r, 0))
    for x in (-2.35, 2.35):
        strokes((x * 0.98, -1.4, 3.45), (60, 90, 120), 0.22, 0.5)
    return view((-0.12, 0, 3.0), 67)


def card_4():
    """Zittibombo in Punta di Piedi: l'allarme suona solo per fargli compagnia."""
    stanza("7a2f5c", "c04a5e", ("8c3a68", "d2606c"), lamp=-0.8)
    lathe("campana", [(0, -0.5), (0.5, -0.48), (1.0, -0.2), (1.15, 0.1), (1.22, 0.12), (1.22, 0.2), (0, 0.2)], flat("e8323a", coat=0.8), (-1.25, 2.1, 5.35), (90, 0, 0))
    ball("bullone", (-1.25, 1.55, 5.35), 0.18, gold())
    strokes((-1.25, 1.4, 5.35), range(0, 360, 30), 1.42, 1.85, "ffe27a")
    box("battente", (0.16, 0.14, 0.9), flat(STEEL, coat=0.6), (-1.25, 1.8, 3.95), bevel=0.04)
    yield
    with posed((0.3, -0.3, 1.0), (0, -7, 0)):
        monster((0, 0, 0), 4.15, 2.2, "torre", "notte", coat="strisce", spots="turchese", belly=None, eyes=((-0.36, 0.28, 0.4), (0.36, 0.28, 0.4)), open_=0.92,
                look=(-0.5, -1, 0.25), iris="ffd23a", pupil=0.3, mouth="o", mouth_v=-0.46, head=("orecchie",), legs=False, tail=True,
                hands=((-1, (-0.16, -1.6, 2.55), "punta", 0.5), (1, (1.9, -1.0, 2.1), "aperta", 0.45)))
    # in punta di piedi, con le pantofole che attutiscono
    skin = flat("4a62cc")
    for x, y, z, a in ((0.75, -0.5, 0.0, 0), (-0.55, -1.0, 0.45, -14)):
        tube("gamba", [(x * 0.75 + 0.1, -0.2, 1.75, 0.34), (x, y + 0.15, z + 0.7, 0.2), (x, y, z + 0.42, 0.19)], skin)
        t = empty((x, y, z), (0, a, 0), 1.0)
        ball("pantofola", (0, -0.12, 0.3), (0.34, 0.4, 0.34), flat("ffb0cc")).parent = t
        ball("punta", (0, -0.38, 0.14), (0.3, 0.3, 0.17), flat("ffb0cc")).parent = t
        for s in (-1, 1):
            tube("orecchia", [(s * 0.13, -0.35, 0.5, 0.08), (s * 0.19, -0.33, 0.78, 0.1), (s * 0.24, -0.3, 1.0, 0.04)], flat(WHITE)).parent = t
            ball("occhio", (s * 0.11, -0.66, 0.24), 0.04, flat(INK)).parent = t
        ball("naso", (0, -0.69, 0.16), 0.05, flat(RED)).parent = t
    return view((0.25, 0, 3.1), 70)


def card_5():
    """Fantorchio dell'Uscita Sbagliata: tre anni di tunnel, ed eccolo nella teca accanto."""
    stanza(lamp=0.2)
    # la teca di prima, vuota, col buco da cui è partito
    glass_case((-2.75, 1.5, 0.15), 1.7, 1.3, 2.6, 0.05)
    lathe("buco", [(0, 0), (0.5, 0), (0.5, 0.05), (0, 0.05)], flat(INK), (-2.75, 1.3, 0.32))
    for x, y, r in ((-3.2, 1.1, 0.2), (-2.3, 1.05, 0.24), (-2.75, 0.95, 0.17)):
        ball("terra", (x, y, 0.38), (r * 1.3, r, r), flat("8a5434"))
    glass_case((0.15, -0.1, 0.15), 4.3, 3.0, 5.9)
    yield
    rng = random.Random(3)
    dirt = [flat(c) for c in ("8a5434", "a5683e", "6e4028")]
    for i in range(30):
        a = i * math.tau / 30
        r = rng.uniform(0.22, 0.42)
        ball("terra", (0.15 + math.cos(a) * rng.uniform(1.25, 1.65), -0.1 + math.sin(a) * rng.uniform(0.85, 1.15), 0.3 + r * 0.5), (r * 1.2, r, r * 0.85), dirt[i % 3], (0, rng.uniform(-30, 30), 0))
    with posed((0.1, 0, 0.1)):
        monster((0, 0, -1.0), 5.0, 2.7, "fagiolo", "lime", spots="turchese", eyes=((-0.34, 0.16, 0.42), (0.34, 0.16, 0.42)), open_=0.98, iris="8a4ad0", pupil=0.3,
                mouth="grande", mouth_w=0.6, mouth_h=0.3, mouth_v=-0.42, legs=False, hands=((1, (1.5, -0.95, 3.4), "presa", 0.52), (-1, (-1.55, -0.95, 3.5), "aperta", 0.52)))
        # elmetto con la lampada
        lathe("elmetto", [(1.18, 0), (1.3, 0), (1.3, 0.1), (1.05, 0.14), (0.9, 0.58), (0.5, 0.86), (0, 0.94)], flat("ff9a2e", coat=0.8), (0, -0.02, 3.42), (-10, 0, 0))
        lathe("lampada", [(0, -0.16), (0.3, -0.16), (0.34, 0.16), (0, 0.16)], flat(STEEL, coat=0.6), (0, -1.08, 3.88), (90, 0, 0))
        ball("luce", (0, -1.26, 3.88), (0.25, 0.08, 0.25), flat("fff6b0", glow=1))
    # il piccone
    t = empty((1.68, -1.15, 3.4), (0, 16, 0), 1.0)
    tube("manico", [(0, 0, -1.1, 0.09), (0, 0, 1.15, 0.08)], flat("b0703c", coat=0.3), per=2).parent = t
    tube("piccone", [(-0.85, 0, 0.75, 0.03), (-0.4, 0, 1.08, 0.12), (0, 0, 1.18, 0.16), (0.4, 0, 1.08, 0.12), (0.8, 0, 0.75, 0.03)], flat(STEEL, coat=0.8)).parent = t
    shine((-1.65, -1.75, 4.9), 0.8)
    return view((-0.05, 0, 3.15), 65)


k.draw_cards("UNI", globals())
