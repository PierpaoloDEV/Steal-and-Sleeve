"""Le illustrazioni del set Leggende del Parcheggio (#228): automobilisti mostruosi e i loro mezzi.

    uv run --no-project --with pillow blender/cards/make.py PAR <cartella> 51 97 113

I numeri sono quelli stampati sulle carte (da 1 a 120). Ogni luogo ha l'asfalto a z = 0 e il
protagonista verso (0, 0, 0), che guarda -Y. La scena segue il titolo della carta: "della Sbarra
Alzata" ha a che fare con la sbarra, "Senza Freccia" con le frecce che non mette. Le auto sono
inventate; gli occhi stanno sui fari o sul cofano, mai sul parabrezza.
"""
import contextlib
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bmesh  # noqa: E402
import bpy  # noqa: E402
import ink_kit as k  # noqa: E402
import monsters  # noqa: E402
from ink_kit import V, ball, box, empty, flat, lathe, mix, rgb, step, tube  # noqa: E402
from mathutils import Euler, Matrix, noise  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402
from monsters import CREAM, INK, mob, posed, teeth, tufts  # noqa: E402
from props import balloons, bubbles, coins, crown, notes, strokes, umbrella, zeds  # noqa: E402

# i cinque colori del set (SPEC §7.1), più accesi, e quelli per variare: chiaro e scuro
COLORS = {
    "rosso": ("f2503f", "9c2238"), "blu": ("3f86e8", "24408f"), "giallo": ("ffc933", "cf7a1c"),
    "antracite": ("727b94", "343a54"), "verde": ("4fc07a", "1d6b5c"),
    "arancio": ("ff8a34", "b8431f"), "turchese": ("3cc6cf", "1c6a8c"), "rosa": ("ff86ae", "b0367a"),
    "viola": ("9a6cf0", "47248f"), "panna": ("fff1d2", "c79a86"), "lime": ("b7dc3f", "4d8a35"),
    "ghiaccio": ("d8ecff", "7f97cf"), "oro": ("ffd34a", "c98518"), "nero": ("55506e", "221d33"),
}
monsters.COLORS.update(COLORS)
STEEL, DARK, RUBBER, WHITE = "c4cad8", "5f6680", "2c2838", "fffaf0"
GLASS = "a9e0f0"


# ---------------------------------------------------------------- le forme

def chunk(bm, at, size, rot=(0, 0, 0), sub=4, n=2.0, taper=0.0):
    """Come `ink_kit.add_ball`, ma con n > 2 la palla si squadra (5 = cassa smussata) e taper la stringe in cima."""
    size = V((size,) * 3) if isinstance(size, (int, float)) else V(size)
    mat = Matrix.Translation(V(at)) @ Euler([math.radians(a) for a in rot]).to_matrix().to_4x4() @ Matrix.Diagonal((*size, 1))
    verts = bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0)["verts"]
    for v in verts:
        p = v.co
        if n != 2:
            p = p * (abs(p.x) ** n + abs(p.y) ** n + abs(p.z) ** n) ** (-1 / n)
        s = 1 - taper * (p.z + 1) / 2
        v.co = mat @ V((p.x * s, p.y * s, p.z))


# `ink_kit.body` fonde palle: con questa fonde anche le casse delle automobili
k.add_ball = chunk


def block(name, at, size, mat, rot=(0, 0, 0), n=5.0, taper=0.0):
    bm = bmesh.new()
    chunk(bm, at, size, rot, 4, n, taper)
    return k.link(name, k.mesh_of(bm), mat)


class Solid:
    """Dove sta la superficie davvero: la faccia e i cappelli ci si appoggiano da soli."""

    def __init__(self, parts, tubes):
        bm = bmesh.new()
        for p in parts:
            chunk(bm, *p)
        for t in tubes:
            k.add_tube(bm, t)
        self.bvh = BVHTree.FromBMesh(bm)
        bm.free()

    def front(self, x, z, out=0.0):
        hit = self.bvh.ray_cast(V((x, -30, z)), V((0, 1, 0)))[0]
        return V((x, (hit.y if hit else 0) - out, z))

    def top(self, x=0.0, y=0.0, out=0.0):
        hit = self.bvh.ray_cast(V((x, y, 30)), V((0, 0, -1)))[0]
        return V((x, y, (hit.z if hit else 0) + out))


def beast(parts, tubes=(), color="rosso", eyes=(), mouth=None, hands=(), pattern=None, coat="liscio", open_=0.85, tilt=0, look=(0, -1, 0),
          iris="2f8fd0", pupil=0.42, lower=0.0, shine=0.5, pod=1.12, seed=1, size=1.0):
    """Una creatura qualunque fusa da parti e tubi. eyes: (x, z, raggio[, apertura]) sulla superficie davanti,
    oppure (x, y, z, raggio, apertura) nell'aria. mouth: (tipo, x, z, mezza larghezza, mezza altezza).
    hands: (punto, tipo, spalla[, grossezza]). pattern(p, n): il colore in quel punto, o None."""
    parts, tubes = list(parts), list(tubes)
    base = Solid(parts, tubes)
    top, low = (rgb(c) for c in monsters.COLORS[color])
    k.LID[0], k.LID[1] = top * 0.92, low
    m = k.skin("pelle", coat=0.0 if coat == "pelo" else shine, line=monsters.COLORS[color][0])
    placed = []
    if open_ == "dorme":
        open_, lower = 0.12, 0.8
    for e in eyes:
        if len(e) < 5:
            x, z, r = e[:3]
            p = base.front(x, z) + V((0, r * 0.35, 0))
            placed.append((p, r, e[3] if len(e) > 3 else open_))
        else:
            p, r = V(e[:3]), e[3]
            placed.append((p, r, e[4]))
        if pod:
            parts.append((p + V((0, r * 0.35, 0)), r * pod))
    for h in hands:
        side = 1 if h[0][0] > h[2][0] else -1
        b, t = monsters.arm(h[2], h[0], side, h[3] if len(h) > 3 else 1.05, h[1])
        parts += b
        tubes += t
    solid = Solid(parts, tubes)
    cuts = []
    if mouth and mouth[0] in ("grande", "o"):
        _, mx, mz, mw, mh = mouth
        mc = base.front(mx, mz)
        cuts = [(mc, (mw, 0.75 * size, mh), (0, 0, 0))]
    zs = [p[0][2] for p in parts]
    lo, hi = min(zs), max(zs) + 0.01

    def paint(p, n):
        c = mix(low, top, step(-0.65, 0.45, n.z + ((p.z - lo) / (hi - lo + 0.8) - 0.4) * 0.5))
        q = pattern(p, n) if pattern else None
        if q is None:
            return c
        q = q if not isinstance(q, str) else rgb(monsters.COLORS[q][0] if q in monsters.COLORS else q)
        return mix(q * 0.62, q, step(-0.65, 0.2, n.z + 0.25))
    o = k.body("creatura", parts, tubes, paint, m, voxel=0.036 * max(size, 0.8), soft=5, mouths=cuts)
    if coat == "pelo":
        spots = [(p, r) for p, r, _ in placed]
        if mouth:
            spots.append((base.front(mouth[1], mouth[2]), max(mouth[3], mouth[4]) * 1.1))

        def length(p):
            if any((p - c).length < r * 1.45 for c, r in spots) or p.z < lo - 0.1:
                return 0
            return 0.55 * size
        tufts(o, 560, length, paint, 0.12 * size, seed)
    for p, r, a in placed:
        k.eye(p, r, V(look), m, a, tilt * (-1 if p.x > 0.05 else 1 if p.x < -0.05 else 0), iris, lower=lower, pupil=pupil)
    if mouth and mouth[0] == "grande":
        _, mx, mz, mw, mh = mouth
        rows, n = [], max(4, round(mw * 6.5))
        for i in range(n):
            t = (i + 0.5) / n * 1.7 - 0.85
            z = mh * math.sqrt(1 - t * t)
            for s, long in ((1, 0.52), (-1, 0.36)):
                if s < 0 and i % 2:
                    continue
                q = base.front(mx + t * mw, mz + s * z * 0.97, -0.07)
                rows.append((q, q + V((0, -0.02, -s * mh * long * (1.15 if i % 2 else 0.85))), 0.4 * mw * 1.7 / n))
        teeth(rows)
        ball("lingua", mc + V((0, 0.22 * size, -mh * 0.62)), (mw * 0.55, 0.5 * size, mh * 0.34), flat("ff7f96", coat=0.6))
    elif mouth and mouth[0] != "o":
        kind, mx, mz, mw, mh = mouth
        line = {"sorriso": (1, 0.1, -0.3, 0.1, 1), "storta": (-0.5, 0.3, -0.3, 0.4, -0.4), "broncio": (-1, 0, 0.35, 0, -1)}[kind]
        pts = [(*solid.front(mx + (i / 2 - 1) * mw, mz + z * mh, 0.0), 0.05 * size) for i, z in enumerate(line)]
        tube("bocca", pts, flat(INK))
        for u in (-0.55, 0.55):
            q = solid.front(mx + u * mw, mz + line[1] * mh * 0.8)
            up = 1 if kind == "broncio" else -1
            teeth([(q - V((0, 0, up * 0.03)), q + V((0, -0.04, up * 0.27 * size)), 0.1 * size)])
    return solid


MOUTHS = {  # tipo, mezza larghezza e mezza altezza per un'auto larga 1, quanto sotto gli occhi
    "urlo": ("grande", 0.3, 0.19), "denti": ("grande", 0.27, 0.095), "gola": ("grande", 0.36, 0.25),
    "riso": ("sorriso", 0.27, 0.07), "muso": ("broncio", 0.24, 0.06), "boh": ("storta", 0.22, 0.06), "oh": ("o", 0.085, 0.085),
}


def wheel(at, r=0.55, wide=0.42, cap="fff1d2", rot=(0, 0, 0)):
    """Una ruota con l'asse lungo x."""
    t = empty(at, rot)
    lathe("gomma", [(r * 0.5, -wide / 2), (r * 0.86, -wide / 2), (r, -wide * 0.28), (r, wide * 0.28), (r * 0.86, wide / 2), (r * 0.5, wide / 2)], flat(RUBBER, coat=0.2), rot=(0, 90, 0), seg=32, parent=t)
    for s in (-1, 1):
        lathe("cerchio", [(0, wide * 0.36), (r * 0.3, wide * 0.42), (r * 0.62, wide * 0.4), (r * 0.62, 0), (0, 0)], flat(cap, coat=0.7), rot=(0, 90 * s, 0), seg=28, parent=t)
        for i in range(5):
            a = i * math.tau / 5
            ball("bullone", (s * wide * 0.43, math.cos(a) * r * 0.4, math.sin(a) * r * 0.4), r * 0.08, flat(DARK)).parent = t
    return t


# carrozzerie: parti (centro, misure, squadratura, stretta in cima) per un'auto larga e lunga 1, z in unità
BODIES = {
    "tonda": dict(hull=[((0, 0, 1.12), (0.5, 0.5, 0.78), 3.4, 0.1)], cabin=((0, 0.1, 2.12), (0.41, 0.3, 0.85), 3.4, 0.25), top=1.75),
    "utilitaria": dict(hull=[((0, 0, 1.1), (0.5, 0.5, 0.72), 5, 0.06)], cabin=((0, 0.12, 2.25), (0.45, 0.34, 0.95), 5, 0.22), top=1.68),
    "berlina": dict(hull=[((0, 0, 1.02), (0.5, 0.5, 0.62), 5, 0.06)], cabin=((0, 0.08, 1.95), (0.42, 0.27, 0.78), 4.5, 0.34), top=1.52),
    "furgone": dict(hull=[((0, 0.03, 1.75), (0.5, 0.47, 1.42), 6, 0.06), ((0, 0, 0.95), (0.5, 0.5, 0.55), 5, 0)], cabin=None, top=1.6),
    "bolide": dict(hull=[((0, 0, 0.82), (0.5, 0.5, 0.46), 4, 0.15), ((0, 0.12, 1.1), (0.44, 0.34, 0.5), 3.5, 0.2)], cabin=((0, 0.12, 1.55), (0.33, 0.22, 0.6), 3.4, 0.35), top=1.18),
    "spider": dict(hull=[((0, 0, 1.08), (0.5, 0.5, 0.66), 4.2, 0.08)], cabin=None, top=1.6),
    "camion": dict(hull=[((0, -0.16, 1.9), (0.5, 0.3, 1.5), 6, 0.05), ((0, 0.12, 0.8), (0.46, 0.38, 0.35), 6, 0)], cabin=None, top=1.95),
}


def car(kind="utilitaria", color="rosso", eyes="fari", mouth="denti", right=None, left=None, more=(), w=2.9, l=3.9, pattern=None, wheels=0.56, cap="fff1d2",
        glass=GLASS, mirrors=True, bumper=True, plate=True, eye=0.17, eye_z=None, mouth_z=None, extra=(), tubes=(), **kw):
    """Un'automobile viva, col muso verso -Y e le ruote per terra. right e left: (x, y, z, tipo) valgono per chi
    guarda; eyes: "fari", "rana" (in cima al cofano), "uno", "tre", "storti", o l'elenco per `beast`."""
    b = BODIES[kind]
    parts = [((c[0], c[1] * l, c[2]), (s[0] * w, s[1] * l, s[2]), (0, 0, 0), 4, n, t) for c, s, n, t in b["hull"]]
    if b["cabin"]:
        c, s, n, t = b["cabin"]
        cc, cs = (0, c[1] * l, c[2]), (s[0] * w, s[1] * l, s[2])
        parts.append((cc, cs, (0, 0, 0), 4, n, t))
        block("parabrezza", (cc[0], cc[1], cc[2] + 0.1), (cs[0] * 0.84, cs[1] * 1.035, cs[2] * 0.7), flat(glass, coat=0.8), n=n + 1, taper=t)
        for q in (-0.47, 0.47):
            block("finestrino", (cc[0], cc[1] + q * cs[1], cc[2] + 0.1), (cs[0] * 1.03, cs[1] * 0.38, cs[2] * 0.62), flat(glass, coat=0.8), n=n + 1, taper=t)
    elif kind in ("furgone", "camion"):
        c, s, n, t = b["hull"][0]
        z = c[2] + s[2] * 0.42
        block("parabrezza", (0, c[1] * l, z), (s[0] * w * 0.84, s[1] * l * 1.02, s[2] * 0.33), flat(glass, coat=0.8), n=7)
        block("finestrino", (0, c[1] * l - s[1] * l * 0.45, z), (s[0] * w * 1.015, s[1] * l * 0.36, s[2] * 0.33), flat(glass, coat=0.8), n=7)
    parts += list(extra)
    top = eye_z or b["top"]
    r = eye * w
    looks = {"fari": ((-0.32 * w, top - r * 0.55, r), (0.32 * w, top - r * 0.55, r)), "rana": ((-0.27 * w, -0.33 * l, top + r * 0.72, r * 1.1, None), (0.27 * w, -0.33 * l, top + r * 0.72, r * 1.1, None)),
             "uno": ((0, -0.4 * l, top + 0.12, r * 1.6, None),), "tre": ((-0.33 * w, top - r * 0.5, r * 0.85), (0, -0.36 * l, top + r * 0.55, r, None), (0.33 * w, top - r * 0.5, r * 0.85)),
             "storti": ((-0.3 * w, top - r * 0.45, r * 0.8), (0.24 * w, -0.4 * l, top + r * 0.1, r * 1.4, None))}
    open_ = kw.get("open_", 0.85)
    eyes = [e if e[-1] is not None else (*e[:-1], 0.12 if open_ == "dorme" else open_) for e in (looks[eyes] if isinstance(eyes, str) else eyes)]
    if isinstance(mouth, str):
        mk, mw, mh = MOUTHS[mouth]
        mouth = (mk, 0, mouth_z or max(0.42 + mh * w, top - r * 1.55 - mh * w * 0.55), mw * w, mh * w)
    shoulder = lambda s, z=0.0: (s * w * 0.46, -l * 0.27, min(top * 0.72, 1.5) + z)  # noqa: E731
    hands = [(h[:3], h[3], shoulder(s), *h[4:]) for s, h in ((1, right), (-1, left)) if h]
    hands += [(h[:3], h[3], shoulder(1 if h[0] > 0 else -1, h[4] if len(h) > 4 else 0)) for h in more]
    solid = beast(parts, tubes, color, eyes, mouth, hands, pattern, **kw)
    if wheels:
        for s in (-1, 1):
            for y in (-0.3, 0.31):
                wheel((s * w * 0.47, y * l, wheels), wheels, 0.46, cap)
    if bumper:
        y = -0.5 * l
        tube("paraurti", [(-0.5 * w, y + 0.35, 0.42, 0.1), (-0.4 * w, y - 0.02, 0.42, 0.13), (0, y - 0.1, 0.42, 0.13), (0.4 * w, y - 0.02, 0.42, 0.13), (0.5 * w, y + 0.35, 0.42, 0.1)], flat(STEEL, coat=0.8))
    if plate:
        box("targa", (0.62, 0.06, 0.2), flat(WHITE), (0, -0.5 * l - 0.24, 0.42), bevel=0.02)
        for i in range(4):
            box("cifra", (0.06, 0.04, 0.1), flat(INK), (-0.18 + i * 0.12, -0.5 * l - 0.27, 0.42), bevel=0.005)
    if mirrors and b["cabin"]:
        c, s = b["cabin"][:2]
        for q in (-1, 1):
            ball("specchietto", (q * (s[0] * w + 0.22), c[1] * l - s[1] * l * 0.75, c[2] - 0.28), (0.2, 0.12, 0.15), flat(monsters.COLORS[color][0], coat=0.6))
    return solid


def dummy(at, color, rot=0, size=1.0, kind="berlina"):
    """Un'auto parcheggiata qualunque, senza faccia."""
    b = BODIES[kind]
    with posed(at, (0, 0, rot), size):
        for c, s, n, t in b["hull"] + ([b["cabin"]] if b["cabin"] else []):
            block("auto", (0, c[1] * 3.9, c[2]), (s[0] * 2.7, s[1] * 3.9, s[2]), flat(color, coat=0.5), n=n, taper=t)
        if b["cabin"]:
            c, s, n, t = b["cabin"]
            block("vetro", (0, c[1] * 3.9, c[2] + 0.1), (s[0] * 2.7 * 0.84, s[1] * 3.9 * 1.035, s[2] * 0.7), flat("5f7fa8", coat=0.6), n=n + 1, taper=t)
        for q in (-1, 1):
            ball("faro", (q * 0.85, -1.9, b["top"] - 0.35), (0.26, 0.12, 0.2), flat("fff2a0", coat=0.6))
            for y in (-1.2, 1.2):
                wheel((q * 1.27, y, 0.5), 0.5, 0.4, STEEL)
        box("targa", (0.6, 0.06, 0.2), flat(WHITE), (0, -1.98, 0.5), bevel=0.02)


def stripes(color, step_=0.7, tilt=0.0, share=0.0):
    return lambda p, n: color if math.sin((p.z + p.x * tilt) * math.tau / step_) > share else None


def spots(color, scale=1.5, seed=2, cut=0.22):
    return lambda p, n: color if noise.noise(p * scale + V((seed * 3.1, 0, 0))) > cut else None


def band(color, width=0.32, gap=0.0):
    """Le due righe da corsa lungo il cofano."""
    return lambda p, n: color if gap < abs(p.x) < width + gap else None


def low(color, z=1.05):
    return lambda p, n: color if p.z < z else None


def cone_beast(color="arancio", h=3.4, r=1.0, eyes=((-0.32, 1.75, 0.34), (0.32, 1.75, 0.34)), mouth=("grande", 0, 1.05, 0.5, 0.24), right=None, left=None, bend=(0, 0), white="fffaf0", base=1.25, more=(), **kw):
    """Un cono stradale vivo: bend sposta la punta. Le mani partono dai fianchi."""
    bx, by = bend
    axis = [(0, 0, 0.16, r * 0.3), (0, 0, 0.3, r), (bx * 0.12, by * 0.12, h * 0.38, r * 0.74), (bx * 0.45, by * 0.45, h * 0.72, r * 0.42), (bx, by, h, r * 0.2)]
    parts = [((0, 0, 0.16), (base, base, 0.17), (0, 0, 0), 4, 7, 0.05)] if base else []
    hands = [(p[:3], p[3], (s * r * 0.72, -0.1, h * 0.36), *p[4:]) for s, p in ((1, right), (-1, left)) if p]
    hands += [(p[:3], p[3], ((1 if p[0] > 0 else -1) * r * 0.72, -0.1, h * 0.36)) for p in more]

    def pattern(p, n):
        t = (p.z - 0.3) / h
        if abs(p.x) > r * 1.15 and p.z > 0.35:
            return None
        return white if 0.13 < t < 0.24 or 0.62 < t < 0.78 else None
    return beast(parts, [axis], color, eyes, mouth, hands, kw.pop("pattern", pattern), **kw)


def meter_beast(color="blu", h=4.2, mouth="denti", right=None, left=None, w=0.95, eyes=None, bend=0.0, **kw):
    """Un parchimetro vivo: palo, testa tonda in cima, fessura per bocca. bend piega il palo."""
    z = h - 1.05
    parts = [((bend, 0, z), (w, 0.55, 0.95), (0, 0, 0), 4, 4, -0.12), ((bend, 0, z + 0.85), (w * 1.02, 0.55, 0.5)), ((0, 0, 0.12), (0.75, 0.6, 0.16), (0, 0, 0), 4, 4, 0.2)]
    tubes = [[(0, 0, 0.1, 0.3), (bend * 0.2, 0, z * 0.4, 0.24), (bend * 1.0, 0, z, 0.3)]]
    mk, mw, mh = MOUTHS[mouth]
    eyes = eyes or ((-0.42 + bend, z + 0.55, 0.36), (0.42 + bend, z + 0.55, 0.36))
    hands = [(p[:3], p[3], (bend * 0.8 + s * 0.35, -0.05, z - 0.75), *p[4:]) for s, p in ((1, right), (-1, left)) if p]
    pole = lambda p, n: DARK if p.z < z - 0.95 and abs(p.x - bend * 0.6) < 0.8 and abs(p.y) < 0.7 else None  # noqa: E731
    return beast(parts, tubes, color, eyes, (mk, bend, z - 0.35, mw * 2.3, mh * 2.3), hands, kw.pop("pattern", pole), **kw)


def paper_beast(color="panna", h=3.2, w=1.05, ink="e2382e", eyes=None, mouth="urlo", right=None, left=None, lean=0.0, legs=((-0.45, -0.1), (0.45, -0.1)), **kw):
    """Un foglietto vivo, grattino o multa: la striscia colorata in cima, le righe del testo e il codice a barre in fondo."""
    z = 0.75 + h / 2
    parts = [((0, 0, z), (w, 0.16, h / 2), (0, 0, 0), 4, 9)]
    tubes = []
    for s, (x, y) in zip((-1, 1), legs):
        tubes.append([(s * w * 0.45, 0, 0.95, 0.15), ((s * w * 0.45 + x) / 2, -0.12, 0.6, 0.14), (x, y + 0.1, 0.2, 0.14)])
        parts.append(((x, y - 0.12, 0.16), (0.26, 0.42, 0.18)))
    hands = [(p[:3], p[3], (s * w * 0.92, 0, z - 0.1), *p[4:]) for s, p in ((1, right), (-1, left)) if p]
    mk, mw, mh = MOUTHS[mouth]
    eyes = eyes or ((-0.4 * w, z + 0.2 * h, 0.34 * w), (0.4 * w, z + 0.2 * h, 0.34 * w))

    def pattern(p, n):
        return ink if p.z > z + h * 0.4 and abs(p.x) < w * 1.05 and abs(p.y) < 0.4 else None
    s = beast(parts, tubes, color, eyes, (mk, 0, z - 0.04 * h, mw * w * 2, mh * w * 2), hands, pattern, **kw)
    for i in range(9):
        q = 0.03 + 0.03 * (i * 7 % 3)
        box("barra", (q, 0.03, h * 0.11), flat(INK), (-w * 0.66 + i * w * 0.165, -0.17, z - h * 0.4), bevel=0.003)
    return s


def scooter(color="rosso", eye=0.5, mouth="denti", right=None, left=None, w=1.15, cap="fff1d2", bars=True, eyes=None, **kw):
    """Un motorino vivo, faro in mezzo al manubrio per occhio. Muso verso -Y."""
    parts = [((0, -0.95, 1.6), (w * 0.62, 0.2, 0.95), (-14, 0, 0), 4, 3.4, 0.1), ((0, 0, 0.72), (w * 0.42, 1.1, 0.14), (0, 0, 0), 4, 5),
             ((0, 1.0, 1.25), (w * 0.5, 0.85, 0.58), (0, 0, 0), 4, 2.8), ((0, -1.05, 0.95), (w * 0.34, 0.62, 0.22)), ((0, -0.95, 2.75), (w * 0.52, 0.42, 0.42))]
    tubes = [[(0, -0.95, 1.4, 0.2), (0, -0.85, 2.7, 0.2)]]
    mk, mw, mh = MOUTHS[mouth]
    eyes = eyes or ((0, -1.12, 2.85, eye, kw.get("open_", 0.85) if kw.get("open_") != "dorme" else 0.12),)
    hands = [(p[:3], p[3], (s * w * 0.5, -0.8, 1.9), *p[4:]) for s, p in ((1, right), (-1, left)) if p]
    s = beast(parts, tubes, color, eyes, (mk, 0, 1.72, mw * w * 1.6, mh * w * 1.7), hands, **kw)
    if bars:
        tube("manubrio", [(-1.05, -0.55, 3.0, 0.08), (-0.5, -0.85, 2.85, 0.08), (0.5, -0.85, 2.85, 0.08), (1.05, -0.55, 3.0, 0.08)], flat(STEEL, coat=0.8))
        for q in (-1, 1):
            tube("manopola", [(q * 1.0, -0.58, 2.99, 0.13), (q * 1.32, -0.4, 3.07, 0.13)], flat(RUBBER), per=2)
            tube("stelo", [(q * 0.75, -0.7, 2.95, 0.04), (q * 1.0, -0.72, 3.55, 0.04)], flat(STEEL), per=2, seg=8)
            ball("specchietto", (q * 1.02, -0.74, 3.65), (0.24, 0.07, 0.17), flat(GLASS, coat=0.9))
    block("sella", (0, 0.95, 1.9), (w * 0.42, 0.85, 0.17), flat("5a3a34", coat=0.3), n=3)
    for y in (-1.25, 1.2):
        wheel((0, y, 0.5), 0.5, 0.3, cap)
    return s


def cart(color="rosso", eyes=((-0.55, 2.75, 0.42), (0.55, 2.75, 0.42)), mouth="denti", right=None, left=None, **kw):
    """Un carrello del supermercato vivo: la griglia dietro, il muso davanti."""
    parts = [((0, -1.35, 2.15), (1.2, 0.16, 0.72), (8, 0, 0), 4, 5, -0.1)]
    mk, mw, mh = MOUTHS[mouth]
    hands = [(p[:3], p[3], (s * 1.05, -1.3, 2.0), *p[4:]) for s, p in ((1, right), (-1, left)) if p]
    s = beast(parts, (), color, eyes, (mk, 0, 1.95, mw * 2.4, mh * 2.1), hands, **kw)
    wire = flat(STEEL, coat=0.8)
    line = lambda a, b, r=0.045: tube("filo", [(*a, r), (*b, r)], wire, per=2, seg=8)  # noqa: E731
    for q in (-1, 1):
        for i in range(5):
            t = i / 4
            line((q * (1.0 + 0.2 * t), -1.3, 1.5 + t * 1.3), (q * (1.05 + 0.25 * t), 1.3, 1.5 + t * 1.5), 0.045 if i < 4 else 0.08)
        for i in range(7):
            y = -1.3 + i * 0.43
            line((q * 1.02, y, 1.5), (q * 1.27, y, 2.85 + 0.03 * i))
        line((q * 1.0, 1.2, 1.5), (q * 0.95, 1.3, 0.55), 0.07)
        line((q * 0.95, 1.3, 0.5), (q * 0.85, -1.2, 0.5), 0.07)
        line((q * 0.85, -1.2, 0.5), (q * 0.9, -1.2, 1.5), 0.07)
        line((q * 1.28, 1.3, 3.0), (q * 1.28, 1.65, 3.35), 0.07)
        for y in (-1.2, 1.3):
            wheel((q * 0.9, y, 0.25), 0.25, 0.18, "e2382e")
    for i in range(6):
        line((-1 + i * 0.4, -1.3, 1.5), (-1 + i * 0.4, 1.3, 1.5))
    line((-1.28, 1.65, 3.35), (1.28, 1.65, 3.35), 0.12)
    return s


# ---------------------------------------------------------------- oggetti

def cono(at, size=1.0, rot=(0, 0, 0), color="ff7a2e"):
    t = empty(at, rot, size)
    box("base", (1.0, 1.0, 0.12), flat(color, coat=0.3), (0, 0, 0.06), parent=t, bevel=0.04)
    r = lambda z: 0.4 - z * 0.24  # noqa: E731
    for a, b, c in ((0.1, 0.4, color), (0.4, 0.68, WHITE), (0.68, 0.95, color), (0.95, 1.15, WHITE), (1.15, 1.35, color)):
        lathe("cono", [(0, a), (r(a), a), (r(b), b), (0, b)], flat(c, coat=0.3), seg=32, parent=t)
    return t


def sheet(at, rot=(0, 0, 0), size=1.0, top="e2382e", paper=WHITE, parent=None, bar=True):
    """Una multa (striscia rossa) o un grattino (striscia blu), girato verso -Y."""
    t = empty(at, rot, size)
    t.parent = parent
    box("foglio", (0.8, 0.03, 1.2), flat(paper), parent=t, bevel=0.01)
    box("striscia", (0.8, 0.04, 0.24), flat(top), (0, -0.002, 0.48), parent=t, bevel=0.008)
    for q, w in enumerate((0.56, 0.42, 0.52)):
        box("riga", (w, 0.045, 0.05), flat("8a86a0"), (-0.3 + w / 2, -0.002, 0.2 - q * 0.15), parent=t, bevel=0.003)
    if bar:
        for i in range(7):
            box("barra", (0.03 + 0.02 * (i % 3), 0.045, 0.2), flat(INK), (-0.27 + i * 0.09, -0.002, -0.4), parent=t, bevel=0.003)
    return t


def ticket(at, rot=(0, 0, 0), size=1.0, parent=None):
    return sheet(at, rot, size, "3f86e8", "fff6dc", parent)


def volante(at, rot=(0, 0, 0), size=1.0, color="4a3a34"):
    t = empty(at, rot, size)
    tube("corona", [(math.cos(i * math.tau / 24) * 0.75, 0, math.sin(i * math.tau / 24) * 0.75, 0.1) for i in range(25)], flat(color, coat=0.5), per=3, seg=12).parent = t
    for a in (90, 210, 330):
        d = V((math.cos(math.radians(a)), 0, math.sin(math.radians(a))))
        tube("razza", [(*(d * 0.1), 0.08), (*(d * 0.72), 0.07)], flat(STEEL, coat=0.7), per=2, seg=10).parent = t
    ball("clacson", (0, -0.03, 0), (0.24, 0.12, 0.24), flat("e2382e", coat=0.7)).parent = t
    return t


def tromba(at, rot=(0, 0, 0), size=1.0, color="f7c23a", bulb="2c2838"):
    """La trombetta: la pera di gomma in fondo, la campana lungo +Z."""
    t = empty(at, rot, size)
    lathe("campana", [(0.0, 0.0), (0.12, 0.0), (0.13, 0.5), (0.2, 0.95), (0.42, 1.3), (0.66, 1.45), (0.62, 1.5), (0.3, 1.25), (0, 0.9)], flat(color, coat=0.9), parent=t)
    if bulb:
        ball("pera", (0, 0, -0.34), (0.36, 0.36, 0.42), flat(bulb, coat=0.5)).parent = t
    return t


def siren(at, size=1.0, color="ff8a1e", rot=(0, 0, 0)):
    t = empty(at, rot, size)
    lathe("base", [(0, 0), (0.42, 0), (0.42, 0.14), (0, 0.14)], flat(DARK, coat=0.4), parent=t)
    lathe("lampeggiante", [(0, 0.12), (0.34, 0.12), (0.34, 0.45), (0.2, 0.66), (0, 0.7)], flat(color, coat=0.9), parent=t)
    return t


def cap(at, size=1.0, rot=(0, 0, 0), color=WHITE, peak="2c3a6a"):
    """Il berretto del vigile."""
    t = empty(at, rot, size)
    lathe("fascia", [(0, 0), (0.62, 0), (0.64, 0.26), (0, 0.26)], flat(peak, coat=0.4), parent=t)
    lathe("berretto", [(0.6, 0.24), (0.95, 0.5), (0.9, 0.66), (0.4, 0.76), (0, 0.78)], flat(color, coat=0.2), parent=t)
    ball("visiera", (0, -0.55, 0.04), (0.52, 0.42, 0.07), flat("1d1a2a", coat=0.9), (14, 0, 0)).parent = t
    ball("stemma", (0, -0.78, 0.46), (0.17, 0.08, 0.17), flat("f7c23a", coat=0.9)).parent = t
    return t


