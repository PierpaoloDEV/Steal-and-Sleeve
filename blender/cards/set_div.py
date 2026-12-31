"""Le illustrazioni del set Divinità in Pensione (#228): dèi inventati e anziani che si godono il riposo.

    uv run --no-project --with pillow blender/cards/make.py DIV <cartella> 51 97 113

I numeri sono quelli stampati sulle carte (da 1 a 120). Ogni luogo ha il pavimento a z = 0 e il
protagonista verso (0, 0, 0), che guarda -Y. La scena segue il titolo della carta: "Ex Fulminatore" ha a
che fare coi fulmini, "della Bocciofila" con le bocce; dalla 105 in poi segue la frase buffa dell'Album.
Sono statue: pelle di marmo colorato con le vene, vesti, barbe e accessori d'oro. Perché non sia tutto
chiaro, gli sfondi hanno colori pieni e la pelle qui è più viva di quella del kit. Gli dèi sono inventati:
niente simboli di religioni di oggi, niente parole.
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
from monsters import INK, posed  # noqa: E402
from props import broom, bucket, crown, notes, shades, umbrella, zeds  # noqa: E402
from set_olt import candle, clock, cobweb, digits, envelope, halo, mug, nightcap, phone, plane, ribbon, sparks, steam, strawhat, strokes, suitcase  # noqa: E402
from set_par import beast, block, cloud, cono, drops, flame, puff, tree, view, waves  # noqa: E402

# i cinque colori del set (SPEC §7.1), più accesi, e quelli per variare: chiaro e scuro
monsters.COLORS.update({
    "avorio": ("fff0cf", "c09a86"), "oro": ("ffc83c", "b8701e"), "celeste": ("8fd0f8", "3f74b8"), "lilla": ("d3a2ec", "7a4aa4"), "ulivo": ("b4cc6a", "5c7a3a"),
    "corallo": ("ff9a7c", "b0485a"), "menta": ("8fe6c4", "2f8a84"), "rosa": ("ffa9c8", "b04a80"), "pesca": ("ffc79a", "c0685c"), "notte": ("7c86d8", "34347c"),
    "terra": ("d8905c", "7c4234"), "mare": ("4cc4c0", "1c6484"), "perla": ("e4ecfc", "8a94c4"), "brace": ("f0683c", "8a2438"),
})
WHITE, STEEL, GOLD, RED, WOOD = "fffaf0", "c4cad8", "f7c23a", "e2382e", "b0703c"
BLUE, GREEN, PURPLE, TEAL, PINK, ORANGE = "3f7be0", "4fae5c", "8a56d0", "2fa8a0", "f26a9c", "ff8a34"
SILVER = "e6ecfa"


def skin(name, coat=0.0, line=None):
    """La pelle di marmo del kit è quasi bianca: qui il colore resta, con le vene sopra."""
    m = k.toon(name, shine=coat, line=line)
    if k.STYLE == "marmo":
        grey = next(n for n in m.node_tree.nodes if n.type == "HUE_SAT")
        grey.inputs["Saturation"].default_value = 1.08
        grey.outputs[0].links[0].to_node.inputs[0].default_value = 0.1
    return m


k.skin = skin


def heart(at, size=1.0, color="ff4a6a", rot=(0, 0, 0)):
    """Come `set_par.heart`, ma restituisce il perno, così si può attaccare a un oggetto."""
    t = empty(at, rot, size)
    for s in (-1, 1):
        tube("cuore", [(0, 0, -0.42, 0.06), (s * 0.2, 0, -0.1, 0.24), (s * 0.22, 0, 0.14, 0.27)], flat(color, coat=0.7)).parent = t
    return t


def gold(coat=0.8):
    return flat(GOLD, coat=coat)


def child(parent, *objects):
    for o in objects:
        o.parent = parent


# ---------------------------------------------------------------- gli dèi

BUILD = {  # gambe, mezza larghezza e mezza altezza del busto, testa
    "normale": (0.6, 0.98, 0.84, 1.0), "tondo": (0.45, 1.42, 1.0, 1.0), "lungo": (0.85, 0.74, 1.2, 0.9),
    "basso": (0.32, 1.02, 0.55, 1.22), "armadio": (0.6, 1.42, 1.1, 0.92), "secco": (1.0, 0.6, 0.85, 1.05), "pera": (0.4, 1.25, 1.05, 0.9),
}
FEET = {
    "piedi": ((-0.42, -0.15, 0.14), (0.42, -0.15, 0.14)), "largo": ((-0.8, -0.2, 0.14), (0.8, -0.2, 0.14)),
    "corsa": ((-0.65, 0.7, 0.75), (0.55, -0.55, 0.14)), "salto": ((-0.75, -0.35, 0.45), (0.75, -0.35, 0.3)),
    "seduto": ((-0.45, -1.35, 0.14), (0.45, -1.35, 0.14)), "steso": ((-0.42, -1.85, 0.55), (0.42, -1.85, 0.55)),
}


MOUTHS = {  # verso della riga o "o" se è aperta, mezza larghezza, mezza altezza
    "riso": (1, 0.36, 0.11), "muso": (-1, 0.3, 0.08), "boh": (0.3, 0.26, 0.05), "oh": ("o", 0.15, 0.17), "urlo": ("o", 0.42, 0.27), "risata": ("o", 0.44, 0.2), "fischio": ("o", 0.08, 0.08),
}


def god(color="avorio", robe=BLUE, build="normale", legs="piedi", right=None, left=None, mouth="riso", eyes=2, beard="lunga", hair="lati", mane=WHITE, brow=0.0,
        lean=0.0, open_=0.62, look=(0, -1, 0), toga=1, hem=GOLD, specs=False, length=1.3, wide=1.0, more=(), pattern=None, tash=True, nose=1.0, lash=False, blush=True,
        iris="3f7be0", size_=(1, 1, 1), beads=None, robe2=None, mz=None, hs=1.0, ears=True, sandals="b8703c", pupil=0.42, **kw):
    """Un dio in pensione: testa tonda, nasone, sopracciglia folte, toga con l'orlo d'oro.

    right e left: (x, y, z, tipo) valgono per chi guarda; brow: -1 arrabbiato, 1 preoccupato; toga: la
    spalla coperta (1, -1), 0 tutte e due, None a petto nudo coi calzoncini. Dentro `posed` si gira tutto."""
    if open_ == "dorme":
        open_, kw["lower"] = 0.1, 0.93
    L, tw, th, h_ = BUILD[build] if isinstance(build, str) else build
    hs = hs * h_
    z0 = L + 2 * th
    hr = V((1.06 * size_[0], 0.98 * size_[1], 1.0 * size_[2])) * hs
    hc = V((lean, -0.15, z0 + hr.z * 0.76))
    bx = lean * 0.3
    parts = [(hc, tuple(hr), (0, 0, 0), 4, 2.25), ((bx, 0, L + th), (tw, 0.7 * tw + 0.12, th * 1.1), (0, 0, 0), 4, 2.6, 0.12)]
    tubes = [[(bx, 0, z0 - 0.25, 0.34 * hs), (lean, -0.02, hc.z - 0.3, 0.36 * hs)]]
    feet = FEET[legs] if isinstance(legs, str) else legs or ()
    long_ = legs in ("piedi", "largo") and toga is not None
    if long_:
        w = tw * (1.12 if legs == "largo" else 1.04)
        parts.append(((bx, 0, L * 0.5 + 0.42), (w, 0.74 * tw + 0.12, L * 0.5 + 0.3), (0, 0, 0), 4, 4, 0.16))
    for s, f in zip((-1, 1), feet):
        f = V(f)
        hip = V((s * tw * 0.45, 0, L + 0.18))
        knee = V((f.x, f.y * 0.88, L + 0.28)) if legs == "seduto" else (hip + f) / 2 + V((s * 0.06, -0.12, 0.06))
        tubes.append([(*hip, 0.36), (*knee, 0.27), (*(f + V((0, 0.1, 0.08))), 0.17)])
        parts.append((f + V((0, -0.16, 0.0)), (0.27, 0.45, 0.17)))
        if sandals:
            for y in (-0.3, -0.02):
                parts.append((f + V((0, y, 0.03)), (0.29, 0.075, 0.18)))
    if ears:
        for s in (-1, 1):
            parts.append((hc + V((s * hr.x * 1.0, 0.02, -0.02)), (0.2 * hs, 0.14 * hs, 0.27 * hs)))
    hands = [(p[:3], p[3], (bx + s * tw * 0.78, -0.05, z0 - 0.3), *(p[4:] or (1.0,))) for s, p in ((1, right), (-1, left)) if p]
    hands += [(p[:3], p[3], (bx + (1 if p[0] > 0 else -1) * tw * 0.78, -0.05, z0 - 0.4), 1.0) for p in more]
    er = 0.31 * hs
    ez = hc.z + 0.2 * hr.z
    row = {2: ((-0.38, 0, 1), (0.38, 0, 1)), "storti": ((-0.36, 0, 0.82), (0.38, 0.04, 1.2)), 1: ((0, 0.08, 1.65),)}[eyes]
    eye_list = [(hc.x + u * hr.x, ez + v * hr.z, er * q) for u, v, q in row]
    mz = mz if mz is not None else hc.z - hr.z * 0.52
    kind, mw, mh = MOUTHS[mouth]
    mw, mh = mw * hs, mh * hs
    robe_c = rgb(robe)
    robe_d = robe_c * 0.72 if robe2 is None else rgb(robe2)
    hem_c = rgb(hem) if hem else robe_c
    shoulders = [V(h[2]) for h in hands]
    tips = [V(h[0]) for h in hands]
    leather = rgb(sandals) if sandals else None
    z_top = z0 - 0.16

    def dress(p, n):
        d = p - hc
        if (d.x / hr.x) ** 2 + (d.y / hr.y) ** 2 + (d.z / hr.z) ** 2 < 1.3 or p.z > z0 + 0.12 and abs(d.x) < 1.35 * hr.x:
            return None
        for f in feet:
            q = p - V(f)
            if abs(q.x) < 0.36 and abs(q.y) < 0.75 and q.z < 0.3 and (p.z < L or legs == "steso"):
                if leather and (q.z < -0.08 or min(abs(q.y + 0.3), abs(q.y + 0.02)) < 0.085 and q.z > -0.05):
                    return leather
                return None
        if pattern:
            c = pattern(p, n)
            if c is not None:
                return None if c == "pelle" else c
        # le braccia restano nude: tutto quello che sta fuori dal busto, sopra la vita
        x = (p.x - bx) / tw
        for a, b in zip(shoulders, tips):
            ab = b - a
            t = max(0.0, min(1.0, (p - a).dot(ab) / max(ab.length_squared, 1e-4)))
            if (p - b).length < 0.7 or t > 0.22 and (abs(x) > 0.96 or p.y < -0.85 * (0.7 * tw + 0.12)) and (p - a - ab * t).length < 0.55 and p.z > L + 0.3:
                return None
        if toga is None:
            return robe_c if L - 0.3 < p.z < L + 0.62 else None
        cut = z_top - (0.42 * (0.55 - toga * x) if toga else 0.1)
        if p.z > cut:
            return None
        if p.z > cut - 0.13:
            return hem_c
        if long_ and p.z < 0.3 and p.z > 0.17:
            return hem_c
        if not long_ and p.z < L - 0.28 and legs != "seduto" and legs != "steso":
            return None
        if legs in ("seduto", "steso") and p.y < feet[0][1] * 0.86:
            return None
        if hem and abs(p.z - (L + th * 0.72)) < 0.085:
            return hem_c
        a = math.atan2(p.x - bx, -p.y - 0.001)
        return robe_d if math.sin(a * 9 + p.z * (1.1 if toga is None else 1.6 * (toga or 0.5))) > 0.72 else robe_c
    carve = ("o", hc.x, mz, mw, mh) if kind == "o" else None
    s = beast(parts, tubes, color, eye_list, carve, hands, dress, open_=open_, look=look, iris=iris, pod=1.06, shine=kw.pop("shine", 0.3), pupil=pupil, **kw)
    g = SimpleNamespace(c=hc, r=hr, s=s, z0=z0, hs=hs, ez=ez, mz=mz, front=s.front, bx=bx, tw=tw, L=L, eyes=eye_list,
                        top=lambda u=0.0, out=0.0: V((hc.x + u * hr.x, hc.y, hc.z + hr.z * math.sqrt(1 - u * u) + out)))
    faccia(g, color, mouth, kind, mw, mh, mane, brow, nose, blush, lash, hair, beard, length, wide, tash, specs)
    if beads:
        for i in range(9):
            t = i / 4 - 1
            ball("perla", s.front(bx + t * 0.62 * tw, z0 - 0.42 + 0.3 * t * t, 0.03), 0.12, flat(beads, coat=0.9))
    return g


def faccia(g, color, mouth, kind, mw, mh, mane, brow, nose, blush, lash, hair, beard, length, wide, tash, specs):
    """Tutto quello che sta sulla faccia, oltre agli occhi."""
    s, hc, hr, hs, mz, eye_list = g.s, g.c, g.r, g.hs, g.mz, g.eyes
    top_c, low_c = (rgb(c) for c in monsters.COLORS[color])
    # bocca: dentiera e lingua, o una riga
    if kind == "o":
        if mouth in ("urlo", "risata"):
            y = s.front(hc.x, mz + mh * 0.6).y
            for q in (-1, 1):
                box("dente", (mw * 0.42, 0.14, mh * 0.6), flat(WHITE), (hc.x + q * mw * 0.23, y + 0.1, mz + mh * 0.66), bevel=0.04)
            ball("lingua", (hc.x, y + 0.22, mz - mh * 0.55), (mw * 0.55, 0.3, mh * 0.45), flat("ff7f96", coat=0.6))
    else:
        tube("bocca", [(*s.front(hc.x + q * mw, mz + kind * (abs(q) ** 2 - 0.4) * mh * 1.6, 0.0), 0.05 * hs) for q in (-1, -0.5, 0, 0.5, 1)], flat(INK))
    if nose:
        p = s.front(hc.x, hc.z - 0.1 * hr.z)
        o = ball("naso", (p.x, p.y - 0.08 * hs, p.z), (0.25 * hs * nose, 0.24 * hs * nose, 0.22 * hs * nose), skin("naso", 0.5))
        k.paint(o.data, lambda p, n: k.mix(k.mix(low_c, top_c, k.step(-0.7, 0.3, n.z)), rgb("ff6a5a"), 0.3))
    if blush:
        for q in (-1, 1):
            ball("guancia", s.front(hc.x + q * 0.66 * hr.x, hc.z - 0.2 * hr.z, -0.035), (0.17 * hs, 0.07, 0.12 * hs), flat("ff8a8a"))
    m = flat(mane, coat=0.15)
    if brow is not None:
        for x, z, r in eye_list:
            q = 1 if x >= hc.x else -1
            if len(eye_list) == 1:
                pts = [(x - r, z + r * 0.98 - 0.1 * brow), (x, z + r * 1.32), (x + r, z + r * 0.98 - 0.1 * brow)]
            else:
                pts = [(x - q * r * 0.7, z + r * 1.45 + 0.2 * brow * hs), (x + q * r * 0.1, z + r * 1.58), (x + q * r * 1.1, z + r * 1.12 - 0.14 * brow * hs)]
            tube("sopracciglio", [(*s.front(a, b, 0.1), c * hs) for (a, b), c in zip(pts, (0.075, 0.115, 0.05))], m)
    if lash:
        for x, z, r in eye_list:
            q = 1 if x >= hc.x else -1
            for a in (15, 40, 65):
                d = V((q * math.cos(math.radians(a)), 0, math.sin(math.radians(a))))
                p = V((x, s.front(x, z).y - 0.12, z))
                tube("ciglio", [(*(p + d * r * 1.0), 0.04 * hs), (*(p + d * r * 1.45), 0.012)], flat(INK), per=2, seg=6)
    if hair:
        capelli(g, hair, mane)
    if beard:
        barba(g, beard, mane, length * hs, mh if kind == "o" else 0.05, wide)
        if tash:
            z = mz + (mh if kind == "o" else 0.07) + 0.1 * hs
            for q in (-1, 1):
                tube("baffo", [(*s.front(hc.x + q * 0.05, z + 0.03, 0.08), 0.12 * hs), (*s.front(hc.x + q * 0.34 * hs, z, 0.1), 0.15 * hs), (*s.front(hc.x + q * 0.68 * hs, z - 0.07, 0.09), 0.09 * hs), (*(s.front(hc.x + q * 0.8 * hr.x, z + 0.07, 0.16)), 0.02)], m)
    if specs:
        occhiali(g)


def nume(parts, tubes, color, x, z, w, right=None, left=None, shoulder=(1.0, 1.8), mouth="riso", eyes=2, beard=None, hair=None, mane=WHITE, brow=0.0, nose=1.0, blush=True,
         lash=False, length=1.0, wide=1.0, tash=True, specs=False, pattern=None, open_=0.68, h=None, **kw):
    """Un dio di un'altra forma (una nuvola, un vulcano, la luna): la faccia sta in (x, z) ed è larga w."""
    hs = w / 1.06
    if open_ == "dorme":
        open_, kw["lower"] = 0.1, 0.93
    kind, mw, mh = MOUTHS[mouth]
    mw, mh = mw * hs, mh * hs
    hr = V((w, 0.95 * w, h or w))
    er = 0.31 * hs
    row = {2: ((-0.38, 0, 1), (0.38, 0, 1)), 1: ((0, 0.08, 1.65),)}[eyes]
    eye_list = [(x + u * w, z + 0.2 * hr.z + v * w, er * q) for u, v, q in row]
    mz = z - 0.52 * hr.z
    hands = [(p[:3], p[3], (x + s * shoulder[0], -0.1, shoulder[1]), *(p[4:] or (1.0,))) for s, p in ((1, right), (-1, left)) if p]
    s = beast(parts, tubes, color, eye_list, ("o", x, mz, mw, mh) if kind == "o" else None, hands, pattern, open_=open_, pod=1.06, shine=kw.pop("shine", 0.3), **kw)
    c = V((x, s.front(x, z).y + 0.95 * w, z))
    g = SimpleNamespace(c=c, r=hr, s=s, hs=hs, ez=z + 0.2 * hr.z, mz=mz, front=s.front, eyes=eye_list, top=lambda u=0.0, out=0.0: s.top(x + u * w, c.y, out))
    faccia(g, color, mouth, kind, mw, mh, mane, brow, nose, blush, lash, hair, beard, length, wide, tash, specs)
    return g


def seduto(build="normale", seat=0.95, x=0.0, y=-0.3, rot=(0, 0, 0), size=1.0):
    """Mette seduto a `seat` di altezza il dio fatto qui dentro con legs="seduto"."""
    L = (BUILD[build] if isinstance(build, str) else build)[0]
    return posed((x, y, seat + 0.03 - L * size), rot, size)


def barba(g, style, color, l=1.3, gap=0.05, wide=1.0):
    """La barba parte da sotto la bocca e scende sulla pancia."""
    m = flat(color, coat=0.15)
    dark = flat("%02x%02x%02x" % tuple(round(int(color[i:i + 2], 16) * 0.86) for i in (0, 2, 4)), coat=0.1)
    hs, c, r = g.hs, g.c, g.r

    def root(t):
        x = c.x + t * 0.86 * r.x
        return V((x, 0, g.mz - (gap + 0.2 * hs) * (1 - t * t) + 0.42 * r.z * t * t))

    def surface(x, z, out):
        return g.s.front(x, z, out)
    if style in ("lunga", "corta", "treccia", "alghe", "punta"):
        l = l if style != "corta" else 0.45 * hs
        n = 9
        for i in sorted(range(n), key=lambda i: -abs(i - 4)):
            t = (i - 4) / 4
            a = root(t)
            end = V((c.x + t * (0.5 if style != "punta" else 0.12) * wide * hs, 0, a.z - l * (1 - 0.5 * t * t)))
            mid = V((c.x + t * 0.8 * wide * hs, 0, (a.z + end.z) / 2))
            a = surface(a.x, a.z, 0.04)
            y = min(surface(mid.x, mid.z, 0.14).y, a.y + 0.1)
            y2 = min(surface(end.x, end.z, 0.16).y, y + 0.25)
            w = 0.09 * math.sin(i * 2.1) * hs if style != "alghe" else 0.2 * (-1) ** i * hs
            tube("ciocca", [(a.x, a.y, a.z, 0.2 * hs), (mid.x + w, y - 0.05 * (1 - abs(t)), mid.z, 0.24 * hs), (end.x + w * 0.4, y2 - 0.05 * (1 - abs(t)), end.z + 0.12 * hs, 0.14 * hs), (end.x - w, y2 - 0.08, end.z - 0.1 * hs, 0.02)], dark if i % 2 else m)
        if style == "treccia":
            z = g.mz - gap - l * 0.55
            y = min(surface(c.x, z, 0.3).y, c.y - r.y)
            for i in range(4):
                for q in (-1, 1):
                    ball("treccia", (c.x + q * 0.13 * hs, y - 0.12 - 0.02 * (i % 2 == (q > 0)), z - i * 0.3 * hs), (0.21 * hs, 0.17 * hs, 0.22 * hs), m if q > 0 else dark, (0, q * 25, 0))
            lathe("anello", [(0.16, -0.1), (0.24, -0.1), (0.24, 0.1), (0.16, 0.1), (0.16, -0.1)], gold(), (c.x, y - 0.12, z - 1.2 * hs))
            ball("nappa", (c.x, y - 0.12, z - 1.45 * hs), (0.2 * hs, 0.16, 0.24 * hs), m)
    elif style in ("riccia", "nuvola", "foglie"):
        rng = random.Random(7)
        rows = max(2, round(l / 0.32))
        for j in range(rows):
            u = j / (rows - 1)
            n = 7 - round(4 * u * u)
            for i in range(n):
                t = (i / (n - 1) * 2 - 1) if n > 1 else 0
                a = root(t * (1 - 0.1 * u))
                x = c.x + (a.x - c.x) * (1 - 0.35 * u) * wide
                z = a.z - (l - 0.2) * u * (1 - 0.35 * t * t) - 0.05
                p = surface(x, z, 0.1)
                p.y = min(p.y, c.y - r.y * 0.72 * math.sqrt(max(0.05, 1 - (t * 0.86) ** 2)))
                if style == "foglie":
                    ball("foglia", p + V((0, -0.05 * u, 0)), (0.17 * hs, 0.08, 0.3 * hs), m if (i + j) % 2 else dark, (-18, t * 28 + rng.uniform(-14, 14), 0))
                else:
                    ball("ricciolo", p, (0.25 if style == "riccia" else 0.34) * hs * rng.uniform(0.9, 1.12), m if (i + j) % 2 or style == "nuvola" else dark)


def capelli(g, style, color):
    m = flat(color, coat=0.15)
    c, r, hs = g.c, g.r, g.hs
    if style == "lati":
        for q in (-1, 1):
            for x, y, z, w in ((0.98, 0.2, 0.42, 0.27), (1.1, 0.25, 0.12, 0.3), (1.02, 0.3, -0.2, 0.25)):
                ball("ciuffo", c + V((q * x * r.x, y * hs, z * r.z)), w * hs, m)
    elif style in ("chignon", "lunga", "liscia", "ricci"):
        ball("chioma", c + V((0, 0.3 * hs, 0.2 * r.z)), (1.12 * r.x, 1.02 * r.y, 1.04 * r.z), m)
        if style == "chignon":
            ball("crocchia", c + V((0, 0.2, 1.38 * r.z)), (0.5 * hs, 0.46 * hs, 0.42 * hs), m)
            tube("elastico", [(c.x + math.cos(a * math.tau / 12) * 0.36 * hs, c.y + 0.2 + math.sin(a * math.tau / 12) * 0.36 * hs, c.z + 1.1 * r.z, 0.08) for a in range(13)], gold(), per=2, seg=8)
        if style == "ricci":
            for i in range(9):
                a = math.radians(i * 22.5)
                ball("riccio", c + V((math.cos(a) * 1.02 * r.x, -0.28 * hs * math.sin(a), 0.3 * r.z + math.sin(a) * 0.72 * r.z)), 0.3 * hs, m)
        if style == "lunga":
            for q in (-1, 1):
                for i in range(2):
                    tube("ciocca", [(*(c + V((q * (0.98 + 0.12 * i) * r.x, 0.1 + 0.2 * i, 0.4 * r.z))), 0.25 * hs), (*(c + V((q * (1.22 + 0.1 * i) * r.x, 0.0 + 0.2 * i, -0.5 * r.z))), 0.25 * hs), (*(c + V((q * (1.02 + 0.3 * i) * r.x, -0.05 + 0.2 * i, -1.5 * r.z))), 0.05)], m)
    elif style == "ciuffo":
        for q in (-0.3, 0, 0.3):
            p = g.top(q * 0.4, -0.05)
            tube("ciuffo", [(*p, 0.12 * hs), (p.x + q * 0.5, p.y - 0.1, p.z + 0.35 * hs, 0.09 * hs), (p.x + q * 1.4, p.y - 0.2, p.z + 0.42 * hs, 0.02)], m)
    elif style == "bigodini":
        ball("chioma", c + V((0, 0.2 * hs, 0.24 * r.z)), (1.1 * r.x, 1.02 * r.y, 1.02 * r.z), m)
        for i in range(5):
            a = math.radians(30 + i * 30)
            lathe("bigodino", [(0, -0.36), (0.26, -0.36), (0.22, -0.26), (0.22, 0.26), (0.26, 0.36), (0, 0.36)], flat((PINK, "6ad0e0")[i % 2], coat=0.4), c + V((math.cos(a) * r.x * 1.05, -0.1, 0.15 * r.z + math.sin(a) * r.z * 0.98)), (0, 90 - 0 + 90 - math.degrees(a) - 90, 0), seg=16)


def occhiali(g, color=GOLD, lens=None, drop=0.0):
    m = flat(color, coat=0.8)
    pts = []
    for x, z, r in g.eyes:
        p = g.front(x, z, r * 0.82)
        pts.append(p)
        q = r * 1.22
        tube("montatura", [(p.x + math.cos(a * math.tau / 16) * q, p.y, p.z - drop + math.sin(a * math.tau / 16) * q, 0.05) for a in range(17)], m, per=2, seg=8)
        if lens:
            lathe("lente", [(0, 0), (q, 0), (q, 0.05), (0, 0.08)], flat(lens, coat=0.9), (p.x, p.y, p.z - drop), (90, 0, 0), seg=24)
    if len(pts) > 1:
        a, b = pts[0], pts[-1]
        r = g.eyes[0][2] * 1.2
        tube("ponte", [(a.x + r, a.y - 0.02, a.z - drop, 0.05), (0.5 * (a.x + b.x), a.y - 0.1, a.z - drop + 0.06, 0.05), (b.x - r, b.y - 0.02, b.z - drop, 0.05)], m, per=3, seg=8)


# i cinque accessori del set (SPEC §7.1) e gli altri cappelli

def alloro(at, size=1.0, rot=(0, 0, 0), color=None, r=0.95):
    """La corona d'alloro, aperta davanti: `at` è la cima della testa."""
    t = empty(at, rot, size)
    m = flat(color, coat=0.6) if color else gold(0.7)
    for q in (-1, 1):
        for i in range(7):
            a = math.radians(-78 + i * 26)
            p = V((q * math.cos(a) * r, math.sin(a) * r * 0.9, 0.05 + 0.02 * (i % 2)))
            for up in (-1, 1):
                ball("foglia", p + V((0, 0, up * 0.13)), (0.14, 0.09, 0.26), m, (-24 if i < 3 else 0, q * (62 if up > 0 else 118), 0)).parent = t
    return t


def fulmine(at, rot=(0, 0, 0), size=1.0, color=GOLD, parent=None, thick=0.16, glow=0):
    """Un fulmine piatto alto 2, centrato, rivolto verso -Y."""
    pts = ((0.12, 1.0), (-0.52, -0.1), (-0.06, -0.1), (-0.3, -1.0), (0.52, 0.22), (0.08, 0.22), (0.46, 1.0))
    bm = bmesh.new()
    front = [bm.verts.new((x, -thick / 2, z)) for x, z in pts]
    back = [bm.verts.new((x, thick / 2, z)) for x, z in pts]
    bm.faces.new(front)
    bm.faces.new(back[::-1])
    for i in range(len(pts)):
        j = (i + 1) % len(pts)
        bm.faces.new((front[i], back[i], back[j], front[j]))
    o = k.link("fulmine", k.mesh_of(bm), flat(color, coat=0 if glow else 0.7, glow=glow))
    o.data.shade_flat()
    o.scale = (size,) * 3
    return k.place(o, at, rot, parent)


def tempietto(at, size=1.0, rot=(0, 0, 0), color=WHITE, roof=GOLD, n=4):
    t = empty(at, rot, size)
    for i in range(2):
        box("gradino", (2.4 - i * 0.3, 1.3 - i * 0.2, 0.14), flat(color), (0, 0, 0.07 + i * 0.14), parent=t, bevel=0.02)
    box("cella", (1.4, 0.7, 1.1), flat("7a5a9a"), (0, 0.1, 0.8), parent=t, bevel=0.01)
    for i in range(n):
        x = (i / (n - 1) - 0.5) * 1.75
        lathe("colonna", [(0, 0), (0.15, 0), (0.15, 0.08), (0.11, 0.14), (0.1, 1.0), (0.16, 1.1), (0, 1.1)], flat(color), (x, -0.38, 0.28), seg=16, parent=t)
    box("trave", (2.2, 1.15, 0.16), flat(color), (0, 0, 1.46), parent=t, bevel=0.02)
    bm = bmesh.new()
    a = [bm.verts.new((x, -0.62, z)) for x, z in ((-1.25, 0), (1.25, 0), (0, 0.62))]
    b = [bm.verts.new((v.co.x, 0.62, v.co.z)) for v in a]
    bm.faces.new(a)
    bm.faces.new(b[::-1])
    for i in range(3):
        bm.faces.new((a[i], b[i], b[(i + 1) % 3], a[(i + 1) % 3]))
    o = k.link("tetto", k.mesh_of(bm), flat(roof, coat=0.5))
    o.data.shade_flat()
    k.place(o, (0, 0, 1.54), (0, 0, 0), t)
    ball("rosone", (0, -0.64, 1.76), (0.16, 0.05, 0.16), flat(color)).parent = t
    return t


def aureola(g, tilt=(16, 0, 0), up=0.35, r=0.62, dx=0.0):
    p = g.top(0, up)
    t = halo((p.x + dx, p.y, p.z), r, tilt, "ffdc3a", 0.17)
    return t


def berretto(g, color=BLUE, side=1, size=0.95):
    p = g.top(0, -0.05)
    nightcap(p, size * g.hs, color, side)
    ball("pompon", (p.x + 1.35 * side * size * g.hs, p.y - 0.2, p.z + 0.05 * size * g.hs), 0.27 * size * g.hs, gold(0.4))
    lathe("risvolto", [(0.76, -0.14), (0.9, -0.14), (0.9, 0.12), (0.72, 0.16), (0.72, -0.1)], gold(0.4), (p.x, p.y, p.z - 0.2 * g.hs)).scale = (g.hs,) * 3


def raggi(g, n=11, size=1.0, color=GOLD):
    """La raggiera di un dio del sole, dietro la testa."""
    c = g.c + V((0, 0.35, 0.05))
    lathe("disco", [(0, -0.05), (1.28, -0.05), (1.28, 0.05), (0, 0.05)], flat(color, coat=0.6), c, (90, 0, 0)).scale = (g.hs * size,) * 3
    for i in range(n):
        a = math.radians(-30 + i * 240 / (n - 1))
        d = V((math.cos(a), 0, math.sin(a)))
        l = (2.0 if i % 2 else 1.72) * size * g.hs
        tube("raggio", [(*(c + d * 1.15 * size * g.hs), 0.2 * g.hs), (*(c + d * l), 0.02)], flat(color, coat=0.6), per=2, seg=10)


def elmetto(at, size=1.0, rot=(0, 0, 0), color="ffd23a"):
    t = empty(at, rot, size)
    lathe("casco", [(0, 0.62), (0.4, 0.58), (0.78, 0.32), (0.92, -0.1), (0.8, -0.1), (0, 0.4)], flat(color, coat=0.7), parent=t)
    lathe("tesa", [(0.8, -0.14), (1.18, -0.16), (1.18, -0.08), (0.88, -0.02)], flat(color, coat=0.7), parent=t)
    tube("cresta", [(0, -0.82, 0.22, 0.09), (0, -0.4, 0.56, 0.1), (0, 0.3, 0.6, 0.1)], flat(color, coat=0.7)).parent = t
    return t


def coppola(at, size=1.0, rot=(0, 0, 0), color="6a7a9a"):
    t = empty(at, rot, size)
    ball("coppola", (0, 0.08, 0.1), (1.0, 1.02, 0.4), flat(color)).parent = t
    ball("visiera", (0, -0.86, -0.02), (0.62, 0.42, 0.1), flat(color), (12, 0, 0)).parent = t
    ball("bottone", (0, 0.05, 0.5), 0.1, flat(color)).parent = t
    return t


def fazzoletto(at, size=1.0, color=WHITE, rot=(0, 0, 0)):
    """Il fazzoletto coi quattro nodi."""
    t = empty(at, rot, size)
    lathe("fazzoletto", [(0, 0.42), (0.5, 0.32), (0.86, 0.0), (0.92, -0.16), (0.8, -0.1), (0, 0.3)], flat(color), parent=t)
    for a in (45, 135, 225, 315):
        d = V((math.cos(math.radians(a)), math.sin(math.radians(a)), 0))
        ball("nodo", d * 0.95 + V((0, 0, -0.08)), 0.14, flat(color)).parent = t
        tube("cocca", [(*(d * 1.0 + V((0, 0, -0.06))), 0.05), (*(d * 1.25 + V((0, 0, 0.14))), 0.12)], flat(color), per=2, seg=10).parent = t
    return t


def corna(g, color=GOLD, size=1.0):
    """I palchi di un dio dei boschi."""
    for q in (-1, 1):
        p = g.top(q * 0.45, -0.1)
        a = [p, p + V((q * 0.35, 0, 0.55)) * size, p + V((q * 0.95, -0.05, 1.0)) * size, p + V((q * 0.95, -0.1, 1.6)) * size]
        tube("palco", [(*a[0], 0.16 * size), (*a[1], 0.14 * size), (*a[2], 0.11 * size), (*a[3], 0.03)], flat(color, coat=0.5))
        for u, d in ((a[1], (0.0, -0.05, 0.6)), (a[2], (0.5, -0.05, 0.25))):
            tube("punta", [(*u, 0.1 * size), (*(u + V((q * d[0], d[1], d[2])) * size), 0.025)], flat(color, coat=0.5), per=3, seg=10)


# ---------------------------------------------------------------- gli animali

def piccione(at, face=1, size=1.0, color="9aa6c4", fly=False, peck=False, rot=0, hat=None, look=None):
    """Un piccione di profilo: face 1 guarda a destra."""
    with posed(at, (0, rot, 0), (size * face, size, size)):
        m, w = flat(color, coat=0.2), flat("7480a4")
        ball("piccione", (0, 0, 0.5), (0.52, 0.36, 0.36), m, (0, -18, 0))
        h = V((0.62, -0.02, 0.45)) if peck else V((0.46, -0.02, 1.02))
        tube("collo", [(0.28, 0, 0.6, 0.26), (0.45, 0, 0.62, 0.2), (*h, 0.17)] if peck else [(0.28, 0, 0.6, 0.26), (0.42, 0, 0.82, 0.2), (*h, 0.17)], flat("4fa88a", coat=0.7))
        ball("testa", h, 0.23, m)
        d = V((0.3, 0, -0.18)) if peck else V((0.36, 0, -0.04))
        tube("becco", [(*(h + d * 0.55), 0.08), (*(h + d * 1.15), 0.01)], flat("ffb02e"), per=2, seg=10)
        ball("occhio", h + V((0.07, -0.17, 0.06)), 0.1, flat(WHITE))
        ball("pupilla", h + V((0.09, -0.25, 0.06)), 0.05, flat(INK))
        tube("coda", [(-0.4, 0, 0.36, 0.2), (-0.95, 0, 0.22, 0.17)], w, per=2, squash=0.5)
        if fly:
            for y, a in ((-0.2, 1.0), (0.25, 0.75)):
                tube("ala", [(0.1, y, 0.65, 0.18), (-0.1, y * 2, 1.15 * a + 0.2, 0.3), (-0.55, y * 2.4, 1.7 * a + 0.1, 0.05)], w, squash=0.4)
        else:
            ball("ala", (-0.12, -0.3, 0.54), (0.42, 0.1, 0.23), w, (0, -14, 0))
            for x in (-0.05, 0.12):
                tube("zampa", [(x, -0.08, 0.25, 0.04), (x, -0.08, 0.02, 0.04), (x + 0.16, -0.1, 0.02, 0.035)], flat("ff7a5a"), per=2, seg=6)
        if hat:
            hat((h.x, h.y, h.z + 0.18))


def gallina(at, face=1, size=1.0, color=WHITE):
    with posed(at, (0, 0, 0), (size * face, size, size)):
        m = flat(color)
        ball("gallina", (0, 0, 0.6), (0.62, 0.48, 0.48), m)
        tube("collo", [(0.3, 0, 0.75, 0.32), (0.5, 0, 1.2, 0.2), (0.52, 0, 1.4, 0.2)], m)
        for a in (120, 145, 165):
            d = V((math.cos(math.radians(a)), 0, math.sin(math.radians(a))))
            tube("coda", [(-0.35, 0, 0.75, 0.2), (*(V((-0.4, 0, 0.75)) + d * 0.7), 0.06)], m, per=3)
        ball("ala", (-0.08, -0.42, 0.64), (0.4, 0.12, 0.26), flat("e8d4c0"), (0, -12, 0))
        for x in (0.4, 0.54, 0.66):
            ball("cresta", (x, 0, 1.66 - abs(x - 0.54) * 0.6), 0.12, flat(RED))
        ball("bargiglio", (0.74, -0.04, 1.18), (0.08, 0.07, 0.13), flat(RED))
        tube("becco", [(0.68, 0, 1.4, 0.1), (0.94, 0, 1.34, 0.01)], flat("ffb02e"), per=2, seg=10)
        ball("occhio", (0.58, -0.17, 1.46), 0.09, flat(INK))
        for x in (-0.1, 0.15):
            tube("zampa", [(x, -0.1, 0.25, 0.05), (x, -0.1, 0.02, 0.05), (x + 0.2, -0.12, 0.02, 0.04)], flat("ffb02e"), per=2, seg=6)


def gatto(at, size=1.0, color="ff9a4a", rot=0, sleep=False, face=1):
    with posed(at, (0, 0, rot), (size * face, size, size)):
        m = flat(color)
        if sleep:
            ball("gatto", (0, 0, 0.35), (0.75, 0.5, 0.36), m)
            c = V((0.55, -0.25, 0.42))
            tube("coda", [(-0.65, 0, 0.3, 0.13), (-0.5, -0.5, 0.15, 0.12), (0.1, -0.6, 0.13, 0.08)], m)
        else:
            tube("gatto", [(0, 0.1, 0.35, 0.45), (0, 0, 0.8, 0.34), (0, -0.05, 1.1, 0.22)], m)
            for q in (-1, 1):
                tube("zampa", [(q * 0.18, -0.25, 0.7, 0.13), (q * 0.18, -0.38, 0.1, 0.13)], m, per=3)
            tube("coda", [(0.3, 0.3, 0.2, 0.12), (0.85, 0.2, 0.35, 0.11), (0.95, 0.1, 0.9, 0.07)], m)
            c = V((0, -0.1, 1.35))
        ball("testa", c, (0.4, 0.35, 0.34), m)
        for q in (-1, 1):
            tube("orecchio", [(*(c + V((q * 0.24, 0, 0.2))), 0.14), (*(c + V((q * 0.32, 0, 0.52))), 0.01)], m, per=2, seg=10)
            if sleep:
                tube("occhio", [(*(c + V((q * 0.22, -0.32, 0.06))), 0.025), (*(c + V((q * 0.14, -0.35, 0.02))), 0.03), (*(c + V((q * 0.06, -0.34, 0.06))), 0.025)], flat(INK), per=3, seg=6)
            else:
                ball("occhio", c + V((q * 0.16, -0.3, 0.05)), (0.1, 0.06, 0.12), flat("d8f04a"))
                ball("pupilla", c + V((q * 0.16, -0.36, 0.05)), (0.035, 0.03, 0.09), flat(INK))
        ball("naso", c + V((0, -0.36, -0.06)), 0.05, flat("ff6a8a"))
        for a in (-0.1, 0.25):
            tube("riga", [(-0.12, c.y - 0.12, c.z + 0.3, 0.03), (0.12, c.y - 0.12, c.z + 0.3, 0.03)], flat("c8602a"), per=2, seg=6) if a > 0 and not sleep else None


# ---------------------------------------------------------------- gli oggetti

def colonna(at, h=6.0, r=0.6, color=WHITE, broken=False, cap=True, ivy=False, parent=None):
    t = empty(at)
    t.parent = parent
    m = flat(color)
    box("base", (r * 2.7, r * 2.7, 0.3), m, (0, 0, 0.15), parent=t, bevel=0.04)
    lathe("toro", [(0, 0.3), (r * 1.25, 0.3), (r * 1.25, 0.5), (r, 0.6), (r * 0.9, h), (0, h)], m, seg=20, parent=t)
    shade = flat("%02x%02x%02x" % tuple(round(int(color[i:i + 2], 16) * 0.84) for i in (0, 2, 4)))
    for i in range(5):
        a = math.radians(-90 + (i - 2) * 32)
        tube("scanalatura", [(math.cos(a) * r * 0.98, math.sin(a) * r * 0.98, 0.8, 0.07 * r * 1.6), (math.cos(a) * r * 0.9, math.sin(a) * r * 0.9, h - 0.2, 0.07 * r * 1.6)], shade, per=2, seg=8).parent = t
    if broken:
        for a, z in ((0.2, 0.3), (2.0, 0.5), (3.9, 0.15)):
            o = lathe("rottura", [(0, 0), (r * 0.55, 0), (0, z * 1.4)], m, (math.cos(a) * r * 0.35, math.sin(a) * r * 0.35, h - 0.05), seg=5)
            o.parent = t
    elif cap:
        for q in (-1, 1):
            lathe("voluta", [(0, -r * 0.9), (r * 0.42, -r * 0.9), (r * 0.42, r * 0.9), (0, r * 0.9)], gold(0.5), (q * r * 0.95, 0, h + 0.1), (90, 0, 0), seg=20, parent=t)
        box("abaco", (r * 2.8, r * 2.4, 0.28), m, (0, 0, h + r * 0.5 + 0.2), parent=t, bevel=0.04)
    if ivy:
        pts = [(math.cos(a) * r * 1.08, -abs(math.sin(a)) * r * 1.08, 0.4 + a * h / 14) for a in [i * 0.7 for i in range(16)]]
        for i, p in enumerate(pts):
            ball("edera", p, (0.2, 0.09, 0.17), flat(("4fae5c", "3a8a4a")[i % 2]), (0, i * 40, 0)).parent = t
    return t


def panchina(at=(0, 0, 0), w=3.6, color="3f9a6a", seat=0.95, rot=(0, 0, 0), legs="4a4468"):
    """La panchina: il sedile sta a `seat`, lo schienale dietro."""
    t = empty(at, rot)
    for i in range(3):
        box("asse", (w, 0.3, 0.12), flat(color, coat=0.3), (0, -0.4 + i * 0.36, seat - 0.06), parent=t, bevel=0.03)
    for i in range(3):
        box("schienale", (w, 0.12, 0.3), flat(color, coat=0.3), (0, 0.6 + i * 0.07, seat + 0.5 + i * 0.4), (-8, 0, 0), parent=t, bevel=0.03)
    for q in (-1, 1):
        x = q * (w / 2 - 0.3)
        tube("gamba", [(x, 0.75, seat + 1.5, 0.08), (x, 0.5, seat, 0.09), (x, 0.65, 0, 0.09)], flat(legs, coat=0.5), per=2, seg=10).parent = t
        tube("gamba", [(x, 0.4, seat - 0.14, 0.08), (x, -0.5, seat - 0.14, 0.09), (x, -0.55, 0, 0.09)], flat(legs, coat=0.5), per=2, seg=10).parent = t
        tube("bracciolo", [(x, 0.6, seat + 0.65, 0.07), (x, -0.4, seat + 0.6, 0.08), (x, -0.5, seat, 0.07)], flat(legs, coat=0.5), seg=10).parent = t
    return t


def boccia(at, r=0.36, color=RED, line=True):
    ball("boccia", at, r, flat(color, coat=0.8))
    if line:
        x, y, z = at
        for a in (-0.16, 0.16):
            q = math.sqrt(1 - (a / 0.36) ** 2) if a else 1
            tube("rigatura", [(x + math.cos(i * math.tau / 16) * r * q * 1.0, y + math.sin(i * math.tau / 16) * r * q * 1.0, z + a * r / 0.36, 0.025) for i in range(17)], gold(0.4), per=1, seg=6)


def griglia(at, size=1.0, rot=(0, 0, 0), color=RED, food=True, fire=True):
    t = empty(at, rot, size)
    for a in (90, 210, 330):
        q = math.radians(a)
        tube("gamba", [(math.cos(q) * 0.5, math.sin(q) * 0.5, 1.1, 0.06), (math.cos(q) * 0.85, math.sin(q) * 0.85, 0, 0.06)], flat("4a4468"), per=2, seg=8).parent = t
    lathe("braciere", [(0, 0.95), (0.6, 1.0), (0.95, 1.3), (1.05, 1.62), (0.92, 1.62), (0, 1.3)], flat(color, coat=0.7), parent=t)
    lathe("brace", [(0, 1.45), (0.94, 1.45), (0.94, 1.5), (0, 1.52)], flat("ff8a2e", glow=1), parent=t)
    if fire:
        for x, s in ((-0.5, 0.36), (0.45, 0.42), (0, 0.3)):
            flame((x, 0.2, 1.45), size=s).parent = t
    for i in range(-3, 4):
        w = math.sqrt(1 - (i / 4) ** 2)
        tube("filo", [(-w, i * 0.26, 1.66, 0.035), (w, i * 0.26, 1.66, 0.035)], flat("5a5470"), per=2, seg=6).parent = t
    if food:
        for x, y in ((-0.45, -0.45), (0.05, -0.55), (0.5, -0.3)):
            tube("salsiccia", [(x - 0.2, y, 1.78, 0.12), (x, y - 0.06, 1.8, 0.14), (x + 0.2, y, 1.78, 0.12)], flat("c8503a", coat=0.6)).parent = t
    return t


def poltrona(at=(0, 0, 0), color="c8485a", size=1.0, rot=(0, 0, 0), seat=0.85):
    t = empty(at, rot, size)
    m = flat(color, coat=0.1)
    for a, s in (((0, 0.05, seat - 0.4), (1.3, 1.1, 0.42)), ((0, 0.95, seat + 0.95), (1.35, 0.38, 1.35)), ((-1.35, -0.05, seat), (0.34, 1.15, 0.72)), ((1.35, -0.05, seat), (0.34, 1.15, 0.72))):
        block("poltrona", a, s, m, n=4).parent = t
    for x in (-0.55, 0, 0.55):
        for z in (0.7, 1.4):
            ball("bottone", (x, 0.56, seat + z), 0.08, gold()).parent = t
    return t


def bastone(at, rot=(0, 0, 0), size=1.0, color="8c4a2b"):
    """Il bastone da passeggio: la punta sta nell'origine, il manico curvo a z = 2."""
    t = empty(at, rot, size)
    tube("bastone", [(0, 0, 0, 0.07), (0, 0, 1.0, 0.08), (0, 0, 1.8, 0.08), (0.12, 0, 2.05, 0.09), (0.38, 0, 2.05, 0.09), (0.5, 0, 1.82, 0.08)], flat(color, coat=0.5)).parent = t
    ball("puntale", (0, 0, 0.02), 0.1, gold()).parent = t
    return t


def giornale(at, rot=(0, 0, 0), size=1.0, w=1.9, h=1.4, pic="4a90d9"):
    """Un giornale aperto, senza scritte: righe e una foto."""
    t = empty(at, rot, size)
    for q in (-1, 1):
        p = empty((q * w * 0.25, 0, 0), (0, 0, q * 14))
        p.parent = t
        box("pagina", (w / 2, 0.04, h), flat("f4ecd8"), parent=p, bevel=0.01)
        box("testata", (w * 0.4, 0.06, 0.14), flat("5a5470"), (0, 0, h * 0.4), parent=p, bevel=0.005)
        if q > 0:
            box("foto", (w * 0.38, 0.06, h * 0.32), flat(pic), (0, 0, h * 0.12), parent=p, bevel=0.005)
        for i in range(5 if q < 0 else 2):
            box("riga", (w * (0.38 - 0.08 * (i % 2)), 0.055, 0.05), flat("a8a0b0"), (0, 0, (h * 0.24 if q < 0 else -h * 0.14) - i * 0.17), parent=p, bevel=0.003)
    return t


def carta(at, rot=(0, 0, 0), size=1.0, seme="sole", parent=None, back=False):
    """Una carta da gioco inventata, rivolta verso -Y."""
    t = empty(at, rot, size)
    t.parent = parent
    box("carta", (0.8, 0.04, 1.15), flat("c8405a" if back else WHITE), parent=t, bevel=0.02)
    if back:
        box("dorso", (0.6, 0.05, 0.95), flat("ffd9a0"), parent=t, bevel=0.02)
    elif seme == "sole":
        ball("sole", (0, -0.03, 0), (0.2, 0.03, 0.2), flat("ffb02e")).parent = t
        for i in range(8):
            a = i * 45
            box("raggio", (0.07, 0.05, 0.14), flat("ffb02e"), (math.sin(math.radians(a)) * 0.29, -0.01, math.cos(math.radians(a)) * 0.29), (0, a, 0), parent=t, bevel=0.005)
    elif seme == "fulmine":
        fulmine((0, -0.04, 0), size=0.4, color="4a90ff", parent=t, thick=0.06)
    elif seme == "foglia":
        ball("foglia", (0, -0.03, 0.05), (0.18, 0.03, 0.34), flat(GREEN)).parent = t
    else:
        ball("luna", (0, -0.03, 0), (0.28, 0.03, 0.28), flat(PURPLE)).parent = t
        ball("luna", (0.13, -0.05, 0.06), (0.22, 0.03, 0.22), flat(WHITE)).parent = t
    return t


def ventaglio(at, semi, rot=0, size=1.0, backs=False):
    """Le carte in mano, a ventaglio."""
    n = len(semi)
    t = empty(at, (0, rot, 0), size)
    for i, s in enumerate(semi):
        a = (i - (n - 1) / 2) * 20
        carta((math.sin(math.radians(a)) * 0.9, -0.05 * i, math.cos(math.radians(a)) * 0.9 - 0.4), (0, a, 0), 1.0, s, t, backs)
    return t


def tavolo(at=(0, -1.6, 0), r=1.5, h=1.5, color="c8743c", cloth=None):
    x, y, z = at
    lathe("piede", [(0, 0), (0.6, 0), (0.6, 0.12), (0.16, 0.3), (0.16, h), (0, h)], flat("4a4468", coat=0.4), at)
    lathe("piano", [(0, h - 0.16), (r, h - 0.16), (r + 0.06, h - 0.08), (r, h), (0, h)], flat(color, coat=0.4), at)
    if cloth:
        lathe("tovaglia", [(0, h + 0.02), (r + 0.05, h + 0.02), (r + 0.12, h - 0.45), (r + 0.06, h - 0.45), (r, h - 0.02)], flat(cloth), at)


def lettera(at, rot=(0, 0, 0), size=1.0, wings=True, seal=PINK, color=WHITE):
    """Una preghiera: una busta con le ali."""
    t = envelope(at, rot, size, color, seal)
    if wings:
        for q in (-1, 1):
            for a, l in ((55, 0.62), (30, 0.55), (5, 0.42)):
                d = V((q * math.cos(math.radians(a)), 0.05, math.sin(math.radians(a))))
                tube("ala", [(q * 0.5, 0.03, 0.1, 0.1), (*(V((q * 0.5, 0.03, 0.1)) + d * l * 0.6), 0.15), (*(V((q * 0.5, 0.03, 0.1)) + d * l * 1.1), 0.02)], flat("cfe6ff"), per=4, seg=10, squash=0.5).parent = t
    return t


def lettere(spots, seed=1, wings=True):
    rng = random.Random(seed)
    for i, p in enumerate(spots):
        lettera(p[:3], (rng.uniform(-12, 12), rng.uniform(-28, 28), rng.uniform(-14, 14)), p[3] if len(p) > 3 else 0.7, wings, (PINK, "ffb02e", TEAL, PURPLE)[i % 4], (WHITE, "fff0b8", "ffd9e4", "d8f0ff")[i % 4])


def mucchio(at, w=1.6, h=1.2, n=26, seed=2, d=0.7):
    """Un mucchio di buste."""
    rng = random.Random(seed)
    x, y, z = at
    ball("mucchio", (x, y + 0.1, z), (w * 0.92, d * 0.9, h * 0.86), flat("d8c8e0"))
    for i in range(n):
        a = rng.uniform(0.05, math.pi - 0.05)
        q = rng.uniform(0.2, 1.0)
        envelope((x + math.cos(a) * w * q, y - d * math.sqrt(max(0, 1 - q * q * 0.9)) * rng.uniform(0.8, 1.05), z + math.sin(a) * h * q), (rng.uniform(-50, -10), rng.uniform(-50, 50), rng.uniform(-20, 20)), rng.uniform(0.5, 0.65), (WHITE, "fff0b8", "ffd9e4", "d8f0ff")[i % 4], (PINK, "ffb02e", TEAL, PURPLE)[i % 4])


def ortaggi(at, kind="pomodoro", size=1.0):
    t = empty(at, (0, 0, 0), size)
    if kind == "pomodoro":
        tube("paletto", [(0, 0.05, 0, 0.05), (0, 0.05, 2.3, 0.05)], flat("c98a3c"), per=2, seg=8).parent = t
        for i in range(8):
            q = -1 if i % 2 else 1
            ball("foglia", (q * 0.3, -0.05, 0.4 + i * 0.24), (0.34, 0.12, 0.17), flat(("4fae5c", "3f9a4a")[i % 2]), (0, -q * 24, 0)).parent = t
        for x, z in ((-0.28, 0.6), (0.3, 0.95), (-0.25, 1.35), (0.2, 1.7)):
            ball("pomodoro", (x, -0.24, z), 0.2, flat("ff4a3a", coat=0.8)).parent = t
    elif kind == "cavolo":
        ball("cavolo", (0, 0, 0.32), 0.36, flat("b8e07a")).parent = t
        for i in range(7):
            a = i * math.tau / 7
            ball("foglia", (math.cos(a) * 0.36, math.sin(a) * 0.36, 0.24), (0.3, 0.12, 0.34), flat("6fbf5a"), (0, 0, math.degrees(a) + 90)).parent = t
    elif kind == "zucca":
        for i in range(7):
            a = i * math.tau / 7
            ball("spicchio", (math.cos(a) * 0.26, math.sin(a) * 0.26, 0.4), (0.3, 0.3, 0.4), flat("ff8a2e", coat=0.3)).parent = t
        tube("picciolo", [(0, 0, 0.75, 0.1), (0.08, 0, 1.0, 0.07)], flat("4f8a3a"), per=3, seg=8).parent = t
    else:
        for i in range(5):
            a = (i - 2) * 24
            tube("ciuffo", [(0, 0, 0.05, 0.07), (math.sin(math.radians(a)) * 0.6, -0.05, math.cos(math.radians(a)) * 0.6, 0.04)], flat("5fc85a"), per=3, seg=8).parent = t
        ball("carota", (0, 0, 0.0), (0.18, 0.18, 0.12), flat("ff8a34")).parent = t
    return t


def annaffiatoio(at, rot=(0, 0, 0), size=1.0, color="4a90d9", rain=None):
    """L'annaffiatoio, col becco verso -X."""
    t = empty(at, rot, size)
    lathe("corpo", [(0, 0), (0.45, 0), (0.42, 0.75), (0, 0.75)], flat(color, coat=0.6), parent=t)
    tube("becco", [(-0.35, 0, 0.2, 0.12), (-0.8, 0, 0.55, 0.08), (-1.05, 0, 0.9, 0.08)], flat(color, coat=0.6)).parent = t
    ball("doccia", (-1.12, 0, 0.98), (0.12, 0.2, 0.2), gold()).parent = t
    tube("manico", [(0.35, 0, 0.65, 0.07), (0.75, 0, 0.75, 0.07), (0.7, 0, 0.25, 0.07), (0.4, 0, 0.15, 0.07)], flat(color, coat=0.6)).parent = t
    return t


def transenna(at, w=2.6, rot=(0, 0, 0), h=1.5):
    t = empty(at, rot)
    for z in (h - 0.3, h - 0.95):
        box("asse", (w, 0.12, 0.42), flat(WHITE), (0, 0, z), parent=t, bevel=0.03)
        n = round(w / 0.5)
        for i in range(n):
            if i % 2 == 0:
                box("banda", (w / n * 0.98, 0.14, 0.43), flat(RED), ((i + 0.5) * w / n - w / 2, 0, z), parent=t, bevel=0.03)
    for q in (-1, 1):
        for y in (-0.35, 0.35):
            tube("gamba", [(q * w * 0.42, 0, h, 0.06), (q * w * 0.42, y, 0, 0.06)], flat("6a6484"), per=2, seg=8).parent = t
    return t


def escavatore(at, size=1.0, color="ffb91e", face=1, arm=((1.0, 2.0), (2.4, 3.4), (3.4, 1.9)), rot=0):
    """Una ruspa di profilo col braccio verso destra."""
    t = empty(at, (0, 0, rot), size)
    t.scale = (size * face, size, size)
    m, dk = flat(color, coat=0.5), flat("3a3450", coat=0.3)
    block("cingolo", (0, -0.5, 0.42), (1.55, 0.35, 0.42), dk, n=4).parent = t
    for i in range(4):
        lathe("rullo", [(0, 0), (0.25, 0), (0.25, 0.1), (0, 0.1)], flat(STEEL), (-0.95 + i * 0.63, -0.84, 0.42), (90, 0, 0), seg=16, parent=t)
    box("pianale", (2.9, 1.5, 0.75), m, (-0.1, 0, 1.25), parent=t, bevel=0.12)
    box("cabina", (1.3, 1.3, 1.5), m, (-0.15, -0.05, 2.3), parent=t, bevel=0.12)
    box("vetro", (0.95, 0.1, 0.95), flat("a9e0f0", coat=0.8), (-0.05, -0.72, 2.4), parent=t, bevel=0.05)
    pts = [V((x, -0.15, z)) for x, z in arm]
    for a, b in zip(pts, pts[1:]):
        tube("braccio", [(*a, 0.24), (*b, 0.2)], m, per=2, seg=12).parent = t
        ball("perno", b, 0.24, dk).parent = t
    e = pts[-1]
    lathe("benna", [(0, -0.45), (0.55, -0.45), (0.55, 0.45), (0, 0.45)], dk, e + V((0, 0, -0.35)), (90, 0, 0), seg=6, parent=t)
    for i in range(3):
        tube("dente", [(e.x + 0.35, e.y - 0.3 + i * 0.3, e.z - 0.65, 0.09), (e.x + 0.62, e.y - 0.3 + i * 0.3, e.z - 0.95, 0.02)], flat(STEEL, coat=0.5), per=2, seg=8).parent = t
    return t


def salvadanaio(at, size=1.0, rot=0, sad=True, color="ff9ab8"):
    with posed(at, (0, 0, rot), size):
        m = flat(color, coat=0.6)
        ball("maialino", (0, 0, 0.62), (0.72, 0.62, 0.55), m)
        for x in (-0.35, 0.35):
            for y in (-0.25, 0.3):
                tube("zampa", [(x, y, 0.4, 0.15), (x, y, 0.06, 0.13)], m, per=2, seg=10)
        ball("muso", (0, -0.62, 0.6), (0.26, 0.14, 0.2), flat("ff7aa0", coat=0.4))
        for q in (-1, 1):
            ball("narice", (q * 0.1, -0.76, 0.6), 0.04, flat(INK))
            ball("occhio", (q * 0.28, -0.5, 0.84), 0.075, flat(INK))
            tube("orecchio", [(q * 0.4, -0.2, 1.0, 0.16), (q * 0.58, -0.3, 1.3, 0.02)], m, per=2, seg=10)
            if sad:
                tube("ciglio", [(q * 0.18, -0.52, 1.0, 0.03), (q * 0.38, -0.45, 0.93, 0.03)], flat(INK), per=2, seg=6)
        box("fessura", (0.4, 0.12, 0.06), flat(INK), (0, 0, 1.17), bevel=0.01)


def tv(at, rot=(0, 0, 0), size=1.0, color="c8743c", screen="8fe0ff", pic=None):
    t = empty(at, rot, size)
    block("televisore", (0, 0, 0.95), (1.15, 0.6, 0.8), flat(color, coat=0.4), n=6).parent = t
    block("schermo", (-0.18, -0.55, 0.98), (0.78, 0.12, 0.58), flat(screen, glow=1), n=5).parent = t
    for z in (1.3, 0.95):
        ball("manopola", (0.84, -0.6, z), 0.11, gold()).parent = t
    for q in (-1, 1):
        tube("antenna", [(0, 0, 1.7, 0.04), (q * 0.6, 0, 2.5, 0.04)], flat(STEEL, coat=0.6), per=2, seg=6).parent = t
        ball("pomello", (q * 0.6, 0, 2.5), 0.08, flat(RED)).parent = t
        tube("piede", [(q * 0.6, 0, 0.3, 0.08), (q * 0.8, 0, -0.05, 0.06)], flat("5a3a2a"), per=2, seg=8).parent = t
    if pic == "fulmine":
        fulmine((-0.18, -0.72, 0.98), size=0.45, parent=t, thick=0.04)
    elif pic == "cuore":
        heart((-0.18, -0.7, 0.98), 0.8).parent = t
    return t


def plaid(at, size=(2.6, 0.5, 1.4), c1="d8405a", c2="ffd23a", rot=(0, 0, 0), n=5):
    """Una coperta a quadri imbottita, appoggiata sulle gambe."""
    t = empty(at, rot)
    block("plaid", (0, 0, 0), (size[0] / 2, size[1] / 2, size[2] / 2), flat(c1), n=5).parent = t
    for i in range(n):
        x = (i / (n - 1) - 0.5) * size[0] * 0.8
        box("riga", (0.12, size[1] * 1.02, size[2] * 0.98), flat(c2), (x, 0, 0), parent=t, bevel=0.03)
    for i in range(3):
        box("riga", (size[0] * 0.98, size[1] * 1.03, 0.1), flat(c2), (0, 0, (i - 1) * size[2] * 0.3), parent=t, bevel=0.03)
    return t


def anfora(at, size=1.0, color="d8743c", band=INK, rot=(0, 0, 0), broken=False):
    t = empty(at, rot, size)
    m = flat(color, coat=0.4)
    lathe("anfora", [(0, 0), (0.3, 0), (0.3, 0.1), (0.2, 0.2), (0.62, 0.95), (0.6, 1.3), (0.24, 1.7), (0.24, 2.0), (0.36, 2.12), (0.24, 2.12), (0, 1.9)], m, parent=t)
    lathe("greca", [(0.6, 0.98), (0.65, 0.98), (0.635, 1.2), (0.58, 1.2)], flat(band), parent=t)
    for q in (-1, 1):
        tube("ansa", [(q * 0.24, 0, 1.95, 0.06), (q * 0.62, 0, 1.9, 0.07), (q * 0.55, 0, 1.4, 0.06)], m, seg=10).parent = t
    return t


def pane(at, rot=(0, 0, 0), size=1.0):
    t = empty(at, rot, size)
    ball("pane", (0, 0, 0), (0.5, 0.28, 0.24), flat("e8a848", coat=0.2)).parent = t
    for x in (-0.22, 0, 0.22):
        tube("taglio", [(x - 0.07, -0.2, 0.16, 0.04), (x + 0.07, -0.24, 0.05, 0.04)], flat("ffe0a0"), per=2, seg=6).parent = t


def briciole(spots, seed=4, color="ffe9b0"):
    rng = random.Random(seed)
    for x, y, z, n in spots:
        for _ in range(n):
            ball("briciola", (x + rng.uniform(-0.6, 0.6), y + rng.uniform(-0.5, 0.4), z + rng.uniform(0, 0.05)), rng.uniform(0.05, 0.09), flat(color))


def telefonino(at, rot=(0, 0, 0), size=1.0, color="3a3450", screen="8fe0ff"):
    t = empty(at, rot, size)
    box("telefono", (0.62, 0.1, 1.1), flat(color, coat=0.6), parent=t, bevel=0.06)
    box("schermo", (0.5, 0.12, 0.8), flat(screen, glow=1), (0, -0.01, 0.06), parent=t, bevel=0.02)
    return t


def affitto(at, rot=(0, 0, 0), size=1.0, parent=None, pole=0.0):
    """Il cartello "affittasi" senza parole: una casetta e una chiave."""
    t = empty(at, rot, size)
    t.parent = parent
    box("cartello", (1.7, 0.12, 1.15), flat(RED, coat=0.3), parent=t, bevel=0.05)
    box("fondo", (1.5, 0.14, 0.95), flat("fff1d2"), parent=t, bevel=0.04)
    box("casa", (0.42, 0.16, 0.36), flat(BLUE), (-0.36, 0, -0.14), parent=t, bevel=0.01)
    o = lathe("tetto", [(0, 0.32), (0.42, 0), (0, 0)], flat(RED), (-0.36, 0, 0.04), (0, 0, 45), seg=4)
    o.scale, o.parent = (1, 0.24, 1), t
    tube("chiave", [(0.35 + math.cos(a * math.tau / 10) * 0.15, -0.09, 0.16 + math.sin(a * math.tau / 10) * 0.15, 0.05) for a in range(11)], gold(), per=2, seg=8).parent = t
    tube("chiave", [(0.35, -0.09, 0.02, 0.05), (0.35, -0.09, -0.36, 0.05)], gold(), per=2, seg=8).parent = t
    for z in (-0.2, -0.33):
        tube("dente", [(0.35, -0.09, z, 0.045), (0.52, -0.09, z, 0.045)], gold(), per=2, seg=8).parent = t
    if pole:
        tube("palo", [(0, 0.1, -0.5, 0.08), (0, 0.1, -pole, 0.08)], flat("8c5a34"), per=2).parent = t
    return t


def scatolone(at, size=1.0, rot=(0, 0, 0), color="d8a468", open_=True):
    t = empty(at, rot, size)
    box("scatolone", (1.3, 1.0, 0.95), flat(color), (0, 0, 0.48), parent=t, bevel=0.03)
    box("nastro", (0.2, 1.02, 0.97), flat("f0d090"), (0, 0, 0.48), parent=t, bevel=0.03)
    if open_:
        box("dentro", (1.15, 0.85, 0.04), flat("7a4a30"), (0, 0, 0.95), parent=t, bevel=0.01)
        for q in (-1, 1):
            box("aletta", (0.55, 1.0, 0.05), flat(color), (q * 0.88, 0, 1.08), (0, -q * 30, 0), parent=t, bevel=0.01)
    return t


def fungo_gelato(at, size=1.0, rot=(0, 0, 0), colors=("ff9ab8", "fff1d2", "a8e6c8")):
    """Un cono gelato."""
    t = empty(at, rot, size)
    lathe("cialda", [(0, -0.85), (0.34, 0), (0, 0)], flat("e8a848"), seg=20, parent=t)
    for (x, z), c in zip(((-0.18, 0.18), (0.18, 0.18), (0, 0.5)), colors):
        ball("pallina", (x, 0, z), 0.3, flat(c, coat=0.3)).parent = t
    return t


def panno(points, color, width=0.5, name="panno"):
    ribbon(points, width, color, name)


# ---------------------------------------------------------------- i luoghi

SKY = {"giorno": "6cc4f0", "alba": "ff9f8a", "tramonto": "ff8a4e", "notte": "2c3278", "viola": "9a6ad8", "menta": "5cc8b0", "oro": "f8b83c", "rosa": "f27aa8", "blu": "3f78d0", "tempesta": "5a5f96"}


def cielo(time="giorno", stars=0, y=24, clouds=((-3.6, 11.5, 1.2), (4.2, 9.5, 1.4)), tint=None):
    box("cielo", (80, 0.1, 60), flat(SKY.get(time, time), glow=1), (0, y, 14), bevel=0.01)
    rng = random.Random(6)
    for _ in range(stars):
        ball("stella", (rng.uniform(-9, 9), y - 0.5, rng.uniform(4, 18)), rng.uniform(0.07, 0.16), flat("fff6c8", glow=1))
    for x, z, s in clouds:
        cloud((x, y - 1, z), s, tint or {"notte": "4a50a0", "tramonto": "ffc08a", "oro": "ffe08a", "alba": "ffd0c0", "viola": "c8a4f4", "rosa": "ffb4d0", "tempesta": "7f86b8", "menta": "b0f0dc", "blu": "8ab8f4"}.get(time, WHITE))


def nubi(seed=3, z=-0.55, color="f4f6ff", dark="d4dcf6", back=True, front=True):
    """Un pavimento di nuvole."""
    rng = random.Random(seed)
    if back:
        for i in range(26):
            ball("nuvola", (rng.uniform(-8, 8), rng.uniform(2.6, 9), z - rng.uniform(0.0, 0.5)), (rng.uniform(1.1, 1.7), 1.2, rng.uniform(0.7, 1.1)), flat(dark if i % 3 else color))
    if front:
        for i in range(24):
            ball("nuvola", (rng.uniform(-5, 5), rng.uniform(-3.6, 2.4), z - 0.08), (rng.uniform(1.0, 1.5), 1.1, 0.6), flat(color))


def olimpo(time="giorno", temple=True, cols=((-3.3, 5.2), (3.3, 5.2)), stone=WHITE, seed=3, stars=0, floor=True, ruin=False):
    """Il monte degli dèi: colonne tra le nuvole e il tempio in fondo."""
    cielo(time, stars)
    if temple:
        ball("monte", (0.4, 17, -2.5), (7.0, 3, 6.6), flat({"giorno": "8a9ae0", "tramonto": "c8566a", "alba": "c86a90", "notte": "3f4694", "oro": "d87a3a", "menta": "2f8f98", "viola": "6a48b0", "rosa": "b84a90", "blu": "2f58a8"}.get(time, "8a9ae0")))
        tempietto((0.4, 15, 3.9), 1.7, color=stone)
    night = time in ("notte", "viola", "tempesta")
    nubi(seed, color="c4ccf4" if night else "f6f7ff", dark="98a2dc" if night else "d6def8")
    for i, (x, y) in enumerate(cols):
        colonna((x, y, 0), 7.2 if not (ruin and i % 2) else 3.6, 0.62, stone, broken=ruin and i % 2 == 1)


def prato(color="7cc45a", dark="5aa84a", at=1.0):
    box("prato", (60, 40, 0.2), flat(color), (0, 8, -0.1), bevel=0.01)
    rng = random.Random(9)
    for _ in range(22):
        x, y = rng.uniform(-4.5, 4.5), rng.uniform(-3.4, 3.5)
        for a in (-0.12, 0, 0.12):
            tube("erba", [(x + a * 0.6, y, 0, 0.04), (x + a * 2, y, 0.26, 0.01)], flat(dark), per=2, seg=6)


def parco(time="giorno", trees=((-3.6, 6, 1.7, "3f9a5a"), (3.7, 7, 1.9, "4fae5c")), path=True, lamp_=None, hedge="2f8a58", grass="86cc5c"):
    """I giardinetti: siepe, alberi, vialetto."""
    cielo(time)
    prato(grass)
    block("siepe", (0, 10, 0.9), (14, 1.0, 1.5), flat(hedge), n=6)
    for x in range(-6, 7):
        ball("siepe", (x * 1.5, 9.6, 2.2), (1.0, 0.7, 0.55), flat(hedge))
    if path:
        ball("vialetto", (0, -0.6, 0.0), (6.5, 2.6, 0.04), flat("f0cf98"))
    for x, y, s, c in trees:
        tree((x, y, 0), s, c)
    if lamp_:
        x, y = lamp_
        lathe("lampione", [(0, 0), (0.35, 0), (0.3, 0.3), (0.1, 0.5), (0.09, 5.0), (0.3, 5.1), (0, 5.2)], flat("3a4468", coat=0.4), (x, y, 0))
        ball("globo", (x, y, 5.6), 0.5, flat("fff2b0", glow=1))


def bocciodromo(sky="menta", wood="c8743c", sand="f0c888", lights=True, board=True):
    """Il campo da bocce sotto il pergolato."""
    cielo(sky)
    prato("6ab85a", "4a9a4a")
    box("campo", (7.6, 22, 0.1), flat(sand), (0, 6, 0.05), bevel=0.01)
    for q in (-1, 1):
        box("sponda", (0.3, 22, 0.55), flat(wood, coat=0.2), (q * 3.8, 6, 0.27), bevel=0.05)
    box("sponda", (7.9, 0.3, 0.9), flat(wood, coat=0.2), (0, 11, 0.45), bevel=0.05)
    for q in (-1, 1):
        colonna((q * 3.6, 8.5, 0), 6.0, 0.42)
    box("trave", (10, 0.6, 0.4), flat(wood), (0, 8.5, 6.9), bevel=0.05)
    rng = random.Random(5)
    for i in range(22):
        ball("vite", (-4.8 + i * 0.45, 8.1, 6.9 + rng.uniform(-0.3, 0.4)), (0.42, 0.2, 0.34), flat(("4fae5c", "3a944e", "7cc84a")[i % 3]), (0, rng.uniform(-40, 40), 0))
    for x in (-2.2, 0.3, 2.4):
        for i, (dx, dz) in enumerate(((-0.16, 0), (0.16, 0), (0, -0.05), (-0.09, -0.26), (0.09, -0.26), (0, -0.5))):
            ball("uva", (x + dx, 7.9 - 0.03 * i, 6.3 + dz), 0.17, flat("8a4ac0", coat=0.7))
    if lights:
        for i in range(9):
            x = -4 + i
            z = 5.9 - 0.7 * (1 - (x / 4) ** 2) * 1.0
            ball("lucina", (x, 7.4, z), 0.17, flat(("ffe04a", "ff7a6a", "7af0d0")[i % 3], glow=1))
        tube("filo", [(-4.2, 7.45, 6.1, 0.03), (0, 7.45, 5.4, 0.03), (4.2, 7.45, 6.1, 0.03)], flat(INK), seg=6)


def cantiere(sky="oro", dirt="d89458", crane=True, building=True, net=True):
    """Il cantiere del tempio nuovo: impalcatura, gru, rete arancione."""
    cielo(sky)
    box("terra", (60, 40, 0.2), flat(dirt), (0, 8, -0.1), bevel=0.01)
    rng = random.Random(8)
    for _ in range(16):
        ball("sasso", (rng.uniform(-4.5, 4.5), rng.uniform(-3, 4), 0.02), (rng.uniform(0.1, 0.24), 0.14, 0.09), flat("b06a48"))
    if building:
        for i in range(4):
            h = (5.4, 5.4, 3.0, 1.6)[i]
            colonna((-3.6 + i * 1.7, 9, 0), h, 0.45, "fff1d2", broken=i > 1)
        box("trave", (3.4, 1.2, 0.5), flat("fff1d2"), (-2.75, 9, 6.0), bevel=0.05)
        for x in (-4.4, -1.0, 2.4):
            tube("tubo", [(x, 7.6, 0, 0.08), (x, 7.6, 7.2, 0.08)], flat("6a8ac8", coat=0.5), per=2, seg=8)
        for z in (2.4, 4.8):
            box("passerella", (7.4, 0.9, 0.14), flat(WOOD), (-1.0, 7.8, z), bevel=0.02)
    if crane:
        m = flat("e8483a", coat=0.3)
        for x in (3.5, 4.1):
            tube("gru", [(x, 13, 0, 0.1), (x, 13, 13, 0.1)], m, per=2, seg=8)
        for i in range(12):
            tube("gru", [(3.5 if i % 2 else 4.1, 13, i, 0.07), (4.1 if i % 2 else 3.5, 13, i + 1, 0.07)], m, per=2, seg=6)
        tube("braccio", [(5.0, 13, 11.4, 0.16), (-3.6, 13, 11.4, 0.13)], m, per=2, seg=8)
        tube("cavo", [(-2.6, 13, 11.3, 0.04), (-2.6, 13, 8.9, 0.04)], flat(INK), per=2, seg=6)
    if net:
        box("rete", (40, 0.1, 1.5), flat("ff7a2e"), (0, 6.2, 0.95), bevel=0.01)
        for i in range(-9, 10):
            tube("paletto", [(i * 1.2, 6.1, 0, 0.06), (i * 1.2, 6.1, 1.9, 0.06)], flat("fff1d2"), per=2, seg=6)
        for z in (0.55, 1.0, 1.45):
            tube("maglia", [(-12, 6.12, z, 0.035), (12, 6.12, z, 0.035)], flat("c84a1e"), per=2, seg=6)


def terme(wall="2f8fa0", tile_="4fb4bc", water="7fe0e8", pool=True, z=0.0, floor="e8c8a0"):
    """Le terme: archi, mosaico, acqua fumante a z = 0.9."""
    box("pavimento", (40, 30, 0.2), flat(floor), (0, 0, -0.1), bevel=0.01)
    box("parete", (40, 0.3, 24), flat(wall), (0, 6.2, 12), bevel=0.01)
    for i in range(-5, 6):
        for j in range(3):
            if (i + j) % 2:
                box("mosaico", (0.8, 0.1, 0.8), flat(tile_), (i * 0.82, 6.02, 1.3 + j * 0.82), bevel=0.02)
    box("greca", (40, 0.2, 0.3), gold(0.4), (0, 6.0, 3.7), bevel=0.03)
    for x in (-2.9, 2.9):
        lathe("arco", [(0, 0), (1.15, 0), (1.15, 0.2), (0, 0.2)], gold(0.3), (x, 6.1, 6.6), (90, 0, 0))
        box("arco", (2.3, 0.2, 2.2), gold(0.3), (x, 6.0, 5.5), bevel=0.02)
        lathe("cielo", [(0, 0), (0.95, 0), (0.95, 0.24), (0, 0.24)], flat("ffc48a", glow=1), (x, 6.1, 6.6), (90, 0, 0))
        box("cielo", (1.9, 0.24, 2.2), flat("ffc48a", glow=1), (x, 5.98, 5.6), bevel=0.01)
    if pool:
        box("vasca", (9, 6.5, 0.9), flat("fff1d2"), (0, 0.6, 0.35), bevel=0.1)
        box("acqua", (8.2, 5.6, 0.1), flat(water, coat=0.5), (0, 0.6, 0.82), bevel=0.02)
        rng = random.Random(3)
        for _ in range(14):
            ball("riflesso", (rng.uniform(-3.6, 3.6), rng.uniform(-2, 3), 0.88), (rng.uniform(0.25, 0.6), 0.06, 0.02), flat(WHITE, glow=1))


def monolocale(wall="d8788a", stripe="e88f9c", floor="9a5a44", window=(2.0, 5.2), damp=True, view_="6cc4f0", bulb_=True):
    """L'Olimpo in affitto: una stanzetta con la carta da parati e la finestra sulle nuvole."""
    box("pavimento", (40, 30, 0.2), flat(floor), (0, 0, -0.1), bevel=0.01)
    for i in range(-5, 6):
        box("fuga", (0.05, 30, 0.02), flat("6a3a34"), (i * 1.1, 0, 0.0), bevel=0.003)
    box("parete", (40, 0.3, 24), flat(wall), (0, 5.2, 12), bevel=0.01)
    if stripe:
        for i in range(-5, 6):
            box("riga", (0.45, 0.1, 24), flat(stripe), (i * 1.15, 5.03, 12), bevel=0.01)
    box("zoccolo", (40, 0.2, 0.5), flat("fff1d2"), (0, 5.0, 0.25), bevel=0.03)
    if window:
        x, z = window
        box("telaio", (2.5, 0.3, 2.9), flat("fff1d2"), (x, 4.95, z), bevel=0.06)
        box("vista", (2.1, 0.34, 2.5), flat(view_, glow=1), (x, 4.92, z), bevel=0.02)
        for dx, dz, r in ((-0.5, -0.8, 0.4), (0.0, -0.7, 0.55), (0.55, -0.85, 0.42)):
            ball("nuvola", (x + dx, 4.74, z + dz), (r, 0.08, r * 0.8), flat(WHITE, glow=1))
        box("traversa", (0.12, 0.4, 2.5), flat("fff1d2"), (x, 4.85, z), bevel=0.02)
        box("davanzale", (2.8, 0.6, 0.16), flat("fff1d2"), (x, 4.75, z - 1.5), bevel=0.04)
    if damp:
        for dx, dz, r in ((0, 0, 0.55), (0.35, -0.5, 0.42), (-0.3, -0.9, 0.3), (0.1, -1.4, 0.16)):
            ball("umido", ((2.3 if window and window[0] < 0 else -2.4) + dx, 5.0, 7.3 + dz), (r, 0.06, r * 0.7), flat("a85a78"))
    if bulb_:
        tube("filo", [(-0.3, 2.5, 7.6, 0.03), (-0.3, 2.5, 14, 0.03)], flat(INK), per=2, seg=6)
        ball("lampadina", (-0.3, 2.5, 7.3), (0.26, 0.26, 0.32), flat("fff2a0", glow=1))


def ufficio(wall="7a5ab8", floor="e0b890", win=(-2.4, 2.4), lit=1, h=2.3):
    """L'ufficio delle pensioni divine: gli sportelli tra le colonne."""
    box("pavimento", (40, 30, 0.2), flat(floor), (0, 0, -0.1), bevel=0.01)
    for i in range(-5, 6):
        for j in range(-3, 4):
            if (i + j) % 2:
                box("lastra", (1.5, 1.5, 0.02), flat("c8946c"), (i * 1.5, j * 1.5, 0.01), bevel=0.004)
    box("parete", (40, 0.3, 24), flat(wall), (0, 5.6, 12), bevel=0.01)
    box("bancone", (40, 1.0, h), flat("fff1d2"), (0, 5.0, h / 2), bevel=0.05)
    box("piano", (40, 1.3, 0.2), gold(0.5), (0, 4.9, h + 0.1), bevel=0.05)
    for i, x in enumerate(win):
        box("sportello", (2.0, 0.3, 2.6), flat("fff1d2"), (x, 5.4, h + 1.6), bevel=0.05)
        box("vetro", (1.6, 0.34, 2.2), flat("ffe9a0" if i == lit else "3f3268", glow=1 if i == lit else 0), (x, 5.38, h + 1.6), bevel=0.02)
    colonna((0, 5.0, 0), 8.0, 0.5)


def orto(sky="alba", soil="8a4a34", rows=((-3.4, 3.6), (-1.2, 4.2), (1.2, 4.2), (3.4, 3.6)), fence=True, kinds=("pomodoro", "cavolo", "pomodoro", "zucca")):
    cielo(sky)
    prato("8ac85a", "5aa84a")
    ball("terra", (0, 1.0, -0.02), (6.0, 4.6, 0.06), flat(soil))
    for i in range(4):
        tube("solco", [(-5.5, 0.4 + i * 1.3, 0.02, 0.13), (5.5, 0.4 + i * 1.3, 0.02, 0.13)], flat("a85c40"), per=2, seg=10)
    if fence:
        for i in range(-7, 8):
            box("stecca", (0.42, 0.12, 1.9), flat("fff1d2"), (i * 0.85, 8, 0.95), bevel=0.05)
        for z in (0.6, 1.4):
            box("traversa", (14, 0.1, 0.18), flat("e0c8a0"), (0, 8.1, z), bevel=0.02)
    for (x, y), c in zip(rows, kinds):
        ortaggi((x, y, 0), c, 1.35)


def bar(wall="d8563c", low="8c2f3f", floor="f0d0a0", counter=True, shelf=True, machine=True):
    """Il bar del circolo: bancone, macchina del caffè, coppe delle bocce."""
    box("pavimento", (40, 30, 0.2), flat(floor), (0, 0, -0.1), bevel=0.01)
    for i in range(-6, 7):
        for j in range(-3, 4):
            if (i + j) % 2:
                box("piastrella", (1.2, 1.2, 0.02), flat("4a9a94"), (i * 1.2, j * 1.2, 0.01), bevel=0.004)
    box("parete", (40, 0.3, 24), flat(wall), (0, 6.0, 12), bevel=0.01)
    box("boiserie", (40, 0.2, 3.0), flat(low), (0, 5.85, 1.5), bevel=0.02)
    if counter:
        box("bancone", (40, 1.4, 2.1), flat("a8603c", coat=0.2), (0, 4.6, 1.05), bevel=0.06)
        box("piano", (40, 1.8, 0.2), flat("fff1d2", coat=0.5), (0, 4.5, 2.2), bevel=0.06)
    if machine:
        block("macchina", (-2.6, 4.6, 3.05), (1.0, 0.55, 0.72), flat("c8d4e8", coat=0.8), n=6)
        for x in (-3.0, -2.2):
            tube("beccuccio", [(x, 4.0, 2.95, 0.1), (x, 3.9, 2.7, 0.07)], flat("4a4468"), per=2, seg=8)
        ball("aquila", (-2.6, 4.6, 3.95), 0.28, gold())
    if shelf:
        for z in (4.6, 6.4):
            box("mensola", (6.4, 0.7, 0.14), flat(low), (0.6, 5.5, z), bevel=0.03)
        for i, (x, z) in enumerate(((-1.8, 4.7), (-0.4, 4.7), (1.0, 4.7), (2.6, 4.7), (-1.6, 6.5), (0.2, 6.5), (2.0, 6.5))):
            coppa((x, 5.4, z), 0.55 if i % 2 else 0.42)


def coppa(at, size=1.0, color=GOLD, rot=(0, 0, 0)):
    t = empty(at, rot, size)
    m = flat(color, coat=0.8)
    lathe("coppa", [(0, 0), (0.45, 0), (0.45, 0.2), (0.12, 0.35), (0.12, 0.7), (0.5, 1.05), (0.62, 1.8), (0.5, 1.8), (0, 1.2)], m, parent=t)
    for q in (-1, 1):
        tube("ansa", [(q * 0.55, 0, 1.6, 0.07), (q * 0.95, 0, 1.55, 0.08), (q * 0.5, 0, 1.05, 0.07)], m, seg=10).parent = t
    return t


def spiaggia(sky="giorno", sea="2f9ad8", sand="ffd98a", sun=True):
    cielo(sky)
    box("mare", (80, 14, 0.2), flat(sea, glow=0), (0, 16, 0.05), bevel=0.01)
    rng = random.Random(4)
    for _ in range(18):
        ball("onda", (rng.uniform(-8, 8), rng.uniform(9.4, 20), 0.18), (rng.uniform(0.5, 1.2), 0.1, 0.05), flat(WHITE, glow=1))
    box("sabbia", (80, 22, 0.2), flat(sand), (0, -2, 0.0), bevel=0.01)
    tube("riva", [(-10, 9.0, 0.1, 0.25), (-3, 8.8, 0.1, 0.3), (3, 9.1, 0.1, 0.25), (10, 8.8, 0.1, 0.3)], flat(WHITE, glow=1), squash=0.4)
    if sun:
        ball("sole", (3.6, 23, 12.0), 1.3, flat("fff04a", glow=1))


def rovine(sky="viola", grass="4a9a7a", cols=((-3.4, 4.5, 6.5, False), (3.4, 5.0, 3.0, True), (1.4, 8, 4.4, True)), ivy=True, stars=26, stone="e8e0f4"):
    """Un tempio dimenticato: colonne rotte, edera, notte."""
    cielo(sky, stars)
    prato(grass, "2f7a5c")
    for x, y, h, b in cols:
        colonna((x, y, 0), h, 0.6, stone, broken=b, ivy=ivy)
    for x, y, r in ((-1.8, 5.5, 20), (2.2, 3.4, -30)):
        lathe("rocchio", [(0, -0.4), (0.6, -0.4), (0.6, 0.4), (0, 0.4)], flat(stone), (x, y, 0.5), (90, 0, r), seg=20)
    ball("collina", (0, 18, -3), (16, 4, 6), flat("3a4a8a" if sky in ("notte", "viola") else "5aa87a"))


def soffitta(wall="6a5a9a", floor="8a5a4a", webs=True, light=True):
    """Il deposito delle statue dimenticate."""
    box("pavimento", (40, 30, 0.2), flat(floor), (0, 0, -0.1), bevel=0.01)
    box("parete", (40, 0.3, 24), flat(wall), (0, 5.4, 12), bevel=0.01)
    for i in range(-4, 5):
        box("asse", (0.08, 0.1, 24), flat("4f4080"), (i * 1.3, 5.22, 12), bevel=0.01)
    if light:
        lathe("oblo", [(0, 0), (1.15, 0), (1.15, 0.2), (0, 0.2)], flat("c8a46a"), (0.4, 5.25, 7.3), (90, 0, 0))
        lathe("luna", [(0, 0), (0.95, 0), (0.95, 0.24), (0, 0.24)], flat("ffe9a0", glow=1), (0.4, 5.25, 7.3), (90, 0, 0))
        for r in (0, 90):
            box("traversa", (2.0, 0.2, 0.12), flat("c8a46a"), (0.4, 4.95, 7.3), (0, r, 0), bevel=0.02)
    if webs:
        cobweb((-3.4, 5.0, 8.4), 1.7)
        cobweb((3.7, 5.0, 8.4), 1.5, (0, 90, 0))


def ciabatta(at, rot=(0, 0, 0), color=RED, size=1.0):
    """Una ciabatta vista da sopra, con la punta in alto."""
    t = empty(at, rot, size)
    ball("suola", (0, 0, 0), (0.36, 0.1, 0.78), flat("ffe0a8")).parent = t
    ball("tomaia", (0, -0.12, 0.34), (0.37, 0.24, 0.44), flat(color, coat=0.2)).parent = t
    ball("pompon", (0, -0.38, 0.46), 0.15, flat(WHITE)).parent = t
    return t


def slipper_pair(at, color=RED, size=1.0):
    x, y, z = at
    for q in (-0.4, 0.4):
        ciabatta((x + q, y, z + 0.12), (72, 0, q * 40), color, size * 0.8)


def punto(at, size=1.0, kind="?", color=WHITE):
    """Un punto di domanda o esclamativo grosso: sono segni, non parole."""
    t = empty(at, (0, 0, 0), size)
    m = flat(color, glow=1)
    if kind == "?":
        tube("punto", [(-0.32, 0, 0.55, 0.11), (-0.2, 0, 0.9, 0.12), (0.15, 0, 0.95, 0.12), (0.32, 0, 0.62, 0.12), (0.05, 0, 0.3, 0.12), (0, 0, 0.0, 0.11)], m, seg=10).parent = t
    else:
        tube("punto", [(0, 0, 1.0, 0.17), (0, 0, 0.05, 0.08)], m, per=2, seg=10).parent = t
    ball("puntino", (0, 0, -0.35), 0.14, m).parent = t
    return t


def barattolo(at, size=1.0, color=GREEN, lid=RED):
    t = empty(at, (0, 0, 0), size)
    lathe("barattolo", [(0, 0), (0.62, 0), (0.66, 0.1), (0.66, 1.0), (0.5, 1.2), (0, 1.2)], flat("d0f0e0", coat=0.8), parent=t)
    for i, (x, z) in enumerate(((-0.3, 0.3), (0.25, 0.35), (-0.1, 0.7), (0.32, 0.8), (-0.38, 0.85))):
        ball("sottaceto", (x, -0.52, z), (0.2, 0.18, 0.17), flat(color, coat=0.5)).parent = t
    lathe("coperchio", [(0, 1.18), (0.56, 1.18), (0.56, 1.45), (0, 1.45)], flat(lid, coat=0.5), parent=t)
    return t


def nido(at, size=1.0):
    t = empty(at, (0, 0, 0), size)
    rng = random.Random(3)
    for i in range(26):
        a = i * 0.62
        r = 0.62 + rng.uniform(-0.08, 0.12)
        z = -0.05 + rng.uniform(0, 0.28)
        tube("rametto", [(math.cos(a) * r, math.sin(a) * r, z, 0.045), (math.cos(a + 0.9) * r, math.sin(a + 0.9) * r, z + rng.uniform(-0.1, 0.12), 0.03)], flat(("a8703c", "c8904a", "8a5a34")[i % 3]), per=2, seg=6).parent = t
    lathe("nido", [(0, -0.05), (0.55, -0.1), (0.72, 0.15), (0.55, 0.2), (0, 0.05)], flat("a8703c"), parent=t)
    return t


def lampada_piede(at, size=1.0, color="ffb02e", rot=(0, 0, 0), h=2.6):
    t = empty(at, rot, size)
    lathe("stelo", [(0, 0), (0.45, 0), (0.45, 0.1), (0.07, 0.2), (0.07, h), (0, h)], gold(), parent=t)
    lathe("paralume", [(0.85, h - 0.5), (0.5, h + 0.45), (0, h + 0.45), (0, h + 0.3), (0.75, h - 0.45)], flat(color), parent=t)
    return t


def tavolino(at, r=0.8, h=1.2, color=WOOD):
    x, y, z = at
    lathe("tavolino", [(0, 0), (r * 0.6, 0), (r * 0.6, 0.1), (0.1, 0.2), (0.1, h - 0.12), (r, h - 0.12), (r, h), (0, h)], flat(color, coat=0.4), at)


def pianeta(at, r=0.6, color="ff8a5a", ring=True, band=None, rot=(18, 14, 0)):
    ball("pianeta", at, r, flat(color, coat=0.5))
    x, y, z = at
    for dx, dz, q in ((-0.3, 0.3, 0.2), (0.35, -0.1, 0.26), (-0.1, -0.45, 0.16)):
        yy = -math.sqrt(max(0.05, 1 - dx * dx - dz * dz))
        ball("macchia", (x + dx * r, y + yy * r * 0.97, z + dz * r), (q * r, 0.08 * r, q * r * 0.7), flat(band or "ffe0a0"))
    if ring:
        t = empty(at, rot)
        tube("anello", [(math.cos(i * math.tau / 24) * r * 1.65, math.sin(i * math.tau / 24) * r * 1.65, 0, 0.12 * r) for i in range(25)], gold(0.5), per=2, seg=8).parent = t


def toque(at, size=1.0):
    """Il cappello da cuoco."""
    t = empty(at, (0, 0, 0), size)
    lathe("fascia", [(0, -0.05), (0.72, -0.05), (0.7, 0.45), (0, 0.45)], flat(WHITE), parent=t)
    for i in range(7):
        a = i * math.tau / 7
        ball("sbuffo", (math.cos(a) * 0.5, math.sin(a) * 0.45, 0.72), 0.42, flat(WHITE)).parent = t
    return t


def prato_(time="giorno", hill="5ab87a", grass="8ad05a"):
    """La collina sopra le nuvole, coi cipressi."""
    cielo(time)
    ball("collina", (-4, 17, -2), (9, 3, 6.0), flat(hill))
    ball("collina", (6, 16, -3), (8, 3, 6.4), flat("4aa870"))
    prato(grass)
    for x, y, s in ((-3.6, 9, 1.3), (-2.6, 11, 1.0), (3.4, 9.5, 1.4)):
        lathe("cipresso", [(0, 5.0), (0.35, 3.6), (0.65, 1.6), (0.35, 0.3), (0, 0.3)], flat("2f7a58"), (x, y, 0), seg=16).scale = (s,) * 3
        tube("tronco", [(x, y, 0, 0.12), (x, y, 0.8, 0.12)], flat("7a4a34"), per=2)



def panneggio(color, trim_=GOLD, z=1.2, fold=9):
    """Il colore di una veste per i `nume`: sotto z la stoffa a pieghe con l'orlo."""
    a, b, c = rgb(color), rgb(color) * 0.72, rgb(trim_)

    def paint(p, n):
        if p.z > z:
            return None
        if p.z > z - 0.14:
            return c
        return b if math.sin(math.atan2(p.x, -p.y) * fold + p.z) > 0.72 else a
    return paint


def frigo(at, size=1.0, rot=(0, 0, 0), color="a8e6d8", open_=True, shelves=3):
    """Un frigorifero panciuto, aperto verso la camera."""
    t = empty(at, rot, size)
    box("frigo", (1.9, 1.4, 3.8), flat(color, coat=0.6), (0, 0, 2.0), parent=t, bevel=0.22)
    for x in (-0.7, 0.7):
        box("piedino", (0.2, 0.9, 0.2), flat(INK), (x, 0, 0.1), parent=t, bevel=0.03)
    if open_:
        box("dentro", (1.6, 0.1, 3.4), flat("fff8d8", glow=1), (0, -0.68, 2.0), parent=t, bevel=0.08)
        for i in range(shelves):
            box("ripiano", (1.6, 0.5, 0.07), flat("8ab8d8"), (0, -0.85, 0.9 + i * 0.85), parent=t, bevel=0.02)
        box("sportello", (0.25, 1.8, 3.8), flat(color, coat=0.6), (-1.25, -1.4, 2.0), (0, 0, 24), parent=t, bevel=0.1)
    else:
        box("fuga", (1.92, 1.42, 0.05), flat(INK), (0, 0, 2.7), parent=t, bevel=0.01)
        box("maniglia", (0.12, 0.2, 0.8), gold(), (0.7, -0.75, 2.1), parent=t, bevel=0.04)
    return t


def sticker(at, size=0.5, color="ffe04a", rot=(0, 0, 0), sign="sole"):
    """Un bigliettino appiccicoso con un disegnino."""
    t = empty(at, rot, size)
    box("biglietto", (1.0, 0.05, 1.0), flat(color), parent=t, bevel=0.02)
    if sign == "sole":
        ball("segno", (0, -0.04, 0), (0.24, 0.03, 0.24), flat("ff7a2e")).parent = t
    elif sign == "croce":
        for a in (45, -45):
            box("segno", (0.75, 0.08, 0.14), flat(RED), rot=(0, a, 0), parent=t, bevel=0.01)
    elif sign == "fulmine":
        fulmine((0, -0.04, 0), size=0.38, color="3f7be0", parent=t, thick=0.06)
    elif sign == "casa":
        box("segno", (0.42, 0.08, 0.36), flat(BLUE), (0, 0, -0.14), parent=t, bevel=0.01)
        lathe("segno", [(0, 0.3), (0.4, 0), (0, 0)], flat(RED), (0, -0.02, 0.04), seg=4, parent=t).scale = (1, 0.12, 1)
    else:
        heart((0, -0.05, 0), 0.75).parent = t
    return t


def vassoio(at, r=1.0, color=STEEL):
    lathe("vassoio", [(0, 0), (r, 0.02), (r + 0.1, 0.14), (r, 0.12), (0, 0.07)], flat(color, coat=0.7), at)


def fontana(at=(0, 0, 0), r=2.4, h=0.95, color="fff1d2", water="6ad0f0"):
    lathe("fontana", [(0, 0), (r, 0), (r + 0.12, 0.1), (r + 0.12, h - 0.15), (r + 0.2, h), (r - 0.2, h), (r - 0.2, h - 0.3), (0, h - 0.3)], flat(color), at)
    x, y, z = at
    lathe("acqua", [(0, h - 0.22), (r - 0.2, h - 0.22), (r - 0.2, h - 0.18), (0, h - 0.18)], flat(water, coat=0.6), at)


def scala(at, h=5.0, w=0.9, rot=(0, 0, 0), color="ffd98a"):
    t = empty(at, rot)
    for q in (-1, 1):
        tube("montante", [(q * w / 2, 0, 0, 0.09), (q * w / 2, 0, h, 0.09)], flat(color), per=2, seg=8).parent = t
    for i in range(int(h / 0.65)):
        tube("piolo", [(-w / 2, 0, 0.45 + i * 0.65, 0.07), (w / 2, 0, 0.45 + i * 0.65, 0.07)], flat(color), per=2, seg=8).parent = t
    return t


def bucato(a, b, items, sag=0.35, seed=1):
    """Il filo del bucato tra due punti: calzini, toghe, fulmini."""
    a, b = V(a), V(b)
    at = lambda t: a.lerp(b, t) - V((0, 0, sag * 4 * t * (1 - t)))  # noqa: E731
    tube("filo", [(*at(i / 8), 0.035) for i in range(9)], flat(WHITE), per=2, seg=6)
    for i, (kind, color) in enumerate(items):
        p = at((i + 0.7) / (len(items) + 0.4))
        if kind == "fulmine":
            fulmine((p.x, p.y - 0.05, p.z - 0.62), (0, (-8, 6, -4, 9)[i % 4], 0), 0.6, color)
        elif kind == "toga":
            box("toga", (0.85, 0.08, 1.25), flat(color), (p.x, p.y, p.z - 0.62), (0, 3, 0), bevel=0.03)
            box("orlo", (0.85, 0.1, 0.12), gold(0.3), (p.x, p.y, p.z - 1.15), (0, 3, 0), bevel=0.02)
        elif kind == "calzino":
            tube("calzino", [(p.x, p.y, p.z - 0.05, 0.15), (p.x, p.y, p.z - 0.55, 0.15), (p.x + 0.32, p.y, p.z - 0.72, 0.15)], flat(color), squash=0.6)
        else:
            tube("mutande", [(p.x - 0.42, p.y, p.z - 0.12, 0.12), (p.x + 0.42, p.y, p.z - 0.12, 0.12)], flat(color), per=2)
            for q in (-1, 1):
                tube("mutande", [(p.x + q * 0.2, p.y, p.z - 0.15, 0.24), (p.x + q * 0.28, p.y, p.z - 0.6, 0.23)], flat(color), per=2, squash=0.6)
        for q in (-0.25, 0.25):
            box("molletta", (0.07, 0.14, 0.24), flat(WOOD), (p.x + q * (1 if kind != "calzino" else 0.3), p.y - 0.04, p.z), bevel=0.01)


def papera(color="ffd23a"):
    """La papera del bagno, nell'origine."""
    m = flat(color, coat=0.7)
    ball("papera", (0, 0, 0.35), (0.55, 0.42, 0.36), m)
    ball("testa", (0.28, 0, 0.88), 0.32, m)
    tube("becco", [(0.55, 0, 0.86, 0.13), (0.82, 0, 0.86, 0.08)], flat("ff8a34"), per=2)
    tube("coda", [(-0.42, 0, 0.45, 0.2), (-0.72, 0, 0.72, 0.03)], m, per=2)
    ball("occhio", (0.38, -0.28, 0.96), 0.06, flat(INK))


def occhiali_su(g, color="3a3450"):
    """Gli occhiali da sole alzati sulla fronte."""
    p = g.front(g.c.x, g.c.z + 0.72 * g.r.z, 0.1)
    shades((p.x, p.y, p.z), 0.95 * g.hs, (-28, 0, 0))


def from_olt_handset(at, rot, size, color):
    """La cornetta di un telefono."""
    from set_olt import handset
    return handset(at, rot, size, color)


def bubbles_(spots):
    for x, y, z, r in spots:
        ball("bolla", (x, y, z), r, flat("e8fbff", coat=0.9))


def lira(at, size=1.0, rot=(0, 0, 0)):
    t = empty(at, rot, size)
    m = gold()
    for q in (-1, 1):
        tube("braccio", [(q * 0.2, 0, -0.55, 0.14), (q * 0.72, 0, 0.0, 0.13), (q * 0.45, 0, 0.75, 0.1), (q * 0.78, 0, 1.25, 0.09), (q * 0.95, 0, 1.1, 0.06)], m).parent = t
    ball("cassa", (0, 0, -0.55), (0.62, 0.26, 0.42), m).parent = t
    tube("traversa", [(-0.62, 0, 0.98, 0.08), (0.62, 0, 0.98, 0.08)], m, per=2, seg=10).parent = t
    for i in range(5):
        x = (i - 2) * 0.17
        tube("corda", [(x, -0.12, 0.98, 0.022), (x * 0.7, -0.24, -0.5, 0.022)], flat(WHITE), per=2, seg=6).parent = t
    return t


# ---------------------------------------------------------------- le carte

def card_1():
    """Plobibrax del Cantiere: mani dietro la schiena, a controllare la ruspa."""
    cantiere("oro", crane=False, net=False)
    escavatore((1.3, 3.4, 0), 1.35, face=-1, arm=((1.0, 2.0), (2.0, 3.6), (3.2, 1.9)))
    ball("buca", (-3.0, 2.0, 0.0), (1.6, 0.9, 0.05), flat("8a4a34"))
    yield
    with posed((-0.4, -1.0, 0)):
        g = god("celeste", RED, "pera", right=(1.35, 0.7, 1.5, "presa"), left=(-1.35, 0.7, 1.5, "presa"), look=(0.7, -1, 0.1), mouth="riso", beard="corta")
        coppola(g.top(0, -0.25), 1.0, color="4a6aa8")
    transenna((0.4, -2.6, 0), 5.2, h=1.25)
    return view((0, 0, 2.6), 62)


def card_2():
    """Tanelauro del Cantiere: dirige la gru, anche se nessuno gliel'ha chiesto."""
    cantiere("menta", dirt="e0a868", building=False)
    colonna((-2.6, 6.5, 5.0), 3.4, 0.5)
    tube("cavo", [(-2.6, 6.5, 9.0, 0.05), (-2.6, 6.5, 14, 0.05)], flat(INK), per=2)
    yield
    g = god("oro", "3f58b8", right=(1.9, -1.2, 4.3, "aperta"), left=(-1.9, -1.2, 3.4, "presa"), mouth="urlo", beard="riccia", length=1.0, legs="largo", look=(-0.5, -1, 0.5), brow=-0.3)
    elmetto(g.top(0, -0.2), 1.0)
    lathe("paletta", [(0, 0), (0.62, 0), (0.62, 0.1), (0, 0.1)], flat(RED), (-1.95, -1.45, 4.5), (90, 0, 0))
    lathe("paletta", [(0, 0), (0.42, 0), (0.42, 0.14), (0, 0.14)], flat(WHITE), (-1.95, -1.45, 4.5), (90, 0, 0))
    tube("manico", [(-1.92, -1.5, 2.9, 0.07), (-1.95, -1.5, 3.9, 0.07)], flat(WOOD), per=2)
    cono((2.2, -1.7, 0), 0.9)
    strokes((0, -1.6, 2.75), (195, -15), 1.3, 1.75)
    return view((0, 0, 3.0), 62)


def card_3():
    """Blafobrax della Panchina: ci dorme lungo, col giornale in testa."""
    parco("tramonto", trees=((-3.4, 6, 1.7, "c8783a"), (3.2, 7, 2.0, "e09a3a")), grass="a8b84a", hedge="7a8a3a")
    panchina((0, 0.2, 0), 5.0, "d8483a")
    yield
    with posed((1.5, -0.55, 1.75), (0, -90, 0), 0.92):
        g = god("lilla", TEAL, "normale", legs=((-0.35, -0.5, 0.0), (0.35, -0.9, 0.2)), mouth="oh", beard="nuvola", length=0.9, open_="dorme", left=(-1.05, -1.45, 1.6, "aperta"))
    box("giornale", (0.95, 1.7, 0.05), flat("f4ecd8"), (-2.35, -0.6, 2.75), (0, 62, 0), bevel=0.02)
    box("giornale", (0.95, 1.7, 0.05), flat("f4ecd8"), (-2.95, -0.6, 2.5), (0, -62, 0), bevel=0.02)
    zeds((-2.0, -1.0, 3.9), 1.4)
    piccione((1.6, -2.4, 0), -1)
    slipper_pair((-0.4, -2.3, 0), "4a90d9")
    return view((-0.3, 0, 2.3), 54)


def card_4():
    """Sgrabidorso della Pensione Minima: scuote il salvadanaio, esce una tarma."""
    monolocale("4f9aa8", "5cacb8", window=(2.2, 5.4))
    yield
    g = god("corallo", "ffb92e", "normale", right=(1.15, -1.2, 5.6, "presa"), left=(-1.15, -1.2, 5.6, "presa"), mouth="muso", beard="lunga", brow=0.9, look=(0, -1, 0.9), open_=0.85)
    with posed((0, -1.2, 6.45), (0, 180, 0), 0.85):
        salvadanaio((0, 0, 0), 1.25)
    strokes((0, -1.3, 5.8), (150, 180, 0, 30), 1.55, 1.95)
    for q in (-1, 1):
        ball("tarma", (1.75 + q * 0.17, -2.0, 4.6), (0.19, 0.05, 0.13), flat("e8d8b0"), (0, q * -30, 0))
    ball("tarma", (1.75, -2.05, 4.57), (0.05, 0.05, 0.14), flat("8a6a4a"))
    return view((0, 0, 3.6), 56)


def card_5():
    """Tanocchio della Bocciofila: il lancio perfetto, da cartolina."""
    bocciodromo("menta")
    boccia((-2.4, 3.0, 0.42), color=BLUE)
    ball("pallino", (-1.7, 3.4, 0.25), 0.16, flat("ffd23a"))
    yield
    with posed((0.2, 0, 0), (0, -9, -14)):
        g = god("ulivo", ORANGE, "secco", "corsa", right=(1.6, 0.5, 1.6, "aperta"), left=(-2.0, -1.5, 2.6, "aperta"), mouth="fischio", beard="punta", look=(-0.6, -1, 0.2))
        fazzoletto(g.top(0, -0.18), 1.0)
    boccia((-2.35, -1.7, 3.6), color=RED)
    strokes((-2.35, -1.7, 3.6), (-60, -30, 0), 0.55, 1.0)
    return view((-0.2, 0, 2.9), 62)


def card_6():
    """Sgratozilla del Cantiere: poltrona in prima fila, panino e termos."""
    cantiere("alba", crane=True, building=False, dirt="c87a58")
    escavatore((-2.6, 4.6, 0), 1.0, "4ac0b0", arm=((1.0, 2.0), (1.9, 3.4), (2.6, 2.0)))
    yield
    with posed((0, 0.1, 0)):
        poltrona((0, 0, 0), "8a56d0", 1.05)
    with seduto("tondo", 0.95, y=-0.55):
        g = god("rosa", TEAL, "tondo", "seduto", (1.6, -1.6, 2.2, "presa"), (-1.5, -1.3, 1.8, "presa"), "risata", beard=None, hair="chignon", lash=True, mane=SILVER, specs=True)
    pane((1.6, -2.4, 2.95), (0, 25, 0), 1.0)
    lathe("termos", [(0, 0), (0.32, 0), (0.32, 1.0), (0.2, 1.15), (0.2, 1.4), (0, 1.4)], flat(RED, coat=0.7), (-1.55, -2.1, 1.7))
    steam((-1.55, -2.1, 3.2), 0.7)
    return view((0, 0, 2.6), 60)


def card_7():
    """Ploccomino lo Smemorato: cerca dappertutto il fulmine. È infilato nella barba."""
    monolocale("e8a83c", "f0b850", floor="8a4a44", window=(-2.1, 5.4), view_="ff9f8a")
    scatolone((2.5, 2.0, 0), 1.2, (0, 0, 15))
    yield
    with posed((0, 0, 0), (0, 5, 0)):
        g = god("mare", "c8385a", "normale", right=(1.45, -1.0, 3.95, "aperta"), left=(-1.8, -1.3, 1.7, "aperta"), mouth="boh", beard="nuvola", length=1.9, wide=1.15, brow=1.0, look=(-0.8, -1, -0.5))
        fulmine((0.35, -1.95, 1.7), (0, 38, 0), 1.0)
    for x, z in ((-2.0, 4.9), (1.9, 5.3)):
        punto((x, -1.0, z), 0.8)
    return view((0, 0, 3.0), 64)


def card_8():
    """Trupone l'Onnipotente: muove le montagne, ma il barattolo non si apre."""
    monolocale("5a9ad0", "6aaae0", window=None, damp=False)
    box("mensola", (6, 0.8, 0.16), flat(WOOD), (0, 4.7, 5.8), bevel=0.03)
    for i, c in enumerate((RED, GREEN, "ffb92e", PURPLE)):
        barattolo((-2.4 + i * 1.6, 4.6, 5.9), 0.8, c)
    yield
    g = god("avorio", "d8483a", "armadio", "largo", right=(0.55, -2.0, 2.85, "presa", 1.2), left=(-0.55, -2.0, 1.95, "presa", 1.2), mouth="urlo", beard="corta", brow=-0.9, open_=0.3, pattern=None)
    alloro(g.top(0, -0.2), 0.95)
    barattolo((0, -1.85, 1.75), 0.85, "7ab84a")
    drops(((1.2, -1.4, 5.2), (-1.25, -1.4, 5.0), (1.55, -1.4, 4.6)), 1.6)
    strokes((0, -2.3, 2.4), (150, 30, 200, -20), 1.15, 1.55)
    return view((0, 0, 2.9), 62)


def card_9():
    """Cicbilauro della Bocciofila: misura al millimetro, a pancia in giù."""
    bocciodromo("alba", sand="e8b878", wood="8a4a9a")
    yield
    with posed((0.7, 0.4, 0.95), (-78, 0, 20), 0.95):
        pass
    with posed((0.6, 1.3, 0.15), (0, 0, 0), 1.0):
        g = nume([((0, 0, 0.95), (1.05, 0.95, 0.95)), ((0.3, 1.6, 0.7), (1.1, 1.6, 0.75))], [], "menta", 0, 1.0, 1.0, (1.5, -1.6, 0.4, "aperta"), (-1.55, -1.6, 0.35, "presa"), (0.85, 0.5), "boh", beard="nuvola", length=0.5, specs=True, look=(-0.4, -1, -0.5),
                 pattern=lambda p, n: BLUE if p.y > 0.75 else None)
        coppola(g.top(0, -0.2), 0.95, color=RED)
    boccia((-1.75, -2.2, 0.42), color=BLUE)
    ball("pallino", (0.35, -2.4, 0.22), 0.17, flat("ffd23a"))
    box("metro", (1.7, 0.05, 0.16), flat("ffe04a"), (-0.65, -2.5, 0.2), bevel=0.01)
    for i in range(8):
        box("tacca", (0.04, 0.07, 0.09), flat(INK), (-1.4 + i * 0.21, -2.5, 0.23), bevel=0.003)
    for x, z in ((-1.2, 3.3), (1.9, 3.5)):
        punto((x, 0, z), 0.75, "!")
    return view((-0.1, 0, 1.75), 60, (-0.5, -10.5, 3.4))


def card_10():
    """Spefoffo il Dimenticato: sulla testa gli hanno fatto il nido."""
    rovine("viola")
    yield
    g = god("perla", "5a9a7a", "lungo", mouth="boh", beard="foglie", mane="5fae5c", length=1.7, hair=None, right=(1.4, -1.2, 1.5, "aperta"), look=(0, -1, 0.9), open_=0.85, brow=0.8)
    p = g.top(0, 0.05)
    nido(p, 1.0)
    piccione(p + V((0.05, -0.1, 0.05)), 1, 0.85)
    for i in range(9):
        ball("edera", g.front(-0.6 + 0.13 * i, 0.6 + 0.19 * i, 0.04), (0.16, 0.06, 0.13), flat(("4fae5c", "3a8a4a")[i % 2]), (0, i * 50, 0))
    return view((0, 0, 3.4), 60)


def card_11():
    """Spegabrax della Bocciofila: lucida la boccia col fiato e con la barba."""
    bar("3f8a78", "245a54")
    yield
    g = god("terra", "f0b83a", "tondo", right=(1.75, -1.9, 1.6, "aperta"), left=(-0.45, -2.3, 2.1, "presa"), mouth="oh", beard="corta", look=(0.5, -1, -0.5), toga=-1)
    boccia((1.0, -2.35, 1.95), 0.72, RED)
    sparks((1.6, -2.8, 2.6), 0.5)
    panno([(-0.9, -2.6, 1.4), (-0.4, -2.75, 1.75), (0.2, -3.05, 1.95)], "fff1d2", 0.3)
    coppola(g.top(0, -0.25), 1.0, color="3f7be0")
    return view((0, 0, 2.7), 64)


def card_12():
    """Plonebrax l'Onnipotente: un chilo per braccio, e il cerotto alla schiena."""
    olimpo("giorno")
    yield
    g = god("pesca", "8a56d0", "normale", "largo", right=(2.0, -1.0, 4.3, "presa"), left=(-1.5, -0.3, 1.4, "presa"), mouth="urlo", beard="corta", brow=-0.7, open_=0.35, toga=None, mane="e8d8f8")
    tube("sbarra", [(1.45, -1.3, 4.35, 0.08), (2.55, -1.3, 4.35, 0.08)], flat(STEEL, coat=0.7), per=2)
    for x in (1.4, 2.6):
        lathe("peso", [(0, -0.1), (0.36, -0.1), (0.36, 0.1), (0, 0.1)], flat(RED, coat=0.5), (x, -1.3, 4.35), (0, 90, 0), seg=24)
    tube("fascia", [(math.cos(a * math.tau / 24) * g.c.x * 0 + math.cos(a * math.tau / 24) * 1.08, -0.13 + math.sin(a * math.tau / 24) * 0.98, g.c.z + 0.62, 0.11) for a in range(25)], flat(RED), per=1, seg=8)
    drops(((1.3, -1.3, 3.0), (-1.35, -1.3, 4.1), (-1.55, -1.3, 3.5)), 1.6)
    piccione((-2.0, -2.2, 0.1), 1, 1.0, look=1)
    return view((0, 0, 2.9), 64)


def card_13():
    """Rimbarello lo Smemorato: al parco in pigiama, con le ciabatte alle mani."""
    parco("giorno", lamp_=(2.5, 4.5))
    yield
    g = god("lilla", "6ad0e8", "normale", right=(1.75, -1.3, 3.7, "presa"), left=(-1.75, -1.3, 3.3, "presa"), mouth="riso", beard="lunga", open_=0.4, toga=0, robe2="fff6e0", hem="4fae5c")
    berretto(g, "4fae5c")
    for x, z, a in ((1.8, 4.0, 14), (-1.8, 3.6, -14)):
        ciabatta((x, -1.75, z), (8, a, 0), RED, 1.0)
    piccione((-2.1, -2.2, 0), 1)
    punto((-2.1, -2.2, 1.9), 0.6)
    return view((0, 0, 3.0), 62)


def card_14():
    """Morbinocchio dell'Olimpo in Affitto: il monolocale gli va un po' stretto."""
    cielo("rosa", clouds=((-3.4, 12.5, 1.3), (3.8, 10.5, 1.5)))
    nubi(5, color="ffe8f4", dark="f4b8d8")
    yield
    g = god("celeste", RED, (1.2, 1.0, 1.0, 1.1), None, right=(2.35, -1.2, 2.9, "aperta"), left=(-2.35, -1.2, 2.2, "aperta"), mouth="muso", beard="nuvola", length=0.8, brow=0.9)
    # la casetta attorno: tetto rotto sotto il mento, braccia dalle finestre
    box("casa", (3.5, 2.0, 2.4), flat("ffd98a"), (0, -0.1, 1.35), bevel=0.06)
    for q in (-1, 1):
        box("tetto", (1.5, 2.4, 0.22), flat("c8485a"), (q * 1.45, -0.1, 2.75), (0, q * 32, 0), bevel=0.05)
        for i in range(3):
            tube("tegola", [(q * (0.95 + i * 0.4), -1.32, 3.08 - i * 0.26, 0.12), (q * (0.95 + i * 0.4), 0.9, 3.08 - i * 0.26, 0.12)], flat("e0607a"), per=2, seg=10)
        box("finestra", (0.75, 0.1, 0.9), flat("7ad0f0"), (q * 1.1, -1.12, 1.6), bevel=0.02)
        box("croce", (0.09, 0.14, 0.9), flat(WHITE), (q * 1.1, -1.14, 1.6), bevel=0.01)
        box("croce", (0.75, 0.14, 0.09), flat(WHITE), (q * 1.1, -1.14, 1.6), bevel=0.01)
    box("porta", (0.85, 0.12, 1.5), flat("3f7be0"), (0, -1.12, 0.95), bevel=0.04)
    ball("pomello", (0.28, -1.22, 0.95), 0.07, gold())
    affitto((1.95, -2.4, 1.05), (0, 5, 0), 0.75, pole=1.4)
    return view((0, 0, 3.0), 60)


def card_15():
    """Morzzimino l'Onnipotente: braccio di ferro con la gallina. Perde."""
    bar("7a4ab0", "4a2c80", floor="f0c8a0")
    yield
    with posed((0.75, 0.1, 0)):
        g = god("oro", "3fa86a", "normale", right=(1.3, -1.7, 1.75, "aperta"), left=(-1.1, -1.7, 2.2, "presa"), mouth="urlo", beard="treccia", brow=-0.7, open_=0.4, length=1.0)
        alloro(g.top(0, -0.2))
    tavolo((0, -1.7, 0), 1.9, 1.45, "e2563a")
    gallina((-1.55, -1.75, 1.4), 1, 1.25)
    tube("ala", [(-1.35, -2.1, 2.2, 0.2), (-0.8, -2.2, 2.2, 0.22), (-0.35, -2.0, 2.45, 0.2)], flat("e8d4c0"), squash=0.6)
    drops(((2.05, -1.3, 4.6), (2.2, -1.3, 4.0)), 1.6)
    strokes((-0.3, -2.4, 1.35), (215, 250, 290, 325), 0.35, 0.75)
    return view((0, 0, 2.8), 60)


def card_16():
    """Mortolauro della Pensione Minima: fodere delle tasche al vento."""
    ufficio("4f9a8c", "e8c89a", lit=0)
    yield
    def tasche(p, n):
        return None
    g = god("notte", "e8604a", "pera", mouth="muso", right=(1.95, -1.2, 1.7, "aperta"), left=(-1.95, -1.2, 1.7, "aperta"), beard="lunga", length=1.0, brow=1.0, mane="f4e8d0")
    for q in (-1, 1):
        p = g.front(q * 0.85, 1.5, 0.05)
        tube("tasca", [(p.x, p.y + 0.1, p.z, 0.17), (p.x + q * 0.35, p.y - 0.2, p.z - 0.1, 0.26), (p.x + q * 0.6, p.y - 0.25, p.z - 0.45, 0.2)], flat(WHITE))
    ball("moneta", (0.7, -2.6, 0.05), (0.24, 0.24, 0.04), gold())
    piccione((-1.4, -2.6, 0), 1, 0.95, peck=True)
    aureola(g, (16, -14, 0))
    return view((0, 0, 2.7), 64)


def card_17():
    """Gnorurello dell'Olimpo in Affitto: piove dentro, anche sotto l'ombrello."""
    monolocale("6a7ac8", "7888d8", floor="7a5a7a", window=None)
    for x, z in ((-1.9, 7.4), (0.4, 7.9), (2.2, 7.2)):
        ball("macchia", (x, 4.9, z), (0.7, 0.06, 0.4), flat("4a559a"))
    yield
    g = god("pesca", TEAL, "normale", right=(1.55, -1.4, 2.6, "presa"), left=(-1.6, -1.5, 1.7, "presa"), mouth="boh", beard=None, hair="bigodini", mane="d8a0c8", lash=True, brow=0.5, look=(0.2, -1, 0.7), specs=True)
    umbrella((1.0, -1.2, 5.0), (0, -8, 0), "ffd23a", 1.25)
    tube("asta", [(1.5, -1.55, 2.4, 0.06), (1.15, -1.25, 3.6, 0.06)], flat("8c4a2b"), per=2)
    bucket((-1.7, -1.8, 0.7), color=RED, size=1.0)
    bucket((2.1, -1.9, 0), color="4a90d9", size=1.1)
    lathe("pentola", [(0, 0), (0.6, 0), (0.65, 0.5), (0.55, 0.5), (0, 0.1)], flat(STEEL, coat=0.7), (0.4, -2.6, 0))
    drops(((-1.7, -1.8, 2.7), (-1.7, -1.8, 4.4), (2.15, -1.9, 1.7), (2.15, -1.9, 3.2), (0.4, -2.6, 1.1), (-1.0, -1.5, 5.6), (2.6, -1.5, 5.6), (-2.4, -1.5, 3.6)), 1.7)
    return view((0, 0, 3.1), 60)


def card_18():
    """Cicrumino del Cantiere: turno di sorveglianza finito in pennichella."""
    cantiere("tramonto", dirt="b8684a", crane=False)
    yield
    with posed((0, 0, 0), (12, 0, 0)):
        g = god("ulivo", "8a56d0", "basso", mouth="oh", beard="nuvola", length=0.7, open_="dorme", right=(1.35, -1.35, 1.7, "aperta"), left=(-1.35, -1.35, 1.7, "aperta"))
        elmetto(g.top(0, -0.3), 1.15, (8, 0, 0))
    transenna((0, -2.0, 0), 5.0, h=1.75)
    piccione((-1.9, -2.0, 1.75), 1, 0.9)
    piccione((1.95, -2.0, 1.75), -1, 0.9, "c89a7a")
    zeds((1.1, -1.5, 3.9), 1.5)
    return view((0, 0, 2.3), 66)


def card_19():
    """Ploccoffo dell'Olimpo in Affitto: trasloco divino, tre piani senza ascensore."""
    olimpo("menta", cols=((-3.4, 5.5), (3.4, 5.5)))
    yield
    g = god("rosa", "3f58b8", "normale", "corsa", right=(1.15, -1.7, 1.2, "aperta"), left=(-1.15, -1.7, 1.2, "aperta"), mouth="urlo", beard=None, hair="ricci", mane="8a4a3a", lash=True, brow=0.9, look=(0.3, -1, 0.5))
    scatolone((0, -1.75, 0.85), 1.25)
    p = g.top(0, 0.0)
    scatolone((p.x, p.y, p.z + 0.15), 1.0, (0, 6, 12), "e8b870", False)
    anfora((p.x + 0.1, p.y, p.z + 1.15), 0.75, rot=(0, 9, 0))
    affitto((-2.3, 1.5, 2.0), (0, -6, 0), 0.9, pole=2.5)
    return view((0, 0, 3.4), 56)


def card_20():
    """Tatopone del Cantiere: «ai miei tempi un tempio si faceva in un giorno»."""
    cantiere("viola", dirt="c88a6a", crane=False, net=False)
    ball("buca", (1.3, -1.2, 0.0), (1.9, 1.3, 0.05), flat("5a3040"))
    yield
    with posed((-0.85, 0.2, 0)):
        g = god("brace", "f0c83a", "secco", right=(1.7, -1.6, 2.5, "punta"), left=(-1.0, -1.3, 1.8, "presa"), mouth="urlo", beard="punta", length=1.6, brow=-0.6, look=(0.8, -1, -0.5))
        bastone((-1.0, -1.5, 0), (0, 0, 180), 0.95)
        fazzoletto(g.top(0, -0.2), 1.0)
    # l'operaio piccione, in fondo alla buca
    piccione((1.55, -1.7, 0.0), -1, 1.5, hat=lambda p: elmetto((p[0], p[1], p[2] - 0.02), 0.32))
    box("pala", (0.36, 0.08, 0.45), flat(STEEL, coat=0.6), (2.45, -1.9, 0.3), (0, 10, 0), bevel=0.04)
    tube("manico", [(2.42, -1.9, 0.5, 0.06), (2.25, -1.9, 2.1, 0.06)], flat(WOOD), per=2)
    ball("mucchio", (2.5, 0.4, 0), (0.9, 0.7, 0.75), flat("a85c48"))
    return view((0.1, 0, 2.6), 60)


def card_21():
    """Spefozilla Ex Fulminatore: ora il fulmine fa da bastone."""
    parco("menta", trees=((-3.5, 6, 1.9, "2f9a78"), (3.6, 6, 1.6, "4fc08a")), grass="a8d85a")
    yield
    with posed((0, 0, 0), (0, 7, 0)):
        g = god("lilla", "e2483a", "pera", mouth="riso", right=(1.75, -1.5, 2.5, "presa"), left=(-1.5, 0.3, 1.6, "presa"), beard="lunga", length=1.6, open_=0.45)
        aureola(g, (16, 14, 0))
    fulmine((1.95, -1.75, 1.35), (0, 4, 0), 1.4)
    sparks((1.8, -1.9, 0.12), 0.4)
    gatto((-2.0, -1.8, 0), 1.0, "f0a04a")
    return view((0, 0, 2.7), 64)


def card_22():
    """Rirubrax della Bocciofila: le bocce sono finite, si gioca coi pianeti."""
    bocciodromo("notte", sand="c8a0b8", wood="5a3a8a")
    pianeta((-2.2, 3.2, 0.6), 0.55, "4ac0a0")
    pianeta((-0.9, 4.2, 0.42), 0.36, "ff8a5a", ring=False)
    yield
    with posed((0.3, 0, 0), (0, 6, 0)):
        g = god("oro", "d8386a", "normale", "largo", right=(2.0, -1.0, 3.6, "presa"), left=(-1.7, -1.4, 2.0, "punta"), mouth="risata", beard="riccia", mane="ffe0b0", look=(-0.5, -1, 0))
        raggi(g, 9, 0.95)
    pianeta((2.1, -1.5, 3.95), 0.5, "ff6a8a")
    return view((0, 0, 3.0), 62)


def card_23():
    """Buccodorso lo Smemorato: «Pronto?». È una banana."""
    monolocale("e8708a", "f0829a", window=(-2.1, 5.6), view_="5cc8b0")
    tavolino((2.2, 1.4, 0), 0.8, 1.7, "8a56d0")
    phone((2.2, 1.3, 1.7), size=0.95, color="3f58b8")
    strokes((2.2, 0.8, 2.6), (60, 90, 120), 0.5, 0.95)
    yield
    with posed((-0.4, 0, 0)):
        g = god("avorio", "3fa0a8", "tondo", right=(1.5, -1.1, 3.6, "presa"), left=(-1.6, -1.6, 2.3, "aperta"), mouth="oh", beard="corta", brow=0.7, look=(0.5, -1, 0.3), specs=True)
        tube("banana", [(1.28, -1.45, 4.35, 0.06), (1.5, -1.5, 4.1, 0.19), (1.55, -1.55, 3.6, 0.23), (1.25, -1.6, 3.1, 0.18), (1.05, -1.6, 2.95, 0.05)], flat("ffe03a", coat=0.4))
        alloro(g.top(0, -0.2))
    return view((0, 0, 2.9), 62)


def card_24():
    """Tatodorso della Panchina: un po' di posto per lui, il resto per il gatto."""
    parco("oro", trees=((-3.4, 6, 1.9, "e07a3a"), (3.6, 7, 1.8, "d85a3a")), grass="c8b84a", hedge="a87a2a", lamp_=(-2.6, 4.0))
    panchina((0, 0.4, 0), 5.0, "3f7be0")
    yield
    with seduto("lungo", x=-1.35, y=-0.25):
        g = god("mare", "f07a4a", "lungo", "seduto", (1.05, -1.1, 1.5, "aperta"), (-0.95, -1.3, 1.6, "presa"), "muso", beard="alghe", mane="a8f0d8", length=1.5, look=(0.9, -1, -0.3))
        coppola(g.top(0, -0.22), 0.95, color="c8485a")
    with posed((0.95, -0.3, 0.95), (0, 0, 0), (2.0, 1.4, 1.75)):
        gatto((0, 0, 0), 1.0, "8a7ac8", sleep=True)
    zeds((1.9, -0.8, 2.6), 1.2)
    return view((0, 0, 2.6), 56)


def card_25():
    """Talagnac Ex Fulminatore: la grigliata si accende in un lampo."""
    prato_("giorno")
    yield
    with posed((-0.75, 0.2, 0)):
        g = god("corallo", "3f7be0", "normale", right=(1.55, -1.5, 3.4, "presa"), left=(-1.45, -1.5, 2.3, "presa"), mouth="risata", beard="lunga", length=0.9)
        fulmine((1.65, -1.75, 2.85), (0, 190, 0), 0.75)
        toque(g.top(0, -0.15), 1.0)
        tube("forchettone", [(-1.45, -1.75, 1.7, 0.05), (-1.5, -1.75, 3.4, 0.05)], flat(STEEL, coat=0.6), per=2)
        for q in (-1, 0, 1):
            tube("rebbio", [(-1.5 + q * 0.16, -1.75, 3.35, 0.04), (-1.5 + q * 0.17, -1.75, 3.85, 0.03)], flat(STEEL, coat=0.6), per=2, seg=8)
    griglia((1.35, -1.5, 0), 1.05)
    return view((0, 0, 2.9), 60)


def card_26():
    """Bufomino lo Smemorato: annaffia con cura. Il piccione, però."""
    orto("giorno")
    yield
    with posed((0.75, 0, 0)):
        g = god("menta", "ff8a34", "basso", right=(1.45, -1.2, 1.4, "aperta"), left=(-1.45, -1.6, 2.3, "presa"), mouth="riso", beard="foglie", mane="3f9a4a", length=1.0, open_=0.4, toga=0)
        strawhat(g.top(0, -0.15), 1.0)
        annaffiatoio((-1.85, -1.85, 1.95), (0, -28, 0), 1.0, RED)
    drops(((-2.1, -1.95, 2.2), (-2.25, -1.95, 1.75), (-1.95, -1.95, 1.65), (-2.15, -1.95, 1.35)), 1.4)
    piccione((-1.95, -2.1, 0), 1, 1.0)
    ortaggi((2.6, -1.6, 0), "cavolo", 1.1)
    return view((0, 0, 2.3), 66)


def card_27():
    """Sgrambaldo della Bocciofila: il dito nella boccia è entrato. Ora deve uscire."""
    bocciodromo("tramonto", sand="f0c080", wood="3f6a9a")
    yield
    with posed((-0.45, 0, 0), (0, -8, 0)):
        g = god("perla", "8ac83a", "tondo", "largo", right=(1.9, -1.4, 2.8, "presa", 1.1), left=(-1.8, -1.2, 3.8, "aperta"), mouth="urlo", beard="riccia", length=0.9, brow=0.9, open_=0.9, look=(0.7, -1, -0.1))
    boccia((1.6, -1.7, 2.75), 0.62, PURPLE)
    strokes((1.6, -1.7, 2.75), (40, 0, -40, -80), 0.85, 1.25)
    drops(((-1.45, -1.3, 5.1), (1.3, -1.3, 4.9)), 1.6)
    return view((0, 0, 2.8), 62)


def card_28():
    """Morccoffo il Dimenticato: aspetta gli invitati dal quarto secolo."""
    soffitta("4a7a8a", "7a5a5a")
    yield
    with posed((0, 0.2, 0)):
        g = god("lilla", "f0b83a", "normale", None, right=(1.5, -1.5, 2.1, "aperta"), left=None, mouth="muso", beard=None, hair="chignon", mane=SILVER, lash=True, brow=1.0, beads="ff8aa8", look=(0.4, -1, 0.1))
        p = g.top(0, 0.75)
        lathe("cappellino", [(0, 0.8), (0.4, 0), (0, 0)], flat(RED), (p.x + 0.55, p.y, p.z - 0.5), (0, 22, 0))
    tavolo((0, -1.7, 0), 2.3, 1.75, cloth="fff1d2")
    lathe("torta", [(0, 0), (0.75, 0), (0.75, 0.55), (0, 0.55)], flat("ff9ab8"), (-1.35, -2.2, 1.78))
    for i in range(6):
        a = i * math.tau / 6
        ball("panna", (-1.35 + math.cos(a) * 0.62, -2.2 + math.sin(a) * 0.62, 2.36), 0.15, flat(WHITE))
    candle((-1.35, -2.2, 2.3), 0.5, dish=False)
    for x in (0.1, 1.5):
        lathe("piatto", [(0, 0), (0.4, 0), (0.5, 0.08), (0, 0.05)], flat("7ad0e0"), (x, -2.3, 1.78))
    cobweb((1.15, -2.4, 3.0), 0.75, (0, 0, 0))
    return view((0, 0, 2.7), 62)


def card_29():
    """Sgratopone della Panchina: la panchina è sulla nuvola, si pesca di sotto."""
    cielo("blu", clouds=((-3.6, 12.0, 1.4), (3.6, 8.5, 1.3), (-3.8, 5.0, 1.0)))
    yield
    for x, y, z, r in ((-1.5, 0.3, 0.1, 1.0), (0, 0.2, 0.0, 1.2), (1.5, 0.3, 0.1, 1.0), (-0.8, -0.5, -0.2, 0.85), (0.8, -0.5, -0.2, 0.85)):
        ball("nuvola", (x, y, z), (r, 0.9, r * 0.62), flat("f6f7ff"))
    with posed((0, 0, 0.55)):
        panchina((0, 0.4, 0), 3.4, "ffb02e", legs="c8485a")
    with seduto("normale", 1.5, x=-0.2):
        g = god("terra", "4ac0a0", "normale", "seduto", (1.4, -1.6, 2.4, "presa"), (-1.3, -1.3, 1.7, "aperta"), "fischio", beard="lunga", length=1.0, look=(0.7, -1, -0.4))
        strawhat(g.top(0, -0.18), 0.85)
    tube("canna", [(1.0, -1.9, 2.9, 0.07), (1.6, -2.0, 3.9, 0.06), (2.1, -2.0, 4.7, 0.035)], flat(WOOD), per=5)
    tube("lenza", [(2.1, -2.0, 4.7, 0.02), (2.1, -2.0, 0.5, 0.02)], flat(WHITE), per=2, seg=6)
    ciabatta((2.1, -2.05, -0.05), (0, 160, 0), RED, 0.8)
    return view((0, 0, 2.6), 60)


def card_30():
    """Zumruffo l'Onnipotente: comanda le nuvole. Tutte tranne una."""
    parco("giorno", trees=((-3.5, 7, 1.7, "3f9a5a"), (3.5, 7, 1.7, "4fae5c")), lamp_=None)
    yield
    g = god("avorio", "e2483a", "normale", mouth="muso", beard="lunga", brow=-0.9, right=(1.6, -1.3, 1.4, "presa"), left=(-1.6, -1.3, 3.0, "punta"), look=(0, -1, 0.9), open_=0.5)
    alloro(g.top(0, -0.2))
    for x, r in ((-1.0, 0.65), (0, 0.9), (1.0, 0.7), (-0.45, 0.7), (0.5, 0.75)):
        ball("nuvoletta", (x, -0.4, 6.1 + r * 0.2), r, flat("6a72a8"))
    drops([(x, -1.4 + 0.1 * (i % 3), z) for i, (x, z) in enumerate(((-1.5, 5.0), (-1.2, 4.3), (1.3, 4.8), (1.55, 4.0), (-1.75, 3.7), (1.2, 5.3), (-1.0, 5.4), (0.4, 5.3), (1.8, 3.2)))], 1.6)
    ball("pozza", (0, -0.6, 0.03), (2.1, 1.3, 0.03), flat("6ac0f0", coat=0.6))
    return view((0, 0, 3.3), 60)


def card_31():
    """Pattoldo l'Onnipotente: ha potere su tutto, tranne che sul telecomando."""
    monolocale("3f9a8a", "4aa898", window=None, damp=False, floor="8a5a6a")
    lampada_piede((2.8, 3.2, 0), 1.7, "ff8a5a")
    box("quadro", (1.7, 0.12, 1.3), gold(0.5), (-1.9, 4.9, 6.4), bevel=0.05)
    box("quadro", (1.4, 0.16, 1.0), flat("f27aa8"), (-1.9, 4.88, 6.4), bevel=0.03)
    fulmine((-1.9, 4.75, 6.4), size=0.42)
    yield
    poltrona((0, 0.2, 0), "e2563a", 1.15)
    with seduto("tondo", 1.0, y=-0.5):
        g = god("lilla", "f0c83a", "tondo", "seduto", (1.7, -1.8, 2.3, "presa"), (-1.7, -1.3, 1.2, "aperta"), "muso", beard="lunga", brow=-0.6, look=(0.4, -1, -0.3), open_=0.5, length=0.9)
        alloro(g.top(0, -0.2))
    box("telecomando", (0.36, 0.2, 1.0), flat("3a3450", coat=0.4), (1.72, -2.65, 3.1), (14, 10, 0), bevel=0.06)
    for i, c in enumerate((RED, "ffd23a", GREEN, "4a90ff")):
        ball("tasto", (1.66 + 0.12 * (i % 2), -2.8, 3.4 - 0.2 * i), 0.07, flat(c))
    waves((1.95, -2.7, 3.75), 60, 2, 0.35, 0.3, 0.5)
    ciabatta((-1.6, -2.6, 0.12), (72, 0, 30), BLUE, 0.9)
    return view((0, 0, 2.9), 58)


def card_32():
    """Trubidorso del Cantiere: il buco nella staccionata ce l'ha fatto lui."""
    cielo("alba")
    box("terra", (40, 30, 0.2), flat("c87a58"), (0, 0, -0.1), bevel=0.01)
    yield
    with posed((0, 1.0, -1.2), (0, 0, 0), 1.38):
        g = god("menta", RED, "normale", None, mouth="oh", beard="corta", brow=0.8, open_=0.95, look=(0, -1, -0.1), specs=True)
    c = V((0.0, -0.25, 3.0))
    rng = random.Random(4)
    for i in range(-6, 7):
        x = i * 0.78
        color = ("ffb92e", "f2a81e")[i % 2]
        h = 6.2 + rng.uniform(-0.12, 0.12)
        half = 1.42 ** 2 - max(0, abs(x) - 0.2) ** 2
        if half > 0:
            d = math.sqrt(half)
            box("asse", (0.75, 0.16, c.z - d), flat(color), (x, -0.4, (c.z - d) / 2), bevel=0.04)
            box("asse", (0.75, 0.16, h - c.z - d), flat(color), (x, -0.4, (h + c.z + d) / 2), bevel=0.04)
        else:
            box("asse", (0.75, 0.16, h), flat(color), (x, -0.4, h / 2), bevel=0.04)
    for z in (0.8, 5.4):
        box("traversa", (12, 0.12, 0.3), flat("d8842a"), (0, -0.52, z), bevel=0.03)
    for a in range(0, 360, 30):
        q = math.radians(a + 8)
        tube("scheggia", [(math.cos(q) * 1.55, -0.55, c.z + math.sin(q) * 1.55, 0.09), (math.cos(q + 0.12) * 1.25, -0.6, c.z + math.sin(q + 0.12) * 1.25, 0.01)], flat("ffe0a0"), per=2, seg=6)
    for x in (-1, 1):
        ball("dito", (x * 1.35, -0.62, 2.35), (0.24, 0.3, 0.2), flat("8fe6c4"))
    cono((-2.1, -1.6, 0), 1.0)
    piccione((1.9, -1.7, 0), -1, 1.05)
    return view((0, 0, 3.0), 64)


def card_33():
    """Bugagnac l'Onnipotente: trono d'oro, e i piedi nella bacinella."""
    olimpo("viola", stars=20)
    box("gradino", (4.4, 3.4, 0.35), flat("e8e0f4"), (0, 0.4, 0.17), bevel=0.05)
    box("gradino", (3.6, 2.6, 0.35), flat("fff6e6"), (0, 0.6, 0.5), bevel=0.05)
    yield
    box("trono", (2.7, 0.4, 4.6), gold(0.6), (0, 1.0, 2.9), bevel=0.12)
    box("velluto", (2.2, 0.44, 3.6), flat("c8385a"), (0, 0.95, 2.9), bevel=0.1)
    box("seduta", (2.7, 1.8, 0.9), gold(0.6), (0, 0.1, 1.1), bevel=0.1)
    ball("sole", (0, 0.9, 5.5), 0.5, gold())
    for q in (-1, 1):
        box("bracciolo", (0.35, 1.7, 1.0), gold(0.6), (q * 1.35, 0.0, 1.8), bevel=0.1)
        ball("pomo", (q * 1.35, -0.85, 2.35), 0.28, flat("c8385a", coat=0.8))
    with seduto("normale", 1.55, y=-0.35):
        g = god("pesca", "3f58d8", "normale", "seduto", (1.35, -0.9, 1.45, "presa"), (-1.35, -0.9, 1.45, "presa"), "risata", beard="riccia", length=1.1, open_=0.25)
        crown(g.top(0, -0.1), (0, 6, 0), 0.95)
    lathe("bacinella", [(0, 0), (0.95, 0), (1.25, 0.75), (1.12, 0.75), (0, 0.2)], flat("4ac0d8", coat=0.6), (0, -1.75, 0.0))
    lathe("acqua", [(0, 0.6), (1.14, 0.6), (1.14, 0.64), (0, 0.64)], flat("c8f4ff", coat=0.6), (0, -1.75, 0))
    for x, y, z, r in ((-0.6, -2.3, 0.75, 0.22), (0.5, -2.4, 0.78, 0.26), (0.0, -2.5, 0.72, 0.18), (0.95, -1.9, 0.9, 0.16)):
        ball("bolla", (x, y, z), r, flat("e8fbff", coat=0.9))
    steam((0, -1.9, 1.0), 0.9, 3)
    return view((0, 0, 3.1), 58)


def card_34():
    """Grurumino lo Smemorato: un nodo al dito per ogni cosa da ricordare."""
    monolocale("8a6ad8", "9a7ae4", window=(2.2, 5.6), view_="ffb37a")
    yield
    g = god("oro", "3f9a6a", "normale", right=(1.55, -1.6, 3.0, "aperta", 1.35), left=(-1.55, -1.6, 3.0, "aperta", 1.35), mouth="boh", beard=None, hair="ricci", mane="e8604a", lash=True, brow=1.0, look=(-0.5, -1, -0.3))
    rng = random.Random(5)
    for q in (-1, 1):
        for i, c in enumerate((RED, "4a90ff", "4fd08a", PINK)):
            a = math.radians(90 - q * (20 + i * 30) + (0 if q > 0 else 0))
            p = V((q * 1.55 + math.cos(a) * 0.42, -1.8, 3.0 + math.sin(a) * 0.42))
            ball("nodo", p, 0.13, flat(c))
            for w in (-1, 1):
                tube("fiocco", [(*p, 0.04), (p.x + w * 0.2, p.y - 0.05, p.z + 0.16, 0.09), (p.x + w * 0.3, p.y, p.z + 0.02, 0.03)], flat(c), per=4, seg=8)
            tube("filo", [(*p, 0.035), (p.x + q * 0.2, p.y - 0.2, 1.8, 0.035), (rng.uniform(-1.2, 1.2), -2.5, 0.5, 0.035)], flat(c), seg=6)
    ball("gomitolo", (0.2, -2.6, 0.45), 0.5, flat(RED))
    for a in (-30, 20, 70):
        with posed((0.2, -2.6, 0.45), (a, a * 2, 0)):
            tube("filo", [(math.cos(i * math.tau / 14) * 0.5, math.sin(i * math.tau / 14) * 0.5, 0, 0.04) for i in range(15)], flat("ff8a7a"), per=2, seg=6)
    gatto((2.0, -1.7, 0), 0.85, "6a7ab8")
    return view((0, 0, 2.8), 62)


def card_35():
    """Blagalauro l'Onnipotente: accende e spegne il sole con la cordicella."""
    cielo("notte", 40, clouds=())
    nubi(4, color="b8c0f0", dark="8a94d8")
    ball("sole", (0.9, 0.6, 6.3), 1.0, flat("ffd23a", glow=1))
    for i in range(12):
        a = math.radians(i * 30)
        tube("raggio", [(0.9 + math.cos(a) * 1.15, 0.6, 6.3 + math.sin(a) * 1.15, 0.13), (0.9 + math.cos(a) * 1.65, 0.6, 6.3 + math.sin(a) * 1.65, 0.02)], flat("ffd23a", glow=1), per=2, seg=8)
    lathe("paralume", [(1.3, 0), (0.75, 0.95), (0, 0.95), (0, 0.8), (1.15, 0)], flat("e2563a"), (0.9, 0.6, 6.35))
    yield
    g = god("celeste", "f07ab0", "lungo", right=(1.55, -0.5, 4.6, "presa"), left=(-1.4, -1.2, 1.7, "aperta"), mouth="riso", beard="lunga", length=1.7, open_=0.35, look=(0.6, -1, 0.7), lean=-0.25)
    berretto(g, "2fa8a0", -1, 0.9)
    tube("cordicella", [(1.55, -0.7, 5.6, 0.04), (1.55, -0.75, 4.0, 0.04)], flat(WHITE), per=2, seg=6)
    ball("pomello", (1.55, -0.75, 3.95), 0.16, gold())
    return view((0.1, 0, 3.6), 56)


def card_36():
    """Morruldo lo Smemorato: ha messo tutto in frigo. Tranne il cibo."""
    monolocale("f0a83c", "f6b850", window=None, damp=False, floor="5a7a8a", bulb_=False)
    yield
    frigo((1.35, 1.0, 0), 1.25)
    fulmine((1.0, -0.35, 1.75), (0, 20, 0), 0.4)
    ciabatta((1.75, -0.35, 1.75), (0, 0, 0), RED, 0.55)
    clock((1.0, -0.4, 2.95), 0.36, frame="e2563a")
    with posed((1.75, -0.4, 2.35), (0, 0, 0), 0.38):
        coppa((0, 0, 0), 1.0)
    alloro((1.35, -0.45, 3.5), 0.55, (24, 0, 0))
    g = None
    with posed((-1.25, -0.8, 0), (0, 0, 14)):
        g = god("perla", "e2486a", "tondo", right=(1.5, -1.3, 2.9, "aperta"), left=(-1.0, -1.7, 3.5, "punta"), mouth="oh", beard="riccia", mane="f4d8a0", length=1.0, brow=0.8, look=(0.8, -1, 0.2))
    punto((-0.9, -1.0, 5.5), 0.85)
    return view((0, 0, 3.0), 56)


def card_37():
    """Brongatto dalle Mille Preghiere: la posta di oggi. Solo quella di oggi."""
    ufficio("d8704a", "f0d0a0", win=(-2.6, 2.6), lit=1)
    yield
    with posed((0.2, 0.3, -0.4)):
        g = god("celeste", TEAL, "normale", None, right=(1.9, -0.8, 4.4, "aperta"), mouth="urlo", beard="nuvola", length=0.6, brow=1.0, open_=0.9, look=(0.3, -1, 0.4))
        lettera((-0.3, -1.0, 5.45), (0, 24, 0), 0.75, False)
    mucchio((0, -0.9, 0), 3.0, 2.15, 60, 3, 1.3)
    lettere(((-2.0, -1.0, 4.4, 0.7), (-1.3, -0.5, 6.0, 0.6), (2.1, -0.6, 6.0, 0.7)), 4)
    return view((0, 0, 3.0), 60)


def card_38():
    """Trunerello della Pensione Minima: cena di gala, un'oliva in due portate."""
    monolocale("4a6ab8", "5678c8", window=(2.1, 5.7), view_="2c3278", floor="6a4a5a")
    yield
    g = god("rosa", "f0b83a", "secco", None, right=(1.45, -1.7, 2.75, "presa"), left=(-1.45, -1.7, 2.75, "presa"), mouth="muso", beard="corta", brow=0.8, look=(0, -1, -0.7))
    tavolo((0, -1.7, 0), 1.9, 1.55, cloth="fff6e6")
    lathe("piatto", [(0, 0), (0.7, 0.0), (1.0, 0.12), (0.95, 0.14), (0, 0.05)], flat("8ad0f0", coat=0.4), (0, -2.1, 1.6))
    ball("oliva", (0, -2.15, 1.82), (0.2, 0.17, 0.17), flat("7ab83a", coat=0.8))
    ball("nocciolo", (0.14, -2.28, 1.84), 0.06, flat(RED))
    for q in (-1, 1):
        tube("posata", [(q * 1.45, -1.95, 2.45, 0.07), (q * 1.4, -1.95, 3.5, 0.05)], flat(STEEL, coat=0.8), per=2, seg=8)
    ball("cucchiaio", (1.4, -1.98, 3.65), (0.17, 0.06, 0.26), flat(STEEL, coat=0.8))
    for i in (-1, 0, 1):
        tube("rebbio", [(-1.4 + i * 0.1, -1.95, 3.45, 0.035), (-1.4 + i * 0.1, -1.95, 3.85, 0.03)], flat(STEEL, coat=0.8), per=2, seg=6)
    panno([(-0.62, -1.3, 2.75), (0, -1.55, 2.45), (0.62, -1.3, 2.75)], WHITE, 0.2)
    candle((-1.3, -1.5, 1.6), 0.75)
    return view((0, 0, 2.9), 62)


def card_39():
    """Gnonenocchio dell'Olimpo in Affitto: letto compreso, piedi esclusi."""
    monolocale("5aa86a", "68b878", window=None, damp=False, floor="8a5a4a", bulb_=False)
    yield
    for y, h in ((2.0, 3.4), (-2.0, 1.7)):
        for x in (-1.45, 1.45):
            tube("pomo", [(x, y, 0, 0.1), (x, y, h, 0.1)], gold(0.5), per=2, seg=10)
            ball("pomo", (x, y, h + 0.1), 0.2, gold())
    box("testiera", (2.9, 0.16, 1.4), flat("8a4a9a"), (0, 2.0, 2.3), bevel=0.08)
    box("materasso", (2.8, 4.0, 0.6), flat("fff1d2"), (0, 0, 0.95), bevel=0.15)
    ball("cuscino", (0, 1.2, 1.45), (1.2, 0.7, 0.3), flat("8ad0f0"))
    with posed((0, 1.15, 1.75), (-62, 0, 0), 0.95):
        g = nume([((0, 0, 0), (1.06, 0.98, 1.0))], [], "terra", 0, 0, 1.06, None, None, mouth="oh", beard="lunga", length=1.2, hair="lati", open_="dorme")
        berretto(g, "8a56d0", 1, 0.9)
    plaid((0, -0.6, 1.5), (2.9, 2.8, 0.7), "3f7be0", "ffd23a")
    for q in (-1, 1):
        x = q * 0.55
        tube("gamba", [(x, -1.6, 1.6, 0.26), (x, -2.9, 1.5, 0.24)], flat("d8905c"), per=2)
        ball("piede", (x, -3.1, 1.75), (0.3, 0.24, 0.5), flat("d8905c"), (0, q * 12, 0))
        for i in range(4):
            ball("dito", (x + q * (-0.18 + i * 0.13), -3.2, 2.2 - 0.05 * i), 0.11, flat("e8a878"))
    zeds((1.1, 0.8, 4.0), 1.5)
    return view((0, 0, 1.75), 60, (-0.4, -11.0, 7.0))


def card_40():
    """Patpone lo Smemorato: «ma dove avrò messo il cappello?»."""
    parco("rosa", trees=((-3.6, 6, 1.7, "8a5ac8"), (3.6, 6, 1.8, "c85a9a")), grass="7ac8a8", hedge="5a4a9a")
    yield
    g = god("avorio", "2fa8a0", "basso", right=(1.7, -1.3, 2.6, "aperta"), left=(-1.7, -1.3, 2.6, "aperta"), mouth="boh", beard="nuvola", length=0.8, brow=0.9, look=(0.5, -1, 0.5))
    p = g.top(0, 0)
    strawhat((p.x, p.y, p.z - 0.25), 0.95)
    coppola((p.x + 0.08, p.y, p.z + 0.42), 0.8, (0, 5, 0), "e2563a")
    elmetto((p.x - 0.05, p.y, p.z + 0.95), 0.72, (0, -7, 0))
    toque((p.x + 0.06, p.y, p.z + 1.45), 0.62)
    fazzoletto((p.x + 0.1, p.y, p.z + 2.05), 0.6, "ff8ab0", (0, 8, 0))
    crown((p.x + 0.12, p.y, p.z + 2.35), (0, 10, 0), 0.5)
    piccione((2.0, -2.2, 0), -1, 1.0)
    return view((0, 0, 3.0), 62)


def card_41():
    """Grutoldo della Pensione Minima: in coda dal giorno in cui era sbarbato."""
    ufficio("4a8ac0", "f0d0b0", lit=1)
    box("tabellone", (2.6, 0.3, 1.5), flat("3a3468", coat=0.3), (0, 4.4, 7.0), bevel=0.08)
    digits((0, 4.15, 7.0), "003", 0.95, "ffb03a")
    yield
    g = god("lilla", "d8483a", "lungo", right=(1.4, -1.5, 3.3, "presa"), left=(-1.35, -1.2, 1.7, "aperta"), mouth="muso", beard="lunga", length=2.7, wide=1.25, open_=0.32, brow=0.7)
    # la barba prosegue sul pavimento
    for i, (dx, c) in enumerate(((-0.45, WHITE), (0.0, "e4dcd8"), (0.45, WHITE))):
        tube("barba", [(dx * 0.7, -1.25, 0.75, 0.3), (dx, -1.7, 0.2, 0.32), (dx + 0.9, -2.4, 0.16, 0.3), (1.9 + dx * 0.4, -2.2 - dx, 0.15, 0.22), (2.7, -1.6 - dx, 0.12, 0.04)], flat(c), squash=0.6)
    t = empty((1.42, -1.85, 3.85), (0, 8, 0), 0.7)
    box("numerino", (1.6, 0.05, 1.0), flat("ffd23a"), parent=t, bevel=0.02)
    digits((0, -0.06, 0), "998", 0.62, INK, 0, t)
    piccione((-1.7, -2.3, 0), 1, 1.0)
    gatto((1.5, -2.7, 0.1), 0.7, "ff9a4a", sleep=True)
    return view((0, 0, 3.0), 60)


def card_42():
    """Gnorurello l'Onnipotente: ha domato i mari. La sdraio, invece, no."""
    spiaggia("giorno")
    umbrella((-2.2, 2.5, 3.6), (0, -8, 0), "e2563a", 1.7)
    tube("palo", [(-2.05, 2.5, 0, 0.09), (-2.25, 2.5, 3.6, 0.09)], flat(WHITE), per=2)
    yield
    with posed((0, -0.2, 0.2), (0, 5, 0)):
        g = god("corallo", "ffd23a", "tondo", ((-0.85, -2.2, 1.9), (0.85, -2.2, 2.0)), (1.9, -1.0, 3.3, "aperta"), (-1.9, -1.0, 3.2, "aperta"), "urlo", beard="corta", toga=None, brow=0.9, open_=0.9, pattern=lambda p, n: None)
        occhiali_su(g)
    # la sdraio che lo ha inghiottito
    for i in range(6):
        for (y0, z0), (y1, z1) in (((0.35, 0.35), (1.0, 3.6)),):
            box("tela", (0.45, 0.1, 3.4), flat((WHITE, "4a90ff")[i % 2]), (-1.12 + i * 0.45, 0.95, 1.95), (-12, 0, 0), bevel=0.02)
        box("tela", (0.45, 1.9, 0.1), flat((WHITE, "4a90ff")[i % 2]), (-1.12 + i * 0.45, -0.3, 0.42), (14, 0, 0), bevel=0.02)
    for q in (-1, 1):
        tube("telaio", [(q * 1.45, 1.4, 3.75, 0.12), (q * 1.45, -1.5, 0.1, 0.12)], flat(WOOD, coat=0.3), per=2, seg=10)
        tube("telaio", [(q * 1.55, -1.7, 1.9, 0.12), (q * 1.55, 1.3, 0.1, 0.12)], flat(WOOD, coat=0.3), per=2, seg=10)
    tube("telaio", [(-1.5, 1.4, 3.75, 0.12), (1.5, 1.4, 3.75, 0.12)], flat(WOOD, coat=0.3), per=2, seg=10)
    tube("telaio", [(-1.6, -1.7, 1.9, 0.13), (1.6, -1.7, 1.9, 0.13)], flat(WOOD, coat=0.3), per=2, seg=10)
    for x in (-1, 1):
        strokes((x * 2.0, -1.4, 2.0), (0 if x > 0 else 180, 25 if x > 0 else 155), 0.3, 0.75)
    for x, c in ((-1.8, "ff8a7a"), (2.1, "ffd0a0")):
        ball("conchiglia", (x, -2.6, 0.12), (0.26, 0.2, 0.12), flat(c))
    return view((0, 0, 2.8), 60)


def card_43():
    """Frogapone della Panchina: si leggono il giornale in tre."""
    parco("alba", trees=((-3.4, 6, 1.8, "4fae8c"), (3.5, 7, 1.7, "3f9a7a")), grass="9ad06a")
    panchina((0, 0.4, 0), 4.2, "c8485a")
    yield
    with seduto("normale", y=-0.25):
        g = god("ulivo", "8a56d0", "normale", "seduto", (1.3, -1.8, 1.75, "presa"), (-1.3, -1.8, 1.75, "presa"), "risata", beard="lunga", length=0.7, look=(0, -1, -0.8), open_=0.55, specs=True)
        p = g.top(0, 0)
        piccione((p.x, p.y, p.z - 0.05), 1, 0.85, peck=True)
    giornale((0, -2.1, 1.5), (-22, 0, 0), 1.25, w=2.2, h=1.25, pic="ffb02e")
    piccione((-1.7, -0.3, 1.0), 1, 0.95, "d8b8a0")
    piccione((1.85, -0.3, 1.0), -1, 0.95, "8a7ac0")
    return view((0, 0, 2.6), 60)


def card_44():
    """Fromino il Dimenticato: tra gli scatoloni, dietro la cyclette."""
    soffitta("7a4a8a", "6a4a5a")
    scatolone((-2.6, 3.0, 0), 1.7, (0, 0, 8), open_=False)
    scatolone((-2.4, 3.0, 1.62), 1.3, (0, 0, -14), "e8b870", False)
    scatolone((2.8, 3.2, 0), 1.8, (0, 0, -10), "c89a60", False)
    anfora((2.7, 3.0, 1.72), 1.1)
    yield
    with posed((-0.1, 0, 0)):
        g = god("perla", "8a94c4", "normale", mouth="oh", beard="riccia", right=(1.6, -1.2, 3.0, "aperta"), left=(-1.45, -1.3, 1.6, "aperta"), look=(0, -1, 0), open_=0.75, brow=0.8, hem="c4cce4", mane="d4daf0", sandals="8a94c4")
        lathe("abatjour", [(1.05, -0.35), (0.55, 0.75), (0, 0.75), (0, 0.6), (0.95, -0.3)], flat("ff8a5a"), g.top(0, 0.12), (0, 8, 0))
        for i in range(7):
            tube("frangia", [(math.cos(math.radians(200 + i * 23)) * 1.02, math.sin(math.radians(200 + i * 23)) * 1.02 + g.c.y, g.top().z - 0.23, 0.05), (math.cos(math.radians(200 + i * 23)) * 1.04, math.sin(math.radians(200 + i * 23)) * 1.04 + g.c.y, g.top().z - 0.42, 0.04)], gold(0.2), per=2, seg=6)
    cobweb((-2.75, -1.2, 3.2), 0.95, (0, 0, 0))
    ragno = V((-2.0, -1.3, 1.95))
    ball("ragno", ragno, 0.17, flat("5a3a7a", coat=0.5))
    for q in (-1, 1):
        for i in range(3):
            tube("zampa", [(*ragno, 0.03), (ragno.x + q * 0.28, ragno.y, ragno.z + 0.18 - i * 0.12, 0.03), (ragno.x + q * 0.36, ragno.y, ragno.z - 0.06 - i * 0.12, 0.02)], flat(INK), per=3, seg=6)
    lathe("palla", [(0, -0.45), (0.35, -0.3), (0.46, 0), (0.35, 0.3), (0, 0.45)], flat("4ac0b0", coat=0.5), (1.9, -2.0, 0.46))
    puff((1.7, -1.4, 3.8), 0.5, "d8d0e8")
    return view((0, 0, 2.8), 62)


def card_45():
    """Bronmbadorso il Dimenticato: gli invitati lo usano come attaccapanni."""
    monolocale("c8485a", "d8586a", window=None, damp=False, floor="e0b080", bulb_=False)
    box("porta", (2.2, 0.2, 5.4), flat("3f8a78"), (2.4, 5.0, 2.7), bevel=0.06)
    ball("pomolo", (1.6, 4.8, 2.6), 0.16, gold())
    yield
    g = god("menta", "f0d8a0", "lungo", right=(1.9, -0.6, 4.2, "punta"), left=(-1.9, -0.6, 3.9, "punta"), mouth="muso", beard="punta", brow=0.6, open_=0.42)
    p = g.top(0, 0)
    strawhat((p.x, p.y, p.z - 0.2), 0.9, (0, -7, 0), "ffd98a", BLUE)
    # cappotto, borsa e ombrello
    box("cappotto", (1.0, 0.45, 2.3), flat("3f58b8"), (-1.95, -0.75, 2.5), (0, 4, 0), bevel=0.16)
    box("manica", (0.34, 0.4, 1.7), flat("4a68cc"), (-2.5, -0.8, 2.7), (0, 9, 0), bevel=0.12)
    for z in (3.0, 2.5, 2.0):
        ball("bottone", (-1.85, -1.0, z), 0.08, gold())
    tube("tracolla", [(1.35, -0.8, 2.4, 0.05), (1.75, -0.85, 4.15, 0.05), (2.2, -0.8, 2.4, 0.05)], flat("8a4a2b"), seg=8)
    box("borsa", (1.15, 0.5, 0.85), flat("ff8a34", coat=0.4), (1.78, -0.85, 2.0), bevel=0.14)
    ball("fibbia", (1.78, -1.12, 2.1), 0.11, gold())
    panno([(-0.75, -0.95, 2.7), (-0.2, -1.55, 2.35), (0.55, -1.2, 2.75)], "ffd23a", 0.2)
    piccione((0.9, -2.3, 0), -1, 0.95)
    return view((0, 0, 3.0), 60)


def card_46():
    """Plombatto il Dimenticato: finalmente una foto! No, era per il piccione."""
    olimpo("oro", cols=((-3.4, 5.5), (3.4, 5.5)))
    yield
    with posed((0.75, 0.9, 0)):
        g = god("mare", "ff7a5a", "normale", right=(1.7, -1.1, 4.0, "aperta"), left=(-1.6, -1.2, 3.8, "aperta"), mouth="risata", beard="alghe", mane="a8f0e0", length=1.4, brow=0.5)
        aureola(g, (16, 10, 0))
    # il piccione in posa, col flash
    with posed((-1.35, -1.7, 0), (0, 0, 0), 1.35):
        lathe("piedistallo", [(0, 0), (0.6, 0), (0.6, 0.15), (0.45, 0.22), (0.45, 0.62), (0.6, 0.7), (0.6, 0.85), (0, 0.85)], flat(WHITE))
        piccione((0, 0, 0.83), 1, 1.0, hat=lambda p: crown((p[0], p[1], p[2] - 0.02), (0, 0, 0), 0.3))
    box("macchina", (0.95, 0.5, 0.62), flat("4a4468", coat=0.4), (1.55, -3.1, 0.9), (0, 0, 28), bevel=0.08)
    lathe("obiettivo", [(0, 0), (0.24, 0), (0.24, 0.3), (0, 0.3)], flat(INK, coat=0.7), (1.3, -2.9, 0.9), (0, -90, 20), seg=20)
    ball("flash", (1.45, -3.05, 1.35), 0.2, flat(WHITE, glow=1))
    strokes((1.35, -3.1, 1.45), (110, 145, 180, 75), 0.3, 0.75, "fff6a0")
    return view((0, 0, 2.9), 58)


def card_47():
    """Plorumino della Bocciofila: accosto perfetto. Al suo alluce."""
    bocciodromo("viola", sand="f0c8a0", wood="2f9a8a")
    yield
    with posed((0, 0, 0.25), (0, 10, 0)):
        g = god("pesca", "3fb878", "normale", ((-0.4, -0.2, 0.14), (0.75, -1.2, 1.25)), (1.35, -1.7, 1.9, "presa"), (-1.7, -1.2, 3.6, "aperta"), "urlo", beard=None, hair="ciuffo", mane="e8604a", brow=1.0, open_=0.95, toga=0, look=(0.4, -1, -0.5))
        occhiali(g, RED)
    ball("alluce", (1.25, -1.95, 1.7), 0.33, flat("ff4a4a", coat=0.5))
    strokes((1.25, -2.0, 1.7), (60, 20, -20, -60), 0.45, 0.85, "fff04a")
    boccia((1.1, -2.6, 0.45), 0.42, BLUE)
    drops(((-1.0, -1.4, 4.9), (1.6, -1.4, 4.7)), 1.7)
    return view((0, 0, 2.9), 60)


def card_48():
    """Frolalauro della Panchina: il cartello «vernice fresca» l'ha letto dopo."""
    PAINT = "2b46d4"
    parco("giorno", trees=((-3.6, 6, 1.6, "3f9a5a"), (3.5, 6.5, 1.9, "4fae5c")), lamp_=(3.0, 4.6))
    panchina((-0.9, 1.2, 0), 3.8, PAINT)
    lathe("barattolo", [(0, 0), (0.5, 0), (0.5, 0.75), (0.42, 0.75), (0, 0.6)], flat(STEEL, coat=0.6), (-2.2, -1.6, 0))
    lathe("vernice", [(0, 0.62), (0.44, 0.62), (0.44, 0.68), (0, 0.68)], flat(PAINT, coat=0.6), (-2.2, -1.6, 0))
    tube("pennello", [(-2.25, -1.7, 0.6, 0.08), (-2.7, -1.7, 1.5, 0.06)], flat(WOOD), per=2)
    yield
    paint = rgb(PAINT)

    def righe(p, n):
        if 0.35 < p.z < 2.0 and p.y < 0 and math.sin(p.z * 9.5) > 0.1 and abs(p.x) < 1.0:
            return paint
        return None
    with posed((0.35, -0.9, 0), (0, 0, 0)):
        g = god("celeste", "fff1d2", "tondo", right=(1.75, -1.4, 1.4, "aperta"), left=(-1.75, -1.4, 1.4, "aperta"), mouth="oh", beard="corta", brow=1.0, look=(0, -1, -0.9), open_=0.8, pattern=righe, robe2="f0dcb0", toga=0)
        coppola(g.top(0, -0.22), 0.95, color="4a6aa8")
    for x, z in ((2.1, 1.35), (-1.4, 1.35)):
        ball("mano", (x, -2.65, z), (0.2, 0.06, 0.17), flat(PAINT, coat=0.6))
    drops(((2.1, -2.6, 0.75), (0.4, -2.5, 0.3), (1.3, -2.5, 0.25)), 1.1, PAINT)
    return view((0, 0, 2.6), 58)


def card_49():
    """Sgranepone l'Onnipotente: ha soffiato un po' troppo sulle candeline."""
    bar("e8a83c", "a85a2a", floor="fff1d2", machine=False)
    yield
    with posed((-1.0, 0.2, 0), (0, 0, 24)):
        g = god("lilla", "3f7be0", "normale", right=(1.1, -1.4, 1.7, "aperta"), left=(-1.1, -1.4, 1.7, "aperta"), mouth="fischio", beard="lunga", length=0.9, open_=0.15, brow=0.2)
        for q in (-1, 1):
            ball("guanciona", g.front(g.c.x + q * 0.62, g.mz + 0.2, -0.05), (0.36, 0.3, 0.33), flat("c890e4"))
        alloro(g.top(0, -0.2))
    for a, b, z in ((0.0, 1.3, 3.05), (0.1, 1.7, 2.75), (0.0, 1.3, 2.45)):
        tube("soffio", [(a, -2.0, z, 0.06), ((a + b) / 2, -2.05, z + 0.14, 0.09), (b, -2.0, z, 0.03)], flat(WHITE, glow=1), seg=8)
    with posed((1.75, -1.3, 2.4), (0, 48, 0), 0.95):
        for i, (r, c) in enumerate(((1.0, "ff9ab8"), (0.72, "fff1d2"), (0.45, "8ae0d0"))):
            lathe("torta", [(0, 0), (r, 0), (r, 0.6), (0, 0.6)], flat(c, coat=0.2), (0, 0, i * 0.6))
            for j in range(10):
                a = j * math.tau / 10
                ball("panna", (math.cos(a) * r, math.sin(a) * r, i * 0.6 + 0.6), 0.12, flat(WHITE))
        for x in (-0.25, 0, 0.25):
            tube("candelina", [(x, 0, 1.8, 0.06), (x, 0, 2.2, 0.06)], flat(RED), per=2, seg=8)
    for x, z in ((2.5, 4.9), (1.3, 5.3), (2.3, 1.2), (0.9, 1.0)):
        ball("panna", (x, -1.6, z), 0.2, flat(WHITE))
    box("tavolino", (2.2, 1.6, 0.16), flat("e2563a"), (1.3, -0.6, 1.0), bevel=0.04)
    tube("gamba", [(1.3, -0.6, 0, 0.12), (1.3, -0.6, 1.0, 0.12)], flat(INK), per=2)
    return view((0.1, 0, 3.0), 56)


def card_50():
    """Buzzizilla Ex Fulminatore: marshmallow al volo sull'ultimo fulmine buono."""
    rovine("notte", grass="3f7a8a")
    for x, r in ((-0.35, 14), (0.3, -16), (0.0, 90)):
        tube("legno", [(1.2 + x * 2, -1.8, 0.15, 0.14), (1.2 - x * 2, -1.5, 0.35, 0.13)], flat("8a4a30"), per=2)
    flame((1.2, -1.6, 0.2), size=0.95)
    yield
    with posed((-0.95, -0.2, 0)):
        lathe("rocchio", [(0, 0), (0.95, 0), (0.95, 0.75), (0, 0.75)], flat("e8e0f4"), seg=24)
        with seduto("pera", 0.72, y=-0.25):
            g = god("brace", "ffd23a", "pera", "seduto", (1.5, -1.6, 2.1, "presa"), (-1.4, -1.2, 1.3, "presa"), "risata", beard="riccia", mane="ffd8a0", look=(0.7, -1, -0.3), length=0.9)
            corna(g, GOLD, 0.7)
    fulmine((1.15, -2.1, 2.75), (0, 62, 0), 0.95)
    for i in range(3):
        block("marshmallow", (1.55 + i * 0.32, -2.2, 2.42 - i * 0.18), (0.2, 0.2, 0.22), flat((WHITE, "ffb8d0", WHITE)[i]), (0, 60, 0), n=4)
    return view((0, 0, 2.6), 58)


def card_51():
    """Gnofonocchio l'Onnipotente: ha creato le stelle, ma il filo nell'ago…"""
    monolocale("4a9a9a", "56a8a8", window=(-2.2, 5.6), view_="ff9f8a")
    yield
    g = god("terra", "ff8ab0", "armadio", "largo", right=(0.75, -2.2, 3.05, "presa"), left=(-0.75, -2.2, 3.0, "presa"), mouth="boh", beard=None, hair="chignon", mane="fff1d2", lash=True, brow=0.2, eyes="storti", open_=0.6, look=(0, -1, -0.5), specs=True)
    tube("ago", [(0.7, -2.55, 2.7, 0.05), (0.65, -2.55, 3.75, 0.03)], flat(STEEL, coat=0.8), per=2, seg=8)
    tube("cruna", [(0.7 + math.cos(a * math.tau / 10) * 0.1, -2.55, 2.62 + math.sin(a * math.tau / 10) * 0.17, 0.035) for a in range(11)], flat(STEEL, coat=0.8), per=2, seg=6)
    tube("filo", [(-0.6, -2.6, 3.0, 0.045), (-0.1, -2.7, 2.85, 0.045), (0.3, -2.7, 3.15, 0.045), (0.42, -2.65, 2.95, 0.045)], flat(RED), seg=8)
    tube("filo", [(-0.85, -2.5, 2.7, 0.045), (-1.3, -2.6, 1.6, 0.045), (-1.7, -2.7, 0.5, 0.045)], flat(RED), seg=8)
    lathe("rocchetto", [(0, 0), (0.42, 0), (0.42, 0.12), (0.3, 0.14), (0.3, 0.76), (0.42, 0.78), (0.42, 0.9), (0, 0.9)], flat(RED), (-1.8, -2.6, 0))
    box("toppa", (0.8, 0.06, 0.8), flat("4a90ff"), g.front(0.6, 1.35, 0.05), (-8, 10, 0), bevel=0.02)
    return view((0, 0, 2.8), 62)


def card_52():
    """Patmbalauro del Cantiere: la ruspa lo porta su, che da lì si vede meglio."""
    cantiere("menta", dirt="d8986a", crane=False, net=True)
    escavatore((-2.0, 1.2, 0), 1.15, arm=((1.0, 2.0), (1.6, 4.0), (2.4, 2.9)))
    yield
    with posed((1.2, -0.6, 2.55)):
        lathe("benna", [(0, -1.0), (1.2, -1.0), (1.2, 1.0), (0, 1.0)], flat("ffb91e", coat=0.5), (0, 0, 0.35), (90, 0, 0), seg=6)
        for x in (-0.7, 0, 0.7):
            tube("dente", [(x, -1.15, -0.35, 0.14), (x, -1.4, -0.75, 0.03)], flat(STEEL, coat=0.6), per=2, seg=8)
        with posed((0, 0, 0.4), (0, 0, 0), 0.92):
            g = god("rosa", "3f7be0", "normale", None, right=(1.7, -1.2, 3.4, "aperta"), left=(-0.9, -1.5, 2.1, "presa"), mouth="risata", beard="punta", length=1.2, look=(-0.3, -1, -0.4))
            elmetto(g.top(0, -0.2), 1.0, color="ff5a4a")
    strokes((1.2, -1.0, 3.0), (205, -25, 230), 1.7, 2.2)
    return view((0, 0, 3.3), 54)


def card_53():
    """Blagamino lo Smemorato: porta a spasso l'anfora. Il cane è a casa."""
    parco("tramonto", trees=((-3.6, 7, 1.7, "c86a3a"), (3.4, 6, 1.9, "d8843a")), grass="b8b84a", hedge="8a6a2a", lamp_=(-2.9, 4.4))
    yield
    with posed((-0.9, 0, 0), (0, 6, 0)):
        g = god("celeste", "f0c83a", "pera", "piedi", right=(1.7, -1.4, 2.3, "presa"), left=(-1.6, -1.0, 2.6, "aperta"), mouth="fischio", beard="lunga", length=1.3, open_=0.45, look=(0.4, -1, 0.3))
        coppola(g.top(0, -0.22), 0.95, color="8a4a2b")
        notes(((1.2, -1.2, 4.4, 8), (1.9, -1.2, 5.0, -10)), WHITE)
    tube("guinzaglio", [(0.85, -1.6, 2.2, 0.05), (1.3, -1.8, 1.3, 0.05), (1.75, -1.7, 1.6, 0.05)], flat(RED), seg=8)
    with posed((1.75, -1.6, 0.2), (0, 8, 0)):
        anfora((0, 0, 0), 1.0, "e2703a")
        tube("collare", [(math.cos(a * math.tau / 12) * 0.3, math.sin(a * math.tau / 12) * 0.3, 1.65, 0.07) for a in range(13)], flat(RED), per=2, seg=8)
        for q in (-1, 1):
            lathe("ruota", [(0, -0.08), (0.24, -0.08), (0.24, 0.08), (0, 0.08)], gold(), (q * 0.35, -0.3, 0.06), (90, 0, 0), seg=16)
    return view((0, 0, 2.7), 60)


def card_54():
    """Sgraneldo l'Onnipotente: tiene in equilibrio l'universo. Quasi."""
    cielo("viola", 40, clouds=())
    ball("collina", (0, 2, -7.6), (12, 8, 7.6), flat("3f8a9a"))
    yield
    with posed((0, 0, 0), (0, -7, 0)):
        g = god("oro", "e2483a", "secco", "corsa", right=(1.75, -1.0, 3.4, "aperta"), left=(-1.75, -1.0, 3.0, "aperta"), mouth="oh", beard="riccia", mane="fff1d2", length=0.8, brow=0.9, look=(0.2, -1, 0.9), open_=0.9)
    for (x, z), r, c, ring in (((-2.05, 4.1), 0.45, "4ac0b0", False), ((-1.6, 5.6), 0.5, "ff7a9a", True), ((0.0, 6.4), 0.42, "ffb02e", False), ((1.5, 5.8), 0.55, "6a90ff", False), ((2.1, 4.4), 0.42, "ff8a4a", True)):
        pianeta((x, -1.0, z), r, c, ring)
    for a in (150, 115, 65, 30):
        q = math.radians(a)
        tube("arco", [(math.cos(q + 0.1) * 2.25, -0.8, 3.9 + math.sin(q + 0.1) * 2.55, 0.04), (math.cos(q - 0.1) * 2.25, -0.8, 3.9 + math.sin(q - 0.1) * 2.55, 0.04)], flat(WHITE, glow=1), per=2, seg=6)
    return view((0, 0, 3.4), 58)


def card_55():
    """Gnozzildo del Cantiere: il progetto è chiarissimo. È sottosopra."""
    cantiere("alba", dirt="d08a62", net=False)
    cono((-2.3, 0.8, 0), 1.0)
    yield
    with posed((0, 0.2, 0)):
        g = god("notte", "ff8a34", "tondo", right=(1.35, -1.9, 2.0, "presa"), left=(-1.35, -1.9, 2.0, "presa"), mouth="boh", beard="nuvola", length=0.6, brow=0.4, look=(0, -1, -0.7), specs=True, mane="e6ecfa")
        elmetto(g.top(0, -0.22), 1.0, color=WHITE)
    t = empty((0, -2.35, 1.4), (-12, 180, 0), 1.0)
    box("progetto", (2.9, 0.05, 1.8), flat("2f62c0"), parent=t, bevel=0.02)
    lin = flat("d8f0ff", glow=1)
    for a, b in (((-1.0, -0.6), (1.0, -0.6)), ((-1.0, 0.25), (1.0, 0.25)), ((-1.0, 0.25), (0, 0.72)), ((1.0, 0.25), (0, 0.72)), *(((x, -0.6), (x, 0.25)) for x in (-0.8, -0.27, 0.27, 0.8))):
        for s in (-0.05, 0.05):
            tube("linea", [(a[0], s, a[1], 0.035), (b[0], s, b[1], 0.035)], lin, per=2, seg=6).parent = t
    piccione((2.1, -2.3, 0), -1, 1.0, hat=lambda p: elmetto((p[0], p[1], p[2] - 0.02), 0.3))
    punto((1.7, -0.8, 4.9), 0.75)
    return view((0, 0, 2.8), 60)


def card_56():
    """Plozzidorso della Pensione Minima: riscaldamento centralizzato, cioè una candela."""
    monolocale("5a6ab0", "6676c0", window=(2.1, 5.7), view_="2c3278", floor="5a5070", damp=True)
    box("calorifero", (1.8, 0.35, 1.4), flat("c8d0e8", coat=0.4), (2.1, 4.6, 0.95), bevel=0.08)
    yield
    with posed((0, 0.2, 0)):
        g = god("celeste", "8a3a6a", "basso", None, right=(0.75, -1.9, 1.3, "aperta"), left=(-0.75, -1.9, 1.3, "aperta"), mouth="muso", beard="corta", brow=0.9, open_=0.5, look=(0, -1, -0.6), nose=1.1)
        berretto(g, "3fa86a", 1, 0.9)
        # il plaid sulle spalle
        for q in (-1, 1):
            tube("plaid", [(q * 0.35, 0.7, 1.75, 0.5), (q * 1.15, 0.1, 1.45, 0.52), (q * 1.25, -0.5, 0.75, 0.55), (q * 1.05, -0.7, 0.25, 0.55)], flat("d8405a"), squash=0.8)
            for z in (0.4, 0.95, 1.45):
                tube("riga", [(q * 1.78, 0.0, z, 0.06), (q * 1.65, -0.72, z, 0.06), (q * 1.1, -1.12, z - 0.1, 0.06)], flat("ffd23a"), seg=8)
    candle((0, -2.5, 0), 1.1)
    for x, z in ((-1.9, 4.2), (2.0, 3.7), (-2.2, 2.9)):
        for a in (0, 60, 120):
            box("fiocco", (0.4, 0.06, 0.06), flat(WHITE, glow=1), (x, -0.8, z), (0, a, 0), bevel=0.01)
    return view((0, 0, 2.4), 66)


def card_57():
    """Gnomino Ex Fulminatore: ha lavato i fulmini. A trenta gradi, si sono ristretti."""
    olimpo("giorno", temple=False, cols=())
    colonna((-2.9, 0.6, 0), 6.6, 0.42)
    colonna((2.9, 0.6, 0), 6.6, 0.42)
    bucato((-2.7, -0.2, 6.2), (2.7, -0.2, 6.2), (("fulmine", GOLD), ("toga", "f07ab0"), ("fulmine", GOLD), ("mutande", "8ad0f0"), ("fulmine", GOLD), ("calzino", RED)), 0.18)
    yield
    with posed((0.1, -0.6, 0)):
        g = god("ulivo", "8a56d0", "tondo", right=(1.8, -1.2, 2.9, "presa"), left=(-1.6, -1.6, 1.4, "presa"), mouth="muso", beard=None, hair="bigodini", mane="d8b0e8", lash=True, brow=0.8, look=(0.7, -1, -0.1), beads="ff8aa8", hs=0.95)
        fulmine((1.85, -1.5, 3.55), (0, 12, 0), 0.38)
        lathe("cesta", [(0, 0), (0.75, 0), (0.95, 0.75), (0.82, 0.75), (0, 0.3)], flat("e8b060"), (-1.5, -2.0, 0.35))
        for x, c in ((-1.8, "ff8ab0"), (-1.2, "8ad0f0"), (-1.5, WHITE)):
            ball("panni", (x, -2.0, 1.1), (0.4, 0.36, 0.28), flat(c))
    return view((0, 0, 3.3), 58)


def card_58():
    """Blanezilla della Pensione Minima: ripesca i desideri degli altri."""
    parco("menta", trees=((-3.7, 7, 1.7, "3a9a7a"), (3.7, 7, 1.7, "2f8a70")), path=True)
    fontana((0.9, -0.6, 0), 1.9, 1.0)
    lathe("zampillo", [(0, 0), (0.45, 0), (0.3, 0.3), (0.14, 0.5), (0.14, 1.6), (0.9, 1.9), (0.8, 2.05), (0, 1.9)], flat("fff1d2"), (1.3, 0.3, 0.7))
    drops(((0.7, 0, 2.2), (1.9, 0, 2.2), (1.0, -0.2, 1.7), (1.7, -0.2, 1.6)), 1.4)
    yield
    with posed((-1.35, 0.1, 0.0), (0, 10, 0)):
        g = god("perla", "e2703a", "lungo", right=(1.45, -1.5, 3.2, "presa"), left=(-1.2, -1.2, 1.7, "presa"), mouth="riso", beard="lunga", length=1.3, look=(0.9, -1, -0.5), open_=0.5, brow=0.0)
        fazzoletto(g.top(0, -0.18), 0.95, "ffd23a")
    tube("canna", [(0.2, -1.75, 2.5, 0.07), (0.9, -1.9, 4.0, 0.05), (1.4, -1.9, 4.5, 0.035)], flat(WOOD), per=5)
    tube("lenza", [(1.4, -1.9, 4.5, 0.025), (1.4, -1.9, 2.4, 0.025)], flat(INK), per=2, seg=6)
    tube("calamita", [(1.05, -1.95, 1.6, 0.13), (1.08, -1.95, 2.15, 0.14), (1.4, -1.95, 2.4, 0.14), (1.72, -1.95, 2.15, 0.14), (1.75, -1.95, 1.6, 0.13)], flat(RED, coat=0.5))
    for x in (1.05, 1.75):
        ball("polo", (x, -1.95, 1.55), 0.16, flat(STEEL, coat=0.7))
        lathe("moneta", [(0, 0), (0.24, 0), (0.24, 0.07), (0, 0.07)], gold(), (x - 0.05, -2.05, 1.3), (70, 20, 0), seg=20)
    lathe("moneta", [(0, 0), (0.24, 0), (0.24, 0.07), (0, 0.07)], gold(), (1.4, -2.05, 1.45), (80, -10, 0), seg=20)
    return view((0, 0, 2.7), 58)


def card_59():
    """Bronbildo il Dimenticato: l'autobus passa tra poco. L'orario è dell'Impero."""
    rovine("alba", grass="8ab86a", cols=((-3.6, 6, 5.5, True), (3.5, 7, 6.5, False)), stars=0, stone="fff1e0")
    box("pensilina", (4.4, 2.0, 0.2), flat("3f8a9a", coat=0.4), (0, 0.6, 5.3), (0, 2, 0), bevel=0.05)
    for x in (-2.0, 2.0):
        tube("palo", [(x, 1.3, 0, 0.1), (x, 1.3, 5.3, 0.1)], flat("5a5478"), per=2)
    lathe("fermata", [(0, 0), (0.6, 0), (0.6, 0.1), (0, 0.1)], flat(RED), (2.45, -0.6, 4.3), (90, 0, 0))
    lathe("fermata", [(0, 0), (0.42, 0), (0.42, 0.14), (0, 0.14)], flat(WHITE), (2.45, -0.6, 4.3), (90, 0, 0))
    tube("palo", [(2.45, -0.55, 0, 0.07), (2.45, -0.55, 4.0, 0.07)], flat("5a5478"), per=2)
    yield
    panchina((-0.3, 0.6, 0), 3.0, "c8704a")
    with seduto("normale", x=-0.3, y=-0.1):
        g = god("ulivo", "4a68cc", "normale", "seduto", (1.1, -1.5, 1.5, "presa"), (-1.1, -1.4, 1.5, "presa"), "muso", beard="foglie", mane="6aae5a", length=1.3, open_=0.3, brow=0.5)
        coppola(g.top(0, -0.22), 0.95, color="a8703c")
    suitcase((1.75, -1.4, 0), size=0.85)
    cobweb((-1.75, -1.6, 1.75), 0.8)
    for x, z in ((-1.95, 1.0), (-2.05, 2.0), (-1.95, 3.0), (-2.0, 4.0), (-1.4, 5.1), (0.4, 5.1), (-0.5, 5.05)):
        for q in (-0.16, 0.16):
            ball("edera", (x + q, 0.95 if z < 5 else -0.45, z + q), (0.24, 0.1, 0.19), flat(("4fae5c", "3a8a4a")[q > 0]), (0, x * 90, 0))
    return view((0, 0, 2.9), 56)


def card_60():
    """Plopone Ex Fulminatore: il fulmine gratta proprio dove non arrivi."""
    terme("c8705a", "d8866a", water="7fe0e8")
    yield
    with posed((0, -0.4, 0.05), (0, -5, 0)):
        g = god("avorio", "ffffff", "pera", None, right=(1.6, 0.4, 3.35, "presa"), left=(-1.75, -1.5, 1.6, "aperta"), mouth="risata", beard="corta", toga=None, open_=0.2, brow=0.6, pattern=lambda p, n: "pelle" if p.z > 0.9 else None)
        fazzoletto(g.top(0, -0.18), 1.0, "8ad0f0")
    fulmine((1.55, 0.75, 3.2), (0, 40, 0), 1.25)
    strokes((0.95, -0.2, 2.6), (20, -10), 0.55, 0.95, "fff04a")
    with posed((-2.0, -2.0, 0.85), (0, 0, 30), 0.8):
        papera()
    steam((2.0, -1.5, 1.2), 1.2, 2)
    steam((-2.6, 0.5, 1.3), 1.2, 2)
    return view((0, 0, 3.0), 62)


def card_61():
    """Grufonocchio dell'Olimpo in Affitto: il vicino di sopra è di nuovo il dio del tuono."""
    monolocale("e2704a", "ec7e58", window=None, damp=False, floor="6a4a6a", bulb_=False)
    box("soffitto", (12, 9, 0.4), flat("fff1d2"), (0, 1.5, 7.0), bevel=0.05).visible_shadow = False
    for a, b in (((0.9, 6.7), (1.5, 6.5)), ((0.9, 6.7), (0.4, 6.4)), ((0.9, 6.7), (1.1, 6.2))):
        tube("crepa", [(a[0], -2.9, a[1], 0.05), (b[0], -2.85, b[1], 0.02)], flat(INK), per=2, seg=6)
    fulmine((-1.7, 0.5, 6.0), (0, 8, 0), 0.75)
    fulmine((2.3, 0.8, 6.1), (0, -12, 0), 0.6)
    yield
    with posed((-0.2, 0, 0)):
        g = god("lilla", "3f9a8a", "normale", right=(1.35, -1.2, 3.9, "presa"), left=(-1.55, -1.4, 2.2, "presa"), mouth="urlo", beard=None, hair="bigodini", mane="8ad0f0", lash=True, brow=-0.7, look=(0.3, -1, 0.9), toga=0, robe2="f0b83a", open_=0.75)
    broom((1.2, -1.45, 6.7), (180, 0, 0), 1.1)
    strokes((1.2, -1.5, 6.5), (200, 225, -20, -45), 0.75, 1.15)
    slipper_pair((1.5, -2.4, 0), "ff8ab0", 0.9)
    gatto((-2.1, -1.7, 0), 0.85, "f0e0c0")
    return view((0, 0, 3.4), 60)


def card_62():
    """Cicladorso dalle Mille Preghiere: centralino divino, tutte le linee occupate."""
    ufficio("3f58b8", "d8b8e0", win=(-2.7, 2.7), lit=0)
    yield
    monsters.COLORS["nembo"] = ("d8e8ff", "8a9ae0")
    parts = [((0, 0, 2.6), (1.5, 1.1, 1.35)), ((-1.2, 0.1, 2.0), (0.9, 0.8, 0.8)), ((1.2, 0.1, 2.0), (0.9, 0.8, 0.8)), ((-0.7, 0.1, 3.6), (0.8, 0.7, 0.7)), ((0.6, 0.1, 3.75), (0.95, 0.8, 0.8)), ((0, 0, 1.4), (1.3, 0.9, 0.7))]
    g = nume(parts, [], "nembo", 0, 2.7, 1.15, (2.05, -1.2, 3.4, "presa"), (-2.05, -1.2, 3.3, "presa"), (1.3, 2.2), "urlo", brow=0.9, open_=0.9, beard="nuvola", length=0.6, look=(0.3, -1, 0.1))
    for x, z, a, c in ((1.95, 3.5, 10, RED), (-1.95, 3.4, 170, "ffd23a")):
        from_olt_handset((x, -1.55, z), (0, a, 0), 0.95, c)
        tube("filo", [(x, -1.6, z - 0.5, 0.04), (x * 0.9, -2.2, 1.9, 0.04), (x * 0.7, -2.3, 1.45, 0.04)], flat(c), seg=6)
    box("banco", (5.4, 1.3, 0.2), gold(0.5), (0, -2.0, 0.95), bevel=0.05)
    box("banco", (5.0, 1.0, 0.95), flat("7a3a8a"), (0, -1.9, 0.45), bevel=0.05)
    for x, c in ((-1.8, "ffd23a"), (-0.6, "4fd08a"), (0.6, "ff8ab0"), (1.8, RED)):
        phone((x, -2.1, 1.05), size=0.75, color=c, down=abs(x) < 1)
        strokes((x, -2.2, 1.85), (60, 90, 120), 0.25, 0.55, "fff04a") if abs(x) < 1 else None
    return view((0, 0, 2.6), 60)


def card_63():
    """Sgranerello dalle Mille Preghiere: la cassetta è piena. Anche il vialetto."""
    prato_("alba", "e88a7a", "a8d06a")
    yield
    with posed((-1.0, 0.1, 0)):
        g = god("menta", "e2563a", "lungo", right=(1.55, -1.5, 3.2, "aperta"), left=(-1.5, -1.2, 3.7, "aperta"), mouth="oh", beard=None, hair="lunga", mane="fff1d2", lash=True, brow=0.9, open_=0.85, look=(0.8, -1, 0.0), beads=GOLD)
    tube("palo", [(1.2, -1.4, 0, 0.14), (1.2, -1.4, 2.0, 0.14)], flat(WOOD), per=2)
    box("cassetta", (1.7, 1.2, 0.85), flat("3f7be0", coat=0.5), (1.2, -1.4, 2.35), bevel=0.08)
    lathe("coperchio", [(0, -0.6), (0.85, -0.6), (0.85, 0.6), (0, 0.6)], flat("3f7be0", coat=0.5), (1.2, -1.4, 2.75), (90, 0, 0))
    box("sportello", (1.4, 0.12, 0.9), flat("2a56a8"), (1.2, -2.25, 1.75), (-70, 0, 0), bevel=0.05)
    lathe("bocca", [(0, 0), (0.7, 0), (0.7, 0.06), (0, 0.06)], flat("2a2a5a"), (1.2, -1.99, 2.7), (90, 0, 0))
    box("bandierina", (0.5, 0.08, 0.35), flat(RED), (2.2, -1.5, 3.7), bevel=0.02)
    tube("asta", [(2.05, -1.5, 2.6, 0.05), (2.05, -1.5, 3.9, 0.05)], gold(), per=2, seg=8)
    rng = random.Random(8)
    for i in range(22):
        t = i / 21
        envelope((1.2 + rng.uniform(-0.6, 0.6) * (0.8 + t), -2.15 - rng.uniform(0, 0.6) * (0.5 + t), 2.75 - 2.7 * t), (rng.uniform(-60, -10), rng.uniform(-50, 50), 0), 0.6, (WHITE, "fff0b8", "ffd9e4", "d8f0ff")[i % 4], (PINK, "ffb02e", TEAL, PURPLE)[i % 4])
    lettere(((0.6, -1.0, 5.2, 0.6), (2.1, -1.0, 5.0, 0.6)), 6)
    return view((0.1, 0, 2.8), 58)


def card_64():
    """Truzzitto dalle Mille Preghiere: timbra «visto» senza guardare."""
    ufficio("d8486a", "f0d8b8", lit=1)
    yield
    with posed((0, 0.2, 0)):
        g = god("oro", "3f7be0", "armadio", None, right=(1.55, -1.7, 3.6, "presa"), left=(-1.7, -1.8, 2.0, "aperta"), mouth="riso", beard="lunga", length=0.9, open_=0.12, brow=0.2)
        elm = g.top(0, -0.1)
        lathe("visiera", [(0.85, -0.2), (1.35, -0.35), (1.35, -0.28), (0.9, -0.05)], flat("3fae6a", coat=0.6), elm, (-8, 0, 0))
    tube("manico", [(1.5, -2.05, 3.0, 0.17), (1.5, -2.05, 3.8, 0.24)], flat(WOOD, coat=0.5))
    lathe("timbro", [(0, 0), (0.55, 0), (0.55, 0.3), (0.2, 0.45), (0, 0.45)], flat("7a3a8a", coat=0.5), (1.5, -2.05, 2.6))
    lathe("gomma", [(0, 0), (0.5, 0), (0.5, 0.1), (0, 0.1)], flat(RED), (1.5, -2.05, 2.5))
    strokes((1.5, -2.2, 2.3), (215, 250, 290, 325), 0.2, 0.55)
    box("scrivania", (5.4, 1.4, 0.2), flat("a85a3c", coat=0.4), (0, -1.9, 1.6), bevel=0.05)
    box("scrivania", (5.0, 1.0, 1.5), flat("8a4430"), (0, -1.8, 0.75), bevel=0.05)
    for i in range(6):
        envelope((-1.75 + 0.06 * (-1) ** i, -2.15, 1.75 + i * 0.13), (-84, 0, 10 * (-1) ** i), 1.05, ("ffd9e4", WHITE, "d8f0ff")[i % 3])
    for x, a in ((0.35, -8), (1.6, 6)):
        t = envelope((x, -2.2, 1.78), (-62, 0, a), 0.95)
        heart((0.28, -0.07, 0.1), 0.35).parent = t
    piccione((-2.0, -2.2, 2.45), 1, 0.7)
    return view((0, 0, 2.9), 60)


def card_65():
    """Spezzibrax lo Smemorato: il bagno, l'ombrello, la toga. Manca qualcosa."""
    terme("8a5ab8", "9a6cc8", water="8af0e0")
    yield
    with posed((0, -0.6, -0.3)):
        g = god("pesca", "ffd23a", "normale", None, right=(1.4, -1.4, 3.0, "presa"), left=(-1.5, -1.5, 2.7, "aperta"), mouth="boh", beard="riccia", length=0.9, brow=0.8, open_=0.75, toga=0, robe2="f0a82e", look=(-0.5, -1, 0.4))
        coppola(g.top(0, -0.22), 0.95, color="c8485a")
    umbrella((0.75, -0.8, 5.0), (0, -6, 0), "3f7be0", 1.25)
    tube("asta", [(1.35, -2.1, 2.6, 0.06), (0.95, -1.1, 4.0, 0.06)], flat("8c4a2b"), per=2)
    suitcase((-2.0, -2.0, 0.65), (0, 12, 0), 0.75)
    with posed((2.0, -2.1, 0.8), (0, 0, 150), 0.7):
        papera()
    bubbles_(((-0.9, -2.4, 1.0, 0.24), (0.6, -2.5, 0.95, 0.3), (1.1, -2.3, 1.05, 0.2), (-0.3, -2.6, 0.9, 0.2)))
    return view((0, 0, 3.0), 60)


def card_66():
    """Sgradorso Ex Fulminatore: finalmente una lampada da lettura come si deve."""
    monolocale("3f4a9a", "4a56a8", window=(-2.2, 5.6), view_="1c2260", floor="6a4060", damp=False, bulb_=False)
    yield
    poltrona((0.3, 0.3, 0), "3f9a7a", 1.1)
    with seduto("normale", 0.98, x=0.3, y=-0.3):
        g = god("corallo", "f0d8a0", "normale", "seduto", (1.1, -1.8, 1.9, "presa"), (-1.1, -1.8, 1.9, "presa"), "riso", beard="lunga", length=0.6, open_=0.4, specs=True, look=(0, -1, -0.8))
        berretto(g, "8a56d0", 1, 0.85)
    for q in (-1, 1):
        box("copertina", (0.95, 0.1, 1.2), flat("c8385a"), (0.3 + q * 0.46, -2.3, 2.2), (-20, 0, q * 16), bevel=0.03)
        box("pagine", (0.86, 0.12, 1.08), flat("fff6e0"), (0.3 + q * 0.45, -2.2, 2.24), (-20, 0, q * 16), bevel=0.02)
    # la lampada-fulmine
    lathe("base", [(0, 0), (0.6, 0), (0.6, 0.14), (0.12, 0.24), (0, 0.24)], gold(), (-2.0, -0.6, 0))
    fulmine((-2.0, -0.6, 1.7), (0, 0, 0), 1.45, "ffe04a", glow=1)
    lathe("paralume", [(1.0, 0), (0.55, 0.85), (0, 0.85), (0, 0.7), (0.9, 0.05)], flat("ff8a5a"), (-1.85, -0.6, 3.1))
    strokes((-1.9, -0.8, 3.0), (200, 235, -20, -55), 1.05, 1.5, "fff04a")
    gatto((1.9, -2.2, 0), 0.9, "4a4468", sleep=True)
    return view((0, 0, 2.7), 60)


def card_67():
    """Gnolazilla della Bocciofila: prima le lancia, poi le tiene tutte in equilibrio."""
    bocciodromo("rosa", sand="f0c0a0", wood="4a68c8")
    yield
    with posed((0, 0, 0), (0, 5, 0)):
        g = god("terra", "8ad0f0", "basso", right=(1.8, -1.2, 2.4, "aperta"), left=(-1.8, -1.2, 2.4, "aperta"), mouth="fischio", beard="riccia", mane="ffe8c8", length=0.8, look=(0, -1, 0.9), open_=0.9, brow=0.5)
    x, z = 0.27, 3.55
    for i, (r, c, dx) in enumerate(((0.52, RED, 0.0), (0.47, BLUE, 0.12), (0.42, GREEN, -0.05), (0.37, "ffd23a", 0.12), (0.3, PURPLE, 0.0))):
        z += r * 0.95
        boccia((x + dx, -0.2, z), r, c)
        z += r * 0.95
    ball("pallino", (x, -0.2, z + 0.16), 0.17, flat(WHITE, coat=0.6))
    for q, c in ((-1, ORANGE), (1, TEAL)):
        boccia((q * 1.8 + 0.2, -1.4, 2.72 + (0.0 if q < 0 else -0.1)), 0.36, c)
    piccione((-2.0, -2.2, 0), 1, 1.0)
    return view((0, 0, 3.6), 56)


def card_68():
    """Mornebrax della Panchina: si è seduto. La gallina non se l'aspettava."""
    parco("menta", trees=((-3.6, 6.5, 1.7, "2f8a78"), (3.6, 6.5, 1.7, "3aa088")), grass="8ad06a")
    yield
    box("asse", (5.4, 0.9, 0.18), flat("e2563a", coat=0.3), (0, -0.4, 1.1), (0, -16, 0), bevel=0.05)
    lathe("rocchio", [(0, 0), (0.55, 0), (0.55, 1.0), (0, 1.0)], flat("fff1e0"), (0.2, -0.3, 0), seg=20)
    with seduto("tondo", 0.45, x=-1.15, y=-0.5):
        g = god("celeste", "f0b83a", "tondo", "steso", (1.55, -1.2, 2.3, "aperta"), (-1.4, -1.2, 1.3, "aperta"), "oh", beard="corta", brow=0.8, open_=0.9, look=(0.8, -1, 0.7))
        alloro(g.top(0, -0.2))
    with posed((1.75, -0.6, 4.6), (0, -18, 0), 1.15):
        gallina((0, 0, 0), -1)
        for q in (-1, 1):
            tube("ala", [(q * 0.2, -0.3, 0.8, 0.2), (q * 0.75, -0.4, 1.3, 0.24), (q * 1.1, -0.4, 1.2, 0.05)], flat("e8d4c0"), squash=0.5)
    for x, z in ((1.2, 3.5), (1.8, 3.2), (2.35, 3.6)):
        tube("scia", [(x, -0.6, z, 0.05), (x, -0.6, z - 0.75, 0.05)], flat(WHITE, glow=1), per=2, seg=6)
    for x, z in ((0.8, 5.3), (2.6, 5.9), (1.1, 6.2)):
        ball("piuma", (x, -0.8, z), (0.09, 0.05, 0.24), flat(WHITE), (0, x * 40, 0))
    return view((0, 0, 3.0), 56)


def card_69():
    """Blaforello dalle Mille Preghiere: la posta aerea la fa lui."""
    cielo("blu", clouds=((-3.8, 12.0, 1.3), (3.8, 9.0, 1.4)))
    nubi(7)
    yield
    g = god("rosa", "f0c83a", "secco", "corsa", right=(1.9, -1.3, 3.9, "presa"), left=(-1.5, -1.3, 1.9, "aperta"), mouth="risata", beard="punta", length=1.3, look=(0.6, -1, 0.4))
    # il berretto da postino con le alette
    p = g.top(0, -0.22)
    coppola(p, 0.95, color=BLUE)
    for q in (-1, 1):
        for a, l in ((60, 0.9), (35, 0.75), (10, 0.55)):
            d = V((q * math.cos(math.radians(a)), 0, math.sin(math.radians(a))))
            tube("aletta", [(p.x + q * 0.85, 0, p.z, 0.12), (p.x + q * 0.85 + d.x * l * 0.6, 0, p.z + d.z * l * 0.6, 0.17), (p.x + q * 0.85 + d.x * l * 1.2, 0, p.z + d.z * l * 1.2, 0.02)], gold(), per=4, seg=10, squash=0.5)
    plane((2.2, -1.6, 4.25), (0, -28, 0), 0.75)
    for x, z, s, a in ((-1.9, 5.6, 0.6, 200), (0.6, 6.4, 0.5, -20), (-2.2, 3.5, 0.5, 160)):
        plane((x, -0.8, z), (0, a, 0), s)
        heart((x, -0.95, z + 0.45), 0.35)
    box("borsa", (1.3, 0.5, 0.95), flat("c86a3a", coat=0.3), (0.55, -1.05, 1.35), (0, -8, 0), bevel=0.1)
    tube("tracolla", [(0.1, -0.95, 1.7, 0.06), (-0.5, -0.75, 2.4, 0.06)], flat("8a4a2b"), per=2, seg=8)
    for x in (0.3, 0.75):
        envelope((x, -1.1, 1.95), (0, x * 20 - 10, 0), 0.6)
    return view((0, 0, 3.2), 58)


def card_70():
    """Gnolauro Ex Fulminatore: il fulmine c'è ancora. È la grinta che manca."""
    olimpo("tempesta", cols=((-3.4, 5.5), (3.4, 5.5)))
    yield
    g = god("notte", "e2563a", "normale", "largo", right=(1.8, -1.2, 3.9, "presa"), left=(-1.6, -1.2, 1.6, "presa"), mouth="muso", beard="lunga", brow=0.9, look=(0.8, -1, 0.2), mane="e6ecfa", open_=0.55)
    raggi(g, 9, 0.9, "c8d4f0")
    # il fulmine moscio
    m = flat(GOLD, coat=0.7)
    pts = [(1.85, 4.2), (2.05, 4.75), (1.5, 5.0), (1.75, 5.35)]
    ribbon([(1.75, -1.55, 3.6), (1.95, -1.55, 4.4), (1.55, -1.55, 4.75), (1.95, -1.6, 5.15), (2.45, -1.65, 4.8), (2.45, -1.7, 4.0), (2.3, -1.7, 3.5)], 0.19, GOLD, "fulmine")
    tube("punta", [(2.3, -1.7, 3.55, 0.22), (2.22, -1.7, 3.05, 0.02)], m, per=2, seg=8)
    drops(((2.25, -1.8, 2.55), (2.2, -1.8, 1.9)), 1.2)
    piccione((-1.9, -2.2, 0.1), 1, 1.0)
    return view((0.1, 0, 3.1), 60)


def card_71():
    """Cicbinocchio della Bocciofila: la gallina tira meglio di lui, e lui lo sa."""
    bocciodromo("oro", sand="f0c890", wood="c8485a")
    yield
    with posed((-0.95, 0.4, 0)):
        g = god("mare", "ff7aa8", "pera", right=(0.45, -1.5, 1.95, "presa"), left=(-0.45, -1.6, 1.75, "presa"), mouth="muso", beard="alghe", mane="b8f4e4", length=1.0, brow=-0.6, look=(0.9, -1, -0.5), open_=0.45)
        coppola(g.top(0, -0.22), 0.95, color="ffd23a")
    with posed((1.2, -1.7, 0), (0, -10, 0), 1.25):
        gallina((0, 0, 0), 1)
        fazzoletto((0.54, 0, 1.68), 0.28, BLUE)
    boccia((2.35, -1.9, 0.42), 0.4, RED)
    for z in (0.3, 0.55, 0.8):
        tube("scia", [(0.2 + z * 0.3, -2.6, z, 0.04), (-0.5 + z * 0.3, -2.6, z, 0.04)], flat(WHITE, glow=1), per=2, seg=6)
    coppa((-2.2, -2.0, 0), 0.65)
    return view((0, 0, 2.7), 58)


def card_72():
    """Grugazilla della Bocciofila: «chi ha messo lì quella colonna?»."""
    olimpo("alba", temple=False, cols=((-3.4, 5.5),))
    with posed((1.75, 0.6, 0)):
        colonna((0, 0, 0), 2.5, 0.62, "fff1e0", cap=False)
        with posed((0.25, 0, 3.4), (0, 24, 0)):
            lathe("rocchio", [(0, 0), (0.58, 0), (0.56, 1.6), (0, 1.6)], flat("fff1e0"), seg=20)
            box("abaco", (1.7, 1.4, 0.3), flat("fff1e0"), (0, 0, 1.8), bevel=0.04)
            for q in (-1, 1):
                lathe("voluta", [(0, -0.5), (0.26, -0.5), (0.26, 0.5), (0, 0.5)], gold(0.5), (q * 0.6, 0, 1.55), (90, 0, 0), seg=20)
    boccia((1.95, -0.4, 2.95), 0.5, RED)
    strokes((1.95, -0.7, 2.95), (150, 200, 250, 20, -30, 60), 0.75, 1.2, "fff04a")
    for x, z, r in ((1.0, 3.7, 0.18), (2.7, 2.2, 0.2), (1.1, 2.1, 0.14), (2.6, 3.9, 0.15)):
        box("scheggia", (r * 2, r * 2, r * 1.6), flat("fff1e0"), (x, -0.5, z), (30, 40, 20), bevel=0.02)
    yield
    with posed((-1.05, -0.5, 0)):
        g = god("ulivo", "e2483a", "normale", right=(0.75, -1.5, 3.15, "aperta"), left=(-1.55, -1.2, 1.7, "aperta"), mouth="oh", beard=None, hair="ricci", mane="fff1d2", lash=True, brow=1.0, open_=0.95, look=(0.9, -1, 0.1), specs=False)
        aureola(g, (16, -12, 0))
    return view((0.1, 0, 3.0), 56)


def card_73():
    """Trutorello dell'Olimpo in Affitto: bagno in comune, ottavo in fila."""
    monolocale("4ab0a8", "58bcb4", window=None, damp=False, floor="e8c8a8", bulb_=True)
    box("telaio", (2.5, 0.2, 5.4), flat("fff1d2"), (1.9, 4.95, 2.7), bevel=0.05)
    box("porta", (2.1, 0.24, 5.1), flat("e2563a"), (1.9, 4.9, 2.55), bevel=0.05)
    heart((1.9, 4.7, 4.0), 1.0, "fff1d2")
    ball("pomolo", (1.2, 4.7, 2.5), 0.15, gold())
    yield
    with posed((-0.45, -0.3, 0), (0, -3, 0)):
        g = god("lilla", "ffffff", "tondo", ((-0.35, -0.2, 0.14), (0.35, -0.35, 0.14)), right=(1.75, -1.2, 1.9, "presa"), left=(-1.6, -1.3, 2.9, "presa"), mouth="muso", beard="riccia", mane="f0b8d8", length=0.8, brow=1.0, open_=0.75, look=(0.8, -1, 0.1), toga=None, pattern=lambda p, n: "ff8ab0" if 0.35 < p.z < 1.35 and math.sin(p.z * 14) > 0 else WHITE if 0.35 < p.z < 1.35 else "pelle")
        # la cuffia da doccia
        p = g.top(0, 0)
        lathe("cuffia", [(0, 0.35), (0.6, 0.28), (1.0, -0.15), (1.08, -0.45), (0.98, -0.42), (0, 0.1)], flat("ffd23a", coat=0.5), p)
        for i in range(14):
            a = i * math.tau / 14
            ball("volant", (p.x + math.cos(a) * 1.05, p.y + math.sin(a) * 1.02, p.z - 0.42), 0.16, flat("fff1a0"))
        broom((-1.6, -1.55, 1.5), (0, 0, 0), 0.7)
    with posed((1.35, -1.75, 1.75), (0, 0, 0), 0.8):
        papera()
    for x, h, c in ((2.35, 1.4, "celeste"), (2.75, 1.2, "ulivo")):
        pass
    for i, x in enumerate((1.5, 2.2)):
        piccione((x, -1.2 - i * 0.9, 0), 1, 0.85, ("9aa6c4", "d8a88a")[i], hat=lambda p: lathe("cuffia", [(0, 0.12), (0.2, 0.08), (0.27, -0.06), (0, 0)], flat(PINK), (p[0], p[1], p[2])))
    return view((0, 0, 2.8), 58)


def card_74():
    """Zumganocchio dell'Olimpo in Affitto: tempio con vista, cartone di prima scelta."""
    parco("notte", trees=((-3.7, 7, 1.7, "2f5a8a"), (3.7, 7, 1.7, "2f6a90")), grass="3f8a7a", hedge="24507a", path=True, lamp_=(-2.7, 3.6))
    ball("luna", (3.0, 22, 12.6), 1.1, flat("fff2c0", glow=1))
    yield
    cart = flat("d8a468")
    box("cella", (3.6, 1.6, 0.18), flat("c08a50"), (0, 0.5, 0.1), bevel=0.02)
    box("fondo", (3.5, 0.12, 3.4), flat("a87240"), (0, 1.2, 1.7), bevel=0.02)
    for x in (-1.55, 1.55):
        lathe("tubo", [(0, 0), (0.28, 0), (0.28, 3.5), (0, 3.5)], cart, (x, -0.5, 0.1), seg=20)
        for z in (0.6, 1.8, 3.0):
            lathe("nastro", [(0.27, 0), (0.3, 0), (0.3, 0.16), (0.27, 0.16)], flat("f0d8a0"), (x, -0.5, z), seg=20)
    box("trave", (4.2, 1.9, 0.35), cart, (0, 0.3, 3.8), (0, 1.5, 0), bevel=0.03)
    for q in (-1, 1):
        box("falda", (2.4, 1.9, 0.14), cart, (q * 1.0, 0.3, 4.55), (0, q * 28, 0), bevel=0.02)
    fulmine((0, -0.72, 4.35), (0, 14, 0), 0.32)
    with seduto("normale", 0.32, y=-0.35):
        g = god("oro", "8a56d0", "normale", "steso", (1.0, -1.4, 1.8, "presa"), (-1.0, -1.3, 1.1, "aperta"), "risata", beard="lunga", length=0.9, open_=0.4, look=(0.2, -1, 0.0))
    mug((0.95, -2.0, 1.55), size=0.6, color=RED)
    steam((0.95, -2.0, 2.2), 0.6, 1)
    gatto((-2.2, -1.9, 0), 0.8, "ff9a4a")
    return view((0, 0, 2.7), 58)


def card_75():
    """Rizzignac Ex Fulminatore: mercatino dell'usato, tre fulmini al prezzo di due."""
    parco("tramonto", trees=((-3.7, 7, 1.6, "c86a4a"), (3.7, 7, 1.6, "d8844a")), grass="a8b85a", hedge="7a7a3a")
    for q in (-1, 1):
        tube("palo", [(q * 2.55, 0.8, 0, 0.09), (q * 2.55, 0.8, 5.6, 0.09)], flat(WOOD), per=2)
    for i in range(9):
        box("tenda", (0.62, 1.9, 0.1), flat((RED, WHITE)[i % 2]), (-2.48 + i * 0.62, 0.1, 5.75), (22, 0, 0), bevel=0.02)
        ball("festone", (-2.48 + i * 0.62, -0.8, 5.38), (0.31, 0.08, 0.3), flat((RED, WHITE)[i % 2]))
    yield
    with posed((0, 0.2, 0)):
        g = god("pesca", "3fa86a", "tondo", None, right=(1.75, -1.3, 3.7, "presa"), left=(-1.6, -1.5, 2.3, "aperta"), mouth="risata", beard="corta", brow=0.3, open_=0.5)
        strawhat(g.top(0, -0.2), 0.9, band=GREEN)
        fulmine((1.8, -1.55, 4.2), (0, 14, 0), 0.75)
    box("banco", (5.0, 1.4, 0.18), flat("e8b060"), (0, -1.6, 1.5), bevel=0.04)
    box("banco", (4.8, 1.2, 1.45), flat("3f58b8"), (0, -1.55, 0.72), bevel=0.04)
    for x, c in ((-1.8, "d8743c"), (0.0, "7ac04a"), (1.8, "4ac0d8")):
        lathe("cesto", [(0, 0), (0.55, 0), (0.7, 0.55), (0.6, 0.55), (0, 0.2)], flat("c98a4a"), (x, -1.9, 1.6))
        for i in range(3):
            fulmine((x - 0.28 + i * 0.28, -1.95 + 0.05 * i, 2.2), (0, (i - 1) * 18, 0), 0.42, (GOLD, "8ad0ff", "ff9a6a")[(i + (x > 0)) % 3])
        t = empty((x, -2.35, 0.95), (0, 5 * x, 0), 0.62)
        box("prezzo", (1.4, 0.05, 0.75), flat("ffe04a"), parent=t, bevel=0.02)
        digits((0, -0.06, 0), {-1.8: "3-2", 0.0: "50", 1.8: "9"}[x], 0.55, RED, 0, t)
    return view((0, 0, 3.0), 58)


def card_76():
    """Brontoldo dalle Mille Preghiere: oggi il tempo dice preghiere sparse, forti in serata."""
    olimpo("tempesta", cols=(), temple=True)
    yield
    with posed((0, 0, 0), (0, -5, 0)):
        g = god("menta", "ffb02e", "pera", "corsa", right=(1.35, -1.2, 3.2, "presa"), left=(-1.8, -1.2, 2.4, "aperta"), mouth="urlo", beard="punta", length=1.4, brow=0.9, open_=0.9, look=(-0.4, -1, 0.7))
        umbrella((0.95, -0.9, 5.0), (0, 10, 0), RED, 1.35)
        tube("asta", [(1.35, -1.5, 2.8, 0.06), (1.15, -1.0, 4.0, 0.06)], flat("8c4a2b"), per=2)
    rng = random.Random(12)
    for i, (x, z) in enumerate(((-2.1, 6.2), (-1.1, 6.9), (0.6, 6.9), (2.3, 6.4), (-2.3, 4.3), (2.4, 4.4), (-1.6, 1.2), (2.2, 2.4), (-2.3, 2.6), (1.5, 0.9))):
        envelope((x, -1.6, z), (rng.uniform(-20, 20), rng.uniform(-50, 50), 0), 0.68, (WHITE, "fff0b8", "ffd9e4", "d8f0ff")[i % 4], (PINK, "ffb02e", TEAL, PURPLE)[i % 4])
        tube("scia", [(x + 0.1, -1.5, z + 0.5, 0.035), (x + 0.2, -1.5, z + 1.0, 0.035)], flat(WHITE, glow=1), per=2, seg=6)
    return view((0, 0, 3.3), 56)


def card_77():
    """Gnoldo del Cantiere: «fermi tutti, vi faccio vedere io come si alza una colonna»."""
    cantiere("menta", dirt="d8946a", crane=False)
    yield
    g = god("brace", "3f7be0", "armadio", "largo", right=(1.65, -1.2, 5.0, "aperta"), left=(-1.65, -1.2, 5.0, "aperta"), mouth="urlo", beard="treccia", length=0.9, brow=-0.8, open_=0.45, toga=-1)
    with posed((-0.1, -0.7, 5.75), (0, 90, 0)):
        lathe("colonna", [(0, -2.7), (0.62, -2.7), (0.62, -2.5), (0.5, -2.4), (0.46, 2.3), (0.62, 2.4), (0.62, 2.65), (0, 2.65)], flat("fff6e6"), seg=20)
        for a in (100, 140, 180, 220):
            q = math.radians(a)
            tube("scanalatura", [(math.cos(q) * 0.5, math.sin(q) * 0.5, -2.3, 0.05), (math.cos(q) * 0.47, math.sin(q) * 0.47, 2.2, 0.05)], flat("d8ccc0"), per=2, seg=6)
    drops(((1.35, -1.6, 4.3), (-1.35, -1.6, 4.2), (1.7, -1.6, 3.4)), 1.6)
    for x, f, c in ((-2.05, 1, "9aa6c4"), (2.05, -1, "d8a88a")):
        piccione((x, -2.3, 0), f, 1.0, c, hat=lambda p: elmetto((p[0], p[1], p[2] - 0.02), 0.3))
    return view((0, 0, 3.4), 56)


def card_78():
    """Spenezilla della Bocciofila: primo, secondo e terzo classificato."""
    bocciodromo("notte", sand="b89ac8", wood="d8a03a")
    for x, h, c in ((-1.75, 0.7, "c8d0e8"), (0, 1.2, GOLD), (1.75, 0.45, "d88a4a")):
        box("podio", (1.7, 1.6, h), flat(c, coat=0.4), (x, 0.2, h / 2), bevel=0.05)
    digits((0, -0.68, 0.62), "1", 0.75, WHITE, 0)
    digits((-1.75, -0.68, 0.37), "2", 0.55, WHITE, 0)
    digits((1.75, -0.68, 0.25), "3", 0.4, WHITE, 0)
    yield
    with posed((0, 0.2, 1.2)):
        g = god("rosa", "3f58d8", "secco", "piedi", right=(1.3, -1.2, 3.6, "presa"), left=(-1.45, -1.2, 3.5, "aperta"), mouth="risata", beard=None, hair="chignon", mane=SILVER, lash=True, open_=0.35, beads=GOLD)
        alloro(g.top(0, -0.45), 0.98)
        coppa((1.35, -1.5, 3.75), 0.62)
        lathe("medaglia", [(0, 0), (0.32, 0), (0.32, 0.08), (0, 0.08)], gold(), g.front(0, 1.55, 0.1), (90, 0, 0), seg=24)
    coppa((-1.75, 0.0, 0.7), 1.0, "d8e0f4")
    coppa((1.75, 0.0, 0.45), 0.85, "e0945a")
    rng = random.Random(3)
    for i in range(34):
        box("coriandolo", (0.16, 0.04, 0.16), flat((RED, "ffd23a", "4fd08a", "4ac0ff", PINK)[i % 5]), (rng.uniform(-2.7, 2.7), rng.uniform(-1.5, 1), rng.uniform(2.6, 7.2)), (rng.uniform(0, 90), rng.uniform(0, 90), 0), bevel=0.005)
    return view((0, 0, 3.3), 56)


def card_79():
    """Tatobrax Ex Fulminatore: freccette. Il bersaglio ha chiesto il trasferimento."""
    bar("3f6ab8", "2a4688", floor="f0c8a0", shelf=False, machine=False)
    lathe("bersaglio", [(0, 0), (1.55, 0), (1.55, 0.2), (0, 0.2)], flat("3a2a4a"), (1.2, 5.6, 5.6), (90, 0, 0))
    for r, c, d in ((1.4, "fff1d2", 0.24), (1.05, RED, 0.28), (0.7, "fff1d2", 0.32), (0.35, "3fa86a", 0.36)):
        lathe("cerchio", [(0, 0), (r, 0), (r, d), (0, d)], flat(c), (1.2, 5.6, 5.6), (90, 0, 0))
    for x, z, a in ((0.4, 6.1, 30), (1.9, 5.0, -20), (1.4, 6.6, 10)):
        fulmine((x, 5.0, z), (0, a, 0), 0.5)
        ball("bruciatura", (x, 5.2, z - 0.4), (0.3, 0.04, 0.24), flat("4a2a3a"))
        puff((x + 0.2, 4.9, z + 0.75), 0.4, "c8c0d8", int(a) % 7)
    yield
    with posed((-0.9, -0.6, 0), (0, -6, 0)):
        g = god("terra", "f0c83a", "pera", right=(1.55, -0.8, 3.4, "presa"), left=(-1.7, -1.4, 2.2, "presa"), mouth="riso", beard="riccia", mane="fff1d2", length=1.0, look=(0.8, -1, 0.4), open_=0.4, brow=-0.3)
        coppola(g.top(0, -0.22), 0.95, color=PURPLE)
        fulmine((1.7, -1.1, 3.75), (0, 60, 0), 0.6)
        for i in range(3):
            fulmine((-1.85 + i * 0.16, -1.75 - 0.05 * i, 2.75), (0, -14 + i * 14, 0), 0.5)
    return view((0, 0, 3.2), 58)


def card_80():
    """Grubiffo della Pensione Minima: la toga è fatta tutta di toppe. D'autore."""
    monolocale("d8a040", "e0ac4c", window=(2.1, 5.6), floor="7a4a4a", damp=False)
    yield
    patch = [rgb(c) for c in ("e2563a", "4a90d9", "f0d8a0", "4fae7a", "8a56d0", "ff9ab8", "ffd23a")]

    def toppe(p, n):
        if p.z > 2.05:
            return None
        a = math.atan2(p.x, -p.y) * 1.7
        i, j = math.floor(a + 0.1 * math.sin(p.z * 3)), math.floor(p.z * 1.75 + 0.15 * math.sin(p.x * 3))
        fa, fz = (a + 0.1 * math.sin(p.z * 3)) - i, p.z * 1.75 + 0.15 * math.sin(p.x * 3) - j
        if min(fa, 1 - fa) < 0.05 or min(fz, 1 - fz) < 0.05:
            return rgb("fff6e0") if math.sin(p.x * 30 + p.z * 30) > 0 else patch[(i * 3 + j * 5) % 7] * 0.6
        return patch[(i * 3 + j * 5) % 7]
    with posed((0, 0.1, 0)):
        g = god("celeste", "f0d8a0", "tondo", right=(1.7, -1.6, 2.9, "presa"), left=(-1.4, -1.9, 1.5, "presa"), mouth="riso", beard="lunga", length=0.75, open_=0.45, look=(0.7, -1, 0.0), pattern=toppe, specs=True)
        fazzoletto(g.top(0, -0.18), 1.0, "ff8a5a")
    tube("ago", [(1.55, -2.0, 3.0, 0.045), (2.1, -2.0, 3.75, 0.02)], flat(STEEL, coat=0.8), per=2, seg=8)
    tube("filo", [(1.55, -2.0, 3.0, 0.04), (1.95, -2.3, 2.2, 0.04), (1.0, -2.2, 1.7, 0.04), (0.5, -1.75, 1.3, 0.04)], flat(RED), seg=6)
    lathe("cestino", [(0, 0), (0.6, 0), (0.75, 0.6), (0.65, 0.6), (0, 0.3)], flat("e8b060"), (-2.0, -2.0, 0))
    for x, c in ((-2.3, RED), (-1.9, BLUE), (-1.7, GREEN)):
        ball("gomitolo", (x, -2.1, 0.7), 0.28, flat(c))
    return view((0, 0, 2.8), 60)


def card_81():
    """Brontonocchio dell'Olimpo in Affitto: la padrona di casa accetta anche briciole."""
    olimpo("rosa", cols=((3.5, 5.5),), temple=False)
    box("parete", (4.2, 0.4, 7.5), flat("5cb8c0"), (-2.2, 2.6, 3.7), bevel=0.05)
    box("telaio", (2.6, 0.5, 5.2), flat("fff1d2"), (-1.4, 2.5, 2.6), bevel=0.06)
    box("dentro", (2.1, 0.54, 4.9), flat("4a3a6a"), (-1.4, 2.48, 2.5), bevel=0.03)
    box("tettoia", (3.4, 1.8, 0.25), gold(0.4), (-1.4, 1.8, 5.7), (14, 0, 0), bevel=0.05)
    yield
    with posed((-1.1, 0.4, 0), (0, 0, 8)):
        g = god("perla", "e2563a", "lungo", right=(1.35, -1.6, 2.2, "aperta"), left=(-1.0, -1.4, 2.0, "presa"), mouth="muso", beard="lunga", length=1.4, brow=1.0, look=(0.8, -1, -0.6), open_=0.75)
        berretto(g, "3f7be0", -1, 0.85)
    pane((0.3, -1.75, 2.25), (0, 10, 0), 0.6)
    with posed((1.45, -1.5, 0), (0, 0, 0), 1.65):
        gallina((0, 0, 0), -1)
        tube("borsetta", [(0.2, -0.55, 0.9, 0.03), (0.05, -0.6, 1.1, 0.03), (-0.1, -0.55, 0.9, 0.03)], gold(), seg=6)
        box("borsetta", (0.42, 0.14, 0.3), flat(PURPLE, coat=0.5), (0.05, -0.62, 0.75), bevel=0.05)
    p = V((0.55, -1.7, 2.45))
    lathe("cappello", [(0, 0), (0.6, 0), (0.6, 0.06), (0.32, 0.1), (0.3, 0.42), (0, 0.44)], flat("8a56d0"), (0.6, -1.5, 2.95), (0, -8, 0))
    ball("fiore", (0.4, -1.85, 3.15), 0.14, flat("ffd23a"))
    affitto((2.2, 1.0, 3.4), (0, 6, 0), 0.8, pole=3.8)
    return view((0, 0, 2.9), 56)


def card_82():
    """Trugaffo lo Smemorato: si è scritto tutto. Addosso, per sicurezza."""
    monolocale("6a9a4a", "78a858", window=None, damp=False, floor="8a5a4a")
    rng = random.Random(11)
    signs, cols = ("sole", "fulmine", "cuore", "casa", "croce"), ("ffe04a", "ff9ab8", "8ae0f0", "b8f08a", "ffb86a")
    for i, (x, z) in enumerate(((-2.4, 6.4), (-1.2, 7.0), (0.6, 7.1), (2.0, 6.6), (2.6, 5.3), (-2.7, 4.9), (2.7, 3.7))):
        sticker((x, 4.9, z), 0.85, cols[i % 5], (0, rng.uniform(-14, 14), 0), signs[i % 5])
    yield
    with posed((0, 0, 0)):
        g = god("pesca", "4a68cc", "tondo", right=(1.8, -1.3, 2.0, "presa"), left=(-1.6, -1.4, 3.3, "aperta"), mouth="boh", beard="corta", brow=0.9, look=(-0.2, -1, 0.9), open_=0.85)
        for i, (x, z) in enumerate(((-0.8, 1.6), (0.75, 1.75), (0.0, 0.75), (-1.0, 0.7), (1.05, 0.8))):
            sticker(g.front(x, z, 0.08), 0.6, cols[(i + 2) % 5], (-6, rng.uniform(-16, 16), x * 24), signs[(i + 1) % 5])
        sticker(g.front(0.05, g.c.z + 0.72 * g.r.z, 0.1), 0.58, "ffe04a", (-34, 6, 0), "casa")
    tube("matita", [(1.75, -1.65, 1.6, 0.09), (1.95, -1.65, 2.75, 0.09)], flat("ffb02e"), per=2)
    tube("matita", [(1.95, -1.65, 2.75, 0.09), (1.99, -1.65, 2.98, 0.01)], flat("ffe0b0"), per=2)
    for x, y, i in ((-2.0, -2.0, 0), (1.9, -2.5, 3), (0.2, -2.8, 1)):
        sticker((x, y, 0.04), 0.6, cols[i], (-80, 0, x * 20), signs[i])
    return view((0, 0, 3.0), 58)


def card_83():
    """Sgralaffo dell'Olimpo in Affitto: il terrazzino c'è. È lungo due palmi."""
    cielo("alba", clouds=((-4.0, 12.5, 1.2), (4.2, 5.0, 1.3), (-4.2, 3.0, 1.2)))
    box("palazzo", (6.4, 0.6, 20), flat("f0c86a"), (0.2, 3.0, 4), bevel=0.05)
    for z in (7.2,):
        for x in (-1.6, 1.9):
            box("finestra", (1.4, 0.3, 1.8), flat("fff1d2"), (x, 2.7, z), bevel=0.04)
            box("vetro", (1.1, 0.34, 1.5), flat("6ab8e8", glow=1), (x, 2.68, z), bevel=0.02)
    box("portafinestra", (2.6, 0.3, 5.2), flat("fff1d2"), (0.2, 2.75, 2.9), bevel=0.05)
    box("dentro", (2.2, 0.34, 4.9), flat("7a4a9a"), (0.2, 2.72, 2.8), bevel=0.03)
    yield
    box("balcone", (3.6, 1.7, 0.35), flat("fff1d2"), (0.2, 0.0, 0.35), bevel=0.05)
    with posed((0.2, 0.2, 0.5), (0, 0, 0), 1.0):
        g = god("corallo", "3fa0c8", "tondo", None, right=(1.75, -1.4, 2.7, "presa"), left=(-1.8, -1.4, 2.1, "presa"), mouth="risata", beard="nuvola", length=0.7, open_=0.35)
        occhiali(g, "3a3450", "3a3450")
        strawhat(g.top(0, -0.2), 0.88, band=TEAL)
    for i in range(8):
        lathe("balaustro", [(0, 0), (0.1, 0), (0.17, 0.4), (0.08, 0.75), (0.13, 0.95), (0, 0.95)], flat("fff1d2"), (-1.4 + i * 0.46, -0.75, 0.5), seg=14)
    box("corrimano", (3.8, 0.35, 0.2), flat("fff1d2"), (0.2, -0.75, 1.5), bevel=0.04)
    lathe("bicchiere", [(0, 0), (0.24, 0), (0.32, 0.7), (0, 0.7)], flat("ffb02e", coat=0.6), (1.95, -1.65, 3.05))
    tube("cannuccia", [(2.0, -1.7, 3.6, 0.04), (2.2, -1.7, 4.1, 0.04)], flat(RED), per=2, seg=6)
    for x, c in ((-1.4, RED), (-0.95, "ffd23a"), (1.6, PINK)):
        ball("geranio", (x, -1.15, 1.75), 0.22, flat(c))
        ball("foglia", (x + 0.15, -1.1, 1.55), (0.25, 0.1, 0.14), flat(GREEN))
    bucato((-2.5, -0.9, 0.0), (2.7, -0.9, 0.0), (("mutande", "8ad0f0"), ("calzino", RED), ("toga", "ffd9e4"), ("calzino", GREEN)), 0.12)
    return view((0, 0, 2.7), 54)


def card_84():
    """Bunegnac della Pensione Minima: concerto per lira e un solo piccione pagante."""
    parco("viola", trees=((-3.7, 7, 1.7, "5a4ab0"), (3.7, 7, 1.7, "4a5ac0")), grass="5aa8a0", hedge="3f3a90", lamp_=(2.6, 4.2))
    yield
    with posed((-0.2, 0, 0)):
        lathe("rocchio", [(0, 0), (0.9, 0), (0.9, 0.8), (0, 0.8)], flat("fff1e0"), (0, 0.2, 0), seg=24)
        with seduto("normale", 0.8, y=-0.1):
            g = god("menta", "e2486a", "normale", "seduto", (1.0, -1.7, 1.75, "aperta"), (-1.2, -1.5, 1.6, "presa"), "urlo", beard="riccia", mane="ffd8a0", length=0.6, open_="dorme", brow=0.8)
            alloro(g.top(0, -0.2))
    lira((0.35, -2.0, 1.4), 1.15, (0, 8, 0))
    notes(((1.5, -1.2, 4.8, 8), (-1.9, -1.2, 5.2, -12), (2.2, -1.2, 3.6, 4)), "ffe04a")
    with posed((1.75, -2.2, 0), (0, 0, 0), 0.9):
        lathe("cappello", [(0, 0.0), (0.45, 0.0), (0.5, 0.45), (0.95, 0.5), (0.95, 0.57), (0.42, 0.55), (0, 0.15)], flat("8a4a2b"))
        for x in (-0.1, 0.15):
            lathe("moneta", [(0, 0), (0.2, 0), (0.2, 0.06), (0, 0.06)], gold(), (x, -0.1, 0.45), (20, x * 60, 0), seg=20)
    piccione((-1.9, -2.3, 0), 1, 1.0)
    lathe("moneta", [(0, 0), (0.2, 0), (0.2, 0.06), (0, 0.06)], gold(), (-1.1, -2.45, 1.05), (80, 0, 0), seg=20)
    return view((0, 0, 2.8), 58)


def card_85():
    """Tafomino della Panchina: briscola col piccione. Il piccione bara."""
    parco("giorno", trees=((-3.6, 6.5, 1.7, "3f9a5a"), (3.6, 6.5, 1.8, "4fae5c")), lamp_=None)
    panchina((0, 0.5, 0), 5.2, "8a56d0")
    yield
    with seduto("tondo", x=-1.2, y=-0.15):
        g = god("lilla", "ffb02e", "tondo", "seduto", (1.0, -1.8, 1.75, "presa"), (-1.4, -1.4, 1.1, "aperta"), "muso", beard="lunga", length=0.65, brow=-0.7, look=(0.95, -1, -0.2), open_=0.42)
        coppola(g.top(0, -0.22), 0.95, color=GREEN)
    ventaglio((-0.15, -2.25, 2.45), ("sole", "luna", "foglia"), 0, 0.62)
    block("tavola", (0.75, -0.55, 1.05), (0.7, 0.6, 0.08), flat("fff1d2"), n=5)
    carta((0.6, -0.9, 1.2), (-68, 0, 10), 0.6, "fulmine")
    carta((1.0, -0.75, 1.24), (-68, 0, -16), 0.6, "sole")
    with posed((2.0, -0.4, 0.98), (0, 0, 0), 1.25):
        piccione((0, 0, 0), -1, 1.0, "d8a88a", hat=lambda p: lathe("visiera", [(0.14, 0), (0.34, -0.06), (0.34, -0.02), (0.16, 0.06)], flat("3fae6a"), (p[0], p[1], p[2] - 0.05)))
    # l'asso nascosto dietro la schiena
    ventaglio((1.35, -1.1, 2.55), ("luna", "luna"), -8, 0.5, True)
    carta((2.45, -1.0, 1.35), (0, 24, 0), 0.62, "sole")
    strokes((2.45, -1.1, 1.35), (30, -10, -50), 0.45, 0.75, "fff04a")
    return view((0, 0, 2.5), 54)


def card_86():
    """Patbiffo dell'Olimpo in Affitto: sfrattato? No, è un tempio con le ruote."""
    prato_("oro", "d89a4a", "b8c84a")
    ball("strada", (0, -1.5, 0.0), (9, 1.8, 0.05), flat("8a7aa0"))
    for x in (-2.6, -0.9, 0.8, 2.5):
        box("riga", (0.8, 0.14, 0.03), flat(WHITE), (x, -1.9, 0.05), bevel=0.005)
    yield
    with posed((1.1, 0.4, 0.75)):
        tempietto((0, 0, 0), 1.75, color="fff1e0", roof="e2563a")
        for x in (-1.3, 1.3):
            lathe("ruota", [(0, -0.12), (0.5, -0.12), (0.5, 0.12), (0, 0.12)], flat("4a3a5a"), (x, -1.2, -0.25), (90, 0, 0), seg=28)
            lathe("mozzo", [(0, -0.2), (0.24, -0.2), (0.24, 0.12), (0, 0.12)], gold(), (x, -1.25, -0.25), (90, 0, 0), seg=20)
        box("tendina", (0.5, 0.06, 0.7), flat(PINK), (0.0, -0.75, 1.5), bevel=0.02)
        gallina((0.1, 0, 3.75), -1, 0.8)
    with posed((-1.35, -1.0, 0), (0, -10, 0)):
        g = god("ulivo", "3f58d8", "secco", "corsa", right=(1.1, -0.9, 1.7, "presa"), left=(-1.4, -1.2, 2.4, "aperta"), mouth="fischio", beard="foglie", mane="8ac05a", length=0.9, open_=0.5, look=(-0.4, -1, 0.1))
        strawhat(g.top(0, -0.2), 0.85)
    tube("stanga", [(-0.6, -1.9, 1.65, 0.09), (0.1, -1.3, 0.95, 0.09)], flat(WOOD), per=2)
    puff((2.6, -1.6, 0.3), 0.55, "f0e0c8")
    return view((0, 0, 2.7), 54)


def card_87():
    """Trurutto lo Smemorato: «ma il braccio, dove l'ho appoggiato?»."""
    olimpo("menta", cols=((-3.4, 5.5), (3.4, 5.5)), ruin=True)
    yield
    with posed((-0.55, 0, 0)):
        g = god("perla", "5a8ad8", "normale", right=None, left=(-1.75, -1.3, 3.5, "aperta"), mouth="boh", beard="riccia", mane="f0f4ff", length=1.2, brow=1.0, look=(0.9, -1, 0.2), open_=0.8)
        alloro(g.top(0, -0.2))
        # la spalla rotta, liscia come una statua
        lathe("spalla", [(0, 0), (0.24, 0), (0.27, 0.32), (0, 0.32)], flat("c8d0ec"), (0.75, -0.1, 1.95), (0, 78, 0), seg=16)
    lathe("rocchio", [(0, 0), (0.75, 0), (0.75, 1.1), (0.9, 1.15), (0.9, 1.35), (0, 1.35)], flat("fff6e6"), (1.75, -1.3, 0), seg=24)
    # il braccio, che saluta da solo
    beast([((1.75, -1.3, 1.6), (0.24, 0.24, 0.26))], [[(1.75, -1.3, 1.5, 0.24), (1.85, -1.35, 2.2, 0.19), (1.7, -1.4, 2.9, 0.18)]], "perla", (), None, (((1.65, -1.5, 3.05), "aperta", (1.75, -1.35, 2.5)),))
    strokes((1.65, -1.6, 3.5), (30, 150), 0.5, 0.85)
    punto((-0.2, -0.8, 5.3), 0.85)
    return view((0, 0, 3.0), 58)


def card_88():
    """Trugalauro della Panchina: nevica solo su di lui. Ha portato il plaid."""
    parco("rosa", trees=((-3.6, 6.5, 1.8, "a84a90"), (3.6, 6.5, 1.7, "c05aa0")), grass="a8d878", hedge="8a4a98")
    yield
    panchina((0, 0.4, 0), 3.6, "3f7be0")
    with seduto("tondo", y=-0.3):
        g = god("celeste", "e2563a", "tondo", "seduto", (1.15, -1.8, 1.5, "presa"), (-1.3, -1.5, 1.2, "presa"), "risata", beard="nuvola", length=0.6, open_=0.5, look=(0.2, -1, 0.3))
        p = g.top(0, 0)
        ball("neve", (p.x, p.y, p.z - 0.05), (0.85, 0.8, 0.26), flat(WHITE))
        for q in (-1, 1):
            ball("paraorecchie", g.c + V((q * 1.1, -0.05, 0.05)), (0.24, 0.32, 0.36), flat(RED))
    plaid((0, -1.35, 1.35), (2.7, 1.5, 0.75), "3fa86a", "ffd23a", (-8, 0, 0))
    mug((1.15, -2.45, 2.25), size=0.62, color="ffd23a")
    steam((1.15, -2.45, 2.95), 0.6, 1)
    for x, r in ((-1.1, 0.62), (0, 0.85), (1.1, 0.66), (-0.5, 0.7), (0.55, 0.72)):
        ball("nuvoletta", (x, -0.4, 6.3 + r * 0.2), r, flat("e8ecff"))
    rng = random.Random(5)
    for i in range(22):
        ball("fiocco", (rng.uniform(-1.7, 1.7), rng.uniform(-2.4, -1.6), rng.choice((rng.uniform(4.7, 5.7), rng.uniform(2.6, 5.4)))) if abs((i % 5) - 2) > 0 else (rng.choice((-1.7, 1.7)), -1.8, rng.uniform(1.8, 5.0)), 0.085, flat(WHITE, glow=1))
    for x, y, s in ((-1.1, -1.9, 0.9), (0.9, -2.0, 1.1), (0, -2.3, 1.0)):
        ball("neve", (x, y, 0.0), (s, 0.6, 0.18), flat(WHITE))
    piccione((2.2, -2.4, 0), -1, 0.9)
    return view((0, 0, 3.1), 58)


def card_89():
    """Frolaffo dalle Mille Preghiere: la millesima la legge con la lente. Gli piace."""
    monolocale("8a3a6a", "9a4678", window=(-2.2, 5.7), view_="2c3278", floor="5a3a5a", damp=False)
    yield
    monsters.COLORS["luna"] = ("ffe9a0", "c89040")
    ang = [math.radians(a) for a in range(-120, 121, 24)]
    moon = [[(0.35 + math.cos(math.pi + a) * 1.75, 0, 2.7 + math.sin(math.pi + a) * 1.9, 0.12 + 0.75 * math.cos(a * 0.72)) for a in ang]]
    parts = [((-0.95, 0, 2.7), (0.95, 0.75, 1.15)), ((-0.35, -0.1, 0.75), (0.65, 0.55, 0.35))]
    for q in (-1, 1):
        parts.append(((-0.2 + q * 0.4, -0.3, 0.16), (0.27, 0.45, 0.17)))
        moon.append([(-0.2 + q * 0.3, 0, 0.8, 0.22), (-0.2 + q * 0.4, -0.1, 0.25, 0.17)])
    g = nume(parts, moon, "luna", -0.95, 2.75, 0.82, (0.95, -2.0, 2.4, "presa"), (-2.0, -1.8, 1.9, "presa"), (0.6, 1.7), "riso", lash=True, brow=0.6, look=(0.5, -1, -0.5), open_=0.75, nose=0.9)
    berretto(g, "3f58d8", 1, 0.8)
    t = envelope((-0.4, -2.5, 1.45), (-14, -8, 0), 1.15, "ffd9e4", PINK)
    box("foglio", (0.95, 0.05, 1.0), flat(WHITE), (-0.4, -2.45, 2.1), (-10, -8, 0), bevel=0.01)
    heart((-0.45, -2.6, 2.25), 0.75)
    tube("lente", [(0.95 + math.cos(a * math.tau / 16) * 0.5, -2.45, 3.05 + math.sin(a * math.tau / 16) * 0.5, 0.07) for a in range(17)], gold(), per=2, seg=8)
    lathe("vetro", [(0, 0), (0.48, 0), (0.48, 0.05), (0, 0.08)], flat("c8f0ff", coat=0.9), (0.95, -2.45, 3.05), (90, 0, 0), seg=24)
    heart((0.95, -2.58, 3.05), 0.85)
    tube("manico", [(0.95, -2.45, 2.55, 0.08), (0.95, -2.4, 1.95, 0.1)], flat(WOOD), per=2)
    for x, z, s in ((1.9, 4.6, 0.5), (2.3, 5.4, 0.38), (1.4, 5.5, 0.3)):
        heart((x, -0.8, z), s)
    return view((0, 0, 2.8), 60)


def card_90():
    """Frofognac il Dimenticato: imballato per una mostra. Nel secolo scorso."""
    soffitta("3f5a9a", "6a4a5a", light=True)
    yield
    with posed((0, 0.35, 0.1)):
        g = god("avorio", "c8b8e0", "normale", None, right=(1.45, -1.3, 2.75, "aperta"), left=(-1.45, -1.3, 2.75, "aperta"), mouth="oh", beard="riccia", mane="fff6e6", length=0.7, brow=1.0, open_=0.95, hem="e8dcf4")
        alloro(g.top(0, -0.2), 1.0, (0, 9, 0))
    wood = "d89a54"
    for i in range(5):
        box("asse", (3.5, 0.14, 0.46), flat((wood, "c8883f")[i % 2]), (0, -1.45, 0.26 + i * 0.5), (0, (-1.5, 1, 0, -1, 1.2)[i], 0), bevel=0.03)
    for q in (-1, 1):
        box("montante", (0.36, 0.2, 2.8), flat("b87434"), (q * 1.6, -1.55, 1.3), bevel=0.04)
        box("fianco", (0.14, 2.2, 2.4), flat("b87434"), (q * 1.75, -0.4, 1.2), bevel=0.03)
        for z in (0.3, 2.3):
            ball("chiodo", (q * 1.6, -1.68, z), 0.07, flat(STEEL, coat=0.6))
    # le frecce "alto", a rovescio, e la coppa del fragile
    for x in (-0.75,):
        tube("freccia", [(x, -1.6, 1.7, 0.1), (x, -1.6, 0.9, 0.1)], flat(RED), per=2, seg=8)
        lathe("punta", [(0, 0), (0.34, 0.45), (0, 0.45)], flat(RED), (x, -1.6, 0.55), seg=20).scale = (1, 0.25, 1)
    with posed((0.75, -1.62, 0.65), (0, 0, 0), (0.62, 0.12, 0.62)):
        lathe("calice", [(0, 0), (0.5, 0), (0.5, 0.12), (0.1, 0.2), (0.1, 0.8), (0.55, 1.1), (0.6, 1.9), (0, 1.9)], flat(RED))
    rng = random.Random(9)
    for i in range(26):
        x = rng.uniform(-1.6, 1.6)
        tube("paglia", [(x, rng.uniform(-1.35, -1.0), 2.45, 0.045), (x + rng.uniform(-0.4, 0.4), rng.uniform(-1.7, -1.2), 2.75 + rng.uniform(-0.35, 0.3), 0.03)], flat(("ffd86a", "e8b83a")[i % 2]), per=2, seg=6)
    with posed((2.2, -2.0, 0), (0, 0, 0), 1.0):
        gatto((0, 0, 0), 0.8, "8a94b8")
    return view((0, 0, 2.8), 58)


def card_91():
    """Pattolauro l'Onnipotente: mostra i muscoli. La giuria è severa."""
    spiaggia("rosa", "3f8ad8", "ffe0a0")
    yield
    with posed((0, 0.2, 0)):
        god("corallo", "3f58d8", "armadio", "largo", right=(1.75, -0.9, 5.3, "presa", 1.25), left=(-1.75, -0.9, 5.3, "presa", 1.25), mouth="risata", beard="corta", toga=None, open_=0.4, brow=-0.6, hs=0.92)
        for q in (-1, 1):
            ball("bicipite", (q * 1.58, -0.42, 3.85), (0.4, 0.34, 0.48), flat(monsters.COLORS["corallo"][0]))
            strokes((q * 2.3, -0.8, 4.9), (90 - q * 60, 90 - q * 95), 0.3, 0.65, "ffe04a")
    for i, (x, c, n) in enumerate(((-1.95, "9aa6c4", "3"), (0.0, "d8a88a", "4"), (1.95, "8ac0b0", "2"))):
        with posed((x, -2.5, 0), (0, 0, 0), 0.9):
            piccione((0, 0, 0), 1 if x < 0.5 else -1, 1.0, c)
            tube("asta", [(0.0, -0.45, 0.5, 0.04), (0.0, -0.45, 1.5, 0.04)], flat(WOOD), per=2, seg=6)
            lathe("paletta", [(0, 0), (0.48, 0), (0.48, 0.08), (0, 0.08)], flat(("ffd23a", "4ac0ff", "4fd08a")[i], coat=0.3), (0, -0.45, 1.85), (90, 0, 0), seg=28)
            digits((0.0, -0.6, 1.85), n, 0.55, INK, 0)
    return view((0, 0, 3.1), 54)


def card_92():
    """Tazzirello dalle Mille Preghiere: la posta di oggi. Il carretto è quello di ieri."""
    prato_("giorno", "5ab87a", "a8d860")
    ball("strada", (0, -1.4, 0.0), (9, 1.6, 0.05), flat("f0c888"))
    yield
    with posed((-1.55, -0.6, 0), (0, 16, 0)):
        g = god("ulivo", "e2563a", "normale", "corsa", right=(1.45, -0.9, 2.3, "presa"), left=(0.7, -1.7, 2.0, "presa"), mouth="urlo", beard="corta", brow=-0.7, open_=0.55, look=(0.7, -1, 0.3), hs=0.95)
        fazzoletto(g.top(0, -0.18), 0.95, "ffd23a")
        drops(((-1.1, -0.9, 4.7), (-1.4, -0.9, 4.1)), 1.5)
    with posed((1.35, -0.6, 0)):
        box("cassone", (2.5, 1.6, 0.9), flat("3f7be0"), (0, 0, 1.15), bevel=0.06)
        for x in (-0.75, 0.75):
            lathe("ruota", [(0, -0.1), (0.52, -0.1), (0.52, 0.1), (0, 0.1)], flat("4a3a5a"), (x, -0.95, 0.52), (90, 0, 0), seg=28)
            lathe("mozzo", [(0, -0.16), (0.22, -0.16), (0.22, 0.1), (0, 0.1)], gold(), (x, -1.0, 0.52), (90, 0, 0), seg=18)
        tube("stanga", [(-1.2, -0.3, 1.4, 0.09), (-1.7, -0.3, 2.3, 0.09)], flat(WOOD), per=2)
        mucchio((0, 0, 1.5), 1.35, 2.9, 44, 5, 0.6)
        gatto((0.0, -0.1, 4.35), 0.62, "ff9a4a", sleep=False)
    lettere(((2.2, -1.2, 5.6), (0.2, -1.0, 6.2)), 3)
    puff((-2.5, -1.4, 0.25), 0.5, "f8ecd0")
    return view((0, 0, 3.1), 54)


def card_93():
    """Trurunocchio del Cantiere: pausa pranzo a duemila metri. Il casco è per i piccioni."""
    cielo("tramonto", clouds=((-3.8, 10.5, 1.3), (3.9, 6.0, 1.3), (-3.6, 2.6, 1.4), (3.0, 0.5, 1.6)))
    for x, h in ((-4.2, 2.2), (-2.3, 1.2), (3.2, 1.7), (1.4, 0.7)):
        colonna((x, 12, -9), h + 7.5, 0.5, "ffe0c0", broken=x > 0)
    box("trave", (9, 0.8, 0.55), flat("e2563a", coat=0.3), (0, 0.2, 2.0), (0, -3, 0), bevel=0.06)
    for x in (-3, -1.5, 1.5, 3):
        ball("bullone", (x, -0.25, 2.05 + x * 0.05), 0.12, gold())
    for x in (-3.0, 3.0):
        tube("cavo", [(x, 0.2, 2.2 + x * 0.05, 0.06), (0, 0.2, 9.5, 0.06)], flat(INK), per=2, seg=6)
    yield
    with seduto("tondo", 2.25, y=-0.1):
        g = god("terra", "3f9ad8", "tondo", ((-0.42, -1.15, -0.55), (0.42, -1.2, -0.4)), (0.75, -1.9, 1.95, "presa"), (-0.75, -1.9, 1.95, "presa"), "urlo", beard="corta", mane="fff1d2", open_=0.5, look=(0, -1, -0.6))
        elmetto(g.top(0, -0.3), 1.12)
    with posed((0, -2.25, 4.25), (0, -4, 0), 1.25):
        block("pane", (0, 0, 0.24), (0.85, 0.36, 0.16), flat("f0b860", coat=0.2), n=3)
        ball("insalata", (0, -0.03, 0.08), (0.9, 0.4, 0.09), flat("6ac85a"))
        box("formaggio", (1.45, 0.7, 0.09), flat("ffd23a"), (0, -0.02, -0.02), bevel=0.02)
        ball("pomodoro", (0, -0.04, -0.11), (0.82, 0.38, 0.08), flat(RED))
        block("pane", (0, 0, -0.26), (0.85, 0.36, 0.13), flat("f0b860", coat=0.2), n=3)
    for x, f, c in ((-2.35, 1, "9aa6c4"), (2.35, -1, "d8a88a")):
        piccione((x, -0.1, 2.3 + x * 0.05), f, 0.95, c)
    briciole(((0.4, -2.2, 3.4, 5), (-0.5, -2.2, 2.9, 5)))
    return view((0, 0, 3.6), 54)


def card_94():
    """Tazzitto il Dimenticato: lo hanno scambiato per una fontana. Lui è troppo gentile."""
    parco("menta", trees=((-3.7, 7, 1.8, "2f8a6a"), (3.7, 7.5, 1.9, "3f9a5a")), grass="7ac860")
    fontana((0, 0, 0), 2.7, 1.05, "ffe6c8")
    yield
    lathe("rocchio", [(0, 0), (0.85, 0), (0.75, 0.2), (0.75, 1.0), (0.95, 1.1), (0.95, 1.3), (0, 1.3)], flat("fff1e0"), (0, 0, 0.6), seg=28)
    with posed((0, 0, 1.75), (0, 0, 0), 0.92):
        g = god("perla", "8a7ad8", "secco", "piedi", right=(1.6, -1.0, 2.6, "aperta"), left=(-1.6, -1.0, 2.6, "aperta"), mouth="fischio", beard="corta", tash=False, brow=0.9, look=(0.3, -1, 0.9), open_=0.8)
        nido(g.top(0, -0.05), 0.95)
    for i, dx in enumerate((0.0, -0.28, 0.28)):
        tube("zampillo", [(dx * 0.2, -1.05, 4.42, 0.09), (dx * 1.4, -1.6, 4.4, 0.13), (dx * 3.2, -2.1, 3.4, 0.15), (dx * 4.2, -2.3, 1.1, 0.17)], flat(("8fe4ff", "c8f4ff", "c8f4ff")[i], coat=0.7), seg=10)
    for x in (-1.15, 0, 1.15):
        ball("schiuma", (x, -2.3, 1.05), (0.42, 0.3, 0.16), flat(WHITE))
    for x, f, c in ((-2.45, 1, "7ad04a"), (2.45, -1, "4fc08a")):
        with posed((x, -1.35, 1.15), (0, 0, f * 14), 0.95):
            ball("rana", (0, 0, 0.28), (0.5, 0.42, 0.34), flat(c, coat=0.4))
            for q in (-1, 1):
                ball("occhio", (q * 0.24, -0.16, 0.62), 0.19, flat(WHITE, coat=0.5))
                ball("pupilla", (q * 0.24, -0.33, 0.63), 0.08, flat(INK))
                ball("zampa", (q * 0.42, -0.25, 0.06), (0.26, 0.28, 0.1), flat(c))
            tube("bocca", [(-0.26, -0.4, 0.33, 0.035), (0, -0.46, 0.25, 0.035), (0.26, -0.4, 0.33, 0.035)], flat(INK), seg=6)
    piccione((1.55, -0.75, 4.72), -1, 0.7, "d8a88a")
    return view((0, 0, 3.6), 54)


def card_95():
    """Zumccotto della Panchina: se la porta a casa. È sua, ci si siede dal 1200."""
    parco("oro", trees=((-3.7, 6.5, 1.8, "d8703a"), (3.7, 7, 1.7, "c85a3a")), lamp_=None, grass="c8c85a", hedge="a86a3a")
    yield
    with posed((0, 0, 0), (0, -7, 0)):
        g = god("notte", "f0b83a", "tondo", "corsa", right=(1.7, -0.75, 4.6, "presa"), left=(-1.7, -0.75, 4.6, "presa"), mouth="riso", beard="lunga", length=0.9, look=(-0.9, -1, 0.1), open_=0.45, brow=-0.2)
        with posed((0, 0.0, 5.05), (0, -4, 0), 1.0):
            panchina((0, 0, -0.95), 5.0, "e2486a", 0.95)
            piccione((1.5, -0.1, 0.1), -1, 0.95)
            piccione((-1.5, -0.1, 0.1), 1, 0.8, "d8a88a")
            piccione((0.3, -0.1, 0.1), 1, 0.7, "f0f0ff")
    for x in (-0.9, 0.9):
        ball("impronta", (x + 0.4, -1.3, 0.02), (0.34, 0.2, 0.03), flat("a87a4a"))
    drops(((2.0, -1.5, 3.7), (2.3, -1.5, 3.1)), 1.4)
    return view((0, 0, 3.6), 54)


def card_96():
    """Truccotto della Panchina: la sciarpa era per il nipote. Ora è per il parco."""
    parco("viola", trees=((-3.7, 7, 1.7, "6a4ab8"), (3.7, 7, 1.8, "7a5ac8")), lamp_=None, grass="6ab8b0", hedge="4a3a98")
    panchina((-0.3, 0.45, 0), 4.0, "f0b03a")
    tube("palo", [(2.35, 0.2, 0, 0.16), (2.35, 0.2, 5.8, 0.12)], flat("3a3450", coat=0.4), per=2)
    ball("lampione", (2.35, 0.2, 6.2), 0.55, flat("fff0a0", glow=1))
    yield
    with seduto("tondo", x=-0.5, y=-0.15):
        g = god("rosa", "3fa89a", "tondo", "seduto", (0.55, -2.0, 1.75, "presa"), (-0.6, -2.0, 1.75, "presa"), "riso", beard=None, hair="chignon", mane=WHITE, lash=True, specs=True, open_=0.45, look=(0, -1, -0.8), beads="ffd23a")
    for q in (-1, 1):
        tube("ferro", [(-0.5 + q * 0.75, -2.3, 2.75, 0.05), (-0.5 - q * 0.35, -2.55, 2.05, 0.05)], flat(STEEL, coat=0.7), per=2, seg=8)
        ball("pomello", (-0.5 + q * 0.75, -2.3, 2.78), 0.12, flat(RED))
    cols = (RED, "ffd23a", "4ac0ff", "ff8ab8")

    def sciarpa(pts, w):
        rows = []
        P = [V(p) for p in pts]
        for a, b in zip(P, P[1:]):
            n = max(1, round((b - a).length / 0.42))
            rows += [a.lerp(b, i / n) for i in range(n)]
        rows.append(P[-1])
        for i, (a, b) in enumerate(zip(rows, rows[1:])):
            ribbon([tuple(a), tuple(b)], w, cols[(i // 2) % 4], "sciarpa")
    m = [flat(c) for c in cols]
    for i in range(9):
        z = 1.0 + i * 0.42
        tube("giro", [(2.35 + math.cos(a * math.tau / 10) * 0.32, 0.2 + math.sin(a * math.tau / 10) * 0.32, z + a * 0.012, 0.19) for a in range(11)], m[(i // 2) % 4], per=2, seg=10)
    for i in range(16):
        t = i / 15
        x, y, z = -0.5 + 2.7 * t, -2.45 + 1.9 * t * t, 1.95 - 1.75 * math.sin(t * math.pi) ** 0.7 * (1 - t * 0.25) + 0.1 * t
        ball("maglia", (x, y, max(z, 0.16)), (0.17, 0.42, 0.17), m[(i // 2) % 4])
    ball("gomitolo", (-2.2, -2.2, 0.42), 0.44, flat(RED))
    for a in (-0.18, 0.0, 0.18):
        tube("filo", [(-2.58, -2.3, 0.35 + a, 0.035), (-2.2, -2.66, 0.45 + a, 0.035), (-1.82, -2.3, 0.5 + a, 0.035)], flat("ff8a7a"), seg=6)
    with posed((1.35, -0.35, 0.98), (0, 0, 0), 0.95):
        piccione((0, 0, 0), -1, 1.0)
        tube("sciarpina", [(-0.42, -0.2, 0.68, 0.1), (-0.2, -0.28, 0.6, 0.1), (0.0, -0.15, 0.68, 0.1)], m[1], seg=8)
    return view((0, 0, 3.1), 56)


def card_97():
    """Blabitto della Pensione Minima: i buoni sconto si ritagliano con lo strumento giusto."""
    monolocale("3f9a8a", "4aa898", window=(-2.3, 5.8), damp=False, floor="8a4a5a")
    yield
    with posed((0, 0.2, 0)):
        g = god("oro", "8a56d0", "normale", right=(1.5, -1.9, 2.15, "presa"), left=(0.5, -2.0, 0.5, "presa"), mouth="risata", beard="punta", length=1.0, brow=-0.5, open_=0.6, look=(0.2, -1, -0.5))
        fazzoletto(g.top(0, -0.18), 1.0, "ff7a5a")
    with posed((0.45, -2.4, 1.5), (0, -68, 0), 1.05):
        for q in (-1, 1):
            tube("lama", [(q * 0.35, 0.05 * q, -0.35, 0.16), (-q * 0.15, 0.05 * q, 0.35, 0.2), (-q * 0.62, 0.05 * q, 1.35, 0.17), (-q * 0.85, 0.05 * q, 2.3, 0.03)], flat("dfe6fa", coat=0.9), seg=10)
            tube("anello", [(q * 0.95 + math.cos(a * math.tau / 14) * 0.5, 0, -0.5 + math.sin(a * math.tau / 14) * 0.42, 0.14) for a in range(15)], flat(RED, coat=0.6), per=2, seg=10)
        ball("vite", (0, -0.2, 0.15), 0.14, gold())
    rng = random.Random(4)
    for i, (x, y, z) in enumerate(((-2.3, -1.2, 5.0), (2.2, -1.2, 5.6), (2.4, -1.4, 3.6), (-2.5, -1.4, 2.9), (0.2, -0.4, 6.6), (-2.05, -2.2, 1.95), (1.9, -2.3, 0.45))):
        t = empty((x, y, z), (0 if z > 1 else -50, rng.uniform(-22, 22), 0), 0.95)
        c = ("ffe04a", "ff9ab8", "8ae0f0", "b8f08a")[i % 4]
        box("buono", (1.15, 0.05, 0.72), flat(c), parent=t, bevel=0.01)
        for q in (-1, 1):
            o = lathe("zero", [(0.07, 0), (0.14, 0), (0.14, 0.05), (0.07, 0.05)], flat(RED), (-q * 0.24, -0.03, q * 0.13), (90, 0, 0), seg=16, parent=t)
        tube("barra", [(-0.18, -0.06, -0.24, 0.035), (0.18, -0.06, 0.24, 0.035)], flat(RED), per=2, seg=6).parent = t
    return view((0, 0, 3.2), 56)


def card_98():
    """Patzzinocchio Ex Fulminatore: ai fulmini ci è affezionato. Adesso ne fa aquiloni."""
    prato_("tempesta", "3a6a7a", "5a9a7a")
    for x, z, s in ((-2.6, 8.4, 1.5), (0.0, 9.0, 1.7), (2.8, 8.3, 1.5)):
        cloud((x, 5, z), s, "7a80b8")
    yield
    with posed((-0.9, 0, 0), (0, 8, 0)):
        g = god("brace", "3f8ad8", "lungo", "corsa", right=(1.75, -1.0, 3.2, "presa"), left=(-1.45, -1.0, 2.6, "aperta"), mouth="risata", beard="lunga", length=1.1, look=(0.7, -1, 0.8), open_=0.75)
        coppola(g.top(0, -0.22), 0.85, (0, -8, 0), "ffd23a")
    t = empty((1.6, -0.9, 5.9), (0, 18, 0), 1.4)
    fulmine((0, 0, 0), parent=t, size=1.0)
    for a, b in (((-0.8, 0, 0.25), (0.75, 0, -0.2)),):
        tube("stecca", [(*a, 0.05), (*b, 0.05)], flat(WOOD), per=2, seg=6).parent = t
    tube("spago", [(1.28, -1.15, 3.05, 0.04), (1.2, -1.2, 3.9, 0.04), (1.35, -1.1, 4.75, 0.04)], flat(WHITE), seg=6)
    pts = [(1.35, -0.8, 4.6), (2.2, -0.8, 4.1), (1.95, -0.8, 3.4), (2.55, -0.8, 2.8), (2.25, -0.8, 2.1)]
    tube("coda", [(*p, 0.035) for p in pts], flat(WHITE), seg=6)
    for (x, y, z), c in zip(pts[1:], (RED, "4ac0ff", "ff8ab8", "4fd08a")):
        for q in (-1, 1):
            lathe("fiocco", [(0, 0), (0.17, 0.32), (0, 0.32)], flat(c), (x, y - 0.05, z), (0, q * 90, 0), seg=12)
        ball("nodo", (x, y - 0.1, z), 0.08, flat(WHITE))
    fulmine((-2.5, 2.5, 5.6), (0, 12, 0), 1.1, "fff6a0", glow=1)
    drops(((-2.3, -1.0, 3.7), (2.4, -1.2, 5.0), (-1.9, -1.0, 6.6), (0.3, -1.0, 6.8), (2.6, -1.0, 1.2)), 1.3)
    piccione((2.2, -2.2, 0), -1, 0.85, "9aa6c4", rot=0)
    return view((0, 0, 3.6), 54)


def card_99():
    """Gnonerello della Bocciofila: tiro perfetto. Se solo fosse stato in piano."""
    cielo("alba", clouds=((-3.6, 11.0, 1.3), (3.6, 9.2, 1.2)))
    with posed((0, 2, 0), (0, 17, 0)):
        box("discesa", (40, 12, 4), flat("8ad05a"), (0, 0, -2.0), bevel=0.05)
        box("sentiero", (40, 4.5, 0.1), flat("f0c888"), (0, -2.5, 0.02), bevel=0.01)
        for x in (-6, -2.5, 1, 4.5):
            tree((x, 3.6, 0), 1.0, "3f9a5a")
    yield
    boccia((-1.35, 0.6, 3.35), 1.95, RED)
    with posed((1.25, -1.1, -0.2), (0, 12, 0)):
        g = god("menta", "ffb02e", "basso", "corsa", right=(1.55, -0.9, 3.0, "aperta"), left=(-1.5, -1.0, 3.1, "aperta"), mouth="urlo", beard="alghe", mane="3fb8a8", length=0.8, look=(-0.9, -1, 0.5), open_=0.98, brow=1.0)
        coppola(g.top(0, 0.35), 0.95, (0, 16, 0), "3f58d8")
    strokes((-1.35, 0.4, 3.35), (110, 135, 160, 185), 2.2, 2.8)
    boccia((2.55, -1.8, 0.1), 0.26, "ffd23a", False)
    puff((-2.3, -1.2, 1.35), 0.5, "f8ecd0")
    puff((-0.4, -1.6, 0.75), 0.4, "f8ecd0", 3)
    return view((0, 0, 3.0), 54)


def card_100():
    """Cictonocchio della Panchina: ha trovato il posto più tranquillo. Vista su tutto."""
    cielo("notte", 60, clouds=())
    box("cielo", (160, 0.1, 80), flat(SKY["notte"], glow=1), (0, 24.5, -14), bevel=0.01)
    pianeta((-2.4, 14, 10.8), 1.3, "ff8a5a")
    pianeta((3.2, 14, 4.6), 0.7, "8ae0f0", ring=False)
    pianeta((-3.5, 14, 4.2), 0.5, "b8f08a", ring=False)
    yield
    ball("pianetino", (0, 0.4, -2.2), (3.0, 2.6, 3.0), flat("b8a0e8", coat=0.2))
    for x, z, r in ((-1.6, -0.1, 0.4), (1.9, -0.6, 0.45), (0.2, -0.7, 0.5), (-0.9, -1.2, 0.3), (1.0, -1.5, 0.35)):
        y = 0.4 - 2.6 * math.sqrt(max(0, 1 - (x / 3) ** 2 - ((z + 2.2) / 3) ** 2))
        ball("cratere", (x, y, z), (r, 0.12, r * 0.7), flat("8a70c8"))
    panchina((0, 0.45, 0.65), 3.0, "4fd08a", 0.95)
    with seduto("tondo", 1.6, y=-0.1):
        g = god("lilla", "ff7a4a", "tondo", "seduto", (1.25, -1.6, 1.4, "presa"), (-1.75, -0.9, 2.6, "aperta"), "riso", beard="lunga", length=0.75, open_=0.4, look=(-0.5, -1, 0.5))
        berretto(g, "3fa8c8", 1, 0.85)
    mug((1.3, -2.15, 2.75), size=0.6, color="ffd23a")
    steam((1.3, -2.15, 3.4), 0.6, 1)
    tube("palo", [(-2.0, 0.4, 0.0, 0.09), (-2.25, 0.4, 3.2, 0.08)], flat("4a4a7a", coat=0.4), per=2)
    ball("lampione", (-2.28, 0.4, 3.5), 0.38, flat("fff0a0", glow=1))
    with posed((1.95, -0.6, 0.05), (0, 26, 0), 0.9):
        piccione((0, 0, 0), -1, 0.9)
    return view((0, 0, 2.6), 50)


def card_101():
    """Patzzidorso lo Smemorato: si è scordato la gravità. Il piccione se la ricorda."""
    monolocale("d8784a", "e4885a", window=(2.2, 5.9), damp=False, floor="5a4a7a", bulb_=False)
    yield
    with posed((-0.1, 0, 7.15), (0, 165, 0)):
        g = god("celeste", "ffd23a", "normale", "salto", right=(1.65, -1.2, 3.4, "aperta"), left=(-1.6, -1.2, 1.6, "aperta"), mouth="oh", beard="corta", brow=0.9, open_=0.9, look=(0.2, -1, 0.3))
    tube("spago", [(-0.81, -1.35, 3.4, 0.045), (-1.25, -1.8, 2.3, 0.045), (-0.95, -2.15, 1.1, 0.045)], flat(WHITE), seg=6)
    with posed((-1.75, -2.1, 0), (0, 0, 0), 1.15):
        piccione((0, 0, 0), 1, 1.0, "9aa6c4", look=None)
        box("mattone", (0.8, 0.5, 0.3), flat("e2563a"), (-0.1, 0.35, 0.15), bevel=0.04)
    mug((2.1, -1.4, 4.4), (0, 120, 0), 0.75, "4fd08a")
    for x, z, r in ((1.75, 3.7, 0.16), (1.6, 3.3, 0.1)):
        ball("caffè", (x, -1.5, z), r, flat("6a3a24", coat=0.8))
    with posed((-2.1, -0.8, 5.6), (0, -40, 0), 0.75):
        gatto((0, 0, -0.8), 1.0, "f0e0c0")
    ciabatta((2.3, -1.5, 1.9), (30, 50, 0), RED, 1.0)
    ciabatta((1.3, -1.6, 0.9), (30, -40, 0), RED, 1.0)
    boccia((-2.4, -1.2, 3.0), 0.32, "3f7be0")
    return view((0, 0, 3.5), 54)


def card_102():
    """Spebimino dalle Mille Preghiere: le legge tutte. In ammollo, che ci vuole tempo."""
    terme("6a4ab0", "8a6ac8", pool=False, floor="4a3a7a")
    yield
    tub = flat("fff6ea", coat=0.5)
    with posed((0, -0.1, 0.3)):
        for q in (-1, 1):
            for y in (-0.9, 0.9):
                ball("zampa", (q * 1.8, y, 0.0), (0.28, 0.28, 0.32), gold())
        block("vasca", (0, 0, 1.0), (2.45, 1.35, 0.95), tub, n=4, taper=-0.12)
        with posed((0, 0.05, -0.2)):
            g = god("mare", "3f7be0", "tondo", None, right=(1.5, -1.5, 3.2, "presa"), left=(-1.85, -1.2, 3.5, "aperta"), mouth="risata", beard="nuvola", length=0.7, toga=None, open_=0.45, look=(0.7, -1, 0.0))
            papera_at = g.top(0, -0.03)
        with posed(papera_at + V((0, -0.1, -0.45)), (0, 0, 0), 0.85):
            papera()
        mucchio((-1.45, -0.55, 1.75), 0.85, 0.75, 12, 3, 0.4)
        mucchio((1.45, -0.45, 1.75), 0.85, 0.65, 12, 8, 0.4)
        mucchio((0, -0.95, 1.7), 1.0, 0.35, 9, 12, 0.25)
        box("bordo", (4.9, 0.25, 0.25), tub, (0, -1.35, 1.85), bevel=0.1)
    box("foglio", (1.0, 0.05, 1.25), flat("fff1c8"), (1.55, -1.85, 3.75), (-6, 8, 0), bevel=0.01)
    for i in range(4):
        box("riga", (0.7 - 0.12 * (i == 3), 0.03, 0.06), flat("8a86a8"), (1.55 + 0.06 * (1 - i), -1.92, 4.1 - i * 0.22), (0, 8, 0), bevel=0.005)
    lettere(((-2.4, -0.8, 5.5), (2.4, -0.8, 5.7), (-0.6, -0.4, 6.9)), 7)
    lettere(((-1.9, -2.3, 0.15), (1.7, -2.4, 0.15)), 9, False)
    return view((0, 0, 3.2), 54)


def card_103():
    """Bubizilla del Cantiere: controlla i lavori da vicino. Forse troppo."""
    cielo("menta", clouds=((-3.8, 9.5, 1.0), (3.8, 11.0, 1.0)))
    box("terra", (60, 40, 0.2), flat("e0a060"), (0, 8, -0.1), bevel=0.01)
    for x, s in ((-3.4, 0.5), (3.3, 0.55), (-2.4, 0.35), (2.5, 0.38)):
        tree((x, 4.5, 0), s, "3f9a5a")
    yield
    with posed((0, 1.0, -0.9), (14, 0, 0), 1.3):
        g = god("pesca", "8a3fb0", "armadio", None, right=(1.35, -2.0, 2.0, "aperta"), left=(-1.35, -2.0, 1.75, "presa"), mouth="oh", beard="corta", brow=0.5, open_=0.85, look=(0.1, -1, -0.9), specs=True)
        elmetto(g.top(0, -0.32), 1.1, color="ff8a2e")
    tempietto((-0.05, -2.2, 0.0), 0.62, (0, 0, 14), n=4)
    escavatore((1.75, -2.6, 0), 0.36, face=-1)
    with posed((-1.75, -2.4, 0), (0, 0, 0), 0.8):
        tube("gru", [(0, 0, 0, 0.07), (0, 0, 2.3, 0.07)], flat(RED), per=2, seg=8)
        tube("gru", [(-0.5, 0, 2.2, 0.07), (1.2, 0, 2.2, 0.05)], flat(RED), per=2, seg=8)
        tube("cavo", [(1.0, 0, 2.2, 0.03), (1.0, 0, 1.6, 0.03)], flat(INK), per=2, seg=6)
        box("blocco", (0.3, 0.3, 0.24), flat(WHITE), (1.0, 0, 1.5), bevel=0.02)
    for x, y in ((-0.95, -3.1), (0.85, -3.2), (2.4, -3.0)):
        cono((x, y, 0), 0.3)
    for i, x in enumerate((-1.3, 0.35, 1.2)):
        ball("operaio", (x, -3.2, 0.13), (0.09, 0.08, 0.15), flat(("4a90d9", RED, "4fae7a")[i]))
        ball("caschetto", (x, -3.2, 0.32), (0.11, 0.11, 0.09), flat("ffd23a"))
    return view((0, 0, 2.9), 54)


def card_104():
    """Morgadorso il Dimenticato: sepolto dalle sabbie del tempo. Ci si sta freschi."""
    cielo("ff9a5a", clouds=())
    ball("sole", (2.6, 22, 11.0), 2.0, flat("fff0a0", glow=1))
    for x, y, z, r, c in ((-4.5, 14, -1.0, 5.0, "f0b05a"), (4.8, 11, -1.4, 4.6, "e8a04e")):
        ball("duna", (x, y, z), (r * 1.5, 3, r), flat(c))
    box("sabbia", (60, 30, 0.2), flat("ffd07a"), (0, 6, -0.1), bevel=0.01)
    colonna((-2.7, 5.5, -0.4), 3.4, 0.5, "fff1d2", broken=True)
    yield
    with posed((-0.1, 0, -2.75), (0, 9, 0), 1.15):
        g = god("avorio", "4fae7a", "normale", None, right=(1.75, -0.9, 4.0, "presa"), mouth="riso", beard="corta", open_=0.35, look=(0.5, -1, 0), hs=1.15)
        occhiali_su(g)
        alloro(g.top(0, -0.2), 1.12)
    ball("mucchio", (0, 0.1, 0.0), (2.5, 1.5, 0.55), flat("ffd98a"))
    with posed((2.2, -1.45, 1.75), (0, 0, 0), 1.0):
        lathe("bicchiere", [(0, 0), (0.3, 0), (0.42, 0.95), (0, 0.95)], flat("ffe04a", coat=0.7))
        ball("limone", (0.35, -0.1, 1.0), (0.24, 0.08, 0.24), flat("ffb02e"))
        tube("cannuccia", [(0, 0, 0.8, 0.05), (-0.25, 0, 1.6, 0.05)], flat(RED), per=2, seg=6)
    with posed((-2.1, -0.9, 0), (0, 0, 0), 0.95):
        m = flat("4fae5c")
        tube("cactus", [(0, 0, 0, 0.36), (0, 0, 2.2, 0.36)], m, per=2, seg=16)
        ball("cactus", (0, 0, 2.25), 0.36, m)
        for q, z in ((-1, 1.0), (1, 1.4)):
            tube("braccio", [(0, 0, z, 0.2), (q * 0.7, 0, z + 0.05, 0.2), (q * 0.72, 0, z + 0.75, 0.19)], m, seg=12)
        ball("fiore", (0, -0.1, 2.65), 0.2, flat(PINK))
    piccione((-2.1, -0.95, 2.72), 1, 0.7, "d8a88a")
    return view((0, 0, 2.5), 56)


def card_105():
    """Bronforello della Pensione Minima: lanciava fulmini. Ora lancia molliche ai piccioni."""
    parco("tempesta", trees=((-3.8, 7, 1.8, "3a5a8a"), (3.8, 7, 1.8, "44689a")), grass="5a9a8a", hedge="3a4a80", lamp_=None)
    for x, z, s in ((-2.7, 8.6, 1.5), (0.2, 9.3, 1.8), (3.0, 8.5, 1.5)):
        cloud((x, 5, z), s, "7a80b8")
    yield
    with posed((0, 0.6, 0), (0, -8, 0), 1.08):
        g = god("oro", "4a3fc8", "armadio", "largo", right=(1.75, -0.7, 5.5, "presa", 1.15), left=(-2.2, -1.5, 2.6, "aperta", 1.1), mouth="urlo", beard="lunga", length=1.25, brow=-1.0, open_=0.8, look=(-0.3, -1, -0.5), hs=0.95)
        raggi(g, 11, 1.0)
    # la mollica gigante in mano, tenuta come un fulmine
    with posed((1.3, -0.95, 6.35), (0, 32, 0), 1.35):
        pane((0, 0, 0), (0, 0, 0), 1.5)
    strokes((1.3, -1.0, 6.35), (10, 45, 80, 115, 180), 1.15, 1.6, "ffe04a")
    rng = random.Random(6)
    for i in range(16):
        ball("mollica", (rng.uniform(-2.6, 2.0), rng.uniform(-2.6, -1.8), rng.uniform(0.9, 2.0)), rng.uniform(0.07, 0.13), flat("ffe9b0"))
    for x, y, f, s, c in ((-2.3, -2.2, 1, 1.0, "9aa6c4"), (-0.7, -2.9, 1, 0.95, "d8a88a"), (0.9, -2.8, -1, 1.0, "8ac0b0"), (2.4, -2.2, -1, 1.05, "9aa6c4")):
        piccione((x, y, 0), f, s, c, peck=x in (-0.7,))
    piccione((-2.5, -0.9, 4.6), 1, 0.85, "f0f0ff", fly=True)
    return view((0, 0, 3.6), 50)


def card_106():
    """Sperudorso Ex Fulminatore: onnisciente, ma non trova gli occhiali."""
    monolocale("8a56b8", "9864c4", window=None, damp=False, floor="5a3a5a", bulb_=False)
    for i in range(4):
        box("mensola", (8, 0.7, 0.14), flat("6a3a34"), (0, 4.4, 1.6 + i * 1.75), bevel=0.02)
        rng = random.Random(i)
        x = -3.7
        while x < 3.7:
            w, h = rng.uniform(0.2, 0.42), rng.uniform(0.9, 1.4)
            box("libro", (w * 0.94, 0.55, h), flat(rng.choice((RED, "ffb02e", "3fa89a", "4a90d9", PINK, "fff1d2"))), (x + w / 2, 4.3, 1.68 + i * 1.75 + h / 2), (0, rng.choice((0, 0, 0, 6)), 0), bevel=0.02)
            x += w
    yield
    with posed((0, 0.1, 0)):
        g = god("mare", "ffb02e", "normale", right=(1.55, -1.7, 1.9, "aperta"), left=(-1.55, -1.7, 2.1, "aperta"), mouth="boh", beard="lunga", brow=1.0, open_=0.28, look=(-0.7, -1, -0.5), hs=1.1, lower=0.35)
        # gli occhiali sono sulla fronte
        p = g.front(g.c.x, g.c.z + 0.68 * g.r.z, 0.1)
        gm = flat("ffd23a", coat=0.8)
        for q in (-1, 1):
            c = V((p.x + q * 0.44, p.y - 0.06, p.z + 0.05))
            tube("lente", [(c.x + math.cos(a * math.tau / 18) * 0.38, c.y, c.z + math.sin(a * math.tau / 18) * 0.38, 0.075) for a in range(19)], gm, per=2, seg=8)
            lathe("vetro", [(0, 0), (0.36, 0), (0.36, 0.04), (0, 0.07)], flat("c8f4ff", coat=0.9), c, (90, 0, 0), seg=24)
        tube("ponte", [(p.x - 0.1, p.y - 0.08, p.z + 0.05, 0.06), (p.x + 0.1, p.y - 0.08, p.z + 0.05, 0.06)], gm, per=2, seg=8)
        strokes((p.x, p.y, p.z + 0.4), (40, 70, 110, 140), 0.75, 1.15, "ffe04a")
    # la sfera che sa tutto, e indica pure dove sono
    tavolino((1.95, -1.7, 0), 0.75, 1.0)
    ball("sfera", (1.95, -1.7, 1.55), 0.58, flat("a8e8ff", coat=1.0))
    for q in (-0.2, 0.2):
        tube("occhialini", [(1.95 + q + math.cos(a * math.tau / 12) * 0.17, -2.28, 1.6 + math.sin(a * math.tau / 12) * 0.17, 0.04) for a in range(13)], flat("d88a1e"), per=2, seg=6)
    gatto((-1.95, -2.1, 0), 0.9, "f0e0c0")
    return view((0, 0, 3.2), 54)


def card_107():
    """Riccobrax della Pensione Minima: ha fatto il mondo in sei giorni. Sei per le scarpe."""
    olimpo("viola", cols=((-3.6, 5.5), (3.6, 5.5)), temple=False, stars=30)
    yield
    lathe("rocchio", [(0, 0), (1.15, 0), (1.15, 0.95), (0, 0.95)], flat("fff1e0"), (0, 0.3, 0), seg=28)
    lace = flat("fff6e0")
    with seduto("tondo", 0.95, y=0.0):
        g = god("notte", "ff8a3a", "tondo", None, right=(1.0, -2.2, 1.3, "presa"), left=(-1.0, -2.2, 1.5, "presa"), mouth="boh", beard="corta", brow=-0.9, open_=0.5, look=(0, -1, -0.9))
        aureola(g, (12, 0, 0))
    for q in (-1, 1):
        tube("gamba", [(q * 0.6, -0.5, 1.2, 0.36), (q * 0.95, -1.8, 1.25, 0.28), (q * 1.05, -2.0, 0.7, 0.24)], flat(monsters.COLORS["notte"][0]), seg=14)
        with posed((q * 1.05, -2.3, 0), (0, 0, q * 14)):
            block("scarpa", (0, -0.15, 0.38), (0.5, 0.85, 0.36), flat(RED, coat=0.5), n=2.6)
            block("suola", (0, -0.15, 0.1), (0.56, 0.92, 0.12), flat(WHITE), n=3)
            tube("collo", [(math.cos(a * math.tau / 12) * 0.33, 0.35 + math.sin(a * math.tau / 12) * 0.3, 0.75, 0.1) for a in range(13)], flat("ffd23a"), per=2, seg=8)
    # i lacci: un nodo che non perdona
    rng = random.Random(12)
    for j in range(3):
        pts = []
        for i in range(12):
            a = i * 1.9 + j
            pts.append((math.cos(a) * rng.uniform(0.25, 0.95), -2.75 + 0.35 * math.sin(a * 1.3), 1.15 + math.sin(a) * rng.uniform(0.2, 0.55), 0.06))
        tube("laccio", [(-0.95, -2.9, 0.75, 0.06), *pts, (0.95, -2.9, 0.75, 0.06)], lace, seg=6)
    # il mondo, già finito, che aspetta
    ball("mondo", (1.9, -0.6, 5.7), 0.85, flat("3f9ae8", coat=0.7))
    for x, z, a, b in ((-0.25, 0.25, 0.4, 0.28), (0.35, -0.2, 0.32, 0.36), (-0.3, -0.45, 0.25, 0.16)):
        ball("terra", (1.9 + x, -0.6 - math.sqrt(0.85 ** 2 - x * x - z * z) + 0.03, 5.7 + z), (a, 0.08, b), flat("5ac85a"))
    clock((-1.95, -0.4, 5.6), 0.72, 5, 50)
    return view((0, 0, 3.2), 54)


def card_108():
    """Grumbabrax della Bocciofila: le preghiere le rispedisce al mittente. Timbrate, e di volo."""
    bocciodromo("tramonto", "3fa08a", "f0c070")
    yield
    with posed((-0.35, 0.2, 0), (0, -6, 0)):
        g = god("corallo", "3f58d8", "pera", "largo", right=(1.5, -1.5, 3.1, "aperta"), left=(-1.5, -0.9, 3.7, "presa", 1.1), mouth="urlo", beard="riccia", brow=-0.9, open_=0.6, look=(0.8, -1, 0.2), length=0.9)
        coppola(g.top(0, -0.22), 0.95, (0, 6, 0), "ffd23a")
        # il timbro, impugnato come una clava
        with posed((-1.5, -1.0, 4.2), (0, -6, 0)):
            tube("manico", [(0, 0, -0.7, 0.13), (0, 0, 0.55, 0.13)], flat(WOOD, coat=0.4), per=2, seg=12)
            lathe("timbro", [(0, 0.5), (0.62, 0.5), (0.7, 0.85), (0.7, 1.15), (0, 1.15)], flat("8a56d0", coat=0.4), seg=28)
            lathe("gomma", [(0, 1.15), (0.6, 1.15), (0.6, 1.32), (0, 1.32)], flat(RED), seg=28)
    for x, y, z, a, s in ((1.0, -2.0, 4.3, 24, 0.95), (2.1, -1.5, 5.4, 36, 0.8), (2.25, -2.0, 3.3, 14, 0.9), (2.5, -0.8, 6.5, 44, 0.6)):
        lettera((x, y, z), (0, -a, 0), s, True)
        with posed((x + 0.02, y - 0.16 * s, z), (0, -a, 0), s):
            tube("bollo", [(0.28 + math.cos(b * math.tau / 14) * 0.24, 0, 0.12 + math.sin(b * math.tau / 14) * 0.24, 0.045) for b in range(15)], flat(RED), per=2, seg=6)
            tube("bollo", [(0.12, 0, -0.04, 0.045), (0.44, 0, 0.28, 0.045)], flat(RED), per=2, seg=6)
    mucchio((-2.0, -2.1, 0), 0.9, 1.0, 14, 6, 0.5)
    boccia((0.9, -2.5, 0.36), 0.36, "3f7be0")
    boccia((1.8, -2.2, 0.36), 0.36, "ffd23a")
    return view((0, 0, 3.3), 52)


def card_109():
    """Zumgnac dalle Mille Preghiere: guarda i cantieri. Ogni tanto ne butta giù uno, per nostalgia."""
    cantiere("rosa", "c88a6a", crane=True, building=False)
    yield
    with posed((-1.05, -0.3, 0), (0, 0, 0)):
        g = god("lilla", "ffb02e", "tondo", right=(1.95, -1.1, 2.6, "punta"), left=(-1.4, -1.6, 1.5, "presa"), mouth="fischio", beard="nuvola", length=0.9, look=(-0.9, -1, 0.9), open_=0.6, brow=0.8, tash=True)
        coppola(g.top(0, -0.22), 0.95, color="3f58d8")
        bastone((-1.55, -1.75, 0), size=0.85)
    # il tempio nuovo che crolla a domino
    for i, (x, a, h) in enumerate(((1.35, 14, 4.6), (2.25, 24, 4.4), (3.2, 34, 4.2))):
        with posed((x, 0.3, 0.05), (0, a, 0)):
            colonna((0, 0, 0), h, 0.36, ("fff1e0", "ffe6c8", "fff1e0")[i])
    with posed((2.55, 0.1, 5.75), (0, 32, 0)):
        lathe("tetto", [(0, 0), (1.6, 0), (0, 0.95)], gold(0.4), seg=3)
        box("base", (2.6, 0.9, 0.28), flat("fff1e0"), (0, 0, -0.1), bevel=0.04)
    for x, z in ((1.0, 5.6), (0.8, 4.9), (2.0, 6.9)):
        box("coccio", (0.28, 0.24, 0.24), flat("fff1e0"), (x, -0.8, z), (z * 30, x * 50, 0), bevel=0.03)
    strokes((1.05, -1.5, 2.75), (30, 0, -30), 0.3, 0.65, "ffe04a")
    puff((1.6, -1.3, 0.35), 0.6, "f8e6d8")
    puff((2.5, -1.4, 0.4), 0.7, "f8e6d8", 4)
    with posed((1.4, -2.4, 0), (0, 0, 0), 0.9):
        piccione((0, 0, 0), -1, 1.0, hat=lambda p: elmetto((p[0], p[1], p[2] - 0.02), 0.3))
    return view((0, 0, 3.3), 52)


def card_110():
    """Plofodorso Ex Fulminatore: l'aureola è storta da quando ha rifatto la ruota."""
    prato_("giorno", "4fae7a", "a8e060")
    yield
    with posed((0, 0, 5.75), (0, 158, 0), 1.0):
        g = god("rosa", "3f8ad8", "normale", ((-1.35, -0.25, -0.35), (1.45, -0.3, -0.25)), right=(1.7, -0.7, 5.35, "aperta", 1.15), left=(-1.6, -0.7, 5.5, "aperta", 1.15), mouth="risata", beard="corta", open_=0.92, look=(0, -1, 0.2), brow=0.5, toga=1)
    with posed((1.55, -1.7, 2.15), (0, 0, 0)):
        halo((0, 0, 0), 0.62, (52, 34, 0), "ffdc3a", 0.17)
        for a, b in ((-0.5, 0.1), (0.4, -0.55)):
            strokes((a, 0, b), (200, 230), 0.35, 0.6)
    tube("scia", [(math.cos(math.radians(a)) * 3.0, 0.9, 3.1 + math.sin(math.radians(a)) * 3.0, 0.02 + 0.07 * i / 7) for i, a in enumerate(range(200, 95, -15))], flat(WHITE), seg=8)
    tube("scia", [(math.cos(math.radians(a)) * 3.0, 0.9, 3.1 + math.sin(math.radians(a)) * 3.0, 0.02 + 0.07 * i / 5) for i, a in enumerate(range(10, 80, 14))], flat(WHITE), seg=8)
    piccione((-2.2, -2.0, 0), 1, 0.95)
    piccione((2.3, -1.9, 0), -1, 0.85, "d8a88a")
    for x, y, c in ((-0.9, -2.8, "ffd23a"), (0.5, -2.9, WHITE), (1.3, -2.7, PINK)):
        for a in range(5):
            ball("petalo", (x + math.cos(a * 1.257) * 0.14, y, 0.35 + math.sin(a * 1.257) * 0.14), (0.1, 0.05, 0.1), flat(c))
        ball("fiore", (x, y - 0.05, 0.35), 0.08, flat("ff9a2e"))
        tube("gambo", [(x, y, 0, 0.03), (x, y, 0.25, 0.03)], flat(GREEN), per=2, seg=6)
    return view((0, 0, 3.3), 52)


def card_111():
    """Rilamino il Dimenticato: vince sempre a bocce. La boccia ha le ali, ma è un caso."""
    bocciodromo("viola", "ffb02e", "e8c8a8")
    yield
    with posed((-0.95, 0.2, 0)):
        g = god("menta", "e2486a", "tondo", right=(1.8, -1.6, 2.2, "punta"), left=(-1.55, -1.3, 1.9, "presa"), mouth="fischio", beard="treccia", mane="fff1d2", length=1.1, look=(-0.8, -1, 0.8), open_=0.6, brow=0.7)
        aureola(g, (12, 8, 0))
    # la boccia miracolata
    with posed((1.55, -1.7, 4.1), (0, -12, 0)):
        boccia((0, 0, 0), 0.62, "3f7be0")
        for q in (-1, 1):
            for i in range(3):
                tube("ala", [(q * 0.5, 0.1, 0.1 - i * 0.12, 0.16), (q * (1.05 - i * 0.12), 0.1, 0.55 - i * 0.28, 0.14), (q * (1.45 - i * 0.22), 0.1, 0.75 - i * 0.36, 0.03)], flat(WHITE), seg=10)
        halo((0, 0, 0.95), 0.34, (14, 0, 0), "ffe45a", 0.1)
    tube("magia", [(0.85, -1.9, 2.45, 0.04), (1.2, -1.9, 2.8, 0.05), (1.45, -1.8, 3.3, 0.04)], flat("ffe04a", glow=1), seg=6)
    for x, z, s in ((0.6, 3.3, 0.16), (2.3, 3.2, 0.2), (0.8, 5.2, 0.16), (2.4, 5.4, 0.18)):
        for a in (0, 90):
            tube("scintilla", [(x - s * math.cos(math.radians(a)), -1.8, z - s * math.sin(math.radians(a)), 0.02), (x, -1.8, z, 0.07), (x + s * math.cos(math.radians(a)), -1.8, z + s * math.sin(math.radians(a)), 0.02)], flat("fff06a", glow=1), seg=6)
    boccia((1.7, -2.4, 0.2), 0.2, WHITE, False)
    boccia((1.1, -1.9, 0.36), 0.36, RED)
    boccia((2.35, -1.8, 0.36), 0.36, RED)
    with posed((-1.95, -2.3, 0), (0, 0, 0), 1.1):
        piccione((0, 0, 0), 1, 1.0, hat=lambda p: coppola((p[0], p[1], p[2] - 0.02), 0.28, color=RED))
    return view((0, 0, 3.1), 52)


def card_112():
    """Blagazilla dalle Mille Preghiere: ha un tempio in testa, in multiproprietà con una gallina."""
    olimpo("oro", cols=((-3.6, 5.5), (3.6, 5.5)), temple=False)
    yield
    with posed((0, 0.1, 0)):
        g = god("terra", "3fa89a", "basso", "piedi", right=(1.7, -1.4, 2.7, "aperta"), left=(-1.7, -1.4, 2.7, "aperta"), mouth="muso", beard="riccia", mane="fff6e6", length=0.8, brow=-0.5, look=(0, -1, 1.0), open_=0.85, hs=1.05)
        p = g.top(0, -0.12)
        with posed((p.x, p.y, p.z), (0, -3, 0)):
            box("base", (3.0, 1.6, 0.25), flat("fff1e0"), (0, 0, 0.1), bevel=0.05)
            for x in (-1.25, 0.0, 1.25):
                colonna((x, -0.45, 0.22), 1.85, 0.17, "fff6ea")
            box("architrave", (3.1, 1.6, 0.25), flat("fff1e0"), (0, 0, 2.2), bevel=0.05)
            for q in (-1, 1):
                box("falda", (1.95, 1.75, 0.22), flat(RED), (q * 0.82, 0, 2.85), (0, q * 28, 0), bevel=0.04)
            ball("sole", (0, -0.75, 2.62), 0.24, gold())
            with posed((-0.62, -0.75, 0.24), (0, 0, 0), 0.92):
                gallina((0, 0, 0), 1)
            for x in (0.45, 0.7, 0.9):
                ball("uovo", (x, -0.8, 0.42), (0.15, 0.15, 0.2), flat("fff1d2", coat=0.4))
            for i in range(9):
                tube("paglia", [(0.3 + i * 0.09, -0.85, 0.24, 0.03), (0.35 + i * 0.1, -1.0, 0.38, 0.02)], flat("f0c040"), per=2, seg=6)
    ball("piuma", (2.3, -1.2, 4.6), (0.3, 0.05, 0.1), flat(WHITE))
    ball("piuma", (-2.3, -1.2, 5.3), (0.28, 0.05, 0.1), flat(WHITE))
    gallina((2.0, -2.1, 0), -1, 0.75, "ffd0a0")
    return view((0, 0, 3.5), 50)


def card_113():
    """Gruzilla il Dimenticato: ha chiesto l'aumento. Gli ha risposto un tuono. Il suo."""
    ufficio("d8485a", "f0d0a0", win=(-2.7, 2.7), lit=0)
    yield
    with posed((0, 0.1, 0)):
        g = god("perla", "8a56d0", "normale", right=(1.7, -1.1, 3.2, "aperta"), left=(-1.7, -1.1, 3.2, "aperta"), mouth="oh", beard="corta", mane="4a4458", hair=None, brow=1.0, open_=0.98, look=(0, -1, 0.7))
        # i capelli dritti e il fumo
        for i in range(9):
            a = math.radians(20 + i * 17.5)
            d = V((math.cos(a), 0, math.sin(a)))
            q = g.c + V((d.x * g.r.x, 0, d.z * g.r.z)) * 0.9
            tube("capello", [(*q, 0.16), (*(q + d * 0.5 + V((0.08 * (-1) ** i, 0, 0))), 0.1), (*(q + d * 0.95), 0.01)], flat("4a4458"), seg=8)
    fulmine((0.55, -0.9, 6.55), (0, 14, 0), 1.1, "fff04a")
    with posed((0, 0.6, 7.4)):
        for x, r in ((-1.5, 0.75), (-0.5, 1.0), (0.7, 1.05), (1.6, 0.75)):
            ball("nembo", (x, 0, 0.35), r, flat("6a6a9a"))
    for x, z in ((-1.35, 1.0), (1.3, 0.8)):
        ball("fuliggine", (x * 0.6, -1.0, z), (0.22, 0.05, 0.17), flat("4a4458"))
    puff((-2.0, -1.0, 4.9), 0.5, "8a86a0")
    puff((2.1, -1.0, 4.7), 0.45, "8a86a0", 4)
    salvadanaio((1.95, -2.2, 0), 0.8, -14)
    lathe("moneta", [(0, 0), (0.3, 0), (0.3, 0.08), (0, 0.08)], gold(), (-1.8, -2.3, 0.32), (80, 0, 0), seg=24)
    return view((0, 0, 3.9), 50)


def card_114():
    """Mornepone il Dimenticato: porta il berretto da notte anche di giorno. Va d'accordo con tutto."""
    spiaggia("giorno", "2fa8d8", "ffe08a")
    yield
    with posed((-0.2, 0, 0.35), (0, 0, 0), 1.0):
        g = god("notte", "ffd23a", "tondo", "largo", right=(1.95, -1.2, 2.6, "aperta"), left=(-1.95, -1.1, 2.6, "aperta"), mouth="riso", beard="nuvola", length=0.8, open_=0.16, brow=0.4, toga=None, look=(0, -1, 0))
        p = g.top(0, -0.1)
        # un berretto lunghissimo, che finisce in mare come lenza
        rows = [(p.x, p.y, p.z, 1.0), (p.x + 0.15, p.y, p.z + 0.7, 0.78), (p.x + 0.75, p.y - 0.1, p.z + 1.3, 0.56), (p.x + 1.6, p.y - 0.3, p.z + 1.05, 0.42), (p.x + 2.15, p.y - 0.5, p.z + 0.1, 0.32), (p.x + 2.3, p.y - 0.6, p.z - 1.2, 0.24), (p.x + 2.2, p.y - 0.7, p.z - 2.2, 0.14)]
        o = tube("berretto", rows, skin("berretto", 0.1), seg=24)
        k.paint(o.data, lambda q, n: rgb("ffd23a") if math.sin((q.x - p.x) * 3.2 + (q.z - p.z) * (4.2 if q.x < p.x + 1.7 else -4.2)) > 0.45 else rgb("7a4ac8"))
        tube("orlo", [(p.x + math.cos(a * math.tau / 20) * 0.95, p.y + math.sin(a * math.tau / 20) * 0.92, p.z - 0.05, 0.2) for a in range(21)], gold(0.4), per=2, seg=12)
        ball("pompon", (p.x + 2.2, p.y - 0.7, p.z - 2.45), 0.36, flat("ffd23a"))
        # ciambella salvagente
        o = tube("salvagente", [(math.cos(a * math.tau / 24) * 1.75, math.sin(a * math.tau / 24) * 1.35, 1.05, 0.4) for a in range(25)], skin("salvagente", 0.6), per=4, seg=16)
        k.paint(o.data, lambda q, n: rgb(WHITE) if math.sin(math.atan2(q.y, q.x) * 5) > 0.5 else rgb("ff5a4a"))
    zeds((-1.7, -0.8, 5.6), 1.1)
    boccia((-2.1, -2.2, 0.4), 0.4, "4fd08a")
    piccione((1.9, -2.3, 0), -1, 0.9)
    return view((0, 0, 3.3), 52)


def card_115():
    """Cicmbaffo dell'Olimpo in Affitto: una volta divideva i continenti. Ora il conto, al centesimo."""
    bar("3f7a9a", "2a4a6a", floor="f0c090")
    yield
    with posed((0, 0.5, 0.75)):
        g = god("brace", "3fae7a", "armadio", None, right=(1.75, -2.1, 1.95, "presa", 1.1), left=(-1.5, -2.2, 1.35, "aperta", 1.1), mouth="muso", beard="punta", length=0.8, brow=-1.0, open_=0.55, look=(0.15, -1, -0.8), specs=True)
        alloro(g.top(0, -0.2), 0.95)
    tavolo((0, -1.6, 0), 2.7, 1.55, "e2a04a")
    # la moneta gigante nella morsa, segata a metà
    lathe("moneta", [(0, 0), (0.78, 0), (0.78, 0.2), (0, 0.2)], gold(1.0), (0.15, -2.3, 2.25), (90, 0, 0), seg=40)
    tube("orlo", [(0.15 + math.cos(a * math.tau / 24) * 0.62, -2.52, 2.25 + math.sin(a * math.tau / 24) * 0.62, 0.05) for a in range(25)], flat("d8901e"), per=2, seg=6)
    box("morsa", (0.9, 0.7, 0.35), flat("5a5a8a", coat=0.4), (0.15, -2.25, 1.65), bevel=0.06)
    with posed((0.2, -2.4, 2.72), (0, -10, 0)):
        box("lama", (2.5, 0.06, 0.34), flat("e6ecfa", coat=0.9), (0.15, 0, 0), bevel=0.01)
        for i in range(12):
            lathe("dente", [(0, -0.16), (0.09, 0), (0, 0)], flat("e6ecfa"), (-1.0 + i * 0.2, 0, -0.16), seg=6)
        block("impugnatura", (1.6, 0, 0.05), (0.3, 0.14, 0.4), flat(RED, coat=0.4), n=3)
    for x, z in ((-0.35, 2.75), (0.5, 2.6), (-0.6, 2.35)):
        ball("scintilla", (x, -2.65, z), 0.07, flat("fff06a", glow=1))
    mug((-1.75, -2.3, 1.55), size=0.62, color="ffd23a")
    mug((2.05, -1.9, 1.55), size=0.62, color="ff8ab8")
    with posed((-2.0, -0.6, 1.55), (0, 0, 0), 0.95):
        piccione((0, 0, 0), 1, 1.0, "9aa6c4")
    return view((0, 0, 3.2), 50)


def card_116():
    """Sgraccomino della Panchina: i piccioni dell'Olimpo lo adorano. Li chiama tutti per nome."""
    olimpo("alba", cols=((-3.6, 5.5), (3.6, 5.5)), temple=True)
    yield
    with posed((0, 0.6, 0), (0, 0, 0), 1.0):
        with posed((0, 0, 0.55)):
            box("base", (4.4, 2.0, 0.6), flat("fff1e0"), (0, 0, -0.25), bevel=0.08)
            panchina((0, 0.4, 0), 3.8, GOLD, 0.95)
        with seduto("tondo", 1.5, y=-0.3):
            g = god("avorio", "3f58d8", "tondo", "seduto", (1.75, -1.0, 2.6, "aperta"), (-1.75, -1.0, 2.6, "aperta"), "risata", beard="riccia", length=0.8, open_=0.5, look=(0, -1, 0), brow=0.5)
    # una raggiera di piccioni
    c = (0, 0.6, 5.2)
    hues = ("9aa6c4", "d8a88a", "f0f0ff", "8ac0b0")
    for i, a in enumerate((28, 58, 90, 122, 152)):
        q = math.radians(a)
        piccione((math.cos(q) * 2.35, 0.3, 4.3 + math.sin(q) * 2.1), -1 if a < 90 else 1, 0.72, hues[i % 4], fly=True)
    for x, y, f, s, h in ((-2.4, -1.6, 1, 0.9, 0), (2.4, -1.6, -1, 0.9, 1), (-1.5, -2.6, 1, 0.95, 2), (1.5, -2.6, -1, 0.95, 3), (0.0, -3.0, 1, 0.95, 0)):
        piccione((x, y, 0), f, s, hues[h], peck=abs(x) < 1.0)
    piccione((1.85, -0.75, 3.55), -1, 0.62, "f0f0ff")
    piccione((-1.85, -0.75, 3.55), 1, 0.62, "d8a88a")
    return view((0, 0, 3.5), 48)


def card_117():
    """Zumnebrax del Cantiere: con la corona d'alloro ci fa il sugo. Nella betoniera."""
    cantiere("menta", "e0a068")
    yield
    with posed((-1.1, 0.2, 0)):
        g = god("pesca", "e2563a", "tondo", right=(1.5, -1.8, 3.5, "presa"), left=(-1.6, -1.6, 2.6, "presa"), mouth="riso", beard="corta", open_=0.55, look=(0.9, -1, -0.2), brow=0.2)
        elmetto(g.top(0, -0.3), 1.08)
    # la betoniera col sugo
    with posed((1.45, -1.0, 0), (0, 0, 0), 1.0):
        for q in (-1, 1):
            tube("gamba", [(q * 0.95, 0, 0, 0.1), (q * 0.55, 0, 1.4, 0.1)], flat("3a4a8a", coat=0.4), per=2)
        with posed((0, 0, 1.75), (18, -12, 0)):
            lathe("tamburo", [(0, -1.0), (0.6, -0.95), (1.1, -0.3), (1.1, 0.25), (0.8, 0.95), (0.68, 0.95), (0.7, 0.6), (0, 0.6)], flat("ffb91e", coat=0.5))
            lathe("sugo", [(0, 0.62), (0.72, 0.62), (0.74, 0.78), (0, 0.84)], flat("e8321e", coat=0.7))
            tube("fascia", [(math.cos(a * math.tau / 24) * 1.12, math.sin(a * math.tau / 24) * 1.12, 0, 0.09) for a in range(25)], flat("d8781e"), per=2, seg=8)
            for x, y in ((-0.3, -0.2), (0.25, 0.1), (0.1, -0.4)):
                ball("bolla", (x, y, 0.85), 0.15, flat("ff5a3a", coat=0.8))
    # la corona che gocciola, tenuta sopra
    alloro((0.55, -2.25, 4.05), 0.68, (62, 0, 0), "4fae4a")
    drops(((0.85, -2.0, 3.35), (1.2, -2.0, 3.55)), 1.0, "ff4a2a")
    tube("cucchiaio", [(-2.7, -1.75, 2.3, 0.09), (-2.75, -1.75, 4.2, 0.09)], flat(WOOD), per=2)
    ball("cucchiaio", (-2.75, -1.75, 4.45), (0.28, 0.12, 0.36), flat(WOOD))
    steam((1.6, -1.0, 3.3), 1.2, 2)
    for x, y in ((0.2, -2.7), (0.75, -2.9), (2.6, -2.4)):
        ball("pomodoro", (x, y, 0.3), (0.34, 0.34, 0.29), flat(RED, coat=0.7))
        for a in range(5):
            ball("picciolo", (x + math.cos(a * 1.257) * 0.11, y - 0.05 + math.sin(a * 1.257) * 0.11, 0.58), (0.11, 0.08, 0.05), flat(GREEN))
    piccione((-2.3, -2.4, 0), 1, 0.9, hat=lambda p: toque((p[0], p[1], p[2] - 0.05), 0.3))
    return view((0, 0, 3.2), 52)


def card_118():
    """Bumbaffo dalle Mille Preghiere: in pensione prima dei tremila anni. L'unico. Si festeggia."""
    olimpo("notte", cols=((-3.6, 5.5), (3.6, 5.5)), temple=False, stars=40)
    yield
    with posed((0, 0.3, 0), (0, 5, 0)):
        g = god("rosa", "ffb02e", "lungo", "salto", right=(1.6, -0.8, 5.2, "aperta"), left=(-1.6, -0.8, 5.0, "aperta"), mouth="risata", beard="corta", mane="ff9a3a", open_=0.7, brow=0.5, hs=1.1)
        p = g.top(0, -0.1)
        lathe("cappellino", [(0, 0), (0.6, 0), (0, 1.35)], flat("4fd08a"), p, (0, -8, 0), seg=28)
        ball("pompon", V(p) + V((-0.19, 0, 1.35)), 0.2, flat("ffe04a"))
        for i, z in enumerate((0.25, 0.6, 0.92)):
            r = 0.6 * (1 - z / 1.35) + 0.03
            tube("striscia", [(p.x - z * 0.14 + math.cos(a * math.tau / 16) * r, p.y + math.sin(a * math.tau / 16) * r, p.z + z, 0.05) for a in range(17)], flat(PINK), per=2, seg=6)
    # la torta, coi suoi anni
    with posed((0, -2.0, 0)):
        lathe("torta", [(0, 0), (1.75, 0), (1.75, 0.8), (0, 0.8)], flat("ff9ab8", coat=0.2), seg=40)
        lathe("torta", [(0, 0.8), (1.2, 0.8), (1.2, 1.4), (0, 1.4)], flat("fff1d2", coat=0.2), seg=40)
        for i in range(14):
            a = math.pi + i * math.pi / 13
            ball("panna", (math.cos(a) * 1.68, math.sin(a) * 1.68, 0.82), 0.2, flat(WHITE))
        digits((0, -1.88, 0.4), "2999", 0.62, "8a3ac8", 0)
        for x in (-0.8, -0.27, 0.27, 0.8):
            tube("candelina", [(x, -0.5, 1.4, 0.07), (x, -0.5, 1.85, 0.07)], flat("4ac0ff"), per=2, seg=8)
            flame((x, -0.5, 1.95), size=0.22)
    rng = random.Random(8)
    for i in range(44):
        x = rng.uniform(-2.9, 2.9)
        box("coriandolo", (0.17, 0.04, 0.17), flat((RED, "ffd23a", "4fd08a", "4ac0ff", PINK)[i % 5]), (x, rng.uniform(-1.8, 1) if abs(x) > 1.3 else 1.2, rng.uniform(2.4, 7.9)), (rng.uniform(0, 90), rng.uniform(0, 90), 0), bevel=0.005)
    piccione((-2.3, -2.6, 0), 1, 0.9, hat=lambda p: lathe("cono", [(0, 0), (0.17, 0), (0, 0.42)], flat("ffd23a"), p, seg=16))
    piccione((2.3, -2.6, 0), -1, 0.9, "d8a88a", hat=lambda p: lathe("cono", [(0, 0), (0.17, 0), (0, 0.42)], flat("4ac0ff"), p, seg=16))
    return view((0, 0, 3.7), 48)


def card_119():
    """Bulamino della Pensione Minima: ha inventato il lunedì. Non si è mai scusato."""
    monolocale("4a68b8", "5878c8", window=None, damp=False, floor="4a3a6a", bulb_=False)
    # sette giorni: sei col sole, il primo con la nuvola nera
    box("calendario", (6.4, 0.3, 1.5), flat("fff1d2"), (0, 4.6, 7.3), bevel=0.05)
    for i in range(7):
        x = -2.7 + i * 0.9
        box("giorno", (0.78, 0.34, 1.1), flat("6a6a90" if i == 0 else "9ae0ff"), (x, 4.55, 7.25), bevel=0.03)
        if i:
            ball("sole", (x, 4.3, 7.3), 0.26, flat("ffc82e"))
        else:
            for d, r in ((-0.15, 0.17), (0.02, 0.22), (0.18, 0.16)):
                ball("nembo", (x + d, 4.25, 7.35), r, flat("3a3450"))
    yield
    poltrona((0, 0.5, 0), "e2486a", 1.35, seat=0.85)
    with seduto("tondo", 1.15, y=-0.2):
        g = god("ulivo", "ffb02e", "tondo", "seduto", (1.5, -1.5, 1.8, "presa"), (-1.5, -1.5, 1.8, "presa"), "riso", beard="punta", length=0.9, open_=0.35, brow=-1.0, look=(0.4, -1, 0))
        crown(g.top(0, -0.05), size=0.95)
    # il suo capolavoro al guinzaglio: una sveglia che urla
    with posed((1.75, -2.1, 0), (0, 0, 0), 1.0):
        clock((0, 0, 1.0), 0.78, 6, 0, frame="ff5a3a")
        for q in (-1, 1):
            ball("campana", (q * 0.45, 0.05, 1.85), (0.34, 0.26, 0.26), gold())
            tube("zampa", [(q * 0.4, 0, 0.4, 0.1), (q * 0.6, -0.05, 0.05, 0.1)], flat("ff5a3a"), per=2)
        strokes((0, -0.1, 1.2), (20, 45, 135, 160), 1.15, 1.55, "ffe04a")
    with posed((-1.9, -2.2, 0), (0, 0, 0), 1.0):
        gatto((0, 0, 0), 0.9, "4a4a6a", sleep=False)
    return view((0, 0, 3.4), 50)


def card_120():
    """Ribizilla dell'Olimpo in Affitto: quando starnutisce nasce una stella. Quando tossisce, via tutti."""
    cielo("2a1f6a", 90, clouds=())
    for x, z, r, c in ((-3.3, 11.6, 2.4, "5a3aa8"), (3.6, 2.6, 2.6, "7a3a98"), (-3.8, 3.4, 1.9, "3a4ab8")):
        ball("nebulosa", (x, 20, z), (r * 1.3, 0.4, r), flat(c, glow=1))
    pianeta((-3.2, 12, 9.6), 0.9, "4fd0b0")
    yield
    with posed((-0.75, 0.3, -0.1), (0, 12, 0), 1.08):
        g = god("celeste", "e2407a", "normale", "corsa", right=(1.0, -1.7, 2.45, "presa"), left=(-1.7, -0.8, 3.0, "aperta"), mouth="urlo", beard="nuvola", length=0.9, open_="dorme", brow=-0.9, nose=1.5, hs=1.12)
        raggi(g, 11, 1.0)
    # lo starnuto: una scia di polvere e la stella neonata
    rng = random.Random(3)
    a, b = V((0.35, -1.9, 3.75)), V((1.95, -2.2, 5.6))
    for i in range(26):
        t = i / 25
        p = a.lerp(b, t) + V((rng.uniform(-1, 1), 0, rng.uniform(-1, 1))) * 0.42 * t
        ball("polvere", p, 0.05 + 0.13 * rng.random() * (0.4 + t), flat(("fff6a0", "ff9ab8", "8ae8ff", "ffffff")[i % 4], glow=1))
    pts = []
    for i in range(10):
        q, r = math.radians(90 + i * 36), (1.05 if i % 2 == 0 else 0.55)
        pts.append((math.cos(q) * r, math.sin(q) * r))
    c = V((1.85, -2.0, 5.85))
    star = flat("ffe03a", coat=0.6)
    ball("stella", c, (0.68, 0.34, 0.68), star)
    for i in range(5):
        q = math.radians(90 + i * 72)
        d = V((math.cos(q), 0, math.sin(q)))
        tube("punta", [(*(c + d * 0.2), 0.46), (*(c + d * 0.7), 0.3), (*(c + d * 1.12), 0.06)], star, seg=16)
    for q in (-1, 1):
        ball("occhio", c + V((q * 0.24, -0.42, 0.1)), (0.17, 0.1, 0.22), flat(WHITE, coat=0.6))
        ball("pupilla", c + V((q * 0.22, -0.52, 0.08)), (0.09, 0.05, 0.13), flat(INK))
        ball("guancia", c + V((q * 0.42, -0.38, -0.14)), (0.12, 0.06, 0.08), flat("ff8a6a"))
    ball("ciuccio", c + V((0, -0.5, -0.2)), (0.17, 0.1, 0.13), flat("4ac0ff", coat=0.6))
    tube("anello", [(c.x + math.cos(a_ * math.tau / 12) * 0.11, c.y - 0.62, c.z - 0.22 + math.sin(a_ * math.tau / 12) * 0.11, 0.035) for a_ in range(13)], flat(WHITE), per=2, seg=6)
    strokes(tuple(c), (0, 36, 108, 144, 180, 324), 1.25, 1.65, "fff6a0")
    # il fazzoletto, inutile
    ribbon([(0.85, -2.0, 2.6), (0.88, -2.12, 2.1), (0.9, -2.1, 1.6), (0.94, -2.12, 1.15)], 0.75, "fff6ea", "fazzoletto")
    for x, z, s in ((-2.5, 6.4, 0.9), (0.2, -0.2, 1.2), (-1.9, -0.3, 1.2), (2.0, -0.3, 1.1)):
        cloud((x, 0.8 if z < 1 else 2.0, z), s, "b8a8f0")
    return view((0, 0, 3.4), 48)


if __name__ == "__main__":
    k.draw_cards("DIV", globals())
