"""I commessi dei negozi (guida di stile §2): tre corporature (`Body0` media, `Body1` tonda,
`Body2` magra) sullo stesso scheletro, più dodici facce (`Look0`…: capelli, baffi, barbe, occhiali). In
Godot `ClerkModel` accende una faccia e il suo corpo, così sei negozi non hanno lo stesso uomo
dentro. Grembiule e cappellino sono del colore del negozio (`fabric_shop`).
Le forme vengono da `people.py`; lancio: blender -b -P blender/models/clerk.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mathutils import Matrix  # noqa: E402

import hair as H  # noqa: E402
import people as P  # noqa: E402
import pipeline  # noqa: E402

pipeline.empty_scene()
SHOP, TRIM = "fabric_shop", "fabric_cream"


def apron(person):
    """Pettorina, gonna a campana, cintura annodata dietro, bretelle, tasca con le bustine."""
    t = person.torso
    # La gonna scende sotto il busto: la sua superficie si allarga invece di chiudersi.
    r = t.ring(0.62)
    skirt = P.Skin([(0.40, r[0] * 1.10, r[1] * 1.12, r[2], 2.2), (0.50, r[0] * 1.06, r[1] * 1.07, r[2], 2.2),
                    (0.62,) + r, (0.74,) + t.ring(0.74), (0.84,) + t.ring(0.84)])
    rows = [(z, -116, 116, 0.014) for z in P.steps(0.41, 0.82, 5)]
    person.add(P.wrap(skirt, rows, SHOP, 22, lined=True), P.trunk)
    person.add(P.wrap(skirt, [(z, -116.5, 116.5, 0.022) for z in (0.425, 0.45)], TRIM, 22, 0.007, root=0.005), P.trunk)
    bib = [(z, -a, a, 0.014) for z, a in ((0.82, 62), (0.86, 50), (0.90, 44), (0.95, 41), (1.0, 40), (1.045, 41))]
    person.add(P.wrap(t, bib, SHOP, 10), P.trunk)
    person.add(P.wrap(t, [(1.02, -41, 41, 0.022), (1.043, -41.5, 41.5, 0.022)], TRIM, 10, 0.007), P.trunk)
    person.add(P.wrap(t, [(z, 0, 360, 0.002) for z in (0.80, 0.82, 0.845)], SHOP, 24, 0.032), P.trunk)
    # Il fiocco dietro.
    for s in (-1, 1):
        for size, roll in (((0.05, 0.016, 0.028), 24), ((0.018, 0.010, 0.062), -14)):
            shift = (s * 0.045, 0, 0.012) if size[0] > 0.03 else (s * 0.026, 0, -0.062)
            loop = P.ball(size, (0, 0, 0), SHOP, 8, 5, rot=(0, -s * roll, 0))
            loop.data.transform(Matrix.Translation(shift))
            person.add(P.place(loop, t, 0.825, 180, 0.042), P.trunk)
    # Le bretelle: dalla pettorina, sopra le spalle, fino alla cintura dietro.
    for s in (-1, 1):
        path = [(1.03, 32), (1.07, 36), (1.105, 44), (1.135, 58), (1.15, 82), (1.14, 112), (1.11, 134), (1.06, 148),
                (1.0, 156), (0.92, 163), (0.84, 168)]
        points, ups = P.along(t, [(z, s * a) for z, a in path], 0.012, 1)
        person.add(P.strip(points, 0.045, 0.012, SHOP, ups), "spine")
        button = P.ball((0.015, 0.008, 0.015), (0, 0, 0), "metal_brass", 8, 6)
        person.add(P.place(button, t, 1.028, s * 32, 0.034), "spine")
    # La tasca con tre bustine che spuntano: lavora in un negozio di carte.
    person.add(P.wrap(skirt, [(z, -34, 34, 0.030) for z in (0.55, 0.60, 0.65, 0.68)], SHOP, 8, 0.010, root=0.012), P.trunk)
    person.add(P.wrap(skirt, [(0.675, -34.5, 34.5, 0.036), (0.695, -34.5, 34.5, 0.036)], TRIM, 8, 0.008, root=0.016), P.trunk)
    for a, roll, mat in ((-17, -6, "pack_blue"), (0, 3, "plastic_red"), (16, 8, "plastic_orange")):
        pack = P.rbox((0.058, 0.008, 0.10), (0, 0, 0), 0.004, mat, segments=1)
        person.add(P.place(pack, skirt, 0.70, a, 0.030, roll), P.trunk)
    # La targhetta col nome.
    person.add(P.place(P.rbox((0.078, 0.014, 0.036), (0, 0, 0), 0.006, "plastic_glossy_yellow"), t, 0.95, 24, 0.033), "spine")
    person.add(P.place(P.rbox((0.058, 0.004, 0.012), (0, 0, 0), 0.001, "plastic_dark", segments=1), t, 0.95, 24, 0.041), "spine")


def cap():
    """Il cappellino morbido con la visiera, uguale per tutti, inclinato un poco indietro."""
    band = P.wrap(P.Skin([(1.50, 0.205, 0.189, 0, 2), (1.60, 0.205, 0.189, 0, 2)]),
                  [(1.535, 0, 360, 0), (1.555, 0, 360, 0.002), (1.572, 0, 360, 0)], TRIM, 22, 0.014)
    puff = P.Skin([(1.565, 0.206, 0.190, 0, 2), (1.58, 0.226, 0.210, 0.002, 2), (1.605, 0.238, 0.222, 0.004, 2),
                   (1.632, 0.222, 0.208, 0.006, 2), (1.655, 0.170, 0.160, 0.008, 2), (1.670, 0.090, 0.085, 0.01, 2), (1.674, 0.02, 0.02, 0.01, 2)])
    dome = P.solid(puff, [1.565, 1.58, 1.592, 1.605, 1.62, 1.632, 1.645, 1.658, 1.670, 1.674], SHOP, 26)
    objs = [band, dome, P.ball((0.024, 0.024, 0.014), (0, 0.01, 1.678), SHOP, 8, 5),
            P.visor(SHOP, 1.548, 0.208, 0.196, 0.125)]
    badge = P.rbox((0.044, 0.010, 0.056), (0, -0.215, 1.600), 0.004, "plastic_cream", rot=(-14, 0, 0))
    gem = P.rbox((0.019, 0.006, 0.019), (0, -0.221, 1.600), 0.002, "plastic_red", segments=1, rot=(-14, 45, 0))
    P.tilt(objs + [badge, gem], -4, (0, 0, 1.55))
    return objs + [badge, gem]


# --- Le tre corporature -------------------------------------------------------------------------

def body(name, torso, head, sleeves=1.0, trousers=1.0, nose=(0.055, 0.06, 0.05)):
    person = P.Person(name, torso, head)
    person.body("fabric_shirt", "fabric_pants", 0.60)
    person.trousers("fabric_pants", trousers)
    person.shoes()
    person.short_sleeves("fabric_shirt", sleeves)
    person.hands()
    person.shirt_collar("fabric_shirt")
    apron(person)
    person.face(nose)
    return person


bodies = [
    body("Body0", P.torso_skin(), P.head_skin(jaw=1.04)),
    body("Body1", P.torso_skin(chest=1.05, belly=1.17), P.head_skin(jaw=1.13), 1.05, 1.08, (0.062, 0.062, 0.054)),
    body("Body2", P.torso_skin(chest=0.94, belly=0.88, waist=0.94, depth=0.93), P.head_skin(jaw=0.93, width=0.96, chin=0.012), 0.92, 0.9, (0.046, 0.074, 0.046)),
]
bodies[0].phone()

# Le facce: chi è, su quale corporatura. `ClerkModel.LOOKS` è la stessa lista, coi colori.
LOOKS = [
    (0, H.hair_short, H.moustache_walrus),
    (2, H.hair_bun, H.glasses),
    (1, H.hair_bald, H.beard, H.moustache_walrus),
    (0, H.hair_bob),
    (2, H.hair_short, H.moustache_curl),
    (1, H.hair_curly),
    (0, H.hair_short, H.beard, H.glasses),
    (2, H.hair_curly),
    (1, H.hair_short, H.moustache_curl),
    (0, H.hair_bun),
    (2, H.hair_bald, H.glasses, H.moustache_walrus),
    (1, H.hair_bob, H.glasses),
]
props = [(pipeline.join(cap(), "Cap"), "head"), (pipeline.join(P.bowtie("plastic_orange", -0.128, 1.150), "Bowtie"), "spine")]
for i, (who, *pieces) in enumerate(LOOKS):
    objs = [obj for piece in pieces for obj in piece(bodies[who].head)]
    props.append((pipeline.join(objs, "Look%d" % i), "head"))
P.finish("clerk", bodies, props)