def paddle(at, rot=(0, 0, 0), size=1.0):
    t = empty(at, rot, size)
    tube("manico", [(0, 0, -0.7, 0.08), (0, 0, 0.6, 0.08)], flat(WHITE), per=2).parent = t
    lathe("paletta", [(0, -0.05), (0.6, -0.05), (0.6, 0.05), (0, 0.05)], flat(WHITE, coat=0.4), (0, 0, 1.1), (90, 0, 0), parent=t)
    lathe("rosso", [(0, -0.07), (0.44, -0.07), (0.44, 0.07), (0, 0.07)], flat("e2382e", coat=0.4), (0, 0, 1.1), (90, 0, 0), parent=t)
    return t


def whistle(at, rot=(0, 0, 0), size=1.0):
    t = empty(at, rot, size)
    lathe("fischietto", [(0, -0.12), (0.2, -0.12), (0.2, 0.12), (0, 0.12)], flat(STEEL, coat=0.9), rot=(0, 90, 0), parent=t)
    box("becco", (0.16, 0.36, 0.12), flat(STEEL, coat=0.9), (0, 0.2, 0.12), parent=t, bevel=0.03)


def arrow(at, rot=(0, 0, 0), size=1.0, color="ff8a1e", glow=0, wide=1.0):
    """Una freccia piatta che punta a +X, girata verso -Y."""
    bm = bmesh.new()
    pts = [(-0.7, -0.2), (0.05, -0.2), (0.05, -0.5), (0.75, 0), (0.05, 0.5), (0.05, 0.2), (-0.7, 0.2)]
    f = [bm.verts.new((x, -0.08, z * wide)) for x, z in pts]
    b = [bm.verts.new((x, 0.08, z * wide)) for x, z in pts]
    bm.faces.new(f)
    bm.faces.new(b[::-1])
    for i in range(len(pts)):
        bm.faces.new((f[i], b[i], b[(i + 1) % len(pts)], f[(i + 1) % len(pts)]))
    o = k.link("freccia", k.mesh_of(bm), flat(color, glow=glow, coat=0.0 if glow else 0.4))
    o.data.shade_flat()
    o.scale = (size,) * 3
    return k.place(o, at, rot)


def sign(at, kind="freccia", h=3.6, size=1.0, angle=0, color="2f6fd0", tilt=0):
    """Un cartello stradale: freccia, auto, divieto, cuore, corona."""
    x, y, z = at
    t = empty(at, (0, tilt, 0))
    tube("palo", [(0, 0, 0, 0.09), (0, 0, h, 0.09)], flat("9aa2b8", coat=0.6), per=2, seg=12).parent = t
    s = empty((0, -0.14, h), (0, 0, 0), size)
    s.parent = t
    if kind == "divieto":
        lathe("disco", [(0, 0), (0.85, 0), (0.85, 0.08), (0, 0.08)], flat("e2382e", coat=0.4), rot=(90, 0, 0), parent=s)
        lathe("blu", [(0, 0), (0.62, 0), (0.62, 0.1), (0, 0.1)], flat("2f6fd0", coat=0.4), rot=(90, 0, 0), parent=s)
        for a in (45, -45):
            box("sbarra", (1.3, 0.05, 0.18), flat("e2382e"), (0, -0.12, 0), (0, a, 0), parent=s, bevel=0.01)
        return t
    box("bordo", (1.6, 0.08, 1.6), flat(WHITE, coat=0.3), parent=s, bevel=0.06)
    box("cartello", (1.42, 0.08, 1.42), flat(color, coat=0.4), (0, -0.03, 0), parent=s, bevel=0.05)
    white = flat(WHITE)
    if kind == "freccia":
        arrow((0, -0.08, 0), (0, angle, 0), 0.8, WHITE).parent = s
    elif kind == "corona":
        box("base", (0.9, 0.05, 0.2), flat("ffd23a"), (0, -0.09, -0.3), parent=s, bevel=0.01)
        for q in (-0.36, 0, 0.36):
            tube("punta", [(q, -0.09, -0.25, 0.17), (q * 1.15, -0.09, 0.32, 0.03)], flat("ffd23a"), per=2, seg=8, squash=1).parent = s
            ball("gemma", (q * 1.15, -0.1, 0.4), 0.09, flat("e2382e")).parent = s
    elif kind == "auto":
        box("scocca", (1.0, 0.05, 0.3), white, (0, -0.09, -0.12), parent=s, bevel=0.02)
        box("tetto", (0.6, 0.05, 0.3), white, (0, -0.09, 0.14), parent=s, bevel=0.02)
        for q in (-0.28, 0.28):
            ball("ruota", (q, -0.1, -0.32), (0.15, 0.05, 0.15), white).parent = s
    return t


def striped_pole(at, rot, length, r=0.13, parent=None):
    """L'asta a strisce della sbarra, lungo +X dal perno."""
    t = empty(at, rot)
    t.parent = parent
    n = max(2, round(length / 0.62))
    for i in range(n):
        tube("asta", [(i * length / n, 0, 0, r), ((i + 1) * length / n, 0, 0, r)], flat("e2382e" if i % 2 else WHITE, coat=0.4), per=2, seg=14).parent = t
    return t


def barrier(at, angle=0, length=5.0, color="ffc933"):
    """La sbarra: la colonnina e l'asta, alzata di `angle` gradi."""
    x, y, z = at
    box("colonnina", (0.8, 0.7, 1.9), flat(color, coat=0.4), (x, y, z + 0.95), bevel=0.08)
    box("cappello", (0.95, 0.85, 0.16), flat(DARK), (x, y, z + 1.95), bevel=0.05)
    for i in range(3):
        box("striscia", (0.82, 0.04, 0.16), flat(INK), (x, y - 0.35, z + 0.4 + i * 0.35), (0, 24, 0), bevel=0.005)
    ball("perno", (x, y - 0.45, z + 1.55), 0.2, flat(DARK, coat=0.6))
    striped_pole((x, y - 0.5, z + 1.55), (0, -angle, 0), length)


def light(at, lit=0, size=1.0, pole=3.6, rot=(0, 0, 0)):
    """Un semaforo: lit 0 rosso, 1 giallo, 2 verde, -1 spento."""
    t = empty(at, rot, size)
    if pole:
        tube("palo", [(0, 0, 0, 0.12), (0, 0, pole, 0.12)], flat("4a5068", coat=0.4), per=2).parent = t
    box("semaforo", (1.0, 0.7, 2.5), flat("3a4058", coat=0.4), (0, 0, pole + 1.2), parent=t, bevel=0.12)
    for i, (on, off) in enumerate((("ff4a3a", "7a2c38"), ("ffd23a", "7a5c2c"), ("5af07a", "2c5c48"))):
        z = pole + 1.95 - i * 0.75
        lathe("luce", [(0, 0), (0.29, 0), (0.24, 0.1), (0, 0.14)], flat(on if i == lit else off, glow=1 if i == lit else 0), (0, -0.35, z), (90, 0, 0), seg=28, parent=t)
        lathe("paraluce", [(0.33, 0.24), (0.33, 0.5), (0.28, 0.5), (0.28, 0.24)], flat("3a4058"), (0, -0.1, z), (90, 0, 0), seg=28, parent=t)
    return t


def waves(at, angle, n=3, r=0.5, gap=0.38, wide=0.5, color="ffffff", thick=0.06):
    """Gli archi del suono che esce da `at` verso `angle`."""
    x, y, z = at
    for i in range(n):
        q = r + i * gap
        tube("onda", [(x + q * math.cos(math.radians(angle) + a), y, z + q * math.sin(math.radians(angle) + a), thick) for a in (-wide, -wide / 2, 0, wide / 2, wide)], flat(color, glow=1), seg=8)


def drops(spots_, size=1.0, color="8fdcff"):
    for x, y, z in spots_:
        tube("goccia", [(x, y, z + 0.26 * size, 0.01), (x, y, z + 0.08 * size, 0.07 * size), (x, y, z, 0.1 * size)], flat(color, coat=0.9), per=4, seg=12)


def puff(at, size=1.0, color="f2f0fa", seed=1):
    rng = random.Random(seed)
    x, y, z = at
    for i in range(6):
        a = i * math.tau / 6
        ball("fumo", (x + math.cos(a) * 0.4 * size, y + rng.uniform(-0.1, 0.2), z + math.sin(a) * 0.3 * size), rng.uniform(0.3, 0.45) * size, flat(color))
    ball("fumo", (x, y - 0.1, z), 0.45 * size, flat(color))


def wind(rows, color="ffffff", y=-1.4):
    """Le linee della corsa: (x da, x a, z)."""
    for a, b, z in rows:
        tube("scia", [(a, y, z, 0.05), (b, y, z, 0.05)], flat(color, glow=1), per=2, seg=6)


def heart(at, size=1.0, color="ff4a6a", rot=(0, 0, 0)):
    t = empty(at, rot, size)
    red = flat(color, coat=0.7)
    for s in (-1, 1):
        tube("cuore", [(0, 0, -0.42, 0.06), (s * 0.2, 0, -0.1, 0.24), (s * 0.22, 0, 0.14, 0.27)], red).parent = t


def cloud(at, s=1.0, color="ffffff"):
    x, y, z = at
    for dx, r in ((-0.9, 0.55), (0, 0.8), (0.9, 0.6)):
        ball("nuvola", (x + dx * s, y, z + r * 0.3 * s), r * s, flat(color, glow=1))


def wrench(at, rot=(0, 0, 0), size=1.0):
    t = empty(at, rot, size)
    steel = flat(STEEL, coat=0.9)
    tube("chiave", [(0, 0, -0.8, 0.12), (0, 0, 0.7, 0.12)], steel, per=2, squash=0.6).parent = t
    for s in (-1, 1):
        tube("ganascia", [(0, 0, 0.6, 0.13), (s * 0.28, 0, 0.85, 0.12), (s * 0.24, 0, 1.2, 0.08)], steel).parent = t


# ---------------------------------------------------------------- i luoghi

SKY = {"giorno": "8fd2f0", "tramonto": "ffb37a", "notte": "26306e", "alba": "ffc9d8", "menta": "b8ecd8"}


@contextlib.contextmanager
def no_shadow():
    """Soffitti e rampe coprirebbero il sole: quello che si crea qui dentro non fa ombra."""
    before = set(bpy.context.scene.objects)
    yield
    for o in bpy.context.scene.objects:
        if o not in before:
            o.visible_shadow = False


def outdoors(time="giorno", clouds=((-2.9, 9.4, 1.3), (3.4, 11.0, 1.1))):
    box("cielo", (70, 0.1, 50), flat(SKY[time], glow=1), (0, 24, 14), bevel=0.01)
    if time == "notte":
        ball("luna", (3.6, 23, 12.2), 1.4, flat("ffe88a", glow=1))
        rng = random.Random(6)
        for _ in range(16):
            ball("stella", (rng.uniform(-8, 8), 23.5, rng.uniform(7, 17)), rng.uniform(0.08, 0.15), flat("fffaf0", glow=1))
    else:
        if time == "tramonto":
            ball("sole", (2.6, 23.4, 7.4), 2.1, flat("fff0a0", glow=1))
        for x, z, s in clouds:
            cloud((x * 1.7, 23, z), s * 1.6, "fff0e0" if time == "tramonto" else "ffffff")


def asphalt(color="8b90a8", lines=(-2.6, 2.6), near=-4.5, far=2.6, line=WHITE):
    """Il piazzale; lines: a che x stanno le strisce del posto."""
    box("asfalto", (60, 60, 0.2), flat(color), (0, 8, -0.1), bevel=0.01)
    for x in lines:
        box("striscia", (0.16, far - near, 0.03), flat(line), (x, (far + near) / 2, 0.01), bevel=0.005)
    rng = random.Random(3)
    for _ in range(16):
        ball("macchia", (rng.uniform(-3.4, 3.4), rng.uniform(-3.6, 2.4), 0.0), (rng.uniform(0.06, 0.2), rng.uniform(0.05, 0.12), 0.015), flat("747a94"))


def skyline(colors, y=17, seed=4, low_=3, high=9, lit=0.35, glow_color="ffe27a", x0=-14):
    rng = random.Random(seed)
    for i in range(12):
        h, x = rng.uniform(low_, high), x0 + i * 2.6
        box("palazzo", (2.5, 1.0, h), flat(rng.choice(colors)), (x, y + rng.uniform(-0.6, 0.6), h / 2), bevel=0.02)
        for j in range(int(h / 1.3)):
            for q in (-0.6, 0.6):
                on = rng.random() < lit
                box("finestra", (0.6, 0.1, 0.7), flat(glow_color if on else "5f8fb8", glow=1 if on else 0), (x + q, y - 1.15, 0.9 + j * 1.3), bevel=0.01)


def tree(at, s=1.0, color="4fae5c"):
    x, y, z = at
    tube("tronco", [(x, y, z, 0.2 * s), (x, y, z + 1.6 * s, 0.14 * s)], flat("8c5a34"), per=2)
    for dx, dz, r in ((0, 2.5, 0.95), (-0.6, 2.0, 0.65), (0.6, 2.0, 0.65), (0.1, 1.8, 0.7)):
        ball("chioma", (x + dx * s, y, z + dz * s), r * s, flat(color))


def strada(time="giorno", seed=1, meters=True, colors=("f0a878", "ffd58a", "9fd0b8", "e88a8a", "b8a8e0")):
    """La strada del centro: negozi con le tende, il marciapiede, la riga gialla."""
    outdoors(time)
    night = time == "notte"
    asphalt("6a6f94" if night else "8b90a8", lines=())
    box("marciapiede", (40, 2.6, 0.32), flat("9a94b8" if night else "d8cfc4"), (0, 3.9, 0.12), bevel=0.05)
    box("riga", (40, 0.16, 0.03), flat("ffd23a"), (0, 2.2, 0.01), bevel=0.005)
    rng = random.Random(seed)
    order = list(colors)
    rng.shuffle(order)
    for i, x in enumerate((-7.0, -3.4, 0.2, 3.8, 7.4)):
        h = rng.uniform(6.8, 9.5)
        c = order[i % len(order)]
        box("casa", (3.55, 1.0, h), flat(c), (x, 5.9, h / 2), bevel=0.02)
        box("cornicione", (3.7, 1.3, 0.24), flat(WHITE), (x, 5.8, h), bevel=0.04)
        box("vetrina", (2.5, 0.1, 1.7), flat("ffe8a0" if night else "9fdcf0", glow=1 if night else 0, coat=0.0 if night else 0.6), (x, 5.36, 1.35), bevel=0.03)
        t = empty((x, 5.1, 2.75), (28, 0, 0))
        awn = rng.choice(["e2483c", "2f8f7a", "3f78d5", "e88a2a"])
        for q in range(6):
            box("tenda", (0.48, 1.0, 0.08), flat(awn if q % 2 else WHITE), (-1.2 + q * 0.48, 0, 0), parent=t, bevel=0.02)
        for q in (-0.85, 0.85):
            for z in (4.5, 6.5):
                on = rng.random() < 0.4
                box("telaio", (1.0, 0.1, 1.3), flat(WHITE), (x + q, 5.38, z), bevel=0.02)
                box("vetro", (0.76, 0.1, 1.06), flat("ffe27a" if on and night else "5f8fb8", glow=1 if on and night else 0), (x + q, 5.32, z), bevel=0.02)
    if meters:
        for x in (-3.3, 3.5):
            tube("palo", [(x, 3.1, 0.2, 0.08), (x, 3.1, 1.9, 0.08)], flat(DARK), per=2)
            block("parchimetro", (x, 3.1, 2.25), (0.36, 0.25, 0.45), flat("e2483c", coat=0.5), n=3)
            ball("quadrante", (x, 2.85, 2.4), (0.24, 0.05, 0.2), flat(WHITE))


@no_shadow()
def multipiano(color="ffc933", floor="9a9fb6", cars=True, low_=False, night=False):
    """Dentro il parcheggio multipiano: soffitto basso, colonne a strisce, neon, la città dalla finestra."""
    outdoors("notte" if night else "giorno", clouds=((-1.5, 7.2, 0.8), (1.6, 8.4, 0.7)))
    skyline(["5a4a8a", "6a5a9a"] if night else ["a9b8dc", "c0c8e6", "98a8d4"], y=19, low_=3, high=6.5)
    asphalt(floor, lines=(-2.7, 2.7), far=5.2)
    zc = 5.6 if low_ else 7.6
    concrete, shade = flat("c8c4d4"), flat("a29db8")
    box("parapetto", (30, 0.4, 1.7), concrete, (0, 6.0, 0.85), bevel=0.03)
    box("fascia", (30, 0.05, 0.4), flat(color), (0, 5.78, 1.25), bevel=0.01)
    box("soffitto", (30, 18, 0.5), shade, (0, 1.0, zc + 0.25), bevel=0.02)
    for y in (-0.5, 3.0):
        box("trave", (30, 0.6, 0.55), concrete, (0, y + 2, zc - 0.2), bevel=0.03)
    for x in (-4.3, 4.3):
        box("colonna", (1.3, 1.3, zc), concrete, (x, 4.6, zc / 2), bevel=0.05)
        for i in range(4):
            box("striscia", (1.34, 1.34, 0.26), flat(color if i % 2 == 0 else INK), (x, 4.6, 0.5 + i * 0.26), bevel=0.01)
    for x in (-1.9, 1.9):
        box("neon", (0.28, 3.2, 0.12), flat("fffbe0", glow=1), (x, 0.6, zc - 0.1), bevel=0.03)
    pipe = flat("e2563a", coat=0.5)
    tube("tubo", [(-12, 3.6, zc - 0.65, 0.12), (12, 3.6, zc - 0.65, 0.12)], pipe, per=2)
    if cars:
        dummy((-4.3, 2.2, 0), "7f9fd0", 0, 0.75)
        dummy((4.4, 2.3, 0), "d08a9a", 0, 0.75, "utilitaria")


def terrazza(time="tramonto", rail=True, lines=(-2.7, 2.7)):
    """L'ultimo piano, all'aperto: il parapetto e la città sotto."""
    outdoors(time)
    night = time == "notte"
    asphalt("6f74a0" if night else "a49cb8", lines=lines, far=4.4)
    skyline(["4a3f80", "574a92"] if night else ["c97a8a", "b06a94", "d98f8a"] if time == "tramonto" else ["a9b8dc", "c0c8e6", "f0c8b0"], y=18, low_=2.5, high=6.6, lit=0.5 if time != "giorno" else 0.15)
    if rail:
        box("parapetto", (40, 0.45, 1.35), flat("8f88b8" if night else "e0d4d8"), (0, 5.2, 0.67), bevel=0.04)
        for i in range(-9, 10):
            box("banda", (0.7, 0.05, 0.36), flat("e2483c" if i % 2 else WHITE), (i * 0.7, 4.95, 0.9), bevel=0.005)
    for x in (-4.6, 4.6):
        tube("lampione", [(x, 4.6, 0, 0.1), (x, 4.6, 5.2, 0.08), (x * 0.93, 4.4, 5.8, 0.07), (x * 0.78, 4.2, 5.85, 0.07)], flat("4a5068"))
        ball("lampada", (x * 0.76, 4.2, 5.72), (0.36, 0.22, 0.16), flat("fff2a0", glow=1))


def ingresso(time="giorno", angle=62, booth=True, bar=True, at=(-2.35, 1.6, 0), length=5.2):
    """L'ingresso del parcheggio: la sbarra alzata, il gabbiotto, la siepe."""
    outdoors(time)
    asphalt("8b90a8" if time != "notte" else "6a6f94", lines=(-2.9, 2.9))
    skyline(["f0c8a0", "e8b0a0", "c8d0e8"] if time != "notte" else ["4a3f80", "574a92"], y=18, seed=9, low_=3, high=7)
    for i in range(16):
        ball("siepe", (-9 + i * 1.2, 7.5, 0.7), (0.95, 0.7, 0.95), flat("4fa86a" if i % 2 else "3f9460"))
    if booth:
        x, y = 3.0, 3.6
        box("gabbiotto", (2.1, 1.8, 3.2), flat("f2f0fa", coat=0.2), (x, y, 1.6), bevel=0.06)
        box("zoccolo", (2.16, 1.86, 1.1), flat("3f86e8"), (x, y, 0.55), bevel=0.05)
        box("vetro", (1.5, 0.1, 1.2), flat("8fd0e6", coat=0.7), (x, y - 0.9, 2.1), bevel=0.04)
        box("tetto", (2.6, 2.3, 0.26), flat("e2483c", coat=0.3), (x, y, 3.3), bevel=0.06)
    if bar:
        barrier(at, angle, length)


def riservato(wall="e8a07a", chains=True, symbol="corona", carpet=False, time="giorno"):
    """Il posto riservato: il muro, il cartello, le catenelle."""
    outdoors(time)
    asphalt("8b90a8", lines=(-2.6, 2.6), line="ffd23a")
    box("muro", (40, 0.5, 5.2), flat(wall), (0, 5.2, 2.6), bevel=0.03)
    box("cimasa", (40, 0.8, 0.3), flat(WHITE), (0, 5.15, 5.25), bevel=0.05)
    rng = random.Random(8)
    for _ in range(30):
        box("mattone", (0.8, 0.06, 0.32), flat("d58a66" if rng.random() < 0.5 else "f5bc98"), (round(rng.uniform(-6, 6)) * 0.95, 4.94, 0.6 + rng.randrange(11) * 0.4), bevel=0.02)
    for i in range(18):
        ball("edera", (rng.uniform(-7, -3.2) if i % 2 else rng.uniform(3.2, 7), 4.85, rng.uniform(3.2, 5.6)), (0.45, 0.25, 0.4), flat("4fa84a" if i % 3 else "3f8f4a"))
    if symbol:
        sign((2.55, 3.9, 0), symbol, 4.3, 1.15)
    if carpet:
        box("tappeto", (3.4, 9, 0.04), flat("d8344a"), (0, -0.4, 0.02), bevel=0.01)
        for x in (-1.55, 1.55):
            box("bordo", (0.14, 9, 0.05), flat("f7c23a"), (x, -0.4, 0.025), bevel=0.005)
    if chains:
        gold = flat("f7c23a", coat=0.8)
        for s in (-1, 1):
            for y in (3.0, 0.4):
                lathe("colonnina", [(0, 0), (0.32, 0), (0.32, 0.1), (0.08, 0.16), (0.08, 1.5), (0, 1.5)], gold, (s * 3.0, y, 0))
                ball("pomo", (s * 3.0, y, 1.58), 0.16, gold)
            tube("cordone", [(s * 3.0, 3.0, 1.4, 0.08), (s * 3.0, 1.7, 0.95, 0.09), (s * 3.0, 0.4, 1.4, 0.08)], flat("c8283c"))


def incrocio(time="giorno", lit=0, zebra=True, at=(2.75, 2.6, 0)):
    """L'incrocio col semaforo e le strisce pedonali."""
    outdoors(time)
    night = time == "notte"
    asphalt("6a6f94" if night else "8b90a8", lines=())
    skyline(["4a3f80", "574a92"] if night else ["f0a878", "ffd58a", "9fd0b8", "b8c8e8"], y=13, seed=2, low_=5, high=9.5, lit=0.5 if night else 0.1)
    box("marciapiede", (40, 3.4, 0.3), flat("9a94b8" if night else "d8cfc4"), (0, 9.5, 0.12), bevel=0.05)
    if zebra:
        for i in range(-5, 6):
            box("zebra", (0.62, 2.6, 0.03), flat(WHITE), (i * 1.2, 4.2, 0.01), bevel=0.005)
    if at:
        light(at, lit, 1.0, 3.4)


def autostrada(time="giorno", tilt=0):
    """La statale: guardrail, colline, la riga tratteggiata."""
    outdoors(time)
    box("prato", (70, 40, 0.2), flat("7fc05a" if time != "notte" else "3f6a70"), (0, 20, -0.12), bevel=0.01)
    for x, y, s, c in ((-7, 16, 6.0, "5fae5a"), (3, 18, 7.5, "72bd62"), (11, 16, 5.5, "4f9e58")):
        ball("collina", (x, y, -2.2), (s * 1.3, 2.0, s), flat(c))
    for x in (-6, 5.8):
        tree((x, 10, 0), 1.2)
    box("asfalto", (70, 12, 0.2), flat("80859e"), (0, -0.6, -0.08), bevel=0.01)
    for i in range(-5, 6):
        box("tratto", (1.5, 0.2, 0.03), flat(WHITE), (i * 2.6 + 0.6, -2.6, 0.03), bevel=0.005)
    box("riga", (70, 0.16, 0.03), flat("ffd23a"), (0, 3.6, 0.03), bevel=0.005)
    steel = flat("d0d6e4", coat=0.6)
    for z in (0.95, 1.25):
        tube("guardrail", [(-20, 4.4, z, 0.14), (20, 4.4, z, 0.14)], steel, per=2)
    for i in range(-5, 6):
        box("paletto", (0.2, 0.2, 1.3), steel, (i * 2.1, 4.6, 0.6), bevel=0.02)


def pista(time="menta", cones=((-2.7, 1.4), (2.7, 1.6), (-3.2, 3.4), (3.3, 3.6))):
    """Il piazzale della scuola guida: prato, bandierine, coni."""
    outdoors(time)
    box("prato", (70, 40, 0.2), flat("8fce6a"), (0, 26, -0.05), bevel=0.01)
    asphalt("9ba0ba", lines=())
    box("aiuola", (60, 8, 0.24), flat("7fc05a"), (0, 9.4, 0.02), bevel=0.02)
    for x, s in ((-5.6, 1.5), (-1.2, 1.2), (4.8, 1.6)):
        tree((x, 9, 0), s, "4fae5c" if s > 1.3 else "6abf5a")
    tube("filo", [(-9, 7, 6.6, 0.03), (0, 7, 5.6, 0.03), (9, 7, 6.6, 0.03)], flat(INK), seg=6)
    for i in range(-8, 9):
        x = i * 0.95
        z = 5.6 + (x / 9) ** 2 * 1.0
        o = lathe("bandierina", [(0.0, -0.75), (0.42, 0)], flat(["e2483c", "ffd23a", "3f86e8", "4fae5c"][i % 4]), (x, 7, z), seg=3)
        o.scale.y = 0.1
    for i in range(-3, 4):
        box("tratto", (0.16, 1.1, 0.03), flat(WHITE), (0.0, i * 1.9, 0.01), bevel=0.005)
    for x, y in cones:
        cono((x, y, 0), 0.9)


def deposito(time="giorno"):
    """Il deposito delle auto rimosse: la rete, le carcasse impilate, la gru."""
    outdoors(time)
    asphalt("a8927a" if time != "notte" else "6a628a", lines=())
    for x, colors in ((-4.6, ("c96a5a", "7f9fc0", "d8b060")), (4.6, ("8fae7a", "b88ac0"))):
        for i, c in enumerate(colors):
            dummy((x, 6.6, i * 1.75), c, 90 * (1 if i % 2 else -1), 0.85)
    tube("gru", [(-1.0, 14, 0, 0.35), (-1.0, 14, 11.5, 0.35)], flat("ffc933"), per=2)
    tube("braccio", [(-4.0, 14, 11.0, 0.3), (8, 14, 11.6, 0.25)], flat("ffc933"), per=2)
    tube("cavo", [(4.6, 14, 11.4, 0.05), (4.6, 14, 8.6, 0.05)], flat(INK), per=2)
    lathe("magnete", [(0, 0), (1.1, 0), (1.1, 0.4), (0.4, 0.7), (0, 0.7)], flat("e2483c"), (4.6, 14, 8.0))
    wire = flat("b8bccc")
    for i in range(-16, 17):
        for s in (-1, 1):
            tube("rete", [(i * 0.55 - s * 1.2, 4.6, 0, 0.018), (i * 0.55 + s * 1.2, 4.6, 2.6, 0.018)], wire, per=1, seg=5)
    for i in range(-4, 5):
        tube("palo", [(i * 2.2, 4.6, 0, 0.07), (i * 2.2, 4.6, 2.8, 0.07)], wire, per=2, seg=8)
    tube("palo", [(-12, 4.6, 2.65, 0.06), (12, 4.6, 2.65, 0.06)], wire, per=2, seg=8)


def spesa(time="giorno"):
    """Il piazzale del supermercato: la vetrina, le offerte, i carrelli in fila."""
    outdoors(time)
    asphalt("8b90a8", lines=(-2.7, 2.7), far=1.8)
    box("negozio", (40, 2, 6.4), flat("fff1d2"), (0, 7.4, 3.2), bevel=0.04)
    box("insegna", (40, 0.4, 1.3), flat("e2483c", coat=0.3), (0, 6.3, 5.7), bevel=0.05)
    for i in range(-3, 4):
        ball("mela", (i * 2.2, 6.0, 5.7), (0.42, 0.12, 0.4), flat(["ffd23a", "8fce5a"][i % 2], coat=0.5))
        ball("foglia", (i * 2.2 + 0.18, 5.96, 6.15), (0.2, 0.08, 0.1), flat("2f8a48"), (0, -30, 0))
    for i in range(-3, 4):
        box("vetrina", (2.5, 0.1, 3.0), flat("a9e0f0", coat=0.7), (i * 2.8, 6.36, 2.3), bevel=0.04)
        box("offerta", (1.0, 0.06, 1.2), flat(["ffd23a", "ff8ab0"][i % 2]), (i * 2.8 + 0.4, 6.28, 2.6), (0, 5 * (-1) ** i, 0), bevel=0.01)
    wire = flat("8f98b4", coat=0.7)
    for i in range(4):
        x, y = -4.4 + i * 0.55, 4.2
        for q in range(5):
            tube("carrello", [(x + q * 0.09, y - 0.6, 0.8 + q * 0.16, 0.03), (x + 1.2 + q * 0.03, y - 0.6, 0.8 + q * 0.16, 0.03)], wire, per=2, seg=6)
        tube("carrello", [(x, y - 0.6, 0.4, 0.04), (x + 0.4, y - 0.6, 1.5, 0.05), (x - 0.1, y - 0.6, 1.75, 0.06)], wire, per=2, seg=6)
        ball("ruota", (x + 0.1, y - 0.6, 0.18), 0.15, flat(RUBBER))
        ball("ruota", (x + 1.0, y - 0.6, 0.18), 0.15, flat(RUBBER))


def flame(at, rot=(0, 0, 0), size=1.0):
    """Una fiammata lungo +Z."""
    t = empty(at, rot, size)
    for c, r, h, y in (("ff5a2e", 0.5, 2.0, 0), ("ffb02e", 0.36, 1.5, -0.22), ("fff2a0", 0.22, 0.95, -0.4)):
        lathe("fiamma", [(0, 0), (r * 0.7, 0.05), (r, h * 0.3), (r * 0.6, h * 0.65), (0, h)], flat(c, glow=1), (0, y, 0), seg=20, parent=t)
    return t


def cape(top, bottom, color="e2382e", wide=1.0):
    """Un mantello che sventola da `top` a `bottom`."""
    a, b = V(top), V(bottom)
    bm = bmesh.new()
    prev = None
    for i in range(13):
        t = i / 12
        c = a.lerp(b, t) + V((0, math.sin(t * 8) * 0.16, math.sin(t * 6) * 0.2))
        ring = [bm.verts.new(c + V((0.1 * math.sin(q + t * 5), q * 0.35, q * 0.55)) * wide * (0.5 + 0.6 * t)) for q in (-1, -0.5, 0, 0.5, 1)]
        if prev:
            for q in range(4):
                bm.faces.new((prev[q], prev[q + 1], ring[q + 1], ring[q]))
        prev = ring
    o = k.link("mantello", k.mesh_of(bm), flat(color, coat=0.2))
    o.modifiers.new("s", "SOLIDIFY").thickness = 0.05


def wing(points, color, bones=(), bone="55506e"):
    """Un'ala di pipistrello piatta: il contorno (x, y, z) e a quali punti arrivano le ossa."""
    bm = bmesh.new()
    bm.faces.new([bm.verts.new(p) for p in points])
    o = k.link("ala", k.mesh_of(bm), flat(color, coat=0.3))
    o.data.shade_flat()
    o.modifiers.new("s", "SOLIDIFY").thickness = 0.08
    for i in bones:
        a, b = V(points[0]), V(points[i])
        tube("osso", [(*(a - V((0, 0.08, 0))), 0.1), (*(b - V((0, 0.08, 0))), 0.04)], flat(bone, coat=0.4), per=2, seg=8)


def view(target=(0, 0, 2.8), lens=68, eye_at=None, **kw):
    d = dict(target=target, lens=lens, **kw)
    if eye_at:
        d["eye_at"] = eye_at
    return d


# ---------------------------------------------------------------- le carte

def card_1():
    """Frogamino Senza Freccia: di qua. No, di là."""
    incrocio()
    yield
    with posed((0, 0, 0), (0, 0, 14)):
        car("tonda", "verde", "rana", "boh", (2.1, -1.6, 3.0, "punta"), (-2.1, -1.8, 2.7, "punta"), look=(0.6, -1, 0.1), pattern=low("panna", 0.8), iris="e2763a")
    arrow((-1.5, -1.2, 4.9), (0, 188, 0), 1.0)
    arrow((1.0, -1.2, 5.3), (0, -8, 0), 1.0)
    return view((0, 0, 3.0), 61)


