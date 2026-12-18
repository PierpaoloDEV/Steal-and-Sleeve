"""Scaffale piccolo: 1,2 × 0,4 × 1,8 m, legno, aperto davanti (−Y), quattro ripiani.

La collisione è una scatola piena (`-colonly`): al giocatore basta sbatterci contro.
Lancio: blender -b -P blender/models/shelf_small.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pipeline  # noqa: E402

W, D, H = 1.2, 0.4, 1.8
SIDE = 0.04  # spessore di fianchi, cielo e ripiani
BACK = 0.02  # spessore dello schienale

pipeline.empty_scene()

parts = [
    # fianchi
    ((SIDE, D, H), (-(W - SIDE) / 2, 0, H / 2), "wood_4"),
    ((SIDE, D, H), ((W - SIDE) / 2, 0, H / 2), "wood_4"),
    # cielo
    ((W - 2 * SIDE, D, SIDE), (0, 0, H - SIDE / 2), "wood_4"),
    # schienale, dietro (+Y)
    ((W - 2 * SIDE, BACK, H - SIDE), (0, (D - BACK) / 2, (H - SIDE) / 2), "wood_5"),
]
# zoccolo e ripiani, più chiari
inner = W - 2 * SIDE
depth = D - BACK
for z in (0.1, 0.5, 0.9, 1.3):
    parts.append(((inner, depth, SIDE), (0, -BACK / 2, z - SIDE / 2), "wood_2"))
parts.append(((inner, SIDE, 0.1 - SIDE), (0, -(D - SIDE) / 2, (0.1 - SIDE) / 2), "wood_4"))

shelf = pipeline.mesh_object("shelf_small", parts)
pipeline.box_object("shelf_small_hitbox-colonly", (W, D, H), (0, 0, 0), "grey_4", parent=shelf)

pipeline.export(
    pipeline.path("assets", "models", "shelf_small.glb"),
    pipeline.path("blender", "models", "shelf_small.blend"),
)
