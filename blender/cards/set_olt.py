"""Le illustrazioni del set Impiegati dell'Oltretomba (#228): scheletri, fantasmi, diavoletti e mummie in ufficio.

    uv run --no-project --with pillow blender/cards/make.py OLT <cartella> 51 97 113

I numeri sono quelli stampati sulle carte (da 1 a 120). Ogni luogo ha il pavimento a z = 0 e il
protagonista verso (0, 0, 0), che guarda -Y. La scena segue il titolo della carta: "il Timbratore" ha
a che fare coi timbri, "del Numerino" con la fila. In pixel contano le forme grandi: teste grosse,
pochi dettagli sottili, colori lontani dallo sfondo. Le scritte non ci sono mai, solo cifre e segni.

I corpi fusi (`beast`) e gli effetti (fumo, onde, gocce) sono quelli del set PAR.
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
from ink_kit import V, ball, box, empty, flat, lathe, rgb, tube  # noqa: E402
from monsters import CREAM, INK, mob, posed  # noqa: E402
from props import coins, crown, notes, shades, umbrella, zeds  # noqa: E402
from set_par import MOUTHS, beast, block, cape, cloud, drops, flame, heart, no_shadow, puff, view, waves, wind, wing  # noqa: E402

# i cinque colori del set (SPEC §7.1), più accesi, e quelli per variare: chiaro e scuro
monsters.COLORS.update({
    "osso": ("fff3d6", "b8968c"), "salvia": ("a4cfa6", "47756c"), "bordeaux": ("dc4460", "7a1c42"), "ottone": ("f5c548", "a8652a"), "grafite": ("7d78a0", "322c50"),
    "diavolo": ("ff5a3c", "a81f3f"), "zolfo": ("f8e04e", "c2872a"), "spettro": ("eef6ff", "8fa4e0"), "menta": ("a6f2d2", "3f9a96"),
    "lilla": ("cfb6ff", "6c52bf"), "pesca": ("ffc79a", "c8645a"), "cielo": ("9fdcff", "3f78c8"),
})
WHITE, STEEL, GOLD, RED, WOOD, LAVA = "fffaf0", "c4cad8", "f7c23a", "e2382e", "a8643c", "ff8a2e"


# ---------------------------------------------------------------- chi lavora qui

FEET = {
    "piedi": ((-0.38, -0.15, 0.14), (0.38, -0.15, 0.14)), "largo": ((-0.75, -0.15, 0.14), (0.75, -0.15, 0.14)),
    "corsa": ((-0.6, 0.75, 0.75), (0.5, -0.55, 0.14)), "salto": ((-0.65, -0.35, 0.5), (0.65, -0.35, 0.35)),
    "seduto": ((-0.42, -1.3, 0.14), (0.42, -1.3, 0.14)), "steso": ((-0.42, -1.75, 0.6), (0.42, -1.75, 0.6)),
}
SKIN = {"teschio": "osso", "diavolo": "diavolo", "mummia": "panna", "vampiro": "lilla", "cappuccio": "osso"}


def clerk(kind="teschio", color=None, suit="4f6fb8", tie=RED, right=None, left=None, legs="piedi", mouth="riso", eyes=2, L=0.75, tw=0.82, th=0.84, hs=1.0,
          shirt=WHITE, pants=None, shoes="3a3048", more=(), horns=True, tail=True, hair="2e2848", mark=None, lean=0.0, **kw):
    """Un impiegato: testone, giacca e cravatta. right e left: (x, y, z, tipo) valgono per chi guarda.
    suit=None lascia la pelle nuda; L, tw, th: gambe, mezza larghezza e mezza altezza del busto; hs: la testa."""
    color = color or SKIN[kind]
    z0 = L + 2 * th
    hr = V({"teschio": (1.12, 1.0, 0.95), "diavolo": (1.18, 1.0, 0.95), "mummia": (1.02, 0.98, 1.02), "vampiro": (1.0, 0.95, 1.08), "cappuccio": (1.2, 1.05, 1.15)}[kind]) * hs
    skull = kind in ("teschio", "cappuccio")
    hc = V((lean, -0.12, z0 + hr.z * (1.12 if kind == "teschio" else 0.86)))
    parts = [(hc, tuple(hr), (0, 0, 0), 4, 2.3, -0.12 if kind == "vampiro" else 0), ((lean * 0.3, 0, L + th), (tw, 0.6 * tw + 0.1, th * 1.06), (0, 0, 0), 4, 3, 0.12)]
    tubes = [[(lean * 0.3, 0, z0 - 0.2, 0.3 * hs), (lean, -0.02, hc.z - 0.3, 0.32 * hs)]]
    if kind == "teschio":
        parts.append((hc + V((0, -0.16 * hs, -0.82 * hr.z)), (0.72 * hr.x, 0.72 * hr.y, 0.42 * hr.z), (0, 0, 0), 4, 3))
    if kind in ("diavolo", "vampiro"):
        for s in (-1, 1):
            a = hc + V((s * hr.x * 0.88, 0.1, 0.05))
            tubes.append([(*a, 0.26 * hs), (*(a + V((s * 0.36, 0, 0.2)) * hs), 0.18 * hs), (*(a + V((s * 0.72, 0.02, 0.5)) * hs), 0.03)])
    if kind == "diavolo" and tail:
        tubes.append([(0.2, 0.4, L + 0.25, 0.16), (1.0, 0.7, L - 0.2, 0.13), (1.65, 0.6, L + 0.3, 0.11), (1.55, 0.5, L + 1.05, 0.09)])
    feet = FEET[legs] if isinstance(legs, str) else legs or ()
    for s, f in zip((-1, 1), feet):
        f = V(f)
        hip = V((s * tw * 0.42, 0, L + 0.12))
        knee = V((f.x, f.y * 0.9, L + 0.2)) if legs == "seduto" else (hip + f) / 2 + V((s * 0.06, -0.12, 0.05))
        tubes.append([(*hip, 0.26), (*knee, 0.2), (*(f + V((0, 0.1, 0.05))), 0.16)])
        parts.append((f + V((0, -0.14, 0.0)), (0.27, 0.44, 0.19)))
    if kind == "cappuccio":
        parts.append(((0, 0.05, z0 * 0.42), (tw * 1.65, tw * 1.25, z0 * 0.45), (0, 0, 0), 4, 3, 0.5))
        tubes.append([(0, 0.2, hc.z + hr.z * 0.7, 0.45 * hs), (0.1, 0.6, hc.z + hr.z * 1.25, 0.2 * hs), (0.25, 0.9, hc.z + hr.z * 1.15, 0.03)])
    size = 0.82 if skull else 0.95
    hands = [(p[:3], p[3], (lean * 0.3 + s * tw * 0.72, -0.05, z0 - 0.32), *(p[4:] or (size,))) for s, p in ((1, right), (-1, left)) if p]
    hands += [(p[:3], p[3], ((1 if p[0] > 0 else -1) * tw * 0.72, -0.05, z0 - (p[4] if len(p) > 4 else 0.6)), size) for p in more]
    er = 0.36 * hs
    ez = hc.z + (0.02 if kind == "cappuccio" else 0.1) * hr.z
    spots_ = {2: ((-0.41, 0, 1), (0.41, 0, 1)), "storti": ((-0.38, 0, 0.8), (0.4, 0.06, 1.25)), 1: ((0, 0.06, 1.6),), 3: ((-0.52, -0.02, 0.82), (0, 0.2, 0.95), (0.52, -0.02, 0.82))}[eyes]
    eye_list = [(hc.x + u * hr.x, ez + v * hr.z, er * q) for u, v, q in spots_]
    mz = hc.z - hr.z * (0.92 if kind == "teschio" else 0.52)
    mw = hr.x * 0.5
    dark = rgb("3a2a52")
    suit_ = suit or color
    bend = {"riso": 1, "muso": -1, "boh": 0, "denti": 0.4, "oh": 0, "urlo": 0}.get(mouth, 0)
    line = lambda x: mz + bend * 0.32 * hs * ((x / mw) ** 2 - 0.4)  # noqa: E731
    pts = [V(h[0]) for h in hands]

    def bandage(p):
        q = math.sin((p.z + 0.22 * math.sin(p.x * 1.6 + p.y)) * 11.5)
        return rgb("b08a80") if q > 0.5 else None

    def pattern(p, n):
        d = p - hc
        if (d.x / hr.x) ** 2 + (d.y / hr.y) ** 2 + (d.z / hr.z) ** 2 < 1.5 or kind == "teschio" and p.z > z0 + 0.06 and abs(d.x) < 0.9 * hr.x and abs(d.y) < 1.1 * hr.y and d.z < 0:
            if skull and n.y < 0.2:
                if any((p.x - x) ** 2 + (p.z - z) ** 2 < (r * 1.3) ** 2 for x, z, r in eye_list):
                    return dark
                if ((abs(d.x) - 0.09 * hs) / 0.085) ** 2 + ((d.z + 0.42 * hr.z) / 0.14) ** 2 < hs * hs:
                    return dark
                if mouth not in ("oh", "urlo") and abs(d.x) < mw * 1.1 and abs(p.z - line(d.x)) < 0.19 * hs:
                    return dark
            if kind == "cappuccio":
                o = (d.x / (0.86 * hr.x)) ** 2 + ((d.z + 0.06) / (0.84 * hr.z)) ** 2
                return suit_ if n.y > -0.1 or o > 1.12 else dark if o > 0.92 else None
            if kind == "vampiro" and (d.z > hr.z * (0.3 + 0.36 * min(1, abs(d.x) / (0.42 * hr.x))) or d.y > 0.35 * hr.y and d.z > -0.3):
                return hair
            return bandage(p) if kind == "mummia" else None
        near = min((p - h).length for h in pts) if pts else 9
        if near < 0.6 * size:
            return bandage(p) if kind == "mummia" else None
        if suit is None:
            return bandage(p) if kind == "mummia" else None
        if feet and p.z < 0.34 and kind != "cappuccio" and any((p - V(f)).length < 0.75 for f in feet):
            return shoes
        if feet and any((p - V(f) - V((0, -0.14, 0))).length < 0.42 for f in feet) and kind != "cappuccio":
            return shoes
        if near < 0.76 * size and shirt:
            return shirt
        if p.z < L + 0.18:
            return pants or suit_
        if shirt and kind != "cappuccio" and n.y < -0.1 and abs(p.x - lean * 0.3) < 0.5 * (p.z - (z0 - 1.2 * th)):
            return shirt
        return suit_
    kw.setdefault("pod", 0 if skull else 1.1)
    kw.setdefault("shine", 0.35)
    shape = None
    if skull:
        shape = {"oh": ("o", hc.x, mz, 0.2 * hs, 0.2 * hs), "urlo": ("o", hc.x, mz - 0.02, mw * 0.95, 0.34 * hs)}.get(mouth)
    else:
        mk, mx, mh = MOUTHS[mouth]
        shape = (mk, hc.x, mz, mx * hr.x * 1.75, mh * hr.x * 1.75)
    s = beast(parts, tubes, color, eye_list, shape, hands, pattern, seed=2, **kw)
    if skull and mouth != "oh":
        rows = ((0.17, 1),) if mouth == "urlo" else ((0, 0),)
        for i in range(5):
            x = (i - 2) * mw * 0.4
            for dz, up in rows:
                z = line(x) + (0.2 * hs * math.sqrt(max(0, 1 - (x / mw) ** 2)) if up else 0)
                y = s.front(hc.x + x, z, 0.02).y
                box("dente", (mw * 0.36, 0.14, 0.26 * hs), flat(WHITE), (hc.x + x, y, z), (0, bend * -26 * x / mw, 0), bevel=0.05)
    if kind == "diavolo" and horns:
        for q in (-1, 1):
            p = V((hc.x + q * 0.55 * hr.x, -0.1, hc.z + 0.72 * hr.z))
            tube("corno", [(*p, 0.25 * hs), (*(p + V((q * 0.3, 0, 0.42)) * hs), 0.18 * hs), (*(p + V((q * 0.16, -0.1, 0.92)) * hs), 0.02)], flat(CREAM, coat=0.4))
    if kind == "diavolo" and tail:
        lathe("punta", [(0, -0.05), (0.3, 0), (0, 0.55)], flat(monsters.COLORS[color][1], coat=0.3), (1.55, 0.5, L + 1.05), (0, -10, 0))
    if kind == "mummia":
        for q, (x, z) in enumerate(((0.75, 0.5), (-0.8, -0.2))):
            a = hc + V((x * hr.x, 0.25, z * hr.z))
            d = 1 if x > 0 else -1
            ribbon([a, a + V((d * 0.5, 0, 0.3)), a + V((d * 0.95, 0, -0.1)), a + V((d * 1.4, 0, 0.15 - q * 0.4))], 0.14, monsters.COLORS[color][0], "benda")
    if tie and suit and kind != "cappuccio":
        x = lean * 0.3
        if tie == "papillon":
            a = s.front(x, z0 - 0.3, 0.03)
            for q in (-1, 1):
                tube("papillon", [(a.x, a.y - 0.04, a.z, 0.07), (a.x + q * 0.36, a.y - 0.06, a.z, 0.2)], flat(RED, coat=0.4), per=3, squash=0.5)
        else:
            necktie(s, x, z0 - 0.3, L + th * 0.72, tie)
    if mark:
        stampmark(s.front(hc.x + 0.32 * hs, hc.z + 0.62 * hr.z, 0.06), 0.34 * hs, mark, rot=(-24, 0, 0))
    return SimpleNamespace(c=hc, r=hr, s=s, z0=z0, top=lambda u=0.0, out=0.0: V((hc.x + u * hr.x, hc.y, hc.z + hr.z * math.sqrt(1 - u * u) + out)), front=s.front, mz=mz, ez=ez)


def necktie(solid, x, top, low, color):
    a, b = solid.front(x, top, 0.05), solid.front(x, low, 0.09)
    y = min(a.y, b.y, solid.front(x, (top + low) / 2, 0.09).y)
    block("cravatta", (x, y, (top + low) / 2 - 0.06), (0.25, 0.07, (top - low) / 2), flat(color, coat=0.4), n=2.6, taper=0.6)
    ball("nodo", (a.x, min(a.y, y) - 0.03, a.z), (0.19, 0.12, 0.15), flat(color, coat=0.4))


def ghost(color="spettro", h=3.4, w=1.2, z=0.45, right=None, left=None, mouth="oh", eyes=2, tie=None, tail=False, blush=True, more=(), extra=(), **kw):
    """Un fantasma: un lenzuolo tondo con l'orlo a onde, o la coda a ricciolo con `tail`."""
    top = z + h - w
    parts = [((0, 0, top), (w, 0.85 * w, w)), *extra]
    tubes = []
    if tail:
        tubes.append([(0, 0, top - 0.1, w * 0.92), (0.05, 0, z + h * 0.33, w * 0.7), (0.4 * w, 0.1, z + 0.35, w * 0.36), (1.05 * w, 0.1, z + 0.1, w * 0.18), (1.35 * w, 0, z + 0.5, 0.04)])
    else:
        parts.append(((0, 0, z + h * 0.42), (w * 1.02, 0.86 * w, h * 0.34), (0, 0, 0), 4, 2.6, 0.02))
        for i in range(8):
            a = i * math.tau / 8 + 0.2
            parts.append(((math.cos(a) * w * 0.8, math.sin(a) * w * 0.66, z + 0.12 * h + 0.1 * (i % 2)), (0.36 * w, 0.34 * w, 0.17 * h)))
    es = {2: ((-0.38, 0.08, 0.31), (0.38, 0.08, 0.31)), "storti": ((-0.36, 0.05, 0.25), (0.38, 0.14, 0.38)), 1: ((0, 0.15, 0.48),), 3: ((-0.48, 0.02, 0.24), (0, 0.24, 0.28), (0.48, 0.02, 0.24))}[eyes]
    hands = [(p[:3], p[3], (s * w * 0.8, -0.1, top - 0.55 * w), *(p[4:] or (0.95,))) for s, p in ((1, right), (-1, left)) if p]
    hands += [(p[:3], p[3], ((1 if p[0] > 0 else -1) * w * 0.8, -0.1, top - 1.1 * w), 0.95) for p in more]
    mk, mw, mh = MOUTHS[mouth]
    mz = top - 0.5 * w
    kw.setdefault("pod", 0)
    s = beast(parts, tubes, color, [(u * w, top + v * w, r * w) for u, v, r in es], (mk, 0, mz, mw * w * 1.7, mh * w * 1.7), hands, kw.pop("pattern", None), **kw)
    if blush:
        for q in (-1, 1):
            ball("guancia", s.front(q * 0.64 * w, mz + 0.08 * w, -0.03), (0.17 * w, 0.07, 0.11 * w), flat("ff9ab4"))
    if tie:
        z1 = mz - 0.5 * w
        necktie(s, 0, z1, z1 - 1.05 * w, tie)
    c = V((0, 0, top))
    return SimpleNamespace(c=c, r=V((w, 0.85 * w, w)), s=s, top=lambda u=0.0, out=0.0: V((u * w, 0, top + w * math.sqrt(1 - u * u) + out)), front=s.front, mz=mz, ez=top + 0.08 * w)


def soul(at, color="cielo", size=1.0, look=(0, -1, 0), open_=0.9, mood="muso", glory=True, rot=0, dot=0.4):
    """Un'anima in coda: una goccia col ciuffo, gli occhi e l'aureola. Leggera, fa da comparsa."""
    with posed(at, (0, rot, 0), size):
        c, dark = (flat(q, coat=0.3) for q in monsters.COLORS[color])
        tube("anima", [(0, 0, 0.12, 0.5), (0, 0, 0.55, 0.62), (0, 0, 1.0, 0.52), (0.06, 0, 1.4, 0.28), (0.24, 0, 1.72, 0.03)], c, seg=28)
        k.lids(*monsters.COLORS[color])
        lid = k.skin("palpebra")
        for q in (-1, 1):
            k.eye((q * 0.25, -0.46, 0.86), 0.2, look, lid, open_, pupil=dot, iris="2c2442")
            tube("manina", [(q * 0.5, -0.12, 0.5, 0.14), (q * 0.72, -0.25, 0.42, 0.12)], c)
        if mood == "oh":
            ball("bocca", (0, -0.6, 0.48), (0.11, 0.06, 0.13), flat("5a2440"))
        else:
            up = {"muso": -1, "riso": 1}[mood]
            tube("bocca", [(-0.2, -0.57, 0.48 + 0.06 * up, 0.035), (0, -0.62, 0.48 - 0.05 * up, 0.045), (0.2, -0.57, 0.48 + 0.06 * up, 0.035)], flat(INK))
        if glory:
            halo((0.05, 0, 1.95), 0.42)


def strokes(at, angles, near, far, color="ffffff", thick=0.09):
    """Come `props.strokes`, ma grosse: in pixel quelle sottili diventano nere."""
    c = V(at)
    for a in angles:
        d = V((math.cos(math.radians(a)), 0, math.sin(math.radians(a))))
        tube("lineetta", [(*(c + d * near), thick * 0.7), (*(c + d * far), thick)], flat(color, glow=1), per=2, seg=8)


def sparks(at, size=1.0, seed=3):
    """Come `props.sparks`, ma grosse e gialle: quelle piccole diventano solo contorno."""
    strokes(at, (150, 95, 40, 205, -25, 260), 0.4 * size + 0.1, 1.05 * size + 0.15, "fff04a", 0.085)


def halo(at, r=0.5, rot=(14, 0, 0), color="ffe45a", thick=0.17):
    t = empty(at, rot)
    tube("aureola", [(math.cos(i * math.tau / 20) * r, math.sin(i * math.tau / 20) * r, 0, thick * r) for i in range(21)], flat(color, glow=1), per=3, seg=10).parent = t


def dog(color="bordeaux", heads=((-1.35, -0.5, 3.0), (0, -0.8, 3.7), (1.35, -0.5, 3.0)), moods=("denti", "lingua", "denti"), looks=None, body=True, collar="ffd23a", belly="ffd9a8", **kw):
    """Il cane di guardia, con quante teste servono."""
    parts, tubes, eyes = [], [], []
    if body:
        parts += [((0, 0.5, 1.35), (1.25, 1.15, 1.1), (0, 0, 0), 4, 2.4)]
        for s in (-1, 1):
            tubes.append([(s * 0.75, -0.3, 1.2, 0.42), (s * 0.8, -0.6, 0.6, 0.32), (s * 0.8, -0.75, 0.25, 0.34)])
            parts.append(((s * 0.8, -0.95, 0.22), (0.42, 0.52, 0.24)))
        tubes.append([(0.9, 1.0, 1.3, 0.3), (1.8, 1.0, 1.7, 0.2), (2.1, 0.9, 2.5, 0.08)])
    for x, y, z in heads:
        if body:
            tubes.append([(x * 0.5, 0.2, 1.7, 0.5), (x, y + 0.2, z - 0.2, 0.42)])
        parts += [((x, y, z), (0.72, 0.68, 0.64)), ((x, y - 0.55, z - 0.24), (0.42, 0.42, 0.3))]
        for s in (-1, 1):
            tubes.append([(x + s * 0.45, y, z + 0.42, 0.2), (x + s * 0.68, y, z + 0.85, 0.2), (x + s * 0.92, y - 0.1, z + 0.6, 0.1)])
            eyes.append((x + s * 0.29, y - 0.52, z + 0.2, 0.25, kw.get("open_", 0.7)))
    pattern = lambda p, n: belly if n.y < -0.2 and (p.x / 0.7) ** 2 + ((p.z - 1.3) / 0.7) ** 2 < 1 and p.y > -1.2 or any((p.x - x) ** 2 + (p.z - z + 0.3) ** 2 < 0.13 and p.y < y - 0.6 for x, y, z in heads) else None  # noqa: E731
    s = beast(parts, tubes, color, eyes, None, (), pattern, pod=1.05, **kw)
    for (x, y, z), mood in zip(heads, moods):
        ball("naso", (x, y - 0.95, z - 0.1), (0.17, 0.12, 0.13), flat(INK, coat=0.8))
        tube("bocca", [(x - 0.3, y - 0.86, z - 0.3, 0.035), (x, y - 1.0, z - 0.4, 0.04), (x + 0.3, y - 0.86, z - 0.3, 0.035)], flat(INK))
        if mood == "lingua":
            tube("lingua", [(x, y - 0.9, z - 0.42, 0.15), (x + 0.03, y - 1.02, z - 0.66, 0.16), (x + 0.05, y - 1.0, z - 0.85, 0.12)], flat("ff7f96", coat=0.6), squash=0.4)
        elif mood == "denti":
            monsters.teeth([(V((x + q * 0.19, y - 0.93, z - 0.32)), V((x + q * 0.19, y - 0.98, z - 0.62)), 0.09) for q in (-1, 1)])
        if collar and body:
            tube("collare", [(x * 0.86 + math.cos(a * math.tau / 12) * 0.5, y * 0.6 + 0.15 + math.sin(a * math.tau / 12) * 0.5, z - 0.62, 0.09) for a in range(13)], flat(collar, coat=0.6), per=3, seg=8)
    return s


def bat(color="viola", right=1.0, left=1.0, mouth="denti", wings="6a4ab0", r=1.05, **kw):
    """Un pipistrello fattorino: right e left alzano le ali (1 aperte, -1 giù)."""
    parts = [((0, 0, 0), (r, 0.9 * r, r))]
    tubes = [[(s * 0.5 * r, 0, 0.65 * r, 0.32 * r), (s * 0.75 * r, 0, 1.25 * r, 0.2 * r), (s * 0.8 * r, 0, 1.6 * r, 0.03)] for s in (-1, 1)]
    for s in (-1, 1):
        parts.append(((s * 0.4 * r, -0.2, -0.98 * r), (0.2 * r, 0.3 * r, 0.16 * r)))
    mk, mw, mh = MOUTHS[mouth]
    s = beast(parts, tubes, color, ((-0.38 * r, 0.15 * r, 0.33 * r), (0.38 * r, 0.15 * r, 0.33 * r)), (mk, 0, -0.42 * r, mw * r * 1.7, mh * r * 1.7), **kw)
    for q, up in ((-1, left), (1, right)):
        wing([(q * x * r, 0.25, z * r * (up if i else 1)) for i, (x, z) in enumerate(((0.7, 0.1), (1.4, 1.0), (2.3, 1.15), (2.75, 0.4), (2.2, 0.35), (1.95, -0.25), (1.5, 0.05), (1.1, -0.45)))], wings, (1, 2, 3, 5), "3a2a5e")
    return s


# ---------------------------------------------------------------- la cancelleria

def digits(at, text, size=1.0, color="ff5a3a", glow=1, parent=None, off=None):
    """Cifre a sette segmenti, rivolte verso -Y."""
    on = {"0": "abcdef", "1": "bc", "2": "abged", "3": "abgcd", "4": "fgbc", "5": "afgcd", "6": "afgedc", "7": "abc", "8": "abcdefg", "9": "abcdfg", "-": "g"}
    seg = {"a": (0, 0.42, 0), "g": (0, 0, 0), "d": (0, -0.42, 0), "b": (0.22, 0.21, 1), "c": (0.22, -0.21, 1), "f": (-0.22, 0.21, 1), "e": (-0.22, -0.21, 1)}
    t = empty(at, (0, 0, 0), size)
    t.parent = parent
    for i, c in enumerate(text):
        x0 = (i - (len(text) - 1) / 2) * 0.72
        for s, (x, z, up) in seg.items():
            if s in on.get(c, "") or off:
                box("cifra", (0.13, 0.08, 0.42) if up else (0.44, 0.08, 0.13), flat(color, glow=glow) if s in on.get(c, "") else flat(off), (x0 + x, 0, z), parent=t, bevel=0.02)
    return t


def display(at, text, size=1.0, color="ff5a3a", frame="4a4468"):
    """Il tabellone dei numeri."""
    x, y, z = at
    w = len(text) * 0.72 + 0.5
    box("tabellone", (w * size + 0.24, 0.3, 1.5 * size), flat(frame, coat=0.3), at, bevel=0.08)
    box("schermo", (w * size, 0.3, 1.24 * size), flat("1c1428"), (x, y - 0.05, z), bevel=0.04)
    digits((x, y - 0.22, z), text, size, color)


def numtag(at, text="7", rot=(0, 0, 0), size=1.0, color="ffd23a", parent=None):
    """Il numerino: un biglietto con la tacca in cima e la cifra grande."""
    t = empty(at, rot, size)
    t.parent = parent
    box("numerino", (0.55 * len(text) + 0.4, 0.05, 1.25), flat(color), parent=t, bevel=0.02)
    lathe("tacca", [(0, -0.05), (0.16, -0.05), (0.16, 0.05), (0, 0.05)], flat("5a4468"), (0, 0, 0.62), (90, 0, 0), seg=16, parent=t)
    digits((0, -0.05, -0.08), text, 0.78, INK, 0, t)
    return t


def form(at, rot=(0, 0, 0), size=1.0, top="7fb0e0", paper=WHITE, parent=None, w=0.95, h=1.3, seal=None, lines=3):
    """Un modulo, rivolto verso -Y: riga colorata, righe scritte, il bollo se c'è."""
    t = empty(at, rot, size)
    t.parent = parent
    box("foglio", (w, 0.04, h), flat(paper), parent=t, bevel=0.01)
    box("intestazione", (w * 0.8, 0.055, 0.16), flat(top), (0, 0, h * 0.36), parent=t, bevel=0.005)
    for q in range(lines):
        box("riga", (w * (0.78 - 0.2 * (q % 2)), 0.055, 0.075), flat("8a86a8"), (-0.06 * (q % 2) * w * 1.6, 0, h * 0.15 - q * 0.2), parent=t, bevel=0.003)
    if seal:
        stampmark((w * 0.2, -0.06, -h * 0.26), 0.26, seal, t)
    return t


def stampmark(at, r=0.4, kind="croce", parent=None, rot=(0, 0, 0), color="e2283a"):
    """L'impronta di un timbro: un cerchio con dentro un segno."""
    t = empty(at, rot, r)
    t.parent = parent
    m = flat(color, glow=0)
    tube("bollo", [(math.cos(i * math.tau / 20), 0, math.sin(i * math.tau / 20), 0.15) for i in range(21)], m, per=2, seg=8, squash=1).parent = t
    if kind == "croce":
        for a in (45, -45):
            box("croce", (1.45, 0.14, 0.32), m, (0, 0, 0), (0, a, 0), parent=t, bevel=0.03)
    elif kind == "ok":
        tube("spunta", [(-0.5, 0, 0.0, 0.16), (-0.12, 0, -0.42, 0.16)], m, per=2, seg=8).parent = t
        tube("spunta", [(-0.12, 0, -0.42, 0.16), (0.55, 0, 0.5, 0.16)], m, per=2, seg=8).parent = t
    elif kind == "cuore":
        for q in (-1, 1):
            tube("cuore", [(0, 0, -0.48, 0.08), (q * 0.22, 0, -0.12, 0.25), (q * 0.24, 0, 0.14, 0.28)], m).parent = t
    return t


def stamp(at, rot=(0, 0, 0), size=1.0, color="b8433c", base="6a4468", ink=RED):
    """Un timbro: la gomma sta nell'origine, il manico sale lungo +Z."""
    t = empty(at, rot, size)
    lathe("gomma", [(0, 0), (0.62, 0), (0.62, 0.14), (0, 0.14)], flat(ink), parent=t)
    lathe("base", [(0, 0.14), (0.7, 0.14), (0.7, 0.42), (0.3, 0.55), (0, 0.55)], flat(base, coat=0.5), parent=t)
    lathe("manico", [(0, 0.5), (0.2, 0.5), (0.17, 0.9), (0.4, 1.3), (0.42, 1.55), (0.25, 1.8), (0, 1.85)], flat(color, coat=0.7), parent=t)
    return t


def pila(at, n=6, size=1.0, seed=1, rot=(0, 0, 0), colors=("e2563a", "ffd23a", "4a90d9", "4fae8c", "f2f0e6", "b06ad0")):
    """Una pila di pratiche: cartelline colorate coi fogli che spuntano."""
    rng = random.Random(seed)
    t = empty(at, rot, size)
    for i in range(n):
        a, x = rng.uniform(-9, 9), rng.uniform(-0.08, 0.08)
        c = colors[(i + seed) % len(colors)]
        box("fogli", (1.42, 1.08, 0.2), flat(WHITE), (x, -0.03, 0.14 + i * 0.27), (0, 0, a), parent=t, bevel=0.02)
        for q in (0.02, 0.24):
            box("cartellina", (1.55, 1.12, 0.05), flat(c), (x, 0, i * 0.27 + q), (0, 0, a), parent=t, bevel=0.015)
        box("dorso", (0.07, 1.12, 0.25), flat(c), (x - 0.76, 0, 0.13 + i * 0.27), (0, 0, a), parent=t, bevel=0.015)
    return t


def mug(at, rot=(0, 0, 0), size=1.0, color="e2563a", coffee="5a3020"):
    """Una tazza: il fondo nell'origine."""
    t = empty(at, rot, size)
    lathe("tazza", [(0, 0), (0.42, 0), (0.48, 0.1), (0.48, 0.95), (0.4, 0.95), (0.4, 0.2), (0, 0.2)], flat(color, coat=0.6), parent=t)
    if coffee:
        lathe("caffe", [(0, 0.82), (0.41, 0.82), (0.41, 0.85), (0, 0.85)], flat(coffee, coat=0.5), parent=t)
    tube("manico", [(0.45, 0, 0.78, 0.08), (0.82, 0, 0.7, 0.09), (0.8, 0, 0.32, 0.09), (0.45, 0, 0.22, 0.08)], flat(color, coat=0.6)).parent = t
    return t


def steam(at, size=1.0, n=2, color="ffffff"):
    x, y, z = at
    for i in range(n):
        q = (i - (n - 1) / 2) * 0.36 * size
        tube("vapore", [(x + q, y, z, 0.03), (x + q + 0.13 * size, y, z + 0.28 * size, 0.075 * size), (x + q - 0.1 * size, y, z + 0.6 * size, 0.075 * size), (x + q + 0.05 * size, y, z + 0.95 * size, 0.02)], flat(color, glow=1), seg=8)


def candle(at, size=1.0, parent=None, dish=True, lit=True):
    t = empty(at, (0, 0, 0), size)
    t.parent = parent
    if dish:
        lathe("piattino", [(0, 0), (0.5, 0), (0.6, 0.14), (0, 0.1)], flat("c99b3f", coat=0.7), parent=t)
    lathe("candela", [(0, 0.05), (0.25, 0.05), (0.25, 0.95), (0.12, 1.0), (0, 1.0)], flat("fff1d2", coat=0.2), parent=t)
    for a, z in ((250, 0.6), (300, 0.75), (200, 0.8)):
        tube("cera", [(math.cos(math.radians(a)) * 0.24, math.sin(math.radians(a)) * 0.24, 0.95, 0.06), (math.cos(math.radians(a)) * 0.27, math.sin(math.radians(a)) * 0.27, z, 0.08)], flat("fff1d2"), per=3, seg=8).parent = t
    if lit:
        for c, r, h, y in ((LAVA, 0.19, 0.62, 0), ("ffe45a", 0.12, 0.42, -0.12)):
            lathe("fiammella", [(0, 0), (r * 0.8, 0.08), (r, h * 0.35), (r * 0.5, h * 0.7), (0, h)], flat(c, glow=1), (0, y, 1.08), seg=16, parent=t)
    return t


def desk(at=(0, -1.6, 0), w=4.4, h=1.35, color="b0703c", d=1.3, rot=(0, 0, 0)):
    """La scrivania: il piano sta a z = h."""
    t = empty(at, rot)
    box("piano", (w, d, 0.2), flat(color, coat=0.4), (0, 0, h - 0.1), parent=t, bevel=0.05)
    box("pannello", (w * 0.92, d * 0.8, h - 0.2), flat(color), (0, 0.05, (h - 0.2) / 2), parent=t, bevel=0.03)
    for s in (-1, 1):
        box("cassetto", (w * 0.26, 0.08, h * 0.48), flat(color, coat=0.3), (s * w * 0.3, -d * 0.4, h * 0.45), parent=t, bevel=0.03)
        ball("pomello", (s * w * 0.3, -d * 0.4 - 0.1, h * 0.5), 0.09, flat(GOLD, coat=0.8)).parent = t
    return t


def cabinet(at, n=4, color="7f9fa8", w=1.5, rot=(0, 0, 0), open_=()):
    """Uno schedario; open_ dice quali cassetti sono aperti."""
    t = empty(at, rot)
    h = n * 1.15
    box("schedario", (w, 1.2, h + 0.1), flat(color, coat=0.3), (0, 0, h / 2), parent=t, bevel=0.05)
    for i in range(n):
        y = -0.62 - (0.75 if i in open_ else 0)
        z = 0.6 + i * 1.15
        box("cassetto", (w * 0.88, 0.1, 0.98), flat(color, coat=0.5), (0, y, z), parent=t, bevel=0.04)
        box("etichetta", (0.5, 0.05, 0.24), flat(WHITE), (0, y - 0.05, z + 0.18), parent=t, bevel=0.01)
        box("maniglia", (0.5, 0.12, 0.1), flat(GOLD, coat=0.7), (0, y - 0.08, z - 0.18), parent=t, bevel=0.03)
        if i in open_:
            box("fianco", (w * 0.8, 0.8, 0.8), flat(color), (0, y + 0.4, z - 0.05), parent=t, bevel=0.02)
            for q in range(3):
                box("pratica", (w * 0.72, 0.1, 0.9), flat(("ffd23a", WHITE, "e2563a")[q]), (0, y + 0.2 + q * 0.2, z + 0.2), (0, 3 * (q - 1), 0), parent=t, bevel=0.01)
    return t


def handset(at, rot=(0, 0, 0), size=1.0, color="2f2a44"):
    """La cornetta, lunga lungo Z, coi due padiglioni verso -X."""
    t = empty(at, rot, size)
    tube("cornetta", [(0, 0, -0.5, 0.15), (0.2, 0, 0, 0.13), (0, 0, 0.5, 0.15)], flat(color, coat=0.6)).parent = t
    for z in (-0.52, 0.52):
        lathe("padiglione", [(0, 0), (0.24, 0), (0.28, 0.26), (0, 0.26)], flat(color, coat=0.6), (0.05, 0, z), (0, -90, 0), parent=t)
    return t


def phone(at, rot=(0, 0, 0), size=1.0, color=RED, down=True):
    """Il telefono a disco."""
    t = empty(at, rot, size)
    block("telefono", (0, 0, 0.32), (0.62, 0.5, 0.34), flat(color, coat=0.7), n=4, taper=0.35).parent = t
    lathe("disco", [(0, 0), (0.3, 0), (0.3, 0.08), (0, 0.08)], flat(WHITE), (0, -0.4, 0.34), (62, 0, 0), parent=t)
    if down:
        handset((0, 0, 0.8), (0, 90, 0), 0.95, color).parent = t
    return t


