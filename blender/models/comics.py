"""La Via delle fumetterie: tutto quello che si vede è un fumetto uscito dalla pagina.

- `comics_front`: tenda a strisce e insegna a nuvoletta dei negozi. `Wide` è disegnato largo 1 m, il codice lo
  allarga con la facciata e ricolora tutta `Awning`: per questo le strisce crema sono una mesh a parte;
- `comics_street`: la via, nelle coordinate della città (y = −z di Godot). `Passage` tra gli edifici della strada
  principale, `Sign` l'arco sull'imbocco (c'è da quando la via è aperta), `Beyond` la via vera col murale e le due
  edicole. L'imbocco è a y = 7,5, il fondo a y = 121,5.
Lancio: blender -b -P blender/models/comics.py [-- comics_front …]
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pipeline  # noqa: E402
import street_kit as kit  # noqa: E402
from street_kit import Batch  # noqa: E402

BUDGET = {"comics_front": 1200, "comics_street": 12000}
INK, PAPER = "paint_night", "paper_cream"
FLAGS = ("plastic_glossy_yellow", "plastic_blue", "plastic_pink", "plastic_green", "plastic_red", "plastic_purple")
AXIS = 62.0


def mascot(b, x, z, s, y, cape="plastic_red"):
    """L'eroe della via: faccia rosa, maschera nera, ciuffo giallo. Il fronte è −Y, `y` il piano dietro."""
    def at(points):
        return [(x + px * s, z + pz * s) for px, pz in points]

    b.prism(at([(-1.15, -1.15), (-0.75, -0.55), (0.75, -0.55), (1.15, -1.15)]), y - 0.1 * s, y, cape, "y", 0.03 * s)
    b.prism(at(kit.star(0.24, 0, -0.85)), y - 0.14 * s, y - 0.09 * s, "plastic_glossy_yellow")
    b.prism(at(kit.circle(1.07, 22)), y - 0.12 * s, y, INK)
    b.prism(at([(-0.35, 0.8), (-0.75, 1.5), (-0.2, 1.25), (0.1, 1.75), (0.3, 1.22), (0.8, 1.35), (0.5, 0.75)]),
            y - 0.24 * s, y, "plastic_glossy_yellow", "y", 0.04 * s)
    b.prism(at(kit.circle(1.0, 22)), y - 0.2 * s, y - 0.05 * s, "plastic_pink", "y", 0.06 * s)
    mask = [(-1.02, 0.5), (-0.5, 0.58), (0, 0.42), (0.5, 0.58), (1.02, 0.5), (0.96, 0.02), (0.55, -0.16), (0.18, 0.0),
            (0, 0.12), (-0.18, 0.0), (-0.55, -0.16), (-0.96, 0.02)]
    b.prism(at(mask), y - 0.24 * s, y - 0.1 * s, INK, "y", 0.02 * s)
    for side in (-1, 1):
        b.prism(at(kit.oval(0.44, 0.4, 12, 2, side * 0.45, 0.22)), y - 0.27 * s, y - 0.22 * s, PAPER)
        b.prism(at(kit.circle(0.11, 8, side * 0.45 + 0.05, 0.2)), y - 0.29 * s, y - 0.25 * s, INK)
    smile = [(0.45 * math.cos(a), -0.32 + 0.34 * math.sin(a)) for a in [math.pi + i * math.pi / 8 for i in range(9)]]
    b.prism(at(smile), y - 0.225 * s, y - 0.15 * s, INK)
    b.prism(at([(-0.36, -0.36), (0.36, -0.36), (0.3, -0.46), (-0.3, -0.46)]), y - 0.24 * s, y - 0.2 * s, PAPER)


def bubble(b, w, h, x, z, y, deep, tail, rim=0.07):
    """Nuvoletta: ovale bombato con la coda e il bordo d'inchiostro. `tail` è la punta (dx, dz)."""
    for grow, back, mat in ((rim * 2, 0.0, INK), (0, 0.045, PAPER)):
        outline = kit.oval(w + grow, h + grow, 28, 3.6, x, z)
        b.prism(outline, y - deep - back, y, mat, "y", 0.02)
        tx, tz = tail
        k = 1 if tx > 0 else -1
        g = grow / 2
        b.prism([(x + tx * 0.45 - (0.28 + g) * 1, z - h * 0.4), (x + tx * 0.45 + 0.28 + g, z - h * 0.4),
                 (x + tx + k * g, z + tz - g * 1.6)], y - deep - back - 0.002, y, mat)


