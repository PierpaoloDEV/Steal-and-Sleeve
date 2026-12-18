"""Modello di prova per i test della pipeline (test/import/asset_pipeline_test.gd):
un cubo per suffisso di collisione e un segnaposto davanti (−Y) per controllare gli assi.

Lancio: blender -b -P blender/fixtures/import_check.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pipeline  # noqa: E402

pipeline.empty_scene()
cube = (0.5, 0.5, 0.5)
pipeline.box_object("box_col-col", cube, (-1.5, 0, 0), "warm_2")
pipeline.box_object("box_colonly-colonly", cube, (0, 0, 0), "warm_2")
pipeline.box_object("box_convcol-convcol", cube, (1.5, 0, 0), "warm_2")
pipeline.box_object("front_marker", (0.2, 0.2, 0.2), (0, -1, 0), "blue_2")

pipeline.export(pipeline.path("test", "fixtures", "import_check.glb"))
