"""Il Corriere (SPEC §9.5.1, guida di stile §2): giacca a vento arancione con le bande chiare,
casco con la mascherina davanti, guanti e borsa a tracolla. In sella lo mette `RiderPose`: la
giacca finisce sopra le anche, così le cosce si alzano senza bucarla.
Le forme vengono da `people.py`; lancio: blender -b -P blender/models/courier.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import hair as H  # noqa: E402
import people as P  # noqa: E402
import pipeline  # noqa: E402

pipeline.empty_scene()
JACKET, BAND, DARK = "fabric_orange", "fabric_cream", "fabric_navy"

rider = P.Person("Body", P.torso_skin(chest=0.98, belly=0.93, waist=0.86, depth=0.95), P.head_skin(jaw=1.0, width=0.98))
t = rider.torso
rider.body(JACKET, DARK, 0.62)
rider.trousers(DARK, 1.08)
rider.shoes("plastic_white", "plastic_orange")
rider.long_sleeves(JACKET, 1.04, DARK)
rider.hands(DARK)

# Orlo elastico, cerniera, banda chiara sul petto e sulle maniche, colletto alto.
rider.add(P.wrap(t, [(z, 0, 360, 0.0) for z in (0.600, 0.625, 0.655)], DARK, 28, 0.020), P.trunk)
rider.add(P.wrap(t, [(z, 0, 360, 0.0) for z in (0.87, 0.895, 0.92)], BAND, 28, 0.009), P.trunk)
rider.add(P.wrap(t, [(z, -3.2, 3.2, 0.002) for z in P.steps(0.66, 1.15, 9)], DARK, 2, 0.012), P.trunk)
rider.add(P.place(P.rbox((0.018, 0.012, 0.040), (0, 0, 0), 0.005, "metal_steel"), t, 1.085, 0, 0.020), "spine")
neck = P.Skin([(1.12, 0.165, 0.140, 0, 2), (1.16, 0.128, 0.116, 0, 2), (1.20, 0.110, 0.106, 0, 2), (1.24, 0.112, 0.108, 0, 2)])
rider.add(P.wrap(neck, [(1.125, 5, 355, 0.004), (1.16, 6, 354, 0.006), (1.20, 9, 351, 0.004), (1.225, 13, 347, 0.004)], JACKET, 26, 0.016, lined=True), "spine")
for s in (-1, 1):
    rider.add(rider._tube_arm(s, [(0.948, 0.07), (0.950, 0.0875), (0.985, 0.0905), (0.987, 0.07)], BAND, 14, 50), P.on_side("upper_arm"))
    rider.add(P.tube([(s * 0.1, 0, z, r, r * 1.06) for z, r in ((0.150, 0.080), (0.153, 0.0945), (0.181, 0.0945), (0.184, 0.080))], BAND, 14, angle=50), P.on_side("shin"))
    rider.add(P.wrap(t, [(0.70, s * 26, s * 34, 0.003), (0.80, s * 38, s * 46, 0.003)], DARK, 2, 0.010), P.trunk)

# La tracolla, dalla spalla sinistra al fianco destro, con la fibbia; la borsa piatta sta dietro.
front, ups = P.along(t, ((1.150, 74), (1.135, 58), (1.10, 44), (1.04, 28), (0.97, 10), (0.90, -10), (0.83, -32), (0.77, -58), (0.73, -90), (0.74, -125), (0.78, -155)), 0.013)
rider.add(P.strip(front, 0.046, 0.012, "rubber_dark", ups), P.trunk)
back, ups = P.along(t, ((1.150, 74), (1.145, 96), (1.12, 120), (1.06, 142), (0.98, 160)), 0.013)
rider.add(P.strip(back, 0.046, 0.012, "rubber_dark", ups), "spine")
rider.add(P.place(P.rbox((0.066, 0.018, 0.052), (0, 0, 0), 0.007, "metal_steel"), t, 1.005, 19, 0.026, 40), "spine")
rider.add(P.place(P.rbox((0.30, 0.075, 0.23), (0, 0, 0), 0.026, "rubber_dark"), t, 0.88, 180, 0.040), P.trunk)
rider.add(P.place(P.rbox((0.31, 0.024, 0.13), (0, 0, 0), 0.011, JACKET), t, 0.935, 180, 0.080), P.trunk)
rider.add(P.place(P.rbox((0.045, 0.014, 0.05), (0, 0, 0), 0.006, BAND), t, 0.875, 180, 0.092), P.trunk)

rider.face((0.052, 0.062, 0.048))
rider.add(H.hair_short(rider.head), "head")
# I lacci del casco, dalle orecchie al mento.
for s in (-1, 1):
    path, ups = P.along(rider.head, [(z, s * a) for z, a in ((1.50, 78), (1.42, 70), (1.33, 58), (1.265, 38), (1.232, 0))], 0.004)
    rider.add(P.strip(path, 0.022, 0.007, "rubber_dark", ups), "head")

# Il casco: guscio lucido, tre costole chiare, bordo scuro, mascherina che punta avanti.
shell = P.Skin([(1.50, 0.236, 0.222, 0.006, 2), (1.54, 0.246, 0.236, 0.006, 2), (1.60, 0.236, 0.230, 0.006, 2), (1.655, 0.196, 0.194, 0.006, 2),
                (1.695, 0.130, 0.130, 0.006, 2), (1.712, 0.060, 0.060, 0.006, 2), (1.715, 0.01, 0.01, 0.006, 2)])
helmet = [P.wrap(shell, [(z, 0, 360, 0) for z in (1.512, 1.54, 1.57, 1.60, 1.63, 1.655, 1.677, 1.695, 1.706, 1.7145)], "plastic_orange", 32, 0.010),
          P.wrap(shell, [(1.500, 0, 360, -0.012), (1.515, 0, 360, -0.004), (1.530, 0, 360, -0.004)], "plastic_dark", 32, 0.022),
          P.visor("plastic_dark", 1.548, 0.236, 0.226, 0.120, spread=58, drop=0.018)]
for x in (-0.085, 0, 0.085):
    # Dal davanti alla cima e giù dietro, sulla superficie del guscio.
    half = []
    for z in (1.56, 1.60, 1.64, 1.675, 1.698):
        rx, ry, cy, _ = shell.ring(z)
        half.append((ry * max(0.0, 1 - (x / rx) ** 2) ** 0.5, z))
    path = [(x, 0.006 - y, z + 0.005) for y, z in half] + [(x, 0.006 + y, z + 0.005) for y, z in reversed(half)]
    helmet.append(P.sweep(path, [(0.010, 0.006)] + [(0.017, 0.012)] * 8 + [(0.010, 0.006)], BAND if x == 0 else "plastic_dark", 8))
P.tilt(helmet, -4, (0, 0, 1.55))
rider.prop("Helmet", helmet, "head")

P.finish("courier", [rider])