def comics_front():
    wide = kit.group("Wide")
    # Tenda bombata: colore a tutta larghezza, le strisce crema un dito sopra.
    curve = [(-0.02, 2.98), (-0.34, 2.93), (-0.66, 2.8), (-0.9, 2.62), (-1.0, 2.44)]
    b = Batch()
    b.sheet([[(-0.5, y, z), (0.5, y, z)] for y, z in curve], "fabric_tomato")
    count = 14
    step = 1.0 / count
    for part, mat, lift in (("Awning", "fabric_tomato", 0.0), ("Stripes", "fabric_cream", 0.012)):
        if part == "Stripes":
            b.finish("Awning", wide)
            b = Batch()
        for i in range(count):
            if (i % 2 == 1) != (part == "Stripes"):
                continue
            x0, x1 = -0.5 + i * step, -0.5 + (i + 1) * step
            if part == "Stripes":
                b.sheet([[(x0, y - lift, z + lift), (x1, y - lift, z + lift)] for y, z in curve], mat, (0, -1, 1))
            fringe = [(x0, 2.45), (x1, 2.45)] + [(x0 + step * (0.5 + 0.5 * math.cos(a)), 2.3 - 0.1 * math.sin(a))
                                                 for a in [k * math.pi / 5 for k in range(6)]]
            b.prism(fringe, -1.015, -0.99, mat)
    b.finish("Stripes", wide)
    b = Batch()
    b.box((0, -0.05, 3.03), (1.0, 0.1, 0.1), INK, 0.02)
    b.finish("Rail", wide)
    sign = kit.group("Sign", (0, -0.15, 3.55))
    b = Batch()
    b.prism(kit.burst(6.0, 1.75, 15, 0.78, seed=4), -0.03, 0.08, INK)
    b.prism(kit.burst(5.8, 1.6, 15, 0.78, seed=4), -0.05, 0.06, "plastic_glossy_yellow")
    bubble(b, 4.3, 0.86, 0, 0, 0, 0.05, (1.55, -0.78), 0.05)
    b.finish("Bubble", sign)


# --- la via -----------------------------------------------------------------------------------

def ground(b, y0, y1):
    """Strada, marciapiedi col cordolo e, sull'asfalto, il retino del fumetto: puntini che sfumano."""
    mid = (y0 + y1) / 2
    b.flat(kit.rect(6.1, y1 - y0, AXIS, mid), 0.011, "stone_mauve")
    for side in (-1, 1):
        x = AXIS + side * 4.0
        b.flat(kit.rect(2.0, y1 - y0, x, mid), 0.04, "stone_peach")
        curb = AXIS + side * 3.0
        b.sheet([[(curb, y0, 0), (curb, y1, 0)], [(curb, y0, 0.055), (curb, y1, 0.055)]], "paper_white", (-side, 0, 0))
        b.sheet([[(curb, y0, 0.055), (curb, y1, 0.055)], [(curb + side * 0.18, y0, 0.055), (curb + side * 0.18, y1, 0.055)]],
                "paper_white", (0, 0, 1))
        joints = round((y1 - y0) / 3)
        for i in range(1, joints):
            b.flat(kit.rect(1.8, 0.04, x + side * 0.09, y0 + (y1 - y0) * i / joints), 0.045, "stone_mauve")
    patches = round((y1 - y0) / 16)
    for i in range(patches):
        y = y0 + (y1 - y0) * (i + 0.5) / patches
        mat = ("plaster_coral", "plaster_sun", "plaster_sky")[i % 3]
        for row in range(4):
            r = 0.3 - row * 0.065
            for k in range(6 if row % 2 else 7):
                x = AXIS + (k - (2.5 if row % 2 else 3)) * 0.82
                for s in ((-1, 1) if row else (1,)):
                    b.flat(kit.circle(r, 6, x, y + s * row * 0.62), 0.016, mat)


