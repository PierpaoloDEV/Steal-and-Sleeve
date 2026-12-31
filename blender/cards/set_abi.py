"""Le illustrazioni del set Discoteca degli Abissi (#228): creature marine tra pista, console, bar e fila all'ingresso.

    uv run --no-project --with pillow blender/cards/make.py ABI <cartella> 51 97 113

I numeri sono quelli stampati sulle carte (da 1 a 120). Ogni luogo ha il pavimento a z = 0 e il
protagonista verso (0, 0, 0), che guarda -Y. La scena segue il titolo della carta: "della Pista
Allagata" ha l'acqua, "del Privé" il cordone, "del Lento delle Tre" le tre di notte.

Al neon le tinte unite si spengono (`flat`): vanno bene per gli sfondi. Quello che sta davanti usa
`vivo`, che resta colorato; `luce` è accesa e in `finish.py` prende il bagliore, quindi le superfici
grandi vogliono luci scure. I corpi fusi (`beast`) e gli effetti sono quelli del set PAR.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bmesh  # noqa: E402
import bpy  # noqa: E402
import ink_kit as k  # noqa: E402
import monsters  # noqa: E402
import props  # noqa: E402
import set_par  # noqa: E402
from ink_kit import V, ball, box, empty, lathe, mix, rgb, step, tube  # noqa: E402
from monsters import INK, posed  # noqa: E402
from props import coins, crown, strokes, umbrella, zeds  # noqa: E402
from set_par import beast, heart, no_shadow, spots, stripes, view, waves  # noqa: E402

# i cinque colori del set (SPEC §7.1), più accesi, e quelli per variare: chiaro e scuro
monsters.COLORS.update({
    "ciano": ("5cecff", "1a66c8"), "magenta": ("ff62d6", "9420a8"), "giallo": ("ffee58", "d8742a"), "viola": ("a98cff", "4628c8"), "acqua": ("62ffc0", "14808c"),
    "corallo": ("ff7c6c", "b02a68"), "arancio": ("ffab4a", "c8403a"), "rosa": ("ffb4dc", "c8509c"), "blu": ("6a94ff", "2c34b8"), "perla": ("ccd4fa", "6f78d0"),
    "lime": ("ccff5e", "3a9448"), "notte": ("6a62b8", "241c68"), "rosso": ("ff5468", "a01858"),
})
CIANO, MAGENTA, GIALLO, VIOLA, ACQUA = "3fd6e8", "e84fc0", "f5dc4a", "7d6cf0", "4fe0a0"
WHITE, GOLD, RED, PINK = "fffaf0", "ffc83a", "ff4a62", "ff8ad0"


# ---------------------------------------------------------------- i materiali del neon

flat = k.flat


def vivo(color, coat=0.0, glow=0.0, keep=0.3, **_):
    """Come `flat`, ma al neon resta colorato: per quello che sta davanti."""
    if glow or k.STYLE != "neon":
        return flat(color, coat, glow)
    key = (color, coat, "vivo", keep)
    if key not in k._flat:
        m = k.toon(color, color, 0, coat)
        q = next(n for n in m.node_tree.nodes if n.type == "MIX" and abs(n.inputs[0].default_value - 0.85) < 0.001)
        q.inputs[0].default_value = keep
        k._flat[key] = m
    return k._flat[key]


def luce(color):
    return flat(color, glow=1)


# occhi, denti e oggetti di scena stanno sempre davanti
for q in (k, monsters, props, set_par):
    q.flat = vivo


def tinta(color):
    return monsters.COLORS[color][0] if color in monsters.COLORS else color


def dipinto(name, mesh, fn, line, glow=0):
    """Una mesh dipinta punto per punto, col suo colore nei contorni."""
    k.paint(mesh, fn)
    return k.link(name, mesh, k.toon(name, shine=0.25, line=tinta(line), glow=glow))


# ---------------------------------------------------------------- i pezzi delle creature

def fan(at, angle, r=1.0, spread=100, color="ciano", tip=None, n=5, dip=0.16, rot=(0, 0, 0), bulge=0.0, wave=0.07, oval=0.3, parent=None):
    """Una pinna a ventaglio nel piano xz: angle è dove punta (0 = +x, 90 = in alto), n i raggi."""
    a, b = (rgb(c) for c in monsters.COLORS.get(color, (color, color)))
    c = rgb(tinta(tip)) if tip else a
    bm = bmesh.new()
    cols, rows = n * 8, 7
    grid = []
    for i in range(cols + 1):
        f = i / cols
        q = math.radians(angle + (f - 0.5) * spread)
        long = r * (1 - oval + oval * math.sin(math.pi * f)) * (1 - dip * abs(math.sin(math.pi * n * f)))
        grid.append([bm.verts.new((math.cos(q) * long * t, wave * r * math.cos(math.tau * n * f) * t - bulge * r * math.sin(math.pi * min(t, 0.98)) * (0.35 + 0.65 * math.sin(math.pi * f)), math.sin(q) * long * t))
                     for t in (0.1 + 0.9 * j / (rows - 1) for j in range(rows))])
    for u, v in zip(grid, grid[1:]):
        for j in range(rows - 1):
            bm.faces.new((u[j], u[j + 1], v[j + 1], v[j]))
    mesh = k.mesh_of(bm, "pinna")

    def fn(p, _):
        t = p.length / r
        f = ((math.degrees(math.atan2(p.z, p.x)) - angle + 180) % 360 - 180) / spread + 0.5
        ray = abs(math.sin(math.pi * n * f))
        return mix(b, mix(a, c, step(0.35, 0.95, t)), step(0.05, 0.4, ray) * 0.8 + 0.2 * t)
    o = dipinto("pinna", mesh, fn, tip or color)
    s = o.modifiers.new("s", "SOLIDIFY")
    s.thickness, s.offset = 0.05, 0
    return k.place(o, at, rot, parent)


def ventose(path, color="perla", every=5, size=0.55, side=(0, -1, 0)):
    """Le ventose lungo un tentacolo già curvato: palline sul lato della camera."""
    side = V(side)
    m = vivo(tinta(color), 0.4)
    for p in k.curve(path, 8)[3::every]:
        if p[3] > 0.05:
            ball("ventosa", V(p[:3]) + side * p[3] * 0.9, p[3] * size, m)


def ricciolo(p, r, turn=1, size=0.35, start=0):
    """I punti di una punta arricciata nel piano xz che parte da p."""
    x, y, z = p
    out = []
    for i in range(1, 6):
        a = math.radians(start) + turn * i * 1.05
        q = size * (1 - i * 0.13)
        out.append((x + turn * (q * math.sin(a)), y, z + size - q * math.cos(a), r * (1 - i * 0.14)))
    return out


def chela(p, way, size=1.0, wide=0.45):
    """Palle e tubi di una chela in `p`, che si apre verso `way` (gradi nel piano xz)."""
    p, a = V(p), math.radians(way)
    d, n = V((math.cos(a), 0, math.sin(a))), V((-math.sin(a), 0, math.cos(a)))
    s = size
    parts = [(p, (0.42 * s, 0.32 * s, 0.42 * s))]
    tubes = []
    for q, thick in ((1, 0.25), (-1, 0.17)):
        tubes.append([(*(p + n * q * 0.16 * s), 0.27 * s), (*(p + d * 0.5 * s + n * q * (0.2 + wide) * s), thick * s), (*(p + d * 1.15 * s + n * q * (0.03 + wide * 0.4) * s), 0.05 * s)])
    return parts, tubes


def bestia(parts, tubes=(), color="ciano", eyes=(), mouth=None, hands=(), fins="", line=None, **kw):
    """`beast` coi modi di finire un braccio degli abissi: (punto, tipo, spalla[, grossezza[, verso]]);
    oltre a aperta, presa e punta ci sono pinna, chela, tent (tentacolo arricciato) e moncone."""
    parts, tubes, later, std = list(parts), list(tubes), [], []
    for h in hands:
        p, kind, sh = V(h[0]), h[1], V(h[2])
        s = h[3] if len(h) > 3 else 1.0
        side = 1 if p.x > sh.x else -1
        mid = (p + sh) / 2 + V((side * 0.22, -0.1, -0.24)) * s
        d = p - mid
        way = h[4] if len(h) > 4 else math.degrees(math.atan2(d.z, d.x))
        if kind == "pinna":
            tubes.append([(*sh, 0.26 * s), (*mid, 0.19 * s), (*p, 0.14 * s)])
            later.append((p - d.normalized() * 0.1, way, 0.85 * s))
        elif kind == "chela":
            tubes.append([(*sh, 0.2 * s), (*mid, 0.16 * s), (*p, 0.2 * s)])
            b, t = chela(p, way, s * 1.05)
            parts += b
            tubes += t
        elif kind == "tent":
            path = [(*sh, 0.27 * s), (*mid, 0.2 * s), (*p, 0.14 * s)] + ricciolo(p, 0.12 * s, side, 0.26 * s, way - 0 if side > 0 else 180 - way)
            tubes.append(path)
            later.append(path)
        elif kind == "moncone":
            tubes.append([(*sh, 0.26 * s), (*mid, 0.22 * s), (*p, 0.2 * s)])
        else:
            std.append((h[0], kind, h[2], s * 1.05))
    out = beast(parts, tubes, color, eyes, mouth, std, **kw)
    for q in later:
        if isinstance(q, list):
            ventose(q)
        else:
            fan(q[0], q[1], q[2], 95, fins or color, n=4)
    return out


MOODS = {**set_par.MOUTHS, "ghigno": ("sorriso", 0.36, 0.1), "zitto": ("storta", 0.12, 0.02)}


def bocca(kind, x, z, s=2.0):
    kind, a, b = MOODS[kind]
    return (kind, x, z, a * s, b * s)


def mani(right, left, more, x, z, y=-0.15, s=1.0):
    """right, left e more sono (x, y, z, tipo[, verso]); le spalle stanno in (±x, y, z)."""
    out = []
    for q, p in [(1, right), (-1, left)] + [(1 if p[0] > 0 else -1, p) for p in more]:
        if p:
            out.append((p[:3], p[3], (q * x, y, z), s, *p[4:]))
    return out


def pancia(color, w, z, h, x=0.0):
    c = tinta(color)
    return lambda p, n: c if n.y < 0.15 and ((p.x - x) / w) ** 2 + ((p.z - z) / h) ** 2 < 1 else None


def oppure(*fns):
    """Il primo disegno che dice un colore vince."""
    def fn(p, n):
        for f in fns:
            q = f(p, n)
            if q is not None:
                return q
        return None
    return fn


def squame(color, size=0.42):
    """Le squame: archi sfalsati."""
    def fn(p, n):
        row = math.floor(p.z / (size * 0.62))
        u = ((p.x + p.y * 0.6) / size + 0.5 * (row % 2)) % 1 - 0.5
        v = p.z / (size * 0.62) - row
        return color if abs(math.hypot(u * 1.5, v * 0.95) - 0.8) < 0.13 else None
    return fn


# ---------------------------------------------------------------- chi viene a ballare

def pesce(color="ciano", fins="magenta", h=3.5, w=1.1, mouth="riso", right=None, left=None, more=(), eyes=2, belly="perla", pattern=None, feet=True, crest=1.0, deep=0.8, bend=0.0, **kw):
    """Un pesce in piedi sulla coda. bend lo piega di lato; deep quanto è spesso."""
    b = bend
    parts = [((b * 0.4, 0, h * 0.6), (w, w * deep, h * 0.38))]
    tubes = [[(b * 0.2, 0, h * 0.4, w * 0.62), (0, 0.03, h * 0.2, w * 0.3), (0, 0.05, 0.45, 0.16)]]
    pts = {2: ((-0.4, 0.7, 0.36), (0.4, 0.7, 0.36)), 1: ((0, 0.72, 0.6),), "storti": ((-0.42, 0.69, 0.3), (0.38, 0.73, 0.46)), 3: ((-0.5, 0.68, 0.27), (0, 0.79, 0.33), (0.5, 0.68, 0.27))}[eyes]
    draw = oppure(*[f for f in (pancia(belly, w * 0.62, h * 0.42, h * 0.17, b * 0.3) if belly else None, pattern) if f])
    if feet:
        for s in (-1, 1):
            fan((s * 0.05, 0, 0.62), 270 + s * 56, 1.0, 74, fins, n=4)
    if crest:
        fan((b * 0.4, 0.12, h * 0.9), 90, 1.0 * crest, 130, fins, n=6)
    return bestia(parts, tubes, color, [(b * 0.4 + x * w, z * h, r * w) for x, z, r in pts], bocca(mouth, b * 0.4, h * 0.52, 1.75 * w), mani(right, left, more, w * 0.72, h * 0.5), fins, pattern=draw, **kw)


def squalo(color="blu", h=4.1, w=1.15, mouth="denti", right=None, left=None, more=(), fins=None, belly="perla", feet=True, snout=1.0, pattern=None, **kw):
    """Uno squalo in piedi: il muso a punta sopra la bocca, la pancia chiara."""
    fins = fins or color
    parts = [((0, 0, h * 0.5), (w, w * 0.82, h * 0.42)), ((0, -0.15, h * 0.76), (w * 0.86, w * 0.8, h * 0.17))]
    tubes = [[(0, -0.1, h * 0.8, w * 0.7), (0, -w * 0.6, h * 0.88, w * 0.46), (0, -w * 1.15 * snout, h * 0.93, 0.13)], [(0, 0, h * 0.3, w * 0.62), (0, 0.05, 0.45, 0.2)]]
    if feet:
        for s in (-1, 1):
            fan((s * 0.05, 0, 0.62), 270 + s * 58, 1.1, 60, fins, n=2, dip=0.1)
    fan((0, w * 0.6, h * 0.62), 40, 1.6, 50, fins, n=2, dip=0.08, rot=(0, 0, 60))
    draw = oppure(*[f for f in (pancia(belly, w * 0.72, h * 0.42, h * 0.32), pattern) if f])
    out = bestia(parts, tubes, color, [(s * w * 0.52, h * 0.8, w * 0.27) for s in (-1, 1)], bocca(mouth, 0, h * 0.63, 2.0 * w), mani(right, left, more, w * 0.8, h * 0.52, s=1.05), fins, pattern=draw, **kw)
    for s in (-1, 1):
        for i in range(3):
            z = h * (0.5 - i * 0.045)
            tube("branchia", [(*out.front(s * w * 0.66, z + 0.1, 0.01), 0.03), (*out.front(s * w * 0.7, z - 0.08, 0.01), 0.03)], vivo("2a2470"), per=2, seg=6)
    return out


def lanterna(root, tip, r=0.26, color=GIALLO, stalk="notte", glow="fff6b0"):
    """La lucina delle rane pescatrici, col suo alone di trattini."""
    root, tip = V(root), V(tip)
    mid = (root + tip) / 2 + V((0, 0.1, 0.75))
    m = vivo(tinta(stalk), 0.3)
    tube("canna", [(*root, 0.11), (*mid, 0.075), (*(tip + V((0, 0, r * 0.8))), 0.06)], m)
    lathe("cappuccio", [(0, r * 1.25), (r * 0.5, r * 1.1), (r * 0.7, r * 0.7), (0, r * 0.7)], m, tip)
    ball("lucina", tip, r, luce(glow))
    strokes(tip, range(0, 360, 45), r * 1.6, r * 2.3, color)


def rana(color="viola", mouth="gola", right=None, left=None, more=(), lure=(0.2, -1.5, 4.0), glow="fff6b0", eyes=((-0.55, 2.45, 0.32), (0.55, 2.45, 0.32)), fins="magenta", legs=True, teeth=True, pattern=None, w=1.0, belly=None, **kw):
    """Una rana pescatrice: tutta bocca, i denti all'infuori e la lucina."""
    parts = [((0, 0, 1.75), (1.5 * w, 1.25, 1.3)), ((0, -0.32, 1.05), (1.38 * w, 1.15, 0.72))]
    tubes = []
    if legs:
        for s in (-1, 1):
            parts.append(((s * 0.75, -0.45, 0.2), (0.42, 0.55, 0.2)))
            tubes.append([(s * 0.7, -0.2, 0.25, 0.25), (s * 0.7, 0, 0.9, 0.35)])
    fan((1.25 * w, 0.75, 1.7), 25, 1.3, 80, fins, n=4)
    out = bestia(parts, tubes, color, eyes, bocca(mouth, 0, 1.4, 2.75) if mouth else None, mani(right, left, more, 1.15 * w, 1.6), fins, pattern=pattern or (pancia(belly, 1.0, 0.6, 0.5) if belly else None), **kw)
    if teeth and mouth in ("gola", "urlo", "denti"):
        _, _, z, a, b = bocca(mouth, 0, 1.4, 2.75)
        for x, t in ((-0.72, 0.75), (-0.32, 0.5), (0.36, 0.62), (0.74, 0.8)):
            p = out.front(x * a, z - b * 0.92, 0.04)
            monsters.teeth([(p, p + V((0.02, -0.12, b * t * 1.5)), 0.11)], "fffbe0")
    if lure:
        lanterna(out.top(0, -0.1, -0.05), lure, stalk=color, glow=glow)
    return out


def tentacolo(a, tip, r=0.27, turn=None, lift=0.35, curl=0.3):
    """Dal corpo a `tip`, con la punta arricciata."""
    a, tip = V(a), V(tip)
    turn = turn or (1 if tip.x >= a.x else -1)
    mid = a.lerp(tip, 0.55) + V((turn * 0.18, -0.05, lift))
    return [(*a, r), (*mid, r * 0.74), (*tip, r * 0.5)] + (ricciolo(tip, r * 0.42, turn, curl) if curl else [])


def polpo(color="magenta", h=0.0, mouth="riso", up=(), down=6, eyes=((-0.42, 2.35, 0.4), (0.42, 2.35, 0.4)), big=1.0, pattern=None, ears=0, wide=1.75, suck="perla", hat=None, **kw):
    """Un polpo: `up` sono i tentacoli che fanno qualcosa, (x, y, z[, ricciolo]); down quelli per terra."""
    parts = [((0, 0.05, 3.05 + h), (1.2 * big, 1.1 * big, 1.15 * big)), ((0, 0, 2.05 + h), (0.92, 0.85, 0.72))]
    tubes, sucked = [], []
    for p in up:
        s = 1 if p[0] > 0 else -1
        t = tentacolo((s * 0.5, -0.25, 1.65 + h), p[:3], 0.28, curl=p[3] if len(p) > 3 else 0.28)
        tubes.append(t)
        sucked.append(t)
    for i in range(down):
        f = i / max(1, down - 1) * 2 - 1
        s = 1 if f > 0 else -1
        q = abs(f)
        t = [(f * 0.5, -0.15, 1.65 + h, 0.3), (f * wide * 0.72, -0.35 - 0.35 * (1 - q), 0.75 + h * 0.6 + 0.12 * (i % 2), 0.25), (f * wide, -0.45 - 0.7 * (1 - q), 0.14, 0.18)]
        t += [(f * wide + s * 0.42, -0.6 - 0.8 * (1 - q), 0.12, 0.12), (f * wide + s * 0.62, -0.6 - 0.8 * (1 - q), 0.36, 0.09), (f * wide + s * 0.4, -0.6 - 0.8 * (1 - q), 0.46, 0.05)]
        tubes.append(t)
    if ears:
        for s in (-1, 1):
            tubes.append([(s * 0.95, 0, 3.5 + h, 0.3), (s * 1.5, 0, 3.85 + h, 0.3), (s * 1.95, 0, 3.7 + h, 0.12)])
    out = bestia(parts, tubes, color, [(x, z + h, r) for x, z, r in eyes], bocca(mouth, 0, 1.78 + h, 1.5), pattern=pattern, **kw)
    for t in sucked:
        ventose(t, suck, 5)
    return out


def medusa(color="ciano", frills="magenta", z=2.7, r=1.35, mouth="riso", right=None, left=None, more=(), n=7, long=2.3, eyes=2, dots="perla", sway=0.3, tall=1.0, seed=1, pattern=None, **kw):
    """Una medusa: la campana con la faccia, il volant, i filamenti che ondeggiano."""
    rng = random.Random(seed)
    parts = [((0, 0, z), (r, r * 0.9, r * 0.92 * tall), (0, 0, 0), 4, 2.4, 0.12)]
    for i in range(12):
        a = i * math.tau / 12
        parts.append(((math.cos(a) * r * 0.86, math.sin(a) * r * 0.78, z - r * 0.62), 0.3 * r))
    for i in range(n):
        f = i / (n - 1) * 2 - 1
        x, y = f * r * 0.8, -0.1 - 0.35 * (i % 2) + 0.2
        p = [(x, y, z - r * 0.55, 0.13)]
        for j in range(1, 6):
            p.append((x * (1 + 0.06 * j) + math.sin(j * 1.5 + i) * sway * (0.4 + j * 0.13), y, z - r * 0.55 - long * j / 5 * (0.8 + 0.2 * rng.random()), 0.12 - j * 0.016))
        tube("filamento", p, vivo(tinta(frills if i % 2 else color), 0.4), per=6, seg=10)
    e = {2: ((-0.4, 0.05, 0.3), (0.4, 0.05, 0.3)), 1: ((0, 0.12, 0.48),), 3: ((-0.55, 0.0, 0.22), (0, 0.16, 0.3), (0.55, 0.0, 0.22)), "storti": ((-0.4, 0.02, 0.24), (0.36, 0.1, 0.38))}[eyes]
    c = tinta(dots) if dots else None

    def fn(p, q):
        if not c:
            return None
        a = math.atan2(p.x, -p.y)
        return c if p.z > z + r * 0.42 and math.hypot(((a * 1.6 + 0.5) % 1 - 0.5) * r * 0.5, p.z - z - r * 0.64) < 0.11 * r else None
    out = bestia(parts, [], color, [(x * r, z + v * r, q * r) for x, v, q in e], bocca(mouth, 0, z - r * 0.42, 1.4 * r), mani(right, left, more, r * 0.8, z - r * 0.5), pattern=pattern or fn, shine=0.8, **kw)
    return out


def granchio(color="corallo", right=(2.0, -0.6, 3.0, "chela", 80), left=(-2.0, -0.6, 3.0, "chela", 100), more=(), mouth="riso", legs=3, eye=0.4, stalk=0.9, pattern=None, claw=1.15, lift=0.0, belly="perla", stance=1.0, **kw):
    """Un granchio: gli occhi sui peduncoli, le chele, le zampe ai lati."""
    z = 1.45 + lift
    parts = [((0, 0, z), (1.45, 1.0, 0.92), (0, 0, 0), 4, 2.6)]
    tubes = []
    for s in (-1, 1):
        tubes.append([(s * 0.45, -0.3, z + 0.6, 0.17), (s * 0.52, -0.42, z + 0.7 + stalk, 0.15)])
        for i in range(legs):
            tubes.append([(s * 1.0, 0.1 - i * 0.3, z - 0.25, 0.22), (s * (1.75 + i * 0.05) * stance, 0.25 - i * 0.45, z + 0.12 - i * 0.22, 0.17), (s * (1.95 - i * 0.18) * stance, 0.2 - i * 0.6, 0.03, 0.06)])
    eyes = [(s * 0.54, -0.55, z + 0.9 + stalk, eye, kw.get("open_", 0.85) if kw.get("open_") != "dorme" else 0.12) for s in (-1, 1)]
    return bestia(parts, tubes, color, eyes, bocca(mouth, 0, z - 0.1, 2.2), mani(right, left, more, 1.15, z + 0.15, -0.5, claw), pattern=pattern or (pancia(belly, 1.0, z - 0.75, 0.45) if belly else None), **kw)


def cavalluccio(color="giallo", fins="magenta", mouth="oh", right=None, left=None, more=(), side=-1, eyes=0.36, pattern=None, h=0.0, **kw):
    """Un cavalluccio: il muso a trombetta verso `side`, la coda arricciata."""
    s = -side
    body = [(0, 0, 3.75 + h, 0.5), (s * 0.2, 0.05, 3.1 + h, 0.55), (s * 0.35, 0, 2.35 + h * 0.8, 0.85), (s * 0.22, 0, 1.55 + h * 0.5, 0.66), (-s * 0.05, 0, 0.95, 0.4), (-s * 0.15, 0, 0.45, 0.28), (s * 0.15, 0, 0.17, 0.2), (s * 0.55, 0, 0.2, 0.16), (s * 0.68, 0, 0.5, 0.12), (s * 0.45, 0, 0.66, 0.09), (s * 0.3, 0, 0.5, 0.06)]
    parts = [((0, 0, 3.85 + h), (0.72, 0.68, 0.62))]
    snout = [(side * 0.2, -0.45, 3.7 + h, 0.36), (side * 0.75, -0.95, 3.55 + h, 0.19), (side * 1.25, -1.25, 3.5 + h, 0.2)]
    for i in range(5):
        a = math.radians(90 - side * (i - 1.2) * 27)
        k_ = V((math.cos(a), 0, math.sin(a)))
        fan(V((0, 0.1, 3.85 + h)) + k_ * 0.55, math.degrees(a), 0.62 - abs(i - 1.5) * 0.06, 42, fins, n=1, dip=0)
    fan((s * 0.95, 0.2, 2.3 + h * 0.8), 90 - s * 78, 0.95, 105, fins, n=6)
    ring = tinta(fins)

    def rows(p, n):
        return ring if p.z < 3.0 + h and math.sin(p.z * 13) > 0.72 and n.y < 0.5 else None
    out = bestia(parts, [body, snout], color, [(-0.36, 4.0 + h, eyes), (0.36, 4.0 + h, eyes)], None, mani(right, left, more, 0.6, 2.75 + h, s=0.9), fins, pattern=pattern or rows, **kw)
    p = V((side * 1.32, -1.43, 3.49 + h))
    if mouth:
        ball("bocca", p, (0.13, 0.08, 0.15), vivo("5a1240"), (0, 0, side * -50))
    return out


def palla(color="giallo", spines="arancio", z=1.9, r=1.5, mouth="oh", right=None, left=None, more=(), fins="corallo", eyes=((-0.5, 0.32, 0.32), (0.5, 0.32, 0.32)), belly="perla", feet=True, long=0.5, tail=True, tall=0.95, **kw):
    """Un pesce palla, gonfio e pieno di aculei."""
    parts = [((0, 0, z), (r, r * 0.92, r * tall))]
    sh = mani(right, left, more, r * 0.92, z - 0.1)
    if feet:
        for s in (-1, 1):
            fan((s * r * 0.35, -0.3, z - r * 0.82), 270 + s * 20, z - r * 0.8 + 0.05, 80, fins, n=3)
    if tail:
        fan((r * 0.8, 0.8, z - 0.1), 15, 1.15, 70, fins, n=4)
    out = bestia(parts, [], color, [(x * r, z + v * r, q * r) for x, v, q in eyes], bocca(mouth, 0, z - r * 0.24, 1.5 * r), sh, fins, pattern=(lambda p, n: tinta(belly) if p.z < z - r * 0.32 and n.y < 0.5 else None) if belly else None, **kw)
    m = vivo(tinta(spines), 0.3)
    for i in range(70):
        q = 1 - 2 * (i + 0.5) / 70
        a = i * 2.39996
        d = V((math.cos(a) * math.sqrt(1 - q * q), math.sin(a) * math.sqrt(1 - q * q), q))
        if d.y > 0.45 or (d.y < -0.35 and abs(d.x) < 0.78 and -0.5 < d.z < 0.72):
            continue
        p = V((d.x * r, d.y * r * 0.92, z + d.z * r * tall))
        tube("aculeo", [(*(p - d * 0.06), 0.11 * r / 1.5), (*(p + d * long), 0.012)], m, per=2, seg=8)
    return out


def calamaro(color="corallo", fins="rosa", mouth="riso", right=None, left=None, more=(), eyes=((-0.45, 2.1, 0.38), (0.45, 2.1, 0.38)), h=0.0, legs=6, pattern=None, lean=0.0, **kw):
    """Un calamaro: il mantello a punta con le due ali in cima, i tentacoli corti da gambe."""
    parts = [((0, 0, 1.95 + h), (0.92, 0.85, 0.75))]
    tubes = [[(0, 0, 1.9 + h, 0.88), (lean * 0.3, 0.05, 3.0 + h, 0.95), (lean * 0.7, 0.05, 4.0 + h, 0.62), (lean, 0, 4.9 + h, 0.12)]]
    for i in range(legs):
        f = i / (legs - 1) * 2 - 1
        tubes.append([(f * 0.55, -0.1 - 0.2 * (i % 2), 1.5 + h, 0.25), (f * 0.85, -0.2 - 0.3 * (i % 2), 0.75 + h * 0.5, 0.2), (f * 1.15, -0.3 - 0.4 * (i % 2), 0.14, 0.15), (f * 1.5, -0.45 - 0.4 * (i % 2), 0.13, 0.07)])
    for s in (-1, 1):
        fan((lean * 0.8 + s * 0.2, 0.1, 4.05 + h), 90 - s * 62, 1.25, 72, fins, n=3)
    return bestia(parts, tubes, color, [(x, z + h, r) for x, z, r in eyes], bocca(mouth, 0, 1.6 + h, 1.6), mani(right, left, more, 0.65, 1.75 + h), fins, pattern=pattern or spots(tinta(fins), 1.6), **kw)


def murena(path, color="acqua", fins="giallo", mouth="denti", eyes=((-0.34, 0.28, 0.27), (0.34, 0.28, 0.27)), hands=(), pattern=None, head=0.8, lure=None, long=1.0, **kw):
    """Una murena: `path` va dalla coda alla testa, (x, y, z, raggio)."""
    hx, hy, hz = path[-1][:3]
    s = head
    parts = [((hx, hy - 0.1, hz + 0.1 * s), (0.82 * s, 0.95 * s * long, 0.72 * s)), ((hx, hy - 0.3 * s, hz - 0.4 * s), (0.72 * s, 0.85 * s * long, 0.42 * s))]
    pts = k.curve(path, 6)
    for a, b in list(zip(pts, pts[1:]))[3:-4:3]:
        d = V(b[:3]) - V(a[:3])
        way = math.degrees(math.atan2(d.z, d.x)) + (90 if d.x < 0 else -90) * (-1 if abs(d.x) > abs(d.z) * 0.2 else 1)
        q = math.radians(way)
        fan(V(a[:3]) + V((math.cos(q), 0, math.sin(q))) * a[3] * 0.7, way, a[3] * 0.95 + 0.12, 60, fins, n=2)
    out = bestia(parts, [path], color, [(hx + x * s / 0.8, hz + z * s / 0.8, r * s / 0.8) for x, z, r in eyes], bocca(mouth, hx, hz - 0.25 * s, 1.7 * s / 0.8 * 0.8), hands, fins, pattern=pattern or spots(tinta(fins), 2.0, 3, 0.18), **kw)
    if lure:
        lanterna((hx, hy - 0.2, hz + 0.75 * s), lure, stalk=color)
    return out


def razza(color="viola", mouth="riso", belly="perla", flap=12, z=2.35, tail=((0, 0, 0.9, 0.2), (0.5, -0.1, 0.3, 0.13), (1.3, -0.1, 0.2, 0.08), (1.8, -0.1, 0.6, 0.03)), right=None, left=None, more=(), eyes=((-0.42, 0.42, 0.34), (0.42, 0.42, 0.34)), pattern=None, wide=1.0, **kw):
    """Una razza in piedi, con le ali a mantello e la faccia sulla pancia."""
    parts = [((0, 0, z), (0.95, 0.42, 1.45))]
    tubes = [list(tail)] if tail else []
    for s in (-1, 1):
        a = math.radians(flap)
        parts.append(((s * 1.05 * wide * math.cos(a), 0.05, z + 0.15 + 1.05 * math.sin(a)), (1.25 * wide, 0.24, 0.78), (0, -s * flap, 0)))
        tubes.append([(s * 1.4 * wide * math.cos(a), 0.05, z + 0.2 + 1.4 * math.sin(a), 0.4), (s * 2.35 * wide * math.cos(a + 0.12), 0.0, z + 0.2 + 2.35 * math.sin(a + 0.12), 0.08)])
        tubes.append([(s * 0.35, -0.1, z + 1.25, 0.24), (s * 0.5, -0.3, z + 1.8, 0.1)])
    out = bestia(parts, tubes, color, [(x, z + v, r) for x, v, r in eyes], bocca(mouth, 0, z - 0.15, 1.9), mani(right, left, more, 0.7, z - 0.2), pattern=pattern or pancia(belly, 0.8, z - 0.1, 1.2), **kw)
    for s in (-1, 1):
        for i in range(3):
            tube("branchia", [(*out.front(s * (0.25 + i * 0.05), z - 0.62 - i * 0.17, 0.01), 0.025), (*out.front(s * (0.5 + i * 0.03), z - 0.56 - i * 0.17, 0.01), 0.025)], vivo("5a3aa0"), per=2, seg=6)
    return out


def stella(color="arancio", dots="giallo", arms=(90, 18, 162, -58, 238), at=(0, 2.2), r=1.9, mouth="riso", eyes=((-0.34, 0.24, 0.3), (0.34, 0.24, 0.3)), thick=0.62, pattern=None, bends=(0, 0, 0, 0, 0), **kw):
    """Una stella marina: arms sono i gradi delle cinque braccia, bends quanto si piegano."""
    x, z = at
    tubes = []
    for a, b in zip(arms, bends):
        q, e = math.radians(a), math.radians(a + b)
        tubes.append([(x, 0, z, thick), (x + math.cos(q) * r * 0.5, 0, z + math.sin(q) * r * 0.5, thick * 0.78), (x + math.cos(q) * r * 0.5 + math.cos(e) * r * 0.58, -0.05, z + math.sin(q) * r * 0.5 + math.sin(e) * r * 0.58, thick * 0.3)])
    c = tinta(dots)

    def fn(p, n):
        for a in arms:
            q = math.radians(a)
            u, v = (p.x - x) * math.cos(q) + (p.z - z) * math.sin(q), -(p.x - x) * math.sin(q) + (p.z - z) * math.cos(q)
            if u > r * 0.42 and math.hypot((u / 0.36) % 1 - 0.5, v / 0.36) < 0.3:
                return c
        return None
    return bestia([((x, -0.05, z), (0.86, 0.6, 0.82))], tubes, color, [(x + u, z + v, q) for u, v, q in eyes], bocca(mouth, x, z - 0.28, 1.6), pattern=pattern or (fn if not any(bends) else spots(c, 2.4)), **kw)


def vongola(color="rosa", soft="perla", mouth="riso", open_=0.85, gape=62, r=1.7, right=None, left=None, more=(), pearl=False, eyes=((-0.42, 1.55, 0.36), (0.42, 1.55, 0.36)), legs=True, inside="magenta", body=1.0, **kw):
    """Una vongola spalancata: il guscio di dietro, quello di sotto, e lei in mezzo."""
    z = 0.55 if legs else 0.0
    with posed((0, 0.35, z + 0.35), (gape - 80, 0, 0)):
        fan((0, 0.12, 0), 90, r * 1.45, 168, color, n=9, dip=0.07, bulge=-0.32, wave=0.035, oval=0.12)
    with posed((0, 0.3, z + 0.35), (-78, 0, 0)):
        fan((0, 0, 0), 90, r * 1.35, 168, color, n=9, dip=0.07, bulge=0.3, wave=0.035, oval=0.12)
    b = body
    parts = [((0, -0.35, z + 0.95 * b), (1.0 * b, 0.8 * b, 0.85 * b)), ((0, -0.5, z + 0.5), (1.2, 0.9, 0.32))]
    tubes = []
    if legs:
        for s in (-1, 1):
            parts.append(((s * 0.5, -0.6, 0.16), (0.32, 0.46, 0.16)))
            tubes.append([(s * 0.5, -0.45, 0.2, 0.17), (s * 0.45, -0.4, 0.75, 0.2)])
    return bestia(parts, tubes, soft, [(x, z + v * b - 0.35, q) for x, v, q in eyes], bocca(mouth, 0, z + 0.75 * b, 1.7), mani(right, left, more, 0.85, z + 0.8, -0.5, 0.95), open_=open_, **kw)


def gambero(color="arancio", fins="corallo", mouth="riso", right=None, left=None, more=(), h=0.0, bend=0.5, whisk=1.0, pattern=None, claw=1.0, **kw):
    """Un gambero in piedi, a fasce, coi baffoni e la coda a ventaglio."""
    b = bend
    body = [(0, -0.1, 3.35 + h, 0.74), (b * 0.2, 0, 2.5 + h, 0.86), (b * 0.5, 0.05, 1.6 + h * 0.6, 0.72), (b * 0.4, 0, 0.9, 0.5), (0, -0.1, 0.45, 0.32)]
    tubes = [body, [(0, -0.3, 3.9 + h, 0.3), (0, -0.9, 4.4 + h, 0.05)]]
    for i in range(4):
        for s in (-1, 1):
            z = 2.1 + h * 0.8 - i * 0.42
            tubes.append([(b * 0.45 + s * 0.45, -0.4, z, 0.13), (b * 0.45 + s * 1.0, -0.65, z - 0.12, 0.09), (b * 0.45 + s * 1.12, -0.7, z - 0.5, 0.04)])
    for a in (200, 236, 304, 340):
        fan((0, -0.15, 0.5), a, 0.95, 40, fins, n=2)
    for s in (-1, 1):
        tube("antenna", [(s * 0.25, -0.55, 4.0 + h, 0.06), (s * 0.9 * whisk, -0.7, 4.9 + h, 0.05), (s * 1.7 * whisk, -0.6, 4.7 + h, 0.04), (s * 2.1 * whisk, -0.6, 3.9 + h, 0.02)], vivo(tinta(fins), 0.3))
    c = tinta(fins)
    out = bestia([((0, -0.15, 3.45 + h), (0.8, 0.75, 0.72))], tubes, color, [(-0.4, 3.75 + h, 0.33), (0.4, 3.75 + h, 0.33)], bocca(mouth, 0, 3.2 + h, 1.5), mani(right, left, more, 0.7, 2.65 + h, -0.3, claw), fins, pattern=pattern or (lambda p, n: c if p.z < 2.75 + h and abs((p.z / 0.42) % 1 - 0.5) > 0.36 else None), **kw)
    return out


