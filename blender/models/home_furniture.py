"""I mobili e gli oggetti del tuo negozio (SPEC §5.4, §6.2, §7.4 e §12.6; guida di stile §5): crema, legno
e rosso pomodoro. Uno `.glb` per oggetto, con l'origine della sua scena visiva; il fronte è −Y.

Ogni pezzo sta nell'ingombro della scena e lascia liberi i posti di carte, Polaroid e scritte: chi guarda
un ripiano, il sughero o l'ardesia trova la superficie alla quota di prima.
Lancio: blender -b -P blender/models/home_furniture.py [-- lectern chute …]
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import bmesh  # noqa: E402

import pipeline  # noqa: E402
import shop_kit as kit  # noqa: E402
from pipeline import ball, lathe, rbox  # noqa: E402

RED, CREAM, WOOD, DARK, GOLD = "paint_tomato", "paint_cream", "wood_light", "wood_walnut", "paint_gold"
CARDS = ["plastic_sky", "plastic_leaf", "plastic_purple", "plastic_orange", "plastic_magenta", "plastic_cyan"]


def frame(w, h, bar, y0, y1, mat, z=0.0, bevel=0.01):
    """Cornice rettangolare centrata in (0, z), larga `w` e alta `h` fuori tutto."""
    return [kit.box(0, z + h / 2 - bar, w, bar, y0, y1, mat, bevel), kit.box(0, z - h / 2, w, bar, y0, y1, mat, bevel),
            kit.box(-(w - bar) / 2, z - h / 2 + bar * 0.5, bar, h - bar, y0, y1, mat, bevel),
            kit.box((w - bar) / 2, z - h / 2 + bar * 0.5, bar, h - bar, y0, y1, mat, bevel)]


def door(x, z, w, h, y, paint, knob=1):
    """Anta dipinta con la specchiatura e un pomello grosso; `y` è il piano su cui poggia."""
    return [kit.box(x, z, w, h, y - 0.018, y, paint, 0.008), kit.box(x, z + 0.05, w - 0.1, h - 0.1, y - 0.024, y, CREAM, 0.005),
            kit.box(x, z + 0.068, w - 0.136, h - 0.136, y - 0.028, y, paint, 0.005),
            ball((0.022, 0.016, 0.022), (x + knob * (w / 2 - 0.05), y - 0.03, z + h * 0.62), GOLD, 10, 6)]


# --- il locale ---------------------------------------------------------------------------------

def home_counter():
    """Il tuo bancone, 2,4 × 1 × 0,7, con cassa e campanello: i clienti stanno a −Y. Restano liberi il
    posto della targhetta (x 0,6) e quello della carta all'asta (x −0,8)."""
    parts = [rbox((2.24, 0.58, 0.86), (0, 0, 0.5), 0.03, WOOD, segments=2),
             rbox((2.18, 0.54, 0.1), (0, 0, 0.05), 0.02, "plastic_dark", segments=1),
             rbox((2.4, 0.7, 0.07), (0, 0, 0.965), 0.03, DARK),
             rbox((2.3, 0.64, 0.05), (0, 0, 0.905), 0.015, CREAM, segments=1),
             rbox((2.28, 0.62, 0.05), (0, 0, 0.125), 0.015, CREAM, segments=1)]
    for i in range(3):  # riquadri pomodoro sul fronte, con un seme di carta in mezzo
        x = (i - 1) * 0.74
        parts += [kit.box(x, 0.2, 0.66, 0.66, -0.31, -0.28, CREAM, 0.012),
                  kit.box(x, 0.245, 0.57, 0.57, -0.322, -0.28, RED, 0.012)]
        if i == 1:
            parts.append(kit.star(x, 0.53, 0.19, -0.338, -0.31, CREAM))
        else:
            r = 0.17
            parts.append(kit.plate([(x, 0.53 + r * 1.2), (x + r, 0.53), (x, 0.53 - r * 1.2), (x - r, 0.53)], -0.338, -0.31, CREAM))
    for side in (-1, 1):
        parts += [kit.side_plate([(-0.22, 0.24), (0.22, 0.24), (0.22, 0.82), (-0.22, 0.82)], side * 1.115, side * 1.135, RED)]
    # lato del commesso: vano scuro coi sacchetti e un cassetto
    parts += [rbox((1.2, 0.03, 0.5), (-0.4, 0.285, 0.5), 0.01, "plastic_dark", segments=1),
              rbox((1.2, 0.05, 0.03), (-0.4, 0.29, 0.5), 0.008, WOOD, segments=1),
              rbox((0.66, 0.03, 0.2), (0.68, 0.292, 0.72), 0.01, DARK, segments=1),
              rbox((0.66, 0.03, 0.34), (0.68, 0.292, 0.4), 0.01, DARK, segments=1)]
    for z in (0.74, 0.46):
        parts.append(kit.rod((0.56, 0.325, z), (0.8, 0.325, z), 0.013, GOLD, 8))
    # la cassa di una volta: bombata, coi tasti tondi e il cartellino in cima
    x, y = 0.02, 0.1
    parts += [rbox((0.44, 0.36, 0.09), (x, y, 1.045), 0.025, DARK, segments=2),
              kit.side_plate([(y + 0.15, 1.08), (y - 0.16, 1.08), (y - 0.16, 1.15), (y - 0.06, 1.23), (y - 0.03, 1.31),
                              (y + 0.04, 1.36), (y + 0.12, 1.34), (y + 0.15, 1.27)], x - 0.19, x + 0.19, RED),
              rbox((0.3, 0.03, 0.1), (x, y + 0.05, 1.4), 0.012, GOLD, segments=2),
              rbox((0.24, 0.034, 0.06), (x, y + 0.05, 1.4), 0.004, "emissive_screen", segments=1)]
    for side in (-1, 1):
        parts.append(kit.side_plate([(y + 0.155, 1.08), (y - 0.165, 1.08), (y - 0.165, 1.155), (y - 0.063, 1.237),
                                     (y - 0.033, 1.317), (y + 0.04, 1.367), (y + 0.124, 1.347), (y + 0.155, 1.275)],
                                    x + side * 0.19 - 0.012, x + side * 0.19 + 0.012, GOLD))
    for i in range(4):  # i tasti stanno dalla parte del commesso
        for j in range(2):
            parts.append(ball((0.026, 0.02, 0.026), (x - 0.12 + i * 0.08, y + 0.158, 1.14 + j * 0.075), CREAM, 8, 5))
    parts.append(kit.rod((x + 0.2, y, 1.2), (x + 0.27, y, 1.2), 0.014, GOLD, 8))
    parts.append(kit.rod((x + 0.27, y, 1.2), (x + 0.27, y + 0.1, 1.32), 0.012, GOLD, 8))
    parts.append(ball((0.028, 0.028, 0.028), (x + 0.27, y + 0.1, 1.33), "plastic_dark", 10, 6))
    # campanello, più grande del vero
    bell = (-0.38, -0.16, 0)
    parts += [lathe([(0.085, 1.0), (0.085, 1.014), (0.07, 1.022)], bell, "plastic_dark", 18),
              lathe([(0.068, 1.02), (0.066, 1.04), (0.052, 1.066), (0.028, 1.082)], bell, "metal_gold", 18),
              ball((0.014, 0.014, 0.014), (bell[0], bell[1], 1.09), "metal_gold", 8, 5)]
    # un barattolo di lecca-lecca, in fondo a destra
    jar = (1.02, 0.14, 0)
    parts.append(lathe([(0.075, 1.0), (0.085, 1.05), (0.08, 1.15), (0.06, 1.17)], jar, CREAM, 14))
    for i, (dx, dy, dz) in enumerate(((-0.035, 0.0, 0.0), (0.03, 0.025, 0.04), (0.01, -0.035, 0.02))):
        parts.append(kit.rod((jar[0] + dx * 0.5, jar[1] + dy * 0.5, 1.12), (jar[0] + dx * 1.6, jar[1] + dy * 1.6, 1.25 + dz), 0.006, "plastic_white", 5))
        parts.append(ball((0.035, 0.02, 0.035), (jar[0] + dx * 1.7, jar[1] + dy * 1.7, 1.27 + dz), CARDS[i * 2], 10, 6))
    pipeline.join(parts, "home_counter")


