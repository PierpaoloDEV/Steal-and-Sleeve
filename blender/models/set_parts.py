"""Le parti proprie dei set della prima città (SPEC §7.1, §7.2, guida di stile §7): per ognuno
dei 11 set 5 accessori da mettere in testa e 1 sfondo, 66 modelli in tutto. Nelle altre città
si rimescolano: gli accessori vanno col chi, lo sfondo col dove.

- Accessori `accessory_<sigla>_<n>` (n da 0 a 4, nell'ordine della tabella di §7.1): origine
  sulla cima della testa (il punto `Top` del corpo), verso l'alto, fronte verso −Y. Stanno in
  una larghezza di ~1,1 m, così non si incastrano con corna e orecchie.
- Sfondi `background_<sigla>`: origine al centro della pedana, a terra; stanno dietro la
  creatura (verso +Y) e ai lati, dentro l'inquadratura delle carte normali e Full art.

Materiali: quelli della libreria. Gli sfondi usano anche `creature_backdrop` e
`creature_backdrop_dark`, che prendono i colori dello sfondo del set (parametri d'istanza),
come la pedana.
Budget: un accessorio sta nei triangoli che avanzano alla creatura più pesante (3.000 in
tutto); uno sfondo al massimo 2.000.
Lancio: blender -b -P blender/models/set_parts.py
"""

import math
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pipeline  # noqa: E402

pipeline.empty_scene()
ball = pipeline.ball
capsule = pipeline.capsule
lathe = pipeline.lathe
rbox = pipeline.rbox

LOW = {"segments": 10, "rings": 5}
TINY = {"segments": 8, "rings": 4}
## I triangoli della creatura più pesante senza accessorio (lo stampa creature_parts.py).
CREATURE_WORST = 2732
ACCESSORY_BUDGET = 3000 - CREATURE_WORST
BACKGROUND_BUDGET = 2000


def cyl(r_bottom, r_top, height, base, mat, segments=8, rot=(0, 0, 0), squash_y=1.0):
    """Tronco di cono liscio da `base` verso l'alto (o lungo l'asse girato da `rot`)."""
    return lathe([(r_bottom, 0.0), (r_top, height)], base, mat, segments=segments, rot=rot, squash_y=squash_y)


def cone(radius, height, base, mat, segments=8, rot=(0, 0, 0)):
    return lathe([(radius, 0.0), (radius * 0.08, height)], base, mat, segments=segments, rot=rot)


def torus(major, minor, center, mat, rot=(0, 0, 0), major_segments=14, minor_segments=5):
    bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor,
                                     major_segments=major_segments, minor_segments=minor_segments)
    obj = bpy.context.active_object
    obj.data.materials.append(pipeline.material(mat))
    obj.data.shade_smooth()
    pipeline._place(obj, center, rot)
    return obj


def box(size, center, mat, bevel=0.03, rot=(0, 0, 0)):
    return rbox(size, center, bevel, mat, segments=1, rot=rot)


def part(objs, name):
    obj = pipeline.join(objs, name) if len(objs) > 1 else objs[0]
    obj.name = name
    obj.data.name = name
    return obj


def triangles(obj):
    return sum(len(p.vertices) - 2 for p in obj.data.polygons)


# --- Accessori ------------------------------------------------------------------------------
# Ognuno è una funzione che restituisce le sue parti, con la base a z = 0.

def antenna():  # antenna TV
    out = [cyl(0.05, 0.035, 0.9, (0, 0, 0), "metal_steel", segments=6)]
    for i, w in enumerate((0.9, 0.7, 0.5)):
        out.append(capsule(0.025, w, (0, 0, 0.45 + i * 0.18), "metal_steel", rot=(0, 90, 0), segments=6, rings=2))
    out.append(cyl(0.12, 0.08, 0.1, (0, 0, -0.02), "plastic_dark", segments=8))
    return out


def geranium_pot():  # vaso di gerani
    out = [cyl(0.2, 0.3, 0.36, (0, 0, 0), "plastic_terracotta"),
           ball((0.27, 0.27, 0.06), (0, 0, 0.36), "wood_dark", **TINY)]
    for i in range(4):
        a = i * 2 * math.pi / 4 + 0.4
        out.append(ball((0.13, 0.13, 0.1), (0.17 * math.cos(a), 0.17 * math.sin(a), 0.5 + 0.05 * (i % 2)),
                        "plastic_red" if i % 2 else "plastic_pink", segments=6, rings=3))
    out.append(ball((0.2, 0.2, 0.08), (0, 0, 0.42), "plastic_leaf", **TINY))
    return out


def curlers():  # bigodini
    out = [ball((0.42, 0.36, 0.12), (0, 0, 0.04), "fabric_cream", **LOW)]
    colors = ("plastic_pink", "plastic_sky", "plastic_pink", "plastic_sky", "plastic_pink")
    for i, mat in enumerate(colors):
        x = -0.32 + i * 0.16
        out.append(cyl(0.07, 0.07, 0.34, (x, -0.17, 0.14 + 0.04 * (i % 2)), mat, segments=6, rot=(-90, 0, 0)))
    return out


def mailbox():  # cassetta della posta
    return [box((0.5, 0.42, 0.4), (0, 0, 0.2), "plastic_red", 0.06),
            box((0.36, 0.04, 0.05), (0, -0.21, 0.28), "plastic_dark", 0.015),
            box((0.06, 0.06, 0.28), (0.3, 0.05, 0.34), "metal_steel", 0.015),
            box((0.14, 0.04, 0.1), (0.36, 0.05, 0.44), "plastic_glossy_yellow", 0.015)]


def doormat():  # zerbino, arrotolato sulla testa
    return [box((0.95, 0.62, 0.06), (0, 0, 0.03), "fabric_cream", 0.02, rot=(0, 6, 0)),
            cyl(0.08, 0.08, 0.95, (-0.47, 0.32, 0.1), "fabric_cream", segments=6, rot=(0, 90, 0)),
            box((0.6, 0.3, 0.01), (0.02, -0.04, 0.07), "plastic_dark", 0.0, rot=(0, 6, 0))]


