"""Le illustrazioni del set Nobili al Verde (#228): conti, duchesse e maggiordomi senza un soldo, di marmo.

    uv run --no-project --with pillow blender/cards/make.py NOB <cartella> 51 97 113

I numeri sono quelli stampati sulle carte (da 1 a 120). Ogni luogo ha il pavimento a z = 0 e il
protagonista verso (0, 0, 0), che guarda -Y. La scena segue il titolo della carta: "Terzo in Linea" sta
sempre in qualche fila, "del Monte dei Pegni" ha qualcosa da impegnare. Le 105-120 seguono la frase buffa
dell'Album (`CARD_QUIP_NOB_*`). Le scritte non ci sono mai, solo cifre e segni; gli stemmi sono inventati.

Il marmo sbianca la pelle: qui i colori restano più vivi (`skin`) e gli sfondi sono scuri o saturi.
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
from ink_kit import V, ball, box, empty, flat, lathe, tube  # noqa: E402
from monsters import INK, posed  # noqa: E402
from props import notes, umbrella, zeds  # noqa: E402
from set_olt import FEET, candle, cielo, clock, cobweb, digits, envelope, nightcap, rays, ribbon, room, sparks, strokes, suitcase  # noqa: E402
from set_par import MOUTHS, beast, block, cloud, drops, flame, heart, puff, view, waves, wheel, wind  # noqa: E402

WHITE, CREMA, GOLD, RED, WOOD, STEEL = "fffaf0", "fff0d2", "f7c23a", "e2382e", "a8643c", "c4cad8"
CARTONE = "d8a468"

# i cinque colori del set (SPEC §7.1), più accesi, e quelli per variare: chiaro e scuro
monsters.COLORS.update({
    "porpora": ("c85ab4", "66246e"), "cipria": ("ffcfc8", "c87a90"), "orospento": ("f0cc62", "a8702c"), "reale": ("6a8cf0", "2c3a9c"), "granata": ("e85a62", "86203e"),
    "avorio": ("fff2dc", "c49a94"), "menta": ("a0eacb", "3c9080"), "lilla": ("d0b4ff", "7450bc"), "pesca": ("ffb98a", "c45c58"), "cielo": ("a4dcff", "4478c4"),
    "salvia": ("b8d89a", "5c8a5c"), "ruggine": ("f08a50", "98402c"), "ardesia": ("9aa0c8", "444a80"),
})

_skin = k.skin


def skin(name, coat=0.0, line=None):
    """Il marmo del kit, ma meno sbiancato: a questa scala i colori devono staccare."""
    m = _skin(name, coat, line)
    if k.STYLE == "marmo":
        for n in m.node_tree.nodes:
            if n.type == "HUE_SAT":
                n.inputs["Saturation"].default_value = 1.08
            elif n.type == "MIX" and abs(n.inputs[0].default_value - 0.46) < 0.01 and not n.inputs[0].is_linked:
                n.inputs[0].default_value = 0.12
    return m


k.skin = skin


def oro(coat=0.85):
    return flat(GOLD, coat=coat)


# ---------------------------------------------------------------- la nobiltà

HEADS = {  # mezze misure della testa, squadratura, stretta in cima
    "conte": ((0.98, 0.92, 1.12), 2.3, 0.1), "gatto": ((1.15, 0.95, 0.95), 2.3, 0.05), "rana": ((1.32, 0.98, 0.78), 2.3, 0.1), "gufo": ((1.12, 0.95, 1.05), 2.5, 0.0),
    "topo": ((1.0, 0.95, 0.98), 2.1, 0.15), "cane": ((0.98, 0.95, 1.05), 2.4, 0.05), "caprone": ((0.92, 0.9, 1.12), 2.4, -0.12), "maiale": ((1.18, 1.0, 1.0), 2.3, 0.05),
}
SKIN = {"conte": "avorio", "gatto": "lilla", "rana": "salvia", "gufo": "ruggine", "topo": "ardesia", "cane": "pesca", "caprone": "cielo", "maiale": "cipria"}
LEGS = {**FEET, "inchino": ((-0.55, -0.7, 0.14), (0.5, 0.6, 0.14)), "danza": ((-0.2, -0.2, 0.14), (1.0, -0.1, 0.75)), "appeso": ((-0.35, 0.0, 0.0), (0.4, -0.15, -0.15)), "marcia": ((-0.4, -1.0, 0.7), (0.4, 0.1, 0.14))}


def nobile(kind="conte", color=None, coat="4a5ad8", trim=GOLD, vest=WHITE, right=None, left=None, legs="piedi", mouth="riso", eyes=2, L=0.8, tw=0.8, th=0.85, hs=1.0,
           gown=None, motif=None, pants="fff0d8", socks=WHITE, shoes="2c2442", more=(), jabot=True, lean=0.0, nose=True, brows=None, browc=None, baffi=None, monocolo=0,
           neo=False, blush=True, gloves=None, buttons=True, bare=False, flare=True, hand=0.95, wig=None, wigc="fff4e4", **kw):
    """Un nobile: testone, marsina coi bordi d'oro, sbuffo di pizzo. right e left: (x, y, z, tipo) valgono per
    chi guarda. gown: il colore della gonna a campana (motif: "righe", "pois", "toppe"); bare: niente giacca;
    brows: "su", "giu", "triste"; baffi: "su", "giu", "punta"; monocolo: 1 a destra, -1 a sinistra."""
    color = color or SKIN[kind]
    size, sq, tap = HEADS[kind]
    hr = V(size) * hs
    z0 = L + 2 * th
    hc = V((lean, -0.12, z0 + hr.z * 0.84))
    parts = [(hc, tuple(hr), (0, 0, 0), 4, sq, tap), ((lean * 0.3, 0, L + th), (tw, 0.6 * tw + 0.1, th * 1.06), (0, 0, 0), 4, 3, 0.18)]
    tubes = [[(lean * 0.3, 0, z0 - 0.25, 0.3 * hs), (lean, -0.02, hc.z - 0.3, 0.34 * hs)]]
    q = lambda x, y, z: hc + V((x * hr.x, y * hr.y, z * hr.z))  # noqa: E731
    t = lambda *pts: tubes.append([(*q(*p[:3]), p[3] * hs) for p in pts])  # noqa: E731
    er, ex, ez = 0.35 * hs, 0.4, 0.12
    mz = hc.z - hr.z * 0.5
    if kind == "conte":
        if nose:
            t((0, -0.85, 0.12, 0.14), (0, -1.32, -0.06, 0.19), (0, -1.36, -0.18, 0.2))
        for s in (-1, 1):
            parts.append((q(s * 1.0, 0.1, -0.05), (0.16 * hs, 0.14 * hs, 0.26 * hs)))
    elif kind == "gatto":
        for s in (-1, 1):
            t((s * 0.55, 0, 0.6, 0.36), (s * 0.72, 0, 1.1, 0.22), (s * 0.82, -0.05, 1.5, 0.03))
            parts.append((q(s * 0.2, -0.88, -0.36), (0.3 * hs, 0.26 * hs, 0.22 * hs)))
        mz = hc.z - hr.z * 0.58
    elif kind == "rana":
        ex, ez = 0.52, 0.92
        er = 0.4 * hs
        for s in (-1, 1):
            parts.append((q(s * 0.52, -0.3, 0.82), 0.46 * hs))
        mz = hc.z - hr.z * 0.22
    elif kind == "gufo":
        er, ex = 0.43 * hs, 0.41
        for s in (-1, 1):
            t((s * 0.5, 0, 0.7, 0.32), (s * 0.85, 0, 1.15, 0.18), (s * 1.15, 0, 1.4, 0.03))
        mz = hc.z - hr.z * 0.6
    elif kind == "topo":
        for s in (-1, 1):
            parts.append((q(s * 1.0, 0.15, 0.85), (0.56 * hs, 0.16 * hs, 0.56 * hs)))
        t((0, -0.6, -0.2, 0.42), (0, -1.25, -0.24, 0.26), (0, -1.5, -0.2, 0.12))
        mz = hc.z - hr.z * 0.62
    elif kind == "cane":
        for s in (-1, 1):
            t((s * 0.8, 0.1, 0.6, 0.26), (s * 1.22, 0.05, 0.2, 0.3), (s * 1.3, 0, -0.5, 0.28), (s * 1.22, -0.05, -0.85, 0.14))
        t((0, -0.6, -0.28, 0.46), (0, -1.3, -0.32, 0.36))
        ez = 0.2
        mz = hc.z - hr.z * 0.5
    elif kind == "caprone":
        for s in (-1, 1):
            t((s * 0.85, 0.1, 0.25, 0.18), (s * 1.3, 0.05, 0.18, 0.17), (s * 1.65, 0, -0.05, 0.03))
        parts.append((q(0, -0.55, -0.45), (0.52 * hs, 0.5 * hs, 0.42 * hs)))
        t((0, -0.6, -0.8, 0.3), (0, -0.7, -1.2, 0.18), (0.04, -0.85, -1.55, 0.02))
        ez = 0.22
        mz = hc.z - hr.z * 0.55
    elif kind == "maiale":
        for s in (-1, 1):
            t((s * 0.6, 0, 0.65, 0.3), (s * 0.95, -0.15, 0.95, 0.22), (s * 1.12, -0.4, 0.62, 0.04))
        parts.append((q(0, -0.98, -0.12), (0.38 * hs, 0.26 * hs, 0.28 * hs), (0, 0, 0), 4, 3))
        mz = hc.z - hr.z * 0.6
    feet = LEGS[legs] if isinstance(legs, str) else legs or ()
    if gown:
        feet = ()
        parts.append(((0, 0.05, z0 * 0.36), (tw * 1.75, tw * 1.35, z0 * 0.38), (0, 0, 0), 4, 2.7, 0.62))
    for s, f in zip((-1, 1), feet):
        f = V(f)
        hip = V((s * tw * 0.42, 0, L + 0.12))
        knee = V((f.x, f.y * 0.9, L + 0.2)) if legs == "seduto" else (hip + f) / 2 + V((s * 0.06, -0.12, 0.05))
        tubes.append([(*hip, 0.27), (*knee, 0.19), (*(f + V((0, 0.1, 0.05))), 0.15)])
        parts.append((f + V((0, -0.14, 0.0)), (0.26, 0.44, 0.19)))
    if coat and flare and not gown and not bare and legs not in ("seduto", "steso"):
        parts.append(((lean * 0.2, 0.1, L + 0.12), (tw * 1.18, 0.62 * tw, 0.5), (0, 0, 0), 4, 3, 0.35))
    hands = [(p[:3], p[3], (lean * 0.3 + s * tw * 0.72, -0.05, z0 - 0.34), *(p[4:] or (hand,))) for s, p in ((1, right), (-1, left)) if p]
    hands += [(p[:3], p[3], ((1 if p[0] > 0 else -1) * tw * 0.72, -0.05, z0 - 0.7), hand) for p in more]
    spots_ = {2: ((-ex, ez, 1), (ex, ez, 1)), "storti": ((-ex, ez, 0.78), (ex, ez + 0.06, 1.2)), 1: ((0, 0.25, 1.5),)}[eyes]
    eye_list = [(hc.x + u * hr.x, hc.z + v * hr.z, er * w) for u, v, w in spots_]
    if kind == "rana":
        eye_list = [(hc.x + u * hr.x, hc.y - 0.55 * hr.y, hc.z + v * hr.z, er * w, kw.get("open_", 0.85)) for u, v, w in spots_]
    pts = [V(h[0]) for h in hands]
    tz = L + th

    def cloth(p, n):
        d = p - hc
        if (d.x / hr.x) ** 2 + (d.y / hr.y) ** 2 + (d.z / hr.z) ** 2 < 1.35 or p.z > z0 + 0.25 and min([9] + [(p - h).length for h in pts]) > 1.0:
            if kind == "topo" and abs(d.x) > 0.78 * hr.x and d.z > 0.45 * hr.z and n.y < -0.5:
                return "ffb0b8"
            if kind == "gufo" and (abs(abs(d.x) - ex * hr.x) / 0.6) ** 2 + ((d.z - ez * hr.z) / 0.62) ** 2 < hs * hs and n.y < 0:
                return "ffe8c0"
            if kind == "maiale" and d.y < -1.08 * hr.y and abs(abs(d.x) - 0.15 * hs) < 0.07 * hs and abs(d.z + 0.12 * hr.z) < 0.12 * hs:
                return "8a3a58"
            if kind == "gatto" and n.y < 0.1 and d.z > 0.45 * hr.z and abs(d.x) < 0.42 * hr.x and math.sin(d.x * 17 / hs) > 0.45:
                return monsters.COLORS[color][1]
            return None
        near = min([9] + [(p - h).length for h in pts])
        if near < 0.52 * hand:
            return gloves
        if bare:
            return None if p.z > L + 0.1 or gown else pants
        if near < 0.72 * hand:
            return WHITE
        if gown and p.z < z0 * 0.74:
            g = p.z / z0
            if g < 0.07:
                return trim
            a = math.atan2(p.x, -p.y)
            if motif == "righe":
                return trim if math.sin(a * 11) > 0.55 else gown
            if motif == "pois":
                return WHITE if math.sin(a * 9) * math.sin(p.z * 7) > 0.5 else gown
            if motif == "toppe":
                w = math.sin(a * 5 + 1) * math.sin(p.z * 4.4 + 0.6)
                return ("ffd23a" if p.x > 0 else "8fd0f0") if w > 0.55 else gown
            return "fff0e0" if abs(a) < 0.42 and g < 0.64 else trim if abs(a) < 0.5 and g < 0.64 else gown
        if feet and any((p - V(f) - V((0, -0.14, 0))).length < 0.5 and p.z < f[2] + 0.24 for f in feet):
            return shoes
        x = abs(p.x - lean * 0.3)
        if feet and p.z < L - 0.18 and not (x < 0.4 and p.z > L - 0.1):
            low = min(f[2] for f in feet)
            return socks if p.z < (L + low) / 2 + 0.05 else pants
        if legs in ("seduto", "steso") and p.y < -0.62:
            return socks if p.y < -0.95 else pants
        if coat is None:
            return vest
        if n.y < -0.05 and p.z > L - 0.5:
            if x < 0.34 + 0.1 * (tz - p.z):
                return vest if p.z > L + 0.1 else pants
            if x < 0.44 + 0.1 * (tz - p.z):
                return trim
        return coat
    kw.setdefault("pod", 1.1)
    kw.setdefault("shine", 0.45)
    mk, mx, mh = MOUTHS[mouth]
    wide = {"rana": 2.5, "topo": 1.2, "cane": 1.35, "caprone": 1.35}.get(kind, 1.75)
    shape = None if kind == "gufo" else (mk, hc.x, mz, mx * hr.x * wide, mh * hr.x * min(wide, 1.75))
    s = beast(parts, tubes, color, eye_list, shape, hands, cloth, seed=2, **kw)
    if kind == "gufo":
        a = q(0, -0.95, -0.28)
        for up, c in ((1, GOLD), (-1, "c98518")):
            tube("becco", [(a.x, a.y + 0.1, a.z + 0.02 * up, 0.2 * hs), (a.x, a.y - 0.28, a.z - 0.05 + 0.05 * up, 0.13 * hs), (a.x, a.y - 0.42, a.z - 0.22 + 0.02 * up - (0.14 if up < 0 and mouth in ("urlo", "oh", "denti") else 0), 0.02)], flat(c, coat=0.7))
    if kind in ("gatto", "topo", "cane"):
        a = q(0, {"gatto": -1.16, "topo": -1.52, "cane": -1.68}[kind], {"gatto": -0.2, "topo": -0.18, "cane": -0.2}[kind])
        ball("naso", a, (0.17 * hs, 0.12 * hs, 0.12 * hs), flat("ff7f96" if kind != "cane" else INK, coat=0.8))
    if kind == "gatto":
        for w in (-1, 1):
            for i in (-1, 0, 1):
                a = q(w * 0.45, -0.95, -0.35 + 0.07 * i)
                tube("baffo", [(*a, 0.025), (*(a + V((w * 0.5, -0.05, 0.04 + 0.13 * i))), 0.03), (*(a + V((w * 0.95, 0, 0.0 + 0.2 * i))), 0.01)], oro())
    if kind == "caprone":
        for w in (-1, 1):
            tube("corno", [(*q(w * 0.42, 0, 0.85), 0.24 * hs), (*q(w * 0.75, 0.1, 1.35), 0.2 * hs), (*q(w * 1.25, 0.1, 1.3), 0.14 * hs), (*q(w * 1.4, 0, 0.95), 0.03)], oro())
    if blush:
        for w in (-1, 1):
            a = s.front(hc.x + w * 0.66 * hr.x, hc.z - 0.26 * hr.z, -0.03)
            ball("cipria", a, (0.17 * hs, 0.06, 0.12 * hs), flat("ff7f9c"))
    top_eye = lambda w: (hc.x + w * ex * hr.x, hc.z + ez * hr.z)  # noqa: E731
    if brows:
        for w in (-1, 1):
            x, z = top_eye(w)
            a, b = {"su": (0.02, 0.2) if w > 0 else (0.0, 0.0), "giu": (-0.14, 0.12), "triste": (0.16, -0.1)}[brows]
            y = s.front(x, z + er * 0.9).y - 0.16
            up = 0.22 if brows == "su" and w > 0 else 0
            tube("sopracciglio", [(x - w * er * 0.9, y, z + er * 1.12 + a + up, 0.055 * hs), (x, y - 0.04, z + er * 1.28 + up + (a + b) / 2, 0.1 * hs), (x + w * er * 0.95, y + 0.08, z + er * 1.1 + b + up, 0.04 * hs)], flat(browc or "4a3050"))
    if baffi:
        a = V((hc.x, min(s.front(hc.x, mz + 0.24 * hs).y, s.front(hc.x + 0.2 * hs, mz + 0.24 * hs).y) - 0.08, mz + 0.24 * hs))
        for w in (-1, 1):
            tip = {"su": (0.62, 0.34), "giu": (0.5, -0.42), "punta": (0.95, 0.05)}[baffi]
            tube("baffi", [(*a, 0.13 * hs), (*(a + V((w * tip[0] * 0.55, -0.02, -0.08 if baffi != "punta" else 0)) * hs), 0.12 * hs), (*(a + V((w * tip[0], 0.06, tip[1])) * hs), 0.015)], flat(browc or "4a3050"))
    if monocolo:
        x, z = top_eye(monocolo)
        r = er * 1.12
        y = s.front(x, z).y - er * 0.42
        tube("monocolo", [(x + math.cos(i * math.tau / 20) * r, y, z + math.sin(i * math.tau / 20) * r, 0.055) for i in range(21)], oro(), per=2, seg=8)
        tube("catenella", [(x + monocolo * r, y, z - 0.05, 0.03), (x + monocolo * (r + 0.2), y + 0.1, z - 0.7, 0.03), (x + monocolo * 0.1, y + 0.3, z0 - 0.4, 0.03)], oro(), seg=6)
    if neo:
        ball("neo", s.front(hc.x + 0.5 * hr.x, mz + 0.06, 0.0), 0.06 * hs, flat(INK))
    if jabot and not bare:
        x = lean * 0.3
        y = min(s.front(x, z0 - 0.3).y, s.front(x, z0 - 0.75).y) - 0.03
        for i, (w, h) in enumerate(((0.26, 0.2), (0.36, 0.2), (0.28, 0.2))):
            ball("pizzo", (x, y - 0.02 * i, z0 - 0.62 + 0.0 * i - i * 0.19), (w, 0.13, h), flat("ffffff"))
        ball("spilla", (x, y - 0.16, z0 - 0.42), 0.12, oro())
    if buttons and not bare and not gown:
        for i in range(2):
            a = s.front(lean * 0.3, L + 0.5 - i * 0.32, 0.03)
            ball("bottone", a, 0.075, oro())
    me = SimpleNamespace(c=hc, r=hr, s=s, z0=z0, hs=hs, top=lambda u=0.0, out=0.0: V((hc.x + u * hr.x, hc.y, hc.z + hr.z * math.sqrt(1 - u * u) + out)), front=s.front, mz=mz)
    if wig:
        parrucca(me, wig, wigc)
    return me


def dama(kind="conte", color=None, gown="c8448c", **kw):
    """Una nobildonna: gonna a campana, vitino, parrucca e neo."""
    d = dict(tw=0.72, th=0.8, L=1.0, coat=gown, neo=kind == "conte", wig="torre", buttons=False, vest="fff0e0")
    return nobile(kind, color, gown=gown, **{**d, **kw})


def maggiordomo(kind="conte", color=None, **kw):
    """Un maggiordomo: marsina nera, panciotto, guanti bianchi e papillon."""
    d = dict(coat="3a3560", trim="565090", vest=WHITE, pants="4a4668", socks="4a4668", jabot=False, gloves=WHITE, brows="su", open_=0.5)
    me = nobile(kind, color, **{**d, **kw})
    x = kw.get("lean", 0) * 0.3
    a = me.front(x, me.z0 - 0.32, 0.05)
    for s in (-1, 1):
        tube("papillon", [(a.x, a.y - 0.02, a.z, 0.07), (a.x + s * 0.34, a.y - 0.05, a.z, 0.19)], flat(INK, coat=0.4), per=3, squash=0.5)
    return me


def parrucca(me, kind="riccioli", color="fff4e4", buchi=0):
    """La parrucca incipriata sulla testa di `me`: "riccioli", "torre", "lunga", "coda", "misera"."""
    hc, r, s = me.c, me.r, me.hs
    m = flat(color, coat=0.25)
    q = lambda x, y, z: hc + V((x * r.x, y * r.y, z * r.z))  # noqa: E731
    if kind == "misera":
        # tre ciuffi e tanta dignità
        for x in (-0.35, 0, 0.35):
            tube("ciuffo", [(*q(x, -0.1, 0.9), 0.12 * s), (*q(x * 1.6, -0.2, 1.22), 0.1 * s), (*q(x * 1.2 + 0.2, -0.3, 1.32), 0.02)], m)
        return
    ball("calotta", q(0, 0.3, 0.42), (r.x * 1.1, r.y * 0.98, r.z * 0.82), m)
    if kind == "lunga":
        for w in (-1, 1):
            for i, z in enumerate((0.75, 0.35, -0.1, -0.55, -1.0, -1.4)):
                ball("boccolo", q(w * (0.98 + 0.12 * (i % 2) + 0.06 * i), 0.05, z), (0.36 * s, 0.4 * s, 0.32 * s), m)
            ball("onda", q(w * 0.42, -0.15, 1.05), (0.52 * s, 0.62 * s, 0.46 * s), m)
    else:
        for w in (-1, 1):
            for i, z in enumerate((0.42, 0.0, -0.42)):
                ball("rotolo", q(w * (1.12 - 0.02 * i), 0.15, z), (0.24 * s, 0.5 * s, 0.22 * s), m)
                ball("dentro", q(w * (1.12 - 0.02 * i), -0.36, z), (0.11 * s, 0.05 * s, 0.1 * s), flat("d8b8c0"))
        for i in range(5):
            x = (i - 2) * 0.36
            ball("ricciolo", q(x, -0.32, 0.98 - 0.32 * x * x), (0.27 * s, 0.36 * s, 0.27 * s), m)
    if kind == "torre":
        ball("torre", q(0, 0.12, 1.65), (r.x * 0.88, r.y * 0.78, r.z * 0.95), m)
        for i, z in enumerate((1.35, 1.8)):
            for j in range(4):
                x = (j - 1.5) * 0.42
                ball("ricciolo", q(x, -0.55 + 0.25 * abs(x), z + 0.06 * (j % 2)), (0.21 * s, 0.2 * s, 0.19 * s), m)
        ball("chignon", q(0, 0.1, 2.5), (0.42 * s, 0.4 * s, 0.34 * s), m)
    if kind == "coda":
        for w in (-1, 1):
            tube("fiocco", [(*q(0.9, 0.5, -0.75), 0.08 * s), (*q(0.9 + w * 0.42, 0.45, -0.7 + 0.1 * w), 0.2 * s)], flat("2c2442"), squash=0.6)
        tube("codino", [(*q(0.9, 0.55, -0.7), 0.16 * s), (*q(1.15, 0.5, -1.3), 0.2 * s), (*q(1.35, 0.4, -1.75), 0.03)], m)
    for i in range(buchi):
        x, z = ((-0.42, 0.92), (0.45, 0.8), (0.02, 1.12))[i]
        ball("buco", q(x, -0.62 if i < 2 else -0.6, z + 0.05), (0.2 * s, 0.12 * s, 0.17 * s), flat("5a3a58"))


def cresta(me, dz=0.0):
    """La cima di quello che `me` ha in testa con la parrucca torre."""
    return me.c + V((0, 0, me.r.z * 2.75 + dz))


# ---------------------------------------------------------------- in testa: i cinque accessori del set (SPEC §7.1)

def corona(at, rot=(0, 0, 0), size=1.0, color=GOLD, gem=RED, cerotto=False, punte=6, parent=None):
    """Una corona; CARTONE per quella fatta in casa."""
    t = empty(at, rot, size)
    t.parent = parent
    paper = color == CARTONE
    m = flat(color, coat=0 if paper else 0.85)
    lathe("fascia", [(0.62, 0), (0.7, 0), (0.74, 0.4), (0.66, 0.4), (0.62, 0)], m, parent=t)
    for i in range(punte):
        a = (i + 0.5) * math.tau / punte - math.pi / 2
        p = V((math.cos(a) * 0.7, math.sin(a) * 0.7, 0.34))
        tube("punta", [(*p, 0.22), (*(p * 1.06 + V((0, 0, 0.2))), 0.16), (*(p * 1.12 + V((0, 0, 0.5))), 0.03)], m, squash=0.45 if paper else 0.8).parent = t
        if not paper:
            ball("perla", p * 1.12 + V((0, 0, 0.55)), 0.1, flat(gem, coat=0.9)).parent = t
    if paper:
        for a in (-120, -90, -60):
            p = V((math.cos(math.radians(a)) * 0.75, math.sin(math.radians(a)) * 0.75, 0.2))
            ball("gemma", p, (0.12, 0.05, 0.12), flat({-120: "4ac0ff", -90: RED, -60: "5ad86a"}[a])).parent = t
    if cerotto:
        bandaid((0.12, -0.78, 0.3), (-4, 32, 8), 0.75, t)
    return t


def bandaid(at, rot=(0, 0, 0), size=1.0, parent=None):
    t = empty(at, rot, size)
    t.parent = parent
    box("cerotto", (0.95, 0.07, 0.32), flat("ffc890"), parent=t, bevel=0.12)
    box("garza", (0.32, 0.09, 0.3), flat("fff0dc"), parent=t, bevel=0.02)
    return t


def cilindro(at, rot=(0, 0, 0), size=1.0, color="3a3058", band=RED, buco=True, parent=None):
    """Il cilindro, col coperchio che si apre."""
    t = empty(at, rot, size)
    t.parent = parent
    m = flat(color, coat=0.45)
    lathe("tesa", [(0, -0.05), (1.05, 0.02), (1.05, 0.12), (0.62, 0.1), (0, 0.1)], m, parent=t)
    lathe("canna", [(0.6, 0.05), (0.7, 1.15), (0.6, 1.15), (0.5, 0.1)], m, parent=t)
    lathe("nastro", [(0.6, 0.1), (0.67, 0.1), (0.68, 0.34), (0.6, 0.34)], flat(band), parent=t)
    if buco:
        lathe("coperchio", [(0, 0), (0.68, 0), (0.68, 0.08), (0, 0.08)], m, (0.62, 0.0, 1.42), (0, -52, 0), parent=t)
        ball("strappo", (-0.22, -0.62, 0.72), (0.17, 0.06, 0.2), flat("ffd8a0")).parent = t
    else:
        lathe("coperchio", [(0, 1.1), (0.7, 1.1), (0.7, 1.18), (0, 1.18)], m, parent=t)
    return t


def piume(at, n=3, size=1.0, colors=("ff9ab8", "fff4e4", "8fd0f0"), side=0.0, spennate=False):
    """Le piume di struzzo, col ricciolo in cima; spennate: restano le coste e un ciuffetto."""
    x, y, z = at
    for i in range(n):
        a = side + (i - (n - 1) / 2) * 0.5
        w = math.copysign(1, a if abs(a) > 0.01 else 1)
        m = flat(colors[i % len(colors)], coat=0.15)
        q = lambda u, v: (x + (math.sin(a) * v + w * u) * size, y - 0.03 * i, z + math.cos(a) * v * size)  # noqa: E731
        if spennate:
            tube("costa", [(*q(0, 0), 0.05 * size), (*q(0, 0.8), 0.045 * size), (*q(0.25, 1.5), 0.03 * size)], flat("c8a068"), seg=8)
            ball("ciuffetto", q(0.27, 1.5), (0.14 * size, 0.08, 0.2 * size), m)
            continue
        tube("piuma", [(*q(0, 0), 0.06 * size), (*q(0, 0.45), 0.2 * size), (*q(0.02, 0.95), 0.3 * size), (*q(0.2, 1.4), 0.27 * size), (*q(0.52, 1.45), 0.18 * size), (*q(0.62, 1.2), 0.04 * size)], m)
        tube("costa", [(*(V(q(0, 0.1)) + V((0, -0.1, 0)) * size), 0.02), (*(V(q(0, 0.9)) + V((0, -0.31, 0)) * size), 0.035 * size), (*(V(q(0.2, 1.36)) + V((0, -0.28, 0)) * size), 0.02)], flat(WHITE), seg=6)


def salvadanaio(at, rot=(0, 0, 0), size=1.0, color="ff9aac", rotto=True, cerotti=True):
    """Il porcellino, di profilo verso -X, crepato."""
    t = empty(at, rot, size)
    m = flat(color, coat=0.7)
    ball("pancia", (0, 0, 0.75), (0.85, 0.66, 0.62), m).parent = t
    ball("testa", (-0.68, -0.1, 0.92), (0.42, 0.42, 0.4), m).parent = t
    lathe("grugno", [(0, 0), (0.2, 0), (0.19, 0.2), (0, 0.2)], flat("ff7a92", coat=0.5), (-1.0, -0.14, 0.88), (0, -90, 12), parent=t)
    for x, y in ((-0.45, -0.38), (0.45, -0.38), (-0.45, 0.38), (0.45, 0.38)):
        tube("zampa", [(x, y, 0.4, 0.18), (x, y, 0.08, 0.17)], m, per=2).parent = t
    for y in (-0.28, 0.14):
        tube("orecchio", [(-0.62, y, 1.2, 0.14), (-0.72, y - 0.05, 1.45, 0.03)], m, per=3).parent = t
    ball("occhio", (-0.85, -0.42, 1.05), 0.08, flat(INK, coat=0.9)).parent = t
    box("fessura", (0.4, 0.09, 0.05), flat("7a2a48"), (0.1, -0.05, 1.37), parent=t, bevel=0.01)
    tube("codino", [(0.8, 0, 0.85, 0.07), (1.0, -0.05, 1.0, 0.06), (1.05, 0, 0.82, 0.05), (1.15, 0, 0.95, 0.03)], m).parent = t
    if rotto:
        pts = [(0.1, 1.33), (0.22, 1.1), (0.02, 0.92), (0.24, 0.72), (0.08, 0.5)]
        for a, b in zip(pts, pts[1:]):
            y = lambda p: -0.68 * math.sqrt(max(0.05, 1 - (p[0] / 0.85) ** 2 - ((p[1] - 0.75) / 0.62) ** 2)) - 0.01  # noqa: E731
            tube("crepa", [(a[0], y(a), a[1], 0.035), (b[0], y(b), b[1], 0.035)], flat("5a1c38"), per=2, seg=6).parent = t
    if cerotti:
        bandaid((0.25, -0.66, 0.95), (12, -28, 10), 0.55, t)
    return t


def berretta(at, size=1.0, rot=(0, 0, 0), color=RED):
    """La pentola in testa: l'elmo di chi l'elmo l'ha venduto."""
    t = empty(at, rot, size)
    lathe("pentola", [(0.95, -0.1), (1.0, -0.1), (0.98, 0.75), (0.85, 0.85), (0, 0.85), (0, 0.75), (0.8, 0.7)], flat(color, coat=0.6), parent=t)
    tube("manico", [(0.95, 0, 0.35, 0.1), (1.9, 0, 0.45, 0.12)], flat("4a4468", coat=0.4), per=3).parent = t
    return t


# ---------------------------------------------------------------- bestie di casa

def occhi(at, r, gap, look=(0, -1, 0)):
    for s in (-1, 1):
        k.eye(V(at) + V((s * gap, 0, 0)), r, look, pupil=0.5, iris="2c2442")


def piccione(at, size=1.0, rot=0, color="8f9ac8", hat=None, look=(0, -1, 0)):
    with posed(at, (0, 0, rot), size):
        m = flat(color, coat=0.2)
        ball("corpo", (0, 0.1, 0.62), (0.45, 0.62, 0.46), m, (18, 0, 0))
        ball("petto", (0, -0.24, 0.72), (0.38, 0.35, 0.4), flat("b49ae0", coat=0.4))
        ball("testa", (0, -0.36, 1.25), (0.3, 0.3, 0.3), m)
        tube("collo", [(0, -0.2, 0.8, 0.28), (0, -0.34, 1.15, 0.2)], flat("5ec4a8", coat=0.5))
        occhi((0, -0.52, 1.32), 0.13, 0.16, look)
        tube("becco", [(0, -0.6, 1.2, 0.09), (0, -0.88, 1.12, 0.02)], oro())
        tube("coda", [(0, 0.5, 0.6, 0.25), (0, 1.05, 0.42, 0.16)], flat("6a74a8"), squash=0.4)
        for s in (-1, 1):
            ball("ala", (s * 0.42, 0.15, 0.62), (0.14, 0.5, 0.32), flat("6a74a8"), (14, 0, 0))
            tube("zampa", [(s * 0.17, -0.05, 0.3, 0.05), (s * 0.17, -0.1, 0.05, 0.05), (s * 0.17, -0.32, 0.03, 0.05)], flat("ff8a6a"), per=2, seg=8)
        if hat == "corona":
            corona((0, -0.34, 1.48), (0, 6, 0), 0.38)
        elif hat == "cilindro":
            cilindro((0, -0.34, 1.5), (0, 6, 0), 0.36, buco=False)


def topino(at, size=1.0, rot=0, color="b8bce0", hat=None, up=0.0, look=(0, -1, 0)):
    """Un topo in piedi; up alza le zampe."""
    with posed(at, (0, 0, rot), size):
        m = flat(color, coat=0.2)
        tube("corpo", [(0, 0, 0.1, 0.36), (0, 0, 0.45, 0.4), (0, 0, 0.85, 0.26)], m)
        ball("testa", (0, -0.08, 1.15), (0.36, 0.36, 0.34), m)
        tube("muso", [(0, -0.25, 1.08, 0.2), (0, -0.55, 1.05, 0.08)], m, per=3)
        ball("naso", (0, -0.6, 1.07), 0.08, flat("ff7f96", coat=0.8))
        for s in (-1, 1):
            ball("orecchio", (s * 0.36, 0, 1.46), (0.26, 0.08, 0.26), m)
            ball("interno", (s * 0.36, -0.07, 1.46), (0.17, 0.04, 0.17), flat("ffb0b8"))
            tube("zampina", [(s * 0.28, -0.1, 0.75, 0.09), (s * (0.45 + 0.1 * up), -0.28, 0.6 + up * 0.6, 0.08)], m, per=3)
            ball("piede", (s * 0.2, -0.22, 0.05), (0.15, 0.26, 0.08), flat("ffb0b8"))
        occhi((0, -0.33, 1.24), 0.11, 0.14, look)
        tube("coda", [(0.2, 0.3, 0.1, 0.07), (0.8, 0.3, 0.1, 0.06), (1.0, 0.2, 0.5, 0.03)], flat("ffb0b8"))
        if hat == "cilindro":
            cilindro((0, -0.05, 1.45), (0, 8, 0), 0.36, buco=False)
        elif hat == "corona":
            corona((0, -0.05, 1.42), (0, 8, 0), 0.4)


def lumaca(at, size=1.0, rot=(0, 0, 0), shell="e8743c", body="f2d8a0", briglie=False):
    """Una lumaca di profilo verso -X."""
    with posed(at, rot, size):
        m = flat(body, coat=0.5)
        tube("piede", [(1.7, 0, 0.12, 0.05), (0.7, 0, 0.22, 0.3), (-0.6, 0, 0.26, 0.36), (-1.3, -0.05, 0.6, 0.34), (-1.55, -0.1, 1.25, 0.36)], m)
        ball("guscio", (0.25, 0.05, 1.05), (0.95, 0.6, 0.92), flat(shell, coat=0.7))
        tube("spirale", [(0.25 + math.cos(i * 0.6) * (0.75 - i * 0.045), -0.38 - 0.012 * i, 1.05 + math.sin(i * 0.6) * (0.72 - i * 0.045), 0.06) for i in range(16)], flat("8c3a3a"), per=3, seg=8)
        for s in (-1, 1):
            tube("corno", [(-1.55 + s * 0.16, -0.15, 1.5, 0.08), (-1.6 + s * 0.28, -0.2, 2.0, 0.06)], m)
            k.eye((-1.6 + s * 0.28, -0.25, 2.1), 0.2, (-0.3, -1, 0), pupil=0.5, iris="2c2442")
        tube("sorriso", [(-1.75, -0.42, 1.15, 0.03), (-1.58, -0.47, 1.08, 0.035), (-1.4, -0.42, 1.15, 0.03)], flat(INK), seg=8)
        if briglie:
            tube("briglia", [(-1.55, -0.4, 0.85, 0.05), (-1.2, -0.5, 0.95, 0.05), (1.6, -0.6, 1.6, 0.05)], flat("8c3a3a"))


def falena(at, size=1.0, rot=0, color="d8b88a"):
    """La falena che esce dai borsellini vuoti."""
    with posed(at, (0, rot, 0), size):
        for s in (-1, 1):
            ball("ala", (s * 0.34, 0, 0.16), (0.34, 0.05, 0.28), flat(color), (0, -s * 28, 0))
            ball("ala", (s * 0.26, 0, -0.18), (0.22, 0.05, 0.2), flat("b88a68"), (0, s * 28, 0))
            ball("macchia", (s * 0.4, -0.05, 0.2), (0.1, 0.03, 0.1), flat("7a4a58"))
            tube("antenna", [(s * 0.05, -0.05, 0.28, 0.025), (s * 0.2, -0.05, 0.55, 0.03)], flat(INK), per=2, seg=6)
        ball("corpo", (0, -0.05, 0), (0.1, 0.1, 0.3), flat("7a5a50"))


# ---------------------------------------------------------------- l'arredamento rimasto

def cartellino(at, rot=(0, 0, 0), size=1.0, color=RED, parent=None, testo=None):
    """Il cartellino del pignoramento: rosso, col buco, lo spago e il bollo."""
    t = empty(at, rot, size)
    t.parent = parent
    box("cartellino", (0.72, 0.06, 1.0), flat(color), parent=t, bevel=0.02)
    lathe("occhiello", [(0, 0), (0.12, 0), (0.12, 0.05), (0, 0.05)], flat(WHITE), (0, -0.02, 0.36), (90, 0, 0), seg=16, parent=t)
    tube("spago", [(0, -0.05, 0.36, 0.025), (0.05, 0, 0.62, 0.025), (0.0, 0.1, 0.85, 0.025)], flat(WHITE), seg=6).parent = t
    if testo:
        digits((0, -0.06, -0.12), testo, 0.62 if len(testo) == 1 else 0.42, WHITE, 0, t)
    else:
        for i, w in enumerate((0.48, 0.48, 0.3)):
            box("riga", (w, 0.08, 0.08), flat(WHITE), (-(0.48 - w) / 2, 0, 0.05 - i * 0.2), parent=t, bevel=0.005)
    return t


def bolletta(at, rot=(0, 0, 0), size=1.0, paper=WHITE, parent=None, ink=RED):
    """Un conto da pagare: riga rossa in alto, righe, e il totale nel riquadro."""
    t = empty(at, rot, size)
    t.parent = parent
    box("conto", (0.95, 0.04, 1.3), flat(paper), parent=t, bevel=0.01)
    box("testata", (0.75, 0.06, 0.2), flat(ink), (0, 0, 0.44), parent=t, bevel=0.005)
    for i, w in enumerate((0.72, 0.55, 0.72)):
        box("riga", (w, 0.06, 0.07), flat("8a86a8"), (-(0.72 - w) / 2, 0, 0.18 - i * 0.18), parent=t, bevel=0.003)
    box("totale", (0.42, 0.06, 0.2), flat(ink), (0.15, 0, -0.45), parent=t, bevel=0.01)
    return t


def pergamena(points, width=0.6, color="ffe6b0", marks=7):
    """Un rotolo che si srotola lungo i punti, scritto fitto."""
    ribbon(points, width, color, "pergamena", marks, "b07a58")
    for p in (points[0], points[-1]):
        x, y, z = p
        lathe("rullo", [(0, -width - 0.18), (0.16, -width - 0.18), (0.16, width + 0.18), (0, width + 0.18)], flat("e8c080"), (x, y - 0.05, z), (0, 90, 0), seg=20)
        for s in (-1, 1):
            ball("pomo", (x + s * (width + 0.25), y - 0.05, z), 0.15, oro())


def srotolo(x, y, top, width=0.75, tail=2.2, side=-1, color="ffe6b0"):
    """Il conto infinito: scende dritto da `top` e continua sul pavimento verso chi guarda e di lato."""
    m, line = flat(color), flat("b07a58")
    box("pergamena", (width * 2, 0.05, top), m, (x, y, top / 2), bevel=0.01)
    lathe("rullo", [(0, -width - 0.2), (0.17, -width - 0.2), (0.17, width + 0.2), (0, width + 0.2)], flat("e8b868", coat=0.3), (x, y - 0.06, top), (0, 90, 0), seg=20)
    for s in (-1, 1):
        ball("pomo", (x + s * (width + 0.28), y - 0.06, top), 0.17, oro())
    for i in range(int((top - 0.5) / 0.3)):
        w = width * (1.5 if i % 3 else 1.1)
        box("riga", (w, 0.07, 0.08), line, (x - (width * 1.5 - w) / 2, y, top - 0.45 - i * 0.3), bevel=0.003)
    t = empty((x, y, 0.05), (0, 0, side * 34))
    box("pergamena", (width * 2, tail, 0.05), m, (0, -tail / 2 + 0.2, 0), parent=t, bevel=0.01)
    for i in range(int(tail / 0.3)):
        box("riga", (width * 1.5, 0.08, 0.07), line, (0, -i * 0.3, 0), parent=t, bevel=0.003)
    lathe("rotolo", [(0, -width), (0.22, -width), (0.22, width), (0, width)], m, (0, -tail + 0.2, 0.2), (0, 90, 0), seg=20, parent=t)


def martelletto(at, rot=(0, 0, 0), size=1.0):
    """Il martelletto dell'asta: la testa nell'origine, il manico verso -Z."""
    t = empty(at, rot, size)
    lathe("testa", [(0, -0.7), (0.42, -0.7), (0.42, -0.45), (0.34, -0.4), (0.34, 0.4), (0.42, 0.45), (0.42, 0.7), (0, 0.7)], flat("b8643c", coat=0.5), rot=(0, 90, 0), parent=t)
    for s in (-1, 1):
        lathe("anello", [(0.33, -0.07), (0.38, -0.07), (0.38, 0.07), (0.33, 0.07)], oro(), (s * 0.3, 0, 0), (0, 90, 0), parent=t)
    tube("manico", [(0, 0, -0.2, 0.1), (0, 0, -1.9, 0.13)], flat("b8643c", coat=0.5), per=3).parent = t
    return t


def paletta(at, n="7", rot=(0, 0, 0), size=1.0, color="fff0d2", ink=INK):
    """La paletta per fare le offerte: il disco nell'origine."""
    t = empty(at, rot, size)
    lathe("disco", [(0, -0.06), (0.62, -0.06), (0.62, 0.06), (0, 0.06)], flat(color), rot=(90, 0, 0), parent=t)
    lathe("bordo", [(0.6, -0.08), (0.7, -0.08), (0.7, 0.08), (0.6, 0.08)], flat(RED, coat=0.4), rot=(90, 0, 0), parent=t)
    tube("manico", [(0, 0, -0.6, 0.09), (0, 0, -1.5, 0.1)], flat(WOOD), per=2).parent = t
    digits((0, -0.1, 0), n, 0.95 if len(n) == 1 else 0.68, ink, 0, t)
    return t


def cornice(at, w=1.6, h=2.0, rot=(0, 0, 0), dentro=None, parent=None, spessa=0.2, color=GOLD):
    """Una cornice d'oro; `dentro` è il colore della tela, None se è vuota."""
    t = empty(at, rot)
    t.parent = parent
    m = flat(color, coat=0.8)
    for s in (-1, 1):
        box("listello", (spessa, 0.2, h + spessa * 2), m, (s * (w + spessa) / 2, 0, 0), parent=t, bevel=0.06)
        box("listello", (w + spessa * 2, 0.2, spessa), m, (0, 0, s * (h + spessa) / 2), parent=t, bevel=0.06)
        for q in (-1, 1):
            ball("angolo", (s * (w + spessa) / 2, -0.06, q * (h + spessa) / 2), (spessa * 0.95, 0.12, spessa * 0.95), m).parent = t
    if dentro:
        box("tela", (w, 0.08, h), flat(dentro), (0, 0.04, 0), parent=t, bevel=0.01)
    return t


def segno(at, w=1.6, h=2.0, color="62b08a", chiodo=True, ragno=False):
    """Dove c'era un quadro: la tappezzeria più chiara, il chiodo."""
    x, y, z = at
    box("segno", (w, 0.06, h), flat(color), at, bevel=0.01)
    box("ombra", (w * 0.86, 0.07, h * 0.88), flat(color, coat=0.0), at, bevel=0.01)
    if chiodo:
        ball("chiodo", (x, y - 0.12, z + h * 0.36), 0.08, flat("4a3a58", coat=0.6))
    if ragno:
        cobweb((x - w / 2, y - 0.1, z + h / 2), 0.7)


def candelabro(at, size=1.0, rot=(0, 0, 0), lit=True, color=GOLD, bracci=3):
    t = empty(at, rot, size)
    m = flat(color, coat=0.85)
    lathe("piede", [(0, 0), (0.5, 0), (0.45, 0.12), (0.14, 0.25), (0.1, 0.7), (0.18, 0.85), (0.09, 1.0), (0.09, 1.75), (0, 1.75)], m, parent=t)
    for x in ((-0.75, 0, 0.75) if bracci == 3 else (0,)):
        if x:
            tube("braccio", [(0, 0, 0.95, 0.08), (x * 0.6, 0, 0.9, 0.08), (x, 0, 1.25, 0.07), (x, 0, 1.6, 0.07)], m).parent = t
        z = 1.75 if not x else 1.6
        lathe("coppa", [(0, 0), (0.16, 0), (0.25, 0.16), (0, 0.16)], m, (x, 0, z), parent=t)
        lathe("candela", [(0, 0), (0.12, 0), (0.12, 0.55), (0, 0.55)], flat("fff4e4"), (x, 0, z + 0.14), parent=t)
        if lit:
            lathe("fiamma", [(0, 0), (0.12, 0.08), (0.12, 0.2), (0, 0.45)], flat("ffb02e", glow=1), (x, 0, z + 0.72), seg=12, parent=t)
    return t


def piedistallo(at, h=1.2, w=1.6, color=WHITE, n=None):
    x, y, z = at
    m = flat(color, coat=0.4)
    box("base", (w * 1.2, w * 0.95, 0.24), m, (x, y, z + 0.12), bevel=0.05)
    box("fusto", (w * 0.9, w * 0.72, h), m, (x, y, z + h / 2), bevel=0.05)
    box("cimasa", (w * 1.15, w * 0.9, 0.22), m, (x, y, z + h - 0.11), bevel=0.05)
    if n:
        box("targa", (w * 0.62, 0.08, min(0.6, h * 0.5)), flat(RED), (x, y - w * 0.38, z + h * 0.52), bevel=0.02)
        digits((x, y - w * 0.38 - 0.08, z + h * 0.52), n, 0.46, WHITE, 0)


def tavolo(at=(0, -1.4, 0), w=3.6, d=1.4, h=1.4, color=WOOD, cloth=None, rot=(0, 0, 0)):
    t = empty(at, rot)
    box("piano", (w, d, 0.18), flat(cloth or color, coat=0.3), (0, 0, h - 0.09), parent=t, bevel=0.05)
    if cloth:
        for i in range(9):
            x = (i - 4) * w / 9
            lathe("smerlo", [(0, -0.05), (w / 17, -0.05), (w / 17, 0.05), (0, 0.05)], flat(cloth), (x, -d / 2, h - 0.35), (90, 0, 0), seg=20, parent=t)
        box("tovaglia", (w, 0.1, 0.32), flat(cloth), (0, -d / 2, h - 0.2), parent=t, bevel=0.02)
    for x in (-1, 1):
        for y in (-1, 1):
            tube("gamba", [(x * (w / 2 - 0.25), y * (d / 2 - 0.2), h - 0.15, 0.13), (x * (w / 2 - 0.2), y * (d / 2 - 0.2), h * 0.5, 0.08), (x * (w / 2 - 0.25), y * (d / 2 - 0.2), 0.08, 0.12)], flat(color, coat=0.4)).parent = t
    return t


def trono(at, size=1.0, rot=(0, 0, 0), velvet="b8305a", frame=GOLD, seat=1.0):
    t = empty(at, rot, size)
    m = flat(frame, coat=0.8)
    box("schienale", (2.2, 0.3, 3.6), m, (0, 0.8, 2.2), parent=t, bevel=0.14)
    box("velluto", (1.7, 0.36, 2.9), flat(velvet), (0, 0.74, 2.3), parent=t, bevel=0.14)
    box("sedile", (2.3, 1.7, 0.34), m, (0, 0, seat - 0.2), parent=t, bevel=0.1)
    box("cuscino", (1.9, 1.5, 0.24), flat(velvet), (0, -0.05, seat), parent=t, bevel=0.1)
    ball("cimiero", (0, 0.8, 4.15), (0.55, 0.2, 0.45), m).parent = t
    for x in (-1.1, 1.1):
        ball("pomo", (x, 0.8, 4.1), 0.24, m).parent = t
        tube("bracciolo", [(x, 0.7, seat + 0.75, 0.13), (x, -0.7, seat + 0.75, 0.16)], m, per=2).parent = t
        tube("colonnina", [(x, -0.65, seat, 0.1), (x, -0.65, seat + 0.7, 0.1)], m, per=2).parent = t
        for y in (-0.65, 0.65):
            tube("gamba", [(x * 0.9, y, seat - 0.3, 0.15), (x * 0.9, y, 0.1, 0.17)], m, per=2).parent = t
    return t


def poltrona(at, size=1.0, rot=(0, 0, 0), color="3f8a68", toppe=True):
    t = empty(at, rot, size)
    m = flat(color, coat=0.2)
    block("schienale", (0, 0.7, 1.9), (1.15, 0.35, 1.35), m, n=3.5).parent = t
    block("sedile", (0, 0, 0.75), (1.1, 0.95, 0.4), m, n=4).parent = t
    for s in (-1, 1):
        block("bracciolo", (s * 1.2, 0, 1.0), (0.3, 1.0, 0.65), m, n=3.5).parent = t
        for y in (-0.7, 0.7):
            tube("piede", [(s * 0.95, y, 0.4, 0.12), (s * 0.98, y, 0.02, 0.08)], oro(), per=2).parent = t
    if toppe:
        box("toppa", (0.5, 0.08, 0.5), flat("ffd23a"), (0.55, 0.33, 2.5), (0, 14, 0), parent=t, bevel=0.02)
        tube("molla", [(math.cos(i * 1.2) * 0.16 - 0.5, math.sin(i * 1.2) * 0.16 - 0.3, 1.1 + i * 0.045, 0.03) for i in range(16)], flat(STEEL, coat=0.8), per=3, seg=6).parent = t
    return t


def lampadario(at, size=1.0, lit=True, rot=(0, 0, 0), color=GOLD, corda=8):
    """Il lampadario: `at` è la corona dei bracci."""
    t = empty(at, rot, size)
    m = flat(color, coat=0.85)
    if corda:
        tube("catena", [(0, 0, 0.6, 0.07), (0, 0, corda, 0.07)], m, per=2, seg=8).parent = t
    lathe("fusto", [(0, -0.5), (0.18, -0.35), (0.3, 0), (0.14, 0.3), (0.2, 0.6), (0, 0.7)], m, parent=t)
    for i in range(6):
        a = i * math.tau / 6 + 0.3
        x, y = math.cos(a), math.sin(a)
        tube("braccio", [(x * 0.2, y * 0.2, 0, 0.08), (x * 0.9, y * 0.9, -0.25, 0.08), (x * 1.5, y * 1.5, 0.1, 0.07)], m).parent = t
        lathe("coppa", [(0, 0), (0.25, 0.12), (0, 0.12)], m, (x * 1.5, y * 1.5, 0.1), parent=t)
        lathe("candela", [(0, 0), (0.1, 0), (0.1, 0.45), (0, 0.45)], flat(WHITE), (x * 1.5, y * 1.5, 0.2), parent=t)
        if lit:
            lathe("fiamma", [(0, 0), (0.12, 0.1), (0.1, 0.22), (0, 0.42)], flat("ffc04a", glow=1), (x * 1.5, y * 1.5, 0.68), seg=12, parent=t)
        ball("goccia", (x * 0.9, y * 0.9, -0.5), (0.1, 0.1, 0.17), flat("c8f0ff", coat=0.9)).parent = t
    return t


def argenteria(at, kind="forchetta", rot=(0, 0, 0), size=1.0, color="dfe6f4"):
    """Una posata lunga lungo +Z."""
    t = empty(at, rot, size)
    m = flat(color, coat=0.9)
    tube("manico", [(0, 0, -1.0, 0.13), (0, 0, -0.5, 0.08), (0, 0, 0.3, 0.07)], m).parent = t
    if kind == "forchetta":
        box("base", (0.44, 0.09, 0.26), m, (0, 0, 0.42), parent=t, bevel=0.04)
        for x in (-0.18, -0.06, 0.06, 0.18):
            tube("rebbio", [(x, 0, 0.5, 0.042), (x, 0, 1.0, 0.03)], m, per=2, seg=8).parent = t
    elif kind == "cucchiaio":
        ball("conca", (0, 0, 0.7), (0.26, 0.08, 0.4), m).parent = t
    else:
        ball("lama", (0, 0, 0.8), (0.13, 0.04, 0.65), m).parent = t
    return t


def campana(at, size=1.0, dentro=None, su=0.0):
    """Il vassoio d'argento con la campana; su la alza, `dentro` (colore) è quel poco che c'è."""
    t = empty(at, (0, 0, 0), size)
    m = flat("dfe6f4", coat=0.9)
    lathe("vassoio", [(0, 0), (1.05, 0), (1.2, 0.1), (1.1, 0.1), (0, 0.06)], m, parent=t)
    if dentro:
        ball("pisello", (0, -0.1, 0.24), 0.17, flat(dentro, coat=0.8)).parent = t
    lathe("campana", [(0.88, 0), (0.86, 0.35), (0.62, 0.72), (0, 0.88), (0, 0.8), (0.8, 0.05)], m, (0, 0, 0.1 + su), parent=t)
    ball("pomello", (0, 0, 1.05 + su), 0.13, oro()).parent = t
    return t


def teiera(at, size=1.0, rot=(0, 0, 0), color="fff4e4", deco="e85a8c"):
    """La teiera col becco verso -X."""
    t = empty(at, rot, size)
    m = flat(color, coat=0.7)
    ball("pancia", (0, 0, 0.55), (0.62, 0.55, 0.5), m).parent = t
    lathe("coperchio", [(0, 0), (0.36, 0), (0.28, 0.14), (0, 0.18)], flat(deco, coat=0.6), (0, 0, 0.96), parent=t)
    ball("pomello", (0, 0, 1.2), 0.1, oro()).parent = t
    tube("becco", [(-0.5, 0, 0.5, 0.17), (-0.85, 0, 0.65, 0.11), (-1.02, 0, 0.98, 0.09)], m).parent = t
    tube("manico", [(0.5, 0, 0.8, 0.08), (0.95, 0, 0.85, 0.08), (0.9, 0, 0.35, 0.08), (0.5, 0, 0.3, 0.08)], m).parent = t
    ball("fiore", (0, -0.52, 0.55), (0.2, 0.06, 0.2), flat(deco)).parent = t
    return t


def tazzina(at, size=1.0, rot=(0, 0, 0), color="fff4e4", deco="e85a8c", te=None):
    t = empty(at, rot, size)
    m = flat(color, coat=0.7)
    lathe("piattino", [(0, 0), (0.5, 0.05), (0.52, 0.1), (0, 0.06)], m, parent=t)
    lathe("tazza", [(0, 0.08), (0.2, 0.08), (0.36, 0.3), (0.42, 0.58), (0.35, 0.58), (0.25, 0.25), (0, 0.18)], m, parent=t)
    lathe("riga", [(0.4, 0.46), (0.44, 0.46), (0.45, 0.54), (0.4, 0.54)], flat(deco), parent=t)
    tube("manico", [(0.36, 0, 0.48, 0.05), (0.62, 0, 0.42, 0.05), (0.32, 0, 0.24, 0.05)], m).parent = t
    if te:
        lathe("te", [(0, 0.44), (0.36, 0.44), (0.36, 0.47), (0, 0.47)], flat(te), parent=t)
    return t


def borsellino(at, size=1.0, rot=(0, 0, 0), color="b8405c", aperto=True):
    """Il borsellino vuoto, a bocca aperta."""
    t = empty(at, rot, size)
    ball("borsa", (0, 0, 0), (0.62, 0.36, 0.5), flat(color, coat=0.3)).parent = t
    if aperto:
        ball("vuoto", (0, -0.06, 0.4), (0.5, 0.28, 0.14), flat("3a1c38")).parent = t
    for s in (-1, 1):
        tube("chiusura", [(-0.55, 0, 0.3, 0.06), (0, -0.3 * s, 0.42 + 0.06 * s, 0.07), (0.55, 0, 0.3, 0.06)], oro()).parent = t
    ball("clic", (0, -0.3, 0.56), 0.1, oro()).parent = t
    return t


def scudo(at, size=1.0, rot=(0, 0, 0), color="4a5ad8", color2="ffd23a", bordo=GOLD, parent=None):
    """Lo scudo di famiglia, inquartato e senza figura: quella la mette la carta. Fronte a y = -0.24."""
    t = empty(at, rot, size)
    t.parent = parent

    def shape(q, y, thick, mat, x0=-1, x1=1, top=True, bottom=True):
        bm = bmesh.new()
        pts = [(-1.0, 1.1), (1.0, 1.1), (1.0, 0.05), (0.82, -0.55), (0.45, -1.0), (0, -1.3), (-0.45, -1.0), (-0.82, -0.55), (-1.0, 0.05)]
        verts = [bm.verts.new((x * q, y, z * q)) for x, z in pts]
        bm.faces.new(verts)
        if not (top and bottom):
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, 0), plane_no=(0, 0, -1 if top else 1), clear_outer=True)
        if x0 > -1 or x1 < 1:
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, 0), plane_no=(-1 if x0 > -1 else 1, 0, 0), clear_outer=True)
        o = k.link("scudo", k.mesh_of(bm), mat)
        o.data.shade_flat()
        w = o.modifiers.new("s", "SOLIDIFY")
        w.thickness, w.offset = thick, 0
        o.parent = t
    shape(1.14, 0.0, 0.2, flat(bordo, coat=0.8))
    shape(0.98, -0.16, 0.08, flat(color, coat=0.3))
    shape(0.98, -0.21, 0.06, flat(color2, coat=0.3), x1=0, bottom=False)
    shape(0.98, -0.21, 0.06, flat(color2, coat=0.3), x0=0, top=False)
    return t


def castello(at, size=1.0, wall="d8c4e0", roof="b8305a", rot=(0, 0, 0), flags=True, buchi=False, torri=(1.0, 1.25), door=True, glow=True, parent=None):
    """Il castello: mastio, due torri coi tetti a cono, merli e portone. Largo circa 5."""
    t = empty(at, rot, size)
    t.parent = parent
    m, dark = flat(wall, coat=0.1), flat("6a4a88")
    box("mastio", (3.2, 1.6, 3.2), m, (0, 0, 1.6), parent=t, bevel=0.04)
    for i in range(5):
        box("merlo", (0.42, 1.7, 0.42), m, ((i - 2) * 0.68, 0, 3.38), parent=t, bevel=0.03)
    for s, h in zip((-1, 1), torri):
        z = 3.9 * h
        lathe("torre", [(0, 0), (0.86, 0), (0.78, z), (0.95, z + 0.15), (0.95, z + 0.5), (0, z + 0.5)], m, (s * 1.9, -0.1, 0), seg=28, parent=t)
        lathe("tetto", [(0, 0), (1.12, 0), (0, 1.75)], flat(roof, coat=0.3), (s * 1.9, -0.1, z + 0.5), seg=28, parent=t)
        box("finestra", (0.34, 0.1, 0.62), flat("ffe27a", glow=1) if glow else dark, (s * 1.9, -0.92, z * 0.72), parent=t, bevel=0.04)
        if flags:
            tube("asta", [(s * 1.9, -0.1, z + 2.1, 0.04), (s * 1.9, -0.1, z + 2.95, 0.04)], oro(), per=2, seg=6).parent = t
            box("bandiera", (0.62, 0.05, 0.38), flat(GOLD), (s * 1.9 + 0.33, -0.1, z + 2.72), parent=t, bevel=0.01)
    if door:
        lathe("arco", [(0, 0), (0.62, 0), (0.62, 0.1), (0, 0.1)], flat("8c4a34"), (0, -0.78, 1.1), (90, 0, 0), parent=t)
        box("portone", (1.24, 0.1, 1.1), flat("8c4a34"), (0, -0.83, 0.55), parent=t, bevel=0.01)
    for x in (-0.85, 0.85):
        box("finestra", (0.36, 0.1, 0.62), dark, (x, -0.8, 2.4), parent=t, bevel=0.04)
    if buchi:
        for x, z, w in ((-0.75, 1.5, 0.5), (0.95, 1.1, 0.42), (0.15, 2.55, 0.46), (-1.9, 1.6, 0.4), (1.95, 2.2, 0.42)):
            box("mattone mancante", (w, 0.12, w * 0.55), dark, (x, -0.82 if abs(x) < 1.5 else -0.93, z), parent=t, bevel=0.01)
    return t


def tenda(at, size=1.0, rot=(0, 0, 0), color="ff8a3c", color2="ffd23a"):
    """La canadese: l'ingresso verso -Y."""
    t = empty(at, rot, size)
    for s, c in ((-1, color), (1, color2)):
        bm = bmesh.new()
        v = [bm.verts.new(p) for p in ((0, -1.3, 2.1), (0, 1.5, 2.1), (s * 1.55, 1.5, 0), (s * 1.55, -1.3, 0))]
        bm.faces.new(v)
        o = k.link("telo", k.mesh_of(bm), flat(c, coat=0.2))
        o.data.shade_flat()
        o.modifiers.new("s", "SOLIDIFY").thickness = 0.06
        o.parent = t
        bm = bmesh.new()
        bm.faces.new([bm.verts.new(p) for p in ((0, -1.25, 2.05), (s * 1.5, -1.25, 0), (s * 0.55, -1.32, 0))])
        o = k.link("lembo", k.mesh_of(bm), flat(c, coat=0.2))
        o.data.shade_flat()
        o.modifiers.new("s", "SOLIDIFY").thickness = 0.05
        o.parent = t
    box("buio", (1.5, 0.05, 1.6), flat("4a2a58"), (0, -0.4, 0.7), parent=t, bevel=0.01)
    tube("palo", [(0, -1.35, 0, 0.06), (0, -1.35, 2.35, 0.06)], flat(WOOD), per=2).parent = t
    return t


def carrozza(at, size=1.0, rot=(0, 0, 0), color="4a5ad8", trim=GOLD, tetto=True, scassata=True):
    """La carrozza di profilo, aperta sul davanti: ci si siede dentro a z = 1.3 circa."""
    t = empty(at, rot, size)
    m, g = flat(color, coat=0.5), flat(trim, coat=0.8)
    block("cassa", (0, 0.3, 1.35), (1.55, 0.75, 0.85), m, n=3.2, taper=-0.15).parent = t
    box("bordo", (3.3, 1.5, 0.12), g, (0, 0.3, 2.15), parent=t, bevel=0.04)
    box("sportello", (1.1, 0.1, 1.05), flat("fff0d2"), (0, -0.46, 1.35), parent=t, bevel=0.06)
    if tetto:
        for x in (-1.45, 1.45):
            tube("montante", [(x, 0.4, 2.1, 0.09), (x * 0.96, 0.4, 4.4, 0.08)], g, per=2).parent = t
        block("tetto", (0, 0.3, 4.55), (1.7, 0.95, 0.28), m, n=3, taper=0.4).parent = t
        for x in (-1.4, 0, 1.4):
            ball("pomo", (x, 0.3, 4.95 if not x else 4.8), 0.17, g).parent = t
    for i, (x, r) in enumerate(((-1.35, 0.7), (1.35, 0.95))):
        w = empty((x, -0.62, r), (0, 0 if not scassata or i else 14, 0))
        w.parent = t
        tube("cerchione", [(math.cos(a * math.tau / 20) * r * 0.9, 0, math.sin(a * math.tau / 20) * r * 0.9, 0.1) for a in range(21)], g, per=2, seg=10).parent = w
        for a in range(4):
            q = a * math.pi / 4
            tube("raggio", [(math.cos(q) * r * 0.85, 0, math.sin(q) * r * 0.85, 0.05), (-math.cos(q) * r * 0.85, 0, -math.sin(q) * r * 0.85, 0.05)], g, per=2, seg=8).parent = w
        ball("mozzo", (0, -0.08, 0), 0.18, flat(RED, coat=0.7)).parent = w
    return t


def gorgiera(me, color="ffffff", r=1.15, dz=0.05, n=18):
    """La gorgiera a cannoli attorno al collo."""
    for i in range(n):
        a = i * math.tau / n
        ball("cannolo", (me.c.x + math.cos(a) * r * 0.85, me.c.y + 0.15 + math.sin(a) * r * 0.7, me.z0 + dz), (0.24, 0.24, 0.17), flat(color))


def tendone(x, y=4.8, z=9, color="b8305a", w=1.0, side=1, legata=True):
    """Una tenda di velluto col cordone d'oro."""
    m = flat(color, coat=0.2)
    for i in range(4):
        q = x + (i - 1.5) * w * 0.42
        if legata:
            tube("piega", [(q, y, z, 0.3 * w), (q, y, 5.2, 0.3 * w), (x + side * 0.55 * w + (i - 1.5) * 0.18, y - 0.1, 3.4, 0.2 * w), (x + side * 0.5 * w + (i - 1.5) * 0.36, y, 0.1, 0.28 * w)], m, seg=12)
        else:
            tube("piega", [(q, y, z, 0.3 * w), (q, y, 0.1, 0.32 * w)], m, seg=12)
    if legata:
        ball("cordone", (x + side * 0.55 * w, y - 0.15, 3.4), (0.55 * w, 0.32, 0.14), oro())


def cannella(at, size=1.0):
    """Un colonna scanalata."""
    x, y, z = at
    m = flat(WHITE, coat=0.4)
    lathe("colonna", [(0, 0), (0.75, 0), (0.75, 0.3), (0.55, 0.5), (0.48, 7.8), (0.8, 8.2), (0.8, 8.6), (0, 8.6)], m, at)
    for i in range(5):
        a = math.radians(-150 + i * 30)
        tube("scanalatura", [(x + math.cos(a) * 0.55, y + math.sin(a) * 0.55, z + 0.7, 0.035), (x + math.cos(a) * 0.49, y + math.sin(a) * 0.49, z + 7.6, 0.035)], flat("c8b4d0"), per=2, seg=6)


# ---------------------------------------------------------------- i luoghi

PAINT = {  # parete, pavimento, mattonella, zoccolo, segno del quadro
    "bottiglia": ("3a8264", "d8c4a0", "b4946c", "1c4638", "64b48c"), "granata": ("a8344c", "e4bc94", "c48c68", "5a1a2e", "d06a7c"), "reale": ("3a58c0", "c4bce0", "9c94c8", "1e2e74", "6c8ae8"),
    "porpora": ("84389a", "e4bcd4", "bc8cb4", "461c58", "b46cc4"), "ocra": ("dc9834", "a45c48", "88483c", "84441f", "f4c878"), "petrolio": ("1c7688", "ecccA4".lower(), "cc9c7c", "0e3e4c", "4ca8b8"),
    "cipria": ("f08c9c", "9474bc", "7c5ca4", "a04468", "fcc0c6"), "notte": ("363678", "7868ac", "625494", "1c1c48", "5c5cb0"), "menta": ("6cc4a4", "c87a6c", "a85c54", "2c7464", "a4e4c8"),
}


def salone(paint="bottiglia", segni=((-2.3, 5.6, 1.7, 2.2), (2.2, 6.3, 1.5, 1.9)), finestra=None, lampada=False, tende=None, colonne=(), ragno=0):
    """Il salone vuoto: scacchiera, boiserie e i segni dei quadri venduti."""
    wall, floor, tile, base, mark = PAINT[paint]
    room(wall, floor, tile, base)
    box("boiserie", (40, 0.14, 2.2), flat(base), (0, 5.5, 1.1), bevel=0.02)
    for i in range(-3, 4):
        box("pannello", (1.7, 0.1, 1.4), flat(wall), (i * 2.1, 5.4, 1.15), bevel=0.04)
    box("listello", (40, 0.22, 0.16), oro(), (0, 5.42, 2.25), bevel=0.03)
    for i, (x, z, w, h) in enumerate(segni):
        segno((x, 5.5, z), w, h, mark, ragno=i < ragno)
    if finestra:
        x, sky = finestra
        box("telaio", (2.7, 0.2, 5.4), flat(WHITE), (x, 5.45, 5.4), bevel=0.05)
        lathe("arco", [(0, 0), (1.35, 0), (1.35, 0.2), (0, 0.2)], flat(WHITE), (x, 5.55, 8.0), (90, 0, 0))
        box("vetro", (2.3, 0.24, 5.0), flat(sky, glow=1), (x, 5.43, 5.4), bevel=0.02)
        lathe("arco", [(0, 0), (1.14, 0), (1.14, 0.24), (0, 0.24)], flat(sky, glow=1), (x, 5.55, 7.9), (90, 0, 0))
        for q in (3.9, 5.6, 7.3):
            box("traversa", (2.4, 0.12, 0.12), flat(WHITE), (x, 5.28, q), bevel=0.01)
        box("traversa", (0.12, 0.12, 6.0), flat(WHITE), (x, 5.28, 5.9), bevel=0.01)
    if tende:
        for s in (-1, 1):
            tendone(s * 3.2, color=tende, side=s)
    for x in colonne:
        cannella((x, 4.6, 0))
    if lampada:
        lampadario((0, 3.0, 8.0), 0.95)


def parco(sky="8fd8f4", grass="6cc060", fountain=False, siepi=True, hills="4aa858", time=None, nuvole=((-3.5, 11, 1.4), (3.8, 12.5, 1.2))):
    """Il giardino all'italiana, com'era."""
    cielo(sky, 14 if time == "notte" else 0)
    if time == "notte":
        ball("luna", (3.4, 23, 13), 1.3, flat("ffeca0", glow=1))
    else:
        for x, z, s in nuvole:
            cloud((x * 1.6, 23, z), s * 1.6)
    box("prato", (70, 60, 0.2), flat(grass), (0, 16, -0.1), bevel=0.01)
    for x, s in ((-8, 5), (0, 4), (8, 5.5)):
        ball("collina", (x, 22, -0.5), (6, 1, s), flat(hills))
    if siepi:
        for s in (-1, 1):
            for i, y in enumerate((4.5, 8.5)):
                x = s * (3.3 + i * 0.6)
                lathe("vaso", [(0, 0), (0.5, 0), (0.65, 0.7), (0, 0.7)], flat("e07a4c"), (x, y, 0))
                for z, r in ((1.5, 0.95), (2.75, 0.7), (3.7, 0.45)):
                    ball("siepe", (x, y, z), r, flat("2f8a4c"))
    if fountain:
        lathe("vasca", [(0, 0), (3.0, 0), (3.2, 0.9), (2.8, 0.9), (2.7, 0.3), (0, 0.3)], flat("e8dcf0", coat=0.3), (0, 6, 0))
        lathe("fusto", [(0, 0), (0.6, 0), (0.3, 1.6), (1.4, 2.3), (1.5, 2.6), (0, 2.4)], flat("e8dcf0", coat=0.3), (0, 6, 0))


def maniero(sky="ffb48a", ground="8ab060", wall="d8b8d8", roof="a83060", x=0.0, y=11, size=1.7, night=False, **kw):
    """Fuori, col castello in fondo."""
    cielo(sky, 16 if night else 0)
    if night:
        ball("luna", (-4.2, 23, 13), 1.4, flat("ffeca0", glow=1))
    else:
        for a, z, s in ((-6, 12, 1.6), (6.5, 9, 1.4)):
            cloud((a, 23, z), s, "fff0e4")
    box("prato", (70, 60, 0.2), flat(ground), (0, 16, -0.1), bevel=0.01)
    ball("poggio", (x, y + 1, -1.0), (8, 5, 2.0), flat(ground))
    castello((x, y, 0.7), size, wall, roof, **kw)


def asta(paint="granata", podio=True, sedie=True, x=2.3):
    """La sala dell'asta: il palco, il leggio del banditore, le tende."""
    wall, floor, tile, base, mark = PAINT[paint]
    room(wall, floor, None, base)
    box("palco", (40, 3.2, 0.7), flat(WOOD, coat=0.4), (0, 4.4, 0.35), bevel=0.05)
    box("bordo", (40, 0.1, 0.14), oro(), (0, 2.75, 0.62), bevel=0.02)
    for s in (-1, 1):
        tendone(s * 3.3, 5.2, color=mark, side=s)
    for i in range(5):
        lathe("festone", [(0, -0.15), (1.0, -0.15), (1.0, 0.15), (0, 0.15)], flat(mark, coat=0.2), ((i - 2) * 1.8, 5.0, 9.6), (90, 0, 0), seg=28)
    if podio:
        box("leggio", (1.5, 0.9, 2.2), flat("8c4a34", coat=0.4), (x, 4.0, 1.8), bevel=0.06)
        box("piano", (1.8, 1.1, 0.16), oro(), (x, 3.95, 2.95), bevel=0.04)
        martelletto((x, 3.6, 3.35), (0, 70, 0), 0.6)


def pegni(paint="ocra", grata=True, seed=1, banco=True):
    """Il Monte dei Pegni: gli scaffali coi gioielli di famiglia degli altri, il banco con la grata."""
    wall, floor, tile, base, mark = PAINT[paint]
    room(wall, floor, tile, base)
    rng = random.Random(seed)
    for r in range(4):
        z = 1.9 + r * 2.0
        box("ripiano", (14, 1.0, 0.16), flat(base), (0, 4.9, z), bevel=0.03)
        for i in range(-3, 4):
            x = i * 1.45 + rng.uniform(-0.15, 0.15)
            c = rng.choice(("e2563a", "4a90d9", "4fae8c", "b06ad0", "ff9ab8", "fff0d2"))
            kind = rng.randrange(6)
            if kind == 0:
                lathe("vaso", [(0, 0), (0.25, 0), (0.45, 0.5), (0.2, 0.95), (0.3, 1.15), (0, 1.15)], flat(c, coat=0.6), (x, 4.7, z + 0.08))
            elif kind == 1:
                clock((x, 4.5, z + 0.7), 0.55, rng.randrange(12), 20, frame=c)
            elif kind == 2:
                corona((x, 4.6, z + 0.1), size=0.6)
            elif kind == 3:
                candelabro((x, 4.7, z + 0.08), 0.55, lit=False)
            elif kind == 4:
                teiera((x, 4.6, z + 0.08), 0.75, color=c)
            else:
                box("scatola", (0.9, 0.6, 0.75), flat(c, coat=0.2), (x, 4.7, z + 0.45), bevel=0.05)
                cartellino((x + 0.1, 4.35, z + 0.4), (0, 10, 0), 0.4)
    if banco:
        box("banco", (40, 1.0, 1.7), flat(base, coat=0.3), (0, 3.6, 0.85), bevel=0.05)
        box("piano", (40, 1.2, 0.18), flat(WOOD, coat=0.4), (0, 3.55, 1.75), bevel=0.04)
    if grata:
        for i in range(-7, 8):
            tube("sbarra", [(i * 0.62, 3.2, 1.8, 0.06), (i * 0.62, 3.2, 10, 0.06)], oro(), per=2, seg=8)


def archivio(paint="porpora", seed=4, rows=6, ragni=True):
    """L'archivio dei debiti: rotoli fino al soffitto, dal medioevo a ieri."""
    wall, floor, tile, base, mark = PAINT[paint]
    room(wall, floor, tile, base)
    rng = random.Random(seed)
    for r in range(rows):
        z = 0.5 + r * 1.55
        box("ripiano", (14, 1.1, 0.16), flat("9a5a3c"), (0, 5.0, z), bevel=0.03)
        for i in range(-4, 5):
            if rng.random() < 0.1:
                continue
            for a, b in ((0, 0.26), (0.05, 0.62), (-0.04, 0.98))[:rng.choice((2, 3, 3))]:
                x = i * 1.32 + a
                c = rng.choice(("ffe6b0", "f0c888", "fff2d8", "e8b87c"))
                lathe("rotolo", [(0, -0.56), (0.12, -0.56), (0.12, -0.48), (0.19, -0.48), (0.19, 0.48), (0.12, 0.48), (0.12, 0.56), (0, 0.56)], flat(c), (x, 4.6, z + b), (0, 90, 0), seg=18)
                lathe("nastro", [(0.18, -0.09), (0.21, -0.09), (0.21, 0.09), (0.18, 0.09)], flat(rng.choice(("d8304c", "3f8ad8", "d8304c"))), (x, 4.6, z + b), (0, 90, 0), seg=18)
    for x in (-5.4, -1.85, 1.85, 5.4):
        box("montante", (0.2, 1.15, rows * 1.55 + 0.6), flat("7a4030"), (x, 4.98, rows * 0.8), bevel=0.03)
    if ragni:
        cobweb((-3.3, 4.0, 8.6), 1.6)


def scale(paint="granata", carpet="ffd23a", n=9):
    """Lo scalone d'onore, che sale verso il fondo."""
    wall, floor, tile, base, mark = PAINT[paint]
    room(wall, floor, tile, base, back=9)
    for i in range(n):
        box("gradino", (7.2, 1.0, 0.5 * (i + 1)), flat(WHITE if i % 2 else "ece0f0", coat=0.2), (0, 1.6 + i * 0.8, 0.25 * (i + 1)), bevel=0.03)
        box("guida", (2.8, 1.02, 0.5 * (i + 1) + 0.03), flat(carpet), (0, 1.58 + i * 0.8, 0.25 * (i + 1) + 0.015), bevel=0.03)
    for s in (-1, 1):
        for i in range(0, n, 2):
            lathe("balaustro", [(0, 0), (0.2, 0), (0.12, 0.3), (0.22, 0.7), (0.1, 1.2), (0, 1.2)], oro(), (s * 3.3, 1.6 + i * 0.8, 0.5 * (i + 1)))
        tube("corrimano", [(s * 3.3, 1.2, 1.5, 0.17), (s * 3.3, 1.6 + n * 0.8, 1.5 + n * 0.5, 0.17)], flat("8c4a34", coat=0.5), per=2)
        ball("pomo", (s * 3.3, 1.2, 1.75), 0.38, oro())


def strada(sky="ffd08a", ground="c8a068", road="e8cc98", hills="7ab05c", pali=True):
    """Una strada di campagna, di profilo."""
    cielo(sky)
    for x, z, s in ((-5, 11.5, 1.6), (6, 9.5, 1.5)):
        cloud((x, 23, z), s, "fff4e0")
    box("campo", (70, 60, 0.2), flat(hills), (0, 16, -0.12), bevel=0.01)
    for x, s in ((-7, 5.5), (1, 4.2), (8, 6)):
        ball("collina", (x, 21, -0.5), (7, 1, s), flat(ground))
    box("strada", (70, 5.5, 0.2), flat(road), (0, -0.6, -0.08), bevel=0.01)
    rng = random.Random(5)
    for _ in range(12):
        ball("sasso", (rng.uniform(-4, 4), rng.uniform(-3, 1.8), 0.02), (rng.uniform(0.08, 0.2), 0.1, 0.05), flat("b8946c"))
    if pali:
        for i in range(-2, 3):
            box("palo", (0.24, 0.2, 1.4), flat("a8643c"), (i * 2.4, 3.2, 0.7), bevel=0.04)
        for z in (0.6, 1.1):
            box("asse", (12, 0.12, 0.2), flat("b8784a"), (0, 3.1, z), bevel=0.03)


def galleria(paint="reale", antenati=((-2.6, 5.9, "conte", "cipria"), (0, 6.4, "gufo", "ruggine"), (2.6, 5.9, "gatto", "lilla")), cad=()):
    """La galleria degli antenati: i ritratti che nessuno ha voluto."""
    salone(paint, segni=())
    for i, (x, z, kind, color) in enumerate(antenati):
        r = 8 if i in cad else 0
        cornice((x, 5.35, z), 1.7, 2.2, (0, r, 0), "fff0d2" if i % 2 else "ffd8a8")
        ritratto((x, 5.2, z - 0.15), color, kind)


def ritratto(at, color="cipria", kind="conte", size=1.0, mood=-1, coat="b8305a"):
    """Una faccia dipinta, piatta, per i quadri."""
    t = empty(at, (0, 0, 0), size)
    c, d = (flat(q) for q in monsters.COLORS[color])
    ball("spalle", (0, 0, -0.75), (0.72, 0.06, 0.42), flat(coat)).parent = t
    ball("pizzo", (0, -0.05, -0.55), (0.22, 0.05, 0.22), flat(WHITE)).parent = t
    if kind == "gatto":
        for s in (-1, 1):
            tube("orecchio", [(s * 0.3, 0, 0.4, 0.17), (s * 0.45, 0, 0.78, 0.02)], c, per=2).parent = t
    elif kind == "gufo":
        for s in (-1, 1):
            tube("orecchio", [(s * 0.3, 0, 0.4, 0.14), (s * 0.6, 0, 0.7, 0.02)], c, per=2).parent = t
    else:
        for s in (-1, 1):
            for z in (0.3, 0.05, -0.2):
                ball("boccolo", (s * 0.5, 0, z), (0.16, 0.06, 0.14), flat(WHITE)).parent = t
        ball("parrucca", (0, 0.03, 0.3), (0.55, 0.05, 0.4), flat(WHITE)).parent = t
    ball("faccia", (0, -0.02, 0.05), (0.46, 0.08, 0.5), c).parent = t
    for s in (-1, 1):
        ball("occhio", (s * 0.17, -0.1, 0.15), (0.12, 0.04, 0.13), flat(WHITE)).parent = t
        ball("pupilla", (s * 0.17 + 0.02, -0.14, 0.13), 0.055, flat(INK)).parent = t
    ball("naso", (0, -0.1, -0.02), (0.07, 0.05, 0.12), d).parent = t
    tube("bocca", [(-0.15, -0.1, -0.22 + 0.05 * mood, 0.025), (0, -0.11, -0.22 - 0.03 * mood, 0.03), (0.15, -0.1, -0.22 + 0.05 * mood, 0.025)], flat(INK), seg=6).parent = t
    return t


def soffitta(paint="notte", secchi=((-2.4, 1.6), (2.5, 2.6)), pioggia=True):
    """La camera sotto al tetto che perde."""
    wall, floor, tile, base, mark = PAINT[paint]
    room(wall, floor, None, base)
    for i in range(-6, 7):
        box("fuga", (0.05, 14, 0.02), flat(base), (i * 0.9, 0, 0.01), bevel=0.004)
    for x, a in ((-3.4, 28), (3.4, -28)):
        box("trave", (0.5, 0.5, 8), flat("8c5a40"), (x, 4.9, 6.5), (0, a, 0), bevel=0.05)
    box("trave", (14, 0.5, 0.5), flat("8c5a40"), (0, 4.8, 7.6), bevel=0.05)
    lathe("oblo", [(0, 0), (1.2, 0), (1.2, 0.2), (0, 0.2)], flat("c89a68"), (0, 5.55, 5.0), (90, 0, 0))
    lathe("cielo", [(0, 0), (1.0, 0), (1.0, 0.25), (0, 0.25)], flat("8fb8f0", glow=1), (0, 5.55, 5.0), (90, 0, 0))
    box("traversa", (2.0, 0.1, 0.1), flat("c89a68"), (0, 5.25, 5.0), bevel=0.01)
    box("traversa", (0.1, 0.1, 2.0), flat("c89a68"), (0, 5.25, 5.0), bevel=0.01)
    for x, y in secchi:
        secchio((x, y, 0), 0.9)
        if pioggia:
            drops([(x, y, z) for z in (1.8, 3.6, 5.6)], 1.6)


def secchio(at, size=1.0, color="6a8cf0"):
    t = empty(at, (0, 0, 0), size)
    lathe("secchio", [(0, 0), (0.45, 0), (0.62, 0.95), (0.54, 0.95), (0.4, 0.1), (0, 0.1)], flat(color, coat=0.6), parent=t)
    lathe("acqua", [(0, 0.75), (0.54, 0.75), (0.54, 0.8), (0, 0.8)], flat("a8e8ff", coat=0.9), parent=t)
    return t


def bastone(at, rot=(0, 0, 0), size=1.0):
    """Il bastone da passeggio: il pomo in cima, nell'origine."""
    t = empty(at, rot, size)
    tube("canna", [(0, 0, 0, 0.08), (0, 0, -2.4, 0.06)], flat("5a3048", coat=0.5), per=2).parent = t
    ball("pomo", (0, 0, 0.08), 0.17, oro()).parent = t
    return t


def ermellino(pts, r=0.3):
    """Il bordo di pelliccia bianca con le codine nere."""
    tube("ermellino", [(*p, r) for p in pts], flat("ffffff"), seg=14)
    for i, p in enumerate(k.curve([(*p, r) for p in pts], 4)[1:-1]):
        if i % 2 == 0:
            ball("codina", (p[0], p[1] - r * 0.95, p[2]), (0.05, 0.03, 0.11), flat(INK))


# ---------------------------------------------------------------- le carte

def card_1():
    """Spegarello Terzo in Linea: dopo la gallina e il cactus."""
    salone("bottiglia", segni=((-2.4, 6.4, 1.6, 2.0), (0.4, 7.0, 1.3, 1.6)))
    box("guida", (9, 2.6, 0.04), flat("c8304c"), (0, -0.6, 0.03), bevel=0.01)
    yield
    with posed((0.95, 0.35, 0), (0, 0, 12), 0.94):
        nobile("conte", "avorio", "4a5ad8", right=(1.35, -0.9, 1.4, "aperta"), left=(-1.2, -1.1, 2.3, "punta"), mouth="muso", brows="giu", open_=0.6, look=(-0.7, -1, -0.5), wig="riccioli")
    # la prima: la gallina
    with posed((-1.95, -0.9, 0), (0, 0, 14), 0.95):
        m = flat("fff4e4", coat=0.2)
        ball("gallina", (0, 0, 0.75), (0.62, 0.78, 0.6), m)
        tube("collo", [(0, -0.35, 0.9, 0.36), (0, -0.55, 1.6, 0.3)], m)
        for i in range(3):
            tube("coda", [(0, 0.55, 0.95, 0.2), (0.12 * (i - 1), 1.0, 1.5 + 0.15 * i, 0.08)], flat("e8743c"))
        k.eye((-0.16, -0.82, 1.72), 0.14, (-0.2, -1, 0))
        k.eye((0.16, -0.82, 1.72), 0.14, (0.2, -1, 0))
        tube("becco", [(0, -0.82, 1.56, 0.12), (0, -1.15, 1.48, 0.02)], oro())
        ball("bargiglio", (0, -0.88, 1.36), (0.1, 0.07, 0.17), flat(RED))
        for s in (-1, 1):
            tube("zampa", [(s * 0.22, 0, 0.4, 0.06), (s * 0.22, -0.05, 0.05, 0.06), (s * 0.22, -0.35, 0.04, 0.06)], flat("ff9a3a"), per=2)
        corona((0, -0.55, 1.88), (0, -8, 0), 0.5)
    # il secondo: il cactus
    lathe("vaso", [(0, 0), (0.45, 0), (0.6, 0.75), (0, 0.75)], flat("e07a4c"), (-0.6, -1.35, 0))
    green = flat("4fb86a", coat=0.2)
    tube("cactus", [(-0.6, -1.35, 0.7, 0.36), (-0.6, -1.35, 1.5, 0.4), (-0.6, -1.35, 1.85, 0.3)], green)
    tube("cactus", [(-0.3, -1.35, 1.1, 0.13), (0.1, -1.35, 1.15, 0.14), (0.12, -1.35, 1.55, 0.13)], green)
    corona((-0.6, -1.35, 2.05), (0, 6, 0), 0.5)
    return view((-0.2, 0, 2.65), 66)


def card_2():
    """Cicbilauro Senza Feudo: tutta la sua terra sta in un vaso. L'ha già difesa due volte."""
    parco("ffc88a", "c8b070", siepi=False, hills="d8904c")
    yield
    lathe("vaso", [(0, 0), (1.2, 0), (1.55, 1.5), (1.75, 1.5), (1.75, 1.95), (0, 1.95)], flat("e2683c", coat=0.3), (0, 0, 0))
    ball("terra", (0, 0, 1.9), (1.5, 1.5, 0.22), flat("7a4a34"))
    for x, y in ((-1.1, -0.7), (1.0, -0.8), (0.5, -1.2)):
        for a in (-25, 0, 25):
            tube("erba", [(x, y, 2.0, 0.07), (x + a * 0.01, y, 2.45, 0.01)], flat("5fc85a"), per=2, seg=6)
    with posed((0, 0.1, 2.05), (0, -4, 0), 0.8):
        c = nobile("rana", "salvia", "c8344c", right=(1.6, -0.7, 3.5, "presa"), left=(-1.3, -1.0, 1.7, "aperta"), mouth="riso", open_=0.7, look=(0.3, -1, 0.3))
        corona(c.top(0, 0.12), (0, -8, 0), 0.85, cerotto=True)
        tube("asta", [(1.6, -0.85, 1.6, 0.08), (1.6, -0.85, 6.2, 0.07)], flat(WOOD), per=2)
        ball("pomo", (1.6, -0.85, 6.25), 0.16, oro())
    box("bandiera", (1.5, 0.08, 1.0), flat("6a4ad0"), (0.45, -0.6, 6.45), (0, -6, 0), bevel=0.02)
    box("banda", (1.5, 0.1, 0.3), oro(), (0.45, -0.61, 6.45), (0, -6, 0), bevel=0.01)
    return view((0, 0, 3.5), 58)


def card_3():
    """Bronneffo del Salone Vuoto: l'attaccapanni è un ottimo ballerino. Non parla di soldi."""
    salone("porpora", segni=((-2.5, 5.8, 1.6, 2.2), (2.5, 6.2, 1.6, 1.8)), lampada=True)
    yield
    with posed((0.75, 0, 0), (0, -4, -4)):
        dama("gatto", "lilla", "ffb43a", motif="righe", left=(-1.5, -0.9, 2.9, "presa"), right=(1.2, -1.0, 1.9, "aperta"), mouth="riso", open_="dorme", wig="riccioli")
    with posed((-1.75, -0.6, 0), (0, -3, 0)):
        w = flat("8c4a34", coat=0.4)
        lathe("piede", [(0, 0), (0.65, 0), (0.6, 0.12), (0.12, 0.3), (0.1, 3.9), (0, 3.9)], w)
        for z in (3.3, 3.7):
            for s in (-1, 1):
                tube("gancio", [(0, 0, z, 0.08), (s * 0.45, 0, z, 0.08), (s * 0.6, 0, z + 0.25, 0.09)], w)
        block("frac", (0, 0, 2.3), (0.62, 0.35, 0.95), flat("3a4ab8", coat=0.2), n=3, taper=0.2)
        for s in (-1, 1):
            tube("manica", [(s * 0.5, 0, 2.95, 0.2), (s * 0.8, -0.15, 2.4, 0.2), ((1.35 if s > 0 else -0.95), -0.2, 2.3, 0.18)], flat("3a4ab8", coat=0.2))
        cilindro((0, 0, 3.95), (0, -8, 0), 0.72)
    notes(((-0.6, -1.2, 5.7, 10), (1.9, -1.2, 5.2, -12)), "fff0a0")
    return view((-0.2, 0, 2.95), 63)


def card_4():
    """Morlatto il Decaduto: il trono ha ceduto prima di lui. Di poco."""
    salone("granata", segni=((-2.5, 6.0, 1.6, 2.0),), tende="6a3ab0")
    yield
    with posed((0.1, 0, 0.55), (0, 24, 0), 0.95):
        trono((0, 0, 0), velvet="4a5ad8")
        with posed((0, -0.35, 0.05), (0, 0, 0), 0.95):
            c = nobile("maiale", "cipria", "2f9a78", right=(1.55, -0.9, 2.4, "presa"), left=(-1.65, -0.9, 2.5, "aperta"), legs="seduto", L=1.0, mouth="oh", brows="su", open_=0.95, pupil=0.32, look=(0.4, -1, -0.3))
        corona(c.top(-0.1, 0.2), (0, -22, 0), 0.85, cerotto=True)
    # la gamba rotta e i libri che non bastano
    tube("gamba", [(1.7, -1.7, 0.18, 0.17), (2.5, -1.9, 0.16, 0.15)], oro(), per=2)
    for i, c in enumerate(("4a90d9", "ffd23a", "b06ad0")):
        box("libro", (0.95, 0.7, 0.2), flat(c), (1.75, -0.5, 0.12 + i * 0.21), (0, 0, 14 * (i - 1)), bevel=0.03)
    strokes((1.9, -1.4, 0.9), (10, 40, 70), 0.5, 1.0, "fff0a0")
    return view((0.1, 0, 2.8), 64)


def card_5():
    """Blabildo del Castello Ipotecato: il castello è della banca, il prato quasi. Campeggio con vista."""
    maniero("2c3478", "3f7a58", "8a7ac8", "5a3a90", x=0.4, y=12, size=1.55, night=True)
    yield
    tenda((1.55, 1.2, 0), 1.35, (0, 0, -10))
    with posed((-0.85, -0.5, 0.05), (0, 0, 8), 0.9):
        nobile("conte", "pesca", "8a4ad8", right=(1.35, -1.6, 2.5, "presa"), left=(-1.3, -1.0, 1.5, "aperta"), legs="seduto", L=0.55, mouth="riso", open_=0.55, look=(0.7, -1, -0.5), wig="lunga", monocolo=-1)
    for a in (25, 90, 155):
        q = math.radians(a)
        tube("ceppo", [(1.0 + math.cos(q) * 0.6, -2.0 + math.sin(q) * 0.3, 0.1, 0.13), (1.0 - math.cos(q) * 0.6, -2.0 - math.sin(q) * 0.3, 0.16, 0.13)], flat("8c5a40"), per=2)
    flame((1.0, -2.0, 0.15), size=0.75)
    tube("spiedo", [(0.35, -2.05, 2.15, 0.05), (1.25, -2.2, 1.7, 0.04)], flat(WOOD), per=2)
    ball("marshmallow", (1.25, -2.22, 1.72), (0.2, 0.17, 0.17), flat(WHITE))
    return view((0.1, 0, 2.75), 62)


def card_6():
    """Zumruffo il Decaduto: ha fatto il suo ingresso dallo scalone. Tutto intero, di faccia."""
    scale("reale", "ffb43a")
    yield
    with posed((-1.35, -0.8, 4.5), (0, 142, 0), 0.92):
        nobile("gufo", "ruggine", "e8486a", right=(1.75, -1.0, 2.9, "aperta"), left=(-1.75, -1.0, 2.7, "aperta"), legs="salto", mouth="urlo", open_=0.98, pupil=0.28, look=(0, -1, 0.2))
    corona((-1.9, -1.8, 0.35), (20, -38, 0), 0.72, cerotto=True)
    for i, (x, z) in enumerate(((1.7, 0.9), (2.2, 2.0))):
        tazzina((x, -1.7, z), 0.8, (0, 40 + i * 60, 0))
    wind(((-1.4, -0.5, 6.4), (0.6, 1.6, 6.1)), "ffffff", -1.6)
    strokes((0.6, -1.9, 0.75), (200, 235, 270, 305, 340), 0.9, 1.4, "fff0a0")
    return view((0, 0, 3.1), 62)


def card_7():
    """Rifognac Terzo in Linea: in terza corsia. Il testimone è la corona, e non arriva mai."""
    parco("8fd8f4", "e8744c", siepi=False)
    for i in range(-3, 4):
        box("corsia", (0.13, 26, 0.03), flat(WHITE), (i * 1.7 - 0.85, 5, 0.02), bevel=0.005)
    for x, n in ((-1.7, "1"), (0, "2"), (1.7, "3")):
        digits((x, -2.9, 0.05), n, 0.9, WHITE, 0).rotation_euler = (math.radians(-90), 0, 0)
    yield
    with posed((0.6, -0.4, 0), (0, 6, 8), 0.95):
        nobile("cane", "pesca", "ffd23a", right=(1.55, -1.3, 2.5, "aperta"), left=(-1.5, -0.6, 2.9, "aperta"), legs="corsa", mouth="urlo", open_=0.85, pants="4a5ad8", trim="ffffff", look=(-0.4, -1, 0.1), brows="triste")
    with posed((-2.0, 2.2, 0), (0, 8, 0), 0.75):
        nobile("rana", "menta", "b8305a", right=(1.5, -0.8, 3.0, "presa"), left=(-1.4, -0.5, 2.0, "aperta"), legs="corsa", mouth="riso", open_=0.7)
        corona((1.6, -1.0, 3.2), (0, 20, 0), 0.6)
    piccione((-0.35, 4.6, 0), 1.0, 0)
    drops(((2.0, -1.5, 5.0), (1.6, -1.5, 5.6)), 1.4)
    return view((0, 0, 2.75), 62)


def card_8():
    """Talamino Terzo in Linea: terzo anche sul podio. Gareggiava da solo."""
    salone("reale", segni=((2.3, 6.6, 1.6, 2.0),), tende="d83a5a")
    yield
    for x, h, w, n, c in ((-2.3, 1.7, 1.6, "2", "f8f0ff"), (-0.6, 2.4, 1.8, "1", "f8f0ff"), (1.15, 1.0, 1.9, "3", "ffd23a")):
        box("podio", (w, 1.5, h), flat(c, coat=0.3), (x, 0.1, h / 2), bevel=0.05)
        digits((x, -0.72, h / 2), n, 0.8, "8a3a9a", 0)
    with posed((1.15, 0.1, 1.0), (0, 5, -6), 0.92):
        c = nobile("topo", "ardesia", "ff7a4a", right=(1.55, -0.8, 3.9, "presa"), left=(-1.5, -0.8, 3.9, "aperta"), mouth="riso", open_=0.95, wig=None)
        corona(c.top(0, 0.02), (0, 6, 0), 0.6, CARTONE)
        ball("medaglia", (0, -1.05, 1.55), (0.27, 0.08, 0.27), flat("e0884a", coat=0.9))
        lathe("coppa", [(0, 0), (0.35, 0), (0.1, 0.18), (0.1, 0.4), (0.5, 0.7), (0.55, 1.2), (0, 1.2)], flat("e0884a", coat=0.9), (1.55, -1.0, 4.05))
    for x, z, c in ((-2.4, 4.4, "ffd23a"), (-1.6, 5.6, "ff9ab8"), (-0.4, 4.7, "8fd0f0"), (0.2, 6.3, "ffd23a"), (-2.6, 6.6, "8fd0f0"), (2.6, 6.2, "ff9ab8")):
        box("coriandolo", (0.24, 0.05, 0.15), flat(c), (x, -1.0, z), (0, x * 40, 0), bevel=0.01)
    return view((-0.2, 0, 3.0), 62)


def card_9():
    """Patccodorso Senza Feudo: cerca le sue terre sulla mappa. Era una briciola."""
    archivio("bottiglia", seed=8)
    yield
    tavolo((0, -1.3, 0), 4.2, 1.6, 1.3, "9a4a3a")
    with posed((-0.25, 0.5, 0), (0, 0, 0)):
        nobile("caprone", "cielo", "d83a5a", right=(1.45, -1.6, 2.6, "presa"), left=(-1.5, -1.9, 1.55, "aperta"), mouth="boh", open_=0.75, look=(0.45, -1, -0.8), legs=None, brows="triste")
    lente = empty((1.0, -2.0, 2.95), (0, 24, 0))
    tube("lente", [(math.cos(i * math.tau / 24) * 0.75, 0, math.sin(i * math.tau / 24) * 0.75, 0.12) for i in range(25)], oro(), per=2).parent = lente
    lathe("vetro", [(0, 0), (0.72, 0), (0.72, 0.04), (0, 0.04)], flat("c8f0ff", coat=0.4), (0, 0.05, 0), (90, 0, 0), parent=lente)
    ball("briciola", (0, -0.12, 0.0), (0.24, 0.06, 0.2), flat("e8743c")).parent = lente
    tube("manico", [(0, 0, -0.75, 0.12), (0, 0, -1.6, 0.14)], flat("5a3048"), per=2).parent = lente
    mappa = empty((-0.3, -1.95, 1.62), (-62, 0, 4))
    box("mappa", (3.0, 0.05, 1.7), flat("ffe6b0"), parent=mappa, bevel=0.02)
    for x, z, w, h, col in ((-0.9, 0.2, 0.42, 0.45, "8fc86a"), (-0.1, -0.25, 0.4, 0.36, "ff9ab8"), (0.45, 0.35, 0.36, 0.32, "8fd0f0"), (-0.65, -0.5, 0.3, 0.22, "ffc04a")):
        ball("terra", (x, -0.04, z), (w, 0.03, h), flat(col)).parent = mappa
    return view((0, 0, 2.9), 65)


def card_10():
    """Sgrambabrax Senza Feudo: il fossato è gonfiabile. I coccodrilli pure."""
    parco("a8e4ff", "7ac85a", hills="58b068")
    yield
    for i, c in enumerate(("ff6a9a", "ffd23a", "4ac0ff")):
        tube("piscina", [(math.cos(a * math.tau / 24) * 2.75, -0.2 + math.sin(a * math.tau / 24) * 1.9, 0.2 + i * 0.34, 0.24) for a in range(25)], flat(c, coat=0.7), per=2)
    lathe("acqua", [(0, 0.8), (2.6, 0.8), (2.6, 0.85), (0, 0.85)], flat("8fe4ff", coat=0.8), (0, -0.2, 0)).scale = (1, 0.69, 1)
    with posed((0.45, 0.35, 0.35), (0, 0, -8), 0.92):
        c = nobile("conte", "cipria", "3aa88a", bare=True, right=(1.5, -0.9, 3.4, "presa"), left=(-1.55, -1.1, 2.1, "aperta"), legs=None, L=0.4, mouth="denti", open_=0.55, brows="giu", wig="riccioli")
        corona(c.top(0, 0.22), (0, 6, 0), 0.75, CARTONE)
        argenteria((1.55, -1.1, 3.7), rot=(0, 14, 0), size=1.25)
    # il coccodrillo
    m = flat("4fc86a", coat=0.7)
    tube("coccodrillo", [(-0.6, -1.0, 1.0, 0.2), (-1.4, -1.1, 1.05, 0.38), (-2.2, -1.25, 1.15, 0.24), (-2.6, -1.35, 1.2, 0.16)], m)
    for s in (-1, 1):
        ball("occhio", (-1.55, -1.25 + s * 0.17, 1.48), 0.17, flat(WHITE))
        ball("pupilla", (-1.6, -1.37 + s * 0.17, 1.5), 0.08, flat(INK))
    for i in range(4):
        tube("dente", [(-1.95 - i * 0.17, -1.52, 1.12, 0.06), (-1.95 - i * 0.17, -1.55, 0.95, 0.01)], flat(WHITE), per=2, seg=8)
    ball("palla", (1.75, -1.35, 1.1), 0.4, flat("ff7a4a", coat=0.6))
    return view((-0.05, 0, 2.7), 62)


def card_11():
    """Blabiffo il Pignorato: hanno messo il cartellino a tutto. Anche al naso."""
    salone("ocra", segni=((-2.4, 6.0, 1.7, 2.1), (2.4, 6.4, 1.5, 1.8)))
    yield
    c = nobile("conte", "avorio", "4a5ad8", right=(1.6, -0.9, 1.7, "aperta"), left=(-1.6, -0.9, 1.7, "aperta"), mouth="muso", open_=0.8, brows="triste", look=(0, -1, -0.5), wig="riccioli", pupil=0.36, hs=1.08)
    n = c.front(c.c.x, c.c.z - 0.2, 0.15)
    cartellino((n.x + 0.02, n.y - 0.12, n.z - 0.78), (0, 6, 0), 0.72)
    for x, y, z, r, s in ((1.65, -1.2, 0.85, -8, 0.7), (-1.65, -1.2, 0.85, 8, 0.7), (0.95, -0.95, 5.0, -14, 0.65), (-0.6, -1.2, 0.3, 12, 0.5), (-1.15, -0.95, 4.7, 16, 0.55)):
        cartellino((x, y, z), (0, r, 0), s)
    return view((0, 0, 2.85), 70)


def card_12():
    """Gnobildo Terzo in Linea: in linea con la camicia e il calzino. Asciuga anche lui."""
    parco("ffd8e4", "8ad06a", siepi=False, hills="6ab070")
    yield
    tube("filo", [(-4, 0, 6.05, 0.05), (0, 0, 5.75, 0.05), (4, 0, 6.05, 0.05)], flat(INK))
    with posed((0.95, -0.1, 1.05), (0, -4, -6), 0.98):
        nobile("maiale", "cipria", "3a9ad8", right=(1.35, -0.8, 1.6, "aperta"), left=(-1.35, -0.8, 1.6, "aperta"), legs="appeso", mouth="muso", open_=0.4, brows="su", look=(-0.4, -1, -0.2))
    for x in (0.0, 1.35):
        box("molletta", (0.17, 0.3, 0.75), flat("ffd23a"), (x, -0.15, 5.75), (0, 8, 0), bevel=0.03)
    # la camicia e il calzino
    block("camicia", (-1.55, 0, 4.55), (0.6, 0.12, 0.95), flat("8f6ae8"), n=4).name = "camicia"
    for s in (-1, 1):
        tube("manica", [(-1.55 + s * 0.45, 0, 5.25, 0.2), (-1.55 + s * 0.85, -0.05, 4.50, 0.19), (-1.55 + s * 0.8, -0.05, 3.70, 0.18)], flat("8f6ae8"), squash=0.6)
    for i in range(3):
        ball("bottone", (-1.55, -0.14, 5.10 - i * 0.45), 0.07, flat(WHITE))
    tube("calzino", [(-0.42, 0, 5.70, 0.2), (-0.42, 0, 4.80, 0.21), (-0.42, -0.1, 4.40, 0.24), (-0.1, -0.2, 4.25, 0.2)], flat("ff6a5a"))
    ball("buco", (-0.03, -0.35, 4.27), (0.12, 0.08, 0.12), flat("ffc8b0"))
    for x in (-2.0, -1.1, -0.45):
        box("molletta", (0.13, 0.18, 0.5), flat("ffd23a"), (x, -0.08, 5.8), (0, 0, 0), bevel=0.02)
    drops(((0.6, -0.6, 0.55), (1.35, -0.6, 0.25), (-0.3, -0.5, 3.7)), 1.5)
    return view((-0.1, 0, 3.35), 60)


def card_13():
    """Taneffo il Decaduto: il busto di famiglia è caduto. Il naso adesso è di scorta."""
    galleria("reale", ((-2.4, 6.6, "gatto", "lilla"), (2.4, 6.6, "gufo", "ruggine")))
    yield
    piedistallo((0, 0.3, 0), 1.5, 2.0, "fff4e4")
    with posed((0, 0.1, -0.35), (0, 9, 0), 1.18):
        nobile("conte", "menta", "a0eacb", L=0.9, th=0.7, tw=0.95, legs=None, mouth="muso", open_=0.5, brows="su", wig="lunga", wigc="d8f4e4", nose=False, jabot=False, bare=True, blush=False, pants=None)
        # il naso di carota tenuto col cerotto
        tube("carota", [(0.0, -0.95, 3.2, 0.21), (0.35, -1.5, 3.12, 0.15), (0.75, -1.95, 3.05, 0.03)], flat("ff8a34"))
        bandaid((0.0, -1.2, 3.42), (-24, 10, 6), 0.8)
    topino((1.75, -1.4, 0), 1.0, -18, up=1, look=(-0.4, -1, 0.7))
    tube("colla", [(1.2, -1.75, 1.05, 0.17), (1.05, -1.8, 1.5, 0.15), (1.0, -1.8, 1.72, 0.05)], flat("ffd23a", coat=0.6))
    ball("nasino", (-1.35, -1.6, 0.2), (0.25, 0.4, 0.22), flat("a0eacb", coat=0.5), (0, 0, 40))
    return view((0.05, 0, 3.05), 66)


def card_14():
    """Butodorso Terzo in Linea: sotto l'ermellino sono in tre. Lui è quello che regge."""
    salone("petrolio", segni=((-2.6, 6.4, 1.5, 2.0), (2.6, 6.0, 1.5, 2.0)))
    yield
    # il mantello lungo tutti e tre
    red = flat("d8304c", coat=0.2)
    lathe("mantello", [(1.75, 0.0), (1.6, 0.9), (1.25, 2.6), (0.85, 4.6), (0.65, 5.1)], red, (0, 0.55, 0)).scale = (1, 0.7, 1)
    with posed((0, -0.55, 0.05), (0, 0, 0), 0.72):
        nobile("cane", "pesca", None, right=(1.9, -0.7, 2.2, "aperta"), left=(-1.9, -0.7, 2.2, "aperta"), legs=None, L=0.3, th=0.5, mouth="denti", open_=0.9, brows="triste", look=(0, -1, 0.6), jabot=False, hs=1.15)
    topino((0, -0.55, 2.55), 1.35, 0, "ffd8a8", up=0.8)
    with posed((0, -0.45, 4.35), (0, -6, 0), 0.72):
        ball("testa", (0, 0, 0.9), (0.85, 0.8, 0.85), flat("fff4e4", coat=0.3))
        for s in (-1, 1):
            tube("orecchio", [(s * 0.45, 0, 1.5, 0.3), (s * 0.65, 0, 2.05, 0.04)], flat("fff4e4"))
            k.lids("ffe8d0")
            k.eye((s * 0.34, -0.62, 1.05), 0.27, (0, -1, 0.1), k.skin("p"), 0.45, tilt=0)
        ball("naso", (0, -0.82, 0.78), 0.1, flat("ff7f96"))
        tube("bocca", [(-0.2, -0.78, 0.6, 0.03), (0, -0.82, 0.54, 0.04), (0.2, -0.78, 0.6, 0.03)], flat(INK))
        corona((0, 0, 1.68), (0, 5, 0), 0.72)
    ermellino([(-1.62, -0.45, 0.35), (-1.15, -0.55, 2.4), (-0.75, -0.6, 4.3), (0, -0.95, 4.65), (0.75, -0.6, 4.3), (1.15, -0.55, 2.4), (1.62, -0.45, 0.35)], 0.24)
    return view((0, 0, 3.15), 63)


def card_15():
    """Patganocchio dei Debiti Antichi: il conto parte dal medioevo. È ancora alla lettera A."""
    archivio("granata", seed=3)
    yield
    with posed((0, 0.2, 0)):
        nobile("gufo", "ruggine", "3f8ad8", right=(1.2, -1.45, 2.25, "presa"), left=(-1.2, -1.45, 2.25, "presa"), mouth="urlo", open_=0.98, pupil=0.28, look=(0, -1, -0.7), wig="misera", hs=1.1)
    srotolo(0, -1.75, 2.3)
    return view((0, 0, 2.8), 67)


def card_16():
    """Zumnezilla del Monte dei Pegni: l'argenteria di famiglia. Una forchetta, ma di famiglia."""
    pegni("petrolio", seed=2)
    yield
    with posed((-0.45, -0.3, 0), (0, 0, 10)):
        c = dama("maiale", "cipria", "8a4ad8", motif="pois", right=(1.3, -1.2, 3.0, "presa"), left=(-1.4, -1.0, 2.1, "aperta"), mouth="muso", open_=0.55, brows="su", look=(0.6, -1, 0), wig="torre")
        piume(cresta(c, -0.15), 3, 0.7)
    argenteria((1.25, -1.6, 3.6), rot=(0, 10, 0), size=1.75)
    sparks((1.6, -1.8, 5.1), 0.4)
    cartellino((1.95, -1.6, 2.55), (0, -10, 0), 0.75)
    return view((0.05, 0, 3.15), 61)


def card_17():
    """Patbipone dei Debiti Antichi: risponde a una cambiale di secoli fa. Con la stessa piuma."""
    archivio("notte", seed=5)
    yield
    with posed((0, 0.4, 0)):
        nobile("caprone", "ardesia", "c8504c", right=(1.35, -1.7, 2.1, "presa"), left=(-1.45, -1.6, 1.6, "aperta"), legs=None, mouth="boh", open_=0.35, brows="triste", look=(0.4, -1, -0.6))
    tavolo((0, -1.4, 0), 4.3, 1.5, 1.3, "a85a3c")
    box("foglio", (1.7, 1.0, 0.05), flat("ffe6b0"), (0.2, -1.6, 1.33), (0, 0, 6), bevel=0.01)
    for i in range(3):
        box("riga", (1.2, 0.07, 0.02), flat("b07a58"), (0.15, -1.9 + i * 0.22, 1.37), (0, 0, 6), bevel=0.003)
    tube("penna", [(0.95, -2.0, 1.45, 0.03), (1.3, -1.95, 2.3, 0.05), (1.75, -1.9, 3.1, 0.05)], flat(WHITE))
    ball("piuma", (1.6, -1.9, 2.85), (0.26, 0.07, 0.75), flat(WHITE), (0, 24, 0))
    lathe("calamaio", [(0, 0), (0.32, 0), (0.32, 0.3), (0.16, 0.4), (0.2, 0.5), (0, 0.5)], flat("4a5ad8", coat=0.7), (1.75, -1.65, 1.3))
    candelabro((-1.7, -1.4, 1.3), 0.85, bracci=1)
    cobweb((-2.0, -0.5, 5.3), 0.95, (0, 0, 0))
    for a, b in (((-0.6, -0.8, 4.75), (-1.55, -1.4, 3.4)), ((1.45, -0.5, 4.2), (2.4, -0.6, 1.4))):
        tube("filo", [(*a, 0.035), (*((V(a) + V(b)) / 2 + V((0, 0, -0.35))), 0.035), (*b, 0.035)], flat("f0ecff"), seg=6)
    return view((0, 0, 2.85), 66)


def card_18():
    """Tafobrax del Salone Vuoto: senza mobili, la pista di pattinaggio più elegante del ducato."""
    salone("cipria", segni=((-2.6, 6.2, 1.5, 2.0), (0, 6.8, 1.5, 1.9), (2.6, 6.2, 1.5, 2.0)))
    yield
    with posed((0.1, -0.2, 0.25), (0, 15, 0)):
        c = nobile("rana", "menta", "3a4ac8", right=(1.9, -0.7, 3.0, "aperta"), left=(-1.9, -0.7, 2.9, "aperta"), legs=((-1.35, 0.1, 1.05), (0.15, -0.2, 0.2)), mouth="riso", open_=0.6, look=(0.4, -1, 0))
        cilindro(c.top(0, 0.05), (0, -10, 0), 0.72)
        for (x, y, z), r in (((-1.35, -0.05, 0.72), 0), ((0.15, -0.35, -0.13), 0)):
            for q in (-0.28, 0.28):
                lathe("rotella", [(0, -0.09), (0.17, -0.09), (0.17, 0.09), (0, 0.09)], flat("ffd23a", coat=0.6), (x - 0.13, y + q, z), (0, 90, 0), seg=16)
                lathe("rotella", [(0, -0.09), (0.17, -0.09), (0.17, 0.09), (0, 0.09)], flat("ffd23a", coat=0.6), (x + 0.13, y + q, z), (0, 90, 0), seg=16)
    wind(((-3.0, -1.9, 1.7), (-3.1, -1.7, 2.9), (-2.9, -2.0, 4.0)), "ffffff", -1.0)
    return view((0.15, 0, 2.8), 59)


def card_19():
    """Morneldo il Blasonato: le mutande a pois, in campo giallo. Le portano da generazioni."""
    salone("bottiglia", segni=(), tende="c8304c")
    yield
    with posed((-0.2, 0.5, 0), (0, 0, 0)):
        nobile("cane", "pesca", "8a4ad8", right=(1.45, -1.25, 1.7, "presa"), left=(-1.3, -1.35, 2.0, "presa"), mouth="riso", open_=0.45, brows="su", wig="riccioli", look=(0, -1, 0.2))
    t = scudo((0.15, -1.75, 1.5), 1.25, (-6, 4, 0), "3aa8c8", "ffd23a")
    m = flat("e8486a")
    box("elastico", (1.34, 0.16, 0.2), flat(WHITE), (0, -0.42, 0.5), parent=t, bevel=0.04)
    box("mutande", (1.3, 0.14, 0.5), m, (0, -0.4, 0.2), parent=t, bevel=0.05)
    for q in (-1, 1):
        box("gamba", (0.68, 0.14, 0.62), m, (q * 0.37, -0.4, -0.25), (0, -q * 9, 0), parent=t, bevel=0.05)
    for x, z in ((-0.42, 0.2), (0.0, 0.18), (0.42, 0.22), (-0.55, -0.2), (0.2, -0.2)):
        ball("pois", (x, -0.49, z), (0.1, 0.03, 0.1), flat(WHITE)).parent = t
    box("toppa", (0.3, 0.06, 0.28), flat("8fd86a"), (0.52, -0.5, -0.3), (0, 12, 0), parent=t, bevel=0.02)
    return view((0, 0, 2.75), 69)


def card_20():
    """Bufodorso il Decaduto: tende il cilindro con distacco. Esce una falena, con più distacco."""
    cielo("ffb88a")
    box("muro", (40, 0.4, 12), flat("b85a6c"), (0, 5.5, 6), bevel=0.02)
    rng = random.Random(4)
    for i in range(26):
        box("mattone", (0.95, 0.06, 0.4), flat(rng.choice(("d87a80", "a04a60"))), (rng.uniform(-4, 4), 5.28, rng.uniform(1, 9)), bevel=0.02)
    box("marciapiede", (60, 60, 0.3), flat("a89cc4"), (0, -4, -0.15), bevel=0.02)
    yield
    with posed((-0.2, 0, 0), (0, 0, 8)):
        nobile("conte", "pesca", "2f9a78", right=(1.45, -1.5, 2.0, "presa"), left=(-1.45, -0.9, 2.3, "aperta"), legs="seduto", L=0.5, mouth="muso", open_=0.35, brows="su", look=(-0.3, -1, 0.2), wig="riccioli", monocolo=1)
        box("toppa", (0.42, 0.08, 0.4), flat("ffd23a"), (-0.62, -0.72, 1.35), (0, 10, -20), bevel=0.02)
    with posed((1.4, -2.0, 1.75), (24, 180, 0), 0.85):
        cilindro((0, 0, 0), buco=False)
    ball("vuoto", (1.4, -2.05, 1.8), (0.52, 0.4, 0.06), flat("5a2a48"))
    falena((1.55, -2.0, 2.75), 1.15, 14)
    tube("volo", [(1.45, -2.0, 2.0, 0.02), (1.75, -2.0, 2.2, 0.03), (1.4, -2.0, 2.4, 0.02)], flat(WHITE, glow=1), seg=6)
    return view((0.1, 0, 2.35), 68)


def card_21():
    """Plotozilla del Salone Vuoto: parla con l'eco. L'eco gli dà ragione, ma chiede un prestito."""
    salone("petrolio", segni=((2.6, 5.6, 1.5, 2.1), (0.7, 6.6, 1.2, 1.5)), colonne=(-3.6,))
    yield
    with posed((-1.0, -0.2, 0), (0, -4, 34)):
        dama("gufo", "ruggine", "ff8ab0", motif="righe", right=(0.95, -1.75, 3.0, "aperta"), left=(-0.95, -1.75, 3.0, "aperta"), mouth="urlo", open_=0.85, wig="misera", look=(0, -1, 0.2))
    for i, r in enumerate((0.55, 1.15, 1.75)):
        tube("eco", [(0.55 + r * math.cos(a) * 1.05, -1.6, 3.5 + r * math.sin(a), 0.07 + 0.02 * i) for a in (-0.75, -0.4, 0, 0.4, 0.75)], flat(("fff0a0", "ffd23a", "ff9a4a")[i], glow=1), seg=8)
    return view((0, 0, 2.95), 63)


def card_22():
    """Bronmino dell'Asta Giudiziaria: aggiudicato! Il pollice, per la precisione."""
    asta("porpora", podio=False)
    yield
    box("leggio", (3.4, 1.3, 1.7), flat("8c4a34", coat=0.4), (0, -1.1, 0.85), bevel=0.08)
    box("piano", (3.8, 1.5, 0.2), oro(), (0, -1.15, 1.75), bevel=0.05)
    with posed((0, 0.4, 0.4)):
        nobile("maiale", "cipria", "4a5ad8", right=(1.65, -0.9, 3.9, "aperta"), left=(-1.25, -1.6, 1.75, "aperta"), legs=None, mouth="urlo", open_=0.98, pupil=0.26, wig="riccioli", look=(-0.3, -1, -0.4))
    with posed((-1.1, -1.75, 2.35), (0, 0, 0)):
        martelletto((0, 0, 0), (0, -62, 0), 1.0)
    ball("pollice", (-0.45, -1.95, 2.05), (0.2, 0.2, 0.3), flat("ff4a4a", coat=0.6), (0, 30, 0))
    strokes((-0.9, -2.0, 2.4), (40, 75, 110, 145, 180), 0.75, 1.25, "fff04a")
    drops(((-1.3, -1.4, 4.3), (1.3, -1.4, 4.6)), 1.5)
    return view((0, 0, 3.0), 64)


def card_23():
    """Sgraganocchio il Blasonato: il leone dello stemma ha chiesto il riposo settimanale."""
    salone("ocra", segni=((-2.6, 6.4, 1.4, 1.8),))
    yield
    scudo((0.85, 1.1, 4.3), 1.75, (0, 0, 0), "4a5ad8", "e8486a")
    # la sagoma vuota
    with posed((-0.5, -0.6, 0), (0, 0, 8)):
        mane = flat("d8682c")
        beast([((0, -0.1, 3.3), (0.95, 0.85, 0.85)), ((0, 0, 1.6), (0.75, 0.62, 1.0)), ((-0.24, -0.9, 3.0), (0.3, 0.26, 0.22)), ((0.24, -0.9, 3.0), (0.3, 0.26, 0.22)), ((-0.45, -0.35, 0.18), (0.34, 0.5, 0.2)), ((0.45, -0.35, 0.18), (0.34, 0.5, 0.2))],
              [[(q * 0.42, 0, 1.0, 0.3), (q * 0.45, -0.1, 0.3, 0.24)] for q in (-1, 1)] + [[(0.4, 0.5, 0.9, 0.14), (1.3, 0.5, 0.8, 0.12), (1.7, 0.3, 1.7, 0.1)]], "orospento", ((-0.36, 3.5, 0.3), (0.36, 3.5, 0.3)), ("grande", 0, 2.72, 0.34, 0.24),
              (((1.35, -0.8, 4.35), "aperta", (0.55, 0, 2.2)), ((-1.4, -1.1, 2.0), "presa", (-0.55, 0, 2.2))), open_="dorme")
        for i in range(12):
            a = i * math.tau / 12
            ball("criniera", (math.cos(a) * 1.0, 0.15, 3.35 + math.sin(a) * 0.92), 0.4, mane)
        ball("naso", (0, -1.2, 3.18), (0.18, 0.1, 0.13), flat(INK, coat=0.7))
        ball("ciuffo", (1.7, 0.3, 1.8), (0.22, 0.2, 0.3), mane)
        nightcap((0, 0, 4.15), 0.72, "8a4ad8", 1)
        for q in (-1, 1):
            ball("pantofola", (q * 0.45, -0.55, 0.24), (0.42, 0.55, 0.28), flat("ff7ab0"))
            ball("pompon", (q * 0.45, -0.95, 0.48), 0.17, flat(WHITE))
        box("cuscino", (1.0, 0.3, 0.75), flat("fff4e4"), (-1.6, -1.2, 1.9), (0, 16, 0), bevel=0.14)
    return view((0.15, 0, 3.05), 63)


def card_24():
    """Blambamino dell'Asta Giudiziaria: lotto numero quattro, parzialmente funzionante."""
    asta("reale", podio=False)
    yield
    piedistallo((0, 0, 0), 1.35, 2.1, n="4")
    with posed((0, 0, 1.35), (0, 0, 0), 0.95):
        c = dama("conte", "cipria", "3ac0a0", motif="toppe", right=(1.5, -0.8, 1.6, "aperta"), left=(-1.35, -0.9, 3.5, "aperta"), mouth="riso", open_=0.4, brows="su", look=(-0.3, -1, 0.1), wig="lunga")
        piume(c.top(0.3, 0.35), 2, 0.75, ("ff6a5a", "ffd23a"), 0.3)
    for x in (-2.35, 2.35):
        paletta((x, -1.7, 1.55), "9" if x < 0 else "2", (0, x * 5, 0), 0.95)
    return view((0, 0, 3.35), 60)


def card_25():
    """Bulauro del Monte dei Pegni: impegna il dente d'oro. Ce l'ha ancora in bocca."""
    pegni("granata", seed=6)
    yield
    c = nobile("rana", "salvia", "ffb43a", right=(1.55, -1.1, 4.5, "presa"), left=(-1.5, -0.9, 1.8, "aperta"), mouth="urlo", open_=0.95, pupil=0.3, look=(0.4, -1, 0.5), hs=1.1)
    ball("dente", (0.35, c.front(0.35, c.mz + 0.24).y - 0.05, c.mz + 0.18), (0.18, 0.14, 0.24), oro(1.0))
    tube("spago", [(0.35, -1.2, c.mz + 0.1, 0.035), (0.95, -1.7, c.mz + 0.2, 0.035), (1.55, -1.4, 4.5, 0.035)], flat(WHITE), seg=8)
    sparks((0.75, -1.5, c.mz + 0.05), 0.28)
    return view((0, 0, 2.65), 71)


def card_26():
    """Gnobizilla del Castello Ipotecato: gonfiabile, dieci minuti a testa. Poi tocca ai bambini."""
    parco("ffe0a0", "7ac86a", siepi=False, hills="e8a45c", nuvole=())
    yield
    pink, blue = flat("ff6a9a", coat=0.6), flat("4ab0ff", coat=0.6)
    block("base", (0, 1.0, 0.6), (3.2, 2.2, 0.6), flat("ffd23a", coat=0.6), n=4)
    for s in (-1, 1):
        tube("torre", [(s * 2.6, 2.0, 0.8, 0.75), (s * 2.6, 2.0, 4.6, 0.75)], blue)
        lathe("tetto", [(0.95, 0), (0.85, 0.4), (0.3, 1.5), (0, 1.8)], pink, (s * 2.6, 2.0, 5.0))
        tube("bordo", [(s * 2.75, 0.8, 1.35, 0.34), (s * 2.75, -0.9, 1.3, 0.34)], pink)
    for z in (1.6, 2.5, 3.4):
        tube("muro", [(-2, 2.3, z, 0.55), (2, 2.3, z, 0.55)], (pink, blue)[int(z * 10) % 2])
    with posed((0.1, 0.1, 2.3), (0, -14, 0), 0.92):
        c = nobile("topo", "ardesia", "e8483c", right=(1.75, -0.8, 3.4, "aperta"), left=(-1.75, -0.8, 3.3, "aperta"), legs="salto", mouth="riso", open_=0.9)
        corona(c.top(0.1, 0.55), (0, 18, 0), 0.72)
    strokes((0.3, -0.8, 1.95), (215, 270, 325), 0.2, 0.75, "ffffff")
    return view((0, 0, 3.3), 57)


def card_27():
    """Rizzipone dei Debiti Antichi: il creditore è un piccione, ma ha la memoria lunga."""
    salone("notte", segni=((-2.5, 6.2, 1.6, 2.2), (2.6, 6.6, 1.5, 1.8)), ragno=1)
    yield
    # l'armatura, con dentro lui
    st = flat("b8c4e4", coat=0.9)
    with posed((0.35, 0.2, 0)):
        for s in (-1, 1):
            tube("gamba", [(s * 0.42, 0, 1.6, 0.34), (s * 0.45, -0.05, 0.9, 0.27), (s * 0.45, 0, 0.3, 0.3)], st)
            ball("scarpa", (s * 0.45, -0.35, 0.18), (0.32, 0.6, 0.2), st)
            ball("spallaccio", (s * 1.05, 0, 3.0), (0.48, 0.5, 0.42), st)
            tube("braccio", [(s * 1.15, 0, 2.8, 0.27), (s * 1.35, -0.2, 2.0, 0.23), (s * 1.0, -0.75, 1.65, 0.24)], st)
        block("corazza", (0, 0, 2.4), (0.95, 0.7, 0.9), st, n=2.8, taper=-0.1)
        for s in (-1, 1):
            ball("ginocchio", (s * 0.45, -0.22, 0.95), (0.26, 0.2, 0.26), oro())
            ball("gomito", (s * 1.36, -0.25, 2.0), (0.26, 0.26, 0.26), oro())
        box("costola", (0.12, 0.1, 1.3), oro(), (0, -0.72, 2.45), bevel=0.04)
        lathe("cintura", [(0.8, -0.13), (1.0, -0.13), (1.0, 0.13), (0.8, 0.13)], oro(), (0, 0, 1.6)).scale = (1, 0.75, 1)
        lathe("elmo", [(0.98, -0.75), (1.05, -0.4), (1.02, 0.2), (0.75, 0.8), (0, 1.1)], st, (0, 0, 4.2))
        ball("buio", (0, -0.62, 4.15), (0.86, 0.52, 0.66), flat("3a2a58"))
        k.lids("ffb98a", "c45c58")
        for s in (-1, 1):
            k.eye((s * 0.33, -0.95, 4.22), 0.29, (-0.6, -1, -0.5), k.skin("p"), 0.95, pupil=0.34)
        tube("celata", [(-1.0, -0.35, 4.75, 0.13), (0, -1.15, 4.85, 0.16), (1.0, -0.35, 4.75, 0.13)], oro())
        piume((0, 0.1, 5.2), 3, 0.75, ("e8486a", "ffd23a", "e8486a"))
    piccione((-1.85, -1.5, 0), 1.35, 30, hat="cilindro", look=(0.8, -1, 0.5))
    bolletta((-0.95, -2.0, 1.1), (0, 10, 0), 0.8)
    drops(((1.75, -1.0, 4.8), (1.65, -1.0, 4.1)), 1.4)
    return view((-0.05, 0, 3.05), 62)


def card_28():
    """Ciczzizilla il Blasonato: lucida lo stemma ogni mattina. Poi ci cuoce le uova."""
    salone("cipria", segni=((2.5, 6.0, 1.5, 2.0),))
    yield
    with posed((0.3, 0, 0), (0, 0, 14)):
        dama("rana", "salvia", "5a4ad8", motif="pois", right=(1.4, -1.0, 3.3, "aperta"), left=(-1.45, -1.3, 2.1, "presa"), mouth="riso", open_=0.5, look=(-0.5, -1, -0.4), wig=None)
        piume((0.35, 0, 4.3), 3, 0.85, ("ffd23a", "ff8ab0", "ffd23a"), 0.2)
    # la padella-stemma
    p = empty((-1.35, -1.95, 2.35), (0, -16, 0), 1.05)
    lathe("padella", [(0, 0.1), (0.95, 0.1), (1.12, -0.18), (1.2, -0.14), (1.0, 0.2), (0, 0.2)], flat("4a5478", coat=0.8), rot=(90, 0, 0), parent=p)
    tube("manico", [(0, 0, -1.1, 0.13), (0, 0, -2.3, 0.16)], flat("e2563a", coat=0.5), per=2).parent = p
    ball("albume", (0.05, -0.18, 0.05), (0.62, 0.07, 0.5), flat(WHITE)).parent = p
    ball("tuorlo", (0.1, -0.26, 0.08), (0.24, 0.13, 0.24), flat("ffb02e", coat=0.8)).parent = p
    ball("straccio", (-0.75, -2.4, 1.95), (0.42, 0.18, 0.34), flat("ffe45a"), (0, 24, 0))
    sparks((-2.0, -2.2, 3.7), 0.42)
    return view((-0.15, 0, 2.95), 64)


def card_29():
    """Gruccotto del Monte dei Pegni: si è impegnato da solo. In vetrina, di tre quarti."""
    cielo("ff9a7a")
    box("facciata", (40, 0.4, 14), flat("2f7a86"), (0, 4.2, 7), bevel=0.02)
    box("marciapiede", (40, 26, 0.3), flat("b8a8d0"), (0, -4, -0.15), bevel=0.02)
    for i in range(7):
        box("tendalino", (1.0, 1.6, 0.14), flat((RED, WHITE)[i % 2]), ((i - 3) * 1.0, 0.6, 6.7), (-24, 0, 0), bevel=0.02)
    yield
    box("fondo", (5.0, 0.1, 5.0), flat("ffdca0"), (0, 2.4, 3.5), bevel=0.01)
    box("davanzale", (5.6, 2.4, 1.1), flat("8c4a34", coat=0.4), (0, 0.9, 0.55), bevel=0.06)
    for x in (-2.55, 2.55):
        box("montante", (0.3, 0.3, 5.2), oro(), (x, -0.2, 3.6), bevel=0.05)
    box("architrave", (5.4, 0.3, 0.3), oro(), (0, -0.2, 6.2), bevel=0.05)
    with posed((0.35, 0.8, 1.1), (0, 0, -22), 0.88):
        c = nobile("gatto", "lilla", "e8486a", right=(1.5, -0.8, 1.9, "aperta"), left=(-1.45, -1.0, 3.6, "aperta"), mouth="riso", open_=0.55, brows="su", look=(-0.4, -1, 0))
        cilindro(c.top(0, 0.0), (0, 10, 0), 0.62)
    cartellino((0.35, -0.55, 2.35), (0, 6, 0), 0.8, testo="3")
    salvadanaio((-1.65, 0.3, 1.1), size=0.75)
    lathe("vaso", [(0, 0), (0.25, 0), (0.45, 0.5), (0.2, 0.95), (0.3, 1.15), (0, 1.15)], flat("4ac0b8", coat=0.6), (1.95, 0.4, 1.1))
    for a, b in (((-2.3, 5.6), (-1.6, 4.4)), ((-1.8, 5.8), (-1.3, 5.0))):
        tube("riflesso", [(a[0], -0.4, a[1], 0.05), (b[0], -0.4, b[1], 0.05)], flat(WHITE, glow=1), per=2, seg=6)
    return view((0, 0, 3.3), 60)


def card_30():
    """Zumbignac il Decaduto: il pavimento è lucidissimo. Era l'ultima cera."""
    salone("menta", segni=((-2.4, 6.4, 1.6, 2.0), (2.4, 6.6, 1.6, 2.0)))
    yield
    with posed((1.35, -0.2, 1.35), (0, -58, 0), 0.92):
        maggiordomo("conte", "avorio", right=(1.75, -0.9, 3.3, "aperta"), left=(-1.65, -0.9, 3.1, "aperta"), legs=((-0.75, -0.7, 0.35), (0.75, -0.5, -0.1)), mouth="oh", open_=0.98, pupil=0.28, baffi="su")
    campana((1.5, -1.5, 4.5), 0.8, "7ad04a", 0.75)
    ball("saponetta", (1.6, -1.6, 0.15), (0.45, 0.3, 0.15), flat("ff9ac8", coat=0.8))
    wind(((-0.4, 0.9, 0.15), (-0.1, 1.0, 0.5)), "ffffff", -1.7)
    return view((0, 0, 2.75), 62)


def card_31():
    """Spefotto dell'Asta Giudiziaria: rilancia sul proprio cilindro. Contro sé stesso."""
    asta("bottiglia", x=-2.2)
    yield
    with posed((-0.35, 0, 0), (0, 0, 6)):
        nobile("cane", "pesca", "c8408c", right=(1.45, -0.9, 4.1, "presa"), left=(-1.5, -0.9, 4.0, "presa"), mouth="urlo", open_=0.95, brows="giu", pupil=0.34)
    paletta((1.15, -1.1, 5.35), "8", (0, 6, 0), 0.95, "ffd23a")
    paletta((-1.95, -1.1, 5.25), "9", (0, -8, 0), 0.95, "8fe0d0")
    piedistallo((1.75, -1.5, 0), 1.2, 1.15)
    cilindro((1.75, -1.5, 1.2), (0, 6, 0), 0.62)
    return view((-0.05, 0, 3.25), 61)


def card_32():
    """Riccomino dei Debiti Antichi: i busti degli antenati si sono girati. Tutti."""
    salone("granata", segni=(), colonne=(-3.6, 3.6))
    yield
    for x, z, kind, col, l in ((-1.75, 0, "gatto", "menta", 0.9), (1.75, 0, "caprone", "cielo", -0.9)):
        piedistallo((x, 1.0, 0), 2.6, 1.6)
        with posed((x, 0.9, 1.85), (0, 0, 24 if x < 0 else -24), 0.78):
            nobile(kind, col, None, L=0.9, th=0.6, tw=0.9, legs=None, mouth="muso", open_=0.42, brows="giu", bare=True, pants=None, blush=False, wig="riccioli" if x < 0 else None, look=(l * 0.4, -1, -0.8))
    with posed((0, -1.5, 0), (0, 0, 0), 0.66):
        nobile("topo", "cipria", "4a5ad8", right=(0.75, -1.1, 1.9, "presa"), left=(-0.75, -1.1, 1.9, "presa"), mouth="oh", open_=0.98, brows="triste", pupil=0.3, look=(0, -1, 0.9))
    drops(((0.85, -2.2, 2.7), (-0.9, -2.2, 2.9)), 1.2)
    return view((0, 0, 3.1), 60)


def card_33():
    """Bumbamino del Monte dei Pegni: a peso d'oro. Vince la piuma."""
    pegni("bottiglia", seed=9, grata=False)
    yield
    lathe("piede", [(0, 0), (1.1, 0), (1.0, 0.2), (0.25, 0.4), (0.14, 5.4), (0, 5.4)], oro(), (0.35, 0.6, 0))
    tube("giogo", [(-2.0, 0.4, 6.1, 0.1), (0.35, 0.4, 5.4, 0.16), (2.35, 0.4, 4.7, 0.1)], oro())
    ball("perno", (0.35, 0.3, 5.45), 0.3, flat(RED, coat=0.6))
    for x, z, a in ((-1.55, 6.0, 2.3), (1.75, 4.9, 3.2)):
        for s in (-1, 1):
            tube("catena", [(x, 0.0, z, 0.04), (x + s * 1.05, -0.4, a + 0.05, 0.04)], oro(), per=2, seg=6)
        lathe("piatto", [(0, 0), (0.9, 0.05), (1.2, 0.25), (1.1, 0.27), (0, 0.12)], oro(), (x, -0.4, a - 0.1))
    with posed((-1.5, -0.4, 2.3), (0, 0, 14), 0.7):
        nobile("maiale", "cipria", "3f8ad8", right=(1.25, -0.9, 2.6, "aperta"), left=(-1.3, -0.9, 1.0, "aperta"), legs="seduto", L=0.45, mouth="oh", open_=0.95, pupil=0.32, look=(0.9, -1, -0.1), wig="riccioli")
    piume((1.7, -0.6, 3.35), 1, 1.0, ("ff8ab0",), 0.15)
    strokes((1.75, -1.2, 3.2), (225, 270, 315), 0.35, 0.8, "fff0a0")
    return view((-0.05, 0, 3.6), 56)


def card_34():
    """Blagapone il Blasonato: la bandiera di famiglia sventola ancora. Quello che ne resta."""
    maniero("8fd8f4", "8ac86a", "f0c8a8", "e8743c", x=-1.8, y=14, size=1.2)
    yield
    with posed((-0.75, -0.2, 0), (0, -7, 8)):
        nobile("gufo", "ardesia", "ffb43a", right=(0.95, -1.4, 2.9, "presa"), left=(0.55, -1.5, 1.9, "presa"), legs="marcia", mouth="riso", open_=0.55, brows="giu", wig="riccioli")
    tube("asta", [(-0.55, -1.7, 1.0, 0.1), (1.0, -1.5, 6.3, 0.08)], flat(WOOD), per=2)
    ball("pomo", (1.02, -1.5, 6.4), 0.2, oro())
    bm = bmesh.new()
    rows = []
    for i in range(13):
        t = i / 12
        rows.append([bm.verts.new((0.9 + t * 1.9 - 0.62 * j * 0.42, -1.45 + 0.15 * math.sin(t * 7), 6.05 - j * 1.35 + 0.22 * math.sin(t * 6 + j))) for j in (0, 1, 2)])
    for a, b in zip(rows, rows[1:]):
        for j in range(2):
            bm.faces.new((a[j], b[j], b[j + 1], a[j + 1]))
    o = k.link("bandiera", k.mesh_of(bm), flat("d8304c"))
    o.modifiers.new("s", "SOLIDIFY").thickness = 0.06
    for x, z, r in ((1.35, 5.35, 0.24), (2.05, 4.6, 0.3), (2.15, 5.75, 0.17)):
        ball("buco", (x, -1.6, z), (r, 0.12, r * 0.9), flat("8fd8f4", glow=1))
    box("toppa", (0.5, 0.06, 0.5), flat("ffd23a"), (1.3, -1.68, 4.45), (0, 12, 0), bevel=0.02)
    return view((0.2, 0, 3.35), 57)


def card_35():
    """Morfognac dei Debiti Antichi: scava scava, ha trovato la prima bolletta. È scaduta."""
    cielo("ffcf7a")
    box("deserto", (70, 60, 0.2), flat("f0b060"), (0, 16, -0.1), bevel=0.01)
    for x, s in ((-6, 3.5), (2, 5), (8, 3)):
        lathe("piramide", [(0, s), (s * 0.95, 0), (0, 0)], flat("e8944a"), (x, 19, 0), (0, 0, 45), seg=4)
    yield
    ball("buca", (0.2, -0.9, 0.0), (2.6, 1.5, 0.12), flat("a8603c"))
    for x, y, r in ((-2.1, -1.9, 0.55), (-1.5, -2.3, 0.4), (2.3, 0.4, 0.7)):
        ball("mucchio", (x, y, 0), (r * 1.3, r, r), flat("d8904c"))
    box("lapide", (1.7, 0.45, 2.4), flat("d8d0e8", coat=0.2), (1.25, -1.35, 1.05), (0, 7, -6), bevel=0.12)
    t = empty((1.27, -1.62, 1.2), (0, 7, -6))
    box("testata", (1.2, 0.08, 0.32), flat("c84a5a"), (0, 0, 0.75), parent=t, bevel=0.01)
    for i, w in enumerate((1.2, 0.85, 1.2, 0.6)):
        box("riga", (w, 0.08, 0.13), flat("7a6a98"), (-(1.2 - w) / 2, 0, 0.32 - i * 0.28), parent=t, bevel=0.01)
    with posed((-0.85, 0.2, 0), (0, -4, -16)):
        c = nobile("caprone", "pesca", "4a9a5a", vest="fff0d2", right=(1.3, -1.0, 2.4, "aperta"), left=(-1.35, -1.0, 2.5, "presa"), mouth="riso", open_=0.95, look=(0.7, -1, -0.3), jabot=False, trim="d8c078")
        lathe("casco", [(0, 0), (1.35, -0.05), (1.35, 0.06), (0.9, 0.12), (0.8, 0.55), (0.45, 0.85), (0, 0.9)], flat("fff0d2"), c.top(0, -0.18))
        tube("manico", [(-1.45, -1.25, 0.6, 0.08), (-1.4, -1.25, 3.6, 0.08)], flat(WOOD), per=2)
        ball("pala", (-1.45, -1.3, 0.4), (0.4, 0.1, 0.5), flat(STEEL, coat=0.8))
    return view((0.05, 0, 2.8), 62)


def card_36():
    """Speccotto del Castello Ipotecato: la torre nord è l'unica pagata. Ci sta di traverso."""
    cielo("ff9a8a")
    cloud((-5, 22, 4), 1.7, "ffd8c8")
    cloud((5.5, 22, 9), 1.5, "ffd8c8")
    yield
    stone = flat("c4a8e8", coat=0.1)
    lathe("torre", [(0, -4), (2.0, -4), (1.75, 2.6), (2.3, 3.0), (2.3, 3.7), (0, 3.7)], stone, (0, 0.6, 0))
    for i in range(12):
        a = i * math.tau / 12 + 0.26
        box("merlo", (0.72, 0.4, 0.62), stone, (math.cos(a) * 2.1, 0.6 + math.sin(a) * 2.1, 3.95), (0, 0, math.degrees(a) + 90), bevel=0.05)
    rng = random.Random(6)
    for i in range(9):
        a = math.radians(rng.uniform(-150, -30))
        z = rng.uniform(-1.6, 2.2)
        box("pietra", (0.75, 0.12, 0.36), flat("9a7ad0"), (math.cos(a) * 1.86, 0.6 + math.sin(a) * 1.86, z), (0, 0, math.degrees(a) + 90), bevel=0.04)
    with posed((0, 0.5, 2.55), (0, -6, 0), 0.95):
        nobile("rana", "menta", "e8483c", right=(1.75, -1.3, 1.5, "presa"), left=(-1.75, -1.1, 3.1, "aperta"), legs=None, L=0.3, mouth="denti", open_=0.65, look=(-0.3, -1, -0.3), wig=None)
    lathe("tetto", [(1.75, 0), (1.85, -0.08), (0, 2.1)], flat("5a4ad8", coat=0.3), (0.15, 0.4, 6.35), (0, 12, 0))
    tube("filo", [(1.7, -1.6, 1.4, 0.04), (2.5, -1.7, 1.15, 0.04), (3.4, -1.8, 1.3, 0.04)], flat(INK), seg=6)
    pink = flat("ff8ab0")
    box("mutande", (0.9, 0.16, 0.3), pink, (2.3, -1.75, 0.95), bevel=0.05)
    for q in (-1, 1):
        tube("gamba", [(2.3 + q * 0.24, -1.75, 0.9, 0.22), (2.3 + q * 0.3, -1.75, 0.35, 0.24)], pink, per=3, squash=0.6)
        ball("molletta", (2.3 + q * 0.36, -1.85, 1.12), (0.05, 0.06, 0.14), flat("ffd23a"))
    return view((0.1, 0, 3.7), 56)


def card_37():
    """Patlarello del Castello Ipotecato: un castello di carte. Questo non glielo tolgono: respira piano."""
    salone("reale", segni=((-2.5, 6.4, 1.6, 2.0), (2.5, 6.4, 1.6, 2.0)))
    yield
    tavolo((0, -1.5, 0), 4.6, 1.6, 1.1, "8c4a34", cloth="3aa078")
    with posed((-0.05, 0.6, 0.1)):
        nobile("conte", "avorio", "e8783a", right=(1.75, -1.5, 2.7, "aperta"), left=(-1.75, -1.5, 2.7, "aperta"), legs=None, mouth="oh", open_=0.98, pupil=0.3, look=(0, -1, -0.8), wig="riccioli", brows="triste")
    cards = ("fffaf0", "ffe0e4")
    for r, n in enumerate((3, 2, 1)):
        z = 1.12 + r * 0.82
        for i in range(n):
            x = (i - (n - 1) / 2) * 0.82
            for s in (-1, 1):
                box("carta", (0.06, 0.55, 0.86), flat(cards[(i + r) % 2]), (x + s * 0.2, -1.9, z + 0.4), (0, -s * 25, 0), bevel=0.01)
        if n > 1:
            box("carta", (0.82 * (n - 1) + 0.3, 0.55, 0.05), flat("ff8a9a"), (0, -1.9, z + 0.82), bevel=0.01)
    box("bandierina", (0.34, 0.04, 0.22), flat(RED), (0.18, -1.9, 3.85), bevel=0.01)
    tube("stecchino", [(0, -1.9, 3.45, 0.025), (0, -1.9, 3.98, 0.025)], flat(WOOD), per=2, seg=6)
    return view((0, 0, 3.0), 63)


def card_38():
    """Bunetto dell'Asta Giudiziaria: si è nascosto nel vaso. Il vaso è il lotto dopo."""
    asta("ocra", x=-2.4)
    yield
    piedistallo((0.25, 0, 0), 1.1, 2.3, n="7")
    blue = flat("3f8ae0", coat=0.7)
    lathe("vaso", [(0, 0), (0.75, 0), (0.7, 0.15), (1.65, 1.5), (1.55, 2.2), (0.95, 2.75), (1.15, 3.1), (1.0, 3.1), (0.8, 2.7), (0, 2.6)], blue, (0.25, 0, 1.1))
    for i in range(7):
        a = math.radians(-160 + i * 23)
        ball("fiore", (0.25 + math.cos(a) * 1.66, math.sin(a) * 1.66, 2.85), (0.24, 0.24, 0.24), flat("fffaf0", coat=0.5))
    for q in (-1, 1):
        tube("ansa", [(0.25 + q * 1.1, 0, 3.7, 0.14), (0.25 + q * 1.95, 0, 3.6, 0.14), (0.25 + q * 1.65, 0, 2.75, 0.14)], oro())
    with posed((0.25, 0, 2.6), (0, 5, 0), 0.8):
        nobile("gatto", "ardesia", None, bare=True, L=0.5, th=0.6, legs=None, mouth="muso", open_=0.95, pupil=0.32, look=(-0.7, -1, 0), brows="triste", pants=None)
    for q in (-1, 1):
        ball("zampa", (0.25 + q * 0.72, -0.95, 4.2), (0.3, 0.26, 0.22), flat(monsters.COLORS["ardesia"][0], coat=0.3))
    paletta((-1.85, -1.9, 2.2), "5", (0, -8, 0), 1.0)
    drops(((1.75, -0.8, 5.4),), 1.5)
    return view((0.05, 0, 3.35), 60)


def card_39():
    """Morfoffo il Pignorato: gli hanno portato via il divano. Lui era a metà del pisolino."""
    salone("cipria", segni=((-2.3, 6.4, 1.7, 2.1), (2.5, 6.2, 1.4, 1.8)))
    yield
    # il divano in spalla a due topi
    green = flat("3aa078", coat=0.2)
    with posed((0, 0.2, 1.75), (0, -5, 0)):
        block("sedile", (0, 0, 0.45), (2.5, 0.9, 0.36), green, n=5)
        block("schienale", (0, 0.75, 1.25), (2.5, 0.3, 0.95), green, n=4)
        for q in (-1, 1):
            block("bracciolo", (q * 2.4, 0, 0.85), (0.32, 0.95, 0.6), green, n=3.5)
            tube("piede", [(q * 2.1, -0.5, 0.2, 0.12), (q * 2.1, -0.5, -0.1, 0.09)], oro(), per=2)
    with posed((-1.65, -0.15, 2.95), (0, 82, 0), 0.72):
        nobile("maiale", "cipria", "8a4ad8", right=(1.3, -1.0, 1.7, "aperta"), left=(-1.0, -1.2, 2.2, "aperta"), mouth="oh", open_="dorme", wig=None)
    zeds((1.6, -1.2, 5.0), 0.8)
    for x, l in ((-1.75, 1), (1.75, -1)):
        topino((x, -0.55, 0), 1.45, 0, "8f9ae0", up=1.4, look=(l * 0.4, -1, 0.5))
        box("cappello", (0.7, 0.6, 0.2), flat("ffb43a"), (x, -0.65, 2.18), bevel=0.08)
    cartellino((2.3, -0.95, 2.05), (0, 8, 0), 0.7)
    return view((0, 0, 3.0), 57)


def card_40():
    """Gnobidorso il Pignorato: imballato con cura. Fragile, soprattutto nell'orgoglio."""
    cielo("a8c8f8")
    box("magazzino", (40, 0.4, 14), flat("5a6ac0"), (0, 6, 7), bevel=0.02)
    for i in range(-5, 6):
        box("piega", (0.1, 0.2, 14), flat("44529c"), (i * 1.0, 5.75, 7), bevel=0.02)
    box("pavimento", (40, 30, 0.2), flat("b8a8c8"), (0, 0, -0.1), bevel=0.01)
    for x, y, s, c in ((-2.9, 4.2, 1.7, "e0a868"), (2.9, 4.4, 2.0, "d09858"), (3.0, 4.4, 1.2, "e0a868")):
        box("cassa", (s, s, s), flat(c), (x, y, s / 2 + (2.0 if s == 1.2 else 0)), bevel=0.04)
    yield
    wood, slat = flat("e8b070"), flat("c88848")
    box("fondo", (3.3, 1.9, 0.3), slat, (0, 0, 0.2), bevel=0.03)
    box("retro", (3.3, 0.12, 5.2), flat("a86a3c"), (0, 0.9, 2.8), bevel=0.02)
    with posed((0, 0.05, 0.35), (0, 0, 0), 0.92):
        nobile("gufo", "cielo", "e8486a", right=(0.95, -0.9, 1.5, "presa"), left=(-0.95, -0.9, 1.5, "presa"), mouth="muso", open_=0.55, brows="giu", wig="misera", look=(-0.3, -1, 0))
    for x in (-1.65, 1.65):
        box("montante", (0.36, 0.24, 5.4), wood, (x, -0.95, 2.8), bevel=0.04)
    for z in (0.45, 2.15, 5.25):
        box("asse", (3.7, 0.2, 0.42), wood, (0, -1.08, z), (0, 1.5 if z == 2.15 else 0, 0), bevel=0.04)
        for x in (-1.65, 1.65):
            ball("chiodo", (x, -1.22, z), 0.07, flat(STEEL, coat=0.8))
    # "questo lato in su", al contrario
    for x in (0.95, 1.4):
        tube("freccia", [(x, -1.24, 2.35, 0.07), (x, -1.24, 2.0, 0.07)], flat(RED), per=2, seg=8)
        lathe("punta", [(0, -0.26), (0.19, 0), (0, 0)], flat(RED), (x, -1.24, 2.04), seg=12)
    cartellino((-1.2, -1.3, 1.6), (0, -8, 0), 0.8)
    for i in range(10):
        a = i * 0.7
        tube("paglia", [(math.cos(a) * 1.2, -0.7 + 0.2 * math.sin(a), 0.45, 0.04), (math.cos(a) * 1.3 + 0.2, -0.95, 0.85 + 0.2 * (i % 3), 0.03)], flat("ffe45a"), per=2, seg=6)
    return view((0, 0, 3.0), 65)


def card_41():
    """Tatobrax del Castello Ipotecato: il ponte levatoio è un asse da stiro. Il fossato no."""
    cielo("b8f0e0")
    cloud((-4, 22, 12), 1.5)
    castello((2.9, 8.5, -0.4), 1.9, "e8c0d8", "c84a8c", door=False)
    box("prato", (70, 30, 0.3), flat("6ac070"), (0, 20, -0.15), bevel=0.01)
    yield
    box("fossato", (70, 12, 0.2), flat("4ab8e8", coat=0.5), (0, -1.0, -1.6), bevel=0.01)
    for x, y in ((-2, -3), (0.6, -2.4), (2.4, -3.4)):
        ball("onda", (x, y, -1.45), (0.7, 0.1, 0.05), flat(WHITE, glow=1))
    block("sponda", (-4.0, 0, -0.9), (1.6, 2.2, 1.0), flat("6ac070"), n=4)
    block("sponda", (4.0, 0, -0.9), (1.4, 2.2, 1.0), flat("6ac070"), n=4)
    block("asse", (0.0, 0, 0.12), (2.9, 0.62, 0.13), flat("ff8ab0"), n=4)
    for i in range(-5, 6):
        ball("pois", (i * 0.5, -0.6, 0.12), (0.12, 0.05, 0.08), flat(WHITE))
    for s in (-1, 1):
        tube("gamba", [(s * 1.4, 0, 0.05, 0.08), (-s * 0.5, 0, -1.5, 0.08)], flat(STEEL, coat=0.7), per=2)
    with posed((-0.3, 0, 0.27), (0, 7, -14), 0.92):
        c = nobile("topo", "cipria", "5a4ad8", right=(1.7, -0.6, 3.0, "aperta"), left=(-1.75, -0.6, 2.9, "presa"), legs=((-0.55, 0.3, 0.14), (0.6, -0.3, 0.6)), mouth="denti", open_=0.98, pupil=0.3, look=(0.3, -1, -1))
        corona(c.top(0, 0.0), (0, -8, 0), 0.72, cerotto=True)
    umbrella((-2.05, -0.8, 4.3), (0, -8, 0), "ffd23a", 0.95)
    # chi aspetta sotto
    for x in (1.9,):
        for y in (-1.0, -0.62):
            ball("occhio", (x + (y + 0.8) * 1.2, -2.0, -0.95), 0.26, flat(WHITE))
            ball("pupilla", (x + (y + 0.8) * 1.2 - 0.05, -2.24, -0.9), 0.12, flat(INK))
        tube("coccodrillo", [(x + 0.7, -1.7, -1.4, 0.4), (x - 0.6, -1.9, -1.35, 0.34), (x - 1.4, -2.0, -1.25, 0.24)], flat("4fae5c", coat=0.6))
        for i in range(4):
            tube("dente", [(x - 0.4 - i * 0.27, -2.2, -1.2, 0.07), (x - 0.4 - i * 0.27, -2.25, -0.95, 0.01)], flat(WHITE), per=2, seg=8)
    return view((0, 0, 2.2), 58)


def card_42():
    """Blagabrax Senza Feudo: parte alla conquista. A questa velocità, per i nipoti."""
    strada("ffb8a0", "c87a8c", "f0d0a0", "a06ab0", pali=False)
    yield
    lumaca((0.35, 0, 0), 1.45, shell="ff8a3c")
    with posed((0.75, 0.05, 2.35), (0, -5, 14), 0.72):
        c = nobile("cane", "avorio", "2f8ad0", right=(1.45, -0.9, 2.0, "aperta"), left=(-1.6, -1.0, 3.3, "presa"), legs="seduto", L=0.35, mouth="denti", open_=0.7, brows="giu", look=(-0.8, -1, 0))
        berretta(c.top(0, -0.15), 0.92, (0, -6, 0))
    argenteria((-0.75, -0.9, 5.4), "forchetta", (0, -34, 0), 1.45)
    ball("bava", (2.7, -0.3, 0.04), (0.9, 0.3, 0.04), flat("e8fff0", coat=0.8))
    puff((3.0, -0.4, 0.5), 0.5, "fff0e0")
    return view((0.1, 0, 3.0), 55)


def card_43():
    """Blagaldo Senza Feudo: ammira le terre degli altri. Lo fa molto bene."""
    parco("ffe08a", "b8d060", siepi=False, hills="78b04c", nuvole=((3.0, 12, 1.3),))
    castello((2.6, 15, 1.4), 0.75, "f0d0e8", "c84a6a")
    castello((-3.9, 17, 2.4), 0.6, "d0e0f8", "4a6ad8")
    yield
    suitcase((-0.4, 0.1, 0), (0, 0, 6), 1.25, "c85a3c")
    with posed((-0.45, 0, 1.6), (0, 0, 24), 0.88):
        dama("caprone", "cielo", "e8486a", motif="righe", right=(0.9, -1.8, 3.2, "presa"), left=(-1.5, -0.8, 1.9, "aperta"), mouth="oh", open_=0.75, look=(0.9, -1, 0.1), wig=None)
    tube("cannocchiale", [(0.55, -1.55, 4.55, 0.2), (1.1, -1.75, 4.65, 0.2), (1.1, -1.75, 4.65, 0.27), (1.75, -2.0, 4.78, 0.27), (1.75, -2.0, 4.78, 0.35), (2.35, -2.2, 4.9, 0.37)], oro(), per=2)
    ball("lente", (2.45, -2.24, 4.92), (0.12, 0.34, 0.34), flat("a8f0ff", coat=0.9))
    return view((0.15, 0, 3.4), 59)


def card_44():
    """Rilalauro dell'Asta Giudiziaria: si finge lampada. Lo comprano come lampada."""
    asta("porpora", podio=False)
    yield
    piedistallo((0, 0.2, 0), 1.0, 2.0, "fff4e4")
    with posed((0, 0.1, 1.0), (0, 0, 0), 0.95):
        c = nobile("conte", "menta", "f0b83a", trim="fff4e4", vest="fff0d2", pants="f0b83a", socks="f0b83a", shoes="c8842a", right=(1.6, -0.6, 1.9, "aperta"), left=(-1.6, -0.6, 1.9, "aperta"), mouth="boh", open_=0.95, look=(0.9, -1, 0), pupil=0.36, brows="triste")
        lathe("paralume", [(1.75, 0), (1.8, 0.05), (0.95, 1.6), (0.9, 1.55), (1.7, 0)], flat("ff6a8a", coat=0.2), c.top(0, -0.52))
        for i in range(14):
            a = i * math.tau / 14
            tube("frangia", [(math.cos(a) * 1.76, c.c.y + math.sin(a) * 1.76, c.c.z + 0.58, 0.07), (math.cos(a) * 1.76, c.c.y + math.sin(a) * 1.76, c.c.z + 0.28, 0.09)], oro(), per=2, seg=8)
        tube("cordino", [(1.0, -1.25, c.c.z + 0.6, 0.03), (1.0, -1.35, 2.7, 0.03)], flat(WHITE), per=2, seg=6)
        ball("pallina", (1.0, -1.35, 2.6), 0.12, oro())
    lampone = flat("fff2a0", glow=1)
    for a in (-60, -30, 30, 60):
        q = math.radians(a + 270)
        tube("luce", [(math.cos(q) * 2.1, -1.0, 4.6 + math.sin(q) * 0.5, 0.05), (math.cos(q) * 2.6, -1.0, 4.6 + math.sin(q) * 1.0, 0.05)], lampone, per=2, seg=6)
    paletta((2.15, -1.8, 1.4), "6", (0, 10, 0), 0.9)
    return view((0, 0, 3.35), 60)


def card_45():
    """Blatodorso il Blasonato: sigilla le lettere col naso. L'anello è impegnato."""
    archivio("reale", seed=12)
    yield
    tavolo((0, -1.5, 0), 4.4, 1.5, 1.25, "8c4a34")
    with posed((0.1, 0.45, 0), (0, -4, 0)):
        c = nobile("maiale", "pesca", "4fa85a", right=(1.45, -1.7, 1.55, "aperta"), left=(-1.6, -1.5, 1.9, "presa"), legs=None, mouth="riso", open_=0.45, brows="su", wig="riccioli", look=(-0.3, -1, -0.5))
    ball("ceralacca", (0.02, c.front(0, c.c.z - 0.12).y - 0.08, c.c.z - 0.1), (0.42, 0.14, 0.36), flat("e8283c", coat=0.8))
    drops(((0.1, -1.4, c.c.z - 0.75),), 1.3, "e8283c")
    envelope((-1.75, -1.95, 2.3), (0, -10, 0), 1.2, "fff0d2")
    for i in range(4):
        envelope((0.75 + 0.05 * i, -1.7, 1.32 + i * 0.09), (-78, 0, i * 9 - 10), 1.05, ("fff0d2", "ffd8dc")[i % 2])
    candle((-1.0, -2.0, 1.25), 0.6)
    return view((0, 0, 2.9), 66)


def card_46():
    """Sgrarello del Monte dei Pegni: ha impegnato i pantaloni. Il nodo del foulard, mai."""
    pegni("cipria", seed=4)
    yield
    with posed((-0.25, 0, 0), (0, 0, 10)):
        c = nobile("conte", "avorio", "3a4ac0", pants="fffaf0", flare=False, L=1.15, right=(1.55, -1.1, 3.4, "presa"), left=(-1.45, -1.0, 2.1, "aperta"), mouth="muso", open_=0.4, brows="su", baffi="su", look=(0.2, -1, 0.4))
        cilindro(c.top(0, -0.12), (0, -8, 0), 0.88)
        for x, z in ((-0.45, 1.25), (0.0, 1.35), (0.42, 1.2), (-0.3, 0.92), (0.4, 0.85)):
            heart((x, c.front(x, z).y - 0.02, z), 0.24, "e8385a")
    # i pantaloni sul gancio
    t = empty((1.65, -1.6, 3.45), (0, 5, 0), 0.95)
    for s in (-1, 1):
        tube("gamba", [(s * 0.2, 0, -0.1, 0.27), (s * 0.27, 0, -0.9, 0.25), (s * 0.3, 0, -1.6, 0.27)], flat("8a5ad8", coat=0.1)).parent = t
    box("vita", (0.95, 0.4, 0.26), flat("8a5ad8"), (0, 0, 0.0), parent=t, bevel=0.06)
    cartellino((0.45, -0.4, -0.75), (0, 6, 0), 0.6, parent=t)
    return view((0.1, 0, 3.05), 65)


def card_47():
    """Bronccomino il Blasonato: il pavone di casa ha venduto le penne belle."""
    parco("9ae0f0", "5ab868", fountain=True, siepi=False, hills="3f9a6c")
    yield
    # la ruota con i buchi
    random.Random(3)
    for i, a in enumerate(range(-80, 81, 20)):
        q = math.radians(a)
        bare = i in (1, 4, 5, 7)
        d = V((math.sin(q), 0, math.cos(q)))
        o = V((0, 0.7, 2.2))
        e = o + d * (2.5 if bare else 3.0)
        tube("penna", [(*o, 0.1), (*e, 0.05)], flat("c8a068" if bare else "2f9a78"), per=2, seg=8)
        if not bare:
            ball("occhio", e, (0.62, 0.12, 0.72), flat("3fbf7a"), (0, a, 0))
            ball("occhio", e + V((0, -0.12, 0)), (0.42, 0.08, 0.46), flat(GOLD), (0, a, 0))
            ball("occhio", e + V((0, -0.2, 0)), (0.24, 0.06, 0.26), flat("3a4ae0"), (0, a, 0))
    beast([((0, 0, 1.75), (0.95, 0.85, 1.05)), ((0, -0.35, 4.1), (0.78, 0.72, 0.72))], [[(0, -0.1, 2.3, 0.55), (0, -0.25, 3.3, 0.4), (0, -0.35, 4.0, 0.45)]] + [[(s * 0.35, 0, 1.0, 0.16), (s * 0.38, -0.1, 0.2, 0.12), (s * 0.4, -0.45, 0.1, 0.14)] for s in (-1, 1)],
          "reale", ((-0.33, 4.25, 0.33), (0.33, 4.25, 0.33)), None, (((1.5, -0.9, 2.3), "aperta", (0.75, 0, 2.2)), ((-1.35, -1.1, 1.8), "aperta", (-0.75, 0, 2.2))), open_=0.4, tilt=-12)
    tube("becco", [(0, -1.0, 3.95, 0.2), (0, -1.4, 3.8, 0.12), (0, -1.5, 3.65, 0.02)], oro())
    corona((0, -0.35, 4.72), (0, -7, 0), 0.62, cerotto=True)
    cravat = flat(WHITE)
    for i, w in enumerate((0.36, 0.5, 0.36)):
        ball("pizzo", (0, -0.82 - 0.06 * i, 2.85 - i * 0.24), (w, 0.15, 0.2), cravat)
    return view((0, 0, 3.05), 60)


def card_48():
    """Tapone Senza Feudo: il castello di sabbia è suo. Fino alle sei di sera."""
    cielo("8fe0ff")
    cloud((-4, 22, 11), 1.6)
    ball("sole", (4.0, 22, 11.5), 1.5, flat("fff04a", glow=1))
    box("mare", (70, 30, 0.2), flat("2fa8d8"), (0, 20, -0.1), bevel=0.01)
    box("spiaggia", (70, 24, 0.2), flat("ffd890"), (0, -6, -0.08), bevel=0.01)
    for i in range(6):
        ball("schiuma", ((i - 2.5) * 2.2, 6.0, 0.05), (1.3, 0.3, 0.1), flat(WHITE, glow=1))
    yield
    castello((1.75, -0.9, 0), 0.52, "f0b458", "e8a040", flags=False, glow=False, torri=(0.8, 1.0))
    tube("stecco", [(1.75, -0.9, 1.7, 0.04), (1.75, -0.9, 2.5, 0.04)], flat(WOOD), per=2, seg=6)
    box("bandierina", (0.6, 0.05, 0.36), flat(RED), (2.05, -0.92, 2.35), bevel=0.01)
    with posed((-0.85, 0, 0), (0, 0, 14), 0.96):
        c = nobile("rana", "salvia", "ff6a9a", vest="fff4e4", trim=WHITE, pants="ff6a9a", right=(1.55, -1.2, 2.3, "aperta"), left=(-1.5, -1.0, 2.5, "presa"), legs="seduto", L=0.5, mouth="riso", open_=0.5, look=(0.6, -1, -0.2))
        with posed(tuple(c.top(0, 0.95)), (0, 172, 0), 1.0):
            secchio((0, 0, 0), 0.95, "ffd23a")
        tube("paletta", [(-1.55, -1.3, 2.2, 0.07), (-1.6, -1.3, 3.4, 0.07)], flat("4a8af0", coat=0.5), per=2)
        ball("pala", (-1.6, -1.3, 3.7), (0.32, 0.09, 0.42), flat("4a8af0", coat=0.5))
    for x, y in ((0.2, -2.4), (2.4, -2.2)):
        ball("conchiglia", (x, y, 0.08), (0.24, 0.18, 0.12), flat("ffb0c0", coat=0.4))
    return view((0, 0, 2.45), 63)


def card_49():
    """Cicladorso Terzo in Linea: prova la corona. Solo per vedere se gli dona. Da tredici anni."""
    salone("granata", segni=((0, 7.2, 1.5, 1.7),), tende="3a4ac8")
    yield
    piedistallo((1.35, -0.3, 0), 1.9, 1.7)
    block("cuscino", (1.35, -0.4, 2.05), (0.85, 0.65, 0.24), flat("8a4ad8", coat=0.2), n=3)
    for sx in (-1, 1):
        ball("nappa", (1.35 + sx * 0.88, -0.85, 1.95), 0.14, oro())
    corona((1.35, -0.4, 2.25), size=0.9)
    # spunta da dietro la tenda
    with posed((-1.35, 0.9, 0), (0, 9, 10), 1.0):
        nobile("gatto", "cipria", "3aa078", right=(1.75, -1.0, 2.9, "presa"), left=None, mouth="riso", open_=0.9, look=(0.9, -1, -0.5), brows="su")
    red = flat("ffb43a", coat=0.2)
    for i in range(4):
        tube("tenda", [(-3.2 + i * 0.5, -0.5 + 0.12 * (i % 2), 9, 0.34), (-3.2 + i * 0.5, -0.5 + 0.12 * (i % 2), 0.1, 0.36)], red, seg=14)
    return view((-0.05, 0, 2.95), 63)


def card_50():
    """Blaforello dei Debiti Antichi: dorme sotto i conti. Tengono caldo."""
    soffitta("bottiglia", secchi=((2.6, 2.2),))
    yield
    w = flat("8c4a34", coat=0.4)
    box("testiera", (3.9, 0.3, 3.0), w, (0, 1.7, 1.6), bevel=0.2)
    box("letto", (3.7, 4.4, 0.6), w, (0, -0.5, 0.5), bevel=0.08)
    box("materasso", (3.4, 4.1, 0.5), flat(WHITE), (0, -0.4, 0.95), bevel=0.15)
    block("cuscino", (0, 1.0, 1.45), (1.35, 0.6, 0.42), flat("ffd8e4"), (14, 0, 0), n=3)
    with posed((0, 1.2, -0.6), (0, 0, 0), 0.92):
        c = nobile("conte", "pesca", "fff4e4", legs=None, right=(1.35, -1.2, 2.7, "presa"), left=(-1.35, -1.2, 2.7, "presa"), mouth="riso", open_="dorme", jabot=False, buttons=False, trim="fff4e4")
        nightcap(c.top(0, -0.1), 0.85, "8a4ad8")
    ball("coperta", (0, -1.0, 1.15), (1.75, 1.95, 0.62), flat("e8dcc8"))
    rng = random.Random(7)
    for i in range(17):
        x, y = rng.uniform(-1.45, 1.45), rng.uniform(-2.5, 0.35)
        h = 1.15 + 0.62 * math.sqrt(max(0, 1 - (x / 1.75) ** 2 - ((y + 1.0) / 1.95) ** 2))
        bolletta((x, y - 0.05, h + 0.06), (-68 + (y + 1) * 14, x * 18, rng.uniform(-30, 30)), 0.85, ("fffaf0", "ffe6b0", "ffd8dc")[i % 3], ink=(RED, "4a6ad8", RED)[i % 3])
    zeds((1.3, -0.6, 4.0), 0.75)
    return view((0, 0, 2.4), 62, (-0.6, -10.6, 5.6))


def card_51():
    """Bronccoldo dei Debiti Antichi: i conti tornano. A volo radente."""
    strada("4a4a9a", "3a3a80", "8a7ac0", "2c5c6a", pali=False)
    yield
    with posed((-0.5, -0.1, 0), (0, 11, 14)):
        nobile("caprone", "menta", "ff9a3a", right=(1.7, -0.7, 3.4, "aperta"), left=(-1.6, -0.7, 3.2, "aperta"), legs="corsa", mouth="urlo", open_=0.98, pupil=0.26, look=(-0.6, -1, 0.5))
    for x, y, z, r, s in ((-2.0, -1.5, 5.3, 16, 0.95), (1.75, 0.6, 5.7, -14, 0.8), (-2.2, 0.4, 3.0, 24, 0.75)):
        with posed((x, y, z), (0, r, 0), s):
            bolletta((0, 0, 0), size=1.0)
            for q in (-1, 1):
                for i in range(3):
                    ball("penna", (q * (0.75 + i * 0.22), 0.08, 0.35 - i * 0.16), (0.42, 0.06, 0.17), flat("d8e4ff"), (0, -q * (34 - i * 26), 0))
            for q in (-0.17, 0.17):
                ball("occhio", (q, -0.08, 0.44), (0.13, 0.06, 0.14), flat(WHITE))
                ball("pupilla", (q + 0.02, -0.14, 0.41), 0.055, flat(INK))
                tube("ciglio", [(q * 2.0, -0.12, 0.68, 0.035), (q * 0.35, -0.13, 0.54, 0.035)], flat(INK), per=2, seg=6)
    puff((-2.0, -0.6, 0.3), 0.55, "d8d0f8")
    wind(((-2.8, -1.7, 1.6), (-2.9, -2.1, 2.2)), "ffffff", -1.0)
    return view((0, 0, 3.1), 59)


def card_52():
    """Zumrupone del Castello Ipotecato: sfratto esecutivo. Il castello però viene con lui."""
    strada("ffe09a", "e0a05c", "f0d8b0", "9ac060")
    yield
    with posed((1.25, 1.3, 0.55), (0, -4, 0), 0.82):
        castello((0, 0, 0.25), 0.95, "d0b0e8", "4a5ad8")
        box("carro", (4.8, 2.0, 0.3), flat("a8643c", coat=0.3), (0, 0, 0.1), bevel=0.05)
        for x in (-1.6, 1.6):
            wheel((x, -1.1, -0.15), 0.55, 0.3, "ffd23a", (0, 0, 90))
    with posed((-1.35, -0.7, 0), (0, -17, 16), 0.88):
        nobile("maiale", "cipria", "3a9ad8", right=(0.95, -1.2, 2.7, "presa"), left=(0.55, -1.4, 2.2, "presa"), legs="corsa", mouth="denti", open_=0.35, brows="giu", wig="riccioli")
    tube("corda", [(-0.95, -1.5, 2.2, 0.08), (-0.2, -0.9, 1.7, 0.08), (0.4, 0.2, 0.8, 0.08)], flat("ffe0a0"))
    drops(((-2.7, -1.4, 4.4), (-1.0, -1.4, 5.0)), 1.4)
    return view((0, 0, 2.7), 57)


def card_53():
    """Zumnocchio del Salone Vuoto: il pianoforte a coda è rimasto. La coda, almeno."""
    salone("notte", segni=((-2.5, 6.0, 1.7, 2.1),), lampada=True)
    yield
    box("pedana", (5.2, 3.4, 0.25), flat("b8305a"), (0, -0.4, 0.12), bevel=0.05)
    with posed((0, 0.35, 0.25)):
        nobile("gufo", "pesca", "fff4e4", vest="d8304c", right=(0.62, -1.75, 2.0, "aperta"), left=(-0.62, -1.75, 2.0, "aperta"), legs="seduto", L=0.75, mouth="riso", open_="dorme", wig="lunga")
    # un pianino giocattolo
    block("pianino", (0, -1.75, 1.35), (1.05, 0.4, 0.42), flat("ff5a7a", coat=0.7), n=5)
    box("tasti", (1.8, 0.5, 0.14), flat(WHITE), (0, -2.15, 1.35), bevel=0.03)
    for i in range(6):
        if i != 2:
            box("diesis", (0.13, 0.3, 0.1), flat(INK), (-0.75 + i * 0.3, -2.05, 1.46), bevel=0.02)
    for s in (-0.8, 0.8):
        tube("gambetta", [(s, -1.85, 1.0, 0.1), (s, -1.9, 0.27, 0.08)], flat("ff5a7a"), per=2)
    notes(((-1.9, -1.3, 4.6, -10), (1.6, -1.3, 5.3, 12), (1.95, -1.3, 3.4, 4)), "ffe45a")
    return view((0, 0, 2.85), 64)


def card_54():
    """Cicnepone il Pignorato: la vasca sì, l'acqua no. È stata una trattativa."""
    salone("menta", segni=((2.4, 6.5, 1.6, 2.0),))
    yield
    with posed((0, 0, 0.35), (0, -8, 0)):
        with posed((-0.5, 0.35, 0.35), (0, 6, 10), 0.92):
            c = nobile("conte", "cipria", "8fdcff", bare=True, pants=None, right=(1.55, -1.3, 2.1, "presa"), left=(-1.45, -1.1, 3.6, "presa"), legs=None, mouth="urlo", open_=0.9, brows="giu", L=0.4)
            ball("cuffia", c.c + V((0, 0.25, 0.5)), (1.08, 0.95, 0.85), flat("ff8ab0", coat=0.6))
            for i in range(7):
                ball("pois", c.c + V((math.sin((i - 3) * 0.45) * 0.95, -0.62 + 0.09 * abs(i - 3), 0.75 + 0.12 * (i % 2))), (0.13, 0.08, 0.13), flat(WHITE))
        block("vasca", (0, 0, 1.0), (2.55, 1.15, 0.85), flat(WHITE, coat=0.8), n=3.4, taper=-0.18)
        tube("orlo", [(math.cos(a * math.tau / 28) * 2.75, math.sin(a * math.tau / 28) * 1.25, 1.75, 0.15) for a in range(29)], flat("fff4fa", coat=0.8), per=2)
        for x in (-1.7, 1.7):
            ball("zampa", (x, -0.8, 0.12), (0.3, 0.32, 0.26), oro())
        tube("rubinetto", [(2.5, 0.2, 1.8, 0.12), (2.5, 0.1, 2.6, 0.12), (2.0, 0.0, 2.6, 0.12), (1.95, 0, 2.3, 0.13)], oro())
        cartellino((1.1, -1.35, 1.15), (0, -6, 0), 0.75)
    # la corda di chi se la porta via
    tube("corda", [(2.5, -0.6, 1.5, 0.09), (3.3, -0.7, 1.9, 0.09), (4.2, -0.8, 2.2, 0.09)], flat("ffe0a0"))
    tube("spazzola", [(-2.05, -1.1, 3.4, 0.09), (-2.2, -1.1, 4.4, 0.09)], flat(WOOD), per=2)
    ball("setole", (-2.22, -1.2, 4.6), (0.22, 0.24, 0.42), flat("ffd23a"))
    bubble = flat("d8f4ff", coat=0.9)
    for x, z, r in ((0.8, 3.2, 0.24), (1.3, 4.0, 0.17), (0.6, 2.6, 0.3)):
        ball("bolla", (x, -1.0, z), r, bubble)
    return view((0, 0, 2.75), 60)


def card_55():
    """Trunemino il Pignorato: gli hanno lasciato il barile. Con le bretelle, che è un signore."""
    strada("8ad8f0", "78b868", "e8d0a0", "5aa85c")
    yield
    with posed((0, 0, 0), (0, 3, 0)):
        c = nobile("cane", "pesca", None, bare=True, pants=None, right=(1.75, -0.8, 2.0, "aperta"), left=(-1.75, -0.9, 3.4, "presa"), L=1.0, mouth="muso", open_=0.45, brows="su", monocolo=1)
        cilindro(c.top(0, -0.08), (0, -8, 0), 0.85)
        lathe("barile", [(1.05, 0), (1.3, 0.8), (1.05, 1.65), (0.95, 1.65), (1.15, 0.8), (0.9, 0.0)], flat("c8743c", coat=0.3), (0, 0, 0.75))
        for i in range(12):
            a = i * math.tau / 12
            tube("doga", [(math.cos(a) * 1.06, math.sin(a) * 1.06, 0.8, 0.025), (math.cos(a) * 1.31, math.sin(a) * 1.31, 1.55, 0.025), (math.cos(a) * 1.06, math.sin(a) * 1.06, 2.38, 0.025)], flat("7a3a28"), seg=6)
        for z, r in ((1.05, 1.21), (2.05, 1.21)):
            lathe("cerchio", [(r - 0.05, -0.1), (r + 0.05, -0.1), (r + 0.05, 0.1), (r - 0.05, 0.1)], flat("8a94b8", coat=0.8), (0, 0, z))
        for s in (-1, 1):
            tube("bretella", [(s * 0.6, -0.92, 2.35, 0.1), (s * 0.62, -0.72, 2.75, 0.1), (s * 0.55, 0.1, 2.85, 0.1)], flat("e8385a"))
            ball("bottone", (s * 0.6, -1.0, 2.3), 0.12, oro())
        bastone((-1.75, -1.1, 3.55), (0, -4, 0), 1.2)
    return view((0, 0, 2.95), 67)


def card_56():
    """Bronzzignac del Castello Ipotecato: il fantasma di casa. Sfrattato anche lui, con la palla al piede."""
    maniero("5a3a9a", "3a5a7a", "7a6ac8", "3a2a70", x=-1.2, y=13, size=1.5, night=True)
    yield
    # un fantasma con la gorgiera e la valigia
    with posed((-0.2, -0.2, 0), (0, 6, 10)):
        beast([((0, 0, 3.3), (1.25, 1.05, 1.25)), ((0, 0, 1.75), (1.2, 1.0, 1.2), (0, 0, 0), 4, 2.6, 0.1)] + [((math.cos(i * math.tau / 8) * 1.0, math.sin(i * math.tau / 8) * 0.85, 0.85 + 0.12 * (i % 2)), (0.45, 0.42, 0.55)) for i in range(8)], [],
                  "cielo", ((-0.45, 3.5, 0.42), (0.45, 3.5, 0.42)), ("broncio", 0, 2.75, 0.45, 0.12), (((1.75, -0.8, 1.9), "presa", (1.0, -0.1, 2.4)), ((-1.65, -1.0, 2.9), "aperta", (-1.0, -0.1, 2.4))), open_=0.6, look=(0.3, -1, 0), pod=0)
        for s in (-1, 1):
            tube("ciglio", [(s * 0.8, -1.05, 3.95, 0.05), (s * 0.45, -1.2, 4.15, 0.1), (s * 0.12, -1.2, 4.2, 0.05)], flat("4a4a98"))
        for i in range(16):
            a = i * math.tau / 16
            ball("gorgiera", (math.cos(a) * 1.15, math.sin(a) * 0.98, 2.28), (0.3, 0.3, 0.2), flat("ffffff"))
        parrucca(SimpleNamespace(c=V((0, 0, 3.35)), r=V((1.2, 1.0, 1.2)), hs=1.0), "coda", "fff4e4")
    suitcase((1.75, -1.0, 0.55), (0, 6, 0), 0.85, "e8743c")
    ball("palla", (-1.95, -1.7, 0.55), 0.55, flat("4a4668", coat=0.7))
    for i in range(6):
        t = i / 5
        ball("anello", (-1.45 + t * 1.2, -1.6 + 0.4 * t, 0.35 + 0.5 * t * t), (0.17, 0.08, 0.1), flat("8a94b8", coat=0.8), (0, 30 * (i % 2), 0))
    return view((0, 0, 2.75), 63)


def card_57():
    """Sgrafopone Terzo in Linea: la terza matrioska. Sta sempre dentro a qualcun altro."""
    salone("ocra", segni=((-2.5, 6.6, 1.6, 2.0), (2.5, 6.6, 1.6, 2.0)))
    yield
    def doll(x, y, s, c, c2, top=True, half=False):
        prof = [(0, 0), (0.95, 0), (1.25, 0.8), (1.2, 1.5)]
        lathe("bambola", [(r * s, z * s) for r, z in prof + ([(1.1, 1.5), (0, 1.3)] if half else [(0.95, 2.05), (0.92, 2.5), (0.75, 3.05), (0, 3.35)])], flat(c, coat=0.7), (x, y, 0))
        lathe("fascia", [(1.2 * s, 1.25 * s), (1.27 * s, 1.25 * s), (1.25 * s, 1.52 * s), (1.18 * s, 1.52 * s)], flat(c2, coat=0.5), (x, y, 0))
        ball("fiore", (x, y - 1.18 * s, 0.75 * s), (0.36 * s, 0.1, 0.36 * s), flat(c2))
        ball("cuore", (x, y - 1.28 * s, 0.75 * s), (0.15 * s, 0.06, 0.15 * s), flat(GOLD))
    doll(-1.7, 1.0, 1.35, "c8304c", "ffd23a")
    doll(1.8, 1.0, 1.1, "3a6ad8", "ff9ab8")
    for x, z, s in ((-1.7, 3.35, 1.35), (1.8, 2.75, 1.1)):
        ball("viso", (x, 1.0 - 0.62 * s, z), (0.62 * s, 0.35 * s, 0.6 * s), flat("ffe0c8"))
        for q in (-1, 1):
            ball("occhio", (x + q * 0.22 * s, 1.0 - 0.96 * s, z + 0.08), (0.07 * s, 0.04, 0.09 * s), flat(INK))
            ball("guancia", (x + q * 0.36 * s, 1.0 - 0.88 * s, z - 0.14 * s), (0.12 * s, 0.05, 0.1 * s), flat("ff7f9c"))
        tube("bocca", [(x - 0.12 * s, 1.0 - 0.98 * s, z - 0.2 * s, 0.03), (x, 1.0 - 1.0 * s, z - 0.26 * s, 0.035), (x + 0.12 * s, 1.0 - 0.98 * s, z - 0.2 * s, 0.03)], flat(INK), seg=6)
        corona((x, 1.0, z + 0.86 * s), (0, 4, 0), 0.62 * s)
    doll(0.05, -1.4, 0.95, "8a4ad8", "5fd8a0", half=True)
    with posed((0.05, -1.4, 0.1), (0, -5, 0), 0.72):
        c = nobile("topo", "ardesia", "8a4ad8", right=(1.65, -0.9, 3.0, "aperta"), left=(-1.6, -0.9, 3.0, "aperta"), legs=None, mouth="denti", open_=0.95, brows="giu")
        corona(c.top(0, 0.0), (0, 8, 0), 0.6, CARTONE)
    return view((0, 0, 2.85), 60)


def card_58():
    """Spebizilla il Pignorato: il vestito era la tenda. La tenda era del salone. Il bastone è rimasto."""
    salone("bottiglia", segni=((-2.5, 5.4, 1.4, 1.9),), finestra=(1.6, "ffd88a"))
    yield
    with posed((-0.3, -0.2, 0), (0, 0, 8)):
        c = dama("rana", "salvia", "c8304c", motif="righe", right=(1.85, -0.7, 2.7, "aperta"), left=(-1.85, -0.7, 2.7, "aperta"), mouth="riso", open_=0.4, brows=None, look=(0.3, -1, 0.1), wig=None)
        tube("bastone", [(-2.3, 0.1, c.z0 - 0.02, 0.12), (2.3, 0.1, c.z0 - 0.02, 0.12)], oro(), per=2)
        for s in (-1, 1):
            ball("pomo", (s * 2.4, 0.1, c.z0 - 0.02), 0.26, oro())
            for i in range(3):
                x = s * (0.95 + i * 0.42)
                tube("anello", [(x + math.cos(a) * 0.17, 0.1, c.z0 - 0.05 + math.sin(a) * 0.2, 0.04) for a in (0, 1.05, 2.1, 3.14, 4.2, 5.24, 6.28)], flat("c8842a", coat=0.8), seg=6)
            tube("drappo", [(s * 0.7, 0.05, c.z0 - 0.15, 0.3), (s * 1.5, 0.05, c.z0 - 0.75, 0.32), (s * 1.95, 0.1, c.z0 - 1.6, 0.22)], flat("c8304c", coat=0.2))
        ball("nappa", (0.0, -1.0, 1.75), (0.2, 0.16, 0.36), oro())
        piume((0.1, 0, 4.35), 2, 0.8, ("ffd23a", "fff4e4"), 0.1)
    return view((-0.2, 0, 2.95), 61)


def card_59():
    """Sgrafomino il Decaduto: la portantina è una carriola. L'autista vuole un aumento."""
    strada("ffa8b8", "8a5aa0", "f0d8c0", "6a8ac0")
    yield
    with posed((-0.35, 0, 0), (0, -5, 0)):
        t = empty((0, 0, 0.75))
        bm = bmesh.new()
        lo = [bm.verts.new(p) for p in ((-1.0, -0.6, 0), (1.0, -0.6, 0), (1.0, 0.7, 0), (-1.0, 0.7, 0))]
        hi = [bm.verts.new(p) for p in ((-1.6, -0.95, 1.0), (1.35, -0.95, 1.0), (1.35, 1.0, 1.0), (-1.6, 1.0, 1.0))]
        bm.faces.new(lo)
        for i in range(4):
            bm.faces.new((lo[i], lo[(i + 1) % 4], hi[(i + 1) % 4], hi[i]))
        o = k.link("cassone", k.mesh_of(bm), flat("3aa078", coat=0.5))
        o.data.shade_flat()
        o.modifiers.new("s", "SOLIDIFY").thickness = 0.1
        o.parent = t
        wheel((-1.6, -0.1, 0.5), 0.5, 0.28, GOLD, (0, 0, 90))
        for y in (-0.7, 0.8):
            tube("stanga", [(-1.6, y * 0.3, 0.55, 0.08), (0.9, y, 0.9, 0.08), (2.6, y, 1.6, 0.08)], flat(WOOD))
        with posed((-0.15, 0.1, 1.2), (0, -8, 12), 0.8):
            c = nobile("conte", "cipria", "4a5ad8", right=(1.35, -1.0, 2.1, "aperta"), left=(-1.5, -1.0, 3.0, "punta"), legs="steso", L=0.45, mouth="riso", open_=0.35, brows="su", wig="torre", look=(-0.5, -1, 0))
            piume(cresta(c, -0.2), 2, 0.6, ("ffd23a", "ff6a7a"))
    topino((2.15, -0.4, 0), 1.45, -14, "f0d0a0", up=0.4, look=(-0.7, -1, 0.3))
    drops(((2.85, -1.2, 2.6),), 1.3)
    return view((0, 0, 3.0), 57)


def card_60():
    """Grulatto del Salone Vuoto: a tavola siamo sempre in tredici. Lui e dodici sedie vendute."""
    salone("petrolio", segni=((0, 7.0, 2.4, 1.6),), lampada=False)
    yield
    # il tavolo lunghissimo, di infilata
    box("tavolo", (3.0, 6.6, 0.24), flat("9a4a3a", coat=0.4), (0, -0.2, 1.35), bevel=0.05)
    box("guida", (1.3, 6.7, 0.03), flat("fff0d2"), (0, -0.2, 1.49), bevel=0.01)
    for x in (-1.2, 1.2):
        for y in (-3.0, 2.6):
            tube("gamba", [(x, y, 1.3, 0.15), (x, y, 0.05, 0.12)], flat("9a4a3a"), per=2)
    with posed((0, 3.4, 0.35), (0, 0, 0), 0.95):
        nobile("caprone", "cielo", "c8304c", right=(1.35, -1.0, 2.4, "presa"), left=(-1.35, -1.0, 2.4, "presa"), legs=None, mouth="muso", open_=0.55, brows="su", monocolo=-1)
    argenteria((1.28, 2.2, 3.3), "forchetta", (0, 10, 0), 0.85)
    argenteria((-1.28, 2.2, 3.3), "coltello", (0, -10, 0), 0.85)
    candelabro((-0.95, 0.4, 1.5), 0.6)
    candelabro((0.95, 0.4, 1.5), 0.6)
    lathe("piatto", [(0, 0), (0.7, 0.02), (0.95, 0.12), (0, 0.08)], flat(WHITE, coat=0.7), (0, -1.75, 1.5))
    lathe("bordo", [(0.8, 0.09), (0.92, 0.13), (0.8, 0.12)], oro(), (0, -1.75, 1.5))
    # un'oliva col suo bravo stecchino
    ball("oliva", (0, -1.8, 1.8), (0.27, 0.24, 0.24), flat("8fc83a", coat=0.9))
    tube("stecchino", [(0, -1.8, 1.9, 0.03), (0.28, -1.85, 2.55, 0.03)], flat(WOOD), per=2, seg=6)
    ball("pomo", (0.3, -1.85, 2.6), 0.09, flat(RED))
    return view((0, 0, 2.7), 62, (-0.6, -11.5, 5.4))


def card_61():
    """Rinerello del Salone Vuoto: i quadri li rifà lui. Coi pastelli, direttamente sul muro."""
    room("fcc0c6", "9474bc", "7c5ca4", "a04468")
    for x, z, w, h in ((-2.0, 5.4, 2.1, 2.6), (2.2, 6.6, 1.5, 1.7)):
        segno((x, 5.5, z), w, h, "fff0ea", chiodo=False)
    t = flat("4a5ad8")
    for x, z, w, h, c in ((-2.0, 5.4, 2.1, 2.6, "e8743c"), (2.2, 6.6, 1.5, 1.7, "3aa078")):
        pts = [(x - w / 2, z - h / 2), (x + w / 2 + 0.08, z - h / 2 + 0.1), (x + w / 2, z + h / 2 + 0.08), (x - w / 2 - 0.05, z + h / 2), (x - w / 2, z - h / 2 - 0.05)]
        for a, b in zip(pts, pts[1:]):
            tube("pastello", [(a[0], 5.42, a[1], 0.07), (b[0], 5.42, b[1], 0.07)], flat(c), per=2, seg=8)
    # l'autoritratto a stecchino con la corona
    tube("faccia", [(-2.0 + math.cos(a * math.tau / 14) * 0.62, 5.4, 5.3 + math.sin(a * math.tau / 14) * 0.7, 0.05) for a in range(15)], t, per=2, seg=8)
    for q in (-0.22, 0.22):
        ball("occhio", (-2.0 + q, 5.38, 5.45), 0.09, t)
    tube("bocca", [(-2.3, 5.38, 5.05, 0.045), (-2.0, 5.38, 4.92, 0.045), (-1.7, 5.38, 5.05, 0.045)], flat(RED), seg=8)
    tube("corona", [(-2.45, 5.38, 6.0, 0.05), (-2.4, 5.38, 6.4, 0.05), (-2.2, 5.38, 6.1, 0.05), (-2.0, 5.38, 6.45, 0.05), (-1.8, 5.38, 6.1, 0.05), (-1.6, 5.38, 6.4, 0.05), (-1.55, 5.38, 6.0, 0.05)], flat("f0a81a"), per=2, seg=8)
    ball("sole", (2.2, 5.4, 6.8), (0.35, 0.05, 0.35), flat("ffb43a"))
    for i in range(6):
        a = i * math.tau / 6
        tube("raggio", [(2.2 + math.cos(a) * 0.45, 5.4, 6.8 + math.sin(a) * 0.45, 0.04), (2.2 + math.cos(a) * 0.65, 5.4, 6.8 + math.sin(a) * 0.65, 0.04)], flat("ffb43a"), per=2, seg=6)
    yield
    with posed((0.35, 0, 0), (0, 0, 6)):
        c = nobile("gatto", "lilla", "2fa0a0", right=(1.5, -1.1, 2.4, "aperta"), left=(-1.5, -0.8, 3.5, "presa"), mouth="riso", open_=0.75, look=(-0.6, -1, 0.3))
        ball("basco", c.top(0.1, 0.05), (0.95, 0.85, 0.28), flat("d8304c"), (0, 12, 0))
        tube("picciolo", [(*c.top(0.12, 0.25), 0.07), (*c.top(0.15, 0.5), 0.06)], flat("d8304c"), per=2)
    tube("pastello", [(-1.25, -1.1, 3.3, 0.19), (-1.4, -1.1, 4.2, 0.19), (-1.45, -1.1, 4.5, 0.04)], flat("ff7a3a"), per=2)
    for x, y, c, a in ((1.7, -1.9, "4a8af0", 20), (2.2, -1.2, "ffd23a", -40), (-1.5, -2.0, "4fc86a", 70)):
        tube("pastello", [(x, y, 0.12, 0.13), (x + math.cos(math.radians(a)) * 0.75, y + math.sin(math.radians(a)) * 0.75, 0.12, 0.13)], flat(c), per=2)
    return view((-0.05, 0, 3.0), 63)


def card_62():
    """Buccodorso il Pignorato: il lampadario no! Quello è di sua nonna. Anche lei era lassù."""
    salone("reale", segni=((-2.5, 5.2, 1.5, 2.0), (2.4, 5.0, 1.5, 2.0)))
    yield
    lampadario((0, 0, 5.5), 1.45, rot=(0, -10, 0))
    with posed((0.0, -0.35, 1.05), (0, 10, 0), 0.9):
        nobile("topo", "pesca", "8a4ad8", right=(0.95, -0.5, 4.75, "presa"), left=(-0.95, -0.5, 4.75, "presa"), legs="salto", mouth="urlo", open_=0.98, pupil=0.28, look=(0, -1, -0.7), hand=1.05)
    piccione((-1.9, -1.4, 0), 1.0, 24, hat="cilindro", look=(0.6, -1, 0.9))
    box("scaletta", (1.3, 0.6, 0.7), flat(WOOD), (1.9, -1.0, 0.35), bevel=0.05)
    cartellino((2.0, -1.4, 0.5), (0, 8, 0), 0.5)
    return view((0, 0, 3.35), 60)


def card_63():
    """Ploccomino Senza Feudo: regna su una panchina. I sudditi vanno e vengono, soprattutto col pane."""
    parco("ffc8a8", "78b85c", siepi=True, hills="c87a6a")
    yield
    w = flat("c8743c", coat=0.3)
    for z in (1.0, 1.95, 2.45):
        box("asse", (4.6, 0.75 if z == 1.0 else 0.14, 0.16 if z == 1.0 else 0.38), w, (0, 0.2 if z == 1.0 else 0.7, z), bevel=0.05)
    for x in (-1.9, 1.9):
        tube("gamba", [(x, 0, 0.05, 0.12), (x, 0.3, 0.95, 0.1), (x, 0.8, 2.6, 0.1)], flat("3a4a78", coat=0.6))
    with posed((0, -0.05, 0.2), (0, 0, 0), 0.95):
        c = nobile("cane", "avorio", "b8304c", right=(1.45, -1.0, 2.6, "presa"), left=(-1.4, -1.0, 1.6, "aperta"), legs="seduto", L=0.75, mouth="riso", open_=0.42, brows="su", wig="riccioli")
        corona(c.top(0, 0.18), (0, -6, 0), 0.8, cerotto=True)
    # lo scettro sturalavandini
    tube("scettro", [(1.45, -1.25, 1.4, 0.08), (1.45, -1.25, 4.1, 0.08)], flat("ffd98a"), per=2)
    lathe("ventosa", [(0.5, 0), (0.55, 0.05), (0.35, 0.42), (0.12, 0.55), (0, 0.55), (0, 0.4), (0.4, 0)], flat("e8483c", coat=0.5), (1.45, -1.25, 4.6), (180, 0, 0))
    for x, y, r, h in ((-1.9, -2.0, 30, None), (-0.75, -2.4, 10, "corona"), (1.5, -2.2, -30, None)):
        piccione((x, y, 0), 0.8, r, hat=h, look=(0.2 * -x, -1, 0.7))
    return view((0, 0, 2.7), 63)


def card_64():
    """Froccobrax Terzo in Linea: resta in linea da tre generazioni. Tu-tu-tu."""
    salone("cipria", segni=((-2.5, 6.4, 1.5, 1.9), (2.5, 6.4, 1.5, 1.9)))
    yield
    with posed((0, 0, 0), (0, -5, 0)):
        c = dama("conte", "avorio", "3a9ad8", motif="pois", right=(1.3, -0.7, 3.55, "presa"), left=(-1.55, -1.0, 2.0, "aperta"), mouth="muso", open_=0.4, brows="su", look=(0.6, -1, 0.3), wig="riccioli")
        cilindro(c.top(-0.1, 0.12), (0, -14, 0), 0.55, "e8486a", GOLD, buco=False)
    can = empty((1.0, -1.0, 3.65), (0, 78, -12))
    lathe("barattolo", [(0, 0), (0.42, 0), (0.42, 0.85), (0.36, 0.85), (0.36, 0.1), (0, 0.1)], flat(STEEL, coat=0.8), parent=can)
    lathe("etichetta", [(0.42, 0.2), (0.45, 0.2), (0.45, 0.68), (0.42, 0.68)], flat("e8483c"), parent=can)
    tube("spago", [(1.75, -1.1, 3.85, 0.035), (2.5, -1.5, 2.5, 0.035), (1.2, -2.2, 0.6, 0.035), (-0.8, -2.4, 0.4, 0.035), (-2.0, -2.0, 0.95, 0.035)], flat("fff0a0"), seg=6)
    # l'altro capo: un altro barattolo, e sopra il piccione
    can = empty((-2.15, -2.0, 0.85), (0, -80, 0))
    lathe("barattolo", [(0, 0), (0.4, 0), (0.4, 0.75), (0, 0.75)], flat(STEEL, coat=0.8), (0, 0, -0.3), parent=can)
    piccione((-1.95, -1.3, 0), 1.1, 20, look=(0.6, -1, 0.6))
    return view((-0.05, 0, 2.9), 63)


def card_65():
    """Brongalauro dell'Asta Giudiziaria: fa la statua, così non lo vendono. Offrono già venti."""
    asta("petrolio", x=-2.4)
    yield
    piedistallo((0.1, 0, 0), 1.25, 2.0, "fff4e4", n="20")
    with posed((0.1, 0, 1.25), (0, 4, 0), 0.92):
        c = nobile("maiale", "avorio", "f0e4d8", vest="fff4ea", trim="e8d4c4", pants="f0e4d8", socks="f0e4d8", shoes="d8c4bc", right=(1.75, -0.7, 4.1, "punta"), left=(-1.3, -0.7, 1.75, "presa"), legs="danza", mouth="boh", open_=0.95, look=(0.9, -1, 0.5), blush=False, pupil=0.32, buttons=False)
        for i in range(9):
            a = math.radians(180 + i * 22.5)
            ball("alloro", (math.cos(a) * 1.0, c.c.y + math.sin(a) * 0.85, c.c.z + 0.55), (0.28, 0.12, 0.16), oro(), (0, 0, math.degrees(a)))
    piccione((1.95, -0.7, 5.6), 0.6, 20, look=(-0.7, -1, -0.3))
    drops(((-1.2, -1.0, 5.6),), 1.5)
    return view((0.1, 0, 3.7), 57)


def card_66():
    """Spebidorso il Pignorato: il letto era qui. Il gesso conferma."""
    salone("notte", segni=((0.2, 7.0, 1.5, 1.6),))
    yield
    chalk = flat("ffffff", glow=1)
    def line(pts):
        for a, b in zip(pts, pts[1:]):
            tube("gesso", [(*a, 0.05), (*b, 0.05)], chalk, per=2, seg=6)
    # il letto disegnato sul pavimento, e lui disteso dentro
    y0, y1 = -2.7, 2.9
    line([(-1.75, y0, 0.04), (1.75, y0, 0.04), (1.75, y1, 0.04), (-1.75, y1, 0.04), (-1.75, y0, 0.04)])
    line([(-1.75, 1.2, 0.04), (1.75, 1.2, 0.04)])
    line([(-1.2, 1.5, 0.04), (1.2, 1.5, 0.04), (1.2, 2.6, 0.04), (-1.2, 2.6, 0.04), (-1.2, 1.5, 0.04)])
    for x in (-1.75, 1.75):
        ball("pomo", (x, y1, 0.05), (0.2, 0.2, 0.04), chalk)
    with posed((0, -1.6, 0.65), (-76, 0, 0), 0.82):
        c = nobile("conte", "cipria", "8fd8c0", trim="ffffff", vest="8fd8c0", pants="8fd8c0", socks="ffd23a", shoes="ffd23a", legs="piedi", right=(1.0, -0.95, 1.6, "presa"), left=(-1.0, -0.95, 1.6, "presa"), mouth="muso", open_=0.95, jabot=False, look=(0, -0.8, -0.9), brows="triste", pupil=0.36, flare=False)
        nightcap(c.top(0, 0.05), 0.75, "ffb43a", 1)
    ball("gessetto", (2.3, -1.6, 0.1), (0.3, 0.1, 0.1), flat(WHITE), (0, 0, 30))
    return view((0, 0, 1.1), 62, (-0.5, -8.6, 8.4))


def card_67():
    """Cicccodorso del Monte dei Pegni: in vetta al Monte. Bandiera piantata, orologio impegnato."""
    cielo("6ac0f0")
    box("cielo", (70, 0.1, 30), flat("6ac0f0", glow=1), (0, 23.5, -20), bevel=0.01)
    for x, z, s in ((-4.5, 5, 1.6), (5, 8, 1.7), (-5, 12, 1.2)):
        cloud((x, 21, z), s)
    yield
    rng = random.Random(11)
    for i in range(46):
        a, h = rng.uniform(-math.pi, 0), rng.random() ** 1.2
        r = (1 - h) * 3.2
        x, y, z = math.cos(a) * r, 0.6 + math.sin(a) * r * 0.55, -0.6 + h * 3.1
        c = rng.choice(("e2563a", "4a90d9", "4fae8c", "b06ad0", "ff9ab8", "fff0d2", "ffb43a"))
        kind = i % 6
        if kind == 0:
            clock((x, y - 0.3, z), 0.5, i % 12, 15, (0, rng.uniform(-30, 30), 0), frame=c)
        elif kind == 1:
            box("cassa", (0.9, 0.9, 0.75), flat(c, coat=0.3), (x, y, z), (0, rng.uniform(-25, 25), rng.uniform(-30, 30)), bevel=0.06)
        elif kind == 2:
            lathe("vaso", [(0, 0), (0.25, 0), (0.5, 0.5), (0.2, 0.95), (0.32, 1.15), (0, 1.15)], flat(c, coat=0.6), (x, y, z - 0.4), (0, rng.uniform(-40, 40), 0))
        elif kind == 3:
            ball("cuscino", (x, y, z), (0.65, 0.5, 0.4), flat(c), (0, rng.uniform(-30, 30), 0))
        elif kind == 4:
            cornice((x, y - 0.35, z), 0.7, 0.9, (0, rng.uniform(-40, 40), 0), c, spessa=0.13)
        else:
            suitcase((x, y, z - 0.4), (0, rng.uniform(-25, 25), 0), 0.55, c)
    ball("monte", (0, 1.2, -0.8), (3.0, 1.6, 2.9), flat("7a5aa0"))
    with posed((-0.25, -0.1, 2.35), (0, -5, 8), 0.74):
        c = nobile("caprone", "menta", "e8483c", right=(1.55, -0.8, 3.0, "presa"), left=(-1.45, -0.8, 1.7, "aperta"), legs="marcia", mouth="riso", open_=0.5, brows="giu")
    tube("asta", [(0.85, -0.75, 2.4, 0.07), (0.85, -0.75, 6.7, 0.06)], flat(WOOD), per=2)
    box("bandiera", (1.35, 0.07, 0.85), flat("ffd23a"), (1.55, -0.75, 6.25), (0, 5, 0), bevel=0.02)
    box("toppa", (0.36, 0.1, 0.34), flat("e8486a"), (1.75, -0.76, 6.15), (0, 18, 0), bevel=0.02)
    return view((0.1, 0, 3.2), 56)


def card_68():
    """Tanebrax del Salone Vuoto: il tappeto ha più buche di un campo da golf. Appunto."""
    salone("bottiglia", segni=((-2.4, 6.6, 1.5, 1.9), (2.4, 6.6, 1.5, 1.9)))
    yield
    box("tappeto", (5.4, 6.2, 0.05), flat("d8485a"), (0, -0.6, 0.03), bevel=0.01)
    box("tappeto", (4.8, 5.6, 0.06), flat("ffb43a"), (0, -0.6, 0.035), bevel=0.01)
    box("tappeto", (4.3, 5.1, 0.07), flat("a8305a"), (0, -0.6, 0.04), bevel=0.01)
    for x, y in ((1.6, -2.0), (-1.7, -2.4), (2.0, 0.9)):
        ball("buca", (x, y, 0.07), (0.42, 0.34, 0.03), flat("3a1c38"))
    tube("asta", [(1.6, -1.95, 0, 0.05), (1.6, -1.95, 2.6, 0.05)], flat(WHITE), per=2)
    box("bandierina", (0.75, 0.05, 0.5), flat("ffd23a"), (1.98, -1.95, 2.35), bevel=0.01)
    ball("biglia", (0.75, -2.3, 0.22), 0.17, flat(WHITE, coat=0.8))
    with posed((-0.55, 0, 0), (0, 5, 12)):
        c = nobile("conte", "pesca", "4a5ad8", right=(0.5, -1.4, 1.9, "presa"), left=(0.1, -1.4, 2.2, "presa"), mouth="boh", open_=0.55, look=(0.8, -1, -0.8), baffi="su", browc="7a3a28", brows="giu")
        block("coppola", c.top(0, -0.05), (0.98, 0.98, 0.3), flat("ffb43a"), n=2.6)
        ball("visiera", c.top(0, -0.18) + V((0, -0.95, 0)), (0.6, 0.4, 0.09), flat("ffb43a"))
    # l'ombrello che fa da mazza
    tube("ombrello", [(-0.25, -1.75, 2.6, 0.06), (0.0, -2.0, 1.6, 0.17), (0.2, -2.15, 0.7, 0.1), (0.3, -2.2, 0.3, 0.05)], flat("3aa8c8", coat=0.3))
    tube("manico", [(-0.25, -1.75, 2.6, 0.08), (-0.4, -1.7, 3.0, 0.08), (-0.65, -1.7, 2.95, 0.08), (-0.65, -1.7, 2.75, 0.07)], flat(WOOD))
    return view((0, 0, 2.55), 63)


def card_69():
    """Tagatto del Castello Ipotecato: il drago custodiva il tesoro. Ora scalda i toast."""
    maniero("ffb87a", "a8a860", "c8a8d8", "8a3a70", x=-2.0, y=14, size=1.2)
    yield
    with posed((1.3, 0.2, 0), (0, 0, -22), 0.95):
        beast([((0, 0, 1.3), (1.0, 0.95, 1.15)), ((0, -0.35, 2.9), (0.85, 0.8, 0.72)), ((0, -1.0, 2.65), (0.55, 0.5, 0.4)), ((-0.6, -0.6, 0.2), (0.4, 0.55, 0.22)), ((0.6, -0.6, 0.2), (0.4, 0.55, 0.22))],
              [[(0, 0, 1.8, 0.65), (0, -0.25, 2.7, 0.55)], [(0.5, 0.6, 0.6, 0.45), (1.4, 0.7, 0.35, 0.3), (2.0, 0.4, 0.6, 0.1)]], "menta", ((-0.36, 3.25, 0.32), (0.36, 3.25, 0.32)), ("o", 0, 2.55, 0.2, 0.17),
              (((1.05, -0.95, 1.5), "aperta", (0.8, 0, 1.8)), ((-1.05, -0.95, 1.5), "aperta", (-0.8, 0, 1.8))), lambda p, n: "ffe8a0" if n.y < -0.1 and (p.x / 0.62) ** 2 + ((p.z - 1.3) / 0.9) ** 2 < 1 and p.y < -0.3 else None, open_=0.7, look=(-0.4, -1, -0.2))
        for s in (-1, 1):
            tube("corno", [(s * 0.42, 0, 3.45, 0.2), (s * 0.62, 0.1, 3.95, 0.14), (s * 0.55, 0, 4.35, 0.02)], oro())
            block("ala", (s * 1.25, 0.6, 2.3), (0.55, 0.08, 0.65), flat("3a9a88"), (0, s * 40, 0), n=2.4, taper=0.5)
    flame((0.75, -1.6, 2.2), (0, -112, 0), 0.6)
    with posed((-1.45, -0.4, 0), (0, 0, 14), 0.88):
        nobile("gatto", "avorio", "d8304c", right=(1.05, -1.5, 1.6, "presa"), left=(-1.35, -1.0, 1.9, "aperta"), mouth="riso", open_=0.6, look=(0.8, -1, -0.1), wig="riccioli")
    # il toast sulla forchetta
    argenteria((-0.6, -2.0, 1.35), "forchetta", (0, 74, 0), 0.8)
    block("toast", (0.1, -2.05, 1.5), (0.4, 0.1, 0.42), flat("e8a850"), n=4)
    block("mollica", (0.1, -2.13, 1.5), (0.3, 0.08, 0.32), flat("ffe0a0"), n=4)
    return view((0, 0, 2.6), 60)


def card_70():
    """Patmbagnac il Decaduto: il ritratto gli è caduto in testa. Finalmente somiglia."""
    salone("ocra", segni=((0.1, 7.0, 2.4, 1.9),))
    yield
    with posed((0, 0, 0), (0, -6, 0)):
        nobile("maiale", "cipria", "3a7ad8", right=(1.6, -1.2, 2.0, "aperta"), left=(-1.6, -1.2, 2.0, "aperta"), mouth="muso", open_=0.55, brows="su", look=(0.2, -1, 0.5), wig="riccioli")
        cornice((0, -0.75, 3.35), 2.75, 2.7, (0, 9, 0), None, spessa=0.34)
        # i brandelli della tela, rivolti verso chi guarda
        t = empty((0, -0.85, 3.35), (0, 9, 0))
        for i in range(12):
            a = (i + 0.5) * math.tau / 12
            q = max(abs(math.cos(a)), abs(math.sin(a)))
            r = 1.38 / q
            bm = bmesh.new()
            w = 0.36
            n = V((-math.sin(a), 0, math.cos(a)))
            d = V((math.cos(a), 0, math.sin(a)))
            tip = d * (r - 0.6) + V((0, -0.28, 0))
            bm.faces.new([bm.verts.new(d * r + n * w), bm.verts.new(d * r - n * w), bm.verts.new(tip)])
            o = k.link("strappo", k.mesh_of(bm), flat(("8a5ad8", "a87ae8")[i % 2]))
            o.data.shade_flat()
            o.modifiers.new("s", "SOLIDIFY").thickness = 0.04
            o.parent = t
    for i in range(4):
        a = math.radians(40 + i * 33)
        ball("stellina", (math.cos(a) * 1.7, -0.6, 5.7 + math.sin(a) * 0.5), 0.17, flat("ffe45a", glow=1))
    return view((0, 0, 3.0), 65)


def card_71():
    """Frotoldo il Decaduto: pesca i desideri degli altri. Quelli in fondo alla fontana."""
    parco("ffd8a0", "88c060", siepi=True, hills="e8a868")
    yield
    m = flat("f4ecf8", coat=0.3)
    lathe("vasca", [(0, 0), (2.6, 0), (2.85, 0.35), (2.75, 1.2), (3.0, 1.35), (2.6, 1.4), (2.45, 0.5), (0, 0.5)], m, (0.3, -0.5, 0)).scale = (1, 0.72, 1)
    lathe("acqua", [(0, 1.0), (2.5, 1.0), (2.5, 1.05), (0, 1.05)], flat("5ac8f0", coat=0.8), (0.3, -0.5, 0)).scale = (1, 0.72, 1)
    with posed((-1.3, 0.35, 1.15), (0, 0, 16), 0.85):
        c = nobile("rana", "ardesia", "e8743c", right=(1.35, -1.2, 2.6, "presa"), left=(-1.35, -1.0, 1.4, "aperta"), legs="seduto", L=0.4, mouth="boh", open_=0.6, look=(0.7, -1, -0.6))
        cilindro(c.top(0, 0.05), (0, -10, 0), 0.75)
    tube("canna", [(-0.4, -1.0, 2.9, 0.08), (0.9, -1.1, 4.7, 0.06), (1.75, -1.1, 5.2, 0.03)], flat(WOOD))
    tube("lenza", [(1.75, -1.1, 5.2, 0.025), (1.75, -1.15, 3.0, 0.025)], flat(WHITE), per=2, seg=6)
    tube("calamita", [(1.45, -1.15, 2.35, 0.14), (1.45, -1.15, 2.75, 0.14), (1.75, -1.15, 3.0, 0.14), (2.05, -1.15, 2.75, 0.14), (2.05, -1.15, 2.35, 0.14)], flat(RED, coat=0.5))
    for x in (1.45, 2.05):
        ball("polo", (x, -1.15, 2.3), (0.17, 0.17, 0.14), flat(STEEL, coat=0.9))
        lathe("disco", [(0, -0.05), (0.26, -0.05), (0.26, 0.05), (0, 0.05)], oro(), (x, -1.2, 2.0), (90, 14, 0), seg=24)
    for x, y in ((0.2, -1.3), (1.2, -1.7), (2.2, -0.6)):
        lathe("disco", [(0, 0), (0.24, 0), (0.24, 0.05), (0, 0.05)], oro(), (x, y, 1.05), seg=24)
    drops(((1.6, -1.3, 1.45), (2.0, -1.3, 1.3)), 0.9)
    return view((0.05, 0, 2.95), 60)


def card_72():
    """Gruzzignac dell'Asta Giudiziaria: ha starnutito. Ora possiede un elefante di porcellana."""
    asta("granata", x=-2.5)
    yield
    with posed((-1.1, -0.2, 0), (0, -9, 14), 0.95):
        nobile("topo", "avorio", "3aa8a0", right=(1.35, -1.0, 4.0, "presa"), left=(-0.55, -1.6, 2.7, "presa"), mouth="urlo", open_="dorme", brows="giu")
    paletta((0.05, -1.2, 5.25), "3", (0, 10, 0), 0.9)
    for x, z, s in ((-1.0, 1.95, 0.8), (-0.4, 2.3, 0.6), (-1.5, 2.2, 0.6)):
        drops(((x, -2.6, z),), s * 1.4)
    p = flat("a8d0ff", coat=0.9)
    with posed((1.65, -0.2, 0), (0, 0, -16), 0.92):
        piedistallo((0, 0, 0), 0.7, 1.9, "ffd23a")
        ball("elefante", (0, 0.1, 1.7), (0.95, 0.85, 0.8), p)
        ball("testa", (0, -0.65, 2.45), (0.62, 0.55, 0.6), p)
        for s in (-1, 1):
            ball("orecchio", (s * 0.85, -0.45, 2.55), (0.5, 0.12, 0.6), p, (0, s * 14, 0))
            ball("rosa", (s * 0.87, -0.56, 2.55), (0.33, 0.08, 0.42), flat("ff9ab8"), (0, s * 14, 0))
            tube("zampa", [(s * 0.55, -0.4, 1.3, 0.3), (s * 0.55, -0.45, 0.8, 0.3)], p, per=2)
            ball("occhio", (s * 0.25, -1.15, 2.65), 0.08, flat(INK))
        tube("proboscide", [(0, -1.1, 2.4, 0.24), (0, -1.45, 1.95, 0.18), (0.1, -1.75, 2.0, 0.14), (0.25, -1.85, 2.4, 0.13)], p)
        ball("fiore", (0, -0.75, 1.65), (0.24, 0.08, 0.24), flat("ffd23a"))
    return view((0.05, 0, 3.0), 60)


def card_73():
    """Buzzignac Terzo in Linea: guada lo stagno dietro a due paperelle. Loro hanno la precedenza."""
    cielo("ff9ac0")
    for x, z, s in ((-4, 11, 1.5), (5, 9, 1.4)):
        cloud((x, 22, z), s, "ffe0ec")
    for x, s in ((-6, 5), (2, 3.6), (8, 5.4)):
        ball("collina", (x, 20, -0.5), (6, 1, s), flat("9a5ab0"))
    box("stagno", (70, 60, 0.2), flat("3aa8b8", coat=0.4), (0, 14, -0.1), bevel=0.01)
    rng = random.Random(2)
    for _ in range(9):
        lathe("ninfea", [(0, 0), (rng.uniform(0.4, 0.8), 0), (0.4, 0.06), (0, 0.06)], flat("4fc87a"), (rng.uniform(-5, 5), rng.uniform(1.5, 9), 0.02))
    yield
    with posed((0.75, 0.2, -0.55), (0, -6, 16), 1.12):
        nobile("gufo", "cipria", "3a5ad8", right=(1.6, -0.7, 2.9, "presa"), left=(-1.5, -1.0, 2.4, "punta"), mouth="muso", open_=0.55, brows="su", wig="lunga", look=(-0.6, -1, -0.4))
        umbrella((1.6, -0.9, 4.6), (0, 10, 0), "ffd23a", 1.0)
    for r in (1.5, 2.1):
        tube("cerchio", [(0.75 + math.cos(a * math.tau / 24) * r, 0.2 + math.sin(a * math.tau / 24) * r * 0.8, 0.04, 0.05) for a in range(25)], flat("d8fff8", glow=1), per=2, seg=6)
    for x, y, s in ((-1.05, -1.6, 0.85), (-2.25, -1.0, 0.85)):
        with posed((x, y, 0), (0, 0, 40), s):
            y_ = flat("ffd83a", coat=0.6)
            ball("papera", (0, 0.1, 0.4), (0.55, 0.75, 0.42), y_)
            ball("testa", (0, -0.4, 1.0), 0.42, y_)
            tube("coda", [(0, 0.6, 0.5, 0.25), (0, 0.95, 0.85, 0.05)], y_)
            ball("becco", (0, -0.85, 0.92), (0.24, 0.26, 0.1), flat("ff8a34", coat=0.5))
            occhi((0, -0.68, 1.14), 0.14, 0.18, (-0.3, -1, 0))
            corona((0, -0.38, 1.33), (0, 6, 0), 0.42)
    return view((-0.05, 0, 3.0), 61)


def card_74():
    """Spenezilla il Blasonato: l'armatura di rappresentanza. Sotto, il pigiama di casa."""
    salone("granata", segni=((2.6, 6.2, 1.4, 1.9),), tende="4a5ad8")
    yield
    with posed((0, 0, 0), (0, 0, -6), 1.12):
        c = nobile("cane", "avorio", "8fd0ff", trim="8fd0ff", vest="8fd0ff", pants="8fd0ff", socks="8fd0ff", shoes="ff7ab0", jabot=False, right=(1.75, -0.9, 2.1, "presa"), left=(-1.35, -1.1, 1.6, "presa"), mouth="muso", open_=0.4, brows="su", look=(0.3, -1, 0.1), flare=False)
        for x, z in ((-0.4, 1.0), (0.35, 1.2), (0.45, 0.6), (-0.5, 0.45)):
            ball("pois", c.front(x, z, 0.0), (0.12, 0.05, 0.12), flat(WHITE))
        st = flat("c0ccea", coat=0.9)
        block("corazza", (0, -0.05, 2.1), (0.95, 0.72, 0.52), st, n=2.8, taper=-0.1)
        box("costola", (0.12, 0.12, 0.85), oro(), (0, -0.78, 2.1), bevel=0.04)
        ball("cuore", (-0.42, -0.74, 2.2), (0.2, 0.06, 0.2), flat(RED, coat=0.6))
        for q in (-1, 1):
            ball("spallaccio", (q * 0.98, -0.1, 2.35), (0.46, 0.5, 0.36), st)
            tube("bordo", [(q * 0.62, -0.5, 2.22, 0.06), (q * 0.98, -0.6, 2.12, 0.07), (q * 1.36, -0.4, 2.18, 0.05)], oro())
            ball("pompon", (q * 0.38, -0.62, 0.4), 0.17, flat(WHITE))
        lathe("elmo", [(1.2, 0), (1.15, 0.5), (0.7, 1.0), (0, 1.15)], st, c.top(0, -0.5))
        lathe("orlo", [(1.12, -0.08), (1.28, -0.08), (1.28, 0.1), (1.12, 0.1)], oro(), c.top(0, -0.5))
        piume(tuple(c.top(0, 0.55)), 3, 0.95, ("e8385a", "ffd23a", "e8385a"))
        tube("lancia", [(1.75, -1.15, 0.2, 0.1), (1.75, -1.15, 5.2, 0.1)], flat("c8743c"), per=2)
        with posed((1.75, -1.15, 5.2), (0, 0, 0), 1.0):
            for i in range(9):
                q = (i - 4) * 0.17
                tube("setola", [(q * 0.6, 0, 0, 0.08), (q * 1.5, 0, 0.95, 0.07)], flat("ffd23a"), per=2, seg=8)
            box("legaccio", (0.9, 0.3, 0.18), flat(RED), (0, 0, 0.08), bevel=0.04)
        ball("orsetto", (-1.45, -1.35, 1.35), (0.4, 0.3, 0.45), flat("c88a50"))
        ball("orsetto", (-1.45, -1.45, 1.95), 0.32, flat("c88a50"))
        for q in (-1, 1):
            ball("orecchio", (-1.45 + q * 0.27, -1.4, 2.2), 0.13, flat("c88a50"))
            ball("occhio", (-1.45 + q * 0.12, -1.74, 2.0), 0.05, flat(INK))
        ball("muso", (-1.45, -1.72, 1.88), (0.12, 0.08, 0.09), flat("ffe0b0"))
    return view((0, 0, 3.25), 60)


def card_75():
    """Grubizilla del Salone Vuoto: la parrucca tocca il soffitto. Affitta il terzo piano a dei fringuelli."""
    salone("petrolio", segni=((-2.6, 4.6, 1.3, 1.9), (2.6, 4.6, 1.3, 1.9)))
    yield
    with posed((0, 0, -0.35), (0, 0, 0), 0.9):
        dama("conte", "cipria", "e8487a", motif="toppe", right=(1.6, -0.9, 3.7, "aperta"), left=(-1.5, -0.9, 1.9, "aperta"), mouth="riso", open_=0.42, brows="su", look=(0.2, -1, 0.6), wig="riccioli", monocolo=0)
    m, _dark = flat("fff0f4", coat=0.25), flat("e8c4d0")
    # il palazzo di riccioli
    base = 4.15
    for i, (r, h) in enumerate(((1.12, 0.62), (1.0, 0.6), (0.9, 0.58), (0.78, 0.55), (0.62, 0.5))):
        z = base + i * 0.86
        ball("piano", (0.08 * math.sin(i * 1.5), 0.15, z), (r * 1.05, r * 0.9, h), m)
        for j in range(6):
            x = (j - 2.5) * r * 0.42
            ball("ricciolo", (x + 0.08 * math.sin(i * 1.5), -0.62 * r + 0.3 * abs(x) - 0.05, z - 0.36), (0.22, 0.22, 0.2), m)
    # balconcino, finestra e nido
    lathe("arco", [(0, 0), (0.3, 0), (0.3, 0.1), (0, 0.1)], flat("ffd23a", glow=1), (0.0, -0.82, base + 0.32), (90, 0, 0))
    box("finestra", (0.6, 0.12, 0.42), flat("ffd23a", glow=1), (0.0, -0.87, base + 0.12), bevel=0.01)
    box("telaio", (0.06, 0.16, 0.72), flat(WOOD), (0, -0.9, base + 0.25), bevel=0.01)
    box("davanzale", (0.85, 0.3, 0.1), oro(), (0, -0.9, base - 0.1), bevel=0.02)
    lathe("nido", [(0, 0), (0.45, 0.05), (0.62, 0.35), (0.5, 0.38), (0, 0.15)], flat("b87a44"), (0.75, -0.55, base + 1.25))
    for x, y, z, s, c2 in ((0.75, -0.6, base + 1.55, 0.36, "4a90e0"), (-0.95, -0.55, base + 2.0, 0.34, "ffb43a"), (0.0, 0.0, base + 3.95, 0.4, "ff6a5a")):
        ball("fringuello", (x, y, z), (s, s, s * 0.95), flat(c2, coat=0.3))
        occhi((x, y - s * 0.85, z + s * 0.25), s * 0.24, s * 0.4)
        tube("becco", [(x, y - s, z, s * 0.25), (x, y - s * 1.55, z - 0.04, 0.02)], oro())
        tube("coda", [(x + s * 0.6, y + 0.1, z, s * 0.35), (x + s * 1.5, y + 0.15, z + s * 0.5, s * 0.15)], flat(c2), squash=0.5)
    tube("nastro", [(-0.98, -0.3, base + 0.45, 0.09), (0, -0.98, base + 0.62, 0.09), (0.98, -0.3, base + 0.45, 0.09)], flat("e8487a"))
    return view((0, 0, 4.0), 50)


def card_76():
    """Zumlauro il Decaduto: carica a cavallo del destriero di famiglia. A dondolo, per ragioni di fieno."""
    salone("ocra", segni=((-2.4, 6.6, 1.5, 1.8), (2.5, 6.9, 1.4, 1.7)))
    yield
    with posed((0.1, 0, 0.15), (0, 13, 0), 1.0):
        m = flat("f4ecff", coat=0.4)
        for y in (-0.6, 0.6):
            tube("dondolo", [(-2.5, y, 0.75, 0.13), (-1.2, y, 0.1, 0.15), (0, y, -0.05, 0.15), (1.2, y, 0.1, 0.15), (2.5, y, 0.75, 0.13)], flat("e8385a", coat=0.5))
            for x in (-1.0, 1.05):
                tube("zampa", [(x * 1.2, y, 0.2, 0.17), (x, y * 0.7, 1.6, 0.27)], m)
        ball("corpo", (0, 0, 1.85), (1.5, 0.7, 0.75), m)
        tube("collo", [(-1.0, 0, 2.0, 0.55), (-1.5, -0.05, 2.9, 0.42), (-1.7, -0.1, 3.3, 0.38)], m)
        tube("testa", [(-1.6, -0.1, 3.4, 0.4), (-2.2, -0.15, 3.05, 0.32), (-2.5, -0.15, 2.9, 0.27)], m)
        for i in range(5):
            ball("criniera", (-1.05 - i * 0.09, -0.1, 2.5 + i * 0.32), (0.27, 0.3, 0.27), flat("ffb43a"))
        for s in (-1, 1):
            tube("orecchio", [(-1.5, s * 0.2 - 0.1, 3.7, 0.13), (-1.42, s * 0.25 - 0.1, 4.05, 0.02)], m)
        k.eye((-1.85, -0.45, 3.45), 0.17, (-0.3, -1, 0))
        tube("coda", [(1.45, 0, 2.0, 0.16), (2.0, 0, 1.9, 0.24), (2.1, 0, 1.2, 0.06)], flat("ffb43a"))
        block("sella", (0.1, 0, 2.45), (0.75, 0.75, 0.22), flat("4a5ad8", coat=0.3), n=3)
        with posed((0.2, 0, 2.05), (0, 0, -16), 0.82):
            c = nobile("maiale", "cipria", "3aa078", right=(1.35, -0.9, 3.6, "presa"), left=(-1.3, -1.0, 1.8, "presa"), legs=((-0.75, -0.75, -0.3), (0.75, -0.7, -0.3)), L=0.4, mouth="urlo", open_=0.7, brows="giu", look=(-0.6, -1, 0))
            berretta(c.top(0, -0.2), 0.95, (0, 8, 0), "8a5ad8")
        tube("lancia", [(2.4, -0.75, 4.6, 0.09), (-1.5, -1.0, 5.6, 0.05)], flat("ffe0a0"), per=2)
        ball("fiocco", (-1.6, -1.0, 5.65), 0.24, flat(RED))
    return view((0, 0, 3.0), 55)


def card_77():
    """Morgazilla il Blasonato: tiro a una lumaca. I cavalli mangiavano; lei, purtroppo, anche."""
    strada("a8d8ff", "68a858", "f0dcb0", "8ac860", pali=False)
    yield
    carrozza((1.05, 0.5, 0), 1.12, color="b83068")
    with posed((1.05, 0.45, 1.35), (0, 0, 6), 0.72):
        c = dama("gatto", "avorio", "5ac0b0", L=0.8, right=(1.35, -1.0, 2.0, "aperta"), left=(-1.45, -1.0, 2.9, "aperta"), mouth="riso", open_=0.4, brows="su", look=(-0.6, -1, 0), wig="riccioli")
        piume(tuple(c.top(0, 0.25)), 3, 0.62)
    scudo((1.05, -0.5, 1.5), 0.36, (0, 0, 0), "4a5ad8", "ffd23a")
    lumaca((-1.35, -0.9, 0), 0.88, briglie=False, shell="ffb43a", body="b8e0a0")
    for z in (0.85, 1.15):
        tube("redine", [(-1.5, -1.3, z + 0.1, 0.05), (-0.7, -1.15, z - 0.15, 0.05), (0.0, -0.4, z + 0.5, 0.05)], flat("8c3a3a"))
    ball("bava", (0.4, -1.3, 0.03), (1.5, 0.2, 0.03), flat("f0ffe8", coat=0.8))
    return view((-0.05, 0, 2.95), 53)


def card_78():
    """Bronccognac del Monte dei Pegni: il diamante di famiglia è un tappo di bottiglia. Lo dice la lente."""
    pegni("notte", seed=13, grata=False)
    yield
    # il perito, tutto occhio
    lente = empty((-0.65, -1.7, 3.55), (0, -14, 0))
    with posed((0.0, 0.2, 0.2), (0, 0, 0), 1.18):
        nobile("caprone", "pesca", "2f9a78", right=(1.35, -1.0, 2.0, "presa"), left=(-1.3, -1.2, 2.0, "presa"), mouth="boh", open_=0.9, eyes=2, look=(0.2, -1, -0.2), brows="giu", legs=None)
    tube("lente", [(math.cos(i * math.tau / 28) * 1.05, 0, math.sin(i * math.tau / 28) * 1.05, 0.15) for i in range(29)], oro(), per=2).parent = lente
    lathe("vetro", [(0, 0), (1.0, 0), (1.0, 0.05), (0, 0.05)], flat("c8f4ff", coat=0.5), (0, 0.1, 0), (90, 0, 0), parent=lente)
    lathe("occhio", [(0, 0), (0.88, 0), (0.88, 0.08), (0, 0.1)], flat("fffaf0", coat=0.8), (0, 0.02, 0), (90, 0, 0), parent=lente)
    ball("iride", (0.12, -0.1, -0.1), (0.52, 0.1, 0.52), flat("3a9ad8", coat=0.8)).parent = lente
    ball("pupilla", (0.14, -0.2, -0.12), (0.27, 0.06, 0.27), flat(INK, coat=1.0)).parent = lente
    ball("riflesso", (-0.12, -0.26, 0.16), (0.14, 0.03, 0.14), flat(WHITE, glow=1)).parent = lente
    tube("manico", [(0, 0, -1.1, 0.14), (0, 0, -2.0, 0.18)], flat("5a3048"), per=2).parent = lente
    box("banco", (7, 1.5, 0.3), flat("a8643c", coat=0.4), (0, -1.7, 1.25), bevel=0.05)
    box("fronte", (7, 1.2, 1.2), flat("6a3a8a"), (0, -1.6, 0.55), bevel=0.04)
    block("cuscino", (1.25, -1.9, 1.6), (0.85, 0.6, 0.24), flat("c8304c", coat=0.2), n=3)
    gem = flat("7ae8f8", coat=1.0)
    lathe("tappo", [(0, 0.0), (0.24, 0.0), (0.28, 0.4), (0.18, 0.5), (0.5, 0.8), (0.62, 1.05), (0.4, 1.4), (0, 1.45)], gem, (1.25, -1.9, 1.75), (0, 6, 0), seg=8)
    cartellino((2.0, -2.35, 1.0), (0, -8, 0), 0.6)
    drops(((1.55, -1.6, 4.9),), 1.5)
    return view((0, 0, 3.05), 62)


def card_79():
    """Sgrambazilla il Decaduto: la caduta della casata. Con la gonna che fa da paracadute."""
    cielo("7ac8ff")
    box("cielo", (70, 0.1, 30), flat("7ac8ff", glow=1), (0, 23.5, -22), bevel=0.01)
    for x, z, s in ((-4.5, 3.5, 1.8), (5, 7, 1.7), (-4.5, 11.5, 1.4), (3.5, -2.5, 1.7)):
        cloud((x, 20, z), s)
    castello((-3.7, 12, -4.6), 1.5, "f0c8e0", "8a4ad8")
    yield
    red, cream = flat("ff5a8a", coat=0.3), flat("fff0e0", coat=0.3)
    with posed((0, 0, 1.1), (0, -10, 0), 1.0):
        for i in range(16):
            a, b = i * math.tau / 16, (i + 1) * math.tau / 16
            bm = bmesh.new()
            prev = None
            for r, z in ((0.55, 2.0), (1.4, 1.75), (2.2, 1.15), (2.6, 0.35), (2.55, 0.05)):
                pair = [bm.verts.new((math.cos(q) * r, math.sin(q) * r * 0.8, z)) for q in (a, b)]
                if prev:
                    bm.faces.new((prev[0], prev[1], pair[1], pair[0]))
                prev = pair
            o = k.link("spicchio", k.mesh_of(bm), (red, cream)[i % 2])
            o.modifiers.new("s", "SOLIDIFY").thickness = 0.08
        for s in (-1, 1):
            tube("mutandone", [(s * 0.35, -0.3, 1.0, 0.4), (s * 0.55, -0.6, -0.1, 0.42), (s * 0.6, -0.7, -0.5, 0.25)], flat("fffaf0"))
            ball("gala", (s * 0.6, -0.7, -0.6), (0.42, 0.4, 0.16), flat("ffc0d8"))
            tube("gamba", [(s * 0.6, -0.7, -0.7, 0.18), (s * 0.62, -0.75, -1.2, 0.16)], flat("ffcfc8"))
            ball("scarpa", (s * 0.62, -0.95, -1.35), (0.24, 0.42, 0.2), flat("8a4ad8", coat=0.6))
        with posed((0, 0, 0.55), (0, 0, 0), 0.92):
            nobile("rana", "menta", "ff5a8a", legs=None, L=1.0, th=0.7, tw=0.7, right=(1.75, -0.8, 3.9, "aperta"), left=(-1.75, -0.8, 3.7, "aperta"), mouth="urlo", open_=0.98, pupil=0.32, look=(0, -1, -0.6), flare=False)
            piume((0.05, -0.1, 3.85), 3, 0.85, ("ffd23a", "8a4ad8", "ffd23a"))
    wind(((-2.4, -2.4, 0), (2.3, 2.3, 0)), "ffffff", -1)
    for x, z in ((-2.35, 1.0), (2.35, 0.4), (-1.5, -1.2)):
        tube("scia", [(x, -1, z, 0.05), (x, -1, z + 1.0, 0.05)], flat(WHITE, glow=1), per=2, seg=6)
    return view((0, 0, 3.1), 53)


def card_80():
    """Cicldo il Pignorato: il salotto è rimasto uguale. Disegnato sul cartone."""
    salone("menta", segni=((-2.5, 6.6, 1.4, 1.8), (0.4, 7.2, 1.4, 1.5)))
    yield
    cart, ink_, edge = flat(CARTONE), flat("7a4a34"), flat("b8804a")
    with posed((0.2, 0.3, 0), (0, 0, -8), 1.1):
        # la poltrona sagomata
        block("schienale", (0, 0.75, 2.2), (1.55, 0.1, 1.7), cart, n=3.4)
        box("piede", (2.6, 0.1, 1.0), cart, (0, 0.72, 0.5), bevel=0.02)
        for s in (-1, 1):
            block("bracciolo", (s * 1.45, -0.35, 1.05), (0.42, 0.08, 0.95), cart, n=3)
            tube("ricciolo", [(s * 1.45 + math.cos(i * 0.7) * (0.25 - i * 0.02), -0.47, 1.6 + math.sin(i * 0.7) * (0.25 - i * 0.02), 0.035) for i in range(11)], ink_, seg=6)
        tube("bordo", [(math.cos(a) * 1.3, 0.62, 2.3 + math.sin(a) * 1.35, 0.04) for a in [i * math.pi / 14 for i in range(15)]], ink_, seg=6)
        for x, z in ((-0.95, 2.9), (0.95, 2.9), (0, 3.35)):
            ball("bottone", (x, 0.6, z), (0.1, 0.05, 0.1), ink_)
        box("sedile", (2.4, 1.2, 0.8), cart, (0, 0, 0.5), bevel=0.03)
        with posed((0, -0.1, 0.35), (0, 0, 0), 0.92):
            c = nobile("conte", "pesca", "b8304c", right=(1.55, -1.0, 2.2, "presa"), left=(-1.55, -0.9, 1.7, "aperta"), legs="seduto", L=0.85, mouth="riso", open_=0.38, brows="su", wig="riccioli", monocolo=-1, look=(0.4, -1, 0))
            corona(c.top(0, 0.2), (0, 7, 0), 0.78, CARTONE)
    # tazza, lampada e gatto: tutto cartone
    lathe("tazza", [(0, 0), (0.24, 0), (0.36, 0.5), (0.3, 0.5), (0.2, 0.08), (0, 0.08)], cart, (1.85, -1.0, 2.35))
    with posed((-2.05, -0.9, 0), (0, 0, 14), 1.0):
        block("gatto", (0, 0, 0.75), (0.55, 0.07, 0.75), cart, n=2.6, taper=0.3)
        ball("testa", (0, 0, 1.65), (0.5, 0.07, 0.42), cart)
        for s in (-1, 1):
            tube("orecchio", [(s * 0.3, 0, 1.9, 0.14), (s * 0.4, 0, 2.25, 0.02)], cart, per=2, squash=1)
            ball("occhio", (s * 0.18, -0.09, 1.7), (0.07, 0.03, 0.1), ink_)
            tube("baffo", [(s * 0.15, -0.1, 1.52, 0.02), (s * 0.62, -0.1, 1.55, 0.02)], ink_, per=2, seg=6)
        tube("bocca", [(-0.1, -0.09, 1.5, 0.02), (0, -0.1, 1.44, 0.025), (0.1, -0.09, 1.5, 0.02)], ink_, seg=6)
        box("puntello", (0.1, 0.7, 0.5), edge, (0, 0.35, 0.25), bevel=0.01)
    with posed((2.35, 0.9, 0), (0, 0, -8), 1.0):
        box("stelo", (0.14, 0.08, 3.6), cart, (0, 0, 1.8), bevel=0.02)
        block("paralume", (0, -0.05, 3.9), (0.85, 0.06, 0.55), flat("ffd23a"), n=5, taper=0.45)
        box("base", (0.9, 0.5, 0.12), cart, (0, 0, 0.06), bevel=0.02)
    return view((0.05, 0, 2.95), 58)


def card_81():
    """Blaffo del Castello Ipotecato: vende il castello un mattone alla volta. Attenzione a quello sotto."""
    maniero("ffd0a0", "a8b858", "e0b8c8", "c84a5a", x=0.4, y=12, size=1.75, buchi=True)
    yield
    box("banco", (5.0, 1.3, 1.3), flat("4a8ad8"), (0, -1.3, 0.65), bevel=0.04)
    for i in range(6):
        box("riga", (0.42, 0.06, 1.25), flat(WHITE), (-2.05 + i * 0.84, -1.96, 0.65), bevel=0.01)
    box("piano", (5.4, 1.5, 0.2), flat("c8743c", coat=0.4), (0, -1.3, 1.4), bevel=0.04)
    with posed((-0.55, 0.3, 0.1), (0, 0, 8), 1.05):
        c = nobile("topo", "ardesia", "ffb43a", right=(1.6, -1.5, 3.3, "presa"), left=(-1.4, -1.1, 3.2, "aperta"), legs=None, mouth="urlo", open_=0.8, look=(0.3, -1, 0), baffi=None, brows="su")
        cilindro(c.top(0, -0.02), (0, -10, 0), 0.72, "b8305a", GOLD)
    brick = flat("e0905a", coat=0.1)
    box("mattone", (1.15, 0.55, 0.55), brick, (1.2, -1.5, 3.75), (0, -12, 10), bevel=0.05)
    cartellino((1.75, -1.85, 3.2), (0, 6, 0), 0.55, testo="1")
    for i, (x, z) in enumerate(((-1.75, 1.75), (-0.6, 1.75), (-1.15, 2.25), (0.75, 1.75), (1.9, 1.75))):
        box("mattone", (1.05, 0.6, 0.46), flat(("e0905a", "d87a50")[i % 2]), (x, -1.5, z), (0, 0, 5 * (i % 3) - 4), bevel=0.05)
    return view((0.1, 0, 3.05), 58)


def card_82():
    """Bucconocchio dell'Asta Giudiziaria: tre, due, uno. Trattenete il pavimento."""
    asta("granata", podio=False)
    yield
    with posed((0.45, 0, 0), (0, -10, 0), 1.05):
        nobile("gufo", "ruggine", "3a4ac8", right=(1.15, -0.8, 3.9, "presa"), left=(0.35, -1.2, 4.35, "presa"), legs="largo", mouth="urlo", open_=0.7, brows="giu", look=(-0.4, -1, -0.2), wig="riccioli", hand=1.1)
    t = empty((-0.75, -0.9, 6.0), (0, -62, 0), 1.0)
    tube("manico", [(0, 0, -3.2, 0.17), (0, 0, 0, 0.17)], flat("b8643c", coat=0.5), per=2).parent = t
    lathe("testa", [(0, -1.45), (0.95, -1.45), (0.95, -1.0), (0.75, -0.9), (0.75, 0.9), (0.95, 1.0), (0.95, 1.45), (0, 1.45)], flat("c8743c", coat=0.6), rot=(0, 90, 0), parent=t)
    for s in (-1, 1):
        lathe("anello", [(0.72, -0.12), (0.82, -0.12), (0.82, 0.12), (0.72, 0.12)], oro(), (s * 0.6, 0, 0), (0, 90, 0), parent=t)
    # il lotto: un ovetto terrorizzato
    piedistallo((-1.75, -1.4, 0), 0.9, 1.1, n="1")
    lathe("portauovo", [(0, 0), (0.35, 0), (0.12, 0.15), (0.12, 0.3), (0.42, 0.6), (0, 0.5)], oro(), (-1.75, -1.4, 0.9))
    ball("uovo", (-1.75, -1.4, 1.75), (0.42, 0.42, 0.55), flat("ffe8d0", coat=0.5))
    occhi((-1.75, -1.78, 1.9), 0.15, 0.17, (0.2, -1, 0.9))
    ball("bocca", (-1.75, -1.82, 1.58), (0.08, 0.05, 0.11), flat("5a2440"))
    wind(((0.7, 1.9, 6.6), (0.9, 2.2, 6.1)), "fff0a0", -1.2)
    return view((-0.1, 0, 3.55), 55)


def card_83():
    """Rimbatto Senza Feudo: un metro quadro, recintato. Vietato calpestare: nemmeno lui."""
    cielo("ff8a7a")
    box("sterrato", (70, 60, 0.2), flat("b8604c"), (0, 16, -0.1), bevel=0.01)
    for x, s in ((-6, 3), (3, 4.5), (9, 3.2)):
        lathe("roccia", [(0, s), (s * 0.7, s), (s * 0.95, 0), (0, 0)], flat("a04a50"), (x, 19, 0), seg=9)
    ball("sole", (-3.4, 23, 10.5), 1.7, flat("ffe06a", glow=1))
    yield
    box("zolla", (2.9, 2.2, 0.5), flat("7a3a34"), (0.1, -0.3, 0.2), bevel=0.06)
    box("prato", (3.0, 2.3, 0.22), flat("5fc860"), (0.1, -0.3, 0.52), bevel=0.06)
    for x in (-1.2, -0.4, 0.5, 1.35):
        for a in (-0.12, 0, 0.12):
            tube("erba", [(x, -1.3, 0.6, 0.06), (x + a, -1.35, 0.95, 0.01)], flat("8fe070"), per=2, seg=6)
    with posed((0.1, -0.2, 0.62), (0, 6, 0), 1.0):
        c = nobile("maiale", "cipria", "8a4ad8", right=(1.75, -0.7, 3.1, "aperta"), left=(-1.7, -0.7, 3.0, "aperta"), legs=((-0.1, -0.2, 0.14), (0.85, -0.55, 0.9)), mouth="muso", open_=0.75, brows="triste", look=(-0.2, -1, -0.7))
        corona(c.top(-0.05, 0.05), (0, 8, 0), 0.85, cerotto=True)
    white = flat("fffaf0", coat=0.3)
    for i in range(6):
        x = -1.5 + i * 0.64
        box("stecca", (0.3, 0.12, 1.15), white, (x, -1.55, 0.75), bevel=0.04)
        lathe("punta", [(0, 0.24), (0.2, 0), (0, 0)], white, (x, -1.55, 1.32), seg=4)
    for z in (0.55, 1.0):
        box("asse", (3.6, 0.1, 0.16), white, (0.1, -1.48, z), bevel=0.02)
    tube("palo", [(-1.95, -1.7, 0, 0.09), (-1.95, -1.7, 2.6, 0.09)], flat(WOOD), per=2)
    lathe("divieto", [(0, -0.06), (0.62, -0.06), (0.62, 0.06), (0, 0.06)], flat(WHITE), (-1.95, -1.85, 2.75), (90, 0, 0))
    lathe("anello", [(0.5, -0.09), (0.66, -0.09), (0.66, 0.09), (0.5, 0.09)], flat(RED), (-1.95, -1.85, 2.75), (90, 0, 0))
    ball("scarpa", (-1.92, -1.95, 2.65), (0.3, 0.05, 0.14), flat(INK))
    ball("scarpa", (-1.75, -1.95, 2.82), (0.13, 0.05, 0.2), flat(INK))
    box("sbarra", (1.1, 0.06, 0.13), flat(RED), (-1.95, -2.02, 2.75), (0, 45, 0), bevel=0.01)
    return view((-0.05, 0, 2.85), 58)


def card_84():
    """Grurudorso del Salone Vuoto: gran ballo di corte. Gli invitati sono sagome, ma puntuali."""
    salone("porpora", segni=(), lampada=True, finestra=(0, "3a3a90"))
    for i, (x, z, c) in enumerate(((-3.0, 8.6, "ffd23a"), (-1.6, 8.0, "ff7ab0"), (1.7, 8.0, "5ad8d0"), (3.0, 8.6, "ffd23a"))):
        lathe("bandierina", [(0, -0.7), (0.45, 0), (0, 0)], flat(c), (x, 5.0, z), seg=3)
    yield
    # gli invitati di cartone
    cart, ink_ = flat(CARTONE), flat("7a4a34")
    for x, y, s, dress, mood in ((-1.95, 0.5, 1.45, True, 1), (2.0, 0.5, 1.45, False, 1)):
        with posed((x, y, 0), (0, 4 if x < 0 else -4, 8 if x < 0 else -8), s):
            if dress:
                block("gonna", (0, 0, 0.95), (1.05, 0.06, 0.95), cart, n=3, taper=0.55)
            else:
                for q in (-0.28, 0.28):
                    box("gamba", (0.34, 0.1, 1.3), cart, (q, 0, 0.65), bevel=0.04)
            block("busto", (0, 0, 2.2), (0.55, 0.06, 0.65), cart, n=3)
            ball("testa", (0, 0, 3.35), (0.62, 0.07, 0.66), cart)
            for q in (-0.7, 0.7):
                for z in (3.6, 3.2, 2.85):
                    ball("boccolo", (q, 0.02, z), (0.22, 0.05, 0.2), cart)
                ball("occhio", (q * 0.32, -0.1, 3.45), (0.09, 0.03, 0.12), ink_)
            tube("bocca", [(-0.22, -0.1, 3.12, 0.03), (0, -0.11, 3.0, 0.035), (0.22, -0.1, 3.12, 0.03)], ink_, seg=6)
            tube("pizzo", [(-0.35, -0.09, 2.6, 0.03), (0, -0.1, 2.35, 0.03), (0.35, -0.09, 2.6, 0.03)], ink_, seg=6)
            box("puntello", (0.12, 0.9, 0.7), cart, (0, 0.45, 0.35), bevel=0.01)
    with posed((0, -1.1, 0), (0, -4, 0), 0.82):
        c = dama("maiale", "cipria", "3ab8a8", right=(1.4, -0.9, 2.2, "aperta"), left=(-1.4, -0.9, 1.8, "aperta"), mouth="riso", open_="dorme", wig="torre", wigc="ffd8ec")
        piume(tuple(cresta(c, -0.2)), 3, 0.65, ("ffd23a", "ff7ab0", "ffd23a"))
    return view((0, 0, 3.4), 55)


def card_85():
    """Tazzilauro il Decaduto: maggiordomo di sé stesso. Si annuncia, entra e si fa aspettare."""
    salone("reale", segni=((-2.5, 6.2, 1.4, 1.9), (2.5, 6.2, 1.4, 1.9)), tende=None)
    yield
    with posed((0.05, 0.1, 0), (0, 0, 0), 1.15):
        # metà conte e metà maggiordomo, cucito in mezzo
        c = nobile("conte", "avorio", "3a3560", trim="565090", vest=WHITE, pants="4a4668", socks="4a4668", jabot=False, right=(1.65, -0.9, 3.0, "presa"), left=(-1.5, -1.0, 2.3, "aperta"), mouth="muso", open_=0.42, brows="su", monocolo=-1, look=(0.5, -1, 0.1))
        red = flat("d8304c", coat=0.3)
        block("mezza marsina", (-0.46, -0.06, 1.62), (0.5, 0.64, 0.95), red, n=3, taper=0.2)
        for z in (1.0, 1.35, 1.7, 2.05):
            ball("alamaro", (-0.12, -0.74, z), (0.16, 0.06, 0.06), oro())
        for i, z in enumerate((0.55, 0.12, -0.3)):
            ball("rotolo", c.c + V((-1.12, 0.1, z)), (0.25, 0.5, 0.23), flat("fff4e4", coat=0.25))
        ball("calotta", c.c + V((-0.48, 0.2, 0.62)), (0.62, 0.8, 0.68), flat("fff4e4", coat=0.25))
        for i in range(3):
            ball("ricciolo", c.c + V((-0.22 - i * 0.32, -0.38, 1.08 - i * 0.16)), (0.25, 0.32, 0.25), flat("fff4e4", coat=0.25))
        tube("riga", [(*(c.c + V((0.12, -0.75, 0.75))), 0.1), (*(c.c + V((0.5, -0.45, 1.0))), 0.12), (*(c.c + V((0.85, 0.0, 0.7))), 0.1)], flat(INK, coat=0.6))
        tube("papillon", [(0, -0.72, 2.18, 0.07), (0.34, -0.76, 2.2, 0.2)], flat(INK), per=3, squash=0.5)
        ball("guanto", (1.65, -0.95, 3.0), (0.3, 0.26, 0.28), flat(WHITE))
        campana((1.7, -1.1, 3.25), 0.72)
    # il campanello
    lathe("campanello", [(0.42, 0), (0.36, 0.1), (0.24, 0.45), (0, 0.55)], oro(), (-1.8, -1.45, 2.35), (0, -20, 0))
    tube("manico", [(-1.98, -1.45, 2.85, 0.07), (-2.15, -1.45, 3.35, 0.09)], flat(WOOD), per=2)
    ball("batacchio", (-1.8, -1.45, 2.3), 0.1, oro())
    waves((-1.65, -1.6, 2.3), 235, 2, 0.45, 0.32, 0.6, "fff0a0", 0.07)
    return view((0, 0, 3.0), 60)


def card_86():
    """Truzzizilla dei Debiti Antichi: il forziere degli avi, finalmente aperto. Contiene falene. E un conto."""
    archivio("petrolio", seed=9, ragni=True)
    yield
    with posed((0.1, 0.35, 0), (0, -4, 0), 1.08):
        nobile("topo", "cipria", "8a4ad8", right=(1.75, -0.9, 3.0, "aperta"), left=(-1.75, -0.9, 2.9, "aperta"), mouth="urlo", open_=0.98, pupil=0.26, look=(0.1, -1, -0.4), brows="triste", legs=None)
    wood = flat("b8643c", coat=0.3)
    box("forziere", (3.9, 1.6, 1.5), wood, (0, -1.4, 0.75), bevel=0.07)
    for x in (-1.6, 0, 1.6):
        box("fascia", (0.3, 1.7, 1.55), oro(), (x, -1.4, 0.76), bevel=0.05)
    box("buio", (3.6, 1.35, 0.1), flat("3a1c38"), (0, -1.4, 1.5), bevel=0.01)
    lathe("coperchio", [(0, -1.95), (0.85, -1.95), (0.85, 1.95), (0, 1.95)], wood, (0, -0.55, 1.95), (0, 90, 0), seg=28).scale = (0.75, 0.4, 1)
    ball("lucchetto", (0, -2.35, 1.05), (0.32, 0.12, 0.36), flat(STEEL, coat=0.8))
    for x, z, r, s, c in ((-1.55, 2.5, -18, 0.95, "ffd8a0"), (-0.55, 2.15, 10, 0.75, "ffb8c8"), (1.6, 2.75, 16, 1.0, "b8e0ff"), (-2.05, 4.4, 26, 0.8, "ffd8a0"), (2.15, 4.9, -20, 0.85, "ffb8c8"), (0.55, 2.35, -8, 0.6, "d8f0b0")):
        falena((x, -2.0, z), s * 1.15, r, c)
    bolletta((0.9, -2.2, 1.85), (-8, 12, 0), 0.62)
    return view((0, 0, 3.05), 60)


def card_87():
    """Speruzilla dell'Asta Giudiziaria: il candelabro non è in vendita. Il braccio dell'usciere sì."""
    asta("menta", podio=False)
    yield
    with posed((-0.55, 0, 0), (0, -17, 8), 1.05):
        dama("gatto", "ardesia", "ffb43a", motif="righe", right=(1.35, -1.0, 2.3, "presa"), left=(0.75, -1.2, 1.75, "presa"), mouth="denti", open_=0.6, brows="giu", look=(0.8, -1, 0), wig="riccioli")
    with posed((1.35, -1.45, 2.2), (0, 84, 0), 1.25):
        candelabro((0, 0, -1.0), 1.0, lit=False)
    # la mano dell'usciere che tira da fuori
    tube("manica", [(5.0, -1.5, 2.6, 0.62), (3.3, -1.5, 2.3, 0.55), (2.75, -1.5, 2.2, 0.5)], flat("3a4a9a", coat=0.2))
    tube("polsino", [(2.8, -1.5, 2.2, 0.52), (2.55, -1.5, 2.17, 0.5)], flat(WHITE), per=2)
    ball("mano", (2.25, -1.6, 2.15), (0.42, 0.4, 0.42), flat("f0b890"))
    for i in range(4):
        ball("dito", (2.05 + 0.02 * i, -1.98, 2.42 - i * 0.19), (0.24, 0.15, 0.11), flat("f0b890"))
    strokes((0.6, -1.9, 2.1), (75, 105, 255, 285), 0.75, 1.2, "ffffff")
    for x in (-1.5, -0.9):
        tube("graffio", [(x, -1.6, 0.03, 0.04), (x + 1.3, -1.7, 0.03, 0.04)], flat("5a3a58"), per=2, seg=6)
    return view((0.1, 0, 2.75), 57)


def card_88():
    """Brongazilla dei Debiti Antichi: naviga nei debiti. La barca è l'ultimo sollecito."""
    cielo("4a3a9a", 14)
    ball("luna", (4.4, 23, 12.6), 1.6, flat("ffeca0", glow=1))
    box("mare", (70, 40, 0.2), flat("8a78d8"), (0, 14, -0.6), bevel=0.01)
    rng = random.Random(8)
    for i in range(70):
        y = rng.uniform(-3.0, 12)
        bolletta((rng.uniform(-3.4 - y * 0.25, 3.4 + y * 0.25), y, -0.4 + 0.25 * math.sin(i * 1.7)), (-78 + rng.uniform(-16, 16), rng.uniform(-16, 16), rng.uniform(-50, 50)), 1.05, ("fffaf0", "ffe6b0", "ffd8dc", "d8e8ff")[i % 4], ink=(RED, "4a6ad8", "e8743c")[i % 3])
    yield
    with posed((0, -0.3, -0.1), (0, -9, 0), 1.08):
        for pts, c in (([(-2.7, -0.3, 1.75), (2.7, -0.3, 1.75), (1.6, -0.9, -0.5), (-1.6, -0.9, -0.5)], WHITE), ([(-2.7, 0.6, 1.75), (2.7, 0.6, 1.75), (1.6, 0.9, -0.5), (-1.6, 0.9, -0.5)], "c8c0e8")):
            bm = bmesh.new()
            bm.faces.new([bm.verts.new(p) for p in pts])
            o = k.link("piega", k.mesh_of(bm), flat(c))
            o.data.shade_flat()
            o.modifiers.new("s", "SOLIDIFY").thickness = 0.06
        box("testata", (2.6, 0.08, 0.34), flat(RED), (-0.4, -0.62, 1.2), (-14, 0, 0), bevel=0.02)
        for i, w in enumerate((2.3, 1.7, 2.0)):
            box("riga", (w, 0.08, 0.13), flat("8a86a8"), (-0.55 + (w - 2.3) / 2, -0.75, 0.75 - i * 0.3), (-14, 0, 0), bevel=0.01)
        with posed((-0.15, 0.1, 0.65), (0, 4, 12), 0.95):
            c = nobile("cane", "avorio", "2f9ad8", right=(1.65, -0.9, 3.0, "presa"), left=(-1.45, -1.2, 3.1, "aperta"), legs=None, mouth="riso", open_=0.6, look=(-0.7, -1, 0.2), wig="coda")
        tube("remo", [(1.55, -1.1, 5.2, 0.09), (2.6, -1.3, 0.3, 0.09)], flat(WOOD), per=2)
        ball("pala", (2.75, -1.35, -0.2), (0.32, 0.1, 0.6), flat(WOOD), (0, -12, 0))
        # feluca di carta
        bm = bmesh.new()
        bm.faces.new([bm.verts.new(p) for p in ((-1.4, 0, 0), (1.4, 0, 0), (0.0, 0, 1.35))])
        o = k.link("feluca", k.mesh_of(bm), flat("ffe6b0"))
        o.data.shade_flat()
        o.modifiers.new("s", "SOLIDIFY").thickness = 0.12
        o.location, o.rotation_euler = (-0.0, -0.5, 4.5), (0.1, 0.1, 0)
        ball("coccarda", (0, -0.68, 4.9), (0.24, 0.08, 0.24), flat("e8385a"))
    return view((0, 0, 2.95), 55)


def card_89():
    """Spenegnac dell'Asta Giudiziaria: tutto all'incanto, tranne l'orso. L'orso no."""
    asta("ocra", podio=False)
    yield
    with posed((0, 0, 0), (0, 0, 0), 1.18):
        nobile("maiale", "cipria", "4a7ad8", right=(0.55, -1.55, 1.85, "presa"), left=(-0.55, -1.55, 1.45, "presa"), legs="seduto", L=0.5, mouth="muso", open_=0.8, brows="triste", look=(0, -1, 0.5), wig="misera", jabot=False, pupil=0.55)
    bear, light = flat("d08a4a", coat=0.1), flat("ffe0b0")
    with posed((0, -1.55, 0.75), (0, 8, 0), 1.05):
        ball("orso", (0, 0, 0.55), (0.6, 0.5, 0.65), bear)
        ball("pancia", (0, -0.36, 0.5), (0.38, 0.2, 0.42), light)
        ball("testa", (0, -0.1, 1.5), (0.55, 0.48, 0.5), bear)
        ball("muso", (0, -0.52, 1.38), (0.24, 0.16, 0.18), light)
        ball("naso", (0, -0.7, 1.46), (0.09, 0.06, 0.07), flat(INK))
        for s in (-1, 1):
            ball("orecchio", (s * 0.42, -0.05, 1.92), (0.2, 0.12, 0.2), bear)
            tube("zampa", [(s * 0.35, -0.1, 0.2, 0.22), (s * 0.55, -0.55, 0.1, 0.24)], bear)
        ball("occhio", (-0.2, -0.56, 1.62), 0.08, flat(INK, coat=0.9))
        for a in (45, -45):
            box("croce", (0.26, 0.05, 0.06), flat(INK), (0.2, -0.57, 1.62), (0, a, 0), bevel=0.005)
        box("toppa", (0.24, 0.05, 0.24), flat("4fae8c"), (0.3, -0.54, 0.75), (0, 14, 0), bevel=0.01)
        cartellino((0.62, -0.62, 0.95), (0, -14, 0), 0.5, testo="9")
    for x, z in ((-0.62, 3.05), (0.7, 2.85), (-0.85, 2.3), (0.95, 2.1)):
        drops(((x, -1.75, z),), 1.7)
    ball("pozza", (0.1, -2.1, 0.02), (2.4, 0.9, 0.04), flat("8fdcff", coat=0.9))
    return view((0, 0, 2.6), 63)


def card_90():
    """Frototto Senza Feudo: si è fatto la casa in spalla. L'ha copiata a una lumaca, che non è contenta."""
    parco("b8f0c8", "68b878", siepi=False, hills="3f9a80")
    yield
    with posed((0.35, 0.3, 0), (0, -14, 12), 0.98):
        with posed((0.75, 0.95, 1.75), (0, 20, 0), 0.78):
            castello((0, 0, 0), 1.05, "f0c0d8", "e8486a")
        nobile("caprone", "cielo", "c8743c", vest="ffe8b0", right=(0.95, -0.9, 2.3, "presa"), left=(-1.55, -1.2, 2.6, "presa"), legs="marcia", mouth="riso", open_=0.55, brows="giu", look=(-0.5, -1, -0.2))
        for s in (-1, 1):
            tube("cinghia", [(s * 0.6, 0.1, 2.75, 0.1), (s * 0.62, -0.62, 2.3, 0.1), (s * 0.75, -0.4, 1.4, 0.1)], flat("7a3f28"))
        bastone((-1.6, -1.35, 3.0), (0, 6, 0), 1.2)
    lumaca((-1.3, -1.9, 0), 0.6, shell="ffb43a")
    strokes((-2.05, -1.9, 1.3), (60, 90, 120), 0.15, 0.45, "e8385a")
    return view((0.15, 0, 3.15), 55)


def card_91():
    """Truccorello del Monte dei Pegni: porta a impegnare il pianoforte. La banca è in cima alla salita."""
    cielo("ffc06a")
    cloud((-5, 22, 12), 1.5, "fff0d8")
    with posed((0, 9, -1.5), (0, -14, 0)):
        for i, c in enumerate(("c8506a", "e8a04a", "4a90b8", "8a5ab8", "4fa878")):
            box("casa", (2.6, 1.0, 5 + (i * 37 % 3)), flat(c), (-6 + i * 3, 3, 2.5), bevel=0.03)
            lathe("tetto", [(0, 1.5), (2.0, 0), (0, 0)], flat("8a3a4a"), (-6 + i * 3, 3, 5 + (i * 37 % 3) / 2), (0, 0, 45), seg=4)
            for z in (1.8, 3.6):
                box("finestra", (0.7, 0.1, 0.9), flat("ffe8a0", glow=1), (-6 + i * 3, 2.4, z), bevel=0.02)
        box("salita", (60, 26, 3), flat("d8b0a0"), (0, -8, -1.5), bevel=0.01)
        for i in range(-6, 7):
            box("fuga", (0.07, 26, 0.03), flat("b08a88"), (i * 1.5, -8, 0.0), bevel=0.005)
    yield
    with posed((0, 0, 0.55), (0, -14, 0), 1.0):
        black = flat("3a2a58", coat=0.9)
        block("piano", (0.35, 0.15, 4.35), (2.35, 1.0, 0.45), black, n=6)
        box("tastiera", (3.6, 0.6, 0.16), flat(WHITE), (0.35, -1.05, 4.25), bevel=0.03)
        for i in range(13):
            if i % 7 not in (2, 6):
                box("diesis", (0.13, 0.35, 0.14), flat(INK), (-1.25 + i * 0.27, -0.95, 4.35), bevel=0.02)
        block("coperchio", (0.6, 0.65, 5.55), (2.0, 0.1, 0.95), black, (-20, 0, 0), n=3)
        for x in (-1.6, 2.2):
            tube("gamba", [(x, -0.4, 4.0, 0.17), (x, -0.45, 3.3, 0.1)], black, per=2)
        c = nobile("rana", "salvia", "e8486a", right=(1.75, -0.8, 3.75, "aperta"), left=(-1.65, -0.8, 3.75, "aperta"), legs="marcia", mouth="denti", open_=0.55, look=(-0.4, -1, 0.3), hs=0.92)
        cartellino((2.35, -1.2, 3.5), (0, 14, 0), 0.75)
    drops(((-1.9, -1.4, 2.9), (1.7, -1.4, 2.5), (-1.6, -1.4, 1.9)), 1.6)
    notes(((-1.9, -1.2, 6.2, -14), (1.9, -1.2, 6.9, 12)), "fffaf0")
    return view((0, 0, 3.6), 53)


def card_92():
    """Bubilauro Terzo in Linea: il tandem è da tre. Pedala solo il terzo."""
    parco("ffd86a", "8ad05a", siepi=False, hills="5ab05a", nuvole=((3.6, 12, 1.4),))
    box("viale", (70, 4.5, 0.06), flat("f0d0a0"), (0, -0.4, 0.02), bevel=0.01)
    yield
    red = flat("e8385a", coat=0.6)
    with posed((0, 0, 0), (0, -5, 0), 1.0):
        for x in (-2.35, 2.35):
            tube("ruota", [(x + math.cos(a * math.tau / 24) * 0.78, 0, 0.8 + math.sin(a * math.tau / 24) * 0.78, 0.1) for a in range(25)], flat(INK), per=2, seg=10)
            for a in range(4):
                q = a * math.pi / 4
                tube("raggio", [(x + math.cos(q) * 0.72, 0, 0.8 + math.sin(q) * 0.72, 0.025), (x - math.cos(q) * 0.72, 0, 0.8 - math.sin(q) * 0.72, 0.025)], flat(STEEL), per=2, seg=6)
        tube("telaio", [(-2.35, 0, 0.8, 0.1), (-1.9, 0, 1.8, 0.1), (1.7, 0, 1.6, 0.1), (2.35, 0, 0.8, 0.1)], red)
        tube("telaio", [(-1.9, 0, 1.7, 0.09), (-0.8, 0, 0.7, 0.09), (1.4, 0, 0.7, 0.09), (2.35, 0, 0.8, 0.09)], red)
        for x in (-1.95, -0.75, 1.55):
            tube("sella", [(x, 0, 1.6, 0.08), (x, 0, 2.05, 0.08)], flat(STEEL), per=2)
            ball("sella", (x, 0, 2.1), (0.36, 0.26, 0.12), flat("7a3f28"))
        # i primi due: un cactus e un piccione
        piccione((-1.95, 0, 2.1), 1.15, 20, hat="corona", look=(-0.6, -1, 0.1))
        with posed((-0.75, 0, 2.15), (0, 0, 0), 0.95):
            green = flat("4fb86a", coat=0.2)
            tube("cactus", [(0, 0, 0.1, 0.36), (0, 0, 0.9, 0.42), (0, 0, 1.4, 0.32)], green)
            tube("cactus", [(0.3, 0, 0.6, 0.13), (0.68, 0, 0.7, 0.14), (0.7, 0, 1.15, 0.13)], green)
            for s in (-1, 1):
                ball("occhiale", (s * 0.17, -0.38, 1.05), (0.17, 0.08, 0.14), flat(INK, coat=0.9))
            corona((0, 0, 1.6), (0, -6, 0), 0.5)
        with posed((1.6, -0.05, 1.6), (0, -8, 14), 0.8):
            nobile("cane", "pesca", "4a5ad8", right=(0.95, -1.1, 2.2, "presa"), left=(-1.35, -1.0, 2.0, "presa"), legs=((-0.7, -0.9, -0.3), (0.45, -0.6, -0.9)), L=0.55, mouth="urlo", open_=0.8, brows="triste", look=(-0.6, -1, 0.1), trim=WHITE)
    drops(((2.5, -1.0, 5.2), (2.2, -1.0, 6.0), (0.6, -1.2, 5.5)), 1.5)
    wind(((2.9, 3.6, 2.6), (2.8, 3.5, 3.4)), "ffffff", -0.8)
    return view((0.05, 0, 2.95), 52)


def card_93():
    """Tazzibrax del Castello Ipotecato: il fossato è ancora balneabile. Lo garantisce il coccodrillo."""
    cielo("ffb0a0")
    castello((1.6, 14, 1.0), 2.0, "c8a8e8", "4a4ac0")
    ball("riva", (0, 14, -0.6), (12, 4, 1.6), flat("7ab860"))
    box("fossato", (70, 40, 0.2), flat("2fb0c8", coat=0.4), (0, 2, -0.1), bevel=0.01)
    yield
    pink = flat("ff8ab8", coat=0.8)
    with posed((0, -0.2, 0), (0, -3, 0), 1.05):
        # il cigno gonfiabile
        tube("cigno", [(math.cos(a * math.tau / 24) * 2.1, math.sin(a * math.tau / 24) * 1.35, 0.42, 0.56) for a in range(25)], pink, per=2)
        tube("collo", [(-2.1, 0, 0.7, 0.45), (-2.65, -0.1, 1.9, 0.34), (-2.15, -0.2, 3.0, 0.33), (-1.75, -0.3, 3.15, 0.4)], pink)
        tube("becco", [(-1.55, -0.35, 3.1, 0.24), (-1.05, -0.45, 2.85, 0.06)], flat("ffb43a", coat=0.7))
        ball("occhio", (-1.8, -0.66, 3.3), 0.1, flat(INK, coat=1))
        with posed((0.45, 0.3, 0.55), (0, 20, 0), 0.95):
            c = nobile("maiale", "cipria", "ffe45a", bare=True, pants="5a4ad8", right=(1.6, -0.8, 1.9, "aperta"), left=(-1.4, -1.0, 2.3, "presa"), legs="steso", L=0.45, mouth="riso", open_=0.5, look=(-0.3, -1, 0.2), wig="riccioli")
            for s in (-1, 1):
                e = c.front(s * 0.47, c.c.z + 0.12)
                lathe("lente", [(0, 0), (0.44, 0), (0.4, 0.09), (0, 0.11)], flat("2c2442", coat=0.95), (s * 0.47, e.y - 0.42, c.c.z + 0.12), (90, 0, 0))
            box("ponte", (0.3, 0.08, 0.1), flat("2c2442"), (0, c.front(0.47, c.c.z + 0.12).y - 0.46, c.c.z + 0.2), bevel=0.02)
    # la limonata nella tazza buona
    tazzina((-0.95, -1.75, 2.75), 0.85, (0, -6, 0), te="ffe45a")
    tube("cannuccia", [(-0.9, -1.75, 3.0, 0.04), (-0.65, -1.75, 3.75, 0.04)], flat(RED), per=2, seg=6)
    m = flat("4fc86a", coat=0.7)
    ball("coccodrillo", (1.5, -2.2, 0.05), (1.0, 0.5, 0.3), m)
    for s in (-1, 1):
        ball("occhio", (1.05 + s * 0.24, -2.35, 0.42), 0.22, flat(WHITE, coat=0.8))
        ball("pupilla", (1.03 + s * 0.24, -2.53, 0.46), 0.1, flat(INK))
    lathe("cuffia", [(0.36, 0), (0.3, 0.2), (0, 0.32)], flat("ffe45a", coat=0.6), (1.75, -2.15, 0.28), (0, 12, 0))
    return view((-0.1, 0, 2.55), 54)


def card_94():
    """Bumbarello il Blasonato: ricama il suo stemma da vent'anni. È alla zampa del pollo."""
    salone("cipria", segni=(), finestra=(-2.0, "ffe8a0"), tende=None)
    yield
    # il telaio con l'arazzo
    with posed((1.0, 0.4, 0.35), (0, 0, -10), 1.12):
        w = flat("8c4a34", coat=0.4)
        for x in (-1.75, 1.75):
            tube("montante", [(x, 0, 0, 0.13), (x, 0, 5.3, 0.13)], w, per=2)
            ball("pomo", (x, 0, 5.4), 0.24, oro())
        for z in (1.0, 5.0):
            tube("traversa", [(-1.9, 0, z, 0.13), (1.9, 0, z, 0.13)], w, per=2)
        box("tela", (3.2, 0.08, 3.9), flat("fff0d8"), (0, 0, 3.0), bevel=0.01)
        t = scudo((0, -0.1, 3.05), 1.25, (0, 0, 0), "e8485a", "4a90d8")
        # il pollo a riposo, in filo d'oro
        ball("pollo", (0.0, -0.32, 0.0), (0.52, 0.1, 0.45), oro()).parent = t
        ball("testa", (-0.42, -0.36, 0.5), (0.25, 0.09, 0.24), oro()).parent = t
        for i in range(3):
            ball("cresta", (-0.55 + i * 0.13, -0.36, 0.77), (0.09, 0.07, 0.11), flat(RED)).parent = t
        tube("becco", [(-0.64, -0.36, 0.5, 0.07), (-0.85, -0.36, 0.45, 0.01)], flat("ff8a34"), per=2).parent = t
        ball("occhio", (-0.46, -0.47, 0.55), 0.05, flat(INK)).parent = t
        tube("coda", [(0.42, -0.34, 0.1, 0.15), (0.75, -0.34, 0.5, 0.05)], flat("ffe89a")).parent = t
        tube("zampa", [(-0.12, -0.36, -0.4, 0.05), (-0.12, -0.36, -0.72, 0.05), (-0.32, -0.36, -0.8, 0.04)], flat("ff8a34"), per=2).parent = t
    with posed((-1.35, -1.3, -0.1), (0, 2, 22), 0.72):
        dama("topo", "ardesia", "3a9a88", motif="pois", right=(1.45, -0.8, 3.1, "presa"), left=(-1.35, -1.0, 2.0, "presa"), mouth="boh", open_=0.55, look=(0.9, -0.9, -0.1), wig="lunga", monocolo=1)
    tube("ago", [(-0.35, -1.95, 2.45, 0.03), (0.3, -1.5, 2.6, 0.07), (0.62, -1.2, 2.68, 0.01)], flat("dfe6f4", coat=0.9), per=2)
    tube("filo", [(-0.33, -1.95, 2.45, 0.045), (-0.3, -2.4, 1.3, 0.045), (-0.7, -2.5, 0.2, 0.045), (-1.6, -2.4, 0.4, 0.045)], flat("ff8a34"))
    ball("gomitolo", (-1.75, -2.35, 0.42), 0.42, flat("ff8a34"))
    for a in (20, -40, 70):
        tube("giro", [(-1.75 + math.cos(q) * 0.43 * math.cos(math.radians(a)), -2.4 - abs(math.sin(q)) * 0.38, 0.42 + math.cos(q) * 0.43 * math.sin(math.radians(a)), 0.04) for q in [i * math.pi / 8 for i in range(9)]], flat("c85a1c"), seg=6)
    return view((0.05, 0, 2.95), 54)


def card_95():
    """Sgraccopone il Pignorato: hanno sequestrato i baffi. Li va a trovare la domenica."""
    room("2f3a78", "8a7ab8", "7464a0", "1c2250")
    for x in (-3.0, 3.0):
        tendone(x, 5.0, color="c8304c", side=1 if x > 0 else -1)
    lathe("alone", [(0, 0), (2.7, 0), (2.7, 0.04), (0, 0.04)], flat("4a5ab0", glow=1), (1.0, 5.3, 4.2), (90, 0, 0))
    yield
    piedistallo((1.25, -0.6, 0), 1.7, 1.7, "fff0d2")
    block("cuscino", (1.25, -0.65, 1.88), (0.78, 0.6, 0.22), flat("d8304c", coat=0.2), n=3)
    for s in (-1, 1):
        tube("baffi", [(1.25, -0.8, 2.75, 0.26), (1.25 + s * 0.42, -0.8, 2.55, 0.25), (1.25 + s * 0.82, -0.75, 2.95, 0.1), (1.25 + s * 0.68, -0.75, 3.15, 0.02)], flat("8a4a28", coat=0.5))
    # la teca: solo gli spigoli
    for x in (0.35, 2.15):
        for y in (-1.3, 0.1):
            tube("spigolo", [(x, y, 1.72, 0.05), (x, y, 3.75, 0.05)], flat("c8f0ff", coat=0.9), per=2, seg=8)
    for a, b in (((0.35, -1.3), (2.15, -1.3)), ((0.35, 0.1), (2.15, 0.1)), ((0.35, -1.3), (0.35, 0.1)), ((2.15, -1.3), (2.15, 0.1))):
        tube("spigolo", [(*a, 3.75, 0.05), (*b, 3.75, 0.05)], flat("c8f0ff", coat=0.9), per=2, seg=8)
    for q in (0.55, 0.85):
        tube("riflesso", [(q, -1.35, 3.0, 0.03), (q + 0.4, -1.35, 3.55, 0.03)], flat(WHITE, glow=1), per=2, seg=6)
    cartellino((1.25, -1.35, 1.05), (0, 5, 0), 0.75)
    with posed((-0.95, -0.4, 0), (0, 5, 20), 1.1):
        c = nobile("conte", "pesca", "3aa078", right=(0.75, -1.2, 1.3, "presa"), left=(-1.15, -1.35, 2.2, "presa"), mouth="muso", open_=0.75, brows="triste", browc="8a4a28", look=(0.9, -1, -0.4), wig=None, pupil=0.52)
        # la riga pallida dove stavano
        for s in (-1, 1):
            ball("pallore", c.front(s * 0.3, c.mz + 0.3, -0.02), (0.3, 0.05, 0.1), flat("ffe8d8"), (0, s * 12, 0))
        cilindro(c.top(0, -0.1), (0, -8, 0), 0.82)
    drops(((-0.75, -1.8, 3.0),), 1.6)
    ball("mazzolino", (-1.95, -1.95, 2.75), (0.3, 0.25, 0.3), flat("4fb86a"))
    for x, z, c2 in ((-2.15, 3.0, "ff7ab0"), (-1.8, 3.1, "ffd23a"), (-1.95, 2.8, "ff7ab0")):
        ball("fiore", (x, -2.15, z), 0.17, flat(c2))
    return view((0.05, 0, 2.95), 57)


def card_96():
    """Blatozilla del Monte dei Pegni: ha impegnato il nonno. Il pendolo del nonno. Insomma, il nonno."""
    pegni("granata", seed=17, grata=False)
    yield
    monsters.COLORS["noce"] = ("d8824a", "7a3428")
    with posed((0.1, 0, 0), (0, -5, 0), 1.0):
        beast([((0, 0, 2.2), (1.2, 0.8, 1.9), (0, 0, 0), 4, 6), ((0, 0, 4.7), (1.5, 0.95, 1.35), (0, 0, 0), 4, 4), ((0, 0, 0.35), (1.45, 0.95, 0.35), (0, 0, 0), 4, 6)], [], "noce", (), None,
                  (((2.15, -1.0, 3.5), "aperta", (1.15, 0, 2.9), 1.1), ((-2.1, -1.1, 2.0), "presa", (-1.15, 0, 2.9), 1.1)), None, shine=0.6)
        for q in (-1, 1):
            tube("ricciolo", [(q * 0.2, -0.1, 6.0, 0.2), (q * 0.85, -0.1, 6.35, 0.22), (q * 1.25, -0.1, 6.0, 0.18), (q * 1.0, -0.15, 5.85, 0.08)], oro())
        ball("pomo", (0, -0.1, 6.35), 0.3, oro())
        # il quadrante è la faccia
        lathe("quadrante", [(0, 0), (1.12, 0), (1.12, 0.1), (0, 0.1)], flat("fff4dc"), (0, -0.92, 4.75), (90, 0, 0))
        lathe("ghiera", [(1.08, 0), (1.25, 0), (1.25, 0.2), (1.08, 0.2)], oro(), (0, -0.9, 4.75), (90, 0, 0))
        for i in range(12):
            a = i * math.tau / 12
            box("ora", (0.09, 0.05, 0.2), flat("7a3428"), (math.sin(a) * 0.95, -1.04, 4.75 + math.cos(a) * 0.95), (0, math.degrees(a), 0), bevel=0.005)
        k.lids("d8824a", "7a3428")
        lid = k.skin("palpebra")
        for q in (-1, 1):
            k.eye((q * 0.4, -1.0, 4.95), 0.32, (0.2, -1, -0.1), lid, 0.55, pupil=0.45, tilt=10 * q)
            tube("sopracciglio", [(q * 0.12, -1.35, 5.38, 0.06), (q * 0.42, -1.42, 5.48, 0.12), (q * 0.78, -1.3, 5.3, 0.04)], flat(WHITE))
        ball("perno", (0, -1.15, 4.72), 0.12, oro())
        for q in (-1, 1):  # le lancette sono i baffi: dieci e venti... quasi le quattro e venti
            tube("lancetta", [(0, -1.22, 4.62, 0.12), (q * 0.4, -1.25, 4.42, 0.13), (q * 0.82, -1.2, 4.5, 0.02)], flat("5a3048"))
        tube("bocca", [(-0.25, -1.12, 4.12, 0.03), (0, -1.14, 4.2, 0.045), (0.25, -1.12, 4.12, 0.03)], flat(INK))
        # la cassa col pendolo
        box("vano", (1.5, 0.14, 2.5), flat("4a1c38"), (0, -0.8, 2.15), bevel=0.05)
        tube("pendolo", [(0, -0.98, 3.35, 0.05), (0.38, -0.98, 1.75, 0.05)], oro(), per=2)
        lathe("disco", [(0, 0), (0.42, 0), (0.42, 0.12), (0, 0.16)], oro(1.0), (0.4, -0.95, 1.55), (90, 0, 0))
        cartellino((-0.45, -1.0, 2.1), (0, -6, 0), 0.7)
        bastone((-2.1, -1.3, 2.4), (0, 0, 0), 1.0)
    topino((1.85, -1.9, 0), 0.95, -20, up=1.0, look=(-0.6, -1, 0.9), hat="cilindro")
    return view((0.05, 0, 3.25), 57)


def card_97():
    """Blagamino del Castello Ipotecato: se lo tiene stretto. Alla banca ha detto di passare domani."""
    cielo("5a4ab0", 18)
    ball("luna", (-3.6, 23, 12.5), 1.5, flat("ffeca0", glow=1))
    for x, s in ((-7, 4), (1, 3), (8, 4.5)):
        ball("collina", (x, 20, -0.5), (7, 1, s), flat("3a3a8a"))
    box("prato", (70, 60, 0.2), flat("3a7a6a"), (0, 16, -0.1), bevel=0.01)
    yield
    # un gigante seduto con il castello in braccio
    with posed((0, 0.3, 0), (0, 0, 0), 1.3):
        c = nobile("gatto", "cipria", "e8743c", right=(1.0, -1.75, 1.5, "presa"), left=(-1.0, -1.75, 1.2, "presa"), legs="seduto", L=0.75, mouth="riso", open_="dorme", wig=None, jabot=False, hand=1.05)
        corona(c.top(0, 0.0), (0, -10, 0), 0.85, cerotto=True)
    castello((0, -1.9, 0.45), 0.5, "d8c8f8", "4a6ae8", (0, 4, 0))
    for x, z, s in ((1.35, 4.9, 0.6), (1.9, 5.8, 0.42), (-1.75, 5.4, 0.45)):
        heart((x, -1.4, z), s, "ff5a7a", (0, x * 8, 0))
    # la banca aspetta: un piccione minuscolo con la valigetta
    piccione((2.05, -2.4, 0), 0.62, -26, hat="cilindro", look=(-0.5, -1, 0.9))
    for x, y in ((-2.2, -2.3), (-1.8, -2.7)):
        ball("albero", (x, y, 0.42), (0.27, 0.27, 0.36), flat("4fb86a"))
        tube("tronco", [(x, y, 0, 0.07), (x, y, 0.2, 0.06)], flat(WOOD), per=2)
    return view((0, 0, 2.95), 57)


def card_98():
    """Cicganocchio del Salone Vuoto: ultimo giro sul corrimano. Domani portano via anche quello."""
    salone("ocra", segni=((-2.6, 7.2, 1.4, 1.8),), lampada=False)
    yield
    rail = V((3.6, 0.6, 6.0)), V((-3.4, -0.9, 1.35))
    tube("corrimano", [(*rail[0], 0.24), (*rail[1], 0.24)], flat("a84a34", coat=0.6), per=2)
    ball("pomo", rail[1] + V((-0.0, 0, 0.1)), 0.5, oro())
    for i in range(1, 8):
        p = rail[0].lerp(rail[1], i / 8)
        lathe("balaustro", [(0, 0), (0.2, 0), (0.1, p.z * 0.25), (0.2, p.z * 0.5), (0.09, p.z - 0.2), (0, p.z - 0.2)], flat("fff4e4", coat=0.4), (p.x, p.y + 0.05, 0), seg=20)
    q = rail[0].lerp(rail[1], 0.6)
    with posed((q.x + 0.35, q.y - 0.1, q.z - 0.55), (0, 24, 14), 1.0):
        dama("rana", "menta", "e8487a", motif="righe", right=(1.8, -0.6, 3.5, "aperta"), left=(-1.7, -0.7, 3.0, "aperta"), mouth="urlo", open_=0.8, look=(-0.5, -1, 0), L=0.55, wig=None)
        for s in (-1, 1):
            tube("gamba", [(s * 0.5 - 0.3, -0.6, 0.35, 0.24), (s * 0.4 - 1.5, -0.95, 0.35 + s * 0.3, 0.18)], flat("fffaf0"))
            ball("scarpa", (s * 0.4 - 1.75, -1.0, 0.45 + s * 0.3), (0.3, 0.26, 0.32), flat("8a4ad8", coat=0.6))
        tube("sciarpa", [(0.4, 0.2, 2.45, 0.2), (1.4, 0.5, 3.0, 0.2), (2.3, 0.6, 2.75, 0.18), (3.0, 0.6, 3.2, 0.05)], flat("ffd23a", coat=0.2))
    with posed((-0.75, -0.3, 7.0), (0, 42, 0), 0.85):
        parrucca(SimpleNamespace(c=V((0, 0, 0)), r=V((1.0, 0.9, 1.0)), hs=0.9), "riccioli")
    wind(((2.0, 3.1, 7.2), (2.2, 3.3, 6.7)), "ffffff", -1.2)
    return view((0, 0, 3.75), 54)


def card_99():
    """Ciczzignac del Salone Vuoto: l'orchestra di corte, in formazione ridotta. E affamata."""
    salone("granata", segni=((-2.4, 6.8, 1.4, 1.6), (2.4, 6.8, 1.4, 1.6)), lampada=True)
    yield
    box("podio", (2.4, 1.6, 0.8), flat("8c4a34", coat=0.4), (0, 0.7, 0.4), bevel=0.05)
    box("orlo", (2.5, 1.7, 0.14), oro(), (0, 0.7, 0.78), bevel=0.03)
    with posed((0, 0.7, 0.85), (0, 5, 0), 0.92):
        nobile("caprone", "avorio", "4a4a98", right=(1.75, -0.9, 3.6, "presa"), left=(-1.75, -0.9, 3.4, "aperta"), mouth="urlo", open_="dorme", brows="giu", wig="lunga")
        tube("bacchetta", [(1.75, -1.1, 3.5, 0.05), (2.2, -1.2, 4.8, 0.03)], flat(WHITE), per=2)
    # i musicisti
    topino((-1.75, -1.5, 0), 1.25, 16, "a8b0e8", up=0.6, look=(0.4, -1, 0.6))
    lathe("pentola", [(0, 0), (0.6, 0), (0.62, 0.7), (0.52, 0.7), (0.5, 0.1), (0, 0.1)], flat("e8743c", coat=0.7), (-1.85, -2.35, 0.0))
    for s in (-1, 1):
        argenteria((-1.85 + s * 0.5, -2.45, 1.25), "cucchiaio", (0, 180 - s * 26, 0), 0.5)
    topino((0.05, -1.75, 0), 1.2, 0, "ffc8a0", up=0.2, look=(0.1, -1, 0.7))
    lathe("tuba", [(0.12, 0), (0.16, 0.5), (0.55, 0.85), (0.6, 0.9), (0.1, 0.8)], oro(), (0.05, -2.45, 0.95), (62, 0, 0))
    topino((1.8, -1.5, 0), 1.25, -16, "e8a8c8", up=1.0, look=(-0.4, -1, 0.6))
    for s in (-1, 1):
        lathe("coperchio", [(0, 0), (0.52, 0), (0.45, 0.14), (0, 0.18)], flat(STEEL, coat=0.9), (1.8 + s * 0.42, -2.0, 1.45), (0, s * 74, 0))
    strokes((1.8, -2.1, 1.5), (60, 90, 120), 0.65, 1.0, "fff04a")
    notes(((-2.1, -1.0, 4.5, -12), (2.05, -1.0, 5.9, 14), (-1.5, -1.0, 5.9, 6)), "ffe45a")
    return view((0, 0, 3.1), 56)


def card_100():
    """Patccolauro il Decaduto: pota l'albero genealogico. È seduto sul ramo degli eredi."""
    cielo("b8e8c8")
    for x, z, s in ((-5, 4, 1.4), (5, 5, 1.4)):
        cloud((x, 22, z), s)
    box("prato", (70, 60, 0.2), flat("7ac070"), (0, 16, -0.1), bevel=0.01)
    wood = flat("a8643c", coat=0.1)
    tube("tronco", [(-2.7, 1.2, -0.2, 0.95), (-2.6, 1.2, 2.5, 0.7), (-2.3, 1.2, 5.0, 0.55), (-2.6, 1.2, 8.5, 0.35)], wood)
    rng = random.Random(3)
    for x, z in ((-3, 8.8), (-1.2, 9.2), (0.7, 9.0), (2.6, 9.3), (-2.2, 10.2), (1.6, 10.2)):
        ball("chioma", (x, 1.6, z), (1.5, 1.0, 1.1), flat(rng.choice(("3f9a58", "4fae62"))))
    tube("ramo", [(-2.35, 1.2, 5.4, 0.4), (-0.5, 1.0, 6.7, 0.25), (2.6, 0.9, 7.0, 0.13)], wood)
    for x, z, kind, col in ((-1.0, 5.55, "conte", "cipria"), (0.75, 5.75, "gatto", "lilla"), (2.4, 5.85, "gufo", "ruggine")):
        tube("spago", [(x, 0.9, z + 0.6, 0.03), (x, 0.9, z + 1.2, 0.03)], flat(INK), per=2, seg=6)
        cornice((x, 0.8, z), 0.85, 1.0, (0, rng.uniform(-6, 6), 0), "fff0d2", spessa=0.14)
        ritratto((x, 0.68, z - 0.08), col, kind, 0.52, mood=-1)
    yield
    tube("ramo", [(-2.5, 0.2, 1.85, 0.42), (-0.6, -0.1, 1.75, 0.36), (1.0, -0.2, 1.65, 0.32), (2.9, -0.2, 1.85, 0.18)], wood)
    ball("foglie", (2.9, -0.2, 2.1), (0.55, 0.4, 0.4), flat("4fae62"))
    with posed((0.95, -0.25, 1.35), (0, 6, 16), 0.92):
        c = nobile("topo", "avorio", "d8304c", right=(1.45, -0.9, 2.6, "aperta"), left=(-1.0, -0.9, 1.35, "presa"), legs=((-0.4, -0.95, -0.6), (0.5, -0.95, -0.55)), L=0.5, mouth="riso", open_=0.5, look=(-0.7, -1, -0.5), brows="su")
        corona(c.top(0, 0.05), (0, 10, 0), 0.65)
    # la sega, dalla parte sbagliata
    with posed((-1.45, -0.75, 1.95), (0, -112, 0), 1.0):
        box("lama", (0.42, 0.06, 2.3), flat("dfe6f4", coat=0.9), (0, 0, -0.3), bevel=0.01)
        for i in range(9):
            lathe("dente", [(0, 0.17), (0.12, 0), (0, 0)], flat("dfe6f4", coat=0.9), (-0.2, 0, -1.35 + i * 0.25), (0, -90, 0), seg=4)
        block("impugnatura", (0, 0, -1.65), (0.35, 0.12, 0.4), flat("e8743c", coat=0.5), n=3)
    for x, z in ((-1.3, 1.2), (-0.95, 0.85), (-1.15, 0.5)):
        ball("segatura", (x, -0.8, z), 0.09, flat("ffe0a0"))
    tube("taglio", [(-1.55, -0.45, 2.2, 0.05), (-1.6, -0.5, 1.6, 0.05)], flat("5a2a28"), per=2, seg=6)
    return view((0, 0, 3.3), 53)


def card_101():
    """Bumbaffo Senza Feudo: incoronato re della rotatoria. Tutti gli girano intorno."""
    cielo("8ad0f8")
    for x, h, c in ((-6, 7, "e8a07a"), (-3.3, 5, "ffd08a"), (-0.6, 6.4, "a8b8e8"), (2.2, 4.8, "e88a9a"), (4.9, 7.2, "9ad0b8")):
        box("palazzo", (2.6, 1, h), flat(c), (x, 17, h / 2), bevel=0.03)
        for z in range(1, int(h), 2):
            for q in (-0.6, 0.6):
                box("finestra", (0.6, 0.1, 0.8), flat("5a7ab8"), (x + q, 16.4, z + 0.4), bevel=0.01)
    box("asfalto", (70, 60, 0.2), flat("7a7a9a"), (0, 12, -0.1), bevel=0.01)
    lathe("riga", [(5.0, 0), (5.2, 0), (5.2, 0.03), (5.0, 0.03)], flat(WHITE), (0, 1.4, 0.01), seg=64)
    yield
    lathe("cordolo", [(0, 0), (2.75, 0), (2.75, 0.32), (0, 0.32)], flat("f0e8f8", coat=0.2), (0, 0.1, 0), seg=64)
    lathe("aiuola", [(0, 0.3), (2.5, 0.3), (1.6, 0.75), (0, 0.9)], flat("5fc060"), (0, 0.1, 0))
    for i in range(9):
        a = math.radians(-165 + i * 19)
        ball("fiore", (math.cos(a) * 2.2, 0.1 + math.sin(a) * 2.2, 0.62), (0.19, 0.19, 0.17), flat(("ff6a8a", "ffd23a", "ffffff")[i % 3]))
    with posed((0, 0.15, 0.75), (0, -3, 0), 0.98):
        c = nobile("gatto", "ardesia", "d8304c", right=(1.6, -0.9, 3.1, "presa"), left=(-1.55, -0.9, 3.0, "aperta"), mouth="riso", open_=0.42, brows="su", look=(-0.3, -1, 0.1))
        corona(c.top(0, 0.0), (0, 5, 0), 0.95)
        ermellino([(-0.85, -0.35, 0.35), (-1.0, -0.5, 1.4), (-0.75, -0.65, 2.3), (0, -0.98, 2.42), (0.75, -0.65, 2.3), (1.0, -0.5, 1.4), (0.85, -0.35, 0.35)], 0.22)
    # lo scettro è il segnale della rotatoria
    tube("palo", [(1.6, -0.95, 1.0, 0.09), (1.6, -0.95, 5.0, 0.09)], flat(STEEL, coat=0.7), per=2)
    lathe("segnale", [(0, -0.07), (0.8, -0.07), (0.8, 0.07), (0, 0.07)], flat("3a6ae0", coat=0.4), (1.6, -1.05, 5.4), (90, 0, 0))
    for i in range(3):
        a0 = math.radians(i * 120 + 20)
        arc = [(1.6 + math.cos(a0 + q * 0.42) * 0.48, -1.18, 5.4 + math.sin(a0 + q * 0.42) * 0.48, 0.075) for q in range(4)]
        tube("freccia", arc, flat(WHITE), per=3, seg=8)
        p, d = V(arc[-1][:3]), V((-math.sin(a0 + 1.26), 0, math.cos(a0 + 1.26)))
        tube("punta", [(*p, 0.19), (*(p + d * 0.28), 0.01)], flat(WHITE), per=2, seg=10)
    # le auto dei sudditi
    for x, y, c2, r in ((-2.0, -2.35, "ffb43a", -12), (1.65, -2.4, "4ac0a8", 14)):
        with posed((x, y, 0.05), (0, 0, r), 0.62):
            block("auto", (0, 0, 0.55), (1.15, 0.6, 0.36), flat(c2, coat=0.8), n=4)
            block("cabina", (0.1, 0, 1.0), (0.68, 0.5, 0.36), flat("c8f0ff", coat=0.8), n=3.5, taper=0.2)
            for q in (-0.68, 0.68):
                wheel((q, -0.55, 0.28), 0.28, 0.2, rot=(0, 0, 90))
    return view((0, 0, 3.2), 55)


def card_102():
    """Mortoffo dei Debiti Antichi: tremila anni di riposo. L'esattore ha portato la torcia."""
    room("d89a4a", "b8784a", None, "8a4a34")
    for i in range(9):
        for j in range(8):
            x = (i - 4) * 1.35 + (j % 2) * 0.6
            box("blocco", (1.28, 0.1, 0.98), flat(("e0a858", "d0904a", "e8b468")[(i * 3 + j) % 3]), (x, 5.5, 0.7 + j * 1.05), bevel=0.03)
    for x, z, kind in ((-2.7, 5.2, 0), (-2.7, 3.8, 1), (2.8, 5.2, 2), (2.8, 3.8, 0), (-2.7, 6.6, 2), (2.8, 6.6, 1)):
        c = flat("8a3a4a")
        if kind == 0:
            tube("segno", [(x - 0.4, 5.38, z, 0.07), (x, 5.38, z + 0.25, 0.07), (x + 0.4, 5.38, z, 0.07), (x, 5.38, z - 0.22, 0.07), (x - 0.4, 5.38, z, 0.07)], c, seg=8)
            ball("segno", (x, 5.36, z), (0.13, 0.04, 0.13), c)
        elif kind == 1:
            for q in range(3):
                tube("segno", [(x - 0.4, 5.38, z + 0.25 - q * 0.25, 0.05), (x - 0.13, 5.38, z + 0.37 - q * 0.25, 0.05), (x + 0.13, 5.38, z + 0.25 - q * 0.25, 0.05), (x + 0.4, 5.38, z + 0.37 - q * 0.25, 0.05)], c, seg=8)
        else:
            ball("segno", (x - 0.1, 5.38, z), (0.3, 0.04, 0.2), c)
            tube("segno", [(x + 0.12, 5.38, z + 0.1, 0.1), (x + 0.3, 5.38, z + 0.42, 0.08), (x + 0.5, 5.38, z + 0.38, 0.03)], c)
    yield
    # il sarcofago
    monsters.COLORS["benda"] = ("fff0d0", "c89a7a")
    block("sarcofago", (0.25, 0.75, 2.7), (1.85, 0.55, 2.95), oro(), n=3)
    block("interno", (0.25, 0.45, 2.7), (1.5, 0.4, 2.6), flat("3a2a78"), n=3)
    with posed((0.25, -0.15, 0.05), (0, 0, 0), 1.05):
        def fasce(p, n):
            return "c0907a" if math.sin((p.z + 0.2 * math.sin(p.x * 1.5 + p.y)) * 11) > 0.6 else None
        beast([((0, -0.05, 3.55), (1.1, 0.95, 1.05)), ((0, 0, 1.75), (0.82, 0.62, 1.0), (0, 0, 0), 4, 3), ((-0.4, -0.3, 0.2), (0.32, 0.48, 0.22)), ((0.4, -0.3, 0.2), (0.32, 0.48, 0.22))],
                  [[(q * 0.38, 0, 1.0, 0.32), (q * 0.4, -0.05, 0.35, 0.27)] for q in (-1, 1)], "benda", ((-0.42, 3.7, 0.37), (0.42, 3.7, 0.37)), ("broncio", 0, 2.98, 0.4, 0.1),
                  (((1.5, -1.1, 2.3), "presa", (0.75, 0, 2.3)), ((-1.35, -1.2, 2.5), "presa", (-0.75, 0, 2.3))), fasce, open_=0.4, look=(-0.5, -1, -0.2))
        # il copricapo a righe
        for q in (-1, 1):
            for i in range(5):
                block("nemes", (q * (0.98 + 0.05 * i), 0.0, 4.1 - i * 0.42), (0.36, 0.6, 0.23), (oro(), flat("3a5ad8", coat=0.4))[i % 2], (0, q * 14, 0), n=3)
        for i in range(4):
            ball("nemes", (0, 0.2, 4.2 + i * 0.17), (1.12 - i * 0.2, 0.95 - i * 0.12, 0.42), (flat("3a5ad8", coat=0.4), oro())[i % 2])
        tube("cobra", [(0, -0.85, 4.55, 0.16), (0, -1.02, 4.9, 0.17), (0, -1.15, 5.05, 0.07)], oro())
        tube("barbetta", [(0, -0.95, 2.7, 0.16), (0, -1.1, 2.2, 0.19)], flat("3a5ad8", coat=0.4), per=2)
    bolletta((-1.15, -1.65, 2.2), (0, -8, 0), 1.0, "ffe6b0")
    piccione((-2.0, -2.0, 0), 1.0, 26, hat="cilindro", look=(0.6, -1, 0.8))
    tube("torcia", [(1.8, -1.55, 1.9, 0.1), (1.9, -1.55, 3.3, 0.17)], flat(WOOD), per=2)
    flame((1.9, -1.55, 3.3), size=0.75)
    return view((0, 0, 3.0), 57)


def card_103():
    """Sgralaffo Terzo in Linea: nella galleria degli eredi è il terzo da sinistra. L'unico che fa le boccacce."""
    room("2c7a68", "c8a888", "a88468", "174a44")
    box("listello", (40, 0.22, 0.16), oro(), (0, 5.42, 1.7), bevel=0.03)
    yield
    for x, z, kind, col, bg in ((-2.0, 5.95, "conte", "cipria", "8fb8f0"), (1.95, 6.05, "gufo", "ruggine", "ffd08a")):
        with posed((x, 1.4, z), (0, 0, 0), 1.0):
            cornice((0, 0, 0), 1.9, 2.1, dentro=bg, spessa=0.28)
            ritratto((0, -0.15, -0.1), col, kind, 0.95, coat="4a5ad8" if x < 0 else "8a4ad8")
    # il terzo esce dalla cornice
    with posed((0.0, 0.2, 2.15), (0, 4, 0), 1.0):
        cornice((0, 0, 0), 3.6, 3.7, dentro="c8304c", spessa=0.42)
    with posed((0.0, -0.5, -0.75), (0, -5, 0), 1.02):
        c = nobile("rana", "salvia", "ffb43a", right=(1.55, -0.4, 3.95, "aperta"), left=(-1.55, -0.4, 3.95, "aperta"), legs=None, L=1.0, mouth="riso", eyes="storti", open_=0.95, pupil=0.32, look=(0, -1, 0), hs=1.1)
        a = c.front(0, c.mz, 0.0)
        tube("lingua", [(a.x, a.y + 0.05, a.z, 0.3), (a.x + 0.1, a.y - 0.35, a.z - 0.4, 0.33), (a.x + 0.15, a.y - 0.4, a.z - 1.0, 0.24)], flat("ff5a80", coat=0.7), squash=0.6)
        tube("riga", [(a.x, a.y - 0.24, a.z - 0.12, 0.025), (a.x + 0.13, a.y - 0.68, a.z - 0.75, 0.03)], flat("c83058"), per=3, seg=6)
        corona((0, -0.35, c.c.z + 1.1), (0, 8, 0), 0.75, cerotto=True)
    return view((0, 0, 3.75), 56)


def card_104():
    """Gnolagnac dei Debiti Antichi: siede sul trono dei conti in sospeso. Se tossisce, crolla."""
    archivio("notte", seed=21, ragni=False)
    yield
    rng = random.Random(5)
    # il trono di rotoli
    for r, (n, y, z0, zs) in enumerate(((7, 0.9, 0.25, 11), (6, 0.1, 0.25, 4))):
        for j in range(zs):
            m = n - (j // 3 if r == 0 else 0)
            for i in range(m):
                x = (i - (m - 1) / 2) * 0.55 + (j % 2) * 0.12
                c = rng.choice(("ffe6b0", "f0c888", "fff2d8", "e8b87c"))
                lathe("rotolo", [(0, 0), (0.29, 0), (0.29, 0.9), (0, 0.9)], flat(c), (x, y + 0.1 * (j % 2), z0 + j * 0.5), (90, 0, 0), seg=18)
                ball("sigillo", (x, y - 0.82 - 0.1 * (1 - j % 2) + 0.1, z0 + j * 0.5), (0.13, 0.05, 0.13), flat(rng.choice(("d8304c", "3f8ad8", "d8304c", "8a4ad8"))))
    for s in (-1, 1):
        for j in range(3):
            lathe("rotolo", [(0, 0), (0.33, 0), (0.33, 1.9), (0, 1.9)], flat("f0c888"), (s * 1.55, 0.1, 2.3 + j * 0.0 - 0.6 * j), (90, 0, 0), seg=18)
            ball("sigillo", (s * 1.55, -1.82, 2.3 - 0.6 * j), (0.15, 0.05, 0.15), flat("d8304c"))
    with posed((0, -0.55, 1.35), (0, 0, 0), 0.98):
        c = nobile("gufo", "ardesia", "b8304c", right=(1.75, -1.0, 2.0, "presa"), left=(-1.6, -1.0, 1.6, "aperta"), legs="seduto", L=0.75, mouth="muso", open_=0.42, brows="giu", wig="lunga", monocolo=-1)
        corona(c.top(0, 0.32), (0, -5, 0), 0.9)
    # la piuma gigante come una lancia
    tube("penna", [(1.75, -1.85, 0.1, 0.04), (1.85, -1.75, 3.0, 0.09), (2.2, -1.7, 6.0, 0.06)], flat(WHITE))
    for i in range(7):
        ball("barba", (1.95 + i * 0.05, -1.72, 3.9 + i * 0.35), (0.42 - 0.04 * abs(i - 3), 0.08, 0.36), flat(("fffaf0", "d8e4ff")[i % 2]), (0, 14, 0))
    srotolo(-1.35, -2.3, 1.2, 0.5, 1.0, 1)
    return view((0.05, 0, 3.55), 55)


def card_105():
    """Zumccoffo il Blasonato: ha venduto tutti i quadri tranne il suo ritratto. Nessuno lo voleva."""
    salone("petrolio", segni=((-2.6, 7.2, 1.5, 1.9), (0, 7.6, 1.4, 1.6), (2.6, 7.2, 1.5, 1.9), (-2.7, 4.6, 1.3, 1.7)))
    yield
    # il ritratto, molto più bello di lui
    with posed((1.05, 0.5, 2.55), (0, 5, 0), 1.0):
        cornice((0, 0, 0), 3.1, 4.0, dentro="ff9a5a", spessa=0.4)
        for i in range(12):
            a = i * math.tau / 12
            tube("raggio", [(math.cos(a) * 0.5, -0.12, 0.5 + math.sin(a) * 0.5, 0.09), (math.cos(a) * 1.35, -0.12, 0.5 + math.sin(a) * 1.35, 0.17)], flat("ffd23a"), per=2, seg=8)
        ritratto((0, -0.28, 0.2), "pesca", "conte", 1.45, mood=1, coat="4a5ad8")
        corona((0, -0.4, 1.5), (0, 0, 0), 0.72)
        for i, (x, z) in enumerate(((1.25, -1.75), (0.75, -1.95))):
            cartellino((x, -0.55, z), (0, -10 + 16 * i, 0), 0.75, color=("e2382e", "ffd23a")[i])
        # le ragnatele di chi aspetta un compratore
        tube("filo", [(-1.5, -0.4, 1.9, 0.03), (-1.0, -0.5, 1.45, 0.03), (-0.75, -0.4, 1.95, 0.03)], flat(WHITE), seg=6)
    with posed((-1.25, -1.0, 0), (0, -5, 18), 0.98):
        nobile("conte", "avorio", "d8305a", right=(1.35, -0.9, 3.4, "aperta"), left=(-1.15, -1.25, 1.7, "presa"), mouth="riso", open_=0.5, brows="su", look=(0.5, -1, 0.3), wig="misera", baffi="su", monocolo=-1)
        bastone((-1.15, -1.45, 2.0), (0, 6, 0), 0.85)
    topino((2.15, -2.1, 0), 0.85, -16, up=0.1, look=(-0.4, -1, 0.9), hat="cilindro")
    return view((0.05, 0, 3.0), 55)


def card_106():
    """Trurunocchio il Blasonato: la corona ha il cerotto perché ci apre le bibite."""
    salone("granata", segni=((-2.5, 6.8, 1.5, 1.9),), tende="3a8ab8")
    yield
    with posed((-0.35, 0.15, 0), (0, -6, 0), 1.08):
        nobile("rana", "menta", "4a5ad8", right=(1.35, -1.2, 3.0, "presa"), left=(-0.1, -1.6, 1.6, "presa"), mouth="urlo", open_=0.9, look=(0.7, -1, 0.1), hs=1.0)
    # la bottiglia d'aranciata, stretta fra le mani
    with posed((0.75, -1.75, 0.85), (0, 14, 0), 1.12):
        lathe("vetro", [(0, 0), (0.52, 0), (0.55, 0.15), (0.55, 1.25), (0.24, 1.8), (0.22, 2.25), (0.27, 2.3), (0.27, 2.38), (0, 2.38)], flat("ff8a24", coat=1.0))
        lathe("etichetta", [(0.56, 0.4), (0.575, 0.42), (0.575, 1.08), (0.56, 1.1)], flat(WHITE))
        ball("arancia", (0, -0.57, 0.75), (0.26, 0.05, 0.26), flat("ff9a2a"))
        ball("foglia", (0.14, -0.62, 1.02), (0.13, 0.04, 0.07), flat("4fb85a"), (0, -30, 0))
        tube("riflesso", [(-0.36, -0.44, 0.3, 0.04), (-0.36, -0.44, 1.15, 0.04)], flat(WHITE, glow=1), per=2, seg=8)
        foam = flat("fff6dc", coat=0.3)
        for x, z, r in ((0, 2.5, 0.3), (-0.25, 2.8, 0.3), (0.2, 2.95, 0.36), (-0.12, 3.35, 0.34), (0.3, 3.6, 0.28), (-0.35, 3.75, 0.24), (0.05, 4.05, 0.26), (0.55, 4.05, 0.18)):
            ball("schiuma", (x, -0.05, z), r, foam)
    # la corona cavatappi, incastrata al collo
    corona((1.85, -1.75, 3.05), (0, -48, 0), 1.05, cerotto=True)
    with posed((2.25, -1.4, 5.7), (0, 30, 20), 1.0):
        lathe("tappo", [(0, 0), (0.36, 0), (0.42, -0.12), (0.34, 0.16), (0, 0.18)], flat(RED, coat=0.7), rot=(70, 0, 0), seg=14)
    for x, z in ((0.1, 6.0), (1.6, 6.5), (-0.4, 1.0), (2.3, 4.9)):
        ball("schizzo", (x, -1.6, z), 0.13, flat("ffb04a", coat=0.8))
    strokes((2.25, -1.5, 5.7), (20, 60, 100, 330), 0.6, 0.95, "fff04a")
    return view((0.15, 0, 3.15), 56)


def card_107():
    """Blaneffo il Pignorato: discende da dodici re. E dal tram, senza biglietto."""
    cielo("ffc4a0")
    for x, h, c in ((-6, 9, "c86a9a"), (-3, 11, "8a5ab8"), (0, 9.5, "c86a9a"), (3, 11.5, "6a6ac8"), (6, 9, "8a5ab8")):
        box("palazzo", (2.9, 1, h), flat(c), (x, 15, h / 2), bevel=0.03)
        for z in range(5, int(h), 2):
            for q in (-0.7, 0.7):
                box("finestra", (0.65, 0.1, 0.9), flat("ffe08a", glow=1), (x + q, 14.4, z + 0.2), bevel=0.01)
    box("strada", (70, 60, 0.2), flat("8a80b0"), (0, 12, -0.1), bevel=0.01)
    for y in (-0.2, 1.8):
        box("rotaia", (70, 0.16, 0.06), flat(STEEL, coat=0.8), (0, y, 0.03), bevel=0.01)
    # il tram
    red, cream = flat("e8485a", coat=0.5), flat("fff0d2", coat=0.4)
    block("cassa", (0.8, 2.0, 1.75), (4.6, 1.0, 1.25), red, n=7)
    block("cabina", (0.8, 2.0, 3.9), (4.5, 0.95, 1.55), cream, n=6)
    block("tetto", (0.8, 2.0, 5.5), (4.7, 1.1, 0.25), flat("5a3a78", coat=0.4), n=6)
    box("fascia", (9.0, 0.1, 0.16), oro(), (0.8, 0.98, 2.85), bevel=0.02)
    for x in (-2.35, 2.75):
        box("vetro", (2.0, 0.1, 1.5), flat("8fd8f8", coat=0.8), (x, 1.04, 4.0), bevel=0.05)
    tube("pantografo", [(0.8, 2.0, 5.6, 0.07), (0.1, 2.0, 6.3, 0.07), (1.2, 2.0, 7.0, 0.07)], flat(INK), per=2)
    tube("cavo", [(-9, 2.0, 7.05, 0.04), (9, 2.0, 7.05, 0.04)], flat(INK), per=2, seg=6)
    for x in (-2.0, 3.2):
        lathe("ruota", [(0, 0), (0.5, 0), (0.5, 0.2), (0, 0.25)], flat(INK, coat=0.4), (x, 1.05, 0.5), (90, 0, 0))
    box("porta", (1.85, 0.12, 4.1), flat("4a2a58"), (0.15, 1.0, 2.75), bevel=0.05)
    box("gradino", (1.9, 0.9, 0.22), flat(STEEL), (0.15, 0.6, 0.65), bevel=0.03)
    piccione((2.7, 0.75, 3.15), 1.15, 14, hat="cilindro", look=(-0.6, -1, -0.2))
    yield
    with posed((-0.05, -0.55, 0.12), (0, -9, 10), 0.98):
        c = nobile("gatto", "lilla", "2f9a88", right=(1.5, -0.9, 2.5, "aperta"), left=(-1.35, -1.1, 3.0, "punta"), legs=((-0.75, -0.8, 0.14), (0.45, 0.1, 0.75)), mouth="oh", open_=0.85, brows="su", look=(0.9, -1, 0.2))
        corona(c.top(0, 0.0), (0, 8, 0), 0.95)
        ermellino([(-0.8, -0.35, 2.25), (-0.4, -0.75, 2.1), (0.4, -0.75, 2.1), (0.8, -0.35, 2.25)], 0.22)
    # il controllore ha visto: fischio
    waves((2.35, 0.2, 4.45), 200, 2, 0.35, 0.3, 0.6, "fff04a", 0.07)
    # le tasche rovesciate: niente biglietto
    for q in (-1, 1):
        block("tasca", (-0.05 + q * 0.85, -1.05, 1.15), (0.2, 0.08, 0.28), flat(WHITE), (0, q * -24, 0), n=2.6)
    return view((0, 0, 3.15), 54)


def card_108():
    """Zumccodorso Senza Feudo: rompe il salvadanaio di famiglia dopo tre generazioni. Dentro c'è un bottone."""
    parco("5a4ac0", "3a9a78", siepi=False, hills="3a5aa8", nuvole=())
    for i in range(12):
        rng = random.Random(i)
        ball("stella", (rng.uniform(-5, 5), 22.5, rng.uniform(6, 14)), 0.09, flat("fff0b0", glow=1))
    tenda((2.4, 5.0, 0), 1.15, color="e8743c", color2="ffd23a")
    yield
    with posed((-0.05, 0.25, 0), (0, -4, 0), 1.12):
        nobile("caprone", "pesca", "8a3ab8", right=(0.95, -1.4, 3.05, "punta"), left=(-1.6, -0.9, 1.9, "presa"), mouth="boh", open_=0.95, brows="triste", look=(0.6, -1, -0.15), pupil=0.4, wig=None)
    martelletto((-1.9, -1.2, 2.25), (0, -24, 0), 0.95)
    # il bottone, l'eredità
    with posed((1.05, -1.9, 3.95), (0, 10, 0), 1.0):
        lathe("bottone", [(0, -0.1), (0.5, -0.1), (0.55, 0.0), (0.5, 0.12), (0.38, 0.06), (0, 0.06)], flat("3ac0d8", coat=0.9), rot=(90, 0, 0))
        for a, b in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
            ball("foro", (a * 0.13, -0.09, b * 0.13), (0.065, 0.05, 0.065), flat("1c4a6a"))
        strokes((0, 0, 0), (30, 90, 150, 210, 330), 0.72, 1.0, "fff04a")
    # i cocci
    pink = flat("ff8aa8", coat=0.7)
    with posed((-0.05, -1.9, 0), (0, 0, 0), 1.15):
        lathe("mezzo", [(0, 0.05), (0.55, 0.12), (0.85, 0.45), (0.95, 0.8), (0.86, 0.8), (0.75, 0.5), (0.45, 0.25), (0, 0.2)], pink)
        for i in range(9):
            a = i * math.tau / 9
            lathe("dente", [(0, 0.3), (0.3, 0), (0, 0)], pink, (math.cos(a) * 0.88, math.sin(a) * 0.88, 0.75), (0, 0, math.degrees(a)), seg=3)
    with posed((-1.75, -2.1, 0.45), (0, -24, 14), 1.0):
        ball("testa", (0, 0, 0), (0.55, 0.45, 0.48), pink)
        lathe("grugno", [(0, 0), (0.25, 0), (0.23, 0.2), (0, 0.2)], flat("ff6a90", coat=0.5), (0, -0.35, -0.05), (90, 0, 0))
        for s in (-1, 1):
            ball("narice", (s * 0.09, -0.56, -0.05), (0.04, 0.03, 0.07), flat("8a3a58"))
            tube("orecchio", [(s * 0.3, 0, 0.35, 0.16), (s * 0.45, -0.1, 0.62, 0.03)], pink)
            for a in (45, -45):
                box("croce", (0.22, 0.05, 0.05), flat(INK), (s * 0.24, -0.42, 0.17), (0, a, 0), bevel=0.005)
    with posed((1.75, -1.9, 0.02), (0, 0, 20), 1.0):
        ball("coccio", (0, 0, 0.12), (0.42, 0.3, 0.12), pink)
        ball("zampa", (0.55, 0.4, 0.15), (0.2, 0.18, 0.16), pink)
    return view((0, 0, 3.0), 60)


def card_109():
    """Rineffo del Salone Vuoto: la tuba ha un buco. La indossa con dignità e con l'ombrello."""
    salone("cipria", segni=((-2.6, 6.0, 1.4, 1.9), (2.7, 6.0, 1.4, 1.9)))
    lathe("crepa", [(0, 0), (1.3, 0), (1.3, 0.05), (0, 0.05)], flat("8a4a78"), (0.4, 5.45, 8.6), (90, 0, 0), seg=9)
    box("acqua", (40, 30, 0.1), flat("5ac0f0", coat=0.9), (0, 0, 0.1), bevel=0.01)
    yield
    with posed((0, 0, 0), (0, -3, 0), 1.08):
        c = nobile("topo", "ardesia", "ffc83a", trim="e8485a", right=(1.6, -1.0, 2.9, "presa"), left=(-1.45, -0.9, 1.9, "aperta"), mouth="muso", open_=0.4, brows="su", look=(-0.2, -1, 0.2), monocolo=1)
        cilindro(c.top(0, -0.08), (0, -7, 0), 1.35, "5a3aa8", "e8485a", buco=False)
        # il buco: ci passa la pioggia, e ci abita qualcuno
        t = c.top(0, 0.0)
        lathe("buco", [(0, 0), (0.42, 0), (0.36, 0.06), (0, 0.06)], flat("2a1840"), (t.x - 0.02, t.y - 0.85, t.z + 0.88), (90, 0, 0), seg=9)
        ball("topino", (t.x, t.y - 0.93, t.z + 0.82), (0.24, 0.2, 0.22), flat("ffd0a8"))
        for q in (-1, 1):
            ball("orecchio", (t.x + q * 0.2, t.y - 0.92, t.z + 1.03), (0.13, 0.05, 0.13), flat("ffd0a8"))
        occhi((t.x, t.y - 1.1, t.z + 0.88), 0.075, 0.09, (-0.2, -1, 0.5))
        ball("naso", (t.x, t.y - 1.14, t.z + 0.76), 0.05, flat("ff6a8a"))
        # l'ombrello, ridotto alle stecche
        tube("asta", [(1.6, -1.2, 2.3, 0.07), (1.6, -1.2, 6.9, 0.07)], flat(WOOD), per=2)
        tube("manico", [(1.6, -1.2, 2.4, 0.08), (1.6, -1.2, 1.9, 0.08), (1.85, -1.2, 1.7, 0.08), (2.05, -1.2, 1.95, 0.08)], flat(WOOD))
    with posed((1.35, -1.2, 7.35), (0, -3, 0), 1.0):
        red, pink = flat("e8485a", coat=0.4), flat("fff0e0", coat=0.4)
        for i in range(10):
            if i in (6, 8):
                continue  # due spicchi se li è portati via il vento
            a, b = i * math.tau / 10, (i + 1) * math.tau / 10
            bm = bmesh.new()
            prev = None
            for r, z in ((0.02, 0.0), (0.9, -0.2), (1.6, -0.65), (1.9, -1.1)):
                pair = [bm.verts.new((math.cos(q) * r, math.sin(q) * r, z)) for q in (a, b)]
                if prev:
                    bm.faces.new((prev[0], prev[1], pair[1], pair[0]))
                prev = pair
            o = k.link("spicchio", k.mesh_of(bm), (red, pink)[i % 2])
            o.modifiers.new("s", "SOLIDIFY").thickness = 0.06
        for i in range(10):
            a = i * math.tau / 10
            tube("stecca", [(0, 0, -0.02, 0.04), (math.cos(a) * 0.9, math.sin(a) * 0.9, -0.24, 0.04), (math.cos(a) * 1.9, math.sin(a) * 1.9, -1.1, 0.04)], flat(STEEL), seg=6)
    for x, z in ((-2.2, 7.2), (-1.3, 7.9), (-2.3, 4.6), (-1.75, 5.9), (2.35, 5.0), (2.3, 3.4), (-2.3, 2.9), (0.2, 7.9)):
        drops(((x, -1.2, z),), 1.7)
    for x, y in ((0, -0.3), (-2.0, -1.6)):
        for r in (1.0, 1.4):
            tube("cerchio", [(x + math.cos(a * math.tau / 24) * r, y + math.sin(a * math.tau / 24) * r * 0.7, 0.17, 0.04) for a in range(25)], flat(WHITE, glow=1), per=2, seg=6)
    y_ = flat("ffd83a", coat=0.6)
    with posed((1.9, -2.0, 0.1), (0, 0, -40), 0.8):
        ball("papera", (0, 0.1, 0.4), (0.55, 0.75, 0.42), y_)
        ball("testa", (0, -0.4, 1.0), 0.42, y_)
        ball("becco", (0, -0.85, 0.92), (0.24, 0.26, 0.1), flat("ff8a34", coat=0.5))
        occhi((0, -0.68, 1.14), 0.13, 0.18, (0.2, -1, 0.3))
    return view((0, 0, 3.75), 53)


def card_110():
    """Fronepone Senza Feudo: fa il baciamano al postino. Gli porta solo bollette, ma arriva sempre."""
    strada("9ad8ff", "78b858", "f0d8a8", "4a9a78", pali=False)
    # la cassetta della posta piantata nel nulla: il suo unico possedimento
    tube("palo", [(-2.8, 2.6, 0, 0.12), (-2.8, 2.6, 2.4, 0.12)], flat(WOOD), per=2)
    block("cassetta", (-2.8, 2.6, 2.9), (0.75, 0.5, 0.5), flat("e8485a", coat=0.6), n=3)
    yield
    # il postino
    with posed((1.4, 0.35, 0), (0, 5, -14), 1.05):
        c = nobile("cane", "pesca", "3a6ad8", trim="ffd23a", vest="8fc0ff", pants="2f4a9a", socks="2f4a9a", jabot=False, right=(1.25, -0.9, 1.6, "presa"), left=(-1.45, -1.35, 2.5, "aperta"), mouth="oh", open_=0.85, look=(-0.7, -1, -0.2), brows="su")
        t = c.top(0, -0.2)
        lathe("berretto", [(1.0, 0), (1.05, 0.3), (1.2, 0.65), (1.0, 0.85), (0, 0.9)], flat("3a6ad8", coat=0.3), t)
        ball("visiera", (t.x, t.y - 1.0, t.z + 0.08), (0.75, 0.5, 0.1), flat(INK, coat=0.7))
        ball("stemma", (t.x, t.y - 1.1, t.z + 0.5), (0.2, 0.1, 0.2), oro())
        tube("tracolla", [(-0.62, -0.45, 2.4, 0.09), (0, -0.78, 1.9, 0.09), (0.75, -0.6, 1.3, 0.09)], flat("8a4a28"))
        block("borsa", (0.95, -0.75, 1.0), (0.6, 0.3, 0.5), flat("a85a30", coat=0.4), n=3)
        for i in range(4):
            bolletta((0.62 + i * 0.22, -0.95, 1.75 + 0.08 * (i % 2)), (0, -14 + i * 10, 0), 0.6, ("fffaf0", "ffe6b0")[i % 2], ink=(RED, "4a6ad8")[i % 2])
    # l'inchino col bacio
    with posed((-1.5, -0.75, -0.25), (0, 12, 26), 0.96):
        c = dama("maiale", "cipria", "8a3ab8", motif="toppe", right=(1.3, -1.2, 1.85, "presa"), left=(-1.55, -0.5, 1.5, "aperta"), mouth="oh", open_="dorme", wig="riccioli")
        corona(c.top(0, 0.2), (0, -6, 0), 0.65, CARTONE)
    for x, z, s in ((-0.1, 3.95, 0.42), (0.1, 5.1, 0.55), (-0.55, 5.9, 0.4)):
        heart((x, -1.6, z), s, "ff4a78", (0, 10 * (1 if x > 0 else -1), 0))
    return view((0, 0, 3.05), 53)


def card_111():
    """Sgranerello il Pignorato: le piume sono finte. Lo struzzo, quello vero, rivuole le sue."""
    galleria("bottiglia", antenati=((-2.7, 6.6, "gatto", "lilla"),))
    yield
    pink, black = flat("ff9ab0", coat=0.3), flat("4a3a68", coat=0.2)
    # lo struzzo spennato
    with posed((1.65, 1.1, 0), (0, 0, 0), 1.0):
        for s in (-1, 1):
            tube("zampa", [(s * 0.4, 0, 1.6, 0.22), (s * 0.45, -0.1, 0.9, 0.13), (s * 0.4, 0, 0.1, 0.12), (s * 0.4, -0.45, 0.06, 0.12)], pink)
        ball("corpo", (0, 0.1, 2.2), (1.15, 0.9, 0.85), pink)
        for x, z in ((-0.7, 2.75), (0.75, 2.55), (0.85, 1.9), (-0.8, 1.85)):
            ball("ciuffo", (x, -0.35, z), (0.35, 0.35, 0.32), black)
        for x, z in ((-0.2, 2.2), (0.3, 2.45), (0.1, 1.8), (0.45, 2.0)):
            tube("puntino", [(x, -0.8, z, 0.035), (x + 0.05, -0.92, z + 0.1, 0.01)], flat("c8486a"), per=2, seg=6)
        tube("collo", [(0.1, -0.2, 2.6, 0.3), (0.65, -0.35, 3.7, 0.22), (0.45, -0.5, 4.9, 0.2), (0.0, -0.7, 5.75, 0.26)], pink)
        ball("testa", (-0.1, -0.8, 5.95), (0.55, 0.5, 0.45), pink)
        for s in (-1, 1):
            k.eye((-0.12 + s * 0.27, -1.2, 6.2), 0.27, (-0.7, -1, -0.4))
            tube("ciglio", [(-0.12 + s * 0.08, -1.42, 6.38, 0.05), (-0.12 + s * 0.5, -1.38, 6.58, 0.09)], flat(INK), per=2)
        for a in (-0.3, 0, 0.3):
            tube("capello", [(-0.1 + a, -0.7, 6.3, 0.06), (-0.1 + a * 1.8, -0.7, 6.8, 0.015)], black)
        for z in (0.06, -0.06):
            tube("becco", [(-0.45, -1.15, 5.88 + z, 0.2), (-1.0, -1.45, 5.78 + z, 0.08)], flat("ffb43a", coat=0.6), squash=0.6)
    with posed((-0.75, -0.9, 0), (0, -9, 0), 1.0):
        c = dama("gufo", "cipria", "3a7ae0", right=(1.55, -0.9, 2.9, "aperta"), left=(-1.45, -0.9, 3.4, "presa"), mouth="urlo", open_=0.95, brows="triste", look=(0.9, -1, 0.5), wig="riccioli", pupil=0.4)
        t = c.top(0, 0.05)
        for i, (a, l) in enumerate(((-34, 1.7), (-10, 2.0), (16, 2.1))):
            q = math.radians(a)
            col = ("fff4e4", "8fd0ff", "ff6a90")[i]
            for j in range(5):
                f = j / 4
                ball("piuma", (t.x + math.sin(q) * l * (0.2 + 0.8 * f) + 0.12 * f * f * (1 if a > 0 else -1), t.y - 0.1 * i, t.z + math.cos(q) * l * (0.2 + 0.8 * f)), (0.24 + 0.14 * math.sin(f * 3), 0.13, 0.36), flat(col, coat=0.2), (0, a, 0))
    for x, z, r, col in ((-2.1, 5.9, 40, "fff4e4"), (-2.2, 1.0, -30, "8fd0ff"), (0.45, 0.35, 70, "4a3a68")):
        ball("piuma", (x, -1.7, z), (0.13, 0.05, 0.36), flat(col), (0, r, 0))
    strokes((0.55, -0.6, 5.9), (140, 170, 200), 0.45, 0.8, "fff04a")
    return view((0.1, 0, 3.45), 54)


def card_112():
    """Bronnenocchio del Castello Ipotecato: chiama «servitù» il robot aspirapolvere. Il robot si è offeso."""
    salone("ocra", segni=((-2.6, 6.4, 1.4, 1.8),), finestra=(1.9, "8fd0ff"))
    yield
    with posed((-0.75, 0.55, 0), (0, -5, 0), 1.05):
        c = nobile("gufo", "ardesia", "b8304c", right=(1.45, -1.2, 2.2, "punta"), left=(-1.45, -0.8, 1.6, "presa"), mouth="denti", open_=0.42, brows="giu", look=(0.7, -1, -0.5), wig="riccioli", monocolo=1)
        corona(c.top(0, 0.2), (0, -8, 0), 0.75)
        ermellino([(-0.8, -0.35, 2.25), (-0.4, -0.75, 2.1), (0.4, -0.75, 2.1), (0.8, -0.35, 2.25)], 0.22)
    # il robot, muso lungo e braccine conserte
    with posed((1.15, -1.5, 0), (0, 0, 0), 1.28):
        w = flat("f0f4ff", coat=0.9)
        lathe("base", [(0, 0.12), (0.95, 0.12), (1.1, 0.25), (1.1, 0.6), (1.0, 0.75), (0, 0.8)], w)
        lathe("paraurti", [(1.08, 0.28), (1.16, 0.3), (1.16, 0.52), (1.08, 0.55)], flat("4ac0b8", coat=0.6))
        for s in (-1, 1):
            tube("spazzola", [(s * 0.9, -0.7, 0.1, 0.05), (s * 1.3, -0.95, 0.03, 0.03)], flat(INK), per=2, seg=6)
            tube("spazzola", [(s * 0.9, -0.7, 0.1, 0.05), (s * 0.95, -1.2, 0.03, 0.03)], flat(INK), per=2, seg=6)
        tube("collo", [(0, 0, 0.75, 0.16), (0, 0, 1.15, 0.16)], flat(STEEL, coat=0.8), per=2)
        block("schermo", (0, 0, 1.75), (0.95, 0.5, 0.68), w, n=4)
        block("vetro", (0, -0.42, 1.75), (0.8, 0.14, 0.53), flat("2a3a68", coat=0.8), n=4)
        cy = flat("7af0ff", glow=1)
        for s in (-1, 1):  # occhi girati dall'altra parte, sopracciglia a tetto
            ball("occhio", (s * 0.32 + 0.12, -0.58, 1.82), (0.13, 0.03, 0.15), cy)
            tube("broncio", [(s * 0.1 + 0.12, -0.6, 2.0, 0.035), (s * 0.5 + 0.12, -0.6, 2.13, 0.035)], cy, per=2, seg=8)
        tube("bocca", [(-0.1, -0.6, 1.42, 0.035), (0.12, -0.6, 1.53, 0.035), (0.34, -0.6, 1.42, 0.035)], cy, seg=8)
        tube("papillon", [(0, -0.4, 1.02, 0.05), (0.32, -0.42, 1.02, 0.18)], flat("e8485a"), per=3, squash=0.5)
        tube("papillon", [(0, -0.4, 1.02, 0.05), (-0.32, -0.42, 1.02, 0.18)], flat("e8485a"), per=3, squash=0.5)
        # la crestina che gli hanno messo a forza
        for i in range(5):
            ball("crestina", ((i - 2) * 0.24, 0, 2.45 + 0.08 * (2 - abs(i - 2))), (0.18, 0.12, 0.19), flat(WHITE))
        tube("antenna", [(0.6, 0, 2.35, 0.04), (0.8, 0, 2.85, 0.04)], flat(INK), per=2, seg=8)
        ball("lucina", (0.8, 0, 2.9), 0.12, flat("ff4a5a", glow=1))
    for i, (x, z) in enumerate(((2.3, 3.5), (2.5, 4.1))):
        puff((x, -1.4, z), 0.34 + 0.08 * i, "ffffff", i)
    for x, y in ((-1.9, -2.0), (-1.3, -2.5), (-2.3, -2.6), (-0.7, -2.2)):
        ball("briciola", (x, y, 0.06), (0.12, 0.1, 0.07), flat("ffe0a0"))
    return view((0, 0, 2.95), 57)


def card_113():
    """Buzzirello dell'Asta Giudiziaria: la parrucca incipriata è l'ultima cosa non ipotecata."""
    asta("reale", podio=False)
    yield
    with posed((0, 0.1, 0), (0, 0, 0), 1.0):
        c = nobile("maiale", "cipria", None, bare=True, pants="fff0d8", right=(1.35, -0.7, 4.75, "presa"), left=(-1.35, -0.7, 4.75, "presa"), mouth="denti", open_=0.95, brows="giu", look=(0.5, -1, 0.1), pupil=0.45)
        parrucca(c, "torre", "ffe0f0")
        # il barile al posto dei vestiti
        lathe("barile", [(0.95, 0.75), (1.12, 1.4), (0.98, 2.1), (0.9, 2.1), (0.9, 0.75)], flat("b8743c", coat=0.2))
        for z, r in ((0.98, 1.05), (1.82, 1.08)):
            lathe("cerchio", [(r - 0.05, z - 0.09), (r + 0.05, z - 0.09), (r + 0.05, z + 0.09), (r - 0.05, z + 0.09)], flat(STEEL, coat=0.8))
        for s in (-1, 1):
            tube("bretella", [(s * 0.72, -0.62, 2.0, 0.07), (s * 0.62, -0.5, 2.5, 0.07), (s * 0.6, 0.1, 2.6, 0.07)], flat("5a3048"))
        # tutto il resto ha il cartellino
        cartellino((0.15, -1.25, 1.45), (0, 8, 0), 0.7)
        cartellino((-1.15, -0.95, 3.0), (0, -10, 0), 0.5, "ffd23a")
        cartellino((0.75, -0.95, 0.35), (0, 14, 0), 0.5, "4a90d8")
        cartellino((1.32, -0.75, 3.55), (0, 12, 0), 0.5)
    for i, (x, z, s) in enumerate(((-1.75, 6.6, 0.4), (1.85, 6.9, 0.45), (-1.4, 7.6, 0.3))):
        puff((x, -0.4, z), s, "ffe8f4", i + 2)
    # le mani dei creditori, coi guantini
    for s, z, c2 in ((-1, 2.2, "8a3a5a"), (1, 2.6, "2f7a68")):
        tube("manica", [(s * 4.5, -1.8, z - 1.2, 0.5), (s * 2.7, -1.8, z - 0.2, 0.42)], flat(c2, coat=0.2))
        tube("polso", [(s * 2.72, -1.8, z - 0.2, 0.4), (s * 2.5, -1.8, z - 0.05, 0.38)], flat(WHITE), per=2)
        ball("mano", (s * 2.25, -1.85, z + 0.1), (0.36, 0.3, 0.32), flat("ffe8b0"))
        for i in range(3):
            tube("dito", [(s * 2.1, -1.95, z + 0.25 - i * 0.16, 0.12), (s * 1.72, -2.0, z + 0.42 - i * 0.2, 0.09)], flat("ffe8b0"), per=2)
    return view((0, 0, 3.65), 55)


def card_114():
    """Patlazilla dei Debiti Antichi: va al ballo di corte in autobus. Lo strascico è rimasto nella porta."""
    cielo("4a3aa8", 14)
    ball("luna", (-3.9, 23, 12.6), 1.3, flat("ffeca0", glow=1))
    for x, s in ((-7, 5), (0, 4), (7, 5.5)):
        ball("collina", (x, 21, -0.5), (6, 1, s), flat("35307e"))
    box("strada", (70, 60, 0.2), flat("6a5aa8"), (0, 12, -0.1), bevel=0.01)
    for x in range(-4, 5):
        box("riga", (0.9, 0.22, 0.03), flat("ffe08a"), (x * 1.8, -1.9, 0.02), bevel=0.01)
    yield
    yel = flat("ffc83a", coat=0.7)
    # l'autobus che riparte
    with posed((1.55, 1.7, 0), (0, 3, 0), 1.0):
        block("autobus", (0.9, 0, 3.0), (2.7, 1.1, 2.4), yel, n=7)
        box("fascia", (5.2, 0.1, 0.25), flat("e8485a"), (0.9, -1.1, 2.1), bevel=0.03)
        box("vetro", (2.2, 0.12, 1.5), flat("bfeaff", glow=1), (2.0, -1.08, 3.9), bevel=0.06)
        box("telaio", (1.65, 0.14, 4.0), flat("5a3a78"), (-0.45, -1.08, 2.75), bevel=0.04)
        for q in (-1, 1):
            box("anta", (0.66, 0.14, 3.6), flat("8fd8ff", coat=0.8), (-0.45 + q * 0.37, -1.16, 2.75), bevel=0.05)
        for x in (-0.6, 2.3):
            wheel((x + 0.0, -0.9, 0.62), 0.62, 0.35, rot=(0, 0, 90))
        for x in (-1.6, 3.3):
            ball("fanale", (x, -0.95, 1.4), (0.14, 0.2, 0.22), flat("ff5a5a", glow=1))
        topino((1.55, -1.15, 3.2), 0.8, 0, "ffc8a0", up=1.0, look=(-0.8, -1, -0.3))
    # lo strascico pizzicato
    silk = flat("ff5a9a", coat=0.4)
    tube("strascico", [(1.05, 0.35, 1.55, 0.16), (0.55, -0.1, 1.15, 0.42), (-0.2, -0.6, 0.8, 0.62), (-0.9, -0.8, 0.8, 0.75)], silk, squash=0.7)
    for f, x, z in ((0.3, 0.85, 1.5), (0.45, 0.35, 1.3), (0.6, -0.15, 1.2)):
        tube("piega", [(x - 0.3, -0.75 - f * 0.4, z - 0.62, 0.03), (x + 0.2, -0.45 - f * 0.2, z - 0.15, 0.03)], flat("b8306a"), per=2, seg=6)
    with posed((-0.6, -1.0, 0), (0, -11, -8), 0.95):
        c = dama("rana", "salvia", "ff5a9a", right=(1.5, -0.7, 3.6, "aperta"), left=(-1.55, -0.9, 3.3, "aperta"), mouth="urlo", open_=0.95, look=(0.9, -1, 0.1), pupil=0.4)
        corona((0, 0, c.c.z + 0.85), (0, -6, 0), 0.6)
    strokes((1.05, -0.5, 1.6), (30, 80, 130), 0.35, 0.75, "fff04a")
    for i, (x, z, s) in enumerate(((-2.2, 0.35, 0.35), (2.4, 0.3, 0.42))):
        puff((x, -1.2, z), s, "d8d0f0", i)
    return view((0.05, 0, 3.05), 52)


def card_115():
    """Gnotodorso del Monte dei Pegni: lo stemma di famiglia, portafoglio vuoto in campo di debiti."""
    pegni("porpora", seed=23, grata=False, banco=False)
    yield
    # il conte dietro allo scudo, più grande di lui
    with posed((0, 0.45, 0.75), (0, 0, 0), 1.08):
        c = nobile("topo", "avorio", "2f9a88", right=(1.5, -1.3, 2.35, "presa"), left=(-1.5, -1.3, 2.35, "presa"), legs=None, mouth="muso", open_=0.42, brows="su", look=(0, -1, 0.2), wig="riccioli", monocolo=-1)
        corona(c.top(0, 0.2), (0, 5, 0), 0.95)
    t = scudo((0, -1.45, 1.75), 1.62, (0, 0, 0), "3a4ac0", "e8485a")
    # campo di debiti: le bollette seminate nei quarti
    for i, (x, z) in enumerate(((-0.62, 0.72), (0.62, 0.72), (-0.62, -0.32), (0.62, -0.32))):
        bolletta((x, -0.3, z), (0, (-10, 10, 12, -12)[i], 0), 0.36, "fff0d2", parent=t)
    # il portafoglio: aperto, vuoto, con falena
    with posed((0, -1.95, 1.75), (0, 0, 0), 1.35):
        w = flat("b86a34", coat=0.5)
        block("retro", (0, 0.08, 0.22), (0.72, 0.08, 0.5), flat("8a4424", coat=0.4), n=4)
        box("vuoto", (1.2, 0.08, 0.35), flat("2a1430"), (0, 0.0, 0.4), bevel=0.02)
        block("fronte", (0, -0.1, -0.02), (0.75, 0.08, 0.4), w, n=4)
        for i in range(8):
            box("cucitura", (0.1, 0.03, 0.035), flat("ffe0a0"), (-0.58 + i * 0.165, -0.19, -0.33), bevel=0.005)
        ball("bottone", (0, -0.2, 0.1), (0.11, 0.05, 0.11), oro())
    falena((0.55, -2.35, 2.95), 0.75, 18, "ffd8a0")
    # i supporter araldici: un piccione e un topo
    piccione((-2.05, -1.8, 0), 1.05, 24, look=(0.3, -1, 0.3), hat="cilindro")
    topino((2.05, -1.8, 0), 1.1, -18, "ffc8a0", up=0.9, look=(-0.3, -1, 0.3))
    ribbon([(-1.9, -2.5, 0.35), (-0.9, -2.65, 0.05), (0, -2.65, 0.2), (0.9, -2.65, 0.05), (1.9, -2.5, 0.35)], 0.2, "ffd23a")
    return view((0, 0, 3.15), 56)


def card_116():
    """Blalaffo Terzo in Linea: ha messo il castello all'asta. E se l'è ricomprato per sbaglio."""
    asta("petrolio", podio=False)
    yield
    with posed((-0.6, 0.4, 0), (0, -5, 0), 1.1):
        nobile("cane", "avorio", "e8743c", right=(1.4, -0.9, 3.5, "presa"), left=(-1.45, -1.1, 2.1, "presa"), mouth="urlo", open_=0.98, pupil=0.3, brows="triste", look=(0.4, -1, 0.2), wig="riccioli")
    # in una mano la paletta, nell'altra il martello: ha fatto tutto da solo
    paletta((0.9, -0.8, 5.15), "3", (0, 6, 0), 1.0)
    martelletto((-2.05, -1.0, 2.5), (0, -22, 0), 1.05)
    strokes((-2.1, -1.3, 3.15), (70, 110, 150), 0.55, 0.9, "fff04a")
    piedistallo((1.2, -1.45, 0), 1.0, 2.2, "fff0d2")
    castello((1.2, -1.45, 1.0), 0.42, "ffb8d8", "8a4ad8", (0, 0, -8))
    # il cartellino ha già tre passaggi
    for i, col in enumerate(("e2382e", "ffd23a", "4a90d8")):
        cartellino((0.45 + i * 0.72, -2.3, 0.85 - 0.06 * (i % 2)), (0, -8 + i * 8, 0), 0.6, col)
    drops(((-1.35, -1.0, 5.6), (0.55, -1.0, 6.35)), 1.6)
    piccione((-1.75, -2.2, 0), 0.85, 20, look=(0.5, -1, 0.8))
    return view((0, 0, 3.15), 56)


def card_117():
    """Blanetto dell'Asta Giudiziaria: terzo in successione. Dopo due piccioni."""
    asta("granata", podio=False, sedie=False)
    yield
    # il primo piccione, sul trono e in ermellino
    trono((0.85, 0.9, 0), 1.25, (0, 0, -4), velvet="4a5ad8")
    piccione((0.85, 0.35, 1.65), 2.1, -6, "a0aae0", look=(-0.3, -1, -0.3))
    corona((0.85, -0.42, 4.75), (0, 5, 0), 0.72)
    ermellino([(0.1, -0.35, 3.5), (0.45, -0.95, 3.15), (0.85, -1.1, 3.05), (1.25, -0.95, 3.15), (1.6, -0.35, 3.5)], 0.26)
    # il secondo, sul cuscino, già pronto
    block("cuscino", (2.0, -1.85, 0.35), (0.7, 0.55, 0.32), flat("ffb43a", coat=0.3), n=3)
    piccione((2.0, -1.85, 0.6), 1.1, -18, "c8a0d0", hat="corona", look=(-0.7, -1, 0.2))
    # il terzo, sul gradino, con la coroncina di carta
    with posed((-1.15, -1.35, 0), (0, -4, 12), 1.0):
        c = nobile("conte", "pesca", "3aa878", right=(1.15, -1.3, 1.9, "presa"), left=(-0.75, -1.3, 2.75, "presa"), legs="seduto", L=0.7, mouth="muso", open_=0.38, brows="giu", look=(0.9, -1, 0.5), wig="misera")
        corona(c.top(0, 0.2), (0, -10, 0), 0.62, CARTONE)
        block("pane", (1.2, -1.55, 2.2), (0.42, 0.16, 0.38), flat("ffd890"), (0, 14, 0), n=3)
        tube("crosta", [(0.82, -1.58, 2.25, 0.06), (1.15, -1.6, 2.62, 0.07), (1.6, -1.58, 2.3, 0.06)], flat("c87a3a"))
    for x, y in ((0.2, -2.4), (0.6, -2.1), (0.95, -2.6), (0.35, -2.8), (1.15, -2.3)):
        ball("briciola", (x, y, 0.07), (0.1, 0.09, 0.07), flat("ffd890"))
    for i, (x, z, r) in enumerate(((-0.6, 5.9, 30), (-1.7, 6.6, -24), (2.2, 6.2, 50))):
        ball("piuma", (x, -0.8, z), (0.12, 0.05, 0.36), flat("d8e0ff"), (0, r, 0))
    return view((0.1, 0, 3.0), 55)


def card_118():
    """Mornedorso del Monte dei Pegni: il tè delle cinque, senza tè. Le cinque sono quelle vere."""
    pegni("bottiglia", seed=31, grata=False, banco=False)
    yield
    # l'orologio che segna le cinque, appena impegnato
    clock((-1.75, 0.8, 5.95), 1.0, 5, 0, (0, -6, 0), "f7c23a")
    with posed((-0.1, 0.2, 0), (0, 0, 0), 1.05):
        c = dama("caprone", "avorio", "e8487a", motif="pois", right=(1.95, -1.3, 2.9, "presa"), left=(-0.95, -1.7, 2.35, "presa"), mouth="muso", open_="dorme", brows="su", wig="torre", wigc="d8f0ff")
        piume(tuple(cresta(c, -0.2)), 3, 0.6, ("ffd23a", "e8487a", "ffd23a"))
    # la teiera capovolta: esce solo il ragno
    teiera((2.0, -1.75, 3.3), 0.85, (0, -50, 0), "ffe45a", "e8487a")
    tube("filo", [(1.32, -1.85, 2.95, 0.025), (1.32, -1.85, 2.5, 0.025)], flat(WHITE), per=2, seg=6)
    ball("ragno", (1.32, -1.88, 2.38), (0.17, 0.15, 0.17), flat("6a4a98", coat=0.5))
    occhi((1.32, -2.02, 2.42), 0.055, 0.065)
    for s in (-1, 1):
        for a in (-0.1, 0.06, 0.2):
            tube("zampetta", [(1.32 + s * 0.12, -1.9, 2.36 + a * 0.4, 0.022), (1.32 + s * 0.32, -1.92, 2.44 + a, 0.02), (1.32 + s * 0.38, -1.92, 2.26 + a, 0.015)], flat("4a3070"), per=2, seg=6)
    tavolo((0, -1.75, 0), 4.6, 1.5, 1.35, cloth="8fd0f0")
    tazzina((1.32, -1.95, 1.42), 0.85, (0, 0, 0))
    tazzina((-1.05, -2.05, 2.2), 0.8, (0, -10, 0), "ffe0ec", "4a90d8")
    # il vassoio dei pasticcini: una briciola sola
    campana((-1.55, -1.95, 1.42), 0.62)
    cartellino((2.0, -2.55, 1.05), (0, -8, 0), 0.6)
    cartellino((-1.35, -0.1, 4.85), (0, 8, 0), 0.6)
    return view((0, 0, 3.4), 56)


def card_119():
    """Sgrarugnac dell'Asta Giudiziaria: ha pagato il conto una volta. Il ristorante ha chiuso per lo shock."""
    strada("ff9a8a", "a86a98", "e8c0b0", "8a5aa8", pali=False)
    # il ristorante con la serranda a mezz'asta
    box("facciata", (6.4, 1.0, 7.0), flat("4a90a8"), (0.5, 3.4, 3.5), bevel=0.05)
    box("cornicione", (6.8, 1.3, 0.35), oro(), (0.5, 3.3, 7.0), bevel=0.05)
    box("ingresso", (3.6, 0.2, 4.2), flat("3a2858"), (0.9, 2.85, 2.1), bevel=0.03)
    for i in range(9):
        box("serranda", (3.5, 0.22, 0.3), flat(("c4cad8", "a8b0c8")[i % 2], coat=0.6), (0.9, 2.75, 4.0 - i * 0.3), bevel=0.05)
    for i in range(8):
        lathe("tenda", [(0, 0), (0.42, 0), (0.42, 0.9), (0, 0.9)], flat((RED, WHITE)[i % 2], coat=0.2), (-2.35 + i * 0.82, 2.5, 5.2), (62, 0, 0), seg=20)
    argenteria((0.15, 2.6, 6.3), "forchetta", (0, 38, 0), 0.8)
    argenteria((0.85, 2.5, 6.3), "cucchiaio", (0, -38, 0), 0.8)
    yield
    with posed((-0.75, -0.3, 0), (0, -6, 8), 1.08):
        c = nobile("caprone", "cielo", "ffb43a", right=(1.55, -1.0, 3.3, "presa"), left=(-1.45, -1.0, 2.3, "aperta"), legs="marcia", mouth="riso", open_=0.42, brows="su", look=(0.2, -1, 0.1), monocolo=-1)
        cilindro(c.top(0, -0.05), (0, -8, 0), 0.8, "8a3ab8", GOLD)
    # il conto pagato: segno di spunta
    bolletta((1.0, -1.75, 4.35), (0, 8, 0), 1.35, ink="8a86a8")
    tube("spunta", [(0.72, -2.0, 4.2, 0.09), (0.95, -2.0, 3.92, 0.1), (1.5, -2.0, 4.75, 0.08)], flat("3ab85a", coat=0.5), per=2)
    # il cuoco svenuto, a pancia in su
    with posed((1.35, -1.75, 0.45), (0, 82, 12), 0.78):
        w = flat("fffaf0", coat=0.2)
        ball("pancia", (0, 0, 0.0), (0.62, 0.6, 0.95), w)
        for z in (-0.3, 0.05, 0.4):
            ball("bottone", (-0.35, -0.5, z), 0.07, flat(RED))
        ball("testa", (0, 0, -1.35), (0.55, 0.52, 0.55), flat("ffb890", coat=0.3))
        ball("naso", (-0.25, -0.55, -1.35), 0.17, flat("ff7a70"))
        for q in (-1, 1):
            tube("gamba", [(q * 0.25, 0, 0.8, 0.22), (q * 0.35, 0, 1.55, 0.2)], flat("4a5ad8"), per=2)
            ball("scarpa", (q * 0.35, -0.1, 1.75), (0.22, 0.3, 0.2), flat(INK, coat=0.6))
            for a in (45, -45):
                box("croce", (0.28, 0.06, 0.07), flat(INK), (-0.12 - 0.1 * q, -0.52, -1.35 + q * 0.27), (0, a, 0), bevel=0.005)
        tube("braccio", [(-0.4, -0.2, -0.6, 0.2), (-1.1, -0.4, -0.5, 0.17)], w)
    with posed((-0.55, -2.4, 0.0), (0, 0, 0), 0.62):
        lathe("toque", [(0, 0), (0.55, 0), (0.55, 0.6), (0, 0.6)], flat(WHITE))
        for i in range(6):
            a = i * math.tau / 6
            ball("sbuffo", (math.cos(a) * 0.42, math.sin(a) * 0.42, 0.85), 0.42, flat(WHITE))
    for i in range(3):
        a = i * math.tau / 3
        ball("stellina", (0.35 + math.cos(a) * 0.6, -2.0, 1.45 + math.sin(a) * 0.2), 0.11, flat("ffe45a", glow=1))
    return view((0.05, 0, 3.05), 55)


def card_120():
    """Blambapone il Blasonato: ha il sangue blu, d'inchiostro. Firma cambiali da quattro secoli."""
    room("8a2450", "5a2a78", "6a3488", "4a1240")
    rays((0, 5.4, 4.6), 9, 18, ("c83a68", "a82a5c"))
    for x in (-3.2, 3.2):
        tendone(x, 4.6, color="ffb43a", side=1 if x > 0 else -1)
    yield
    blu = flat("3a5af0", coat=0.95)
    # il calamaio che fa da vasca
    glass = flat("8ac8f8", coat=0.9)
    lathe("calamaio", [(0, 0), (1.95, 0), (2.1, 0.2), (2.0, 1.15), (1.5, 1.5), (1.45, 1.75), (1.72, 1.85), (1.72, 2.02), (1.35, 2.02), (1.3, 1.7), (0, 1.7)], glass, (0, -0.2, 0))
    lathe("inchiostro", [(0, 1.8), (1.36, 1.8), (1.36, 1.92), (0, 1.94)], blu, (0, -0.2, 0))
    lathe("livello", [(1.98, 0.25), (2.12, 0.27), (2.06, 1.0), (1.96, 1.02)], blu, (0, -0.2, 0))
    lathe("collare", [(1.44, 1.52), (1.6, 1.52), (1.6, 1.68), (1.44, 1.68)], oro(), (0, -0.2, 0))
    for a in (-128, -98, -60):
        q = math.radians(a)
        x, y = math.cos(q) * 1.62, -0.2 + math.sin(q) * 1.62
        l = 0.45 + 0.35 * (a == -98)
        tube("colata", [(x, y, 1.98, 0.17), (x * 1.04, y * 1.04, 1.7, 0.14), (x * 1.1, y * 1.12 - 0.12, 1.7 - l, 0.17)], blu)
    with posed((0, -0.05, 1.15), (0, -4, 0), 1.0):
        c = nobile("conte", "cielo", "e8304c", right=(1.55, -1.1, 2.6, "presa"), left=(-1.5, -1.0, 2.7, "punta"), legs=None, L=0.4, mouth="riso", open_=0.42, brows="su", look=(0.3, -1, 0.1), wig="lunga", baffi="su", browc="2a3ab8", monocolo=-1, hs=1.05)
        corona(c.top(0, 0.38), (0, 5, 0), 1.0)
        ermellino([(-0.85, -0.3, 1.95), (-0.45, -0.8, 1.75), (0.45, -0.8, 1.75), (0.85, -0.3, 1.95)], 0.22)
        # il ditino da cui sgorga il blu
        for z, r in ((3.35, 0.13), (3.65, 0.1)):
            ball("goccia", (-1.55, -1.2, z), r, blu)
    # la penna d'oca, alta come lui
    tube("cannuccia", [(1.0, -2.25, 2.35, 0.03), (1.5, -1.55, 3.7, 0.08), (2.0, -1.3, 6.3, 0.05)], flat(WHITE))
    for i in range(8):
        f = i / 7
        ball("barba", (1.62 + 0.42 * f, -1.42 + 0.05 * f, 4.5 + i * 0.3), (0.2 + 0.24 * math.sin(math.pi * (0.15 + 0.8 * f)), 0.08, 0.32), flat(("fffaf0", "c8d8ff")[i % 2]), (0, 14, 0))
    # le cambiali: una cascata
    for i, (x, y, z, rx, r, s) in enumerate(((-1.75, -2.3, 0.55, -20, -14, 1.25), (-0.65, -2.7, 0.35, -30, 9, 1.2), (0.55, -2.65, 0.4, -26, -7, 1.25), (1.7, -2.3, 0.55, -20, 13, 1.25), (0.85, -2.05, 2.05, -18, 8, 1.05))):
        bolletta((x, y, z), (rx, r, 0), s, ("ffe6b0", "fffaf0")[i % 2], ink="3a5af0")
        # la firma: uno svolazzo
        with posed((x, y - 0.12, z), (rx, r, 0), s):
            tube("firma", [(-0.3, -0.05, -0.42, 0.03), (-0.12, -0.05, -0.25, 0.035), (0.0, -0.05, -0.45, 0.035), (0.14, -0.05, -0.28, 0.035), (0.36, -0.05, -0.4, 0.02)], blu, seg=6)
    for x, z, r in ((-2.25, 3.0, 0.16), (2.35, 2.6, 0.13), (-2.0, 5.9, 0.12)):
        ball("schizzo", (x, -1.6, z), r, blu)
    return view((0, 0, 3.55), 54)


if __name__ == "__main__":
    k.draw_cards("NOB", globals())