def paguro(color="corallo", shell="viola", mouth="riso", right=(1.55, -1.3, 1.9, "chela", 70), left=(-1.55, -1.3, 1.9, "chela", 110), more=(), house=None, claw=1.0, size=1.0, eye=0.36, stalk=1.0, **kw):
    """Un paguro: quello che ha addosso è casa sua. `house` False: il guscio lo mette la scena."""
    if house is None:
        c = tinta(shell)
        for i in range(9):
            q = i / 8
            a = i * 0.95
            ball("guscio", (0.35 + math.sin(a) * 0.55 * (1 - q) + q * 1.1, 0.8, 1.75 + q * 1.75 - math.cos(a) * 0.3 * (1 - q)), 1.25 * (1 - q * 0.85) * size, vivo(c if i % 2 else monsters.COLORS.get(shell, (c, c))[1] if shell in monsters.COLORS else c, 0.5))
    tubes = []
    for s in (-1, 1):
        tubes.append([(s * 0.3, -0.5, 1.5, 0.15), (s * 0.4, -0.75, 1.75 + stalk * 0.8, 0.13)])
        for i in range(2):
            tubes.append([(s * 0.5, -0.4 - i * 0.2, 0.9, 0.2), (s * (1.25 + i * 0.1), -0.5 - i * 0.4, 0.95 - i * 0.15, 0.16), (s * (1.5 - i * 0.2), -0.6 - i * 0.6, 0.04, 0.06)])
    return bestia([((0, -0.35, 1.05), (0.95, 0.85, 0.72))], tubes, color, [(s * 0.42, -0.88, 1.95 + stalk * 0.8, eye, kw.get("open_", 0.85) if kw.get("open_") != "dorme" else 0.12) for s in (-1, 1)], bocca(mouth, 0, 0.98, 1.7), mani(right, left, more, 0.75, 1.15, -0.6, claw), **kw)


def riccio(color="viola", tips="magenta", z=1.6, r=1.15, mouth="riso", right=None, left=None, more=(), long=0.95, eyes=((-0.42, 0.22, 0.34), (0.42, 0.22, 0.34)), feet=True, n=110, seed=0, **kw):
    """Un riccio di mare."""
    parts = [((0, 0, z), (r, r * 0.9, r * 0.92))]
    tubes = []
    if feet:
        for s in (-1, 1):
            parts.append(((s * 0.45, -0.35, 0.16), (0.32, 0.42, 0.16)))
            tubes.append([(s * 0.45, -0.2, 0.2, 0.16), (s * 0.4, 0, z - r * 0.7, 0.17)])
    out = bestia(parts, tubes, color, [(x * r, z + v * r, q * r) for x, v, q in eyes], bocca(mouth, 0, z - r * 0.36, 1.45 * r), mani(right, left, more, r * 0.85, z - 0.1, s=0.95), **kw)
    a_, b_ = vivo(tinta(color), 0.3), vivo(tinta(tips), 0.3)
    rng = random.Random(seed)
    for i in range(n):
        q = 1 - 2 * (i + 0.5) / n
        a = i * 2.39996
        d = V((math.cos(a) * math.sqrt(1 - q * q), math.sin(a) * math.sqrt(1 - q * q), q))
        if d.y > 0.5 or q < -0.75 or (d.y < -0.3 and abs(d.x) < 0.82 and -0.75 < d.z < 0.68):
            continue
        p = V((d.x * r, d.y * r * 0.9, z + d.z * r * 0.92))
        e = p + d * long * rng.uniform(0.75, 1.1)
        tube("spina", [(*(p - d * 0.06), 0.075), (*p.lerp(e, 0.6), 0.045)], a_, per=1, seg=6)
        tube("spina", [(*p.lerp(e, 0.6), 0.045), (*e, 0.008)], b_, per=1, seg=6)
    return out


def blob(color="rosa", mouth="muso", right=None, left=None, more=(), nose=True, w=1.0, h=1.0, fins="corallo", eyes=((-0.62, 2.35, 0.3), (0.62, 2.35, 0.3)), pattern=None, sag=1.0, **kw):
    """Il pesce blob: mezzo sciolto, col nasone che cola."""
    parts = [((0, 0, 1.9 * h), (1.2 * w, 1.05, 1.25 * h)), ((0, -0.1, 0.75 * h), (1.65 * w * sag, 1.25, 0.72 * h)), ((-0.8 * w * sag, -0.3, 0.3), (0.95, 0.85, 0.3)), ((0.9 * w * sag, -0.2, 0.3), (0.9, 0.95, 0.3))]
    out = bestia(parts, [], color, [(x * w, z * h, r) for x, z, r in eyes], bocca(mouth, 0, 1.12 * h, 2.6 * w), mani(right, left, more, 1.1 * w, 1.3 * h), fins, pattern=pattern, **kw)
    if nose:
        o = tube("naso", [(0, -0.75, 2.45 * h, 0.2), (0, -1.15, 2.1 * h, 0.33), (0.03, -1.3, 1.65 * h, 0.4)], k.toon("naso", shine=0.5, line=tinta(color)))
        a, b = (rgb(c) for c in monsters.COLORS[color])
        k.paint(o.data, lambda p, n: mix(b, a, step(-0.9, 0.3, n.z)))
    return out


def pesciolino(at, size=1.0, color=CIANO, way=0, eye=True, sad=False, turn=1):
    """Un pesciolino di profilo, per i branchi: turn 1 guarda a destra."""
    t = empty(at, (0, -way * turn, 0 if turn > 0 else 180), size)
    m = vivo(tinta(color), 0.4)
    ball("pesciolino", (0, 0, 0), (0.42, 0.18, 0.25), m).parent = t
    for s in (-1, 1):
        tube("codina", [(-0.34, 0, 0, 0.1), (-0.66, 0, s * 0.2, 0.05)], m, per=2, seg=8, squash=0.6).parent = t
    y = -0.15 * turn
    if eye:
        ball("occhio", (0.2, y, 0.06), 0.09, luce("ffffff")).parent = t
        ball("pupilla", (0.23, y - 0.07 * turn, 0.06), 0.045, flat(INK)).parent = t


# ---------------------------------------------------------------- le luci

def tinte(name, faces, colors, line="6a4ad0"):
    """Facce tutte in una mesh, ognuna accesa del suo colore."""
    bm = bmesh.new()
    for f in faces:
        bm.faces.new([bm.verts.new(p) for p in f])
    m = bpy.data.meshes.new(name)
    bm.to_mesh(m)
    bm.free()
    a = m.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
    data = []
    for f, c in zip(m.polygons, colors):
        data += [*rgb(c), 1.0] * f.loop_total
    a.data.foreach_set("color", data)
    return k.link(name, m, k.toon(name, glow=1, line=line))


SPECCHI = ("2a2f80", "4a3aa8", "8a3aa0", "2f6aa8", "b8e8ff", "ffd0f4", "6a5ad0", "1f2560")


def specchi(at, r=0.8, seed=1, colors=SPECCHI, cord=True, parent=None, rot=(0, 0, 0)):
    """La palla da discoteca: una sfera di specchietti."""
    rng = random.Random(seed)
    ball("anima", (0, 0, 0), r * 0.97, flat("1a1450")).parent = (t := empty(at, rot))
    faces, tones = [], []
    n, rows = 22, 11
    for j in range(rows):
        for i in range(n):
            q = [math.pi * (j + e) / rows for e in (0.05, 0.95)]
            a = [math.tau * (i + e) / n for e in (0.05, 0.95)]
            faces.append([(math.sin(u) * math.cos(v) * r, math.sin(u) * math.sin(v) * r, math.cos(u) * r) for u, v in ((q[0], a[0]), (q[1], a[0]), (q[1], a[1]), (q[0], a[1]))])
            tones.append(rng.choice(colors))
    o = tinte("specchi", faces, tones, "9ad8ff")
    o.parent = t
    lathe("gancio", [(0, r * 0.96), (r * 0.18, r * 0.96), (r * 0.18, r * 1.12), (0, r * 1.12)], vivo("b0b8e0", 0.6), parent=t)
    if cord:
        tube("filo", [(0, 0, r, 0.03), (0, 0, r + 12, 0.03)], vivo("8a80d0"), per=2, seg=6).parent = t
    t.parent = parent
    return t


def fascio(top, bottom, w0=0.1, w1=1.2, color="1c2a6a", y=5.2):
    """Un raggio di luce sul fondo, da (x, z) a (x, z)."""
    (a, b), (c, d) = top, bottom
    n = V((-(d - b), 0, c - a)).normalized()
    p = [V((a, y, b)) - n * w0, V((a, y, b)) + n * w0, V((c, y, d)) + n * w1, V((c, y, d)) - n * w1]
    return tinte("fascio", [p], [color], color)


def neon(points, color=MAGENTA, r=0.05, parent=None, closed=False, per=6):
    """Un tubo al neon che passa per i punti (x, y, z)."""
    pts = [(*p, r) for p in points]
    if closed:
        pts.append(pts[0])
    o = tube("neon", pts, luce(color), per=per, seg=8)
    o.parent = parent
    return o


def cerchio(at, r, color=CIANO, thick=0.05, arc=(0, 360), parent=None, oval=1.0):
    x, y, z = at
    a, b = (math.radians(q) for q in arc)
    return neon([(x + math.cos(a + (b - a) * i / 28) * r, y, z + math.sin(a + (b - a) * i / 28) * r * oval) for i in range(29)], color, thick, parent, per=2)


def bollone(at, r=2.3, color=CIANO, thick=0.06, shine=True):
    """Una bolla grande quanto chi ci sta dentro: solo il bordo e i riflessi."""
    x, y, z = at
    cerchio(at, r, color, thick)
    if shine:
        cerchio((x, y, z), r * 0.86, "d8f6ff", thick * 1.1, (118, 158))
        cerchio((x, y, z), r * 0.86, "d8f6ff", thick * 1.1, (104, 111))
        cerchio((x, y, z), r * 0.88, MAGENTA, thick * 0.8, (-55, -15))


def bolle(spots_, color="1c4a90", ring="7fe0ff"):
    """Bollicine col riflesso."""
    for x, y, z, r in spots_:
        ball("bolla", (x, y, z), r, k._flat.setdefault(("bolla", color, ring), k.toon("bolla", color, line=ring, shine=0.4)))
        ball("riflesso", (x - r * 0.32, y - r * 0.8, z + r * 0.35), r * 0.17, luce("e8fbff"))


def bollicine(seed=1, n=16, x=(-3, 3), y=(1.5, 4.5), z=(0.5, 9), r=(0.06, 0.2)):
    rng = random.Random(seed)
    bolle([(rng.uniform(*x), rng.uniform(*y), rng.uniform(*z), rng.uniform(*r)) for _ in range(n)])


def note(spots_, color=GIALLO):
    for x, y, z, r, s in spots_:
        t = empty((x, y, z), (0, r, 0), s)
        m = luce(color)
        for q in (0, 0.42):
            ball("nota", (q, 0, 0), (0.17, 0.08, 0.13), m).parent = t
            tube("gambo", [(q + 0.14, 0, 0, 0.035), (q + 0.14, 0, 0.62, 0.035)], m, per=2, seg=6).parent = t
        box("barra", (0.48, 0.07, 0.14), m, (0.35, 0, 0.62), parent=t, bevel=0.01)


def cuori(spots_, color=MAGENTA):
    for x, y, z, s in spots_:
        t = empty((x, y, z), (0, 0, 0), s)
        neon([(0, 0, -0.42), (-0.42, 0, 0.02), (-0.36, 0, 0.34), (-0.12, 0, 0.36), (0, 0, 0.16), (0.12, 0, 0.36), (0.36, 0, 0.34), (0.42, 0, 0.02), (0, 0, -0.42)], color, 0.05, t, per=5)


def gocce(spots_, size=1.0, color="7fdcff"):
    for x, y, z in spots_:
        tube("goccia", [(x, y, z + 0.3 * size, 0.01), (x, y, z + 0.1 * size, 0.08 * size), (x, y, z, 0.12 * size)], luce(color), per=4, seg=10)


def righe(rows, color="bff4ff", y=-1.6, r=0.045):
    """Le linee del movimento: (x, z, x, z)."""
    for a, b, c, d in rows:
        tube("riga", [(a, y, b, r), (c, y, d, r)], luce(color), per=2, seg=6)


def archi(at, r, arcs, color="bff4ff", thick=0.05):
    """Gli archi di chi gira o dondola: (da, a) in gradi."""
    for a in arcs:
        cerchio(at, r, color, thick, a)


# ---------------------------------------------------------------- gli oggetti

def cassa(at, h=2.6, w=1.5, color="3a2f8a", ring=MAGENTA, rot=(0, 0, 0)):
    """Una cassa acustica con due coni."""
    t = empty(at, rot)
    box("cassa", (w, 1.0, h), flat(color), (0, 0, h / 2), parent=t, bevel=0.06)
    for z, r in ((h * 0.32, w * 0.36), (h * 0.76, w * 0.22)):
        lathe("cono", [(0, 0.04), (r * 0.3, 0.1), (r, 0.02), (r, 0.1), (r * 1.1, 0.1), (r * 1.1, 0)], flat("14103a", coat=0.4), (0, -0.5, z), (90, 0, 0), parent=t)
        cerchio((0, -0.62, z), r * 1.05, ring, 0.035, parent=t)
    return t


def disegno(at, color=CIANO, size=1.0, kind="pesce", color2=MAGENTA):
    """Un'insegna al neon: solo figure."""
    t = empty(at, (0, 0, 0), size)
    if kind == "pesce":
        neon([(1.0, 0, 0), (0.6, 0, 0.42), (0, 0, 0.5), (-0.6, 0, 0.12), (-1.1, 0, 0.5), (-1.0, 0, 0), (-1.1, 0, -0.5), (-0.6, 0, -0.12), (0, 0, -0.5), (0.6, 0, -0.42), (1.0, 0, 0)], color, 0.05, t)
        cerchio((0.55, 0, 0.12), 0.09, color2, 0.04, parent=t)
        neon([(0.1, 0, 0.3), (0.22, 0, 0), (0.1, 0, -0.3)], color2, 0.04, t)
    elif kind == "corona":
        neon([(-0.8, 0, -0.4), (-0.9, 0, 0.5), (-0.42, 0, 0.05), (0, 0, 0.7), (0.42, 0, 0.05), (0.9, 0, 0.5), (0.8, 0, -0.4), (-0.8, 0, -0.4)], color, 0.05, t, per=1)
        for x, z in ((-0.9, 0.62), (0, 0.84), (0.9, 0.62)):
            ball("gemma", (x, 0, z), 0.09, luce(color2)).parent = t
    elif kind == "bibita":
        neon([(-0.55, 0, 0.5), (-0.38, 0, -0.85), (0.38, 0, -0.85), (0.55, 0, 0.5), (-0.55, 0, 0.5)], color, 0.05, t, per=1)
        neon([(-0.46, 0, -0.05), (0.46, 0, -0.05)], color, 0.04, t, per=1)
        neon([(0, 0, 0.3), (0.2, 0, 1.05), (0.6, 0, 1.15)], color2, 0.05, t, per=1)
    elif kind == "stella":
        neon([(math.sin(i * math.pi / 5) * (0.9 if i % 2 == 0 else 0.4), 0, math.cos(i * math.pi / 5) * (0.9 if i % 2 == 0 else 0.4)) for i in range(11)], color, 0.05, t, per=1)
    elif kind == "conchiglia":
        neon([(-0.25, 0, -0.6), (-0.95, 0, 0.1), (-0.6, 0, 0.65), (0, 0, 0.85), (0.6, 0, 0.65), (0.95, 0, 0.1), (0.25, 0, -0.6), (-0.25, 0, -0.6)], color, 0.05, t)
        for x in (-0.45, 0, 0.45):
            neon([(x * 0.25, 0, -0.5), (x, 0, 0.55)], color2, 0.04, t)
    elif kind == "onda":
        for q, c in ((0, color), (-0.35, color2)):
            neon([(-1.6 + i * 0.4, 0, q + 0.22 * math.sin(i * math.pi / 2)) for i in range(9)], c, 0.05, t)
    elif kind == "freccia":
        neon([(-0.9, 0, 0), (0.8, 0, 0)], color, 0.06, t)
        neon([(0.35, 0, 0.45), (0.85, 0, 0), (0.35, 0, -0.45)], color, 0.06, t, per=1)
    return t


def cifre(at, text, size=1.0, color=RED, parent=None, off=None, rot=(0, 0, 0)):
    """Cifre a sette segmenti."""
    on = {"0": "abcdef", "1": "bc", "2": "abged", "3": "abgcd", "4": "fgbc", "5": "afgcd", "6": "afgedc", "7": "abc", "8": "abcdefg", "9": "abcdfg", "-": "g"}
    seg = {"a": (0, 0.42, 0), "g": (0, 0, 0), "d": (0, -0.42, 0), "b": (0.22, 0.21, 1), "c": (0.22, -0.21, 1), "f": (-0.22, 0.21, 1), "e": (-0.22, -0.21, 1)}
    t = empty(at, rot, size)
    t.parent = parent
    for i, c in enumerate(text):
        x0 = (i - (len(text) - 1) / 2) * 0.72
        for s, (x, z, up) in seg.items():
            if s in on.get(c, ""):
                box("cifra", (0.13, 0.08, 0.4) if up else (0.42, 0.08, 0.13), luce(color) if not off else vivo(color), (x0 + x, 0, z), parent=t, bevel=0.02)
    return t


def orologio(at, r=0.9, hour=3, minute=0, color=MAGENTA, hands=GIALLO):
    x, y, z = at
    lathe("quadrante", [(0, 0), (r, 0), (r, 0.12), (0, 0.12)], flat("1c1658"), (x, y + 0.14, z), (90, 0, 0))
    cerchio((x, y, z), r, color, 0.06)
    for i in range(12):
        a = i * math.tau / 12
        ball("tacca", (x + math.sin(a) * r * 0.8, y, z + math.cos(a) * r * 0.8), 0.05 if i % 3 else 0.085, luce("d8f0ff"))
    for a, l in ((hour * 30 + minute / 2, 0.45), (minute * 6, 0.66)):
        q = math.radians(a)
        neon([(x, y - 0.05, z), (x + math.sin(q) * l * r, y - 0.05, z + math.cos(q) * l * r)], hands, 0.055)


def bibita(at, color=MAGENTA, size=1.0, rot=(0, 0, 0), kind="alta", ombrellino=True, straw=True):
    """Una bibita con l'ombrellino."""
    t = empty(at, rot, size)
    glass, soda = vivo("9adcff", 0.8, keep=0.6), luce(color)
    if kind == "coppa":
        lathe("coppa", [(0, 0), (0.3, 0), (0.3, 0.05), (0.05, 0.1), (0.05, 0.42), (0.42, 0.62), (0.46, 0.9), (0.4, 0.9), (0, 0.62)], glass, parent=t, seg=28)
        lathe("bibita", [(0, 0.6), (0.38, 0.66), (0.42, 0.86), (0, 0.88)], soda, parent=t, seg=28)
    else:
        lathe("bicchiere", [(0, 0), (0.24, 0), (0.3, 0.12), (0, 0.12)], glass, parent=t, seg=28)
        lathe("bibita", [(0, 0.12), (0.27, 0.12), (0.34, 0.78), (0, 0.78)], soda, parent=t, seg=28)
        lathe("orlo", [(0.33, 0.76), (0.36, 0.76), (0.37, 0.9), (0.33, 0.9), (0.33, 0.76)], glass, parent=t, seg=28)
    if straw:
        tube("cannuccia", [(-0.05, -0.05, 0.7, 0.035), (-0.18, -0.08, 1.2, 0.035), (-0.38, -0.1, 1.32, 0.035)], vivo(WHITE), seg=8).parent = t
    if ombrellino:
        tube("stecchino", [(0.1, -0.1, 0.7, 0.02), (0.32, -0.16, 1.32, 0.02)], vivo(GOLD), per=2, seg=6).parent = t
        lathe("ombrellino", [(0, 0.2), (0.2, 0.14), (0.38, 0), (0.33, 0), (0, 0.12)], vivo(GIALLO if color != GIALLO else PINK, 0.3), (0.3, -0.16, 1.2), (0, 18, 0), seg=10, parent=t)
    return t


def vinile(at, r=0.7, rot=(0, 0, 0), color=MAGENTA, parent=None):
    """Un disco, piatto nel piano xz."""
    t = empty(at, rot, r)
    t.parent = parent
    lathe("vinile", [(0, 0), (1, 0), (1, 0.07), (0, 0.07)], vivo("2a2250", 0.7), rot=(90, 0, 0), parent=t)
    for q in (0.55, 0.75, 0.92):
        cerchio((0, -0.08, 0), q, "6a5ad0", 0.018, parent=t)
    lathe("etichetta", [(0, 0), (0.34, 0), (0.34, 0.1), (0, 0.1)], luce(color), rot=(90, 0, 0), parent=t)
    ball("foro", (0, -0.1, 0), 0.06, flat(INK)).parent = t
    return t


def console(at=(0, -1.7, 0), w=4.2, h=1.35, color="4a3ab0", spin=True, sign="onda"):
    """Il banco del DJ, visto da davanti."""
    x, y, z = at
    t = empty(at)
    box("banco", (w, 1.1, h), flat(color), (0, 0, h / 2), parent=t, bevel=0.08)
    for s in (-1, 1):
        neon([(s * (w / 2 - 0.1), -0.58, 0.12), (s * (w / 2 - 0.1), -0.58, h - 0.12)], CIANO, 0.05, t)
    neon([(-w / 2 + 0.1, -0.58, h - 0.1), (w / 2 - 0.1, -0.58, h - 0.1)], CIANO, 0.05, t)
    if sign:
        disegno((0, -0.6, h * 0.45), MAGENTA, 0.62, sign, GIALLO).parent = t
    for s in (-1, 1):
        lathe("piatto", [(0, 0), (0.72, 0), (0.72, 0.1), (0, 0.1)], vivo("8a88d8", 0.5), (s * w * 0.29, -0.05, h), parent=t)
        lathe("disco", [(0, 0.1), (0.64, 0.1), (0.64, 0.16), (0, 0.16)], vivo("2a2250", 0.8), (s * w * 0.29, -0.05, h), parent=t)
        lathe("etichetta", [(0, 0.16), (0.24, 0.16), (0.24, 0.2), (0, 0.2)], luce(MAGENTA if s > 0 else GIALLO), (s * w * 0.29, -0.05, h), parent=t)
    for i in range(3):
        box("cursore", (0.1, 0.16, 0.14), vivo(WHITE), ((i - 1) * 0.24, -0.2 + 0.12 * (i % 2), h + 0.06), parent=t, bevel=0.02)
    return t


def cuffie(at, s=1.0, color="8a78ff", pad=MAGENTA, wide=1.1, drop=0.95):
    """Le cuffie da DJ: `at` è la cima della testa."""
    x, y, z = at
    w, d = wide * s, drop * s
    tube("archetto", [(x - w, y, z - d, 0.1 * s), (x - w * 0.8, y, z - 0.25 * s, 0.11 * s), (x, y, z + 0.12 * s, 0.13 * s), (x + w * 0.8, y, z - 0.25 * s, 0.11 * s), (x + w, y, z - d, 0.1 * s)], vivo(color, 0.6))
    for q in (-1, 1):
        ball("cuffia", (x + q * w, y, z - d), (0.24 * s, 0.4 * s, 0.42 * s), vivo(pad, 0.6))


def microfono(at, rot=(0, 0, 0), size=1.0, stand=0):
    """Il microfono: la testa sta in `at`, il manico va in giù."""
    t = empty(at, rot, size)
    ball("griglia", (0, 0, 0), (0.24, 0.24, 0.27), vivo("c8d0f0", 0.9)).parent = t
    lathe("anello", [(0, -0.27), (0.2, -0.27), (0.22, -0.18), (0, -0.18)], luce(MAGENTA), parent=t)
    lathe("manico", [(0, -1.0), (0.1, -1.0), (0.17, -0.27), (0, -0.27)], vivo("5a4ab8", 0.6), parent=t)
    if stand:
        tube("asta", [(0, 0.02, -1.0, 0.055), (0, 0.02, -stand / size, 0.055)], vivo("b8bce8", 0.6), per=2, seg=8).parent = t
        lathe("base", [(0, 0), (0.55, 0), (0.5, 0.1), (0, 0.14)], vivo("b8bce8", 0.6), (0, 0, -stand / size), parent=t)
    return t


def occhiali(at, size=1.0, rot=(0, 0, 0), color=GIALLO, lens="1a1240", gap=0.44, r=0.4):
    """Occhiali da sole con la montatura al neon."""
    t = empty(at, rot, size)
    for x in (-gap, gap):
        lathe("lente", [(0, 0), (r, 0), (r * 0.9, 0.08), (0, 0.1)], vivo(lens, 0.9), (x, 0, 0), (90, 0, 0), parent=t)
        cerchio((x, -0.06, 0), r, color, 0.045, parent=t)
        tube("lampo", [(x - r * 0.4, -0.14, r * 0.1, 0.03), (x - r * 0.05, -0.14, r * 0.5, 0.03)], luce("ffffff"), per=2, seg=6).parent = t
    neon([(-gap + r, -0.06, 0.06), (0, -0.08, 0.12), (gap - r, -0.06, 0.06)], color, 0.045, t)
    return t


def cilindro(at, size=1.0, rot=(0, 0, 0), color="6a4ad8", band=MAGENTA):
    t = empty(at, rot, size)
    lathe("cilindro", [(0, -0.06), (0.95, -0.06), (0.95, 0.06), (0.6, 0.1), (0.66, 1.05), (0, 1.07)], vivo(color, 0.5), parent=t)
    lathe("nastro", [(0.6, 0.12), (0.67, 0.12), (0.68, 0.34), (0.6, 0.34)], luce(band), parent=t)
    return t


def papillon(at, size=1.0, color=RED, rot=(0, 0, 0)):
    t = empty(at, rot, size)
    for s in (-1, 1):
        tube("fiocco", [(0, 0, 0, 0.08), (s * 0.24, 0, 0, 0.2), (s * 0.42, 0, 0, 0.24)], vivo(color, 0.4)).parent = t
    ball("nodo", (0, -0.08, 0), 0.13, vivo(color, 0.6)).parent = t


def cordone(posts, color=RED, h=1.9):
    """I paletti d'oro col cordone: posts (x, y)."""
    for x, y in posts:
        lathe("paletto", [(0, 0), (0.36, 0), (0.32, 0.12), (0.07, 0.2), (0.07, h), (0.14, h + 0.02), (0.14, h + 0.12), (0, h + 0.14)], vivo(GOLD, 0.8), (x, y, 0), seg=24)
        ball("pomo", (x, y, h + 0.26), 0.17, vivo(GOLD, 0.9))
    for (a, b), (c, d) in zip(posts, posts[1:]):
        tube("cordone", [(a, b, h - 0.08, 0.09), ((a * 3 + c) / 4, (b * 3 + d) / 4, h - 0.52, 0.09), ((a + c) / 2, (b + d) / 2, h - 0.68, 0.09), ((a + c * 3) / 4, (b + d * 3) / 4, h - 0.52, 0.09), (c, d, h - 0.08, 0.09)], vivo(color, 0.4))


def cartellino(at, text="7", rot=(0, 0, 0), size=1.0, color=GIALLO, parent=None):
    """Il numerino del guardaroba."""
    t = empty(at, rot, size)
    t.parent = parent
    box("cartellino", (0.55 + 0.42 * len(text), 0.08, 0.95), vivo(color, 0.3), parent=t, bevel=0.1)
    cifre((0.05, -0.07, -0.05), text, 0.75, "3a1a6a", t, off=True)


def lisca(at, size=1.0, rot=(0, 0, 0), color="e8f4ff", head=True, glow=1, bend=0.0, parent=None):
    """Una lisca di pesce, con la testa verso +x."""
    t = empty(at, rot, size)
    t.parent = parent
    m = luce(color) if glow else vivo(color)
    arc = lambda x: bend * (x * x - 0.5)  # noqa: E731
    tube("spina", [(x, 0, arc(x), 0.05) for x in (-1.0, -0.5, 0, 0.5, 0.75)], m, per=4, seg=8).parent = t
    for i in range(5):
        x = -0.62 + i * 0.28
        h = 0.2 + 0.07 * i
        for s in (-1, 1):
            tube("costa", [(x, 0, arc(x), 0.045), (x - 0.12, 0, arc(x) + s * h, 0.03)], m, per=2, seg=6).parent = t
    for s in (-1, 1):
        tube("coda", [(-1.0, 0, arc(1), 0.05), (-1.35, 0, arc(1) + s * 0.34, 0.045)], m, per=2, seg=6).parent = t
    if head:
        neon([(0.75, 0, 0.4), (1.2, 0, 0.22), (1.42, 0, 0), (1.2, 0, -0.18), (0.75, 0, -0.4), (0.75, 0, 0.4)], color, 0.05, t, per=3)
        cerchio((1.0, 0, 0.1), 0.09, color, 0.035, parent=t)
    return t


def paperella(at, size=1.0, rot=(0, 0, 0), color=GIALLO):
    t = empty(at, rot, size)
    m = vivo(color, 0.6)
    ball("paperella", (0, 0, 0.12), (0.5, 0.36, 0.3), m).parent = t
    ball("testa", (0.26, 0, 0.55), 0.27, m).parent = t
    tube("coda", [(-0.38, 0, 0.2, 0.16), (-0.62, 0, 0.42, 0.05)], m, per=3).parent = t
    ball("becco", (0.52, 0, 0.5), (0.16, 0.12, 0.06), vivo("ff8a3a")).parent = t
    for s in (-1, 1):
        ball("occhio", (0.36, s * 0.21, 0.62), 0.05, flat(INK)).parent = t


def spazzolone(at, rot, size=1.0, color=CIANO):
    t = empty(at, rot, size)
    tube("manico", [(0, 0, 0.5, 0.06), (0, 0, 3.6, 0.06)], vivo(GOLD, 0.3), per=2, seg=8).parent = t
    box("testa", (0.7, 0.24, 0.2), vivo(MAGENTA, 0.4), (0, 0, 0.5), parent=t, bevel=0.05)
    for i in range(9):
        x = (i - 4) * 0.09
        tube("filo", [(x, 0, 0.45, 0.07), (x * 1.8, -0.05, 0.16, 0.08), (x * 2.3, -0.05, 0.0, 0.05)], vivo(color, 0.2), per=3, seg=8).parent = t


def scivoloso(at, rot=(0, 0, 0), size=1.0):
    """Il cavalletto giallo del pavimento bagnato: solo la figura."""
    t = empty(at, rot, size)
    o = lathe("cavalletto", [(0, 0), (0.95, 0), (0.42, 1.75), (0, 1.75)], vivo(GIALLO, 0.4), seg=4, parent=t)
    o.rotation_euler[2] = math.radians(45)
    o.scale.y = 1
    m = flat(INK)
    ball("testa", (0.06, -0.42, 1.2), (0.11, 0.05, 0.11), m).parent = t
    for a, b, c, d in ((0.0, 1.05, -0.14, 0.7), (-0.14, 0.7, 0.2, 0.58), (-0.14, 0.7, 0.05, 0.38), (0.0, 0.98, 0.26, 0.98), (0.0, 0.98, -0.24, 1.08)):
        tube("omino", [(a, -0.72 + b * 0.24, b, 0.045), (c, -0.72 + d * 0.24, d, 0.04)], m, per=2, seg=6).parent = t


def divano(at, w=4.2, color="b02a8a", rot=(0, 0, 0), h=1.0, keep=0.62, back=2.0):
    """Il divanetto a conchiglia del privé: la seduta è alta `h`."""
    t = empty(at, rot)
    m = vivo(color, 0.35, keep=keep)
    n = 7
    for i in range(n):
        a = math.radians(180 * (i + 0.5) / n)
        x, z = math.cos(a) * w * 0.46, h + math.sin(a) * back
        tube("spicchio", [(x * 0.25, 0.75, h - 0.2, 0.32), (x * 0.7, 0.75, h + (z - h) * 0.6, 0.42), (x, 0.7, z, 0.38)], m).parent = t
    set_par.block("seduta", (0, 0, h * 0.55), (w / 2, 0.95, h * 0.45), m, n=5).parent = t
    for s in (-1, 1):
        tube("bracciolo", [(s * w * 0.5, 0.6, h * 0.5, 0.35), (s * w * 0.52, 0.2, h * 1.35, 0.32), (s * w * 0.5, -0.8, h * 1.25, 0.34)], m).parent = t
    return t


def tavolino(at, r=0.8, h=0.9, color=CIANO):
    x, y, z = at
    lathe("tavolino", [(0, 0), (0.45, 0), (0.4, 0.08), (0.08, 0.14), (0.08, h - 0.1), (r, h - 0.1), (r, h), (0, h)], vivo("6a5ad8", 0.6, keep=0.5), at)
    lathe("bordo", [(r, h - 0.09), (r + 0.05, h - 0.09), (r + 0.05, h - 0.01), (r, h - 0.01), (r, h - 0.09)], luce(color), at)


def sgabello(at, h=1.5, color=MAGENTA, size=1.0):
    t = empty(at, (0, 0, 0), size)
    lathe("sgabello", [(0, 0), (0.55, 0), (0.5, 0.1), (0.09, 0.18), (0.09, h - 0.2), (0.2, h - 0.12), (0, h - 0.12)], vivo("b8bce8", 0.8), parent=t)
    lathe("cuscino", [(0, h - 0.14), (0.62, h - 0.14), (0.7, h - 0.02), (0.62, h + 0.1), (0, h + 0.12)], vivo(color, 0.5), parent=t)
    lathe("anello", [(0.4, h * 0.4), (0.46, h * 0.4), (0.46, h * 0.44), (0.4, h * 0.44), (0.4, h * 0.4)], vivo("b8bce8", 0.8), parent=t)


def bancone(at=(0, -1.6, 0), w=6.4, h=1.5, color="5a3ab0", rim=CIANO, d=1.1):
    """Il bancone del bar."""
    x, y, z = at
    box("bancone", (w, d, h - 0.15), flat(color), (x, y, z + (h - 0.15) / 2), bevel=0.06)
    box("piano", (w + 0.3, d + 0.35, 0.2), vivo("8a5ae0", 0.6, keep=0.5), (x, y, z + h - 0.1), bevel=0.08)
    neon([(x - w / 2 - 0.1, y - d / 2 - 0.2, z + h - 0.1), (x + w / 2 + 0.1, y - d / 2 - 0.2, z + h - 0.1)], rim, 0.05)
    for i in range(int(w / 0.8)):
        q = x - w / 2 + 0.4 + i * 0.8
        box("doga", (0.62, 0.08, h - 0.55), flat("7a4ac8"), (q, y - d / 2, z + (h - 0.3) / 2), bevel=0.04)


def gruccia(at, size=1.0, rot=(0, 0, 0), color="d8e0ff"):
    t = empty(at, rot, size)
    neon([(-0.8, 0, -0.45), (0, 0, 0), (0.8, 0, -0.45), (-0.8, 0, -0.45)], color, 0.045, t, per=1)
    neon([(0, 0, 0), (0, 0, 0.22), (0.14, 0, 0.36), (0, 0, 0.5), (-0.13, 0, 0.42)], color, 0.04, t)
    return t


def coppa(at, size=1.0, rot=(0, 0, 0)):
    """Il trofeo della gara di ballo."""
    t = empty(at, rot, size)
    gold = vivo(GOLD, 0.9)
    lathe("coppa", [(0, 0), (0.42, 0), (0.42, 0.2), (0.12, 0.3), (0.1, 0.6), (0.5, 0.85), (0.62, 1.5), (0.55, 1.5), (0, 0.95)], gold, parent=t)
    for s in (-1, 1):
        tube("manico", [(s * 0.55, 0, 1.35, 0.06), (s * 0.95, 0, 1.3, 0.06), (s * 0.85, 0, 0.9, 0.06), (s * 0.45, 0, 0.85, 0.06)], gold, seg=8).parent = t
    return t


def sparabolle(at, size=1.0, rot=(0, 0, 0), color=ACQUA):
    """La macchina delle bolle."""
    t = empty(at, rot, size)
    box("macchina", (1.3, 1.0, 0.95), vivo(color, 0.5, keep=0.45), (0, 0, 0.55), parent=t, bevel=0.14)
    lathe("bocca", [(0, 0), (0.3, 0), (0.5, 0.5), (0.4, 0.5), (0, 0.1)], vivo(MAGENTA, 0.5), (0, -0.1, 0.95), (12, 0, 0), parent=t)
    for x in (-0.35, 0, 0.35):
        ball("tasto", (x, -0.52, 0.5), 0.1, luce((RED, GIALLO, CIANO)[int(x * 3 + 1.1)])).parent = t


def salvagente(at, r=1.2, rot=(0, 0, 0), a=RED, b=WHITE, thick=0.3, parent=None):
    t = empty(at, rot)
    t.parent = parent
    for i in range(8):
        tube("salvagente", [(math.cos(q) * r, 0, math.sin(q) * r, thick) for q in (math.tau * (i + e / 4) / 8 for e in range(5))], vivo((a, b)[i % 2], 0.4), per=3, seg=14).parent = t
    return t


def alga(at, h=3.0, color="2f9a6a", seed=1, wide=0.22):
    rng = random.Random(seed)
    x, y, z = at
    q = rng.uniform(0, 6)
    tube("alga", [(x + math.sin(i * 1.3 + q) * 0.24, y, z + h * i / 5, wide * (1 - (i / 5) ** 2 * 0.85)) for i in range(6)], flat(color), per=5, seg=10)


def corallo(at, size=1.0, color="e0509a", seed=1):
    """Un corallo a rami."""
    rng = random.Random(seed)
    t = empty(at, (0, 0, 0), size)
    m = flat(color)

    def ramo(p, a, r, n):
        q = p + V((math.sin(a), 0, math.cos(a))) * (0.45 + 0.2 * n) * rng.uniform(0.8, 1.15)
        tube("ramo", [(*p, r), (*q, r * 0.8)], m, per=2, seg=8).parent = t
        if n:
            for s in (-1, 1):
                ramo(q, a + s * rng.uniform(0.3, 0.6), r * 0.78, n - 1)
    ramo(V((0, 0, 0)), 0, 0.2, 3)


