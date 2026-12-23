"""I clienti del tuo negozio e chi gioca ai tavoli (SPEC §3.7, §5.4; guida di stile §2): quattro
corporature vestite in modo diverso (`Body0` felpa, `Body1` tondo in polo a righe, `Body2` magro con
la giacca aperta, `Body3` tunica svasata) e dodici facce (`Look0`…, coi capelli in cima `Top0`… che
spariscono sotto un cappello). `Rich` è il Riccone, `Influencer` l'Influencer, ognuno con la sua faccia.
Maglia (`fabric_shop`), dettagli chiari (`fabric_shirt`) e pantaloni (`fabric_pants`) li ricolora il
gioco. I pezzi `…Far` sono la versione per la folla. Gli accessori accesi dal codice stanno a parte, in
`customer_looks.py` e `customer_bag.py`.
Le forme vengono da `people.py`; lancio: blender -b -P blender/models/customer.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mathutils import Matrix  # noqa: E402

import hair as H  # noqa: E402
import people as P  # noqa: E402
import pipeline  # noqa: E402

pipeline.empty_scene()
TOP, LIGHT, BOTTOM = "fabric_shop", "fabric_shirt", "fabric_pants"


def hem(person, z, mat, out=0.018, cols=24):
    person.add(P.wrap(person.torso, [(z - 0.022, 0, 360, 0.0), (z, 0, 360, 0.004), (z + 0.022, 0, 360, 0.0)], mat, cols, out), P.trunk)


def hoodie():
    """Felpa col cappuccio sulla schiena, il tascone e i laccetti."""
    p = P.Person("Body0", P.torso_skin(chest=1.0, belly=1.03, waist=0.98), P.head_skin(jaw=1.03))
    t = p.torso
    p.body(TOP, BOTTOM, 0.55, LIGHT)
    p.trousers(BOTTOM, 1.03, LIGHT)
    p.shoes("plastic_white", "plastic_red")
    p.long_sleeves(TOP, 1.08, LIGHT)
    p.hands()
    hem(p, 0.565, LIGHT, 0.022)
    p.add(P.wrap(t, [(0.60, -44, 44, 0.004), (0.66, -42, 42, 0.012), (0.74, -30, 30, 0.012), (0.785, -24, 24, 0.004)], TOP, 14, 0.016), P.trunk)
    p.add(P.wrap(t, [(z, -a - 1.5, -a, 0.020) for z, a in ((0.655, 42), (0.74, 30), (0.785, 24))], LIGHT, 2, 0.010), P.trunk)
    p.add(P.wrap(t, [(z, a, a + 1.5, 0.020) for z, a in ((0.655, 42), (0.74, 30), (0.785, 24))], LIGHT, 2, 0.010), P.trunk)
    # Il cappuccio giù: un collare morbido, gonfio dietro.
    fold = P.Skin([(1.08, 0.215, 0.185, 0.02, 2), (1.13, 0.215, 0.195, 0.035, 2), (1.17, 0.180, 0.175, 0.045, 2), (1.21, 0.135, 0.130, 0.035, 2)])
    p.add(P.wrap(fold, [(1.09, 16, 344, -0.030), (1.115, 13, 347, 0.0), (1.15, 11, 349, 0.004), (1.18, 12, 348, 0.002), (1.205, 15, 345, 0.0)], TOP, 26, 0.022, lined=True), "spine")
    for s in (-1, 1):
        path, ups = P.along(t, [(1.12, s * 17), (1.06, s * 12), (0.98, s * 13)], 0.014)
        p.add(P.sweep(path, 0.0065, LIGHT, 6), "spine")
        p.add(P.place(P.ball((0.011, 0.011, 0.018), (0, 0, 0), LIGHT, 8, 5), t, 0.970, s * 13, 0.016), "spine")
    # Una carta stampata sul petto.
    p.add(P.place(P.rbox((0.082, 0.010, 0.112), (0, 0, 0), 0.004, LIGHT, segments=1), t, 0.885, 0, 0.004, 12), P.trunk)
    p.add(P.place(P.rbox((0.040, 0.006, 0.040), (0, 0, 0), 0.002, TOP, segments=1), t, 0.885, 0, 0.010, 57), P.trunk)
    p.face()
    return p


def polo():
    """Il tondo: polo a righe tesa sulla pancia, cintura sotto, marsupio."""
    p = P.Person("Body1", P.torso_skin(chest=1.05, belly=1.22, waist=1.02), P.head_skin(jaw=1.14))
    t = p.torso
    p.body(TOP, BOTTOM, 0.57)
    p.trousers(BOTTOM, 1.12)
    p.shoes("wood_dark", "plastic_cream", 1.04)
    p.short_sleeves(TOP, 1.08)
    p.hands()
    for z in (0.66, 0.76, 0.86, 0.96):
        p.add(P.wrap(t, [(z - 0.022, 0, 360, -0.004), (z - 0.019, 0, 360, -0.002), (z + 0.019, 0, 360, -0.002), (z + 0.022, 0, 360, -0.004)], LIGHT, 26, 0.006), P.trunk)
    p.add(P.wrap(t, [(z, 0, 360, 0.0) for z in (0.545, 0.565, 0.585)], "wood_dark", 24, 0.020), P.trunk)
    p.add(P.place(P.rbox((0.062, 0.014, 0.050), (0, 0, 0), 0.006, "metal_brass"), t, 0.565, 0, 0.024), P.trunk)
    p.add(P.wrap(t, [(z, -5, 5, 0.004) for z in (0.985, 1.05, 1.12)], LIGHT, 3, 0.008), "spine")
    for z in (1.01, 1.06):
        p.add(P.place(P.ball((0.010, 0.006, 0.010), (0, 0, 0), "plastic_cream", 8, 5), t, z, 0, 0.013), "spine")
    p.shirt_collar(LIGHT, open_by=12)
    p.face((0.064, 0.064, 0.056))
    return p


def jacket():
    """Il magro: giacca aperta sulla maglietta, pantaloni stretti, tracolla con le carte."""
    p = P.Person("Body2", P.torso_skin(chest=0.94, belly=0.86, waist=0.92, depth=0.93), P.head_skin(jaw=0.93, width=0.95, chin=0.014))
    t = p.torso
    p.body(LIGHT, BOTTOM, 0.60)
    p.trousers(BOTTOM, 0.90)
    p.shoes("plastic_red", "plastic_cream", 0.98)
    p.long_sleeves(TOP, 1.0, TOP)
    p.hands()
    coat = P.Skin([(0.50, 0.250, 0.215, 0, 2.2), (0.60,) + t.ring(0.60)] + [r for r in t.rings if r[0] > 0.61])
    rows = [(0.515, 27), (0.60, 24), (0.70, 22), (0.80, 22), (0.90, 24), (1.00, 28), (1.08, 34), (1.14, 44)]
    p.add(P.wrap(coat, [(z, a, 360 - a, 0.010) for z, a in rows], TOP, 26, 0.014, lined=True), P.trunk)
    for s in (-1, 1):
        # Bordo chiaro lungo l'apertura, bavero, tasca.
        p.add(P.wrap(coat, [(z, s * (a - 1), s * (a + 5), 0.012) for z, a in rows], LIGHT, 2, 0.016), P.trunk)
        p.add(P.wrap(coat, [(0.62, s * 44, s * 70, 0.022), (0.72, s * 44, s * 70, 0.022)], TOP, 6, 0.010), P.trunk)
        p.add(P.wrap(coat, [(0.705, s * 43, s * 71, 0.028), (0.730, s * 43, s * 71, 0.028)], LIGHT, 6, 0.010), P.trunk)
    neck = P.Skin([(1.12, 0.165, 0.140, 0, 2), (1.16, 0.128, 0.116, 0, 2), (1.21, 0.112, 0.108, 0, 2)])
    p.add(P.wrap(neck, [(1.125, 42, 318, 0.006), (1.16, 34, 326, 0.008), (1.205, 32, 328, 0.012)], LIGHT, 20, 0.014, lined=True), "spine")
    front, ups = P.along(t, ((1.150, -74), (1.10, -46), (1.02, -26), (0.92, -2), (0.82, 28), (0.74, 62), (0.70, 92)), 0.030)
    p.add(P.strip(front, 0.040, 0.012, "wood_dark", ups), P.trunk)
    back, ups = P.along(t, ((1.150, -74), (1.13, -110), (1.04, -142), (0.92, -172), (0.80, -204), (0.71, -242), (0.70, -268)), 0.030)
    p.add(P.strip(back, 0.040, 0.012, "wood_dark", ups), P.trunk)
    p.face((0.046, 0.074, 0.046))
    return p


def tunic():
    """La tunica svasata con la cintura, collana di palline e stivaletti."""
    p = P.Person("Body3", P.torso_skin(chest=0.93, belly=0.96, waist=0.95, depth=0.96), P.head_skin(jaw=1.0, width=0.97))
    t = p.torso
    p.body(TOP, None)
    p.trousers(BOTTOM, 0.92)
    p.shoes("wood_dark", "rubber_dark")
    p.long_sleeves(LIGHT, 0.95, TOP)
    p.hands()
    flare = P.Skin([(0.43, 0.345, 0.300, 0, 2), (0.50, 0.318, 0.274, 0, 2), (0.60, 0.274, 0.235, 0, 2.1), (0.70, 0.246, 0.212, 0, 2.2), (0.78,) + t.ring(0.78), (0.86,) + t.ring(0.86)])
    p.add(P.wrap(flare, [(z, 0, 360, 0.006) for z in (0.445, 0.52, 0.60, 0.68, 0.76)], TOP, 28, lined=True), P.robe, whole=False)
    p.add(P.wrap(flare, [(z, 0, 360, 0.014) for z in (0.448, 0.480)], LIGHT, 28, 0.007), P.robe, whole=False)
    p.add(P.wrap(t, [(z, 0, 360, 0.004) for z in (0.745, 0.765, 0.790)], "wood_dark", 24, 0.022), P.trunk)
    p.add(P.place(P.ball((0.034, 0.012, 0.034), (0, 0, 0), "metal_gold", 12, 6), t, 0.767, 0, 0.026), P.trunk)
    # I pois in fondo e la collana.
    for i in range(12):
        p.add(P.place(P.ball((0.020, 0.007, 0.020), (0, 0, 0), LIGHT, 8, 4), flare, 0.565 + 0.05 * (i % 2), 30 * i + 15, 0.018), P.robe, whole=False)
    for i in range(9):
        a = -64 + 16 * i
        p.add(P.place(P.ball((0.017, 0.017, 0.017), (0, 0, 0), "plastic_glossy_yellow", 7, 5), t, 1.045 + 0.085 * (abs(a) / 64) ** 1.6, a, 0.012), "spine")
    p.shirt_collar(LIGHT, open_by=22)
    p.face((0.050, 0.060, 0.048))
    return p


def rich():
    """Il Riccone: pancione, marsina bordeaux con le code, collo di pelliccia, panciotto d'oro."""
    CLOTH, GOLD, FUR = "fabric_burgundy", "metal_gold", "fabric_cream"
    torso = P.Skin([(0.46, 0.180, 0.165, 0, 2.2), (0.52, 0.250, 0.230, -0.020, 2.2), (0.62, 0.300, 0.290, -0.055, 2.1), (0.74, 0.308, 0.305, -0.065, 2.1),
                    (0.88, 0.286, 0.270, -0.040, 2.1), (1.00, 0.262, 0.215, -0.012, 2.2), (1.08, 0.238, 0.180, 0, 2.2), (1.14, 0.176, 0.135, 0, 2.1),
                    (1.18, 0.112, 0.100, 0, 2), (1.215, 0.088, 0.086, 0, 2), (1.26, 0.084, 0.082, 0, 2)])
    p = P.Person("Rich", torso, P.head_skin(jaw=1.18, chin=0.006))
    p.body("fabric_mustard", "fabric_night", 0.54, "fabric_shirt")
    p.trousers("fabric_night", 1.08)
    p.shoes("plastic_dark", "rubber_dark", 1.05)
    p.long_sleeves(CLOTH, 1.12, GOLD)
    p.hands("fabric_shirt")
    coat = P.Skin([(0.30, 0.285, 0.265, 0.02, 2.2), (0.46, 0.305, 0.285, -0.005, 2.2)] + [r for r in torso.rings if r[0] > 0.6])
    rows = [(0.32, 118), (0.42, 98), (0.52, 66), (0.62, 48), (0.72, 40), (0.84, 36), (0.96, 34), (1.06, 36), (1.13, 44)]
    p.add(P.wrap(coat, [(z, a, 360 - a, 0.010) for z, a in rows], CLOTH, 24, 0.014, lined=True), P.trunk)
    for s in (-1, 1):
        p.add(P.wrap(coat, [(z, s * (a - 1), s * (a + 3), 0.013) for z, a in rows[1:]], GOLD, 1, 0.014), P.trunk)
    # Il collo di pelliccia, a bozzi: largo sulle spalle, si vede da lontano.
    for i in range(15):
        a = 36 + 288 * i / 14
        b = min(a, 360 - a)
        z = 1.150 - 0.085 * max(0.0, 1 - (b - 36) / 40)
        p.add(P.ball((0.066, 0.062, 0.060), torso.point(min(z, 1.13), a, 0.030) + Matrix.Translation((0, 0, max(0, z - 1.13))).translation, FUR, 8, 5), "spine")
    for z in (0.66, 0.76, 0.86):
        for s in (-1, 1):
            p.add(P.place(P.ball((0.018, 0.010, 0.018), (0, 0, 0), GOLD, 8, 5), torso, z, s * 9, 0.004), P.trunk)
    p.add(P.wrap(torso, [(z, -0.8, 0.8, 0.0) for z in P.steps(0.60, 1.0, 5)], "fabric_night", 1, 0.006), P.trunk)
    # La catena dell'orologio.
    path, ups = P.along(torso, ((0.77, 10), (0.725, 20), (0.735, 32), (0.775, 38)), 0.014, 3)
    p.add(P.sweep(path, 0.0085, GOLD, 6), P.trunk)
    p.add(P.wrap(torso, [(1.00, -9, 9, 0.002), (1.06, -20, 20, 0.002), (1.13, -34, 34, 0.002)], "fabric_shirt", 8, 0.006), "spine")
    p.shirt_collar("fabric_shirt", out=0.010)
    p.add(P.bowtie("fabric_red", -0.150, 1.135), "spine")
    p.face((0.066, 0.070, 0.058))
    # Il monocolo con la catenella.
    y = p.head.point(1.455, 22).y - 0.020
    ring = P.tube([(0, 0, z, r, r) for z, r in ((-0.006, 0.050), (-0.006, 0.062), (0.006, 0.062), (0.006, 0.050), (-0.006, 0.050))], GOLD, 20, close=False, angle=40)
    ring.data.transform(Matrix.Translation((0.080, y, 1.455)) @ Matrix.Rotation(0.21, 4, "Z") @ Matrix.Rotation(1.5708, 4, "X"))
    p.add(ring, "head")
    p.add(P.sweep([(0.136, y + 0.010, 1.44), (0.190, y + 0.050, 1.36), (0.196, y + 0.090, 1.29), (0.165, y + 0.110, 1.235)], 0.005, GOLD, 6), "head")
    p.add(H.hair_bald(p.head) + H.moustache_curl(p.head), "head")
    for s in (-1, 1):
        p.add(P.ball((0.034, 0.030, 0.056), p.head.point(1.36, s * 78, 0.004), "hair", 9, 6), "head")
    return p


