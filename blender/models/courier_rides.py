"""I mezzi del Corriere (SPEC §9.5.1, §12.6): bicicletta, motorino, drone e drone cargo. Una funzione per modello,
col nome del `.glb`.

Il davanti è +Y (in Godot −Z). Le ruote, la pedivella e le eliche sono oggetti a parte col perno al centro, e stanno
subito sotto la radice: `StreetCourier` cerca lì `Wheel…`, `Rotor…`, `Crank` e `Cargo`. Le misure sono quelle dei
segnaposto delle scene (mani, piedi, sella del Corriere): se sposti un pezzo sposta anche loro.
Bici e motorino hanno l'origine a terra, i droni al centro del corpo.
Lancio: blender -b -P blender/models/courier_rides.py [-- drone]
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pipeline  # noqa: E402
import shop_kit as kit  # noqa: E402
import vehicle_kit as V  # noqa: E402
from pipeline import ball, rbox  # noqa: E402
from vehicle_kit import CREAM, DARK, GOLD, STEEL, TYRE, YELLOW, Hull, lamp, loft, part, turned  # noqa: E402


def tyre(r, thick, at, name, spokes, rim=STEEL, sides=22):
    """Ruota sottile coi raggi, che gira su X; un catarifrangente giallo fa vedere che gira."""
    objs = [V.sharp(kit.hoop((0, 0, 0), r - thick, thick, TYRE, (0, 90, 0), sides), 70),
            turned([(thick * 1.1, -0.06), (thick * 1.1, 0.06)], (0, 0, 0), rim, "+x", 8)]
    for i in range(spokes):
        a = math.pi * i / spokes
        y, z = math.cos(a) * (r - thick), math.sin(a) * (r - thick)
        objs.append(kit.rod((0, -y, -z), (0, y, z), 0.009, rim, 4))
    objs.append(rbox((0.03, 0.07, 0.04), (0, 0, r * 0.55), 0, YELLOW))
    part(objs, name, at)


def crate(at, size, mat, lid):
    """La cassa dietro la sella, col coperchio e il marchio della ditta sui fianchi."""
    x, y, z = at
    w, d, h = size
    objs = [rbox(size, at, 0.035, mat, segments=2), rbox((w + 0.04, d + 0.04, 0.05), (x, y, z + h / 2), 0.02, lid, segments=1),
            rbox((0.1, 0.02, 0.07), (x, y - d / 2 - 0.01, z + h / 2 - 0.05), 0, STEEL)]
    for s in (-1, 1):
        objs += V.cards(s, w / 2, y, z - 0.01, h * 0.62, ("plastic_red", "plastic_blue"), 24)
    return objs


def courier_bike():
    """La bicicletta da città: telaio azzurro, parafanghi, campanello d'ottone e la cassa di legno."""
    V.LOW = V.ON_WHEELS
    paint = "plastic_blue"
    head, low, seat, rear, front = (0, 0.42, 0.86), (0, 0.1, 0.42), (0, -0.08, 0.74), (0, -0.42, 0.3), (0, 0.6, 0.3)
    objs = [V.tube([head, low], 0.036, paint), V.tube([low, seat], 0.034, paint), V.tube([(0, 0.4, 0.82), (0, 0.2, 0.68), (0, -0.05, 0.64)], 0.03, paint),
            V.tube([(0, 0.43, 0.94), (0, 0.44, 0.78)], 0.042, STEEL),
            V.tube([(0, 0.44, 0.84), (0, 0.36, 1.12), (0, 0.33, 1.22)], 0.026, STEEL),
            V.tube([(-0.36, 0.33, 1.24), (-0.18, 0.35, 1.24), (0, 0.38, 1.2), (0.18, 0.35, 1.24), (0.36, 0.33, 1.24)], 0.022, STEEL),
            # sella larga con le molle
            loft([(0.24, 0.035, 0.77, 0.81, 0.02), (0.1, 0.06, 0.755, 0.82, 0.03), (-0.1, 0.13, 0.74, 0.83, 0.04), (-0.2, 0.12, 0.745, 0.82, 0.04)], DARK),
            # copricatena, portapacchi, cavalletto
            kit.side_plate([(0.2, 0.42), (0.17, 0.5), (0.05, 0.52), (-0.4, 0.34), (-0.42, 0.27), (0.1, 0.33)], 0.028, 0.045, CREAM),
            rbox((0.3, 0.5, 0.03), (0, -0.44, 0.7), 0, STEEL),
            V.tube([(-0.02, 0.02, 0.38), (-0.12, -0.1, 0.2), (-0.17, -0.18, 0.03)], 0.016, STEEL, 5)]
    for s in (-1, 1):
        objs += [V.tube([(s * 0.03, 0.44, 0.78), (s * 0.065, 0.5, 0.62), (s * 0.065, 0.6, 0.3)], 0.02, STEEL, 6),
                 V.tube([(s * 0.03, 0.08, 0.42), (s * 0.06, -0.12, 0.38), (s * 0.065, -0.42, 0.3)], 0.02, paint, 6),
                 V.tube([(s * 0.025, -0.06, 0.66), (s * 0.06, -0.2, 0.52), (s * 0.065, -0.42, 0.3)], 0.018, paint, 6),
                 kit.rod((s * 0.07, -0.42, 0.3), (s * 0.13, -0.6, 0.69), 0.012, STEEL, 5),
                 turned([(0.038, -0.08), (0.042, 0.0), (0.038, 0.08)], (s * 0.36, 0.33, 1.24), DARK, "+x", 8),
                 kit.rod((s * 0.24, 0.35, 1.23), (s * 0.4, 0.42, 1.2), 0.011, STEEL, 5)]
    objs += [V.arch(0, 0.6, 0.3, 0.32, 0.09, paint, 20, 150, 0.018), V.arch(0, -0.42, 0.3, 0.32, 0.09, paint, 20, 175, 0.018)]
    objs += lamp(0, 0.5, 1.02, 0.06, glass="emissive_warm")
    objs += [kit.rod((0, 0.4, 1.02), (0, 0.48, 1.02), 0.02, STEEL, 6), rbox((0.06, 0.02, 0.05), (0, -0.68, 0.66), 0, "plastic_red"),
             V.dome(0.05, 0.05, (0.17, 0.35, 1.265), GOLD, "+z", 12, 0.01)]
    objs += crate((0, -0.52, 0.87), (0.44, 0.42, 0.3), "wood_light", DARK)
    part(objs, "Frame")
    tyre(0.3, 0.036, front, "WheelFront", 5)
    tyre(0.3, 0.036, rear, "WheelBack", 5)
    crank = [turned([(0.09, -0.012), (0.1, 0), (0.09, 0.012)], (0.055, 0, 0), STEEL, "+x", 14)]
    for s in (-1, 1):
        crank += [kit.rod((s * 0.04, 0, 0), (s * 0.075, 0, 0), 0.02, STEEL, 6), kit.rod((s * 0.075, 0, 0), (s * 0.08, 0, s * 0.1), 0.017, STEEL, 6),
                  rbox((0.11, 0.1, 0.03), (s * 0.135, 0, s * 0.1), 0.01, DARK, segments=1)]
    part(crank, "Crank", low)
    part(V.sack(1.0), "Cargo", (0, -0.52, 1.055))


