"""Le illustrazioni del set Spazio Profondo Low-Cost (#228): alieni, astronauti e robot di una compagnia
spaziale da quattro soldi.

    uv run --no-project --with pillow blender/cards/make.py SPA <cartella> 51 97 113

I numeri sono quelli stampati sulle carte (da 1 a 120). Il protagonista sta verso (0, 0, 0) e guarda -Y.
La scena segue il titolo della carta: "il Rapitore" porta via qualcosa, "dell'Anello Sporco" ha a che fare
con gli anelli dei pianeti. Le Segrete e le Leggendarie (109-120) seguono anche la loro frase buffa.

Al neon i colori di `flat` diventano quasi neri: per questo qui i materiali passano da `M`, dove "ffffff" è
un oggetto che si vede bene, "-ffffff" resta scuro coi contorni accesi,
"*ffffff" brilla e ".ffffff" è una macchia senza contorno. Una luce piena
vicino alla faccia la brucia: cieli e raggi sono sempre scuri. Le scritte non ci sono mai, solo cifre e segni.
"""
import math
import os
import random
import sys
from types import SimpleNamespace

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bmesh  # noqa: E402
import ink_kit as k  # noqa: E402
import monsters  # noqa: E402
from ink_kit import V, empty, flat  # noqa: E402
from monsters import INK, posed  # noqa: E402
from set_par import MOUTHS, beast, block, view  # noqa: E402

# i cinque colori del set (SPEC §7.1), più accesi, e quelli per variare: chiaro e scuro
monsters.COLORS.update({
    "turchese": ("4fe6d2", "1a6f8c"), "rosa": ("ff7cc0", "a02c8a"), "lime": ("a6f04a", "2f8a4a"), "arancio": ("ffa23c", "c2402e"), "azzurro": ("86b4ff", "3a4cc0"),
    "viola": ("b98aff", "5a2cb8"), "giallo": ("ffe04a", "d0782a"), "corallo": ("ff7a6a", "a8285a"), "menta": ("a8ffd8", "2f9a90"), "lilla": ("e0c4ff", "7c5cd0"),
    "bianco": ("eef2ff", "8088c8"), "acciaio": ("b4c4e8", "4c5a98"), "cartone": ("e0a468", "8c4f3c"), "luna": ("fff0a8", "b08a5a"), "notte": ("5a5ab0", "28246a"),
})
WHITE, STEEL, GOLD, RED, CARD, NIGHT = "f2f4ff", "b4c4e8", "ffd23a", "ff4a5c", "d09258", "171340"


# ---------------------------------------------------------------- materiali e forme in breve

def vivid(color, coat=0.4, dark=0.32):
    """Come `flat`, ma al neon scurisce poco."""
    key = ("vivo", color, coat, dark)
    if key not in k._flat:
        m = k.toon(color, color, 0.0, coat)
        if k.STYLE == "neon":
            next(n for n in m.node_tree.nodes if n.type == "MIX").inputs[0].default_value = dark
        k._flat[key] = m
    return k._flat[key]


def M(color, coat=0.4):
    if not isinstance(color, str):
        return color
    if color[0] == "*":
        return flat(color[1:], glow=1)
    if color[0] == ".":
        # una luce senza contorno: nebulose, ombre, macchie
        m = flat(color[1:], glow=1.01)
        m.line_color = (*k.rgb(color[1:]), 1)
        return m
    return vivid(color[1:], 0.2, 0.74) if color[0] == "-" else vivid(color, coat)


def T(pts, color, per=8, seg=14, parent=None, squash=1.0, coat=0.4):
    o = k.tube("tubo", pts, M(color, coat), per, seg, squash)
    o.parent = parent
    return o


def S(at, size, color, rot=(0, 0, 0), parent=None, coat=0.4):
    o = k.ball("palla", at, size, M(color, coat), rot)
    o.parent = parent
    return o


def B(size, at, color, rot=(0, 0, 0), parent=None, bevel=0.04, coat=0.3):
    return k.box("scatola", size, M(color, coat), at, rot, bevel, parent)


def L(profile, at, color, rot=(0, 0, 0), parent=None, seg=40, coat=0.5):
    return k.lathe("tornito", profile, M(color, coat), at, rot, seg, parent)


def K(at, size, color, rot=(0, 0, 0), n=5.0, taper=0.0, parent=None, coat=0.4):
    """Una cassa smussata, o un tronco con `taper`."""
    o = block("blocco", at, size, M(color, coat), rot, n, taper)
    o.parent = parent
    return o


def disk(at, r, color, rot=(90, 0, 0), h=0.06, parent=None, seg=32):
    return L([(0, 0), (r, 0), (r, h), (0, h)], at, color, rot, parent, seg)


def hoop(at, r, thick, color, rot=(0, 0, 0), parent=None, squash=1.0):
    """Un cerchio nel piano XY dell'oggetto."""
    t = empty(at, rot)
    t.parent = parent
    T([(math.cos(i * math.tau / 24) * r, math.sin(i * math.tau / 24) * r, 0, thick) for i in range(25)], color, 3, 10, t, squash)
    return t


def ringplane(at, r1, r2, color, rot=(0, 0, 0), h=0.05, parent=None):
    """Un anello piatto da pianeta."""
    return L([(r1, -h), (r2, -h), (r2, h), (r1, h), (r1, -h)], at, color, rot, parent, 56)


def poly(points, color, thick=0.05, parent=None):
    """Una sagoma piatta: punti (x, y, z)."""
    bm = bmesh.new()
    bm.faces.new([bm.verts.new(p) for p in points])
    o = k.link("sagoma", k.mesh_of(bm), M(color))
    o.data.shade_flat()
    o.modifiers.new("s", "SOLIDIFY").thickness = thick
    o.parent = parent
    return o


def rays(at, angles, near, far, color="*ffffff", thick=0.05):
    """Le lineette di uno scatto, di un urlo, di una botta."""
    c = V(at)
    for a in angles:
        d = V((math.cos(math.radians(a)), 0, math.sin(math.radians(a))))
        T([(*(c + d * near), thick * 0.7), (*(c + d * far), thick)], color, 2, 8)


def rush(rows, color="*b8c8ff", y=-1.2, thick=0.045):
    """Le scie della corsa: (x da, x a, z)."""
    for a, b, z in rows:
        T([(a, y, z, thick * 0.4), ((a + b) / 2, y, z, thick), (b, y, z, thick * 0.4)], color, 2, 8)


def zzz(at, size=1.0, color="*ffffff"):
    x, y, z = at
    for i in range(3):
        q = size * (0.13 + i * 0.06)
        c = V((x + i * 0.36 * size, y, z + i * 0.5 * size))
        p = [c + V(d) * q for d in ((-1, 0, 1), (1, 0, 1), (-1, 0, -1), (1, 0, -1))]
        for a, b in zip(p, p[1:]):
            T([(*a, 0.05), (*b, 0.05)], color, 2, 8)


def tears(spots, size=1.0, color="7fd8ff"):
    for x, y, z in spots:
        T([(x, y, z + 0.28 * size, 0.01), (x, y, z + 0.08 * size, 0.08 * size), (x, y, z, 0.11 * size)], color, 4, 12, coat=0.9)


def smoke(at, size=1.0, color="8f8ac8", seed=1):
    rng = random.Random(seed)
    x, y, z = at
    for i in range(6):
        a = i * math.tau / 6
        S((x + math.cos(a) * 0.42 * size, y + rng.uniform(-0.1, 0.2), z + math.sin(a) * 0.32 * size), rng.uniform(0.3, 0.46) * size, color, coat=0)
    S((x, y - 0.1, z), 0.45 * size, color, coat=0)


def heart(at, size=1.0, color=RED, rot=(0, 0, 0)):
    t = empty(at, rot, size)
    for s in (-1, 1):
        T([(0, 0, -0.42, 0.06), (s * 0.2, 0, -0.1, 0.24), (s * 0.22, 0, 0.14, 0.27)], color, parent=t)


def star(at, size=1.0, color="*ffe45a", rot=(0, 0, 0), points=5, y=0.0):
    t = empty(at, rot, size)
    pts = []
    for i in range(points * 2):
        a, r = math.pi / 2 + i * math.pi / points, 1.0 if i % 2 == 0 else 0.45
        pts.append((math.cos(a) * r, y, math.sin(a) * r))
    poly(pts, color, 0.12, t)
    return t


def flame(at, rot=(0, 0, 0), size=1.0, colors=("*e8402e", "*ff962e", "*ffe88a")):
    """Una fiammata lungo +Z."""
    t = empty(at, rot, size)
    for c, r, h, y in zip(colors, (0.5, 0.36, 0.2), (2.0, 1.4, 0.8), (0, -0.22, -0.4)):
        L([(0, 0), (r * 0.7, 0.05), (r, h * 0.3), (r * 0.6, h * 0.65), (0, h)], (0, y, 0), c, parent=t, seg=18)
    return t


def digits(at, text, size=1.0, color="*ff7a4a", parent=None, rot=(0, 0, 0)):
    """Cifre a sette segmenti, rivolte verso -Y."""
    on = {"0": "abcdef", "1": "bc", "2": "abged", "3": "abgcd", "4": "fgbc", "5": "afgcd", "6": "afgedc", "7": "abc", "8": "abcdefg", "9": "abcdfg", "-": "g", " ": ""}
    seg = {"a": (0, 0.42, 0), "g": (0, 0, 0), "d": (0, -0.42, 0), "b": (0.22, 0.21, 1), "c": (0.22, -0.21, 1), "f": (-0.22, 0.21, 1), "e": (-0.22, -0.21, 1)}
    t = empty(at, rot, size)
    t.parent = parent
    for i, c in enumerate(text):
        x0 = (i - (len(text) - 1) / 2) * 0.72
        for s in on[c]:
            x, z, up = seg[s]
            B((0.13, 0.07, 0.42) if up else (0.44, 0.07, 0.13), (x0 + x, 0, z), color, parent=t, bevel=0.02)
    return t


def percent(at, size=1.0, color="*fff04a", rot=(0, 0, 0), parent=None):
    """Il segno dello sconto."""
    t = empty(at, rot, size)
    t.parent = parent
    for x, z in ((-0.3, 0.28), (0.3, -0.28)):
        hoop((x, 0, z), 0.17, 0.065, color, (90, 0, 0), t)
    T([(-0.28, 0, -0.45, 0.065), (0.28, 0, 0.45, 0.065)], color, 2, 8, t)
    return t


def arrow(at, angle=0, size=1.0, color="*ffd23a"):
    """Una freccia piatta: 0 = destra, 90 = su."""
    t = empty(at, (0, -angle, 0), size)
    poly([(-0.9, 0, 0.2), (0.15, 0, 0.2), (0.15, 0, 0.52), (0.95, 0, 0), (0.15, 0, -0.52), (0.15, 0, -0.2), (-0.9, 0, -0.2)], color, 0.1, t)
    return t


def cross(at, size=0.5, color="*ff4a5c", parent=None, thick=0.3):
    t = empty(at, (0, 0, 0), size)
    t.parent = parent
    for a in (45, -45):
        B((1.8, 0.12, thick), (0, 0, 0), color, (0, a, 0), t, 0.03)
    return t


def tape(at, size=1.0, rot=(0, 0, 0), color="d8dcf4", parent=None):
    """Il nastro adesivo in croce che tiene insieme la flotta."""
    t = empty(at, rot, size)
    t.parent = parent
    for a in (38, -38):
        B((0.95, 0.06, 0.24), (0, 0, 0), color, (0, a, 0), t, 0.02)
    return t


def patch(at, size=1.0, rot=(0, 0, 0), color="ff8ac0", parent=None):
    """Una toppa cucita."""
    t = empty(at, rot, size)
    t.parent = parent
    B((0.7, 0.06, 0.7), (0, 0, 0), color, (0, 8, 0), t, 0.03)
    for i in range(4):
        q = -0.24 + i * 0.16
        for x, z, w, h in ((q, 0.34, 0.04, 0.16), (q, -0.34, 0.04, 0.16), (0.34, q, 0.16, 0.04), (-0.34, q, 0.16, 0.04)):
            B((w, 0.09, h), (x, -0.01, z), "*f2f4ff", (0, 8, 0), t, 0.005)
    return t


# ---------------------------------------------------------------- chi viaggia

FEET = {
    "piedi": ((-0.45, -0.2, 0.14), (0.45, -0.2, 0.14)), "largo": ((-0.95, -0.2, 0.14), (0.95, -0.2, 0.14)), "corsa": ((-0.85, 0.5, 0.7), (0.75, -0.5, 0.14)),
    "salto": ((-0.8, -0.3, 0.45), (0.75, -0.4, 0.2)), "seduto": ((-0.6, -1.45, 0.3), (0.6, -1.45, 0.3)), "fluttua": ((-0.7, -0.1, -0.15), (0.45, 0.2, -0.3)),
    "calcio": ((-0.35, -0.1, 0.14), (1.3, -0.7, 0.9)), "punte": ((-0.2, -0.3, 0.14), (0.6, 0.1, 0.35)),
}

# il corpo da z = 0 (le gambe lo alzano): parti, tubi, centro e misure della faccia, spalla, anca, raggio e distanza degli occhi, altezza della bocca
KINDS = {
    "goccia": dict(parts=[((0, 0, 0.95), (1.2, 1.0, 0.98)), ((0, -0.05, 2.05), (0.98, 0.88, 1.0))], tubes=[[(0, 0, 2.7, 0.6), (0.12, 0, 3.3, 0.28), (0.5, 0, 3.6, 0.06)]],
                   c=(0, 2.15), r=(0.98, 1.0), arm=(0.95, 1.25), hip=(0.5, 0.35), er=0.36, ex=0.4, mz=1.45),
    "grigio": dict(parts=[((0, 0, 0.7), (0.62, 0.52, 0.8)), ((0, -0.1, 2.5), (1.42, 1.12, 1.1)), ((0, -0.25, 1.85), (0.78, 0.7, 0.55))], tubes=[[(0, 0, 1.2, 0.32), (0, -0.05, 1.8, 0.32)]],
                   c=(0, 2.45), r=(1.42, 1.1), arm=(0.5, 1.15), hip=(0.32, 0.2), er=0.47, ex=0.62, mz=1.72),
    "palla": dict(parts=[((0, 0, 1.5), (1.55, 1.35, 1.5))], tubes=[], c=(0, 1.7), r=(1.55, 1.5), arm=(1.35, 1.15), hip=(0.65, 0.3), er=0.44, ex=0.55, mz=0.95),
    "fagiolo": dict(parts=[((0.1, 0, 0.95), (0.95, 0.85, 0.95)), ((-0.05, 0, 2.65), (1.05, 0.92, 1.25))], tubes=[[(0.1, 0, 1.0, 0.85), (-0.05, 0, 2.5, 0.9)]],
                    c=(-0.05, 2.75), r=(1.05, 1.25), arm=(0.85, 1.5), hip=(0.45, 0.25), er=0.38, ex=0.42, mz=2.05),
    "bruco": dict(parts=[((0.25, 0, 0.5), (0.85, 0.8, 0.6)), ((-0.2, 0, 1.2), (0.85, 0.8, 0.6)), ((0.15, 0, 1.9), (0.85, 0.8, 0.6)), ((0, -0.1, 3.0), (1.15, 1.0, 1.0))], tubes=[],
                  c=(0, 3.05), r=(1.15, 1.0), arm=(0.75, 1.9), hip=(0.45, 0.2), er=0.38, ex=0.45, mz=2.5),
    "stella": dict(parts=[((0, 0, 1.75), (1.05, 0.75, 1.05))], tubes=[[(0, 0, 1.75, 0.95), (math.cos(a) * 1.25, 0, 1.75 + math.sin(a) * 1.25, 0.5), (math.cos(a) * 2.0, 0, 1.75 + math.sin(a) * 2.0, 0.2)] for a in (math.pi / 2 + i * math.tau / 5 for i in range(5))],
                   c=(0, 1.9), r=(1.0, 1.0), arm=(1.2, 1.9), hip=(0.8, 0.5), er=0.36, ex=0.4, mz=1.3),
    "fungo": dict(parts=[((0, 0, 1.05), (0.98, 0.88, 1.15)), ((0, 0, 2.55), (1.95, 1.45, 0.85)), ((0, 0, 2.2), (1.75, 1.3, 0.35))], tubes=[],
                  c=(0, 1.35), r=(0.95, 0.9), arm=(0.85, 0.8), hip=(0.45, 0.25), er=0.36, ex=0.4, mz=0.75),
    "cubo": dict(parts=[((0, 0, 1.4), (1.35, 1.05, 1.35), (0, 0, 0), 4, 5)], tubes=[], c=(0, 1.8), r=(1.3, 1.3), arm=(1.25, 1.1), hip=(0.7, 0.2), er=0.42, ex=0.55, mz=0.95),
    "cono": dict(parts=[((0, 0, 1.55), (1.6, 1.3, 1.6), (0, 0, 0), 4, 2.6, 0.62)], tubes=[[(0, 0, 2.6, 0.45), (0.05, 0, 3.4, 0.22)]], c=(0, 1.75), r=(1.0, 1.3), arm=(1.1, 1.1), hip=(0.75, 0.2), er=0.4, ex=0.42, mz=0.95),
    "polpo": dict(parts=[((0, 0, 2.3), (1.45, 1.2, 1.4)), ((0, 0, 1.3), (1.05, 0.95, 0.7))], tubes=[], c=(0, 2.2), r=(1.4, 1.4), arm=(1.1, 1.4), hip=(0.6, 1.0), er=0.44, ex=0.55, mz=1.5),
    "pera": dict(parts=[((0, 0, 1.05), (1.45, 1.2, 1.1)), ((0, -0.1, 2.5), (0.95, 0.88, 0.9))], tubes=[[(0, 0, 1.2, 1.05), (0, -0.05, 2.3, 0.85)]],
                 c=(0, 2.5), r=(0.95, 0.9), arm=(1.0, 1.6), hip=(0.65, 0.3), er=0.36, ex=0.4, mz=1.92),
}
EYE_SETS = {  # x in distanze d'occhio, z in raggi, grandezza
    2: ((-1, 0, 1), (1, 0, 1)), "storti": ((-1, -0.1, 0.8), (1, 0.15, 1.2)), 1: ((0, 0.15, 1.55),), 3: ((-1.35, -0.1, 0.85), (0, 0.65, 0.95), (1.35, -0.1, 0.85)),
    4: ((-1.0, -0.3, 0.85), (1.0, -0.3, 0.85), (-0.75, 1.35, 0.65), (0.75, 1.35, 0.65)), 5: ((0, 0, 1.0), (-1.5, -0.2, 0.62), (1.5, -0.2, 0.62), (-0.95, 1.35, 0.55), (0.95, 1.35, 0.55)),
}


def _whites(iris):
    """Gli occhi di `ink_kit.eye`, che al neon sarebbero grigi."""
    k._flat[("fbf7ee", 1.0, 0.0)] = vivid("e6ebff", 1.0, 0.22)
    k._flat[(iris, 1.0, 0.0)] = vivid(iris, 1.0, 0.1)


def lines(s, kind, x, z, w, h, color="*ffffff", thick=0.05):
    """Una bocca accesa, per visiere e schermi dove l'inchiostro non si vede."""
    row = {"riso": (1, 0.1, -0.35, 0.1, 1), "muso": (-1, 0, 0.35, 0, -1), "boh": (-0.6, 0.5, -0.5, 0.5, -0.6), "piatta": (0, 0, 0, 0, 0)}[kind]
    T([(*s.front(x + (i / 2 - 1) * w, z + q * h, 0.03), thick) for i, q in enumerate(row)], color, 6, 8)


def belly(color="fff0d0", z=0.9, w=0.8, h=0.85):
    return lambda p, n: color if n.y < -0.05 and (p.x / w) ** 2 + ((p.z - z) / h) ** 2 < 1 else None


def spots(color, scale=1.7, seed=3, cut=0.22):
    from mathutils import noise
    return lambda p, n: color if noise.noise(p * scale + V((seed, 0, 0))) > cut else None


def hoops(color, freq=5.5, cut=0.35, tilt=0.0):
    return lambda p, n: color if math.sin((p.z + tilt * p.x) * freq) > cut else None


def alien(kind="goccia", color="turchese", mouth="riso", right=None, left=None, legs="piedi", eyes=2, lift=0.65, pattern=None, more=(), suit=None, horns=None, bubble=False,
          es=1.0, extra=(), tubes=(), wide=1.0, hand=1.0, tent=0.0, iris="7a3af0", **kw):
    """Un alieno. right e left: (x, y, z, tipo) valgono per chi guarda la carta; `more` aggiunge altre mani.
    legs: una chiave di FEET, "tentacoli", "lumaca" o None; suit=(tuta, bordi) lo veste; `horns` è una di ANTENNE."""
    q = KINDS[kind]
    if kind == "polpo" and legs == "piedi":
        legs = "tentacoli"
    up = lift if legs not in (None,) else 0
    f = lambda p: V((p[0], p[1], p[2] + up))  # noqa: E731
    parts = [(f(p[0]), *p[1:]) for p in q["parts"]] + [(f(p[0]), *p[1:]) for p in extra]
    tt = [[(a[0], a[1], a[2] + up, a[3]) for a in t] for t in q["tubes"]] + list(tubes)
    hx, hz = q["hip"]
    feet = ()
    if legs == "tentacoli":
        for i in range(6):
            x = (i - 2.5) / 2.5
            y = -0.55 + 0.5 * abs(x) if i % 2 else -0.15
            tt.append([(x * 0.6, y * 0.6, up + 1.1, 0.42), (x * 1.0, y, up + 0.35, 0.3), (x * 1.35, y - 0.2, 0.2, 0.22), (x * 1.85, y - 0.35, 0.16 + tent, 0.17), (x * 2.05, y - 0.35, 0.5 + tent, 0.07)])
    elif legs == "lumaca":
        tt.append([(-1.75, 0.35, 0.16, 0.06), (-0.9, 0.2, 0.3, 0.32), (0, 0, 0.42, 0.62), (0.9, -0.2, 0.3, 0.4), (1.4, -0.3, 0.22, 0.12)])
        parts.append(((0, 0, 0.75), (0.95, 0.85, 0.75)))
    elif legs:
        feet = [V(p) for p in (FEET[legs] if isinstance(legs, str) else legs)]
        for s, p in zip((-1, 1), feet):
            hip = V((s * hx, 0, hz + up))
            knee = V((p.x * 1.05, p.y * 0.75, hz + up + 0.12)) if legs == "seduto" else (hip + p) / 2 + V((s * 0.1, -0.12, 0.05))
            tt.append([(*hip, 0.3), (*knee, 0.23), (*(p + V((0, 0.1, 0.05))), 0.18)])
            parts.append((p + V((0, -0.16, 0)), (0.32, 0.46, 0.2) if legs != "seduto" else (0.32, 0.24, 0.42)))
    ax, az = q["arm"]
    hands = [(p[:3], p[3], (s * ax, -0.1, az + up), *(p[4:] or (hand,))) for s, p in ((1, right), (-1, left)) if p]
    hands += [(p[:3], p[3], ((1 if p[0] > 0 else -1) * ax, -0.1, (p[4] if len(p) > 4 else az - 0.45) + up), hand) for p in more]
    cx, cz = q["c"]
    er, ex = q["er"] * es, q["ex"] * wide
    eye_list = [(cx + x * ex, cz + up + z * er, er * g) for x, z, g in EYE_SETS[eyes]]
    mk, mw, mh = MOUTHS[mouth]
    mz = q["mz"] + up
    w = q["r"][0] * 1.6
    if suit:
        neck = q["mz"] + up - 0.32
        pts = [V(h[0]) for h in hands]

        def dressed(p, n):
            if any((p - h).length < 0.5 for h in pts) or any((p - h).length < 0.55 for h in feet):
                return suit[1]
            if p.z > neck or n.z > 0.8 and p.z > neck - 0.1:
                return pattern(p, n) if pattern else None
            return suit[1] if p.z > neck - 0.17 or abs(p.x) < 0.07 and n.y < 0 else suit[0]
        paint = dressed
    else:
        paint = (lambda p, n: pattern(p - V((0, 0, up)), n)) if pattern else None
    _whites(iris)
    kw.setdefault("pod", 1.06)
    s = beast(parts, tt, color, eye_list, (mk, cx, mz, mw * w, mh * w), hands, paint, iris=iris, **kw)
    c = V((cx, 0, cz + up))
    out = SimpleNamespace(s=s, c=c, r=V((q["r"][0], 1, q["r"][1])), front=s.front, mz=mz, up=up, top=lambda x=0.0, out=0.0: s.top(x, 0, out))
    if horns:
        antennas(out, horns, color)
    if bubble:
        glassball(c, max(q["r"]) * 1.45)
    return out


def antennas(a, kind, color, glow="*fff08a"):
    """Le antenne: due, una, tre, a molla o a lampadina."""
    c = monsters.COLORS[color][0]
    xs = {"due": (-0.45, 0.45), "una": (0,), "tre": (-0.55, 0, 0.55), "molla": (-0.4, 0.4), "lunghe": (-0.35, 0.35)}[kind]
    for x in xs:
        p = a.top(x * a.r.x, -0.08)
        h = 1.15 if kind == "lunghe" else 0.72
        q = p + V((x * 0.9, -0.1, h))
        if kind == "molla":
            T([(p.x + (q.x - p.x) * i / 24 + math.cos(i * 1.57) * 0.12, p.y + math.sin(i * 1.57) * 0.12, p.z + h * i / 24, 0.035) for i in range(25)], STEEL, 2, 8)
        else:
            T([(*p, 0.09), (p.x + x * 0.2, p.y, p.z + h * 0.55, 0.06), (*q, 0.05)], c)
        S(q, 0.17, glow)


def glassball(c, r, collar=True):
    """Un casco a boccia: si disegnano solo il bordo e i riflessi, che la faccia si veda."""
    c = V(c)
    hoop(c, r, 0.035, "*7fd0ff", (90, 0, 0))
    for a0, a1, q in ((115, 160, 0.86), (168, 178, 0.86), (-50, -30, 0.88)):
        T([(c.x + math.cos(math.radians(a0 + (a1 - a0) * i / 4)) * r * q, c.y - 0.95, c.z + math.sin(math.radians(a0 + (a1 - a0) * i / 4)) * r * q, 0.05) for i in range(5)], "*ffffff", 3, 8)


def astro(color="bianco", trim="arancio", mouth="riso", right=None, left=None, legs="piedi", eyes=2, look=(0, -1, 0), hs=1.0, lift=0.75, visor="1c1c5c", more=(), pack=True, iris="ff8a2e", fat=1.0, light="*8ff0ff", hand=1.0, **kw):
    """Un astronauta in saldo: tutona, casco con la visiera scura e gli occhi che ci stanno dentro."""
    hz = lift + 1.55 + 0.98 * hs
    parts = [((0, -0.05, hz), (1.2 * hs, 1.08 * hs, 1.08 * hs), (0, 0, 0), 4, 2.5), ((0, 0, lift + 0.85), (0.88 * fat, 0.68 * fat, 0.9), (0, 0, 0), 4, 2.8, 0.1)]
    if pack:
        parts.append(((0, 0.72 * fat, lift + 1.05), (0.75, 0.36, 0.85), (0, 0, 0), 4, 4))
    tt = []
    feet = [V(p) for p in (FEET[legs] if isinstance(legs, str) else legs or ())]
    for s, p in zip((-1, 1), feet):
        hip = V((s * 0.42 * fat, 0, lift + 0.25))
        knee = V((p.x * 1.02, p.y * 0.75, lift + 0.4)) if legs == "seduto" else (hip + p) / 2 + V((s * 0.08, -0.12, 0.05))
        tt.append([(*hip, 0.38), (*knee, 0.33), (*(p + V((0, 0.08, 0.08))), 0.28)])
        parts.append((p + V((0, -0.14, 0.03)), (0.36, 0.48, 0.24) if legs != "seduto" else (0.36, 0.26, 0.46)))
    hands = [(p[:3], p[3], (s * 0.75 * fat, -0.05, lift + 1.4), *(p[4:] or (1.15 * hand,))) for s, p in ((1, right), (-1, left)) if p]
    hands += [(p[:3], p[3], ((1 if p[0] > 0 else -1) * 0.75 * fat, -0.05, lift + 0.95), 1.15 * hand) for p in more]
    pts = [V(h[0]) for h in hands]
    t = monsters.COLORS[trim][0] if trim in monsters.COLORS else trim

    def paint(p, n):
        d = p - V((0, -0.05, hz))
        o = (d.x / (0.94 * hs)) ** 2 + ((d.z + 0.02) / (0.78 * hs)) ** 2
        if n.y < 0.1 and p.y < -0.2 and d.length < 1.6 * hs:
            if o < 1:
                return visor
            if o < 1.24:
                return t
        if any((p - h).length < 0.52 for h in pts) or any((p - h).length < 0.52 for h in feet):
            return t
        if abs(p.z - lift - 0.32) < 0.09 and abs(p.x) < 0.95 * fat:
            return t
        return None
    er = 0.33 * hs
    _whites(iris)
    big = mouth in ("urlo", "denti", "oh", "gola")
    mk, mw, mh = MOUTHS.get(mouth, ("o", 0, 0))
    mz = hz - 0.45 * hs
    kw.setdefault("pod", 0)
    s = beast(parts, tt, color, [(x * 0.38 * hs, hz + (0.1 + 0.33 * z) * hs, er * g) for x, z, g in EYE_SETS[eyes]], (mk, 0, mz, mw * 1.35 * hs, mh * 1.35 * hs) if big else None, hands, paint, look=look, iris=iris, **kw)
    if not big:
        lines(s, mouth, 0, mz, 0.3 * hs, 0.1 * hs, light)
    chest = lift + 1.0
    B((0.62, 0.1, 0.4), s.front(-0.05, chest, 0.0), "-3a3a7a", bevel=0.05)
    for i, c in enumerate(("*ff5a6a", "*ffe04a", "*6af0a0")):
        S(s.front(-0.24 + i * 0.19, chest, 0.07), 0.065, c)
    return SimpleNamespace(s=s, c=V((0, 0, hz)), r=V((1.2 * hs, 1, 1.08 * hs)), front=s.front, mz=mz, up=lift, top=lambda x=0.0, out=0.0: s.top(x, 0, out))


def robot(kind="scatola", color="acciaio", mouth="riso", right=None, left=None, legs="piedi", eyes=2, look=(0, -1, 0), lift=0.6, screen=None, trim="ffa23c", iris="ff4a6a", glow="*8ff0ff", ant=True, more=(), taped=True, pattern=None, hand=1.0, **kw):
    """Un robot di seconda mano: scatola, bidone o televisore, sempre con lo schermo in faccia e il nastro adesivo."""
    up = lift if legs else 0
    if kind == "bidone":
        parts, tt, hz, w, arm = [((0, 0, up + 1.55), (1.15, 1.0, 1.6), (0, 0, 0), 4, 3.4), ((0, 0, up + 2.95), (1.05, 0.92, 0.75))], [], up + 2.3, 1.1, (1.05, 1.5)
    elif kind == "tv":
        parts, tt, hz, w, arm = [((0, 0, up + 0.55), (0.62, 0.5, 0.6), (0, 0, 0), 4, 4), ((0, -0.05, up + 2.35), (1.5, 0.9, 1.1), (0, 0, 0), 4, 5)], [[(0, 0, up + 0.9, 0.24), (0, 0, up + 1.6, 0.24)]], up + 2.4, 1.35, (0.55, 0.9)
    else:
        parts, tt, hz, w, arm = [((0, 0, up + 0.8), (0.95, 0.72, 0.85), (0, 0, 0), 4, 6), ((0, -0.05, up + 2.6), (1.15, 0.9, 0.85), (0, 0, 0), 4, 6)], [[(0, 0, up + 1.5, 0.3), (0, 0, up + 2.0, 0.3)]], up + 2.65, 1.0, (0.9, 1.25)
    feet = [V(p) for p in (FEET[legs] if isinstance(legs, str) and legs != "ruota" else () if legs == "ruota" else legs or ())]
    for s, p in zip((-1, 1), feet):
        hip = V((s * 0.45, 0, up + 0.2))
        tt.append([(*hip, 0.17), (*((hip + p) / 2 + V((s * 0.12, -0.15, 0.05))), 0.15), (*(p + V((0, 0.08, 0.08))), 0.16)])
        parts.append((p + V((0, -0.12, 0.03)), (0.36, 0.44, 0.2), (0, 0, 0), 4, 4))
    hands = [(p[:3], p[3], (s * arm[0], -0.05, up + arm[1]), *(p[4:] or (hand,))) for s, p in ((1, right), (-1, left)) if p]
    hands += [(p[:3], p[3], ((1 if p[0] > 0 else -1) * arm[0], -0.05, up + arm[1] - 0.5), hand) for p in more]
    sw, sh = {"bidone": (0.88, 0.62), "tv": (1.2, 0.8), "scatola": (0.92, 0.62)}[kind]
    zc = hz - 0.05

    def paint(p, n):
        if screen and n.y < -0.2 and p.y < -0.3:
            o = (abs(p.x) / sw) ** 4 + (abs(p.z - zc) / sh) ** 4
            if o < 1:
                return screen
            if o < 1.6:
                return trim
        if kind == "bidone" and abs(p.z - up - 1.1) < 0.12:
            return trim
        return pattern(p, n) if pattern else None
    big = mouth in ("urlo", "denti", "oh", "gola")
    mk, mw, mh = MOUTHS.get(mouth, ("o", 0, 0))
    mz = zc - 0.4 * sh / 0.62
    er = 0.34 if kind != "tv" else 0.38
    _whites(iris)
    kw.setdefault("pod", 0)
    kw.setdefault("shine", 0.7)
    s = beast(parts, tt, color, [(x * 0.42 * w, zc + (0.12 + 0.33 * z) * sh / 0.62, er * g) for x, z, g in EYE_SETS[eyes]], (mk, 0, mz, mw * 1.3 * w, mh * 1.15) if big else None, hands, paint, look=look, iris=iris, **kw)
    if not big:
        lines(s, mouth, 0, mz, 0.34 * w, 0.1, glow if screen else INK)
    if legs == "ruota":
        disk((0, -0.2, 0.55), 0.55, "4a4a90", (0, 90, 0), 0.4)
        disk((-0.05, -0.2, 0.55), 0.25, STEEL, (0, 90, 0), 0.5)
        T([(0.2, -0.1, up + 0.4, 0.12), (0.35, -0.1, 0.55, 0.1)], STEEL, 2)
    if ant:
        p = s.top(0.25, 0, -0.05)
        T([(*p, 0.05), (p.x + 0.15, p.y, p.z + 0.45, 0.045), (p.x + 0.1, p.y, p.z + 0.85, 0.04)], STEEL)
        S((p.x + 0.1, p.y, p.z + 0.9), 0.15, "*ff5a6a")
    if taped:
        tape(s.front(-0.35 if kind == "scatola" else 0.45, up + (0.75 if kind != "tv" else 0.5), 0.04), 0.6)
    return SimpleNamespace(s=s, c=V((0, 0, hz)), r=V((w * 1.1, 1, 0.85)), front=s.front, mz=mz, up=up, top=lambda x=0.0, out=0.0: s.top(x, 0, out))


def cow(color="bianco", mouth="muso", legs=True, look=(0, -1, 0), hands=(), pats="4a3a8a", bell=True, **kw):
    """La mucca, di fronte e seduta sul sedere: la merce preferita dei rapitori."""
    parts = [((0, 0.15, 1.15), (1.05, 0.95, 1.1)), ((0, -0.25, 2.65), (0.78, 0.72, 0.8)), ((0, -0.75, 2.2), (0.66, 0.48, 0.42))]
    tt = [[(0, 0, 1.6, 0.6), (0, -0.2, 2.5, 0.5)]]
    for s in (-1, 1):
        tt.append([(s * 0.6, -0.2, 3.0, 0.16), (s * 1.0, -0.25, 3.05, 0.2), (s * 1.3, -0.3, 2.9, 0.08)])
        if legs:
            tt.append([(s * 0.65, -0.3, 0.7, 0.34), (s * 0.8, -0.85, 0.5, 0.25), (s * 0.85, -1.15, 0.45, 0.24)])
            if not hands:
                tt.append([(s * 0.75, -0.3, 1.7, 0.26), (s * 0.95, -0.85, 1.35, 0.21), (s * 0.8, -1.2, 1.2, 0.2)])
    from mathutils import noise

    def paint(p, n):
        if p.y < -0.55 and p.z > 1.75 and abs(p.x) < 0.75 and p.z < 2.6 and p.y < -0.78 + 0.3 * abs(p.x):
            return "ff9ac8"
        if p.y < -1.12 and p.z < 1.6 and legs:
            return "4a4080"
        return pats if noise.noise(p * 1.35 + V((3.1, 0, 1))) > 0.12 and p.y > -0.95 else None
    _whites("3a2a8a")
    s = beast(parts, tt, color, ((-0.32, 2.92, 0.28), (0.32, 2.92, 0.28)), None, hands, paint, look=look, iris="3a2a8a", pod=0, **kw)
    for q in (-1, 1):
        S(s.front(q * 0.24, 2.3, 0.0), (0.08, 0.05, 0.1), "-30205a")
        T([(q * 0.42, -0.2, 3.25, 0.16), (q * 0.62, -0.2, 3.6, 0.12), (q * 0.45, -0.25, 3.9, 0.02)], "ffe9b8")
    row = {"muso": (0, 0.09, 0), "riso": (0.09, 0, 0.09), "oh": None}[mouth]
    if row:
        T([(*s.front((i - 1) * 0.3, 1.98 + z, 0.02), 0.045) for i, z in enumerate(row)], INK)
    else:
        S(s.front(0, 1.98, 0.0), (0.16, 0.06, 0.15), "-5a1a4a")
    if bell:
        L([(0, 0), (0.24, 0), (0.17, 0.3), (0, 0.34)], (0, -0.95, 1.35), GOLD)
    return s


# ---------------------------------------------------------------- la flotta e i bagagli

def suitcase(at, rot=(0, 0, 0), size=1.0, color="ff8a4a", cord=True, stickers=True, wheels=False, parent=None):
    """Una valigia legata con lo spago; sta su z = 0 e guarda -Y."""
    t = empty(at, rot, size)
    t.parent = parent
    B((1.9, 0.62, 1.35), (0, 0, 0.7), color, parent=t, bevel=0.14)
    T([(-0.32, 0, 1.35, 0.07), (-0.22, 0, 1.62, 0.07), (0.22, 0, 1.62, 0.07), (0.32, 0, 1.35, 0.07)], "8a5ad0", parent=t)
    if cord:
        for a, x in ((0, -0.45), (0, 0.5)):
            B((0.09, 0.7, 1.43), (x, 0, 0.7), "fff0c0", parent=t, bevel=0.03)
        B((1.98, 0.7, 0.09), (0, 0, 0.78), "fff0c0", parent=t, bevel=0.03)
        for q in (-1, 1):
            hoop((0.5 + q * 0.14, -0.38, 0.84), 0.13, 0.035, "fff0c0", (90, 0, 0), t)
    if stickers:
        S((0.02, -0.31, 1.06), (0.2, 0.04, 0.2), "4fe6d2", parent=t)
        star((-0.7, -0.33, 0.45), 0.2, "ffe04a").parent = t
    if wheels:
        for x in (-0.7, 0.7):
            S((x, 0, 0.0), 0.13, "-5a5a9a", parent=t)
    return t


def pack_tube(at, rot=(0, 0, 0), size=1.0, color="ff7cc0", food="*b8f05a", squeeze=True, parent=None):
    """Il pasto in tubetto, col tappo verso +Z."""
    t = empty(at, rot, size)
    t.parent = parent
    K((0, 0, 0), (0.42, 0.24, 0.8), color, n=4, taper=-0.25, parent=t)
    B((0.75, 0.1, 0.22), (0, 0, -0.82), STEEL, parent=t, bevel=0.03)
    B((0.72, 0.04, 0.3), (0, -0.24, 0.05), "f2f4ff", parent=t, bevel=0.02)
    S((0, -0.28, 0.05), (0.13, 0.03, 0.13), "ff8a4a", parent=t)
    L([(0, 0.78), (0.17, 0.78), (0.14, 1.0), (0, 1.0)], (0, 0, 0), WHITE, parent=t)
    if squeeze:
        T([(0, 0, 1.0, 0.1), (0.05, 0, 1.2, 0.16), (-0.08, 0, 1.4, 0.14), (0.1, 0, 1.55, 0.04)], food, parent=t)
    return t


def saucer(at, rot=(0, 0, 0), size=1.0, color="b98aff", rim="ffd23a", dome="7fd8ff", bulbs=("*ff5a8a", "*ffe04a", "*6af0c0"), parent=None, wide=2.2, patches=True):
    """Il disco volante; il bordo sta a z = 0. dome=None lo lascia aperto per chi guida."""
    t = empty(at, rot, size)
    t.parent = parent
    w = wide
    L([(0, -0.62), (w * 0.35, -0.55), (w * 0.8, -0.2), (w, 0), (w * 0.8, 0.2), (w * 0.45, 0.42), (0, 0.45)], (0, 0, 0), color, parent=t, coat=0.7)
    hoop((0, 0, 0), w, 0.1, rim, parent=t)
    for i in range(12):
        a = i * math.tau / 12 + 0.13
        S((math.cos(a) * w * 0.8, math.sin(a) * w * 0.8, -0.22), 0.13, bulbs[i % len(bulbs)], parent=t)
    if dome:
        L([(w * 0.45, 0.38), (w * 0.44, 0.7), (w * 0.33, 1.05), (w * 0.15, 1.22), (0, 1.25)], (0, 0, 0), dome, parent=t, coat=0.9)
        T([(-w * 0.3, -w * 0.3, 0.6, 0.04), (-w * 0.26, -w * 0.26, 0.85, 0.05), (-w * 0.16, -w * 0.2, 1.05, 0.03)], "*ffffff", parent=t)
    if patches:
        tape((w * 0.42, -w * 0.62, 0.17), 0.55, (-60, 0, 20), parent=t)
    return t


def rocket(at, rot=(0, 0, 0), size=1.0, color="ff7a6a", fin="7a5af0", fire=True, hole="*3f9ac8", patches=True, parent=None):
    """Il razzo rattoppato: 4 unità, il fondo sull'origine."""
    t = empty(at, rot, size)
    t.parent = parent
    L([(0, 0.2), (0.55, 0.2), (0.85, 1.0), (0.9, 1.9), (0.7, 2.9), (0.36, 3.6), (0, 4.05)], (0, 0, 0), color, parent=t, coat=0.7)
    L([(0, -0.1), (0.5, -0.1), (0.38, 0.25), (0, 0.25)], (0, 0, 0), STEEL, parent=t)
    L([(0.72, 2.85), (0.4, 3.62), (0, 4.1), (0, 2.85)], (0, 0, 0), fin, parent=t)
    for x in (-1, 1):
        poly([(x * 0.62, 0, 0.45), (x * 0.86, 0, 1.5), (x * 1.5, 0, 0.65), (x * 1.45, 0, -0.2)], fin, 0.16, t)
    B((0.14, 0.5, 1.1), (0, -0.82, 0.55), fin, (8, 0, 0), t)
    if hole:
        L([(0.3, 0), (0.42, 0), (0.42, 0.12), (0.3, 0.12), (0.3, 0)], (0, -0.8, 2.1), GOLD, (86, 0, 0), t, 28)
        disk((0, -0.82, 2.1), 0.3, hole, (86, 0, 0), 0.05, t)
    if patches:
        tape((0.35, -0.82, 1.35), 0.55, (0, 0, 22), parent=t)
        patch((-0.42, -0.78, 1.2), 0.6, (0, 0, -26), "ffd23a", t)
    if fire:
        f = flame((0, 0, -0.05), (0, 180, 0), 0.9)
        f.parent = t
    return t


def dish(at, rot=(0, 0, 0), size=1.0, color="e6ebff", parent=None, pole=True):
    """La parabola: si apre lungo +Z."""
    t = empty(at, rot, size)
    t.parent = parent
    L([(0, 0), (0.45, 0.06), (0.85, 0.26), (1.1, 0.52), (1.02, 0.56), (0.8, 0.34), (0.42, 0.14), (0, 0.1)], (0, 0, 0), color, parent=t)
    for a in (90, 210, 330):
        q = math.radians(a)
        T([(math.cos(q) * 0.85, math.sin(q) * 0.85, 0.35, 0.03), (0, 0, 1.0, 0.03)], STEEL, 2, 8, t)
    S((0, 0, 1.02), 0.13, "*ff5a6a", parent=t)
    if pole:
        T([(0, 0, 0, 0.1), (0, 0, -0.5, 0.1)], STEEL, 2, 10, t)
    return t


def globe(at, r=1.0, color="ff9a4a", band="ffd98a", ring="*c89aff", tilt=(18, 14, 0), parent=None, dark=False, inner=1.35, outer=1.95):
    """Un pianeta, con o senza anello."""
    d = "-" if dark else ""
    t = empty(at, tilt, r)
    t.parent = parent
    S((0, 0, 0), 1.0, d + color, parent=t)
    if band:
        for z, h in ((0.35, 0.1), (-0.05, 0.13), (-0.5, 0.08)):
            q = math.sqrt(1 - z * z)
            L([(q - 0.06, z - h), (math.sqrt(1 - (z - h) ** 2) + 0.012, z - h), (q + 0.02, z), (math.sqrt(1 - (z + h) ** 2) + 0.012, z + h), (q - 0.06, z + h)], (0, 0, 0), d + band, parent=t)
    if ring:
        ringplane((0, 0, 0), inner, outer, ring, parent=t, h=0.03)
    return t


def helmet(at, size=1.0, color="ff8a4a", rot=(0, 0, 0), tag=True):
    """Il casco con lo sconto, da mettere in testa: calotta, bordo e cartellino."""
    t = empty(at, rot, size)
    L([(1.12, 0), (1.2, 0.02), (1.18, 0.35), (0.95, 0.85), (0.5, 1.15), (0, 1.22)], (0, 0, 0), color, parent=t, coat=0.8)
    hoop((0, 0, 0.05), 1.16, 0.1, WHITE, parent=t)
    if tag:
        T([(0.9, -0.55, 0.5, 0.025), (1.3, -0.7, 0.3, 0.025), (1.5, -0.75, 0.0, 0.025)], WHITE, parent=t)
        u = empty((1.5, -0.8, -0.45), (0, -10, 0))
        u.parent = t
        B((0.8, 0.06, 0.95), (0, 0, 0), "ffe04a", parent=u, bevel=0.08)
        percent((0, -0.07, 0), 0.62, "*d8204a", parent=u)
    return t


def box_open(at, rot=(0, 0, 0), size=1.0, color="b0783c", w=2.2, h=1.5, d=1.6, slats=True):
    """Una cassa senza coperchio."""
    t = empty(at, rot, size)
    B((w, 0.12, h), (0, -d / 2, h / 2), color, parent=t)
    B((w, 0.12, h), (0, d / 2, h / 2), color, parent=t)
    for s in (-1, 1):
        B((0.12, d, h), (s * w / 2, 0, h / 2), color, parent=t)
        if slats:
            B((0.2, 0.1, h + 0.06), (s * (w / 2 - 0.1), -d / 2 - 0.08, h / 2), "e0a868", parent=t)
    if slats:
        for z in (0.18, h - 0.16):
            B((w + 0.1, 0.1, 0.2), (0, -d / 2 - 0.1, z), "e0a868", parent=t)
    return t


def beam(top, bottom, w1, w2, color="*2f6a8a", edge="*8ff0ff", bars=3):
    """Il raggio traente: una lama di luce dietro a chi sale."""
    (x1, y1, z1), (x2, y2, z2) = top, bottom
    poly([(x1 - w1, y1, z1), (x1 + w1, y1, z1), (x2 + w2, y2, z2), (x2 - w2, y2, z2)], color, 0.05)
    for s in (-1, 1):
        T([(x1 + s * w1, y1 - 0.05, z1, 0.05), (x2 + s * w2, y2 - 0.05, z2, 0.05)], edge, 2, 8)
    for i in range(bars):
        t = (i + 1) / (bars + 1)
        x, y, z, w = x1 + (x2 - x1) * t, y1 + (y2 - y1) * t - 0.08, z1 + (z2 - z1) * t, w1 + (w2 - w1) * t
        T([(x - w * 0.9, y, z, 0.03), (x, y - 0.1, z - 0.16, 0.045), (x + w * 0.9, y, z, 0.03)], edge, 6, 8)


def sheet(at, rot=(0, 0, 0), size=1.0, color=WHITE, top="ff7cc0", w=1.0, h=1.35, parent=None, mark=None):
    """Un biglietto o un modulo, rivolto verso -Y."""
    t = empty(at, rot, size)
    t.parent = parent
    B((w, 0.05, h), (0, 0, 0), color, parent=t, bevel=0.02)
    B((w * 0.8, 0.07, 0.17), (0, 0, h * 0.34), top, parent=t, bevel=0.01)
    for i in range(3):
        B((w * (0.78 - 0.2 * (i % 2)), 0.07, 0.07), (-0.08 * (i % 2), 0, h * 0.12 - i * 0.2), "7a78b8", parent=t, bevel=0.005)
    if mark == "razzo":
        S((0, -0.03, -h * 0.02), (0.12, 0.04, 0.3), RED, parent=t)
    elif mark:
        cross((w * 0.2, -0.06, -h * 0.28), 0.2, "*ff3a50", t)
    return t


def clock(at, r=0.8, hour=10, minute=10, rot=(0, 0, 0), frame=GOLD, parent=None, face="f2f4ff", bells=False):
    t = empty(at, rot, r)
    t.parent = parent
    L([(0, 0), (1.0, 0), (1.0, 0.25), (0.86, 0.3), (0.86, 0.22), (0, 0.22)], (0, 0, 0), frame, (90, 0, 0), t)
    disk((0, -0.02, 0), 0.88, face, (90, 0, 0), 0.22, t)
    for i in range(12):
        a = i * math.tau / 12
        B((0.08, 0.04, 0.2 if i % 3 == 0 else 0.1), (math.sin(a) * 0.72, -0.26, math.cos(a) * 0.72), "-2a2060", (0, math.degrees(a), 0), t, 0.005)
    for a, l_, w in ((hour * 30 + minute / 2, 0.45, 0.08), (minute * 6, 0.66, 0.055)):
        q = math.radians(a)
        T([(0, -0.3, 0, w), (math.sin(q) * l_, -0.3, math.cos(q) * l_, w)], "-2a2060", 2, 8, t)
    S((0, -0.32, 0), 0.1, RED, parent=t)
    if bells:
        for s in (-1, 1):
            S((s * 0.62, 0, 0.98), (0.36, 0.3, 0.3), frame, (0, s * 35, 0), t)
            T([(s * 0.5, 0, -0.8, 0.1), (s * 0.75, 0, -1.15, 0.09)], frame, 2, 8, t)
        T([(0, 0, 0.95, 0.06), (0, 0, 1.3, 0.12)], STEEL, 2, 8, t)
    return t


def screen_board(at, rows, w=4.4, color="*ff9a4a", size=0.55):
    """Il tabellone delle partenze: un orario per riga e un segno, "x" (cancellato) o "o" (parte)."""
    x, y, z = at
    h = len(rows) * 1.05 * size / 0.55 * 0.8 + 0.3
    B((w + 0.3, 0.3, h + 0.3), at, "-6a5ac8", bevel=0.08)
    B((w, 0.3, h), (x, y - 0.06, z), "*120e34", bevel=0.03)
    for i, (text, mark) in enumerate(rows):
        q = z + h / 2 - 0.15 - (i + 0.5) * (h - 0.3) / len(rows)
        digits((x - w * 0.2, y - 0.26, q), text, size, color)
        if mark == "x":
            cross((x + w * 0.33, y - 0.26, q), size * 0.42)
        else:
            hoop((x + w * 0.33, y - 0.26, q), size * 0.32, 0.05, "*6af0a0", (90, 0, 0))


def signpost(at, arrows, h=4.6, color="8a86d8"):
    """Un palo con le frecce: (z, angolo, colore)."""
    x, y, _ = at
    T([(x, y, 0, 0.11), (x, y, h, 0.11)], color, 2)
    for z, a, c in arrows:
        arrow((x + (0.35 if abs(a) < 90 else -0.35), y - 0.2, z), a, 0.85, c)


# ---------------------------------------------------------------- i luoghi

def sky(color="1b1650", seed=1, stars=30, low=-3.0, nebula="2f2470"):
    """Il cielo: scuro, che sennò il bagliore si mangia la carta."""
    k._flat[("fbf7ee", 1.0, 0.0)] = vivid("e6ebff", 1.0, 0.22)
    B((80, 0.1, 60), (0, 26, 10), "." + color, bevel=0.01)
    rng = random.Random(seed)
    if nebula:
        for i in range(5):
            S((rng.uniform(-9, 9), 25.5, rng.uniform(low + 3, 13)), (rng.uniform(2, 5), 0.05, rng.uniform(0.6, 1.5)), "." + nebula, (0, rng.uniform(-25, 25), 0))
    for i in range(stars):
        c = ("*f2f4ff", "*ffe9a0", "*a8d8ff", "*ffb0dc")[i % 4]
        at = (rng.uniform(-9.5, 9.5), 24.6, rng.uniform(low, 14.5))
        if i % 7 == 0:
            for a in (0, 90):
                T([(at[0] - 0.4 * math.cos(math.radians(a)), at[1], at[2] - 0.4 * math.sin(math.radians(a)), 0.02), (*at, 0.09), (at[0] + 0.4 * math.cos(math.radians(a)), at[1], at[2] + 0.4 * math.sin(math.radians(a)), 0.02)], c, 3, 6)
        else:
            S(at, rng.uniform(0.06, 0.14), c)


def spazio(color="1b1650", seed=1, worlds=((5.2, 9.6, 1.9, "ff7cc0", "*8a5ac8"),), nebula="2f2470"):
    """Il vuoto: pianeti (x, z, raggio, colore, anello) lontani e basta."""
    sky(color, seed, 34, -9, nebula)
    for x, z, r, c, ring in worlds:
        globe((x, 21, z), r, c, None, ring, (24, 18, 0), dark=True)


def ground(color="4a3f96", y0=-7, far=9):
    B((60, far - y0, 0.4), (0, (far + y0) / 2, -0.2), "-" + color, bevel=0.02)


def moon(color="8a7ad8", craters=6, seed=2, hills=True, y=9):
    """Il suolo di un pianeta: crateri e colline tonde."""
    S((0, 0, -30.0), (46, 40, 30), "-" + color, coat=0)
    rng = random.Random(seed)
    for i in range(craters):
        x, yy = rng.uniform(-3.2, 3.2), rng.uniform(-3.0, 4.5)
        r = rng.uniform(0.35, 0.8)
        o = hoop((x, yy, 0.0), r, 0.12, "-" + color)
        o.scale.y = 0.75
        disk((x, yy, -0.03), r * 0.95, ".1c1548", (0, 0, 0), 0.04).scale.y = 0.75
    if hills:
        for i in range(4):
            S((-9 + i * 6 + rng.uniform(-1, 1), y + 5, -0.6), (rng.uniform(2.5, 4), 1.5, rng.uniform(1.4, 3.0)), "-" + color, coat=0)


def pista(seed=3, ship=True, color="1b1650", tower=True, lamps=True):
    """La pista di lancio: cemento crepato, torre storta, razzo coi cerotti, lampadine da sagra."""
    sky(color, seed)
    ground("6a62b8")
    for pts in (((-3.2, -2.0), (-2.2, -1.6), (-1.8, -0.6), (-2.6, 0.2)), ((1.4, 1.8), (2.2, 1.2), (3.4, 1.4)), ((1.2, -3.0), (2.0, -2.5), (2.4, -2.9))):
        T([(x, y, 0.01, 0.035) for x, y in pts], "*8a7ae0", 1, 6)
    if tower:
        for x in (-4.9, -3.4):
            T([(x, 6, 0, 0.12), (x + 0.25, 6, 10.5, 0.1)], "-ff8a4a", 2, 8)
        for i in range(6):
            z = 0.8 + i * 1.7
            T([(-4.9 + z * 0.02, 5.9, z, 0.07), (-3.4 + z * 0.02, 5.9, z + (1.5 if i % 2 else 0.2), 0.07)], "-ff8a4a", 2, 8)
            T([(-4.9, 5.9, z, 0.07), (-3.3, 5.9, z, 0.07)], "-ff8a4a", 2, 8)
    if ship:
        rocket((3.4, 6.5, 0.6), (0, 7, 0), 1.9, "-ff7a6a", "-7a5af0", False)
        for x in (2.2, 4.4):
            T([(x, 6.2, 0, 0.1), (x + (3.3 - x) * 0.3, 6.2, 1.8, 0.1)], "-b4c4e8", 2)
    if lamps:
        T([(-5, 4, 8.6, 0.03), (0, 4, 7.6, 0.03), (5.2, 4, 9.0, 0.03)], "*5a50a8", 10, 6)
        for i in range(7):
            t = i / 6
            S((-4.2 + t * 8.6, 4, 8.35 - 4 * t * (1 - t) * 0.9 - 0.12), 0.17, ("*ffd23a", "*ff5a9a", "*6af0d0")[i % 3])


def terminal(seed=5, rows=(("1015", "x"), ("0930", "x"), ("2300", "o")), floor="4a4aa0", seats=True, window=True):
    """La sala d'attesa: vetrata sulle stelle, seggiolini, tabellone."""
    sky("191448", seed, 26, 1)
    ground(floor, far=8)
    for i in range(-3, 4):
        T([(i * 1.7, -6, 0.01, 0.03), (i * 1.7, 7.8, 0.01, 0.03)], "*3f3a98", 2, 6)
    for j in range(5):
        T([(-9, -3 + j * 2.4, 0.01, 0.03), (9, -3 + j * 2.4, 0.01, 0.03)], "*3f3a98", 2, 6)
    B((30, 0.4, 1.3), (0, 8, 0.65), "-7a5ac0")
    B((30, 0.5, 6), (0, 8, 13.4), "-5a48a8")
    if window:
        for x in (-5.4, -1.8, 1.8, 5.4):
            B((0.28, 0.4, 10), (x, 8, 5.6), "-8a78e0")
        globe((3.4, 20, 7.5), 2.6, "ff9a5a", None, "*a05ac8", (22, 16, 0), dark=True)
    if rows:
        screen_board((-0.2, 6.6, 7.9), rows, 4.6)
        for x in (-1.6, 1.2):
            T([(x, 6.6, 9.2, 0.06), (x, 6.6, 14, 0.06)], "-8a78e0", 2, 8)
    if seats:
        for i in range(4):
            seat((-3.6 + i * 2.4, 5.2, 0), 1.0, ("-ff8a4a", "-4fe6d2")[i % 2])


def seat(at, size=1.0, color="ff8a4a", rot=(0, 0, 0)):
    """Il seggiolino di plastica: si siede a z = 1.1."""
    t = empty(at, rot, size)
    K((0, 0, 1.0), (0.85, 0.75, 0.14), color, n=4, parent=t)
    K((0, 0.72, 1.95), (0.85, 0.14, 0.95), color, n=3.5, parent=t)
    for x in (-0.6, 0.6):
        T([(x, 0, 0.95, 0.07), (x, 0, 0, 0.07)], "-b4c4e8", 2, 8, t)
    return t


def gate(number="7", color="8a5ac8", seed=6, open_="*2a2070", light="*6af0a0", rope=True, x=0.0):
    """L'uscita: portellone, numero acceso, corsia coi paletti."""
    sky("191448", seed, 12)
    ground("5048a8", far=6)
    B((30, 0.4, 16), (0, 6, 8), "-5a48a8")
    for i in range(6):
        T([(-9 + i * 3.6, 5.75, 0, 0.04), (-9 + i * 3.6, 5.75, 14, 0.04)], "*4a3a98", 2, 6)
    B((3.9, 0.5, 5.6), (x, 5.7, 2.8), "-" + color, bevel=0.3)
    B((3.2, 0.5, 5.0), (x, 5.55, 2.5), open_, bevel=0.25)
    B((2.0, 0.4, 1.35), (x, 5.5, 6.75), "*171340", bevel=0.1)
    digits((x, 5.2, 6.75), number, 1.0, light)
    if rope:
        for s in (-1, 1):
            for y in (0.8, 3.6):
                T([(s * 2.9, y, 0, 0.09), (s * 2.9, y, 1.7, 0.09)], "-ffd23a", 2)
                S((s * 2.9, y, 1.8), 0.17, "-ffd23a")
            T([(s * 2.9, 0.8, 1.6, 0.06), (s * 2.9, 2.2, 1.1, 0.06), (s * 2.9, 3.6, 1.6, 0.06)], "-ff5a8a")


def cabina(seed=7, color="5a48b0", seats=("-ff7cc0", "-4fe6d2"), holes=(-2.6, 0, 2.6), z=5.4):
    """Dentro l'astronave: oblò, cappelliere, file di sedili."""
    k._flat[("fbf7ee", 1.0, 0.0)] = vivid("e6ebff", 1.0, 0.22)
    ground("40388c", far=6)
    B((30, 0.4, 18), (0, 5, 9), "-" + color)
    for i, x in enumerate(holes):
        disk((x, 4.75, z), 1.05, "-c8b0ff", (90, 0, 0), 0.12)
        disk((x, 4.6, z), 0.82, "*15103e", (90, 0, 0), 0.06)
        rng = random.Random(seed + i)
        for _ in range(5):
            S((x + rng.uniform(-0.5, 0.5), 4.5, z + rng.uniform(-0.5, 0.5)), rng.uniform(0.03, 0.07), "*f2f4ff")
        if i % 2:
            globe((x + 0.2, 4.5, z - 0.1), 0.32, "ff9a5a", None, "*c89aff", (20, 16, 0))
    B((30, 1.6, 0.25), (0, 4.4, 8.0), "-7a66d8")
    for i in range(5):
        B((2.6, 0.2, 1.4), (-5.6 + i * 2.8, 3.6, 8.9), "-7a66d8", bevel=0.12)
        B((0.5, 0.1, 0.12), (-5.6 + i * 2.8, 3.45, 8.5), "-ffd23a")
    for i, x in enumerate((-3.1, 3.1) if seats else ()):
        K((x, 3.0, 1.9), (0.95, 0.3, 1.9), seats[i % 2], n=4)
        K((x, 2.8, 3.9), (0.6, 0.3, 0.42), "-f2f4ff", n=4)


def stiva(seed=8, color="4a3f96", nets=True):
    """La stiva: costole di metallo, casse e valigie ammucchiate."""
    k._flat[("fbf7ee", 1.0, 0.0)] = vivid("e6ebff", 1.0, 0.22)
    ground("4a4088", far=7)
    B((30, 0.4, 18), (0, 7, 9), "-" + color)
    for i in range(5):
        x = -6 + i * 3
        T([(x, 6.6, 0, 0.2), (x, 6.6, 12, 0.2)], "-9a86e8", 2, 8)
    S((0, 5.4, 9.2), 0.3, "*ff8a4a")
    rng = random.Random(seed)
    for i, (x, y, z, s) in enumerate(((-3.7, 4, 0, 1.25), (-3.5, 4.2, 1.75, 1.0), (3.6, 4, 0, 1.3), (3.7, 4.3, 1.85, 1.0), (-1.9, 5, 0, 1.1), (1.7, 5.2, 0, 1.1), (-3.6, 4.4, 3.2, 0.9), (3.5, 4.4, 3.3, 0.8))):
        if i % 3 == 1:
            B((1.8 * s, 1.4, 1.5 * s), (x, y, z + 0.75 * s), "-d09258", (0, 0, rng.uniform(-8, 8)))
            for q in (-1, 1):
                B((1.9 * s, 0.1, 0.16), (x, y - 0.75, z + 0.75 * s + q * 0.5 * s), "-ffc88a")
        else:
            suitcase((x, y, z), (0, 0, rng.uniform(-10, 10)), s, ("-ff7a6a", "-4fe6d2", "-b98aff", "-ffd23a")[i % 4], stickers=False)


def cockpit(seed=9, worlds=((3.0, 9.5, 1.8, "ff9a5a", "*a05ac8"),), dash=True):
    """La cabina di guida: vetrata, cruscotto, leve e spie."""
    spazio("191448", seed, worlds)
    for a, b in (((-3.4, 0), (-2.6, 9)), ((3.4, 0), (2.6, 9))):
        T([(a[0], 2.2, a[1], 0.22), (b[0], 2.2, b[1], 0.2)], "-9a86e8", 2)
    T([(-3.6, 2.2, 7.6, 0.2), (0, 2.2, 8.1, 0.22), (3.6, 2.2, 7.6, 0.2)], "-9a86e8")
    if dash:
        dashboard()


def dashboard(y=1.6, z=1.5):
    B((9, 1.0, z + 0.6), (0, y, z / 2 - 0.2), "-6a58c0", (-18, 0, 0), bevel=0.15)
    rng = random.Random(4)
    for i in range(18):
        x = (i % 9 - 4) * 0.72
        S((x, y - 0.62, z - 0.25 - (i // 9) * 0.45), 0.11, rng.choice(("*ff5a6a", "*ffe04a", "*6af0a0", "*8ff0ff", "-8a78e0")))


def prato(seed=10, house=True, color="1a1a56", fence=True):
    """La Terra di notte: colline, una casetta, lo steccato. Qui arrivano i rapitori."""
    sky(color, seed, 22, 4)
    S((5.5, 23, 11.5), 1.3, "*ffe9a0")
    S((0, 1, -28.0), (46, 34, 28.0), "-3fae6a", coat=0)
    for x, w, h in ((-7, 5, 3.4), (5, 6, 2.6)):
        S((x, 17, -0.5), (w, 1.5, h), "-2f8a5a", coat=0)
    if house:
        B((2.6, 1.6, 2.0), (-3.6, 9, 1.0), "-ff9a5a")
        poly([(-5.2, 8.1, 1.95), (-2.0, 8.1, 1.95), (-3.6, 8.1, 3.5)], "-ff5a6a", 1.6)
        for x in (-4.2, -3.0):
            B((0.6, 0.1, 0.7), (x, 8.1, 1.2), "*ffd86a")
    if fence:
        for i in range(8):
            B((0.22, 0.12, 1.1), (-4.9 + i * 1.4, 5, 0.45), "-e0c8a0")
        for z in (0.35, 0.75):
            B((12, 0.08, 0.14), (0, 4.95, z), "-e0c8a0")
    rng = random.Random(seed)
    for i in range(9):
        x, y = rng.uniform(-3.2, 3.2), rng.uniform(-3, 3)
        for a in (-0.12, 0, 0.12):
            T([(x + a, y, 0, 0.03), (x + a * 2.5, y, 0.28, 0.01)], "*4fd07a", 2, 6)


def anello(seed=11, planet="ff9a5a", band="ffd98a", ring="b98aff", dirt=True, color="1b1650"):
    """In piedi sull'anello del pianeta: una pista larga che gira dietro, il pianeta che riempie il fondo."""
    sky(color, seed, 26, -4)
    globe((1.5, 22, 5.8), 6.4, planet, band, None, (12, 16, 0), dark=True)
    for r1, r2, c in ((16.0, 19.2, ring), (12.4, 15.7, "6a58d0"), (19.5, 21.5, "ff7cc0")):
        ringplane((1.5, 14.5, -0.1), r1, r2, "-" + c, (0, 0, 0), 0.08)
    if dirt:
        rng = random.Random(seed)
        for i in range(9):
            x, y = rng.uniform(-3.2, 3.2), rng.uniform(-3.5, 1.5)
            S((x, y, 0.0), (rng.uniform(0.25, 0.55), rng.uniform(0.2, 0.35), 0.05), "-8a5a3c")


def nastro(seed=12, color="5a48a8", y=1.4):
    """Il ritiro bagagli: il nastro gira, le valigie degli altri passano."""
    sky("191448", seed, 10)
    ground("4a44a0", far=7)
    B((30, 0.4, 18), (0, 7, 9), "-" + color)
    B((3.0, 0.3, 2.4), (-2.6, 6.7, 2.6), "*120e34", bevel=0.1)
    for i in range(7):
        B((0.36, 0.1, 2.0), (-3.9 + i * 0.43, 6.45, 2.7), "-8a78e0", bevel=0.02)
    K((0, 3.6, 0.55), (4.8, 1.2, 0.6), "-9a86e8", n=5)
    B((9.4, 2.0, 0.1), (0, 3.6, 1.2), "-3a3478")
    for i, (x, c) in enumerate(((-2.7, "-ff7a6a"), (0.2, "-4fe6d2"), (2.9, "-ffd23a"))):
        suitcase((x, 3.6, 1.25), (0, 0, 8 - i * 9), 0.9, c)


def mensa(seed=13, color="6a3f98"):
    """La mensa: banco, tubetti sugli scaffali, oblò."""
    k._flat[("fbf7ee", 1.0, 0.0)] = vivid("e6ebff", 1.0, 0.22)
    ground("4a3f96", far=6)
    B((30, 0.4, 18), (0, 6, 9), "-" + color)
    for z in (4.2, 6.6):
        B((9, 0.8, 0.16), (0, 5.4, z), "-c8a0ff")
        for i in range(7):
            c = ("-ff7cc0", "-4fe6d2", "-ffd23a", "-ff8a4a", "-a6f04a")[(i + int(z)) % 5]
            pack_tube((-3.6 + i * 1.2, 5.3, z + 1.05), (0, 0, 0), 0.85, c, squeeze=False)


def laboratorio(seed=14, color="2f4f98"):
    """Il laboratorio di bordo: vasche con le bollicine, tubi, spie."""
    k._flat[("fbf7ee", 1.0, 0.0)] = vivid("e6ebff", 1.0, 0.22)
    ground("3a4a98", far=6)
    B((30, 0.4, 18), (0, 6, 9), "-" + color)
    rng = random.Random(seed)
    for x, c in ((-3.2, "*1f6a5a"), (3.2, "*6a2a6a")):
        L([(0, 0), (1.15, 0), (1.15, 0.6), (0, 0.6)], (x, 4.6, 0), "-9ab0f0")
        L([(0, 0.6), (0.95, 0.6), (0.95, 5.4), (0, 5.4)], (x, 4.6, 0), c)
        L([(0, 5.4), (1.15, 5.4), (0.9, 6.1), (0, 6.1)], (x, 4.6, 0), "-9ab0f0")
        for _ in range(9):
            S((x + rng.uniform(-0.65, 0.65), 3.6, rng.uniform(1.0, 5.0)), rng.uniform(0.06, 0.16), "*8ff0d0" if x < 0 else "*ff9ae8")
        T([(x, 4.6, 6.1, 0.2), (x, 4.6, 8, 0.2), (x * 0.4, 5.2, 8.8, 0.2), (0, 5.4, 12, 0.2)], "-9ab0f0")
    screen_line((0, 5.6, 5.6))


def screen_line(at, w=2.6, h=1.7, color="*6af0a0"):
    """Un monitor con la riga del battito."""
    x, y, z = at
    B((w + 0.3, 0.3, h + 0.3), at, "-9ab0f0", bevel=0.1)
    B((w, 0.3, h), (x, y - 0.06, z), "*0e1a3a", bevel=0.05)
    pts = [(-0.5, 0), (-0.25, 0), (-0.15, 0.3), (-0.03, -0.32), (0.08, 0.2), (0.16, 0), (0.5, 0)]
    for a, b in zip(pts, pts[1:]):
        T([(x + a[0] * w * 0.9, y - 0.25, z + a[1] * h, 0.045), (x + b[0] * w * 0.9, y - 0.25, z + b[1] * h, 0.045)], color, 2, 6)


def corsia(seed=15, worlds=((-5.0, 10.2, 1.7, "4fe6d2", None),), stripes=True):
    """L'autostrada tra gli asteroidi: due file di boe e le frecce."""
    spazio("191448", seed, worlds)
    if stripes:
        for i in range(6):
            y = -2 + i * 3.6
            for s in (-1, 1):
                q = 3.0 + 0.1 * i
                S((s * q, y, -0.6 + i * 0.12), 0.2, "*ffd23a" if i % 2 else "*ff5a8a")
            B((0.35, 1.5, 0.05), (0, y + 0.8, -0.8 + i * 0.12), "*5a50b8")


def asteroid(at, r=1.0, color="9a86c8", seed=1, rot=(0, 0, 0)):
    rng = random.Random(seed)
    t = empty(at, rot, r)
    parts = [((0, 0, 0), (1.0, 0.9, 0.85))] + [((rng.uniform(-0.6, 0.6), rng.uniform(-0.3, 0.3), rng.uniform(-0.5, 0.5)), rng.uniform(0.45, 0.65)) for _ in range(5)]
    bm = bmesh.new()
    for p in parts:
        k.add_ball(bm, *p)
    o = k.link("asteroide", k.mesh_of(bm), M(color, 0))
    r_ = o.modifiers.new("r", "REMESH")
    r_.mode, r_.voxel_size = "VOXEL", 0.07
    o.modifiers.new("s", "SMOOTH").iterations = 6
    o.parent = t
    for x, z, q in ((-0.35, 0.3, 0.2), (0.4, -0.1, 0.26), (-0.1, -0.45, 0.16)):
        ring = hoop((x, -0.93, z), q, 0.05, color, (90, 0, 0))
        ring.parent = t
    return t


def citta(seed=16, color="1b1650", ground_="4a4098"):
    """La città di un altro pianeta: torri coi finestrini, un disco che passa."""
    sky(color, seed, 20, 5)
    ground(ground_, far=8)
    rng = random.Random(seed)
    for i in range(8):
        x, h, w = -8.2 + i * 2.3, rng.uniform(4, 9), rng.uniform(1.5, 2.1)
        c = ("-7a5af0", "-4f8af0", "-c05ab8")[i % 3]
        K((x, 13, h / 2), (w / 2, 0.8, h / 2), c, n=5, taper=0.15 * (i % 2))
        if i % 2:
            S((x, 13, h + 0.4), 0.7, c)
            T([(x, 13, h + 0.9, 0.06), (x, 13, h + 2.2, 0.03)], c, 2, 6)
        for _ in range(7):
            B((0.26, 0.05, 0.34), (x + rng.choice((-0.4, 0, 0.4)), 12.1, rng.uniform(0.8, h - 0.7)), rng.choice(("*ffd86a", "*8ff0ff", "*ff9ad8")), bevel=0.02)


# ---------------------------------------------------------------- gli oggetti di scena

def shot(lens=70, z=2.6, x=0.0, **kw):
    return view((x, 0, z), lens, **kw)


def house(at, size=1.0, rot=(0, 0, 0), wall="ffb070", roof="ff5a6a", lit=True):
    t = empty(at, rot, size)
    B((2.0, 1.4, 1.5), (0, 0, 0.75), wall, parent=t)
    poly([(-1.35, -0.8, 1.45), (1.35, -0.8, 1.45), (0, -0.8, 2.6)], roof, 1.7, t).location = (0, 1.6, 0)
    B((0.35, 0.35, 0.8), (0.65, 0.2, 2.2), "c8b0ff", parent=t)
    B((0.45, 0.1, 0.85), (0, -0.72, 0.43), "8a5ad0", parent=t)
    for x in (-0.65, 0.65):
        B((0.45, 0.1, 0.5), (x, -0.72, 0.85), "*ffd86a" if lit else "-3a3a7a", parent=t)
    return t


def chicken(at, size=1.0, rot=(0, 0, 0), color="f2f4ff", look=(0, -1, 0), beak=True):
    with posed(at, rot, size):
        S((0, 0, 0.75), (0.68, 0.62, 0.66), color)
        S((0, -0.18, 1.45), (0.42, 0.4, 0.45), color)
        for i, a in enumerate((-28, 0, 28)):
            S((math.sin(math.radians(a)) * 0.25, -0.15, 1.95 - abs(a) * 0.002), (0.13, 0.1, 0.2), RED, (0, a, 0))
        for s in (-1, 1):
            k.eye((s * 0.19, -0.5, 1.55), 0.14, look, None, pupil=0.5, iris="7a3af0")
            S((s * 0.66, -0.05, 0.8), (0.16, 0.4, 0.34), color, (0, s * -18, 0))
            T([(s * 0.22, 0, 0.2, 0.06), (s * 0.24, -0.08, -0.05, 0.06), (s * 0.3, -0.4, -0.08, 0.05)], "ffa23c", 2, 8)
        L([(0.14, 0), (0.1, 0.12), (0, 0.32)], (0, -0.55, 1.4), "ffa23c", (90, 0, 0), seg=12)
        S((0, -0.56, 1.18), (0.1, 0.07, 0.15), RED)


def gnome(at, size=1.0, rot=(0, 0, 0)):
    with posed(at, rot, size):
        K((0, 0, 0.6), (0.5, 0.42, 0.6), "6a8aff", n=3)
        S((0, -0.05, 1.35), (0.42, 0.4, 0.4), "ffc8a0")
        S((0, -0.22, 1.05), (0.42, 0.3, 0.45), "f2f4ff")
        S((0, -0.46, 1.32), 0.13, "ff9a8a")
        for s in (-1, 1):
            S((s * 0.16, -0.42, 1.46), 0.055, "-1a1040")
            S((s * 0.25, -0.25, 0.08), (0.24, 0.36, 0.13), "8a5ad0")
        L([(0, 0), (0.5, 0), (0.28, 0.6), (0, 1.25)], (0, 0, 1.5), RED, (-4, 5, 0))


def plunger(at, rot=(0, 0, 0), size=1.0, color="ff5a6a", stick="ffd9a0", parent=None, long_=2.0):
    """La ventosa: la coppa in basso, il manico lungo +Z."""
    t = empty(at, rot, size)
    t.parent = parent
    L([(0.55, 0), (0.6, 0.02), (0.5, 0.35), (0.16, 0.5), (0, 0.52)], (0, 0, 0), color, parent=t, coat=0.8)
    T([(0, 0, 0.45, 0.08), (0, 0, long_, 0.08)], stick, 2, 10, t)
    return t


def flower(at, size=1.0, color="ff7cc0", rot=(0, 0, 0), stem=1.2, parent=None):
    t = empty(at, rot, size)
    t.parent = parent
    T([(0, 0, -stem, 0.05), (0.05, 0, 0, 0.05)], "4fd07a", 3, 8, t)
    S((0.18, 0, -stem * 0.55), (0.2, 0.05, 0.1), "4fd07a", (0, -30, 0), t)
    for i in range(6):
        a = i * math.tau / 6
        S((math.cos(a) * 0.26, -0.03, math.sin(a) * 0.26), (0.18, 0.08, 0.18), color, parent=t)
    S((0, -0.1, 0), 0.16, "ffe04a", parent=t)
    return t


def bouquet(at, size=1.0):
    x, y, z = at
    for i, (dx, dz, c) in enumerate(((-0.4, 0.1, "ff7cc0"), (0.4, 0.1, "ffa23c"), (0, 0.45, "b98aff"), (-0.2, -0.1, "4fe6d2"), (0.22, -0.12, "ffe04a"))):
        flower((x + dx * size, y - 0.1 * (i > 2), z + dz * size), 0.85 * size, c, (0, dx * 40, 0), 0.9)
    L([(0, 0), (0.12, 0), (0.42, 0.8), (0, 0.8)], (x, y, z - 1.05 * size), "e0c4ff").scale = (size,) * 3


def wheel_(at, rot=(0, 0, 0), size=1.0, color="ff8a4a"):
    """Il volante."""
    t = empty(at, rot, size)
    hoop((0, 0, 0), 0.75, 0.11, color, (90, 0, 0), t)
    for a in (90, 210, 330):
        q = math.radians(a)
        T([(0, 0, 0, 0.09), (math.cos(q) * 0.72, 0, math.sin(q) * 0.72, 0.07)], STEEL, 2, 8, t)
    S((0, -0.03, 0), (0.22, 0.12, 0.22), "ffe04a", parent=t)
    return t


def bolt(at, size=1.0, color="*fff04a", rot=(0, 0, 0)):
    t = empty(at, rot, size)
    poly([(0.1, 0, 1), (-0.45, 0, -0.1), (-0.05, 0, -0.1), (-0.2, 0, -1), (0.45, 0, 0.2), (0.05, 0, 0.2), (0.45, 0, 1)], color, 0.08, t)
    return t


def coin(at, r=0.22, rot=(90, 0, 0)):
    disk(at, r, GOLD, rot, 0.07, seg=22)


def balloon(at, hand, color="ff7cc0", size=1.0):
    p = V(at)
    S(p, (0.55 * size, 0.5 * size, 0.66 * size), color, coat=0.8)
    T([(*(p - V((0, 0, 0.64 * size))), 0.02), (*((p + V(hand)) / 2 + V((0, 0, -0.2))), 0.02), (*hand, 0.02)], "*c8d0ff", 6, 6)


def cactus(at, size=1.0, color="4fd07a", hurt=False):
    with posed(at, (0, 0, 0), size):
        T([(0, 0, 0, 0.5), (0, 0, 1.6, 0.55), (0, 0, 3.2, 0.5)], color)
        for s, z in ((-1, 1.4), (1, 1.9)):
            T([(s * 0.3, 0, z, 0.26), (s * 1.0, 0, z, 0.28), (s * 1.1, 0, z + 1.0, 0.26)], color)
        rng = random.Random(3)
        for i in range(26):
            a, z = rng.uniform(-1.3, 1.3), rng.uniform(0.3, 3.3)
            p = V((math.sin(a) * 0.52, -math.cos(a) * 0.52, z))
            T([(*p, 0.03), (*(p + V((math.sin(a) * 0.25, -math.cos(a) * 0.2, 0.05))), 0.01)], "*fff6c0", 2, 5)
        flower((0.05, -0.1, 3.75), 0.8, "ff7cc0", stem=0.1)


def duck(at, size=1.0, rot=(0, 0, 0)):
    """La paperella."""
    t = empty(at, rot, size)
    S((0, 0, 0.35), (0.5, 0.4, 0.34), "ffe04a", parent=t)
    S((-0.22, -0.05, 0.85), 0.3, "ffe04a", parent=t)
    S((-0.52, -0.1, 0.8), (0.18, 0.16, 0.07), "ff8a3a", parent=t)
    S((-0.32, -0.3, 0.95), 0.055, "-1a1040", parent=t)
    T([(0.35, 0, 0.45, 0.16), (0.62, 0, 0.72, 0.04)], "ffe04a", parent=t)


def tub(at, size=1.0, color="ff7cc0", foam=True, w=2.2):
    """La vasca coi piedini: il bordo a z = 1.6."""
    t = empty(at, (0, 0, 0), size)
    K((0, 0, 0.85), (w, 1.15, 0.75), color, n=3.6, taper=-0.18, parent=t)
    T([(math.cos(i * math.tau / 24) * w * 1.12, math.sin(i * math.tau / 24) * 1.28, 1.5, 0.13) for i in range(25)], WHITE, 3, 10, t)
    for s in (-1, 1):
        S((s * w * 0.6, -0.75, 0.12), (0.22, 0.26, 0.2), GOLD, parent=t)
    if foam:
        rng = random.Random(4)
        for i in range(15):
            a = i * math.tau / 15
            S((math.cos(a) * w * 0.88, math.sin(a) * 0.95, 1.62 + rng.uniform(0, 0.12)), rng.uniform(0.28, 0.44), "dfe8ff", parent=t, coat=0)
    return t


def foam(spots, color="dfe8ff"):
    for x, y, z, r in spots:
        S((x, y, z), r, color, coat=0.2)


def bubbles(spots):
    for x, y, z, r in spots:
        hoop((x, y, z), r, 0.03, "*8ff0ff", (90, 0, 0))
        S((x - r * 0.35, y - 0.05, z + r * 0.35), r * 0.16, "*ffffff")


def stink(at, size=1.0, color="*a6d84a", n=3):
    """La puzza: righe a onda che salgono."""
    x, y, z = at
    for i in range(n):
        q = (i - (n - 1) / 2) * 0.42 * size
        T([(x + q, y, z, 0.02), (x + q + 0.14 * size, y, z + 0.3 * size, 0.06), (x + q - 0.1 * size, y, z + 0.65 * size, 0.06), (x + q + 0.08 * size, y, z + 1.0 * size, 0.015)], color, 6, 8)


def banana(at, size=1.0, rot=(0, 0, 0), peel=False):
    t = empty(at, rot, size)
    if not peel:
        T([(-0.6, 0, 0.25, 0.05), (-0.35, 0, -0.05, 0.19), (0.1, 0, -0.12, 0.21), (0.5, 0, 0.15, 0.16), (0.68, 0, 0.42, 0.05)], "ffe04a", parent=t)
    else:
        for a in (200, 250, 290, 340):
            q = math.radians(a)
            T([(0, 0, 0.35, 0.12), (math.cos(q) * 0.45, math.sin(q) * 0.45, 0.28, 0.12), (math.cos(q) * 0.85, math.sin(q) * 0.85, 0.02, 0.05)], "ffe04a", parent=t, squash=0.5)
        T([(0, 0, 0.3, 0.12), (0, 0, 0.6, 0.06)], "ffe04a", parent=t)


def lens_(at, r=1.0, rot=(0, 0, 0), color=GOLD, handle=(0.7, -0.7), glass="*1f3a7a"):
    """La lente: si vede dentro quello che si mette davanti al vetro."""
    t = empty(at, rot, r)
    hoop((0, 0, 0), 1.0, 0.12, color, (90, 0, 0), t)
    if glass:
        disk((0, 0.1, 0), 0.97, glass, (90, 0, 0), 0.04, t)
    d = V((handle[0], 0, handle[1])).normalized()
    T([(*(d * 1.05), 0.1), (*(d * 2.0), 0.14)], "8a5ad0", 2, 10, t)
    T([(-0.62, -0.1, 0.35, 0.03), (-0.35, -0.1, 0.65, 0.05), (-0.05, -0.1, 0.75, 0.03)], "*ffffff", 6, 6, t)
    return t


def nightcap(at, size=1.0, color="7a8aff", side=1):
    x, y, z = at
    s = size
    T([(x, y, z - 0.25 * s, 0.85 * s), (x + 0.1 * side * s, y, z + 0.35 * s, 0.55 * s), (x + 0.75 * side * s, y - 0.1, z + 0.75 * s, 0.28 * s), (x + 1.3 * side * s, y - 0.2, z + 0.2 * s, 0.1 * s)], color, seg=24)
    S((x + 1.35 * side * s, y - 0.2, z + 0.05 * s), 0.24 * s, WHITE)


def brush(at, rot=(0, 0, 0), size=1.0, color="ffa23c"):
    """Lo spazzolone: setole in basso, manico lungo +Z."""
    t = empty(at, rot, size)
    B((1.2, 0.4, 0.22), (0, 0, 0.35), color, parent=t)
    for i in range(7):
        T([((i - 3) * 0.17, 0, 0.28, 0.08), ((i - 3) * 0.2, 0, -0.05, 0.07)], "f2f4ff", 2, 8, t)
    T([(0, 0, 0.4, 0.08), (0, 0, 2.6, 0.08)], "c8b0ff", 2, 10, t)
    return t


def bucket(at, size=1.0, color="4f9aff", suds=True):
    t = empty(at, (0, 0, 0), size)
    L([(0, 0), (0.5, 0), (0.65, 1.0), (0.56, 1.0), (0.45, 0.12), (0, 0.12)], (0, 0, 0), color, parent=t)
    T([(-0.62, 0, 1.0, 0.04), (0, -0.2, 1.55, 0.04), (0.62, 0, 1.0, 0.04)], STEEL, parent=t)
    if suds:
        for x, r in ((-0.3, 0.26), (0.1, 0.32), (0.38, 0.22)):
            S((x, -0.1, 1.02), r, "dfe8ff", parent=t)


def cart_(at, size=1.0, color="b4c4e8"):
    """Il carrello della spesa."""
    t = empty(at, (0, 0, 0), size)
    for z, w, d in ((1.0, 1.25, 0.8), (1.5, 1.4, 0.9), (2.0, 1.55, 1.0)):
        T([(-w, -d, z, 0.06), (w, -d, z, 0.06)], color, 2, 8, t)
        T([(-w, d, z, 0.06), (w, d, z, 0.06)], color, 2, 8, t)
        for s in (-1, 1):
            T([(s * w, -d, z, 0.06), (s * w, d, z, 0.06)], color, 2, 8, t)
    for i in range(7):
        x = -1.2 + i * 0.4
        T([(x, -0.8, 1.0, 0.045), (x * 1.24, -1.0, 2.0, 0.045)], color, 2, 6, t)
    for x in (-1, 1):
        T([(x, 0, 1.0, 0.07), (x, 0, 0.4, 0.07)], color, 2, 8, t)
        S((x, 0, 0.25), 0.27, "5a5ab0", parent=t)
    return t


def trolley(at, size=1.0, color="8f9aff"):
    t = empty(at, (0, 0, 0), size)
    B((2.4, 1.1, 0.16), (0, 0, 2.6), color, parent=t)
    for x in (-1.1, 1.1):
        T([(x, 0, 2.6, 0.08), (x, 0, 0.3, 0.08)], STEEL, 2, 8, t)
        S((x, 0, 0.2), 0.22, "5a5ab0", parent=t)
    return t


def cobweb(at, size=1.0, rot=(0, 0, 0), color="*9a90d8"):
    """Una ragnatela d'angolo: si apre verso +X e -Z."""
    t = empty(at, rot, size)
    d = [V((math.cos(math.radians(a)), 0, -math.sin(math.radians(a)))) for a in (0, 30, 60, 90)]
    for q in d:
        T([(0, 0, 0, 0.03), (*q * 1.5, 0.03)], color, 2, 6, t)
    for r in (0.6, 1.05):
        for a, b in zip(d, d[1:]):
            T([(*a * r, 0.03), (*((a + b) * r * 0.42), 0.03), (*b * r, 0.03)], color, 3, 6, t)


def siren(at, size=1.0, color="*4f8aff"):
    t = empty(at, (0, 0, 0), size)
    L([(0, 0), (0.42, 0), (0.42, 0.14), (0, 0.14)], (0, 0, 0), STEEL, parent=t)
    L([(0, 0.12), (0.34, 0.12), (0.34, 0.45), (0.2, 0.66), (0, 0.7)], (0, 0, 0), color, parent=t)


def popcorn(at, size=1.0, rot=(0, 0, 0)):
    t = empty(at, rot, size)
    for i in range(8):
        a = i * math.tau / 8
        c = "ff5a6a" if i % 2 else "f2f4ff"
        B((0.3, 0.06, 1.0), (math.cos(a) * 0.38, math.sin(a) * 0.38, 0.5), c, (0, 0, math.degrees(a) + 90), t, 0.01)
    rng = random.Random(2)
    for _ in range(12):
        S((rng.uniform(-0.35, 0.35), rng.uniform(-0.35, 0.3), 1.05 + rng.uniform(0, 0.25)), 0.15, "fff0b0", parent=t)


def shades(at, size=1.0, rot=(0, 0, 0), color="-2a2060"):
    t = empty(at, rot, size)
    for x in (-0.42, 0.42):
        disk((x, 0, 0), 0.38, color, (90, 0, 0), 0.08, t)
        hoop((x, -0.06, 0), 0.38, 0.05, "ffd23a", (90, 0, 0), t)
    B((0.2, 0.08, 0.1), (0, -0.05, 0.05), "ffd23a", parent=t, bevel=0.02)


def cake(at, size=1.0, candles=3, lit=True, sad=False):
    t = empty(at, (0, 0, 0), size)
    L([(0, 0), (1.1, 0), (1.1, 0.7), (0, 0.7)], (0, 0, 0), "ff9ac8", parent=t)
    L([(0, 0.7), (0.72, 0.7), (0.72, 1.25), (0, 1.25)], (0, 0, 0), "fff0d0", parent=t)
    for i in range(10):
        a = i * math.tau / 10
        S((math.cos(a) * 1.05, math.sin(a) * 1.05, 0.66), (0.24, 0.24, 0.18), "f2f4ff", parent=t)
    for i in range(candles):
        x = (i - (candles - 1) / 2) * 0.4
        T([(x, 0, 1.2, 0.07), (x + (0.2 if sad else 0), 0, 1.65 if not sad else 1.5, 0.07)], ("4fe6d2", "ffe04a", "b98aff")[i % 3], 3, 8, t)
        if lit:
            S((x, 0, 1.82), (0.08, 0.08, 0.15), "*ffc84a", parent=t)
    return t


def vacuum(at, rot=(0, 0, 0), size=1.0, color="ff5a6a"):
    """L'aspirapolvere, di fianco: il muso verso -X."""
    t = empty(at, rot, size)
    K((0, 0, 0.6), (1.1, 0.6, 0.5), color, n=3, parent=t)
    K((-0.85, 0, 0.6), (0.35, 0.45, 0.4), "f2f4ff", n=3, parent=t)
    for y in (-0.55, 0.55):
        disk((0.5, y, 0.4), 0.4, "5a5ab0", (90, 0, 0), 0.14, t)
        disk((0.5, y - 0.06, 0.4), 0.18, "ffd23a", (90, 0, 0), 0.14, t)
    return t


def lamppost(at, bend=0.0, h=6.0, size=1.0):
    t = empty(at, (0, 0, 0), size)
    T([(0, 0, 0, 0.14), (bend * 0.2, 0, h * 0.4, 0.13), (bend, 0, h * 0.8, 0.12), (bend + 0.5, 0, h, 0.11), (bend + 1.1, 0, h - 0.05, 0.1)], "c8b0ff", parent=t)
    K((bend + 1.25, 0, h - 0.15), (0.45, 0.25, 0.14), "8a5ad0", parent=t)
    S((bend + 1.25, 0, h - 0.3), (0.34, 0.2, 0.12), "*ffe9a0", parent=t)


def planet_face(color="ff8a5a", mouth="muso", r=1.9, at=(0, 0, 0), pattern=None, ring=None, eyes=2, tilt=(18, 12, 0), inner=1.3, outer=1.75, right=None, left=None, **kw):
    """Un pianeta vivo; `at` è il centro."""
    with posed(at):
        ey = {2: ((-0.36, 0.2, 0.25), (0.36, 0.2, 0.25)), 1: ((0, 0.22, 0.4),)}[eyes]
        mk, mw, mh = MOUTHS[mouth]
        hands = [(p[:3], p[3], (s * r * 0.85, -0.1, -0.2 * r), 1.1) for s, p in ((1, right), (-1, left)) if p]
        _whites("7a3af0")
        s = beast([((0, 0, 0), r)], [], color, [(x * r, z * r, q * r) for x, z, q in ey], (mk, 0, -0.38 * r, mw * r * 1.4, mh * r * 1.4), hands, pattern, iris="7a3af0", pod=0, **kw)
        if ring:
            ringplane((0, 0, 0), inner * r, outer * r, ring, tilt, 0.05)
    return s


def bench(at=(0, 0, 0), n=4, colors=("ff8a4a", "4fe6d2")):
    for i in range(n):
        seat((at[0] + (i - (n - 1) / 2) * 1.75, at[1], at[2]), 1.0, colors[i % 2])


def valigiotto(color="arancio", mouth="denti", look=(0, -1, 0), open_=0.6, right=None, left=None, cord=True, eyes=2, trim="8a5ad0", legs=True):
    """Una valigia viva, larga 2.4: z = 0 è terra."""
    _whites("ff4a4a")
    parts = [((0, 0, 1.05), (1.2, 0.55, 0.9), (0, 0, 0), 4, 5)]
    tt = []
    if legs:
        for s in (-1, 1):
            tt.append([(s * 0.7, 0, 0.35, 0.22), (s * 0.75, -0.1, 0.1, 0.2)])
            parts.append(((s * 0.75, -0.25, 0.1), (0.26, 0.38, 0.16)))
    hands = [(p[:3], p[3], (s * 1.1, -0.1, 0.9), 0.85) for s, p in ((1, right), (-1, left)) if p]
    mk, mw, mh = MOUTHS[mouth]
    s = beast(parts, tt, color, ((-0.45, 1.5, 0.3), (0.45, 1.5, 0.3)) if eyes == 2 else ((0, 1.5, 0.42),), (mk, 0, 0.78, mw * 2.6, mh * 2.4), hands, None, look=look, open_=open_, tilt=14, iris="ff4a4a")
    T([(-0.35, 0, 1.9, 0.09), (-0.25, 0, 2.2, 0.09), (0.25, 0, 2.2, 0.09), (0.35, 0, 1.9, 0.09)], trim)
    if cord:
        for x in (-0.95, 0.95):
            B((0.13, 1.16, 1.86), (x, 0, 1.05), "fff0c0", bevel=0.03)
    for x in (-1, 1):
        for z in (0.2, 1.9):
            S((x * 1.12, -0.4, z), 0.16, GOLD)
    return s


def beast_case(color):
    """La valigia spalancata come una bocca: coperchio con gli occhi, denti di cerniera, lingua di vestiti."""
    _whites("ffb02e")
    low = K((0, 0, 0.6), (1.35, 0.8, 0.5), monsters.COLORS[color][0], n=5)
    top = beast([((0, 0.15, 2.35), (1.35, 0.75, 0.6), (-16, 0, 0), 4, 5)], [], color, ((-0.55, 2.55, 0.38), (0.55, 2.55, 0.38)), None, look=(0.5, -1, -0.3), open_=0.55, tilt=18, iris="ffb02e")
    B((2.4, 0.9, 1.0), (0, 0.35, 1.45), "*2a0a30", bevel=0.05)
    for i in range(7):
        x = -1.08 + i * 0.36
        L([(0.16, 0), (0, 0.42)], (x, -0.68, 1.02), WHITE, seg=10)
        L([(0.16, 0), (0, -0.42)], (x, -0.62, 1.82), WHITE, seg=10)
    T([(0.1, 0.1, 1.15, 0.4), (0.15, -0.8, 1.2, 0.42), (0.2, -1.25, 0.8, 0.4), (0.25, -1.3, 0.35, 0.25)], "ff5a7a", squash=0.35)
    T([(-0.75, -0.2, 1.1, 0.14), (-0.85, -0.95, 1.1, 0.15), (-0.8, -1.05, 0.45, 0.13), (-0.6, -1.1, 0.3, 0.12)], "ffe04a")
    T([(-0.4, 0.2, 2.95, 0.09), (-0.3, 0.2, 3.25, 0.09), (0.3, 0.2, 3.25, 0.09), (0.4, 0.2, 2.95, 0.09)], "8a5ad0")
    for x in (-1.0, 1.0):
        S((x, -0.35, 0.1), (0.3, 0.42, 0.18), "8a5ad0")
        B((0.14, 0.1, 0.9), (x, -0.8, 0.6), "fff0c0")
    return low, top


def door(at, rot=(0, 0, 0), size=1.0, number="7", color="ff8a4a", w=2.2, h=3.8, open_=70, parent=None):
    """Una porta d'imbarco da sola, col numero e l'anta aperta."""
    t = empty(at, rot, size)
    for x in (-w / 2 - 0.12, w / 2 + 0.12):
        B((0.26, 0.4, h), (x, 0, h / 2), color, parent=t, bevel=0.06)
    B((w + 0.5, 0.4, 0.28), (0, 0, h + 0.1), color, parent=t, bevel=0.06)
    B((1.5, 0.35, 1.0), (0, 0, h + 0.75), "*171340", parent=t, bevel=0.08)
    digits((0, -0.24, h + 0.75), number, 0.75, "*6af0a0", t)
    if open_ is not None:
        a = math.radians(open_)
        B((w, 0.14, h - 0.05), (-w / 2 + math.cos(a) * w / 2, -math.sin(a) * w / 2, h / 2), "c8b0ff", (0, 0, -open_), t)
    return t


def flies(at, spots_, color="*c8f05a"):
    """Le mosche: un puntino e due alucce, col ricciolo del volo."""
    x, y, z = at
    for dx, dz in spots_:
        S((x + dx, y, z + dz), 0.075, "-2a2060")
        for s in (-1, 1):
            S((x + dx + s * 0.08, y - 0.03, z + dz + 0.09), (0.08, 0.02, 0.05), "*dfe8ff", (0, s * -30, 0))
        T([(x + dx + 0.16, y, z + dz - 0.05, 0.02), (x + dx + 0.34, y, z + dz - 0.2, 0.03), (x + dx + 0.5, y, z + dz - 0.05, 0.02)], color, 5, 6)


def grime(ring_r, z=0.0, n=9, seed=1, color="8a5a3c", y_scale=1.0):
    """Le macchie di sporco lungo un cerchio disteso, solo sul lato davanti."""
    rng = random.Random(seed)
    for i in range(n):
        a = math.radians(-160 + 140 * i / (n - 1))
        S((math.cos(a) * ring_r, math.sin(a) * ring_r * y_scale, z), (rng.uniform(0.16, 0.34), 0.16, rng.uniform(0.09, 0.15)), color, coat=0.1)


def padlock(at, size=1.0, color=GOLD):
    t = empty(at, (0, 0, 0), size)
    K((0, 0, 0), (0.42, 0.2, 0.36), color, n=5, parent=t)
    T([(-0.26, 0, 0.3, 0.08), (-0.24, 0, 0.7, 0.08), (0, 0, 0.88, 0.08), (0.24, 0, 0.7, 0.08), (0.26, 0, 0.3, 0.08)], STEEL, parent=t)
    S((0, -0.2, 0.05), (0.09, 0.05, 0.09), "-2a2060", parent=t)
    B((0.07, 0.06, 0.2), (0, -0.2, -0.08), "-2a2060", parent=t, bevel=0.01)


# ---------------------------------------------------------------- le carte

def card_1():
    """Sgralatto il Sondatore: il nano sta benissimo. È di gesso."""
    prato(1)
    yield
    with posed((-0.75, 0.2, 0), (0, 5, 16)):
        a = alien("goccia", "turchese", "riso", (1.75, -1.75, 1.75, "presa"), (-1.5, -1.0, 1.6, "aperta"), look=(0.8, -1, -0.4), pattern=belly())
        hoop(a.c + V((0, -0.72, 0.98)), 0.24, 0.06, STEEL, (70, 0, 0))
        for s in (-1, 1):
            T([(s * 0.95, -0.2, a.c.z, 0.06), (s * 0.85, -0.75, a.mz - 0.55, 0.05), (0.1, -1.15, a.mz - 0.95, 0.05)], "ff7cc0")
        T([(0.1, -1.15, a.mz - 0.95, 0.05), (0.9, -1.75, 1.0, 0.05), (1.75, -1.95, 1.75, 0.05)], "ff7cc0")
    gnome((1.45, -1.2, 0), 1.15, (0, 0, -14))
    disk((1.2, -1.85, 1.0), 0.2, STEEL, (80, 0, -14), 0.12)
    heart((1.55, -1.2, 3.75), 0.5, "*ff5a7a")
    for i, (x, z) in enumerate(((2.05, 4.1), (1.05, 4.05))):
        heart((x, -1.2, z), 0.25, "*ff5a7a")
    return shot(70, 2.45)


def card_2():
    """Cicnerello il Rapitore: la mucca dice che il servizio è lento."""
    prato(10)
    beam((0, 1.6, 5.4), (0, 1.6, 0.05), 0.7, 2.1)
    yield
    saucer((0, 0.4, 5.1), size=0.95, dome=None)
    with posed((0.1, 0.2, 5.15), size=0.62):
        alien("grigio", "lime", "riso", (1.7, -1.4, 1.9, "aperta"), (-1.7, -1.4, 0.9, "punta"), legs=None, horns="due", look=(0, -1, -0.6))
    with posed((0, -0.4, 0.7), (0, -8, 0), 0.92):
        cow(mouth="muso", look=(0, -1, 0.7))
    return shot(56, 3.35)


def card_3():
    """Gruzzirello Senza Patente: milioni di chilometri di vuoto e un lampione."""
    spazio("0f2a48", 3, ((-5.2, 10.4, 1.7, "ffa23c", None),))
    yield
    lamppost((0.75, -0.9, -0.6), 0.25, 6.4)
    with posed((-0.55, 0.2, 1.5), (0, 16, 0), 0.95):
        saucer((0, 0, 0), color="ff7cc0", dome=None)
        with posed((-0.1, 0, 0.0), (0, -8, 0), 0.88):
            alien("goccia", "lime", "boh", (1.55, -1.2, 1.9, "aperta"), (-1.7, -1.2, 2.3, "aperta"), legs=None, eyes="storti", look=(0.4, -1, 0.5), pupil=0.25)
    for i, a in enumerate((20, 90, 160, 230)):
        star((-0.75 + math.cos(math.radians(a)) * 1.3, -0.9, 5.05 + math.sin(math.radians(a)) * 0.3), 0.24, "*ffe45a", (0, i * 20, 0))
    smoke((1.6, -1.2, 0.9), 0.8)
    rays((0.85, -1.6, 1.9), (10, 60, -40, 100), 0.5, 1.0, "*ffb04a")
    B((0.7, 0.1, 0.3), (1.9, -1.5, 3.2), "ff7cc0", (0, 40, 0))
    return shot(62, 2.75)


def card_4():
    """Gnozzildo del Volo Cancellato: quattro posti, prenotati con il corpo."""
    terminal(4, (("0600", "x"), ("0700", "x"), ("0800", "x")), seats=False)
    yield
    bench((0, 0.3, 0.2), 3, ("ff8a4a", "7a8aff"))
    with posed((1.75, -0.35, 1.95), (0, -86, 0), 0.92):
        alien("fagiolo", "lime", "oh", (0.9, -1.2, 1.6, "aperta"), (-1.35, -1.5, 1.5, "aperta"), legs=((-0.75, -0.5, -0.4), (0.55, -0.3, -0.3)), open_="dorme", pattern=belly("e8ffc0"))
    S((-2.35, 0.1, 1.55), (0.55, 0.5, 0.32), "f2f4ff")
    zzz((-1.6, -1.0, 3.9), 1.3)
    suitcase((0.6, -2.0, 0), (0, 0, -8), 0.75, "ff7cc0")
    pack_tube((-1.4, -2.0, 0.25), (0, 84, 0), 0.6, "ffe04a")
    return shot(62, 2.9)


def card_5():
    """Sgrafognac col Bagaglio a Mano: "ci sta sotto il sedile". Il sedile no."""
    gate("2", "c05a8a", 5, light="*ffd23a")
    yield
    with posed((0.1, 0.2, 2.35), (0, 9, -6), 1.0):
        B((4.3, 1.7, 3.2), (0, 0, 1.6), "ff8a4a", bevel=0.3)
        for x in (-1.2, 1.25):
            B((0.2, 1.8, 3.28), (x, 0, 1.6), "fff0c0", bevel=0.05)
        B((4.4, 1.8, 0.2), (0, 0, 1.7), "fff0c0", bevel=0.05)
        T([(-0.6, 0, 3.2, 0.14), (-0.45, 0, 3.65, 0.14), (0.45, 0, 3.65, 0.14), (0.6, 0, 3.2, 0.14)], "8a5ad0")
        S((0.1, -0.86, 2.45), (0.5, 0.05, 0.5), "4fe6d2")
        star((-0.35, -0.9, 0.9), 0.42, "ffe04a")
        S((1.75, -0.86, 0.9), (0.24, 0.05, 0.4), "ff7cc0")
        T([(-2.1, -0.4, 1.4, 0.15), (-2.6, -0.6, 1.0, 0.18), (-2.55, -0.6, 0.3, 0.14)], "a6f04a", squash=0.5)
    with posed((0, -0.5, 0), size=0.66):
        alien("goccia", "turchese", "denti", (1.6, -0.6, 3.5, "aperta"), (-1.6, -0.6, 3.5, "aperta"), legs="largo", look=(0.4, -1, 0.7), open_=0.65, pattern=belly())
    tears(((-1.5, -1.0, 1.6), (1.55, -1.0, 1.5), (1.8, -1.0, 2.0)))
    return shot(60, 2.9)


def card_6():
    """Tamino il Clandestino: bagaglio non accompagnato. Si accompagna da solo."""
    nastro(6)
    yield
    K((0, -0.6, 0.3), (5, 1.6, 0.5), "9a86e8", n=6)
    B((10, 2.6, 0.12), (0, -0.6, 0.84), "4a4098")
    with posed((0, -0.5, 0.95)):
        B((3.1, 1.5, 1.35), (0, 0, 0.68), "ff7a6a", bevel=0.16)
        for x in (-0.95, 0.95):
            B((0.14, 1.56, 1.4), (x, 0, 0.68), "fff0c0", bevel=0.03)
        star((0.3, -0.8, 0.5), 0.24, "ffe04a")
        S((-0.35, -0.76, 0.75), (0.26, 0.04, 0.26), "4fe6d2")
        B((3.1, 1.5, 0.75), (0, 0.55, 3.35), "ff7a6a", (-34, 0, 0), bevel=0.16)
        with posed((0, 0.15, 0.55), size=0.86):
            alien("palla", "turchese", "riso", (1.35, -1.15, 1.1, "presa"), (-1.35, -1.15, 1.1, "presa"), legs=None, look=(0.9, -1, 0.1), open_=0.6, horns="due", pattern=spots("menta"))
        T([(-1.5, -0.6, 1.3, 0.16), (-1.95, -0.9, 0.9, 0.17), (-1.9, -0.9, 0.35, 0.12)], "ffe04a", squash=0.5)
    return shot(64, 2.7)


def card_7():
    """Gnoccomino Venuto in Pace: i fiori davanti, il resto dietro."""
    citta(7, "2c1444")
    yield
    alien("grigio", "rosa", "riso", (1.45, -1.6, 2.0, "presa"), (-1.45, 0.5, 2.6, "presa"), look=(0.3, -1, 0), horns="due", open_=0.6)
    bouquet((1.35, -2.0, 2.9), 1.0)
    T([(-1.45, 0.45, 2.0, 0.1), (-1.75, 0.5, 4.4, 0.1)], "ffd9a0", 2)
    L([(0, -0.75), (0.45, -0.75), (0.5, -0.6), (0.5, 0.6), (0.45, 0.75), (0, 0.75)], (-1.8, 0.5, 4.65), RED, (0, 83, 0))
    return shot(66, 2.75)


def card_8():
    """Sgraccodorso Senza Patente: sulla cartina il sopra e il sotto erano uguali."""
    spazio("2c1040", 8, ((5.0, 10.6, 1.6, "ff8a5a", "*ffd23a"), (-6.0, -1.0, 2.6, "6a8aff", None)))
    yield
    with posed((0.35, 0.3, 5.0), (0, 188, 0), 1.05):
        rocket((0, 0, 0), fire=False, hole=None)
        flame((0, 0, 0.05), (0, 180, 0), 0.7)
    with posed((0.1, -0.6, 3.5), (0, 0, 8), 0.8):
        alien("bruco", "arancio", "boh", (1.35, -1.5, 1.5, "presa"), (-1.35, -1.5, 1.5, "presa"), legs="seduto", look=(0.1, -1, -0.8), horns="molla")
        with posed((0, -1.8, 1.3), (-15, 180, 0)):
            B((2.5, 0.05, 1.5), (0, 0, 0), "fff0c0")
            for x, z, c in ((-0.8, 0.3, "ff7cc0"), (0.1, -0.3, "4fe6d2"), (0.8, 0.35, "ffa23c")):
                S((x, -0.05, z), (0.22, 0.04, 0.22), c)
            for i in range(6):
                S((-0.6 + i * 0.25, -0.05, 0.1 - 0.2 * math.sin(i)), (0.05, 0.03, 0.05), RED)
    rush(((-1.9, -1.3, 2.6), (1.7, 2.4, 1.8), (1.8, 2.4, 3.4)))
    return shot(58, 3.4)


def card_9():
    """Patgnac Senza Patente: il volante era compreso nel prezzo. Il resto no."""
    cockpit(9, ((2.0, 7.2, 3.0, "ff5a6a", None),), dash=False)
    yield
    with posed((0, 0, 0.55)):
        alien("polpo", "turchese", "urlo", (1.45, -1.3, 4.5, "presa"), (-1.45, -1.3, 4.5, "presa"), legs=None, look=(0, -1, 0.4), pupil=0.24, pattern=spots("menta"))
    wheel_((0, -1.3, 5.45), (0, 14, 0), 1.45)
    T([(0, -0.9, 5.45, 0.12), (0.2, -0.9, 4.9, 0.1)], STEEL, 2)
    dashboard(-1.0, 1.15)
    tears(((-1.4, -1.2, 3.6), (1.45, -1.2, 3.7)))
    return shot(62, 3.1)


def card_10():
    """Tabiffo in Ritardo di 3 Anni Luce: ha preso il volo più lento. Però col guscio."""
    corsia(10, ((-5.0, 9.8, 1.7, "ff7cc0", "*ffd23a"),))
    yield
    with posed((0.2, 0.2, 0.3), (0, -6, 0), 1.0):
        beast([((1.3, -0.4, 1.0), (0.7, 0.65, 0.75)), ((1.45, -0.65, 2.0), (0.82, 0.75, 0.7))], [[(-2.4, 0.4, 0.2, 0.08), (-1.2, 0.2, 0.35, 0.42), (0.2, 0, 0.45, 0.6), (1.3, -0.3, 0.7, 0.6), (1.45, -0.5, 1.7, 0.5)], [(1.1, -0.6, 2.4, 0.16), (0.95, -0.7, 3.1, 0.15)], [(1.85, -0.6, 2.4, 0.16), (2.05, -0.7, 3.1, 0.15)]], "giallo",
              ((0.92, -0.95, 3.35, 0.4, 0.55), (2.08, -0.95, 3.35, 0.4, 0.55)), ("storta", 1.45, 1.75, 0.32, 0.1), (), lambda p, n: "fff0b0" if p.z < 0.35 else None, look=(0.3, -1, 0), iris="7a3af0", tilt=8)
        # il guscio, che è un razzo arrotolato coi cerotti
        S((-0.7, 0.2, 1.9), (1.45, 1.0, 1.4), "ff7a6a", coat=0.8)
        T([(-0.7 + math.cos(i * 0.42) * (1.2 - i * 0.034), -0.75 - 0.012 * i, 1.9 + math.sin(i * 0.42) * (1.15 - i * 0.034), 0.1) for i in range(33)], "ffd23a", 3, 10)
        tape((-1.3, -0.95, 2.6), 0.6)
        with posed((-1.95, 0.2, 1.7), (0, -96, 0), 0.8):
            L([(0, -0.1), (0.5, -0.1), (0.35, 0.35), (0, 0.35)], (0, 0, 0), STEEL)
        flame((-2.15, 0.1, 1.72), (0, -96, 0), 0.35)
    with posed((-0.6, 0.0, 3.2), (0, -6, 0), 0.52):
        alien("goccia", "azzurro", "muso", (1.1, -1.2, 1.9, "presa"), (-1.2, -1.2, 1.3, "aperta"), legs="seduto", look=(0.3, -1, -0.2), open_=0.4, tilt=10)
        clock((0.95, -1.5, 2.2), 0.55, 3, 0)
    return shot(62, 2.75)


def card_11():
    """Patzzignac il Sondatore: ha scoperto che la gallina guarda male."""
    prato(11, color="32143c", house=False)
    yield
    with posed((-0.95, 0.4, 0), (0, 4, 14)):
        alien("bruco", "viola", "oh", (1.7, -1.7, 2.0, "presa"), (-1.4, -1.0, 1.3, "aperta"), look=(0.8, -1, -0.2), open_=0.98, pupil=0.25, horns="una", pattern=hoops("lilla", 5))
    lens_((1.35, -1.9, 2.4), 1.25, (0, 0, 0), handle=(-0.5, -0.8), glass="*3a1f6a")
    with posed((1.38, -1.75, 0.85), (0, 0, -6), 1.0):
        S((0, 0, 1.55), (0.95, 0.12, 0.98), "f2f4ff")
        for q in (-1, 1):
            k.eye((q * 0.4, -0.16, 1.75), 0.36, (-0.5, -1, 0.1), k.skin("palpebra"), 0.55, tilt=-16 * q, iris="ff5a3a")
        L([(0.26, 0), (0.18, 0.12), (0, 0.4)], (0, -0.15, 1.2), "ffa23c", (90, 0, 0), seg=14)
        S((0, -0.18, 0.85), (0.14, 0.08, 0.2), RED)
    for x, y in ((1.2, -1.7), (1.6, -1.7)):
        T([(x, y, 0.95, 0.07), (x, y, 0.1, 0.07), (x - 0.05, y - 0.35, 0.06, 0.06)], "ffa23c", 2)
    for a in (-24, 0, 24):
        S((1.38 + math.sin(math.radians(a)) * 0.5, -1.6, 3.78 - abs(a) * 0.004), (0.2, 0.12, 0.32), RED, (0, a, 0))
    return shot(66, 2.65)


def card_12():
    """Plozziffo Senza Patente: un gettone, trenta secondi di pilota."""
    terminal(12, None)
    yield
    B((2.2, 1.6, 0.5), (0, -0.3, 0.25), "8f9aff", bevel=0.12)
    T([(math.cos(i * 1.2) * 0.3, -0.3 + math.sin(i * 1.2) * 0.3, 0.5 + i * 0.045, 0.06) for i in range(22)], STEEL, 2, 8)
    with posed((0, 0.1, 1.35), (0, -16, 0)):
        K((0, 0, 0.55), (1.75, 0.65, 0.55), "ff7a6a", n=2.6)
        S((-1.75, 0, 0.6), (0.4, 0.4, 0.4), "ffe04a")
        for z in (-0.2, 1.2):
            poly([(1.2, 0, 0.55), (2.1, 0, z), (2.2, 0, z * 0.7 + 0.2), (1.6, 0, 0.5)], "7a5af0", 0.12)
        star((-0.9, -0.68, 0.55), 0.27, "ffe04a")
        disk((0.9, -0.6, 0.6), 0.26, "*3f9ac8")
        with posed((0.1, 0.0, 0.35), size=0.88):
            alien("palla", "rosa", "riso", (1.7, -1.2, 3.1, "aperta"), (-1.5, -1.3, 1.5, "presa"), legs=((-0.8, -1.25, 0.1), (0.8, -1.25, 0.1)), look=(-0.4, -1, 0.1), pattern=belly(), horns="due")
    B((0.7, 0.5, 1.6), (2.0, -0.9, 0.8), "ffd23a", bevel=0.08)
    B((0.1, 0.06, 0.3), (2.0, -1.18, 1.25), "-1a1040")
    coin((2.0, -1.35, 1.75), 0.24)
    rays((2.0, -1.35, 1.75), (50, 90, 130), 0.35, 0.65, "*fff04a")
    return shot(60, 2.8)


def card_13():
    """Gnoldo Venuto in Pace: la bandiera bianca era l'unica cosa pulita."""
    spazio("142c4a", 13, ((5.0, 10.4, 1.6, "ffa23c", "*ff7cc0"),))
    moon("7a8ad8", 5, 13)
    yield
    with posed((1.35, 1.6, 1.3), (0, 156, 0), 0.8):
        saucer((0, 0, 0), color="ff7a6a", dome="7fd8ff")
    smoke((2.0, 1.4, 2.9), 0.75, seed=3)
    smoke((1.5, 1.6, 3.8), 0.55, seed=5)
    with posed((-0.5, -0.5, 0), (0, -5, 0)):
        alien("fungo", "lime", "boh", (1.55, -1.3, 1.9, "aperta"), (-1.5, -1.4, 2.1, "presa"), look=(0.2, -1, 0.3), pattern=spots("giallo", 1.3), legs="largo")
    T([(-1.8, -1.95, 1.2, 0.08), (-2.1, -1.95, 5.3, 0.07)], "ffd9a0", 2)
    # i mutandoni a cuori
    poly([(-2.05, -1.95, 5.2), (-0.35, -1.95, 5.35), (-0.25, -1.95, 4.0), (-0.95, -1.95, 3.95), (-1.15, -1.95, 4.5), (-1.4, -1.95, 3.9), (-2.0, -1.95, 3.85)], WHITE, 0.08)
    for x, z in ((-1.65, 4.75), (-0.75, 4.85), (-0.65, 4.25), (-1.7, 4.2)):
        heart((x, -2.05, z), 0.26, "ff5a7a")
    return shot(64, 2.8)


def card_14():
    """Bronfopone dell'Anello Sporco: ne mancano solo ottantamila chilometri."""
    anello(14, ring="b98aff")
    yield
    with posed((0.3, 0.2, 0), (0, 10, 22), 0.95):
        a = alien("pera", "lime", "denti", (-0.9, -2.0, 0.95, "presa"), (-1.5, -1.6, 1.5, "presa"), legs=((-0.95, -0.8, 0.14), (0.9, 0.3, 0.2)), look=(-0.6, -1, -0.9), open_=0.6, tilt=14, pattern=belly("e8ffc0"))
        T([(-0.95, -0.2, a.c.z + 0.55, 0.13), (0, -0.85, a.c.z + 0.75, 0.13), (0.95, -0.2, a.c.z + 0.55, 0.13)], "ff5a7a", squash=1.4)
    brush((-1.35, -2.0, 0.05), (0, 42, 8), 0.85, "ffa23c")
    S((-1.35, -1.7, 0.02), (1.15, 0.7, 0.05), "e8d8ff")
    foam(((-0.6, -2.1, 0.12, 0.26), (-0.25, -2.0, 0.1, 0.2), (-2.05, -1.9, 0.12, 0.28), (-1.3, -2.4, 0.08, 0.2), (-0.75, -2.5, 0.08, 0.14)))
    bucket((1.95, -1.2, 0), 1.0)
    bubbles(((1.6, -1.5, 2.0, 0.2), (2.2, -1.5, 2.6, 0.28), (1.8, -1.5, 3.3, 0.15), (-2.0, -1.5, 2.6, 0.22)))
    tears(((1.3, -1.2, 4.4), (-0.9, -1.2, 4.3)))
    return shot(62, 2.5)


def card_15():
    """Grugadorso il Clandestino: posto finestrino, lato fuori."""
    spazio("102a50", 15, ((-5.4, 1.4, 2.0, "ffa23c", "*ff7cc0"),))
    yield
    with posed((0.95, 0.5, -0.4), (0, 14, 0), 1.45):
        rocket((0, 0, 0), color="ff7a6a", fin="8f9aff")
    with posed((-0.75, -0.5, 1.6), (0, -24, 0), 0.86):
        alien("goccia", "lime", "gola", (1.7, -1.0, 2.6, "presa"), (1.45, -1.3, 1.1, "presa"), legs=((-1.5, 0.1, -0.7), (-0.6, 0.1, -1.0)), look=(-0.3, -1, 0.4), open_=1.0, pupil=0.22, pattern=belly("e8ffc0"))
    rush(((-2.4, -1.6, 5.4), (-2.6, -1.9, 0.9), (1.9, 2.6, 5.2), (2.0, 2.7, 0.4)))
    return shot(60, 2.7)


def card_16():
    """Trugadorso in Ritardo di 3 Anni Luce: la festa è finita. Da tre anni luce."""
    terminal(16, None, "5a3a90", False)
    yield
    cobweb((-2.6, -0.3, 5.9), 1.1)
    B((3.0, 1.4, 0.16), (1.15, 0.4, 1.35), "b98aff")
    for x in (0.0, 2.3):
        T([(x, 0.2, 1.3, 0.09), (x, 0.2, 0, 0.09)], "8a5ad0", 2)
    with posed((1.2, 0.2, 1.42), (0, 8, 0), 0.85):
        cake((0, 0, 0), 1.0, 3, False, True)
        for x in (-0.8, -0.2, 0.5, 0.9):
            T([(x, -1.0, 0.6, 0.14), (x + 0.05, -1.12, 0.1, 0.12), (x + 0.05, -1.05, -0.2, 0.05)], "ff9a5a", coat=0.8)
    cobweb((0.35, -0.7, 3.4), 0.6, (0, 0, 0))
    S((2.3, -0.8, 0.22), (0.5, 0.3, 0.2), "ff7cc0")
    T([(1.8, -0.8, 0.2, 0.03), (1.3, -0.9, 0.05, 0.03), (0.9, -0.9, 0.12, 0.03)], "*c8d0ff", 6, 6)
    T([(-3.2, 2, 6.2, 0.04), (-0.5, 1.8, 4.9, 0.04), (3.2, 2, 6.4, 0.04)], "f2f4ff", 8)
    for x, z, c in ((-1.6, 5.15, "ff5a7a"), (-0.6, 4.75, "4fe6d2"), (0.6, 4.85, "ffe04a"), (1.8, 5.35, "a6f04a")):
        poly([(x - 0.3, 1.75, z + 0.15), (x + 0.3, 1.75, z + 0.15), (x + 0.05, 1.75, z - 0.5)], c)
    with posed((-1.25, -0.6, 0), (0, 0, 10), 0.86):
        a = alien("pera", "menta", "boh", (1.2, -1.5, 1.95, "presa"), (-1.45, -1.2, 1.9, "presa"), look=(0.7, -1, 0.1), open_=0.9, pattern=belly("e8fff4", 1.0, 1.0, 0.85))
        L([(0, 0), (0.5, 0), (0, 1.25)], a.top(0.1, -0.1), "ff7cc0", (0, 10, 0))
        S(a.top(0.1, -0.1) + V((0.22, 0, 1.25)), 0.16, "*ffe04a")
        K((0.0, -1.85, 1.75), (0.7, 0.45, 0.55), "ff8a4a", n=6)
        B((0.2, 0.95, 1.16), (0, -1.85, 1.75), "ffe04a")
        for s in (-1, 1):
            hoop((s * 0.25, -1.9, 2.42), 0.2, 0.07, "ffe04a", (90, 0, 0))
    return shot(62, 2.75)


def card_17():
    """Patlalauro dell'Anello Sporco: il pianeta è lui. L'ultima doccia, nel Giurassico."""
    spazio("142a3a", 17, ((-5.0, 11.0, 1.4, "ffa23c", "*ff7cc0"),))
    yield
    tilt = (20, 12, 0)
    planet_face("arancio", "riso", 1.72, (0, 0, 2.85), hoops("corallo", 3.6, 0.3, 0.25), open_=0.6, tilt=tilt, ring="9a7a5a", inner=1.2, outer=1.68, right=(2.1, -1.2, 1.7, "aperta"), left=(-2.1, -1.3, 0.9, "aperta"))
    with posed((0, 0, 2.85), tilt):
        grime(2.45, 0.05, 8, 3, "5a3a2c")
        # lische, torsoli e calzini in orbita
        with posed((-1.2, -2.2, 0.35), (0, 10, 0), 0.75):
            T([(-0.6, 0, 0, 0.05), (0.5, 0, 0, 0.05)], "*f2f4ff", 2, 8)
            for i in range(4):
                T([(-0.35 + i * 0.2, 0, 0.24 - i * 0.03, 0.04), (-0.35 + i * 0.2, 0, -0.24 + i * 0.03, 0.04)], "*f2f4ff", 2, 6)
            S((-0.8, 0, 0), (0.28, 0.1, 0.24), "f2f4ff")
            S((-0.86, -0.1, 0.05), 0.06, "-1a1040")
        T([(1.05, -2.25, 0.75, 0.17), (1.1, -2.25, 0.3, 0.17), (1.45, -2.3, 0.15, 0.16)], "ff7cc0")
        T([(1.05, -2.25, 0.72, 0.185), (1.05, -2.25, 0.6, 0.185)], "f2f4ff", 2)
        banana((2.25, -0.95, 0.12), 0.75, (0, 0, 20), True)
    flies((0, -2.0, 4.9), ((-1.6, 0.2), (1.5, 0.35), (0.5, 0.75)))
    stink((-1.9, -1.0, 4.2), 1.0)
    stink((2.0, -1.0, 4.0), 1.0)
    return shot(60, 2.95)


def card_18():
    """Gnopone in Ritardo di 3 Anni Luce: tre orologi, tre fusi, zero puntualità."""
    gate("18", "3f9a8a", 18, light="*ff5a6a", x=1.6)
    yield
    with posed((0, -0.2, 0.1), (0, 16, 12), 0.92):
        a = alien("goccia", "corallo", "denti", (2.0, -1.0, 3.2, "aperta"), (-1.9, -0.6, 1.9, "presa"), legs="corsa", look=(0.7, -1, 0.1), pattern=belly(), more=((-1.75, -0.8, 3.3, "presa", 1.5),))
        # il toast in bocca
        K(a.front(0.1, a.mz - 0.12, 0.3), (0.55, 0.12, 0.42), "ffb84a", (14, 8, 0), n=4)
        K(a.front(0.1, a.mz - 0.12, 0.42), (0.42, 0.06, 0.31), "ff5a7a", (14, 8, 0), n=4)
    for x, z, c, h in ((2.25, 1.9, GOLD, 3), (1.8, 4.75, "7a8aff", 7), (-0.2, 5.75, "a6f04a", 11)):
        clock((x, -1.5, z), 0.55, h, 20 * h % 60, (0, 8, 0), c, bells=True)
        rays((x, -1.5, z), (35, 145) if x < 2 else (145, 215), 0.85, 1.1, "*fff04a", 0.045)
    suitcase((-1.75, -1.0, 0.65), (0, 24, 0), 0.72, "4fe6d2")
    T([(-1.9, -1.2, 0.9, 0.12), (-2.4, -1.2, 0.9, 0.13), (-2.65, -1.2, 0.55, 0.08)], "ffe04a", squash=0.5)
    rush(((-2.8, -1.9, 4.6), (-2.8, -2.1, 2.7), (-2.7, -1.6, 0.35)))
    return shot(58, 2.85)


def card_19():
    """Blaganocchio in Ritardo di 3 Anni Luce: la sveglia ha suonato. Per tre anni luce."""
    pista(19, tower=False, color="101c48")
    yield
    with posed((-0.2, 0, 0), (0, -5, 6), 0.95):
        a = alien("fagiolo", "viola", "muso", (1.6, -1.4, 1.75, "presa"), (-1.55, -1.1, 2.9, "presa"), look=(0.2, -1, 0), open_=0.28, tilt=6, suit=("7ab8ff", "f2f4ff"))
        for x, z in ((-0.45, 1.35), (0.55, 1.75), (0.5, 1.0), (-0.3, 2.0)):
            star(a.front(x, z, 0.06), 0.17, "ffe04a")
        nightcap(a.top(0, -0.1) + V((0, 0, -0.05)), 0.85, "ff7cc0")
        S(a.front(0.05, a.mz - 0.02, 0.05), (0.3, 0.12, 0.15), "e8f8ff")
        S(a.front(0.25, a.mz - 0.25, 0.05), (0.13, 0.1, 0.16), "e8f8ff")
    # lo spazzolino e la sveglia
    T([(-1.7, -1.35, 2.5, 0.07), (-1.65, -1.35, 4.1, 0.08)], "4fe6d2", 2)
    B((0.24, 0.2, 0.55), (-1.5, -1.35, 3.95), "f2f4ff")
    clock((1.55, -1.75, 2.4), 0.72, 12, 0, (0, 10, 0), "ff7a6a", bells=True)
    rays((1.6, -1.75, 2.5), (20, 60, 100, 340), 1.05, 1.4, "*fff04a")
    for s in (-1, 1):
        S((-0.2 + s * 0.45, -0.85, 0.35), (0.42, 0.4, 0.24), "ff9ad0")
        for q in (-1, 1):
            S((-0.2 + s * 0.45 + q * 0.17, -0.9, 0.7), (0.09, 0.08, 0.24), "ff9ad0", (0, q * 10, 0))
    return shot(62, 2.75)


def card_20():
    """Truldo il Sondatore: ha sondato il tostapane con la forchetta. Dati interessanti."""
    mensa(20)
    yield
    with posed((-0.5, 0.2, 0), (0, -6, 0)):
        alien("palla", "giallo", "urlo", (1.7, -1.8, 2.0, "presa"), (-1.8, -1.0, 3.4, "aperta"), legs="salto", look=(0.5, -1, 0), pupil=0.18, open_=1.0, tubes=[[(math.sin(a) * 1.1, 0, 2.2 + math.cos(a) * 1.35, 0.26), (math.sin(a) * 1.75, 0, 2.3 + math.cos(a) * 1.95, 0.03)] for a in (-0.95, -0.55, -0.18, 0.18, 0.55, 0.95)])
    B((2.0, 1.3, 1.0), (1.35, -1.2, 0.5), "b98aff", bevel=0.06)
    K((1.4, -1.25, 1.55), (0.75, 0.45, 0.55), STEEL, n=4)
    T([(0.95, -1.9, 2.45, 0.07), (1.25, -1.3, 2.05, 0.06)], "f2f4ff", 2)
    for x, z, r in ((1.35, 3.6, 18), (2.05, 3.1, -22)):
        K((x, -1.25, z), (0.36, 0.1, 0.38), "d09258", (0, r, 0), n=4)
    for x, z, s, r in ((0.55, 3.35, 0.5, -30), (2.05, 2.3, 0.45, 40), (-2.1, 1.6, 0.5, 20), (-1.9, 5.2, 0.5, -20), (0.9, 5.0, 0.5, 10)):
        bolt((x, -1.7, z), s, rot=(0, r, 0))
    return shot(64, 2.65)


def card_21():
    """Zumnegnac il Rapitore: pesca alla casetta. Con la villetta si rilascia."""
    prato(21, house=False, color="2a1450")
    yield
    asteroid((-1.3, 0.3, 4.0), 1.25, "9a86c8", 4)
    with posed((-1.35, -0.4, 4.6), (0, 6, 10), 0.72):
        alien("cono", "rosa", "riso", (1.7, -1.3, 1.6, "presa"), (1.0, -1.5, 1.1, "presa"), legs="seduto", eyes=1, look=(0.7, -1, -0.8), pattern=spots("viola"))
    T([(-0.35, -1.4, 5.5, 0.08), (0.9, -1.4, 6.6, 0.05), (1.75, -1.4, 6.7, 0.03)], "ffd9a0")
    T([(1.75, -1.4, 6.7, 0.025), (1.7, -1.2, 3.6, 0.025)], "*f2f4ff", 2, 6)
    T([(1.7, -1.2, 3.65, 0.05), (1.72, -1.2, 3.3, 0.06), (1.5, -1.2, 3.2, 0.05), (1.45, -1.2, 3.4, 0.02)], STEEL)
    house((1.35, -0.9, 0.85), 0.95, (0, -12, -10))
    for x, z in ((0.7, 0.55), (1.3, 0.3), (1.9, 0.5)):
        S((x, -0.9, z), 0.13, "a86a4a")
    rays((1.4, -0.9, 0.7), (215, 245, 295, 325), 0.7, 1.1, "*ffe9a0")
    return shot(60, 3.4)


def card_22():
    """Patrello Senza Patente: patente e libretto. Lui ha una banana."""
    corsia(22, ((-5.4, 10.6, 1.5, "ff7cc0", "*8ff0ff"),))
    saucer((2.0, 5, 6.6), (0, -8, 0), 1.0, "-6a8aff", "-f2f4ff")
    for x, c in ((1.5, "*ff3a5a"), (2.5, "*3f7aff")):
        S((x, 4.4, 8.1), 0.36, c)
    yield
    saucer((-0.3, 0, 1.15), size=1.0, color="ffa23c", dome=None)
    with posed((-0.45, 0, 1.05), size=0.95):
        alien("fagiolo", "viola", "boh", (1.5, -1.5, 2.6, "presa"), (-1.5, -1.3, 1.6, "aperta"), legs=None, look=(0.8, -1, 0.7), pattern=spots("rosa"), tilt=-14)
    banana((1.0, -1.75, 3.95), 0.85, (0, -30, 0))
    tears(((-1.3, -1.1, 4.4), (-1.55, -1.1, 3.7)), 1.1)
    for a in (55, 75, 95):
        q = math.radians(a)
        T([(1.6 + math.cos(q) * 0.5, 3, 6.6 + math.sin(q) * 2.6, 0.04), (1.6 + math.cos(q) * 1.2, 3, 6.6 + math.sin(q) * 3.2, 0.06)], "*8fb0ff", 2)
    return shot(60, 3.0)


def card_23():
    """Riccopone del Gate Sbagliato: la passerella era un'opinione."""
    spazio("10284a", 23, ((-5.5, 0.5, 2.0, "ff7cc0", "*8ff0ff"),))
    yield
    door((-0.95, 1.0, 2.0), (0, 0, 0), 1.0, "23", "ffa23c", 2.0, 3.0, 100)
    B((3.0, 1.6, 0.22), (-0.95, 0.9, 1.9), "8a5ad0")
    with posed((0.75, -0.6, 0.55), (0, 22, 0), 0.8):
        alien("fagiolo", "giallo", "gola", (1.6, -1.0, 3.4, "aperta"), (-1.5, -1.0, 3.5, "aperta"), legs="fluttua", look=(-0.1, -1, -0.8), pupil=0.24, open_=1.0, pattern=belly("fff8c0"))
    suitcase((-0.85, -1.2, 0.0), (0, -30, 0), 0.65, "4fe6d2")
    for x, z in ((2.15, 1.5), (-0.4, 1.4)):
        T([(x, -0.6, z, 0.045), (x - 0.15, -0.6, z + 1.0, 0.03)], "*b8c8ff", 2, 6)
    return shot(60, 3.0)


def card_24():
    """Ploccoffo Venuto in Pace: anche quelli dietro. Soprattutto quelli dietro."""
    prato(24, color="1a1452", house=False)
    yield
    for x, y, c, kind in ((-1.7, 1.5, "corallo", "goccia"), (1.75, 1.6, "viola", "grigio"), (0.0, 2.6, "arancio", "cono")):
        with posed((x, y, 1.25 if x else 2.3), size=0.8):
            alien(kind, c, "denti", (1.4, -1.0, 3.0, "presa"), (-1.4, -1.0, 1.6, "presa"), open_=0.45, tilt=20, look=(0, -1, 0), iris="ff3a4a")
            plunger((1.4, -1.35, 4.3), (180, 0, 0), 0.8, long_=1.9) if x < 0 else brush((1.4, -1.35, 4.4), (180, 0, 0), 0.8)
    with posed((0, -1.0, 0), size=0.72):
        alien("palla", "turchese", "riso", (1.65, -1.4, 3.1, "aperta"), (-1.65, -1.4, 2.2, "presa"), look=(0, -1, 0), pattern=belly(), horns="due", open_=0.95)
    balloon((-1.75, -2.0, 2.75), (-1.2, -2.05, 1.6), "ff7cc0", 0.72)
    heart((-1.75, -2.4, 2.8), 0.42, "f2f4ff")
    return shot(64, 2.9)


def card_25():
    """Gnozzitto dell'Anello Sporco: l'hula hoop schizza. Il pubblico in prima fila lo sa."""
    citta(25, "1a2048", "4a4098")
    yield
    alien("fagiolo", "azzurro", "riso", (1.45, -0.8, 4.4, "aperta"), (-1.45, -0.8, 4.3, "aperta"), legs="largo", look=(0.2, -1, 0.1), pattern=belly("d8e4ff"), open_=0.55, horns="lunghe")
    with posed((0.05, 0, 1.75), (12, 12, 0)):
        ringplane((0, 0, 0), 1.35, 2.3, "ffd23a", h=0.07)
        ringplane((0, 0, 0.02), 1.7, 1.85, "ff7cc0", h=0.09)
        grime(1.95, 0.08, 9, 5, "7a4a34")
    for x, z, r, q in ((-2.4, 2.4, 0.2, 40), (-2.15, 3.3, 0.14, 60), (2.35, 2.5, 0.18, -50), (2.2, 3.4, 0.13, -65), (-2.5, 1.0, 0.16, 20), (2.4, 0.9, 0.17, -20), (1.6, 0.6, 0.12, 0)):
        S((x, -1.6, z), (r, r * 0.7, r * 1.5), "a06a48", (0, q, 0), coat=0.7)
    for s in (-1, 1):
        for q in (0, 1):
            T([(s * (1.9 + q * 0.22), -1.9, 1.2 - q * 0.2, 0.02), (s * (2.25 + q * 0.2), -1.8, 1.5 - q * 0.1, 0.05), (s * (2.4 + q * 0.2), -1.5, 1.9, 0.02)], "*b8c8ff", 6, 6)
    return shot(60, 2.85)


def card_26():
    """Tambazilla il Rapitore: la gallina l'ha già seminato due volte."""
    prato(26, color="123248")
    yield
    with posed((-0.5, 0, 0), (0, 9, 12)):
        alien("fagiolo", "turchese", "urlo", (1.6, -1.4, 3.6, "presa"), (-1.6, -1.1, 2.2, "aperta"), legs="corsa", look=(0.7, -1, -0.5), horns="una", pattern=belly())
    T([(1.55, -1.75, 2.7, 0.09), (1.2, -1.6, 5.0, 0.08)], "ffd9a0", 2)
    hoop((1.05, -1.6, 5.55), 0.6, 0.08, "ffd23a", (75, 10, 0))
    for i in range(5):
        a = i * math.pi / 4
        T([(1.05 + math.cos(a) * 0.6, -1.6, 5.55 + math.sin(a) * 0.15, 0.03), (0.6 + math.cos(a) * 0.3, -1.5, 6.0, 0.03), (0.2, -1.4, 5.9, 0.03)], "*c8d0ff", 4, 6)
    chicken((1.65, -1.9, 0.1), 0.85, (0, 12, 24), look=(-0.6, -1, 0.5))
    rush(((-2.7, -1.9, 2.9), (-2.8, -1.8, 1.8)))
    return shot(62, 3.0)


def card_27():
    """Gnozzignac il Sondatore: il buco nero, finora, ha risposto solo "gnam"."""
    spazio("120f38", 27, ((-5.6, 10.8, 1.3, "ffa23c", None),))
    for i, (r, c) in enumerate(((2.35, "*ff8a3a"), (2.05, "*ff5aa0"), (1.75, "*b05aff"), (1.45, "*5a6aff"))):
        for a0 in (0.4, 3.5):
            T([(1.75 + math.cos(a0 + q * 0.32 + i * 0.5) * (r - q * 0.03), 2.4, 3.1 + math.sin(a0 + q * 0.32 + i * 0.5) * (r - q * 0.03), 0.09 * math.sin((q + 0.6) / 8.6 * math.pi)) for q in range(9)], c, 4, 8)
    disk((1.75, 2.5, 3.1), 1.3, "*060312", (90, 0, 0), 0.05)
    yield
    with posed((-1.05, 0, 0.1), (0, 9, 0), 0.95):
        alien("grigio", "lime", "gola", None, (-1.5, -1.1, 1.0, "aperta"), legs="fluttua", look=(0.9, -1, 0.1), eyes="storti", horns="due")
    # il braccio, che ormai è uno spaghetto
    T([(-0.6, -0.2, 1.9, 0.24), (0.2, -0.6, 1.6, 0.19), (0.75, -0.6, 2.3, 0.15), (0.45, -0.5, 3.1, 0.12), (1.15, -0.3, 3.5, 0.09), (1.3, 0, 2.95, 0.07), (1.75, 1.0, 3.1, 0.03)], "a6f04a")
    for x, z, s in ((0.5, 4.6, 0.3), (2.3, 1.4, 0.25), (1.0, 1.1, 0.2)):
        asteroid((x, 0.5, z), s, seed=int(x * 9))
    return shot(64, 2.75)


def card_28():
    """Sgraccopone col Bagaglio a Mano: il bagaglio ce l'ha addosso. Tutto."""
    cabina(28, "3a6ab0", ("-ff8a4a", "-a6f04a"))
    yield
    b = [(1.55, "ff7cc0"), (1.5, "ffd23a"), (1.4, "4fe6d2")]
    with posed((0, 0, 0)):
        a = alien("palla", "corallo", "boh", (2.25, -0.9, 2.1, "aperta"), (-2.25, -0.9, 2.1, "aperta"), look=(0.2, -1, 0.2), lift=0.75, open_=0.7)
        for i, (r, c) in enumerate(b):
            z = 0.75 + i * 0.32
            T([(math.cos(q * math.tau / 20) * r * 1.02, math.sin(q * math.tau / 20) * r * 0.92, z, 0.24) for q in range(21)], c, 3, 12, coat=0)
        for s in (-1, 1):
            for q in range(3):
                T([(s * (1.45 + q * 0.2), -0.35 - q * 0.14, 1.75 + q * 0.06, 0.3), (s * (1.58 + q * 0.2), -0.45 - q * 0.14, 1.8 + q * 0.06, 0.3)], ("ff7cc0", "ffd23a", "7a8aff")[q], 2, coat=0)
        z = a.top(0, -0.25).z
        for i, (c, r) in enumerate((("8a5ad0", 1.35), ("ff8a4a", 1.12), ("4fe6d2", 0.95))):
            L([(0, 0), (r, 0), (r, 0.12), (r * 0.6, 0.12), (r * 0.52, 0.55), (0, 0.6)], (0.06 * i, 0, z + i * 0.5), c, (0, 5 - 6 * i, 0))
        for i, (h, c) in enumerate(((1.55, "a6f04a"), (1.35, "b98aff"))):
            T([(x, a.front(x, h + 0.35).y - 0.04, h + 0.35 + 0.25 * x * x * 0.2, 0.16) for x in (-1.1, -0.55, 0, 0.55, 1.1)], c, 5, coat=0)
    T([(0.35, -1.55, 1.75, 0.2), (0.45, -1.7, 1.1, 0.24), (0.4, -1.65, 0.6, 0.2)], "a6f04a", squash=0.5, coat=0)
    return shot(60, 2.75)


def card_29():
    """Trunemino il Rapitore: ha premuto il tasto stando dalla parte sbagliata."""
    prato(29, color="2c1238")
    saucer((0, 1.8, 6.4), size=1.15)
    beam((0, 1.9, 5.8), (0, 1.9, 0.05), 0.6, 2.0, "*6a2f7a", "*ff9ae8")
    yield
    with posed((0.1, 0, 5.0), (0, 168, 0), 0.92):
        alien("goccia", "giallo", "urlo", (1.7, -1.4, 3.4, "aperta"), (-1.7, -1.3, 1.5, "presa"), legs="salto", eyes="storti", pattern=hoops("arancio"))
        B((0.45, 0.25, 0.85), (-1.75, -1.65, 1.75), "f2f4ff")
        S((-1.75, -1.82, 1.95), 0.15, "*ff3a5a")
    rays((0.1, 0, 0.6), (200, 340), 1.1, 1.6, "*ff9ae8")
    return shot(62, 3.1)


def card_30():
    """Gnoforello dell'Anello Sporco: l'ha preso per un salvagente. Galleggia per lo sporco."""
    spazio("0f2c48", 30, ((-4.8, 9.6, 2.0, "ff8a4a", "*ffd23a"),))
    B((60, 16, 0.4), (0, 1, 0.35), "-2f7ad0")
    rng = random.Random(3)
    for i in range(12):
        x, y = rng.uniform(-5, 5), rng.uniform(-4, 6)
        T([(x - 0.5, y, 0.58, 0.02), (x, y, 0.62, 0.05), (x + 0.5, y, 0.58, 0.02)], "*6ab8ff", 5, 6)
    yield
    with posed((0, 0, 0.1), (0, -8, 0)):
        alien("palla", "corallo", "boh", (2.05, -1.2, 1.6, "aperta"), (-2.05, -1.2, 1.6, "aperta"), legs=None, look=(0.6, -1, -0.5), open_=0.75, eyes=3, horns="una", lift=0)
        T([(math.cos(i * math.tau / 24) * 1.95, math.sin(i * math.tau / 24) * 1.65, 0.75, 0.42) for i in range(25)], "b98aff", 3, 16)
        for a in (-150, -115, -80, -45, -15):
            q = math.radians(a)
            S((math.cos(q) * 2.12, math.sin(q) * 1.9, 0.92), (0.36, 0.26, 0.2), "8a5a3c", (0, 0, a), coat=0.7)
            T([(math.cos(q) * 2.25, math.sin(q) * 2.05, 0.9, 0.12), (math.cos(q) * 2.3, math.sin(q) * 2.1, 0.55, 0.1)], "8a5a3c", 4, coat=0.7)
    S((0, -0.4, 0.53), (3.1, 2.4, 0.06), "-6a5a7a")
    duck((1.75, -2.3, 0.5), 0.75, (0, 0, 10))
    banana((-1.85, -2.3, 0.6), 0.7, (0, 15, 10), False)
    flies((0, -1.6, 3.9), ((-1.7, 0.1), (1.6, 0.3), (0.7, 0.8)))
    return shot(64, 2.4)


def card_31():
    """Tabimino Senza Patente: agli autoscontri non chiedono niente."""
    sky("30103c", 31, 24, 3)
    ground("7a3a9a")
    for i in range(9):
        S((-5 + i * 1.25, 6, 7.3 + 0.5 * math.sin(i * 1.4)), 0.2, ("*ffd23a", "*ff5a9a", "*6af0d0")[i % 3])
    B((14, 0.5, 0.8), (0, 5, 0.4), "-ff5a8a", bevel=0.2)
    yield
    for x, r, c, body, kind in ((1.15, 12, "ffe04a", "corallo", "goccia"), (-1.15, -10, "4fe6d2", "azzurro", "grigio")):
        with posed((x, -0.2 if x < 0 else 0.5, 0.45), (0, r, 0), 0.8):
            K((0, 0, 0.35), (1.7, 1.3, 0.55), c, n=3)
            T([(math.cos(i * math.tau / 24) * 1.75, math.sin(i * math.tau / 24) * 1.4, 0.15, 0.22) for i in range(25)], "5a5ac0", 3, 12)
            T([(0.9, 0.9, 0.6, 0.06), (0.9, 0.9, 6.0, 0.05)], STEEL, 2, 8)
            with posed((0, 0, 0.25), size=0.95):
                if x < 0:
                    alien(kind, body, "gola", (1.5, -1.3, 2.7, "aperta"), (-1.6, -1.3, 2.9, "aperta"), legs=None, look=(0.6, -1, 0), horns="due")
                else:
                    alien(kind, body, "oh", (1.5, -1.2, 2.4, "aperta"), None, legs=None, look=(-0.7, -1, 0), eyes="storti")
    rays((0.05, -1.7, 1.2), (30, 75, 120, 160, -20, 200), 0.35, 0.95, "*fff04a", 0.08)
    for x, z in ((-0.35, 6.0), (2.55, 6.1)):
        bolt((x, 0, z), 0.4)
    return shot(60, 2.9)


def card_32():
    """Blanedorso del Volo Cancellato: il razzo c'è. Ha le ganasce."""
    pista(32, ship=False, color="30143a")
    yield
    rocket((1.05, 0.7, 0.55), (0, 4, 0), 1.35, "ff7a6a", "7a5af0", False)
    with posed((1.05, -0.75, 0.35)):
        K((0, 0, 0.35), (1.0, 0.3, 0.42), "ffe04a", n=4)
        T([(-0.95, 0, 0.7, 0.13), (-1.0, 0, 1.6, 0.13), (-0.4, 0, 2.0, 0.13)], "ffe04a")
        T([(0.95, 0, 0.7, 0.13), (1.0, 0, 1.6, 0.13), (0.4, 0, 2.0, 0.13)], "ffe04a")
        disk((0, -0.3, 0.38), 0.3, RED, (90, 0, 0))
        B((0.42, 0.1, 0.1), (0, -0.4, 0.38), "f2f4ff")
    with posed((-1.1, -0.6, 0), (0, -7, 14), 0.88):
        alien("grigio", "arancio", "urlo", (1.45, -1.2, 3.1, "presa"), (-1.5, -1.0, 2.9, "presa"), legs="calcio", look=(0.7, -1, 0.1), open_=0.6, tilt=20, horns="due")
    rays((0.25, -1.9, 0.75), (100, 140, 180, 60), 0.25, 0.6, "*ffb04a")
    for x, z in ((-2.1, 5.0), (-0.4, 5.3)):
        smoke((x, -0.3, z), 0.38, "ff8a9a", seed=4)
    return shot(60, 2.9)


def card_33():
    """Patneffo il Sondatore: c'è vita, nel minestrone. Ora c'è lui."""
    mensa(33, "3a2f98")
    yield
    B((9, 3.2, 0.3), (0, -0.4, 0.55), "-d09258")
    L([(0, 0), (1.0, 0), (1.9, 0.7), (2.35, 1.6), (2.2, 1.6), (0, 1.35)], (0, -0.3, 0.7), "ff7a6a", coat=0.8)
    L([(0, 0), (2.18, 0), (2.18, 0.04), (0, 0.06)], (0, -0.3, 2.1), "7fd04a")
    with posed((-0.35, -0.2, 1.4), size=0.85):
        a = alien("fagiolo", "arancio", "riso", None, (-1.6, -1.2, 3.2, "aperta"), legs=None, look=(0.5, -1, -0.3), pattern=spots("giallo"))
        for q in (-1, 1):
            hoop(a.front(q * 0.42 - 0.05, a.c.z, 0.32), 0.45, 0.08, "4fe6d2", (90, 0, 0))
    T([(1.35, -0.8, 2.1, 0.16), (1.35, -0.8, 4.3, 0.16), (1.2, -1.0, 4.6, 0.17), (0.85, -1.3, 4.6, 0.2)], STEEL)
    disk((0.8, -1.5, 4.6), 0.2, "*3f9ac8", (90, 0, 24))
    for x, y, r, c in ((0.6, -1.7, 0.22, "ff8a3a"), (-1.3, -1.5, 0.2, "4fd07a"), (1.75, -0.6, 0.18, "ff8a3a"), (-0.1, -2.0, 0.15, "4fd07a"), (0.9, -2.0, 0.14, "ffe04a")):
        S((x, y, 2.18), (r, r, r * 0.6), c)
    T([(-1.6, -0.4, 2.0, 0.12), (-2.45, -0.6, 3.4, 0.1)], STEEL, 2)
    return shot(66, 2.75)


def card_34():
    """Bronnerello il Rapitore: poteva bussare. C'era occupato."""
    citta(34)
    yield
    with posed((-1.25, 0.2, 0), (0, 0, 14), 0.92):
        alien("grigio", "viola", "riso", (1.7, -1.6, 2.3, "presa"), (-1.5, -1.2, 1.2, "aperta"), look=(0.8, -1, 0.4), horns="lunghe", open_=0.6)
    K((0.45, -1.7, 2.35), (0.45, 0.18, 0.17), "ff8a4a", (0, -25, 0))
    L([(0.1, 0), (0.3, 0.3), (0, 0.3)], (0.85, -1.7, 2.55), "ffe04a", (0, 65, 0))
    T([(1.15, -1.7, 2.75, 0.05), (1.4, -1.6, 3.0, 0.08), (1.35, -1.6, 3.3, 0.08), (1.6, -1.5, 3.5, 0.03)], "*8ff0ff")
    with posed((0.95, -0.6, 3.45), (0, 10, 0), 0.58):
        tub((0, 0, 0))
        with posed((0, 0, 0.6), size=1.0):
            alien("palla", "corallo", "urlo", (1.6, -1.2, 3.2, "aperta"), (-1.6, -1.2, 3.2, "aperta"), legs=None, look=(-0.4, -1, -0.5))
            L([(1.0, 0), (1.15, 0.05), (0.9, 0.55), (0, 0.8)], (0, 0, 2.55), "4fe6d2")
    tears(((1.9, -1.6, 2.6), (2.2, -1.5, 2.9)))
    return shot(60, 3.1)


def card_35():
    """Tafobrax Senza Patente: ci stava. Prima."""
    spazio("102c50", 35, ((0.5, 11.2, 1.3, "ffa23c", "*ff7cc0"),))
    yield
    asteroid((-2.35, -0.3, 1.9), 1.45, "9a86c8", 7)
    asteroid((2.35, -0.3, 1.6), 1.5, "a87ab0", 9)
    with posed((0, 0.1, 1.5), (0, 0, 0), (0.62, 1, 1.35)):
        saucer((0, 0, 0), color="4fe6d2", dome=None)
    with posed((0, 0, 1.45), size=0.95):
        alien("cono", "giallo", "muso", (1.6, -1.2, 2.9, "aperta"), (-1.6, -1.2, 2.9, "aperta"), legs=None, look=(0, -1, 0.3), pattern=hoops("arancio", 5))
    tape((0.3, -1.75, 1.35), 0.7)
    for i, (x, z) in enumerate(((-0.6, 0.0), (0.4, -0.3), (0.9, 0.25))):
        S((x, -1.2, z), 0.12, STEEL)
    return shot(62, 2.9)


def card_36():
    """Mormbatto Venuto in Pace: la colomba ha chiesto la residenza."""
    pista(36, tower=False, color="102e48")
    yield
    a = alien("cubo", "arancio", "riso", (1.75, -1.3, 1.7, "aperta"), (-1.75, -1.3, 1.7, "aperta"), look=(0.2, -1, 1.0), eyes=3, legs="piedi", pattern=belly("ffe9b0", 0.95, 0.85, 0.7))
    p = a.top(0, 0)
    rng = random.Random(3)
    for i in range(16):
        q = i * math.tau / 16
        T([(math.cos(q) * 0.95, math.sin(q) * 0.75, p.z + 0.1, 0.09), (math.cos(q + 0.9) * 1.1, math.sin(q + 0.9) * 0.9, p.z + 0.42 + rng.uniform(-0.1, 0.1), 0.05)], "c88a4a", 2, 6)
    with posed((0.1, 0, p.z + 0.25)):
        S((0, 0, 0.45), (0.8, 0.5, 0.5), "f2f4ff")
        S((-0.62, -0.05, 1.0), (0.36, 0.34, 0.36), "f2f4ff")
        T([(0.5, 0, 0.5, 0.3), (1.05, 0, 0.85, 0.24), (1.4, 0, 1.1, 0.05)], "f2f4ff", squash=0.5)
        S((0.12, -0.42, 0.55), (0.5, 0.14, 0.28), "c8d0ff", (0, -14, 0))
        L([(0.11, 0), (0, 0.28)], (-0.92, -0.08, 0.98), "ffa23c", (0, -90, 0), seg=12)
        S((-0.7, -0.36, 1.1), 0.065, "-1a1040")
        T([(-1.3, -0.15, 0.85, 0.03), (-1.0, -0.2, 1.0, 0.035), (-1.45, -0.2, 1.3, 0.02)], "4fd07a", 4, 6)
        for x, z, r in ((-1.25, 1.12, 40), (-1.42, 1.0, -30), (-1.3, 0.82, 20)):
            S((x, -0.22, z), (0.15, 0.04, 0.08), "4fd07a", (0, r, 0))
    for x in (-0.5, 0.75):
        S((x, -0.75, p.z + 0.42), (0.2, 0.18, 0.26), "8ff0ff")
    B((0.7, 0.05, 0.9), (1.75, -1.75, 2.1), "f2f4ff", (0, 12, 0))
    house((1.73, -1.8, 1.95), 0.24, (0, 12, 0))
    return shot(62, 2.95)


def card_37():
    """Ribidorso Venuto in Pace: abbraccia tutti. Ha cominciato male."""
    spazio("3c1a24", 37, ((-4.8, 10.6, 1.8, "ffd23a", None),))
    moon("ff7a7a", 4, 37)
    yield
    cactus((0.85, 0.2, 0), 1.12, "3fb87a")
    with posed((-0.55, -0.2, 0), (0, 9, 22)):
        alien("palla", "viola", "riso", (1.75, -1.0, 2.6, "aperta"), (1.0, -1.75, 1.2, "aperta"), look=(-0.4, -1, 0.4), pattern=spots("lilla"), open_=0.75, tilt=-20, legs="piedi")
    tears(((-1.5, -1.9, 1.6), (-1.75, -1.7, 1.0)), 1.1)
    for x, z, s in ((-1.7, 4.4, 0.5), (-0.6, 5.0, 0.34), (2.3, 4.7, 0.4)):
        heart((x, -0.8, z), s, "*ff4a7a")
    for x, z, r in ((1.95, 3.1, 60), (1.7, 1.5, 100), (0.6, 0.9, 150)):
        rays((x, -1.6, z), (r - 90, r - 50, r - 130), 0.25, 0.5, "*ffe04a", 0.035)
    return shot(66, 2.6)


def card_38():
    """Zumbidorso il Rapitore: ha preso casa. Quella del vicino."""
    prato(38, house=False, color="14384a")
    yield
    with posed((-0.35, 0, 0), (0, -7, -8)):
        alien("palla", "arancio", "riso", (1.5, -1.4, 3.8, "presa"), (-1.8, -1.2, 1.7, "aperta"), legs="corsa", look=(-0.6, -1, 0.1), eyes=3, pattern=spots("corallo"))
    plunger((0.98, -1.25, 5.0), (0, 198, 0), 1.0, long_=1.7)
    with posed((0.95, -0.9, 4.95), (0, 12, 8), 0.95):
        house((0, 0, 0))
        T([(0.65, 0.2, 2.6, 0.06), (0.8, 0.2, 2.95, 0.13), (0.6, 0.2, 3.3, 0.05)], "*8a86d0")
    rush(((1.7, 2.7, 2.6), (1.9, 2.9, 1.6)))
    return shot(58, 3.3)


def card_39():
    """Cicgaldo del Gate Sbagliato: ha seguito le frecce. Tutte."""
    pista(39, tower=False, color="32123c")
    yield
    signpost((1.15, 0.5, 0), ((5.6, 20, "*ffd23a"), (4.75, 195, "*ff7cc0"), (3.9, -35, "*6af0c0"), (3.05, 160, "*ffa23c"), (2.1, -8, "*8ab0ff")), 6.1)
    with posed((-0.85, -0.6, 0), (0, -4, 8), 0.92):
        alien("palla", "turchese", "boh", (1.4, -1.35, 1.0, "aperta"), (-1.75, -1.2, 2.4, "punta"), look=(0.5, -1, 0.7), eyes=5, pattern=spots("menta"), open_=1.0)
    suitcase((1.25, -1.9, 0), (0, 0, -10), 0.72, "ff7a6a")
    return shot(60, 2.9)


def card_40():
    """Sgrazzinocchio del Gate Sbagliato: la brochure diceva "spiagge bianche"."""
    spazio("123a52", 40, ((-5.0, 10.8, 1.6, "b98aff", "*8ff0ff"),))
    moon("a8d8ff", 3, 40)
    for x, h in ((-3.4, 3.4), (3.6, 4.4), (-4.8, 5.0), (5.0, 3.0)):
        L([(1.2, 0), (0.7, h * 0.6), (0, h)], (x, 5, 0), "-a8e8ff", seg=6)
    yield
    a = alien("goccia", "corallo", "muso", (1.2, -1.55, 2.35, "presa"), (-1.2, -1.55, 2.35, "presa"), look=(0.1, -1, 0.1), open_=0.55, tilt=-14, legs="punte", iris="4f9aff")
    T([(math.cos(i * math.tau / 24) * 1.5, math.sin(i * math.tau / 24) * 1.25, 1.35, 0.34) for i in range(25)], "ffe04a", 3, 14)
    with posed((0, -0.05, 1.35), (0, 6, 0)):
        S((1.75, -0.5, 0.35), (0.36, 0.32, 0.34), "ffe04a")
        S((2.05, -0.62, 0.3), (0.2, 0.16, 0.08), "ff8a3a")
        S((1.85, -0.8, 0.45), 0.06, "-1a1040")
    shades(a.front(0, a.c.z + 0.75, 0.05), 0.85, (-22, 0, 0))
    L([(0, 0), (1.5, -0.12), (1.5, 0.0), (0.75, 0.14), (0.62, 0.62), (0, 0.72)], a.top(0.05, -0.5), "ffe9a0", (0, 8, 0), coat=0)
    for x, h in ((-0.75, 0.4), (-0.35, 0.55), (0.35, 0.5), (0.8, 0.38)):
        L([(0, -h), (0.09, 0), (0, 0.03)], (x * 1.6, -0.75, a.top(0, 0).z - 0.45), "*c8f4ff", seg=8)
    rng = random.Random(4)
    for _ in range(22):
        S((rng.uniform(-2.8, 2.8), rng.uniform(-2, 1), rng.uniform(0.3, 6)), rng.uniform(0.04, 0.09), "*e8f8ff")
    for s in (-1, 1):
        for q in range(2):
            z = 1.0 + q * 0.35
            T([(s * (1.95 + q * 0.12), -1, z + 1.5, 0.03), (s * (2.1 + q * 0.12), -1, z + 1.7, 0.045), (s * (1.95 + q * 0.12), -1, z + 1.9, 0.045), (s * (2.1 + q * 0.12), -1, z + 2.1, 0.03)], "*8ff0ff", 4, 6)
    return shot(68, 2.6)


def card_41():
    """Fronebrax il Sondatore: ha trivellato la luna. Era stagionata."""
    spazio("14204e", 41, ((4.8, 10.6, 1.5, "b98aff", "*4fe6d2"),))
    S((0, 6, -30.0), (46, 24, 30), vivid("ffc23a", 0, 0.6))
    rng = random.Random(41)
    for i in range(9):
        disk((rng.uniform(-3.2, 3.2), rng.uniform(-3.2, 4.5), 0.0), rng.uniform(0.25, 0.6), ".5a3420", (0, 0, 0), 0.03)
    yield
    with posed((-0.2, 0.1, 0.1), (0, 5, 0)):
        robot("scatola", "azzurro", "denti", (1.05, -1.5, 2.55, "presa"), (0.15, -1.5, 2.55, "presa"), legs="largo", screen="1c1c5c", look=(0.3, -1, -0.5), trim="ffe04a")
    T([(-0.1, -1.7, 2.5, 0.1), (1.5, -1.7, 2.5, 0.1)], "ff5a6a", 2)
    K((0.7, -1.7, 1.75), (0.28, 0.24, 0.7), "ff8a4a", n=4)
    L([(0, 0), (0.16, 0.6), (0.16, 1.1), (0, 1.1)], (0.7, -1.7, 0.0), STEEL)
    for x, z, r, s in ((-0.4, 0.6, 20, 0.4), (1.9, 0.9, -30, 0.45), (2.3, 2.4, 40, 0.3), (-1.9, 1.0, 10, 0.35), (1.5, 0.35, 0, 0.3)):
        with posed((x, -2.0, z), (0, r, 0), s):
            poly([(-1, 0, -0.5), (1, 0, -0.5), (1, 0, 0.3)], "ffd24a", 0.7)
            for q, h in ((0.2, -0.3), (0.7, -0.1)):
                S((q, -0.36, h), (0.14, 0.05, 0.14), "b07a2a")
    rays((0.7, -1.9, 0.25), (20, 160, 45, 135), 0.4, 0.9)
    for s in (-1, 1):
        T([(0.7 + s * 0.6, -1.9, 1.5, 0.03), (0.7 + s * 0.75, -1.9, 1.75, 0.05), (0.7 + s * 0.6, -1.9, 2.0, 0.03)], "*ffffff", 5, 6)
    return shot(70, 2.45)


def card_42():
    """Buzzidorso il Clandestino: mimetismo perfetto. Lo annaffiano."""
    cabina(42)
    yield
    L([(0, 0), (1.05, 0), (1.4, 1.6), (1.5, 1.6), (1.5, 1.9), (1.25, 1.9), (0, 1.7)], (-0.35, 0, 0), "ff8a4a")
    with posed((-0.35, 0, 1.2)):
        a = alien("fagiolo", "lime", "boh", (1.45, -1.0, 3.0, "aperta"), (-1.45, -1.0, 2.6, "aperta"), legs=None, look=(0.8, -1, 0.3), open_=0.98, pupil=0.25, pattern=spots("menta"))
        for i, r in enumerate((-70, -38, -8, 24, 58)):
            with posed(a.top(0, -0.15), (0, r, 0)):
                S((0, 0.05 * i, 0.85), (0.32, 0.08, 0.85), "4fd07a")
                T([(0, 0.05 * i - 0.09, 0.1, 0.03), (0, 0.05 * i - 0.09, 1.5, 0.02)], "*a8ffb0", 2, 6)
        flower(a.top(0, 0.25) + V((0.1, -0.4, 0)), 0.8, "ff7cc0", stem=0.2)
    # l'annaffiatoio dell'assistente
    with posed((2.15, -1.0, 4.6), (0, -28, 0), 0.75):
        L([(0, 0), (0.62, 0), (0.55, 1.0), (0, 1.0)], (0, 0, 0), "7a8aff")
        T([(-0.5, 0, 0.3, 0.12), (-1.2, 0, 0.9, 0.09)], "7a8aff", 2)
        S((-1.25, 0, 0.95), (0.16, 0.2, 0.2), "7a8aff")
        T([(0.5, 0, 0.85, 0.07), (1.0, 0, 0.8, 0.07), (0.9, 0, 0.2, 0.07), (0.55, 0, 0.15, 0.07)], "7a8aff")
    tears(((0.95, -1.2, 4.3), (1.15, -1.2, 3.8), (0.75, -1.2, 3.75)))
    return shot(58, 3.15)


def card_43():
    """Truruldo col Bagaglio a Mano: a cuccia. Ha già morso la hostess."""
    terminal(43, None, "3a6a98")
    yield
    with posed((-1.25, 0.4, 0), (0, 12, 12), 0.92):
        alien("fagiolo", "giallo", "urlo", (1.5, -1.4, 2.2, "presa"), (-1.5, -1.0, 3.2, "aperta"), legs="corsa", look=(0.7, -1, -0.4), pattern=spots("arancio"), horns="una")
    T([(0.35, -1.35, 2.1, 0.05), (0.8, -1.5, 1.7, 0.05), (1.1, -1.5, 1.75, 0.05)], "ff5a7a")
    with posed((1.25, -1.0, 0.45), (0, -8, -12), 0.95):
        valigiotto("arancio", "denti", look=(0.6, -1, 0.1))
        T([(1.0, 0, 0.9, 0.12), (1.45, 0.1, 1.5, 0.08), (1.35, 0.1, 1.9, 0.03)], "8a5ad0")
    rays((2.25, -1.8, 2.35), (20, 60, 100), 0.2, 0.55, "*ffb04a")
    return shot(62, 2.65)


def card_44():
    """Ciclagnac il Clandestino: nella cappelliera ci sta. Tutto il resto no."""
    cabina(44, "6a3a9a", holes=(-2.6, 0, 2.6), z=1.2)
    yield
    B((6.2, 1.4, 0.2), (0, 0.4, 2.65), "9a86e8")
    B((6.2, 1.4, 0.2), (0, 0.4, 5.75), "9a86e8")
    B((6.2, 0.1, 3.0), (0, 1.0, 4.2), "*1a1450")
    for x in (-2.75, 2.75):
        B((0.25, 1.4, 3.2), (x, 0.4, 4.2), "9a86e8")
    B((5.4, 0.16, 1.5), (0, -0.75, 6.3), "c8b0ff", (-62, 0, 0), bevel=0.1)
    suitcase((-1.95, 0.2, 2.75), (0, 0, 6), 0.7, "ffd23a")
    _whites("7a3af0")
    beast([((0.4, 0.1, 4.05), (1.55, 0.95, 1.2)), ((1.2, 0.1, 3.55), (1.2, 0.9, 0.8))], [[(1.6, -0.3, 3.4, 0.25), (1.9, -1.0, 3.0, 0.2), (1.85, -1.1, 1.8, 0.18)], [(-0.4, -0.3, 3.4, 0.25), (-0.65, -1.0, 2.9, 0.2), (-0.55, -1.1, 1.4, 0.18)]], "rosa",
          ((-0.2, 4.45, 0.46), (0.95, 4.5, 0.4)), ("broncio", 0.4, 3.5, 0.5, 0.12), (((0.75, -1.6, 2.4), "aperta", (0.6, -0.6, 3.3)), ((-1.5, -1.5, 2.1), "aperta", (-0.7, -0.4, 3.5))), spots("viola"), look=(0.1, -1, -0.5), open_=0.7)
    for x, z in ((1.85, 1.6), (-0.55, 1.2)):
        S((x, -1.3, z), (0.3, 0.42, 0.2), "ff7cc0")
    return shot(62, 3.6)


def card_45():
    """Rizilla del Gate Sbagliato: la mappa è giusta. È della città di un altro pianeta."""
    citta(45, "2a1650", "5a3aa0")
    yield
    alien("grigio", "lime", "boh", (1.8, -1.6, 2.3, "presa"), (-1.8, -1.6, 2.1, "presa"), look=(0.1, -1, -0.8), horns="molla", eyes="storti", lift=0.85)
    with posed((0, -1.75, 1.35), (0, 3, 0)):
        for i in range(5):
            B((0.86, 0.05, 1.9), (-1.6 + i * 0.8, 0.09 * (i % 2), -0.1), "fff0c0", (0, 0, 14 if i % 2 else -14), bevel=0.01)
        for pts, c in ((((-1.7, -0.6), (-0.9, 0.3), (-0.1, -0.3), (0.8, 0.5), (1.6, 0.1)), "ff5a6a"), (((-1.5, 0.5), (-0.5, 0.6), (0.4, -0.7), (1.5, -0.6)), "4f8aff")):
            T([(x, -0.17, z, 0.05) for x, z in pts], c, 6, 6)
        for x, z, c in ((-1.2, 0.05, "4fe6d2"), (0.45, 0.2, "ff8a4a"), (1.25, -0.25, "b98aff")):
            S((x, -0.17, z), (0.18, 0.04, 0.18), c)
        cross((1.55, -0.2, 0.45), 0.2, "*ff3a50")
    for i, (x, z) in enumerate(((-1.8, 5.2), (1.9, 5.3))):
        T([(x - 0.25, -0.5, z + 0.25, 0.05), (x, -0.5, z + 0.5, 0.06), (x + 0.25, -0.5, z + 0.22, 0.06), (x, -0.5, z - 0.1, 0.06), (x, -0.5, z - 0.35, 0.05)], "*ffe04a", 6, 8)
        S((x, -0.5, z - 0.65), 0.08, "*ffe04a")
    return shot(66, 2.75)


def card_46():
    """Spenenocchio Venuto in Pace: una mano stringe. Le altre cinque lavorano."""
    terminal(46, None, "6a3a98")
    yield
    with posed((-0.95, 0, 0), (0, 0, 10)):
        alien("bruco", "lime", "riso", (1.45, -1.6, 2.1, "presa"), (-1.4, -1.2, 3.4, "presa"), look=(0.5, -1, 0), horns="due", open_=0.6, legs="piedi", pattern=hoops("menta", 5),
              more=((2.3, -1.3, 3.9, "presa", 2.1), (1.55, -1.7, 1.05, "presa", 1.2), (-1.55, -1.2, 2.2, "presa", 1.4), (-1.4, -1.3, 1.1, "presa", 0.8)))
    with posed((1.45, 0.2, 0), (0, 0, -14), 0.84):
        astro("bianco", "azzurro", "riso", (1.4, -1.1, 1.3, "aperta"), (-1.2, -1.6, 2.5, "presa"), look=(-0.6, -1, 0.1))
    clock((-2.25, -1.7, 4.15), 0.33, 4, 0, frame=GOLD)
    B((0.62, 0.2, 0.45), (-2.35, -1.7, 2.35), "8a5a3c")
    coin((-2.35, -1.85, 2.45), 0.12)
    wheel_((-2.15, -1.8, 0.95), size=0.35)
    S((1.15, -1.65, 4.5), (0.2, 0.2, 0.28), "*ffe04a")
    return shot(60, 2.7)


def card_47():
    """Cicforello il Rapitore: niente raggio traente, il disco era in riserva."""
    prato(47, color="2a1858")
    yield
    with posed((0, -0.4, 0), size=0.66):
        alien("cubo", "lime", "denti", (1.5, -0.6, 4.3, "aperta"), (-1.5, -0.6, 4.3, "aperta"), legs="largo", open_=0.6, look=(0, -1, 0.5), horns="due", tilt=12)
    with posed((0, -0.2, 2.85), (0, 5, 0), 1.0):
        cow(mouth="riso", look=(0, -1, -0.5))
    tears(((-1.35, -1.2, 2.0), (1.4, -1.2, 2.1), (-1.6, -1.2, 2.7)))
    for x in (-0.9, 0.9):
        rays((x, -0.8, 0.0), (-20, 200) if x < 0 else (20, -20), 0.5, 0.9)
    return shot(60, 3.2)


def card_48():
    """Mornemino del Volo Cancellato: ha allagato il terminal. La barchetta è compresa."""
    terminal(48, (("1200", "x"), ("1400", "x")), seats=False)
    yield
    L([(0, 0), (4.4, 0), (4.3, 0.12), (0, 0.14)], (0, -0.6, 0), vivid("4f9aff", 0.9, 0.35)).scale.y = 0.62
    alien("goccia", "azzurro", "gola", (1.55, -1.3, 1.1, "aperta"), (-1.55, -1.3, 1.1, "aperta"), look=(0, -1, 0.5), open_=0.55, tilt=-24, legs="seduto", lift=0.25, eyes=2)
    for s in (-1, 1):
        T([(s * 0.75, -0.85, 2.3, 0.1), (s * 1.3, -1.15, 2.55, 0.15), (s * 1.8, -1.2, 1.6, 0.17), (s * 1.95, -1.2, 0.3, 0.2)], "8ff0ff", coat=0.9)
        for i, a in enumerate((30, 60, 100, 140)):
            S((s * 1.95 + math.cos(math.radians(a)) * 0.5, -1.3, 0.25 + math.sin(math.radians(a)) * 0.45), 0.1, "8ff0ff")
    with posed((0.55, -2.2, 0.15), (0, 6, 0), 0.75):
        poly([(-0.9, 0, 0.5), (0.9, 0, 0.5), (0.55, 0, 0), (-0.55, 0, 0)], "f2f4ff", 0.4)
        poly([(-0.45, 0, 0.45), (0.45, 0, 0.45), (0, 0, 1.2)], "c8d0ff", 0.1)
    duck((-1.3, -2.2, 0.15), 0.6)
    return shot(66, 2.6)


def card_49():
    """Frombazilla il Sondatore: il pianeta ha trentanove e mezzo. Di colpa e di febbre."""
    laboratorio(49, "4a2a88")
    yield
    planet_face("corallo", "boh", 1.6, (0.75, 0.3, 2.45), hoops("arancio", 3.4, 0.3, 0.2), open_=0.42)
    K((0.75, 0.4, 0.55), (2.1, 1.3, 0.5), "7a8aff", n=4)
    K((0.75, -0.75, 0.6), (2.05, 0.35, 0.36), "c8d0ff", n=4)
    K((0.65, -0.2, 3.95), (0.75, 0.55, 0.42), "4fe6d2", n=3)
    T([(0.65, -0.2, 4.3, 0.14), (0.65, -0.2, 4.55, 0.16)], WHITE, 2)
    T([(0.95, -1.35, 1.75, 0.13), (1.85, -2.0, 2.5, 0.1)], "f2f4ff", 2)
    T([(1.0, -1.5, 1.8, 0.07), (1.65, -1.95, 2.35, 0.06)], "*ff3a5a", 2)
    with posed((-1.75, -0.7, 0), (0, 4, 24), 0.62):
        a = alien("grigio", "menta", "oh", (1.7, -1.2, 2.6, "aperta"), (-1.3, -1.2, 1.5, "presa"), look=(0.8, -1, 0.5), suit=("f2f4ff", "ff7cc0"))
        disk(a.front(0, 4.05, 0.06), 0.3, STEEL, (65, 0, 0))
        sheet((-1.3, -1.65, 1.9), (0, -8, 0), 0.9)
    for x in (-0.45, 1.95):
        T([(x, 0.2, 4.4, 0.03), (x + 0.15, 0.2, 4.7, 0.07), (x - 0.1, 0.2, 5.05, 0.07), (x + 0.1, 0.2, 5.4, 0.02)], "*ff8a6a", 6, 8)
    return shot(66, 2.6)


def card_50():
    """Patrudorso del Gate Sbagliato: volo per galline. Hanno anche la priorità."""
    cabina(50, "7a4aa0", None)
    yield
    bench((0, 0.5, 0), 3, ("ff7cc0", "7a8aff"))
    with posed((0, 0.1, 0.55), size=0.94):
        alien("fagiolo", "viola", "boh", (0.85, -1.35, 1.2, "aperta"), (-0.85, -1.35, 1.2, "aperta"), legs="seduto", look=(0.7, -1, 0.0), open_=0.8, pattern=hoops("lilla", 5), lift=0.5, horns="una")
        B((1.7, 0.2, 0.2), (0, -0.98, 1.35), "ffe04a")
    chicken((-1.75, -0.1, 1.15), 0.95, (0, 0, -8), look=(0.6, -1, 0.1))
    chicken((1.75, -0.1, 1.15), 0.95, (0, 0, 8), look=(-0.7, -1, 0.1), color="ffd8a8")
    chicken((0.95, -2.0, 0.05), 0.72, (0, 0, -20), look=(-0.6, -1, 0.7), color="ffc0e0")
    chicken((-1.45, -2.0, 0.05), 0.6, (0, 0, 20), look=(0.5, -1, 0.7), color="fff0a0")
    sheet((1.75, -0.95, 1.6), (0, 6, 0), 0.5, mark="razzo")
    sheet((-1.75, -0.95, 1.6), (0, -6, 0), 0.5, mark="razzo")
    for x, z, r in ((-0.9, 5.0, 40), (1.2, 5.3, -30), (2.1, 4.3, 10)):
        S((x, -0.6, z), (0.1, 0.03, 0.26), "f2f4ff", (0, r, 0))
    return shot(64, 2.65)


def card_51():
    """Frombagnac dell'Anello Sporco: lavaggio a freddo. Nello spazio c'è solo quello."""
    cabina(51, "3f6ac0", None, z=6.1)
    yield
    with posed((0.95, 0.1, 0), (0, 3, -8), 1.08):
        K((0, 0, 2.0), (1.5, 1.1, 1.9), "e0e6ff", n=6)
        B((2.8, 0.2, 0.7), (0, -1.05, 3.4), "8a9aff", bevel=0.06)
        # la faccia sul cruscotto, l'oblò come pancia
        for q in (-1, 1):
            k._flat[("ff4a6a", 1.0, 0.0)] = vivid("ff4a6a", 1.0, 0.1)
            k.lids(*monsters.COLORS["azzurro"])
            k.eye((q * 0.42, -1.15, 3.5), 0.42, (-0.8, -1, -0.4), k.skin("palpebra"), 0.7, iris="ff4a6a", pupil=0.42)
        hoop((0, -1.12, 1.65), 1.05, 0.16, "ffd23a", (90, 0, 0))
        disk((0, -1.0, 1.65), 1.0, "*16306a", (90, 0, 0), 0.08)
        with posed((0.05, -1.5, 1.8), (62, 20, 0), 0.5):
            ringplane((0, 0, 0), 0.75, 1.35, "ff7cc0", h=0.08)
            grime(1.05, 0.08, 5, 4)
        foam(((-0.55, -1.2, 1.05, 0.26), (-0.1, -1.22, 0.9, 0.3), (0.4, -1.2, 1.0, 0.27), (0.68, -1.2, 1.3, 0.18), (-0.75, -1.2, 1.35, 0.15)))
        S((1.05, -1.18, 3.4), 0.16, "*ff5a6a")
        for q in (-1, 1):
            B((0.5, 0.6, 0.2), (q * 1.0, -0.5, 0.1), "8a5ad0")
    foam(((0.2, -1.6, 0.2, 0.34), (0.7, -1.8, 0.15, 0.28), (1.4, -1.7, 0.18, 0.32), (-0.2, -1.9, 0.12, 0.2)))
    with posed((-1.55, -0.6, 0), (0, -4, 14), 0.72):
        alien("grigio", "lime", "muso", (1.0, -1.2, 1.3, "presa"), (0.35, -1.5, 1.1, "presa"), look=(0.9, -1, 0.2), open_=0.45, horns="due", tilt=10)
        clock((0.7, -1.65, 1.55), 0.45, 4, 50)
    bubbles(((-0.6, -1.5, 4.4, 0.24), (-1.6, -1.5, 5.0, 0.3), (0.2, -1.5, 5.3, 0.18), (-2.2, -1.5, 4.2, 0.16)))
    rays((2.4, -1.4, 2.0), (-20, 0, 20), 0.35, 0.65, "*b8c8ff")
    return shot(62, 2.75)


def card_52():
    """Zumnepone Senza Patente: il casco c'è, è lo scolapasta."""
    corsia(52, ((5.4, 10.4, 1.5, "4fe6d2", "*ff7cc0"),), stripes=False)
    yield
    with posed((-0.1, 0, 0.9), (0, -14, 14)):
        cart_((0, 0, 0), 1.0)
        with posed((-0.15, 0.1, 1.0), size=0.85):
            a = alien("palla", "lime", "riso", (1.6, -1.3, 1.1, "presa"), (-1.7, -1.2, 3.0, "aperta"), legs=((-0.7, -1.5, 0.9), (0.7, -1.5, 0.9)), look=(-0.5, -1, 0.1), pattern=spots("menta"))
            L([(1.15, 0), (1.25, 0), (1.05, 0.6), (0.6, 0.95), (0, 1.0)], a.top(0, -0.35), STEEL)
            for x, z in ((-0.6, 0.2), (0, 0.25), (0.6, 0.2), (-0.3, 0.55), (0.3, 0.55)):
                S(a.top(0, -0.35) + V((x, -1.02 + abs(x) * 0.3 + z * 0.35, z)), 0.08, "-1a1040")
        for z in (0.7, 1.6):
            with posed((1.75, 0.2, z), (0, 90, 0), 0.42):
                rocket((0, 0, 0), (0, 180, 0), fire=False, hole=None, patches=False)
                flame((0, 0, 0.1), size=1.2)
    return shot(62, 2.9)


def card_53():
    """Frorello Senza Patente: freno a suola. La suola è finita a Marte."""
    spazio("2a1040", 53, ((-4.8, 11.0, 1.6, "ff7a5a", None),))
    moon("ff8a5a", 5, 53, True)
    yield
    with posed((-0.2, 0.1, 1.9), (0, -72, 0), 0.95):
        rocket((0, 0, -1.6), color="8f9aff", fin="ffa23c", hole=None)
    with posed((-0.25, 0, 1.55), (0, 6, 0), 0.92):
        alien("goccia", "rosa", "urlo", (1.7, -1.2, 3.1, "aperta"), (-1.4, -1.4, 1.2, "presa"), legs=((-1.0, -1.3, -1.4), (1.0, -1.1, -1.5)), look=(-0.7, -1, -0.2), pattern=belly(), lift=0.55)
    for x in (-1.35, 0.8):
        rays((x, -1.6, 0.05), (10, 35, 60, 150, 120), 0.4, 0.95, "*ffb04a", 0.06)
        smoke((x + 0.9, -0.9, 0.2), 0.6, seed=int(x * 9))
    rush(((1.4, 2.7, 4.2), (1.6, 2.8, 3.2)))
    return shot(62, 2.8)


def card_54():
    """Plototto Venuto in Pace: una candelina sola, con la miccia."""
    citta(54, "14304e", "3a5ab0")
    yield
    with posed((-0.55, 0, 0), (0, -4, 8)):
        alien("goccia", "corallo", "riso", (1.7, -1.8, 1.55, "aperta"), (-1.55, -1.2, 1.4, "aperta"), look=(0.6, -1, -0.2), open_=0.65, pattern=belly("ffe0c0"))
    with posed((1.2, -1.9, 1.6), size=0.82):
        cake((0, 0, 0), 0.95, 0)
        S((0, 0, 1.45), 0.42, "4a4498")
        L([(0, 0), (0.14, 0), (0.14, 0.14), (0, 0.14)], (0, 0, 1.83), STEEL)
        T([(0, 0, 1.95, 0.04), (0.1, 0, 2.15, 0.04), (0.35, 0, 2.25, 0.04)], "ffd9a0")
        rays((0.42, -0.05, 2.28), (0, 45, 90, 135, 180, 225, 270, 315), 0.08, 0.32, "*ffc84a", 0.045)
    return shot(70, 2.45)


def card_55():
    """Blazzidorso il Rapitore: nel sacco c'è chi russa e chi fa domande."""
    pista(55, ship=False)
    yield
    with posed((-0.35, 0, 0), (0, -8, -16)):
        alien("grigio", "azzurro", "riso", (1.3, -0.9, 2.9, "presa"), (-1.3, -1.6, 2.1, "punta"), legs="punte", look=(-0.5, -1, 0), open_=0.6,
              pattern=lambda p, n: "2a2068" if abs(p.z - 2.45) < 0.42 and n.y < 0.4 and abs(p.x) < 1.6 else None)
    k.body("sacco", [((1.75, 0.5, 3.0), (1.25, 1.0, 1.35)), ((1.2, 0.0, 4.1), (0.45, 0.4, 0.5))], [], lambda p, n: k.mix(k.rgb("a86a3c"), k.rgb("e8b070"), k.step(-0.6, 0.4, n.z)), k.skin("sacco", line="ffc88a"))
    patch((1.9, -0.55, 3.0), 0.8, (0, 0, 10), "ff7cc0")
    for x, z, r in ((2.35, 4.35, 24), (1.75, 4.6, -4)):
        T([(x - 0.15, 0.4, z - 0.4, 0.2), (x, 0.4, z + 0.35, 0.18)], "f2f4ff", 3)
        S((x + 0.05, 0.25, z + 0.55), (0.22, 0.36, 0.2), "8a5ad0", (60, r, 0))

    return shot(64, 2.9)


def card_56():
    """Ploccorello Venuto in Pace: ha bussato con l'astronave."""
    prato(56, house=False, color="341240")
    yield
    B((3.4, 2.0, 0.55), (0, 0, 0.27), "ffb070", (0, 2, 0))
    poly([(-2.1, -1.1, 0.4), (2.1, -1.1, 0.5), (0.9, -1.1, 0.95), (-1.0, -1.1, 0.9)], "ff5a6a", 1.4).location = (0, 0.6, 0)
    for x, z, r in ((-2.0, 0.3, 40), (2.1, 0.25, -30), (1.5, 0.3, 15)):
        B((0.6, 0.12, 0.25), (x, -1.5, z), "ffb070", (0, r, 0))
    B((0.5, 0.1, 0.9), (-1.2, -1.4, 0.55), "8a5ad0", (0, 24, 0))
    saucer((0, 0, 1.4), (0, -4, 0), 1.05, "8f9aff", dome=None)
    with posed((0, -0.1, 1.55), size=0.8):
        alien("grigio", "giallo", "riso", (1.55, -1.5, 1.7, "presa"), (-1.5, -1.2, 2.9, "aperta"), look=(0.2, -1, -0.4), legs="piedi", horns="due", lift=0.45)
    flower((1.25, -1.75, 3.5), 1.0, "ff7cc0", (0, 10, 0), 0.8)
    for x in (-2.0, 2.1):
        smoke((x, -0.6, 0.5), 0.6, seed=int(x + 9))
    return shot(62, 2.7)


def card_57():
    """Gnogapone del Volo Cancellato: residenza temporanea, ormai con la buca delle lettere."""
    terminal(57, (("0900", "x"), ("1000", "x")), "3a50a0", False)
    yield
    cols = ("ff7a6a", "4fe6d2", "ffd23a", "b98aff", "ff7cc0", "7a8aff")
    for q in range(9):
        a = math.radians(180 * q / 8)
        with posed((math.cos(a) * 2.15, 0.1, 0.35 + math.sin(a) * 2.75), (0, 90 - math.degrees(a), 0), 0.72):
            suitcase((0, 0, -0.1), (0, 0, 0), 1.0, cols[q % 6], stickers=q % 2 == 0)
    B((3.6, 0.2, 3.2), (0, 1.2, 1.5), "*1a1450")
    with posed((0, -0.3, 0.05), size=0.82):
        alien("polpo", "giallo", "muso", (1.35, -1.6, 1.2, "presa"), None, look=(0.2, -1, 0.3), open_=0.45, pattern=spots("arancio"), tent=-0.02)
    L([(0, 0), (0.3, 0), (0.34, 0.62), (0.28, 0.62), (0.26, 0.1), (0, 0.1)], (1.2, -1.75, 1.4), "ff5a6a")
    for q in range(2):
        T([(1.1 + q * 0.22, -1.75, 2.1, 0.02), (1.2 + q * 0.22, -1.75, 2.4, 0.05), (1.05 + q * 0.22, -1.75, 2.75, 0.02)], "*c8d0ff", 6, 6)
    B((0.75, 0.45, 0.55), (-2.0, -1.7, 1.45), "4f9aff", bevel=0.12)
    T([(-2.0, -1.7, 0, 0.08), (-2.0, -1.7, 1.2, 0.08)], "c8b0ff", 2)
    B((0.45, 0.06, 0.08), (-2.0, -1.95, 1.55), "-1a1040")
    B((0.5, 0.06, 0.34), (-1.9, -2.0, 1.72), "f2f4ff", (0, 12, 0))
    for x in (0.0, 0.5):
        S((-0.55 + x, -2.3, 0.1), (0.2, 0.36, 0.12), "ff7cc0")
    return shot(64, 2.65)


def card_58():
    """Plotorello il Sondatore: si è sondato da solo. Trovato: un panino."""
    laboratorio(58)
    yield
    alien("pera", "lime", "gola", (1.75, -1.3, 1.8, "presa"), (-1.6, -1.2, 1.3, "aperta"), eyes=1, look=(0.6, -1, 0.2), es=0.8, pattern=belly("e8ffc0", 1.0, 1.0, 0.85))
    # l'altro occhio, col gambo lungo, che si guarda in bocca
    a = V((0.6, -0.1, 3.7))
    T([(*a, 0.2), (1.35, -0.4, 4.7, 0.16), (2.1, -1.2, 4.3, 0.15), (1.9, -2.0, 3.3, 0.15), (1.35, -2.2, 2.85, 0.2)], "a6f04a")
    k.lids(*monsters.COLORS["lime"])
    k.eye((1.1, -2.25, 2.72), 0.4, (-0.75, -0.75, -0.1), k.skin("palpebra"), 0.95, iris="7a3af0", pupil=0.34)
    T([(1.75, -1.6, 1.9, 0.12), (1.3, -1.9, 2.05, 0.13)], "5a5ab0", 2)
    poly([(1.2, -1.95, 2.15), (1.2, -1.95, 1.95), (0.55, -1.85, 1.9), (0.55, -1.85, 2.5)], "*8a7a3a", 0.02)
    with posed((-0.02, -1.35, 1.35), size=0.42):
        K((0, 0, 0), (1.0, 0.3, 0.3), "ffc88a", n=3)
        K((0, 0, 0.28), (1.1, 0.35, 0.12), "4fd07a", n=3)
        K((0, 0, 0.6), (1.0, 0.3, 0.3), "ffc88a", n=3)
    hoop((-0.02, -1.4, 1.5), 0.62, 0.05, "*8ff0ff", (90, 0, 0))
    return shot(68, 2.65)


def card_59():
    """Cictto Venuto in Pace: la gallina non ci crede."""
    prato(59, color="122a56")
    yield
    with posed((-0.85, 0.3, 0), (0, -9, 10)):
        alien("fagiolo", "corallo", "boh", (1.55, -1.1, 3.9, "aperta"), (-1.55, -1.1, 3.9, "aperta"), legs="punte", look=(0.7, -1, -0.9), pupil=0.24, open_=1.0, pattern=spots("arancio"))
    chicken((1.5, -1.6, 0.1), 0.98, (0, 6, -26), look=(-1.0, -0.8, 0.8))
    T([(0.95, -2.0, 1.35, 0.06), (0.1, -2.1, 1.85, 0.05)], "ffd9a0", 2)
    for i in (-1, 0, 1):
        T([(0.1, -2.1, 1.85, 0.04), (-0.2 + abs(i) * 0.04, -2.1, 2.0 + i * 0.14, 0.03)], STEEL, 2, 6)
    tears(((-2.35, -1.0, 3.6), (0.1, -1.0, 4.6)))
    rays((1.35, -1.9, 2.3), (60, 90, 120), 0.35, 0.7, "*ff5a5a")
    return shot(66, 2.65)


def card_60():
    """Frorugnac dell'Anello Sporco: potenza massima. Mezzo anello è già nel sacco."""
    anello(60, "4fb0c8", "a8f0e0", "ff9a6a", color="24124a")
    yield
    with posed((-1.15, 0.2, 0), (0, 14, 14), 0.9):
        alien("cubo", "giallo", "urlo", (1.5, -1.5, 2.1, "presa"), (0.85, -1.8, 1.5, "presa"), legs="corsa", look=(0.8, -1, -0.2), pattern=spots("arancio"), horns="due")
    with posed((1.55, -0.6, 0.0), (0, -14, 180), 0.95):
        vacuum((0, 0, 0), size=1.15)
        S((0.2, 0, 1.6), (0.85, 0.65, 0.75), "b98aff")
        patch((0.2, 0.62, 1.65), 0.7, (0, 0, 180), "ffe04a")
    T([(0.35, -1.7, 1.6, 0.15), (0.9, -1.8, 2.1, 0.16), (1.5, -1.2, 2.2, 0.16), (1.7, -0.8, 1.5, 0.16)], "5a6ae0")
    T([(0.35, -1.7, 1.6, 0.13), (0.1, -1.95, 0.9, 0.13), (-0.1, -2.1, 0.35, 0.15)], STEEL)
    K((-0.15, -2.2, 0.15), (0.75, 0.3, 0.15), "ff5a6a", n=4)
    rng = random.Random(2)
    for i in range(14):
        a = rng.uniform(-0.3, math.pi + 0.3)
        r = rng.uniform(0.6, 1.5)
        S((-0.15 + math.cos(a) * r * 1.3, -2.4, 0.15 + abs(math.sin(a)) * r * 0.45), rng.uniform(0.05, 0.14), "a07050")
    for q in (-0.7, -0.35, 0.05, 0.4):
        T([(-0.15 + q * 2.6, -2.5, 0.35 + abs(q) * 0.3, 0.02), (-0.15 + q * 1.3, -2.5, 0.2, 0.05)], "*b8c8ff", 3, 6)
    return shot(60, 2.6)


def card_61():
    """Bumbazilla in Ritardo di 3 Anni Luce: era partito senza barba."""
    cockpit(61, ((-3.6, 9.5, 1.6, "4fe6d2", "*ff7cc0"),))
    yield
    with posed((-0.2, 0, 0.2)):
        a = alien("cono", "arancio", "muso", (1.75, -1.3, 1.7, "presa"), (-1.5, -1.5, 1.5, "presa"), legs="seduto", look=(0.7, -1, -0.1), open_=0.4, tilt=-10, pattern=hoops("giallo", 4))
        for i in range(9):
            x = -0.8 + i * 0.2
            w = math.sin(i * 1.9) * 0.2
            T([(x * 0.9, -1.3, a.mz - 0.15 - 0.1 * abs(x), 0.24), (x * 1.2 + w * 0.4, -1.75, a.mz - 0.95, 0.26), (x * 1.5 + w, -1.95, 0.5, 0.22), (x * 2.2 + w, -2.4, 0.1, 0.05)], "a8b0f0" if i % 2 else "8c94e0", 8, coat=0)
        for s in (-1, 1):
            T([(s * 0.12, -1.45, a.mz + 0.18, 0.14), (s * 0.65, -1.5, a.mz + 0.25, 0.18), (s * 1.2, -1.35, a.mz + 0.05, 0.04)], "b8c0f8", coat=0)
            T([(s * 0.12, -1.15, a.c.z + 0.6, 0.09), (s * 0.7, -1.1, a.c.z + 0.72, 0.1)], "b8c0f8", 3, coat=0)
    # la clessidra
    with posed((1.85, -1.75, 2.5), (0, 8, 0), 0.8):
        for z in (-0.95, 0.95):
            disk((0, 0, z - 0.05), 0.62, GOLD, (0, 0, 0), 0.12)
        L([(0, -0.9), (0.5, -0.9), (0.45, -0.45), (0.08, 0), (0.45, 0.45), (0.5, 0.9), (0, 0.9)], (0, 0, 0), "9ad8ff", coat=0.9)
        L([(0, -0.88), (0.52, -0.88), (0.3, -0.5), (0, -0.3)], (0, -0.05, 0), "ffb84a")
        for s in (-1, 1):
            T([(s * 0.56, 0, -0.9, 0.05), (s * 0.56, 0, 0.9, 0.05)], GOLD, 2, 8)
    return shot(62, 2.65)


def card_62():
    """Bulaffo il Clandestino: "contenuto fragile", dice la cassa. Più che altro sensibile."""
    stiva(62)
    yield
    box_open((0, -0.3, 0), (0, 0, 6), 1.15, "b0703c", 2.7, 1.5, 1.9)
    with posed((0, -0.2, 0.55)):
        alien("grigio", "giallo", "oh", (1.55, -1.3, 1.7, "aperta"), (-1.5, -1.3, 2.4, "presa"), legs=None, look=(0.2, -1, 0.1), open_=1.0, pupil=0.26, horns="una", eyes=3)
    K((-1.5, -1.65, 3.55), (0.17, 0.17, 0.42), "5a6ac0", (0, 8, 0), n=4)
    L([(0.18, 0), (0.34, 0.35), (0, 0.35)], (-1.55, -1.65, 3.95), "*ffe9a0", (0, 8, 0))
    B((2.6, 0.14, 1.5), (1.75, -1.5, 0.6), "d09258", (-24, 20, 0))
    for x, z, w in ((-0.58, 0.92, 0.13), (0.1, 0.6, 0.2), (0.78, 0.92, 0.13)):
        S((x, -1.52, z), (w, 0.05, 0.27 - w), "*1a1040")
    rng = random.Random(6)
    for i in range(14):
        x = rng.uniform(-1.3, 1.3)
        T([(x, -1.1, 1.75, 0.05), (x + rng.uniform(-0.3, 0.3), -1.3, 2.05, 0.05), (x + rng.uniform(-0.5, 0.5), -1.35, 1.85, 0.03)], "ffe9a0", 4, 6)
    return shot(66, 2.5)


def card_63():
    """Cicgagnac il Rapitore: tre gettoni e ha vinto un astronauta."""
    spazio("2a1248", 63, ((-5.4, 1.0, 2.0, "4fe6d2", "*ff7cc0"),))
    yield
    saucer((0, 0.4, 6.0), size=0.85)
    T([(0, 0, 5.6, 0.07), (0.05, 0, 4.7, 0.07)], STEEL, 2)
    S((0.05, 0, 4.65), 0.27, "ffd23a")
    for a in (-1, 1):
        T([(0.05, 0, 4.6, 0.12), (0.05 + a * 1.2, -0.1, 4.2, 0.13), (0.05 + a * 1.55, -0.2, 3.3, 0.12), (0.05 + a * 1.05, -0.3, 2.7, 0.05)], STEEL)
    with posed((0.05, 0, 0.0), (0, 7, 0), 0.95):
        astro("bianco", "rosa", "urlo", (1.8, -1.3, 1.6, "aperta"), (-1.8, -1.3, 1.9, "aperta"), legs="fluttua", look=(0, -1, 0.7))
    for x, z in ((-2.0, 0.4), (1.9, 0.2), (-2.2, 3.6)):
        coin((x, -1.4, z), 0.28)
    return shot(60, 2.9)


def card_64():
    """Zumnebrax col Bagaglio a Mano: c'erano sei tute. Adesso sono in orbita."""
    spazio("331240", 64, ((5.2, 1.4, 1.8, "4fe6d2", None),))
    yield
    with posed((-0.1, 0.3, 1.7), (0, -7, 0), 0.92):
        alien("grigio", "turchese", "gola", (1.75, -1.0, 3.6, "aperta"), (-1.75, -1.0, 3.4, "aperta"), legs="fluttua", look=(0, -1, -0.8), pupil=0.24, open_=1.0, horns="due")
    with posed((0.1, -1.2, 0.0), (0, 0, 0), 1.0):
        B((2.6, 1.0, 0.75), (0, 0, 0.4), "ff7a6a", (0, 5, 0), bevel=0.14)
        B((2.5, 0.8, 0.12), (0, 0, 0.8), "*2a1040", (0, 5, 0))
        B((2.6, 0.75, 1.0), (-1.7, 0.4, 1.45), "ff7a6a", (0, -62, 0), bevel=0.14)
    for x, z, r, c in ((-1.95, 3.0, 30, "ffd23a"), (1.9, 2.4, -24, "ff7cc0"), (1.7, 5.9, 18, "a6f04a")):
        with posed((x, -1.3, z), (0, r, 0), 0.62):
            K((0, 0, 0), (0.55, 0.14, 0.62), c, n=4)
            for s in (-1, 1):
                T([(s * 0.45, 0, 0.45, 0.2), (s * 1.0, 0, 0.1, 0.18)], c, 2, squash=0.6)
    for x, z, r in ((-1.35, 1.75, 20), (1.2, 1.55, -40), (-2.0, 5.2, 70)):
        with posed((x, -1.6, z), (0, r, 0), 0.6):
            T([(0, 0, 0.5, 0.17), (0, 0, -0.1, 0.18), (0.35, 0, -0.3, 0.17)], "f2f4ff")
            T([(0, 0, 0.42, 0.185), (0, 0, 0.3, 0.185)], "ff5a7a", 2)
    duck((2.1, -1.4, 4.0), 0.6, (0, -20, 0))
    brush((-2.2, -1.4, 0.8), (0, 60, 0), 0.4, "ff7cc0")
    rays((0.1, -1.7, 0.9), (25, 50, 75, 105, 130, 155), 0.75, 1.25, "*ffe04a", 0.06)
    return shot(60, 2.9)


def card_65():
    """Patccoffo Senza Patente: dorme al volante. Al volante di un altro."""
    cockpit(65, ((-3.0, 8.0, 3.6, "ff8a5a", None),), dash=False)
    for q in (-1, 1):
        S((-2.4 + q * 1.2, 17.4, 8.6), 0.85, "e6ebff")
        S((-2.3 + q * 1.2, 16.6, 8.3), 0.34, "-1a1040")
    S((-2.3, 17.4, 6.0), (0.7, 0.2, 0.9), "-1a1040")
    yield
    with posed((0.35, -0.2, 0.35), (0, 9, 0)):
        a = alien("fagiolo", "azzurro", "oh", (1.0, -1.5, 1.5, "presa"), (-1.0, -1.5, 1.5, "presa"), legs=None, open_="dorme", pattern=belly("e0e8ff"))
        nightcap(a.top(0, -0.1), 0.95, "ff7cc0")
        T([(0.2, a.front(0.2, 1.85).y - 0.03, 1.85, 0.05), (0.28, a.front(0.25, 1.6).y - 0.05, 1.55, 0.09)], "*8ff0ff")
    wheel_((0.3, -1.75, 1.7), (-12, 6, 0), 1.0)
    dashboard(-1.6, 0.5)
    zzz((0.2, -1.2, 5.1), 1.1)
    return shot(64, 2.5)


def card_66():
    """Mormbadorso del Volo Cancellato: pollice in su da undici anni. Il pollice ha un pollice."""
    spazio("0f2c48", 66, ((-5.2, 10.8, 1.5, "ff7cc0", "*ffd23a"),))
    saucer((3.4, 12, 8.3), (0, 12, 0), 1.0, "-ffa23c")
    for z in (8.0, 8.5):
        T([(4.8, 12, z + 0.5, 0.05), (7.5, 12, z + 1.0, 0.05)], "*b8c8ff", 2, 6)
    yield
    asteroid((0, 0.2, 0.1), 1.65, "a87ab0", 6)
    with posed((-0.25, 0, 1.4), (0, -5, 8), 0.9):
        alien("palla", "corallo", "muso", (1.85, -1.4, 2.9, "presa"), (-1.65, -1.2, 1.0, "aperta"), legs="seduto", look=(0.6, -1, 0.5), open_=0.5, pattern=spots("arancio"), horns="due", lift=0.2,
              tubes=[[(1.85, -1.4, 3.0, 0.2), (1.9, -1.45, 3.5, 0.19), (1.8, -1.45, 3.95, 0.16)]])
    suitcase((-1.6, -0.9, 0.95), (0, -10, 10), 0.62, "4fe6d2")
    return shot(62, 2.75)


def card_67():
    """Taganocchio il Sondatore: segnale fortissimo. È di nuovo una lattina."""
    spazio("30143a", 67, ((-5.0, 10.6, 1.7, "4fe6d2", "*ffa23c"),))
    moon("c88a5a", 6, 67)
    yield
    with posed((-0.4, 0.1, 0), (0, 5, 8)):
        a = astro("giallo", "viola", "muso", (1.35, -1.6, 2.2, "presa"), (-1.4, -1.0, 1.4, "aperta"), look=(0.6, -1, -0.8))
        for q in (-1, 1):
            S((q * 1.22, -0.05, a.c.z), (0.22, 0.4, 0.42), "ff5a6a")
        T([(-1.2, -0.05, a.c.z + 0.2, 0.09), (-0.85, 0, a.c.z + 0.95, 0.1), (0, 0, a.c.z + 1.18, 0.1), (0.85, 0, a.c.z + 0.95, 0.1), (1.2, -0.05, a.c.z + 0.2, 0.09)], "5a5ab0")
    T([(0.75, -1.75, 2.75, 0.08), (1.6, -2.1, 0.35, 0.08)], STEEL, 2)
    hoop((1.7, -2.15, 0.22), 0.5, 0.1, "ff8a4a")
    for i in range(3):
        T([(1.7 + math.cos(a_) * (0.55 + i * 0.25), -2.3, 0.45 + math.sin(a_) * (0.3 + i * 0.25), 0.045) for a_ in (0.7, 1.15, 1.6, 2.05, 2.5)], "*ffe04a", 5, 6)
    for x, y, z, r, c in ((-2.0, -1.3, 0.3, 80, "ff7cc0"), (-1.75, -1.9, 0.25, 95, "4fe6d2"), (-2.35, -1.6, 0.7, 20, "ffe04a"), (-1.6, -1.2, 0.35, 0, "a6f04a"), (-2.1, -1.5, 1.1, 60, "b98aff")):
        with posed((x, y, z), (0, r, 0), 0.8):
            L([(0, -0.35), (0.26, -0.35), (0.3, -0.28), (0.3, 0.28), (0.26, 0.35), (0, 0.35)], (0, 0, 0), c)
            S((0, -0.3, 0), (0.14, 0.04, 0.14), "f2f4ff")
    return shot(70, 2.45)


def card_68():
    """Sgrambalauro col Bagaglio a Mano: la valigia passava. L'hanno misurato lui."""
    gate("9", "4f9ac8", 68, light="*ff8a4a")
    yield
    for x in (-1.35, 1.35):
        for y in (-1.1, 0.9):
            B((0.16, 0.16, 3.7), (x, y, 1.85), "ffd23a")
    for z in (0.35, 3.65):
        for y in (-1.1, 0.9):
            B((2.86, 0.16, 0.16), (0, y, z), "ffd23a")
        for x in (-1.35, 1.35):
            B((0.16, 2.1, 0.16), (x, -0.1, z), "ffd23a")
    B((2.9, 2.2, 0.2), (0, -0.1, 0.12), "7a8aff")
    beast([((0, -0.1, 1.95), (1.42, 1.1, 1.75), (0, 0, 0), 4, 5), ((0, -0.15, 4.25), (1.05, 0.95, 0.85)), ((0.95, -0.9, 2.6), (0.75, 0.65, 0.7)), ((-0.9, -0.9, 1.3), (0.8, 0.65, 0.75))], [[(0, 0, 3.0, 1.0), (0, -0.1, 4.2, 0.9)]], "corallo",
          ((-0.42, 4.55, 0.38), (0.42, 4.55, 0.38)), ("broncio", 0, 3.95, 0.45, 0.12), (((2.15, -1.2, 3.3), "aperta", (1.2, -0.3, 2.9)), ((-2.1, -1.2, 1.2), "aperta", (-1.2, -0.3, 1.9))), spots("arancio"), look=(0.5, -1, -0.4), open_=0.5, iris="7a3af0")
    suitcase((1.95, -1.7, 0), (0, 0, -10), 0.62, "4fe6d2")
    cross((-2.05, -1.0, 5.1), 0.38)
    return shot(62, 2.9)


def card_69():
    """Grudorso il Clandestino: viaggia col carrello dei pasti. Il carrello pesa di più, dopo."""
    cabina(69, "3a50a8", ("-ffa23c", "-b98aff"))
    yield
    trolley((0, -0.3, 0), 1.12)
    for i, x in enumerate((-0.95, -0.35, 0.3)):
        pack_tube((x, -0.4, 3.75), (0, 4 * (i - 1), 0), 0.75, ("ff7cc0", "ffe04a", "a6f04a")[i], squeeze=False)
    L([(0, 0), (0.5, 0), (0.42, 0.35), (0, 0.55)], (0.98, -0.4, 3.05), STEEL)
    S((0.98, -0.4, 3.62), 0.08, GOLD)
    with posed((0, -0.4, 0.1), size=0.8):
        alien("cubo", "corallo", "gola", (1.75, -1.4, 1.1, "presa"), (-1.2, -1.5, 1.7, "presa"), legs=None, look=(0.3, -1, 0.3), pattern=hoops("arancio", 5))
    for s in (-1, 1):
        T([(s * 1.25, -1.0, 2.75, 0.22), (s * 1.45, -1.05, 1.8, 0.25), (s * 1.2, -1.0, 1.0, 0.2), (s * 1.5, -1.05, 0.25, 0.28)], "b98aff", squash=0.5)
    pack_tube((1.4, -1.85, 1.55), (0, -40, 0), 0.6, "4fe6d2")
    for x, z, c in ((-1.7, 0.2, "ff7cc0"), (-2.2, 0.3, "ffe04a"), (2.0, 0.2, "a6f04a")):
        K((x, -1.9, z), (0.4, 0.2, 0.14), c, (0, 12 * x, 0), n=4)
    return shot(66, 2.35)


def card_70():
    """Bronrulauro col Bagaglio a Mano: si chiude. Prima o poi si chiude."""
    pista(70, color="2c1444")
    yield
    B((3.3, 1.7, 0.9), (0.1, -0.3, 0.45), "4fe6d2", bevel=0.16)
    B((3.3, 1.7, 0.6), (0.1, -0.25, 1.75), "4fe6d2", (0, 7, 0), bevel=0.16)
    for x in (-0.95, 1.1):
        B((0.16, 0.08, 0.5), (x, -1.2, 0.85), "fff0c0")
    rng = random.Random(7)
    for i, (x, c) in enumerate(((-1.35, "ff7cc0"), (-0.8, "ffd23a"), (-0.1, "ff8a4a"), (0.6, "a6f04a"), (1.2, "b98aff"))):
        T([(x, -0.9, 1.1, 0.26), (x + rng.uniform(-0.1, 0.1), -1.35, 1.0, 0.26), (x + rng.uniform(-0.15, 0.15), -1.5, 0.35 + rng.uniform(0, 0.25), 0.16)], c, squash=0.5, coat=0)
    T([(1.7, -0.3, 1.2, 0.25), (2.3, -0.4, 1.15, 0.22), (2.55, -0.45, 0.6, 0.18)], "ff5a7a", coat=0)
    with posed((0.0, -0.1, 1.95), (0, 6, 0), 0.86):
        alien("cubo", "viola", "denti", (1.75, -1.1, 0.3, "aperta"), (-1.75, -1.1, 0.35, "aperta"), legs=((-0.95, -1.35, 0.1), (0.95, -1.35, 0.1)), look=(0, -1, -0.5), open_=0.45, tilt=16, lift=0.3, pattern=hoops("rosa", 4.5), horns="molla")
    tears(((-1.75, -1.0, 4.3), (1.85, -1.0, 4.4), (-2.0, -1.0, 3.6)))
    return shot(62, 2.85)


def card_71():
    """Blaruldo del Gate Sbagliato: corre da ieri. Il tappeto pure."""
    gate("6", "3f8a9a", 71, rope=False, light="*ff5a6a", x=-1.2)
    yield
    K((0, 0, 0.35), (4.6, 1.3, 0.35), "8a86d8", n=6)
    B((9.0, 2.0, 0.1), (0, 0, 0.74), "3a3478")
    for i in range(5):
        arrow((-2.6 + i * 1.3, -1.35, 0.36), 0, 0.42, "*6af0c0")
    T([(-4, 1.1, 0.7, 0.08), (-4, 1.1, 2.0, 0.14), (4, 1.1, 2.0, 0.14)], "ff7a6a", 2)
    with posed((0.1, 0, 0.8), (0, -16, -14)):
        alien("cubo", "arancio", "urlo", (1.7, -1.3, 1.5, "presa"), (-1.7, -1.3, 2.4, "presa"), legs="corsa", look=(-0.6, -1, 0.1), pupil=0.3, pattern=spots("giallo"), horns="lunghe")
    tears(((1.6, -1.2, 4.6), (2.1, -1.2, 4.1), (1.95, -1.2, 5.0)))
    rush(((1.5, 2.6, 3.3), (1.7, 2.8, 2.7)))
    return shot(60, 2.9)


def card_72():
    """Buganocchio col Bagaglio a Mano: il bagaglio ha mangiato la mano. Era compresa."""
    nastro(72, "8a3a90")
    yield
    with posed((-0.45, -0.3, 0), (0, -5, 8), 1.55):
        beast_case("rosa")
    with posed((1.85, -0.4, 0), (0, 14, -12), 0.6):
        alien("goccia", "lime", "urlo", (1.4, -1.0, 3.6, "aperta"), (-1.5, -1.0, 2.6, "aperta"), look=(-0.8, -1, 0.5), pupil=0.24, open_=1.0, legs="salto")
    return shot(62, 2.75)


def card_73():
    """Zumfopone Venuto in Pace: il regalo è vivo, ma con garbo."""
    spazio("2e1240", 73, ((4.9, 1.0, 2.0, "4fe6d2", None),))
    moon("b98aff", 5, 73)
    yield
    with posed((-0.95, 0.5, 0), (0, -4, 10), 1.12):
        alien("cono", "turchese", "riso", (1.45, -1.7, 1.0, "aperta"), (-1.45, -1.5, 1.9, "aperta"), look=(0.5, -1, -0.4), open_=0.7, pattern=hoops("menta", 4.4))
    with posed((0.55, 0, -0.55)):
        B((1.9, 1.2, 1.15), (0.35, -1.9, 1.0), "ff7cc0", bevel=0.08)
        B((0.3, 1.24, 1.18), (0.35, -1.92, 1.0), "ffe04a", bevel=0.02)
        B((2.1, 1.35, 0.26), (0.3, -1.85, 2.2), "ff7cc0", (0, -16, 0))
        B((1.7, 0.1, 0.42), (0.35, -2.3, 1.78), "*1a1040", (0, -8, 0))
        for q in (-1, 1):
            T([(0.3, -1.85, 2.4, 0.1), (0.3 + q * 0.45, -1.9, 2.75, 0.2), (0.3 + q * 0.6, -1.9, 2.45, 0.08)], "ffe04a")
            k.eye((0.35 + q * 0.32, -2.38, 1.78 - q * 0.04), 0.17, (-0.4, -1, 0.5), None, pupil=0.5, iris="ff5a3a")
        T([(1.0, -2.3, 1.6, 0.2), (1.5, -2.5, 1.6, 0.18), (1.75, -2.5, 2.3, 0.13), (1.45, -2.5, 2.7, 0.05)], "a6f04a")
    return shot(66, 2.5)


def card_74():
    """Bronzzignac dell'Anello Sporco: "è di famiglia". Si sente."""
    moon("7a5ac8", 5, 74)
    sky("2a1040", 74, 26, 1)
    yield
    with posed((-1.3, -0.3, 0), (0, 4, 26), 0.86):
        alien("goccia", "turchese", "riso", (1.65, -1.2, 3.0, "presa"), (-0.9, -1.1, 1.3, "aperta"), legs=((-0.6, 0.4, 0.2), (0.7, -1.0, 0.14)), lift=0.4, look=(0.7, -1, 0.5), open_=0.6, pattern=belly())
    with posed((0.3, -1.6, 3.25), (62, 0, -8), 1.0):
        ringplane((0, 0, 0), 0.36, 0.6, "ffd23a", h=0.1)
        for a in (20, 100, 200, 300):
            q = math.radians(a)
            S((math.cos(q) * 0.5, math.sin(q) * 0.5, 0.05), (0.19, 0.14, 0.12), "7a5a34", (0, 0, a))
    S((0.3, -1.65, 3.98), (0.24, 0.2, 0.22), "8a9a4a")
    stink((0.35, -1.7, 4.3), 0.75)
    flies((0.2, -1.8, 4.2), ((-0.7, 0.1), (0.75, -0.2)))
    with posed((1.55, 0.0, 0), (0, 12, -16), 0.86):
        a = alien("pera", "rosa", "muso", (0.35, -1.55, 2.75, "presa"), (-1.35, -1.0, 1.5, "aperta"), look=(-0.7, -1, -0.1), open_=0.5, tilt=-12, legs="punte", pattern=spots("viola"))
        flower(a.top(0.4, -0.15) + V((0, -0.2, 0.15)), 0.7, "ffe04a", stem=0.1)
    heart((-1.75, -0.8, 5.0), 0.7, RED, (0, -14, 0))
    heart((-0.95, -0.8, 5.6), 0.45, "ff7cc0", (0, 12, 0))
    return shot(60, 2.8)


def card_75():
    """Zumlaldo il Sondatore: ha chiesto al cactus se fosse un cactus."""
    spazio("3a1430", 75, ((4.6, 10.0, 2.2, "ff8a5a", None),))
    moon("ff9a5a", 3, 75)
    yield
    with posed((-1.0, 0, 0), (0, -6, 10)):
        alien("cubo", "turchese", "urlo", (1.75, -1.5, 3.1, "punta"), (-1.7, -1.1, 3.1, "aperta"), legs="salto", look=(0.6, -1, 0.2), pupil=0.22, open_=1.0, horns="molla")
    cactus((1.75, -0.4, 0), 0.95)
    S((0.95, -1.9, 3.75), (0.3, 0.28, 0.3), "*ff4a6a")
    rays((0.95, -1.9, 3.75), (30, 70, 110, 150, -10, 190), 0.45, 0.8, "*ffe04a")
    tears(((-2.2, -1.2, 2.2), (-2.45, -1.2, 2.9), (0.0, -1.5, 4.5)))
    return shot(64, 2.7)


def card_76():
    """Gnotognac Senza Patente: contromano lo dicono gli altri."""
    corsia(76, ((4.8, 10.8, 1.4, "ff7cc0", None),), stripes=False)
    for x, z, s in ((-2.3, 7.8, 1.5), (1.8, 6.6, 1.3), (3.8, 3.4, 1.5), (-4.2, 1.2, 1.6), (2.4, -0.8, 1.3)):
        arrow((x, 6, z), 0, s, "-ffd23a")
    yield
    with posed((0, 0, 0.8), (0, 7, 0)):
        vacuum((0, 0, 0), size=1.55)
        T([(-1.6, 0, 1.0, 0.14), (-2.1, 0, 1.6, 0.13), (-1.7, -0.5, 2.7, 0.12)], "8a86d8")
        flame((1.7, 0, 0.95), (0, 90, 0), 0.95)
        with posed((0.0, 0, 0.75), size=0.9):
            a = alien("grigio", "corallo", "riso", (1.4, -1.2, 1.6, "aperta"), (-1.5, -1.0, 1.9, "presa"), legs=((-0.75, -1.1, 0.0), (0.7, -1.1, 0.0)), look=(-0.7, -1, 0.1), open_=0.7)
            shades(a.front(0, 3.95, 0.2), 0.9, (-28, 0, 0))
        T([(0.9, 0.3, 2.2, 0.16), (1.7, 0.2, 2.5, 0.2), (2.5, 0.1, 2.2, 0.06)], "ffe04a", squash=0.4)
    rush(((1.4, 2.6, 4.2), (1.6, 2.7, 3.7)))
    return shot(58, 2.9)


def card_77():
    """Plofobrax in Ritardo di 3 Anni Luce: tangenziale di Andromeda, ore diciotto."""
    corsia(77, ((-4.8, 11.5, 1.5, "ffa23c", None),), False)
    yield
    for x, y, z, s, c, r in ((-2.3, 6, 5.6, 0.75, "a6f04a", 8), (1.7, 7, 6.6, 0.7, "ff7a6a", -8), (2.7, 4, 4.0, 0.8, "4fe6d2", -6), (-2.9, 4, 2.9, 0.8, "ffd23a", 6)):
        saucer((x, y, z), (0, r, 0), s, c, patches=False)
        for q in (-0.5, 0.5):
            S((x + q, y - 1.9 * s, z - 0.05), 0.14, "*ff3a4a")
    saucer((0, 0, 1.2), (6, 4, 0), 1.08, "b98aff", dome=None, wide=2.35)
    with posed((0, -0.1, 1.45), (0, 4, 0), 0.82):
        alien("bruco", "rosa", "urlo", (1.75, -1.2, 3.8, "aperta"), (-0.95, -1.7, 0.95, "presa"), legs=None, look=(0.2, -1, 0.5), pattern=hoops("viola", 5), open_=0.75, tilt=18, horns="due")
    wheel_((-0.75, -1.75, 2.05), (-30, 0, 0), 0.75)
    # il clacson
    with posed((-1.75, -1.6, 2.2), (0, -60, 0), 0.8):
        S((0, 0, 0), 0.26, RED)
        L([(0.09, 0.2), (0.12, 0.7), (0.42, 1.15), (0.36, 1.15), (0.06, 0.7), (0.09, 0.2)], (0, 0, 0), GOLD)
    rays((-2.6, -1.6, 2.75), (120, 150, 180), 0.25, 0.55, "*fff04a")
    smoke((2.4, 0.3, 0.4), 0.8, "7a72b8")
    return shot(58, 2.95)


def card_78():
    """Plotodorso col Bagaglio a Mano: uno per mano. Il regolamento non dice quante mani."""
    gate("8", "7a5af0", 78, light="*ff7cc0", rope=False)
    yield
    beast([((0, 0, 3.7), (1.4, 1.15, 1.35)), ((0, 0, 2.5), (0.95, 0.85, 0.65))],
          [[(s * 0.5, 0, 2.4, 0.36), (s * x * 0.7, -0.5, z0, 0.27), (s * x, -0.95, z1, 0.2)] for s in (-1, 1) for x, z0, z1 in ((2.05, 3.0, 4.5), (2.15, 2.0, 2.45), (0.85, 1.1, 0.35))] + [[(0, 0, 2.2, 0.4), (0.1, -0.6, 1.4, 0.3), (0, -1.2, 1.55, 0.2)]], "arancio",
          ((-0.55, 3.75, 0.45), (0.55, 3.75, 0.45)), ("sorriso", 0, 2.95, 0.55, 0.14), (), lambda p, n: "ffd8a0" if n.z < -0.35 and p.z < 2.6 else None, look=(0.2, -1, 0.1), open_=0.6, iris="7a3af0")
    for x, z, c, s in ((-2.05, 3.05, "4fe6d2", 0.68), (2.05, 3.05, "ff7cc0", 0.68), (-2.15, 1.0, "ffd23a", 0.72), (2.15, 1.0, "a6f04a", 0.72), (0, 0.1, "b98aff", 0.78)):
        suitcase((x, -1.2, z), (0, 4 * (x > 0) - 2, 0), s, c)
    with posed((0, 0, 4.95), (0, -8, 0)):
        L([(0, 0), (0.95, 0), (0.95, 0.1), (0.62, 0.14), (0.56, 0.6), (0, 0.66)], (0, 0, -0.1), "8a5ad0")
    return shot(58, 2.75)


def card_79():
    """Tanetto il Sondatore: l'asteroide ha tre carie e molta pazienza."""
    spazio("142a4e", 79, ((-5.4, 11.2, 1.3, "ff7cc0", None),))
    yield
    _whites("ff5a3a")
    s = beast([((0, 0.3, 2.9), (2.45, 1.7, 2.5)), ((-1.6, 0.2, 4.2), (0.9, 0.8, 0.8)), ((1.7, 0.2, 1.4), (0.8, 0.8, 0.8)), ((1.5, 0.3, 4.4), (0.7, 0.7, 0.6))], [], "lilla", ((-0.85, 4.6, 0.5), (0.85, 4.65, 0.42)), ("grande", 0, 2.35, 1.65, 1.25), (), spots("viola", 1.1, 5, 0.25), look=(0, -1, -0.8), open_=0.7, tilt=-14, iris="ff5a3a", shine=0.0)
    for x, z, r in ((1.6, 3.7, 0.3), (-1.75, 1.6, 0.35), (-1.6, 4.35, 0.25)):
        hoop(s.front(x, z, 0.0), r, 0.06, "e0c4ff", (90, 0, x * 18))
    with posed((0.15, -1.45, 1.3), (0, 0, -10), 0.44):
        astro("bianco", "turchese", "riso", (1.6, -1.3, 3.6, "presa"), (-1.6, -1.3, 2.0, "presa"), legs="largo", look=(0.5, -1, 0.5))
        T([(1.55, -1.6, 3.3, 0.13), (1.75, -1.6, 4.7, 0.09)], STEEL, 2)
        S((-1.6, -1.7, 2.35), 0.26, "*ffe9a0")
        lens_((-1.65, -1.7, 2.6), 0.5, handle=(0.2, -1))
    rays((0.95, -2.2, 3.45), (45, 90, 0, 135), 0.18, 0.42, "*fff04a", 0.04)
    for x, y in ((-0.75, 3.35), (0.35, 3.45)):
        S((x, s.front(x, y).y + 0.05, y - 0.02), (0.1, 0.12, 0.1), "-1a1040")
    return shot(64, 2.9)


def card_80():
    """Frogaffo del Gate Sbagliato: Anelli di Saturno, diceva. Sono al miele."""
    k._flat[("fbf7ee", 1.0, 0.0)] = vivid("e6ebff", 1.0, 0.22)
    ground("7a3a5a", far=8)
    B((30, 0.4, 18), (0, 8, 9), "-3a3a98")
    for x in (-4, 0, 4):
        B((0.12, 0.1, 18), (x, 7.7, 9), "*4a4ab8")
    K((3.0, 5.5, 2.6), (1.4, 0.8, 2.6), "-ffa23c", n=7)
    hoop((2.8, 4.6, 3.2), 0.7, 0.28, "-ffe04a", (90, 0, 0))
    yield
    L([(0, 0), (1.4, 0), (1.4, 0.2), (2.4, 1.2), (2.9, 2.3), (2.7, 2.3), (0, 1.8)], (0, -0.2, 0), "4f9aff", coat=0.9)
    L([(0, 0), (2.72, 0), (2.72, 0.05), (0, 0.08)], (0, -0.2, 1.95), "e6ebff")
    with posed((-0.2, -0.3, 1.45), (0, -5, 0), 0.88):
        alien("goccia", "lime", "oh", (1.5, -1.3, 2.7, "aperta"), (-1.55, -1.3, 1.5, "aperta"), legs=None, look=(0.7, -1, 0.8), open_=1.0, pupil=0.28, pattern=belly("e8ffc0"))
        T([(math.cos(i * math.tau / 24) * 1.45, math.sin(i * math.tau / 24) * 1.2, 0.85, 0.34) for i in range(25)], "ffb84a", 3, 14, coat=0.7)
    for x, y, c, r in ((-1.75, -1.6, "ff7cc0", 20), (1.3, -1.9, "a6f04a", -20), (-0.6, -2.2, "ffb84a", 0), (1.9, -0.8, "b98aff", 30), (-2.1, -0.5, "ffe04a", -30)):
        hoop((x, y, 2.12), 0.32, 0.15, c, (24, r, 0))
    for x, z, c, r in ((-2.35, 2.35, "ff7cc0", 60), (2.2, 2.3, "a6f04a", -50)):
        hoop((x, -1.3, z), 0.34, 0.16, c, (75, r, 0))
    # il cucchiaio del padrone di casa
    S((1.45, -0.9, 5.0), (0.78, 0.28, 1.0), STEEL, (0, 24, 0), coat=0.9)
    T([(1.85, -0.9, 5.85, 0.17), (2.9, -0.9, 8.2, 0.15)], STEEL, 2, coat=0.9)
    for s in (-1, 1):
        tears(((0.9 + s * 0.3, -1.2, 3.75 + s * 0.15),), 1.2, "e6ebff")
    return shot(58, 3.1)


def card_81():
    """Cicnepone dell'Anello Sporco: lo sporco dà quel fruscio che ai vinili manca."""
    citta(81, "2a1050", "5a3aa0")
    yield
    with posed((0, 0.2, 0.9)):
        alien("polpo", "viola", "riso", (1.45, -1.7, 1.15, "aperta"), (-1.85, -0.7, 3.4, "punta"), legs=None, look=(0.3, -1, 0.1), open_=0.5, pattern=spots("rosa"))
        T([(-1.45, -0.1, 2.5, 0.12), (-1.05, -0.1, 3.75, 0.12), (0, -0.1, 4.05, 0.13), (1.05, -0.1, 3.75, 0.12), (1.45, -0.1, 2.5, 0.12)], "ffe04a")
        for s in (-1, 1):
            K((s * 1.5, -0.15, 2.35), (0.26, 0.42, 0.48), "ff5a7a", n=3)
    K((0, -1.0, 0.75), (2.6, 0.95, 0.75), "5a4ad8", n=6)
    for i in range(6):
        for j in range(1 + (i * 5 + 2) % 4):
            B((0.5, 0.06, 0.16), (-1.5 + i * 0.6, -1.98, 0.3 + j * 0.24), ("*6af0a0", "*6af0a0", "*ffe04a", "*ff5a6a")[j], bevel=0.01)
    with posed((0.1, -1.05, 1.85), (24, 0, 0)):
        S((0, 0, 0), (0.62, 0.62, 0.55), "ffa23c")
        ringplane((0, 0, 0), 0.8, 1.6, "4fe6d2", h=0.05)
        ringplane((0, 0, 0.01), 1.12, 1.18, "2a8a9a", h=0.06)
        grime(1.25, 0.06, 6, 7, "7a4a34")
    T([(2.2, -0.9, 1.5, 0.12), (2.2, -1.2, 2.5, 0.08), (1.35, -1.9, 1.95, 0.07)], STEEL)
    for x, z, c in ((-2.0, 5.6, "*8ff0ff"), (1.9, 5.3, "*ff8ad0"), (2.25, 3.9, "*ffe04a")):
        S((x, -0.8, z), (0.2, 0.08, 0.15), c, (0, -20, 0))
        T([(x + 0.17, -0.8, z + 0.03, 0.04), (x + 0.17, -0.8, z + 0.75, 0.04), (x + 0.5, -0.8, z + 0.55, 0.05)], c, 2, 8)
    return shot(60, 2.85)


def card_82():
    """Plonedorso in Ritardo di 3 Anni Luce: il motore era un optional. I pedali di serie."""
    spazio("2c1444", 82, ((5.2, 1.2, 1.9, "4f9aff", "*8ff0ff"),))
    yield
    with posed((0.1, 0.3, 2.0), (0, 78, 0), 1.15):
        rocket((0, 0, -1.9), color="a6f04a", fin="ff7cc0", fire=False)
    with posed((-0.45, -0.25, 2.55), (0, 14, 8), 0.78):
        alien("cubo", "arancio", "denti", (1.75, -1.0, 1.35, "presa"), (1.15, -1.5, 1.2, "presa"), legs=((-0.75, -1.45, -1.55), (0.85, -1.45, -0.85)), look=(0.8, -1, 0.1), open_=0.6, tilt=14, pattern=spots("giallo"), horns="molla")
    wheel_((1.05, -1.4, 3.3), (0, 0, 20), 0.6, "ff5a6a")
    # pedali e catena
    hoop((-0.35, -1.25, 1.35), 0.5, 0.1, GOLD, (90, 0, 0))
    for i in range(10):
        a = i * math.tau / 10
        S((-0.35 + math.cos(a) * 0.58, -1.25, 1.35 + math.sin(a) * 0.58), 0.08, GOLD)
    T([(-0.75, -1.55, 1.05, 0.08), (0.05, -1.55, 1.65, 0.08)], STEEL, 2)
    # l'elica in coda
    for a in (20, 140, 260):
        q = math.radians(a)
        S((-2.25, 0.2 + math.cos(q) * 0.2, 2.05 + math.sin(q) * 0.6), (0.1, 0.25, 0.55), "ffd23a", (math.cos(q) * 60, 0, 0))
    rush(((-2.7, -2.2, 3.2), (-2.9, -2.3, 1.0)))
    tears(((-1.75, -1.2, 5.2), (-2.05, -1.2, 4.6), (-1.55, -1.2, 5.75)))
    return shot(58, 2.95)


def card_83():
    """Sgrabignac del Gate Sbagliato: uscita per taglie piccole. L'ha indossata."""
    gate("83", "7a4ac8", 83, rope=False)
    yield
    with posed((0, 0.15, 0), size=1.0):
        alien("pera", "corallo", "denti", (1.95, -1.1, 3.4, "aperta"), (-1.95, -1.1, 1.5, "aperta"), legs="corsa", look=(0.5, -1, 0.2), open_=0.8, pattern=spots("rosa"), lift=0.8, horns="due")
    with posed((0, -0.35, 1.05), (0, -7, 0)):
        for x in (-1.32, 1.32):
            B((0.36, 1.9, 1.9), (x, 0.3, 0.7), "ffd23a", bevel=0.08)
        for z in (-0.2, 1.65):
            B((3.0, 1.9, 0.34), (0, 0.3, z), "ffd23a", bevel=0.08)
        B((0.95, 0.2, 0.6), (0, -0.78, 1.68), "*171340", bevel=0.05)
        digits((0, -0.92, 1.68), "3", 0.45)
        B((1.2, 0.12, 1.5), (-1.75, -0.95, 0.7), "c8b0ff", (0, 0, 62))
        S((-1.95, -1.4, 0.7), 0.1, GOLD)
    for x, z, r in ((1.95, 0.6, 30), (-1.7, 0.4, -20)):
        B((0.5, 0.3, 0.3), (x, -1.2, z), "8a5ad0", (r, r, 0))
    return shot(64, 2.75)


def card_84():
    """Patfodorso il Clandestino: due biglietti ridotti, un impermeabile intero."""
    gate("4", "3f7ac8", 84)
    yield
    # sotto c'è il fratello, che regge
    k.body("impermeabile", [((0, 0.05, 1.9), (1.25, 0.95, 1.75), (0, 0, 0), 4, 2.6, 0.42)], [[(-0.7, 0, 3.0, 0.38), (-1.5, -0.6, 2.4, 0.33), (-1.75, -1.2, 2.7, 0.33)], [(0.7, 0, 3.0, 0.38), (1.5, -0.6, 2.4, 0.33), (1.7, -1.2, 2.9, 0.33)]],
           lambda p, n: k.rgb("7a4a28") if abs(p.x) < 0.05 and n.y < 0 and p.z > 2.0 or abs(p.z - 2.15) < 0.12 and abs(p.x) < 1.3 and p.y > -1.0 else k.mix(k.rgb("a8683a"), k.rgb("f0b86a"), k.step(-0.6, 0.4, n.z + 0.2)), k.skin("impermeabile", line="ffc88a"))
    with posed((0, 0.0, 2.55), size=0.86):
        a = alien("palla", "azzurro", "riso", None, None, legs=None, look=(0.4, -1, 0), open_=0.65)
        L([(0, 0), (1.5, 0.02), (1.5, 0.14), (0.9, 0.12), (0.82, 0.75), (0.4, 0.85), (0, 0.78)], a.top(0, -0.3), "8a5ad0", (4, -5, 0))
        for q in (-1, 1):
            T([(0, -1.45, 1.22, 0.1), (q * 0.35, -1.5, 1.32, 0.15), (q * 0.75, -1.35, 1.2, 0.04)], "5a3420")
    for q in (-1, 1):
        S((q * 1.75, -1.4, 2.95 if q > 0 else 2.75), 0.3, "86b4ff")
        S((q * 0.5, -0.5, 0.2), (0.38, 0.55, 0.22), "ff7cc0")
    # l'altro spia dal bottone
    _whites("ff5a3a")
    k.lids(*monsters.COLORS["rosa"])
    disk((0, -0.92, 1.2), 0.62, "ff7cc0", (90, 0, 0), 0.12)
    for q in (-1, 1):
        k.eye((q * 0.25, -1.12, 1.25), 0.23, (0.4 * q, -1, 0.5), k.skin("palpebra"), 0.95, iris="ff5a3a", pupil=0.3)
    sheet((1.75, -1.75, 3.5), (0, 8, 0), 0.8, mark="razzo")
    suitcase((-1.8, -1.45, 1.0), (0, 0, 0), 0.7, "4fe6d2")
    return shot(58, 3.05)


def card_85():
    """Spegatto il Clandestino: l'oblò era un oblò e non una porta."""
    spazio("2c1040", 85, ((-5.6, 11.4, 1.3, "ffd23a", None),))
    K((3.2, 3.2, 3.0), (4.6, 2.2, 9), "-ff7a6a", n=6)
    for z in (-2.2, 0.2, 6.2, 8.6):
        B((9.4, 0.1, 0.12), (3.2, 0.98, z), "-ffb0a0")
        for i in range(8):
            S((-0.9 + i * 0.75, 0.95, z + 0.35), 0.08, "-ffd0c0")
    disk((2.2, 1.0, 7.4), 0.8, "*14103c", (90, 0, 0), 0.1)
    yield
    hoop((0.35, 0.7, 3.15), 1.45, 0.24, GOLD, (90, 0, 0))
    disk((0.35, 0.95, 3.15), 1.4, "*14103c", (90, 0, 0), 0.05)
    beast([((0.35, 0.4, 3.1), (1.35, 0.8, 1.35)), ((0.0, -0.9, 3.3), (1.25, 1.1, 1.15))], [[(0.35, 0.4, 3.1, 1.2), (0.0, -0.9, 3.3, 1.05)], [(-0.3, -1.0, 4.2, 0.3), (-0.5, -1.0, 4.9, 0.05)], [(0.3, -1.0, 4.2, 0.3), (0.6, -1.0, 4.9, 0.05)]], "menta",
          ((-0.45, 3.65, 0.42), (0.45, 3.65, 0.42)), ("grande", 0, 2.75, 0.6, 0.32), (((2.2, -1.7, 2.3), "aperta", (1.0, -0.6, 2.7)), ((-2.0, -1.7, 2.1), "aperta", (-0.9, -0.8, 2.7))), spots("turchese"), look=(-0.2, -1, -0.8), iris="7a3af0", pupil=0.25, open_=0.95)
    tears(((-1.6, -1.7, 4.0), (1.7, -1.7, 4.2)))
    rays((0.35, 0.3, 3.15), (35, 60, 90, 120, 145), 1.85, 2.3, "*ffb04a")
    return shot(62, 2.9)


def card_86():
    """Trurulauro in Ritardo di 3 Anni Luce: pizza in trenta minuti luce. Quasi."""
    citta(86, "12264a", "3a5aa8")
    yield
    with posed((-0.1, 0, 0), (0, -4, 8), 0.94):
        a = alien("grigio", "turchese", "riso", (1.75, -1.5, 1.2, "aperta"), (-1.65, -0.9, 3.0, "aperta"), look=(0.2, -1, 0), open_=0.7, suit=("ff5a6a", "ffe04a"))
        L([(1.25, 0), (1.32, 0.05), (1.2, 0.45), (0.75, 0.85), (0, 1.0)], a.top(0, 0.1) + V((0, 0, -0.35)), "ff5a6a")
        S(a.top(0, 0.1) + V((0, -1.25, -0.25)), (0.8, 0.5, 0.09), "ff5a6a")
    # la pizza surgelata
    with posed((0.75, -1.95, 1.4), (14, 6, 0), 0.9):
        B((2.3, 1.5, 0.22), (0, 0, 0), "e0b070")
        disk((0, 0.0, 0.1), 0.8, "ffb84a", (0, 0, 0), 0.12)
        disk((0, 0.0, 0.2), 0.66, "ff6a4a", (0, 0, 0), 0.06)
        for x, y in ((-0.3, -0.15), (0.25, 0.2), (0.3, -0.3), (-0.2, 0.3)):
            S((x, y, 0.28), (0.15, 0.15, 0.05), "ffe9a0")
        for i, h in enumerate((0.55, 0.85, 0.45, 0.75, 0.95, 0.5)):
            L([(0, -h), (0.11, 0), (0, 0.04)], (-1.0 + i * 0.4, -0.76, -0.1), "*a8ecff", seg=8)
        for s, h in ((-1, 0.8), (1, 0.6)):
            K((s * 0.7, 0.2, 0.3), (0.3, 0.3, 0.24), "9ae0ff", (0, 20 * s, 20), n=6)
    cobweb((-2.5, -0.6, 5.6), 0.9)
    for i in range(6):
        S((-2.3 + i * 0.95, -1.5, 5.9 - (i * 7 % 4) * 0.45), 0.06, "*e8f8ff")
    return shot(62, 2.8)


def card_87():
    """Buzzitto dell'Anello Sporco: lavati e stesi. Col vento solare asciugano in tre secoli."""
    spazio("10283c", 87, ((5.0, 0.6, 2.2, "ff9a5a", None), (-5.4, 11.0, 1.3, "ff7cc0", None)))
    yield
    asteroid((-2.35, 0.8, 5.4), 0.85, "9a86c8", 2)
    asteroid((2.45, 0.8, 5.6), 0.8, "9a86c8", 5)
    T([(-1.9, 0.2, 5.25, 0.05), (0, 0, 4.75, 0.05), (2.0, 0.2, 5.4, 0.05)], "f2f4ff", 10)
    for x, z, c, r in ((-1.15, 4.0, "ff7cc0", 8), (0.15, 3.85, "ffd23a", -6), (1.35, 4.05, "4fe6d2", 10)):
        with posed((x, -0.05, z), (78, r, 0)):
            ringplane((0, 0, 0), 0.4, 0.68, c, h=0.06)
        B((0.13, 0.2, 0.42), (x, -0.1, z + 0.75), "ff8a4a", bevel=0.03)
        tears(((x + 0.15, -0.3, z - 1.05),), 0.8)
    asteroid((-0.1, 0.4, -0.75), 1.5, "7a8ac8", 8)
    with posed((-0.35, -0.3, 0.35), (0, -6, 0), 0.68):
        alien("grigio", "corallo", "riso", (1.75, -1.1, 3.6, "presa"), (-1.65, -1.2, 1.7, "aperta"), look=(0.4, -1, 0.9), open_=0.65, suit=("4f9aff", "ffe04a"))
    with posed((0.9, -1.1, 2.75), (70, -20, 0)):
        ringplane((0, 0, 0), 0.36, 0.62, "a6f04a", h=0.06)
    B((1.2, 0.8, 0.6), (1.35, -1.0, 0.5), "ffb070", (0, -8, 0), bevel=0.1)
    for x in (1.05, 1.5):
        hoop((x, -1.0, 0.9), 0.32, 0.1, "b98aff" if x < 1.2 else "ff8a4a", (70, 20, 0))
    return shot(60, 2.85)


def card_88():
    """Blafozilla Venuto in Pace: conosce tre canzoni. Due sono allarmi antincendio."""
    spazio("101c4c", 88, ((4.7, 9.8, 2.1, "ff8a5a", "*b98aff"),))
    moon("7a6ae0", 5, 88)
    yield
    asteroid((-0.55, 0.5, 0.45), 1.0, "a87ab0", 3)
    with posed((-0.6, 0, 0.55), (0, -5, 0)):
        alien("palla", "arancio", "gola", (1.0, -1.85, 1.1, "aperta"), (-1.75, -1.6, 1.9, "presa"), legs="seduto", open_="dorme", pattern=spots("giallo"), horns="lunghe", lift=0.35)
        with posed((0.15, -1.75, 1.15), (0, 62, 0), 0.9):
            K((0, 0, -0.75), (0.62, 0.16, 0.6), "ffc04a", n=2.2)
            K((0, 0, 0.0), (0.46, 0.15, 0.45), "ffc04a", n=2.2)
            disk((0, -0.12, -0.35), 0.22, "-2a1040", (90, 0, 0))
            B((0.2, 0.14, 2.0), (0, -0.02, 1.2), "8a5a3c")
            for q in (-0.06, 0, 0.06):
                T([(q, -0.2, -0.9, 0.012), (q, -0.14, 2.1, 0.012)], "*ffffff", 2, 5)
            B((0.32, 0.16, 0.42), (0, 0, 2.35), "8a5a3c")
    for a in (0, 60, 120):
        with posed((1.65, -1.7, 0.12), (0, 0, a)):
            T([(-0.6, 0, 0, 0.13), (0.6, 0, 0.05, 0.13)], "a86a4a", 2)
    flame((1.65, -1.7, 0.1), size=0.85)
    for x, z, s in ((-1.7, 5.0, 0.8), (1.2, 4.3, 0.9), (2.1, 5.2, 0.7)):
        t = empty((x, -0.6, z), (0, 10, 0), s)
        for q in (0, 0.45):
            S((q, 0, 0), (0.17, 0.08, 0.13), "*8ff0ff", parent=t)
            T([(q + 0.14, 0, 0, 0.035), (q + 0.14, 0, 0.6, 0.035)], "*8ff0ff", 2, 6, t)
        B((0.5, 0.07, 0.13), (0.36, 0, 0.6), "*8ff0ff", parent=t, bevel=0.01)
    return shot(64, 2.8)


def card_89():
    """Spembamino del Volo Cancellato: il biglietto non era rimborsabile. Volabile sì."""
    spazio("2c1238", 89, ((4.8, 10.8, 1.6, "4fe6d2", "*ff7cc0"), (-6.0, -0.5, 2.0, "ffa23c", None)))
    yield
    with posed((0.1, 0, 1.2), (0, -13, 0), 1.0):
        poly([(-2.5, -0.9, 0.35), (2.2, -1.1, 0.75), (2.3, 0.2, 0.15)], "f2f4ff", 0.06)
        poly([(-2.5, -0.9, 0.35), (2.2, 1.6, 0.9), (2.3, 0.2, 0.15)], "c8d0ff", 0.06)
        poly([(-2.5, -0.95, 0.3), (2.3, 0.0, 0.15), (2.0, -0.3, -0.85)], "a8b4f0", 0.06)
        for i in range(3):
            T([(-0.4 + i * 0.75, -1.12, 0.42 + i * 0.06, 0.05), (0.0 + i * 0.75, -1.15, 0.46 + i * 0.06, 0.05)], "*ff5a8a", 2, 6)
        with posed((0.35, -0.2, 0.45), (0, 8, 14), 0.82):
            alien("bruco", "viola", "riso", (1.6, -1.1, 3.0, "aperta"), (-1.4, -1.4, 1.2, "presa"), legs=None, look=(-0.6, -1, 0), pattern=hoops("rosa", 5), horns="molla")
            T([(-0.7, -0.6, 2.2, 0.22), (0, -0.95, 2.15, 0.22), (0.7, -0.4, 2.25, 0.22), (1.6, 0.2, 2.5, 0.24), (2.4, 0.2, 2.2, 0.06)], "ffe04a", squash=0.6)
    rush(((1.6, 2.7, 3.9), (1.9, 2.8, 0.9), (1.3, 2.4, 0.2)))
    return shot(62, 2.75)


def card_90():
    """Gnototto in Ritardo di 3 Anni Luce: il tassametro è partito tre anni luce fa."""
    corsia(90, ((-4.8, 10.6, 1.6, "ff7cc0", "*8ff0ff"),))
    yield
    saucer((0, 0.2, 0.55), (6, 0, 0), 1.12, "ffd23a", "ff8a4a", None, wide=2.35, bulbs=("*f2f4ff", "*2a2060"))
    with posed((-0.95, 0.1, 0.9), (0, -4, 8), 0.78):
        robot("scatola", "arancio", "riso", (1.0, -1.7, 0.85, "presa"), (-1.45, -0.9, 2.2, "punta"), legs=None, look=(0.7, -1, 0), screen="1c1c5c", trim="ffe04a")
    wheel_((-0.55, -1.55, 1.5), (-20, 0, 0), 0.62, "5a5ae0")
    with posed((1.35, 0.3, 0.75), (0, 26, -8), 0.72):
        alien("goccia", "menta", "gola", (1.35, -1.0, 0.7, "aperta"), (-1.1, -1.3, 0.8, "aperta"), legs=None, look=(0.5, -1, 0.9), pupil=0.18, open_=1.0, pattern=belly("e8fff4"))
    # il tassametro
    B((3.0, 0.5, 1.15), (0.1, 0.4, 5.0), "7a5af0", bevel=0.12)
    B((2.7, 0.3, 0.85), (0.1, 0.2, 5.0), "*120e34", bevel=0.05)
    digits((0.1, 0.0, 5.0), "999999", 0.62, "*ff5a5a")
    T([(-0.9, 0.5, 4.5, 0.07), (-1.1, 0.6, 3.6, 0.07)], STEEL, 2)
    rays((0.1, 0, 5.0), (50, 75, 105, 130), 1.15, 1.45, "*fff04a")
    for x, z in ((2.1, 4.1), (2.35, 3.4)):
        coin((x, -1.0, z), 0.24, (90, 20, 0))
    return shot(60, 2.95)


def card_91():
    """Ciclauro Venuto in Pace: il fiore è piccolo. Il pensiero no, e nemmeno lui."""
    spazio("2a103c", 91, ((-5.2, 11.0, 1.4, "4fe6d2", "*ffd23a"),))
    moon("6a8ae0", 5, 91)
    yield
    with posed((0.45, 0.9, -0.3), (0, -5, 0), 1.32):
        alien("goccia", "viola", "riso", (1.55, -1.2, 1.4, "aperta"), (-0.85, -1.9, 1.35, "presa"), look=(-0.6, -1, -0.8), eyes=1, legs="piedi", pattern=spots("rosa", 1.2), open_=0.75, horns="tre")
    flower((-0.85, -1.95, 2.35), 0.62, "ffe04a", (0, -8, 0), 1.0)
    with posed((-1.75, -1.9, 0), (0, 0, 24), 0.4):
        astro("bianco", "arancio", "oh", (1.6, -1.2, 3.4, "aperta"), (-1.6, -1.2, 3.4, "aperta"), legs="punte", look=(0.7, -1, 1.0), pupil=0.25)
    return shot(62, 2.95)


def card_92():
    """Talarello dell'Anello Sporco: raccolta differenziata. Ha differenziato anche i piedi."""
    anello(92, "8a6af0", "c8b0ff", "4fe6d2", color="14204a")
    yield
    with posed((0.1, -0.2, 1.35), (0, 38, 0), 0.9):
        alien("fagiolo", "arancio", "gola", (1.5, -1.1, 3.3, "aperta"), (-1.6, -1.0, 3.0, "aperta"), legs=((-1.2, -1.0, 0.3), (0.35, -1.3, -0.35)), look=(-0.3, -1, 0.2), pupil=0.24, open_=1.0, pattern=hoops("giallo", 4.5), suit=None)
    banana((-0.85, -1.6, 0.05), 1.1, (0, 0, 10), True)
    rush(((-2.3, -1.2, 0.35), (-2.5, -1.5, 0.7)))
    with posed((-1.75, -0.6, 4.2), (0, -130, 0), 0.72):
        L([(0, 0), (0.6, 0), (0.75, 1.3), (0.65, 1.3), (0.5, 0.1), (0, 0.1)], (0, 0, 0), "7a8aff")
        hoop((0, 0, 1.3), 0.72, 0.09, "b4c4e8")
    for x, z, c, r in ((-0.6, 5.3, "ff7cc0", 30), (0.4, 5.75, "a6f04a", -30), (2.0, 5.2, "ffe04a", 60)):
        pack_tube((x, -1.0, z), (0, r, 0), 0.42, c, squeeze=False)
    S((-1.0, -1.0, 2.9), (0.24, 0.2, 0.28), RED)
    T([(-1.0, -1.0, 3.15, 0.04), (-0.92, -1.0, 3.35, 0.03)], "4fd07a", 2)
    S((-2.1, -1.0, 2.6), (0.3, 0.2, 0.22), "c8a070", (0, 20, 0))
    return shot(58, 2.75)


def card_93():
    """Gnorurello col Bagaglio a Mano: niente da dichiarare. Lo schermo sì."""
    nastro(93, "3a5ab0")
    yield
    with posed((-1.65, 0.2, 0), (0, -3, 10), 0.8):
        alien("grigio", "viola", "boh", (1.3, -1.1, 1.3, "aperta"), (-1.4, -1.0, 1.3, "aperta"), look=(0.8, -1, 0.3), horns="lunghe", open_=0.85)
    B((3.5, 0.5, 4.3), (1.25, -1.0, 2.75), "7a8aff", bevel=0.2)
    B((3.0, 0.3, 3.8), (1.25, -1.22, 2.75), "*0c1c3a", bevel=0.12)
    g = "*6af0c0"
    # la radiografia: valigia con dentro paperella, osso, gallina finta e un altro alieno
    for a, b in (((-0.05, 1.25), (2.55, 1.25)), ((2.55, 1.25), (2.55, 3.85)), ((2.55, 3.85), (-0.05, 3.85)), ((-0.05, 3.85), (-0.05, 1.25)), ((0.85, 3.85), (0.85, 4.3)), ((0.85, 4.3), (1.65, 4.3)), ((1.65, 4.3), (1.65, 3.85))):
        T([(a[0], -1.42, a[1], 0.05), (b[0], -1.42, b[1], 0.05)], g, 2, 6)
    S((1.7, -1.42, 2.95), (0.52, 0.04, 0.45), "*2a8a7a")
    for q in (-1, 1):
        S((1.7 + q * 0.2, -1.46, 2.98), (0.14, 0.04, 0.19), "*0c1c3a")
        T([(1.7 + q * 0.2, -1.42, 3.35, 0.03), (1.7 + q * 0.3, -1.42, 3.62, 0.03)], g, 2, 6)
    for i in range(4):
        T([(1.7 - 0.3 + 0.04 * i, -1.44, 2.35 - i * 0.2, 0.035), (1.7, -1.46, 2.42 - i * 0.2, 0.045), (1.7 + 0.3 - 0.04 * i, -1.44, 2.35 - i * 0.2, 0.035)], g, 4, 6)
    T([(1.7, -1.42, 2.55, 0.04), (1.7, -1.42, 1.6, 0.04)], g, 2, 6)
    for q in ((0.5, 1.75, 0.3, 0.2), (0.3, 2.02, 0.17, 0.17)):
        S((q[0], -1.42, q[1]), (q[2], 0.04, q[3]), "*ffb84a")
    S((0.1, -1.42, 2.0), (0.1, 0.04, 0.05), "*ff6a4a")
    T([(0.25, -1.42, 2.75, 0.06), (0.75, -1.42, 3.35, 0.06)], "*8ff0ff", 2, 8)
    for x, z in ((0.18, 2.78), (0.28, 2.66), (0.7, 3.44), (0.82, 3.33)):
        S((x, -1.42, z), (0.1, 0.04, 0.1), "*8ff0ff")
    siren((1.25, -1.0, 4.95), 0.9, "*ff3a5a")
    rays((1.25, -1.2, 5.3), (30, 60, 120, 150), 0.5, 0.85, "*ff5a6a")
    return shot(62, 2.85)


def card_94():
    """Patlauro col Bagaglio a Mano: ha preso un pensierino per la mamma. Con tre lune."""
    terminal(94, (("1115", "o"), ("1230", "x")), "5a3a98", False)
    yield
    with posed((-1.75, 0.0, 0), (0, -2, 8), 0.86):
        alien("goccia", "rosa", "riso", (1.65, -1.3, 2.3, "presa"), (1.0, -1.7, 1.9, "presa"), legs="corsa", look=(0.6, -1, 0.1), pattern=belly(), open_=0.65)
    B((3.0, 1.7, 0.18), (1.15, -0.3, 0.55), "b4c4e8")
    T([(-0.1, -0.9, 0.6, 0.08), (-0.35, -1.0, 2.3, 0.08)], "b4c4e8", 2)
    T([(-0.35, -1.25, 2.3, 0.09), (-0.35, 0.4, 2.3, 0.09)], "ff5a6a", 2)
    for x in (0.0, 2.3):
        disk((x, -1.1, 0.28), 0.28, "5a5ab0", (90, 0, 0), 0.16)
    globe((1.3, -0.3, 2.15), 1.42, "4f9aff", None, "*ffd23a", (20, 16, 0), inner=1.18, outer=1.42)
    for x, z, r in ((0.8, 2.6, 0.5), (1.7, 1.7, 0.42), (1.75, 2.9, 0.3)):
        S((x, -1.32 + abs(x - 1.3) * 0.35, z), (r, 0.3, r * 0.7), "4fd07a")
    T([(0.35, -1.5, 0.65, 0.07), (0.55, -1.78, 2.2, 0.07), (0.75, -1.0, 3.5, 0.07)], "fff0c0")
    T([(2.25, -1.5, 0.65, 0.07), (2.05, -1.78, 2.2, 0.07), (1.8, -1.0, 3.5, 0.07)], "fff0c0")
    for a, c in ((50, "ffa23c"), (120, "ff7cc0"), (85, "f2f4ff")):
        q = math.radians(a)
        S((1.3 + math.cos(q) * 2.0, -0.3, 2.2 + math.sin(q) * 2.0), 0.22, c)
    return shot(60, 2.65)


def card_95():
    """Rimbaldo il Sondatore: una sonda da miliardi. L'ha usata per il solletico."""
    spazio("0f2c40", 95, ((-5.2, 1.0, 2.2, "ff7cc0", "*ffd23a"),))
    yield
    with posed((-0.75, 0.4, 3.1), (0, -14, 8), 0.72):
        _whites("ff4a6a")
        beast([((0, 0, 0.6), (1.1, 0.9, 1.15), (0, 0, 0), 4, 5)], [], "giallo", ((-0.45, 0.95, 0.36), (0.45, 0.95, 0.36)), ("sorriso", 0, 0.2, 0.5, 0.14), (((1.9, -1.9, -0.6), "presa", (1.0, -0.2, 0.2)), ((1.1, -1.8, -1.2), "presa", (0.7, -0.2, -0.3))), None, look=(0.7, -1, -0.5), iris="ff4a6a", pod=0, shine=0.7)
        for q in (-1, 1):
            with posed((q * 1.15, 0.2, 0.8), (0, q * -8, 0)):
                T([(0, 0, 0, 0.09), (q * 0.5, 0, 0, 0.09)], STEEL, 2)
                B((1.5, 0.1, 1.3), (q * 1.2, 0, 0), "3f6af0", bevel=0.03)
                for i in range(3):
                    B((0.04, 0.13, 1.3), (q * 1.2 - 0.38 + i * 0.38, 0, 0), "*8ff0ff", bevel=0.005)
                B((1.5, 0.13, 0.04), (q * 1.2, 0, 0), "*8ff0ff", bevel=0.005)
        dish((0, 0, 1.75), (-20, 10, 0), 0.75)
        tape((-0.6, -0.95, -0.2), 0.6)
    with posed((0.65, -0.4, -0.5), (0, 20, 0), 0.82):
        astro("bianco", "rosa", "urlo", (1.7, -1.1, 3.3, "aperta"), (-1.5, -1.2, 0.9, "aperta"), legs="fluttua", open_="dorme")
    for x, z, r in ((0.2, 1.75, 150), (-0.25, 0.95, 105)):
        t = empty((x, -2.0, z), (0, r, 0), 0.8)
        S((0, 0, 0.2), (0.24, 0.06, 0.62), "ff7cc0", parent=t)
        T([(0, -0.07, -0.8, 0.05), (0, -0.07, 0.75, 0.03)], "f2f4ff", 2, 6, t)
    tears(((2.2, -1.2, 3.6), (1.3, -1.2, 4.2)))
    return shot(60, 2.75)


def card_96():
    """Mortto del Volo Cancellato: ali fatte in casa. La casa ora non ha più porte."""
    citta(96, "301040")
    yield
    for s in (-1, 1):
        with posed((s * 0.75, 0.35, 3.35), (0, s * -14, 0)):
            poly([(0, 0, 0.35), (s * 1.0, 0, 0.75), (s * 2.0, 0, 0.35), (s * 1.75, 0, -0.35), (s * 1.3, 0, -0.1), (s * 1.0, 0, -0.65), (s * 0.6, 0, -0.25), (s * 0.2, 0, -0.75)], "e0a468", 0.1)
            for x, z in ((0.7, 0.15), (1.4, 0.15)):
                tape((s * x, -0.1, z), 0.5)
            T([(0, -0.1, 0.3, 0.06), (s * 1.95, -0.1, 0.3, 0.05)], "8a5a3c", 2, 8)
    with posed((0, 0, 1.5), size=0.82):
        a = alien("goccia", "lime", "urlo", (1.9, -0.5, 3.1, "presa"), (-1.9, -0.5, 3.1, "presa"), legs="salto", look=(0, -1, -0.8), pattern=belly(), open_=1.0, pupil=0.28)
        T([(-0.95, -0.15, a.c.z + 0.6, 0.1), (0, -0.92, a.c.z + 0.72, 0.1), (0.95, -0.15, a.c.z + 0.6, 0.1)], "8a5ad0")
        shades(a.front(0, a.c.z + 0.75, 0.14), 0.75, (-20, 0, 0), "3f9ac8")
    B((3.0, 1.6, 0.25), (-1.6, 0.2, 0.7), "d09258", (0, -14, 0))
    T([(-2.4, 0.2, 0, 0.12), (-2.4, 0.2, 0.5, 0.12)], "d09258", 2)
    for x, z, r in ((1.6, 1.3, 30), (1.0, 0.5, -20), (2.1, 2.0, 60)):
        S((x, -1.0, z), (0.12, 0.04, 0.34), "f2f4ff", (0, r, 0))
    return shot(60, 2.95)


def card_97():
    """Taccotto del Volo Cancellato: razzo in kit. Avanzano sei viti e un'ala."""
    pista(97, ship=False, tower=False, color="123048")
    yield
    with posed((0.95, 0.9, 0.3), (0, 0, 0), 1.3):
        L([(0, 0.2), (0.55, 0.2), (0.85, 1.0), (0.9, 1.8), (0, 1.8)], (0, 0, 0), "ff7a6a", coat=0.7)
        L([(0.9, 1.95), (0.72, 2.75), (0, 2.75), (0, 1.95)], (0.22, 0, 0.15), "8f9aff", (0, 9, 0), coat=0.7)
        L([(0.72, 0), (0.4, 0.8), (0, 1.2), (0, 0)], (-0.15, 0, 3.0), "ffe04a", (0, -14, 0))
        poly([(0.7, 0, 0.4), (0.9, 0, 1.5), (1.45, 0, 0.6), (1.4, 0, -0.2)], "7a5af0", 0.14)
        tape((0.1, -0.95, 1.85), 0.9)
    with posed((-0.9, -0.7, 0), (0, 0, 12), 0.92):
        robot("tv", "giallo", "boh", (1.45, -1.4, 2.0, "presa"), (-1.35, -1.4, 1.7, "presa"), screen="1c1c5c", look=(0.2, -1, -0.4), trim="ff7cc0", eyes="storti")
        B((1.7, 0.05, 1.3), (-1.0, -1.85, 1.35), "f2f4ff", (-14, 8, 0))
        for x, z, s in ((-1.4, 1.5, 0.2), (-0.75, 1.55, 0.14)):
            S((x, -1.98 + (z - 1.35) * 0.25, z), (s, 0.03, s * 1.6), RED if s > 0.15 else "7a5af0")
        T([(1.45, -1.65, 1.5, 0.08), (1.5, -1.65, 2.6, 0.08)], STEEL, 2)
        hoop((1.52, -1.65, 2.8), 0.2, 0.09, STEEL, (90, 0, 0))
    poly([(1.6, -2.0, 0.1), (2.4, -2.0, 0.1), (2.2, -2.0, 1.2)], "7a5af0", 0.12)
    for x, y in ((0.4, -2.2), (0.75, -2.5), (0.95, -2.1), (1.25, -2.45), (0.1, -2.6)):
        L([(0, 0), (0.15, 0), (0.15, 0.09), (0.06, 0.1), (0.05, 0.4), (0, 0.42)], (x, y, 0.12), STEEL, (0, 70 + x * 40, 0), seg=10)
    return shot(60, 2.75)


def card_98():
    """Spegagnac in Ritardo di 3 Anni Luce: finita la benzina, mancano solo tre anni luce."""
    moon("5a8ac8", 5, 98)
    sky("1a1650", 98, 26, 1)
    globe((-4.2, 21, 10.6), 1.7, "ff8a4a", None, "*ffd23a", (22, 16, 0), dark=True)
    yield
    with posed((0.75, 0.6, 1.25), (0, 74, 0), 0.92):
        rocket((0, 0, -0.6), color="4fe6d2", fin="ff7cc0", fire=False)
    for x in (0.75, 2.0):
        disk((x, -0.75, 0.42), 0.42, "8a5ad0", (90, 0, 0), 0.2)
        disk((x, -0.98, 0.42), 0.18, GOLD, (90, 0, 0), 0.06)
    with posed((-1.5, -0.2, 0), (0, 24, 12), 0.78):
        alien("palla", "rosa", "denti", (1.75, -0.6, 2.1, "aperta"), (1.55, -1.3, 1.0, "aperta"), legs=((-1.15, -0.3, 0.75), (0.1, -0.5, 0.15)), look=(0.6, -1, 0), open_=0.4, tilt=20, pattern=spots("corallo"), lift=0.85)
    tears(((-1.4, -1.4, 4.0), (-0.9, -1.4, 4.35), (-2.0, -1.4, 3.6)))
    # la spia della riserva
    B((1.1, 0.2, 1.1), (-1.75, -0.8, 5.3), "*171340", bevel=0.1)
    K((-1.85, -1.0, 5.2), (0.25, 0.06, 0.32), "*ffa23c", n=5)
    T([(-1.6, -1.0, 5.0, 0.04), (-1.42, -1.0, 5.05, 0.04), (-1.42, -1.0, 5.4, 0.04), (-1.55, -1.0, 5.55, 0.04)], "*ffa23c", 4, 6)
    smoke((2.3, 0.2, 5.0), 0.55, "6a6ab0", 4)
    return shot(58, 2.8)


def card_99():
    """Trunelauro il Rapitore: rapimento in prima classe, pasto compreso."""
    cabina(99, "3a4aa8", None)
    yield
    K((0.95, 0.75, 1.0), (1.35, 0.95, 0.45), "ff7cc0", n=4)
    K((0.95, 1.45, 2.9), (1.3, 0.35, 1.9), "ff7cc0", n=4)
    K((0.95, 1.3, 4.95), (0.8, 0.3, 0.45), "8a5ad0", n=4)
    for s in (-1, 1):
        K((0.95 + s * 1.4, 0.5, 1.75), (0.2, 0.8, 0.2), "8a5ad0", n=4)
    with posed((0.95, 0.35, 1.2), size=0.92):
        cow(mouth="riso", look=(-0.7, -1, 0))
    T([(-0.1, -0.75, 2.05, 0.12), (0.95, -1.0, 2.0, 0.12), (2.0, -0.75, 2.05, 0.12)], "ffe04a", squash=0.5)
    with posed((-1.6, -0.6, 0), (0, 3, 20), 0.74):
        a = alien("goccia", "turchese", "riso", (1.75, -1.2, 2.2, "presa"), (-1.35, -1.0, 1.0, "aperta"), look=(0.8, -1, 0.2), suit=("8a5ad0", "ffd23a"), pattern=None)
        T([(0.0, -0.9, a.mz - 0.45, 0.14), (-0.35, -0.95, a.mz - 0.35, 0.2), (0.35, -0.95, a.mz - 0.35, 0.2)], RED, 4)
    disk((-0.3, -1.6, 1.85), 0.55, STEEL, (0, 0, 0), 0.08)
    pack_tube((-0.3, -1.6, 2.4), (0, 6, 0), 0.62, "a6f04a", "*ffd86a")
    return shot(60, 2.85)


def card_100():
    """Tabitto col Bagaglio a Mano: è alta, ma è una sola pila."""
    pista(100, ship=False, color="103050")
    yield
    with posed((0, 0, 0), (0, -5, 0), 0.72):
        alien("bruco", "giallo", "denti", (1.75, -0.8, 3.2, "aperta"), (-1.75, -0.8, 3.6, "aperta"), legs="calcio", look=(0.2, -1, 1.0), open_=0.95, pattern=hoops("arancio", 5))
    x, z = -0.2, 2.75
    for i, (c, s, dx, r) in enumerate((("ff7a6a", 1.25, 0.0, -3), ("4fe6d2", 1.1, 0.22, 4), ("b98aff", 0.95, -0.12, -6), ("ff7cc0", 0.78, 0.3, 7), ("a6f04a", 0.55, 0.2, -8))):
        x += dx
        suitcase((x, 0, z), (0, r, 0), s, c)
        z += 1.38 * s
    duck((x, 0, z + 0.02), 0.6, (0, 6, 0))
    rays((-0.3, -0.3, 6.0), (165, 195), 1.9, 2.3, "*b8c8ff")
    rays((-0.1, -0.3, 6.0), (15, -15), 1.9, 2.3, "*b8c8ff")
    return shot(45, 4.1)


def card_101():
    """Patfoldo del Volo Cancellato: decollo garantito. Per l'atterraggio c'è un numero."""
    prato(101, house=False, color="1e1450")
    yield
    for s in (-1, 1):
        T([(0, 0.8, -0.3, 0.32), (0, 0.8, 1.0, 0.3), (s * 1.6, 0.8, 2.2, 0.26), (s * 2.0, 0.8, 4.4, 0.24)], "a86a4a")
        S((s * 2.0, 0.75, 4.35), (0.34, 0.34, 0.24), "ffe04a")
        T([(s * 2.0, 0.6, 4.3, 0.11), (s * 1.3, -0.9, 2.6, 0.13), (s * 0.7, -1.6, 1.75, 0.14)], "ff5a8a")
    with posed((0, -0.7, 0.4), (-8, 0, 0), 0.9):
        a = alien("palla", "turchese", "denti", (1.55, -1.35, 1.5, "presa"), (-1.55, -1.35, 1.5, "presa"), legs=((-0.9, -1.75, 1.0), (0.9, -1.75, 1.0)), look=(0, -1, 0.9), open_=0.9, pattern=spots("menta"), lift=0.3)
        helmet(a.top(0, -0.75) , 1.0, "ff8a4a", (-14, 0, 0), tag=False)
        star(a.top(0, 0.05) + V((0, -1.05, -0.35)), 0.26, "ffe04a")
    K((0, -0.65, 0.5), (1.1, 0.5, 0.32), "ff5a8a", n=3)
    for i in range(7):
        S((0.5 + i * 0.28, 3, 4.4 + i * 0.42 - 0.02 * i * i), 0.07, "*ffe9a0")
    return shot(58, 2.6)


def card_102():
    """Gnofobrax del Gate Sbagliato: ha fatto il check-in dal lato valigie."""
    nastro(102, "2f6a90")
    yield
    K((0, -0.8, 0.5), (4.8, 1.35, 0.7), "9a86e8", n=6)
    B((10, 2.3, 0.1), (0, -0.8, 1.22), "3a3478")
    with posed((1.9, -0.7, 2.35), (0, -84, 0), 1.0):
        alien("bruco", "rosa", "muso", (0.9, -1.2, 2.2, "aperta"), None, legs=((-0.5, -0.5, -0.2), (0.6, -0.5, -0.1)), look=(0, -1, 0), open_=0.4, pattern=hoops("viola", 5), horns="due", lift=0.3)
        B((2.05, 1.9, 0.16), (0.1, 0, 1.4), "fff0c0")
        B((2.05, 1.9, 0.16), (0.1, 0, 2.2), "fff0c0")
    with posed((0.55, -2.15, 1.55), (0, 12, 0)):
        T([(0, 0.4, 1.1, 0.03), (0, 0, 0.5, 0.03)], "f2f4ff", 2, 6)
        B((0.75, 0.05, 1.0), (0, 0, 0), "ffe04a", bevel=0.08)
        poly([(-0.2, -0.05, 0.05), (0, -0.05, 0.35), (0.2, -0.05, 0.05), (0.08, -0.05, 0.05), (0.08, -0.05, -0.3), (-0.08, -0.05, -0.3), (-0.08, -0.05, 0.05)], RED, 0.04)
    suitcase((-2.35, 0.2, 1.3), (0, 0, 10), 0.85, "ff8a4a")
    suitcase((2.6, 0.4, 1.3), (0, 0, -10), 0.9, "4fe6d2")
    for i in range(5):
        arrow((-2.6 + i * 1.3, -2.2, 0.55), 0, 0.42, "*6af0c0")
    # la pinza che smista
    T([(0.1, 0, 9.0, 0.12), (0.1, 0, 5.3, 0.12)], STEEL, 2)
    K((0.1, 0, 5.1), (0.6, 0.4, 0.4), "ffd23a", n=5)
    for s in (-1, 1):
        T([(0.1 + s * 0.4, 0, 5.0, 0.16), (0.1 + s * 1.25, -0.1, 4.6, 0.15), (0.1 + s * 1.1, -0.2, 3.85, 0.1)], STEEL, 3)
    return shot(60, 2.85)


def card_103():
    """Mortotto col Bagaglio a Mano: misure regolamentari. Quelle della valigia."""
    gate("1", "c0503a", 103, light="*4fe6d2")
    yield
    alien("pera", "azzurro", "riso", (1.75, -1.7, 2.35, "punta"), (-1.9, -0.7, 1.35, "presa"), legs="largo", look=(0.7, -1, -0.2), open_=0.6, eyes=1, lift=0.85, horns="due", hand=1.5,
          extra=(((-1.25, 0, 1.75), (0.75, 0.7, 0.65)), ((1.25, 0, 1.75), (0.75, 0.7, 0.65))), pattern=belly("d8e4ff", 1.0, 1.0, 0.85))
    suitcase((1.72, -2.0, 2.85), (0, 6, 0), 0.36, "ff8a4a")
    rays((1.72, -2.0, 3.15), (20, 60, 120, 160), 0.5, 0.8, "*fff04a")
    return shot(62, 2.75)


def card_104():
    """Trubignac il Clandestino: l'hanno trovato in frigo. Il frigo no."""
    mensa(104, "2a4a98")
    yield
    B((4.0, 0.2, 5.6), (0.1, 1.0, 2.9), "8fd8ff", bevel=0.1)
    B((3.6, 0.2, 5.2), (0.1, 0.88, 2.9), "*1a3a7a", bevel=0.05)
    for x in (-1.85, 2.05):
        B((0.28, 1.9, 5.6), (x, 0.2, 2.9), "8fd8ff", bevel=0.08)
    for z in (0.15, 5.65):
        B((4.1, 1.9, 0.28), (0.1, 0.2, z), "8fd8ff", bevel=0.08)
    B((0.28, 2.6, 5.5), (-2.25, -1.2, 2.9), "8fd8ff", (0, 0, 12), bevel=0.1)
    for x, h in ((-1.4, 0.8), (-0.9, 0.5), (0.9, 0.55), (1.35, 0.9), (1.7, 0.6)):
        L([(0, -h), (0.15, 0), (0, 0.05)], (x, -0.5, 5.5), "*c8f0ff", seg=10)
    B((3.6, 1.4, 0.12), (0.1, 0.25, 4.55), "c8f0ff")
    for x, c in ((-1.2, "ff7cc0"), (1.55, "ffe04a")):
        pack_tube((x, 0, 5.1), (0, 0, 0), 0.5, c, squeeze=False)
    with posed((0.05, -0.1, 0.25), size=0.98):
        a = alien("pera", "corallo", "denti", (1.35, -1.5, 2.1, "presa"), (-1.2, -1.5, 1.4, "presa"), legs="seduto", look=(-0.2, -1, 0.1), lift=0.1, pattern=belly("ffe0c0", 1.0, 1.0, 0.8), iris="4f9aff", pupil=0.25)
        T([(-1.0, -0.6, a.mz - 0.45, 0.26), (0, -1.05, a.mz - 0.55, 0.27), (1.0, -0.6, a.mz - 0.45, 0.26), (1.15, -0.95, a.mz - 1.0, 0.22)], "4fe6d2")
    # il cosciotto
    with posed((1.4, -1.9, 2.65), (0, 24, 0), 0.8):
        S((0, 0, 0.55), (0.52, 0.42, 0.6), "d8703a")
        T([(0, 0, 0, 0.12), (0, 0, -0.45, 0.1)], "f2f4ff", 2)
    for i, (x, z) in enumerate(((-1.6, 0.12), (1.9, 0.12), (1.3, 0.12))):
        K((x, -2.0, z), (0.42, 0.24, 0.16), ("ff7cc0", "ffe04a", "a6f04a")[i], (0, 20 * i - 20, 0), n=4)
    return shot(60, 2.9)


def card_105():
    """Gruneffo del Volo Cancellato: prima classe, posto unico, nessun pilota."""
    spazio("341444", 105, ((-5.4, 1.5, 1.9, "ffa23c", None),))
    yield
    hand = (0.95, -1.4, 3.55)
    for x, y, z, c in ((0.2, 0, 6.0, "ff5a7a"), (1.5, 0.2, 5.7, "ffe04a"), (0.9, 0.6, 6.7, "4fe6d2"), (2.1, 0.5, 6.5, "b98aff"), (-0.45, 0.5, 6.7, "a6f04a")):
        balloon((x, y, z), hand, c, 1.02)
    with posed((-0.1, 0, 0.35), (0, 6, 0), 0.9):
        seat((0, 0.2, 0), 1.35, "ff8a4a")
        alien("cono", "azzurro", "riso", (1.1, -1.5, 3.3, "presa"), (-1.65, -1.3, 1.9, "presa"), legs=((-0.7, -1.9, 0.55), (0.75, -1.75, 0.9)), look=(-0.5, -1, -0.1), open_=0.6, lift=1.3, pattern=hoops("viola", 4))
        L([(0, 0), (0.1, 0), (0.42, 0.6), (0, 0.6)], (-1.65, -1.75, 2.2), "8ff0ff")
        T([(-1.65, -1.75, 1.5, 0.05), (-1.65, -1.75, 2.2, 0.05)], "8ff0ff", 2)
        T([(-1.55, -1.75, 2.6, 0.04), (-1.3, -1.75, 3.3, 0.04)], "*ff5a8a", 2)
    with posed((-1.55, -0.3, 0.0), (0, 14, 0), 0.72):
        suitcase((0, 0, 0), color="ff7cc0")
    T([(-0.8, -0.2, 1.2, 0.03), (-1.2, -0.3, 1.4, 0.03), (-1.4, -0.3, 1.1, 0.03)], "*f2f4ff", 6, 6)
    return shot(54, 3.45)


def card_106():
    """Blambamino del Volo Cancellato: "a breve nuove informazioni". Correva l'anno 1204."""
    terminal(106, (("0000", "x"), ("0000", "x")), "5a3a90", False)
    yield
    bench((0, 0.4, 0), 3, ("8a86a8", "7a7698"))
    with posed((0, -0.1, 0.55)):
        a = alien("grigio", "lilla", "muso", (1.35, -1.4, 1.1, "aperta"), (-1.5, -1.4, 1.6, "presa"), legs="seduto", look=(0.1, -1, 0.5), open_=0.3, lift=0.45)
        for x in (-0.5, -0.25, 0, 0.25, 0.5):
            T([(x * 0.9, a.front(x * 0.9, a.mz - 0.28).y + 0.05, a.mz - 0.24, 0.2), (x * 1.1, -1.5, a.mz - 1.1, 0.24), (x * 1.3 + 0.1, -2.2, 0.35 - abs(x) * 0.4, 0.2), (x * 2.4 + 0.3, -2.6, -0.42, 0.06)], "98a4e8", seg=12, coat=0)
        for s in (-1, 1):
            T([(s * 0.3, -1.3, a.c.z + 0.68, 0.1), (s * 0.75, -1.15, a.c.z + 0.7, 0.14), (s * 1.15, -0.9, a.c.z + 0.45, 0.03)], "98a4e8", coat=0)
    cobweb((-2.35, -0.3, 4.6), 0.95, (0, 90, 0))
    cobweb((1.45, -0.9, 4.5), 0.9, (0, 100, 0))
    S((-1.55, -1.0, 2.6), 0.13, "8a5ad0")
    sheet((-1.5, -1.8, 2.75), (0, -8, 0), 0.7, "d8c8a0", "a86a4a")
    flower((1.95, -1.4, 1.75), 0.7, "8a7a6a", (0, 60, 0), 0.8)
    L([(0, 0), (0.35, 0), (0.45, 0.8), (0, 0.8)], (1.75, -1.4, 0), "ff8a4a")
    return shot(66, 2.65)


def card_107():
    """Bronmbapone dell'Anello Sporco: l'anello è quello che lascia nella vasca."""
    cabina(107, "2f7aa0", None, z=6.2)
    yield
    tub((0, 0, 0), 1.12, "ff7cc0", False, 2.15)
    # il segno dello sporco, da vedere bene
    T([(math.cos(math.radians(a)) * 2.36, math.sin(math.radians(a)) * 1.27, 1.15, 0.09) for a in range(-172, -7, 11)], "7a5a34", 3, 8)
    for a in (-150, -128, -100, -75, -50, -28):
        q = math.radians(a)
        T([(math.cos(q) * 2.36, math.sin(q) * 1.32, 1.12, 0.09), (math.cos(q) * 2.3, math.sin(q) * 1.36, 0.78 + 0.1 * math.sin(a), 0.06)], "7a5a34", 3, 8)
    with posed((0.1, 0.25, 0.9)):
        alien("palla", "lime", "riso", (1.7, -1.5, 1.35, "presa"), (-2.0, -0.9, 3.2, "presa"), legs=None, look=(-0.4, -1, 0.2), open_=0.45, eyes=1, horns="due", pattern=spots("menta"))
    foam([(math.cos(i * math.tau / 14) * 1.9, math.sin(i * math.tau / 14) * 0.95, 1.85, 0.3 + 0.08 * (i % 3)) for i in range(14)])
    foam(((0.0, -0.1, 4.05, 0.42), (-0.4, -0.1, 3.95, 0.3), (0.45, -0.1, 3.95, 0.32)))
    brush((-1.95, -0.75, 4.35), (0, 180, 0), 0.5, "ffe04a")
    globe((1.55, -1.45, 2.5), 0.32, "ff8a4a", None, "*ffe04a", (24, 16, 0))
    duck((-1.1, -1.2, 1.95), 0.62)
    bubbles(((1.7, -1.4, 4.2, 0.26), (2.1, -1.4, 5.0, 0.18), (1.2, -1.4, 5.3, 0.3), (-1.0, -1.4, 5.5, 0.2)))
    return shot(62, 2.75)


def card_108():
    """Grubildo il Rapitore: basta mucche, stavolta fa sul serio. La Luna dorme ancora."""
    spazio("16204a", 108, ((-5.6, 1.0, 1.7, "4f9aff", None),))
    yield
    with posed((0.95, 0.9, 4.75), (0, 10, 0)):
        planet_face("luna", "oh", 1.65, pattern=spots("d8b878", 1.5, 5, 0.25), open_="dorme")
    nightcap((1.2, 0.7, 6.1), 0.85, "7a8aff")
    zzz((-1.0, -0.5, 5.6), 0.8)
    # il lazo
    T([(0.95 + math.cos(i * math.tau / 24) * 1.78, 0.85 + math.sin(i * math.tau / 24) * 1.75, 3.95 + math.cos(i * math.tau / 24) * 0.35, 0.09) for i in range(25)], "ffb84a", 3)
    T([(-0.55, -0.2, 3.65, 0.09), (-0.75, -1.0, 3.2, 0.09), (-0.55, -1.7, 2.6, 0.09), (0.4, -1.7, 2.35, 0.09), (0.9, -1.6, 1.4, 0.09), (0.55, -1.6, 0.7, 0.07)], "ffb84a")
    asteroid((-0.5, 0.2, -0.65), 1.35, "9a86c8", 4)
    with posed((-0.75, -0.2, 0.35), (0, -14, 0), 0.72):
        a = alien("bruco", "corallo", "denti", (1.15, -1.5, 2.9, "presa"), (0.35, -1.8, 3.4, "presa"), legs="largo", look=(0.5, -1, 0.9), pattern=hoops("rosa", 5), open_=0.8)
        L([(0, 0), (1.5, 0.15), (1.5, 0.27), (0.75, 0.12), (0.65, 0.7), (0.25, 0.85), (0, 0.72)], a.top(0, -0.35), "e0a060", (0, -6, 0))
    return shot(58, 2.9)


def card_109():
    """Gnotonocchio in Ritardo di 3 Anni Luce: mille anni luce di viaggio, e il negozio è chiuso."""
    moon("6a5ac8", 5, 109, False)
    sky("1a1450", 109, 24, 1)
    B((6.4, 1.4, 6.6), (0.4, 5, 3.3), "-8a5ad0", bevel=0.1)
    for i in range(12):
        B((4.6, 0.16, 0.34), (0.4, 4.2, 0.35 + i * 0.36), "-9aa8e8" if i % 2 else "-7a88d0", bevel=0.05)
    for i in range(7):
        poly([(-2.8 + i * 0.92, 4.2, 5.7), (-1.88 + i * 0.92, 4.2, 5.7), (-1.88 + i * 0.92, 3.0, 4.95), (-2.8 + i * 0.92, 3.0, 4.95)], "-ff5a7a" if i % 2 else "-f2f4ff", 0.1)
        S((-2.34 + i * 0.92, 3.0, 4.95), (0.46, 0.08, 0.2), "-ff5a7a" if i % 2 else "-f2f4ff")
    # l'insegna: una stella spenta e la luna di chi dorme
    B((2.8, 0.3, 1.2), (0.4, 4.0, 7.4), "-171340", bevel=0.1)
    star((-0.2, 3.7, 7.4), 0.42, "*ff7cc0")
    cross((1.0, 3.7, 7.4), 0.42)
    yield
    padlock((1.75, 3.2, 1.7), 1.5)
    with posed((-0.55, -0.5, 0), (0, -3, 4), 0.94):
        a = alien("fagiolo", "arancio", "boh", (1.35, -1.2, 1.15, "aperta"), (-1.45, -1.1, 1.2, "aperta"), look=(0.3, -1, 0.5), open_=0.62, tilt=-16, pattern=belly("ffe8c0"), horns="una")
        T([(-0.9, -0.3, 2.25, 0.2), (0, -1.0, 2.05, 0.24), (0.9, -0.3, 2.25, 0.2)], RED)
        T([(-0.5, -0.95, 2.05, 0.18), (-0.65, -1.15, 1.4, 0.2), (-0.6, -1.1, 0.95, 0.16)], RED, squash=0.5)
        S(a.top(0, 0) + V((-0.55, -0.5, -0.02)), (0.3, 0.2, 0.09), "8a86c8")
    # la valigia di chi ha visto tutto
    with posed((1.55, -1.3, 0), (0, 0, -10), 1.05):
        suitcase((0, 0, 0), color="4fe6d2", cord=False, stickers=False)
        rng = random.Random(9)
        for i, (x, z) in enumerate(((-0.6, 0.4), (0.0, 0.35), (0.6, 0.45), (-0.55, 0.95), (0.1, 0.92), (0.65, 1.0))):
            c = ("ff7cc0", "ffe04a", "7a5af0", "ff8a4a", "a6f04a", "ff5a7a")[i]
            if i % 3 == 0:
                star((x, -0.36, z), 0.24, c, (0, rng.uniform(-30, 30), 0))
            elif i % 3 == 1:
                S((x, -0.32, z), (0.24, 0.05, 0.22), c)
            else:
                B((0.42, 0.08, 0.32), (x, -0.32, z), c, (0, rng.uniform(-20, 20), 0))
    # rotola una balla di polvere
    S((-2.2, -1.2, 0.4), 0.36, "9a7ad8", coat=0)
    for i in range(3):
        hoop((-2.2, -1.25, 0.4), 0.38, 0.035, "*c8b0ff", (50 * i, 60 * i, 0))
    rush(((-3.0, -2.7, 0.55), (-3.0, -2.65, 0.25)))
    tears(((-1.35, -1.6, 2.75),), 0.9)
    return shot(60, 2.85)


def card_110():
    """Frozzitto il Rapitore: il razzo è di cartone, le stelle sono appese, la mucca pure."""
    k._flat[("fbf7ee", 1.0, 0.0)] = vivid("e6ebff", 1.0, 0.22)
    ground("5a4098", far=6)
    B((9.5, 0.3, 11), (0, 5, 5), "-24306a", (0, 1.5, 0), bevel=0.02)
    for i, x in enumerate((-4.6, 4.7)):
        T([(x + 0.4 * math.sin(j * 1.4), 4.2, 10 - j * 1.2, 0.45) for j in range(9)], "-c03a7a", 4, coat=0)
    T([(-6, 4.3, 8.9, 0.09), (6, 4.3, 8.9, 0.09)], "-ffd23a", 2)
    yield
    for x, z, s, c in ((-2.0, 5.5, 0.4, "ffe04a"), (2.25, 5.9, 0.36, "ff7cc0"), (-2.35, 3.9, 0.3, "4fe6d2"), (2.45, 4.1, 0.28, "ffe04a")):
        T([(x, 0.5, z, 0.02), (x, 0.5, 9.5, 0.02)], "*c8d0ff", 2, 5)
        star((x, 0.5, z), s, c, (0, 10, 0))
    # il razzo di cartone, col nastro e l'oblò a pennarello
    with posed((0.15, 0.2, 0), (0, 3, 0)):
        for x in (-1, 1):
            poly([(x * 1.15, 0, 0.1), (x * 1.15, 0, 1.7), (x * 2.0, 0, 0.8), (x * 2.0, 0, 0.0)], "d09258", 0.14)
        B((2.5, 1.6, 2.1), (0, 0, 1.05), "e0a468", (0, 0, 0), bevel=0.03)
        B((0.5, 0.06, 2.1), (0, -0.83, 1.05), "f0d0a0", bevel=0.01)
        hoop((-0.7, -0.86, 1.3), 0.34, 0.06, "7a3a5a", (90, 0, 0))
        star((0.8, -0.9, 1.45), 0.3, "ff5a6a")
        tape((0.75, -0.86, 0.5), 0.9)
        tape((-1.2, -0.86, 1.95), 0.6)
        with posed((0, 0.0, 1.15), size=0.82):
            alien("goccia", "viola", "riso", (2.0, -1.2, 3.5, "presa"), (-1.75, -1.2, 2.4, "aperta"), legs=None, look=(0.5, -1, 0.4), open_=0.6, pattern=belly())
        # il cono in testa: la punta del razzo
        L([(0, 0), (0.75, 0), (0, 1.35)], (0.02, 0, 3.95), "e0a468", (0, -6, 0), coat=0)
    for x, c in ((-0.55, "ff5a6a"), (0.0, "ffa23c"), (0.55, "ffe04a")):
        poly([(x - 0.3 + 0.15, -0.9, 0.35), (x + 0.45, -0.9, 0.35), (x + 0.15, -0.9, -0.12)], c)
    # il biglietto d'oro
    with posed((1.85, -1.35, 4.35), (0, 10, 0)):
        B((1.35, 0.06, 0.8), (0, 0, 0), "ffd23a", bevel=0.03)
        for s in (-1, 1):
            S((s * 0.68, -0.02, 0), (0.12, 0.08, 0.12), "-24306a")
        S((-0.2, -0.05, 0), (0.12, 0.04, 0.24), RED)
        for i in range(3):
            coin((0.3, -0.07, -0.18 + i * 0.18), 0.1)
    rays((1.85, -1.4, 4.35), (30, 60, 90, 120, 330), 0.95, 1.25, "*fff6a0")
    # la mucca di legno, con le rotelle
    with posed((-1.6, -1.75, 0), (0, 0, 14), 0.62):
        B((1.9, 0.16, 1.0), (0, 0, 1.2), "f2f4ff", bevel=0.12)
        B((0.8, 0.2, 0.75), (-0.95, -0.05, 1.85), "f2f4ff", bevel=0.16)
        S((-1.2, -0.16, 1.68), (0.32, 0.08, 0.22), "ff9ac8")
        S((-0.85, -0.17, 2.0), 0.09, "-1a1040")
        for x, z in ((0.1, 1.35), (0.65, 1.1)):
            S((x, -0.08, z), (0.3, 0.05, 0.24), "5a3a9a")
        for x in (-0.7, 0.7):
            B((0.24, 0.16, 0.8), (x, 0, 0.6), "f2f4ff")
            disk((x, -0.12, 0.25), 0.27, RED, (90, 0, 0), 0.1)
    return shot(60, 2.95)


def card_111():
    """Gnonenocchio in Ritardo di 3 Anni Luce: lui viene in pace. Il bagaglio no."""
    moon("7a4a90", 6, 111)
    sky("30103a", 111, 24, 1)
    globe((4.4, 22, 9.8), 1.9, "ff7a4a", None, "*ffd23a", (22, 16, 0), dark=True)
    yield
    with posed((-1.15, 0.5, 0), (0, -4, 8), 0.96):
        alien("goccia", "menta", "riso", (0.95, -1.1, 1.2, "aperta"), (-1.35, -1.0, 2.9, "presa"), look=(0.3, -1, 0.1), open_=0.6, pattern=belly("f0fff8"))
    T([(-2.35, -0.5, 1.2, 0.07), (-2.5, -0.5, 6.0, 0.07)], "ffd9a0", 2)
    B((1.7, 0.08, 1.1), (-1.6, -0.5, 5.35), "f2f4ff", (0, 4, 0), bevel=0.02)
    heart((-1.6, -0.6, 5.35), 0.5, "ff7cc0")
    # la truppa: elmetto, cannone, zanne
    with posed((1.35, -1.2, 0), (0, 5, -12), 0.98):
        valigiotto("corallo", "urlo", look=(-0.1, -1, 0), open_=0.42, right=(1.75, -1.0, 2.4, "presa"), left=(-1.6, -1.2, 0.9, "presa"))
        L([(1.15, 0), (1.15, 0.08), (0.95, 0.12), (0.88, 0.5), (0.5, 0.85), (0, 0.95)], (0, 0, 2.05), "6ab04a")
        star((0, -0.95, 2.45), 0.22, "ffe04a")
        for s in (-1, 1):
            T([(s * 0.72, -0.72, 1.12, 0.09), (s * 0.45, -0.78, 1.0, 0.09)], "2a1040", 2)
    with posed((1.95, 1.4, 1.75), (0, -8, -10), 0.72):
        valigiotto("viola", "denti", look=(-0.2, -1, 0), open_=0.4, legs=False)
        T([(0.6, 0, 1.9, 0.3), (0.55, -0.9, 2.5, 0.3)], "7a88d0", 2)
        disk((0.53, -1.0, 2.56), 0.22, "*2a1040", (60, 0, 0), 0.05)
        flame((0.5, -1.15, 2.65), (50, 0, 0), 0.4)
    with posed((-0.15, -2.1, 0), (0, -8, 10), 0.55):
        valigiotto("giallo", "denti", look=(0, -1, 0), open_=0.45)
        L([(0.95, 0), (0.9, 0.35), (0.5, 0.65), (0, 0.72)], (0, 0, 2.0), STEEL)
        T([(0, 0, 2.6, 0.12), (0, 0, 3.15, 0.02)], STEEL, 2)
    return shot(58, 2.95)


def card_112():
    """Patnelauro del Gate Sbagliato: la mucca vuole il rimborso, e pure un modulo reclami."""
    gate("0", "b04a8a", 112, light="*ff5a6a", rope=False, x=1.4)
    yield
    # lo sportello
    K((1.1, 0.0, 1.05), (1.75, 0.85, 1.05), "7a5af0", n=6)
    B((3.8, 2.0, 0.22), (1.1, 0, 2.15), "ffd23a", bevel=0.06)
    for x in (-0.65, 2.85):
        T([(x, 0.2, 2.2, 0.1), (x, 0.2, 5.5, 0.1)], "ffd23a", 2)
    B((4.0, 0.5, 0.7), (1.1, 0.2, 5.75), "ff5a7a", bevel=0.1)
    percent((1.1, -0.15, 5.75), 0.5, "*fff04a")
    with posed((1.35, 0.35, 1.35), size=0.82):
        alien("grigio", "lime", "boh", (1.45, -1.3, 1.9, "aperta"), (-0.9, -1.5, 1.25, "aperta"), legs=None, look=(-0.8, -1, -0.1), open_=0.95, tilt=-16, suit=("4f9aff", "ffe04a"), horns="due")
    tears(((2.55, -1.0, 4.4), (0.3, -1.0, 4.65)))
    with posed((-1.4, -0.9, 0), (0, 4, 22), 0.98):
        cow(mouth="muso", look=(0.9, -1, 0.2), hands=(((1.35, -1.3, 2.35), "presa", (0.7, -0.3, 1.8), 0.9), ((-1.35, -0.9, 0.95), "presa", (-0.7, -0.3, 1.7), 0.9)), bell=True, open_=0.45, tilt=16)
    sheet((0.1, -1.95, 3.0), (0, 12, 0), 0.85, mark="x")
    rays((-1.0, -1.6, 4.6), (60, 85, 110), 0.25, 0.6, "*ff5a5a")
    # la borsetta e il campanello del banco
    K((-2.35, -1.7, 0.55), (0.45, 0.25, 0.38), "ff7cc0", n=4)
    hoop((-2.35, -1.7, 1.0), 0.28, 0.05, GOLD, (90, 0, 0))
    L([(0, 0), (0.32, 0), (0.24, 0.24), (0, 0.32)], (2.4, -0.7, 2.27), STEEL)
    S((2.4, -0.7, 2.62), 0.07, GOLD)
    return shot(60, 2.9)


def card_113():
    """Trufopone il Clandestino: il casco era in offerta. È una boccia, col pesce compreso."""
    stiva(113, "3a4aa0")
    yield
    for x, c in ((-2.15, "ff7a6a"), (2.15, "4fe6d2")):
        B((1.35, 1.0, 1.1), (x, 1.0, 0.55), "b0783c")
        helmet((x, 1.0, 1.15), 0.52, c, tag=False)
    with posed((0, -0.2, 0), size=0.95):
        a = alien("grigio", "arancio", "riso", (1.6, -1.3, 1.5, "punta"), (-1.6, -1.1, 2.0, "aperta"), look=(0.5, -1, 0.2), open_=0.7, suit=("c8d0ff", "ff7cc0"), pattern=None)
        c = a.c
        # la boccia: l'acqua è solo una riga, che la faccia si veda
        hoop(c + V((0, -0.2, 0.1)), 1.95, 0.08, "*7fd0ff", (90, 0, 0))
        T([(c.x + math.cos(i * math.tau / 24) * 1.35, math.sin(i * math.tau / 24) * 1.2, c.z + 1.6, 0.13) for i in range(25)], "9adcff", 3, coat=0.9)
        T([(c.x - 1.5 + i * 0.5, -1.45, c.z + 1.12 + 0.09 * (i % 2), 0.05) for i in range(7)], "*8ff0ff", 6, 6)
        for a0, a1 in ((150, 190), (196, 204)):
            T([(c.x + math.cos(math.radians(a0 + (a1 - a0) * i / 4)) * 1.72, -0.6, c.z + 0.1 + math.sin(math.radians(a0 + (a1 - a0) * i / 4)) * 1.72, 0.06) for i in range(5)], "*ffffff", 3, 8)
        for x, z, r in ((-1.15, 0.75, 0.11), (-1.3, 0.35, 0.08), (0.2, 0.95, 0.09)):
            hoop((c.x + x, -1.6, c.z + z), r, 0.025, "*c8f4ff", (90, 0, 0))
        # il pesce rosso davanti alla fronte
        with posed((c.x + 1.0, -1.65, c.z + 0.72), (0, -8, 0), 0.95):
            S((0, 0, 0), (0.36, 0.16, 0.25), "ff6a3a")
            poly([(0.28, 0, 0), (0.65, 0, 0.28), (0.58, 0, 0), (0.65, 0, -0.28)], "ff6a3a", 0.06)
            S((-0.17, -0.14, 0.07), 0.085, "f2f4ff")
            S((-0.19, -0.21, 0.07), 0.045, "-1a1040")
        # tenuta su col nastro, e il cartellino
        T([(-0.9, -0.3, a.mz - 0.75, 0.13), (0, -0.95, a.mz - 0.85, 0.15), (0.9, -0.3, a.mz - 0.75, 0.13)], "b4b8d8")
    T([(1.5, -0.8, 4.6, 0.03), (1.95, -1.0, 4.45, 0.03), (2.05, -1.1, 4.15, 0.03)], WHITE)
    with posed((2.05, -1.2, 3.6), (0, 8, 0)):
        B((1.0, 0.07, 1.15), (0, 0, 0), "ffe04a", bevel=0.1)
        percent((0, -0.08, 0), 0.75, "*d8204a")
    for x, z in ((-0.95, 1.6), (0.75, 1.35)):
        tears(((x, -1.5, z),), 0.9)
    S((0.2, -1.4, 0.02), (1.3, 0.6, 0.04), "7fd8ff", coat=0.9)
    return shot(62, 2.75)


def card_114():
    """Ritto del Gate Sbagliato: parabola in testa e un canale solo, il vuoto."""
    k._flat[("fbf7ee", 1.0, 0.0)] = vivid("e6ebff", 1.0, 0.22)
    spazio("1c1244", 114, ((-4.9, 11.2, 1.4, "4fe6d2", None),))
    S((0, 1.6, -1.9), (3.7, 3.0, 2.0), "-7a6ac8", coat=0)
    yield
    K((-0.55, 0.9, 1.6), (1.95, 0.45, 1.35), "ff5a7a", n=4)
    K((-0.55, 0.0, 0.75), (1.7, 0.95, 0.4), "ff7a90", n=4)
    for s in (-1, 1):
        K((-0.55 + s * 1.75, 0.0, 1.05), (0.34, 1.0, 0.7), "ff5a7a", n=3)
    with posed((-0.55, -0.15, 0.85), size=0.84):
        a = alien("pera", "azzurro", "boh", (0.6, -1.6, 1.2, "presa"), (-1.3, -1.3, 1.15, "presa"), legs="seduto", look=(0.85, -1, -0.35), open_=0.55, tilt=-6, lift=0.35, pattern=belly("e0e8ff", 1.0, 1.0, 0.85))
        dish(a.top(0, 0) + V((0, 0, 0.35)), (24, 14, 0), 1.0)
        for r in (0.5, 0.85, 1.2):
            T([(a.c.x + 1.0 + math.cos(math.radians(q)) * r, -0.9, a.top(0, 0).z + 1.3 + math.sin(math.radians(q)) * r, 0.045) for q in (15, 35, 55, 75)], "*ff5a6a", 4, 6)
    popcorn((-0.05, -1.85, 1.55), 0.72, (0, 8, 0))
    # il televisore: dentro, un buco nero e nient'altro
    with posed((1.65, -1.75, 0.0), (0, 0, 30), 0.92):
        for s in (-1, 1):
            T([(s * 0.4, 0, 0.7, 0.07), (s * 0.7, 0, 0.0, 0.07)], "c8b0ff", 2)
        K((0, 0, 1.45), (1.0, 0.5, 0.85), "ffa23c", n=5)
        K((-0.12, -0.42, 1.45), (0.75, 0.12, 0.65), "*0a0820", n=5)
        T([(-0.12 + math.cos(i * 0.55) * (0.5 - i * 0.02), -0.6, 1.45 + math.sin(i * 0.55) * (0.4 - i * 0.017), 0.03) for i in range(20)], "*7a5af0", 3, 6)
        for z in (1.75, 1.35):
            S((0.8, -0.48, z), 0.1, "4fe6d2")
        for s in (-1, 1):
            T([(0, 0, 2.25, 0.04), (s * 0.55, 0, 3.0, 0.035)], STEEL, 2, 8)
            S((s * 0.55, 0, 3.0), 0.09, "*ff5a6a")
    return shot(60, 2.85)


def card_115():
    """Cicladorso Senza Patente: il pianeta in testa è in affitto, a parchimetro. Paga in asteroidi."""
    spazio("2a1048", 115, ((-5.4, 1.0, 1.5, "ff7a4a", None),))
    yield
    with posed((-0.35, 0, -0.1), (0, -4, 0), 0.8):
        alien("cubo", "rosa", "denti", (1.65, -1.6, 1.7, "aperta"), (-1.9, -0.9, 4.2, "aperta"), look=(0.8, -1, 0.1), open_=0.7, pattern=spots("viola"), legs="largo")
    with posed((-0.4, 0.1, 4.55)):
        globe((0, 0, 0), 1.35, "4f9aff", None, "*ffd23a", (16, 10, 0), inner=1.3, outer=1.75)
        for x, z, r in ((-0.5, 0.45, 0.45), (0.45, -0.35, 0.5), (0.35, 0.8, 0.3)):
            S((x, -1.2 + 0.4 * abs(x) + 0.3 * abs(z) * abs(z), z), (r, 0.22, r * 0.65), "4fd07a")
        house((-0.15, 0.1, 1.25), 0.32, (0, -4, 0))
    # il parchimetro
    T([(1.85, -0.9, 0.0, 0.11), (1.85, -0.9, 2.9, 0.11)], STEEL, 2)
    K((1.85, -0.9, 0.05), (0.45, 0.35, 0.12), STEEL, n=4)
    K((1.85, -0.9, 3.5), (0.62, 0.36, 0.78), "ff5a7a", n=3)
    B((0.85, 0.1, 0.5), (1.85, -1.26, 3.75), "*171340", bevel=0.05)
    digits((1.85, -1.34, 3.75), "00", 0.5, "*ff5a5a")
    B((0.36, 0.08, 0.08), (1.85, -1.27, 3.2), "*fff04a")
    rays((1.85, -0.9, 3.6), (45, 70, 110, 135), 0.98, 1.3, "*ff5a5a")
    # gli asteroidi contati sul palmo
    for i, (x, z, r) in enumerate(((0.95, 1.95, 0.27), (0.6, 2.05, 0.19), (0.85, 2.35, 0.17))):
        asteroid((x, -1.75, z), r, ("d8b0ff", "ffb070", "a8d8ff")[i], i + 2)
    S((0, 0.4, -1.55), (3.4, 2.4, 1.4), "-7a5ac8", coat=0)
    return shot(58, 2.95)


def card_116():
    """Truruzilla del Gate Sbagliato: la coincidenza per Saturno è partita. Lui ha portato le tende."""
    terminal(116, (("0000", "x"),), "5a3a90", False)
    yield
    for s in (-1, 1):
        T([(s * 2.45, 0.2, 0, 0.12), (s * 2.45, 0.2, 3.1, 0.12)], GOLD, 2)
        S((s * 2.45, 0.2, 3.2), 0.24, GOLD)
        K((s * 2.45, 0.2, 0.06), (0.5, 0.4, 0.1), GOLD, n=4)
    # l'amaca fatta col nastro della coda
    poly_ = [(-2.4 + i * 0.4, 0.2, 2.75 - 1.35 * math.sin(math.pi * i / 12) ** 0.8) for i in range(13)]
    T([(*p, 0.12 + 0.5 * math.sin(math.pi * i / 12)) for i, p in enumerate(poly_)], "ff5a8a", 4, 14, squash=0.9)
    with posed((0.35, 0.1, 1.35), (0, -62, 0), 0.82):
        alien("fagiolo", "lime", "riso", None, (-1.35, -1.2, 1.9, "presa"), legs=((-0.35, -0.3, -0.35), (0.55, -0.4, -0.25)), look=(0, -1, 0.1), open_=0.42, pattern=hoops("menta", 5), lift=0.3)
    T([(-2.1, -0.55, 2.55, 0.1), (-0.5, -0.75, 1.35, 0.14), (0.8, -0.7, 1.15, 0.14), (2.1, -0.55, 2.5, 0.1)], "ff5a8a", 8, squash=1.6)
    # la casa: bucato, abat-jour, pianta, tappeto
    T([(-2.45, 0.6, 5.0, 0.03), (0, 0.6, 4.7, 0.03), (2.6, 0.6, 5.1, 0.03)], "f2f4ff", 8)
    for x, c in ((-1.6, "ffa23c"), (-0.4, "4fe6d2"), (0.95, "b98aff")):
        poly([(x - 0.42, 0.6, 4.85), (x + 0.42, 0.6, 4.85), (x + 0.38, 0.6, 4.35), (x + 0.4, 0.6, 3.95), (x + 0.06, 0.6, 3.95), (x, 0.6, 4.3), (x - 0.06, 0.6, 3.95), (x - 0.4, 0.6, 3.95), (x - 0.38, 0.6, 4.35)], c)
        for s in (-1, 1):
            B((0.08, 0.12, 0.2), (x + s * 0.3, 0.55, 4.9), "ffe04a", bevel=0.01)
    disk((0, -1.4, 0.01), 1.9, "7a5af0", (0, 0, 0), 0.05)
    hoop((0, -1.4, 0.05), 1.6, 0.05, "ffd23a")
    T([(-1.75, -1.4, 0, 0.07), (-1.75, -1.4, 1.15, 0.07)], GOLD, 2)
    L([(0.55, 0), (0.3, 0.6), (0, 0.6)], (-1.75, -1.4, 1.05), "ffc86a")
    L([(0, 0), (0.35, 0), (0.45, 0.6), (0, 0.6)], (1.9, -1.4, 0), "ff8a4a")
    for r in (-50, -20, 12, 45):
        with posed((1.9, -1.4, 0.55), (0, r, 0)):
            S((0, 0, 0.55), (0.18, 0.06, 0.55), "4fd07a")
    suitcase((0.35, -1.6, 0.05), (0, 0, 6), 0.55, "4fe6d2")
    clock((0.35, -1.6, 1.28), 0.3, 5, 25, bells=True)
    return shot(58, 2.85)


def card_117():
    """Morrurello il Clandestino: quattromila lingue, e una bocca per ciascuna."""
    stiva(117, "4a2f90")
    yield
    for i, (x, y, w, c) in enumerate(((0, 0, 1.5, "ff7a6a"), (0.15, 0, 1.4, "4fe6d2"), (-0.1, 0, 1.45, "ffd23a"))):
        B((w * 2, 1.7, 0.42), (x, y, 0.24 + i * 0.44), c, (0, 0, 6 - 6 * i), bevel=0.04)
        B((w * 1.9, 0.1, 0.28), (x, y - 0.84, 0.24 + i * 0.44), "fff0d0", (0, 0, 6 - 6 * i), bevel=0.01)
    with posed((0, 0, 1.35), size=0.92):
        beast([((0, 0, 1.45), (1.5, 1.25, 1.5)), ((0, 0, 2.6), (1.15, 1.0, 0.8))], [], "turchese", ((-0.42, 2.75, 0.4), (0.42, 2.75, 0.4)), ("grande", 0, 1.75, 0.5, 0.22), (((2.0, -1.0, 2.6), "punta", (1.3, -0.1, 1.5)), ((-2.0, -1.0, 2.1), "aperta", (-1.3, -0.1, 1.5))), spots("azzurro"), look=(0.2, -1, 0.1), open_=0.7, iris="7a3af0")
        # le altre bocche, ognuna col suo accento
        for x, z, w, kind in ((-0.85, 1.1, 0.3, "o"), (0.8, 1.15, 0.32, "riso"), (0.0, 0.75, 0.36, "lingua")):
            y = -1.25 * math.sqrt(max(0.05, 1 - (x / 1.5) ** 2 - ((z - 1.45) / 1.5) ** 2)) - 0.02
            S((x, y, z), (w, 0.09, w * (0.8 if kind == "o" else 0.5)), "*4a1040")
            T([(x + math.cos(q * math.tau / 12) * w, y - 0.05, z + math.sin(q * math.tau / 12) * w * (0.8 if kind == "o" else 0.5), 0.06) for q in range(13)], "ff7ab0", 3, 8)
            if kind == "lingua":
                T([(x, y - 0.06, z - 0.05, 0.16), (x + 0.03, y - 0.25, z - 0.28, 0.15), (x + 0.05, y - 0.22, z - 0.5, 0.09)], "ff5a7a", squash=0.5)
            if kind == "riso":
                for q in (-0.12, 0.08):
                    B((0.14, 0.06, 0.12), (x + q, y - 0.08, z + 0.09), WHITE, bevel=0.01)
    # i fumetti: segni inventati, nessuna lettera
    bub = (((-1.85, -0.6, 5.4), "ff7cc0", -1), ((1.75, -0.6, 5.65), "ffe04a", 1), ((0.0, -0.2, 6.35), "a6f04a", 0))
    for n, ((x, y, z), c, s) in enumerate(bub):
        S((x, y, z), (0.82, 0.12, 0.6), "f2f4ff", coat=0)
        poly([(x - s * 0.1 - 0.2, y, z - 0.45), (x - s * 0.1 + 0.2, y, z - 0.45), (x - s * 0.55, y, z - 0.98)], "f2f4ff", 0.1)
        ink = {0: "d8307a", 1: "7a3af0", 2: "1a8a6a"}[n]
        if n == 0:
            T([(x + math.cos(i * 0.6) * i * 0.022, y - 0.16, z + math.sin(i * 0.6) * i * 0.022, 0.045) for i in range(17)], ink, 3, 6)
            S((x + 0.5, y - 0.12, z), 0.07, ink)
            S((x - 0.5, y - 0.12, z), 0.07, ink)
        elif n == 1:
            for q in (-0.32, 0.02, 0.36):
                poly([(x + q - 0.14, y - 0.16, z - 0.18), (x + q + 0.14, y - 0.16, z - 0.18), (x + q, y - 0.16, z + 0.14)], ink)
                S((x + q, y - 0.16, z + 0.26), 0.06, ink)
        else:
            T([(x - 0.45 + i * 0.15, y - 0.16, z + 0.14 * math.sin(i * 1.6), 0.045) for i in range(7)], ink, 5, 6)
            hoop((x, y - 0.16, z), 0.32, 0.035, ink, (90, 0, 0))
    return shot(56, 3.35)


def card_118():
    """Froruzilla dell'Anello Sporco: è un piatto di plastica. Vola per orgoglio, e un po' per il sugo."""
    prato(118, True, "20164e", False)
    yield
    with posed((0, 0, 2.05), (8, -7, 0)):
        L([(0, -0.1), (1.3, -0.1), (1.6, 0.1), (2.35, 0.3), (2.35, 0.4), (1.55, 0.22), (1.25, 0.03), (0, 0.03)], (0, 0, 0), "e8ecff", coat=0.9)
        for i in range(18):
            q = i * math.tau / 18
            T([(math.cos(q) * 1.65, math.sin(q) * 1.65, 0.23, 0.03), (math.cos(q) * 2.3, math.sin(q) * 2.3, 0.4, 0.03)], "9aa8f0", 2, 6)
        S((0.2, 0, 0.05), (1.15, 1.1, 0.06), "ff5a4a", coat=0.9)
        for x, y, z in ((1.75, -1.35, 0.2), (-1.9, -1.1, 0.25), (0.4, -2.2, 0.25)):
            T([(x * 0.85, y * 0.85, z, 0.13), (x, y, z + 0.08, 0.17), (x * 1.02, y * 1.02, z - 0.35, 0.09)], "ff5a4a", coat=0.9)
        # uno spaghetto superstite
        T([(-1.0 + i * 0.16, -1.35 - 0.12 * math.sin(i * 1.3), 0.12 + 0.05 * (i % 2), 0.055) for i in range(9)], "ffe08a", 4, 8)
        with posed((0, 0.1, 0.1), size=0.86):
            a = alien("goccia", "giallo", "riso", (1.05, -0.95, 0.95, "presa"), (-1.05, -0.95, 0.95, "presa"), legs="largo", look=(0.5, -1, 0.5), open_=0.5, tilt=12, pattern=belly("fff8d0"))
            hoop((a.c.x, -0.05, a.c.z - 0.75), 0.98, 0.17, "ff4a7a")
            T([(-0.8, 0.2, a.c.z - 0.7, 0.2), (-1.6, 0.3, a.c.z - 0.45, 0.26), (-2.3, 0.4, a.c.z - 0.75, 0.28), (-2.95, 0.4, a.c.z - 0.35, 0.14)], "ff4a7a", squash=0.4)
        for s in (-1, 1):
            with posed((s * 1.75, 0.7, 0.4), (0, s * 14, 0), 0.85):
                T([(0, 0, 0, 0.08), (0, 0, 1.3, 0.09)], "4fe6d2", 2)
                K((0, 0, 1.5), (0.27, 0.07, 0.2), "4fe6d2", n=4)
                for q in (-0.2, 0, 0.2):
                    T([(q, 0, 1.6, 0.05), (q, 0, 2.05, 0.04)], "4fe6d2", 2, 8)
    for x, w in ((-0.9, 1.0), (0.2, 1.3), (1.2, 0.8)):
        T([(x, -0.6, 1.15, 0.03), (x - 0.1, -0.6, 1.15 - w * 0.7, 0.05)], "*8ff0ff", 2, 6)
    flies((0, -1.5, 5.4), ((-1.6, -0.5), (1.6, -0.2)))
    return shot(60, 2.9)


def card_119():
    """Gnoccopone del Volo Cancellato: la leggenda di chi trovò posto vicino alla Luna."""
    spazio("141c4c", 119, ((-5.2, 11.6, 1.3, "4f9aff", None),))
    S((0, 0, -30.0), (46, 40, 30), "-b0a070", coat=0)
    for x, y, r in ((-3.6, 2.0, 0.7), (3.5, 1.2, 0.6), (3.0, -2.6, 0.5)):
        o = hoop((x, y, 0.12), r, 0.12, "-d8c890")
        o.scale.y = 0.7
    # gli altri, in fila da secoli, girano ancora
    for x, z, s, c in ((-3.5, 8.0, 0.75, "-ff7a6a"), (0.2, 9.6, 0.65, "-4fe6d2"), (3.6, 8.4, 0.75, "-a6f04a")):
        saucer((x, 9, z), (0, 6 * x, 0), s, c, "-ffd23a", "-7fd8ff", patches=False)
    yield
    # le strisce del posto
    for x in (-2.15, 2.15):
        B((0.24, 5.4, 0.06), (x, -0.9, 0.06), "*e8b82a", (0, 0, x * 3))
    B((4.6, 0.24, 0.06), (0, 1.9, 0.06), "*e8b82a")
    with posed((0, 0.35, 0.95), (0, 0, 0), 0.95):
        saucer((0, 0, 0.1), (4, 0, 0), 0.92, "b98aff", "ff7cc0", None, wide=2.1)
        with posed((0, 0.0, 0.3), size=0.84):
            a = alien("palla", "arancio", "riso", (1.75, -1.0, 3.3, "presa"), (-1.75, -1.0, 3.1, "aperta"), legs=None, look=(0.2, -1, 0.2), open_=0.55, pattern=spots("giallo"), lower=0.12)
            # la corona d'alloro
            for i in range(9):
                q = -150 + i * 37.5
                p = a.top(0, 0)
                S((math.cos(math.radians(q)) * 0.95, math.sin(math.radians(q)) * 0.85, p.z - 0.18), (0.3, 0.1, 0.15), "4fd07a", (0, 30, q))
    # la coppa
    with posed((1.6, -0.75, 4.0), (0, 8, 0), 0.8):
        L([(0, 0), (0.4, 0), (0.35, 0.15), (0.1, 0.25), (0.12, 0.55), (0.45, 0.8), (0.6, 1.4), (0.5, 1.4), (0, 1.1)], (0, 0, 0), GOLD, coat=1.0)
        for s in (-1, 1):
            T([(s * 0.5, 0, 0.9, 0.06), (s * 0.85, 0, 1.0, 0.07), (s * 0.85, 0, 1.3, 0.07), (s * 0.55, 0, 1.3, 0.06)], GOLD)
        star((0, -0.58, 1.0), 0.2, "ff5a7a")
    rays((1.7, -0.8, 4.6), (30, 60, 120, 150), 0.85, 1.2, "*fff6a0")
    # i fotografi: due sagome piccole coi lampi
    for x, c in ((-2.05, "turchese"), (1.95, "rosa")):
        with posed((x, -2.0, 0.0), (0, 0, 30 if x < 0 else -30), 0.36):
            alien("goccia", c, "oh", (0.65, -1.4, 2.3, "presa"), (-0.65, -1.4, 2.3, "presa"), look=(0.4 if x < 0 else -0.4, -1, 0.7), open_=1.0)
        star((x, -2.7, 1.75), 0.32, "*ffffff", points=4)
    rng = random.Random(5)
    for i in range(26):
        B((0.13, 0.03, 0.2), (rng.uniform(-2.6, 2.6), rng.uniform(-1.6, 0.6), rng.uniform(3.8, 6.6)), ("ff7cc0", "4fe6d2", "ffe04a", "a6f04a")[i % 4], (rng.uniform(-60, 60), rng.uniform(0, 180), 0), bevel=0.005)
    return shot(58, 3.05)


def card_120():
    """Bugapone il Clandestino: ha visto la fine dell'universo, in prima fila. Era un lunedì."""
    B((80, 0.1, 60), (0, 26, 10), ".120a34", bevel=0.01)
    k._flat[("fbf7ee", 1.0, 0.0)] = vivid("e6ebff", 1.0, 0.22)
    # l'universo che va giù per lo scarico
    c = V((1.2, 20, 9.2))
    for arm_, col in ((0, "*7a3ac8"), (2.1, "*c03a9a"), (4.2, "*2f7ac0")):
        T([(c.x + math.cos(arm_ + i * 0.28) * (0.9 + i * 0.235), 20 - i * 0.02, c.z + math.sin(arm_ + i * 0.28) * (0.9 + i * 0.235) * 0.72, 0.1 + i * 0.022) for i in range(26)], col, 3, 8)
    rng = random.Random(12)
    for i in range(46):
        a, r = rng.uniform(0, math.tau), rng.uniform(1.6, 9.5)
        S((c.x + math.cos(a) * r, 19.4, c.z + math.sin(a) * r * 0.8), rng.uniform(0.06, 0.15), ("*f2f4ff", "*ffe9a0", "*ffb0dc")[i % 3])
    S((c.x, 19.3, c.z), (1.3, 0.2, 0.95), "*05020f")
    hoop((c.x, 19.2, c.z), 1.25, 0.16, "-b4c4e8", (90, 0, 0)).scale = (1, 0.75, 1)
    for i in range(3):
        T([(c.x - 0.9 + i * 0.9, 19.0, c.z - 0.75, 0.08), (c.x - 0.9 + i * 0.9, 19.0, c.z + 0.75, 0.08)], "-b4c4e8", 2, 8)
    for a, r, q, col, ring in ((3.6, 5.2, 0.85, "ff8a4a", "*ffd23a"), (0.5, 4.0, 0.7, "4fe6d2", None), (2.3, 3.4, 0.55, "ff7cc0", None), (5.5, 3.2, 0.5, "a6f04a", None)):
        globe((c.x + math.cos(a) * r, 18.6, c.z + math.sin(a) * r * 0.75), q, col, None, ring, (24, 20, 0), dark=True)
    S((0, 2.6, -4.0), (5.6, 4.6, 4.2), "-7a6ac8", coat=0)
    yield
    # la sdraio
    for y in (-0.75, 0.75):
        T([(-2.1, y, 3.1, 0.09), (0.3, y, 0.75, 0.09), (2.1, y, 1.05, 0.09)], "ffd9a0", 2)
        T([(-1.6, y, 0.1, 0.08), (0.1, y, 1.6, 0.08)], "ffd9a0", 2)
    T([(-1.95, 0, 3.0, 0.62), (-0.7, 0, 1.75, 0.66), (0.35, 0, 0.98, 0.68), (1.9, 0, 1.15, 0.6)], "ff5a7a", 6, squash=0.9)
    with posed((-0.25, -0.25, 1.0), (0, -24, 14), 0.86):
        a = alien("fagiolo", "azzurro", "muso", (1.55, -1.35, 1.5, "presa"), (-1.5, -1.1, 1.3, "aperta"), legs=((0.75, -1.1, 0.35), (1.5, -0.8, 0.55)), look=(0.6, -1, 0.3), open_=0.35, tilt=0, lower=0.18, pattern=spots("viola"), lift=0.4)
        with posed(a.top(0, -0.1) + V((0, 0, -0.12)), (0, -8, 0), 0.62):
            L([(1.2, 0), (1.15, 0.45), (0.7, 0.95), (0, 1.1)], (0, 0, 0), "ff8a4a", coat=0.2)
            for i in range(9):
                q = i * math.tau / 9
                S((math.cos(q) * 1.15, math.sin(q) * 1.15, 0.08), 0.24, "f2f4ff", coat=0)
            S((0, 0, 1.2), 0.3, "f2f4ff", coat=0)
    popcorn((1.55, -1.6, 1.5), 0.68, (0, 6, 0))
    # il calendario: sei giorni segnati e il lunedì cerchiato
    with posed((-1.95, -1.7, 1.05), (0, -8, 0), 0.95):
        B((1.35, 0.1, 1.35), (0, 0, 0), "f2f4ff", bevel=0.03)
        B((1.35, 0.14, 0.34), (0, -0.01, 0.55), RED, bevel=0.03)
        for j in range(3):
            for i in range(4):
                B((0.17, 0.08, 0.15), (-0.45 + i * 0.3, -0.05, 0.2 - j * 0.29), "9aa4e0", bevel=0.01)
        hoop((-0.45, -0.12, 0.2), 0.19, 0.045, "*ff3a50", (90, 0, 0))
        for s in (-0.35, 0.35):
            hoop((s, -0.05, 0.74), 0.12, 0.035, STEEL, (0, 90, 0))
    L([(0, 0), (0.28, 0), (0.34, 0.65), (0, 0.65)], (2.15, -1.0, 0.2), "4fe6d2")
    T([(2.2, -1.0, 0.8, 0.04), (2.35, -1.0, 1.35, 0.04)], "ff7cc0", 2)
    return shot(58, 3.0)


if __name__ == "__main__":
    k.draw_cards("SPA", globals())
