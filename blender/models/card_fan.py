"""Il ventaglio di carte in mano a chi gioca al tavolo (#154): cinque carte, il dorso verso −Y;
l'origine è dove le stringe la mano.
Lancio: blender -b -P blender/models/card_fan.py
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pipeline  # noqa: E402

CARDS = 5
SPREAD = 17  # gradi tra una carta e l'altra
W, H = 0.075, 0.105

pipeline.empty_scene()
parts = []
for i in range(CARDS):
    turn = (i - (CARDS - 1) / 2) * SPREAD
    a = math.radians(turn)
    x, z, y = math.sin(a) * 0.1, math.cos(a) * 0.1, (i - (CARDS - 1) / 2) * 0.004
    parts.append(pipeline.rbox((W, 0.002, H), (x, y, z), 0, "paper_white", rot=(0, turn, 0)))
    parts.append(pipeline.rbox((W - 0.012, 0.001, H - 0.012), (x, y - 0.0012, z), 0, "plastic_red", rot=(0, turn, 0)))
pipeline.join(parts, "card_fan")
pipeline.export(
    pipeline.path("assets", "models", "card_fan.glb"),
    pipeline.path("blender", "models", "card_fan.blend"),
)
