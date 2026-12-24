"""La strada principale: lampione, arredo dei marciapiedi, cordoli e segnaletica, nastro da inaugurazione.

- `street_lamp`: il palo sul marciapiede, il braccio va verso la strada (+Y, in Godot −Z);
- `street_furniture`: panchine, cestini, idranti, buche delle lettere, paletti e alberelli, già al loro posto
  nelle coordinate della città, un oggetto per gruppo con le sue collisioni. Stanno tutti nella striscia lungo il
  cordolo e lontani dalle porte dei negozi di ogni livello, dove si apre il battente e aspettano i corrieri;
- `street_trim`: cordoli, giunti del lastricato, linee e strisce pedonali, piatti a terra;
- `opening_ribbon`: il nastro delle traverse. `Left` e `Right` hanno il perno sul paletto.
Lancio: blender -b -P blender/models/street.py [-- street_lamp …]
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pipeline  # noqa: E402
import street_kit as kit  # noqa: E402
from street_kit import Batch  # noqa: E402

BUDGET = {"street_lamp": 600, "street_furniture": 7500, "street_trim": 3000, "opening_ribbon": 2300}
IRON = "plastic_dark"
CURB = 5.5  # dal centro della strada al marciapiede (City.STREET_HALF meno 2 m)
ROW = 5.95  # la fila dell'arredo, tra il cordolo e chi passa
STREET = (-13.0, 123.0)
MOUTHS = ((62.0, 1), (114.0, -1))  # gli imbocchi delle traverse: x e da che parte (+Y nord)


def street_lamp():
    b = Batch()
    b.lathe([(0.21, 0), (0.21, 0.08), (0.17, 0.13), (0.13, 0.46), (0.155, 0.52), (0.155, 0.6), (0.075, 0.7),
             (0.058, 3.3), (0.05, 3.62)], (0, 0, 0), IRON, 8)
    b.lathe([(0.1, 0), (0.1, 0.09)], (0, 0, 3.28), "paint_gold", 8)
    b.lathe([(0.03, 0), (0.085, 0.07), (0.05, 0.15), (0.002, 0.22)], (0, 0, 3.6), "paint_gold", 8)
    # Il collo di cigno e, sotto, il ricciolo che lo regge.
    b.tube([(0, 0, 3.42), (0, 0.16, 3.86), (0, 0.42, 4.1), (0, 0.65, 4.08), (0, 0.7, 3.94)], 0.042, IRON, 6)
    b.tube([(0, 0, 2.95), (0, 0.24, 3.12), (0, 0.3, 3.42), (0, 0.2, 3.62)], 0.026, IRON, 4)
    b.lathe([(0.3, -0.02), (0.33, 0), (0.29, 0.07), (0.12, 0.2), (0.07, 0.26)], (0, 0.7, 3.74), IRON, 12)
    b.lathe([(0.075, 0), (0.075, 0.04)], (0, 0.7, 3.97), "paint_gold", 8)
    b.ball((0.17, 0.17, 0.14), (0, 0.7, 3.71), "emissive_warm", 10, 6)
    b.finish("Lamp")


# --- arredo -----------------------------------------------------------------------------------

def bench(b):
    """Panchina di doghe che guarda −Y."""
    for x in (-0.62, 0.62):
        b.prism([(-0.22, 0), (-0.14, 0), (-0.1, 0.36), (0.12, 0.36), (0.16, 0), (0.24, 0), (0.21, 0.42), (0.3, 0.88),
                 (0.23, 0.9), (0.13, 0.46), (-0.24, 0.46)], x - 0.045, x + 0.045, IRON, "x")
    for y in (-0.15, 0.02):
        b.box((0, y, 0.48), (1.6, 0.15, 0.06), "wood_light", 0.018)
    for z, y in ((0.62, 0.165), (0.8, 0.205)):
        b.box((0, y, z), (1.6, 0.055, 0.14), "wood_light", 0.018, rot=(-12, 0, 0))
    return (1.6, 0.56, 0.9)


def bin_(b):
    b.lathe([(0.2, 0.06), (0.25, 0.66)], (0, 0, 0), "paint_wainscot", 10)
    b.lathe([(0.17, 0), (0.17, 0.07)], (0, 0, 0), IRON, 10)
    b.lathe([(0.275, 0), (0.275, 0.07), (0.2, 0.08)], (0, 0, 0.64), "paint_gold", 10)
    b.lathe([(0.27, 0), (0.24, 0.1), (0.05, 0.17)], (0, 0, 0.86), "paint_wainscot", 10)
    for a in (0.6, 2.7, 4.8):
        b.box((math.cos(a) * 0.2, math.sin(a) * 0.2, 0.79), (0.04, 0.04, 0.18), IRON)
    return (0.52, 0.52, 1.0)


def hydrant(b):
    b.lathe([(0.2, 0), (0.2, 0.07), (0.13, 0.09), (0.13, 0.5), (0.17, 0.52), (0.17, 0.58), (0.12, 0.68), (0.03, 0.74)],
            (0, 0, 0), "plastic_red", 10)
    b.lathe([(0.05, 0), (0.05, 0.07)], (0, 0, 0.73), "plastic_glossy_yellow", 6)
    b.lathe([(0.075, -0.25), (0.075, 0.25)], (0, 0, 0.38), "plastic_glossy_yellow", 6, "x")
    b.lathe([(0.1, -0.2), (0.1, -0.1)], (0, 0, 0.36), "plastic_glossy_yellow", 8, "y")
    return (0.42, 0.4, 0.8)


def mailbox(b):
    """Buca rossa col tetto tondo e la fessura crema."""
    b.box((0, 0, 0.3), (0.12, 0.12, 0.6), IRON, 0.02, skip="bt")
    b.box((0, 0, 0.03), (0.34, 0.3, 0.06), IRON, 0.02, skip="b")
    body = kit.rect(0.5, 0.5, 0, 0.82) [:2] + kit.circle(0.25, 6, 0, 1.07, 0, math.pi)
    b.prism(body, -0.19, 0.19, "plastic_red", "y", 0.03)
    b.box((0, -0.19, 1.08), (0.32, 0.04, 0.07), "paint_cream", 0.012)
    b.decal(kit.rect(0.24, 0.025, 0, 1.08), -0.212, IRON)
    b.prism(kit.rect(0.26, 0.17, 0, 0.8), -0.205, -0.18, "paint_cream", "y", 0.01)
    b.prism([(-0.1, 0.76), (0.1, 0.76), (0.1, 0.84), (0, 0.79), (-0.1, 0.84)], -0.212, -0.2, "plastic_red")
    return (0.5, 0.4, 1.32)


def bollard(b):
    b.lathe([(0.13, 0), (0.13, 0.08), (0.085, 0.14), (0.07, 0.62), (0.1, 0.65), (0.1, 0.71)], (0, 0, 0), IRON, 8)
    b.ball((0.09, 0.09, 0.09), (0, 0, 0.79), "paint_gold", 8, 5)
    return (0.24, 0.24, 0.86)


def tree(b, seed=0):
    """Alberello nel vaso quadrato: tre palle di foglie, un po' storte."""
    b.box((0, 0, 0.25), (0.56, 0.5, 0.5), "stone_white", 0.03, skip="b")
    b.box((0, 0, 0.48), (0.64, 0.56, 0.1), "stone_grey", 0.025)
    b.tube([(0, 0, 0.5), (0.03, 0, 1.0), (-0.02, 0.02, 1.7)], [0.06, 0.045, 0.04], "wood_dark", 6)
    for i, (x, y, z, r) in enumerate(((0, 0, 1.95, 0.46), (0.27, 0.03, 1.72, 0.3), (-0.26, -0.04, 1.76, 0.31), (0.05, 0, 2.32, 0.28))):
        b.ball((r, r * 0.9, r * 0.88), (x, y, z), ("palm_green", "fir_green")[(i + seed) % 2], 9, 6)
    return (0.64, 0.56, 0.6)


