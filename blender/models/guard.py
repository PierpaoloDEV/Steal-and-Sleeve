"""Il controllore (SPEC §4.4, guida di stile §2): più alto e squadrato del commesso, mascella
larga, divisa blu coi bottoni d'oro, berretto rigido e mazzo di chiavi al fianco. Il berretto è un
oggetto a parte (`Hat`), perché la Granata risucchiatutto glielo porta via.
Le forme vengono da `people.py`; lancio: blender -b -P blender/models/guard.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mathutils import Matrix  # noqa: E402

import hair as H  # noqa: E402
import people as P  # noqa: E402
import pipeline  # noqa: E402

pipeline.empty_scene()
CLOTH, GOLD = "fabric_navy", "metal_gold"

guard = P.Person("Body", P.torso_skin(chest=1.14, belly=1.02, waist=1.04, depth=1.06, square=3.0),
                 P.head_skin(jaw=1.15, square=2.9, chin=0.014))
t = guard.torso
guard.body(CLOTH, top="fabric_sky")
guard.trousers(CLOTH, 1.12)
guard.shoes(size=1.08, sole="rubber_dark")
guard.long_sleeves(CLOTH, 1.17)
guard.hands()

# La giacca: falda sotto la cintura, scollo con camicia e cravatta, risvolti, due file di bottoni.
skirt = P.Skin([(0.46, 0.286, 0.246, 0, 3), (0.56, 0.276, 0.238, 0, 3), (0.66,) + t.ring(0.66)])
guard.add(P.wrap(skirt, [(z, 3, 357, 0.008) for z in (0.485, 0.57, 0.66)], CLOTH, 24, lined=True), P.trunk)
guard.add(P.wrap(t, [(0.90, -2, 2, 0.003), (0.96, -9, 9, 0.003), (1.04, -18, 18, 0.003), (1.10, -26, 26, 0.003), (1.15, -34, 34, 0.003)], "fabric_sky", 10, 0.006), "spine")
guard.shirt_collar("fabric_sky", out=0.018)
guard.add(P.tie(t, "rubber_dark", bottom=0.90), "spine")
for s in (-1, 1):
    guard.add(P.wrap(t, [(0.885, s * 0.5, s * 4, 0.006), (0.94, s * 6, s * 18, 0.008), (1.00, s * 13, s * 29, 0.010), (1.035, s * 17, s * 35, 0.010),
                         (1.050, s * 19, s * 29, 0.010), (1.10, s * 26, s * 42, 0.010), (1.145, s * 34, s * 56, 0.008)], CLOTH, 4, 0.014), "spine")
    for z in (0.72, 0.79, 0.86):
        guard.add(P.place(P.ball((0.017, 0.010, 0.017), (0, 0, 0), GOLD, 8, 6), t, z, s * 17, 0.006), P.trunk)
    # Le spalline.
    pad = P.rbox((0.135, 0.105, 0.024), (s * 0.236, 0, 1.146), 0.010, CLOTH, rot=(0, s * 24, 0))
    trim = P.rbox((0.018, 0.109, 0.028), (s * 0.288, 0, 1.123), 0.006, GOLD, rot=(0, s * 24, 0))
    guard.add([pad, trim, P.ball((0.012, 0.012, 0.008), (s * 0.20, 0, 1.176), GOLD, 8, 5)], "spine")
    # I galloni sui polsi.
    guard.add(guard._tube_arm(s, [(0.755, 0.06), (0.757, 0.0745), (0.772, 0.0755), (0.774, 0.06)], GOLD, 14, 50), P.on_side("forearm"))

# La cintura con la fibbia, il distintivo a scudo, la radio sulla spalla.
guard.add(P.wrap(t, [(z, 0, 360, 0.002) for z in (0.635, 0.66, 0.685)], "rubber_dark", 24, 0.030), P.trunk)
guard.add(P.place(P.rbox((0.078, 0.016, 0.060), (0, 0, 0), 0.007, GOLD), t, 0.66, 0, 0.034), P.trunk)
guard.add(P.place(P.rbox((0.046, 0.006, 0.030), (0, 0, 0), 0.002, "rubber_dark", segments=1), t, 0.66, 0, 0.042), P.trunk)
shield = P.Skin([(-0.042, 0.004, 0.008, 0, 2), (-0.028, 0.020, 0.009, 0, 2.4), (0.0, 0.033, 0.010, 0, 2.6), (0.026, 0.034, 0.010, 0, 2.8), (0.032, 0.030, 0.007, 0, 2.8)])
guard.add(P.place(P.solid(shield, [-0.042, -0.035, -0.028, -0.014, 0.0, 0.014, 0.026, 0.032], GOLD, 10, angle=50), t, 0.965, 36, 0.022), "spine")
guard.add(P.place(P.ball((0.012, 0.007, 0.012), (0, 0, 0), "plastic_red", 10, 6), t, 0.968, 36, 0.033), "spine")
radio = [P.rbox((0.056, 0.034, 0.090), (0, 0, 0), 0.010, "plastic_dark"), P.rbox((0.036, 0.006, 0.030), (0, -0.018, -0.016), 0.002, "plastic_grey", segments=1),
         P.rbox((0.012, 0.012, 0.075), (0.018, 0.004, 0.072), 0.005, "plastic_dark")]
guard.add([P.place(o, t, 0.985, -40, 0.022) for o in radio], "spine")

guard.face((0.060, 0.064, 0.054))
guard.add(H.hair_short(guard.head) + H.moustache_walrus(guard.head), "head")

# Il berretto rigido: calotta larga che sale davanti, visiera lucida, fregio grande.
crown = P.Skin([(1.575, 0.212, 0.198, 0, 2), (1.60, 0.232, 0.216, 0, 2), (1.64, 0.276, 0.256, 0, 2.1), (1.668, 0.284, 0.264, 0, 2.1),
                (1.690, 0.262, 0.244, 0, 2.1), (1.704, 0.190, 0.178, 0, 2), (1.708, 0.03, 0.03, 0, 2)])
hat = [P.solid(crown, [1.575, 1.60, 1.62, 1.64, 1.655, 1.668, 1.680, 1.690, 1.704, 1.708], CLOTH, 28),
       P.wrap(P.Skin([(1.5, 0.206, 0.191, 0, 2), (1.6, 0.206, 0.191, 0, 2)]), [(1.532, 0, 360, 0), (1.560, 0, 360, 0.002), (1.588, 0, 360, 0)], "plastic_dark", 24, 0.014),
       P.visor("plastic_dark", 1.545, 0.212, 0.198, 0.130, drop=0.045),
       P.sweep([(0.215 * x, -0.208 * (1 - x * x) ** 0.5 - 0.012, 1.566) for x in (-0.92, -0.75, -0.5, -0.25, 0, 0.25, 0.5, 0.75, 0.92)], 0.008, GOLD, 8)]
emblem = P.solid(shield, [-0.042, -0.035, -0.028, -0.014, 0.0, 0.014, 0.026, 0.032], GOLD, 10, angle=50)
emblem.data.transform(Matrix.Translation((0, -0.258, 1.632)) @ Matrix.Rotation(0.42, 4, "X") @ Matrix.Scale(1.25, 4))
hat.append(emblem)
P.tilt(hat, -7, (0, 0, 1.55))
guard.prop("Hat", hat, "head")

# Le chiavi: l'anello appeso alla cintura e tre chiavi grandi (1,5 volte il vero).
p, _ = P.on(t, 0.625, 58, 0.040)
ring = P.tube([(0, 0, z, r, r) for z, r in ((-0.005, 0.034), (-0.005, 0.044), (0.005, 0.044), (0.005, 0.034), (-0.005, 0.034))], "metal_steel", 14, close=False, angle=40)
ring.data.transform(Matrix.Rotation(1.5708, 4, "X"))
keys = [ring, P.rbox((0.020, 0.018, 0.045), (0, 0, 0.050), 0.006, "plastic_dark")]
for turn, mat in ((-0.5, "metal_gold"), (0.02, "metal_steel"), (0.5, "metal_gold")):
    key = [P.ball((0.024, 0.007, 0.022), (0, 0, -0.058), mat, 8, 5), P.rbox((0.011, 0.008, 0.075), (0, 0, -0.108), 0.003, mat, segments=1),
           P.rbox((0.024, 0.008, 0.010), (0.010, 0, -0.140), 0.002, mat, segments=1), P.rbox((0.018, 0.008, 0.010), (0.008, 0, -0.122), 0.002, mat, segments=1)]
    for o in key:
        o.data.transform(Matrix.Translation((0, -0.008 + turn * 0.012, 0)) @ Matrix.Rotation(turn, 4, "Y"))
    keys += key
for o in keys:
    o.data.transform(Matrix.Translation(p) @ Matrix.Rotation(0.9, 4, "Z"))
guard.prop("Keys", keys, "hips")

P.finish("guard", [guard])
