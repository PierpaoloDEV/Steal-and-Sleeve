"""I veicoli di vendita (SPEC §5.2, §12.6), dal pickup scassato all'Astronave: una funzione per modello, col nome
del `.glb`. Ogni salto si deve notare: il pickup è storto e rattoppato, il furgone pulito, il camion alto, il Tir
cromato, poi si vola.

Il davanti (la cabina) è +Y, che in Godot è −Z; dietro (−Y) si carica. Due gemelli stanno affiancati nel garage:
niente è più largo di 2,2 m, e dietro il carico resta il posto per stare in piedi. I nomi fissi sono `Cab` e `Bed`
(le collisioni, che portano i comandi), `Cargo` dentro `Bed`, `Rotor`; ruote, eliche e portelli sono oggetti a
parte col perno al posto giusto.
Lancio: blender -b -P blender/models/vehicles.py [-- pickup van]
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pipeline  # noqa: E402
import shop_kit as kit  # noqa: E402
import vehicle_kit as V  # noqa: E402
from pipeline import rbox  # noqa: E402
from vehicle_kit import CREAM, DARK, GLASS, GOLD, STEEL, TYRE, YELLOW, Hull, lamp, loft, mirrored, part, turned  # noqa: E402

RUST = "plastic_terracotta"


def bodies(cab, bed, load):
    """Le due collisioni, coi misure e centri delle scene di prima, e il carico dentro `Bed`."""
    V.body("Cab", *cab)
    load.parent = V.body("Bed", *bed)


def pickup():
    """Il pickup scassato: tondo, basso e triste. Una portiera di un altro colore, un faro che penzola, ruggine."""
    V.LOW = V.ON_WHEELS
    paint = "paint_faded"
    cabin = Hull([(0.98, 0.5), (1.0, 1.06), (0.7, 1.68), (0.56, 1.76), (-0.2, 1.76), (-0.32, 1.68), (-0.38, 1.06), (-0.38, 0.5)],
                 (0.84, 0.66), 0.5, 1.76, paint, 0.07, 3)
    objs = [cabin.obj, cabin.slope((1.0, 1.1), (0.7, 1.66), GLASS), cabin.slope((-0.38, 1.12), (-0.32, 1.64), GLASS, front=False),
            # cofano bombato, muso e telaio
            loft([(2.1, 0.44, 0.64, 1.0, 0.14), (2.06, 0.54, 0.58, 1.08, 0.18), (1.9, 0.6, 0.55, 1.14, 0.2),
                  (0.9, 0.68, 0.55, 1.18, 0.2)], paint),
            rbox((1.1, 4.1, 0.16), (0, 0, 0.42), 0.03, DARK, segments=1)]
    for s in (-1, 1):
        door = CREAM if s < 0 else paint
        objs += [cabin.side(s, [(0.84, 0.58), (0.86, 1.06), (-0.26, 1.06), (-0.26, 0.58)], door, 0.022, 0.08),
                 cabin.side(s, [(0.82, 1.12), (0.6, 1.62), (-0.2, 1.62), (-0.26, 1.12)], GLASS, 0.012, 0.07),
                 rbox((0.04, 0.2, 0.05), (s * 0.82, -0.1, 0.96), 0, STEEL),
                 # parafanghi tondi, come sulle macchine vecchie
                 loft([(2.12, 0.1, 0.62, 0.8, 0.08), (2.02, 0.16, 0.55, 0.92, 0.12), (1.6, 0.18, 0.6, 1.0, 0.14),
                       (1.0, 0.13, 0.5, 0.86, 0.1), (0.72, 0.06, 0.48, 0.62, 0.05)], paint),
                 V.arch(s * 0.86, -1.4, 0.38, 0.45, 0.28, paint, -8, 188, 0.05),
                 V.well(s, 0.85, -1.4, 0.38, 0.45, 0.38),
                 rbox((0.2, 1.3, 0.05), (s * 0.86, 0.2, 0.45), 0.02, DARK, segments=1)]
        pipeline._place(objs[-4], (s * 0.82, 0, 0))
    # il cassone di assi, con la sponda sinistra più vecchia
    objs += [rbox((1.66, 1.86, 0.1), (0, -1.28, 0.68), 0.02, "wood_walnut", segments=1),
             rbox((1.62, 0.06, 0.5), (0, -0.42, 0.95), 0.02, paint, segments=1)]
    for s in (-1, 1):
        objs += [rbox((0.07, 1.8, 0.4), (s * 0.82, -1.29, 0.9), 0.025, paint, segments=1),
                 rbox((0.12, 1.86, 0.07), (s * 0.82, -1.29, 1.13), 0.025, paint if s > 0 else RUST, segments=1)]
    # ruggine a chiazze: poche e grandi
    objs += [cabin.side(1, [(0.8, 0.6), (0.72, 0.84), (0.44, 0.78), (0.3, 0.86), (0.16, 0.6)], RUST, 0.03, 0.06),
             V.panel([(0.858, y, z) for y, z in V.rounded([(-0.5, 0.74), (-0.52, 1.02), (-0.76, 0.94), (-0.86, 0.76)], 0.05)],
                     (1, 0, 0), 0.006, RUST),
             V.panel([(-0.858, y, z) for y, z in V.rounded([(-1.9, 0.72), (-2.16, 0.72), (-2.16, 1.0), (-1.98, 0.92)], 0.05)],
                     (-1, 0, 0), 0.006, RUST),
             V.panel([(x, y, 1.176 - (y - 0.9) * 0.036) for x, y in V.rounded([(0.1, 1.1), (0.44, 1.0), (0.4, 1.5), (0.22, 1.62)], 0.07)],
                     (0, 0.04, 1), 0.006, RUST)]
    # il muso: griglia, paraurti storto, un faro buono e uno che penzola
    objs += [rbox((0.62, 0.05, 0.24), (0, 2.1, 0.82), 0.03, DARK, segments=1)]
    objs += [rbox((0.05, 0.05, 0.2), (x, 2.125, 0.82), 0, STEEL) for x in (-0.22, -0.11, 0, 0.11, 0.22)]
    objs += lamp(0.7, 2.1, 0.86, 0.13)
    objs += [turned([(0.15, -0.08), (0.15, 0.02), (0.11, -0.01)], (-0.7, 2.09, 0.88), DARK, "+y", 12),
             V.tube([(-0.7, 2.08, 0.88), (-0.7, 2.17, 0.82), (-0.72, 2.16, 0.74)], 0.018, "plastic_red", 5)]
    hang = pipeline.join(lamp(0, 0, 0, 0.12, glass=GLASS), "hang")
    pipeline._place(hang, (0, 0, 0), (-48, 0, 14))
    pipeline._place(hang, (-0.72, 2.12, 0.64))
    bumper = pipeline.join([rbox((1.78, 0.1, 0.15), (0, 0, 0), 0.04, STEEL, segments=1),
                            rbox((0.07, 0.06, 0.24), (0.42, 0.04, 0.02), 0.02, STEEL, segments=1),
                            rbox((0.36, 0.05, 0.13), (-0.2, 0.07, 0.0), 0.01, CREAM, segments=1)], "bumper")
    pipeline._place(bumper, (0, 2.14, 0.47), (0, 5, 0))
    objs += [hang, bumper, rbox((1.7, 0.09, 0.13), (0, -2.2, 0.5), 0.035, STEEL, segments=1),
             # la marmitta tenuta su col filo, l'antenna piegata, lo specchietto superstite
             V.tube([(0.5, -1.6, 0.36), (0.5, -2.1, 0.34), (0.54, -2.28, 0.24)], 0.05, RUST, 8),
             V.tube([(0.62, 0.95, 1.14), (0.64, 0.92, 1.5), (0.72, 0.86, 1.66), (0.7, 0.84, 1.9)], 0.011, DARK, 4),
             pipeline.ball((0.045, 0.045, 0.045), (0.7, 0.84, 1.92), "plastic_red", 8, 6),
             V.tube([(-0.76, 0.76, 1.12), (-0.92, 0.8, 1.2)], 0.015, DARK, 5),
             rbox((0.17, 0.05, 0.13), (-0.93, 0.8, 1.26), 0.02, STEEL, segments=1)]
    for s in (-1, 1):
        objs.append(rbox((0.13, 0.04, 0.11), (s * 0.7, -2.2, 0.64), 0, "plastic_red" if s > 0 else DARK))
    part(objs, "Body")
    # la sponda dietro non chiude più bene: resta socchiusa, col nastro adesivo
    part([rbox((1.56, 0.07, 0.42), (0, 0, 0.21), 0.025, RUST, segments=1), rbox((1.2, 0.03, 0.22), (0, -0.03, 0.21), 0.012, paint, segments=1),
          rbox((0.3, 0.02, 0.07), (-0.5, -0.05, 0.3), 0, CREAM, rot=(0, 24, 0)), rbox((0.3, 0.02, 0.07), (-0.5, -0.052, 0.3), 0, CREAM, rot=(0, -30, 0))],
         "Tailgate", (0, -2.18, 0.72), (9, 2, 0))
    V.wheels(lambda: V.wheel(0.38, 0.24, rim=CREAM, cap=STEEL), [(0.9, 1.5, 0.38), (-0.9, 1.5, 0.38), (0.9, -1.4, 0.38), (-0.9, -1.4, 0.38)])
    bodies(((1.9, 2.4, 1.9), (0, 1.0, 0.95)), ((1.9, 2.0, 1.4), (0, -1.2, 0.7)),
           V.stack(0.74, -0.5, -2.08, 0.735, [0.34, 0.3], 2, 3, seed=4))


def folded_doors(x, y, z, w, h, mat, lean=2.0, window=True):
    """I due portelloni dietro, aperti e piegati lungo i fianchi: il perno è sul cardine."""
    for s, name in ((-1, "DoorL"), (1, "DoorR")):
        objs = [rbox((w, 0.045, h), (-s * w / 2, -0.022, h / 2), 0.02, mat, segments=1),
                rbox((0.04, 0.02, h * 0.5), (-s * w * 0.9, -0.05, h * 0.42), 0, STEEL)]
        objs += [rbox((0.12, 0.02, 0.06), (-s * 0.06, -0.05, h * t), 0, STEEL) for t in (0.15, 0.85)]
        if window:
            objs.append(V.panel([(-s * w * 0.5 + u, -0.045, h * 0.7 + v) for u, v in
                                 V.rounded([(-w * 0.28, -0.17), (w * 0.28, -0.17), (w * 0.28, 0.17), (-w * 0.28, 0.17)], 0.05)], (0, -1, 0), 0.006, GLASS))
        part(objs, name, (s * x, y, z), (0, 0, s * (270 - lean)))


def van():
    """Il furgone: pulito, bianco e blu, col marchio della ditta sui fianchi e le trombe sul tetto."""
    V.LOW = V.ON_WHEELS
    paint, blue = "plastic_white", "plastic_blue"
    cab = Hull([(2.4, 0.42), (2.44, 0.8), (2.36, 1.06), (2.08, 1.2), (1.5, 2.02), (1.32, 2.14), (0.5, 2.14), (0.5, 0.42)],
               (0.95, 0.84), 0.42, 2.14, paint, 0.09, 2)
    objs = [cab.obj, cab.slope((2.06, 1.24), (1.53, 1.98), GLASS, 0.09),
            # il cassone: guscio fuori, orlo e interno
            loft([(0.62, 0.86, 0.52, 2.34, 0.16), (0.52, 0.96, 0.46, 2.44, 0.16), (-2.42, 0.96, 0.46, 2.44, 0.16),
                  (-2.45, 0.94, 0.48, 2.42, 0.15), (-2.45, 0.89, 0.62, 2.34, 0.12), (0.4, 0.89, 0.62, 2.34, 0.12)],
                 paint, [paint, paint, DARK, DARK, "plastic_grey"]),
            rbox((1.5, 4.5, 0.16), (0, 0, 0.42), 0.03, DARK, segments=1)]
    for s in (-1, 1):
        objs += [cab.side(s, [(1.92, 1.28), (1.46, 1.92), (0.76, 1.92), (0.76, 1.28)], GLASS, 0.012, 0.07),
                 cab.side(s, [(1.98, 0.62), (1.98, 1.2), (0.7, 1.2), (0.7, 0.62)], paint, 0.018, 0.08),
                 cab.side(s, [(2.3, 0.9), (2.24, 1.06), (0.5, 1.06), (0.5, 0.9)], blue, 0.026, 0.0),
                 V.panel([(s * 0.959, y, z) for y, z in ((0.5, 0.9), (0.5, 1.06), (-2.4, 1.06), (-2.4, 0.9))], (s, 0, 0), 0.008, blue),
                 rbox((0.05, 0.2, 0.05), (s * 0.95, 0.88, 1.14), 0, DARK),
                 V.tube([(s * 0.9, 1.72, 1.28), (s * 1.02, 1.8, 1.36)], 0.02, DARK, 5),
                 rbox((0.1, 0.07, 0.28), (s * 1.03, 1.82, 1.46), 0.025, DARK, segments=1)]
        for y in (1.75, -1.65):
            objs += [V.well(s, 0.962, y, 0.38, 0.46, 0.38), V.arch(s * 0.98, y, 0.38, 0.45, 0.1, blue, 0, 180, 0.04)]
        objs += V.cards(s, 0.962, -0.42, 1.68, 0.8)
    objs += [rbox((1.96, 0.16, 0.2), (0, 2.42, 0.46), 0.05, blue, segments=1),
             rbox((0.98, 0.05, 0.26), (0, 2.42, 0.84), 0.05, DARK, segments=1)]
    objs += [rbox((0.86, 0.04, 0.035), (0, 2.45, z), 0, STEEL) for z in (0.77, 0.84, 0.91)]
    objs += lamp(0.7, 2.4, 0.86, 0.145) + lamp(-0.7, 2.4, 0.86, 0.145)
    # le due trombe con cui suona prima di partire
    objs.append(rbox((0.5, 0.1, 0.05), (0, 1.0, 2.16), 0, DARK))
    for x in (-0.14, 0.14):
        objs.append(turned([(0.03, -0.2), (0.035, 0.12), (0.06, 0.2), (0.11, 0.26), (0.085, 0.22)], (x, 1.05, 2.25), GOLD, "+y", 10, 50))
    for s in (-1, 1):
        objs.append(rbox((0.09, 0.03, 0.3), (s * 0.89, -2.455, 0.86), 0, "plastic_red"))
    objs.append(rbox((1.7, 0.12, 0.1), (0, -2.5, 0.5), 0.03, DARK, segments=1))
    part(objs, "Body")
    folded_doors(0.965, -2.43, 0.6, 0.9, 1.72, paint)
    V.wheels(lambda: V.wheel(0.38, 0.24, rim=STEEL, cap=blue), [(0.92, 1.75, 0.38), (-0.92, 1.75, 0.38), (0.92, -1.65, 0.38), (-0.92, -1.65, 0.38)])
    bodies(((2.0, 2.2, 2.2), (0, 1.5, 1.1)), ((2.0, 3.0, 2.0), (0, -0.95, 1.4)),
           V.stack(0.85, 0.3, -2.3, 0.63, [0.46, 0.44, 0.42], 2, 3, seed=2, seen_rows=1))


def truck():
    """Il camion: cabina alta e squadrata, cassone di assi, una scritta di lampadine sul tetto."""
    V.LOW = V.ON_WHEELS
    paint = "plastic_orange"
    cab = Hull([(2.6, 0.62), (2.64, 1.5), (2.46, 2.5), (2.3, 2.6), (1.2, 2.6), (1.12, 2.5), (1.12, 0.62)],
               (1.0, 0.93), 0.62, 2.6, paint, 0.09, 2)
    objs = [cab.obj, cab.slope((2.63, 1.58), (2.48, 2.36), GLASS, 0.1),
            rbox((1.1, 5.2, 0.24), (0, -0.05, 0.72), 0.03, DARK, segments=1),
            # visiera, griglia cromata, paraurti a strisce
            rbox((1.86, 0.3, 0.06), (0, 2.58, 2.46), 0.025, DARK, segments=1, rot=(-14, 0, 0)),
            rbox((1.24, 0.08, 0.62), (0, 2.63, 1.12), 0.06, STEEL, segments=1), rbox((1.08, 0.05, 0.48), (0, 2.66, 1.12), 0.04, DARK, segments=1),
            rbox((2.1, 0.2, 0.28), (0, 2.62, 0.6), 0.05, DARK, segments=1)]
    objs += [rbox((1.1, 0.04, 0.05), (0, 2.69, 0.96 + 0.11 * i), 0, STEEL) for i in range(4)]
    for i in range(6):
        x = -0.9 + i * 0.36
        objs.append(V.panel([(x - 0.09, 2.721, 0.52), (x + 0.03, 2.721, 0.52), (x + 0.11, 2.721, 0.68), (x - 0.01, 2.721, 0.68)], (0, 1, 0), 0.004, YELLOW))
    for i in range(5):
        objs.append(V.dome(0.055, 0.08, (-0.6 + i * 0.3, 2.34, 2.6), "emissive_warm", "+z", 6, 0.0))
    objs += [turned([(0.1, 0), (0.1, 0.05), (0.075, 0.06)], (0, 1.75, 2.59), DARK, "+z", 10), V.dome(0.08, 0.15, (0, 1.75, 2.65), "plastic_orange", "+z", 10)]
    for s in (-1, 1):
        objs += [cab.side(s, [(2.5, 1.62), (2.36, 2.34), (1.56, 2.34), (1.56, 1.62)], GLASS, 0.012, 0.08),
                 cab.side(s, [(2.5, 0.96), (2.52, 1.52), (1.5, 1.52), (1.5, 0.96)], paint, 0.02, 0.08),
                 cab.side(s, [(2.56, 1.26), (2.57, 1.4), (1.12, 1.4), (1.12, 1.26)], CREAM, 0.026, 0),
                 rbox((0.05, 0.22, 0.06), (s * 1.0, 1.66, 1.46), 0, STEEL),
                 V.tube([(s * 0.94, 2.5, 2.3), (s * 1.06, 2.62, 2.3), (s * 1.06, 2.62, 1.7), (s * 0.97, 2.56, 1.66)], 0.018, DARK, 5),
                 rbox((0.07, 0.12, 0.4), (s * 1.05, 2.63, 2.0), 0.025, DARK, segments=1),
                 V.well(s, 0.996, 1.8, 0.45, 0.54, 0.62), V.arch(s * 0.98, 1.8, 0.45, 0.53, 0.18, DARK, 0, 180, 0.05),
                 rbox((0.24, 0.42, 0.06), (s * 0.92, 1.18, 0.56), 0.02, STEEL, segments=1)]
        objs += lamp(s * 0.8, 2.62, 1.0, 0.13)
        # serbatoio e parafango delle ruote doppie dietro
        objs += [turned([(0.2, -0.42), (0.22, -0.4), (0.22, 0.4), (0.2, 0.42)], (s * 0.76, 0.35, 0.62), STEEL, "+y", 12),
                 rbox((0.3, 1.86, 0.05), (s * 0.9, -1.84, 0.97), 0.02, DARK, segments=1)]
    objs += [V.tube([(0.86, 1.02, 0.7), (0.86, 1.02, 2.7), (0.86, 0.94, 2.9)], 0.075, STEEL, 8),
             turned([(0.1, 0), (0.1, 0.7)], (0.86, 1.02, 1.5), DARK, "+z", 10)]
    # il cassone di assi coi montanti arancioni
    objs.append(rbox((2.1, 3.66, 0.12), (0, -0.88, 1.04), 0.03, DARK, segments=1))
    for i, z in enumerate((1.26, 1.53, 1.8)):
        wood = "wood_light" if i != 1 else "wood_walnut"
        for s in (-1, 1):
            objs.append(rbox((0.06, 3.6, 0.22), (s * 0.98, -0.88, z), 0.02, wood, segments=1))
        objs.append(rbox((1.98, 0.06, 0.22), (0, 0.9, z), 0.02, wood, segments=1))
    for s in (-1, 1):
        for y in (0.88, -0.88, -2.64):
            objs.append(rbox((0.08, 0.11, 0.98), (s * 1.02, y, 1.5), 0.025, paint, segments=1))
        objs.append(rbox((0.16, 0.05, 0.13), (s * 0.8, -2.72, 0.84), 0, "plastic_red"))
    part(objs, "Body")
    # la sponda abbassata, con le catene
    board = [rbox((1.9, 0.06, 0.2), (0, 0, -0.12), 0.02, "wood_light", segments=1), rbox((1.9, 0.06, 0.2), (0, 0, -0.35), 0.02, "wood_walnut", segments=1)]
    board += [rbox((0.1, 0.08, 0.5), (x, 0, -0.24), 0, paint) for x in (-0.8, 0.8)]
    part(board, "Tailboard", (0, -2.74, 1.06), (-10, 0, 0))
    V.wheels(lambda: V.wheel(0.45, 0.28, rim=CREAM, cap=paint),
             [(s * 0.93, y, 0.45) for y in (1.8, -1.38, -2.32) for s in (1, -1)])
    bodies(((2.1, 1.6, 2.3), (0, 1.85, 1.35)), ((2.1, 3.6, 1.7), (0, -0.9, 1.25)),
           V.stack(0.92, 0.82, -2.6, 1.105, [0.46, 0.44, 0.4], 2, 3, seed=8, seen_rows=1, open_top=True))


def semi():
    """Il Tir: motrice rossa e cromata con le trombe, rimorchio lunghissimo coi ventagli di carte giganti."""
    V.LOW = V.ON_WHEELS
    paint = "plastic_red"
    cab = Hull([(5.3, 0.6), (5.36, 1.7), (5.2, 2.72), (5.02, 2.84), (3.6, 2.84), (3.5, 2.74), (3.5, 0.6)],
               (1.0, 0.94), 0.6, 2.84, paint, 0.09, 2)
    objs = [cab.obj, cab.slope((5.35, 1.8), (5.21, 2.6), GLASS, 0.1),
            loft([(4.75, 0.6, 2.8, 2.9, 0.05), (4.4, 0.84, 2.78, 3.12, 0.1), (3.62, 0.9, 2.78, 3.3, 0.12)], paint),
            rbox((1.0, 8.0, 0.24), (0, 1.2, 0.76), 0.03, DARK, segments=1),
            # la griglia grande, coi denti e lo scudetto d'oro
            rbox((1.3, 0.1, 0.92), (0, 5.34, 1.16), 0.07, STEEL, segments=1), rbox((1.12, 0.05, 0.74), (0, 5.39, 1.16), 0.04, DARK, segments=1),
            rbox((2.1, 0.22, 0.3), (0, 5.36, 0.52), 0.06, STEEL, segments=1),
            rbox((1.84, 0.26, 0.05), (0, 5.36, 2.72), 0, STEEL, rot=(-12, 0, 0))]
    objs += [rbox((0.05, 0.04, 0.7), (-0.44 + i * 0.176, 5.42, 1.16), 0, STEEL) for i in range(6)]
    star = kit.star(0, 1.72, 0.13, 0, 0.03, GOLD)
    pipeline._place(star, (0, 5.36, 0))
    objs.append(star)
    objs += [V.dome(0.05, 0.08, (-0.6 + i * 0.3, 4.86, 2.84), "emissive_warm", "+z", 6, 0.0) for i in range(5)]
    for s in (-1, 1):
        objs += [cab.side(s, [(5.2, 1.84), (5.1, 2.56), (4.4, 2.56), (4.4, 1.84)], GLASS, 0.012, 0.08),
                 cab.side(s, [(5.24, 1.06), (5.26, 1.72), (4.32, 1.72), (4.32, 1.06)], paint, 0.02, 0.08),
                 cab.side(s, [(5.3, 1.4), (5.31, 1.54), (3.5, 1.54), (3.5, 1.4)], "plastic_white", 0.026, 0),
                 cab.side(s, [(5.29, 1.3), (5.29, 1.36), (3.5, 1.36), (3.5, 1.3)], GOLD, 0.024, 0),
                 rbox((0.05, 0.22, 0.06), (s * 1.0, 4.5, 1.64), 0, STEEL),
                 V.tube([(s * 0.9, 3.36, 0.8), (s * 0.9, 3.36, 3.1), (s * 0.9, 3.26, 3.3)], 0.08, STEEL, 6),
                 turned([(0.03, -0.3), (0.035, 0.14), (0.06, 0.24), (0.11, 0.3), (0.08, 0.26)], (s * 0.62, 4.36, 3.02), GOLD, "+y", 8, 50),
                 rbox((0.07, 0.1, 0.42), (s * 1.05, 5.36, 2.2), 0.025, STEEL, segments=1),
                 V.tube([(s * 0.93, 5.2, 2.46), (s * 1.05, 5.36, 2.46)], 0.018, STEEL, 5)]
        objs += lamp(s * 0.8, 5.33, 0.96, 0.13)
        # un parafango solo sopra le due ruote
        objs.append(kit._extrude([[(x, y, z) for y, z in ((5.26, 0.86), (5.02, 1.06), (3.48, 1.06), (3.24, 0.86), (3.24, 0.82), (3.5, 1.0), (5.0, 1.0),
                                                           (5.26, 0.82))] for x in (s * 0.8, s * 1.05)], STEEL))
    # il rimorchio
    objs.append(loft([(3.2, 0.9, 1.02, 3.1, 0.08), (3.14, 0.98, 0.94, 3.2, 0.1), (-2.78, 0.98, 0.94, 3.2, 0.1), (-2.8, 0.96, 0.96, 3.18, 0.09),
                      (-2.8, 0.91, 1.1, 3.1, 0.06), (2.9, 0.91, 1.1, 3.1, 0.06)], "plastic_white",
                     ["plastic_white", "plastic_white", STEEL, STEEL, "plastic_grey"], 3))
    for s in (-1, 1):
        objs.append(V.panel([(s * 0.979, y, z) for y, z in ((3.12, 1.06), (3.12, 1.3), (-2.76, 1.3), (-2.76, 1.06))], (s, 0, 0), 0.008, paint))
        objs.append(V.panel([(s * 0.979, y, z) for y, z in ((3.12, 1.34), (3.12, 1.39), (-2.76, 1.39), (-2.76, 1.34))], (s, 0, 0), 0.008, GOLD))
        objs += V.cards(s, 0.98, 0.7, 2.25, 1.35, ("plastic_red", "plastic_orange", "plastic_leaf", "plastic_blue", "plastic_purple"), 19)
        objs += [rbox((0.05, 2.2, 0.36), (s * 0.94, 0.2, 0.78), 0, STEEL),
                 rbox((0.28, 0.03, 0.34), (s * 0.84, -2.74, 0.36), 0, DARK),
                 rbox((0.07, 0.03, 0.34), (s * 0.93, -2.81, 1.3), 0, "plastic_red")]
    objs.append(rbox((1.9, 0.08, 0.12), (0, -2.8, 0.9), 0.025, STEEL, segments=1))
    part(objs, "Body")
    folded_doors(0.985, -2.79, 1.06, 0.93, 2.06, "plastic_white", 1.2, window=False)
    V.wheels(lambda: V.wheel(0.46, 0.28, rim=STEEL, cap=GOLD),
             [(s * 0.88, y, 0.46) for y in (4.73, 3.77, -1.42, -2.38) for s in (1, -1)])
    bodies(((2.1, 2.0, 2.6), (0, 4.4, 1.5)), ((2.1, 6.0, 2.3), (0, 0.2, 2.1)),
           V.stack(0.87, 2.8, -2.6, 1.11, [0.62, 0.6, 0.58], 2, 3, seed=5, seen_rows=1))


def helicopter():
    """L'elicottero cargo: panciuto, muso di vetro, rampa dietro sotto la coda. Le pale stanno ferme per il lungo,
    così entra nel garage accanto al gemello."""
    V.LOW = -1  # vola: si guarda anche da sotto
    paint = "plastic_green"
    objs = [loft([(2.42, 0.2, 0.86, 1.2, 0.17), (2.3, 0.46, 0.7, 1.45, 0.34), (2.0, 0.68, 0.55, 1.78, 0.5), (1.5, 0.82, 0.46, 2.16, 0.56),
                  (0.8, 0.88, 0.42, 2.34, 0.46), (-1.5, 0.88, 0.44, 2.34, 0.4), (-1.56, 0.85, 0.48, 2.3, 0.38),
                  (-1.56, 0.78, 0.6, 2.2, 0.3), (0.72, 0.78, 0.6, 2.2, 0.3)], paint,
                 [paint] * 5 + [CREAM, CREAM, "plastic_grey"]),
            # la bolla di vetro coi montanti
            pipeline.ball((0.7, 0.84, 0.62), (0, 1.66, 1.62), GLASS, 20, 12),
            V.tube([(0, 1.66 + math.cos(math.radians(a)) * 0.85, 1.62 + math.sin(math.radians(a)) * 0.63) for a in range(-40, 101, 20)], 0.04, paint, 6)]
    for z, colour in ((1.02, CREAM), (0.92, YELLOW)):
        for s in (-1, 1):
            objs.append(V.panel([(s * 0.878, y, h) for y, h in ((0.9, z), (0.9, z + (0.14 if colour == CREAM else 0.06)),
                                                                (-1.5, z + (0.14 if colour == CREAM else 0.06)), (-1.5, z))], (s, 0, 0), 0.008, colour))
    for s in (-1, 1):
        for y in (0.45, -0.15, -0.75):
            objs += [turned([(0.2, -0.02), (0.2, 0.03), (0.15, 0.03)], (s * 0.875, y, 1.6), CREAM, "+x" if s > 0 else "-x", 12),
                     turned([(0.15, 0), (0.15, 0.035)], (s * 0.875, y, 1.6), GLASS, "+x" if s > 0 else "-x", 12)]
        objs += [V.tube([(s * 0.78, 2.3, 0.2), (s * 0.78, 2.12, 0.07), (s * 0.78, 1.8, 0.05), (s * 0.78, -1.3, 0.05)], 0.05, DARK, 8)]
        for y in (1.3, -0.9):
            objs.append(V.tube([(s * 0.78, y, 0.06), (s * 0.6, y, 0.5)], 0.045, STEEL, 6))
        # i due motori sulla schiena
        objs += [loft([(0.98, 0.11, 2.3, 2.52, 0.1), (0.9, 0.17, 2.24, 2.6, 0.16), (-0.2, 0.17, 2.24, 2.6, 0.16), (-0.36, 0.12, 2.3, 2.54, 0.1)], paint),
                 turned([(0.13, -0.03), (0.13, 0.03), (0.1, 0.035)], (0, 0, 0), DARK, "+y", 12), V.tube([(0, 0, 0), (0, -0.16, 0.02), (0, -0.26, 0.08)], 0.09, STEEL, 9)]
        pipeline._place(objs[-3], (s * 0.42, 0, 0))
        pipeline._place(objs[-2], (s * 0.42, 0.97, 2.41))
        pipeline._place(objs[-1], (s * 0.42, -0.3, 2.42))
    # torre del rotore, coda, deriva
    objs += [loft([(0.86, 0.12, 2.3, 2.5, 0.08), (0.66, 0.2, 2.26, 2.74, 0.12), (0.1, 0.2, 2.26, 2.78, 0.12), (-0.5, 0.14, 2.26, 2.5, 0.1)], paint),
             turned([(0.07, 0), (0.07, 0.24)], (0, 0.4, 2.74), STEEL, "+z", 10),
             loft([(-0.7, 0.42, 1.9, 2.42, 0.2), (-1.4, 0.3, 2.04, 2.44, 0.18), (-2.2, 0.15, 2.28, 2.52, 0.1), (-2.62, 0.11, 2.36, 2.56, 0.08)], paint),
             kit.side_plate([(-2.2, 2.44), (-2.44, 3.0), (-2.74, 3.0), (-2.64, 2.38)], -0.035, 0.035, YELLOW),
             kit.plate([(-0.5, 2.44), (0.5, 2.44), (0.5, 2.48), (-0.5, 2.48)], -2.4, -2.14, YELLOW)]
    objs += lamp(0, 2.3, 0.74, 0.09, facing="+y")
    objs += [V.dome(0.05, 0.08, (0.44, -0.9, 2.33), "emissive_red", "+z", 8, 0.02)]
    part(objs, "Body")
    blades = [turned([(0.17, -0.06), (0.17, 0.05), (0.1, 0.12), (0.05, 0.16)], (0, 0, 0), STEEL, "+z", 12)]
    for s in (-1, 1):
        blades += [rbox((0.1, 0.5, 0.05), (0, s * 0.3, 0.02), 0, STEEL),
                   rbox((0.24, 1.2, 0.035), (0, s * 1.05, 0.03), 0.012, DARK, segments=1, rot=(-s * 1.5, 0, 0)),
                   rbox((0.24, 0.28, 0.035), (0, s * 1.77, 0.012), 0.012, YELLOW, segments=1, rot=(-s * 1.5, 0, 0))]
    part(blades, "Rotor", (0, 0.4, 2.98))
    tail = [turned([(0.07, -0.04), (0.07, 0.05), (0.04, 0.07)], (0, 0, 0), STEEL, "+x", 8)]
    for i in range(3):
        blade = rbox((0.025, 0.1, 0.34), (0.03, 0, 0.2), 0.01, CREAM, segments=1)
        pipeline._place(blade, (0, 0, 0), (120 * i, 0, 0))
        tail.append(blade)
    part(tail, "TailRotor", (0.12, -2.56, 2.9))  # sulla deriva, sopra l'alettone
    part([rbox((1.44, 1.0, 0.07), (0, -0.5, 0), 0.02, STEEL, segments=1)]
         + [rbox((1.3, 0.05, 0.03), (0, -0.16 - 0.2 * i, 0.045), 0, YELLOW if i % 2 else DARK) for i in range(5)],
         "Ramp", (0, -1.56, 0.54), (28, 0, 0))
    bodies(((1.6, 2.0, 2.4), (0, 1.5, 1.3)), ((1.6, 2.2, 1.8), (0, -0.5, 1.4)),
           V.stack(0.72, 0.6, -1.45, 0.61, [0.44, 0.42, 0.4], 2, 3, seed=6, seen_rows=1))


def ufo():
    """L'UFO: disco cromato, luci di tutti i colori, un alieno al volante. Il carico fluttua sotto, nel raggio."""
    V.LOW = -1
    disc = [(0.44, 1.5), (0.62, 1.44), (0.8, 1.5), (0.98, 1.66), (1.07, 1.78), (1.07, 1.85), (0.96, 1.94), (0.7, 2.06), (0.56, 2.12), (0.52, 2.12)]
    objs = [turned(disc, (0, 0, 0), STEEL, "+z", 28, 30),
            V.sharp(kit.hoop((0, 0, 1.815), 1.05, 0.045, "plastic_purple", (0, 0, 0), 28), 60),
            V.sharp(kit.hoop((0, 0, 2.12), 0.55, 0.05, GOLD, (0, 0, 0), 24), 60),
            # la bocca del raggio
            turned([(0.42, 1.46), (0.46, 1.36), (0.38, 1.36), (0.34, 1.44)], (0, 0, 0), "plastic_purple", "+z", 20),
            turned([(0.33, 1.42), (0.33, 1.44)], (0, 0, 0), "emissive_cold", "+z", 16)]
    lights = ("plastic_magenta", YELLOW, "plastic_cyan", "plastic_green")
    for i in range(12):
        a = math.tau * (i + 0.5) / 12
        objs.append(pipeline.ball((0.075, 0.075, 0.06), (math.cos(a) * 0.86, math.sin(a) * 0.86, 2.0), lights[i % 4], 8, 5))
        objs.append(pipeline.ball((0.06, 0.06, 0.04), (math.cos(a) * 0.78, math.sin(a) * 0.78, 1.5), "emissive_warm", 6, 4))
    for i in range(3):
        a = math.radians(90 + 120 * i)
        c, d = math.cos(a), math.sin(a)
        objs += [V.tube([(c * 0.7, d * 0.7, 1.52), (c * 0.98, d * 0.98, 0.7), (c * 0.92, d * 0.92, 0.06)], 0.045, STEEL, 7),
                 pipeline.ball((0.07, 0.07, 0.07), (c * 0.98, d * 0.98, 0.7), "plastic_purple", 8, 6),
                 turned([(0.13, 0), (0.13, 0.03), (0.06, 0.08)], (c * 0.92, d * 0.92, 0), DARK, "+z", 10)]
    # l'alieno: testone, occhi neri, antenne; guarda avanti con le mani sul volante
    green = "plastic_green"
    objs += [pipeline.ball((0.2, 0.18, 0.2), (0, 0, 2.14), green, 12, 8), pipeline.ball((0.24, 0.22, 0.21), (0, 0.02, 2.42), green, 16, 10)]
    for s in (-1, 1):
        objs += [pipeline.ball((0.065, 0.05, 0.095), (s * 0.1, 0.2, 2.43), DARK, 10, 7, rot=(0, s * 24, 0)),
                 pipeline.ball((0.02, 0.014, 0.024), (s * 0.085, 0.245, 2.47), "plastic_white", 6, 4),
                 V.tube([(s * 0.18, 0.04, 2.2), (s * 0.24, 0.16, 2.2), (s * 0.14, 0.26, 2.22)], 0.035, green, 6)]
    objs += [V.sharp(kit.hoop((0, 0.28, 2.22), 0.14, 0.022, DARK, (60, 0, 0), 10), 60)]
    part(objs, "Body")
    # la cupola sta a parte: il vetro trasparente si disegna dopo
    part([pipeline.lathe([(0.53, 2.12), (0.52, 2.3), (0.44, 2.5), (0.3, 2.65), (0.13, 2.72)], (0, 0, 0), "glass", 20)], "Dome")
    part([turned([(0.03, 0), (0.03, 0.05)], (0, 0, 0), STEEL, "+z", 8), V.tube([(0, 0, 0), (0, 0, 0.26)], 0.014, STEEL, 5),
          pipeline.ball((0.055, 0.055, 0.055), (0, 0, 0.29), "emissive_red", 8, 6)], "Antenna", (0, 0, 2.71))
    part([turned([(0.66, 0), (0.66, 0.05), (0.62, 0.08), (0.5, 0.08), (0.48, 0.06)], (0, 0, 0), "plastic_purple", "+z", 24),
          turned([(0.46, 0.05), (0.46, 0.075)], (0, 0, 0), "plastic_cyan", "+z", 20)], "Pad")
    floating = []
    spots = [(-0.2, 0.14, 0.3), (0.2, -0.18, 0.38), (0.06, 0.26, 0.64), (-0.24, -0.2, 0.7), (0.24, 0.1, 0.92), (-0.06, -0.02, 1.12), (-0.28, 0.2, 1.06)]
    for i, spot in enumerate(spots):
        k = 0.24 + 0.05 * (i * 3 % 3)
        spin = (18 * ((i * 5) % 4 - 1.5), 16 * ((i * 3) % 4 - 1.5), 40 * i)
        floating.append(((k * 1.15, k, k * 0.86), spot, spin, V.WRAPS[i % 5] if i % 2 else V.CARTON, True))
    bodies(((2.0, 2.0, 1.0), (0, 0, 1.9)), ((1.2, 1.2, 1.2), (0, 0, 0.6)), V.cargo(floating))


