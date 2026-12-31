"""Le illustrazioni del set Elettrodomestici in Rivolta (#228): gli elettrodomestici, i luoghi e una funzione per ogni carta.

    uv run --no-project --with pillow blender/cards/make.py ELE <cartella> 1-30

I numeri sono quelli stampati sulle carte (da 1 a 120). `frigo(...)`, `tostapane(...)` e gli altri fanno un
elettrodomestico vivo in piedi in (0, 0, 0) che guarda -Y; ogni luogo ha il pavimento a z = 0. La scena segue
il titolo della carta. Lo stile è a pixel (136 x 190): forme grandi, contrasto forte, pochi dettagli sottili.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ink_kit as k  # noqa: E402
import monsters  # noqa: E402
import set_par as par  # noqa: E402
import set_ver as ver  # noqa: E402
from ink_kit import V, ball, box, empty, flat, lathe, tube  # noqa: E402
from monsters import INK, posed  # noqa: E402
from props import bubbles, bucket, chair, crown, notes, shades, umbrella, zeds  # noqa: E402
from set_par import MOUTHS, STEEL, WHITE, beast, block, heart, puff, view, waves, wheel, wind, wrench  # noqa: E402
from set_ver import burst, cutout, drops, flame, ladle, pot, puddle, steam  # noqa: E402

# i cinque colori del set (SPEC §7.1), più accesi, e quelli per variare: chiaro e scuro
monsters.COLORS.update({
    "menta": ("7ce6bc", "237f86"), "crema": ("fff0c4", "c98f72"), "rosso": ("f04b3e", "8f1f3c"), "arancio": ("ff9a3c", "b8452a"),
    "acciaio": ("a3b4c8", "3f4c70"), "bianco": ("f6faff", "8f9cc8"), "ghisa": ("5f6b8a", "262c48"), "limone": ("ffe04a", "c9822a"),
})
SCREEN = "c4f0ff"
DARK = "3a4058"

# facce: (u, v, raggio) attorno al centro degli occhi, in raggi d'occhio
EYES = {
    "due": ((-1.08, 0, 1), (1.08, 0, 1)), "uno": ((0, 0.1, 1.55),), "tre": ((-1.75, -0.1, 0.85), (0, 0.35, 1), (1.75, -0.1, 0.85)),
    "storti": ((-1.05, -0.1, 0.78), (0.95, 0.12, 1.3)),
}


def gadget(parts, tubes, color, e, m, sh, eyes="due", mouth="denti", right=None, left=None, more=(), foot=None, passo=None, **kw):
    """Un elettrodomestico: le parti, dove sta la faccia (e = x, z, raggio degli occhi; m = x, z, larghezza) e le spalle.
    eyes e mouth: un nome, (nome, quanto più grande) o l'elenco per `beast`. right e left (x, y, z, tipo[, spalla]) valgono
    per chi guarda. foot: (x dei fianchi, altezza dei fianchi); passo: dove poggiano i due piedi."""
    parts, tubes = list(parts), list(tubes)
    if isinstance(eyes, str) or isinstance(eyes[0], str):
        name, q = (eyes, 1) if isinstance(eyes, str) else eyes
        eyes = [(e[0] + u * e[2] * q, e[1] + v * e[2] * q, r * e[2] * q) for u, v, r in EYES[name]]
    if mouth and (isinstance(mouth, str) or len(mouth) == 2):
        name, q = (mouth, 1) if isinstance(mouth, str) else mouth
        kind, w, h = MOUTHS[name]
        mouth = (kind, m[0], m[1], w * m[2] * q, h * m[2] * q)
    hands = [(p[:3], p[3], (s * sh[0], sh[1], sh[2] + (p[4] if len(p) > 4 else 0))) for s, p in ((1, right), (-1, left)) if p]
    hands += [(p[:3], p[3], ((1 if p[0] > 0 else -1) * sh[0], sh[1], sh[2] + (p[4] if len(p) > 4 else 0))) for p in more]
    if foot:
        x, z = foot
        for s, p in zip((-1, 1), passo or ((-x, -0.25, 0), (x, -0.25, 0))):
            p = V(p)
            parts.append((p + V((0, -0.08, 0.18)), (0.36, 0.52, 0.2)))
            tubes.append([(*(p + V((0, 0.1, 0.22))), 0.2), (*((p + V((s * x, 0, z + 0.2))) / 2 + V((s * 0.05, -0.1, 0.1))), 0.2), (s * x, 0, z + 0.25, 0.23)])
    return beast(parts, tubes, color, eyes, mouth, hands, **kw)


# ---------------------------------------------------------------- pezzi

def strokes(at, angles, near, far, color="ffffff", r=0.1):
    """Come `props.strokes`, ma grosse abbastanza da restare in pixel."""
    c = V(at)
    for a in angles:
        d = V((math.cos(math.radians(a)), 0, math.sin(math.radians(a))))
        tube("lineetta", [(*(c + d * near), r), (*(c + d * far), r)], flat(color, glow=1), per=2, seg=8)


def sparks(at, size=1.0, seed=3):
    """Le scintille di un corto, grosse abbastanza da restare in pixel."""
    rng = random.Random(seed)
    for a in (150, 95, 40, 205, -25, 260):
        d = V((math.cos(math.radians(a)), 0, math.sin(math.radians(a))))
        q = rng.uniform(0.85, 1.15)
        fulmine(V(at) + d * 0.85 * size, 0.42 * size * q, 90 - a + rng.uniform(-15, 15))


def anello(at, r, thick, color, rot=(0, 0, 0), coat=0.7, parent=None):
    """Un anello rivolto verso -Y."""
    n = 32
    o = tube("anello", [(math.cos(i * math.tau / n) * r, 0, math.sin(i * math.tau / n) * r, thick) for i in range(n + 1)], flat(color, coat=coat), per=2, seg=12)
    return k.place(o, at, rot, parent)


def manopola(at, r=0.2, color=INK, rot=0):
    lathe("manopola", [(0, 0), (r, 0), (r * 0.85, 0.16), (0, 0.18)], flat(color, coat=0.6), at, (90, 0, 0), seg=24)
    box("tacca", (r * 0.28, 0.06, r * 0.9), flat(WHITE), (at[0], at[1] - 0.18, at[2]), (0, rot, 0), bevel=0.01)


def spina(at, rot=(0, 0, 0), size=1.0, color=DARK):
    """La spina: i due poli puntano a +Z."""
    t = empty(at, rot, size)
    lathe("spina", [(0, 0), (0.16, 0), (0.2, 0.12), (0.4, 0.34), (0.42, 0.7), (0, 0.72)], flat(color, coat=0.5), parent=t)
    for x in (-0.18, 0.18):
        tube("polo", [(x, 0, 0.65, 0.075), (x, 0, 1.15, 0.07)], flat("f7c23a", coat=0.9), per=2, seg=10).parent = t
    return t


def cavo(points, r=0.1, color=DARK, plug=None):
    """Un cavo per i punti; plug: la rotazione della spina in fondo."""
    tube("cavo", [(*p, r) for p in points], flat(color, coat=0.4), per=8, seg=12)
    if plug is not None:
        spina(points[-1], plug, 0.85, color)


def fetta(at, rot=(0, 0, 0), size=1.0, crust="b8692e", crumb="ffd78a", parent=None):
    """Una fetta di pane in cassetta, verso -Y."""
    t = empty(at, rot, size)
    t.parent = parent
    shape = [(-0.5, -0.6), (0.5, -0.6), (0.52, 0.2), (0.66, 0.36), (0.62, 0.58), (0.4, 0.68), (-0.4, 0.68), (-0.62, 0.58), (-0.66, 0.36), (-0.52, 0.2)]
    cutout(shape, crust, thick=0.26, parent=t)
    cutout([(x * 0.76, z * 0.78) for x, z in shape], crumb, thick=0.32, parent=t)
    return t


def fulmine(at, size=1.0, rot=0, color="ffe93a", parent=None):
    return cutout([(0.12, 1.0), (-0.45, -0.1), (-0.05, -0.1), (-0.2, -1.0), (0.48, 0.2), (0.08, 0.2), (0.45, 1.0)], color, at, (0, rot, 0), size, 0.12, glow=1, parent=parent)


def stella(at, size=1.0, color="ffe04a", rot=0, glow=1, parent=None):
    return cutout([(math.sin(i * math.pi / 5) * (0.45 if i % 2 else 1), math.cos(i * math.pi / 5) * (0.45 if i % 2 else 1)) for i in range(10)], color, at, (0, rot, 0), size, 0.12, glow=glow, parent=parent)


def calzino(at, rot=(0, 0, 0), size=1.0, color="f04b3e", band=WHITE, parent=None):
    """Un calzino a due colori, verso -Y."""
    t = empty(at, rot, size)
    t.parent = parent
    tube("calzino", [(0, 0, 0.75, 0.27), (0, 0, 0.0, 0.26), (0.1, 0, -0.35, 0.29), (0.55, 0, -0.5, 0.24)], flat(color), squash=1).parent = t
    tube("bordo", [(0, 0, 0.62, 0.31), (0, 0, 0.88, 0.31)], flat(band), per=2).parent = t
    ball("punta", (0.62, 0, -0.52), (0.22, 0.27, 0.25), flat(band)).parent = t
    return t


def libretto(at, rot=(0, 0, 0), size=1.0, cover="4a90d9", aperto=True, burnt=False):
    """Il libretto delle istruzioni, verso -Y: figure e frecce, niente parole."""
    t = empty(at, rot, size)
    if not aperto:
        box("copertina", (1.3, 0.2, 1.7), flat(cover, coat=0.4), parent=t, bevel=0.04)
        box("tondo", (0.8, 0.06, 0.8), flat(WHITE), (0, -0.1, 0.1), parent=t, bevel=0.02)
        fulmine((0, -0.17, 0.1), 0.34, color="f04b3e", parent=t)
        return t
    for s in (-1, 1):
        p = empty((s * 0.68, 0, 0), (0, 0, s * 14))
        p.parent = t
        box("copertina", (1.4, 0.06, 1.8), flat(cover, coat=0.4), (0, 0.06, 0), parent=p, bevel=0.02)
        box("pagina", (1.28, 0.08, 1.66), flat("fffaf0" if not burnt else "e8c890"), parent=p, bevel=0.02)
        for i in range(3):
            box("riga", (0.85 - 0.2 * (i % 2), 0.05, 0.1), flat("8a94b8"), (0, -0.05, -0.2 - i * 0.24), parent=p, bevel=0.01)
        if s < 0:
            box("figura", (0.6, 0.05, 0.5), flat("7ce6bc"), (0, -0.05, 0.42), parent=p, bevel=0.02)
        else:
            fulmine((0, -0.07, 0.42), 0.32, color="f04b3e", parent=p)
    return t


def candela(at, size=1.0, h=1.0, on=True):
    x, y, z = at
    lathe("candela", [(0, 0), (0.22 * size, 0), (0.22 * size, h * size), (0, h * size)], flat("fff6dc", coat=0.2), at, seg=20)
    if on:
        ball("alone", (x, y + 0.15, z + (h + 0.42) * size), (0.62 * size, 0.02, 0.7 * size), flat("a8703a", glow=1))
        tube("fiamma", [(x, y, z + (h + 0.1) * size, 0.13 * size), (x, y, z + (h + 0.3) * size, 0.18 * size), (x, y, z + (h + 0.75) * size, 0.01)], flat("ffe04a", glow=1), per=5)


def salvagente(at, rot=(0, 0, 0), r=1.0, thick=0.3, parent=None):
    """La ciambella a spicchi bianchi e rossi, verso -Y."""
    t = empty(at, rot)
    t.parent = parent
    for i in range(8):
        a = i * math.tau / 8
        tube("salvagente", [(math.cos(a + q * math.tau / 32) * r, 0, math.sin(a + q * math.tau / 32) * r, thick) for q in range(5)], flat("f04b3e" if i % 2 else WHITE, coat=0.6), per=3).parent = t
    return t


def cubetto(at, size=1.0, rot=(0, 0, 0), color="bfeaff"):
    return box("ghiaccio", (size, size, size), flat(color, coat=0.9), at, rot, bevel=0.1 * size)


def ghiaccioli(x0, x1, y, z, n=6, long=0.9, seed=1):
    rng = random.Random(seed)
    for i in range(n):
        x = x0 + (x1 - x0) * (i + 0.5) / n
        q = long * rng.uniform(0.6, 1.2)
        tube("ghiacciolo", [(x, y, z, abs(x1 - x0) / n * 0.5), (x, y, z - q * 0.5, abs(x1 - x0) / n * 0.3), (x, y, z - q, 0.01)], flat("d4f2ff", coat=0.9), per=4, seg=12)


def schiuma(spots_, color="ffffff"):
    for i, (x, y, z, r) in enumerate(spots_):
        ball("schiuma", (x, y, z), (r, r * 0.8, r * 0.9), flat(color if i % 3 else "d4ecff", coat=0.3))


def molla(a, b, r=0.22, giri=5, thick=0.055, color=STEEL):
    a, b = V(a), V(b)
    d = b - a
    side = d.cross(V((0, 1, 0))).normalized()
    up = side.cross(d).normalized()
    n = giri * 10
    tube("molla", [(*(a + d * i / n + (side * math.cos(i * math.tau / 10) + up * math.sin(i * math.tau / 10)) * r), thick) for i in range(n + 1)], flat(color, coat=0.8), per=1, seg=8)


def vite(at, rot=(0, 0, 0), size=1.0, color=STEEL):
    t = empty(at, rot, size)
    lathe("vite", [(0, 0), (0.1, 0.1), (0.13, 0.6), (0.3, 0.62), (0.3, 0.78), (0, 0.84)], flat(color, coat=0.8), parent=t, seg=16)
    return t


def cerotto(at, rot=0, size=1.0, tilt=(0, 0)):
    t = empty(at, (tilt[0], rot, tilt[1]), size)
    box("cerotto", (1.1, 0.08, 0.36), flat("f0b88a"), parent=t, bevel=0.03)
    box("garza", (0.36, 0.1, 0.37), flat("ffe0c0"), parent=t, bevel=0.02)


def bandiera(at, rot=(0, 0, 0), size=1.0, color="f04b3e", simbolo="fulmine", h=3.2):
    """La bandiera della rivolta, col fulmine."""
    t = empty(at, rot, size)
    tube("asta", [(0, 0, -0.6, 0.08), (0, 0, h, 0.08)], flat("8a5a34"), per=2).parent = t
    pts = [(0, h)] + [(0.24 * i, h + 0.12 * math.sin(i * 0.9)) for i in range(1, 9)] + [(0.24 * i, h - 1.35 + 0.12 * math.sin(i * 0.9)) for i in range(8, -1, -1)]
    cutout(pts, color, (0, -0.02, 0), thick=0.08, parent=t)
    if simbolo == "fulmine":
        fulmine((0.95, -0.1, h - 0.6), 0.5, 10, parent=t)
    return t


def cartello(at, rot=(0, 0, 0), size=1.0, simbolo="spina", color=WHITE):
    """Il cartello della protesta: solo figure."""
    t = empty(at, rot, size)
    tube("asta", [(0, 0.06, -1.6, 0.09), (0, 0.06, 0.6, 0.09)], flat("a8703a"), per=2).parent = t
    box("cartello", (1.7, 0.1, 1.25), flat(color), (0, 0, 0.6), parent=t, bevel=0.03)
    if simbolo == "spina":
        s = spina((0, -0.1, 0.15), (0, 0, 0), 0.75, "f04b3e")
        s.scale.y = 0.15
        s.parent = t
    elif simbolo == "fulmine":
        fulmine((0, -0.1, 0.6), 0.5, color="f04b3e", parent=t)
    elif simbolo == "pugno":
        for i in range(4):
            box("dito", (0.17, 0.08, 0.32), flat("f04b3e"), (-0.27 + i * 0.18, -0.08, 0.85), parent=t, bevel=0.05)
        box("pugno", (0.72, 0.08, 0.36), flat("f04b3e"), (0, -0.07, 0.55), parent=t, bevel=0.05)
        box("polso", (0.42, 0.08, 0.4), flat("f04b3e"), (0, -0.06, 0.25), parent=t, bevel=0.03)
    return t


def torcia(at, rot=(0, 0, 0), size=1.0, color="f04b3e", fascio=0):
    """La torcia elettrica, che punta a +Z."""
    t = empty(at, rot, size)
    lathe("torcia", [(0, 0), (0.2, 0), (0.2, 0.9), (0.4, 1.2), (0.4, 1.45), (0, 1.45)], flat(color, coat=0.6), parent=t)
    lathe("vetro", [(0, 1.45), (0.34, 1.45), (0.3, 1.5), (0, 1.52)], flat("fff6b0", glow=1), parent=t)
    if fascio:
        cutout([(-0.36, 1.55), (0.36, 1.55), (fascio * 0.5, 1.5 + fascio), (-fascio * 0.5, 1.5 + fascio)], "8a86a0", (0, 0.4, 0), thick=0.02, glow=1, parent=t)
    return t


def lente(at, rot=(0, 0, 0), size=1.0):
    t = empty(at, rot, size)
    anello((0, 0, 1.3), 0.62, 0.11, "f7c23a", parent=t)
    lathe("vetro", [(0, 0), (0.58, 0), (0.58, 0.05), (0, 0.05)], flat("c4f0ff", coat=0.9), (0, 0.02, 1.3), (90, 0, 0), parent=t)
    tube("manico", [(0, 0, 0.68, 0.1), (0, 0, -0.5, 0.14)], flat("8a4a2e", coat=0.5), per=2).parent = t


def tazza(at, size=1.0, color="f04b3e", dentro="6a3a24", rot=(0, 0, 0)):
    t = empty(at, rot, size)
    lathe("tazza", [(0, 0), (0.36, 0), (0.5, 0.3), (0.52, 0.8), (0.44, 0.8), (0, 0.7)], flat(color, coat=0.7), parent=t)
    lathe("dentro", [(0, 0.72), (0.46, 0.72), (0.46, 0.76), (0, 0.76)], flat(dentro, coat=0.5), parent=t)
    tube("manico", [(0.45, 0, 0.65, 0.08), (0.8, 0, 0.6, 0.08), (0.75, 0, 0.25, 0.08), (0.42, 0, 0.2, 0.08)], flat(color, coat=0.7)).parent = t
    return t


def megafono(at, rot=(0, 0, 0), size=1.0, color="f04b3e"):
    """La campana lungo +Z."""
    t = empty(at, rot, size)
    lathe("megafono", [(0, 0), (0.2, 0), (0.24, 0.5), (0.72, 1.4), (0.8, 1.42), (0.8, 1.52), (0, 1.1)], flat(color, coat=0.6), parent=t)
    lathe("bordo", [(0.76, 1.4), (0.86, 1.4), (0.86, 1.55), (0.76, 1.55), (0.76, 1.4)], flat(WHITE, coat=0.4), parent=t)
    return t


def cappello_cuoco(at, s=1.0, rot=(0, 0, 0)):
    t = empty(at, rot, s)
    lathe("fascia", [(0, 0), (0.62, 0), (0.66, 0.55), (0, 0.55)], flat("f4f8ff"), parent=t)
    for i in range(6):
        a = i * math.tau / 6
        ball("sbuffo", (math.cos(a) * 0.42, math.sin(a) * 0.42, 0.85), 0.46, flat("ffffff")).parent = t
    ball("sbuffo", (0, 0, 1.0), 0.5, flat("ffffff")).parent = t


def occhiali(at, size=1.0, color="8a4a2e", rot=(0, 0, 0), d=0.46, r=0.42):
    t = empty(at, rot, size)
    for s in (-1, 1):
        anello((s * d, 0, 0), r, 0.07, color, parent=t)
    tube("ponte", [(-0.1, 0, 0.08, 0.06), (0, -0.05, 0.14, 0.06), (0.1, 0, 0.08, 0.06)], flat(color)).parent = t


def baffi(at, size=1.0, color="6a4a3a", rot=(0, 0, 0)):
    t = empty(at, rot, size)
    for s in (-1, 1):
        tube("baffo", [(0, 0, 0, 0.12), (s * 0.4, -0.02, -0.08, 0.2), (s * 0.85, 0, 0.02, 0.13), (s * 1.1, 0, 0.3, 0.03)], flat(color)).parent = t


def pinguino(at, size=1.0, rot=0, valigia=None):
    with posed(at, (0, 0, rot), size):
        ball("corpo", (0, 0, 0.85), (0.6, 0.55, 0.85), flat("2c3454", coat=0.4))
        ball("pancia", (0, -0.2, 0.75), (0.46, 0.42, 0.7), flat("ffffff"))
        ball("testa", (0, -0.05, 1.7), (0.46, 0.44, 0.42), flat("2c3454", coat=0.4))
        for s in (-1, 1):
            ball("guancia", (s * 0.17, -0.32, 1.72), (0.2, 0.18, 0.22), flat("ffffff"))
            ball("occhio", (s * 0.15, -0.49, 1.76), 0.075, flat(INK))
            ball("ala", (s * 0.62, -0.05, 0.95), (0.14, 0.26, 0.5), flat("2c3454"), (0, s * -22, 0))
            ball("piede", (s * 0.26, -0.3, 0.08), (0.24, 0.34, 0.1), flat("ff9a2e"))
        tube("becco", [(0, -0.42, 1.6, 0.13), (0, -0.78, 1.55, 0.02)], flat("ff9a2e"), per=3)
        if valigia:
            box("valigia", (0.7, 0.3, 0.55), flat(valigia, coat=0.4), (0.95, -0.2, 0.4), bevel=0.06)
            tube("manico", [(0.78, -0.2, 0.66, 0.04), (0.95, -0.2, 0.85, 0.04), (1.12, -0.2, 0.66, 0.04)], flat(INK), seg=8)


def papera(at, size=1.0, rot=0):
    with posed(at, (0, 0, rot), size):
        ball("papera", (0, 0, 0.35), (0.6, 0.42, 0.36), flat("ffd92e", coat=0.7))
        ball("testa", (-0.32, -0.05, 0.85), 0.34, flat("ffd92e", coat=0.7))
        tube("becco", [(-0.6, -0.1, 0.82, 0.14), (-0.88, -0.12, 0.8, 0.05)], flat("ff8a2e"), per=2)
        ball("occhio", (-0.42, -0.34, 0.95), 0.08, flat(INK))
        tube("coda", [(0.45, 0, 0.45, 0.2), (0.75, 0, 0.75, 0.03)], flat("ffd92e", coat=0.7), per=3)


def pollo(at, size=1.0, color="d9822e", rot=(0, 0, 0)):
    t = empty(at, rot, size)
    c = flat(color, coat=0.5)
    ball("pollo", (0, 0, 0.45), (0.85, 0.62, 0.5), c).parent = t
    for s in (-1, 1):
        ball("coscia", (s * 0.6, -0.32, 0.35), (0.34, 0.28, 0.28), c).parent = t
        tube("osso", [(s * 0.75, -0.45, 0.5, 0.09), (s * 1.05, -0.55, 0.95, 0.08)], flat("fff6e0"), per=2).parent = t
        ball("nocca", (s * 1.07, -0.56, 1.0), 0.14, flat("fff6e0")).parent = t


def teglia(at, w=2.2, d=1.2, rot=(0, 0, 0), color="8a96b0"):
    t = empty(at, rot)
    box("teglia", (w, d, 0.14), flat(color, coat=0.7), parent=t, bevel=0.04)
    for y in (-d / 2, d / 2):
        box("bordo", (w, 0.1, 0.26), flat(color, coat=0.7), (0, y, 0.08), parent=t, bevel=0.03)
    return t


def mantello(z=3.6, w=1.7, color="f04b3e", vento=1.4, low=0.6):
    """Il mantello che si apre dietro le spalle."""
    cutout([(-w * 0.6, z), (w * 0.6, z), (w * 0.95, z - 1.2), (w * 1.15 + vento * 0.4, low + 0.5), (w * 0.8 + vento * 0.4, low), (w * 0.4, low + 0.35), (0, low), (-w * 0.4, low + 0.35), (-w * 0.8, low), (-w * 1.15, low + 0.4), (-w * 0.95, z - 1.2)], color, (0, 1.15, 0), thick=0.1)


def phonino(at, rot=(0, 0, 0), size=1.0, color="ff86ae"):
    """Un asciugacapelli senza faccia: soffia verso +X, il manico scende."""
    t = empty(at, rot, size)
    tube("phon", [(-0.5, 0, 0.75, 0.42), (0.5, 0, 0.75, 0.36)], flat(color, coat=0.6), per=2).parent = t
    tube("bocca", [(0.6, 0, 0.75, 0.3), (1.05, 0, 0.75, 0.34)], flat(DARK, coat=0.5), per=2).parent = t
    tube("manico", [(-0.35, 0, 0.5, 0.2), (-0.45, 0, -0.35, 0.18)], flat(color, coat=0.6), per=2).parent = t
    return t


def omino(at, size=1.0, color="rosa", eyes="due", mouth="oh", rot=(0, 0, 0), **kw):
    """Un elettrodomestico piccolo piccolo di contorno: una scatoletta con la faccia."""
    with posed(at, rot, size):
        return tostapane(color, eyes=eyes, mouth=mouth, pane=None, **kw)


# ---------------------------------------------------------------- gli elettrodomestici

def frigo(color="menta", h=4.3, w=2.6, d=1.9, z0=0.45, mz=0.45, handles=True, foot=True, **kw):
    s = gadget([((0, 0, z0 + h / 2), (w / 2, d / 2, h / 2), (0, 0, 0), 4, 9)], (), color, (0, z0 + h * 0.8, 0.15 * w), (0, z0 + h * mz, w), (w * 0.47, -0.15, z0 + h * 0.5),
               foot=(w * 0.27, z0) if foot else None, **kw)
    block("fuga", (0, 0, z0 + h * 0.63), (w / 2 * 1.015, d / 2 * 1.02, 0.045), flat(INK), n=9)
    if handles:
        for a, b in ((0.67, 0.78), (0.44, 0.59)):
            tube("maniglia", [(-w * 0.4, -d / 2, z0 + h * a, 0.07), (-w * 0.4, -d / 2 - 0.2, z0 + h * (a + 0.01), 0.1), (-w * 0.4, -d / 2 - 0.2, z0 + h * (b - 0.01), 0.1), (-w * 0.4, -d / 2, z0 + h * b, 0.07)], flat("e8eef8", coat=0.9), per=4)
    return s


def tostapane(color="crema", pane=0.55, crust="b8692e", crumb="ffd78a", w=3.1, d=1.8, h=2.3, z0=0.4, foot=True, **kw):
    s = gadget([((0, 0, z0 + h / 2), (w / 2, d / 2, h / 2), (0, 0, 0), 4, 4.2)], (), color, (0, z0 + h * 0.66, 0.4 * w / 3.1), (0, z0 + h * 0.3, w * 0.85), (w * 0.47, -0.15, z0 + h * 0.45),
               foot=(w * 0.26, z0) if foot else None, **kw)
    for y in (-0.34, 0.36):
        block("fessura", (0, y, z0 + h - 0.02), (w * 0.36, 0.17, 0.07), flat(INK), n=5)
        if pane is not None:
            fetta((-0.12 if y < 0 else 0.22, y, z0 + h + pane + (0.25 if y > 0 else 0)), (0, -5 if y < 0 else 7, 0), 1.05, crust, crumb)
    box("leva", (0.22, 0.34, 0.2), flat(INK, coat=0.6), (w / 2 + 0.08, 0.35, z0 + h * 0.62), bevel=0.05)
    return s


def lavatrice(color="bianco", oblo="bocca", w=3.1, d=2.2, h=3.7, z0=0.4, foot=True, acqua="5fb8f0", panni=("f04b3e", "ffe04a", "7ce6bc"), ring=STEEL, **kw):
    """oblo: "bocca" spalancato coi denti, "viso" con la faccia nel vetro, "pancia" pieno di panni."""
    y, zo = -d / 2, z0 + h * 0.37
    parts = [((0, 0, z0 + h / 2), (w / 2, d / 2, h / 2), (0, 0, 0), 4, 9)]
    e, m, pat = (0, z0 + h * 0.83, 0.39), (0, zo, w), kw.pop("pattern", None)
    if oblo == "bocca":
        kw["mouth"] = ("grande", 0, zo, 0.88, 0.82)
    elif oblo == "viso":
        parts.append(((0, y, zo + 0.1), (1.12, 0.42, 1.12)))
        e, m = (0, zo + 0.42, 0.4), (0, zo - 0.35, w * 0.62)
        base = pat
        pat = lambda p, n: acqua if math.hypot(p.x, p.z - zo - 0.1) < 1.14 and p.y < y + 0.1 else base(p, n) if base else None  # noqa: E731
    s = gadget(parts, (), color, e, m, (w * 0.47, -0.2, z0 + h * 0.5), foot=(w * 0.27, z0) if foot else None, pattern=pat, **kw)
    zr = zo + 0.1 if oblo == "viso" else zo
    anello((0, y - 0.03, zr), 1.12, 0.14, ring)
    if oblo == "pancia":
        lathe("vetro", [(0, 0.22), (0.6, 0.18), (1.06, 0), (0, 0)], flat(acqua, coat=0.9), (0, y, zr), (90, 0, 0))
        for i, c in enumerate(panni):
            a = i * math.tau / len(panni) + 0.5
            ball("panno", (math.cos(a) * 0.45, y - 0.14, zr + math.sin(a) * 0.45), (0.46, 0.14, 0.34), flat(c), (0, i * 50, 0))
    zp = z0 + h * (0.9 if oblo != "viso" else 0.88)
    manopola((w * 0.38, y - 0.02, zp), 0.2, INK, 30)
    box("cassetto", (0.5, 0.08, 0.26), flat("c8d4ec"), (-w * 0.36, y - 0.02, zp), bevel=0.03)
    return s


def aspirapolvere(color="rosso", tubo=None, bocchetta=(0, 0, 0), muso=True, r=0.56, **kw):
    """Il bidone con le ruote; tubo: i punti del tubo, che parte dalla cima e finisce nella bocchetta."""
    s = gadget([((0, 0.25, 1.55), (1.45, 1.6, 1.25), (0, 0, 0), 4, 2.7)], (), color, (0, 2.0, 0.42), (0, 1.15, 2.6), (1.2, -0.3, 1.6), **kw)
    for q in (-1, 1):
        wheel((q * 1.35, 0.55, r), r, 0.4, "ffe04a")
    if tubo:
        tube_ = [(0, 0.2, 2.75), *tubo]
        pts = k.curve([(*p, 0.2) for p in tube_], 12)
        tube("tubo", [(*p[:3], 0.25 if i % 2 else 0.19) for i, p in enumerate(pts)], flat("5f6b8a", coat=0.5), per=2, seg=14)
        spazzola(tubo[-1], bocchetta)
    return s


def spazzola(at, rot=(0, 0, 0), size=1.0):
    """La bocchetta: l'apertura larga verso -Z."""
    t = empty(at, rot, size)
    tube("collo", [(0, 0, 0.1, 0.2), (0, 0, -0.4, 0.2)], flat(DARK, coat=0.5), per=2).parent = t
    box("bocchetta", (1.5, 0.5, 0.34), flat(DARK, coat=0.5), (0, 0, -0.55), parent=t, bevel=0.1)


def frullatore(color="arancio", succo="ff5f8a", livello=0.72, z0=0.4, tappo=True, foot=True, **kw):
    """La caraffa col succo è la faccia, la base coi tasti sta sotto."""
    top = z0 + 4.15
    base = kw.pop("pattern", None)

    def pat(p, n):
        if p.z < z0 + 1.32 or abs(p.x) > 1.25 or p.y < -1.45:
            return base(p, n) if base else None
        return succo if p.z < z0 + 1.35 + 2.8 * livello + 0.09 * math.sin(p.x * 5) else "d8f4ff"
    s = gadget([((0, 0, z0 + 0.65), (1.2, 1.05, 0.66), (0, 0, 0), 4, 4, 0.12)], [[(0, 0, z0 + 1.35, 0.8), (0, 0, z0 + 2.4, 0.95), (0, 0, top - 0.25, 1.15)]], color, (0, z0 + 3.05, 0.4), (0, z0 + 2.2, 2.2),
               (1.0, -0.15, z0 + 0.95), foot=(0.6, z0) if foot else None, pattern=pat, **kw)
    if tappo:
        lathe("tappo", [(0, 0), (1.22, 0), (1.22, 0.3), (0.5, 0.36), (0.5, 0.62), (0, 0.64)], flat(DARK, coat=0.6), (0, 0, top + 0.1))
    tube("manico", [(1.05, 0.1, z0 + 3.9, 0.13), (1.75, 0.1, z0 + 3.75, 0.13), (1.65, 0.1, z0 + 2.3, 0.13), (0.95, 0.1, z0 + 2.0, 0.13)], flat("d8f4ff", coat=0.8))
    for i, c in enumerate(("fffaf0", "fffaf0", "ffe04a")):
        ball("tasto", (-0.45 + i * 0.45, -1.06, z0 + 0.62), (0.15, 0.1, 0.15), flat(c, coat=0.6))
    return s


def ventilatore(color="menta", pala="5fb8f0", h=3.75, gabbia=STEEL, pale=5, spin=12, r=1.95, foot=True, scia=False, **kw):
    """La faccia è il mozzo, le pale le fanno da criniera."""
    s = gadget([((0, -0.2, h), (1.0, 0.7, 1.0)), ((0, 0, 0.42), (1.25, 1.0, 0.3), (0, 0, 0), 4, 3)], [[(0, 0.15, 0.5, 0.3), (0, 0.2, h * 0.5, 0.26), (0, 0.15, h - 0.5, 0.36)]], color, (0, h + 0.24, 0.37), (0, h - 0.42, 1.75),
               (0.2, 0.0, h * 0.42), foot=(0.75, 0.3) if foot else None, **kw)
    for i in range(pale):
        a = math.radians(spin + i * 360 / pale)
        c = pala if isinstance(pala, str) else pala[i % len(pala)]
        ball("pala", (math.sin(a) * r * 0.62, 0.35, h + math.cos(a) * r * 0.62), (0.5, 0.07, r * 0.42), flat(c, coat=0.4), (0, math.degrees(a), 0))
    if gabbia:
        anello((0, 0.3, h), r, 0.1, gabbia)
        for i in range(8):
            a = i * math.tau / 8 + 0.2
            tube("raggio", [(math.cos(a) * 0.6, 0.55, h + math.sin(a) * 0.6, 0.035), (math.cos(a) * r, 0.42, h + math.sin(a) * r, 0.035)], flat(gabbia, coat=0.7), per=2, seg=6)
    return s


def phon(color="rosa", verso=1, z=3.3, aria=None, foot=True, bocca="3a4058", manico=True, **kw):
    """Di profilo: la bocca dell'aria va verso `verso`, il manico fa da corpo."""
    q = verso
    tubes = [[(-q * 0.35, 0.05, z - 0.4, 0.5), (-q * 0.45, 0.05, z - 1.5, 0.42), (-q * 0.4, 0.05, 0.75, 0.46)]] if manico else []
    s = gadget([((0, 0, z), (1.55, 1.0, 1.05), (0, 0, 0), 4, 2.6)], tubes, color, (-q * 0.15, z + 0.3, 0.4), (-q * 0.05, z - 0.42, 1.8), (0.5, -0.15, z - 1.35), foot=(0.42, 0.45) if foot else None, **kw)
    lathe("bocca", [(0.62, -0.3), (0.66, 0.3), (0.82, 0.85), (0.6, 0.85), (0, 0.3)], flat(bocca, coat=0.6), (q * 1.45, 0, z), (0, 90 * q, 0))
    lathe("griglia", [(0.72, 0), (0.7, 0.16), (0.5, 0.26), (0, 0.28)], flat(bocca, coat=0.6), (-q * 1.45, 0, z), (0, -90 * q, 0))
    if aria:
        for i, dz in enumerate((0.45, 0, -0.45)):
            x = q * (2.4 + 0.1 * (i % 2))
            tube("aria", [(x, -0.2, z + dz, 0.05), (x + q * 0.45, -0.2, z + dz * 1.4 + 0.12, 0.08), (x + q * 0.9, -0.2, z + dz * 1.8 - 0.05, 0.05)], flat(aria, glow=1), seg=8)
    return s


