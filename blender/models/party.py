"""La pedana dei cartonati della festa finale (SPEC §2.1, #146); la sagoma del cartonato e il nome li mettono il codice e `scenes/city/visual/cutout_base.tscn`.
Lancio: blender -b -P blender/models/party.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import goal_kit as kit  # noqa: E402
from goal_kit import Sculpt  # noqa: E402


def cutout_base():
    """Una pedana tonda da palco con la targa davanti (−Z) e la gamba a cavalletto dietro."""
    s = Sculpt(2)
    s.lathe([(0.54, 0), (0.54, 0.03), (0.5, 0.05), (0.5, 0.06)], 0, 0, 0.03, "paint_tomato", 18, squash=0.62)
    s.lathe([(0.47, 0.05), (0.47, 0.063)], 0, 0, 0.03, "metal_gold", 18, squash=0.6)
    s.lathe([(0.44, 0.06), (0.44, 0.066)], 0, 0, 0.03, "paint_tomato", 18, squash=0.58)
    s.box(0, 0.1, -0.265, 0.84, 0.2, 0.05, "metal_gold", 0.02)
    s.box(0, 0.1, -0.283, 0.76, 0.135, 0.03, "paper_cream", 0.012, skip="+z")
    s.box(0, 0.55, 0.07, 0.11, 1.0, 0.035, "wood_light", 0.012)
    s.rod((0, 0.04, 0.3), (0, 0.72, 0.08), 0.028, "wood_walnut", 6)
    s.box(0, 0.3, 0.07, 0.34, 0.08, 0.04, "wood_light", 0.015)
    return s


if __name__ == "__main__":
    kit.export("cutout_base", {"cutout_base": cutout_base()}, 700)
