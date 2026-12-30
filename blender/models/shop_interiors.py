"""Gli interni dei negozi, livelli 1–6 (SPEC §3.7 e §12.6, guida di stile §5).

Un `.glb` per livello, con l'origine al centro del pavimento e la strada verso −Y:
- `Kit`: boiserie, zoccoli, cornici, travi e quadri: tutto quello che sta su muri e soffitto;
- `Lamps`: le lampade; `Bulbs`: quello che fa luce, che la scena spegne a negozio chiuso;
- `Stairs` (Megastore): scale e ringhiera, nell'ingombro delle collisioni.
Muri, pavimento e soffitto pieni restano scatole della scena, coi materiali della libreria.

Gli scaffali stanno a 2 cm dal muro: sotto i 2 m di altezza niente sporge più di `FLAT`. Così nessun
percorso, nascondiglio o cono visivo cambia; sopra, i quadri stanno negli spazi lasciati dagli specchi.
Lancio: blender -b -P blender/models/shop_interiors.py [-- 1 3 …]
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pipeline  # noqa: E402
import shop_kit as kit  # noqa: E402

FLAT = 0.018
H = 3.0  # dal pavimento al soffitto
SIZE = {1: (8, 8), 2: (10, 10), 3: (12, 14), 4: (14, 18), 5: (18, 24), 6: (20, 38)}
STOREY = 3.4  # Shop.FLOOR_HEIGHT
MIRROR = 0.55  # mezza larghezza da lasciare attorno a uno specchio
# Dove pendono gli specchi sui muri (Shop.mirror_transforms), lungo il muro: `u` di `Wall`.
MIRRORS = {
    1: {"back": [-1.4, 2.8]},
    2: {"back": [-2.1, 2.1], "right": [-3.7]},
    3: {"back": [-3.5, 0.7, 4.9], "left": [4.3, 0.1], "right": [-2.9]},
    4: {"back": [-4.2, 2.8], "left": [6.3, -0.7], "right": [-3.5, 3.5]},
    5: {"back": [-6.3, 6.3], "left": [-0.5], "right": [-6.5, 6.1]},
    6: {"back": [-7.0], "left": [2.3], "right": [-14.9, 8.9]},
}
MIRRORS_UP = {"back": [-4.2], "left": [0.9], "right": [-13.5, 10.3]}
BUDGET = 10000


class Wall:
    """Un muro visto di fronte: `u` corre da sinistra a destra, `z` in alto, i pezzi sporgono verso −Y."""

    def __init__(self, side, level, base=0.0):
        width, depth = SIZE[level]
        turn, x, y, self.length = {
            "back": (0, 0, depth / 2, width), "front": (180, 0, -depth / 2, width),
            "right": (-90, width / 2, 0, depth), "left": (90, -width / 2, 0, depth)}[side]
        self.side, self.level, self.base = side, level, base
        self.matrix = Matrix.Translation((x, y, base)) @ Matrix.Rotation(math.radians(turn), 4, "Z")
        self.bm = {}
        self.parts = []
        half = self.length / 2
        self.spans = [(-half, half)]
        if side == "front" and base == 0:
            # la porta, col posto per la serranda: x da half−2 a half−0,8, che qui è a sinistra
            door = -(half - 1.4)
            self.door = door
            self.spans = [(-half, door - 0.72), (door + 0.72, half)]

    def slab(self, a, b, z, h, out, mat, chamfer=0.006, lift=0.0):
        """Lastra da `a` a `b`, spessa fino a `out`, con lo spigolo davanti smussato e senza il dietro."""
        bm = self.bm.setdefault(mat, bmesh.new())
        c = min(chamfer, out * 0.8, (b - a) / 3, h / 3)
        rings = [[(a, -lift, z), (b, -lift, z), (b, -lift, z + h), (a, -lift, z + h)],
                 [(a, c - out, z), (b, c - out, z), (b, c - out, z + h), (a, c - out, z + h)]]
        if c > 0:
            rings.append([(a + c, -out, z + c), (b - c, -out, z + c), (b - c, -out, z + h - c), (a + c, -out, z + h - c)])
        rows = [[bm.verts.new(p) for p in ring] for ring in rings]
        for low, high in zip(rows, rows[1:]):
            for i in range(4):
                j = (i + 1) % 4
                bm.faces.new((low[i], low[j], high[j], high[i]))
        bm.faces.new(rows[-1])

    def run(self, z, h, out, mat, chamfer=0.006, inset=0.0):
        """La stessa lastra per tutto il muro, interrotta dalla porta."""
        for a, b in self.spans:
            self.slab(a + inset, b - inset, z, h, out, mat, chamfer)

    def panels(self, z, h, out, mat, step, gap=0.12, chamfer=0.008):
        """Riquadri in rilievo larghi circa `step`, separati da `gap`."""
        for a, b in self.spans:
            n = max(1, round((b - a) / step))
            w = (b - a) / n
            for i in range(n):
                self.slab(a + i * w + gap / 2, a + (i + 1) * w - gap / 2, z, h, out, mat, chamfer)

    def free(self, u, w):
        """Se in `u` c'è posto per un quadro largo `w`, tra specchi, porta e spigoli."""
        mirrors = (MIRRORS_UP if self.base > 0 else MIRRORS[self.level]).get(self.side, [])
        return any(a + 0.15 < u - w / 2 and u + w / 2 < b - 0.15 for a, b in self.spans) \
            and all(abs(u - m) > MIRROR / 1.4 + w / 2 for m in mirrors)

    def add(self, objs):
        self.parts += objs

    def finish(self):
        for mat, bm in self.bm.items():
            self.parts.append(kit._mesh(bm, mat))
        for obj in self.parts:
            obj.data.transform(self.matrix @ obj.matrix_basis)
            obj.matrix_basis = Matrix.Identity(4)
        return self.parts


