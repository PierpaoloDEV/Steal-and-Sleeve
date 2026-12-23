"""La borsa del tuo negozio, che il cliente porta via dopo aver pagato (`Carry/Bag` in
`customer_model.tscn`): sta al fianco sinistro, sotto la mano, con due bustine che spuntano.
Origine sull'osso `hips`; lancio: blender -b -P blender/models/customer_bag.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import people as P  # noqa: E402
import pipeline  # noqa: E402

pipeline.empty_scene()
X = 0.385
bag = [P.rbox((0.105, 0.235, 0.230), (X, -0.01, 0.415), 0.012, "fabric_tomato", segments=2),
       P.rbox((0.111, 0.241, 0.030), (X, -0.01, 0.525), 0.008, "fabric_cream", segments=1),
       P.rbox((0.008, 0.095, 0.095), (X + 0.052, -0.01, 0.405), 0.003, "plastic_cream", segments=1, rot=(45, 0, 0)),
       P.rbox((0.010, 0.050, 0.050), (X + 0.054, -0.01, 0.405), 0.003, "plastic_red", segments=1, rot=(45, 0, 0))]
for y, mat, lean in ((-0.055, "pack_blue", -7), (0.035, "plastic_orange", 8)):
    bag.append(P.rbox((0.014, 0.075, 0.12), (X - 0.005, y, 0.560), 0.004, mat, segments=1, rot=(lean, 0, 0)))
for s in (-1, 1):
    bag.append(P.sweep([(X + s * 0.040, -0.075, 0.535), (X + s * 0.030, -0.060, 0.610), (X + s * 0.012, -0.015, 0.640), (X + s * 0.030, 0.035, 0.610), (X + s * 0.040, 0.055, 0.535)], 0.008, "fabric_cream", 6, up=(1, 0, 0)))
P.wearables("customer_bag", [("Bag", bag)], "hips")
