"""La telecamera dei negozi e gli attrezzi del ladro (SPEC §3.8, §4.4, §12.6): staffa e testa della
telecamera, tubo e bocchettoni dell'Aspiratore, Granata risucchiatutto.

Telecamera e Aspiratore puntano verso +Y, che in Godot è −Z: è da lì che guardano le loro scene.
Dove guarda la telecamera si legge da lontano: visiera scura e anello giallo davanti, dietro solo
bianco, e una freccia rossa su ogni fianco e sotto.
Lancio: blender -b -P blender/models/thief_tools.py
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

import pipeline  # noqa: E402
import shop_kit as kit  # noqa: E402
from pipeline import rbox  # noqa: E402

BUDGET = {"security_camera_mount": 250, "security_camera_head": 800, "vacuum_tube": 1000,
          "vacuum_nozzle": 400, "vacuum_wide_nozzle": 400, "grenade": 600}


def forward(profile, mat, segments=14, center=(0, 0, 0)):
    """Solido di rotazione attorno a +Y: `profile` sono punti (raggio, distanza in avanti)."""
    return pipeline.lathe(profile, center, mat, segments, rot=(-90, 0, 0))


def hose(points, radii, mat, sides=8):
    """Tubo a soffietto lungo `points`, col raggio che va e viene fra i due di `radii`."""
    bm = bmesh.new()
    path = [Vector(p) for p in points]
    loops = []
    for i, p in enumerate(path):
        along = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
        side = Vector((1, 0, 0))
        up = along.cross(side).normalized()
        r = radii[i % 2]
        loops.append([bm.verts.new(p + (side * math.cos(math.tau * k / sides) + up * math.sin(math.tau * k / sides)) * r)
                      for k in range(sides)])
    for a, b in zip(loops, loops[1:]):
        for k in range(sides):
            bm.faces.new((a[k], a[(k + 1) % sides], b[(k + 1) % sides], b[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    mesh = bpy.data.meshes.new("hose")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("hose", mesh)
    bpy.context.collection.objects.link(obj)
    mesh.materials.append(pipeline.material(mat))
    mesh.shade_smooth()
    return obj


def security_camera_mount():
    """Piastra al soffitto (3 m), palo e snodo: fermi, sotto gira la testa."""
    parts = [
        pipeline.lathe([(0.06, 2.945), (0.095, 2.965), (0.1, 3.03)], (0, 0, 0), "plastic_dark", 14),
        kit.rod((0, 0, 2.76), (0, 0, 2.96), 0.024, "paint_steel", 8),
        pipeline.lathe([(0.02, 2.79), (0.045, 2.785), (0.05, 2.755), (0.045, 2.725), (0.02, 2.715)], (0, 0, 0),
                       "plastic_dark", 12),
    ]
    pipeline.join(parts, "security_camera_mount")


def arrow(size):
    """Una freccia piena, punta a +x, disegnata sul piano (x, z)."""
    s = size
    return [(-0.9 * s, -0.7 * s), (-0.1 * s, -0.7 * s), (0.9 * s, 0), (-0.1 * s, 0.7 * s), (-0.9 * s, 0.7 * s), (-0.1 * s, 0)]


def security_camera_head():
    """La testa, col centro nell'origine: `Case` il guscio, `Light` le lucine rosse che lampeggiano."""
    white, dark = "plastic_white", "plastic_dark"
    parts = [
        rbox((0.21, 0.4, 0.185), (0, -0.015, 0), 0.035, white, segments=2),
        rbox((0.215, 0.05, 0.19), (0, 0.17, 0), 0.02, dark, segments=1),
        # la visiera: sporge davanti come quella di un cappellino
        rbox((0.27, 0.44, 0.026), (0, 0.105, 0.108), 0.01, dark, segments=1),
        forward([(0.082, 0.185), (0.086, 0.2), (0.086, 0.235), (0.066, 0.245)], "plastic_glossy_yellow", 14, (0, 0, -0.008)),
        forward([(0.064, 0.2), (0.064, 0.262), (0.05, 0.272), (0.045, 0.255)], dark, 14, (0, 0, -0.008)),
        forward([(0.046, 0.25), (0.036, 0.264), (0.018, 0.271)], "plastic_blue", 10, (0, 0, -0.008)),
    ]
    glint = pipeline.ball((0.011, 0.005, 0.011), (-0.018, 0.268, 0.012), white, 6, 4)
    parts.append(glint)
    for side in (-1, 1):
        parts.append(rbox((0.02, 0.36, 0.05), (side * 0.127, 0.14, 0.089), 0.008, dark, segments=1))
        mark = kit.plate(arrow(0.055), -0.003, 0.003, "plastic_red")
        pipeline._place(mark, (side * 0.105, -0.045, -0.018), (0, 0, 90))
        parts.append(mark)
    under = kit.plate(arrow(0.06), -0.003, 0.003, "plastic_red")
    pipeline._place(under, (0, 0, 0), (90, 0, 90))
    pipeline._place(under, (0, -0.03, -0.0925))
    parts.append(under)
    pipeline.join(parts, "Case")
    # due lucine: una davanti sotto la visiera, una sotto la pancia, così se ne vede sempre una
    bulbs = [pipeline.ball((0.021, 0.021, 0.021), (0.082, 0.195, -0.066), "emissive_red", 8, 5),
             pipeline.ball((0.02, 0.02, 0.016), (0, -0.15, -0.094), "emissive_red", 8, 5)]
    pipeline.join(bulbs, "Light")