# --- quadri e oggetti appesi -------------------------------------------------------------------

CREATURES = ["plastic_red", "plastic_blue", "plastic_leaf", "plastic_purple", "plastic_orange", "plastic_cyan"]


def creature(u, z, r, y, color, kind):
    """Un mostriciattolo da poster: corpo tondo, occhi grandi, corna o antenne."""
    parts = [pipeline.ball((r, 0.018, r * (0.9 + 0.12 * (kind % 3))), (u, y, z), color, 11, 6)]
    for side in (-1, 1):
        parts.append(kit.disc(u + side * r * 0.36, z + r * 0.18, r * 0.25, y - 0.024, y - 0.012, "plastic_white", 8))
        parts.append(kit.disc(u + side * r * 0.32, z + r * 0.14, r * 0.12, y - 0.028, y - 0.022, "plastic_dark", 6))
        if kind % 3 == 0:
            horn = [(u + side * r * 0.35, z + r * 0.75), (u + side * r * 0.8, z + r * 1.35), (u + side * r * 0.75, z + r * 0.45)]
        elif kind % 3 == 1:
            horn = [(u + side * r * 0.2, z + r * 0.8), (u + side * r * 0.42, z + r * 1.5), (u + side * r * 0.62, z + r * 0.7)]
        else:
            horn = [(u + side * r * 0.75, z + r * 0.4), (u + side * r * 1.35, z + r * 0.5), (u + side * r * 0.8, z - r * 0.1)]
        parts.append(kit.plate(horn, y - 0.01, y + 0.005, color))
    parts.append(kit.disc(u, z - r * 0.22, r * 0.34, y - 0.024, y - 0.012, "plastic_mouth", 8, math.pi, math.pi))
    return parts


def picture(u, z, w, h, frame, back, kind, thick=0.05):
    """Quadro con una creatura: cornice spessa, passepartout, fondo colorato."""
    f = 0.07
    parts = [kit.box(u, z, w, h, -thick, 0, frame, 0.015),
             kit.box(u, z + f, w - 2 * f, h - 2 * f, -thick - 0.004, -0.01, "paper_cream", 0),
             kit.box(u, z + f * 1.8, w - 3.6 * f, h - 3.6 * f, -thick - 0.008, -0.01, back, 0)]
    color = CREATURES[kind % len(CREATURES)]
    r = min(w, h) * 0.2
    return parts + creature(u, z + h * 0.47, r, -thick - 0.012, color, kind)


def giant_card(u, z, h, back, kind, turn=0):
    """Carta gigante: bordo crema, illustrazione e riga del testo, appesa un po' storta."""
    w = h * 0.7
    parts = [kit.box(0, -h / 2, w, h, -0.035, 0, "paint_cream", 0.012),
             kit.box(0, -h * 0.16, w * 0.84, h * 0.58, -0.04, -0.01, back, 0),
             kit.box(0, -h * 0.42, w * 0.84, h * 0.2, -0.04, -0.01, "plastic_grey", 0),
             kit.star(w * 0.3, h * 0.43 - 0.02, h * 0.045, -0.045, -0.03, "plastic_glossy_yellow")]
    parts += creature(0, h * 0.1, h * 0.16, -0.045, CREATURES[kind % len(CREATURES)], kind)
    m = Matrix.Translation((u, 0, z + h / 2)) @ Matrix.Rotation(math.radians(turn), 4, "Y")
    for obj in parts:
        obj.data.transform(m @ obj.matrix_basis)
        obj.matrix_basis = Matrix.Identity(4)
    return parts


def clock(u, z, r, frame):
    parts = [kit.disc(u, z, r, -0.05, 0, frame, 20), kit.disc(u, z, r * 0.84, -0.055, -0.04, "paper_white", 20),
             kit.box(u, z, 0.035, r * 0.6, -0.066, -0.05, "plastic_dark", 0),
             kit.plate([(u, z + 0.018), (u, z - 0.018), (u + r * 0.42, z + r * 0.2), (u + r * 0.42, z + r * 0.28)], -0.066, -0.05, "plastic_dark"),
             kit.disc(u, z, 0.03, -0.072, -0.05, "plastic_red", 8)]
    for i in range(4):
        a = i * math.pi / 2
        parts.append(kit.disc(u + math.cos(a) * r * 0.68, z + math.sin(a) * r * 0.68, r * 0.06, -0.06, -0.05, "plastic_dark", 6))
    return parts