def clock(at, r=0.9, hour=10, minute=10, rot=(0, 0, 0), frame="c99b3f", parent=None):
    t = empty(at, rot, r)
    t.parent = parent
    lathe("cassa", [(0, 0), (1.0, 0), (1.0, 0.2), (0.86, 0.26), (0.86, 0.2), (0, 0.2)], flat(frame, coat=0.6), rot=(90, 0, 0), parent=t)
    lathe("quadrante", [(0, 0), (0.88, 0), (0.88, 0.22), (0, 0.22)], flat(WHITE), rot=(90, 0, 0), parent=t)
    for i in range(12):
        a = i * math.tau / 12
        box("ora", (0.07, 0.04, 0.2 if i % 3 == 0 else 0.1), flat(INK), (math.sin(a) * 0.72, -0.24, math.cos(a) * 0.72), (0, math.degrees(a), 0), parent=t, bevel=0.005)
    for a, l, w in ((hour * 30 + minute / 2, 0.45, 0.075), (minute * 6, 0.66, 0.05)):
        q = math.radians(a)
        tube("lancetta", [(0, -0.28, 0, w), (math.sin(q) * l, -0.28, math.cos(q) * l, w)], flat(INK), per=2, seg=8).parent = t
    ball("perno", (0, -0.3, 0), 0.1, flat(RED)).parent = t
    return t


def hourglass(at, size=1.0, level=0.5, rot=(0, 0, 0)):
    t = empty(at, rot, size)
    for z in (0, 2.4):
        lathe("tavoletta", [(0, 0), (0.95, 0), (0.95, 0.2), (0, 0.2)], flat("c99b3f", coat=0.6), (0, 0, z), parent=t)
    for a in (30, 150, 270):
        x, y = math.cos(math.radians(a)) * 0.8, math.sin(math.radians(a)) * -0.8
        if y > -0.5:
            tube("colonnina", [(x, y, 0.1, 0.08), (x, y, 2.5, 0.08)], flat("c99b3f", coat=0.6), per=2).parent = t
    lathe("vetro", [(0, 0.2), (0.66, 0.25), (0.7, 0.75), (0.12, 1.3), (0.7, 1.85), (0.66, 2.35), (0, 2.4)], flat("bfe6f0", coat=0.9), parent=t)
    lathe("sabbia", [(0, 0.22), (0.72, 0.24), (0.73, 0.2 + 0.7 * level), (0, 0.5 + 0.7 * level)], flat("ffb84a"), parent=t)
    lathe("sabbia", [(0, 1.3), (0.2, 1.4), (0.15 + 0.6 * (1 - level), 1.4 + 0.45 * (1 - level)), (0, 1.4 + 0.45 * (1 - level))], flat("ffb84a"), parent=t)
    return t


def lamp(at, rot=(0, 0, 0), size=1.0, color="3f9a78"):
    """La lampada da tavolo."""
    t = empty(at, rot, size)
    lathe("base", [(0, 0), (0.4, 0), (0.4, 0.1), (0, 0.14)], flat("c99b3f", coat=0.7), parent=t)
    tube("stelo", [(0, 0, 0.1, 0.06), (0.05, 0, 0.7, 0.06), (0, 0, 1.2, 0.06)], flat("c99b3f", coat=0.7)).parent = t
    lathe("paralume", [(0.62, 0), (0.6, 0.15), (0.28, 0.5), (0, 0.55), (0, 0.45), (0.5, 0.05)], flat(color, coat=0.6), (0, 0, 1.05), parent=t)
    ball("luce", (0, 0, 1.08), (0.42, 0.42, 0.14), flat("fff2a0", glow=1)).parent = t
    return t


def swivel(at, rot=(0, 0, 0), size=1.0, color="4a90d9", seat=0.75):
    """La sedia girevole: il sedile sta a `seat`."""
    t = empty(at, rot, size)
    for i in range(5):
        a = i * math.tau / 5 - 0.3
        tube("razza", [(0, 0, 0.3, 0.08), (math.cos(a) * 0.7, math.sin(a) * 0.7, 0.2, 0.07)], flat("5a5470", coat=0.5), per=2, seg=8).parent = t
        ball("rotella", (math.cos(a) * 0.72, math.sin(a) * 0.72, 0.1), 0.12, flat(INK)).parent = t
    tube("fusto", [(0, 0, 0.2, 0.1), (0, 0, seat - 0.1, 0.1)], flat("5a5470", coat=0.5), per=2).parent = t
    block("sedile", (0, 0, seat - 0.1), (0.85, 0.8, 0.16), flat(color, coat=0.3), n=4).parent = t
    block("schienale", (0, 0.78, seat + 1.15), (0.95, 0.16, 0.95), flat(color, coat=0.3), n=3.4).parent = t
    return t


def typewriter(at, rot=(0, 0, 0), size=1.0, color="3f8f8a", sheet=True):
    t = empty(at, rot, size)
    block("macchina", (0, 0.1, 0.3), (0.95, 0.65, 0.32), flat(color, coat=0.6), n=5, taper=0.15).parent = t
    lathe("rullo", [(0, -1.05), (0.17, -1.05), (0.17, 1.05), (0, 1.05)], flat("2f2a44"), (0, 0.3, 0.72), (0, 90, 0), parent=t)
    for r in range(2):
        for i in range(6):
            ball("tasto", (-0.62 + i * 0.25, -0.6 - r * 0.2, 0.42 - r * 0.14), (0.1, 0.09, 0.07), flat(WHITE)).parent = t
    if sheet:
        form((0, 0.32, 1.35), (-6, 0, 0), 1.0, parent=t)
    return t


def computer(at, rot=(0, 0, 0), size=1.0, screen="7af0b0", sign=None, case="e6dcc3"):
    """Un vecchio monitor bombato, con lo schermo verso -Y; sign: "croce", "ok", "cuore"."""
    t = empty(at, rot, size)
    block("monitor", (0, 0, 0.95), (0.95, 0.75, 0.78), flat(case, coat=0.3), n=5, taper=0.05).parent = t
    block("schermo", (0, -0.7, 1.0), (0.74, 0.1, 0.55), flat(screen, glow=1), n=5).parent = t
    block("piede", (0, 0, 0.1), (0.6, 0.55, 0.12), flat(case), n=5).parent = t
    if sign:
        stampmark((0, -0.86, 1.0), 0.36, sign, t)
    return t


def dispenser(at, size=1.0, pole=1.9, text="7", rot=(0, 0, 0)):
    """La macchinetta dei numeri, rossa e tonda, col bigliettino fuori."""
    t = empty(at, rot, size)
    if pole:
        lathe("piede", [(0, 0), (0.6, 0), (0.6, 0.12), (0.1, 0.2), (0.1, pole), (0, pole)], flat("8a8fa8", coat=0.6), parent=t)
    lathe("macchinetta", [(0, -0.3), (0.72, -0.3), (0.78, -0.2), (0.78, 0.2), (0.72, 0.3), (0, 0.3)], flat(RED, coat=0.8), (0, 0, pole + 0.65), (90, 0, 0), parent=t)
    block("becco", (0.42, 0, pole + 0.22), (0.5, 0.28, 0.24), flat(RED, coat=0.8), (0, 24, 0), n=4).parent = t
    lathe("mozzo", [(0, 0), (0.3, 0), (0.3, 0.06), (0, 0.06)], flat(WHITE), (0, -0.3, pole + 0.65), (90, 0, 0), parent=t)
    if text:
        numtag((0.85, -0.1, pole - 0.35), text, (0, -14, 0), 0.6, parent=t)
    return t


def machine(at, size=1.0, rot=(0, 0, 0), color="d8405c", cup=True, face=False):
    """La macchinetta del caffè, col vano e la tazzina."""
    t = empty(at, rot, size)
    box("macchinetta", (2.2, 1.5, 4.6), flat(color, coat=0.5), (0, 0, 2.3), parent=t, bevel=0.12)
    box("fascia", (2.24, 1.54, 0.3), flat(WHITE), (0, 0, 3.9), parent=t, bevel=0.04)
    box("pannello", (1.7, 0.1, 1.1), flat("fff1d2"), (0, -0.74, 3.05), parent=t, bevel=0.05)
    if not face:
        for x, z, c in ((0.35, 3.3, "4fae5c"), (0.65, 3.3, RED), (0.35, 2.95, "ffd23a"), (0.65, 2.95, "4a90d9")):
            ball("tasto", (x, -0.8, z), 0.12, flat(c, coat=0.7)).parent = t
        q = empty((-0.4, -0.86, 2.75), (0, 0, 0), 0.55)
        q.parent = t
        mug((0, 0, 0), color=WOOD).parent = q
    box("vano", (1.3, 0.1, 1.2), flat("2c2238"), (0, -0.74, 1.45), parent=t, bevel=0.05)
    if cup:
        mug((0, -0.95, 0.9), size=0.55, color=WHITE).parent = t
        tube("getto", [(0, -0.95, 1.95, 0.06), (0, -0.95, 1.4, 0.06)], flat("5a3020"), per=2, seg=8).parent = t
    box("ripiano", (1.4, 0.6, 0.1), flat("6a6484"), (0, -0.95, 0.85), parent=t, bevel=0.02)
    return t


def suitcase(at, rot=(0, 0, 0), size=1.0, color="c8743c", stickers=True):
    t = empty(at, rot, size)
    box("valigia", (1.9, 0.62, 1.35), flat(color, coat=0.4), (0, 0, 0.7), parent=t, bevel=0.14)
    for x in (-0.6, 0.6):
        box("cinghia", (0.16, 0.66, 1.38), flat("7a3f28"), (x, 0, 0.7), parent=t, bevel=0.03)
    tube("maniglia", [(-0.3, 0, 1.35, 0.07), (-0.2, 0, 1.6, 0.07), (0.2, 0, 1.6, 0.07), (0.3, 0, 1.35, 0.07)], flat("7a3f28")).parent = t
    if stickers:
        ball("adesivo", (0.05, -0.3, 0.85), (0.26, 0.05, 0.26), flat("ffd23a")).parent = t
        ball("adesivo", (0.1, -0.32, 0.45), (0.22, 0.04, 0.15), flat("4ac0d8")).parent = t
    return t


def envelope(at, rot=(0, 0, 0), size=1.0, color=WHITE, seal=RED, parent=None):
    t = empty(at, rot, size)
    t.parent = parent
    box("busta", (1.1, 0.06, 0.75), flat(color), parent=t, bevel=0.02)
    for s in (-1, 1):
        tube("lembo", [(s * 0.52, -0.05, 0.35, 0.035), (0, -0.06, -0.02, 0.035)], flat("a08a98"), per=2, seg=6).parent = t
    ball("ceralacca", (0, -0.06, -0.02), (0.14, 0.06, 0.14), flat(seal, coat=0.5)).parent = t
    return t


def ribbon(points, width=0.34, color=WHITE, name="striscia", marks=0, mark="8a86a8"):
    """Una striscia di carta per il dritto verso la camera: ogni punto è (x, y, z), width la mezza larghezza."""
    c = [V(p[:3]) for p in k.curve([(*p, 0) for p in points], 8)]
    side = []
    for i in range(len(c)):
        q = (c[min(i + 1, len(c) - 1)] - c[max(i - 1, 0)]).cross(V((0, 1, 0)))
        q = q.normalized() if q.length > 1e-4 else side[-1]
        side.append(q if not side or q.dot(side[-1]) > -0.3 else -q)

    def strip(a, b, half, out, mat):
        bm = bmesh.new()
        prev = None
        for i in range(a, b + 1):
            pair = [bm.verts.new(c[i] + side[i] * half * q + V((0, -out, 0))) for q in (-1, 1)]
            if prev:
                bm.faces.new((prev[0], prev[1], pair[1], pair[0]))
            prev = pair
        o = k.link(name, k.mesh_of(bm), mat)
        o.modifiers.new("s", "SOLIDIFY").thickness = 0.04
        return o
    strip(0, len(c) - 1, width, 0, flat(color))
    for i in range(marks):
        a = int((i + 0.7) * (len(c) - 3) / marks)
        strip(a, a + 1, width * 0.62, 0.05, flat(mark))


def plane(at, rot=(0, 0, 0), size=1.0):
    """Un aeroplanino di carta visto da sopra, con la punta verso +X."""
    t = empty(at, rot, size)
    for pts, c in ((((1, 0), (-0.85, 0.72), (-0.6, 0.1)), WHITE), (((1, 0), (-0.6, -0.1), (-0.85, -0.72)), WHITE), (((1, 0), (-0.6, 0.12), (-0.95, 0), (-0.6, -0.12)), "a8bce8")):
        bm = bmesh.new()
        bm.faces.new([bm.verts.new((x, 0.12 if c != WHITE else 0, z)) for x, z in pts])
        o = k.link("aereo", k.mesh_of(bm), flat(c))
        o.data.shade_flat()
        o.modifiers.new("s", "SOLIDIFY").thickness = 0.06
        o.parent = t
    return t


def cobweb(at, size=1.0, rot=(0, 0, 0), color="e8e4f6"):
    """Una ragnatela d'angolo: l'angolo è nell'origine e si apre verso +X e -Z."""
    t = empty(at, rot, size)
    rays = [V((math.cos(math.radians(a)), 0, -math.sin(math.radians(a)))) for a in (0, 30, 60, 90)]
    for d in rays:
        tube("filo", [(0, 0, 0, 0.055), (*d * 1.5, 0.05)], flat(color), per=2, seg=6).parent = t
    for r in (0.6, 1.05):
        for a, b in zip(rays, rays[1:]):
            tube("filo", [(*a * r, 0.05), (*((a + b) * r * 0.42), 0.05), (*b * r, 0.05)], flat(color), per=3, seg=6).parent = t


def beach(at, size=1.0, rot=(0, 0, 0), frame="f7c23a"):
    """La foto del mare: sole, acqua, sabbia e una palma."""
    t = empty(at, rot, size)
    box("cornice", (3.0, 0.12, 2.3), flat(frame, coat=0.5), parent=t, bevel=0.05)
    box("cielo", (2.7, 0.14, 2.0), flat("8fe0ff", glow=1), (0, -0.01, 0), parent=t, bevel=0.01)
    box("mare", (2.7, 0.16, 0.62), flat("2f9ad8", glow=1), (0, -0.01, -0.25), parent=t, bevel=0.01)
    box("sabbia", (2.7, 0.18, 0.5), flat("ffe09a", glow=1), (0, -0.01, -0.75), parent=t, bevel=0.01)
    ball("sole", (-0.75, -0.08, 0.55), (0.3, 0.05, 0.3), flat("fff04a", glow=1)).parent = t
    tube("palma", [(0.8, -0.14, -0.7, 0.09), (0.7, -0.14, 0.0, 0.07), (0.85, -0.14, 0.35, 0.06)], flat("8c5a34")).parent = t
    for a in (20, 70, 125, 170, -25, 205):
        q = math.radians(a)
        tube("foglia", [(0.85, -0.16, 0.35, 0.09), (0.85 + math.cos(q) * 0.55, -0.16, 0.38 + math.sin(q) * 0.36, 0.03)], flat("3fae5c"), per=3, seg=8, squash=0.5).parent = t


def bone(at, rot=(0, 0, 0), size=1.0):
    t = empty(at, rot, size)
    m = flat("fff3d6", coat=0.3)
    tube("osso", [(-0.5, 0, 0, 0.13), (0.5, 0, 0, 0.13)], m, per=2).parent = t
    for x in (-0.55, 0.55):
        for z in (-0.13, 0.13):
            ball("nocca", (x, 0, z), 0.18, m).parent = t


# i cinque accessori del set (SPEC §7.1), da mettere in testa

def cuffie(at, s=1.0, color="3a3454", pad="ffd23a", wide=1.1, drop=0.95):
    """Le cuffie da centralino: `at` è la cima della testa, wide e drop dove stanno le orecchie."""
    x, y, z = at
    w, d = wide * s, drop * s
    tube("archetto", [(x - w, y, z - d, 0.1 * s), (x - w * 0.8, y, z - 0.25 * s, 0.1 * s), (x, y, z + 0.1 * s, 0.11 * s), (x + w * 0.8, y, z - 0.25 * s, 0.1 * s), (x + w, y, z - d, 0.1 * s)], flat(color, coat=0.6))
    for q in (-1, 1):
        ball("cuffia", (x + q * w, y, z - d), (0.24 * s, 0.38 * s, 0.4 * s), flat(pad, coat=0.6))
    tube("microfono", [(x + w, y - 0.1, z - d - 0.2 * s, 0.06 * s), (x + w * 0.95, y - 0.8 * s, z - d - 0.65 * s, 0.06 * s), (x + w * 0.62, y - 1.12 * s, z - d - 0.78 * s, 0.06 * s)], flat(color))
    ball("spugnetta", (x + w * 0.58, y - 1.14 * s, z - d - 0.78 * s), 0.14 * s, flat(INK))


def strawhat(at, size=1.0, rot=(0, 0, 0), color="ffd98a", band=RED):
    t = empty(at, rot, size)
    lathe("tesa", [(0, 0), (1.45, -0.08), (1.45, 0.02), (0.7, 0.12), (0, 0.12)], flat(color), parent=t)
    lathe("cupola", [(0.72, 0.08), (0.66, 0.6), (0.4, 0.75), (0, 0.76)], flat(color), parent=t)
    lathe("nastro", [(0.7, 0.1), (0.76, 0.1), (0.72, 0.32), (0.66, 0.32)], flat(band), parent=t)


def nightcap(at, size=1.0, color="4a90d9", side=1):
    x, y, z = at
    s = size
    tube("berretto", [(x, y, z - 0.25 * s, 0.85 * s), (x + 0.1 * side * s, y, z + 0.35 * s, 0.55 * s), (x + 0.75 * side * s, y - 0.1, z + 0.75 * s, 0.28 * s), (x + 1.3 * side * s, y - 0.2, z + 0.2 * s, 0.1 * s)], flat(color))
    ball("pompon", (x + 1.35 * side * s, y - 0.2, z + 0.05 * s), 0.24 * s, flat(WHITE))


def tophat(at, size=1.0, rot=(0, 0, 0), color="3a3054", band=RED):
    t = empty(at, rot, size)
    lathe("cilindro", [(0, -0.06), (1.0, -0.06), (1.0, 0.06), (0.6, 0.1), (0.66, 1.1), (0, 1.12)], flat(color, coat=0.4), parent=t)
    lathe("nastro", [(0.6, 0.12), (0.67, 0.12), (0.68, 0.36), (0.6, 0.36)], flat(band), parent=t)


def horns(at, size=1.0, color=CREAM, wide=0.6):
    x, y, z = at
    for q in (-1, 1):
        tube("corno", [(x + q * wide * size, y, z - 0.15 * size, 0.25 * size), (x + q * (wide + 0.32) * size, y, z + 0.32 * size, 0.18 * size), (x + q * (wide + 0.16) * size, y - 0.1, z + 0.85 * size, 0.02)], flat(color, coat=0.4))


# ---------------------------------------------------------------- i luoghi

def room(wall="6b5aa0", floor="8a6a9a", tile=None, base="4a3a78", step_=1.6, back=5.6):
    """Pavimento (a scacchi con `tile`) e parete di fondo."""
    box("pavimento", (40, 30, 0.2), flat(floor), (0, 0, -0.1), bevel=0.01)
    if tile:
        for i in range(-6, 7):
            for j in range(-4, 5):
                if (i + j) % 2:
                    box("mattonella", (step_, step_, 0.02), flat(tile), (i * step_, j * step_, 0.01), bevel=0.004)
    box("parete", (40, 0.3, 24), flat(wall), (0, back + 0.15, 12), bevel=0.01)
    box("zoccolo", (40, 0.12, 0.5), flat(base), (0, back - 0.06, 0.25), bevel=0.02)


def firewindow(at, w=1.7, h=2.6, frame="4a3a78", seed=1, sky="ff9a3a"):
    """Una finestra ad arco che dà sulle fiamme."""
    x, y, z = at
    r = w / 2
    lathe("arco", [(0, 0), (r + 0.18, 0), (r + 0.18, 0.2), (0, 0.2)], flat(frame), (x, y, z + h / 2), (90, 0, 0))
    box("telaio", (w + 0.36, 0.2, h), flat(frame), (x, y - 0.1, z), bevel=0.02)
    lathe("cielo", [(0, 0), (r, 0), (r, 0.24), (0, 0.24)], flat(sky, glow=1), (x, y, z + h / 2), (90, 0, 0))
    box("cielo", (w, 0.24, h - 0.3), flat(sky, glow=1), (x, y - 0.12, z + 0.1), bevel=0.01)
    rng = random.Random(seed)
    for i in range(3):
        q = x + (i - 1) * w * 0.3
        s = rng.uniform(0.75, 1.1) * h * 0.55
        for c, a, d in (("ff5a2e", 1.0, 0.02), ("ffe45a", 0.6, 0.08)):
            o = lathe("fiamma", [(0, 0), (w * 0.2 * a, 0.05), (w * 0.22 * a, s * 0.35 * a), (w * 0.1 * a, s * 0.7 * a), (0, s * a)], flat(c, glow=1), (q, y - 0.27 - d, z - h / 2 + 0.1), (0, rng.uniform(-6, 6), 0), seg=16)
            o.scale.y = 0.15
    box("davanzale", (w + 0.6, 0.6, 0.18), flat(frame), (x, y - 0.25, z - h / 2), bevel=0.03)
    box("traversa", (0.12, 0.14, h + r - 0.3), flat(frame), (x, y - 0.3, z + r / 2), bevel=0.01)


def rocks(color="4a3a78", ys=5.0, seed=3, low_=0.8, high=2.2, z=13, n=9, down=True):
    """Stalattiti (o stalagmiti) sul fondo."""
    rng = random.Random(seed)
    for i in range(n):
        x = (i - (n - 1) / 2) * 1.35 + rng.uniform(-0.3, 0.3)
        h = rng.uniform(low_, high)
        lathe("roccia", [(0, -h if down else h), (0.18, -h * 0.75 if down else h * 0.75), (0.75, 0), (0, 0)], flat(color), (x, ys, z), seg=9)


PAINT = {  # parete, pavimento, mattonella, zoccolo
    "viola": ("7560b8", "9a80b8", "8268a4", "48367c"), "verde": ("4f9a8c", "c8b088", "b09468", "2c5c60"), "bordeaux": ("a8405c", "d8a070", "c08050", "64203c"),
    "blu": ("4a6fc0", "8fa0d0", "7486c0", "2c3f86"), "ocra": ("e8a848", "a8604a", "8c4a40", "a85a34"), "rosa": ("e88aa8", "b0a0d8", "c8bcec", "a04a78"),
    "menta": ("8fd8c0", "e8d0a8", "d0b088", "3f8a80"), "notte": ("3f3a80", "6a60a8", "5a5098", "28245a"), "arancio": ("e87848", "b88088", "a06a78", "8c3440"),
}


def ufficio(paint="viola", windows=(-2.3, 2.3), cabs=((-3.4, 3), (3.5, 2)), z=5.0, lampada=True):
    """L'ufficio: le finestre sulle fiamme, gli schedari, la lampada."""
    wall, floor, tile, base = PAINT[paint]
    room(wall, floor, tile, base)
    for i, x in enumerate(windows):
        firewindow((x, 5.5, z), frame=base, seed=i + 2)
    for i, (x, n) in enumerate(cabs):
        cabinet((x, 4.6, 0), n, ("7fb0a8", "c8a05a")[i % 2])
        if i % 2 == 0:
            pila((x, 4.5, n * 1.15 + 0.05), 3, 0.8, seed=i + 4)
    if lampada:
        tube("filo", [(0, 3.4, 8.6, 0.05), (0, 3.4, 14, 0.05)], flat(INK), per=2)
        lathe("campana", [(1.1, 0), (0.4, 0.7), (0, 0.75), (0, 0.6), (0.95, 0)], flat("3f9a78", coat=0.5), (0, 3.4, 7.9))
        ball("lampadina", (0, 3.4, 7.95), (0.5, 0.5, 0.25), flat("fff2a0", glow=1))


def shutter(at, w=2.0, h=2.2, color="9aa4c0"):
    x, y, z = at
    n = max(3, round(h / 0.3))
    for i in range(n):
        box("stecca", (w, 0.14, h / n * 0.94), flat(color, coat=0.4), (x, y, z + (i + 0.5) * h / n), bevel=0.05)
    box("bordo", (w, 0.2, 0.16), flat("5a5478"), (x, y - 0.02, z), bevel=0.04)


def window(at, w=2.2, h=2.4, frame="e6c890", state="chiuso", inside="fff0b0"):
    """Uno sportello: state chiuso (la serranda), aperto (luce) o buio."""
    x, y, z = at
    box("cornice", (w + 0.4, 0.3, h + 0.4), flat(frame, coat=0.3), (x, y, z + h / 2), bevel=0.06)
    box("dentro", (w, 0.34, h), flat({"aperto": inside}.get(state, "3a2f5a"), glow=1 if state == "aperto" else 0), (x, y - 0.02, z + h / 2), bevel=0.02)
    box("banco", (w + 0.7, 0.9, 0.2), flat(WOOD, coat=0.4), (x, y - 0.4, z - 0.15), bevel=0.05)
    if state == "chiuso":
        shutter((x, y - 0.2, z), w, h)


def sportelli(paint="verde", states=("chiuso", "aperto", "chiuso"), text="404", xs=(-3.1, 0, 3.1), z=2.2):
    """La sala degli sportelli, col tabellone."""
    wall, floor, tile, base = PAINT[paint]
    room(wall, floor, tile, base)
    box("bancone", (40, 0.8, z - 0.2), flat(base, coat=0.2), (0, 5.3, (z - 0.2) / 2), bevel=0.04)
    for x, s in zip(xs, states):
        window((x, 5.4, z), state=s)
    if text:
        display((0, 5.2, z + 4.0), text, 0.95)


def archivio(paint="verde", ladder=True, rows=5, seed=5):
    """L'archivio: scaffali di faldoni fino al soffitto."""
    wall, floor, tile, base = PAINT[paint]
    room(wall, floor, None, base)
    rng = random.Random(seed)
    colors = ("d8563c", "f0b83a", "4a8ac8", "5fae8c", "e8dcc0", "a86ac0")
    for r in range(rows):
        z = 0.25 + r * 2.0
        box("ripiano", (14, 1.2, 0.2), flat(WOOD), (0, 4.9, z), bevel=0.03)
        x = -5.4
        while x < 5.4:
            w = rng.uniform(0.42, 0.62)
            h = rng.uniform(1.25, 1.65)
            if rng.random() > 0.1:
                box("faldone", (w * 0.92, 0.8, h), flat(rng.choice(colors)), (x + w / 2, 4.8, z + 0.1 + h / 2), (0, rng.choice((0, 0, 0, 5)), 0), bevel=0.04)
                ball("tondo", (x + w / 2, 4.38, z + 0.45), (0.13, 0.04, 0.13), flat(WHITE))
            x += w
    for x in (-5.5, -1.9, 1.9, 5.5):
        box("montante", (0.22, 1.25, rows * 2.0 + 0.3), flat("7a4430"), (x, 4.85, rows + 0.1), bevel=0.03)
    if ladder:
        for s in (-0.4, 0.4):
            tube("scala", [(2.9 + s, 2.9, 0, 0.09), (2.9 + s, 4.0, 8.5, 0.09)], flat("ffd98a"), per=2, seg=8)
        for i in range(9):
            tube("piolo", [(2.5, 3.0 + i * 0.12, 0.6 + i * 0.92, 0.07), (3.3, 3.0 + i * 0.12, 0.6 + i * 0.92, 0.07)], flat("ffd98a"), per=2, seg=8)


def pausa(paint="rosa", mach=(2.7, 3.9), color="d8405c", neon=True):
    """La saletta: le piastrelle, la macchinetta, il quadro della tazza."""
    wall, floor, tile, base = PAINT[paint]
    room(wall, floor, tile, base)
    box("piastrelle", (40, 0.1, 2.6), flat(WHITE), (0, 5.5, 1.5), bevel=0.01)
    for i in range(-8, 9):
        box("fuga", (0.06, 0.12, 2.6), flat("c8c0d8"), (i * 0.85, 5.48, 1.5), bevel=0.005)
    for z in (0.95, 1.8):
        box("fuga", (40, 0.12, 0.06), flat("c8c0d8"), (0, 5.48, z), bevel=0.005)
    box("greca", (40, 0.16, 0.24), flat(base), (0, 5.45, 2.85), bevel=0.03)
    if mach:
        machine((mach[0], mach[1], 0), 1.05, (0, 0, -8 if mach[0] > 0 else 8), color)
    if neon:
        x = -2.2 if not mach or mach[0] > 0 else 2.2
        box("quadro", (2.3, 0.14, 2.3), flat("fff1d2"), (x, 5.45, 5.4), bevel=0.05)
        box("quadro", (2.0, 0.16, 2.0), flat("4ac0b8"), (x, 5.42, 5.4), bevel=0.03)
        mug((x - 0.12, 5.2, 4.85), size=1.0, color="ffd23a")
        steam((x - 0.1, 5.1, 5.85), 0.55)


def attesa(paint="menta", text="013", seats=True, disp=(-3.0, 2.2), plant_=True):
    """La sala d'attesa: le sedie in fila, la macchinetta dei numeri, il tabellone."""
    wall, floor, tile, base = PAINT[paint]
    room(wall, floor, tile, base)
    box("fascia", (40, 0.1, 0.4), flat(base), (0, 5.52, 2.9), bevel=0.02)
    if text:
        display((0.3, 5.3, 6.2), text, 1.15)
    if seats:
        for i, x in enumerate((-3.3, -1.65, 0, 1.65, 3.3)):
            block("sedile", (x, 4.3, 1.05), (0.7, 0.6, 0.13), flat(("ff8a4a", "4a90d9")[i % 2], coat=0.4), n=4)
            block("schienale", (x, 4.85, 1.95), (0.7, 0.13, 0.7), flat(("ff8a4a", "4a90d9")[i % 2], coat=0.4), n=4)
        box("trave", (9, 0.2, 0.2), flat("6a6484"), (0, 4.4, 0.8), bevel=0.03)
    if disp:
        dispenser((disp[0], disp[1], 0), 0.95)


@no_shadow()
def corridoio(paint="blu", glow="ffd27a", carpet="c8384c"):
    """Il corridoio senza fine: porte tutte uguali e una luce in fondo."""
    wall, floor, tile, base = PAINT[paint]
    box("pavimento", (9, 70, 0.2), flat(floor), (0, 25, -0.1), bevel=0.01)
    box("tappeto", (3.4, 70, 0.04), flat(carpet), (0, 25, 0.02), bevel=0.01)
    box("fondo", (12, 0.2, 14), flat(glow, glow=1), (0, 58, 5), bevel=0.01)
    box("soffitto", (9, 70, 0.2), flat(base), (0, 25, 9.1), bevel=0.01)
    for s in (-1, 1):
        box("parete", (0.2, 70, 9), flat(wall), (s * 4.2, 25, 4.5), bevel=0.01)
        box("zoccolo", (0.12, 70, 0.5), flat(base), (s * 4.05, 25, 0.25), bevel=0.01)
        for i in range(8):
            y = 1.0 + i * 4.4
            box("telaio", (0.16, 2.3, 5.2), flat("ffe0a0"), (s * 4.05, y, 2.6), bevel=0.04)
            box("porta", (0.2, 1.9, 4.9), flat(("b8563c", "3f8a78")[(i + (s > 0)) % 2], coat=0.3), (s * 4.0, y, 2.45), bevel=0.04)
            ball("pomolo", (s * 3.85, y - 0.65, 2.4), 0.14, flat(GOLD, coat=0.8))
    for i in range(7):
        ball("plafoniera", (0, 3 + i * 6, 8.9), (0.8, 0.8, 0.3), flat("fff2c0", glow=1))


def cielo(color, stars=0, y=24):
    box("cielo", (70, 0.1, 50), flat(color, glow=1), (0, y, 14), bevel=0.01)
    rng = random.Random(6)
    for _ in range(stars):
        ball("stella", (rng.uniform(-8, 8), y - 0.5, rng.uniform(7, 17)), rng.uniform(0.09, 0.17), flat("fffaf0", glow=1))


def lava(sky="ffb060", ground="6a4a70", hill="a04a5a", vulcano=True):
    """Fuori dall'ufficio: il lago di lava, gli scogli, il vulcano."""
    cielo(sky)
    if vulcano:
        lathe("vulcano", [(7.5, -1), (4.2, 3.5), (1.9, 7.4), (1.5, 7.4), (0, 6.6)], flat(hill), (2.6, 20, 0), seg=24)
        for i, x in enumerate((-0.9, 0.1, 1.0)):
            tube("colata", [(2.6 + x, 18.0, 7.3, 0.36), (2.6 + x * 1.5, 16.6, 5.0 + i * 0.5, 0.34), (2.6 + x * 2.1, 15.2, 3.4 + i, 0.18)], flat("ffd23a", glow=1), squash=0.5)
        for x, z, r in ((2.4, 9.0, 0.9), (3.4, 10.0, 1.1), (2.6, 11.4, 1.3)):
            ball("fumo", (x, 20, z), r, flat("8a5a78"))
    box("lava", (70, 40, 0.2), flat("ff7a2a", glow=1), (0, 22, -0.25), bevel=0.01)
    rng = random.Random(8)
    for _ in range(14):
        ball("onda", (rng.uniform(-8, 8), rng.uniform(4, 15), -0.12), (rng.uniform(0.5, 1.2), 0.2, 0.05), flat("ffe04a", glow=1))
    ball("scoglio", (0, 0.2, -1.35), (6.6, 4.4, 1.4), flat(ground))
    for x, y, s in ((-4.6, 4.2, 1.5), (4.8, 5.0, 1.2), (-6, 9, 2.4)):
        lathe("scoglio", [(0, 2.0), (0.3, 1.5), (0.9, 0), (0, 0)], flat(hill), (x, y, -0.2), seg=8).scale = (s,) * 3


def fiume(sky="2f7a86", water="3fae9a", dock=True, night=False):
    """La riva del fiume dei traghetti: le lanterne, il molo."""
    cielo(sky, 0)
    rng = random.Random(4)
    for i in range(9):
        h = rng.uniform(2.5, 6.5)
        lathe("roccia", [(0, h), (0.5, h * 0.7), (1.7, 0), (0, 0)], flat(("245a6e", "2c6a78")[i % 2]), ((i - 4) * 2.2, 17 + rng.uniform(-1, 1), 0), seg=9)
        lathe("stalattite", [(0, -h * 0.7), (0.4, -h * 0.45), (1.5, 0), (0, 0)], flat("1f4a60"), ((i - 4) * 2.2 + 0.8, 17, 14.5), seg=9)
    box("acqua", (70, 50, 0.2), flat(water), (0, 18, -0.3), bevel=0.01)
    for _ in range(22):
        ball("riflesso", (rng.uniform(-8, 8), rng.uniform(-3.5, 14), -0.18), (rng.uniform(0.4, 1.0), 0.09, 0.03), flat("a8f0d0", glow=1))
    if dock:
        for i in range(-7, 8):
            box("asse", (0.92, 5.0, 0.2), flat(("b8784a", "a86a40")[i % 2]), (i * 0.96, -0.6, 0.0), (0, 0, 0), bevel=0.03)
        for x in (-3.0, 3.0):
            tube("palo", [(x, 1.9, -0.5, 0.2), (x, 1.9, 1.7, 0.18)], flat("7a4a34"), per=2)


def direzione(paint="bordeaux", carpet=True, portrait=True):
    """L'ufficio del direttore: tende, colonne d'oro, il ritratto."""
    wall, floor, tile, base = PAINT[paint]
    room(wall, floor, None, base)
    gold = flat(GOLD, coat=0.7)
    for x in (-3.5, 3.5):
        lathe("colonna", [(0, 0), (0.85, 0), (0.85, 0.4), (0.55, 0.6), (0.5, 8.4), (0.85, 8.7), (0.85, 9.2), (0, 9.2)], gold, (x, 4.7, 0))
    if portrait:
        box("cornice", (3.0, 0.25, 3.6), gold, (0, 5.4, 6.2), bevel=0.1)
        box("tela", (2.5, 0.28, 3.1), flat("3f6a78"), (0, 5.36, 6.2), bevel=0.02)
        ball("busto", (0, 5.2, 4.95), (1.0, 0.1, 0.65), flat("3a2f5a"))
        ball("ritratto", (0, 5.15, 6.1), (0.66, 0.12, 0.66), flat("e2563a"))
        for s in (-1, 1):
            tube("corno", [(s * 0.42, 5.12, 6.6, 0.15), (s * 0.68, 5.12, 6.95, 0.1), (s * 0.55, 5.12, 7.35, 0.02)], flat(CREAM))
            ball("occhio", (s * 0.24, 5.04, 6.2), (0.15, 0.05, 0.17), flat(WHITE))
            ball("pupilla", (s * 0.24, 4.99, 6.18), 0.07, flat(INK))
        tube("sorriso", [(-0.28, 5.02, 5.78, 0.04), (0, 5.0, 5.68, 0.05), (0.28, 5.02, 5.78, 0.04)], flat(INK))
    if carpet:
        box("tappeto", (3.6, 14, 0.05), flat("d8344a"), (0, -1.5, 0.03), bevel=0.01)
        for x in (-1.65, 1.65):
            box("bordo", (0.16, 14, 0.06), flat(GOLD), (x, -1.5, 0.04), bevel=0.005)


