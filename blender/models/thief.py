"""La Banda di ladri (SPEC §3.8 C, guida di stile §2): più bassi e magri di tutti, maglia a righe,
bandana sulla bocca e sacco in spalla. `Body` è un ladro qualunque, con tre teste (`Look0` berretto di
lana, `Look1` coppola, `Look2` passamontagna arrotolato e coda); `Boss` è il Capobanda, con cappello a tesa larga,
cappotto lungo col bavero alzato e la mini-granata alla cintura.
Le forme vengono da `people.py`; lancio: blender -b -P blender/models/thief.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mathutils import Matrix  # noqa: E402

import hair as H  # noqa: E402
import people as P  # noqa: E402
import pipeline  # noqa: E402

pipeline.empty_scene()
NIGHT, STRIPE, RED, SACK = "fabric_night", "fabric_cream", "fabric_red", "thatch_straw"
# Un ladro è alto 9 decimi di un commesso.
SCALE = P.SCALE * 0.9


def bandana(person, mat):
    """Il fazzoletto dal naso al petto, annodato dietro: la punta scende sul davanti."""
    h = person.head
    person.add(P.wrap(h, [(z, 0, 360, off) for z, off in ((1.235, 0.012), (1.27, 0.014), (1.31, 0.012), (1.338, 0.008))], mat, 24, 0.009), "head")
    drop = P.Skin([(1.06, 0.150, 0.215, 0.0, 2), (1.14, 0.165, 0.205, 0, 2), (1.20, 0.160, 0.185, 0, 2), (1.25, 0.168, 0.165, 0, 2)])
    person.add(P.wrap(drop, [(z, -a, a, 0.0) for z, a in ((1.075, 3), (1.12, 24), (1.17, 46), (1.225, 62), (1.245, 64))], mat, 10, 0.010, lined=True), "head")
    for roll in (-35, 35):
        knot = P.ball((0.020, 0.014, 0.060), (0, 0, 0), mat, 8, 6)
        knot.data.transform(Matrix.Translation((0, 0, -0.045)))
        person.add(P.place(knot, h, 1.31, 180, 0.026, roll), "head")


def sack(person):
    """Il sacco della refurtiva in spalla, legato in cima, con una bustina che spunta."""
    bag = P.Skin([(0.60, 0.090, 0.075, 0.300, 2), (0.64, 0.170, 0.135, 0.310, 2), (0.76, 0.215, 0.165, 0.335, 2), (0.90, 0.190, 0.150, 0.325, 2),
                  (1.00, 0.110, 0.095, 0.290, 2), (1.05, 0.050, 0.050, 0.265, 2), (1.10, 0.085, 0.070, 0.265, 2), (1.12, 0.080, 0.065, 0.265, 2)])
    person.add(P.solid(bag, [0.60, 0.62, 0.65, 0.70, 0.76, 0.82, 0.88, 0.94, 1.00, 1.04, 1.055, 1.08, 1.10, 1.12], SACK, 18), "spine")
    person.add(P.wrap(bag, [(1.035, 0, 360, 0.002), (1.055, 0, 360, 0.002)], "wood_dark", 14, 0.012), "spine")
    person.add(P.place(P.rbox((0.105, 0.010, 0.105), (0, 0, 0), 0.004, "wood_light", segments=1), bag, 0.80, 160, -0.002, 9), "spine")
    person.add(P.rbox((0.070, 0.010, 0.10), (0.015, 0.265, 1.145), 0.004, "pack_blue", rot=(0, 14, 0)), "spine")
    path, ups = P.along(person.torso, ((1.10, 150), (1.150, 104), (1.150, 74), (1.10, 44), (1.02, 20), (0.92, -8), (0.82, -40), (0.75, -76), (0.73, -112), (0.76, -146)), 0.014)
    person.add(P.strip(path, 0.034, 0.012, "wood_dark", ups), P.trunk)


def member():
    p = P.Person("Body", P.torso_skin(chest=0.88, belly=0.80, waist=0.84, depth=0.88), P.head_skin(jaw=0.94, width=0.94, chin=0.010))
    t = p.torso
    p.body(NIGHT, NIGHT)
    p.trousers("fabric_plum", 0.84)
    p.shoes("rubber_dark", "plastic_dark", 0.96)
    p.long_sleeves(NIGHT, 0.88)
    p.hands("fabric_plum")
    for z in (0.70, 0.785, 0.87, 0.955, 1.04):
        p.add(P.wrap(t, [(z - 0.021, 0, 360, -0.004), (z - 0.018, 0, 360, -0.002), (z + 0.018, 0, 360, -0.002), (z + 0.021, 0, 360, -0.004)], STRIPE, 20, 0.006), P.trunk)
    for s in (-1, 1):
        for z, r in ((0.79, 0.0575), (0.93, 0.0685), (1.01, 0.0760)):
            p.add(p._tube_arm(s, [(z - 0.022, r - 0.012), (z - 0.018, r + 0.002), (z + 0.018, r + 0.005), (z + 0.022, r - 0.010)], STRIPE, 14, 50),
                  P.on_side("forearm" if z < 0.88 else "upper_arm"))
    p.add(P.wrap(t, [(z, 0, 360, 0.0) for z in (0.575, 0.60, 0.625)], "wood_dark", 22, 0.018), P.trunk)
    p.add(P.place(P.rbox((0.056, 0.014, 0.046), (0, 0, 0), 0.006, "metal_steel"), t, 0.60, 0, 0.022), P.trunk)
    # Il grimaldello e la torcia alla cintura.
    p.add(P.place(P.rbox((0.036, 0.030, 0.13), (0, 0, 0), 0.010, "plastic_glossy_yellow"), t, 0.575, 52, 0.034, 6), P.trunk)
    p.face((0.050, 0.074, 0.048))
    bandana(p, RED)
    sack(p)
    return p


def boss():
    COAT = "fabric_plum"
    p = P.Person("Boss", P.torso_skin(chest=0.95, belly=0.84, waist=0.88, depth=0.90), P.head_skin(jaw=0.98, width=0.96, chin=0.016))
    t = p.torso
    p.body(NIGHT, NIGHT)
    p.trousers(NIGHT, 0.86)
    p.shoes("plastic_dark", "rubber_dark", 0.98)
    p.long_sleeves(COAT, 1.0, NIGHT)
    p.hands("rubber_dark")
    coat = P.Skin([(0.20, 0.330, 0.300, 0.01, 2), (0.36, 0.300, 0.265, 0.005, 2), (0.52, 0.262, 0.225, 0, 2.1), (0.64, 0.232, 0.200, 0, 2.2), (0.74,) + t.ring(0.74)] + [r for r in t.rings if r[0] > 0.8])
    p.add(P.wrap(coat, [(z, a, 360 - a, 0.010) for z, a in ((0.205, 34), (0.30, 28), (0.40, 20), (0.52, 10), (0.62, 3), (0.70, 2), (0.76, 4))], COAT, 28, lined=True), P.robe, whole=False)
    p.add(P.wrap(coat, [(z, a, 360 - a, 0.010) for z, a in ((0.74, 3), (0.84, 9), (0.94, 16), (1.04, 25), (1.13, 38))], COAT, 26), P.trunk)
    for s in (-1, 1):
        p.add(P.wrap(t, [(0.80, s * 5, s * 9, 0.020), (0.90, s * 12, s * 30, 0.022), (0.98, s * 18, s * 44, 0.022), (1.00, s * 20, s * 34, 0.022), (1.08, s * 28, s * 48, 0.022), (1.14, s * 40, s * 62, 0.020)], NIGHT, 5, 0.012), P.trunk)
    # Il bavero alzato fin dietro le orecchie.
    collar = P.Skin([(1.11, 0.185, 0.155, 0.01, 2), (1.20, 0.200, 0.185, 0.035, 2), (1.32, 0.262, 0.245, 0.050, 2)])
    p.add(P.wrap(collar, [(1.115, 40, 320, 0.0), (1.16, 46, 314, 0.0), (1.22, 58, 302, 0.0), (1.28, 76, 284, 0.0), (1.315, 98, 262, 0.0)], COAT, 24, 0.014, lined=True), "spine")
    p.add(P.wrap(t, [(z, 0, 360, 0.032) for z in (0.700, 0.735, 0.775)], "wood_dark", 28, 0.018, root=0.030), P.trunk)
    p.add(P.place(P.rbox((0.078, 0.016, 0.066), (0, 0, 0), 0.007, "metal_gold"), t, 0.737, 0, 0.054), P.trunk)
    # La mini-granata risucchiatutto alla cintura e la catena d'oro.
    grenade = [P.ball((0.050, 0.050, 0.056), (0, 0, 0), "plastic_green", 12, 8), P.rbox((0.034, 0.034, 0.030), (0, 0, 0.060), 0.007, "metal_steel"),
               P.rbox((0.016, 0.018, 0.075), (0.028, 0, 0.040), 0.005, "metal_steel", rot=(0, -14, 0)), P.tube([(0, 0, z, r, r) for z, r in ((-0.010, 0.045), (-0.010, 0.054), (0.010, 0.054), (0.010, 0.045))], "plastic_glossy_yellow", 12, close=False, angle=40)]
    p.add([P.place(o, t, 0.680, 48, 0.085) for o in grenade], P.trunk)
    path, ups = P.along(t, ((1.12, -34), (1.03, -18), (0.985, 0), (1.03, 18), (1.12, 34)), 0.016, 3)
    p.add(P.sweep(path, 0.0105, "metal_gold", 7), "spine")
    p.add(P.place(P.ball((0.028, 0.010, 0.028), (0, 0, 0), "metal_gold", 12, 6), t, 0.965, 0, 0.018), "spine")
    p.face((0.056, 0.082, 0.052))
    p.add(H.hair_short(p.head) + H.moustache_curl(p.head), "head")
    # Il cappello a tesa larga, calato davanti.
    crown = P.Skin([(1.545, 0.216, 0.202, 0, 2), (1.62, 0.208, 0.196, 0, 2), (1.70, 0.186, 0.178, 0, 2), (1.745, 0.150, 0.144, 0, 2), (1.757, 0.02, 0.02, 0, 2)])
    top = P.solid(crown, [1.545, 1.58, 1.62, 1.66, 1.70, 1.728, 1.746, 1.753, 1.757], NIGHT, 28)
    for v in top.data.vertices:
        if v.co.z > 1.66:
            v.co.z -= 0.045 * min(1.0, (v.co.z - 1.66) / 0.08) * max(0.0, 1 - (v.co.x / 0.09) ** 2)
    hat = [top, P.brim(NIGHT, 1.545, (0.202, 0.188), 0.165, 0.030, 0.050), P.wrap(crown, [(1.565, 0, 360, 0.0), (1.612, 0, 360, 0.0)], RED, 28, 0.011)]
    p.add(P.tilt(hat, 2, (0, 0, 1.55)), "head")
    return p


def beanie(h):
    wool = P.Skin([(1.50, 0.240, 0.224, 0.006, 2), (1.58, 0.238, 0.222, 0.008, 2), (1.645, 0.196, 0.186, 0.014, 2), (1.69, 0.110, 0.106, 0.022, 2), (1.70, 0.01, 0.01, 0.022, 2)])
    return P.tilt([P.solid(wool, [1.51, 1.55, 1.59, 1.625, 1.655, 1.68, 1.695, 1.70], "fabric_plum", 22),
                   P.wrap(wool, [(1.505, 0, 360, 0.0), (1.52, 0, 360, 0.008), (1.55, 0, 360, 0.008), (1.565, 0, 360, 0.0)], NIGHT, 22, 0.016)], -5, (0, 0, 1.53)) + H.hair_short(h)


def flat_cap(h):
    puff = P.Skin([(1.535, 0.222, 0.206, 0, 2), (1.565, 0.250, 0.238, -0.010, 2), (1.60, 0.252, 0.244, -0.016, 2), (1.640, 0.205, 0.205, -0.006, 2), (1.662, 0.110, 0.110, 0.0, 2), (1.666, 0.01, 0.01, 0, 2)])
    return P.tilt([P.solid(puff, [1.535, 1.55, 1.565, 1.585, 1.605, 1.625, 1.645, 1.660, 1.666], "wood_dark", 20), P.visor("wood_dark", 1.540, 0.222, 0.208, 0.115, drop=0.030),
                   P.ball((0.018, 0.018, 0.011), (0, 0, 1.667), "wood_dark", 8, 5)], -3, (0, 0, 1.55)) + H.hair_curly(h)


def rolled(h):
    wool = P.Skin([(1.52, 0.236, 0.220, 0.004, 2), (1.59, 0.228, 0.214, 0.006, 2), (1.645, 0.170, 0.160, 0.008, 2), (1.668, 0.08, 0.08, 0.01, 2), (1.672, 0.01, 0.01, 0.01, 2)])
    return [P.solid(wool, [1.52, 1.555, 1.59, 1.62, 1.645, 1.660, 1.672], NIGHT, 22), P.wrap(wool, [(1.505, 0, 360, 0.0), (1.52, 0, 360, 0.018), (1.545, 0, 360, 0.018), (1.56, 0, 360, 0.0)], NIGHT, 22, 0.014),
            P.wrap(wool, [(1.575, 0, 360, 0.0), (1.600, 0, 360, 0.0)], RED, 22, 0.007)] + H.hair_tail(h, RED)


one, chief = member(), boss()
one.phone()
props = [(pipeline.join(make(one.head), "Look%d" % i), "head") for i, make in enumerate((beanie, flat_cap, rolled))]
P.finish("thief", [one, chief], props, scale=SCALE)
