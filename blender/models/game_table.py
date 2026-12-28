"""Il tavolo dei duelli in mezzo ai negozi (#154, #167): lungo, con due duelli affiancati, uno contro
uno. Davanti a ognuno il tappetino col posto del mostro (la carta la mette `GameTable`), il mazzo a
destra, gli scarti, una carta coperta e il dado dei punti vita; quattro sgabelli bassi. I giocatori
li mette la scena (`scenes/city/visual/game_table.tscn`). La collisione è quella del tavolo.
Lancio: blender -b -P blender/models/game_table.py
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pipeline  # noqa: E402

TOP = 0.66  # altezza del piano
WIDTH, DEPTH = 2.0, 1.0
SEAT = 0.34  # altezza degli sgabelli
SEAT_AT = 0.9  # distanza degli sgabelli dalla mezzeria
DUEL_AT = 0.42  # distanza di ogni duello dal centro
CARD = (0.1, 0.14)
MAT_TOP = TOP + 0.006

pipeline.empty_scene()


def disc(radius, low, high, bevel, mat, center=(0, 0), segments=32, steps=3):
    """Un disco col bordo smussato tra le quote `low` e `high`."""
    profile = []
    for i in range(steps + 1):
        a = math.pi / 2 * i / steps
        profile.append((radius - bevel + bevel * math.sin(a), low + bevel - bevel * math.cos(a)))
    for i in range(steps + 1):
        a = math.pi / 2 * i / steps
        profile.append((radius - bevel + bevel * math.cos(a), high - bevel + bevel * math.sin(a)))
    obj = pipeline.lathe(profile, (center[0], center[1], 0), mat, segments=segments)
    pipeline._activate(obj)
    import bpy
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(40))
    return obj


parts = [
    pipeline.rbox((WIDTH, DEPTH, 0.05), (0, 0, TOP - 0.025), 0.02, "wood_dark", 2),
    pipeline.rbox((WIDTH - 0.4, 0.05, 0.08), (0, 0, 0.2), 0.015, "wood_dark", 2),
]
for x in (-0.8, 0.8):
    parts.append(pipeline.rbox((0.07, 0.6, TOP - 0.08), (x, 0, (TOP - 0.04) / 2 + 0.01), 0.02, "wood_dark", 2))
    parts.append(pipeline.rbox((0.12, 0.8, 0.05), (x, 0, 0.025), 0.02, "wood_dark", 2))


def player(side, front, mat):
    """Il posto di un giocatore: `side` il duello (-1 o 1), `front` da che lato siede (1 = -Y).
    Le misure sono viste da lui: `x` alla sua destra, `y` da lui verso la mezzeria."""
    turn = 0 if front > 0 else 180

    def at(x, y, z):
        return (side * DUEL_AT + front * x, front * (y - SEAT_AT), z)

    def flat(size, x, y, z, material, bevel=0, spin=0):
        parts.append(pipeline.rbox(size, at(x, y, z + size[2] / 2), bevel, material, 1, rot=(0, 0, turn + spin)))

    def card(x, y, material, height=0.003, spin=0):
        flat((CARD[0], CARD[1], height), x, y, MAT_TOP, "paper_white", 0, spin)
        flat((CARD[0] - 0.016, CARD[1] - 0.016, 0.001), x, y, MAT_TOP + height, material, 0, spin)

    flat((0.68, 0.37, 0.006), 0, 0.69, TOP, mat, 0)
    # Il posto del mostro: una cornice chiara attorno alla carta.
    flat((0.156, 0.206, 0.001), 0, 0.69, MAT_TOP, "paper_cream")
    flat((0.14, 0.19, 0.001), 0, 0.69, MAT_TOP + 0.001, mat)
    card(0.26, 0.6, "plastic_purple", 0.045)
    card(0.26, 0.775, "plastic_grey", 0.012, -7)
    card(-0.25, 0.6, "plastic_purple", spin=4)
    flat((0.032, 0.032, 0.032), -0.25, 0.79, MAT_TOP, "plastic_red", 0.005, 20)

    x, y, _ = at(0, 0, 0)
    parts.append(disc(0.2, SEAT - 0.07, SEAT, 0.03, "plastic_shop", (x, y), 16, 2))
    parts.append(disc(0.035, 0.03, SEAT - 0.06, 0.005, "metal_steel", (x, y), 8, 1))
    parts.append(disc(0.17, 0.0, 0.035, 0.015, "metal_steel", (x, y), 16, 1))


for side in (-1, 1):
    player(side, 1, "fabric_shop")
    player(side, -1, "fabric_navy")

table = pipeline.join(parts, "game_table")
pipeline.box_object("game_table_hitbox-colonly", (WIDTH, DEPTH, TOP), (0, 0, 0), "plastic_dark", parent=table)
pipeline.export(
    pipeline.path("assets", "models", "game_table.glb"),
    pipeline.path("blender", "models", "game_table.blend"),
)