def carrot_top():  # ciuffo di carota
    out = [cyl(0.2, 0.12, 0.12, (0, 0, 0), "plastic_orange")]
    for i in range(5):
        out.append(capsule(0.05, 0.42, (0.13 * (i - 2), 0, 0.32 - 0.03 * abs(i - 2)), "plastic_green",
                           rot=(0, -(i - 2) * 20, 0), squash_y=0.5, segments=6, rings=2))
    return out


def tomato_stem():  # picciolo di pomodoro
    out = [cyl(0.04, 0.035, 0.3, (0, 0, 0), "plastic_leaf", segments=6)]
    for i in range(5):
        a = i * 2 * math.pi / 5
        out.append(ball((0.26, 0.07, 0.03), (0.2 * math.cos(a), 0.2 * math.sin(a), 0.04), "plastic_green",
                        segments=6, rings=3, rot=(0, 0, math.degrees(a))))
    return out


def cabbage_leaf():  # foglia di cavolo
    return [ball((0.55, 0.42, 0.1), (0, 0, 0.1), "plastic_green", **LOW, rot=(12, 0, 0)),
            capsule(0.025, 0.7, (0, 0, 0.18), "plastic_cream", rot=(90, 0, 0), segments=5, rings=2)]


def artichoke():  # carciofo
    out = []
    for i, (r, z) in enumerate(((0.3, 0.12), (0.24, 0.3), (0.15, 0.46))):
        out.append(lathe([(r * 0.6, z - 0.12), (r, z), (r * 0.5, z + 0.12)], (0, 0, 0),
                         "plastic_leaf" if i % 2 else "plastic_green", segments=8))
    out.append(cone(0.08, 0.2, (0, 0, 0.56), "plastic_purple", segments=6))
    return out


def chili():  # peperoncino
    return [capsule(0.11, 0.6, (0.05, 0, 0.32), "plastic_red", rot=(0, -28, 0), segments=8, rings=3),
            cone(0.06, 0.3, (0.32, 0, 0.62), "plastic_red", segments=6, rot=(0, 70, 0)),
            cyl(0.07, 0.03, 0.18, (-0.12, 0, 0.0), "plastic_green", segments=6, rot=(0, -28, 0))]


def traffic_cone():  # cono stradale
    return [box((0.62, 0.62, 0.06), (0, 0, 0.03), "plastic_orange", 0.02),
            cyl(0.26, 0.06, 0.9, (0, 0, 0.06), "plastic_orange", segments=10),
            cyl(0.2, 0.15, 0.16, (0, 0, 0.3), "plastic_white", segments=10),
            cyl(0.13, 0.09, 0.12, (0, 0, 0.58), "plastic_white", segments=10)]


def beacon():  # lampeggiante
    return [cyl(0.24, 0.24, 0.12, (0, 0, 0), "plastic_dark", segments=10),
            lathe([(0.19, 0.0), (0.19, 0.2), (0.12, 0.32), (0.02, 0.36)], (0, 0, 0.12), "glass_glow", segments=10),
            box((0.1, 0.06, 0.18), (0, 0, 0.24), "plastic_sky", 0.02)]


def steering_wheel():  # volante, in piedi come una corona
    return [torus(0.36, 0.06, (0, 0, 0.42), "rubber_dark", rot=(90, 0, 0)),
            box((0.7, 0.07, 0.06), (0, 0, 0.42), "plastic_dark", 0.02),
            box((0.06, 0.07, 0.36), (0, 0, 0.24), "plastic_dark", 0.02),
            cyl(0.1, 0.1, 0.06, (0, -0.06, 0.42), "plastic_red", segments=8, rot=(90, 0, 0))]


def traffic_light():  # semaforo
    out = [box((0.3, 0.26, 0.86), (0, 0, 0.43), "plastic_dark", 0.06)]
    for i, mat in enumerate(("plastic_green", "plastic_glossy_yellow", "plastic_red")):
        out.append(ball((0.09, 0.05, 0.09), (0, -0.13, 0.17 + i * 0.26), mat, **TINY))
    return out


def spare_tire():  # ruota di scorta, appoggiata in piano
    return [torus(0.32, 0.12, (0, 0, 0.12), "rubber_dark"),
            cyl(0.22, 0.22, 0.1, (0, 0, 0.07), "metal_steel", segments=10)]


def toaster():  # tostapane con fette
    return [box((0.62, 0.38, 0.38), (0, 0, 0.19), "metal_steel", 0.08),
            box((0.24, 0.05, 0.3), (-0.12, 0, 0.44), "paper_cream", 0.03),
            box((0.24, 0.05, 0.26), (0.13, 0, 0.42), "wood_light", 0.03),
            box((0.06, 0.1, 0.06), (0.32, 0, 0.26), "plastic_dark", 0.02)]


def fan():  # ventilatore
    out = [cyl(0.2, 0.2, 0.05, (0, 0, 0), "plastic_cream", segments=10),
           cyl(0.04, 0.04, 0.42, (0, 0, 0.05), "plastic_cream", segments=6),
           ball((0.1, 0.1, 0.1), (0, 0, 0.55), "plastic_cream", **TINY),
           torus(0.32, 0.025, (0, -0.06, 0.55), "metal_steel", rot=(90, 0, 0), major_segments=12, minor_segments=3)]
    for i in range(3):
        a = 90 + i * 120
        out.append(ball((0.14, 0.03, 0.08), (0.17 * math.cos(math.radians(a)), -0.07, 0.55 + 0.17 * math.sin(math.radians(a))),
                        "plastic_sky", segments=6, rings=3, rot=(0, -a, 0)))
    return out


def blender_jar():  # frullatore
    return [box((0.4, 0.4, 0.22), (0, 0, 0.11), "plastic_dark", 0.06),
            lathe([(0.15, 0.0), (0.22, 0.5), (0.22, 0.52)], (0, 0, 0.22), "glass", segments=10),
            cyl(0.23, 0.23, 0.06, (0, 0, 0.74), "plastic_dark", segments=10),
            ball((0.18, 0.18, 0.12), (0, 0, 0.36), "plastic_pink", **TINY)]