# Per ogni gruppo: nome e pezzi (cosa, x, lato). Lato −1 a sud (davanti al tuo negozio), +1 a nord. Liberi
# restano le porte, le strisce pedonali e gli alberi degli altri temi (`mountain_decor`, `tropical_decor`…).
GROUPS = {
    "HomeSouth": [(tree, 8.6, -1), (bin_, 9.55, -1), (bench, 12.1, -1)],
    "HomeNorth": [(hydrant, 9.1, 1), (mailbox, 11.7, 1), (tree, 12.9, 1)],
    "First": [(bin_, 35.1, -1), (hydrant, 35.1, 1)],
    "ComicsNorth": [(bollard, 59.2, 1), (bollard, 64.8, 1)],
    "ComicsSouth": [(tree, 57.3, -1), (bench, 58.9, -1), (bin_, 60.05, -1), (mailbox, 64.1, -1)],
    "Third": [(hydrant, 88.9, -1), (bin_, 87.1, 1)],
    "GallerySouth": [(bollard, 111.2, -1), (bollard, 116.8, -1)],
    "GalleryNorth": [(tree, 108.4, 1), (bench, 110.1, 1), (bin_, 111.6, 1)],
}


def street_furniture():
    for name, pieces in GROUPS.items():
        b = Batch()
        boxes = []
        for i, (piece, x, side) in enumerate(pieces):
            # Il fronte guarda la strada, tranne la buca delle lettere, che si usa dal marciapiede.
            away = piece is mailbox
            b.at(x, side * ROW, 0, 180 if (side < 0) != away else 0)
            boxes.append((piece(b, i) if piece is tree else piece(b), x, side * ROW))
        obj = b.finish(name)
        for i, (size, x, y) in enumerate(boxes):
            kit.body(obj, "%sBody%d" % (name, i), size, (x, y, size[2] / 2))