def display_case():
    """Espositore 1,2 × 0,45: mobiletto con le ante pomodoro e quattro gradini tra due fianchi sagomati."""
    parts = [rbox((1.12, 0.36, 0.08), (0, -0.19, 0.04), 0.01, "plastic_dark", segments=1),
             rbox((1.18, 0.395, 0.5), (0, -0.2025, 0.32), 0.015, WOOD, segments=1),
             rbox((1.2, 0.45, 0.045), (0, -0.225, 0.5925), 0.018, WOOD, segments=2),
             rbox((1.18, 0.04, 1.0), (0, -0.02, 1.11), 0.012, CREAM, segments=1)]
    for side in (-1, 1):
        parts += door(side * 0.285, 0.11, 0.53, 0.44, -0.399, RED, -side)
        parts.append(kit.side_plate([(0, 0.6), (-0.41, 0.6), (-0.42, 0.73), (-0.37, 0.8), (-0.34, 0.96), (-0.29, 1.02),
                                     (-0.27, 1.18), (-0.22, 1.24), (-0.2, 1.42), (-0.15, 1.58), (-0.1, 1.63), (0, 1.63)],
                                    side * 0.6 - 0.014 - 0.014 * side, side * 0.6 + 0.014 - 0.014 * side, WOOD))
    for i in range(4):
        y, z = -0.30 + i * 0.06, 0.70 + i * 0.22
        parts.append(rbox((1.15, 0.12, 0.03), (0, y, z), 0.006, WOOD, segments=1))
        parts.append(rbox((1.15, 0.012, 0.045), (0, y - 0.062, z), 0.004, RED, segments=1))
        parts.append(rbox((1.15, 0.02, 0.19), (0, y + 0.062, z + 0.105), 0, "fabric_cream"))
    pipeline.join(parts, "display_case")


