"""La Ferramenta Industriale, di fronte al tuo negozio: lamiera grigia, giallo da cantiere e strisce di pericolo.

- `hardware_store`: facciata, arredo dell'interno e bancone. La facciata è a y = 0 e guarda −Y; niente sporge più
  di 20 cm, lì c'è il marciapiede. `Lamps` e `Glass` sono a parte perché in Godot non fanno ombra. Muri laterali,
  fondo e tetto pieni restano scatole della scena;
- `hardware_shutter`: la saracinesca chiusa di giorno, col centro nell'origine;
- `hardware_lights`: quello che fa luce. In Godot sta sotto `Lamp`, che la città accende solo la sera.
Lancio: blender -b -P blender/models/hardware_store.py [-- hardware_store …]
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pipeline  # noqa: E402
import street_kit as kit  # noqa: E402
from street_kit import Batch  # noqa: E402

BUDGET = {"hardware_store": 11000, "hardware_shutter": 500, "hardware_lights": 1500}
YELLOW, BLACK, SHEET, IRON = "paint_shop_6", "paint_night", "plastic_grey", "plastic_dark"
WINDOWS = ((-6.9, -2.1), (2.1, 6.9))
SILL, TOP = 0.95, 3.05
GAP = 0.01  # quanto il muro sta dietro la lamiera: sullo stesso piano sfarfallano
TRANSOM = SILL + (TOP - SILL) * 0.68
SIGN_Z, SIGN_W, SIGN_H = 4.2, 9.0, 1.15
LAMPS = [(x, y) for y in (4.0, 9.0) for x in (-4.0, 0.0, 4.0)]
LAMP_Z = 4.0


def sheet_metal(b, x0, x1, z0, z1, y=0.0):
    """Lamiera grecata verticale: onda larga, che si legge dalla strada."""
    count = max(1, round((x1 - x0) / 0.42))
    step = (x1 - x0) / count
    low, high = [], []
    for i in range(count):
        for t, d in ((0, 0), (0.42, 0), (0.54, 0.05), (0.88, 0.05), (1.0, 0)):
            if t == 1.0 and i < count - 1:
                continue
            low.append((x0 + (i + t) * step, y - d, z0))
            high.append((x0 + (i + t) * step, y - d, z1))
    b.sheet([low, high], SHEET, (0, -1, 0))


def hazard(b, x0, x1, z, h, y, lean=1.0):
    """Fascia gialla con le strisce nere oblique."""
    count = max(1, round((x1 - x0) / (h * 1.7)))
    step = (x1 - x0) / count
    b.decal([(x0, z), (x1, z), (x1, z + h), (x0, z + h)], y, YELLOW)
    for i in range(count):
        a = x0 + (i + 0.12) * step
        w = step * 0.42
        tilt = min(step - w - step * 0.14, h * 0.9) * lean
        b.decal([(a, z), (a + w, z), (a + w + tilt, z + h), (a + tilt, z + h)], y - 0.003, BLACK)


def wrench(length, x=0.0, z=0.0):
    """Chiave inglese in piedi, col centro in (x, z)."""
    r = length * 0.17
    top = length / 2 - r
    neck = r * 0.42
    out = [(x + neck, z - top + r * 0.8), (x + neck, z + top - r * 0.8)]
    out += [(x + math.cos(a) * r, z + top + math.sin(a) * r) for a in (-0.5, 0.2, 0.9)]
    out += [(x + r * 0.38, z + top + r * 1.1), (x + r * 0.38, z + top + r * 0.1), (x - r * 0.38, z + top + r * 0.1),
            (x - r * 0.38, z + top + r * 1.1)]
    out += [(x - math.cos(a) * r, z + top + math.sin(a) * r) for a in (0.9, 0.2, -0.5)]
    out += [(x - neck, z + top - r * 0.8), (x - neck, z - top + r * 0.8)]
    return out + [(x + math.cos(a) * r, z - top + math.sin(a) * r)
                  for a in [math.pi - 0.6 + i * (math.pi + 1.2) / 7 for i in range(8)]]


def facade(b):
    # Corpo del muro, dietro la lamiera: un telaio attorno alle finestre e alla porta.
    for side in (-1, 1):
        x0, x1 = sorted((side * 1.2, side * 8.0))
        w0, w1 = sorted((side * 2.1, side * 6.9))
        mid, wide = (x0 + x1) / 2, x1 - x0
        b.box((mid, 0.1 + GAP / 2, SILL / 2), (wide, 0.2 - GAP, SILL), "stone_white")
        b.box((mid, 0.1 + GAP / 2, (TOP + 5) / 2), (wide, 0.2 - GAP, 5 - TOP), "stone_white")
        for a, c in ((x0, w0), (w1, x1)):
            b.box(((a + c) / 2, 0.1 + GAP / 2, (SILL + TOP) / 2), (c - a, 0.2 - GAP, TOP - SILL), "stone_white", skip="bt")
        b.box((mid, -0.045, 0.3), (wide - 0.04, 0.11, 0.6), "stone_dark", 0.025, skip="br")
        sheet_metal(b, x0, x1, 0.6, SILL)
        for a, c in ((x0, w0), (w1, x1)):
            sheet_metal(b, a, c, SILL, TOP)
        sheet_metal(b, x0, x1, TOP, 5.0)
        # Finestrone da officina: telaio giallo, quadrotti di ferro.
        cx, w = (w0 + w1) / 2, w1 - w0
        for z in (SILL, TOP):
            b.box((cx, 0.02, z), (w + 0.28, 0.24, 0.16), YELLOW, 0.025)
        for x in (w0, w1):
            b.box((x, 0.02, (SILL + TOP) / 2), (0.16, 0.22, TOP - SILL), YELLOW, 0.025, skip="bt")
        for i in range(1, 4):
            b.box((w0 + w * i / 4, 0.05, (SILL + TOP) / 2), (0.06, 0.07, TOP - SILL), IRON, skip="bt")
        b.box((cx, 0.05, TRANSOM), (w, 0.07, 0.06), IRON)
        # Pilastri gialli col bullone, in fondo e accanto alla porta.
        for x, wp in ((side * 7.72, 0.56), (side * 1.42, 0.44)):
            tall = 5.0 if wp > 0.5 else 3.2
            b.box((x, -0.065, 0.4 + tall / 2 - 0.2), (wp, 0.15, tall - 0.4), YELLOW, 0.04, skip="r")
            foot = min(abs(x) + wp / 2 + 0.05, 8.0)
            b.box((side * (foot - wp / 2 - 0.05), -0.04, 0.26), (wp + 0.1, 0.24, 0.52), "stone_grey", 0.04, skip="br")
            hazard(b, x - wp / 2 + 0.05, x + wp / 2 - 0.05, 0.62, 0.7, -0.1405)
            for z in (1.6, tall - 0.35):
                b.lathe([(0.075, 0), (0.075, -0.03), (0.04, -0.05)], (x, -0.135, z), IRON, 6, "y")
    # Sopra la porta: architrave e cassonetto della saracinesca.
    b.box((0, 0.1 + GAP / 2, 3.8), (2.4, 0.2 - GAP, 2.4), "stone_white")
    sheet_metal(b, -1.2, 1.2, 3.1, 5.0)
    b.box((0, -0.03, 2.9), (3.36, 0.24, 0.62), YELLOW, 0.05)
    hazard(b, -1.5, 1.5, 2.72, 0.36, -0.1505)
    # La fascia di pericolo corre da un capo all'altro sotto l'insegna.
    for x0, x1 in ((-7.44, -1.7), (1.7, 7.44)):
        b.box(((x0 + x1) / 2, -0.03, 3.36), (x1 - x0, 0.16, 0.3), YELLOW, 0.02, skip="r")
        hazard(b, x0, x1, 3.22, 0.28, -0.1105, 1 if x0 < 0 else -1)
    b.box((0, 0.0, 5.06), (16.0, 0.32, 0.2), YELLOW, 0.04)
    # Insegna: il cartello nero col bordo giallo, l'ingranaggio e la chiave ai lati.
    b.prism(kit.rect(SIGN_W, SIGN_H, 0, SIGN_Z, 0.14), -0.1, 0.0, YELLOW, "y", 0.03)
    b.prism(kit.rect(SIGN_W - 0.2, SIGN_H - 0.2, 0, SIGN_Z, 0.1), -0.115, -0.09, BLACK)
    for side in (-1, 1):
        b.prism(kit.gear(0.62, 9, side * 5.35, SIGN_Z), -0.17, 0.0, IRON if side > 0 else YELLOW, "y", 0.03)
        b.prism(kit.circle(0.36, 14, side * 5.35, SIGN_Z), -0.185, -0.16, BLACK if side < 0 else YELLOW)
    b.prism(kit.circle(0.15, 10, -5.35, SIGN_Z), -0.195, -0.18, YELLOW)
    b.prism(wrench(0.62, 5.35, SIGN_Z), -0.197, -0.18, BLACK)


def crate(b, x, y, z, w, d, h, color):
    b.box((x, y, z + h / 2), (w, d, h), color, 0.03, skip="b")
    b.box((x, y, z + h - 0.05), (w + 0.05, d + 0.05, 0.09), color, 0.02)
    b.box((x, y, z + h + 0.002), (w - 0.1, d - 0.1, 0.02), IRON)


def belt_roll(b, x, y, z, r):
    """Rotolo di nastro trasportatore in piedi."""
    b.lathe([(r, -0.16), (r, 0.16)], (x, y, z + r), "rubber_dark", 14, "x")
    b.lathe([(r * 0.5, -0.175), (r * 0.5, 0.175)], (x, y, z + r), YELLOW, 10, "x")


def can(b, x, y, z, color):
    b.lathe([(0.15, 0), (0.15, 0.32)], (x, y, z), color, 10)
    b.lathe([(0.16, 0.3), (0.16, 0.34), (0.12, 0.35)], (x, y, z), "paint_steel", 10)


def rack(b, side):
    """Scaffalatura pesante lungo il muro, 0,9 × 2,4 × 7 m come la sua collisione."""
    b.at(side * 7.2, 5.5, 0, 0)
    for y in (-3.44, 0.0, 3.44):
        for x in (-0.4, 0.4):
            b.box((x, y, 1.2), (0.09, 0.09, 2.4), "plastic_blue", skip="bt")
    for z in (0.15, 1.25, 2.33):
        b.box((0, 0, z), (0.88, 7.0, 0.05), "paint_steel")
        for x in (-0.43, 0.43):
            b.box((x, 0, z - 0.01), (0.04, 7.0, 0.13), "plastic_orange")
    low, high = 0.18, 1.28
    crate(b, 0, -2.6, low, 0.72, 1.2, 0.6, "plastic_orange")
    crate(b, 0, 0.75, low, 0.72, 1.0, 0.45, "plastic_grey")
    belt_roll(b, 0, -1.2, low, 0.42)
    belt_roll(b, 0, 2.3, low, 0.45)
    crate(b, 0, -2.0, high, 0.72, 0.9, 0.5, "plastic_green")
    crate(b, 0, 2.8, high, 0.72, 1.0, 0.55, "plastic_blue")
    for i, color in enumerate(("plastic_red", "plastic_glossy_yellow", "plastic_blue", "plastic_green")):
        can(b, -side * (0.12 if i % 2 else 0.2), -0.95 + i * 0.38, high, color)
    b.prism(kit.gear(0.38, 9, 1.55, high + 0.38), -0.1, 0.1, "paint_steel", "x", 0.03)
    b.prism(kit.circle(0.14, 10, 1.55, high + 0.38), -0.12, 0.12, IRON, "x")
    belt_roll(b, 0, -2.7, 2.36, 0.33)
    crate(b, 0, -0.9, 2.36, 0.7, 1.3, 0.45, "plastic_orange")
    crate(b, 0, 1.9, 2.36, 0.7, 0.9, 0.4, "plastic_glossy_yellow")
    b.at()


def tool_wall(b):
    """Il pannello degli attrezzi sul fondo, dietro il bancone: grandi, uno per tipo."""
    y = 11.8
    b.prism(kit.rect(6.0, 2.3, 0, 2.55, 0.1), y - 0.08, y, "wood_cork", "y", 0.02)
    for x in (-3.0, 3.0):
        b.box((x, y - 0.06, 2.55), (0.12, 0.12, 2.4), YELLOW, 0.02)
    for z in (1.4, 3.7):
        b.box((0, y - 0.06, z), (6.12, 0.12, 0.12), YELLOW, 0.02)
    f, k = y - 0.17, y - 0.08
    for x, size in ((-2.45, 1.5), (-1.95, 1.15), (-1.55, 0.85)):
        b.prism(wrench(size, x, 2.75), f, k, "paint_steel", "y", 0.02)
    # Martello, sega, cacciaviti, livella.
    b.box((-0.75, f, 2.45), (0.12, 0.1, 1.2), "wood_light", 0.03)
    b.box((-0.75, f - 0.02, 3.1), (0.62, 0.16, 0.24), IRON, 0.04)
    b.prism([(-0.1, 3.05), (1.35, 3.0), (1.35, 2.82), (-0.1, 2.45)], f + 0.02, k, "paint_steel", "y", 0.01)
    b.prism(kit.rect(0.42, 0.62, -0.22, 2.75, 0.1), f, k, "plastic_orange", "y", 0.03)
    b.box((0.6, f, 1.95), (1.5, 0.1, 0.2), YELLOW, 0.03)
    b.prism(kit.circle(0.07, 8, 0.6, 1.95), f - 0.06, f - 0.04, "plastic_leaf")
    for i, color in enumerate(("plastic_red", "plastic_blue", "plastic_green")):
        x = 1.75 + i * 0.42
        b.lathe([(0.09, 0), (0.1, 0.4), (0.05, 0.46)], (x, f - 0.02, 2.85), color, 8)
        b.box((x, f - 0.02, 2.5), (0.05, 0.05, 0.75), "paint_steel")


def interior(b):
    # Pavimento di cemento col percorso giallo verso il bancone e il riquadro di pericolo davanti.
    b.flat(kit.rect(15.6, 11.6, 0, 6.0), 0.02, "stone_grey")
    for x in (-2.3, 2.3):
        b.flat(kit.rect(0.14, 6.6, x, 4.0), 0.026, YELLOW)
    for i in range(10):
        a = -2.2 + i * 0.44
        b.flat([(a, 7.1), (a + 0.22, 7.1), (a + 0.44, 7.45), (a + 0.22, 7.45)], 0.026, YELLOW if i % 2 else BLACK)
    # Zoccolatura gialla sui muri.
    for side in (-1, 1):
        b.box((side * 7.78, 6.0, 1.0), (0.05, 11.6, 0.14), YELLOW)
    # Capriate gialle: due correnti e i diagonali.
    for y in (1.5, 6.5, 11.0):
        for z in (4.32, 4.86):
            b.box((0, y, z), (15.6, 0.14, 0.12), YELLOW)
        for i in range(12):
            x0, x1 = -7.8 + i * 1.3, -7.8 + (i + 1) * 1.3
            z0, z1 = (4.32, 4.86) if i % 2 else (4.86, 4.32)
            b.tube([(x0, y, z0), (x1, y, z1)], 0.035, YELLOW, 4, caps=False)
    for side in (-1, 1):
        rack(b, side)
        # Le mensole dietro i finestroni: è la merce che si vede dalla strada.
        x = side * 4.5
        b.box((x, 0.38, SILL + 0.04), (4.7, 0.4, 0.06), "wood_light", 0.015)
        z = SILL + 0.07
        b.prism(kit.gear(0.4, 9, x - 1.8, z + 0.4), 0.3, 0.46, "paint_steel", "y", 0.03)
        b.prism(kit.circle(0.15, 10, x - 1.8, z + 0.4), 0.28, 0.48, IRON)
        belt_roll(b, x + 1.85, 0.46, z, 0.34)  # il vetro è a 0,07: più avanti lo buca
        b.box((x - 0.75, 0.38, z + 0.18), (0.75, 0.32, 0.34), "plastic_red", 0.04)
        b.box((x - 0.75, 0.38, z + 0.46), (0.3, 0.06, 0.06), IRON)
        for dx in (-0.12, 0.12):
            b.box((x - 0.75 + dx, 0.38, z + 0.4), (0.05, 0.06, 0.12), IRON)
        for i, color in enumerate(("plastic_blue", "plastic_glossy_yellow", "plastic_green")):
            can(b, x + 0.15 + i * 0.4, 0.4, z, color)
    # Al muro di fondo, ai lati degli attrezzi: nastri di scorta e ingranaggi.
    for x, z, r in ((-4.6, 2.9, 0.55), (-5.85, 2.65, 0.42)):
        b.lathe([(r, -0.3), (r, 0)], (x, 11.8, z), "rubber_dark", 14, "y")
        b.lathe([(r * 0.5, -0.32), (r * 0.5, 0)], (x, 11.8, z), YELLOW, 10, "y")
    for x, z, r, teeth, mat in ((4.45, 2.6, 0.62, 10, "paint_steel"), (5.5, 3.12, 0.5, 8, "plastic_orange")):
        b.prism(kit.gear(r, teeth, x, z), 11.6, 11.8, mat, "y", 0.03)
        b.prism(kit.circle(r * 0.36, 10, x, z), 11.57, 11.62, IRON)
    tool_wall(b)


def counter(b):
    b.at(0, 8.5, 0)
    b.box((0, 0.02, 0.08), (3.4, 0.7, 0.16), IRON, skip="b")
    b.box((0, 0, 0.56), (3.6, 0.78, 0.84), YELLOW, 0.05)
    hazard(b, -1.72, 1.72, 0.74, 0.2, -0.3905)
    for i in range(3):
        b.box((-1.16 + i * 1.16, -0.4, 0.42), (1.0, 0.04, 0.42), SHEET, 0.015)
    b.box((0, 0, 1.02), (3.8, 0.9, 0.08), "paint_steel", 0.03)
    # Cassa, morsa e campanello.
    b.prism([(-0.26, 1.06), (0.26, 1.06), (0.26, 1.2), (0.05, 1.42), (-0.26, 1.42)], 0.85, 1.4, IRON, "x", 0.02)
    b.box((1.12, 0.12, 1.52), (0.42, 0.06, 0.2), "plastic_leaf", 0.02)
    b.box((-1.3, 0, 1.12), (0.3, 0.36, 0.12), "plastic_blue", 0.03)
    for y, h in ((-0.16, 0.26), (0.08, 0.26)):
        b.box((-1.3, y, 1.24), (0.34, 0.12, h), "plastic_blue", 0.03)
    b.tube([(-1.3, -0.36, 1.26), (-1.3, 0.3, 1.26)], 0.03, "paint_steel", 6)
    b.box((-1.3, -0.36, 1.26), (0.3, 0.04, 0.04), "paint_steel")
    b.lathe([(0.1, 0), (0.1, 0.03), (0.075, 0.08), (0.0, 0.11)], (0, -0.2, 1.06), "paint_gold", 10)
    b.at()


def hardware_store():
    b = Batch()
    facade(b)
    b.finish("Facade")
    b = Batch()
    interior(b)
    counter(b)
    b.finish("Interior")
    b = Batch()
    for x, y in LAMPS:
        b.tube([(x, y, LAMP_Z + 0.36), (x, y, 4.98)], 0.018, IRON, 4, caps=False)
        b.lathe([(0.4, -0.02), (0.42, 0), (0.36, 0.12), (0.12, 0.28), (0.08, 0.38)], (x, y, LAMP_Z), YELLOW, 14)
    b.finish("Lamps")
    b = Batch()
    for x0, x1 in WINDOWS:
        b.decal([(x0, SILL), (x1, SILL), (x1, TOP), (x0, TOP)], 0.07, "glass_clear")
    b.finish("Glass")


def hardware_shutter():
    """Saracinesca di lamiera, 2,4 × 2,6 m, con la barra a strisce e il lucchetto."""
    b = Batch()
    count = 9
    h = (2.6 - 0.3) / count
    for i in range(count):
        z = -1.0 + i * h
        b.prism([(-0.03, z), (-0.065, z + h * 0.2), (-0.065, z + h * 0.72), (-0.03, z + h * 0.95), (0.03, z + h), (0.03, z)],
                -1.2, 1.2, "paint_steel", "x")
    b.box((0, -0.02, -1.15), (2.4, 0.14, 0.3), YELLOW, 0.03)
    hazard(b, -1.16, 1.16, -1.27, 0.24, -0.0905)
    b.hoop((0, -0.09, -0.93), 0.07, 0.02, IRON, "y", 8, 4, math.pi, 0)
    b.box((0, -0.1, -1.0), (0.24, 0.08, 0.2), "paint_gold", 0.03)
    b.finish("Shutter")


def hardware_lights():
    b = Batch()
    for x, y in LAMPS:
        b.ball((0.2, 0.2, 0.16), (x, y, LAMP_Z + 0.02), "emissive_warm", 10, 6)
    # La cornice di lampadine dell'insegna: la sera è l'unica accesa della strada.
    wide, tall = SIGN_W / 2 - 0.05, SIGN_H / 2 - 0.05
    spots = [(-wide + 0.2 + i * (2 * wide - 0.4) / 15, s * tall) for i in range(16) for s in (-1, 1)]
    for x, z in spots:
        b.ball((0.075, 0.05, 0.075), (x, -0.12, SIGN_Z + z), "emissive_warm", 5, 3)
    # I vetri alti dei finestroni, smerigliati: accesi si vedono da un capo all'altro della strada.
    for x0, x1 in WINDOWS:
        b.decal([(x0, TRANSOM), (x1, TRANSOM), (x1, TOP), (x0, TOP)], 0.09, "emissive_sign")
    b.finish("Lights")


if __name__ == "__main__":
    pipeline.build_all([hardware_store, hardware_shutter, hardware_lights], BUDGET)