def street_trim():
    b = Batch()
    a, z = STREET
    count = round((z - a) / 2.4)
    step = (z - a) / count
    curb = [(-0.02, 0), (0.0, 0.045), (0.025, 0.06), (0.2, 0.06), (0.2, 0.0)]
    for side in (-1, 1):
        for i in range(count):
            x0, x1 = a + i * step + 0.012, a + (i + 1) * step - 0.012
            rows = [[(x0, side * (CURB + y), h), (x1, side * (CURB + y), h)] for y, h in curb]
            b.sheet(rows[:2], "stone_grey", (0, -side, 0.1))
            b.sheet(rows[1:3], "stone_grey", (0, -side, 1))
            b.sheet(rows[2:4], "stone_grey", (0, 0, 1))
            b.sheet(rows[3:], "stone_grey", (0, side, 0))
            b.flat(kit.rect(0.03, 1.8, x1 + 0.012, side * 6.6), 0.046, "stone_grey")
    for i in range(34):
        x = -10.5 + i * 4.0
        if abs(x) < 9 or any(abs(x - mouth) < 4 for mouth, _ in MOUTHS):
            continue
        b.flat(kit.rect(1.7, 0.16, x, 0), 0.018, "plaster_white")
    for mouth, _ in MOUTHS:
        for i in range(9):
            b.flat(kit.rect(3.4, 0.62, mouth, -4.8 + i * 1.2), 0.018, "plaster_white")
        for side in (-1, 1):
            b.flat(kit.rect(0.35, 4.6, mouth + side * 3.0, side * 2.6), 0.018, "plaster_white")
    for x, y in ((17.5, 2.2), (43.0, -2.6), (73.0, 2.4), (95.0, -2.2)):
        b.flat(kit.circle(0.42, 12, x, y), 0.018, "stone_dark")
        b.flat(kit.circle(0.33, 12, x, y), 0.021, "stone_grey")
        for i in range(3):
            b.flat(kit.rect(0.44, 0.05, x, y - 0.13 + i * 0.13), 0.024, "stone_dark")
    b.finish("Trim")


