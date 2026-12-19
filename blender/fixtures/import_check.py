"""Modello di prova per i test della pipeline (test/import/asset_pipeline_test.gd):
un cubo per suffisso di collisione, un segnaposto davanti (−Y) per controllare gli assi
e una mesh con due materiali della libreria, per controllare che ogni superficie diventi
quello condiviso.

Lancio: blender -b -P blender/fixtures/import_check.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pipeline  # noqa: E402

pipeline.empty_scene()
cube = (0.5, 0.5, 0.5)
pipeline.box_object("box_col-col", cube, (-1.5, 0, 0), "plastic_cream")
pipeline.box_object("box_colonly-colonly", cube, (0, 0, 0), "plastic_cream")
pipeline.box_object("box_convcol-convcol", cube, (1.5, 0, 0), "plastic_cream")
pipeline.box_object("front_marker", (0.2, 0.2, 0.2), (0, -1, 0), "paint_shop")
pipeline.join(
    [
        pipeline.rbox((0.3, 0.3, 0.3), (0, 1.5, 0.15), 0.01, "wood_light"),
        pipeline.rbox((0.1, 0.1, 0.1), (0, 1.5, 0.35), 0.01, "metal_steel"),
    ],
    "two_materials",
)

pipeline.export(pipeline.path("test", "fixtures", "import_check.glb"))