def cork_board(u, z, w, h, frame):
    """Bacheca di sughero con carte e foglietti appuntati."""
    parts = [kit.box(u, z, w, h, -0.045, 0, frame, 0.012), kit.box(u, z + 0.06, w - 0.12, h - 0.12, -0.048, -0.01, "wood_bleached", 0)]
    pins = [(-0.36, 0.52, 8, 0), (-0.13, 0.56, -5, 1), (0.1, 0.5, 4, 2), (0.34, 0.56, -9, 3), (-0.25, 0.12, -6, 4), (0.0, 0.1, 7, 5), (0.27, 0.14, -3, 6)]
    for a, b, turn, i in pins:
        x, y = u + a * w, z + 0.06 + b * (h - 0.12) * 0.85
        size = (0.2, 0.27) if i % 3 else (0.26, 0.2)
        parts.append(pipeline.rbox((size[0], 0.008, size[1]), (x, -0.053, y + 0.12), 0, "paper_white" if i % 2 else "paper_cream", rot=(0, turn, 0)))
        if i % 3:
            parts.append(pipeline.rbox((size[0] * 0.78, 0.008, size[1] * 0.55), (x, -0.056, y + 0.14), 0, CREATURES[i % 6], rot=(0, turn, 0)))
        parts.append(pipeline.ball((0.016, 0.014, 0.016), (x, -0.064, y + 0.12 + size[1] * 0.42), "plastic_red", 6, 4))
    return parts


def trophy_shelf(u, z, w, wood):
    """Mensola con coppa, box e piantina: sta alta, sopra la testa."""
    parts = [kit.box(u, z, w, 0.05, -0.24, 0, wood, 0.012)]
    for side in (-1, 1):
        parts.append(kit.side_plate([(0, z), (-0.17, z), (0, z - 0.17)], u + side * w * 0.36 - 0.02, u + side * w * 0.36 + 0.02, wood))
    at = u - w * 0.32
    parts.append(pipeline.lathe([(0.075, 0.0), (0.07, 0.04), (0.02, 0.06), (0.025, 0.12), (0.09, 0.19), (0.1, 0.28), (0.085, 0.28)], (at, -0.12, z + 0.05), "paint_gold", 12))
    for i, (dx, h) in enumerate(((-0.06, 0.26), (0.13, 0.22), (0.13, 0.4))):
        low = 0.05 if i < 2 else 0.28
        parts.append(kit.box(u + dx * w, z + low, 0.17, h - (0.18 if i == 2 else 0), -0.2, -0.04, CREATURES[(i * 2 + 1) % 6], 0.01))
    pot = u + w * 0.36
    parts.append(pipeline.lathe([(0.06, 0.0), (0.085, 0.13), (0.07, 0.13)], (pot, -0.12, z + 0.05), "plastic_terracotta", 10))
    parts.append(pipeline.ball((0.12, 0.1, 0.12), (pot, -0.12, z + 0.27), "palm_green", 8, 6))
    return parts


def lightbox(u, z, w, h, frame, back, kind):
    """Poster retroilluminato (livello 4) o al neon (Megastore): la cornice qui, la luce in `Bulbs`."""
    parts = [kit.box(u, z, w, h, -0.05, 0, frame, 0.012), kit.box(u, z + 0.11, w - 0.22, h - 0.22, -0.062, -0.01, back, 0)]
    parts += creature(u, z + h * 0.47, min(w, h) * 0.2, -0.066, CREATURES[kind % 6], kind)
    glow = [kit.box(u, z + 0.05, w - 0.1, h - 0.1, -0.056, -0.02, "emissive_cold", 0)]
    return parts, glow


# --- lampade -----------------------------------------------------------------------------------

def rosette(x, y, top, mat):
    return pipeline.lathe([(0.1, -0.035), (0.13, -0.015), (0.13, 0.0)], (x, y, top), mat, 9)


def dome_lamp(x, y, top, drop, r, paint, metal="plastic_dark"):
    """La lampada a cupola del prototipo: fuori del colore del negozio, dentro crema."""
    z = top - drop
    lamps = [rosette(x, y, top, metal), kit.rod((x, y, z + r * 0.6), (x, y, top), 0.014, metal, 6),
             pipeline.lathe([(r, 0.0), (r * 0.95, r * 0.24), (r * 0.74, r * 0.48), (r * 0.4, r * 0.64), (r * 0.14, r * 0.7)], (x, y, z), paint, 20),
             kit.hoop((x, y, z), r, 0.014, "paint_cream", rot=(0, 0, 0), sides=20)]
    inner = pipeline.lathe([(r * 0.96, 0.004), (r * 0.7, r * 0.4), (r * 0.14, r * 0.6)], (x, y, z - 0.012), "paint_cream", 20)
    bulbs = [pipeline.ball((r * 0.27, r * 0.27, r * 0.27), (x, y, z - r * 0.02), "emissive_warm", 14, 8)]
    return lamps + [inner], bulbs