def cover(b, x, y, z, kind):
    """Copertina gigante appesa: 1,5 × 2,1 m, uguale dalle due parti."""
    back = ("plastic_blue", "plastic_red", "plaster_mint", "plastic_purple", "plastic_glossy_yellow")[kind % 5]
    for turn in (0, 180):
        b.at(x, y, 0, turn)
        b.prism(kit.rect(1.56, 2.16, 0, z, 0.05), -0.035, 0.0, INK)
        b.prism(kit.rect(1.4, 2.0, 0, z, 0.03), -0.05, -0.03, PAPER)
        b.decal(kit.rect(1.28, 1.42, 0, z - 0.23), -0.054, back)
        b.decal(kit.rect(1.28, 0.34, 0, z + 0.74), -0.054, INK if kind % 2 else "plastic_red")
        for i in range(4):  # il titolo, senza lettere: quattro blocchi storti
            b.decal(kit.rect(0.22, 0.2 + 0.05 * (i % 2), -0.42 + i * 0.28, z + 0.74 + 0.02 * (-1) ** i), -0.058,
                    "plastic_glossy_yellow" if kind % 2 else PAPER)
        cz = z - 0.23
        if kind % 5 == 0:
            b.decal(kit.burst(1.25, 1.25, 11, 0.62, 0, cz, 2), -0.058, "plastic_glossy_yellow")
            b.decal(kit.star(0.36, 0, cz), -0.062, "plastic_red")
        elif kind % 5 == 1:
            b.decal([(0.18, cz + 0.62), (-0.42, cz - 0.08), (-0.04, cz - 0.08), (-0.2, cz - 0.62), (0.42, cz + 0.14),
                     (0.05, cz + 0.14)], -0.058, "plastic_glossy_yellow")
        elif kind % 5 == 2:
            b.decal(kit.circle(0.5, 14, 0, cz), -0.058, "plastic_pink")
            b.decal([(-0.5, cz + 0.22), (0.5, cz + 0.22), (0.46, cz - 0.04), (0, cz + 0.04), (-0.46, cz - 0.04)], -0.062, INK)
            for s in (-1, 1):
                b.decal(kit.circle(0.09, 8, s * 0.2, cz + 0.1), -0.066, PAPER)
            b.decal(kit.oval(0.36, 0.12, 8, 2, 0, cz - 0.24), -0.062, INK)
        elif kind % 5 == 3:
            for i in range(3):
                b.decal(kit.circle(0.52 - i * 0.17, 14, 0, cz), -0.058 - i * 0.003, (PAPER, "plastic_red", PAPER)[i])
        else:
            b.decal(kit.oval(1.05, 0.72, 16, 3, 0, cz + 0.12), -0.058, PAPER)
            b.decal([(0.05, cz - 0.15), (0.35, cz - 0.15), (0.38, cz - 0.55)], -0.058, PAPER)
            for i in range(3):
                b.decal(kit.circle(0.085, 8, -0.27 + i * 0.27, cz + 0.12), -0.062, INK)
    b.at()


def hanging(b, y, kinds):
    """Tre copertine appese a un cavo tra i due lati."""
    b.tube([(AXIS - 5.1, y, 7.0), (AXIS, y, 6.82), (AXIS + 5.1, y, 7.0)], 0.02, INK, 4, caps=False)
    for i, kind in enumerate(kinds):
        x = AXIS + (i - 1) * 2.7
        z = 5.6 + (0.12 if i != 1 else 0)
        for dx in (-0.5, 0.5):
            b.tube([(x + dx, y, z + 1.05), (x + dx, y, 6.9)], 0.012, INK, 3, caps=False)
        cover(b, x, y, z, kind)


def newsstand(b, y, x, turn, color, first):
    """Edicola vera: chiosco col tetto a pagoda, tenda, riviste in mostra e la palla in cima."""
    b.at(x, y, 0, turn)
    b.box((0, 0, 0.12), (2.4, 1.2, 0.24), INK, 0.03, skip="b")
    b.box((0, 0.25, 1.1), (2.3, 0.68, 1.9), color, 0.04)
    for side in (-1, 1):
        b.box((side * 1.1, -0.2, 1.1), (0.16, 0.72, 1.9), color, 0.04)
        b.box((side * 1.1, -0.58, 1.1), (0.2, 0.06, 1.96), "paint_gold", 0.02)
    b.box((0, -0.32, 0.5), (2.1, 0.5, 0.6), color, 0.03)
    b.box((0, -0.62, 0.84), (2.36, 0.52, 0.07), "wood_light", 0.02)
    b.decal(kit.rect(2.02, 1.2, 0, 1.45), -0.095, INK)
    # Tetto a due falde curve con la cornice e la palla.
    b.box((0, -0.12, 2.12), (2.66, 1.62, 0.14), "paint_gold", 0.03)
    rows = [(1.36, 0.84, 2.19), (1.0, 0.56, 2.42), (0.55, 0.3, 2.6), (0.3, 0.16, 2.86)]
    k = [[(-w, -d - 0.12, z), (w, -d - 0.12, z), (w, d - 0.12, z), (-w, d - 0.12, z), (-w, -d - 0.12, z)] for w, d, z in rows]
    for i in range(4):
        out = ((0, -1, 1), (1, 0, 1), (0, 1, 1), (-1, 0, 1))[i]
        b.sheet([[row[i], row[i + 1]] for row in k], color, out)
    b.ball((0.2, 0.2, 0.2), (0, -0.12, 3.0), "plastic_glossy_yellow", 10, 6)
    # Tendina a smerli.
    for i in range(8):
        x0 = -1.2 + i * 0.3
        b.sheet([[(x0, -0.8, 2.1), (x0 + 0.3, -0.8, 2.1)], [(x0, -1.12, 1.92), (x0 + 0.3, -1.12, 1.92)],
                 [(x0 + 0.05, -1.14, 1.76), (x0 + 0.25, -1.14, 1.76)]], ("fabric_cream", "fabric_tomato")[i % 2])
    # Riviste: una fila inclinata sul banco e due appese.
    mats = ("plastic_pink", "plastic_blue", "plastic_green", "plastic_glossy_yellow", "plastic_purple", "plastic_red")
    for row, (z, py, tilt, n) in enumerate(((1.1, -0.66, 16, 5), (1.42, -0.16, 0, 6), (1.82, -0.16, 0, 6))):
        for i in range(n):
            px = -0.84 + i * 1.68 / (n - 1)
            mat = mats[(i * 2 + row + first) % 6]
            b.box((px, py, z), (0.3, 0.025, 0.4), mat, rot=(-tilt, 0, 0))
            b.box((px, py - 0.012, z + 0.09), (0.2, 0.02, 0.07), PAPER, rot=(-tilt, 0, 0))
    for i, mat in enumerate(("plastic_blue", "plastic_red", "plastic_green")):
        b.box((-0.75 + i * 0.75, -0.74, 0.92), (0.34, 0.24, 0.1 + 0.04 * i), mat, 0.01)
    b.at()