def spaceship():
    """L'Astronave: razzo da fumetto con i propulsori ai lati, gli oblò d'oro e la stiva aperta dietro."""
    V.LOW = -1
    white, red = "plastic_white", "plastic_red"
    y = 0.4
    hull = [(0.42, 0.5), (0.6, 0.7), (0.74, 1.1), (0.78, 1.55), (0.72, 2.05), (0.58, 2.5), (0.5, 2.68)]
    objs = [turned(hull, (0, y, 0), white, "+z", 24, 30),
            turned([(0.505, 2.66), (0.38, 2.94), (0.2, 3.2), (0.07, 3.33)], (0, y, 0), red, "+z", 24, 30),
            turned([(0.52, 2.62), (0.54, 2.66), (0.5, 2.72)], (0, y, 0), GOLD, "+z", 24, 30),
            turned([(0.755, 1.02), (0.79, 1.06), (0.8, 1.18), (0.77, 1.22)], (0, y, 0), red, "+z", 24, 30),
            pipeline.ball((0.06, 0.06, 0.06), (0, y, 3.38), GOLD, 10, 7),
            # l'ugello
            turned([(0.3, 0.52), (0.46, 0.3), (0.4, 0.3), (0.24, 0.5)], (0, y, 0), DARK, "+z", 18), ]
    # quattro pinne ricurve su cui sta in piedi
    for i in range(4):
        a = 45 + 90 * i
        fin = kit._extrude([[(0.5 + u, w, z) for u, z in ((0.1, 1.5), (0.42, 1.12), (0.62, 0.6), (0.64, 0.0), (0.48, 0.0), (0.36, 0.42), (0.04, 0.62))]
                            for w in (-0.05, 0.05)], red)
        mod = fin.modifiers.new("bevel", "BEVEL")
        mod.width, mod.segments = 0.02, 1
        mod.limit_method = "ANGLE"
        pipeline._activate(fin)
        pipeline.bpy.ops.object.modifier_apply(modifier=mod.name)
        V.sharp(fin)
        pipeline._place(fin, (0, y, 0), (0, 0, a))
        shoe = turned([(0.11, 0), (0.11, 0.04), (0.06, 0.09)], (1.06, 0, 0), GOLD, "+z", 10)
        pipeline._place(shoe, (0, y, 0), (0, 0, a))
        objs += [fin, shoe]
    # i propulsori ai lati
    for s in (-1, 1):
        x = s * 0.9
        objs += [turned([(0.13, 0.62), (0.17, 0.7), (0.17, 1.66), (0.14, 1.8), (0.07, 1.96)], (x, y, 0), white, "+z", 14, 30),
                 turned([(0.175, 1.6), (0.178, 1.68), (0.145, 1.82), (0.05, 2.02)], (x, y, 0), red, "+z", 14, 30),
                 turned([(0.09, 0.64), (0.15, 0.46), (0.11, 0.46)], (x, y, 0), DARK, "+z", 12),
                 turned([(0.18, 0.86), (0.18, 0.94)], (x, y, 0), GOLD, "+z", 14)]
    # oblò: uno grande davanti, dove sta il pilota, e due sui lati
    for angle, z, r in ((90, 2.1, 0.24), (0, 2.12, 0.16), (180, 2.12, 0.16), (-90, 2.3, 0.17)):
        out = 0.7 if z < 2.2 else 0.64
        port = pipeline.join([turned([(r * 1.35, -0.12), (r * 1.35, 0.02), (r * 1.15, 0.05), (r, 0.03)], (0, 0, 0), GOLD, "+x", 16),
                              V.dome(r, 0.06, (0.03, 0, 0), "glass_glow", "+x", 14, 0.02)], "port")
        pipeline._place(port, (out, 0, 0), (0, -14, 0))
        pipeline._place(port, (0, y, z), (0, 0, angle))
        objs.append(port)
    # la stiva: portale nello scafo, culla coi binari e la passerella
    objs += [rbox((0.96, 0.34, 0.98), (0, -0.28, 0.98), 0.09, GOLD, segments=3), rbox((0.76, 0.05, 0.78), (0, -0.45, 0.98), 0.05, "paint_night", segments=1),
             rbox((1.2, 1.12, 0.1), (0, -1.0, 0.06), 0.03, STEEL, segments=1), rbox((1.06, 0.98, 0.02), (0, -1.0, 0.115), 0, DARK)]
    for s in (-1, 1):
        objs += [rbox((0.07, 1.1, 0.16), (s * 0.57, -1.0, 0.18), 0.025, red, segments=1),
                 V.tube([(s * 0.5, -0.5, 0.12), (s * 0.5, -0.46, 0.55), (s * 0.42, -0.42, 0.6)], 0.035, STEEL, 6),
                 V.dome(0.05, 0.06, (s * 0.57, -1.48, 0.26), "emissive_warm", "+z", 6, 0.0)]
    for i in range(4):
        x = -0.42 + 0.28 * i
        objs.append(V.panel([(x - 0.08, -1.561, 0.03), (x + 0.02, -1.561, 0.03), (x + 0.1, -1.561, 0.09), (x, -1.561, 0.09)], (0, -1, 0), 0.004, YELLOW))
    part(objs, "Body")
    # il portellone, alzato sopra la stiva
    part([rbox((0.84, 0.06, 0.62), (0, -0.0, -0.31), 0.025, white, segments=1), rbox((0.62, 0.03, 0.1), (0, -0.035, -0.4), 0.01, red, segments=1)],
         "Hatch", (0, -0.48, 1.48), (-78, 0, 0))
    bodies(((1.4, 1.4, 3.2), (0, 0.4, 1.7)), ((1.2, 1.1, 1.0), (0, -1.0, 0.5)),
           V.stack(0.5, -0.56, -1.46, 0.13, [0.3, 0.27, 0.24], 2, 2, seed=3))


BUILDERS = [pickup, van, truck, semi, helicopter, ufo, spaceship]

if __name__ == "__main__":
    pipeline.build_all(BUILDERS, {build.__name__: 4000 for build in BUILDERS})