def nuvole(sky="8fd8ff", gate=True):
    """La sede di sopra: nuvole, il cancello dorato."""
    cielo(sky)
    for x, z, s in ((-5, 13, 1.7), (5.5, 10.5, 1.9), (-6.5, 7.5, 1.4)):
        cloud((x, 23, z), s)
    rng = random.Random(3)
    for i in range(26):
        ball("nuvola", (rng.uniform(-7, 7), rng.uniform(2.2, 8), rng.uniform(-0.7, -0.2)), rng.uniform(0.9, 1.4), flat("ffffff"))
    for i in range(18):
        ball("nuvola", (rng.uniform(-5, 5), rng.uniform(-3.2, 2), -0.62), (rng.uniform(1.0, 1.5), 1.1, 0.65), flat("f4f6ff"))
    if gate:
        gold = flat(GOLD, coat=0.8)
        for s in (-1, 1):
            lathe("pilastro", [(0, 0), (0.6, 0), (0.6, 5.4), (0.8, 5.5), (0.8, 5.9), (0, 5.9)], flat(WHITE), (s * 3.3, 6, 0))
            ball("pomo", (s * 3.3, 6, 6.3), 0.5, gold)
            for i in range(5):
                x = s * (0.35 + i * 0.52)
                tube("sbarra", [(x, 6, 0, 0.09), (x, 6, 4.0 + 0.32 * (4 - i), 0.09)], gold, per=2, seg=8)
        for z in (0.9, 3.6):
            tube("sbarra", [(-3, 6, z, 0.09), (3, 6, z, 0.09)], gold, per=2, seg=8)


def reclami(paint="ocra", pipes=True, letters=True):
    """L'ufficio reclami: la posta pneumatica e una montagna di lettere."""
    wall, floor, tile, base = PAINT[paint]
    room(wall, floor, tile, base)
    if pipes:
        for x, c in ((-3.2, "4ab0a8"), (-1.9, "8fd0c8"), (2.9, "4ab0a8")):
            tube("tubo", [(x, 4.9, 2.4, 0.42), (x, 4.9, 14, 0.42)], flat(c, coat=0.7), per=2)
            for z in (2.5, 5.2, 8.0):
                lathe("anello", [(0.42, 0), (0.56, 0), (0.56, 0.3), (0.42, 0.3)], flat(GOLD, coat=0.7), (x, 4.9, z))
            lathe("bocca", [(0, 0), (0.62, 0), (0.45, 0.5), (0, 0.5)], flat(GOLD, coat=0.7), (x, 4.9, 1.95))
    if letters:
        rng = random.Random(7)
        for i in range(34):
            x = rng.uniform(-4.4, 4.4)
            envelope((x, rng.uniform(3.2, 4.4), 0.15 + rng.uniform(0, 1.5) * max(0.1, abs(x) / 4.4)), (rng.uniform(-60, -15), rng.uniform(-50, 50), rng.uniform(-30, 30)), rng.uniform(0.8, 1.1), rng.choice((WHITE, "ffe0a0", "ffc4c8", "bfe0f4")))


def ingresso(sky="4a3a90"):
    """L'ingresso del personale: il portone tra due bracieri."""
    cielo(sky, 14)
    ball("luna", (3.9, 23, 12.6), 1.5, flat("ffe88a", glow=1))
    box("piazzale", (60, 60, 0.2), flat("7a70b0"), (0, 0, -0.1), bevel=0.01)
    stone, dark = flat("9a8cc8"), flat("5f5298")
    box("facciata", (13, 1, 7.2), stone, (0, 6.5, 3.6), bevel=0.05)
    lathe("timpano", [(0, 0), (4.9, 0), (4.9, 1), (0, 1)], stone, (0, 7, 7.0), (90, 0, 0))
    lathe("arco", [(0, 0), (1.9, 0), (1.9, 0.3), (0, 0.3)], dark, (0, 6.1, 4.4), (90, 0, 0))
    box("arco", (3.8, 0.3, 4.4), dark, (0, 5.95, 2.2), bevel=0.02)
    lathe("luce", [(0, 0), (1.55, 0), (1.55, 0.34), (0, 0.34)], flat(LAVA, glow=1), (0, 6.1, 4.4), (90, 0, 0))
    box("luce", (3.1, 0.34, 4.4), flat(LAVA, glow=1), (0, 5.95, 2.2), bevel=0.02)
    for s in (-1, 1):
        lathe("braciere", [(0, 0), (0.5, 0), (0.15, 0.4), (0.15, 1.7), (0.7, 2.3), (0, 2.2)], flat("c99b3f", coat=0.6), (s * 3.1, 4.2, 0))
        flame((s * 3.1, 4.2, 2.2), (0, 0, 0), 1.1)
        box("finestra", (0.9, 0.2, 1.4), flat("ffd27a", glow=1), (s * 3.9, 5.95, 5.0), bevel=0.02)


# ---------------------------------------------------------------- le carte

def card_1():
    """Gnotopone il Timbratore: il primo timbro della giornata si sente fino al terzo girone."""
    ufficio("viola")
    yield
    with posed((-0.55, 0, 0)):
        clerk("diavolo", suit="4a90d9", right=(1.6, -1.1, 4.75, "presa"), left=(-1.35, -1.75, 1.75, "aperta"), mouth="urlo", legs=None, open_=0.75, tilt=14, look=(0.3, -1, -0.2), iris="3fae5c")
    desk((0, -1.5, 0), 5.0, 1.3)
    stamp((1.45, -1.5, 2.7), (0, -4, 0), 1.2)
    form((1.4, -1.75, 1.42), (-66, 0, 6), 1.05, seal="croce")
    strokes((1.4, -1.9, 1.85), (200, 215, -20, -35), 0.95, 1.35, "fff04a")
    pila((-1.75, -1.4, 1.32), 3, 0.75, seed=2)
    return view((0.1, 0, 2.75), 70)


def card_2():
    """Cictobrax del Modulo B12: è arrivato alla premessa. Della premessa."""
    archivio("verde", ladder=False)
    yield
    ghost("spettro", right=(0.95, -1.5, 2.45, "presa"), left=(-0.95, -1.5, 2.45, "presa"), mouth="boh", look=(0, -1, -0.75), open_=0.7, h=3.9, w=1.3, z=0.9)
    ribbon([(0, -1.75, 2.65), (0.02, -1.75, 1.8), (-0.02, -1.8, 1.1), (0, -1.85, 0.4)], 0.8, WHITE, marks=8)
    for x, y, w, a in ((0, -2.1, 1.7, 0), (-2.0, -0.9, 1.3, 20), (2.0, -1.0, 1.3, -24)):
        lathe("rotolo", [(0, -w / 2), (0.45, -w / 2), (0.45, w / 2), (0, w / 2)], flat(WHITE), (x, y, 0.45), (0, 90, a), seg=24)
        for q in (-1, 1):
            d = math.radians(a)
            ball("anima", (x + q * w / 2 * math.cos(d), y + q * w / 2 * math.sin(d), 0.45), (0.06, 0.2, 0.2), flat("8a86a8"))
    return view((0, 0, 2.7), 70)


def card_3():
    """Tagaffo del Numerino: servono il 5. Lui ha il 98."""
    attesa("menta", "05")
    yield
    soul((0, -0.6, 0.1), "pesca", 2.1, (0.1, -1, 0.75), 0.98, "oh", dot=0.28)
    numtag((-1.75, -1.5, 1.75), "98", (0, -10, 0), 1.15)
    drops(((1.4, -1.6, 3.9), (1.75, -1.6, 3.1)), 1.5)
    return view((0, 0, 2.7), 72)


def card_4():
    """Blazzitto il Raccomandato: primo giorno di lavoro. È già vicedirettore."""
    direzione("bordeaux", portrait=False)
    yield
    gold = flat(GOLD, coat=0.8)
    box("schienale", (2.9, 0.4, 4.6), gold, (0, 0.6, 2.6), bevel=0.2)
    box("velluto", (2.3, 0.5, 3.9), flat("8a4ad0"), (0, 0.52, 2.6), bevel=0.2)
    for x in (-1.25, 1.25):
        ball("pomo", (x, 0.6, 5.1), 0.34, gold)
        tube("bracciolo", [(x * 1.15, 0.5, 2.0, 0.2), (x * 1.15, -0.8, 2.0, 0.24)], gold, per=2)
    crown((0, 0.5, 5.0), size=0.85)
    clerk("diavolo", "zolfo", suit="f26a9c", tie="papillon", right=(1.5, -0.9, 2.35, "aperta"), left=(-1.45, -0.9, 2.45, "aperta"), legs="steso", mouth="riso", open_=0.45, tilt=-12, hs=0.95, tail=False)
    desk((0, -1.9, 0), 3.6, 0.55, "7a3f5a", 0.9)
    return view((0, 0, 2.95), 68)


def card_5():
    """Bronlalauro del Modulo B12: compilato no, ma vola benissimo."""
    ufficio("blu", cabs=((-3.4, 2),))
    yield
    clerk("diavolo", "rosa", suit="ffc933", tie="4a90d9", right=(1.75, -1.0, 3.75, "presa"), left=(-1.6, -0.8, 1.6, "aperta"), legs="corsa", mouth="riso", look=(0.6, -1, 0.4))
    for x, z, s, r in ((1.75, 4.25, 1.0, -18), (-1.55, 4.9, 0.8, 10), (-2.1, 3.6, 0.55, -8)):
        plane((x, -1.6, z), (-10, r - 14, 0), s * 0.95)
    wind(((-2.4, -1.9, 5.1), (0.3, 0.9, 4.75)), y=-1.5)
    return view((0, 0, 2.75), 70)


def card_6():
    """Frofopone del Turno Eterno: aggrappato alle cinque. Non passano."""
    room(*PAINT["ocra"])
    yield
    clock((0, 0.6, 3.6), 2.75, 9, 0, frame="8c3f5a")
    with posed((0.75, -0.75, 1.3), (0, -8, 0), 0.82):
        clerk("teschio", suit="3fa08c", right=(0.85, -0.6, 4.55, "presa"), left=(-1.0, -0.6, 4.4, "presa"), legs="salto", mouth="urlo", open_=0.98, pupil=0.3, look=(0, -1, -0.5))
    tube("lancetta", [(0, -0.9, 3.6, 0.17), (2.2, -1.0, 5.05, 0.13)], flat(INK), per=2)
    ball("perno", (0, -0.95, 3.6), 0.3, flat(RED, coat=0.6))
    drops(((-0.6, -1.7, 5.3), (2.3, -1.7, 3.3)), 1.4)
    return view((0, 0, 3.4), 66)


def card_7():
    """Morzilla dell'Ufficio Reclami: la ringrazia per averci urlato."""
    reclami("ocra")
    yield
    c = clerk("diavolo", "diavolo", suit="fffaf0", tie="3fae8c", shirt=None, right=(1.7, -1.2, 3.1, "presa"), left=(-1.5, -1.7, 1.75, "aperta"), legs=None, mouth="riso", open_=0.5, look=(0.3, -1, 0), horns=True)
    cuffie(c.top(0, 0.05), 1.05, wide=1.15, drop=0.95)
    desk((0, -1.5, 0), 5.0, 1.3, "8a5ab0")
    phone((-0.2, -1.6, 1.3), down=False)
    handset((1.75, -1.55, 3.25), (0, 0, 180), 1.35, RED)
    strokes((1.35, -1.75, 4.0), (95, 125), 0.35, 0.85, "ffffff")
    waves((1.45, -1.75, 2.75), 215, 2, 0.1, 0.32, 0.6, "ffffff", 0.09)
    return view((0, 0, 2.75), 70)


def card_8():
    """Ritognac in Pausa Caffè: ne beve otto al giorno. Se ne accorge il pavimento."""
    pausa("rosa")
    yield
    ball("pozza", (0, -0.9, 0.02), (1.9, 1.3, 0.05), flat("6a3a24", coat=0.8))
    clerk("teschio", suit="4fae8c", right=(1.5, -1.45, 2.5, "presa"), left=(-1.6, -0.9, 1.9, "aperta"), mouth="oh", look=(0.2, -1, -0.8), pupil=0.32)
    mug((1.35, -1.85, 2.3), (0, -52, 0), 0.95, "ffd23a")
    for x, z in ((-0.55, 1.7), (0.05, 1.35), (0.55, 1.75)):
        tube("zampillo", [(x, -0.65, z, 0.07), (x * 1.7, -1.25, z - 0.1, 0.09), (x * 2.0, -1.45, 0.05, 0.11)], flat("6a3a24", coat=0.8))
    return view((0, 0, 2.6), 72)


def card_9():
    """Bubidorso Mai in Ferie: la maschera ce l'ha. Manca il mare."""
    ufficio("ocra", windows=(-2.3,), cabs=((-3.4, 2), (3.5, 3)))
    beach((2.0, 5.3, 5.6), 0.95, (0, 4, 0))
    yield
    c = clerk("diavolo", "turchese", suit=None, tie=None, right=(1.7, -1.5, 1.7, "presa"), left=(-1.7, -1.0, 3.2, "aperta"), legs=None, mouth="muso", open_=0.55, iris="e2763a")
    tube("maschera", [(-0.95, -1.05, c.ez, 0.13), (-0.5, -1.28, c.ez + 0.48, 0.13), (0.5, -1.28, c.ez + 0.48, 0.13), (0.95, -1.05, c.ez, 0.13), (0.5, -1.28, c.ez - 0.42, 0.13), (-0.5, -1.28, c.ez - 0.42, 0.13), (-0.95, -1.05, c.ez, 0.13)], flat("ffd23a", coat=0.5))
    tube("boccaglio", [(0.95, -1.05, c.ez - 0.6, 0.13), (1.3, -0.6, c.ez, 0.13), (1.3, -0.4, c.ez + 1.6, 0.14)], flat(RED, coat=0.5))
    tube("salvagente", [(math.cos(i * math.tau / 12) * 1.25, math.sin(i * math.tau / 12) * 1.05 - 0.05, 1.75, 0.34) for i in range(13)], flat("ff7ab0", coat=0.7), per=4)
    desk((0, -1.9, 0), 5.0, 1.15, "3f7a9a")
    pila((-1.7, -1.8, 1.15), 4, 0.8, seed=3)
    typewriter((1.4, -1.9, 1.15), size=0.75)
    return view((0, 0, 2.85), 70)


def card_10():
    """Trunemino dello Sportello Chiuso: chiudeva alle dodici. Sono le undici e tre."""
    sportelli("blu", ("chiuso", "buio", "chiuso"), None, xs=(-4.2, 4.2, 9))
    yield
    box("muro", (12, 0.5, 1.9), flat("ffc24a", coat=0.2), (0, -0.4, 0.95), bevel=0.05)
    for x in (-2.35, 2.35):
        box("stipite", (0.5, 0.7, 6), flat("ffe0a0", coat=0.3), (x, -0.4, 3.9), bevel=0.08)
    box("cassonetto", (5.4, 0.9, 0.9), flat("ffe0a0", coat=0.3), (0, -0.45, 6.6), bevel=0.08)
    with posed((0, 0.4, 0.15)):
        clerk("teschio", suit="8a4ad0", right=(1.45, -1.55, 4.55, "presa"), left=(-1.45, -1.55, 4.55, "presa"), legs=None, mouth="riso", open_=0.55, tilt=-12, hs=1.05)
    shutter((0, -0.95, 4.85), 4.2, 1.5, "b8c4dc")
    box("banco", (5.0, 1.3, 0.25), flat(WOOD, coat=0.4), (0, -0.9, 1.9), bevel=0.06)
    clock((1.55, -1.5, 2.55), 0.5, 11, 3)
    return view((0, 0, 3.7), 66)


def card_11():
    """Mornepone il Raccomandato: le scale le fanno gli altri."""
    corridoio("blu")
    yield
    for x in (-1.55, 1.55):
        soul((x, -1.0, 0), ("menta", "rosa")[x > 0], 1.05, (0, -1, 0.7), 0.7, "muso")
        drops(((x * 1.35, -1.8, 2.0),), 1.3)
    for y in (-0.7, 0.3):
        tube("stanga", [(-2.6, y - 0.4, 1.95, 0.12), (2.6, y - 0.4, 1.95, 0.12)], flat(GOLD, coat=0.7), per=2)
    block("cuscino", (0, -0.4, 2.15), (1.2, 0.9, 0.24), flat("d8344a", coat=0.4), n=3.5)
    with posed((0, -0.2, 1.65), (0, 0, 0), 0.85):
        clerk("teschio", suit=WHITE, shirt="ffb0c8", tie="papillon", right=(1.7, -0.9, 3.4, "aperta"), left=(-1.45, -1.0, 2.2, "aperta"), legs="seduto", mouth="riso", open_=0.42, tilt=-10)
    tophat((0.1, -0.3, 5.35), 0.75, (0, 8, 0))
    return view((0, 0, 3.0), 66)


def card_12():
    """Spembagnac dello Sportello Chiuso: torna subito. Dal 1893."""
    room(*PAINT["verde"])
    box("facciata", (14, 0.4, 2.2), flat("2c5c60"), (0, 1.4, 1.1), bevel=0.04)
    window((0, 1.6, 2.2), 3.6, 3.7, state="aperto")
    display((0, 1.3, 7.1), "0000", 0.95)
    yield
    clock((0.0, 0.35, 3.6), 1.15, 12, 0)
    cobweb((-1.75, 0.8, 5.9), 1.3)
    cobweb((1.75, 0.8, 5.9), 1.1, (0, 0, 180))
    with posed((-1.5, -1.2, 0), (0, 0, 24), 0.8):
        clerk("mummia", suit=None, tie=None, right=(1.6, -0.8, 3.9, "punta"), left=(-1.3, -0.9, 1.6, "aperta"), mouth="muso", look=(0.7, -1, 0.4), open_=0.6)
    soul((1.7, -1.3, 0), "lilla", 1.15, (-0.3, -1, 0.8), 0.8, "muso")
    return view((0, 0, 3.0), 66)


def card_13():
    """Cicbilauro del Modulo B12: è qui sotto da qualche parte. Pure il modulo."""
    archivio("bordeaux", ladder=False)
    yield
    rng = random.Random(5)
    with posed((0.1, 0, 0.35), (0, 6, 0)):
        clerk("teschio", suit="4a90d9", right=(1.75, -0.8, 4.3, "aperta"), left=(-1.8, -1.0, 3.0, "aperta"), legs=None, mouth="urlo", open_=0.98, pupil=0.3)
    for i in range(70):
        a, d = rng.uniform(0, math.tau), rng.uniform(0.2, 1) ** 0.6 * 3.2
        z = max(0.1, 2.25 - d * 0.68)
        form((math.cos(a) * d, -0.9 + math.sin(a) * d * 0.55, z), (rng.uniform(-75, -20), rng.uniform(-60, 60), rng.uniform(-50, 50)), 0.95, rng.choice(("7fb0e0", "ff8a7a", "ffd23a")), rng.choice((WHITE, WHITE, "fff0c0", "d8ecff")), lines=2)
    for x, z, a in ((-1.9, 5.0, 20), (1.0, 5.6, -16)):
        form((x, -1.2, z), (-15, a, 0), 0.8)
    return view((0, 0, 2.7), 68)


def card_14():
    """Blabignac in Pausa Caffè: il biscotto, dentro, due secondi. Tre e non c'è più."""
    lava("ffc070")
    yield
    clerk("diavolo", "viola", suit="ffd23a", tie="e2382e", right=(1.6, -1.3, 2.7, "presa"), left=(-1.6, -1.0, 2.0, "aperta"), mouth="oh", look=(0.6, -1, -0.5), open_=0.95, pupil=0.3)
    mug((1.45, -2.2, 0.0), size=1.6, color=WHITE, coffee="ff6a1e")
    lathe("biscotto", [(0, -0.09), (0.52, -0.09), (0.52, 0.09), (0, 0.09)], flat("e0a050", coat=0.2), (1.6, -1.9, 2.25), (80, 0, 0), seg=26)
    for x, z in ((-0.2, 0.15), (0.2, 0.05), (0.0, -0.25)):
        ball("goccia", (1.6 + x, -2.05, 2.3 + z), 0.09, flat("5a3020"))
    flame((1.45, -2.0, 1.5), size=0.38)
    flame((2.05, -2.0, 1.5), size=0.3)
    return view((0.1, 0, 2.5), 72)


def card_15():
    """Plogalauro del Modulo B12: la nota in piccolo ha una nota in piccolo."""
    ufficio("bordeaux", cabs=((3.5, 3),))
    yield
    clerk("vampiro", "lilla", suit="3f8f8a", right=(1.35, -1.6, 2.9, "presa"), left=(-1.65, -1.2, 2.2, "presa"), mouth="boh", eyes="storti", look=(-0.4, -1, -0.35), open_=0.75, legs="piedi")
    form((-1.75, -1.6, 2.4), (0, -8, 0), 1.55, lines=5)
    lathe("lente", [(0.62, -0.08), (0.8, -0.08), (0.8, 0.08), (0.62, 0.08), (0.62, -0.08)], flat(GOLD, coat=0.8), (0.42, -1.75, 3.42), (90, 0, 0))
    tube("manico", [(1.0, -1.75, 2.98, 0.11), (1.65, -1.7, 2.45, 0.13)], flat("7a3f28"), per=2)
    return view((0, 0, 2.6), 72)


def card_16():
    """Gnozzilauro dello Sportello Chiuso: per lui chiuso è un parere."""
    room(*PAINT["bordeaux"])
    box("facciata", (14, 0.4, 1.9), flat("64203c"), (0, 1.2, 0.95), bevel=0.04)
    window((0, 1.3, 1.9), 4.0, 4.4, "ffd27a")
    display((0, 1.0, 7.3), "---", 0.95)
    yield
    with posed((0.0, 0.1, 1.0), (0, 0, -16)):
        ghost("menta", h=3.6, w=1.25, z=0.3, tail=True, right=(1.7, -1.4, 3.3, "aperta"), left=(-1.6, -1.4, 1.9, "aperta"), mouth="riso", look=(0.2, -1, 0), open_=0.8)
    strokes((0, -0.7, 3.4), (15, 60, 120, 165, 200, -20), 1.85, 2.25, "ffffff")
    return view((0, 0, 3.2), 68)


def card_17():
    """Bronccozilla in Pausa Caffè: dieci minuti di ammollo, da contratto."""
    pausa("menta", mach=(2.8, 4.2), color="4a7ad0", neon=False)
    yield
    with posed((-0.1, 0, 1.75)):
        ghost("spettro", h=3.2, w=1.15, z=0.3, right=(1.75, -1.15, 2.05, "aperta"), left=(-1.75, -1.15, 2.05, "aperta"), mouth="riso", open_="dorme")
    mug((0, -0.2, 0), size=3.05, color="ff8a4a", coffee="6a3a24")
    ball("schiuma", (0.0, -1.1, 2.62), (1.05, 0.28, 0.14), flat("e8c8a0"))
    steam((-1.5, -0.8, 3.7), 1.3, 1)
    steam((1.6, -0.8, 3.9), 1.3, 1)
    nightcap((-0.1, 0, 5.3), 0.75, "e2563a")
    return view((0.35, 0, 3.0), 64)


def card_18():
    """Spetorello del Turno Eterno: le chiavi le ha tutte. Le porte pure."""
    corridoio("notte", "ffb45a", "5a4aa0")
    yield
    clerk("mummia", "osso", suit="3f6ad0", tie=None, right=(1.7, -1.3, 3.2, "presa"), left=(-1.6, -1.0, 2.0, "presa"), mouth="oh", open_=0.95, pupil=0.3, look=(0.4, -1, 0))
    lathe("berretto", [(0, 0), (1.0, 0), (1.05, 0.35), (1.3, 0.55), (0.9, 0.8), (0, 0.85)], flat("2f4a9a", coat=0.3), (0, -0.1, 4.05), (6, 5, 0))
    ball("visiera", (0, -1.0, 4.12), (0.75, 0.45, 0.08), flat(INK, coat=0.6), (12, 0, 0))
    t = empty((1.75, -1.6, 2.1))
    for z, r in ((0, 0.45), (0.85, 0.45)):
        lathe("lanterna", [(0, 0), (r, 0), (r, 0.14), (0, 0.14)], flat(GOLD, coat=0.7), (0, 0, z), parent=t)
    lathe("luce", [(0, 0.1), (0.36, 0.1), (0.36, 0.86), (0, 0.86)], flat("fff2a0", glow=1), parent=t)
    tube("ansa", [(-0.4, 0, 0.95, 0.05), (0, 0, 1.4, 0.05), (0.4, 0, 0.95, 0.05)], flat(GOLD)).parent = t
    tube("anello", [(-1.65 + math.cos(i * math.tau / 12) * 0.42, -1.45, 1.65 + math.sin(i * math.tau / 12) * 0.42, 0.07) for i in range(13)], flat(GOLD, coat=0.8))
    for i, a in enumerate((-35, -5, 28)):
        with posed((-1.65 + math.sin(math.radians(a)) * 0.4, -1.55, 1.3), (0, -a, 0)):
            tube("chiave", [(0, 0, 0, 0.08), (0, 0, -0.75, 0.08)], flat(("ffd23a", STEEL, "ff8a4a")[i], coat=0.7), per=2)
            box("mappa", (0.3, 0.1, 0.24), flat(("ffd23a", STEEL, "ff8a4a")[i], coat=0.7), (0.14, 0, -0.65), bevel=0.02)
    return view((0, 0, 2.7), 71)


def card_19():
    """Speccolauro del Numerino: quando è arrivato, la pianta era un seme."""
    attesa("verde", "012", seats=False, disp=None)
    yield
    chairs = flat("ff8a4a", coat=0.4)
    block("sedile", (0, 0, 0.85), (1.15, 0.9, 0.17), chairs, n=4)
    block("schienale", (0, 0.85, 2.1), (1.15, 0.17, 1.0), chairs, n=4)
    clerk("teschio", suit="b06ad0", right=(1.45, -1.3, 1.9, "presa"), left=(-1.35, -1.2, 1.6, "aperta"), legs="seduto", mouth="boh", open_=0.4, lean=0.12)
    numtag((1.55, -1.65, 2.35), "13", (0, 8, 0), 0.85)
    cobweb((-1.0, -0.6, 4.3), 1.0, (0, -90, 0))
    cobweb((1.05, -0.7, 3.6), 1.1)
    rows = []
    for i in range(12):
        a = i * 2.4
        rows.append(((-1.7, -0.5, 0.9 + i * 0.33), V((math.cos(a), math.sin(a) * 0.5 - 0.2, 0.5)), V((0, 0, 1)), 0.95, 0.27, lambda q: k.mix(rgb("2f8a48"), rgb("8fe05a"), q)))
    k.feathers("foglie", rows, k.skin("foglie"))
    tube("fusto", [(-1.7, -0.4, 0.4, 0.1), (-1.85, -0.4, 2.4, 0.09), (-1.65, -0.4, 4.9, 0.06)], flat("7a5a34"))
    lathe("vaso", [(0, 0), (0.45, 0), (0.62, 0.9), (0, 0.9)], flat("d9683c", coat=0.3), (-1.7, -0.5, 0))
    return view((-0.1, 0, 2.7), 70)


def card_20():
    """Patmbazilla dell'Ufficio Reclami: tre punti da fuori area."""
    reclami("blu", pipes=False)
    box("tabellone", (2.3, 0.2, 1.7), flat(WHITE, coat=0.3), (1.7, 4.0, 5.7), bevel=0.06)
    box("riquadro", (0.9, 0.24, 0.7), flat(RED), (1.7, 3.96, 5.55), bevel=0.02)
    box("riquadro", (0.65, 0.26, 0.46), flat(WHITE), (1.7, 3.94, 5.55), bevel=0.02)
    yield
    lathe("cestino", [(0.55, 0), (0.72, 0), (0.72, 0.14), (0.55, 0.14), (0.55, 0)], flat("ff7a2e", coat=0.5), (1.55, 2.6, 4.75))
    lathe("cestino", [(0.68, 0), (0.45, -1.0), (0.4, -1.0), (0.62, 0)], flat(STEEL, coat=0.6), (1.55, 2.6, 4.75))
    with posed((-0.7, 0, 0), (0, 4, 0)):
        clerk("diavolo", "arancio", suit="2f9a5c", tie="ffd23a", right=(1.6, -0.9, 3.9, "aperta"), left=(-1.45, -0.9, 3.7, "aperta"), legs="salto", mouth="riso", look=(0.6, -1, 0.7), L=1.0)
    lathe("palla", [(0, -0.4), (0.3, -0.3), (0.42, 0), (0.3, 0.3), (0, 0.4)], flat(WHITE), (0.95, -0.6, 5.75), seg=7)
    strokes((0.95, -0.6, 5.6), (225, 245, 265), 0.55, 0.95, "ffffff")
    for x in (-1.6, 1.3):
        lathe("palla", [(0, -0.3), (0.24, -0.2), (0.32, 0), (0.24, 0.2), (0, 0.3)], flat("ffe0a0"), (x * 1.4, -0.9, 0.3), seg=7)
    return view((0, 0, 3.05), 68)


def card_21():
    """Gnorupone del Numerino: ne voleva uno solo."""
    attesa("rosa", "001", disp=None)
    yield
    clerk("diavolo", "lime", suit=None, tie=None, right=(1.55, -1.4, 3.3, "aperta"), left=(-1.6, -1.2, 2.2, "aperta"), mouth="oh", open_=0.98, pupil=0.28, look=(0.4, -1, -0.2), tail=False)
    dispenser((1.75, 0.3, 0), 1.15, 1.6, None)
    pts = [(1.95, -0.6, 1.9), (1.3, -1.35, 1.2)]
    for i in range(22):
        a = -0.6 - i * 0.62
        pts.append((math.cos(a) * 1.25, math.sin(a) * 1.1 - 0.05, 0.5 + i * 0.085))
    ribbon(pts + [(-1.5, -1.5, 2.8), (-1.9, -1.4, 4.0), (-1.2, -1.3, 4.9)], 0.3, "ffd23a", marks=0)
    for i in range(9):
        a = -0.2 - i * 0.62 * 2.35
        if math.sin(a) < -0.4:
            digits((math.cos(a) * 1.3, math.sin(a) * 1.15 - 0.25, 0.55 + i * 0.2), str(i + 1), 0.42, INK, 0)
    return view((0.1, 0, 2.6), 72)


def card_22():
    """Spebipone dell'Ufficio Reclami: il fazzoletto lo offre la casa."""
    reclami("rosa", letters=False)
    box("acqua", (16, 12, 0.5), flat("5ac8f0", coat=0.6), (0, 1.5, 0.2), bevel=0.05)
    yield
    ball("spruzzo", (-0.9, -0.6, 0.45), (1.3, 0.9, 0.1), flat("d8f6ff"))
    with posed((-0.9, 0, 0.3), (0, 0, 12), 0.95):
        ghost("spettro", h=3.9, w=1.25, z=0.1, right=(1.65, -1.4, 2.1, "presa"), left=(-1.4, -1.1, 1.8, "aperta"), tie="8a4ad0", mouth="muso", look=(0.7, -1, -0.5), open_=0.7)
    form((0.95, -1.75, 2.35), (0, 14, 0), 0.75, paper="fffaf0", top="fffaf0", lines=0, w=1.2, h=1.0)
    soul((1.65, -0.9, 0.35), "cielo", 1.35, (-0.5, -1, 0.5), 0.5, "oh", glory=True)
    for x in (1.2, 2.05):
        tube("lacrime", [(x, -1.55, 1.75, 0.09), (x + (x - 1.65) * 1.3, -1.8, 2.0, 0.1), (x + (x - 1.65) * 2.0, -1.8, 0.6, 0.12)], flat("a8f0ff", coat=0.8))
    ball("paperella", (-2.2, -1.6, 0.6), (0.42, 0.34, 0.28), flat("ffd23a", coat=0.5))
    ball("paperella", (-2.0, -1.65, 0.98), 0.24, flat("ffd23a", coat=0.5))
    ball("becco", (-1.76, -1.75, 0.95), (0.15, 0.1, 0.06), flat("ff7a2e"))
    ball("occhio", (-1.98, -1.88, 1.05), 0.05, flat(INK))
    return view((0, 0, 2.6), 68)


def card_23():
    """Blatozilla il Raccomandato: c'è la fila. Per gli altri."""
    corridoio("bordeaux", "ffe0a0", "3f5ac0")
    for i, c in enumerate(("cielo", "pesca", "menta", "rosa")):
        soul((1.75 + i * 0.1, 0.6 + i * 1.7, 0), c, 1.25, (-0.7, -1, 0.3), 0.5, "muso")
    yield
    gold = flat(GOLD, coat=0.8)
    for y in (-1.6, 1.2):
        lathe("colonnina", [(0, 0), (0.34, 0), (0.34, 0.12), (0.09, 0.2), (0.09, 1.7), (0, 1.7)], gold, (0.95, y, 0))
        ball("pomo", (0.95, y, 1.8), 0.19, gold)
    tube("cordone", [(0.95, -1.6, 1.6, 0.1), (0.95, -0.2, 1.05, 0.12), (0.95, 1.2, 1.6, 0.1)], flat("e2382e"))
    with posed((-0.75, -0.3, 0), (0, -7, 10)):
        c = ghost("ottone", h=3.8, w=1.2, right=(1.45, -1.2, 4.1, "presa"), left=(-1.5, -1.0, 1.9, "aperta"), mouth="riso", open_=0.45, tilt=-14, look=(0.4, -1, 0.1), tie="8a4ad0")
        shades((0, -1.15, c.ez + 0.1), 0.95)
    numtag((0.8, -1.7, 4.65), "1", (0, 12, 0), 0.95, "fff04a")
    return view((0.1, 0, 2.75), 69)


def card_24():
    """Spegamino Mai in Ferie: sessanta watt, protezione cinquanta."""
    ufficio("viola", windows=(2.4,), cabs=((-3.4, 3),))
    yield
    wood = flat("ffd98a", coat=0.3)
    with posed((0, 0.2, 0.1), (0, 0, 0)):
        box("sdraio", (2.1, 0.12, 3.0), flat("4ac0d8"), (0, 0.55, 2.0), (-28, 0, 0), bevel=0.03)
        for q in (-0.7, 0, 0.7):
            box("riga", (0.32, 0.14, 3.02), flat(WHITE), (q, 0.52, 2.0), (-28, 0, 0), bevel=0.02)
        for x in (-1.15, 1.15):
            tube("legno", [(x, -1.3, 0.6, 0.1), (x, 1.5, 3.5, 0.1)], wood, per=2)
            tube("legno", [(x, 1.0, 0.0, 0.1), (x, -0.7, 1.6, 0.1)], wood, per=2)
    c = clerk("teschio", suit="ff8a4a", shirt=None, tie=None, right=(1.7, -1.2, 2.3, "presa"), left=(-1.6, -1.0, 1.7, "aperta"), legs="seduto", mouth="riso", L=0.85)
    shades((0, -1.32, c.ez), 1.12)
    mug((1.75, -1.6, 2.25), size=0.7, color="ff5a8a", coffee="ffd23a")
    umbrella((1.95, -1.6, 3.25), (0, 14, 0), "ffd23a", 0.32)
    tube("stelo", [(-2.2, 0.4, 0, 0.1), (-2.3, 0.4, 4.4, 0.1), (-1.4, -0.3, 5.9, 0.1)], flat(GOLD, coat=0.7))
    with posed((-1.3, -0.4, 5.6), (0, -28, 0)):
        lathe("paralume", [(0.95, -0.2), (0.35, 0.55), (0, 0.6), (0, 0.45), (0.85, -0.2)], flat("3fae78", coat=0.5))
        ball("luce", (0, 0, -0.15), (0.65, 0.65, 0.3), flat("fff2a0", glow=1))
    strokes((-1.1, -0.9, 5.3), (-20, -50, -80), 0.85, 1.35, "fff2a0")
    return view((0, 0, 3.0), 68)


def card_25():
    """Plobitto il Timbratore: ha provato il timbro nuovo. Funziona."""
    sportelli("rosa", ("aperto", "chiuso", "aperto"), "08")
    yield
    with posed((-0.4, 0, 0)):
        clerk("teschio", "osso", suit="3f8f5c", tie="ffd23a", right=(1.65, -1.2, 2.9, "presa"), left=(-1.45, -1.0, 1.7, "aperta"), mouth="boh", mark="croce", look=(0, -1, 0.75), open_=0.95, pupil=0.32)
    stamp((1.35, -1.6, 1.75), (0, 14, 0), 0.95)
    strokes((-0.1, -1.6, 4.6), (60, 100, 20, 140), 0.55, 0.95, "fff04a")
    return view((0, 0, 2.6), 76)


def card_26():
    """Zumnetto del Modulo B12: sezione C, piega lungo la linea."""
    ufficio("verde", windows=(-2.3, 2.3), cabs=((3.5, 2),))
    yield
    with posed((-1.0, 0.3, 0), (0, 0, 14), 0.92):
        clerk("vampiro", "menta", suit="8c2f5f", tie="papillon", right=(1.6, -1.5, 2.2, "aperta"), left=(-1.55, -1.2, 2.6, "aperta"), mouth="riso", look=(0.7, -1, 0.1))
    paper, dark = flat(WHITE), flat("b8c8f0")
    # un cigno piegato più grande di lui
    t = empty((1.0, -1.3, 0.15), (0, 0, 12), 1.0)
    for pts, m in ((((-1.0, 0, 0.0, 0.05), (0, 0, 0.55, 0.75), (1.2, 0, 1.35, 0.03)), paper), (((0.0, -0.4, 0.5, 0.3), (0.5, -0.45, 1.4, 0.42), (1.35, -0.3, 2.3, 0.02)), dark)):
        tube("corpo", pts, m, per=3, seg=5, squash=0.7).parent = t
    for a, b, r, q in (((-0.7, 0, 0.6), (-0.95, 0, 2.6), 0.34, 0.2), ((-0.95, 0, 2.6), (-0.15, 0, 3.2), 0.2, 0.16), ((-0.2, 0, 3.2), (-1.0, -0.1, 2.75), 0.24, 0.02)):
        tube("collo", [(*a, r), (*b, q)], paper, per=2, seg=4).parent = t
    ball("occhio", (-0.35, -0.24, 3.15), 0.09, flat(INK)).parent = t
    box("intestazione", (0.8, 0.05, 0.16), flat("7fb0e0"), (0.1, -0.62, 0.75), (0, -30, 0), parent=t)
    for i in range(2):
        box("riga", (0.7, 0.05, 0.08), flat("8a86a8"), (0.2 + i * 0.1, -0.62, 0.5 - i * 0.2), (0, -30, 0), parent=t)
    return view((0, 0, 2.6), 70)


