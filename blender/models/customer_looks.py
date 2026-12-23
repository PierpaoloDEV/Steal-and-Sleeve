"""Gli accessori che il codice accende sulla testa di un cliente (`Looks` in `customer_model.tscn`):
`Cap` e `Beanie` per chiunque, `TopHat` del Riccone, `Shades` dell'Influencer.
Origine sull'osso `head`; lancio: blender -b -P blender/models/customer_looks.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import bmesh  # noqa: E402
from mathutils import Matrix  # noqa: E402

import people as P  # noqa: E402
import pipeline  # noqa: E402

pipeline.empty_scene()


def cap():
    """Il berretto da baseball."""
    dome = P.Skin([(1.525, 0.246, 0.228, 0.004, 2), (1.57, 0.243, 0.226, 0.004, 2), (1.62, 0.212, 0.198, 0.004, 2), (1.655, 0.158, 0.148, 0.004, 2), (1.678, 0.080, 0.076, 0.004, 2), (1.684, 0.01, 0.01, 0.004, 2)])
    objs = [P.solid(dome, [1.525, 1.55, 1.575, 1.60, 1.625, 1.65, 1.668, 1.679, 1.684], "plastic_red", 16),
            P.visor("plastic_red", 1.528, 0.236, 0.218, 0.155, spread=62, drop=0.030), P.ball((0.020, 0.020, 0.012), (0, 0.004, 1.686), "plastic_cream", 8, 5),
            P.wrap(dome, [(1.520, 0, 360, -0.002), (1.542, 0, 360, -0.001)], "plastic_cream", 16, 0.007)]
    badge = P.ball((0.046, 0.012, 0.040), (0, 0, 0), "plastic_cream", 10, 5)
    objs.append(P.place(badge, dome, 1.592, 0, 0.002))
    return P.tilt(objs, -5, (0, 0, 1.53))


def beanie():
    """Il berretto di lana col pompon e il risvolto."""
    wool = P.Skin([(1.50, 0.246, 0.230, 0.006, 2), (1.58, 0.244, 0.228, 0.008, 2), (1.64, 0.212, 0.200, 0.014, 2), (1.69, 0.140, 0.134, 0.020, 2), (1.715, 0.050, 0.050, 0.024, 2), (1.718, 0.01, 0.01, 0.024, 2)])
    objs = [P.solid(wool, [1.51, 1.55, 1.59, 1.625, 1.655, 1.682, 1.703, 1.718], "plastic_cyan", 20),
            P.wrap(wool, [(1.495, 0, 360, 0.0), (1.515, 0, 360, 0.010), (1.545, 0, 360, 0.010), (1.565, 0, 360, 0.0)], "plastic_orange", 22, 0.016)]
    objs.append(P.ball((0.062, 0.062, 0.058), (0, 0.026, 1.752), "plastic_orange", 10, 7))
    return P.tilt(objs, -5, (0, 0, 1.53))


def top_hat():
    """Il cilindro: alto, un po' svasato in cima, falda arricciata ai lati."""
    tall = P.Skin([(1.545, 0.222, 0.208, 0, 2), (1.62, 0.206, 0.196, 0, 2), (1.76, 0.208, 0.198, 0, 2), (1.90, 0.238, 0.226, 0, 2), (1.915, 0.228, 0.216, 0, 2), (1.918, 0.02, 0.02, 0, 2)])
    objs = [P.solid(tall, [1.545, 1.58, 1.65, 1.74, 1.83, 1.90, 1.912, 1.918], "plastic_dark", 24, angle=50),
            P.wrap(tall, [(1.565, 0, 360, 0.0), (1.630, 0, 360, 0.002)], "metal_gold", 24, 0.010)]
    objs.append(P.brim("plastic_dark", 1.545, (0.205, 0.192), 0.135))
    return P.tilt(objs, -5, (0, 0, 1.55))


def shades():
    """Occhialoni a gatto, più larghi della faccia."""
    objs = []
    for s in (-1, 1):
        for grow, y, thick, mat in ((1.0, -0.232, 0.024, "plastic_white"), (0.74, -0.244, 0.014, "plastic_magenta")):
            shape = [(-0.066, 0.020), (-0.058, -0.034), (-0.012, -0.056), (0.046, -0.046), (0.074, 0.004), (0.112, 0.066), (0.052, 0.054), (-0.030, 0.048)]
            bm = bmesh.new()
            rows = [[bm.verts.new((s * (0.093 + 0.008 * (grow < 1) + x * grow), y + dy, 1.452 + z * grow)) for x, z in shape] for dy in (0, thick)]
            P._bridge(bm, rows, True)
            for row in rows:
                bm.faces.new(row)
            obj = P._object("lens", bm, mat, 40)
            mod = obj.modifiers.new("bevel", "BEVEL")
            mod.width, mod.segments, mod.limit_method = 0.006, 2, "ANGLE"
            pipeline.bpy.ops.object.modifier_apply(modifier=mod.name)
            obj.data.transform(Matrix.Translation((s * 0.02, -0.225, 0)) @ Matrix.Rotation(s * 0.16, 4, "Z") @ Matrix.Translation((-s * 0.02, 0.225, 0)))
            objs.append(obj)
        objs.append(P.strip([(s * 0.185, -0.195, 1.490), (s * 0.226, -0.10, 1.480), (s * 0.236, 0.02, 1.462)], 0.026, 0.010, "plastic_white", (0, 0, 1)))
    objs.append(P.rbox((0.060, 0.018, 0.020), (0, -0.226, 1.470), 0.006, "plastic_white"))
    return objs


P.wearables("customer_looks", [("Cap", cap()), ("Beanie", beanie()), ("TopHat", top_hat()), ("Shades", shades())], "head")