def globe_lamp(x, y, top, drop, r, paint):
    """Palla di plastica bianca che fa luce, stretta da un anello colorato."""
    z = top - drop
    lamps = [rosette(x, y, top, paint), kit.rod((x, y, z + r), (x, y, top), 0.014, "plastic_glossy_cream", 6),
             pipeline.lathe([(r * 0.62, 0.0), (r * 0.5, r * 0.28), (r * 0.16, r * 0.36)], (x, y, z + r * 0.76), paint, 14),
             kit.hoop((x, y, z), r * 1.04, 0.03, paint, rot=(0, 0, 0), sides=20)]
    return lamps, [pipeline.ball((r, r, r), (x, y, z), "emissive_warm", 18, 10)]


def cone_lamp(x, y, top, drop, r, paint, metal):
    z = top - drop
    lamps = [rosette(x, y, top, metal), kit.rod((x, y, z + r), (x, y, top), 0.016, metal, 6),
             pipeline.lathe([(r, 0.0), (r * 0.98, r * 0.12), (r * 0.36, r * 0.86), (r * 0.16, r * 0.94)], (x, y, z), paint, 18),
             kit.hoop((x, y, z + 0.01), r, 0.018, metal, rot=(0, 0, 0), sides=18),
             pipeline.lathe([(r * 0.95, 0.0), (r * 0.3, r * 0.75)], (x, y, z - 0.01), "paint_cream", 18)]
    return lamps, [pipeline.ball((r * 0.28, r * 0.28, r * 0.28), (x, y, z), "emissive_warm", 10, 6)]


def chandelier(x, y, top, drop, r):
    """Lampadario d'ottone: cerchio, sei bracci e sei globi."""
    z = top - drop
    gold = "paint_gold"
    lamps = [rosette(x, y, top, gold), kit.rod((x, y, z - 0.05), (x, y, top), 0.02, gold, 6),
             kit.hoop((x, y, z), r, 0.024, gold, rot=(0, 0, 0), sides=14), pipeline.ball((0.06, 0.06, 0.07), (x, y, z - 0.05), gold, 8, 5)]
    bulbs = []
    for i in range(6):
        a = math.pi * i / 3
        px, py = x + math.cos(a) * r, y + math.sin(a) * r
        lamps.append(kit.rod((x, y, z), (px, py, z), 0.014, gold, 4))
        lamps.append(pipeline.lathe([(0.03, 0.0), (0.055, 0.04)], (px, py, z), gold, 5))
        bulbs.append(pipeline.ball((0.065, 0.065, 0.075), (px, py, z + 0.1), "emissive_warm", 6, 4))
    return lamps, bulbs


def light_bar(x, y0, y1, top, w, frame):
    """Plafoniera a filo del soffitto, lunga da y0 a y1."""
    y = (y0 + y1) / 2
    lamps = [pipeline.rbox((w, y1 - y0, 0.06), (x, y, top - 0.03), 0.012, frame, segments=1)]
    return lamps, [pipeline.rbox((w - 0.1, y1 - y0 - 0.1, 0.03), (x, y, top - 0.06), 0, "emissive_cold")]


# --- livelli -----------------------------------------------------------------------------------

class Room:
    def __init__(self, level):
        self.level = level
        self.w, self.d = SIZE[level]
        self.paint = kit.LEVELS[level]["paint"]
        self.kit, self.lamps, self.bulbs, self.stairs = [], [], [], []

    def walls(self, base=0.0):
        return [Wall(side, self.level, base) for side in ("back", "left", "right", "front")]

    def light(self, made):
        self.lamps += made[0]
        self.bulbs += made[1]

    def beam(self, size, center, mat, bevel=0.015):
        self.kit.append(pipeline.rbox(size, center, bevel, mat, segments=1))

    def hang(self, wall, us, w, make):
        """Appende `make(u, i)` nei punti `us` dove c'è posto."""
        for i, u in enumerate(us):
            if wall.free(u, w):
                wall.add(make(u, i))
            else:
                print("  niente posto: %s %.2f" % (wall.side, u))


def door_frame(wall, trim, out=0.05):
    """Cornice interna della porta, fuori dal cassonetto della serranda."""
    for a in (wall.door - 0.84, wall.door + 0.72):
        wall.slab(a, a + 0.12, 0, 2.58, out, trim, 0.012)
    wall.slab(wall.door - 0.72, wall.door + 0.72, 2.46, 0.12, out, trim, 0.012)


def wainscot(wall, body, trim, base, height=0.95, step=0.85, raised=None, plinth=0.12):
    wall.run(0, height, 0.007, body, 0)
    wall.panels(plinth + 0.1, height - plinth - 0.2, 0.015, raised or body, step)
    wall.run(0, plinth, FLAT, base)
    wall.run(height, 0.055, FLAT, trim)


