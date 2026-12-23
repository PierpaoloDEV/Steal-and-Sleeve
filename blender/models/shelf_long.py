"""Scaffale lungo (#154): 4,0 × 0,4 × 1,8 m, 24 bustine, il posto di tre scaffali piccoli in fila
(`Shop.SHELF_STEP`). Come è fatto lo dice `shelf_kit.py`.
Lancio: blender -b -P blender/models/shelf_long.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import shelf_kit  # noqa: E402

shelf_kit.build("shelf_long", 4.0, 3)
