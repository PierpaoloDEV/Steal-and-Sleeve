"""Il tuo negozio (SPEC §5.4 e §12.6, guida di stile §5): crema, legno e rosso pomodoro a ogni livello.

`your_shop.glb` ha l'origine dell'edificio: a terra al centro della porta, la strada verso −Y e il
locale verso +Y (12 × 8 m dentro i muri, alto 3,5).
- `Wall`, `Inside`, `Front`: la facciata, col muro bucato dalle vetrine e la parete vista da dentro;
- `Kit`: boiserie, travi, quadri e cornici del locale; `Lamps` e `Bulbs` le lampade.
Muri laterali, muro di mezzo, pavimento e soffitto restano scatole della scena.
Davanti alla vetrina di destra resta libero il posto del Cartello (`SignSpot`), con i suoi cordini.

`home_neon_sign`, `home_luxury` e `home_boutique` sono quello che si aggiunge ai livelli 2, 4 e 5.
Lancio: blender -b -P blender/models/your_shop.py [-- your_shop home_luxury …]
"""

import math
import os
import sys

from mathutils import Matrix

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pipeline  # noqa: E402
import shop_interiors as rooms  # noqa: E402
import shop_kit as kit  # noqa: E402
from pipeline import ball, lathe, rbox  # noqa: E402
from shop_kit import OUT, box  # noqa: E402

RED, CREAM, WOOD, DARK, GOLD = "paint_tomato", "paint_cream", "wood_light", "wood_walnut", "paint_gold"
HALF, TOP = 6.0, 3.5  # mezzo locale e altezza dei muri
NEAR, FAR = 0.2, 8.2  # il locale va da qui a qui, dal muro della vetrina al muro di mezzo
DOOR = 0.7  # mezza porta sulla strada
GAP = 0.01  # quanto il muro sta dietro il legno della porta: sullo stesso piano sfarfallano
PASSAGE = (-2.4, -1.0)  # il passaggio al retrobottega
WINDOWS = [(-3.35, 0.55, 4.4, 1.65), (3.35, 0.55, 4.4, 1.65)]
SIGN = (1.9, 1.6)  # il centro del Cartello
kit.LEVELS[0] = dict(half=HALF, top=TOP, wall="plaster_warm", inside="plaster_warm", paint=RED, fabric="fabric_tomato",
                     trim=CREAM, plinth=RED, frame=WOOD, back="paper_cream", metal="metal_brass")


class HomeWall(rooms.Wall):
    """Un muro del locale con le sue aperture: `u` da sinistra a destra per chi lo guarda da dentro."""

    def __init__(self, side):
        middle = (NEAR + FAR) / 2
        turn, x, y, half = {"back": (0, 0, FAR, HALF), "front": (180, 0, NEAR, HALF),
                            "right": (-90, HALF, middle, 4.0), "left": (90, -HALF, middle, 4.0)}[side]
        self.side = side
        self.matrix = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(math.radians(turn), 4, "Z")
        self.bm, self.parts = {}, []
        self.spans = {"back": [(-half, PASSAGE[0] - 0.12), (PASSAGE[1] + 0.12, half)],
                      "front": [(-half, -DOOR - 0.12), (DOOR + 0.12, half)]}.get(side, [(-half, half)])

    def frame(self, a, b, top, mat, out=0.035, w=0.12, lift=0.0):
        """Cornice di un'apertura da `a` a `b`; con `lift` negativo entra nel muro."""
        self.slab(a - w, a, 0, top + w, out, mat, 0.01, lift)
        self.slab(b, b + w, 0, top + w, out, mat, 0.01, lift)
        self.slab(a, b, top, w, out, mat, 0.01, lift)


# --- facciata ----------------------------------------------------------------------------------

def awning(x, w):
    """Tendina a righe pomodoro e crema con la smerlatura: corta, per non uscire sul marciapiede."""
    out, high, low = 0.35, 2.6, 2.3
    slope = [(0, high), (-out, low + 0.03), (-out, low), (0, high - 0.07)]
    parts = []
    for i, a, b in kit._strips(x, w, 0.36):
        mat = "fabric_tomato" if i % 2 == 0 else "fabric_cream"
        parts.append(kit.side_plate(slope, a, b, mat))
        c, r = (a + b) / 2, (b - a) / 2
        edge = [(c + math.cos(-t * math.pi / 5) * r, low - 0.05 + math.sin(-t * math.pi / 5) * 0.07) for t in range(6)]
        parts.append(kit.plate([(a, low + 0.03), (b, low + 0.03)] + edge, -out - 0.02, -out, mat))
    return parts