def card_2():
    """Sgraccorello Senza Freccia: ha svoltato. Lo sa solo lui."""
    strada(seed=3)
    yield
    with posed((0.1, 0.2, 0.55), (0, -20, 38)):
        car("berlina", "rosa", "fari", "riso", None, (-2.3, -1.4, 2.5, "aperta"), look=(-0.5, -1, 0), open_=0.6, tilt=-10, pattern=band("panna"), iris="4fa84a")
    for x, z, s in ((2.0, 0.5, 1.0), (2.5, 1.2, 0.7), (1.3, 0.25, 0.7)):
        puff((x, 1.6, z), s, seed=int(x * 9))
    for y in (-1.2, 0.4):
        tube("gommata", [(-2.6, y - 1.6, 0.02, 0.09), (-0.6, y - 0.6, 0.02, 0.1), (2.0, y + 1.0, 0.02, 0.09)], flat(RUBBER), squash=0.2)
    return view((0, 0, 2.6), 70)


def card_3():
    """Frombapone del Posto Riservato: niente foto. Anzi sì, da questo lato."""
    riservato(carpet=True)
    yield
    with posed((0, 0.2, 0), (0, 0, -24)):
        car("berlina", "panna", "rana", "riso", (1.9, -1.7, 2.9, "aperta"), (-2.0, -1.4, 1.2, "presa"), open_=0.42, tilt=-14, iris="9a6cf0", cap="f7c23a", pattern=low("rosa", 0.75))
        for i in range(9):
            a = math.pi * i / 8
            ball("boa", (math.cos(a) * 1.35, 0.4 - math.sin(a) * 0.3, 3.0 + 0.15 * (i % 2) - math.sin(a) * 0.55), 0.36, flat("ff5aa0" if i % 2 else "ff8ac0"))
    for x, z in ((-1.9, 5.2), (0.3, 5.5)):
        strokes((x, -1.4, z), range(0, 360, 45), 0.16, 0.48, "fff6b0")
    return view((0, 0, 2.7), 65)


def card_4():
    """Gnoffo del Terzo Piano: soffre di vertigini. Al piano terra, pure."""
    terrazza("giorno", lines=())
    yield
    tube("lampione", [(1.15, -1.9, 0, 0.17), (1.15, -1.9, 7.2, 0.15)], flat("4a5068", coat=0.5), per=2)
    lathe("lanterna", [(0, 0), (0.4, 0), (0.62, 0.7), (0.2, 1.0), (0, 1.05)], flat("fff2a0", glow=1), (1.15, -1.9, 7.0))
    with posed((-0.65, 0.3, 2.3), (0, 12, 8), 0.9):
        car("tonda", "turchese", ((-0.85, 1.75, 0.55), (0.85, 1.75, 0.55)), ("storta", 0, 0.98, 0.6, 0.16), (1.75, -2.75, 2.5, "presa"), None, look=(0.55, -1, -0.3), pupil=0.3, open_=0.98, more=((1.8, -2.75, 1.4, "presa"),))
    drops(((-1.9, -1.4, 5.2), (1.9, -1.4, 5.4), (2.2, -1.4, 4.6)), 1.2)
    strokes((0, -1.6, 2.7), (180, 195, 165), 2.2, 2.55)
    return view((0, 0, 3.6), 66)


def card_5():
    """Patgatto della Sbarra Alzata: campione di limbo, categoria utilitarie."""
    ingresso(bar=False)
    yield
    for x in (-2.35, 2.35):
        box("colonnina", (0.5, 0.5, 3.0), flat("ffc933", coat=0.4), (x, 0.4, 1.5), bevel=0.08)
    striped_pole((-2.5, 0.0, 2.75), (0, 0, 0), 5.0, 0.15)
    with posed((0, -0.2, 0.25), (-20, 0, 0), (0.95, 0.95, 0.8)):
        car("spider", "arancio", "fari", "denti", (2.2, -1.0, 1.5, "aperta"), (-2.2, -1.0, 1.5, "aperta"), look=(0, -1, 0.7), pattern=stripes("giallo", 0.9), w=2.7, iris="4fa84a")
    drops(((-1.2, -2.2, 3.5), (1.4, -2.2, 3.6)), 1.2)
    notes(((-1.6, -1.2, 4.9, -10), (0.3, -1.2, 5.6, 12), (1.6, -1.2, 4.7, -6)))
    return view((0, 0, 2.7), 66)


def card_6():
    """Sgrambapone il Neopatentato: due coni, quattro minuti, otto preghiere."""
    pista(cones=((-3.2, 3.4), (3.3, 3.6)))
    yield
    cono((-1.95, -0.6, 0), 2.3, (0, 0, 8))
    cono((1.95, -0.6, 0), 2.3, (0, 0, -8))
    with posed((0, -0.3, 0), (0, 0, 0), 0.72):
        car("utilitaria", "lime", ((-0.75, 1.75, 0.6), (0.75, 1.75, 0.6)), ("storta", 0, 0.85, 0.75, 0.2), (0.45, -2.5, 0.62, "aperta"), (-0.45, -2.5, 0.62, "aperta"), pupil=0.22, open_=0.98, w=2.8)
    drops(((-1.0, -1.7, 3.0), (1.0, -1.7, 3.1), (0.1, -1.7, 3.5)), 1.1)
    strokes((0, -1.0, 1.0), (172, 188, -8, 8), 1.12, 1.4)
    return view((0, 0, 2.2), 78)


def card_7():
    """Trulabrax della Multa: più corre, più lei si avvicina."""
    strada("tramonto", seed=5)
    yield
    with posed((-0.4, -0.5, 0.35), (0, 9, -30), 0.92):
        car("utilitaria", "blu", "fari", "urlo", (1.9, -1.2, 3.3, "aperta"), (-2.0, -1.4, 3.2, "aperta"), look=(0.7, -1, 0.5), pupil=0.28, open_=0.98)
    with posed((1.35, 0.4, 4.0), (0, 16, -14), 0.62):
        paper_beast("panna", mouth="denti", open_=0.5, tilt=22, iris="e2382e", legs=((-0.5, -0.9), (0.6, -0.7)))
        for s in (-1, 1):
            k.feathers("ala", [((s * 1.0, 0.1, 2.6), (s, 0, 0.75 - i * 0.28), (0, -1, 0), 1.7 - i * 0.18, 0.28, lambda q: rgb("ffffff")) for i in range(5)], k.skin("ala"))
    puff((2.0, 0.6, 0.4), 0.8)
    wind(((1.4, 2.5, 1.2), (1.5, 2.6, 1.7)))
    return view((0, 0, 3.0), 68)


def card_8():
    """Frogabrax Senza Freccia: ancora nella scatola. Garanzia intatta."""
    strada(seed=8)
    yield
    with posed((0, 0.2, 0), (0, 0, 10), 0.92):
        car("furgone", "arancio", "storti", "riso", (1.0, -1.0, 4.35, "presa"), (-1.0, -1.0, 4.35, "presa"), open_=0.7, look=(0.15, -1, 0.5), iris="3f86e8", pattern=low("panna", 0.7), w=2.8)
    t = empty((0.05, -1.1, 4.55), (0, -5, 10), 1.35)
    box("scatola", (1.35, 0.6, 1.1), flat("9a6cf0", coat=0.4), parent=t, bevel=0.03)
    arrow((0, -0.33, 0), (0, 0, 0), 0.62, "ffd23a").parent = t
    box("nastro", (0.16, 0.63, 1.12), flat("fffaf0"), (-0.58, 0, 0), parent=t, bevel=0.01)
    return view((0, 0, 2.8), 70)


def card_9():
    """Tarunocchio il Neopatentato: taglia sbagliata, entusiasmo giusto."""
    pista()
    yield
    with posed((0, 0, 0), (0, 0, 16)):
        with posed((0, 0, 0), (0, 0, 0), 0.82):
            car("spider", "giallo", "fari", "muso", open_=0.35, w=3.0, l=3.6, look=(0, -1, 0.6))
        with posed((0, 0.2, 1.15)):
            b, face = mob(3.3, 2.5, "pera", "viola", 2, "riso", (0.8, -1.55, 1.0, "presa", 0.42), (-0.8, -1.55, 1.0, "presa", 0.42), legs=False, open_=0.9, spots="lime", iris="e2763a", head=("orecchie",))
        volante((0, -1.62, 2.1), (-25, 0, 0), 0.85)
        lathe("casco", [(0.95, -0.1), (0.98, 0.2), (0.72, 0.62), (0, 0.82)], flat("e2382e", coat=0.9), face.top(0, -0.2) + V((0, 0.2, 1.1)))
    return view((0, 0, 2.7), 70)


def card_10():
    """Spepone il Sorpassatore: a destra no, a sinistra no, allora sopra."""
    autostrada()
    yield
    with posed((-0.2, -0.4, 0), (0, 0, 20), 0.68):
        car("tonda", "verde", "rana", "boh", open_="dorme", pattern=spots("lime"), w=3.1)
    with posed((-0.15, -0.2, 3.4), (16, 14, 24), 0.76):
        car("bolide", "rosso", "fari", "urlo", (2.1, -1.6, 2.2, "aperta"), (-2.1, -1.2, 2.0, "aperta"), pattern=band("panna"), iris="ffb52e", w=3.0)
    wind(((-2.6, -1.9, 4.3), (-2.6, -1.7, 3.7)))
    zeds((-1.7, -1.4, 2.6), 0.8)
    return view((0, 0, 3.1), 70)


def card_11():
    """Morbitto della Multa: fischia anche alle nuvole parcheggiate male."""
    strada(seed=2)
    yield
    with posed((0, -0.2, 0), (0, 5, 8)):
        b, face = mob(4.2, 2.8, "uovo", "blu", 2, "oh", (2.0, -0.9, 3.6, "presa", 0.52), (-1.6, -1.2, 1.5, "presa", 0.42), open_=0.5, tilt=24, iris="e2382e", belly="fffaf0")
        for s in (-1, 1):
            ball("guancia", face.at(s * 0.52, -0.3, -0.18), 0.42, flat("6aa6f4", coat=0.6))
        whistle(face.at(0, -0.4, 0.28), (0, 0, 0), 1.3)
        cap(face.top(0, -0.16), 1.35, (6, -6, 0))
    paddle((2.0, -1.15, 4.1), (0, 14, 0), 1.0)
    sheet((-1.6, -1.6, 1.8), (0, -10, 0), 0.9)
    waves((-1.0, -1.2, 3.9), 150, 3, 0.6, 0.32, 0.45)
    return view((0.1, 0, 3.0), 63)


def card_12():
    """Gnolabrax della Sbarra Alzata: ha alzato il braccio nel 1998 e aspetta ancora una risposta."""
    ingresso(bar=False)
    yield
    diag = lambda p, n: "nero" if math.sin((p.z + p.x) * 5.2) > 0.25 and p.z < 1.55 else None  # noqa: E731
    beast([((-0.3, 0, 1.9), (1.15, 0.75, 1.75), (0, 0, 0), 4, 5, 0.05), ((-0.3, 0, 0.14), (1.4, 1.0, 0.16), (0, 0, 0), 4, 6)], color="giallo", eyes=((-0.75, 2.85, 0.42), (0.18, 2.85, 0.5)), mouth=("sorriso", -0.3, 1.95, 0.6, 0.16),
          hands=(((-1.9, -0.8, 1.5), "aperta", (-1.35, -0.2, 2.2)),), pattern=diag, open_=0.7, iris="4fa84a", look=(0.3, -1, 0.35))
    lathe("tetto", [(0, 0.3), (0.5, 0.26), (1.45, 0), (0, 0)], flat("e2483c", coat=0.4), (-0.3, 0, 3.68), seg=32)
    ball("spalla", (0.95, -0.3, 2.35), 0.36, flat(DARK, coat=0.5))
    striped_pole((0.95, -0.4, 2.35), (0, -74, 0), 4.6, 0.19)
    siren((-0.3, 0, 3.9), 0.8)
    cone_eyes = [(-0.32, 1.75, 0.38), (0.32, 1.75, 0.38)]
    with posed((1.75, -1.6, 0), (0, 0, 14), 0.42):
        cone_beast(eyes=cone_eyes, mouth=("o", 0, 1.1, 0.24, 0.24), look=(-0.3, -1, 0.7))
    return view((0.1, 0, 3.4), 67)


def card_13():
    """Gnombalauro in Doppia Fila: in verticale non dà fastidio a nessuno."""
    strada(seed=4)
    yield
    with posed((0, 0, 0), (0, 0, -14), 0.95):
        car("berlina", "antracite", "fari", "muso", open_=0.4, tilt=24, look=(0, -1, 0.8), iris="ffb52e", w=3.1)
    with posed((0.1, 0.2, 2.5), (0, 6, 22), 0.86):
        car("utilitaria", "rosso", "rana", "riso", (2.0, -1.2, 3.3, "aperta"), (-1.9, -1.5, 1.2, "aperta"), pattern=spots("panna"), iris="2f8fd0")
    return view((0, 0, 3.2), 68)


def card_14():
    """Plogaffo in Doppia Fila: cinque minuti. Di agosto."""
    strada(seed=6)
    yield
    box("telo", (4.2, 5.2, 0.05), flat("ffd23a"), (0, -0.6, 0.03), (0, 0, 14), bevel=0.02)
    for i in range(-2, 3):
        box("riga", (0.4, 5.22, 0.06), flat("ff7a5a"), (i * 0.84, -0.6 + i * 0.2, 0.03), (0, 0, 14), bevel=0.02)
    with posed((-0.2, 0.1, 0), (0, 0, 14), 0.92):
        car("spider", "turchese", "fari", "riso", (1.75, -2.3, 2.3, "presa"), (-1.9, -1.6, 0.9, "aperta"), open_=0.35, pattern=low("panna", 0.85), iris="e2763a")
    lathe("bicchiere", [(0, 0), (0.22, 0), (0.32, 0.8), (0.27, 0.8), (0, 0.7)], flat("ff9a3a", coat=0.9), (1.85, -2.2, 2.1), (0, 10, 0))
    tube("cannuccia", [(2.0, -2.2, 2.6, 0.05), (2.25, -2.2, 3.35, 0.05)], flat("e2382e"), per=2)
    umbrella((-1.4, 1.1, 3.6), (0, -10, 0), "e2382e", 1.75)
    return view((0.3, 0, 2.6), 66)


def card_15():
    """Rineldo della Sbarra Alzata: dodici trazioni, poi il pedaggio."""
    ingresso(bar=False)
    yield
    box("colonna", (0.9, 0.8, 5.4), flat("ffc933", coat=0.4), (-2.5, 0.4, 2.7), bevel=0.08)
    striped_pole((-2.5, -0.5, 5.75), (0, 0, 0), 5.2, 0.17)
    with posed((0.25, 0.1, 1.5), (0, 7, 0), 0.92):
        car("tonda", "rosa", "fari", "denti", (1.0, -0.65, 4.5, "presa"), (-1.0, -0.65, 4.6, "presa"), open_=0.5, tilt=20, l=3.4, w=2.6, pattern=stripes("viola", 0.8), iris="4fa84a")
        tube("fascia", [(-1.0, -0.15, 2.62, 0.13), (-0.5, -0.95, 2.6, 0.13), (0.5, -0.95, 2.6, 0.13), (1.0, -0.15, 2.62, 0.13)], flat("ffd23a"))
    drops(((-1.6, -1.6, 4.0), (1.9, -1.6, 4.2), (2.0, -1.6, 2.9)), 1.2)
    ball("ombra", (0.2, 0, 0.01), (1.3, 1.5, 0.02), flat("5f6480"))
    return view((0, 0, 3.4), 67)


def card_16():
    """Blabizilla del Terzo Piano: le scale erano occupate."""
    outdoors("giorno")
    skyline(["a9b8dc", "f0c8b0", "c0c8e6", "e8b0a0"], y=17, low_=2.5, high=5.5, lit=0.1)
    asphalt(lines=())
    yield
    with posed((0, -0.2, 0.9), (0, -10, 20), 0.8):
        car("utilitaria", "viola", "rana", "oh", (0.95, -0.9, 4.7, "presa"), (-0.95, -0.9, 4.7, "presa"), open_=0.98, pupil=0.28, look=(0, -1, -0.5), pattern=low("rosa", 0.9))
    for i in range(8):
        a, b = (i - 4) / 4 * math.pi / 2, (i - 3) / 4 * math.pi / 2
        pts = [(math.sin((a + b) / 2) * 2.35 * math.cos(q), 0, math.sin(q) * 1.6) for q in [j * math.pi / 2 / 6 for j in range(7)]]
        tube("spicchio", [(p[0] + 0.45, 0.2, p[2] + 6.0, 0.5 * max(0.12, 1 - j / 7)) for j, p in enumerate(pts)], flat("e2483c" if i % 2 else WHITE, coat=0.2), squash=0.7)
    for x in (-1.75, -0.6, 1.5, 2.6):
        tube("corda", [(x, 0, 6.0, 0.025), (0.45, -0.7, 4.3, 0.025)], flat(INK), per=2, seg=6)
    return view((0, 0, 3.8), 64)


def card_17():
    """Morccozilla del Grattino: accetta monete, banconote, bottoni."""
    strada(seed=7, meters=False)
    yield
    with posed((0, -0.2, 0), (0, 0, 0), 1.08):
        meter_beast("rosso", 4.7, "gola", (1.6, -1.1, 3.0, "presa"), (-1.7, -1.0, 1.9, "aperta"), w=1.2, eyes=((-0.5, 4.35, 0.42), (0.5, 4.35, 0.42)), iris="2f9f5a", open_=0.9, look=(0.4, -1, -0.1))
    ball("moneta", (1.75, -1.5, 3.6), (0.42, 0.09, 0.42), flat("f7c23a", coat=0.9), (0, 0, 10))
    ball("rilievo", (1.75, -1.58, 3.6), (0.26, 0.06, 0.26), flat("ffe07a", coat=0.9), (0, 0, 10))
    coins(((-1.5, -1.0, 0, 6), (-1.0, -1.4, 0, 3), (1.2, -1.1, 0, 8), (1.75, -0.9, 0, 4), (0.6, -1.7, 0, 1), (-1.9, -1.5, 0, 1)), 4)
    return view((0, 0, 3.0), 70)


def card_18():
    """Tazilla del Posto Riservato: il trono è un secchio, ma è riservato."""
    riservato("8f7ac8", carpet=True, symbol=None)
    yield
    red, gold = flat("a8283c", coat=0.4), flat("f7c23a", coat=0.8)
    box("schienale", (3.0, 0.4, 4.6), red, (0, 1.3, 2.7), bevel=0.15)
    box("sedile", (3.1, 3.2, 1.2), red, (0, -0.2, 0.6), bevel=0.12)
    for x in (-1.55, 1.55):
        box("bracciolo", (0.4, 1.9, 0.5), gold, (x, 0.3, 1.55), bevel=0.12)
        ball("pomo", (x, 1.3, 5.15), 0.32, gold)
    with posed((0, 0, 1.2), (0, 0, 0), 0.92):
        cone_beast("arancio", 3.0, 1.15, ((-0.36, 1.7, 0.38), (0.36, 1.7, 0.38)), ("sorriso", 0, 1.0, 0.55, 0.15), (1.75, -1.0, 1.7, "presa"), (-1.6, -1.1, 0.9, "aperta"), open_=0.42, tilt=12, iris="9a6cf0")
        crown((0, 0, 2.5), (0, 8, 0), 0.75)
    t = empty((1.68, -1.5, 2.6), (0, 6, 0))
    tube("scettro", [(0, 0, -1.4, 0.07), (0, 0, 1.0, 0.07)], gold, per=2).parent = t
    ball("globo", (0, 0, 1.2), 0.3, gold).parent = t
    return view((0, 0, 2.9), 70)


def card_19():
    """Spebirello il Sorpassatore: di giorno consegna pizze."""
    autostrada("tramonto")
    yield
    with posed((-0.15, -0.3, 2.0), (-26, 10, -42), 0.98):
        scooter("rosso", 0.56, "riso", None, (-1.0, -2.9, 2.3, "presa"), open_=0.6, tilt=0, iris="3f86e8", cap="ffd23a", look=(-0.2, -1, -0.1))
    cape((0.35, 0.3, 4.3), (2.4, 1.0, 4.9), "3f66d8", 1.3)
    wind(((1.0, 2.4, 2.6), (1.4, 2.6, 2.1), (0.8, 2.2, 1.6)), y=0.5)
    ball("ombra", (0, 0.2, 0.03), (0.7, 1.4, 0.02), flat("5f6480"))
    return view((0, 0, 3.0), 70)


def card_20():
    """Zumgatto il Neopatentato: le rotelle le toglie domani."""
    pista(cones=((2.9, 2.6), (-3.2, 3.4)))
    yield
    with posed((0, 0, 0.12), (0, -7, -20)):
        s = car("tonda", "giallo", "fari", "riso", (2.0, -1.4, 2.8, "aperta"), None, iris="4fa84a", pattern=spots("arancio", 1.2), eye=0.19)
        for x in (-1.95, 1.95):
            tube("braccetto", [(x * 0.7, 0.9, 0.9, 0.07), (x, 0.9, 0.7, 0.07), (x, 0.9, 0.3, 0.07)], flat(STEEL, coat=0.8), per=4)
            wheel((x, 0.9, 0.26), 0.26, 0.18, "e2382e")
        top = s.top(0, 0.3)
        lathe("berretto", [(0.85, -0.12), (0.8, 0.2), (0.45, 0.5), (0, 0.6)], flat("3f86e8", coat=0.3), top)
        tube("perno", [(*(top + V((0, 0, 0.5))), 0.05), (*(top + V((0, 0, 0.95))), 0.05)], flat(INK), per=2)
        for a in (-1, 1):
            ball("elica", top + V((a * 0.5, 0, 0.95)), (0.5, 0.18, 0.06), flat("e2382e", coat=0.5), (a * 18, 0, 0))
    return view((0, 0, 2.5), 72)


def card_21():
    """Cicdorso del Posto Riservato: residente, con idromassaggio."""
    riservato("6fb8c8", symbol="auto", chains=False)
    yield
    with posed((0, 0.1, 1.05), (0, -5, 12), 0.86):
        car("berlina", "rosa", "rana", "riso", (2.0, -1.3, 2.9, "presa"), None, open_=0.3, w=2.8, l=3.2, wheels=None, bumper=False, plate=False, iris="3f86e8")
    o = lathe("vasca", [(0, 0.1), (1.6, 0.1), (2.05, 1.6), (2.2, 1.7), (2.05, 1.8), (1.85, 1.6), (0, 1.5)], flat("fbfdff", coat=0.8), (0, 0, 0.1))
    o.scale = (1.15, 1.0, 1.0)
    for x in (-1.3, 1.3):
        ball("piedino", (x, -1.2, 0.14), (0.22, 0.26, 0.2), flat("f7c23a", coat=0.9))
    rng = random.Random(4)
    bubbles([(rng.uniform(-1.9, 1.9), -1.35 + rng.uniform(-0.3, 0.1), 1.75 + rng.uniform(-0.1, 0.25), rng.uniform(0.16, 0.34)) for _ in range(20)] + [(-1.7, -1.2, 4.6, 0.25), (-1.1, -1.2, 5.3, 0.16), (1.0, -1.2, 5.6, 0.22)])
    tube("spazzola", [(1.85, -1.6, 2.5, 0.07), (1.95, -1.6, 4.3, 0.07)], flat("c98a3c"), per=2)
    box("setole", (0.7, 0.3, 0.35), flat(WHITE), (1.98, -1.6, 4.4), (0, 6, 0), bevel=0.06)
    return view((0, 0, 2.6), 71)


def card_22():
    """Morzzinocchio della Sbarra Alzata: chiusa? Per chi non ha la rincorsa."""
    ingresso("alba", bar=False)
    yield
    striped_pole((-2.35, -1.5, 0.05), (0, -64, 0), 6.0, 0.13)
    with posed((1.0, 0, 3.0), (0, -28, 6), 0.72):
        car("bolide", "verde", "fari", "urlo", None, (-1.95, -1.9, 1.3, "presa"), pattern=band("giallo"), open_=0.95, pupil=0.3, w=3.0)
    for x in (-0.9, 2.9):
        box("ritto", (0.3, 0.3, 2.4), flat("ffc933"), (x, 1.2, 1.2), bevel=0.04)
    striped_pole((-0.9, 1.0, 2.3), (0, 0, 0), 3.8, 0.1)
    puff((-2.1, -1.0, 0.3), 0.7)
    return view((0, 0, 3.2), 68)


def card_23():
    """Rignac il Sorpassatore: la spesa si scioglie."""
    autostrada()
    yield
    with posed((-0.2, -0.2, 1.0), (-12, -12, -34), 0.92):
        cart("arancio", mouth="urlo", open_=0.95, pupil=0.3, iris="2f9f5a")
        for x, c in ((-1.7, "e2382e"), (1.7, "3f86e8")):
            lathe("razzo", [(0, -1.2), (0.42, -1.2), (0.45, 0.7), (0.25, 1.4), (0, 1.7)], flat(c, coat=0.8), (x, 0.2, 2.2), (90, 0, 0))
            flame((x, 1.5, 2.2), (-90, 0, 0), 1.1)
        lathe("gelato", [(0, 0), (0.5, 0), (0.55, 0.6), (0, 0.6)], flat("ff9ac0", coat=0.4), (0, 0.2, 3.3))
        for x in (-0.25, 0.25):
            ball("pallina", (x, 0.2, 4.0), 0.36, flat("fff1d2" if x < 0 else "8a5a3a"))
    wind(((1.0, 2.5, 0.9), (1.3, 2.7, 1.4)))
    return view((0, 0, 3.0), 70)


def card_24():
    """Cictorello il Sorpassatore: davanti ha solo due ruote di troppo."""
    autostrada("alba")
    yield
    with posed((0, 0.3, 0.5), (-20, 0, 30), 0.95):
        car("bolide", "giallo", "fari", "urlo", (2.2, -1.5, 2.2, "aperta"), (-2.2, -1.5, 2.4, "aperta"), pattern=band("nero", 0.2, 0.12), iris="e2382e", w=3.0, look=(0, -1, -0.35))
    for x, z, s in ((1.4, 0.4, 0.9), (2.2, 0.7, 0.7)):
        puff((x, 1.7, z), s)
    return view((0, 0, 2.3), 72, (-0.8, -10.8, 6.0))


def card_25():
    """Blarudorso della Sbarra Alzata: oggi abboccano solo i copertoni."""
    ingresso("alba", bar=False)
    yield
    with posed((-0.95, 0.2, 0), (0, 0, 8), 0.9):
        car("utilitaria", "blu", "storti", "riso", (1.95, -2.4, 2.1, "presa"), (-1.8, -1.6, 2.4, "aperta"), open_=0.55, iris="4fa84a", pattern=low("panna", 0.8), look=(0.5, -1, 0.1))
        lathe("cappello", [(0, 0.55), (0.6, 0.5), (0.72, 0.1), (1.3, -0.1), (1.3, -0.2), (0, -0.1)], flat("8fae5a"), (0, 0.45, 3.25), (4, -5, 0))
    striped_pole((0.95, -2.4, 1.1), (0, -72, 0), 4.7, 0.12)
    tube("lenza", [(2.35, -2.4, 5.5, 0.02), (2.3, -2.4, 3.4, 0.02)], flat(INK), per=2, seg=6)
    wheel((2.3, -2.3, 2.75), 0.55, 0.35, rot=(0, 0, 66))
    drops(((1.9, -2.4, 1.6), (2.3, -2.4, 1.2)), 1.0)
    ball("pozza", (2.1, -2.2, 0.02), (0.8, 0.5, 0.03), flat("8fdcff", coat=0.9))
    return view((0.3, 0, 3.0), 62)


def card_26():
    """Trunemino della Multa: con altre dieci fa le uova."""
    deposito()
    yield
    with posed((0, 0, 0), (0, 0, -10)):
        s = car("tonda", "panna", "fari", "urlo", (2.3, -0.9, 2.7, "aperta"), (-2.3, -0.9, 2.7, "aperta"), iris="e2763a", open_=0.95, pupil=0.3, mirrors=False)
        rng = random.Random(7)
        for i in range(46):
            x, y = rng.uniform(-1.35, 1.35), rng.uniform(-1.0, 1.7)
            p = s.top(x, y, 0.06)
            if p.z < 1.0:
                continue
            sheet(p, (-55 + rng.uniform(-15, 15), rng.uniform(-30, 30) + x * 20, rng.uniform(-25, 25)), 0.62, rng.choice(["e2382e", "e2382e", "3f86e8"]), bar=False)
        for x, z in ((-0.35, 0.5), (0, 0.65), (0.35, 0.5)):
            ball("cresta", V((x, 0.1, 3.1 + z)), (0.24, 0.16, 0.4), flat("e2382e", coat=0.4))
    for x, z, a in ((-2.0, 4.8, 30), (1.8, 5.2, -25), (2.2, 0.9, 60)):
        sheet((x, -1.2, z), (0, a, 0), 0.6)
    return view((0, 0, 2.7), 70)


def card_27():
    """Speccorello della Sbarra Alzata: scendi tu che salgo io."""
    ingresso(bar=False)
    yield
    box("perno", (0.9, 0.9, 1.7), flat("ffc933", coat=0.4), (0.2, -0.4, 0.85), bevel=0.1)
    box("asse", (6.2, 0.55, 0.22), flat(WHITE), (0.2, -0.4, 1.85), (0, -20, 0), bevel=0.05)
    for i in (-2, 0, 2):
        box("fascia", (0.75, 0.57, 0.24), flat("e2382e"), (0.2 + i * 1.2 * 0.94, -0.4, 1.85 + i * 1.2 * 0.342), (0, -20, 0), bevel=0.05)
    with posed((-1.45, -0.4, 1.3), (0, -20, 20), 0.62):
        car("furgone", "antracite", "fari", "riso", None, None, open_=0.5, w=3.1, l=3.2, iris="e2382e")
    with posed((1.95, -0.5, 2.6), (0, -14, -16), 0.5):
        car("tonda", "lime", "rana", "urlo", (2.1, -1.0, 3.8, "aperta"), (-2.1, -1.0, 3.8, "aperta"), open_=0.98, pupil=0.28)
    strokes((1.9, -1.2, 5.4), (60, 90, 120), 0.3, 0.7)
    return view((0.25, 0, 3.0), 62)


def card_28():
    """Truldo del Posto Riservato: abbaia solo a chi cerca parcheggio."""
    riservato(chains=False, symbol="auto")
    yield
    with posed((-0.1, 0, 0), (7, 0, 18)):
        car("utilitaria", "arancio", "fari", "urlo", None, None, open_=0.55, tilt=22, pattern=spots("panna", 1.0, 4), iris="e2382e", mirrors=False, bumper=False, plate=False)
        for q in (-1, 1):
            tube("orecchio", [(q * 0.9, 0.2, 3.1, 0.2), (q * 1.55, 0.1, 3.05, 0.34), (q * 1.8, 0.0, 2.3, 0.26)], flat("8a4a2b"), squash=0.45)
        tube("lingua", [(0, -1.7, 0.75, 0.3), (0.0, -2.25, 0.62, 0.3), (0.0, -2.4, 0.32, 0.24)], flat("ff7f96", coat=0.7), squash=0.35)
        tube("coda", [(0, 1.8, 1.6, 0.16), (0.5, 2.3, 2.6, 0.12), (1.2, 2.2, 3.2, 0.05)], flat("ff8a34"))
    bone = flat(WHITE, coat=0.4)
    tube("osso", [(0.75, -3.0, 0.16, 0.12), (1.75, -2.8, 0.16, 0.12)], bone, per=2)
    for x, y in ((0.7, -3.15), (0.7, -2.85), (1.8, -2.95), (1.8, -2.65)):
        ball("nocca", (x, y, 0.18), 0.17, bone)
    waves((-1.0, -2.0, 1.3), 190, 3, 0.8, 0.3, 0.4)
    return view((0, 0, 2.5), 66)


def card_29():
    """Cicbipone il Clacsonatore: il verde dura un attimo, lui no."""
    incrocio(lit=2)
    yield
    with posed((-0.35, 0.1, 0), (0, 0, 28), 0.92):
        car("tonda", "giallo", "fari", ("grande", 0, 0.92, 0.62, 0.28), None, (-2.3, -1.0, 2.6, "aperta"), open_=0.4, tilt=22, iris="e2382e", eye=0.18)
    tromba((-1.0, -0.3, 3.5), (0, 62, -18), 1.75, bulb="e2382e")
    waves((1.2, -0.8, 4.6), 22, 3, 0.45, 0.35, 0.55)
    notes(((0.6, -1.2, 5.85, -10), (-1.0, -1.2, 5.7, 12)))
    return view((0.1, 0, 3.0), 66)