# ---------------------------------------------------------------- i luoghi

TONI = {  # parete, zoccolo, mattonelle della pista
    "viola": ("332a8c", "5a3ad0", ("1c1258", "3a1478", "14306e", "5e1a6e", "123f6a")),
    "blu": ("1f3488", "2a6ad0", ("0f2058", "14407a", "105a78", "2a1c6a", "0c2c5a")),
    "magenta": ("5a1f78", "b03ac0", ("3a1058", "6a1668", "2a1a70", "86205a", "1c1450")),
    "acqua": ("145068", "2aa8a0", ("0c3450", "10585c", "142a68", "0e6a5a", "1a1c58")),
    "corallo": ("6a2058", "e05a80", ("4a1248", "7a1e50", "2c1660", "8a3a3a", "3a1060")),
    "notte": ("1c1c60", "4a4ac0", ("12103e", "1c1a58", "102848", "2a1450", "0e1c40")),
}


def parete(wall, base, back=5.6):
    box("parete", (40, 0.3, 26), flat(wall), (0, back + 0.15, 12), bevel=0.01)
    box("zoccolo", (40, 0.12, 0.5), flat(base), (0, back - 0.06, 0.25), bevel=0.02)


def terra(color):
    box("pavimento", (60, 60, 0.2), flat(color), (0, 8, -0.1), bevel=0.01)


def mattonelle(tones, size=1.3, back=5.5, seed=1, z=0.01, front=-5.0):
    rng = random.Random(seed)
    faces, colors = [], []
    g = 0.05
    for j in range(int((back - front) / size) + 1):
        for i in range(-7, 7):
            x, y = i * size, back - (j + 1) * size
            faces.append([(x + g, y + g, z), (x + size - g, y + g, z), (x + size - g, y + size - g, z), (x + g, y + size - g, z)])
            colors.append(rng.choice(tones))
    tinte("pista", faces, colors, "8a6ae0")


def folla(seed=1, xs=(-3.6, -2.5, 2.4, 3.5), y=4.4, color="2a2478", h=(1.8, 2.8)):
    """Gli altri ballerini, in ombra sul fondo."""
    rng = random.Random(seed)
    for x in xs:
        q = rng.uniform(*h)
        m = flat(color)
        kind = rng.randrange(3)
        ball("ombra", (x, y, q * 0.62), (0.62, 0.4, q * 0.42), m)
        if kind == 0:
            for a in (55, 90, 125):
                tube("cresta", [(x, y, q * 0.8, 0.22), (x + math.cos(math.radians(a)) * 0.9, y, q * 0.8 + math.sin(math.radians(a)) * 0.9, 0.05)], m, per=2, seg=8)
        elif kind == 1:
            for s in (-1, 1):
                tube("antenna", [(x + s * 0.2, y, q, 0.07), (x + s * 0.4, y, q + 0.6, 0.06)], m, per=2, seg=8)
                ball("pallina", (x + s * 0.4, y, q + 0.65), 0.15, m)
        for s in (-1, 1):
            up = rng.choice((0.5, 0.9, -0.3))
            tube("braccio", [(x + s * 0.5, y, q * 0.6, 0.16), (x + s * 0.95, y, q * 0.6 + up, 0.12)], m, per=2, seg=8)
            ball("occhio", (x + s * 0.2, y - 0.42, q * 0.78), 0.075, luce("bfe8ff"))


def pista(tone="viola", palla_=(1.9, 3.2, 7.0, 0.85), beams=((-4.2, 0.4), (0.2, 0.2), (4.6, 1.4)), crowd=1, sign=None, seed=1, casse=False):
    """La pista: le mattonelle accese, la palla di specchi, i raggi."""
    wall, base, tones = TONI[tone]
    terra("241c70")
    mattonelle(tones, seed=seed)
    parete(wall, base)
    if palla_:
        x, y, z, r = palla_
        for i, (a, b) in enumerate(beams):
            fascio((x * 1.35, z * 1.05), (a, b), 0.12, 0.75, ("1a2a78", "4a1a70", "145070")[(i + seed) % 3], 5.42 - i * 0.02)
        specchi((x, y, z), r, seed)
    if crowd:
        folla(crowd)
    if sign:
        disegno(*sign)
    if casse:
        for s in (-1, 1):
            cassa((s * 3.2, 3.6, 0), 3.0, 1.6, ring=(CIANO, MAGENTA)[s > 0], rot=(0, 0, s * -10))


def cerchi_acqua(x, y, z, r=1.4, n=2, color="5ad0ff"):
    """Le onde attorno a chi sta nell'acqua."""
    for i in range(n):
        q = r + i * 0.55
        pts = [(x + math.cos(a) * q, y + math.sin(a) * q * 0.6, z) for a in (math.tau * j / 28 for j in range(29))]
        neon(pts, color, 0.03, per=2)


def allagata(z=0.7, tone="blu", palla_=(1.9, 3.2, 7.2, 0.8), leak=-2.6, sign=None, water="0f3f86", duck=((-2.3, 1.6), (2.6, 2.4)), seed=2, crowd=0):
    """La pista sott'acqua: il pelo dell'acqua sta a `z`."""
    wall, base, _ = TONI[tone]
    parete(wall, base)
    box("acqua", (60, 40, 0.2), luce(water), (0, 6, z - 0.1), bevel=0.01)
    rng = random.Random(seed)
    for i in range(34):
        x, y = rng.uniform(-5, 5), rng.uniform(-4, 5.2)
        w = rng.uniform(0.25, 0.8)
        neon([(x - w, y, z + 0.01), (x - w * 0.4, y + 0.05, z + 0.01), (x + w * 0.4, y - 0.05, z + 0.01), (x + w, y, z + 0.01)], rng.choice(("2a78c8", "2f9ad0", "7a3ab8", "1f6ab0")), 0.03, per=3)
    if palla_:
        fascio((palla_[0] * 1.35, palla_[2] * 1.05), (-4.5, 1.0), 0.12, 0.9, "1a3a80", 5.4)
        specchi(palla_[:3], palla_[3], seed)
    if crowd:
        folla(crowd, y=4.6)
    if leak is not None:
        tube("tubo", [(leak, 5.0, 14, 0.3), (leak, 5.0, 6.6, 0.3)], flat("6a5ac0", coat=0.4), per=2)
        lathe("bocchettone", [(0.3, 0), (0.42, 0), (0.42, 0.3), (0.3, 0.3)], flat("8a7ae0", coat=0.4), (leak, 5.0, 6.5))
        for q in (-0.14, 0, 0.14):
            tube("getto", [(leak + q, 4.9, 6.5, 0.07), (leak + q * 1.3, 4.8, z, 0.09)], luce(("3a9ae0", "8ae0ff")[q == 0]), per=2, seg=8)
        for q in (-0.5, -0.2, 0.25, 0.55):
            ball("schizzo", (leak + q, 4.6, z + 0.12), 0.16, luce("8ae0ff"))
    if sign:
        disegno(*sign)
    for i, (x, y) in enumerate(duck):
        paperella((x, y, z), 0.8, (0, 0, 20 + 140 * i))


def tenda(color="7a2a9a", y=5.0, xs=(-5, 5), gap=None, h=11, step_=0.62):
    """Una tenda a pieghe; gap è il varco (da, a)."""
    x = xs[0]
    i = 0
    m = [flat(color), flat(color)]
    while x < xs[1]:
        if not gap or not gap[0] < x < gap[1]:
            tube("piega", [(x, y + 0.12 * (i % 2), -0.1, 0.4), (x, y + 0.12 * (i % 2), h, 0.36)], m[i % 2], per=2, seg=12)
        x += step_
        i += 1


def prive(color="8a2a9a", sign=("corona", GOLD, MAGENTA), sofa=None, rope=((-3.0, 1.8), (-1.0, 2.2), (1.0, 2.2), (3.0, 1.8)), floor="3a1a70", carpet="a02a80", z=6.6, plants=True):
    """Il privé: tende di velluto, cordone, corona al neon."""
    terra(floor)
    tenda(color)
    box("mantovana", (14, 0.7, 0.9), flat("c04ac0"), (0, 4.7, 9.6), bevel=0.1)
    if carpet:
        lathe("tappeto", [(0, 0), (3.1, 0), (3.1, 0.04), (0, 0.05)], flat(carpet), (0, 0, 0))
        neon([(math.cos(a) * 3.0, math.sin(a) * 3.0, 0.06) for a in (math.tau * j / 40 for j in range(41))], GOLD, 0.03, per=1)
    if sign:
        disegno((0, 4.3, z), sign[1], 1.05, sign[0], sign[2])
    if rope:
        cordone(rope)
    if sofa:
        divano(*sofa)
    if plants:
        for s in (-1, 1):
            corallo((s * 3.3, 3.6, 0), 1.35, ("e0509a", "3ab0c0")[s > 0], 3 + s)


def dietro_console(tone="viola", seed=1, lights=True):
    """La postazione del DJ: le casse e le colonnine che ballano."""
    wall, base, tones = TONI[tone]
    terra("241c70")
    mattonelle(tones, seed=seed)
    parete(wall, base)
    rng = random.Random(seed)
    for i in range(11):
        n = rng.randint(3, 10)
        for j in range(n):
            box("barretta", (0.62, 0.1, 0.34), luce("1a7a8a" if j < 5 else "8a2a90" if j < 8 else "b0902a"), ((i - 5) * 0.78, 5.35, 1.6 + j * 0.46), bevel=0.02)
    for s in (-1, 1):
        cassa((s * 3.0, 2.8, 0), 3.4, 1.7, ring=(MAGENTA, CIANO)[s > 0], rot=(0, 0, s * -12))
        if lights:
            lathe("faro", [(0, 0), (0.3, 0), (0.48, 0.7), (0, 0.7)], flat("5a4ac0", coat=0.4), (s * 2.6, 3.4, 8.4), (180, s * 25, 0))
            ball("luce", (s * 2.75, 3.3, 7.75), 0.3, luce(("ff9ae8", "9af0ff")[s > 0]))


def bar(tone="acqua", sign=("bibita", MAGENTA, CIANO), seed=1, z0=2.6, rows=3, stools=True):
    """Il bar: gli scaffali di barattoli e bibite."""
    wall, base, _ = TONI[tone]
    terra("201a68")
    mattonelle(TONI[tone][2], 1.8, seed=seed)
    parete(wall, base)
    rng = random.Random(seed)
    for j in range(rows):
        z = z0 + j * 1.5
        box("mensola", (9, 0.7, 0.12), flat("7a5ae0"), (0, 5.1, z), bevel=0.03)
        neon([(-4.4, 4.72, z - 0.02), (4.4, 4.72, z - 0.02)], ("2a8ac0", "a03aa8", "2aa088")[j % 3], 0.035)
        x = -4.0
        while x < 4.0:
            w, h = rng.uniform(0.2, 0.32), rng.uniform(0.6, 1.0)
            if not (sign and j == rows - 1 and abs(x) < 1.4):
                c = rng.choice(("1f8aa0", "a02a80", "b08a2a", "5a3ac0", "2a9a70", "b04a5a"))
                lathe("barattolo", [(0, 0), (w, 0), (w, h * 0.7), (w * 0.6, h * 0.82), (w * 0.6, h), (0, h)], luce(c), (x, 5.0, z + 0.06), seg=16)
                ball("tappo", (x, 5.0, z + 0.06 + h), w * 0.6, flat("c0c8ff"))
            x += rng.uniform(0.62, 0.95)
    if sign:
        disegno((0, 4.6, z0 + rows * 1.5 - 0.3), sign[1], 1.05, sign[0], sign[2])
    if stools:
        for x in (-3.0, 3.0):
            sgabello((x, 2.6, 0), 1.7, (CIANO, MAGENTA)[x > 0])


def guardaroba(tone="magenta", seed=1, rows=(6.8, 3.4), clear=0):
    """Il guardaroba: le file di gusci appesi col numerino."""
    wall, base, _ = TONI[tone]
    terra("2a1c70")
    parete(wall, base)
    rng = random.Random(seed)
    for j, z in enumerate(rows):
        tube("asta", [(-6, 4.7, z, 0.07), (6, 4.7, z, 0.07)], flat("d0d8ff", coat=0.8), per=2, seg=8)
        for i in range(8):
            x = (i - 3.5) * 1.12 + rng.uniform(-0.1, 0.1)
            if abs(x) < clear and j:
                continue
            c = rng.choice(("3fb0d8", "e05ab8", "e0b83a", "8a6af0", "4ad0a0", "f07a6a"))
            neon([(x, 4.6, z + 0.05), (x, 4.6, z - 0.4)], "8a8ae0", 0.03)
            kind = rng.randrange(3)
            if kind == 0:
                for q in range(5):
                    ball("guscio", (x + q * 0.07, 4.5, z - 0.75 - q * 0.26), 0.5 * (1 - q * 0.18), flat(c, coat=0.3))
            elif kind == 1:
                with posed((x, 4.5, z - 1.35), (0, 0, 0)):
                    fan((0, 0, 0), 90, 1.0, 165, c, n=6, bulge=0.25)
            else:
                tube("mantella", [(x, 4.5, z - 0.4, 0.16), (x, 4.5, z - 0.7, 0.42), (x, 4.5, z - 1.7, 0.52)], flat(c), per=4, squash=0.6)
            box("numero", (0.34, 0.05, 0.26), luce("b0a03a"), (x + 0.3, 4.0, z - 0.62), (0, 12, 0), bevel=0.03)


def coda(tone="notte", sign="pesce", door=0.0, rope=((-3.4, 0.9), (-1.7, 1.5)), glow="6a1a78", queue=True, seed=1):
    """La fila all'ingresso, sul fondo del mare: il portone, l'insegna, il cordone."""
    terra("24306e")
    box("mare", (70, 0.1, 50), luce("0c1440"), (0, 20, 14), bevel=0.01)
    wall, base, _ = TONI[tone]
    box("facciata", (15, 0.8, 9.4), flat(wall), (0, 6.0, 4.7), bevel=0.1)
    box("cornicione", (15.4, 1.2, 0.5), flat(base), (0, 5.8, 9.3), bevel=0.1)
    x = door
    box("telaio", (3.4, 0.3, 5.0), flat("7a5ad8"), (x, 5.5, 2.5), bevel=0.1)
    box("ingresso", (2.7, 0.34, 4.6), luce(glow), (x, 5.45, 2.3), bevel=0.02)
    neon([(x - 1.75, 5.25, 0), (x - 1.75, 5.25, 5.0), (x + 1.75, 5.25, 5.0), (x + 1.75, 5.25, 0)], MAGENTA, 0.05, per=1)
    disegno((x, 5.0, 6.8), CIANO, 1.35, sign, GIALLO)
    for s in (-1, 1):
        corallo((x + s * 3.0, 4.4, 0), 1.1, ("c04a90", "3a9ac0")[s > 0], 5 + s)
        alga((x + s * 3.9, 4.0, 0), 4.2, seed=4 + s)
    if rope:
        cordone(rope)
    if queue:
        folla(seed, (-3.7, -2.7), 2.6, "3a34a0", (1.6, 2.3))
    bollicine(seed, 14, z=(3, 9.5), y=(6.5, 9))


def fossa(rock="2a3078", deep="070a2c", vents=True, seed=1, lights=22, far=True, gap=2.4):
    """Il fondo della Fossa: le pareti di roccia, i camini, gli occhietti nel buio."""
    terra("1f2a66")
    box("abisso", (70, 0.1, 50), luce(deep), (0, 24, 14), bevel=0.01)
    rng = random.Random(seed)
    if far:
        for i, (w, c) in enumerate(((6.5, "0a1244"), (4.6, "0c1a5c"), (2.8, "10266e"))):
            tinte("luce", [[(-w * 0.35, 23 - i, 17), (w * 0.35, 23 - i, 17), (w, 23 - i, 0), (-w, 23 - i, 0)]], [c], c)
    for s in (-1, 1):
        for j in range(5):
            y = 3.0 + j * 2.6
            h = rng.uniform(6, 12)
            x = s * (gap + 1.6 + j * 0.25 + rng.uniform(-0.3, 0.3))
            lathe("roccia", [(0, h), (0.7, h * 0.93), (1.0, h * 0.6), (1.25, h * 0.35), (1.7, 0), (0, 0)], flat(rock if j % 2 else "343c90"), (x, y, 0), seg=8)
    for _ in range(lights):
        s = rng.choice((-1, 1))
        x, y, z = s * rng.uniform(gap - 0.3, gap + 1.5), 1.6, rng.uniform(1.4, 8.6)
        c = rng.choice(("7af0ff", "ff9ae0", "fff0a0", "9affc8"))
        ball("lumino", (x, y, z), rng.uniform(0.04, 0.09), luce(c))
    if vents:
        for x, y, h in ((-2.5, 3.8, 1.3), (2.6, 4.6, 1.7)):
            lathe("camino", [(0, h), (0.22, h), (0.3, h * 0.8), (0.36, h * 0.5), (0.75, 0), (0, 0)], flat("5a3a90"), (x, y, 0), seg=10)
            ball("brace", (x, y - 0.05, h), (0.2, 0.2, 0.08), luce("ff9a5a"))
            bolle([(x + math.sin(i * 1.7) * 0.25, y, h + 0.5 + i * 0.62, 0.1 + i * 0.03) for i in range(6)])


def stanza_bolle(tone="acqua", machine=(-2.7, 2.6), seed=1, n=26, big=True, sign=None):
    """La sala delle bolle: la macchina le spara, il soffitto è pieno."""
    wall, base, tones = TONI[tone]
    terra("1c2068")
    mattonelle(tones, 1.7, seed=seed)
    parete(wall, base)
    rng = random.Random(seed)
    if big:
        for x, z, r in ((-2.6, 6.8, 1.3), (2.9, 5.2, 1.0), (2.2, 8.2, 0.8)):
            bollone((x, 4.9, z), r, ("2a90c0", "9a3ab0", "2aa088")[int(r * 10) % 3], 0.045, False)
            cerchio((x, 4.85, z), r * 0.8, "7ac8f0", 0.045, (115, 155))
    bolle([(rng.uniform(-4, 4), rng.uniform(2.5, 4.8), 1 + 8.5 * rng.random(), rng.uniform(0.1, 0.42)) for _ in range(n)])
    if machine:
        x, y = machine
        sparabolle((x, y, 0), 1.15, (0, 0, 10 if x < 0 else -10))
        bolle([(x + math.sin(i * 2.1) * 0.35, y - 0.2, 1.9 + i * 0.5, 0.13 + 0.03 * i) for i in range(6)])
    if sign:
        disegno(*sign)


def lento(tone="magenta", moon=(0, 4.6, 2.9), clock=(-2.3, 7.4), hearts=((2.5, 7.2, 0.9), (3.0, 5.6, 0.55)), garland=True, spot="4c1656", hour=3, minute=0):
    """L'ora del lento: la luce tonda, l'orologio sulle tre, i cuori."""
    wall, base, _ = TONI[tone]
    terra("2a1868")
    parete(wall, base)
    if moon:
        x, z, r = moon
        for i, c in enumerate(("461458", "5c1c66", "74246e")):
            lathe("luna", [(0, 0), (r * (1 - i * 0.16), 0), (r * (1 - i * 0.16), 0.03), (0, 0.03)], luce(c), (x, 5.4 - i * 0.04, z), (90, 0, 0), seg=64)
    lathe("riflettore", [(0, 0), (2.9, 0), (2.9, 0.02), (0, 0.02)], luce(spot), (0, -0.2, 0.0), seg=64)
    if clock:
        orologio((clock[0], 4.9, clock[1]), 0.95, hour, minute, CIANO)
    cuori([(x, 4.8, z, s) for x, z, s in hearts], "ff5ac0")
    if garland:
        pts = [(-4.6 + i * 0.92, 4.6, 9.2 - 0.9 * math.sin(math.pi * i / 10)) for i in range(11)]
        tube("filo", [(*p, 0.02) for p in pts], flat("8a80e0"), per=3, seg=6)
        for i, p in enumerate(pts):
            ball("lampadina", (p[0], p[1], p[2] - 0.18), 0.13, luce(("ffd87a", "ff9ad8", "9ae8ff")[i % 3]))


def bagno(tone="acqua", mirror=0.0, seed=1):
    """Il bagno: le piastrelle, lo specchio tondo, il lavandino a conchiglia."""
    wall, base, _ = TONI[tone]
    terra("1c2a68")
    parete(wall, base)
    m = flat("3aa0b8")
    for i in range(-5, 6):
        tube("fuga", [(i * 1.05, 5.42, 0, 0.02), (i * 1.05, 5.42, 12, 0.02)], m, per=2, seg=4)
    for j in range(11):
        tube("fuga", [(-6, 5.42, 0.6 + j * 1.05, 0.02), (6, 5.42, 0.6 + j * 1.05, 0.02)], m, per=2, seg=4)
    for x in (mirror - 2.2, mirror + 2.2) if mirror is not None else ():
        lathe("specchio", [(0, 0), (1.15, 0), (1.15, 0.05), (0, 0.05)], luce("1a3f7a"), (x, 5.3, 6.2), (90, 0, 0))
        cerchio((x, 5.2, 6.2), 1.2, MAGENTA, 0.06)
        for q in (0, 0.35):
            neon([(x - 0.6 + q, 5.18, 6.0), (x - 0.1 + q, 5.18, 6.7)], "6ab0f0", 0.04)
        with posed((x, 4.9, 2.6), (-60, 0, 0)):
            fan((0, 0, -0.6), 90, 1.4, 160, "perla", n=7, bulge=0.35)
        tube("rubinetto", [(x, 5.3, 3.5, 0.08), (x, 4.8, 3.9, 0.08), (x, 4.4, 3.5, 0.08)], flat(GOLD, coat=0.8), seg=8)


def fondale(school=True, ship=True, seed=1, way=1, sky="0c1a50", colors=("ciano", "ciano", "acqua"), rows=((8.6, 5), (7.7, 6), (6.8, 5)), ground="2a3a80"):
    """Fuori dal locale: il fondo del mare, il relitto coi suoi oblò, il branco che passa verso `way`."""
    terra(ground)
    box("mare", (70, 0.1, 50), luce(sky), (0, 24, 14), bevel=0.01)
    for i, c in enumerate(("102466", "123072")):
        tinte("luce", [[(-3 + i * 3.4, 23 - i, 20), (-1.4 + i * 3.4, 23 - i, 20), (-3.5 + i * 3.4, 23 - i, 0), (-7.4 + i * 3.4, 23 - i, 0)]], [c], c)
    if ship:
        with posed((-1.2, 13, 0.4), (0, 9, 0)):
            tube("scafo", [(-7, 0, 2.4, 1.5), (0, 0, 1.6, 2.2), (6, 0, 2.6, 1.7), (8.4, 0, 4.4, 0.3)], flat("3a2f90"), per=6)
            box("ponte", (5, 1.5, 2.2), flat("463aa8"), (-1.5, 0, 4.2), bevel=0.1)
            tube("fumaiolo", [(-2.4, 0, 5, 0.6), (-2.4, 0, 7.2, 0.6)], flat("5a3ab0"), per=2)
            for i in range(6):
                ball("oblò", (-4.5 + i * 1.9, -2.0 + abs(i - 2.5) * 0.12, 2.6), (0.4, 0.2, 0.4), luce(("c8a03a", "a03a90")[i % 2]))
            for x in (-3, -1.5, 0):
                box("finestra", (0.8, 0.1, 0.8), luce("c8a03a"), (x, -0.8, 4.4), bevel=0.05)
    rng = random.Random(seed)
    for x in (-3.8, -3.0, 3.2, 4.0):
        alga((x, rng.uniform(2.5, 4), 0), rng.uniform(2.4, 4.6), rng.choice(("2f9a6a", "2a8a9a")), int(x * 10))
    corallo((-3.2, 2.2, 0), 1.0, "c04a90", seed)
    corallo((3.4, 2.6, 0), 1.2, "d07a4a", seed + 1)
    if school:
        for z, n in rows:
            for i in range(n):
                pesciolino(((i - (n - 1) / 2) * 1.35 + rng.uniform(-0.15, 0.15) + (z % 1) * 0.8, 4.5, z + rng.uniform(-0.12, 0.12)), 0.95, rng.choice(colors), 0, turn=way)


def palco(tone="corallo", spot="561c5c", curtain="a02a70", sign=None, lights=True, palla_=None):
    """Il palco: il sipario aperto, il cerchio di luce, le lampadine."""
    wall, base, _ = TONI[tone]
    terra("3a1c70")
    parete(wall, base)
    for i in range(-6, 7):
        tube("asse", [(i * 0.9, -5, 0.01, 0.02), (i * 0.9, 5.4, 0.01, 0.02)], flat("a05ad0"), per=2, seg=4)
    fascio((0, 11), (0, 0.4), 0.5, 3.0, "4a1c6e", 5.4)
    lathe("riflettore", [(0, 0), (2.7, 0), (2.7, 0.02), (0, 0.02)], luce(spot), (0, -0.2, 0.02), seg=64)
    tenda(curtain, 4.2, (-5.2, 5.2), (-2.5, 2.4))
    for i in range(-4, 5):
        tube("festone", [(i * 1.3 - 0.65, 3.9, 9.6, 0.35), (i * 1.3, 3.8, 8.7, 0.55), (i * 1.3 + 0.65, 3.9, 9.6, 0.35)], flat("d04a90"))
    if lights:
        for x in (-3.0, -2.0, -1.0, 0, 1.0, 2.0, 3.0):
            ball("lampadina", (x, 3.4, 0.12), 0.13, luce("ffd87a"))
    if sign:
        disegno(*sign)
    if palla_:
        specchi(palla_[:3], palla_[3])


def tutu(at, r=1.5, color=PINK, rot=(0, 0, 0), layers=2):
    t = empty(at, rot)
    for j in range(layers):
        for i in range(16):
            a = i * math.tau / 16 + j * 0.2
            q = r * (1 - j * 0.18)
            tube("tulle", [(math.cos(a) * 0.5 * r, math.sin(a) * 0.45 * r, j * 0.12, 0.16), (math.cos(a) * q, math.sin(a) * q * 0.85, j * 0.16 - 0.05, 0.22)], vivo((color, "ffd0f0")[(i + j) % 2], 0.2), per=2, seg=8, squash=0.4).parent = t


def pattino(at, rot=(0, 0, 0), size=1.0, color=RED):
    """Un pattino a rotelle, con la punta verso -Y."""
    t = empty(at, rot, size)
    ball("scarpa", (0, -0.12, 0.42), (0.27, 0.5, 0.24), vivo(color, 0.5)).parent = t
    lathe("gambale", [(0, 0.4), (0.25, 0.4), (0.27, 0.85), (0, 0.85)], vivo(color, 0.5), (0, 0.15, 0), parent=t)
    box("piastra", (0.34, 0.9, 0.08), vivo("c8d0f0", 0.8), (0, -0.1, 0.22), parent=t, bevel=0.02)
    for x in (-0.18, 0.18):
        for y in (-0.42, 0.25):
            ball("rotella", (x, y, 0.11), (0.09, 0.14, 0.14), vivo(GIALLO, 0.4)).parent = t


def scintille(spots_, color="fff6b0"):
    """I luccichii a quattro punte: (x, y, z, grandezza)."""
    for x, y, z, s in spots_:
        for a, l in ((0, 0.6), (90, 1.0)):
            q = math.radians(a)
            d = V((math.cos(q), 0, math.sin(q))) * l * s
            c = V((x, y, z))
            tube("luccichio", [(*(c - d), 0.008), (*c, 0.075 * s ** 0.5), (*(c + d), 0.008)], luce(color), per=2, seg=6)


def squamette(spots_, colors=(CIANO, MAGENTA, GIALLO), size=0.2):
    for i, (x, y, z) in enumerate(spots_):
        with posed((x, y, z), (0, i * 47 % 360, 0)):
            fan((0, 0, 0), 90, size, 150, colors[i % len(colors)], n=1, dip=0, oval=0.1)


# ---------------------------------------------------------------- le carte

def card_1():
    """Trubildo della Pista Allagata: ha portato il materassino. Il materassino è lui."""
    allagata(0.9, seed=3)
    yield
    with posed((0, -0.4, -0.35), (0, -10, 0)):
        palla("giallo", "arancio", z=2.1, r=1.5, feet=False, mouth="riso", right=(1.95, -1.2, 3.0, "presa"), left=(-2.05, -0.7, 2.7, "pinna"), open_=0.5)
        occhiali((0, -1.55, 2.62), 1.25, color=MAGENTA)
        bibita((2.0, -1.45, 2.95), CIANO, 0.95, (0, 6, 0), "coppa")
    cerchi_acqua(0, -0.4, 0.92, 1.75, 2)
    return view((0, 0, 2.7), 66)


def card_2():
    """Rinocchio del Privé: sdraiato non si direbbe, ma sta lavorando."""
    prive(sofa=((0, 0.6, 0), 4.6), rope=None)
    yield
    cavalluccio("giallo", "magenta", right=(1.7, -0.9, 3.3, "presa"), left=(-1.35, -0.8, 2.2, "pinna"), open_=0.4, tilt=-12, h=0.25)
    bibita((1.72, -1.15, 3.2), CIANO, 0.95)
    tavolino((-1.75, -1.7, 0), 0.75, 0.9)
    bibita((-1.75, -1.7, 0.9), MAGENTA, 0.8, kind="coppa")
    return view((0.1, 0, 2.7), 70)


def card_3():
    """Zumzzirello del Lento delle Tre: la dama è un po' rigida, ma non pesta i piedi."""
    lento()
    yield
    with posed((-0.35, 0, 0), (0, -8, 0)):
        stella("arancio", "giallo", arms=(98, 30, 172, -62, 242), bends=(0, 40, -20, 0, 0), open_=0.3, tilt=-8, mouth="riso")
    spazzolone((1.15, -1.0, 0.1), (0, 8, 0), 1.25, PINK)
    papillon((1.33, -1.35, 1.35), 0.9, GIALLO)
    cuori([(1.9, -1.2, 5.2, 0.5), (0.9, -1.2, 5.6, 0.36)])
    return view((-0.1, 0, 2.8), 66)


def card_4():
    """Tanetto della Pista Allagata: asciuga da martedì. Il tubo perde da lunedì."""
    allagata(0.55, leak=-2.1, duck=((2.7, 3.0),), palla_=(2.3, 3.2, 7.2, 0.75))
    yield
    granchio("corallo", right=(1.6, -1.5, 2.6, "chela", 100), left=(-1.75, -1.1, 3.0, "chela", 100), mouth="muso", claw=0.95, stance=0.95, tilt=10)
    spazzolone((1.75, -1.75, 0.35), (0, 6, 0), 1.2, CIANO)
    gocce([(-0.2, -1.4, 4.4), (0.9, -1.4, 4.9), (-1.2, -1.4, 4.7)], 1.1)
    cerchi_acqua(0, 0, 0.57, 2.0, 1)
    return view((0.1, 0, 2.7), 62)


def card_5():
    """Gnognac il Ballerino: in punta di tentacoli. Tutti."""
    palco("corallo")
    yield
    with posed((0, 0, 0.1), (0, 7, 0)):
        polpo("magenta", h=0.9, up=((1.3, -0.4, 5.5), (-1.35, -0.4, 5.4), (2.1, -0.6, 3.0), (-2.1, -0.6, 3.1)), down=2, wide=0.55, mouth="riso", open_=0.35, suck="rosa")
        tutu((0, 0, 2.35), 1.55, "ff9ae0")
    scintille(((2.1, -1, 5.9, 0.4), (-2.2, -1, 1.6, 0.35), (2.2, -1, 1.3, 0.3)))
    return view((0, 0, 3.1), 70)


def card_6():
    """Tatomino del Lento delle Tre: il ritmo del sonno è un lento anche quello."""
    lento("viola", clock=(2.2, 7.3), hearts=((-2.5, 6.9, 0.7),))
    yield
    with posed((0, 0, 0), (0, 10, 0)):
        calamaro("corallo", "rosa", open_="dorme", mouth="boh", right=(1.5, -0.8, 1.5, "tent"), left=(-1.3, -1.0, 1.9, "tent"), lean=1.2)
    tube("cuscino", [(0.9, -0.2, 2.75, 0.32), (1.5, -0.3, 2.65, 0.44), (2.1, -0.2, 2.8, 0.32)], vivo("ccd4fa", 0.2), squash=0.8)
    zeds((-1.5, -1.0, 4.2), 1.3)
    return view((0.2, 0, 2.8), 72)


def card_7():
    """Grutoldo Fuori dal Branco: tutti di là. Lui coi pattini, di qua."""
    fondale(way=1, rows=((8.2, 5), (7.3, 5), (6.4, 5), (5.5, 4)), ship=False)
    yield
    with posed((0, 0, 0.45), (0, -14, -30)):
        pesce("magenta", "giallo", right=(1.6, -0.6, 2.9, "pinna"), left=(-1.6, -0.7, 2.4, "punta"), mouth="urlo", open_=0.95, look=(-0.6, -1, 0), feet=False)
        cuffie((0, 0, 3.55), 1.0, pad=CIANO, wide=1.12, drop=1.0)
    pattino((-0.75, -0.3, 0), (0, 0, -55), 1.05, CIANO)
    pattino((0.35, -0.3, 0), (0, 0, -55), 1.05, CIANO)
    tube("gamba", [(-0.7, -0.15, 0.8, 0.14), (0.05, 0, 1.4, 0.2)], vivo("ff62d6", 0.4), per=2)
    tube("gamba", [(0.4, -0.15, 0.8, 0.14), (0.3, 0, 1.4, 0.2)], vivo("ff62d6", 0.4), per=2)
    righe(((1.7, 1.2, 2.8, 1.2), (1.9, 1.9, 2.7, 1.9), (1.4, 0.5, 2.6, 0.5)))
    return view((0, 0, 3.0), 70)


def card_8():
    """Speccomino della Bolla: gomma da masticare gusto plancton."""
    pista("magenta", crowd=3)
    yield
    medusa("ciano", "magenta", z=3.3, r=1.5, mouth=None or "zitto", eyes=2, look=(0.1, -1, -0.6), left=(-2.0, -0.7, 2.6, "tent"), right=(2.0, -0.7, 2.6, "tent"))
    ball("gomma", (0, -2.3, 2.0), 0.95, vivo("ff6ac8", 0.8))
    ball("nodo", (0, -1.4, 2.65), (0.16, 0.2, 0.14), vivo(PINK, 0.5))
    cerchio((0, -3.3, 2.0), 0.72, "ffe0f8", 0.05, (115, 160))
    return view((0, 0, 2.9), 72)


def card_9():
    """Rizzidorso il Ballerino: cammina all'indietro da sempre. Ora lo chiamano stile."""
    pista("blu", crowd=2, palla_=(-1.9, 3.2, 7.0, 0.85))
    yield
    with posed((0.1, 0, 0), (0, 14, 28)):
        gambero("arancio", "magenta", right=(1.75, -0.9, 2.2, "chela", -60), left=(-2.0, -0.6, 3.1, "chela", 100), mouth="riso", open_=0.55, bend=-0.4)
        cilindro((0, -0.15, 4.15), 0.78, (6, -10, 0), "5a48c8")
    for i in range(3):
        neon([(-0.9 - i * 0.55, -1.9, 0.5), (-1.3 - i * 0.55, -1.9, 0.25), (-0.9 - i * 0.55, -1.9, 0.0)], GIALLO, 0.05, per=1)
    note(((1.6, -1.2, 1.2, 10, 0.9), (2.0, -1.2, 4.7, -8, 0.8)))
    return view((0.15, 0, 2.8), 61)


def card_10():
    """Tambazilla della Pista Allagata: il boccaglio, casomai la musica si alzasse."""
    allagata(0.9, tone="magenta", water="3a2090", leak=2.5, duck=((-2.4, 2.6),), palla_=(-1.8, 3.2, 7.2, 0.8))
    yield
    murena([(2.3, 0.6, 0.2, 0.3), (2.0, 0.5, 1.4, 0.45), (1.0, 0.4, 1.9, 0.5), (0.3, 0.2, 0.8, 0.5), (-0.6, 0.1, 0.7, 0.55), (-0.9, 0, 2.2, 0.6), (-0.2, -0.2, 3.6, 0.65)], "lime", "corallo", mouth="riso", head=0.95)
    for x in (-0.62, 0.22):
        cerchio((x, -1.35, 4.1), 0.42, MAGENTA, 0.07)
    tube("boccaglio", [(0.4, -1.3, 3.25, 0.08), (0.95, -1.1, 3.2, 0.09), (1.05, -0.8, 4.0, 0.09), (1.05, -0.7, 5.2, 0.09)], vivo(GIALLO, 0.4))
    tube("punta", [(1.05, -0.7, 4.85, 0.12), (1.05, -0.7, 5.25, 0.12)], vivo(RED, 0.4), per=2)
    bolle([(1.1, -0.8, 5.6, 0.14), (1.3, -0.8, 6.0, 0.19)])
    cerchi_acqua(-0.6, 0.0, 0.92, 0.8, 2)
    cerchi_acqua(2.1, 0.5, 0.92, 0.6, 1)
    return view((0.2, 0, 3.0), 72)


def card_11():
    """Blambaffo lo Squamoso: una squama alla volta, prima di entrare in pista."""
    bagno("acqua")
    yield
    with posed((0, 0, 0), (0, -5, 0)):
        pesce("acqua", "corallo", w=1.25, pattern=squame("1a7a9a"), belly=None, right=(1.55, -1.3, 2.0, "presa"), left=(-1.7, -0.8, 3.1, "pinna"), open_=0.35, mouth="riso")
    box("spugna", (0.75, 0.5, 0.5), vivo(GIALLO, 0.1), (1.5, -1.55, 1.9), (0, 20, 0), bevel=0.12)
    bolle([(1.0, -1.7, 2.4, 0.2), (1.9, -1.6, 2.5, 0.15), (0.75, -1.6, 1.5, 0.16), (1.35, -1.9, 1.45, 0.12), (1.7, -1.8, 2.95, 0.1)])
    scintille(((-1.9, -1.5, 1.2, 0.45), (0.5, -1.5, 4.3, 0.4), (-1.8, -1.5, 4.5, 0.35)), "e8fff8")
    return view((0, 0, 2.7), 76)