def influencer():
    """L'Influencer: piumino corto a salsicciotti, pantaloni larghi, zeppe e codone altissimo."""
    PUFF, WHITE = "fabric_pink", "fabric_cream"
    p = P.Person("Influencer", P.torso_skin(chest=0.92, belly=0.84, waist=0.90, depth=0.92), P.head_skin(jaw=0.95, width=0.95, chin=0.008))
    t = p.torso
    p.body(WHITE, "fabric_petrol", 0.68)
    for s in (-1, 1):
        rings = [(s * 0.1, 0, z, k, k * 1.12) for z, k in ((0.055, 0.092), (0.07, 0.108), (0.12, 0.106), (0.19, 0.098), (0.23, 0.093), (0.26, 0.090), (0.30, 0.088), (0.38, 0.087), (0.48, 0.088), (0.56, 0.078))]
        p.add(P.tube(rings, "fabric_petrol", 16), P.legs)
    p.shoes("plastic_white", "plastic_pink", 1.02)
    p.hands()
    # Il piumino: anelli gonfi, uno sopra l'altro.
    puffs = []
    base = P.Skin([(0.70, 0.250, 0.220, 0, 2.1), (0.90, 0.262, 0.225, 0, 2.1), (1.02, 0.250, 0.205, 0, 2.1), (1.10, 0.205, 0.165, 0, 2), (1.17, 0.150, 0.135, 0, 2)])
    for lo, hi in ((0.735, 0.845), (0.845, 0.955), (0.955, 1.055), (1.055, 1.140)):
        rows = [(lo + (hi - lo) * f, 15, 345, o) for f, o in ((0, 0.0), (0.12, 0.024), (0.35, 0.040), (0.65, 0.040), (0.88, 0.024), (1, 0.0))]
        puffs.append(P.wrap(base, rows, PUFF, 24, 0.014, angle=70))
    p.add(puffs, P.trunk)
    p.add(P.wrap(base, [(0.715, 14, 346, 0.0), (0.745, 14, 346, 0.004)], WHITE, 24, 0.022), P.trunk)
    collar = P.Skin([(1.12, 0.165, 0.150, 0.01, 2), (1.17, 0.150, 0.145, 0.015, 2), (1.23, 0.160, 0.155, 0.02, 2)])
    p.add(P.wrap(collar, [(1.125, 26, 334, 0.0), (1.145, 25, 335, 0.022), (1.175, 26, 334, 0.030), (1.205, 28, 332, 0.022), (1.225, 31, 329, 0.0)], PUFF, 22, 0.014, lined=True), "spine")
    for s in (-1, 1):
        for lo, hi, r in ((0.715, 0.80, 0.066), (0.80, 0.885, 0.070), (0.885, 0.975, 0.076), (0.975, 1.065, 0.080), (1.065, 1.15, 0.066)):
            ring = [(lo + (hi - lo) * f, r * k) for f, k in ((0, 0.82), (0.15, 1.06), (0.5, 1.18), (0.85, 1.06), (1, 0.82))]
            p.add(p._tube_arm(s, ring, PUFF, 14), P.arms)
        p.add(p._tube_arm(s, [(0.692, 0.050), (0.698, 0.062), (0.718, 0.062), (0.722, 0.050)], WHITE, 12, 50), P.on_side("forearm"))
        p.add(p._tube_arm(s, [(0.66, 0.036), (0.72, 0.040)], "skin"), P.on_side("forearm"))
        p.add(P.ball((0.030, 0.010, 0.030), p.head.point(1.335, s * 88, 0.020), "metal_gold", 12, 6), "head")
    # Il cuore sulla maglietta.
    for a, roll in ((-3.5, -40), (3.5, 40)):
        p.add(P.place(P.ball((0.018, 0.008, 0.032), (0, 0, 0), PUFF, 10, 6), t, 0.93, a, 0.006, roll), "spine")
    p.face((0.044, 0.058, 0.044))
    h = p.head
    p.add(H.hair_short(h) + H.top_smooth(h), "head")
    p.add(P.sweep([(0, 0.02, 1.62), (0, 0.055, 1.70), (0, 0.12, 1.775), (0, 0.22, 1.775), (0, 0.30, 1.69), (0, 0.335, 1.56), (0, 0.325, 1.42), (0, 0.300, 1.28), (0, 0.325, 1.16), (0, 0.375, 1.09)],
                  [0.045, 0.050, 0.075, 0.092, 0.100, 0.102, 0.094, 0.080, 0.052, 0.008], "hair", 14, up=(1, 0, 0)), "head")
    p.add(P.sweep([(0, 0.030, 1.640), (0, 0.055, 1.695)], [0.066, 0.066], PUFF, 14, up=(1, 0, 0)), "head")
    for s in (-1, 1):
        p.add(P.sweep([h.point(1.555, s * 60, 0.010), h.point(1.47, s * 70, 0.020), h.point(1.38, s * 72, 0.022), h.point(1.29, s * 66, 0.018)], [0.016, 0.020, 0.018, 0.004], "hair", 8), "head")
    return p