def fan_of_cards(z):
    """Lo stemma di casa: tre carte a ventaglio con la stella, piatte sulla fascia."""
    parts = []
    for i, (turn, color) in enumerate(((22, "plastic_sky"), (-22, "plastic_glossy_yellow"), (0, CREAM))):
        y = -0.040 - i * 0.004
        for w, h, mat, lift in ((0.3, 0.42, CREAM, 0), (0.25, 0.37, color, 0.002)):
            card = box(0, -0.12, w, h, y - lift - 0.004, y + 0.02, mat, 0)
            card.data.transform(Matrix.Translation((0, 0, z - 0.09)) @ Matrix.Rotation(math.radians(-turn), 4, "Y") @ card.matrix_basis)
            card.matrix_basis = Matrix.Identity(4)
            parts.append(card)
    parts.append(kit.star(0, z - 0.02, 0.11, -0.056, -0.04, RED))
    return parts


def facade():
    door = (-DOOR - GAP, DOOR + GAP, 0, 2.2 + GAP)
    openings = [(x - w / 2, x + w / 2, z, z + h) for x, z, w, h in WINDOWS]
    wall = kit.wall(-HALF, HALF, 0, TOP, 0, kit.RECESS, openings + [door], "plaster_warm")
    wall.name = wall.data.name = "Wall"
    inside = kit.wall(-HALF, HALF, 0, TOP, kit.RECESS, kit.WALL, [door], "plaster_warm")
    inside.name = inside.data.name = "Inside"
    outer = HALF + 0.2
    parts = []
    for i, (x, z, w, h) in enumerate(WINDOWS):
        parts += kit.showcase(x, z, w, h, 0, 2 + i * 3, mullions=2, transom=True)
        parts.append(box(x, z + h - 0.13, w - 0.3, 0.03, 0.06, 0.12, "emissive_warm", 0))  # la striscia di luce
        parts += awning(x, 4.6)
        parts.append(box(x, 0.47, w + 0.16, 0.08, -OUT - 0.03, 0.01, WOOD, 0.015))  # davanzale
    for side in (-1, 1):
        parts.append(box(side * (DOOR + outer) / 2, 0, outer - DOOR - 0.04, 0.42, -OUT * 0.7, 0.01, RED, 0))
        parts.append(box(side * (DOOR + outer) / 2, 0, outer - DOOR - 0.04, 0.1, -OUT * 0.9, 0.01, "stone_grey", 0))
        parts.append(box(side * (outer - 0.15), 0, 0.3, 2.7, -OUT, 0.01, CREAM))
        parts.append(box(side * (DOOR + 0.08), 0, 0.16, 2.36, -OUT, NEAR - GAP, WOOD, 0.015))
        for k in range(4):  # riquadri di legno sotto la vetrina
            parts.append(box(side * (1.15 + 0.55 + k * 1.1), 0.14, 0.9, 0.24, -OUT, 0.01, CREAM, 0.008))
    parts.append(box(0, 2.2, 2 * DOOR + 0.32, 0.16, -OUT - 0.01, NEAR - GAP, WOOD, 0.015))
    # la fascia dell'insegna, coi semi delle carte ai lati e il ventaglio al centro
    parts += [box(0, 2.74, 2 * outer, 0.62, -0.036, 0.01, RED, 0), box(0, 2.69, 2 * outer, 0.07, -OUT, 0.01, CREAM, 0.01),
              box(0, 3.34, 2 * outer, 0.1, -0.07, 0.01, CREAM, 0.015), box(0, 3.44, 2 * outer + 0.2, 0.26, -0.14, 0.02, WOOD, 0.02)]
    for side in (-1, 1):
        for k in range(3):
            x, z, r = side * (2.0 + k * 1.45), 3.04, 0.13
            if k % 2 == 0:
                parts.append(kit.star(x, z, 0.16, -0.05, -0.03, CREAM))
            else:
                parts.append(kit.plate([(x, z + r * 1.25), (x + r, z), (x, z - r * 1.25), (x - r, z)], -0.05, -0.03, CREAM))
    parts += fan_of_cards(3.05)
    # i cordini del Cartello, appeso alla traversa della vetrina e, dentro, a un chiodo
    for side in (-1, 1):
        parts.append(kit.rod((SIGN[0] + side * 0.3, -0.02, SIGN[1] + 0.15), (SIGN[0], -0.036, 1.835), 0.006, DARK, 4))
        parts.append(kit.rod((SIGN[0] + side * 0.3, 0.225, SIGN[1] + 0.15), (SIGN[0], 0.212, 1.98), 0.006, DARK, 4))
    parts += [ball((0.02, 0.016, 0.02), (SIGN[0], -0.045, 1.835), GOLD, 8, 5), ball((0.02, 0.016, 0.02), (SIGN[0], 0.215, 1.98), GOLD, 8, 5)]
    return [wall, inside, pipeline.join(parts, "Front")]


