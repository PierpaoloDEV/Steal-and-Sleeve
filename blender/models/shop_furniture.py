"""I mobili dei negozi (SPEC §3.6, §4.1, §12.6; guida di stile §5): bancone con cassa, vetrinetta e
la sua anta, cornice dello specchio, targa delle Vecchie edizioni, stecca e cassonetto della serranda.

Il fronte è −Y. Ogni mobile sta nell'ingombro che il gioco gli dà: coni visivi e percorsi non cambiano.
I materiali sono quelli del livello 1; negli altri livelli li cambia `ShopLook`, quindi qui contano i nomi.
Lancio: blender -b -P blender/models/shop_furniture.py
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pipeline  # noqa: E402
import shop_kit as kit  # noqa: E402
from pipeline import rbox  # noqa: E402

BUDGET = {"counter": 4000, "cabinet": 3000, "cabinet_door": 600, "mirror_frame": 600,
          "old_editions_board": 600, "shutter_slat": 100, "shutter_roll": 300}


def counter():
    """Bancone 2 × 1 × 0,6 con la cassa (fino a 1,25). I clienti stanno a +Y, il commesso a −Y."""
    parts = [
        rbox((1.88, 0.5, 0.88), (0, 0, 0.51), 0.04, "paint_shop"),
        rbox((1.82, 0.46, 0.1), (0, 0, 0.05), 0.02, "plastic_dark"),
        rbox((2.0, 0.6, 0.06), (0, 0, 0.97), 0.025, "wood_dark"),
        # due fasce che girano attorno, come nel prototipo
        rbox((1.92, 0.54, 0.07), (0, 0, 0.74), 0.012, "paint_cream"),
        rbox((1.92, 0.54, 0.028), (0, 0, 0.64), 0.008, "paint_cream"),
        # lato del commesso: un vano scuro col ripiano e un cassetto
        rbox((0.86, 0.03, 0.42), (-0.42, -0.25, 0.36), 0.012, "plastic_dark"),
        rbox((0.8, 0.02, 0.42), (0.46, -0.255, 0.36), 0.012, "wood_dark"),
        rbox((0.3, 0.035, 0.04), (0.46, -0.27, 0.46), 0.012, "paint_gold", segments=2),
    ]
    # la carta in rilievo sul fronte: dice cosa si vende
    for x, turn, color in ((-0.17, 14, "plastic_glossy_cream"), (0.0, 0, "plastic_glossy_yellow"), (0.17, -14, "plastic_glossy_cream")):
        parts.append(rbox((0.24, 0.02, 0.34), (x, 0.262 + (0.008 if x == 0 else 0), 0.33 - abs(x) * 0.12), 0.012, color, segments=2, rot=(0, turn, 0)))
    star = kit.star(0, 0.33, 0.085, -0.3, -0.27, "plastic_dark")
    star.rotation_euler = (0, 0, math.pi)
    pipeline._place(star, (0, 0, 0), (0, 0, 180))
    parts.append(star)
    # la cassa: davanti (+Y) resta libero il tappetino della chiave
    x = -0.65
    parts.append(rbox((0.4, 0.3, 0.1), (x, -0.025, 1.05), 0.03, "plastic_cream"))
    for i in range(3):
        for j in range(3):
            parts.append(rbox((0.05, 0.045, 0.025), (x + 0.1 - i * 0.065, 0.085 - j * 0.055, 1.105), 0.008, "plastic_dark", segments=1))
    parts.append(rbox((0.08, 0.155, 0.025), (x - 0.13, 0.03, 1.105), 0.008, "plastic_glossy_yellow", segments=2))
    parts.append(rbox((0.34, 0.06, 0.15), (x, -0.125, 1.168), 0.025, "plastic_cream", rot=(12, 0, 0)))
    parts.append(rbox((0.26, 0.012, 0.09), (x, -0.094, 1.178), 0.004, "emissive_screen", segments=1, rot=(12, 0, 0)))
    parts.append(rbox((0.12, 0.03, 0.03), (x, -0.165, 1.1), 0.008, "plastic_dark", segments=1))
    # il campanello, più grande del vero
    bell = (0.42, 0.1)
    parts.append(pipeline.lathe([(0.085, 1.0), (0.085, 1.014), (0.07, 1.022)], (*bell, 0), "plastic_dark", 20))
    parts.append(pipeline.lathe([(0.068, 1.02), (0.066, 1.04), (0.052, 1.066), (0.028, 1.082)], (*bell, 0), "metal_gold", 20))
    parts.append(pipeline.ball((0.014, 0.014, 0.014), (*bell, 1.09), "metal_gold", 10, 6))
    pipeline.join(parts, "counter")


def cabinet():
    """Vetrinetta 1,2 × 1,45 × 0,4 dei box: mobiletto chiuso sotto, teca sopra. I box stanno a 0,8."""
    parts = [
        rbox((1.14, 0.36, 0.07), (0, 0.01, 0.035), 0.012, "plastic_dark"),
        rbox((1.18, 0.38, 0.7), (0, 0.01, 0.415), 0.025, "wood_light"),
        rbox((1.2, 0.4, 0.05), (0, 0, 0.775), 0.015, "wood_light"),
        rbox((1.2, 0.03, 0.62), (0, 0.185, 1.1), 0.008, "plastic_cream"),
        rbox((1.2, 0.4, 0.05), (0, 0, 1.425), 0.018, "wood_light"),
        rbox((1.08, 0.02, 0.045), (0, -0.193, 1.425), 0.006, "paint_shop"),
    ]
    for side in (-1, 1):
        parts.append(rbox((0.03, 0.37, 0.61), (side * 0.585, 0.015, 1.1), 0.008, "wood_light"))
        # le due ante del mobiletto, col pomello
        parts.append(rbox((0.52, 0.02, 0.56), (side * 0.28, -0.183, 0.41), 0.009, "paint_shop"))
        parts.append(rbox((0.38, 0.012, 0.42), (side * 0.28, -0.192, 0.41), 0.005, "paint_cream", segments=1))
        parts.append(rbox((0.34, 0.014, 0.38), (side * 0.28, -0.193, 0.41), 0.005, "paint_shop", segments=1))
        parts.append(pipeline.ball((0.022, 0.012, 0.022), (side * 0.055, -0.187, 0.47), "paint_gold", 12, 8))
    # il panno su cui poggiano i box
    parts.append(rbox((1.1, 0.33, 0.006), (0, 0.0, 0.7985), 0, "fabric_cream"))
    pipeline.join(parts, "cabinet")


def cabinet_door():
    """L'anta di vetro, con l'origine sul cardine, a metà altezza: 1,14 × 0,6 × 0,03."""
    parts = []
    for z in (-1, 1):
        parts.append(rbox((1.14, 0.03, 0.04), (0.57, 0, z * 0.28), 0.01, "paint_gold", segments=2))
    for x in (0.02, 1.12):
        parts.append(rbox((0.04, 0.03, 0.6), (x, 0, 0), 0.01, "paint_gold", segments=2))
    # la serratura, grande: si deve vedere da lontano che è chiusa
    parts.append(rbox((0.1, 0.03, 0.14), (1.06, 0, 0), 0.012, "paint_gold", segments=2))
    parts.append(kit.disc(1.06, 0.018, 0.018, -0.0165, -0.0145, "plastic_dark", 10))
    parts.append(kit.box(1.06, -0.035, 0.014, 0.05, -0.0165, -0.0145, "plastic_dark", 0))
    front = kit.pane(0.57, -0.27, 1.08, 0.54, -0.004, "glass_clear")
    back = kit.pane(0.57, -0.27, 1.08, 0.54, 0.004, "glass_clear")
    back.data.flip_normals()
    pipeline.join(parts + [front, back], "cabinet_door")


def mirror_frame():
    """La cornice dello specchio: guarda −Y, già inclinata di 25° da chi la monta; la regge un'asta di
    metallo dritta, avvitata sul cielo dello scaffale (`Shop.MIRROR_HEIGHT` − 1,8 m più in basso)."""
    lean = math.radians(25)

    def at(back, up, x=0.0):
        """Un punto dello scaffale (dietro e sopra il centro dello specchio) nello specchio inclinato."""
        return (x, back * math.cos(lean) + up * math.sin(lean), up * math.cos(lean) - back * math.sin(lean))

    pole, top = 0.182, 1.8 - 2.45
    parts = [
        kit.hoop((0, -0.012, 0), 0.325, 0.032, "paint_shop", sides=28),
        pipeline.lathe([(0.32, 0.0), (0.27, 0.035), (0.14, 0.06)], (0, 0, 0), "plastic_dark", 20, rot=(-90, 0, 0)),
        # asta, braccio fino al dietro dello specchio, pomello e piastra coi due bulloni
        kit.rod(at(pole, top), at(pole, 0.03), 0.015, "paint_steel", 6),
        kit.rod(at(pole, -0.02), (0, 0.05, 0), 0.012, "paint_steel", 5),
        pipeline.ball((0.024, 0.024, 0.024), at(pole, 0.035), "paint_steel", 6, 4),
        pipeline.ball((0.035, 0.03, 0.035), (0, 0.055, 0), "plastic_dark", 6, 4),
        rbox((0.16, 0.055, 0.014), at(0.17, top + 0.007), 0.004, "paint_steel", segments=1, rot=(-25, 0, 0)),
        pipeline.ball((0.01, 0.01, 0.007), at(0.17, top + 0.016, -0.055), "plastic_dark", 4, 3),
        pipeline.ball((0.01, 0.01, 0.007), at(0.17, top + 0.016, 0.055), "plastic_dark", 4, 3),
    ]
    pipeline.join(parts, "mirror_frame")


def old_editions_board():
    """La targa delle Vecchie edizioni, 1,15 × 0,24: legno, cornice d'oro e una stella per lato."""
    parts = [rbox((1.15, 0.022, 0.24), (0, 0, 0), 0.01, "paint_gold", segments=2),
             rbox((1.11, 0.022, 0.2), (0, -0.005, 0), 0.008, "fabric_plum", segments=1)]
    for side in (-1, 1):
        parts.append(kit.star(side * 0.485, 0, 0.055, -0.024, -0.014, "paint_gold"))
    pipeline.join(parts, "old_editions_board")


def shutter_slat():
    """Una stecca bombata della serranda, alta 0,2: undici chiudono la porta."""
    profile = [(0.012, -0.1), (-0.004, -0.1), (-0.004, -0.075), (-0.015, -0.045), (-0.015, 0.045),
               (-0.004, 0.075), (-0.004, 0.1), (0.012, 0.1)]
    pipeline.join([kit.side_plate(profile, -0.62, 0.62, "paint_steel"),
                   kit.box(0, -0.009, 1.2, 0.018, -0.018, -0.01, "paint_shop", 0)], "shutter_slat")


def shutter_roll():
    """Il cassonetto dove si arrotola, 1,4 × 0,24 × 0,16, col centro nell'origine."""
    parts = [rbox((1.4, 0.16, 0.24), (0, 0, 0), 0.04, "paint_shop", segments=3),
             rbox((1.3, 0.165, 0.03), (0, 0, -0.04), 0.01, "paint_cream", segments=1)]
    pipeline.join(parts, "shutter_roll")


if __name__ == "__main__":
    pipeline.build_all((counter, cabinet, cabinet_door, mirror_frame, old_editions_board, shutter_slat, shutter_roll), BUDGET)