def _cloth(rows, cloth, hem):
    """Telo steso su un mobile contro il muro (aperto dietro). `rows` va dall'orlo in su: ognuna è
    (z, mezza larghezza, profondità, quanto sporgono le pieghe); l'ultima chiude il telo in cima. La prima
    striscia prende il materiale `hem`."""
    sides, arcs, fronts, radius = 12, 6, 36, 0.05
    steps = 2 * (sides + arcs) + fronts
    bm = bmesh.new()
    loops = []
    for z, half, depth, fold in rows:
        # Una U dal muro al muro: lungo il fianco, lo spigolo tondo, il fronte e di nuovo indietro.
        # Gli stessi punti per tratto a ogni quota: lo spigolo resta uno spigolo e la teca non lo buca.
        side, front = depth - radius, 2 * (half - radius)
        loop = []
        for i in range(steps + 1):
            mirror = -1 if i > steps / 2 else 1
            t = min(i, steps - i)
            if t <= sides:
                x, y, nx, ny = -half, -side * t / sides, -1, 0
            elif t <= sides + arcs:
                a = math.pi / 2 * (t - sides) / arcs
                nx, ny = -math.cos(a), -math.sin(a)
                x, y = -half + radius + radius * nx, -side + radius * ny
            else:
                x, y, nx, ny = -half + radius + front * (t - sides - arcs) / fronts, -depth, 0, -1
            u = i / steps
            wave = 0.5 + 0.5 * math.sin(2 * math.pi * 9 * u + 0.9 * math.sin(2 * math.pi * 2 * u))
            push = fold * wave
            drop = 0.6 * fold * math.sin(2 * math.pi * 3 * u) if fold > 0.03 else 0
            loop.append(bm.verts.new(((x + nx * push) * mirror, min(y + ny * push, 0), z + drop)))
        loops.append(loop)
    for r, (low, high) in enumerate(zip(loops, loops[1:])):
        for i in range(steps):
            bm.faces.new((low[i], low[i + 1], high[i + 1], high[i])).material_index = 1 if r == 0 else 0
    bm.faces.new(loops[-1])
    for face in bm.faces:
        face.smooth = True
    obj = kit._mesh(bm, cloth)
    obj.data.materials.append(pipeline.material(hem))
    return obj


def display_cover():
    """Telo e cartellino della teca non ancora sbloccata (§5.4): cade su `display_case`, scivola lungo i
    gradini e finisce a pieghe sopra lo zoccolo. Il cartellino è inclinato come il telo, a quota 1,10."""
    parts = [_cloth([(0.13, 0.635, 0.485, 0.045), (0.19, 0.634, 0.484, 0.04), (0.35, 0.631, 0.481, 0.026), (0.5, 0.628, 0.478, 0.013),
                     (0.62, 0.625, 0.475, 0.004), (0.9, 0.624, 0.393, 0), (1.63, 0.622, 0.179, 0), (1.655, 0.614, 0.165, 0),
                     (1.668, 0.595, 0.145, 0)], "fabric_tomato", "fabric_cream")]
    tilt = math.atan2(0.082, 0.28)
    out, up = (-math.cos(tilt), math.sin(tilt)), (math.sin(tilt), math.cos(tilt))

    def at(v, off):
        """Il punto a `v` dal centro del cartellino lungo il telo e `off` fuori dal telo: (y, z)."""
        return -0.334 + v * up[0] + off * out[0], 1.1 + v * up[1] + off * out[1]

    turn = (-math.degrees(tilt), 0, 0)
    parts.append(rbox((0.44, 0.016, 0.18), (0, *at(0, 0.010)), 0.007, WOOD, segments=2, rot=turn))
    parts.append(rbox((0.4, 0.01, 0.14), (0, *at(0, 0.017)), 0.004, "paper_cream", segments=1, rot=turn))
    for side in (-1, 1):
        parts.append(kit.rod((side * 0.17, *at(0.08, 0.012)), (0, *at(0.24, 0.012)), 0.007, GOLD, 6))
    parts.append(ball((0.026, 0.026, 0.026), (0, *at(0.24, 0.012)), GOLD, 12, 8))
    pipeline.join(parts, "display_cover")