def level_1(room):
    """Bottega di quartiere: boiserie verde, travi di legno chiaro, una lampada sola sul tavolo."""
    back, left, right, front = walls = room.walls()
    for wall in walls:
        wainscot(wall, "paint_wainscot", "paint_cream", "paint_cream")
        wall.run(H - 0.09, 0.09, 0.05, "paint_cream", 0.02)
    for y in (-2.6, 0.45, 3.0):
        room.beam((room.w, 0.16, 0.13), (0, y, H - 0.065), "wood_light", 0.02)
    room.hang(back, [-2.95, 0.0], 0.8, lambda u, i: picture(u, 1.98, 0.92, 0.78, "wood_light", ("plastic_glossy_yellow", "plastic_sky")[i], i))
    left.add(giant_card(1.55, 1.3, 1.15, "plastic_glossy_yellow", 0, -9))
    left.add(giant_card(0.65, 1.42, 1.15, "plastic_sky", 4, 2))
    left.add(giant_card(-0.25, 1.28, 1.15, "plastic_pink", 2, 10))
    right.add(cork_board(-0.6, 1.2, 1.9, 1.2, "wood_light"))
    right.add(trophy_shelf(1.75, 2.0, 1.3, "wood_light"))
    right.add(clock(-2.5, 2.2, 0.27, "wood_light"))
    front.add(giant_card(2.6, 1.35, 1.2, "paint_shop", 3, 0))
    door_frame(front, "wood_light")
    room.kit += rug(0, 0.45, 1.55, "fabric_shop", "fabric_cream")
    room.light(dome_lamp(0, 0.45, H - 0.13, 0.52, 0.42, "paint_shop"))
    return walls


def rug(x, y, r, color, border):
    """Tappeto tondo, alto un centimetro e mezzo."""
    return [pipeline.lathe([(r, 0.0), (r, 0.012), (r - 0.02, 0.016)], (x, y, 0), border, 32),
            pipeline.lathe([(r - 0.16, 0.0), (r - 0.16, 0.019)], (x, y, 0), color, 32),
            pipeline.lathe([(r - 0.5, 0.0), (r - 0.5, 0.021)], (x, y, 0), border, 28),
            pipeline.lathe([(r - 0.58, 0.0), (r - 0.58, 0.023)], (x, y, 0), color, 28)]


def level_2(room):
    """Legno chiaro e plastica: doghe crema tondeggianti, fascia arancio, lampade a palla."""
    back, left, right, front = walls = room.walls()
    for wall in walls:
        wall.run(0, 0.95, 0.005, "plastic_glossy_cream", 0)
        wall.panels(0.12, 0.8, 0.016, "plastic_glossy_cream", 0.42, 0.05, 0.016)
        wall.run(0, 0.11, FLAT, "wood_light")
        wall.run(0.95, 0.08, FLAT, room.paint)
        wall.run(2.02 if wall.side != "front" else 2.6, 0.05, 0.02, room.paint)
        wall.run(H - 0.08, 0.08, 0.05, "wood_light", 0.02)
    for x in (-3.3, 0, 3.3):
        room.beam((0.18, room.d, 0.1), (x, 0, H - 0.05), "wood_light", 0.02)
    room.hang(back, [-3.8, 0.0, 3.8], 0.8, lambda u, i: picture(u, 2.14, 1.0, 0.7, "plastic_glossy_cream", (room.paint, "plastic_sky", "plastic_leaf")[i], i + 1))
    # bolle di plastica sul muro, grandi e piccole
    for wall, us in ((left, (-0.55, -2.65)), (right, (1.2, 3.2))):
        for i, u in enumerate(us):
            for du, z, r, color in ((0, 1.62, 0.3, room.paint), (0.42, 1.36, 0.17, "plastic_glossy_yellow"), (0.46, 1.8, 0.12, "plastic_sky")):
                wall.add([kit.disc(u + du, z, r, -0.03, 0, color, 18), kit.disc(u + du, z, r * 0.62, -0.036, -0.02, "plastic_glossy_cream", 16)])
    left.add(trophy_shelf(1.9, 2.2, 1.3, "wood_light"))
    right.add(clock(0.0, 2.45, 0.27, room.paint))
    front.add(giant_card(3.2, 1.3, 1.15, room.paint, 1, -6))
    front.add(giant_card(2.2, 1.36, 1.15, "plastic_sky", 5, 5))
    door_frame(front, "plastic_glossy_cream")
    room.kit += rug(0, 0.45, 1.6, "fabric_shop_2", "fabric_cream")
    for x, y in ((0, 0.45), (-2.3, -2.7), (2.3, -2.7)):
        room.light(globe_lamp(x, y, H, 0.5, 0.2, room.paint))
    return walls