def card_12():
    """Bronccoffo Senza Lisca: seduto è una parola grossa."""
    bar("acqua", stools=False)
    yield
    sgabello((0, 0, 0), 1.7, CIANO, 1.15)
    with posed((0, 0, 1.75), (0, 0, 0), 0.95):
        blob("rosa", "muso", open_=0.45, tilt=10, sag=0.95)
    for x, z in ((-1.35, 0.55), (-0.75, 1.0), (1.05, 0.75), (1.5, 0.35)):
        tube("colata", [(x * 0.9, -0.6, 2.15, 0.34), (x, -0.75, 1.6, 0.22), (x, -0.75, z, 0.13)], k.skin("colata", 0.5, "ffb4dc"))
    m = [o for o in bpy.context.scene.objects if o.name.startswith("colata")]
    for o in m:
        k.paint(o.data, lambda p, n: rgb("ffb4dc") * 0.9)
    bibita((1.9, -0.9, 0), MAGENTA, 1.2)
    return view((0, 0, 2.85), 70)


def card_13():
    """Blaneldo della Bolla: un giro di pista senza bagnarsi. Anzi, dieci."""
    stanza_bolle("blu", None, n=16, seed=4)
    yield
    with posed((0, 0, 0.6), (0, 24, 0), 0.8):
        cavalluccio("acqua", "giallo", right=(1.5, -0.8, 3.7, "pinna"), left=(-1.5, -0.8, 1.5, "pinna"), side=1, open_=1.0, look=(0.4, -1, 0))
    bollone((0.25, -1.2, 2.45), 2.45)
    archi((0.25, -1.2, 2.45), 2.85, ((20, 60), (200, 240)), GIALLO)
    return view((0.1, 0, 2.75), 68)


def card_14():
    """Tagarello della Pista Allagata: sulla pista si balla. Lei pesca."""
    allagata(0.75, seed=5, duck=((2.2, 3.2),), leak=-2.7)
    yield
    rana("viola", lure=None, right=(1.9, -1.3, 2.7, "presa"), mouth="gola", open_=0.8, look=(0.4, -1, -0.3), left=(-2.0, -0.8, 1.5, "pinna"))
    tube("canna", [(1.75, -1.35, 2.3, 0.07), (2.0, -1.35, 3.6, 0.06), (1.6, -1.5, 5.4, 0.045), (0.6, -1.7, 6.0, 0.03)], vivo(GOLD, 0.4))
    tube("lenza", [(0.6, -1.7, 6.0, 0.02), (0.6, -1.8, 4.7, 0.02)], luce("d8f0ff"), per=2, seg=6)
    pattino((0.6, -1.85, 3.85), (0, 20, 60), 0.95, MAGENTA)
    gocce([(0.5, -1.9, 3.45), (0.9, -1.9, 3.3)], 0.9)
    cerchi_acqua(0, 0, 0.77, 2.0, 1)
    return view((0, 0, 3.05), 72)


def card_15():
    """Gruccomino lo Squamoso: grattarsi in pista fa coreografia."""
    pista("corallo", crowd=5)
    yield
    with posed((0, 0, 0), (0, 5, 6)):
        pesce("ciano", "viola", w=1.3, h=3.6, eyes="storti", pattern=squame("2a50c0"), belly=None, right=(1.55, -0.7, 4.3, "presa"), left=(-1.75, -0.9, 1.5, "pinna"), mouth="ghigno", open_=0.6)
        tube("grattino", [(1.75, -0.8, 5.0, 0.07), (1.5, -0.8, 3.9, 0.07), (1.05, -0.7, 2.9, 0.07)], vivo(GOLD, 0.5))
        for a in (-0.16, 0, 0.16):
            tube("dente", [(1.07 + a * 0.4, -0.75, 3.0, 0.05), (0.88 + a, -1.0, 2.75, 0.04)], vivo(GOLD, 0.5), per=2, seg=6)
    squamette(((1.9, -1.4, 2.6), (2.2, -1.4, 1.8), (1.5, -1.6, 1.1), (2.3, -1.4, 3.4), (1.9, -1.6, 0.6), (-1.9, -1.5, 0.5), (-1.3, -1.7, 0.25), (0.9, -1.8, 0.3)), (CIANO, "7aa0ff", ACQUA), 0.3)
    return view((0.1, 0, 2.8), 68)


def occhietti(spots_, colors=("fff0a0", "9affc8", "ff9ae0", "9af0ff")):
    """Gli occhi di chi guarda dal buio."""
    for i, (x, y, z, s) in enumerate(spots_):
        for q in (-1, 1):
            ball("occhietto", (x + q * 0.24 * s, y, z), (0.17 * s, 0.05, 0.21 * s), luce(colors[i % len(colors)]))
            ball("pupilla", (x + q * 0.24 * s + (0.05 if x < 0 else -0.05) * s, y - 0.06, z - 0.02), (0.07 * s, 0.03, 0.12 * s), flat("0a0620"))


def card_16():
    """Zumbrax della Fossa delle Marianne: ha acceso la torcia. Era meglio prima."""
    fossa(vents=False, far=False, lights=0, deep="05071e")
    occhietti(((-2.2, 1.4, 5.9, 1.3), (-0.6, 5, 7.6, 1.7), (1.6, 3, 6.4, 1.2), (2.4, 1.3, 4.2, 1.0), (-2.4, 1.3, 3.6, 0.9), (0.5, 4, 5.7, 0.8), (2.3, 1.3, 1.9, 0.7)))
    tinte("cono", [[(0.95, 0.9, 2.1), (3.3, 1.0, 6.3), (4.4, 1.0, 4.7), (0.95, 0.9, 1.8)]], ["6a6a3a"], "c8c060")
    yield
    pesce("giallo", "ciano", h=2.9, w=1.0, eyes=2, right=(1.15, -1.0, 1.85, "presa"), left=(-1.35, -1.1, 2.0, "aperta"), mouth="oh", open_=1.0, look=(0.5, -1, 0.5))
    with posed((1.15, -1.2, 1.9), (0, 58, 0)):
        lathe("torcia", [(0, -0.45), (0.13, -0.45), (0.13, 0.25), (0.28, 0.5), (0, 0.5)], vivo(RED, 0.6))
        ball("luce", (0, 0, 0.5), (0.24, 0.24, 0.08), luce("fffbd0"))
    gocce([(-0.9, -1.2, 3.3), (0.95, -1.2, 3.4)], 0.9)
    return view((0.1, 0, 3.1), 76)


def card_17():
    """Mormbabrax della Bolla: le bolle le ama. È il contrario che non funziona."""
    stanza_bolle("magenta", (2.7, 2.8), n=14, seed=6)
    yield
    riccio("viola", "giallo", z=2.1, r=1.3, mouth="boh", right=(1.9, -1.2, 2.2, "aperta"), left=(-1.9, -1.2, 2.2, "aperta"), look=(0.2, -1, 0.7), long=1.15)
    bolle([(-1.55, -0.6, 4.2, 0.34), (0.1, -0.5, 4.75, 0.42), (1.6, -0.6, 4.0, 0.3), (-2.15, -0.7, 3.2, 0.24)])
    for x, z in ((1.0, 5.5), (-1.3, 5.7)):
        strokes((x, -1.2, z), range(0, 360, 45), 0.22, 0.42, "7fe0ff")
    return view((0, 0, 3.0), 72)


def card_18():
    """Bladorso Senza Lisca: campione di limbo. La sbarra è ancora offesa."""
    pista("acqua", crowd=1, palla_=(2.0, 3.2, 7.2, 0.8))
    for s in (-1, 1):
        lathe("palo", [(0, 0), (0.45, 0), (0.4, 0.1), (0.09, 0.2), (0.09, 4.0), (0, 4.0)], vivo("c8d0f0", 0.8), (s * 2.35, 0.3, 0))
    tube("sbarra", [(-2.6, 0.2, 2.75, 0.1), (2.6, 0.2, 2.75, 0.1)], luce(MAGENTA), per=2)
    yield
    parts = [((-1.3, -0.5, 1.65), (0.78, 0.74, 0.66))]
    tubes = [[(1.25, 0, 0.3, 0.42), (1.35, -0.1, 1.1, 0.6), (0.7, -0.25, 1.7, 0.68), (-0.3, -0.4, 1.75, 0.7), (-1.3, -0.5, 1.65, 0.66)], [(1.1, -0.3, 0.6, 0.2), (0.7, -0.6, 0.15, 0.2), (0.3, -0.8, 0.12, 0.08)], [(1.5, -0.2, 0.6, 0.2), (1.8, -0.5, 0.15, 0.2), (2.1, -0.7, 0.12, 0.08)]]
    bestia(parts, tubes, "corallo", [(-1.6, 2.0, 0.34), (-0.92, 2.05, 0.34)], bocca("riso", -1.28, 1.42, 1.6), [((-0.4, -1.5, 3.3), "tent", (0.0, -0.7, 1.7), 0.9), ((-2.2, -1.2, 0.6), "tent", (-1.4, -0.7, 1.3), 0.9)], pattern=spots("ffb4dc", 1.8), open_=0.55)
    fan((-0.4, 0.2, 2.1), 70, 0.8, 90, "rosa", n=4)
    gocce([(-2.2, -1, 2.7)], 1.0)
    return view((0, 0, 2.75), 72)


def card_19():
    """Morccobrax della Fossa delle Marianne: undicimila metri d'acqua sulle spalle. Si vede."""
    fossa(seed=3)
    yield
    with posed((0, 0, 0), (0, 0, 0), (1.25, 1.1, 0.62)):
        blob("viola", "muso", open_=0.5, eyes=((-0.62, 2.35, 0.34), (0.62, 2.35, 0.34)), sag=1.05)
    for x, z in ((-1.3, 3.0), (0, 3.4), (1.3, 3.0)):
        disegno((x, -0.6, z), CIANO, 0.62, "freccia").rotation_euler[1] = math.radians(90)
    return view((0, 0, 2.3), 66)


def card_20():
    """Trulabrax Senza Lisca: «Può appenderla lì, grazie.»"""
    guardaroba("magenta", clear=1.7)
    yield
    with posed((-0.55, 0, 0), (0, -6, 0)):
        pesce("arancio", "magenta", h=3.4, w=1.15, bend=-0.6, right=(1.7, -1.3, 3.0, "presa"), left=(-1.6, -0.8, 1.1, "pinna"), mouth="riso", open_=0.6)
    gruccia((1.3, -1.6, 3.15), 1.05, (0, 4, 0))
    lisca((1.35, -1.65, 1.6), 0.92, (0, -88, 0))
    return view((0.1, 0, 2.75), 74)


def card_21():
    """Zummbatto della Pista Allagata: panico in pista. Voleva solo le paperelle."""
    allagata(1.35, seed=7, leak=2.6, duck=(), palla_=(-1.9, 3.2, 7.2, 0.8), crowd=4)
    yield
    with posed((0, 0.2, -0.75), (0, 0, 12)):
        squalo("blu", feet=False, right=(1.9, -0.9, 3.6, "pinna"), left=(-1.9, -0.9, 3.6, "pinna"), mouth="riso", open_=0.95)
        for s in (-1, 1):
            tube("bracciolo", [(s * 1.42, -0.6, 2.62, 0.38), (s * 1.75, -0.8, 3.05, 0.38)], vivo("ff9a3a", 0.5), per=3)
    for x, y, r in ((-2.0, -1.9, 200), (1.9, -2.0, -20), (0.1, -2.6, 170)):
        paperella((x, y, 1.35), 0.75, (0, 0, r))
    cerchi_acqua(0, 0.1, 1.37, 1.5, 2)
    return view((0, 0, 3.0), 70)


def maraca(at, rot, size=1.0, color=GIALLO):
    t = empty(at, rot, size)
    ball("maraca", (0, 0, 0.75), (0.34, 0.34, 0.44), vivo(color, 0.5)).parent = t
    lathe("fascia", [(0.33, 0.7), (0.36, 0.7), (0.36, 0.82), (0.33, 0.82), (0.33, 0.7)], luce(MAGENTA), parent=t)
    tube("manico", [(0, 0, -0.4, 0.08), (0, 0, 0.4, 0.08)], vivo("ff8a3a", 0.3), per=2).parent = t


def card_22():
    """Blafozilla il Ballerino: due passi a destra, due passi a destra, due passi a destra."""
    pista("corallo", crowd=2, palla_=(0.2, 3.2, 7.3, 0.9), beams=((-4.2, 0.6), (4.4, 0.6)))
    yield
    with posed((-0.2, 0, 0), (0, 9, 0)):
        granchio("giallo", right=(1.85, -0.9, 3.4, "chela", 70), left=(-1.85, -0.9, 3.0, "chela", 110), mouth="riso", claw=0.95, stance=0.95, belly="corallo", open_=0.6)
        maraca((2.2, -1.1, 4.2), (0, 18, 0))
        maraca((-2.25, -1.1, 3.8), (0, -22, 0), color=CIANO)
    archi((2.45, -1.3, 5.0), 0.75, ((-40, 30), (150, 215)), GIALLO)
    archi((-2.45, -1.3, 4.6), 0.75, ((-40, 30), (150, 215)), CIANO)
    righe(((-2.6, 0.5, -1.9, 0.5), (-2.7, 0.9, -2.1, 0.9)))
    return view((0.1, 0, 2.8), 57)


def card_23():
    """Blabrax del Privé: la lista ce l'ha a memoria. È vuota."""
    prive("4a2aa0", rope=((-2.7, -1.6), (-0.9, -2.0), (0.9, -2.0), (2.7, -1.6)), carpet=None)
    yield
    squalo("notte", w=1.35, h=4.7, right=(0.75, -1.6, 2.35, "moncone"), left=(-0.75, -1.65, 2.6, "moncone"), mouth="muso", open_=0.4, tilt=16, belly="ciano")
    papillon((0, -1.35, 2.98), 0.95)
    tube("auricolare", [(1.0, -0.6, 3.9, 0.04), (1.25, -0.6, 3.5, 0.04), (1.05, -0.7, 3.2, 0.04), (1.25, -0.6, 2.9, 0.04)], luce("d8f0ff"), seg=6)
    ball("auricolare", (1.0, -0.65, 3.95), 0.12, vivo(WHITE, 0.5))
    pesciolino((1.55, -2.6, 0.55), 0.85, GIALLO, 15, turn=-1)
    return view((0, 0, 2.9), 70)


def card_24():
    """Cicmbalauro del Privé: niente foto. Va bene, cento foto."""
    prive("7a2a9a", sofa=None, sign=("conchiglia", CIANO, MAGENTA))
    yield
    vongola("magenta", "perla", r=1.75, right=(1.75, -1.5, 2.9, "aperta"), left=(-1.6, -1.6, 1.1, "aperta"), mouth="riso", open_=0.45, tilt=-14, iris="c03ab0")
    ball("perla", (0.05, -1.55, 0.75), 0.36, vivo("f4f0ff", 1.0, keep=0.1))
    for s in (-1, 1):
        for i in range(3):
            a = math.radians(90 - s * (28 + i * 20))
            c = V((s * 0.42, -1.22, 1.75))
            tube("ciglia", [(*(c + V((math.cos(a), 0, math.sin(a))) * 0.34), 0.05), (*(c + V((math.cos(a), -0.1, math.sin(a))) * 0.62), 0.015)], vivo(INK), per=2, seg=6)
    scintille(((-2.0, -1.6, 4.9, 0.8), (2.1, -1.6, 5.2, 0.65), (2.2, -1.8, 0.9, 0.55), (-2.2, -1.6, 2.5, 0.45)), "ffffff")
    return view((0, 0, 2.6), 74)


def card_25():
    """Frombapone del Lento delle Tre: si abbraccia da solo, e gliene avanzano sei."""
    lento("viola", moon=(0, 4.4, 3.0), hearts=((2.4, 7.4, 0.9), (2.9, 5.9, 0.5)))
    yield
    with posed((0, 0, 0), (0, -9, 0)):
        polpo("corallo", h=0.4, up=(), down=6, open_="dorme", mouth="riso")
        for s in (-1, 1):
            for z, r in ((2.05, 0.24), (1.45, 0.21)):
                q = [(s * 0.7, -0.2, z + 0.25, r), (s * 1.3, -0.75, z - 0.05, r), (s * 0.45, -1.3, z - 0.12 + s * 0.1, r * 0.9), (-s * 0.55, -1.25, z + 0.02 + s * 0.1, r * 0.6), (-s * 0.85, -1.15, z + 0.2 + s * 0.1, r * 0.25)]
                o = tube("abbraccio", q, k.skin("abbraccio", 0.5, "ff7c6c"))
                k.paint(o.data, lambda p, n: mix(rgb("b02a68"), rgb("ff7c6c"), step(-0.6, 0.4, n.z)))
    cuori([(1.7, -1.2, 4.7, 0.6), (2.15, -1.2, 5.5, 0.4), (-1.8, -1.2, 5.0, 0.45)])
    return view((0, 0, 2.8), 72)


def card_26():
    """Morfoldo lo Squamoso: quando si spengono le luci, resta lui."""
    pista("notte", crowd=6, palla_=None, sign=((0, 4.9, 7.4), VIOLA, 1.1, "onda", CIANO))
    yield
    tones = [rgb(c) for c in (CIANO, MAGENTA, GIALLO, VIOLA, ACQUA, "ff7c6c")]

    def mosaico(p, n):
        row = math.floor(p.z / 0.34)
        u = p.x / 0.42 + 0.5 * (row % 2)
        f, g = u % 1, (p.z / 0.34) % 1
        if min(f, 1 - f) < 0.1 or min(g, 1 - g) < 0.12:
            return rgb("241a60")
        return tones[(int(math.floor(u)) * 5 + row * 3) % 6]
    with posed((0, 0, 0), (0, -10, 0)):
        pesce("viola", "giallo", w=1.35, h=3.7, belly=None, pattern=lambda p, n: mosaico(p, n) if p.z < 2.15 or p.z > 3.05 else None, right=(1.85, -0.6, 3.7, "pinna"), left=(-1.8, -0.7, 1.5, "pinna"), mouth="riso", open_=0.8)
    scintille(((1.6, -1.4, 1.6, 0.4), (-1.7, -1.4, 3.9, 0.45)))
    return view((0, 0, 2.7), 74)


def card_27():
    """Mortorello della Fossa delle Marianne: quando si fulmina la lampadina, qui te ne accorgi."""
    fossa(seed=5, vents=False, lights=30)
    yield
    rana("acqua", fins="viola", lure=None, right=(1.55, -1.1, 3.55, "presa"), left=(-1.9, -1.1, 2.3, "presa"), mouth="denti", look=(0.15, -1, 0.9), eyes=((-0.55, 2.45, 0.34), (0.55, 2.45, 0.34)))
    m = vivo("62ffc0", 0.4)
    tube("canna", [(0, -0.1, 2.95, 0.11), (0.05, 0, 4.4, 0.08), (0.6, -0.7, 5.3, 0.07), (1.15, -1.2, 5.0, 0.06)], m)
    lathe("portalampada", [(0, 0), (0.17, 0), (0.17, 0.3), (0, 0.34)], vivo("c8d0f0", 0.8), (1.2, -1.25, 4.68))
    for x, z, on in ((1.55, 4.1, 1), (-2.0, 2.85, 0)):
        ball("lampadina", (x, -1.35, z), 0.24, luce("fff6b0") if on else vivo("6a6a98", 0.8))
        lathe("vite", [(0, 0), (0.12, 0), (0.12, 0.16), (0, 0.16)], vivo("c8d0f0", 0.8), (x, -1.35, z + 0.2 if on else z - 0.36))
    strokes((1.55, -1.5, 4.1), range(-90, 60, 45), 0.36, 0.55, GIALLO)
    return view((0, 0, 2.9), 70)


def card_28():
    """Spelapone della Bolla: in equilibrio dalle undici. Scendere è un altro discorso."""
    stanza_bolle("viola", (-2.7, 2.8), n=14, seed=8)
    yield
    r = 1.35
    ball("bollona", (0, -0.1, r), r, k.toon("bollona", "1c4a90", line=CIANO, shine=0.5))
    cerchio((0, -1.5, r), r * 0.74, "d8f6ff", 0.06, (115, 155))
    with posed((0, 0, 2.05), (0, 6, 0), 0.9):
        stella("magenta", "giallo", arms=(90, 10, 170, -72, 252), mouth="oh", open_=1.0, look=(0, -1, -0.6))
    archi((0, -1.2, 4.1), 2.3, ((-8, 14), (166, 188)), GIALLO)
    archi((0, -1.6, r), 1.6, ((200, 235), (-55, -20)), CIANO)
    return view((0, 0, 3.1), 70)


def card_29():
    """Morbirello Fuori dal Branco: gli altri vanno a destra. Lui, in alto."""
    fondale(way=1, rows=((3.4, 5), (2.5, 5), (1.6, 4)), colors=("blu", "ciano"), ship=True)
    yield
    with posed((-0.1, -0.5, 1.7), (0, -8, 0), 0.92):
        palla("corallo", "giallo", z=1.6, r=1.35, right=(1.35, -0.9, 3.0, "presa"), left=(-1.95, -0.7, 2.0, "pinna"), mouth="oh", open_=1.0, look=(0.2, -1, -0.7), fins="ciano")
    for x, z, c in ((0.0, 6.0, MAGENTA), (0.9, 6.3, CIANO), (1.7, 5.7, GIALLO)):
        ball("palloncino", (x, -0.9, z), (0.44, 0.4, 0.54), vivo(c, 0.9))
        tube("spago", [(x, -0.9, z - 0.5, 0.02), (0.75, -1.35, 4.55, 0.02)], luce("d8f0ff"), per=2, seg=6)
    righe(((-1.4, 1.2, -1.4, 0.4), (-0.4, 0.9, -0.4, 0.1), (0.7, 1.1, 0.7, 0.3)))
    return view((0.1, 0, 3.4), 70)


def card_30():
    """Plombarello della Fossa delle Marianne: niente riscaldamento, ma il camino sì."""
    fossa(seed=7, vents=False)
    yield
    lathe("camino", [(0, 0.75), (0.35, 0.75), (0.45, 0.55), (0.55, 0.35), (0.9, 0), (0, 0)], vivo("6a4ab8", 0.2), (0.0, -2.1, 0), seg=10)
    ball("brace", (0, -2.1, 0.76), (0.32, 0.32, 0.1), luce("ff8a4a"))
    ball("scoglio", (0, 0.5, 0), (2.3, 1.3, 1.0), flat("4a4ab0"))
    with posed((0, 0.4, 1.0), (0, 0, 0), 1.05):
        paguro("corallo", "acqua", right=(1.35, -1.9, 1.7, "chela", 120), left=(-1.35, -1.9, 1.7, "chela", 60), open_=0.4, mouth="riso", stalk=1.5)
    tube("bastoncino", [(1.45, -2.2, 2.5, 0.04), (0.3, -2.4, 1.35, 0.04)], vivo(GOLD), per=2, seg=6)
    ball("caramella", (0.22, -2.42, 1.3), (0.22, 0.18, 0.18), vivo(WHITE, 0.3))
    return view((0, 0, 2.8), 70)


def card_31():
    """Ribidorso Fuori dal Branco: il branco è andato avanti. Lui aspetta che spiova."""
    fondale(way=1, rows=((8.4, 5), (7.5, 6)), seed=3, ship=False)
    yield
    set_par.block("valigia", (0, 0.1, 0.55), (1.15, 0.5, 0.55), vivo("ff8a4a", 0.4), n=6)
    for x in (-0.6, 0.6):
        box("cinghia", (0.16, 1.08, 1.14), vivo(GIALLO, 0.3), (x, 0.1, 0.55), bevel=0.03)
    with posed((0, 0.1, 0.75), (0, 0, 0), 0.82):
        calamaro("ciano", "viola", right=(1.35, -1.0, 2.6, "presa"), left=(-1.7, -0.8, 1.2, "tent"), mouth="muso", open_=0.5, tilt=12, look=(-0.4, -1, 0.1))
    umbrella((1.0, -0.85, 4.75), (0, 4, 0), MAGENTA, 1.2)
    bollicine(5, 10, x=(-2.4, 2.4), y=(-1.2, -0.6), z=(5.9, 6.8), r=(0.06, 0.13))
    return view((0.1, 0, 3.0), 70)


def card_32():
    """Cicrurello il Pinnato: dove passa lui, i cappelli decollano."""
    pista("magenta", crowd=4)
    yield
    fan((0.8, 0.15, 1.9), 12, 2.0, 120, "giallo", MAGENTA, n=7, wave=0.05)
    fan((-0.8, 0.15, 1.9), 168, 2.0, 120, "giallo", MAGENTA, n=7, wave=0.05)
    pesce("viola", "giallo", w=1.1, h=3.4, crest=1.5, mouth="ghigno", open_=0.5, tilt=-10)
    with posed((1.5, -1.2, 5.1), (0, 28, 0)):
        cilindro((0, 0, 0), 0.62, color="3a8ad8")
    righe(((-1.9, 4.2, -1.5, 5.0), (-2.4, 3.9, -2.2, 4.8), (1.1, 4.1, 1.3, 4.7), (2.2, 4.0, 2.4, 4.6)))
    return view((0, 0, 2.9), 64)


def card_33():
    """Ploccoldo del Privé: divano da tre posti, tutti suoi. Anche i braccioli."""
    prive("3a2a9a", sofa=((0, 0.9, 0), 4.8, "2a5ac0"), rope=None, sign=("stella", GIALLO, CIANO))
    yield
    with posed((0, -0.1, 0.85), (0, 0, 0), (1.12, 1, 0.95)):
        blob("corallo", "ghigno", right=(1.75, -1.1, 1.9, "presa"), left=(-1.85, -1.0, 1.5, "pinna"), open_=0.35, fins="giallo", sag=1.1)
    bibita((1.96, -1.35, 2.6), ACQUA, 0.9)
    for x in (-1.2, -0.3, 0.6):
        bibita((x, -2.0, 0), (MAGENTA, GIALLO, CIANO)[int(x + 1.3)], 0.8, (0, 0, 30 * x), ombrellino=False)
    return view((0, 0, 2.7), 68)


def card_34():
    """Trumbabrax Senza Lisca: senza fianchi l'hula hoop è una questione di fede."""
    pista("blu", crowd=3, palla_=(-2.0, 3.2, 7.1, 0.8))
    yield
    with posed((0, 0, 0.35), (0, -9, 0)):
        medusa("magenta", "giallo", z=3.3, r=1.35, mouth="riso", right=(1.95, -0.5, 4.3, "tent"), left=(-1.95, -0.5, 4.3, "tent"), long=2.9, open_=0.6)
    for z, r, a, c in ((2.35, 1.6, 10, CIANO), (1.75, 1.35, -12, GIALLO), (1.2, 1.1, 8, ACQUA)):
        pts = [(math.cos(q) * r, math.sin(q) * r * 0.8, z + math.cos(q) * r * math.sin(math.radians(a))) for q in (math.tau * i / 32 for i in range(33))]
        neon(pts, c, 0.075, per=2)
    return view((-0.15, 0, 2.95), 66)


def card_35():
    """Rigadorso del Privé: cercava un posto fresco. Il cameriere cercava il ghiaccio."""
    prive("7a2a9a", sign=None, rope=((-3.0, 1.8), (-1.0, 2.2), (1.0, 2.2), (3.0, 1.8)))
    yield
    lathe("secchiello", [(0, 0), (0.75, 0), (0.85, 0.15), (1.3, 1.75), (1.4, 1.8), (1.4, 1.95), (1.2, 1.95), (1.1, 1.5), (0, 1.5)], vivo("c8d0f8", 0.9, keep=0.45), (0, -0.4, 0))
    for s in (-1, 1):
        cerchio((s * 1.42, -0.5, 1.45), 0.22, "d8e4ff", 0.06)
    rng = random.Random(4)
    for i in range(11):
        box("cubetto", (0.42, 0.42, 0.42), vivo("9ae4ff", 0.9, keep=0.35), (rng.uniform(-0.95, 0.95), -0.4 + rng.uniform(-0.75, 0.4), 1.85 + rng.uniform(0, 0.15)), [rng.uniform(0, 90) for _ in range(3)], bevel=0.06)
    murena([(0.5, -0.1, 0.9, 0.4), (0.7, -0.1, 2.4, 0.5), (0.1, -0.2, 3.3, 0.55), (-0.3, -0.4, 4.1, 0.6)], "giallo", "viola", mouth="ghigno", head=0.9, open_=0.5, tilt=-10)
    cilindro((-0.3, -0.5, 4.85), 0.55, (4, -8, 0), "8a3ac8", CIANO)
    box("cubetto", (0.4, 0.4, 0.4), vivo("9ae4ff", 0.9, keep=0.35), (1.6, -1.6, 0.2), (20, 10, 30), bevel=0.06)
    return view((0, 0, 2.85), 72)


def card_36():
    """Spembazilla della Bolla: il bagno era libero. Era."""
    bagno("magenta", mirror=0.0)
    yield
    with posed((0, 0.1, 1.05), (0, 0, 0)):
        rana("ciano", fins="viola", mouth="riso", lure=(-1.3, -1.4, 3.6), legs=False, open_=0.35, tilt=-6, right=(1.9, -1.0, 3.1, "presa"), teeth=False)
    lathe("vasca", [(0, 0), (1.4, 0), (1.95, 0.5), (2.2, 1.45), (2.35, 1.5), (2.3, 1.62), (2.05, 1.55), (0, 1.3)], vivo("ffb0e0", 0.7, keep=0.35), (0, -0.4, 0.15)).scale = (1, 0.72, 1)
    for x in (-1.3, 1.3):
        ball("piede", (x, -1.2, 0.14), (0.25, 0.25, 0.2), vivo(GOLD, 0.8))
    rng = random.Random(9)
    for i in range(22):
        x = -2.05 + i * 0.195
        ball("schiuma", (x, -1.65 + abs(x) * 0.28 + rng.uniform(-0.1, 0.1), 1.75 + rng.uniform(-0.05, 0.12)), rng.uniform(0.2, 0.33), vivo("dff0ff", 0.4, keep=0.15))
    tube("spazzola", [(1.85, -1.3, 3.6, 0.06), (2.15, -1.3, 5.0, 0.06)], vivo(GOLD, 0.4), per=2)
    ball("setole", (2.2, -1.35, 5.15), (0.24, 0.24, 0.32), vivo(GIALLO, 0.1))
    bolle([(-1.9, -1.4, 2.6, 0.22), (-2.2, -1.2, 3.3, 0.15), (1.2, -1.5, 2.3, 0.14), (0.4, -1.4, 5.3, 0.2), (1.1, -1.3, 4.7, 0.13)])
    return view((0, 0, 2.9), 66)


def card_37():
    """Gruforello il Pinnato: le pinne ce le ha già. Ma queste sono da sera."""
    guardaroba("viola", rows=(7.2,))
    yield
    with posed((0, 0, 0.2), (0, -4, 0)):
        squalo("ciano", feet=False, h=4.1, right=(1.65, -1.0, 3.5, "pinna"), left=(-1.6, -1.1, 1.9, "pinna"), mouth="riso", open_=0.7)
        for x in (-0.5, 0.5):
            tube("gamba", [(x, -0.1, 0.3, 0.2), (x * 0.8, 0, 0.95, 0.24)], vivo("5cecff", 0.4), per=2)
    for s in (-1, 1):
        with posed((s * 0.45, -0.6, 0.55), (0, 0, 0)):
            fan((0, 0, 0), 270 + s * 66, 1.7, 44, "giallo", MAGENTA, n=3, dip=0.08)
        ball("scarpetta", (s * 0.52, -0.35, 0.45), (0.3, 0.42, 0.24), vivo(MAGENTA, 0.5))
    papillon((0, -1.02, 2.25), 0.85, MAGENTA)
    return view((0, 0, 2.6), 70)


def card_38():
    """Blarutto lo Squamoso: stira le squame. Con lui dentro."""
    guardaroba("acqua", clear=1.9)
    yield
    with posed((0, 0.2, 0), (0, 0, 0)):
        pesce("rosa", "ciano", w=1.25, h=3.6, belly=None, pattern=squame("c8509c"), right=(1.6, -1.35, 1.95, "presa"), left=(-1.7, -0.8, 2.9, "pinna"), mouth="boh", look=(0.4, -1, -0.5), open_=0.7)
    with posed((0.95, -1.75, 1.4), (0, -14, 0), 1.15):
        set_par.block("ferro", (0, 0, 0), (0.62, 0.3, 0.2), vivo(CIANO, 0.7), n=4, taper=0.35)
        box("piastra", (1.3, 0.62, 0.09), vivo("e0e8ff", 0.9), (0, 0, -0.22), bevel=0.04)
        tube("manico", [(-0.35, 0, 0.15, 0.08), (-0.35, 0, 0.45, 0.09), (0.35, 0, 0.45, 0.09), (0.4, 0, 0.15, 0.08)], vivo(MAGENTA, 0.5))
    for x, z in ((0.1, 1.7), (1.95, 0.75), (2.15, 1.15)):
        neon([(x, -1.9, z), (x + 0.1, -1.9, z + 0.16), (x - 0.04, -1.9, z + 0.32), (x + 0.08, -1.9, z + 0.5)], "e8f4ff", 0.04)
    tube("filo", [(1.5, -1.6, 1.75, 0.04), (2.1, -1.4, 1.3, 0.04), (1.8, -1.4, 0.5, 0.04), (2.6, -1.0, 0.05, 0.04), (4, -1, 0.05, 0.04)], vivo(GIALLO, 0.3))
    return view((0, 0, 2.65), 74)


def rosa(at, rot=(0, 0, 0), size=1.0, color=RED):
    """Una rosa: il gambo va in giù."""
    t = empty(at, rot, size)
    tube("gambo", [(0, 0, -1.5, 0.045), (0.05, 0, -0.7, 0.045), (0, 0, 0, 0.05)], vivo("4ae08a", 0.2)).parent = t
    for i in range(5):
        a = i * math.tau / 5
        ball("petalo", (math.cos(a) * 0.17, math.sin(a) * 0.17, 0.14), (0.2, 0.2, 0.22), vivo(color, 0.3)).parent = t
    ball("petalo", (0, -0.05, 0.27), (0.15, 0.15, 0.15), vivo("ff8aa0", 0.3)).parent = t
    ball("foglia", (0.22, 0, -0.7), (0.22, 0.05, 0.1), vivo("4ae08a", 0.2), (0, -30, 0)).parent = t


def card_39():
    """Brontonocchio del Lento delle Tre: la luce soffusa se la porta da casa."""
    lento("corallo", hearts=((2.5, 6.0, 0.7), (-2.7, 5.4, 0.5)), moon=(0, 4.9, 2.9))
    yield
    rana("magenta", fins="arancio", lure=(-0.9, -1.5, 4.3), glow="ffb0c8", mouth="ghigno", open_=0.4, tilt=-14, right=(1.75, -1.5, 2.1, "presa"), left=(-1.75, -1.3, 1.6, "aperta"), teeth=False)
    rosa((1.78, -1.75, 3.35), (0, 6, 0), 1.15)
    cuori([(-1.7, -1.3, 4.9, 0.4), (-0.3, -1.3, 5.3, 0.32)])
    return view((0, 0, 2.8), 74)


def card_40():
    """Blagnac della Pista Allagata: ultimo giro. Si salpa dal lato console."""
    allagata(0.7, tone="acqua", water="0c4a86", seed=9, duck=((2.5, 3.4),), palla_=(-1.7, 3.2, 7.2, 0.8), leak=2.7)
    yield
    with posed((0, 0, 0.75), (0, -7, 0)):
        vongola("arancio", "perla", legs=False, r=1.9, right=(1.7, -1.3, 1.8, "presa"), left=(-1.7, -1.3, 1.8, "presa"), mouth="urlo", open_=0.8, body=1.0)
        for s in (-1, 1):
            with posed((s * 1.75, -1.55, 1.75), (0, s * 32, 0)):
                tube("remo", [(0, 0, 0.9, 0.06), (0, 0, -1.5, 0.06)], vivo(GOLD, 0.4), per=2)
                ball("pala", (0, 0, -1.75), (0.24, 0.07, 0.5), vivo(MAGENTA, 0.4))
    cilindro((-0.3, -0.35, 2.78), 0.5, (0, -10, 0), "3a6ae8", GIALLO)
    cerchi_acqua(0, -0.3, 0.72, 2.0, 2)
    return view((0, 0, 2.6), 62)


def card_41():
    """Frombarello del Privé: cinque braccia, cinque poggioli. Coincidenze."""
    prive("8a2a5a", sofa=((0, 0.7, 0), 5.0, "6a3ad0", (0, 0, 0), 0.7), rope=None, sign=("corona", GOLD, CIANO), z=7.0)
    yield
    with posed((0, -0.1, 0.35), (-8, 0, 0)):
        stella("giallo", "corallo", arms=(90, 14, 166, -38, 218), r=2.1, mouth="ghigno", eyes=((-0.34, 0.24, 0.3), (0.34, 0.24, 0.3)))
        occhiali((0, -0.86, 2.48), 0.82, color=CIANO)
    for i in range(9):
        a = math.pi * (0.08 + 0.84 * i / 8)
        ball("maglia", (math.cos(a) * 0.68, -0.82, 1.72 - math.sin(a) * 0.45), 0.11, vivo(GOLD, 0.9))
    disegno((0, -1.05, 1.15), CIANO, 0.24, "stella")
    return view((0, 0, 2.75), 66)