def card_27():
    """Bronmbanocchio lo Stacanovista: seicento battute al minuto. Fuma la macchina."""
    ufficio("arancio", cabs=((-3.4, 4), (3.5, 3)))
    yield
    clerk("teschio", suit="4a5ad0", tie="ffd23a", right=(1.05, -1.7, 2.35, "aperta"), left=(-1.05, -1.7, 2.1, "aperta"), more=((1.7, -1.5, 3.1, "aperta"), (-1.7, -1.5, 3.0, "aperta")), legs=None, mouth="denti", open_=0.98, pupil=0.24, tilt=10, L=1.0)
    desk((0, -1.7, 0), 4.8, 1.2, "6a4a90")
    typewriter((0, -1.95, 1.2), size=1.1, color="e2563a", sheet=False)
    for x, z in ((-0.9, 2.2), (0.95, 2.35)):
        puff((x * 2.1, -2.2, z - 0.4), 0.45, "f2f0fa", seed=int(z * 9))
    for x, z, a in ((-1.8, 4.9, 25), (1.9, 4.6, -20), (0.3, 5.6, 8), (-2.0, 3.9, -12)):
        form((x, -0.9, z), (-10, a, 0), 0.72)
    strokes((0, -2.4, 1.6), (150, 170, 10, 30), 1.35, 1.75, "fff04a")
    return view((0, 0, 2.95), 70)


def card_28():
    """Gnonetto lo Stacanovista: chiude i conti. I conti chiudono lui."""
    ufficio("menta", windows=(2.3,), cabs=((-3.4, 3),))
    yield
    clerk("mummia", suit=None, tie=None, right=(1.65, -1.4, 1.9, "punta"), left=(-1.6, -1.0, 3.4, "aperta"), mouth="muso", eyes="storti", open_=0.6, legs="piedi")
    t = empty((1.2, -1.9, 0), (0, 0, -8), 1.0)
    box("calcolatrice", (1.7, 1.3, 0.75), flat("ff7a4a", coat=0.4), (0, 0, 0.38), parent=t, bevel=0.1)
    for i in range(3):
        for j in range(2):
            ball("tasto", (-0.45 + i * 0.45, -0.68, 0.5 - j * 0.26), (0.15, 0.08, 0.1), flat(WHITE)).parent = t
    pts = [(1.6, -1.6, 0.8), (1.5, -1.7, 1.35)]
    for i in range(18):
        a = -0.8 - i * 0.7
        pts.append((math.cos(a) * 1.2, math.sin(a) * 1.05 - 0.05, 1.0 + i * 0.09))
    ribbon(pts + [(-1.6, -1.2, 2.4), (-2.2, -1.2, 1.4), (-2.0, -1.4, 0.3)], 0.27, "ffffff", marks=30, mark="ff5a5a")
    return view((0, 0, 2.55), 73)


def card_29():
    """Truzzignac dello Sportello Chiuso: chiuso, sprangato e pure offeso."""
    sportelli("ocra", ("buio", "chiuso", "buio"), None, xs=(-4, 4, 8))
    yield
    box("facciata", (12, 0.4, 1.8), flat("a85a34"), (0, 0.6, 0.9), bevel=0.04)
    window((0, 0.8, 1.8), 4.2, 4.0, "ffe0a0", "aperto")
    with posed((0, 0.5, 0.95)):
        clerk("diavolo", "bordeaux", suit="4a90d9", right=(1.75, -1.7, 4.0, "presa"), left=(-1.7, -1.5, 2.3, "presa"), legs=None, mouth="denti", open_=0.4, tilt=24, tail=False)
    plank = flat("d89a5a", coat=0.2)
    for z, a in ((2.05, 8), (2.75, -7)):
        box("asse", (5.2, 0.2, 0.55), plank, (0, -0.85, z), (0, a, 0), bevel=0.04)
        for x in (-2.2, 2.2):
            ball("chiodo", (x, -1.0, z - x * math.tan(math.radians(a))), 0.1, flat(STEEL, coat=0.8))
    tube("manico", [(1.75, -1.35, 4.2, 0.1), (1.85, -1.35, 5.75, 0.1)], flat(WOOD), per=2)
    box("martello", (1.15, 0.42, 0.42), flat("8a93b0", coat=0.7), (1.85, -1.35, 5.8), (0, 5, 0), bevel=0.08)
    return view((0, 0, 3.4), 68)


def card_30():
    """Blagadorso del Numerino: estrazione delle dieci e quaranta."""
    attesa("blu", "77", disp=None)
    yield
    with posed((-0.75, 0.2, 0), (0, 0, 8)):
        clerk("diavolo", "rosa", suit="fff04a", tie="papillon", right=(1.7, -1.3, 2.6, "presa"), left=(-1.5, -1.0, 4.1, "presa"), mouth="riso", look=(-0.3, -1, 0.2))
    numtag((-1.85, -1.4, 4.7), "7", (0, -12, 0), 0.95, WHITE)
    gold = flat(GOLD, coat=0.8)
    for x in (0.45, 2.65):
        tube("gamba", [(x, -1.2, 0, 0.1), (1.55, -1.2, 2.0, 0.1)], gold, per=2)
    for a in range(0, 180, 30):
        q = math.radians(a)
        tube("gabbia", [(1.55 + math.cos(i * math.tau / 20) * 1.05 * math.cos(q), -1.2 + math.cos(i * math.tau / 20) * 1.05 * math.sin(q), 2.0 + math.sin(i * math.tau / 20) * 1.05, 0.05) for i in range(21)], gold, per=2, seg=6)
    rng = random.Random(3)
    for i in range(11):
        ball("pallina", (1.55 + rng.uniform(-0.6, 0.6), -1.3 + rng.uniform(-0.3, 0.3), 1.35 + rng.uniform(0, 0.75)), 0.24, flat(rng.choice(["ff5a4a", "4ad0a0", "ffd23a", WHITE, "4a90ff"]), coat=0.6))
    return view((0.1, 0, 2.7), 70)


def card_31():
    """Rirubrax dello Sportello Chiuso: è in pausa pranzo. Dalla colazione."""
    sportelli("menta", ("buio", "aperto", "buio"), None, xs=(-4.6, 9, 14))
    yield
    box("facciata", (12, 0.4, 1.6), flat("3f8a80"), (0, 0.6, 0.8), bevel=0.04)
    window((0, 0.8, 1.6), 4.2, 4.2, "ffd27a", "aperto", "ffb0c0")
    with posed((0, 0.4, 0.8)):
        clerk("diavolo", "zolfo", suit="8a4ad0", tie=None, right=(1.35, -1.75, 2.6, "presa"), left=(-1.35, -1.75, 2.6, "presa"), legs=None, mouth="urlo", open_=0.6, look=(0, -1, -0.2), tail=False)
    for z, c, h in ((2.45, "e8b068", 0.24), (2.68, "4fae5c", 0.12), (2.84, RED, 0.16), (3.0, "ffe45a", 0.1), (3.14, "e8b068", 0.26)):
        block("panino", (0, -1.75, z + 0.35), (1.25, 0.42, h * 0.62), flat(c, coat=0.3), n=3)
    soul((-1.75, -1.6, -0.1), "cielo", 0.95, (0.5, -1, 0.9), 0.9, "muso")
    soul((1.8, -1.6, -0.1), "lilla", 0.95, (-0.5, -1, 0.9), 0.9, "muso")
    return view((0, 0, 2.95), 68)


def card_32():
    """Plonezilla lo Stacanovista: dorme sul lavoro. Letteralmente sul lavoro."""
    archivio("bordeaux", ladder=False)
    yield
    for i, (x, r) in enumerate(((-1.05, 6), (0.75, -5))):
        pila((x, -0.6, 0), 6, 1.25, seed=i + 1, rot=(0, 0, r))
    with posed((0.1, -0.7, 1.95), (0, 0, 0), 0.95):
        ghost("cielo", h=2.7, w=1.35, z=0.0, right=(1.85, -1.0, 2.9, "presa"), left=(-1.8, -1.2, 0.5, "aperta"), mouth="riso", open_="dorme")
        nightcap((0, 0, 2.65), 0.95, "8a4ad0")
    stamp((1.95, -1.9, 4.0), (0, 24, 0), 0.72)
    zeds((-1.6, -1.4, 4.7), 1.5)
    return view((0, 0, 3.0), 66)


def card_33():
    """Rigadorso Mai in Ferie: la valigia è pronta dal 1720."""
    corridoio("rosa", "ffe8a0", "4a7ad0")
    yield
    suitcase((0, -0.3, 0), (0, 0, 8), 1.45, "3f9ab0")
    cobweb((-1.45, -1.0, 2.15), 1.1)
    cobweb((1.5, -0.9, 0.25), 1.1, (0, 180, 0))
    with posed((0.0, -0.2, 1.75), (0, 0, 0), 0.95):
        c = ghost("pesca", h=3.0, w=1.2, z=0.1, right=(1.65, -1.2, 1.4, "aperta"), left=(-1.6, -1.2, 1.4, "aperta"), mouth="muso", open_=0.55, look=(0.2, -1, 0.7))
        strawhat(c.top(0, -0.25), 0.95, (6, 6, 0))
    return view((0, 0, 2.95), 68)


def card_34():
    """Gnocconocchio il Timbratore: ha finito i fogli. È passato a sé stesso."""
    ufficio("blu", cabs=((3.5, 3),))
    yield
    c = clerk("mummia", suit=None, tie=None, right=(1.7, -1.3, 3.0, "presa"), left=(-1.6, -1.1, 2.6, "aperta"), mouth="riso", tw=1.0, th=1.0, look=(0.3, -1, -0.2), open_=0.6)
    stamp((1.5, -1.6, 1.6), (0, 8, 0), 1.0, "3f8f5c")
    for i, (x, z, r, kind) in enumerate(((-0.45, 2.25, 0.4, "croce"), (0.42, 1.75, 0.42, "ok"), (-0.4, 1.25, 0.38, "cuore"), (0.35, c.c.z + 0.72, 0.3, "croce"), (-0.7, c.c.z - 0.4, 0.26, "ok"))):
        stampmark(c.front(x, z, 0.06), r, kind, rot=(0, (-14, 10, 6, 20, -20)[i], 0), color=("e2283a", "2f6fe0", "e2283a", "2f9a4a", "8a3ad0")[i])
    lathe("cuscinetto", [(0, 0), (0.85, 0), (0.85, 0.24), (0, 0.24)], flat("5a4468", coat=0.4), (-1.6, -1.6, 0))
    lathe("inchiostro", [(0, 0.2), (0.7, 0.2), (0.7, 0.28), (0, 0.28)], flat(RED), (-1.6, -1.6, 0))
    return view((0, 0, 2.65), 73)


def card_35():
    """Plobinocchio dell'Ufficio Reclami: li accolgono calorosamente."""
    reclami("notte", letters=False)
    yield
    # il cassetto dei reclami è un camino
    brick = flat("c8543c", coat=0.2)
    for x in (0.35, 2.55):
        box("camino", (0.5, 1.2, 2.4), brick, (x, 0.3, 1.2), bevel=0.05)
    box("camino", (2.9, 1.4, 0.45), flat("ffe0a0"), (1.45, 0.2, 2.6), bevel=0.05)
    box("cappa", (2.0, 1.0, 5), brick, (1.45, 0.4, 5.2), bevel=0.05)
    box("buio", (1.8, 0.2, 2.2), flat("3a1c30"), (1.45, 0.75, 1.1), bevel=0.02)
    for x, q in ((1.0, 0.75), (1.5, 1.0), (1.95, 0.7)):
        flame((x, 0.2, 0.1), size=q)
    with posed((-0.8, -0.4, 0), (0, 0, 16), 0.95):
        clerk("diavolo", "diavolo", suit="3fae8c", tie="ffd23a", right=(1.75, -1.4, 2.0, "aperta"), left=(-1.4, -1.4, 1.9, "presa"), mouth="riso", open_=0.42, tilt=-12, look=(0.6, -1, -0.1))
    envelope((0.95, -1.3, 1.75), (0, -24, 0), 0.8)
    for i in range(4):
        envelope((-1.85, -1.9, 1.35 + i * 0.2), (-60, 0, i * 12), 0.8, (WHITE, "ffc4c8", "ffe0a0", "bfe0f4")[i])
    return view((0.1, 0, 2.6), 69)


def card_36():
    """Rilamino il Timbratore: approvato con riserva di maionese."""
    pausa("ocra", color="3f7ad0")
    yield
    lathe("tavolo", [(0, 0), (0.9, 0), (0.25, 0.25), (0.25, 1.1), (2.3, 1.2), (2.3, 1.42), (0, 1.42)], flat("e86a8a", coat=0.4), (0, -1.0, 0))
    with posed((-0.45, 0.6, 0.6)):
        ghost("spettro", h=4.0, w=1.2, right=(1.65, -1.6, 3.2, "presa"), left=(-1.35, -1.7, 1.9, "aperta"), mouth="riso", look=(0.6, -1, -0.4), tie="3f8f5c", open_=0.75)
    stamp((1.3, -1.3, 2.95), (0, -6, 0), 0.95, "4a90d9")
    with posed((1.05, -1.6, 1.5), (0, 0, -6), 0.95):
        for z, c, h, w in ((0.1, "ffe0b0", 0.12, 0.95), (0.26, "4fae5c", 0.07, 1.02), (0.38, RED, 0.08, 0.9), (0.5, "ffe45a", 0.06, 1.0), (0.66, "ffe0b0", 0.12, 0.95)):
            block("tramezzino", (0, 0, z), (w, 0.75, h), flat(c, coat=0.2), n=6)
        stampmark((0.0, -0.45, 0.82), 0.42, "ok", rot=(-62, 0, 0), color="2f9a4a")
    strokes((1.1, -1.9, 2.35), (190, 165, -10, 15), 0.95, 1.3, "fff04a")
    return view((0, 0, 2.95), 68)


def card_37():
    """Spedorso in Pausa Caffè: niente bustine. Si arrangia da sola."""
    pausa("viola", mach=(-2.9, 4.2), color="ffb03a")
    yield
    with posed((-0.7, 0, 0), (0, 0, 10)):
        clerk("mummia", suit="4fae8c", tie="papillon", right=(1.5, -1.5, 3.5, "presa"), left=(-1.6, -1.1, 1.8, "aperta"), mouth="oh", look=(0.7, -1, -0.4), open_=0.85)
    mug((1.25, -1.6, 0.0), size=1.55, color="ff6a8a", coffee="c8742c")
    ribbon([(0.95, -1.75, 3.55), (1.35, -1.75, 3.0), (1.15, -1.75, 2.3), (1.25, -1.75, 1.35)], 0.16, "fff1d2")
    ball("bustina", (1.25, -1.9, 1.5), (0.35, 0.2, 0.3), flat("c8a070"))
    steam((0.7, -1.9, 1.7), 1.0, 1)
    steam((1.85, -1.9, 1.7), 1.0, 1)
    return view((0.05, 0, 2.65), 71)


def card_38():
    """Zumfodorso in Pausa Caffè: 'attendere prego', diceva la macchinetta."""
    room(*PAINT["verde"])
    machine((1.35, 2.2, 0), 1.35, (0, 0, -6), "8a5ad0", cup=False)
    yield
    clock((-1.6, 5.2, 6.0), 0.95, 3, 40)
    with posed((-0.75, -0.3, 0), (0, 0, 10)):
        clerk("teschio", suit="d8a040", tie="3f5a9a", right=(1.7, -1.3, 2.0, "presa"), left=(-1.2, -1.3, 1.7, "presa"), mouth="muso", open_=0.35, look=(0.7, -1, 0.1), lean=0.15)
    mug((1.15, -2.0, 1.75), size=0.8, color=WHITE, coffee=None)
    cobweb((0.3, -0.9, 4.0), 1.35)
    cobweb((-1.55, -0.6, 2.4), 1.0, (0, 90, 0))
    # il ragno di compagnia
    tube("filo", [(1.35, -1.1, 4.0, 0.04), (1.35, -1.1, 3.35, 0.04)], flat("e8e4f6"), per=2, seg=6)
    ball("ragno", (1.35, -1.15, 3.1), (0.3, 0.25, 0.28), flat("ff5a5a", coat=0.5))
    for q in (-1, 1):
        ball("occhio", (1.35 + q * 0.11, -1.38, 3.15), 0.1, flat(WHITE))
        ball("pupilla", (1.35 + q * 0.11, -1.46, 3.13), 0.05, flat(INK))
        for i in range(3):
            tube("zampa", [(1.35 + q * 0.2, -1.1, 3.1, 0.05), (1.35 + q * 0.5, -1.1, 3.3 - i * 0.12, 0.05), (1.35 + q * 0.6, -1.1, 3.0 - i * 0.14, 0.04)], flat("a82f4a"), per=2, seg=6)
    return view((0, 0, 2.7), 70)


def card_39():
    """Bronruzilla in Pausa Caffè: si è mangiata la moneta. Lui non molla."""
    room(*PAINT["arancio"])
    yield
    machine((0.95, 0.6, 0), 1.2, (0, 12, 0), "4a7ad0")
    with posed((-0.75, -0.6, 0.35), (0, 14, -14), 0.9):
        clerk("diavolo", "viola", suit="ffe04a", tie=RED, right=(1.75, -0.7, 3.2, "aperta"), left=(-1.4, -0.8, 1.3, "presa"), legs=((-0.75, 0.5, 0.0), (1.5, -0.6, 1.3)), mouth="urlo", open_=0.5, tilt=26, look=(0.6, -1, 0.1), iris="e2382e")
    sparks((1.0, -1.5, 1.4), 0.75)
    coins(((2.2, -1.7, 0.05, 2),))
    drops(((-0.2, -1.5, 5.3), (0.4, -1.5, 5.6)), 1.4, "5a3020")
    return view((0.1, 0, 2.95), 67)


def card_40():
    """Blagabrax lo Stacanovista: pronto. Pronto. Pronto. Pronto."""
    ufficio("rosa", cabs=((-3.4, 3), (3.5, 4)))
    yield
    clerk("diavolo", "turchese", suit="ff8a4a", tie="4a3a8a", right=(1.45, -0.9, 3.75, "presa"), left=(-1.45, -0.9, 3.75, "presa"), more=((1.75, -1.7, 2.1, "presa"), (-1.75, -1.7, 2.1, "presa")), legs=None, mouth="urlo", eyes=3, open_=0.9, pupil=0.3, L=0.9, tail=False, hs=1.05)
    desk((0, -1.7, 0), 5.0, 1.15, "4a6ab0")
    for x, c in ((-1.55, RED), (1.55, "3fae5c")):
        handset((x, -1.25, 3.6), (0, 0, 180 if x > 0 else 0), 1.0, c)
        handset((x * 1.13, -2.0, 2.15), (0, x * 16, 180 if x > 0 else 0), 0.95, ("ffd23a", "8a4ad0")[x > 0])
        phone((x * 0.72, -1.9, 1.15), size=0.75, color=("ffd23a", "8a4ad0")[x > 0], down=False)
    phone((0, -1.7, 1.15), size=0.75, color=WHITE)
    strokes((0, -2.0, 1.9), (60, 90, 120), 0.12, 0.42, "fff04a")
    return view((0, 0, 2.85), 70)


def card_41():
    """Frozzibrax del Modulo B12: è sempre sullo scaffale più in alto."""
    archivio("menta", ladder=False, seed=9)
    yield
    wood = flat("ffd23a", coat=0.4)
    for x in (-0.7, 0.7):
        tube("scala", [(x * 1.5, -0.2, 0, 0.12), (x, 0.2, 3.4, 0.12)], wood, per=2)
    for i in range(4):
        tube("piolo", [(-1.0 + i * 0.09, -0.15, 0.5 + i * 0.8, 0.1), (1.0 - i * 0.09, -0.15, 0.5 + i * 0.8, 0.1)], wood, per=2)
    with posed((0, -0.4, 2.35), (0, 10, 0), 0.75):
        clerk("diavolo", "lime", suit="d8344a", tie="ffd23a", right=(1.15, -0.4, 5.6, "aperta", 0.8), left=(-1.8, -0.8, 1.9, "aperta"), legs=((-0.5, -0.1, 0.1), (0.75, 0.1, 0.8)), mouth="denti", look=(0.35, -1, 1.0), open_=0.95, hs=0.95)
    form((1.75, -0.8, 6.2), (0, 12, 0), 0.8, seal="ok")
    strokes((1.75, -0.7, 6.2), (0, 45, 135, 180, 225, 315), 0.75, 1.0, "fff04a")
    return view((0.1, 0, 3.4), 62)


def card_42():
    """Grumbapone del Turno Eterno: finisce quando finisce la sabbia. La girano loro."""
    ufficio("notte", windows=(-2.6, 2.6), cabs=())
    yield
    gold = flat(GOLD, coat=0.7)
    for z in (0, 5.7):
        lathe("tavoletta", [(0, 0), (2.25, 0), (2.25, 0.35), (0, 0.35)], gold, (0, 0, z))
    for x in (-1.95, 1.95):
        tube("colonna", [(x, 0, 0.2, 0.16), (x, 0, 5.9, 0.16)], gold, per=2)
    lathe("sabbia", [(0, 0.35), (1.65, 0.35), (1.6, 1.0), (0.4, 1.75), (0, 1.8)], flat("ffb84a"))
    lathe("sabbia", [(0, 4.7), (0.4, 4.75), (1.5, 5.3), (1.5, 5.7), (0, 5.7)], flat("ffb84a"))
    tube("filo", [(0.0, 0, 4.8, 0.12), (0.0, 0, 4.0, 0.1)], flat("ffb84a"), per=2)
    with posed((0, -0.25, 1.05), (0, 0, 0), 0.72):
        clerk("diavolo", "rosa", suit="4a90d9", tie=WHITE, right=(1.5, -1.4, 2.9, "aperta"), left=(-1.5, -1.4, 2.9, "aperta"), legs=None, mouth="muso", open_=0.5, look=(0.1, -1, 0.7), tail=False)
        lathe("mucchietto", [(0, 0.45), (0.65, 0), (0, 0)], flat("ffb84a"), (0, -0.1, 4.2))
    # il vetro, solo i bordi: davanti nasconderebbe la faccia
    for s in (-1, 1):
        tube("vetro", [(s * 1.75, -0.7, 0.4, 0.09), (s * 1.85, -0.7, 2.0, 0.09), (s * 1.7, -0.7, 3.4, 0.09), (s * 0.75, -0.7, 4.35, 0.09), (s * 1.6, -0.7, 5.2, 0.09), (s * 1.7, -0.7, 5.7, 0.09)], flat("c8f0ff", coat=0.9))
        tube("riflesso", [(s * 1.45, -0.9, 1.4, 0.05), (s * 1.5, -0.9, 2.2, 0.08), (s * 1.42, -0.9, 2.9, 0.04)], flat("ffffff", glow=1))
    return view((0, 0, 3.1), 66)


def card_43():
    """Zumzzildo del Numerino: una zampa, un biglietto, tre opinioni."""
    attesa("ocra", "110", disp=None)
    yield
    dog("bordeaux", moods=("denti", None, "denti"), open_=0.6)
    numtag((0, -2.05, 2.95), "3", (0, 6, 0), 0.8)
    for x in (-1.35, 1.35):
        strokes((x, -1.4, 4.0), (60, 90, 120), 0.25, 0.6, "fff04a")
    return view((0, 0, 2.6), 69)


def card_44():
    """Grubildo del Turno Eterno: non è stanco. Lo dice il nastro adesivo."""
    ufficio("notte", cabs=((-3.4, 3),))
    yield
    c = clerk("mummia", "lilla", suit="ffb03a", tie="4a3a8a", right=(1.6, -1.6, 2.7, "presa"), left=(-1.5, -1.5, 2.2, "aperta"), legs=None, mouth="boh", open_=1.0, pupil=0.22, look=(0, -1, 0), L=0.9)
    for q in (-1, 1):
        for a in (-24, 24):
            box("nastro", (0.2, 0.05, 0.75), flat("8ae0ff", coat=0.4), (q * 0.42 + a * 0.004, c.front(q * 0.42, c.ez + 0.55).y - 0.12, c.ez + 0.55), (-20, a, 0), bevel=0.02)
        tube("borsa", [(q * 0.42 - 0.24, -1.12, c.ez - 0.4, 0.05), (q * 0.42, -1.16, c.ez - 0.52, 0.08), (q * 0.42 + 0.24, -1.12, c.ez - 0.4, 0.05)], flat("6a4ab0"))
    desk((0, -1.6, 0), 5.0, 1.2, "8a5a9a")
    for i, x in enumerate((-2.0, -1.45, -1.72)):
        mug((x, -1.8 + 0.1 * i, 1.2 + (0.62 if i == 2 else 0)), size=0.65, color=(WHITE, "ff6a8a", "4ac0b8")[i], coffee="5a3020")
    mug((1.35, -1.95, 2.25), size=0.95, color="ffe04a")
    steam((1.35, -1.95, 3.3), 0.9, 2)
    candle((0.65, -1.9, 1.2), 0.75)
    return view((0, 0, 2.75), 72)


def card_45():
    """Tambabrax il Raccomandato: il capo dice che non lo conosce."""
    direzione("verde", carpet=True)
    yield
    clerk("diavolo", "diavolo", suit="8fd0ff", tie="papillon", shirt=WHITE, right=(1.45, -1.3, 2.5, "presa"), left=(-1.45, -1.0, 1.7, "aperta"), mouth="riso", tw=0.72, th=0.6, L=0.55, hs=1.1, open_=0.95, iris="3f8fe0")
    tube("stecco", [(1.55, -1.6, 1.8, 0.06), (1.55, -1.6, 3.0, 0.06)], flat(WHITE), per=2)
    lathe("lecca", [(0, -0.12), (0.72, -0.12), (0.72, 0.12), (0, 0.12)], flat("ff5a9a", coat=0.8), (1.55, -1.6, 3.55), (90, 0, 0))
    tube("spirale", [(1.55 + math.cos(i * 0.55) * i * 0.026, -1.75, 3.55 + math.sin(i * 0.55) * i * 0.026, 0.055) for i in range(25)], flat(WHITE), per=3, seg=8)
    ball("orso", (-1.65, -1.7, 0.5), (0.42, 0.35, 0.45), flat("d89a5a"))
    ball("orso", (-1.65, -1.75, 1.1), 0.34, flat("d89a5a"))
    for q in (-1, 1):
        ball("orecchio", (-1.65 + q * 0.27, -1.7, 1.38), 0.13, flat("d89a5a"))
        ball("occhio", (-1.65 + q * 0.13, -2.07, 1.15), 0.05, flat(INK))
        tube("corno", [(-1.65 + q * 0.12, -1.75, 1.4, 0.07), (-1.65 + q * 0.18, -1.8, 1.65, 0.01)], flat(CREAM), per=2, seg=8)
    return view((0, 0, 2.6), 73)


def card_46():
    """Plotomino del Turno Eterno: entra alle otto. Esce anche lui, prima o poi."""
    ingresso("6a3a8a")
    yield
    with posed((-0.75, -0.3, 0), (0, 0, 12)):
        clerk("teschio", "osso", suit="ffb03a", tie="3f8f5c", right=(1.75, -1.3, 2.5, "presa"), left=(-1.4, -1.2, 1.6, "presa"), mouth="muso", open_=0.35, look=(0.6, -1, 0), legs="piedi")
    t = empty((1.55, 0.1, 0), (0, 0, -8))
    box("orologio", (1.7, 1.0, 3.9), flat("3f7ad0", coat=0.4), (0, 0, 1.95), parent=t, bevel=0.12)
    box("fessura", (1.0, 0.1, 0.18), flat(INK), (0, -0.5, 2.0), parent=t, bevel=0.03)
    clock((0, -0.5, 3.0), 0.62, 8, 0, parent=t)
    form((1.0, -1.75, 2.75), (0, -6, 0), 0.75, "ff8a4a", "ffe8b0", w=0.8, h=1.25)
    box("ventiquattrore", (1.1, 0.35, 0.8), flat("8a4a34", coat=0.4), (-2.05, -1.75, 0.95), (0, 0, 8), bevel=0.08)
    tube("maniglia", [(-2.3, -1.75, 1.33, 0.06), (-2.05, -1.75, 1.55, 0.06), (-1.8, -1.75, 1.33, 0.06)], flat("5a2f24"))
    return view((0, 0, 2.75), 69)


def card_47():
    """Cicbimino dell'Ufficio Reclami: la prego, continui. Un dritto, un rovescio."""
    reclami("menta")
    yield
    c = clerk("mummia", suit="d84a7a", tie=None, right=(0.85, -1.75, 2.0, "presa"), left=(-0.85, -1.75, 2.0, "presa"), legs="seduto", mouth="riso", open_=0.4, look=(0, -1, -0.5), L=0.85)
    swivel((0, 0.15, 0), size=1.0, color="ffc93a", seat=0.8)
    tube("archetto", [(-1.15, -0.1, c.c.z + 0.1, 0.12), (-0.85, 0, c.c.z + 0.95, 0.12), (0, 0, c.c.z + 1.25, 0.13), (0.85, 0, c.c.z + 0.95, 0.12), (1.15, -0.1, c.c.z + 0.1, 0.12)], flat("4a5ad0", coat=0.5))
    for q in (-1, 1):
        ball("paraorecchie", (q * 1.12, -0.15, c.c.z), (0.32, 0.5, 0.52), flat("ffe04a"))
        tube("ferro", [(q * 1.5, -1.9, 2.75, 0.07), (q * -0.2, -2.0, 1.75, 0.05)], flat(STEEL, coat=0.8), per=2)
        ball("pomo", (q * 1.52, -1.9, 2.8), 0.13, flat(RED))
    ribbon([(0, -2.05, 1.85), (0.1, -2.15, 1.2), (-0.1, -2.2, 0.6), (-0.6, -2.3, 0.15)], 0.48, "4ac0b8", marks=5, mark="ffe04a")
    ball("gomitolo", (1.65, -1.8, 0.45), 0.48, flat("4ac0b8"))
    for i in range(3):
        tube("lana", [(1.65 + math.cos(a * 0.7) * 0.5, -1.8 + math.sin(a * 0.7) * 0.5 * math.cos(i), 0.45 + math.sin(a * 0.7) * 0.5 * math.sin(i), 0.035) for a in range(10)], flat("2f8f8a"), per=2, seg=6)
    return view((0, 0, 2.55), 72)


def card_48():
    """Talabrax del Turno Eterno: la spinge su da secoli. Poi arrivano i fax."""
    lava("ffb8a0", vulcano=False)
    yield
    # la salita
    with posed((0, 1.2, -0.3), (0, -24, 0)):
        box("salita", (14, 3.4, 1.6), flat("7a5a90"), (0, 0, -0.55), bevel=0.2)
    rng = random.Random(9)
    c0 = V((1.15, -0.1, 3.0))
    ball("palla", c0, 1.55, flat("e8e0f0"))
    for i in range(46):
        z = 1 - 2 * (i + 0.5) / 46
        a = i * 2.4
        n = V((math.cos(a) * math.sqrt(1 - z * z), math.sin(a) * math.sqrt(1 - z * z), z))
        if n.y > 0.35:
            continue
        o = form(c0 + n * 1.52, size=0.72, top=rng.choice(("7fb0e0", "ff8a7a", "ffd23a")), lines=2)
        o.rotation_euler = n.to_track_quat("-Y", "Z").to_euler()
    with posed((-1.05, -0.5, 0.0), (0, 16, 26), 0.82):
        clerk("teschio", suit="3fa08c", tie="ffd23a", right=(1.55, -1.0, 2.9, "aperta"), left=(0.4, -1.5, 2.6, "aperta"), legs=((-0.9, 0.3, 0.1), (0.5, -0.3, 0.45)), mouth="denti", open_=0.6, tilt=18, look=(0.3, -1, 0.3))
    drops(((-1.9, -1.4, 4.4), (-1.3, -1.4, 5.0), (-2.2, -1.4, 3.7)), 1.4)
    return view((0, 0, 2.7), 66)


def card_49():
    """Patnedorso il Raccomandato: riunione alla buca nove."""
    direzione("rosa", carpet=False)
    yield
    box("prato", (6.5, 4.4, 0.12), flat("5ac85a"), (0, -0.8, 0.06), bevel=0.04)
    ball("buca", (1.7, -1.4, 0.12), (0.4, 0.3, 0.03), flat(INK))
    tube("asta", [(1.7, -1.2, 0.1, 0.05), (1.7, -1.2, 3.4, 0.05)], flat(WHITE), per=2)
    o = lathe("bandiera", [(0, 0), (0.5, 0.9)], flat(RED), (1.75, -1.2, 2.95), (0, 90, 0), seg=3)
    o.scale = (0.9, 0.1, 0.9)
    with posed((-0.6, 0, 0.1), (0, -4, 8)):
        c = clerk("vampiro", "menta", suit="ffd23a", tie="papillon", pants="d8344a", right=(1.15, -1.3, 1.95, "presa"), left=(0.55, -1.45, 1.75, "presa"), mouth="riso", look=(0.6, -1, -0.5), open_=0.5)
        ball("berretto", c.top(0, 0.02), (0.95, 0.9, 0.35), flat("d8344a", coat=0.2))
        ball("visiera", c.top(0, 0.0) + V((0, -0.9, -0.05)), (0.6, 0.5, 0.08), flat("d8344a"), (12, 0, 0))
    tube("mazza", [(0.45, -1.6, 2.35, 0.07), (0.95, -1.8, 0.35, 0.06)], flat(STEEL, coat=0.8), per=2)
    box("testa", (0.6, 0.25, 0.25), flat("6a4a9a", coat=0.5), (1.1, -1.8, 0.28), bevel=0.06)
    ball("pallina", (1.35, -2.1, 0.3), 0.17, flat(WHITE))
    return view((0, 0, 2.75), 70)


def card_50():
    """Mornerello del Numerino: chiama il quarantadue. Lo sentono tutti, dal quarantuno in giù."""
    attesa("bordeaux", "42", disp=(-3.1, 2.6))
    yield
    with posed((-0.85, 0, 0), (0, 0, 16)):
        ghost("menta", h=4.0, w=1.25, right=(1.35, -1.5, 2.6, "presa"), left=(-1.55, -1.0, 3.7, "punta"), mouth="urlo", open_=0.75, tilt=12, look=(0.4, -1, 0), tie=RED)
    with posed((0.3, -1.75, 2.75), (0, 74, 8), 1.05):
        lathe("megafono", [(0.16, 0), (0.22, 0), (0.75, 1.3), (0.82, 1.35), (0.7, 1.35), (0.16, 0.1)], flat("ff7a2e", coat=0.6))
        lathe("fascia", [(0.45, 0.62), (0.52, 0.62), (0.6, 0.8), (0.5, 0.8)], flat(WHITE))
    waves((1.75, -1.9, 3.05), 14, 2, 0.15, 0.36, 0.55, "ffffff", 0.1)
    return view((0.15, 0, 2.85), 68)


def card_51():
    """Rirupone dell'Ufficio Reclami: la posta è pneumatica. Il collega pure."""
    reclami("bordeaux", pipes=True)
    yield
    glass = flat("8fe0e8", coat=0.8)
    tube("tubo", [(0, 0.2, 5.0, 1.3), (0, 0.2, 9, 1.3)], glass, per=2)
    lathe("bocca", [(1.2, 0), (1.55, 0), (1.55, 0.45), (1.2, 0.45), (1.2, 0)], flat(GOLD, coat=0.8), (0, 0.2, 4.65))
    with posed((0, 0.1, 6.0), (180, 0, 180), 1.05):
        clerk("vampiro", "lilla", suit="3f8f5c", tie=None, right=(1.75, -1.0, 3.5, "aperta"), left=(-1.75, -1.0, 3.5, "aperta"), legs=None, mouth="oh", open_=0.98, pupil=0.28)
    for x, z, a in ((-1.7, 0.9, 20), (1.5, 0.5, -30), (0.3, 0.35, 8), (-0.6, 0.3, -14)):
        envelope((x, -1.6, z), (-20, a, 0), 0.95, (WHITE, "ffe0a0", "bfe0f4", "ffc4c8")[int(z * 10) % 4])
    strokes((0, -1.2, 4.7), (190, 205, -10, -25), 1.8, 2.3, "ffffff")
    return view((0, 0, 3.1), 68)


