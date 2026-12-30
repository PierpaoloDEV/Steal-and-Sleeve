"""Il kit del retrobottega (SPEC §6.1 e §12.6, guida di stile §5): dal locale piccolo al capannone.

Un solo `.glb`, `backroom_kit.glb`, con un oggetto per pezzo; all'import ogni mesh diventa
`assets/meshes/backroom/<nome>.tres`. Tre stili, uno per epoca della stanza:
- `home` (livelli 1 e 2): boiserie di doghe e travi, come il locale;
- `store` (3 e 4): fascia pomodoro, pilastrini di legno, travi più robuste;
- `hall` (dal 5): lamiera grecata, cordolo di cemento e capriate d'acciaio.

I pezzi di ogni stile:
- `<stile>_wall`: un modulo di muro largo 1,5 m come una cella (`Backroom.CELL`): origine a terra a
  sinistra, sul filo del muro, sporge verso −Y. Sotto i 2 m sporge al massimo `FLAT`;
- `<stile>_beam`: 1,5 m di trave o capriata, origine al soffitto (y = 0 è il centro della trave);
- `<stile>_doorway`: il passaggio dal locale, largo due moduli: origine sul muro di mezzo;
- `<stile>_bay…`: la baia di carico attorno al varco del garage, larga 6 m; origine al centro del varco.
Poi `neon_lamp` (la plafoniera), `garage` (pareti attrezzate e saracinesca) e `helipad` (il tetto).
Le scene ripetono i moduli con una MultiMesh: chi allarga la stanza ne aggiunge, non li stira.
Lancio: blender -b -P blender/models/backroom.py
"""

import math
import os
import sys

import bmesh
from mathutils import Matrix

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pipeline  # noqa: E402
import shop_kit as kit  # noqa: E402
from pipeline import rbox  # noqa: E402

CELL = 1.5
H = 3.5  # dal pavimento al soffitto
FLAT = 0.018
RED, CREAM, WOOD, DARK = "paint_tomato", "paint_cream", "wood_light", "wood_walnut"
STEEL, YELLOW, BLACK = "paint_steel", "plastic_glossy_yellow", "plastic_dark"
WALL_T = 0.2  # spessore dei muri


class Piece:
    """Un pezzo fatto di facce: niente retro e niente testate dove il modulo dopo continua."""

    def __init__(self):
        self.bm, self.parts = {}, []

    def quad(self, points, mat):
        bm = self.bm.setdefault(mat, bmesh.new())
        bm.faces.new([bm.verts.new(p) for p in points])

    def strip(self, profile, a, b, mat):
        """Profilo (y, z) dal basso in alto, tirato da x = a a x = b. Guarda verso −Y."""
        for (y0, z0), (y1, z1) in zip(profile, profile[1:]):
            self.quad([(a, y0, z0), (b, y0, z0), (b, y1, z1), (a, y1, z1)], mat)

    def band(self, a, b, z, h, out, mat, c=0.005):
        """Fascia continua: sotto, davanti con lo spigolo smussato, sopra."""
        c = min(c, out * 0.7)
        self.strip([(0, z), (-out + c, z), (-out, z + c), (-out, z + h - c), (-out + c, z + h), (0, z + h)], a, b, mat)

    def slab(self, a, b, z, h, out, mat, c=0.005, back=0.0):
        """Lastra chiusa ai lati: smusso davanti, senza il dietro."""
        c = min(c, (out + back) * 0.7, (b - a) / 3, h / 3)
        low = [(a, back, z), (b, back, z), (b, back, z + h), (a, back, z + h)]
        mid = [(a, c - out, z), (b, c - out, z), (b, c - out, z + h), (a, c - out, z + h)]
        top = [(a + c, -out, z + c), (b - c, -out, z + c), (b - c, -out, z + h - c), (a + c, -out, z + h - c)]
        for ring, up in ((low, mid), (mid, top)):
            for i in range(4):
                j = (i + 1) % 4
                self.quad([ring[i], ring[j], up[j], up[i]], mat)
        self.quad(top, mat)

    def add(self, *objs):
        self.parts += objs

    def finish(self, name, shift=0.0, turn=None):
        for mat, bm in self.bm.items():
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0001)
            mesh = kit.bpy.data.meshes.new("part")
            bm.to_mesh(mesh)
            bm.free()
            obj = kit.bpy.data.objects.new("part", mesh)
            kit.bpy.context.collection.objects.link(obj)
            mesh.materials.append(pipeline.material(mat))
            self.parts.append(obj)
        out = pipeline.join(self.parts, name)
        out.data.transform(out.matrix_basis)
        out.matrix_basis = Matrix.Identity(4)
        out.location.x = shift  # solo per vederli in fila nel .blend: la mesh non cambia
        return out