def card_42():
    """Zumlabrax della Bolla: qui sotto si è portato l'aria da casa."""
    pista("acqua", crowd=5, sign=((-2.3, 4.9, 7.0), MAGENTA, 0.8, "freccia"))
    yield
    granchio("viola", right=(1.75, -0.9, 2.3, "chela", 75), left=(-1.8, -0.9, 2.9, "chela", 100), mouth="oh", claw=0.9, stance=0.92, belly="giallo", open_=1.0)
    lathe("collare", [(1.02, 0), (1.18, 0), (1.18, 0.2), (1.02, 0.2), (1.02, 0)], vivo("d0d8ff", 0.9), (0, -0.4, 2.1))
    bollone((0, -1.6, 3.3), 1.35, CIANO, 0.06)
    tube("tubo", [(1.0, -0.4, 2.2, 0.1), (1.5, 0.3, 2.6, 0.1), (1.6, 0.8, 1.6, 0.1)], vivo(GIALLO, 0.5))
    lathe("bombola", [(0, 0), (0.4, 0), (0.45, 0.2), (0.45, 1.3), (0.2, 1.6), (0, 1.6)], vivo(RED, 0.7), (1.55, 0.9, 0.9))
    gocce([(-0.9, -1.8, 4.9), (0.95, -1.8, 4.8)], 0.8)
    return view((0, 0, 2.7), 66)


def card_43():
    """Blambatto Senza Lisca: balla lui o balla la cassa? Sì."""
    dietro_console("magenta", seed=5)
    yield
    cassa((0, -0.3, 0), 2.1, 2.9, "5a48c8", CIANO)
    with posed((0, -0.2, 2.1), (0, 0, 0), 0.92):
        blob("acqua", "urlo", w=0.95, open_=1.0, right=(1.75, -0.8, 2.7, "pinna"), left=(-1.75, -0.8, 2.7, "pinna"), nose=False, fins="magenta", sag=0.85)
    for s in (-1, 1):
        for i in range(3):
            neon([(s * (1.6 + i * 0.28), -1.2, 2.2 + j * 0.24 + 0.1 * i) if j % 2 else (s * (1.75 + i * 0.28), -1.2, 2.2 + j * 0.24 + 0.1 * i) for j in range(5)], (CIANO, ACQUA, MAGENTA)[i], 0.045)
    waves((0, -1.4, 0.7), 180, 2, 1.25, 0.3, 0.45, CIANO)
    waves((0, -1.4, 0.7), 0, 2, 1.25, 0.3, 0.45, CIANO)
    return view((0, 0, 2.9), 70)


def tromba(at, rot=(0, 0, 0), size=1.0):
    """Una tromba d'ottone: il bocchino in `at`, la campana verso -x."""
    t = empty(at, rot, size)
    m = vivo(GOLD, 0.9)
    tube("canna", [(0, 0, 0, 0.07), (-1.3, 0, 0, 0.08)], m, per=2).parent = t
    tube("giro", [(-0.4, 0, 0, 0.06), (-0.3, 0, -0.42, 0.06), (-1.0, 0, -0.42, 0.06), (-1.0, 0, 0, 0.06)], m).parent = t
    lathe("campana", [(0, 0), (0.09, 0), (0.16, 0.35), (0.34, 0.62), (0.56, 0.75), (0.5, 0.75), (0, 0.4)], m, (-1.25, 0, 0), (0, -90, 0), parent=t)
    for i in range(3):
        tube("pistone", [(-0.55 - i * 0.16, 0, -0.2, 0.06), (-0.55 - i * 0.16, 0, 0.26, 0.05)], vivo("f0f4ff", 0.8), per=2, seg=8).parent = t


def card_44():
    """Pattognac della Bolla: assolo in si bemolle. Anzi, in bolla."""
    palco("viola", spot="2a2470", curtain="5a2aa0")
    yield
    with posed((0.75, 0, 0), (0, 5, -14)):
        pesce("arancio", "ciano", w=1.15, h=3.6, mouth="oh", open_="dorme", right=(1.3, -1.2, 1.4, "pinna"), left=(-1.0, -1.7, 2.05, "presa"))
    tromba((0.32, -1.45, 2.0), (0, 14, -14), 1.05)
    bolle([(-2.0, -1.5, 3.0, 0.3), (-1.55, -1.4, 3.75, 0.24), (-2.2, -1.3, 4.3, 0.36), (-1.5, -1.3, 5.0, 0.28), (-0.7, -1.2, 5.5, 0.4), (-2.0, -1.2, 5.7, 0.2)])
    note(((0.4, -1.2, 5.1, -8, 0.7),), CIANO)
    return view((0, 0, 2.9), 72)


def card_45():
    """Zumzzignac il Pinnato: l'aria condizionata si è presentata a mezzanotte."""
    pista("viola", crowd=0, palla_=(-1.9, 3.4, 7.3, 0.75))
    folla(8, (-3.4, -2.0, -0.5, 1.0, 2.4, 3.6), 2.6, "3a34a0", (1.5, 2.0))
    yield
    with posed((0, -0.4, 1.95), (0, -16, 0)):
        razza("ciano", mouth="riso", flap=20, z=1.9, wide=1.05, tail=((0, 0.1, 0.5, 0.18), (0.5, 0.2, -0.3, 0.12), (1.3, 0.2, -0.6, 0.07), (2.1, 0.2, -0.4, 0.03)), look=(0.2, -1, -0.5), open_=0.75, belly="perla")
    righe(((-2.2, 2.4, -1.3, 2.6), (-2.4, 1.9, -1.4, 2.15), (0.9, 2.2, 1.7, 2.45)))
    return view((-0.2, 0, 3.0), 60)


def card_46():
    """Buzzibrax del Privé: porta da bere a tutti. Sperando che nessuno ordini l'antipasto."""
    prive("4a2aa0", rope=None, sign=("bibita", CIANO, MAGENTA))
    for x, c in ((-2.9, "8a2a9a"), (2.9, "2a6ab0")):
        divano((x, 3.2, 0), 2.6, c, keep=0.8)
    yield
    with posed((-0.35, 0, 0), (0, -4, 0)):
        gambero("corallo", "giallo", right=(1.75, -1.1, 3.6, "presa"), left=(-1.45, -1.0, 1.9, "chela", 200), mouth="boh", look=(0.6, -1, 0.2), claw=0.9, whisk=0.75)
        papillon((0, -0.9, 2.72), 0.75, CIANO)
    lathe("vassoio", [(0, 0), (1.05, 0), (1.12, 0.12), (1.05, 0.12), (0, 0.06)], vivo("d0d8ff", 0.9), (1.45, -1.3, 3.95), (0, -4, 0))
    for x, y, c in ((0.95, -1.5, GIALLO), (1.5, -1.75, MAGENTA), (2.0, -1.4, ACQUA)):
        bibita((x, y, 4.05), c, 0.85, straw=False, kind="coppa" if c == MAGENTA else "alta")
    gocce([(-1.15, -1.2, 4.3)], 0.9)
    return view((0, 0, 2.85), 62)


def card_47():
    """Rilaldo del Lento delle Tre: attento ai piedi. Cioè alle pinne. Cioè ai denti."""
    lento("blu", clock=(-2.2, 7.4), hearts=((2.3, 7.5, 0.8), (2.8, 6.2, 0.45)))
    yield
    with posed((0.2, 0.2, 0), (0, 7, 0)):
        squalo("viola", h=4.7, w=1.25, right=(0.95, -1.85, 1.6, "moncone"), left=(-1.0, -1.85, 1.9, "moncone"), mouth="riso", open_=0.3, tilt=-10, look=(-0.1, -1, -0.7))
    with posed((-0.05, -1.75, 0.55), (0, -7, 0), 0.5):
        pesce("giallo", "corallo", h=3.4, w=1.1, open_="dorme", mouth="riso", right=(1.5, -0.4, 2.3, "pinna"), left=(-1.5, -0.4, 2.0, "pinna"))
    cuori([(-1.2, -1.9, 3.2, 0.35), (1.5, -1.6, 3.4, 0.4), (-1.8, -1.6, 4.3, 0.5)])
    return view((0.05, 0, 2.95), 74)


def card_48():
    """Cicnelauro del Lento delle Tre: lui conduce. Anche lui."""
    lento("magenta", clock=(0, 7.6), hearts=(), moon=(0, 3.6, 2.7))
    yield
    with posed((1.35, 0, 0), (0, 0, 0), 0.92):
        cavalluccio("ciano", "viola", side=-1, open_=0.35, mouth=None, look=(-0.6, -1, 0), left=(-0.95, -0.9, 2.0, "pinna"))
    with posed((-1.35, 0, 0), (0, 0, 0), 0.92):
        cavalluccio("magenta", "giallo", side=1, open_=0.35, mouth=None, look=(0.6, -1, 0), right=(0.95, -0.9, 2.3, "pinna"))
    heart((0, -1.4, 4.75), 1.0, "ff4a7a")
    return view((0, 0, 2.9), 68)


def card_49():
    """Burupone lo Squamoso: un faretto su di lui e la sala è servita."""
    pista("notte", crowd=2, palla_=None)
    rng = random.Random(3)
    for i, a in enumerate((8, 32, 58, 84, 112, 140, 168)):
        q = math.radians(a)
        fascio((0, 2.6), (math.cos(q) * 9, 2.6 + math.sin(q) * 9), 0.1, 0.75, ("2a7a9a", "8a2a8a", "8a7a2a", "2a8a6a")[i % 4], 3.2 - i * 0.01)
    yield
    tones = [rgb(c) for c in ("dff4ff", "8ad8ff", "ffc0f0", "a8a0ff", "6a78e0")]

    def specchietti(p, n):
        row = math.floor(p.z / 0.27)
        u = math.atan2(p.x, -p.y) * 4.2 + 0.5 * (row % 2)
        f, g = u % 1, (p.z / 0.27) % 1
        if min(f, 1 - f) < 0.09 or min(g, 1 - g) < 0.12:
            return rgb("2a2468")
        return tones[(int(math.floor(u)) * 7 + row * 5) % 5]
    pesce("perla", "ciano", w=1.4, h=3.9, belly=None, deep=0.9, pattern=lambda p, n: specchietti(p, n) if p.z < 2.25 or p.z > 3.2 else None, right=(2.0, -0.6, 3.0, "pinna"), left=(-2.0, -0.6, 3.0, "pinna"), mouth="ghigno", open_=0.55, tilt=-8)
    scintille(((0.9, -1.6, 3.9, 0.5), (-1.0, -1.6, 1.5, 0.45), (1.9, -1.4, 1.2, 0.35)), "ffffff")
    return view((0, 0, 2.8), 70)


def card_50():
    """Bronzzibrax il Pinnato: una pinna per bibita. E ne ha finite due."""
    bar("viola", seed=4, sign=None, rows=3)
    yield
    with posed((0, 0.1, 0.55)):
        pesce("lime", "magenta", w=1.2, h=3.7, right=(1.75, -1.0, 3.6, "presa"), left=(-1.75, -1.0, 3.6, "presa"), more=((1.35, -1.5, 2.0, "presa"), (-1.35, -1.5, 2.0, "presa")), mouth="riso", open_=0.6, eyes="storti", feet=False)
    bancone(w=7)
    for x, z, c, q in ((1.78, 4.15, CIANO, "coppa"), (-1.78, 4.15, MAGENTA, "alta"), (1.4, 2.55, GIALLO, "alta"), (-1.4, 2.55, ACQUA, "coppa")):
        bibita((x, -1.7 if z < 3 else -1.25, z - 0.1), c, 0.95, kind=q, straw=z > 3)
    return view((0, 0, 3.0), 70)


def card_51():
    """Bururello del Lento delle Tre: finalmente qualcuno che lo capisce al tatto."""
    lento("acqua", moon=(0, 4.3, 2.8), clock=(2.3, 7.4), hearts=((-2.5, 7.2, 0.8),), spot="123f5a")
    yield
    with posed((-0.95, 0, 0), (0, 5, 0)):
        riccio("magenta", "giallo", z=1.95, r=1.1, right=(1.25, -1.0, 2.3, "presa"), left=(-1.2, -1.1, 1.3, "aperta"), open_=0.4, look=(0.6, -1, 0), mouth="riso", long=0.85)
    x = 1.3
    lathe("vaso", [(0, 0), (0.5, 0), (0.7, 0.9), (0.8, 0.9), (0.8, 1.1), (0, 1.0)], vivo("ff8a4a", 0.4), (x, -0.4, 0))
    g = vivo("4ae08a", 0.3)
    tube("cactus", [(x, -0.4, 1.0, 0.55), (x, -0.4, 2.6, 0.62), (x, -0.4, 3.5, 0.5)], g)
    tube("cactus", [(x + 0.4, -0.4, 1.9, 0.24), (x + 1.0, -0.4, 2.0, 0.25), (x + 1.05, -0.4, 2.8, 0.22)], g)
    tube("cactus", [(x - 0.3, -0.7, 2.7, 0.24), (x - 0.85, -0.9, 2.75, 0.24), (x - 0.9, -0.9, 3.4, 0.2)], g)
    for i in range(16):
        a, z = i * 2.4, 1.2 + i * 0.16
        d = V((math.sin(a) * 0.9, -0.5, 0.12))
        p = V((x, -0.4, z)) + d * 0.55
        tube("spina", [(*p, 0.035), (*(p + d * 0.28), 0.008)], vivo(WHITE), per=1, seg=6)
    for i in range(5):
        q = i * math.tau / 5
        ball("petalo", (x + math.cos(q) * 0.2, -0.6, 4.1 + math.sin(q) * 0.16), (0.17, 0.12, 0.17), vivo(PINK, 0.3))
    ball("cuore", (x, -0.72, 4.1), 0.12, vivo(GIALLO))
    cuori([(0.15, -1.2, 4.6, 0.5), (0.45, -1.2, 5.4, 0.34)])
    return view((0, 0, 2.75), 66)


def card_52():
    """Gnombamino della Fossa delle Marianne: affitta la sua luce a ore. Letture brevi, sconto."""
    fossa(seed=9, lights=14)
    yield
    with posed((0.35, 0.2, 0.6), (0, 6, 0)):
        medusa("giallo", "arancio", z=3.6, r=1.35, mouth="riso", open_=0.6, look=(-0.35, -1, -0.7), left=(-1.8, -0.7, 2.6, "tent"), right=(1.7, -0.6, 3.6, "tent"), dots="perla", long=2.0)
    with posed((-1.25, -1.5, 0), (0, 0, 14), 0.55):
        pesce("ciano", "magenta", w=1.15, h=3.4, look=(0.2, -1, -0.8), mouth="boh", open_=0.65, right=(0.75, -1.5, 1.1, "presa"), left=(-0.75, -1.5, 1.1, "presa"))
        for s in (-1, 1):
            box("pagina", (0.95, 0.08, 1.25), vivo(WHITE, 0, keep=0.1), (s * 0.45, -1.85, 1.05), (-14, 0, s * -18), bevel=0.02)
            for i in range(3):
                box("riga", (0.6, 0.03, 0.07), flat("6a5ad0"), (s * 0.45, -1.98 + i * 0.05, 0.75 + i * 0.3), (-14, 0, s * -18), bevel=0.01)
    return view((0, 0, 2.95), 72)


def card_53():
    """Blamino del Privé: manicure, uva, ventaglio e bibita. Il servizio è incluso: è lui."""
    prive("8a2a9a", sofa=((0, 0.8, 0), 4.6, "2a8a9a"), rope=None)
    yield
    with posed((0, 0, 0.55)):
        polpo("viola", h=0.15, up=((2.0, -0.8, 3.9, 0), (-2.0, -0.8, 4.0, 0), (2.1, -1.3, 1.9, 0), (-2.0, -1.4, 1.7, 0)), down=4, wide=1.35, mouth="riso", open_=0.35, suck="rosa")
    fan((-2.05, -1.0, 4.45), 105, 1.05, 130, "giallo", MAGENTA, n=7)
    bibita((2.05, -1.0, 4.35), CIANO, 0.9)
    for i, (x, z) in enumerate(((0, 0), (0.24, 0.02), (0.12, -0.2), (0.34, -0.2), (0.0, -0.36), (0.22, -0.4), (0.12, -0.58))):
        ball("acino", (-2.15 + x, -1.75, 2.15 + z), 0.15, vivo("6affa0", 0.7))
    tube("raspo", [(-2.0, -1.7, 2.25, 0.03), (-1.95, -1.6, 2.6, 0.03)], vivo("4ae08a"), per=2, seg=6)
    lathe("smalto", [(0, 0), (0.2, 0), (0.2, 0.36), (0.09, 0.42), (0.09, 0.5), (0, 0.5)], vivo(RED, 0.8), (2.1, -1.6, 2.4))
    lathe("tappo", [(0, 0.5), (0.11, 0.5), (0.07, 0.95), (0, 0.95)], vivo(WHITE, 0.5), (2.1, -1.6, 2.4))
    return view((0, 0, 3.0), 66)


def card_54():
    """Tazzilauro il Pinnato: mezz'ora di pettine, un quarto d'ora di pista."""
    bagno("viola", mirror=None)
    lathe("specchio", [(0, 0), (2.5, 0), (2.5, 0.05), (0, 0.05)], luce("152f66"), (0, 5.3, 4.8), (90, 0, 0), seg=64)
    cerchio((0, 5.2, 4.8), 2.55, GIALLO, 0.07)
    for i in range(12):
        a = i * math.tau / 12
        ball("lampadina", (math.cos(a) * 2.95, 5.2, 4.8 + math.sin(a) * 2.95), 0.15, luce("ffe8a0"))
    yield
    pesce("ciano", "corallo", w=1.15, h=2.9, crest=0, right=(1.5, -1.0, 3.3, "presa"), left=(-1.6, -1.2, 1.9, "presa"), mouth="ghigno", open_=0.45, look=(0.1, -1, 0.3))
    fan((0, 0.05, 2.45), 90, 2.6, 84, "corallo", GIALLO, n=6, oval=0.35)
    with posed((1.4, -1.1, 3.75), (0, -62, 0)):
        box("pettine", (1.5, 0.12, 0.22), vivo(VIOLA, 0.6), bevel=0.05)
        for i in range(9):
            box("dente", (0.07, 0.1, 0.4), vivo(VIOLA, 0.6), (-0.64 + i * 0.16, 0, 0.26), bevel=0.02)
    lathe("lacca", [(0, 0), (0.24, 0), (0.24, 0.75), (0.1, 0.88), (0.1, 1.02), (0, 1.02)], vivo(MAGENTA, 0.8), (-1.65, -1.5, 1.9))
    for i in range(6):
        ball("spruzzo", (-1.5 + 0.12 * i, -1.5, 3.05 + 0.2 * i + 0.1 * (i % 2)), 0.05 + 0.012 * i, luce("e0f0ff"))
    return view((0, 0, 2.75), 74)


def card_55():
    """Morbimino Senza Lisca: è entrato per scommessa. Il barattolo era da mezzo litro."""
    bar("magenta", seed=6, sign=("conchiglia", CIANO, GIALLO), stools=False)
    yield
    bancone((0, -0.8, 0), 7, 1.3, d=1.6)
    z = 1.3
    lathe("barattolo", [(0, 0), (0.95, 0), (1.05, 0.12), (1.05, 1.6), (0.85, 1.85), (0.85, 2.0), (0.95, 2.02), (0.95, 2.14), (0.7, 2.14), (0, 1.9)], vivo("3a78c0", 0.9, keep=0.45), (0, -0.7, z))
    m = k.skin("schiacciato", 0.5, "ff62d6")
    for i, x in enumerate((-0.6, -0.2, 0.22, 0.62)):
        q = [(x, -1.55 - 0.18 * (1 - abs(x)), z + 0.35, 0.06), (x + 0.13, -1.62 - 0.15 * (1 - abs(x)), z + 0.75, 0.12), (x - 0.13, -1.6 - 0.15 * (1 - abs(x)), z + 1.2, 0.13), (x * 0.9 + 0.08, -1.5 - 0.1 * (1 - abs(x)), z + 1.5, 0.1)]
        k.paint(tube("schiacciato", q, m).data, lambda p, n: rgb("ff62d6"))
    parts = [((0, -0.6, z + 3.3), (1.15, 1.05, 1.1)), ((0, -0.65, z + 2.4), (0.86, 0.8, 0.6))]
    t = tentacolo((0.6, -0.9, z + 2.2), (1.75, -1.2, z + 2.9), 0.22)
    u = tentacolo((-0.6, -0.9, z + 2.2), (-1.7, -1.2, z + 1.7), 0.22, lift=0.6)
    bestia(parts, [t, u], "magenta", [(-0.4, z + 2.75, 0.37), (0.4, z + 2.75, 0.37)], bocca("ghigno", 0, z + 2.2, 1.4), open_=0.6)
    ventose(t)
    ventose(u)
    lathe("coperchio", [(0, 0), (0.98, 0), (0.98, 0.25), (0, 0.27)], vivo(GOLD, 0.7), (0.2, -0.7, z + 4.3), (0, 12, 0))
    return view((0, 0, 3.1), 72)


def card_56():
    """Truzzinocchio il Pinnato: l'onda l'ha fatta il DJ. Lui ha portato la tavola."""
    pista("blu", crowd=1, palla_=(2.0, 3.4, 7.2, 0.8))
    yield
    for i, (c, y, h) in enumerate((("1a5ab0", 0.9, 2.3), ("1f7ac8", 0.4, 1.7), ("2a9ad8", -0.1, 1.1))):
        pts = [(-3.4, y, 0.2, 0.25), (-2.2, y, h * 0.55, 0.45), (-0.6, y, h * 0.8, 0.55), (0.9, y, h * 1.05, 0.55), (2.0, y, h * 1.7, 0.5), (2.6, y, h * 2.0, 0.35), (2.1, y - 0.1, h * 2.2, 0.2), (1.6, y - 0.1, h * 2.05, 0.1)]
        tube("onda", pts, vivo(c, 0.6, keep=0.2))
    box("sotto", (7, 0.5, 1.1), vivo("1a5ab0", 0.3, keep=0.2), (0, 0.7, 0.3), (0, -8, 0), bevel=0.2)
    with posed((-0.35, -0.75, 1.55), (0, -16, 0)):
        ball("tavola", (0, 0, 0), (1.9, 0.5, 0.12), vivo(GIALLO, 0.7))
        neon([(-1.7, -0.42, 0.04), (0, -0.52, 0.06), (1.7, -0.42, 0.04)], MAGENTA, 0.04)
        with posed((0, 0, 0.0), (0, 10, -20), 0.92):
            squalo("corallo", h=3.8, w=1.05, right=(1.75, -0.6, 2.6, "pinna"), left=(-1.75, -0.6, 2.9, "pinna"), mouth="urlo", open_=0.9)
    gocce([(1.0, -1.2, 1.3), (1.5, -1.2, 1.9), (-1.9, -1.2, 0.7), (1.9, -1.2, 1.2)], 1.0)
    return view((0, 0, 3.0), 66)


def card_57():
    """Bulabrax della Bolla: giocoliere di bolle. Con le chele. Ingresso libero."""
    palco("acqua", spot="144a5c", curtain="2a6a9a", lights=True)
    yield
    granchio("corallo", right=(1.7, -0.9, 2.7, "chela", 88), left=(-1.7, -0.9, 2.7, "chela", 92), mouth="denti", claw=0.95, stance=0.92, look=(0, -1, 0.9), open_=1.0, belly="giallo")
    bolle([(-1.75, -1.2, 4.15, 0.34), (-1.1, -1.2, 5.2, 0.4), (0.05, -1.2, 5.7, 0.36), (1.2, -1.2, 5.15, 0.3)])
    strokes((1.75, -1.2, 4.15), range(0, 360, 45), 0.24, 0.5, "7fe0ff")
    archi((0, -1.0, 3.7), 1.55, ((128, 142), (100, 115), (62, 78)), GIALLO)
    gocce([(-0.85, -1.4, 3.6)], 0.8)
    return view((0, 0, 2.95), 66)


def card_58():
    """Sgrarunocchio Senza Lisca: ai raggi risulta educato, puntuale e vuoto."""
    coda("viola", sign="conchiglia", rope=None, queue=False, door=-1.0)
    yield
    with posed((-1.2, 0, 0), (0, -5, 0)):
        pesce("giallo", "ciano", w=1.0, h=3.4, bend=-0.4, right=(1.2, -0.9, 1.9, "pinna"), left=(-1.15, -0.9, 2.9, "pinna"), mouth="boh", open_=0.6, look=(0.6, -1, 0.1))
    box("schermo", (2.35, 0.25, 3.7), vivo("6a5ae0", 0.4), (1.45, -0.9, 2.55), bevel=0.12)
    box("lastra", (2.0, 0.3, 3.3), luce("0d2a4a"), (1.45, -0.93, 2.55), bevel=0.04)
    tube("piede", [(1.45, -0.8, 0, 0.12), (1.45, -0.8, 0.9, 0.12)], vivo("b8bce8", 0.8), per=2)
    t = empty((1.45, -1.12, 2.65), (0, -90, 0), 0.95)
    neon([(1.35, 0, 0), (0.95, 0, 0.62), (0.1, 0, 0.72), (-0.7, 0, 0.16), (-1.35, 0, 0.6), (-1.35, 0, -0.6), (-0.7, 0, -0.16), (0.1, 0, -0.72), (0.95, 0, -0.62), (1.35, 0, 0)], CIANO, 0.055, t)
    cerchio((0.75, 0, 0.26), 0.13, CIANO, 0.045, parent=t)
    cerchio((0.75, 0, -0.26), 0.13, CIANO, 0.045, parent=t)
    neon([(1.28, -1.14, 2.75), (1.32, -1.14, 2.98), (1.52, -1.14, 3.0), (1.6, -1.14, 2.8), (1.46, -1.14, 2.6), (1.45, -1.14, 2.4)], GIALLO, 0.055)
    ball("punto", (1.45, -1.14, 2.18), 0.07, luce(GIALLO))
    return view((0, 0, 2.7), 66)


def card_59():
    """Speffo il Ballerino: trentatré giri al minuto, senza fermarsi a pensare."""
    pista("magenta", crowd=2, palla_=(1.9, 3.2, 7.3, 0.8))
    yield
    lathe("disco", [(0, 0), (2.25, 0), (2.25, 0.12), (0, 0.12)], vivo("2a2250", 0.8), (0, 0, 0.02), seg=64)
    for r in (1.2, 1.6, 2.0):
        neon([(math.cos(a) * r, math.sin(a) * r, 0.15) for a in (math.tau * i / 40 for i in range(41))], "6a5ad0", 0.02, per=1)
    with posed((0, 0, 4.05), (0, 192, 0), 0.95):
        stella("acqua", "magenta", arms=(90, 6, 174, -50, 230), at=(0, 2.1), r=2.0, mouth="riso", open_=0.9, bends=(0, 26, 26, 40, 40))
    archi((0, -1.4, 2.6), 2.4, ((20, 55), (200, 235), (110, 140)), GIALLO, 0.06)
    return view((0, 0, 2.7), 68)


def megafono(at, rot=(0, 0, 0), size=1.0, color=GIALLO):
    """Il megafono: la bocca verso -x."""
    t = empty(at, rot, size)
    lathe("megafono", [(0, 0), (0.16, 0), (0.24, 0.5), (0.62, 1.2), (0.66, 1.2), (0.66, 1.3), (0.56, 1.3), (0, 0.6)], vivo(color, 0.5), (0, 0, 0), (0, -90, 0), parent=t)
    lathe("orlo", [(0.6, 1.2), (0.7, 1.2), (0.7, 1.32), (0.6, 1.32), (0.6, 1.2)], luce(MAGENTA), (0, 0, 0), (0, -90, 0), parent=t)
    tube("impugnatura", [(-0.4, 0, -0.2, 0.07), (-0.35, 0, -0.62, 0.08)], vivo("6a5ae0", 0.4), per=2).parent = t


def card_60():
    """Spezziffo Fuori dal Branco: discoteca silenziosa. Non gliel'aveva detto nessuno."""
    pista("viola", crowd=0, palla_=(-1.8, 3.4, 7.4, 0.75))
    for i, (x, z) in enumerate(((-2.4, 5.6), (-1.0, 5.1), (0.4, 5.6), (1.8, 5.1), (-2.6, 1.0), (-2.5, 4.1), (2.6, 3.9))):
        pesciolino((x, 2.0, z), 1.35, "5a70e0", 0, turn=1 if x < 0 else -1)
        cuffie((x + (0.2 if x < 0 else -0.2), 1.75, z + 0.42), 0.42, "c0a8ff", CIANO, wide=0.01, drop=0.95)
    yield
    with posed((0.65, 0, 0), (0, 6, -10)):
        pesce("rosso", "giallo", w=1.2, h=3.6, mouth="gola", open_=0.9, left=(-1.1, -1.6, 1.65, "presa"), right=(1.4, -0.9, 3.4, "pinna"))
    megafono((-0.15, -1.75, 2.05), (0, 12, -8), 1.1)
    waves((-1.6, -1.9, 2.4), 170, 3, 0.35, 0.3, 0.6, GIALLO)
    return view((-0.1, 0, 2.8), 62)


def card_61():
    """Bronfodorso Senza Lisca: era un passo di tango. Adesso è un fiocco."""
    pista("corallo", crowd=6, palla_=(1.9, 3.2, 7.3, 0.8))
    yield
    path = [(2.1, 0.3, 0.3, 0.14), (1.9, 0.2, 1.1, 0.34), (0.6, -0.2, 1.9, 0.45), (-1.0, -0.4, 2.6, 0.48), (-1.7, 0.1, 1.7, 0.48), (-0.9, 0.5, 0.75, 0.48), (0.7, 0.1, 1.0, 0.48), (1.5, -0.7, 2.3, 0.48), (0.6, -0.6, 3.4, 0.5), (-0.3, -0.5, 4.4, 0.58)]
    murena(path, "arancio", "magenta", mouth="boh", head=0.88, look=(0.2, -1, -0.8), open_=0.85, tilt=10)
    for a, r in ((60, 0.9), (95, 0.95), (125, 0.9)):
        q = math.radians(a)
        scintille([(-0.3 + math.cos(q) * r * 1.4, -1.0, 4.6 + math.sin(q) * r, 0.24)], GIALLO)
    return view((0.1, 0, 2.75), 72)


def card_62():
    """Speccognac il Ballerino: tip tap con una coda sola. Solo tip."""
    palco("viola", spot="4a2068", curtain="8a2a80")
    yield
    with posed((0.1, 0, 0), (0, 10, 0)):
        cavalluccio("lime", "viola", right=(1.55, -1.0, 2.9, "presa"), left=(-1.5, -0.7, 3.7, "pinna"), mouth="oh", open_=0.55, tilt=-8)
        cilindro((0.05, 0, 4.6), 0.72, (0, 14, 0), "7a5ae8", MAGENTA)
    tube("bastone", [(1.85, -1.2, 3.35, 0.075), (2.2, -1.25, 0.1, 0.075)], vivo("5a48c8", 0.8), per=2)
    ball("pomolo", (1.84, -1.2, 3.45), 0.17, vivo(GOLD, 0.9))
    ball("puntale", (2.2, -1.25, 0.12), (0.12, 0.12, 0.14), vivo(WHITE, 0.6))
    strokes((0.7, -1.4, 0.15), (15, 50, 90, 130, 165), 0.45, 0.75, GIALLO)
    return view((0.1, 0, 2.7), 72)


def card_63():
    """Frolaldo Fuori dal Branco: dentro erano in dodici, tutti contenti. Lui voleva il balcone."""
    fondale(school=False, seed=4, ship=True)
    yield
    set_par.block("scatoletta", (0, -0.5, 0.75), (2.15, 1.25, 0.75), vivo("8ab4ff", 0.9, keep=0.4), n=5)
    set_par.block("bordo", (0, -0.5, 1.48), (2.25, 1.35, 0.09), vivo("dce6ff", 0.9), n=5)
    neon([(-1.5, -1.8, 0.7), (1.5, -1.8, 0.7)], MAGENTA, 0.06)
    disegno((0, -1.82, 0.72), GIALLO, 0.45, "pesce", CIANO)
    for i in range(6):
        x = -1.7 + i * 0.68
        ball("sardina", (x, -0.75, 1.75), (0.31, 0.5, 0.42), vivo(("7ad8ff", "a8c0ff")[i % 2], 0.6))
        for s in (-1, 1):
            ball("occhio", (x + s * 0.13, -1.2, 1.92), 0.1, luce("ffffff"))
            ball("pupilla", (x + s * 0.13, -1.29, 1.93), 0.05, flat(INK))
        tube("sorriso", [(x - 0.1, -1.24, 1.68, 0.02), (x, -1.26, 1.63, 0.025), (x + 0.1, -1.24, 1.68, 0.02)], vivo("2a2470"), seg=6)
    with posed((0, 0.6, 1.5), (0, 0, 0)):
        tube("coperchio", [(-2.0, 0, 0.1, 0.12), (2.0, 0, 0.1, 0.12)], vivo("8ab4ff", 0.9), per=2)
        lathe("rotolo", [(0, -2.0), (0.42, -2.0), (0.42, 2.0), (0, 2.0)], vivo("8ab4ff", 0.9, keep=0.4), (0, 0, 0.75), (0, 90, 0), seg=28)
    with posed((0.1, 0.4, 2.55), (0, 0, 0), 0.72):
        pesce("corallo", "giallo", w=1.15, h=3.3, right=(1.7, -0.8, 3.0, "pinna"), left=(-1.6, -0.7, 2.4, "pinna"), mouth="riso", open_=0.6)
        occhiali((0, -1.05, 2.42), 1.0, color=MAGENTA, r=0.37)
    return view((0, 0, 2.7), 66)


def boa(points, colors=(MAGENTA, PINK), r=0.27):
    """Un boa di piume lungo i punti (x, y, z)."""
    pts = k.curve([(*p, r) for p in points], 6)
    for i, p in enumerate(pts):
        ball("piuma", (p[0], p[1], p[2] + 0.06 * (-1) ** i), r * (1.0 + 0.15 * (i % 3)), vivo(colors[i % 2], 0.1))


def card_64():
    """Zumfobrax lo Squamoso: le squame erano in saldo. Ne ha prese ottocento."""
    palco("magenta", spot="5a1c5c", curtain="7a2aa0")
    yield
    with posed((-0.25, 0, 0), (0, -6, 10)):
        squalo("viola", h=4.4, w=1.15, belly=None, pattern=lambda p, n: None if p.z > 2.75 or abs(p.x) > 1.3 else (squame("ffe0ff", 0.36)(p, n) or MAGENTA), right=(1.35, -1.55, 2.55, "presa"), left=(-1.75, -0.7, 3.5, "aperta"), mouth="urlo", open_=0.35, tilt=-8, fins="magenta")
        boa([(-2.0, -0.8, 0.8), (-1.6, -0.8, 1.9), (-0.8, -1.15, 1.95), (0.1, -1.3, 1.75), (0.95, -1.1, 1.95), (1.55, -0.7, 1.6), (1.7, -0.6, 0.7)], (GIALLO, "ffb04a"), 0.24)
    microfono((1.15, -2.0, 3.05), (0, 14, 0), 0.95)
    scintille(((-1.0, -1.7, 1.3, 0.35), (0.6, -1.7, 0.9, 0.4), (0.2, -1.8, 1.9, 0.3)), "ffffff")
    return view((0, 0, 2.75), 64)


def card_65():
    """Tambaffo del Lento delle Tre: il disco è finito da un'ora. Il DJ pure."""
    lento("blu", moon=(0, 5.2, 2.6), clock=(-2.2, 7.4), hearts=((2.6, 6.9, 0.7),), spot="1c1f5a")
    yield
    with posed((0.1, 0.4, 0.75), (0, 6, 0), 0.95):
        blob("ciano", "muso", open_="dorme", right=(1.55, -1.7, 0.85, "moncone"), left=(-1.55, -1.8, 0.95, "moncone"), sag=0.9)
        cuffie((0, 0, 3.15), 1.05, pad=MAGENTA, wide=1.15, drop=1.05)
    console((0, -1.9, 0), 4.4, 1.35, sign="onda")
    vinile((-1.75, -2.0, 2.2), 0.55, (0, 0, 0), GIALLO)
    zeds((0.75, -1.5, 4.4), 1.2)
    return view((0, 0, 2.75), 70)


def card_66():
    """Rimbazilla Fuori dal Branco: si è fatta ritirare due volte. Piove, dicono."""
    guardaroba("blu", rows=(7.3,))
    lathe("portaombrelli", [(0, 0), (2.2, 0), (2.3, 1.1), (2.35, 1.15), (2.2, 1.2), (0, 0.6)], vivo("6a5ad8", 0.6, keep=0.45), (0, 1.2, 0)).scale = (1, 0.35, 1)
    for x, c, a in ((-1.9, MAGENTA, -10), (1.95, GIALLO, 8)):
        umbrella((x, 1.2, 3.3), (0, a, 0), c, 0.95)
        lathe("punta", [(0, 0), (0.07, 0), (0, 0.3)], vivo("d8e0ff"), (x + math.sin(math.radians(a)), 1.2, 4.2))
    yield
    with posed((0, -0.5, 0.35), (0, 0, 0), 0.9):
        medusa("ciano", "viola", z=3.5, r=1.45, mouth="boh", look=(0.7, -1, 0), open_=0.9, long=2.4, dots="magenta")
    cartellino((0.15, -2.1, 2.3), "13", (0, -8, 0), 0.75)
    tube("spago", [(-0.35, -1.6, 2.9, 0.025), (0.05, -2.1, 2.72, 0.025), (0.5, -1.6, 2.9, 0.025)], luce("d8f0ff"), seg=6)
    gocce([(1.45, -1.4, 4.6)], 0.9)
    return view((0, 0, 3.0), 68)


def granchietto(at, size=1.0, color="4a90d8", up=1):
    """Un granchio piccolo del corpo di ballo: up dice quale chela sta in alto."""
    t = empty(at, (0, 0, 0), size)
    m = vivo(color, 0.5)
    ball("corpo", (0, 0, 0.55), (0.6, 0.42, 0.38), m).parent = t
    for s in (-1, 1):
        tube("peduncolo", [(s * 0.2, -0.1, 0.8, 0.06), (s * 0.22, -0.15, 1.15, 0.05)], m, per=2, seg=8).parent = t
        ball("occhio", (s * 0.22, -0.18, 1.22), 0.15, luce("ffffff")).parent = t
        ball("pupilla", (s * 0.22, -0.32, 1.22), 0.07, flat(INK)).parent = t
        z = 1.35 if s == up else 0.45
        tube("braccio", [(s * 0.5, -0.1, 0.6, 0.09), (s * 0.95, -0.1, (0.6 + z) / 2 - 0.1, 0.07), (s * 1.0, -0.1, z, 0.08)], m, seg=8).parent = t
        for q in (-0.12, 0.12):
            tube("chela", [(s * 1.0, -0.1, z, 0.12), (s * 1.0 + q, -0.1, z + 0.32, 0.03)], m, per=2, seg=8).parent = t
        for i in range(2):
            tube("zampa", [(s * 0.45, 0, 0.45, 0.07), (s * (0.75 + i * 0.12), -0.1 * i, 0.4, 0.05), (s * (0.75 + i * 0.12), -0.1 * i, 0.0, 0.03)], m, seg=8).parent = t


