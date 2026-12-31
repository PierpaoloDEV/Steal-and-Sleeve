"""Le illustrazioni del set Invenzioni Mai Funzionate (#228): macchine vive che falliscono e i loro inventori.

    uv run --no-project --with pillow blender/cards/make.py INV <cartella> 51 97 113

I numeri sono quelli stampati sulle carte (da 1 a 120). Ogni luogo ha il pavimento a z = 0 e il
protagonista verso (0, 0, 0), che guarda -Y. La scena segue il titolo della carta: "della Scintilla"
ha a che fare con l'elettricità, "del Bullone in Più" con il pezzo che avanza.

A matita tutto tende a impallidire: qui i luoghi (`luogo`) restano chiari e il resto usa pastelli più
carichi e contorni più grossi, così chi sta davanti si stacca dal foglio. Le scritte non ci sono mai,
solo cifre e segni.
"""
import functools
import math
import os
import random
import sys
from types import SimpleNamespace

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bmesh  # noqa: E402
import ink_kit as k  # noqa: E402
import monsters  # noqa: E402
import props  # noqa: E402
import set_olt  # noqa: E402
import set_par  # noqa: E402
from ink_kit import V, ball, box, lathe, tube  # noqa: E402
from monsters import INK, posed  # noqa: E402
from set_olt import digits, form, ribbon  # noqa: E402
from set_par import MOUTHS, beast, no_shadow, stripes, view  # noqa: E402

# i cinque colori del set (SPEC §7.1), più accesi, e quelli per variare: chiaro e scuro
monsters.COLORS.update({
    "rame": ("f08040", "a03c2c"), "acqua": ("38c8b0", "1a6a78"), "ruggine": ("d8542c", "7c2430"), "ottone": ("ffc42e", "b8641c"), "ferro": ("8c9cc0", "3c4668"),
    "rosso": ("f4483c", "981c3c"), "blu": ("3c86f0", "223c94"), "verde": ("58c04c", "1c6a50"), "viola": ("9c66f0", "46248c"), "rosa": ("ff7eac", "b02c74"),
    "cartone": ("e8b880", "b07848"), "panna": ("fff0c8", "d8ac94"), "lime": ("b4e034", "4c8c30"), "cielo": ("74c8fa", "2c6cb8"), "carbone": ("5c5878", "24203c"),
    "pesca": ("ffbe90", "c8605c"), "oliva": ("a8c450", "4c6c34"), "malva": ("d890e8", "74389c"), "mare": ("50b4d8", "20588c"), "limone": ("fff04c", "cc8c20"),
})
for _n, (_a, _b) in list(monsters.COLORS.items()):
    # le ombre a matita sono già scure: il tono basso si avvicina a quello chiaro
    monsters.COLORS[_n] = (_a, "".join("%02x" % round(int(_a[i:i + 2], 16) * 0.42 + int(_b[i:i + 2], 16) * 0.58) for i in (0, 2, 4)))
WHITE, STEEL, GOLD, RED, WOOD, BLUE, BLACK, RUST = "fffcf4", "b4c0d8", "ffc42e", "ee3a34", "c8783c", "2c62b8", "38324c", "c8542c"
GREEN, SKY_, PINK, ORANGE, CARD = "4cb84c", "8ed8ff", "ff86b0", "ff8a2c", "dca468"


# ---------------------------------------------------------------- i pastelli

SOFT = False
GRAIN = {"vivo": (0.0, 0.03, 0.12, 0.3), "luogo": (0.3, 0.42, 0.54, 0.7), "luce": (0.0, 0.03, 0.1, 0.24)}


def grain(mat, kind):
    """Quanta carta si vede tra i tratti: è la seconda metà della tinta di `ink_kit.toon` a matita."""
    for n in mat.node_tree.nodes:
        if n.type == "VALTORGB":
            e = n.color_ramp.elements
            if len(e) == 4 and abs(e[1].position - 0.45) < 0.01:
                for el, v in zip(e, GRAIN[kind]):
                    el.color = (v, v, v, 1)
    return mat


def flat(color, coat=0.0, glow=0.0, **_):
    """`ink_kit.flat` coi pastelli carichi; dentro un `luogo` restano chiari."""
    key = (color, coat, glow, SOFT)
    if key not in k._flat:
        k._flat[key] = grain(k.toon(color, color, glow, coat), "luogo" if SOFT else "luce" if glow else "vivo")
    return k._flat[key]


_skin, _ink = k.skin, k.ink


def skin(name, coat=0.0, line=None):
    return grain(_skin(name, coat, line), "vivo")


def ink(creature):
    """Il contorno della creatura più grosso e più scuro di quello di `ink_kit`."""
    _ink(creature)
    for ls in k.bpy.context.view_layer.freestyle_settings.linesets:
        st, fat = ls.linestyle, 1.75 if ls.name.startswith("creatura") else 1.15
        st.thickness *= fat
        st.alpha = 0.95
        for m in st.thickness_modifiers:
            m.value_max *= fat
        for g in (q for q in st.geometry_modifiers if hasattr(q, "amplitude")):
            g.amplitude *= 0.7


k.skin, k.ink = skin, ink
for _m in (k, monsters, props, set_par, set_olt):
    _m.flat = flat


FANGS, _teeth = True, set_par.teeth


def teeth(rows, color=WHITE):
    """Gli inventori hanno i dentoni quadri, le macchine i denti a punta."""
    if FANGS:
        return _teeth(rows, color)
    for a, b, r in rows:
        a, b = V(a), V(b)
        w = r * (1.5 if len(rows) > 1 else 1.9)
        with posed((a + b) / 2, (0, 0, 0)):
            box("dentone", (w, 0.12, (b - a).length * 0.95), flat(color, 0.4), bevel=0.04)


set_par.teeth = teeth


def luogo(f):
    """Un posto: tutto quello che si crea dentro è pallido."""
    @functools.wraps(f)
    def made(*a, **kw):
        global SOFT
        SOFT = True
        try:
            return f(*a, **kw)
        finally:
            SOFT = False
    return made


def prop(f):
    """Un oggetto fatto attorno all'origine, che si mette con (at, rot, size) prima degli altri argomenti."""
    @functools.wraps(f)
    def made(at=(0, 0, 0), rot=(0, 0, 0), size=1.0, *a, **kw):
        with posed(at, rot if isinstance(rot, tuple) else (0, rot, 0), size):
            return f(*a, **kw)
    return made


# ---------------------------------------------------------------- i tratti: scatole, palle, tubi, torniti, sagome

def C(size, at, color, rot=(0, 0, 0), b=0.05, coat=0.25, glow=0):
    return box("scatola", size, flat(color, coat, glow), at, rot if isinstance(rot, tuple) else (0, rot, 0), bevel=b)


def S(at, size, color, rot=(0, 0, 0), coat=0.35, glow=0):
    return ball("palla", at, size, flat(color, coat, glow), rot)


def T(pts, color, r=0.08, per=6, seg=12, coat=0.25, glow=0, squash=1.0):
    return tube("tubo", [(*p, r) if len(p) == 3 else p for p in pts], flat(color, coat, glow), per=2 if len(pts) == 2 else per, seg=seg, squash=squash)


def L(profile, at, color, rot=(0, 0, 0), seg=36, coat=0.35, glow=0):
    return lathe("tornito", profile, flat(color, coat, glow), at, rot if isinstance(rot, tuple) else (0, rot, 0), seg=seg)


def D(r, at, color, thick=0.1, coat=0.25, glow=0, rot=(90, 0, 0), seg=36):
    """Un disco rivolto verso -Y."""
    return L([(0, 0), (r, 0), (r, thick), (0, thick)], at, color, rot, seg, coat, glow)


def P(points, at, color, rot=(0, 0, 0), thick=0.12, coat=0.15, glow=0):
    """Una sagoma piatta (x, z) rivolta verso -Y."""
    bm = bmesh.new()
    f, b = ([bm.verts.new((x, y, z)) for x, z in points] for y in (-thick / 2, thick / 2))
    bm.faces.new(f)
    bm.faces.new(b[::-1])
    for i in range(len(points)):
        j = (i + 1) % len(points)
        bm.faces.new((f[i], b[i], b[j], f[j]))
    o = k.link("sagoma", k.mesh_of(bm), flat(color, coat, glow))
    o.data.shade_flat()
    return k.place(o, at, rot if isinstance(rot, tuple) else (0, rot, 0))


def ring(r, at, color, thick=0.08, rot=(0, 0, 0), a0=0, a1=360, coat=0.3, glow=0, wide=1.0):
    n = max(6, abs(a1 - a0) // 15)
    with posed(at, rot):
        T([(math.cos(math.radians(a0 + (a1 - a0) * i / n)) * r * wide, 0, math.sin(math.radians(a0 + (a1 - a0) * i / n)) * r) for i in range(n + 1)], color, thick, 3, 10, coat, glow)


def star(n, r0, r1, seed=None, turn=0):
    rng = random.Random(seed)
    return [(math.cos(a) * q, math.sin(a) * q) for i in range(2 * n) for a in (turn + i * math.pi / n,) for q in ((r1 if i % 2 else r0) * (rng.uniform(0.82, 1.15) if seed is not None else 1),)]


# ---------------------------------------------------------------- gli effetti

def lines(at, angles, near, far, color=BLACK, thick=0.05):
    """Le lineette di sorpresa: a matita sono scure, sul blu si fanno bianche."""
    c = V(at)
    for a in angles:
        d = V((math.cos(math.radians(a)), 0, math.sin(math.radians(a))))
        T([(*(c + d * near), thick * 0.6), (*(c + d * far), thick)], color, glow=1, seg=8)


def boom(at, r=2.0, seed=1, colors=(RED, ORANGE, "ffe648", WHITE)):
    """Lo scoppio a punte, uno strato sull'altro."""
    x, y, z = at
    for i, c in enumerate(colors):
        q = r * (1 - 0.23 * i)
        P(star(11, q, q * 0.62, seed + i, i * 0.2), (x, y - 0.14 * i, z), c, thick=0.08, glow=1)


def smoke(rows, color="544e70", seed=1):
    """Il fumo nero: (x, y, z, raggio), ogni nuvola è un mucchio di palle."""
    rng = random.Random(seed)
    for x, y, z, r in rows:
        S((x, y, z), r, color, coat=0)
        for i in range(5):
            a = i * 1.257 + rng.random()
            S((x + math.cos(a) * r * 0.75, y - 0.1 + rng.uniform(-0.1, 0.1), z + math.sin(a) * r * 0.65), r * rng.uniform(0.45, 0.68), color, coat=0)


def trail(a, b, r0, r1, n=6, color="544e70", seed=1, wave=0.3):
    """Una scia di fumo da `a` a `b`."""
    a, b = V(a), V(b)
    smoke([(*(a.lerp(b, i / (n - 1)) + V((math.sin(i * 1.9) * wave, 0, 0))), r0 + (r1 - r0) * i / (n - 1)) for i in range(n)], color, seed)


@prop
def zap(color="ffe428", thick=0.16):
    """Un fulmine: la punta in basso, alto 2."""
    P([(-0.05, 1.0), (0.55, 1.0), (0.2, 0.28), (0.62, 0.28), (-0.3, -1.0), (-0.02, -0.08), (-0.5, -0.08)], (0, 0, 0), color, thick=thick, glow=1)


def sparkle(at, size=1.0, n=6, color="ffe428", turn=0):
    """Le scintille di un corto: raggi gialli a zigzag col contorno."""
    for i in range(n):
        a = math.degrees(math.tau * i / n) + turn
        d = V((math.cos(math.radians(a)), 0, math.sin(math.radians(a))))
        zap(V(at) + d * 0.72 * size, (0, -a - 90, 0), 0.3 * size, color)


def rain(spots_, color="58b4f0", size=1.0, tilt=0.0):
    for x, y, z in spots_:
        T([(x + tilt * 0.4 * size, y, z + 0.42 * size, 0.012), (x + tilt * 0.12 * size, y, z + 0.12 * size, 0.075 * size), (x, y, z, 0.1 * size)], color, per=4, coat=0.6)


def zeds(at, size=1.0, color=BLUE):
    x, y, z = at
    for i in range(3):
        q = size * (0.15 + i * 0.07)
        c = V((x + i * 0.42 * size, y, z + i * 0.55 * size))
        corners = [c + V(p) * q for p in ((-1, 0, 1), (1, 0, 1), (-1, 0, -1), (1, 0, -1))]
        for u, v in zip(corners, corners[1:]):
            T([u, v], color, 0.055 * size, seg=8, glow=1)


def whoosh(rows, y=-1.0, color="7c90b8", r=0.05):
    """Le linee della corsa: (x da, x a, z)."""
    for a, b, z in rows:
        T([(a, y, z, r), (b, y, z, r * 0.3)], color, seg=8, glow=1)


def fall(rows, y=-1.0, color="7c90b8", r=0.05):
    """Le linee della caduta: (x, z da, z a)."""
    for x, a, b in rows:
        T([(x, y, a, r), (x, y, b, r * 0.3)], color, seg=8, glow=1)


# ---------------------------------------------------------------- la minuteria dell'officina

@prop
def gear(r=1.0, n=10, color=GOLD, hole=0.3, thick=0.3, hub=None):
    pts = []
    for i in range(n):
        for da, q in ((-0.3, 1), (-0.18, 1.24), (0.18, 1.24), (0.3, 1)):
            a = (i + da) * math.tau / n
            pts.append((math.cos(a) * r * q, math.sin(a) * r * q))
    P(pts, (0, 0, 0), color, thick=thick)
    if hole:
        D(hole * r, (0, -thick / 2 + 0.04, 0), hub or BLACK, 0.1)


@prop
def bolt(color=STEEL, length=1.1, wear=None):
    """Un bullone dritto: la testa esagonale in cima, lungo -Z."""
    L([(0, 0), (0.42, 0), (0.42, 0.34), (0.3, 0.42), (0, 0.42)], (0, 0, 0), color, seg=6, coat=0.7)
    L([(0, -length), (0.17, -length), (0.2, -length + 0.06), (0.2, 0), (0, 0)], (0, 0, 0), color, seg=20, coat=0.7)
    for i in range(int(length / 0.2)):
        T([(math.cos(q * math.tau / 10) * 0.21, math.sin(q * math.tau / 10) * 0.21, -length + 0.12 + (i + q / 10) * 0.18) for q in range(11)], "6c7898", 0.035, 2, 6)


@prop
def nut(color=GOLD, r=0.4):
    """Un dado visto di fronte."""
    L([(r * 0.5, 0), (r, 0), (r, 0.26), (r * 0.5, 0.26), (r * 0.5, 0)], (0, 0.13, 0), color, (90, 0, 0), 6, 0.7)


def spring(a, b, r=0.3, turns=6, color=STEEL, thick=0.07, r2=None):
    """Una molla da `a` a `b`."""
    a, b = V(a), V(b)
    way = (b - a).normalized()
    u = way.cross(V((0, 1, 0)) if abs(way.y) < 0.9 else V((1, 0, 0))).normalized()
    w = way.cross(u)
    n = turns * 10
    pts = []
    for i in range(n + 1):
        t, q = i / n, i * math.tau / 10
        rr = r + ((r2 if r2 is not None else r) - r) * t
        pts.append((*(a.lerp(b, t) + (u * math.cos(q) + w * math.sin(q)) * rr), thick))
    tube("molla", pts, flat(color, 0.5), per=2, seg=8)


@prop
def propeller(r=1.3, blades=2, color=RED, turn=15, hub=GOLD):
    """Un'elica che gira attorno a Z, vista da davanti e un po' da sopra."""
    for i in range(blades):
        a = turn + 360 * i / blades
        with posed((0, 0, 0), (0, 0, a)):
            box("pala", (r, 0.42, 0.09), flat(color, 0.4), (r * 0.55, 0, 0), (24, 0, 0), bevel=0.04)
    L([(0, -0.14), (0.17, -0.14), (0.17, 0.12), (0, 0.24)], (0, 0, 0), hub, coat=0.7)


@prop
def lampada(color="fff6b8", lit=False, face=None):
    """Una lampadina di vetro: la ghiera nell'origine, il vetro in alto."""
    L([(0, 0), (0.2, 0.0), (0.24, 0.12), (0.24, 0.42), (0, 0.42)], (0, 0, 0), STEEL, coat=0.8)
    for z in (0.12, 0.24, 0.36):
        ring(0.25, (0, 0, z), "7c88a4", 0.035, (90, 0, 0))
    L([(0.22, 0.4), (0.34, 0.6), (0.58, 0.95), (0.62, 1.3), (0.45, 1.65), (0, 1.8)], (0, 0, 0), "fff04c" if lit else color, coat=0.8, glow=1 if lit else 0)
    T([(-0.18, -0.6, 0.85), (-0.22, -0.66, 1.25), (-0.08, -0.66, 1.1), (0.06, -0.66, 1.28), (0.2, -0.66, 1.1), (0.18, -0.6, 0.85)], "8c5a34", 0.03, 3, 8)


@prop
def funnel(color=GOLD, r=0.8):
    """Un imbuto col beccuccio in su: si porta in testa."""
    L([(r, 0), (r * 1.04, 0.06), (0.2, r * 0.95), (0.13, r * 1.75), (0.09, r * 1.75), (0.09, r)], (0, 0, 0), color, coat=0.7)


@prop
def hammer(color=RED):
    T([(0, 0, -1.0), (0, 0, 0.7)], WOOD, 0.09)
    C((0.95, 0.34, 0.36), (0, 0, 0.8), color, b=0.08)


@prop
def spanner(color=STEEL, l=1.7):
    """Una chiave inglese di fronte."""
    P([(-0.13, -l / 2), (0.13, -l / 2), (0.13, l / 2 - 0.2), (0.42, l / 2 + 0.05), (0.42, l / 2 + 0.5), (0.18, l / 2 + 0.55), (0.16, l / 2 + 0.18), (-0.16, l / 2 + 0.18), (-0.18, l / 2 + 0.55), (-0.42, l / 2 + 0.5), (-0.42, l / 2 + 0.05), (-0.13, l / 2 - 0.2)], (0, 0, 0), color, thick=0.2, coat=0.7)


@prop
def screwdriver(color=ORANGE):
    T([(0, 0, 0.2), (0, 0, 1.2)], STEEL, 0.07, coat=0.7)
    T([(0, 0, -0.6, 0.18), (0, 0, 0.0, 0.2), (0, 0, 0.25, 0.12)], color)


@prop
def patent(paper=WHITE, ribbon_=RED, w=1.5, h=1.95, seal="ruota"):
    """Un brevetto: il foglio, uno schizzo, le righe e la coccarda."""
    C((w, 0.06, h), (0, 0, 0), paper, b=0.02)
    ring(0.26, (0, -0.06, h * 0.2), BLUE, 0.035)
    if seal == "ruota":
        for a in range(0, 180, 45):
            c, s = math.cos(math.radians(a)) * 0.4, math.sin(math.radians(a)) * 0.4
            T([(-c, -0.06, h * 0.2 - s), (c, -0.06, h * 0.2 + s)], BLUE, 0.025, seg=6)
    for i in range(3):
        C((w * (0.7 - 0.15 * (i % 2)), 0.08, 0.06), (0, 0, -h * 0.08 - i * 0.18), "8c98b8", b=0.01)
    rosette((w * 0.3, -0.1, -h * 0.36), 0, 0.62, ribbon_)


@prop
def rosette(color=RED, mid=GOLD):
    """La coccarda coi due nastri."""
    for s in (-1, 1):
        P([(s * 0.05, 0), (s * 0.4, 0), (s * 0.55, -1.0), (s * 0.32, -0.8), (s * 0.12, -1.0)], (0, 0.03, 0), color, thick=0.06)
    P(star(12, 0.55, 0.44), (0, -0.05, 0), color, thick=0.1)
    D(0.3, (0, -0.1, 0), mid, 0.06)


SKETCH = {
    "razzo": [[(0, 1), (0.35, 0.5), (0.35, -0.4), (-0.35, -0.4), (-0.35, 0.5), (0, 1)], [(0.35, -0.1), (0.7, -0.6), (0.35, -0.4)], [(-0.35, -0.1), (-0.7, -0.6), (-0.35, -0.4)], [(-0.15, -0.5), (0, -1), (0.15, -0.5)], "o0,.35,.16"],
    "elica": ["o0,0,.18", [(0.15, 0.1), (0.5, 0.5), (0.95, 0.35), (0.6, 0.05), (0.18, 0)], [(-0.15, -0.1), (-0.5, -0.5), (-0.95, -0.35), (-0.6, -0.05), (-0.18, 0)], [(0, -0.2), (0, -0.95)]],
    "ruota": ["o0,0,.8", "o0,0,.2", [(0, 0.2), (0, 0.8)], [(0, -0.2), (0, -0.8)], [(0.2, 0), (0.8, 0)], [(-0.2, 0), (-0.8, 0)]],
    "quadra": [[(-0.7, -0.7), (0.7, -0.7), (0.7, 0.7), (-0.7, 0.7), (-0.7, -0.7)], "o0,0,.18", [(0, 0.2), (0, 0.7)], [(0, -0.2), (0, -0.7)], [(0.2, 0), (0.7, 0)], [(-0.2, 0), (-0.7, 0)]],
    "robot": [[(-0.4, 0.3), (0.4, 0.3), (0.4, 0.9), (-0.4, 0.9), (-0.4, 0.3)], [(-0.5, -0.5), (0.5, -0.5), (0.5, 0.15), (-0.5, 0.15), (-0.5, -0.5)], "o-.18,.62,.1", "o.18,.62,.1", [(-0.5, 0), (-0.9, -0.3)], [(0.5, 0), (0.9, 0.35)], [(-0.25, -0.5), (-0.25, -0.95)], [(0.25, -0.5), (0.25, -0.95)]],
    "lampada": ["o0,.25,.55", [(-0.22, -0.28), (-0.22, -0.75), (0.22, -0.75), (0.22, -0.28)], [(-0.22, -0.5), (0.22, -0.5)], [(-0.15, 0.0), (-0.1, 0.3), (0.1, 0.1), (0.15, 0.35)]],
    "ombrello": [[(-0.85, 0.2), (-0.6, 0.7), (0, 0.95), (0.6, 0.7), (0.85, 0.2), (-0.85, 0.2)], [(0, 0.2), (0, -0.75), (0.15, -0.92), (0.32, -0.75)]],
    "ingranaggio": ["o0,0,.55", "o0,0,.2", *[[(math.cos(a) * 0.55, math.sin(a) * 0.55), (math.cos(a) * 0.85, math.sin(a) * 0.85)] for a in (i * math.tau / 8 for i in range(8))]],
    "molla": [[(0.4 if i % 2 else -0.4, 0.9 - i * 0.2) for i in range(10)]],
}


def sketch(kind, at, size=1.0, color="ffffff", thick=0.035):
    """Un disegno a sole linee, rivolto verso -Y."""
    x, y, z = at
    for q in SKETCH[kind]:
        if isinstance(q, str):
            a, b, r = map(float, q[1:].split(","))
            ring(r * size, (x + a * size, y, z + b * size), color, thick, glow=1)
        else:
            for u, v in zip(q, q[1:]):
                T([(x + u[0] * size, y, z + u[1] * size), (x + v[0] * size, y, z + v[1] * size)], color, thick, seg=6, glow=1)


@prop
def blueprint(kind="robot", w=2.2, h=2.6, color=BLUE):
    """Il progetto: foglio blu, disegno bianco, gli angoli arricciati."""
    C((w, 0.05, h), (0, 0, 0), color, b=0.02, coat=0)
    for i in (-1, 1):
        T([(-w * 0.44, -0.05, i * h * 0.44), (w * 0.44, -0.05, i * h * 0.44)], "bcd8ff", 0.02, seg=6, glow=1)
        T([(i * w * 0.44, -0.05, -h * 0.44), (i * w * 0.44, -0.05, h * 0.44)], "bcd8ff", 0.02, seg=6, glow=1)
    sketch(kind, (0, -0.07, 0), min(w, h) * 0.38)


@prop
def lever(color=RED, angle=25, base=BLACK):
    C((0.6, 0.5, 0.22), (0, 0, 0.11), base)
    with posed((0, 0, 0.2), (0, angle, 0)):
        T([(0, 0, 0), (0, 0, 0.95)], STEEL, 0.07, coat=0.7)
        S((0, 0, 1.05), 0.2, color, coat=0.7)


@prop
def button(color=RED, base=GOLD, r=0.45):
    """Il bottone che non si deve premere."""
    L([(0, 0), (r * 1.5, 0), (r * 1.4, 0.24), (0, 0.24)], (0, 0, 0), base)
    L([(0, 0.2), (r, 0.2), (r * 0.95, 0.5), (r * 0.6, 0.66), (0, 0.7)], (0, 0, 0), color, coat=0.8)


@prop
def gauge(r=0.45, angle=40, color=GOLD):
    """Un manometro con la lancetta nel rosso."""
    D(r, (0, 0, 0), color, 0.16, 0.6)
    D(r * 0.8, (0, -0.12, 0), WHITE, 0.08)
    ring(r * 0.62, (0, -0.22, 0), RED, 0.05 * r * 2, a0=-20, a1=60)
    d = (math.cos(math.radians(angle)), math.sin(math.radians(angle)))
    T([(-d[0] * r * 0.15, -0.24, -d[1] * r * 0.15), (d[0] * r * 0.62, -0.24, d[1] * r * 0.62)], INK, 0.04)


@prop
def spina(color=BLACK):
    """Una spina coi due poli verso +Z."""
    C((0.46, 0.34, 0.42), (0, 0, 0), color, b=0.1)
    for x in (-0.12, 0.12):
        T([(x, 0, 0.2), (x, 0, 0.55)], GOLD, 0.045, coat=0.8)


@prop
def bomb(color="4c4668", lit=True):
    """Il petardo tondo con la miccia."""
    S((0, 0, 0), 0.6, color, coat=0.8)
    L([(0, 0), (0.2, 0), (0.2, 0.18), (0, 0.18)], (0, 0, 0.55), "7c88a4")
    T([(0, 0, 0.7), (0.1, 0, 1.0), (0.4, 0, 1.1), (0.55, 0, 1.35)], "e8d0a0", 0.045)
    if lit:
        sparkle((0.55, -0.1, 1.4), 0.42, 7)


@prop
def balloon(color=RED, string=1.6):
    S((0, 0, 0), (0.62, 0.58, 0.76), color, coat=0.8)
    L([(0, 0), (0.12, 0), (0.04, 0.12), (0, 0.12)], (0, 0, -0.86), color)
    if string:
        T([(0, 0, -0.85), (0.1, 0, -0.85 - string / 2), (0, 0, -0.85 - string)], INK, 0.025, seg=6)


@prop
def cup(color=RED, tea="9c5a2c"):
    L([(0, 0), (0.28, 0), (0.42, 0.55), (0.36, 0.55), (0, 0.45)], (0, 0, 0), color, coat=0.6)
    ring(0.17, (0.46, 0, 0.32), color, 0.055, a0=-90, a1=90)
    D(0.35, (0, 0, 0.46), tea, 0.03, rot=(0, 0, 0))


@prop
def goggles(r=0.42, gap=0.46, color=GOLD, glass="a8ecf4", strap=0):
    """Gli occhialoni, di fronte."""
    for s in (-1, 1):
        ring(r, (s * gap, 0, 0), color, 0.11)
        if glass:
            D(r, (s * gap, 0.06, 0), glass, 0.05, 0.8)
    T([(-gap + r, 0, 0), (gap - r, 0, 0)], color, 0.09)
    if strap:
        for s in (-1, 1):
            T([(s * (gap + r), 0, 0), (s * strap, 0.4, 0.05), (s * strap * 0.9, 0.9, 0.05)], "7c4a34", 0.09)


@prop
def crate(size=1.6, color=CARD, tape="f0d8a0", open_=False):
    C((size, size * 0.8, size * 0.8), (0, 0, size * 0.4), color, b=0.03, coat=0)
    C((size * 0.18, size * 0.82, size * 0.82), (0, 0, size * 0.4), tape, b=0.01, coat=0)
    if open_:
        for s in (-1, 1):
            C((size * 0.45, size * 0.7, 0.05), (s * size * 0.62, 0, size * 0.92), color, (0, -s * 35, 0), b=0.02, coat=0)


@prop
def duck(color="ffe04c"):
    """Una papera di gomma."""
    S((0, 0, 0.35), (0.5, 0.42, 0.36), color, coat=0.7)
    S((-0.28, -0.02, 0.86), 0.32, color, coat=0.7)
    T([(0.35, 0, 0.45, 0.2), (0.62, 0, 0.75, 0.05)], color)
    S((-0.6, -0.05, 0.8), (0.2, 0.14, 0.07), ORANGE)
    S((-0.38, -0.29, 0.95), 0.06, INK, coat=0.9)


@prop
def cat(color="f0a040", up=True):
    """Il gatto dell'officina, che guarda e non approva."""
    S((0, 0, 0.55), (0.5, 0.42, 0.58), color, coat=0)
    S((0, -0.18, 1.3), (0.5, 0.4, 0.4), color, coat=0)
    for s in (-1, 1):
        T([(s * 0.3, -0.15, 1.5, 0.17), (s * 0.4, -0.15, 1.88, 0.02)], color)
        S((s * 0.2, -0.53, 1.36), (0.13, 0.07, 0.13), WHITE)
        S((s * 0.2, -0.6, 1.35), (0.05, 0.04, 0.1), INK)
        T([(s * 0.25, -0.35, 0.5, 0.14), (s * 0.24, -0.45, 0.1, 0.15)], color)
        for z in (1.2, 1.12):
            T([(s * 0.14, -0.55, 1.17), (s * 0.62, -0.5, z)], INK, 0.015, seg=6)
    S((0, -0.57, 1.22), (0.07, 0.05, 0.05), PINK)
    T([(0.35, 0.2, 0.2, 0.12), (0.85, 0.1, 0.4, 0.11), (0.95, 0.1, 1.2 if up else 0.2, 0.08)], color)


@prop
def mouse(color="b8b4cc"):
    S((0, 0, 0.3), (0.32, 0.3, 0.3), color, coat=0)
    S((0, -0.12, 0.72), (0.28, 0.26, 0.24), color, coat=0)
    for s in (-1, 1):
        S((s * 0.27, -0.08, 0.95), (0.18, 0.06, 0.18), color, coat=0)
        S((s * 0.27, -0.13, 0.95), (0.11, 0.04, 0.11), PINK, coat=0)
        S((s * 0.1, -0.35, 0.78), 0.05, INK, coat=0.9)
    S((0, -0.4, 0.68), 0.05, PINK)
    T([(0.2, 0.2, 0.12, 0.05), (0.6, 0.1, 0.1, 0.045), (0.8, 0.1, 0.45, 0.03)], PINK)


@prop
def bird(color="74b8f0"):
    S((0, 0, 0.3), (0.34, 0.28, 0.27), color, coat=0)
    S((-0.22, -0.03, 0.58), 0.2, color, coat=0)
    T([(-0.4, -0.05, 0.57, 0.07), (-0.6, -0.05, 0.54, 0.01)], ORANGE)
    S((-0.27, -0.2, 0.62), 0.04, INK)
    T([(0.28, 0, 0.35, 0.1), (0.66, 0, 0.5, 0.07)], color, squash=0.5)
    for x in (-0.06, 0.08):
        T([(x, 0, 0.1), (x, 0, -0.12)], ORANGE, 0.025, seg=6)


@prop
def ladder(h=4.0, w=0.9, color=WOOD):
    for s in (-1, 1):
        T([(s * w / 2, 0, 0), (s * w / 2, 0, h)], color, 0.08)
    for i in range(int(h / 0.55)):
        T([(-w / 2, 0, 0.35 + i * 0.55), (w / 2, 0, 0.35 + i * 0.55)], color, 0.06)


@prop
def ruota(r=0.7, color=BLACK, cap="ffc42e", spokes=6, wide=0.28):
    """Una ruota vista di lato, l'asse verso -Y."""
    ring(r, (0, 0, 0), color, wide / 2)
    for i in range(spokes // 2):
        a = i * math.tau / spokes
        d = V((math.cos(a), 0, math.sin(a))) * r
        T([-d, d], STEEL, 0.045, seg=8)
    D(r * 0.24, (0, -0.14, 0), cap, 0.2)


@prop
def stool(h=1.2, color=WOOD):
    L([(0, 0), (0.6, 0), (0.6, 0.16), (0, 0.16)], (0, 0, h - 0.16), color)
    for x, y in ((-0.4, -0.25), (0.4, -0.25), (0, 0.4)):
        T([(x, y, h - 0.1), (x * 1.3, y * 1.3, 0)], color, 0.07)


@prop
def bench(w=4.4, h=1.4, color=WOOD, d=1.2):
    """Il banco da lavoro: il piano a z = h."""
    C((w, d, 0.22), (0, 0, h - 0.11), color, b=0.05)
    for x in (-1, 1):
        for y in (-1, 1):
            C((0.24, 0.24, h - 0.2), (x * (w / 2 - 0.3), y * (d / 2 - 0.2), (h - 0.2) / 2), color, b=0.04)


# ---------------------------------------------------------------- gli inventori

FEET = {
    "piedi": ((-0.36, -0.1, 0.13), (0.36, -0.1, 0.13)), "largo": ((-0.8, -0.1, 0.13), (0.8, -0.1, 0.13)), "corsa": ((-0.75, 0.5, 0.75), (0.65, -0.5, 0.13)),
    "salto": ((-0.75, -0.3, 0.45), (0.75, -0.3, 0.3)), "seduto": ((-0.42, -1.25, 0.25), (0.42, -1.25, 0.25)), "steso": ((-0.42, -1.5, 0.75), (0.42, -1.5, 0.75)), "volo": ((-0.35, 0.2, -0.15), (0.45, 0.3, 0.1)),
}
HEADS = {"uovo": ((0.95, 0.9, 1.12), 2.0, 0.1), "mela": ((1.18, 1.0, 0.92), 2.2, 0), "pera": ((1.12, 0.95, 1.05), 2.2, 0.42), "fagiolo": ((0.82, 0.82, 1.35), 2.4, 0), "dado": ((0.98, 0.88, 0.92), 4.0, 0.05), "zucca": ((1.3, 0.98, 1.0), 2.4, -0.15)}


def hair(c, r, kind, color, hs=1.0):
    """Le capigliature: ciocche grosse, piantate dietro la fronte."""
    def lock(a, y, reach, thick, bend=0.0):
        d = V((math.sin(math.radians(a)), 0, math.cos(math.radians(a))))
        p = c + V((d.x * r.x * 0.86, y, d.z * r.z * 0.86))
        n = V((d.z, 0, -d.x))
        T([(*p, thick), (*(p + d * reach * 0.5 + n * bend * 0.4), thick * 0.85), (*(p + d * reach + n * bend), 0.02)], color, coat=0)
    if kind == "raggi":
        for i in range(11):
            lock(-105 + i * 21, 0.15, (0.95 if i % 2 else 0.7) * hs, 0.24 * hs)
    elif kind == "scossa":
        for i in range(15):
            lock(-112 + i * 16, 0.1 + 0.1 * (i % 2), (1.35 if i % 2 else 1.0) * hs, 0.15 * hs)
    elif kind == "lati":
        for s in (-1, 1):
            for i in range(4):
                lock(s * (62 + i * 17), 0.1, (0.85 - 0.08 * i) * hs, 0.25 * hs, -s * 0.25)
    elif kind == "ciuffo":
        for i in range(5):
            lock(-28 + i * 14, -0.05, (1.0 - abs(i - 2) * 0.16) * hs, 0.2 * hs, 0.35)
    elif kind == "palla":
        for i in range(9):
            a = math.radians(-100 + i * 25)
            S(c + V((math.sin(a) * r.x * 0.95, 0.25, math.cos(a) * r.z * 0.98)), 0.46 * hs, color, coat=0)
    elif kind == "codini":
        for s in (-1, 1):
            p = c + V((s * r.x * 0.85, 0.1, r.z * 0.5))
            T([(*p, 0.16 * hs), (*(p + V((s * 0.4, 0, 0.25)) * hs), 0.27 * hs), (*(p + V((s * 0.85, 0, -0.1)) * hs), 0.22 * hs), (*(p + V((s * 0.95, 0, -0.55)) * hs), 0.03)], color, coat=0)
            S(p + V((s * 0.05, -0.05, 0.05)), 0.18 * hs, RED)
        for i in range(6):
            lock(-50 + i * 20, 0.05, 0.22 * hs, 0.3 * hs)
    elif kind == "ricci":
        for i in range(7):
            a = math.radians(-66 + i * 22)
            p = c + V((math.sin(a) * r.x * 0.9, -0.05, math.cos(a) * r.z * 0.92))
            ring(0.2 * hs, p + V((0, -0.1, 0.1)), color, 0.11 * hs, coat=0)
    elif kind == "chiazza":
        for i in range(3):
            lock(-14 + i * 14, 0, 0.7 * hs, 0.07 * hs, 0.2 * (i - 1))


def inventor(skin="pesca", form="uovo", coat=WHITE, shirt="74c8fa", pants="5068a0", shoes="7c3c34", right=None, left=None, legs="piedi", mouth="riso", eyes=2, hs=1.0,
             hair_="raggi", hc="f0f0fa", nose=RED, gogs=None, baffi=None, L_=0.6, tw=0.72, th=0.72, lean=0.0, soot=False, brows=True, tie=None, buttons=GOLD, more=(), eye=0.35, **kw):
    """Un inventore maldestro: testone, camice, capelli per aria. right e left: (x, y, z, tipo) valgono per chi
    guarda. gogs: il colore degli occhialoni che porta sugli occhi; soot=True: la faccia nera di fuliggine."""
    r, n, taper = HEADS[form]
    r = V(r) * hs
    z0 = L_ + 2 * th
    c = V((lean, -0.12, z0 + r.z * 0.86))
    parts = [(c, tuple(r), (0, 0, 0), 4, n, taper), ((lean * 0.3, 0, L_ + th), (tw, 0.62 * tw + 0.08, th * 1.1), (0, 0, 0), 4, 2.8, 0.18)]
    tubes = [[(lean * 0.3, 0, z0 - 0.2, 0.28), (lean, -0.02, c.z - 0.3, 0.3)]]
    for s in (-1, 1):
        parts.append((c + V((s * r.x * 0.97, 0.08, -0.05 * r.z)), (0.2 * hs, 0.14 * hs, 0.26 * hs)))
    feet = FEET[legs] if isinstance(legs, str) else legs or ()
    for s, f in zip((-1, 1), feet):
        f, hip = V(f), V((s * tw * 0.42, 0, L_ + 0.1))
        knee = V((f.x, f.y * 0.8, L_ + 0.25)) if legs in ("seduto", "steso") else (hip + f) / 2 + V((s * 0.08, -0.1, 0.04))
        tubes.append([(*hip, 0.24), (*knee, 0.19), (*(f + V((0, 0.1, 0.05))), 0.15)])
        parts.append((f + V((0, -0.16, 0)), (0.27, 0.45, 0.19)))
    hands = [(p[:3], p[3], (lean * 0.3 + s * tw * 0.72, -0.05, z0 - 0.3), 0.92) for s, p in ((1, right), (-1, left)) if p]
    hands += [(p[:3], p[3], ((1 if p[0] > 0 else -1) * tw * 0.72, -0.05, z0 - 0.7), 0.92) for p in more]
    er = eye * hs
    ez = c.z + 0.14 * r.z
    rows = {2: ((-0.38, 0, 1), (0.38, 0, 1)), "storti": ((-0.38, -0.02, 0.8), (0.38, 0.05, 1.25)), 1: ((0, 0.04, 1.55),), 3: ((-0.5, -0.04, 0.8), (0, 0.2, 0.9), (0.5, -0.04, 0.8))}[eyes]
    eye_list = [(c.x + u * r.x, ez + v * r.z, er * q) for u, v, q in rows]
    pts = [V(h[0]) for h in hands]
    dark = k.rgb("4c4660")

    def pattern(p, n_):
        d = p - c
        if (d.x / r.x) ** 2 + (d.y / r.y) ** 2 + (d.z / r.z) ** 2 < 1.75 and p.z > z0 - 0.12:
            if soot and n_.y < 0.3 and not any((p.x - x) ** 2 + (p.z - z) ** 2 < (q * 1.4) ** 2 for x, z, q in eye_list):
                return dark
            return None
        near = min((p - h).length for h in pts) if pts else 9
        if near < 0.52:
            return RUST if soot else None
        for f in feet:
            if (p - V(f) - V((0, -0.14, 0))).length < 0.5 and p.z < f[2] + 0.24:
                return shoes
        if p.z < L_ + 0.12 or feet and legs in ("seduto", "steso") and p.y < -0.62 and p.z < L_ + 0.5:
            return pants
        if n_.y < -0.1 and abs(p.x - lean * 0.3) < 0.12 + 0.36 * (p.z - L_) / (2 * th) and near > 0.6:
            return shirt
        return coat
    mk, mw, mh = MOUTHS[mouth]
    mz = c.z - r.z * 0.52
    kw.setdefault("pod", 1.08)
    global FANGS
    FANGS = False
    s = beast(parts, tubes, skin, eye_list, (mk, c.x, mz, mw * r.x * 1.9, mh * r.x * 1.9), hands, kw.pop("pattern", pattern), **kw)
    FANGS = True
    if nose:
        p = s.front(c.x, c.z - 0.14 * r.z, 0.1)
        S(p, (0.25 * hs, 0.24 * hs, 0.22 * hs), nose, coat=0.8)
    if baffi:
        for q in (-1, 1):
            p = s.front(c.x + q * 0.12, c.z - 0.32 * r.z, 0.12)
            T([(*p, 0.13 * hs), (p.x + q * 0.42 * hs, p.y + 0.02, p.z - 0.04, 0.15 * hs), (p.x + q * 0.86 * hs, p.y + 0.18, p.z + 0.26 * hs, 0.02)], baffi, coat=0)
    if hair_:
        hair(c, r, hair_, "4c4660" if soot else hc, hs)
    if gogs:
        for x, z, q in eye_list:
            ring(q * 1.22, V((x, s.front(x, z).y - q * 0.42, z)), gogs, q * 0.24, coat=0.7)
        for q in (-1, 1):
            T([(c.x + q * (0.38 * r.x + er * 1.1), s.front(c.x + q * 0.7 * r.x, ez).y - 0.12, ez), (c.x + q * r.x * 1.02, c.y, ez + 0.05)], "7c4a34", 0.08)
    elif brows:
        for x, z, q in eye_list:
            y = s.front(x, z + q * 1.3).y
            side = 1 if x > c.x else -1
            up = {"urlo": 0.14, "oh": 0.14, "denti": -0.14, "gola": -0.14, "muso": 0.16}.get(mouth, 0.02)
            T([(x - side * q * 0.8, y - 0.14, z + q * 1.42 + up, 0.05 * hs), (x, y - 0.17, z + q * 1.6, 0.1 * hs), (x + side * q * 0.8, y - 0.08, z + q * 1.42 - up, 0.05 * hs)], "4c4660" if soot else "8c4a34" if hc in ("f0f0fa", WHITE) else hc, coat=0)
    if tie:
        a = s.front(lean * 0.3, z0 - 0.32, 0.06)
        for q in (-1, 1):
            P([(0, 0), (q * 0.4, 0.22), (q * 0.4, -0.22)], a, tie, thick=0.14)
        S(a + V((0, -0.05, 0)), 0.11, tie)
    elif buttons:
        for i in range(2):
            S(s.front(lean * 0.3 + 0.3, L_ + th * (0.55 + 0.6 * i), 0.0), 0.075, buttons, coat=0.7)
    return SimpleNamespace(c=c, r=r, s=s, z0=z0, front=s.front, ez=ez, mz=mz, top=lambda u=0.0, out=0.0: V((c.x + u * r.x, c.y, c.z + r.z * math.sqrt(1 - u * u) + out)))


# ---------------------------------------------------------------- le macchine vive

EYES = {2: ((-0.3, 0, 1), (0.3, 0, 1)), 1: ((0, 0.04, 1.6),), 3: ((-0.44, -0.04, 0.78), (0, 0.16, 0.9), (0.44, -0.04, 0.78)), "storti": ((-0.3, -0.02, 0.78), (0.28, 0.05, 1.3)), "larghi": ((-0.42, 0, 1), (0.42, 0, 1))}


def bot(parts, color, face, mouth="denti", eyes=2, eye=1.0, tubes=(), brows=None, drop=0.44, gape=1.0, **kw):
    """Una macchina viva: parts come in `beast`, face = (x, z, larghezza) dice dove sta la faccia. Braccia e
    gambe si aggiungono con `limb`. drop: quanto la bocca sta sotto gli occhi."""
    x, z, w = face
    mk, mw, mh = MOUTHS[mouth or "oh"]
    es = [(x + u * w, z + v * w, 0.19 * w * q * eye) for u, v, q in EYES[eyes]] if not isinstance(eyes, tuple) else eyes
    kw.setdefault("pod", 1.08)
    s = beast(parts, tubes, color, es, (mk, x, z - drop * w, mw * w * gape, mh * w * 1.15 * gape) if mouth else None, (), kw.pop("pattern", None), **kw)
    if brows is not None:
        for e in es:
            ex, ez, r = e[:3]
            y = s.front(ex, ez + r * 1.25).y - 0.16
            side = 1 if ex >= x else -1
            T([(ex - side * r * 0.9, y, ez + r * 1.5 - brows * r, 0.09 * w / 2), (ex + side * r * 0.9, y, ez + r * 1.5 + brows * r, 0.09 * w / 2)], INK, coat=0)
    return s


def limb(pts, color="7c88a4", end="guanto", tip="ffc42e", r=0.12, joints=True, rot=None, size=1.0):
    """Un arto di metallo: tubi e snodi; in fondo un guanto, una pinza, una scarpa, una ruota o niente."""
    p = [V(q) for q in pts]
    T([(*q, r) for q in p], color, coat=0.5)
    if joints:
        for q in p[:-1]:
            S(q, r * 1.7, tip, coat=0.6)
    e = p[-1]
    way = (p[-1] - p[-2]).normalized()
    a = math.degrees(math.atan2(way.x, way.z)) if rot is None else rot
    if end == "guanto":
        with posed(e, (0, a, 0), size):
            S((0, 0, 0.12), (0.27, 0.2, 0.28), tip, coat=0.4)
            for q in (-32, 0, 32):
                T([(math.sin(math.radians(q)) * 0.2, -0.05, 0.3, 0.1), (math.sin(math.radians(q)) * 0.42, -0.08, 0.62 - abs(q) * 0.003, 0.1)], tip, coat=0.4)
            T([(0.2, -0.1, 0.05, 0.1), (0.46, -0.15, 0.18, 0.09)], tip, coat=0.4)
    elif end == "pugno":
        with posed(e, (0, a, 0), size):
            S((0, 0, 0.12), (0.29, 0.26, 0.29), tip, coat=0.4)
            for q in (-1, 0, 1):
                S((q * 0.16, -0.22, 0.2), 0.12, tip, coat=0.4)
    elif end == "pinza":
        with posed(e, (0, a, 0), size):
            for s in (-1, 1):
                T([(0, 0, 0, 0.1), (s * 0.34, 0, 0.24, 0.1), (s * 0.3, 0, 0.6, 0.09), (s * 0.1, 0, 0.72, 0.03)], tip, coat=0.6)
    elif end == "scarpa":
        with posed(e, (0, 0, 0), size):
            S((0, -0.18, 0.06), (0.29, 0.48, 0.22), tip, coat=0.4)
            S((0, -0.18, -0.08), (0.31, 0.5, 0.07), BLACK)
    elif end == "ruota":
        ruota(e, 0, size, 0.45)


def rivets(s, spots_, color="ffe08c", r=0.08):
    for x, z in spots_:
        S(s.front(x, z), r, color, coat=0.6)


@prop
def head(color="ferro", kind="cubo", mouth="denti", eyes=2, w=1.0, antenna=True, ears=True, **kw):
    """Una testa di robot col collo nell'origine."""
    parts, extra = {
        "cubo": ([((0, 0, 0.85), (1.0 * w, 0.8, 0.8), (0, 0, 0), 4, 5.5)], 1.65), "alta": ([((0, 0, 1.15), (0.82 * w, 0.75, 1.1), (0, 0, 0), 4, 5)], 2.25),
        "secchio": ([((0, 0, 0.9), (1.0 * w, 0.95, 0.9), (0, 0, 0), 4, 4.5, -0.32)], 1.8), "cupola": ([((0, 0, 0.7), (1.05 * w, 0.95, 0.7), (0, 0, 0), 4, 4), ((0, 0, 1.05), (1.02 * w, 0.92, 0.85))], 1.9),
        "larga": ([((0, 0, 0.75), (1.4 * w, 0.8, 0.72), (0, 0, 0), 4, 5)], 1.45), "tonda": ([((0, 0, 1.0), (1.05 * w, 0.95, 1.0))], 2.0),
    }[kind]
    kw.setdefault("drop", 0.3 if kind == "larga" else 0.42)
    s = bot(parts, color, (0, extra * (0.72 if kind == "larga" else 0.62), 1.75 * w * (1.2 if kind == "larga" else 0.9 if kind == "alta" else 1)), mouth, eyes, **kw)
    if ears:
        for q in (-1, 1):
            x = parts[0][1][0]
            L([(0, 0), (0.3, 0), (0.3, 0.14), (0.16, 0.26), (0, 0.26)], (q * x * 0.95, 0, extra * 0.5), GOLD, (0, 90 * q, 0))
    if antenna:
        spring((0, 0, extra - 0.05), (0.05, 0, extra + 0.6), 0.09, 4, STEEL, 0.035)
        S((0.05, 0, extra + 0.72), 0.17, RED, coat=0.8)
    return s


@prop
def torso(color="ferro", w=0.95, h=1.0, n=5, panel=True, taper=0.1):
    """Il busto di un robot: il fondo nell'origine."""
    set_par.block("busto", (0, 0, h), (w, 0.7, h), flat(monsters.COLORS[color][0], 0.4), n=n, taper=taper)
    if panel:
        C((w * 1.0, 0.1, h * 0.8), (0, -0.66, h * 1.05), "fff0c8", b=0.04)
        gauge((-w * 0.24, -0.78, h * 1.2), 0, 0.5, 0.45, 30)
        for i, c in enumerate((RED, GOLD, GREEN)):
            S((w * 0.12 + i * 0.18, -0.74, h * 1.25), 0.075, c, coat=0.7)
        for i in range(3):
            T([(w * 0.05, -0.74, h * (0.98 - i * 0.12)), (w * 0.42, -0.74, h * (0.98 - i * 0.12))], INK, 0.025, seg=6)


# ---------------------------------------------------------------- i luoghi: chiari, semplici, con molta carta

def ground(color, y=5.5, near=-6):
    C((60, y - near, 0.2), (0, (y + near) / 2, -0.1), color, b=0.01, coat=0)


def wall(color, y=5.5, low=None, h=1.7):
    C((60, 0.2, 40), (0, y, 10), color, b=0.01, coat=0)
    if low:
        C((60, 0.16, h), (0, y - 0.12, h / 2), low, b=0.01, coat=0)
        C((60, 0.3, 0.16), (0, y - 0.2, h), low, b=0.03, coat=0)


def sky(time="giorno", clouds=((-3.6, 8.6, 1.1), (3.2, 10.2, 1.3))):
    color = {"giorno": "9cdcff", "tramonto": "ffc08c", "notte": "3c5cac", "pioggia": "a8bcd8", "alba": "ffd0dc", "carta": "fdfcf4"}[time]
    C((90, 0.1, 70), (0, 26, 12), color, b=0.01, coat=0, glow=1)
    if time == "notte":
        S((4.4, 25, 12.6), 1.5, "fff0a0", glow=1)
        rng = random.Random(5)
        for _ in range(14):
            P(star(5, 0.26, 0.11), (rng.uniform(-9, 9), 25.5, rng.uniform(5, 17)), "fff6c0", thick=0.05, glow=1)
    elif time in ("giorno", "tramonto"):
        S((-5.4, 25.2, 14.6), 1.5, "ffe45c", glow=1)
    for x, z, s in clouds:
        for dx, r in ((-1.0, 0.6), (0, 0.95), (1.05, 0.65)):
            S((x * 1.6 + dx * 1.7 * s, 24, z + r * 0.4 * s), (r * 1.6 * s, 0.5, r * 1.3 * s), "8c98b8" if time in ("pioggia",) else "fdfdff", coat=0, glow=1)


@luogo
def officina(color="ffe0b8", floor="d8b08c", shelf=True, window=True, tools=True, side=1):
    wall(color, low="e8b488")
    ground(floor)
    for x in range(-5, 6):
        T([(x * 1.5, 5.3, 0.01), (x * 1.9, -6, 0.01)], "a87c64", 0.03, seg=6)
    if window:
        C((2.3, 0.2, 2.5), (-2.4 * side, 5.35, 5.6), "b87850")
        C((2.0, 0.2, 2.2), (-2.4 * side, 5.28, 5.6), "a8e0ff", glow=1)
        C((0.12, 0.2, 2.2), (-2.4 * side, 5.2, 5.6), "b87850")
        C((2.0, 0.2, 0.12), (-2.4 * side, 5.2, 5.6), "b87850")
    if tools:
        C((3.0, 0.1, 2.4), (2.2 * side, 5.35, 5.7), "f4c890")
        hammer((1.2 * side, 5.1, 5.7), 12, 0.9, "d86858")
        spanner((2.2 * side, 5.1, 5.7), -8, 0.9, "98a8c4")
        screwdriver((3.1 * side, 5.1, 5.6), 6, 1.0, "e8a050")
    if shelf:
        C((4.0, 0.9, 0.16), (2.0 * side, 5.0, 3.5), "b87850")
        for i, c in enumerate(("e88c78", "8cc8b8", "f0cc70", "90b0e0")):
            L([(0, 0), (0.34, 0), (0.34, 0.6), (0.24, 0.72), (0, 0.72)], ((0.7 + i * 0.85) * side, 4.9, 3.6), c)


@luogo
def garage(color="cfe4d8", door="f0f0f4", floor="c0c4d0", tires=True):
    wall(color)
    ground(floor)
    C((6.2, 0.2, 6.0), (0, 5.3, 3.0), "98a8b8")
    for i in range(9):
        C((5.9, 0.2, 0.58), (0, 5.18, 0.4 + i * 0.64), door, b=0.06)
    C((0.9, 0.2, 0.16), (0, 5.0, 1.0), "7888a0")
    if tires:
        for i in range(3):
            L([(0.4, 0), (0.95, 0), (1.05, 0.25), (0.95, 0.5), (0.4, 0.5)], (-3.6, 3.6, i * 0.52), "7c7c98")
    S((1.2, 0.5, 0.0), (1.3, 0.8, 0.02), "9498b0", coat=0)


@luogo
def tetto(time="giorno", chimney=2.9, roof="e89878", seed=3):
    sky(time)
    rng = random.Random(seed)
    for i in range(9):
        h = rng.uniform(2.0, 6.0)
        x = -13 + i * 3.3
        C((2.9, 1, h + 6), (x, 19, h / 2 - 3), rng.choice(("f4c8a0", "c8d8f0", "f0d890", "d8c8ec", "b8e0cc")) if time != "notte" else rng.choice(("6078b8", "5068a8", "7084c4")), b=0.05, coat=0)
        P([(-1.6, 0), (1.6, 0), (0, 1.3)], (x, 18.9, h), "d88c78" if time != "notte" else "44589c", thick=0.6)
        for q in range(2):
            C((0.6, 0.1, 0.8), (x - 0.6 + q * 1.2, 18.4, h - 1.5), "fff0a8" if time == "notte" else "8cb0d8", b=0.03, glow=1)
    ground(roof, 6.0)
    for j in range(6):
        for i in range(-6, 7):
            S((i * 1.1 + 0.55 * (j % 2), 5.6 - j * 1.6, 0.0), (0.52, 0.75, 0.13), roof, coat=0)
    if chimney:
        C((1.3, 1.1, 2.6), (chimney, 3.8, 1.3), "c86c58")
        C((1.55, 1.35, 0.3), (chimney, 3.8, 2.7), "a85448")


@luogo
def pista(time="giorno", cones=True, flags=True, road="b8bccc"):
    sky(time)
    S((-8, 20, -1.5), (12, 3, 4.6), "a8dc8c", coat=0)
    S((9, 19, -1.8), (11, 3, 4.2), "98d088", coat=0)
    C((60, 26, 0.2), (0, 9, -0.12), "a4d884", b=0.01, coat=0)
    C((60, 7.4, 0.2), (0, 0.6, -0.1), road, b=0.01, coat=0)
    for i in range(-4, 5):
        C((1.3, 0.24, 0.02), (i * 2.4, 3.2, 0.02), "ffffff", b=0.005, coat=0)
        C((0.8, 0.5, 0.2), (i * 1.6, 4.5, 0.1), "f08878" if i % 2 else "ffffff", b=0.04, coat=0)
    if flags:
        for x in (-3.4, 3.4):
            T([(x, 5.5, 0), (x, 5.5, 5.2)], "8c98b8", 0.09)
            for i in range(4):
                for j in range(3):
                    C((0.36, 0.06, 0.36), (x + (0.25 + i * 0.36) * (1 if x < 0 else -1), 5.5, 4.95 - j * 0.36), "6c7490" if (i + j) % 2 else "ffffff", b=0.005, coat=0)
    if cones:
        for x, y in ((-3.0, 3.6), (3.0, 3.6)):
            set_par.cono((x, y, 0), 0.9, color="f49058")


@luogo
def brevetti(color="f4e4c0", low="c89870", desk=False, frames=(("razzo", -2.5), ("ruota", 0.0), ("elica", 2.5)), z=6.2):
    wall(color, low=low, h=2.4)
    ground("e0c8a8")
    for i in range(-4, 5):
        C((1.2, 0.1, 1.5), (i * 1.5, 5.24, 1.2), "d8a880", b=0.05)
    for kind, x in frames:
        C((1.9, 0.16, 2.2), (x, 5.3, z), "d8a840")
        C((1.6, 0.18, 1.9), (x, 5.26, z), "fffef8")
        sketch(kind, (x, 5.12, z + 0.1), 0.62, "5c88c8", 0.04)
        rosette((x + 0.62, 5.08, z - 0.8), 0, 0.5, "e88078", "f4d070")
    if desk:
        C((5.4, 1.3, 1.5), (0, 3.4, 0.75), "c08858")


@luogo
def fiera(time="giorno", colors=("f49088", "ffffff"), stalls=True):
    sky(time)
    ground("e8d8a8", 24)
    if stalls:
        for x, c in ((-3.7, colors[0]), (3.7, "88b8ec")):
            C((3.2, 1.6, 1.6), (x, 6.5, 0.8), "e0b080")
            for q in (-1.45, 1.45):
                T([(x + q, 6.0, 0), (x + q, 6.0, 3.8)], "b88860", 0.09)
            for i in range(6):
                P([(-0.28, 0), (0.28, 0), (0.28, -1.0), (0, -1.25), (-0.28, -1.0)], (x - 1.4 + i * 0.56, 5.6, 4.6), c if i % 2 else colors[1], (0, 0, 0), 0.08)
    for row, z in ((0, 7.6), (1, 6.6)):
        T([(-6, 6 + row, z + 0.6), (0, 6 + row, z - 0.5), (6, 6 + row, z + 0.6)], "8c7c70", 0.03)
        for i in range(11):
            x = -5 + i
            P([(-0.34, 0), (0.34, 0), (0, -0.62)], (x, 5.9 + row, z - 0.5 + 1.1 * (x / 6) ** 2), ("f49088", "ffdc78", "90d0a0", "90b8f0", "e0a8e8")[(i + row * 2) % 5], thick=0.05)


@luogo
def lab(color="d4e8f4", board=True, floor="b8c8dc", kinds=("robot", "lampada"), flasks=True):
    wall(color)
    ground(floor)
    for i in range(-5, 6):
        T([(i * 1.4, 5.3, 0.01), (i * 1.9, -6, 0.01)], "98a8c4", 0.025, seg=6)
    if board:
        C((6.6, 0.2, 3.8), (0, 5.35, 5.6), "b08860")
        C((6.3, 0.2, 3.5), (0, 5.28, 5.6), "5480c8", coat=0, glow=1)
        for i, kind in enumerate(kinds):
            sketch(kind, (-1.9 + i * 3.8 / max(1, len(kinds) - 1), 5.1, 5.7), 1.15, "ffffff", 0.05)
    if flasks:
        C((9, 1.0, 0.16), (0, 5.0, 3.0), "a0b0c8")
        for x, c in ((-3.4, "f490b0"), (-2.4, "90dc90"), (2.4, "ffd870"), (3.4, "b0a0f0")):
            L([(0, 0), (0.42, 0), (0.48, 0.2), (0.14, 0.75), (0.14, 1.1), (0, 1.1)], (x, 4.8, 3.1), c, coat=0.7)


@luogo
def campo(time="giorno", mill=True, tree=True, fence=True, clouds=((-3.6, 8.6, 1.1), (3.2, 10.2, 1.3))):
    sky(time, clouds)
    n = time == "notte"
    C((90, 32, 0.2), (0, 9, -0.1), "5890a8" if n else "a4dc80", b=0.01, coat=0)
    S((-9, 21, -2), (13, 3, 5.0), "4c80a0" if n else "8ccc7c", coat=0)
    S((10, 20, -2.4), (12, 3, 4.8), "5488a8" if n else "b0e08c", coat=0)
    if mill:
        L([(0, 0), (0.8, 0), (0.5, 3.2), (0, 3.9)], (4.6, 16, 2.0), "f0d8c0" if not n else "98a8d0")
        for a in (20, 110, 200, 290):
            d = V((math.cos(math.radians(a)), 0, math.sin(math.radians(a))))
            T([V((4.6, 15.2, 5.4)), V((4.6, 15.2, 5.4)) + d * 1.9], "d08870", 0.14)
    if tree:
        T([(-5.4, 13, 0), (-5.4, 13, 3)], "a87858", 0.3)
        for x, z, r in ((-6.3, 3.8, 1.1), (-4.6, 3.9, 1.1), (-5.4, 4.8, 1.3)):
            S((x, 13, z), r, "88c870" if not n else "407890", coat=0)
    if fence:
        for z in (0.6, 1.2):
            C((40, 0.12, 0.2), (0, 7, z), "e8d0a0")
        for i in range(-8, 9):
            C((0.24, 0.16, 1.6), (i * 1.2, 6.9, 0.8), "e8d0a0")
    for i in range(12):
        x, y = -5 + (i * 3.7) % 10, 3.4 - (i * 1.3) % 4.4
        if abs(x) > 1.6:
            for q in (-0.12, 0, 0.12):
                T([(x + q, y, 0, 0.05), (x + q * 2.2, y, 0.42, 0.01)], "68b058" if not n else "3c7088", seg=6)


@luogo
def bunker(color="dcdce4", stripe=True, bags=True):
    wall(color)
    ground("c4c4d0")
    C((4.6, 0.2, 1.7), (0, 5.3, 6.0), "8c90a8")
    C((4.2, 0.2, 1.3), (0, 5.22, 6.0), "a8e0f4", glow=1)
    for i in range(3):
        S((-1.2 + i * 1.2, 5.1, 5.6), (0.42, 0.1, 0.5), "7c84a4", glow=1)
    if stripe:
        C((60, 0.1, 0.7), (0, 5.3, 4.4), "ffd860", b=0.01, coat=0)
        for i in range(-8, 9):
            P([(-0.3, -0.35), (0.1, -0.35), (0.4, 0.35), (0, 0.35)], (i * 0.95, 5.2, 4.4), "6c6880", thick=0.06)
    if bags:
        for x in (-3.4, 3.4):
            for i in range(3):
                for j in range(3 - i):
                    S((x + (j - (2 - i) / 2) * 0.95, 4.0, 0.3 + i * 0.52), (0.55, 0.4, 0.3), "dcc094", coat=0)


@luogo
def cielo(time="giorno", land=True, clouds=((-3.4, 8.6, 1.2), (3.6, 6.2, 1.0), (-4.2, 2.6, 1.1), (3.0, 11.4, 1.0))):
    sky(time, clouds)
    if land:
        S((0, 21, -9.5), (26, 4, 7.5), "a8dc88", coat=0)
        for i in range(7):
            C((0.7, 0.4, 0.6), (-7 + i * 2.4, 16.6, -2.6 - abs(i - 3) * 0.25), ("f4c8a0", "ffffff", "f0d890")[i % 3], b=0.03)
            P([(-0.5, 0), (0.5, 0), (0, 0.5)], (-7 + i * 2.4, 16.4, -2.3 - abs(i - 3) * 0.25), "e08070", thick=0.4)


@luogo
def lago(time="giorno", pier=True, reeds=True):
    sky(time)
    S((-9, 22, -1.6), (13, 3, 4.6), "98d488", coat=0)
    S((9, 21, -2.0), (12, 3, 4.6), "b0e098", coat=0)
    C((90, 32, 0.2), (0, 9, -0.1), "78c8f0", b=0.01, coat=0)
    for i in range(14):
        x, y = -6 + (i * 4.3) % 12, 9 - (i * 2.1) % 12
        T([(x - 0.5, y, 0.03), (x - 0.2, y, 0.12), (x + 0.1, y, 0.03), (x + 0.4, y, 0.12), (x + 0.7, y, 0.03)], "ffffff", 0.035, 3, 6, glow=1)
    if pier:
        for i in range(6):
            C((2.4, 0.5, 0.14), (3.6, 7.5 - i * 0.62, 0.6), "d8a878")
        for y in (7.4, 4.6):
            T([(2.6, y, -0.2), (2.6, y, 1.0)], "b08058", 0.13)
    if reeds:
        for i in range(7):
            x = -4.4 + i * 0.32
            T([(x, 5.5, 0), (x + 0.15 * (i % 3 - 1), 5.5, 1.6 + 0.35 * (i % 3))], "70b468", 0.05)
            if i % 2:
                T([(x + 0.1 * (i % 3 - 1), 5.45, 1.5 + 0.3 * (i % 3)), (x + 0.12 * (i % 3 - 1), 5.45, 2.0 + 0.3 * (i % 3))], "a8744c", 0.13)


@luogo
def palco(color="e88088", light="fff4b0"):
    wall("f4d8c8")
    ground("d8a878")
    for i in range(-7, 8):
        if abs(i) > 2:
            T([(i * 0.75, 4.6, 0), (i * 0.75, 4.6, 12)], color, 0.44, coat=0)
    for i in range(-6, 7):
        S((i * 1.05, 4.3, 8.2), (0.6, 0.3, 0.75), color, coat=0)
    P([(-0.7, 9), (0.7, 9), (3.2, 0), (-3.2, 0)], (0, 5.2, 0), light, thick=0.02, glow=1)
    for i in range(-5, 6):
        T([(i * 1.4, 4.2, 0.01), (i * 1.9, -6, 0.01)], "b08058", 0.03, seg=6)


@luogo
def ripostiglio(color="ecdcf0", seed=2):
    """Lo scaffale dei fallimenti: le invenzioni venute prima."""
    wall(color)
    ground("d0b8a8")
    rng = random.Random(seed)
    for z in (2.6, 4.7, 6.8):
        C((9, 1.0, 0.18), (0, 5.0, z), "c08c60")
    kinds = [lambda p: gear(p, 0, 0.55, 1.0, 8, "f0cc70"), lambda p: lampada(V(p) - V((0, 0, 0.6)), 0, 0.75), lambda p: crate(V(p) - V((0, 0, 0.6)), (0, 0, 0), 0.75), lambda p: ruota(p, 0, 0.75, 0.7, "8c8ca4"),
             lambda p: funnel(V(p) - V((0, 0, 0.6)), 0, 0.75, "90d0b8"), lambda p: spring(V(p) - V((0, 0, 0.6)), V(p) + V((0, 0, 0.5)), 0.3, 5, "98a8c4"), lambda p: duck(V(p) - V((0, 0, 0.6)), 0, 0.8)]
    for z in (2.7, 4.8):
        for i in range(6):
            rng.choice(kinds)((-3.4 + i * 1.36, 4.8, z + 0.6))


@luogo
def foglio(kind=None, at=(0, 5.0, 4.6), size=3.6, color="5080cc", marks=True):
    """Dentro il progetto: il foglio blu fa da sfondo, le righe bianche sono il disegno."""
    C((60, 0.2, 40), (0, 5.5, 10), color, b=0.01, coat=0, glow=1)
    ground(color)
    if kind:
        sketch(kind, at, size, "e4f0ff", 0.06)
    if marks:
        for x in (-3.3, 3.3):
            T([(x, 5.1, 1.0), (x, 5.1, 8.4)], "c4dcff", 0.03, seg=6, glow=1)
            for i in range(8):
                T([(x - 0.18, 5.1, 1.0 + i), (x + 0.18, 5.1, 1.0 + i)], "c4dcff", 0.03, seg=6, glow=1)


# ---------------------------------------------------------------- le carte

def card_1():
    """Frofoffo lo Sperimentale: l'elica sta ferma, è lui che gira."""
    officina()
    yield
    with posed((0, 0, 1.0), (0, 14, -10)):
        c = inventor("pesca", "mela", right=(1.75, -0.9, 2.5, "aperta"), left=(-1.8, -0.9, 1.7, "aperta"), legs="salto", mouth="urlo", eyes="storti", hair_="lati", look=(0.3, -1, 0.3), pupil=0.3)
        L([(0, 0.45), (0.75, 0.3), (1.0, -0.05), (1.02, -0.2), (0.9, -0.2)], c.top(0, -0.3), RED)
        T([c.top(0, 0.1), c.top(0, 0.55)], STEEL, 0.08)
        propeller(c.top(0, 0.65), (-14, 0, 0), 1.0, 1.5, 3, GOLD, 25, RED)
    for z, r in ((0.35, 1.3), (0.75, 1.0)):
        ring(r, (0, 0, z), "7c90b8", 0.05, (80, 0, 0), 200, 340, glow=1)
    return view((0, 0, 3.1), 64)


def card_2():
    """Gruldo lo Sperimentale: le scarpe a molla. Per scendere ci sta ancora lavorando."""
    tetto(chimney=None)
    yield
    for q in (-1, 1):
        spring((q * 0.6, -0.2, 0.35), (q * 0.42, -0.1, 3.0), 0.34, 7, (RED, "3c86f0")[q > 0], 0.08)
        S((q * 0.62, -0.35, 0.2), (0.42, 0.7, 0.24), (RED, "3c86f0")[q > 0])
    with posed((0, 0, 3.0)):
        inventor("lime", "fagiolo", coat="ffd84c", shirt=RED, right=(1.7, -0.8, 2.6, "aperta"), left=(-1.7, -0.8, 2.6, "aperta"), mouth="urlo", hair_="ciuffo", hc="8c4ad0", look=(0, -1, -0.5), open_=1.0, pupil=0.25, nose="ff8a2c")
    bird((-2.3, -0.6, 5.6), 0, 1.0)
    fall([(-1.1, 1.2, 2.3), (1.1, 1.2, 2.3)])
    return view((0, 0, 3.75), 55)


def card_3():
    """Trunedorso il Prototipo: cartone, nastro adesivo e molta fiducia."""
    garage()
    yield
    torso((0, 0, 1.0), (0, -4, 0), 1.0, "cartone", 1.05, 1.0, 9, True, 0)
    for s in (-1, 1):
        limb([(s * 0.5, 0, 1.0), (s * 0.55, -0.1, 0.3)], CARD, "scarpa", RED, 0.2, False)
    head((0.1, -0.05, 3.0), (0, 9, 0), 1.0, "cartone", "cubo", "riso", 2, 1.15, look=(-0.5, -1, -0.5), iris="3c86f0")
    limb([(1.05, 0, 2.6), (1.7, -0.3, 3.1), (2.0, -0.6, 4.0)], CARD, "guanto", RED, 0.17)
    # il braccio che se ne va
    with posed((-1.9, -0.6, 1.5), (0, 24, 0)):
        limb([(0, 0, 0.9), (0.05, 0, 0.3), (0, 0, -0.3)], CARD, "guanto", RED, 0.17)
    C((0.5, 0.06, 0.2), (-1.25, -0.5, 2.55), "f0e4b8", 30, b=0.02)
    lines((-1.9, -0.6, 2.7), (60, 90, 120), 0.15, 0.5)
    return view((-0.1, 0, 3.0), 62)


def card_4():
    """Patgazilla della Scintilla: la scintilla è arrivata. Alla presa accanto."""
    lab()
    yield
    parts = [((0, 0, 3.4), (1.55, 1.35, 1.6)), ((0, 0, 1.75), (0.95, 0.85, 0.8), (0, 0, 0), 4, 3)]
    bot(parts, "limone", (0, 3.7, 2.5), "muso", 2, look=(0.9, -1, -0.2), iris="ee3a34", pattern=lambda p, n: STEEL if p.z < 1.95 else None)
    for z in (1.15, 1.45, 1.75):
        ring(0.98, (0, 0, z), "6c7898", 0.09, (90, 0, 0))
    for q in (-1, 1):
        limb([(q * 0.4, 0, 1.0), (q * 0.5, -0.1, 0.25)], "7c88a4", "scarpa", RED)
    limb([(-0.9, 0, 1.9), (-1.7, -0.4, 1.7), (-1.5, -0.8, 2.6)], "7c88a4", "guanto", RED)
    limb([(0.9, 0, 1.9), (1.4, -0.4, 1.4), (1.9, -0.6, 1.8)], "7c88a4", "guanto", RED)
    T([(-0.35, -1.0, 4.55), (-0.2, -0.95, 4.85), (-0.05, -1.0, 4.6), (0.1, -0.95, 4.85), (0.25, -1.0, 4.6), (0.4, -0.95, 4.8)], RUST, 0.05, 1)
    C((0.8, 0.2, 1.0), (2.3, -0.4, 3.2), WHITE)
    for x in (-0.15, 0.15):
        S((2.3 + x, -0.52, 3.2), (0.07, 0.04, 0.1), INK)
    sparkle((2.3, -0.7, 3.2), 1.0, 7)
    return view((0.2, 0, 2.9), 62)


def card_5():
    """Talazilla del Fumo Nero: va a carbone, a legna e a scuse."""
    pista()
    yield
    for x in (-1.5, 1.5):
        ruota((x, -0.3, 0.75), (0, 0, 70 if x > 0 else -70), 1.0, 0.72, BLACK, RED, 6, 0.4)
    bot([((0, 0, 2.1), (1.5, 1.7, 1.45), (0, 0, 0), 4, 2.6), ((0, 0.4, 1.0), (1.35, 1.2, 0.4), (0, 0, 0), 4, 5)], "acqua", (0, 2.6, 2.4), "gola", "storti", brows=0.3, pattern=lambda p, n: BLACK if abs(p.x) > 0.5 and p.z < 2.1 and abs(math.sin(p.x * 7) * math.sin(p.z * 6)) > 0.55 else None, iris="ff8a2c")
    ring(1.35, (0, -0.9, 2.1), GOLD, 0.09, a0=20, a1=160)
    L([(0, 0), (0.36, 0), (0.36, 1.2), (0.55, 1.5), (0.4, 1.5), (0, 1.3)], (0.3, 0.3, 3.4), RUST)
    trail((0.3, 0.2, 5.3), (-1.6, 0.6, 7.2), 0.45, 0.95, 5)
    limb([(1.3, -0.5, 1.9), (2.0, -1.0, 1.7), (2.2, -1.2, 2.7)], end="guanto", tip=GOLD)
    limb([(-1.3, -0.5, 1.9), (-2.0, -1.0, 1.5), (-1.9, -1.3, 0.9)], end="guanto", tip=GOLD)
    return view((0, 0, 3.3), 58)


def card_6():
    """Patccodorso del Fumo Nero: ha visto benissimo le stelle. Poi il tubo ha tossito."""
    tetto("notte", chimney=None)
    yield
    c = inventor("malva", "mela", coat="fff0c8", shirt=RED, right=(1.45, -1.3, 2.0, "presa"), left=(-1.6, -1.0, 1.2, "aperta"), mouth="muso", hair_="palla", hc="ffb040", look=(0.2, -1, 0), nose="ff7eac", tie=RED)
    p = c.front(0.45, c.ez)
    ring(0.52, (0.45, p.y - 0.24, c.ez), "2c2840", 0.16, coat=0)
    with posed((1.5, -1.45, 1.75), (0, 12, 0), 0.95):
        for z, r, q in ((0, 0.3, "3c86f0"), (1.0, 0.4, GOLD), (2.0, 0.5, "3c86f0")):
            L([(0, 0), (r, 0), (r + 0.06, 1.05), (0, 1.05)], (0, 0, z), q)
        L([(0, 0), (0.62, 0), (0.62, 0.2), (0, 0.2)], (0, 0, 3.05), RED)
    smoke([(1.4, -0.8, 5.6, 0.4), (0.6, -0.6, 6.4, 0.55)], "8c88b0")
    return view((0.2, 0, 3.2), 60)


def card_7():
    """Butomino del Bullone in Più: avanza un bullone. E una gamba."""
    officina(side=-1)
    yield
    with posed((0, 0, 0.2), (0, -11, 0)):
        torso((0, 0, 1.1), (0, 0, 0), 1.0, "acqua", 0.95, 0.95)
        limb([(-0.45, 0, 1.2), (-0.5, -0.1, 0.25)], end="scarpa", tip=RED, r=0.16)
        S((0.45, 0, 1.1), 0.22, BLACK)
        head((0, 0, 3.0), (0, 6, 0), 1.0, "acqua", "cupola", "boh", 2, look=(0.9, -1, 0.1), iris="ff8a2c")
        limb([(0.95, 0, 2.6), (1.7, -0.5, 2.3), (1.95, -0.9, 3.2)], end="pinza")
        limb([(-0.95, 0, 2.6), (-1.6, -0.5, 2.0), (-1.4, -0.9, 2.9)], end="guanto")
    bolt((1.5, -1.0, 4.55), (0, 12, 0), 0.75, GOLD)
    lines((1.5, -1.0, 4.4), (20, 60, 100, 140), 0.65, 0.95)
    with posed((1.55, -0.9, 0.15), (0, 68, 0)):
        limb([(0, 0, 0.9), (0, 0, 0)], end="scarpa", tip=RED, r=0.16)
    return view((0.1, 0, 3.1), 62)


def card_8():
    """Bronmbaffo Quasi Geniale: l'ombrello automatico. Piove, ma solo sotto."""
    campo()
    yield
    bot([((0, 0, 5.1), (2.1, 1.5, 1.35)), ((0, 0.1, 4.4), (2.25, 1.55, 0.4))], "viola", (0, 5.15, 2.2), "riso", 2, look=(0, -1, -0.5), pattern=lambda p, n: "ffd84c" if math.sin(math.atan2(p.x, 1.2 - p.y) * 9) > 0.2 and abs(p.x) > 0.95 else None, iris="58c04c")
    L([(0, 0), (0.12, 0), (0.05, 0.4), (0, 0.4)], (0, 0, 6.4), GOLD)
    T([(0.0, 0.3, 4.2), (0.0, 0.3, 1.0), (0.3, 0.3, 0.6), (0.7, 0.3, 0.9)], "7c4a34", 0.1)
    with posed((0, -0.4, 0), (0, 0, 0), 0.78):
        inventor("pesca", "pera", coat="74c8fa", shirt=WHITE, right=(1.35, -0.7, 1.0, "aperta"), left=(-1.35, -0.7, 1.0, "aperta"), mouth="muso", hair_=None, open_=0.45, look=(0, -1, 0.3), baffi="8c4a34")
    rain([(-1.7, -0.9, 2.9), (-1.35, -1.0, 1.7), (-1.9, -0.9, 0.9), (1.7, -0.9, 3.0), (1.4, -1.0, 1.9), (1.9, -0.9, 1.0), (-0.95, -1.2, 3.5), (1.0, -1.2, 3.6)], size=1.3)
    S((0, -0.6, 0.02), (2.2, 1.1, 0.05), "58b4f0")
    return view((0, 0, 3.4), 58)


def card_9():
    """Trumbazilla il Brevettato: la ruota quadrata. Dice che è più stabile."""
    brevetti(frames=(("quadra", -2.5), ("quadra", 2.5)))
    yield
    with posed((0, 0, 0.45), (0, 13, 0)):
        bot([((0, 0, 1.9), (1.75, 0.5, 1.75), (0, 0, 0), 4, 9)], "ottone", (0, 2.3, 2.7), "riso", 2, brows=-0.15, open_=0.6, pattern=lambda p, n: BLACK if max(abs(p.x), abs(p.z - 1.9)) > 1.42 else None, iris="3c86f0")
        rosette((1.05, -0.65, 1.15), 0, 0.75, "3c86f0")
        limb([(1.7, 0, 1.6), (2.15, -0.6, 2.2), (1.2, -1.0, 3.6)], end="pugno", tip=RED)
        limb([(-1.7, 0, 1.6), (-2.1, -0.6, 1.0), (-1.55, -0.95, 0.8)], end="pugno", tip=RED)
    patent((1.65, -1.3, 4.75), 8, 0.8, seal="ruota")
    lines((-1.5, -0.2, 0.3), (190, 215, 240), 0.4, 0.75)
    return view((0.15, 0, 2.9), 62)


def card_10():
    """Frotoffo del Fumo Nero: bolle di sapone. Il sapone era finito, il catrame no."""
    fiera()
    yield
    bot([((0, 0, 1.6), (1.35, 1.0, 1.2), (0, 0, 0), 4, 4)], "rosa", (0, 1.9, 2.4), "oh", 2, look=(0.2, -1, 0.7), open_=0.95)
    T([(0, 0.2, 2.6, 0.2), (0, 0.1, 3.4, 0.24), (0.1, -0.3, 3.8, 0.4), (0.2, -0.8, 3.95, 0.72)], GOLD, coat=0.6)
    S((0.22, -1.25, 3.98), (0.62, 0.3, 0.62), "3c3650", coat=0.9)
    for x, z, r in ((1.6, 4.8, 0.55), (-1.4, 5.0, 0.7), (0.3, 5.9, 0.8), (-2.1, 3.6, 0.4), (2.2, 6.2, 0.5), (-1.0, 6.9, 0.45)):
        S((x, -0.8, z), r, "4c4664", coat=0.95)
        S((x - r * 0.35, -0.8 - r * 0.8, z + r * 0.4), r * 0.18, WHITE, glow=1)
    for q in (-1, 1):
        limb([(q * 0.6, 0, 0.7), (q * 0.7, -0.2, 0.25)], end="scarpa", tip=BLUE)
        limb([(q * 1.3, 0, 1.7), (q * 1.9, -0.6, 1.3), (q * 2.1, -0.9, 2.2)], end="guanto", tip="ffffff")
    duck((-1.85, -1.4, 0), (0, 0, 10), 0.9, "4c4664")
    return view((0, 0, 3.4), 58)


def card_11():
    """Grunelauro il Brevettato: la gallina meccanica. Ha deposto un bullone, sodo."""
    brevetti("d8ecd0", low="98b890", frames=(("ingranaggio", -2.4), ("molla", 2.4)))
    yield
    parts = [((0, 0, 1.95), (1.5, 1.2, 1.2)), ((0, -0.2, 4.0), (0.95, 0.85, 0.9)), ((1.35, 0.2, 2.6), (0.5, 0.4, 0.7), (0, 25, 0))]
    bot(parts, "panna", (0, 4.15, 1.9), None, 2, tubes=[[(0, 0, 2.6, 0.7), (0, -0.15, 3.5, 0.55)]], look=(-0.5, -1, -0.45), open_=1.0, pupil=0.28, iris="ff8a2c", eye=1.05)
    for i, x in enumerate((-0.4, 0, 0.4)):
        gear((x, -0.2, 4.95 + 0.12 * (i == 1)), i * 12, 0.34, 1.0, 8, RED, 0.3)
    L([(0, 0.7), (0.16, 0.45), (0.38, 0), (0, 0)], (0, -0.95, 3.75), ORANGE, (100, 0, 0), 20)
    for q in (-1, 1):
        limb([(q * 0.55, 0, 1.0), (q * 0.6, -0.1, 0.1)], ORANGE, None, ORANGE, 0.09)
        for a in (-1, 0, 1):
            T([(q * 0.6, -0.1, 0.1), (q * 0.6 + a * 0.3, -0.6, 0.06)], ORANGE, 0.08)
        P([(0, 0.4), (0.95, 0.5), (0.7, 0.1), (0.9, -0.1), (0.55, -0.35), (0, -0.4)] if q > 0 else [(0, 0.4), (-0.95, 0.5), (-0.7, 0.1), (-0.9, -0.1), (-0.55, -0.35), (0, -0.4)], (q * 1.2, -0.6, 2.2), STEEL, (0, q * 12, 0), coat=0.5)
    ring(0.32, (0.0, -1.3, 2.2), GOLD, 0.1)
    for i in range(9):
        a = i * 0.7
        T([(-1.9 + math.cos(a) * 0.75, -1.4 + math.sin(a) * 0.35, 0.15), (-1.9 + math.cos(a + 1.4) * 0.8, -1.4 + math.sin(a + 1.4) * 0.4, 0.25)], "e8b840", 0.07)
    bolt((-1.9, -1.45, 1.25), (0, 0, 0), 0.9, STEEL, 1.0)
    lines((-1.9, -1.5, 1.2), (30, 70, 110, 150), 0.75, 1.1)
    return view((-0.2, 0, 3.0), 60)


def card_12():
    """Plombadorso Senza Istruzioni: "la freccia era in su". Era in giù."""
    garage("f4dcc0", "e8eef8")
    yield
    head((0, 0, 0.0), (0, 0, 0), 1.0, "rame", "larga", "boh", 2, antenna=False, look=(0, -1, 0.8), iris="3c86f0")
    torso((0, 0, 3.6), (180, 0, 180), 1.0, "rame", 1.0, 0.95)
    for q in (-1, 1):
        limb([(q * 0.55, 0, 3.55), (q * 0.95, -0.2, 4.3), (q * 0.75, -0.3, 5.2)], end=None, r=0.17)
        with posed((q * 0.75, -0.3, 5.3), (180, 0, 0)):
            limb([(0, 0, 0.4), (0, 0, 0)], end="scarpa", tip="3c86f0")
    limb([(1.35, 0, 1.1), (2.0, -0.6, 1.6), (2.0, -1.0, 2.6)], end="pinza")
    limb([(-0.95, 0, 2.2), (-1.8, -0.5, 1.9), (-1.9, -0.9, 1.0)], end="guanto")
    spring((0.3, -0.6, 2.9), (1.2, -1.0, 3.9), 0.16, 6, STEEL, 0.05)
    C((1.2, 0.05, 1.5), (-1.9, -1.2, 4.6), WHITE, 14, b=0.01)
    sketch("robot", (-1.9, -1.26, 4.6), 0.5, BLUE, 0.03)
    T([(-2.35, -1.3, 4.1), (-1.4, -1.3, 5.1)], RED, 0.05)
    return view((0, 0, 3.0), 60)


def card_13():
    """Patruldo Senza Istruzioni: le ha trovate adesso. A quota mille, in discesa."""
    cielo()
    yield
    with posed((0, 0.2, 1.3), (-18, 16, 0)):
        inventor("cielo", "zucca", coat="ff8a2c", shirt="fff04c", pants="7c3c9c", right=(1.35, -1.6, 1.9, "presa"), left=(-1.35, -1.6, 1.9, "presa"), legs="volo", mouth="oh", hair_="raggi", hc="fff04c", look=(0, -1, -0.8), open_=1.0, pupil=0.3, gogs=GOLD, nose="ff7eac")
        C((1.3, 0.8, 1.5), (0, 1.0, 1.7), RED, b=0.2)
    with posed((0.25, -1.9, 2.55), (-15, 14, 0)):
        for i in range(4):
            C((0.78, 0.05, 1.7), (-1.17 + i * 0.78, 0.09 * (i % 2), 0), WHITE, (0, 0, 14 * (-1) ** i), b=0.01)
        sketch("ombrello", (-0.7, -0.15, 0.1), 0.6, BLUE, 0.035)
        set_par.arrow((0.85, -0.18, 0.1), (0, 90, 0), 0.5, RED)
    fall([(-2.3, 5.8, 7.2), (-1.4, 6.6, 7.6), (1.6, 6.8, 7.8), (2.4, 5.2, 6.6), (0.3, 7.0, 7.9)], color="ffffff", r=0.07)
    return view((0, 0, 3.6), 58)


def card_14():
    """Tanerello dell'Esplosione Controllata: controllata da vicino."""
    bunker()
    yield
    boom((0, 1.0, 3.3), 3.3, 3)
    inventor("oliva", "uovo", coat="fff4dc", right=(1.6, -1.2, 1.9, "aperta"), left=(-1.6, -1.2, 1.9, "aperta"), mouth="riso", hair_="scossa", soot=True, look=(0, -1, 0), open_=1.0, pupil=0.22, nose="ff9c5c")
    smoke([(0.5, -0.2, 5.6, 0.35), (0.2, -0.2, 6.4, 0.5)])
    return view((0, 0, 3.1), 62)


def card_15():
    """Mormbabrax della Scintilla: il casco scaldatesta. Scalda anche il gatto."""
    lab(kinds=("ingranaggio", "lampada"))
    yield
    c = inventor("rosa", "pera", coat="b4e034", shirt=WHITE, right=(1.7, -0.9, 2.2, "aperta"), left=(-1.7, -0.9, 2.3, "aperta"), mouth="denti", hair_="scossa", hc="5c4a9c", look=(0, -1, 0.2), open_=1.0, pupil=0.2, nose=RED)
    L([(0.98, -0.12), (1.02, 0.0), (0.85, 0.5), (0.45, 0.8), (0, 0.88)], c.top(0, -0.55), STEEL, coat=0.8)
    for x, col in ((-0.5, RED), (0, GOLD), (0.5, "3c86f0")):
        T([c.top(x * 0.8, 0.1), (x * 2.2, 0.2, 6.2), (x * 4.4, 0.4, 7.4)], col, 0.07)
        S(c.top(x * 0.8, 0.12), 0.13, col)
    sparkle((0, -0.7, 5.0), 0.9, 7)
    with posed((-1.75, -1.3, 0), (0, 0, 14), 0.85):
        cat(color="ffa040")
        for i in range(14):
            a = i * math.tau / 14
            d = V((math.cos(a), 0, math.sin(a)))
            T([(*(V((0, 0.1, 1.1)) + d * 0.55), 0.14), (*(V((0, 0.1, 1.1)) + d * 1.05), 0.02)], "ffa040", coat=0)
    return view((0, 0, 3.2), 60)


def card_16():
    """Bupone Senza Istruzioni: li ha premuti tutti. Uno era quello giusto."""
    lab("e4dcf8", kinds=("elica", "razzo"), flasks=False)
    yield
    inventor("verde", "dado", coat="ff7eac", shirt="fff04c", right=(1.55, -1.75, 2.35, "punta"), left=(-1.55, -1.75, 2.35, "punta"), legs=None, L_=0.9, mouth="urlo", eyes=3, hair_="codini", hc="ff8a2c", more=((0.75, -1.9, 1.95, "punta"), (-0.75, -1.9, 1.95, "punta")), look=(0, -1, -0.6), nose=None)
    with posed((0, -1.9, 0), (0, 0, 0)):
        C((4.8, 1.3, 1.5), (0, 0, 0.75), "8c9cc0", b=0.12)
        for j in range(2):
            for i in range(7):
                S((-2.0 + i * 0.67, -0.68, 1.15 - j * 0.55), 0.2, (RED, GOLD, GREEN, "3c86f0", PINK)[(i * 3 + j * 2) % 5], coat=0.8)
        for x, a in ((-2.0, -30), (2.0, 30)):
            lever((x, 0, 1.5), (0, 0, 0), 0.8, GOLD, a)
    lines((0, -0.8, 4.9), (30, 60, 90, 120, 150), 1.2, 1.7, RED, 0.07)
    return view((0, 0, 2.9), 60)


def card_17():
    """Ciclabrax dell'Esplosione Controllata: popcorn per due. Quartieri."""
    fiera(colors=("ffd878", "ffffff"))
    yield
    bot([((0, 0, 1.7), (1.45, 1.2, 1.35), (0, 0, 0), 4, 3.2, -0.08)], "rosso", (0, 1.95, 2.6), "riso", 2, brows=-0.2, iris="58c04c", pattern=lambda p, n: WHITE if abs(p.x) > 0.95 and math.sin(p.x * 9) > 0 else None)
    L([(1.3, 0), (1.55, 0), (1.55, 0.22), (1.3, 0.22), (1.3, 0)], (0, 0, 2.85), GOLD, coat=0.7)
    rng = random.Random(4)
    rows = [(rng.uniform(-1.1, 1.1), rng.uniform(-0.8, 0.3), 3.1 + rng.uniform(0, 0.5)) for _ in range(10)] + [(rng.uniform(-2.6, 2.6), rng.uniform(-1.2, 0.4), rng.uniform(4.0, 7.0)) for _ in range(20)]
    for x, y, z in rows:
        for q in range(4):
            a = q * 1.6 + x
            S((x + math.cos(a) * 0.17, y - 0.05 * q, z + math.sin(a) * 0.17), 0.19, ("fffbe8", "fff0b0")[q % 2], coat=0)
    L([(0, 0.16), (0.2, 0.16), (0.2, 0), (1.5, -0.2), (1.5, -0.32), (0, -0.2)], (1.3, -0.3, 6.6), RED, (0, 32, 0))
    for q in (-1, 1):
        limb([(q * 1.35, 0, 1.7), (q * 2.0, -0.6, 1.9), (q * 2.1, -0.9, 2.9)], end="guanto")
        limb([(q * 0.6, 0, 0.6), (q * 0.7, -0.2, 0.2)], end="scarpa", tip=BLACK)
    return view((0, 0, 3.4), 58)


def card_18():
    """Sgrarubrax del Fumo Nero: lo spazzacamino automatico. Entrato, sì."""
    tetto("tramonto", chimney=None)
    yield
    C((2.6, 2.0, 2.4), (0, 0, 1.2), "e07050", b=0.08)
    for i in range(3):
        for j in range(3):
            C((0.76, 0.1, 0.5), (-0.85 + j * 0.85 + 0.2 * (i % 2), -1.0, 0.5 + i * 0.65), "c85840", b=0.03)
    C((3.0, 2.4, 0.4), (0, 0, 2.5), "a84c3c", b=0.08)
    smoke([(-1.0, 0.6, 3.2, 0.6), (1.1, 0.6, 3.3, 0.6), (-1.7, 0.8, 4.6, 0.8), (1.8, 0.9, 5.0, 0.9), (-1.0, 1.0, 6.2, 0.9), (0.9, 1.0, 6.7, 1.0)])
    head((0, -0.3, 2.7), (0, -6, 0), 1.0, "ferro", "secchio", "muso", 2, 1.1, open_=0.5, look=(0, -1, -0.3), pattern=lambda p, n: "443e58" if math.sin(p.x * 5 + 1) * math.sin(p.z * 6) > 0.35 else None)
    limb([(1.0, -0.5, 2.8), (1.8, -0.9, 3.3), (2.0, -1.1, 4.2)], end="guanto", tip=RED)
    with posed((2.05, -1.35, 4.5), (0, 6, 0)):
        T([(0, 0, -1.8), (0, 0, 1.0)], WOOD, 0.07)
        for i in range(12):
            a = i * math.tau / 12
            T([(0, 0, 1.2), (math.cos(a) * 0.55, -0.1, 1.2 + math.sin(a) * 0.55)], INK, 0.05, seg=6)
    limb([(-1.0, -0.5, 2.8), (-1.6, -1.1, 3.0), (-1.7, -1.4, 2.6)], end="guanto", tip=RED)
    return view((0, 0, 3.7), 58)


def card_19():
    """Blalalauro dell'Esplosione Controllata: ancora una pompata. L'ultima, promesso."""
    campo(tree=False)
    yield
    bot([((0, 0, 3.4), (2.15, 1.7, 2.0))], "blu", (0, 3.7, 3.2), "denti", 2, open_=1.0, pupil=0.2, look=(0.5, -1, -0.5), eye=1.0, brows=-0.35)
    for x, z, a in ((-1.3, 2.6, 30), (1.2, 4.9, -30)):
        for r in (45, -45):
            C((0.7, 0.08, 0.2), (x, -1.45 if z < 4 else -1.05, z), "f8d0a0", (0, a + r, 0), b=0.03)
    L([(0, 0), (0.3, 0), (0.16, 0.4), (0, 0.4)], (0, 0, 1.15), "3c86f0")
    T([(0, 0, 1.2), (0.3, -0.8, 0.3), (1.6, -1.3, 0.3)], BLACK, 0.09)
    L([(0, 0), (0.32, 0), (0.32, 1.0), (0, 1.0)], (1.8, -1.4, 0), RED)
    T([(1.8, -1.4, 1.0), (1.8, -1.4, 1.7)], STEEL, 0.07)
    T([(1.35, -1.4, 1.7), (2.25, -1.4, 1.7)], WOOD, 0.1)
    for x, z, r, h in ((-2.0, 0.0, 0.42, 1.5),):
        T([(x, -1.3, 0.1, r), (x, -1.3, h, r)], "3ca84c", coat=0)
        for i in range(12):
            a = i * 2.4
            S((x + math.cos(a) * r, -1.35 - abs(math.sin(a)) * r * 0.8, 0.3 + i * 0.11), 0.05, WHITE)
        T([(x + 0.3, -1.3, 0.8, 0.18), (x + 0.7, -1.3, 0.9, 0.18), (x + 0.72, -1.3, 1.4, 0.17)], "3ca84c", coat=0)
    return view((0, 0, 3.0), 58)


def card_20():
    """Trutto Senza Istruzioni: la sdraio si apre in un gesto. Quale, non lo dice."""
    lago()
    yield
    with posed((0, 0, 0.3), (0, 0, 0)):
        for q in (-1, 1):
            T([(q * 1.5, 0.3, 0), (-q * 1.2, 0.3, 4.4)], WOOD, 0.1)
            T([(q * 2.2, 0.0, 1.0), (-q * 0.4, 0.0, 0.1)], WOOD, 0.1)
        T([(-1.6, 0.3, 4.4), (1.6, 0.3, 4.4)], WOOD, 0.1)
        for i in range(6):
            P([(-1.2 + i * 0.4, 4.4), (-0.8 + i * 0.4, 4.4), (-0.55 + i * 0.3, 1.2), (-0.85 + i * 0.3, 1.2)], (0, 0.5, 0), ("ffffff", "3c86f0")[i % 2], thick=0.06)
    with posed((0, -0.3, 1.0), (0, -28, 0)):
        inventor("ottone", "mela", coat="ff7eac", shirt=WHITE, pants="38c8b0", right=(1.5, -0.9, 3.4, "aperta"), left=(-1.7, -0.9, 1.0, "aperta"), legs=((-1.0, -0.6, 1.3), (1.1, -0.6, 1.1)), mouth="denti", hair_="lati", hc="8c5434", look=(0.3, -1, 0), open_=0.6, nose=RED)
    T([(-1.7, -1.3, 1.1), (1.9, -1.3, 1.9)], WOOD, 0.1)
    C((0.5, 0.05, 0.6), (2.1, -1.3, 0.4), WHITE, 20, b=0.01)
    return view((0.1, 0, 2.8), 60)


def card_21():
    """Patnegnac del Bullone in Più: tre, due, uno... è decollato il bullone."""
    campo(mill=False)
    yield
    C((3.4, 1.6, 0.3), (-0.2, 0, 0.15), "8c9cc0", b=0.05)
    bot([], "panna", (-0.3, 3.3, 1.9), "oh", 2, tubes=[[(-0.3, 0, 1.0, 0.8), (-0.3, 0, 2.6, 1.15), (-0.3, 0, 4.2, 0.85), (-0.3, 0, 5.3, 0.1)]], look=(1.0, -1, 1.2), open_=0.95, pupil=0.32, pattern=lambda p, n: RED if p.z > 4.5 or p.z < 1.35 else None)
    for q in (-1, 1):
        P([(0, 0), (q * 0.9, -0.7), (q * 0.9, -1.3), (0, -0.6)], (-0.3 + q * 0.85, 0, 1.8), RED, coat=0.4)
        limb([(-0.3 + q * 1.05, 0, 2.7), (-0.3 + q * 1.6, -0.5, 2.1), (-0.3 + q * 1.75, -0.9, 2.9)], end="guanto")
    bolt((1.9, -0.8, 6.0), (0, 14, 0), 1.0, GOLD)
    with posed((1.65, -0.8, 4.9), (0, 194, 0), 0.6):
        set_par.flame((0, 0, 0))
    trail((1.55, -0.6, 3.6), (1.2, -0.4, 0.6), 0.25, 0.5, 5, "c8c4d8")
    fall([(2.4, 4.0, 5.0), (1.0, 4.2, 5.2)])
    return view((0.2, 0, 3.5), 58)


def card_22():
    """Blaccotto Quasi Geniale: l'imbuto fa entrare le idee. Finora solo pioggia."""
    tetto("pioggia")
    yield
    c = inventor("lime", "pera", coat="3c86f0", shirt="fff04c", pants=RUST, right=(1.45, -1.1, 1.0, "aperta"), left=(-1.45, -1.1, 1.0, "aperta"), mouth="muso", hair_=None, tw=0.95, look=(0, -1, 1.0), open_=0.7, nose="ff8a2c")
    with posed(c.top(0, 0.55), (180, 0, 0)):
        L([(0.2, 0), (0.3, 0.0), (0.25, -0.0), (0.25, 0.3), (0, 0.3)], (0, 0, 0), GOLD)
    L([(0.12, -0.3), (0.16, 0.35), (1.0, 1.25), (1.05, 1.35), (0.95, 1.35), (0, 0.6)], c.top(0, 0.1), GOLD, coat=0.7)
    S(c.top(0, 1.42), (0.92, 0.92, 0.1), "58b4f0", coat=0.8)
    for q in (-1, 1):
        T([c.top(q * 0.6, 1.42), c.top(q * 0.95, 1.2), c.top(q * 0.99, 0.3)], "58b4f0", 0.09)
        rain([(q * 1.02, -0.4, 3.6), (q * 0.98, -0.8, 1.9)])
    rain([(-2.4, -0.8, 6.4), (-1.6, -0.6, 5.2), (-2.2, -0.9, 3.8), (2.3, -0.8, 6.0), (1.7, -0.6, 5.0), (2.4, -0.9, 3.4), (-0.7, -0.6, 6.9), (0.8, -0.6, 7.2), (-2.4, -0.9, 1.6), (2.3, -0.9, 1.4)], size=1.2, tilt=0.4)
    return view((0, 0, 3.4), 58)


def card_23():
    """Zumganocchio del Fumo Nero: la bicicletta a carbone. Sempre in salita."""
    pista("tramonto", cones=False)
    yield
    with posed((0, 0, 0), (0, -7, 0)):
        for x in (-1.55, 1.55):
            ruota((x, -0.2, 0.95), 0, 1.0, 0.85, BLACK, GOLD, 8, 0.22)
        for a, b in (((-1.55, 0.95), (-0.6, 2.0)), ((-0.6, 2.0), (1.0, 2.0)), ((1.55, 0.95), (1.1, 2.5)), ((-0.6, 2.0), (0.1, 0.8)), ((0.1, 0.8), (1.05, 2.0)), ((0.1, 0.8), (-1.55, 0.95))):
            T([(a[0], -0.35, a[1]), (b[0], -0.35, b[1])], RED, 0.1)
        T([(1.1, -0.35, 2.5), (1.4, -0.9, 2.7)], STEEL, 0.08)
        with posed((-0.35, 0.1, 1.5)):
            inventor("cielo", "uovo", coat="8c4ad0", shirt="ffd84c", pants="3c4668", right=(1.65, -0.9, 1.25, "presa"), left=(-1.35, -1.0, 1.6, "aperta"), legs=((-0.3, -0.6, -0.55), (0.9, -0.6, -0.1)), mouth="gola", hair_="ciuffo", hc=RED, look=(0.6, -1, 0), nose="ffd84c", gogs="8c5a34")
        L([(0, 0), (0.62, 0), (0.62, 1.1), (0.4, 1.35), (0, 1.35)], (-1.75, 0.2, 2.0), "4c4668")
        S((-1.75, -0.45, 2.5), (0.3, 0.1, 0.26), ORANGE, glow=1)
        L([(0, 0), (0.2, 0), (0.2, 0.7), (0.3, 0.9), (0, 0.9)], (-1.75, 0.2, 3.3), RUST)
    trail((-2.0, 0.4, 4.6), (-0.6, 0.9, 7.2), 0.4, 0.85, 5)
    return view((0, 0, 3.4), 57)


def card_24():
    """Sgranebrax lo Sperimentale: annaffia le piante. Ha deciso di essere una pianta."""
    campo("alba", mill=False, clouds=((3.2, 10.2, 1.3),))
    yield
    bot([((0, 0, 1.75), (1.3, 1.1, 1.25), (0, 0, 0), 4, 3.4)], "verde", (0, 2.0, 2.4), "riso", 2, open_=0.35, iris="ff8a2c")
    T([(1.1, 0, 1.3, 0.3), (2.0, 0, 2.2, 0.22), (2.1, 0, 3.8, 0.18), (1.5, -0.1, 4.7, 0.16)], GREEN, coat=0.4)
    L([(0, 0), (0.16, 0), (0.45, 0.4), (0, 0.45)], (1.4, -0.1, 4.8), GOLD, (0, -128, 0))
    ring(0.85, (-1.3, 0.1, 2.1), GREEN, 0.13, a0=80, a1=280)
    T([(0, 0, 2.9), (0.1, 0, 3.5)], "3c8c3c", 0.09)
    for q in (-1, 1):
        S((q * 0.4, -0.1, 3.25), (0.4, 0.14, 0.17), "6ccc4c", (0, -q * 25, 0))
    for i in range(8):
        a = i * math.tau / 8
        S((0.1 + math.cos(a) * 0.42, -0.1, 3.95 + math.sin(a) * 0.42), (0.26, 0.12, 0.26), PINK)
    S((0.1, -0.25, 3.95), 0.27, GOLD)
    rain([(1.0, -0.4, 4.4), (0.75, -0.5, 4.0), (0.95, -0.5, 3.5), (0.55, -0.5, 3.1), (1.2, -0.4, 3.9)], size=1.0)
    for q in (-1, 1):
        limb([(q * 0.6, 0, 0.8), (q * 0.65, -0.2, 0.25)], end="scarpa", tip="ffd84c")
    limb([(-1.2, -0.2, 1.5), (-1.9, -0.7, 1.2), (-2.1, -0.9, 2.0)], end="guanto", tip="ffd84c")
    for x in (-2.0, 2.1):
        T([(x, -1.4, 0), (x + 0.1, -1.4, 0.6), (x + 0.35, -1.4, 0.75)], "a89c4c", 0.05)
        S((x + 0.4, -1.45, 0.62), 0.16, "c8a86c", coat=0)
    return view((0.1, 0, 2.8), 60)


def card_25():
    """Gruruldo dell'Esplosione Controllata: il cavatappi a pressione. Il tappo è a Lisbona."""
    fiera("tramonto", colors=("c090e8", "ffffff"))
    yield
    boom((0, 0.9, 5.3), 2.2, 6, ("ffe648", WHITE))
    bot([], "verde", (0, 2.5, 2.3), "urlo", 2, tubes=[[(0, 0, 0.5, 1.15), (0, 0, 2.6, 1.2), (0, 0, 3.6, 0.75), (0, 0, 4.2, 0.42), (0, 0, 4.9, 0.4)]], open_=1.0, pupil=0.25, look=(0, -1, 0.7), pattern=lambda p, n: GOLD if p.z > 4.2 else "fff0c8" if 0.6 < p.z < 1.3 else None)
    for x, z, r in ((0, 5.3, 0.42), (-0.5, 5.6, 0.4), (0.45, 5.7, 0.45), (0.0, 6.0, 0.5), (-0.7, 5.0, 0.3), (0.75, 5.1, 0.3), (-0.6, 4.4, 0.22), (0.62, 4.3, 0.24)):
        S((x, -0.3, z), r, "fffdf0", coat=0)
    L([(0, 0), (0.28, 0), (0.28, 0.5), (0.42, 0.55), (0.42, 0.85), (0, 0.9)], (1.5, -0.4, 6.5), "d89c60", (0, 35, 0))
    whoosh([(0.7, 1.3, 6.4), (0.9, 1.5, 6.0)], -0.4)
    for q in (-1, 1):
        limb([(q * 1.15, 0, 2.3), (q * 1.8, -0.6, 2.6), (q * 2.0, -0.9, 3.6)], end="guanto", tip=RED)
    return view((0, 0, 3.5), 58)


def card_26():
    """Blarello del Bullone in Più: la calamita. Glieli restituirebbe volentieri."""
    officina("d8e8f8", "b8c4d8", tools=False)
    yield
    bot([], "rosso", (0, 4.75, 2.3), "denti", 2, drop=0.42, tubes=[[(-1.3, 0, 1.0, 0.62), (-1.5, 0, 2.6, 0.7), (-1.0, 0, 3.9, 0.95), (0, 0, 4.4, 1.2), (1.0, 0, 3.9, 0.95), (1.5, 0, 2.6, 0.7), (1.3, 0, 1.0, 0.62)]], look=(0, -1, -0.7), brows=-0.3, pattern=lambda p, n: "dce4f4" if p.z < 1.7 else None, iris="3c86f0")
    rng = random.Random(8)
    for i in range(9):
        x = -1.9 + i * 0.47
        side = -1 if x < 0 else 1
        bolt((side * 1.25 + rng.uniform(-0.55, 0.55), -0.75 + rng.uniform(-0.1, 0.1), 0.6 + rng.uniform(-0.1, 1.0)), (rng.uniform(40, 100), rng.uniform(-60, 60), 0), 0.55, (STEEL, GOLD, RUST)[i % 3])
    spanner((0, -0.7, 1.4), 82, 0.9, "8c9cc0")
    nut((1.95, -0.6, 3.3), 0, 0.8)
    nut((-2.1, -0.6, 2.9), 0, 0.7, STEEL)
    screwdriver((-1.9, -0.7, 3.9), 60, 0.8)
    for q in (-1, 1):
        limb([(q * 1.2, 0, 0.7), (q * 1.25, -0.2, 0.25)], end="scarpa", tip=BLACK)
    lines((0, -0.9, 5.9), (45, 70, 110, 135), 0.25, 0.65)
    return view((0, 0, 3.1), 59)


def card_27():
    """Zumfozilla Senza Istruzioni: la scala orizzontale. Non cade nessuno, sale nessuno."""
    garage("e0d8f4", "fff0d0", tires=False)
    yield
    inventor("rame", "fagiolo", coat="58c04c", shirt=WHITE, pants="5c5878", right=(1.75, -0.6, 1.5, "presa"), left=(-1.75, -0.6, 1.5, "presa"), mouth="boh", hair_="codini", hc="fff04c", look=(-0.7, -1, 0.1), nose="ff7eac", tie=RED)
    for y, z in ((-0.95, 1.65), (0.75, 1.65)):
        T([(-3.4, y, z), (3.4, y, z)], GOLD, 0.1)
    for x in (-2.6, -1.2, 1.2, 2.6):
        T([(x, -0.95, 1.65), (x, 0.75, 1.65)], GOLD, 0.08)
    cat((2.35, -0.5, 1.75), (0, 0, -10), 0.72, "8c88a8")
    T([(-2.4, -0.9, 1.65), (-2.4, -0.9, 1.0)], INK, 0.03)
    L([(0, 0), (0.4, 0), (0.46, 0.65), (0.4, 0.65), (0, 0.5)], (-2.4, -0.9, 0.35), "3c86f0")
    return view((0, 0, 2.9), 62)


def card_28():
    """Bugnac del Primo Collaudo: vola a pedali. I pedali volano, per ora."""
    pista(cones=False)
    yield
    with posed((0, 0, 0.55), (0, 7, 0)):
        for q, a in ((-1, -4), (1, 28)):
            with posed((q * 0.9, 0.5, 3.3), (0, a if q > 0 else a, 0)):
                P([(0, 0.35), (q * 2.0, 0.55), (q * 2.35, 0.1), (q * 1.9, -0.25), (q * 1.3, -0.1), (q * 0.7, -0.35), (0, -0.3)], (0, 0, 0), "ffe8a0", thick=0.1)
                for x in (0.0, 1.0, 1.9):
                    T([(0, -0.1, 0.25), (q * x, -0.1, -0.2 + 0.05 * x)], WOOD, 0.045, seg=8)
        T([(-1.0, 0.3, 3.3), (1.0, 0.3, 3.3)], WOOD, 0.12)
        with posed((0, 0, 0.5)):
            inventor("pesca", "dado", coat="38c8b0", shirt=WHITE, pants=RUST, right=(1.0, -1.35, 1.3, "presa"), left=(-1.0, -1.35, 1.3, "presa"), legs=((-0.7, -0.8, 0.15), (0.7, -0.8, -0.25)), mouth="denti", hair_=None, gogs="8c5a34", look=(0.5, -1, 0.2), baffi="5c3424", nose="ff8a7c")
        T([(-1.1, -1.4, 1.75), (1.1, -1.4, 1.75)], RED, 0.09)
        ruota((0, -0.9, 0.2), (0, 0, 90), 0.8, 0.8)
    L([(0, 0.95), (0.5, 0.82), (0.95, 0.3), (1.0, 0), (0.9, 0)], (0.32, -0.05, 4.05), "a86c3c", (0, 7, 0))
    propeller((-1.4, -0.8, 5.9), (40, 20, 0), 0.9, 1.3, 2, RED, 20)
    C((0.5, 0.2, 0.16), (2.1, -1.2, 5.3), BLACK, 30)
    lines((-1.4, -0.8, 5.9), (200, 230, 260), 1.3, 1.7)
    return view((0, 0, 3.2), 56)


def card_29():
    """Frobignac lo Sperimentale: occhiali col tergicristallo. Per chi piange di successo."""
    lab("fce8d0", kinds=("ingranaggio", "molla"))
    yield
    c = inventor("viola", "fagiolo", hs=1.12, coat=WHITE, shirt="ff8a2c", right=(1.65, -1.1, 3.0, "punta"), left=(-1.6, -1.0, 1.4, "aperta"), mouth="riso", hair_="ricci", hc="38c8b0", look=(0, -1, 0), eye=0.4, brows=False, nose="ff7eac")
    y = c.front(0.5, c.ez).y - 0.32
    goggles((0, y, c.ez + 0.05), 0, 0.95, 0.5, 0.55, RED, None, 0.95)
    for q in (-1, 1):
        T([(q * 0.62, y - 0.2, c.ez - 0.5), (q * 0.62 - 0.42, y - 0.24, c.ez + 0.3)], BLACK, 0.05)
        T([(q * 0.62 - 0.55, y - 0.28, c.ez - 0.12), (q * 0.62 - 0.25, y - 0.28, c.ez + 0.5)], INK, 0.075)
        ring(0.85, (q * 0.62, y - 0.2, c.ez - 0.5), "7c90b8", 0.03, a0=60, a1=100, glow=1)
    rain([(-1.75, -0.9, 4.5), (1.75, -0.9, 4.6), (-1.5, -0.9, 3.7), (-2.1, -0.9, 3.9)], size=1.2)
    return view((0, 0, 3.0), 64)


def card_30():
    """Trunetto del Primo Collaudo: il paracadute si apre sempre. Dopo un po'."""
    campo(mill=False, fence=False)
    yield
    S((0, 0.2, 0.0), (2.4, 1.4, 0.16), "c89868", coat=0)
    for i in range(9):
        a = i * math.tau / 9
        S((math.cos(a) * 2.3, 0.2 + math.sin(a) * 1.3, 0.1), (0.42, 0.35, 0.28), "b07c50", coat=0)
    inventor("oliva", "uovo", coat=RED, shirt="fff04c", pants="3c4668", right=(1.4, -1.0, 0.7, "aperta"), left=(-1.4, -1.0, 0.7, "aperta"), legs="steso", L_=0.25, mouth="boh", eyes="storti", hair_="chiazza", hc="4c3a54", look=(0.4, -1, 0.5), open_=0.6, nose="ff8a2c", tilt=-12)
    for i in range(6):
        P([(-1.8 + i * 0.6, 0.12 * (1 if i in (0, 5) else 0)), (-1.2 + i * 0.6, 0.12 * (1 if i in (0, 5) else 0)), (-0.7 + i * 0.28 + 0.0, 1.0 + 0.2 * (1 if 0 < i < 5 else 0)), (-0.98 + i * 0.28, 1.0 + 0.2 * (1 if 0 < i < 5 else 0))], (0.2, 0.4, 5.4), ("3c86f0", "ffffff")[i % 2], thick=0.5)
    for x in (-1.6, -0.55, 0.55, 1.6):
        T([(x + 0.2, 0.3, 5.5), (0.45 if x > 0 else -0.45, 0.3, 1.6)], INK, 0.025, seg=6)
    for i in range(4):
        a = i * math.tau / 4 + 0.5
        P(star(5, 0.24, 0.1), (math.cos(a) * 1.35, -0.4 + math.sin(a) * 0.5, 4.15 + 0.12 * math.sin(a)), "ffd428", glow=1)
    return view((0, 0, 3.2), 58)


def card_31():
    """Trurudorso Quasi Geniale: il barbiere automatico. Sa fare un taglio: metà."""
    fiera()
    yield
    with posed((-0.95, 0.2, 0)):
        inventor("rosa", "uovo", coat="74c8fa", shirt="74c8fa", legs="seduto", L_=1.0, right=None, left=None, mouth="muso", hair_=None, look=(0.9, -1, 0.3), buttons=None, nose=RED, hs=0.95)
        for i in range(6):
            a = math.radians(-95 + i * 17)
            S((math.sin(a) * 0.95, 0.1, 3.4 + math.cos(a) * 1.15), 0.42, "7c4a24", coat=0)
        stool(h=1.0, color=RED)
    for x, z in ((0.0, 0.25), (-0.4, 0.15), (0.5, 0.2), (-1.9, 0.2)):
        for q in (-0.2, 0, 0.2):
            T([(x + q - 0.12, -1.5, z - 0.1, 0.05), (x + q, -1.5, z + 0.12, 0.06), (x + q + 0.2, -1.5, z + 0.02, 0.01)], "7c4a24", coat=0)
    torso((1.75, 0.6, 1.6), (0, 0, 0), 0.72, "ferro")
    limb([(1.75, 0.6, 1.6), (1.75, 0.6, 0.6)], end="ruota", r=0.15)
    head((1.75, 0.5, 3.1), (0, -8, 0), 0.75, "ferro", "cupola", "riso", 1, look=(-0.7, -1, 0.2), iris=RED)
    limb([(1.15, 0.4, 2.8), (0.7, -0.3, 3.5), (0.45, -0.6, 4.7)], end=None)
    for q in (-1, 1):
        T([(0.45, -0.6, 4.7), (0.05 + q * 0.16, -0.6, 5.3), (-0.35 + q * 0.26, -0.6, 5.7)], GOLD, 0.09, coat=0.7)
    limb([(2.35, 0.4, 2.8), (2.75, -0.3, 2.3), (2.5, -0.6, 1.8)], end="pinza")
    return view((0.4, 0, 3.0), 58)


def card_32():
    """Rilapone Brevettato: la poltrona a espulsione. Collaudo riuscito, soffitto meno."""
    brevetti(frames=(("molla", -2.6), ("razzo", 2.6)), z=4.2)
    with no_shadow():
        C((60, 4, 0.5), (0, 3.6, 7.4), "f4e4c0", b=0.01)
    yield
    # chi collaudava è rimasto su
    P(star(9, 1.25, 0.8, 4), (0.05, 0.4, 7.0), "5c4a50", thick=0.05)
    for q in (-1, 1):
        T([(q * 0.35, 0.3, 7.0, 0.3), (q * 0.4, 0.2, 6.0, 0.24), (q * 0.55 + 0.15, 0.1, 5.2, 0.2)], "3c86f0", coat=0)
        S((q * 0.55 + 0.15, -0.1, 5.0), (0.3, 0.5, 0.22), RUST)
    bot([((0, 0.2, 1.75), (1.55, 0.75, 1.65), (0, 0, 0), 4, 3.4), ((-1.45, -0.4, 1.2), (0.42, 0.85, 0.85), (0, 0, 0), 4, 3), ((1.45, -0.4, 1.2), (0.42, 0.85, 0.85), (0, 0, 0), 4, 3)], "rosso", (0, 2.55, 2.4), "gola", 2, look=(0.1, -1, 0.8), open_=0.95, brows=-0.2, iris="58c04c")
    with posed((0, -0.6, 0.6), (0, 0, 0)):
        spring((0, 0, 0.2), (0.15, -0.3, 1.0), 0.45, 3, STEEL, 0.08)
    for q in (-1, 1):
        L([(0, 0), (0.15, 0), (0.22, 0.4), (0, 0.4)], (q * 1.3, -0.8, 0), WOOD)
    fall([(-0.9, 4.0, 4.9), (0.9, 4.0, 4.9), (0.1, 3.9, 4.6)], -0.4)
    rosette((1.5, -1.35, 1.5), 0, 0.6, "3c86f0")
    return view((0, 0, 3.4), 58)


def card_33():
    """Patmbatto del Primo Collaudo: il sottomarino galleggia. Era l'unica cosa da non fare."""
    lago(pier=False)
    yield
    bot([((0, 0, 1.6), (2.1, 1.3, 1.4), (0, 0, 0), 4, 2.3), ((0, 0.2, 3.1), (0.65, 0.6, 0.6), (0, 0, 0), 4, 3)], "limone", (0, 1.95, 2.9), "boh", "larghi", brows=-0.3, look=(0.3, -1, 0.6), iris="3c86f0")
    T([(0.1, 0.2, 3.6), (0.1, 0.2, 4.9), (0.1, -0.2, 5.2)], STEEL, 0.15, coat=0.6)
    D(0.24, (0.1, -0.3, 5.2), "a8ecf4", 0.14, 0.9)
    for x, z in ((-1.55, 1.3), (1.6, 1.4), (0.95, 0.95)):
        for i in range(5):
            S((x * (1.05 + 0.09 * i), -1.2 - 0.15 * i, z + 0.32 * i - 0.13 * i * i), 0.09 + 0.02 * i, "58b4f0", coat=0.7)
    for x, z, a in ((-0.9, 0.9, 15),):
        for r in (45, -45):
            C((0.75, 0.1, 0.22), (x, -1.32, z), "f8d0a0", a + r, b=0.03)
    S((0, -0.8, 0.05), (2.7, 1.3, 0.16), "bce8ff", coat=0)
    for q in (-1, 1):
        limb([(q * 1.7, -0.2, 1.8), (q * 2.3, -0.7, 2.3), (q * 2.1, -1.0, 3.2)], end="guanto", tip=RED)
    with posed((0.1, 0.1, 5.3)):
        bird((0, 0, 0.12), 0, 0.9, "ffffff")
    return view((0, 0, 2.8), 58)


def card_34():
    """Rinetto del Primo Collaudo: pattini a razzo. I pattini sono arrivati."""
    pista()
    yield
    with posed((0.75, 0, 2.6), (0, -52, 0), 0.92):
        inventor("acqua", "uovo", coat=RED, shirt=WHITE, pants="5c5878", right=(1.5, -0.8, 2.7, "aperta"), left=(-1.6, -0.8, 1.6, "aperta"), legs=((-0.6, -0.4, -0.5), (0.7, -0.3, -0.25)), mouth="urlo", hair_="ciuffo", hc="ff8a2c", look=(0.4, -1, -0.3), open_=1.0, pupil=0.25, nose="ffc42e")
        for x, z in ((-0.6, -0.72), (0.7, -0.47)):
            L([(0, 0), (0.17, 0), (0.24, 0.8), (0.1, 1.05), (0, 1.05)], (x - 0.4, -0.7, z - 0.1), "3c86f0", (90, 0, 0))
            for y in (-0.8, 0.05):
                S((x, y, z - 0.08), 0.16, GOLD)
    for z in (1.3, 2.6):
        set_par.flame((2.05, -0.2, z - 0.55), (0, 88, 0), 0.55)
    smoke([(2.6, 0.4, 0.5, 0.4), (1.9, 0.4, 0.35, 0.3)], "c8c4d8")
    whoosh([(2.4, 0.9, 4.7), (2.7, 1.2, 4.2), (2.4, 1.4, 0.8)])
    return view((0, 0, 3.0), 55)


def card_35():
    """Zumzzinocchio lo Sperimentale: la pozione per crescere. Ha cominciato dalla mano."""
    lab("e0f4d8", kinds=("lampada", "molla"))
    yield
    inventor("malva", "mela", coat="ffc42e", shirt="38c8b0", right=None, left=(-1.5, -1.1, 1.9, "presa"), mouth="oh", hair_="chiazza", hc="4c3a54", look=(0.9, -1, 0.3), open_=1.0, pupil=0.28, nose=RED, hs=0.9)
    col = monsters.COLORS["malva"][0]
    T([(0.5, 0, 1.9, 0.18), (1.2, -0.3, 1.6, 0.28), (1.75, -0.5, 2.4, 0.42)], col, coat=0.2)
    S((1.75, -0.6, 3.2), (0.85, 0.45, 0.85), col)
    for i, (x, z, r) in enumerate(((1.05, 4.9, -14), (1.5, 5.3, -4), (1.98, 5.25, 6), (2.45, 4.8, 18))):
        T([(1.2 + i * 0.36, -0.6, 3.6, 0.3), ((1.2 + i * 0.36 + x) / 2, -0.65, (3.6 + z) / 2, 0.29), (x, -0.6, z, 0.26)], col, coat=0.2)
        S((x, -0.86, z + 0.05), (0.15, 0.06, 0.2), "ffd8f0")
    T([(1.1, -0.7, 3.0, 0.3), (0.65, -0.95, 3.5, 0.27)], col, coat=0.2)
    with posed((-1.5, -1.45, 1.75), (0, -14, 0)):
        L([(0, 0), (0.42, 0), (0.48, 0.2), (0.14, 0.75), (0.14, 1.1), (0, 1.1)], (0, 0, 0), "8cf07c", coat=0.8)
        for i in range(3):
            S((0.1 * (i - 1), 0, 1.3 + i * 0.28), 0.1 + 0.03 * i, "8cf07c", coat=0.8)
    lines((1.8, -0.6, 4.4), (20, 60, 90, 120), 1.35, 1.7)
    return view((0.2, 0, 3.1), 60)


def card_36():
    """Gnombamino lo Sperimentale: il mantello dell'invisibilità. Taglia corta."""
    officina("d8f0e4", "c8c0a8")
    yield
    c = inventor("ottone", "fagiolo", coat=WHITE, right=None, left=None, legs=None, L_=1.35, mouth="riso", hair_="lati", hc=RUST, look=(0.3, -1, -0.4), open_=0.55, nose="ff7eac", pattern=lambda p, n: None)
    P([(-0.85, 2.7), (0.85, 2.7), (1.35, 0.9), (0.95, 1.15), (0.5, 0.85), (0.0, 1.15), (-0.5, 0.85), (-0.95, 1.15), (-1.35, 0.9)], (0, -0.95, 0), "b8dcf4", thick=0.1, coat=0.6)
    P([(-0.62, 2.5), (-0.3, 2.5), (-0.55, 1.3), (-0.95, 1.3)], (0, -1.05, 0), "ffffff", thick=0.04, glow=1)
    for x, z in ((-0.1, 2.0), (0.55, 1.7), (0.35, 2.3), (-0.95, 1.05)):
        P(star(4, 0.2, 0.06), (x, -1.08, z), "ffe45c", thick=0.04, glow=1)
    for q in (-1, 1):
        T([(q * 0.3, -0.1, 0.9, 0.2), (q * 0.36, -0.1, 0.2, 0.17)], monsters.COLORS["ottone"][0])
        S((q * 0.38, -0.3, 0.15), (0.27, 0.45, 0.19), RED)
        T([(q * 0.18, -0.35, 0.55), (q * 0.6, -0.25, 0.55)], WHITE, 0.08)
    lines(c.top(0, 0.1), (40, 90, 140), 0.9, 1.3)
    mouse((2.0, -1.2, 0), (0, 0, 20), 1.0)
    return view((0.1, 0, 2.8), 62)


def card_37():
    """Spenemino il Prototipo: l'uno è scappato, il due anche. Il tre ci pensa."""
    ripostiglio()
    yield
    spring((0, 0, 0.3), (0.3, 0, 3.0), 0.75, 6, "38c8b0", 0.14, 0.6)
    L([(0, 0), (1.1, 0), (1.0, 0.3), (0, 0.3)], (0, 0, 0), RUST)
    head((0.3, 0, 3.0), (0, 8, 0), 1.0, "rame", "tonda", "denti", 3, 1.1, iris="58c04c")
    limb([(0.7, -0.4, 2.7), (1.5, -0.6, 2.3), (2.0, -0.8, 3.1)], STEEL, "pinza", GOLD)
    limb([(-0.3, -0.4, 2.5), (-1.3, -0.6, 2.1), (-1.8, -0.8, 1.4)], STEEL, "pinza", GOLD)
    D(0.42, (0.05, -1.0, 1.6), WHITE, 0.1)
    digits((0.05, -1.15, 1.6), "3", 0.62, RED, 0)
    return view((0.1, 0, 2.9), 62)


def card_38():
    """Sgraccopone dell'Esplosione Controllata: la torta che si accende da sola. E poi si spegne."""
    fiera("alba", colors=("f8a0c8", "ffffff"))
    yield
    for z, r, col, h in ((0.2, 1.8, "ffd8e8", 1.3), (1.5, 1.35, "fff4d0", 1.15)):
        L([(0, 0), (r, 0), (r, h), (0, h)], (0, 0, z), col)
        for i in range(12):
            a = i * math.tau / 12
            S((math.cos(a) * r, math.sin(a) * r, z + h - 0.08), 0.28 if z < 1 else 0.22, RED if i % 2 else WHITE, coat=0.5)
    L([(0, 0), (2.3, 0), (2.4, 0.2), (0, 0.2)], (0, 0, 0), "8cc8f0")
    bot([], "rosa", (0, 4.4, 1.7), "gola", 2, tubes=[[(0, 0, 2.6, 0.72), (0, 0, 4.0, 0.76), (0, 0, 5.2, 0.7)]], look=(0, -1, 0.9), open_=1.0, pupil=0.28, pattern=lambda p, n: WHITE if math.sin(p.z * 5 + p.x * 2.4) > 0.55 else None)
    T([(0, 0, 5.8), (0.1, 0, 6.2)], INK, 0.05)
    sparkle((0.15, -0.3, 6.6), 1.35, 9)
    P(star(9, 0.62, 0.35, 2), (0.15, -0.4, 6.6), ORANGE, glow=1)
    for x, z, col in ((-1.9, 5.2, "ffd8e8"), (1.9, 4.6, "fff4d0"), (-1.6, 3.7, RED), (2.1, 6.0, WHITE)):
        S((x, -0.5, z), (0.3, 0.2, 0.22), col, (0, 30 * x, 0), coat=0.2)
    for q in (-1, 1):
        limb([(q * 0.7, -0.1, 3.4), (q * 1.4, -0.5, 3.1), (q * 1.7, -0.9, 4.1 if q > 0 else 2.6)], end="guanto", tip="3c86f0", size=0.85)
    return view((0, 0, 3.6), 57)


def card_39():
    """Patffo della Scintilla: il cane robot ha preso la coda. La coda era la spina."""
    garage("fce4c0", "dcecf8")
    yield
    parts = [((0.55, 0.2, 1.75), (1.35, 0.85, 0.85), (0, 0, 0), 4, 4), ((-1.05, -0.3, 2.9), (1.05, 0.8, 0.85), (0, 0, 0), 4, 4), ((-1.05, -1.0, 2.5), (0.6, 0.5, 0.42), (0, 0, 0), 4, 3.4)]
    bot(parts, "acqua", (-1.05, 3.25, 2.2), None, 2, look=(0.7, -1, -0.3), open_=0.95, iris="ff8a2c", pattern=lambda p, n: "ffc42e" if p.x > 1.45 else None)
    S((-1.05, -1.5, 2.72), (0.24, 0.16, 0.18), INK, coat=0.9)
    for q in (-1, 1):
        T([(-1.05 + q * 0.8, -0.2, 3.6, 0.2), (-1.05 + q * 1.15, -0.25, 3.5, 0.24), (-1.05 + q * 1.3, -0.35, 2.9, 0.18)], RUST)
    for x in (-0.35, 1.45):
        for y in (-0.35, 0.6):
            limb([(x, y, 1.2), (x + 0.08, y, 0.25)], end="scarpa", tip=RED, r=0.13, size=0.8)
    # la coda gira tutto attorno e finisce in bocca
    T([(1.8, 0.3, 2.0), (2.6, -0.2, 2.4), (2.3, -1.2, 1.3), (0.8, -1.7, 0.9), (-0.4, -1.7, 1.5), (-0.75, -1.6, 2.1)], BLACK, 0.09)
    spina((-0.95, -1.6, 2.3), (0, -40, 0), 0.85, GOLD)
    sparkle((-1.0, -1.7, 2.25), 0.85, 7, turn=15)
    lines((-1.05, -0.5, 3.9), (60, 90, 120), 0.35, 0.8)
    return view((0.15, 0, 2.5), 60)


def card_40():
    """Sgrambaffo Senza Istruzioni: otto braccia, otto cavi, zero idee."""
    lab(kinds=("ingranaggio", "robot"), board=True)
    yield
    bot([((0, 0, 3.6), (1.45, 1.2, 1.35)), ((0, 0, 2.6), (1.15, 1.0, 0.7))], "viola", (0, 3.75, 2.5), "boh", "storti", brows=-0.25, look=(-0.5, -1, -0.4), iris="ffc42e")
    for i, (x, z, col) in enumerate(((-2.3, 1.0, RED), (-2.4, 3.0, GOLD), (-2.0, 4.8, GREEN), (2.0, 4.9, ORANGE), (2.4, 3.1, "3c86f0"), (2.3, 1.0, PINK))):
        s = 1 if x > 0 else -1
        T([(s * 0.8, 0, 2.6, 0.2), (s * 1.6, -0.5, 2.0 + 0.3 * (i % 3), 0.17), (x * 0.95, -0.7, z - 0.3, 0.14), (x, -0.8, z, 0.12)], monsters.COLORS["viola"][0])
        spina((x, -0.9, z + 0.25), (0, 25 * s if z > 2 else 150 * s, 0), 0.85, col)
    for q in (-1, 1):
        T([(q * 0.5, 0, 2.2, 0.24), (q * 0.9, -0.3, 1.0, 0.2), (q * 0.6, -0.5, 0.2, 0.2)], monsters.COLORS["viola"][0])
    for col, pts in ((RED, [(-2.2, -1.0, 0.8), (-0.8, -1.4, 1.9), (0.6, -1.4, 1.2), (1.7, -1.2, 2.3), (2.4, -1.0, 2.9)]), (GOLD, [(-2.4, -1.0, 2.8), (-1.0, -1.5, 1.1), (0.4, -1.5, 2.1), (1.6, -1.3, 0.9), (2.3, -1.0, 0.8)]), (GREEN, [(-1.9, -0.9, 4.6), (-1.7, -1.5, 2.2), (0, -1.6, 0.6), (1.4, -1.4, 1.7), (2.0, -1.0, 4.6)])):
        T(pts, col, 0.085)
    lines((0, -0.5, 5.1), (70, 90, 110), 0.2, 0.6)
    return view((0, 0, 2.8), 59)


def card_41():
    """Sgragamino dell'Esplosione Controllata: tutti al riparo. Il riparo è dietro."""
    bunker("e0dcd0", bags=False)
    yield
    with posed((0, 0.2, 0)):
        c = inventor("verde", "mela", coat="8c9cc0", shirt="ffd84c", right=(0.95, -1.5, 3.55, "aperta"), left=(-0.95, -1.5, 3.55, "aperta"), legs="largo", L_=0.35, mouth="denti", hair_=None, look=(0, -1, -0.6), open_=0.9, pupil=0.25, nose="ff8a2c")
        L([(1.28, -0.2), (1.34, -0.1), (1.2, 0.35), (0.7, 0.75), (0, 0.85)], c.top(0, -0.4), GOLD, coat=0.7)
    C((1.6, 1.0, 0.75), (0, -1.9, 0.37), WOOD)
    for i in range(3):
        T([(-0.7, -2.42, 0.2 + i * 0.2), (0.7, -2.42, 0.2 + i * 0.2)], "8c4a2c", 0.03)
    for x in (-0.45, -0.15, 0.15, 0.45):
        T([(x, -1.9, 0.8), (x, -1.9, 1.5)], RED, 0.16, coat=0.3)
    T([(0.45, -1.9, 1.5), (0.8, -2.0, 1.8), (1.3, -2.0, 1.5)], "e8d0a0", 0.05)
    sparkle((1.4, -2.0, 1.5), 0.55, 7)
    for x in (-2.35, 2.35):
        S((x, 0.6, 0.3), (0.62, 0.45, 0.33), "dcb47c", coat=0)
        S((x * 0.97, 0.6, 0.85), (0.55, 0.42, 0.3), "dcb47c", coat=0)
    return view((0, 0, 2.5), 62)


def card_42():
    """Bronccognac il Brevettato: il cucchiaio da tre metri. La minestra si fredda per strada."""
    brevetti("dce8f8", low="90a8d0", frames=(("ingranaggio", 2.4),))
    yield
    bench((0, -0.9, 0), (0, 0, 0), 1.0, 5.0, 1.3)
    inventor("pesca", "pera", coat="9c66f0", shirt=WHITE, right=(1.5, -1.5, 1.75, "presa"), left=(-1.3, -1.5, 1.7, "aperta"), legs=None, L_=0.8, mouth="gola", hair_="chiazza", hc="4c3a54", look=(0.4, -1, 0.7), baffi=None, nose=RED, tie=GOLD)
    L([(0, 0), (0.4, 0), (0.62, 0.42), (0.55, 0.42), (0, 0.32)], (-1.6, -1.4, 1.3), "3c86f0")
    D(0.52, (-1.6, -1.4, 1.65), ORANGE, 0.04, rot=(0, 0, 0))
    T([(1.5, -1.7, 1.4), (2.3, -1.6, 4.0), (1.7, -1.5, 6.4), (0.2, -1.5, 6.3)], STEEL, 0.1, coat=0.8)
    S((-0.25, -1.5, 6.1), (0.5, 0.42, 0.24), STEEL, (0, -14, 0), 0.8)
    rain([(-0.5, -1.6, 5.2), (-0.2, -1.6, 4.75)], ORANGE, 1.3)
    rosette((0.72, -1.0, 2.0), 0, 0.6, "3c86f0")
    return view((0, 0, 3.4), 58)


def card_43():
    """Trufobrax dell'Esplosione Controllata: gomma da masticare a motore."""
    campo("giorno", tree=False, fence=False)
    yield
    with posed((-0.4, 0, 0)):
        c = inventor("cielo", "zucca", coat="ffc42e", shirt=RED, right=(1.5, -0.5, 1.2, "aperta"), left=(-1.6, -0.5, 1.4, "aperta"), mouth="oh", hair_="codini", hc="ff8a2c", look=(0.4, -1, -0.5), open_=1.0, pupil=0.3, nose=None)
    p = c.front(0, c.mz) + V((-0.4, 0, 0))
    S(p + V((0.75, -1.2, -0.85)), 1.12, "ff86b8", coat=0.8)
    S(p + V((0.35, -2.2, -0.4)), (0.2, 0.08, 0.26), WHITE, (0, 30, 0), glow=1)
    T([(*p, 0.25), (*(p + V((0.3, -0.5, -0.3))), 0.2)], "ff86b8")
    with posed((2.0, 0.2, 0.0)):
        C((0.9, 0.8, 1.2), (0, 0, 0.6), "8c9cc0", b=0.12)
        gear((0, -0.45, 0.7), 10, 0.34, 1.0, 8, RED)
        lever((0, 0, 1.2), (0, 0, 0), 0.7, GOLD, -25)
    bird((-2.0, -1.0, 0.1), (0, 0, 190), 1.0)
    return view((0, 0, 2.9), 60)


def card_44():
    """Zumfolauro del Fumo Nero: la tromba a vapore. Sa una nota sola, ed è scura."""
    palco()
    yield
    bot([((0, 0, 1.7), (1.15, 0.95, 1.1), (0, 0, 0), 4, 3)], "ottone", (0, 2.0, 2.1), "oh", 2, open_=0.3, brows=0.2, look=(0, -1, 0.3), iris=RED)
    for i, (x, h) in enumerate(((-1.6, 2.8), (-0.8, 3.5), (0.0, 4.2), (0.8, 3.5), (1.6, 2.8))):
        T([(x * 0.5, 0.4, 2.0, 0.18), (x * 0.9, 0.4, 2.8, 0.18), (x, 0.4, h, 0.2)], (RED, ORANGE)[i % 2], coat=0.6)
        L([(0.18, 0), (0.24, 0.2), (0.52, 0.55), (0.46, 0.55), (0, 0.2)], (x, 0.4, h), GOLD, coat=0.8)
        smoke([(x * 1.05, 0.3, h + 1.0, 0.36 + 0.06 * (i % 3))], seed=i)
        if i % 2 == 0:
            smoke([(x * 1.2, 0.3, h + 1.9, 0.55)], seed=i + 5)
    for x, z, r in ((-2.2, 1.9, -10), (2.0, 2.0, 12)):
        for q in (0, 0.42):
            S((x + q, -1.0, z), (0.17, 0.1, 0.13), INK)
            T([(x + q + 0.14, -1.0, z), (x + q + 0.14, -1.0, z + 0.65)], INK, 0.035)
        C((0.5, 0.08, 0.14), (x + 0.35, -1.0, z + 0.65), INK, b=0.01)
    for q in (-1, 1):
        limb([(q * 0.5, 0, 0.75), (q * 0.6, -0.2, 0.25)], end="scarpa", tip="3c86f0")
    return view((0, 0, 3.4), 58)


def card_45():
    """Tatonocchio del Bullone in Più: ne fa volare cinque. Gliene erano dati quattro."""
    fiera(colors=("90c8f8", "ffffff"))
    yield
    with posed((0, 0, 1.9)):
        torso((0, 0, 0.1), (0, 4, 0), 0.9, "rosa", 0.85, 0.85)
        head((0.05, 0, 1.75), (0, -7, 0), 0.92, "rosa", "tonda", "gola", 2, look=(0.1, -1, 0.9), iris="58c04c", antenna=False)
        S((0.0, -1.0, 2.5), 0.22, RED, coat=0.8)
        L([(0, 0.9), (0.42, 0), (0, 0)], (-0.25, 0, 3.5), GOLD, (0, -7, 0))
        S((-0.36, 0, 4.4), 0.17, RED)
        limb([(0.8, 0, 1.4), (1.5, -0.6, 1.1), (1.8, -1.0, 1.9)], end="guanto", tip=WHITE)
        limb([(-0.8, 0, 1.4), (-1.5, -0.6, 1.0), (-1.8, -1.0, 1.7)], end="guanto", tip=WHITE)
        for q in (-1, 1):
            limb([(q * 0.35, 0, 0.2), (q * 0.55, -0.4, -0.25), (q * 0.3, -0.2, -0.55)], end=None, r=0.13)
            S((q * 0.32, -0.35, -0.6), (0.26, 0.44, 0.18), RED)
    gear((0, -0.1, 0.62), 8, 0.62, 1.0, 12, GOLD, 0.25, 0.7)
    for i, a in enumerate((165, 130, 90, 50, 15)):
        x, z = math.cos(math.radians(a)) * 2.1, 4.5 + math.sin(math.radians(a)) * 2.2
        bolt((x, -1.0, z), (0, 37 * i, 0), 0.72, (STEEL, RUST, GOLD, STEEL, RUST)[i])
    return view((0, 0, 3.5), 57)


def card_46():
    """Bumbazilla dell'Esplosione Controllata: lo zaino vulcano. Tiene calda la schiena."""
    tetto("notte")
    yield
    L([(0, 0), (1.9, 0), (1.35, 1.6), (0.75, 3.0), (0.55, 3.0), (0, 2.6)], (0, 1.6, 2.1), RUST)
    for x, col in ((-0.4, RED), (0.1, ORANGE), (0.5, "ffe648")):
        T([(x, 0.9, 5.1, 0.12), (x * 1.5, 0.6, 4.7, 0.13), (x * 1.9, 0.35, 4.3 - abs(x), 0.17)], col, glow=1)
    boom((0, 1.8, 6.1), 1.35, 9, (RED, ORANGE, "ffe648"))
    for x, z in ((-1.7, 6.6), (1.5, 6.9), (2.2, 5.7), (-2.3, 5.4)):
        S((x, 0.6, z), 0.24, ORANGE, glow=1)
        T([(x * 0.92, 0.6, z - 0.3, 0.1), (x * 0.75, 0.6, z - 0.9, 0.01)], "ffe648", glow=1)
    inventor("ruggine", "dado", coat="38c8b0", shirt=WHITE, right=(1.45, -1.1, 1.5, "presa"), left=(-1.45, -1.1, 1.5, "presa"), mouth="riso", hair_="palla", hc="4c3a54", look=(0.4, -1, 0.5), open_=0.75, nose="ffc42e", hs=0.95)
    for q in (-1, 1):
        T([(q * 0.52, -0.55, 2.0), (q * 0.62, -0.72, 1.5), (q * 0.6, -0.5, 0.95)], WOOD, 0.1)
    return view((0, 0, 3.4), 58)


def card_47():
    """Rimbatto Senza Istruzioni: la tenda che si monta da sola. Con lui dentro, di traverso."""
    campo("notte", mill=False, fence=False)
    yield
    parts = [((0, 0.3, 1.5), (2.1, 1.2, 1.5), (0, 0, 0), 4, 1.6, 0.5), ((0.9, 0.3, 2.9), (0.5, 0.45, 0.8), (0, 20, 0)), ((-1.3, 0.2, 2.3), (0.4, 0.4, 0.8), (0, -30, 0))]
    bot(parts, "arancio", (0, 1.9, 2.4), "gola", 2, open_=0.6, brows=0.25, look=(0.2, -1, -0.5), iris="58c04c", gape=1.1, pattern=stripes("fff0c8", 0.8, 0.5, 0.55))
    # la testa di chi campeggia spunta dalla cima
    with posed((0.95, -0.1, 3.4), (0, 16, 0), 0.75):
        inventor("lime", "uovo", L_=-0.9, th=0.4, legs=None, coat="3c86f0", right=(1.4, -0.6, 1.4, "aperta"), left=(-1.4, -0.6, 1.2, "aperta"), mouth="urlo", hair_="raggi", hc="8c4a34", look=(-0.3, -1, 0.3), nose=RED, buttons=None)
    for x in (-2.4, 2.4):
        T([(x * 0.7, -0.4, 1.2), (x, -0.8, 0.05)], WHITE, 0.03)
        T([(x, -0.8, 0), (x * 1.02, -0.8, 0.4)], STEEL, 0.07)
    with posed((-1.7, -0.2, 3.1), (0, -28, 0)):
        S((0, 0, 0.1), (0.3, 0.5, 0.22), RED)
        T([(0, 0.1, -0.1), (0, 0.1, -0.5)], "3c86f0", 0.2)
    T([(-1.8, -0.8, 0.1), (0.6, -1.7, 0.1)], STEEL, 0.06)
    return view((0, 0, 3.0), 58)


def card_48():
    """Blazzizilla Quasi Geniale: il vento se lo fa da solo. La barca resta lì."""
    lago("giorno", pier=False)
    yield
    bot([((0, 0, 0.9), (2.2, 1.0, 0.95), (0, 0, 0), 4, 2.6, -0.3)], "rame", (0.1, 1.15, 2.4), "boh", "larghi", drop=0.32, brows=-0.2, look=(-0.4, -1, 0.7), iris="3c86f0")
    T([(-0.7, 0.3, 1.6), (-0.7, 0.3, 6.4)], WOOD, 0.1)
    P([(0, 0), (0, 4.0), (-0.5, 3.6), (-1.35, 2.2), (-1.45, 0.9), (-0.9, 0.1)], (-0.75, 0.2, 2.2), WHITE, thick=0.12)
    P([(-0.05, 1.2), (-0.05, 2.0), (-1.38, 2.0), (-1.4, 1.2)], (-0.75, 0.1, 2.2), RED, thick=0.1)
    # il ventilatore a poppa, che soffia sulla sua vela
    T([(1.5, 0.2, 1.6), (1.5, 0.2, 3.2)], STEEL, 0.1)
    with posed((1.35, 0.0, 3.6), (0, 0, 62)):
        for a in (30, 120, 210, 300):
            S((math.cos(math.radians(a)) * 0.48, -0.1, math.sin(math.radians(a)) * 0.48), (0.42, 0.06, 0.24), "3c86f0", (0, -a, 0))
        ring(0.95, (0, 0, 0), GOLD, 0.07)
        S((0, -0.15, 0), 0.17, RED)
    whoosh([(0.7, -0.3, 3.9), (0.8, -0.4, 3.4), (0.6, -0.2, 4.4)], -0.6)
    limb([(1.7, -0.5, 1.4), (2.3, -0.9, 1.8), (2.2, -1.1, 2.7)], end="guanto", tip=GOLD)
    S((0, -0.9, 0.02), (2.5, 0.7, 0.12), "bce8ff", coat=0)
    duck((-2.2, -1.5, 0), (0, 0, 190), 0.85)
    return view((0.1, 0, 3.0), 57)


def card_49():
    """Ploruffo del Fumo Nero: il trenino fuma. Ha promesso di smettere."""
    pista("alba", cones=False)
    yield
    with posed((0, 0, 0), (0, 0, -22)):
        bot([((0, 0.4, 2.0), (1.3, 1.7, 1.3), (0, 0, 0), 4, 2.6), ((0, 1.6, 2.7), (1.35, 0.9, 1.7), (0, 0, 0), 4, 5)], "blu", (0, 2.35, 2.2), "gola", 2, open_=0.4, brows=-0.25, look=(0.3, -1, 0.1), iris=ORANGE)
        P([(-1.3, 0), (1.3, 0), (0.9, 0.7), (-0.9, 0.7)], (0, -1.6, 0.15), RED, thick=0.5)
        for q in (-1, 1):
            for y in (-0.7, 0.6, 1.9):
                ruota((q * 1.3, y, 0.55), (0, 0, 90), 0.75, 0.6, RED, GOLD)
        L([(0, 0), (0.3, 0), (0.34, 0.8), (0.6, 1.2), (0.45, 1.2), (0, 0.9)], (0, -0.4, 3.2), GOLD, coat=0.8)
        for q in (-0.8, 0.8):
            T([(q, -3.5, 0.03), (q, 5, 0.03)], "8c7c70", 0.07)
    smoke([(-0.2, 0.0, 4.9, 0.5), (0.4, 0.2, 5.7, 0.7), (-0.4, 0.4, 6.6, 0.95), (1.3, 0.5, 6.7, 0.8), (-1.7, 0.6, 7.2, 0.7)])
    S((1.1, -1.8, 1.55), (0.1, 0.1, 0.1), WHITE)
    return view((0, 0, 3.4), 57)


def card_50():
    """Talarello Senza Istruzioni: il letto a scomparsa. È scomparso anche lui."""
    garage("dcd4f4", tires=False)
    yield
    C((3.6, 0.9, 6.0), (0, 1.1, 3.0), WOOD, b=0.08)
    C((3.2, 0.2, 5.6), (0, 0.65, 3.0), "8c4a2c")
    C((2.9, 0.5, 5.2), (0, 0.45, 2.9), WHITE, b=0.18, coat=0)
    set_par.block("cuscino", (0, 0.1, 4.9), (1.15, 0.35, 0.5), flat("bcdcff"), n=3)
    bot([((0, -0.2, 4.2), (1.15, 0.85, 1.0))], "rosa", (0, 4.4, 2.1), "denti", 2, open_=0.95, pupil=0.28, look=(0, -1, -0.5), brows=-0.35)
    S((0, -1.12, 4.1), 0.2, RED, coat=0.8)
    hair(V((0, -0.2, 4.2)), V((1.15, 0.85, 1.0)), "ciuffo", "58c04c")
    set_par.block("coperta", (0, -0.25, 1.75), (1.6, 0.62, 1.35), flat("3c86f0"), n=4)
    C((3.3, 1.4, 0.4), (0, -0.25, 2.95), WHITE, b=0.15, coat=0)
    for i in range(3):
        for j in range(2):
            P(star(5, 0.24, 0.11), (-0.9 + i * 0.9, -0.95, 1.3 + j * 0.8), "ffe45c", thick=0.06)
    for q in (-1, 1):
        for i in range(4):
            S((q * 0.9 + (i - 1.5) * 0.17, -1.0, 3.12), (0.1, 0.14, 0.2), monsters.COLORS["rosa"][0])
        S((q * 0.45, -0.95, 0.32), (0.3, 0.3, 0.42), monsters.COLORS["rosa"][0])
        for i in range(4):
            S((q * 0.45 + (i - 1.5) * 0.16, -1.05, 0.7), 0.1, monsters.COLORS["rosa"][0])
    return view((0, 0, 3.2), 60)


def card_51():
    """Talabrax lo Sperimentale: la valigia con le gambe. Il viaggio lo ha scelto lei."""
    pista("tramonto", cones=False, flags=False)
    yield
    with posed((-0.2, 0, 1.35), (0, 9, 16)):
        bot([((0, 0, 1.3), (1.75, 0.65, 1.2), (0, 0, 0), 4, 5.5)], "rame", (0, 1.6, 2.7), "riso", "larghi", drop=0.36, look=(-0.7, -1, 0.2), brows=0.25, iris="58c04c", pattern=lambda p, n: "7c3c24" if 1.15 < abs(p.x) < 1.4 else None)
        T([(-0.5, 0, 2.45), (-0.4, 0, 2.95), (0.4, 0, 2.95), (0.5, 0, 2.45)], "7c3c24", 0.12)
        S((-0.95, -0.72, 0.6), (0.27, 0.05, 0.27), GOLD)
        S((0.75, -0.72, 0.5), (0.3, 0.05, 0.2), "38c8b0")
        T([(1.6, -0.1, 0.6, 0.12), (2.0, -0.1, 0.5, 0.16), (2.3, -0.1, 0.1, 0.12)], "3c86f0", coat=0)
    limb([(-0.9, 0, 1.6), (-1.7, -0.2, 1.4), (-2.2, -0.2, 0.7)], end="scarpa", tip=RED, r=0.15)
    limb([(0.6, 0, 1.5), (1.0, 0.1, 0.9), (1.9, 0.5, 0.9)], end="scarpa", tip=RED, r=0.15)
    whoosh([(2.9, 1.9, 3.4), (3.0, 2.0, 2.7), (3.0, 2.3, 1.6)])
    with posed((3.0, 2.6, 0), (0, 0, -10), 0.62):
        inventor("cielo", "uovo", coat="58c04c", shirt=WHITE, right=(1.5, -1.0, 3.4, "aperta"), left=(-1.5, -1.0, 3.2, "aperta"), legs="corsa", mouth="urlo", hair_="ciuffo", hc="8c4a34", look=(-0.8, -1, 0))
    smoke([(2.5, 0.5, 0.25, 0.25)], "d8d0c8")
    return view((0.1, 0, 2.7), 58)


def card_52():
    """Bronzzizilla del Primo Collaudo: la colazione a catapulta. L'uovo è arrivato."""
    officina("fff0b8", window=True, tools=False)
    yield
    bench((0, -0.9, 0), (0, 0, 0), 1.0, 5.2, 1.3, "e09050")
    c = inventor("lime", "zucca", coat="ff7eac", shirt=WHITE, legs=None, L_=0.8, right=(1.35, -1.4, 1.7, "presa"), left=None, mouth="boh", hair_="ricci", hc="8c4ad0", look=(0.6, -1, -0.2), eyes=2, nose=None, open_=0.7)
    p = c.front(-0.42, c.ez)
    S((-0.5, p.y - 0.42, c.ez + 0.05), (0.75, 0.12, 0.68), WHITE, coat=0.3)
    S((-0.45, p.y - 0.56, c.ez + 0.05), (0.33, 0.16, 0.33), GOLD, coat=0.8)
    T([(-0.7, p.y - 0.4, c.ez - 0.4, 0.2), (-0.75, p.y - 0.2, c.ez - 0.95, 0.13)], WHITE, coat=0.3)
    T([(1.35, -1.75, 1.3), (1.35, -1.75, 2.5)], STEEL, 0.06, coat=0.7)
    C((1.3, 0.9, 0.2), (-1.7, -1.1, 1.4), WOOD)
    T([(-1.7, -1.1, 1.5), (-2.15, -1.1, 3.3)], WOOD, 0.1)
    L([(0, 0), (0.3, 0.04), (0.45, 0.25), (0.38, 0.25), (0, 0.12)], (-2.2, -1.1, 3.35), RED, (0, -70, 0))
    spring((-1.35, -1.1, 1.5), (-1.8, -1.1, 2.1), 0.13, 4, STEEL, 0.04)
    lines((-2.2, -1.1, 3.5), (40, 80, 120), 0.45, 0.8)
    C((0.7, 0.6, 0.12), (0.3, -1.5, 1.42), "d89050", b=0.05)
    return view((0, 0, 3.0), 61)


def card_53():
    """Zumzzizilla il Brevettato: lo specchio in ritardo. Riflette ieri."""
    brevetti("f8dce4", low="d898b0", frames=(("lampada", 2.5),))
    yield
    with posed((-1.0, 0.7, 0), (0, 0, 8)):
        bot([((0, 0.2, 3.1), (1.55, 0.3, 2.6), (0, 0, 0), 4, 2.6)], "ottone", (0, 5.0, 1.5), None, 2, open_=0.4, eye=0.85, look=(0.6, -1, -0.4))
        S((0, -0.08, 2.7), (1.15, 0.12, 1.75), "c0ecfc", coat=0.7)
        for q in (-1, 1):
            T([(q * 0.8, 0.2, 0.9), (q * 1.1, 0.0, 0.0)], GOLD, 0.13)
        # il riflesso è ancora in pigiama
        with posed((0, -0.15, 0.85), (0, 0, 0), (0.95, 0.16, 0.95)):
            inventor("acqua", "uovo", L_=0.0, legs=None, coat="8cb8f8", shirt="8cb8f8", right=None, left=None, mouth="oh", hair_="ciuffo", hc=RED, open_="dorme", nose=GOLD)
        zeds((0.45, -0.4, 4.0), 0.6)
    with posed((1.35, -0.6, 0), (0, 0, -30), 0.82):
        inventor("acqua", "uovo", coat=WHITE, shirt=RED, right=(1.3, -1.2, 1.4, "aperta"), left=(-1.5, -0.9, 3.0, "punta"), mouth="denti", hair_="raggi", hc=RED, look=(-0.5, -1, 0), nose=GOLD)
    return view((0, 0, 3.0), 59)


def card_54():
    """Sgrazzinocchio del Primo Collaudo: una ruota basta. Per cadere, sì."""
    pista(flags=False)
    yield
    ruota((-0.3, 0, 1.5), (0, 0, 24), 1.0, 1.4, BLACK, RED, 10, 0.3)
    with posed((-0.2, 0, 2.6), (0, 26, 0)):
        T([(0, 0, -1.0), (0, 0, 0.6)], STEEL, 0.1)
        S((0, 0, 0.65), (0.6, 0.45, 0.16), RED)
        inventor("rosa", "fagiolo", coat="58c04c", shirt="fff04c", pants="8c4ad0", right=(1.75, -0.7, 2.2, "aperta"), left=(-1.75, -0.7, 2.5, "aperta"), legs=((-0.7, -0.7, -0.5), (0.7, -0.7, 0.0)), mouth="urlo", hair_=None, look=(0.6, -1, -0.5), open_=1.0, pupil=0.25, nose=RED)
        L([(0.88, 0.1), (0.92, 0.2), (0.75, 0.7), (0, 0.98)], (0, -0.1, 4.05), ORANGE)
    fall([(-1.6, 3.4, 4.6), (-1.1, 4.4, 5.6)])
    whoosh([(-2.6, -1.8, 0.5), (-2.7, -1.9, 1.1)])
    lines((1.9, -0.8, 0.2), (30, 60, 90), 0.4, 0.8)
    C((1.1, 0.7, 0.5), (1.9, -0.8, 0.15), "b0a8c0", b=0.2, coat=0)
    return view((0.3, 0, 3.7), 55)


def card_55():
    """Burutto dell'Esplosione Controllata: la macchina per cuscini. Ora c'è il set completo: aria."""
    garage("d4ecf8", "fff4d8")
    yield
    bot([((0, 0, 2.0), (1.75, 1.1, 1.5), (0, 0, 0), 4, 3.2, 0)], "malva", (0, 2.4, 2.6), "gola", 2, open_=1.0, pupil=0.25, look=(0.1, -1, 0.8), pattern=stripes("fff0f8", 0.9, 0.0, 0.5))
    P([(-1.3, 0), (-0.8, 0.45), (-0.5, 0.1), (0, 0.6), (0.4, 0.1), (0.8, 0.5), (1.3, 0)], (0, -0.2, 3.3), "fff0f8", thick=0.3)
    rng = random.Random(12)
    rows = []
    for i in range(34):
        a, q = rng.uniform(0.1, math.pi - 0.1), rng.uniform(1.0, 3.6)
        rows.append((V((math.cos(a) * q * 0.85, rng.uniform(-1.3, 0.4), 3.6 + math.sin(a) * q)), V((rng.uniform(-1, 1), 0, rng.uniform(-1, 1))), V((0, -1, 0)), 1.0, 0.13, lambda t: k.rgb("ffffff") if t > 0.3 else k.rgb("9cc4f4")))
    k.feathers("piume", rows, k.skin("piume"))
    for x in (-2.0, 2.0):
        k.feathers("piume", [(V((x + q * 0.3, -1.4, 0.05 + 0.1 * abs(q))), V((q, 0, 0.3)), V((0, -1, 0.3)), 0.95, 0.13, lambda t: k.rgb("ffffff") if t > 0.3 else k.rgb("9cc4f4")) for q in (-1.2, -0.4, 0.5, 1.1)], k.skin("piume"))
    for q in (-1, 1):
        limb([(q * 1.6, 0, 1.9), (q * 2.2, -0.6, 1.5), (q * 2.2, -1.0, 2.4)], end="guanto")
        limb([(q * 0.7, 0, 0.7), (q * 0.8, -0.2, 0.25)], end="scarpa", tip="3c86f0")
    return view((0, 0, 3.4), 58)


def card_56():
    """Truzzirello il Prototipo: il razzo di cartone. Il fuoco l'ha disegnato lui, per sicurezza."""
    campo("alba", mill=False, tree=False)
    yield
    with posed((0, 0, 1.25), (0, -7, 0)):
        L([(0.55, 0), (0.85, 0), (0.6, 0.5), (0, 0.5)], (0, 0, 0.15), "b8743c", coat=0)
        S((0, -0.8, 1.35), (0.42, 0.1, 0.42), "3c86f0")
        bot([((0, 0, 2.2), (1.15, 0.8, 1.65), (0, 0, 0), 4, 6)], "cartone", (0, 3.1, 2.1), "riso", 2, tubes=[[(0, 0, 3.7, 0.82), (0, 0, 4.4, 0.5), (0, 0, 5.2, 0.05)]], look=(0.2, -1, 0.9), open_=0.85, iris="3c86f0", pattern=lambda p, n: "f0d8a0" if abs(p.z - 3.95) < 0.16 or abs(p.z - 1.2) < 0.13 else None)
        for q in (-1, 1):
            P([(0, 0), (q * 1.0, -0.9), (q * 1.0, -1.5), (0, -0.7)], (q * 1.05, 0, 1.9), RED, thick=0.14, coat=0)
            C((0.55, 0.06, 0.22), (q * 1.05, -0.75, 1.5), "f4e8c0", q * 40, b=0.01)
        for i, (c, r) in enumerate(((RED, 1.0), (ORANGE, 0.7), ("ffe648", 0.4))):
            P([(-0.8 * r, 0), (0.8 * r, 0), (0.65 * r, -0.8 * r), (0.3 * r, -0.5 * r), (0, -1.35 * r), (-0.3 * r, -0.5 * r), (-0.65 * r, -0.8 * r)], (0, -0.1 - i * 0.08, 0.25), c, thick=0.05, coat=0)
    T([(0, 0.4, 0), (0, 0.4, 1.6)], WOOD, 0.1)
    for i, c in enumerate((RED, ORANGE, "3c86f0")):
        with posed((1.5 + i * 0.4, -1.4, 0.1 + 0.05 * i), (0, 90, 20 * i)):
            T([(0, 0, -0.5), (0, 0, 0.4)], c, 0.1, coat=0)
            T([(0, 0, 0.4, 0.1), (0, 0, 0.65, 0.01)], c, coat=0)
    mouse((-1.9, -1.2, 0), (0, 0, -15), 1.0)
    return view((0, 0, 3.3), 58)


def card_57():
    """Buruzilla il Brevettato: brevettato davanti, dietro e sotto le scarpe."""
    brevetti("e8f0d0", low="b0c080", frames=(("razzo", -2.5), ("ruota", 2.5)))
    yield
    s = bot([((0, 0, 2.5), (1.6, 1.0, 1.9), (0, 0, 0), 4, 4)], "panna", (0, 3.5, 2.6), "boh", 2, brows=-0.25, look=(-0.6, -1, -0.5), iris="ff8a2c")
    for x, z, r, col, a in ((-0.95, 1.5, 0.42, RED, -15), (0.2, 1.2, 0.36, "3c86f0", 10), (1.05, 1.75, 0.4, RED, 20), (1.1, 3.95, 0.3, GREEN, -10), (-1.15, 2.4, 0.3, "8c4ad0", 5), (-0.7, 4.05, 0.26, RED, 0)):
        p = s.front(x, z, 0.05)
        ring(r, p, col, 0.05)
        P(star(5, r * 0.62, r * 0.27), p, col, a, 0.05)
    for q in (-1, 1):
        limb([(q * 0.6, 0, 0.9), (q * 0.7, -0.2, 0.25)], end="scarpa", tip=BLACK)
    limb([(-1.5, 0, 2.4), (-2.2, -0.5, 2.0), (-2.2, -0.9, 3.0)], end="guanto", tip=RED)
    limb([(1.5, 0, 2.4), (2.2, -0.5, 2.4), (1.9, -1.0, 3.4)], end="pugno", tip=RED)
    set_olt.stamp((1.35, -1.4, 4.35), (0, 18, 0), 0.75, "3c86f0", "7c4a34", RED)
    lines((1.3, -1.4, 4.2), (160, 200, 240), 0.55, 0.85, RED)
    return view((0, 0, 3.0), 61)


def card_58():
    """Patmino del Fumo Nero: la lumaca turbo. Arriva tardi, ma si vede da lontano."""
    pista("giorno")
    yield
    tubes = [[(2.0, 0, 0.35, 0.2), (0.8, 0, 0.45, 0.45), (-0.9, 0, 0.5, 0.52), (-1.7, -0.1, 1.0, 0.55), (-1.75, -0.2, 2.1, 0.62)]]
    bot([((-1.75, -0.2, 2.5), (0.85, 0.75, 0.8))], "lime", (-1.75, 2.35, 1.7), "riso", ((-2.15, -0.5, 3.7, 0.36, 0.5), (-1.35, -0.5, 3.8, 0.4, 0.5)), tubes=[*tubes, [(-2.0, -0.2, 2.9, 0.16), (-2.15, -0.3, 3.5, 0.14)], [(-1.5, -0.2, 2.9, 0.16), (-1.35, -0.3, 3.6, 0.14)]], look=(-0.2, -1, 0), drop=0.12, iris="ff8a2c")
    L([(0, -0.6), (1.1, -0.6), (1.35, -0.3), (1.35, 0.3), (1.1, 0.6), (0, 0.6)], (0.6, 0.1, 1.9), RUST, (90, 0, 0), coat=0.6)
    T([(0.6 + math.cos(a * 0.5) * (1.1 - a * 0.045), -0.62, 1.9 + math.sin(a * 0.5) * (1.1 - a * 0.045)) for a in range(22)], GOLD, 0.08, 2)
    for x, h in ((0.2, 3.3), (0.9, 3.4), (1.55, 3.0)):
        L([(0, 0), (0.2, 0), (0.2, 0.6), (0.32, 0.8), (0, 0.8)], (x, 0.1, h - 0.2), "8c9cc0", (0, 14, 0))
        trail((x + 0.3, 0.2, h + 0.9), (x + 1.0, 0.4, h + 2.8), 0.26, 0.5, 4, seed=int(x * 7))
    set_par.flame((2.0, 0, 1.6), (0, 90, 0), 0.5)
    for i in range(3):
        S((2.4 - i * 0.2, -1.2 + i * 0.05, 0.03), (0.5, 0.2, 0.03), "c8f4d8")
    return view((0.0, 0, 2.9), 58)


def card_59():
    """Blazzipone del Bullone in Più: l'ha messo sotto a tutto. Regge. Regge? Regge."""
    officina("f0e0fc", "c8b0a0", window=False, side=-1)
    yield
    bolt((0, -0.2, 1.1), (0, 0, 0), 1.0, GOLD, 1.1)
    with posed((0, 0, 1.5), (0, 6, 0)):
        gear((0, 0, 0.35), (90, 0, 0), 1.0, 1.35, 12, "38c8b0", 0)
        ruota((0.1, 0, 1.05), (90, 0, 0), 1.0, 0.75, BLACK, RED)
        C((1.8, 1.2, 0.55), (-0.1, 0, 1.6), RUST, 4)
        crate((0.05, 0, 1.9), (0, -5, 0), 0.8)
        head((0.1, 0, 2.9), (0, -10, 0), 0.95, "verde", "cubo", "denti", 2, open_=1.0, pupil=0.22, look=(0.1, -1, -0.8), brows=-0.35)
        limb([(0.9, 0, 2.4), (1.7, -0.4, 2.6), (2.3, -0.7, 2.9)], end="guanto")
        limb([(-0.8, 0, 2.4), (-1.6, -0.4, 2.8), (-2.2, -0.7, 2.6)], end="guanto")
    for x, a in ((-2.0, 1), (2.1, -1)):
        ring(0.6, (x, -0.6, 2.4), "7c90b8", 0.04, a0=60 if a < 0 else 70, a1=-60 if a < 0 else 290, glow=1)
    return view((0.1, 0, 3.4), 57)


def card_60():
    """Patlatto il Prototipo: un robot di scatolette. Riciclato, e un po' ai fagioli."""
    ripostiglio("d8f0e0", 5)
    yield
    can = [(0, 0), (0.5, 0), (0.5, 0.06), (0.46, 0.1), (0.46, 0.8), (0.5, 0.84), (0.5, 0.9), (0, 0.9)]
    for q in (-1, 1):
        for i, c in enumerate((RED, "58c04c")):
            L(can, (q * 0.52, 0, 0.35 + i * 0.85), c, (0, q * 4, 0), coat=0.6)
        S((q * 0.55, -0.2, 0.2), (0.45, 0.6, 0.2), STEEL)
    L([(0, 0), (1.15, 0), (1.15, 0.1), (1.08, 0.15), (1.08, 1.5), (1.15, 1.55), (1.15, 1.65), (0, 1.65)], (0, 0, 2.0), "ffc42e", coat=0.6)
    L([(0, 0), (1.12, 0), (1.12, 0.75), (0, 0.75)], (0, 0, 2.45), WHITE)
    for i in range(3):
        S((-0.45 + i * 0.45, -1.1, 2.82), (0.2, 0.08, 0.15), RUST, (0, 30, 0))
    head((0, 0, 3.7), (0, 5, 0), 0.88, "ferro", "secchio", "riso", 2, 1.0, antenna=False, ears=False, look=(-0.4, -1, 0.1), iris="58c04c", pattern=lambda p, n: "dce4f4" if p.z > 1.6 or p.z < 0.2 else None)
    L([(0, 0), (0.92, 0), (0.92, 0.08), (0, 0.08)], (0.55, 0.3, 5.75), STEEL, (0, 38, 0), coat=0.8)
    for q, pts in ((1, ((1.3, 3.3, 70), (1.95, 3.6, 25))), (-1, ((-1.35, 3.2, -120), (-1.75, 2.5, -165)))):
        for i, (x, z, a) in enumerate(pts):
            with posed((x, -0.1 - i * 0.3, z), (0, a, 0), 0.72):
                L(can, (0, 0, -0.45), (RED, "3c86f0")[i], coat=0.6)
    limb([(2.05, -0.5, 3.7), (2.2, -0.7, 4.2)], end="guanto", joints=False)
    limb([(-1.8, -0.5, 2.3), (-1.95, -0.7, 1.9)], end="guanto", joints=False)
    return view((0, 0, 3.1), 59)


def card_61():
    """Blanelauro Senza Istruzioni: lo stivale che si allaccia da solo. A se stesso."""
    garage("fce0d0", "e8f0f8", tires=False)
    yield
    bot([((0, 0.1, 2.9), (1.25, 0.95, 1.9), (0, 0, 0), 4, 4.5), ((0, -0.7, 0.95), (1.35, 1.7, 0.85), (0, 0, 0), 4, 2.6)], "rame", (0, 3.75, 2.2), "muso", 2, drop=0.4, brows=0.25, look=(0.3, -1, -0.8), iris="58c04c", pattern=lambda p, n: "fff0c8" if p.z > 4.35 else None)
    C((2.9, 3.6, 0.3), (0, -0.7, 0.15), BLACK, b=0.12)
    lace = "ffe45c"
    for z in (1.75, 2.25):
        for q in (-1, 1):
            T([(q * 0.75, -1.5, z - 0.2), (0, -1.75, z), (-q * 0.75, -1.4, z + 0.25)], lace, 0.09)
    T([(1.2, -0.6, 2.6), (2.3, -0.8, 3.5), (1.2, -1.0, 5.0), (-1.0, -1.0, 5.3), (-2.3, -0.8, 3.8), (-1.5, -1.2, 2.2), (0.3, -2.0, 1.4), (1.8, -1.8, 1.0), (2.3, -1.5, 1.9)], lace, 0.1)
    for q in (-1, 1):
        P([(0, 0), (q * 0.75, 0.5), (q * 0.85, -0.25)], (0, -2.45, 1.55), lace, thick=0.16)
    S((0, -2.5, 1.55), 0.19, lace)
    T([(2.3, -1.5, 1.9, 0.12), (2.35, -1.5, 2.3, 0.12)], RED)
    return view((0, 0, 3.0), 59)


def card_62():
    """Trudorso del Primo Collaudo: la slitta a razzo. I freni sono nella prossima versione."""
    pista("giorno", cones=False, flags=False)
    C((9, 0.7, 6.4), (0, 2.6, 3.2), "f0b090")
    for j in range(9):
        for i in range(8):
            C((1.12, 0.1, 0.6), (-4.2 + i * 1.2 + 0.6 * (j % 2), 2.22, 0.36 + j * 0.7), "e09c80", b=0.04)
    yield
    P(star(12, 2.6, 1.95, 7), (0, 1.9, 3.1), "8c4a44", thick=0.05)
    P(star(12, 2.3, 1.75, 7), (0, 1.8, 3.1), "a8e0ff", thick=0.05, glow=1)
    with posed((0, -0.2, 0.4), (-8, 4, 0)):
        bot([((0, 0, 2.0), (1.35, 1.6, 1.3)), ((0, -1.1, 1.8), (0.9, 0.8, 0.85))], "blu", (0, 2.75, 2.6), "boh", "storti", drop=0.45, look=(0.7, -1, 0.7), tilt=-10, open_=0.75, pattern=lambda p, n: WHITE if abs(p.x) < 0.24 and p.z > 1.9 else None, iris=RED)
        for q in (-1, 1):
            P([(0, 0), (q * 0.9, 0.6), (q * 1.0, 0.1), (q * 0.5, -0.4)], (q * 1.2, 0.3, 2.4), RED, thick=0.15)
            T([(q * 0.9, -2.0, 0.55), (q * 0.9, -1.6, 0.12), (q * 0.9, 1.4, 0.12)], STEEL, 0.12)
    for x, z, a in ((-0.7, 4.1, 20), (0.5, 4.25, -14)):
        C((0.9, 0.55, 0.42), (x, -0.4, z), "f08c60", a)
    for x, z, a in ((-2.2, 0.25, 12), (2.1, 0.2, -20), (1.5, -0.0, 8), (-1.7, 5.6, 40), (2.2, 5.2, -35)):
        C((0.85, 0.5, 0.4), (x, -1.1, z + 0.1), "f08c60", a)
    for i in range(4):
        P(star(5, 0.25, 0.11), (-1.4 + i * 0.95, -0.9, 5.0 + 0.3 * math.sin(i * 2)), "ffd428", glow=1)
    return view((0, 0, 3.0), 59)


def card_63():
    """Zumlatto dell'Esplosione Controllata: imbianca tutto. Tutto."""
    lab("fcfcf8", board=False, flasks=False)
    yield
    rng = random.Random(3)
    cols = (RED, GOLD, "3c86f0", GREEN, "9c66f0", PINK)
    for i, (x, z, r) in enumerate(((-2.1, 5.9, 1.1), (0.2, 6.8, 1.0), (2.1, 5.6, 1.15), (-2.5, 3.2, 0.8), (2.6, 3.0, 0.8), (-0.3, 5.3, 0.7))):
        pts = []
        for a in range(28):
            q = r * (0.72 + (0.42 if a % 4 == 0 else 0.0) + rng.uniform(-0.06, 0.06))
            pts.append((math.cos(a * math.tau / 28) * q, math.sin(a * math.tau / 28) * q))
        P(pts, (x, 1.5, z), cols[i], thick=0.06)
        T([(x + 0.2, 1.4, z - r * 0.6, 0.13), (x + 0.2, 1.4, z - r * 1.3, 0.15)], cols[i])
    bot([((0, 0, 1.8), (1.3, 1.1, 1.35), (0, 0, 0), 4, 4, -0.15)], "ferro", (0, 2.1, 2.4), "gola", 2, open_=1.0, pupil=0.25, look=(0.2, -1, 0.9), pattern=lambda p, n: cols[int(p.x * 2.2 + 9) % 6] if p.z > 2.75 + 0.28 * math.sin(p.x * 7) else None)
    for i, (a, b) in enumerate(((-1.1, 5.2), (-0.35, 5.8), (0.4, 5.7), (1.15, 5.1))):
        T([(a * 0.6, -0.2, 3.0, 0.24), (a * 0.9, -0.4, 4.0, 0.2), (a * 1.35, -0.5, b, 0.27)], cols[i], coat=0.7)
    for q in (-1, 1):
        limb([(q * 1.2, 0, 1.8), (q * 1.9, -0.6, 1.4), (q * 2.1, -1.0, 2.2)], end="guanto", tip=cols[q + 1])
        limb([(q * 0.5, 0, 0.6), (q * 0.6, -0.2, 0.25)], end="scarpa", tip=cols[q + 3])
    with posed((-1.9, -1.4, 0), (0, 0, 20), 0.8):
        mouse(color=PINK)
    return view((0, 0, 3.3), 59)


def card_64():
    """Grupone del Primo Collaudo: le scarpe antigravità. Il soffitto tiene, la merenda no."""
    officina("d4ecf4", "c8b8a8", tools=False)
    with no_shadow():
        C((60, 12, 0.5), (0, 0, 7.75), "f0dcb8", b=0.01)
    yield
    with posed((0, 0, 7.45), (0, 180, 0)):
        inventor("verde", "pera", coat="9c66f0", shirt="fff04c", pants=RED, shoes=GOLD, right=(1.6, -0.9, 3.4, "aperta"), left=(-1.6, -0.9, 3.3, "aperta"), mouth="oh", hair_="raggi", hc="ff8a2c", look=(0.3, -1, 0.8), open_=1.0, pupil=0.3, nose=RED)
    cup((-1.6, -0.9, 1.7), (0, 150, 0), 1.0, "3c86f0")
    T([(-1.8, -0.9, 1.6, 0.2), (-1.7, -0.9, 0.9, 0.16), (-1.8, -0.9, 0.4, 0.05)], "9c5a2c", coat=0.6)
    for x, z in ((1.5, 1.6), (0.9, 0.9), (1.9, 0.6)):
        S((x, -0.9, z), (0.3, 0.12, 0.3), "e8b860", (0, 30 * x, 0), coat=0)
        for a in (0, 2, 4):
            S((x + math.cos(a) * 0.13, -1.03, z + math.sin(a) * 0.13), 0.045, "6c3c24")
    for q in (-1, 1):
        lines((q * 0.36, -0.4, 7.2), (-90 + q * 70, -90 + q * 100), 0.45, 0.8, RED)
    fall([(-1.2, 2.5, 3.3), (1.4, 2.4, 3.2)])
    return view((0, 0, 3.8), 57)


def card_65():
    """Mortoldo della Scintilla: tra la spina e la presa è scoccata. È saltata la luce."""
    foglio(None, color="4c70c8", marks=False)
    yield
    with posed((-1.45, 0, 0.9), (0, 14, 0)):
        bot([((0, 0, 1.6), (0.95, 0.75, 1.3), (0, 0, 0), 4, 3.4)], "rosso", (0, 1.95, 1.75), "riso", 2, open_=0.6, look=(1.0, -1, 0.1), iris="58c04c")
        for x in (0.75, 1.15):
            T([(0.7, -0.2, 2.25 - (x - 0.75) * 0.9), (1.35, -0.3, 2.25 - (x - 0.75) * 0.9)], GOLD, 0.1, coat=0.8)
        T([(-0.6, 0.1, 0.5), (-1.0, 0.1, -0.2), (-0.2, -0.3, -0.7), (-1.2, -0.3, -0.75)], RED, 0.11)
        for q in (-1, 1):
            limb([(q * 0.35, 0, 0.5), (q * 0.4, -0.1, -0.55)], end="scarpa", tip=BLACK, r=0.09, size=0.85)
    with posed((1.6, 0, 0.7), (0, -8, 0)):
        bot([((0, 0, 1.9), (1.05, 0.6, 1.25), (0, 0, 0), 4, 6)], "panna", (0, 2.35, 1.9), "riso", 2, open_=0.6, look=(-1.0, -1, 0.1), iris="ff8a2c", brows=None)
        for x in (-0.2, 0.2):
            S((x - 0.15, -0.6, 1.0), (0.09, 0.08, 0.14), INK)
        for q in (-1, 1):
            limb([(q * 0.4, 0, 0.7), (q * 0.45, -0.1, -0.3)], end="scarpa", tip="ff7eac", r=0.09, size=0.85)
            S((q * 0.75, -0.62, 1.75), (0.18, 0.06, 0.12), PINK)
    set_par.heart((0.05, -0.8, 5.5), 1.5, "ff4a7a")
    sparkle((0.05, -0.5, 5.5), 1.75, 9, turn=10)
    zap((0.1, -0.9, 3.1), 20, 0.55)
    return view((0, 0, 3.4), 58)


def card_66():
    """Morccoldo del Bullone in Più: l'ha cercato tutto il giorno. Poi si è seduto."""
    garage("d8f4d4", "fff4e0")
    yield
    stool((0.1, 0.1, 0), (0, 0, 0), 1.0, 1.3, RED)
    with posed((0.1, 0, 1.75), (180, 0, 0)):
        bolt(color=GOLD, length=0.75)
    with posed((0, 0, 2.55), (0, -9, 0)):
        inventor("cielo", "dado", coat=RED, shirt=WHITE, right=(1.0, -0.2, 0.55, "aperta"), left=(-1.0, -0.2, 0.55, "aperta"), legs="salto", mouth="urlo", hair_="scossa", hc="fff04c", look=(0, -1, 0.7), open_=1.0, pupil=0.2, nose="ff8a2c")
    lines((0.1, -0.4, 2.35), (20, 50, 130, 160), 0.6, 1.15, RED, 0.07)
    drops_ = [(-1.9, -0.8, 5.6), (1.8, -0.8, 5.8), (-2.2, -0.8, 4.8)]
    rain(drops_, size=1.2)
    cat((-2.1, -0.8, 0), (0, 0, -16), 0.95, "f0f0f8")
    return view((0, 0, 3.6), 56)


def card_67():
    """Taforello del Bullone in Più: l'orologio a cucù. Il cucù non c'era, c'era altro."""
    brevetti("d8e4f8", low="a8b8dc", frames=())
    yield
    bot([((0, 0.2, 3.5), (1.5, 0.75, 1.6), (0, 0, 0), 4, 7)], "ruggine", (0, 3.4, 2.5), "oh", "larghi", drop=0.46, look=(0, -1, 0.9), iris="58c04c")
    P([(-2.2, 4.7), (0, 6.6), (2.2, 4.7), (1.9, 4.5), (0, 6.05), (-1.9, 4.5)], (0, -0.1, 0), "58c04c", thick=1.7)
    P([(-1.6, 4.9), (0, 6.2), (1.6, 4.9)], (0, -0.45, 0), GOLD, thick=0.15)
    D(0.42, (0, -0.55, 5.35), INK, 0.05)
    spring((0, -0.7, 5.35), (0.9, -1.8, 5.9), 0.2, 6, STEEL, 0.05)
    bolt((1.05, -1.95, 6.1), (30, 60, 0), 0.75, GOLD)
    for q in (-1, 1):
        S((q * 2.0, -0.4, 4.4), (0.2, 0.2, 0.3), "58c04c")
        T([(q * 0.7, -0.2, 2.0), (q * 0.7, -0.2, 1.1 - 0.4 * q)], INK, 0.03)
        S((q * 0.7, -0.2, 0.85 - 0.4 * q), (0.24, 0.24, 0.45), "8c5a34", coat=0)
    T([(0, 0, 2.0), (0.25, 0, 0.9)], GOLD, 0.05)
    D(0.35, (0.28, 0, 0.75), GOLD, 0.12, 0.8)
    T([(-0.35, -0.62, 3.75), (0.0, -0.66, 3.5), (0.12, -0.62, 4.0)], INK, 0.05, 1)
    lines((1.2, -1.9, 6.3), (30, 80, 130), 0.7, 1.05)
    return view((0, 0, 3.6), 58)


def card_68():
    """Cicgaldo Senza Istruzioni: la pesca a sorpresa. Ha pescato la sua testa."""
    fiera("tramonto", colors=("88d8c0", "ffffff"))
    yield
    torso((-0.35, 0.3, 0.9), (0, 0, 0), 1.15, "viola", 1.0, 1.0)
    for q in (-1, 1):
        limb([(-0.35 + q * 0.5, 0.3, 1.0), (-0.35 + q * 0.55, 0.1, 0.28)], end="scarpa", tip=RED, r=0.15)
    S((-0.35, 0.3, 3.2), (0.42, 0.42, 0.14), BLACK)
    T([(0.7, 0.3, 2.6), (2.2, 0.2, 3.6), (2.0, 0.1, 6.4), (0.3, 0.0, 7.0)], GOLD, 0.17, coat=0.5)
    for p in ((2.15, 0.2, 3.5), (2.05, 0.1, 6.3)):
        S(p, 0.27, RED)
    T([(0.0, 0, 7.0), (0.0, 0, 6.2)], INK, 0.05)
    head((0.0, -0.1, 3.85), (0, 8, 0), 0.98, "viola", "cubo", "muso", 2, antenna=False, look=(0, -1, -0.9), open_=0.9, iris="ffc42e")
    S((0.1, 0, 6.15), (0.4, 0.35, 0.22), STEEL, coat=0.7)
    for q in (-1, 1):
        T([(0.1, -0.2, 6.15), (0.1 + q * 1.2, -0.5, 5.9), (0.08 + q * 1.28, -0.7, 5.0), (0.05 + q * 0.95, -0.95, 4.65)], STEEL, 0.11, coat=0.7)
    limb([(-1.4, 0.2, 2.5), (-2.1, -0.4, 2.2), (-2.1, -0.8, 3.2)], end="guanto", tip=RED)
    for x, c in ((1.6, "duck"), (2.3, "x")):
        duck((x, -1.1, 0), (0, 0, 10 * x), 0.75)
    return view((0, 0, 3.6), 56)


def card_69():
    """Grulazilla il Brevettato: il cappello che saluta da solo. Lui non conosce nessuno."""
    brevetti("fce8c8", low="c8a080", frames=(("ombrello", 2.5),))
    yield
    inventor("rosa", "mela", coat="4c5a8c", shirt=WHITE, right=(1.3, -1.1, 1.2, "aperta"), left=(-1.3, -1.1, 1.2, "aperta"), mouth="muso", hair_="lati", hc="8c5434", look=(0, -1, 1.0), open_=0.85, nose=RED, tie=RED, baffi="8c5434", hs=0.92)
    with posed((0.25, 0, 5.0), (0, 14, 0)):
        bot([((0, 0, 1.1), (1.05, 0.95, 1.1), (0, 0, 0), 4, 5, -0.1)], "carbone", (0, 1.45, 1.9), "riso", 2, brows=-0.2, open_=0.6, iris="ffc42e", pattern=lambda p, n: RED if p.z < 0.45 else None)
        L([(0, -0.08), (1.75, -0.08), (1.85, 0.1), (1.0, 0.12), (0, 0.12)], (0, 0, 0), monsters.COLORS["carbone"][0], coat=0.4)
        limb([(1.0, -0.2, 1.0), (1.7, -0.6, 0.9), (2.0, -0.8, 1.7)], end="guanto", tip=WHITE)
        limb([(-1.0, -0.2, 1.0), (-1.7, -0.6, 1.2), (-2.1, -0.8, 0.5)], end="guanto", tip=WHITE)
    lines((0.1, -0.4, 4.6), (-10, 190), 1.0, 1.5)
    return view((0, 0, 3.7), 55)


def card_70():
    """Gnofotto del Primo Collaudo: la mongolfiera di mutande. Ci ha messo le migliori."""
    cielo("alba")
    yield
    parts = [((0, 0, 5.3), (1.95, 1.4, 1.35), (0, 0, 0), 4, 2.4), ((-1.05, 0, 4.2), (0.92, 0.95, 0.8), (0, 16, 0), 4, 2.6), ((1.05, 0, 4.2), (0.92, 0.95, 0.8), (0, -16, 0), 4, 2.6)]
    bot(parts, "panna", (0, 5.55, 2.6), "oh", 2, drop=0.42, open_=1.0, pupil=0.28, look=(-0.2, -1, -0.7), iris="3c86f0", pattern=lambda p, n: RED if p.z > 6.25 else None)
    for x, z in ((-1.4, 5.0), (1.45, 5.0), (-1.1, 4.15), (1.1, 4.15), (0.0, 6.15)):
        with posed((x, -1.25 if abs(x) > 0.2 else -1.02, z), (0, 12 * x, 0), 0.32):
            set_par.heart((0, 0, 0), 1.0, "ff4a7a")
    for q in (-1, 1):
        T([(q * 1.5, -0.2, 3.6), (q * 0.75, -0.2, 1.9)], WOOD, 0.04)
        T([(q * 0.5, -0.4, 3.7), (q * 0.5, -0.4, 1.9)], WOOD, 0.04)
    L([(0, 0), (0.8, 0), (0.95, 1.0), (1.02, 1.05), (0.85, 1.1), (0, 0.8)], (0, 0, 0.75), "d89c50", coat=0)
    for z in (1.0, 1.3, 1.6):
        ring(0.9, (0, 0, z), "a86c30", 0.04, (90, 0, 0))
    with posed((0, 0, 1.35), (0, 0, 0), 0.6):
        inventor("viola", "mela", L_=0.0, legs=None, coat="58c04c", right=(1.6, -1.0, 1.4, "aperta"), left=(-1.6, -1.0, 1.2, "aperta"), mouth="urlo", hair_="raggi", hc="ffb040", nose=RED, gogs=GOLD, look=(0, -1, 0.6))
    whoosh([(2.2, 3.0, 5.6), (2.4, 3.1, 5.0)], color="ffffff", r=0.08)
    return view((0, 0, 3.8), 57)


def card_71():
    """Morffo Quasi Geniale: il moto perpetuo. Finché il criceto non fa la pausa."""
    lab("f4ecd0", kinds=("ruota", "ingranaggio"), flasks=False)
    yield
    for y in (-0.5, 0.8):
        ring(2.35, (0, y, 3.0), "3c86f0", 0.12)
    for i in range(20):
        a = i * math.tau / 20
        T([(math.cos(a) * 2.35, -0.5, 3.0 + math.sin(a) * 2.35), (math.cos(a) * 2.35, 0.8, 3.0 + math.sin(a) * 2.35)], STEEL, 0.05)
    for q in (-1, 1):
        T([(0, 0.95, 3.0), (q * 1.7, 0.95, 0)], RUST, 0.15)
    bot([((0, 0, 1.95), (1.35, 0.95, 1.15)), ((0, -0.15, 3.0), (1.05, 0.85, 0.85))], "ottone", (0, 3.15, 2.1), None, 2, open_="dorme", pattern=lambda p, n: "fff4dc" if n.y < -0.3 and (p.x / 0.8) ** 2 + ((p.z - 1.75) / 0.85) ** 2 < 1 or abs(p.x) < 0.5 and 2.5 < p.z < 2.95 and n.y < -0.2 else None)
    S((0, -1.02, 2.92), (0.14, 0.1, 0.1), PINK, coat=0.7)
    for q in (-1, 1):
        S((q * 0.75, -0.1, 3.75), (0.32, 0.14, 0.34), GOLD, coat=0)
        S((q * 0.75, -0.2, 3.75), (0.19, 0.08, 0.21), PINK, coat=0)
        S((q * 0.1, -0.98, 2.62), (0.09, 0.05, 0.14), WHITE)
        S((q * 0.55, -1.0, 2.05), (0.22, 0.2, 0.18), "ffe0b0", coat=0)
        S((q * 0.6, -0.9, 0.95), (0.3, 0.4, 0.18), PINK, coat=0)
        for z in (2.78, 2.66):
            T([(q * 0.35, -0.95, 2.75), (q * 1.05, -0.8, z + 0.05)], INK, 0.015)
    zeds((0.95, -0.9, 3.9), 0.9)
    with posed((2.15, -1.0, 0.1), (0, 0, 0), 0.9):
        C((0.9, 0.7, 0.4), (0, 0, 0.2), BLACK)
        lampada((0, 0, 0.4))
    T([(1.7, -0.9, 0.2), (0.9, -0.7, 0.05), (0.2, 0.6, 0.3)], INK, 0.05)
    return view((0.1, 0, 2.9), 59)


def card_72():
    """Froccodorso il Brevettato: la trappola per topi. Il topo la trova comoda."""
    brevetti("e0f4e0", low="a0c8a0", frames=(("molla", -2.6),))
    yield
    with posed((0, 0.2, 0), (-8, 0, 0)):
        bot([((0, 0, 2.5), (1.75, 0.45, 2.4), (0, 0, 0), 4, 8)], "ottone", (0, 2.6, 2.6), "muso", 2, brows=-0.35, look=(0.3, -1, 1.0), open_=0.75, iris=RED)
        ring(1.25, (0, -0.65, 3.95), STEEL, 0.1, a0=0, a1=180, wide=1.05, coat=0.8)
        spring((-1.35, -0.65, 3.95), (1.35, -0.65, 3.95), 0.2, 9, STEEL, 0.05)
    for q in (-1, 1):
        limb([(q * 1.7, 0, 2.2), (q * 2.2, -0.6, 1.6), (q * 1.6, -1.0, 1.3)], end="pugno", tip=RED)
    with posed((0.1, -0.2, 5.0), (0, 0, 0)):
        P([(-0.85, 0), (0.85, 0), (0.85, 0.75), (-0.85, 0.3)], (0.2, 0.0, 0), "ffd43c", thick=0.8)
        for x, z in ((-0.3, 0.25), (0.35, 0.3), (0.75, 0.5)):
            S((x, -0.4, z), (0.13, 0.06, 0.13), "e09c1c", coat=0)
        with posed((0.15, 0, 0.55), (0, -12, 0), 1.25):
            mouse(color="c8c8e0")
            P([(-0.36, 0), (-0.08, 0), (-0.12, -0.14), (-0.32, -0.14)], (0.13, -0.42, 0.88), INK, thick=0.03)
            P([(-0.36, 0), (-0.08, 0), (-0.12, -0.14), (-0.32, -0.14)], (0.33, -0.42, 0.88), INK, thick=0.03)
        cup((-0.8, -0.5, 0.75), (0, 0, 0), 0.6, "3c86f0")
    return view((0, 0, 3.4), 58)


def card_73():
    """Sgranedorso dell'Esplosione Controllata: fuochi d'artificio da testa. Al chiuso, volendo."""
    tetto("notte", chimney=None)
    yield
    for x, z, r, c in ((-1.5, 6.2, 1.15, "ff5c8c"), (1.45, 6.7, 1.2, "5cf0a0"), (0.0, 5.3, 0.9, "ffe45c"), (2.2, 4.6, 0.7, "74c8ff"), (-2.3, 4.2, 0.65, ORANGE)):
        for i in range(12):
            a = i * math.tau / 12
            T([(x + math.cos(a) * r * 0.35, 0.4, z + math.sin(a) * r * 0.35, 0.05), (x + math.cos(a) * r, 0.4, z + math.sin(a) * r, 0.09)], c, glow=1, seg=8)
            if i % 2:
                S((x + math.cos(a + 0.26) * r * 1.15, 0.4, z + math.sin(a + 0.26) * r * 1.15), 0.07, WHITE, glow=1)
    torso((0, 0, 0.85), (0, 0, 0), 0.92, "rosa", 0.95, 0.85, panel=False)
    for i, c in enumerate((RED, GOLD, "3c86f0", GREEN)):
        T([(-0.55 + i * 0.37, -0.72, 1.3, 0.15), (-0.55 + i * 0.37, -0.72, 2.0, 0.15)], c)
        T([(-0.55 + i * 0.37, -0.72, 2.0, 0.17), (-0.55 + i * 0.37, -0.72, 2.3, 0.02)], WHITE)
    head((0, 0, 2.45), (0, 0, 0), 0.95, "rosa", "cupola", "riso", 2, antenna=False, look=(0, -1, 1.0), open_=0.95, iris="ffc42e")
    for q in (-0.5, 0, 0.5):
        T([(q, 0, 4.1, 0.14), (q * 1.3, 0, 4.6, 0.14)], BLACK)
    for q in (-1, 1):
        limb([(q * 0.45, 0, 0.9), (q * 0.55, -0.1, 0.25)], end="scarpa", tip="ffc42e", r=0.15)
        limb([(q * 0.95, 0, 2.2), (q * 1.7, -0.5, 1.9), (q * 1.95, -0.9, 2.8)], end="guanto")
    return view((0, 0, 3.6), 57)


def card_74():
    """Blagarello della Scintilla: la lampada a lucciole. Le lucciole sono in sciopero."""
    campo("notte", mill=False)
    yield
    bot([((0, 0, 2.2), (1.55, 1.2, 1.75), (0, 0, 0), 4, 3.4)], "cielo", (0, 2.05, 2.5), "muso", 2, brows=0.3, look=(0.3, -1, 0.9), iris="ff8a2c", shine=0.8)
    L([(0, 0), (1.25, 0), (1.3, 0.12), (1.3, 0.5), (1.2, 0.6), (0, 0.6)], (0, 0, 3.85), GOLD, coat=0.7)
    ring(1.3, (0, 0, 4.2), STEEL, 0.07, a0=0, a1=180, wide=1.0)
    for i, (x, y, z, a) in enumerate(((-2.1, -1.0, 4.9, 0), (2.0, -1.0, 5.2, 10), (0.2, -0.9, 6.3, -8), (2.15, -1.2, 2.5, 12), (-2.2, -1.2, 2.3, -10))):
        with posed((x, y, z), (0, a, 0), 1.0):
            S((0, 0, 0), (0.24, 0.22, 0.3), BLACK)
            S((0, -0.02, -0.34), (0.2, 0.2, 0.24), "5c6c94", coat=0)
            for q in (-1, 1):
                S((q * 0.34, 0.08, 0.08), (0.3, 0.04, 0.17), "dff4ff", (0, -q * 28, 0))
                S((q * 0.1, -0.2, 0.1), 0.09, WHITE, glow=1)
                S((q * 0.1, -0.28, 0.08), 0.04, INK)
                T([(q * 0.08, 0, 0.28), (q * 0.2, 0, 0.5)], BLACK, 0.025)
            T([(0.24, -0.15, -0.35), (0.24, -0.15, 0.75)], WOOD, 0.035)
            C((0.72, 0.06, 0.5), (0.24, -0.2, 0.95), WHITE, b=0.02)
            if i % 2:
                C((0.08, 0.05, 0.26), (0.24, -0.25, 1.0), RED, b=0.01)
                S((0.24, -0.25, 0.8), 0.045, RED)
            else:
                lampada((0.24, -0.24, 0.76), 0, 0.2, "9ca8c0")
                T([(0.0, -0.3, 0.76), (0.48, -0.3, 1.14)], RED, 0.03)
    for q in (-1, 1):
        limb([(q * 0.6, 0, 0.7), (q * 0.7, -0.2, 0.22)], end="scarpa", tip=RED)
    return view((0, 0, 3.6), 57)


def card_75():
    """Patmbabrax il Prototipo: il cavallo a dondolo a motore. Avanti, indietro. Avanti."""
    pista("alba")
    yield
    with posed((0.1, 0, 0.5), (0, 13, 0)):
        parts = [((0.4, 0.1, 2.5), (1.35, 0.8, 0.85), (0, 0, 0), 4, 2.6), ((-1.5, -0.3, 4.4), (0.75, 0.7, 0.8), (0, 0, 0), 4, 2.4), ((-1.95, -0.5, 3.95), (0.72, 0.6, 0.55), (0, 0, 0), 4, 2.6)]
        bot(parts, "cartone", (-1.5, 4.65, 1.75), None, 2, tubes=[[(-0.5, 0, 2.8, 0.7), (-1.2, -0.1, 3.8, 0.55)]], look=(0.2, -1, -0.2), open_=0.95, pupil=0.3, iris="3c86f0")
        T([(-2.35, -1.02, 3.8), (-1.95, -1.1, 3.62), (-1.45, -1.0, 3.75)], INK, 0.045)
        for q in (-0.18, 0.18):
            S((-2.05 + q, -1.08, 4.12), 0.06, INK)
        for i in range(6):
            t = i / 5
            S((-1.0 + t * 0.9, 0.1, 5.1 - t * 1.9), (0.34, 0.3, 0.36), RED, coat=0)
        for q in (-1, 1):
            T([(-1.5 + q * 0.4, -0.2, 5.0, 0.16), (-1.5 + q * 0.5, -0.2, 5.4, 0.02)], monsters.COLORS["cartone"][0])
        T([(1.6, 0.1, 2.7, 0.18), (2.2, 0.1, 2.9, 0.3), (2.35, 0.1, 2.0, 0.05)], RED, coat=0)
        for x, y in ((-0.4, -0.5), (1.3, -0.5), (-0.4, 0.7), (1.3, 0.7)):
            T([(x, y, 2.1), (x + (0.3 if x > 0 else -0.3), y, 0.6)], monsters.COLORS["cartone"][0], 0.2)
        for y in (-0.6, 0.8):
            T([(-2.4, y, 1.1), (-1.0, y, 0.45), (0.5, y, 0.3), (1.9, y, 0.45), (2.7, y, 1.0)], "3c86f0", 0.15)
        C((1.2, 1.7, 0.2), (0.5, 0.1, 3.35), "3c86f0", b=0.06)
        C((0.8, 0.8, 0.7), (0.7, 0.1, 3.8), STEEL, b=0.1)
        gear((0.7, -0.4, 3.8), 12, 0.3, 1.0, 8, GOLD)
        T([(1.1, 0.1, 3.9), (1.6, 0.1, 4.0), (1.7, 0.1, 4.5)], RUST, 0.11)
    smoke([(2.6, 0.3, 5.0, 0.3), (2.4, 0.4, 5.8, 0.45)], "9c98b8")
    whoosh([(-2.7, -2.2, 0.7), (2.4, 2.9, 0.4)])
    return view((0.1, 0, 3.1), 56)


def card_76():
    """Tazzipone del Primo Collaudo: il casco da palombaro. L'acqua, però, è dentro."""
    lago("tramonto")
    yield
    c = inventor("lime", "uovo", coat="ff8a2c", shirt="ffc42e", pants="ff8a2c", shoes=BLACK, right=(1.65, -1.0, 2.2, "aperta"), left=(-1.65, -1.0, 2.3, "aperta"), mouth="oh", hair_="ciuffo", hc="8c4a34", hs=0.85, tw=0.85, look=(0.8, -1, 0.2), open_=1.0, pupil=0.3, nose=RED)
    z = c.c.z
    ring(1.5, (0, -0.5, z), GOLD, 0.17, coat=0.7)
    ring(1.5, (0, 0.0, z), GOLD, 0.2, coat=0.7)
    for i in range(8):
        a = i * math.tau / 8 + 0.2
        S((math.cos(a) * 1.5, -0.7, z + math.sin(a) * 1.5), 0.13, RUST, coat=0.7)
    D(1.42, (0, 0.7, z), "7cc8f4", 0.05)
    L([(0.95, 0), (1.25, 0), (1.35, 0.3), (0.95, 0.35), (0.95, 0)], (0, 0, z - 1.85), GOLD, coat=0.7)
    for x, zz, c_, s_ in ((1.02, z + 0.45, ORANGE, 1), (-0.95, z - 0.5, "ffe45c", -1), (-0.75, z + 0.95, PINK, 1)):
        S((x, -0.85, zz), (0.27, 0.14, 0.18), c_)
        P([(0, 0), (0.24 * s_, 0.17), (0.24 * s_, -0.17)], (x + 0.2 * s_, -0.85, zz), c_, thick=0.06)
        S((x - 0.12 * s_, -0.99, zz + 0.04), 0.04, INK)
    for x, zz, r in ((0.35, 1.05, 0.1), (0.5, 1.25, 0.07), (0.15, 1.22, 0.06)):
        S((x, -0.9, z + zz), r, "e8f8ff", coat=0.8)
    T([(0.9, 0.5, z + 1.2), (1.9, 0.6, z + 1.7), (2.4, 0.8, z + 0.2), (3.3, 0.9, z - 0.4)], "4c4668", 0.12)
    rain([(-1.7, -0.8, 1.2), (1.8, -0.8, 1.1), (-0.95, -0.9, 0.6)], size=1.1)
    return view((0.1, 0, 2.9), 60)


def card_77():
    """Trufolauro Quasi Geniale: la macchina per le pacche sulle spalle. Complimenti molto forti."""
    officina("e8e0f8", "c8b8c8", window=False, shelf=False, tools=False)
    yield
    bot([((0.2, 0.1, 5.0), (1.75, 0.6, 1.7), (0, 0, 0), 4, 3.2)], "rame", (0.2, 5.3, 2.7), "riso", 2, brows=0.15, look=(-0.3, -1, -0.9), iris="58c04c", tubes=[[(-1.1 + i * 0.85, 0.1, 6.3, 0.4), (-1.35 + i * 1.02, 0.0, 7.3 + (0.35 if i in (1, 2) else 0), 0.38)] for i in range(4)] + [[(1.6, 0.1, 4.6, 0.42), (2.5, 0, 5.3, 0.36)]])
    limb([(0.3, 0.9, 0.2), (1.9, 1.0, 1.6), (0.4, 0.5, 3.4)], STEEL, None, RED, 0.24)
    L([(0, 0), (0.7, 0), (0.7, 0.3), (0, 0.3)], (0.25, 0.3, 3.2), STEEL, coat=0.7)
    S((-1.0, -0.6, 0.0), (1.9, 0.9, 0.06), "a89484", coat=0)
    with posed((-1.1, -0.7, 0), (0, -5, 0), (0.95, 0.95, 0.52)):
        inventor("cielo", "zucca", coat="58c04c", shirt=WHITE, right=(1.6, -0.8, 1.7, "aperta"), left=(-1.6, -0.8, 1.9, "aperta"), legs="largo", mouth="boh", hair_="ricci", hc=RED, eyes="storti", open_=0.7, look=(0, -1, 0), nose=GOLD)
    for i in range(4):
        P(star(5, 0.22, 0.1), (-2.1 + i * 0.7, -1.0, 2.5 + 0.2 * (i % 2)), "ffd428", glow=1)
    fall([(-2.0, 3.2, 4.2), (-1.5, 3.5, 4.4)])
    return view((0.1, 0, 3.9), 53)


def card_78():
    """Frofobrax lo Sperimentale: metà teiera, metà anatra. Il tè sa di stagno."""
    lab("fce0ec", kinds=("lampada", "ingranaggio"))
    yield
    bot([((0.2, 0, 2.1), (1.75, 1.3, 1.4)), ((-0.9, -0.3, 4.4), (0.95, 0.85, 0.9))], "limone", (-0.9, 4.6, 1.9), None, 2, tubes=[[(-0.6, 0, 2.8, 0.75), (-0.85, -0.2, 3.7, 0.6)]], look=(-0.4, -1, -0.5), open_=0.75, iris="3c86f0", pattern=lambda p, n: WHITE if 2.0 < p.z < 2.5 and p.y < 1 and p.x > -1.5 else None)
    T([(-1.2, -1.0, 4.1, 0.42), (-1.65, -1.5, 4.1, 0.34), (-2.0, -1.8, 4.2, 0.27)], ORANGE, coat=0.5, squash=1.0)
    T([(-2.1, -1.9, 4.2, 0.13), (-2.45, -1.95, 3.7, 0.12), (-2.5, -1.95, 1.4, 0.1)], "b86c34", coat=0.6)
    cup((-2.4, -1.9, 0.4), (0, 0, 0), 1.0, RED)
    ring(0.75, (1.95, 0.0, 2.4), "3c86f0", 0.16, a0=-110, a1=110, coat=0.6)
    L([(0, 0), (0.75, 0), (0.6, 0.22), (0.15, 0.32), (0, 0.32)], (0.75, 0, 3.35), "3c86f0", (0, 6, 0), coat=0.6)
    S((0.8, 0, 3.8), 0.18, GOLD, coat=0.7)
    S((0.75, -1.25, 1.9), (0.85, 0.2, 0.5), GOLD, (0, 12, 0))
    for q in (-0.4, 0.8):
        T([(q, -0.3, 0.9), (q, -0.4, 0.15)], ORANGE, 0.12)
        S((q, -0.65, 0.1), (0.42, 0.5, 0.1), ORANGE)
    for i, x in enumerate((0.4, 0.9, 1.35)):
        T([(x, 0, 4.4 + 0.1 * i, 0.03), (x + 0.15, 0, 4.8 + 0.1 * i, 0.09), (x - 0.08, 0, 5.2 + 0.1 * i, 0.08), (x + 0.1, 0, 5.6 + 0.1 * i, 0.02)], WHITE, coat=0)
    return view((-0.2, 0, 2.9), 57)


def card_79():
    """Rirugnac del Primo Collaudo: il cannone per uomini. Taglia media, lui è una grande."""
    fiera(colors=("f49088", "fff0b0"))
    yield
    with posed((-0.4, 0, 0.9), (0, 32, 0)):
        bot([((0, 0, 0.9), (1.25, 1.15, 1.15))], "blu", (0, 1.55, 2.2), "denti", 2, tubes=[[(0, 0, 0.9, 1.1), (0, 0, 2.6, 0.98), (0, 0, 3.0, 1.0)]], brows=-0.35, look=(0.6, -1, 0.8), iris="ffc42e", drop=0.46, pattern=lambda p, n: GOLD if p.z > 2.75 else None)
        with posed((0, -0.05, 2.75), (0, 0, 0), 0.82):
            inventor("pesca", "zucca", L_=-0.2, legs=None, coat=RED, shirt=WHITE, right=(1.75, -0.6, 1.6, "aperta"), left=(-1.75, -0.6, 1.4, "aperta"), mouth="urlo", hair_=None, look=(0.2, -1, 0), open_=1.0, pupil=0.22, nose=RED, baffi="4c3a54")
            L([(1.36, -0.2), (1.42, -0.05), (1.25, 0.45), (0.7, 0.85), (0, 0.98)], (0, -0.1, 3.05), "ffc42e", coat=0.7)
    ruota((-0.7, -1.3, 0.85), 0, 1.0, 0.8, BLACK, GOLD, 8, 0.24)
    T([(-1.2, -0.3, 1.3), (-1.9, -0.6, 1.8), (-2.2, -0.8, 1.4), (-2.4, -0.9, 1.9)], "e8d0a0", 0.05)
    sparkle((-2.45, -1.0, 2.0), 0.6, 7)
    S((1.9, -0.6, 0.25), (0.75, 0.5, 0.3), "ff8ab4", coat=0)
    return view((0.3, 0, 3.4), 54)


def card_80():
    """Grutobrax Quasi Geniale: la torcia solare. Funziona benissimo, a mezzogiorno."""
    campo("giorno", tree=False, clouds=((-4.2, 7.0, 1.0),))
    yield
    P(star(14, 1.9, 1.35, None), (1.7, 3.0, 8.0), "ffb52e", glow=1)
    S((1.7, 2.6, 8.0), 1.2, "ffe648", glow=1)
    with posed((-0.4, 0, 0.75), (0, 10, 0)):
        bot([((0, 0, 1.6), (0.95, 0.85, 1.5), (0, 0, 0), 4, 5), ((0, 0, 3.6), (1.35, 1.05, 0.85), (0, 0, 0), 4, 3.4, -0.1)], "rosso", (0, 3.75, 2.4), "riso", 2, look=(0.5, -1, 1.0), open_=0.55, iris="3c86f0", pattern=lambda p, n: BLACK if p.z < 0.5 or 2.3 < p.z < 2.6 else None)
        L([(0, 0), (1.35, 0), (1.45, 0.25), (1.3, 0.3), (0, 0.3)], (0, 0, 4.3), GOLD, coat=0.7)
        for i in range(3):
            C((0.6, 0.15, 0.3), (-0.0, -0.85, 0.85 + i * 0.42), "2c3c7c", b=0.03, coat=0.6)
            T([(0.0, -0.94, 0.72 + i * 0.42), (0.0, -0.94, 0.98 + i * 0.42)], "9cc4ff", 0.02)
        P([(-0.5, 0), (0.5, 0), (0.85, 0.9), (-0.85, 0.9)], (0, 0, 4.65), "fff8c0", thick=0.05, glow=1)
        limb([(0.9, 0, 1.9), (1.7, -0.5, 1.7), (2.0, -0.9, 2.6)], end="guanto", tip=GOLD)
        limb([(-0.9, 0, 1.9), (-1.6, -0.5, 1.5), (-1.3, -1.0, 1.0)], end="pugno", tip=GOLD)
        for q in (-1, 1):
            limb([(q * 0.45, 0, 0.2), (q * 0.5, -0.1, -0.5)], end="scarpa", tip=GOLD)
    rain([(-2.0, -0.8, 4.9), (1.35, -0.9, 3.7)], size=1.2)
    return view((0, 0, 3.7), 55)


def card_81():
    """Gruruzilla Senza Istruzioni: il pianoforte si suona da solo. E non smette."""
    palco("8c7ce0", "ffe8f0")
    yield
    bot([((0, 0.3, 3.0), (2.1, 0.9, 2.1), (0, 0, 0), 4, 6)], "viola", (0, 4.1, 2.6), None, "storti", brows=-0.3, look=(0.2, -1, -0.8), open_=1.0, pupil=0.35, iris="ffc42e")
    C((4.7, 1.2, 0.3), (0, -0.9, 2.05), "6a44b0", b=0.06)
    for i in range(10):
        C((0.4, 0.95, 0.2), (-1.9 + i * 0.42, -1.05, 2.3), WHITE, b=0.03)
        if i % 7 not in (2, 6):
            C((0.24, 0.55, 0.2), (-1.69 + i * 0.42, -0.85, 2.45), INK, b=0.03)
    P([(-1.7, 0), (1.7, 0), (1.5, 0.55), (0.6, 0.35), (0, 0.55), (-0.6, 0.35), (-1.5, 0.55)], (0, -0.68, 2.55), "a8324a", thick=0.08)
    for q, x, z in ((1, 1.0, 2.6), (-1, -1.1, 2.6)):
        limb([(q * 2.05, 0, 3.2), (q * 2.6, -0.9, 3.4), (x, -1.3, 2.95)], end="guanto", tip=GOLD, rot=180)
    limb([(2.0, 0.2, 4.4), (2.6, -0.4, 5.0), (2.0, -0.7, 5.9)], end="guanto", tip=GOLD)
    limb([(-2.0, 0.2, 4.4), (-2.6, -0.4, 5.0), (-2.2, -0.7, 5.9)], end="guanto", tip=GOLD)
    for q in (-1, 1):
        T([(q * 1.8, -0.9, 1.9), (q * 1.8, -0.9, 0.2)], "6a44b0", 0.17)
        S((q * 1.8, -0.9, 0.15), 0.2, GOLD, coat=0.7)
    for x, z, a in ((-0.9, 6.3, -12), (0.7, 6.8, 10), (-0.1, 5.7, 0)):
        for q in (0, 0.42):
            S((x + q, -0.8, z), (0.18, 0.1, 0.14), INK)
            T([(x + q + 0.15, -0.8, z), (x + q + 0.15, -0.8, z + 0.65)], INK, 0.04)
        C((0.52, 0.08, 0.15), (x + 0.36, -0.8, z + 0.65), INK, b=0.01)
    return view((0, 0, 3.5), 55)


def card_82():
    """Frobidorso Quasi Geniale: la sveglia dorme meglio di lui."""
    officina("c8d4f4", "b8b0d8", tools=False, shelf=False, side=1)
    yield
    C((4.6, 0.4, 2.6), (0.3, 1.6, 2.2), WOOD, b=0.15)
    C((4.3, 2.6, 0.8), (0.3, 0.2, 0.75), WHITE, b=0.2, coat=0)
    set_par.block("cuscino", (0.4, 0.9, 1.9), (1.6, 0.5, 0.85), flat("fff4b0"), rot=(-20, 0, 0), n=3)
    with posed((0.4, 0.2, 1.05), (-12, 8, 0)):
        bot([((0, 0, 1.9), (1.35, 0.65, 1.35))], "rosso", (0, 2.0, 2.2), "oh", 2, open_="dorme", shine=0.8, pattern=lambda p, n: "fff8e8" if (p.x / 1.12) ** 2 + ((p.z - 1.9) / 1.12) ** 2 < 1 and n.y < -0.1 else None)
        for i in range(12):
            a = i * math.tau / 12
            if i not in (0, 1, 2, 4, 5, 6):
                S((math.cos(a) * 1.0, -0.5, 1.9 + math.sin(a) * 1.0), 0.06, INK)
        for q in (-1, 1):
            S((q * 0.75, 0, 3.35), (0.5, 0.45, 0.38), GOLD, (0, q * 28, 0), 0.8)
        T([(0, 0, 3.2), (0, 0, 3.6)], STEEL, 0.07)
        S((0, 0, 3.7), 0.15, STEEL)
    set_par.block("coperta", (0.4, -0.75, 1.35), (2.1, 1.0, 0.85), flat("3c86f0"), n=3.4)
    C((4.2, 0.35, 0.3), (0.4, -0.75, 2.15), WHITE, b=0.12, coat=0)
    for x in (-0.9, 0.4, 1.7):
        P(star(5, 0.24, 0.11), (x, -1.8, 1.45), "ffe45c", thick=0.06)
    zeds((1.7, -0.6, 4.6), 1.1)
    # lui invece è in piedi dalle tre
    with posed((-2.05, -0.9, 0.0), (0, 0, 24), 0.78):
        inventor("oliva", "fagiolo", coat="ff7eac", shirt="ffb8d0", right=(1.3, -1.0, 2.2, "punta"), left=(-1.3, -0.9, 1.1, "aperta"), mouth="muso", hair_="chiazza", hc="4c3a54", look=(0.8, -1, 0.2), open_=0.4, nose=RED, lower=0.2)
    return view((-0.1, 0, 3.0), 55)


def card_83():
    """Cicrubrax lo Sperimentale: il tappeto volante a motore. Miagola in salita."""
    cielo("tramonto")
    yield
    ribbon([(-2.7, 0, 1.5), (-1.7, 0, 2.3), (-0.3, 0, 1.5), (1.2, 0, 1.9), (2.6, 0, 3.0)], 0.12, "9c66f0")
    bm = bmesh.new()
    rows = []
    for i in range(25):
        t = i / 24
        x, z = -2.6 + 5.2 * t, 1.8 + 0.5 * math.sin(t * 8.0) + 0.9 * t
        rows.append([bm.verts.new((x, y, z + (y + 1) * 0.28)) for y in (-1.5, 1.6)])
    for a, b in zip(rows, rows[1:]):
        bm.faces.new((a[0], b[0], b[1], a[1]))
    o = k.link("tappeto", k.mesh_of(bm), flat("e8364c"))
    o.modifiers.new("s", "SOLIDIFY").thickness = 0.14
    for i in range(12):
        t = (i + 0.5) / 12
        x, z = -2.6 + 5.2 * t, 1.8 + 0.5 * math.sin(t * 8.0) + 0.9 * t
        P([(0, 0.2), (0.17, 0), (0, -0.2), (-0.17, 0)], (x, -1.3, z - 0.02), GOLD, thick=0.04, glow=0)
        if i % 2:
            T([(x, -1.5, z - 0.15), (x, -1.55, z - 0.6)], GOLD, 0.05)
    # il muso sta davanti
    with posed((-2.0, -1.2, 1.15), (0, -6, 0), 0.75):
        bot([((0, 0, 1.4), (1.1, 0.7, 0.9), (0, 0, 0), 4, 3)], "rosso", (0, 1.65, 2.0), "riso", 2, brows=0.2, open_=0.6, look=(0.4, -1, 0.4), iris="58c04c")
    with posed((0.45, 0.1, 1.95), (0, 8, 0), 0.85):
        inventor("acqua", "uovo", coat="ffc42e", shirt=WHITE, pants="3c86f0", right=(1.4, -0.9, 3.1, "aperta"), left=(-1.3, -1.1, 1.5, "presa"), legs="seduto", L_=0.3, mouth="riso", hair_=None, gogs=RUST, look=(-0.6, -1, 0.2), nose=RED)
        for i in range(3):
            L([(0, 0), (0.95 - i * 0.2, 0), (1.0 - i * 0.2, 0.25), (0, 0.3)], (0, -0.1, 3.55 + i * 0.27), (WHITE, "3c86f0", WHITE)[i])
        S((0, -0.95, 3.85), (0.16, 0.1, 0.2), RED, coat=0.8)
    C((0.85, 0.8, 0.8), (2.2, 0.1, 3.3), STEEL, 14, b=0.12)
    propeller((2.85, 0.0, 3.4), (0, 100, 0), 0.8, 1.2, 3, GOLD, 20, RED)
    smoke([(2.3, 0.4, 4.6, 0.3), (2.0, 0.6, 5.5, 0.42)], "8c88b0")
    return view((0.1, 0, 3.4), 54)


def card_84():
    """Bronbibrax del Bullone in Più: l'ingranaggio senza un dente. Ha morso il bullone."""
    officina("fce8c0", "d0b090", window=False, shelf=False, tools=False)
    for x, z, r, c in ((-2.9, 6.4, 1.2, "f0cc80"), (3.0, 1.9, 1.3, "e8b890"), (3.0, 6.8, 0.9, "b0d0c8")):
        gear((x, 5.0, z), 10, r, 1.0, 12, "f4dca8", 0.3)
    yield
    parts = [((0, 0, 3.3), (1.95, 0.6, 1.95), (0, 0, 0), 4, 2.3)]
    for i in range(10):
        a = i * math.tau / 10 + 0.31
        if i != 1:
            parts.append(((math.cos(a) * 2.15, 0, 3.3 + math.sin(a) * 2.15), (0.42, 0.45, 0.36), (0, -math.degrees(a), 0), 4, 5))
    bot(parts, "acqua", (0, 3.95, 2.9), "gola", 2, brows=-0.35, open_=0.95, pupil=0.3, look=(0.5, -1, -0.8), iris="ff8a2c", gape=1.15)
    bolt((0.55, -1.2, 2.55), (20, 68, 0), 1.25, GOLD, 1.3)
    for x, z in ((1.9, 5.0), (2.3, 4.5)):
        C((0.45, 0.4, 0.32), (x, -0.6, z + 0.6), "38c8b0", 40 * x)
    lines((1.6, -0.6, 4.75), (20, 50, 80), 0.4, 0.8, RED, 0.06)
    limb([(-1.8, 0, 2.6), (-2.5, -0.6, 2.2), (-2.3, -1.0, 3.2)], end="guanto", tip=RED)
    limb([(1.8, 0, 2.4), (2.4, -0.7, 1.9), (1.9, -1.2, 1.3)], end="guanto", tip=RED)
    for q in (-1, 1):
        limb([(q * 0.7, 0, 1.3), (q * 0.8, -0.2, 0.28)], end="scarpa", tip=RED, r=0.16)
    return view((0, 0, 3.3), 56)


def card_85():
    """Brontognac della Scintilla: l'aquilone acchiappafulmini. Li acchiappa, eccome."""
    campo("pioggia", mill=False, tree=False)
    yield
    for x, z, s in ((-1.6, 8.2, 1.0), (1.7, 8.0, 1.1), (0.0, 8.7, 1.1)):
        for dx, r in ((-0.8, 0.55), (0, 0.8), (0.8, 0.6)):
            S((x + dx * s, 0.8, z), r * s, "5c6490", coat=0)
    with posed((0.5, 0, 5.1), (0, 18, 0)):
        bot([((0, 0, 0), (1.45, 0.34, 1.45), (0, 45, 0), 4, 9)], "limone", (0, 0.35, 2.3), "urlo", 2, open_=1.0, pupil=0.2, look=(-0.3, -1, -0.4), iris=RED, pattern=lambda p, n: RED if (p.x > 0) == (p.z > 0) and abs(p.x) + abs(p.z) > 1.0 else None)
        T([(0, 0.1, -1.9), (0.5, 0.1, -2.5), (-0.1, 0.1, -3.1), (0.5, 0.1, -3.7)], INK, 0.04)
        for i, (x, z) in enumerate(((0.45, -2.45), (0.0, -3.05), (0.45, -3.65))):
            for q in (-1, 1):
                P([(0, 0), (q * 0.35, 0.2), (q * 0.35, -0.2)], (x, 0, z), ("3c86f0", GREEN, "9c66f0")[i], thick=0.08)
    zap((-0.9, -0.3, 6.7), (0, -30, 0), 1.1)
    zap((1.9, -0.3, 6.6), (0, 24, 0), 0.95)
    T([(0.2, -0.2, 4.0), (-0.9, -0.6, 3.4), (-1.0, -1.0, 2.5)], INK, 0.035)
    with posed((-1.25, -0.5, 0), (0, 0, 10), 0.72):
        inventor("rame", "uovo", coat="4c9c8c", right=(1.3, -0.9, 2.7, "aperta"), left=(-1.4, -0.9, 2.6, "aperta"), mouth="riso", hair_="scossa", soot=True, open_=1.0, pupil=0.2, nose=ORANGE)
    rain([(2.3, -0.8, 3.4), (1.7, -0.8, 2.0), (2.5, -0.8, 1.2), (-2.5, -0.8, 5.0), (0.9, -0.8, 1.3)], tilt=0.4, size=1.1)
    return view((0, 0, 4.0), 52)


def card_86():
    """Patruzilla Quasi Geniale: la forchetta che gira da sola. Gli spaghetti anche."""
    fiera("giorno", colors=("a0d890", "fff0b0"))
    yield
    pasta = "ffd860"
    head((0, 0, 3.6), (0, -7, 0), 1.08, "ferro", "cupola", "boh", "storti", look=(-0.6, -1, -0.4), brows=0.2, iris="58c04c")
    for i in range(7):
        z, r = 0.7 + i * 0.44, 1.35 - abs(i - 3) * 0.1
        for q in range(2):
            T([(math.cos(a * 0.52 + i) * r, math.sin(a * 0.52 + i) * r * 0.8, z + 0.2 * math.sin(a * 0.9 + i * 2 + q) + q * 0.2) for a in range(14)], pasta if (i + q) % 2 else "ffe890", 0.13, 3, 8)
    S((0, 0, 2.0), (1.1, 0.75, 1.6), RUST)
    for x, z in ((-0.9, 1.5), (0.8, 2.4), (0.2, 0.9)):
        S((x, -1.2, z), 0.3, RUST, coat=0.3)
    T([(1.1, -0.5, 3.4), (1.9, -0.8, 3.9), (2.1, -0.9, 5.4), (1.5, -0.9, 6.0)], pasta, 0.12)
    T([(-0.7, -0.6, 5.3), (-1.2, -1.0, 4.4), (-1.5, -1.0, 3.6)], pasta, 0.11)
    with posed((2.1, -0.9, 3.0), (0, 10, 0)):
        T([(0, 0, -1.8), (0, 0, 1.2)], STEEL, 0.12, coat=0.8)
        for x in (-0.36, -0.12, 0.12, 0.36):
            T([(x, 0, 1.3), (x, 0, 2.3)], STEEL, 0.065, coat=0.8)
        C((0.9, 0.16, 0.24), (0, 0, 1.25), STEEL, b=0.06, coat=0.8)
        T([(-0.55, -0.2, 1.7), (0.5, -0.2, 1.85), (-0.5, -0.2, 2.05), (0.5, -0.2, 2.2)], pasta, 0.12)
    ring(0.75, (2.45, -1.0, 5.5), "7c90b8", 0.05, (70, 0, 0), 20, 300, glow=1)
    limb([(-1.1, 0, 3.0), (-1.9, -0.6, 2.6), (-2.1, -0.9, 3.6)], end="guanto", tip=RED)
    for q in (-1, 1):
        S((q * 0.6, -0.4, 0.2), (0.4, 0.6, 0.25), RED)
    return view((0.1, 0, 3.4), 55)


def card_87():
    """Plorulauro Quasi Geniale: la macchina del tempo. Torna indietro di un minuto, e fa la fila."""
    foglio("ingranaggio", (0, 5.0, 5.3), 3.0, "4c74cc", marks=False)
    yield
    bot([((0, 0.6, 3.0), (1.7, 0.7, 2.2), (0, 0, 0), 4, 4)], "ottone", (0, 4.2, 2.3), "riso", 2, look=(0, -1, -0.7), brows=0.2, open_=0.7, iris=RED)
    D(0.62, (0, 0.1, 5.75), WHITE, 0.14)
    ring(0.64, (0, -0.02, 5.75), RED, 0.11)
    T([(0, -0.1, 5.75), (-0.3, -0.1, 5.95)], INK, 0.05)
    T([(0, -0.1, 5.75), (0.05, -0.1, 6.2)], INK, 0.04)
    set_par.arrow((0, -0.1, 6.95), (0, 180, 0), 0.9, RED)
    for q in (-1, 1):
        limb([(q * 1.6, 0.6, 3.4), (q * 2.3, 0.2, 4.0), (q * 2.2, 0.0, 5.0)], end="guanto", tip=RED)
        gear((q * 1.95, 0.5, 1.4), 10, 0.55, 1.0, 9, "38c8b0")
    for i, (x, y, m, s) in enumerate(((-1.75, -0.6, "muso", 0.62), (0.0, -1.0, "oh", 0.68), (1.8, -1.4, "denti", 0.75))):
        with posed((x, y, 0), (0, 0, -14 + 8 * i), s):
            inventor("rosa", "uovo", coat="58c04c", shirt=WHITE, right=(1.35, -1.0, 1.3, "aperta"), left=(-1.35, -1.0, 1.3, "aperta"), mouth=m, hair_="raggi", hc="8c4ad0", look=(0.9 - 0.9 * i, -1, 0.3), open_=0.6 + 0.2 * i, nose=RED)
    return view((0, 0, 3.6), 54)


def card_88():
    """Trubirello il Brevettato: il guinzaglio per pesci. Il pesce porta fuori lui."""
    pista("giorno", flags=False, cones=False)
    yield
    with posed((-0.75, 0, 0)):
        bot([((0, 0, 4.3), (1.65, 1.4, 1.5))], "cielo", (0, 4.2, 1.0), None, ((0.0, 5.0, 0.02),), shine=0.9, pod=0)
        L([(0.95, 0), (1.15, 0.05), (1.1, 0.2), (0.9, 0.15)], (0, 0, 5.6), "dff4ff", coat=0.9)
        with posed((0, -1.25, 4.2), (0, 0, 0)):
            bot([((0, 0, 0), (0.85, 0.35, 0.68))], "rame", (0.05, 0.12, 1.5), "riso", 2, brows=-0.2, look=(0.6, -1, -0.5), iris="58c04c")
            P([(0, 0), (-0.55, 0.5), (-0.42, 0), (-0.55, -0.5)], (-0.75, 0.1, 0), ORANGE, thick=0.1)
            P([(-0.4, 0), (0.4, 0), (0.1, 0.5), (-0.4, 0.4)], (0, 0.1, 0.6), ORANGE, thick=0.1)
        for x, z, r in ((0.95, 5.0, 0.12), (0.7, 5.25, 0.08), (1.1, 4.7, 0.07)):
            S((x, -1.1, z), r, WHITE, coat=0.9)
        C((1.8, 1.4, 0.5), (0, 0, 2.75), STEEL, b=0.12, coat=0.6)
        for i in range(3):
            S((-0.5 + i * 0.5, -0.75, 2.75), 0.12, (RED, GOLD, GREEN)[i], coat=0.7)
        limb([(-0.6, 0, 2.6), (-1.3, -0.3, 1.5), (-1.2, -0.3, 0.3)], end="scarpa", tip=RED, r=0.15)
        limb([(0.6, 0, 2.6), (1.0, -0.6, 1.8), (0.5, -0.5, 0.9)], end="scarpa", tip=RED, r=0.15)
        limb([(0.9, -0.2, 2.8), (1.4, -0.8, 2.5), (1.75, -1.0, 2.9)], end="pugno", tip=GOLD, size=0.9)
    T([(1.15, -1.1, 3.0), (1.6, -1.1, 2.2), (1.95, -0.9, 2.05)], RUST, 0.07)
    with posed((1.95, -0.6, 0), (0, 0, -14), 0.62):
        inventor("lime", "mela", coat="9c66f0", shirt="ffc42e", right=(1.4, -0.9, 1.4, "aperta"), left=(-1.4, -0.9, 1.4, "aperta"), legs="corsa", mouth="muso", hair_="chiazza", hc="4c3a54", look=(-0.6, -1, 0.9), nose=RED)
        L([(0.5, 0), (0.62, 0), (0.62, 0.24), (0.5, 0.24), (0.5, 0)], (0, -0.05, 1.9), RED)
    return view((0, 0, 3.3), 54)


def card_89():
    """Bronfozilla del Primo Collaudo: lo struzzo a molla. Va fortissimo, ma solo dove vuole."""
    pista("tramonto")
    yield
    with posed((0.2, 0, 0.2), (0, 5, 0)):
        bot([((0.5, 0.2, 3.4), (1.45, 1.05, 1.05)), ((-1.55, -0.4, 6.0), (0.72, 0.65, 0.65))], "malva", (-1.55, 6.15, 1.75), None, 2, tubes=[[(-0.6, 0, 3.6, 0.5), (-1.35, -0.2, 4.3, 0.3), (-1.3, -0.3, 5.3, 0.27)]], look=(-0.2, -1, 0), open_=1.0, pupil=0.25, iris="ff8a2c")
        L([(0, 0.7), (0.15, 0.45), (0.33, 0), (0, 0)], (-1.6, -0.95, 5.85), ORANGE, (100, 0, -14), 20)
        for i in range(3):
            T([(-1.55 + (i - 1) * 0.18, -0.4, 6.55, 0.05), (-1.55 + (i - 1) * 0.42, -0.4, 7.1, 0.09)], RED)
        for i, a in enumerate((20, 48, 76)):
            d = V((math.cos(math.radians(a)), 0, math.sin(math.radians(a))))
            S(V((1.7, 0.4, 3.7)) + d * 0.75, (0.75, 0.2, 0.3), (RED, GOLD, "3c86f0")[i], (0, -a, 0), coat=0)
        with posed((0.9, -0.95, 3.5), (0, 20, 0)):
            T([(0, 0, 0), (0, -0.6, 0)], GOLD, 0.1, coat=0.8)
            for q in (-1, 1):
                ring(0.3, (q * 0.36, -0.65, 0), GOLD, 0.1, coat=0.8)
        for (a, b, c_), t in ((((0.1, 0, 2.6), (-0.7, -0.4, 1.7), (-1.5, -0.4, 0.9)), RED), (((0.9, 0.2, 2.6), (1.4, 0.3, 1.4), (2.3, 0.4, 1.1)), RED)):
            spring(a, b, 0.2, 5, STEEL, 0.05)
            limb([b, c_], STEEL, "scarpa", t, 0.1)
    with posed((0.75, 0.2, 4.2), (0, 14, 0), 0.62):
        inventor("cielo", "zucca", coat=RED, shirt=WHITE, right=(1.6, -0.9, 3.2, "aperta"), left=(-1.6, -0.9, 1.6, "aperta"), legs="seduto", L_=0.3, mouth="urlo", hair_=None, gogs=GOLD, look=(0, -1, 0), nose=ORANGE)
        L([(1.36, -0.15), (1.42, -0.05), (1.2, 0.45), (0.7, 0.85), (0, 0.98)], (0, -0.1, 3.1), GREEN, coat=0.7)
    whoosh([(2.3, 3.0, 5.0), (2.5, 3.1, 4.2), (1.0, 1.9, 0.6)])
    smoke([(1.9, 0.3, 0.3, 0.32), (2.6, 0.3, 0.45, 0.25)], "e0d4c8")
    return view((0.1, 0, 3.6), 53)


def card_90():
    """Bulanocchio Quasi Geniale: l'applauditore. Qualcuno deve pur cominciare."""
    palco("58b0a0", "fff4b0")
    yield
    bot([((0, 0, 3.0), (1.3, 0.95, 1.55), (0, 0, 0), 4, 3)], "rosso", (0, 3.5, 2.3), "riso", 2, brows=0.25, look=(0.4, -1, 0.1), open_=0.85, iris="3c86f0")
    T([(0, 0, 1.5), (0, 0, 0.3)], STEEL, 0.22, coat=0.6)
    L([(0, 0), (1.1, 0), (0.9, 0.35), (0, 0.4)], (0, 0, 0), BLACK)
    for z, r, c in ((5.9, 0.8, GOLD), (3.5, 2.3, WHITE), (1.7, 1.95, SKY_)):
        for q in (-1, 1):
            x = q * (r if z < 5 else 0.55)
            if z > 5:
                limb([(q * 0.7, 0, 4.3), (q * 1.6, -0.2, 5.0), (q * 0.42, -0.5, z)], end="guanto", tip=c, rot=-q * 12, size=1.25)
            else:
                for d in (-1, 1):
                    limb([(q * 1.2, 0, z - 0.2 * d), (x + d * 0.38, -0.4, z - 0.35), (x + d * 0.3, -0.7, z + 0.1)], end="guanto", tip=c, rot=-d * 12, size=0.92, r=0.09)
    for x, z in ((0, 7.5), (-2.3, 4.9), (2.3, 4.9)):
        lines((x, -0.8, z - 0.5), (50, 90, 130), 0.35, 0.7, RED, 0.06)
    for x, c in ((-1.9, PINK), (1.95, GOLD)):
        for i in range(5):
            S((x + math.cos(i * 1.26) * 0.18, -1.6, 0.2 + math.sin(i * 1.26) * 0.18), 0.14, c)
        S((x, -1.75, 0.2), 0.11, RED)
    return view((0, 0, 3.8), 54)


def card_91():
    """Talanocchio del Fumo Nero: la macchinetta è piccola. Il fumo no."""
    officina("fff0c0", "e0c090", shelf=False, tools=False, side=1)
    yield
    rng = random.Random(4)
    parts = [((0, 0.2, 4.7), (1.75, 1.1, 1.6)), ((0.1, 0.2, 2.6), (0.85, 0.6, 0.8))]
    for i in range(11):
        a = i * math.tau / 11
        parts.append(((math.cos(a) * 1.65, 0.25, 4.8 + math.sin(a) * 1.4), (rng.uniform(0.6, 0.8),) * 3))
    parts += [((-0.35, 0.1, 2.2), (0.5,) * 3), ((0.4, 0.1, 2.6), (0.5,) * 3), ((0.1, 0.1, 1.75), (0.36,) * 3)]
    bot(parts, "carbone", (0, 5.1, 3.0), "gola", 2, open_=1.0, pupil=0.25, iris="ff8a2c", look=(-0.3, -1, -0.7), brows=None)
    for q in (-1, 1):
        smoke([(q * 2.1, -0.5, 3.6, 0.42), (q * 2.35, -0.8, 4.3, 0.36)], "544e70", 3 + q)
    C((1.3, 0.9, 0.8), (0.1, 0, 0.5), RED, b=0.12, coat=0.6)
    L([(0, 0), (0.24, 0), (0.24, 0.4), (0.38, 0.55), (0, 0.55)], (0.1, 0, 0.9), GOLD, coat=0.7)
    gauge((-0.2, -0.55, 0.55), 0, 0.7, angle=20)
    gear((0.45, -0.5, 0.5), 0, 0.24, n=8, color="38c8b0")
    with posed((-1.95, -0.9, 0), (0, 0, 16), 0.58):
        inventor("pesca", "uovo", coat="58c04c", shirt="ffc42e", right=(1.4, -0.9, 2.9, "aperta"), left=(-1.4, -0.9, 1.3, "aperta"), mouth="urlo", hair_="raggi", hc=ORANGE, look=(0.6, -1, 0.8), open_=1.0, pupil=0.25)
    cat((2.0, -0.8, 0), 0, 0.85, "fff0dc")
    return view((0, 0, 3.6), 54)


def card_92():
    """Trurubrax del Bullone in Più: starnutisce viti. Ecco dov'erano finite."""
    garage("fce0c8", "fffaf0")
    yield
    with posed((-0.9, 0.2, 0), (0, -8, 0)):
        torso((0, 0, 0.9), 0, 1.0, "verde", 0.95, 0.95)
        for q in (-1, 1):
            limb([(q * 0.5, 0, 1.0), (q * 0.6, -0.1, 0.25)], end="scarpa", tip=GOLD, r=0.15)
        limb([(-0.9, 0, 2.4), (-1.5, -0.6, 1.8), (-1.2, -1.0, 2.7)], end="guanto", tip=GOLD)
        head((0, 0, 2.75), (0, 14, 0), 1.2, "verde", "secchio", "urlo", 2, open_=0.18, lower=0.5, gape=1.3, ears=True)
        S((0.32, -1.3, 3.86), 0.26, RED, coat=0.7)
    for i, (x, z, a) in enumerate(((0.75, 4.2, 70), (0.7, 2.7, 110), (1.35, 5.0, 40), (1.4, 3.5, 95), (1.3, 1.9, 140), (2.05, 5.9, 60), (2.15, 4.4, 120), (2.2, 2.9, 80), (2.1, 1.3, 30))):
        bolt((x, -1.7, z), (0, a, 0), 0.55 + 0.1 * (i % 3), (GOLD, STEEL, ORANGE)[i % 3], 0.8)
    whoosh([(1.0, 1.7, 4.25), (0.9, 1.8, 2.45), (1.5, 2.6, 3.95)], y=-1.4)
    for x in (1.2, 1.9, 2.4):
        nut((x, -1.2, 0.2), 0, 0.8, STEEL if x < 1.5 else GOLD)
    return view((0.1, 0, 3.0), 57)


def card_93():
    """Morgabrax della Scintilla: la bobina che si pettina da sola. Al terzo tentativo."""
    lab("e4dcf8", kinds=("lampada", "molla"), flasks=False)
    yield
    L([(0, 0), (1.5, 0), (1.5, 0.35), (1.2, 0.5), (0, 0.5)], (0, 0, 0), BLACK, coat=0.6)
    T([(0, 0, 0.4), (0, 0, 3.0)], "fff0c8", 0.62)
    for i in range(12):
        ring(0.82, (0, 0, 0.7 + i * 0.19), "f08040", 0.1, (90, 0, 0), coat=0.7)
    bot([((0, 0, 4.1), (1.7, 1.3, 1.1))], "acqua", (0, 4.3, 2.6), "riso", 2, look=(0.5, -1, 0.9), brows=0.25, open_=0.9, iris="9c66f0", drop=0.42)
    for a, l in ((-68, 1.0), (-40, 1.3), (-14, 1.15), (14, 1.3), (40, 1.1), (68, 1.25)):
        d = V((math.sin(math.radians(a)), 0, math.cos(math.radians(a))))
        zap(V((0, -0.1, 4.2)) + V((d.x * 2.3, 0, d.z * 1.95)), (0, a + 180, 0), 0.85 * l)
    limb([(0.75, -0.2, 2.6), (1.9, -0.6, 2.4), (2.05, -1.0, 4.0)], end="pugno", tip=RED)
    with posed((2.0, -1.35, 4.5), (0, -24, 0)):
        C((1.5, 0.16, 0.3), (0, 0, 0.3), PINK, b=0.05)
        for i in range(7):
            T([(-0.6 + i * 0.2, 0, 0.35), (-0.6 + i * 0.2, 0, 0.9)], PINK, 0.05)
    limb([(-0.75, -0.2, 2.6), (-1.7, -0.6, 1.9), (-1.95, -1.0, 2.8)], end="guanto", tip=RED)
    return view((0, 0, 3.6), 54)


def card_94():
    """Trurulauro dell'Esplosione Controllata: il razzo a gazzosa. Agitare prima dell'uso."""
    campo("giorno", mill=False)
    yield
    with posed((0.6, 0, 3.1), (0, 16, 0)):
        bot([((0, 0, 1.4), (1.05, 0.95, 1.6), (0, 0, 0), 4, 3.2)], "cielo", (0, 1.9, 2.0), "denti", 2, tubes=[[(0, 0, 2.6, 0.7), (0, 0, 3.4, 0.36), (0, 0, 3.7, 0.36)]], look=(0.2, -1, 0.9), open_=1.0, pupil=0.25, iris=RED, shine=0.9, pattern=lambda p, n: "fffcf4" if 0.15 < p.z < 0.65 else None)
        L([(0, 0), (0.44, 0), (0.44, 0.3), (0, 0.34)], (0, 0, 3.7), RED, coat=0.7)
        for q in (-1, 1):
            P([(0, 0.9), (0, 0), (q * 0.95, -0.7), (q * 0.75, 0.3)], (q * 0.85, 0, 0.2), RED, thick=0.18)
        L([(0, 0), (0.6, 0), (0.4, 0.3), (0, 0.3)], (0, 0, -0.4), STEEL)
        rng = random.Random(8)
        for i in range(34):
            t = i / 33
            S((rng.uniform(-0.3, 0.3) * (1 + 3.0 * t), rng.uniform(-0.3, 0.3), -0.55 - 2.6 * t), 0.14 + 0.26 * rng.random() * (0.5 + t), (WHITE, "e0f4ff", "a8dcff")[i % 3], coat=0.8)
    with posed((-1.75, -1.0, 0), (0, 0, 14), 0.68):
        inventor("rosa", "zucca", coat="ffc42e", shirt=WHITE, pants="3c86f0", right=(1.6, -0.9, 3.4, "aperta"), left=(-1.6, -0.9, 1.4, "presa"), mouth="riso", hair_="codini", hc="8c4a34", look=(0.7, -1, 0.9), open_=0.9)
    rain([(1.9, -0.8, 1.3), (-0.2, -0.8, 3.4), (2.6, -0.8, 2.6)], "fff0b0", 1.0)
    return view((0.1, 0, 3.7), 53)


def card_95():
    """Sgrabignac del Bullone in Più: il dado gli sta a pennello. Troppo, a pennello."""
    officina("d8f0e8", "c8b898", window=False, shelf=False, side=-1)
    yield
    inventor("limone", "pera", coat="3c86f0", shirt=WHITE, pants="8c4a34", left=(-1.5, -1.1, 1.5, "aperta"), mouth="denti", hair_="lati", hc="4c3a54", look=(0.7, -1, 0.1), open_=0.95, pupil=0.3, nose=ORANGE, lean=-0.35)
    T([(0.5, -0.1, 1.8, 0.24), (1.2, -0.6, 1.8, 0.2), (1.5, -1.0, 2.5, 0.2)], "3c86f0")
    S((1.55, -1.05, 2.95), (0.42, 0.3, 0.42), "fff04c")
    for x, h in ((1.2, 0.3), (1.95, 0.35)):
        T([(x, -1.1, 3.15, 0.13), (x * 1.0 + (x - 1.55) * 0.3, -1.1, 3.4 + h, 0.12)], "fff04c")
    T([(1.57, -1.1, 3.2, 0.15), (1.6, -1.1, 3.9, 0.16)], "fff04c")
    S((1.62, -1.1, 4.95), (0.36, 0.3, 0.42), "ff6a4c", coat=0.6)
    nut((1.6, -1.25, 4.3), 0, 1.45, GOLD, 0.5)
    lines((1.62, -1.2, 5.0), (30, 60, 90, 120, 150), 0.6, 0.95, RED, 0.06)
    # la chiave non basta mai
    with posed((-1.95, -1.3, 1.9), (0, -16, 0), 1.25):
        spanner((0, 0, 0.5), 0, 1.0, "ff8a2c", 2.4)
    for x, z, r in ((-1.0, 0.18, 0), (0.95, 0.18, 0), (1.8, 0.18, 0)):
        nut((x, -1.3, z), 0, 0.8, (STEEL, GOLD, "38c8b0")[int(x + 1)])
    return view((0, 0, 2.9), 57)


def card_96():
    """Ploneffo il Brevettato: la scatola inutile. L'accendi, e lei si spegne. Offesa."""
    brevetti("dce8fc", low="98a8d0", frames=(("quadra", -2.6),))
    yield
    stool((0, 0.2, 0), 0, 1.5, 1.0, "b86c34")
    with posed((0, 0, 1.55)):
        bot([((0, 0, 1.15), (1.95, 1.2, 1.15), (0, 0, 0), 4, 7)], "ottone", (0, 1.5, 2.4), "muso", 2, brows=-0.4, drop=0.36, open_=0.5, look=(0.4, -1, 0.7), iris="3c86f0")
        for x in (-1.6, 1.6):
            for z in (0.35, 1.95):
                S((x, -1.2, z), 0.1, STEEL, coat=0.7)
        with posed((-0.2, 0.5, 2.35), (-38, 0, 0)):
            C((3.4, 0.2, 1.7), (0, 0, 0.8), "e8942c", b=0.08)
        C((0.8, 0.5, 0.2), (1.15, -0.55, 2.35), BLACK)
        T([(1.15, -0.55, 2.4), (1.4, -0.55, 3.0)], STEEL, 0.09, coat=0.7)
        S((1.42, -0.55, 3.1), 0.2, RED, coat=0.8)
        limb([(-0.6, 0.2, 2.2), (-0.7, -0.1, 3.9), (0.55, -0.5, 4.0), (1.05, -0.7, 3.35)], STEEL, None, RED, 0.14)
        with posed((1.1, -0.7, 3.4), (0, 150, 0), 1.1):
            S((0, 0, 0.0), (0.32, 0.26, 0.3), WHITE)
            T([(0, 0, 0.1, 0.11), (0.02, 0, 0.62, 0.1)], WHITE)
            for q in (-0.2, 0.2):
                S((q, -0.18, 0.18), 0.12, WHITE)
    lines((1.4, -0.9, 4.7), (-10, 20, 50), 0.55, 0.95, RED, 0.06)
    with posed((2.0, -1.2, 0.0), (0, 0, 0)):
        lampada((0, 0, 0.1), (0, 70, 0), 0.8, "e8f0f8")
    return view((0.05, 0, 3.3), 55)


def card_97():
    """Speganocchio della Scintilla: il fiammifero che si accende da solo. In testa."""
    officina("d8e8fc", "b8c0d8", window=False, shelf=False, tools=False)
    yield
    bot([((0, 0, 4.2), (1.25, 1.1, 1.25))], "rosso", (0, 4.4, 2.1), "urlo", 2, open_=1.0, pupil=0.22, look=(0, -1, 1.0), iris="ffc42e", drop=0.48)
    C((0.95, 0.85, 3.0), (0, 0.1, 1.9), "f4d090", b=0.05)
    for z in (0.9, 1.7, 2.4):
        T([(-0.3, -0.35, z), (0.05, -0.35, z + 0.12), (0.35, -0.35, z)], "c89050", 0.03)
    for x, a, s in ((-0.75, -16, 0.9), (0.75, 16, 0.9), (0, 0, 1.25)):
        set_par.flame((x, 0.3 - 0.4 * (x == 0), 5.15 if x == 0 else 5.0), (0, a, 0), s)
    for q in (-1, 1):
        limb([(q * 0.45, 0, 2.7), (q * 1.5, -0.5, 2.4), (q * 1.9, -0.8, 3.5)], "f4d090", "guanto", "3c86f0", 0.13)
        limb([(q * 0.3, 0, 0.6), (q * 0.55, -0.1, 0.25)], end="scarpa", tip="3c86f0", r=0.14)
    # la scatola, col secchio già pronto
    with posed((-1.75, -1.0, 0.0), (0, 0, 14)):
        C((1.5, 0.7, 0.9), (0, 0, 0.45), "3c86f0", b=0.05)
        P(star(8, 0.36, 0.17), (0, -0.4, 0.45), "ffe45c", thick=0.06)
        for i in range(4):
            T([(-0.45 + i * 0.3, 0.1, 0.8), (-0.45 + i * 0.3, 0.1, 1.2)], "f4d090", 0.06)
            S((-0.45 + i * 0.3, 0.1, 1.28), 0.13, RED)
    L([(0, 0), (0.42, 0), (0.62, 0.9), (0.54, 0.9), (0.5, 0.7), (0, 0.7)], (1.85, -1.0, 0), STEEL, coat=0.7)
    D(0.52, (1.85, -1.0, 0.74), "58b4f0", 0.04, rot=(0, 0, 0))
    ring(0.6, (1.85, -1.0, 0.9), INK, 0.035, a0=0, a1=180)
    return view((0, 0, 3.7), 53)


def card_98():
    """Blabignac della Scintilla: le scarpe elettriche. Non balla lui, ballano loro."""
    palco("7cacf0", "fff4c0")
    yield
    inventor("verde", "mela", coat="9c66f0", shirt="ffc42e", pants="4c3a7c", shoes=RED, right=(1.8, -0.9, 3.4, "aperta"), left=(-1.8, -0.9, 1.9, "punta"), legs=((-1.35, -0.5, 1.1), (0.75, -0.3, 0.25)), L_=0.95, mouth="urlo", hair_="scossa", hc="ffc42e", look=(-0.4, -1, -0.8), open_=1.0, pupil=0.25, nose=RED, tie=RED)
    for x, y, z in ((-1.35, -0.9, 1.0), (0.75, -0.8, 0.2)):
        sparkle((x, y - 0.2, z), 1.05, 9, "ffe428", 12)
        with posed((x, y + 0.05, z + 0.1), (0, 0, 0)):
            S((0, 0, 0), (0.36, 0.6, 0.28), RED, coat=0.6)
            S((0, 0, -0.18), (0.38, 0.62, 0.08), WHITE)
    T([(0.95, -0.3, 0.2), (1.9, 0.0, 0.05), (2.3, 0.5, 0.1), (3.4, 0.6, 0.4)], INK, 0.06)
    for x, z, a in ((-2.2, 4.6, -12), (2.2, 5.2, 10)):
        S((x, -0.8, z), (0.2, 0.1, 0.15), INK)
        T([(x + 0.17, -0.8, z), (x + 0.17, -0.8, z + 0.75), (x + 0.5, -0.8, z + 0.5)], INK, 0.045, 2)
    lines((0, -0.8, 0.4), (170, 190), 2.1, 2.5, RED)
    return view((0, 0, 3.3), 55)


def card_99():
    """Sgratoldo della Scintilla: il maglione caricabatterie. Carica tutto, e se lo porta dietro."""
    garage("e8dcf8", "fffaf0", tires=False)
    yield
    inventor("pesca", "fagiolo", coat="ff5c8c", shirt="ff5c8c", pants="3c58a8", right=(1.9, -0.8, 2.4, "aperta"), left=(-1.9, -0.8, 2.4, "aperta"), mouth="boh", hair_="scossa", hc="8c4a34", tw=0.95, th=0.82, look=(0.5, -1, -0.5), open_=0.9, buttons=None, nose=RED)
    for i in range(5):
        x = -0.6 + i * 0.3
        T([(x, -0.83, 1.55), (x + 0.15, -0.83, 1.75), (x + 0.3, -0.8, 1.55)], "ffe45c", 0.06, 2)
    duck((1.05, -0.9, 1.2), 24, 0.55)
    spanner((-1.15, -0.9, 1.75), -40, 0.6, "38c8b0")
    cup((0.35, -0.95, 0.75), 160, 0.6, "3c86f0")
    with posed((-0.55, -0.95, 0.95), (0, 20, 0), 0.6):
        P([(-0.35, 0.9), (0.15, 0.9), (0.2, 0), (0.7, -0.1), (0.7, -0.45), (-0.3, -0.45)], (0, 0, 0), "58c04c")
        C((0.6, 0.16, 0.2), (-0.1, 0, 0.85), WHITE, b=0.03)
    gear((1.75, -0.7, 1.65), 0, 0.33, n=8, color=GOLD)
    nut((-1.75, -0.7, 1.75), 0, 0.8, STEEL)
    with posed((1.25, -0.5, 3.9), (0, 38, 0), 0.62):
        cat(color="ffa040")
    with posed((-1.35, -0.6, 3.6), (0, -40, 0), 0.6):
        form((0, 0, 0), (0, 0, 0), 1.1)
    for x, z in ((2.35, 3.3), (-2.4, 3.1), (0.0, 0.35), (2.4, 1.1), (-2.2, 1.0)):
        zap((x, -1.0, z), (0, x * 12, 0), 0.32)
    return view((0, 0, 2.9), 56)


def card_100():
    """Bronrurello il Prototipo: il robot a uovo, metà guscio e metà impegno."""
    ripostiglio("fce4d8", 5)
    yield
    L([(0, 0), (0.95, 0), (0.95, 0.3), (0.7, 0.5), (0, 0.5)], (0, 0, 0), RUST)
    s = bot([((0, 0, 3.2), (1.8, 1.4, 2.6), (0, 0, 0), 4, 2.1, 0.12)], "panna", (0, 3.5, 2.7), "denti", 2, open_=0.8, look=(0.6, -1, 0.5), iris="38a878", brows=0.2, shine=0.7,
            pattern=lambda p, n: "ff8a2c" if p.z > 4.75 + 0.22 * math.sin(p.x * 9) and p.x > -0.2 else "38c8b0" if p.z < 1.75 else None)
    for i in range(7):
        a = -1.35 + i * 0.45
        S(s.front(a, 1.75, 0.02), 0.1, GOLD, coat=0.7)
    # il buco da cui si vedono le molle
    p = s.front(-0.85, 4.95)
    D(0.42, p + V((0, 0.1, 0)), INK, 0.1, rot=(80, 0, -20))
    spring(p, p + V((-0.75, -0.5, 1.1)), 0.18, 6, STEEL, 0.05)
    gear(p + V((-0.85, -0.6, 1.35)), 12, 0.32, n=8, color=RED)
    ladder((1.9, -0.7, 0), (0, -10, 0), 1.0, 5.2, 0.9, "c8783c")
    with posed((1.4, -1.0, 3.6), (0, 0, 24), 0.56):
        inventor("blu", "dado", coat=RED, shirt=WHITE, left=(-1.5, -0.9, 2.7, "presa"), right=(1.4, -0.6, 2.8, "presa"), mouth="riso", hair_="ciuffo", hc="ffc42e", look=(-0.8, -1, 0.3), nose=GOLD)
        hammer((-1.7, -1.1, 3.2), -30, 1.2, BLACK)
    limb([(-1.6, 0, 2.6), (-2.3, -0.5, 2.0), (-2.2, -0.9, 1.2)], end="pinza", tip=GOLD)
    return view((0.1, 0, 3.4), 54)


def card_101():
    """Plobinocchio il Brevettato: il re dei brevetti. Trecento, e nessuno che stia in piedi."""
    brevetti("fce0ec", low="d090b0", frames=())
    yield
    rng = random.Random(9)
    for i in range(13):
        C((3.9 - 0.02 * i, 1.7, 0.13), (rng.uniform(-0.14, 0.14), 0.2, 0.08 + i * 0.13), WHITE if i % 3 else "ffe8a0", (0, 0, rng.uniform(-9, 9)), b=0.02, coat=0)
    for x in (-1.35, 1.35):
        for i in range(18):
            C((0.95, 1.3, 0.13), (x + rng.uniform(-0.07, 0.07), 0.1, 1.8 + i * 0.13 * (1 if x < 0 else 0.9)), WHITE if i % 4 else "bcd8ff", (0, 0, rng.uniform(-12, 12)), b=0.02, coat=0)
    C((3.3, 0.3, 4.6), (0, 1.0, 3.9), "38a878", b=0.2)
    with posed((0, 0, 1.55)):
        inventor("viola", "zucca", coat="e83c50", shirt=WHITE, pants="4c3a7c", right=(1.45, -1.0, 1.7, "presa"), left=(-1.45, -0.9, 1.5, "presa"), legs="seduto", L_=0.3, mouth="riso", hair_="ricci", hc="ffe45c", look=(0.2, -1, -0.5), open_=0.55, nose=RED, hs=0.92)
        P([(-0.8, 0), (0.8, 0), (1.0, 0.95), (0.45, 0.45), (0, 1.1), (-0.45, 0.45), (-1.0, 0.95)], (0, -0.35, 3.45), GOLD, thick=0.3, coat=0.7)
        for x, z in ((-1.0, 4.42), (0, 4.6), (1.0, 4.42)):
            S((x, -0.35, z), 0.14, RED, coat=0.8)
        with posed((1.75, -1.25, 1.9), (0, 10, 0)):
            T([(0, 0, -1.6), (0, 0, 1.3)], GOLD, 0.09, coat=0.7)
            lampada((0, 0, 1.2), 0, 0.75, "ffe45c")
    patent((-2.1, -1.4, 0.9), -12, 0.75)
    return view((0, 0, 3.7), 54)


def card_102():
    """Bumbaldo Quasi Geniale: si solleva da solo con la carrucola. Fin dove arriva la corda."""
    tetto("tramonto", chimney=None)
    yield
    # un telaio da altalena, coi pali a V
    T([(-2.6, 0.3, 7.4), (2.6, 0.3, 7.4)], "3c86f0", 0.18)
    for q in (-1, 1):
        for y in (-0.7, 1.3):
            T([(q * 2.35, 0.3, 7.4), (q * 2.6, y, 0)], RED if y < 0 else GOLD, 0.14)
        S((q * 2.65, 0.3, 7.4), 0.24, GOLD, coat=0.7)
    ruota((0.0, 0, 6.85), 0, 0.85, 0.6, RED, GOLD, 6, 0.3)
    inventor("cielo", "pera", coat=WHITE, shirt="58c04c", pants="ff8a2c", right=(0.62, -0.9, 5.15, "presa"), left=(-1.5, -0.9, 2.9, "aperta"), L_=1.5, legs=((-0.6, -0.4, 0.75), (0.75, -0.7, 1.15)), mouth="gola", hair_="lati", hc="8c4a34", look=(0.4, -1, 1.0), open_=1.0, pupil=0.3, hs=0.78, th=0.6, tw=0.66)
    T([(0.5, -0.1, 6.85), (0.62, -0.9, 5.1), (0.75, -0.7, 4.0), (0.9, -0.5, 3.0)], "f0dca0", 0.07, 3)
    T([(-0.5, 0.4, 6.85), (-1.5, 0.2, 4.7), (-0.75, 0.1, 2.05)], "f0dca0", 0.07)
    ring(0.72, (0, 0, 2.0), "f0dca0", 0.09, (90, 0, 0))
    bird((1.5, 0.1, 7.75), 0, 1.0, "58b4f0")
    bird((-1.6, 0.1, 7.75), (0, 0, 180), 0.9, "ff86b0")
    fall([(-0.9, 0.2, 0.55), (0.3, 0.2, 0.6), (1.1, 0.35, 0.8)], color=BLACK)
    S((0.1, -0.2, 0.02), (1.2, 0.6, 0.03), "a86858", coat=0)
    return view((0.1, 0, 4.1), 51)


def card_103():
    """Patbizilla del Fumo Nero: i messaggi di fumo. Alla vicina arrivano, coi panni stesi."""
    tetto("alba", chimney=None)
    yield
    with posed((-0.75, 0, 0)):
        bot([((0, 0, 1.6), (1.35, 1.05, 1.35), (0, 0, 0), 4, 4)], "ruggine", (0, 1.85, 2.3), "riso", 2, tubes=[[(0.3, 0, 2.7, 0.42), (0.35, 0, 3.5, 0.36)]], look=(0.5, -1, 1.0), open_=0.75, iris="3c86f0", pattern=lambda p, n: GOLD if 2.75 < p.z < 2.92 else None)
        L([(0.34, 0), (0.55, 0), (0.62, 0.3), (0.42, 0.3), (0.34, 0)], (0.35, 0, 3.5), GOLD)
        for q in (-1, 1):
            limb([(q * 1.3, 0, 1.8), (q * 1.85, -0.5, 1.5), (q * 1.75, -0.9, 2.3)], end="guanto", tip="38c8b0", size=0.9)
            limb([(q * 0.6, 0, 0.5), (q * 0.65, -0.1, 0.22)], end="scarpa", tip="38c8b0", r=0.14)
    smoke([(-0.35, 0, 4.3, 0.26), (-0.1, 0, 4.9, 0.33)])
    # il cuore: due gobbe e la punta
    for x, z, r in ((-0.55, 7.0, 0.62), (0.75, 7.0, 0.62), (-0.95, 6.75, 0.42), (1.15, 6.75, 0.42), (0.1, 6.4, 0.72), (-0.45, 6.25, 0.45), (0.65, 6.25, 0.45), (0.1, 5.75, 0.42), (0.1, 6.7, 0.4)):
        S((x, 0, z), r, "544e70", coat=0)
    # i panni, che erano bianchi
    T([(0.9, 1.2, 4.3), (2.0, 1.0, 3.9), (3.6, 1.0, 4.2)], INK, 0.03)
    for x, c in ((1.55, "e8e4f0"), (2.55, "8c84a8")):
        P([(-0.42, 0), (0.42, 0), (0.7, -0.35), (0.45, -0.55), (0.42, -1.2), (-0.42, -1.2), (-0.45, -0.55), (-0.7, -0.35)], (x, 0.95, 3.95), c, thick=0.08)
        for q in (0.12, -0.2):
            S((x + q, 0.88, 3.4 + q * 1.6), 0.16, "544e70", coat=0)
    with posed((2.05, -0.7, 0), (0, 0, -16), 0.6):
        inventor("pesca", "mela", coat="58c04c", shirt="fff04c", right=(1.4, -0.9, 1.3, "presa"), left=(-1.4, -0.9, 1.3, "presa"), mouth="muso", hair_="palla", hc="9c5ac8", look=(-0.4, -1, 0.9), open_=0.6, nose=RED)
    return view((0.2, 0, 3.8), 53)


def card_104():
    """Morgapone il Prototipo: il cameriere a molla. Otto zampe, una tazza, nessuna mancia."""
    lab("d8f4e4", kinds=("robot", "ruota"), flasks=False)
    yield
    bot([((0, 0.3, 3.3), (1.55, 1.2, 1.25)), ((0, -0.3, 3.2), (1.2, 1.0, 1.0))], "viola", (0, 3.45, 2.4), "riso", 3, eye=1.15, look=(0.3, -1, 0.7), open_=0.85, iris="ffc42e", drop=0.4)
    for i in range(3):
        for q in (-1, 1):
            a = ((2.0, 4.6, 2.55), (2.35, 3.3, 2.5), (1.9, 2.4, 1.5))[i]
            limb([(q * 1.1, 0.4 - 0.3 * i, 3.2 - 0.2 * i), (q * a[0], 0.3 - 0.5 * i, a[1]), (q * a[2], 0.2 - 0.7 * i, 0.2)], STEEL, None, RED, 0.1)
            S((q * a[2], 0.2 - 0.7 * i, 0.14), 0.2, BLACK)
    # il vassoio in cima
    limb([(-0.5, 0, 4.3), (-0.9, -0.4, 5.0), (-0.3, -0.5, 5.6)], STEEL, None, RED, 0.1)
    limb([(0.5, 0, 4.3), (1.0, -0.4, 5.0), (0.5, -0.5, 5.6)], STEEL, None, RED, 0.1)
    with posed((0.1, -0.6, 5.75), (28, 8, 0)):
        L([(0, 0), (1.35, 0), (1.45, 0.14), (0, 0.1)], (0, 0, 0), STEEL, coat=0.8)
        cup((0.35, 0, 0.1), 14, 1.35, RED)
        S((-0.75, -0.1, 0.25), (0.34, 0.3, 0.17), "e09c4c")
        S((-0.75, -0.1, 0.36), (0.33, 0.3, 0.09), PINK)
    rain([(1.35, -0.8, 6.0), (1.7, -0.8, 5.3)], "a8643c", 1.1)
    # la chiavetta della carica
    T([(1.1, 0.8, 3.9), (2.0, 0.9, 4.9)], GOLD, 0.1)
    for x, z in ((1.95, 5.35), (2.45, 4.95)):
        ring(0.3, (x, 0.9, z), GOLD, 0.11, coat=0.8)
    return view((0, 0, 3.6), 54)


def card_105():
    """Plodorso il Brevettato: la tagliatrice di nastri. Oggi inaugura la cravatta."""
    palco("f0a860", "fff8d0")
    yield
    with posed((-0.95, 0.2, 0)):
        bot([((0, 0, 2.0), (1.15, 0.95, 1.7), (0, 0, 0), 4, 5)], "acqua", (0, 2.95, 2.0), "riso", 2, drop=0.38, brows=0.25, open_=0.7, look=(0.9, -1, 0.0), iris="ff8a2c")
        rosette((-0.45, -1.0, 1.35), 0, 0.7, RED)
        for q in (-1, 1):
            ruota((q * 0.65, -0.6, 0.38), 0, 0.55)
    # le forbici: due lame e gli anelli
    for q, a in ((1, 72), (-1, 108)):
        with posed((0.45, -1.3, 1.55), (0, a, 0)):
            P([(-0.16, -0.2), (0.16, -0.2), (0.2, 1.1), (0.06 * q, 1.65), (-0.2, 1.1)], (0, 0.06 * q, 0), STEEL, thick=0.1, coat=0.8)
            ring(0.33, (0, 0, -0.62), RED, 0.12)
    S((0.45, -1.45, 1.55), 0.12, GOLD, coat=0.8)
    limb([(0.1, -0.2, 1.3), (-0.1, -1.0, 1.45)], end=None, tip=GOLD)
    with posed((1.55, 0.2, 0), (0, 0, 0), 0.9):
        inventor("malva", "uovo", coat="3c4c94", shirt=WHITE, pants="3c4c94", right=(1.1, -0.9, 3.6, "aperta"), left=(-1.15, -0.4, 0.9, "aperta"), mouth="urlo", hair_="ciuffo", hc="4c3a54", look=(-0.5, -1, -0.9), open_=1.0, pupil=0.25, buttons=None, lean=0.2, nose=RED)
        P([(-0.17, 0), (0.17, 0), (0.24, -0.45), (-0.24, -0.4)], (0.1, -0.8, 2.0), RED, thick=0.1)
    # mezza cravatta in volo e il nastro ancora intero
    with posed((1.6, -1.5, 0.75), (0, 38, 0)):
        P([(-0.24, 0.45), (0.24, 0.4), (0.3, -0.25), (0, -0.6), (-0.3, -0.25)], (0, 0, 0), RED, thick=0.1)
        for i in range(2):
            T([(-0.24, -0.08, 0.05 + i * 0.25), (0.24, -0.08, 0.2 + i * 0.25)], "ffe45c", 0.05)
    ribbon([(-3.4, -1.7, 0.75), (-1.5, -1.7, 0.5), (0.4, -1.7, 0.55), (3.4, -1.7, 0.35)], 0.13, "ff5c8c")
    return view((0.15, 0, 2.9), 57)


def card_106():
    """Butotto lo Sperimentale: due teste pensano meglio di una. Una dice sì, l'altra no."""
    lab("fcecc8", kinds=("ingranaggio", "robot"), flasks=False)
    yield
    torso((0, 0, 0.95), 0, 1.0, "blu", 1.25, 1.0)
    C((0.12, 0.2, 1.9), (0, -0.62, 1.95), "ffe45c", b=0.02)
    head((-0.95, 0, 2.85), (0, -16, 0), 0.98, "ottone", "cubo", "riso", 2, look=(0.8, -1, 0.2), open_=0.8, brows=0.25, iris="58c04c", ears=False)
    head((0.95, 0, 2.85), (0, 16, 0), 0.98, "rosa", "tonda", "muso", 2, look=(-0.8, -1, 0.1), open_=0.6, brows=-0.4, iris="3c86f0", ears=False)
    for q in (-1, 1):
        limb([(q * 0.6, 0, 1.0), (q * 0.75, -0.1, 0.25)], end="scarpa", tip=GOLD if q < 0 else PINK, r=0.16)
    limb([(-1.2, 0, 2.3), (-2.0, -0.6, 1.7), (-2.05, -1.0, 2.5)], end="pugno", tip=GOLD, size=1.1)
    T([(-2.1, -1.1, 2.8, 0.14), (-2.12, -1.1, 3.25, 0.13)], GOLD)
    limb([(1.2, 0, 2.3), (2.0, -0.6, 2.6), (2.05, -1.0, 1.9)], end="pugno", tip=PINK, size=1.1)
    T([(2.05, -1.1, 1.6, 0.14), (2.05, -1.1, 1.1, 0.13)], PINK)
    # il segno di sì e quello di no
    T([(-1.7, -0.6, 6.5), (-1.45, -0.6, 6.2), (-0.95, -0.6, 6.95)], GREEN, 0.12, 2)
    for a in (-1, 1):
        T([(1.35 - 0.33, -0.6, 6.55 - a * 0.33), (1.35 + 0.33, -0.6, 6.55 + a * 0.33)], RED, 0.12)
    sparkle((0, -0.8, 4.0), 0.6, 7)
    return view((0, 0, 3.6), 54)


def card_107():
    """Buccobrax il Prototipo: l'aereo fatto con l'armadio. I calzini sono compresi."""
    cielo("giorno")
    yield
    with posed((0, 0, 2.2), (0, -8, 0)):
        bot([((0, 0, 1.3), (1.2, 1.0, 1.7), (0, 0, 0), 4, 8)], "rame", (0, 2.1, 2.0), "gola", 2, brows=0.2, open_=1.0, pupil=0.3, look=(-0.3, -1, -0.5), iris="58c04c", drop=0.46)
        C((2.7, 2.2, 0.25), (0, 0, 3.0), "b8542c", b=0.08)
        for q in (-1, 1):
            # le ante fanno da ali
            with posed((q * 1.15, 0.1, 1.2), (0, -q * 6, 0)):
                C((1.9, 0.18, 1.3), (q * 1.0, 0, 0), "f0a058", b=0.05)
                C((1.4, 0.2, 0.85), (q * 1.0, -0.04, 0), "d87840", b=0.05)
                S((q * 0.25, -0.2, 0), 0.12, GOLD, coat=0.8)
            C((0.3, 0.3, 0.4), (q * 0.8, 0, -0.55), "b8542c", b=0.05)
        propeller((0, -1.35, -0.1), (90, 0, 0), 0.9, 1.35, 2, "3c86f0", 24, GOLD)
        with posed((0.1, 0.1, 3.1), (0, 0, 0), 0.62):
            inventor("lime", "zucca", L_=-0.3, legs=None, coat="9c66f0", shirt=WHITE, right=(1.7, -0.8, 2.4, "aperta"), left=(-1.7, -0.8, 1.6, "aperta"), mouth="riso", hair_="codini", hc=RED, gogs=GOLD, look=(-0.3, -1, 0))
    for x, z, c, a in ((-2.2, 1.3, RED, 20), (1.5, 0.7, "58c04c", -25), (2.4, 5.9, "3c86f0", 40), (-0.9, 0.35, PINK, 0)):
        with posed((x, -0.8, z), (0, a, 0), 0.62):
            P([(-0.3, 0.8), (0.22, 0.8), (0.25, 0.05), (0.75, -0.1), (0.75, -0.42), (-0.25, -0.42)], (0, 0, 0), c, thick=0.2)
            C((0.56, 0.24, 0.2), (-0.04, 0, 0.78), WHITE, b=0.03)
    whoosh([(1.9, 2.9, 2.5), (-3.0, -2.3, 5.4)])
    return view((0, 0, 3.6), 54)


def card_108():
    """Ribibrax della Scintilla: l'albero di Natale automatico. Si è addobbato da solo, a marzo."""
    tetto("notte", chimney=None, roof="8890d0")
    yield
    with posed((0, 0, 0), (0, -4, 0)):
        bot([((0, 0, 1.6), (1.65, 1.3, 0.9), (0, 0, 0), 4, 2.4, 0.4), ((0, 0, 3.0), (1.35, 1.1, 1.1), (0, 0, 0), 4, 2.4, 0.4), ((0, 0, 4.5), (0.95, 0.85, 1.2), (0, 0, 0), 4, 2.4, 0.55)], "verde", (0, 3.6, 2.1), "denti", 2, open_=0.9, look=(0.4, -1, 0.7), iris=RED, drop=0.46)
        for z, r, n in ((1.25, 1.62, 15), (2.5, 1.32, 13), (3.95, 0.95, 10)):
            for i in range(n):
                a = math.pi + (i + 0.5) * math.pi / n
                if z < 2 or abs(math.cos(a)) > 0.62 or z > 3 and abs(math.cos(a)) > 0.8:
                    T([(math.cos(a) * r * 0.86, math.sin(a) * r * 0.7, z + 0.22, 0.24), (math.cos(a) * r * 1.16, math.sin(a) * r * 0.9, z - 0.22, 0.02)], "58c04c", coat=0)
        for z0, z1, w, ph in ((1.35, 1.75, 1.55, 0), (4.45, 4.85, 0.8, 2)):
            pts = [(-w + 2 * w * i / 8, -1.2 + 0.25 * abs(i - 4) / 4 * 2, z0 + (z1 - z0) * i / 8 + 0.12 * math.sin(i * 2.0 + ph)) for i in range(9)]
            T(pts, INK, 0.04, 3, 8)
            for i, (x, y, z) in enumerate(pts):
                S((x, y - 0.08, z - 0.14), (0.14, 0.12, 0.18), ("ffe428", "ff5c5c", "5cc8ff", "ff9ae0")[(i + ph) % 4], glow=1)
        P(star(5, 0.75, 0.34, None, math.pi / 2), (0, -0.1, 6.1), "ffe428", thick=0.2, glow=1)
        for q in (-1, 1):
            limb([(q * 1.2, -0.1, 2.8), (q * 2.0, -0.6, 2.7), (q * 2.2, -0.9, 3.7)], end="guanto", tip=RED)
            limb([(q * 0.6, 0, 1.0), (q * 0.65, -0.2, 0.25)], end="scarpa", tip=RED, r=0.16)
    T([(1.6, -1.0, 1.9), (2.3, -1.2, 1.0), (1.8, -1.3, 0.4), (2.5, -1.3, 0.25)], INK, 0.045)
    spina((2.6, -1.4, 0.5), 20, 0.8)
    sparkle((2.75, -1.6, 1.15), 0.55, 7)
    cat((-2.05, -1.1, 0), 0, 0.72, "c8c8e0")
    return view((0, 0, 3.6), 54)


# ---------------------------------------------------------------- le dodici su misura

def card_109():
    """Cicbidorso Senza Istruzioni: ventisette passaggi per versare una tazza di tè. Di fianco alla tazza."""
    officina("d8ecfc", "d8b890", window=False, shelf=False, tools=False)
    yield
    bot([((0.1, 0.3, 3.7), (1.45, 0.95, 1.55), (0, 0, 0), 4, 5), ((0.1, 0.3, 1.5), (1.15, 0.8, 0.9), (0, 0, 0), 4, 5)], "rame", (0.1, 4.1, 2.6), "riso", "storti", brows=0.2, look=(0.4, -1, 0.7), open_=0.95, iris="38a878", pupil=0.35)
    gear((0.1, -0.65, 1.45), 8, 0.55, n=10, color=GOLD)
    gear((0.95, -0.7, 1.95), 0, 0.34, n=8, color="38c8b0")
    # la biglia parte da in cima e scende a zigzag
    funnel((-1.5, 0, 7.3), (180, 0, 0), 0.85, "9c66f0")
    for a, b, c in (((-2.5, -0.2, 6.3), (0.7, -0.2, 5.85), RED), ((2.6, -0.2, 5.65), (0.2, -0.2, 5.45), "3c86f0")):
        T([a, b], c, 0.09)
        T([(V(a) + V((0, -0.3, 0.12))), (V(b) + V((0, -0.3, 0.12)))], c, 0.05)
    for x, z in ((-1.5, 6.38), (0.3, 6.15), (1.8, 5.8)):
        S((x, -0.3, z + 0.1), 0.22, "ffe428", coat=0.8)
    # lo stivale scalcia la papera, la papera tira la corda
    limb([(1.5, 0, 4.4), (2.2, -0.4, 4.6), (2.1, -0.8, 3.6)], end="scarpa", tip=RUST, r=0.13)
    duck((2.15, -1.0, 2.35), 0, 0.85)
    C((1.4, 0.6, 0.14), (2.15, -0.8, 2.28), WOOD)
    T([(2.7, -0.8, 2.3), (2.75, -0.8, 1.0)], "f0dca0", 0.05)
    hammer((2.45, -1.1, 0.95), 70, 0.9, "3c86f0")
    # il braccio con la teiera
    limb([(-1.3, 0, 3.6), (-2.2, -0.5, 4.3), (-1.9, -1.0, 3.55)], end=None, tip=RED, r=0.13)
    with posed((-1.85, -1.1, 3.0), (0, -34, 0), 0.8):
        S((0, 0, 0), (0.72, 0.6, 0.6), "ff7eac", coat=0.8)
        L([(0, 0), (0.4, 0), (0.12, 0.2), (0.1, 0.32), (0, 0.32)], (0, 0, 0.5), "ff7eac", coat=0.7)
        T([(-0.6, 0, -0.1, 0.16), (-1.0, 0, 0.2, 0.11), (-1.15, 0, 0.45, 0.09)], "ff7eac")
        ring(0.35, (0.75, 0, 0.05), "ff7eac", 0.1, a0=-100, a1=100)
    T([(-2.6, -1.1, 2.75, 0.07), (-2.7, -1.1, 1.8, 0.08), (-2.68, -1.1, 0.1, 0.1)], "a8643c")
    S((-2.55, -1.2, 0.03), (0.5, 0.4, 0.05), "a8643c")
    cup((-1.75, -1.3, 0), (0, 0, 0), 0.95, WHITE)
    for i in range(6):
        C((0.13, 0.4, 0.62), (-1.0 + i * 0.36, -1.5, 0.31), (RED, GOLD, "3c86f0")[i % 3], (0, 4 + i * 4, 0), b=0.03)
    balloon((2.4, 0.4, 7.2), 6, 0.8, RED, 1.4)
    return view((0, 0, 3.9), 51)


def card_110():
    """Trurutto lo Sperimentale: si monta da solo. Ha quasi finito, se solo vedesse dove mette le mani."""
    foglio("robot", (0, 5.0, 5.4), 3.3, "4878d0")
    yield
    with posed((0, 0.3, 0)):
        torso((0, 0, 0.6), 0, 1.0, "acqua", 1.2, 1.05)
        L([(0, 0), (0.42, 0), (0.42, 0.2), (0.25, 0.3), (0, 0.3)], (0, 0, 2.65), GOLD, coat=0.7)
        spring((0, 0, 2.9), (0.2, 0, 3.75), 0.2, 5, STEEL, 0.06)
        for x, c in ((-0.22, RED), (0.28, "3c86f0")):
            T([(x, 0, 2.8), (x * 1.8, 0, 3.3), (x * 3.4, -0.1, 3.45)], c, 0.05)
        for q in (-1, 1):
            limb([(q * 0.7, -0.3, 0.8), (q * 1.3, -1.2, 1.0), (q * 1.7, -1.6, 0.3)], end="scarpa", tip=RED, r=0.18)
    # la testa in mano, che guarda in su e non si raccapezza
    head((-1.05, -1.5, 3.1), (0, -20, 0), 1.25, "acqua", "cubo", "oh", 2, look=(0.9, -1, 0.5), open_=1.0, pupil=0.25, brows=0.3, iris="ff8a2c")
    limb([(-1.15, 0.2, 2.3), (-2.4, -0.7, 2.0), (-1.75, -1.6, 2.85)], end="guanto", tip=GOLD, rot=60, size=1.1)
    limb([(1.15, 0.2, 2.3), (2.1, -0.6, 2.6), (1.75, -1.2, 3.7)], end="pugno", tip=GOLD, size=1.1)
    screwdriver((1.7, -1.5, 4.0), -20, 1.25, RED)
    limb([(1.1, 0.3, 1.5), (2.0, -0.5, 1.2), (2.1, -1.2, 1.9)], end="pinza", tip=RED)
    bolt((2.15, -1.3, 2.75), 18, 0.6, GOLD, 0.8)
    for x, z, a in ((-2.2, 0.5, 0), (0.0, 0.25, 0)):
        nut((x, -1.9, z), a, 0.8, STEEL)
    gear((-2.2, 0.4, 6.7), 12, 0.42, n=8, color=RED)
    gear((2.1, 0.4, 6.9), 0, 0.5, n=9, color=GOLD)
    for x, z in ((0.3, 5.6), (1.1, 5.3), (0.65, 6.4)):
        T([(x - 0.12, -0.5, z + 0.2), (x + 0.1, -0.5, z + 0.35), (x + 0.12, -0.5, z + 0.12), (x, -0.5, z - 0.05)], WHITE, 0.05, 4, glow=1)
        S((x, -0.5, z - 0.25), 0.055, WHITE, glow=1)
    return view((0, 0, 3.6), 54)


def card_111():
    """Spefognac del Bullone in Più: "questo a che serviva?", chiese a metà strada dalla luna."""
    cielo("notte", land=False, clouds=((-3.6, 1.2, 1.1), (3.6, 2.2, 1.0)))
    yield
    S((-2.1, 6, 8.2), 1.7, "fff0a0", coat=0)
    for x, z, r in ((-2.6, 8.6, 0.35), (-1.7, 7.7, 0.45), (-1.5, 9.0, 0.25)):
        S((x, 4.5, z), (r, 0.2, r), "e4cc78", coat=0)
    with posed((0.75, 0, 4.4), (0, 24, 0)):
        bot([((0, 0, 1.2), (1.15, 1.05, 1.5), (0, 0, 0), 4, 3)], "panna", (0, 1.35, 2.1), "urlo", 2, open_=1.0, pupil=0.2, look=(-0.4, -1, -1.0), iris="3c86f0", pattern=lambda p, n: RED if p.z < 0.1 else None)
        L([(1.0, 0), (0.75, 0.75), (0.3, 1.35), (0, 1.55)], (0, 0, 2.25), RED, coat=0.7)
        S((0, 0, 3.85), 0.16, GOLD)
        P([(-1.12, 0.3), (-0.75, -0.35), (-0.45, 0.1), (-0.1, -0.45), (0.3, 0.05), (0.7, -0.4), (1.12, 0.3)], (0, -0.75, -0.2), "a8b0cc", thick=0.1)
    with posed((-1.1, 0, 0.9), (0, -14, 0)):
        L([(0, 0), (0.85, 0), (1.1, 0.9), (1.12, 1.7), (0, 1.7)], (0, 0, 0), "fff0c8", coat=0.6)
        P([(-1.12, -0.2), (-0.8, 0.35), (-0.4, 0.0), (0.0, 0.45), (0.45, 0.0), (0.8, 0.4), (1.12, -0.2)], (0, -0.75, 1.7), "a8b0cc", thick=0.1)
        for q in (-1, 1):
            P([(0, 1.2), (0, 0.1), (q * 0.9, -0.6), (q * 0.75, 0.5)], (q * 0.9, 0, 0), RED, thick=0.18)
        D(0.36, (0, -1.0, 0.95), "8ed8ff", 0.12, 0.8)
        ring(0.38, (0, -1.12, 0.95), GOLD, 0.09)
        set_par.flame((0, 0, 0.1), (180, 0, 0), 1.15)
        spring((0.1, -0.2, 1.8), (1.3, -0.2, 2.9), 0.2, 6, STEEL, 0.06)
    with posed((-1.35, -1.1, 3.6), (0, -24, 0), 0.62):
        inventor("rosa", "uovo", coat="ffc42e", shirt=WHITE, pants="3c86f0", right=(1.5, -0.9, 3.4, "presa"), left=(-1.6, -0.9, 2.2, "aperta"), legs="salto", mouth="oh", hair_="scossa", hc="8c4a34", look=(1.0, -1, 0.3), open_=0.9, nose=RED)
        bolt((1.5, -1.3, 4.25), 0, 1.3, GOLD, 0.95)
    for x, z, a in ((1.9, 2.6, 30), (0.6, 3.1, -40), (2.35, 1.3, 80)):
        bolt((x, -0.7, z), a, 0.5, STEEL, 0.8)
    return view((0, 0, 4.2), 50)


def card_112():
    """Patccopone il Prototipo: il dinosauro di rottami. Estinto due volte, ma con stile."""
    campo("tramonto", mill=False, fence=False)
    yield
    parts = [((0.7, 0.4, 3.0), (1.35, 0.95, 1.25), (0, 0, 0), 4, 3.2), ((-1.05, -0.4, 5.9), (1.15, 0.9, 0.85), (0, 0, 0), 4, 4), ((-1.35, -0.6, 5.0), (1.05, 0.8, 0.38), (0, 0, 0), 4, 4)]
    bot(parts, "ruggine", (-1.05, 6.15, 2.2), None, 2, tubes=[[(0.4, 0.3, 3.6, 0.85), (-0.2, 0, 4.7, 0.62), (-0.7, -0.2, 5.5, 0.55)]], brows=-0.3, look=(-0.3, -1, 0.1), open_=0.85, iris="ffe428", pupil=0.35, pattern=lambda p, n: "38c8b0" if (p.x - 0.3) ** 2 + (p.z - 2.9) ** 2 < 0.6 and n.y < 0 else None)
    for i in range(7):
        x = -2.05 + i * 0.3
        T([(x, -1.28, 5.42, 0.11), (x, -1.32, 5.12, 0.02)], WHITE, coat=0.5)
    for x in (-1.75, -0.3):
        S((x, -1.35, 5.55), 0.09, GOLD)
    # la coda di molla con la bomba di ferro
    spring((1.7, 0.6, 2.8), (2.65, 0.5, 4.4), 0.42, 5, STEEL, 0.09, 0.2)
    S((2.55, 0.4, 4.7), 0.4, BLACK, coat=0.7)
    for a in range(0, 360, 60):
        T([(2.55 + math.cos(math.radians(a)) * 0.35, 0.3, 4.7 + math.sin(math.radians(a)) * 0.35, 0.13), (2.55 + math.cos(math.radians(a)) * 0.68, 0.3, 4.7 + math.sin(math.radians(a)) * 0.68, 0.01)], STEEL)
    # le piastre sono ingranaggi a metà
    for x, z, a, c in ((-0.05, 6.9, 0, GOLD), (0.55, 5.6, 40, "3c86f0"), (1.1, 4.6, 40, "58c04c")):
        P([(-0.45, 0), (0.45, 0), (0.0, 0.85)], (x, 0.3, z - 0.3), c, a, thick=0.14)
    for x, y, c in ((0.0, -0.6, GOLD), (1.5, 0.3, GOLD)):
        limb([(x, y + 0.4, 2.3), (x + 0.45, y - 0.1, 1.35), (x - 0.05, y, 0.55)], end="scarpa", tip=c, r=0.24, size=1.5)
    limb([(-0.3, -0.5, 3.7), (-0.95, -1.1, 3.4), (-1.2, -1.3, 3.8)], end="pinza", tip=GOLD, r=0.1, size=0.85)
    limb([(0.35, -0.6, 3.6), (-0.1, -1.4, 3.0), (-0.55, -1.6, 3.2)], end="pinza", tip=GOLD, r=0.1, size=0.85)
    with posed((0.95, -0.1, 4.0), (0, 8, 0), 0.6):
        inventor("cielo", "mela", coat=WHITE, shirt=RED, pants="4c3a7c", right=(1.6, -0.9, 3.4, "aperta"), left=(-1.5, -0.9, 1.8, "presa"), legs="seduto", L_=0.3, mouth="riso", hair_="raggi", hc="9c66f0", look=(-0.5, -1, 0), nose=ORANGE)
    smoke([(-2.5, -0.5, 6.7, 0.22), (-2.7, -0.4, 7.3, 0.3)], "8c88a8")
    return view((0, 0, 3.9), 51)


def card_113():
    """Frotonocchio del Bullone in Più: l'ultimo bullone. Quello che avanza sempre, venerato da tutti."""
    officina("5c50a0", "9c8cd0", window=False, shelf=False, tools=False)
    P(star(16, 5.2, 1.9), (0, 5.0, 4.6), "f4e8a8", thick=0.04, glow=1)
    yield
    hexa = [((0, 0, 5.4), (1.9, 1.35, 1.25), (0, 0, 0), 4, 5)]
    bot(hexa, "ottone", (0, 5.6, 2.9), "riso", 2, brows=0.2, open_=0.6, look=(0, -1, -0.5), iris="ff8a2c", shine=0.9, drop=0.4)
    for q in (-1, 1):
        T([(q * 1.72, -0.75, 4.35), (q * 1.72, -0.75, 6.4)], "fff0a0", 0.05)
    L([(0, 0), (0.85, 0), (0.98, 0.25), (0.98, 2.9), (0, 2.9)], (0, 0, 1.4), GOLD, coat=0.8)
    for i in range(8):
        T([(math.cos(a) * 1.02, math.sin(a) * 1.02, 1.75 + i * 0.32 + 0.3 * t / 14) for t in range(15) for a in (math.pi + t * math.pi / 14,)], "c8742c", 0.085, 2, 8)
    set_par.block("cuscino", (0, 0, 1.05), (1.9, 1.3, 0.42), flat("e8365c"), n=3)
    for q in (-1, 1):
        S((q * 1.8, -0.6, 1.05), 0.2, "ffe428")
    C((4.2, 2.4, 0.65), (0, 0, 0.32), "f0e8ff", b=0.08)
    for a in range(20, 161, 20):
        c, d = math.cos(math.radians(a)), math.sin(math.radians(a))
        T([(c * 2.45, 0.3, 5.5 + d * 1.75, 0.05), (c * 3.0, 0.3, 5.5 + d * 2.3, 0.1)], "ffe428", glow=1)
    # i fedeli, in ginocchio
    for x, a, sk, form_, hair__, hc in ((-1.95, -10, "rosa", "uovo", "raggi", "3c86f0"), (1.95, 10, "lime", "zucca", "codini", RED)):
        with posed((x, -1.9, 0), (0, 0, a), 0.55):
            q = -1 if x > 0 else 1
            inventor(sk, form_, coat=WHITE, shirt="ffc42e" if x < 0 else "9c66f0", right=(1.4, -0.9, 3.6, "aperta"), left=(-1.4, -0.9, 3.6, "aperta"), mouth="oh", hair_=hair__, hc=hc, look=(0.8 * q, -0.8, 1.0), open_=1.0, pupil=0.3, nose=RED, L_=0.35)
    spanner((-0.45, -1.9, 0.75), -28, 0.62, STEEL)
    hammer((0.5, -1.9, 0.75), 26, 0.62, RED)
    return view((0, 0, 4.0), 51)


def card_114():
    """Spegabrax della Scintilla: il fulmine a dondolo. Da domare, secondo il manuale."""
    campo("notte", mill=False, tree=False, clouds=((-3.4, 9.6, 1.4), (3.0, 10.4, 1.5)))
    yield
    y = "ffe428"
    P([(-1.6, 6.0), (0.6, 6.4), (0.2, 4.3), (2.3, 4.5), (-0.9, 0.35), (0.0, 3.0), (-2.2, 2.7)], (0, 0.5, 0), y, thick=1.1, coat=0.4)
    with posed((-0.95, -0.35, 4.6), (0, -10, 0)):
        bot([((0, 0, 0), (1.5, 0.75, 1.15), (0, 0, 0), 4, 2.8)], "limone", (0, 0.2, 2.6), "gola", 2, brows=-0.4, open_=0.9, look=(0.6, -1, 0.9), iris=RED, pupil=0.3, drop=0.4)
    for x, z, a, q in ((-2.35, 5.9, -30, 0.55), (-1.4, 6.6, 0, 0.6), (-2.6, 3.5, -100, 0.5)):
        zap((x, 0, z), (0, a + 180, 0), q)
    for p in (((1.0, -0.2, 3.9), (2.0, -0.7, 3.0), (2.5, -0.9, 3.6)), ((-1.7, -0.2, 3.2), (-2.3, -0.7, 2.4), (-2.0, -0.9, 1.6))):
        limb(p, y, "guanto", ORANGE, 0.14)
    # il cavaliere, col lazo di filo elettrico
    with posed((1.35, 0.1, 4.55), (0, 20, 0), 0.66):
        inventor("pesca", "uovo", coat=RUST, shirt="fff0c8", pants="3c58a8", right=(1.2, -0.6, 3.9, "presa"), left=(-1.4, -0.9, 1.7, "presa"), legs="seduto", L_=0.35, mouth="riso", hair_="lati", hc="8c4a34", look=(-0.6, -1, -0.4), open_=0.9, nose=RED, tie=RED)
        L([(1.9, 0.1), (1.7, 0), (0.95, 0.0), (0.85, 0.75), (0.5, 0.85), (0, 0.75)], (0, -0.1, 3.75), WOOD, coat=0.3)
    ring(0.85, (0.95, -0.3, 8.0), RED, 0.06, (62, 0, 0))
    T([(1.65, -0.5, 7.1), (1.75, -0.4, 7.5), (1.6, -0.3, 7.9)], RED, 0.06)
    T([(0.7, -0.7, 5.6), (0.2, -1.2, 5.0), (-0.1, -1.2, 5.2)], RED, 0.06)
    sparkle((-0.85, -0.3, 0.4), 0.85, 9)
    lines((-0.85, -0.3, 0.3), (10, 170), 0.9, 1.5, "ffe428", 0.07)
    return view((0, 0, 4.4), 48)


def card_115():
    """Morfognac il Prototipo: la balena volante a remi. Doveva essere un sommergibile."""
    cielo("alba", clouds=((-3.4, 10.6, 1.1), (3.8, 8.6, 1.0)))
    yield
    with posed((0, 0, 0.2), (0, 6, 0)):
        bot([((-0.3, 0, 3.7), (2.2, 1.5, 1.45)), ((-0.9, -0.1, 3.4), (1.6, 1.35, 1.2))], "blu", (-0.85, 4.0, 3.1), "riso", 2, tubes=[[(1.2, 0.1, 3.8, 0.85), (2.1, 0.2, 4.6, 0.42), (2.4, 0.2, 5.4, 0.25)]], look=(-0.3, -1, 0.4), open_=0.85, iris="ffc42e", brows=0.2, drop=0.38,
            pattern=lambda p, n: ("fff4dc" if math.sin(p.x * 11) > -0.6 else "c8d8f0") if p.z < 2.75 + 0.2 * p.x * (p.x > 0) and p.x < 1.4 else None)
        for q in (-1, 1):
            S((2.4 + q * 0.42, 0.2, 5.75), (0.6, 0.18, 0.3), "3c86f0", (0, q * -28, 0))
        for i in range(5):
            S((-1.4 + i * 0.62, -1.1 + 0.05 * i, 4.95 - 0.06 * i), 0.09, GOLD, coat=0.7)
        # i remi
        for i in range(4):
            x = -1.2 + i * 0.75
            T([(x, -1.1, 2.85), (x + 0.55, -1.9, 1.35)], WOOD, 0.07)
            S((x + 0.68, -2.05, 1.05), (0.22, 0.09, 0.45), RED, (0, -22, 0))
        # le ali di tela
        for q, y in ((1, 0.9),):
            P([(0, 0), (0.3, 2.0), (1.0, 2.7), (1.2, 1.9), (1.7, 2.2), (1.7, 1.3), (2.1, 1.3), (1.2, 0)], (0.2, y, 4.7), "ffc42e", thick=0.1)
            for a, b in (((0.3, 0.1), (0.95, 2.5)), ((0.6, 0.1), (1.6, 2.0)), ((0.9, 0.1), (1.95, 1.25))):
                T([(0.2 + a[0], y - 0.1, 4.7 + a[1]), (0.2 + b[0], y - 0.1, 4.7 + b[1])], WOOD, 0.05)
        # la torretta con l'inventore
        L([(0, 0), (0.62, 0), (0.7, 0.55), (0, 0.55)], (-1.0, 0, 5.0), RUST, coat=0.6)
        with posed((-1.0, -0.05, 5.5), (0, -6, 0), 0.55):
            inventor("acqua", "fagiolo", L_=-0.5, legs=None, coat=RED, shirt=WHITE, right=(1.4, -0.9, 2.3, "aperta"), left=(-1.3, -0.9, 1.7, "presa"), mouth="riso", hair_="ciuffo", hc=ORANGE, gogs=GOLD, look=(-0.3, -1, 0), nose=RED)
            T([(-1.2, -1.2, 1.6, 0.13), (-2.0, -1.3, 1.9, 0.2)], GOLD, coat=0.7)
    # lo sbuffo e i gabbiani
    T([(0.05, -0.3, 5.2, 0.08), (0.05, -0.3, 5.9, 0.1)], "8ed8ff")
    for x, z in ((-0.3, 6.1), (0.4, 6.1), (0.05, 6.35)):
        S((x, -0.3, z), 0.24, "b8e8ff", coat=0.7)
    bird((-2.3, -0.8, 1.2), 0, 0.85, WHITE)
    bird((2.2, -0.8, 0.8), (0, 0, 180), 0.75, WHITE)
    return view((0.05, 0, 4.1), 50)


def card_116():
    """Trulatto del Bullone in Più: il gigante a orologeria. Batte l'ora, e anche i tetti."""
    tetto("tramonto", chimney=None)
    yield
    parts = [((0, 0.6, 3.1), (1.75, 1.1, 1.75), (0, 0, 0), 4, 4, 0.1), ((0, 0.5, 6.3), (1.35, 1.05, 1.15), (0, 0, 0), 4, 4.5)]
    bot(parts, "ferro", (0, 6.55, 2.35), "denti", 2, tubes=[[(0, 0.5, 4.6, 0.55), (0, 0.5, 5.6, 0.55)]], brows=0.15, open_=0.9, look=(0.2, -1, -0.8), iris="ff8a2c", pattern=lambda p, n: "fff4dc" if n.y < -0.4 and p.z > 5.35 and abs(p.x) < 1.1 and p.z < 7.2 else None)
    L([(0, 0), (1.3, 0), (1.45, 0.3), (0.5, 1.1), (0.15, 1.6), (0, 1.7)], (0, 0.5, 7.35), RED, coat=0.6)
    # lo sportello aperto: dentro si pedala
    C((2.1, 0.3, 2.1), (0, -0.55, 3.05), INK, b=0.05)
    for a, b in (((-1.1, 1.95), (1.1, 1.95)), ((-1.1, 4.15), (1.1, 4.15)), ((-1.1, 1.95), (-1.1, 4.15)), ((1.1, 1.95), (1.1, 4.15))):
        T([(a[0], -0.72, a[1]), (b[0], -0.72, b[1])], GOLD, 0.1, coat=0.7)
    C((0.25, 1.5, 2.1), (1.45, -1.2, 3.05), "8c9cc0", (0, 0, 28), b=0.06)
    gear((-0.62, -0.8, 3.65), 8, 0.36, n=9, color=GOLD)
    gear((0.62, -0.8, 3.75), 0, 0.28, n=8, color="38c8b0")
    with posed((0.0, -1.0, 2.05), (0, 0, 0), 0.92):
        mouse(color="f0f0ff")
        ring(0.66, (0, 0.15, 0.62), RED, 0.07)
    for q in (-1, 1):
        limb([(q * 1.7, 0.4, 4.2), (q * 2.35, -0.3, 3.4), (q * 2.2, -0.9, 4.9 if q > 0 else 2.2)], end="guanto", tip=GOLD, r=0.2, size=1.35, rot=0 if q > 0 else 180)
        limb([(q * 0.8, 0.4, 1.6), (q * 0.9, 0.0, 0.4)], end="scarpa", tip=RUST, r=0.28, size=1.7)
        S((q * 1.7, 0.3, 4.4), 0.45, RED, coat=0.6)
    # il bullone che avanza, e chi l'ha avvitato
    with posed((-1.95, -1.8, 0), (0, 0, 18), 0.52):
        inventor("limone", "pera", coat="58c04c", shirt=WHITE, right=(1.5, -0.9, 3.3, "presa"), left=(-1.4, -0.9, 1.4, "aperta"), mouth="oh", hair_="ricci", hc=RED, look=(0.7, -1, 0.8), open_=1.0, nose=RED)
        bolt((1.5, -1.2, 4.3), 14, 1.2, GOLD, 0.9)
    bird((2.3, -0.7, 0.2), (0, 0, 180), 0.8, "58b4f0")
    return view((0, 0, 4.2), 49)


def card_117():
    """Bronccotto il Prototipo: è uscito dal progetto prima che lo finissero."""
    wall("fce8c8")
    ground("d8b890")
    yield
    C((5.0, 0.2, 7.0), (0, 1.6, 4.1), BLUE, b=0.02, coat=0)
    for x in (-2.3, 2.3):
        T([(x, 1.45, 0.8), (x, 1.45, 7.4)], "bcd8ff", 0.03, seg=6, glow=1)
    for z in (0.8, 7.4):
        T([(-2.3, 1.45, z), (2.3, 1.45, z)], "bcd8ff", 0.03, seg=6, glow=1)
    # la metà ancora disegnata: solo righe bianche
    w = "ffffff"
    for pts in (((0, 6.6), (1.35, 6.6), (1.35, 4.5), (0, 4.5)), ((0, 4.1), (1.2, 4.1), (1.2, 1.9), (0, 1.9)), ((1.2, 3.7), (2.0, 4.3), (2.0, 5.3)), ((0.4, 1.9), (0.4, 1.0), (1.0, 1.0)), ((0.35, 4.5), (0.35, 4.1))):
        for u, v in zip(pts, pts[1:]):
            T([(u[0], 1.35, u[1]), (v[0], 1.35, v[1])], w, 0.055, seg=8, glow=1)
    ring(0.4, (0.68, 1.35, 5.75), w, 0.055, glow=1)
    ring(0.14, (0.68, 1.35, 5.75), w, 0.055, glow=1)
    ring(0.4, (0.6, 1.35, 3.0), w, 0.05, glow=1)
    for a in (-25, 0, 25):
        T([(2.0, 1.35, 5.3), (2.0 + math.sin(math.radians(a)) * 0.5, 1.35, 5.3 + math.cos(math.radians(a)) * 0.5)], w, 0.05, seg=8, glow=1)
    for i in range(6):
        T([(1.55, 1.35, 4.55 + i * 0.36), (1.55, 1.35, 4.72 + i * 0.36)], "9cc4ff", 0.03, seg=6, glow=1)
    # la metà che è già fuori
    bot([((-0.7, 0.35, 5.55), (0.78, 1.15, 1.1), (0, 0, 0), 4, 5.5), ((-0.62, 0.45, 3.0), (0.68, 1.05, 1.15), (0, 0, 0), 4, 5)], "rame", (-0.7, 5.75, 1.6), "denti", ((-0.7, 5.95, 0.46),), brows=0.3, open_=1.0, pupil=0.28, look=(0.9, -1, -0.1), iris="38a878", drop=0.55, gape=1.15)
    L([(0, 0), (0.3, 0), (0.3, 0.14), (0.16, 0.26), (0, 0.26)], (-1.45, 0.3, 5.4), GOLD, (0, -90, 0))
    spring((-0.8, 0.3, 6.6), (-0.95, 0.2, 7.3), 0.12, 4, STEEL, 0.04)
    S((-0.96, 0.2, 7.42), 0.19, RED, coat=0.8)
    gauge((-0.65, -0.72, 3.4), 0, 0.85, angle=50)
    for i, c in enumerate((RED, GOLD, GREEN)):
        S((-1.0 + i * 0.32, -0.7, 2.6), 0.1, c, coat=0.7)
    limb([(-1.3, 0.2, 3.5), (-2.2, -0.6, 2.9), (-1.9, -1.3, 3.9)], end="guanto", tip=GOLD, size=1.2)
    limb([(-0.6, 0.2, 2.0), (-0.75, -0.8, 1.2), (-0.7, -1.3, 0.3)], end="scarpa", tip=RED, r=0.18, size=1.3)
    # la matita che lo rincorre
    with posed((1.75, -1.2, 2.0), (0, -38, 0)):
        T([(0, 0, -0.35), (0, 0, 1.9)], "ffc42e", 0.2)
        T([(0, 0, -0.35, 0.2), (0, 0, -0.85, 0.03)], "ffe0b0")
        T([(0, 0, -0.72, 0.07), (0, 0, -0.9, 0.02)], INK)
        T([(0, 0, 1.85), (0, 0, 2.05)], STEEL, 0.21)
        T([(0, 0, 2.05), (0, 0, 2.3)], PINK, 0.2)
    lines((0, -0.3, 6.9), (60, 90, 120), 0.5, 1.0, RED, 0.06)
    return view((0, 0, 4.0), 52)


def card_118():
    """Frombagnac del Fumo Nero: la locomotiva drago. In orario non è mai stata, ma in quota sì."""
    tetto("alba", chimney=None)
    yield
    coils = [(-0.7, -0.6, 5.3, 0.95), (0.9, 0.2, 5.0, 0.85), (2.1, 0.7, 3.9, 0.78), (1.0, 0.6, 2.6, 0.72), (-0.9, 0.4, 2.3, 0.62), (-2.1, 0.3, 1.4, 0.42), (-2.6, 0.2, 0.6, 0.12)]
    bot([((-1.0, -0.8, 5.5), (1.3, 1.1, 1.15), (0, 0, 0), 4, 2.8), ((-1.15, -1.3, 4.95), (1.0, 0.95, 0.6), (0, 0, 0), 4, 3)], "verde", (-1.0, 5.85, 2.5), "gola", 2, tubes=[coils], brows=-0.35, open_=0.85, look=(0.3, -1, -0.3), iris="ffc42e", pupil=0.3, drop=0.4, gape=0.95,
        pattern=lambda p, n: GOLD if p.x > -0.1 and (math.atan2(p.z - 3.7, p.x) * 3.2) % 1 < 0.14 or p.x < -0.3 and p.z < 3.3 and (p.x * 1.4) % 1 < 0.16 else None)
    # il fumaiolo, il faro e le corna
    L([(0.34, 0), (0.34, 0.75), (0.62, 1.1), (0.62, 1.25), (0.34, 1.2), (0.34, 0)], (-0.95, -0.5, 6.4), BLACK, coat=0.6)
    ring(0.36, (-0.95, -0.5, 6.85), GOLD, 0.07, (90, 0, 0))
    for q in (-1, 1):
        T([(-1.0 + q * 0.85, -0.4, 6.3, 0.2), (-1.0 + q * 1.4, -0.3, 6.7, 0.15), (-1.0 + q * 1.35, -0.3, 7.3, 0.02)], GOLD)
    smoke([(-0.7, -0.3, 8.0, 0.4), (0.1, 0, 8.4, 0.55), (1.2, 0.2, 8.3, 0.65), (2.4, 0.4, 8.0, 0.7)], "544e70")
    # le ruote lungo il corpo
    for x, y, z, r in ((0.55, -0.85, 4.35, 0.42), (1.5, -0.4, 3.5, 0.42), (0.75, -0.35, 1.95, 0.42), (-0.5, -0.4, 1.7, 0.4)):
        ruota((x, y, z), 0, 1.0, r, RED, GOLD, 6, 0.2)
    P([(0, 0), (0.5, 1.9), (1.0, 1.1), (1.5, 1.9), (1.6, 0.9), (2.1, 1.0), (1.2, -0.1)], (0.5, 0.9, 5.5), ORANGE, thick=0.1)
    # il macchinista
    with posed((1.75, 0.1, 4.55), (0, 14, 0), 0.52):
        inventor("rosa", "zucca", L_=-0.2, legs=None, coat="3c58a8", shirt=RED, right=(1.6, -0.8, 2.8, "aperta"), left=(-1.6, -0.8, 1.5, "presa"), mouth="riso", hair_=None, baffi="8c4a34", look=(-0.6, -1, 0.1), nose=RED)
        L([(1.35, 0), (1.35, 0.35), (1.2, 0.6), (0, 0.65)], (0, -0.1, 2.55), "3c58a8")
        C((1.7, 0.7, 0.1), (0, -1.1, 2.6), INK, b=0.04)
    sparkle((-2.35, -1.7, 4.4), 0.45, 7, ORANGE)
    return view((-0.05, 0, 4.4), 48)


def card_119():
    """Rizzizilla il Prototipo: quella volta che ha funzionato. Nessuno sa come, nessuno ha preso nota."""
    palco("e86c8c", "fff4b0")
    P(star(18, 4.6, 2.2), (0, 5.0, 4.8), "fff0a0", thick=0.02, glow=1)
    yield
    with posed((0, 0.6, 1.2)):
        parts = [((0, 0, 1.5), (1.35, 1.0, 1.35), (0, 0, 0), 4, 3.4), ((0, -0.1, 3.7), (1.55, 1.15, 1.2), (0, 0, 0), 4, 3.4)]
        bot(parts, "limone", (0, 4.0, 2.75), "riso", 2, look=(0.0, -1, 0.7), open_=1.0, pupil=0.55, iris="ff8a2c", brows=0.35, shine=1.0, drop=0.42)
        for q in (-1, 1):
            limb([(q * 1.3, 0, 2.2), (q * 2.1, -0.5, 2.7), (q * 2.0, -0.8, 4.3)], GOLD, "guanto", RED, 0.15, size=1.15)
            limb([(q * 0.6, 0, 0.5), (q * 0.7, -0.2, 0.25)], GOLD, "scarpa", RED, 0.18, size=1.1)
            T([(q * 1.0, 0, 4.7, 0.09), (q * 1.35, 0, 5.4, 0.07)], GOLD)
            S((q * 1.4, 0, 5.5), 0.2, RED, coat=0.8)
        set_par.heart((0, -1.05, 1.75), 1.25, "ff4a6a")
        lampada((0, -0.1, 4.75), 0, 1.0, lit=True)
        lines((0, -0.2, 5.75), (20, 55, 90, 125, 160), 0.85, 1.25, "ff8a2c", 0.07)
    C((4.4, 2.6, 0.6), (0, 0.4, 0.3), "9c66f0", b=0.08)
    C((3.2, 2.0, 0.6), (0, 0.4, 0.9), "c89cff", b=0.08)
    P(star(5, 0.36, 0.16, None, math.pi / 2), (0, -0.7, 0.9), GOLD, thick=0.1)
    # i coriandoli
    rng = random.Random(12)
    for i in range(34):
        x, z = rng.uniform(-3.0, 3.0), rng.uniform(1.6, 8.6)
        if abs(x) > 1.9 or z > 7.6:
            C((0.2, 0.05, 0.13), (x, rng.uniform(-1.4, 0), z), (RED, "3c86f0", GREEN, PINK, "9c66f0")[i % 5], (rng.uniform(-30, 30), rng.uniform(0, 180), 0), b=0.01)
    # il pubblico, che non ci crede
    for x, sk, fo, ha, hc, sh in ((-1.95, "cielo", "uovo", "raggi", ORANGE, GREEN), (0.0, "rosa", "zucca", "chiazza", "4c3a54", WHITE), (1.95, "lime", "mela", "palla", "9c5ac8", GOLD)):
        with posed((x, -2.3, -0.75), (0, 0, x * 4), 0.55):
            inventor(sk, fo, coat=sh, shirt=WHITE, right=(1.4, -0.6, 3.4, "aperta"), left=(-1.4, -0.6, 3.4, "aperta"), legs=None, mouth="oh", hair_=ha, hc=hc, look=(-x * 0.25, -0.8, 1.0), open_=1.0, pupil=0.25, nose=RED)
    return view((0, 0, 4.1), 50)


def card_120():
    """Tazilla lo Sperimentale: tutte le invenzioni insieme. E vola! All'indietro, ma vola."""
    cielo("tramonto", clouds=((-3.6, 9.4, 1.2), (3.8, 4.4, 1.1), (-4.0, 2.0, 1.0)))
    yield
    with posed((0, 0, 1.55), (0, -10, 0), 0.98):
        inventor("viola", "zucca", coat="ffc42e", shirt=RED, pants="3c86f0", shoes="58c04c", right=(2.0, -1.0, 2.7, "aperta"), left=(-2.0, -1.0, 2.6, "aperta"), legs=((-0.75, -0.8, 0.35), (0.75, -0.8, 0.35)), mouth="gola", hair_="raggi", hc="ff5c8c", gogs="38c8b0", look=(0, -1, 0), open_=1.0, pupil=0.4, nose=ORANGE, L_=0.8, th=0.74, buttons=GOLD)
        # l'imbuto e l'elica
        funnel((0, -0.1, 4.1), 0, 1.0, "3c86f0", 0.95)
        propeller((0, -0.1, 5.8), (16, 0, 0), 1.0, 1.55, 3, RED, 20, GOLD)
        ring(1.55, (0, -0.1, 5.95), "fffcf4", 0.04, (74, 0, 0), 200, 340, glow=1)
        # le ali sono di un ombrello
        for q in (-1, 1):
            ribs = ((2.75, 4.7), (2.95, 3.3), (2.65, 2.1), (1.95, 1.1))
            edge = [p for a, b in zip(ribs, ribs[1:]) for p in (a, ((a[0] + b[0]) * 0.44, (a[1] + b[1]) * 0.44 + 0.24))] + [ribs[-1]]
            P([(q * x, z) for x, z in ((0.4, 2.0), (1.5, 4.3), *edge, (0.4, 1.3))], (0, 0.75, 0), "58d8f0", thick=0.08)
            for x, z in ribs:
                T([(q * 0.5, 0.62, 1.8), (q * x, 0.62, z)], RED, 0.06)
            # le molle ai piedi e le scarpe coi razzi
            spring((q * 0.75, -0.9, 0.2), (q * 0.95, -0.9, -0.75), 0.24, 4, STEEL, 0.06)
            D(0.36, (q * 0.97, -0.9, -0.85), RED, 0.12, rot=(0, 0, 0))
            bolt((q * 1.45, -0.2, 3.5), q * 90, 0.45, GOLD, 0.5)
        gauge((0, -0.95, 1.55), 0, 0.75, angle=20)
        lampada((1.25, -0.2, 4.0), 24, 0.6, lit=True)
        gear((-1.3, -0.5, 4.35), 10, 0.36, n=8, color="58c04c")
        T([(0.55, 0.5, 1.4), (1.2, 0.9, 1.0), (1.3, 0.9, 0.5)], RUST, 0.16)
        set_par.flame((1.3, 0.9, 0.55), (180, 0, 0), 0.62)
    smoke([(1.75, 0.8, 0.7, 0.24), (2.3, 0.9, 0.3, 0.34)], "8c88a8")
    # la freccia dice di là, lui va di qua
    duck((-2.25, -0.9, 1.0), 14, 0.75)
    set_par.arrow((2.35, -0.9, 7.4), (0, 0, 0), 0.75, GREEN)
    whoosh([(1.9, 2.9, 5.4), (2.1, 3.0, 2.2), (-3.0, -2.2, 6.0)])
    return view((0, 0, 4.1), 51)


if __name__ == "__main__":
    k.draw_cards("INV", globals())