def card_30():
    """Sgrazziffo il Clacsonatore: basta un abbraccio. A sé stesso."""
    strada(seed=9)
    yield
    beast([((0, 0, 1.7), (1.45, 1.2, 1.35)), ((-0.55, -0.4, 0.2), (0.42, 0.62, 0.22)), ((0.55, -0.4, 0.2), (0.42, 0.62, 0.22)), ((0, 0, 2.9), (0.6, 0.6, 0.35))], color="rosso", eyes=((-0.5, 2.25, 0.46), (0.5, 2.25, 0.46)), mouth=("o", 0, 1.35, 0.26, 0.26),
          hands=(((0.85, -1.35, 1.0), "aperta", (1.35, -0.1, 1.9)), ((-0.85, -1.35, 1.0), "aperta", (-1.35, -0.1, 1.9))), open_=0.95, pupil=0.25, iris="ffb52e", shine=0.8)
    tromba((0, 0, 3.0), (0, 14, 0), 1.75, bulb=None)
    waves((0.75, -0.5, 5.7), 75, 2, 0.5, 0.35, 0.7)
    notes(((-1.6, -1.2, 5.2, -10), (1.8, -1.2, 4.7, 12)))
    strokes((0, -1.2, 1.6), (180, 165, 195, 0, 15, -15), 1.8, 2.15)
    return view((0, 0, 3.2), 69)


def card_31():
    """Trurutto della Multa: ha pianto anche sul talloncino."""
    strada("tramonto", seed=11)
    yield
    ball("pozzanghera", (0, -1.4, 0.0), (2.7, 1.8, 0.05), flat("7fd0f0", coat=0.9))
    with posed((0, 0, 0), (0, 0, -16)):
        car("tonda", "blu", "rana", ("broncio", 0, 0.95, 0.65, 0.22), (1.75, -2.3, 2.6, "presa"), (-1.9, -1.6, 1.0, "aperta"), open_=0.6, tilt=-26, iris="3cc6cf", pupil=0.5, look=(0.2, -1, -0.2), pattern=low("ghiaccio", 0.8))
        for q in (-1, 1):
            tube("lacrime", [(q * 0.95, -1.95, 1.95, 0.1), (q * 1.05, -2.25, 1.3, 0.13), (q * 1.1, -2.35, 0.05, 0.18)], flat("8fdcff", coat=0.9))
    sheet((1.3, -2.9, 3.1), (0, 10, 0), 1.05)
    return view((0, 0, 2.5), 66)


def card_32():
    """Buccolauro della Multa: con la ganascia si balla lo stesso."""
    strada(seed=12)
    yield
    with posed((-0.35, 0, 0.5), (0, 13, 14), 0.85):
        car("utilitaria", "viola", "fari", "urlo", (2.0, -1.0, 3.9, "aperta"), (-2.0, -1.0, 3.7, "aperta"), open_=0.75, iris="4fa84a", pattern=spots("rosa", 1.2))
        yellow = flat("ffd23a", coat=0.7)
        for z in (-0.5, 0.5):
            tube("ganascia", [(1.35, -2.0, 0.56 + z * 0.9, 0.13), (1.9, -1.9, 0.56 + z * 1.3, 0.14), (1.95, -1.1, 0.56 + z * 0.7, 0.13)], yellow)
        lathe("disco", [(0, 0), (0.46, 0), (0.42, 0.16), (0, 0.2)], yellow, (1.72, -1.17, 0.56), (0, 90, 0))
        box("lucchetto", (0.3, 0.3, 0.36), flat(DARK, coat=0.6), (2.0, -1.17, 0.5), bevel=0.05)
    notes(((-2.0, -1.2, 5.6, -10), (0.2, -1.2, 6.0, 12), (1.9, -1.2, 5.6, -6)))
    strokes((1.4, -2.0, 0.4), (-20, 0, 20), 0.6, 0.95)
    return view((0, 0, 2.9), 69)


def card_33():
    """Patgabrax Senza Freccia: mette fuori il braccio. Quello sbagliato."""
    incrocio("alba", lit=1)
    yield
    with posed((-0.2, 0, 0.12), (0, -16, -16)):
        scooter("verde", 0.55, "riso", (2.2, -1.1, 3.0, "punta"), None, open_=0.55, look=(-0.7, -1, 0), iris="e2763a", cap="ffd23a", pattern=low("panna", 1.0))
        lathe("casco", [(0.62, -0.05), (0.62, 0.2), (0.42, 0.5), (0, 0.6)], flat("ffd23a", coat=0.9), (0, -0.9, 3.12))
    arrow((-1.5, -1.0, 5.2), (0, 180, 0), 1.0)
    puff((1.0, 1.5, 0.4), 0.6)
    return view((0, 0, 2.9), 72)


def card_34():
    """Tazzildo del Grattino: valido fino a un minuto fa."""
    strada(seed=13)
    yield
    with posed((-0.35, -0.2, 0.25), (0, 14, -12), 0.94):
        paper_beast("panna", 3.5, 1.2, "3f86e8", mouth="urlo", right=(2.0, -0.9, 3.7, "aperta"), left=(-1.9, -0.8, 1.7, "aperta"), legs=((-1.2, 0.3), (0.95, -0.7)), open_=0.98, pupil=0.28, iris="2f9f5a")
    drops(((-1.3, -1.2, 5.1), (1.6, -1.2, 5.3), (-1.9, -1.2, 4.2)), 1.2)
    wind(((-2.6, -1.6, 2.6), (-2.6, -1.8, 1.0), (-2.4, -1.7, 3.3)))
    puff((-1.7, 0.3, 0.3), 0.6)
    return view((0, 0, 2.9), 71)


def card_35():
    """Trufozilla in Doppia Fila: lui è già due file."""
    strada(seed=14)
    yield
    # il bassotto: sei ruote e una curva in mezzo
    beast([((-0.75, -1.4, 1.25), (1.0, 1.0, 0.85), (0, 0, 0), 4, 3.4, 0.1), ((1.35, 1.5, 1.15), (0.95, 0.95, 0.75), (0, 0, -20), 4, 3.4, 0.1)],
          [[(-0.75, -1.2, 1.15, 0.8), (-0.6, 0.6, 1.15, 0.72), (0.3, 1.5, 1.15, 0.72), (1.3, 1.5, 1.15, 0.72)], [(1.9, 1.6, 1.5, 0.16), (2.4, 1.5, 2.2, 0.12), (2.3, 1.4, 2.9, 0.05)]],
          "arancio", ((-1.15, 1.75, 0.4), (-0.35, 1.75, 0.4)), ("sorriso", -0.75, 1.05, 0.5, 0.14), (((-2.3, -1.6, 2.7), "aperta", (-1.6, -1.2, 1.5)),), stripes("giallo", 0.9, 1.4), open_=0.55, iris="3f86e8", look=(0.2, -1, 0.1))
    for q in (-1, 1):
        tube("orecchio", [(-0.75 + q * 0.7, -1.3, 2.0, 0.16), (-0.75 + q * 1.1, -1.35, 1.9, 0.26), (-0.75 + q * 1.15, -1.45, 1.3, 0.2)], flat("8a4a2b"), squash=0.5)
    for x, y, a in ((-1.65, -1.6, 0), (0.15, -1.6, 0), (-1.25, 0.4, 10), (0.9, 0.75, 70), (1.9, 0.75, 70), (2.25, 1.4, 0)):
        wheel((x, y, 0.45), 0.45, 0.34, rot=(0, 0, a))
    cono((1.6, -2.2, 0), 0.85, (0, 0, 10))
    return view((-0.15, 0, 2.2), 66, (-0.8, -11.0, 5.4))


def card_36():
    """Bulazilla il Clacsonatore: il volante ha sempre torto."""
    incrocio("tramonto", lit=0)
    yield
    with posed((0, 0, 0), (0, 0, -12)):
        with posed((0, 0, 0), (0, 0, 0), 0.9):
            car("spider", "nero", ((-1.0, 1.35, 0.42), (1.0, 1.35, 0.42)), ("storta", 0, 0.85, 0.6, 0.14), open_=0.5, tilt=-20, look=(0, -1, 0.7), w=3.2, l=3.8)
        with posed((0, 0.1, 1.2), (12, 0, 0)):
            mob(3.5, 2.6, "fagiolo", "rosso", 2, "urlo", (0.85, -1.45, 1.2, "presa", 0.45), (-1.7, -0.9, 3.3, "presa", 0.55), legs=False, open_=0.45, tilt=26, head=("spine",), spots="giallo", iris="ffd23a")
        volante((0.25, -1.55, 2.25), (-30, 0, 0), 0.95)
    waves((1.0, -1.8, 2.6), 15, 3, 0.8, 0.32, 0.4)
    for x, z in ((-0.7, 6.0), (0.4, 6.3)):
        tube("saetta", [(x, -1.2, z + 0.4, 0.02), (x + 0.2, -1.2, z + 0.1, 0.07), (x - 0.05, -1.2, z + 0.05, 0.07), (x + 0.1, -1.2, z - 0.3, 0.01)], flat("fff04a", glow=1), per=1, seg=6)
    return view((0, 0, 2.9), 70)


def card_37():
    """Zumccodorso della Sbarra Alzata: fila da equilibrista."""
    ingresso("tramonto", bar=False, booth=False)
    yield
    for x in (-2.5, 2.6):
        box("colonna", (0.7, 0.7, 2.9), flat("ffc933", coat=0.4), (x, 0, 1.45), bevel=0.08)
    striped_pole((-2.6, 0, 3.05), (0, 0, 0), 5.3, 0.17)
    with posed((-0.1, 0, 3.05), (0, -13, 10), 0.85):
        beast([((-0.3, -0.1, 0.12), (0.26, 0.42, 0.16)), ((0.35, -0.1, 0.12), (0.26, 0.42, 0.16))],
              [[(-0.3, 0, 0.15, 0.13), (-0.35, 0, 0.8, 0.13)], [(0.35, 0, 0.15, 0.13), (0.35, 0, 0.8, 0.13)], [(0, 0, 0.75, 1.0), (0.05, 0, 1.8, 0.7), (0.15, 0, 2.9, 0.38), (0.35, 0, 3.8, 0.16)]], "turchese",
              ((-0.34, 2.05, 0.38), (0.38, 2.05, 0.38)), ("o", 0, 1.35, 0.22, 0.22), (((1.8, -0.6, 2.2), "presa", (0.7, -0.1, 1.5)), ((-1.8, -0.6, 2.4), "aperta", (-0.7, -0.1, 1.5))),
              lambda p, n: WHITE if abs(p.x) < 1.0 and (0.95 < p.z < 1.15 or 2.6 < p.z < 3.0) else None, open_=0.98, pupil=0.28, look=(0.2, -1, -0.6), iris="e2763a")
    umbrella((1.28, -0.7, 6.15), (0, 10, 0), "ff86ae", 0.8)
    drops(((-1.5, -1.2, 5.9),), 1.2)
    return view((0, 0, 3.4), 67)


def card_38():
    """Spegazilla della Sbarra Alzata: prima fila alla parata."""
    ingresso(bar=False, booth=False)
    yield
    with posed((0, 0.2, 0), (0, -5, 10), 0.95):
        s = car("utilitaria", "rosso", "fari", "riso", (0.9, -1.4, 4.35, "presa"), (-2.0, -1.5, 1.6, "aperta"), open_=0.6, iris="3f86e8", pattern=band("panna"))
        top = s.top(0, 0.45)
        lathe("colbacco", [(0.72, 0), (0.8, 0.3), (0.75, 1.0), (0.85, 1.1), (0, 1.15)], flat("3f66d8", coat=0.3), top)
        lathe("fascia", [(0.74, 0), (0.84, 0), (0.84, 0.18), (0.74, 0.18)], flat("f7c23a", coat=0.8), top)
        k.feathers("pennacchio", [(top + V((0, -0.6, 0.7)), (q * 0.35, -0.1, 1), (0, -1, 0), 1.2, 0.2, lambda t: rgb("fffaf0")) for q in (-1, 0, 1)], k.skin("pennacchio"))
    striped_pole((-1.6, -1.6, 4.45), (0, 8, 0), 3.8, 0.12)
    for x, z in ((-1.65, 4.5), (2.2, 3.92)):
        ball("pomo", (x, -1.6, z), 0.24, flat("f7c23a", coat=0.9))
    for a in (30, 150, 210, 330):
        tube("giro", [(0.7 + math.cos(math.radians(a + q)) * 1.9, -1.6, 4.2 + math.sin(math.radians(a + q)) * 1.2, 0.04) for q in (0, 10, 20, 30)], flat("ffffff", glow=1), seg=6)
    return view((0.1, 0, 3.0), 66)


def card_39():
    """Sgralaffo del Posto Riservato: silenzio, sta scaricando la batteria."""
    riservato("8a86d0", symbol="auto", chains=False, time="notte")
    yield
    wood = flat("b8743c", coat=0.4)
    box("testata", (3.9, 0.3, 3.0), wood, (0, 2.1, 1.5), bevel=0.2)
    box("letto", (3.7, 4.6, 0.8), wood, (0, -0.2, 0.5), bevel=0.1)
    box("cuscino", (2.9, 1.0, 0.7), flat(WHITE), (0, 1.5, 1.4), (-20, 0, 0), bevel=0.25)
    with posed((0, 0.1, 0.75), (0, 0, 0), 0.92):
        s = car("tonda", "ghiaccio", ((-0.72, 1.85, 0.48), (0.72, 1.85, 0.48)), ("sorriso", 0, 1.32, 0.4, 0.1), None, None, open_="dorme", wheels=None, bumper=False, plate=False, l=3.6, w=3.0)
        top = s.top(0, 0.3)
        tube("berretto", [(*(top + V((0, 0, -0.1))), 0.75), (*(top + V((0.1, 0, 0.5))), 0.5), (*(top + V((0.8, -0.2, 0.9))), 0.28), (*(top + V((1.4, -0.4, 0.4))), 0.1)], flat("9a6cf0"))
        ball("pompon", top + V((1.45, -0.45, 0.25)), 0.24, flat("ffd23a"))
    box("coperta", (3.8, 1.6, 1.15), flat("3f86e8"), (0, -1.75, 0.95), bevel=0.3)
    for x in (-1.2, -0.4, 0.4, 1.2):
        ball("stella", (x, -2.56, 0.95 + 0.2 * (-1) ** round(x * 2)), (0.16, 0.04, 0.16), flat("ffd23a"))
    zeds((1.0, -1.2, 4.6), 1.0)
    return view((0, 0, 2.4), 72, (-0.8, -11.2, 4.6))


def card_40():
    """Plozzidorso del Grattino: gratta di qua, un po' più giù."""
    strada(seed=16, meters=False)
    yield
    tube("palo", [(1.15, 1.0, 0, 0.17), (1.15, 1.0, 7.2, 0.17)], flat("9aa2b8", coat=0.6), per=2)
    sign((1.15, 0.8, 1.6), "auto", 4.4, 1.0)
    with posed((-0.35, 0.0, 0.25), (0, 14, -38), 0.95):
        car("berlina", "lime", "rana", "riso", (2.05, -1.2, 3.3, "presa"), (-2.0, -1.2, 2.9, "aperta"), open_=0.22, iris="e2763a", coat="pelo", mirrors=False)
    for x, z in ((1.9, 2.4), (2.05, 1.8), (1.8, 3.0)):
        strokes((x, -0.8, z), (0, 25, -25), 0.1, 0.45, "fff6b0")
    heart((-1.6, -1.2, 5.2), 0.8, rot=(0, -12, 0))
    return view((0, 0, 2.8), 70)


def card_41():
    """Patfolauro il Clacsonatore: cinque trombe, un solo fiato."""
    strada("tramonto", seed=17)
    yield
    with posed((0, 0, 0), (0, 0, 24)):
        scooter("viola", 0.6, "urlo", None, None, open_=0.7, iris="ffb52e", w=1.4, bars=False, cap="ffd23a")
        for a, z, c in ((-70, 2.95, "e2483c"), (-35, 3.15, "3f86e8"), (0, 3.2, "f7c23a"), (35, 3.15, "4fae5c"), (70, 2.95, "ff86ae")):
            tromba((math.sin(math.radians(a)) * 0.45, -0.7, z), (0, a, 0), 1.0, c, bulb=None)
    for a in (150, 118, 90, 62, 30):
        d = V((math.cos(math.radians(a)), 0, math.sin(math.radians(a))))
        waves(V((0.2, -1.0, 3.1)) + d * 1.7, a, 2, 0.35, 0.25, 0.4)
    return view((0, 0, 2.9), 71)


def card_42():
    """Blazzildo il Neopatentato: slalom, ventidue su ventidue. Presi."""
    pista(cones=())
    for x, y, a in ((-2.6, 2.4, 80), (2.7, 1.8, -75), (-3.2, 4.2, -80)):
        cono((x, y, 0.3), 0.9, (0, a, 0))
    yield
    with posed((0, 0, 0), (0, 5, -14)):
        s = car("utilitaria", "blu", "fari", "boh", None, (-2.1, -1.6, 2.8, "aperta"), open_=0.7, tilt=-20, look=(0.1, -1, 0.7), iris="4fa84a", pattern=low("panna", 0.75))
        cono(s.top(0, 0.4, -0.08), 1.25, (0, -7, 0))
        cono((1.15, -1.55, 1.55), 0.6, (0, 38, 0))
        cono((1.55, 0.2, 1.4), 0.75, (0, 82, 0))
        cono((-1.4, 0.2, 1.4), 0.75, (0, -78, 0))
        cono((0.55, -2.15, 0.62), 0.6, (95, 0, 8))
    strokes((0, -1.2, 5.0), (150, 30), 0.7, 1.1)
    return view((0, 0, 2.8), 70)


def card_43():
    """Cicnetto del Posto Riservato: sei metri per due, tutti suoi."""
    riservato("e8a07a", carpet=True, chains=True)
    yield
    with posed((0, -1.2, 0.02), (0, 0, 20), 0.52):
        car("tonda", "rosso", "rana", "riso", (2.0, -1.3, 3.2, "aperta"), (-2.0, -1.3, 1.6, "aperta"), open_=0.6, iris="4fa84a", w=3.0, pattern=spots("giallo", 1.3), eye=0.2)
    strokes((0, -1.4, 1.2), (150, 120, 90, 60, 30), 1.65, 2.1, "fff6b0")
    return view((0, 0, 2.2), 74, (-0.8, -11.0, 5.0))


def card_44():
    """Buzzirello del Grattino: premi una volta sola. Una."""
    spesa()
    yield
    beast([((0, 0, 2.2), (1.25, 0.8, 1.9), (0, 0, 0), 4, 5.5), ((0, 0, 0.16), (1.45, 1.0, 0.18), (0, 0, 0), 4, 6)], color="turchese", eyes=((-0.5, 3.3, 0.46), (0.5, 3.3, 0.46)), mouth=("grande", 0, 2.15, 0.7, 0.36),
              hands=(((2.0, -0.8, 3.6), "aperta", (1.2, 0, 2.6)), ((-2.0, -0.8, 3.4), "aperta", (-1.2, 0, 2.6))), pattern=low("blu", 0.9), open_=0.98, pupil=0.27, iris="e2763a")
    # il nastro di grattini che esce dalla bocca
    pts = [V(p) for p in ((0, -1.0, 2.05), (0.1, -1.7, 1.7), (0.5, -1.9, 0.9), (1.3, -1.9, 0.25), (0.6, -2.3, 0.3), (-0.6, -2.3, 0.5), (-1.7, -2.0, 0.2), (-1.3, -2.4, 0.7), (-0.2, -2.7, 0.25))]
    line = k.curve([(*p, 0.1) for p in pts], 8)
    for i, (a, b) in enumerate(zip(line, line[1:])):
        a, b = V(a[:3]), V(b[:3])
        d = b - a
        o = box("grattino", (d.length * 1.12, 0.62, 0.03), flat("fff6dc" if i % 4 else "3f86e8"), (a + b) / 2, bevel=0.005)
        o.rotation_euler = d.to_track_quat("X", "Z").to_euler()
        o.rotation_euler.x += 1.1
    for x in (-0.35, 0, 0.35):
        ball("tasto", (x, -0.84, 1.4), (0.13, 0.08, 0.13), flat(["e2382e", "ffd23a", "4fae5c"][round(x / 0.35) + 1], coat=0.6))
    siren((0, 0, 4.05), 1.0, "ff4a3a")
    strokes((0, -0.6, 4.6), (150, 120, 60, 30), 0.6, 1.0, "ffd0a0")
    return view((0, 0, 2.7), 71)


def card_45():
    """Zumfodorso del Grattino: li ha conservati tutti. Addosso."""
    terrazza("notte")
    yield
    with posed((0, 0, 0), (0, -5, 14)):
        s = car("utilitaria", "panna", "fari", "urlo", (1.75, -2.4, 2.7, "aperta"), (-1.75, -2.4, 2.5, "aperta"), open_=0.75, iris="4fc07a", mirrors=False, bumper=False)
        for i in range(9):
            z = 0.7 + i * 0.34
            if 0.75 < z < 1.95:
                continue
            pts = [(*(s.front(x, z + x * 0.12 * (-1) ** i, 0.03)), 0.17) for x in (-1.2, -0.7, 0, 0.7, 1.2)]
            tube("benda", pts, flat(["fff6dc", "f0e2c0"][i % 2]), squash=0.35)
        for x, y, a in ((-1.0, 0.3, 50), (0.2, 0.2, -10), (1.0, 0.6, -50)):
            ticket(s.top(x * 0.9, y, 0.05), (-65, a, a), 0.8)
        tube("benda", [(1.2, 0.6, 3.0, 0.16), (1.9, 0.6, 3.3, 0.16), (2.3, 0.4, 2.7, 0.16), (2.5, 0.2, 3.0, 0.14)], flat("fff6dc"), squash=0.3)
    return view((0, 0, 2.7), 65)


def card_46():
    """Spelauro il Sorpassatore: li chiama "ostacoli", sono utilitarie."""
    autostrada()
    yield
    for x, y in ((-0.6, -1.3), (1.2, 0.9)):
        for q in (-1.0, 1.0):
            tube("piede", [(x + q, y, 0, 0.07), (x + q, y, 1.6, 0.07)], flat(WHITE), per=2)
        striped_pole((x - 1.2, y, 1.6), (0, 0, 0), 2.4, 0.13)
    with posed((0.1, 0.2, 2.3), (-10, -16, -36), 0.9):
        car("berlina", "turchese", "fari", "denti", (2.1, -1.8, 2.3, "aperta"), (-2.1, -1.4, 1.9, "aperta"), open_=0.6, tilt=18, iris="e2382e", pattern=band("arancio"))
    drops(((1.6, -1.2, 5.6), (2.2, -1.2, 4.8)), 1.1)
    wind(((1.6, 2.6, 3.2), (1.8, 2.7, 2.6)))
    return view((0, 0, 3.0), 69)


def card_47():
    """Spenebrax il Sorpassatore: tartaruga in salita, meteora in discesa."""
    autostrada()
    yield
    with posed((-0.1, 0, 1.3), (6, -10, -32), 0.95):
        shell_ = lambda p, n: "4d8a35" if p.z > 1.35 and math.sin(p.x * 3.4 + 0.8) * math.sin(p.y * 3.4) > 0.05 else "8fce5a" if p.z > 1.35 else None  # noqa: E731
        beast([((0, 0.35, 1.5), (1.5, 1.6, 1.25)), ((0, 0.35, 0.95), (1.6, 1.75, 0.35)), ((0, -1.65, 1.75), (0.85, 0.8, 0.75))], [[(0, -0.6, 1.2, 0.5), (0, -1.5, 1.6, 0.55)]],
              "lime", ((-0.4, 2.1, 0.4), (0.4, 2.1, 0.4)), ("sorriso", 0, 1.5, 0.45, 0.14), (), shell_, open_=0.5, tilt=14, iris="e2382e")
        for s in (-1, 1):
            for y in (-0.6, 1.3):
                wheel((s * 1.5, y, 0.6), 0.5, 0.4, "ffd23a")
        lathe("ugello", [(0, 0), (0.55, 0), (0.75, 0.9), (0.6, 0.9), (0, 0.5)], flat(STEEL, coat=0.9), (0, 1.7, 1.6), (-90, 0, 0))
        flame((0, 2.5, 1.6), (-90, 0, 0), 1.5)
    wind(((0.9, 2.6, 0.8), (1.2, 2.7, 1.3), (-2.6, -1.9, 3.9)))
    return view((0, 0, 2.7), 71)


def card_48():
    """Mormbaldo del Terzo Piano: l'ascensore è per i deboli."""
    outdoors("tramonto")
    box("facciata", (40, 0.6, 30), flat("c8bcd8"), (0, 2.2, 8), bevel=0.02)
    for z in (0.6, 4.1, 7.6):
        box("solaio", (40, 0.9, 0.5), flat("e8e0f0"), (0, 1.8, z), bevel=0.03)
        box("fascia", (40, 0.05, 0.2), flat("ffc933"), (0, 1.33, z), bevel=0.01)
        for x in (-3.0, 0.0, 3.0):
            box("apertura", (2.4, 0.1, 1.9), flat("5a4a8a"), (x, 1.87, z + 2.0), bevel=0.02)
            block("fanale", (x + 0.3, 1.75, z + 1.5), (0.8, 0.1, 0.45), flat(["d08a9a", "7f9fd0", "d8b060"][int(x / 3 + z) % 3]), n=3.5)
    yield
    # muso in su, col cofano verso di noi: la faccia sta sul cofano
    with posed((0, 1.0, 2.6), (74, 9, 0), 0.92):
        with posed((0, 0, 0), (0, 0, 180)):
            s = car("spider", "giallo", ((-0.75, -0.85, 1.85, 0.52, 0.95), (0.75, -0.85, 1.85, 0.52, 0.95)), None, (1.9, -3.1, 1.3, "aperta"), (-1.7, -2.6, 1.5, "presa"), look=(0.25, -0.75, 1), pupil=0.32, iris="3f86e8", pattern=spots("arancio"), pod=0, mirrors=False)
            tube("bocca", [(*s.top(x, y, 0.02), 0.07) for x, y in ((-0.7, 0.45), (-0.35, 0.15), (0, 0.4), (0.35, 0.15), (0.7, 0.45))], flat(INK))
            for x in (-0.36, 0.36):
                p = s.top(x, 0.2)
                teeth([(p, p + V((0, 0.36, 0.12)), 0.11)])
    tube("fune", [(1.9, 0.3, 9.0, 0.07), (1.96, 0.3, 6.0, 0.07), (1.96, 0.3, 5.0, 0.07), (2.15, 0.2, 3.2, 0.07)], flat("c98a3c"))
    drops(((-1.8, -1.2, 5.6), (1.9, -1.2, 5.9)), 1.2)
    return view((0, 0, 3.3), 67)


def card_49():
    """Buzzimino in Doppia Fila: ci passo, ci passo, ci pass."""
    strada(seed=19, meters=False)
    yield
    for s, c in ((-1, "3f86e8"), (1, "4fae5c")):
        dummy((s * 2.55, 0.4, 0), c, 0, 0.95, "utilitaria")
    with posed((0, -0.2, 0.35), (0, 0, 0), (0.78, 1.0, 1.35)):
        car("tonda", "rosso", "fari", ("storta", 0, 0.9, 0.7, 0.16), (1.75, -2.2, 2.3, "aperta"), (-1.75, -2.2, 2.3, "aperta"), open_=0.98, pupil=0.25, w=2.7, look=(0, -1, 0.3), mirrors=False, iris="ffb52e")
    drops(((-0.7, -1.6, 4.9), (0.8, -1.6, 5.1)), 1.2)
    strokes((0, -1.4, 4.0), (60, 120, 90), 1.6, 2.0)
    return view((0, 0, 2.7), 70)


def card_50():
    """Plolarello il Clacsonatore: due trombe da nave e nessuna barca."""
    incrocio("alba", lit=0, at=(-2.9, 2.6, 0))
    yield
    with posed((0.2, 0.1, 0), (0, 0, 16)):
        car("camion", "arancio", ((-1.0, 1.95, 0.45), (1.0, 1.95, 0.45)), ("grande", 0, 1.05, 0.85, 0.42), None, None, open_=0.35, tilt=24, iris="e2382e", pattern=low("blu", 0.75), w=3.1)
        for x in (-0.95, 0.95):
            tromba((x, -0.4, 3.45), (0, x * 22, 0), 1.3, "f7c23a", bulb=None)
        for x in (-0.55, 0.55):
            ball("lampada", (x * 0.6, -1.55, 3.5), 0.16, flat("fff2a0", glow=1))
    waves((-1.2, -1.0, 5.6), 115, 2, 0.4, 0.35, 0.6)
    waves((1.9, -1.0, 5.5), 60, 2, 0.4, 0.35, 0.6)
    return view((0.1, 0, 3.0), 69)


def card_51():
    """Plobrax della Sbarra Alzata: la alza lui, con lo strappo."""
    ingresso(bar=False)
    yield
    with posed((0, 0.2, 0)):
        car("utilitaria", "verde", "fari", "denti", (1.75, -1.2, 4.1, "presa"), (-1.75, -1.2, 4.1, "presa"), open_=0.4, tilt=26, iris="e2382e", w=2.8, pattern=low("nero", 0.85))
        tube("fascia", [(-1.15, -0.95, 2.5, 0.14), (-0.5, -1.15, 2.5, 0.14), (0.5, -1.15, 2.5, 0.14), (1.15, -0.95, 2.5, 0.14)], flat("e2382e"))
    striped_pole((-2.4, -1.4, 4.3), (0, 0, 0), 4.8, 0.14)
    for x in (-2.35, 2.35):
        wheel((x, -1.4, 4.3), 0.85, 0.3, "ffd23a")
        wheel((x * 0.88, -1.4, 4.3), 0.6, 0.22, "e2382e")
    drops(((-0.9, -1.4, 5.2), (0.9, -1.4, 5.4)), 1.2)
    strokes((0, -1.4, 4.9), (70, 90, 110), 0.7, 1.1)
    return view((0, 0, 2.9), 58)


def card_52():
    """Spegamino il Sorpassatore: vista panoramica, assicurazione altissima."""
    autostrada("alba")
    yield
    with posed((0.1, 0, 2.9), (0, 5, 18), 0.86):
        car("berlina", "giallo", "fari", "riso", (2.1, -1.5, 2.6, "aperta"), None, open_=0.45, iris="4fa84a", wheels=None, look=(0.2, -1, -0.5), pattern=stripes("arancio", 0.8))
    for x, y in ((-1.3, -1.6), (1.25, -1.0), (-0.9, 1.2), (1.6, 1.6)):
        tube("trampolo", [(x, y, 0.4, 0.09), (x * 0.95, y * 0.85, 3.5, 0.09)], flat(STEEL, coat=0.8), per=2)
        wheel((x, y, 0.45), 0.45, 0.32, rot=(0, 0, 18))
    with posed((-0.05, 0.1, 0), (0, 0, 18), 0.5):
        car("tonda", "antracite", "rana", "oh", None, None, open_=0.95, pupil=0.3, look=(0.1, -1, 0.9), w=3.0)
    return view((0, 0, 2.9), 64)


def card_53():
    """Speruffo della Sbarra Alzata: mangia un biglietto, ne sputa due."""
    ingresso(booth=False, bar=False, time="tramonto")
    yield
    with posed((0.25, 0, 0), (0, 0, -14)):
        beast([((0, 0, 2.0), (1.5, 1.1, 1.75), (0, 0, 0), 4, 6), ((0, 0, 0.25), (1.65, 1.25, 0.28), (0, 0, 0), 4, 6)], color="ghiaccio", eyes=((-0.62, 2.95, 0.5), (0.62, 2.95, 0.5)), mouth=("grande", 0, 1.65, 0.95, 0.5),
              hands=(((1.35, -2.2, 1.9), "presa", (1.45, -0.3, 2.0)), ((-2.2, -1.2, 2.6), "aperta", (-1.45, -0.3, 2.0))), pattern=low("blu", 0.8), open_=0.7, tilt=14, iris="e2763a")
        box("tetto", (3.7, 3.0, 0.35), flat("e2483c", coat=0.3), (0, 0, 3.85), bevel=0.1)
        for i in range(-3, 4):
            box("tenda", (0.5, 0.1, 0.42), flat("e2483c" if i % 2 else WHITE), (i * 0.52, -1.5, 3.62), bevel=0.04)
    ticket((1.05, -2.5, 2.4), (0, 18, 0), 0.85)
    for x, z, a in ((-0.9, 0.35, 30), (1.4, 0.3, -40)):
        ticket((x, -2.3, z), (-50, 0, a), 0.7)
    barrier((-2.4, 0.9, 0), 78, 4.6)
    return view((0, 0, 2.8), 69)


def card_54():
    """Rinocchio il Neopatentato: prima parola, "retromarcia"."""
    pista(cones=((3.1, 2.8),))
    yield
    with posed((0, 0.1, 0), (0, 0, -8), 0.95):
        s = car("tonda", "rosa", ((-0.8, 1.72, 0.58), (0.8, 1.72, 0.58)), None, (2.1, -1.4, 3.1, "aperta"), (-2.1, -1.4, 3.0, "aperta"), open_=0.92, pupil=0.62, iris="3f86e8", w=3.2, l=3.6)
        p = s.front(0, 0.98)
        lathe("scudo", [(0, 0), (0.46, 0), (0.42, 0.1), (0, 0.12)], flat("ffd23a", coat=0.6), p + V((0, -0.02, 0)), (90, 0, 0))
        ball("succhietto", p + V((0, -0.26, 0)), 0.17, flat("4fc07a", coat=0.6))
        tube("anello", [(math.cos(a * math.tau / 12) * 0.24, p.y - 0.4, p.z - 0.22 + math.sin(a * math.tau / 12) * 0.24, 0.05) for a in range(13)], flat("4fc07a", coat=0.6))
        top = s.top(0, 0.35)
        lathe("cuffia", [(1.02, -0.45), (0.95, 0.0), (0.6, 0.35), (0, 0.45)], flat("fffaf0"), top)
        tube("fiocco", [(*(top + V((-0.45, -0.3, 0.6))), 0.26), (*(top + V((0, -0.35, 0.45))), 0.1), (*(top + V((0.45, -0.3, 0.6))), 0.26)], flat("3f86e8"))
    for x, c in ((-2.0, "e2483c"), (-1.75, "3f86e8")):
        box("cubo", (0.62, 0.62, 0.62), flat(c, coat=0.3), (x, -2.2 + (x + 2), 0.31 if x < -1.9 else 0.93), (0, 0, 20 if x < -1.9 else -12), bevel=0.06)
    return view((0, 0, 2.5), 72)