def card_52():
    """Spelamino del Numerino: alla fine il peso si sente."""
    lava("ffa0a8", "5a4a80")
    yield
    with posed((0, -0.1, 0), (0, 0, 0)):
        clerk("teschio", suit="ffd23a", shirt=None, tie=None, pants="4a5ad0", right=(1.6, -0.6, 4.35, "aperta"), left=(-1.6, -0.6, 4.35, "aperta"), legs=((-0.8, -0.2, 0.14), (0.8, -0.2, 0.14)), mouth="denti", open_=0.7, tilt=-20, look=(0, -1, 0.7), L=0.6)
    numtag((0, -0.3, 5.45), "888", (0, 3, 0), 1.85, "ff6a5a")
    drops(((-1.9, -1.4, 3.4), (1.9, -1.4, 3.3), (1.55, -1.4, 2.7)), 1.4)
    strokes((0, -1.0, 0.1), (170, 10), 1.5, 2.0, "ffffff")
    return view((0, 0, 3.15), 66)


def card_53():
    """Ciczzildo dello Sportello Chiuso: torna alle sei. Di sera, ovvio."""
    sportelli("notte", ("buio", "chiuso", "buio"), None, xs=(-4.2, 4.2, 9))
    yield
    box("facciata", (12, 0.4, 1.9), flat("28245a"), (0, 0.8, 0.95), bevel=0.04)
    window((0, 1.0, 1.9), 4.4, 4.6, "ffd27a", "aperto", "ff9a5a")
    tube("bastone", [(-2.3, -0.2, 6.35, 0.13), (2.3, -0.2, 6.35, 0.13)], flat(GOLD, coat=0.7), per=2)
    with posed((0, -0.3, 4.55), (180, 0, 180), 1.35):
        bat("viola", -0.55, -0.55, "riso", "ff6a9a", open_="dorme")
    zeds((1.2, -1.3, 5.0), 1.1)
    candle((-1.55, -0.2, 1.95), 0.8)
    soul((1.75, -1.5, 0), "menta", 1.1, (-0.4, -1, 0.9), 0.85, "muso")
    return view((0, 0, 3.3), 67)


def card_54():
    """Gnogamino del Numerino: vede il tuo sette e rilancia."""
    room(*PAINT["verde"])
    firewindow((0, 5.5, 5.2), 2.6, 2.8, frame="2c5c60", seed=4)
    yield
    c = clerk("vampiro", "pesca", suit="6a3ab0", tie="papillon", right=(1.15, -1.7, 2.35, "presa"), left=(-1.45, -1.7, 1.75, "presa"), legs=None, mouth="riso", open_=0.42, tilt=-14, look=(-0.5, -1, 0))
    lathe("tavolo", [(0, 0), (1.1, 0), (0.4, 0.3), (0.4, 1.0), (2.5, 1.1), (2.6, 1.4), (0, 1.4)], flat("2f9a5c", coat=0.2), (0, -1.6, 0))
    for i, n in enumerate("5271"):
        a = (i - 1.5) * 17
        numtag((1.05 + math.sin(math.radians(a)) * 1.15, -2.05 - i * 0.05, 2.25 + math.cos(math.radians(a)) * 1.0), n, (0, a, 0), 0.8, ("ffd23a", "ff8a9a", "8fe0c0", "a8c8ff")[i])
    coins(((-0.45, -2.3, 1.42, 6), (-1.0, -2.35, 1.42, 3), (0.15, -2.5, 1.42, 2)))
    lathe("visiera", [(1.02, 0), (1.12, 0), (1.12, 0.22), (1.02, 0.22), (1.02, 0)], flat("2f9a5c", coat=0.4), c.c + V((0, 0.05, 0.62)))
    ball("visiera", c.c + V((0, -0.95, 0.66)), (0.85, 0.6, 0.07), flat("5ae08a", coat=0.8), (10, 0, 0))
    return view((0, 0, 2.75), 72)


def card_55():
    """Tambalauro dell'Ufficio Reclami: oggi solo trecento. A raffica."""
    reclami("viola", pipes=False, letters=False)
    yield
    with posed((1.4, 2.6, 1.2), (62, 0, -18), 1.35):
        lathe("cannone", [(0, -0.9), (0.6, -0.8), (0.75, 0), (0.62, 1.7), (0.75, 1.85), (0.75, 2.05), (0.5, 2.05), (0.45, 1.2), (0, 1.2)], flat("4a5a8a", coat=0.6))
    for i, (x, y, z, s, a) in enumerate(((1.35, 0.6, 3.3, 0.8, 20), (0.95, -0.5, 4.7, 0.9, -20), (1.9, -0.8, 4.0, 0.85, 35), (-1.75, -1.2, 5.1, 0.85, 15), (-1.9, -1.4, 0.7, 0.9, -30), (1.9, -1.5, 1.0, 0.95, 24))):
        envelope((x, y, z), (0, a, 0), s, (WHITE, "ffe0a0", "ffc4c8")[i % 3])
    with posed((-0.3, -0.2, 0.15), (0, -16, 0)):
        c = clerk("diavolo", "lime", suit="ff8a4a", tie="4a3a8a", right=(1.65, -1.1, 3.2, "aperta"), left=(-1.6, -1.1, 2.9, "aperta"), legs="salto", mouth="urlo", open_=0.98, pupil=0.26, look=(0.4, -1, 0.2))
        envelope((0.05, -1.35, c.c.z + 0.78), (0, 12, 0), 0.75, "ffc4c8")
    strokes((0.0, -1.7, 4.6), (100, 60, 140, 20), 0.75, 1.15, "fff04a")
    return view((0, 0, 2.95), 68)


def card_56():
    """Sgrarupone dell'Ufficio Reclami: ha letto il regolamento. Capitolo elmetti."""
    sportelli("arancio", ("buio", "buio", "buio"), None)
    yield
    c = clerk("teschio", suit="4a90d9", tie=None, right=(1.65, -1.5, 3.4, "aperta"), left=(-1.45, -1.6, 2.3, "presa"), legs=None, mouth="boh", open_=0.95, pupil=0.3, look=(0.4, -1, 0.3))
    box("bancone", (6, 1.2, 1.25), flat("8c3440", coat=0.3), (0, -1.5, 0.62), bevel=0.06)
    steel = flat("aab4d0", coat=0.9)
    lathe("pentola", [(1.22, 0), (1.32, 0), (1.32, 1.0), (1.2, 1.1), (0, 1.1), (0, 0.9), (1.2, 0.9)], steel, c.top(0, -0.38), (4, -6, 0))
    tube("manico", [(1.2, 0, 4.75, 0.12), (2.3, 0, 4.95, 0.14)], flat(INK), per=2)
    lathe("coperchio", [(0, 0), (1.05, 0), (1.05, 0.12), (0.4, 0.3), (0, 0.32)], steel, (-1.5, -1.85, 2.3), (90, 0, 0))
    ball("pomello", (-1.5, -2.25, 2.3), 0.17, flat(INK))
    for x, y, z, r in ((0.55, -1.35, 5.1, 0.34), (-1.2, -2.15, 2.75, 0.32), (1.9, -1.9, 4.6, 0.36)):
        ball("pomodoro", (x, y, z), (r, r * 0.8, r), flat(RED, coat=0.7))
        for a in (30, 100, 170, 240, 310):
            q = math.radians(a)
            tube("schizzo", [(x, y, z, r * 0.4), (x + math.cos(q) * r * 1.7, y, z + math.sin(q) * r * 1.7, r * 0.15)], flat(RED, coat=0.6), per=2, seg=8)
        ball("picciolo", (x, y - 0.15, z + r * 0.85), (0.12, 0.1, 0.07), flat("3f9a4a"))
    return view((0, 0, 2.85), 70)


def card_57():
    """Patnemino il Timbratore: la rampa delle pratiche la fa saltando."""
    ufficio("rosa", cabs=((-3.4, 2), (3.5, 3)), lampada=False)
    yield
    stamp((0, -0.6, 0.55), (0, 6, 0), 1.75, "3f7ad0", "3a3054")
    with posed((0.25, -0.5, 2.6), (0, 6, 0), 0.85):
        clerk("diavolo", "zolfo", suit="d8344a", tie=WHITE, right=(1.75, -0.9, 3.6, "aperta"), left=(-1.7, -0.9, 3.3, "aperta"), legs=((-0.5, -0.5, 0.3), (0.5, -0.5, 0.3)), mouth="urlo", open_=0.9, look=(0, -1, 0.1))
    for x, a in ((-1.75, 14), (1.8, -10), (0.0, 0)):
        form((x, -1.6 if x else -0.9, 0.06), (-82, 0, a), 1.25, seal="croce")
    strokes((0, -1.2, 0.6), (180, 200, 0, -20), 1.4, 1.9, "fff04a")
    return view((0.1, 0, 3.2), 64)


def card_58():
    """Trumbaffo lo Stacanovista: tutto in un viaggio solo."""
    corridoio("menta", "fff0b0", "ff8a4a")
    yield
    with posed((-0.1, 0, 0), (0, 0, 0)):
        c = clerk("mummia", "ghiaccio", suit="5a4ad0", tie=None, right=(1.15, -1.55, 1.7, "aperta"), left=(-1.15, -1.55, 1.7, "aperta"), legs="corsa", mouth="muso", open_=0.95, pupil=0.3, look=(0.2, -1, 0.9), hs=0.95)
    pila((-0.1, -0.1, c.c.z + 0.85), 11, 1.25, seed=3)
    drops(((1.35, -1.3, 4.2), (-1.55, -1.3, 4.4)), 1.4)
    return view((0, 0, 3.6), 60)


def card_59():
    """Bronforello Mai in Ferie: castello con vista schedario."""
    ufficio("ocra", cabs=((-3.4, 4), (3.5, 4)), lampada=False, windows=(0,))
    yield
    rng = random.Random(4)
    ball("sabbia", (0.2, -1.0, -0.15), (3.0, 1.9, 0.5), flat("fff1d2"))
    for i in range(60):
        a, d = rng.uniform(0, math.tau), rng.uniform(0, 1) ** 0.5
        box("striscia", (0.7, 0.03, 0.12), flat(rng.choice((WHITE, "e6ecf8", "ffe0a0"))), (0.2 + math.cos(a) * d * 2.6, -1.0 + math.sin(a) * d * 1.6, 0.36 - d * d * 0.3), (rng.uniform(-90, -30), rng.uniform(-40, 40), rng.uniform(0, 180)), bevel=0.01)
    with posed((-0.85, 0.3, 0.2), (0, 0, 10), 0.95):
        c = clerk("mummia", suit="ff6a8a", tie=None, right=(1.6, -1.6, 2.3, "presa"), left=(-1.4, -1.2, 1.9, "aperta"), mouth="riso", look=(0.6, -1, -0.4), legs="piedi")
        strawhat(c.top(0, -0.2), 0.95, (6, -8, 0), "ffe45a", "4a90d9")
    sand = flat("ffe8b0")
    for x, z, w, h in ((1.35, 0.3, 0.75, 1.1), (0.75, 0.3, 0.4, 1.5), (1.95, 0.3, 0.4, 1.5), (1.35, 1.3, 0.45, 1.1)):
        lathe("torre", [(0, 0), (w * 1.1, 0), (w * 0.85, h), (0, h)], sand, (x, -1.7, z), seg=20)
        for i in range(6):
            a = i * math.tau / 6
            box("merlo", (0.17, 0.17, 0.2), sand, (x + math.cos(a) * w * 0.72, -1.7 + math.sin(a) * w * 0.72, z + h + 0.06), bevel=0.02)
    ball("porta", (1.35, -2.45, 0.6), (0.2, 0.1, 0.36), flat("a86a4a"))
    tube("asta", [(1.35, -1.7, 2.4, 0.04), (1.35, -1.7, 3.2, 0.04)], flat(WOOD), per=2, seg=8)
    form((1.68, -1.7, 3.0), (0, 0, 0), 0.5, "e2382e", w=1.2, h=0.8, lines=1)
    return view((0, 0, 2.7), 68)


def card_60():
    """Buganocchio del Turno Eterno: la sveglia suona. Il problema è quale secolo."""
    ufficio("blu", windows=(), cabs=((3.5, 3),))
    ball("luna", (-1.9, 5.3, 5.5), (1.0, 0.1, 1.0), flat("ffe88a", glow=1))
    box("finestra", (2.8, 0.1, 2.8), flat("28245a"), (-1.9, 5.45, 5.4), bevel=0.05)
    yield
    with posed((-0.4, 0, 0)):
        clerk("vampiro", "ghiaccio", suit="ff9ac0", tie=None, shirt=None, right=(1.55, -1.6, 2.9, "aperta"), left=(-1.5, -1.0, 3.6, "aperta"), mouth="urlo", open_=0.5, tilt=-20, look=(0.5, -1, -0.3), legs="piedi")
        nightcap((0, 0, 4.35), 0.9, "4a5ad0", -1)
    t = (1.15, -1.9, 1.3)
    clock(t, 0.95, 6, 0, frame=RED)
    for q in (-1, 1):
        ball("campanella", (t[0] + q * 0.55, t[1], t[2] + 1.0), (0.38, 0.34, 0.28), flat(GOLD, coat=0.8), (0, q * 32, 0))
        tube("piede", [(t[0] + q * 0.5, t[1], t[2] - 0.75, 0.1), (t[0] + q * 0.75, t[1], t[2] - 1.2, 0.1)], flat(GOLD, coat=0.8), per=2)
    strokes((t[0], t[1], t[2] + 1.0), (35, 145, 60, 120), 0.95, 1.3, "fff04a")
    return view((0, 0, 2.7), 70)


def card_61():
    """Cicgazilla il Timbratore: questa pratica è troppo piccola per tutti e due."""
    sportelli("arancio", ("chiuso", "chiuso", "chiuso"), None)
    yield
    c = clerk("teschio", suit="6a4a3a", tie=RED, shirt="ffd98a", right=(1.55, -1.7, 2.35, "presa"), left=(-1.55, -1.7, 2.35, "presa"), legs="largo", mouth="denti", open_=0.42, tilt=18, look=(0, -1, 0))
    # il cappellone
    lathe("tesa", [(0, 0), (1.75, 0.18), (1.8, 0.3), (0.8, 0.14), (0, 0.14)], flat("c8843c", coat=0.2), c.top(0, -0.22), (6, 0, 0))
    lathe("cupola", [(0.8, 0.08), (0.7, 0.8), (0.4, 0.95), (0, 0.85)], flat("c8843c", coat=0.2), c.top(0, -0.22), (6, 0, 0))
    lathe("nastro", [(0.79, 0.12), (0.85, 0.12), (0.82, 0.32), (0.76, 0.32)], flat(RED), c.top(0, -0.22), (6, 0, 0))
    for q in (-1, 1):
        with posed((q * 1.6, -2.15, 2.4), (62, 0, q * 12)):
            stamp((0, 0, 0.75), (180, 0, 0), 0.85, "e8dcc0", "4a4468")
    tube("cinturone", [(math.cos(i * math.tau / 12) * 0.82, math.sin(i * math.tau / 12) * 0.66, 1.05, 0.12) for i in range(13)], flat("8a4a2a", coat=0.4), per=3)
    ball("fibbia", (0, -0.74, 1.05), (0.24, 0.1, 0.2), flat(GOLD, coat=0.8))
    ball("cespuglio", (2.0, 0.8, 0.45), 0.5, flat("d8a05a"))
    return view((0, 0, 2.8), 70)


def card_62():
    """Blazzibrax del Turno Eterno: le pratiche inevase scaldano tutto il palazzo."""
    room(*PAINT["notte"])
    for x in (-3.0, 3.2):
        tube("tubo", [(x, 5.0, 0, 0.35), (x, 5.0, 14, 0.35)], flat("c8643c", coat=0.5), per=2)
    yield
    lathe("caldaia", [(0, 0), (1.7, 0), (1.85, 0.4), (1.85, 3.6), (1.2, 4.5), (0, 4.7)], flat("5a6a9a", coat=0.5), (1.2, 1.4, 0))
    tube("canna", [(1.2, 1.4, 4.4, 0.4), (1.2, 1.4, 10, 0.4)], flat("5a6a9a", coat=0.5), per=2)
    lathe("sportello", [(0, 0), (1.15, 0), (1.15, 0.2), (0, 0.2)], flat("3a3054"), (1.05, -0.35, 1.7), (90, 0, 0))
    lathe("bocca", [(0, 0), (0.92, 0), (0.92, 0.24), (0, 0.24)], flat("ff8a2e", glow=1), (1.05, -0.35, 1.7), (90, 0, 0))
    for x, s in ((0.6, 0.5), (1.05, 0.7), (1.5, 0.5)):
        flame((x, -0.65, 0.95), size=s)
    clock((1.2, -0.5, 3.75), 0.45, 4, 0, frame=GOLD)
    with posed((-1.05, -0.8, 0), (0, 6, 24), 0.9):
        clerk("diavolo", "ottone", suit="d8344a", tie=None, shirt=None, right=(1.5, -1.3, 1.9, "presa"), left=(-0.5, -1.6, 1.5, "presa"), legs="largo", mouth="denti", open_=0.55, look=(0.5, -1, 0))
        V((-0.1, -1.1, 4.35))
    tube("manico", [(-1.7, -2.2, 1.2, 0.09), (0.2, -1.9, 1.95, 0.09)], flat(WOOD), per=2)
    block("pala", (0.55, -1.85, 1.95), (0.55, 0.35, 0.1), flat(STEEL, coat=0.7), (0, -14, 0), n=5)
    pila((0.55, -1.85, 2.05), 2, 0.6, seed=2, rot=(0, -10, 0))
    return view((0, 0, 2.85), 68)


def card_63():
    """Rigarello dello Sportello Chiuso: è aperto. Lui, no."""
    sportelli("rosa", ("chiuso", "buio", "chiuso"), None, xs=(-4.4, 4.4, 9))
    yield
    box("facciata", (12, 0.5, 1.7), flat("a04a78"), (0, 0.2, 0.85), bevel=0.04)
    window((0, 1.0, 1.7), 4.4, 4.4, "ffe0a0", "aperto", "8fe0ff")
    box("banco", (5.0, 1.5, 0.25), flat(WOOD, coat=0.4), (0, -0.4, 1.7), bevel=0.06)
    with posed((0.0, -0.6, 1.35), (0, 14, 0)):
        c = clerk("teschio", suit="ffb03a", tie="4a90d9", right=(1.7, -0.9, 0.65, "aperta"), left=(-1.55, -0.9, 0.75, "aperta"), legs=None, mouth="oh", open_="dorme", L=-0.6, hs=1.1)
        block("mascherina", (0, c.c.y - 1.0, c.ez), (1.02, 0.3, 0.42), flat("8a4ad0", coat=0.4), n=3.2)
        for q in (-1, 1):
            tube("ciglia", [(q * 0.45 - 0.26, c.c.y - 1.33, c.ez + 0.04, 0.05), (q * 0.45, c.c.y - 1.38, c.ez - 0.12, 0.06), (q * 0.45 + 0.26, c.c.y - 1.33, c.ez + 0.04, 0.05)], flat(WHITE, glow=1))
    ball("bolla", (1.15, -2.0, 2.55), 0.42, flat("d8f4ff", coat=0.9))
    zeds((0.6, -1.3, 4.9), 1.4)
    soul((-1.7, -2.0, -0.2), "ottone", 1.0, (0.4, -1, 0.9), 0.8, "oh")
    return view((0, 0, 3.0), 68)


def card_64():
    """Rifotto Mai in Ferie: con un po' di fantasia, è il Mar Morto."""
    ufficio("viola", windows=(), cabs=((3.6, 2),))
    beach((-0.9, 5.2, 5.4), 1.25, (0, -3, 0))
    yield
    lathe("tinozza", [(0, 0), (1.7, 0), (1.95, 1.0), (1.75, 1.0), (0, 0.9)], flat("ff7ab0", coat=0.6), (0, -1.0, 0))
    lathe("acqua", [(0, 0.85), (1.78, 0.85), (1.78, 0.9), (0, 0.9)], flat("5ad0f8", coat=0.8), (0, -1.0, 0))
    with posed((0, -0.3, 0.3)):
        clerk("vampiro", "lilla", suit="ffe04a", shirt=None, tie=None, right=(1.75, -1.0, 3.1, "aperta"), left=(-1.6, -1.2, 2.2, "presa"), legs=None, mouth="riso", open_=0.42, look=(-0.4, -1, 0.6))
    lathe("paperella", [(0.75, -0.2), (1.35, -0.2), (1.45, 0), (1.35, 0.2), (0.75, 0.2), (0.75, -0.2)], flat("4ac0b8", coat=0.6), (0, -0.4, 1.2))
    mug((-1.75, -1.75, 2.1), size=0.7, color=WHITE, coffee="ff8a4a")
    umbrella((-1.95, -1.75, 3.0), (0, -14, 0), "ff5a5a", 0.3)
    for x, z in ((1.1, 1.25), (-0.9, 1.15), (1.5, 1.05)):
        ball("schiuma", (x, -2.2, z - 0.2), 0.24, flat(WHITE))
    ball("barchetta", (0.35, -2.35, 1.1), (0.5, 0.25, 0.2), flat(WHITE))
    tube("vela", [(0.35, -2.35, 1.2, 0.25), (0.35, -2.35, 1.75, 0.02)], flat("7fb0e0"), per=2, seg=4)
    return view((0, 0, 2.85), 69)


def card_65():
    """Trugabrax del Numerino: tre sette. Niente premio, ma tocca a lei."""
    attesa("viola", None, seats=False, disp=None)
    for i in range(-4, 5):
        ball("luce", (i * 0.9, 5.3, 7.6 - abs(i) * 0.12), 0.22, flat(("ffe04a", "ff6a9a")[i % 2], glow=1))
    yield
    t = empty((0.9, 0.6, 0), (0, 0, -6))
    box("macchina", (2.9, 1.4, 4.7), flat("e2384a", coat=0.5), (0, 0, 2.35), parent=t, bevel=0.2)
    lathe("cupola", [(0, 0), (1.45, 0), (1.45, 1.4), (0, 1.4)], flat(GOLD, coat=0.7), (0, 0.7, 4.6), (90, 0, 0), parent=t)
    box("finestrella", (2.4, 0.1, 1.35), flat(WHITE), (0, -0.72, 3.3), parent=t, bevel=0.05)
    digits((0, -0.8, 3.3), "777", 1.05, RED, 0, t)
    box("vaschetta", (1.9, 0.8, 0.5), flat(GOLD, coat=0.6), (0, -0.9, 1.0), parent=t, bevel=0.08)
    coins(((0.5, -1.0, 1.25, 4), (1.0, -1.1, 1.25, 3), (1.4, -1.0, 1.25, 4), (0.3, -1.9, 0.02, 2), (1.6, -2.0, 0.02, 3)))
    with posed((-1.0, -0.9, 0.35), (0, -8, 14), 0.8):
        clerk("diavolo", "menta", suit="8a4ad0", tie="ffe04a", right=(1.5, -0.9, 4.4, "aperta"), left=(-1.45, -0.9, 4.2, "aperta"), legs="salto", mouth="urlo", open_=0.98, pupil=0.36, look=(0.3, -1, 0.1), iris="ffb52e")
    strokes((0.9, -0.4, 5.2), (50, 90, 130), 1.35, 1.8, "fff04a")
    return view((0, 0, 3.05), 65)


def card_66():
    """Morzziffo il Raccomandato: la poltrona gli è arrivata prima del diploma."""
    cielo("ff9ab8")
    for x, z, s in ((-4.5, 9.5, 1.6), (4.6, 12.0, 1.7), (3.8, 3.0, 1.9), (-5.2, 2.0, 1.8)):
        cloud((x, 21, z), s, "fff0f4")
    yield
    with posed((0, 0, 1.5), (0, -8, 0), 0.95):
        swivel((0, 0.1, 0.15), size=1.15, color="ffc93a", seat=0.85)
        for q in (-1, 1):
            k.feathers("ala", [((q * 1.15, 0.6, 1.9), (q, 0, 1.0 - i * 0.27), (0, -1, 0), 1.75 - i * 0.16, 0.3, lambda p: rgb("fffaf0")) for i in range(6)], k.skin("ala"))
        soul((0, -0.35, 0.95), "cielo", 1.6, (0, -1, 0.1), 0.5, "riso", glory=False)
        crown((0.1, -0.3, 3.45), (0, 8, 0), 0.8)
    for x, z in ((-1.7, 1.0), (1.8, 0.7), (0.1, 0.25)):
        puff((x, 0.2, z), 0.8, "ffffff", seed=int(x * 7 + 20))
    strokes((0, 0, 1.4), (255, 285), 0.6, 1.3, "ffffff")
    return view((0, 0, 3.1), 68)


def card_67():
    """Sgrabitto dello Sportello Chiuso: chiuso, sì. Lui dentro."""
    room(*PAINT["blu"])
    yield
    wall = flat("ffc93a", coat=0.2)
    box("muro", (12, 0.6, 1.7), wall, (0, 0, 0.85), bevel=0.03)
    box("muro", (12, 0.6, 4), wall, (0, 0, 6.5), bevel=0.03)
    for x in (-5.2, 5.2):
        box("muro", (7.0, 0.6, 3.4), wall, (x, 0, 3.0), bevel=0.03)
    for x in (-1.65, 1.65):
        box("cornice", (0.3, 0.8, 3.1), flat("8a4a8a", coat=0.4), (x, -0.1, 3.1), bevel=0.06)
    for z in (1.6, 4.6):
        box("cornice", (3.6, 0.8, 0.3), flat("8a4a8a", coat=0.4), (0, -0.1, z), bevel=0.06)
    with posed((0, -0.55, 0.45)):
        b, face = mob(4.6, 3.0, "uovo", "viola", 2, "muso", (2.15, -1.2, 1.1, "aperta"), (-2.15, -1.2, 1.1, "aperta"), spots="lime", belly=None, legs=False, open_=0.95, pupil=0.3, look=(0.3, -1, 0.4), head=("corna",))
    for a in (20, 160, 200, -20):
        q = math.radians(a)
        x, z = math.cos(q) * 2.2, 3.1 + math.sin(q) * 2.0
        tube("crepa", [(x, -0.33, z, 0.05), (x + math.cos(q) * 0.4, -0.33, z + 0.15, 0.05), (x + math.cos(q) * 0.75, -0.33, z - 0.05, 0.03)], flat("a8642a"), per=2, seg=6)
    drops(((-1.9, -1.5, 5.0), (1.9, -1.5, 5.3)), 1.5)
    return view((0, 0, 3.0), 66)


def card_68():
    """Blaruffo il Timbratore: più forte timbra, più è approvato."""
    lava("c8a0ff", "8a5a7a", "7a4a9a", vulcano=False)
    yield
    box("torre", (1.1, 0.5, 6.6), flat(WHITE, coat=0.3), (1.35, 0.4, 3.3), bevel=0.08)
    for i, c in enumerate(("4fae5c", "a8d84a", "ffe04a", "ffa03a", "ff5a3a")):
        box("tacca", (0.8, 0.1, 0.8), flat(c), (1.35, 0.12, 1.4 + i * 1.0), bevel=0.04)
    lathe("campana", [(0, 0.7), (0.35, 0.65), (0.5, 0.1), (0.68, 0), (0, 0)], flat(GOLD, coat=0.9), (1.35, 0.2, 6.35))
    ball("gettone", (1.35, -0.05, 5.95), 0.3, flat(RED, coat=0.6))
    strokes((1.35, -0.3, 6.6), (20, 160, 50, 130), 0.85, 1.25, "fff04a")
    lathe("pedana", [(0, 0), (0.75, 0), (0.75, 0.3), (0, 0.3)], flat("ff5a5a", coat=0.4), (1.25, -1.5, 0))
    with posed((-0.75, -0.4, 0), (0, 14, 14)):
        clerk("diavolo", "diavolo", suit="ffe04a", shirt=None, tie=None, pants="4a4ab0", right=(1.55, -1.4, 2.4, "presa"), left=(0.7, -1.6, 2.7, "presa"), legs="largo", mouth="urlo", open_=0.55, tilt=22, look=(0.4, -1, -0.2), hs=0.9, tw=0.95, tail=False)
    stamp((1.2, -1.75, 0.45), (0, -24, 0), 1.25, "4a90d9")
    return view((0.1, 0, 3.15), 64)


def card_69():
    """Patrumino in Pausa Caffè: la moka è da quattro. Cimiteri."""
    pausa("blu", mach=None)
    yield
    # la moka gigante
    t = empty((1.2, -0.4, 0.0), (0, -8, 0), 1.0)
    steel = flat("b8c4e0", coat=0.9)
    lathe("moka", [(0, 0), (1.05, 0), (0.75, 1.3), (0, 1.3)], steel, parent=t, seg=8)
    lathe("ghiera", [(0, 1.28), (0.8, 1.28), (0.8, 1.55), (0, 1.55)], flat("8a96b8", coat=0.8), parent=t, seg=8)
    lathe("moka", [(0, 1.5), (0.72, 1.5), (1.05, 2.9), (0, 2.9)], steel, parent=t, seg=8)
    lathe("coperchio", [(1.08, 2.9), (1.0, 3.05), (0.3, 3.4), (0, 3.45)], steel, parent=t, seg=8)
    ball("pomello", (0, 0, 3.6), 0.2, flat(INK)).parent = t
    tube("beccuccio", [(-0.75, -0.1, 2.5, 0.25), (-1.3, -0.1, 2.95, 0.12)], steel, per=2).parent = t
    tube("manico", [(0.9, 0, 2.7, 0.14), (1.55, 0, 2.6, 0.15), (1.5, 0, 1.6, 0.13)], flat(INK, coat=0.4)).parent = t
    steam((1.3, -0.6, 4.0), 1.5, 2)
    with posed((-1.1, -0.2, 0.2), (0, 0, 14), 0.92):
        ghost("spettro", h=3.7, w=1.15, right=(1.5, -1.3, 2.2, "aperta"), left=(-1.4, -1.3, 1.9, "presa"), mouth="riso", look=(0.6, -1, 0.1), tie="ff8a4a", open_=0.85)
    for x, c in ((-0.35, "ffe04a"), (0.45, "ff6a8a"), (1.25, "4ac0b8")):
        mug((x, -2.1, 0), size=0.62, color=c)
    return view((0, 0, 2.75), 68)


def card_70():
    """Cictonocchio Mai in Ferie: la neve c'era. Al primo passo."""
    lava("ffd08a", "7a4a78")
    yield
    ball("pozza", (0.1, -1.2, 0.03), (2.4, 1.3, 0.05), flat("8fe0ff", coat=0.9))
    for x, y, s in ((-1.5, -1.6, 0.5), (1.6, -1.0, 0.6)):
        ball("neve", (x, y, 0.05), (s, s * 0.8, s * 0.5), flat(WHITE))
    c = clerk("diavolo", "cielo", suit="ff5a9a", shirt=None, tie=None, right=(1.6, -1.1, 2.7, "presa"), left=(-1.6, -1.1, 2.7, "presa"), mouth="muso", open_=0.6, look=(0, -1, -0.7), legs="piedi", tail=False)
    for q in (-1, 1):
        box("sci", (0.42, 2.6, 0.1), flat("ffe04a", coat=0.6), (q * 0.42, -0.9, 0.06), bevel=0.04)
        tube("punta", [(q * 0.42, -2.1, 0.08, 0.17), (q * 0.42, -2.45, 0.5, 0.15)], flat("ffe04a", coat=0.6), per=3, squash=0.5)
        tube("racchetta", [(q * 1.6, -1.35, 3.0, 0.07), (q * 1.85, -1.5, 0.15, 0.06)], flat(STEEL, coat=0.8), per=2)
        lathe("rotella", [(0, 0), (0.28, 0), (0.28, 0.06), (0, 0.06)], flat(RED), (q * 1.82, -1.5, 0.45))
    tube("fascia", [(-1.12, -0.15, c.c.z + 0.35, 0.14), (-0.8, -0.95, c.c.z + 0.66, 0.15), (0, -1.12, c.c.z + 0.72, 0.15), (0.8, -0.95, c.c.z + 0.66, 0.15), (1.12, -0.15, c.c.z + 0.35, 0.14)], flat("4a5ad0"))
    tube("sciarpa", [(-0.6, -0.45, c.z0 + 0.02, 0.2), (0, -0.85, c.z0 - 0.12, 0.22), (0.6, -0.45, c.z0 + 0.02, 0.2)], flat("ffe04a"))
    drops(((-1.3, -1.6, 1.5), (0.0, -1.8, 1.0), (1.2, -1.7, 1.6)), 1.2)
    return view((0, 0, 2.6), 71)


def card_71():
    """Gnozzidorso dell'Ufficio Reclami: reclamo respinto. Alla terza ripresa."""
    room(*PAINT["rosa"])
    yield
    box("ring", (9, 5, 0.6), flat("4a6ac8", coat=0.2), (0, 0.4, -0.05), bevel=0.05)
    for x in (-2.5, 2.5):
        tube("palo", [(x, 2.4, 0, 0.2), (x, 2.4, 3.6, 0.2)], flat(("4a90ff", RED)[x > 0], coat=0.5), per=2)
        ball("pomo", (x, 2.4, 3.7), 0.3, flat(GOLD, coat=0.8))
    for z, c in ((1.4, RED), (2.2, WHITE), (3.0, "4a6ac8")):
        tube("corda", [(-6, 2.4, z, 0.09), (6, 2.4, z, 0.09)], flat(c), per=2)
    with posed((-0.4, -0.2, 0.25), (0, -6, 10)):
        ghost("ottone", h=3.9, w=1.2, right=(1.75, -1.6, 2.9, "presa"), left=(-1.1, -1.5, 2.1, "presa"), mouth="denti", open_=0.5, tilt=24, look=(0.4, -1, 0), iris="e2382e")
        for x, z, s in ((1.8, 2.95, 1.0), (-1.1, 2.1, 0.92)):
            ball("guantone", (x, -1.9, z), (0.52 * s, 0.5 * s, 0.55 * s), flat(RED, coat=0.6))
            ball("pollice", (x - 0.32 * s, -2.2, z + 0.22 * s), 0.22 * s, flat(RED, coat=0.6))
        tube("cintura", [(math.cos(i * math.tau / 12) * 1.32, math.sin(i * math.tau / 12) * 1.12, 1.3, 0.16) for i in range(13)], flat("8a4ad0", coat=0.4), per=3)
        lathe("fibbia", [(0, 0), (0.42, 0), (0.42, 0.14), (0, 0.18)], flat(GOLD, coat=0.9), (0, -1.15, 1.3), (90, 0, 0))
    envelope((1.95, -1.4, 4.7), (0, 28, 0), 0.95)
    strokes((1.9, -1.7, 3.9), (60, 90, 120, 30, 150), 0.2, 0.5, "fff04a")
    return view((0.05, 0, 2.85), 68)


def card_72():
    """Bronnerello del Numerino: dopo otto secoli, primo."""
    for x, z, s in ((-4.5, 12, 1.5), (4.5, 13.5, 1.3)):
        cloud((x, 22, z), s)
    box("pista", (40, 30, 0.2), flat("e8743c"), (0, 6, -0.1), bevel=0.01)
    for x in (-1.6, 1.6):
        box("corsia", (0.14, 30, 0.03), flat(WHITE), (x, 6, 0.02), bevel=0.005)
    for i, c in enumerate(("lilla", "pesca", "menta")):
        soul((-2.3 + i * 2.3, 6 + i % 2, 0), c, 1.5, (0, -1, 0.1), 0.7, "muso")
    for x in (-2.9, 2.9):
        tube("palo", [(x, 1.8, 0, 0.17), (x, 1.8, 6.2, 0.17)], flat("4a5ad0", coat=0.4), per=2)
    for i in range(12):
        for j in range(2):
            box("scacco", (0.5, 0.12, 0.5), flat(WHITE if (i + j) % 2 else INK), (-2.75 + i * 0.5, 1.8, 5.5 + j * 0.5), bevel=0.01)
    yield
    with posed((0, 0, 0.15), (0, -4, 0)):
        c = clerk("teschio", suit="ffe04a", shirt=None, tie=None, pants="d8344a", right=(1.55, -0.8, 4.35, "aperta"), left=(-1.5, -0.8, 4.35, "aperta"), legs="corsa", mouth="urlo", open_=0.85, look=(0, -1, 0.2))
        numtag((0, -0.98, 1.72), "1", (0, 0, 0), 0.75, WHITE)
    ribbon([(-2.2, -1.1, 1.75), (-1.0, -1.15, 1.2), (0, -1.2, 1.05), (1.0, -1.15, 1.2), (2.3, -1.1, 1.9)], 0.17, RED)
    drops(((-1.2, -1.4, 5.0), (1.2, -1.4, 5.0)), 1.2)
    return view((0, 0, 2.95), 68)


