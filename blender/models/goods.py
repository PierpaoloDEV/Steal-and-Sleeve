"""La merce e la chiave (SPEC §3.6, §12.6; guida di stile §1 e §4): bustina, bustina sdraiata dei
nastri, box da 12 con le sue rifiniture, chiave della vetrinetta.

Bustina e box prendono dal codice la confezione del loro set (`pack_face.gdshader`), che legge le
coordinate della mesh: la bustina è 0,15 × 0,22 × 0,025 col centro nell'origine, e il box è salvato
schiacciato nelle stesse misure (`BOX_SCALE`): lo riporta grande la scena `box.tscn`.
All'import le mesh diventano `assets/meshes/<nome>.tres`, perché le usano le `MultiMesh`.
Lancio: blender -b -P blender/models/goods.py
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import bmesh  # noqa: E402
import bpy  # noqa: E402

import pipeline  # noqa: E402
import shop_kit as kit  # noqa: E402
from pipeline import rbox  # noqa: E402

BUDGET = {"pack": 260, "pack_goods": 300, "box": 300, "box_trim": 300, "key": 600}

PACK = (0.15, 0.025, 0.22)
# Il bordo della striscia che si strappa al banco: `Workbench` taglia la bustina qui.
STRIP = 0.22 * 0.13
CRIMP = 0.013
TEETH = 9
BOX = (0.2, 0.16, 0.28)
BOX_SCALE = tuple(b / p for b, p in zip(BOX, PACK))


def pouch(mat):
    """Una bustina gonfia: piatta sulle saldature, piena in mezzo, i bordi tagliati a dentini."""
    half_w, half_d, half_h = (s / 2 for s in PACK)
    tooth = 0.005
    # quota, spessore e larghezza di ogni riga, dal basso in alto
    rows = [(-half_h + tooth, 0.1, 1.0), (-half_h + CRIMP + tooth, 0.16, 1.0), (-0.074, 0.72, 0.975),
            (-0.03, 1.0, 0.965), (0.03, 1.0, 0.965), (half_h - STRIP, 0.62, 0.98),
            (half_h - CRIMP - tooth, 0.16, 1.0), (half_h - tooth, 0.1, 1.0)]
    columns = [(-1, 0), (-0.86, 0.6), (-0.45, 0.94), (0, 1), (0.45, 0.94), (0.86, 0.6), (1, 0)]
    bm = bmesh.new()
    sides = []
    for side in (-1, 1):
        grid = []
        for r, (z, thick, wide) in enumerate(rows):
            line = []
            for c, (x, puff) in enumerate(columns):
                if side == 1 and puff == 0:
                    line.append(sides[0][r][c])
                    continue
                # sulle saldature lo spessore è uguale per tutta la larghezza
                flat = puff if thick > 0.2 else min(1, puff * 3)
                line.append(bm.verts.new((x * half_w * wide, side * half_d * thick * flat, z)))
            grid.append(line)
        sides.append(grid)
        for lower, upper in zip(grid, grid[1:]):
            for c in range(len(columns) - 1):
                quad = [lower[c], lower[c + 1], upper[c + 1], upper[c]]
                bm.faces.new(quad if side == -1 else quad[::-1])
        for end in (0, -1):
            z = rows[end][0]
            step = 2 * half_w / TEETH
            up = 1 if end == -1 else -1
            for i in range(TEETH):
                x = -half_w + i * step
                y = side * half_d * 0.1
                points = [(x, y, z), (x + step, y, z), (x + step / 2, y * 0.2, z + up * tooth)]
                face = [bm.verts.new(p) for p in points]
                bm.faces.new(face if side * up == -1 else face[::-1])
    mesh = bpy.data.meshes.new("pouch")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("pouch", mesh)
    bpy.context.collection.objects.link(obj)
    mesh.materials.append(pipeline.material(mat))
    pipeline._activate(obj)
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(50))
    return obj


def pack():
    pipeline.join([pouch("foil")], "pack")


def pack_goods():
    """La bustina sui nastri e nei macchinari: 0,22 × 0,03 × 0,3, sdraiata a faccia in su, bianca
    perché il colore del set arriva dall'istanza; l'etichetta resta crema."""
    body = pouch("foil")
    body.scale = (0.22 / PACK[0], 0.03 / PACK[1], 0.3 / PACK[2])
    pipeline._place(body, (0, 0, 0), (-90, 0, 0))
    label = kit.disc(0, 0, 0.058, -0.0158, -0.0135, "paper_cream", 12)
    star = kit.star(0, 0, 0.04, -0.0166, -0.0156, "paint_gold")
    for obj in (label, star):
        pipeline._place(obj, (0, 0, 0), (-90, 0, 0))
    pipeline.join([body, label, star], "pack_goods")


def box():
    """Il box: scatola e coperchio che sporge appena, con la faccia del set su tutta la fronte."""
    w, d, h = BOX
    lid = 0.082
    parts = [rbox((w - 0.008, d - 0.008, h - 0.02), (0, 0, -0.01), 0.01, "foil", segments=2),
             rbox((w, d, lid), (0, 0, (h - lid) / 2), 0.012, "foil", segments=2)]
    obj = pipeline.join(parts, "box")
    # schiacciato nelle misure della bustina: le normali si portano dietro la forma vera
    mesh = obj.data
    normals = [n.vector.copy() for n in mesh.corner_normals]
    for v in mesh.vertices:
        v.co = [v.co[i] / BOX_SCALE[i] for i in range(3)]
    for n in normals:
        for i in range(3):
            n[i] *= BOX_SCALE[i]
        n.normalize()
    mesh.normals_split_custom_set([tuple(n) for n in normals])


def box_trim():
    """Le rifiniture del box, nelle misure vere: la fascia d'oro sotto il coperchio e il bollino
    giallo del «×12» (la scritta è una `Label3D`)."""
    w, d, h = BOX
    parts = [rbox((w + 0.002, d + 0.002, 0.009), (0, 0, h / 2 - 0.085), 0.003, "paint_gold", segments=1)]
    points = []
    for i in range(24):
        a = math.tau * i / 24
        r = 0.036 if i % 2 == 0 else 0.0315
        points.append((0.066 + math.cos(a) * r, -0.088 + math.sin(a) * r))
    parts.append(kit.plate(points, -d / 2 - 0.0045, -d / 2 + 0.001, "plastic_glossy_yellow"))
    pipeline.join(parts, "box_trim")


def key():
    """La chiave, lunga 0,2 e sdraiata: anello verso −X, dentini verso −Y, cartellino rosso."""
    gold = "paint_gold"
    parts = [
        kit.hoop((-0.052, 0, 0), 0.0285, 0.0098, gold, rot=(0, 0, 0), sides=14),
        kit.rod((-0.022, 0, 0), (0.092, 0, 0), 0.0088, gold, 8),
        kit.rod((-0.018, 0, 0), (-0.006, 0, 0), 0.0112, gold, 8),
        rbox((0.017, 0.034, 0.013), (0.079, -0.017, 0), 0.003, gold, segments=1),
        rbox((0.015, 0.024, 0.013), (0.052, -0.012, 0), 0.003, gold, segments=1),
        kit.hoop((-0.083, -0.012, 0), 0.0095, 0.0025, "paint_steel", rot=(60, 0, 20), sides=8),
        rbox((0.034, 0.05, 0.008), (-0.09, -0.043, -0.002), 0.0035, "plastic_red", segments=1, rot=(0, 0, -14)),
        rbox((0.022, 0.026, 0.009), (-0.0915, -0.048, -0.002), 0.002, "paper_cream", segments=1, rot=(0, 0, -14)),
    ]
    pipeline.join(parts, "key")


if __name__ == "__main__":
    pipeline.build_all((pack, pack_goods, box, box_trim, key), BUDGET)