def level_3(room):
    """Legno scuro verniciato, cornici crema e ottone, paralumi lampone."""
    back, left, right, front = walls = room.walls()
    for wall in walls:
        wainscot(wall, "wood_dark", "paint_cream", "wood_dark", 1.05, 1.0, plinth=0.14)
        wall.run(1.9 if wall.side != "front" else 2.62, 0.05, 0.03, "paint_cream", 0.01)
        wall.run(H - 0.16, 0.16, 0.06, "wood_dark", 0.03)
        wall.run(H - 0.2, 0.04, 0.04, "paint_cream", 0.01)
    for y in (-4.4, -1.0, 1.4, 5.2):
        room.beam((room.w, 0.2, 0.12), (0, y, H - 0.06), "wood_dark", 0.02)
    hues = (room.paint, "plastic_sky", "plastic_glossy_yellow", "plastic_leaf")
    room.hang(back, [-4.9, -1.4, 2.8], 0.95, lambda u, i: picture(u, 2.0, 1.1, 0.74, "paint_gold", hues[i], i))
    room.hang(left, [2.2, -1.6], 0.95, lambda u, i: picture(u, 2.0, 1.1, 0.74, "paint_gold", hues[i + 1], i + 3))
    room.hang(right, [-5.0, -0.7, 2.0], 0.95, lambda u, i: picture(u, 2.0, 1.1, 0.74, "paint_gold", hues[(i + 2) % 4], i + 5))
    right.add(clock(3.95, 2.35, 0.27, "paint_gold"))
    left.add(giant_card(-5.6, 1.35, 1.1, room.paint, 2, 0))
    for u in (4.9, 3.4, 1.6, 0.0):
        front.add(giant_card(u, 1.35, 1.15, hues[int(u) % 4], int(u) + 1, 0))
    door_frame(front, "wood_dark")
    for y in (3.525, -2.625):
        room.kit += rug(0, y, 1.6, "fabric_shop_3", "fabric_cream")
        room.light(cone_lamp(0, y, H, 0.62, 0.36, room.paint, "paint_gold"))
    for x, y in ((0, 0), (-4.0, -4.9)):
        room.light(cone_lamp(x, y, H, 0.62, 0.3, room.paint, "paint_gold"))
    return walls


def level_4(room):
    """Plastica lucida e metallo: lastre petrolio, giunti d'acciaio, luci a filo, poster accesi."""
    back, left, right, front = walls = room.walls()
    for wall in walls:
        wall.run(0, 1.12, 0.006, "paint_steel", 0)
        wall.panels(0.13, 0.96, 0.016, room.paint, 1.4, 0.035, 0.008)
        wall.run(0, 0.11, FLAT, "paint_steel")
        wall.run(1.12, 0.04, FLAT, "paint_steel")
        wall.run(1.94 if wall.side != "front" else 2.62, 0.09, 0.025, room.paint)
        wall.run(H - 0.1, 0.1, 0.07, "paint_steel", 0.02)
    hues = (room.paint, "plastic_cyan", "plastic_purple", "plastic_orange")

    def lit(wall, us, z, w, h, shift):
        for i, u in enumerate(us):
            if not wall.free(u, w):
                print("  niente posto: %s %.2f" % (wall.side, u))
                continue
            body, glow = lightbox(u, z, w, h, "paint_steel", hues[(i + shift) % 4], i + shift)
            wall.add(body)
            for obj in glow:
                obj.data.transform(wall.matrix @ obj.matrix_basis)
                obj.matrix_basis = Matrix.Identity(4)
            room.bulbs.extend(glow)

    lit(back, [-0.7], 2.1, 1.5, 0.76, 0)
    lit(left, [3.5, -3.9], 2.1, 1.5, 0.76, 1)
    lit(right, [-6.4, 0.2, 6.4], 2.1, 1.5, 0.76, 2)
    lit(front, [5.6, 1.4, -1.4], 1.35, 0.95, 1.15, 0)
    door_frame(front, "paint_steel")
    for x in (-3.6, 0, 3.6):
        for y in (-5.6, 0.4, 6.2):
            room.light(light_bar(x, y - 2.0, y + 2.0, H, 0.3, "paint_steel"))
    return walls


