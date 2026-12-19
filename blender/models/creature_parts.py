"""Le parti comuni delle creature delle carte (SPEC §7.2, guida di stile §7): 8 corpi, 8 paia
di occhi, 8 bocche, 8 corna/orecchie, più braccio, piede, sopracciglio, pancia e pedana.
Ogni parte è un oggetto a sé con l'origine nel punto d'aggancio; il gioco le monta in base
al seed della carta (`CreatureRecipe`, `CreatureStudio`).

- Corpi `body_0`…`body_7`: origine a terra, fronte verso −Y. Hanno come figli i punti
  d'aggancio, oggetti vuoti chiamati `body_<n>_<Punto>`: `Top` (cima della testa), `Eyes`,
  `Mouth`, `Belly` (sulla superficie davanti), `ArmL`/`ArmR` (spalle), `HornL`/`HornR`,
  `FootL`/`FootR`. Il lato sinistro `L` è a +X, come per i personaggi.
- Occhi `eyes_<n>` e bocche `mouth_<n>`: origine sulla superficie del corpo, sporgono verso −Y.
- Corna e orecchie `horn_<n>`: quello sinistro, origine alla base, verso l'alto; il destro è
  lo stesso specchiato.
- `arm` (origine alla spalla, pende verso il basso), `foot`, `brow`, `belly`, `stage`.

I colori vengono dal set: le parti usano i materiali `creature_*` della libreria, uno shader
che prende i colori come parametri d'istanza; occhi, bocche e denti hanno i loro.
Budget: ≤ 3.000 triangoli per creatura montata (lo script stampa il caso peggiore).
Lancio: blender -b -P blender/models/creature_parts.py
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pipeline  # noqa: E402

pipeline.empty_scene()
ball = pipeline.ball
capsule = pipeline.capsule
lathe = pipeline.lathe
rbox = pipeline.rbox

SQUASH = 0.85  # i corpi sono un po' schiacciati davanti-dietro
LOW = {"segments": 12, "rings": 6}  # sfere piccole: bastano pochi spicchi
TINY = {"segments": 8, "rings": 4}  # pupille, riflessi, perline


def part(objs, name):
    obj = pipeline.join(objs, name) if len(objs) > 1 else objs[0]
    obj.name = name
    obj.data.name = name
    return obj


def marker(body, point, location):
    empty = bpy.data.objects.new("%s_%s" % (body.name, point), None)
    empty.empty_display_size = 0.1
    bpy.context.collection.objects.link(empty)
    empty.parent = body
    empty.location = location
    return empty


def hit(obj, origin, direction):
    found, location, _normal, _index = obj.ray_cast(Vector(origin), Vector(direction))
    if not found:
        raise RuntimeError("%s: nessuna superficie da %s verso %s" % (obj.name, origin, direction))
    return location


def keep_half(obj, keep):
    """Toglie le facce il cui centro non soddisfa `keep` (bocche a mezzaluna)."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if not keep(f.calc_center_median())], context="FACES")
    bm.to_mesh(obj.data)
    bm.free()


# --- Corpi -----------------------------------------------------------------------------------

def envelope(t, power):
    return math.sin(math.pi * t) ** power


BODIES = [
    # (altezza, raggio in funzione di t da 0 in basso a 1 in cima)
    (1.9, lambda t: 0.98 * envelope(t, 0.55) * (1.15 - 0.45 * t)),  # pera
    (2.0, lambda t: 0.82 * envelope(t, 0.5) * (0.8 + 0.35 * t)),  # uovo al contrario
    (1.75, lambda t: 1.0 * envelope(t, 0.5)),  # palla
    (2.3, lambda t: 0.68 * envelope(t, 0.32)),  # fagiolo alto
    (1.7, lambda t: 1.05 * min(1.0, 3 * math.sin(math.pi * t)) ** 0.5 * max(0.0, 1 - t ** 3) ** 0.5),  # caramella
    (2.15, lambda t: 0.86 * envelope(t, 0.45) * (1 - 0.28 * math.exp(-((t - 0.52) / 0.11) ** 2))),  # arachide
    None,  # cubo smussato
    (1.35, lambda t: 1.18 * envelope(t, 0.38) * (1.1 - 0.3 * t)),  # budino largo
]
RINGS = 11