def sealed_shelf():
    """Scaffale sigillati 1,3 × 0,4 × 1,9: quattro ripiani coi piani a 0,30, 0,72, 1,14 e 1,56."""
    parts = [rbox((1.24, 0.03, 1.8), (0, -0.02, 0.95), 0.008, "plastic_cream", segments=1),
             rbox((1.22, 0.34, 0.06), (0, -0.2, 0.03), 0.01, "plastic_dark", segments=1),
             rbox((1.24, 0.335, 0.2), (0, -0.1875, 0.155), 0.012, WOOD, segments=1)]
    for side in (-1, 1):
        parts.append(rbox((0.045, 0.4, 1.86), (side * 0.6275, -0.2, 0.95), 0.016, WOOD, segments=2))
        parts.append(rbox((0.56, 0.02, 0.15), (side * 0.295, -0.362, 0.155), 0.008, RED, segments=1))
        parts.append(kit.rod((side * 0.295 - 0.07, -0.388, 0.165), (side * 0.295 + 0.07, -0.388, 0.165), 0.011, GOLD, 8))
    for top in (0.30, 0.72, 1.14, 1.56):
        parts.append(rbox((1.21, 0.37, 0.03), (0, -0.205, top - 0.015), 0.006, WOOD, segments=1))
        parts.append(rbox((1.21, 0.014, 0.05), (0, -0.393, top - 0.02), 0.005, CREAM, segments=1))
    parts.append(rbox((1.3, 0.4, 0.05), (0, -0.2, 1.875), 0.02, WOOD, segments=2))
    parts.append(kit.box(0, 1.79, 1.21, 0.07, -0.395, -0.36, RED, 0.008))
    for i in range(5):
        parts.append(kit.star((i - 2) * 0.24, 1.825, 0.024, -0.402, -0.39, CREAM))
    pipeline.join(parts, "sealed_shelf")


def name_plate():
    """Targhetta del commesso: prisma di legno con la faccia pomodoro bordata d'oro."""
    parts = [kit.side_plate([(-0.055, 0), (0.055, 0), (0.055, 0.012), (0.008, 0.118), (-0.004, 0.118), (-0.055, 0.016)], -0.25, 0.25, DARK)]
    tilt = -math.degrees(math.atan2(0.051, 0.102))
    parts.append(rbox((0.47, 0.006, 0.1), (0, -0.0315, 0.0665), 0.002, GOLD, segments=1, rot=(tilt, 0, 0)))
    parts.append(rbox((0.45, 0.006, 0.082), (0, -0.033, 0.0662), 0.002, RED, segments=1, rot=(tilt, 0, 0)))
    pipeline.join(parts, "name_plate")


def open_sign():
    """Una faccia del Cartello, 0,8 × 0,32 × 0,03: bordo pomodoro e fondo crema per la scritta."""
    parts = [rbox((0.8, 0.026, 0.32), (0, 0.002, 0), 0.008, RED, segments=2),
             rbox((0.745, 0.02, 0.265), (0, -0.0055, 0), 0.004, "paper_cream", segments=1)]
    for x in (-0.3, 0.3):
        parts.append(ball((0.012, 0.004, 0.012), (x, -0.011, 0.146), GOLD, 8, 5))
    pipeline.join(parts, "open_sign")


def chute():
    """Lo Scivolo: una tramoggia di latta pomodoro, larga in bocca, col tubo che va sotto il pavimento."""
    folds = [(0.2, 0.06)]
    for z in (0.1, 0.17, 0.24):  # le pieghe del tubo
        folds += [(0.2, z), (0.222, z + 0.02), (0.222, z + 0.035), (0.2, z + 0.055)]
    parts = [lathe([(0.28, 0.0), (0.28, 0.05), (0.24, 0.07)], (0, 0, 0), "metal_steel", 20),
             lathe(folds + [(0.2, 0.36)], (0, 0, 0), CREAM, 20),
             lathe([(0.24, 0.33), (0.245, 0.375), (0.23, 0.38)], (0, 0, 0), "metal_steel", 20),
             kit._mesh(_funnel([(0.225, 0.34), (0.23, 0.42), (0.36, 0.86), (0.37, 0.95)], False), RED)]
    # la bocca: un anello spesso e dentro l'imbuto scuro che scende
    parts.append(kit._mesh(_funnel([(0.4, 0.95), (0.4, 0.99), (0.385, 1.02), (0.355, 1.02), (0.34, 0.99), (0.34, 0.94), (0.37, 0.92)], True), WOOD))
    parts.append(kit._mesh(_funnel([(0.345, 0.985), (0.2, 0.72), (0.12, 0.56), (0.0005, 0.55)], False), "plastic_dark"))
    # una freccia grande dice dove va la roba
    from mathutils import Matrix
    s = 0.105
    arrow = kit.plate([(-s * 0.42, 0.12), (s * 0.42, 0.12), (s * 0.42, 0.01), (s, 0.01), (0, -0.12), (-s, 0.01), (-s * 0.42, 0.01)],
                      -0.012, 0.012, CREAM)
    lean = math.atan2(0.13, 0.44)  # quanto si apre la tramoggia
    arrow.data.transform(Matrix.Translation((0, -0.305, 0.67)) @ Matrix.Rotation(lean, 4, "X"))
    parts.append(arrow)
    pipeline.join(parts, "chute")