# --- muri --------------------------------------------------------------------------------------

def home_wall(p, a, b, ends=False):
    p.band(a, b, 0, 0.12, FLAT, RED)
    n = max(1, round((b - a) / 0.3))
    w = (b - a) / n
    for i in range(n):  # doghe dritte, con la fuga tra l'una e l'altra
        x = a + i * w
        p.strip([(-0.012, 0.12), (-0.012, 0.98)], x + 0.012, x + w - 0.012, WOOD)
        p.quad([(x, -0.004, 0.12), (x + 0.012, -0.012, 0.12), (x + 0.012, -0.012, 0.98), (x, -0.004, 0.98)], DARK)
        p.quad([(x + w - 0.012, -0.012, 0.12), (x + w, -0.004, 0.12), (x + w, -0.004, 0.98), (x + w - 0.012, -0.012, 0.98)], DARK)
    p.band(a, b, 0.98, 0.06, FLAT, CREAM)
    p.band(a, b, H - 0.1, 0.1, 0.04, CREAM, 0.015)


def store_wall(p, a, b, ends=False):
    p.band(a, b, 0, 0.16, FLAT - 0.006, "stone_grey")  # dietro i montanti
    p.strip([(-0.006, 0.16), (-0.006, 1.2)], a, b, RED)
    p.band(a, b, 1.2, 0.07, 0.014, CREAM)
    p.band(a, b, 2.75, 0.07, 0.014, RED)
    x = a if ends else a - 0.07
    p.slab(x, x + 0.14, 0, 3.2, FLAT, WOOD)
    p.slab(x - 0.04, x + 0.18, 3.2, 0.3, 0.08, WOOD, 0.015)


def hall_wall(p, a, b, ends=False):
    p.band(a, b, 0, 0.4, 0.015, "stone_grey", 0.008)
    n = max(1, round((b - a) / 0.5))
    w = (b - a) / n
    for low, high, mat in ((0.4, 1.25, RED), (1.4, H, "plaster_white")):
        for i in range(n):  # la greca della lamiera
            x = a + i * w
            row = [(x, -0.006), (x + w * 0.4, -0.006), (x + w * 0.5, -0.014), (x + w * 0.9, -0.014), (x + w, -0.006)]
            for (x0, y0), (x1, y1) in zip(row, row[1:]):
                p.quad([(x0, y0, low), (x1, y1, low), (x1, y1, high), (x0, y0, high)], mat)
    p.band(a, b, 1.25, 0.15, 0.0155, CREAM)
    x = a if ends else a - 0.09
    p.strip([(-FLAT, 0), (-FLAT, 2.1)], x, x + 0.18, STEEL)
    for u, v in (((x, 0), (x, -0.1)), ((x, -0.1), (x + 0.18, -0.1)), ((x + 0.18, -0.1), (x + 0.18, 0))):
        p.quad([(*u, 2.1), (*v, 2.1), (*v, H), (*u, H)], STEEL)
    p.quad([(x, -0.1, 2.1), (x, 0, 2.1), (x + 0.18, 0, 2.1), (x + 0.18, -0.1, 2.1)], STEEL)


WALLS = {"home": home_wall, "store": store_wall, "hall": hall_wall}