# --- nastro -----------------------------------------------------------------------------------

POST, HEIGHT = 4.2, 1.05
BALLOONS = ((0, 1.25, 0), (-0.27, 1.0, 0.1), (0.27, 0.98, -0.08), (0.06, 0.8, 0.24), (-0.1, 1.55, -0.12))
COLORS = ("plastic_blue", "plastic_pink", "plastic_green", "plastic_red", "plastic_glossy_yellow")


def opening_ribbon():
    b = Batch()
    for side in (-1, 1):
        b.at(side * POST, 0, 0)
        b.lathe([(0.24, 0), (0.24, 0.04), (0.16, 0.09), (0.05, 0.13), (0.045, 0.62), (0.07, 0.64), (0.07, 0.69), (0.045, 0.71),
                 (0.045, 1.16), (0.08, 1.18), (0.08, 1.22)], (0, 0, 0), "paint_gold", 10)
        b.ball((0.095, 0.095, 0.095), (0, 0, 1.3), "paint_gold", 10, 6)
        b.lathe([(0.06, -0.08), (0.06, 0.08)], (0, 0, HEIGHT), "fabric_tomato", 10)
    b.finish("Posts")
    for name, side in (("Left", 1), ("Right", -1)):
        b = Batch()
        rows = [[], []]
        for i in range(15):
            t = i / 14
            y = math.sin(t * math.pi * 3) * 0.035
            half = 0.085 + 0.012 * math.sin(t * math.pi * 5)
            for row, dz in zip(rows, (-half, half)):
                row.append((side * POST * t, y, dz - 0.06 * math.sin(t * math.pi)))
        b.sheet(rows, "fabric_tomato")
        b.finish(name, location=(-side * POST, 0, HEIGHT))
    b = Batch()
    b.box((0, -0.02, 0), (0.2, 0.17, 0.2), "fabric_red", 0.045)
    for side in (-1, 1):
        loop = [(0.05, 0.0), (0.22, 0.17), (0.46, 0.27), (0.6, 0.18), (0.6, 0.02), (0.44, -0.08), (0.22, -0.04), (0.05, 0.0)]
        for width, grow, mat in ((0.1, 1.0, "fabric_tomato"), (0.085, 0.62, "fabric_red")):
            b.sheet([[(side * x * grow, y, z * grow + 0.02) for x, z in loop] for y in (-width, width)], mat)
        b.prism([(side * 0.02, -0.04), (side * 0.16, -0.06), (side * 0.36, -0.52), (side * 0.24, -0.49), (side * 0.17, -0.6)],
                -0.05, -0.03, "fabric_tomato")
    b.finish("Bow", location=(0, 0, HEIGHT))
    balloons = kit.group("Balloons")
    for n, side in ((1, -1), (2, 1)):
        b = Batch()
        for i, (x, z, y) in enumerate(BALLOONS):
            color = COLORS[(i + n - 1) % 5]
            b.ball((0.19, 0.19, 0.23), (x, -y, z), color, 9, 6)
            b.lathe([(0.045, -0.27), (0.012, -0.2)], (x, -y, z), color, 5)
            b.tube([(x, -y, z - 0.25), (x * 0.4, -y * 0.4, z * 0.4), (0, 0, 0.02)], 0.006, "paper_white", 3, caps=False)
        b.finish("Bunch%d" % n, balloons, (side * POST, 0, 1.28))


if __name__ == "__main__":
    pipeline.build_all([street_lamp, street_furniture, street_trim, opening_ribbon], BUDGET)