def _funnel(profile, closed, sides=20):
    """Superficie di rotazione aperta: `closed` unisce anche l'ultimo anello al primo."""
    import bmesh
    bm = bmesh.new()
    rings = [[bm.verts.new((math.cos(2 * math.pi * i / sides) * r, math.sin(2 * math.pi * i / sides) * r, z)) for i in range(sides)]
             for r, z in profile]
    pairs = list(zip(rings, rings[1:])) + ([(rings[-1], rings[0])] if closed else [])
    for low, high in pairs:
        for i in range(sides):
            j = (i + 1) % sides
            face = bm.faces.new((low[i], low[j], high[j], high[i]))
            face.smooth = True
    return bm


# --- appesi al muro di mezzo --------------------------------------------------------------------

def achievements_board():
    """Lavagnetta 0,82 × 1,02: l'ardesia è a 2,4 cm dal muro, le scritte del gioco le stanno davanti."""
    parts = [kit.box(0, -0.48, 0.77, 0.96, -0.024, 0, "paint_slate", 0)]
    parts += frame(0.82, 1.02, 0.048, -0.045, 0, WOOD, bevel=0.012)
    parts += [rbox((0.62, 0.065, 0.018), (0, -0.07, -0.4775), 0.006, WOOD, segments=2),
              rbox((0.62, 0.01, 0.03), (0, -0.1, -0.47), 0.004, WOOD, segments=1)]
    for x, turn, color in ((0.17, 11, "plastic_white"), (0.08, -6, "plastic_glossy_yellow"), (0.25, 4, "plastic_pink")):
        parts.append(rbox((0.07, 0.014, 0.014), (x, -0.068, -0.461), 0.005, color, segments=1, rot=(0, 0, turn)))
    parts.append(rbox((0.12, 0.045, 0.02), (-0.2, -0.066, -0.458), 0.006, WOOD, segments=1))
    parts.append(rbox((0.12, 0.045, 0.016), (-0.2, -0.066, -0.442), 0.006, "fabric_tomato", segments=1))
    for side in (-1, 1):  # angolari d'ottone
        for up in (-1, 1):
            parts.append(ball((0.014, 0.006, 0.014), (side * 0.386, -0.046, up * 0.486), GOLD, 8, 5))
    pipeline.join(parts, "achievements_board")


def pin_board():
    """Bacheca 1,36 × 0,88 (sughero a 1,5 cm dal centro) e, a destra, la mensolina con la scatola."""
    parts = [kit.box(0, -0.42, 1.32, 0.84, -0.015, 0.012, "wood_cork", 0)]
    parts += frame(1.36, 0.88, 0.036, -0.032, 0.015, WOOD, bevel=0.01)
    cx, cy, cz = 0.88, -0.09, -0.36
    parts.append(rbox((0.32, 0.2, 0.022), (cx, cy, cz), 0.007, WOOD, segments=2))
    for side in (-1, 1):
        parts.append(kit.side_plate([(0.01, cz - 0.01), (-0.14, cz - 0.01), (0.01, cz - 0.1)], cx + side * 0.11 - 0.01, cx + side * 0.11 + 0.01, WOOD))
    for dy in (-0.075, 0.075):
        parts.append(rbox((0.275, 0.01, 0.13), (cx, cy + dy, cz + 0.076), 0.003, RED, segments=1))
    for side in (-1, 1):
        parts.append(rbox((0.01, 0.15, 0.13), (cx + side * 0.1325, cy, cz + 0.076), 0.003, RED, segments=1))
    parts.append(rbox((0.255, 0.14, 0.01), (cx, cy, cz + 0.018), 0, "plastic_dark"))
    parts.append(kit.box(cx, cz + 0.045, 0.15, 0.06, cy - 0.084, cy - 0.076, "paper_cream", 0))
    # una macchinetta istantanea disegnata sull'etichetta
    parts.append(kit.box(cx, cz + 0.056, 0.058, 0.036, cy - 0.087, cy - 0.08, "plastic_dark", 0))
    parts.append(kit.disc(cx, cz + 0.073, 0.013, cy - 0.09, cy - 0.085, "plastic_sky", 10))
    pipeline.join(parts, "pin_board")


def push_pin():
    """Puntina da bacheca: la punta è sul foglio, la testa guarda −Y."""
    parts = [lathe([(0.011, 0.0), (0.011, 0.003), (0.006, 0.005), (0.006, 0.012), (0.0095, 0.015), (0.0095, 0.018)], (0, 0, 0), "plastic_blue", 10, rot=(90, 0, 0))]
    pipeline.join(parts, "push_pin")