def hair_dryer():  # asciugacapelli
    return [capsule(0.12, 0.34, (0, 0, 0.5), "plastic_pink", rot=(0, 90, 0), segments=8, rings=3),
            cyl(0.1, 0.13, 0.12, (0.3, 0, 0.5), "plastic_dark", segments=8, rot=(0, 90, 0)),
            capsule(0.07, 0.3, (-0.12, 0, 0.22), "plastic_pink", rot=(0, -15, 0), segments=6, rings=2)]


def washer_door():  # oblò di lavatrice
    return [torus(0.33, 0.08, (0, 0, 0.42), "plastic_white", rot=(90, 0, 0), major_segments=12, minor_segments=4),
            cyl(0.28, 0.28, 0.06, (0, 0.03, 0.42), "glass", segments=12, rot=(90, 0, 0)),
            box((0.14, 0.1, 0.06), (0.42, 0, 0.42), "metal_steel", 0.02),
            box((0.3, 0.2, 0.1), (0, 0, 0.05), "plastic_white", 0.03)]


def paper_pile():  # pila di pratiche
    out = []
    for i in range(5):
        out.append(box((0.62, 0.46, 0.1), (0.04 * (i % 2) - 0.02, 0, 0.05 + i * 0.11), "paper_cream" if i % 2 else "plastic_cream",
                       0.015, rot=(0, 0, i * 7 - 14)))
    out.append(box((0.2, 0.06, 0.02), (0.1, -0.24, 0.32), "plastic_red", 0.0))
    return out


def headset():  # cuffie da centralino: archetto sulla testa, padiglioni ai lati
    out = [torus(0.5, 0.04, (0, 0, -0.12), "plastic_dark", rot=(90, 0, 0), major_segments=16, minor_segments=4)]
    for side in (1, -1):
        out.append(cyl(0.13, 0.13, 0.1, (side * 0.5, 0, -0.38), "plastic_dark", segments=8, rot=(0, side * 90, 0)))
    out.append(capsule(0.02, 0.4, (0.38, -0.25, -0.52), "plastic_dark", rot=(0, 70, 30), segments=5, rings=2))
    out.append(ball((0.05, 0.05, 0.05), (0.2, -0.36, -0.6), "plastic_dark", **TINY))
    return out


def candle():  # candela
    return [cyl(0.24, 0.24, 0.05, (0, 0, 0), "metal_brass", segments=10),
            cyl(0.09, 0.09, 0.5, (0, 0, 0.05), "paper_cream", segments=8),
            cyl(0.008, 0.008, 0.06, (0, 0, 0.55), "plastic_dark", segments=4),
            lathe([(0.0, 0.0), (0.05, 0.06), (0.03, 0.14), (0.0, 0.22)], (0, 0, 0.58), "emissive_warm", segments=6)]


def rubber_stamp():  # timbro
    return [box((0.4, 0.3, 0.1), (0, 0, 0.05), "plastic_red", 0.02),
            box((0.34, 0.24, 0.06), (0, 0, 0.13), "wood_light", 0.02),
            cyl(0.06, 0.06, 0.28, (0, 0, 0.16), "wood_dark", segments=6),
            ball((0.13, 0.13, 0.11), (0, 0, 0.5), "wood_dark", **TINY)]


def coffee_mug():  # tazza di caffè
    return [cyl(0.2, 0.22, 0.38, (0, 0, 0), "plastic_white", segments=10),
            cyl(0.18, 0.18, 0.02, (0, 0, 0.34), "wood_dark", segments=10),
            torus(0.11, 0.035, (0.24, 0, 0.19), "plastic_white", rot=(90, 0, 0), major_segments=10, minor_segments=4)]


def dish():  # parabola
    return [cyl(0.04, 0.04, 0.4, (0, 0, 0), "metal_steel", segments=6),
            lathe([(0.0, 0.0), (0.2, 0.03), (0.38, 0.12), (0.42, 0.16)], (0, 0, 0.4), "plastic_white", segments=12, rot=(-35, 0, 0)),
            cyl(0.015, 0.015, 0.36, (0, -0.06, 0.48), "metal_steel", segments=4, rot=(-35, 0, 0)),
            ball((0.05, 0.05, 0.05), (0, -0.27, 0.78), "plastic_dark", **TINY)]


def cardboard_rocket():  # razzo di cartone
    out = [cyl(0.17, 0.17, 0.6, (0, 0, 0.05), "paper_cream", segments=8),
           cone(0.18, 0.32, (0, 0, 0.65), "plastic_red", segments=8),
           cyl(0.1, 0.13, 0.08, (0, 0, -0.03), "metal_steel", segments=8)]
    for i in range(3):
        a = i * 120
        out.append(box((0.04, 0.2, 0.22), (0.2 * math.cos(math.radians(a)), 0.2 * math.sin(math.radians(a)), 0.15),
                       "plastic_red", 0.01, rot=(0, 0, a + 90)))
    return out


def ringed_planet():  # pianeta con anello
    return [cyl(0.04, 0.04, 0.12, (0, 0, 0), "plastic_dark", segments=5),
            ball((0.3, 0.3, 0.3), (0, 0, 0.42), "plastic_orange", **LOW),
            torus(0.44, 0.03, (0, 0, 0.42), "plastic_magenta", rot=(18, 0, 15), major_segments=16, minor_segments=4)]


def tied_suitcase():  # valigia legata
    return [box((0.7, 0.32, 0.46), (0, 0, 0.23), "wood_light", 0.06),
            box((0.74, 0.36, 0.05), (0, 0, 0.18), "fabric_cream", 0.02),
            box((0.05, 0.36, 0.5), (0.12, 0, 0.23), "fabric_cream", 0.02),
            torus(0.1, 0.025, (0, 0, 0.5), "plastic_dark", rot=(90, 0, 0), major_segments=8, minor_segments=4)]


