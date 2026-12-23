"""Comodino con libro e cornice di KayKit Furniture Bits (CC0, `docs/licenze.md`), ricolorato con
i nostri materiali: è la prova di #136 su come entrano i modelli riempitivi.

Largo 0,5 m, alto 0,5 m al piano e 0,81 m con la cornice. La collisione è la scatola del mobile.
Lancio: blender -b -P blender/models/kaykit_cabinet.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import external  # noqa: E402
import pipeline  # noqa: E402

SCALE = 0.5
GRID = (8, 4)  # caselle della texture di Furniture Bits
COLORS = {
    (0, 3): "wood_dark",  # piedi
    (1, 3): "wood_dark",  # piano
    (2, 3): "wood_light",  # mobile
    (3, 3): "paint_cream",  # cornice
    (4, 3): "paint_cream",  # pomelli
    (5, 3): "paint_shop",  # cassetti, del colore del negozio
    (7, 3): "paper_cream",  # foto e pagine del libro
    (0, 2): "plastic_terracotta",  # copertina del libro
}

pipeline.empty_scene()
cabinet = external.load(
    pipeline.path("blender", "external", "kaykit_furniture_bits", "cabinet_small_decorated.gltf"))
external.recolor(cabinet, GRID, COLORS)
external.resize(cabinet, SCALE)
cabinet.name = cabinet.data.name = "kaykit_cabinet"
pipeline.box_object("kaykit_cabinet_hitbox-colonly", (0.5, 0.5, 0.5), (0, 0, 0), "wood_dark", parent=cabinet)

pipeline.export(
    pipeline.path("assets", "models", "kaykit_cabinet.glb"),
    pipeline.path("blender", "models", "kaykit_cabinet.blend"),
)
