"""I cinque nascondigli della chiave (SPEC §3.6, §12.6): zerbino, cassettiera, giacca appesa,
tappetino della cassa, vaso con la pianta.

Il fronte è −Y, l'origine a terra (la giacca contro il muro, il tappetino sul piano del bancone).
La chiave la posa il gioco sul `KeySpot` della scena: qui sotto ogni nascondiglio le lascia il posto,
con intorno un colore che la fa risaltare. Misure e segnaposto non cambiano.
Lancio: blender -b -P blender/models/key_spots.py
"""

import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import pipeline  # noqa: E402
import shop_kit as kit  # noqa: E402
from pipeline import rbox  # noqa: E402

BUDGET = {"key_spot_doormat": 600, "key_spot_drawer": 1500, "key_spot_jacket": 1550,
          "key_spot_register": 600, "key_spot_vase": 1500}


def _finish(bm, mat, angle=50):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    mesh = bpy.data.meshes.new("part")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("part", mesh)
    bpy.context.collection.objects.link(obj)
    mesh.materials.append(pipeline.material(mat))
    pipeline._activate(obj)
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(angle))
    return obj


def cloth(rings, mat, sides=14, square=0.75):
    """Stoffa ad anelli: ogni anello è (centro, semilarghezza x, semiprofondità y). `square` sotto 1
    squadra l'ovale, come una giacca vuota."""
    bm = bmesh.new()
    loops = []
    for center, half_x, half_y in rings:
        loop = []
        for i in range(sides):
            a = math.tau * i / sides
            c, s = math.cos(a), math.sin(a)
            loop.append(bm.verts.new((center[0] + math.copysign(abs(c) ** square, c) * half_x,
                                      center[1] + math.copysign(abs(s) ** square, s) * half_y, center[2])))
        loops.append(loop)
    for lower, upper in zip(loops, loops[1:]):
        for i in range(sides):
            j = (i + 1) % sides
            bm.faces.new((lower[i], lower[j], upper[j], upper[i]))
    bm.faces.new(loops[0])
    bm.faces.new(loops[-1])
    return _finish(bm, mat)


def leaf(base, yaw, rise, length, width, mat):
    """Una foglia grossa piegata a metà: parte da `base`, sale di `rise` gradi e ricade in punta."""
    bm = bmesh.new()
    outline = [(0.0, 0.16), (0.3, 0.85), (0.62, 1.0), (0.86, 0.6), (1.0, 0.04)]
    turn = Matrix.Rotation(math.radians(yaw), 4, "Z") @ Matrix.Rotation(-math.radians(rise), 4, "Y")
    layers = []
    for thick in (0.0, -0.006):
        rows = []
        for t, wide in outline:
            x, drop = t * length, -0.45 * length * t * t
            half = wide * width / 2
            rows.append([bm.verts.new(Vector(base) + turn @ Vector((x, y, drop + lift + thick)))
                         for y, lift in ((-half, half * 0.45), (0, 0), (half, half * 0.45))])
        layers.append(rows)
    top, under = layers
    for a, b in zip(top, top[1:]):
        for c in range(2):
            bm.faces.new((a[c], b[c], b[c + 1], a[c + 1]))
    for a, b in zip(under, under[1:]):
        for c in range(2):
            bm.faces.new((a[c], a[c + 1], b[c + 1], b[c]))
    for c in (0, 2):
        for (a, b), (d, e) in zip(zip(top, top[1:]), zip(under, under[1:])):
            bm.faces.new((a[c], b[c], e[c], d[c]))
    return _finish(bm, mat, 40)


def _flat(obj, z):
    """Una sagoma disegnata sul fronte, sdraiata a terra a quota `z`."""
    pipeline._place(obj, (0, 0, z), (-90, 0, 0))
    return obj


def key_spot_doormat():
    """Zerbino 0,9 × 0,5: gomma, campo bordeaux con la cornice crema e una stella; la chiave
    spunta dall'angolo in fondo a destra."""
    parts = [
        rbox((0.9, 0.5, 0.014), (0, 0, 0.007), 0.006, "rubber_dark", segments=2),
        rbox((0.83, 0.43, 0.014), (0, 0, 0.009), 0.005, "fabric_burgundy", segments=1),
        rbox((0.72, 0.32, 0.014), (0, 0, 0.0102), 0.004, "fabric_cream", segments=1),
        rbox((0.68, 0.28, 0.014), (0, 0, 0.0112), 0.004, "fabric_burgundy", segments=1),
        _flat(kit.star(0, 0, 0.105, -0.0015, 0.0, "fabric_cream"), 0.0182),
    ]
    for side in (-1, 1):
        points = [(side * 0.24, 0.055), (side * 0.275, 0), (side * 0.24, -0.055), (side * 0.205, 0)]
        parts.append(_flat(kit.plate(points, -0.0015, 0.0, "fabric_cream"), 0.0182))
    pipeline.join(parts, "key_spot_doormat")