bodies = [hoodie(), polo(), jacket(), tunic(), rich(), influencer()]
bodies[0].phone()

def bob(head):
    return H.hair_bob(head, 0.034)


# Le facce: corporatura, capelli in cima (senza cappello) e il resto. `CustomerModel.PEOPLE` è la stessa lista, coi colori.
LOOKS = [
    (0, H.top_quiff, H.hair_short),
    (1, H.top_part, H.hair_short, H.moustache_walrus),
    (2, H.top_curly, H.hair_curly, H.glasses),
    (3, H.top_fringe, bob),
    (1, None, H.hair_bald, H.beard),
    (0, H.top_smooth, H.hair_tail),
    (3, H.top_smooth, H.hair_bun, H.glasses),
    (2, H.top_spikes, H.hair_short),
    (0, H.top_curly, H.hair_curly),
    (1, H.top_fringe, bob, H.glasses),
    (3, H.top_curly, H.hair_curly),
    (2, H.top_part, H.hair_short, H.beard),
]
props = []
for i, (who, top, *pieces) in enumerate(LOOKS):
    head = bodies[who].head
    props.append((pipeline.join([obj for piece in pieces for obj in (piece(head, "fabric_shirt") if piece is H.hair_bun else piece(head))], "Look%d" % i), "head"))
    if top:
        props.append((pipeline.join(top(head), "Top%d" % i), "head"))
P.finish("customer", bodies, props, far=(1900, 370))