def trophy_shelf():
    """Mensola dei trofei, 2,3 × 0,34, piano a quota 0. Le mensoline sotto lasciano il posto ai Rogiti
    del ripiano di sotto."""
    parts = [rbox((2.3, 0.34, 0.05), (0, -0.17, -0.025), 0.016, WOOD),
             rbox((2.26, 0.012, 0.024), (0, -0.342, -0.025), 0.004, RED, segments=1),
             rbox((2.2, 0.02, 0.07), (0, -0.01, -0.085), 0.006, CREAM, segments=1)]
    for x in (-0.95, 0.0, 0.95):
        curve = [(0, -0.05), (-0.25, -0.05), (-0.25, -0.075)]
        curve += [(-0.25 + 0.215 * math.sin(t * math.pi / 10), -0.075 - 0.125 * (1 - math.cos(t * math.pi / 10))) for t in range(1, 6)]
        parts.append(kit.side_plate(curve + [(0, -0.2)], x - 0.024, x + 0.024, DARK))
    pipeline.join(parts, "trophy_shelf")


def deed_frame():
    """Rogito incorniciato 0,31 × 0,4, in piedi: foglio crema a 1,7 cm, righe stampate, piede dietro."""
    parts = frame(0.31, 0.4, 0.028, -0.024, 0.012, GOLD, z=0.2, bevel=0.008)
    parts += [kit.box(0, 0.015, 0.275, 0.37, -0.017, 0.01, "paper_cream", 0),
              kit.box(0, 0.012, 0.29, 0.376, 0.008, 0.013, DARK, 0)]
    for i in range(5):
        parts.append(kit.box(0, 0.253 - i * 0.028, 0.2, 0.0045, -0.0182, -0.016, "plastic_grey", 0))
    parts.append(kit.side_plate([(0.012, 0.0), (0.075, 0.0), (0.012, 0.22)], -0.02, 0.02, DARK))
    parts.append(kit.disc(-0.085, 0.062, 0.02, -0.0195, -0.016, "plastic_red", 12))  # la ceralacca
    pipeline.join(parts, "deed_frame")


def auction_stand():
    """Piedistallo dell'asta: base d'oro a gradini e cuscino di velluto coi fiocchi."""
    parts = [lathe([(0.24, 0.0), (0.24, 0.015), (0.225, 0.022), (0.2, 0.03), (0.2, 0.04)], (0, 0, 0), GOLD, 24)]
    pillow = rbox((0.27, 0.27, 0.07), (0, 0, 0.07), 0.032, "fabric_plum")
    parts.append(pillow)
    for x in (-1, 1):
        for y in (-1, 1):
            parts.append(ball((0.018, 0.018, 0.018), (x * 0.132, y * 0.132, 0.066), GOLD, 8, 5))
            parts.append(lathe([(0.006, 0.028), (0.014, 0.034), (0.008, 0.058)], (x * 0.145, y * 0.145, 0.0), GOLD, 6))
    # la forcella che regge la carta da dietro
    parts.append(rbox((0.2, 0.016, 0.014), (0, 0.004, 0.108), 0.005, GOLD, segments=1))
    parts.append(kit.rod((0, 0.02, 0.1), (0, 0.03, 0.34), 0.008, GOLD, 8))
    pipeline.join(parts, "auction_stand")


# --- il retrobottega ----------------------------------------------------------------------------