def card_55():
    """Gnorugnac il Sorpassatore: aerodinamica della linguaccia."""
    autostrada("tramonto")
    yield
    with posed((-0.1, -0.2, 0), (0, -4, -36), (1.0, 1.0, 0.92)):
        car("bolide", "viola", ((-0.95, 1.05, 0.46), (0.95, 1.05, 0.46)), ("grande", 0, 0.58, 0.8, 0.24), None, None, open_=0.35, tilt=20, l=4.6, w=3.2, iris="ffd23a", pattern=band("lime"), plate=False, bumper=False)
        tube("linguaccia", [(0.1, -2.2, 0.62, 0.28), (0.9, -2.8, 0.36, 0.3), (1.9, -2.3, 0.3, 0.3), (2.2, -1.2, 0.8, 0.28), (2.4, -0.2, 1.5, 0.2)], flat("ff7f96", coat=0.7), squash=0.3)
        for x in (-1.0, 1.0):
            tube("montante", [(x, 1.7, 1.2, 0.08), (x, 1.9, 2.1, 0.08)], flat(INK), per=2)
        box("alettone", (3.4, 0.7, 0.14), flat("b7dc3f", coat=0.5), (0, 1.95, 2.15), (-8, 0, 0), bevel=0.05)
    wind(((-2.6, -1.2, 3.6), (0.6, 2.6, 4.2), (-2.0, 0.2, 4.8), (1.4, 2.6, 0.5), (0.8, 2.5, 3.4)))
    return view((0, 0, 2.3), 72)


def card_56():
    """Bronzzinocchio Senza Freccia: arco sì, frecce mai."""
    strada("alba", seed=22)
    yield
    with posed((0, 0, 0), (0, 0, -12)):
        car("tonda", "rosso", "rana", "muso", (2.05, -1.9, 2.3, "presa"), (-1.1, -2.4, 2.0, "presa"), open_=0.7, tilt=-22, look=(0.4, -1, -0.1), iris="4fa84a", pattern=spots("rosa", 1.1))
        for q in (-1, 1):
            k.feathers("ala", [((q * 1.2, 0.6, 2.2), (q, 0.1, 0.9 - i * 0.3), (0, -1, 0), 1.8 - i * 0.2, 0.3, lambda t: rgb("ffffff")) for i in range(5)], k.skin("ala"))
        lathe("aureola", [(0.5, 0), (0.62, 0), (0.62, 0.1), (0.5, 0.1), (0.5, 0)], flat("ffe27a", glow=1), (0, 0.3, 3.75), (12, 0, 0))
    tube("arco", [(1.3, -2.5, 4.1, 0.05), (1.95, -2.5, 3.5, 0.09), (2.1, -2.5, 2.4, 0.11), (1.95, -2.5, 1.3, 0.09), (1.3, -2.5, 0.7, 0.05)], flat("c98a3c", coat=0.5))
    tube("corda", [(1.3, -2.5, 4.1, 0.025), (1.3, -2.5, 0.7, 0.025)], flat(WHITE), per=2, seg=6)
    heart((-1.7, -1.2, 5.4), 0.7)
    return view((0.25, 0, 2.8), 65)


def card_57():
    """Gnorumino il Sorpassatore: passa sotto."""
    autostrada()
    yield
    with posed((0.1, 0.4, 1.55), (0, 0, -16), 0.95):
        car("camion", "blu", "fari", "oh", (2.0, -1.3, 3.0, "aperta"), (-2.0, -1.3, 3.0, "aperta"), open_=0.98, pupil=0.3, look=(0, -1, -0.9), wheels=None, iris="ffb52e", w=3.2)
    for x in (-1.6, 1.75):
        for y in (-0.9, 1.5):
            tube("asse", [(x, y, 0.8, 0.12), (x, y, 2.2, 0.12)], flat(DARK), per=2)
            wheel((x * 1.05, y, 0.8), 0.8, 0.45, rot=(0, 0, -16))
    with posed((-0.05, -1.5, 0), (0, 0, 24), (0.62, 0.62, 0.5)):
        car("bolide", "arancio", "fari", "riso", None, None, open_=0.5, iris="4fa84a", w=2.9, pattern=band("panna"), cap="ffd23a")
    wind(((0.9, 2.2, 0.35), (1.0, 2.4, 0.8)), y=-2.2)
    return view((0, 0, 2.8), 69)


def card_58():
    """Sgranenocchio del Posto Riservato: dorme con un occhio solo. Ne ha uno."""
    riservato("6f8f7a", symbol="corona", chains=False)
    yield
    rng = random.Random(9)
    for i in range(16):
        a = i * 0.62
        d = 1.0 + 0.08 * i
        wheel((math.cos(a) * d * 1.2, -0.6 + math.sin(a) * d, 0.24 + (0.45 if i % 3 == 0 else 0)), 0.55, 0.38, rng.choice(["ffd23a", STEEL, "e2382e", "fff1d2"]), rot=(0, 82, i * 40))
    with posed((0, -0.1, 0.8)):
        beast([((-0.85, -1.4, 1.0), (1.05, 0.95, 0.75), (0, 0, 0), 4, 3), ((-0.85, -2.0, 0.75), (0.85, 0.7, 0.45), (0, 0, 0), 4, 3.4)],
              [[(-0.7, -0.9, 0.9, 0.7), (0.9, -0.7, 0.85, 0.95), (1.5, 0.6, 0.9, 0.95), (0.2, 1.4, 1.1, 0.8), (-1.3, 1.2, 1.3, 0.5), (-1.9, 0.5, 2.1, 0.3), (-1.7, 0.2, 3.0, 0.1)]], "verde",
              ((-0.85, 1.55, 0.62, 0.45),), ("sorriso", -0.85, 0.72, 0.6, 0.1), (), low("lime", 0.75), tilt=0, iris="ffd23a", pupil=0.3)
        for i, (x, y, z) in enumerate(((0.3, -0.75, 1.75), (1.05, -0.4, 1.85), (1.55, 0.4, 1.9), (1.1, 1.1, 1.95), (0.2, 1.4, 1.95))):
            cono((x, y, z), 0.55, (0, (x - 0.5) * 14, 0))
        for q in (-1, 1):
            tube("corno", [(-0.85 + q * 0.6, -1.2, 1.6, 0.17), (-0.85 + q * 0.85, -1.1, 2.1, 0.12), (-0.85 + q * 0.75, -1.0, 2.6, 0.02)], flat(CREAM, coat=0.4))
    puff((-1.95, -2.2, 1.9), 0.35)
    puff((-2.1, -2.2, 2.6), 0.5)
    return view((0, 0, 2.2), 70, (-0.8, -11, 5.0))


def card_59():
    """Plofolauro della Sbarra Alzata: rossa alla fragola, bianca al dentifricio."""
    ingresso("menta", bar=False)
    yield
    box("colonnina", (0.9, 0.8, 1.7), flat("ffc933", coat=0.4), (1.9, 0.6, 0.85), bevel=0.08)
    with posed((-0.35, 0, 0), (0, 5, 14)):
        mob(4.4, 2.9, "uovo", "rosa", 1, "riso", (1.65, -1.25, 3.3, "presa", 0.52), (-1.7, -0.9, 1.7, "aperta", 0.42), open_=0.65, spots="viola", coat="strisce", head=("antenne",), iris="4fa84a", look=(0.5, -1, 0.1), belly="fff1d2")
    striped_pole((1.55, -1.75, 0.7), (0, -86, 0), 5.0, 0.2)
    for x, z in ((1.55, 5.75), (2.0, 5.5)):
        ball("morso", (x, -1.9, z), 0.24, flat("9be0c0"))
    tube("lingua", [(-0.1, -1.55, 1.62, 0.2), (0.6, -2.05, 1.75, 0.22), (1.3, -2.05, 2.3, 0.2)], flat("ff7f96", coat=0.7), squash=0.4)
    drops(((1.2, -2.0, 1.9), (1.9, -2.0, 1.5)), 0.9, "ffd0e0")
    return view((0.05, 0, 3.0), 69)


def card_60():
    """Patbilauro del Posto Riservato: non sei in lista."""
    riservato("5a5480", symbol="divieto", carpet=True)
    yield
    beast([((0, 0, 2.0), (1.2, 1.0, 1.95), (0, 0, 0), 4, 3.2, 0.12), ((0, 0, 0.16), (1.5, 1.3, 0.18), (0, 0, 0), 4, 6)], color="antracite", eyes=((-0.45, 2.95, 0.42), (0.45, 2.95, 0.42)), mouth=("broncio", 0, 2.25, 0.5, 0.14),
          hands=(((0.75, -1.45, 1.35), "aperta", (1.15, -0.1, 2.0), 1.25), ((-0.75, -1.5, 1.6), "aperta", (-1.15, -0.1, 2.0), 1.25)), pattern=lambda p, n: "ffd23a" if (0.45 < p.z < 0.8 or 3.35 < p.z < 3.6) and abs(p.x) < 1.25 and p.y > -1.3 else None,
          open_=0.35, tilt=16, iris="ffd23a")
    tube("auricolare", [(1.02, -0.5, 2.9, 0.06), (1.2, -0.6, 2.5, 0.05), (1.0, -0.8, 2.2, 0.05), (1.15, -0.7, 1.9, 0.05)], flat(WHITE), seg=8)
    ball("cuffia", (1.02, -0.45, 2.95), 0.15, flat(INK))
    tube("farfallino", [(-0.45, -1.05, 1.98, 0.2), (0, -1.12, 1.98, 0.07), (0.45, -1.05, 1.98, 0.2)], flat("e2382e", coat=0.4), per=3)
    with posed((-1.85, -1.7, 0), (0, 0, 24), 0.34):
        car("tonda", "lime", "rana", "boh", None, None, open_=0.9, look=(0.4, -1, 0.9), pupil=0.5)
    return view((0, 0, 2.6), 73)


def card_61():
    """Pattoffo in Doppia Fila: si sposta subito. Entro venerdì."""
    strada("alba", seed=24)
    yield
    with posed((0.1, 0, 0), (0, 0, -52)):
        car("bolide", "lime", ((-0.7, -1.9, 2.75, 0.44, 0.45), (0.7, -1.9, 2.6, 0.44, 0.45)), ("sorriso", 0, 0.95, 0.6, 0.12), None, None, iris="e2763a", w=2.7, l=4.2, mirrors=False, look=(-0.2, -1, 0),
            tubes=([(-0.55, -1.5, 1.0, 0.24), (-0.65, -1.75, 1.8, 0.18), (-0.7, -1.8, 2.6, 0.18)], [(0.55, -1.5, 1.0, 0.24), (0.65, -1.75, 1.8, 0.18), (0.7, -1.8, 2.5, 0.18)]))
        ball("guscio", (0, 0.75, 2.75), (0.8, 1.6, 1.6), flat("ff8ab0", coat=0.6))
        pts = []
        for i in range(36):
            a, r = -1.4 + i * 0.42, 1.42 * (1 - i / 38)
            pts.append((0.8 * math.sqrt(1 - (r / 1.6) ** 2) + 0.02, 0.75 + math.cos(a) * r, 2.75 + math.sin(a) * r, 0.09))
        tube("spirale", pts, flat("b0367a", coat=0.4), per=4, seg=10)
    ball("scia", (1.6, 1.4, 0.02), (1.6, 0.5, 0.03), flat("d8f0c0", coat=0.9), (0, 0, 40))
    ball("scia", (-0.3, -0.4, 0.02), (1.5, 0.9, 0.03), flat("d8f0c0", coat=0.9), (0, 0, 40))
    return view((0, 0, 2.5), 67)


def card_62():
    """Gruzzinocchio in Doppia Fila: litigano su chi doveva mettere le quattro frecce."""
    strada(seed=25)
    yield
    with posed((-1.12, -0.1, 0), (0, -4, 20), 0.74):
        car("utilitaria", "giallo", "fari", "urlo", None, (-2.0, -1.2, 3.6, "aperta"), open_=0.45, tilt=24, look=(0.6, -1, 0.1), iris="e2382e", w=2.6, mirrors=False)
    with posed((1.12, -0.1, 0), (0, 4, -20), 0.74):
        car("utilitaria", "giallo", "uno", "denti", (2.0, -1.2, 3.6, "aperta"), None, open_=0.45, look=(-0.6, -1, 0.1), iris="3f86e8", w=2.6, mirrors=False, pattern=stripes("arancio", 0.8))
    block("coda", (0, 1.7, 1.0), (1.9, 1.1, 0.75), flat("ffc933", coat=0.5), n=4)
    for x, z in ((-0.1, 4.5), (0.15, 5.1)):
        tube("saetta", [(x, -1.2, z + 0.4, 0.02), (x + 0.2, -1.2, z + 0.1, 0.07), (x - 0.05, -1.2, z + 0.05, 0.07), (x + 0.1, -1.2, z - 0.3, 0.01)], flat("fff04a", glow=1), per=1, seg=6)
    return view((0, 0, 2.6), 68)


def card_63():
    """Blatolauro Senza Freccia: quale freccia? Io? Mai vista."""
    strada("tramonto", seed=26, meters=False)
    yield
    arrow((1.15, 1.3, 4.5), (0, -58, 0), 1.7)
    arrow((-1.3, 1.6, 4.3), (0, -120, 0), 1.35, "ffd23a")
    with posed((0, -0.2, 0), (0, 0, 8)):
        car("furgone", "rosa", ((-0.85, 1.75, 0.5), (0.75, 1.75, 0.5)), ("o", 0.1, 1.0, 0.24, 0.22), (1.75, 1.2, 2.9, "presa"), (-1.75, 1.2, 2.7, "presa"), open_=0.75, look=(-0.5, -1, 0.75), iris="3cc6cf", w=2.8, pattern=low("panna", 0.7))
    notes(((-1.9, -1.4, 5.2, -10), (0.2, -1.4, 5.7, 12)))
    drops(((1.6, -1.9, 3.3),), 1.3)
    return view((0, 0, 2.8), 70)


def card_64():
    """Grunenocchio il Clacsonatore: un, due, tre, tutti insieme in si bemolle."""
    incrocio("tramonto", at=None)
    yield
    box("pedana", (5.0, 1.6, 0.8), flat("b8743c"), (0, 1.4, 0.4), bevel=0.06)
    box("pedana", (5.0, 1.0, 1.9), flat("9a5a34"), (0, 2.6, 0.95), bevel=0.06)
    for x, y, z, c, e, m in ((-1.55, 1.2, 0.8, "rosa", "fari", "urlo"), (0, 2.4, 1.9, "turchese", "uno", "urlo"), (1.6, 1.2, 0.8, "lime", "rana", "oh")):
        with posed((x, y, z), (0, 0, -x * 8), 0.46):
            s = car("tonda", c, e, m, None, None, open_=0.4 if e != "rana" else 0.8, l=3.2, w=3.0, look=(0, -1, -0.2), iris="e2763a")
            tromba(s.top(0, 0.3), (0, -x * 14, 0), 1.6, bulb=None)
    with posed((0.1, -1.7, 0), (0, 0, 28), 0.62):
        car("berlina", "nero", "fari", "gola", (2.0, -1.4, 3.6, "presa"), (-2.0, -1.4, 3.2, "aperta"), open_=0.5, tilt=18, iris="ffd23a", pattern=band("panna", 0.55))
        tube("farfallino", [(-0.5, -2.2, 0.42, 0.24), (0, -2.35, 0.42, 0.08), (0.5, -2.2, 0.42, 0.24)], flat("e2382e", coat=0.4), per=3)
    tube("bacchetta", [(1.42, -2.35, 2.2, 0.05), (2.0, -2.35, 3.4, 0.025)], flat(WHITE), per=2)
    notes(((-2.0, -1.0, 4.6, -10), (0.3, -1.0, 5.5, 12), (2.0, -1.0, 4.6, -6)))
    return view((0, 0, 2.9), 68)


def card_65():
    """Pattomino il Neopatentato: l'istruttore ha preso precauzioni."""
    pista("giorno", cones=((-3.2, 3.6),))
    yield
    with posed((0.1, 0, 0.1), (0, -5, 10)):
        cone_beast("arancio", 3.6, 1.15, ((-0.38, 2.1, 0.42), (0.38, 2.1, 0.42)), ("storta", 0, 1.3, 0.5, 0.14), (1.85, -1.2, 1.9, "presa"), (-1.7, -1.4, 1.9, "presa"), open_=0.95, pupil=0.28, look=(-0.4, -1, 0), iris="4fa84a")
        lathe("pentola", [(0.62, 0), (0.7, 0.0), (0.66, 0.75), (0.5, 0.85), (0, 0.88)], flat(STEEL, coat=0.9), (0, 0, 2.8))
        tube("manico", [(0.6, 0, 3.0, 0.07), (1.5, -0.1, 3.05, 0.09)], flat(RUBBER), per=2)
        box("corazza", (1.7, 0.7, 0.75), flat("b8c0d4", coat=0.9), (0, -0.62, 0.62), bevel=0.12)
    # lo scudo è un coperchio, la spada un ombrello
    lathe("scudo", [(0, 0), (0.95, 0), (0.85, 0.16), (0, 0.24)], flat("e2483c", coat=0.8), (-1.5, -1.75, 1.7), (90, 0, 0))
    ball("umbone", (-1.5, -2.05, 1.7), 0.2, flat("f7c23a", coat=0.9))
    paddle((1.95, -1.55, 2.3), (0, 2, 0), 0.9)
    with posed((2.35, 3.2, 0), (0, -18, -24), 0.5):
        car("tonda", "giallo", "rana", "urlo", None, None, open_=0.98, pupil=0.3)
    drops(((-1.0, -1.2, 4.4), (1.2, -1.2, 4.6)), 1.2)
    return view((0.1, 0, 2.6), 68)


def card_66():
    """Plotto del Terzo Piano: il manuale non dice che non può."""
    terrazza("alba")
    yield
    box("trampolino", (1.7, 4.4, 0.2), flat("c98a3c"), (0.2, 0.4, 1.6), bevel=0.04)
    for x in (-0.5, 0.9):
        box("cavalletto", (0.2, 0.5, 1.5), flat("9a5a34"), (x, 1.4, 0.75), bevel=0.03)
        box("cavalletto", (0.2, 0.5, 1.5), flat("9a5a34"), (x, -0.8, 0.75), bevel=0.03)
    with posed((0.2, 0.2, 1.75), (0, 6, -18), 0.76):
        s = car("utilitaria", "ghiaccio", "fari", "denti", None, None, open_=0.8, iris="e2763a", pattern=band("rosso"), l=3.7)
        for q in (-1, 1):
            tube("listello", [(q * 1.2, 0.2, 2.1, 0.07), (q * 3.3, 0.2, 3.7, 0.05)], flat("c98a3c"), per=2)
            k.feathers("ala", [((q * (1.3 + i * 0.27), 0.15, 2.15 + i * 0.2), (q * 0.32, 0, -1), (0, -1, 0), 1.5 - abs(i - 3) * 0.1, 0.26, lambda t: rgb("fff6e0")) for i in range(8)], k.skin("ala"))
        top = s.top(0, 0.1)
        for q in (-0.42, 0.42):
            lathe("occhialone", [(0.28, 0), (0.42, 0), (0.42, 0.16), (0.28, 0.16), (0.28, 0)], flat("f7c23a", coat=0.8), top + V((q, -0.65, 0.05)), (62, 0, 0))
            lathe("lente", [(0, 0), (0.3, 0), (0, 0.06)], flat("ff9a5a", coat=0.9), top + V((q, -0.68, 0.08)), (62, 0, 0))
    wind(((-2.4, -1.6, 5.4), (1.4, 2.5, 5.9)))
    return view((0.25, 0, 3.2), 62)


def card_67():
    """Patrutto il Neopatentato: capitolo uno, il volante. Tenerlo dal lato giusto."""
    pista()
    yield
    with posed((0, 0.1, 0), (0, 4, 8)):
        car("berlina", "arancio", ((-0.8, -1.2, 2.3, 0.55, 0.85), (0.8, -1.2, 2.3, 0.55, 0.85)), None, (1.3, -2.75, 1.5, "presa"), (-1.3, -2.75, 1.5, "presa"), look=(0, -0.8, -0.75), iris="3f86e8", tilt=-20, pattern=spots("giallo", 1.0))
    t = empty((0.05, -3.0, 1.15), (-16, 0, 4), 0.9)
    for s in (-1, 1):
        box("copertina", (1.45, 0.08, 1.75), flat("e2483c", coat=0.3), (s * 0.72, 0, 0), (0, 0, s * 12), parent=t, bevel=0.03)
        box("pagine", (1.32, 0.12, 1.6), flat(WHITE), (s * 0.7, 0.08, 0), (0, 0, s * 12), parent=t, bevel=0.03)
    # l'auto disegnata in copertina è a ruote in su
    box("scocca", (0.85, 0.05, 0.28), flat("ffd23a"), (0.72, -0.12, 0.05), (0, 0, 12), parent=t, bevel=0.02)
    box("tetto", (0.5, 0.05, 0.25), flat("ffd23a"), (0.72, -0.12, -0.2), (0, 0, 12), parent=t, bevel=0.02)
    for q in (0.48, 0.96):
        ball("ruota", (q, -0.13, 0.26), (0.12, 0.05, 0.12), flat(INK)).parent = t
    lathe("volante", [(0.22, 0), (0.32, 0), (0.32, 0.05), (0.22, 0.05), (0.22, 0)], flat("ffd23a"), (-0.72, -0.1, 0), (90, 0, -12), parent=t)
    for x, z in ((-1.6, 4.4), (1.5, 4.7), (0.2, 5.2)):
        tube("dubbio", [(x - 0.2, -1.2, z + 0.25, 0.07), (x, -1.2, z + 0.5, 0.08), (x + 0.22, -1.2, z + 0.25, 0.08), (x + 0.02, -1.2, z, 0.07), (x, -1.2, z - 0.2, 0.06)], flat("ffffff", glow=1), seg=8)
        ball("punto", (x, -1.2, z - 0.45), 0.08, flat("ffffff", glow=1))
    return view((0, 0, 2.5), 70)


def card_68():
    """Patfognac del Grattino: ha chiesto il resto con educazione. Poi così."""
    strada("notte", seed=28, meters=False)
    yield
    with posed((0.1, 0, 0), (0, 0, 6)):
        mob(4.0, 3.0, "pera", "verde", 3, "denti", (1.0, -1.4, 4.6, "presa", 0.55), (-1.0, -1.4, 4.6, "presa", 0.55), open_=0.45, tilt=22, coat="strisce", spots="lime", head=("corna",), iris="ffd23a", tail=True)
    t = empty((0.1, -1.45, 4.75), (0, 97, 6))
    tube("palo", [(0, 0, -1.7, 0.18), (0, 0, 1.2, 0.18)], flat(DARK, coat=0.6), per=2).parent = t
    ball("base", (0, 0, -1.75), (0.6, 0.6, 0.16), flat(DARK)).parent = t
    with posed((1.65, -1.5, 4.55), (0, 14, 4), 0.6):
        beast([((0, 0, 0), (0.95, 0.55, 1.0), (0, 0, 0), 4, 4), ((0, 0, 0.8), (0.97, 0.55, 0.55))], color="rosso", eyes=((-0.4, 0.5, 0.36), (0.4, 0.5, 0.36)), mouth=("grande", 0, -0.35, 0.6, 0.36), open_=0.98, pupil=0.25, iris="3f86e8")
    for x, z, a in ((1.5, 3.2, 20), (1.9, 2.4, 60), (1.6, 1.5, -30), (2.1, 3.4, 5), (1.75, 0.8, 40)):
        ball("moneta", (x, -1.6, z), (0.2, 0.06, 0.2), flat("f7c23a", coat=0.9), (0, 0, a))
    coins(((1.6, -1.5, 0, 3), (2.1, -1.2, 0, 2), (1.2, -1.9, 0, 1)))
    return view((0.1, 0, 3.0), 67)


def card_69():
    """Gnolazilla del Grattino: tempo scaduto, scaduto, scadutissimo."""
    strada(seed=29, meters=False)
    yield
    with posed((-0.2, -0.1, 0), (0, 0, 0), 1.05):
        meter_beast("viola", 4.6, "urlo", (1.75, -1.2, 2.7, "presa"), (-1.8, -0.9, 4.2, "punta"), w=1.15, bend=-0.45, eyes=((-0.98, 4.3, 0.44), (0.08, 4.3, 0.44)), open_=0.95, pupil=0.27, iris="ffb52e")
    c = V((1.75, -1.6, 3.55))
    red, gold = flat("e2382e", coat=0.8), flat("f7c23a", coat=0.9)
    lathe("sveglia", [(0, 0), (0.85, 0), (0.85, 0.4), (0.7, 0.5), (0.7, 0.42), (0, 0.42)], red, c, (90, 0, 0))
    lathe("quadrante", [(0, 0), (0.68, 0), (0, 0.02)], flat(WHITE), c + V((0, -0.43, 0)), (90, 0, 0))
    for a, l in ((90, 0.5), (40, 0.36)):
        d = V((math.cos(math.radians(a)), 0, math.sin(math.radians(a))))
        tube("lancetta", [(*(c + V((0, -0.5, 0))), 0.05), (*(c + V((0, -0.5, 0)) + d * l), 0.03)], flat(INK), per=2, seg=8)
    for s_ in (-1, 1):
        ball("campana", c + V((s_ * 0.5, -0.2, 0.95)), (0.36, 0.3, 0.26), gold, (0, s_ * 30, 0))
        tube("piede", [(*(c + V((s_ * 0.5, -0.2, -0.65))), 0.09), (*(c + V((s_ * 0.7, -0.2, -1.0))), 0.07)], gold, per=2)
    waves(c + V((0, -0.2, 0.9)), 65, 3, 0.7, 0.26, 0.4)
    waves(c + V((0, -0.2, 0.9)), 125, 2, 0.75, 0.26, 0.35)
    return view((0.4, 0, 2.9), 63)


def card_70():
    """Cicnenocchio della Multa: cotta a puntino, con un filo d'olio."""
    strada("tramonto", seed=30)
    yield
    with posed((0, 0.6, 0.35)):
        car("tonda", "verde", "rana", "gola", (1.65, -2.3, 2.7, "presa"), (-1.65, -2.3, 2.5, "presa"), open_=0.6, look=(0.2, -1, -0.2), iris="e2763a", w=3.2, pattern=spots("lime", 1.4), bumper=False, plate=False)
    box("tavolo", (5.0, 1.5, 0.16), flat("c98a4c", coat=0.4), (0, -2.0, 1.02), bevel=0.05)
    for i in range(-5, 6):
        box("tovaglia", (0.46, 1.54, 0.06), flat("e2483c" if i % 2 else WHITE), (i * 0.46, -2.0, 1.1), bevel=0.01)
        box("falda", (0.46, 0.05, 0.6), flat("e2483c" if i % 2 else WHITE), (i * 0.46, -2.78, 0.82), bevel=0.01)
    lathe("piatto", [(0, 0), (0.5, 0), (0.95, 0.14), (0.9, 0.18), (0, 0.05)], flat("fbfdff", coat=0.8), (0, -2.1, 1.15))
    for i in range(3):
        sheet((-0.25 + i * 0.25, -2.1, 1.32 + i * 0.06), (-78, 0, -25 + i * 28), 0.8, bar=False)
    steel = flat(STEEL, coat=0.9)
    tube("forchetta", [(-1.65, -2.5, 2.1, 0.07), (-1.65, -2.5, 3.3, 0.06)], steel, per=2)
    for q in (-0.2, 0, 0.2):
        tube("rebbio", [(-1.65 + q * 0.6, -2.5, 3.25, 0.05), (-1.65 + q, -2.5, 3.45, 0.05), (-1.65 + q, -2.5, 3.9, 0.035)], steel, per=3, seg=8)
    sheet((-1.62, -2.62, 3.95), (0, -14, 0), 0.75)
    tube("coltello", [(1.65, -2.5, 2.2, 0.08), (1.65, -2.5, 3.0, 0.07)], flat("5a3a34"), per=2)
    tube("lama", [(1.65, -2.5, 3.0, 0.12), (1.66, -2.5, 3.6, 0.13), (1.6, -2.5, 4.0, 0.03)], steel, squash=0.4)
    return view((0, 0, 2.6), 70)


def card_71():
    """Tafodorso il Clacsonatore: il semaforo ha chiesto il trasferimento."""
    incrocio(at=None, lit=0)
    yield
    with posed((-1.0, 0.1, 0), (0, -5, 42), 0.85):
        car("utilitaria", "rosso", "rana", ("grande", 0, 1.1, 1.05, 0.62), None, None, open_=0.3, tilt=22, iris="ffd23a", w=3.0, mirrors=False, look=(0.3, -1, 0))
    with posed((1.2, 0.3, 0), (0, 13, -14), 0.92):
        tube("palo", [(0, 0, 0, 0.14), (-0.1, 0, 1.4, 0.13), (0, 0, 2.7, 0.14)], flat("4a5068", coat=0.4))
        ball("base", (0, 0, 0.1), (0.5, 0.5, 0.14), flat("4a5068"))
        beast([((0, 0, 4.0), (0.72, 0.45, 1.45), (0, 0, 0), 4, 4.5)], color="nero", eyes=((0, 4.95, 0.42), (0, 4.02, 0.42)), mouth=("o", 0, 3.2, 0.24, 0.26), hands=(((1.15, -0.6, 4.9), "aperta", (0.65, 0, 3.8)), ((-0.55, -0.75, 2.75), "aperta", (-0.65, 0, 3.6))), open_=0.98, pupil=0.24, iris="ff4a3a", look=(-0.6, -1, -0.1))
    waves((0.0, -1.6, 1.7), 22, 3, 0.5, 0.36, 0.5)
    drops(((1.0, -1.2, 5.9), (2.5, -1.2, 5.6)), 1.2)
    return view((0.2, 0, 3.0), 57)


def card_72():
    """Riruldo il Neopatentato: "Freni!" "Come si dice, per favore?"."""
    pista("giorno", cones=((-2.8, 2.6),))
    yield
    with posed((0, 0.1, 0.35), (0, -9, 24), 0.9):
        car("berlina", "turchese", "fari", "riso", None, (-2.0, -1.6, 2.5, "aperta"), open_=0.7, iris="4fa84a", pattern=band("panna"))
        with posed((0, 0.2, 2.65), (8, 0, -10), 0.72):
            mob(3.0, 2.5, "uovo", "giallo", 2, "urlo", (1.35, -1.0, 0.1, "presa", 0.4), (-1.35, -1.0, 0.1, "presa", 0.4), legs=False, open_=0.98, pupil=0.25, head=("ciuffo",), iris="e2382e", belly=None)
    cono((1.9, -2.0, 1.6), 0.8, (20, 55, 0))
    cono((-2.0, -1.6, 0.2), 0.75, (0, -95, 0))
    wind(((1.5, 2.6, 1.0), (1.4, 2.5, 3.2)))
    drops(((-1.0, -1.2, 5.6), (1.1, -1.2, 5.9)), 1.2)
    return view((0, 0, 3.0), 69)


def card_73():
    """Plorulauro il Clacsonatore: offerta speciale, tre rumori al prezzo di uno."""
    spesa("tramonto")
    yield
    with posed((-0.2, 0, 0), (0, 0, 30), 0.98):
        cart("giallo", eyes=((-0.6, 2.8, 0.5), (0.6, 2.8, 0.38)), mouth="urlo", right=None, left=(-2.2, -1.9, 3.3, "presa"), open_=0.75, iris="9a6cf0", pattern=spots("rosso", 1.6))
        # la trombetta, il campanello e i piatti nel cestello
        tromba((0.55, 0.3, 3.1), (10, 28, 0), 1.35, "f7c23a", bulb="e2382e")
        lathe("piatto", [(0, 0.12), (0.2, 0.1), (0.75, 0), (0, -0.02)], flat("ffd34a", coat=0.9), (-0.5, 0.6, 3.5), (60, -20, 0))
        ball("tamburo", (0.1, 0.8, 2.6), (0.9, 0.7, 0.8), flat("3f86e8", coat=0.4))
    bell = V((-1.45, -2.9, 3.65))
    lathe("campanella", [(0, 0.62), (0.16, 0.6), (0.3, 0.3), (0.5, -0.05), (0.5, -0.14), (0, -0.05)], flat("f7c23a", coat=0.9), bell)
    ball("battaglio", bell + V((0.08, 0, -0.2)), 0.12, flat("9a5a34"))
    waves(bell, 180, 2, 0.75, 0.28, 0.4)
    waves((1.1, -0.6, 5.0), 60, 3, 0.5, 0.32, 0.5)
    return view((0, 0, 2.8), 69)


