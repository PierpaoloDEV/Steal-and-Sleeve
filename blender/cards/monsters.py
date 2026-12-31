"""I mostri componibili delle illustrazioni disegnate: corpo, occhi, bocca, braccia, testa, cappello."""
import bisect
import contextlib
import math
import random

import bpy
from mathutils import Euler, Matrix, noise

import ink_kit as k
from ink_kit import V, ball, box, flat, lathe, mix, rgb, step, tube

INK = "241c2b"
CREAM = "ffe9b8"
# I cinque colori del set CON (SPEC §7.1), più accesi perché il disegno ha le ombre scure: chiaro e scuro
COLORS = {
    "mattone": ("ea5f3f", "9c2c30"), "viola": ("8f63ea", "42208f"), "ocra": ("f5b52e", "c26a1c"),
    "salvia": ("46b8a4", "1c6472"), "malva": ("f26a9c", "9c2566"),
    "lenzuolo": ("fffaf0", "a9b4d8"),
}


class Face:
    """La palla su cui sta la faccia: u e v vanno da -1 a 1 dal centro al bordo."""

    def __init__(self, center, size):
        self.c, self.r = V(center), V(size)

    def at(self, u, v, out=0.0):
        y = math.sqrt(max(0.04, 1 - u * u - v * v))
        n = V((u / self.r.x, -y / self.r.y, v / self.r.z)).normalized()
        return self.c + V((u * self.r.x, -y * self.r.y, v * self.r.z)) + n * out

    def top(self, u=0.0, out=0.0):
        return self.c + V((u * self.r.x, 0, math.sqrt(1 - u * u) * self.r.z + out))


def shapes(shape, at, w, d, h, lean):
    """Le palle del corpo e la faccia."""
    p = lambda x, z: at + V((x * w + lean * z * h * 0.35, 0, z * h))  # noqa: E731
    if shape == "pera":
        face = (p(0, 0.72), (w * 0.4, d * 0.42, h * 0.28))
        return [face, (p(0, 0.33), (w / 2, d / 2, h * 0.34))], Face(*face)
    if shape == "fagiolo":
        face = (p(0, 0.64), (w / 2, d / 2, h * 0.36))
        return [face, (p(0, 0.27), (w * 0.36, d * 0.4, h * 0.28))], Face(*face)
    if shape == "torre":
        face = (p(0, 0.76), (w * 0.47, d * 0.47, h * 0.24))
        return [face, (p(0.03, 0.47), (w * 0.42, d * 0.42, h * 0.24)), (p(-0.02, 0.2), (w * 0.5, d * 0.48, h * 0.21))], Face(*face)
    if shape == "patata":
        face = (p(-0.05, 0.62), (w * 0.47, d * 0.47, h * 0.34))
        return [face, (p(0.1, 0.3), (w * 0.47, d * 0.45, h * 0.3)), (p(0.16, 0.8), (w * 0.26, d * 0.3, h * 0.2))], Face(*face)
    face = (p(0, 0.54), (w / 2, d / 2, h * 0.47))
    return [face], Face(*face)


# facce pronte per `mob`: (u, v, raggio) con raggio per un mostro largo 2.5
EYES = {
    1: ((0, 0.28, 0.58),),
    2: ((-0.34, 0.27, 0.39), (0.34, 0.27, 0.39)),
    "storti": ((-0.32, 0.24, 0.32), (0.32, 0.32, 0.46)),
    3: ((-0.42, 0.24, 0.32), (0, 0.38, 0.38), (0.42, 0.24, 0.32)),
    4: ((-0.38, 0.16, 0.3), (0.38, 0.16, 0.3), (-0.2, 0.55, 0.26), (0.2, 0.55, 0.26)),
}
MOUTHS = {
    "urlo": dict(mouth="grande", mouth_w=0.62, mouth_h=0.36, mouth_v=-0.4),
    "denti": dict(mouth="grande", mouth_w=0.48, mouth_h=0.2, mouth_v=-0.36),
    "riso": dict(mouth="sorriso", mouth_w=0.58, mouth_v=-0.34),
    "muso": dict(mouth="broncio", mouth_w=0.5, mouth_v=-0.36),
    "boh": dict(mouth="storta", mouth_w=0.45, mouth_v=-0.34),
    "oh": dict(mouth="o", mouth_v=-0.38),
}