# --- il locale ---------------------------------------------------------------------------------

def interior():
    made, lamps, bulbs = [], [], []
    walls = {side: HomeWall(side) for side in ("back", "left", "right", "front")}
    for wall in walls.values():
        wall.run(0, 0.95, 0.007, CREAM, 0)
        wall.panels(0.24, 0.6, 0.015, CREAM, 0.95, chamfer=0.01)
        wall.run(0, 0.14, 0.018, RED)
        wall.run(0.95, 0.055, 0.018, WOOD)
        wall.run(2.86, 0.05, 0.012, RED, 0.004)
        wall.run(TOP - 0.1, 0.1, 0.06, CREAM, 0.025)
    back, left, right, front = (walls[s] for s in ("back", "left", "right", "front"))
    back.frame(*PASSAGE, 2.2, WOOD)
    front.frame(-DOOR, DOOR, 2.2, WOOD, lift=-3 * GAP)  # fin oltre lo smusso dei montanti: più corta lascia una fessura
    # quadri e carte giganti stanno sopra gli espositori
    left.add(rooms.giant_card(-1.75, 1.78, 0.98, "plastic_glossy_yellow", 0, -5))
    left.add(rooms.picture(0.2, 1.84, 1.1, 0.86, WOOD, "plastic_sky", 4))
    left.add(rooms.giant_card(2.15, 1.78, 0.98, "plastic_pink", 2, 6))
    right.add(rooms.trophy_shelf(-0.55, 1.95, 1.35, WOOD))
    right.add(rooms.giant_card(1.5, 1.78, 0.98, "plastic_sky", 3, 4))
    right.add(rooms.giant_card(2.75, 1.78, 0.98, "plastic_orange", 5, -4))
    back.add(rooms.picture(-4.4, 1.84, 1.1, 0.86, WOOD, "plastic_glossy_yellow", 1))
    back.add(rooms.giant_card(0.35, 1.8, 0.95, "plastic_leaf", 0, 3))
    front.add(rooms.clock(0, 2.6, 0.22, WOOD))
    for wall in walls.values():
        made += wall.finish()
    for y in (1.9, 4.2, 6.5):
        made.append(rbox((2 * HALF, 0.18, 0.15), (0, y, TOP - 0.075), 0.02, WOOD, segments=1))
    # lo zerbino, piatto
    made += [rbox((1.36, 0.54, 0.012), (0, 0.5, 0.026), 0.004, CREAM, segments=1), rbox((1.24, 0.42, 0.014), (0, 0.5, 0.027), 0.004, "fabric_tomato", segments=1)]
    for x in (-3.3, 3.3):
        one = rooms.dome_lamp(x, 4.2, TOP - 0.15, 0.72, 0.38, RED, "metal_brass")
        lamps += one[0]
        bulbs += one[1]
    return [pipeline.join(made, "Kit"), pipeline.join(lamps, "Lamps"), pipeline.join(bulbs, "Bulbs")]


def your_shop():
    out, room = facade(), interior()
    for name, objs, budget in (("facciata", out, 6000), ("locale", room, 8000)):
        total = sum(kit.count(o) for o in objs)
        print("%s: %d triangoli" % (name, total))
        if total > budget:
            raise SystemExit("%s: %d triangoli, il budget è %d" % (name, total, budget))


# --- quello che cambia coi livelli -------------------------------------------------------------

def _pill(w, h, y0, y1, mat, sides=8):
    r = h / 2
    points = [(w / 2 - r + math.cos(a) * r, math.sin(a) * r) for a in [math.pi * (i / sides - 0.5) for i in range(sides + 1)]]
    points += [(-x, -z) for x, z in points]
    return kit.plate(points, y0, y1, mat), points