def key_spot_drawer():
    """Cassettiera 0,5 × 0,7 × 0,4 col cassetto in alto aperto: la chiave sta sulle carte."""
    parts = [
        rbox((0.47, 0.37, 0.58), (0, 0.005, 0.36), 0.02, "wood_light", segments=2),
        rbox((0.5, 0.4, 0.04), (0, 0, 0.68), 0.015, "wood_light", segments=2),
        rbox((0.4, 0.012, 0.19), (0, -0.181, 0.555), 0.004, "plastic_dark", segments=1),
    ]
    for x in (-0.19, 0.19):
        for y in (-0.14, 0.15):
            parts.append(pipeline.lathe([(0.022, 0.0), (0.034, 0.05), (0.03, 0.085)], (x, y, 0), "wood_dark", 8))
    for z in (0.17, 0.355):
        parts.append(rbox((0.43, 0.026, 0.165), (0, -0.186, z), 0.008, "wood_dark", segments=1))
        parts.append(rbox((0.35, 0.012, 0.09), (0, -0.196, z), 0.005, "wood_light", segments=1))
        parts.append(pipeline.ball((0.026, 0.022, 0.026), (0, -0.212, z), "paint_gold", 8, 6))
    # il cassetto aperto
    parts += [
        rbox((0.43, 0.028, 0.19), (0, -0.39, 0.555), 0.012, "wood_dark", segments=2),
        rbox((0.35, 0.012, 0.11), (0, -0.401, 0.555), 0.005, "wood_light", segments=1),
        pipeline.ball((0.028, 0.024, 0.028), (0, -0.418, 0.555), "paint_gold", 8, 6),
        rbox((0.4, 0.22, 0.016), (0, -0.28, 0.48), 0.004, "wood_light", segments=1),
        # le carte in disordine, fin sotto la chiave
        rbox((0.3, 0.16, 0.05), (-0.015, -0.285, 0.512), 0.006, "fabric_burgundy", segments=1),
        rbox((0.27, 0.15, 0.03), (0.01, -0.285, 0.5505), 0.004, "paper_cream", segments=1, rot=(0, 0, 5)),
    ]
    for side in (-1, 1):
        parts.append(rbox((0.018, 0.22, 0.13), (side * 0.2, -0.28, 0.54), 0.005, "wood_light", segments=1))
    # sopra: un libro e una tazza, così il mobile è vissuto
    parts.append(rbox((0.2, 0.14, 0.035), (-0.1, 0.03, 0.7175), 0.006, "fabric_petrol", segments=1, rot=(0, 0, 12)))
    parts.append(rbox((0.186, 0.132, 0.025), (-0.097, 0.026, 0.7175), 0.002, "paper_cream", segments=1, rot=(0, 0, 12)))
    parts.append(pipeline.lathe([(0.03, 0.7), (0.037, 0.71), (0.037, 0.775), (0.03, 0.775), (0.028, 0.765)],
                                (0.13, 0.04, 0), "plastic_red", 12))
    pipeline.join(parts, "key_spot_drawer")


def key_spot_jacket():
    """La giacca del commesso all'attaccapanni: la chiave esce dalla tasca a toppa, a destra."""
    navy, trim = "fabric_navy", "fabric_mustard"
    parts = [
        rbox((0.72, 0.03, 0.1), (0, -0.015, 1.72), 0.012, "wood_dark", segments=2),
        rbox((0.66, 0.012, 0.045), (0, -0.031, 1.72), 0.005, "wood_light", segments=1),
    ]
    for x in (-0.25, 0, 0.25):
        parts.append(kit.rod((x, -0.03, 1.71), (x, -0.095, 1.73), 0.011, "paint_gold", 6))
        parts.append(pipeline.ball((0.02, 0.02, 0.02), (x, -0.1, 1.733), "paint_gold", 6, 5))
    y = -0.082
    parts.append(cloth([((0, y, 1.0), 0.215, 0.05), ((0, y, 1.012), 0.235, 0.064), ((0, y, 1.06), 0.235, 0.064),
                        ((0, y, 1.075), 0.25, 0.072), ((0, y, 1.2), 0.235, 0.07), ((0, y, 1.38), 0.225, 0.066),
                        ((0, y, 1.5), 0.21, 0.06), ((0, y, 1.57), 0.15, 0.052), ((0, y, 1.61), 0.085, 0.048)], navy))
    # la fascia elastica in fondo e il collo
    parts.append(cloth([((0, y, 0.995), 0.21, 0.05), ((0, y, 1.004), 0.24, 0.0685), ((0, y, 1.056), 0.24, 0.0685),
                        ((0, y, 1.066), 0.21, 0.05)], trim))
    parts.append(cloth([((0, y, 1.585), 0.1, 0.055), ((0, y, 1.6), 0.112, 0.062), ((0, y, 1.645), 0.104, 0.058),
                        ((0, y, 1.66), 0.085, 0.046), ((0, y, 1.62), 0.07, 0.036)], trim, 10))
    for side in (-1, 1):
        arm = [(0.17, 1.54, 0.05), (0.225, 1.5, 0.066), (0.27, 1.4, 0.064), (0.292, 1.25, 0.06), (0.3, 1.1, 0.056)]
        parts.append(cloth([((side * x, y, z), r, r * 0.86) for x, z, r in reversed(arm)], navy, 10, 0.9))
        parts.append(cloth([((side * 0.301, y, z), r, r * 0.86) for z, r in ((1.035, 0.044), (1.042, 0.055),
                                                                             (1.09, 0.06), (1.1, 0.05))], trim, 10, 0.9))
    # l'asola che la tiene al gancio
    parts.append(kit.hoop((0, -0.085, 1.69), 0.036, 0.007, trim, rot=(90, 0, 0), sides=8))
    # abbottonatura
    parts.append(rbox((0.05, 0.012, 0.5), (0, -0.148, 1.32), 0.005, trim, segments=1, rot=(-1.2, 0, 0)))
    for z in (1.14, 1.27, 1.4, 1.52):
        depth = 0.156 - max(0, z - 1.1) * 0.022
        parts.append(kit.disc(0, z, 0.0155, -depth - 0.004, -depth + 0.004, "plastic_glossy_cream", 8))
    # la tasca della chiave, gonfia, col risvolto; e un distintivo dall'altra parte
    parts.append(rbox((0.15, 0.05, 0.125), (0.115, -0.162, 1.123), 0.016, "fabric_sky", segments=1))
    parts.append(rbox((0.158, 0.056, 0.022), (0.115, -0.162, 1.182), 0.008, trim, segments=1))
    parts.append(kit.star(-0.115, 1.42, 0.036, -0.158, -0.138, "paint_gold"))
    pipeline.join(parts, "key_spot_jacket")