def mob(h, w, shape, color, eyes, mouth, right=None, left=None, more=(), **kw):
    """`monster` in breve: occhi e bocca da `EYES` e `MOUTHS`; right e left sono (x, y, z, tipo[, spalla])
    e valgono per chi guarda la carta. `open_` "dorme" chiude gli occhi."""
    hands = [(s, p[:3], p[3], *p[4:]) for s, p in ((1, right), (-1, left)) if p] + [(1 if p[0] > 0 else -1, p[:3], p[3], *p[4:]) for p in more]
    lids = {}
    if kw.get("open_") == "dorme":
        kw["open_"] = 0.12
        lids = dict(lower=0.8)
    kw = {**MOUTHS[mouth], **kw}
    open_ = kw.get("open_", 0.8)
    return monster((0, 0, 0), h, w, shape, color, eyes=[(u, v, r * w / 2.5, open_) for u, v, r in EYES[eyes]], hands=hands, **lids, **kw)


def arm(shoulder, hand, side, size, kind):
    """Il braccio (tubi) e la mano (palle) che arriva in `hand`. kind: aperta, presa, punta."""
    shoulder, hand = V(shoulder), V(hand)
    mid = (shoulder + hand) / 2
    reach = (hand - shoulder).length
    elbow = mid + V((side * 0.32, -0.12, -0.28)) * min(1.2, 0.5 + 1.0 / max(reach, 0.6)) * size
    tubes = [[(*shoulder, 0.25 * size), (*elbow, 0.17 * size), (*hand, 0.16 * size)]]
    balls = [(hand, (0.25 * size, 0.2 * size, 0.25 * size))]
    way = (hand - elbow).normalized()
    across = way.cross(V((0, -1, 0)))
    across = across.normalized() if across.length > 0.01 else V((1, 0, 0))
    spread = {"aperta": (-50, -17, 17, 50), "presa": (), "punta": (0,)}[kind]
    for a in spread:
        q = way * math.cos(math.radians(a)) + across * math.sin(math.radians(a))
        q.y -= 0.12
        n = 0.58 if kind == "punta" else 0.46
        tubes.append([(*(hand + q * 0.1 * size), 0.11 * size), (*(hand + q * n * 0.65 * size), 0.1 * size), (*(hand + q * n * size), 0.095 * size)])
    if kind == "presa":
        for i in range(4):
            q = hand + across * (i - 1.5) * 0.13 * size + V((0, -0.17, 0.02)) * size
            balls.append((q, 0.1 * size))
    return balls, tubes


def teeth(rows, color="fffaf0"):
    for base, tip, r in rows:
        base, tip = V(base), V(tip)
        tube("dente", [(*base, r), (*(base.lerp(tip, 0.55)), r * 0.72), (*tip, r * 0.12)], flat(color, coat=0.5), per=4, seg=12)


def tufts(o, count, length, color, width, seed):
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
        c = color(p, n) * rng.choice((0.8, 1.0, 1.18))
        rows.append((p + n * 0.01, V((n.x * 0.6, -0.1, -0.85)) + n * 0.35, n, size * rng.uniform(0.7, 1.0), width, lambda q, c=c: c))
    k.feathers("ciuffi", rows, k.skin("ciuffi"), sharp=True)