def courier_scooter():
    """Il motorino: scudo e fianchi bombati, pedana, la cassa gialla delle consegne."""
    V.LOW = V.ON_WHEELS
    red = "plastic_red"
    objs = [loft([(0.1, 0.07, 0.34, 0.56, 0.06), (0.02, 0.17, 0.3, 0.67, 0.12), (-0.25, 0.21, 0.3, 0.7, 0.14), (-0.6, 0.18, 0.38, 0.7, 0.13),
                  (-0.84, 0.09, 0.5, 0.67, 0.08)], red),
            rbox((0.44, 0.62, 0.07), (0, 0.25, 0.28), 0.03, DARK, segments=1), rbox((0.4, 0.5, 0.03), (0, 0.24, 0.31), 0.01, CREAM, segments=1),
            # sella lunga
            loft([(0.12, 0.09, 0.69, 0.75, 0.03), (0.02, 0.14, 0.68, 0.78, 0.05), (-0.3, 0.17, 0.68, 0.79, 0.05), (-0.5, 0.15, 0.68, 0.78, 0.05)], DARK),
            # parafango davanti, piantone, manubrio
            V.arch(0, 0.68, 0.24, 0.255, 0.2, red, -12, 172, 0.05, 9),
            V.tube([(0, 0.66, 0.34), (0, 0.52, 0.9), (0, 0.42, 1.14)], 0.05, red, 10),
            V.tube([(-0.36, 0.34, 1.18), (-0.16, 0.38, 1.18), (0.16, 0.38, 1.18), (0.36, 0.34, 1.18)], 0.026, STEEL),
            loft([(0.58, 0.07, 1.04, 1.18, 0.06), (0.5, 0.12, 1.02, 1.22, 0.09), (0.36, 0.1, 1.08, 1.21, 0.06)], red),
            V.tube([(0.2, -0.2, 0.3), (0.24, -0.5, 0.24), (0.25, -0.86, 0.27)], 0.045, STEEL, 8)]
    shield = Hull([(0.5, 0.28), (0.62, 0.3), (0.65, 0.56), (0.57, 0.92), (0.54, 0.98), (0.5, 0.96), (0.58, 0.56), (0.55, 0.36), (0.48, 0.32)],
                  (0.22, 0.27), 0.28, 0.98, red, 0.025, 1)
    objs += [shield.obj, V.panel([(x, 0.652, z) for x, z in V.rounded([(-0.035, 0.42), (0.035, 0.42), (0.035, 0.55), (-0.035, 0.55)], 0.02)], (0, 1, 0), 0.012, CREAM)]
    for s in (-1, 1):
        objs += [ball((0.1, 0.27, 0.16), (s * 0.18, -0.42, 0.52), red, 14, 9),
                 V.panel([(s * 0.281, y, z) for y, z in V.rounded([(-0.28, 0.5), (-0.28, 0.54), (-0.54, 0.54), (-0.54, 0.5)], 0.0)], (s, 0, 0), 0.004, CREAM),
                 kit.rod((s * 0.075, 0.68, 0.24), (s * 0.05, 0.62, 0.52), 0.022, STEEL, 6),
                 turned([(0.038, -0.08), (0.042, 0.0), (0.038, 0.08)], (s * 0.36, 0.34, 1.18), DARK, "+x", 8),
                 V.tube([(s * 0.2, 0.38, 1.19), (s * 0.28, 0.42, 1.34)], 0.01, STEEL, 5),
                 V.dome(0.055, 0.03, (s * 0.29, 0.41, 1.38), STEEL, "+y", 10, 0.01),
                 V.dome(0.035, 0.04, (s * 0.2, 0.6, 0.86), "plastic_orange", "+y", 8, 0.02)]
    objs += lamp(0, 0.56, 1.11, 0.075, glass="emissive_warm")
    objs += [rbox((0.12, 0.05, 0.07), (0, -0.85, 0.6), 0.015, "plastic_red", segments=1), rbox((0.18, 0.02, 0.12), (0, -0.84, 0.46), 0, CREAM),
             rbox((0.34, 0.34, 0.03), (0, -0.68, 0.755), 0, STEEL)]
    objs += crate((0, -0.68, 0.98), (0.5, 0.46, 0.42), YELLOW, DARK)
    part(objs, "Frame")
    for name, y in (("WheelFront", 0.68), ("WheelBack", -0.5)):
        hub = [turned([(0.13, -0.075), (0.2, -0.085), (0.235, -0.05), (0.24, 0), (0.235, 0.05), (0.2, 0.085), (0.13, 0.075)], (0, 0, 0), TYRE, "+x", 16, 60)]
        for s in (-1, 1):
            side = "+x" if s > 0 else "-x"
            hub += [turned([(0.13, 0.06), (0.128, 0.082), (0.1, 0.07)], (0, 0, 0), CREAM, side, 14), turned([(0.045, 0.06), (0.035, 0.095)], (0, 0, 0), STEEL, side, 8)]
            for i in range(3):
                a = math.tau * i / 3
                c, d = math.cos(a) * 0.085, math.sin(a) * 0.085
                ring = [(s * 0.074, c + 0.02, d), (s * 0.074, c, d + 0.02), (s * 0.074, c - 0.02, d), (s * 0.074, c, d - 0.02)]
                hub.append(V.face(ring if s > 0 else ring[::-1], DARK))
        part(hub, name, (0, y, 0.24))
    part(V.sack(1.15), "Cargo", (0, -0.68, 1.21))


