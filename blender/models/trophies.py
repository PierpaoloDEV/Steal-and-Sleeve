"""I modellini degli obiettivi finali sulla Mensola dei trofei (SPEC §2.1 e §12.6): villa, yacht,
castello e isola. Origine a terra al centro della basetta (0,36 × 0,28 m), il fronte è −Y; la targa
d'ottone sta davanti, dove il gioco scrive il nome (`Words`).
Lancio: blender -b -P blender/models/trophies.py [-- trophy_yacht …]
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pipeline  # noqa: E402
import shop_kit as kit  # noqa: E402
from pipeline import ball, lathe, rbox  # noqa: E402

CREAM, WOOD, GOLD = "paint_cream", "wood_walnut", "paint_gold"
TOP = 0.06  # il piano della basetta


def base():
    return [rbox((0.36, 0.28, 0.044), (0, 0, 0.022), 0.008, WOOD, segments=2), rbox((0.33, 0.25, 0.03), (0, 0, 0.045), 0.006, WOOD, segments=1),
            rbox((0.31, 0.012, 0.05), (0, -0.14, 0.03), 0.004, GOLD, segments=1)]


def gable(x, y, z, w, d, h, mat):
    """Tetto a due falde col colmo lungo x."""
    return kit.side_plate([(y - d / 2, z), (y + d / 2, z), (y, z + h)], x - w / 2, x + w / 2, mat)


def windows(points, y, mat="glass_glow", w=0.018, h=0.024):
    return [kit.box(x, z, w, h, y - 0.003, y + 0.002, mat, 0) for x, z in points]


def palm(x, y, z, h, lean=0.02):
    parts = [kit.rod((x, y, z), (x + lean, y, z + h), 0.006, "wood_light", 6)]
    for i in range(6):
        a = i * math.pi / 3
        parts.append(ball((0.034, 0.011, 0.006), (x + lean + math.cos(a) * 0.026, y + math.sin(a) * 0.026, z + h + 0.002), "palm_green", 6, 3,
                          rot=(0, 18, math.degrees(a))))
    return parts


def trophy_villa():
    parts = base() + [lathe([(0.12, 0.0), (0.118, 0.012), (0.095, 0.03)], (0, 0, TOP - 0.004), "plastic_leaf", 20, squash_y=0.86)]
    z = TOP + 0.024
    parts += [rbox((0.12, 0.085, 0.075), (-0.012, 0.02, z + 0.0375), 0.004, "plaster_white", segments=1), gable(-0.012, 0.02, z + 0.073, 0.136, 0.106, 0.045, "roof_terracotta"),
              rbox((0.055, 0.07, 0.05), (0.066, 0.012, z + 0.025), 0.004, CREAM, segments=1), gable(0.068, 0.012, z + 0.048, 0.066, 0.088, 0.03, "roof_terracotta"),
              rbox((0.016, 0.016, 0.05), (-0.045, 0.035, z + 0.11), 0.002, "plastic_terracotta", segments=1),
              kit.box(-0.012, z, 0.026, 0.042, -0.027, -0.02, WOOD, 0.002)]
    parts += windows([(-0.05, z + 0.014), (0.026, z + 0.014), (-0.05, z + 0.048), (-0.012, z + 0.05), (0.026, z + 0.048)], -0.0225) + windows([(0.066, z + 0.014)], -0.023)
    for x in (-0.034, 0.01):
        parts.append(kit.rod((x, -0.042, z), (x, -0.042, z + 0.046), 0.004, CREAM, 8))
    parts += [rbox((0.062, 0.032, 0.006), (-0.012, -0.036, z + 0.048), 0.002, CREAM, segments=1),
              rbox((0.05, 0.03, 0.006), (0.062, -0.058, z - 0.01), 0.002, CREAM, segments=1), rbox((0.042, 0.022, 0.007), (0.062, -0.058, z - 0.0095), 0, "water_lagoon")]
    for x, y in ((-0.092, 0.0), (-0.082, -0.035), (0.1, -0.022)):
        parts.append(ball((0.015, 0.015, 0.018), (x, y, z + 0.0), "palm_green", 8, 6))
    return parts


def trophy_yacht():
    parts = base() + [rbox((0.32, 0.24, 0.014), (0, 0, TOP + 0.004), 0.005, "water_sea", segments=1)]
    z = TOP + 0.01

    def hull(k, z0, z1, mat, grow=1.0):
        deck = [(-0.13, -0.034), (0.05, -0.036), (0.105, -0.02), (0.14, 0.0), (0.105, 0.02), (0.05, 0.036), (-0.13, 0.034)]
        return kit._extrude([[(x * k, y * k, z0) for x, y in deck], [(x * grow, y * grow, z1) for x, y in deck]], mat)

    parts += [hull(0.88, z, z + 0.014, "paint_tomato", 0.92), hull(0.92, z + 0.014, z + 0.044, "plastic_white", 1.0), hull(0.985, z + 0.044, z + 0.048, "wood_light", 0.985),
              rbox((0.13, 0.05, 0.026), (-0.03, 0, z + 0.061), 0.007, "plastic_white", segments=2), rbox((0.132, 0.052, 0.01), (-0.028, 0, z + 0.062), 0.002, "window_pane", segments=1),
              rbox((0.085, 0.042, 0.022), (-0.036, 0, z + 0.084), 0.007, "plastic_white", segments=2), rbox((0.087, 0.044, 0.009), (-0.033, 0, z + 0.085), 0.002, "window_pane", segments=1),
              rbox((0.05, 0.036, 0.005), (-0.04, 0, z + 0.112), 0.002, "paint_tomato", segments=1), kit.rod((-0.04, 0, z + 0.09), (-0.04, 0, z + 0.15), 0.003, "metal_steel", 6),
              kit.plate([(-0.04, z + 0.15), (-0.075, z + 0.14), (-0.04, z + 0.128)], -0.001, 0.001, "paint_tomato"),
              rbox((0.03, 0.03, 0.004), (-0.108, 0, z + 0.05), 0, "water_lagoon")]
    for x, y in ((-0.12, -0.07), (0.05, -0.085), (0.1, 0.07), (-0.05, 0.08)):
        parts.append(rbox((0.05, 0.008, 0.005), (x, y, z + 0.002), 0.002, "plastic_white", segments=1))
    return parts


def trophy_castle():
    parts = base() + [lathe([(0.135, 0.0), (0.125, 0.02), (0.105, 0.032), (0.1, 0.05)], (0, 0, TOP - 0.004), "rock_grey", 11, squash_y=0.84),
                      lathe([(0.1, 0.045), (0.09, 0.052)], (0, 0, TOP - 0.004), "grass_alpine", 11, squash_y=0.84)]
    z = TOP + 0.046
    stone, roof = "stone_white", "paint_tomato"
    parts += [rbox((0.12, 0.012, 0.05), (0, -0.045, z + 0.025), 0.002, stone, segments=1), rbox((0.012, 0.09, 0.05), (-0.06, 0, z + 0.025), 0.002, stone, segments=1),
              rbox((0.012, 0.09, 0.05), (0.06, 0, z + 0.025), 0.002, stone, segments=1), rbox((0.07, 0.05, 0.09), (0, 0.018, z + 0.045), 0.003, stone, segments=1),
              gable(0, 0.018, z + 0.088, 0.078, 0.06, 0.035, roof)]
    for i in range(6):
        parts.append(rbox((0.01, 0.013, 0.01), (-0.045 + i * 0.018, -0.045, z + 0.054), 0, stone))
    for x, y, r, h in ((-0.06, -0.045, 0.017, 0.075), (0.06, -0.045, 0.017, 0.075), (-0.055, 0.045, 0.016, 0.09), (0.05, 0.045, 0.021, 0.14)):
        parts += [lathe([(r, 0.0), (r, h), (r * 1.2, h + 0.006), (r * 1.2, h + 0.014)], (x, y, z), stone, 10),
                  lathe([(r * 1.4, h + 0.013), (r * 0.7, h + 0.013 + r * 1.5), (0.001, h + 0.013 + r * 3.2)], (x, y, z), roof, 10)]
    parts += [kit.rod((0.05, 0.045, z + 0.2), (0.05, 0.045, z + 0.25), 0.002, GOLD, 5), kit.plate([(0.05, z + 0.25), (0.082, z + 0.24), (0.05, z + 0.23)], 0.044, 0.046, "plastic_glossy_yellow"),
              kit.box(0, z, 0.026, 0.03, -0.054, -0.048, WOOD, 0.002), kit.disc(0, z + 0.03, 0.013, -0.054, -0.048, WOOD, 10, 0, math.pi)]
    parts += windows([(-0.02, z + 0.058), (0.02, z + 0.058)], -0.0075, w=0.011, h=0.02)
    for x, y in ((-0.1, -0.02), (0.098, 0.0), (-0.085, 0.045)):
        parts.append(lathe([(0.014, 0.0), (0.007, 0.022), (0.001, 0.045)], (x, y, TOP + 0.03), "fir_green", 8))
    return parts


def trophy_island():
    parts = base() + [rbox((0.32, 0.24, 0.014), (0, 0, TOP + 0.004), 0.005, "water_lagoon", segments=1),
                      lathe([(0.118, 0.0), (0.1, 0.012), (0.075, 0.02)], (0, 0.005, TOP + 0.008), "sand_light", 18, squash_y=0.72),
                      lathe([(0.07, 0.016), (0.055, 0.03), (0.03, 0.036)], (-0.012, 0.016, TOP + 0.008), "grass_alpine", 14, squash_y=0.75)]
    z = TOP + 0.036
    parts += [rbox((0.066, 0.054, 0.006), (-0.008, 0.012, z + 0.01), 0.002, "wood_light", segments=1), rbox((0.054, 0.042, 0.034), (-0.008, 0.014, z + 0.028), 0.002, "wood_bleached", segments=1),
              lathe([(0.052, 0.0), (0.03, 0.022), (0.004, 0.044)], (-0.008, 0.014, z + 0.043), "thatch_straw", 10),
              kit.box(-0.008, z + 0.013, 0.014, 0.024, -0.012, -0.006, WOOD, 0.001)]
    parts += windows([(-0.026, z + 0.024), (0.01, z + 0.024)], -0.0075, w=0.01, h=0.013)
    parts += palm(0.062, 0.004, TOP + 0.024, 0.105, 0.022) + palm(-0.075, 0.02, TOP + 0.022, 0.085, -0.02) + palm(0.045, 0.046, TOP + 0.022, 0.075, 0.012)
    parts.append(rbox((0.022, 0.08, 0.005), (-0.05, -0.078, TOP + 0.022), 0.001, "wood_light", segments=1))
    for y in (-0.06, -0.108):
        for side in (-1, 1):
            parts.append(kit.rod((-0.05 + side * 0.01, y, TOP + 0.005), (-0.05 + side * 0.01, y, TOP + 0.028), 0.002, WOOD, 5))
    parts += [ball((0.026, 0.01, 0.007), (0.035, -0.085, TOP + 0.016), "paint_tomato", 10, 5), kit.rod((0.035, -0.085, TOP + 0.016), (0.035, -0.085, TOP + 0.062), 0.0015, "wood_light", 5),
              kit.plate([(0.037, TOP + 0.024), (0.06, TOP + 0.026), (0.037, TOP + 0.06)], -0.086, -0.084, "plastic_white")]
    return parts


BUDGET = 1500

if __name__ == "__main__":
    wanted = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["trophy_villa", "trophy_yacht", "trophy_castle", "trophy_island"]
    for name in wanted:
        pipeline.empty_scene()
        pipeline.join(globals()[name](), name)
        if pipeline.triangles() > BUDGET:
            raise SystemExit("%s: %d triangoli, il budget è %d" % (name, pipeline.triangles(), BUDGET))
        pipeline.export(pipeline.path("assets", "models", name + ".glb"), pipeline.path("blender", "models", name + ".blend"))