def card_73():
    """Morbidorso lo Stacanovista: se si ferma lui, si spegne la luce."""
    ufficio("bordeaux", windows=(), cabs=((3.6, 3),), lampada=False)
    yield
    wheel = flat(GOLD, coat=0.6)
    for y in (-0.7, 1.1):
        tube("ruota", [(math.cos(i * math.tau / 30) * 2.35, y, 2.65 + math.sin(i * math.tau / 30) * 2.35, 0.12) for i in range(31)], wheel, per=2)
    for i in range(18):
        a = i * math.tau / 18
        tube("piolo", [(math.cos(a) * 2.35, -0.7, 2.65 + math.sin(a) * 2.35, 0.07), (math.cos(a) * 2.35, 1.1, 2.65 + math.sin(a) * 2.35, 0.07)], wheel, per=2, seg=8)
    with posed((-0.1, 0.1, 0.45), (0, 12, -26), 0.82):
        clerk("diavolo", "arancio", suit="4ac0b8", tie="ffe04a", right=(1.4, -1.0, 2.4, "presa"), left=(-1.35, -0.9, 1.9, "presa"), legs="corsa", mouth="urlo", open_=0.8, look=(0.4, -1, 0.1))
    ball("lampadina", (0.1, -0.9, 6.1), (0.62, 0.5, 0.75), flat("fff2a0", glow=1))
    lathe("attacco", [(0, 0), (0.32, 0), (0.32, 0.55), (0, 0.55)], flat(STEEL, coat=0.7), (0.1, -0.9, 5.05))
    strokes((0.1, -0.9, 6.1), (0, 35, 145, 180), 0.95, 1.4, "fff04a")
    drops(((-1.5, -1.2, 4.0), (-1.1, -1.2, 4.6)), 1.3)
    return view((0, 0, 3.4), 62)


def card_74():
    """Morccopone lo Stacanovista: fa anche il turno di giorno. Con le dovute precauzioni."""
    nuvole("8fd8ff")
    ball("sole", (-3.2, 22, 12.4), 1.9, flat("fff04a", glow=1))
    yield
    with posed((0, -0.3, 0.1), (0, 0, 0)):
        c = clerk("vampiro", "ghiaccio", suit="4a3a7a", tie=RED, right=(1.35, -1.2, 3.0, "presa"), left=(-1.55, -1.1, 1.5, "presa"), mouth="muso", open_=0.8, look=(-0.4, -1, 0.7), pupil=0.3, legs="piedi")
        block("crema", (0.0, c.front(0, c.ez - 0.35).y - 0.05, c.ez - 0.33), (0.24, 0.12, 0.13), flat(WHITE), n=2.4)
    umbrella((1.15, -0.9, 4.75), (0, -14, 0), "8a3ad0", 1.55)
    tube("manico", [(1.45, -1.3, 2.6, 0.07), (1.2, -0.95, 4.6, 0.07)], flat(WOOD), per=2)
    box("ventiquattrore", (1.15, 0.38, 0.85), flat("c8643c", coat=0.4), (-1.6, -1.35, 0.85), (0, 0, 10), bevel=0.08)
    tube("maniglia", [(-1.85, -1.35, 1.25, 0.06), (-1.6, -1.35, 1.48, 0.06), (-1.35, -1.35, 1.25, 0.06)], flat("7a3f28"))
    puff((-0.95, -1.0, 4.75), 0.42, "d8d0e8", seed=4)
    return view((0, 0, 3.0), 67)


def card_75():
    """Bronlauro il Timbratore: ha un debole per la pratica 114."""
    ufficio("notte", windows=(-2.4,), cabs=((3.5, 3),))
    yield
    with posed((-0.35, 0, 0.2)):
        ghost("rosa", h=3.9, w=1.25, right=(1.55, -1.5, 3.1, "presa"), left=(-0.9, -1.6, 1.8, "presa"), mouth="riso", open_=0.6, look=(-0.2, -1, -0.5))
    form((-0.9, -2.0, 1.55), (0, -8, 0), 1.35, lines=2, seal=None)
    heart((-0.75, -2.1, 1.35), 0.75, "ff3a5a")
    stamp((1.45, -1.8, 1.9), (0, 22, 0), 0.95, "ff5a8a", "8a3a6a", "ff3a5a")
    for x, z, s in ((1.55, 4.6, 0.7), (-1.75, 4.9, 0.95), (0.6, 5.5, 0.55), (-2.0, 3.5, 0.55)):
        heart((x, -1.0, z), s, "ff3a6a")
    return view((0, 0, 2.95), 70)


def card_76():
    """Cicgaldo del Numerino: sulla fila, tecnicamente, non c'è regolamento."""
    attesa("arancio", "004", seats=False, disp=None)
    for i, c in enumerate(("cielo", "menta", "lilla", "ottone", "rosa")):
        soul((-2.6 + i * 1.3, 0.4 + (i % 2) * 0.5, -0.1), c, 1.0, (0, -1, 1.2), 0.95, "oh" if i % 2 else "muso")
    yield
    with posed((0, -0.8, 4.2), (0, -14, 0), 1.0):
        bat("grafite", 1.0, 0.7, "riso", "8a5ae0", 1.12, look=(0.4, -1, -0.2), open_=0.6)
        numtag((0.05, -0.75, -1.75), "5", (0, 10, 0), 0.95)
    strokes((-1.2, -1.0, 3.2), (195, 215), 0.7, 1.4, "ffffff")
    return view((0, 0, 3.0), 67)


def card_77():
    """Plozzignac dell'Ufficio Reclami: un accompagnamento adeguato alla sua storia."""
    reclami("notte", pipes=False)
    yield
    ball("luce", (0, -0.3, 0.02), (2.6, 1.7, 0.03), flat("fff2b0", glow=1))
    c = clerk("diavolo", "bordeaux", suit="3f3a5a", tie="papillon", right=(1.25, -1.6, 2.1, "presa"), left=(-1.45, -1.3, 2.75, "presa"), mouth="muso", open_="dorme", legs="piedi")
    with posed((-0.75, -1.65, 2.3), (0, 62, 0), 1.0):
        wood = flat("d8743c", coat=0.8)
        ball("violino", (0, 0, 0.35), (0.5, 0.2, 0.42), wood)
        ball("violino", (0, 0, -0.3), (0.62, 0.22, 0.52), wood)
        tube("tastiera", [(0, -0.2, -0.3, 0.07), (0, -0.1, 1.75, 0.07)], flat(INK), per=2)
        for q in (-1, 1):
            tube("effe", [(q * 0.28, -0.22, -0.1, 0.03), (q * 0.22, -0.24, 0.2, 0.03)], flat(INK), per=2, seg=6)
    tube("archetto", [(1.35, -1.95, 2.25, 0.06), (-1.35, -2.05, 1.85, 0.05)], flat(WHITE), per=2)
    notes(((1.4, -1.0, 4.0, 12), (-2.0, -1.0, 4.5, -10), (0.9, -1.0, 5.2, -8)), "ffe04a")
    for q in (-1, 1):
        tube("lacrima", [(q * 0.55, -1.22, c.ez - 0.35, 0.05), (q * 0.62, -1.2, c.ez - 0.75, 0.13)], flat("8fe0ff", coat=0.9), per=3)
    soul((1.75, -1.6, -0.05), "cielo", 1.0, (-0.6, -1, 0.7), 0.6, "oh")
    return view((0, 0, 2.8), 70)


def card_78():
    """Sgrazzibrax il Timbratore: firma tutto. Non sa leggere, ma firma tutto."""
    ufficio("verde", windows=(2.4,), cabs=((-3.5, 2),))
    yield
    with posed((-0.2, 0.2, 0), (0, 0, 8), 1.12):
        dog("ottone", heads=((0, -0.75, 3.0),), moods=("lingua",), belly="fff1d2", open_=0.95, collar="4a90d9", look=(0.2, -1, 0))
    for x, y, z, a, c in ((1.55, -1.7, 0.06, 12, "e2283a"), (-1.7, -1.5, 0.06, -14, "2f6fe0"), (0.2, -2.3, 0.05, 4, "e2283a")):
        t = form((x, y, z), (-68, 0, a), 1.35, lines=1)
        for q, w in ((-0.2, 0.0), (0, 0.1), (0.2, 0.0)):
            ball("dito", (q, -0.05, 0.02 + w), (0.09, 0.03, 0.11), flat(c)).parent = t
        ball("cuscinetto", (0, -0.05, -0.24), (0.21, 0.03, 0.16), flat(c)).parent = t
    for q in (-0.2, 0, 0.2):
        ball("dito", (1.65 + q, 5.3, 3.4 if q else 3.5), (0.13, 0.05, 0.16), flat(RED))
    return view((0, 0, 2.45), 71)


def card_79():
    """Plobignac Mai in Ferie: per scappare è scappato. Fino al muro."""
    ufficio("rosa", windows=(2.6,), cabs=())
    yield
    with posed((0.35, -0.3, 0.1), (0, 16, -20), 0.95):
        c = clerk("teschio", suit="ff9a3a", shirt="fff04a", tie=None, right=(1.6, -1.1, 2.6, "presa"), left=(-1.35, -1.0, 2.6, "aperta"), legs="corsa", mouth="denti", open_=0.95, pupil=0.28, look=(-0.5, -1, 0))
        strawhat(c.top(0, -0.25), 0.95, (4, 8, 0))
    suitcase((1.75, -1.7, 1.3), (0, 14, 0), 0.75, "4a90d9")
    tube("filo", [(0.1, 0.2, 0.75, 0.09)] + [(-0.35 - i * 0.13, 0.1 + 0.16 * math.cos(i * 1.6), 0.95 + 0.2 * math.sin(i * 1.6), 0.08) for i in range(14)] + [(-2.4, -0.2, 1.4, 0.08)], flat(INK), per=5, seg=8)
    desk((-3.0, -0.2, 0), 2.3, 1.5, "8a5ac0", 1.4)
    phone((-2.25, -0.4, 1.5), size=0.85, down=False)
    strokes((0.1, -0.7, 0.9), (150, 180, 210), 0.3, 0.6, "fff04a")
    return view((-0.1, 0, 2.7), 67)


def card_80():
    """Bronzzitto dell'Ufficio Reclami: come, scusi? Più forte. Come?"""
    reclami("verde")
    yield
    with posed((-0.55, 0.2, 0), (0, 0, 10)):
        b, face = mob(4.7, 2.8, "patata", "ottone", "storti", "boh", (1.5, -1.5, 3.4, "presa", 0.6), (-1.7, -1.2, 1.6, "aperta"), belly="fff1d2", spots="mattone", head=("orecchie", "corno"), open_=0.75, look=(0.6, -1, -0.2), iris="3f8f5c")
    with posed((1.05, -1.5, 3.55), (0, 118, 10), 1.15):
        lathe("cornetto", [(0, -0.35), (0.12, -0.3), (0.14, 0.4), (0.3, 0.9), (0.72, 1.35), (0.86, 1.4), (0.8, 1.48), (0.25, 1.05), (0, 0.8)], flat("e8a83a", coat=0.9))
    soul((1.75, -1.7, 0), "cielo", 1.15, (-0.3, -1, 0.9), 0.35, "oh")
    waves((1.95, -2.0, 1.9), 88, 2, 0.12, 0.3, 0.6, "ffffff", 0.09)
    return view((0.1, 0, 2.75), 66)


def card_81():
    """Plozilla del Turno Eterno: al colloquio era sbarbato."""
    archivio("bordeaux", ladder=True)
    yield
    c = clerk("teschio", "osso", suit="3f6ad0", tie=None, right=(1.7, -1.7, 2.2, "presa"), left=(-1.7, -1.6, 2.0, "aperta"), legs=None, mouth="boh", open_=0.4, L=1.0, hs=1.05)
    white = flat("ffffff")
    ribs = [(0, 0), (-0.32, 0.12), (0.32, 0.12), (-0.62, 0.3), (0.62, 0.3)]
    for x, dz in ribs:
        tube("barba", [(x, -1.0, c.mz - 0.3 + dz, 0.3), (x * 1.2, -1.7, 1.65, 0.34), (x * 1.1 + 0.05, -2.45, 1.2, 0.32), (x * 1.0 + 0.3, -2.6, 0.5, 0.3), (x * 0.9 + 1.0, -2.8, 0.12, 0.24), (x * 0.5 + 2.1, -2.7, 0.15, 0.08)], white)
    for q in (-1, 1):
        tube("sopracciglia", [(q * 0.15, -1.2, c.ez + 0.42, 0.1), (q * 0.55, -1.2, c.ez + 0.55, 0.15), (q * 1.1, -1.05, c.ez + 0.3, 0.05)], white)
        tube("baffi", [(0, -1.2, c.mz + 0.25, 0.13), (q * 0.5, -1.25, c.mz + 0.15, 0.17), (q * 1.05, -1.1, c.mz + 0.35, 0.04)], white)
    desk((0, -1.6, 0), 5.0, 1.25, "6a4a90")
    candle((-1.6, -1.8, 1.25), 0.95)
    stamp((1.8, -1.9, 1.45), (0, 8, 0), 0.75)
    cobweb((1.0, -0.6, c.c.z + 0.7), 1.0)
    return view((0, 0, 2.7), 71)


def card_82():
    """Zumtolauro lo Stacanovista: assunto per sei posizioni. Uno stipendio."""
    ufficio("arancio", cabs=((-3.5, 2), (3.6, 3)), lampada=False)
    yield
    b, face = mob(4.6, 2.7, "fagiolo", "turchese", 3, "riso", None, None, belly=None, open_=0.85, spots="menta", legs=False, iris="ff8a3a",
                  more=((2.05, -1.2, 4.6, "presa", 0.56), (-2.05, -1.2, 4.6, "presa", 0.56), (2.3, -1.5, 3.0, "presa", 0.46), (-2.3, -1.5, 3.0, "presa", 0.46), (2.0, -1.9, 1.55, "presa", 0.36), (-2.0, -1.9, 1.55, "presa", 0.36)))
    pila(face.top(0, -0.1), 4, 0.95, seed=2)
    stamp((-2.05, -1.45, 4.55), (0, -10, 0), 0.72)
    mug((2.1, -1.5, 4.5), size=0.85, color="ffe04a")
    steam((2.1, -1.5, 5.4), 0.8, 2)
    handset((2.35, -1.8, 3.15), (0, 0, 180), 1.05, RED)
    form((-2.2, -1.95, 3.2), (0, -10, 0), 0.95, seal="ok")
    desk((0, -1.7, 0), 5.4, 1.15, "8c3f6a")
    typewriter((0, -2.0, 1.15), size=0.95, color="ffc93a", sheet=False)
    tube("penna", [(2.0, -2.2, 1.4, 0.09), (2.25, -2.2, 2.4, 0.09)], flat(RED, coat=0.6), per=2)
    lathe("lente", [(0.36, -0.06), (0.5, -0.06), (0.5, 0.06), (0.36, 0.06), (0.36, -0.06)], flat(GOLD, coat=0.8), (-2.1, -2.2, 2.35), (90, 0, 0))
    return view((0, 0, 3.25), 61)


def card_83():
    """Buzzignac dell'Ufficio Reclami: li prende tutti. Li digerisce anche."""
    reclami("rosa")
    yield
    red = "e8384a"
    monsters.COLORS["posta"] = (red, "8a1c42")
    with posed((0, 0.1, 0), (0, 0, 0), 1.0):
        beast([((0, 0, 2.5), (1.5, 1.0, 1.7), (0, 0, 0), 4, 6), ((0, 0, 3.9), (1.5, 1.0, 1.0), (0, 0, 0), 4, 2.6), ((-0.8, -0.5, 0.25), (0.5, 0.7, 0.28)), ((0.8, -0.5, 0.25), (0.5, 0.7, 0.28))],
              [[(-0.8, 0, 1.2, 0.3), (-0.8, -0.2, 0.35, 0.3)], [(0.8, 0, 1.2, 0.3), (0.8, -0.2, 0.35, 0.3)]], "posta", ((-0.62, 4.0, 0.5), (0.62, 4.0, 0.5)), ("grande", 0, 2.55, 1.15, 0.62),
              (((2.2, -1.5, 2.9), "presa", (1.45, 0, 2.6)), ((-2.15, -1.5, 3.4), "presa", (-1.45, 0, 2.6))), lambda p, n: "fff1d2" if 1.15 < p.z < 1.45 and abs(p.x) < 1.6 and p.y > -1.2 else None, open_=0.5, tilt=18, iris="ffb52e", shine=0.7)
        for i, (x, z, a, c) in enumerate(((-0.45, 2.45, -24, WHITE), (0.4, 2.35, 18, "ffe0a0"), (0.0, 2.75, 6, "bfe0f4"))):
            envelope((x, -1.3 - 0.06 * i, z), (0, a, 0), 0.72, c)
        for q in (-1, 1):
            tube("corno", [(q * 0.95, 0, 4.6, 0.3), (q * 1.4, 0, 5.1, 0.22), (q * 1.25, -0.1, 5.75, 0.02)], flat(CREAM, coat=0.4))
    envelope((2.3, -1.9, 3.3), (0, 16, 0), 0.9, "ffc4c8")
    envelope((-2.2, -1.9, 3.85), (0, -18, 0), 0.9)
    for x, z, a in ((-1.9, 0.35, 24), (1.9, 0.3, -20), (0.2, 0.15, 4)):
        envelope((x, -1.9, z), (-30, a, 0), 0.9, "ffe0a0")
    return view((0, 0, 2.95), 66)


def card_84():
    """Tatolauro Mai in Ferie: cartoline da qui. Il mare è un armadio."""
    ufficio("bordeaux", windows=(), cabs=((-3.5, 3), (3.6, 3)), lampada=False)
    beach((0, 3.2, 3.7), 1.75)
    yield
    for x in (-2.75, 2.75):
        tube("treppiede", [(x, 3.3, 0, 0.12), (x * 0.95, 3.3, 5.6, 0.1)], flat(WOOD), per=2)
    ball("sabbia", (0, 0.0, -0.1), (3.2, 1.9, 0.24), flat("ffe09a"))
    pat = lambda p, n: ("ff5a8a" if math.sin(p.x * 5.2 + math.sin(p.z * 3) * 1.4) * math.sin(p.z * 5.0) > 0.35 else "ffe04a") if p.z < 2.35 and p.z > 0.9 and abs(p.x) < 1.35 else None  # noqa: E731
    with posed((0, -0.4, 0.15), (0, -5, 0)):
        c = ghost("spettro", h=4.0, w=1.25, right=(1.65, -1.2, 3.6, "aperta"), left=(-1.6, -1.3, 2.2, "aperta"), mouth="riso", open_=0.9, pattern=pat)
        strawhat(c.top(0, -0.2), 1.0, (8, 8, 0), "ffd98a", "4ac0b8")
        box("macchina", (0.75, 0.35, 0.5), flat("4a4468", coat=0.5), (0, -1.45, 1.75), bevel=0.06)
        lathe("obiettivo", [(0, 0), (0.22, 0), (0.22, 0.22), (0, 0.22)], flat(STEEL, coat=0.8), (0, -1.6, 1.75), (90, 0, 0))
        tube("cinghia", [(-0.36, -1.4, 1.9, 0.05), (-0.8, -0.9, 2.6, 0.05)], flat(INK), per=2, seg=8)
        tube("cinghia", [(0.36, -1.4, 1.9, 0.05), (0.8, -0.9, 2.6, 0.05)], flat(INK), per=2, seg=8)
    tube("salvagente", [(1.6 + math.cos(i * math.tau / 12) * 0.55, -1.7, 0.6 + math.sin(i * math.tau / 12) * 0.55, 0.2) for i in range(13)], flat("ff8a3a", coat=0.6), per=4)
    return view((0, 0, 2.9), 65)


def card_85():
    """Sgraruldo il Raccomandato: i meriti li ha comprati in blocco."""
    direzione("verde")
    yield
    c = clerk("teschio", suit="8a3ad0", tie=None, shirt=None, right=(1.7, -1.1, 3.4, "aperta"), left=(-1.55, -1.3, 1.9, "presa"), legs="piedi", mouth="riso", open_=0.42, tilt=-14, tw=0.95)
    rng = random.Random(3)
    for i in range(16):
        a = i * math.tau / 16
        ball("pelliccia", (math.cos(a) * 1.05, math.sin(a) * 0.95 - 0.1, c.z0 - 0.15 + rng.uniform(-0.08, 0.08)), rng.uniform(0.36, 0.44), flat(("fff1f8", "ffd0e8")[i % 2]))
    for i, (x, z) in enumerate(((-0.5, 1.55), (0.0, 1.6), (0.5, 1.55), (-0.27, 1.05), (0.27, 1.05))):
        y = c.front(x, z).y - 0.06
        box("nastrino", (0.2, 0.06, 0.3), flat((RED, "4a90ff", "4fd08a", "ffe04a", "ff8a3a")[i]), (x, y, z + 0.2), bevel=0.01)
        lathe("medaglia", [(0, 0), (0.2, 0), (0.2, 0.08), (0, 0.1)], flat(GOLD, coat=0.9), (x, y, z - 0.06), (90, 0, 0), seg=20)
    tophat(c.top(0, -0.18), 0.95, (4, 10, 0), "3a2f6a", GOLD)
    tube("bastone", [(-1.6, -1.6, 0.05, 0.08), (-1.6, -1.6, 2.1, 0.08)], flat(INK, coat=0.6), per=2)
    ball("pomo", (-1.6, -1.6, 2.2), 0.24, flat(GOLD, coat=0.9))
    sparks((1.75, -1.4, 4.5), 0.5)
    return view((0, 0, 2.95), 68)


def card_86():
    """Rifognac Mai in Ferie: tra uno schedario e l'altro c'è un'isola."""
    ufficio("menta", windows=(0,), cabs=(), lampada=False)
    yield
    for x, c in ((-2.75, "ff8a5a"), (2.75, "8a6ad0")):
        cabinet((x, 0.2, 0), 4, c, 1.3)
    plantish = flat("3fae5c")
    for q in (-1, 1):
        for a in (20, 60, 100, 140):
            r = math.radians(a)
            tube("foglia", [(q * 2.5, 0.0, 4.7, 0.1), (q * 2.5 + math.cos(r) * 0.6, -0.1, 4.8 + math.sin(r) * 0.8, 0.2), (q * 2.5 + math.cos(r) * 1.25, -0.2, 4.7 + math.sin(r) * 0.8, 0.02)], plantish, squash=0.4)
    # l'amaca
    for i in range(9):
        y = -0.95 + i * 0.2
        d = 1.0 - abs(i - 4) * 0.13
        tube("amaca", [(-2.2, 0.0, 3.4, 0.05), (-1.2, y, 2.35 - 0.5 * d, 0.11), (0, y, 1.95 - 0.7 * d, 0.12), (1.2, y, 2.35 - 0.5 * d, 0.11), (2.2, 0.0, 3.4, 0.05)], flat((RED, WHITE)[i % 2]))
    with posed((-0.45, -0.7, 1.55), (0, 0, 0), 0.92):
        c = clerk("diavolo", "diavolo", suit="fff04a", shirt=None, tie=None, right=(1.75, -1.0, 1.9, "presa"), left=(-1.35, -0.6, 3.1, "aperta"), legs=((0.95, -0.9, 0.8), (1.6, -0.9, 0.75)), mouth="riso", open_=0.5, L=0.1, th=0.6, lean=-0.1, tail=False)
        shades((-0.1, c.c.y - 1.18, c.ez), 1.15)
        strawhat(c.top(0, -0.1), 0.62, (0, -8, 0))
    mug((1.3, -2.0, 3.05), size=0.62, color="4ac0ff", coffee="ff8ac0")
    umbrella((1.45, -2.0, 3.85), (0, 14, 0), "fff04a", 0.27)
    phone((0.0, -1.7, 0), size=1.0, down=True)
    strokes((0.0, -1.9, 0.6), (140, 160, 20, 40), 0.85, 1.25, "ffffff")
    return view((0, 0, 2.95), 62)


def card_87():
    """Frogazilla del Modulo B12: l'ha trovato. Prenderlo è un'altra pratica."""
    corridoio("ocra", "fff0b0", "3f8f8a")
    yield
    # il modulo che scappa
    with posed((1.0, -1.6, 0.1), (0, 12, -14), 0.78):
        beast([((0, 0, 2.2), (1.15, 0.17, 1.5), (0, 0, 0), 4, 9), ((-0.75, -0.6, 0.35), (0.3, 0.45, 0.2)), ((0.8, 0.2, 0.75), (0.3, 0.45, 0.2))],
              [[(-0.5, 0, 0.95, 0.15), (-0.7, -0.4, 0.4, 0.14)], [(0.5, 0, 0.95, 0.15), (0.75, 0.3, 0.8, 0.14)]], "panna", ((-0.45, 2.6, 0.4), (0.45, 2.6, 0.4)), ("grande", 0, 1.75, 0.55, 0.32),
              (((1.75, -0.7, 3.0), "aperta", (1.05, 0, 2.2), 0.9), ((-1.7, -0.7, 2.6), "aperta", (-1.05, 0, 2.2), 0.9)), lambda p, n: "4a90ff" if p.z > 3.35 and abs(p.y) < 0.4 and abs(p.x) < 1.2 else None, open_=0.98, pupil=0.28, look=(-0.4, -1, 0.3))
        for z, w in ((1.2, 1.5), (0.98, 1.1)):
            box("riga", (w, 0.05, 0.1), flat("8a86a8"), (0, -0.19, z), bevel=0.01)
    with posed((-1.0, 0.3, 0.4), (0, 12, -12), 0.92):
        clerk("diavolo", "viola", suit="ff7a3a", tie="ffe04a", right=(1.5, -0.6, 3.6, "presa"), left=(-1.4, -1.0, 2.0, "aperta"), legs="corsa", mouth="denti", open_=0.55, tilt=22, look=(0.6, -1, -0.2))
    tube("manico", [(0.1, -0.5, 3.0, 0.08), (0.85, -0.5, 5.2, 0.08)], flat(WOOD), per=2)
    tube("cerchio", [(1.35 + math.cos(i * math.tau / 16) * 0.8, -0.6, 5.35 + math.sin(i * math.tau / 16) * 0.55, 0.08) for i in range(17)], flat(GOLD, coat=0.7), per=3)
    for i in range(-3, 4):
        tube("rete", [(1.35 + i * 0.21, -0.5, 5.35, 0.03), (1.6 + i * 0.12, 0.2, 6.4 - abs(i) * 0.12, 0.03)], flat(WHITE), per=2, seg=6)
    puff((-1.6, -0.6, 0.3), 0.6, "ffe8c0", seed=3)
    return view((0, 0, 3.1), 65)


def card_88():
    """Cicccobrax lo Stacanovista: in cima ce l'ha fatta. Dietro ce n'è un'altra."""
    cielo("ff9a6a")
    ball("sole", (-3.0, 23, 9.6), 2.2, flat("fff0a0", glow=1))
    for x, n, y, s in ((-4.8, 14, 10, 1.5), (4.6, 20, 12, 1.7), (7.5, 12, 11, 1.6), (0.6, 9, 14, 1.6)):
        pila((x, y, -2), n, s, seed=n)
    for x, z, s in ((-3, 1.0, 1.7), (3.6, 1.6, 1.6)):
        cloud((x, 9, z), s, "ffe0d0")
    yield
    for x, y, n, i, r in ((-1.5, 0.2, 4, 1, 8), (1.5, 0.3, 4, 2, -6), (0, -0.3, 8, 3, 3), (-1.9, -1.1, 1, 4, -12), (1.8, -1.1, 2, 5, 14)):
        pila((x, y, -0.35), n, 1.2, seed=i, rot=(0, 0, r))
    with posed((0, -0.2, 2.25), (0, 0, 0), 0.78):
        c = clerk("diavolo", "lime", suit="d8344a", tie=WHITE, right=(1.3, -0.9, 3.9, "presa"), left=(-1.55, -0.9, 1.5, "aperta"), legs="largo", mouth="urlo", open_=0.75, look=(0.3, -1, 0.4))
        lathe("caschetto", [(1.0, -0.05), (0.95, 0.3), (0.55, 0.6), (0, 0.68)], flat("ffc93a", coat=0.6), c.top(0, -0.3))
    tube("asta", [(1.05, -1.1, 2.6, 0.07), (1.05, -1.1, 6.9, 0.07)], flat(STEEL, coat=0.8), per=2)
    form((1.62, -1.1, 6.35), (0, 0, 0), 0.95, "e2382e", w=1.1, h=0.85, lines=2)
    return view((0.1, 0, 3.45), 61)


def card_89():
    """Morbizilla del Modulo B12: niente trucco. Mancano solo le firme."""
    direzione("blu", carpet=False, portrait=False)
    ball("riflettore", (0, -0.2, 0.02), (2.9, 1.9, 0.03), flat("fff2b0", glow=1))
    yield
    with posed((-0.65, 0, 0.1), (0, 0, 8)):
        c = ghost("menta", h=3.9, w=1.2, right=(1.35, -1.4, 3.8, "aperta"), left=(-1.55, -1.1, 3.0, "presa"), mouth="riso", look=(0.7, -1, 0.3), open_=0.7, tie=None)
        for q in (-1, 1):
            tube("baffi", [(0, -1.12, c.mz + 0.22, 0.07), (q * 0.35, -1.12, c.mz + 0.16, 0.1), (q * 0.7, -1.0, c.mz + 0.42, 0.02)], flat(INK))
    cape((-0.65, 0.9, 2.9), (-0.65, 1.2, 0.3), "d8344a", 1.2)
    tube("bacchetta", [(-2.0, -1.4, 3.0, 0.08), (-2.25, -1.5, 4.3, 0.07)], flat(INK), per=2)
    ball("punta", (-2.27, -1.5, 4.35), 0.11, flat(WHITE, glow=1))
    sparks((-2.1, -1.5, 4.7), 0.55)
    # il cilindro da cui esce il modulo
    with posed((1.35, -1.4, 1.25), (180, 0, 0), 1.0):
        tophat((0, 0, 0), 1.05, color="4a3a7a")
    ribbon([(1.35, -1.5, 1.3), (1.2, -1.5, 2.2), (1.75, -1.5, 3.1), (1.2, -1.5, 4.1), (1.7, -1.5, 5.0), (1.1, -1.5, 5.8)], 0.42, WHITE, marks=11, mark="7fb0e0")
    tube("orecchio", [(1.0, -1.55, 1.25, 0.12), (0.9, -1.6, 1.8, 0.15), (0.75, -1.65, 2.2, 0.05)], flat("ffd0e0"))
    return view((0, 0, 2.95), 66)


def card_90():
    """Pattognac del Turno Eterno: corsa unica, tariffa notturna."""
    fiume("2a5a7a", "3f9aa8", dock=False)
    ball("luna", (2.8, 22, 11.0), 1.5, flat("fff0a0", glow=1))
    yield
    with posed((0, -0.3, 0), (0, -3, 0)):
        beast([((0, 0, 0.35), (2.7, 1.05, 0.62), (0, 0, 0), 4, 3.0, -0.1)], [[(-2.3, 0, 0.5, 0.45), (-2.75, 0, 1.2, 0.26), (-2.5, 0, 1.9, 0.12)], [(2.3, 0, 0.5, 0.45), (2.75, 0, 1.2, 0.26), (2.5, 0, 1.9, 0.12)]], "ottone", (), None, (), lambda p, n: "e2382e" if 0.42 < p.z < 0.62 and abs(p.x) < 2.7 else INK if n.z > 0.6 and p.z > 0.6 and abs(p.x) < 2.2 else None)
        for i, (x, col) in enumerate(((-1.55, "pesca"), (1.35, "rosa"), (0.35, "menta"))):
            soul((x + 0.3, -0.35 + 0.2 * (i % 2), 0.55), col, 0.95, (0.2 if i else 0.5, -1, 0.3), 0.6, ("muso", "oh", "muso")[i])
    with posed((-0.4, 0.5, 0.75), (0, 0, 8), 0.98):
        clerk("cappuccio", suit="6a4ad0", tie=None, right=(1.75, -0.9, 2.7, "presa"), left=(-1.55, -1.0, 2.3, "presa"), legs=None, mouth="oh", open_="dorme", L=0.75)
    tube("remo", [(1.35, -0.6, 5.6, 0.1), (1.55, -1.3, -0.4, 0.1)], flat("d89a5a"), per=2)
    lathe("lanterna", [(0, 0), (0.32, 0), (0.36, 0.6), (0, 0.8)], flat("fff2a0", glow=1), (-2.25, -0.6, 1.95))
    lathe("tettuccio", [(0.45, 0.6), (0, 0.95), (0, 0.6)], flat(GOLD, coat=0.6), (-2.25, -0.6, 1.95))
    zeds((0.7, -0.9, 4.9), 1.0)
    for x in (-2.0, 0.3, 2.1):
        ball("scia", (x, -1.6, -0.15), (0.8, 0.12, 0.05), flat("d8fff0", glow=1))
    return view((0, 0, 2.7), 62)


def rays(at, r=9, n=16, colors=("fff0b0", "ffd23a"), y=None):
    """I raggi a ventaglio dietro ai pezzi grossi."""
    x, y, z = at
    for i in range(n):
        bm = bmesh.new()
        a, b = (i - 0.5) * math.tau / n, (i + 0.5) * math.tau / n
        bm.faces.new([bm.verts.new((x, y, z)), bm.verts.new((x + math.cos(a) * r, y, z + math.sin(a) * r)), bm.verts.new((x + math.cos(b) * r, y, z + math.sin(b) * r))])
        k.link("raggio", k.mesh_of(bm), flat(colors[i % 2], glow=1))


def card_91():
    """Tagazilla del Modulo B12: il distruggidocumenti ha cominciato dalla copia. Poi la cravatta."""
    ufficio("verde", windows=(-2.4,), cabs=((3.5, 4),))
    yield
    t = empty((0.95, -1.3, 0), (0, 0, -6))
    box("cestone", (2.0, 1.3, 1.7), flat("4a5a8a", coat=0.3), (0, 0, 0.85), parent=t, bevel=0.08)
    box("oblo", (1.4, 0.1, 1.1), flat("c8e8f8", coat=0.6), (0, -0.64, 0.8), parent=t, bevel=0.05)
    box("testata", (2.3, 1.5, 0.7), flat("e2483c", coat=0.5), (0, 0, 2.0), parent=t, bevel=0.12)
    box("bocca", (1.7, 0.3, 0.1), flat(INK), (0, 0, 2.36), parent=t, bevel=0.02)
    for x in (0.55, 0.85):
        ball("spia", (x, -0.78, 2.05), 0.1, flat(("5af07a", "ffe04a")[x > 0.6], glow=1)).parent = t
    rng = random.Random(2)
    for i in range(16):
        box("truciolo", (0.09, 0.05, rng.uniform(0.5, 0.9)), flat(rng.choice((WHITE, "7fb0e0", "ffe04a"))), (rng.uniform(-0.6, 0.6), -0.7, rng.uniform(0.45, 0.95)), (0, rng.uniform(-60, 60), 0), parent=t, bevel=0.01)
    with posed((-0.85, 0.15, 0.25), (0, 12, 10), 1.0):
        clerk("diavolo", "turchese", suit="ffb03a", tie=None, right=(1.75, -1.1, 2.1, "aperta"), left=(-1.6, -1.0, 3.5, "aperta"), legs=((-1.1, 0.2, 0.6), (0.3, -0.2, 0.0)), mouth="urlo", open_=0.98, pupil=0.26, look=(0.5, -1, -0.4), hs=0.95)
    box("cravatta", (0.95, 0.12, 0.34), flat("8a4ad0"), (0.42, -1.6, 2.62), (0, 32, 0), bevel=0.04)
    form((1.45, -1.25, 2.7), (0, 0, 0), 0.8)
    strokes((1.0, -1.6, 2.4), (15, 40, 165), 1.1, 1.5, "fff04a")
    return view((0, 0, 2.75), 68)


def card_92():
    """Blatoffo il Raccomandato: gli straordinari li fa in ammollo."""
    direzione("viola", carpet=False)
    yield
    gold = flat(GOLD, coat=0.9)
    block("vasca", (0, -0.7, 1.05), (2.45, 1.25, 1.0), flat(WHITE, coat=0.8), n=3.4, taper=-0.12)
    tube("bordo", [(math.cos(i * math.tau / 24) * 2.55, -0.7 + math.sin(i * math.tau / 24) * 1.35, 1.95, 0.17) for i in range(25)], flat("ff9ac0", coat=0.7), per=3)
    for x in (-1.7, 1.7):
        ball("piede", (x, -1.4, 0.25), (0.32, 0.36, 0.3), gold)
    ball("monete", (0, -0.7, 1.8), (2.35, 1.2, 0.4), gold)
    rng = random.Random(4)
    for i in range(46):
        a, d = rng.uniform(0, math.tau), rng.uniform(0.2, 1) ** 0.5
        lathe("moneta", [(0, 0), (0.26, 0), (0.26, 0.08), (0, 0.08)], gold, (math.cos(a) * d * 2.2, -0.8 + math.sin(a) * d * 1.1, 2.2 - d * 0.25), (rng.uniform(-50, 50), rng.uniform(-50, 50), 0), seg=20)
    with posed((0, -0.2, 0.75)):
        c = clerk("diavolo", "rosa", suit=None, tie=None, right=(1.75, -1.1, 3.4, "aperta"), left=(-1.6, -1.3, 2.0, "presa"), legs=None, mouth="riso", open_=0.45, tilt=-14, iris="3f8f5c", tail=False)
        ball("cuffia", c.top(0, -0.25), (1.05, 0.95, 0.5), flat("4ac0ff", coat=0.5))
    lathe("spazzolone", [(0, 0), (0.12, 0), (0.12, 1.3), (0, 1.3)], flat(WOOD), (-1.6, -1.7, 2.3))
    ball("setole", (-1.6, -1.85, 3.75), (0.42, 0.3, 0.42), flat("ffe04a"))
    for x, z in ((1.8, 4.7), (2.1, 5.2), (-2.0, 5.0)):
        lathe("moneta", [(0, -0.04), (0.3, -0.04), (0.3, 0.04), (0, 0.04)], gold, (x, -1.2, z), (80, 20, 0), seg=24)
    coins(((2.1, -2.0, 0.02, 3), (-2.0, -2.1, 0.02, 2)))
    return view((0, 0, 2.95), 65)