def vacuum_tube():
    """Il tubo in mano: canna, motore rosso, impugnatura, manometro e soffietto che va alla spalla."""
    red, dark = "plastic_red", "plastic_dark"
    parts = [
        kit.rod((0, -0.02, 0), (0, 0.22, 0), 0.023, "paint_steel", 10),
        forward([(0.03, 0.02), (0.036, 0.03), (0.036, 0.06), (0.028, 0.068)], "plastic_glossy_yellow", 10),
        forward([(0.03, -0.215), (0.05, -0.2), (0.057, -0.16), (0.057, -0.05), (0.048, -0.005), (0.032, 0.022)], red, 12),
        forward([(0.0585, -0.115), (0.0605, -0.108), (0.0605, -0.092), (0.0585, -0.085)], "plastic_glossy_yellow", 12),
        # impugnatura e grilletto, sotto
        rbox((0.036, 0.05, 0.125), (0, -0.13, -0.105), 0.012, dark, segments=1, rot=(-14, 0, 0)),
        rbox((0.018, 0.016, 0.04), (0, -0.083, -0.075), 0.006, "plastic_glossy_yellow", segments=1, rot=(14, 0, 0)),
    ]
    # il manometro guarda chi lo tiene in mano
    dial = pipeline.lathe([(0.027, 0.0), (0.031, 0.006), (0.031, 0.017), (0.025, 0.02)], (0, 0, 0), dark, 12)
    face = pipeline.lathe([(0.0245, 0.018), (0.0245, 0.0212)], (0, 0, 0), "paper_cream", 12)
    needle = rbox((0.005, 0.026, 0.003), (0.004, 0.006, 0.0222), 0, red, rot=(0, 0, -28))
    gauge = pipeline.join([dial, face, needle], "gauge")
    pipeline._place(gauge, (0, -0.045, 0.05), (32, 0, 0))
    parts.append(gauge)
    for side in (-1, 1):
        for i in range(2):
            parts.append(rbox((0.006, 0.012, 0.045), (side * 0.0565, -0.18 + i * 0.03, 0), 0.002, dark, segments=1))
    path = []
    for i in range(15):
        t = i / 14
        path.append((0, -0.2 - 0.3 * math.sin(t * 1.45), -0.36 * (1 - math.cos(t * 1.45))))
    parts.append(hose(path, (0.03, 0.037), "rubber_dark"))
    pipeline.join(parts, "vacuum_tube")