def forno(color="crema", w=3.3, d=2.2, h=3.7, z0=0.35, fuochi=True, foot=True, mouth=None, knobs="f04b3e", **kw):
    """La cucina a gas: la bocca è lo sportello."""
    s = gadget([((0, 0, z0 + h / 2), (w / 2, d / 2, h / 2), (0, 0, 0), 4, 9)], (), color, (0, z0 + h * 0.65, 0.42), (0, z0 + h * 0.28, w), (w * 0.47, -0.2, z0 + h * 0.5),
               mouth=mouth or ("grande", 0, z0 + h * 0.29, 1.15, 0.6), foot=(w * 0.28, z0) if foot else None, **kw)
    for i in range(4):
        manopola((-w * 0.33 + i * w * 0.22, -d / 2 - 0.02, z0 + h * 0.89), 0.2, knobs, i * 35)
    block("piano", (0, 0, z0 + h + 0.02), (w / 2 * 1.02, d / 2 * 1.02, 0.09), flat(DARK, coat=0.5), n=8)
    if fuochi:
        for x in (-0.8, 0.8):
            for y in (-0.5, 0.5):
                anello((x, y, z0 + h + 0.14), 0.36, 0.07, INK, (90, 0, 0))
    return s


def microonde(color="rosso", w=4.0, d=2.0, h=2.6, z0=0.4, foot=True, vetro=None, **kw):
    """La faccia è nello sportello, a destra i tasti."""
    zc = z0 + h / 2
    base = kw.pop("pattern", None)
    pat = lambda p, n: vetro if vetro and abs(p.x + 0.45) < 1.33 and abs(p.z - zc) < h * 0.38 and p.y < -d * 0.4 and n.y < -0.4 else base(p, n) if base else None  # noqa: E731
    s = gadget([((0, 0, zc), (w / 2, d / 2, h / 2), (0, 0, 0), 4, 8)], (), color, (-0.45, z0 + h * 0.64, 0.42), (-0.45, z0 + h * 0.3, 2.5), (w * 0.48, -0.2, z0 + h * 0.45), foot=(w * 0.28, z0) if foot else None, pattern=pat, **kw)
    box("pannello", (0.78, 0.1, h * 0.8), flat(DARK, coat=0.4), (w / 2 - 0.62, -d / 2 - 0.02, zc), bevel=0.04)
    box("orologio", (0.56, 0.06, 0.34), flat("7cff9a", glow=1), (w / 2 - 0.62, -d / 2 - 0.08, zc + h * 0.26), bevel=0.01)
    for i in range(6):
        ball("tasto", (w / 2 - 0.77 + (i % 2) * 0.3, -d / 2 - 0.07, zc + h * 0.07 - (i // 2) * 0.32), (0.11, 0.05, 0.11), flat("fffaf0" if i < 5 else "ff6a4a"))
    return s


def bollitore(color="rosso", z0=0.45, foot=True, vapore=False, verso=1, base=True, **kw):
    q = verso
    s = gadget([((0, 0, z0 + 1.45), (1.5, 1.3, 1.4), (0, 0, 0), 4, 2.5, 0.12)], [[(q * 1.0, 0, z0 + 1.1, 0.5), (q * 1.75, 0, z0 + 1.7, 0.36), (q * 2.15, 0, z0 + 2.5, 0.27)]], color, (0, z0 + 1.95, 0.42), (0, z0 + 1.05, 2.5),
               (1.3, -0.35, z0 + 1.2), foot=(0.7, z0) if foot else None, **kw)
    tube("manico", [(-q * 0.95, 0, z0 + 2.5, 0.16), (-q * 0.8, 0, z0 + 3.5, 0.18), (q * 0.45, 0, z0 + 3.6, 0.18), (q * 0.85, 0, z0 + 2.6, 0.16)], flat(DARK, coat=0.5))
    lathe("coperchio", [(0.85, 0), (0.75, 0.16), (0.2, 0.26), (0.24, 0.5), (0, 0.55)], flat(DARK, coat=0.6), (0, 0, z0 + 2.72))
    if base:
        lathe("piastra", [(0, 0), (1.35, 0), (1.35, 0.22), (0, 0.22)], flat(DARK, coat=0.6), (0, 0, z0 - 0.08))
    if vapore:
        steam(((q * 2.2, 0, z0 + 3.2, 0.34), (q * 2.45, 0, z0 + 4.0, 0.5)))
    return s


def moka(color="acciaio", z0=0.4, foot=True, verso=1, vapore=False, **kw):
    q = verso
    s = gadget([((0, 0, z0 + 0.8), (1.42, 1.25, 0.85), (0, 0, 0), 4, 6, 0.34), ((0, 0, z0 + 2.65), (1.0, 0.95, 1.15), (0, 0, 0), 4, 6, -0.42)], [[(q * 1.0, 0, z0 + 3.0, 0.4), (q * 1.55, 0, z0 + 3.35, 0.32), (q * 1.95, 0, z0 + 3.7, 0.16)]], color,
               (0, z0 + 3.0, 0.42), (0, z0 + 2.2, 2.1), (0.95, -0.2, z0 + 1.2), foot=(0.6, z0) if foot else None, **{"shine": 0.8, **kw})
    lathe("ghiera", [(0.8, 0), (1.16, 0), (1.16, 0.28), (0.8, 0.28), (0.8, 0)], flat(DARK, coat=0.6), (0, 0, z0 + 1.45))
    lathe("coperchio", [(1.5, 0), (1.42, 0.18), (0.3, 0.62), (0, 0.64)], flat("d4deee", coat=0.9), (0, 0, z0 + 3.8), seg=8)
    ball("pomello", (0, 0, z0 + 4.65), 0.28, flat(INK, coat=0.6))
    tube("manico", [(-q * 1.1, 0.1, z0 + 3.4, 0.17), (-q * 1.95, 0.1, z0 + 3.3, 0.2), (-q * 1.9, 0.1, z0 + 2.0, 0.2)], flat(INK, coat=0.5))
    if vapore:
        steam(((q * 1.7, 0, z0 + 4.2, 0.4), (q * 1.3, 0, z0 + 5.0, 0.5)))
    return s


def ferro(color="menta", piastra="dfe8f6", foot=True, z0=0.4, cord=True, **kw):
    """Il ferro da stiro ritto sul tallone: la faccia è la piastra, la punta sta in alto."""
    pat = lambda p, n: piastra if p.y < -0.12 and n.y < -0.35 and abs(p.x) < 1.3 and p.z > z0 + 0.25 else None  # noqa: E731
    s = gadget([((0, 0, z0 + 1.2), (1.45, 0.6, 1.2), (0, 0, 0), 4, 3), ((0, 0, z0 + 2.4), (1.18, 0.58, 1.25), (0, 0, 0), 4, 2.3), ((0, 0, z0 + 3.35), (0.62, 0.5, 0.95))], (), color, (0, z0 + 2.3, 0.4), (0, z0 + 1.3, 2.5),
               (1.3, 0.05, z0 + 1.2), foot=(0.75, z0) if foot else None, pattern=kw.pop("pattern", pat), **kw)
    for x, z in ((-0.35, 3.2), (0.35, 3.2), (0, 3.7), (-0.85, 0.75), (0.85, 0.75)):
        ball("foro", (x, -0.52 if z < 3.5 else -0.42, z0 + z), (0.11, 0.09, 0.11), flat("5f6b8a"))
    tube("manico", [(0, 0.3, z0 + 0.7, 0.25), (0, 1.35, z0 + 0.8, 0.26), (0, 1.5, z0 + 2.2, 0.25), (0, 0.4, z0 + 2.9, 0.25)], flat(DARK, coat=0.6))
    if cord:
        cavo(((0, 1.3, z0 + 0.7), (1.2, 1.5, 0.4), (2.2, 1.0, 0.15), (2.9, 0.2, 0.12)), 0.1)
    return s


def robottino(color="ghisa", bordo="7ce6bc", z=2.1, r=1.85, foot=False, **kw):
    """Il robot aspirapolvere, ritto sul fianco: il disco guarda la camera."""
    s = gadget([((0, 0, z), (r, 0.5, r), (0, 0, 0), 4, 2.6 if foot is None else 2.0)], (), color, (0, z + 0.35, 0.44), (0, z - 0.45, 2.7), (r * 0.88, 0, z - 0.2), foot=(0.8, z - r + 0.2) if foot else None, **kw)
    anello((0, 0.05, z), r * 1.0, 0.17, bordo)
    lathe("tasto", [(0, 0), (0.26, 0), (0.22, 0.12), (0, 0.13)], flat("7cff9a", glow=1), (0, -0.32, z + 1.2), (90, 0, 0))
    return s


def televisore(color="arancio", w=3.7, d=1.9, h=2.9, z0=0.65, foot=True, schermo=SCREEN, antenne=True, spento=False, **kw):
    zc = z0 + h / 2
    base = kw.pop("pattern", None)
    pat = lambda p, n: ("5f6b8a" if spento else schermo) if ((p.x + 0.38) / 1.3) ** 4 + ((p.z - zc) / 1.12) ** 4 < 1 and p.y < -d * 0.38 and n.y < -0.3 else base(p, n) if base else None  # noqa: E731
    s = gadget([((0, 0, zc), (w / 2, d / 2, h / 2), (0, 0, 0), 4, 6)], (), color, (-0.38, zc + 0.35, 0.42), (-0.38, zc - 0.48, 2.3), (w * 0.47, -0.2, zc - 0.4), foot=(w * 0.26, z0) if foot else None, pattern=pat, **kw)
    manopola((w / 2 - 0.42, -d / 2 - 0.02, zc + 0.75), 0.24, INK, 40)
    manopola((w / 2 - 0.42, -d / 2 - 0.02, zc + 0.12), 0.24, INK, -30)
    for i in range(3):
        box("griglia", (0.5, 0.06, 0.09), flat(INK), (w / 2 - 0.42, -d / 2 - 0.02, zc - 0.45 - i * 0.22), bevel=0.01)
    if antenne:
        for q in (-1, 1):
            tube("antenna", [(q * 0.12, 0.2, z0 + h - 0.05, 0.07), (q * 1.05, 0.2, z0 + h + 1.35, 0.05)], flat(STEEL, coat=0.8), per=2)
            ball("pomo", (q * 1.07, 0.2, z0 + h + 1.4), 0.15, flat("f04b3e", coat=0.7))
    return s


def radio(color="menta", w=4.0, d=1.3, h=2.3, z0=0.4, foot=True, cassa=INK, cassetta=True, **kw):
    """Lo stereo portatile: gli occhi sono gli altoparlanti."""
    zc = z0 + h / 2
    s = gadget([((0, 0, zc), (w / 2, d / 2, h / 2), (0, 0, 0), 4, 8)], (), color, (0, zc + 0.1, 0.62), (0, zc - 0.45, 1.6), (w * 0.48, 0, zc), foot=(w * 0.27, z0) if foot else None,
               eyes=((-1.22, zc + 0.05, 0.6), (1.22, zc + 0.05, 0.6)), pod=0, **kw)
    for q in (-1, 1):
        anello((q * 1.22, -d / 2 - 0.02, zc + 0.05), 0.74, 0.12, cassa)
    if cassetta:
        box("cassetta", (0.95, 0.08, 0.5), flat(SCREEN, coat=0.6), (0, -d / 2 - 0.02, zc + 0.55), bevel=0.04)
        for q in (-0.22, 0.22):
            ball("bobina", (q, -d / 2 - 0.08, zc + 0.55), (0.13, 0.05, 0.13), flat(INK))
    tube("manico", [(-1.5, 0.1, z0 + h - 0.1, 0.13), (-1.4, 0.1, z0 + h + 0.6, 0.13), (1.4, 0.1, z0 + h + 0.6, 0.13), (1.5, 0.1, z0 + h - 0.1, 0.13)], flat(DARK, coat=0.6))
    return s


def planetaria(color="arancio", z0=0.3, impasto="fff0c4", foot=True, bacinella=True, **kw):
    """L'impastatrice: la testa guarda avanti, la ciotola le sta sotto."""
    s = gadget([((0, 0.1, z0 + 0.28), (1.35, 1.6, 0.3), (0, 0, 0), 4, 4), ((0, 1.15, z0 + 1.8), (0.75, 0.5, 1.7), (0, 0, 0), 4, 3), ((0, 0.1, z0 + 3.5), (1.15, 1.6, 0.98), (0, 0, 0), 4, 2.8)], (), color, (0, z0 + 3.8, 0.4), (0, z0 + 3.05, 2.1),
               (1.0, -0.1, z0 + 3.2), foot=(0.85, z0) if foot else None, **kw)
    if bacinella:
        lathe("ciotola", [(0, 0), (0.6, 0), (0.95, 0.4), (1.15, 1.15), (1.25, 1.18), (1.25, 1.28), (1.05, 1.28), (0.8, 0.5), (0, 0.2)], flat("c8d4e8", coat=0.95), (0, -0.55, z0 + 0.55))
        ball("impasto", (0, -0.55, z0 + 1.72), (1.02, 1.02, 0.28), flat(impasto))
        tube("gancio", [(0, -0.55, z0 + 2.6, 0.16), (0, -0.55, z0 + 1.8, 0.14)], flat(STEEL, coat=0.9), per=2)
    manopola((0.0, -1.5, z0 + 0.32), 0.17, INK, 30)
    return s


def condizionatore(color="bianco", w=4.5, d=1.3, h=1.75, z=4.3, freddo=True, mouth=None, **kw):
    """Appeso al muro: la bocca è la feritoia."""
    s = gadget([((0, 0, z), (w / 2, d / 2, h / 2), (0, 0, 0), 4, 6)], (), color, (0, z + 0.28, 0.4), (0, z - 0.42, 3.2), (w * 0.46, -0.1, z - 0.2), mouth=mouth or ("grande", 0, z - 0.45, 1.5, 0.24), **kw)
    ball("spia", (w * 0.4, -d / 2, z + 0.35), (0.11, 0.08, 0.11), flat("7cff9a", glow=1))
    if freddo:
        for x in (-1.0, 0, 1.0):
            tube("freddo", [(x, -0.9, z - 1.0, 0.06), (x + 0.2, -0.95, z - 1.5, 0.09), (x - 0.1, -1.0, z - 2.0, 0.09), (x + 0.15, -1.0, z - 2.5, 0.04)], flat("e4f8ff", glow=1), seg=8)
    return s


def stufetta(color="rosso", w=3.0, d=1.3, h=3.4, z0=0.4, foot=True, accesa=True, **kw):
    """Le resistenze rosse stanno nella pancia."""
    s = gadget([((0, 0, z0 + h / 2), (w / 2, d / 2, h / 2), (0, 0, 0), 4, 5)], (), color, (0, z0 + h * 0.81, 0.4), (0, z0 + h * 0.58, w * 0.8), (w * 0.47, 0, z0 + h * 0.5), foot=(w * 0.27, z0) if foot else None, **kw)
    box("griglia", (w * 0.76, 0.14, h * 0.32), flat(INK), (0, -d / 2 - 0.0, z0 + h * 0.25), bevel=0.05)
    for i in range(3):
        z = z0 + h * (0.15 + i * 0.1)
        tube("resistenza", [(-w * 0.33, -d / 2 - 0.1, z, 0.11), (w * 0.33, -d / 2 - 0.1, z, 0.11)], flat("ff7a2e" if accesa else "6a6484", glow=1 if accesa else 0), per=2)
    return s


def boiler(color="crema", z0=0.45, foot=True, r=1.35, h=2.6, tubi=True, **kw):
    s = gadget((), [[(0, 0, z0 + r * 0.75, r), (0, 0, z0 + r + h * 0.5, r), (0, 0, z0 + r + h, r)]], color, (0, z0 + r + h * 0.88, 0.43), (0, z0 + r + h * 0.5, 2.5), (r * 0.92, -0.25, z0 + r + h * 0.35), foot=(r * 0.5, z0) if foot else None, **kw)
    lathe("manometro", [(0, 0), (0.36, 0), (0.36, 0.14), (0, 0.16)], flat(WHITE, coat=0.5), (0, -r * 0.95, z0 + 0.98), (90, 0, 0), seg=24)
    anello((0, -r * 0.95 - 0.12, z0 + 0.98), 0.36, 0.06, "f7c23a")
    tube("lancetta", [(0, -r * 0.95 - 0.18, z0 + 0.98, 0.04), (0.2, -r * 0.95 - 0.18, z0 + 1.18, 0.02)], flat("f04b3e"), per=2, seg=6)
    if tubi:
        for q in (-1, 1):
            tube("tubo", [(q * 0.5, 0.4, z0 + r + h + 0.9, 0.17), (q * 0.55, 0.4, z0 + r + h + 1.7, 0.17), (q * 1.3, 0.5, z0 + r + h + 2.0, 0.17), (q * 4.5, 0.7, z0 + r + h + 2.0, 0.17)], flat("e08a4a", coat=0.8))
    return s


def caffe(color="ghisa", w=3.3, d=2.1, z0=0.35, foot=True, versa=True, chicca="6a3a24", **kw):
    """La macchina del caffè: il beccuccio sotto il mento, la tazza sulla base."""
    s = gadget([((0, 0, z0 + 3.35), (w / 2, d / 2, 1.05), (0, 0, 0), 4, 5), ((0, 0.6, z0 + 1.6), (w * 0.44, 0.45, 1.6), (0, 0, 0), 4, 6), ((0, 0, z0 + 0.32), (w / 2, d * 0.55, 0.34), (0, 0, 0), 4, 6)], (), color, (0, z0 + 3.68, 0.41), (0, z0 + 2.93, 2.3),
               (w * 0.47, -0.15, z0 + 2.9), foot=(w * 0.28, z0) if foot else None, **kw)
    lathe("beccuccio", [(0, 0), (0.24, 0), (0.42, 0.4), (0, 0.4)], flat(STEEL, coat=0.9), (0, -0.5, z0 + 1.98))
    if versa:
        tube("caffe", [(0, -0.5, z0 + 2.0, 0.1), (0, -0.5, z0 + 1.3, 0.1)], flat(chicca), per=2)
        tazza((0, -0.5, z0 + 0.66), 0.95, "fffaf0")
    lathe("campana", [(0, 0), (0.6, 0), (0.85, 0.75), (0, 0.75)], flat("d8c0a0", coat=0.8), (0, 0.1, z0 + 4.35))
    lathe("tappo", [(0, 0), (0.92, 0), (0.92, 0.18), (0, 0.24)], flat(INK, coat=0.6), (0, 0.1, z0 + 5.08))
    return s


def piastra(color="rosso", z0=0.4, foot=True, cialda="e8a850", **kw):
    """La piastra per le cialde aperta: la faccia è nel coperchio, la cialda le fa da lingua."""
    base = kw.pop("pattern", None)
    s = gadget([((0, 0, z0 + 0.5), (1.75, 1.4, 0.45), (0, 0, 0), 4, 4), ((0, 1.0, z0 + 2.35), (1.75, 0.42, 1.65), (-10, 0, 0), 4, 4)], (), color, (0, z0 + 3.0, 0.45), (0, z0 + 2.1, 2.9), (1.62, 0.6, z0 + 2.0), foot=(1.0, z0) if foot else None, pattern=base, **kw)
    if cialda:
        box("cialda", (2.6, 1.9, 0.3), flat(cialda, coat=0.3), (0, -0.3, z0 + 1.02), bevel=0.1)
        for i in range(-2, 3):
            box("solco", (0.1, 1.8, 0.1), flat("a8602a"), (i * 0.48, -0.3, z0 + 1.17), bevel=0.01)
        for i in range(-1, 2):
            box("solco", (2.5, 0.1, 0.1), flat("a8602a"), (0, -0.3 + i * 0.5, z0 + 1.17), bevel=0.01)
    return s


def scopa(color="viola", **kw):
    """La scopa elettrica: il sacco è il corpo, il manico spunta in cima."""
    s = gadget([((0, -0.3, 0.45), (1.55, 0.75, 0.42), (0, 0, 0), 4, 3.5), ((0, 0.1, 2.6), (1.15, 0.9, 1.6), (0, 0, 0), 4, 2.4)], [[(0, 0.1, 0.5, 0.4), (0, 0.1, 1.6, 0.5)]], color, (0, 3.15, 0.41), (0, 2.25, 2.2), (0.98, -0.1, 2.3), **kw)
    tube("manico", [(0, 0.2, 4.0, 0.15), (0, 0.25, 5.5, 0.15)], flat(STEEL, coat=0.8), per=2)
    tube("presa", [(0, 0.25, 5.4, 0.2), (0.05, 0.25, 5.95, 0.22), (0.5, 0.25, 6.2, 0.2)], flat(DARK, coat=0.6))
    return s


def sbattitore(color="limone", z=4.0, fruste=True, **kw):
    """Lo sbattitore a mano: le fruste sono le gambe."""
    s = gadget([((0, 0, z), (1.45, 1.05, 1.05), (0, 0, 0), 4, 2.8)], (), color, (0, z + 0.32, 0.42), (0, z - 0.42, 2.3), (1.28, -0.1, z - 0.2), **kw)
    tube("manico", [(-0.95, 0.1, z + 0.85, 0.2), (-0.85, 0.1, z + 1.7, 0.21), (0.7, 0.1, z + 1.75, 0.21), (0.95, 0.1, z + 0.85, 0.2)], flat(DARK, coat=0.6))
    if fruste:
        steel = flat("c8d4e8", coat=0.95)
        for q in (-1, 1):
            x = q * 0.68
            tube("asta", [(x, 0, z - 0.9, 0.13), (x, 0, 2.1, 0.12)], steel, per=2)
            for r in (0.6, 0.2):
                tube("frusta", [(x, 0, 2.2, 0.07), (x - r * 0.9, 0, 1.45, 0.08), (x - r, 0, 0.65, 0.08), (x, 0, 0.1, 0.08), (x + r, 0, 0.65, 0.08), (x + r * 0.9, 0, 1.45, 0.08), (x, 0, 2.2, 0.07)], steel, per=6, seg=10)
    return s


def lampadina(color="limone", z0=0.4, foot=True, accesa=True, vite_="a3b4c8", **kw):
    pat = lambda p, n: vite_ if p.z < z0 + 1.35 and abs(p.x) < 0.95 and p.y > -0.95 and p.z > z0 + 0.1 else None  # noqa: E731
    s = gadget([((0, 0, z0 + 3.0), (1.65, 1.5, 1.6))], [[(0, 0, z0 + 0.35, 0.72), (0, 0, z0 + 1.2, 0.82), (0, 0, z0 + 1.9, 1.1)]], color, (0, z0 + 3.25, 0.46), (0, z0 + 2.3, 2.6), (0.75, -0.15, z0 + 1.0), foot=(0.45, z0) if foot else None,
               pattern=kw.pop("pattern", pat), **{"shine": 0.8, **kw})
    for i in range(3):
        anello((0, 0, z0 + 0.4 + i * 0.33), 0.82, 0.09, "6a7a98", (90 + 4, 5, 0))
    if accesa:
        strokes((0, 0.6, z0 + 3.0), range(-20, 201, 24), 2.0, 2.5, "fff6a0")
    return s


def multipresa(color="bianco", h=4.6, prese=3, z0=0.35, w=1.9, d=0.9, foot=True, lean=0, tasto="f04b3e", **kw):
    """La ciabatta in piedi: la faccia in cima, le prese in fila sulla pancia."""
    s = gadget([((0, 0, z0 + h / 2), (w / 2, d / 2, h / 2), (0, lean, 0), 4, 5)], (), color, (0, z0 + h * 0.84, 0.38), (0, z0 + h * 0.66, w * 1.15), (w * 0.47, 0, z0 + h * 0.5), foot=(w * 0.27, z0) if foot else None, **kw)
    for i in range(prese):
        presa((0, -d / 2 - 0.01, z0 + h * (0.47 - i * 0.17)), 0.34)
    if tasto:
        box("tasto", (0.6, 0.12, 0.26), flat(tasto, glow=1), (0, -d / 2 - 0.02, z0 + h * (0.47 - prese * 0.17) + 0.12), bevel=0.04)
    return s


def presa(at, r=0.4, color="c8d4ec", parent=None):
    lathe("presa", [(0, 0), (r, 0), (r * 0.92, 0.07), (0, 0.05)], flat(color, coat=0.4), at, (90, 0, 0), seg=28, parent=parent)
    for q in (-1, 1):
        ball("foro", (at[0] + q * r * 0.42, at[1] - 0.07, at[2]), (r * 0.2, 0.05, r * 0.2), flat(INK), ).parent = parent


def quadro(color="acciaio", w=3.1, d=1.1, h=4.2, z0=0.4, foot=True, levette=(1, 1, 0, 1, 1), **kw):
    """Il quadro elettrico: il salvavita e le sue levette sulla pancia (1 = su)."""
    s = gadget([((0, 0, z0 + h / 2), (w / 2, d / 2, h / 2), (0, 0, 0), 4, 9)], (), color, (0, z0 + h * 0.8, 0.43), (0, z0 + h * 0.58, w * 0.85), (w * 0.47, 0, z0 + h * 0.45), foot=(w * 0.27, z0) if foot else None, **kw)
    box("pannello", (w * 0.82, 0.12, h * 0.34), flat(DARK, coat=0.3), (0, -d / 2 - 0.02, z0 + h * 0.24), bevel=0.04)
    n = len(levette)
    for i, on in enumerate(levette):
        x, z = (i - (n - 1) / 2) * w * 0.155, z0 + h * 0.24
        box("binario", (0.3, 0.06, h * 0.25), flat("fffaf0"), (x, -d / 2 - 0.1, z), bevel=0.03)
        box("levetta", (0.24, 0.26, 0.4), flat("5fd07a" if on else "f04b3e", coat=0.6), (x, -d / 2 - 0.2, z + (0.2 if on else -0.2)), bevel=0.05)
    return s


def congelatore(color="bianco", w=4.2, d=2.2, h=2.6, z0=0.4, foot=True, coperchio=62, pieno=True, **kw):
    """Il pozzetto col coperchio alzato."""
    s = gadget([((0, 0, z0 + h / 2), (w / 2, d / 2, h / 2), (0, 0, 0), 4, 8)], (), color, (0, z0 + h * 0.66, 0.42), (0, z0 + h * 0.3, w * 0.75), (w * 0.47, -0.2, z0 + h * 0.5), foot=(w * 0.27, z0) if foot else None, **kw)
    if coperchio is not None:
        t = empty((0, d / 2 - 0.1, z0 + h + 0.05), (-coperchio, 0, 0))
        block("coperchio", (0, -d / 2, 0), (w / 2 * 1.02, d / 2, 0.17), flat("dfeaf8", coat=0.5), n=6).parent = t
    if pieno:
        for i in range(7):
            cubetto((-w * 0.38 + i * w * 0.127, -0.1 + 0.3 * (i % 2), z0 + h + 0.08), 0.62, (i * 17, i * 31, i * 23))
    return s


def lavastoviglie(color="acciaio", w=3.2, d=2.2, h=3.9, z0=0.4, foot=True, **kw):
    """La bocca è il cestello: i piatti le fanno da denti."""
    zm = z0 + h * 0.33
    s = gadget([((0, 0, z0 + h / 2), (w / 2, d / 2, h / 2), (0, 0, 0), 4, 9)], (), color, (0, z0 + h * 0.74, 0.42), (0, zm, w), (w * 0.47, -0.2, z0 + h * 0.5), mouth=("grande", 0, zm, 1.2, 0.8), foot=(w * 0.27, z0) if foot else None, **kw)
    for i, c in enumerate(("fffaf0", "7ce6bc", "fffaf0", "ffd23a")):
        lathe("piatto", [(0, 0), (0.42, 0), (0.55, 0.1), (0, 0.1)], flat(c, coat=0.7), (-0.72 + i * 0.48, -d / 2 - 0.02, zm - 0.45), (90, 0, 62), seg=28)
    for i in range(4):
        ball("tasto", (-0.6 + i * 0.4, -d / 2 - 0.02, z0 + h * 0.92), (0.13, 0.08, 0.13), flat("f04b3e" if i == 0 else WHITE))
    return s


def sveglia(color="rosso", z0=0.45, foot=True, **kw):
    """La sveglia elettrica coi campanelli."""
    zc = z0 + 1.6
    base = kw.pop("pattern", None)
    pat = lambda p, n: "fffaf0" if math.hypot(p.x, p.z - zc) < 1.32 and p.y < -0.2 and n.y < -0.3 else base(p, n) if base else None  # noqa: E731
    s = gadget([((0, 0, zc), (1.7, 0.85, 1.7))], (), color, (0, zc + 0.35, 0.46), (0, zc - 0.5, 2.4), (1.5, 0, zc - 0.2), foot=(0.85, z0) if foot else None, pattern=pat, **kw)
    for q in (-1, 1):
        t = empty((q * 0.95, 0.1, zc + 1.65), (0, q * 32, 0))
        lathe("campanello", [(0.78, 0), (0.72, 0.36), (0.36, 0.6), (0, 0.66)], flat("f7c23a", coat=0.95), parent=t)
    tube("martelletto", [(0, 0.1, zc + 1.5, 0.08), (0, 0.1, zc + 2.3, 0.08)], flat(STEEL), per=2)
    ball("martelletto", (0, 0.1, zc + 2.35), (0.26, 0.16, 0.16), flat(DARK))
    return s


def giradischi(color="viola", w=4.0, d=2.4, h=1.5, z0=0.4, foot=True, disco="f04b3e", **kw):
    """Il giradischi: il disco sta sopra, inclinato verso chi guarda."""
    s = gadget([((0, 0, z0 + h / 2), (w / 2, d / 2, h / 2), (0, 0, 0), 4, 7)], (), color, (0, z0 + h * 0.68, 0.38), (0, z0 + h * 0.28, w * 0.55), (w * 0.47, -0.1, z0 + h * 0.5), foot=(w * 0.27, z0) if foot else None, **kw)
    t = empty((-0.3, 0.1, z0 + h + 0.55), (32, 0, 0))
    lathe("vinile", [(0, 0), (1.45, 0), (1.45, 0.08), (0, 0.08)], flat(INK, coat=0.8), parent=t)
    lathe("etichetta", [(0, 0.08), (0.5, 0.08), (0.5, 0.12), (0, 0.12)], flat(disco), parent=t)
    tube("braccio", [(1.55, 0.8, z0 + h, 0.12), (1.6, 0.8, z0 + h + 1.5, 0.1), (0.8, 0.1, z0 + h + 1.0, 0.08)], flat(STEEL, coat=0.9), per=6)
    return s


# ---------------------------------------------------------------- i luoghi

# quanto è buio il luogo: 0 giorno, 0.75 notte. Le cose fatte con `F` scuriscono, la creatura resta accesa
_buio = [0.0]
NAVY = "1c2450"


def tono(color, q=None):
    q = _buio[0] if q is None else q
    a, b = (([int(c[i:i + 2], 16) for i in (0, 2, 4)]) for c in (color, NAVY))
    return "%02x%02x%02x" % tuple(round(x * (1 - q) + y * q) for x, y in zip(a, b))


def F(color, coat=0.0, glow=0.0):
    return flat(tono(color), coat, glow)


def stanza(wall="bfe3f2", floor=("dcebf2", "a9cfe2"), buio=0.0, band=None, y=4.6, tile=1.6, x=(0, 0)):
    """Una parete e il pavimento a scacchi."""
    _buio[0] = buio
    box("parete", (40, 0.3, 22), F(wall), (0, y + 0.15, 9), bevel=0.01)
    box("pavimento", (40, 24, 0.2), F(floor[0]), (0, y - 12, -0.1), bevel=0.01)
    if floor[1]:
        for i in range(-4, 5):
            for j in range(6):
                if (i + j) % 2:
                    box("mattonella", (tile, tile, 0.02), F(floor[1]), (i * tile, y - tile * (j + 0.5), 0.005), bevel=0.003)
    box("zoccolino", (40, 0.12, 0.35), F(band or "ffffff"), (0, y - 0.06, 0.17), bevel=0.03)


def finestra(at, w=1.9, h=2.1, cielo="8fd8ff", frame="ffffff", luna=False, notte=False, neve_=False):
    x, y, z = at
    box("telaio", (w + 0.3, 0.16, h + 0.3), F(frame), (x, y, z), bevel=0.04)
    box("cielo", (w, 0.1, h), flat("2c3a7a" if notte else cielo, glow=1), (x, y - 0.06, z), bevel=0.01)
    if luna:
        ball("luna", (x + w * 0.2, y - 0.1, z + h * 0.18), (0.36, 0.05, 0.36), flat("fff2a0", glow=1))
    elif not notte:
        for dx, dz, r in ((-0.3, 0.2, 0.3), (0.05, 0.3, 0.36), (0.4, 0.2, 0.26)):
            ball("nuvola", (x + dx, y - 0.1, z + dz), (r, 0.04, r * 0.7), flat("ffffff", glow=1))
    if neve_:
        rng = random.Random(3)
        for _ in range(9):
            ball("fiocco", (x + rng.uniform(-0.45, 0.45) * w, y - 0.14, z + rng.uniform(-0.45, 0.45) * h), (0.08, 0.03, 0.08), flat("ffffff", glow=1))
    box("croce", (0.12, 0.2, h), F(frame), (x, y - 0.06, z), bevel=0.02)
    box("davanzale", (w + 0.5, 0.5, 0.16), F(frame), (x, y - 0.15, z - h / 2 - 0.18), bevel=0.04)


def cucina(buio=0.0, wall="bfe3f2", mobili="79b6d6", finestra_=True, caos=1, luna=False, seed=1):
    """La cucina sottosopra: ante aperte, pentole che ballano, cassetti fuori."""
    stanza(wall, ("eef6fa", "9fcbe0"), buio)
    y = 3.7
    box("mobili", (40, 1.6, 2.5), F(mobili), (0, y + 0.1, 1.35), bevel=0.03)
    box("piano", (40, 1.9, 0.24), F("fff4dc", coat=0.3), (0, y, 2.72), bevel=0.05)
    rng = random.Random(seed)
    for i in range(-3, 4):
        x = i * 1.7 + 0.4
        out = caos and rng.random() < 0.4
        box("cassetto", (1.45, 0.1 if not out else 0.7, 0.5), F("a4d4ea"), (x, y - 0.75 - (0.3 if out else 0), 2.2), bevel=0.04)
        box("anta", (1.45, 0.1, 1.5), F("a4d4ea"), (x, y - 0.75, 1.1), (0, rng.choice((0, 0, 4)) if caos else 0, 0), bevel=0.04)
        ball("pomello", (x, y - 0.85 - (0.6 if out else 0), 2.2), 0.09, F("ffd23a"))
    for i in range(-5, 6):
        for j in range(2):
            if (i + j) % 2:
                box("piastrella", (0.95, 0.05, 0.95), F("e4f6fc"), (i * 0.98, 4.57, 3.35 + j * 0.98), bevel=0.02)
    if finestra_:
        finestra((-1.9 if seed % 2 else 1.9, 4.5, 6.6), cielo="8fd8ff", notte=buio > 0.3, luna=luna)
    s = 1 if seed % 2 else -1
    # la mensola pende da un lato
    t = empty((s * 2.0, 4.1, 6.0), (0, 7 * caos * s, 0))
    box("mensola", (2.7, 0.8, 0.16), F("ffb35a"), parent=t, bevel=0.03)
    for i, c in enumerate(("f04b3e", "ffd23a", "7ce6bc")):
        lathe("barattolo", [(0, 0), (0.32, 0), (0.32, 0.72), (0.2, 0.82), (0, 0.82)], F(c, coat=0.4), (-0.85 + i * 0.8, -0.05, 0.08), (0, caos * (i * 14 - 14), 0), seg=20, parent=t)


def lavanderia(buio=0.0, wall="d4f0e8", seed=1):
    """La lavanderia: gli oblò in fila, la corda coi panni."""
    stanza(wall, ("f4fafc", "a8dcd4"), buio)
    for i in range(-2, 3):
        x = i * 2.35 + 1.15
        box("macchina", (2.2, 1.4, 3.1), F("eef4fc", coat=0.3), (x, 3.8, 1.55), bevel=0.08)
        lathe("oblo", [(0, 0), (0.62, 0), (0.62, 0.1), (0, 0.12)], F("5f86b8", coat=0.6), (x, 3.08, 1.45), (90, 0, 0), seg=28)
        anello((x, 3.05, 1.45), 0.7, 0.09, tono(STEEL))
        box("cruscotto", (1.9, 0.08, 0.4), F("9fc4e0"), (x, 3.08, 2.7), bevel=0.03)
    tube("corda", [(-8, 3.4, 7.2, 0.04), (0, 3.4, 6.5, 0.04), (8, 3.4, 7.2, 0.04)], F("5f6b8a"), seg=6)
    for i, c in enumerate(("f04b3e", "ffd23a", "ffffff", "5fb8f0", "ff9a3c")):
        x = -3.6 + i * 1.8
        z = 6.5 + (x / 8) ** 2 * 0.7
        if (i + seed) % 2:
            cutout([(-0.62, 0), (0.62, 0), (0.95, -0.55), (0.62, -0.72), (0.55, -0.5), (0.5, -1.5), (-0.5, -1.5), (-0.55, -0.5), (-0.62, -0.72), (-0.95, -0.55)], tono(c), (x, 3.35, z), thick=0.08)
        else:
            calzino((x, 3.35, z - 0.7), size=0.85, color=tono(c), band=tono(WHITE))


def salotto(buio=0.0, wall="ffd9a8", divano="4a9ac8", quadro_=True, lampada=True, finestra_=False, luna=False, sofa=True, neve_=False):
    stanza(wall, ("d99a62", "c9854e"), buio, band="fff2dc", tile=1.9)
    if sofa:
        for z, h, y, d in ((0.85, 1.3, 3.2, 1.8), (2.1, 1.9, 3.95, 0.8)):
            box("divano", (4.8, d, h), F(divano), (0.2, y, z), bevel=0.25)
        for q in (-1, 1):
            box("bracciolo", (0.8, 2.0, 1.9), F(divano), (0.2 + q * 2.6, 3.1, 1.1), bevel=0.28)
            box("cuscino", (1.1, 0.4, 1.0), F("ffe04a" if q > 0 else "f04b3e"), (0.2 + q * 1.5, 3.0, 2.0), (0, q * 14, 0), bevel=0.2)
    if quadro_:
        box("cornice", (2.3, 0.14, 1.7), F("c9782e"), (-1.4, 4.5, 6.2), (0, 6, 0), bevel=0.04)
        box("tela", (1.9, 0.1, 1.3), F("8fd8c8"), (-1.4, 4.42, 6.2), (0, 6, 0), bevel=0.01)
        ball("sole", (-1.0, 4.36, 6.4), (0.3, 0.04, 0.3), F("ffe04a"))
        ball("colle", (-1.7, 4.36, 5.85), (0.7, 0.04, 0.34), F("3f9f7a"))
    if finestra_:
        finestra((1.7, 4.5, 6.2), 2.0, 2.2, notte=buio > 0.3, luna=luna, neve_=neve_)
    if lampada:
        tube("stelo", [(3.3, 3.7, 0, 0.07), (3.3, 3.7, 4.4, 0.07)], F("5a4460"), per=2)
        lathe("paralume", [(0.85, 0), (0.45, 1.1), (0, 1.1)], flat("ffe88a", glow=1) if buio < 0.4 else F("d8b86a"), (3.3, 3.7, 4.2))


def bagno(buio=0.0, wall="aee4e8", specchio=True, tenda=False, finestra_=False):
    stanza(wall, ("f4fcff", "8fd0dc"), buio)
    for i in range(-5, 6):
        for j in range(4):
            if (i + j) % 2:
                box("piastrella", (0.98, 0.05, 0.98), F("cdf2f4"), (i, 4.57, 0.9 + j), bevel=0.02)
    box("fascia", (40, 0.08, 0.3), F("ff9a8a"), (0, 4.55, 4.6), bevel=0.02)
    if specchio:
        lathe("specchio", [(0, 0), (1.15, 0), (1.15, 0.08), (0, 0.08)], F("e4fbff", coat=0.8), (-1.6, 4.45, 6.3), (90, 0, 0))
        anello((-1.6, 4.4, 6.3), 1.18, 0.14, tono("ffd23a"))
    if tenda:
        tube("bastone", [(0.6, 3.6, 7.4, 0.07), (8, 3.6, 7.4, 0.07)], F(STEEL), per=2)
        for i in range(8):
            tube("tenda", [(1.2 + i * 0.42, 3.6, 7.3, 0.27), (1.2 + i * 0.42, 3.6, 0.6, 0.29)], F("ff8fb0" if i % 2 else "ffffff"), per=2)
    if finestra_:
        finestra((1.8, 4.5, 6.4), 1.6, 1.7)


def vasca(at=(0, 0, 0), size=1.0, color="ffffff", w=2.6, bolle=True, seed=1):
    """La vasca coi piedini, davanti a chi fa il bagno."""
    with posed(at, size=size):
        block("vasca", (0, 0, 1.2), (w, 1.25, 0.95), flat(color, coat=0.6), n=3.2, taper=-0.12)
        tube("bordo", [(math.cos(a) * w * 1.03, math.sin(a) * 1.28, 2.05, 0.16) for a in (i * math.tau / 32 for i in range(33))], flat(color, coat=0.6), per=2)
        for q in (-1, 1):
            tube("piedino", [(q * w * 0.6, -0.7, 0.5, 0.2), (q * w * 0.68, -0.85, 0.12, 0.18)], flat("f7c23a", coat=0.8), per=3)
        if bolle:
            rng = random.Random(seed)
            for i in range(15):
                a = math.pi + i / 14 * math.pi
                r = rng.uniform(0.3, 0.5)
                ball("schiuma", (math.cos(a) * w * 0.92, math.sin(a) * 1.0, 2.2 + rng.uniform(-0.05, 0.2)), r, flat("ffffff" if i % 3 else "cdeeff", coat=0.3))


def negozio(buio=0.0, wall="ffe8b0"):
    """Il negozio di elettrodomestici: gli scaffali, i cartellini, le bandierine."""
    stanza(wall, ("f2f4fa", "c8d4e8"), buio, band="f04b3e")
    for j, z in enumerate((2.3, 4.6)):
        box("ripiano", (40, 1.3, 0.18), F("e87a3c"), (0, 3.8, z), bevel=0.03)
        for i in range(-3, 4):
            x = i * 1.75 + 0.4 * j
            c = ("7ce6bc", "f04b3e", "5fb8f0", "ffd23a", "ff8ab0")[(i + 5 + j * 2) % 5]
            if (i + j) % 3 == 0:
                box("merce", (1.25, 0.9, 1.0), F(c, coat=0.3), (x, 3.8, z + 0.6), bevel=0.15)
            elif (i + j) % 3 == 1:
                lathe("merce", [(0, 0), (0.5, 0), (0.6, 0.8), (0.3, 1.2), (0, 1.25)], F(c, coat=0.3), (x, 3.8, z + 0.1), seg=24)
            else:
                box("merce", (0.95, 0.8, 1.4), F(c, coat=0.3), (x, 3.8, z + 0.8), bevel=0.08)
            box("cartellino", (0.55, 0.05, 0.34), F("fffaf0"), (x, 3.1, z), bevel=0.02)
    for i in range(-5, 6):
        cutout([(-0.4, 0), (0.4, 0), (0, -0.8)], tono(("f04b3e", "ffffff", "5fb8f0")[i % 3]), (i * 0.95, 3.2, 7.7 + 0.03 * i * i), thick=0.06)


def officina(buio=0.0, wall="8fb4c8"):
    """Il centro assistenza: gli attrezzi al muro, il bancone, le scatole di pezzi."""
    stanza(wall, ("b8b0a8", "a49c98"), buio, band="4a5a78")
    box("pannello", (6.2, 0.12, 3.2), F("e8b878"), (0, 4.5, 5.9), bevel=0.04)
    t = [wrench((-2.0, 4.3, 5.9), (0, 12, 0), 1.0), wrench((2.3, 4.3, 6.0), (0, -160, 0), 0.9)]
    del t
    tube("martello", [(-0.9, 4.3, 5.0, 0.11), (-0.9, 4.3, 6.7, 0.11)], F("a8602e"), per=2)
    box("testa", (0.95, 0.3, 0.42), F("5f6b8a", coat=0.6), (-0.9, 4.3, 6.8), bevel=0.06)
    tube("cacciavite", [(0.2, 4.3, 6.2, 0.18), (0.2, 4.3, 7.0, 0.18)], F("f04b3e", coat=0.5), per=2)
    tube("cacciavite", [(0.2, 4.3, 5.0, 0.06), (0.2, 4.3, 6.2, 0.06)], F(STEEL), per=2)
    anello((1.2, 4.3, 6.0), 0.55, 0.1, tono(INK))
    box("bancone", (40, 1.5, 0.3), F("c98a4e"), (0, 3.7, 3.0), bevel=0.05)
    for x in (-3.4, 3.4):
        box("gamba", (0.5, 1.2, 3.0), F("9a6236"), (x, 3.8, 1.5), bevel=0.04)
    for i, (x, c) in enumerate(((-1.9, "f04b3e"), (0.1, "4a90d9"), (1.9, "ffd23a"))):
        box("cassetta", (1.6, 1.0, 1.0), F(c), (x, 3.8, 0.5), (0, 0, i * 7 - 7), bevel=0.06)


def discarica(time="tramonto", seed=2):
    """La discarica: i mucchi di elettrodomestici rotti."""
    _buio[0] = 0.5 if time == "notte" else 0
    par.outdoors(time)
    box("terra", (70, 60, 0.2), F("c9a078"), (0, 10, -0.12), bevel=0.01)
    rng = random.Random(seed)
    for side in (-1, 1):
        for i in range(17):
            row = i % 4
            x = side * (6.6 - row * 0.85 + rng.uniform(-0.5, 0.5))
            z = 0.5 + rng.uniform(0, 3.8 - row * 0.9)
            c = rng.choice(("9fd8c8", "e8dcc0", "d87a6a", "8fa4bc", "e8a870", "b8c4d8"))
            q = rng.uniform(0.9, 1.5)
            box("rottame", (q * rng.uniform(0.8, 1.3), 1.2, q), F(c, coat=0.2), (x * 0.82, 5.8 + rng.uniform(-0.7, 0.7), z), (rng.uniform(-15, 15), rng.uniform(-35, 35), rng.uniform(-20, 20)), bevel=0.1)
    for x, y in ((-3.0, 2.6), (3.2, 2.2)):
        wheel((x, y, 0.3), 0.6, 0.4, tono(STEEL), rot=(0, 80, 0))


def cantina(buio=0.45, wall="8a7a9a", ragnatele=True):
    """La cantina: mattoni, scatoloni, la lampadina nuda, le ragnatele."""
    stanza(wall, ("7a7088", "6a6078"), buio, band="5a5070")
    rng = random.Random(5)
    for _ in range(18):
        box("mattone", (0.95, 0.06, 0.4), F("a08eb0" if rng.random() < 0.5 else "756688"), (rng.uniform(-4.5, 4.5), 4.55, 0.8 + rng.randrange(15) * 0.55), bevel=0.02)
    for x, z, w, r in ((-3.2, 0.75, 1.7, 4), (-3.0, 2.15, 1.3, -8), (3.3, 0.85, 1.8, -5), (3.4, 2.4, 1.3, 9)):
        box("scatolone", (w, 1.4, w * 0.82), F("d8a468"), (x, 3.6, z), (0, 0, r), bevel=0.04)
        box("nastro", (0.26, 1.44, w * 0.84), F("f2d090"), (x, 3.58, z), (0, 0, r), bevel=0.02)
    if ragnatele:
        for q in (0.5, 1.0, 1.5):
            tube("ragnatela", [(-3.6 + q * 0.1, 4.4, 9.2 - q * 1.5, 0.03), (-3.6 + q * 0.95, 4.4, 9.2 - q * 0.95, 0.03), (-3.6 + q * 1.5, 4.4, 9.3, 0.03)], F("ffffff"), seg=6)


def balcone(time="giorno", panni=True):
    """Il balcone sul cortile: la ringhiera, i palazzi di fronte, i panni stesi."""
    par.outdoors(time)
    _buio[0] = 0.55 if time == "notte" else 0
    box("pavimento", (40, 12, 0.2), F("f0b088"), (0, -1.0, -0.1), bevel=0.01)
    rng = random.Random(4)
    for i, (x, c) in enumerate(((-5.4, "ffc890"), (-1.6, "ff9f80"), (2.2, "ffe0a0"), (6.0, "9fd8c8"))):
        h = 6.2 + (i % 2) * 1.6
        box("palazzo", (3.7, 1, h + 6), F(c), (x, 12, h / 2 - 3), bevel=0.03)
        for a in (-0.9, 0.9):
            for z in (1.4, 3.6, 5.6):
                on = rng.random() < 0.5
                box("finestra", (0.95, 0.1, 1.3), flat("ffe88a", glow=1) if on and time == "notte" else F("5f8fc0"), (x + a, 11.4, z), bevel=0.03)
    for i in range(-9, 10):
        tube("ringhiera", [(i * 0.62, 4.4, 0, 0.07), (i * 0.62, 4.4, 2.1, 0.07)], F("4a5a80"), per=2, seg=8)
    tube("corrimano", [(-10, 4.4, 2.15, 0.13), (10, 4.4, 2.15, 0.13)], F("4a5a80"), per=2)
    if panni:
        tube("corda", [(-8, 5.5, 7.6, 0.04), (0, 5.5, 7.0, 0.04), (8, 5.5, 7.6, 0.04)], F("5f6b8a"), seg=6)
        for i, c in enumerate(("ffffff", "f04b3e", "5fb8f0", "ffd23a")):
            box("panno", (1.2, 0.08, 1.5), F(c), (-3.2 + i * 2.1, 5.45, 6.35), (0, 3 * (-1) ** i, 0), bevel=0.03)


def piazza(time="giorno", folla=False, barricata=True):
    """La piazza della rivolta: i palazzi, i cartelli, la barricata di mobili."""
    par.outdoors(time)
    _buio[0] = 0.5 if time == "notte" else 0
    box("selciato", (60, 40, 0.2), F("c4bcd0"), (0, 8, -0.1), bevel=0.01)
    for i, (x, c, h) in enumerate(((-6.3, "f4b890", 8.4), (-2.6, "a8d4e8", 7.0), (1.3, "ffdc98", 7.8), (5.2, "f0a0a0", 8.8))):
        box("palazzo", (3.8, 1, h), F(c), (x, 10, h / 2), bevel=0.03)
        box("tetto", (4.0, 1.3, 0.35), F("c9603e"), (x, 9.9, h), bevel=0.05)
        for a in (-0.95, 0.95):
            for z in (2.0, 4.2, 6.2):
                box("finestra", (1.0, 0.1, 1.3), F("5f8fc0") if (i + z) % 2 < 1.4 or time != "notte" else flat("ffe88a", glow=1), (x + a, 9.4, z), bevel=0.03)
    if barricata:
        for i, (x, z, c, r) in enumerate(((-3.6, 0.8, "9fd8c8", 8), (-1.9, 0.7, "e8dcc0", -12), (0.2, 0.75, "d87a6a", 6), (2.1, 0.7, "8fa4bc", -8), (3.8, 0.9, "e8a870", 14), (-2.8, 2.1, "b8c4d8", -18), (3.0, 2.0, "f0c860", 20))):
            box("barricata", (1.8, 1.1, 1.5), F(c, coat=0.2), (x, 4.6, z), (0, r, 0), bevel=0.1)
    if folla:
        for i in range(9):
            x = -4.4 + i * 1.1
            c = ("7fb8a8", "c97a6a", "7a94bc", "d8b070")[i % 4]
            block("testa", (x, 3.0 + (i % 2) * 0.7, 0.7 + (i % 3) * 0.2), (0.5, 0.4, 0.6), F(c), n=4)


def tetti(time="notte", tetto=True):
    """Sui tetti della città."""
    par.outdoors(time)
    _buio[0] = 0.5 if time == "notte" else 0
    rng = random.Random(9)
    for i in range(11):
        h, x = rng.uniform(2.0, 5.2), -8 + i * 1.7
        box("palazzo", (1.65, 1, h + 4), F(rng.choice(("5f78b8", "7a68b0", "4f88a8"))), (x, 14, h / 2 - 2), bevel=0.02)
        for z in (0.8, 2.0, 3.2):
            if z < h - 0.7:
                box("finestra", (0.6, 0.1, 0.7), flat("ffe27a", glow=1) if rng.random() < (0.55 if time == "notte" else 0) else F("3a4a88"), (x, 13.4, z), bevel=0.01)
    if tetto:
        box("tetto", (40, 9, 0.3), F("d8704a"), (0, 0, -0.16), bevel=0.02)
        for j in range(7):
            for i in range(-5, 6):
                ball("tegola", (i * 1.1 + 0.55 * (j % 2), 4 - j * 1.1, 0.0), (0.52, 0.6, 0.1), F("e88a5a"))


def palco(color="8a3a9a", luci=("ff5f8a", "ffe04a", "5fd8ff")):
    """Il palco coi fari."""
    _buio[0] = 0
    box("fondale", (40, 0.2, 24), flat("3a2458"), (0, 6, 8), bevel=0.01)
    box("palco", (40, 14, 0.4), flat("a8603a"), (0, 0, -0.2), bevel=0.02)
    for i in range(-6, 7):
        box("asse", (0.06, 14, 0.02), flat("7a3f2a"), (i * 0.95, 0, 0.01), bevel=0.003)
    for x, a, c in ((-2.6, 20, luci[0]), (0, 0, luci[1]), (2.6, -20, luci[2])):
        cutout([(-0.3, 0), (0.3, 0), (1.7, -9.5), (-1.7, -9.5)], tono(c, 0.3), (x, 5.6 + x * 0.05, 9.0), (0, a, 0), thick=0.02, glow=1)
        box("faro", (0.8, 0.6, 0.6), flat(INK, coat=0.4), (x, 5.2, 9.0), (0, a, 0), bevel=0.08)
    for q in (-1, 1):
        for i in range(4):
            tube("sipario", [(q * (3.3 + i * 0.55), 4.6, 12, 0.36), (q * (3.3 + i * 0.55), 4.6, 0, 0.42)], flat("e2384a" if i % 2 else "b8283e"), per=2)


def mare(time="giorno", acqua="3fb0e0"):
    """In mezzo al mare."""
    par.outdoors(time)
    _buio[0] = 0
    box("mare", (80, 60, 0.4), flat(acqua, coat=0.3), (0, 0, -0.2), bevel=0.01)
    rng = random.Random(3)
    for i in range(24):
        x, y = rng.uniform(-6, 6), rng.uniform(-3, 12)
        tube("onda", [(x - 0.6, y, 0.05, 0.03), (x, y, 0.14, 0.09), (x + 0.6, y, 0.05, 0.03)], flat("d4f6ff", glow=1), seg=6)


def centrale(buio=0.35, wall="7a94b0"):
    """La sala dei contatori: quadri, cavi, spie."""
    stanza(wall, ("98a4b8", "8894ac"), buio, band="ffd23a")
    for i in range(-2, 3):
        x = i * 2.1
        box("armadio", (1.85, 0.9, 5.2), F("b8c8d8", coat=0.2), (x, 4.0, 2.6), bevel=0.06)
        lathe("contatore", [(0, 0), (0.5, 0), (0.5, 0.1), (0, 0.12)], F("f4faff", coat=0.4), (x, 3.5, 4.1), (90, 0, 0), seg=24)
        tube("lancetta", [(x, 3.36, 4.1, 0.05), (x + 0.24 * (-1) ** i, 3.36, 4.35, 0.03)], F("f04b3e"), per=2, seg=6)
        for j in range(3):
            ball("spia", (x - 0.45 + j * 0.45, 3.52, 3.1), (0.14, 0.08, 0.14), flat(("ff5a4a", "ffe04a", "6aff8a")[(i + j) % 3], glow=1))
        for j in range(3):
            box("feritoia", (1.2, 0.06, 0.12), F("4a5a78"), (x, 3.52, 1.2 + j * 0.35), bevel=0.01)
    for z, c in ((7.0, "f04b3e"), (7.5, "ffd23a"), (8.0, "4a90d9")):
        tube("cavo", [(-9, 4.2, z, 0.12), (-2, 4.2, z - 0.35, 0.12), (3, 4.2, z + 0.15, 0.12), (9, 4.2, z, 0.12)], F(c, coat=0.3))


def cielo(color="8fd8ff", nuvole=((-2.4, 7.2, 1.0), (2.6, 5.4, 1.2), (-2.2, 1.6, 1.4))):
    """In volo."""
    _buio[0] = 0
    box("cielo", (60, 0.1, 50), flat(color, glow=1), (0, 14, 5), bevel=0.01)
    for x, z, s in nuvole:
        par.cloud((x, 9, z), s)


# ---------------------------------------------------------------- le carte

def card_1():
    """Zumbizilla della Centrifuga: mille giri al minuto, un calzino al giro."""
    lavanderia()
    yield
    with posed((0, 0, 0.35), (0, 9, 0)):
        lavatrice("bianco", eyes="storti", right=(2.3, -1.3, 3.6, "aperta"), left=(-2.4, -1.2, 2.9, "aperta"), iris="f04b3e", open_=0.98, pupil=0.3)
    for x, z, r, c in ((-2.1, 5.6, 40, "f04b3e"), (0.1, 6.0, -30, "ffe04a"), (2.2, 5.7, 70, "7ce6bc"), (-2.4, 0.9, 120, "ff9a3c")):
        calzino((x, -1.4, z), (0, r, 0), 0.95, c)
    strokes((0, -0.4, 0.6), (185, 200, -5, -20), 2.0, 2.6)
    return view((0, 0, 3.1), 58)


def card_2():
    """Gnoldo del Salvavita: bagnino di turno. Non sa nuotare."""
    ver.spiaggia()
    yield
    with posed((0, 0, 0), (0, 0, 10)):
        tostapane("arancio", eyes=("due", 1.05), mouth="riso", right=(2.1, -1.4, 3.6, "presa"), left=(-2.2, -1.3, 1.3, "presa"), iris="4fa84a", pane=0.5)
        t = empty((0, 0, 0.95), (90, 0, 0))
        salvagente((0, 0, 0), (0, 0, 0), 1.75, 0.34, parent=t)
        t.scale = (1, 1, 0.75)
        t.rotation_euler = (0, 0, 0)
        for o in t.children_recursive:
            if o.type == "EMPTY":
                o.rotation_euler = (math.pi / 2, 0, 0)
    megafono((2.1, -1.7, 3.65), (20, 22, 0), 0.8, "f04b3e")
    return view((0.4, 0, 2.7), 58)


def card_3():
    """Spetotto Classe Energetica Z: si è seduto nel 1987."""
    salotto()
    yield
    with posed((0.1, 1.2, 1.2), (-8, 6, -8), 0.98):
        frigo("menta", h=4.0, w=2.9, open_=0.4, mouth="boh", right=(2.2, -1.2, 1.5, "presa"), left=(-2.3, -1.0, 2.6, "aperta"), passo=((-0.9, -1.9, 0.1), (0.9, -2.0, 0.1)), iris="8a5a3e")
    t = empty((2.35, -0.4, 2.95), (20, 0, 0))
    box("telecomando", (0.4, 0.25, 1.1), flat(INK, coat=0.4), parent=t, bevel=0.08)
    for i in range(3):
        ball("tasto", (0, -0.14, 0.3 - i * 0.28), 0.1, flat(("f04b3e", "ffe04a", "7ce6bc")[i])).parent = t
    for x, y, c in ((-2.0, -2.0, "f04b3e"), (-1.3, -2.3, "5fb8f0"), (2.0, -2.2, "ffe04a")):
        lathe("lattina", [(0, 0), (0.26, 0), (0.26, 0.75), (0, 0.75)], flat(c, coat=0.8), (x, y, 0.25), (0, 90, 20), seg=20)
    zeds((-1.7, -0.5, 6.0), 0.9)
    return view((0, 0, 3.2), 61)


def card_4():
    """Gnodorso della Presa Multipla: ha detto di sì a tutti."""
    centrale(0.3)
    yield
    multipresa("limone", h=4.9, w=2.3, d=1.1, prese=2, mouth=("urlo", 1.1), eyes="storti", right=(1.95, -1.1, 3.6, "presa"), left=(-1.95, -1.1, 3.6, "presa"), open_=0.98, pupil=0.28, tasto=None)
    for q in (-1, 1):
        cavo(((q * 3.6, 0.2, 0.8), (q * 2.2, -1.4, 0.7), (q * 0.9, -2.0, 1.2), (q * 0.25, -1.3, 1.85 if q > 0 else 2.7)), 0.14, ("f04b3e", "4a90d9")[q > 0])
        spina((q * 1.95, -1.5, 3.4), (0, q * 12, 0), 1.1, ("7ce6bc", "ff86ae")[q > 0])
        cavo(((q * 1.95, -1.5, 3.4), (q * 2.3, -1.4, 2.4), (q * 3.8, -0.6, 2.0)), 0.13, ("7ce6bc", "ff86ae")[q > 0])
    sparks((0, 0.4, 6.1), 1.0)
    sparks((-1.6, -1.6, 0.9), 0.7, 5)
    return view((0, 0, 3.1), 62)


def card_5():
    """Taneldo della Centrifuga: otto secondi in sella è il record."""
    discarica("giorno")
    yield
    with posed((0, 0, 0.7), (0, -16, 16), 0.9):
        lavatrice("rosso", oblo="viso", mouth="muso", open_=0.45, tilt=24, iris="f04b3e", right=(2.2, -1.2, 1.4, "presa"), left=(-2.2, -1.3, 2.6, "presa"), acqua="8fd8ff")
    with posed((-0.95, 0, 3.95), (0, -4, 0), 0.62):
        tostapane("limone", mouth="urlo", pane=None, foot=False, right=(1.5, -0.8, 4.0, "aperta"), left=(-1.0, -1.2, 0.1, "presa"), pupil=0.3, open_=0.98)
        ver.straw_hat((0, 0, 2.6), 1.15, (0, 8, 0))
    puff((-1.9, -0.8, 0.4), 0.9, "f4e0c4")
    puff((1.9, -0.6, 0.3), 0.8, "f4e0c4", 4)
    wind(((1.9, 2.7, 4.3), (2.0, 2.8, 3.7)))
    return view((-0.1, 0, 3.4), 62)


def card_6():
    """Frobildo lo Sbrinato: ci ha pensato da solo."""
    cucina(seed=2)
    puddle(0, -0.6, 2.4, 1.6, "8fdcff")
    yield
    frigo("bianco", mouth="riso", open_=0.45, tilt=-8, right=(2.0, -1.2, 5.0, "presa"), left=(-2.2, -1.2, 1.6, "aperta"), iris="2fa8d8")
    phonino((2.0, -1.5, 5.15), (0, 205, 0), 0.95, "f04b3e")
    ghiaccioli(-1.25, 1.25, -0.95, 2.95, 6, 0.55)
    drops(((-0.8, -1.5, 1.9), (0.6, -1.5, 1.5), (1.5, -1.3, 2.3), (-1.6, -1.2, 3.4)), 0.17, "6fd0ff")
    return view((0.1, 0, 3.1), 62)


def card_7():
    """Talagnac del Libretto Perso: indizi: nessuno. Sospettati: il gatto."""
    salotto(wall="c8e8b8", divano="e87a5a")
    yield
    for i, (x, y) in enumerate(((-2.2, -2.0), (-1.5, -2.6), (-0.6, -2.1), (0.2, -2.7), (1.1, -2.3))):
        ball("impronta", (x, y, 0.02), (0.2, 0.16, 0.03), flat("5a3a2e"))
    with posed((0, 0.2, 0), (0, 5, -12)):
        lavatrice("menta", mouth="oh", eyes="storti", oblo="pancia", right=(2.2, -1.5, 2.2, "presa"), left=(-2.2, -1.2, 1.7, "presa"), look=(0.4, -1, -0.2), pupil=0.34, iris="8a5a3e")
        ball("bocca", (0, -1.12, 2.85), (0.26, 0.08, 0.16), flat("5a1428"))
    lente((2.15, -2.0, 2.6), (0, 8, 0), 1.35)
    return view((0.1, 0, 2.9), 62)


def card_8():
    """Patmbaffo del Black-out: lui, proprio lui, ha paura del buio."""
    cucina(0.72, seed=2, luna=True)
    yield
    lampadina("acciaio", mouth=("storta", 0, 2.65, 0.7, 0.2), accesa=False, vite_="6a7a98", right=(2.0, -1.4, 2.3, "presa"), left=(-1.0, -1.6, 1.35, "presa"), open_=0.98, pupil=0.24, iris="2f8fd0", look=(0.5, -1, 0))
    candela((2.05, -1.75, 2.3), 1.25, 0.9)
    lathe("piattino", [(0, 0), (0.6, 0), (0.7, 0.14), (0, 0.1)], flat("f7c23a", coat=0.8), (2.05, -1.75, 2.18))
    drops(((-1.3, -1.5, 4.6), (-1.6, -1.4, 3.7)), 0.16)
    return view((0.1, 0, 2.9), 63)


def card_9():
    """Truneffo della Centrifuga: la ricetta diceva "mescolare". Non diceva quando smettere."""
    cucina(seed=3)
    yield
    with posed((0, 0, 0), (0, -7, 0)):
        planetaria("rosso", eyes="storti", mouth="urlo", right=(2.3, -1.0, 4.6, "aperta"), left=(-2.3, -1.0, 4.2, "aperta"), open_=0.98, pupil=0.26, iris="7ce6bc")
    dough = flat("fff0c4")
    for a, d, r in ((160, 2.2, 0.34), (200, 2.0, 0.26), (20, 2.1, 0.32), (-20, 2.0, 0.24), (118, 3.7, 0.26), (72, 3.8, 0.28)):
        q = math.radians(a)
        p = (math.cos(q) * d, -1.6, 2.2 + math.sin(q) * d)
        ball("schizzo", p, (r, r * 0.6, r), dough)
        tube("schizzo", [(*p, r * 0.6), (p[0] * 0.72, -1.6, 2.2 + (p[2] - 2.2) * 0.72, 0.03)], dough)

    return view((0, 0, 3.1), 62)


def card_10():
    """Tanelauro del Salvavita: scatta. Per qualsiasi cosa."""
    centrale(0.2)
    yield
    with posed((0, 0, 0.55), (0, 6, 0)):
        quadro("rosso", eyes=("due", 1.1), mouth="urlo", levette=(1, 0, 1, 0, 1), right=(2.3, -1.2, 4.3, "aperta"), left=(-2.2, -1.2, 4.6, "aperta"), open_=0.98, pupil=0.26, passo=((-1.2, -0.3, 0.0), (1.2, -0.3, 0.1)), iris="ffe04a")
    sparks((-0.1, 0.8, 6.2), 1.1)
    strokes((0, -0.5, 0.35), (190, 205, -10, -25), 1.7, 2.3, "ffe93a")
    return view((0, 0, 3.1), 61)


def card_11():
    """Trubibrax del Black-out: "e poi... la bolletta era TRIPLA"."""
    cantina(0.62)
    yield
    with posed((0, 0.6, 0.1)):
        frigo("viola", mouth=("urlo", 1.05), right=(0.75, -1.9, 0.75, "presa"), left=(-2.2, -1.2, 3.5, "aperta"), open_=0.6, tilt=20, iris="ffe04a", pupil=0.3)
    torcia((0.35, -1.9, 0.2), (0, -6, 0), 1.0, "f04b3e")
    for x, c, r in ((-1.6, "limone", 150), (1.75, "menta", 200)):
        with posed((x, -1.9, 0), (0, 0, r - 180), 0.44):
            tostapane(c, mouth="oh", pane=None, right=(0.7, -1.4, 0.95, "presa"), left=(-0.7, -1.4, 0.95, "presa"), open_=0.98, pupil=0.24, look=(-0.2 if x > 0 else 0.2, -1, 0.3))
    return view((0, 0, 2.9), 62)


def card_12():
    """Cicnocchio della Centrifuga: il tappo era facoltativo."""
    cucina(seed=5, wall="ffd9a8", mobili="e8a060")
    yield
    with posed((0, 0, 0), (0, 6, 0)):
        frullatore("menta", "ff8a2e", 0.95, tappo=False, mouth="gola", right=(2.2, -1.2, 2.8, "aperta"), left=(-2.2, -1.2, 3.0, "aperta"), pupil=0.28, open_=0.98)
        for i in range(8):
            a = i * math.tau / 8
            tube("schizzo", [(math.cos(a) * 0.5, 0, 4.5, 0.36), (math.cos(a) * 1.0, 0, 5.3, 0.22), (math.cos(a) * 1.7, -0.3, 5.6 + 0.3 * math.sin(i * 2), 0.14)], flat("ff8a2e", coat=0.6))
    for x, z, c, r in ((-2.1, 5.9, "f04b3e", 0.42), (2.2, 5.0, "ffe04a", 0.4), (0.3, 6.7, "8f63ea", 0.36), (-2.3, 4.3, "ff8a2e", 0.38)):
        ball("frutto", (x, -1.2, z), r, flat(c, coat=0.7))
        ball("foglia", (x + 0.2, -1.25, z + r), (0.24, 0.08, 0.12), flat("3f9f4a"), (0, -30, 0))
    return view((0, 0, 3.4), 61)


def card_13():
    """Sgrazzignac della Presa Multipla: è una ciabatta. In una ciabatta."""
    salotto(sofa=False, wall="f4c0c8")
    yield
    with posed((0, 0, 0), (0, -5, 14)):
        multipresa("bianco", h=4.9, w=2.0, prese=2, z0=0.5, foot=False, mouth="riso", right=(2.0, -1.2, 3.6, "aperta"), left=(-2.0, -1.2, 2.9, "aperta"), open_=0.7, iris="8f63ea")
        ball("suola", (0, -0.5, 0.25), (1.7, 2.6, 0.26), flat("fff0c4"))
        block("tomaia", (0, -1.35, 0.85), (1.65, 1.4, 0.75), flat("4a90d9"), n=2.6)
        for i in range(3):
            box("riga", (0.3, 1.0, 0.1), flat("f04b3e"), (-0.7 + i * 0.7, -1.9, 1.38), (32, 0, 0), bevel=0.03)
        ball("pompon", (0, -2.35, 1.35), 0.42, flat("ffe04a"))
    return view((0, 0, 2.9), 62)


def card_14():
    """Blabidorso lo Sbrinato: protezione cinquanta, durata mezz'ora."""
    balcone()
    puddle(0, -1.0, 2.6, 1.3, "8fdcff")
    yield
    with posed((0, 0.2, 0.0), (0, 0, 10), 0.95):
        congelatore("menta", coperchio=None, mouth="riso", open_=0.32, right=(2.0, -1.5, 3.0, "presa"), left=(-2.4, -1.4, 0.9, "aperta"), iris="8a5a3e")
        shades((0, -1.35, 2.72), 1.0, (-24, 0, 0))
    lathe("bicchiere", [(0, 0), (0.26, 0), (0.4, 0.9), (0, 0.85)], flat("ff8a2e", coat=0.9), (1.85, -1.75, 2.9), (0, 8, 0))
    tube("cannuccia", [(1.95, -1.8, 3.7, 0.07), (2.1, -1.8, 4.3, 0.07)], flat("f04b3e"), per=2)
    umbrella((-0.9, 0.9, 4.6), (0, -10, 0), "ffe04a", 1.9)
    ball("sole", (2.3, 5, 6.9), 0.9, flat("fff08a", glow=1))
    return view((0, 0, 3.0), 57)


def card_15():
    """Cicccodorso del Salvavita: forno, phon e lavatrice insieme? Provare per credere."""
    centrale(0.35)
    box("cassa", (1.4, 0.6, 2.6), flat("ffd23a", coat=0.3), (-2.0, 1.6, 4.9), bevel=0.08)
    tube("leva", [(-2.0, 1.2, 5.0, 0.16), (-2.0, 0.0, 4.4, 0.16)], flat(STEEL, coat=0.8), per=2)
    yield
    with posed((0.2, 0, 0), (0, -6, 0), 0.92):
        microonde("ghisa", mouth="denti", eyes="storti", right=(2.3, -1.2, 1.4, "aperta"), left=(-2.1, -0.6, 4.6, "presa"), open_=0.98, pupil=0.22, iris="ffe04a", vetro="8fa0c8")
        for i in range(7):
            a = math.radians(40 + i * 17)
            tube("capello", [(math.cos(a) * 0.9, 0, 2.7, 0.13), (math.cos(a) * 1.5, -0.1, 2.9 + math.sin(a) * 1.0, 0.1), (math.cos(a) * 1.6, -0.1, 3.0 + math.sin(a) * 1.5, 0.03)], flat("ffe04a"))
    puff((1.6, 0.5, 4.8), 0.8, "8a8aa8")
    puff((0.9, 0.6, 5.8), 0.6, "a4a4c0", 4)
    sparks((-2.0, -0.6, 5.6), 0.9)
    return view((0, 0, 3.0), 62)


def card_16():
    """Sgrabidorso del Salvavita: il quartiere dorme tranquillo. Al buio."""
    tetti(tetto=False)
    box("strada", (60, 16, 0.2), F("5a5f8a"), (0, 2, -0.1), bevel=0.01)
    yield
    with posed((-0.6, -0.2, 1.3), (0, 24, 8), 0.86):
        mantello(3.8, 1.8, "ffe04a", 1.2, -0.6)
        quadro("rosso", mouth="riso", levette=(1, 1, 1), right=(1.7, -1.2, 5.8, "presa"), left=(-2.1, -1.1, 1.6, "presa"), open_=0.6, tilt=14, iris="2f8fd0", passo=((-0.9, 0.2, -0.5), (0.7, 0.2, -0.9)))
    wind(((-2.6, -1.7, 1.2), (-2.2, -1.1, 0.5), (-2.8, -2.1, 1.9)))
    return view((0.2, 0, 3.3), 62)


def card_17():
    """Cicbipone del Libretto Perso: l'ha trovato. In finlandese, e al contrario."""
    salotto(wall="a8dce8", divano="f0a04a", quadro_=False)
    yield
    with posed((0, 0.1, 0.35)):
        televisore("viola", mouth="boh", eyes=("storti", 0.95), right=(1.75, -1.7, 0.9, "presa"), left=(-1.75, -1.7, 0.9, "presa"), look=(0, -1, -0.45), iris="4fa84a", open_=0.8)
    libretto((0, -2.0, 0.72), (12, 180, 0), 1.05, "f04b3e")
    return view((0, 0, 2.8), 62)


def card_18():
    """Froccobrax del Black-out: il coniglio è venuto bene. L'elefante meno."""
    stanza("ffe0a0", ("a8764e", "986644"), 0.25)
    ball("luce", (0.9, 4.4, 5.9), (2.9, 0.05, 2.7), flat("ffe8a0", glow=1))
    rabbit = [(-0.9, -1.2), (0.7, -1.2), (0.8, -0.2), (0.4, 0.4), (0.75, 1.7), (0.45, 1.9), (0.1, 0.7), (0.0, 0.7), (-0.05, 2.0), (-0.4, 1.9), (-0.45, 0.6), (-1.1, 0.2), (-1.2, -0.3), (-0.7, -0.6)]
    cutout(rabbit, "4a3560", (1.0, 4.3, 5.7), size=1.0, thick=0.04, glow=1)
    yield
    with posed((-0.4, 0, 0), (0, -4, 8), 0.88):
        sveglia("viola", mouth="riso", open_=0.7, right=(2.1, -1.2, 3.6, "punta"), left=(-2.0, -1.4, 1.2, "aperta"), look=(0.7, -1, 0.6), iris="f04b3e")
    candela((2.0, -1.4, 0), 1.3, 0.9)
    return view((0, 0, 3.2), 62)


def card_19():
    """Rinezilla Fuori Garanzia: scaduta ieri. Si è rotto oggi."""
    officina()
    yield
    with posed((0, 0, 0), (0, -5, 10)):
        frigo("crema", mouth="muso", eyes="storti", handles=False, right=(2.0, -1.4, 2.3, "presa"), left=(-2.0, -1.3, 1.0, "aperta"), open_=0.55, iris="6a8f4a")
        molla((0.5, -0.1, 4.7), (1.0, -0.3, 5.9), 0.28, 4, 0.075)
        ball("pomo", (1.05, -0.3, 6.0), 0.22, flat("f04b3e", coat=0.7))
        cerotto((-0.75, -1.02, 4.55), -25, 0.85)
        cerotto((0.55, -1.02, 1.3), 30, 1.05)
        cerotto((0.55, -1.05, 1.3), -40, 1.05)
        tube("maniglia", [(-1.05, -1.1, 2.4, 0.1), (-1.25, -1.2, 1.9, 0.1), (-1.0, -1.25, 1.45, 0.1)], flat("e8eef8", coat=0.8))
    wrench((2.05, -1.8, 2.4), (0, -20, 0), 1.1)
    vite((-1.9, -2.2, 0.1), (0, 80, 30), 0.9)
    vite((-1.2, -2.5, 0.1), (0, 95, -40), 0.9)
    return view((0, 0, 3.1), 62)


def girasole(at, s=1.0, turn=0, gamba=2.6):
    x, y, z = at
    tube("gambo", [(x, y, z, 0.1 * s), (x + 0.1, y, z + gamba * 0.5, 0.1 * s), (x, y, z + gamba, 0.09 * s)], flat("3f9f4a"))
    for q in (-1, 1):
        ball("foglia", (x + q * 0.4 * s, y, z + gamba * 0.45), (0.42 * s, 0.08, 0.2 * s), flat("4fb85a"), (0, -q * 30, 0))
    t = empty((x, y - 0.1, z + gamba), (0, 0, turn), s)
    for i in range(11):
        a = i * math.tau / 11
        ball("petalo", (math.cos(a) * 0.66, 0, math.sin(a) * 0.66), (0.32, 0.08, 0.17), flat("ffb52e"), (0, -math.degrees(a), 0)).parent = t
    ball("cuore", (0, -0.05, 0), (0.46, 0.16, 0.46), flat("6a3a24")).parent = t


def card_20():
    """Cicfoldo Classe Energetica Z: i girasoli non hanno più dubbi."""
    par.outdoors("tramonto")
    box("prato", (60, 40, 0.2), flat("8fbf5a"), (0, 8, -0.1), bevel=0.01)
    yield
    ball("alone", (0, 2.4, 3.7), (3.0, 0.1, 3.0), flat("fff2a0", glow=1))
    with posed((0, 0, 0.1), (0, 0, 0), 0.95):
        lampadina("limone", mouth="riso", open_=0.6, right=(1.9, -1.0, 2.1, "aperta"), left=(-1.9, -1.0, 2.1, "aperta"), iris="ff7a2e", accesa=False)
    strokes((0, 0.6, 3.5), range(-15, 196, 21), 2.05, 2.75, "ff9a2e", 0.13)
    for x, y, s, t, g in ((-2.2, -1.4, 0.9, 50, 1.5), (2.2, -1.4, 0.9, -50, 1.4), (-1.35, -2.3, 0.75, 35, 0.75), (1.35, -2.3, 0.75, -35, 0.7)):
        girasole((x, y, 0), s, t, g)
    drops(((-1.75, -1.2, 5.0), (1.75, -1.2, 4.9)), 0.17)
    return view((0, 0, 3.1), 62)


def card_21():
    """Grutobrax del Salvavita: a novanta gradi si sta benissimo."""
    mare()
    cutout([(-0.6, 0), (0.5, 0), (0.35, 0.5), (0.25, 1.1), (-0.25, 0.6)], "5f6b8a", (2.5, 4.5, 0.1), size=1.2, thick=0.14)
    cutout([(-0.6, 0), (0.5, 0), (0.35, 0.5), (0.25, 1.1), (-0.25, 0.6)], "5f6b8a", (-2.9, 6.5, 0.1), size=1.0, thick=0.14)
    yield
    with posed((0, 0.2, -1.0), (0, 9, 10)):
        lavatrice("crema", oblo="viso", mouth="riso", foot=False, right=(2.2, -1.1, 4.0, "aperta"), left=(-2.2, -1.4, 1.9, "aperta"), open_=0.75, iris="f04b3e", z0=1.5)
    for i in range(12):
        a = i * math.tau / 12
        tube("salvagente", [(math.cos(a + q * math.tau / 48) * 2.25, 0.1 + math.sin(a + q * math.tau / 48) * 1.75, 0.42, 0.44) for q in range(5)], flat("f04b3e" if i % 2 else WHITE, coat=0.6), per=3)
    papera((2.0, -2.4, 0.0), 0.9)
    return view((0, 0, 2.7), 60)


def card_22():
    """Tambapone del Libretto Perso: avanzano tre viti e un piede."""
    officina(wall="a8c8a8")
    yield
    with posed((0, 0, 6.35), (0, 180, 0)):
        ventilatore("arancio", ("7ce6bc", "f04b3e", "ffe04a", "5fb8f0", "ff86ae"), h=3.75, mouth="boh", right=(-2.0, -1.3, 5.9, "aperta"), left=(2.0, -1.3, 5.9, "aperta"), open_=0.8, iris="4fa84a", foot=True)
    for x, y, r in ((-1.0, -2.4, 40), (0.2, -2.6, -20), (1.2, -2.3, 70)):
        vite((x, y, 0.12), (0, 88, r), 1.0, "f7c23a")
    libretto((-2.3, 0.6, 0.12), (-80, 0, 20), 0.7, "f04b3e", False)
    return view((0, 0, 3.0), 60)


def card_23():
    """Trufobrax Classe Energetica Z: scalda il giardino. Tutto."""
    ver.neve()
    puddle(0, -0.7, 2.6, 1.6, "6fc8f0")
    yield
    with posed((-0.65, 0, 0), (0, 0, 8)):
        stufetta("arancio", mouth="riso", open_=0.55, right=(1.9, -1.2, 2.0, "aperta"), left=(-2.0, -1.2, 3.4, "aperta"), iris="8a3a2e")
    with posed((1.6, -1.5, -0.1), (0, 14, 0), 1.0):
        ver.snowman((0, 0, -0.35), 0.95, hat=False)
        bucket((0.2, 0, 2.55), (0, 16, 0), 0.75, "4a90d9")
        ball("bocca", (0.0, -0.42, 1.65), (0.13, 0.06, 0.17), flat(INK))
    drops(((1.1, -2.2, 1.6), (2.0, -2.2, 1.2), (2.1, -2.2, 2.3)), 0.15)
    for x in (-1.2, -0.35, 0.5):
        tube("calore", [(x, -1.0, 4.1, 0.05), (x + 0.2, -1.0, 4.6, 0.1), (x - 0.1, -1.0, 5.1, 0.1), (x + 0.1, -1.0, 5.6, 0.04)], flat("ff7a2e", glow=1))
    return view((0.1, 0, 2.8), 58)


def card_24():
    """Tagagnac del Libretto Perso: è in fondo alla pila. Come sempre."""
    cantina(0.4)
    yield
    for i, (c, x, r) in enumerate((("f04b3e", 0.1, 5), ("4a90d9", -0.1, -8), ("ffe04a", 0.05, 10), ("7ce6bc", -0.05, -4))):
        box("libretto", (3.2, 2.2, 0.36), flat(c, coat=0.3), (x, 0, 0.19 + i * 0.38), (0, 0, r), bevel=0.05)
        box("pagine", (3.1, 2.24, 0.2), flat("fff6e0"), (x, -0.02, 0.19 + i * 0.38), (0, 0, r), bevel=0.02)
    with posed((0, 0, 1.5), (0, 3, -6), 0.88):
        frullatore("limone", "8fd04a", 0.6, mouth="muso", foot=False, z0=0, right=(1.6, -1.7, 1.2, "presa"), left=(-2.0, -1.2, 3.4, "presa"), look=(0.3, -1, -0.5), open_=0.6, iris="8a5a3e")
    torcia((-1.95, -1.3, 4.6), (0, 130, 0), 0.9, "f04b3e")
    libretto((1.3, -2.1, 2.5), (8, -6, 0), 0.72, "ff86ae")
    return view((0, 0, 3.1), 61)


def card_25():
    """Plonezilla del Libretto Perso: l'ha mangiato a pagina uno."""
    salotto(wall="ffc8a0", divano="6a9ad8")
    yield
    with posed((-0.2, 0.3, 0), (0, 0, 8)):
        aspirapolvere("menta", ((0.4, 0.5, 3.7), (1.6, 0.0, 4.4), (2.3, -1.0, 3.6)), mouth="oh", muso=True, open_=0.98, pupil=0.3, look=(0.6, -1, 0.4), left=(-2.1, -1.4, 1.0, "aperta"), right=(1.9, -1.5, 1.0, "aperta"), iris="ff7a2e")
        box("foglio", (0.9, 0.08, 1.2), flat(WHITE), (0.3, -1.65, 0.6), (-18, 14, 0), bevel=0.02)
        for i in range(3):
            box("riga", (0.6, 0.1, 0.09), flat("8a94b8"), (0.3, -1.7 - i * 0.06, 0.75 - i * 0.22), (-18, 14, 0), bevel=0.01)
    libretto((2.0, -1.4, 2.0), (0, 14, 0), 0.9, "f04b3e", False)
    for x, z, r in ((1.2, 5.6, 20), (-1.3, 5.2, -30), (0.0, 6.2, 50)):
        box("foglio", (0.7, 0.05, 0.9), flat(WHITE), (x, -0.8, z), (10, r, 0), bevel=0.02)
        box("figura", (0.4, 0.07, 0.3), flat("7ce6bc"), (x, -0.83, z), (10, r, 0), bevel=0.01)
    return view((0.1, 0, 3.0), 62)


def card_26():
    """Mormbazilla il Rumoroso: pulisce solo tra le due e le tre di notte."""
    salotto(0.55, sofa=False, finestra_=True, luna=True, quadro_=True)
    yield
    burst((0, 1.6, 2.6), 3.0, "f04b3e", 13)
    with posed((0, -0.6, 0), (0, 0, 0), 1.12):
        aspirapolvere("viola", ((-0.4, 0.5, 3.4), (-1.7, 0.2, 3.3), (-2.1, -0.6, 1.4)), mouth=("gola", 0.95), open_=0.7, tilt=16, iris="ffe04a", right=(2.1, -1.0, 3.0, "presa"))
    waves((1.6, -1.6, 4.4), 45, 2, 0.4, 0.42, 0.6, thick=0.11)
    waves((-1.3, -1.6, 5.0), 130, 2, 0.3, 0.42, 0.6, thick=0.11)
    return view((0, 0, 2.8), 62)


def card_27():
    """Bronnebrax il Rumoroso: il pubblico chiede il bis. Di silenzio."""
    palco()
    yield
    with posed((0, 0, 0), (0, 5, 0)):
        frullatore("rosso", "ffd23a", 0.8, mouth=("gola", 1.0), open_="dorme", right=(2.3, -1.2, 3.8, "aperta"), left=(-0.9, -1.7, 1.2, "aperta"))
        for q in (-1, 1):
            tube("papillon", [(0, -1.3, 1.72, 0.1), (q * 0.45, -1.35, 1.75, 0.27)], flat(INK), per=3)
    notes(((-2.4, -1.2, 5.0, -10), (-1.6, -1.2, 6.1, 10), (1.4, -1.2, 6.0, -8)), "ffffff")
    for x, y, r in ((-2.0, -2.0, 25), (1.9, -2.2, -40)):
        lathe("calice", [(0.4, 0.75), (0.42, 0.3), (0.06, 0.0), (0.06, -0.45), (0.3, -0.5), (0, -0.52)], flat("d8f4ff", coat=0.9), (x, y, 0.6), (0, r, 0), seg=20)
        strokes((x, y - 0.1, 1.2), (60, 90, 120), 0.25, 0.6)
    return view((0, 0, 3.1), 61)


def card_28():
    """Sgragagnac del Black-out: atmosfera romantica, riscaldamento incluso."""
    salotto(0.68, sofa=False, wall="d87a8a", lampada=False)
    yield
    with posed((-0.9, 0.3, 0), (0, 0, 14), 0.9):
        stufetta("rosso", mouth="riso", open_=0.42, right=(1.8, -1.5, 2.3, "presa"), left=(-1.7, -1.2, 2.0, "aperta"), iris="8a3a2e", look=(0.7, -1, -0.1))
    lathe("tavolo", [(0, 1.5), (1.35, 1.5), (1.4, 0.9), (1.25, 0.86), (0.2, 0.9), (0.2, 0), (0, 0)], flat("fffaf0"), (1.2, -1.9, 0), seg=32)
    candela((0.75, -1.9, 1.5), 1.0, 0.7)
    with posed((1.95, -0.9, 1.5), (0, 0, -18), 0.5):
        tostapane("rosa", mouth="riso", open_=0.6, right=None, left=None, look=(-0.7, -1, 0.2), z0=0, foot=False)
    for x, z, s in ((0.5, 5.3, 0.9), (1.5, 6.0, 0.7), (-0.4, 6.1, 0.55)):
        heart((x, -0.8, z), s)
    return view((0.3, 0, 2.9), 58)


def card_29():
    """Rizzibrax Classe Energetica Z: guarda se stesso finché non si addormenta."""
    salotto(0.5, quadro_=False, finestra_=True, luna=True)
    yield
    with posed((-0.1, 0.4, 0.1), (0, -9, 0), 1.0):
        televisore("arancio", mouth="oh", open_="dorme", right=(2.2, -1.3, 0.8, "aperta"), left=(-2.0, -1.4, 0.9, "aperta"), antenne=False, schermo="8fb8f0")
        tube("berretto", [(-0.6, 0, 3.6, 0.95), (0.1, 0, 4.3, 0.62), (1.0, -0.2, 4.4, 0.4), (1.7, -0.4, 3.6, 0.16)], flat("4a90d9"))
        anello((-0.6, 0, 3.55), 0.98, 0.24, "fffaf0", (86, 0, 0), 0)
        ball("pompon", (1.72, -0.45, 3.3), 0.32, flat("fffaf0"))
    zeds((-2.0, -1.2, 4.6), 1.15)
    return view((0, 0, 2.9), 62)


def card_30():
    """Bunelauro della Centrifuga: voleva solo fare un po' d'aria."""
    cielo()
    for x, h, c in ((-3.2, 2.2, "f4b890"), (-1.4, 1.4, "a8d4e8"), (0.6, 1.8, "ffdc98"), (2.6, 2.4, "f0a0a0")):
        box("palazzo", (1.6, 1, h + 3), flat(c), (x, 8, h / 2 - 2.6), bevel=0.03)
    yield
    with posed((0, 0, 0.6), (0, 14, 6), 0.95):
        ventilatore("rosso", pale=0, gabbia=None, h=3.4, mouth="urlo", right=(1.9, -1.0, 2.2, "aperta"), left=(-1.9, -1.0, 3.3, "aperta"), pupil=0.27, open_=0.98)
        tube("albero", [(0, 0, 4.2, 0.12), (0, 0, 4.9, 0.12)], flat(STEEL, coat=0.8), per=2)
        for i in range(4):
            a = i * math.tau / 4 + 0.35
            ball("pala", (math.cos(a) * 1.35, math.sin(a) * 1.35, 4.95), (1.3, 0.34, 0.07), flat("5fb8f0" if i % 2 else "ffe04a", coat=0.4), (0, 0, math.degrees(a)))
        ball("mozzo", (0, 0, 5.0), 0.26, flat(DARK, coat=0.5))
        tube("sciarpa", [(math.cos(a) * 0.55, math.sin(a) * 0.5, 2.45, 0.2) for a in (i * math.tau / 12 for i in range(13))], flat("ffe04a"), per=3)
        tube("sciarpa", [(-0.4, 0.3, 2.4, 0.18), (-1.3, 0.4, 2.6, 0.24), (-2.2, 0.4, 2.2, 0.2)], flat("ffe04a"), squash=0.5)
    par.cloud((-1.9, 3, 0.4), 0.8)
    return view((0, 0, 3.5), 60)


def card_31():
    """Frogazilla del Black-out: non è stato lui. Ha solo assaggiato."""
    piazza("notte", barricata=False)
    yield
    with posed((0, 0.2, 0), (0, 0, -8)):
        aspirapolvere("arancio", mouth=("denti", 1.15), open_=0.7, tilt=-14, look=(0.5, -1, 0.5), iris="4fa84a", right=(2.0, -1.4, 2.9, "aperta"), left=(-2.0, -1.4, 2.9, "aperta"))
    for q in (-1, 1):
        cavo(((q * 0.78, -1.75, 0.95), (q * 1.4, -2.2, 0.8), (q * 2.2, -2.0, 0.2), (q * 4.5, -1.0, 0.2)), 0.2, INK)
        for i in range(3):
            tube("filo", [(q * 0.82, -1.8, 0.95, 0.07), (q * 0.58, -2.0, 0.95 + (i - 1) * 0.22, 0.05)], flat(("ff8a2e", "ffe04a", "ff8a2e")[i]), per=2)
    for q in (-1, 1):
        fulmine((q * 1.75, -2.2, 1.55), 0.4, q * 20)
        fulmine((q * 1.0, -2.3, 0.2), 0.36, q * 60)
    puff((0.6, 0, 4.2), 0.7, "8a8aa8")
    puff((0.9, 0, 5.1), 0.5, "a4a4c0", 3)
    return view((0, 0, 2.7), 60)


def card_32():
    """Mortto lo Sbrinato: esce quando l'acqua è fredda. Quindi subito."""
    bagno(tenda=True)
    yield
    with posed((0, 0.1, 0.9), (0, -4, 0), 0.95):
        frigo("menta", mouth="riso", open_=0.35, foot=False, handles=True, right=(1.9, -1.5, 1.9, "presa"), left=(-1.9, -1.4, 4.4, "aperta"), iris="ff7a2e", mz=0.47)
        ball("cuffia", (0, 0, 4.85), (1.35, 1.0, 0.5), flat("ff86ae", coat=0.5))
        for i in range(9):
            ball("pizzo", (-1.3 + i * 0.325, -0.85, 4.72), 0.2, flat("ffd0e0"))
    vasca((0, 0, 0), 0.98)
    papera((1.4, -1.5, 2.15), 0.62)
    return view((0, 0, 3.0), 59)


def card_33():
    """Riccopone Fuori Garanzia: "è caduto da solo", dicono sempre."""
    negozio()
    yield
    with posed((0, 0, 0.35), (0, -8, 0), 0.94):
        televisore("rosso", mouth="muso", open_=0.6, tilt=-16, right=(2.0, -0.9, 1.6, "presa"), left=(-2.0, -0.9, 1.3, "presa"), iris="8a5a3e", passo=((-0.9, -0.3, 0.0), (0.95, -0.6, 0.2)))
        crack = [(0.0, 0.0), (0.35, 0.25), (0.25, 0.5), (0.75, 0.75), (0.45, 0.42), (0.6, 0.2), (0.15, -0.12)]
        cutout(crack, INK, (-0.35, -1.0, 2.35), (0, 0, 0), 0.95, thick=0.06)
        cerotto((0.95, -1.0, 3.2), 35, 0.8)
        cerotto((-1.2, -1.0, 1.15), -30, 0.8)
    wood = flat("c98a4e", coat=0.3)
    for q in (-1, 1):
        for d in (-0.16, 0.16):
            tube("stampella", [(q * 1.95 + d, -1.35, 2.6, 0.08), (q * 2.05, -1.35, 0.05, 0.09)], wood, per=2)
        tube("appoggio", [(q * 1.65, -1.35, 2.7, 0.16), (q * 2.25, -1.35, 2.7, 0.16)], flat("f0b88a"), per=2)
    return view((0, 0, 2.8), 59)


def card_34():
    """Tabibrax del Salvavita: il paziente è tostato, ma stabile."""
    stanza("d8f0f4", ("ffffff", "b8dce4"), 0, band="f04b3e")
    box("croce", (0.6, 0.1, 1.8), F("f04b3e"), (-1.7, 4.5, 6.2), bevel=0.03)
    box("croce", (1.8, 0.1, 0.6), F("f04b3e"), (-1.7, 4.48, 6.2), bevel=0.03)
    finestra((1.7, 4.5, 6.2), 1.7, 1.9)
    yield
    with posed((-0.75, 0.5, 0), (0, 0, 12), 0.98):
        ferro("menta", mouth="riso", open_=0.75, cord=False, right=(1.5, -1.5, 2.9, "aperta"), left=(-1.8, -1.2, 1.4, "aperta"), look=(0.35, -1, -0.3), iris="8a5a3e")
        lathe("cuffia", [(0.62, 0), (0.66, 0.4), (0.3, 0.62), (0, 0.66)], flat("ffffff"), (0, 0, 4.3))
        box("croce", (0.14, 0.08, 0.42), flat("f04b3e"), (0, -0.68, 4.55), bevel=0.01)
        box("croce", (0.42, 0.08, 0.14), flat("f04b3e"), (0, -0.68, 4.55), bevel=0.01)
    box("letto", (3.0, 1.8, 0.7), flat("ffffff"), (1.0, -1.9, 0.75), bevel=0.15)
    box("coperta", (1.7, 1.86, 0.74), flat("5fb8f0"), (1.65, -1.92, 0.78), bevel=0.16)
    with posed((0.65, -2.0, 1.15), (0, -14, 10), 0.46):
        tostapane("crema", mouth="oh", pane=None, foot=False, z0=0, open_="dorme")
        cerotto((0.7, -0.95, 1.95), 30, 1.0)
        tube("termometro", [(0.2, -1.0, 0.6, 0.1), (1.5, -1.3, 1.0, 0.1)], flat("ffffff"), per=2)
        ball("mercurio", (1.5, -1.3, 1.0), 0.2, flat("f04b3e", coat=0.8))
    tube("stetoscopio", [(-1.5, -0.4, 1.3, 0.09), (-1.1, -1.4, 0.75, 0.09), (0.2, -1.9, 0.85, 0.09), (1.05, -2.6, 1.5, 0.09)], flat(INK))
    lathe("disco", [(0, 0), (0.26, 0), (0.26, 0.14), (0, 0.14)], flat(STEEL, coat=0.9), (1.05, -2.62, 1.55), (75, 0, 0))
    return view((0.1, 0, 2.8), 60)


def card_35():
    """Gnofognac del Black-out: conosce la casa a memoria. Quella di prima."""
    salotto(0.7, sofa=False, wall="b8c8e0")
    yield
    with posed((-0.35, 0, 0.1), (0, -12, 10)):
        robottino("rosso", "ffe04a", mouth="oh", eyes="storti", foot=True, open_=0.9, pupil=0.24, iris="2f8fd0", right=(2.0, -0.7, 3.4, "aperta"), left=(-1.95, -1.3, 1.3, "aperta"))
        ball("bernoccolo", (0.75, -0.1, 3.95), (0.42, 0.36, 0.5), flat("ff9ab0", coat=0.6))
        cerotto((0.75, -0.48, 4.0), 30, 0.55)
    for i in range(5):
        a = i * math.tau / 5
        stella((-0.1 + math.cos(a) * 1.75, -0.9 + math.sin(a) * 0.6, 5.4 + math.sin(a) * 0.45), 0.34, rot=i * 20)
    tube("palo", [(2.35, -0.3, 0, 0.13), (2.2, -0.3, 6.8, 0.13)], flat("8a5a7a", coat=0.4), per=2)
    lathe("base", [(0, 0), (0.7, 0), (0.6, 0.18), (0, 0.2)], flat("8a5a7a", coat=0.4), (2.35, -0.3, 0))
    strokes((1.75, -1.0, 3.5), (20, 60, 100, -20), 0.25, 0.7)
    return view((-0.05, 0, 3.0), 57)


def card_36():
    """Froruffo lo Sbrinato: sta sudando. È gennaio."""
    salotto(sofa=False, lampada=False, wall="f4b8a8", quadro_=False, finestra_=False)
    puddle(0.0, -0.8, 2.0, 1.0, "8fdcff")
    yield
    with posed((0, 1.2, 0.4), (0, 7, 0)):
        condizionatore("menta", freddo=False, mouth=("broncio", 0, 3.95, 0.7, 0.16), open_=0.55, tilt=-20, iris="2f8fd0", w=4.3, h=1.95, right=(1.9, -1.8, 2.2, "aperta"), left=(-1.9, -1.8, 2.3, "aperta"))
    for x, c, r in ((-1.45, "f04b3e", -4), (0.1, "ffe04a", 3), (1.5, "4a90d9", 6)):
        bucket((x, -0.8, 0), (0, r, 0), 1.35, c)
        ball("acqua", (x, -0.8, 1.05), (0.66, 0.6, 0.14), flat("8fdcff", coat=0.8))
    drops(((-1.45, -0.9, 2.0), (-1.4, -0.9, 3.0), (0.1, -0.9, 1.7), (0.1, -0.9, 2.7), (1.5, -0.9, 2.1), (1.5, -0.9, 1.4)), 0.2, "5fc8ff")
    return view((0, 0, 3.0), 60)


def card_37():
    """Ploccomino il Rumoroso: la batteria è infinita. Purtroppo."""
    piazza("tramonto", barricata=False)
    yield
    with posed((0, 0, 0.35), (0, 13, 0)):
        radio("rosa", mouth=("riso", 1.2), open_=0.7, right=(2.2, -0.9, 3.9, "punta"), left=(-2.2, -1.0, 0.9, "aperta"), iris="8f63ea", passo=((-1.0, -0.3, 0.05), (1.5, -0.8, 0.7)), h=2.6)
    notes(((-2.0, -1.0, 4.9, -12), (-0.4, -1.0, 5.7, 8), (1.0, -1.0, 5.2, 16)))

    waves((-1.9, -0.8, 2.2), 185, 2, 0.5, 0.35, 0.6, thick=0.11)
    return view((0, 0, 2.9), 59)


def card_38():
    """Zummbadorso del Salvavita: quanti ne servono per cambiarlo? Uno, ma coraggioso."""
    par.outdoors("tramonto")
    _buio[0] = 0
    box("prato", (60, 40, 0.2), flat("8fbf5a"), (0, 8, -0.1), bevel=0.01)
    for x, h in ((-4.5, 2.4), (4.2, 3.0)):
        box("casa", (3, 1, h), flat("f4c8a0"), (x, 11, h / 2), bevel=0.03)
        cutout([(-1.9, 0), (1.9, 0), (0, 1.4)], "c9603e", (x, 10.8, h), thick=1.4)
    for q in (-1, 1):
        tube("linea", [(q * 0.2, 0.6, 6.0 + 0.2 * q, 0.06), (q * 3, 0.6, 5.5, 0.06), (q * 7, 0.6, 5.9, 0.06)], flat(INK))
    yield
    tube("palo", [(0.95, 0.4, 0, 0.26), (0.95, 0.4, 7.0, 0.22)], flat("9a6236"), per=2)
    box("traversa", (3.4, 0.3, 0.3), flat("9a6236"), (0.95, 0.35, 6.2), bevel=0.04)
    for x in (-0.4, 2.2):
        lathe("isolatore", [(0, 0), (0.24, 0), (0.24, 0.3), (0.14, 0.45), (0, 0.45)], flat("fffaf0", coat=0.8), (x, 0.3, 6.35))
    with posed((-0.4, -0.2, 1.05), (0, -12, 10), 0.84):
        lampadina("bianco", mouth="boh", accesa=False, right=(1.65, -0.5, 4.3, "presa"), left=(-1.9, -1.2, 2.2, "presa"), open_=0.95, pupil=0.27, look=(0.4, -1, -0.4), iris="4fa84a", passo=((-0.2, -0.2, 0.0), (1.0, 0.1, 0.5)))
        lathe("casco", [(1.65, 0), (1.35, 0.1), (1.25, 0.6), (0.7, 1.05), (0, 1.15)], flat("ff8a2e", coat=0.8), (0, 0, 4.35))
    fulmine((-2.15, -1.7, 3.3), 0.55, 12)
    tube("cintura", [(-0.9, -1.1, 2.0, 0.12), (0.6, -0.5, 2.3, 0.12), (1.3, 0.2, 2.6, 0.12)], flat("f04b3e"))
    return view((0, 0, 3.6), 60)


def card_39():
    """Buneldo del Libretto Perso: ricompensa: un caffè."""
    par.strada(seed=11, meters=False)
    yield
    tube("lampione", [(1.35, 0.5, 0, 0.2), (1.35, 0.5, 8, 0.17)], flat("4a5a80", coat=0.5), per=2)
    t = empty((1.35, 0.1, 3.7), (0, 6, 0), 1.0)
    box("manifesto", (1.8, 0.08, 2.3), flat("fff6dc"), parent=t, bevel=0.03)
    box("copertina", (0.95, 0.08, 1.2), flat("4a90d9"), (0, -0.05, 0.25), parent=t, bevel=0.03)
    fulmine((0, -0.13, 0.25), 0.42, color="ffe04a", parent=t)
    for i in range(5):
        box("linguetta", (0.27, 0.08, 0.42), flat("ffffff"), (-0.66 + i * 0.33, -0.03, -1.22), parent=t, bevel=0.01)
    with posed((-0.85, -0.3, 0), (0, 4, 16), 0.94):
        moka("acciaio", mouth="muso", open_=0.75, tilt=-22, verso=-1, right=(1.35, -1.0, 4.0, "aperta"), left=(-1.8, -1.2, 1.1, "presa"), look=(0.2, -1, 0.1), iris="8a5a3e")
    tube("rotolo", [(-2.3, -1.4, 0.8, 0.22), (-1.7, -1.6, 1.5, 0.22)], flat("fff6dc"), per=2)
    return view((0, 0, 3.0), 60)


def card_40():
    """Trutorello della Centrifuga: era entrato solo a cercare un calzino."""
    _buio[0] = 0
    lathe("fondo", [(0, 0), (14, 0), (14, 0.1), (0, 0.1)], flat("8fa4c8"), (0, 3.0, 3.2), (90, 0, 0))
    for r, n in ((0.9, 6), (2.0, 12), (3.1, 18)):
        for i in range(n):
            a = i * math.tau / n + r
            lathe("foro", [(0, 0), (0.24, 0), (0.24, 0.05), (0, 0.05)], flat("3a4878"), (math.cos(a) * r, 2.85, 3.2 + math.sin(a) * r), (90, 0, 0), seg=16)
    yield
    with posed((-0.45, 0, 1.25), (0, 20, 0), 1.12):
        tostapane("arancio", mouth="urlo", eyes="storti", foot=True, right=(1.6, -1.2, 3.0, "aperta"), left=(-1.6, -1.2, 0.7, "aperta"), pupil=0.26, open_=0.98, iris="4fa84a", crumb="8fd8ff")
    for x, z, r, c in ((-1.45, 5.0, 60, "7ce6bc"), (1.6, 1.4, -60, "f04b3e"), (1.55, 5.1, 150, "ffe04a")):
        calzino((x, -0.6, z), (0, r, 0), 0.85, c)
    anello((0, -1.6, 3.2), 2.85, 0.5, "eef4fc")
    anello((0, -1.9, 3.2), 2.38, 0.14, STEEL)
    for a0 in (20, 200):
        tube("giro", [(math.cos(math.radians(a0 + i * 8)) * 2.1, -1.5, 3.2 + math.sin(math.radians(a0 + i * 8)) * 2.1, 0.09) for i in range(8)], flat("ffffff", glow=1))
    schiuma(((-1.3, -1.7, 1.35, 0.42), (-0.6, -1.7, 1.05, 0.5), (0.2, -1.7, 0.95, 0.45), (0.8, -1.7, 1.15, 0.36), (-1.65, -1.6, 1.75, 0.28)))
    return view((0, 0, 3.2), 57)


def card_41():
    """Bronruldo il Bruciatore: ben cotto è un'opinione."""
    cucina(seed=2, wall="d8f0c0", mobili="8fc08a")
    yield
    with posed((-0.1, 0, 0), (0, -5, 0)):
        tostapane("rosso", 1.5, "2a2030", "4a3a40", mouth=("riso", 1.2), open_=0.6, right=(2.0, -1.2, 3.1, "aperta"), left=(-2.0, -1.2, 2.9, "aperta"), iris="ffb52e")
    for x, z, s, c in ((-0.6, 5.6, 0.8, "8a8a9c"), (0.6, 6.3, 0.95, "a4a4b8"), (-0.3, 7.2, 0.8, "bcbccc")):
        puff((x, 0.8, z), s, c, int(z * 3))
    flame((-0.75, -0.5, 2.75), 0.5, -8)
    flame((0.75, -0.5, 2.75), 0.45, 10)
    return view((0, 0, 3.0), 60)


def aeroplanino(at, rot=(0, 0, 0), size=1.0, color=WHITE):
    t = empty(at, rot, size)
    cutout([(-1.0, 0.0), (1.0, 0.1), (-0.8, 0.62), (-0.55, 0.16)], color, thick=0.06, parent=t)
    cutout([(-0.9, 0.05), (1.0, 0.1), (-0.5, -0.34)], "c8d4ec", (0, 0.06, 0), thick=0.06, parent=t)


def card_42():
    """Gnotognac del Libretto Perso: ora sì che serve a qualcosa."""
    cucina(seed=5)
    yield
    with posed((-0.1, 0.2, 0), (0, 4, 0), 0.94):
        planetaria("menta", mouth="riso", open_=0.75, right=(2.0, -1.4, 4.7, "presa"), left=(-1.9, -1.4, 2.4, "presa"), look=(0.4, -1, 0.3), iris="f04b3e")
        cutout([(-1.5, 0), (1.5, 0), (0.75, 0.42), (0, 1.25), (-0.75, 0.42)], "fff6dc", (0, -0.4, 4.6), (-8, -6, 0), 1.0, 0.7)
        fulmine((0, -0.95, 5.05), 0.35, color="f04b3e")
    aeroplanino((1.95, -1.6, 5.1), (0, -18, 0), 0.75)
    aeroplanino((-1.5, -1.2, 6.2), (0, 12, 0), 0.7, "ffe04a")
    aeroplanino((-1.8, -1.8, 0.6), (0, 30, 0), 0.65, "ff86ae")
    return view((0, 0, 3.2), 59)


def card_43():
    """Gnobibrax della Presa Multipla: un nodo alla volta. Ne mancano novanta."""
    centrale(0.15, wall="a8b8a0")
    yield
    with posed((0, 0, 0.5), (0, 8, 0)):
        tostapane("crema", mouth=("broncio", 0, 1.5, 0.55, 0.14), open_=0.55, tilt=-22, pane=0.35, right=(2.0, -1.3, 2.7, "presa"), left=(-2.0, -1.3, 1.9, "aperta"), iris="4fa84a", h=2.6)
        for z, a, c, r in ((0.6, 4, "f04b3e", 0.17), (0.98, -4, "4a90d9", 0.15), (3.0, 7, "8f63ea", 0.14)):
            pts = []
            for i in range(33):
                q = i * math.tau / 32
                n = 4.0
                e = (abs(math.cos(q)) ** n + abs(math.sin(q)) ** n) ** (-1 / n)
                pts.append((math.cos(q) * e * 1.72, math.sin(q) * e * 1.08, z + math.sin(math.radians(a)) * math.cos(q) * 1.7, r))
            tube("cavo", pts, flat(c, coat=0.4), per=2)
    cavo(((2.0, -1.4, 3.1), (2.2, -1.5, 4.4), (1.2, -1.2, 5.6), (0.6, -1.0, 6.4)), 0.13, "f04b3e")
    cavo(((-1.8, -1.0, 1.6), (-2.3, -1.6, 0.6), (-0.8, -2.2, 0.15), (0.8, -2.2, 0.15)), 0.14, "4a90d9", (0, 90, 0))
    return view((0, 0, 2.9), 60)


def card_44():
    """Zumgaldo il Bruciatore: "tanto stava sotto la giacca"."""
    lavanderia(seed=2, wall="ffe0c0")
    yield
    with posed((-0.5, 0.2, 0), (0, -4, 12), 0.95):
        ferro("rosso", mouth="riso", open_=0.8, tilt=-16, cord=False, right=(2.3, -1.4, 3.0, "presa"), left=(-1.8, -1.2, 1.0, "aperta"), look=(-0.4, -1, 0.3), iris="2f8fd0")
    shirt = [(-0.62, 0), (-0.2, 0), (0, -0.2), (0.2, 0), (0.62, 0), (0.98, -0.6), (0.66, -0.78), (0.56, -0.55), (0.56, -1.75), (-0.56, -1.75), (-0.56, -0.55), (-0.66, -0.78), (-0.98, -0.6)]
    cutout(shirt, "5fb8f0", (1.5, -1.9, 3.35), (0, 5, 0), 1.3, 0.1)
    iron = [(-0.36, -0.5), (0.36, -0.5), (0.38, 0.0), (0.2, 0.42), (0, 0.65), (-0.2, 0.42), (-0.38, 0.0)]
    cutout(iron, "6a3a24", (1.5, -1.98, 1.95), (0, 5, 0), 1.35, 0.08)
    cutout(iron, "2a2030", (1.5, -2.03, 1.95), (0, 5, 0), 0.95, 0.08)
    puff((1.6, -1.6, 4.4), 0.45, "a4a4b8")
    puff((1.9, -1.6, 5.2), 0.35, "c4c4d0", 4)
    return view((0.1, 0, 2.8), 59)


def card_45():
    """Blambalauro del Black-out: luce naturale, consumo zero, qualche ronzio."""
    balcone("notte", panni=False)
    yield
    with posed((-0.1, 0.1, 0), (0, 4, 0), 0.96):
        radio("viola", mouth="riso", open_=0.75, look=(0.35, -1, 0.35), right=(2.15, -1.2, 3.6, "presa"), left=(-2.0, -1.2, 1.0, "aperta"), iris="4fa84a", h=2.6)
    x, z = 1.9, 3.7
    ball("alone", (x, -1.3, z + 0.65), (1.05, 0.05, 1.15), flat("7a8a5a", glow=1))
    lathe("barattolo", [(0, 0), (0.55, 0), (0.62, 0.2), (0.62, 1.05), (0.45, 1.25), (0, 1.25)], flat("d8f4d0", coat=0.9), (x, -1.7, z))
    lathe("tappo", [(0, 0), (0.52, 0), (0.52, 0.24), (0, 0.24)], flat("f7c23a", coat=0.8), (x, -1.7, z + 1.24))
    for dx, dz in ((-0.28, 0.4), (0.22, 0.7), (0.05, 0.25), (-0.15, 0.9)):
        ball("lucciola", (x + dx, -2.32, z + dz), 0.12, flat("ffe93a", glow=1))
    rng = random.Random(4)
    for _ in range(11):
        ball("lucciola", (rng.uniform(-2.2, 1.0), -0.8, rng.uniform(3.6, 6.4)), 0.11, flat("ffe93a", glow=1))
    return view((0.2, 0, 2.9), 56)


def card_46():
    """Plofomino il Bruciatore: due ore a duecentoventi. O il contrario."""
    cucina(seed=3, wall="ffe4b0", mobili="d87a6a")
    yield
    with posed((0, 0.4, 0), (0, 3, -6), 0.92):
        forno("menta", mouth=("grande", 0, 1.75, 1.1, 0.34), open_=0.8, tilt=-18, right=(1.5, -2.2, 0.5, "presa"), left=(-1.5, -2.2, 0.5, "presa"), iris="8a5a3e", knobs="ffe04a")
        cappello_cuoco((0.2, 0, 4.15), 1.15, (0, 8, 0))
    teglia((0, -2.3, 0.2), 2.7, 1.1)
    pollo((0, -2.3, 0.26), 0.85, "b0581e")
    flame((0, -2.2, 0.95), 0.4, 0)
    puff((-0.9, -1.4, 3.9), 0.42, "8a8a9c")
    puff((1.3, -1.4, 4.6), 0.55, "a4a4b8", 5)
    puff((1.7, -1.2, 2.6), 0.4, "8a8a9c", 6)
    return view((0, 0, 2.9), 60)


def card_47():
    """Gnogabrax lo Sbrinato: l'inquilino paga in carote."""
    cucina(seed=4)
    puddle(0, -1.0, 2.3, 1.0, "8fdcff")
    yield
    with posed((0, 0.2, 0), (0, -3, 0), 0.92):
        congelatore("rosso", coperchio=58, mouth="boh", open_=0.75, look=(0, -1, 0.8), right=(2.2, -1.2, 3.4, "aperta"), left=(-2.2, -1.2, 1.2, "aperta"), iris="2f8fd0")
        with posed((0.1, -0.3, 2.35), (0, 7, 0), 1.0):
            ver.snowman((0, 0, 0), 1.0)
            for q in (-1, 1):
                tube("ramo", [(q * 0.45, -0.1, 1.6, 0.07), (q * 1.1, -0.3, 2.1, 0.06), (q * 1.4, -0.3, 2.0, 0.04)], flat("6a4438"))
    drops(((-1.5, -1.5, 3.4), (1.2, -1.6, 0.9)), 0.17)
    return view((0, 0, 3.2), 58)


def card_48():
    """Sgranedorso il Bruciatore: la colazione è servita. Da ieri."""
    balcone(panni=False)
    yield
    with posed((-0.1, 0.1, 0), (0, 5, 8), 0.95):
        piastra("ghisa", cialda="3a2a34", mouth=("denti", 1.0), eyes="storti", open_=0.85, right=(2.1, -1.4, 3.3, "presa"), left=(-2.0, -1.4, 2.6, "aperta"), iris="ff7a2e")
    ladle((1.95, -1.6, 4.4), (0, 172, 0), 0.75, "forchetta", "c4cad8")
    flame((-1.2, -1.5, 1.55), 0.62, -8)
    flame((1.0, -1.5, 1.55), 0.5, 8)
    puff((-1.2, 0.5, 5.4), 0.7, "8a8a9c")
    puff((-0.7, 0.6, 6.4), 0.55, "a4a4b8", 3)
    return view((0, 0, 3.0), 57)


def card_49():
    """Bunenocchio lo Sbrinato: la pista è lui."""
    ver.neve()
    puddle(0, -0.8, 3.0, 1.9, "b8ecff")
    yield
    with posed((0.1, 0, 0.55), (0, 13, 12), 0.88):
        frigo("arancio", mouth="riso", open_=0.75, right=(2.2, -1.0, 3.6, "aperta"), left=(-2.2, -1.0, 3.0, "aperta"), iris="2f8fd0", passo=((-0.75, -0.2, -0.05), (1.6, 0.2, 0.75)), h=4.0)
        tube("sciarpa", [(math.cos(a) * 1.42, math.sin(a) * 1.08, 2.88, 0.24) for a in (i * math.tau / 16 for i in range(17))], flat("8f63ea"), per=3)
        tube("capo", [(0.8, -1.05, 2.8, 0.2), (1.2, -1.2, 2.2, 0.26), (1.7, -1.2, 1.9, 0.22)], flat("8f63ea"), squash=0.5)
        for x, z in ((-0.75, -0.05), (1.6, 0.75)):
            box("lama", (0.12, 1.3, 0.16), flat(STEEL, coat=0.95), (x, -0.3, z - 0.12), bevel=0.03)
            box("lama", (0.5, 0.2, 0.14), flat(STEEL, coat=0.95), (x, -0.85, z - 0.1), bevel=0.03)
    for a in (0.5, 1.4):
        tube("solco", [(math.cos(q) * (1.4 + a * 0.5), -0.9 + math.sin(q) * (0.7 + a * 0.4), 0.09, 0.05) for q in [3.3 + i * 0.25 for i in range(10)]], flat("ffffff", glow=1), seg=6)
    return view((0, 0, 3.0), 60)


def card_50():
    """Blafognac del Salvavita: ha letto "tenere all'asciutto" ed è salito."""
    cielo(nuvole=((-2.6, 5.9, 0.9), (2.7, 1.0, 1.1), (-2.3, 0.6, 1.2)))
    yield
    for i in range(7):
        a, b = (i - 3.5) / 3.5, (i - 2.5) / 3.5
        q = (a + b) / 2
        pts = [(math.sin(q * 1.35) * 2.25 * math.cos(j * math.pi / 14), 0, math.sin(j * math.pi / 14) * 1.7, 0.42 * max(0.1, 1 - j / 7.5)) for j in range(8)]
        tube("spicchio", [(p[0], 0.2, p[2] + 5.0, p[3]) for p in pts], flat("f04b3e" if i % 2 else "ffffff", coat=0.2), squash=0.7)
    for x in (-2.0, -0.8, 0.8, 2.0):
        tube("corda", [(x, 0, 5.0, 0.05), (x * 0.22, -0.2, 3.9, 0.05)], flat(INK), per=2, seg=6)
    with posed((0, 0, 0.3), (0, -10, -14), 0.8):
        ferro("limone", mouth="urlo", right=(1.7, -0.7, 4.1, "aperta"), left=(-1.8, -0.8, 3.7, "aperta"), pupil=0.26, open_=0.98, look=(0, -1, -0.5), iris="4fa84a", cord=False)
        cavo(((0, 1.2, 0.9), (0.9, 0.8, 0.0), (1.4, 0.4, -0.5), (1.1, 0.2, -1.0)), 0.13, DARK, (0, 200, 0))
    return view((0, 0, 3.4), 59)


def card_51():
    """Riruldo del Libretto Perso: programma delicati, carta compresa."""
    par.outdoors("giorno")
    _buio[0] = 0
    box("prato", (60, 40, 0.2), flat("8fd06a"), (0, 8, -0.1), bevel=0.01)
    for x, y in ((-4.8, 9), (4.6, 10)):
        par.tree((x, y, 0), 1.6)
    for x in (-2.75, 2.75):
        tube("palo", [(x, 1.4, 0, 0.13), (x, 1.4, 6.0, 0.13)], flat("9a6236"), per=2)
    tube("corda", [(-2.75, 1.3, 5.9, 0.06), (0, 1.3, 5.45, 0.06), (2.75, 1.3, 5.9, 0.06)], flat(INK), seg=8)
    for i, (x, c) in enumerate(((-1.95, "7ce6bc"), (-0.65, "f04b3e"), (0.65, "ffe04a"), (1.95, "5fb8f0"))):
        t = empty((x, 1.2, 4.9), (0, (-1) ** i * 5, 0))
        box("pagina", (1.05, 0.08, 1.25), flat("fffaf0"), parent=t, bevel=0.03)
        box("figura", (0.6, 0.08, 0.5), flat(c), (0, -0.05, 0.12), parent=t, bevel=0.02)
        box("riga", (0.7, 0.08, 0.1), flat("8a94b8"), (0, -0.05, -0.35), parent=t, bevel=0.01)
        box("molletta", (0.14, 0.2, 0.36), flat("ff8a2e"), (0, 0, 0.62), parent=t, bevel=0.03)
    yield
    with posed((0, -0.2, 0), (0, -4, 0), 0.9):
        lavastoviglie("arancio", open_=0.7, tilt=-16, right=(2.1, -1.3, 3.1, "presa"), left=(-2.0, -1.3, 1.6, "presa"), iris="2f8fd0", look=(0.2, -1, 0.3))
    box("molletta", (0.22, 0.24, 0.6), flat("ff86ae"), (1.95, -1.6, 3.2), (0, 15, 0), bevel=0.05)
    drops(((-1.9, 1.0, 3.7), (0.6, 1.0, 3.8), (2.0, 1.0, 3.6)), 0.15)
    return view((0, 0, 3.0), 60)


def card_52():
    """Gnoruffo lo Sbrinato: dentro dal 1994. Il pane è ancora buono."""
    cantina(0.2, wall="a8b8d8", ragnatele=False)
    puddle(0, -0.7, 2.4, 1.4, "8fdcff")
    yield
    with posed((0, 0.2, 1.0), (0, -9, 0), 0.92):
        tostapane("rosso", 0.5, mouth="denti", open_=0.9, pupil=0.3, foot=False, right=(2.0, -1.0, 3.4, "aperta"), left=(-2.0, -1.0, 2.7, "aperta"), iris="2f8fd0", h=2.7)
    ice = "a8e4ff"
    block("ghiaccio", (0, 0, 0.75), (2.0, 1.35, 0.75), flat(ice, coat=0.95), n=5)
    for x, z, r, s in ((-1.75, 1.6, 12, 0.8), (1.7, 1.55, -14, 0.9), (-0.9, 1.45, 35, 0.6), (0.9, 1.45, 60, 0.6)):
        cubetto((x, -0.8, z), s, (10, r, r), ice)
    tube("crepa", [(-1.1, -1.38, 1.1, 0.05), (-0.7, -1.4, 0.7, 0.06), (-0.9, -1.4, 0.4, 0.05)], flat("ffffff", glow=1), seg=6)
    tube("crepa", [(0.8, -1.38, 1.2, 0.05), (1.1, -1.4, 0.8, 0.06), (0.8, -1.4, 0.45, 0.05)], flat("ffffff", glow=1), seg=6)
    for x, z in ((-2.1, 4.9), (2.1, 4.6), (0.2, 5.9)):
        cubetto((x, -0.8, z), 0.5, (20, 30, x * 40), ice)
    strokes((0, -0.8, 3.2), (150, 165, 15, 30), 2.1, 2.6)
    return view((0, 0, 3.0), 60)


def card_53():
    """Cicforello del Black-out: "tranquilli, siamo soli". Non erano soli."""
    _buio[0] = 0
    box("buio", (40, 0.2, 30), flat("1c1a38", glow=1), (0, 5, 5), bevel=0.01)
    box("pavimento", (40, 14, 0.2), flat("2c2a50"), (0, 0, -0.1), bevel=0.01)
    rng = random.Random(12)
    for x, z, r in ((-2.4, 5.9, 0.34), (-0.6, 6.6, 0.26), (1.3, 6.0, 0.4), (2.7, 4.7, 0.28), (-3.0, 3.9, 0.26), (-2.6, 2.0, 0.36), (3.0, 2.6, 0.34), (2.9, 0.9, 0.24)):
        c = rng.choice(("ffe04a", "ff8a6a", "9affc0"))
        for q in (-1, 1):
            ball("occhio", (x + q * r * 1.15, 3.0, z), (r, 0.1, r * rng.uniform(0.55, 1.0)), flat(c, glow=1))
            ball("pupilla", (x + q * r * 1.0, 2.88, z - 0.02), (r * 0.35, 0.05, r * 0.45), flat("1c1a38", glow=1))
    yield
    with posed((0, 0, 0), (0, 3, 0), 0.88):
        caffe("crema", mouth=("storta", 0, 3.25, 0.5, 0.16), open_=0.98, pupil=0.22, look=(0.35, -1, 0.35), right=(2.0, -1.5, 1.7, "presa"), left=(-1.9, -1.4, 2.6, "aperta"), iris="8a5a3e", versa=True)
    candela((1.8, -1.6, 1.5), 1.1, 0.8)
    return view((0, 0, 3.1), 60)


def card_54():
    """Bronlauro Fuori Garanzia: nastro adesivo: non c'è problema che non risolva."""
    officina(wall="d8c0a0")
    yield
    with posed((0.1, 0.2, 0), (0, 5, -8)):
        aspirapolvere("crema", ((-0.5, 0.4, 3.9), (-1.7, 0.2, 3.6), (-2.05, -0.9, 1.9)), eyes="storti", mouth="muso", open_=0.55, iris="6a8f4a", right=(2.0, -1.4, 2.5, "presa"), left=None)
        for x, z, r, s in ((-0.85, 0.75, 30, 0.85), (0.95, 2.95, -30, 0.8)):
            cerotto((x, -1.35 if z < 2 else -1.05, z), r, s, (-20 if z > 2 else 14, 0))
    for p, r in (((-0.55, 0.45, 3.85), 40), ((-1.7, 0.1, 3.55), -30)):
        t = empty(p, (0, r, 0))
        tube("nastro", [(-0.28, 0, 0, 0.33), (0.28, 0, 0, 0.33)], flat("ffe04a", coat=0.4), per=2).parent = t
    t = empty((2.0, -1.8, 2.9), (0, 0, 20), 1.0)
    anello((0, 0, 0), 0.42, 0.24, "ffe04a", parent=t)
    puff((-2.0, -1.2, 0.5), 0.6, "c8b8a8")
    return view((0, 0, 2.8), 60)


def card_55():
    """Rimbaffo della Presa Multipla: cinque spine, due mani, nessuna assicurazione."""
    palco("f04b3e", ("5fd8ff", "ffe04a", "ff8a4a"))
    yield
    with posed((0, 0, 0), (0, 4, 0), 0.9):
        sbattitore("arancio", z=3.8, mouth="riso", open_=0.9, look=(0, -1, 0.7), right=(2.1, -1.2, 4.2, "aperta"), left=(-2.1, -1.2, 4.2, "aperta"), iris="8f63ea")
        ball("naso", (0, -1.2, 3.85), 0.27, flat("f04b3e", coat=0.9))
    for i, c in enumerate(("7ce6bc", "ff86ae", "ffe04a", "5fb8f0", "f04b3e")):
        a = math.radians(168 - i * 39)
        spina((math.cos(a) * 1.7, -1.2, 4.85 + math.sin(a) * 1.5), (0, 40 * i, 0), 0.85, c)
    return view((0, 0, 3.4), 58)


def card_56():
    """Zumnebrax della Presa Multipla: a Natale lo vedono dallo spazio."""
    salotto(sofa=False, wall="c8587a", lampada=False, finestra_=True, neve_=True)
    yield
    pat = lambda p, n: "2f9f5a" if p.z > 0.9 else None  # noqa: E731
    parts = [((0, 0, 1.6), (1.75, 1.0, 0.75), (0, 0, 0), 4, 3.5, 0.3), ((0, 0, 2.95), (1.4, 0.95, 0.85), (0, 0, 0), 4, 3.5, 0.32), ((0, 0, 4.4), (1.0, 0.8, 0.85), (0, 0, 0), 4, 3.5, 0.5)]
    with posed((0, 0, 0), (0, -4, 0)):
        gadget(parts, (), "verde", (0, 3.3, 0.4), (0, 2.45, 2.0), (1.4, -0.1, 2.0), mouth="riso", right=(2.1, -1.2, 3.0, "aperta"), left=(-2.1, -1.2, 2.7, "aperta"), foot=(0.6, 0.6), iris="f04b3e", pattern=pat, open_=0.8)
        for x, z in ((-1.0, 1.45), (0, 1.35), (1.0, 1.45), (0, 4.35)):
            presa((x, -1.03 if z < 2 else -0.72, z), 0.3)
        rng = random.Random(3)
        for i in range(17):
            t = i / 16
            z = 1.0 + t * 3.8
            x = math.sin(i * 1.05) * (1.75 - t * 1.05)
            if abs(x) < 0.95 and 2.1 < z < 3.9:
                continue
            ball("luce", (x, -0.95 + t * 0.3, z), 0.17, flat(rng.choice(("ffe93a", "ff5a4a", "5fd8ff", "ff8ad0")), glow=1))
        stella((0, 0, 5.75), 0.75)
    for q, c in ((-1, "f04b3e"), (1, "ffe04a")):
        cavo(((q * 1.0, -1.2, 1.45), (q * 1.5, -1.9, 0.7), (q * 2.6, -1.8, 0.15), (q * 4, -1.5, 0.15)), 0.13, c)
    sparks((0, 0.3, 5.9), 1.3)
    return view((0, 0, 3.3), 59)


def card_57():
    """Trutobrax il Rumoroso: assolo di batteria, repliche a richiesta di nessuno."""
    palco("4a90d9", ("ffe04a", "7ce6bc", "ff86ae"))
    yield
    with posed((0, 0.6, 0.35), (0, -5, 0), 0.94):
        lavatrice("viola", mouth=None, right=(2.0, -1.8, 4.1, "presa"), left=(-1.9, -1.9, 2.6, "presa"), open_=0.75, tilt=18, iris="ffe04a")
    for x, c, s, z in ((-1.35, "f04b3e", 0.68, 0), (1.35, "ffe04a", 0.68, 0), (0, "5fb8f0", 0.55, 0)):
        pot((x, -2.0 if x else -2.5, z), s, c, water=None, deep=1.3)
        lathe("pelle", [(0, 0), (1.3 * s, 0), (1.3 * s, 0.1), (0, 0.1)], flat("fff6dc"), (x, -2.0 if x else -2.5, 1.3 * s))
    ladle((1.75, -2.2, 3.7), (0, -28, 0), 0.75, "mestolo", "c98a4c")
    ladle((-1.75, -2.4, 2.1), (0, -14, 0), 0.75, "mestolo", "c98a4c")
    strokes((-1.35, -2.4, 1.2), (60, 90, 120, 150), 0.4, 0.85, "fff04a")
    return view((0, 0, 2.9), 59)


def card_58():
    """Gnombatto Fuori Garanzia: ogni lavaggio perde qualcosa. Oggi, lo sportello."""
    officina(wall="a8b8d8")
    yield
    with posed((-0.2, 0.2, 0), (0, 9, 8), 0.96):
        lavatrice("crema", mouth=("oh"), open_=0.95, pupil=0.3, eyes="storti", right=(2.0, -1.3, 1.1, "aperta"), left=(-2.0, -1.2, 3.9, "aperta"), iris="4fa84a")
        molla((-0.5, -1.0, 1.7), (-0.9, -2.2, 0.9), 0.3, 4, 0.08)
        molla((0.4, 0, 4.1), (1.0, -0.2, 5.3), 0.3, 4, 0.08)
        ball("pomo", (1.05, -0.2, 5.4), 0.24, flat("f04b3e", coat=0.7))
        cerotto((-1.05, -1.18, 0.9), -30, 0.8)
    with posed((1.35, -2.1, 0.95), (0, 24, 0), 0.75):
        anello((0, 0, 0), 1.0, 0.2, STEEL)
        lathe("vetro", [(0, 0), (0.9, 0), (0.9, 0.08), (0, 0.1)], flat("8fd0f8", coat=0.9), (0, 0.04, 0), (90, 0, 0))
    for x, z, r in ((-1.9, 5.2, 30), (-0.8, 5.9, -40), (1.9, 3.7, 80), (-1.9, 0.6, 120)):
        vite((x, -1.4, z), (0, r, 0), 0.8, "f7c23a")
    return view((0, 0, 2.9), 59)


def card_59():
    """Speganocchio Fuori Garanzia: re di tutto quello che nessuno vuole più."""
    discarica("tramonto")
    yield
    for x, z, c, r in ((-1.3, 0.55, "9fd8c8", 8), (1.3, 0.5, "d87a6a", -10), (0, 0.6, "8fa4bc", 3), (-0.6, 1.5, "e8dcc0", -8), (0.75, 1.45, "e8a870", 12)):
        box("trono", (1.6, 1.4, 1.0), flat(c, coat=0.3), (x, 0.2, z), (0, r, 0), bevel=0.12)
    for q in (-1, 1):
        wheel((q * 2.0, -1.2, 0.45), 0.5, 0.36, STEEL)
    with posed((0, 0, 1.9), (0, -4, 0), 0.8):
        frullatore("viola", "7ce6bc", 0.45, mouth="riso", open_=0.42, tilt=14, tappo=False, foot=True, right=(2.2, -1.1, 2.6, "presa"), left=(-2.0, -1.2, 0.9, "aperta"), iris="f04b3e", passo=((-0.8, -1.2, 0), (0.8, -1.2, 0)), z0=0.35)
        crown((0, 0, 4.55), (0, 6, 0), 1.9)
    ladle((1.75, -1.2, 4.0), (0, 190, 0), 1.0, "cucchiaio", "f7c23a")
    return view((0, 0, 3.4), 58)


def card_60():
    """Spetomino Fuori Garanzia: ai suoi tempi le garanzie duravano."""
    cantina(0.25, wall="a88a78")
    yield
    chair((0, 0.7, 0), (0, 0, 0), 1.5, "8a4a5a")
    with posed((0, -0.1, 1.6), (0, -5, 0), 0.86):
        radio("crema", mouth="boh", open_=0.45, cassetta=False, foot=True, passo=((-0.9, -1.3, -0.9), (0.9, -1.3, -0.9)), z0=0.2, h=2.7, right=(1.1, -1.9, 0.3, "presa"), left=(-1.1, -1.9, 0.3, "presa"), iris="6a8f4a", look=(0, -1, -0.3))
        molla((-1.2, 0, 2.9), (-1.7, -0.2, 4.0), 0.26, 4, 0.075)
        for q in (-1, 1):
            tube("capelli", [(q * 0.2, 0, 2.95, 0.3), (q * 0.9, 0, 3.05, 0.34)], flat("e8e4f0"), per=2)
        ball("chignon", (0.1, 0, 3.55), 0.55, flat("e8e4f0"))
        for q in (-1, 1):
            tube("ferro", [(q * 1.0, -2.2, 0.1, 0.07), (-q * 0.45, -2.35, 0.62, 0.07)], flat("ff8a2e"), per=2)
    cutout([(-0.8, 0.2), (0.8, 0.2), (0.75, -1.6), (0.45, -1.45), (0.2, -1.7), (-0.2, -1.5), (-0.5, -1.7), (-0.78, -1.5)], "f04b3e", (0, -2.05, 1.6), thick=0.14)
    for z in (0.45, 0.95):
        box("riga", (1.45, 0.16, 0.16), flat("ffe04a"), (0, -2.07, z), bevel=0.02)
    ball("gomitolo", (1.7, -2.0, 0.42), 0.45, flat("f04b3e"))
    tube("filo", [(1.5, -2.2, 0.3, 0.05), (0.9, -2.4, 0.08, 0.05), (0.5, -2.1, 0.5, 0.05)], flat("f04b3e"), seg=6)
    return view((0, 0, 2.9), 59)


def card_61():
    """Blabimino Classe Energetica Z: è arrivato ultimo e ne va fiero."""
    stanza("bfe3f2", ("eef6fa", "9fcbe0"))
    for i, (c, w) in enumerate((("2f9f5a", 1.5), ("7ccf4a", 2.0), ("ffe04a", 2.5), ("ff9a2e", 3.0), ("f04b3e", 3.5))):
        z = 7.0 - i * 0.98
        cutout([(0, -0.4), (w, -0.4), (w + 0.42, 0), (w, 0.4), (0, 0.4)], c, (-2.75, 4.3, z), thick=0.16)
    cutout([(0, -0.4), (0.42, -0.8), (2.0, -0.8), (2.0, 0), (0.42, 0)], INK, (1.45, 4.2, 3.4), thick=0.16)
    yield
    with posed((0.15, 0, 0), (0, 5, 0), 0.84):
        lavatrice("rosso", oblo="viso", mouth="riso", open_=0.55, right=(2.2, -1.2, 4.0, "punta"), left=(-2.1, -1.3, 1.6, "presa"), iris="4fa84a")
        tube("nastro", [(-0.9, -1.4, 3.5, 0.1), (0, -1.75, 2.95, 0.1), (0.9, -1.4, 3.5, 0.1)], flat("5fb8f0"), squash=0.5)
    lathe("medaglia", [(0, 0), (0.46, 0), (0.46, 0.1), (0, 0.13)], flat("9a5a34", coat=0.8), (0.3, -1.75, 0.55), (90, 0, 0))
    return view((0, 0, 3.0), 59)


def card_62():
    """Cicbimino il Bruciatore: messa in piega permanente. Molto permanente."""
    bagno(wall="f4c8d8")
    yield
    with posed((-0.7, 0, 0), (0, -5, 0), 0.88):
        phon("rosso", 1, mouth="denti", eyes=("due", 1.0), open_=0.6, tilt=18, right=None, left=(-1.9, -1.2, 1.4, "presa"), iris="ffb52e")
    for i, (c, q) in enumerate((("f0431e", 1.0), ("ff9a1e", 0.7), ("ffe86a", 0.4))):
        cutout([(0, -0.3 * q), (0.5, -0.55 * q), (1.0, -0.4 * q), (1.45 * q + 0.2, -0.6 * q), (1.2 * q + 0.1, 0), (1.5 * q + 0.2, 0.55 * q), (0.9, 0.5 * q), (0.4, 0.6 * q), (0, 0.3 * q)], c, (1.0, -0.6 - i * 0.05, 3.1), (0, 8, 0), glow=1)
    tube("sostegno", [(1.95, -1.0, 0, 0.14), (1.95, -1.0, 1.2, 0.14)], flat("9a6236"), per=2)
    lathe("base", [(0, 0), (0.6, 0), (0.5, 0.16), (0, 0.18)], flat("9a6236"), (1.95, -1.0, 0))
    ball("testa", (1.95, -1.0, 1.55), (0.45, 0.42, 0.55), flat("f0d0b0"))
    for x, z, r in ((1.6, 1.95, 0.36), (2.3, 1.95, 0.34), (1.95, 2.2, 0.42), (1.5, 1.5, 0.26), (2.42, 1.5, 0.26)):
        ball("riccio", (x, -1.05, z), r, flat("3a2a34"))
    flame((1.6, -1.35, 2.2), 0.5, -10)
    flame((2.25, -1.35, 2.2), 0.6, 8)
    puff((2.0, 0.5, 5.3), 0.6, "8a8a9c")
    return view((0.1, 0, 2.9), 59)


def card_63():
    """Blazzilauro Fuori Garanzia: ottant'anni di caffè e ancora non dorme."""
    salotto(wall="d8c890", divano="8a5a7a")
    yield
    with posed((-0.05, 0, 0), (0, -7, 0), 0.96):
        moka("acciaio", mouth="riso", open_=0.55, verso=-1, right=(1.9, -1.4, 1.9, "presa"), left=(-2.1, -1.1, 2.9, "aperta"), iris="6a8f4a")
        for q in (-1, 1):
            tube("sopracciglio", [(q * 0.12, -1.55, 3.95, 0.13), (q * 0.5, -1.6, 4.12, 0.18), (q * 0.95, -1.4, 3.9, 0.07)], flat("f4f0fa"))
        for x, l, r in ((-0.62, 0.7, 0.26), (-0.2, 1.05, 0.3), (0.24, 1.1, 0.3), (0.66, 0.7, 0.26)):
            tube("barba", [(x, -1.05, 2.05, r), (x * 0.9, -1.35, 2.0 - l * 0.6, r), (x * 0.6, -1.4, 2.0 - l * 1.25, 0.05)], flat("f4f0fa"))
    tube("bastone", [(1.95, -1.7, 0, 0.12), (1.95, -1.7, 2.3, 0.12), (1.75, -1.7, 2.65, 0.12), (1.4, -1.7, 2.55, 0.12)], flat("8a4a2e", coat=0.5))
    notes(((-2.1, -1.0, 5.2, -10), (0.9, -1.0, 6.0, 12)))
    return view((0, 0, 3.0), 60)


def card_64():
    """Patgalauro della Presa Multipla: il cavo balla. Il serpente ha declinato."""
    piazza("tramonto", barricata=False)
    yield
    box("tappeto", (4.6, 3.0, 0.08), flat("f04b3e"), (0, -0.7, 0.05), bevel=0.03)
    for x in (-2.0, 2.0):
        box("bordo", (0.24, 3.02, 0.1), flat("ffe04a"), (x, -0.7, 0.05), bevel=0.02)
    with posed((-0.95, 0.2, 0.05), (0, 5, 14), 0.86):
        bollitore("viola", mouth="oh", open_=0.6, foot=False, base=False, z0=0.05, right=(1.25, -2.0, 0.75, "presa"), left=(0.35, -2.05, 0.55, "presa"), look=(0.6, -1, 0.1), iris="ffe04a", verso=-1)
        for i in range(5):
            tube("turbante", [(math.cos(a) * (1.25 - i * 0.16), math.sin(a) * (1.15 - i * 0.16), 2.55 + i * 0.27 + 0.12 * math.sin(a), 0.24) for a in (j * math.tau / 14 for j in range(15))], flat("fffaf0" if i % 2 == 0 else "7ce6bc"), per=2)
        ball("gemma", (0, -1.35, 2.75), 0.24, flat("f04b3e", coat=0.9))
        tube("flauto", [(0.02, -1.3, 1.05, 0.12), (1.0, -2.4, 0.25, 0.17)], flat("c98a4e", coat=0.4), per=2)
    lathe("cesto", [(0, 0), (0.6, 0), (0.85, 0.5), (0.7, 1.0), (0.55, 1.0), (0, 0.8)], flat("e0a850"), (1.4, -1.2, 0))
    for z in (0.25, 0.55):
        lathe("intreccio", [(0.76 if z < 0.4 else 0.86, z), (0.8 if z < 0.4 else 0.9, z + 0.1), (0.8 if z < 0.4 else 0.84, z + 0.18)], flat("b87a3a"), (1.4, -1.2, 0))
    cavo(((1.4, -1.2, 0.8), (1.75, -1.2, 1.8), (1.05, -1.2, 2.9), (1.65, -1.2, 3.9), (1.35, -1.3, 4.7)), 0.19, "3f9f5a", (0, -22, 0))
    for q in (-1, 1):
        ball("occhio", (1.27 + q * 0.2, -1.62, 5.08), 0.13, flat("ffffff"))
        ball("pupilla", (1.27 + q * 0.2, -1.74, 5.08), 0.06, flat(INK))
    notes(((-0.2, -1.2, 4.6, -8), (-1.7, -1.2, 5.2, 10)))
    return view((0, 0, 2.8), 59)


def card_65():
    """Talaldo il Bruciatore: porta lui il fuoco. È lui il fuoco."""
    par.outdoors("notte")
    _buio[0] = 0.35
    box("prato", (60, 40, 0.2), F("5f9f6a"), (0, 8, -0.1), bevel=0.01)
    for x, y, s in ((-3.8, 8, 2.2), (3.6, 9, 2.5), (-0.6, 11, 1.8)):
        for j in range(3):
            lathe("abete", [(0, 1.6), (1.05 - j * 0.25, 0), (0, 0)], F("3f8068"), (x, y, (0.4 + j * 0.85) * s), seg=12).scale = (s * 0.8, s * 0.8, s * 0.8)
    cutout([(-1.7, 0), (1.7, 0), (0, 2.7)], "ff9a3c", (2.6, 4.6, 0), thick=1.6)
    cutout([(-0.5, 0), (0.5, 0), (0, 1.7)], "5a2a3a", (2.6, 3.75, 0), thick=0.1)
    yield
    with posed((-0.3, 0.1, 0), (0, -4, 6), 0.95):
        stufetta("viola", mouth="riso", open_=0.65, right=(1.95, -1.6, 2.5, "presa"), left=(-1.9, -1.5, 2.1, "presa"), look=(0.2, -1, -0.4), iris="ffb52e")
    for q, x1 in ((1, 0.55), (-1, -0.95)):
        x0 = 1.6 if q > 0 else -2.1
        tube("bastoncino", [(x0, -1.85, 2.6 if q > 0 else 2.1, 0.07), (x1, -2.2, 0.95, 0.06)], flat("c98a4e"), per=2)
        for i in range(2):
            f = 0.0 + i * 0.24
            p = V((x1, -2.25, 0.95)).lerp(V((x0, -1.9, 2.4)), f)
            box("marshmallow", (0.42, 0.42, 0.4), flat("fff4ec" if i else "e0a870"), p, (0, 25 * q, 0), bevel=0.12)
    return view((0, 0, 2.9), 60)


def card_66():
    """Truzzirello lo Sbrinato: ha preso caldo. Cioè freddo. Cioè, sta male."""
    salotto(0.12, wall="b8d8c0", lampada=False)
    yield
    with posed((0, 0.2, 0.25), (0, 6, 0), 0.94):
        frigo("menta", mouth="boh", open_=0.4, foot=True, handles=False, right=(0.8, -1.7, 1.7, "presa"), left=(-0.8, -1.7, 1.7, "presa"), iris="8a5a3e", mz=0.48, z0=0.5)
        ball("borsa", (0.1, -0.05, 5.0), (0.95, 0.75, 0.42), flat("f04b3e", coat=0.4))
        lathe("tappo", [(0, 0), (0.24, 0), (0.24, 0.25), (0, 0.25)], flat("ffe04a"), (0.1, -0.05, 5.35))
        tube("termometro", [(0.35, -1.0, 2.45, 0.09), (1.45, -1.5, 2.95, 0.09)], flat("ffffff"), per=2)
        ball("mercurio", (1.5, -1.52, 2.97), 0.17, flat("f04b3e", coat=0.8))
        cape = [(-1.55, 2.25), (-0.15, 1.75), (0.15, 1.75), (1.55, 2.25), (1.75, 0.55), (0.35, 0.75), (0, 0.6), (-0.35, 0.75), (-1.75, 0.55)]
        cutout(cape, "8f63ea", (0, -1.15, 0), thick=0.36)
        for x, z in ((-1.1, 1.4), (1.1, 1.4), (-0.5, 1.15), (0.55, 1.1)):
            box("toppa", (0.4, 0.1, 0.4), flat("ffe04a"), (x, -1.36, z), (0, 45, 0), bevel=0.02)
    lathe("bacinella", [(0, 0), (1.35, 0), (1.65, 0.75), (1.5, 0.75), (0, 0.6)], flat("4a90d9", coat=0.6), (0, -0.2, 0))
    lathe("acqua", [(0, 0.62), (1.5, 0.62), (1.5, 0.68), (0, 0.68)], flat("a8e4ff", coat=0.8), (0, -0.2, 0))
    strokes((0, -0.6, 3.6), (172, 188, 8, -8), 1.75, 2.15)
    return view((0, 0, 2.9), 60)


def card_67():
    """Sgrazzilauro Fuori Garanzia: ricambi originali? Più o meno."""
    balcone("tramonto", panni=False)
    yield
    with posed((0, 0, 0), (0, 6, 0), 0.96):
        ventilatore("arancio", h=3.7, pale=0, mouth="boh", open_=0.7, eyes="storti", right=(2.1, -1.2, 1.9, "aperta"), left=(-2.1, -1.2, 1.4, "aperta"), iris="4fa84a", r=2.05)
        for a, kind in ((20, "pala"), (92, "cucchiaio"), (164, "ciabatta"), (236, "pala"), (308, "racchetta")):
            q = math.radians(a)
            p = (math.sin(q) * 1.3, 0.3, 3.7 + math.cos(q) * 1.3)
            if kind == "pala":
                ball("pala", p, (0.5, 0.08, 0.8), flat("5fb8f0", coat=0.4), (0, a, 0))
            elif kind == "cucchiaio":
                ball("conca", p, (0.36, 0.12, 0.55), flat("c98a4e"), (0, a, 0))
                tube("manico", [(math.sin(q) * 0.8, 0.3, 3.7 + math.cos(q) * 0.8, 0.12), (p[0], 0.3, p[2], 0.12)], flat("c98a4e"), per=2)
            elif kind == "ciabatta":
                ball("suola", p, (0.42, 0.1, 0.8), flat("fff0c4"), (0, a, 0))
                ball("tomaia", (p[0] * 1.12, 0.2, 3.7 + (p[2] - 3.7) * 1.12), (0.42, 0.2, 0.42), flat("ff86ae"), (0, a, 0))
            else:
                t = empty(p, (0, a, 0))
                box("racchetta", (0.85, 0.1, 0.95), flat("7ccf4a"), parent=t, bevel=0.04)
                for i in (-0.2, 0.05, 0.3):
                    box("buco", (0.14, 0.12, 0.7), flat("3a6a3a"), (i - 0.05, 0, 0), parent=t, bevel=0.01)
        cerotto((0.0, -0.45, 1.55), 20, 0.75)
    return view((0, 0, 3.0), 60)


def card_68():
    """Tazzizilla il Bruciatore: un lampo di genio. Uno solo, poi basta."""
    officina(0.3, wall="7a90b8")
    yield
    burst((0, 1.3, 3.5), 2.75, "ff9a2e", 12, 4)
    burst((0, 1.0, 3.5), 2.0, "ffe86a", 12, 5)
    pat = lambda p, n: "a3b4c8" if p.z < 1.75 and abs(p.x) < 0.95 and p.y > -0.95 and p.z > 0.5 else "3a3048" if p.z > 3.95 + 0.25 * math.sin(p.x * 4) else None  # noqa: E731
    with posed((0, 0, 0), (0, -6, 0), 0.95):
        lampadina("limone", mouth="oh", eyes="storti", open_=0.98, pupil=0.25, accesa=False, right=(2.0, -1.2, 2.7, "aperta"), left=(-2.0, -1.2, 2.1, "aperta"), iris="8a5a3e", pattern=pat)
        for x, z in ((-0.4, 4.9), (0.1, 5.05), (0.55, 4.85)):
            tube("ciuffo", [(x, -0.2, z, 0.14), (x * 1.6, -0.3, z + 0.55, 0.09), (x * 2.2, -0.3, z + 0.7, 0.03)], flat("3a3048"))
    puff((-0.6, 0.3, 6.0), 0.65, "8a8a9c")
    puff((0.3, 0.4, 6.8), 0.5, "a4a4b8", 4)
    return view((0, 0, 3.0), 60)


def card_69():
    """Sgralamino Fuori Garanzia: garanzia scaduta circa quattromila anni fa."""
    stanza("f0cf8a", ("d8b070", "c89c5c"), 0.1, band="c08a4a")
    for i in range(5):
        for j in range(3):
            if (i + j) % 2:
                box("blocco", (2.1, 0.08, 1.4), F("e4bc72"), (-4.4 + i * 2.2, 4.55, 1.2 + j * 1.5), bevel=0.03)
    for i, x in enumerate((-2.0, 0, 2.0)):
        if i == 1:
            fulmine((x, 4.45, 6.5), 0.7, color="4a90d9")
        elif i == 0:
            spina((x, 4.45, 6.0), (0, 0, 0), 1.0, "c9603e").scale.y = 0.15
        else:
            presa((x, 4.45, 6.5), 0.62, "7ce6bc")
    yield
    wrap = flat("f8eed8")
    with posed((0, 0, 0), (0, -6, 10), 1.0):
        tostapane("menta", 0.4, mouth="boh", open_=0.55, right=(1.9, -2.0, 2.4, "aperta"), left=(-1.5, -2.0, 2.3, "aperta"), iris="ffb52e", crumb="d8c48a", crust="8a7a4a", h=2.7)
        for z, a, r in ((0.42, 3, 0.17), (0.66, -3, 0.15), (2.72, 5, 0.18), (3.0, -4, 0.17)):
            pts = []
            for i in range(33):
                q = i * math.tau / 32
                e = (abs(math.cos(q)) ** 4 + abs(math.sin(q)) ** 4) ** -0.25
                pts.append((math.cos(q) * e * 1.56, math.sin(q) * e * 0.94, z + math.sin(math.radians(a)) * math.cos(q) * 1.6, r))
            tube("benda", pts, wrap, per=2)
        tube("benda", [(1.5, -0.4, 0.9, 0.16), (2.2, -0.8, 0.5, 0.2), (2.3, -1.4, 0.1, 0.18)], wrap, squash=0.5)
        for q, x in ((1, 1.8), (-1, -1.45)):
            for d in (0.0, 0.32):
                tube("polsino", [(x + q * 0.03 - q * d * 0.1, -1.72 + d, 2.2 - d * 0.35, 0.27), (x, -1.6 + d, 2.12 - d * 0.35, 0.27)], wrap, per=2)
    return view((0.1, 0, 2.8), 60)


def card_70():
    """Spelanocchio della Presa Multipla: mancano dieci centimetri. Da sempre."""
    salotto(sofa=False, wall="a8d8d0", quadro_=True, lampada=False)
    presa((2.4, 4.4, 1.2), 0.45)
    yield
    cavo(((0.9, 1.5, 1.6), (1.8, 2.8, 1.5), (2.4, 4.2, 1.25)), 0.12, INK)
    with posed((0.45, 0.6, 0), (0, -14, 10), 0.92):
        aspirapolvere("viola", ((-0.6, 0.2, 3.7), (-1.7, -0.5, 3.0), (-2.1, -1.2, 1.35)), mouth=("denti", 1.0), open_=0.55, tilt=24, look=(-0.6, -1, -0.3), right=(2.0, -1.0, 2.6, "aperta"), left=None, iris="ffe04a")
    rng = random.Random(7)
    for i in range(12):
        ball("briciola", (-1.75 + rng.uniform(-0.55, 0.55), -2.5 + rng.uniform(-0.25, 0.25), 0.08 + rng.uniform(0, 0.16)), rng.uniform(0.09, 0.18), flat("ffe8a0"))
    strokes((-1.75, -2.6, 0.3), (60, 90, 120), 0.45, 0.8, "ffe93a")
    drops(((1.6, -0.6, 4.6), (-0.5, -1.3, 4.4)), 0.16)
    return view((0, 0, 2.7), 59)


def card_71():
    """Spezilla lo Sbrinato: era un gelato. Ora è una bevanda."""
    ver.spiaggia()
    yield
    with posed((0, 0, 0), (0, -4, 0), 0.92):
        frullatore("rosa", "8fe0ff", 0.86, mouth="riso", tappo=False, open_=0.7, right=(2.0, -1.4, 2.9, "presa"), left=(-2.0, -1.3, 3.3, "aperta"), iris="ff7a2e")
        for x, y, z, r, c in ((0, 0, 4.9, 0.95, "8fe0ff"), (-0.45, -0.2, 5.45, 0.62, "ffffff"), (0.35, -0.1, 5.75, 0.6, "ff86ae")):
            ball("granita", (x, y, z), r, flat(c, coat=0.5))
        ball("ciliegia", (0.35, -0.2, 6.45), 0.28, flat("f04b3e", coat=0.9))
        tube("cannuccia", [(-0.6, -0.1, 5.2, 0.12), (-1.2, -0.1, 6.7, 0.12)], flat("f04b3e"), per=2)
        for x, l in ((-0.8, 0.9), (0.1, 0.6), (0.75, 1.0)):
            tube("colata", [(x, -1.05, 4.6, 0.2), (x, -1.18, 4.5 - l * 0.5, 0.18), (x, -1.12, 4.5 - l, 0.2)], flat("8fe0ff", coat=0.7))
    lathe("bicchiere", [(0, 0), (0.3, 0), (0.46, 0.95), (0, 0.9)], flat("ff86ae", coat=0.9), (1.85, -1.75, 2.3), (0, 8, 0))
    drops(((-1.5, -1.6, 1.0), (1.2, -1.6, 0.7)), 0.17)
    return view((0, 0, 3.2), 58)


def card_72():
    """Taganocchio del Salvavita: ne abbassa uno, ne saltano due."""
    centrale(0.1, wall="a8c0e0")
    yield
    with posed((-0.1, 0.1, 0), (0, 4, 0), 0.98):
        quadro("limone", mouth="denti", eyes="storti", open_=0.9, levette=(0, 1, 0, 1, 0), right=(2.0, -1.3, 4.0, "presa"), left=(-2.0, -1.6, 1.0, "aperta"), look=(0, -1, -0.7), iris="8f63ea")
        for x in (-0.48, 0.48):
            molla((x, -0.8, 1.6), (x * 1.3, -1.7, 2.0), 0.17, 3, 0.06)
    t = empty((1.95, -1.6, 4.1), (0, -24, 0), 1.0)
    tube("manico", [(0, 0, -0.6, 0.12), (0, 0, 1.3, 0.12)], flat("c98a4e"), per=2).parent = t
    lathe("martello", [(0, -0.65), (0.42, -0.65), (0.42, 0.65), (0, 0.65)], flat("f04b3e", coat=0.5), (0, 0, 1.4), (0, 90, 0), parent=t)
    for q in (-0.5, 0.5):
        lathe("fascia", [(0.44, -0.08), (0.44, 0.08)], flat("ffe04a"), (q, 0, 1.4), (0, 90, 0), parent=t)
    sparks((-0.1, -1.4, 5.7), 0.75, 5)
    return view((0, 0, 3.1), 59)


def card_73():
    """Gnoccorello il Rumoroso: sotto la doccia stona. Fuori, anche."""
    bagno(tenda=True, wall="ffe0b0", specchio=False)
    yield
    lathe("tappetino", [(0, 0), (2.0, 0), (2.0, 0.1), (0, 0.1)], flat("8f63ea"), (0, -0.4, 0))
    with posed((0.15, 0, 0.05), (0, 7, 0), 0.92):
        phon("menta", -1, mouth=("gola", 1.1), open_="dorme", right=(1.35, -1.8, 2.0, "presa"), left=(-1.9, -1.2, 1.2, "aperta"), iris="f04b3e")
        ball("asciugamano", (0.2, 0, 4.5), (1.15, 0.95, 0.4), flat("ffffff"))
        tube("asciugamano", [(-0.5, -0.1, 4.6, 0.45), (0.2, -0.1, 5.3, 0.5), (0.9, -0.1, 5.1, 0.3)], flat("ffffff"))
    t = empty((1.35, -2.1, 1.75), (0, -16, 0), 0.85)
    tube("manico", [(0, 0, -0.9, 0.13), (0, 0, 0.3, 0.13)], flat("f04b3e", coat=0.6), per=2).parent = t
    block("spazzola", (0, 0, 0.75), (0.3, 0.16, 0.55), flat("f04b3e", coat=0.6), n=3).parent = t
    for i in range(5):
        for q in (-1, 1):
            tube("setola", [(q * 0.12, -0.1, 0.4 + i * 0.17, 0.05), (q * 0.14, -0.42, 0.42 + i * 0.17, 0.05)], flat("fffaf0"), per=1, seg=6).parent = t
    notes(((-2.1, -1.0, 4.9, -10), (-1.3, -1.0, 5.9, 12), (1.7, -1.0, 5.2, 6)), "f04b3e")
    bubbles(((-2.0, -1.2, 3.6, 0.24), (2.0, -1.2, 4.2, 0.2), (1.9, -1.2, 0.9, 0.28)))
    return view((0, 0, 3.0), 60)


def card_74():
    """Truccorello lo Sbrinato: l'onda perfetta era nel suo freezer."""
    cucina(seed=2)
    yield
    wave = [(-3.6, -0.4), (3.6, -0.4), (3.6, 0.9), (2.4, 0.75), (1.0, 1.0), (-0.4, 1.6), (-1.5, 2.8), (-1.75, 4.2), (-1.1, 5.0), (-0.5, 4.85), (-0.75, 5.5), (-1.7, 5.75), (-2.8, 5.0), (-3.6, 3.4)]
    cutout(wave, "3fb0f0", (0, 0.9, 0), thick=0.4)
    cutout([(x * 0.98 - 0.35, z * 0.86 - 0.3) for x, z in wave], "8fdcff", (0, 0.6, 0), thick=0.3)
    schiuma(((-0.55, 0.4, 5.25, 0.38), (-1.1, 0.4, 5.55, 0.42), (-0.35, 0.4, 4.75, 0.28), (-1.75, 0.4, 5.6, 0.36)))
    with posed((0.45, -0.7, 1.35), (0, 14, 10), 0.72):
        frigo("arancio", mouth="riso", open_=0.75, right=(2.3, -0.9, 3.4, "aperta"), left=(-2.3, -0.9, 3.8, "aperta"), iris="2f8fd0", passo=((-1.1, -0.3, -0.05), (1.2, -0.3, -0.05)))
    t = empty((0.4, -0.75, 1.2), (0, 14, 6))
    block("asse", (0, 0, 0), (2.1, 0.62, 0.11), flat("ffe04a", coat=0.5), n=2.6).parent = t
    box("riga", (3.6, 0.2, 0.08), flat("f04b3e"), (0, -0.02, 0.08), parent=t, bevel=0.02)
    schiuma(((2.3, -1.4, 0.5, 0.42), (1.7, -1.6, 0.35, 0.4), (-1.6, -1.5, 0.75, 0.32), (0.2, -1.7, 0.3, 0.36), (-0.7, -1.6, 0.4, 0.4)))
    papera((-1.9, -1.5, 0.9), 0.7)
    return view((0, 0, 3.0), 59)


def card_75():
    """Bronfognac della Presa Multipla: tiene il piede in otto prese."""
    mare(acqua="2f8fc8")
    yield
    ends = ((-2.1, 5.2, "f04b3e"), (2.1, 5.3, "ffe04a"), (-2.25, 3.3, "7ce6bc"), (2.25, 3.2, "5fd8ff"), (-1.9, 1.3, "ff9a3c"), (1.9, 1.2, "ff86ae"))
    tubes = []
    for i, (x, z, _) in enumerate(ends):
        q = 1 if x > 0 else -1
        s = (q * 0.75, -0.2, 1.5 + (z - 1.0) * 0.12)
        tubes.append([(*s, 0.36), (x * 0.75, -0.7, z * 0.55 + 0.1, 0.26), (x * 1.08, -1.0, z - 0.9, 0.2), (x, -1.1, z - 0.15, 0.15)])
    gadget([((0, 0, 3.3), (1.45, 1.15, 1.45), (0, 0, 0), 4, 2.4), ((0, 0, 1.4), (1.15, 0.95, 0.9))], tubes, "viola", (0, 3.6, 0.48), (0, 2.6, 2.6), (1, 0, 1), mouth="riso", open_=0.75, iris="ffe04a")
    for x, z, c in ends:
        spina((x, -1.1, z - 0.2), (0, 12 if x > 0 else -12, 0), 0.8, c)
    for x in (-0.55, 0, 0.55):
        presa((x, -0.98 if x == 0 else -0.86, 1.5), 0.25)
    sparks((0, 0.3, 5.6), 0.7)
    puddle(0, -0.4, 2.1, 1.2, "8fd8f4")
    return view((0, 0, 3.0), 59)


def card_76():
    """Zumlauro lo Sbrinato: ha conquistato il freezer. Il freezer si sta arrendendo."""
    _buio[0] = 0
    ver.sky("8fc8f4")
    ver.cloud(-2.6, 8.2, 1.1)
    ver.cloud(2.8, 6.4, 0.9)
    for x, y, r, h, c in ((-4.5, 8.2, 3.6, 5.2, "b4d4f4"), (4.4, 8.4, 4.0, 6.0, "a4c8f0")):
        cutout([(-r, 0), (r, 0), (r * 0.35, h * 0.7), (0, h), (-r * 0.45, h * 0.62)], c, (x, y, -0.5), thick=0.2)
    yield
    for pts, c, y in (([(-3.4, -1.2), (3.4, -1.2), (2.6, 0.5), (1.7, 1.2), (1.15, 2.25), (-1.0, 2.3), (-1.7, 1.1), (-2.7, 0.3)], "d8f2ff", 0), ([(-3.4, -1.2), (0.5, -1.2), (-0.2, 0.7), (0.15, 1.5), (-1.0, 2.2), (-1.7, 1.0), (-2.7, 0.2)], "a4dcff", -0.55)):
        cutout(pts, c, (0, y, 0), thick=1.1)
    ghiaccioli(-2.6, 2.6, -0.8, 0.5, 7, 0.9)
    with posed((0.1, -0.2, 2.2), (0, 4, 0), 0.72):
        phon("rosso", 1, mouth="riso", open_=0.7, right=(1.9, -1.0, 1.8, "aperta"), left=(-1.6, -1.2, 2.6, "presa"), iris="2f8fd0", aria="ff9a5a")
        tube("sciarpa", [(math.cos(a) * 0.62 - 0.4, math.sin(a) * 0.6, 2.35, 0.2) for a in (i * math.tau / 12 for i in range(13))], flat("ffe04a"), per=3)
    bandiera((-1.35, -1.0, 3.5), (0, -8, 0), 0.72, "ff9a3c", h=3.4)
    drops(((-1.4, -1.7, 0.9), (0.5, -1.7, 1.3), (1.6, -1.7, 0.6), (-0.3, -1.7, 0.2)), 0.18)
    return view((0.1, 0, 2.9), 58)


def letto(at=(0, 0, 0), coperta="5fb8f0", size=1.0):
    with posed(at, size=size):
        box("testiera", (4.6, 0.3, 2.6), flat("a8603a", coat=0.4), (0, 1.6, 1.3), bevel=0.12)
        box("materasso", (4.2, 3.0, 0.7), flat("ffffff"), (0, 0, 0.7), bevel=0.18)
        box("coperta", (4.36, 2.1, 0.8), flat(coperta), (0, -0.55, 0.74), bevel=0.2)


def card_77():
    """Riruzilla il Rumoroso: sono le sei. Di domenica."""
    stanza("a89ad8", ("8a7ab8", "7a6aa8"), 0.4, tile=1.9)
    finestra((-1.9, 4.5, 6.3), 1.7, 2.0, cielo="ffc890")
    yield
    letto((0.1, -0.6, 0), size=1.0)
    with posed((0, 0.2, 1.35), (0, 0, 0), 0.52):
        tostapane("crema", None, mouth="urlo", foot=False, open_=0.98, pupil=0.24, right=(2.4, -1.4, 3.0, "aperta"), left=(-2.4, -1.4, 3.0, "aperta"), look=(0, -1, 0.8))
        tube("berretto", [(0, 0, 2.4, 0.95), (0.4, 0, 3.0, 0.55), (1.3, 0, 2.9, 0.2)], flat("7ce6bc"))
    with posed((0, -0.4, 3.35), (0, -10, 0), 0.72):
        sveglia("rosso", mouth="gola", open_=0.75, tilt=20, right=(2.3, -1.0, 3.4, "aperta"), left=(-2.3, -1.0, 3.2, "aperta"), iris="ffb52e")
    waves((1.3, -0.9, 6.0), 35, 2, 0.4, 0.4, 0.6, "ffe93a", 0.11)
    waves((-1.5, -0.9, 5.6), 145, 2, 0.4, 0.4, 0.6, "ffe93a", 0.11)
    return view((0, 0, 3.3), 58)


def card_78():
    """Tadorso della Centrifuga: pulisce il pavimento con la testa."""
    palco("4a90d9", ("ff5f8a", "7ce6bc", "ffe04a"))
    yield
    lathe("pedana", [(0, 0), (2.5, 0), (2.4, 0.14), (0, 0.16)], flat("ffe04a", coat=0.5), (0, -0.4, 0))
    with posed((0.1, -0.2, 4.7), (0, 168, 0), 1.0):
        robottino("menta", "f04b3e", mouth="riso", z=2.3, open_=0.8, right=(2.1, -0.8, 4.4, "aperta"), left=(-2.1, -0.8, 4.4, "aperta"), iris="8f63ea", foot=True, passo=((-1.6, -0.2, -0.7), (1.0, -0.3, -1.2)))
    for r, z in ((2.35, 0.75), (2.1, 1.3)):
        for a0 in (200, 300):
            tube("giro", [(math.cos(math.radians(a0 + i * 8)) * r, -0.2 + math.sin(math.radians(a0 + i * 8)) * r * 0.7, z, 0.08) for i in range(7)], flat("ffffff", glow=1), seg=8)
    notes(((-2.1, -1.0, 5.4, -10), (1.5, -1.0, 5.9, 8)), "ffffff")
    return view((0.1, 0, 3.2), 56)


def card_79():
    """Morzzipone del Libretto Perso: "vedo... vedo... pagina quattro"."""
    stanza("8a4a9a", ("7a4a8a", "6a3f7a"), 0.2, band="ffe04a")
    for i in range(-4, 5):
        tube("tenda", [(i * 0.95, 4.2, 10, 0.5), (i * 0.95 * 1.05, 4.2, 0, 0.55)], F("c84a7a" if i % 2 else "8f63ea"), per=2)
    for x, z in ((-2.0, 6.6), (2.1, 7.0), (0.3, 7.4)):
        stella((x, 3.4, z), 0.35)
    yield
    with posed((0, 0.6, 0.95), (0, -3, 0), 1.0):
        scopa("limone", mouth="oh", open_=0.75, look=(0, -1, -0.6), right=(1.75, -1.9, 1.6, "aperta"), left=(-1.75, -1.9, 1.6, "aperta"), iris="8f63ea")
        tube("fascia", [(math.cos(a) * 0.95, 0.1 + math.sin(a) * 0.8, 3.95, 0.24) for a in (i * math.tau / 14 for i in range(15))], flat("f04b3e"), per=3)
        for i in range(-2, 3):
            ball("moneta", (i * 0.32, -0.95 + abs(i) * 0.08, 3.78), 0.13, flat("f7c23a", coat=0.9))
    lathe("tavolo", [(0, 0), (2.2, 0), (2.0, 1.15), (0, 1.15)], flat("4a3a9a"), (0, -1.9, 0))
    for i in range(7):
        a = math.pi + (i + 0.5) * math.pi / 7
        stella((math.cos(a) * 2.12, -1.9 + math.sin(a) * 2.12, 0.55), 0.2, "ffe04a")
    lathe("base", [(0, 0), (0.6, 0), (0.42, 0.25), (0, 0.25)], flat("f7c23a", coat=0.8), (0, -2.1, 1.15))
    ball("sfera", (0, -2.1, 1.95), 0.72, flat("a8ecff", coat=0.9))
    libretto((0, -2.86, 1.95), (0, -8, 0), 0.4, "f04b3e", False)
    return view((0, 0, 3.1), 59)


def card_80():
    """Bronneldo Classe Energetica Z: per lui uno spuntino è un contatore intero."""
    cucina(seed=5, wall="ffd8c0", mobili="e08a6a")
    yield
    with posed((0, 0.6, 0.2), (0, 0, 0), 1.02):
        congelatore("viola", coperchio=None, pieno=False, mouth=("grande", 0, 1.35, 1.25, 0.5), eyes=((-0.55, -1.0, 3.35, 0.5, 0.75), (0.55, -1.0, 3.35, 0.5, 0.75)), right=(2.1, -1.7, 2.9, "presa"), left=(-2.0, -1.6, 1.7, "presa"), iris="ffe04a", look=(0, -1, -0.3), h=2.9)
        cutout([(-0.85, 0.1), (0.85, 0.1), (0.95, -0.55), (0, -0.95), (-0.95, -0.55)], "fffaf0", (0, -1.25, 0.95), (-6, 0, 0), thick=0.1)
    box("tavolo", (6.4, 1.8, 0.3), flat("c98a4e", coat=0.4), (0, -2.2, 0.35), bevel=0.05)
    lathe("piatto", [(0, 0), (0.7, 0), (1.35, 0.25), (1.3, 0.32), (0, 0.12)], flat("fffaf0", coat=0.6), (0.2, -2.3, 0.5))
    rng = random.Random(6)
    for i in range(12):
        a = rng.uniform(0, math.tau)
        pts = [(0.2 + math.cos(a + j * 1.3) * rng.uniform(0.3, 0.95), -2.3 + math.sin(a + j * 1.3) * rng.uniform(0.2, 0.7), 0.8 + rng.uniform(0, 0.4), 0.11) for j in range(5)]
        tube("spaghetti", pts, flat(("f04b3e", "ffe04a", "4a90d9", INK)[i % 4], coat=0.4), seg=8)
    ladle((1.9, -2.3, 3.75), (0, 14, 0), 0.8, "forchetta", "c4cad8")
    cavo(((1.75, -2.4, 3.2), (1.7, -2.5, 2.2), (1.2, -2.6, 1.3)), 0.1, "f04b3e")
    cavo(((0.5, -1.5, 1.6), (0.75, -2.1, 1.3), (0.6, -2.4, 0.9)), 0.12, "ffe04a")
    cavo(((-0.4, -1.5, 1.55), (-0.75, -2.2, 1.4), (-1.5, -2.6, 1.25)), 0.12, "4a90d9", (0, -60, 0))
    return view((0, 0, 2.7), 56)


def card_81():
    """Sgratoffo del Libretto Perso: scavi, giorno 312. C'è anche in piemontese."""
    cantina(0.3, wall="a07a5a", ragnatele=False)
    ball("alone", (1.6, 4.2, 4.2), (1.7, 0.1, 1.8), flat("ffe08a", glow=1))
    yield
    with posed((-0.75, 0.2, 0), (0, -5, 14), 0.9):
        caffe("rosso", mouth="urlo", open_=0.98, pupil=0.32, versa=False, right=(2.0, -1.4, 3.6, "aperta"), left=(-1.8, -1.3, 1.9, "presa"), look=(0.7, -1, 0.0), iris="4fa84a")
        lathe("casco", [(1.5, 0), (1.15, 0.1), (1.05, 0.6), (0.6, 0.95), (0, 1.0)], flat("ffe04a", coat=0.7), (0, 0, 5.35))
        lathe("lampada", [(0, 0), (0.36, 0), (0.42, 0.24), (0, 0.24)], flat("fffbd0", glow=1), (0, -1.0, 5.75), (90, 0, 0))
    lathe("piedistallo", [(0, 0), (0.95, 0), (0.95, 0.3), (0.65, 0.4), (0.65, 2.0), (0.95, 2.1), (0.95, 2.4), (0, 2.4)], flat("d8c4a0"), (1.65, -0.9, 0), seg=8)
    libretto((1.65, -1.0, 3.35), (0, 6, 0), 0.95, "f7c23a", False)
    strokes((1.65, -0.9, 3.35), (30, 60, 90, 120, 150), 1.1, 1.55, "ffe93a")
    tube("piccone", [(-2.3, -1.4, 0.7, 0.12), (-2.0, -1.5, 2.9, 0.12)], flat("9a6236"), per=2)
    tube("punta", [(-2.75, -1.5, 2.65, 0.05), (-2.0, -1.5, 3.05, 0.2), (-1.3, -1.5, 2.7, 0.05)], flat(STEEL, coat=0.8))
    return view((0, 0, 3.0), 58)


def card_82():
    """Frozzimino lo Sbrinato: ogni sei mesi, contropelo."""
    bagno()
    yield
    with posed((0, 0.3, 0), (0, -5, 6), 1.02):
        frigo("rosso", mouth=("sorriso", 0, 2.75, 0.55, 0.14), open_=0.45, right=(1.75, -1.7, 2.6, "presa"), left=(-1.9, -1.4, 3.4, "aperta"), iris="2f8fd0", handles=False)
        for i in range(9):
            x = -1.2 + i * 0.3
            q = 1.0 - abs(x) * 0.35
            if x > 0.65:
                continue
            tube("barba", [(x, -1.0, 2.45 - (0.1 if abs(x) < 0.7 else -0.35), 0.24), (x * 0.95, -1.3, 1.7, 0.24), (x * 0.7, -1.4, 1.7 - q * 0.95, 0.03)], flat("d8f4ff" if i % 2 else "ffffff", coat=0.8))
        for q in (-1, 1):
            tube("baffo", [(q * 0.05, -1.1, 3.02, 0.14), (q * 0.55, -1.12, 3.0, 0.17), (q * 1.0, -1.0, 3.16, 0.04)], flat("ffffff", coat=0.7))
    t = empty((1.5, -2.05, 2.5), (0, 40, 0), 0.95)
    tube("manico", [(0, 0, -0.9, 0.13), (0, 0, 0.5, 0.13)], flat("ffe04a", coat=0.6), per=2).parent = t
    box("rasoio", (0.95, 0.24, 0.3), flat(STEEL, coat=0.9), (0, 0, 0.62), parent=t, bevel=0.05)
    for x, z, s in ((1.0, 0.75, 0.42), (1.75, 0.2, 0.5), (0.3, 0.2, 0.42), (1.2, 0.2, 0.36)):
        cubetto((x, -2.0, z), s, (20, x * 50, 15), "d8f4ff")
    return view((0, 0, 3.0), 58)


def card_83():
    """Gnogazilla Classe Energetica Z: due ore di pedali, tre secondi di luce."""
    salotto(sofa=False, wall="ffb8a8", lampada=False)
    yield
    red, steel = flat("f04b3e", coat=0.7), flat(STEEL, coat=0.8)
    wheel((-0.1, -0.7, 0.85), 0.85, 0.24, "ffe04a", (0, 0, 72))
    for a, b, r in (((-0.1, -0.7, 0.85), (0.9, 0.4, 1.3), 0.13), ((0.9, 0.4, 1.3), (1.0, 0.5, 0.15), 0.13), ((-0.1, -0.7, 0.85), (-0.75, -0.8, 2.5), 0.12), ((0.9, 0.4, 0.15), (-0.5, -0.4, 0.15), 0.12)):
        tube("telaio", [(*a, r), (*b, r)], red, per=2)
    tube("manubrio", [(-1.7, -1.1, 2.6, 0.1), (-0.75, -0.8, 2.6, 0.1), (0.1, -1.2, 2.6, 0.1)], steel)
    with posed((0.35, 0.5, 1.15), (0, -8, -14), 0.88):
        ventilatore("menta", ("ff9a3c", "ffe04a"), h=3.3, mouth=("denti", 1.1), open_=0.6, tilt=-16, pale=6, r=1.9, right=(0.6, -1.7, 1.4, "presa"), left=(-1.7, -1.6, 1.3, "presa"), iris="f04b3e", passo=((-0.9, -1.2, -0.6), (0.5, -1.3, -1.0)))
    cavo(((1.0, 0.0, 0.4), (1.8, -1.2, 0.15), (2.1, -1.5, 0.8), (1.95, -1.5, 1.7)), 0.09, INK)
    lathe("attacco", [(0, 0), (0.22, 0), (0.24, 0.4), (0, 0.4)], steel, (1.95, -1.5, 1.6))
    ball("lampadina", (1.95, -1.5, 2.35), (0.42, 0.42, 0.46), flat("fff27a", glow=1))
    strokes((1.95, -1.5, 2.35), (0, 45, 90, 135, 180), 0.6, 0.85, "ffe93a", 0.07)
    drops(((-1.6, -1.2, 5.3), (1.9, -1.0, 5.0), (-2.1, -1.2, 4.0)), 0.17)
    return view((0, 0, 3.1), 58)


def card_84():
    """Grubipone il Rumoroso: i vicini ballano. Di rabbia."""
    palco("8f63ea", ("7ce6bc", "ff5f8a", "5fd8ff"))
    yield
    for q in (-1, 1):
        box("cassa", (1.5, 1.2, 3.4), flat(INK, coat=0.3), (q * 2.15, 1.6, 1.7), bevel=0.08)
        for z, r in ((1.05, 0.55), (2.45, 0.4)):
            lathe("cono", [(0, 0.1), (r * 0.4, 0.06), (r, 0), (r, -0.1), (0, -0.1)], flat("ffe04a" if z > 2 else "f04b3e", coat=0.4), (q * 2.15, 0.95, z), (90, 0, 0))
    with posed((0, 0, 0.5), (0, 5, 0), 0.98):
        giradischi("limone", mouth=("riso", 1.3), open_=0.6, h=2.0, right=(1.5, -0.9, 3.9, "punta"), left=(-2.2, -1.2, 3.6, "aperta"), disco="f04b3e", iris="8f63ea")
        shades((0, -1.4, 1.95), 0.95, (0, 0, 0))
    notes(((-1.8, -1.0, 5.8, -10), (0.0, -1.0, 6.2, 8), (1.8, -1.0, 5.6, 14)), "ffffff")
    return view((0, 0, 3.0), 65)


def frigo_aperto(at, size=1.0, color="8fb8d8"):
    """Un frigo aperto e acceso, senza faccia: cibo sui ripiani, la porta a destra."""
    with posed(at, size=size):
        block("frigo", (0, 0, 2.6), (1.5, 1.0, 2.6), flat(tono(color)), n=9)
        box("luce", (2.5, 0.1, 4.6), flat("fff6c0", glow=1), (0, -1.0, 2.6), bevel=0.05)
        for z in (1.4, 2.6, 3.8):
            box("ripiano", (2.5, 0.5, 0.12), flat("a8c8e0"), (0, -1.05, z), bevel=0.02)
        pollo((-0.4, -1.2, 2.66), 0.75)
        cutout([(-0.6, 0), (0.6, 0), (0.6, 0.6)], "ffd23a", (0.5, -1.2, 1.46), thick=0.5)
        for x, c in ((-0.8, "f04b3e"), (-0.3, "7ce6bc"), (0.75, "8f63ea")):
            lathe("barattolo", [(0, 0), (0.24, 0), (0.24, 0.6), (0, 0.7)], flat(c, coat=0.5), (x, -1.2, 3.86), seg=16)
        box("porta", (1.9, 0.3, 5.0), flat(tono(color)), (2.35, -1.5, 2.6), (0, 0, -42), bevel=0.1)


def card_85():
    """Talauro del Black-out: ladro di formaggio, alibi tostato."""
    cucina(0.72, seed=2, finestra_=False)
    frigo_aperto((1.05, 2.9, 0), 1.15)
    yield
    pat = lambda p, n: "2a2440" if abs(p.z - 1.95) < 0.42 + 0.06 * math.sin(p.x * 3) and p.y < -0.2 else None  # noqa: E731
    with posed((-0.5, -0.6, 0), (0, -8, -10), 0.98):
        tostapane("crema", None, mouth="riso", open_=0.75, look=(0.8, -1, 0.2), pattern=pat, right=(1.9, -1.4, 2.9, "presa"), left=(-1.8, -1.5, 1.7, "presa"), iris="f04b3e", passo=((-0.9, -0.3, 0), (1.1, -0.9, 0)))
        for y in (-0.34, 0.36):
            pollo((-0.1, y, 2.75), 0.75) if y < 0 else None
        cutout([(-0.6, 0), (0.6, 0), (0.6, 0.7)], "ffd23a", (0.95, 0.2, 2.65), (0, -10, 0), thick=0.4)
    cutout([(-0.7, 0), (0.7, 0), (0.7, 0.8)], "ffd23a", (1.45, -2.1, 3.0), (0, -8, 0), thick=0.5)
    for x, z in ((1.2, 3.2), (1.75, 3.25), (1.9, 3.5)):
        ball("buco", (x, -2.36, z), 0.09, flat("d89a1e"))
    ball("sacco", (-1.95, -2.2, 0.95), (0.75, 0.6, 0.85), flat("b88a5a"))
    tube("sacco", [(-1.95, -2.2, 1.6, 0.3), (-1.9, -2.2, 2.0, 0.18)], flat("b88a5a"))
    return view((0.1, 0, 2.9), 58)


def card_86():
    """Bronfoffo Fuori Garanzia: dieci perdite, sei mani, un'idraulica al telefono."""
    bagno(wall="c8e4b8", specchio=False)
    puddle(0, -1.0, 2.6, 1.4, "8fdcff")
    yield

    with posed((0, 0.2, 0), (0, 4, 0), 1.0):
        boiler("arancio", mouth="urlo", eyes="storti", open_=0.98, pupil=0.27, iris="2f8fd0", right=(0.75, -1.75, 1.3, "aperta"), left=(-0.8, -1.75, 2.3, "aperta"), more=((2.0, -0.9, 5.1, "aperta", 0.6), (-2.05, -0.9, 4.6, "aperta", 0.5)), tubi=True)
        cerotto((0.8, -1.2, 5.3), 30, 0.8, (-20, 0))

    for a, b in (((1.35, -0.8, 3.9), (2.6, -1.4, 3.2)), ((-1.35, -0.8, 3.4), (-2.6, -1.4, 2.3)), ((1.3, -0.9, 2.4), (2.4, -1.5, 1.0)), ((-0.9, 0, 6.0), (-1.9, -0.6, 6.3))):
        ver.spray(a, b, 4, 0.3, "5fc8ff", 0.09)
    return view((0, 0, 3.2), 58)


def card_87():
    """Bubibrax della Presa Multipla: i piccoli hanno sempre fame di corrente."""
    salotto(0.2, sofa=False, wall="ffc8d8", lampada=False)
    ball("tappeto", (0, -0.9, 0.0), (3.3, 2.1, 0.08), flat("7ab8a8"))
    yield
    with posed((0, 0.2, 0.1), (0, -4, 0)):
        gadget([((0.35, 0, 1.15), (2.35, 0.75, 0.95), (0, 0, 0), 4, 4), ((-1.55, -0.1, 2.35), (1.05, 0.8, 1.1), (0, 0, 0), 4, 3)], [[(2.4, 0, 1.0, 0.3), (2.75, 0, 1.6, 0.16), (2.45, 0, 2.2, 0.08)]], "rosa", (-1.55, 2.65, 0.38), (-1.55, 1.95, 1.9), (2.0, -0.2, 1.3), mouth="riso", open_=0.42, iris="8f63ea", look=(0.5, -1, -0.5))
        for i in range(4):
            presa((-0.2 + i * 0.72, -0.78, 1.45), 0.29)
    heart((0.6, -0.4, 4.0), 0.7)
    heart((1.5, -0.4, 4.7), 0.5)
    for i, (x, c, e) in enumerate(((-1.35, "menta", "dorme"), (-0.35, "limone", 0.5), (0.75, "viola", "dorme"), (1.75, "arancio", 0.6))):
        with posed((x, -2.0 - 0.15 * (i % 2), 0), (0, (-1) ** i * 5, 0), 0.3):
            tostapane(c, None, mouth="riso", open_=e, look=(0, -1, 0.5))
        cavo(((x, -1.8, 0.85), (x + 0.1, -1.6, 1.3), (-0.2 + i * 0.72, -0.85, 1.55)), 0.075, monsters.COLORS[c][0])
    return view((0, 0, 2.2), 62)


def card_88():
    """Sgrabimino Classe Energetica Z: impostato su "agosto". Quello australe."""
    salotto(0.1, wall="a8d0f0", divano="6a8ad8", lampada=False)
    for x, z, w in ((-1.4, 7.15, 1.3), (0.2, 3.15, 2.4), (-2.4, 2.15, 0.5), (2.8, 2.15, 0.5)):
        ball("neve", (x, 3.5 if z < 7 else 4.4, z), (w, 0.6, 0.22), flat("ffffff"))
    for x, y, r in ((-2.4, 1.6, 1.3), (2.4, 1.2, 1.5), (0, 2.2, 1.6)):
        ball("neve", (x, y, -0.1), (r, 1.0, 0.5), flat("f4faff"))
    yield
    with posed((-0.1, 0.4, 0.45), (0, -4, 0), 0.94):
        condizionatore("menta", freddo=True, z=4.5, h=1.95, open_=0.6, right=(2.1, -1.3, 3.2, "aperta"), left=(-2.1, -1.3, 3.0, "aperta"), iris="2f8fd0", mouth=("grande", 0, 4.05, 1.3, 0.3))
        ghiaccioli(-2.1, 2.1, -0.4, 3.65, 9, 0.6)

        ball("cuffia", (0, 0, 5.55), (1.1, 0.7, 0.55), flat("f04b3e"))
        ball("pompon", (0, 0, 6.2), 0.3, flat("fffaf0"))
        tube("risvolto", [(-1.1, -0.35, 5.45, 0.2), (0, -0.7, 5.42, 0.22), (1.1, -0.35, 5.45, 0.2)], flat("fffaf0"))
    pinguino((-1.35, -1.9, 0), 0.95, 12)
    pinguino((1.4, -1.7, 0), 0.75, -14)
    ver.snow(26, 5)
    return view((0, 0, 3.2), 58)


def card_89():
    """Rilalauro lo Sbrinato: gli inquilini se ne vanno. Con le valigie."""
    cucina(seed=3, mobili="7ab8a8", wall="d8f0e4")
    puddle(-0.5, -0.8, 2.5, 1.2, "8fdcff")
    yield
    with posed((-0.75, 0.6, 0), (0, -5, 10), 1.05):
        frigo("viola", mouth="muso", open_=0.55, tilt=-22, right=(2.0, -1.3, 3.6, "presa"), left=(-1.8, -1.2, 1.4, "aperta"), look=(0.5, -1, -0.5), iris="2f8fd0")
        ghiaccioli(-1.25, 1.25, -1.0, 3.1, 6, 0.45)
    cutout([(-0.5, 0.3), (0.5, 0.3), (0.45, -0.45), (0.1, -0.35), (-0.4, -0.5)], "ffffff", (1.35, -1.2, 3.55), (0, 14, 0), 1.0, 0.1)
    pinguino((0.35, -1.7, 0), 0.92, 14, "f04b3e")
    pinguino((1.95, -1.1, 0), 0.8, 8, "ffe04a")
    pinguino((-1.0, -2.2, 0), 0.66, 6, "ff9a3c")
    drops(((-1.8, -1.0, 3.8), (0.4, -1.2, 5.3)), 0.17)
    return view((0, 0, 2.9), 58)


def card_90():
    """Morrunocchio Classe Energetica Z: ne ha bevuto uno. Per litro."""
    cucina(seed=5, wall="fff0b8", mobili="8a6a5a")
    yield

    with posed((0, 0.1, 0.15), (0, -5, 0), 0.94):
        caffe("arancio", mouth=("denti", 1.3), eyes=((-0.62, 4.15, 0.55), (0.62, 4.15, 0.68)), open_=0.98, pupil=0.2, iris="8a5a3e", versa=True, right=(2.1, -1.4, 4.6, "presa"), left=(-2.1, -1.4, 4.2, "presa"), more=((2.05, -1.5, 2.3, "presa", -0.5), (-2.05, -1.5, 1.9, "presa", -0.5)))
    for x, z, c, r in ((1.75, 4.55, "f04b3e", 10), (-2.0, 4.1, "7ce6bc", -12), (1.9, 2.25, "ffe04a", 8), (-2.0, 1.85, "5fb8f0", -8)):
        tazza((x, -1.8, z), 0.85, c, rot=(0, r, 0))
        steam(((x, -1.7, z + 1.2, 0.18),))
    for i, (x, y) in enumerate(((-1.5, -2.4), (1.5, -2.5), (0.7, -2.7))):
        tazza((x, y, 0.3), 0.7, ("fffaf0", "ff86ae", "fffaf0")[i], rot=(0, 90 if i == 1 else 0, 0))
    strokes((0, -0.4, 3.3), (172, 188, 8, -8), 1.85, 2.2, "f04b3e")
    return view((0, 0, 3.1), 62)


def card_91():
    """Bronbimino il Bruciatore: in orario. È l'unica cosa che fa paura."""
    par.outdoors("tramonto")
    _buio[0] = 0
    box("prato", (60, 40, 0.2), flat("a8c860"), (0, 8, -0.1), bevel=0.01)
    for x, r, c in ((-4, 3.4, "7fae50"), (3.6, 4.0, "6f9e48")):
        ball("collina", (x, 11, 0), (r * 1.2, 1, r * 0.7), flat(c))
    for i in range(8):
        box("traversa", (3.8, 0.42, 0.16), flat("8a5a34"), (0, -2.8 + i * 1.15, 0.05), bevel=0.03)
    for q in (-1, 1):
        box("rotaia", (0.2, 14, 0.24), flat(STEEL, coat=0.8), (q * 1.25, 3, 0.2), bevel=0.03)
    yield
    for q in (-1, 1):
        for y, r in ((-0.5, 0.75), (1.3, 0.75)):
            wheel((q * 1.35, y, 0.95), r, 0.3, "ffe04a")
    box("telaio", (2.6, 3.2, 0.4), flat("3a3048"), (0, 0.4, 1.15), bevel=0.05)
    cutout([(-1.5, 0), (1.5, 0), (1.15, 0.85), (-1.15, 0.85)], "ffe04a", (0, -1.6, 0.25), (-18, 0, 0), thick=0.25)
    with posed((0, 0.2, 1.0), (0, -4, 0), 0.92):
        bollitore("rosso", mouth="gola", open_=0.85, foot=False, base=False, z0=0.1, right=(2.1, -1.0, 3.6, "presa"), left=(-2.0, -1.2, 1.2, "presa"), iris="ffb52e", verso=-1)
        lathe("fumaiolo", [(0, 0), (0.36, 0), (0.36, 0.75), (0.6, 1.15), (0.6, 1.35), (0, 1.2)], flat("3a3048", coat=0.5), (0.1, 0.1, 3.5))
    for x, z, s in ((0.5, 5.9, 0.6), (1.2, 6.5, 0.7), (0.2, 6.9, 0.65)):
        puff((x, 0.6, z), s, "ffffff", 2)
    lathe("campanella", [(0.55, 0), (0.42, 0.15), (0.3, 0.55), (0, 0.65)], flat("f7c23a", coat=0.9), (1.95, -0.9, 3.45))
    return view((0, 0, 3.4), 58)


def card_92():
    """Grubizilla il Bruciatore: brucia calorie. E anche la corda."""
    balcone("giorno", panni=False)
    yield
    with posed((0, 0.1, 1.15), (0, 5, 0), 0.82):
        stufetta("rosso", mouth="riso", open_=0.8, right=(2.0, -1.0, 3.9, "aperta"), left=(-2.0, -1.0, 3.9, "aperta"), iris="ffb52e", passo=((-0.9, -0.7, 0.35), (0.9, -0.7, 0.35)))
    tube("corda", [(-2.05, -0.9, 1.6, 0.12), (-1.2, -1.3, 0.55, 0.12), (0, -1.5, 0.25, 0.12), (1.2, -1.3, 0.55, 0.12), (2.05, -0.9, 1.6, 0.12)], flat(INK, coat=0.5))
    omino((-1.75, -1.3, 0), 0.42, "limone", mouth="riso", right=(1.9, -1.0, 3.4, "aperta"), left=(-1.0, -1.4, 3.6, "presa"))
    omino((1.75, -1.3, 0), 0.42, "menta", mouth="riso", left=(-1.9, -1.0, 3.4, "aperta"), right=(1.0, -1.4, 3.6, "presa"))
    drops(((-1.7, -0.8, 5.3), (1.8, -0.8, 5.5)), 0.18)
    flame((-0.5, 0.2, 4.6), 0.55, 0)
    flame((0.4, 0.2, 4.6), 0.7, 0)
    return view((0, 0, 2.9), 59)


def telecomando(at, rot=(0, 0, 0), size=1.0):
    t = empty(at, rot, size)
    box("telecomando", (1.1, 0.4, 3.2), flat("3a4058", coat=0.4), (0, 0, 0), parent=t, bevel=0.14)
    ball("rosso", (0, -0.24, 1.2), (0.26, 0.12, 0.26), flat("f04b3e", coat=0.8)).parent = t
    for i in range(3):
        for j in range(3):
            box("tasto", (0.24, 0.14, 0.24), flat(("ffe04a", "7ce6bc", "ffffff")[j]), (-0.32 + i * 0.32, -0.2, 0.5 - j * 0.45), parent=t, bevel=0.04)
    return t


def card_93():
    """Gnorsoffo Fuori Garanzia: l'ha trovato lui. Ora comanda lui."""
    salotto(wall="c8a8e0", divano="7a5ab8", quadro_=False)
    yield
    with posed((-0.55, 0.3, 0), (0, -6, 12), 0.94):
        televisore("limone", mouth="riso", open_=0.65, tilt=16, right=(2.05, -1.5, 2.6, "presa"), left=(-1.9, -1.4, 1.2, "aperta"), iris="8f63ea", look=(0.6, -1, 0))
        cerotto((0.9, -0.98, 3.25), 25, 0.75)
    telecomando((1.6, -1.75, 2.75), (0, 10, 0), 1.05)
    for i in range(3):
        fulmine((1.0 + i * 0.6, -1.5, 5.4 + (i % 2) * 0.4), 0.4, -20 + i * 20)
    return view((0, 0, 2.9), 59)


def card_94():
    """Bronvenio lo Sbrinato: dentro bolle, fuori batte i denti."""
    salotto(0.1, wall="a8c4e8", lampada=False, sofa=False, quadro_=False)
    finestra((-1.9, 4.5, 5.6), 2.0, 2.3, neve_=True)
    yield
    pat = lambda p, n: ("f04b3e" if int((p.z + 0.15 * abs(math.sin(p.x * 5))) * 2.6) % 3 else "fffaf0") if p.z < 2.75 else None  # noqa: E731
    with posed((0.15, 0, 0), (0, 4, 0), 1.0):
        boiler("menta", mouth=("denti", 1.0), open_=0.6, right=(0.95, -1.8, 2.0, "presa"), left=(-0.95, -1.8, 1.6, "presa"), iris="2f8fd0", pattern=pat, tubi=False)
        ball("cuffia", (0, 0, 5.35), (1.2, 1.15, 0.75), flat("4a90d9"))
        tube("risvolto", [(math.cos(a) * 1.28, math.sin(a) * 1.25, 5.15, 0.24) for a in (i * math.tau / 14 for i in range(15))], flat("fffaf0"), per=2)
        ball("pompon", (0, 0, 6.2), 0.38, flat("fffaf0"))
        tube("sciarpa", [(math.cos(a) * 1.3, math.sin(a) * 1.3, 2.82, 0.27) for a in (i * math.tau / 14 for i in range(15))], flat("ffe04a"), per=2)
        tube("sciarpa", [(0.7, -1.3, 2.75, 0.24), (0.9, -1.5, 2.1, 0.28), (1.0, -1.5, 1.3, 0.3)], flat("ffe04a"), squash=0.5)
    strokes((0.15, -0.6, 3.6), (172, 188, 8, -8), 1.7, 2.1)
    tazza((-1.9, -1.8, 0), 0.9, "f04b3e")
    steam(((-1.9, -1.7, 1.1, 0.2),))
    return view((0, 0, 3.1), 59)


def card_95():
    """Blabubrax della Centrifuga: mille e duecento giri. In salotto."""
    balcone("giorno", panni=True)
    yield
    with posed((0, 0, 0.1), (0, 9, 0), 0.92):
        lavatrice("rosa", oblo="viso", mouth="riso", open_=0.7, right=(1.5, -0.9, 5.0, "aperta"), left=(-1.6, -0.9, 5.0, "aperta"), iris="8f63ea", acqua="8fdcff")
    for z, a, c, r in ((0.5, 7, "ffe04a", 2.15), (0.85, -5, "4fcf8a", 2.05)):
        t = empty((0, 0, z), (0, a, 0))
        for i in range(12):
            q0, q1 = i * math.tau / 12, (i + 1) * math.tau / 12
            tube("cerchio", [(math.cos(q0 + (q1 - q0) * j / 3) * r, math.sin(q0 + (q1 - q0) * j / 3) * 1.65, 0, 0.13) for j in range(4)], flat(c if i % 2 else "fffaf0", coat=0.6), per=2).parent = t
    calzino((-2.0, -1.4, 5.3), (0, -30, 0), 0.65, "ffe04a")
    calzino((2.0, -1.4, 5.8), (0, 40, 0), 0.6, "4a90d9")
    return view((0, 0, 3.0), 59)


def card_96():
    """Taldonzolo della Centrifuga: il giro completo, con zucchero."""
    ver.fiera()
    yield
    lathe("piatto", [(0, 0), (2.4, 0), (2.7, 0.22), (2.6, 0.3), (0, 0.22)], flat("ffe04a", coat=0.6), (0, 0, 0))
    lathe("tazza", [(0, 0.25), (1.2, 0.25), (1.85, 1.0), (2.05, 2.2), (1.85, 2.2), (1.6, 1.9), (0, 1.9)], flat("ff86ae", coat=0.7), (0, 0, 0))
    lathe("bordo", [(1.9, 2.05), (2.16, 2.05), (2.16, 2.3), (1.9, 2.3), (1.9, 2.05)], flat("fffaf0", coat=0.5), (0, 0, 0))
    for i in range(7):
        a = math.pi + (i + 0.5) * math.pi / 7
        ball("pallino", (math.cos(a) * 1.9, math.sin(a) * 1.9, 1.2), 0.24, flat("fffaf0"))
    tube("manico", [(1.95, -0.3, 1.9, 0.16), (2.55, -0.3, 1.7, 0.16), (2.45, -0.3, 0.9, 0.16), (1.75, -0.3, 0.8, 0.16)], flat("ff86ae", coat=0.7))
    with posed((-0.05, 0, 1.65), (0, -12, 0), 0.9):
        bollitore("turchese", mouth="urlo", eyes="storti", open_=0.98, pupil=0.3, foot=False, base=False, right=(1.7, -0.8, 4.0, "aperta"), left=(-1.8, -0.8, 3.7, "aperta"), verso=-1, iris="f04b3e")
    for a0 in (195, 300):
        tube("giro", [(math.cos(math.radians(a0 + i * 7)) * 2.6, math.sin(math.radians(a0 + i * 7)) * 1.8, 2.7, 0.09) for i in range(7)], flat("ffffff", glow=1), seg=8)
    return view((0.1, 0, 3.1), 57)


def card_97():
    """Sgramello il Bruciatore: "ben cotto" è un'opinione. La sua."""
    cucina(seed=4, wall="ffe0a8", mobili="e0705a")
    yield
    with posed((-0.4, 0.3, 0), (0, -5, 8), 0.96):
        forno("crema", mouth="riso", open_=0.75, right=(2.05, -1.6, 2.6, "presa"), left=(-1.9, -1.3, 1.3, "aperta"), iris="f04b3e", fuochi=False, look=(0.5, -1, 0.3))
        cappello_cuoco((0, 0, 4.05), 1.15)
        baffi((0, -1.25, 1.95), 0.9, "3a3048")
    t = empty((1.75, -2.0, 2.75), (0, -8, 0))
    lathe("padella", [(0, 0), (0.9, 0), (1.08, 0.3), (0.98, 0.3), (0.85, 0.1), (0, 0.1)], flat("3a3048", coat=0.5), (0, 0, 0), parent=t)
    for x, s, r in ((-0.55, 1.0, -8), (0.05, 1.5, 0), (0.6, 1.0, 8)):
        flame((1.75 + x, -2.0, 3.0), s, r)
    ladle((-1.95, -1.7, 1.5), (0, -20, 0), 0.7, "mestolo", "c98a4c")
    return view((0.1, 0, 3.1), 58)


def card_98():
    """Tapulauro del Black-out: vola basso, coi fari spenti."""
    tetti("notte")
    ball("luna", (0.3, 11, 7.6), (3.5, 0.1, 3.5), flat("ffe88a", glow=1))
    for x, z, r in ((-0.7, 8.6, 0.55), (1.6, 7.2, 0.4), (0.3, 6.2, 0.35)):
        ball("cratere", (x, 10.7, z), (r, 0.05, r), flat("f0cf60", glow=1))
    yield
    with posed((-1.35, 0, 0.9), (0, 34, 0), 0.92):
        scopa("arancio", mouth="riso", open_=0.8, right=(1.9, -1.0, 3.1, "aperta"), left=(-1.8, -1.0, 2.5, "aperta"), iris="7ccf4a")
    with posed((0.75, 0.1, 4.75), (0, 26, 0), 0.8):
        lathe("tesa", [(0, 0), (1.35, 0), (1.3, 0.12), (0, 0.16)], flat("6a3fb0"))
        tube("cono", [(0, 0, 0.1, 0.8), (0.1, 0, 0.9, 0.5), (-0.15, 0, 1.6, 0.26), (-0.6, 0, 1.75, 0.06)], flat("6a3fb0"))
        lathe("fascia", [(0.84, 0.12), (0.8, 0.42), (0.7, 0.42)], flat("ffe04a"))
    for x, z in ((-2.0, 1.3), (-2.2, 0.5), (-1.5, 0.5)):
        stella((x, -0.6, z), 0.3, rot=x * 30)
    return view((0, 0, 3.0), 57)


def card_99():
    """Frozzizilla il Bruciatore: li serve ancora accesi."""
    palco("f04b3e", ("ffe04a", "ff9a3c", "ffe04a"))
    yield
    with posed((0, 0, 0), (0, 5, 0), 0.92):
        tostapane("turchese", None, mouth="riso", open_=0.95, look=(0, -1, 0.8), right=(2.0, -1.3, 3.0, "aperta"), left=(-2.0, -1.3, 3.0, "aperta"), iris="f04b3e")
    for a, r in ((165, -30), (125, 10), (90, 35), (55, -15), (15, 25)):
        x, z = math.cos(math.radians(a)) * 1.75, 3.6 + math.sin(math.radians(a)) * 2.5
        flame((x, -1.0, z + 0.25), 0.85, 0)
        fetta((x, -1.35, z), (0, r, 0), 0.62, "8a4a1e", "f0a848")
    return view((0, 0, 3.2), 57)


def card_100():
    """Gnofdorso della Centrifuga: assolo di otto minuti, a neve ferma."""
    palco("8f63ea", ("ffe04a", "ff5f8a", "7ce6bc"))
    yield
    with posed((0, 0.2, 0), (0, -8, 0), 0.98):
        sbattitore("rosso", z=4.0, mouth="gola", open_=0.8, tilt=20, right=(1.35, -1.7, 1.9, "aperta"), left=(-1.95, -1.6, 3.0, "presa"), iris="ffe04a")
        for i in range(-2, 3):
            tube("cresta", [(i * 0.42, 0, 4.7, 0.24), (i * 0.55, 0, 5.4, 0.16), (i * 0.7, 0, 6.0 - abs(i) * 0.15, 0.02)], flat("ffe04a", coat=0.3))
    t = empty((0.35, -2.0, 1.75), (0, -62, 0), 1.0)
    cutout([(-0.7, -0.9), (0, -0.6), (0.7, -1.0), (0.85, -0.1), (0.45, 0.35), (0.7, 0.95), (0.2, 0.75), (-0.2, 0.75), (-0.75, 1.1), (-0.45, 0.3), (-0.85, -0.2)], "4a90d9", (0, 0, 0), thick=0.26, parent=t)
    box("manico", (0.28, 0.2, 2.6), flat("c98a4e"), (0, -0.1, 1.8), parent=t, bevel=0.03)
    box("paletta", (0.5, 0.2, 0.6), flat("f04b3e"), (0, -0.1, 3.2), parent=t, bevel=0.05)
    box("ponte", (0.6, 0.12, 0.2), flat("ffffff"), (0, -0.2, -0.3), parent=t, bevel=0.02)
    notes(((-1.9, -1.0, 5.6, -12), (1.9, -1.0, 5.4, 12)), "ffffff")
    fulmine((2.0, -1.0, 3.7), 0.55, 15)
    return view((0, 0, 3.1), 58)


def card_101():
    """Zunzello della Centrifuga: aveva chiesto un filo d'aria."""
    salotto(sofa=False, wall="a8dcc8", quadro_=False, lampada=False)
    yield
    for i in range(6):
        r, z = 0.55 + i * 0.34, 0.3 + i * 0.5
        tube("tornado", [(math.cos(a) * r + 0.12 * (-1) ** i, 0.5 + math.sin(a) * r * 0.6, z + 0.08 * math.sin(a), 0.27) for a in (j * math.tau / 16 for j in range(17))], flat("dff4ff" if i % 2 else "a8d4f0", coat=0.3), per=2)
    with posed((0, -0.1, 1.5), (0, -8, 0), 0.95):
        ventilatore("viola", "ffe04a", h=3.2, mouth="riso", open_=0.9, pale=5, r=2.0, spin=30, foot=False, right=(2.0, -1.2, 1.7, "aperta"), left=(-2.0, -1.2, 1.7, "aperta"), iris="7ccf4a")
    chair((-1.75, -1.5, 0.9), (20, 35, 20), 0.55, "f04b3e")
    tazza((1.7, -1.7, 1.0), 0.8, "ff9a3c", rot=(0, 50, 0))
    papera((2.0, -1.0, 6.0), 0.6)
    box("cuscino", (0.95, 0.4, 0.95), flat("4a90d9"), (-1.9, -0.9, 6.3), (0, 25, 0), bevel=0.18)
    return view((0, 0, 3.2), 64)


def card_102():
    """Sgnabazilla della Centrifuga: ha messo troppo detersivo. Apposta."""
    lavanderia(wall="ffd8e4")
    yield
    with posed((0, 0.2, 0.5), (0, 7, 0), 1.05):
        lavatrice("menta", oblo="bocca", open_=0.95, right=(2.0, -1.0, 4.4, "aperta"), left=(-2.0, -1.0, 3.9, "aperta"), iris="f04b3e", foot=False)
        cutout([(-1.25, 0.75), (1.25, 0.75), (1.3, 0.35), (0.35, -0.45), (-0.35, -0.45), (-1.3, 0.35)], "fffaf0", (0, -0.7, 4.75), (-14, 0, 0), thick=1.0)
        for x, z in ((-0.75, 5.1), (0, 4.95), (0.75, 5.1), (0, 4.55)):
            heart((x, -1.4, z), 0.24)
    rng = random.Random(5)
    schiuma([(rng.uniform(-2.6, 2.6), rng.uniform(-2.3, -0.9), rng.uniform(0.0, 0.7), rng.uniform(0.4, 0.75)) for _ in range(20)])
    schiuma(((-0.5, -1.7, 1.2, 0.36), (0.1, -1.8, 1.05, 0.42), (0.65, -1.7, 1.2, 0.34)))
    bubbles(((-1.9, -1.2, 5.6, 0.3), (1.9, -1.2, 6.0, 0.34), (-2.2, -1.2, 2.6, 0.22), (2.2, -1.2, 2.4, 0.26)))
    return view((0, 0, 3.0), 57)


def ala(at, q, color, bone, size=1.0):
    """Un'ala di drago, verso destra (q=1) o sinistra."""
    pts = [(0, 0), (0.9, 1.7), (2.6, 2.2), (2.35, 1.2), (1.75, 0.95), (1.65, 0.05), (1.0, 0.15), (0.6, -0.5)]
    cutout([(q * x, z) for x, z in (pts if q > 0 else pts[::-1])], color, at, size=size, thick=0.12)
    a = V(at) + V((0, -0.12, 0))
    for p in ((2.6, 2.2), (1.75, 0.95), (1.65, 0.05)):
        tube("osso", [(*(a + V((q * 0.05, 0, 0.1)) * size), 0.1), (*(a + V((q * 0.9, 0, 1.6 if p[1] > 1 else 1.2)) * size), 0.11), (*(a + V((q * p[0], 0, p[1])) * size), 0.05)], flat(bone))


def card_103():
    """Gorgbazilla il Bruciatore: un drago che fischia quando è pronto."""
    cantina(0.25, wall="8a6a8a", ragnatele=False)
    yield
    for q in (-1, 1):
        ala((q * 0.8, 1.1, 2.9), q, "ff9a3c", "c8342e", 1.0)
    tube("coda", [(0.6, 0.9, 0.7, 0.5), (1.8, 0.6, 0.4, 0.36), (2.4, -0.4, 0.5, 0.22), (2.2, -1.2, 0.9, 0.08)], flat("f04b3e", coat=0.3))
    cutout([(-0.4, 0), (0.4, 0), (0, 0.8)], "ffe04a", (2.15, -1.2, 0.85), thick=0.14)
    with posed((0.25, 0.1, 0.1), (0, 6, 0), 1.0):
        bollitore("rosso", mouth="urlo", open_=0.8, verso=-1, base=False, right=(1.9, -1.4, 2.5, "aperta"), left=(-1.35, -1.6, 1.0, "aperta"), iris="ffe04a")
        for q in (-1, 1):
            tube("corno", [(q * 0.75, 0, 3.35, 0.24), (q * 1.05, 0, 3.95, 0.17), (q * 0.95, 0, 4.5, 0.02)], flat("fff0c4"))
    for x, z, s in ((-1.75, 3.6, 0.8), (-2.05, 4.2, 1.1), (-1.6, 4.7, 1.0)):
        flame((x, -0.7, z), s, -14)
    ball("oro", (0, -1.6, -0.1), (2.4, 0.9, 0.45), flat("f7c23a", coat=0.8))
    rng = random.Random(8)
    for i in range(14):
        lathe("moneta", [(0, 0), (0.24, 0), (0.24, 0.09), (0, 0.09)], flat("ffe04a", coat=0.9), (rng.uniform(-2.2, 2.2), rng.uniform(-2.4, -1.5), rng.uniform(0.15, 0.35)), (rng.uniform(20, 80), rng.uniform(-40, 40), 0), seg=16)
    return view((0, 0, 3.0), 63)


def card_104():
    """Trugcorello il Rumoroso: "tre minuti", c'era scritto. Per sacchetto, non per sacco."""
    cucina(seed=6, wall="a8d8f0")
    yield
    burst((0, 1.4, 3.6), 3.2, "ffe04a", 14, 6)
    with posed((0, 0.2, 0.2), (0, -6, 0), 1.0):
        microonde("rosso", mouth=("urlo", 1.0), eyes="storti", open_=0.98, pupil=0.28, right=(2.2, -1.1, 4.0, "aperta"), left=(-2.2, -1.1, 3.8, "aperta"), iris="2f8fd0")
    rng = random.Random(12)
    for i in range(24):
        a = rng.uniform(0, math.tau)
        r = rng.uniform(1.9, 3.0)
        x, z = math.cos(a) * r * 0.85, 2.9 + math.sin(a) * r * 1.15
        if z < 0.2 or (abs(x) < 1.6 and 0.6 < z < 3.0):
            x, z = rng.uniform(-1.6, 1.6), rng.uniform(4.2, 6.4)
        s = rng.uniform(0.17, 0.27)
        for dx, dz in ((0, 0.6), (-0.7, -0.2), (0.6, -0.4)):
            ball("popcorn", (x + dx * s, -1.4, z + dz * s), s, flat("fffaf0"))
        ball("chicco", (x, -1.62, z), s * 0.45, flat("ffb52e"))
    for i in range(9):
        ball("popcorn", (-2.2 + i * 0.55, -1.8 - 0.3 * (i % 2), 0.2), 0.28, flat("fffaf0" if i % 3 else "ffe8a0"))
    return view((0, 0, 3.1), 57)


def card_105():
    """Spanocchio del Black-out: tira su le briciole, poi le luci, poi il quartiere."""
    tetti("notte", tetto=False)
    box("strada", (60, 16, 0.2), F("5a5f8a"), (0, 2, -0.1), bevel=0.01)
    yield
    with posed((0.3, 0.8, 0), (0, -6, 6), 1.42):
        aspirapolvere("rosso", ((-0.5, 0.0, 3.45), (-1.35, -0.4, 3.0), (-1.55, -0.9, 1.35)), mouth="riso", open_=0.8, right=(1.7, -0.9, 2.6, "aperta"), left=None, iris="ffe04a", look=(-0.6, -1, -0.4))
    for i, (x, h, c) in enumerate(((-2.35, 1.0, "7a68b0"), (-1.3, 0.7, "4f88a8"), (0.0, 0.85, "5f78b8"), (1.1, 0.7, "7a68b0"), (2.15, 1.0, "4f88a8"))):
        box("casa", (0.95, 0.8, h), flat(tono(c, 0.2)), (x, -2.4, h / 2), bevel=0.02)
        cutout([(-0.6, 0), (0.6, 0), (0, 0.45)], "c9603e", (x, -2.4, h), thick=0.9)
        box("finestra", (0.3, 0.06, 0.34), flat("ffe88a", glow=1) if i > 2 else flat("2a2a50"), (x, -2.83, h * 0.5), bevel=0.01)
    for x, z in ((-1.75, 1.75), (-2.15, 1.45), (-1.2, 1.5), (-1.5, 1.25)):
        stella((x, -2.4, z), 0.2, "ffe88a")
    return view((0, 0, 2.9), 57)


def card_106():
    """Frogvenio il Rumoroso: ha perso il telecomando del volume. A settembre."""
    piazza("giorno", barricata=False)
    yield
    with posed((-0.6, 0.4, 0), (0, -9, 14), 0.98):
        televisore("turchese", mouth="urlo", open_=0.8, right=(1.25, -2.3, 1.7, "presa"), left=(-1.8, -1.3, 4.0, "aperta"), iris="ff7a2e")
    megafono((-0.05, -2.45, 1.75), (12, 66, 0), 0.92, "f04b3e")
    waves((1.6, -2.2, 2.5), 26, 2, 0.4, 0.38, 0.6, "ffe93a", 0.12)
    omino((-1.7, -2.0, 0), 0.34, "rosa", eyes="due", mouth="oh", left=(-1.55, -1.3, 1.9, "aperta"), right=(1.55, -1.3, 1.9, "aperta"))
    omino((1.75, -2.0, 0), 0.34, "limone", eyes="due", mouth="urlo", left=(-1.55, -1.3, 1.9, "aperta"), right=(1.55, -1.3, 1.9, "aperta"))
    return view((0, 0, 3.0), 57)


def card_107():
    """Gnobbello della Centrifuga: sulle punte, e poi per tutta la stanza."""
    palco("ff86ae", ("fff0c4", "ff86ae", "fff0c4"))
    yield
    with posed((0, 0, 1.0), (0, 8, 0), 0.9):
        for i in range(14):
            a = i * math.tau / 14
            ball("tutu", (math.cos(a) * 1.75, math.sin(a) * 1.35, 0.75 + 0.1 * (-1) ** i), (0.72, 0.62, 0.2), flat("ff86ae" if i % 2 else "ffc4d8"))
        lavatrice("bianco", oblo="viso", mouth="riso", open_="dorme", foot=False, right=(1.0, -0.6, 5.9, "aperta"), left=(-1.0, -0.6, 5.9, "aperta"), iris="ff5f8a", acqua="8fdcff")
        crown((0, 0, 4.1), size=0.75)
    for pts in ([(-0.35, 0.1, 1.5, 0.24), (-0.3, 0, 0.8, 0.2), (-0.2, 0, 0.12, 0.13)], [(0.5, 0.1, 1.5, 0.24), (1.5, -0.4, 1.1, 0.2), (0.35, -0.7, 0.65, 0.13)]):
        tube("gamba", pts, flat("f4f0fa"))
        tube("scarpetta", [(*pts[-1][:3], 0.2), (*(V(pts[-1][:3]) + (V(pts[-2][:3]) - V(pts[-1][:3])) * 0.35), 0.24)], flat("ff5f8a", coat=0.5))
    for x, z in ((-2.0, 4.6), (2.1, 3.9), (-2.1, 1.6), (2.0, 1.2)):
        stella((x, -0.8, z), 0.26, "fff6c0")
    return view((0, 0, 3.4), 61)


def card_108():
    """Sgrizzello della Centrifuga: il vaso gira. Anche lui. Anche la stanza."""
    officina(0.05, wall="e0b890")
    yield
    with posed((0, 0.7, 0.8), (0, -3, 0), 1.05):
        forno("viola", mouth=("riso", 1.0), open_=0.7, fuochi=False, right=(0.95, -2.3, 0.95, "aperta"), left=(-0.95, -2.3, 0.95, "aperta"), iris="7ccf4a", look=(0, -1, -0.6))
        ball("basco", (0.2, -0.1, 4.35), (1.4, 1.1, 0.4), flat("f04b3e"))
        tube("picciolo", [(0.2, 0, 4.65, 0.09), (0.3, 0, 5.0, 0.07)], flat("f04b3e"), per=2)
    lathe("tornio", [(0, 0), (0.95, 0), (0.55, 0.25), (0.45, 0.6), (1.35, 0.7), (1.35, 0.95), (0, 0.95)], flat("8a96b0", coat=0.5), (0, -2.1, 0))
    lathe("vaso", [(0, 0), (0.45, 0), (0.72, 0.45), (0.6, 0.95), (0.36, 1.2), (0.52, 1.45), (0.4, 1.45), (0, 1.3)], flat("d8784a", coat=0.5), (0.05, -2.1, 0.95), (0, 5, 0)).scale = (0.95, 0.95, 0.72)
    for a0 in (200, 300):
        tube("giro", [(math.cos(math.radians(a0 + i * 7)) * 1.75, -2.1 + math.sin(math.radians(a0 + i * 7)) * 0.9, 0.85, 0.08) for i in range(7)], flat("ffffff", glow=1), seg=8)
    for x, z in ((-1.7, 1.8), (1.75, 1.6), (-1.95, 3.0), (1.9, 3.4)):
        ball("schizzo", (x, -1.8, z), (0.2, 0.14, 0.26), flat("d8784a"))
    lathe("vaso", [(0, 0), (0.35, 0), (0.55, 0.5), (0.3, 0.9), (0.42, 1.1), (0, 1.0)], flat("5fb8f0", coat=0.6), (-1.9, -1.2, 0), (0, -14, 0))
    return view((0, 0, 2.9), 57)


def card_109():
    """Sgrogtoffo del Black-out: quando va via la luce, arriva lui. Con la spina attaccata."""
    salotto(0.62, wall="9a8ad0", divano="6a5ab0", lampada=False, finestra_=True, luna=True, quadro_=False)
    yield
    ball("alone", (0, 1.6, 3.4), (2.75, 0.1, 3.3), flat("8a86e0", glow=1))
    with posed((0, 0, 0.7), (0, -6, 0), 1.0):
        gadget([((0, 0, 3.3), (1.5, 1.2, 1.7), (0, 0, 0), 3, 2.4), ((0, 0, 1.6), (1.75, 1.3, 1.5), (0, 0, 0), 3, 3)], [[(math.cos(a) * 1.35, math.sin(a) * 0.9, 1.2, 0.5), (math.cos(a) * 1.65, math.sin(a) * 1.1, 0.25 + 0.2 * (i % 2), 0.36)] for i, a in enumerate(j * math.tau / 9 for j in range(9))], "bianco", (0, 3.75, 0.5), (0, 2.6, 2.7), (1.35, -0.3, 2.6), mouth="gola", open_=0.9, right=(2.1, -1.3, 4.3, "aperta"), left=(-2.1, -1.3, 4.1, "aperta"), iris="8f63ea")
        ball("lampadina", (0.1, -0.1, 5.35), (0.5, 0.5, 0.55), flat("ffe86a", glow=1))
        lathe("ghiera", [(0, 0), (0.36, 0), (0.36, 0.3), (0, 0.3)], flat(STEEL, coat=0.8), (0.1, -0.1, 4.75))
    cavo(((0.6, 0.4, 0.8), (1.6, -0.6, 0.2), (0.8, -1.8, 0.15), (-0.6, -2.0, 0.15), (-1.6, -1.8, 0.35)), 0.13, INK, (0, -80, 0))
    omino((1.85, -1.9, 0), 0.32, "limone", mouth="urlo", open_=0.98, right=(1.8, -1.0, 3.4, "aperta"), left=(-1.8, -1.0, 3.4, "aperta"))
    return view((0, 0, 3.2), 57)


def card_110():
    """Riradorso Fuori Garanzia: i pezzi sono originali. Di sei apparecchi diversi."""
    officina(0.35, wall="6a8a8a")
    yield
    pat = lambda p, n: "ff9a3c" if p.z < 1.5 and p.x < 0 else "5fb8f0" if p.z < 1.9 and p.x >= 0 else "f04b3e" if p.x > 0.75 and p.z > 3.0 else None  # noqa: E731
    with posed((0, 0.1, 0), (0, 4, 0), 1.08):
        frigo("lime", mouth="denti", eyes="storti", open_=0.85, h=4.4, w=2.9, right=(2.1, -1.5, 3.3, "aperta"), left=(-2.05, -1.5, 3.6, "aperta"), iris="f04b3e", handles=False, pattern=pat, mz=0.47)
        for q in (-1, 1):
            vite((q * 1.5, -0.2, 3.9), (0, q * 90, 0), 1.0)
        for x, z, a in ((0, 0.95, 0), (0, 1.55, 0), (-0.75, 1.55, 90), (0.75, 1.9, 90), (0.78, 4.35, 0)):
            r = math.radians(a)
            tube("cucitura", [(x - math.sin(r) * 0.4, -1.03, z - math.cos(r) * 0.3, 0.05), (x + math.sin(r) * 0.4, -1.03, z + math.cos(r) * 0.3, 0.05)], flat(INK), per=2)
            for d in (-0.2, 0, 0.2):
                tube("punto", [(x + math.sin(r) * d - math.cos(r) * 0.16, -1.08, z + math.cos(r) * d - math.sin(r) * 0.16, 0.05), (x + math.sin(r) * d + math.cos(r) * 0.16, -1.08, z + math.cos(r) * d + math.sin(r) * 0.16, 0.05)], flat(INK), per=1)
        cutout([(-1.4, 0.4), (1.4, 0.4), (1.45, -0.2), (1.0, -0.45), (0.7, -0.15), (0.35, -0.5), (0, -0.15), (-0.35, -0.5), (-0.7, -0.15), (-1.0, -0.45), (-1.45, -0.2)], "3a3048", (0, 0, 4.85), thick=2.05)
    for q in (-1, 1):
        fulmine((q * 2.0, -0.6, 5.5), 0.75, q * 18)
    return view((0, 0, 3.0), 57)


def card_111():
    """Clunbello del Salvavita: acqua sull'impianto elettrico. Cosa può andare storto."""
    centrale(0.2, wall="b88a9a")
    yield
    with posed((-0.75, 0.3, 0), (0, -6, 14), 0.98):
        bollitore("rosso", mouth=("denti", 1.1), open_=0.7, right=(1.9, -1.8, 2.2, "presa"), left=(0.6, -1.9, 1.2, "presa"), verso=-1, base=False, iris="2f8fd0", look=(0.6, -1, -0.1))
        lathe("tesa", [(0, 0), (1.55, 0), (1.45, 0.16), (0, 0.2)], flat("ffe04a", coat=0.7), (0, 0.05, 3.45))
        lathe("elmo", [(1.1, 0), (1.0, 0.55), (0.5, 0.95), (0, 1.0)], flat("ffe04a", coat=0.7), (0, 0.05, 3.6))
        fulmine((0, -1.05, 4.1), 0.42, 0, "f04b3e")
    tube("tubo", [(-2.6, -1.0, 0.25, 0.2), (-1.2, -2.0, 0.3, 0.2), (-0.1, -2.2, 1.1, 0.2), (0.75, -2.3, 2.1, 0.2)], flat("8f63ea", coat=0.3))
    lathe("lancia", [(0, 0), (0.24, 0), (0.17, 0.7), (0.22, 0.8), (0, 0.8)], flat("f7c23a", coat=0.9), (0.7, -2.3, 2.05), (0, 58, 0))
    presa((2.0, -0.9, 1.7), 0.72, "fffaf0")
    for x, z, s in ((1.55, 2.2, 0.8), (2.05, 2.35, 1.1), (2.45, 2.1, 0.8)):
        flame((x, -1.0, z), s, 0)
    tube("getto", [(1.3, -2.3, 2.45, 0.14), (1.65, -2.0, 2.55, 0.2), (2.05, -1.6, 2.2, 0.28)], flat("5fc8ff", coat=0.8))
    drops(((1.6, -2.2, 1.5), (2.2, -2.2, 1.2), (1.4, -2.2, 0.8), (2.4, -2.2, 3.0)), 0.18, "5fc8ff")
    puff((1.9, 0.2, 5.0), 0.75, "8a8a9c")
    puddle(1.5, -1.7, 1.2, 0.7, "8fdcff")
    return view((0, 0, 3.0), 57)


# ---------------------------------------------------------------- segrete e leggendarie

def card_112():
    """Libretto Perso: tosta il pane solo da un lato. L'altro lato non se lo merita."""
    stanza("f4c8a0", ("fff0e0", "e8b890"), 0.0, band="f04b3e")
    ball("riflettore", (1.5, 4.3, 4.6), (2.3, 0.05, 2.6), flat("fff0b0", glow=1))
    for q in (-1, 1):
        for i in range(2):
            tube("tenda", [(q * (2.9 + i * 0.7), 3.8, 10, 0.5), (q * (2.7 + i * 0.7), 3.8, 5.5, 0.44), (q * (3.2 + i * 0.6), 3.8, 0, 0.55)], flat("b8283e" if i else "e2384a"))
    yield
    with posed((-0.4, 0.4, 0.75), (0, -7, 14), 1.18):
        tostapane("oro", None, mouth="muso", open_=0.42, look=(1.0, -0.8, 0.35), tilt=-6, right=(1.75, -1.4, 2.75, "aperta"), left=(-1.55, -1.7, 1.3, "aperta"), iris="8f63ea", w=3.0)
        for x in (-0.55, 0.2):
            tube("baffo", [(0, -1.02, 1.75, 0.1), (x * 1.3 + 0.1, -1.05, 1.68, 0.13), (x * 2.2 + 0.2, -1.0, 1.95, 0.03)], flat("5a2a1e"))
    lathe("cuscino", [(0, 0), (0.6, 0), (0.76, 0.17), (0.6, 0.36), (0, 0.4)], flat("8f63ea", coat=0.3), (1.45, -1.7, 3.95))
    fetta((1.45, -1.95, 5.1), (0, 5, 0), 1.0, "b8692e", "ffc84a")
    for q in (-1, 1):
        ball("occhio", (1.45 + q * 0.27, -2.12, 5.25), 0.1, flat(INK))
    tube("sorriso", [(1.2, -2.15, 4.95, 0.05), (1.45, -2.17, 4.8, 0.06), (1.7, -2.15, 4.95, 0.05)], flat(INK))
    crown((1.5, -1.9, 5.95), (0, 5, 0), 0.65)
    fetta((-1.65, -2.3, 0.85), (0, -12, 0), 0.85, "e8d8b8", "f8f4e8")
    for q in (-1, 1):
        ball("occhio", (-1.65 + q * 0.25, -2.48, 1.0), 0.09, flat(INK))
    tube("broncio", [(-1.85, -2.5, 0.5, 0.05), (-1.65, -2.52, 0.64, 0.07), (-1.45, -2.5, 0.52, 0.05)], flat(INK))
    drops(((-1.2, -2.6, 0.55), (-2.05, -2.6, 0.4)), 0.17, "5fc8ff")
    strokes((1.45, -1.6, 5.2), (190, 165, 140, 40), 1.0, 1.35, "ffe93a")
    return view((0, 0, 3.1), 64)


def card_113():
    """Il Rumoroso: ha letto il libretto, tutto, ad alta voce. Poi l'ha bruciato."""
    _buio[0] = 0
    box("fondo", (60, 0.2, 40), flat("5a2a6a"), (0, 8, 8), bevel=0.01)
    for i in range(14):
        a = i * math.tau / 14
        cutout([(0, 0), (math.cos(a - 0.12) * 14, math.sin(a - 0.12) * 14), (math.cos(a + 0.12) * 14, math.sin(a + 0.12) * 14)], "8a3a7a", (0, 7.6, 3.4), thick=0.02)
    box("pavimento", (60, 14, 0.2), flat("3a2048"), (0, 0, -0.1), bevel=0.01)
    yield
    with posed((0, 0.5, 0.1), (0, 7, 0), 1.2):
        microonde("rosso", mouth=("gola", 1.35), eyes=("due", 1.1), open_=0.75, tilt=24, right=(1.6, -1.6, 4.0, "presa"), left=(-1.85, -1.5, 1.6, "aperta"), iris="ffe04a", w=4.0, h=3.0)
        for q in (-1, 1):
            tube("corno", [(q * 1.3, 0, 3.3, 0.3), (q * 1.75, 0, 3.9, 0.2), (q * 1.6, 0, 4.5, 0.02)], flat("fff0c4"))
    libretto((1.45, -1.9, 5.3), (0, 12, 0), 0.72, "4a90d9", True, True)
    for x, s, r in ((0.8, 0.95, -10), (1.45, 1.35, 0), (2.1, 0.95, 10)):
        flame((x, -1.6, 5.4), s, r)
    for a, x in ((165, -1.9), (15, 1.95)):
        waves((x, -1.6, 2.4), a, 2, 0.5, 0.42, 0.6, "ffe93a", 0.13)
    for x, z, r in ((-2.1, 5.2, 20), (-1.3, 6.1, -25), (-1.9, 0.6, 40), (2.0, 0.7, -30)):
        box("foglio", (0.6, 0.05, 0.75), flat("fff6dc"), (x, -1.4, z), (0, r, 0), bevel=0.01)
        flame((x, -1.5, z + 0.3), 0.42, 0)
    return view((0, 0, 3.4), 55)


def card_114():
    """Fuori Garanzia: quando starnutisce, il quartiere accende le candele."""
    tetti("notte", tetto=False)
    box("strada", (60, 16, 0.2), flat("3a4070"), (0, 2, -0.1), bevel=0.01)
    yield
    burst((-0.9, 0.2, 1.75), 2.5, "fffaf0", 13, 4)
    with posed((0.45, 1.0, 0.7), (0, -14, 6), 1.5):
        aspirapolvere("viola", ((0.7, 0.2, 3.3), (1.5, 0.0, 2.6), (1.45, -0.5, 1.7)), mouth=("urlo", 1.15), eyes=((-0.42, 2.15, 0.44), (0.42, 2.15, 0.44)), open_="dorme", right=None, left=(-1.55, -0.9, 2.6, "aperta"), iris="ffe04a")
        cerotto((0.75, -1.05, 2.45), 25, 0.7, (-20, 0))
    for x, z, s in ((-1.9, 2.2, 0.7), (-1.3, 1.5, 0.55), (-2.2, 1.3, 0.6)):
        puff((x, -1.8, z), s, "e8e0f4", int(z * 10))
    for i, (x, h, c) in enumerate(((-2.3, 0.75, "4f5a98"), (-1.15, 0.6, "5a4a88"), (0.0, 0.8, "3f6a8a"), (1.15, 0.65, "5a4a88"), (2.25, 0.95, "4f5a98"))):
        box("casa", (0.98, 0.8, h), flat(c), (x, -2.6, h / 2), (0, (6, -8, 5, -6, 8)[i], 0), bevel=0.02)
        cutout([(-0.62, 0), (0.62, 0), (0, 0.42)], "a84a4a", (x, -2.6, h), (0, (6, -8, 5, -6, 8)[i], 0), thick=0.9)
        box("finestra", (0.34, 0.06, 0.34), flat("1a1a38"), (x, -3.04, h * 0.5), bevel=0.01)
    for x, z, r in ((-2.1, 5.9, -20), (-0.9, 6.4, 15), (1.9, 6.0, 25), (-2.3, 4.2, -40)):
        fulmine((x, -0.6, z), 0.6, r)
    return view((0, 0, 3.1), 56)


def card_115():
    """Il Black-out: lavatrice di giorno, filosofo di notte. Dove vanno a finire i calzini?"""
    _buio[0] = 0
    box("giorno", (30, 0.1, 40), flat("8fdcff", glow=1), (-15, 12, 8), bevel=0.01)
    box("notte", (30, 0.1, 40), flat("2a2a6a", glow=1), (15, 12, 8), bevel=0.01)
    ball("sole", (-2.8, 11, 8.3), (1.1, 0.1, 1.1), flat("ffe04a", glow=1))
    ball("luna", (3.8, 11, 8.9), (1.0, 0.1, 1.0), flat("fff4c0", glow=1))
    ball("luna", (4.3, 10.8, 9.2), (0.85, 0.1, 0.85), flat("2a2a6a", glow=1))
    par.cloud((-3.0, 10, 5.6), 0.9)
    sock = [(0.6, 10.3), (1.2, 10.4), (1.25, 9.4), (1.8, 9.0), (1.6, 8.5), (0.75, 8.8), (0.6, 10.3)]
    for a, b in zip(sock, sock[1:]):
        tube("linea", [(a[0] * 1.35, 10.6, a[1], 0.05), (b[0] * 1.35, 10.6, b[1], 0.05)], flat("a8b4ff", glow=1), per=2, seg=8)
        stella((a[0] * 1.35, 10.4, a[1]), 0.32, "ffffff")
    ball("colle", (-2.2, 5, -1.4), (5.5, 3, 2.3), flat("7ccf6a"))
    ball("colle", (3.8, 4.8, -1.3), (4.6, 3, 2.3), flat("4a4a9a"))
    box("terra", (60, 9, 0.2), flat("6a8ab8"), (0, 0, -0.1), bevel=0.01)
    yield
    pat = lambda p, n: "5a6ac0" if p.x > 0.05 else None  # noqa: E731
    with posed((-0.15, 0.5, 0.05), (0, -4, 6), 1.22):
        lavatrice("bianco", oblo="viso", mouth="muso", open_=0.6, look=(0.8, -1, 0.55), right=(1.75, -1.5, 2.9, "aperta"), left=(-0.75, -1.75, 0.85, "presa"), iris="8f63ea", pattern=pat, acqua="8fdcff")
    calzino((1.9, -1.9, 4.45), (0, 10, 0), 0.95, "f04b3e")
    tube("ruffo", [(math.cos(a) * 1.35, -1.0 + math.sin(a) * 0.35, 0.95 + 0.0 * i, 0.3 if i % 2 else 0.22) for i, a in enumerate(math.pi + j * math.pi / 12 for j in range(13))], flat("fffaf0"), per=2)
    ball("teschio", (-1.95, -2.0, 0.45), (0.5, 0.42, 0.45), flat("ffe04a"))
    calzino((-1.9, -2.2, 0.65), (0, -70, 0), 0.6, "4a90d9")
    return view((0, 0, 3.2), 62)


def card_116():
    """Classe Energetica Z: la garanzia è di due anni. Ne ha trecento."""
    cantina(0.35, wall="7a5a6a", ragnatele=False)
    ball("bagliore", (0, 4.2, 3.2), (3.4, 0.05, 3.6), flat("a86a4a", glow=1))
    yield
    with posed((0, 0.6, 0.45), (0, -3, 0), 1.28):
        forno("ghisa", mouth=("broncio", 0, 2.02, 0.55, 0.13), eyes=("due", 1.0), open_=0.45, fuochi=False, foot=False, knobs="f7c23a", right=(1.6, -1.4, 2.2, "presa"), left=(-1.65, -1.4, 2.0, "aperta"), iris="ffb52e")
        lathe("canna", [(0, 0), (0.45, 0), (0.45, 1.8), (0, 1.8)], flat("3a3a50", coat=0.4), (0.6, 0.4, 4.0))
        for z in (4.3, 5.0):
            anello((0.6, 0.4, z), 0.47, 0.1, "f7c23a", (90, 0, 0))
        for q in (-1, 1):
            tube("sopracciglio", [(q * 0.15, -1.35, 3.22, 0.12), (q * 0.6, -1.4, 3.42, 0.18), (q * 1.25, -1.3, 3.05, 0.05)], flat("f4f0fa"))
            tube("zampa", [(q * 1.2, -0.8, 0.5, 0.3), (q * 1.5, -1.0, 0.1, 0.24), (q * 1.35, -1.1, -0.25, 0.28)], flat("f7c23a", coat=0.9))
        for x, l, r in ((-0.95, 0.9, 0.3), (-0.5, 1.45, 0.36), (0, 1.75, 0.4), (0.5, 1.45, 0.36), (0.95, 0.9, 0.3)):
            tube("barba", [(x, -1.15, 1.02 + abs(x) * 0.45, r), (x * 0.95, -1.5, 1.05 - l * 0.45, r), (x * 0.7, -1.55, 1.3 - l * 0.85, 0.05)], flat("f4f0fa" if abs(x) != 0.5 else "dcd4ec"))
    tube("bastone", [(2.05, -1.9, 0, 0.14), (2.05, -1.9, 3.5, 0.14)], flat("8a4a2e", coat=0.5), per=2)
    ball("pomello", (2.05, -1.9, 3.7), 0.34, flat("f7c23a", coat=0.9))
    for x, z, h in ((-2.2, 0.0, 1.5), (-1.75, 0.0, 1.0)):
        candela((x, -2.0, z), 0.85, h)
    candela((-0.65, 0.2, 5.55), 0.8, 0.8)

    return view((0, 0, 3.3), 61)


def card_117():
    """Il Bruciatore: sa benissimo che gli stai parlando. Per questo gira."""
    _buio[0] = 0
    box("fondo", (60, 0.2, 40), flat("6a1f3a"), (0, 9, 8), bevel=0.01)
    for i, (c, s, y) in enumerate((("c8342e", 1.25, 7.5), ("ff7a2e", 1.0, 6.5), ("ffc23a", 0.72, 5.5))):
        rng = random.Random(3 + i)
        pts = [(-7, -1)]
        for j in range(15):
            pts.append((-7 + j, (5.2 if j % 2 else 2.6) * s + rng.uniform(-0.5, 0.7)))
        cutout([*pts, (7, -1)][::-1], c, (0, y, 0), thick=0.05, glow=1)
    box("pavimento", (60, 9, 0.2), flat("4a2038"), (0, 0, -0.1), bevel=0.01)
    yield
    with posed((-0.25, 0.4, 0), (0, 8, 0), 1.12):
        ventilatore("rosso", "ffe04a", h=3.9, mouth=("muso", 1.15), eyes=("due", 1.1), open_=0.42, r=2.25, spin=20, look=(-1.0, -0.5, 0.35), right=(1.05, -1.0, 4.05, "punta", 0.5), left=(-1.05, -1.0, 3.9, "punta", 0.5), iris="ffb52e", gabbia="f7c23a")
    omino((1.6, -2.1, 0), 0.5, "turchese", mouth="urlo", open_=0.85, look=(-0.6, -1, 0.6), left=(-1.5, -1.7, 2.2, "presa"), right=(1.9, -1.0, 2.8, "aperta"))
    megafono((0.95, -2.6, 0.95), (12, -35, 0), 0.72, "ffe04a")
    waves((0.35, -2.4, 2.1), 128, 2, 0.35, 0.4, 0.5, "ffffff", 0.1)
    for x, z, s in ((-2.2, 0.0, 1.6), (-1.5, 0.0, 1.0), (2.45, 0.0, 1.2)):
        flame((x, -1.6, z), s, 0)
    return view((0, 0, 3.2), 55)


def card_118():
    """Della Presa Multipla: nel 2003 ha guidato la rivolta. Quella del frullatore che non frullava."""
    piazza("tramonto", folla=False, barricata=False)
    for i in range(12):
        a = math.radians(i * 15 + 7)
        cutout([(0, 0), (math.cos(a - 0.06) * 16, math.sin(a - 0.06) * 16), (math.cos(a + 0.06) * 16, math.sin(a + 0.06) * 16)], "ffe0a0", (0, 8.9, 1.5), thick=0.02, glow=1)
    yield
    for x, y, z, r, c, s in ((-1.9, -0.3, 0.6, -10, "9fd8c8", 1.5), (0.0, -0.4, 0.65, 5, "e8dcc0", 1.7), (1.9, -0.3, 0.6, 12, "8fa4bc", 1.5), (-1.0, 0.3, 1.6, 12, "e8a870", 1.3), (1.05, 0.3, 1.6, -8, "f0c860", 1.3)):
        box("barricata", (s * 1.2, 1.2, 1.25), flat(c, coat=0.3), (x, y, z), (0, r, 0), bevel=0.12)
    anello((-1.9, -0.98, 0.6), 0.42, 0.1, "4a5a80", (0, -10, 0))
    presa((1.9, -0.95, 0.65), 0.4)
    for x in (-0.45, 0, 0.45):
        manopola((x, -1.03, 0.9), 0.16, "f04b3e")
    with posed((-0.15, 0.2, 1.75), (0, -7, 0), 0.98):
        frullatore("rosso", "ffb52e", 0.7, mouth="gola", open_=0.8, right=(1.55, -1.1, 3.9, "presa"), left=(-1.9, -1.1, 2.6, "presa"), iris="8f63ea", passo=((-1.0, -0.6, 0.1), (0.9, -0.8, 0.45)))
        tube("fascia", [(0.9, -0.7, 0.75, 0.18), (0, -1.15, 1.2, 0.2), (-0.8, -0.7, 1.6, 0.18)], flat("ffe04a"), squash=0.5)
    bandiera((1.3, -1.3, 5.0), (0, -12, 0), 0.72, "f04b3e", h=2.7)
    for x, y, s, c, m in ((-1.95, -2.4, 0.36, "menta", "urlo"), (-0.75, -2.7, 0.3, "limone", "riso"), (0.6, -2.7, 0.32, "viola", "urlo"), (1.9, -2.4, 0.36, "arancio", "gola")):
        omino((x, y, 0), s, c, mouth=m, open_=0.85, right=(1.9, -0.9, 3.6, "aperta"), left=(-1.9, -0.9, 3.6, "presa"))
    cartello((-2.3, -2.2, 2.0), (0, -8, 0), 0.6, "spina")
    return view((0, 0, 3.7), 54)


def card_119():
    """Il Rumoroso: asciuga i capelli a tutti tranne che a se stesso. Non ne ha."""
    bagno(wall="ffc8dc", specchio=False)
    for x in (-2.1, 2.1):
        lathe("specchio", [(0, 0), (1.0, 0), (1.0, 0.12), (0, 0.12)], flat("d8f4ff", coat=0.8), (x, 4.4, 5.9), (90, 0, 0))
        anello((x, 4.2, 5.9), 1.05, 0.14, "f7c23a")
    yield
    with posed((0.1, 0.5, 1.6), (0, 6, 0), 1.05):
        phon("viola", -1, mouth="riso", eyes=("due", 1.1), open_=0.65, right=(1.8, -1.4, 1.9, "presa"), left=(-1.6, -1.4, 1.7, "presa"), iris="ffe04a", foot=False)
        ball("lucido", (0.25, -0.75, 4.15), (0.34, 0.1, 0.16), flat("ffffff", glow=1), (30, 20, 0))
        strokes((0.35, -0.6, 4.35), (100, 65, 30), 0.45, 0.85, "ffe93a")

    for q, r in ((-1, -18), (1, 16)):
        t = empty((q * 1.75, -1.9, 3.35), (0, r, 0), 0.8)
        box("pettine", (1.1, 0.14, 0.24), flat("ffe04a"), (0, 0, 0.2), parent=t, bevel=0.03)
        for i in range(5):
            box("dente", (0.1, 0.12, 0.42), flat("ffe04a"), (-0.42 + i * 0.21, 0, -0.1), parent=t, bevel=0.01)

    for x, c, h, kind in ((-1.7, "limone", "f04b3e", 0), (0.0, "menta", "ff9a3c", 1), (1.7, "rosso", "4a90d9", 2)):
        for i in range(13):
            a = math.pi * (i / 12)
            p = (x + math.cos(a) * 0.62, -1.75, 1.35 + math.sin(a) * 0.35)
            if kind == 0:
                ball("riccio", (x + math.cos(a) * 0.68, -1.7 + 0.2 * (i % 2), 1.35 + math.sin(a) * 0.75), 0.33, flat(h))
            elif kind == 1:
                tube("ciuffo", [(*p, 0.2), (x + math.cos(a) * 0.95, -1.8, 1.7 + math.sin(a) * 0.8, 0.13), (x + math.cos(a) * 1.1 + 0.1, -1.8, 1.9 + math.sin(a) * 1.25, 0.02)], flat(h))
            else:
                ball("cotonatura", (x + math.cos(a) * 0.45, -1.7, 1.4 + math.sin(a) * 1.35), 0.42, flat(h))
        omino((x, -2.0, 0), 0.44, c, mouth="riso", open_=0.6 if kind != 1 else "dorme", foot=False)
        cutout([(-0.55, 0.62), (0.55, 0.62), (0.82, -0.1), (-0.82, -0.1)], "5fc8ff", (x, -2.5, -0.22), thick=0.1)
    return view((0, 0, 3.0), 60)


def traliccio(x, y, h, color="4a4a7a"):
    for q in (-1, 1):
        tube("traliccio", [(x + q * 0.55, y, 0, 0.08), (x + q * 0.1, y, h, 0.06)], flat(color), per=2, seg=8)
        for z, w in ((h * 0.72, 0.9), (h * 0.88, 0.65)):
            tube("braccio", [(x, y, z + 0.15, 0.07), (x + q * w, y, z, 0.06)], flat(color), per=2, seg=8)
            ball("isolatore", (x + q * w, y, z - 0.12), 0.12, flat("ffe04a", glow=1))
    for i in range(4):
        z0, z1 = h * i / 5, h * (i + 1) / 5
        w0, w1 = 0.55 - 0.45 * i / 5, 0.55 - 0.45 * (i + 1) / 5
        q = (-1) ** i
        tube("croce", [(x - q * w0, y, z0, 0.05), (x + q * w1, y, z1, 0.05)], flat(color), per=2, seg=6)


def card_120():
    """Classe Energetica Z. Classe energetica: sì."""
    _buio[0] = 0
    box("cielo", (60, 0.2, 40), flat("3a1f6a"), (0, 14, 8), bevel=0.01)
    burst((0, 12, 6.2), 7.2, "6a2f9a", 16, 3)
    burst((0, 11.6, 6.2), 5.0, "a83f9a", 16, 5)
    burst((0, 11.2, 6.2), 3.3, "ff7a5a", 16, 7)
    for x, z, s, r in ((-3.4, 8.2, 1.5, -14), (3.5, 8.0, 1.6, 14), (-4.0, 4.4, 1.1, -30), (4.1, 4.6, 1.2, 28)):
        fulmine((x, 8.5, z), s, r)
    for x in (-3.3, 3.3):
        traliccio(x, 6.0, 5.4)
    box("terra", (60, 18, 0.2), flat("4a3f7a"), (0, 2, -0.1), bevel=0.01)
    yield
    with posed((0, 1.0, 0), (0, 0, 0)):
        for i in range(8):
            a = i * 45 + 10
            q = math.radians(a)
            ball("pala", (math.sin(q) * 1.55, 1.0, 5.55 + math.cos(q) * 1.55), (0.5, 0.08, 0.95), flat("ffe04a" if i % 2 else "ff9a3c", coat=0.4), (0, a, 0))
        anello((0, 0.75, 5.55), 2.45, 0.13, "f7c23a")
        frigo("acciaio", h=5.4, w=3.2, d=2.0, z0=0.7, mz=0.46, mouth=("urlo", 1.05), eyes="tre", open_=0.8, iris="f04b3e", handles=False, right=(2.2, -1.6, 5.3, "presa"), left=(-2.2, -1.6, 5.2, "aperta"), more=((2.15, -1.8, 2.6, "aperta", -0.8), (-2.15, -1.8, 2.5, "presa", -0.8)))
        anello((0, -1.1, 1.75), 0.72, 0.13, "f7c23a")
        lathe("oblo", [(0, 0.24), (0.4, 0.2), (0.7, 0), (0, 0)], flat("ff7a2e", glow=1), (0, -1.0, 1.75), (90, 0, 0))
        fulmine((0, -1.45, 1.75), 0.55, 0)
        crown((0, -0.1, 6.15), size=1.0)
        for q in (-1, 1):
            block("spalla", (q * 1.75, 0, 4.4), (0.55, 0.75, 0.45), flat("f04b3e", coat=0.6), n=4)
            tube("punta", [(q * 1.9, 0, 4.7, 0.26), (q * 2.15, 0, 5.3, 0.02)], flat("ffe04a", coat=0.6), per=2)
    fulmine((2.1, -0.95, 5.9), 1.0, 12)
    spina((-2.0, -1.2, 2.55), (0, -20, 0), 1.05, "f04b3e")
    cavo(((-2.0, -1.2, 2.5), (-2.3, -1.2, 1.6), (-3.4, -1.4, 0.9)), 0.13, "f04b3e")
    rng = random.Random(4)
    for i in range(7):
        x, h = -2.55 + i * 0.85, rng.uniform(0.45, 0.95)
        box("casa", (0.72, 0.7, h), flat(("7a68c0", "5f88c8", "9a5fa8")[i % 3]), (x, -2.5, h / 2), bevel=0.02)
        cutout([(-0.45, 0), (0.45, 0), (0, 0.36)], "2a2450", (x, -2.5, h), thick=0.75)
        box("finestra", (0.24, 0.06, 0.26), flat("ffe88a", glow=1), (x, -2.88, h * 0.5), bevel=0.01)
    return view((0, 0, 3.6), 54)


if __name__ == "__main__":
    k.draw_cards("ELE", globals())