# --- soffitto ----------------------------------------------------------------------------------

def under(p, y, half, z0, z1, mat, a=0.0, b=CELL):
    """Trave lungo x: i due fianchi e sotto, con lo smusso."""
    c = 0.015
    ring = [(y + half, z1), (y + half, z0 + c), (y + half - c, z0), (y - half + c, z0), (y - half, z0 + c), (y - half, z1)]
    for (y0, za), (y1, zb) in zip(ring, ring[1:]):
        p.quad([(a, y0, za), (a, y1, zb), (b, y1, zb), (b, y0, za)], mat)


def home_beam(p):
    under(p, 0, 0.08, -0.15, 0, WOOD)


def store_beam(p):
    under(p, 0, 0.12, -0.2, 0, WOOD)
    under(p, 0, 0.13, -0.215, 0, STEEL, CELL / 2 - 0.05, CELL / 2 + 0.05)


def hall_beam(p):
    """Capriata: due correnti d'acciaio e i puntoni a zig zag."""
    under(p, 0, 0.07, -0.08, 0, RED)
    under(p, 0, 0.06, -0.5, -0.42, RED)
    p.quad([(0, -0.06, -0.42), (CELL, -0.06, -0.42), (CELL, 0.06, -0.42), (0, 0.06, -0.42)], RED)
    for x0, x1, z0, z1 in ((0, CELL / 2, -0.43, -0.07), (CELL / 2, CELL, -0.07, -0.43)):
        w = 0.05
        for y, flip in ((-0.03, False), (0.03, True)):
            face = [(x0 - w / 2, y, z0), (x0 + w, y, z0), (x1 + w / 2, y, z1), (x1 - w, y, z1)]
            p.quad(face[::-1] if flip else face, STEEL)
        side = -1 if z0 < z1 else 1  # il lato di sotto, quello che si vede
        a, b = (x0 + w, x1 + w / 2) if side < 0 else (x0 - w / 2, x1 - w)
        p.quad([(a, -0.03, z0), (a, 0.03, z0), (b, 0.03, z1), (b, -0.03, z1)], STEEL)


# --- il passaggio dal locale -------------------------------------------------------------------

def doorway(p, style):
    """Due moduli visti dal retrobottega. Il passaggio (x −2,4…−1,0) qui, girati, va da 1,0 a 2,4."""
    a, b = 1.0, 2.4
    WALLS[style](p, 0, a - 0.14, True)
    WALLS[style](p, b + 0.14, 2 * CELL, True)
    trim = {"home": WOOD, "store": WOOD, "hall": STEEL}[style]
    p.slab(a - 0.14, a, 0, 2.34, 0.035, trim, 0.01)
    p.slab(b, b + 0.14, 0, 2.34, 0.035, trim, 0.01)
    p.slab(a, b, 2.2, 0.14, 0.035, trim, 0.01)
    p.slab(a + 0.3, b - 0.3, 2.42, 0.3, 0.05, RED, 0.02)  # l'insegnetta: una stella verso il negozio
    p.add(kit.star((a + b) / 2, 2.57, 0.11, -0.06, -0.045, CREAM))
    if style == "hall":
        p.strip([(-0.006, 2.34), (-0.006, H)], a - 0.14, b + 0.14, "plaster_white")
    else:
        p.band(0, 2 * CELL, H - 0.1, 0.1, 0.04, CREAM, 0.015)


# --- la baia di carico -------------------------------------------------------------------------