def _nozzle(name, mouth, back, front):
    """Bocchettone a tromba, cavo davanti: da `back` a `front`, largo `mouth` alla bocca."""
    span = front - back
    parts = [
        forward([(0.028, back), (0.031, back + 0.02), (0.027 + mouth * 0.12, back + span * 0.35),
                 (mouth * 0.72, back + span * 0.72), (mouth * 0.95, front - 0.006),
                 (mouth * 0.82, front - 0.006), (mouth * 0.5, back + span * 0.55)], "plastic_red", 14),
        forward([(mouth * 0.8, front - 0.02), (mouth, front - 0.012), (mouth, front - 0.002),
                 (mouth * 0.93, front), (mouth * 0.76, front - 0.036)], "plastic_glossy_yellow", 14),
    ]
    parts.append(forward([(mouth * 0.77, front - 0.037), (mouth * 0.77, front - 0.0345)], "plastic_dark", 14))
    pipeline.join(parts, name)


def vacuum_nozzle():
    _nozzle("vacuum_nozzle", 0.06, -0.06, 0.063)


def vacuum_wide_nozzle():
    _nozzle("vacuum_wide_nozzle", 0.105, -0.075, 0.078)


def grenade():
    """La Granata risucchiatutto: palla viola con la fascia gialla, sicura a leva e anello."""
    parts = [
        pipeline.ball((0.089, 0.089, 0.089), (0, 0, 0), "plastic_purple", 14, 8),
        pipeline.lathe([(0.086, -0.019), (0.0945, -0.014), (0.0945, 0.014), (0.086, 0.019)], (0, 0, 0),
                       "plastic_glossy_yellow", 14),
        pipeline.lathe([(0.046, 0.074), (0.046, 0.088), (0.032, 0.092), (0.032, 0.116), (0.024, 0.122)], (0, 0, 0),
                       "plastic_dark", 10),
        kit.side_plate([(0.03, 0.118), (0.03, 0.128), (-0.05, 0.128), (-0.112, 0.082), (-0.116, 0.02), (-0.107, 0.02),
                        (-0.103, 0.076), (-0.046, 0.118)], -0.014, 0.014, "paint_steel"),
        kit.hoop((0.058, 0, 0.103), 0.024, 0.0042, "paint_gold", rot=(90, 0, 0), sides=12),
    ]
    # la spirale del vortice sul davanti: dice cosa fa
    for turn in range(3):
        a = math.tau * turn / 3
        points = []
        for i in range(7):
            t = i / 6
            points.append((math.cos(a + t * 2.6) * (0.01 + 0.036 * t), math.sin(a + t * 2.6) * (0.01 + 0.036 * t)))
        parts.append(_swirl(points))
    pipeline.join(parts, "grenade")


def _swirl(points):
    """Una virgola sulla palla, a cavallo della fascia: (x, z) proiettati sulla superficie."""
    bm = bmesh.new()
    rows = []
    for i, (x, z) in enumerate(points):
        wide = 0.0075 * (1 - i / (len(points) - 1)) ** 0.7 + 0.0006
        n = Vector((x, z)).normalized()
        row = []
        for k in (-1, 1):
            px, pz = x + n.x * wide * k, z + n.y * wide * k
            row.append(bm.verts.new((px, math.sqrt(max(0.0, 0.0965 ** 2 - px * px - pz * pz)), pz)))
        rows.append(row)
    for a, b in zip(rows, rows[1:]):
        bm.faces.new((a[0], a[1], b[1], b[0]))
    bm.normal_update()
    if sum(f.normal.y for f in bm.faces) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    mesh = bpy.data.meshes.new("swirl")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("swirl", mesh)
    bpy.context.collection.objects.link(obj)
    mesh.materials.append(pipeline.material("plastic_white"))
    return obj


if __name__ == "__main__":
    pipeline.build_all((security_camera_mount, security_camera_head, vacuum_tube, vacuum_nozzle, vacuum_wide_nozzle,
                        grenade), BUDGET)
