"""Il ladro che sei tu, visto da fuori: c'è solo nelle Polaroid (SPEC §2.3). Felpa petrolio col cappuccio,
berretto di lana senape, guanti senza dita e marsupio con le bustine appena prese.
Le forme vengono da `people.py`; lancio: blender -b -P blender/models/player.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import hair as H  # noqa: E402
import people as P  # noqa: E402
import pipeline  # noqa: E402

pipeline.empty_scene()
HOODIE, WOOL, CREAM, DARK = "fabric_petrol", "fabric_mustard", "fabric_cream", "fabric_pants"

p = P.Person("Body", P.torso_skin(chest=0.98, belly=0.95, waist=0.95), P.head_skin(jaw=1.0, width=0.98))
t = p.torso
p.body(HOODIE, DARK, 0.55, CREAM)
p.trousers(DARK, 0.98, DARK)
p.shoes("plastic_orange", "plastic_cream")
p.long_sleeves(HOODIE, 1.05, WOOL)
p.hands()
for s in (-1, 1):
    # I guanti senza dita: la pelle spunta sotto.
    p.add(P.ball((0.0535, 0.0715, 0.052), (s * 0.348, -0.008, 0.668), "rubber_dark", 12, 7), P.on_side("hand"))
    # Le strisce sulle maniche.
    p.add(p._tube_arm(s, [(0.955, 0.070), (0.957, 0.0865), (0.990, 0.0895), (0.992, 0.072)], WOOL, 14, 50), P.on_side("upper_arm"))
p.add(P.wrap(t, [(0.545, 0, 360, 0.0), (0.568, 0, 360, 0.004), (0.590, 0, 360, 0.0)], WOOL, 24, 0.020), P.trunk)
p.add(P.wrap(t, [(z, -1.6, 1.6, 0.002) for z in P.steps(0.60, 1.12, 8)], "metal_steel", 1, 0.010), P.trunk)
fold = P.Skin([(1.08, 0.215, 0.185, 0.02, 2), (1.13, 0.215, 0.195, 0.035, 2), (1.17, 0.180, 0.175, 0.045, 2), (1.21, 0.135, 0.130, 0.035, 2)])
p.add(P.wrap(fold, [(1.09, 16, 344, -0.030), (1.115, 13, 347, 0.0), (1.15, 11, 349, 0.004), (1.18, 12, 348, 0.002), (1.205, 15, 345, 0.0)], HOODIE, 26, 0.022, lined=True), "spine")
for s in (-1, 1):
    path, _ = P.along(t, [(1.12, s * 17), (1.06, s * 12), (0.98, s * 13)], 0.014)
    p.add(P.sweep(path, 0.0065, CREAM, 6), "spine")
    p.add(P.place(P.ball((0.011, 0.011, 0.018), (0, 0, 0), CREAM, 8, 5), t, 0.970, s * 13, 0.016), "spine")
# Il marsupio al fianco, con due bustine che spuntano.
p.add(P.wrap(t, [(z, 0, 360, 0.004) for z in (0.655, 0.675, 0.695)], "rubber_dark", 24, 0.018), P.trunk)
p.add(P.place(P.rbox((0.19, 0.070, 0.115), (0, 0, 0), 0.022, "rubber_dark"), t, 0.665, -24, 0.040), P.trunk)
p.add(P.place(P.rbox((0.15, 0.012, 0.012), (0, 0, 0), 0.004, WOOL, segments=1), t, 0.690, -24, 0.076), P.trunk)
for a, roll, mat in ((-32, -10, "pack_blue"), (-18, 8, "plastic_red")):
    p.add(P.place(P.rbox((0.058, 0.008, 0.10), (0, 0, 0), 0.004, mat, segments=1), t, 0.745, a, 0.042, roll), P.trunk)

p.face((0.054, 0.066, 0.050))
p.add(H.hair_short(p.head), "head")
wool = P.Skin([(1.50, 0.240, 0.224, 0.006, 2), (1.58, 0.240, 0.224, 0.010, 2), (1.65, 0.206, 0.196, 0.020, 2), (1.70, 0.130, 0.126, 0.032, 2), (1.722, 0.050, 0.050, 0.040, 2), (1.726, 0.01, 0.01, 0.040, 2)])
hat = [P.solid(wool, [1.51, 1.55, 1.59, 1.625, 1.655, 1.682, 1.703, 1.718, 1.726], WOOL, 24),
       P.wrap(wool, [(1.500, 0, 360, 0.0), (1.515, 0, 360, 0.010), (1.550, 0, 360, 0.010), (1.565, 0, 360, 0.0)], WOOL, 24, 0.016),
       P.wrap(wool, [(1.585, 0, 360, 0.0), (1.612, 0, 360, 0.0)], CREAM, 24, 0.006)]
p.add(P.tilt(hat, -5, (0, 0, 1.53)), "head")
p.phone()
P.finish("player", [p])