def card_93():
    """Morccoffo lo Stacanovista: consegna espressa. Molto espressa."""
    corridoio("notte", "ffcf6a", "8a3a8a")
    yield
    with posed((0.1, 0, 0.75), (0, -18, -16), 0.95):
        swivel((0, 0.2, 0), size=1.05, color="ff5a5a", seat=0.8)
        with posed((0, -0.2, 0.55)):
            ghost("spettro", h=3.6, w=1.15, z=0.25, right=(1.55, -1.3, 1.9, "aperta"), left=(-1.6, -1.1, 3.1, "presa"), mouth="urlo", open_=0.95, pupil=0.3, look=(-0.3, -1, 0.1), tie="ff8a4a")
        with posed((1.25, 0.1, 1.2), (0, 112, 0)):
            lathe("estintore", [(0, -0.6), (0.4, -0.55), (0.42, 0.6), (0.2, 0.85), (0.15, 1.05), (0, 1.05)], flat("ff3a3a", coat=0.8))
            lathe("ugello", [(0, 1.0), (0.2, 1.0), (0.3, 1.35), (0, 1.35)], flat(INK))
    for x, z, s in ((2.0, 0.75, 0.8), (2.35, 0.35, 1.0), (1.6, 0.3, 0.7)):
        puff((x, -0.6, z), s, "ffffff", seed=int(z * 20))
    pila((-2.2, -1.0, 4.25), 3, 0.62, seed=4, rot=(0, -20, 0))
    for x, z, a in ((1.7, 4.5, 24), (1.1, 5.6, -14), (2.1, 3.3, 40)):
        form((x, -0.4, z), (0, a, 0), 0.7)
    strokes((0.6, -0.6, 1.6), (-28, -14), 1.7, 2.5, "ffffff")
    return view((0.05, 0, 3.0), 65)


def card_94():
    """Spenerello in Pausa Caffè: corto, macchiato, zero negativo."""
    room(*PAINT["notte"])
    box("finestra", (4.4, 0.1, 5.2), flat("5a3a9a", glow=1), (0, 5.45, 5.2), bevel=0.05)
    ball("luna", (0.4, 5.3, 5.6), (1.75, 0.1, 1.75), flat("fff0a0", glow=1))
    for x in (-2.75, 2.75):
        for i in range(4):
            tube("tenda", [(x + (i - 1.5) * 0.36, 5.1, 9.5, 0.25), (x * 1.06 + (i - 1.5) * 0.3, 5.1, 0.2, 0.28)], flat("d8344a"), per=3)
    yield
    clerk("vampiro", "lilla", suit="3a2f6a", tie="papillon", right=(1.3, -1.7, 2.75, "presa"), left=(-1.35, -1.6, 2.1, "aperta"), legs=None, mouth="riso", open_=0.4, tilt=-16, look=(0.5, -1, -0.1), iris="e2384a")
    for q in (-1, 1):
        wing([(q * 0.55, -0.35, 2.0), (q * 1.0, 0.1, 3.15), (q * 1.55, 0.35, 3.75), (q * 1.35, 0.3, 2.4), (q * 1.1, 0.0, 1.6)], "e2384a")
    mug((1.25, -2.05, 2.85), size=0.62, color=WHITE, coffee="c8283c")
    tube("mignolo", [(1.55, -1.85, 2.9, 0.1), (1.85, -1.9, 3.3, 0.08)], flat(monsters.COLORS["lilla"][0]), per=2)
    lathe("tavolino", [(0, 0), (1.0, 0), (0.25, 0.3), (0.25, 1.1), (2.1, 1.2), (2.1, 1.4), (0, 1.4)], flat("8a5ad0", coat=0.5), (0, -1.6, 0))
    lathe("piattino", [(0, 0), (0.5, 0), (0.62, 0.1), (0, 0.08)], flat(WHITE, coat=0.6), (0.9, -2.2, 1.4))
    candle((-0.9, -2.1, 1.4), 0.95)
    lathe("biscotto", [(0, -0.06), (0.3, -0.06), (0.3, 0.06), (0, 0.06)], flat("e0a050"), (0.1, -2.3, 1.48), seg=20)
    return view((0, 0, 2.85), 71)


def card_95():
    """Sgrarudorso il Raccomandato: è il gatto del capo. Adesso è il capo."""
    direzione("rosa")
    yield
    fur = "grafite"
    desk((0, -1.2, 0), 5.0, 1.3, "a8643c", 1.6)
    parts = [((0, 0, 2.25), (1.15, 0.9, 1.0)), ((0, -0.25, 3.75), (1.35, 1.0, 1.02), (0, 0, 0), 4, 2.3)]
    tubes = [[(q * 0.55, -0.4, 1.9, 0.38), (q * 0.6, -0.85, 1.55, 0.32)] for q in (-1, 1)]
    for q in (-1, 1):
        tubes.append([(q * 0.8, -0.1, 4.4, 0.42), (q * 1.0, -0.1, 4.95, 0.25), (q * 1.08, -0.1, 5.3, 0.04)])
    tubes.append([(0.8, 0.4, 1.6, 0.3), (1.9, 0.4, 1.7, 0.26), (2.2, 0.2, 2.6, 0.24), (1.85, 0.1, 3.3, 0.2)])
    s = beast(parts, tubes, fur, ((-0.56, 3.9, 0.46), (0.56, 3.9, 0.46)), ("sorriso", 0, 3.2, 0.42, 0.14), (((-1.75, -1.3, 2.0), "presa", (-0.9, -0.1, 2.5)),),
              lambda p, n: "fff1d2" if (p.x / 0.62) ** 2 + ((p.z - 2.15) / 0.75) ** 2 < 1 and n.y < -0.3 or p.z < 1.62 and p.y < -0.6 or (p.x / 0.62) ** 2 + ((p.z - 3.28) / 0.32) ** 2 < 1 and n.y < -0.3 else None, open_=0.42, tilt=-12, iris="ffd23a", pupil=0.3)
    n = s.front(0, 3.5, 0.02)
    ball("naso", n, (0.16, 0.1, 0.11), flat("ff7a9a", coat=0.6))
    for q in (-1, 1):
        for a in (-0.12, 0.12):
            tube("baffo", [(q * 0.7, -1.12, 3.3 + a * 0.5, 0.045), (q * 1.7, -1.3, 3.35 + a * 2.2, 0.035)], flat(WHITE), per=2, seg=6)
        tube("cornino", [(q * 0.35, -0.3, 4.65, 0.16), (q * 0.45, -0.35, 5.15, 0.02)], flat(RED, coat=0.5), per=2)
    necktie(s, 0, 2.85, 1.95, RED)
    stamp((-1.8, -1.8, 1.45), (0, -10, 0), 0.72)
    form((-0.1, -1.95, 1.33), (-80, 0, 6), 1.0)
    for q in (-0.16, 0, 0.16):
        ball("dito", (-0.1 + q, -2.35, 1.45), (0.08, 0.1, 0.03), flat("4a90d9"))
    with posed((1.65, -1.75, 1.32), (0, 0, 0), 0.8):
        lathe("ciotola", [(0, 0), (0.6, 0), (0.75, 0.42), (0.6, 0.42), (0, 0.25)], flat(GOLD, coat=0.8))
        for a in (0, 1.9, 3.9):
            ball("pesce", (math.cos(a) * 0.25, math.sin(a) * 0.2, 0.48), (0.3, 0.14, 0.14), flat("7fd0ff", coat=0.6), (0, a * 30, a * 40))
    return view((0, 0, 3.05), 67)


def card_96():
    """Gnombaldo del Turno Eterno: esce ogni ora. Solo dalla porticina, però."""
    room(*PAINT["rosa"])
    yield
    wood, _dark = flat("b8643c", coat=0.3), flat("7a3a34", coat=0.3)
    box("orologio", (3.6, 1.0, 4.0), wood, (0, 2.2, 3.4), bevel=0.08)
    for q in (-1, 1):
        box("tetto", (3.2, 1.6, 0.35), flat("d8344a", coat=0.3), (q * 1.15, 2.0, 6.05), (0, q * 40, 0), bevel=0.06)
    box("timpano", (1.9, 0.9, 1.6), wood, (0, 2.25, 5.5), (0, 45, 0), bevel=0.05)
    clock((0, 1.65, 2.55), 1.05, 12, 0)
    lathe("porta", [(0, 0), (0.85, 0), (0.85, 0.12), (0, 0.12)], flat(INK), (0, 1.72, 4.75), (90, 0, 0))
    for q in (-1, 1):
        box("anta", (0.85, 0.1, 1.5), flat("ffd23a", coat=0.4), (q * 1.35, 1.2, 4.75), (0, 0, q * 40), bevel=0.05)
    # la molla
    tube("molla", [(math.cos(i * 0.9) * 0.36 + 0.02 * i, 1.6 - i * 0.05, 4.7 - i * 0.012 + math.sin(i * 0.9) * 0.36, 0.08) for i in range(46)], flat(STEEL, coat=0.9), per=2, seg=8)
    with posed((0.75, -1.0, 2.15), (0, 10, 0), 0.8):
        clerk("diavolo", "diavolo", suit="4ac0b8", tie="papillon", right=(1.7, -0.9, 3.6, "aperta"), left=(-1.6, -0.9, 3.6, "aperta"), legs="salto", mouth="urlo", open_=0.95, pupil=0.34, tail=False, L=0.6, th=0.65)
    for x, z in ((-1.1, 0.35), (0.0, 0.8)):
        tube("catena", [(x, 1.9, 1.5, 0.07), (x, 1.9, z + 0.6, 0.07)], flat(GOLD, coat=0.8), per=2)
        tube("pigna", [(x, 1.9, z + 0.6, 0.2), (x, 1.9, z + 0.2, 0.32), (x, 1.9, z - 0.2, 0.08)], flat("8a4ad0", coat=0.4))
    strokes((0.8, -1.2, 5.2), (60, 90, 120), 1.0, 1.45, "fff04a")
    notes(((-1.8, 0.4, 5.6, -10), (2.0, -1.0, 6.2, 12)))
    return view((0.05, 0, 3.45), 62)


def card_97():
    """Gnogalauro del Turno Eterno: avanti, indietro. È già una carriera."""
    archivio("notte", ladder=False, seed=12)
    yield
    gold = flat(GOLD, coat=0.9)
    with posed((-1.55, -0.2, 9.5), (0, -14, 0)):
        tube("asta", [(0, 0, 0, 0.14), (0, 0, -7.5, 0.14)], gold, per=2)
        lathe("disco", [(0, -0.2), (1.7, -0.2), (1.85, 0), (1.7, 0.2), (0, 0.25)], gold, (0, 0, -8.1), (90, 0, 0))
        lathe("disco", [(0, 0), (1.25, 0), (1.25, 0.1), (0, 0.1)], flat("ff8a3a", coat=0.7), (0, -0.2, -8.1), (90, 0, 0))
        with posed((0.0, -0.7, -7.55), (0, 0, 0), 0.88):
            ghost("cielo", h=3.6, w=1.15, z=0.2, right=(0.35, -0.9, 4.1, "presa"), left=(-1.6, -1.1, 3.4, "aperta"), mouth="urlo", open_=0.95, pupil=0.3, look=(0.3, -1, -0.4), tail=False, tie="d8344a")
    for a0, r in ((-0.02, 6.6), (-0.04, 7.5), (-0.02, 8.4)):
        tube("scia", [(-1.55 + math.sin(q) * r, -0.8, 9.5 - math.cos(q) * r, 0.07) for q in (a0 - 0.12 + 0.02, a0 - 0.05, a0 + 0.02)], flat(WHITE, glow=1), seg=8)
    return view((0.2, 0, 3.0), 62)


def card_98():
    """Spetomino dello Sportello Chiuso: la chiave c'è. È dentro."""
    sportelli("rosa", ("chiuso", "chiuso", "chiuso"), None)
    yield
    # il lucchetto che lo incastra
    with posed((0, -0.7, 0.05), (0, 5, 0)):
        block("lucchetto", (0, 0, 1.15), (1.75, 0.6, 1.15), flat("ffc42e", coat=0.8), n=4.5)
        tube("arco", [(-1.15, 0, 2.0, 0.27), (-1.2, 0, 3.6, 0.27), (-0.75, 0, 4.7, 0.27), (0, 0, 5.05, 0.27), (0.75, 0, 4.7, 0.27), (1.2, 0, 3.6, 0.27), (1.15, 0, 2.0, 0.27)], flat("b8c4e0", coat=0.9))
        ball("toppa", (0, -0.62, 1.35), (0.32, 0.08, 0.32), flat(INK))
        box("toppa", (0.28, 0.1, 0.75), flat(INK), (0, -0.62, 0.95), bevel=0.04)
    with posed((0.05, -0.75, 1.9), (0, 5, 0), 0.72):
        ghost("menta", h=3.5, w=1.2, z=0.1, right=(1.75, -1.1, 1.0, "aperta"), left=(-1.75, -1.1, 1.0, "aperta"), mouth="muso", open_=0.95, pupil=0.32, look=(0.1, -1, -0.8))
    with posed((1.95, -1.7, 4.55), (0, 20, 0), 0.9):
        tube("chiave", [(math.cos(i * math.tau / 14) * 0.42, 0, 0.55 + math.sin(i * math.tau / 14) * 0.42, 0.12) for i in range(15)], flat(GOLD, coat=0.9), per=3)
        tube("canna", [(0, 0, 0.15, 0.12), (0, 0, -1.2, 0.12)], flat(GOLD, coat=0.9), per=2)
        for z in (-0.7, -1.1):
            box("dente", (0.45, 0.14, 0.2), flat(GOLD, coat=0.9), (0.25, 0, z), bevel=0.03)
    strokes((1.95, -1.6, 4.6), (100, 60, 20, 140, 180), 0.95, 1.3, "ffffff")
    return view((0.1, 0, 2.75), 67)


def card_99():
    """Tabrax il Timbratore: in guardia. Le due copie, prego."""
    direzione("verde", carpet=True, portrait=False)
    yield
    with posed((-0.5, -0.2, 0), (0, 10, 10)):
        c = clerk("teschio", suit="d8344a", tie=None, right=(1.75, -1.2, 2.9, "presa"), left=(-1.6, -0.6, 3.9, "aperta"), legs=((-1.15, 0.2, 0.14), (0.95, -0.5, 0.14)), mouth="riso", open_=0.55, tilt=16, look=(0.6, -1, 0))
        lathe("cappello", [(0, 0), (1.5, 0.12), (1.55, 0.22), (0.72, 0.14), (0.65, 0.55), (0, 0.6)], flat("4a3a9a", coat=0.2), c.top(0, -0.22), (4, -8, 0))
        k.feathers("piuma", [((0.55, 0.1, c.c.z + 1.0), (0.9, 0.1, 0.75 + i * 0.12), (0, -1, 0), 1.6 - i * 0.2, 0.28, lambda q: rgb("ffe04a")) for i in range(3)], k.skin("piuma"))
        for q in (-1, 1):
            tube("baffi", [(0, -1.3, c.mz + 0.32, 0.07), (q * 0.4, -1.3, c.mz + 0.25, 0.1), (q * 0.8, -1.15, c.mz + 0.55, 0.02)], flat(INK))
    cape((-0.9, 0.6, 2.5), (-2.2, 1.0, 0.6), "ffc93a", 1.3)
    with posed((1.55, -1.75, 3.05), (0, 36, 0), 1.0):
        lathe("guardia", [(0, 0), (0.42, 0), (0.42, 0.1), (0, 0.16)], flat(GOLD, coat=0.9))
        tube("lama", [(0, 0, 0, 0.09), (0, 0, 1.7, 0.08)], flat(STEEL, coat=0.9), per=2)
        stamp((0, 0, 2.3), (180, 0, 0), 0.62, "e2563a")
    for x, z, a in ((2.0, 5.6, 20), (-1.8, 5.5, -16), (1.95, 1.2, -30)):
        form((x, -0.8, z), (0, a, 0), 0.85, seal="croce")
    return view((0.05, 0, 2.95), 65)


def card_100():
    """Blaccognac dello Sportello Chiuso: nell'attesa, lo spettacolo delle undici."""
    room(*PAINT["notte"])
    yield
    box("teatrino", (6.5, 0.5, 2.0), flat("3f7ad0", coat=0.3), (0, -0.5, 1.0), bevel=0.05)
    for i in range(-2, 3):
        t = empty((i * 1.15, -0.78, 1.0), (0, 45, 0))
        box("rombo", (0.55, 0.06, 0.55), flat("ffd23a"), parent=t, bevel=0.02)
    box("mensola", (6.0, 1.0, 0.22), flat(GOLD, coat=0.6), (0, -0.7, 2.05), bevel=0.05)
    for q in (-1, 1):
        for i in range(4):
            tube("sipario", [(q * (2.7 - i * 0.28), -0.2, 7.2, 0.26), (q * (2.75 - i * 0.24), -0.2, 4.4, 0.24), (q * (2.95 - i * 0.12), -0.2, 2.2, 0.28)], flat("d8344a"))
    for i in range(-3, 4):
        ball("mantovana", (i * 0.95, -0.45, 6.75), (0.62, 0.4, 0.62), flat("d8344a"))
        ball("nappa", (i * 0.95, -0.7, 6.15), 0.14, flat(GOLD, coat=0.8))
    with posed((0, 0.6, 1.05), (0, 0, 0)):
        clerk("diavolo", "viola", suit="ff8a3a", tie="papillon", right=(1.6, -1.5, 3.1, "presa"), left=(-1.6, -1.5, 2.9, "presa"), legs=None, mouth="riso", open_=0.8, look=(0.5, -1, 0), tail=False)
    for x, z, col, look in ((1.6, 3.95, "lime", -0.7), (-1.6, 3.75, "rosa", 0.7)):
        with posed((x, -1.25, z), (0, -8 if x > 0 else 8, 0), 0.6):
            beast([((0, 0, 0.8), (0.85, 0.75, 0.75)), ((0, -0.35, 0.35), (0.7, 0.65, 0.38))], [[(0, 0, 0.6, 0.62), (0, 0, -1.2, 0.66)]], col, ((-0.35, -0.55, 1.35, 0.3, 0.95), (0.35, -0.55, 1.35, 0.3, 0.95)), ("grande", 0, 0.5, 0.5, 0.3), (), lambda p, n: WHITE if -0.75 < p.z < -0.5 or -1.2 < p.z < -0.98 else None, look=(look, -1, 0))
            tube("ciuffo", [(0, 0, 1.45, 0.16), (0.1, 0, 2.0, 0.03)], flat(RED), per=2) if x > 0 else heart((0.45, -0.3, 1.75), 0.55, RED)
    for x, col in ((-1.4, "cielo"), (0.0, "ottone"), (1.4, "menta")):
        soul((x, -2.4, -0.4), col, 0.95, (0, -0.75, 1), 0.98, "oh")
    return view((0, 0, 3.15), 65)


def card_101():
    """Spegnac lo Stacanovista: tre teste, tre uffici, una sola busta paga."""
    ufficio("ocra", windows=(-2.6, 2.6), cabs=((-3.6, 3), (3.7, 2)), lampada=False)
    yield
    with posed((0, 0.4, 0.15), (0, 0, 0), 1.08):
        dog("blu", heads=((-1.45, -0.5, 3.2), (0, -0.7, 4.0), (1.45, -0.5, 3.2)), moods=("denti", None, "lingua"), belly="ffe8c8", collar=RED, open_=0.75)
    desk((0, -1.9, 0), 5.4, 1.2, "8a3f5a")
    # la prima telefona, la seconda timbra, la terza beve
    cuffie((-1.56, -0.2, 4.35), 0.72, wide=1.15, drop=0.85)
    tube("manico", [(0, -1.65, 3.85, 0.13), (0, -1.75, 3.3, 0.13)], flat(WOOD, coat=0.5), per=2)
    stamp((0, -1.75, 2.75), (0, 0, 0), 0.72, "b8433c")
    mug((1.6, -2.1, 1.2), size=1.1, color="ff6a8a")
    steam((1.55, -2.1, 2.4), 0.7, 2)
    form((0, -2.1, 1.25), (-68, 0, 0), 1.0, seal="ok")
    phone((-1.6, -2.0, 1.2), size=0.95, color="ffd23a")
    shades((0, -1.35, 4.62), 0.8)
    return view((0, 0, 2.95), 63)


def card_102():
    """Spetognac Mai in Ferie: smart working. Lo smart è l'ombrellone."""
    lava("ffb0c0", "ffd98a", "c8506a")
    yield
    umbrella((-1.55, 0.5, 4.75), (0, -14, 0), "4a90ff", 1.75)
    tube("palo", [(-1.2, 0.5, 0, 0.1), (-1.5, 0.5, 4.6, 0.1)], flat(WHITE), per=2)
    for y in (0.7, -0.5):
        for x in (-1.15, 1.15):
            tube("legno", [(x, y, 0, 0.09), (x, -y * 0.8, 1.2, 0.09)], flat(WOOD), per=2)
    box("telo", (2.5, 1.9, 0.14), flat("4ae0b0"), (0, 0, 0.95), (8, 0, 0), bevel=0.04)
    box("telo", (2.5, 0.14, 2.6), flat("4ae0b0"), (0, 0.95, 2.1), (-16, 0, 0), bevel=0.04)
    with posed((0, -0.1, 0.35)):
        c = clerk("mummia", "pesca", suit=None, tie=None, right=(1.65, -1.2, 3.4, "aperta"), left=(-0.75, -1.7, 1.75, "aperta"), legs="seduto", mouth="riso", open_=0.9, L=0.75)
        shades((0, c.c.y - 1.22, c.ez + 0.05), 1.05)
    computer((-0.2, -2.05, 0.75), (-8, 0, 6), 0.62, "8af0c0", "ok")
    mug((1.8, -1.7, 3.3), size=0.75, color="ff5a8a", coffee="ffd23a")
    umbrella((1.95, -1.7, 4.3), (0, 14, 0), "ffe04a", 0.3)
    pila((1.75, -1.6, 0), 4, 0.85, seed=6)
    ball("stella", (-2.2, -1.9, 0.1), (0.3, 0.3, 0.1), flat("ff7a4a"))
    return view((0.05, 0, 2.85), 65)


def card_103():
    """Ploruffo in Pausa Caffè: l'onda delle dieci e trenta."""
    cielo("ffe0a0")
    ball("sole", (3.2, 23, 11.0), 1.9, flat("ff9a5a", glow=1))
    yield
    brown, light, foam = flat("7a4028", coat=0.6), flat("a8643c", coat=0.6), flat("fff1d8")
    box("mare", (40, 20, 1.2), brown, (0, 6, -0.7), bevel=0.05)
    # l'onda che si arriccia
    for i, (m, dx) in enumerate(((brown, 0), (light, 0.45), (brown, 0.85))):
        tube("onda", [(-3.6 + dx, 1.6 - i * 0.35, -0.6, 1.7 - i * 0.3), (-3.0 + dx, 1.6 - i * 0.35, 2.6, 1.35 - i * 0.28), (-2.0 + dx, 1.5 - i * 0.35, 5.0, 0.95 - i * 0.2), (-0.4 + dx, 1.4 - i * 0.35, 6.3, 0.6 - i * 0.12), (1.0 + dx * 0.4, 1.2 - i * 0.35, 5.9, 0.2)], m)
    rng = random.Random(5)
    for x, z, r in ((1.2, 5.9, 0.5), (0.6, 6.45, 0.6), (-0.3, 6.8, 0.55), (-1.3, 6.4, 0.5), (-2.2, 5.7, 0.45), (1.75, 5.35, 0.35)):
        ball("schiuma", (x, 0.6, z), r, foam)
    for i in range(12):
        ball("schiuma", (-3.0 + i * 0.55, -1.2 + rng.uniform(-0.3, 0.3), 0.05 + rng.uniform(-0.1, 0.25)), rng.uniform(0.3, 0.5), foam)
    with posed((0.35, -0.6, 0.55), (0, 14, 0)):
        o = lathe("biscotto", [(0, -0.13), (1.9, -0.13), (1.95, 0), (1.9, 0.13), (0, 0.13)], flat("eab060", coat=0.2), (0, 0, 0.3), (12, 0, 0))
        o.scale.y = 0.5
        for a in range(7):
            ball("goccia", (math.cos(a * 0.9) * 1.4, -0.35 + math.sin(a * 0.9) * 0.6, 0.42), (0.17, 0.14, 0.08), flat("5a2f20"))
        with posed((0, 0.05, 0.4), (0, -8, 0), 0.92):
            clerk("diavolo", "diavolo", suit="4ac0ff", shirt=None, tie=None, right=(1.8, -0.9, 3.3, "aperta"), left=(-1.8, -0.9, 2.9, "aperta"), legs="largo", mouth="urlo", open_=0.8, look=(0.3, -1, 0), iris="3fae5c")
    for x, z in ((2.1, 1.6), (2.4, 2.5), (-1.9, 1.7)):
        ball("schizzo", (x, -1.0, z), 0.17, brown)
    return view((0, 0, 3.1), 62)


def card_104():
    """Zumpone del Modulo B12: allegati compresi, è lungo un chilometro."""
    archivio("notte", ladder=False, seed=15)
    yield
    path = [(2.6, 0.4, 0.4), (1.2, -0.4, 0.75), (-1.0, -0.6, 0.9), (-2.1, 0.2, 2.1), (-1.0, 0.7, 3.3), (1.2, 0.6, 3.2), (2.0, 0.2, 4.3), (1.2, -0.3, 5.2), (0.2, -0.6, 5.0)]
    ribbon(path, 0.62, WHITE, marks=26, mark="7f7aa8")
    c = [V(p[:3]) for p in k.curve([(*p, 0) for p in path], 8)]
    for i in range(3, len(c) - 6, 5):
        d = (c[i + 1] - c[i - 1]).cross(V((0, 1, 0))).normalized()
        up = d if d.z > 0 else -d
        tube("cresta", [(*(c[i] + up * 0.55), 0.2), (*(c[i] + up * 1.0), 0.02)], flat("e2483c", coat=0.3), per=2, seg=8)
    with posed((-0.15, -1.3, 3.55), (0, 0, 8), 0.95):
        beast([((0, 0, 1.15), (1.45, 0.95, 0.85), (0, 0, 0), 4, 3.4), ((0, -0.45, 0.45), (1.15, 0.9, 0.42), (0, 0, 0), 4, 3.2)], [], "panna", ((-0.72, 1.5, 0.45), (0.72, 1.5, 0.45)), ("grande", 0, 0.55, 0.95, 0.32), (),
              lambda p, n: "4a90ff" if p.z > 1.75 else None, open_=0.45, tilt=24, iris="e2384a", shine=0.1)
        for q in (-1, 1):
            tube("corno", [(q * 0.7, 0.1, 1.8, 0.24), (q * 1.25, 0.2, 2.35, 0.18), (q * 1.15, 0.2, 3.0, 0.03)], flat(GOLD, coat=0.7))
            tube("baffo", [(q * 0.8, -1.2, 0.75, 0.1), (q * 1.7, -1.4, 0.95, 0.09), (q * 2.1, -1.4, 0.35, 0.03)], flat("e2483c"))
            ball("narice", (q * 0.25, -1.36, 0.98), (0.12, 0.08, 0.09), flat("5a4a7a"))
    soul((1.75, -2.0, -0.2), "pesca", 1.15, (-0.5, -1, 1.0), 0.98, "oh", dot=0.3)
    for x, z in ((-1.95, 3.6), (-2.3, 4.2)):
        puff((x, -1.3, z), 0.45, "ffd0a0", seed=int(z * 10))
    return view((0, 0, 3.2), 62)


def card_105():
    """Grugaldo il Timbratore: dove passa lui, è tutto vistato."""
    cielo("ffc8a0")
    box("terra", (60, 60, 0.2), flat("f4ead8"), (0, 10, -0.1), bevel=0.01)
    for i in range(7):
        x, y = -7 + i * 2.3, 15 + (i % 2) * 2
        cabinet((x, y, 0), 3 + i % 3, ("7fb0d8", "e88a7a", "ffd27a")[i % 3], 2.0)
    for x, y, s in ((-2.2, 2.5, 1.0), (1.6, 4.5, 1.0), (-1.8, 7.0, 1.0), (1.2, 9.5, 1.0), (2.3, -1.9, 0.9)):
        stampmark((x, y, 0.03), s, "ok", rot=(-90, 0, 0))
    yield
    with posed((0, 0, 1.5), (0, -5, 0)):
        b, face = mob(4.2, 3.0, "pera", "pesca", 3, "denti", (2.1, -1.2, 3.1, "aperta"), (-2.1, -1.2, 2.5, "aperta"), belly="fff1d2", legs=False, open_=0.6, iris="4a7ae0", head=("corna",), spots="mattone")
    for x, z in ((-0.8, 0.0), (0.95, 0.85)):
        stamp((x, -0.35, z), (0, 8 if z else 0, 0), 1.05, "f4b08a", "6a4468")
    soul((2.0, -1.7, 0.0), "cielo", 0.85, (-0.3, -1, 1.2), 0.98, "oh", dot=0.28)
    return view((0, 0, 3.3), 61)


def card_106():
    """Blazzirello il Raccomandato: paracadute d'oro, atterraggio sulla poltrona."""
    cielo("7ac8ff")
    for x, z, s in ((-4.5, 4.0, 1.8), (4.8, 7.0, 1.7), (-4.0, 13.0, 1.4)):
        cloud((x, 20, z), s)
    yield
    gold = flat(GOLD, coat=0.8)
    for i in range(12):
        a, b = i * math.tau / 12, (i + 1) * math.tau / 12
        bm = bmesh.new()
        prof = [(0.15, 2.0), (1.1, 1.8), (2.0, 1.25), (2.5, 0.45), (2.55, 0.1)]
        prev = None
        for r, z in prof:
            pair = [bm.verts.new((math.cos(q) * r, math.sin(q) * r * 0.8, z)) for q in (a, b)]
            if prev:
                bm.faces.new((prev[0], prev[1], pair[1], pair[0]))
            prev = pair
        o = k.link("spicchio", k.mesh_of(bm), (gold, flat("fff1d2"))[i % 2])
        o.location = (0, 0, 5.15)
        o.modifiers.new("s", "SOLIDIFY").thickness = 0.08
    for x, y in ((-2.45, 0), (-1.4, -1.75), (1.4, -1.75), (2.45, 0)):
        tube("fune", [(x, y, 5.25, 0.05), (0.75 if x > 0 else -0.75, -0.2, 3.0, 0.05)], flat(WHITE), per=2, seg=6)
    with posed((0, -0.3, 0.75), (0, 5, 0), 0.92):
        c = ghost("spettro", h=3.7, w=1.2, z=0.5, right=(1.65, -1.2, 3.5, "aperta"), left=(-1.65, -1.2, 2.6, "presa"), mouth="riso", open_=0.45, tilt=-14, tie="d8344a", look=(0.2, -1, -0.2))
        shades((0, -1.12, c.ez + 0.02), 0.9)
        box("ventiquattrore", (1.15, 0.36, 0.85), flat(GOLD, coat=0.8), (-1.7, -1.45, 2.0), (0, -8, 0), bevel=0.08)
    swivel((0.2, 0.2, -0.85), size=1.25, color="d8344a", seat=0.75)
    for x, z in ((-1.9, 1.0), (2.0, 0.6), (1.9, 1.9)):
        form((x, -1.0, z), (0, x * 14, 0), 0.6, "f7c23a", "fff4c0")
    return view((0, 0, 3.75), 58)


def card_107():
    """Speccomino Mai in Ferie: la crociera è una trasferta. La nave è la domanda di ferie."""
    fiume("3a5a9a", "ff8a3a", dock=False)
    yield
    paper, dark = flat(WHITE), flat("c0ccec")

    def fold(pts, m):
        bm = bmesh.new()
        bm.faces.new([bm.verts.new(p) for p in pts])
        o = k.link("piega", k.mesh_of(bm), m)
        o.data.shade_flat()
        o.modifiers.new("s", "SOLIDIFY").thickness = 0.06
    with posed((0, -0.3, 0.0), (0, -6, 0)):
        fold([(-2.7, -0.3, 1.75), (2.7, -0.3, 1.75), (1.6, -0.9, -0.5), (-1.6, -0.9, -0.5)], paper)
        fold([(-2.7, 0.6, 1.75), (2.7, 0.6, 1.75), (1.6, 0.9, -0.5), (-1.6, 0.9, -0.5)], dark)
        fold([(-0.0, -1.0, 1.0), (2.7, -0.35, 1.8), (1.6, -0.95, -0.5), (0.0, -1.0, -0.5)], dark)
        box("intestazione", (1.9, 0.08, 0.26), flat("4a90ff"), (-0.9, -0.72, 1.25), (-14, 0, 0), bevel=0.02)
        for i, w in enumerate((1.6, 1.2)):
            box("riga", (w, 0.08, 0.13), flat("8a86a8"), (-0.9 - 0.1 * i, -0.82, 0.8 - i * 0.32), (-14, 0, 0), bevel=0.01)
        with posed((-0.5, 0.15, 0.95), (0, 0, 10), 0.92):
            c = clerk("teschio", suit=WHITE, shirt=None, tie="3f5ad0", right=(1.55, -1.1, 3.55, "aperta"), left=(-1.5, -1.0, 2.0, "aperta"), legs=None, mouth="riso", open_=0.75, look=(0.5, -1, 0.2))
            lathe("berretto", [(0, 0), (0.98, 0), (1.0, 0.3), (1.35, 0.55), (1.0, 0.8), (0, 0.85)], flat(WHITE, coat=0.2), c.top(0, -0.3), (6, -6, 0))
            lathe("fascia", [(0.98, 0.02), (1.05, 0.02), (1.05, 0.28), (0.98, 0.28)], flat("3f5ad0"), c.top(0, -0.3), (6, -6, 0))
            ball("visiera", c.top(0, -0.27) + V((0, -0.95, 0)), (0.7, 0.42, 0.08), flat(INK, coat=0.6), (12, 0, 0))
            ball("ancora", c.top(0, 0.12) + V((0, -1.18, 0)), (0.18, 0.08, 0.18), flat(GOLD, coat=0.9))
        tube("albero", [(1.45, 0.3, 0.6, 0.1), (1.45, 0.3, 5.9, 0.08)], flat(WOOD), per=2)
        fold([(1.55, 0.2, 5.7), (1.55, 0.2, 2.4), (2.75, 0.1, 2.6)], flat("ffd23a"))
    for x, y in ((-2.4, -1.6), (-1.0, -1.9), (0.6, -1.95), (2.2, -1.6)):
        ball("onda", (x, y, -0.25), (0.8, 0.3, 0.25), flat("ffd23a", glow=1))
    flame((-2.4, -1.4, -0.1), size=0.42)
    flame((2.5, -1.7, -0.1), size=0.5)
    return view((0, 0, 2.95), 62)


def card_108():
    """Bulanocchio il Raccomandato: impiegato del mese. Di tutti i mesi."""
    direzione("bordeaux", portrait=False)
    yield
    rays((0, 5.2, 4.0), 12, 16, ("d8607a", "c84a66"))
    box("piedistallo", (2.6, 1.8, 0.9), flat(WHITE, coat=0.5), (0.75, 0.9, 0.45), bevel=0.08)
    box("piedistallo", (2.2, 1.5, 0.5), flat("e8dcf0", coat=0.5), (0.75, 0.9, 1.15), bevel=0.06)
    box("targhetta", (1.2, 0.1, 0.36), flat(GOLD, coat=0.8), (0.75, -0.03, 0.5), bevel=0.03)
    pose = dict(right=(1.45, -1.0, 4.2, "punta"), left=(-1.4, -1.0, 1.75, "presa"), mouth="riso", open_=0.45, tilt=-14)
    with posed((0.75, 0.9, 1.4), (0, 0, 0), 0.92):
        c = clerk("diavolo", "oro", suit=None, tie=None, shine=0.85, iris="c8842a", tail=False, **pose)
    with posed((-1.15, -1.5, 0), (0, 0, 6), 0.62):
        c = clerk("diavolo", "turchese", suit="4a3ad0", tie="papillon", **pose)
        crown(c.top(0, -0.1), (0, 8, 0), 0.75)
    sparks((2.05, -0.6, 5.3), 0.5)
    sparks((-0.45, -0.4, 5.0), 0.4, seed=5)
    for i, (x, y) in enumerate(((1.85, -1.7),)):
        soul((x, y, 0), ("cielo", "lilla")[i], 0.8, (-0.4, -1, 0.9), 0.5, "muso")
    return view((0, 0, 3.05), 64)