def body(index):
    shape = BODIES[index]
    if shape is None:
        obj = rbox((1.7, 1.7 * SQUASH, 1.75), (0, 0, 0.875), 0.42, "creature_body", segments=4)
        height = 1.75
    else:
        height, radius = shape
        profile = []
        for i in range(1, RINGS):
            t = i / RINGS
            profile.append((radius(t), t * height))
        lathe_obj = lathe([(profile[0][0] * 0.6, 0.0)] + profile, (0, 0, 0), "creature_body", segments=16, squash_y=SQUASH)
        obj = lathe_obj
        top = hit(obj, (0, 0, 10), (0, 0, -1)).z
        height = top
    obj = part([obj], "body_%d" % index)

    def front(z):
        return hit(obj, (0, -10, z), (0, 1, 0))

    def side(z):
        return hit(obj, (10, 0, z), (-1, 0, 0)).x

    marker(obj, "Top", hit(obj, (0, 0, 10), (0, 0, -1)))
    marker(obj, "Eyes", front(height * 0.66))
    marker(obj, "Mouth", front(height * 0.45))
    marker(obj, "Belly", front(height * 0.27))
    shoulder = height * 0.47
    x = side(shoulder)
    marker(obj, "ArmL", (x - 0.06, 0, shoulder))
    marker(obj, "ArmR", (-x + 0.06, 0, shoulder))
    horn_x = side(height * 0.86) * 0.55
    horn = hit(obj, (horn_x, 0, 10), (0, 0, -1))
    marker(obj, "HornL", (horn.x, 0, horn.z - 0.04))
    marker(obj, "HornR", (-horn.x, 0, horn.z - 0.04))
    foot_x = side(height * 0.1) * 0.55
    marker(obj, "FootL", (foot_x, -0.1, 0))
    marker(obj, "FootR", (-foot_x, -0.1, 0))
    return obj


# --- Occhi -----------------------------------------------------------------------------------

def eye(x, z, radius, pupil=0.5, squash_z=1.0, lid=False):
    """Un occhio: bianco, pupilla e riflesso; con `lid` una palpebra del colore del corpo."""
    r = Vector((radius, radius, radius * squash_z))
    parts = [ball(r, (x, 0, z), "plastic_white", **LOW)]
    p = radius * pupil
    parts.append(ball((p, p * 0.5, p * squash_z), (x, -radius * 0.82, z), "plastic_dark", **TINY))
    h = max(radius * 0.13, 0.025)
    parts.append(ball((h, h, h), (x + p * 0.35, -radius * 0.98 - p * 0.15, z + p * 0.35 * squash_z), "plastic_white", segments=6, rings=3))
    if lid:
        lid_obj = ball((radius * 1.1, radius * 1.1, radius * 1.1), (x, 0, z), "creature_body", **LOW)
        keep_half(lid_obj, lambda c: c.z > z + radius * 0.15)
        parts.append(lid_obj)
    return parts


EYES = [
    lambda: eye(-0.25, 0, 0.24) + eye(0.25, 0, 0.24),
    lambda: eye(0, 0, 0.38, pupil=0.45),
    lambda: eye(-0.38, -0.03, 0.17) + eye(0, 0.05, 0.19) + eye(0.38, -0.03, 0.17),
    lambda: eye(-0.22, 0, 0.2, squash_z=1.5) + eye(0.22, 0, 0.2, squash_z=1.5),
    lambda: eye(-0.22, 0.03, 0.29) + eye(0.3, -0.02, 0.17),
    lambda: eye(-0.26, 0, 0.24, lid=True) + eye(0.26, 0, 0.24, lid=True),
    lambda: eye(-0.4, 0, 0.15, pupil=0.72) + eye(0.4, 0, 0.15, pupil=0.72),
    lambda: eye(-0.24, 0, 0.22, squash_z=0.45, pupil=0.55) + eye(0.24, 0, 0.22, squash_z=0.45, pupil=0.55),
]