def rotor(name, at, r, hub, blade, tip):
    """Un'elica a due pale svergolate, con le punte colorate."""
    objs = [turned([(r * 0.13, -0.01), (r * 0.13, r * 0.08), (r * 0.06, r * 0.16)], (0, 0, 0), hub, "+z", 8)]
    for s in (-1, 1):
        w = r * 0.13
        lift = s * w * 0.35
        mid = [(s * r * 0.08, -w * 0.5, 0), (s * r * 0.75, -w, -lift), (s * r * 0.75, w, lift), (s * r * 0.08, w * 0.5, 0)]
        end = [(s * r * 0.75, -w, -lift), (s * r * 0.94, -w * 0.9, -lift), (s * r, 0, 0), (s * r * 0.94, w * 0.9, lift), (s * r * 0.75, w, lift)]
        for points, mat in ((mid, blade), (end, tip)):
            for z in (0, 0.012):
                flat = [(x, y, h + z) for x, y, h in points]
                up = (z > 0) == (s > 0)
                objs.append(V.face(flat if up else flat[::-1], mat))
    # le pale sono sottili: due facce e basta, `hollow` non le tocca
    part(objs, name, at)


def drone():
    """Il Drone: un sassolino bianco con l'occhio acceso, quattro eliche nelle loro ciambelle."""
    V.LOW = -1
    objs = [turned([(0.1, -0.125), (0.19, -0.1), (0.235, -0.03), (0.24, 0.02), (0.2, 0.085), (0.11, 0.125)], (0, 0, 0), "plastic_white", "+z", 22, 60),
            turned([(0.241, -0.03), (0.248, -0.015), (0.247, 0.012), (0.24, 0.022)], (0, 0, 0), "plastic_orange", "+z", 22, 60),
            # l'occhio
            turned([(0.1, -0.05), (0.1, 0.035), (0.085, 0.045), (0.078, 0.03)], (0, 0.225, 0.0), DARK, "+y", 16),
            V.dome(0.076, 0.03, (0, 0.252, 0.0), "emissive_screen", "+y", 14, 0.0), ball((0.016, 0.008, 0.016), (0.026, 0.28, 0.028), "plastic_white", 6, 4),
            # gancio e lucina
            turned([(0.05, -0.17), (0.07, -0.12)], (0, 0, 0), DARK, "+z", 10), V.dome(0.03, 0.03, (0, -0.06, 0.12), "emissive_red", "+z", 8, 0.01)]
    k = 0.32526913
    spots = ((k, -k), (-k, -k), (-k, k), (k, k))
    for x, y in spots:
        objs += [V.tube([(x * 0.5, y * 0.5, 0.0), (x * 0.8, y * 0.8, 0.045), (x, y, 0.04)], 0.027, DARK, 7),
                 turned([(0.045, 0.0), (0.05, 0.02), (0.045, 0.1), (0.03, 0.11)], (x, y, 0), "plastic_orange", "+z", 10),
                 V.sharp(kit.hoop((x, y, 0.1), 0.215, 0.016, "plastic_white", (0, 0, 0), 18), 70),
                 kit.rod((x * 0.52, y * 0.52, 0.06), (x * 0.56, y * 0.56, 0.1), 0.016, DARK, 5)]
    for s in (-1, 1):
        objs += [V.tube([(s * 0.16, 0.2, -0.17), (s * 0.16, 0.15, -0.2), (s * 0.16, -0.15, -0.2), (s * 0.16, -0.2, -0.17)], 0.018, DARK, 6),
                 kit.rod((s * 0.1, 0.08, -0.08), (s * 0.16, 0.1, -0.2), 0.015, DARK, 5), kit.rod((s * 0.1, -0.08, -0.08), (s * 0.16, -0.1, -0.2), 0.015, DARK, 5)]
    part(objs, "Shell")
    for i, (x, y) in enumerate(spots):
        rotor("Rotor%d" % i, (x, y, 0.12), 0.19, DARK, "plastic_grey", "plastic_orange")
    part(V.sack(1.0) + [kit.rod((0, 0, 0.46), (0, 0, 0.62), 0.012, DARK, 5)], "Cargo", (0, 0, -0.72))