def level_5(room):
    """Negozio di lusso: boiserie scura, stoffa bordeaux alle pareti, oro e lampadari."""
    back, left, right, front = walls = room.walls()
    for wall in walls:
        wainscot(wall, "wood_dark", "paint_gold", "wood_dark", 1.05, 2.0, plinth=0.16)
        wall.run(0.16, 0.022, FLAT, "paint_gold", 0.004)
        # specchiature di stoffa incorniciate d'oro
        for a, b in wall.spans:
            n = max(1, round((b - a) / 3.0))
            w = (b - a) / n
            for i in range(n):
                u0, u1 = a + i * w + 0.14, a + (i + 1) * w - 0.14
                wall.slab(u0, u1, 1.22, 1.46, 0.01, "paint_gold", 0.003)
                wall.slab(u0 + 0.035, u1 - 0.035, 1.255, 1.39, 0.013, "fabric_shop_5", 0)
        wall.run(H - 0.2, 0.2, 0.08, "wood_dark", 0.04)
        wall.run(H - 0.235, 0.035, 0.05, "paint_gold", 0.01)
    # cassettoni
    for y in range(-10, 13, 4):
        room.beam((room.w, 0.22, 0.12), (0, y, H - 0.06), "wood_dark", 0.02)
    for x in (-6, -2, 2, 6):
        room.beam((0.22, room.d, 0.1), (x, 0, H - 0.05), "wood_dark", 0.02)
    hues = ("plastic_glossy_yellow", "plastic_sky", "plastic_leaf", "plastic_pink")
    room.hang(back, [-3.0, 0.0, 3.0], 1.0, lambda u, i: picture(u, 1.92, 1.2, 0.8, "paint_gold", hues[i], i))
    room.hang(left, [4.5, -4.5], 1.0, lambda u, i: picture(u, 1.92, 1.2, 0.8, "paint_gold", hues[i + 1], i + 3))
    room.hang(right, [-1.5, 1.5], 1.0, lambda u, i: picture(u, 1.92, 1.2, 0.8, "paint_gold", hues[(i + 2) % 4], i + 6))
    room.hang(front, [1.5, -1.6, -4.4], 0.9, lambda u, i: picture(u, 1.45, 0.95, 1.1, "paint_gold", hues[i], i + 2))
    door_frame(front, "paint_gold")
    for x in (-5.2, 0, 5.2):
        for y in (-6, 6):
            room.light(chandelier(x, y, H, 0.52, 0.42))
    return walls


def level_6(room):
    """Megastore: acciaio, vetro e neon, giallo su nero, due piani con le scale in mezzo."""
    all_walls = []
    top = 6.6
    for base, height in ((0.0, 3.2), (STOREY, 3.2)):
        back, left, right, front = walls = room.walls(base)
        all_walls += walls
        for wall in walls:
            wall.run(0, 1.12, 0.006, "paint_night", 0)
            wall.panels(0.15, 0.92, 0.016, "paint_night", 2.8, 0.05, 0.008)
            wall.run(0, 0.12, FLAT, "paint_steel")
            wall.run(1.12, 0.05, FLAT, room.paint)
            high = 1.95 if wall.side != "front" else 2.6
            wall.run(high, 0.22, 0.03, room.paint)
            wall.run(high + 0.22, 0.05, 0.03, "paint_night")
            wall.run(height - 0.24, 0.24, 0.1, "paint_night", 0.02)
            for a, b in wall.spans:
                tube = kit.rod((a + 0.1, -0.13, height - 0.12), (b - 0.1, -0.13, height - 0.12), 0.028, "emissive_neon", 6)
                tube.data.transform(wall.matrix)
                room.bulbs.append(tube)
        if base > 0:
            for u in (-5.6, 5.6):
                back.add([kit.star(u, 2.62, 0.0 + 0.3, -0.07, 0, room.paint)])
        # soffitto nero, opaco se no riflette le luci
        ceiling = base + height
        hole = base == 0
        areas = [(0, 0, room.w, room.d)] if not hole else [
            (0, 11, room.w, 16), (0, -11, room.w, 16), (-5.55, 0, 8.9, 6), (5.55, 0, 8.9, 6)]
        for x, y, w, d in areas:
            room.kit.append(ceiling_panel(x, y, w, d, ceiling - 0.012, "fabric_night"))
        for x in (-7.0, 7.0):
            for y in (-12.8, -4.3, 4.3, 12.8):
                room.light(light_bar(x, y - 3.4, y + 3.4, ceiling - 0.012, 0.36, "paint_steel"))
        for y in (-15.5, -10.0, 10.0, 15.5):
            room.light(cross_bar(0, y, ceiling - 0.012, 7.0, 0.36, "paint_steel"))
        if base == 0:
            door_frame(front, "paint_steel", 0.05)
        else:
            for x in (-3.6, 3.6):
                room.kit.append(kit.rod((x, -room.d / 2 + 0.3, top - 0.3), (x, room.d / 2 - 0.3, top - 0.3), 0.17, "paint_steel", 10))
    lit = [(all_walls[3], [8.0, 4.6, 1.2, -2.2], 1.5, 1.1, 1.0), (all_walls[7], [6.0, 2.0, -2.0, -6.0], 1.3, 1.5, 1.2)]
    hues = (room.paint, "plastic_cyan", "plastic_magenta", "plastic_leaf")
    for wall, us, z, w, h in lit:
        for i, u in enumerate(us):
            body, glow = lightbox(u, z, w, h, "paint_night", hues[i], i)
            wall.add(body)
            for obj in glow:
                obj.data.transform(wall.matrix @ obj.matrix_basis)
                obj.matrix_basis = Matrix.Identity(4)
            room.bulbs.extend(glow)
    # la corsia gialla dalla porta alle scale
    for x, y, w, d in ((8.6, -14.5, 0.12, 8.5), (0, -10.2, 17.3, 0.12), (-1.25, -6.7, 0.12, 7.1), (1.25, -6.7, 0.12, 7.1)):
        room.kit.append(ceiling_panel(x, y, w, d, 0.0115, room.paint, up=True))
    room.stairs += stairs(room.paint)
    return all_walls