def card_67():
    """Sgralapone Fuori dal Branco: chela sinistra, tutti. Tutti tranne uno."""
    palco("blu", spot="1c3a6a", curtain="2a5a9a", lights=False)
    for i, x in enumerate((-2.4, -0.85, 0.85, 2.4)):
        granchietto((x, 1.6, 0), 0.85, "4aa0f0", -1)
        granchietto((x + 0.2, 3.0, 1.9), 0.75, "4aa0f0", -1)
    box("gradone", (9, 1.6, 1.9), flat("3a4ab8"), (0, 3.2, 0.95), bevel=0.05)
    yield
    with posed((0, -1.2, 0), (0, 0, 0), 0.8):
        granchio("magenta", right=(1.9, -0.9, 3.6, "chela", 80), left=(-2.0, -0.9, 1.4, "chela", 200), mouth="urlo", claw=1.0, stance=0.95, open_=1.0, belly="giallo", look=(-0.6, -1, 0.2))
    gocce([(-0.8, -2.0, 3.5), (0.85, -2.0, 3.6)], 0.8)
    return view((0, 0, 2.75), 64)


def card_68():
    """Grunedorso il Ballerino: olé, dicono dalla spagna. La grancevola."""
    pista("corallo", crowd=3, palla_=(-1.9, 3.2, 7.2, 0.8))
    yield
    with posed((0, 0, 0.0), (0, -7, 0)):
        calamaro("rosso", "giallo", h=0.35, legs=2, right=(1.6, -0.9, 4.4, "presa"), left=(-1.7, -1.0, 3.2, "presa"), mouth="ghigno", open_=0.35, tilt=14, pattern=lambda p, n: None)
        for j, (z, r) in enumerate(((1.75, 0.95), (1.2, 1.35), (0.6, 1.8))):
            for i in range(20):
                a = i * math.tau / 20
                tube("balza", [(math.cos(a) * r * 0.7, math.sin(a) * r * 0.6, z + 0.12, 0.2), (math.cos(a) * r, math.sin(a) * r * 0.82, z - 0.3, 0.24 + 0.04 * (i % 2))], vivo((MAGENTA, "ff8ad8")[(i + j) % 2] if j % 2 else (RED, "ff9a6a")[(i + j) % 2], 0.2), per=2, seg=8)
    for x, z, a in ((1.0, 4.6, 100), (-1.95, 3.1, 150)):
        fan((x + (0.05 if x > 0 else -0.05), -1.4, z), a - (25 if x > 0 else 0), 1.0, 140, "giallo", MAGENTA, n=7, dip=0.08)
    note(((2.1, -1.2, 3.0, 8, 0.8),), CIANO)
    return view((-0.1, 0, 2.9), 61)


def card_69():
    """Cicganocchio il Ballerino: fa il verme. Il verme ha chiesto i diritti."""
    pista("viola", crowd=7, palla_=(0.3, 3.2, 7.4, 0.9), beams=((-4.2, 0.4), (4.6, 0.6)))
    yield
    murena([(3.2, 0.5, 1.7, 0.08), (2.6, 0.3, 0.9, 0.3), (1.9, 0.1, 0.45, 0.42), (1.1, 0, 1.3, 0.5), (0.5, -0.1, 2.0, 0.52), (-0.2, -0.2, 1.2, 0.54), (-0.8, -0.3, 0.6, 0.55), (-1.3, -0.4, 1.4, 0.56), (-1.35, -0.6, 2.5, 0.62)], "ciano", "giallo", mouth="urlo", head=0.95, open_=0.8, pattern=stripes("1a66c8", 0.62, 0.9, 0.3))
    archi((0.5, -1.2, 1.7), 1.15, ((55, 85), (95, 125)), GIALLO)
    note(((0.9, -1.2, 4.0, 8, 0.9), (2.0, -1.2, 3.4, -10, 0.75)), MAGENTA)
    return view((0.25, 0, 2.6), 62)


def card_70():
    """Trutodorso del Privé: re per una sera. Poi rivogliono la corona, il trono e il tappeto."""
    prive("3a2a9a", rope=None, sign=None)
    yield
    m = vivo("8a4ae0", 0.4, keep=0.45)
    set_par.block("schienale", (0, 1.0, 3.3), (1.7, 0.35, 2.7), m, n=3)
    neon([(-1.75, 0.55, 1.2), (-1.8, 0.55, 4.0), (-1.1, 0.55, 5.6), (0, 0.55, 6.1), (1.1, 0.55, 5.6), (1.8, 0.55, 4.0), (1.75, 0.55, 1.2)], GOLD, 0.08)
    set_par.block("seduta", (0, 0.2, 0.55), (1.8, 1.1, 0.55), m, n=5)
    with posed((0, -0.1, 0.75), (0, 0, 0), 0.95):
        granchio("corallo", right=(1.85, -0.9, 2.7, "chela", 100), left=(-1.8, -0.8, 1.7, "chela", 170), mouth="ghigno", claw=0.95, stance=0.85, open_=0.4, stalk=0.7)
    crown((0, -0.5, 3.92), (6, 5, 0), 0.9)
    tube("scettro", [(1.7, -1.3, 2.7, 0.08), (2.0, -1.3, 4.6, 0.08)], vivo(GOLD, 0.8), per=2)
    specchi((2.05, -1.3, 4.95), 0.36, 2, cord=False)
    return view((0, 0, 3.0), 62)


def steso(points, color, eyes, mouth, fins, r=0.85, hands=(), **kw):
    """Un pesce senza lisca, messo come viene: `points` va dalla coda alla testa."""
    x, y, z = points[-1][:3]
    a, b = V(points[1][:3]), V(points[0][:3])
    d = b - a
    fan(b - d.normalized() * 0.15, math.degrees(math.atan2(d.z, d.x)), 1.1, 92, fins, n=4)
    return bestia([((x, y - 0.05, z), (r * 1.12, r, r))], [points], color, eyes, mouth, hands, fins, **kw)


def card_71():
    """Gnozzizilla Senza Lisca: lavato, strizzato e steso. A trenta gradi, delicati."""
    guardaroba("acqua", rows=())
    for x in (-2.7, 2.7):
        tube("palo", [(x, 0, 0, 0.12), (x, 0, 5.4, 0.1)], vivo("8a7ae8", 0.4), per=2)
    yield
    tube("corda", [(-2.7, 0, 5.2, 0.05), (0, 0, 4.75, 0.05), (2.7, 0, 5.2, 0.05)], luce("d8f0ff"))
    steso([(1.25, 0, 1.55, 0.25), (1.25, 0, 2.6, 0.6), (1.1, 0, 4.2, 0.72), (0.2, 0, 5.05, 0.72), (-0.8, 0, 4.2, 0.78), (-0.9, -0.1, 2.35, 0.85)], "giallo", [(-1.25, 2.15, 0.34), (-0.55, 2.15, 0.34)], bocca("muso", -0.9, 2.95, 1.9), "corallo", 0.88, open_=0.55, pattern=spots("ff9a4a", 1.7))
    for x, z in ((-0.35, 4.95), (0.75, 4.95)):
        box("molletta", (0.18, 0.3, 0.75), vivo(MAGENTA, 0.4), (x, -0.75, z), (0, 6, 0), bevel=0.04)
    with posed((-2.0, 0, 4.45), (0, 0, 0)):
        tube("calza", [(0, 0, 0.45, 0.2), (0, 0, -0.35, 0.2), (0.35, 0, -0.55, 0.18)], vivo(CIANO, 0.1))
        box("molletta", (0.12, 0.25, 0.45), vivo(GIALLO, 0.4), (0, -0.1, 0.5), bevel=0.03)
    gocce([(-1.3, -0.6, 0.7), (-0.6, -0.6, 0.35), (1.2, -0.6, 0.25), (-0.95, -0.6, 1.15)], 1.0)
    for x in (-0.9, 1.2):
        ball("pozza", (x, -0.4, 0.0), (0.75, 0.5, 0.04), luce("1f6ab0"))
    return view((0, 0, 2.9), 72)


def card_72():
    """Budorso lo Squamoso: una mano di fresco. Asciuga in due stagioni."""
    pista("blu", crowd=0, palla_=(-2.0, 3.2, 7.2, 0.75), sign=None)
    yield
    sq = squame("f0f4ff", 0.42)
    pesce("viola", "giallo", w=1.35, h=3.8, belly=None, pattern=lambda p, n: ((squame("fff0a0", 0.42)(p, n) or MAGENTA) if p.x < 0.12 + 0.12 * math.sin(p.z * 6) else sq(p, n)), right=(1.95, -0.8, 1.8, "pinna"), left=(-1.85, -1.5, 1.2, "presa"), mouth="riso", open_=0.55, look=(-0.4, -1, -0.2))
    with posed((-1.05, -1.95, 0.85), (0, -8, 0)):
        lathe("rullo", [(0, -0.55), (0.24, -0.55), (0.24, 0.55), (0, 0.55)], vivo(MAGENTA, 0.5), (0.4, 0, 0.3), seg=24)
        tube("manico", [(0.4, 0, 0.95, 0.05), (-0.1, 0, 0.95, 0.05), (-0.1, 0, 0.2, 0.05), (-0.7, 0, 0.2, 0.05)], vivo("d8e0ff", 0.6), per=3)
        tube("impugnatura", [(-0.6, 0, 0.2, 0.1), (-1.1, 0, 0.2, 0.1)], vivo(GIALLO, 0.4), per=2)
    lathe("secchio", [(0, 0), (0.5, 0), (0.62, 0.85), (0.55, 0.85), (0, 0.6)], vivo("c8d4ff", 0.8), (1.75, -1.7, 0))
    lathe("vernice", [(0, 0.7), (0.56, 0.7), (0.56, 0.74), (0, 0.74)], luce(MAGENTA), (1.75, -1.7, 0))
    gocce([(-1.0, -1.9, 1.3), (-0.3, -1.9, 0.6), (1.35, -2.35, 0.35)], 1.0, MAGENTA)
    return view((0, 0, 2.7), 66)


def card_73():
    """Blabirello il Pinnato: numero del cerchio. Il cerchio è acceso, lui pure."""
    palco("magenta", spot="4a1650", curtain="5a2ab0")
    yield
    cerchio((0, 0.5, 3.1), 2.3, GIALLO, 0.11)
    for i in range(18):
        a = i * math.tau / 18
        ball("lampadina", (math.cos(a) * 2.3, 0.35, 3.1 + math.sin(a) * 2.3), 0.13, luce((MAGENTA, CIANO)[i % 2]))
    with posed((0.15, -0.6, 3.0), (0, 62, 0), 0.95):
        with posed((0, 0, -2.2)):
            pesce("ciano", "corallo", w=1.05, h=3.8, mouth="riso", right=(1.9, -0.5, 1.8, "pinna"), left=(-1.9, -0.5, 1.8, "pinna"), open_=0.8, crest=1.1)
    righe(((-2.4, 2.2, -1.7, 2.5), (-2.3, 1.7, -1.5, 2.05), (-2.0, 1.2, -1.3, 1.5)))
    return view((0, 0, 3.0), 68)


def card_74():
    """Bunegnac lo Squamoso: manca un pezzo. È sempre quello del cielo."""
    guardaroba("viola", rows=(7.2,))
    yield
    sq = squame("ff9a3a", 0.5)
    hole = lambda p: math.hypot((p.x + 0.05) / 0.36, (p.z - 1.12) / 0.36) < 1 and p.y < 0  # noqa: E731
    pesce("giallo", "ciano", w=1.4, h=3.9, belly=None, pattern=lambda p, n: "2a1a60" if hole(p) else sq(p, n), right=(1.85, -1.2, 2.8, "presa"), left=(-1.8, -1.0, 1.4, "pinna"), mouth="boh", look=(0.8, -1, 0.15), open_=0.75, eyes="storti")
    with posed((1.9, -1.5, 3.35), (0, 14, 0)):
        fan((0, 0, -0.3), 90, 0.95, 120, "arancio", GIALLO, n=2, dip=0.05)
    squamette(((-1.5, -1.8, 0.05), (-0.9, -2.0, 0.05), (1.3, -1.9, 0.05), (2.0, -1.6, 0.05)), ("arancio", GIALLO), 0.36)
    neon([(-0.05 + math.cos(a) * 0.42, -1.45, 1.13 + math.sin(a) * 0.42) for a in (math.tau * i / 24 for i in range(25))], MAGENTA, 0.04)
    return view((0.1, 0, 2.7), 68)


def card_75():
    """Plolamino Fuori dal Branco: la pista è affollata. Tranne qui intorno."""
    pista("magenta", crowd=0, palla_=(0, 3.4, 7.5, 0.85), beams=((-4.4, 1.5), (4.4, 1.5)))
    folla(3, (-3.9, -3.1, 3.1, 3.9), 2.4, "3a34a0", (1.9, 2.6))
    for x, z, c in ((-2.5, 5.2, MAGENTA), (-1.8, 6.0, GIALLO), (2.3, 5.4, CIANO), (1.6, 6.2, ACQUA)):
        ball("palloncino", (x, 2.2, z), (0.48, 0.44, 0.58), vivo(c, 0.9, keep=0.45))
        tube("spago", [(x, 2.2, z - 0.55, 0.02), (x * 1.15, 2.3, 2.6, 0.02)], flat("d8f0ff"), per=2, seg=6)
    yield
    riccio("ciano", "magenta", z=1.95, r=1.15, right=(1.75, -1.3, 2.6, "aperta"), left=(-1.75, -1.3, 2.6, "aperta"), mouth="riso", long=1.35, open_=0.9, n=130)
    for x, z in ((-1.7, 4.1), (1.75, 4.2)):
        strokes((x, -0.8, z), range(0, 360, 40), 0.24, 0.5, GIALLO)
    for x, z, a in ((-1.9, 0.12, 20), (1.6, 0.1, -30), (0.9, 0.1, 60)):
        ball("brandello", (x, -1.8, z), (0.26, 0.16, 0.05), vivo((MAGENTA, GIALLO, CIANO)[int(a) % 3], 0.5), (0, a, 0))
    return view((0, 0, 2.8), 70)


def ventilatore(at, rot=(0, 0, 0), size=1.0, color=CIANO):
    t = empty(at, rot, size)
    lathe("base", [(0, 0), (0.6, 0), (0.55, 0.12), (0.1, 0.2), (0.08, 1.5), (0, 1.5)], vivo("8a7ae8", 0.6), parent=t)
    ball("motore", (0, 0.1, 1.9), (0.28, 0.35, 0.28), vivo("8a7ae8", 0.6)).parent = t
    for i in range(4):
        a = i * math.tau / 4 + 0.4
        ball("pala", (math.cos(a) * 0.42, -0.25, 1.9 + math.sin(a) * 0.42), (0.36, 0.05, 0.2), vivo(color, 0.5), (0, -math.degrees(a), 0)).parent = t
    for r in (0.5, 0.95):
        cerchio((0, -0.35, 1.9), r, "d8e8ff", 0.03, parent=t)
    for i in range(8):
        a = i * math.tau / 8
        neon([(0, -0.38, 1.9), (math.cos(a) * 0.95, -0.35, 1.9 + math.sin(a) * 0.95)], "d8e8ff", 0.02, t)


def card_76():
    """Morcconocchio il Pinnato: navigazione a vela. In discoteca. Col ventilatore del bar."""
    pista("acqua", crowd=4, palla_=(-1.9, 3.3, 7.4, 0.75))
    yield
    with posed((0.45, 0, 0.42), (0, 7, 8)):
        pesce("corallo", "giallo", w=1.1, h=3.2, crest=0, mouth="riso", open_=0.75, look=(0.5, -1, 0.1), right=(1.6, -0.8, 1.6, "pinna"), left=(-1.4, -0.8, 1.4, "pinna"))
        fan((-0.1, 0.35, 2.1), 78, 3.6, 70, "giallo", MAGENTA, n=6, oval=0.4, bulge=0.12)
    ball("tavola", (0.4, -0.1, 0.32), (1.5, 0.55, 0.1), vivo(MAGENTA, 0.6))
    for x in (-0.6, 1.4):
        for y in (-0.5, 0.3):
            ball("rotella", (x, y, 0.14), (0.15, 0.1, 0.15), vivo(GIALLO, 0.5))
    ventilatore((-1.85, -1.3, 0), (0, 0, 62), 0.95)
    righe(((-1.4, 2.1, -0.9, 2.15), (-1.45, 1.65, -0.95, 1.65), (-1.4, 2.55, -0.85, 2.65)), "9af0ff")
    return view((0, 0, 2.9), 66)


# le Rare (da 77): la creatura può uscire dalla cornice

def card_77():
    """Patlamino della Pista Allagata: ha chiuso la perdita. Ne ha aperte quattro."""
    allagata(0.8, leak=None, seed=4, tone="viola", palla_=(-2.1, 3.4, 7.4, 0.75), duck=((-2.4, 2.4),))
    yield
    m = vivo("ffa04a", 0.7)
    tube("tubo", [(1.35, 0.5, -0.5, 0.36), (1.35, 0.5, 4.4, 0.36), (1.35, 0.4, 5.3, 0.36), (0.3, 0.3, 5.7, 0.36), (-4.5, 0.3, 5.75, 0.36)], m, per=8)
    for x, z, r in ((1.35, 1.6, 0), (1.35, 4.2, 0), (-0.7, 5.72, 90)):
        lathe("flangia", [(0, -0.16), (0.55, -0.16), (0.55, 0.16), (0, 0.16)], vivo("ffd08a", 0.7), (x, 0.42, z), (0, r, 0), seg=24)
    with posed((-0.3, -0.1, 0.0), (0, 10, 12)):
        squalo("blu", h=4.4, w=1.15, right=(1.25, -0.75, 3.4, "presa"), left=(-1.55, -1.2, 2.2, "presa"), more=((1.45, -0.85, 2.0, "presa"),), mouth="muso", open_=0.9, look=(0.5, -1, 0.3))
        lathe("ventosa", [(0, 0), (0.62, 0), (0.5, 0.3), (0.12, 0.42), (0, 0.42)], vivo(RED, 0.5), (0, 0.05, 4.05))
        tube("manico", [(0, 0.05, 4.4, 0.08), (0, 0.05, 5.6, 0.08)], vivo(GOLD, 0.4), per=2)
    for x, z, a in ((1.75, 4.55, 25), (0.9, 5.95, 80), (1.75, 1.75, 10), (-1.2, 5.4, 250)):
        q = math.radians(a)
        for d in (-0.22, 0, 0.22):
            c = V((math.cos(q + d), 0, math.sin(q + d)))
            tube("getto", [(*(V((x, -0.1, z)) + c * 0.1), 0.06), (*(V((x, -0.4, z)) + c * 1.15), 0.09)], luce("6ad8ff"), per=2, seg=8)
    set_par.wrench((-1.9, -1.5, 2.5), (0, -18, 0), 0.8)
    return view((0, 0, 3.0), 66)


def card_78():
    """Patbignac lo Squamoso: alla palla mancano degli specchietti. Lui non sa niente."""
    pista("notte", crowd=5, palla_=None, sign=None)
    yield
    rng = random.Random(5)
    tones = [rgb(c) for c in ("e8f8ff", "9ae0ff", "ffc8f4", "b0a8ff")]

    def tasselli(p, n):
        row = math.floor(p.z / 0.3)
        u = math.atan2(p.x, -p.y) * 3.8 + 0.5 * (row % 2)
        f, g = u % 1, (p.z / 0.3) % 1
        if (int(math.floor(u)) * 7 + row * 3) % 5 > 2 or min(f, 1 - f) < 0.1 or min(g, 1 - g) < 0.13:
            return None
        return tones[(int(math.floor(u)) * 3 + row) % 4]
    with posed((-0.3, 0, 0), (0, -5, 0)):
        pesce("magenta", "ciano", w=1.35, h=3.8, belly=None, pattern=lambda p, n: tasselli(p, n) if p.z < 2.2 or p.z > 3.1 else None, right=(1.6, -1.2, 3.5, "presa"), left=(-1.8, -1.2, 1.6, "presa"), mouth="ghigno", open_=0.5, look=(-0.8, -1, 0.35), crest=1.3)
    specchi((1.55, -1.5, 4.7), 0.95, 3, ("1a1450", "1a1450", "241c60", "9ad8ff", "ffd0f4", "2a2270", "1a1450"), cord=False)
    box("tassello", (0.36, 0.06, 0.36), luce("e8f8ff"), (-2.15, -1.6, 1.75), (0, 20, 0), bevel=0.01)
    scintille(((-1.9, -1.8, 2.15, 0.35), (0.5, -1.7, 1.2, 0.35)), "ffffff")
    return view((0, 0, 3.0), 68)


def card_79():
    """Sgraccoffo del Privé: la fontana la offre la casa. La casa ancora non lo sa."""
    prive("7a2a9a", rope=None, sign=("corona", GOLD, CIANO), z=7.6)
    yield
    with posed((-0.75, 0.8, 1.35), (0, 0, 0)):
        rana("ciano", fins="magenta", mouth="gola", lure=(-1.5, -1.3, 3.9), right=(1.95, -1.6, 3.5, "presa"), left=(-2.0, -1.2, 1.5, "aperta"), open_=0.6)
    with posed((1.55, -1.45, 5.1), (0, -128, 0)):
        lathe("bricco", [(0, 0), (0.4, 0), (0.45, 0.1), (0.45, 0.9), (0.2, 1.25), (0.2, 1.6), (0, 1.6)], vivo("d8e4ff", 0.8), (0, 0, -0.9), seg=24)
        disegno((0, -0.5, -0.45), MAGENTA, 0.24, "stella")
    tube("zampillo", [(0.95, -1.5, 4.65, 0.07), (0.62, -1.6, 4.3, 0.08), (0.55, -1.75, 3.0, 0.08), (0.55, -1.75, 2.75, 0.1)], luce(GIALLO), seg=10)
    box("tavola", (4.6, 1.3, 0.16), vivo("6a4ad8", 0.5, keep=0.5), (0.4, -1.75, 0.18), bevel=0.05)
    for row, n in enumerate((4, 3, 2, 1)):
        for i in range(n):
            bibita(((i - (n - 1) / 2) * 0.92 + 0.55, -1.75, 0.24 + row * 0.62), (GIALLO, "ffb04a")[row % 2], 0.76, kind="coppa", straw=False, ombrellino=False)
    gocce([(-0.7, -2.1, 1.0), (1.5, -2.1, 0.6)], 0.9, GIALLO)
    return view((0.05, 0, 3.15), 62)


def card_80():
    """Zumtopone della Bolla: otto braccia, sei bacchette. La sala ormai galleggia."""
    stanza_bolle("viola", None, n=20, seed=11, sign=None)
    yield
    ends = ((1.7, -1.0, 4.3, 0), (-1.7, -1.0, 4.3, 0), (1.8, -1.2, 2.5, 0), (-1.8, -1.2, 2.5, 0))
    polpo("acqua", h=0.2, up=ends, down=4, wide=1.5, mouth="oh", open_=0.9, suck="giallo", look=(0, -1, 0.3))
    for (x, y, z, _), a, c in zip(ends, (75, 105, 42, 138), (MAGENTA, GIALLO, CIANO, PINK)):
        q = math.radians(a)
        d = V((math.cos(q), 0, math.sin(q)))
        p = V((x, y - 0.15, z))
        tube("bacchetta", [(*(p - d * 0.25), 0.05), (*(p + d * 0.75), 0.05)], vivo(c, 0.4), per=2, seg=8)
        cerchio(p + d * 1.05, 0.32, c, 0.055)
        bolle([(*(p + d * 1.75 + V((0, -0.1, 0.1))), 0.3), (*(p + d * 2.2 + V((0.1, -0.1, 0.3))), 0.16)])
    return view((0, 0, 3.15), 64)


def card_81():
    """Speforello della Pista Allagata: sci d'acqua. Lo traina una paperella molto motivata."""
    allagata(0.75, tone="magenta", water="3a1f88", seed=6, leak=None, palla_=(1.9, 3.3, 7.4, 0.8), duck=(), crowd=2)
    yield
    with posed((0.75, 0.2, 0.75), (0, 22, 10)):
        calamaro("giallo", "ciano", legs=2, right=(-0.9, -1.5, 1.5, "presa"), left=(-1.6, -1.2, 1.9, "presa"), mouth="urlo", open_=1.0, h=0.3)
        for s in (-1, 1):
            ball("sci", (s * 0.95 - 0.35, -0.4, 0.05), (1.15, 0.2, 0.07), vivo((MAGENTA, CIANO)[s > 0], 0.6), (0, 14, 0))
    paperella((-1.95, -1.9, 0.75), 0.95, (0, 0, 180))
    tube("corda", [(-1.5, -1.85, 1.05, 0.035), (-0.8, -1.7, 1.9, 0.035), (0.05, -1.45, 3.05, 0.035)], luce("fff0a0"), seg=6)
    for i, (x, z, r) in enumerate(((1.9, 1.0, 0.3), (2.3, 1.5, 0.24), (2.6, 1.1, 0.34), (1.5, 0.9, 0.22), (2.2, 2.0, 0.16), (-1.2, 0.85, 0.16))):
        ball("spruzzo", (x, -0.6, z), r, vivo("9ae8ff", 0.7, keep=0.2))
    gocce([(2.0, -0.8, 2.4), (1.6, -0.8, 1.7), (2.5, -0.8, 2.9)], 1.0)
    return view((0.3, 0, 3.0), 58)


def pala(at, rot=(0, 0, 0), size=1.0):
    t = empty(at, rot, size)
    tube("manico", [(0, 0, -0.2, 0.07), (0, 0, 2.2, 0.07)], vivo(GOLD, 0.4), per=2).parent = t
    tube("impugnatura", [(-0.28, 0, 2.25, 0.07), (0.28, 0, 2.25, 0.07)], vivo(MAGENTA, 0.4), per=2).parent = t
    set_par.block("lama", (0, 0, -0.65), (0.42, 0.07, 0.55), vivo("c8d8ff", 0.9), n=4).parent = t


def card_82():
    """Spebiffo della Fossa delle Marianne: secondo lui sotto c'è un altro piano. Con meno gente."""
    fossa(seed=12, vents=False)
    lathe("buca", [(0, 0), (1.7, 0), (1.7, 0.02), (0, 0.02)], luce("04051a"), (0, -0.4, 0.0), seg=48)
    rng = random.Random(2)
    for i in range(24):
        a = i * math.tau / 24
        ball("terra", (math.cos(a) * 1.9, -0.4 + math.sin(a) * 1.75, 0.05), rng.uniform(0.24, 0.42), flat("5a48c0"))
    yield
    with posed((0, -0.3, -0.3)):
        polpo("arancio", h=0.0, up=((1.75, -1.1, 3.5, 0), (1.6, -1.2, 2.2, 0), (-2.0, -0.8, 2.6)), down=3, wide=0.6, mouth="denti", open_=0.8, suck="giallo")
        lathe("casco", [(1.35, 0), (1.35, 0.08), (1.18, 0.1), (1.05, 0.65), (0.6, 1.0), (0, 1.1)], vivo(GIALLO, 0.2), (0, 0.05, 3.35))
        ball("faretto", (0, -1.4, 3.95), (0.27, 0.16, 0.27), luce("fffbd0"))
        strokes((0, -1.6, 3.95), (30, 60, 90, 120, 150), 0.42, 0.7, GIALLO)
    pala((1.75, -1.35, 1.75), (0, 4, 0), 1.15)
    for x, z, r in ((-0.9, 5.1, 0.24), (-1.5, 5.7, 0.18), (-1.9, 4.8, 0.2), (-0.4, 5.9, 0.14)):
        ball("zolla", (x, -0.8, z), r, vivo("7a64e0", 0.2))
    return view((0, 0, 2.75), 66)


def card_83():
    """Gnoccobrax Senza Lisca: lassù gira tutto. Lui cola."""
    pista("viola", crowd=2, palla_=None)
    fascio((0, 5.6), (-4.4, 0.4), 0.3, 0.9, "1a2a78", 5.4)
    fascio((0, 5.6), (4.4, 0.4), 0.3, 0.9, "4a1a70", 5.4)
    specchi((0, 0, 3.7), 1.75, 4)
    yield
    m = "ff9ad0"
    parts = [((0, -0.2, 5.45), (1.35, 1.25, 0.95)), ((0, -0.5, 4.6), (1.6, 1.25, 0.5))]
    tubes = [[(x, y, 4.45, 0.45), (x * 1.2, y * 1.35, 3.9, 0.36), (x * 1.18, y * 1.35, z + 0.5, 0.24), (x * 1.16, y * 1.3, z, 0.17)] for x, y, z in ((-1.45, -0.7, 1.7), (-0.75, -1.25, 2.6), (0.15, -1.35, 3.0), (0.85, -1.2, 1.9), (1.5, -0.6, 2.6))]
    out = bestia(parts, tubes, "rosa", [(-0.52, 5.75, 0.36), (0.52, 5.75, 0.36)], bocca("riso", 0, 5.0, 2.2), open_=0.45, tilt=8)
    for x, y, z in ((-1.68, -0.95, 1.1), (0.98, -1.55, 1.25), (-0.85, -1.7, 1.9)):
        ball("goccia", (x, y, z), (0.17, 0.17, 0.24), vivo(m, 0.6))
    archi((0, -1.6, 3.7), 2.25, ((-25, 10), (170, 205)), GIALLO, 0.06)
    return view((0, 0, 3.4), 72)


def card_84():
    """Sperurello Senza Lisca: niente scheletro, massima amaca."""
    fondale(ship=True, school=False, seed=6)
    for s in (-1, 1):
        tube("tronco", [(s * 2.75, 0.2, 0, 0.42), (s * 2.6, 0.2, 2.2, 0.36), (s * 2.75, 0.2, 4.4, 0.3)], vivo("d05aa0", 0.3, keep=0.45))
        for a in (-40, 0, 40):
            q = math.radians(a)
            tube("ramo", [(s * 2.72, 0.2, 4.2, 0.3), (s * 2.72 + math.sin(q) * 1.2, 0.2, 4.2 + math.cos(q) * 1.2, 0.16)], vivo("d05aa0", 0.3, keep=0.45), per=2)
    yield
    parts = [((0, -0.2, 1.95), (1.1, 0.85, 0.85))]
    tubes = [[(-2.7, 0, 4.1, 0.2), (-2.0, -0.1, 3.0, 0.42), (-1.0, -0.2, 2.1, 0.72), (0, -0.2, 1.8, 0.82), (1.0, -0.2, 2.1, 0.72), (2.0, -0.1, 3.0, 0.42), (2.7, 0, 4.1, 0.2)]]
    bestia(parts, tubes, "ciano", [(-0.38, 2.4, 0.34), (0.38, 2.4, 0.34)], bocca("ghigno", 0, 1.75, 2.0), [((1.35, -1.4, 3.1), "presa", (0.8, -0.8, 2.3)), ((-0.9, -1.4, 1.1), "pinna", (-0.8, -0.8, 1.9))], "magenta", open_=0.35, pattern=lambda p, n: tinta("perla") if n.z < -0.3 else None)
    fan((-2.55, -0.35, 4.15), 60, 1.3, 95, "magenta", n=4)
    fan((2.55, -0.35, 4.15), 120, 1.3, 95, "magenta", n=4)
    for s in (-1, 1):
        tube("nodo", [(s * 2.75 + math.cos(a) * 0.45, 0.2 + math.sin(a) * 0.45, 4.05, 0.1) for a in (math.tau * i / 8 for i in range(9))], vivo(GIALLO, 0.4), per=3, seg=10)
    bibita((1.38, -1.7, 3.05), GIALLO, 0.95)
    zeds((0.2, -1.0, 4.4), 0.9)
    return view((0, 0, 3.0), 62)


def card_85():
    """Cicccoldo Fuori dal Branco: vive in mare. In una boccia. Questione di vicini."""
    fondale(way=-1, rows=((8.2, 5), (7.3, 6), (6.4, 5)), seed=8, ship=False, colors=("magenta", "viola"))
    yield
    r = 1.75
    c = V((0, -0.2, 2.55))
    for s in (-1, 1):
        tube("gamba", [(s * 0.55, -0.1, 0.95, 0.17), (s * 0.7, -0.15, 0.3, 0.15)], vivo("ffab4a", 0.4), per=3)
        fan((s * 0.62, -0.35, 0.4), 270 + s * 55, 0.75, 90, "arancio", MAGENTA, n=3)
    ball("acqua", c + V((0, 0.35, -0.1)), (r * 0.95, r * 0.5, r * 0.9), vivo("1f5fb8", 0.2, keep=0.2))
    with posed((0, -0.95, 1.05), (0, 0, 0), 0.72):
        pesce("arancio", "magenta", w=1.15, h=3.3, feet=False, mouth="ghigno", open_=0.4, tilt=-12, look=(-0.5, -1, 0.1), right=(1.5, -0.5, 2.4, "pinna"), left=(-1.5, -0.5, 1.4, "pinna"))
    cerchio((0, -2.2, 2.55), r, CIANO, 0.07, (60, 480))
    cerchio((0, -2.2, 2.55), r * 0.84, "d8f6ff", 0.07, (120, 160))
    lathe("bocca", [(0.62, 0), (0.85, 0.12), (0.9, 0.2), (0.8, 0.22), (0.62, 0.05), (0.62, 0)], vivo("9ae4ff", 0.9), (0, -1.2, 4.18))
    bolle([(0.6, -2.1, 3.7, 0.12), (0.75, -2.1, 4.75, 0.16), (0.45, -2.0, 5.2, 0.2)])
    for x, col in ((-0.9, "ff9ad8"), (-0.55, "ffe45a"), (0.75, "7affc0"), (1.05, "ff9ad8")):
        ball("sassolino", (x, -1.9, 1.3 + abs(x) * 0.12), 0.17, vivo(col, 0.5))
    return view((0, 0, 3.1), 70)


def card_86():
    """Blanerello della Bolla: ha cambiato casa. Più luminosa, zero privacy, un po' fragile."""
    stanza_bolle("magenta", (2.6, 3.4), n=16, seed=13)
    yield
    ball("casa", (0.35, 0.95, 3.0), 1.85, k.toon("casa", "2a6ab0", line=CIANO, shine=0.55))
    cerchio((0.35, -0.85, 3.0), 1.5, "d8f6ff", 0.06, (112, 150))
    box("porta", (0.75, 0.1, 1.05), vivo(MAGENTA, 0.3), (1.15, -0.72, 3.1), (0, 6, 0), bevel=0.08)
    ball("pomolo", (1.35, -0.85, 3.1), 0.07, vivo(GOLD, 0.8))
    lathe("comignolo", [(0, 0), (0.24, 0), (0.24, 0.6), (0.32, 0.6), (0.32, 0.75), (0, 0.75)], vivo("ff8a5a", 0.3), (0.9, 0.7, 4.55), (0, 14, 0))
    bolle([(1.15, 0.6, 5.7, 0.15), (1.35, 0.6, 6.15, 0.2)])
    with posed((-0.2, -0.5, 0), (0, 0, 0), 1.08):
        paguro("giallo", house=False, right=(1.65, -1.2, 1.6, "chela", 60), left=(-1.6, -1.2, 2.3, "chela", 110), mouth="riso", open_=0.7, stalk=0.85)
    return view((0, 0, 2.95), 54)


def card_87():
    """Sgrarudorso della Pista Allagata: vietato correre, tuffarsi e fare la conga."""
    allagata(0.5, seed=8, tone="acqua", water="0d4a80", leak=-2.4, palla_=(2.1, 3.4, 7.5, 0.7), duck=((2.3, 1.2), (-2.2, -1.8)))
    yield
    m = vivo("f0f4ff", 0.3)
    for s in (-1, 1):
        tube("montante", [(s * 1.55, -0.6, -0.2, 0.1), (s * 1.15, -0.3, 2.3, 0.1)], m, per=2)
        tube("montante", [(s * 1.4, 0.9, -0.2, 0.1), (s * 1.1, 0.5, 4.2, 0.1)], m, per=2)
    for z in (0.75, 1.45):
        tube("piolo", [(-1.45 + z * 0.14, -0.5, z, 0.08), (1.45 - z * 0.14, -0.5, z, 0.08)], m, per=2)
    box("sedile", (2.7, 1.3, 0.16), vivo(RED, 0.4), (0, 0, 2.3), bevel=0.05)
    with posed((0, -0.2, 2.0), (0, 0, 0), 0.8):
        granchio("arancio", right=(1.75, -1.0, 2.9, "chela", 90), left=(-1.75, -1.0, 2.4, "chela", 120), mouth="oh", claw=0.95, stance=0.85, open_=0.6, tilt=12, stalk=0.75)
        occhiali((0, -0.98, 3.13), 1.12, color=CIANO, gap=0.48, r=0.38)
    set_par.whistle((0.35, -1.55, 3.0), (0, 0, 0), 0.8)
    salvagente((1.75, -1.0, 1.05), 0.62, (0, 0, -12), thick=0.2)
    umbrella((-1.2, 0.8, 6.1), (0, -10, 0), MAGENTA, 1.25)
    return view((0, 0, 3.35), 62)