def workbench():
    """Banco da lavoro 2 × 0,9, piano a 0,9: cassetta del Deposito a sinistra, tappetino al centro,
    vassoio a destra. Chi apre le bustine sta a −Y."""
    parts = [rbox((2.0, 0.9, 0.07), (0, 0, 0.865), 0.022, WOOD),
             rbox((1.86, 0.76, 0.07), (0, 0, 0.8), 0.01, DARK, segments=1)]
    for x, y in ((-0.9, -0.37), (-0.9, 0.37)):
        parts.append(rbox((0.1, 0.1, 0.8), (x, y, 0.4), 0.018, DARK, segments=2))
    # cassettiera pomodoro a destra, ripiano con le scatole a sinistra
    parts += [rbox((0.6, 0.78, 0.68), (0.66, 0, 0.43), 0.02, CREAM, segments=2),
              rbox((0.56, 0.74, 0.1), (0.66, 0, 0.05), 0.01, "plastic_dark", segments=1)]
    for i in range(3):
        z = 0.12 + i * 0.215
        parts.append(kit.box(0.66, z, 0.52, 0.195, -0.408, -0.38, RED, 0.01))
        parts.append(kit.box(0.66, z + 0.075, 0.16, 0.05, -0.424, -0.4, GOLD, 0.008))
        parts.append(kit.box(0.66, z + 0.085, 0.13, 0.03, -0.428, -0.41, "paper_cream", 0))
    parts.append(rbox((1.32, 0.74, 0.04), (-0.29, 0, 0.2), 0.012, WOOD, segments=1))
    for x, y, w, h, color in ((-0.62, 0.05, 0.36, 0.3, "plastic_sky"), (-0.2, 0.08, 0.34, 0.22, "plastic_glossy_yellow"),
                              (-0.2, 0.08, 0.28, 0.18, "plastic_leaf")):
        base = 0.22 if color != "plastic_leaf" else 0.44
        parts.append(rbox((w, 0.36, h), (x, y, base + h / 2), 0.012, color, segments=1))
        parts.append(rbox((w + 0.02, 0.38, 0.05), (x, y, base + h - 0.02), 0.01, CREAM, segments=1))
    # tappetino di gomma col bordo cucito
    parts += [rbox((0.62, 0.5, 0.008), (0, -0.08, 0.9), 0.003, "fabric_petrol", segments=1),
              rbox((0.57, 0.45, 0.0085), (0, -0.08, 0.9005), 0, "fabric_teal")]
    # cassetta del Deposito: fondo a 0,92
    cx, cy = -0.7, 0.05
    parts.append(rbox((0.34, 0.44, 0.02), (cx, cy, 0.91), 0, "plastic_dark"))
    for dy in (-0.2125, 0.2125):
        parts.append(rbox((0.36, 0.022, 0.15), (cx, cy + dy, 0.975), 0.007, "plastic_blue", segments=1))
    for dx in (-0.1665, 0.1665):
        parts.append(rbox((0.022, 0.44, 0.15), (cx + dx, cy, 0.975), 0.007, "plastic_blue", segments=1))
    parts.append(kit.box(cx, 0.945, 0.17, 0.06, cy - 0.229, cy - 0.22, "paper_cream", 0))
    parts.append(kit.star(cx, 0.975, 0.024, cy - 0.232, cy - 0.226, RED))
    # vassoio delle carte: fondo a 0,912
    tx, ty = 0.68, -0.02
    parts.append(rbox((0.34, 0.62, 0.012), (tx, ty, 0.906), 0, "fabric_burgundy"))
    for dy in (-0.31, 0.31):
        parts.append(rbox((0.36, 0.018, 0.036), (tx, ty + dy, 0.917), 0.006, DARK, segments=1))
    for dx in (-0.172, 0.172):
        parts.append(rbox((0.018, 0.62, 0.036), (tx + dx, ty, 0.917), 0.006, DARK, segments=1))
    # attrezzi, in fondo e fuori dalle carte: barattolo delle penne e nastro adesivo
    parts.append(lathe([(0.04, 0.9), (0.043, 0.99), (0.036, 0.99)], (0.41, 0.36, 0), RED, 14))
    for dx, dy, color in ((-0.012, 0.0, "plastic_glossy_yellow"), (0.014, 0.008, "plastic_sky"), (0.0, -0.014, "plastic_dark")):
        parts.append(kit.rod((0.41 + dx * 0.4, 0.36 + dy, 0.93), (0.41 + dx * 2.4, 0.36 + dy * 2, 1.06), 0.007, color, 6))
    parts.append(kit.hoop((-0.42, 0.34, 0.918), 0.042, 0.018, "plastic_glossy_cream", rot=(0, 0, 0), sides=14))
    pipeline.join(parts, "workbench")


def lectern():
    """Leggio a muro col librone aperto a 1,1 m: due pagine a tasche, come un album vero."""
    tilt = 25
    c, s = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))

    def on_board(x, u, v, size, bevel, mat, segments=1):
        """Un pezzo sul piano inclinato: `u` lungo il piano (− verso chi legge), `v` sopra il piano."""
        return rbox(size, (x, -0.25 + u * c - v * s, 1.1 + u * s + v * c), bevel, mat, segments=segments, rot=(tilt, 0, 0))

    parts = [rbox((0.3, 0.035, 0.62), (0, -0.018, 0.82), 0.012, DARK, segments=2)]
    arm = [(-0.02, 0.6), (-0.06, 0.6)] + [(-0.06 - 0.27 * math.sin(t * math.pi / 12), 0.98 - 0.36 * math.cos(t * math.pi / 12)) for t in range(1, 7)] + [(-0.33, 1.04), (-0.02, 1.17)]
    parts.append(kit.side_plate(arm, -0.045, 0.045, DARK))
    parts += [on_board(0, 0, 0, (0.84, 0.5, 0.035), 0.012, WOOD, 2), on_board(0, -0.245, 0.03, (0.84, 0.03, 0.07), 0.01, WOOD, 2),
              on_board(0, 0.012, 0.026, (0.74, 0.445, 0.018), 0.006, "fabric_burgundy", 2)]
    for side in (-1, 1):
        x = side * 0.178
        parts.append(on_board(x, 0.012, 0.046, (0.338, 0.41, 0.03), 0.008, "paper_cream", 2))
        parts.append(on_board(x, 0.012, 0.062, (0.325, 0.4, 0.004), 0, "paper_white"))
        for i in range(3):  # tre file di tasche, qualcuna ancora vuota
            for j in range(3):
                empty = (i * 3 + j * 2 + (side > 0)) % 4 == 0
                at = (x + (j - 1) * 0.098, 0.012 + (1 - i) * 0.126)
                parts.append(on_board(at[0], at[1], 0.0645, (0.084, 0.113, 0.002), 0, "paint_cream" if empty else "paper_cream"))
                if not empty:
                    parts.append(on_board(at[0], at[1] + 0.014, 0.0665, (0.068, 0.068, 0.002), 0, CARDS[(i * 2 + j + (side > 0) * 3) % 6]))
        for up in (-1, 1):
            parts.append(on_board(side * 0.352, 0.012 + up * 0.205, 0.027, (0.045, 0.045, 0.026), 0.006, GOLD))
    parts.append(on_board(0, 0.012, 0.045, (0.022, 0.43, 0.036), 0.008, GOLD))
    parts.append(on_board(0.03, -0.2, 0.066, (0.022, 0.12, 0.003), 0, "fabric_tomato"))  # il segnalibro
    pipeline.join(parts, "lectern")