def key_spot_register():
    """Il tappetino del resto, 0,42 × 0,16: gomma col bordo rialzato e i bottoncini."""
    parts = [
        rbox((0.42, 0.16, 0.008), (0, 0, 0.004), 0.003, "rubber_dark", segments=1),
        rbox((0.37, 0.115, 0.004), (0, 0, 0.0082), 0.001, "fabric_burgundy", segments=1),
    ]
    for side in (-1, 1):
        parts.append(rbox((0.42, 0.014, 0.014), (0, side * 0.073, 0.007), 0.004, "rubber_dark", segments=1))
        parts.append(rbox((0.014, 0.16, 0.014), (side * 0.203, 0, 0.007), 0.004, "rubber_dark", segments=1))
        parts.append(_flat(kit.star(side * 0.15, 0, 0.026, -0.0012, 0.0, "paint_gold"), 0.0102))
    pipeline.join(parts, "key_spot_register")


def key_spot_vase():
    """Il vaso con la pianta a foglie grosse: davanti resta scoperta la terra, dove sta la chiave."""
    parts = [
        pipeline.lathe([(0.15, 0.0), (0.172, 0.012), (0.176, 0.035), (0.16, 0.035)], (0, 0, 0), "plastic_terracotta", 20),
        pipeline.lathe([(0.128, 0.015), (0.142, 0.05), (0.178, 0.325), (0.179, 0.33)], (0, 0, 0), "plastic_terracotta", 20),
        pipeline.lathe([(0.17, 0.318), (0.196, 0.326), (0.2, 0.345), (0.2, 0.405), (0.193, 0.418), (0.18, 0.418),
                        (0.174, 0.4)], (0, 0, 0), "plastic_terracotta", 20),
        pipeline.lathe([(0.1845, 0.2), (0.1845, 0.23)], (0, 0, 0), "paint_cream", 20),
        pipeline.lathe([(0.176, 0.4), (0.12, 0.412)], (0, 0, 0), "rubber_dark", 14),
        kit.rod((0, 0.05, 0.39), (0.012, 0.055, 0.62), 0.021, "wood_light", 8),
        kit.rod((0.012, 0.055, 0.6), (-0.004, 0.05, 0.86), 0.017, "wood_light", 8),
    ]
    dice = random.Random(7)
    crown = [(0.66, 5, 12, 0.3), (0.76, 5, 34, 0.32), (0.86, 4, 62, 0.33)]
    for tier, (z, count, rise, length) in enumerate(crown):
        for i in range(count):
            yaw = 90 + 360 * (i + 0.5 * (tier % 2)) / count + dice.uniform(-9, 9)
            parts.append(leaf((0, 0.05, z), yaw, rise + dice.uniform(-5, 5), length * dice.uniform(0.92, 1.05),
                              0.17, "plastic_leaf" if (i + tier) % 3 else "palm_green"))
    pipeline.join(parts, "key_spot_vase")


if __name__ == "__main__":
    pipeline.build_all((key_spot_doormat, key_spot_drawer, key_spot_jacket, key_spot_register, key_spot_vase), BUDGET)
