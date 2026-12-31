"""PROTOTIPO (#228): i Mostri del Condominio nel loro condominio. Illustrazioni intere, già pronte.

blender -b --factory-startup -P scenes.py -- <porta|scale|ascensore> <3d|disegno> <cartella> [scala]

Per ogni scena escono due immagini con la stessa inquadratura: `_full` (tutto) e `_cut` (solo la
creatura), che nella carta va sopra la cornice così le braccia ne escono.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
import kit  # noqa: E402
from creatures import teeth  # noqa: E402
from kit import V, ball, body, box, empty, eye, feathers, flat, fur, lathe, lids, mix, on_skin, rgb, skin, smile, step, tube  # noqa: E402

INK = "241c2b"
# 940 per la cornice Scrigno, 1200 per le impaginazioni alte
HEIGHT = 940


def wall(y=0.0, low="7fa38c", high="f3dfb8", gap=None):
    """Muro del pianerottolo: zoccolo a smalto verde, righina, intonaco. gap = (x0, x1, altezza)."""
    def slab(x0, x1, z0, z1, c, thick=0.2):
        box("muro", (x1 - x0, thick, z1 - z0), flat(c, 0.7), ((x0 + x1) / 2, y + 0.1, (z0 + z1) / 2), bevel=0.004)
    for x0, x1 in [(-6, 6)] if gap is None else [(-6, gap[0]), (gap[1], 6)]:
        slab(x0, x1, 0, 1.7, low)
        box("riga", (x1 - x0, 0.06, 0.07), flat("b5583c", 0.5), ((x0 + x1) / 2, y - 0.01, 1.72), bevel=0.01)
        box("zoccolo", (x1 - x0, 0.08, 0.22), flat("8f8478", 0.4), ((x0 + x1) / 2, y - 0.02, 0.11), bevel=0.015)
    # l'intonaco è un pezzo solo, così il disegno non ha righe di giunta
    edge = [(-6, 1.7), (-6, 8), (6, 8), (6, 1.7)]
    if gap:
        edge += [(gap[1], 1.7), (gap[1], gap[2]), (gap[0], gap[2]), (gap[0], 1.7)]
    me = bpy.data.meshes.new("intonaco")
    me.from_pydata([(x, y, z) for x, z in edge], [], [range(len(edge))])
    kit.link("intonaco", me, flat(high, 0.7))


def floor(y0=-8.8, y1=0.0, a="d9b48a", b="b98d66", size=0.8):
    for i in range(-7, 8):
        for j in range(int((y1 - y0) / size) + 1):
            box("mattonella", (size - 0.02, size - 0.02, 0.1), flat(a if (i + j) % 2 else b, 0.25, coat=0.3),
                (i * size, y1 - (j + 0.5) * size, -0.05), bevel=0.012)


def tufts(o, count, length, comb, color, seed=1, width=0.075):
    """Per il disegno: ciuffi a foglia al posto del pelo."""
    import bisect
    rng = random.Random(seed)
    mesh = o.data
    mesh.calc_loop_triangles()
    acc, total = [], 0.0
    for t in mesh.loop_triangles:
        total += t.area
        acc.append(total)
    rows = []
    for _ in range(count):
        t = mesh.loop_triangles[bisect.bisect(acc, rng.random() * total) % len(acc)]
        p, n = mesh.vertices[t.vertices[0]].co.copy(), t.normal.copy()
        size = length(p)
        if size < 0.05:
            continue
        c = color(p, n) * rng.choice((0.8, 1.0, 1.15))
        rows.append((p + n * 0.01, V(comb(p, n)) + n * 0.35, n, size * rng.uniform(0.7, 1.0), width, lambda q, c=c: c))
    feathers("ciuffi", rows, skin("ciuffi"), sharp=True)


# ---------------------------------------------------------------- la porta del vicino

def porta():
    wall(gap=(-1.25, 1.2, 4.15))
    floor()
    # dentro casa: buio con una lampada accesa in fondo
    box("buio", (6, 0.1, 8), flat("2c1a3a", 0.9), (0, 3.2, 3), bevel=0.01)
    box("fianco", (0.1, 3, 8), flat("3d2350", 0.9), (-1.9, 1.7, 3), bevel=0.01)
    frame, wood, panel = flat("e9d3a6", 0.45, coat=0.3), flat("8c4a2b", 0.4, coat=0.4), flat("a85e36", 0.4, coat=0.4)
    for x in (-1.32, 1.27):
        box("stipite", (0.22, 0.32, 4.2), frame, (x, -0.04, 2.1), bevel=0.04)
    box("architrave", (2.85, 0.36, 0.26), frame, (-0.02, -0.05, 4.27), bevel=0.05)
    # l'anta si apre verso di noi, il cardine è a destra
    d = empty((1.15, -0.1, 0), (0, 0, 56))
    box("anta", (2.3, 0.13, 4.1), wood, (-1.15, 0, 2.07), parent=d, bevel=0.03)
    for x in (-1.72, -0.6):
        for z, h in ((0.85, 1.1), (3.2, 1.35)):
            box("specchio", (0.86, 0.06, h), panel, (x, -0.075, z), parent=d, bevel=0.045)
    brass = flat("f0b93a", 0.2, metal=0.8, coat=0.8)
    box("targa", (0.62, 0.05, 0.24), brass, (-1.15, -0.1, 2.3), parent=d, bevel=0.02)
    for z in (2.33, 2.26):
        box("scritta", (0.4, 0.02, 0.028), flat(INK), (-1.15, -0.13, z), parent=d, bevel=0.005)
    lathe("spioncino", [(0, 0), (0.09, 0), (0.07, 0.06), (0, 0.05)], brass, (-1.15, -0.07, 2.72), (90, 0, 0), parent=d)
    lathe("pomello", [(0, 0), (0.06, 0), (0.05, 0.1), (0.14, 0.16), (0.12, 0.26), (0, 0.28)], brass, (-2.08, -0.07, 1.9), (90, 0, 0), parent=d)
    # zerbino, campanello, bolletta attaccata col nastro
    box("zerbino", (2.3, 1.0, 0.1), flat("c98a3c", 0.95), (-0.5, -1.3, 0.05), (0, 0, -5), bevel=0.03)
    box("bordo", (2.0, 0.75, 0.06), flat("8f5a24", 0.95), (-0.5, -1.3, 0.09), (0, 0, -5), bevel=0.02)
    box("placchetta", (0.26, 0.06, 0.38), flat("f8f1e2", 0.4, coat=0.4), (-1.78, -0.03, 2.35), bevel=0.03)
    ball("tasto", (-1.78, -0.08, 2.35), (0.07, 0.05, 0.07), flat("e2382e", 0.3, coat=0.6))
    yield
    # il vicino: una palla di pelo coi bigodini che controlla chi passa
    lids("3f8f86")
    pelo, chiaro = rgb("4fb3a4"), rgb("c4f0dc")
    m = skin("vicino", rough=0.7)
    h = V((-0.42, -0.62, 2.35))
    edge = lambda z: V((1.15 - 2.36 * math.cos(math.radians(56)), -0.1 - 2.36 * math.sin(math.radians(56)), z))  # noqa: E731
    e = edge(0)
    front = V((math.sin(math.radians(56)), -math.cos(math.radians(56)), 0))
    b = body("vicino", [(h, (0.86, 0.72, 0.82)), (h + V((-0.05, -0.55, -0.24)), (0.44, 0.34, 0.27)), ((-0.35, 0.25, 1.0), (0.85, 0.75, 1.1))],
             [], lambda p, n: mix(pelo, chiaro, step(-1.0, -1.25, p.y)), m, voxel=0.035)

    def length(p):
        q = p - h
        if (p - V((1.15, -0.1, p.z))).dot(front) > -0.5:
            return 0  # vicino all'anta il pelo la bucherebbe
        if q.y < -0.42 and q.z < 0.08:
            return 0.1
        if q.y < -0.3 and abs(q.x) < 0.72 and q.z < 0.62:
            return 0.08
        return 0.42

    def comb(p, n):
        q = p - h
        return V((q.x * 0.9, -0.1, -0.8 if q.z < 0.5 else -0.35))

    def color(p, n):
        return mix(mix(pelo * 0.6, pelo * 1.1, step(1.0, 3.0, p.z)), chiaro, step(-1.0, -1.2, p.y))
    if kit.DRAWN:
        tufts(b, 620, lambda p: length(p) * 1.7 if length(p) > 0.2 else 0, comb, color, width=0.12)
    else:
        fur(b, 30000, length, comb, color, skin("pelo", ao=0.0, sss=0.0), radius=0.013)
    eye(h + V((-0.35, -0.55, 0.3)), 0.3, (0.18, -1, -0.04), m, 0.78, 10, "c9761f")
    eye(h + V((0.3, -0.58, 0.28)), 0.27, (0.06, -1, -0.04), m, 0.42, -8, "c9761f")
    ball("naso", h + V((-0.05, -0.92, -0.08)), (0.19, 0.13, 0.13), flat("2a1f2e", 0.18, coat=1.0))
    smile(b, [(h.x - 0.36, -4, h.z - 0.34), (h.x - 0.18, -4, h.z - 0.28), (h.x + 0.02, -4, h.z - 0.33), (h.x + 0.2, -4, h.z - 0.28)], 0.028, flat(INK), 0.06)
    for x, y, z, a in ((0, -0.15, 0.88, 0), (-0.52, -0.1, 0.68, -34), (0.5, -0.1, 0.7, 32)):
        r = empty(h + V((x, y, z)), (0, 90 + a, 0), 0.95)
        lathe("bigodino", [(0.15, -0.33), (0.25, -0.33), (0.21, -0.24), (0.21, 0.24), (0.25, 0.33), (0.15, 0.33), (0.15, -0.33)], flat("f0578f", 0.35, coat=0.4), parent=r)
        for k in range(5):
            o = tube("ciocca", [(0.215 * math.cos(q * math.tau / 12), 0.215 * math.sin(q * math.tau / 12), -0.14 + k * 0.07, 0.055) for q in range(13)],
                     flat("d8f3e4" if k % 2 else "8fd6c4", 0.45), per=3, seg=10)
            o.parent = r
    # le dita sull'orlo dell'anta e sullo stipite
    claw = flat("ffe9b8", 0.25, coat=0.6)
    along = V((math.cos(math.radians(56)), math.sin(math.radians(56)), 0))
    for k in range(4):
        z = 1.55 - k * 0.21
        p = V((e.x, e.y, z))
        pts = [(*(p - front * 0.25 + along * 0.4), 0.1), (*(p - front * 0.2 - along * 0.06), 0.11), (*(p + front * 0.12 - along * 0.03), 0.11), (*(p + front * 0.17 + along * 0.3), 0.1)]
        o = tube("dito", pts, m)
        kit.paint(o.data, lambda p, n: pelo * 1.05)
        q = p + front * 0.19 + along * 0.33
        tube("unghia", [(*q, 0.07), (*(q + along * 0.1 + front * 0.02), 0.055), (*(q + along * 0.2), 0.008)], claw)
    for k in range(4):
        z = 1.75 - k * 0.2
        o = tube("dito", [(-1.0, -0.15, z, 0.1), (-1.18, -0.3, z, 0.11), (-1.42, -0.29, z - 0.02, 0.1)], m)
        kit.paint(o.data, lambda p, n: pelo * 1.05)
        tube("unghia", [(-1.44, -0.31, z - 0.02, 0.07), (-1.54, -0.31, z - 0.03, 0.05), (-1.64, -0.28, z - 0.04, 0.008)], claw)
    return dict(eye_at=(-1.1, -9.5, 2.7), target=(-0.3, 0, 2.1), lens=50,
                lights=[("AREA", (-4.5, -6, 6.5), 520, "fff0d8", 2.5), ("AREA", (5, -6, 2.5), 160, "b5ccff", 4), ("AREA", (-0.4, 2.4, 3.6), 130, "ffb45a", 1)],
                sun=(0.42, 0.75, -0.6))


# ---------------------------------------------------------------- il corrimano delle scale

def scale():
    wall(1.75, low="6f8fb0", high="f2e2c0")
    floor(-8.8, 1.75, "e6d2b5", "9a5f4d")
    marble, riser = flat("f1ece2", 0.2, coat=0.5), flat("b9a58c", 0.5)
    for i in range(12):
        x, z = -1.7 + i * 0.52, (i + 1) * 0.3
        box("alzata", (0.5, 1.7, z), riser, (x + 0.02, 0.9, z / 2), bevel=0.01)
        box("pedata", (0.62, 1.8, 0.08), marble, (x, 0.88, z), bevel=0.03)
        for s in (0,):
            tube("ferro", [(x, 0.02, z, 0.035), (x, 0.02, z + 1.15, 0.035)], flat("3a3448", 0.35, metal=0.6))
            ball("nodo", (x, 0.02, z + 0.62), (0.075, 0.075, 0.1), flat("e8b23c", 0.25, metal=0.6))
    slope = 0.3 / 0.52
    rail = lambda x: V((x, 0.02, (x + 1.7) * slope + 1.48))  # noqa: E731
    tube("corrimano", [(*rail(-2.0), 0.1), (*rail(1), 0.1), (*rail(4.4), 0.1)], flat("9a4a26", 0.25, coat=0.8))
    lathe("colonnina", [(0, 0), (0.2, 0), (0.2, 0.3), (0.12, 0.36), (0.12, 1.2), (0.2, 1.28), (0.2, 1.38), (0, 1.38)], flat("9a4a26", 0.3, coat=0.6), (-2.05, 0.02, 0))
    ball("pomo", (-2.05, 0.02, 1.55), 0.22, flat("f0b93a", 0.18, metal=0.8, coat=0.8))
    # finestra della tromba delle scale e lampada
    box("telaio", (1.5, 0.14, 1.7), flat("fff8ea", 0.5), (-1.35, 1.72, 4.1), bevel=0.04)
    for x in (-1.7, -1.0):
        box("vetro", (0.58, 0.06, 1.45), flat("9fd8ff", 0.1, glow=0.9), (x, 1.63, 4.1), bevel=0.02)
    yield
    # il mostro lungo lungo che scende a cavalcioni del corrimano e saluta
    lids("f2609c")
    top, low, belly = rgb("f4589a"), rgb("a3246c"), rgb("ffd9a8")
    m = skin("lungo", "noise", 10, 0.25, rough=0.35, sss=0.2, coat=0.5)
    up = V((0, 0, 0.36))
    h = V((-0.72, -0.55, 2.95))
    path = [(*(rail(4.2) + up), 0.12), (*(rail(3.4) + up), 0.25), (*(rail(2.5) + up * 1.1), 0.36), (*(rail(1.5) + up * 1.25), 0.44),
            (*(rail(0.6) + up * 1.2 + V((0, -0.1, 0))), 0.46), (-0.2, -0.25, 2.55, 0.42), (-0.6, -0.45, 2.85, 0.4)]
    hand = V((-2.0, -0.75, 3.75))
    balls = [(h, (0.66, 0.6, 0.6)), (h + V((-0.05, -0.42, -0.12)), (0.56, 0.42, 0.36)), (hand, (0.25, 0.17, 0.27))]
    tubes = [path, [(-0.35, -0.4, 2.35, 0.2), (-1.1, -0.65, 2.25, 0.16), (-1.72, -0.75, 2.75, 0.14), (*hand, 0.17)]]
    for k, a in enumerate((-48, -18, 12, 42)):
        d = V((math.sin(math.radians(a)), -0.05, math.cos(math.radians(a))))
        tubes.append([(*(hand + d * 0.1), 0.11), (*(hand + d * 0.35), 0.1), (*(hand + d * 0.52), 0.1)])
    tubes.append([(*hand, 0.1), (*(hand + V((0.3, -0.05, -0.02))), 0.1), (*(hand + V((0.42, -0.05, 0.1))), 0.09)])
    # l'altra mano stringe il corrimano, le zampette penzolano
    tubes.append([(0.3, -0.35, 2.6, 0.2), (0.25, -0.75, 2.25, 0.15), (0.0, -0.5, 2.2, 0.14), (-0.05, -0.1, 2.5, 0.13)])
    for x in (1.3, 2.3):
        r = rail(x)
        tubes.append([(x, -0.3, r.z + 0.35, 0.22), (x - 0.12, -0.55, r.z - 0.1, 0.16), (x - 0.35, -0.6, r.z - 0.35, 0.17)])

    def color(p, n):
        c = mix(low, top, step(-0.5, 0.6, n.z))
        along = p.x * 0.88 + p.z * 0.5
        if p.x > -0.25 and p.y < 0.6:
            c = mix(c, rgb("7a3fd0"), step(0.25, 0.4, math.sin(along * 7.5)) * step(-0.35, -0.1, n.z + 0.3))
        return mix(c, belly, step(0.15, -0.35, n.z) * step(-0.3, 0.1, p.x) * 0.9)
    mouth = h + V((-0.05, -0.74, -0.2))
    b = body("lungo", balls, tubes, color, m, voxel=0.028, soft=7, mouths=[(mouth, (0.4, 0.34, 0.19), (0, 0, 0))])
    teeth([(mouth + V((x, -0.06 + abs(x) * 0.45, 0.17 - abs(x) * 0.16)), mouth + V((x, -0.09 + abs(x) * 0.45, 0.03 - abs(x) * 0.1)), 0.06) for x in (-0.24, -0.08, 0.08, 0.24)])
    ball("lingua", mouth + V((0, 0.0, -0.13)), (0.22, 0.2, 0.08), flat("ff7f96", 0.3, coat=0.6))
    eye(h + V((-0.28, -0.4, 0.42)), 0.29, (-0.08, -1, 0.02), m, 0.95, 8, "2f8fd0", pupil=0.42)
    eye(h + V((0.27, -0.42, 0.42)), 0.31, (-0.02, -1, 0.02), m, 0.95, -8, "2f8fd0", pupil=0.42)
    for s in (1, -1):
        ball("narice", h + V((s * 0.12 - 0.05, -0.83, 0.07)), (0.04, 0.03, 0.03), flat("6a1440"))
        o = tube("orecchio", [(*(h + V((s * 0.5, 0.05, 0.25))), 0.17), (*(h + V((s * 0.85, 0.05, 0.5))), 0.16), (*(h + V((s * 1.05, 0.0, 0.32))), 0.05)], m, squash=0.45)
        kit.paint(o.data, lambda p, n: mix(top, belly, step(0.0, 0.6, -n.y) * 0.7))
    # posta che vola via dalla cassetta che porta in testa
    t = empty(h + V((0.0, 0.0, 0.62)), (-4, -10, -6), 1.05)
    red = flat("e23b32", 0.28, coat=0.8)
    box("cassetta", (0.72, 0.6, 0.4), red, (0, 0, 0.18), parent=t)
    lathe("tetto", [(0, -0.3), (0.36, -0.3), (0.36, 0.3), (0, 0.3)], red, (0, 0, 0.38), (90, 0, 0), parent=t)
    box("fessura", (0.46, 0.05, 0.08), flat(INK), (0, -0.3, 0.42), parent=t, bevel=0.02)
    for x, y, z, a, q in ((0.95, -0.3, 1.25, 25, 10), (1.6, -0.2, 1.62, -20, 30), (0.45, -0.4, 1.5, -12, -25)):
        c = empty(h + V((x, y, z)), (15, a, q))
        box("lettera", (0.46, 0.03, 0.3), flat("fffaf0", 0.6), parent=c, bevel=0.01)
        box("bollo", (0.08, 0.035, 0.09), flat("e2483c", 0.6), (0.15, -0.004, 0.07), parent=c, bevel=0.005)
    return dict(eye_at=(-1.6, -9.5, 3.3), target=(-0.3, 0, 2.75), lens=48,
                lights=[("AREA", (-4.5, -6, 7), 560, "fff3dc", 2.5), ("AREA", (5, -5, 3), 170, "9fc4ff", 4), ("AREA", (3.5, 1.0, 7.5), 70, "8fd0ff", 1.2)],
                sun=(0.5, 0.65, -0.8))


# ---------------------------------------------------------------- l'ascensore

def ascensore():
    wall(0.0, low="a8475a", high="f0c98a", gap=(-1.5, 1.5, 4.3))
    floor(-8.8, 0.0, "f0dcc0", "7c5a72")
    steel, dark = flat("c4cad8", 0.25, metal=0.8, coat=0.5), flat("5f6680", 0.35, metal=0.6)
    for x in (-1.58, 1.58):
        box("montante", (0.24, 0.34, 4.4), steel, (x, -0.05, 2.2), bevel=0.04)
    box("traversa", (3.4, 0.4, 0.62), steel, (0, -0.07, 4.6), bevel=0.05)
    # i piani, tutti accesi insieme
    box("quadrante", (1.7, 0.1, 0.34), flat("1d1a2a", 0.3), (0, -0.27, 4.6), bevel=0.04)
    for k in range(6):
        ball("piano", (-0.65 + k * 0.26, -0.33, 4.6), (0.085, 0.05, 0.085), flat("ff5a2e" if k % 2 else "ffd23a", 0.3, glow=2.5))
    # cabina illuminata
    warm = flat("ffd98a", 0.6)
    box("fondo", (3.2, 0.1, 6), warm, (0, 2.3, 2.9), bevel=0.01)
    for x in (-1.55, 1.55):
        box("fianco", (0.1, 2.2, 4.6), flat("e0a65a", 0.6), (x, 1.25, 2.2), bevel=0.01)
    box("pavimento", (3.2, 2.3, 0.1), flat("8a5a4a", 0.6), (0, 1.15, 0.0), bevel=0.01)
    # le porte piegate in fuori
    for s in (1, -1):
        rows = []
        for i in range(12):
            z = 4.2 * i / 11
            bend = math.exp(-((z - 2.5) / 0.95) ** 2)
            rows.append([(s * (1.45 - w * 0.62 + bend * 0.1), -0.12 - w * (0.1 + bend * 0.75), z) for w in (0, 0.33, 0.66, 1.0)])
        me = bpy.data.meshes.new("porta")
        me.from_pydata([p for r in rows for p in r], [], [(i * 4 + j, i * 4 + j + 1, i * 4 + j + 5, i * 4 + j + 4) for i in range(11) for j in range(3)])
        o = kit.link("porta", me, steel)
        o.modifiers.new("s", "SOLIDIFY").thickness = 0.1
        o.modifiers.new("b", "BEVEL").width = 0.02
    # pulsantiera divelta con le scintille
    c = empty((2.12, -0.06, 2.45), (0, 24, 0))
    box("pulsantiera", (0.42, 0.1, 0.8), dark, parent=c, bevel=0.03)
    for z in (0.18, -0.12):
        lathe("tasto", [(0, 0), (0.11, 0), (0.1, 0.06), (0, 0.07)], flat("ff4a2e", 0.3, glow=2.0), (0, -0.05, z), (90, 0, 0), parent=c)
    yield
    # la bestia che non ci sta: testone, tre occhi, tentacoli ovunque
    lids("8a4fe0")
    top, low, sucker = rgb("8f55ee"), rgb("3a1a8c"), rgb("ffb0c8")
    m = skin("piovra", "noise", 8, 0.3, rough=0.25, sss=0.15, coat=0.7)
    h = V((0, -0.35, 2.75))
    arms = [
        [(-0.7, -0.4, 1.6, 0.42), (-1.6, -1.0, 1.7, 0.33), (-2.35, -1.2, 2.5, 0.25), (-2.2, -1.2, 3.4, 0.18), (-1.6, -1.25, 3.55, 0.11), (-1.5, -1.3, 3.15, 0.05)],
        [(0.7, -0.4, 1.6, 0.42), (1.6, -1.1, 1.45, 0.33), (2.3, -1.4, 2.0, 0.25), (2.45, -1.4, 2.85, 0.18), (2.0, -1.45, 3.25, 0.12), (1.65, -1.5, 2.95, 0.05)],
        [(-0.6, -0.5, 1.2, 0.42), (-1.2, -1.5, 0.75, 0.34), (-2.0, -2.3, 0.45, 0.25), (-2.5, -2.4, 0.95, 0.16), (-2.2, -2.4, 1.35, 0.06)],
        [(0.5, -0.5, 1.2, 0.42), (1.0, -1.6, 0.7, 0.35), (0.7, -2.5, 0.35, 0.27), (-0.1, -2.7, 0.3, 0.19), (-0.4, -2.5, 0.6, 0.07)],
        [(0.75, -0.3, 1.1, 0.4), (1.7, -1.3, 0.6, 0.32), (2.5, -1.9, 0.4, 0.23), (2.9, -1.8, 0.85, 0.12)],
    ]
    balls = [(h, (1.22, 0.95, 1.08)), (h + V((0, -0.25, -0.6)), (1.05, 0.8, 0.6)), ((0, -0.1, 1.5), (0.95, 0.8, 0.8))]

    def color(p, n):
        from mathutils import noise
        c = mix(low, top, step(-0.6, 0.6, n.z * 0.6 + (p.z - 1.8) * 0.25))
        return mix(c, rgb("ff5fae"), step(0.24, 0.32, noise.noise(p * 2.3)) * 0.55)
    mouth = h + V((0, -0.92, -0.55))
    b = body("piovra", balls, arms, color, m, voxel=0.034, soft=6, mouths=[(mouth, (0.72, 0.5, 0.33), (0, 0, 0))])
    teeth([(mouth + V((x, 0.02 + abs(x) * 0.28, 0.3 - x * x * 0.32)), mouth + V((x, -0.03 + abs(x) * 0.28, 0.3 - x * x * 0.32 - (0.3 if k % 2 else 0.2))), 0.09) for k, x in enumerate((-0.52, -0.32, -0.11, 0.11, 0.32, 0.52))])
    teeth([(mouth + V((x, 0.02 + abs(x) * 0.28, -0.29 + x * x * 0.32)), mouth + V((x, -0.03 + abs(x) * 0.28, -0.08 + x * x * 0.32)), 0.08) for x in (-0.42, -0.2, 0.2, 0.42)])
    ball("lingua", mouth + V((0, 0.05, -0.2)), (0.38, 0.34, 0.13), flat("ff6f8f", 0.3, coat=0.7))
    eye(h + V((0, -0.78, 0.52)), 0.42, (0, -1, -0.08), m, 0.66, 0, "ffb51a", pupil=0.36)
    eye(h + V((-0.72, -0.62, 0.28)), 0.28, (-0.12, -1, -0.05), m, 0.5, 26, "ffb51a", pupil=0.36)
    eye(h + V((0.72, -0.62, 0.28)), 0.28, (0.12, -1, -0.05), m, 0.5, -26, "ffb51a", pupil=0.36)
    cup = flat("ffb0c8", 0.35, sss=0.2, coat=0.4)
    for pts in arms:
        line = kit.curve(pts, 9)
        for i in range(12, len(line) - 4, 3):
            p, r = V(line[i][:3]), line[i][3]
            t = (V(line[i + 1][:3]) - V(line[i - 1][:3])).normalized()
            view = (V((0.1, -10, 2.0)) - p).normalized()
            view = (view - t * view.dot(t)).normalized()
            side = t.cross(view)
            q = V((view * 0.9 + side * 0.45)).normalized()
            e = q.to_track_quat("Z", "Y").to_euler()
            lathe("ventosa", [(0, 0), (r * 0.42, 0), (r * 0.4, r * 0.16), (r * 0.2, r * 0.05), (0, r * 0.03)], cup, p + q * r * 0.93, [math.degrees(a) for a in e], seg=20)
    # antenne TV come corna
    metal, gold = flat("8f98ad", 0.25, metal=0.8), flat("ffc94a", 0.22, metal=0.6, coat=0.6)
    for s in (1, -1):
        a, d = h + V((s * 0.55, -0.15, 0.88)), V((s * 0.55, -0.35, 1)).normalized()
        tube("asta", [(*a, 0.07), (*(a + d * 0.5), 0.06), (*(a + d * 1.05), 0.05)], metal)
        for t, w in ((0.42, 0.34), (0.68, 0.26), (0.92, 0.18)):
            p, side = a + d * t, V((d.z, 0, -d.x)).normalized()
            tube("rebbio", [(*(p - side * w), 0.04), (*p, 0.04), (*(p + side * w), 0.04)], metal)
            for q in (-1, 1):
                ball("pomo", p + side * w * q, 0.065, gold)
    # la cornetta del citofono rotto, stretta in un tentacolo
    blk = flat("26232e", 0.25, coat=0.8)
    c = empty((-1.75, -1.5, 3.35), (0, 24, 0), 0.85)
    tube("cornetta", [(0, 0, -0.6, 0.1), (0, 0.1, 0, 0.1), (0, 0, 0.6, 0.1)], blk).parent = c
    for z in (-0.62, 0.62):
        lathe("padiglione", [(0, 0), (0.22, 0), (0.24, 0.12), (0.14, 0.24), (0, 0.24)], blk, (0, 0, z), (90, 0, 0), parent=c)
    tube("filo", [(-1.98 + 0.07 * math.cos(q * 0.95), -1.5 + 0.05 * math.sin(q * 0.95), 2.75 - q * 0.012, 0.025) for q in range(70)], blk, per=3, seg=8)
    bolt = flat("fff04a", 0.4, glow=3)
    rng = random.Random(3)
    for a in (150, 95, 40, 200, -20):
        d = V((math.cos(math.radians(a)), -0.1, math.sin(math.radians(a))))
        o = V((2.1, -0.3, 2.5))
        tube("scintilla", [(*(o + d * 0.3), 0.07), (*(o + d * 0.5 + V((rng.uniform(-0.08, 0.08), 0, 0.09))), 0.08), (*(o + d * 0.95), 0.01)], bolt, per=1, seg=6)
    return dict(eye_at=(0.25, -9.0, 1.5), target=(0, 0, 2.55), lens=40,
                lights=[("AREA", (-4.5, -6, 6.5), 520, "fff0dc", 2.2), ("AREA", (5, -5, 1.5), 200, "8fb4ff", 4), ("AREA", (0, 1.6, 4.2), 380, "ffc24a", 1.6), ("POINT", (2.2, -0.9, 2.6), 25, "ffe04a", 0.2)],
                sun=(0.5, 0.7, -0.7))


ALL = {"porta": porta, "scale": scale, "ascensore": ascensore}


def ink(creature):
    """Linee a inchiostro: contorno grosso della creatura, tratto più fine per la scena."""
    s, v = bpy.context.scene, bpy.context.view_layer
    s.render.use_freestyle = v.use_freestyle = True
    f = v.freestyle_settings
    f.crease_angle = math.radians(125)
    while f.linesets:
        f.linesets.remove(f.linesets[0])
    col = bpy.data.collections.new("creatura")
    s.collection.children.link(col)
    for o in creature:
        col.objects.link(o)
    k = s.render.resolution_x / 1024
    for name, width, inside in (("creatura", 4.6, True), ("scena", 2.4, False)):
        ls = f.linesets.new(name)
        ls.select_silhouette = ls.select_border = ls.select_crease = True
        ls.select_by_collection = True
        ls.collection = col
        ls.collection_negation = "INCLUSIVE" if inside else "EXCLUSIVE"
        st = ls.linestyle or bpy.data.linestyles.new(name)
        ls.linestyle = st
        st.color, st.thickness = (0.035, 0.018, 0.05), width * k
        t = st.thickness_modifiers.new("punta", "ALONG_STROKE")
        t.mapping, t.value_min, t.value_max = "CURVE", 0.0, width * k
        c = t.curve.curves[0]
        c.points[0].location, c.points[1].location = (0, 0.35), (1, 0.2)
        c.points.new(0.45, 1.0)
        t.curve.update()
        g = st.geometry_modifiers.new("mano", "PERLIN_NOISE_1D")
        g.frequency, g.amplitude = 8, 1.6 * k
        st.use_chaining = True


def shoot(path, creature, eye_at, target, lens, lights, sun, scale_):
    s = bpy.context.scene
    d = bpy.data.cameras.new("CAM")
    d.lens, d.sensor_fit = lens, "HORIZONTAL"
    c = bpy.data.objects.new("CAM", d)
    s.collection.objects.link(c)
    c.location = eye_at
    c.rotation_euler = (V(target) - V(eye_at)).to_track_quat("-Z", "Y").to_euler()
    s.camera = c
    w = bpy.data.worlds.new("W")
    s.world = w
    w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    s.render.resolution_x, s.render.resolution_y = int(1024 * scale_), int(HEIGHT * scale_)
    s.view_settings.view_transform = "Standard"
    s.render.image_settings.file_format = "PNG"
    s.render.image_settings.color_mode = "RGBA"
    s.render.film_transparent = True
    if kit.DRAWN:
        s.render.engine = "BLENDER_EEVEE"
        s.eevee.taa_render_samples = 32
        bg.inputs[0].default_value = (1, 1, 1, 1)
        bg.inputs[1].default_value = 0.12
        k = bpy.data.lights.new("SOLE", "SUN")
        k.energy, k.angle = 2.9, 0.02
        o = bpy.data.objects.new("SOLE", k)
        s.collection.objects.link(o)
        o.rotation_euler = V(sun).to_track_quat("-Z", "Y").to_euler()
        ink(creature)
    else:
        for kind, at, power, color, size in lights:
            kit.light(kind, at, target, power, color, size)
        bg.inputs[0].default_value = (0.8, 0.82, 1.0, 1)
        bg.inputs[1].default_value = 0.4
        kit.gpu()
        s.cycles.samples = int(96 * min(1, scale_ * 1.2))
        s.cycles.use_denoising = True
    s.render.filepath = path + "_full.png"
    bpy.ops.render.render(write_still=True)
    # stessa foto, solo la creatura: il resto fa da maschera
    for o in s.objects:
        if o.type == "MESH" and o not in creature:
            o.is_holdout = True
    if kit.DRAWN:
        bpy.context.view_layer.freestyle_settings.linesets["scena"].show_render = False
    s.render.filepath = path + "_cut.png"
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    name, look, folder = sys.argv[sys.argv.index("--") + 1:][:3]
    rest = sys.argv[sys.argv.index("--") + 4:]
    HEIGHT = int(rest[1]) if len(rest) > 1 else HEIGHT
    bpy.ops.wm.read_factory_settings(use_empty=True)
    kit.DRAWN = look == "disegno"
    if not kit.DRAWN:
        bpy.ops.preferences.addon_enable(module="cycles")
    build = ALL[name]()
    next(build)
    before = set(bpy.context.scene.objects)
    try:
        next(build)
    except StopIteration as end:
        shot = end.value
    shoot(os.path.join(os.path.abspath(folder), "%s_%s" % (name, look)), [o for o in bpy.context.scene.objects if o not in before and o.type != "EMPTY"],
          scale_=float(rest[0]) if rest else 1.0, **shot)
    print("FATTO", name, look)