def card_88():
    """Spetolauro del Lento delle Tre: guancia a guancia con l'unica che gli gira intorno."""
    lento("magenta", moon=(0, 4.2, 3.1), clock=(-2.4, 7.5), hearts=((2.6, 7.3, 0.7),))
    yield
    specchi((0.55, -0.1, 3.1), 1.35, 6)
    path = [(2.4, 0.8, 0.5, 0.12), (1.5, 0.6, 0.5, 0.35), (0.0, -0.2, 0.75, 0.42), (-0.7, -0.7, 1.4, 0.44), (0.5, -1.55, 2.0, 0.44), (1.95, -0.7, 2.7, 0.44), (1.7, 0.9, 3.4, 0.45), (0.2, 1.5, 3.8, 0.48), (-1.1, 0.8, 4.1, 0.5), (-1.05, -0.35, 4.0, 0.58)]
    murena(path, "viola", "ciano", mouth="riso", head=0.92, open_="dorme")
    cuori([(-1.6, -1.4, 5.3, 0.5), (-1.0, -1.4, 5.8, 0.34), (1.9, -1.4, 5.0, 0.42)])
    return view((0.05, 0, 3.0), 68)


def card_89():
    """Rinemino del Privé: è entrato sgonfio, come tutti. Poi ha riso."""
    terra("3a1a70")
    tenda("5a2aa0")
    disegno((0, 4.2, 7.4), GOLD, 1.0, "corona", MAGENTA)
    neon([(-2.0, 0.4, 0), (-2.0, 0.4, 5.6), (2.0, 0.4, 5.6), (2.0, 0.4, 0)], CIANO, 0.06, per=1)
    yield
    with posed((0, -0.1, 0), (0, 0, 0)):
        palla("magenta", "giallo", z=2.75, r=1.85, right=(2.35, -1.3, 2.6, "pinna"), left=(-2.35, -1.3, 2.6, "pinna"), mouth="riso", open_=0.8, fins="ciano", long=0.55, tail=False)
    for s in (-1, 1):
        with posed((s * 2.25, 0.3, 0), (0, s * 7, 0)):
            lathe("colonna", [(0, 0), (0.5, 0), (0.5, 0.35), (0.3, 0.5), (0.28, 5.0), (0.5, 5.2), (0.5, 5.6), (0, 5.6)], vivo(GOLD, 0.8, keep=0.35), seg=24)
        for i in range(3):
            tube("crepa", [(s * (2.15 + 0.12 * i), -0.08, 2.4 + i * 0.35, 0.03), (s * (2.3 - 0.06 * i), -0.08, 2.75 + i * 0.35, 0.03)], vivo("5a2a10"), per=2, seg=6)
    strokes((0, -0.4, 2.75), (165, 180, 195, -15, 0, 15), 2.75, 3.05, GIALLO)
    return view((0, 0, 3.05), 57)


def card_90():
    """Froccopone del Lento delle Tre: casqué. Lei galleggia, lui suda."""
    lento("viola", moon=(0.2, 4.7, 2.8), clock=(-2.3, 7.4), hearts=((2.6, 7.4, 0.8),))
    yield
    with posed((-0.55, 0.2, 0), (0, 16, 0)):
        gambero("rosso", "arancio", right=(1.35, -1.6, 1.7, "chela", -10), left=(-1.6, -0.8, 3.9, "chela", 110), mouth="ghigno", open_=0.4, tilt=-10, look=(0.5, -1, -0.5), claw=0.95, whisk=0.8, bend=-0.3)
        papillon((0, -0.9, 2.72), 0.75, CIANO)
    with posed((1.45, -1.6, 0.95), (0, 60, 0), 0.6):
        with posed((0, 0, -1.5)):
            medusa("ciano", "magenta", z=2.7, r=1.3, mouth="riso", open_=0.4, long=2.2, look=(-0.4, -1, 0.3), sway=0.4)
    cuori([(0.9, -1.4, 4.4, 0.5), (1.5, -1.4, 5.0, 0.34)])
    gocce([(-0.7, -1.4, 5.0)], 0.9)
    return view((0.35, 0, 2.85), 56)


def card_91():
    """Bronbirello della Fossa delle Marianne: il sommergibile cercava qualcuno. Trovato."""
    fossa(seed=14, vents=False, lights=26)
    yield
    calamaro("viola", "ciano", h=0.3, right=(1.55, -1.7, 2.2, "tent"), left=(-1.55, -1.75, 1.5, "tent"), more=((1.4, -1.8, 1.15, "moncone"), (-1.5, -1.8, 2.4, "moncone")), mouth="riso", open_=0.95, look=(0, -1, -0.55), iris="e0902a", eyes=((-0.5, 2.5, 0.5), (0.5, 2.5, 0.5)))
    with posed((0, -2.15, 0.85), (0, -8, 0), 0.85):
        ball("scafo", (0, 0, 0), (1.35, 0.6, 0.6), vivo(RED, 0.8))
        lathe("torretta", [(0, 0), (0.42, 0), (0.36, 0.45), (0, 0.48)], vivo(RED, 0.8), (0.1, 0, 0.5))
        tube("periscopio", [(0.1, 0, 0.9, 0.06), (0.1, 0, 1.25, 0.06), (0.35, 0, 1.28, 0.07)], vivo("d8e4ff", 0.8), per=3)
        for x in (-0.65, 0.05, 0.75):
            ball("oblò", (x, -0.52, 0.05), (0.2, 0.1, 0.2), luce("fff0a0"))
            cerchio((x, -0.62, 0.05), 0.22, GOLD, 0.045)
            for s in (-1, 1):
                ball("occhietto", (x + s * 0.07, -0.63, 0.06), 0.045, flat(INK))
        for a in (0, 90):
            ball("elica", (-1.5, 0, 0), (0.06, 0.12, 0.5), vivo(GOLD, 0.8), (a, 0, 0))
    bolle([(-1.7, -1.9, 0.6, 0.12), (-2.0, -1.9, 0.95, 0.16), (-2.25, -1.8, 1.4, 0.13)])
    return view((0, 0, 3.0), 68)


def card_92():
    """Brongalauro il Pinnato: le uscite di sicurezza sono lì, lì e lassù."""
    pista("viola", crowd=0, palla_=(0, 1.6, 8.3, 0.7), beams=((-4.4, 1.0), (0.3, 0.2), (4.4, 1.0)))
    folla(9, (-3.6, -2.4, -1.0, 0.6, 2.0, 3.4), 3.0, "3a34a0", (1.2, 1.7))
    yield
    for s in (-1, 1):
        tube("fune", [(s * 1.25, -0.3, 1.75, 0.05), (s * 0.95, 0, 9.5, 0.05)], luce("ffd8f4"), per=2)
    tube("trapezio", [(-1.45, -0.3, 1.75, 0.1), (1.45, -0.3, 1.75, 0.1)], vivo(GOLD, 0.7), per=2)
    with posed((0, -0.2, 1.7), (0, 9, 0), 0.95):
        pesce("corallo", "ciano", w=1.1, h=3.3, right=(1.5, -0.6, 2.6, "moncone"), left=(-1.5, -0.6, 2.6, "moncone"), mouth="urlo", open_=0.75, crest=1.3)
        fan((1.35, -0.6, 2.5), 28, 1.8, 105, "ciano", MAGENTA, n=6)
        fan((-1.35, -0.6, 2.5), 152, 1.8, 105, "ciano", MAGENTA, n=6)
    archi((0, -1.0, 6.5), 5.6, ((248, 256), (284, 292)), GIALLO, 0.06)
    return view((0, 0, 3.3), 60)


def card_93():
    """Grutozilla il Ballerino: otto pattini, un freno. Dietro."""
    pista("blu", crowd=8, palla_=(-1.9, 3.2, 7.5, 0.8))
    yield
    with posed((0, 0, 0.35), (0, -13, 0)):
        polpo("giallo", h=0.45, up=((2.1, -0.8, 4.2, 0), (-2.0, -0.6, 4.6, 0), (2.25, -1.0, 2.2, 0), (-2.15, -1.0, 2.6, 0), (0.55, -0.9, 0.55, 0), (-0.75, -0.6, 0.55, 0)), down=0, mouth="urlo", open_=0.8, suck="corallo")
        for i, (x, y, z, a) in enumerate(((2.2, -0.9, 4.2, 145), (-2.1, -0.7, 4.6, -145), (2.35, -1.1, 2.0, 100), (-2.3, -1.1, 2.4, -100), (0.55, -1.0, -0.15, 10), (-0.75, -0.7, -0.1, -5))):
            with posed((x, y, z), (0, a, 0)):
                with posed((0, 0, -0.4 if i < 4 else 0), (0, 0, 25)):
                    pattino((0, 0, 0), (0, 0, 0), 0.95, (MAGENTA, CIANO, RED, VIOLA, CIANO, MAGENTA)[i])
    righe(((-2.5, 0.7, -1.6, 0.6), (-2.6, 1.2, -1.9, 1.1)))
    archi((0.4, -1.4, 0.1), 0.9, ((-20, 25),), GIALLO)
    return view((0, 0, 3.05), 53)


def card_94():
    """Blabidorso della Fossa delle Marianne: laggiù la pressione viene da sei lati."""
    fossa(seed=15, lights=24)
    yield
    parts = [((0, 0, 1.95), (1.5, 1.3, 1.45), (0, 0, 0), 4, 9)]
    for s in (-1, 1):
        fan((s * 0.7, -0.5, 0.6), 270 + s * 18, 0.65, 80, "lime", n=3)
    fan((0, 0.3, 3.35), 90, 0.75, 120, "lime", n=4)
    out = bestia(parts, [], "magenta", [(-0.6, 2.45, 0.46), (0.6, 2.45, 0.46)], bocca("oh", 0, 1.55, 2.4), [((2.15, -0.9, 2.3), "pinna", (1.4, -0.3, 1.9)), ((-2.15, -0.9, 2.3), "pinna", (-1.4, -0.3, 1.9))], "lime", open_=1.0, pupil=0.32, pod=1.0, pattern=lambda p, n: tinta("perla") if p.z < 1.05 else None)
    m = vivo(tinta("lime"), 0.3)
    for x in (-1.1, -0.37, 0.37, 1.1):
        for z in (0.85, 3.1):
            p = out.front(x, z)
            tube("aculeo", [(*p, 0.12), (*(p + V((0, -0.42, 0))), 0.012)], m, per=2, seg=8)
        p = out.top(x, -0.2)
        if abs(x) > 0.8:
            tube("aculeo", [(*p, 0.12), (*(p + V((0, 0, 0.45))), 0.012)], m, per=2, seg=8)
    for z in (1.2, 2.8):
        for s in (-1, 1):
            tube("aculeo", [(s * 1.45, -0.2, z, 0.12), (s * 1.95, -0.2, z, 0.012)], m, per=2, seg=8)
    for at, a in (((-2.5, -0.8, 1.25), 0), ((2.5, -0.8, 1.25), 180), ((-0.95, -0.6, 4.75), 90), ((0.95, -0.6, 4.75), 90)):
        disegno(at, CIANO, 0.5, "freccia").rotation_euler[1] = math.radians(a)
    gocce([(1.75, -1.2, 3.7), (-1.75, -1.2, 3.7)], 0.9)
    return view((0, 0, 2.6), 64)


def berretto(at, size=1.0, color=MAGENTA, side=1):
    """Il berretto da notte."""
    x, y, z = at
    s = size
    tube("berretto", [(x, y, z - 0.25 * s, 0.75 * s), (x + 0.1 * side * s, y, z + 0.35 * s, 0.5 * s), (x + 0.75 * side * s, y - 0.1, z + 0.75 * s, 0.26 * s), (x + 1.25 * side * s, y - 0.2, z + 0.2 * s, 0.1 * s)], vivo(color, 0.2))
    ball("pompon", (x + 1.3 * side * s, y - 0.2, z + 0.05 * s), 0.23 * s, vivo(WHITE, 0.1))


def card_95():
    """Plofozilla della Fossa delle Marianne: di sopra ballano da tre secoli. E coi tacchi."""
    fossa(seed=16, vents=False, far=False, lights=10)
    box("soffitto", (9, 3, 0.7), flat("4a3ab8"), (0, 2.2, 7.2), bevel=0.15)
    neon([(-4.4, 0.65, 6.95), (4.4, 0.65, 6.95)], MAGENTA, 0.06)
    for x, c in ((-1.9, "7a2a8a"), (-0.5, "2a6a9a"), (1.2, "8a7a2a"), (2.4, "7a2a8a")):
        tinte("luce", [[(x - 0.35, 3.0, 7.6), (x + 0.35, 3.0, 7.6), (x + 0.5, 3.0, 9.8), (x - 0.5, 3.0, 9.8)]], [c], c)
    note(((-1.7, 0.4, 5.9, 12, 0.9), (1.9, 0.4, 5.5, -10, 1.0), (2.3, 0.4, 4.2, 8, 0.7)), GIALLO)
    yield
    with posed((-0.3, 0, 0), (0, 5, 0)):
        cavalluccio("acqua", "corallo", right=(1.35, -1.2, 3.9, "presa"), left=(-1.45, -0.8, 2.0, "presa"), mouth="oh", open_=0.45, tilt=16, look=(0.25, -1, 0.7), iris="c0503a")
        berretto((0, 0, 4.55), 0.8, MAGENTA, -1)
    with posed((1.35, -1.3, 6.35), (0, 184, 0)):
        spazzolone((0, 0, -0.2), (0, 0, 0), 1.0, CIANO)
    strokes((1.35, -1.5, 6.4), (150, 180, 205, 30, 0, -25), 0.75, 1.1, "ffffff")
    for x, z in ((0.5, 6.3), (2.2, 6.2)):
        ball("calcinaccio", (x, -0.6, z), 0.11, vivo("8a7af0"))
    return view((0.1, 0, 3.6), 66)


def card_96():
    """Spelanocchio il Pinnato: ha dato il cinque a una razza. Non quella con la coda, l'altra."""
    bar("viola", seed=9, sign=("stella", GIALLO, CIANO))
    yield
    with posed((-0.2, 0, 0), (0, -4, 0)):
        pesce("ciano", "arancio", w=1.2, h=3.5, crest=1.1, left=(-1.7, -0.8, 1.6, "pinna"), mouth="boh", open_=0.55, look=(0.7, -1, 0.2), tilt=6)
    m = vivo("f0f4ff", 0.1, keep=0.15)
    tube("gesso", [(0.6, -0.3, 1.95, 0.3), (1.35, -0.9, 1.75, 0.46), (1.65, -1.3, 2.5, 0.52), (1.75, -1.4, 3.6, 0.66)], m)
    fan((1.78, -1.55, 4.0), 84, 0.95, 90, "arancio", n=4)
    tube("fascia", [(1.5, -1.5, 2.0, 0.07), (0.7, -1.0, 3.0, 0.07), (-0.1, -0.85, 3.5, 0.07)], vivo(MAGENTA, 0.2))
    cuori([(1.75, -2.15, 3.35, 0.42)], MAGENTA)
    disegno((1.6, -1.92, 2.6), "2a8ae0", 0.26, "stella")
    disegno((1.75, -2.2, 3.95), "7a5af0", 0.25, "pesce", "e050b0")
    scintille(((2.3, -1.6, 5.2, 0.3), (1.3, -1.6, 5.4, 0.25)), GIALLO)
    return view((0.15, 0, 2.85), 61)


def card_97():
    """Riccopone Fuori dal Branco: voleva solo un abbraccio di gruppo. Il gruppo aveva da fare."""
    fondale(school=False, seed=9, ship=True)
    yield
    squalo("viola", h=4.3, w=1.3, right=(2.05, -1.2, 3.0, "aperta"), left=(-2.05, -1.2, 3.0, "aperta"), mouth="urlo", open_=1.0, look=(0, -1, 0.1), iris="e05ab8", pupil=0.62)
    cuori([(-0.75, -1.6, 5.0, 0.5), (0.05, -1.6, 5.5, 0.7), (0.85, -1.6, 5.0, 0.42)], PINK)
    for i, (x, z, a, t) in enumerate(((2.15, 5.1, 35, 1), (2.35, 1.6, -20, 1), (1.75, 0.75, -35, 1), (-2.2, 5.0, 35, -1), (-2.35, 1.7, -20, -1), (-1.7, 0.7, -30, -1), (2.45, 4.0, 10, 1), (-2.45, 4.0, 10, -1))):
        pesciolino((x, -1.7, z), 0.8, (GIALLO, CIANO, ACQUA)[i % 3], a, turn=t)
        s = -t
        righe(((x + s * 0.65, z - math.sin(math.radians(a)) * 0.45, x + s * 0.95, z - math.sin(math.radians(a)) * 0.65),), y=-1.7, r=0.035)
    return view((0, 0, 2.95), 61)


def card_98():
    """Buzilla Senza Lisca: cercava l'uscita. L'idraulico cerca lui."""
    bagno("blu", mirror=None)
    m = vivo("ffb05a", 0.7, keep=0.4)
    g = vivo("ffe0a0", 0.7, keep=0.4)
    for p in ([(-4, 1.0, 6.2, 0.55), (-1.4, 1.0, 6.2, 0.55), (-1.1, 1.0, 5.9, 0.55), (-1.1, 0.9, 4.95, 0.55)], [(1.5, 0.9, 5.5, 0.55), (1.5, 1.0, 6.4, 0.55), (1.8, 1.0, 6.7, 0.55), (4, 1.0, 6.7, 0.55)],
              [(1.5, 0.9, 1.9, 0.55), (1.5, 1.0, 1.2, 0.55), (1.2, 1.0, 0.8, 0.55), (-4, 1.0, 0.8, 0.55)]):
        tube("tubo", p, m, per=6)
    for x, z in ((-1.1, 4.95), (1.5, 5.45), (1.5, 1.95)):
        lathe("flangia", [(0.45, -0.18), (0.78, -0.18), (0.78, 0.18), (0.45, 0.18), (0.45, -0.18)], g, (x, 0.9, z), seg=28)
    yield
    murena([(-1.1, 0.8, 5.1, 0.42), (-1.15, 0.4, 4.0, 0.46), (-0.8, -0.2, 2.9, 0.5), (0.1, -0.6, 2.6, 0.52), (0.55, -0.7, 3.4, 0.55), (0.0, -0.9, 4.2, 0.62)], "magenta", "acqua", mouth="boh", head=1.0, look=(0.8, -1, -0.2), open_=1.0)
    tube("ansa", [(1.5, 0.8, 5.5, 0.42), (1.55, 0.2, 4.4, 0.44), (1.6, 0.0, 3.6, 0.45), (1.55, 0.3, 2.8, 0.44), (1.5, 0.8, 1.9, 0.42)], k.skin("ansa", 0.5, "ff62d6"))
    o = bpy.context.scene.objects["ansa"]
    k.paint(o.data, lambda p, n: mix(rgb("9420a8"), rgb("ff62d6"), step(-0.6, 0.4, n.z - n.y * 0.3)) if (p.z * 1.6) % 1 > 0.35 else rgb("62ffc0"))
    tube("coda", [(-2.0, 0.6, 1.1, 0.36), (-2.1, 0.1, 1.9, 0.26), (-1.7, -0.2, 2.4, 0.14), (-1.4, -0.2, 2.1, 0.04)], k.skin("coda", 0.5, "ff62d6"))
    k.paint(bpy.context.scene.objects["coda"].data, lambda p, n: mix(rgb("9420a8"), rgb("ff62d6"), step(-0.6, 0.4, n.z - n.y * 0.3)))
    gocce([(-0.5, -1.2, 1.7), (0.5, -1.2, 1.4), (2.0, -0.4, 1.0)], 0.9)
    return view((0, 0, 3.4), 66)


# le Ultra rare

def card_99():
    """Blagadorso della Pista Allagata: ammiraglio di una flotta. La flotta era un volantino."""
    allagata(0.7, tone="viola", water="2a2a9a", seed=12, leak=2.6, palla_=(-1.9, 3.4, 7.6, 0.75), duck=((-2.4, -1.6), (2.4, -2.0), (2.6, 2.6)))
    yield
    paper, shade = "f4f0ff", "a8a0e8"
    with posed((0, 0, 0.55), (0, -8, 0)):
        y = -1.0
        tinte("barca", [[(-2.5, y, 1.75), (0, y - 0.1, 0.95), (1.45, y, 0.0), (-1.45, y, 0.0)], [(2.5, y, 1.75), (0, y - 0.1, 0.95), (1.45, y, 0.0)]], ["8e88d8", "7068c0"], CIANO)
        with posed((0, 0, 0.25), (0, 0, 0), 0.92):
            granchio("corallo", legs=1, right=(1.75, -0.8, 3.4, "chela", 85), left=(-1.8, -0.8, 2.6, "chela", 110), mouth="riso", claw=0.95, stance=0.75, open_=0.6, belly=None, stalk=0.75)
        hat = [[(-1.25, -0.95, 3.35), (0, -1.0, 3.55), (0, -0.95, 4.75)], [(1.25, -0.95, 3.35), (0, -1.0, 3.55), (0, -0.95, 4.75)]]
        tinte("feluca", hat, ["c0b8f0", "9a90e0"], GIALLO)
        disegno((0, -1.12, 3.95), "e03a90", 0.28, "stella")
        tube("cannocchiale", [(1.55, -1.3, 3.5, 0.13), (2.0, -1.4, 3.75, 0.17), (2.5, -1.5, 4.0, 0.22)], vivo(GOLD, 0.8), per=2)
    cerchi_acqua(0, -0.4, 0.72, 2.1, 2)
    return view((0, 0, 2.95), 60)


def birillo(at, size=1.0, rot=(0, 0, 0), color=CIANO):
    """Un pesciolino in piedi, come un birillo."""
    t = empty(at, rot, size)
    m = vivo(color, 0.6)
    lathe("birillo", [(0, 0), (0.24, 0), (0.42, 0.55), (0.2, 1.15), (0.28, 1.5), (0.16, 1.8), (0, 1.84)], m, parent=t, seg=24)
    lathe("collare", [(0.2, 1.08), (0.25, 1.08), (0.25, 1.2), (0.2, 1.2), (0.2, 1.08)], luce(MAGENTA), parent=t, seg=24)
    for s in (-1, 1):
        ball("occhio", (s * 0.11, -0.22, 1.52), 0.1, luce("ffffff")).parent = t
        ball("pupilla", (s * 0.11, -0.31, 1.52), 0.045, flat(INK)).parent = t
        tube("pinna", [(s * 0.3, 0, 0.7, 0.1), (s * 0.62, 0, 0.95, 0.04)], m, per=2, seg=8).parent = t


def card_100():
    """Blatobrax Fuori dal Branco: è tornato a salutare il branco. Strike."""
    pista("notte", crowd=0, palla_=None, sign=((0, 5.0, 7.9), GIALLO, 1.0, "stella"))
    box("corsia", (4.2, 16, 0.05), flat("8a5ae0"), (0, -1, 0.03), bevel=0.01)
    for s in (-1, 1):
        neon([(s * 2.1, -5, 0.08), (s * 2.1, 5.3, 0.08)], CIANO, 0.06)
    yield
    for x, z, a, c in ((-1.95, 4.4, -50, CIANO), (-1.0, 5.5, -20, ACQUA), (0.35, 5.8, 15, CIANO), (1.55, 5.0, 45, ACQUA), (2.15, 3.3, 70, CIANO), (-2.3, 2.6, -80, ACQUA)):
        birillo((x, 0.6, z - 0.4), 0.72, (0, a, 0), c)
    with posed((0, -0.8, 0), (0, -10, 0)):
        palla("magenta", "giallo", z=1.95, r=1.6, feet=False, mouth="urlo", open_=0.9, right=(2.0, -1.2, 3.1, "pinna"), left=(-2.05, -1.2, 1.7, "pinna"), fins="ciano")
    strokes((0, -0.4, 2.1), range(20, 170, 25), 2.3, 2.75, GIALLO)
    righe(((-1.2, 0.15, -1.9, -0.4), (0, 0.05, 0, -0.6), (1.2, 0.15, 1.9, -0.4)), y=-2.8, r=0.06)
    return view((0, 0, 2.95), 56)


def card_101():
    """Frotolauro il Ballerino: un passo, un tacco, un dito in su. I tacchi sono del guardaroba."""
    pista("corallo", crowd=2, palla_=(1.6, 3.2, 7.7, 0.85), beams=((-4.2, 0.4), (-1.0, 0.2), (4.4, 1.0)))
    yield
    with posed((-0.15, 0, 0.9), (0, 9, 8)):
        squalo("acqua", h=4.1, w=1.05, feet=False, right=(1.55, -0.8, 4.7, "punta"), left=(-1.55, -1.0, 1.7, "aperta"), mouth="riso", open_=0.55, tilt=-10)
        for s, x2 in ((-1, -1.25), (1, 0.8)):
            tube("pantalone", [(s * 0.35, -0.05, 1.35, 0.55), (s * 0.55 + (x2 - s * 0.55) * 0.4, -0.1, 0.75, 0.42), (x2, -0.2, 0.05, 0.62)], vivo(MAGENTA, 0.7))
            box("tacco", (0.75, 0.95, 0.22), vivo(GIALLO, 0.6), (x2, -0.45, -0.62), bevel=0.06)
            ball("scarpa", (x2, -0.5, -0.4), (0.36, 0.55, 0.24), vivo(VIOLA, 0.7))
        lathe("cintura", [(0.95, 0), (1.08, 0), (1.08, 0.25), (0.95, 0.25), (0.95, 0)], vivo(GOLD, 0.8), (0, 0, 1.5)).scale = (1, 0.85, 1)
        disegno((0, -1.02, 1.62), MAGENTA, 0.24, "stella")
        for i in range(26):
            a = i * 2.4
            q = math.sqrt((i + 0.5) / 26)
            ball("ricci", (math.cos(a) * q * 1.15, 0.45 + 0.25 * math.sin(i), 4.25 + math.sin(a) * q * 0.75 + 0.25), 0.45, vivo("ff8a3a", 0.1))
    scintille(((1.9, -1.4, 5.6, 0.45), (-2.0, -1.4, 4.4, 0.35), (2.2, -1.4, 1.6, 0.35)))
    return view((0, 0, 3.3), 60)


def card_102():
    """Sgraccodorso della Fossa delle Marianne: insegna accesa, porta aperta, ingresso libero. Uscita no."""
    fossa(seed=18, vents=False, lights=18, deep="05081f")
    yield
    with posed((0, 0.6, 0), (0, 0, 0), (1.45, 1.2, 1.5)):
        rana("notte", fins="viola", mouth=None, lure=None, legs=False, teeth=False, eyes=((-0.62, 2.62, 0.3), (0.62, 2.62, 0.3)), open_=0.55, tilt=14, look=(0, -1, -0.5), iris="e0c02a", right=(1.75, -0.3, 1.0, "pinna"), left=(-1.75, -0.3, 1.0, "pinna"))
    # la bocca è la porta del locale
    y = -1.5
    lathe("gola", [(0, 0), (1.62, 0), (1.62, 0.05), (0, 0.05)], luce("5a1450"), (0, y + 0.35, 1.45), (90, 0, 0), seg=48)
    lathe("fondo", [(0, 0), (1.1, 0), (1.1, 0.05), (0, 0.05)], luce("8a2070"), (0, y + 0.29, 1.35), (90, 0, 0), seg=48)
    cerchio((0, y + 0.2, 1.45), 1.68, "b9a0ff", 0.13)
    for i in range(9):
        a = math.radians(158 - i * 17)
        p = V((math.cos(a) * 1.62, y + 0.1, 1.45 + math.sin(a) * 1.62))
        monsters.teeth([(p, p.lerp(V((p.x * 0.96, y - 0.1, 1.45)), 0.42 if i % 2 else 0.3), 0.2)], "fffbe0")
    for x, h in ((-1.25, 1.1), (1.25, 1.1), (-0.95, 0.7), (0.95, 0.7)):
        monsters.teeth([(V((x, y, 0.25)), V((x * 0.97, y - 0.1, 0.25 + h)), 0.19)], "fffbe0")
    with posed((0, y + 0.1, 0), (0, 0, 0)):
        box("tappeto", (1.3, 3.6, 0.05), vivo(RED, 0.2), (0, -0.9, 0.05), bevel=0.02)
    tube("canna", [(0, -0.3, 4.3, 0.14), (0.3, -0.2, 5.6, 0.11), (1.1, -1.2, 6.1, 0.09), (1.45, -1.7, 5.75, 0.08)], vivo(tinta("notte"), 0.4))
    disegno((1.35, -1.8, 5.1), GIALLO, 0.72, "freccia", GIALLO).rotation_euler[1] = math.radians(140)
    ball("lucina", (1.45, -1.75, 5.65), 0.16, luce("fff6b0"))
    cordone(((-1.95, -2.4), (-0.95, -2.9)), h=1.1)
    for i, (x, z, c) in enumerate(((0.0, 0.75, GIALLO), (-1.45, 1.15, CIANO), (-2.15, 2.0, ACQUA))):
        pesciolino((x, -2.7, z), 0.72, c, 8, turn=1)
    return view((0, 0, 2.95), 60)


def card_103():
    """Spebirello il Pinnato: la fila dietro di lui non ha mai visto il palco."""
    palco("acqua", spot="123f5c", curtain="2a3aa8")
    yield
    tips = (MAGENTA, GIALLO, VIOLA, CIANO, "ff7c6c", GIALLO, MAGENTA, CIANO, VIOLA)
    for i in range(9):
        a = 90 + (i - 4) * 23
        q = math.radians(a)
        r = 2.75 - abs(i - 4) * 0.12
        fan((0, 0.75 + 0.03 * i, 1.7), a, r, 30, "acqua", tips[i], n=2, dip=0.1, oval=0.45, wave=0.03)
        p = (math.cos(q) * r * 0.84, 0.55, 1.7 + math.sin(q) * r * 0.84)
        ball("occhiello", p, (0.25, 0.06, 0.25), luce(tips[i]))
        ball("occhiello", (p[0], 0.47, p[2]), (0.13, 0.05, 0.13), flat(INK))
    pesce("viola", "acqua", w=1.05, h=3.2, crest=0.7, right=(1.6, -0.9, 1.4, "pinna"), left=(-1.6, -0.9, 1.4, "pinna"), mouth="ghigno", open_=0.4, tilt=-14)
    return view((0, 0, 2.65), 70)


def card_104():
    """Grurulauro Fuori dal Branco: tecnicamente è sopra. Il branco non è stato consultato."""
    fondale(school=False, seed=11, ship=True)
    yield
    rng = random.Random(7)
    for i in range(26):
        a, q = rng.uniform(-1, 1), rng.uniform(-1, 1)
        x = a * 2.2
        pesciolino((x, -0.9 + q * 0.7, 1.75 + 0.55 * q * (1 - abs(a)) + 0.18 * math.sin(a * 5)), rng.uniform(0.75, 0.95), rng.choice((CIANO, "7aa0ff", ACQUA)), 8, turn=1)
    with posed((-0.2, 0.2, 2.15), (0, 7, 12), 0.92):
        pesce("arancio", "magenta", w=1.15, h=3.3, right=(1.5, -1.3, 2.0, "presa"), left=(-1.7, -0.8, 3.4, "presa"), mouth="urlo", open_=0.75, look=(0.5, -1, 0))
        with posed((0, 0, 3.3), (0, 6, 0)):
            cilindro((0, 0, 0), 0.62, color="6a4ad8", band=GIALLO)
    for x, z in ((2.35, 1.95), (2.0, 1.55)):
        tube("redini", [(1.35, -1.25, 3.85, 0.04), (1.9, -1.4, 2.9, 0.04), (x, -1.6, z, 0.04)], luce(GIALLO), seg=6)
    t = [(-1.75, -0.7, 5.25, 0.04), (-2.2, -0.9, 5.9, 0.035), (-1.9, -1.0, 6.4, 0.03), (-2.4, -1.1, 6.7, 0.02)]
    tube("frusta", t, vivo(MAGENTA, 0.3))
    righe(((-2.7, 2.2, -2.2, 2.25), (-2.8, 1.6, -2.35, 1.65), (-2.6, 1.05, -2.0, 1.15)))
    return view((0, 0, 3.4), 60)


def card_105():
    """Blaladorso il Ballerino: carica sette giri, balla tre minuti, riposa trent'anni."""
    lento("viola", moon=(0, 4.5, 2.9), clock=None, hearts=((-2.5, 7.0, 0.8), (2.6, 6.6, 0.6)), spot="2a1c6a")
    yield
    box("carillon", (3.6, 2.2, 1.35), vivo("ff8ac8", 0.5, keep=0.4), (0, -0.1, 0.7), bevel=0.14)
    box("fascia", (3.7, 2.3, 0.2), vivo(GOLD, 0.8), (0, -0.1, 1.35), bevel=0.06)
    box("fascia", (3.7, 2.3, 0.2), vivo(GOLD, 0.8), (0, -0.1, 0.12), bevel=0.06)
    for x in (-1.1, 0, 1.1):
        cuori([(x, -1.27, 0.75, 0.42)], GIALLO if x else CIANO)
    tube("molla", [(math.cos(i * 0.8) * 0.3, -0.1 + math.sin(i * 0.8) * 0.3, 1.45 + i * 0.035, 0.05) for i in range(28)], vivo("d8e4ff", 0.9), per=3, seg=8)
    with posed((0, -0.1, 1.75), (0, -7, 0), 0.85):
        medusa("perla", "magenta", z=3.0, r=1.3, mouth="riso", open_="dorme", right=(1.0, -0.6, 5.0, "tent"), left=(-1.0, -0.6, 5.0, "tent"), long=2.0, sway=0.12, dots="giallo")
        tutu((0, 0, 1.95), 1.75, PINK)
    with posed((2.05, -0.3, 0.75), (0, 0, 0)):
        tube("chiave", [(-0.3, 0, 0, 0.09), (0.35, 0, 0, 0.09)], vivo(GOLD, 0.9), per=2)
        for s in (-1, 1):
            cerchio((0.5, 0, s * 0.3), 0.27, GOLD, 0.085)
    archi((2.55, -0.6, 0.75), 0.85, ((-50, 50),), GIALLO)
    note(((-2.2, -1.0, 3.3, 10, 0.75), (1.9, -1.0, 4.9, -8, 0.65)), GIALLO)
    return view((0.4, 0, 3.35), 56)


def card_106():
    """Patruzilla della Pista Allagata: e questo tappo a cosa serv"""
    wall, base, _ = TONI["blu"]
    parete(wall, base)
    z0 = 0.5
    faces, tones = [], []
    pal = ("0f3f86", "1550a0", "1a66b8", "0c3474")
    n = 40
    for j in range(16):
        r0, r1 = 0.35 + j * 0.42, 0.35 + (j + 1) * 0.42
        h = lambda r: z0 - 1.6 * math.exp(-(r - 0.35) * 0.9)  # noqa: E731
        for i in range(n):
            a0, a1 = (math.tau * (i + e) / n for e in (0, 1))
            q = lambda a, r: (math.cos(a) * r, -0.9 + math.sin(a) * r * 0.85, h(r))  # noqa: E731
            faces.append([q(a0, r0), q(a1, r0), q(a1, r1), q(a0, r1)])
            tones.append(pal[int((i / n * 4 + j * 0.45) % 4)])
    tinte("gorgo", faces, tones, "3a9ae0")
    box("acqua", (60, 40, 0.1), luce("0f3f86"), (0, 24.5, z0 - 0.1), bevel=0.01)
    for w in range(3):
        neon([(math.cos(a) * r, -0.9 + math.sin(a) * r * 0.85, z0 + 0.04 - 1.6 * math.exp(-(r - 0.35) * 0.9)) for a, r in ((w * 2.1 + i * 0.22, 0.5 + i * 0.11) for i in range(26))], "7adcff", 0.045, per=2)
    specchi((-1.9, 3.3, 7.5), 0.75, 2)
    yield
    with posed((0, 1.1, 0.35), (0, 6, 0)):
        polpo("corallo", h=0.4, up=((1.8, -1.2, 4.6, 0), (-2.1, -0.8, 3.2)), down=5, wide=1.3, mouth="oh", open_=1.0, look=(0, -1, -0.8), suck="giallo", pupil=0.32)
    with posed((2.25, -0.25, 4.85), (0, 12, 0)):
        lathe("tappo", [(0, 0), (0.42, 0), (0.55, 0.42), (0, 0.42)], vivo(MAGENTA, 0.5), (0, 0, -0.55))
        cerchio((0, -0.05, 0.02), 0.16, "e8f0ff", 0.05)
    tube("catena", [(2.25, -0.35, 4.3, 0.045), (1.9, -1.2, 2.6, 0.045), (0.9, -1.5, 1.0, 0.045), (0.1, -1.0, -0.6, 0.045)], luce("d8e8ff"), seg=8)
    paperella((-1.7, -2.2, 0.3), 0.85, (0, 22, 20))
    paperella((1.5, -2.0, 0.1), 0.7, (0, -28, 200), MAGENTA)
    pattino((-0.75, -1.6, -0.2), (20, 30, 40), 0.7, CIANO)
    return view((0, 0, 2.7), 62)


def card_107():
    """Blazziffo della Pista Allagata: tuffo a bomba. La pista è diventata allagata adesso."""
    allagata(0.45, tone="magenta", water="3a2090", seed=13, leak=None, palla_=(2.0, 3.6, 7.9, 0.7), duck=((-2.4, 2.8),), crowd=3)
    yield
    with posed((0, -0.2, 2.35), (0, -10, 0), 0.95):
        blob("acqua", "urlo", open_="dorme" if False else 0.25, tilt=-14, right=(1.95, -0.9, 3.2, "aperta"), left=(-1.95, -0.9, 3.2, "aperta"), sag=0.95, fins="magenta", nose=True)
        for s in (-1, 1):
            ball("piede", (s * 0.75, -1.15, 0.2), (0.42, 0.3, 0.5), vivo("62ffc0", 0.5))
        lathe("cuffia", [(1.15, 0), (1.12, 0.35), (0.85, 0.75), (0, 0.98)], vivo(MAGENTA, 0.7), (0, 0, 2.55))
    for i in range(18):
        a = i * math.tau / 18
        x, y = math.cos(a) * 1.75, -0.4 + math.sin(a) * 1.2
        h = 1.1 + 0.5 * (i % 2) + 0.25 * (i % 3)
        tube("schizzo", [(x * 0.85, y, 0.3, 0.3), (x * 1.05, y, h * 0.6, 0.2), (x * 1.3, y, h, 0.09)], vivo("6ac8ff", 0.7, keep=0.2))
        ball("goccia", (x * 1.45, y, h + 0.35), 0.12, luce("9ae8ff"))
    gocce([(-2.3, -1.4, 4.4), (2.3, -1.4, 4.2), (-1.6, -1.4, 1.9), (1.7, -1.4, 2.0)], 1.1)
    for x in (-0.9, 0, 0.9):
        righe(((x, 5.9 + 0.2 * abs(x), x, 6.8),), "ffffff")
    return view((0, 0, 3.4), 62)