def discount_helmet():  # casco con lo sconto
    return [lathe([(0.48, 0.0), (0.45, 0.2), (0.3, 0.42), (0.0, 0.5)], (0, 0, -0.15), "plastic_white", segments=12),
            box((0.6, 0.08, 0.2), (0, -0.4, 0.02), "glass", 0.04),
            box((0.26, 0.03, 0.14), (0.26, -0.3, 0.28), "plastic_glossy_yellow", 0.01, rot=(0, 20, -20)),
            cyl(0.015, 0.015, 0.36, (0.18, 0, 0.32), "metal_steel", segments=4, rot=(0, 25, 0))]


def angler_lantern():  # lanterna da pescatrice
    return [lathe([(0.03, 0.0), (0.03, 0.4), (0.1, 0.68), (0.25, 0.75)], (0, 0, 0), "plastic_dark", segments=5, rot=(0, -40, 0)),
            ball((0.12, 0.12, 0.12), (0.46, 0, 0.66), "glass_glow", **LOW)]


def jellyfish():  # medusa
    out = [lathe([(0.34, 0.0), (0.32, 0.12), (0.2, 0.3), (0.0, 0.36)], (0, 0, 0.18), "plastic_magenta", segments=12)]
    for i in range(4):
        x = -0.21 + i * 0.14
        out.append(capsule(0.025, 0.24, (x, 0, 0.08), "plastic_pink", rot=(0, (i - 1.5) * 12, 0), segments=5, rings=2))
    return out


def coral():  # corallo
    out = [capsule(0.07, 0.4, (0, 0, 0.25), "plastic_pink", segments=6, rings=2)]
    for side in (1, -1):
        out.append(capsule(0.055, 0.3, (side * 0.18, 0, 0.42), "plastic_pink", rot=(0, side * 35, 0), segments=6, rings=2))
        out.append(capsule(0.045, 0.18, (side * 0.32, 0, 0.66), "plastic_pink", rot=(0, side * 10, 0), segments=6, rings=2))
    return out


def seashell():  # conchiglia
    out = []
    for i in range(5):
        a = (i - 2) * 20
        out.append(capsule(0.08, 0.38, (0.16 * math.sin(math.radians(a)), 0, 0.22 * math.cos(math.radians(a))),
                           "plastic_cream" if i % 2 else "plastic_pink", rot=(0, a, 0), squash_y=0.5, segments=6, rings=2))
    out.append(box((0.3, 0.14, 0.08), (0, 0, 0.02), "plastic_pink", 0.03))
    return out


def disco_ball():  # palla da discoteca
    return [cyl(0.015, 0.015, 0.2, (0, 0, 0), "metal_steel", segments=4),
            ball((0.32, 0.32, 0.32), (0, 0, 0.52), "metal_steel", segments=10, rings=6)]


def laurel_crown():  # corona d'alloro
    out = [torus(0.44, 0.025, (0, 0, 0.06), "plastic_leaf", major_segments=10, minor_segments=3)]
    for i in range(8):
        a = i * 2 * math.pi / 8 + 0.3
        out.append(ball((0.13, 0.045, 0.05), (0.46 * math.cos(a), 0.46 * math.sin(a), 0.1), "plastic_green",
                        segments=5, rings=3, rot=(0, 30, math.degrees(a) + 90)))
    return out


def lightning():  # fulmine
    return [box((0.12, 0.08, 0.42), (0.06, 0, 0.21), "plastic_glossy_yellow", 0.02, rot=(0, -20, 0)),
            box((0.36, 0.08, 0.1), (0.0, 0, 0.42), "plastic_glossy_yellow", 0.02, rot=(0, -10, 0)),
            box((0.12, 0.08, 0.46), (-0.04, 0, 0.66), "plastic_glossy_yellow", 0.02, rot=(0, -20, 0)),
            cone(0.08, 0.2, (0.12, 0, 0.0), "plastic_glossy_yellow", segments=5, rot=(180, -20, 0))]


def little_temple():  # tempietto
    out = [box((0.7, 0.5, 0.08), (0, 0, 0.04), "plastic_white", 0.02)]
    for x in (-0.24, -0.08, 0.08, 0.24):
        out.append(cyl(0.04, 0.04, 0.38, (x, -0.16, 0.08), "plastic_white", segments=6))
    out.append(box((0.72, 0.5, 0.07), (0, 0, 0.5), "plastic_white", 0.02))
    out.append(cone(0.5, 0.2, (0, 0, 0.53), "plastic_white", segments=4, rot=(0, 0, 45)))
    return out


def nightcap():  # berretto da notte
    return [cyl(0.42, 0.42, 0.1, (0, 0, -0.02), "fabric_cream", segments=12),
            lathe([(0.4, 0.0), (0.3, 0.3), (0.12, 0.6), (0.04, 0.72)], (0, 0, 0.06), "plastic_sky", segments=10, rot=(0, -35, 0)),
            ball((0.09, 0.09, 0.09), (0.44, 0, 0.62), "fabric_cream", **TINY)]


def crooked_halo():  # aureola storta
    return [cyl(0.015, 0.015, 0.3, (0, 0, 0), "metal_steel", segments=4, rot=(0, 12, 0)),
            torus(0.34, 0.05, (0.06, 0, 0.34), "metal_gold", rot=(0, 18, 0), major_segments=16, minor_segments=5)]


def powdered_wig():  # parrucca incipriata
    out = [ball((0.5, 0.45, 0.26), (0, 0, 0.06), "plastic_white", **LOW)]
    for side in (1, -1):
        for i in range(2):
            out.append(cyl(0.09, 0.09, 0.22, (side * 0.48, -0.08, -0.12 - i * 0.18), "plastic_white", segments=6, rot=(90, 0, 0)))
    out.append(capsule(0.08, 0.2, (0, 0.42, -0.08), "plastic_white", segments=6, rings=2))
    return out


def plastered_crown():  # corona col cerotto
    out = [cyl(0.4, 0.42, 0.18, (0, 0, 0), "metal_gold", segments=10)]
    for i in range(5):
        a = i * 2 * math.pi / 5
        out.append(cone(0.08, 0.22, (0.4 * math.cos(a), 0.4 * math.sin(a), 0.16), "metal_gold", segments=4))
    out.append(box((0.3, 0.03, 0.08), (0.08, -0.42, 0.1), "skin", 0.01, rot=(0, 30, 0)))
    out.append(box((0.3, 0.03, 0.08), (0.08, -0.42, 0.1), "skin", 0.01, rot=(0, -30, 0)))
    return out