@contextlib.contextmanager
def posed(at=(0, 0, 0), rot=(0, 0, 0), size=1.0):
    """Gira, sposta e ingrandisce insieme tutto quello che si crea dentro il `with`: il mostro si fa
    in piedi in (0, 0, 0) con le sue cose, poi si mette di profilo, a testa in giù, sdraiato..."""
    before = set(bpy.context.scene.objects)
    yield
    sizes = size if isinstance(size, tuple) else (size,) * 3
    m = Matrix.Translation(V(at)) @ Euler([math.radians(a) for a in rot]).to_matrix().to_4x4() @ Matrix.Diagonal((*sizes, 1))
    for o in bpy.context.scene.objects:
        if o not in before and o.parent is None:
            o.matrix_basis = m @ o.matrix_basis


def monster(at=(0, 0, 0), h=3.4, w=2.4, shape="uovo", color="viola", spots=None, belly="ffe2b0", coat="liscio", lean=0.0,
            eyes=((-0.3, 0.3, 0.34), (0.3, 0.3, 0.34)), open_=0.85, tilt=0, look=(0, -1, 0), iris="2f8fd0", pupil=0.42,
            mouth="grande", mouth_v=-0.32, mouth_w=0.55, mouth_h=0.24, nose=None, hands=(), legs=True, head=(), hat=None, tail=False, seed=1, lower=0.0):
    """Un mostro intero in `at`, in piedi o con `legs="seduto"`; belly=None senza pancia. hands: (lato, punto, tipo[, altezza della spalla]); eyes: (u, v, raggio[, apertura])."""
    at = V(at)
    d = w * 0.82
    size = w / 2.4
    top, low = (rgb(c) for c in COLORS[color])
    belly_c, spot_c = rgb(belly) if belly else None, rgb(COLORS[spots][0]) if spots in COLORS else rgb(spots) if spots else None
    k.LID[0], k.LID[1] = top * 0.92, low
    m = k.skin("pelle", coat=0.0 if coat == "pelo" else 0.45, line=COLORS[color][0] if color in COLORS else color)
    balls, face = shapes(shape, at, w, d, h, lean)
    tubes, cuts = [], []
    for hand in hands:
        side, point, kind = hand[:3]
        z = hand[3] if len(hand) > 3 else 0.46
        b, t = arm(at + V((side * w * 0.36 + lean * z * h * 0.35, -d * 0.12, z * h)), point, side, size ** 0.5, kind)
        balls += b
        tubes += t
    if legs == "seduto":
        for s in (-1, 1):
            foot = at + V((s * w * 0.36, -d * 0.5 - 0.62 * size, 0.42 * size))
            balls.append((foot, (0.33 * size, 0.19 * size, 0.46 * size)))
            tubes.append([(*(foot + V((0, 0.05, -0.18)) * size), 0.2 * size), (*(at + V((s * w * 0.28, -d * 0.1, 0.36 * size))), 0.32 * size)])
            for i in (-1, 0, 1):
                balls.append((foot + V((i * 0.19, -0.06, 0.42 - abs(i) * 0.06)) * size, 0.15 * size))
    elif legs:
        for s in (-1, 1):
            foot = at + V((s * w * 0.27, -d * 0.24, 0.17 * size))
            balls.append((foot, (0.36 * size, 0.5 * size, 0.2 * size)))
            tubes.append([(*(foot + V((0, 0.12, 0)) * size), 0.24 * size), (*(at + V((s * w * 0.2, -d * 0.08, h * 0.3))), 0.26 * size)])
            for i in (-1, 0, 1):
                balls.append((foot + V((i * 0.2, -0.43 + abs(i) * 0.06, -0.02)) * size, 0.15 * size))
    if tail:
        a = at + V((0, d * 0.3, 0.45 * size))
        tubes.append([(*a, 0.34 * size), (*(a + V((0.9, 0.5, -0.1)) * size), 0.24 * size), (*(a + V((1.6, 0.4, 0.5)) * size), 0.16 * size), (*(a + V((1.5, 0.3, 1.25)) * size), 0.08 * size)])
    r = face.r
    if mouth in ("grande", "o"):
        mw, mh = (mouth_w * r.x, mouth_h * r.z) if mouth == "grande" else (0.2 * r.x, 0.2 * r.x)
        mc = face.at(0, mouth_v)
        cuts.append((mc, (mw, r.y * 0.5, mh), (0, 0, 0)))

    def paint(p, n):
        c = mix(low, top, step(-0.65, 0.45, n.z + (p.z - at.z - h * 0.4) * 0.12))
        if coat == "strisce":
            c = mix(c, spot_c, step(0.25, 0.4, math.sin((p.z - at.z) * 7.5 / size + math.sin(p.x * 2.2) * 0.8)) * step(-0.5, 0.3, n.y + 0.4))
        elif spot_c:
            c = mix(c, spot_c, step(0.2, 0.27, noise.noise(p * 1.9 / size + V((seed, 0, 0)))))
        q = p - at - V((lean * 0.3 * h * 0.35, -d * 0.5, h * 0.26))
        if belly_c and abs(q.x) < w * 0.45:
            c = mix(c, belly_c, step(1.0, 0.92, math.sqrt((q.x / (w * 0.3)) ** 2 + (q.z / (h * 0.22)) ** 2)) * step(-0.05, -0.3, n.y))
        return c
    b = k.body("mostro", balls, tubes, paint, m, voxel=0.034 * max(size, 0.8), soft=7, mouths=cuts)
    if coat == "pelo":
        def length(p):
            q = p - face.c
            if q.y < 0 and (q.x / r.x) ** 2 + ((q.z + 0.05 * r.z) / r.z) ** 2 < 0.72:
                return 0
            if p.z < at.z + 0.3 or abs(p.x - at.x - lean * 0.3 * h) > w * 0.56:
                return 0
            return 0.62 * size
        tufts(b, 520, length, paint, 0.12 * size, seed)

    # occhi, con la palpebra del colore della pelle
    for e in eyes:
        u, v, er = e[:3]
        p = face.at(u, v)
        p.y += er * 0.3
        k.eye(p, er, V(look) + V((u * 0.12, 0, 0)), m, e[3] if len(e) > 3 else open_, tilt * (-1 if u > 0.05 else 1 if u < -0.05 else 0), iris, lower=lower, pupil=pupil)
    if nose:
        ball("naso", face.at(0, mouth_v + 0.3 if mouth_v < -0.1 else 0.05, 0.03), (0.2 * size, 0.15 * size, 0.14 * size), flat(nose, coat=0.8))
    # bocca
    if mouth == "grande":
        rows = []
        n = max(3, round(mouth_w * 9))
        for i in range(n):
            t = (i + 0.5) / n * 1.7 - 0.85
            z = mh * math.sqrt(1 - t * t)
            for s, long in ((1, 0.52), (-1, 0.36)):
                if s < 0 and i % 2:
                    continue
                q = face.at(t * mw / r.x, mouth_v + s * z / r.z * 0.98, -0.05)
                rows.append((q, q + V((0, -0.02, -s * mh * long * (1.15 if i % 2 else 0.85))), 0.4 * mw * 1.7 / n))
        teeth(rows)
        ball("lingua", mc + V((0, r.y * 0.1, -mh * 0.62)), (mw * 0.55, r.y * 0.36, mh * 0.34), flat("ff7f96", coat=0.6))
    elif mouth != "o":
        line = {"sorriso": (0.16, -0.02, -0.08, -0.02, 0.16), "storta": (-0.08, 0.03, -0.05, 0.05, -0.06), "broncio": (-0.14, 0.0, 0.05, 0.0, -0.14)}[mouth]
        pts = []
        for i, z in enumerate(line):
            u = (i / 2 - 1) * mouth_w
            q = face.at(u, mouth_v + z)
            pts.append((q.x, q.y - 1.0, q.z))
        k.smile(b, pts, 0.035 * size, flat(INK), 0.0)
        for u in (-0.55, 0.55):
            q = face.at(u * mouth_w, mouth_v + line[1] * 0.8, 0.0)
            up = 1 if mouth == "broncio" else -1
            teeth([(q - V((0, 0, up * 0.03)), q + V((0, -0.03, up * 0.24 * size)), 0.085 * size)])
    # testa
    for kind in head:
        if kind == "corna":
            for s in (-1, 1):
                p = face.top(s * 0.6, -0.12)
                tube("corno", [(*p, 0.19 * size), (*(p + V((s * 0.3, -0.05, 0.3)) * size), 0.14 * size), (*(p + V((s * 0.26, -0.1, 0.72)) * size), 0.02)], flat(k.trim(CREAM), coat=0.4))
        elif kind == "corno":
            p = face.top(0.0, -0.1)
            tube("corno", [(*p, 0.2 * size), (*(p + V((0.03, -0.15, 0.42)) * size), 0.12 * size), (*(p + V((0.0, -0.32, 0.85)) * size), 0.02)], flat(k.trim(CREAM), coat=0.4))
        elif kind == "antenne":
            for s in (-1, 1):
                p = face.top(s * 0.4, -0.08)
                q = p + V((s * 0.38, -0.1, 0.72)) * size
                o = tube("antenna", [(*p, 0.075 * size), (*(p + V((s * 0.08, 0, 0.42)) * size), 0.06 * size), (*q, 0.05 * size)], m)
                k.paint(o.data, lambda p, n: top)
                ball("pallina", q, 0.17 * size, flat(k.trim(COLORS[spots][0] if spots in COLORS else "ffd23a"), coat=0.7))
        elif kind == "orecchie":
            for s in (-1, 1):
                p = face.c + V((s * r.x * 0.86, 0, r.z * 0.42))
                o = tube("orecchio", [(*p, 0.24 * size), (*(p + V((s * 0.42, -0.02, 0.28)) * size), 0.23 * size), (*(p + V((s * 0.78, -0.05, 0.12)) * size), 0.05 * size)], m, squash=0.45)
                k.paint(o.data, lambda p, n: mix(top, belly_c or rgb("ffe2b0"), step(0.1, 0.6, -n.y) * 0.8))
        elif kind == "spine":
            for i in range(-3, 4):
                p = face.top(i * 0.24, -0.1)
                t = V((i * 0.24, 0, 1)).normalized()
                tube("spina", [(*p, 0.16 * size), (*(p + t * 0.26 * size), 0.09 * size), (*(p + t * 0.52 * size), 0.01)], flat(k.trim(COLORS[spots][0] if spots in COLORS else CREAM), coat=0.3))
        elif kind == "ciuffo":
            rows = []
            for i in range(-4, 5):
                c = mix(low, top, 0.6 + 0.1 * i)
                rows.append((face.top(i * 0.05, -0.08), V((i * 0.2, -0.25, 1)), V((0, -1, 0.2)), (0.95 - abs(i) * 0.08) * size, 0.13 * size, lambda q, c=c: c))
            k.feathers("ciuffo", rows, k.skin("ciuffo"), sharp=True)
    if hat:
        HATS[hat](face.top(0, 0.02), size)
    return b, face