def cargo_drone():
    """Il Drone cargo: sei eliche, corpo giallo e nero da cantiere, una piattaforma appesa con dentro di tutto."""
    V.LOW = -1
    objs = [turned([(0.2, -0.2), (0.34, -0.16), (0.4, -0.06), (0.4, 0.04), (0.33, 0.14), (0.2, 0.2)], (0, 0, 0), YELLOW, "+z", 24, 60),
            turned([(0.402, -0.055), (0.415, -0.04), (0.415, 0.02), (0.402, 0.035)], (0, 0, 0), DARK, "+z", 24, 60),
            turned([(0.15, 0.19), (0.13, 0.24), (0.06, 0.26)], (0, 0, 0), DARK, "+z", 14), V.dome(0.045, 0.06, (0, 0, 0.26), "emissive_red", "+z", 8),
            turned([(0.15, -0.06), (0.15, 0.05), (0.13, 0.065), (0.12, 0.045)], (0, 0.375, -0.05), DARK, "+y", 18),
            V.dome(0.118, 0.05, (0, 0.418, -0.05), "emissive_screen", "+y", 16), ball((0.024, 0.012, 0.024), (0.04, 0.462, -0.01), "plastic_white", 6, 4),
            # verricello
            turned([(0.1, -0.27), (0.13, -0.24), (0.13, -0.18)], (0, 0, 0), DARK, "+z", 12), kit.rod((-0.13, 0, -0.27), (0.13, 0, -0.27), 0.045, STEEL, 9)]
    r = 0.78200006
    spots = [(math.cos(a) * r, math.sin(a) * r) for a in (math.radians(-30 - 60 * i) for i in range(6))]
    for i, (x, y) in enumerate(spots):
        c, d = x / r, y / r
        objs += [V.tube([(c * 0.26, d * 0.26, 0.12), (c * 0.52, d * 0.52, 0.13), (c * r, d * r, 0.07)], 0.045, DARK, 8),
                 turned([(0.075, 0.03), (0.085, 0.05), (0.08, 0.17), (0.05, 0.19)], (x, y, 0), YELLOW if i % 2 else "plastic_orange", "+z", 11),
                 rbox((0.05, 0.05, 0.03), (c * 0.58, d * 0.58, 0.165), 0, "emissive_warm")]
    for s in (-1, 1):
        objs += [V.tube([(s * 0.27, 0.34, -0.28), (s * 0.27, 0.27, -0.34), (s * 0.27, -0.27, -0.34), (s * 0.27, -0.34, -0.28)], 0.03, DARK, 7),
                 kit.rod((s * 0.2, 0.15, -0.14), (s * 0.27, 0.18, -0.34), 0.026, DARK, 6), kit.rod((s * 0.2, -0.15, -0.14), (s * 0.27, -0.18, -0.34), 0.026, DARK, 6)]
    part(objs, "Shell")
    for i, (x, y) in enumerate(spots):
        rotor("Rotor%d" % i, (x, y, 0.204), 0.33, DARK, "plastic_grey", YELLOW)
    # la piattaforma: sacco, scatolone e un box, legati a quattro funi
    load = [rbox((0.86, 0.7, 0.05), (0, 0, 0.0), 0.015, "wood_light", segments=1), rbox((0.8, 0.08, 0.05), (0, 0.24, -0.045), 0, "wood_walnut"),
            rbox((0.8, 0.08, 0.05), (0, -0.24, -0.045), 0, "wood_walnut"), rbox((0.36, 0.3, 0.3), (0.2, -0.02, 0.175), 0.02, "wood_light", segments=1, rot=(0, 0, 8)),
            rbox((0.09, 0.306, 0.306), (0.2, -0.02, 0.175), 0, CREAM, rot=(0, 0, 8)), rbox((0.24, 0.2, 0.18), (0.16, -0.02, 0.42), 0.015, "plastic_purple", segments=1, rot=(0, 0, -14)),
            rbox((0.246, 0.206, 0.05), (0.16, -0.02, 0.43), 0, GOLD, rot=(0, 0, -14))]
    load += V.sack(1.0, (-0.2, 0.0, 0.025))
    for x in (-0.4, 0.4):
        for y in (-0.32, 0.32):
            load.append(kit.rod((x, y, 0.0), (0, 0, 0.95), 0.012, DARK, 4))
    part(load, "Cargo", (0, 0, -1.224))


BUILDERS = [courier_bike, courier_scooter, drone, cargo_drone]

if __name__ == "__main__":
    pipeline.build_all(BUILDERS, {build.__name__: 4000 for build in BUILDERS})