def holed_top_hat():  # cilindro bucato
    return [cyl(0.55, 0.55, 0.05, (0, 0, 0), "plastic_dark", segments=12),
            cyl(0.33, 0.35, 0.68, (0, 0, 0.05), "plastic_dark", segments=10),
            cyl(0.34, 0.34, 0.1, (0, 0, 0.12), "plastic_red", segments=10),
            ball((0.08, 0.02, 0.08), (0.12, -0.34, 0.5), "creature_backdrop", segments=6, rings=3)]


def ostrich_feathers():  # piume di struzzo
    out = [box((0.3, 0.2, 0.1), (0, 0, 0.05), "metal_gold", 0.03)]
    for i, mat in enumerate(("plastic_pink", "plastic_white", "plastic_purple")):
        a = (i - 1) * 25
        out.append(capsule(0.1, 0.55, (0.24 * math.sin(math.radians(a)), 0, 0.44), mat, rot=(0, a, 0), squash_y=0.4, segments=6, rings=3))
    return out


def broken_piggy_bank():  # salvadanaio rotto
    out = [ball((0.36, 0.26, 0.24), (0, 0, 0.24), "plastic_pink", **LOW),
           cyl(0.08, 0.08, 0.08, (0, -0.36, 0.24), "plastic_pink", segments=6, rot=(90, 0, 0)),
           box((0.14, 0.04, 0.02), (0, 0, 0.48), "plastic_dark", 0.0)]
    for side in (1, -1):
        out.append(cone(0.06, 0.1, (side * 0.15, -0.12, 0.42), "plastic_pink", segments=4))
    out.append(box((0.04, 0.02, 0.3), (0.12, -0.26, 0.24), "plastic_dark", 0.0, rot=(0, 25, 0)))
    return out


def paper_plane():  # aeroplanino
    return [box((0.16, 0.9, 0.02), (0.08, 0, 0.3), "paper_white", 0.0, rot=(0, 0, 0)),
            box((0.42, 0.75, 0.02), (0.26, 0.06, 0.32), "paper_white", 0.0, rot=(0, -18, 0)),
            box((0.42, 0.75, 0.02), (-0.1, 0.06, 0.32), "paper_white", 0.0, rot=(0, 18, 0)),
            box((0.03, 0.85, 0.2), (0.08, 0.02, 0.2), "paper_white", 0.0)]


def paper_hat():  # cappello di carta
    return [cone(0.55, 0.5, (0, 0, 0), "paper_white", segments=4, rot=(0, 0, 0)),
            box((1.0, 0.04, 0.12), (0, -0.24, 0.06), "paper_white", 0.0)]


def broken_pencil():  # matita spezzata
    return [cyl(0.07, 0.07, 0.42, (-0.12, 0, 0.04), "plastic_glossy_yellow", segments=6, rot=(0, -40, 0)),
            cone(0.07, 0.14, (-0.4, 0, 0.36), "wood_light", segments=6, rot=(0, -40, 0)),
            cyl(0.07, 0.07, 0.32, (0.08, 0, 0.04), "plastic_glossy_yellow", segments=6, rot=(0, 50, 0)),
            cyl(0.075, 0.075, 0.08, (0.34, 0, 0.26), "plastic_pink", segments=6, rot=(0, 50, 0))]


def globe():  # mappamondo
    return [cyl(0.2, 0.15, 0.06, (0, 0, 0), "wood_dark", segments=8),
            cyl(0.03, 0.03, 0.18, (0, 0, 0.06), "metal_brass", segments=5),
            ball((0.3, 0.3, 0.3), (0, 0, 0.52), "plastic_blue", **LOW, rot=(0, 20, 0)),
            ball((0.16, 0.12, 0.18), (0.12, -0.2, 0.6), "plastic_green", **TINY),
            torus(0.35, 0.02, (0, 0, 0.52), "metal_brass", rot=(90, 20, 0), major_segments=10, minor_segments=3)]


def apple():  # mela
    return [ball((0.28, 0.28, 0.25), (0, 0, 0.24), "plastic_red", **LOW),
            cyl(0.02, 0.02, 0.14, (0, 0, 0.46), "wood_dark", segments=4, rot=(0, 10, 0)),
            ball((0.12, 0.04, 0.06), (0.1, 0, 0.54), "plastic_green", segments=6, rings=3, rot=(0, -30, 0))]


def gear():  # ingranaggio, in piedi
    out = [cyl(0.32, 0.32, 0.12, (0, 0.06, 0.4), "metal_copper", segments=10, rot=(90, 0, 0)),
           cyl(0.1, 0.1, 0.14, (0, 0.07, 0.4), "metal_steel", segments=6, rot=(90, 0, 0))]
    for i in range(8):
        a = i * 45
        out.append(box((0.12, 0.12, 0.12), (0.37 * math.cos(math.radians(a)), 0, 0.4 + 0.37 * math.sin(math.radians(a))),
                       "metal_copper", 0.0, rot=(0, -a, 0)))
    return out


def dead_bulb():  # lampadina spenta
    return [cyl(0.12, 0.12, 0.2, (0, 0, 0), "metal_steel", segments=8),
            lathe([(0.1, 0.0), (0.24, 0.18), (0.26, 0.32), (0.16, 0.48), (0.0, 0.52)], (0, 0, 0.2), "glass", segments=10),
            capsule(0.015, 0.18, (0, 0, 0.36), "plastic_dark", rot=(0, 90, 0), segments=4, rings=2)]


def propeller():  # elica, su un'asta
    out = [cyl(0.04, 0.04, 0.3, (0, 0, 0), "metal_steel", segments=6),
           ball((0.07, 0.07, 0.07), (0, 0, 0.32), "plastic_red", **TINY)]
    for i in range(3):
        a = i * 120
        out.append(ball((0.34, 0.08, 0.025), (0.3 * math.cos(math.radians(a)), 0.3 * math.sin(math.radians(a)), 0.33),
                        "plastic_sky", segments=6, rings=3, rot=(12, 0, a)))
    return out