# ---------------------------------------------------------------- i cinque accessori del set (SPEC §7.1)

def antenna(at, s):
    metal = flat("a8b0c4", coat=0.6)
    t = k.empty(at, (0, 8, 0), s)
    tube("asta", [(0, 0, -0.1, 0.05), (0, 0, 0.6, 0.05), (0, 0, 1.25, 0.045)], metal).parent = t
    for z, w in ((0.5, 0.62), (0.78, 0.5), (1.04, 0.36)):
        tube("rebbio", [(-w, 0, z, 0.035), (0, 0, z, 0.035), (w, 0, z, 0.035)], metal).parent = t
        for x in (-w, w):
            o = ball("pomo", (x, 0, z), 0.065, flat("e8483a", coat=0.6))
            o.parent = t


def geranio(at, s):
    t = k.empty(at, (0, -7, 0), s)
    clay = flat("d9683c", coat=0.2)
    lathe("vaso", [(0, -0.08), (0.3, -0.08), (0.42, 0.4), (0.5, 0.4), (0.5, 0.56), (0.4, 0.56), (0, 0.5)], clay, parent=t)
    rng = random.Random(4)
    for i in range(9):
        a = i * math.tau / 9
        q = V((math.cos(a) * 0.36, math.sin(a) * 0.3, 0.68 + rng.random() * 0.2))
        ball("foglia", q, (0.22, 0.2, 0.12), flat("4fa84a"), (rng.uniform(-30, 30), rng.uniform(-30, 30), 0)).parent = t
    for x, y, z in ((0, -0.15, 1.12), (-0.33, -0.1, 0.98), (0.34, -0.12, 1.0)):
        for i in range(6):
            a = i * math.tau / 6
            ball("petalo", (x + math.cos(a) * 0.12, y - 0.05, z + math.sin(a) * 0.12), (0.1, 0.07, 0.1), flat("f0406a")).parent = t
        ball("cuore", (x, y - 0.12, z), 0.07, flat("ffd23a")).parent = t


