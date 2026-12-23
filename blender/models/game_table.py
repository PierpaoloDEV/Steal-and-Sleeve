"""Il tavolo dei giocatori in mezzo ai negozi (#154): tondo, su un piede solo, col tappetino da
gioco, e quattro sgabelli bassi attorno. Le carte e i giocatori li mette la scena
(`scenes/city/visual/game_table.tscn`). La collisione è quella del tavolo; ogni giocatore ha la sua.
Lancio: blender -b -P blender/models/game_table.py
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pipeline  # noqa: E402

TOP = 0.66  # altezza del piano
RADIUS = 0.58
SEAT = 0.34  # altezza degli sgabelli
SEAT_AT = 0.9  # distanza degli sgabelli dal centro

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
    disc(RADIUS, TOP - 0.05, TOP, 0.02, "wood_dark", segments=36),
    disc(RADIUS - 0.07, TOP - 0.01, TOP + 0.006, 0.004, "fabric_shop", segments=36, steps=2),
    disc(0.07, 0.05, TOP - 0.04, 0.01, "wood_dark", segments=16),
    disc(0.3, 0.0, 0.06, 0.025, "wood_dark", segments=28),
]
for i in range(4):
    a = math.pi / 2 * i
    at = (math.sin(a) * SEAT_AT, -math.cos(a) * SEAT_AT)
    parts.append(disc(0.2, SEAT - 0.07, SEAT, 0.03, "plastic_shop", at, 16, 2))
    parts.append(disc(0.035, 0.03, SEAT - 0.06, 0.005, "metal_steel", at, 8, 2))
    parts.append(disc(0.17, 0.0, 0.035, 0.015, "metal_steel", at, 16, 2))

# Le carte: il mazzo, gli scarti e quelle giocate davanti a ognuno.
CARD = (0.075, 0.105)
FACES = ("plastic_sky", "plastic_orange", "plastic_leaf", "plastic_pink")


def card(x, y, turn, face, height=0.004, z=TOP + 0.006):
    parts.append(pipeline.rbox((CARD[0], CARD[1], height), (x, y, z + height / 2), 0, "paper_white", rot=(0, 0, turn)))
    parts.append(pipeline.rbox((CARD[0] - 0.014, CARD[1] - 0.014, 0.002), (x, y, z + height + 0.0005), 0, face,
                               rot=(0, 0, turn)))


card(-0.07, 0.02, 8, "plastic_purple", 0.04)
card(0.06, 0.0, -14, "plastic_red", 0.012)
for i in range(4):
    a = math.pi / 2 * i
    for k in range(2):
        side, ahead = (k - 0.5) * 0.12, 0.27
        card(math.sin(a) * ahead + math.cos(a) * side, -math.cos(a) * ahead + math.sin(a) * side,
             math.degrees(a) + (k * 9 - 5), FACES[(i + k * 2) % 4])

table = pipeline.join(parts, "game_table")
pipeline.box_object("game_table_hitbox-colonly", (1.0, 1.0, TOP), (0, 0, 0), "plastic_dark", parent=table)
pipeline.export(
    pipeline.path("assets", "models", "game_table.glb"),
    pipeline.path("blender", "models", "game_table.blend"),
)
