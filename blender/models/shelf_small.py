"""Scaffale piccolo: 1,2 × 0,4 × 1,8 m, 8 bustine. Come è fatto lo dice `shelf_kit.py`.

Misure e collisione sono quelle del modello di #44: la collisione è una scatola piena
(`-colonly`), al giocatore basta sbatterci contro. Niente sporge dall'ingombro.
Lancio: blender -b -P blender/models/shelf_small.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import shelf_kit  # noqa: E402

shelf_kit.build("shelf_small", 1.2)
