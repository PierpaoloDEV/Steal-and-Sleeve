"""Grata che chiude l'imbocco di una traversa (SPEC §3.1): `blender -b -P blender/models/street_grate.py`.

Due pilastri di pietra, un cancello di ferro a sbarre larghe abbastanza da vederci la via dietro, catena e
lucchetto in mezzo, il cartello dei lavori appeso a sinistra (la scritta è un `Label3D`) e due coni. Larga
`WIDTH`, quanto il passaggio tra le facciate; origine a terra al centro, fronte verso la strada principale.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pipeline  # noqa: E402
from pipeline import ball, lathe, rbox  # noqa: E402

WIDTH = 9.4
PILLAR = 0.55
POSTS = (-2.1, 2.1)
BAR = 0.035
STEP = 0.175
RAILS = (0.22, 1.35, 2.5)
TOP = 2.75
SIGN = (-3.15, 1.62)  # centro del cartello
IRON = "plastic_dark"


def build():
    parts = []
    for side in (-1, 1):
        x = side * (WIDTH - PILLAR) / 2
        parts.append(rbox((PILLAR, PILLAR, 2.95), (x, 0, 1.475), 0.03, "stone_grey", segments=2))
        parts.append(rbox((PILLAR + 0.14, PILLAR + 0.14, 0.14), (x, 0, 3.0), 0.03, "stone_white", segments=2))
        parts.append(ball((0.2, 0.2, 0.2), (x, 0, 3.24), "stone_white", segments=16, rings=8))
    inner = WIDTH / 2 - PILLAR
    for x in POSTS:
        parts.append(rbox((0.13, 0.13, 2.95), (x, 0, 1.475), 0.02, IRON, segments=2))
        parts.append(ball((0.1, 0.1, 0.1), (x, 0, 3.02), "metal_brass", segments=12, rings=6))
    # I due battenti si toccano in mezzo: lì il montante è doppio.
    for x in (-0.05, 0.05):
        parts.append(rbox((0.07, 0.07, TOP), (x, 0, 0.08 + TOP / 2), 0.012, IRON, segments=1))
    for z in RAILS:
        parts.append(rbox((2 * inner, 0.05, 0.07), (0, 0, z), 0.012, IRON, segments=1))
    count = int(inner / STEP)
    for i in range(1, count + 1):
        for x in (-i * STEP, i * STEP):
            if min(abs(x - post) for post in POSTS) < 0.1:
                continue
            parts.append(rbox((BAR, BAR, TOP), (x, 0, 0.08 + TOP / 2), 0, IRON))
            parts.append(lathe([(0.034, 0), (0.001, 0.12)], (x, 0, 0.08 + TOP), IRON, segments=4))
    # Catena e lucchetto, grossi perché si leggano dalla strada.
    for z, turn in ((1.2, 25), (1.12, -25)):
        parts.append(rbox((0.36, 0.13, 0.045), (0, 0, z), 0.018, "metal_steel", segments=2, rot=(0, turn, 0)))
    parts.append(rbox((0.2, 0.09, 0.18), (0, -0.1, 0.98), 0.025, "metal_brass", segments=2))
    # Il cartello dei lavori: giallo, con le fasce rosse in alto e in basso.
    x, z = SIGN
    parts.append(rbox((1.75, 0.05, 0.86), (x, -0.07, z), 0.02, "plastic_red", segments=2))
    parts.append(rbox((1.75, 0.05, 0.6), (x, -0.085, z), 0.015, "plaster_sun", segments=2))
    for cone in (3.0, 3.75):
        parts.append(rbox((0.42, 0.42, 0.05), (cone, -0.6, 0.025), 0.015, "rubber_dark", segments=2))
        parts.append(lathe([(0.16, 0.05), (0.115, 0.27)], (cone, -0.6, 0), "plastic_orange", segments=12))
        parts.append(lathe([(0.115, 0.27), (0.083, 0.43)], (cone, -0.6, 0), "plastic_white", segments=12))
        parts.append(lathe([(0.083, 0.43), (0.035, 0.66)], (cone, -0.6, 0), "plastic_orange", segments=12))
    pipeline.join(parts, "street_grate")


pipeline.empty_scene()
build()
pipeline.export(pipeline.path("assets", "models", "street_grate.glb"),
                pipeline.path("blender", "models", "street_grate.blend"))