def card_74():
    """Bronfotto il Sorpassatore: onda perfetta, corsia di sinistra."""
    autostrada()
    yield
    with posed((-0.1, 0.2, 0), (0, -4, -34), 0.92):
        car("berlina", "antracite", "fari", "muso", open_=0.35, tilt=20, look=(0, -1, 0.9), iris="ffd23a", l=4.4)
    block("tavola", (0.1, 0, 2.95), (2.3, 0.62, 0.11), flat("ffd23a", coat=0.8), (0, -10, 20), n=2.4)
    block("riga", (0.1, 0, 2.99), (2.2, 0.14, 0.11), flat("e2483c", coat=0.8), (0, -10, 20), n=2.4)
    with posed((0.1, 0, 3.05), (0, -14, 22), 0.6):
        car("tonda", "arancio", "fari", "urlo", (2.7, -0.8, 2.9, "aperta"), (-2.6, -0.8, 1.9, "aperta"), open_=0.7, iris="3cc6cf", pattern=stripes("panna", 1.0), l=3.4)
    wind(((1.7, 2.7, 1.2), (1.6, 2.6, 2.0), (1.8, 2.7, 3.4)))
    return view((0, 0, 3.0), 67)


def card_75():
    """Tamino in Doppia Fila: torno subito."""
    strada("giorno", seed=31, meters=False)
    yield
    for x in (-2.45, 2.45):
        tube("lampione", [(x, 0.3, 0, 0.16), (x, 0.3, 6.6, 0.12)], flat("3f5a52", coat=0.4), per=2)
        lathe("lanterna", [(0, 0), (0.26, 0), (0.4, 0.5), (0.1, 0.75), (0, 0.8)], flat("fff2a0"), (x, 0.3, 6.4))
    for q in range(-3, 4):
        y = q * 0.32
        tube("amaca", [(-2.4, 0.3, 4.3, 0.04), (-1.7, 0.2 + y * 0.8, 2.7, 0.17), (-0.8, 0.2 + y * 1.4, 1.35, 0.19), (0, 0.2 + y * 1.5, 1.0, 0.19), (0.8, 0.2 + y * 1.4, 1.35, 0.19), (1.7, 0.2 + y * 0.8, 2.7, 0.17), (2.4, 0.3, 4.3, 0.04)], flat("e2483c" if q % 2 else WHITE), squash=0.5)
    with posed((0, 0.1, 1.45), (6, 0, 16), 0.78):
        s = car("tonda", "blu", "fari", ("grande", 0, 1.0, 0.42, 0.26), None, (-2.2, -1.6, 0.4, "aperta"), open_="dorme", l=3.5, pattern=spots("ghiaccio"))
        lathe("cappello", [(0, 0.5), (0.6, 0.45), (0.7, 0.1), (1.5, 0.0), (1.5, -0.1), (0, -0.1)], flat("ffd98a"), s.top(0, 0.2), (14, 4, 0))
    zeds((0.9, -1.2, 5.0), 1.0)
    return view((0, 0, 3.2), 69)


def card_76():
    """Gruccolauro della Multa: un cespuglio come tanti, coi baffi."""
    strada(seed=32)
    yield
    rng = random.Random(8)
    with posed((-0.6, 0.1, 0), (0, 0, 0), 0.95):
        for i in range(70):
            a, b = rng.uniform(-1, 1), rng.uniform(0, 1)
            x, z = a * 2.05, 0.4 + b * 3.7
            if (x / 2.1) ** 2 + ((z - 0.8) / 3.4) ** 2 > 1 or (abs(x) < 1.35 and 0.9 < z < 2.35):
                continue
            ball("foglie", (x, -1.0 + rng.uniform(-0.3, 0.8), z), rng.uniform(0.38, 0.55), flat(rng.choice(["4fae5c", "3f9450", "6abf5a"])))
        for x, z, c in ((-1.4, 3.0, "ff86ae"), (1.2, 3.2, "ffd23a"), (0.1, 3.9, "ff86ae"), (1.75, 1.6, "fffaf0"), (-1.8, 1.4, "ffd23a")):
            for i in range(5):
                ball("petalo", (x + math.cos(i * 1.257) * 0.16, -1.75, z + math.sin(i * 1.257) * 0.16), (0.12, 0.07, 0.12), flat(c))
            ball("cuore", (x, -1.8, z), 0.09, flat("c26a1c"))
        car("utilitaria", "turchese", "fari", None, open_=0.75, look=(0.8, -1, 0.1), iris="e2763a", mirrors=False, l=3.4)
        for s in (-1, 1):
            tube("baffo", [(0, -1.95, 0.98, 0.2), (s * 0.45, -2.0, 0.92, 0.2), (s * 0.95, -1.85, 1.15, 0.04)], flat("3a2a2a", coat=0.6))
        ball("nasone", (0, -2.05, 1.22), (0.26, 0.3, 0.26), flat("ffb48a", coat=0.4))
    with posed((1.95, 0.0, 0), (0, 0, -24), 0.68):
        cone_beast(mouth=("storta", 0, 1.1, 0.4, 0.14), left=(-1.5, -0.9, 2.3, "presa"), look=(-0.8, -1, 0), open_=0.5)
        cap((0, 0, 3.0), 0.8, (4, 6, 0))
    return view((0.1, 0, 2.6), 65)


def card_77():
    """Plodorso del Grattino: tre auto in fila, sosta gratis a vita."""
    multipiano("ff86ae", cars=False)
    yield
    with posed((-0.1, 0.1, 0), (0, -4, 8)):
        beast([((0, 0, 2.3), (1.55, 0.9, 2.0), (0, 0, 0), 4, 4.5, 0.05), ((0, 0, 0.2), (1.75, 1.15, 0.22), (0, 0, 0), 4, 6)], color="viola", eyes=((-0.6, 3.6, 0.5), (0.6, 3.6, 0.5)), mouth=("grande", 0, 1.15, 0.85, 0.42),
              hands=(((-2.2, -0.9, 3.9), "aperta", (-1.5, 0, 2.6)),), pattern=lambda p, n: "ffd23a" if abs(p.z - 2.9) < 0.1 and n.y < -0.3 else None, open_=0.95, iris="4fa84a", pupil=0.36)
        box("rulli", (2.3, 0.2, 0.95), flat("ffd23a", coat=0.8), (0, -0.92, 2.25), bevel=0.08)
        for i in (-1, 0, 1):
            box("rullo", (0.62, 0.16, 0.72), flat(WHITE), (i * 0.72, -0.98, 2.25), bevel=0.05)
            box("scocca", (0.46, 0.05, 0.16), flat("e2382e"), (i * 0.72, -1.08, 2.2), bevel=0.02)
            box("tetto", (0.26, 0.05, 0.16), flat("e2382e"), (i * 0.72, -1.08, 2.34), bevel=0.02)
            for q in (-0.13, 0.13):
                ball("ruota", (i * 0.72 + q, -1.1, 2.1), (0.07, 0.04, 0.07), flat(INK))
        tube("leva", [(1.55, -0.2, 2.4, 0.13), (2.0, -0.3, 2.5, 0.11), (2.1, -0.4, 3.6, 0.1)], flat(STEEL, coat=0.9))
        ball("pomello", (2.1, -0.4, 3.85), 0.32, flat("e2382e", coat=0.9))
        siren((0, 0, 4.25), 1.0, "ffd23a")
    rng = random.Random(4)
    for i in range(16):
        ball("moneta", (rng.uniform(-1.4, 1.2), -1.9 + rng.uniform(-0.6, 0.2), rng.uniform(0.15, 1.0)), (0.2, 0.06, 0.2), flat("f7c23a", coat=0.9), (rng.uniform(-40, 40), 0, rng.uniform(-60, 60)))
    coins(((-0.9, -2.3, 0, 3), (0.2, -2.6, 0, 2), (1.1, -2.2, 0, 4), (-1.7, -2.0, 0, 2)), 6)
    strokes((0, -0.8, 4.7), (150, 120, 60, 30), 0.65, 1.15, "fff6b0")
    return view((0, 0, 2.8), 63)


def card_78():
    """Fronenocchio in Doppia Fila: inspira parcheggio, espira clacson."""
    strada("alba", seed=33)
    yield
    for z, s in ((0, 1.5), (0.75, 1.35)):
        cono((0.1, -0.2, z), s)
    with posed((0.1, -0.2, 2.2), (0, -24, 14), 0.78):
        car("tonda", "viola", "fari", "riso", (2.3, -1.3, 2.9, "aperta"), (-2.3, -1.2, 1.9, "aperta"), open_="dorme", pattern=low("rosa", 0.85), iris="ffd23a")
        ball("neo", (0, -1.75, 2.02), 0.12, flat("ffd23a", coat=0.8))
    for s_ in (-1, 1):
        for i in range(2):
            tube("aura", [(0.1 + math.cos(a) * (2.35 + i * 0.25) * s_, 0.6, 3.6 + math.sin(a) * (2.2 + i * 0.25), 0.04) for a in (0.7, 0.9, 1.1, 1.3)], flat("ffffff", glow=1), seg=6)
    return view((0, 0, 3.1), 67)


def card_79():
    """Rildo della Multa: agente a due ruote, sorriso a zero."""
    strada(seed=34)
    yield
    with posed((0, 0.1, 0), (0, -6, -36)):
        scooter("ghiaccio", 0.42, "muso", bars=True, open_=0.5, iris="e2763a", pattern=low("blu", 1.1), cap="ffd23a")
    with posed((0.45, 0.35, 1.85), (0, -6, -10), 0.82):
        b, face = mob(3.0, 2.3, "fagiolo", "blu", 2, "muso", (1.75, -1.2, 2.2, "presa", 0.5), (-1.55, -1.3, 2.5, "presa", 0.5), legs=False, open_=0.4, tilt=24, iris="ffd23a", belly=None)
        cap(face.top(0, -0.14), 1.2, (6, -6, 0))
    for i in range(3):
        sheet((2.0 - i * 0.12, -1.35 - i * 0.06, 4.0 + i * 0.1), (0, 8 + i * 9, 0), 0.75)
    tube("penna", [(-0.95, -1.5, 3.75, 0.08), (-0.75, -1.5, 4.55, 0.07)], flat("e2382e", coat=0.7), per=2)
    siren((0.85, 1.3, 2.0), 0.9, "3f86e8")
    for x, z, a in ((-2.0, 5.4, 25), (-2.1, 1.0, -30)):
        sheet((x, -0.6, z), (0, a, 0), 0.55)
    return view((0, 0, 3.0), 69)


def card_80():
    """Tambadorso del Terzo Piano: altezza massima, più o meno."""
    multipiano("4fc07a", low_=True)
    box("trave", (14, 2.6, 2.2), flat("d8d2e2"), (0, 0.4, 4.45), bevel=0.05)
    for i in range(-7, 8):
        box("banda", (0.5, 0.05, 0.5), flat("ffc933" if i % 2 else INK), (i * 0.5, -0.92, 3.65), bevel=0.005)
    yield
    with posed((0, -0.3, 0), (0, 0, 0), (1.12, 1.0, 0.98)):
        car("furgone", "rosa", ((-0.95, 1.75, 0.58), (0.95, 1.75, 0.58)), ("grande", 0, 0.98, 0.7, 0.24), (1.75, -1.2, 3.25, "aperta"), (-1.75, -1.2, 3.25, "aperta"), open_=0.98, pupil=0.26, look=(0, -1, 0.7), iris="4fa84a", w=2.9, pattern=stripes("panna", 1.1))
    strokes((0, -1.6, 3.3), (168, 150, 30, 12), 1.9, 2.3)
    drops(((-1.0, -2.0, 0.75 + 2.2), (1.0, -2.0, 3.0)), 1.1)
    for x, z in ((-1.9, 2.9), (2.0, 2.7), (0.5, 3.1)):
        box("calcinaccio", (0.24, 0.2, 0.18), flat("b8b0cc"), (x, -1.5, z), (20, 40, x * 30), bevel=0.04)
    return view((0, 0, 2.5), 65)


def card_81():
    """Patccodorso il Neopatentato: il parcheggio in salita gli è venuto benissimo."""
    pista("giorno", cones=((-2.7, 2.2), (2.9, 1.2)))
    yield
    trunk = flat("8c5a34")
    tube("tronco", [(0.2, 0.4, 0.55, 0.62), (0.15, 0.4, 1.4, 0.5), (0.2, 0.4, 3.0, 0.42)], trunk)
    lathe("radici", [(0, 0), (1.05, 0), (0.75, 0.25), (0.6, 0.7), (0, 0.7)], trunk, (0.2, 0.4, 0))
    for a, b in (((0.2, 0.3, 2.0), (-2.1, 0.1, 3.4)), ((0.2, 0.3, 2.2), (2.2, 0.1, 3.3))):
        tube("ramo", [(*a, 0.32), (*b, 0.2)], trunk, per=2)
    rng = random.Random(3)
    for x, z, r in ((-1.9, 4.0, 0.9), (1.95, 3.9, 0.95), (-1.6, 5.4, 1.0), (1.6, 5.5, 1.0), (0, 6.4, 1.1), (-0.8, 6.1, 0.8), (0.9, 6.2, 0.8)):
        ball("chioma", (x, 1.4, z), r, flat(rng.choice(["4fae5c", "3f9450", "6abf5a"])))
    with posed((0.05, -0.1, 3.0), (8, -13, 16), 0.86):
        s = car("utilitaria", "giallo", "fari", "boh", (2.2, -1.3, 2.7, "aperta"), (-2.2, -1.2, 1.2, "aperta"), open_=0.98, pupil=0.32, look=(0.3, -1, -0.6), iris="4fa84a", pattern=low("rosso", 0.8))
        # il nido sul tetto
        lathe("nido", [(0, 0), (0.6, 0.05), (0.78, 0.35), (0.6, 0.38), (0, 0.2)], flat("b8803c"), s.top(0, 0.4))
        for q in (-0.22, 0.2):
            ball("uovo", s.top(q, 0.35, 0.42), (0.19, 0.19, 0.25), flat("bfe6f0", coat=0.5))
    for x, z, c in ((-2.1, 3.1, "4fae5c"), (1.9, 2.7, "6abf5a"), (-1.4, 2.2, "4fae5c")):
        ball("foglia", (x, -1.4, z), (0.2, 0.05, 0.12), flat(c), (0, x * 30, 0))
    return view((0, 0, 3.4), 65)


def card_82():
    """Patrupone il Clacsonatore: ha studiato al conservatorio. Lo hanno chiuso."""
    incrocio("notte", lit=0, at=(-2.8, 3.0, 0))
    yield
    with posed((0, 0.1, 0), (0, 0, 10)):
        s = car("utilitaria", "arancio", "fari", ("o", 0, 0.98, 0.3, 0.26), None, None, open_=0.5, tilt=16, iris="9a6cf0", pattern=stripes("rosso", 0.8), more=((1.95, -2.0, 1.7, "presa"),), mirrors=False)
        for q in (-1, 1):
            ball("guancia", s.front(q * 0.62, 0.95, -0.2), 0.36, flat("ffb46a", coat=0.5))
        gold = flat("f7c23a", coat=0.95)
        tube("basso tuba", [(0.05, -2.35, 1.0, 0.09), (0.7, -2.75, 0.75, 0.13), (1.7, -2.2, 1.0, 0.18), (2.0, -0.8, 1.6, 0.22), (1.7, 0.4, 2.6, 0.26), (1.35, 0.7, 3.7, 0.32), (0.75, 0.5, 4.6, 0.42)], gold)
        lathe("campana", [(0, 0.0), (0.45, 0), (0.7, 0.5), (1.45, 0.95), (1.38, 1.02), (0.5, 0.6), (0, 0.5)], gold, (0.7, 0.45, 4.5), (52, -18, 0))
        lathe("gola", [(0, 0.9), (0.75, 0.86), (0, 0.8)], flat("7a4a1c"), (0.7, 0.45, 4.5), (52, -18, 0))
        for i in range(3):
            tube("pistone", [(1.72 + i * 0.08, -1.95 + i * 0.35, 1.2 + i * 0.1, 0.09), (1.74 + i * 0.08, -1.95 + i * 0.35, 1.75 + i * 0.1, 0.09)], flat(STEEL, coat=0.9), per=2)
    notes(((-1.9, -1.0, 4.9, -10), (-0.9, -1.0, 5.9, 12), (2.1, -1.0, 6.2, -6)), "ffffff")
    return view((0.1, 0, 3.1), 67)


def card_83():
    """Ciczziffo del Terzo Piano: posto auto, versione pipistrello."""
    multipiano("9a6cf0", floor="6f74a0", night=True)
    yield
    with posed((0.05, -0.1, 6.95), (0, 186, 0), 0.96):
        car("tonda", "nero", "fari", "denti", None, None, open_=0.7, tilt=-16, iris="ffd23a", pattern=low("viola", 0.75), w=2.9, extra=(((-0.95, -0.2, 3.0), (0.3, 0.16, 0.6), (0, -22, 0)), ((0.95, -0.2, 3.0), (0.3, 0.16, 0.6), (0, 22, 0))))
        for s in (-1, 1):
            wing([(s * x, 0.25, z) for x, z in ((1.2, 1.9), (2.0, 2.9), (2.75, 2.5), (2.55, 1.5), (2.2, 1.75), (1.95, 0.9), (1.6, 1.3), (1.3, 0.8))], "6a4ab8", (1, 2, 3, 5))
    for x, z in ((-1.9, 1.6), (1.9, 1.2)):
        with posed((x, 0.6, z), (0, 0, 0), 0.4):
            ball("pipistrello", (0, 0, 0), 0.35, flat("3a3058"))
            for s in (-1, 1):
                tube("ala", [(s * 0.2, 0, 0.05, 0.16), (s * 0.7, 0, 0.35, 0.2), (s * 1.25, 0, 0.0, 0.03)], flat("3a3058"), squash=0.35)
                ball("occhio", (s * 0.13, -0.3, 0.08), 0.08, flat("ffd23a", glow=1))
    return view((0, 0, 3.7), 66)


def card_84():
    """Pattorello del Posto Riservato: mio, mio, mio e anche quella riga."""
    riservato("d8a05a", chains=False, symbol=None)
    yield
    with posed((0, 0.3, -0.12), (0, 0, 0), (1.12, 1.0, 0.92)):
        car("berlina", "rosso", ((-0.85, 1.45, 0.52), (0.85, 1.45, 0.52)), ("grande", 0, 0.72, 0.85, 0.32), None, None, open_=0.6, tilt=26, iris="ffd23a", bumper=False, plate=False, l=3.4, pattern=spots("arancio", 1.0), mirrors=False,
            more=((2.2, -2.6, 0.2, "aperta"), (-2.2, -2.6, 0.2, "aperta"), (2.25, 0.3, 0.25, "aperta", 0.2), (-2.25, 0.3, 0.25, "aperta", 0.2)))
    return view((0, -0.5, 1.2), 64, (-0.5, -9.4, 8.6))


def card_85():
    """Tatto il Neopatentato: assicurazione contro tutto, anche i piccioni."""
    pista("menta", cones=((-3.0, 2.8), (3.0, 2.4)))
    yield
    with posed((0, 0, 0), (0, 0, -14)):
        s = car("tonda", "blu", "fari", ("storta", 0, 0.98, 0.5, 0.14), (2.0, -1.5, 2.6, "aperta"), None, open_=0.9, pupil=0.32, look=(-0.3, -1, 0.5), iris="4fc07a", bumper=False, plate=False, mirrors=False)
        # salvagente davanti, cuscini ai lati, materasso sul tetto
        tube("salvagente", [(math.cos(a * math.tau / 24) * 1.75, 0.1 + math.sin(a * math.tau / 24) * 2.35, 0.62, 0.3) for a in range(25)], flat("ff8a34", coat=0.6), per=3)
        for a in (30, 75, 105, 150, 210, 250, 290, 330):
            q = math.radians(a)
            ball("fascia", (math.cos(q) * 1.75, 0.1 + math.sin(q) * 2.35, 0.62), (0.34, 0.34, 0.34), flat(WHITE, coat=0.4))
        top = s.top(0, 0.3)
        for i, c in enumerate(("ff86ae", "ffd23a")):
            block("cuscino", top + V((0, 0, 0.25 + i * 0.42)), (1.1 - i * 0.1, 0.95, 0.26), flat(c), (0, 6 * (-1) ** i, i * 14), n=3)
        for x in (-1, 1):
            block("cuscino", (x * 1.5, 0.45, 1.75), (0.28, 0.75, 0.55), flat("fff1d2"), (0, x * 14, 0), n=3)
            tube("corda", [(x * 1.5, 0.45, 1.75, 0.04), (x * 0.8, 0.3, 3.1, 0.04), (0, 0.3, 3.7, 0.04)], flat(INK), seg=6)
    with posed((1.55, -1.2, 5.3), (0, 0, 20), 0.55):
        ball("piccione", (0, 0, 0), (0.6, 0.45, 0.42), flat("9aa6c8"))
        ball("testa", (-0.5, -0.1, 0.4), 0.28, flat("7f8cb4"))
        tube("becco", [(-0.7, -0.15, 0.4, 0.09), (-0.98, -0.2, 0.34, 0.01)], flat("ff9a3a"), per=2)
        k.eye((-0.56, -0.32, 0.46), 0.1, (-0.4, -1, -0.2), iris="e2382e")
        k.feathers("ala", [((0.1, -0.3, 0.2), (0.5, 0, 0.6 + i * 0.25), (0, -1, 0), 1.0, 0.2, lambda t: rgb("c0cae0")) for i in range(3)], k.skin("ala"))
    return view((0, 0, 2.7), 69)


def card_86():
    """Zumtodorso del Posto Riservato: ha messo radici."""
    riservato("8fc8d8", symbol="corona", chains=True)
    yield
    o = lathe("vaso", [(0, 0), (1.35, 0), (1.9, 1.7), (2.1, 1.7), (2.1, 2.15), (1.8, 2.15), (1.7, 1.9), (0, 1.9)], flat("d9683c", coat=0.2), (0, 0, 0))
    o.scale.y = 0.85
    ball("terra", (0, 0, 1.95), (1.8, 1.5, 0.3), flat("6a4634"))
    with posed((0, 0.1, 1.55), (-8, 0, -12), 0.86):
        s = car("tonda", "verde", "fari", "riso", (2.1, -1.3, 2.5, "aperta"), (-2.1, -1.3, 2.7, "aperta"), open_="dorme", wheels=None, bumper=False, plate=False, w=2.9, l=3.2, pattern=spots("lime", 1.5))
        for x, y, h, c in ((-0.65, 0.2, 0.9, "ff86ae"), (0.05, 0.5, 1.4, "ffd23a"), (0.7, 0.2, 0.95, "f2503f")):
            p = s.top(x, y, -0.1)
            q = p + V((x * 0.4, 0, h))
            tube("gambo", [(*p, 0.07), (*q, 0.05)], flat("3f8f4a"), per=2)
            for i in range(7):
                a = i * math.tau / 7
                ball("petalo", q + V((math.cos(a) * 0.32, -0.05, math.sin(a) * 0.32)), (0.22, 0.09, 0.22), flat(c, coat=0.3))
            ball("cuore", q + V((0, -0.12, 0)), 0.2, flat("8a4a2b"))
            ball("foglia", (p + q) / 2 + V((0.2, 0, 0)), (0.24, 0.06, 0.1), flat("4fae5c"), (0, -30, 0))
    return view((0, 0, 3.1), 68)


def card_87():
    """Zummbabrax in Doppia Fila: tre auto in aria non occupano posti."""
    strada("alba", seed=36)
    yield
    wheel((0, 0, 0.75), 0.75, 0.32, "ffd23a", rot=(0, 0, 40))
    tube("forcella", [(0, 0, 0.75, 0.1), (0, 0, 2.0, 0.12)], flat(STEEL, coat=0.9), per=2)
    with posed((0, 0, 1.75), (0, -7, -10), 0.72):
        car("spider", "rosa", "fari", "urlo", (2.3, -1.4, 2.9, "aperta"), (-2.3, -1.4, 2.7, "aperta"), open_=0.8, look=(0, -1, 0.9), iris="3f86e8", wheels=None, pattern=stripes("viola", 0.7))
    for x, z, a, c, kind in ((-1.75, 5.2, -24, "3f86e8", "berlina"), (0.1, 6.35, 12, "ffc933", "utilitaria"), (1.75, 5.35, 38, "4fc07a", "tonda")):
        with posed((x, -0.4, z - 0.3), (0, a, 22), 0.36):
            car(kind, {"3f86e8": "blu", "ffc933": "giallo", "4fc07a": "verde"}[c], "rana", "oh", None, None, open_=0.98, pupil=0.3)
    for a0, a1 in ((150, 112), (68, 32)):
        tube("arco", [(math.cos(math.radians(a)) * 2.0, 0.2, 4.3 + math.sin(math.radians(a)) * 2.2, 0.035) for a in (a0, (a0 * 2 + a1) / 3, (a0 + 2 * a1) / 3, a1)], flat("ffffff", glow=1), seg=6)
    return view((0, 0, 3.5), 60)


def card_88():
    """Blanepone del Terzo Piano: cerca un posto libero. Su Saturno."""
    terrazza("notte", lines=())
    lathe("pianeta", [(0.0, -0.7), (0.5, -0.5), (0.7, 0), (0.5, 0.5), (0.0, 0.7)], flat("ffb07a", glow=1), (-4.6, 22, 12.6), (20, 20, 0))
    lathe("anello", [(1.0, 0), (1.5, 0), (1.5, 0.06), (1.0, 0.06), (1.0, 0)], flat("ffe0a0", glow=1), (-4.6, 22, 12.6), (20, 24, 0))
    yield
    with posed((0.45, 0, 0), (0, 0, 12), 0.92):
        s = car("utilitaria", "ghiaccio", "storti", "oh", (2.0, -1.4, 3.0, "aperta"), None, open_=0.95, iris="9a6cf0", look=(-0.5, -1, 0.5), pattern=low("viola", 0.85))
        lathe("cappello", [(0.85, 0), (0.0, 2.0)], flat("5a4ab8", coat=0.3), s.top(0, 0.4, -0.1), (0, 8, 0))
        for x, z in ((-0.3, 0.5), (0.25, 0.9), (0.0, 1.35)):
            ball("stella", s.top(0, 0.4) + V((x + z * 0.12, -0.75 + z * 0.33, z)), (0.12, 0.05, 0.12), flat("ffd23a"))
    t = empty((-1.4, -2.5, 2.35), (0, -52, 0), 0.9)
    lathe("cannocchiale", [(0, -1.1), (0.2, -1.1), (0.24, 0.3), (0.34, 0.3), (0.4, 1.7), (0.33, 1.7), (0, 1.6)], flat("e2483c", coat=0.8), parent=t)
    for z in (-1.05, 0.28, 1.58):
        lathe("anello", [(0.18, 0), (0.44, 0), (0.44, 0.14), (0.18, 0.14), (0.18, 0)], flat("f7c23a", coat=0.9), (0, 0, z), parent=t)
    for a in (-0.7, 0.1, 0.7):
        tube("treppiede", [(-1.4, -2.5, 2.25, 0.07), (-1.4 + a, -2.6 + abs(a) * 0.5, 0.05, 0.06)], flat("c98a3c"), per=2)
    return view((-0.15, 0, 2.9), 57)


def card_89():
    """Bronfonocchio del Posto Riservato: è arrivato martedì, il posto si libera sabato."""
    riservato("4a5a80", symbol="auto", chains=False, time="notte")
    yield
    cloth, dark = flat("ff8a34", coat=0.2), flat("5a3040")
    bm = bmesh.new()
    pts = [bm.verts.new(p) for p in ((-2.7, 0.2, 0), (0.7, 0.2, 0), (-1.0, 0.4, 3.9), (-2.7, 3.4, 0), (0.7, 3.4, 0), (-1.0, 3.2, 3.9))]
    for f in ((0, 1, 2), (3, 5, 4), (0, 2, 5, 3), (1, 4, 5, 2)):
        bm.faces.new([pts[i] for i in f])
    o = k.link("tenda", k.mesh_of(bm), cloth)
    o.data.shade_flat()
    bm = bmesh.new()
    bm.faces.new([bm.verts.new(p) for p in ((-1.9, 0.12, 0.02), (-0.1, 0.12, 0.02), (-1.0, 0.3, 3.0))])
    k.link("apertura", k.mesh_of(bm), dark)
    with posed((0.85, -0.7, 0), (0, 0, -20), 0.78):
        car("tonda", "panna", "fari", "riso", (2.0, -1.4, 2.7, "aperta"), (-1.9, -1.6, 2.3, "presa"), open_=0.4, iris="4fa84a", pattern=spots("arancio", 1.2), look=(-0.4, -1, 0))
    for a in (0, 60, 120):
        tube("ceppo", [(-1.35 + math.cos(math.radians(a)) * 0.6, -2.0 + math.sin(math.radians(a)) * 0.3, 0.12, 0.13), (-1.35 - math.cos(math.radians(a)) * 0.6, -2.0 - math.sin(math.radians(a)) * 0.3, 0.12, 0.13)], flat("8c5a34"), per=2)
    flame((-1.35, -2.05, 0.15), (0, 0, 0), 0.75)
    tube("stecco", [(-0.6, -1.5, 1.6, 0.05), (-1.6, -2.1, 2.2, 0.035)], flat("b8803c"), per=2)
    ball("caramella", (-1.62, -2.12, 2.22), (0.22, 0.18, 0.18), flat("fff6f0"))
    for i in range(4):
        ball("favilla", (-1.5 + i * 0.2, -1.8, 1.9 + i * 0.4), 0.05, flat("ffd23a", glow=1))
    return view((0, 0, 2.6), 69)


def card_90():
    """Bumbaffo della Sbarra Alzata: in resta, ma con precedenza a destra."""
    ingresso("alba", bar=False)
    yield
    with posed((-0.5, 0.2, 0), (0, -6, 16), 0.88):
        s = car("berlina", "antracite", "fari", "denti", None, None, open_=0.5, tilt=22, iris="e2382e", pattern=stripes("rosso", 1.1, 0.5), mirrors=False, more=((2.1, -1.2, 2.2, "presa"), (-2.3, -1.7, 1.2, "presa")))
        top = s.top(0, 0.3)
        lathe("elmo", [(0.85, -0.25), (0.92, 0.1), (0.78, 0.6), (0.3, 0.95), (0, 1.0)], flat(STEEL, coat=0.95), top)
        k.feathers("pennacchio", [(top + V((0, 0.1, 0.8)), (0.25 * q + 0.5, 0.3, 1), (0, -1, 0), 1.7 - abs(q) * 0.2, 0.26, lambda t: mix(rgb("e2382e"), rgb("ff8a5a"), t)) for q in (-2, -1, 0, 1)], k.skin("pennacchio"))
    striped_pole((1.35, -0.6, 0.6), (0, -82, 0), 5.2, 0.17)
    lathe("guardia", [(0.1, 0), (0.55, 0), (0.15, 0.5), (0.1, 0.5)], flat("f7c23a", coat=0.9), (1.62, -0.6, 2.5), (0, 8, 0))
    lathe("scudo", [(0, 0), (0.85, 0), (0.75, 0.16), (0, 0.26)], flat("3f86e8", coat=0.7), (-2.15, -2.2, 1.0), (90, 0, 18))
    ball("stemma", (-2.23, -2.47, 1.0), (0.32, 0.1, 0.32), flat("f7c23a", coat=0.9))
    puff((1.8, 1.8, 0.4), 0.9)
    puff((2.4, 1.4, 0.3), 0.6)
    return view((-0.15, 0, 2.9), 60)


def card_91():
    """Grumbadorso in Doppia Fila: il millepiedi porta a spasso sette posti auto."""
    strada("tramonto", seed=37)
    yield
    path = [(0.9, 2.0, 1.0), (-1.2, 1.3, 1.0), (-1.5, 0.0, 1.0), (0.3, -0.6, 1.05), (1.2, -0.7, 1.9), (0.5, -0.8, 3.1), (-0.2, -1.1, 4.2)]
    line = k.curve([(*p, 0.5) for p in path], 3)
    parts = [(p[:3], (0.86, 0.8, 0.72), (0, 0, 0), 4, 2.8) for p in line[:-2:2]]
    parts += [((-0.2, -1.2, 4.35), (1.25, 1.0, 0.95), (0, 0, 0), 4, 3.2)]
    rings = lambda p, n: "ffc933" if math.sin(p.x * 3.2 + p.z * 4.0 + p.y * 2.0) > 0.45 and (p.z < 3.4) else None  # noqa: E731
    beast(parts, [[(*p[:3], 0.62) for p in line]], "verde", ((-0.72, 4.75, 0.45), (0.32, 4.75, 0.45)), ("grande", -0.2, 3.95, 0.62, 0.24), (((1.6, -1.5, 3.7), "aperta", (0.9, -1.0, 3.2)), ((-1.8, -1.5, 3.0), "aperta", (-0.2, -1.0, 3.2)), ((2.2, -1.4, 2.4), "aperta", (1.3, -0.9, 2.2))),
          rings, open_=0.6, iris="e2763a")
    for x, y in ((-2.0, -0.6), (-1.1, -1.0), (-0.3, -1.35), (0.6, -1.4), (-2.3, 0.5), (1.4, -1.1)):
        tube("gamba", [(x, y + 0.25, 0.8, 0.14), (x, y, 0.3, 0.13)], flat("2e8f5c"), per=2)
        ball("scarpa", (x, y - 0.12, 0.16), (0.22, 0.36, 0.17), flat("e2483c", coat=0.7))
        box("suola", (0.4, 0.66, 0.08), flat(WHITE), (x, y - 0.12, 0.05), bevel=0.03)
    for q in (-1, 1):
        tube("antenna", [(-0.2 + q * 0.5, -1.1, 5.1, 0.07), (-0.2 + q * 0.8, -1.2, 5.8, 0.06)], flat("2e8f5c"), per=2)
        ball("lampada", (-0.2 + q * 0.82, -1.2, 5.9), 0.2, flat("ff8a1e", coat=0.8))
    return view((0, 0, 3.0), 67)