# --- Bocche ----------------------------------------------------------------------------------

def smile(width=0.22, thickness=0.045, tilt=0.0):
    bpy.ops.mesh.primitive_torus_add(major_radius=width, minor_radius=thickness, major_segments=20, minor_segments=6)
    obj = bpy.context.active_object
    keep_half(obj, lambda c: c.y < -width * 0.35)
    obj.data.materials.append(pipeline.material("plastic_dark"))
    obj.data.shade_smooth()
    # il toro sta nel piano XY: lo si alza nel piano XZ, con la parte rimasta in basso
    pipeline._place(obj, (0, -0.04, 0.12), (90, tilt, 0))
    return obj


def mouth_line(width=0.5):
    return rbox((width, 0.08, 0.07), (0, -0.02, 0), 0.03, "plastic_dark", segments=2)


def cone(radius, height, base, mat, rot=(0, 0, 0), segments=8):
    return lathe([(radius, 0.0), (radius * 0.55, height * 0.5), (radius * 0.12, height * 0.92)], base, mat, segments=segments, rot=rot)


def grin():
    inside = ball((0.32, 0.12, 0.2), (0, 0, 0), "plastic_mouth", segments=16, rings=8)
    keep_half(inside, lambda c: c.z < 0.02)
    teeth = rbox((0.48, 0.06, 0.07), (0, -0.09, -0.03), 0.025, "plastic_white", segments=2)
    return [inside, teeth]


def tongue():
    inside = ball((0.16, 0.08, 0.15), (0, 0, 0), "plastic_mouth", **LOW)
    tip = capsule(0.07, 0.12, (0, -0.08, -0.14), "plastic_pink", squash_y=0.5, segments=10, rings=4)
    return [inside, tip]


def zigzag():
    out = []
    for i in range(4):
        x = -0.21 + i * 0.14
        out.append(rbox((0.17, 0.07, 0.055), (x, -0.02, 0), 0.025, "plastic_dark", segments=1, rot=(0, 35 if i % 2 else -35, 0)))
    return out


MOUTHS = [
    lambda: [smile()],
    lambda: [ball((0.15, 0.08, 0.18), (0, 0, 0), "plastic_mouth", **LOW)],
    grin,
    lambda: [mouth_line(), cone(0.06, 0.16, (-0.13, -0.04, -0.02), "plastic_white", rot=(180, 0, 0)),
             cone(0.06, 0.16, (0.13, -0.04, -0.02), "plastic_white", rot=(180, 0, 0))],
    lambda: [mouth_line(0.42), rbox((0.09, 0.05, 0.12), (-0.05, -0.04, -0.07), 0.02, "plastic_white", segments=1),
             rbox((0.09, 0.05, 0.12), (0.05, -0.04, -0.07), 0.02, "plastic_white", segments=1)],
    tongue,
    zigzag,
    lambda: [smile(0.18, tilt=18), ball((0.035, 0.035, 0.035), (0.21, -0.03, 0.06), "plastic_dark", segments=8, rings=4)],
]


# --- Corna e orecchie (quella sinistra) ------------------------------------------------------

def ram():
    out = []
    for i in range(7):
        a = i * 0.75
        r = 0.15 - i * 0.012
        out.append(ball((r, r, r), (0.12 + 0.18 * math.sin(a) * (1 - i * 0.06), 0, 0.1 + 0.16 * (1 - math.cos(a)) * (1 - i * 0.06)), "creature_accent", **TINY))
    return out


