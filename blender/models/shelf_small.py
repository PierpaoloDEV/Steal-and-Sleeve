"""Scaffale piccolo nello stile cartoon (guida di stile §1 e §3): 1,2 × 0,4 × 1,8 m, aperto
davanti (−Y), quattro ripiani di legno chiaro con il bordo crema, fianchi di legno, zoccolo
di plastica scura, schienale crema e fascia in alto del colore del negozio (`paint_shop`).

Misure e collisione sono quelle del modello di #44: la collisione è una scatola piena
(`-colonly`), al giocatore basta sbatterci contro. Niente sporge dall'ingombro.
Lancio: blender -b -P blender/models/shelf_small.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pipeline  # noqa: E402

W, D, H = 1.2, 0.4, 1.8
SIDE = 0.05  # spessore dei fianchi
BACK = 0.03  # spessore dello schienale
SHELF = 0.03  # spessore dei ripiani
PLINTH = 0.1  # altezza dello zoccolo
HEADER = 0.2  # altezza della fascia in alto
INNER = W - 2 * SIDE

pipeline.empty_scene()
rbox = pipeline.rbox

parts = []
for side in (-1, 1):
    parts.append(rbox((SIDE, D, H), (side * (W - SIDE) / 2, 0, H / 2), 0.02, "wood_light"))
# schienale, dietro (+Y)
parts.append(rbox((INNER, BACK, H - PLINTH), (0, (D - BACK) / 2, (H + PLINTH) / 2), 0.008, "paint_cream"))
# zoccolo, un po' rientrato
parts.append(rbox((INNER, D - BACK - 0.02, PLINTH), (0, -0.01 - BACK / 2 + 0.01, PLINTH / 2), 0.015, "plastic_dark"))
# ripiani con il bordo davanti
depth = D - BACK
for z in (PLINTH + SHELF, 0.55, 0.98, 1.41):
    parts.append(rbox((INNER, depth - 0.02, SHELF), (0, -BACK / 2 + 0.01, z - SHELF / 2), 0.01, "wood_light"))
    parts.append(rbox((INNER, 0.02, 0.045), (0, -D / 2 + 0.01, z - SHELF / 2 + 0.005), 0.008, "paint_cream"))
# cielo e fascia del colore del negozio, in alto davanti
parts.append(rbox((INNER, depth, SHELF), (0, -BACK / 2, H - SHELF / 2), 0.01, "wood_light"))
parts.append(rbox((INNER, 0.06, HEADER), (0, -D / 2 + 0.03, H - HEADER / 2), 0.02, "paint_shop"))
parts.append(rbox((INNER, 0.07, 0.025), (0, -D / 2 + 0.035, H - HEADER - 0.0125), 0.008, "paint_cream"))

shelf = pipeline.join(parts, "shelf_small")
pipeline.box_object("shelf_small_hitbox-colonly", (W, D, H), (0, 0, 0), "plastic_dark", parent=shelf)

pipeline.export(
    pipeline.path("assets", "models", "shelf_small.glb"),
    pipeline.path("blender", "models", "shelf_small.blend"),
)