def home_neon_sign():
    """L'insegna al neon (livello 2), 2,6 × 0,6: origine al centro; la scritta del gioco è a −0,05."""
    parts = [_pill(2.72, 0.66, -0.03, 0.04, CREAM)[0], _pill(2.62, 0.56, -0.042, 0.04, "paint_night")[0]]
    path = _pill(2.52, 0.46, 0, 0.01, "paint_night")
    import bpy
    bpy.data.objects.remove(path[0])
    points = path[1]
    for a, b in zip(points, points[1:] + points[:1]):
        parts.append(kit.rod((a[0], -0.056, a[1]), (b[0], -0.056, b[1]), 0.013, "emissive_warm", 6))
    for side in (-1, 1):  # staffe fino al muro
        parts.append(box(side * 0.9, -0.05, 0.1, 0.1, 0.03, 0.07, "metal_brass", 0))
    pipeline.join(parts, "home_neon_sign")


def home_boutique():
    """La targa del livello 5, 2 × 0,4 sopra la porta: origine al centro."""
    parts = [_pill(2.0, 0.4, -0.02, 0.05, GOLD, 6)[0], _pill(1.93, 0.33, -0.026, 0.0, DARK, 6)[0], _pill(1.89, 0.29, -0.03, 0.0, GOLD, 6)[0]]
    for side in (-1, 1):
        parts.append(kit.star(side * 0.83, 0, 0.075, -0.038, -0.02, RED))
    pipeline.join(parts, "home_boutique")


def home_luxury():
    """Livello 4: tappeto rosso, due alberelli accanto alla porta e il lampadario. Origine dell'edificio."""
    cx, cy = 0.6, 3.6
    parts = [rbox((3.0, 5.6, 0.012), (cx, cy, 0.026), 0.004, "fabric_tomato", segments=1),
             rbox((2.76, 5.36, 0.013), (cx, cy, 0.0265), 0, GOLD), rbox((2.66, 5.26, 0.014), (cx, cy, 0.027), 0, "fabric_tomato")]
    for y in (cy - 1.6, cy, cy + 1.6):  # rombi crema nel tappeto
        for r, mat, lift in ((0.62, "fabric_cream", 0.0), (0.5, "fabric_tomato", 0.001)):
            gem = kit.plate([(0, r), (r * 0.8, 0), (0, -r), (-r * 0.8, 0)], -0.0355 - lift, -0.02, mat)
            gem.data.transform(Matrix.Translation((cx, y, 0)) @ Matrix.Rotation(math.radians(-90), 4, "X") @ gem.matrix_basis)
            gem.matrix_basis = Matrix.Identity(4)
            parts.append(gem)
    for x in (-0.95, 0.95):
        y = 0.5
        parts += [lathe([(0.15, 0.02), (0.19, 0.34), (0.21, 0.36), (0.21, 0.4), (0.18, 0.4)], (x, y, 0), CREAM, 16),
                  lathe([(0.186, 0.24), (0.196, 0.26), (0.198, 0.29), (0.19, 0.31)], (x, y, 0), GOLD, 16),
                  lathe([(0.17, 0.39), (0.17, 0.405)], (x, y, 0), DARK, 12), kit.rod((x, y, 0.4), (x, y, 0.75), 0.025, DARK, 8),
                  ball((0.25, 0.25, 0.24), (x, y, 0.82), "palm_green", 14, 9), ball((0.17, 0.17, 0.16), (x, y, 1.15), "palm_green", 12, 8)]
    lamps, bulbs = rooms.chandelier(0, 4.2, TOP - 0.15, 0.5, 0.5)
    carpet = parts[:9]
    pipeline.join(carpet, "Carpet")
    pipeline.join(parts[9:], "Plants")
    pipeline.join(lamps, "Chandelier")
    pipeline.join(bulbs, "Bulbs")


BUDGET = {"your_shop": 14000, "home_neon_sign": 1000, "home_boutique": 600, "home_luxury": 3500}

if __name__ == "__main__":
    wanted = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else list(BUDGET)
    for name in wanted:
        pipeline.empty_scene()
        globals()[name]()
        if pipeline.triangles() > BUDGET[name]:
            raise SystemExit("%s: %d triangoli, il budget è %d" % (name, pipeline.triangles(), BUDGET[name]))
        pipeline.export(pipeline.path("assets", "models", name + ".glb"), pipeline.path("blender", "models", name + ".blend"))