def ceiling_panel(x, y, w, d, z, mat, up=False):
    bm = bmesh.new()
    a, b, c, e = x - w / 2, x + w / 2, y - d / 2, y + d / 2
    points = [(a, c, z), (b, c, z), (b, e, z), (a, e, z)]
    bm.faces.new([bm.verts.new(p) for p in (points if up else reversed(points))])
    mesh = bpy.data.meshes.new("panel")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("panel", mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(pipeline.material(mat))
    return obj


def cross_bar(x, y, top, length, w, frame):
    lamps = [pipeline.rbox((length, w, 0.06), (x, y, top - 0.03), 0.012, frame, segments=1)]
    return lamps, [pipeline.rbox((length - 0.1, w - 0.1, 0.03), (x, y, top - 0.06), 0, "emissive_cold")]


def stairs(paint):
    """Diciassette gradini tra y −3 e +3 (si sale verso il fondo), con la ringhiera piena (ferma gli sguardi, quindi non è di vetro)."""
    parts = []
    n, run_, rise = 17, 6.0 / 17, 0.2
    for i in range(n):
        y = -3.0 + run_ * (i + 0.5)
        z = 0.1 + rise * i
        parts.append(pipeline.rbox((2.16, run_, 0.05), (0, y, z - 0.025), 0, "plastic_grey"))
        parts.append(pipeline.rbox((2.16, 0.015, max(0.1, rise)), (0, y - run_ / 2 + 0.008, z - max(0.1, rise) / 2), 0, "paint_night"))
        parts.append(pipeline.rbox((2.17, 0.045, 0.056), (0, y - run_ / 2 + 0.0185, z - 0.024), 0, paint))
    for side in (-1, 1):
        # il fianco della rampa, pieno fino a terra come la sua collisione
        parts.append(kit.side_plate([(-3.0, 0.0), (3.0, 0.0), (3.0, 3.3), (2.9, 3.3), (-3.0, 0.1)],
                                    side * 1.1 - (0.03 if side > 0 else 0), side * 1.1 + (0.03 if side < 0 else 0), "paint_night"))
    # ringhiera del piano di sopra: 1 m, spessa 8 cm
    z0 = STOREY
    rails = [((-1.14, -3.08), (-1.14, 3.0)), ((1.14, -3.08), (1.14, 3.0)), ((-1.18, -3.04), (1.18, -3.04))]
    for (ax, ay), (bx, by) in rails:
        along = ax == bx
        length = (by - ay) if along else (bx - ax)
        cx, cy = (ax + bx) / 2, (ay + by) / 2
        size = lambda t, h: (t, length, h) if along else (length, t, h)  # noqa: E731
        parts.append(pipeline.rbox(size(0.08, 0.06), (cx, cy, z0 + 0.97), 0.02, "paint_steel", segments=1))
        parts.append(pipeline.rbox(size(0.08, 0.1), (cx, cy, z0 + 0.05), 0.012, paint, segments=1))
        parts.append(pipeline.rbox(size(0.03, 0.84), (cx, cy, z0 + 0.52), 0, "paint_night"))
        posts = 4 if along else 1
        for i in range(posts + 1):
            t = i / posts
            parts.append(pipeline.rbox((0.06, 0.06, 0.9), (ax + (bx - ax) * t, ay + (by - ay) * t, z0 + 0.5), 0, "paint_steel"))
    # il bordo del solaio attorno al vano
    for side in (-1, 1):
        parts.append(pipeline.rbox((0.02, 6.0, 0.22), (side * 1.105, 0, 3.3), 0, paint))
    return parts


LEVELS = {1: level_1, 2: level_2, 3: level_3, 4: level_4, 5: level_5, 6: level_6}


def build(level):
    pipeline.empty_scene()
    room = Room(level)
    parts = room.kit
    for wall in LEVELS[level](room):
        parts += wall.finish()
    names = {"Kit": parts, "Lamps": room.lamps, "Bulbs": room.bulbs, "Stairs": room.stairs}
    counts = {}
    for name, objs in names.items():
        if objs:
            counts[name] = kit.count(pipeline.join(objs, name))
    total = sum(counts.values())
    print("interno %d: %d triangoli %s" % (level, total, counts))
    if total > BUDGET:
        raise SystemExit("Interno %d: %d triangoli, il budget è %d" % (level, total, BUDGET))
    name = "shop_interior_l%d" % level
    pipeline.export(pipeline.path("assets", "models", name + ".glb"), pipeline.path("blender", "models", name + ".blend"))


if __name__ == "__main__":
    asked = [int(a) for a in sys.argv[sys.argv.index("--") + 1:]] if "--" in sys.argv else list(LEVELS)
    for number in asked:
        build(number)
