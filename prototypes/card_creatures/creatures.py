"""PROTOTIPO (#228): sei creature con sei corpi diversi, una per rarità, per il set base.

blender -b --factory-startup -P creatures.py -- <nome|tutte> <cartella> [lato] [campioni]
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
import kit  # noqa: E402
from kit import V, ball, body, box, empty, eye, feathers, flat, fur, lathe, lids, mix, on_skin, rgb, skin, smile, step, tube  # noqa: E402

INK = "241c2b"


def both(fn):
    return [fn(1), fn(-1)]


def teeth(rows, color="fff6dc"):
    for a, b, r in rows:
        a, b = V(a), V(b)
        m = (a + b) / 2
        tube("tooth", [(*a, r), (*m, r * 0.8), (*b, r * 0.12)], flat(color, 0.25, coat=0.6, sss=0.1), seg=14)


def spots(p, n, scale, cut):
    from mathutils import noise
    return step(cut, cut + 0.06, noise.noise(p * scale))


# ---------------------------------------------------------------- 1. Comune

def cane():
    """Cane-mocio coi bigodini: tutto pelo, un occhio solo che spunta davvero."""
    lids("4f8f83")
    pelo, chiaro = rgb("5fae9f"), rgb("c9ecd9")
    m = skin("cane", rough=0.7)
    b = body("cane", [((0, 0.75, 1.05), (0.95, 1.25, 0.8)), ((0, -0.5, 1.6), (0.86, 0.75, 0.78)),
                      ((0, -1.12, 1.32), (0.5, 0.42, 0.34))],
             [[(s * 0.55, y, 0.9, 0.3), (s * 0.58, y - 0.03, 0.4, 0.26), (s * 0.58, y - 0.14, 0.16, 0.3)]
              for s in (1, -1) for y in (-0.15, 1.5)]
             + [[(0, 1.8, 1.4, 0.22), (0.1, 2.2, 1.9, 0.2), (0.35, 2.1, 2.4, 0.14)]],
             lambda p, n: mix(pelo, chiaro, step(-0.9, -1.2, p.y)), m, voxel=0.04)

    def length(p):
        if p.y < -1.0 and p.z < 1.62:
            return 0.12
        if p.y < -0.85 and 1.45 < p.z < 2.0:
            return 0.1
        if p.y < -0.55 and p.z > 1.9 and abs(p.x) < 0.75:
            return 0.14
        return 0.62 if p.z > 0.55 else 0.35

    def comb(p, n):
        if p.y < -1.0 and p.z < 1.62:
            return n * 0.5 + V((p.x * 1.2, 0.2, -0.5))
        side = 1 if p.x > 0 else -1
        return V((n.x * 0.5 + side * 0.25, n.y * 0.35 + (-0.35 if p.y < -0.3 and p.z > 1.9 else 0.05), -0.9))

    def color(p, n):
        c = mix(pelo * 0.65, pelo * 1.1, step(0.2, 2.2, p.z))
        c = mix(c, chiaro, step(-0.85, -1.1, p.y) * step(1.7, 1.5, p.z))
        return mix(c, chiaro, step(0.35, 0.5, math.sin(p.x * 6 + p.y * 3)) * 0.5)
    hair = skin("pelo", rough=0.55, ao=0.0, sss=0.0)
    fur(b, 42000, length, comb, color, hair, radius=0.013)
    eye((0.36, -1.13, 1.86), 0.27, (0.12, -1, 0.02), m, 0.62, -6, "a8602c")
    eye((-0.34, -1.13, 1.88), 0.3, (-0.02, -1, 0.05), m, 0.86, 8, "a8602c")
    ball("naso", (0, -1.55, 1.5), (0.22, 0.15, 0.16), flat("2a1f2e", 0.18, coat=1.0))
    smile(b, [(-0.36, -3, 1.24), (-0.18, -3, 1.13), (0, -3, 1.22), (0.18, -3, 1.13), (0.36, -3, 1.26)], 0.03, flat(INK), 0.09)
    tube("lingua", [(0.16, -1.5, 1.14, 0.1), (0.18, -1.72, 1.02, 0.14), (0.2, -1.74, 0.74, 0.13)], flat("ef6f86", 0.3, coat=0.7, sss=0.2), squash=0.4)
    # i bigodini: rotoli rosa coi capelli avvolti
    for x, y, z, a in ((0, -0.62, 2.46, 0), (-0.5, -0.5, 2.3, -28), (0.5, -0.5, 2.3, 28), (0.02, -0.12, 2.5, 0), (-0.48, 0.0, 2.32, -25), (0.5, 0.0, 2.32, 25)):
        r = empty((x, y, z), (0, 90 + a, 0))
        lathe("bigodino", [(0.15, -0.33), (0.25, -0.33), (0.21, -0.24), (0.21, 0.24), (0.25, 0.33), (0.15, 0.33), (0.15, -0.33)], flat("f06a9a", 0.35, coat=0.4), parent=r)
        for k in range(5):
            t = -0.14 + k * 0.07
            o = tube("ciocca", [(0.215 * math.cos(q * math.tau / 12), 0.215 * math.sin(q * math.tau / 12), t, 0.055) for q in range(13)],
                     flat("d8f3e4" if k % 2 else "a5dcca", 0.45), per=3, seg=10)
            o.parent = r
        for t in (-0.27, 0.27):
            o = tube("spillo", [(0.28, 0, t, 0.02), (0.28, 0, 0, 0.02), (0.28, 0, -t, 0.02)], flat("fbe3ec", 0.3))
            o.parent = r
    return dict(eye_at=(-3.6, -7.6, 3.0), target=(0, 0.1, 1.35), lens=62, rim="fff4dc", rim_power=0.7)


# ---------------------------------------------------------------- 2. Non comune

def lumaca():
    """Lumaca brontolona: al posto del guscio ha un vaso di gerani rattoppato."""
    lids("e8b04a")
    su, giu, pancia = rgb("f0b545"), rgb("c9702c"), rgb("ffe9b0")
    m = skin("lumaca", "noise", 9, 0.25, rough=0.28, sss=0.25, coat=0.6)

    def color(p, n):
        c = mix(giu, su, step(0.0, 1.5, p.z))
        c = mix(c, giu * 0.8, spots(p, n, 3.2, 0.22) * 0.7)
        return mix(c, pancia, step(-0.25, -0.75, n.y * 0.7 + n.x * -0.2) * step(0.35, 0.6, p.z) * step(0.62, 0.35, abs(p.x + 1.0)))
    b = body("lumaca", [((-1.05, -0.75, 1.75), (0.66, 0.62, 0.6)), ((0.2, 0.25, 0.42), (1.15, 0.85, 0.42))],
             [[(2.3, 0.9, 0.12, 0.08), (1.4, 0.6, 0.22, 0.32), (0.3, 0.2, 0.28, 0.55), (-0.7, -0.45, 0.35, 0.56), (-1.05, -0.65, 0.9, 0.5), (-1.05, -0.75, 1.6, 0.48)],
              [(-1.0, -1.0, 0.95, 0.12), (-0.55, -1.35, 0.8, 0.12), (-0.75, -1.5, 1.05, 0.14)],
              [(-1.3, -1.0, 0.95, 0.12), (-1.75, -1.3, 0.75, 0.12), (-1.5, -1.5, 0.98, 0.14)],
              [(-0.85, -0.75, 2.1, 0.17), (-0.62, -0.9, 2.55, 0.13), (-0.55, -1.0, 2.8, 0.15)],
              [(-1.3, -0.75, 2.1, 0.17), (-1.55, -0.9, 2.45, 0.13), (-1.68, -1.0, 2.68, 0.15)]],
             color, m)
    eye((-0.52, -1.08, 2.98), 0.31, (-0.15, -1, -0.12), m, 0.3, -20, "3f7a3a")
    eye((-1.72, -1.08, 2.86), 0.29, (0.08, -1, -0.1), m, 0.22, 22, "3f7a3a")
    # broncio
    smile(b, [(-1.42, -4, 1.52), (-1.25, -4, 1.68), (-1.0, -4, 1.73), (-0.78, -4, 1.68), (-0.62, -4, 1.5)], 0.035, flat(INK))
    ball("guancia", (-1.52, -1.05, 1.78), (0.12, 0.09, 0.09), flat("f07f5a", 0.4, sss=0.2))
    ball("guancia", (-0.6, -1.1, 1.78), (0.12, 0.09, 0.09), flat("f07f5a", 0.4, sss=0.2))
    # il vaso
    clay = skin("coccio", "noise", 30, 0.35, rough=0.75, sss=0.0)
    p = empty((0.62, 0.42, 0.55), (-8, 14, 0), 1.12)
    v = lathe("vaso", [(0.0, 0.0), (0.72, 0.0), (1.0, 1.15), (1.16, 1.15), (1.2, 1.5), (1.02, 1.5), (0.98, 1.3), (0, 1.3)], clay, parent=p)
    kit.paint(v.data, lambda q, n: mix(rgb("a8482a"), rgb("e0713f"), step(0.0, 1.4, q.z) * 0.8 + 0.2 * math.sin(q.z * 9)))
    ball("terra", (0, 0, 1.32), (0.98, 0.98, 0.12), flat("4a2f25", 0.95)).parent = p
    # cerotto e crepa
    c = empty((-0.5, -0.76, 0.75), (-10, 0, -32), 1.0)
    c.parent = p
    box("cerotto", (0.62, 0.06, 0.2), flat("f7d3ae", 0.6), rot=(0, 28, 0), parent=c, bevel=0.03)
    box("garza", (0.2, 0.08, 0.17), flat("fdf0dd", 0.8), rot=(0, 28, 0), parent=c, bevel=0.03)
    crack = [(0.25, 1.08), (0.18, 0.9), (0.33, 0.74), (0.22, 0.55), (0.31, 0.4)]
    o = tube("crepa", [(x, -math.sqrt((0.72 + 0.2435 * z) ** 2 - x * x) + 0.005, z, 0.022) for x, z in crack], flat("5a2316", 0.9), per=2, seg=8)
    o.parent = p
    rng = random.Random(4)
    leaf = skin("foglia", "noise", 20, 0.3, rough=0.45, sss=0.15, coat=0.2)
    rows = []
    for k in range(34):
        a, r = rng.uniform(0, math.tau), rng.uniform(0.35, 1.25)
        at = V((math.cos(a) * r * 0.75, math.sin(a) * r * 0.75, 1.45 + rng.uniform(0, 0.55) * (1.3 - r * 0.6)))
        out = V((math.cos(a), math.sin(a), 0.35))
        green = rgb(rng.choice(["3f9a4a", "58b356", "2f7d46"]))
        rows.append((at, out, V((0, 0, 1)) + out * -0.2, 0.55, 0.3, lambda t, g=green: mix(g * 0.6, g * 1.25, t)))
    feathers("foglie", rows, leaf).parent = p
    for x, y, z, s, c in ((-0.45, -0.35, 2.35, 0.36, "e8313f"), (0.42, -0.1, 2.75, 0.42, "f2506a"), (0.1, 0.5, 2.3, 0.32, "e8313f"), (0.95, -0.45, 2.1, 0.3, "ff7d92")):
        o = tube("gambo", [(x * 0.5, y * 0.5, 1.35, 0.035), (x * 0.8, y * 0.8, (z + 1.3) / 2, 0.035), (x, y, z, 0.035)], flat("4e9a48"))
        o.parent = p
        ball("fondo", (x, y, z), s * 0.72, flat("a81f35", 0.6)).parent = p
        for k in range(24):
            # fiorellini distribuiti sulla palla (spirale di Fibonacci)
            h, a = 1 - 2 * (k + 0.5) / 24, k * 2.39996
            d = V((math.sqrt(1 - h * h) * math.cos(a), math.sqrt(1 - h * h) * math.sin(a), h))
            if d.y > 0.5:
                continue
            q = d.to_track_quat("Z", "Y")
            for j in range(5):
                w = q @ V((math.cos(j * math.tau / 5), math.sin(j * math.tau / 5), 0))
                o = ball("petalo", V((x, y, z)) + d * s * 0.88 + w * s * 0.19, (s * 0.17, s * 0.17, s * 0.07), flat(c, 0.45, sss=0.25), [math.degrees(e) for e in q.to_euler()])
                o.parent = p
            ball("cuore", V((x, y, z)) + d * s * 0.94, s * 0.075, flat("ffe9a0", 0.5)).parent = p
    return dict(eye_at=(-1.6, -9, 2.7), target=(0.15, 0, 1.75), lens=58, rim="e8ffd0", rim_power=0.8)


# ---------------------------------------------------------------- 3. Rara

def uccello():
    """Uccello spennacchiato che saluta e nessuno risponde: in testa la cassetta della posta."""
    lids("f58fb4")
    pink, deep, light_ = rgb("f2699c"), rgb("b02a6e"), rgb("ffc3d6")
    m = skin("uccello", "noise", 24, 0.2, rough=0.5, sss=0.2)

    def color(p, n):
        return mix(mix(deep, pink, step(0.6, 1.9, p.z)), light_, step(2.2, 3.2, p.z) * 0.45)
    b = body("uccello", [((0, 0.25, 1.35), (0.92, 1.05, 0.85)), ((0, -0.75, 3.25), (0.55, 0.52, 0.5))],
             [[(0, -0.35, 1.6, 0.5), (0, -0.95, 2.05, 0.3), (0.0, -0.75, 2.55, 0.24), (0, -0.6, 3.1, 0.3)]], color, m)
    rng = random.Random(7)
    rows = []

    def shade(base, tip):
        return lambda t: mix(base, tip, t ** 1.5)
    # piumaggio del corpo, a file dal basso in alto
    for r in range(9):
        th = math.radians(150 - r * 14)
        for k in range(22):
            a = k * math.tau / 22 + r * 0.14
            n = V((math.sin(th) * math.cos(a), math.sin(th) * math.sin(a), math.cos(th)))
            at = V((0, 0.25, 1.35)) + V((n.x * 0.9, n.y * 1.03, n.z * 0.83))
            down = V((n.x * 0.3, n.y * 0.3 + 0.35, -0.8))
            c = mix(deep, pink, r / 8)
            rows.append((at, down, n, 0.42, 0.15, shade(c, mix(c, light_, 0.55))))
    # gorgiera spettinata
    for k in range(26):
        a = k * math.tau / 26
        n = V((math.cos(a), math.sin(a), 0.2))
        rows.append((V((0, -0.72, 1.95)) + V((n.x * 0.3, n.y * 0.3, 0)), V((n.x, n.y, -0.55 + rng.uniform(-0.2, 0.3))), V((0, 0, 1)), rng.uniform(0.4, 0.58), 0.13, shade(rgb("fff0f4"), rgb("ffffff"))))
    # coda
    for k in range(9):
        a = math.radians(-52 + k * 13)
        c = [rgb("7a4bd0"), rgb("f2699c"), rgb("ffb43f")][k % 3]
        rows.append((V((math.sin(a) * 0.2, 1.15, 1.6)), V((math.sin(a) * 1.1, 0.35, math.cos(a))), V((0, -1, 0.2)), 1.75, 0.27, shade(c * 0.7, c)))

    def wing(root, tip, fan, s):
        root, tip = V(root), V(tip)
        for k in range(8):
            t = k / 7
            at = root.lerp(tip, 0.25 + 0.75 * t)
            a = math.radians(fan[0] + (fan[1] - fan[0]) * t)
            c = mix(deep, rgb("7a4bd0"), t)
            rows.append((at, V((s * math.sin(a), 0.05, math.cos(a))), V((0, -1, 0)), 0.75 + 0.4 * t, 0.17, shade(c, mix(c, light_, 0.6))))
        for k in range(7):
            t = k / 6
            at = root.lerp(tip, 0.1 + 0.8 * t) + V((0, -0.09, 0))
            a = math.radians(fan[0] + (fan[1] - fan[0]) * t)
            rows.append((at, V((s * math.sin(a), -0.05, math.cos(a))), V((0, -1, 0)), 0.45, 0.15, shade(pink, light_)))
        tube("ala", [(*root, 0.26), (*root.lerp(tip, 0.5), 0.2), (*tip, 0.12)], m).data.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
        arm = bpy.context.scene.collection.objects[-1]
        arm.data.color_attributes["Col"].data.foreach_set("color", [*pink, 1.0] * len(arm.data.vertices))
    wing((-0.7, 0.1, 1.75), (-1.55, -0.25, 2.6), (95, -8), -1)
    wing((0.75, 0.1, 1.6), (1.35, -0.1, 1.0), (70, 150), 1)
    # ciuffi ai lati della testa
    for s in (1, -1):
        for k in range(4):
            rows.append((V((s * 0.45, -0.6, 3.2 - k * 0.09)), V((s * 1, 0.35, 0.25 - k * 0.35)), V((0, -1, 0.3)), 0.42, 0.09, shade(pink, light_)))
    q = skin("penne", rough=0.55, sss=0.15, ao=0.55)
    feathers("penne", rows, q)
    # becco enorme
    beak, bdark = flat("ffb22e", 0.25, coat=0.7, sss=0.1), flat("e57f1c", 0.3, coat=0.5, sss=0.1)
    tube("becco", [(0, -1.05, 3.2, 0.3), (0, -1.45, 3.2, 0.26), (0, -1.85, 3.05, 0.17), (0, -2.02, 2.82, 0.05)], beak)
    tube("becco2", [(0, -1.0, 3.0, 0.24), (0, -1.35, 2.86, 0.19), (0, -1.68, 2.74, 0.06)], bdark)
    tube("lingua", [(0, -1.1, 3.02, 0.12), (0, -1.4, 2.98, 0.12), (0, -1.62, 2.93, 0.06)], flat("d8415f", 0.3, coat=0.6), squash=0.5)
    for s in (1, -1):
        ball("narice", (s * 0.12, -1.42, 3.42), (0.03, 0.07, 0.03), flat("a8560e"))
    eye((0.37, -1.02, 3.52), 0.32, (0.2, -1, 0.1), m, 0.95, -8, "2a8fc0", pupil=0.42)
    eye((-0.37, -1.02, 3.54), 0.35, (-0.2, -1, 0.1), m, 0.98, 8, "2a8fc0", pupil=0.36)
    # cassetta della posta di traverso
    t = empty((0.02, -0.5, 3.68), (4, -9, -14), 1.4)
    red, dark = flat("e23b32", 0.28, coat=0.8), flat("8f1d1c", 0.35)
    box("cassetta", (0.72, 0.8, 0.46), red, (0, 0, 0.23), bevel=0.06, parent=t)
    o = lathe("tetto", [(0, -0.4), (0.36, -0.4), (0.36, 0.4), (0, 0.4)], red, (0, 0, 0.46), (90, 0, 0), parent=t)
    box("fessura", (0.5, 0.05, 0.1), flat(INK), (0, -0.4, 0.5), parent=t, bevel=0.02)
    box("targa", (0.4, 0.03, 0.14), flat("f6e3b4", 0.5), (0, -0.41, 0.17), parent=t, bevel=0.015)
    box("asta", (0.05, 0.05, 0.62), flat("d9d9e2", 0.3, metal=0.8), (0.39, 0, 0.66), parent=t, bevel=0.015)
    box("bandiera", (0.05, 0.36, 0.22), flat("ffd23f", 0.4), (0.39, -0.14, 0.9), parent=t, bevel=0.02)
    for x, z, r in ((-0.03, 0.47, 9),):
        box("lettera", (0.42, 0.02, 0.28), flat("fffaf0", 0.7), (x, -0.5, z), (-38, r, 0), parent=t, bevel=0.008)
        box("bollo", (0.07, 0.025, 0.08), flat("3f78d5", 0.6), (x + 0.12, -0.55, z + 0.05), (-38, r, 0), parent=t, bevel=0.005)
    for s in (1, -1):
        tube("gamba", [(s * 0.3, 0.2, 0.7, 0.11), (s * 0.34, 0.35, 0.2, 0.08), (s * 0.32, 0.1, -0.6, 0.07)], beak)
    return dict(eye_at=(-2.6, -9.5, 2.3), target=(-0.1, 0, 2.35), lens=52, rim="8fd0ff", rim_power=1.2)


# ---------------------------------------------------------------- 4. Ultra rara

def idra():
    """Tre teste sullo stesso corpo, in piena assemblea: una urla, una dorme, una vota."""
    lids("f0852e")
    top, low, belly = rgb("f2872b"), rgb("b83a1f"), rgb("ffe08a")
    m = skin("idra", "scales", 11, 0.55, rough=0.38, sss=0.12, coat=0.35)
    plates = skin("placche", rough=0.4, sss=0.2, coat=0.3)

    necks = {
        "urla": [(-0.45, 0.1, 1.2, 0.46), (-1.15, 0.05, 1.5, 0.35), (-1.5, -0.25, 2.0, 0.3), (-1.3, -0.6, 2.3, 0.35)],
        "vota": [(0, 0.15, 1.3, 0.5), (0.15, 0.3, 1.9, 0.38), (-0.05, 0.2, 2.45, 0.33), (0.05, -0.15, 2.95, 0.36)],
        "dorme": [(0.45, 0.1, 1.2, 0.46), (1.15, 0.1, 1.4, 0.35), (1.5, -0.1, 1.75, 0.3), (1.4, -0.5, 1.95, 0.34)],
    }
    heads = {"urla": V((-1.28, -0.85, 2.42)), "vota": V((0.05, -0.4, 3.1)), "dorme": V((1.38, -0.75, 1.98))}
    balls = [((0, 0.35, 0.8), (0.98, 1.0, 0.85))]
    for h in heads.values():
        balls += [(h, (0.5, 0.48, 0.42)), (h + V((0, -0.42, -0.12)), (0.4, 0.42, 0.29))]
    tubes = list(necks.values()) + [
        [(0.6, 1.0, 0.5, 0.5), (1.7, 0.9, 0.25, 0.34), (2.3, 0.1, 0.25, 0.25), (1.9, -0.75, 0.25, 0.18), (1.3, -0.95, 0.5, 0.12), (1.15, -0.95, 1.0, 0.1)]]
    tubes += [[(s * 0.7, -0.3, 0.7, 0.36), (s * 0.95, -0.7, 0.35, 0.3), (s * 0.95, -1.0, 0.16, 0.24)] for s in (1, -1)]

    def color(p, n):
        c = mix(low, top, step(-0.2, 0.7, n.z * 0.5 + p.z * 0.25))
        c = mix(c, low * 0.75, spots(p, n, 2.6, 0.25) * 0.75 * step(-0.3, 0.2, n.y + 0.5))
        return mix(c, belly, step(0.45, 0.8, -n.y - 0.25 * max(0, n.z)) * step(2.9, 1.7, p.z + abs(p.x) * 0.5))
    jaw = heads["urla"] + V((0, -0.78, -0.12))
    b = body("idra", balls, tubes, color, m, voxel=0.028, soft=9, mouths=[(jaw, (0.27, 0.42, 0.2), (0, 0, 0))])
    # placche sulla pancia
    for k in range(6):
        z = 0.45 + k * 0.2
        at, n = on_skin(b, (0, -3, z), (0, 1, 0))
        o = ball("placca", at + V((0, 0.05, 0)), (0.5 - abs(k - 2) * 0.05, 0.1, 0.135), plates, (-12 + k * 5, 0, 0))
        kit.paint(o.data, lambda p, n: mix(belly * 0.75, belly, step(-0.05, 0.08, n.z)))
    crest = flat("8d3fd0", 0.4, coat=0.4, sss=0.15)
    for name, pts in necks.items():
        c = kit.curve(pts, 6)
        for i in range(4, len(c), 2):
            p = V(c[i][:3])
            t = (V(c[min(i + 1, len(c) - 1)][:3]) - V(c[i - 1][:3])).normalized()
            back = V((0.5 if p.x > 0.3 else -0.5 if p.x < -0.3 else 0.0, 0.8, 0.2))
            back = (back - t * back.dot(t)).normalized()
            a = p + back * c[i][3] * 0.85
            tube("cresta", [(*a, 0.13), (*(a + back * 0.17 + t * 0.03), 0.09), (*(a + back * 0.33 + t * 0.12), 0.015)], crest, squash=0.5)
    ivory = flat("fff0c4", 0.3, coat=0.5, sss=0.1)
    for name, h in heads.items():
        for s in (1, -1):
            a = h + V((s * 0.3, 0.12, 0.3))
            tube("corno", [(*a, 0.12), (*(a + V((s * 0.18, 0.15, 0.25))), 0.09), (*(a + V((s * 0.12, 0.2, 0.55))), 0.02)], ivory)
            ball("narice", h + V((s * 0.13, -0.83, 0.0 if name != "urla" else 0.06)), (0.04, 0.03, 0.03), flat("6a1c14"))
    h = heads["urla"]
    eye(h + V((0.21, -0.32, 0.27)), 0.19, (0.05, -1, 0), m, 0.42, -28, "f2d02a", pupil=0.38)
    eye(h + V((-0.21, -0.32, 0.27)), 0.19, (-0.05, -1, 0), m, 0.42, 28, "f2d02a", pupil=0.38)
    teeth([(h + V((x, -0.86 + abs(x) * 0.4, 0.05)), h + V((x, -0.88 + abs(x) * 0.4, -0.1)), 0.045) for x in (-0.17, -0.06, 0.06, 0.17)])
    teeth([(h + V((x, -0.84 + abs(x) * 0.4, -0.31)), h + V((x, -0.86 + abs(x) * 0.4, -0.18)), 0.04) for x in (-0.13, 0.13)])
    tube("lingua", [(*(h + V((0, -0.55, -0.26))), 0.1), (*(h + V((0.0, -0.85, -0.2))), 0.09), (*(h + V((0.05, -1.05, -0.1))), 0.03)], flat("ff6f8a", 0.3, coat=0.7), squash=0.5)
    h = heads["vota"]
    eye(h + V((0.21, -0.3, 0.28)), 0.2, (0.3, -1, 0), m, 0.5, 10, "f2d02a", pupil=0.42)
    eye(h + V((-0.21, -0.3, 0.28)), 0.2, (0.3, -1, 0), m, 0.72, 10, "f2d02a", pupil=0.42)
    smile(b, [(h.x - 0.3, -4, h.z - 0.17), (h.x - 0.1, -4, h.z - 0.27), (h.x + 0.14, -4, h.z - 0.25), (h.x + 0.33, -4, h.z - 0.08)], 0.028, flat("4a1010"))
    h = heads["dorme"]
    eye(h + V((0.21, -0.3, 0.26)), 0.19, (0.05, -1, -0.35), m, 0.0, 0, "f2d02a", lower=0.55)
    eye(h + V((-0.21, -0.3, 0.26)), 0.19, (-0.05, -1, -0.35), m, 0.0, 0, "f2d02a", lower=0.55)
    smile(b, [(h.x - 0.2, -4, h.z - 0.22), (h.x, -4, h.z - 0.2), (h.x + 0.2, -4, h.z - 0.22)], 0.026, flat("4a1010"))
    ball("bolla", h + V((0.28, -0.98, 0.02)), 0.19, glass())
    # gerani sulla testa che comanda
    h = heads["vota"]
    p = empty(h + V((0, 0.02, 0.34)), (6, 5, 0), 0.32)
    lathe("vaso", [(0, 0), (0.72, 0), (0.95, 1.0), (1.12, 1.0), (1.16, 1.35), (0, 1.35)], flat("cf6238", 0.75), parent=p)
    rng = random.Random(2)
    for k in range(20):
        a = rng.uniform(0, math.tau)
        r = rng.uniform(0.2, 0.95)
        o = ball("fiore", (math.cos(a) * r, math.sin(a) * r, 1.6 + rng.uniform(0, 0.7)), 0.34, flat(rng.choice(["e8313f", "f2506a", "4fa24c", "3c8a45"]), 0.5, sss=0.2))
        o.parent = p
    # il martelletto dell'amministratore, stretto nella coda
    g = empty((1.1, -1.1, 0.85), (0, -24, 20))
    wood = flat("8a5230", 0.35, coat=0.5)
    lathe("manico", [(0, -0.55), (0.06, -0.55), (0.055, 0.5), (0, 0.5)], wood, parent=g)
    lathe("testa", [(0, -0.36), (0.2, -0.36), (0.22, -0.25), (0.17, -0.2), (0.17, 0.2), (0.22, 0.25), (0.2, 0.36), (0, 0.36)], wood, (0, 0, 0.58), (0, 90, 0), parent=g)
    lathe("anello", [(0.18, -0.05), (0.2, -0.05), (0.2, 0.05), (0.18, 0.05)], flat("ffc93f", 0.2, metal=1.0), (0, 0, 0.58), (0, 90, 0), parent=g)
    return dict(eye_at=(-0.7, -10, 2.2), target=(0.15, 0, 1.75), lens=66, rim="d9a0ff", rim_power=0.8)


def glass():
    m = bpy.data.materials.new("MAT_bolla")
    m.use_nodes = True
    p = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    p.inputs["Base Color"].default_value = (0.75, 0.92, 1, 1)
    p.inputs["Roughness"].default_value = 0.02
    p.inputs["Alpha"].default_value = 0.35
    p.inputs["Coat Weight"].default_value = 1.0
    return m


# ---------------------------------------------------------------- 5. Segreta

def ciclope():
    """Bestione con un occhio solo e il citofono sfondato nel petto."""
    lids("3f66c8")
    top, low, belly = rgb("4a7be0"), rgb("1d2a78"), rgb("a9d4ff")
    m = skin("ciclope", "noise", 7, 0.35, rough=0.5, sss=0.18, coat=0.15)

    def arm(s, pts):
        return [(s * x, y, z, r) for x, y, z, r in pts]
    up = [(1.1, 0.15, 2.35, 0.52), (1.95, 0.0, 2.35, 0.42), (2.3, -0.35, 2.9, 0.4), (2.2, -0.55, 3.45, 0.42)]
    out = [(1.1, 0.15, 2.35, 0.52), (1.95, -0.1, 1.95, 0.42), (2.15, -0.75, 1.75, 0.42), (1.95, -1.35, 1.95, 0.44)]
    fist = {-1: V((-2.18, -0.62, 3.7)), 1: V((1.92, -1.5, 2.05))}
    balls = [((0, 0.25, 1.75), (1.4, 1.0, 1.25)), ((0, 0.35, 0.8), (1.05, 0.85, 0.75)), ((0, -0.35, 2.95), (0.85, 0.75, 0.72)),
             ((0, -0.72, 2.55), (0.68, 0.5, 0.36)), ((1.05, 0.15, 2.45), 0.62), ((-1.05, 0.15, 2.45), 0.62)]
    tubes = [arm(-1, up), arm(1, out)]
    for s, f in fist.items():
        balls.append((f, (0.5, 0.46, 0.46)))
        for k in range(4):
            x = f.x + (k - 1.5) * 0.29
            tubes.append([(x, f.y - 0.2, f.z + 0.3, 0.135), (x, f.y - 0.55, f.z + 0.2, 0.145), (x, f.y - 0.5, f.z - 0.2, 0.13)])
        tubes.append([(f.x - s * 0.45, f.y - 0.15, f.z - 0.15, 0.16), (f.x - s * 0.3, f.y - 0.55, f.z - 0.22, 0.16), (f.x + s * 0.05, f.y - 0.62, f.z - 0.12, 0.14)])
    tubes += [[(s * 0.6, 0.3, 0.6, 0.5), (s * 0.75, 0.05, 0.2, 0.42), (s * 0.8, -0.35, 0.05, 0.34)] for s in (1, -1)]

    def color(p, n):
        c = mix(low, top, step(-0.5, 0.75, n.z * 0.5 + (p.z - 1.6) * 0.3))
        c = mix(c, low * 0.8, spots(p, n, 2.2, 0.28) * 0.7)
        return mix(c, belly, step(0.35, 0.8, -n.y) * step(1.05, 0.7, abs(p.x)) * step(2.25, 1.9, p.z) * step(0.4, 0.8, p.z))
    b = body("ciclope", balls, tubes, color, m, voxel=0.027, soft=5, mouths=[((0, -1.12, 2.48), (0.5, 0.35, 0.17), (0, 0, 0))])
    eye((0, -0.92, 3.13), 0.46, (-0.04, -1, -0.02), m, 0.55, 0, "ff4a2e", pupil=0.42)
    # sopracciglio pesante
    br = tube("ciglio", [(-0.52, -1.08, 3.42, 0.07), (-0.25, -1.36, 3.46, 0.14), (0, -1.42, 3.36, 0.15), (0.25, -1.36, 3.46, 0.14), (0.52, -1.08, 3.42, 0.07)], m)
    kit.paint(br.data, lambda p, n: low * 0.8)
    # denti di sotto che sporgono
    teeth([((s * 0.36, -1.18, 2.36), (s * 0.4, -1.3, 2.78), 0.11) for s in (1, -1)])
    teeth([((x, -1.26, 2.36), (x, -1.32, 2.53), 0.07) for x in (-0.18, 0, 0.18)])
    bone = skin("corno", "noise", 6, 0.6, rough=0.45)
    for s in (1, -1):
        pts = [(s * 0.55, -0.3, 3.3, 0.27), (s * 1.05, -0.25, 3.42, 0.23), (s * 1.42, -0.5, 3.25, 0.18), (s * 1.5, -0.95, 3.02, 0.1), (s * 1.38, -1.3, 3.05, 0.015)]
        o = tube("corno", pts if s < 0 else [*pts[:2], (1.3, -0.4, 3.35, 0.21)], bone)
        kit.paint(o.data, lambda p, n: mix(rgb("7a4a35"), rgb("fff0c8"), step(0.6, 1.3, abs(p.x))) * (0.85 + 0.15 * math.sin((abs(p.x) - p.y) * 26)))
    # pelliccia su spalle, nuca e avambracci
    dark = rgb("c99a62")

    def length(p):
        if p.y < -0.9 and abs(p.x) < 1.2:
            return 0
        sh = 0.5 if 2.45 < p.z < 3.3 and 0.62 < abs(p.x) < 1.75 else 0
        mane = 0.5 if p.z > 3.35 and p.y > -0.55 and abs(p.x) < 0.7 else 0
        return max(sh, mane)
    hair = skin("pelo", rough=0.5, ao=0.0, sss=0.0)
    fur(b, 60000, length, lambda p, n: V((n.x * 0.9, n.y * 0.4 - 0.15, 0.5 if p.z > 3.35 else -0.25)),
        lambda p, n: mix(dark, rgb("fff0cf"), step(2.4, 3.3, p.z)), hair, radius=0.015, curl=0.2)
    # citofono nel petto
    at, n = on_skin(b, (0, -4, 1.62), (0, 1, 0))
    c = empty(at + V((0, 0.02, 0)), (-6, 7, 0), 1.0)
    steel, brass = flat("c9ced8", 0.25, metal=1.0), flat("ffcf5a", 0.2, metal=1.0)
    box("placca", (0.98, 0.24, 1.12), steel, parent=c, bevel=0.06)
    box("fondo", (0.82, 0.05, 0.96), flat("3a3f4c", 0.4, metal=0.6), (0, -0.115, 0), parent=c, bevel=0.03)
    for k in range(5):
        box("griglia", (0.5, 0.03, 0.03), flat("11131a"), (0, -0.145, 0.39 - k * 0.065), parent=c, bevel=0.01)
    for r in range(3):
        for s in (1, -1):
            if r == 1 and s == 1:
                tube("molla", [(0.2 + 0.05 * math.cos(q * 1.3), -0.14 - q * 0.02, -0.17 + 0.05 * math.sin(q * 1.3), 0.012) for q in range(16)], brass, per=3, seg=8).parent = c
                continue
            box("targhetta", (0.22, 0.04, 0.12), flat("fff3cf", 0.5, glow=0.35), (s * 0.13 - 0.13, -0.15, -0.0 - r * 0.17), parent=c, bevel=0.012)
            lathe("tasto", [(0, 0), (0.05, 0), (0.045, 0.05), (0, 0.055)], brass if r else flat("ff3b2e", 0.3, glow=3.0), (s * 0.13 + 0.2 if s > 0 else -0.33, -0.14, -r * 0.17), (90, 0, 0), parent=c)
    # cornetta strappata nel pugno, col filo a molla
    f = fist[1]
    h = empty(f + V((-0.02, -0.5, 0.0)), (0, 14, 0))
    blk = flat("26232e", 0.25, coat=0.8)
    tube("cornetta", [(0, 0, -0.75, 0.1), (0, 0.1, 0, 0.1), (0, 0, 0.75, 0.1)], blk).parent = h
    for z in (-0.78, 0.78):
        lathe("padiglione", [(0, 0), (0.22, 0), (0.24, 0.12), (0.14, 0.24), (0, 0.24)], blk, (0, 0.0, z), (90, 0, 0), parent=h)
    a, e = V((0.3, -1.35, 1.25)), V((1.72, -2.0, 1.22))
    pts = []
    for q in range(90):
        t = q / 89
        p = a.lerp(e, t) + V((0, 0, -0.5 * math.sin(math.pi * t)))
        pts.append((p.x, p.y + 0.07 * math.cos(q * 0.95), p.z + 0.07 * math.sin(q * 0.95), 0.025))
    tube("filo", pts, blk, per=3, seg=8)
    spark = flat("ffe96b", 0.5, glow=9)
    for ang in (20, 75, 140, 200):
        d = V((math.cos(math.radians(ang)), 0, math.sin(math.radians(ang))))
        o = V((0.38, -1.5, 1.42))
        tube("scintilla", [(*(o + d * 0.12), 0.02), (*(o + d * 0.22 + V((0.04, 0, 0.03))), 0.02), (*(o + d * 0.4), 0.004)], spark, per=1, seg=6)
    return dict(eye_at=(0.5, -8.2, 0.9), target=(0, 0, 2.2), lens=43, rim="ffb27a", rim_power=1.5)


# ---------------------------------------------------------------- 6. Leggendaria

def drago():
    """Il drago del tetto: corna ad antenna TV, scariche tra le punte, ali spalancate."""
    lids("8a4fe0")
    top, low, belly = rgb("8d52ea"), rgb("3f1f96"), rgb("ffd98a")
    m = skin("drago", "scales", 10, 0.6, rough=0.32, sss=0.12, coat=0.45)

    head = V((0.1, -1.0, 3.35))
    balls = [((0, 0.35, 1.35), (0.95, 0.9, 1.15)), ((0, 0.15, 1.9), (0.88, 0.72, 0.75)),
             (head, (0.6, 0.6, 0.5)), (head + V((0, -0.62, -0.05)), (0.46, 0.55, 0.32)), (head + V((0, -0.45, -0.38)), (0.4, 0.55, 0.2)),
             (head + V((0, -1.05, 0.08)), (0.36, 0.2, 0.2))]
    tubes = [[(0, 0.2, 2.1, 0.55), (0.05, 0.3, 2.75, 0.42), (0.1, -0.2, 3.25, 0.42), (0.1, -0.8, 3.35, 0.4)],
             [(0, 1.0, 0.7, 0.6), (1.0, 1.4, 0.35, 0.42), (2.0, 0.8, 0.4, 0.28), (2.35, -0.1, 0.9, 0.17), (2.0, -0.4, 1.35, 0.06)]]
    for s in (1, -1):
        tubes += [[(s * 0.6, 0.2, 0.9, 0.55), (s * 1.05, -0.35, 0.65, 0.42), (s * 0.95, -0.2, 0.2, 0.28), (s * 1.0, -0.75, 0.08, 0.25)]]
    arms = {-1: [(-0.75, 0.0, 2.05, 0.3), (-1.3, -0.35, 1.75, 0.22), (-1.35, -0.95, 2.1, 0.19), (-1.3, -1.15, 2.3, 0.22)],
            1: [(0.75, 0.0, 2.05, 0.3), (1.35, -0.3, 1.75, 0.22), (1.4, -0.95, 1.85, 0.19), (1.35, -1.15, 1.95, 0.22)]}
    tubes += arms.values()
    claws = []
    for s, a in arms.items():
        p = V(a[-1][:3])
        for k in range(4):
            d = V((s * (k - 1.3) * 0.17, -0.18, 0.24 if k else 0.05))
            q = p + d
            tubes.append([(*p, 0.13), (*(p + d * 0.7), 0.1), (*q, 0.09)])
            claws.append((q, q + V((d.x * 0.7, -0.16, 0.16)), 0.075))

    def color(p, n):
        c = mix(low, top, step(-0.35, 0.8, n.z * 0.55 + (p.z - 1.4) * 0.28))
        c = mix(c, rgb("e84fb0"), spots(p, n, 2.4, 0.3) * 0.5)
        front = step(0.3, 0.75, -n.y) * step(0.72, 0.45, abs(p.x)) * step(2.75, 2.3, p.z) * step(0.35, 0.8, p.z)
        return mix(c, belly, front)
    b = body("drago", balls, tubes, color, m, voxel=0.03, soft=7, mouths=[(head + V((0, -0.85, -0.22)), (0.36, 0.62, 0.17), (8, 0, 0))])
    plates = skin("placche", rough=0.25, coat=0.6, metal=0.35)
    for k in range(9):
        z = 0.75 + k * 0.2
        at, n = on_skin(b, (0, -4, z), (0, 1, 0))
        o = ball("placca", at + V((0, 0.06, 0)), (0.62 - abs(k - 4) * 0.055, 0.12, 0.145), plates, (-20 + k * 5, 0, 0))
        kit.paint(o.data, lambda p, n: mix(rgb("d98a1c"), rgb("ffe08a"), step(-0.06, 0.09, n.z * 0.2 + 0.02)))
    teeth(claws, "ffe9b0")
    # muso
    for s in (1, -1):
        eye(head + V((s * 0.31, -0.42, 0.34)), 0.28, (s * 0.12, -1, -0.15), m, 0.55, -s * 26, "ffc21a", pupil=0.36)
        br = tube("ciglio", [(*(head + V((s * 0.1, -0.76, 0.5))), 0.06), (*(head + V((s * 0.32, -0.66, 0.68))), 0.1), (*(head + V((s * 0.66, -0.32, 0.82))), 0.03)], m)
        kit.paint(br.data, lambda p, n: low)
        ball("narice", head + V((s * 0.16, -1.24, 0.13)), (0.06, 0.05, 0.05), flat("1c0b3a"))
        for k in range(3):
            a = head + V((s * (0.5 + k * 0.03), 0.05 + k * 0.12, 0.1 - k * 0.2))
            tube("spina", [(*a, 0.11), (*(a + V((s * 0.25, 0.2, 0.04))), 0.07), (*(a + V((s * 0.5, 0.42, 0.14))), 0.01)], flat("ffcf5a", 0.25, metal=0.4, coat=0.5))
    teeth([(head + V((s * x, -y, -0.12)), head + V((s * x, -y - 0.03, -0.12 - l)), r) for s in (1, -1) for x, y, l, r in ((0.09, 1.2, 0.14, 0.05), (0.24, 1.12, 0.27, 0.075), (0.31, 0.88, 0.13, 0.05))])
    teeth([(head + V((s * x, -y, -0.44)), head + V((s * x, -y - 0.02, -0.44 + l)), r) for s in (1, -1) for x, y, l, r in ((0.08, 0.98, 0.1, 0.045), (0.21, 0.92, 0.19, 0.06))])
    tube("lingua", [(*(head + V((0, -0.5, -0.32))), 0.15), (*(head + V((0, -1.0, -0.3))), 0.14), (*(head + V((0.06, -1.3, -0.45))), 0.1), (*(head + V((0.1, -1.38, -0.65))), 0.03)], flat("ff5a7a", 0.25, coat=0.8, sss=0.2), squash=0.4)
    # creste sul collo
    gold = flat("ffc94a", 0.22, metal=0.6, coat=0.6)
    # corna-antenna
    metal = flat("8f98ad", 0.25, metal=0.9)
    tips = []
    for s in (1, -1):
        a = head + V((s * 0.28, 0.1, 0.42))
        d = V((s * 0.5, 0.12, 1)).normalized()
        lathe("base", [(0, 0), (0.17, 0), (0.12, 0.2), (0.07, 0.26), (0, 0.26)], gold, a - d * 0.06, [math.degrees(x) for x in d.to_track_quat("Z", "Y").to_euler()])
        tube("asta", [(*a, 0.075), (*(a + d * 0.8), 0.068), (*(a + d * 1.6), 0.055)], metal)
        for t, w in ((0.55, 0.42), (0.85, 0.34), (1.13, 0.26), (1.4, 0.18)):
            p = a + d * t
            side = V((d.z, 0.0, -d.x)).normalized()
            tube("rebbio", [(*(p - side * w), 0.045), (*p, 0.045), (*(p + side * w), 0.045)], metal)
            for q in (-1, 1):
                ball("pomo", p + side * w * q, 0.075, gold)
        ball("punta", a + d * 1.62, 0.12, flat("ffd23a", 0.3, glow=1.6))
        tips.append(a + d * 1.62)
    rng = random.Random(11)
    bolt = flat("ffd92e", 0.4, glow=1.7)
    for k in range(2):
        pts = []
        for i in range(10):
            t = i / 9
            p = tips[1].lerp(tips[0], t) + V((0, 0, 0.12 - 0.35 * math.sin(math.pi * t) * k))
            j = 0.0 if i in (0, 9) else 0.14
            pts.append((p.x + rng.uniform(-j, j) * 0.4, p.y, p.z + rng.uniform(-j, j), 0.05 if k == 0 else 0.03))
        tube("scarica", pts, bolt, per=1, seg=8)
    # ali: dita e membrana tesa
    web = skin("membrana", "noise", 5, 0.4, rough=0.45, sss=0.5, ao=0.5)
    for s in (1, -1):
        sh = V((s * 0.55, 0.7, 2.2))
        wrist = V((s * 1.8, 0.95, 3.7))
        ends = [V((s * 2.35, 1.0, 5.5)), V((s * 3.75, 1.05, 4.75)), V((s * 4.1, 1.05, 3.2)), V((s * 3.2, 1.05, 1.7)), V((s * 0.75, 0.9, 1.3))]
        o = tube("braccio", [(*sh, 0.26), (*(sh.lerp(wrist, 0.5) + V((s * 0.22, 0, -0.1))), 0.18), (*wrist, 0.17)], m)
        kit.paint(o.data, color)
        lines = []
        for k, e in enumerate(ends):
            start = wrist if k < 4 else sh
            mid = start.lerp(e, 0.5) + V((s * 0.06, -0.12, 0.16 if k < 4 else 0))
            pts = [(*start, 0.13), (*mid, 0.085), (*e, 0.03)]
            if k < 4:
                kit.paint(tube("dito", pts, m).data, color)
                tube("unghia", [(*e, 0.04), (*(e + (e - mid).normalized() * 0.12), 0.03), (*(e + (e - mid).normalized() * 0.24), 0.005)], gold)
            else:
                # l'ultima linea della membrana parte dal polso e scende lungo il fianco
                pts = [(*wrist, 0), (*(wrist.lerp(sh, 0.55)), 0), (*e, 0)]
            lines.append([V(p[:3]) for p in kit.curve(pts, 12)])
        tube("artiglio", [(*wrist, 0.13), (*(wrist + V((-s * 0.02, -0.15, 0.25))), 0.08), (*(wrist + V((-s * 0.16, -0.3, 0.4))), 0.01)], gold)
        verts, faces = [], []
        for k in range(4):
            la, lb = lines[k], lines[k + 1]
            base = len(verts)
            nu, nv = len(la), 11
            for i in range(nu):
                t = i / (nu - 1)
                for j in range(nv):
                    u = j / (nv - 1)
                    arch = math.sin(math.pi * u)
                    p = la[i].lerp(lb[i], u)
                    # l'orlo rientra tra un dito e l'altro, la pelle si gonfia
                    p = p.lerp(wrist, arch * 0.24 * t ** 2)
                    verts.append(p + V((0, 0.16 * arch * t, 0)))
            for i in range(nu - 1):
                for j in range(nv - 1):
                    a = base + i * nv + j
                    faces.append((a, a + 1, a + nv + 1, a + nv))
        me = bpy.data.meshes.new("membrana")
        me.from_pydata(verts, [], faces)
        me.shade_smooth()
        o = kit.link("membrana", me, web)
        kit.paint(me, lambda p, n: mix(rgb("ff9a3c"), rgb("c92a78"), step(0.3, 2.0, (p - wrist).length)))
        o.modifiers.new("s", "SOLIDIFY").thickness = 0.03
    # testa piu grande, da caricatura: si gonfia tutto quello che sta sopra il collo, ali escluse
    bpy.context.view_layer.update()
    c = V((0.08, -0.3, 2.75))
    for o in bpy.context.scene.objects:
        if o.type != "MESH":
            continue
        inv = o.matrix_world.inverted()
        for v in o.data.vertices:
            q = o.matrix_world @ v.co
            w = step(2.45, 3.0, q.z) * step(0.75, 0.35, q.y)
            if w:
                v.co = inv @ (c + (q - c) * (1 + 0.42 * w))
    return dict(eye_at=(0.5, -7.6, 0.5), target=(0, 0, 3.05), lens=33, rim="ffd257", rim_power=1.8)


ALL = {"cane": cane, "lumaca": lumaca, "uccello": uccello, "idra": idra, "ciclope": ciclope, "drago": drago}

if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:]
    names = list(ALL) if args[0] == "tutte" else args[0].split(",")
    side = int(args[2]) if len(args) > 2 else 1024
    samples = int(args[3]) if len(args) > 3 else 128
    for name in names:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.preferences.addon_enable(module="cycles")
        kit._flat.clear()
        shot = ALL[name]()
        kit.shoot(os.path.join(os.path.abspath(args[1]), name + ".png"), size=side, samples=samples, **shot)
        print("FATTO", name, bpy.context.scene.cycles.device)