def bigodini(at, s):
    for x, z, a in ((0, 0.1, 0), (-0.5, -0.12, -28), (0.5, -0.12, 28)):
        t = k.empty(V(at) + V((x, -0.12, z)) * s, (0, 90 + a, 0), s)
        lathe("bigodino", [(0.15, -0.33), (0.25, -0.33), (0.21, -0.24), (0.21, 0.24), (0.25, 0.33), (0.15, 0.33), (0.15, -0.33)], flat("f0578f", coat=0.4), parent=t)
        for i in range(4):
            tube("ciocca", [(0.215 * math.cos(q * math.tau / 12), 0.215 * math.sin(q * math.tau / 12), -0.12 + i * 0.08, 0.055) for q in range(13)],
                 flat("d8f3e4" if i % 2 else "8fd6c4"), per=3, seg=10).parent = t


def cassetta(at, s):
    t = k.empty(at, (-4, -9, -6), s)
    red = flat("e23b32", coat=0.7)
    box("cassetta", (0.8, 0.62, 0.42), red, (0, 0, 0.18), parent=t)
    lathe("tetto", [(0, -0.31), (0.4, -0.31), (0.4, 0.31), (0, 0.31)], red, (0, 0, 0.38), (90, 0, 0), parent=t)
    box("fessura", (0.5, 0.05, 0.09), flat(INK), (0, -0.31, 0.42), parent=t, bevel=0.02)
    box("lettera", (0.42, 0.3, 0.03), flat("fffaf0"), (0.05, -0.42, 0.43), (12, 0, 5), parent=t, bevel=0.01)


def zerbino(at, s):
    # piegato in avanti, se no dalla carta si vede solo il bordo
    t = k.empty(V(at) + V((0, -0.15, 0.3)) * s, (58, 5, 6), s)
    box("zerbino", (1.7, 0.95, 0.12), flat("c98a3c"), (0, -0.05, 0.05), parent=t, bevel=0.04)
    k.poster("zerbino", (0, -0.05, 0.12), 1.6, (-90, 0, 0), t)
    for i in range(-8, 9):
        tube("frangia", [(i * 0.1, -0.5, 0.05, 0.025), (i * 0.1, -0.6, 0.0, 0.025), (i * 0.1, -0.64, -0.12, 0.015)], flat("f0d9a0"), per=2, seg=6).parent = t


HATS = {"antenna": antenna, "geranio": geranio, "bigodini": bigodini, "cassetta": cassetta, "zerbino": zerbino}