def card_109():
    """Plonocchio dello Sportello Chiuso: chiude quando gli pare. Con lui dietro e tu davanti."""
    room(*PAINT["notte"])
    for x in (-3.1, 3.1):
        window((x, 5.4, 2.4), 1.8, 2.4)
    yield
    monsters.COLORS["sportello"] = ("ffb84a", "a8482a")
    beast([((0, 0, 2.7), (2.05, 0.9, 2.5), (0, 0, 0), 4, 7), ((0, 0, 5.2), (2.2, 1.0, 0.42), (0, 0, 0), 4, 5), ((-1.1, -0.7, 0.25), (0.6, 0.8, 0.3)), ((1.1, -0.7, 0.25), (0.6, 0.8, 0.3))], [],
          "sportello", ((-0.85, 4.25, 0.56), (0.85, 4.25, 0.56)), ("grande", 0, 2.2, 1.55, 0.92), (((2.55, -1.7, 3.3), "aperta", (1.95, 0, 2.9), 1.25), ((-2.55, -1.7, 2.6), "aperta", (-1.95, 0, 2.9), 1.25)),
          lambda p, n: "8a3ad0" if p.z > 4.95 or p.z < 0.75 and p.y > -1.0 and p.z > 0.55 else None, open_=0.5, tilt=22, iris="e2384a", shine=0.6)
    # la serranda fa da palpebra alla bocca
    for i in range(3):
        box("stecca", (3.0 - i * 0.05, 0.16, 0.24), flat("a8b4d4", coat=0.5), (0, -1.02, 3.28 - i * 0.25), bevel=0.05)
    box("banco", (3.7, 1.1, 0.26), flat(WOOD, coat=0.5), (0, -1.15, 1.12), bevel=0.06)
    ball("campanello", (1.2, -1.45, 1.35), (0.32, 0.32, 0.24), flat(GOLD, coat=0.9))
    ball("pulsante", (1.2, -1.45, 1.62), 0.08, flat(INK))
    soul((-0.35, -1.45, 1.2), "cielo", 0.62, (0.2, -1, 0.9), 0.98, "oh", dot=0.26)
    for q in (-1, 1):
        tube("corno", [(q * 1.4, 0, 5.4, 0.34), (q * 2.0, 0, 5.95, 0.25), (q * 1.85, -0.1, 6.7, 0.03)], flat(CREAM, coat=0.5))
    display((0, -0.9, 5.45), "000", 0.55)
    return view((0, 0, 3.25), 61)


def card_110():
    """Tabizilla il Timbratore: seimila pratiche l'ora. Lette, nessuna."""
    room(*PAINT["arancio"])
    for x in (-3.0, 3.0):
        lathe("ingranaggio", [(0, 0), (1.5, 0), (1.5, 0.3), (0, 0.3)], flat("ffc93a", coat=0.5), (x, 5.4, 5.6), (90, 0, 0))
        for i in range(10):
            a = i * math.tau / 10
            box("dente", (0.5, 0.3, 0.5), flat("ffc93a", coat=0.5), (x + math.cos(a) * 1.6, 5.25, 5.6 + math.sin(a) * 1.6), (0, -math.degrees(a), 0), bevel=0.04)
        lathe("mozzo", [(0, 0), (0.5, 0), (0.5, 0.4), (0, 0.4)], flat("a8482a"), (x, 5.4, 5.6), (90, 0, 0))
    yield
    b, face = mob(5.0, 2.7, "torre", "malva", 4, "urlo", None, None, belly=None, legs=False, open_=0.9, pupil=0.32, spots="viola", iris="ffb52e", mouth_h=0.42, mouth_w=0.6,
                  more=((2.1, -1.0, 5.3, "presa", 0.6), (-2.1, -1.0, 5.3, "presa", 0.6), (2.35, -1.4, 3.7, "presa", 0.5), (-2.35, -1.4, 3.7, "presa", 0.5), (1.55, -1.9, 2.45, "presa", 0.4), (-1.55, -1.9, 2.45, "presa", 0.4)))
    for i, (x, z, a) in enumerate(((2.1, 4.75, 8), (-2.1, 4.75, -8), (2.4, 3.0, 6), (-2.4, 3.0, -6), (1.5, 1.72, 0), (-1.5, 1.72, 0))):
        stamp((x, -1.7 - 0.1 * (i // 2), z), (0, a, 0), 0.72, ("ffe04a", "4a90ff", "4fd08a", "ff8a3a", "8a4ad0", "ff5a5a")[i])
    # il nastro trasportatore
    box("nastro", (9, 1.5, 0.3), flat("4a4468"), (0, -1.9, 1.2), bevel=0.12)
    for i in range(-4, 5):
        lathe("rullo", [(0, 0), (0.24, 0), (0.24, 0.12), (0, 0.12)], flat(STEEL, coat=0.7), (i * 0.75, -2.62, 1.1), (90, 0, 0))
    box("base", (9, 1.2, 1.0), flat("8c3440"), (0, -1.8, 0.5), bevel=0.05)
    for x in (-2.0, 0, 2.0):
        form((x, -2.1, 1.42), (-66, 0, 4 * x), 1.0, seal="croce")
    for x, z in ((-1.5, 1.6), (1.5, 1.6)):
        strokes((x, -2.6, z), (200, -20), 0.65, 1.0, "fff04a")
    return view((0, 0, 3.4), 61)


def card_111():
    """Patgarello in Pausa Caffè: la macchinetta è lui. Resto non ne dà."""
    pausa("menta", mach=None, neon=False)
    yield
    monsters.COLORS["caffettiere"] = ("e8485a", "7a1c48")
    beast([((0, 0, 2.6), (1.55, 0.95, 2.1), (0, 0, 0), 4, 5), ((-0.8, -0.5, 0.25), (0.52, 0.75, 0.28)), ((0.8, -0.5, 0.25), (0.52, 0.75, 0.28))], [[(q * 0.8, 0, 0.9, 0.32), (q * 0.8, -0.2, 0.35, 0.3)] for q in (-1, 1)], "caffettiere",
          ((-0.62, 4.0, 0.46), (0.62, 4.0, 0.46)), ("grande", 0, 3.05, 0.95, 0.34), (((2.3, -1.5, 4.3), "presa", (1.5, 0, 3.0)), ((-2.3, -1.5, 4.3), "presa", (-1.5, 0, 3.0)), ((2.3, -1.6, 2.4), "presa", (1.5, 0, 2.2)), ((-2.3, -1.6, 2.4), "presa", (-1.5, 0, 2.2))), None, open_=0.75, iris="ffb52e", shine=0.7)
    box("vano", (1.75, 0.12, 1.35), flat("3a2240"), (0, -0.98, 1.6), bevel=0.08)
    box("griglia", (1.9, 0.7, 0.14), flat(STEEL, coat=0.7), (0, -1.15, 0.92), bevel=0.03)
    mug((-0.05, -1.25, 0.98), size=0.68, color=WHITE)
    tube("getto", [(-0.05, -1.25, 2.25, 0.08), (-0.05, -1.25, 1.55, 0.08)], flat("5a3020"), per=2)
    lathe("campana", [(0, 0), (0.95, 0), (1.25, 1.1), (0, 1.1)], flat("bfe6f0", coat=0.9), (0, 0, 4.7))
    rng = random.Random(3)
    for i in range(18):
        ball("chicco", (rng.uniform(-0.85, 0.85), -0.85 + rng.uniform(-0.1, 0.2), 4.95 + rng.uniform(0, 0.65)), (0.2, 0.14, 0.15), flat("7a4028"), (0, rng.uniform(0, 180), 0))
    lathe("coperchio", [(0, 0), (1.35, 0), (1.35, 0.16), (0.3, 0.32), (0, 0.32)], flat(GOLD, coat=0.8), (0, 0, 5.8))
    for x, z, c in ((2.3, 4.25, "ffe04a"), (-2.3, 4.25, "4ac0ff"), (2.3, 2.35, "8af0a0"), (-2.3, 2.35, "ff9ac0")):
        mug((x - 0.05, -1.95, z), size=0.72, color=c)
        steam((x - 0.05, -1.95, z + 0.8), 0.62, 1)
    for x, c in ((-1.45, "pesca"), (1.5, "lilla")):
        soul((x, -2.2, -0.2), c, 0.7, (0, -1, 0.9), 0.9, "riso")
    return view((0, 0, 3.2), 61)


def card_112():
    """Morccorello in Pausa Caffè: cerca la macchinetta da sei secoli. La macchinetta lo sa."""
    archivio("verde", ladder=False, seed=21)
    for x in (-3.4, -1.0, 2.2):
        tube("liana", [(x, 3.6, 10, 0.12), (x + 0.4, 3.5, 7.2, 0.11), (x - 0.1, 3.5, 5.0, 0.08)], flat("3f9a4a"))
        for z in (8.0, 6.8, 5.6):
            ball("foglia", (x + 0.3, 3.4, z), (0.34, 0.1, 0.2), flat("5fc85a"), (0, 30, 0))
    yield
    # la macchinetta che lo segue in punta di piedi
    monsters.COLORS["macchinetta"] = ("e8405a", "7a1c42")
    with posed((1.45, 1.4, 0.55), (0, 10, 8), 0.95):
        beast([((0, 0, 2.9), (1.2, 0.8, 2.3), (0, 0, 0), 4, 7), ((-0.6, -0.3, 0.25), (0.38, 0.6, 0.24)), ((0.6, -0.3, 0.25), (0.38, 0.6, 0.24))], [[(q * 0.6, 0, 0.9, 0.2), (q * 0.6, 0, 0.35, 0.2)] for q in (-1, 1)], "macchinetta",
              ((-0.42, 4.5, 0.36), (0.42, 4.5, 0.36)), ("sorriso", 0, 3.75, 0.5, 0.14), (((1.55, -1.1, 4.3), "aperta", (1.1, 0, 3.2)),), lambda p, n: WHITE if 3.2 < p.z < 3.38 else None, look=(-0.6, -1, -0.3), open_=0.6)
        box("vano", (1.3, 0.1, 1.0), flat("3a2240"), (0, -0.82, 2.4), bevel=0.05)
        mug((0, -1.0, 1.95), size=0.6, color=WHITE)
    with posed((-0.75, -1.0, 0), (0, -6, -10), 0.92):
        c = clerk("teschio", suit="d8b060", tie=None, shirt="fff1d2", right=(1.35, -1.5, 1.9, "presa"), left=(-1.5, -1.2, 3.5, "presa"), legs="corsa", mouth="boh", open_=0.8, look=(-0.6, -1, 0.2))
        lathe("casco", [(0, 0), (1.45, -0.05), (1.45, 0.08), (0.98, 0.15), (0.9, 0.6), (0.5, 0.95), (0, 1.0)], flat("fff1d2", coat=0.2), c.top(0, -0.32), (6, 4, 0))
        lathe("fascia", [(0.98, 0.13), (1.04, 0.13), (1.02, 0.34), (0.95, 0.34)], flat("8a5a34"), c.top(0, -0.32), (6, 4, 0))
        tube("torcia", [(-1.55, -1.6, 2.9, 0.12), (-1.6, -1.65, 4.1, 0.18)], flat(WOOD), per=2)
        flame((-1.6, -1.65, 4.1), (0, -6, 0), 0.72)
    # la mappa, con la tazza segnata
    t = empty((0.75, -2.7, 1.55), (-18, 10, 0), 1.0)
    box("mappa", (1.7, 0.05, 1.2), flat("ffe8b0"), parent=t, bevel=0.02)
    for i in range(5):
        box("tratto", (0.17, 0.07, 0.07), flat("8a5a34"), (-0.65 + i * 0.22, -0.01, -0.35 + 0.16 * abs(math.sin(i))), (0, -30 + i * 14, 0), parent=t, bevel=0.01)
    for a in (45, -45):
        box("croce", (0.42, 0.07, 0.11), flat(RED), (0.5, -0.02, 0.2), (0, a, 0), parent=t, bevel=0.01)
    for i, (x, y) in enumerate(((-2.2, -2.3), (-1.4, -2.7))):
        ball("orma", (x, y, 0.02), (0.13, 0.24, 0.02), flat("7a6040"))
    return view((-0.05, 0, 3.0), 56)


def card_113():
    """Cicfonocchio dello Sportello Chiuso: respinge anche quello che non gli hai dato."""
    room(*PAINT["notte"])
    rng = random.Random(12)
    for i, (x, z) in enumerate(((-2.4, 7.6), (2.5, 7.9), (-3.0, 5.4), (3.1, 5.6), (0.1, 8.6), (-3.2, 3.4), (3.3, 3.6))):
        stampmark((x, 5.3, z), rng.uniform(0.6, 0.85), "croce", rot=(0, rng.uniform(-25, 25), 0), color="ff4a5a")
    yield
    box("sportello", (6.2, 0.8, 1.7), flat("8a3ad0", coat=0.3), (0, -0.9, 0.85), bevel=0.08)
    box("banco", (6.6, 1.4, 0.28), flat(GOLD, coat=0.7), (0, -1.1, 1.75), bevel=0.08)
    b, face = mob(6.0, 3.6, "uovo", "mattone", 2, "urlo", (2.25, -1.4, 4.6, "presa", 0.5), (-2.1, -2.0, 2.2, "aperta", 0.42), belly=None, legs=False, open_=0.42, tilt=28, iris="ffd23a", head=("corna",), mouth_h=0.28, mouth_v=-0.22, look=(0.1, -1, -0.15))
    for q in (-1, 1):
        ball("colletto", (q * 0.5, -1.62, 2.0), (0.62, 0.2, 0.3), flat(WHITE), (0, q * 22, 0))
    stamp((1.95, -1.9, 3.35), (0, -6, 0), 1.5, "ffd23a", "3a2f6a")
    # respinti: l'anima, la pianta, la tazza, la lampada
    with posed((-0.55, -2.3, 0.0)):
        soul((0, 0, 0), "cielo", 1.0, (0.3, -1, 0.6), 0.9, "muso")
        stampmark((0.02, -0.62, 1.22), 0.24, "croce", rot=(-20, 0, 0))
    lathe("vaso", [(0, 0), (0.4, 0), (0.55, 0.8), (0, 0.8)], flat("ff8a4a"), (-2.05, -2.2, 0))
    for a in (60, 90, 120):
        r = math.radians(a)
        tube("foglia", [(-2.05, -2.2, 0.75, 0.1), (-2.05 + math.cos(r) * 0.5, -2.2, 0.75 + math.sin(r) * 0.6, 0.2), (-2.05 + math.cos(r) * 0.9, -2.2, 0.75 + math.sin(r) * 1.0, 0.02)], flat("4fc86a"), squash=0.5)
    stampmark((-2.05, -2.78, 0.42), 0.27, "croce")
    mug((1.75, -2.3, 0), size=1.2, color=WHITE)
    stampmark((1.72, -2.92, 0.6), 0.34, "croce")
    form((0.35, -1.75, 1.92), (-66, 0, 6), 0.95, seal="croce")
    stampmark((0.0, face.at(0, 0.72).y - 0.12, face.at(0, 0.72).z), 0.4, "croce", rot=(-38, 0, 0), color="fff04a")
    return view((0, 0, 3.35), 60)


def card_114():
    """Gnoldo in Pausa Caffè: morto di noia una volta sola. Per ora."""
    room(*PAINT["blu"])
    clock((2.0, 5.3, 6.4), 1.1, 3, 0, frame="8a7ab0")
    box("cornice", (2.2, 0.14, 2.2), flat("8a7ab0"), (-1.9, 5.4, 6.3), bevel=0.05)
    box("tela", (1.9, 0.16, 1.9), flat("b8b0c8"), (-1.9, 5.38, 6.3), bevel=0.02)
    yield
    desk((0, -0.9, 0), 5.4, 1.9, "8a6ab8", 2.0)
    # si è sciolto sulla scrivania e cola giù
    parts = [((-0.25, -0.75, 2.95), (1.55, 1.15, 1.2)), ((0.3, -0.8, 2.15), (2.35, 1.15, 0.42)), ((-0.2, 0.0, 2.5), (1.7, 0.9, 0.7))]
    tubes = [[(x, -1.75, 2.05, 0.42), (x, -2.0, 1.7, 0.36), (x + 0.03, -2.05, z, 0.3)] for x, z in ((-1.9, 0.95), (-0.95, 1.35), (0.25, 1.15), (1.35, 0.7), (2.1, 1.3))]
    beast(parts, tubes, "cielo", ((-0.85, 3.3, 0.46), (0.4, 3.3, 0.46)), ("grande", -0.22, 2.45, 0.62, 0.42), (((2.2, -2.1, 2.55), "aperta", (1.5, -0.6, 2.2)),), None, open_=0.28, tilt=-18, look=(0.6, -1, -0.5), pod=0, iris="4a5a9a")
    # l'altra mano regge la testa
    k.body("guancia", [((-1.75, -1.5, 2.95), (0.34, 0.3, 0.34))] + [((-1.55 + i * 0.03, -1.78, 3.2 - i * 0.17), 0.13) for i in range(4)], [[(-1.75, -1.5, 2.9, 0.26), (-2.15, -1.5, 2.45, 0.25), (-2.1, -1.4, 2.05, 0.3)]], lambda p, n: k.mix(rgb("3f78c8"), rgb("9fdcff"), k.step(-0.6, 0.4, n.z)), k.skin("mano"), voxel=0.036, soft=5)
    halo((-0.35, -0.7, 4.55), 0.62, (20, 14, 0))
    mug((1.55, -1.5, 2.55), size=0.85, color="ff8a4a")
    tube("cucchiaino", [(1.6, -1.55, 3.2, 0.06), (1.95, -1.6, 4.1, 0.06)], flat(STEEL, coat=0.9), per=2)
    ball("cucchiaino", (2.0, -1.62, 4.25), (0.17, 0.07, 0.24), flat(STEEL, coat=0.9), (0, 20, 0))
    # la mosca, morta di sonno pure lei
    ball("mosca", (0.75, -1.6, 4.55), (0.2, 0.17, 0.15), flat("4a4468"))
    for q in (-1, 1):
        ball("ala", (0.75 + q * 0.16, -1.55, 4.72), (0.18, 0.05, 0.1), flat("e8f6ff"), (0, q * -35, 0))
    zeds((-1.7, -1.3, 4.95), 1.25)
    return view((0, 0, 3.15), 62)


def card_115():
    """Tanegnac del Numerino: apre alle nove. Di quale secolo, non si sa, quindi ha portato la tenda."""
    room(*PAINT["notte"])
    window((0, 5.3, 5.2), 3.4, 2.6, "ffd27a")
    display((0, 5.1, 8.3), "0000", 0.9, "ff5a3a")
    clock((-3.0, 5.2, 6.2), 0.8, 9, 0)
    yield
    # la tenda, col davanti aperto
    tent = flat("ff8a3a", coat=0.2)
    for q in (-1, 1):
        bm = bmesh.new()
        v = [bm.verts.new(p) for p in ((q * 2.6, 0.2, 0), (q * 2.6, 2.6, 0), (0, 2.6, 4.7), (0, 0.2, 4.7))]
        bm.faces.new(v)
        o = k.link("telo", k.mesh_of(bm), tent)
        o.data.shade_flat()
        o.modifiers.new("s", "SOLIDIFY").thickness = 0.08
        tube("palo", [(q * 2.6, 0.12, 0, 0.09), (0, 0.12, 4.75, 0.09)], flat("ffe04a"), per=2)
        tube("lembo", [(q * 2.3, 0.0, 0.1, 0.24), (q * 1.5, -0.05, 1.7, 0.2), (q * 0.25, 0.05, 4.2, 0.08)], flat("ffc23a"))
    bm = bmesh.new()
    bm.faces.new([bm.verts.new(p) for p in ((-2.6, 1.2, 0), (2.6, 1.2, 0), (0, 1.2, 4.7))])
    k.link("fondo", k.mesh_of(bm), flat("c8502a"))
    numtag((0.05, -0.1, 5.25), "1", (0, 6, 0), 0.8, "fff04a")
    with posed((-0.15, -0.55, 0.05), (0, 0, 0), 0.92):
        c = clerk("mummia", suit="4a90d9", shirt=None, tie=None, right=(1.55, -1.5, 2.3, "presa"), left=(-1.5, -1.3, 1.9, "presa"), legs="seduto", mouth="riso", open_=0.65, look=(0.6, -1, -0.3), L=0.4)
        nightcap((0, -0.05, c.top().z + 0.05), 0.88, "d8344a", -1)
        for q in (-1, 1):
            tube("sacco", [(q * 0.55, -0.4, 0.45, 0.5), (q * 0.4, -1.4, 0.4, 0.48)], flat("3fae8c"))
    # il falò di pratiche, coi marshmallow sul tridente
    for a in (0, 60, 120):
        with posed((1.65, -2.0, 0.15), (0, 0, a)):
            tube("ceppo", [(-0.55, 0, 0, 0.13), (0.55, 0, 0.05, 0.13)], flat("8a5a34"), per=2)
    flame((1.65, -2.0, 0.15), size=0.85)
    tube("tridente", [(0.9, -1.75, 1.9, 0.07), (1.9, -2.1, 2.55, 0.07)], flat(INK), per=2)
    for d in (-0.22, 0, 0.22):
        tube("rebbio", [(1.9, -2.1, 2.55, 0.06), (2.05 - d * 0.6, -2.1, 2.65 + d, 0.06)], flat(INK), per=2, seg=8)
        ball("toffoletta", (2.1 - d * 0.6, -2.1, 2.72 + d * 1.5), (0.17, 0.15, 0.17), flat("fff1f4"))
    mug((-1.75, -1.9, 1.45), size=0.7, color="ffe04a")
    steam((-1.75, -1.9, 2.25), 0.6, 1)
    pila((-2.1, -1.2, 0), 3, 0.7, seed=5)
    for i in range(5):
        box("tacca", (0.09, 0.05, 0.6), flat(WHITE), (2.55 + i * 0.2, 5.4, 4.6), bevel=0.01)
    return view((0, 0, 3.05), 62)


def card_116():
    """Rilapone Mai in Ferie: chiama un numero ogni sospiro. Un sospiro ogni secolo."""
    attesa("viola", "003", seats=False, disp=None)
    beach((-2.7, 5.2, 5.6), 0.85, (0, -8, 0))
    yield
    with posed((-0.55, 0.3, 0.2), (0, 6, 14), 1.12):
        parts = (((-0.95, -0.55, 2.55), (0.55, 0.45, 0.5)), ((0.95, -0.55, 2.55), (0.55, 0.45, 0.5)))
        c = ghost("lilla", h=4.4, w=1.45, z=0.1, right=(1.75, -1.3, 1.6, "presa"), left=(-1.75, -1.2, 1.3, "aperta"), mouth="oh", open_=0.3, tilt=-22, look=(0.5, -1, 0.5), extra=parts, tie="ff8a3a", blush=False, iris="4a3a9a")
        tube("labbra", [(math.cos(i * math.tau / 12) * 0.34, -1.35, c.mz + math.sin(i * math.tau / 12) * 0.32, 0.1) for i in range(13)], flat("a88ae8"), per=3)
    # il sospiro porta via la fila
    wind_ = flat("ffffff", glow=1)
    for d in (0.8, 0.0, -0.8):
        tube("sospiro", [(0.75, -1.8, 3.1 + d * 0.25, 0.04), (1.2, -1.85, 3.2 + d * 0.5, 0.1), (1.7, -1.9, 3.02 + d * 0.8, 0.12), (2.2, -1.9, 3.2 + d * 1.1, 0.1), (2.65, -1.9, 3.05 + d * 1.35, 0.03)], wind_, seg=10)
    for i, (x, y, z, r, col) in enumerate(((1.75, -0.6, 4.85, 62, "cielo"), (0.7, -0.3, 6.0, 38, "pesca"), (1.55, -1.4, 1.0, 74, "menta"))):
        soul((x, y, z), col, 0.92, (0.2, -1, 0), 0.98, "oh", rot=r, dot=0.28)
    # il microfono della chiamata
    lathe("base", [(0, 0), (0.5, 0), (0.5, 0.14), (0, 0.18)], flat(INK), (0.35, -2.4, 0))
    tube("asta", [(0.35, -2.4, 0.1, 0.08), (0.3, -2.4, 1.7, 0.07), (0.15, -2.3, 2.1, 0.07)], flat(STEEL, coat=0.8))
    ball("microfono", (0.1, -2.25, 2.3), (0.27, 0.27, 0.32), flat("4a4468", coat=0.6))
    for x, z, a in ((2.1, 5.9, 40), (-0.4, 6.9, 20)):
        numtag((x, -0.6, z), str(int(a / 10)), (0, a, 0), 0.6)
    return view((0, 0, 3.35), 61)


def card_117():
    """Sgratotto del Modulo B12: lo cerca dappertutto. Tranne che sul cappello."""
    room(*PAINT["notte"])
    for i, (x, y, n) in enumerate(((-3.0, 4.2, 16), (-1.4, 4.8, 22), (0.4, 4.9, 19), (2.0, 4.6, 24), (3.5, 4.0, 17), (-3.4, 1.8, 7), (3.5, 1.6, 9))):
        pila((x, y, 0), n, 1.15, seed=i + 2, rot=(0, 0, i * 7 - 20))
    yield
    ball("luce", (0, -0.8, 0.02), (2.9, 1.7, 0.03), flat("fff2b0", glow=1))
    with posed((-0.35, 0, 0), (0, 4, 8), 1.0):
        c = clerk("teschio", suit="d8a45a", shirt="8a4ad0", tie=None, right=(1.45, -1.7, 2.85, "presa"), left=(-1.6, -1.4, 1.75, "presa"), legs="largo", mouth="muso", open_=0.75, look=(0.6, -1, -0.5), tw=0.95)
        for q in (-1, 1):
            tube("bavero", [(q * 0.95, -0.2, c.z0 - 0.05, 0.22), (q * 0.45, -0.75, c.z0 - 0.35, 0.2), (q * 0.12, -0.85, c.z0 - 0.95, 0.05)], flat("b8803a"), squash=0.6)
        box("cintura", (2.0, 1.25, 0.2), flat("8a5a34"), (0, -0.02, 1.15), bevel=0.06)
        lathe("cappello", [(0, 0), (1.55, 0.05), (1.6, 0.18), (0.88, 0.12), (0.8, 0.75), (0.45, 0.88), (0, 0.78)], flat("8a5a9a", coat=0.2), c.top(0, -0.25), (5, -6, 0))
        lathe("nastro", [(0.87, 0.1), (0.93, 0.1), (0.9, 0.34), (0.83, 0.34)], flat("3a2f5a"), c.top(0, -0.25), (5, -6, 0))
        # eccolo
        form(c.top(0.1, 1.25) + V((0, -0.25, 0)), (0, 14, 0), 1.0, "4a90ff", "fff6c0", seal="ok")
        strokes(c.top(0.1, 1.25) + V((0, -0.2, 0)), (30, 75, 125, 160, 0, 190), 0.8, 1.15, "fff04a")
    # la lente, col modulo nuovo da compilare
    lathe("lente", [(0.68, -0.09), (0.88, -0.09), (0.88, 0.09), (0.68, 0.09), (0.68, -0.09)], flat(GOLD, coat=0.9), (1.35, -2.1, 1.9), (90, 0, 0))
    lathe("vetro", [(0, 0), (0.7, 0), (0.7, 0.04), (0, 0.04)], flat("c8f4ff", coat=0.9), (1.35, -2.02, 1.9), (90, 0, 0))
    tube("manico", [(1.3, -2.1, 2.8, 0.13), (1.2, -2.0, 3.4, 0.15)], flat("7a3f28"), per=2)
    ball("orma", (1.35, -2.16, 1.8), (0.2, 0.04, 0.34), flat("5a4a7a"))
    ball("tacco", (1.35, -2.16, 2.28), (0.15, 0.04, 0.12), flat("5a4a7a"))
    form((-1.95, -1.95, 1.75), (0, -10, 0), 1.0, "ff5a5a", lines=4)
    for i, (x, y) in enumerate(((0.3, -2.5), (0.9, -1.9), (2.0, -1.3))):
        ball("orma", (x, y, 0.04), (0.14, 0.26, 0.02), flat("8a7ab8"))
    return view((0, 0, 3.15), 62)


def card_118():
    """Gnototto del Modulo B12: morto, ma con sei pratiche ancora aperte. Straordinari esclusi."""
    room(*PAINT["notte"])
    box("finestra", (4.6, 0.1, 5.0), flat("6a4ac8", glow=1), (0, 5.45, 5.6), bevel=0.05)
    ball("luna", (0, 5.3, 6.0), (2.0, 0.1, 2.0), flat("fff0a0", glow=1))
    box("montante", (0.16, 0.14, 5.0), flat("28245a"), (0, 5.2, 5.6), bevel=0.02)
    yield
    c = ghost("menta", h=5.2, w=1.6, z=0.35, right=(2.1, -1.3, 4.9, "presa"), left=(-2.1, -1.3, 4.9, "presa"), more=((2.0, -1.8, 2.2, "presa"), (-2.0, -1.8, 2.2, "presa")), mouth="urlo", eyes=3, open_=0.8, tilt=10, iris="ff7a3a", tie="d8344a", pupil=0.34)
    # l'anello di moduli che gli gira attorno
    for i in range(14):
        a = i * math.tau / 14
        if math.sin(a) > 0.55:
            continue
        x, y = math.cos(a) * 2.35, math.sin(a) * 1.7 - 0.3
        form((x, y, 1.25 + 0.32 * math.cos(a)), (0, 0, math.degrees(a) + 90 if y > -0.6 else math.cos(a) * 38), 0.78, ("4a90ff", "ff5a5a", "ffd23a")[i % 3], seal="croce" if i % 3 == 0 else None, lines=2)
    stamp((2.1, -1.6, 4.45), (0, 10, 0), 0.72, "ffd23a")
    candle((-2.1, -1.6, 4.95), 0.8)
    mug((2.0, -2.15, 2.15), size=0.75, color="ff6a8a")
    tube("penna", [(-2.0, -2.15, 1.85, 0.1), (-2.2, -2.15, 2.95, 0.08)], flat("4a90ff", coat=0.6), per=2)
    pila(c.top(0, -0.12), 2, 0.8, seed=3)
    candle(c.top(0, 0.4), 0.8, dish=False)
    # il salvadanaio, vuoto
    ball("salvadanaio", (0.2, -2.5, 0.4), (0.55, 0.42, 0.4), flat("ff9ac0", coat=0.6))
    ball("grugno", (0.2, -2.92, 0.42), (0.19, 0.1, 0.15), flat("ff6a9a"))
    for q in (-1, 1):
        ball("occhio", (0.2 + q * 0.22, -2.88, 0.6), 0.06, flat(INK))
        tube("orecchio", [(0.2 + q * 0.3, -2.55, 0.7, 0.13), (0.2 + q * 0.42, -2.6, 0.95, 0.03)], flat("ff6a9a"), per=2, seg=8)
    cobweb((0.25, -2.6, 0.95), 0.5)
    return view((0, 0, 3.45), 58)


def card_119():
    """Blatto il Raccomandato: il caffè è freddo dal 1350. L'ufficio pure."""
    ice, deep = "bfeeff", "6ab8f0"
    room("3f6ac0", "c8ecff", "a8dcf8", "2c4a9a")
    for x in (-2.4, 0.0, 2.4):
        firewindow((x, 5.5, 5.6), 1.6, 2.6, "dff6ff", 3, "5a7ae0") if x else None
    rocks("dff6ff", 4.0, 4, 1.0, 2.6, 9.6, 9)
    yield
    # il trono di ghiaccio
    for i, (x, h, w) in enumerate(((-1.9, 4.2, 0.55), (-1.2, 5.6, 0.6), (0.0, 6.6, 0.75), (1.2, 5.6, 0.6), (1.9, 4.2, 0.55))):
        lathe("cristallo", [(0, 0), (w, 0), (w * 1.05, h * 0.75), (0, h)], flat((ice, deep)[i % 2], coat=0.9), (x, 1.0, 0), seg=6)
    block("sedile", (0, 0.1, 0.55), (2.0, 1.2, 0.6), flat(deep, coat=0.8), n=6)
    for q in (-1, 1):
        block("bracciolo", (q * 1.95, -0.2, 1.3), (0.35, 1.0, 0.85), flat(ice, coat=0.9), n=6)
    c = None
    with posed((0, -0.2, 0.5)):
        c = clerk("diavolo", "cielo", suit="d8344a", tie=None, shirt=None, right=(1.65, -1.5, 2.5, "presa"), left=(-1.75, -0.9, 1.75, "aperta"), legs="seduto", mouth="denti", open_=0.42, tilt=16, L=0.7, tw=0.95, look=(0.4, -1, -0.1), iris="ffd23a", tail=False, hs=1.08)
        for i in range(14):
            a = i * math.tau / 14
            ball("ermellino", (math.cos(a) * 1.15, math.sin(a) * 1.0 - 0.1, c.z0 - 0.12), 0.4, flat(WHITE))
        for a in (3.9, 4.4, 5.0, 5.5):
            ball("macchia", (math.cos(a) * 1.5, math.sin(a) * 1.35 - 0.1, c.z0 - 0.1), (0.07, 0.05, 0.12), flat(INK))
        crown(c.top(0, -0.12), (0, -5, 0), 1.0)
        for x, h in ((-0.6, 0.55), (-0.3, 0.8), (0.0, 0.6), (0.3, 0.85), (0.6, 0.5)):
            y = c.front(x, c.mz - 0.3).y
            lathe("ghiacciolo", [(0, -h), (0.13, 0), (0, 0.05)], flat("ffffff", coat=0.9), (x, y - 0.03, c.mz - 0.28), seg=10)
    # il caffè del 1350, in un blocco
    mug((1.6, -2.15, 3.05), size=1.0, color="ffb03a", coffee="5a3020")
    for x, h in ((1.25, 0.55), (1.5, 0.85), (1.8, 0.6), (2.05, 0.75)):
        lathe("ghiacciolo", [(0, -h), (0.12, 0), (0, 0.05)], flat("ffffff", coat=0.9), (x, -2.5, 3.12), seg=10)
    lathe("cristallo", [(0, 0), (0.36, 0), (0.42, 0.35), (0, 0.8)], flat(ice, coat=0.95), (1.55, -2.15, 3.85), (0, 8, 0), seg=6)
    # i camerieri congelati
    for x, col in ((-2.0, "pesca"), (2.15, "rosa")):
        soul((x, -2.1, 0.05), col, 0.78, (0, -1, 0.5), 0.98, "oh", glory=False, dot=0.28)
        lathe("berretto", [(0, 0), (0.52, 0), (0.42, 0.4), (0, 0.55)], flat("d8344a"), (x + 0.03, -2.1, 1.12))
        ball("pompon", (x + 0.03, -2.1, 1.72), 0.16, flat(WHITE))
    rng = random.Random(8)
    for i in range(20):
        ball("fiocco", (rng.uniform(-3, 3), rng.uniform(-1.8, -0.8), rng.uniform(1.2, 7.4)), rng.uniform(0.07, 0.13), flat("ffffff", glow=1))
    return view((0, 0, 3.4), 60)


def card_120():
    """Frombanocchio lo Stacanovista: una volta ha risposto al primo squillo. Lo raccontano ancora."""
    cielo("d8344a")
    rays((0, 22, 7.0), 26, 20, ("ffb03a", "ff7a3a"))
    yield
    # la montagna di telefoni
    rng = random.Random(6)
    cols = ("4a90ff", "8a4ad0", "3fae8c", "ff6a9a", "5a5a9a", "ffffff")
    for i, (x, y, z) in enumerate([(q * 1.25 - 2.5, -0.9 + 0.25 * (q % 2), -0.3) for q in range(5)] + [(q * 1.25 - 1.9, -0.45, 0.45) for q in range(4)] + [(q * 1.3 - 1.3, 0.0, 1.15) for q in range(3)]):
        phone((x, y, z), (0, rng.uniform(-10, 10), rng.uniform(-24, 24)), 1.0, cols[i % 6])
    with posed((0, 0.15, 1.45), (0, 0, 0), 1.0):
        c = clerk("teschio", "oro", suit="5a3ad0", tie=RED, shirt=WHITE, right=(1.45, -1.3, 3.75, "presa"), left=(-1.7, -1.1, 2.7, "presa"), legs="largo", mouth="urlo", open_=0.7, tilt=14, shine=0.8, iris="e2384a", L=0.5, tw=0.95, more=((2.15, -1.2, 1.9, "presa"), (-2.05, -1.3, 1.3, "presa")))
        cuffie(c.top(0, 0.06), 1.05, "ffe04a", RED, 1.12, 0.95)
        crown(c.top(0, 0.12), (0, 5, 0), 0.92)
    # la cornetta d'oro, già all'orecchio
    handset((1.62, -1.55, 5.1), (0, 8, 180), 1.35, "ffd23a")
    strokes((1.75, -1.5, 5.2), (30, 60, 0, -30, 90), 0.85, 1.35, "ffffff")
    handset((-1.85, -1.5, 4.2), (0, -14, 0), 1.0, "3fd0a0")
    stamp((2.2, -1.55, 2.85), (0, 12, 0), 0.68, "ff6a9a")
    mug((-2.1, -1.7, 2.35), size=0.8, color="ffffff")
    steam((-2.1, -1.7, 3.2), 0.6, 1)
    cape((-0.9, 0.9, 3.6), (-2.6, 1.6, 2.0), RED, 1.3)
    cape((0.9, 0.9, 3.6), (2.6, 1.6, 2.4), RED, 1.3)
    # la fila, in delirio
    for x, col, r in ((-2.0, "cielo", -8), (-0.7, "menta", 6), (0.75, "pesca", -6), (2.05, "lilla", 8)):
        soul((x, -2.5, -0.75), col, 0.92, (0, -0.5, 1), 0.98, "oh", rot=r)
    return view((0, 0, 3.35), 58)


if __name__ == "__main__":
    k.draw_cards("OLT", globals())
