"""Scrive `assets/textures/palette.png` dai colori di `palette.py`.

Lancio: blender -b -P blender/make_palette.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy  # noqa: E402

import palette  # noqa: E402
from pipeline import PALETTE_PNG  # noqa: E402

image = bpy.data.images.new("palette", palette.SIZE, palette.SIZE, alpha=False)
pixels = [0.0] * (palette.SIZE * palette.SIZE * 4)
for y in range(palette.SIZE):
    row = 7 - y // palette.CELL  # i pixel di Blender partono dal basso
    for x in range(palette.SIZE):
        r, g, b = palette.rgb(palette.FAMILIES[palette.ROWS[row]][x // palette.CELL])
        i = (y * palette.SIZE + x) * 4
        pixels[i:i + 4] = (r, g, b, 1.0)
image.pixels = pixels
image.filepath_raw = PALETTE_PNG
image.file_format = "PNG"
os.makedirs(os.path.dirname(PALETTE_PNG), exist_ok=True)
image.save()
print("Scritta", PALETTE_PNG)
