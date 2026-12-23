"""Un incappucciato dell'asta illegale (SPEC §5.4): tunica scura fino a terra, mantellina e cappuccio
a punta da cui spuntano il nasone e due occhi che brillano (la faccia è quella di tutti, con la pelle
scura che le dà `HoodedModel`). Il bordo colorato del cappuccio è a parte, in `hood_rims.py`.
Le forme vengono da `people.py`; lancio: blender -b -P blender/models/hooded.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mathutils import Matrix, Vector  # noqa: E402

import people as P  # noqa: E402
import pipeline  # noqa: E402

pipeline.empty_scene()
CLOTH, TRIM, ROPE = "fabric_night", "fabric_plum", "metal_gold"

p = P.Person("Body", P.torso_skin(chest=1.02, belly=0.98), P.head_skin())
t = p.torso
p.body(CLOTH)
p.trousers(CLOTH, 0.95)
p.shoes("wood_dark", "rubber_dark")
p.hands("skin")

# La tunica: scende a campana fino ai piedi, con l'orlo e la cintura di corda.
robe = P.Skin([(0.05, 0.400, 0.370, 0.01, 2), (0.20, 0.365, 0.335, 0.005, 2), (0.42, 0.315, 0.280, 0, 2), (0.60, 0.280, 0.245, 0, 2.1), (0.72, 0.262, 0.226, 0, 2.2)] + [r for r in t.rings if r[0] > 0.8])
p.add(P.wrap(robe, [(z, 0, 360, 0.010) for z in (0.055, 0.14, 0.22, 0.30, 0.38, 0.46, 0.54, 0.62, 0.70, 0.78, 0.88)], CLOTH, 32, lined=True), P.robe, whole=False)
p.add(P.wrap(robe, [(z, 0, 360, 0.018) for z in (0.055, 0.095)], TRIM, 32, 0.008), P.robe, whole=False)
p.add(P.wrap(robe, [(0.688, 0, 360, 0.012), (0.70, 0, 360, 0.022), (0.722, 0, 360, 0.022), (0.734, 0, 360, 0.012)], ROPE, 26, 0.010), P.trunk)
for a, end in ((-7, 0.50), (6, 0.44)):
    path, _ = P.along(robe, ((0.70, a), (0.62, a - 1), (end, a + 1)), 0.030, 3)
    p.add(P.sweep(path, 0.011, ROPE, 7), "hips")
    p.add(P.ball((0.021, 0.021, 0.032), robe.point(end - 0.02, a + 1, 0.030), ROPE, 8, 6), "hips")

# Maniche larghe, a imbuto sul polso.
for s in (-1, 1):
    p.add(p._tube_arm(s, [(0.700, 0.098), (0.712, 0.106), (0.76, 0.094), (0.80, 0.086), (0.84, 0.081), (0.865, 0.079), (0.885, 0.078), (0.91, 0.078), (0.96, 0.081),
                          (1.02, 0.087), (1.07, 0.088), (1.11, 0.079), (1.14, 0.060), (1.156, 0.03)], CLOTH, 16), P.arms)
    p.add(p._tube_arm(s, [(0.697, 0.090), (0.699, 0.110), (0.722, 0.108), (0.726, 0.095)], TRIM, 16, 50), P.on_side("forearm"))
    p.add(p._tube_arm(s, [(0.66, 0.036), (0.74, 0.042)], "skin"), P.on_side("forearm"))

# La mantellina sulle spalle, chiusa dalla spilla.
cape = P.Skin([(0.90, 0.420, 0.285, 0.01, 2.1), (1.00, 0.390, 0.268, 0.01, 2.1), (1.08, 0.335, 0.238, 0.01, 2.1), (1.16, 0.240, 0.200, 0.01, 2), (1.22, 0.175, 0.170, 0.01, 2)])
p.add(P.wrap(cape, [(z, a, 360 - a, 0.0) for z, a in ((0.915, 14), (0.99, 9), (1.07, 5), (1.14, 2), (1.20, 1))], CLOTH, 30, 0.014, lined=True), "spine")
p.add(P.wrap(cape, [(z, a, 360 - a, 0.007) for z, a in ((0.915, 14.5), (0.945, 12))], TRIM, 30, 0.010), "spine")
p.add(P.place(P.ball((0.036, 0.016, 0.036), (0, 0, 0), ROPE, 12, 6), cape, 1.115, 0, 0.014), "spine")

p.face((0.058, 0.074, 0.054))
# Il cappuccio: la fodera attorno alla testa, l'apertura davanti alla faccia, poi si gonfia e finisce a punta, cadente dietro.
hood = [(0.150, 1.440, 0.210, 0.236), (0.060, 1.430, 0.236, 0.262), (-0.060, 1.418, 0.236, 0.250), (-0.150, 1.415, 0.232, 0.255), (-0.205, 1.415, 0.228, 0.252), (-0.215, 1.415, 0.244, 0.268), (-0.170, 1.420, 0.262, 0.288), (-0.080, 1.425, 0.276, 0.302), (0.040, 1.430, 0.272, 0.298),
        (0.140, 1.450, 0.232, 0.262), (0.220, 1.490, 0.168, 0.200), (0.300, 1.525, 0.104, 0.128), (0.380, 1.520, 0.058, 0.070), (0.440, 1.485, 0.026, 0.032), (0.460, 1.470, 0.006, 0.008)]
p.add(P.loft(hood, CLOTH, 28, (True, True), angle=60), "head")
P.finish("hooded", [p])