def tablet_hook():
    """Gancio del tablet, 0,34 × 0,46: tavoletta di legno col bordo pomodoro, un gancio d'ottone grosso e
    due piolini su cui poggia il tablet. La sera resta vuoto."""
    parts = [rbox((0.34, 0.022, 0.46), (0, -0.011, 0), 0.01, RED, segments=2),
             rbox((0.3, 0.012, 0.42), (0, -0.022, 0), 0.006, WOOD, segments=2),
             rbox((0.05, 0.012, 0.06), (0, -0.032, 0.17), 0.005, GOLD, segments=2),
             rbox((0.018, 0.045, 0.018), (0, -0.055, 0.165), 0.006, GOLD, segments=2),
             rbox((0.018, 0.018, 0.036), (0, -0.075, 0.176), 0.006, GOLD, segments=2)]
    for side in (-1, 1):
        parts.append(rbox((0.024, 0.045, 0.018), (side * 0.075, -0.045, -0.192), 0.006, GOLD, segments=2))
    pipeline.join(parts, "tablet_hook")


def wall_tablet():
    """Il tablet appeso, 0,25 × 0,32: cornice scura, schermo a righe col margine rosso (SPEC §10) e il
    cordino che gira sul gancio di `tablet_hook`."""
    zc = -0.022
    parts = [rbox((0.25, 0.026, 0.32), (0, -0.045, zc), 0.012, "plastic_dark"),
             kit.box(0, zc - 0.125, 0.212, 0.265, -0.0595, -0.055, "paper_cream", 0),
             kit.box(-0.078, zc - 0.125, 0.003, 0.265, -0.0605, -0.056, "plastic_red", 0),
             ball((0.009, 0.004, 0.009), (0, -0.058, zc - 0.143), "plastic_grey", 10, 6)]
    for i in range(8):
        parts.append(kit.box(0, zc + 0.082 - i * 0.027, 0.212, 0.002, -0.0602, -0.056, "plastic_sky", 0))
    # le barre dei prezzi: si capisce da lontano che è un listino
    for i, (mat, w) in enumerate([("plastic_green", 0.05), ("plastic_orange", 0.05), ("plastic_grey", 0.05)]):
        z = zc + 0.04 - i * 0.054
        parts.append(kit.box(-0.018, z, 0.09, 0.013, -0.0612, -0.056, "plastic_dark", 0))
        parts.append(kit.box(0.069, z - 0.004, w, 0.022, -0.0625, -0.056, mat, 0))
    parts.append(kit.box(0.014, zc + 0.098, 0.16, 0.017, -0.0615, -0.056, "plastic_glossy_yellow", 0))
    top, side_x, side_z = 0.186, 0.08, zc + 0.155
    length = math.hypot(side_x, top - side_z)
    tilt = math.degrees(math.atan2(side_x, top - side_z))
    for side in (-1, 1):
        parts.append(rbox((0.008, 0.008, length + 0.006), (side * side_x / 2, -0.06, (top + side_z) / 2), 0.003, RED,
                          segments=1, rot=(0, -side * tilt, 0)))
    pipeline.join(parts, "wall_tablet")


BUDGET = {"home_counter": 4000, "display_case": 2000, "display_cover": 2000, "sealed_shelf": 2000, "name_plate": 600, "open_sign": 600,
          "chute": 1500, "achievements_board": 1500, "pin_board": 1500, "push_pin": 200, "trophy_shelf": 1000,
          "deed_frame": 600, "auction_stand": 1500, "workbench": 4000, "lectern": 2500, "tablet_hook": 1000, "wall_tablet": 1000}

if __name__ == "__main__":
    wanted = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else list(BUDGET)
    for name in wanted:
        pipeline.empty_scene()
        globals()[name]()
        if pipeline.triangles() > BUDGET[name]:
            raise SystemExit("%s: %d triangoli, il budget è %d" % (name, pipeline.triangles(), BUDGET[name]))
        pipeline.export(pipeline.path("assets", "models", name + ".glb"), pipeline.path("blender", "models", name + ".blend"))