def funnel():  # imbuto, rovesciato come un cappello
    return [lathe([(0.05, 0.0), (0.05, 0.22), (0.4, 0.6), (0.42, 0.62)], (0, 0, 0.62), "metal_steel", segments=10, rot=(180, 0, 0))]


def spring():  # molla
    out = []
    for i in range(4):
        out.append(torus(0.2, 0.035, (0, 0, 0.06 + i * 0.15), "metal_steel", rot=(10 if i % 2 else -10, 0, 0), major_segments=8, minor_segments=3))
    out.append(ball((0.14, 0.14, 0.12), (0, 0, 0.64), "plastic_red", **TINY))
    return out


ACCESSORIES = {
    "con": [antenna, geranium_pot, curlers, mailbox, doormat],
    "ver": [carrot_top, tomato_stem, cabbage_leaf, artichoke, chili],
    "par": [traffic_cone, beacon, steering_wheel, traffic_light, spare_tire],
    "ele": [toaster, fan, blender_jar, hair_dryer, washer_door],
    "olt": [paper_pile, headset, candle, rubber_stamp, coffee_mug],
    "spa": [dish, cardboard_rocket, ringed_planet, tied_suitcase, discount_helmet],
    "abi": [angler_lantern, jellyfish, coral, seashell, disco_ball],
    "div": [laurel_crown, lightning, little_temple, nightcap, crooked_halo],
    "nob": [powdered_wig, plastered_crown, holed_top_hat, ostrich_feathers, broken_piggy_bank],
    "sca": [paper_plane, paper_hat, broken_pencil, globe, apple],
    "inv": [gear, dead_bulb, propeller, funnel, spring],
}


# --- Sfondi ---------------------------------------------------------------------------------
# Dietro la pedana (raggio 1,75), verso +Y; l'inquadratura arriva a ~±4 m di lato e da sotto
# la pedana (z ≈ −2,5 nelle Full art) a ~5 m d'altezza.

WALL_Y = 3.2


def wall(mat="creature_backdrop", width=9.0, height=8.0, y=WALL_Y, z0=-3.0):
    return box((width, 0.2, height), (0, y + 0.1, z0 + height / 2), mat, 0.0)


def floor(mat="creature_backdrop_dark", y0=-2.5, y1=WALL_Y, z=-0.36):
    return box((9.0, y1 - y0, 0.1), (0, (y0 + y1) / 2, z - 0.05), mat, 0.0)


def landing():  # pianerottolo con porte e ascensore guasto
    out = [wall(), floor()]
    for x in (-2.7, 2.7):
        out.append(box((1.3, 0.14, 2.7), (x, WALL_Y - 0.02, 1.0), "wood_dark", 0.04))
        out.append(ball((0.07, 0.07, 0.07), (x + 0.45 * (1 if x < 0 else -1), WALL_Y - 0.12, 0.9), "metal_brass", **TINY))
        out.append(box((0.8, 0.5, 0.04), (x, WALL_Y - 0.35, -0.34), "fabric_cream", 0.01))
    out.append(box((1.6, 0.1, 2.9), (0, WALL_Y - 0.01, 1.1), "metal_steel", 0.02))
    out.append(box((0.04, 0.12, 2.8), (0, WALL_Y - 0.06, 1.1), "plastic_dark", 0.0))
    for rot in (35, -35):
        out.append(box((2.0, 0.04, 0.16), (0, WALL_Y - 0.12, 1.2), "plastic_glossy_yellow", 0.0, rot=(0, rot, 0)))
    out.append(box((0.5, 0.06, 0.3), (0, WALL_Y - 0.1, 2.85), "paper_white", 0.01))
    return out


def garden():  # orto sotto un temporale
    out = [wall("creature_backdrop_dark", y=WALL_Y + 1.0), floor("wood_dark")]
    for row, y in enumerate((0.9, 2.0)):
        out.append(capsule(0.22, 8.0, (0, y, -0.3), "wood_dark", rot=(0, 90, 0), squash_y=0.6, segments=6, rings=2))
        for i in range(6 if row else 5):
            x = -3.6 + i * (1.45 if row else 1.8) + (0.4 if row else 0.0)
            if abs(x) < 1.6 and row == 0:
                continue
            out.append(ball((0.42, 0.42, 0.36), (x, y, 0.1), "plastic_green" if i % 2 else "plastic_leaf", **LOW))
    for i, x in enumerate((-3.0, -0.8, 1.6, 3.4)):
        out.append(ball((1.3, 0.6, 0.6), (x, WALL_Y + 0.4, 4.0 + 0.3 * (i % 2)), "plastic_grey", **LOW))
    out.append(box((0.2, 0.1, 1.2), (2.4, WALL_Y, 2.9), "plastic_glossy_yellow", 0.02, rot=(0, -20, 0)))
    out.append(box((0.2, 0.1, 1.0), (2.2, WALL_Y, 2.0), "plastic_glossy_yellow", 0.02, rot=(0, 25, 0)))
    for i in range(8):
        out.append(capsule(0.02, 0.3, (-3.5 + i * 1.0, WALL_Y - 0.4, 2.8 - (i % 3) * 0.7), "glass", rot=(0, 12, 0), segments=4, rings=2))
    return out


def parking():  # parcheggio con strisce e sbarra
    out = [wall(), floor("plastic_grey")]
    for x in (-3.6, -2.0, 2.0, 3.6):
        out.append(box((0.12, 2.6, 0.02), (x, 1.6, -0.35), "plastic_white", 0.0))
    for x in (-2.8, 2.8):
        out.append(box((0.3, 0.3, 1.2), (x, 2.4, 0.24), "plastic_glossy_yellow", 0.04))
    out.append(box((5.2, 0.12, 0.14), (0, 2.4, 0.8), "plastic_white", 0.03))
    for x in (-2.0, -1.0, 0.0, 1.0, 2.0):
        out.append(box((0.4, 0.13, 0.15), (x, 2.38, 0.8), "plastic_red", 0.0))
    out.append(cyl(0.08, 0.08, 4.0, (3.6, WALL_Y - 0.3, -0.35), "metal_steel", segments=6))
    out.append(box((0.8, 0.3, 0.16), (3.3, WALL_Y - 0.3, 3.7), "glass_glow", 0.04))
    out.append(box((1.0, 0.1, 1.0), (-3.4, WALL_Y - 0.05, 2.4), "plastic_blue", 0.04))
    out.append(box((0.3, 0.06, 0.5), (-3.4, WALL_Y - 0.12, 2.4), "plastic_white", 0.0))
    return out