def card_108():
    """Cicfolauro il Pinnato: ha seguito il codice d'abbigliamento. Era una pinna sola, minimo."""
    palco("magenta", spot="501850", curtain="6a2aa8", lights=True)
    yield
    for ring, (n, r, z, y, c, t) in enumerate(((11, 2.95, 3.0, 0.95, "viola", GIALLO), (9, 2.25, 2.9, 0.7, "magenta", CIANO), (9, 1.6, 2.8, 0.45, "arancio", MAGENTA))):
        for i in range(n):
            a = -20 + 220 * i / (n - 1)
            fan((0, y + 0.02 * i, z - 0.5), a, r, 34, c, t, n=2, dip=0.12, oval=0.4)
    for s in (-1, 1):
        fan((s * 0.75, -0.1, 0.9), 270 + s * 62, 1.7, 80, "ciano", GIALLO, n=5)
    pesce("ciano", "magenta", w=1.15, h=3.5, crest=0, right=(1.95, -0.9, 2.7, "pinna"), left=(-1.95, -0.9, 2.7, "pinna"), mouth="urlo", open_=0.6, tilt=-10)
    fan((0, -0.1, 3.15), 90, 1.35, 120, "giallo", MAGENTA, n=6)
    for i in range(7):
        a = math.pi * (0.12 + 0.76 * i / 6)
        ball("gemma", (math.cos(a) * 0.75, -0.78 - 0.1 * math.sin(a), 1.95 - math.sin(a) * 0.35), 0.1, luce((GIALLO, CIANO, PINK)[i % 3]))
    return view((0, 0, 2.95), 58)


# ---------------------------------------------------------------- Segrete e Leggendarie: una scena su misura, che segue la frase dell'Album

def card_109():
    """Taruzilla del Privé: balla da 300 anni. Il DJ non ha mai cambiato disco."""
    prive("4a2a8a", rope=None, sign=("stella", GOLD, MAGENTA), z=7.6)
    m = flat("b8a8e8")
    for s in (-1, 1):
        for i in range(4):
            neon([(s * 3.0, 4.4, 9.2), (s * (3.0 - 0.5 * i), 4.4, 7.4 + 0.45 * i)], "6a5ab8", 0.02, per=2)
        for r in (0.6, 1.1, 1.6):
            neon([(s * 3.0 - s * math.sin(q) * r * 0.9, 4.38, 9.2 - math.cos(q) * r) for q in (0, 0.4, 0.8, 1.1)], "6a5ab8", 0.02)
    yield
    with posed((-0.75, 0, 0), (0, -8, 0)):
        pesce("acqua", "viola", w=1.2, h=3.7, right=(1.5, -1.0, 1.75, "presa"), left=(-1.7, -0.8, 3.6, "pinna"), mouth=None or "ghigno", open_=0.42, tilt=10, pattern=spots("2a8a8a", 2.2), belly="perla", crest=0.8)
        for i in range(9):
            x = (i - 4) * 0.17
            l = 1.75 - abs(i - 4) * 0.2
            tube("barba", [(x, -0.98, 1.72, 0.12), (x * 1.3 + 0.08 * (-1) ** i, -1.2, 1.72 - l * 0.5, 0.11), (x * 1.1 - 0.06 * (-1) ** i, -1.15, 1.72 - l, 0.03)], vivo("e8f4ff", 0.1, keep=0.15), per=5, seg=10)
        for s in (-1, 1):
            tube("sopracciglio", [(s * 0.2, -1.12, 3.02, 0.06), (s * 0.5, -1.15, 3.2, 0.11), (s * 0.85, -0.95, 3.05, 0.05)], vivo("e8f4ff", 0.1, keep=0.15))
        for x, z, r in ((-1.0, 2.0, 0.2), (0.95, 2.75, 0.17), (-0.85, 2.9, 0.15), (0.85, 1.6, 0.15)):
            lathe("balano", [(0, 0), (r * 1.3, 0), (r * 0.6, r * 1.3), (r * 0.4, r * 1.3), (0, r * 0.8)], vivo("f0e0c8", 0.1), (x, -0.72, z), (70, 0, x * 40), seg=10)
    tube("bastone", [(0.75, -1.4, 0.05, 0.07), (0.85, -1.4, 1.95, 0.07), (0.7, -1.4, 2.3, 0.07), (0.45, -1.4, 2.15, 0.07)], vivo(GOLD, 0.5))
    # il grammofono e il disco consumato
    box("mobile", (1.35, 1.1, 0.8), vivo("a05ae0", 0.4, keep=0.4), (1.75, -0.4, 0.75), bevel=0.08)
    for x in (1.25, 2.25):
        for y in (-0.8, 0.0):
            tube("piede", [(x, y, 0.4, 0.08), (x, y, 0, 0.05)], vivo(GOLD, 0.6), per=2, seg=8)
    lathe("disco", [(0, 0), (0.6, 0), (0.6, 0.07), (0, 0.07)], vivo("2a2250", 0.8), (1.75, -0.4, 1.17), (4, 5, 0))
    lathe("etichetta", [(0, 0), (0.22, 0), (0.22, 0.1), (0, 0.1)], luce(MAGENTA), (1.75, -0.4, 1.17), (4, 5, 0))
    tube("braccio", [(2.2, 0.0, 1.2, 0.06), (2.25, 0.1, 2.0, 0.08), (2.1, 0.1, 2.5, 0.1)], vivo(GOLD, 0.8))
    lathe("tromba", [(0, 0), (0.12, 0), (0.22, 0.5), (0.5, 0.95), (1.0, 1.3), (0.96, 1.3)], vivo(GOLD, 0.7), (2.1, 0.1, 2.4), (55, -28, 0), seg=28)
    lathe("gola", [(0, 0.55), (0.3, 0.8), (0.88, 1.27)], flat("8a2a6a"), (2.1, 0.1, 2.4), (55, -28, 0), seg=28)
    note(((1.3, -1.4, 4.9, -8, 0.8), (2.2, -1.4, 5.3, 10, 0.7)), MAGENTA)
    return view((-0.1, 0, 2.95), 55)


def card_110():
    """Patmbabrax della Bolla: la sua lanterna attira le prede. Soprattutto i buttafuori."""
    stanza_bolle("notte", None, n=14, seed=15, big=False)
    yield
    with posed((0, 0.5, 0.25), (0, 0, 0), 1.0):
        rana("magenta", fins="ciano", mouth="riso", teeth=False, lure=None, open_=0.45, tilt=-10, look=(0, -1, 0.2), right=(2.0, -0.7, 1.7, "aperta"), left=(-2.0, -0.7, 1.7, "aperta"), pattern=spots("ff9ae8", 1.6))
    bollone((0, -0.9, 2.55), 2.62, CIANO, 0.07)
    lanterna((0, 0.3, 3.25), (0, -1.5, 5.6), 0.42, GIALLO, "magenta", "fff6b0")
    cerchio((0, -1.4, 5.6), 1.15, "8a7a2a", 0.04)
    for i, (x, z, s, a) in enumerate(((-1.75, 5.35, 0.5, 24), (1.75, 5.35, 0.5, -24), (-1.95, 0.35, 0.46, 14), (1.95, 0.35, 0.46, -14))):
        with posed((x, -1.75, z), (0, a, 0), s * 0.8):
            squalo(("blu", "notte")[i % 2], h=3.2, w=1.1, mouth="oh", open_=1.0, pupil=0.25, look=(-0.5 if x > 0 else 0.5, -1, 0.1 if z > 3 else 0.8), feet=True)
            papillon((0, -1.0, 1.55), 0.95)
            for q in (-1, 1):
                cerchio((q * 0.6, -1.0, 2.58), 0.2, GIALLO, 0.05)
    return view((0, 0, 3.3), 60)


def card_111():
    """Trufodorso lo Squamoso: non sa nuotare, ma sa fare la mossa del robot."""
    allagata(0.45, tone="viola", water="2a2a90", seed=14, leak=None, palla_=None, duck=((2.5, 3.0),), crowd=5, sign=((0, 5.0, 7.7), CIANO, 1.1, "onda", MAGENTA))
    yield
    parts = [((0, 0, 3.75), (1.05, 0.9, 0.8), (0, 0, 0), 4, 5), ((0, 0, 2.05), (1.0, 0.75, 0.8), (0, 0, 0), 4, 6)]
    tubes = [[(0, 0, 2.6, 0.4), (0, 0, 3.2, 0.4)]]
    for s in (-1, 1):
        parts.append(((s * 0.5, -0.1, 0.8), (0.34, 0.36, 0.6), (0, 0, 0), 4, 6))
    for s, up in ((1, 1), (-1, -1)):
        parts += [((s * 1.35, -0.1, 2.5), (0.55, 0.3, 0.3), (0, 0, 0), 4, 6), ((s * 1.85, -0.2, 2.5 + up * 0.65), (0.3, 0.3, 0.72), (0, 0, 0), 4, 6)]
        fan((s * 1.85, -0.25, 2.5 + up * 1.3), 90 * up, 0.75, 100, "corallo", n=3)
    metal = squame("4a58c8", 0.4)
    bestia(parts, tubes, "ciano", [(-0.45, 3.95, 0.38), (0.45, 3.95, 0.38)], bocca("denti", 0, 3.3, 2.0), (), "corallo", pattern=lambda p, n: metal(p, n) if p.z < 3.0 else None, open_=0.75, iris="f0502a", pod=1.0)
    fan((0, 0.1, 4.45), 90, 1.0, 110, "corallo", GIALLO, n=5)
    for x, z in ((-1.35, 2.5), (1.35, 2.5), (-1.85, 2.5), (1.85, 2.5), (0, 2.75)):
        ball("bullone", (x, -0.55 if abs(x) < 1.5 else -0.6, z), 0.13, vivo("e8f0ff", 0.9))
    salvagente((0, -0.35, 1.35), 1.25, (68, 0, 0), thick=0.33)
    archi((1.85, -0.9, 2.5), 1.75, ((20, 45), (55, 75)), GIALLO)
    archi((-1.85, -0.9, 2.5), 1.75, ((200, 225), (235, 255)), GIALLO)
    cerchi_acqua(0, -0.1, 0.47, 1.4, 2)
    return view((0, 0, 3.0), 55)


def card_112():
    """Bugaldo il Ballerino: al privé entra solo chi ha almeno tre pinne."""
    prive("8a2a5a", rope=((1.0, 1.0), (2.9, 0.4)), sign=("corona", GOLD, CIANO), z=7.7)
    yield
    # il cartello: tre pinne
    box("cartello", (1.5, 0.14, 1.9), vivo("4a3ac8", 0.4), (1.95, -0.9, 3.0), bevel=0.1)
    tube("palo", [(1.95, -0.85, 0, 0.08), (1.95, -0.85, 2.1, 0.08)], vivo(GOLD, 0.7), per=2)
    lathe("base", [(0, 0), (0.5, 0), (0.45, 0.12), (0, 0.14)], vivo(GOLD, 0.7), (1.95, -0.85, 0))
    for i, z in enumerate((3.6, 3.0, 2.4)):
        fan((1.65, -1.05, z - 0.12), 65, 0.55, 80, "giallo", n=3, wave=0.02)
        neon([(2.1, -1.08, z), (2.25, -1.08, z - 0.13), (2.5, -1.08, z + 0.2)], ACQUA, 0.05, per=1)
    with posed((-0.65, 0, 0.95), (0, -12, 0)):
        pesce("magenta", "giallo", w=1.15, h=3.4, feet=False, crest=1.35, right=(1.6, -0.8, 3.5, "pinna"), left=(-1.6, -0.8, 1.7, "pinna"), mouth="riso", open_=0.55, tilt=-8)
        for i, a in enumerate((232, 270, 308)):
            q = math.radians(a)
            tube("gamba", [(0, 0, 0.75, 0.24), (math.cos(q) * 0.75, -0.1, 0.65 + math.sin(q) * 0.75, 0.15)], vivo("ff62d6", 0.5), per=3)
            fan((math.cos(q) * 0.7, -0.15, 0.65 + math.sin(q) * 0.7), a, 0.95, 85, "giallo", CIANO, n=4)
    # chi resta fuori: un'anguilla, zero pinne
    with posed((1.35, -2.0, 0), (0, 0, 0), 0.5):
        path = [(2.0, 0.4, 0.3, 0.1), (1.2, 0.2, 0.35, 0.3), (0.2, 0, 0.45, 0.4), (-0.4, -0.1, 1.1, 0.42), (0.0, -0.2, 2.1, 0.5)]
        beast([((0, -0.3, 2.2), (0.7, 0.75, 0.62))], [path], "ciano", [(-0.32, 2.45, 0.28), (0.32, 2.45, 0.28)], bocca("muso", 0, 1.95, 1.4), look=(-0.5, -1, 0.7), open_=0.65, tilt=16)
        gocce([(0.85, -0.8, 2.4)], 1.3)
    archi((-0.65, -1.4, 0.4), 1.6, ((195, 225),), GIALLO)
    return view((-0.1, 0, 3.05), 54)


def card_113():
    """Bronganocchio della Fossa delle Marianne: gara di lento con una vongola. Non si è mai aperta."""
    fossa(seed=20, lights=26, vents=False)
    lathe("riflettore", [(0, 0), (2.7, 0), (2.7, 0.02), (0, 0.02)], luce("26307e"), (0, -0.3, 0.01), seg=64)
    yield
    with posed((-0.75, 0.1, 0), (0, 7, 0)):
        calamaro("corallo", "giallo", h=0.35, right=(1.75, -1.55, 2.55, "tent"), left=(0.35, -1.75, 1.35, "moncone"), mouth="riso", open_="dorme", lean=0.6)
    with posed((1.6, -0.75, 1.1), (0, 8, 0)):
        for s in (-1, 1):
            with posed((0, 0, 0.9), (0, 0, 0)):
                fan((0, s * 0.12, -0.95), 90, 2.1, 160, "viola" if s < 0 else "ciano", PINK, n=8, dip=0.05, bulge=0.32 * -s * -1, wave=0.03, oval=0.12)
        neon([(math.cos(q) * 1.95, -0.05, -0.05 + math.sin(q) * 1.95) for q in (math.radians(12 + i * 13) for i in range(13))], "ffd8f8", 0.05)
        for s in (-1, 1):
            tube("gambetta", [(s * 0.3, 0, 0.05, 0.1), (s * 0.35, -0.05, -1.0, 0.09)], vivo("ccd4fa", 0.4), per=2)
            ball("piedino", (s * 0.36, -0.15, -1.0), (0.2, 0.3, 0.12), vivo(MAGENTA, 0.6))
    coppa((-2.2, -1.7, 0), 0.8)
    cuori([(-1.9, -1.4, 5.0, 0.55), (-1.3, -1.4, 5.7, 0.38), (0.9, -1.4, 4.9, 0.3)])
    return view((0.35, 0, 2.95), 56)


def card_114():
    """Patccoldo lo Squamoso: le sue bolle hanno il ritmo. Le altre bolle no."""
    palco("blu", spot="1c2f70", curtain="3a3ab8", lights=False)
    neon([(-3.2, 3.6, 5.3 + 0.0), (3.2, 3.6, 5.3)], "3a4ab8", 0.03)
    for i in range(1, 5):
        neon([(-3.2, 3.6, 5.3 + i * 0.4), (3.2, 3.6, 5.3 + i * 0.4)], "3a4ab8", 0.03)
    yield
    with posed((0, 0, 0), (0, 0, 0)):
        pesce("giallo", "magenta", w=1.25, h=3.4, belly=None, pattern=squame("e0703a", 0.4), right=(1.65, -1.1, 3.0, "presa"), left=(-1.7, -1.0, 2.7, "pinna"), mouth="oh", open_="dorme", crest=1.1)
        papillon((0, -1.05, 1.25), 0.85, CIANO)
    tube("bacchetta", [(1.6, -1.4, 2.9, 0.05), (2.15, -1.6, 4.0, 0.03)], luce("ffffff"), per=2)
    seq = [(-0.35, 3.55, 0.2), (-1.0, 4.3, 0.34), (-1.9, 4.9, 0.4), (-0.75, 5.35, 0.42), (0.35, 4.95, 0.4), (1.25, 5.6, 0.44), (2.1, 5.05, 0.36)]
    for i, (x, z, r) in enumerate(seq):
        cerchio((x, -1.3, z), r, (CIANO, PINK, GIALLO)[i % 3], 0.05)
        cerchio((x, -1.35, z), r * 0.74, "e8fbff", 0.035, (115, 160))
        if r > 0.3:
            note(((x - 0.2 * r / 0.4, -1.3, z - 0.18, 0, 0.62 * r / 0.4),), (GIALLO, CIANO, PINK)[i % 3])
    # le bolle senza ritmo
    for x, z, r in ((-2.1, 0.9, 0.34), (2.1, 0.8, 0.38)):
        bolle([(x, -1.3, z, r)])
        for s in (-1, 1):
            ball("occhio", (x + s * r * 0.34, -1.3 - r * 0.9, z + 0.06), 0.07, luce("ffffff"))
        tube("broncio", [(x - r * 0.35, -1.3 - r * 0.95, z - 0.17, 0.02), (x, -1.32 - r * 0.98, z - 0.1, 0.025), (x + r * 0.35, -1.3 - r * 0.95, z - 0.17, 0.02)], luce("9af0ff"), seg=6)
    return view((0, 0, 3.0), 62)


def seppia(at, size=1.0, color="arancio", turn=1, shades_=False, rot=0):
    """Una seppia ammiratrice, col taccuino."""
    with posed(at, (0, rot, 18 * turn), size):
        parts = [((0, 0, 1.5), (0.8, 0.6, 0.95)), ((0, -0.15, 0.75), (0.68, 0.6, 0.5))]
        tubes = [[(x, -0.35, 0.55, 0.16), (x * 1.3, -0.65, 0.2, 0.1), (x * 1.5, -0.85, 0.35, 0.04)] for x in (-0.45, -0.15, 0.15, 0.45)]
        beast(parts, tubes, color, [(-0.32, 1.15, 0.27), (0.32, 1.15, 0.27)], bocca("oh", 0, 0.72, 1.3), [((turn * 1.05, -0.7, 1.7), "presa", (turn * 0.6, -0.2, 0.9), 0.8)], open_=1.0, look=(turn * 0.5, -1, 0.5), pattern=stripes("ffe0a0", 0.5, 0.5, 0.6))
        fan((-0.65, 0.1, 1.6), 180, 0.55, 150, color, n=4)
        fan((0.65, 0.1, 1.6), 0, 0.55, 150, color, n=4)
        box("taccuino", (0.6, 0.1, 0.75), vivo(WHITE, 0, keep=0.1), (turn * 1.05, -0.95, 2.1), (0, turn * 10, 0), bevel=0.03)
        if shades_:
            occhiali((0, -0.85, 1.2), 0.72, color=CIANO, r=0.36)


def card_115():
    """Tafoldo del Lento delle Tre: è così luminoso che le seppie gli chiedono l'autografo."""
    lento("notte", moon=None, clock=(-2.4, 7.6), hearts=(), spot="4a4420")
    for i in range(14):
        a = math.radians(i * 360 / 14 + 6)
        fascio((0, 3.6), (math.cos(a) * 9, 3.6 + math.sin(a) * 9), 0.3, 0.7, ("6a6026", "4a4420")[i % 2], 5.3 - 0.01 * i)
    yield
    medusa("giallo", "arancio", z=3.55, r=1.5, mouth="ghigno", open_=0.45, tilt=-10, right=(1.9, -1.4, 2.35, "presa"), left=(-2.0, -0.7, 4.4, "tent"), long=2.6, dots="perla")
    for r, c in ((1.95, "fff0a0"), (2.3, "d8b83a")):
        for a in range(20, 161, 20):
            q = math.radians(a + (0 if r < 2 else 10))
            neon([(math.cos(q) * r, 0.2, 3.7 + math.sin(q) * r), (math.cos(q) * (r + 0.32), 0.2, 3.7 + math.sin(q) * (r + 0.32))], c, 0.05, per=1)
    tube("penna", [(1.75, -1.75, 2.15, 0.03), (1.95, -1.75, 2.45, 0.08), (2.2, -1.75, 2.95, 0.08)], vivo(MAGENTA, 0.6), per=2)
    seppia((-1.75, -1.6, 0), 0.72, "corallo", 1, True)
    seppia((1.05, -2.2, 0), 0.68, "viola", 1)
    seppia((-0.35, -2.4, 0.05), 0.58, "ciano", -1)
    scintille(((-0.9, -1.8, 5.5, 0.4), (1.3, -1.8, 5.2, 0.35)), "ffffff")
    return view((0, 0, 3.0), 60)


def card_116():
    """Frozzipone del Lento delle Tre: la palla da discoteca in testa, per non pagare mai la luce."""
    wall, base, _ = TONI["notte"]
    terra("221c60")
    parete("16144a", base)
    for i in range(9):
        a = math.radians(18 + i * 18)
        fascio((0, 5.4), (math.cos(a) * 9, 5.4 + math.sin(a) * 9), 0.2, 0.6, ("6a1c70", "1c5a78", "6a5a1c")[i % 3], 5.35 - 0.01 * i)
    rng = random.Random(6)
    for i in range(46):
        x, z = rng.uniform(-4, 4), rng.uniform(0.8, 9)
        box("riflesso", (0.24, 0.02, 0.18), luce(rng.choice(("7a6ae0", "4aa0d0", "c05ac0", "c0a84a"))), (x, 5.25, z), (0, rng.uniform(-20, 20), 0), bevel=0.005)
    orologio((2.4, 4.9, 7.4), 0.85, 3, 0, CIANO)
    yield
    polpo("viola", h=0.0, up=((1.95, -1.2, 3.0, 0), (-1.95, -1.2, 2.2, 0)), down=6, mouth="ghigno", open_=0.5, tilt=-10, suck="giallo")
    specchi((0, 0, 4.85), 1.55, 9, cord=False, rot=(0, 10, 0))
    lathe("fascia", [(1.0, 0), (1.22, 0), (1.22, 0.22), (1.0, 0.22), (1.0, 0)], vivo(GOLD, 0.8), (0, 0, 3.55))
    # la lampada staccata e la bolletta strappata
    with posed((1.95, -1.4, 3.35), (0, 14, 0)):
        lathe("paralume", [(0, 0.75), (0.32, 0.75), (0.62, 0.1), (0.55, 0.1), (0, 0.6)], vivo("6a6ac0", 0.3), (0, 0, 0.1), seg=28)
        tube("stelo", [(0, 0, -0.5, 0.06), (0, 0, 0.4, 0.06)], vivo("c8d0f0", 0.7), per=2)
        lathe("base", [(0, 0), (0.34, 0), (0.3, 0.1), (0, 0.12)], vivo("c8d0f0", 0.7), (0, 0, -0.6))
    tube("cavo", [(2.05, -1.4, 2.75, 0.045), (2.35, -1.4, 1.9, 0.045), (1.8, -1.7, 1.2, 0.045), (2.2, -1.9, 0.6, 0.045)], vivo("c8d0f0", 0.3))
    box("spina", (0.3, 0.2, 0.3), vivo(MAGENTA, 0.5), (2.22, -1.9, 0.42), bevel=0.05)
    for s in (-1, 1):
        tube("polo", [(2.22 + s * 0.08, -1.9, 0.28, 0.03), (2.22 + s * 0.08, -1.9, 0.08, 0.03)], vivo("e8f0ff", 0.8), per=2, seg=6)
    for s, a in ((-1, -16), (1, 14)):
        with posed((-2.0 + s * 0.36, -1.75, 2.65), (0, a, 0)):
            box("bolletta", (0.55, 0.05, 1.05), vivo(WHITE, 0, keep=0.1), bevel=0.01)
            for i in range(3):
                box("riga", (0.36, 0.03, 0.06), luce("5a4ac0"), (0, -0.04, 0.2 - i * 0.22), bevel=0.005)
    disegno((-2.0, -1.9, 3.35), GIALLO, 0.01, "stella")
    return view((0, 0, 3.2), 60)


def saetta(points, color="fff6a0", r=0.07):
    for a, b in zip(points, points[1:]):
        tube("saetta", [(*a, r), (*b, r)], luce(color), per=2, seg=8)


def card_117():
    """Trunerello della Bolla: la medusa è la sua ex. Si sono lasciati in modo elettrizzante."""
    stanza_bolle("notte", None, n=12, seed=17, big=False)
    cuori([(-1.4, 4.9, 7.3, 0.7), (1.7, 4.9, 7.9, 0.5)], "7a2a7a")
    yield
    with posed((-1.05, -0.3, 0.15), (0, -7, 0), 1.0):
        pesce("ciano", "giallo", w=1.1, h=3.5, crest=0, left=(-1.35, -0.8, 1.8, "pinna"), right=(1.35, -1.0, 2.4, "pinna"), mouth="urlo", open_=1.0, look=(0.55, -1, 0.1), pupil=0.26)
        for i in range(9):
            a = math.radians(90 + (i - 4) * 17)
            d = V((math.cos(a), 0, math.sin(a)))
            c = V((0, 0, 2.95)) + d * 0.35
            tube("cresta", [(*c, 0.16), (*(c + d * 0.55 + V((0.12 * (-1) ** i, 0, 0))), 0.11), (*(c + d * (1.15 + 0.2 * (i % 2))), 0.02)], vivo((GIALLO, "ffb04a")[i % 2], 0.4), per=2, seg=8)
    with posed((1.45, -0.6, 1.55), (0, 9, 0), 0.72):
        medusa("magenta", "viola", z=3.1, r=1.35, mouth="muso", open_=0.42, tilt=14, look=(0.8, -1, 0.2), long=3.2, dots="giallo", left=(-1.9, -0.8, 2.0, "tent"), seed=3)
    saetta([(0.55, -1.7, 3.15), (0.2, -1.7, 3.45), (0.3, -1.7, 3.0), (-0.1, -1.7, 3.3), (0.0, -1.7, 2.75), (-0.35, -1.7, 2.95)], r=0.04)
    saetta([(0.75, -1.7, 1.9), (0.3, -1.7, 1.6), (0.35, -1.7, 1.95), (-0.15, -1.7, 1.55), (-0.1, -1.7, 1.2)], "9af0ff", 0.045)
    # il cuore spezzato
    for s in (-1, 1):
        with posed((0.35 + s * 0.42, -1.4, 5.55), (0, s * 14, 0), 1.35):
            neon([(0, 0, -0.42), (s * 0.42, 0, 0.02), (s * 0.36, 0, 0.34), (s * 0.12, 0, 0.36), (0, 0, 0.16)], "ff4a7a", 0.07)
            neon([(0, 0, 0.16), (0.1, 0, 0.04), (-0.08, 0, -0.1), (0.08, 0, -0.24), (0, 0, -0.42)], "ff4a7a", 0.06, per=1)
    for x, z, r in ((-1.9, 5.3, 0.2), (-1.5, 5.9, 0.27), (-2.15, 6.2, 0.16)):
        ball("fumo", (x, -0.4, z), r, vivo("a8b0e0", 0.1))
    cerchio((1.5, -1.4, 3.55), 1.65, PINK, 0.06)
    cerchio((1.5, -1.45, 3.55), 1.4, "ffe0f8", 0.05, (25, 60))
    return view((0.2, 0, 3.15), 53)


def card_118():
    """Riruzilla il Ballerino: fa il bagno ogni giorno. Non ha scelta."""
    pista("magenta", crowd=2, palla_=None)
    for s, c in ((-1, "4a1a70"), (1, "1a3a80")):
        fascio((s * 3.5, 9.5), (-s * 2.5, 0.2), 0.3, 1.2, c, 5.3)
    yield
    tube("doccia", [(2.4, 0.9, 0.2, 0.1), (2.4, 0.9, 6.2, 0.1), (2.1, 0.7, 6.9, 0.1), (1.1, 0.3, 7.0, 0.1), (0.75, 0.1, 6.8, 0.1)], vivo(GOLD, 0.8))
    lathe("soffione", [(0, 0), (0.55, 0), (0.6, 0.1), (0.15, 0.4), (0, 0.4)], vivo(GOLD, 0.8), (0.7, 0.0, 6.45), (0, 8, 0))
    for i in range(7):
        x = 0.7 + (i - 3) * 0.17
        for j in range(3):
            z = 6.1 - j * 0.42 - 0.12 * (i % 2)
            if abs(x) > 0.05 or z > 5.6:
                tube("getto", [(x + (x - 0.7) * j * 0.25, -0.1, z, 0.03), (x + (x - 0.7) * (j + 0.6) * 0.25, -0.1, z - 0.25, 0.03)], luce("8ae4ff"), per=2, seg=6)
    with posed((0, 0.1, 1.15), (0, -6, 0)):
        polpo("arancio", h=0.0, up=((2.0, -0.9, 3.5, 0), (-2.0, -0.7, 3.9), (1.85, -1.4, 2.0, 0), (-2.1, -1.3, 2.1, 0)), down=0, mouth="urlo", open_="dorme" if False else 0.4, tilt=-8, suck="perla")
        lathe("cuffietta", [(1.2, 0), (1.36, 0.02), (1.36, 0.18), (1.2, 0.2), (1.15, 0.6), (0.75, 1.05), (0, 1.25)], vivo(CIANO, 0.5), (0, 0.05, 3.25))
        for i in range(7):
            a = i * 2.4
            ball("pois", (math.cos(a) * 0.75, 0.05 - abs(math.sin(a)) * 0.95, 3.75 + 0.1 * i), 0.13, luce("ffffff"))
    lathe("vasca", [(0, 0), (1.5, 0), (2.0, 0.5), (2.3, 1.5), (2.5, 1.56), (2.45, 1.72), (2.15, 1.62), (0, 1.35)], vivo(GOLD, 0.9, keep=0.25), (0, -0.3, 0.45)).scale = (1, 0.7, 1)
    for x in (-1.35, 1.35):
        ball("ruota", (x, -1.1, 0.28), (0.14, 0.3, 0.3), vivo(MAGENTA, 0.7))
        ball("mozzo", (x, -1.42, 0.28), 0.1, vivo(WHITE, 0.6))
    disegno((0, -1.98, 1.2), MAGENTA, 0.5, "stella")
    rng = random.Random(3)
    for i in range(26):
        x = -2.25 + i * 0.18
        ball("schiuma", (x, -1.55 + abs(x) * 0.3 + rng.uniform(-0.1, 0.1), 2.2 + rng.uniform(-0.06, 0.16)), rng.uniform(0.2, 0.34), vivo("e4f2ff", 0.4, keep=0.12))
    paperella((-1.35, -1.75, 2.35), 0.62, (0, 0, 200))
    with posed((2.25, -1.2, 4.55), (0, 165, 0)):
        tube("spazzola", [(0, 0, 0.9, 0.07), (0, 0, -0.3, 0.07)], vivo("ff8a4a", 0.4), per=2)
        ball("setole", (0, -0.05, -0.5), (0.3, 0.2, 0.36), vivo(GIALLO, 0.1))
    box("sapone", (0.75, 0.4, 0.45), vivo(PINK, 0.7), (1.65, -1.7, 3.35), (0, 18, 0), bevel=0.15)
    bolle([(1.1, -1.8, 3.9, 0.16), (2.2, -1.7, 2.75, 0.2), (-2.3, -1.6, 2.9, 0.22), (-1.2, -1.6, 5.6, 0.2), (-1.8, -1.5, 6.1, 0.28), (1.9, -1.4, 5.7, 0.16)])
    note(((-1.0, -1.2, 6.6, -8, 0.75),), GIALLO)
    return view((0, 0, 3.35), 57)


def card_119():
    """Cicfonocchio della Fossa delle Marianne: ha chiesto al DJ di abbassare. Il DJ ha detto sì."""
    fossa(seed=22, vents=False, lights=16, deep="04061c", far=False, gap=2.9)
    yield
    with posed((0, 1.9, -0.3), (0, 0, 0), 1.75):
        calamaro("viola", "magenta", h=0.15, legs=6, right=(1.35, -1.35, 1.55, "punta"), left=(-1.35, -1.2, 2.35, "tent"), mouth="muso", open_=0.55, tilt=12, look=(0.1, -1, -0.65), iris="f0c02a", eyes=((-0.46, 2.2, 0.42), (0.46, 2.2, 0.42)), pattern=lambda p, n: tinta("magenta") if p.z > 3.4 and math.sin(p.z * 9) > 0.55 else None)
    console((0, -2.1, 0), 3.0, 1.1, "4a48c8", sign=None)
    # la manopola del volume, enorme
    lathe("manopola", [(0, 0), (0.62, 0), (0.55, 0.32), (0, 0.34)], vivo("e0e8ff", 0.8), (1.0, -2.68, 0.62), (90, 0, 0), seg=28)
    neon([(1.0, -3.05, 0.62), (0.68, -3.05, 0.32)], RED, 0.06)
    for i in range(9):
        a = math.radians(230 - i * 35)
        ball("tacca", (1.0 + math.cos(a) * 0.8, -2.72, 0.62 + math.sin(a) * 0.8), 0.06, luce((ACQUA if i < 2 else "3a3a6a")))
    archi((1.0, -2.8, 0.62), 1.02, ((100, 165),), GIALLO)
    neon([(1.0 + math.cos(math.radians(165)) * 1.02 + 0.22, -2.8, 0.98), (1.0 + math.cos(math.radians(165)) * 1.02, -2.8, 0.86), (1.0 + math.cos(math.radians(165)) * 1.02 - 0.14, -2.8, 1.08)], GIALLO, 0.05, per=1)
    # il DJ, minuscolo
    with posed((-0.55, -2.0, 1.12), (0, 0, 0), 0.36):
        pesce("giallo", "corallo", w=1.15, h=3.3, right=(1.4, -0.7, 3.2, "pinna"), left=(-1.4, -0.7, 3.2, "pinna"), mouth="riso", open_=1.0, pupil=0.28, look=(0.1, -1, 0.7))
        cuffie((0, 0, 3.2), 1.0, pad=MAGENTA, wide=1.15, drop=1.0)
    gocce([(-1.15, -2.2, 2.3), (0.05, -2.2, 2.35)], 0.7)
    note(((-1.75, -2.2, 0.9, 10, 0.5),), "3a5ac0")
    return view((0, 0, 3.6), 56)


def card_120():
    """Mortoldo lo Squamoso: dicono che sia arrivato prima della festa. La festa è iniziata per lui."""
    parete("2a1c70", "8a4ad0")
    terra("2a1a68")
    for i in range(15):
        a = math.radians(i * 180 / 14)
        fascio((0, 3.4), (math.cos(a) * 11, 3.4 + math.sin(a) * 11), 0.4, 0.95, ("7a5a1c", "6a1c68", "1c4a80")[i % 3], 5.4 - 0.01 * i)
    for i in range(5):
        box("gradino", (5.6 - i * 0.55, 1.0, 0.36), flat("7a4ad0"), (0, 0.0 + i * 0.75, 0.18 + i * 0.36 - 0.36), bevel=0.04)
        neon([(-2.7 + i * 0.27, -0.52 + i * 0.75, 0.36 * i + 0.0), (2.7 - i * 0.27, -0.52 + i * 0.75, 0.36 * i + 0.0)], (MAGENTA, CIANO)[i % 2], 0.045)
    folla(11, (-3.0, -2.3, 2.4, 3.1), -0.9, "3a34a0", (1.3, 1.8))
    yield
    gold = [rgb(c) for c in ("ffe88a", "ffc83a", "fff6d0", "ffb02a", "ffd860")]

    def scaglie(p, n):
        row = math.floor(p.z / 0.24)
        u = ((p.x + p.y * 0.6) / 0.4 + 0.5 * (row % 2)) % 1 - 0.5
        v = p.z / 0.24 - row
        if abs(math.hypot(u * 1.5, v * 0.95) - 0.8) < 0.15:
            return rgb("c0502a")
        return gold[(int(math.floor((p.x + p.y * 0.6) / 0.4 + 0.5 * (row % 2))) * 3 + row * 2) % 5]
    for s in (-1, 1):
        fan((s * 0.7, 0.75, 2.6), 90 - s * 58, 2.5, 95, "magenta", GIALLO, n=7, bulge=0.1)
    with posed((0, 0.1, 0.95), (0, 0, 0), 1.08):
        pesce("giallo", "magenta", w=1.3, h=3.7, belly=None, pattern=lambda p, n: scaglie(p, n) if abs(p.x) < 1.35 else None, right=(1.85, -1.0, 3.3, "pinna"), left=(-1.85, -1.0, 3.3, "pinna"), mouth="urlo", open_=0.7, tilt=-8, crest=0, iris="c03ab0")
        crown((0, -0.25, 3.45), (8, 0, 0), 0.95)
    papillon((0, -1.35, 2.35), 1.0, CIANO)
    rng = random.Random(12)
    for i in range(46):
        x, z = rng.uniform(-2.7, 2.7), rng.uniform(0.6, 7.3)
        if abs(x) < 1.6 and 1.0 < z < 5.7:
            continue
        box("coriandolo", (0.2, 0.03, 0.12), luce(rng.choice((CIANO, MAGENTA, GIALLO, ACQUA, "ff8a5a"))), (x, rng.uniform(-1.9, -0.6), z), (rng.uniform(-30, 30), rng.uniform(0, 180), 0), bevel=0.01)
    specchi((0, 1.6, 7.5), 0.8, 12)
    scintille(((-1.5, -1.8, 5.6, 0.45), (1.55, -1.8, 5.5, 0.45), (0.9, -2.0, 1.5, 0.35)), "ffffff")
    return view((0, 0, 3.55), 57)


if __name__ == "__main__":
    k.draw_cards("ABI", globals())
