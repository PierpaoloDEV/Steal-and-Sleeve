"""I tre vortici della Granata risucchiatutto (SPEC §3.8 B, §12.6): Tromba d'aria, Sciacquone, Buco
nero. Qui ci sono solo le forme; girano, ondeggiano e prendono i colori dagli shader dei materiali
`vortex_*`, e `Vortex` li ingrandisce.

Le UV servono agli shader: u il giro, v l'altezza (Tromba d'aria) o la distanza dal centro.
Lancio: blender -b -P blender/models/vortices.py
"""

import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import bmesh  # noqa: E402
import bpy  # noqa: E402

import pipeline  # noqa: E402

BUDGET = {"vortex_tornado": 2000, "vortex_drain": 2000, "vortex_black_hole": 2000}

HEIGHT = 2.9


def surface(name, rows, mat, closed=True):
    """Superficie a griglia: `rows` è una lista di righe di (punto, uv). `closed`: l'ultima colonna
    ripete la prima, con la u a fine giro."""
    bm = bmesh.new()
    layer = bm.loops.layers.uv.new("UVMap")
    grid = [[(bm.verts.new(p), uv) for p, uv in row] for row in rows]
    for a, b in zip(grid, grid[1:]):
        for i in range(len(a) - 1):
            face = bm.faces.new([a[i][0], a[i + 1][0], b[i + 1][0], b[i][0]])
            for loop, (_, uv) in zip(face.loops, (a[i], a[i + 1], b[i + 1], b[i])):
                loop[layer].uv = uv
            face.smooth = True
    if closed:
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
        bmesh.ops.dissolve_degenerate(bm, edges=bm.edges[:], dist=1e-6)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    mesh.materials.append(pipeline.material(mat))
    return obj


def funnel(t, top):
    """Il raggio dell'imbuto alla quota `t` (0–1): stretto in basso, si apre di colpo in cima."""
    return 0.13 + (top - 0.13) * t ** 1.7


def cone(name, top, mat, sides=24, rows=9):
    grid = []
    for r in range(rows):
        t = r / (rows - 1)
        grid.append([((math.cos(math.tau * i / sides) * funnel(t, top), math.sin(math.tau * i / sides) * funnel(t, top),
                       t * HEIGHT), (i / sides, t)) for i in range(sides + 1)])
    return surface(name, grid, mat)


def puffs(name, spots, mat):
    """Sbuffi e schizzi a palla: `spots` sono (centro, raggio)."""
    parts = [pipeline.ball((r, r, r * 0.85), c, mat, 8, 5) for c, r in spots]
    return pipeline.join(parts, name)


def vortex_tornado():
    """Imbuto di vento alto 2,9 m: fuori il velo, dentro tre nastri spessi, a terra la polvere."""
    cone("Outer", 1.5, "vortex_wind")
    bands = []
    for band in range(3):
        rows = []
        steps = 26
        for i in range(steps + 1):
            t = 0.04 + 0.93 * i / steps
            a = math.tau * (band / 3 + 1.35 * t)
            wide = (0.05 + 0.19 * t) * math.sin(math.pi * min(1, (i + 0.4) / steps)) ** 0.5
            row = []
            for k, side in ((-1, 0), (0, 0.5), (1, 1)):
                z = t * HEIGHT + k * wide
                out = funnel(max(0, min(1, z / HEIGHT)), 1.32) + (0.03 if k == 0 else 0)
                row.append(((math.cos(a) * out, math.sin(a) * out, z), (side, t)))
            rows.append(row)
        bands.append(surface("band", rows, "vortex_ribbon", closed=False))
    pipeline.join(bands, "Inner")
    dice = random.Random(3)
    spots = []
    for i in range(11):
        a = math.tau * i / 11
        r = dice.uniform(0.32, 0.55)
        size = dice.uniform(0.09, 0.17)
        spots.append(((math.cos(a) * r, math.sin(a) * r, size * 0.6), size))
    puffs("Dust", spots, "vortex_dust")


def vortex_drain():
    """Gorgo sul pavimento, 1 m di raggio: il bordo sale, quattro onde a spirale scendono nel buco."""
    sides, rows = 40, 11
    # il fondo del buco: chiude il centro, se no si vede il pavimento
    grid = [[((0, 0, 0.006), (i / sides, 0.0)) for i in range(sides + 1)]]
    for r in range(rows):
        d = 0.1 + 0.9 * (r / (rows - 1))
        bowl = 0.012 + 0.1 * math.sin(math.pi * min(1, d ** 1.6)) * d
        row = []
        for i in range(sides + 1):
            a = math.tau * i / sides
            wave = max(0.0, math.sin(a * 4 + 7 / (d + 0.35))) ** 1.5
            fade = math.sin(math.pi * (d - 0.1) / 0.9)
            row.append(((math.cos(a) * d, math.sin(a) * d, bowl + 0.055 * wave * fade), (i / sides, d)))
        grid.append(row)
    surface("Whirl", grid, "vortex_drain")
    dice = random.Random(5)
    foam = []
    for i in range(16):
        a = math.tau * (i + dice.uniform(-0.3, 0.3)) / 16
        d = dice.uniform(0.86, 0.98)
        size = dice.uniform(0.025, 0.055)
        foam.append(((math.cos(a) * d, math.sin(a) * d, 0.03), size))
    puffs("Foam", foam, "vortex_foam")


def vortex_black_hole():
    """Sfera nera di 0,4 m, il disco di luce che le gira attorno e i sassi che ci cadono dentro."""
    void = pipeline.ball((0.4, 0.4, 0.4), (0, 0, 0), "vortex_void", 24, 14)
    void.name = void.data.name = "Void"
    sides = 40
    grid = []
    # il disco ha spessore: sale verso il centro e si assottiglia fuori, sopra e sotto
    for d, h in ((1.45, 0.0), (1.1, 0.03), (0.8, 0.055), (0.58, 0.06), (0.5, 0.0), (0.58, -0.06), (0.8, -0.055),
                 (1.1, -0.03), (1.45, 0.0)):
        grid.append([((math.cos(math.tau * i / sides) * d, math.sin(math.tau * i / sides) * d, h),
                      (i / sides, (d - 0.5) / 0.95)) for i in range(sides + 1)])
    surface("Ring", grid, "vortex_ring")
    dice = random.Random(11)
    rocks = []
    for i in range(12):
        a = math.tau * (i + dice.uniform(-0.35, 0.35)) / 12
        d = dice.uniform(0.75, 1.5)
        size = dice.uniform(0.035, 0.075)
        rocks.append(pipeline.rbox((size, size * 0.8, size * 1.2), (math.cos(a) * d, math.sin(a) * d, dice.uniform(-0.14, 0.14)),
                                   size * 0.18, "vortex_shard", segments=1, rot=[dice.uniform(0, 90) for _ in range(3)]))
    pipeline.join(rocks, "Shards")


if __name__ == "__main__":
    pipeline.build_all((vortex_tornado, vortex_drain, vortex_black_hole), BUDGET)