def upside_down_kitchen():  # cucina sottosopra
    out = [wall(), floor("plastic_cream")]
    for x in (-3.0, -1.6, 1.6, 3.0):
        out.append(box((1.3, 0.7, 1.0), (x, WALL_Y - 0.4, 4.0), "creature_backdrop_dark", 0.05))
        out.append(box((0.4, 0.06, 0.06), (x, WALL_Y - 0.78, 3.6), "metal_steel", 0.02))
    out.append(box((1.6, 0.7, 0.1), (0, WALL_Y - 0.4, 3.45), "wood_light", 0.03))
    for x in (-0.6, 0.6):
        out.append(cyl(0.05, 0.05, 0.9, (x, WALL_Y - 0.4, 2.55), "wood_light", segments=6))
    for x, mat in ((-2.6, "metal_copper"), (2.4, "metal_steel")):
        out.append(cyl(0.03, 0.03, 0.8, (x, WALL_Y - 0.8, 2.7), "metal_steel", segments=4))
        out.append(lathe([(0.0, 0.0), (0.35, 0.02), (0.38, 0.3)], (x, WALL_Y - 0.8, 2.4), mat, segments=10, rot=(180, 0, 0)))
    out.append(box((1.5, 0.1, 1.1), (-2.6, WALL_Y - 0.02, 1.3), "glass", 0.04))
    return out


def burning_office():  # ufficio tra le fiamme con la macchinetta dei numeri
    out = [wall("creature_backdrop_dark"), floor()]
    for x in (-2.9, 2.9):
        out.append(box((1.6, 0.8, 0.1), (x, 2.2, 0.45), "wood_dark", 0.03))
        out.append(box((1.4, 0.7, 0.8), (x, 2.3, 0.0), "wood_dark", 0.03))
        out.append(box((0.5, 0.36, 0.1), (x + 0.2, 2.2, 0.55), "paper_cream", 0.01))
    for i, x in enumerate((-3.8, -2.2, -1.2, 1.2, 2.2, 3.8)):
        out.append(cone(0.5, 1.6 + 0.5 * (i % 2), (x, WALL_Y - 0.3, -0.3), "plastic_orange", segments=6))
        out.append(cone(0.3, 1.0 + 0.3 * (i % 3), (x + 0.3, WALL_Y - 0.5, -0.3), "emissive_warm", segments=6))
    out.append(capsule(0.12, 1.2, (-1.0, 1.4, 0.35), "plastic_red", segments=8, rings=3))
    out.append(box((0.5, 0.35, 0.6), (-1.0, 1.4, 1.4), "plastic_red", 0.06))
    out.append(box((0.24, 0.05, 0.14), (-1.0, 1.21, 1.5), "paper_white", 0.0))
    return out


def launch_pad():  # pista di lancio scassata tra le stelle
    out = [wall("creature_backdrop_dark", y=WALL_Y + 1.5), floor("plastic_grey")]
    for i in range(18):
        x = -4.0 + (i * 2.71) % 8.0
        z = 0.8 + (i * 1.37) % 4.2
        r = 0.04 + 0.03 * (i % 3)
        out.append(ball((r, r, r), (x, WALL_Y + 1.2, z), "glass_glow", segments=6, rings=3))
    for side in (1, -1):
        out.append(box((0.12, 0.12, 4.2), (side * 3.4, 2.6, 1.7), "metal_steel", 0.02))
        out.append(box((0.12, 0.12, 4.2), (side * 2.6, 2.6, 1.7), "metal_steel", 0.02))
        for z in (0.4, 1.6, 2.8):
            out.append(box((0.9, 0.08, 0.08), (side * 3.0, 2.6, z), "metal_steel", 0.0, rot=(0, side * 30, 0)))
    out.append(box((3.0, 1.0, 0.12), (0, 2.4, -0.2), "plastic_grey", 0.03, rot=(6, 0, 4)))
    out.append(ball((0.9, 0.9, 0.9), (-3.0, WALL_Y + 1.0, 4.0), "plastic_orange", **LOW))
    return out


def deep_disco():  # pista da ballo sul fondo del mare
    out = [wall("creature_backdrop_dark", y=WALL_Y + 0.8)]
    for i in range(5):
        for j in range(3):
            out.append(box((1.6, 1.4, 0.08), (-3.2 + i * 1.6, -1.0 + j * 1.4, -0.4),
                           "plastic_magenta" if (i + j) % 2 else "plastic_cyan", 0.0))
    for x in (-3.6, -2.6, 2.8, 3.7):
        out.append(capsule(0.1, 2.4, (x, WALL_Y - 0.4, 0.9), "plastic_leaf", rot=(0, 8 if x < 0 else -8, 0), segments=6, rings=2))
    out.append(cyl(0.02, 0.02, 1.0, (0, WALL_Y - 0.6, 4.2), "metal_steel", segments=4))
    out.append(ball((0.5, 0.5, 0.5), (0, WALL_Y - 0.6, 4.0), "metal_steel", segments=10, rings=6))
    for i in range(7):
        r = 0.08 + 0.05 * (i % 3)
        out.append(ball((r, r, r), (-3.0 + i * 1.0, WALL_Y - 0.8, 1.6 + (i * 0.9) % 2.6), "glass", segments=6, rings=3))
    return out