def mural(b):
    """La pagina gigante sul fondo: quattro vignette in rilievo, l'eroe esce dalla sua."""
    b.at(AXIS, 121.5, 0)
    b.box((0, -0.05, 0.35), (10.0, 0.3, 0.7), "stone_mauve", 0.04)
    b.prism(kit.rect(9.9, 7.9, 0, 4.7), -0.1, 0, INK)
    b.prism(kit.rect(9.6, 7.6, 0, 4.7), -0.14, -0.08, PAPER)
    b.box((0, -0.12, 8.8), (10.2, 0.4, 0.34), "plastic_red", 0.06)

    def panel(x0, x1, z0, z1, mat):
        cx, cz, w, h = (x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0
        b.prism(kit.rect(w + 0.14, h + 0.14, cx, cz), -0.18, -0.12, INK)
        b.prism(kit.rect(w, h, cx, cz), -0.2, -0.16, mat)

    # L'eroe, coi raggi dietro.
    panel(-4.6, 0.7, 2.85, 8.3, "plastic_blue")
    cx, cz = -1.95, 5.35
    box = (-4.6, 0.7, 2.85, 8.3)
    for i in range(12):
        a0, a1 = 2 * math.pi * i / 12, 2 * math.pi * (i + 0.5) / 12
        ray = [(cx, cz)]
        for a in (a0, a1):
            dx, dz = math.cos(a), math.sin(a)
            t = min((box[1] - cx if dx > 0 else box[0] - cx) / dx if abs(dx) > 1e-6 else 99,
                    (box[3] - cz if dz > 0 else box[2] - cz) / dz if abs(dz) > 1e-6 else 99)
            ray.append((cx + dx * t, cz + dz * t))
        b.decal(ray, -0.205, "plaster_sky")
    mascot(b, cx, cz, 1.95, -0.2)
    # Lo scoppio con la stella.
    panel(0.95, 4.6, 5.75, 8.3, "plastic_pink")
    for row in range(3):
        for i in range(7):
            b.decal(kit.circle(0.14 - row * 0.035, 6, 1.25 + i * 0.5, 6.05 + row * 0.42), -0.205, "plastic_red")
    b.prism(kit.burst(3.3, 2.4, 13, 0.66, 2.8, 7.05, 7), -0.27, -0.18, INK)
    b.prism(kit.burst(3.0, 2.15, 13, 0.66, 2.8, 7.05, 7), -0.3, -0.18, "plastic_glossy_yellow")
    b.prism(kit.star(0.72, 2.8, 7.05), -0.37, -0.28, "plastic_red", "y", 0.03)
    # Le carte a ventaglio.
    panel(0.95, 4.6, 2.85, 5.5, "plaster_mint")
    for i, mat in enumerate(("plastic_blue", "plastic_red", "plastic_purple")):
        a = math.radians(24 - i * 24)
        for w, h, back, color in ((1.25, 1.85, -0.27 - i * 0.05, INK), (1.12, 1.72, -0.29 - i * 0.05, PAPER), (0.92, 1.4, -0.3 - i * 0.05, mat)):
            pts = [(2.78 + px * math.cos(a) - (pz + 1.05) * math.sin(a), 3.0 + px * math.sin(a) + (pz + 1.05) * math.cos(a))
                   for px, pz in kit.rect(w, h, 0, 0, 0.05)]
            b.prism(pts, back, back + 0.05, color)
    # La striscia in basso: due nuvolette che si parlano.
    panel(-4.6, 4.6, 1.1, 2.6, "plaster_sun")
    for x, tail, marks in ((-2.4, (-1.1, -0.62), 3), (2.3, (1.2, -0.62), 0)):
        bubble(b, 2.9, 0.86, x, 1.98, -0.18, 0.08, tail, 0.05)
        if marks:
            for i in range(marks):
                b.prism(kit.circle(0.13, 10, x - 0.55 + i * 0.55, 1.98), -0.33, -0.28, "plastic_red")
        else:
            b.prism([(x - 0.12, 2.32), (x + 0.12, 2.32), (x + 0.07, 1.88), (x - 0.07, 1.88)], -0.33, -0.28, "plastic_blue")
            b.prism(kit.circle(0.09, 8, x, 1.74), -0.33, -0.28, "plastic_blue")
    b.at()


def arch(b):
    """L'insegna sull'imbocco: la nuvoletta col nome su uno scoppio, l'eroe che si sporge da un lato."""
    b.at(AXIS, 7.62, 0)
    b.box((0, 0.1, 4.15), (10.0, 0.16, 0.22), INK, 0.03)
    b.prism(kit.burst(9.7, 4.0, 19, 0.76, 0, 4.55, 3), 0.0, 0.1, INK)
    b.prism(kit.burst(9.4, 3.75, 19, 0.76, 0, 4.55, 3), -0.03, 0.05, "plastic_red")
    b.prism(kit.burst(8.0, 2.9, 17, 0.8, 0, 4.5, 5), -0.06, 0.0, "plastic_glossy_yellow")
    bubble(b, 6.0, 1.15, 0.35, 4.12, -0.04, 0.16, (2.3, -1.0), 0.08)
    # Il ventaglio di carte che spunta dietro la nuvoletta.
    for i, mat in enumerate(("plastic_blue", "plastic_red", "plastic_green")):
        a = math.radians(26 - i * 26)
        for w, h, back, color in ((0.86, 1.2, -0.07 - i * 0.03, INK), (0.76, 1.1, -0.08 - i * 0.03, PAPER), (0.62, 0.92, -0.09 - i * 0.03, mat)):
            b.prism([(1.3 + px * math.cos(a) - (pz + 0.75) * math.sin(a), 4.35 + px * math.sin(a) + (pz + 0.75) * math.cos(a))
                     for px, pz in kit.rect(w, h, 0, 0, 0.05)], back, back + 0.04, color)
    mascot(b, -3.0, 5.15, 0.78, -0.08, "plastic_blue")
    b.at()


def comics_street():
    passage = kit.group("Passage")
    b = Batch()
    ground(b, 7.5, 55.5)
    b.finish("PassageGround", passage)
    b = Batch()
    for i, y in enumerate((18, 30.5, 43)):
        b.bunting((AXIS - 5.1, y, 5.55), (AXIS + 5.1, y, 5.55), 0.35, 11, FLAGS, 0.6, i)
    hanging(b, 24.3, (0, 2, 1))
    hanging(b, 37.0, (3, 4, 0))
    b.finish("PassageDecor", passage)
    b = Batch()
    arch(b)
    b.finish("Sign")
    beyond = kit.group("Beyond")
    b = Batch()
    ground(b, 55.5, 121.5)
    b.finish("BeyondGround", beyond)
    b = Batch()
    for i, y in enumerate((59, 68.5, 78, 90, 100, 112)):
        b.bunting((AXIS - 5.1, y, 5.55), (AXIS + 5.1, y, 5.55), 0.35, 11, FLAGS, 0.6, i + 2)
    hanging(b, 73.3, (1, 0, 3))
    hanging(b, 95.0, (4, 2, 1))
    b.finish("BeyondDecor", beyond)
    b = Batch()
    mural(b)
    b.finish("Mural", beyond)
    b = Batch()
    newsstand(b, 118.6, 58.2, 90, "plastic_blue", 0)
    newsstand(b, 118.6, 65.8, -90, "plastic_red", 3)
    b.finish("Newsstands", beyond)


if __name__ == "__main__":
    pipeline.build_all([comics_front, comics_street], BUDGET)