HORNS = [
    lambda: [cone(0.15, 0.62, (0, 0, 0), "creature_accent", rot=(0, 18, 0), segments=10)],
    lambda: [ball((0.22, 0.09, 0.2), (0, 0, 0.14), "creature_body", **LOW),
             ball((0.13, 0.05, 0.12), (0, -0.06, 0.14), "creature_shade", **LOW)],
    lambda: [capsule(0.03, 0.45, (0.05, 0, 0.25), "plastic_dark", rot=(0, 10, 0), segments=6, rings=2),
             ball((0.12, 0.12, 0.12), (0.1, 0, 0.53), "creature_accent", **LOW)],
    lambda: [capsule(0.12, 0.5, (0.04, 0, 0.36), "creature_body", rot=(0, 12, 0), squash_y=0.45, segments=12, rings=4),
             capsule(0.07, 0.42, (0.04, -0.035, 0.38), "creature_shade", rot=(0, 12, 0), squash_y=0.3, segments=10, rings=4)],
    ram,
    lambda: [lathe([(0.2, 0.0), (0.12, 0.2), (0.02, 0.4)], (0, 0, 0), "creature_body", segments=10, squash_y=0.45),
             lathe([(0.12, 0.0), (0.07, 0.15), (0.01, 0.3)], (0, -0.04, 0.02), "creature_shade", segments=8, squash_y=0.3)],
    lambda: [ball((0.14, 0.14, 0.12), (0, 0, 0.06), "creature_accent", **LOW)],
    lambda: [capsule(0.03, 0.12, (0, 0, 0.07), "plastic_dark", segments=6, rings=2),
             ball((0.09, 0.035, 0.28), (0.07, 0, 0.36), "creature_accent", rot=(0, 22, 0), **LOW)],
]


# --- Parti comuni ----------------------------------------------------------------------------

def common():
    part([capsule(0.13, 0.5, (0, 0, -0.32), "creature_body", segments=12, rings=4),
          ball((0.16, 0.16, 0.16), (0, 0, -0.68), "creature_body", **LOW)], "arm")
    part([ball((0.22, 0.29, 0.13), (0, -0.05, 0.1), "creature_accent", **LOW)], "foot")
    part([capsule(0.045, 0.2, (0, 0, 0), "creature_shade", rot=(0, 90, 0), segments=8, rings=2)], "brow")
    part([ball((0.46, 0.12, 0.42), (0, 0, 0), "creature_belly", segments=16, rings=8)], "belly")
    base = lathe([(1.6, -0.36), (1.72, -0.32), (1.75, -0.1), (1.68, -0.02)], (0, 0, 0), "creature_stage", segments=28)
    top = lathe([(1.66, -0.03), (1.6, 0.0)], (0, 0, 0), "creature_stage_top", segments=28)
    part([base, top], "stage")


def triangles(obj):
    return sum(len(p.vertices) - 2 for p in obj.data.polygons)


bodies = [body(i) for i in range(len(BODIES))]
eyes = [part(build(), "eyes_%d" % i) for i, build in enumerate(EYES)]
mouths = [part(build(), "mouth_%d" % i) for i, build in enumerate(MOUTHS)]
horns = [part(build(), "horn_%d" % i) for i, build in enumerate(HORNS)]
common()

worst = (max(triangles(o) for o in bodies) + max(triangles(o) for o in eyes)
         + max(triangles(o) for o in mouths) + 2 * max(triangles(o) for o in horns)
         + 2 * triangles(bpy.data.objects["arm"]) + 2 * triangles(bpy.data.objects["foot"])
         + 2 * triangles(bpy.data.objects["brow"]) + triangles(bpy.data.objects["belly"]))
for group in (bodies, eyes, mouths, horns):
    print(" ".join("%s=%d" % (o.name, triangles(o)) for o in group))
print("Creatura più pesante:", worst, "triangoli (budget 3.000), pedana",
      triangles(bpy.data.objects["stage"]))
if worst > 3000:
    raise RuntimeError("La creatura supera il budget di 3.000 triangoli")

pipeline.export(
    pipeline.path("assets", "models", "creature_parts.glb"),
    pipeline.path("blender", "models", "creature_parts.blend"),
)