def olympus():  # Olimpo con panchina e piccioni
    out = []
    for i, x in enumerate((-3.4, -1.8, 0.0, 1.8, 3.4)):
        out.append(ball((1.2, 0.8, 0.6), (x, 1.6 + 0.6 * (i % 2), -0.4), "plastic_white", **LOW))
    for x in (-3.0, 3.0):
        out.append(cyl(0.3, 0.3, 3.6, (x, WALL_Y - 0.4, -0.3), "plastic_white", segments=10))
        out.append(box((0.9, 0.9, 0.24), (x, WALL_Y - 0.4, 3.4), "plastic_white", 0.03))
    out.append(box((2.2, 0.5, 0.1), (1.6, 2.2, 0.35), "wood_light", 0.03))
    out.append(box((2.2, 0.08, 0.5), (1.6, 2.45, 0.7), "wood_light", 0.03))
    for x in (0.7, 2.5):
        out.append(box((0.1, 0.4, 0.6), (x, 2.2, 0.0), "metal_steel", 0.02))
    for x, y in ((-1.6, 1.8), (-2.3, 2.3), (2.8, 1.6)):
        out.append(ball((0.18, 0.26, 0.16), (x, y, 0.15), "plastic_grey", **TINY))
        out.append(ball((0.1, 0.1, 0.1), (x, y - 0.22, 0.32), "plastic_grey", **TINY))
    return out


def empty_hall():  # salone vuoto con i segni dei quadri venduti
    out = [wall(), floor("wood_dark")]
    for x, w, h, z in ((-2.8, 1.4, 1.8, 2.2), (2.8, 1.2, 1.6, 2.4), (-1.1, 0.8, 1.0, 3.6), (1.2, 1.0, 0.8, 3.8)):
        out.append(box((w, 0.05, h), (x, WALL_Y - 0.01, z), "creature_backdrop_dark", 0.0))
        out.append(cyl(0.02, 0.02, 0.04, (x, WALL_Y - 0.04, z + h / 2 + 0.1), "metal_brass", segments=4, rot=(90, 0, 0)))
    out.append(box((9.0, 0.06, 1.0), (0, WALL_Y - 0.03, 0.15), "paint_wainscot", 0.0))
    out.append(cyl(0.02, 0.02, 1.0, (0, 1.6, 4.4), "metal_gold", segments=4))
    out.append(torus(0.5, 0.05, (0, 1.6, 4.3), "metal_gold", major_segments=12, minor_segments=4))
    for i in range(6):
        a = i * math.pi / 3
        out.append(cone(0.05, 0.16, (0.5 * math.cos(a), 1.6 + 0.5 * math.sin(a), 4.34), "emissive_warm", segments=4))
    return out


def blackboard():  # lavagna piena di formule sbagliate
    out = [wall(), floor("wood_light")]
    out.append(box((7.4, 0.12, 3.4), (0, WALL_Y - 0.05, 2.0), "wood_dark", 0.04))
    out.append(box((7.0, 0.08, 3.0), (0, WALL_Y - 0.1, 2.0), "plastic_leaf", 0.0))
    for row in range(5):
        z = 3.1 - row * 0.5
        x = -3.1
        for i in range(5):
            w = 0.3 + ((row * 7 + i * 3) % 5) * 0.16
            if -1.6 < x + w / 2 < 1.6 and row > 1:
                x += w + 0.18
                continue
            out.append(box((w, 0.02, 0.07), (x + w / 2, WALL_Y - 0.15, z), "paper_white", 0.0, rot=(0, (row + i) % 3 * 4 - 4, 0)))
            x += w + 0.18
    out.append(box((7.0, 0.3, 0.06), (0, WALL_Y - 0.25, 0.48), "wood_dark", 0.0))
    out.append(box((0.3, 0.12, 0.1), (2.6, WALL_Y - 0.25, 0.56), "fabric_cream", 0.02))
    return out


def smoky_workshop():  # officina piena di fumo
    out = [wall(), floor("plastic_grey")]
    out.append(box((3.0, 1.0, 0.12), (-2.6, 2.3, 0.6), "wood_dark", 0.03))
    for x in (-3.8, -1.4):
        out.append(box((0.1, 0.8, 0.95), (x, 2.3, 0.1), "wood_dark", 0.02))
    for x, z, r in ((2.8, 2.6, 0.6), (3.6, 1.6, 0.4), (-2.8, 2.8, 0.5)):
        out.append(cyl(r, r, 0.1, (x, WALL_Y - 0.05, z), "metal_copper", segments=10, rot=(90, 0, 0)))
    out.append(cyl(0.1, 0.1, 8.0, (-4.0, WALL_Y - 0.3, 3.8), "metal_steel", segments=6, rot=(0, 90, 0)))
    out.append(cyl(0.1, 0.1, 3.0, (1.6, WALL_Y - 0.3, 0.8), "metal_steel", segments=6))
    for i, (x, z) in enumerate(((-3.0, 1.5), (-1.8, 2.6), (1.4, 3.2), (2.6, 4.2), (-0.4, 4.4), (3.6, 3.2))):
        r = 0.6 + 0.2 * (i % 3)
        out.append(ball((r, r * 0.7, r * 0.8), (x, WALL_Y - 0.8, z), "plastic_grey", **LOW))
    return out


BACKGROUNDS = {
    "con": landing, "ver": garden, "par": parking, "ele": upside_down_kitchen,
    "olt": burning_office, "spa": launch_pad, "abi": deep_disco, "div": olympus,
    "nob": empty_hall, "sca": blackboard, "inv": smoky_workshop,
}


report = []
for code, builders in ACCESSORIES.items():
    for i, build in enumerate(builders):
        obj = part(build(), "accessory_%s_%d" % (code, i))
        report.append((obj.name, triangles(obj), ACCESSORY_BUDGET))
for code, build in BACKGROUNDS.items():
    obj = part(build(), "background_%s" % code)
    report.append((obj.name, triangles(obj), BACKGROUND_BUDGET))

over = [r for r in report if r[1] > r[2]]
for name, count, budget in report:
    print("%-22s %5d / %d%s" % (name, count, budget, "  TROPPI" if count > budget else ""))
if over:
    raise RuntimeError("Fuori budget: " + ", ".join(r[0] for r in over))

pipeline.export(
    pipeline.path("assets", "models", "set_parts.glb"),
    pipeline.path("blender", "models", "set_parts.blend"),
)