def card_92():
    """Tagnac Senza Freccia: aveva solo chiesto indicazioni."""
    incrocio("tramonto", at=None)
    yield
    with posed((-0.1, 0.2, 0), (0, 0, 14)):
        car("berlina", "blu", ((-0.85, 1.3, 0.5), (0.85, 1.3, 0.42)), ("storta", 0, 0.68, 0.6, 0.12), (2.05, -1.4, 1.9, "aperta"), (-2.0, -1.4, 1.4, "aperta"), open_=0.62, pupil=0.25, look=(0.3, -1, 0.5), iris="ffb52e", pattern=low("ghiaccio", 0.6), mirrors=False)
    tube("palo", [(0.15, 0.5, 2.2, 0.13), (0.05, 0.45, 3.6, 0.13), (0.45, 0.4, 5.0, 0.13), (0.3, 0.4, 6.6, 0.13)], flat("9aa2b8", coat=0.7))
    for x, z, a, s_, c in ((0.95, 3.75, -14, 1.05, "ffd23a"), (-0.65, 4.3, 196, 1.1, "3f86e8"), (1.25, 4.95, 8, 1.1, "4fae5c"), (-0.4, 5.55, 168, 1.05, "f2503f"), (0.95, 6.1, -30, 0.9, "ff86ae")):
        arrow((x, 0.2, z), (0, a, 0), s_, c)
    for i in range(5):
        a = i * math.tau / 5
        t = empty((-0.1 + math.cos(a) * 1.7, -0.9 + math.sin(a) * 0.6, 3.15 + math.sin(a) * 0.15), (0, i * 20, 0), 0.26)
        for j in range(5):
            b = math.pi / 2 + j * math.tau / 5
            tube("stella", [(0, 0, 0, 0.42), (math.cos(b), 0, math.sin(b), 0.05)], flat("fff04a", glow=1), per=2, seg=8, squash=1).parent = t
    return view((0.1, 0, 3.0), 67)


def card_93():
    """Gnoccolauro del Terzo Piano: è salito al quarto. Non c'è il quarto."""
    terrazza("giorno")
    yield
    with posed((0, 0, 1.55), (0, -9, -16), 0.82):
        car("furgone", "rosso", "fari", "urlo", (2.1, -1.2, 3.4, "presa"), (-2.1, -1.4, 1.5, "aperta"), open_=0.98, pupil=0.27, look=(0, -1, -0.8), iris="4fc07a", pattern=low("panna", 0.8), w=3.0)
    balloons((0.8, -0.2, 6.2), (1.15, -1.4, 4.6), ("ffd23a", "3f86e8", "ff86ae", "4fae5c", "ff8a34"))
    balloons((-0.6, 0.3, 6.4), (1.15, -1.4, 4.6), ("9a6cf0", "3cc6cf", "fffaf0"))
    for x in (-0.9, 0.9):
        tube("corda", [(x, -0.8, 1.7, 0.05), (x * 1.1, -0.9, 0.9, 0.05), (x * 1.0, -0.9, 0.2, 0.05)], flat("c98a3c"), seg=8)
    ball("ombra", (0, 0.4, 0.01), (1.4, 1.3, 0.02), flat("7a729a"))
    return view((0, 0, 3.6), 63)


def card_94():
    """Spembalauro Senza Freccia: le mette sempre. Nel barattolo."""
    strada(seed=39)
    yield
    with posed((-0.25, 0.2, 0), (0, 0, 8)):
        s = car("tonda", "viola", "fari", "gola", None, (-1.45, -2.4, 2.75, "presa"), open_=0.55, iris="ff8a34", pattern=spots("arancio", 1.3), look=(-0.2, -1, 0.3), w=3.0)
        for q in (-1, 1):
            ball("guancia", s.front(q * 1.0, 0.95, -0.22), 0.34, flat("b48cf8", coat=0.6))
    ball("lampadina", (-1.35, -2.75, 3.25), (0.3, 0.3, 0.38), flat("ff9a2e", coat=0.95))
    lathe("attacco", [(0, 0), (0.16, 0), (0.16, 0.24), (0, 0.24)], flat(STEEL, coat=0.8), (-1.35, -2.75, 2.74))
    lathe("barattolo", [(0, 0), (0.72, 0), (0.78, 0.2), (0.78, 1.15), (0.6, 1.4), (0, 1.4)], flat("bfe6f0", coat=0.9), (1.7, -2.0, 0))
    lathe("coperchio", [(0, 1.38), (0.68, 1.38), (0.68, 1.6), (0, 1.6)], flat("e2483c", coat=0.6), (1.7, -2.0, 0))
    for x, z in ((1.35, 0.35), (1.8, 0.3), (2.1, 0.55), (1.45, 0.85), (1.9, 0.95)):
        ball("confetto", (x, -2.75 + abs(x - 1.7) * 0.35, z), (0.2, 0.12, 0.24), flat("ff9a2e", coat=0.95), (0, x * 50, 0))
    for x, y in ((0.5, -2.7), (-0.3, -2.9), (-2.0, -2.0)):
        ball("confetto", (x, y, 0.15), (0.22, 0.17, 0.15), flat("ff9a2e", coat=0.95), (0, 0, x * 40))
    return view((0.3, 0, 2.5), 63)


def card_95():
    """Spetodorso Senza Freccia: ha girato. Troppo."""
    incrocio("alba", lit=0)
    yield
    with posed((-0.1, 0, 3.35), (8, 174, -16)):
        car("berlina", "arancio", ((-0.85, 1.25, 0.52), (0.85, 1.25, 0.52)), ("broncio", 0, 0.72, 0.6, 0.12), (2.0, -1.5, 2.7, "aperta"), (-2.0, -1.5, 2.6, "aperta"), open_=0.75, tilt=-14, look=(0.1, -1, 0.3), iris="3f86e8", pattern=band("panna"))
    for x in (-1.45, 1.2):
        waves((x, -1.4, 3.0), 90, 2, 0.75, 0.22, 0.6)
    for x, y in ((-2.0, -1.9), (1.7, -2.3), (0.6, -2.7)):
        wrench((x, y, 0.1), (90, 0, x * 50), 0.45)
    return view((0, 0, 2.4), 71)


def card_96():
    """Spefopone il Clacsonatore: l'auto l'ha persa. Il clacson no."""
    strada("menta", seed=40)
    yield
    with posed((0, -0.2, 0.3), (0, 12, 16)):
        b, face = mob(4.1, 2.7, "pera", "giallo", 2, "urlo", (1.85, -1.0, 3.0, "aperta", 0.5), (-1.8, -1.2, 1.9, "aperta", 0.46), open_=0.8, spots="arancio", coat="strisce", head=("ciuffo",), iris="9a6cf0", tail=True, mouth_v=-0.5, mouth_h=0.28)
        ball("clacson naso", face.at(0, -0.05, 0.2), (0.4, 0.42, 0.38), flat("e2382e", coat=0.95))
        t = empty((0, -0.1, 2.15), (68, 0, 0), 2.0)
        tube("corona", [(math.cos(i * math.tau / 24) * 0.75, 0, math.sin(i * math.tau / 24) * 0.75, 0.085) for i in range(25)], flat("4a3a34", coat=0.6), per=3, seg=12).parent = t
    waves((0.6, -1.6, 4.0), 30, 3, 0.75, 0.32, 0.4)
    waves((-0.7, -1.6, 4.3), 150, 3, 0.75, 0.32, 0.4)
    wind(((-2.6, -1.7, 1.0), (-2.5, -1.8, 0.5)))
    puff((-1.6, 0.3, 0.3), 0.6)
    return view((0, 0, 3.0), 68)


def card_97():
    """Sgrarurello il Neopatentato: parcheggio con vista. Sott'acqua."""
    pista("giorno", cones=((3.2, 3.8),))
    yield
    stone = flat("e0d8e8", coat=0.2)
    lathe("vasca", [(0, 0), (2.5, 0), (2.6, 0.75), (2.75, 0.8), (2.75, 1.05), (2.35, 1.05), (2.3, 0.8), (0, 0.8)], stone)
    lathe("acqua", [(0, 0.85), (2.33, 0.85), (2.33, 0.92), (0, 0.92)], flat("5fc4ec", coat=0.8))
    tube("colonna", [(0.2, 1.1, 0.8, 0.4), (0.2, 1.1, 4.0, 0.28)], stone, per=3)
    lathe("coppa", [(0, 0), (0.4, 0), (1.35, 0.5), (1.4, 0.7), (0, 0.6)], stone, (0.2, 1.1, 3.9))
    with posed((-0.05, -0.35, 0.75), (-14, 10, -18), 0.82):
        car("utilitaria", "rosso", "fari", "oh", (2.0, -1.4, 2.5, "aperta"), (-2.0, -1.4, 2.6, "aperta"), open_=0.98, pupil=0.3, look=(0.2, -1, 0.5), iris="3f86e8", pattern=band("panna"), bumper=True)
    for i in range(5):
        a = -0.9 + i * 0.45
        tube("getto", [(0.2 + math.sin(a) * 0.2, 0.9, 4.6, 0.1), (0.2 + math.sin(a) * 1.0, 0.6, 5.5, 0.11), (0.2 + math.sin(a) * 1.9, 0.1, 4.6, 0.09), (0.2 + math.sin(a) * 2.2, -0.2, 3.4, 0.05)], flat("9fe4ff", coat=0.9))
    yellow = flat("ffd23a", coat=0.6)
    for x, y, z, q in ((-1.75, -1.4, 1.05, 0.62), (1.75, -1.35, 1.05, 0.5), (-0.5, 0.3, 3.75, 0.55)):
        with posed((x, y, z), (0, 0, 25 if x < 0 else -25), q):
            ball("papera", (0, 0, 0.3), (0.55, 0.75, 0.42), yellow)
            ball("testa", (0, -0.45, 0.95), 0.42, yellow)
            ball("becco", (0, -0.88, 0.88), (0.22, 0.24, 0.1), flat("ff7a2e", coat=0.5))
            for s_ in (-1, 1):
                k.eye((s_ * 0.2, -0.74, 1.08), 0.13, (0, -1, 0), iris="2c2838")
    return view((0, 0, 3.0), 66)


def card_98():
    """Sgratognac del Posto Riservato: ci va portato."""
    riservato("c86a8a", symbol="corona", chains=False, carpet=True)
    yield
    wood, gold = flat("9a4a34", coat=0.5), flat("f7c23a", coat=0.9)
    for y in (-1.3, 0.9):
        tube("stanga", [(-2.6, y, 1.75, 0.11), (2.6, y, 1.75, 0.11)], wood, per=2)
    box("lettiga", (3.2, 2.7, 0.25), gold, (0, -0.2, 1.9), bevel=0.08)
    block("cuscino", (0, -0.2, 2.2), (1.5, 1.25, 0.25), flat("9a6cf0", coat=0.3), n=4)
    for x, y in ((-2.0, -1.3), (2.0, -1.3), (-2.05, 0.9), (2.05, 0.9)):
        with posed((x, y - 0.1, 0), (0, 0, -x * 8), 0.44):
            cone_beast(h=3.3, mouth=("storta", 0, 1.1, 0.42, 0.14), open_=0.75, look=(0, -1, 0.7 if x > 0 else 0), eyes=((-0.36, 1.75, 0.42), (0.36, 1.75, 0.42)))
    with posed((0, -0.1, 2.35), (0, 0, -8), 0.68):
        s = car("tonda", "panna", "fari", "muso", (2.1, -1.5, 2.6, "presa"), (-2.1, -1.5, 1.3, "aperta"), open_=0.32, iris="9a6cf0", wheels=None, plate=False, pattern=low("rosa", 0.8), l=3.4)
        top = s.top(0, 0.2)
        lathe("turbante", [(0, 0.95), (0.4, 0.9), (0.95, 0.55), (1.05, 0.2), (0.8, -0.1), (0, -0.1)], flat("ffffff", coat=0.2), top)
        for i in range(4):
            tube("piega", [(-1.0 + i * 0.1, -0.35, 0.1 + i * 0.2 + top.z, 0.13), (0, -0.98 + i * 0.12, 0.25 + i * 0.2 + top.z, 0.14), (1.0 - i * 0.1, -0.35, 0.1 + i * 0.2 + top.z, 0.13)], flat("e8e4ff" if i % 2 else "ffffff"))
        ball("gemma", top + V((0, -1.02, 0.55)), (0.2, 0.12, 0.26), flat("e2382e", coat=0.95))
    k.feathers("ventaglio", [((1.75, -1.4, 4.35), (math.sin(a), 0, math.cos(a)), (0, -1, 0), 1.35, 0.24, lambda t: mix(rgb("3cc6cf"), rgb("3f86e8"), t)) for a in (-0.7, -0.35, 0, 0.35, 0.7)], k.skin("ventaglio"))
    return view((0.15, 0, 2.9), 62)


def card_99():
    """Gruccorello del Grattino: scegline uno. È scaduto?"""
    strada("notte", seed=42)
    yield
    with posed((0, 0.1, 0), (0, 0, -10)):
        s = car("berlina", "nero", "fari", "riso", (1.9, -2.0, 2.9, "presa"), (-2.0, -1.6, 1.6, "presa"), open_=0.45, tilt=-12, iris="e2382e", pattern=low("viola", 0.8))
        tube("baffo", [(-0.75, -2.2, 1.02, 0.03), (-0.35, -2.2, 0.92, 0.09), (0, -2.2, 1.0, 0.07), (0.35, -2.2, 0.92, 0.09), (0.75, -2.2, 1.02, 0.03)], flat("1d1a2a"))
        top = s.top(0, 0.3)
        lathe("cilindro", [(0, 1.6), (0.82, 1.6), (0.72, 0.1), (1.2, 0.06), (1.2, -0.08), (0, -0.08)], flat("2c2442", coat=0.6), top, (4, 6, 0))
        lathe("nastro", [(0.73, 0.1), (0.78, 0.1), (0.8, 0.42), (0.74, 0.42), (0.73, 0.1)], flat("e2382e"), top, (4, 6, 0))
    for i in range(5):
        a = -46 + i * 23
        d = V((math.sin(math.radians(a)), 0, math.cos(math.radians(a))))
        ticket(V((1.55, -2.55 - i * 0.05, 2.75)) + d * 0.95, (0, a, 0), 0.92)
    tube("bacchetta", [(-1.95, -2.1, 1.7, 0.08), (-2.3, -2.1, 3.0, 0.07)], flat(INK), per=2)
    tube("punta", [(-2.24, -2.1, 2.78, 0.085), (-2.3, -2.1, 3.0, 0.08)], flat(WHITE), per=2)
    strokes((-2.25, -2.1, 3.2), (90, 45, 135, 0, 180), 0.25, 0.6, "fff6b0")
    return view((0.2, 0, 2.9), 59)


def card_100():
    """Bronlamino del Terzo Piano: partito dal secondo nel 2009, tracce fresche."""
    multipiano("4fc07a")
    yield
    for x, y, r in ((2.0, 2.2, 0), (1.6, 0.8, 0), (2.1, -0.4, 0)):
        ball("impronta", (x, y, 0.01), (0.18, 0.28, 0.02), flat("6a6484"))
    with posed((-0.15, 0, 0), (0, 0, 12)):
        s = car("utilitaria", "panna", "fari", None, (1.75, -2.3, 2.5, "presa"), (-1.95, -2.1, 1.9, "presa"), open_=0.5, tilt=-22, look=(0.5, -1, -0.15), iris="4fa84a", pattern=low("lime", 0.75))
        rows = []
        for i in range(-5, 6):
            for z in (1.0, 0.75):
                rows.append((s.front(i * 0.16, z, 0.05), (i * 0.05, -0.25, -1), (0, -1, 0), 1.0 - abs(i) * 0.09, 0.13, lambda t: rgb("c98a4c")))
        k.feathers("barba", rows, k.skin("barba"), sharp=True)
        lathe("casco", [(0, 0.85), (0.55, 0.75), (0.85, 0.3), (0.88, 0.1), (1.35, -0.12), (1.3, -0.2), (0, -0.05)], flat("e8d8a8", coat=0.2), s.top(0, 0.35), (5, 0, 0))
        lathe("nastro", [(0.86, 0.08), (0.92, 0.08), (0.9, 0.26), (0.84, 0.26), (0.86, 0.08)], flat("8a5a34"), s.top(0, 0.35), (5, 0, 0))
    t = empty((1.55, -2.75, 2.75), (-6, 10, 0), 1.0)
    for i in range(4):
        box("mappa", (0.42, 0.03, 1.35), flat("ffe8b0" if i % 2 else "f5d58a"), (-0.6 + i * 0.4, 0, 0), (0, 0, 18 * (-1) ** i), parent=t, bevel=0.005)
    tube("percorso", [(-0.65, -0.12, -0.4, 0.035), (-0.2, -0.12, 0.1, 0.035), (0.15, -0.12, -0.25, 0.035), (0.5, -0.12, 0.35, 0.035)], flat("e2382e"), seg=6).parent = t
    for a in (45, -45):
        box("croce", (0.3, 0.04, 0.07), flat("e2382e"), (0.55, -0.13, 0.4), (0, a, 0), parent=t, bevel=0.005)
    tube("bastone", [(-2.0, -2.5, 0.0, 0.08), (-1.9, -2.5, 3.4, 0.09)], flat("8c5a34"), per=2)
    return view((0.25, 0, 2.7), 60)


def card_101():
    """Zumbibrax Senza Freccia: un occhio a destra, uno a sinistra, la lingua a caso."""
    incrocio(lit=1, at=(-2.8, 2.8, 0))
    yield
    pattern = lambda p, n: "ffc933" if math.sin(p.z * 5 + math.sin(p.x * 3)) > 0.6 else "3cc6cf" if noise.noise(p * 1.4) > 0.3 else None  # noqa: E731
    with posed((-0.2, 0.1, 0), (0, 0, -26)):
        s = car("tonda", "lime", (), ("sorriso", 0, 1.0, 0.75, 0.16), None, (-2.1, -1.6, 0.9, "aperta"), pattern=pattern, mirrors=False,
                extra=[((-1.35, -0.9, 2.3), (0.66, 0.66, 0.66)), ((1.35, -0.9, 2.3), (0.66, 0.66, 0.66))])
        k.eye((-1.55, -1.35, 2.35), 0.46, (-0.9, -0.75, 0.3), iris="e2763a", pupil=0.36)
        k.eye((1.5, -1.4, 2.4), 0.46, (0.75, -0.8, 0.5), iris="e2763a", pupil=0.36)
        for i in range(5):
            y = -0.2 + i * 0.36
            tube("cresta", [(*s.top(0, y, -0.1), 0.2), (*s.top(0, y + 0.1, 0.5), 0.02)], flat("f2503f", coat=0.3), per=2)
        pts = [(0, 1.8 + 0.15 * i, 1.0, 0.2) for i in range(2)] + [(0.0, 2.6 + math.cos(1.6 - i * 0.55) * (0.95 - i * 0.075), 1.75 + math.sin(-1.6 + i * 0.55) * -(0.95 - i * 0.075) - 0.0, 0.2 - i * 0.012) for i in range(11)]
        tube("coda", pts, flat("b7dc3f", coat=0.4))
    tube("lingua", [(-0.55, -1.9, 1.05, 0.17), (0.4, -2.5, 1.7, 0.15), (1.4, -2.3, 2.7, 0.14), (1.75, -2.1, 3.9, 0.14)], flat("ff7f96", coat=0.8))
    ball("punta", (1.77, -2.15, 4.0), (0.27, 0.2, 0.27), flat("ff7f96", coat=0.8))
    arrow((1.6, -2.0, 4.55), (0, -30, 0), 1.05)
    return view((0.05, 0, 2.8), 69)


def card_102():
    """Spelatto del Grattino: pollice verde, raccolto in monetine."""
    pista("alba", cones=())
    for x in (-1.75, -0.2, 1.35):
        box("solco", (1.35, 2.0, 0.3), flat("8a5a3e"), (x + 0.2, -1.6, 0.1), bevel=0.12)
    yield
    with posed((0.15, 1.0, 0.35), (0, 0, 8)):
        s = car("utilitaria", "rosa", "fari", "riso", (2.05, -1.8, 3.0, "presa"), (-2.0, -1.5, 2.4, "aperta"), open_=0.55, iris="4fa84a", look=(0.2, -1, -0.5), pattern=spots("panna", 1.4))
        lathe("paglia", [(0, 0.7), (0.65, 0.62), (0.78, 0.1), (1.6, -0.05), (1.6, -0.15), (0, -0.1)], flat("ffd98a"), s.top(0, 0.35), (6, -5, 0))
        lathe("nastro", [(0.76, 0.1), (0.82, 0.1), (0.78, 0.32), (0.72, 0.32), (0.76, 0.1)], flat("4fae5c"), s.top(0, 0.35), (6, -5, 0))
    for x, h, c, e in ((-1.75, 0.75, "blu", 0.5), (0.0, 0.5, "giallo", "dorme"), (1.75, 0.9, "turchese", 0.95)):
        with posed((x, -2.0, 0.2), (0, x * 5, 0), 0.5):
            z = h * 1.4
            beast([((0, 0, z), (0.7, 0.42, 0.7), (0, 0, 0), 4, 4), ((0, 0, z + 0.6), (0.72, 0.42, 0.36))], [[(0, 0, 0, 0.12), (0.05, 0, z, 0.14)]], c, ((-0.32, z + 0.35, 0.28), (0.32, z + 0.35, 0.28)), ("sorriso", 0, z - 0.3, 0.32, 0.1), open_=e, look=(0.2, -1, 0.6), pattern=lambda p, n, z=z: "4fae5c" if p.z < z - 0.75 else None)
            for q in (-1, 1):
                ball("foglia", (q * 0.45, -0.05, 0.55), (0.48, 0.12, 0.2), flat("4fae5c"), (0, -q * 30, 0))
    t = empty((1.75, -1.6, 3.35), (0, 28, 0), 0.8)
    tin = flat("3f86e8", coat=0.8)
    lathe("annaffiatoio", [(0, -0.4), (0.42, -0.4), (0.36, 0.4), (0.3, 0.4), (0, 0.3)], tin, parent=t)
    tube("becco", [(-0.3, 0, -0.2, 0.12), (-0.8, 0, 0.0, 0.09), (-1.1, 0, 0.1, 0.09)], tin).parent = t
    tube("manico", [(0.32, 0, 0.3, 0.06), (0.75, 0, 0.3, 0.06), (0.65, 0, -0.25, 0.06)], tin).parent = t
    drops(((0.85, -2.2, 3.1), (0.7, -2.2, 2.75), (0.95, -2.2, 2.6)), 0.9)
    return view((0.1, 0, 2.6), 64)


def card_103():
    """Zumtozilla il Clacsonatore: luna piena, serbatoio anche."""
    outdoors("notte")
    ball("lunona", (0.9, 22, 9.6), 4.4, flat("ffe88a", glow=1))
    for x, z, r in ((-0.6, 10.6, 0.7), (2.6, 8.4, 0.9), (1.4, 11.6, 0.45)):
        ball("cratere", (x, 17.9, z), (r, 0.1, r), flat("f5d060", glow=1))
    box("terra", (70, 40, 0.2), flat("3f4a78"), (0, 12, -0.1), bevel=0.01)
    for x, s in ((-5.5, 1.7), (5.6, 1.9), (-8.6, 2.2), (8.8, 2.2)):
        for j in range(3):
            lathe("abete", [(1.0 * s * (1 - j * 0.24), 0), (0, 1.5 * s)], flat("2a3a66"), (x, 11, 0.6 + j * 0.85 * s), seg=16)
    yield
    ball("roccia", (0.1, 0.4, 0.1), (2.5, 1.7, 1.25), flat("6a6a9a"))
    ball("roccia", (-1.2, 0.2, 0.0), (1.4, 1.3, 0.8), flat("5a5a8a"))
    with posed((0.0, 0.3, 0.98), (-8, -8, -42), 0.9):
        s = car("berlina", "blu", ((-0.8, 1.35, 0.42), (0.8, 1.35, 0.42)), ("grande", 0, 0.72, 0.7, 0.36), None, None, open_=0.3, iris="ffd23a", coat="pelo", mirrors=False, bumper=False, plate=False, pattern=low("ghiaccio", 0.6))
        for q in (-1, 1):
            tube("orecchio", [(q * 0.75, 0.0, 2.65, 0.3), (q * 0.95, 0.15, 3.45, 0.04)], flat("3f86e8"), squash=0.6)
        tube("coda", [(0, 1.8, 1.2, 0.3), (0, 2.6, 1.6, 0.36), (0, 3.2, 2.4, 0.08)], flat("2f66c8"))
    waves((-1.9, -0.6, 4.3), 118, 4, 0.4, 0.34, 0.5)
    return view((0, 0, 3.3), 65)


def card_104():
    """Blambarello del Grattino: tagli una testa, ne spuntano due. A pagamento."""
    strada("tramonto", seed=44, meters=False)
    yield
    necks = (((-1.55, -0.5, 3.7), "blu", "denti", 0.45, 20), ((0.1, -0.7, 5.2), "blu", "gola", 0.6, 14), ((1.6, -0.5, 3.6), "blu", "oh", 0.98, 0))
    beast([((0, 0.2, 0.75), (1.35, 1.1, 0.75), (0, 0, 0), 4, 2.6), ((-0.8, -0.8, 0.2), (0.45, 0.6, 0.22)), ((0.8, -0.8, 0.2), (0.45, 0.6, 0.22))],
          [[(x * 0.3, 0.1, 0.9, 0.5), (x * 1.25, 0.1, z * 0.45, 0.3), (x * 0.75, -0.1, z * 0.72, 0.26), (x, y + 0.3, z, 0.3)] for (x, y, z), *_ in necks] + [[(0.9, 0.6, 0.6, 0.45), (2.0, 0.9, 0.5, 0.28), (2.6, 0.7, 1.2, 0.08)]],
          "blu", pattern=lambda p, n: "ffc933" if (p.x / 0.9) ** 2 + ((p.z - 0.75) / 0.55) ** 2 < 1 and n.y < -0.2 else None)
    for (x, y, z), c, m, o, t in necks:
        with posed((x, y, z), (0, x * 5, x * 6), 0.74):
            mk, mw, mh = MOUTHS[m]
            beast([((0, 0, 0), (1.0, 0.6, 1.0), (0, 0, 0), 4, 4, -0.1), ((0, 0, 0.85), (1.05, 0.6, 0.55))], color="rosso" if x == 0.1 else "rosa" if x > 0 else "arancio", eyes=((-0.45, 0.6, 0.38), (0.45, 0.6, 0.38)), mouth=(mk, 0, -0.35, mw * 2.3, mh * 2.0), open_=o, tilt=t, pupil=0.35, iris="ffd23a", look=(-x * 0.1, -1, -0.1))
            box("display", (0.9, 0.08, 0.26), flat("d8f0c0"), (0, -0.5, 1.12), (-24, 0, 0), bevel=0.03)
    coins(((-1.7, -1.3, 0, 4), (1.6, -1.5, 0, 3), (0.2, -1.9, 0, 2)), 8)
    return view((0.05, 0, 3.3), 65)


def card_105():
    """Zumrulauro il Clacsonatore: orchestra intera, un solo biglietto."""
    spesa("alba")
    yield
    gold = flat("f7c23a", coat=0.95)
    with posed((0, 0.2, 0)):
        car("furgone", "viola", ((-0.85, 1.72, 0.48), (0.85, 1.72, 0.48)), ("grande", 0, 0.92, 0.72, 0.3), (1.95, -1.6, 2.3, "presa"), (-1.95, -1.6, 2.3, "presa"), open_=0.5, tilt=16, iris="ffd23a", coat="pelo", w=2.9, plate=False)
        for x, z, a, c, q in ((-1.35, 3.0, -48, "e2483c", 1.25), (1.35, 3.0, 48, "3cc6cf", 1.25), (-0.7, 3.3, -18, "f7c23a", 1.45), (0.7, 3.3, 18, "4fae5c", 1.45)):
            tromba((x, 0.1, z), (12, a, 0), q, c, bulb=None)
        ball("piatto", (0, 0.2, 3.65), (0.75, 0.75, 0.08), gold)
        ball("piatto", (0, 0.2, 3.95), (0.75, 0.75, 0.08), gold)
    # grancassa sulle ginocchia, con le mazze
    for x in (-1, 1):
        tube("mazza", [(x * 1.95, -1.9, 2.35, 0.07), (x * 1.55, -2.5, 1.2, 0.07)], flat("c98a3c"), per=2)
        ball("testa", (x * 1.5, -2.55, 1.1), 0.24, flat(WHITE))
        lathe("tamburo", [(0, 0), (0.75, 0), (0.75, 0.7), (0, 0.7)], flat("e2483c", coat=0.5), (x * 1.55, -2.35, 0.1), seg=32)
        lathe("pelle", [(0, 0.68), (0.8, 0.68), (0.8, 0.8), (0, 0.8)], flat("fff6e0"), (x * 1.55, -2.35, 0.1), seg=32)
    notes(((-2.0, -1.0, 5.6, -10), (0.1, -1.0, 6.3, 12), (2.0, -1.0, 5.7, -6)))
    return view((0, 0, 3.0), 58)


def card_106():
    """Plogapone del Terzo Piano: se starnutisce, diventa il secondo."""
    multipiano("e2483c", cars=False)
    with no_shadow():
        for x, a in ((-1.2, 30), (0.4, -25), (1.6, 40)):
            tube("crepa", [(x, -1.2, 6.05, 0.05), (x + 0.2, -1.2, 5.75, 0.05), (x + 0.05, -1.2, 5.5, 0.04), (x + 0.3, -1.2, 5.2, 0.01)], flat(INK), per=1, seg=5)
    yield
    with no_shadow():
        box("soffitto", (7.5, 2.6, 0.9), flat("d8d2e2"), (0, -0.2, 5.65), (0, -3, 0), bevel=0.05)
        for i in range(-7, 8):
            box("banda", (0.5, 0.05, 0.42), flat("ffc933" if i % 2 else INK), (i * 0.5, -1.52, 5.65 + i * 0.026), (0, -3, 0), bevel=0.005)
    with posed((0, 0, 0)):
        beast([((0, 0, 2.2), (1.55, 1.15, 1.3), (0, 0, 0), 4, 3.2), ((0, 0, 1.0), (1.2, 1.0, 0.7), (0, 0, 0), 4, 3), ((-0.85, -0.4, 0.25), (0.5, 0.7, 0.28)), ((0.85, -0.4, 0.25), (0.5, 0.7, 0.28))],
              [[(-0.85, -0.2, 0.3, 0.36), (-0.75, 0, 1.0, 0.42)], [(0.85, -0.2, 0.3, 0.36), (0.75, 0, 1.0, 0.42)]], "verde", ((-0.6, 2.95, 0.46), (0.6, 2.95, 0.46)), ("grande", 0, 2.0, 0.75, 0.24),
              (((2.0, -0.8, 5.05), "aperta", (1.45, -0.1, 2.7), 1.5), ((-2.0, -0.8, 5.0), "aperta", (-1.45, -0.1, 2.7), 1.5)), spots("lime", 1.2), open_=0.4, tilt=24, iris="e2382e", look=(0, -1, 0.4))
        tube("cintura", [(-1.35, -0.4, 1.2, 0.17), (0, -1.12, 1.15, 0.17), (1.35, -0.4, 1.2, 0.17)], flat("5a3a34"))
        with posed((0, -1.15, 1.15), (0, 0, 90)):
            wheel((0, 0, 0), 0.42, 0.24, "f7c23a")
    drops(((-1.2, -1.5, 4.2), (1.1, -1.5, 4.3), (0.2, -1.5, 4.5)), 1.2)
    for x, z in ((-0.9, 0.3), (1.9, 0.15), (-2.1, 1.6), (2.3, 2.2)):
        box("calcinaccio", (0.26, 0.22, 0.2), flat("b8b0cc"), (x, -1.7, z), (20, 40, x * 30), bevel=0.04)
    return view((0, 0, 3.0), 67)


