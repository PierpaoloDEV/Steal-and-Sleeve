"""Una tasca dietro dei passanti (`passerby_model.tscn`, SPEC §3.9), cucita in fondo alla maglia: piatta, a punta in
basso, con le cuciture del colore dei dettagli e gonfia in cima, dove entra la bustina. Origine nella punta, sul
piano della maglia; il fronte verso −Y. Lancio: blender -b -P blender/models/back_pocket.py
"""

import os
import sys

import bmesh

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import people as P  # noqa: E402
import pipeline  # noqa: E402

BUDGET = {"back_pocket": 260}
WIDTH, HEIGHT, POINT = 0.158, 0.128, 0.034
EDGE, BULGE = 0.012, 0.034  # quanto sporge ai bordi, e quanto di più in cima al centro
COLS, ROWS = 8, 5
INSIDE = 0.03  # quanto entra nella maglia, che è curva


def depth(u, v):
    return EDGE + BULGE * v ** 0.6 * (1 - u ** 4)


def bottom(u):
    return POINT * abs(u)


def spot(u, v, off=0.0):
    z = bottom(u) + (HEIGHT - bottom(u)) * v
    return (u * WIDTH / 2 * (0.94 + 0.06 * v), -depth(u, v) - off, z)


def back_pocket():
    us = [2 * i / COLS - 1 for i in range(COLS + 1)]
    bm = bmesh.new()
    rows = [[bm.verts.new(spot(u, r / ROWS)) for u in us] for r in range(ROWS + 1)]
    for a, b in zip(rows, rows[1:]):
        for i in range(COLS):
            bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
    # Il bordo fino alla maglia, e il fondo della tasca appena sotto l'orlo.
    rim = rows[0] + [r[-1] for r in rows[1:]] + rows[-1][-2::-1] + [r[0] for r in rows[-2:0:-1]]
    back = [bm.verts.new((v.co.x, INSIDE, v.co.z)) for v in rim]
    top = {v for v in rows[-1]}
    for i in range(len(rim)):
        j = (i + 1) % len(rim)
        if rim[i] in top and rim[j] in top:
            continue
        bm.faces.new((rim[i], rim[j], back[j], back[i]))
    front = [bm.verts.new((v.co.x, v.co.y + 0.004, HEIGHT - 0.012)) for v in rows[-1]]
    behind = [bm.verts.new((v.co.x, INSIDE, HEIGHT - 0.012)) for v in rows[-1]]
    for i in range(COLS):
        bm.faces.new((front[i], front[i + 1], behind[i + 1], behind[i]))
        bm.faces.new((rows[-1][i], rows[-1][i + 1], front[i + 1], front[i]))
    parts = [P._object("cloth", bm, "fabric_shop", 40)]
    # Le cuciture: una riga sotto l'orlo e una lungo il bordo.
    bm = bmesh.new()
    for lo, hi in ((0.80, 0.85),):
        a = [bm.verts.new(spot(u * 0.97, lo, 0.0015)) for u in us]
        b = [bm.verts.new(spot(u * 0.97, hi, 0.0015)) for u in us]
        for i in range(COLS):
            bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
    a = [bm.verts.new(spot(u * 0.88, 0.09, 0.0015)) for u in us]
    b = [bm.verts.new(spot(u * 0.88, 0.13, 0.0015)) for u in us]
    for i in range(COLS):
        bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
    seam = P._object("seam", bm, "fabric_shirt", None)
    # Superfici aperte: il fronte guarda −Y.
    if seam.data.polygons[0].normal.y > 0:
        seam.data.flip_normals()
    pipeline.join(parts + [seam], "BackPocket")


pipeline.build_all([back_pocket], BUDGET)