def bay(p, style, half):
    """Il varco del garage: montanti a strisce, paracolpi di gomma, architrave e riga gialla a terra."""
    post = 0.2
    WALLS[style](p, -2 * CELL, -half - post, True)
    WALLS[style](p, half + post, 2 * CELL, True)
    for side in (-1, 1):
        x = side * (half + post / 2)
        p.slab(x - post / 2, x + post / 2, 0, 2.6, 0.05, YELLOW, 0.012, WALL_T)
        for i in range(5):  # le strisce nere in diagonale, sul davanti
            z = 0.22 + i * 0.5
            points = [(x - post / 2 + 0.012, z), (x + post / 2 - 0.012, z + 0.18), (x + post / 2 - 0.012, z + 0.4), (x - post / 2 + 0.012, z + 0.22)]
            p.quad([(u, -0.0515, v) for u, v in points], BLACK)
    p.slab(-half - post - 0.08, half + post + 0.08, 2.6, 0.34, 0.09, RED, 0.02, 0.0)
    p.strip([(-0.09, 2.6), (WALL_T, 2.6)], -half, half, CREAM)
    for i in range(3):
        p.add(kit.star((i - 1) * 1.1, 2.77, 0.1, -0.1, -0.085, CREAM))
    # riga gialla sul pavimento, piatta
    for x0, x1, y0, y1 in ((-half, half, -0.62, -0.5), (-half, -half + 0.12, -0.5, WALL_T), (half - 0.12, half, -0.5, WALL_T)):
        p.quad([(x0, y0, 0.024), (x1, y0, 0.024), (x1, y1, 0.024), (x0, y1, 0.024)], YELLOW)


# --- lampade, garage, tetto --------------------------------------------------------------------

def neon_lamp(p):
    """Plafoniera con due tubi freddi: origine al soffitto, lunga lungo x."""
    for x in (-0.5, 0.5):
        p.add(kit.rod((x, 0, -0.5), (x, 0, 0), 0.008, BLACK, 3))
    p.add(kit._extrude([[(x, y, z) for y, z in ((-0.15, -0.56), (-0.07, -0.5), (0.07, -0.5), (0.15, -0.56), (0.13, -0.575), (-0.13, -0.575))]
                        for x in (-0.68, 0.68)], RED))
    for y in (-0.06, 0.06):
        p.add(kit.rod((-0.63, y, -0.59), (0.63, y, -0.59), 0.026, "emissive_cold", 4))


def garage(p):
    """L'interno del garage, 4,4 × 6,4 m: origine sul muro di fondo, il garage va verso +Y."""
    near, far, half = 0.1, 6.5, 2.2
    walls = Piece()
    for side in (-1, 1):
        wall = Piece()
        length = far - near
        wall.band(0, length, 0, 0.3, FLAT, "stone_grey")
        wall.strip([(-0.006, 0.3), (-0.006, 1.2)], 0, length, RED)
        wall.band(0, length, 1.2, 0.07, 0.014, CREAM)
        # pannello forato con gli attrezzi, uno per lato
        at = length / 2 + side * 0.6
        wall.slab(at - 0.8, at + 0.8, 1.42, 0.85, FLAT, "wood_cork", 0.004)
        tools = [
            [(-0.6, 0.12), (-0.54, 0.12), (-0.54, 0.5), (-0.5, 0.6), (-0.53, 0.7), (-0.57, 0.62), (-0.61, 0.7), (-0.64, 0.6), (-0.6, 0.5)],
            [(-0.3, 0.12), (-0.25, 0.12), (-0.25, 0.52), (-0.12, 0.52), (-0.12, 0.66), (-0.42, 0.66), (-0.42, 0.52), (-0.3, 0.52)],
            [(0.06, 0.12), (0.14, 0.12), (0.14, 0.4), (0.115, 0.42), (0.115, 0.7), (0.085, 0.7), (0.085, 0.42), (0.06, 0.4)],
            [(0.34, 0.3), (0.7, 0.12), (0.7, 0.2), (0.46, 0.44), (0.4, 0.56), (0.3, 0.5)]]
        for shape, mat in zip(tools, ("metal_steel", WOOD, YELLOW, "plastic_blue")):
            wall.add(kit.plate([(at + u, 1.42 + v) for u, v in shape], -0.036, -0.015, mat))
        made = wall.finish("side")
        turn, x, y = (90, -half, near) if side < 0 else (-90, half, far)
        made.data.transform(Matrix.Translation((x, y, 0)) @ Matrix.Rotation(math.radians(turn), 4, "Z"))
        walls.add(made)
    # la saracinesca: doghe bombate, due oblò e la maniglia
    door = Piece()
    n, w = 13, 2 * half
    step = H / n
    for i in range(n):
        z = i * step
        mat = RED if i in (4, 5) else STEEL
        door.strip([(-0.01, z), (-0.035, z + 0.03), (-0.035, z + step - 0.03), (-0.01, z + step)], 0, w, mat)
    for side in (-1, 1):
        x = w / 2 + side * (half - 0.07)
        door.slab(x - 0.07, x + 0.07, 0, H, 0.07, BLACK, 0.01)
    for x in (w / 2 - 0.85, w / 2 + 0.85):
        door.slab(x - 0.42, x + 0.42, 1.95, 0.42, 0.055, CREAM, 0.012)
        door.slab(x - 0.35, x + 0.35, 2.02, 0.28, 0.058, "window_pane", 0.002)
    door.slab(w / 2 - 0.25, w / 2 + 0.25, 0.62, 0.07, 0.08, YELLOW, 0.01)
    made = door.finish("door")
    made.data.transform(Matrix.Translation((-half, far, 0)))
    walls.add(made)
    # posto del veicolo segnato a terra
    for x in (-1.95, 1.95):
        p.quad([(x - 0.05, near + 0.6, 0.024), (x + 0.05, near + 0.6, 0.024), (x + 0.05, far - 0.3, 0.024), (x - 0.05, far - 0.3, 0.024)], YELLOW)
    p.add(*walls.parts)