def card_107():
    """Grubignac della Multa: le paga tutte. Domani."""
    deposito("tramonto")
    rng = random.Random(15)
    ball("mucchio", (0, 0.6, 0), (2.9, 2.0, 2.7), flat("f0e4d8"))
    yield
    with posed((0, -0.55, 1.35), (0, -8, 8), 0.8):
        car("tonda", "turchese", "rana", "boh", None, None, open_=0.7, tilt=-22, look=(0, -1, 0.5), iris="e2763a", wheels=None, bumper=False, plate=False, more=((1.7, -1.4, 4.2, "presa"), (-2.2, -1.7, 1.9, "aperta")))
    tube("asta", [(1.05, -1.75, 3.9, 0.06), (1.07, -1.75, 6.2, 0.06)], flat("c98a3c"), per=2)
    t = empty((0.7, -1.75, 5.7), (0, -6, 0))
    box("bandiera", (1.3, 0.05, 0.9), flat("ffffff"), (-0.32, 0, 0), parent=t, bevel=0.02)
    for i in range(150):
        a, d = rng.uniform(0, math.tau), rng.uniform(0.2, 1.0) ** 0.5
        x, y = math.cos(a) * 2.9 * d, 0.3 + math.sin(a) * 2.2 * d
        z = 2.7 * math.sqrt(max(0, 1 - (x / 2.95) ** 2 - ((y - 0.6) / 2.3) ** 2))
        if abs(x) < 1.35 and y < 0.4 and z > 0.9 or y > 1.6:
            continue
        sheet((x, y - 0.12, z + 0.08), (rng.uniform(-60, -25), rng.uniform(-30, 30), rng.uniform(-35, 35)), 0.72, rng.choice(["e2382e", "e2382e", "ff8a34", "3f86e8"]), rng.choice([WHITE, "fff6dc", "ffe8ec"]), bar=False)
    for x, z, a in ((-2.0, 4.9, 24), (-1.0, 5.9, -20), (2.2, 3.2, 35)):
        sheet((x, -1.2, z), (0, a, 0), 0.7)
    return view((0, 0, 2.9), 66)


def card_108():
    """Ciczzinocchio in Doppia Fila: l'auto la porta con sé, così non la spostano."""
    strada(seed=46)
    yield
    with posed((-0.15, 0.1, 0)):
        mob(5.4, 3.3, "pera", "arancio", 3, "riso", (1.85, -1.5, 1.75, "presa", 0.42), (-1.85, -1.5, 3.3, "presa", 0.5), open_=0.5, spots="rosso", coat="pelo", head=("corna",), iris="3f86e8", tilt=10)
    with posed((1.55, -1.75, 1.75), (0, -14, 34), 0.44):
        car("tonda", "ghiaccio", "rana", "urlo", (2.2, -1.2, 3.3, "aperta"), None, open_=0.98, pupil=0.27, look=(0, -1, 0.3), iris="9a6cf0", pattern=low("blu", 0.8))
    lathe("tazza", [(0, 0), (0.32, 0), (0.45, 1.0), (0, 1.0)], flat("fff1d2", coat=0.4), (-1.98, -1.9, 3.1), (0, -8, 0))
    lathe("coperchio", [(0, 0.98), (0.5, 0.98), (0.48, 1.14), (0, 1.16)], flat("8a4a2b", coat=0.4), (-1.98, -1.9, 3.1), (0, -8, 0))
    lathe("fascia", [(0.36, 0.3), (0.42, 0.3), (0.46, 0.7), (0.4, 0.7), (0.36, 0.3)], flat("c98a4c"), (-1.98, -1.9, 3.1), (0, -8, 0))
    for x in (-2.3, -2.0):
        tube("vapore", [(x, -1.9, 4.5, 0.04), (x + 0.12, -1.9, 4.75, 0.05), (x - 0.02, -1.9, 5.0, 0.05), (x + 0.1, -1.9, 5.25, 0.02)], flat("ffffff", glow=1), seg=6)
    return view((0, 0, 3.1), 64)


def card_109():
    """Brongadorso del Grattino: ventidue ore di lavoro. Poi passa un camion."""
    terrazza("giorno", lines=())
    yield
    box("tavolo", (5.5, 1.7, 0.2), flat("b8743c", coat=0.5), (0.2, -2.0, 0.95), bevel=0.06)
    for x in (-2.2, 2.6):
        box("gamba", (0.2, 1.3, 0.95), flat("8a5030"), (x, -2.0, 0.45), bevel=0.03)
    with posed((-0.95, 0.5, 0.3), (0, 6, -8)):
        car("tonda", "rosa", ((-0.8, 1.9, 0.52), (0.8, 1.9, 0.52)), ("storta", 0, 1.32, 0.45, 0.1), None, (-2.0, -2.0, 2.4, "aperta"), open_=0.98, pupil=0.26, look=(0.75, -1, 0.15), iris="4fa84a", pattern=spots("viola", 1.2), bumper=False, plate=False, w=2.9)
    for lvl in range(4):
        n = 4 - lvl
        z = 1.05 + lvl * 0.92
        for i in range(n):
            x = 1.5 + (i - (n - 1) / 2) * 0.62
            for q in (-1, 1):
                ticket((x + q * 0.15, -2.3, z + 0.45), (0, q * 17, 0), 0.72, None)
        if lvl < 3:
            box("piano", (n * 0.62, 0.7, 0.04), flat("fff6dc"), (1.5, -2.3, z + 0.9), bevel=0.01)
    with posed((-1.3, -2.35, 1.05), (0, 0, 0), 1.0):
        for i in range(4):
            box("mazzetto", (0.6, 0.85, 0.05), flat("fff6dc" if i % 2 else "3f86e8"), (0, 0, 0.03 + i * 0.05), (0, 0, i * 9), bevel=0.01)
    drops(((-1.3, -1.2, 4.1), (0.2, -1.2, 4.5)), 1.2)
    return view((0.05, 0, 2.8), 55)


def card_110():
    """Brongatto il Sorpassatore: ha superato anche il limite dell'atmosfera."""
    outdoors("notte")
    ball("pianeta", (0, 18, -7.5), (16, 3, 10.5), flat("3f86e8"))
    for x, z, a, b in ((-5, 1.3, 2.4, 0.9), (2.4, 1.9, 2.8, 0.8), (7, 0.2, 2.0, 1.0)):
        ball("terra", (x, 15.2, z), (a, 0.3, b), flat("4fae5c"))
    for x, z, r, c in ((-3.8, 13.0, 0.8, "ff8ab0"), (-5.4, 7.2, 0.5, "9be0c0")):
        ball("pianetino", (x, 21, z), r, flat(c))
    yield
    with posed((0.25, 0, 3.0), (0, -24, 12), 0.86):
        car("bolide", "rosso", ((-0.9, 1.05, 0.5), (0.9, 1.05, 0.5)), ("grande", 0, 0.5, 0.85, 0.3), (2.3, -1.4, 2.3, "aperta"), (-2.3, -1.2, 1.7, "aperta"), open_=0.75, tilt=14, iris="ffd23a", pattern=band("panna"), wheels=0.5, bumper=False, plate=False, w=3.2)
        for x in (-0.9, 0, 0.9):
            flame((x, 1.5, 0.1), (0, 180, 0), 1.35 if x else 1.8)
            lathe("ugello", [(0.2, 0.3), (0.3, 0.3), (0.5, -0.25), (0.42, -0.25), (0.2, 0.3)], flat(STEEL, coat=0.9), (x, 1.45, 0.3))
        for x in (-1, 1):
            block("pinna", (x * 1.75, 0.9, 1.1), (0.4, 0.6, 0.12), flat("ffc933", coat=0.6), (0, x * 24, 0), n=2.6)
        ball("casco", (0, 0.45, 1.75), (1.25, 1.2, 1.0), flat("bfe6f0", coat=0.95))
        tube("riflesso", [(-0.75, -0.62, 2.0, 0.05), (-0.5, -0.6, 2.35, 0.06), (-0.1, -0.5, 2.6, 0.04)], flat("ffffff", glow=1))
    for x, z in ((-1.9, 0.9), (-1.2, 0.35), (-2.4, 0.2), (-0.4, 0.1)):
        puff((x, 0.6, z), 0.75, "e8e4ff", seed=int(x * 10 + 40))
    return view((0, 0, 3.3), 65)


def card_111():
    """Gnoganocchio della Multa: chi perde, paga."""
    strada("notte", seed=48)
    yield
    lathe("tavolino", [(0, 0), (0.7, 0), (0.7, 0.1), (0.2, 0.25), (0.2, 1.05), (1.35, 1.1), (1.35, 1.28), (0, 1.28)], flat("b8743c", coat=0.5), (0, -1.6, 0))
    box("cassa", (2.1, 2.6, 1.25), flat("8a5a3e"), (-1.85, 0.6, 0.62), (0, 0, 12), bevel=0.05)
    box("cassa", (2.0, 1.8, 0.6), flat("8a5a3e"), (1.75, 0.4, 0.3), (0, 0, -10), bevel=0.05)
    with posed((-1.8, 0.4, 1.25), (0, 4, 16), 0.8):
        car("utilitaria", "rosso", "fari", "denti", None, (-1.9, -1.3, 1.1, "aperta"), open_=0.4, tilt=26, iris="ffd23a", look=(0.6, -1, 0.1), w=2.6, l=3.4, mirrors=False, pattern=band("panna"))
    with posed((1.7, 0.2, 0.6), (0, -4, -16), 0.84):
        b, face = mob(4.0, 2.4, "uovo", "blu", 2, "denti", (1.5, -1.1, 1.3, "aperta", 0.42), None, open_=0.4, tilt=26, iris="e2382e", look=(-0.6, -1, -0.1), belly="fffaf0")
        cap(face.top(0, -0.14), 1.2, (6, 8, 0))
    # i due bracci in gara, un po' più avanti della faccia
    for s_, c in ((-1, "rosso"), (1, "blu")):
        top, low_ = (rgb(q) for q in COLORS[c])
        balls = [((s_ * 0.12, 0, 0), (0.34, 0.3, 0.36))] + [((-s_ * 0.16, -0.22 + 0.04 * i, 0.22 - i * 0.15), 0.12) for i in range(4)]
        k.body("braccio", balls, [[(s_ * 1.15, 1.2, -0.55, 0.24), (s_ * 0.85, 0.1, -0.98, 0.22), (s_ * 0.42, 0, -0.55, 0.2), (s_ * 0.1, 0, -0.05, 0.22)]], lambda p, n, a=low_, b=top: mix(a, b, step(-0.6, 0.4, n.z)), k.skin("braccio", coat=0.4), voxel=0.035, soft=5)
    arms = [o for o in bpy.context.scene.objects if o.name.startswith("braccio")]
    for o in arms:
        o.location = (0, -1.8, 2.5)
    strokes((0, -2.0, 2.75), (90, 60, 120, 40, 140), 0.55, 0.95, "fff04a")
    sheet((0.45, -2.45, 1.35), (-80, 0, 20), 0.8)
    drops(((-0.6, -1.4, 4.7), (0.4, -1.4, 5.3)), 1.2)
    return view((-0.1, 0, 2.7), 56)


def card_112():
    """Spembarello della Multa: un attimo prima era parcheggiata. Un attimo."""
    deposito("notte")
    yield
    with posed((-0.35, 0.3, 0), (0, 0, 18), 1.0):
        car("camion", "giallo", ((-1.0, 2.0, 0.48), (1.0, 2.0, 0.48)), ("grande", 0, 1.1, 1.0, 0.5), None, (-2.2, -1.4, 1.4, "aperta"), open_=0.4, tilt=26, iris="e2382e", w=3.3, l=4.2, pattern=lambda p, n: INK if 0.45 < p.z < 0.75 and math.sin(p.x * 7) > 0 else None, look=(0.2, -1, 0.1))
        for x in (-0.8, 0.8):
            siren((x, -0.6, 3.35), 0.95)
        for x in (-1, 1):
            tube("scarico", [(x * 1.55, 0.7, 1.0, 0.16), (x * 1.55, 0.7, 4.2, 0.16)], flat(STEEL, coat=0.95), per=2)
            puff((x * 1.6, 0.7, 4.8), 0.55, seed=5 + x)
    crane = flat("e2483c", coat=0.6)
    tube("gru", [(0.4, 1.6, 1.0, 0.24), (0.9, 1.2, 4.2, 0.22), (1.85, 0.0, 6.0, 0.18)], crane, per=6)
    tube("cavo", [(1.85, -0.1, 6.0, 0.04), (1.85, -0.9, 5.3, 0.04)], flat(INK), per=2, seg=8)
    tube("gancio", [(1.85, -0.9, 5.3, 0.08), (1.85, -0.9, 5.05, 0.09), (2.05, -0.9, 4.9, 0.09), (1.9, -0.9, 4.72, 0.08), (1.72, -0.9, 4.85, 0.05)], flat(STEEL, coat=0.95), per=5)
    with posed((1.8, -1.0, 3.35), (0, 22, -18), 0.42):
        car("tonda", "rosa", "rana", "urlo", (2.2, -1.2, 3.0, "aperta"), (-2.2, -1.2, 3.0, "aperta"), open_=0.98, pupil=0.27, iris="3f86e8")
    return view((0.1, 0, 3.1), 65)


def card_113():
    """Rilarello Senza Freccia: ha otto braccia per indicare e nessuna idea."""
    incrocio("tramonto", lit=1, at=None)
    for i in range(16):
        a = i * math.tau / 16
        arrow((math.cos(a) * 3.6, 9, 4.2 + math.sin(a) * 3.6), (0, -math.degrees(a), 0), 1.5, "fff0c0" if i % 2 else "ffd23a", glow=1)
    yield
    with posed((0, 0.2, 0.3), (0, 0, 0)):
        s = car("tonda", "viola", "tre", ("grande", 0, 0.82, 0.8, 0.34), None, None, open_=0.85, pupil=0.32, iris="ffb52e", w=3.1, pattern=lambda p, n: "3cc6cf" if noise.noise(p * 1.3) > 0.2 else "ff86ae" if noise.noise(p * 1.3 + V((9, 0, 0))) > 0.34 else None, mirrors=False,
                more=((2.35, -1.6, 3.9, "punta"), (-2.35, -1.6, 3.9, "punta"), (2.5, -1.8, 2.3, "punta"), (-2.5, -1.8, 2.3, "punta"), (2.2, -2.1, 0.7, "punta"), (-2.2, -2.1, 0.7, "punta"), (1.25, -0.9, 5.0, "punta", 0.3), (-1.25, -0.9, 5.0, "punta", 0.3)))
        for q in (-1, 1):
            siren(s.top(q * 0.55, 0.4), 0.8, "ff8a1e")
    return view((0, 0, 3.1), 65)


def card_114():
    """Spelagnac il Sorpassatore: la coda in tangenziale è sotto di lui."""
    autostrada("tramonto")
    for x, y, c, r in ((-3.4, 1.6, "7f9fd0", 20), (3.5, 1.4, "d08a9a", -30)):
        dummy((x, y, 0), c, r, 0.7)
    yield
    for x, y, c, r, e in ((-1.7, -1.2, "turchese", 16, "rana"), (1.75, -1.1, "lime", -18, "fari")):
        with posed((x, y, 0), (0, 0, r), (0.5, 0.5, 0.36)):
            car("utilitaria", c, e, "muso", None, None, open_=0.95, pupil=0.3, look=(0, -1, 0.9))
    with posed((0, 0.3, 2.1), (-4, -5, 0), 0.92):
        car("camion", "rosso", ((-0.95, 1.95, 0.46), (0, 2.15, 0.5), (0.95, 1.95, 0.46)), ("grande", 0, 0.95, 1.1, 0.5), (2.35, -1.3, 3.6, "aperta"), (-2.35, -1.3, 3.6, "aperta"), open_=0.45, tilt=22, iris="ffd23a", w=3.3, l=3.8, wheels=None, bumper=False, plate=False,
                pattern=lambda p, n: "ffc933" if p.z < 0.6 + 0.3 * abs(math.sin(p.x * 4.2 + p.y * 3)) else None)
        for q in (-1, 1):
            tube("corno", [(q * 1.0, -0.6, 3.3, 0.3), (q * 1.6, -0.7, 3.7, 0.22), (q * 1.75, -0.8, 4.5, 0.03)], flat(CREAM, coat=0.5))
            tube("scarico", [(q * 0.5, 0.7, 3.2, 0.17), (q * 0.55, 0.8, 4.4, 0.17)], flat(STEEL, coat=0.95), per=2)
            flame((q * 0.55, 0.8, 4.4), (0, q * 6, 0), 0.75)
    for x in (-1.75, 1.75):
        for y in (-0.9, 1.7):
            wheel((x, y, 1.55), 1.15, 0.8, "ffc933", rot=(0, 0, 0))
            for i in range(14):
                a = i * math.tau / 14
                box("tassello", (0.84, 0.24, 0.2), flat(RUBBER), (x, y + math.cos(a) * 1.15, 1.55 + math.sin(a) * 1.15), (math.degrees(a) + 90, 0, 0), bevel=0.03)
    return view((0, 0, 3.4), 62)


def card_115():
    """Frotozilla in Doppia Fila: doppia, tripla, quadrupla. In altezza."""
    strada("notte", seed=50)
    yield
    rows = (("camion", "antracite", ((-0.9, 1.9, 0.45), (0.9, 1.9, 0.45)), "gola", 0.72, 0.0, 0.0, 0, 0.35, 24), ("berlina", "rosso", "fari", "denti", 0.72, 0.1, 2.38, -14, 0.45, 20), ("tonda", "giallo", "uno", "riso", 0.62, -0.1, 4.0, 14, 0.8, 0), ("bolide", "turchese", "rana", "urlo", 0.5, 0.1, 5.6, -10, 0.95, 0))
    for i, (kind, c, e, m, q, x, z, r, o, t) in enumerate(rows):
        with posed((x, 0.2 - i * 0.1, z), (0, (-1) ** i * 3 * i, r), q):
            up = i == 3
            car(kind, c, e, m, (2.6, -1.0, 3.2 if up else 1.6 + (i % 2) * 1.4, "aperta"), (-2.6, -1.0, 3.2 if up else 2.9 - (i % 2) * 1.6, "aperta"), open_=o, tilt=t, iris=("e2382e", "ffd23a", "9a6cf0", "e2763a")[i], w=3.2,
                pattern=(stripes("nero", 0.9), band("panna"), spots("arancio", 1.2), low("panna", 0.6))[i])
    return view((0, 0, 3.7), 60)


def card_116():
    """Bronzzidorso il Neopatentato: promosso al quarantesimo tentativo. Il piazzale no."""
    pista("tramonto", cones=())
    rng = random.Random(21)
    for x, y, a in ((-2.6, 1.8, 85), (2.5, 2.4, -70), (-3.2, 3.9, -80), (3.1, 0.6, 95), (-2.5, -1.6, 90)):
        cono((x, y, 0.35), 0.95, (0, a, rng.uniform(-50, 50)))
    yield
    gold = flat("f7c23a", coat=0.95)
    for i, (w, h) in enumerate(((4.4, 0.55), (3.4, 0.55))):
        box("podio", (w, 3.4 - i * 0.4, h), flat("fff1d2" if i else "3f86e8", coat=0.3), (0, 0, 0.27 + i * 0.55), bevel=0.05)
    with posed((0, 0, 1.1), (0, 5, 12), 0.82):
        s = car("utilitaria", "verde", "rana", "urlo", (1.9, -1.2, 4.0, "presa"), (-2.1, -1.4, 3.3, "aperta"), open_=0.85, iris="e2763a", pattern=band("giallo"))
        top = s.top(0, 0.35)
        lathe("tocco", [(0.7, -0.1), (0.72, 0.35), (0, 0.35)], flat("2c2442"), top)
        box("tocco", (2.0, 2.0, 0.14), flat("2c2442", coat=0.4), top + V((0, 0, 0.42)), (6, -6, 45), bevel=0.03)
        tube("nappa", [(*(top + V((0, 0, 0.52))), 0.04), (*(top + V((-0.9, -0.6, 0.6))), 0.04), (*(top + V((-1.15, -0.75, -0.1))), 0.04)], gold, seg=8)
        ball("fiocco", top + V((-1.15, -0.75, -0.25)), (0.12, 0.12, 0.22), gold)
        tube("nastro", [(-0.95, -1.6, 1.25, 0.1), (0, -2.35, 0.3, 0.1), (0.95, -1.6, 1.25, 0.1)], flat("e2382e"), squash=0.4)
        lathe("medaglia", [(0, 0), (0.42, 0), (0.42, 0.1), (0, 0.12)], gold, (0, -2.45, 0.1), (90, 0, 0))
    # la patente: una tessera con la fototessera, senza parole
    t = empty((1.75, -1.55, 5.0), (0, 10, 0), 1.0)
    box("patente", (1.5, 0.06, 1.0), flat("ffb8c8", coat=0.4), parent=t, bevel=0.06)
    box("foto", (0.5, 0.07, 0.62), flat("bfe6f0"), (-0.4, -0.01, 0.05), parent=t, bevel=0.02)
    ball("ritratto", (-0.4, -0.05, 0.0), (0.18, 0.04, 0.18), flat("4fc07a")).parent = t
    for q in range(3):
        box("riga", (0.55 - q * 0.1, 0.07, 0.07), flat("8a5a7a"), (0.3 - q * 0.05, -0.01, 0.25 - q * 0.2), parent=t, bevel=0.01)
    for i in range(26):
        box("coriandolo", (0.14, 0.03, 0.2), flat(rng.choice(["e2483c", "ffd23a", "3f86e8", "4fae5c", "ff86ae"])), (rng.uniform(-2.5, 2.5), -1.6, rng.uniform(4.2, 6.9)), (rng.uniform(-40, 40), rng.uniform(0, 180), 0), bevel=0.005)
    return view((0, 0, 3.4), 63)


def card_117():
    """Bronlauro Senza Freccia: alla rotonda ha preso la quarta uscita. Del terzo giro."""
    box("asfalto", (60, 60, 0.2), flat("8b90a8"), (0, 0, -0.1), bevel=0.01)
    for r, c in ((5.6, "7fc05a"),):
        lathe("prato", [(r, 0), (30, 0), (30, 0.12), (r, 0.12), (r, 0)], flat(c))
        lathe("cordolo", [(r - 0.25, 0), (r, 0), (r, 0.18), (r - 0.25, 0.18), (r - 0.25, 0)], flat(WHITE))
    for q in (0.0, 0.62):
        pts = []
        for i in range(60):
            a = i * 0.36
            r = 1.0 + i * 0.075 + q
            pts.append((math.cos(a) * r, math.sin(a) * r, 0.02, 0.13))
        tube("gommata", pts, flat("4a4660"), per=3, squash=0.15, seg=8)
    yield
    with posed((0, -0.1, 0.25), (0, 0, 24), 1.02):
        car("tonda", "rosso", ((-0.75, -1.05, 2.45, 0.6, 0.98), (0.75, -1.05, 2.45, 0.6, 0.98)), ("grande", 0, 1.0, 0.75, 0.34), (2.7, -1.0, 2.0, "aperta"), (-2.5, 0.3, 2.0, "aperta"), look=(0, -0.7, 0.75), pupil=0.3, iris="ffd23a", pattern=lambda p, n: "ffc933" if math.sin(math.atan2(p.y, p.x) * 3 + math.hypot(p.x, p.y) * 3.2) > 0.35 else None, mirrors=False)
    for i in range(6):
        a = i * math.tau / 6 + 0.3
        t = empty((math.cos(a) * 1.75, 0.1 + math.sin(a) * 1.3, 4.0), (-45, i * 25, 0), 0.24)
        for j in range(5):
            b = math.pi / 2 + j * math.tau / 5
            tube("stella", [(0, 0, 0, 0.42), (math.cos(b), 0, math.sin(b), 0.05)], flat("fff04a", glow=1), per=2, seg=8).parent = t
    for a, r in ((200, 3.0), (20, 3.1), (110, 3.4)):
        q = math.radians(a)
        puff((math.cos(q) * r, math.sin(q) * r, 0.4), 0.8, seed=a)
    return view((0, 0.1, 0.9), 62, (-0.3, -8.4, 9.8))


def card_118():
    """Spefodorso della Multa: otto braccia, quattro blocchetti, zero pietà."""
    strada("notte", seed=52)
    yield
    with posed((0, 0.1, 0)):
        b, face = mob(5.0, 3.1, "pera", "blu", 3, "urlo", (2.2, -1.1, 4.5, "presa", 0.55), (-2.2, -1.1, 4.5, "presa", 0.55), open_=0.45, tilt=24, iris="e2382e", belly="fffaf0", mouth_h=0.42, mouth_v=-0.46,
                      more=((2.35, -1.4, 3.1, "presa", 0.48), (-2.35, -1.4, 3.1, "presa", 0.48), (2.2, -1.5, 1.7, "presa", 0.4), (-2.2, -1.5, 1.7, "presa", 0.4), (1.2, -1.9, 0.95, "presa", 0.32), (-1.2, -1.9, 0.95, "presa", 0.32)))
        cap(face.top(0, -0.2), 1.6, (6, -5, 0))
    paddle((-2.2, -1.35, 5.0), (0, -8, 0), 0.9)
    siren((2.2, -1.3, 4.75), 1.0, "3f86e8")
    waves((2.2, -1.5, 5.2), 90, 2, 0.5, 0.25, 0.8, "a8d0ff")
    for x, z, a in ((-2.3, 3.5, -8), (2.3, 3.5, 10), (-2.15, 2.05, 12), (2.15, 2.05, -10)):
        for i in range(2):
            sheet((x + i * 0.1, -1.8 - i * 0.05, z + i * 0.06), (0, a + i * 8, 0), 0.72)
    for x in (-1.2, 1.2):
        tube("penna", [(x, -2.25, 0.75, 0.09), (x * 1.1, -2.25, 1.6, 0.08)], flat("e2382e", coat=0.8), per=2)
    rng = random.Random(10)
    for x, z in ((-1.3, 6.5), (1.4, 6.6), (0.2, 7.0), (-0.6, 0.25), (0.7, 0.2)):
        sheet((x, -0.8 if z > 3 else -2.6, z), (0 if z > 3 else -70, rng.uniform(-40, 40), 0), 0.55)
    return view((0, 0, 3.4), 62)


def card_119():
    """Spebrax del Terzo Piano: il parcheggio è lui. Ingresso dalla bocca."""
    outdoors("tramonto")
    asphalt("a49cb8", lines=())
    skyline(["c97a8a", "b06a94", "d98f8a"], y=18, low_=2.5, high=5.5, lit=0.5)
    for x, y, c, r in ((-3.2, 1.5, "7f9fd0", 30), (3.3, 1.8, "d8b060", -30)):
        dummy((x, y, 0), c, r, 0.55)
    yield
    # tre piani di cemento, ognuno coi suoi ospiti
    hull = [((0, 0.6, 1.3), (2.05, 1.5, 1.3), (0, 0, 0), 4, 6), ((0, 0.6, 3.35), (1.8, 1.35, 0.95), (0, 0, 0), 4, 6), ((0, 0.6, 5.05), (1.6, 1.25, 0.9), (0, 0, 0), 4, 6)]
    beast(hull, [], "ghiaccio", ((-0.72, 5.35, 0.52), (0.72, 5.35, 0.52)), ("grande", 0, 1.35, 1.35, 0.8),
          (((2.45, -1.2, 5.6), "aperta", (1.7, 0.2, 3.7), 1.7), ((-2.4, -1.4, 3.0), "aperta", (-1.8, 0.2, 3.5), 1.7)), lambda p, n: "ffc933" if (2.45 < p.z < 2.7 or 4.12 < p.z < 4.36) and abs(p.x) < 2.1 and p.y > -1.2 else None, open_=0.5, tilt=18, iris="e2382e", pupil=0.36, seed=3)
    box("buio", (3.0, 0.2, 0.95), flat("4a3f70"), (0, -0.72, 3.4), bevel=0.08)
    for x, c, e in ((-0.95, "rosso", "rana"), (0.0, "lime", "uno"), (0.95, "turchese", "rana")):
        with posed((x, -0.55, 3.0), (0, 0, 0), 0.27):
            car("tonda", c, e, "oh", None, None, open_=0.95, pupil=0.32, l=3.0, w=2.9)
    for x in (-1.45, -0.48, 0.48, 1.45):
        box("colonnina", (0.12, 0.2, 0.95), flat("d8d2e2"), (x, -0.86, 3.4), bevel=0.02)
    for i in range(-3, 4):
        box("merlo", (0.36, 0.3, 0.4), flat("e2483c" if i % 2 else WHITE), (i * 0.44, -0.4, 6.1), bevel=0.04)
    with posed((0.1, 0.4, 5.95), (0, 0, 14), 0.42):
        car("utilitaria", "arancio", "fari", "urlo", (2.1, -1.2, 3.3, "aperta"), (-2.1, -1.2, 3.3, "aperta"), open_=0.98, pupil=0.28)
    with posed((-2.4, -1.75, 3.35), (0, -14, 24), 0.36):
        car("tonda", "rosa", "rana", "urlo", None, None, open_=0.98, pupil=0.28)
    striped_pole((1.55, -1.5, 0.35), (0, -78, 0), 2.6, 0.1)
    # la lingua fa da rampa
    tube("rampa", [(0, -0.7, 0.85, 0.65), (0, -1.6, 0.6, 0.7), (0, -2.6, 0.12, 0.75), (0, -3.1, 0.0, 0.7)], flat("ff7f96", coat=0.6), squash=0.16)
    with posed((0.05, -2.0, 0.55), (-16, 0, 172), 0.27):
        car("berlina", "blu", "fari", "riso", None, None)
    return view((0, 0, 3.45), 58)


def card_120():
    """Butodorso del Terzo Piano: guardiano del tetto. Il pedaggio è in copertoni."""
    terrazza("notte", lines=())
    rng = random.Random(30)
    for i in range(26):
        a, d = rng.uniform(0, math.tau), rng.uniform(0.9, 2.7)
        wheel((math.cos(a) * d, 0.2 + math.sin(a) * d * 0.7, 0.2 + max(0, 1.5 - d * 0.55) * rng.uniform(0.6, 1)), 0.5, 0.34, rng.choice(["ffd23a", STEEL, "f7c23a", "e2382e"]), rot=(rng.uniform(-10, 10), 80 + rng.uniform(-15, 15), rng.uniform(0, 180)))
    yield
    for s_ in (-1, 1):
        wing([(s_ * x, 0.9 + 0.05 * i, z) for i, (x, z) in enumerate(((0.7, 3.0), (1.5, 5.6), (2.0, 6.5), (2.75, 5.2), (2.35, 4.7), (2.6, 3.7), (2.05, 3.6), (1.9, 2.7), (1.3, 2.8)))], "e2483c", (1, 2, 3, 5, 7), "c98518")
    beast([((0, 0.5, 1.75), (1.35, 1.25, 1.15), (0, 0, 0), 4, 2.6), ((-1.0, -0.55, 0.75), (0.5, 0.8, 0.4)), ((1.0, -0.55, 0.75), (0.5, 0.8, 0.4))],
          [[(0, 0.4, 2.3, 0.85), (0.15, 0.1, 3.1, 0.62), (0, -0.4, 3.9, 0.6)], [(1.0, 0.9, 1.0, 0.6), (2.2, 0.6, 0.8, 0.4), (2.5, -0.7, 0.75, 0.26), (1.8, -1.5, 0.7, 0.14), (1.2, -1.7, 0.95, 0.05)]], "oro",
          hands=(((2.0, -1.5, 2.7), "aperta", (1.1, 0.1, 2.2), 1.3), ((-2.0, -1.5, 2.3), "aperta", (-1.1, 0.1, 2.2), 1.3)), pattern=lambda p, n: "fff1d2" if (p.x / 0.85) ** 2 + ((p.z - 1.8) / 0.95) ** 2 < 1 and n.y < -0.25 else None, shine=0.8)
    # la testa è un'automobile
    with posed((0, -0.55, 3.55), (0, 0, 10), 0.72):
        car("bolide", "oro", ((-0.95, 1.12, 0.52), (0.95, 1.12, 0.52)), ("grande", 0, 0.52, 1.05, 0.36), None, None, open_=0.45, tilt=24, iris="e2382e", pupil=0.3, wheels=None, bumper=False, plate=False, w=3.3, l=3.6, pattern=band("rosso", 0.24), mirrors=False)
        for q in (-1, 1):
            tube("corno", [(q * 0.75, 0.6, 1.9, 0.3), (q * 1.3, 0.8, 2.6, 0.22), (q * 1.25, 0.6, 3.5, 0.03)], flat(CREAM, coat=0.6))
            siren((q * 0.42, 0.3, 2.1), 0.75, "ff5a2e")
    for i in range(4):
        cono((0.25 - i * 0.02, 0.95 + i * 0.05, 3.3 - i * 0.55), 0.4, (-60, 0, 0), "e2483c")
    flame((-0.75, -2.35, 3.75), (28, -112, 0), 0.95)
    for i in range(7):
        ball("favilla", (rng.uniform(-2.5, -1.2), -2.2, rng.uniform(4.2, 5.6)), 0.06, flat("ffd23a", glow=1))
    return view((0, 0, 3.4), 62)


if __name__ == "__main__":
    k.draw_cards("PAR", globals())
