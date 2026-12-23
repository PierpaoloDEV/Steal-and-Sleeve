"""Capelli, barba, baffi e occhiali dei personaggi, tutti del materiale `hair` (il colore è un
parametro d'istanza, come il tono della pelle). Ogni funzione vuole la testa su cui va (`people.head_skin`):
così i pezzi seguono guance e mento, si combinano tra loro e niente si buca.
"""

import math

import bmesh
from mathutils import Matrix

import people as P


def hair_short(head):
    """Corti: nuca e basette sotto il cappellino."""
    return [P.wrap(head, [(1.312, 142, 218, 0.0), (1.335, 126, 234, 0.008), (1.39, 104, 256, 0.012), (1.44, 82, 278, 0.013), (1.50, 72, 288, 0.013), (1.56, 68, 292, 0.010)],
                   "hair", 22, 0.012)]


def hair_curly(head):
    """Ricci a palline che escono dai lati."""
    out = hair_short(head)
    for z, a, r in ((1.53, 78, .042), (1.49, 92, .05), (1.44, 106, .048), (1.52, 112, .052), (1.46, 130, .055), (1.39, 128, .045),
                    (1.52, 142, .055), (1.42, 154, .055), (1.49, 166, .055), (1.37, 166, .042)):
        for s in (-1, 1):
            out.append(P.ball((r, r, r), head.point(z, s * a, 0.012), "hair", 7, 5))
    return out


def hair_bun(head, tie="fabric_shop"):
    """Raccolti in uno chignon, con due ciuffi davanti alle orecchie."""
    out = hair_short(head)
    out.append(P.ball((0.085, 0.075, 0.08), (0, 0.262, 1.45), "hair", 12, 8))
    out.append(P.tube([(0, 0.0, z, r, r) for z, r in ((-0.012, 0.042), (-0.008, 0.052), (0.008, 0.052), (0.012, 0.042))], tie, 18))
    out[-1].data.transform(Matrix.Translation((0, 0.205, 1.45)) @ Matrix.Rotation(math.radians(90), 4, "X"))
    for s in (-1, 1):
        out.append(P.ball((0.016, 0.022, 0.062), head.point(1.475, s * 72, 0.008), "hair", 12, 8, rot=(6, 0, 0)))
    return out


def hair_bob(head, wide=0.0):
    """A caschetto fino al collo; `wide` lo allarga ai lati, per coprire le orecchie."""
    fall = P.Skin([(1.20, 0.205, 0.180, 0.03, 2.2), (1.26, 0.236 + wide * 0.6, 0.206, 0.02, 2.2), (1.34, 0.244 + wide, 0.214, 0.012, 2.1),
                   (1.44, 0.232 + wide, 0.212, 0.006, 2), (1.56, 0.186, 0.172, 0, 2)])
    rows = [(1.215, 86, 274, 0.0), (1.25, 78, 282, 0.004), (1.32, 73, 287, 0.004), (1.40, 70, 290, 0.003), (1.48, 67, 293, 0.002), (1.56, 64, 296, 0)]
    return [P.wrap(fall, rows, "hair", 26, 0.026, lined=True)]


def hair_bald(head):
    """La corona di chi è quasi calvo: solo ai lati e sulla nuca."""
    return [P.wrap(head, [(1.340, 120, 240, -0.012), (1.365, 106, 254, 0.006), (1.42, 98, 262, 0.012), (1.47, 98, 262, 0.012), (1.515, 104, 256, -0.013)], "hair", 24, 0.014)]


def _wings(head, points, sizes):
    """Due baffi a specchio: punti (x, quota, distanza dalla pelle), raggi (spessore, altezza)."""
    out = []
    for s in (-1, 1):
        path = []
        for x, z, off in points:
            front = head.point(z, math.degrees(math.asin(min(0.9, x / 0.21))))
            path.append((s * x, front.y - off, z))
        out.append(P.sweep(path, sizes, "hair", 10))
    return out


def moustache_walrus(head):
    """Folti e all'ingiù, che lasciano vedere la bocca."""
    return _wings(head, [(-0.004, 1.322, 0.014), (0.014, 1.323, 0.018), (0.036, 1.321, 0.018), (0.060, 1.314, 0.016), (0.080, 1.302, 0.012), (0.094, 1.286, 0.008)],
                  [(0.012, 0.012), (0.018, 0.019), (0.020, 0.022), (0.018, 0.020), (0.013, 0.014), (0.004, 0.004)])