def helipad(p):
    """L'eliporto sul tetto del garage: origine sul tetto, al centro."""
    from pipeline import lathe
    p.add(lathe([(2.3, 0.0), (2.3, 0.1), (2.24, 0.14)], (0, 0, 0), "stone_dark", 22),
          lathe([(2.05, 0.13), (2.05, 0.15)], (0, 0, 0), YELLOW, 22), lathe([(1.85, 0.14), (1.85, 0.16)], (0, 0, 0), "stone_dark", 22))
    for x, y, w, d in ((-0.55, 0, 0.3, 1.8), (0.55, 0, 0.3, 1.8), (0, 0, 0.9, 0.3)):
        p.add(rbox((w, d, 0.02), (x, y, 0.165), 0, CREAM))
    for i in range(6):
        a = math.pi / 6 + i * math.pi / 3
        x, y = math.cos(a) * 2.16, math.sin(a) * 2.16
        p.add(pipeline.ball((0.07, 0.07, 0.07), (x, y, 0.16), "emissive_warm", 8, 5))


PIECES = {}
for _style in WALLS:
    PIECES[_style + "_wall"] = (lambda p, s=_style: WALLS[s](p, 0, CELL), 100)
    PIECES[_style + "_doorway"] = (lambda p, s=_style: doorway(p, s), 700)
PIECES.update({
    "home_beam": (home_beam, 20), "store_beam": (store_beam, 40), "hall_beam": (hall_beam, 60),
    "home_bay": (lambda p: bay(p, "home", 1.7), 700), "store_bay": (lambda p: bay(p, "store", 1.7), 700),
    "store_bay_wide": (lambda p: bay(p, "store", 2.2), 700), "hall_bay_wide": (lambda p: bay(p, "hall", 2.2), 700),
    "neon_lamp": (neon_lamp, 120), "garage": (garage, 1500), "helipad": (helipad, 1200),
})

if __name__ == "__main__":
    pipeline.empty_scene()
    at = 0.0
    for name, (make, budget) in PIECES.items():
        piece = Piece()
        make(piece)
        obj = piece.finish(name, at)
        at += 7.0
        used = kit.count(obj)
        print("%s: %d triangoli" % (name, used))
        if used > budget:
            raise SystemExit("%s: %d triangoli, il budget è %d" % (name, used, budget))
    pipeline.export(pipeline.path("assets", "models", "backroom_kit.glb"), pipeline.path("blender", "models", "backroom_kit.blend"))