def moustache_curl(head):
    """Sottili con le punte all'insù."""
    return _wings(head, [(-0.003, 1.318, 0.010), (0.014, 1.317, 0.012), (0.034, 1.311, 0.012), (0.056, 1.308, 0.011), (0.076, 1.313, 0.010), (0.090, 1.327, 0.009), (0.090, 1.341, 0.009)],
                  [(0.008, 0.007), (0.011, 0.012), (0.012, 0.013), (0.010, 0.011), (0.008, 0.008), (0.006, 0.006), (0.003, 0.003)])


def moustache_pencil(head):
    """Una riga sottile, da venditore."""
    return _wings(head, [(0.003, 1.312, 0.004), (0.020, 1.313, 0.005), (0.042, 1.308, 0.005), (0.060, 1.300, 0.004)],
                  [(0.004, 0.004), (0.006, 0.006), (0.006, 0.006), (0.002, 0.002)])


def beard(head):
    """La barba lungo la mascella, fino alle basette: la bocca resta libera."""
    rows = [(1.216, 0, 0.0), (1.232, 0, 0.014), (1.250, 0, 0.018), (1.264, 0, 0.012), (1.278, 26, 0.012), (1.300, 40, 0.012),
            (1.335, 52, 0.010), (1.380, 63, 0.008), (1.430, 72, 0.006), (1.480, 76, 0.004)]
    return [P.wrap(head, [(z, s * a, s * 90, off) for z, a, off in rows], "hair", 12, 0.012) for s in (-1, 1)]


def glasses(head):
    """Occhiali tondi e spessi, posati sul nasone."""
    out = []
    for s in (-1, 1):
        y = head.point(1.455, 22).y - 0.022
        ring = P.tube([(0, 0, z, r, r) for z, r in ((-0.005, 0.048), (-0.005, 0.057), (0.005, 0.057), (0.005, 0.048), (-0.005, 0.048))],
                      "plastic_dark", 20, close=False, angle=40)
        ring.data.transform(Matrix.Translation((s * 0.078, y, 1.455)) @ Matrix.Rotation(math.radians(s * 12), 4, "Z") @ Matrix.Rotation(math.radians(90), 4, "X"))
        out.append(ring)
        side = head.point(1.46, s * 86, 0.012)
        out.append(P.strip([(s * 0.132, y + 0.012, 1.458), (s * 0.195, y + 0.075, 1.459), side],
                           0.012, 0.007, "plastic_dark", (0, 0, 1)))
    out.append(P.strip([(-0.024, y - 0.004, 1.462), (0, y - 0.01, 1.466), (0.024, y - 0.004, 1.462)], 0.012, 0.007, "plastic_dark", (0, 0, 1)))
    return out


# --- Sopra la testa: per chi va in giro senza cappello. Vanno insieme ai capelli ai lati qui sopra. ---

def _crown(line, puff, seg=26, rows=7, thick=0.014):
    """La calotta dei capelli: `line(gradi)` è l'elevazione dell'attaccatura (0 davanti, ±180 dietro),
    `puff(gradi, quanto in cima)` di quanto si gonfia."""
    bm = bmesh.new()

    def at(a, e, off):
        sa, ca, se, ce = math.sin(math.radians(a)), math.cos(math.radians(a)), math.sin(math.radians(e)), math.cos(math.radians(e))
        return bm.verts.new((sa * ce * (0.222 + off), -ca * ce * (0.203 + off), 1.42 + se * (0.21 + off)))

    angles = [-180 + 360 * i / seg for i in range(seg)]
    grid = [[at(a, line(a), -0.012) for a in angles]]
    for k in range(rows):
        f = k / rows
        grid.append([at(a, line(a) + (90 - line(a)) * f, thick * (0.75 if k == 0 else 1.0) + puff(a, f)) for a in angles])
    P._bridge(bm, grid, True)
    peak = bm.verts.new((0, 0, 1.63 + thick + puff(0, 1.0)))
    for i in range(seg):
        bm.faces.new((grid[-1][i], grid[-1][(i + 1) % seg], peak))
    return P._object("crown", bm, "hair", 60)


def _line(front, side=16.0, back=-4.0):
    """L'attaccatura: alta sulla fronte, bassa alle tempie e sulla nuca."""
    def at(a):
        a = abs(a)
        if a < 58:
            return front
        if a < 82:
            return front + (side - front) * (a - 58) / 24
        return side + (back - side) * min(1.0, (a - 82) / 60)
    return at


def _bump(x, middle, width):
    return math.exp(-((x - middle) / width) ** 2)


def top_part(head):
    """Corti con la riga da una parte."""
    return [_crown(_line(43), lambda a, f: 0.022 * _bump(a, -35, 60) * (0.4 + f * (1 - f) * 3) - 0.012 * _bump(a, 38, 14) * f * (1 - f) * 4)]


def top_quiff(head):
    """Il ciuffo alzato sulla fronte."""
    return [_crown(_line(45), lambda a, f: 0.062 * _bump(a, 0, 52) * _bump(f, 0.36, 0.34) + 0.008 * f, 28, 9)]


def top_smooth(head):
    """Lisci e tirati, con la riga in mezzo."""
    return [_crown(_line(47), lambda a, f: 0.010 * f * (1 - f) * 4 * (1 - _bump(a, 0, 16)))]


def top_fringe(head):
    """La frangia dritta sopra le sopracciglia."""
    return [_crown(_line(35), lambda a, f: 0.012 * _bump(f, 0.05, 0.25) + 0.012 * f * (1 - f) * 4)]


def top_curly(head):
    """Ricci a palline su tutta la testa."""
    out = [_crown(_line(44), lambda a, f: 0.0)]
    for e, n, r in ((40, 9, 0.060), (62, 7, 0.064), (86, 1, 0.074)):
        for i in range(n):
            a = -80 + 160 * i / (n - 1) if e == 40 else 360 * i / n
            sa, ca, se, ce = math.sin(math.radians(a)), math.cos(math.radians(a)), math.sin(math.radians(e)), math.cos(math.radians(e))
            k = r * (0.94 + 0.12 * ((i * 7) % 3) / 2)
            out.append(P.ball((k, k, k), (sa * ce * 0.225, -ca * ce * 0.206, 1.42 + se * 0.215), "hair", 7, 5))
    return out


def top_spikes(head):
    """Le punte col gel."""
    out = [_crown(_line(44), lambda a, f: 0.004)]
    for x, y, lean, size in ((0, -0.13, 30, 1.0), (-0.09, -0.10, 26, 0.9), (0.09, -0.10, 26, 0.9), (-0.05, -0.04, 12, 1.05), (0.05, -0.04, 12, 1.05),
                             (-0.12, 0.0, 0, 0.85), (0.12, 0.0, 0, 0.85), (0, 0.04, -8, 1.0), (-0.07, 0.10, -24, 0.9), (0.07, 0.10, -24, 0.9)):
        z = 1.42 + 0.21 * math.sqrt(max(0.0, 1 - (x / 0.222) ** 2 - (y / 0.203) ** 2))
        spike = P.tube([(0, 0, h, r, r) for h, r in ((-0.03, 0.048), (0.02, 0.042), (0.06, 0.024), (0.092, 0.004))], "hair", 8)
        spike.data.transform(Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(lean), 4, "X")
                             @ Matrix.Rotation(x * 3.2, 4, "Y") @ Matrix.Scale(size, 4))
        out.append(spike)
    return out


def hair_tail(head, tie="fabric_cream"):
    """La coda di cavallo, bassa: sta bene anche col cappello."""
    out = hair_short(head)
    out.append(P.sweep([(0, 0.185, 1.47), (0, 0.255, 1.485), (0, 0.305, 1.44), (0, 0.315, 1.36), (0, 0.300, 1.28), (0, 0.315, 1.21)],
                       [0.030, 0.050, 0.062, 0.058, 0.042, 0.008], "hair", 12, up=(1, 0, 0)))
    out.append(P.sweep([(0, 0.205, 1.476), (0, 0.232, 1.482)], 0.047, tie, 12, up=(1, 0, 0)))
    for s in (-1, 1):
        out.append(P.ball((0.016, 0.022, 0.062), head.point(1.475, s * 72, 0.008), "hair", 10, 6, rot=(6, 0, 0)))
    return out
