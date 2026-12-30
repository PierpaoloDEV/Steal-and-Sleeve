"""I macchinari del retrobottega (SPEC §6.1, §6.3, §12.6): nastri, scrivania, smistatori, bracci, linea
automatica… più le frecce per terra. Una funzione per modello, col nome del `.glb` e dell'id nei dati.

Qui il davanti, da dove esce la merce, è +Y, che in Godot è −Z; l'origine è a terra al centro
dell'ingombro (celle da 1,5 m). Il linguaggio è lo stesso per tutti:
- dove si **entra** c'è una bocca (`mouth`) con la tendina di strisce verdi;
- da dove si **esce** c'è uno scivolo (`chute`) d'acciaio col labbro arancione;
- la scrivania, che prende e dà da ogni lato, ha bocche con le strisce scure.
Bocche e scivoli stanno dentro l'ingombro: il vuoto fino al nastro lo colma il nastro, che si allunga (`_joints`).
Quello che si muove è un oggetto a parte con l'origine sul perno (`part`): lo muovono i
`MachineMotion` delle scene in `scenes/home/visual/machines/`.
Lancio: blender -b -P blender/models/machines.py [-- splitter merger]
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

CELL = 1.5
MACHINES = ["loading_bay", "unpacker_desk", "card_box", "splitter", "merger", "rarity_sorter", "collector",
            "programmable_sorter", "duplicator", "vehicle_belt", "display_feeder", "shipping_hub", "robot_arm",
            "unpacking_line"]
BUDGET = dict({name: 4000 for name in MACHINES}, belt=1800, fast_belt=2000, express_belt=2200,
              floor_arrow_in=20, floor_arrow_out=20)

FRONT, RIGHT, BACK, LEFT = range(4)
CREAM, DARK, STEEL, YELLOW = "paint_cream", "plastic_dark", "paint_steel", "plastic_glossy_yellow"


# --- pezzi comuni -----------------------------------------------------------------------------

def turned(objs, side):
    """Gira i pezzi disegnati per il davanti verso il lato `side` (come `MachineView.SIDES`)."""
    for obj in objs:
        pipeline._place(obj, (0, 0, 0), (0, 0, -90 * side))
    return objs


def part(objs, name, at=(0, 0, 0), parent=None):
    """Una parte che si muove: i pezzi sono disegnati attorno al perno, che va in `at`."""
    obj = pipeline.join(objs, name, parent)
    obj.location = at
    return obj


def flat(points, z0, z1, mat):
    """Sagoma sdraiata, punti (x, y), spessa da z0 a z1."""
    return kit._extrude([[(x, y, z) for x, y in points] for z in (z0, z1)], mat)


def frustum(low, high, z0, z1, mat, center=(0, 0), wall=0.05):
    """Tramoggia aperta sopra: `low` e `high` sono (larghezza, profondità) sotto e sopra."""
    bm = bmesh.new()
    cx, cy = center

    def ring(size, z, inset=0.0):
        x, y = size[0] / 2 - inset, size[1] / 2 - inset
        return [bm.verts.new((cx + sx * x, cy + sy * y, z)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]

    rings = [ring(low, z0), ring(high, z1), ring(high, z1, wall), ring(low, z0, wall)]
    for a, b in zip(rings, rings[1:] + rings[:1]):
        for i in range(4):
            j = (i + 1) % 4
            bm.faces.new((a[i], a[j], b[j], b[i]))
    return kit._mesh(bm, mat)


def mouth(reach, side, lane=0.0, w=0.84, h=0.28, strips="plastic_green"):
    """La bocca d'ingresso sulla faccia a `reach` dal centro, `lane` metri di lato."""
    top = h + 0.1
    objs = [
        rbox((0.09, 0.15, top), (lane - w / 2, reach, top / 2 + 0.01), 0.02, CREAM, segments=1),
        rbox((0.09, 0.15, top), (lane + w / 2, reach, top / 2 + 0.01), 0.02, CREAM, segments=1),
        rbox((w + 0.09, 0.19, 0.09), (lane, reach + 0.01, top - 0.02), 0.025, CREAM, segments=1),
        kit.pane(lane, 0.04, w - 0.08, h - 0.02, 0, DARK),
    ]
    pipeline._place(objs[-1], (2 * lane, reach + 0.012, 0), (0, 0, 180))
    count = 5
    step = (w - 0.1) / count
    for i in range(count):
        x = lane + (i - (count - 1) / 2) * step
        low = 0.15 + 0.018 * (i % 2)  # sopra le sponde e le bustine dei nastri che entrano (`_joints`)
        objs.append(rbox((step * 0.82, 0.014, h - low + 0.03), (x, reach + 0.045, (h + 0.03 + low) / 2), 0, strips,
                         rot=(4 if i % 2 else 1, 0, 0)))
    return turned(objs, side)


def chute(reach, side, lane=0.0, w=0.8, edge=0.0, high=0.3):
    """Lo scivolo d'uscita, dalla faccia a `reach` fin quasi al bordo dell'ingombro (`edge`)."""
    end = edge - 0.012
    objs = [
        kit.pane(lane, 0.06, w - 0.02, high + 0.06, 0, DARK),
        # la tettoia sopra la fessura
        rbox((w + 0.12, 0.13, 0.07), (lane, reach + 0.03, high + 0.14), 0.02, CREAM, segments=1),
        kit.side_plate([(reach - 0.03, high - 0.04), (reach - 0.03, high), (end, 0.115), (end, 0.055)],
                       lane - w / 2, lane + w / 2, STEEL),
        rbox((w + 0.08, 0.05, 0.075), (lane, end - 0.02, 0.085), 0.018, "plastic_orange", segments=1),
    ]
    pipeline._place(objs[0], (2 * lane, reach + 0.012, 0), (0, 0, 180))
    for s in (-1, 1):
        x = lane + s * (w / 2 + 0.02)
        objs.append(kit.side_plate([(reach - 0.02, 0.02), (reach - 0.02, high + 0.11), (reach + 0.05, high + 0.11),
                                    (end, 0.19), (end, 0.02)], x - 0.028, x + 0.028, CREAM))
    return turned(objs, side)


def lanes(count):
    return [(i - (count - 1) / 2) * CELL for i in range(count)]


def body(w, d, z1, mat, z0=0.05, bevel=0.05, y=0.0):
    """Zoccolo scuro e cassone del colore del macchinario."""
    return [rbox((w - 0.06, d - 0.06, 0.08), (0, y, 0.04), 0.015, DARK, segments=1),
            rbox((w, d, z1 - z0), (0, y, (z0 + z1) / 2), bevel, mat, segments=2)]


def hazard(x0, x1, y, z0, z1, thick=0.012, n=6):
    """Strisce oblique da cantiere su una faccia che guarda +Y."""
    objs = [kit.plate([(x0, z0), (x1, z0), (x1, z1), (x0, z1)], y, y + thick, DARK)]
    step = (x1 - x0) / n
    lean = min(step * 0.5, z1 - z0)
    for i in range(n):
        a = x0 + i * step
        objs.append(kit.plate([(a, z0), (a + step * 0.5, z0), (a + step * 0.5 + lean * 0.9, z1), (a + lean * 0.9, z1)]
                              if i < n - 1 else [(a, z0), (a + step * 0.5, z0), (x1, z1), (a + lean * 0.9, z1)],
                              y + thick, y + thick + 0.004, YELLOW))
    return objs


def arrow_points(length, width, shaft):
    """Freccia piena verso +Y, centrata."""
    a, b = length / 2, width / 2
    neck = a - b * 1.1
    return [(-shaft / 2, -a), (shaft / 2, -a), (shaft / 2, neck), (b, neck), (0, a), (-b, neck), (-shaft / 2, neck)]


def screen(x, y, z, w, h, side=FRONT, tilt=0):
    """Schermo acceso con la cornice scura; guarda +Y, poi si gira."""
    frame = rbox((w + 0.08, 0.05, h + 0.08), (0, 0, 0), 0.02, DARK, segments=1)
    glass = rbox((w, 0.012, h), (0, 0.027, 0), 0, "emissive_screen")
    obj = pipeline.join([frame, glass], "screen")
    pipeline._place(obj, (0, 0, 0), (tilt, 0, 0))
    pipeline._place(obj, (0, 0, 0), (0, 0, -90 * side))
    pipeline._place(obj, (x, y, z))
    return obj


def roller(length, r, mat=STEEL, band=YELLOW, sides=8):
    """Rullo lungo X centrato sul perno, con due fasce sfaccettate che fanno vedere che gira."""
    objs = [kit.rod((-length / 2, 0, 0), (length / 2, 0, 0), r, mat, sides)]
    for s in (-1, 1):
        objs.append(rbox((0.05, r * 1.75, r * 1.75), (s * length * 0.36, 0, 0), 0, band))
    return objs


def card(w, h, color, center, rot=(0, 0, 0)):
    """Una cartina in piedi che si vede da tutti e due i lati."""
    objs = [rbox((w, 0.014, h), (0, 0, 0), 0, "paper_cream"),
            rbox((w * 0.78, 0.02, h * 0.5), (0, 0, h * 0.13), 0, color)]
    obj = pipeline.join(objs, "card")
    pipeline._place(obj, center, rot)
    return obj


def lathe(*args, **kwargs):
    """Solido di rotazione coi bordi netti: `pipeline.lathe` liscia anche le facce piatte."""
    return sharp(pipeline.lathe(*args, **kwargs))


def disc(r, z0, z1, mat, sides=20, bevel=0.012):
    return lathe([(r, z0), (r, z1 - bevel), (r - bevel, z1)], (0, 0, 0), mat, sides)


def sharp(obj, angle=35):
    pipeline._activate(obj)
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(angle))
    return obj


# --- nastri -----------------------------------------------------------------------------------

# Il nastro è largo 0,73 m, sponde comprese: passa giusto fra i montanti delle bocche (0,75 m, `mouth`) e sotto
# le loro strisce.
BAND = 0.29  # metà della gomma (0,58 m, come WIDTH in belt_band.gdshader)
RAIL = (0.29, 0.365)
RAIL_TOP = 0.13
CAP = 0.014  # metà del filo sulle sponde
STEPS = 9
CURVE = 10.0


def _sweep(profile, path, mat, smooth=True):
    """Trascina `profile`, punti (scarto di lato, quota), lungo `path`, coppie (punto, normale)."""
    bm = bmesh.new()
    rings = [[bm.verts.new((p[0] + n[0] * off, p[1] + n[1] * off, z)) for off, z in profile] for p, n in path]
    count = len(profile)
    for a, b in zip(rings, rings[1:]):
        for i in range(count):
            j = (i + 1) % count
            bm.faces.new((a[i], a[j], b[j], b[i]))
    bm.faces.new(rings[0])
    bm.faces.new(rings[-1])
    obj = kit._mesh(bm, mat)
    return sharp(obj, 30) if smooth else obj


def _belt_path(bend):
    """Il percorso della merce in una cella, con la normale verso destra: dritto, o la curva di chi
    entra da sinistra (attorno all'angolo davanti a sinistra)."""
    half = CELL / 2
    if not bend:
        return [((0, -half), (1, 0)), ((0, half), (1, 0))]
    out = []
    for i in range(STEPS + 1):
        a = -math.pi / 2 + math.pi / 2 * i / STEPS
        n = (math.cos(a), math.sin(a))
        out.append(((-half + n[0] * half, half + n[1] * half), n))
    return out


def _band(path, mat):
    """La gomma: UV u di traverso e v lungo il percorso (Godot la legge capovolta). Nelle curve u vale CURVE
    (il doppio se gira da destra): lì lo shader ricava tutto dalla posizione, perché le UV si spezzerebbero."""
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    rows = [[bm.verts.new((p[0] + n[0] * o, p[1] + n[1] * o, 0.1)) for o in (-BAND, BAND)] for p, n in path]
    last = len(path) - 1
    for i in range(last):
        face = bm.faces.new((rows[i][0], rows[i][1], rows[i + 1][1], rows[i + 1][0]))
        for loop, (u, v) in zip(face.loops, ((0, i), (1, i), (1, i + 1), (0, i + 1))):
            loop[uv].uv = (u if last == 1 else CURVE, 1 - v / last)
    mesh = bpy.data.meshes.new("band")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("band", mesh)
    bpy.context.collection.objects.link(obj)
    mesh.materials.append(pipeline.material(mat))
    return obj


def _frame(path, paint, cap):
    """Il fondo e le due sponde lungo `path`, col filo di `cap`."""
    a, b = RAIL
    rail = [(a, 0.0), (a, RAIL_TOP - 0.012), (a + 0.012, RAIL_TOP), (b - 0.016, RAIL_TOP), (b, RAIL_TOP - 0.018), (b, 0.0)]
    objs = [_sweep([(-BAND, 0.012), (-BAND, 0.092), (BAND, 0.092), (BAND, 0.012)], path, DARK, False),
            _sweep(rail, path, paint), _sweep([(-o, z) for o, z in rail], path, paint)]
    low, high = RAIL_TOP - 0.004, RAIL_TOP + 0.006
    for mid in (-(a + b) / 2, (a + b) / 2):
        objs.append(_sweep([(mid - CAP, low), (mid - CAP, high), (mid + CAP, high), (mid + CAP, low)], path, cap, False))
    return objs


def _belt(name, tier):
    """Un nastro: `tier` 1 normale, 2 veloce, 3 express. I bulloni sulle sponde sono tanti quante le
    frecce, e l'express ha anche il filo luminoso. Nei dritti stanno verso il davanti: in mezzo passa chi si
    immette di fianco (`Side`)."""
    paint = "paint_machine_" + name
    cap = "emissive_cold" if tier == 3 else STEEL
    mid = sum(RAIL) / 2
    for shape in ("Straight", "FromLeft", "FromRight"):
        path = _belt_path(shape != "Straight")
        objs = _frame(path, paint, cap) + [_band(path, name + "_band")]
        for i in range(tier):
            along = (0.885 if len(path) == 2 else 0.5) + (i - (tier - 1) / 2) * (0.085 if len(path) == 2 else 0.1)
            if len(path) == 2:
                p, n = (0, -CELL / 2 + CELL * along), (1, 0)
            else:
                t = -math.pi / 2 + math.pi / 2 * along
                n = (math.cos(t), math.sin(t))
                p = (-CELL / 2 + n[0] * CELL / 2, CELL / 2 + n[1] * CELL / 2)
            for s in ((-1, 1) if len(path) == 2 else (1,)):
                at = (p[0] + n[0] * s * mid, p[1] + n[1] * s * mid, 0)
                objs.append(lathe([(0.036, RAIL_TOP - 0.002), (0.036, RAIL_TOP + 0.022), (0.024, RAIL_TOP + 0.032)], at, YELLOW, 6))
        belt = pipeline.join(objs, shape)
        if shape == "FromRight":
            belt.scale.x = -1
            pipeline._activate(belt)
            bpy.ops.object.transform_apply(scale=True)
            # Specchiare può rovesciare le facce o no, secondo la versione di Blender: la gomma guarda in su.
            band = belt.data.materials.find(name + "_band")
            if next(p for p in belt.data.polygons if p.material_index == band).normal.z < 0:
                belt.data.flip_normals()
            for loop in belt.data.uv_layers[0].data:
                if loop.uv.x > CURVE / 2:
                    loop.uv.x = CURVE * 2
    _joints(name, paint, cap)


TONGUE = 0.34  # fin dove arriva la linguetta oltre il bordo: la faccia più lontana è a 0,28 m
HUMP = 0.055  # di quanto sale chi si immette di fianco, per scavalcare la sponda


def _joints(name, paint, cap):
    """I pezzi in più di un nastro che tocca qualcosa, tutti larghi come lui: `Into` davanti, dentro una bocca;
    `OutOf` dietro, da una bocca (la scrivania); `Slide` dietro, il filo che tocca il labbro di uno scivolo;
    `Side` dietro, il tratto di chi si immette di fianco in un nastro dritto e ne scavalca la sponda. Li
    accende e li gira `MachineView`."""
    half = CELL / 2
    for joint, y0, y1 in (("Into", half, half + TONGUE), ("OutOf", -half - TONGUE, -half),
                          ("Slide", -half - 0.006, -half)):
        path = [((0, y0), (1, 0)), ((0, y1), (1, 0))]
        pipeline.join(_frame(path, paint, cap) + [_rubber([(y0, 0.1), (y1, 0.1)], name + "_band")], joint)
    a, b = RAIL
    up, top, over = 0.43, 0.28, RAIL_TOP + 0.008
    objs = [kit.side_plate([(-half, 0.012), (-half, 0.092), (-up, 0.092 + HUMP), (-top, 0.092 + HUMP), (-top, over),
                            (-b - 0.005, over), (-b - 0.005, 0.012)], -BAND, BAND, DARK),
            _rubber([(-half, 0.1), (-up, 0.1 + HUMP), (-top, 0.1 + HUMP)], name + "_band")]
    high = RAIL_TOP + HUMP
    for s in (-1, 1):
        x0, x1 = sorted((s * a, s * b))
        mid = (x0 + x1) / 2
        objs += [kit.side_plate([(-half, 0.0), (-half, RAIL_TOP), (-up, high), (-top, high), (-top, over),
                                 (-b - 0.005, over), (-b - 0.005, 0.0)], x0, x1, paint),
                 kit.side_plate([(-half, RAIL_TOP - 0.004), (-half, RAIL_TOP + 0.006), (-up, high + 0.006),
                                 (-top, high + 0.006), (-top, high - 0.004), (-up, high - 0.004)],
                                mid - CAP, mid + CAP, cap)]
    pipeline.join(objs, "Side")


def _rubber(rows, mat):
    """La gomma dritta fuori dalla cella, a righe (y, quota): continua le UV della cella, così le frecce
    scorrono senza salti."""
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    verts = [[bm.verts.new((x, y, z)) for x in (-BAND, BAND)] for y, z in rows]
    for a, b in zip(verts, verts[1:]):
        face = bm.faces.new((a[0], a[1], b[1], b[0]))
        for loop in face.loops:
            x, y, _ = loop.vert.co
            loop[uv].uv = (0.5 + x / (2 * BAND), 0.5 - y / CELL)
    mesh = bpy.data.meshes.new("band")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("band", mesh)
    bpy.context.collection.objects.link(obj)
    mesh.materials.append(pipeline.material(mat))
    return obj


def belt():
    _belt("belt", 1)


def fast_belt():
    _belt("fast_belt", 2)


def express_belt():
    _belt("express_belt", 3)


def floor_arrow_out():
    """Freccia piena per terra: da qui esce la merce."""
    bm = bmesh.new()
    bm.faces.new([bm.verts.new((x, y, 0)) for x, y in arrow_points(0.5, 0.46, 0.17)])
    pipeline.join([kit._mesh(bm, "marking_out")], "Arrow")


def floor_arrow_in():
    """V vuota per terra: da qui entra la merce."""
    bm = bmesh.new()
    pts = [(-0.23, -0.1), (0, 0.18), (0.23, -0.1), (0.23, -0.22), (0, 0.06), (-0.23, -0.22)]
    v = [bm.verts.new((x, y, 0)) for x, y in pts]
    bm.faces.new((v[0], v[5], v[4], v[1]))
    bm.faces.new((v[1], v[4], v[3], v[2]))
    pipeline.join([kit._mesh(bm, "marking_in")], "Arrow")


# --- macchinari -------------------------------------------------------------------------------

def loading_bay():
    """Baia di carico: una tramoggia piena di bustine che scende su una rampa di rulli."""
    paint = "paint_machine_loading_bay"
    objs = body(1.0, 2.44, 0.3, paint)
    objs += [frustum((0.86, 0.9), (1.36, 1.36), 0.52, 1.0, paint, (0, -0.72)),
             rbox((0.92, 0.96, 0.3), (0, -0.72, 0.42), 0.03, CREAM, segments=1)]
    # il bordo grosso della tramoggia
    for x, y, w, d in ((0, -1.4, 1.44, 0.1), (0, -0.04, 1.44, 0.1), (-0.68, -0.72, 0.1, 1.4), (0.68, -0.72, 0.1, 1.4)):
        objs.append(rbox((w, d, 0.09), (x, y, 1.0), 0.025, YELLOW, segments=1))
    # le bustine che spuntano
    objs.append(rbox((1.2, 1.2, 0.04), (0, -0.72, 0.9), 0, DARK))
    colors = kit.PACKS
    for i in range(12):
        x, y = -0.42 + (i % 4) * 0.28, -1.08 + (i // 4) * 0.35
        objs.append(rbox((0.24, 0.05, 0.36), (x, y, 0.98 + 0.03 * (i * 5 % 3)), 0.012, colors[i * 5 % len(colors)],
                         segments=1, rot=(18 - 9 * (i % 4), 14 * ((i % 3) - 1), 25 * ((i * 7 % 5) - 2))))
    # sponde della rampa, dalla tramoggia allo scivolo
    for s in (-1, 1):
        objs.append(kit.side_plate([(-0.24, 0.28), (-0.24, 0.66), (0.0, 0.66), (1.2, 0.42), (1.2, 0.28)],
                                   s * 0.5 - 0.035, s * 0.5 + 0.035, paint))
    objs.append(kit.side_plate([(-0.24, 0.28), (-0.24, 0.45), (1.2, 0.28)], -0.46, 0.46, DARK))
    for s in (LEFT, RIGHT):
        objs += turned(hazard(-1.0, 1.0, 0.5, 0.1, 0.22, n=8), s)
    objs += chute(1.22, FRONT, edge=1.5)
    pipeline.join(objs, "Body")
    for i in range(4):
        y = 0.18 + i * 0.28
        part(roller(0.9, 0.055), "Roller%d" % i, (0, y, 0.51 - (y + 0.24) * 0.118))
    part([rbox((0.78, 0.03, 0.2), (0, 0, -0.1), 0.01, "plastic_red", segments=1),
          kit.rod((-0.42, 0, 0), (0.42, 0, 0), 0.022, STEEL, 6)], "Flap", (0, -0.2, 0.7))


def unpacker_desk():
    """Scrivania: un banco tutto attorno allo sbustatore, uguale da ogni lato."""
    paint = "paint_machine_unpacker_desk"
    objs = []
    out, deep, inner = 1.24, 0.5, 0.74
    for side in range(4):
        long = out * 2 if side % 2 == 0 else inner * 2
        objs += turned([rbox((long, deep, 0.64), (0, out - deep / 2, 0.37), 0.03, paint, segments=1),
                        rbox((long - 0.04, deep - 0.1, 0.07), (0, out - deep / 2, 0.035), 0, DARK),
                        rbox((long + (0.14 if side % 2 == 0 else 0), deep + 0.1, 0.08), (0, out - deep / 2, 0.735),
                             0.022, "wood_light", segments=2)], side)
        for lane in lanes(2):
            objs += mouth(out, side, lane, strips="rubber_dark")
    # davanti il tappetino da lavoro, il taglierino e la lampada
    objs += [rbox((0.95, 0.44, 0.014), (0, 0.99, 0.782), 0.005, "plastic_green", segments=1),
             rbox((0.05, 0.2, 0.035), (0.36, 0.98, 0.805), 0.01, YELLOW, segments=1, rot=(0, 0, -28)),
             rbox((0.03, 0.08, 0.012), (0.425, 1.1, 0.8), 0, STEEL, rot=(0, 0, -28))]
    lamp = [lathe([(0.12, 0.775), (0.12, 0.8), (0.05, 0.82)], (0.86, 0.98, 0), DARK, 12),
            kit.rod((0.86, 0.98, 0.8), (0.95, 0.98, 1.16), 0.02, STEEL, 6),
            kit.rod((0.95, 0.98, 1.16), (0.64, 0.98, 1.3), 0.02, STEEL, 6)]
    shade = lathe([(0.05, 0.1), (0.08, 0.08), (0.16, -0.05), (0.14, -0.05)], (0, 0, 0), "plastic_red", 14)
    bulb = pipeline.ball((0.075, 0.075, 0.05), (0, 0, -0.03), "emissive_warm", 10, 6)
    head = pipeline.join([shade, bulb], "lamp")
    pipeline._place(head, (0.6, 0.98, 1.27), (0, 18, 0))
    objs += lamp + [head]
    # a sinistra la pila di bustine da aprire, dietro le cartacce e la tazza
    for i, color in enumerate(("plastic_blue", "plastic_red", "plastic_leaf", "plastic_purple")):
        objs.append(rbox((0.22, 0.3, 0.032), (-0.92, 0.25 + 0.01 * i, 0.792 + i * 0.033), 0.01, color, segments=1,
                         rot=(0, 0, 9 * ((i * 3 % 4) - 1.5))))
    for i, (x, y, color) in enumerate(((-0.35, -1.0, "plastic_red"), (-0.1, -0.92, "plastic_blue"),
                                       (-0.2, -1.12, "plastic_glossy_yellow"))):
        objs.append(rbox((0.17, 0.09, 0.05), (x, y, 0.8), 0.018, color, segments=1, rot=(10, 14 * (i - 1), 40 * i)))
    mug = lathe([(0.055, 0.775), (0.06, 0.9), (0.048, 0.9), (0.045, 0.85)], (0.96, -0.3, 0), "plastic_red", 12)
    objs += [mug, kit.hoop((1.03, -0.3, 0.84), 0.035, 0.011, "plastic_red", (90, 0, 0), 8)]
    # il cestino delle carte pronte
    objs += [frustum((0.36, 0.46), (0.42, 0.52), 0.775, 0.87, CREAM, (0.97, 0.2), 0.02)]
    pipeline.join(objs, "Body")


def card_box():
    """Cassetta delle carte: schedario aperto sopra, coi divisori che spuntano e quattro bocche."""
    paint = "paint_machine_card_box"
    objs = body(1.12, 1.12, 0.3, paint)
    objs.append(frustum((1.12, 1.12), (1.12, 1.12), 0.28, 0.47, paint, wall=0.07))
    objs.append(frustum((0.46, 0.46), (1.02, 1.02), 0.315, 0.44, CREAM, wall=0.01))
    objs.append(rbox((0.46, 0.46, 0.02), (0, 0, 0.32), 0, "wood_dark"))
    for x, y, w, d in ((0, -0.545, 1.2, 0.1), (0, 0.545, 1.2, 0.1), (-0.545, 0, 0.1, 1.0), (0.545, 0, 0.1, 1.0)):
        objs.append(rbox((w, d, 0.06), (x, y, 0.475), 0.02, CREAM, segments=2))
    for sx in (-1, 1):
        for sy in (-1, 1):
            objs.append(rbox((0.13, 0.13, 0.44), (sx * 0.54, sy * 0.54, 0.24), 0.03, STEEL, segments=1))
    for i, color in enumerate(("plastic_red", "plastic_glossy_yellow", "plastic_leaf")):
        y = -0.44 + i * 0.075
        objs.append(rbox((0.72, 0.02, 0.24), (0, y, 0.5), 0.006, "paper_cream", segments=1, rot=(8, 0, 0)))
        objs.append(rbox((0.2, 0.026, 0.08), (-0.22 + i * 0.22, y - 0.015, 0.655), 0.01, color, segments=1, rot=(8, 0, 0)))
    for side in range(4):
        objs += mouth(0.56, side, h=0.24)
    pipeline.join(objs, "Body")


def _hub(paint, ins, outs):
    """La base di splitter e unione: bassa, con bocche e scivoli."""
    objs = body(1.0, 1.0, 0.36, paint)
    for side in ins:
        objs += mouth(0.5, side, h=0.24)
    for side in outs:
        objs += chute(0.5, side, edge=0.75, high=0.22)
    return objs


def splitter():
    """Splitter: un piatto girevole tondo, con la freccia verso l'uscita di turno."""
    objs = _hub("paint_machine_splitter", [BACK], [FRONT, LEFT, RIGHT])
    objs.append(disc(0.45, 0.35, 0.385, STEEL, 24))
    pipeline.join(objs, "Body")
    part([disc(0.4, 0.0, 0.035, CREAM, 24), flat(arrow_points(0.7, 0.46, 0.16), 0.035, 0.05, YELLOW)],
         "Pointer", (0, 0, 0.385))


def merger():
    """Unione: quattro spalle negli angoli e un imbuto di sponde che porta tutto davanti."""
    paint = "paint_machine_merger"
    objs = _hub(paint, [BACK, LEFT, RIGHT], [FRONT])
    for s in (-1, 1):
        objs.append(rbox((0.24, 0.24, 0.12), (s * 0.36, -0.36, 0.41), 0.035, paint, segments=2))
        # le sponde curve verso l'uscita
        pts = [(s * 0.48, 0.05), (s * 0.48, 0.48), (s * 0.2, 0.48), (s * 0.22, 0.3), (s * 0.32, 0.14)]
        objs.append(flat(pts, 0.35, 0.47, paint))
        objs.append(flat([(x * 0.985, y * 0.985 + 0.004) for x, y in pts], 0.47, 0.485, CREAM))
        objs.append(lathe([(0.07, 0.46), (0.07, 0.485), (0.05, 0.5)], (s * 0.36, -0.36, 0), STEEL, 10))
    arrow = flat(arrow_points(0.42, 0.34, 0.13), 0.355, 0.366, YELLOW)
    pipeline._place(arrow, (0, 0.25, 0))
    objs.append(arrow)
    pipeline.join(objs, "Body")
    # la paletta indica il lato da cui ha preso
    part([disc(0.075, 0.0, 0.22, STEEL, 12), rbox((0.05, 0.26, 0.07), (0, 0.15, 0.18), 0.015, "plastic_red", segments=1),
          pipeline.ball((0.045, 0.045, 0.045), (0, 0.29, 0.185), "plastic_red", 8, 6)], "Pointer", (0, -0.08, 0.36))


def _deck(w, d, z, mat=DARK):
    """Il piano di lavoro incassato in una cornice crema."""
    return [rbox((w, d, 0.05), (0, 0, z), 0.015, CREAM, segments=1),
            rbox((w - 0.16, d - 0.16, 0.05), (0, 0, z + 0.008), 0, mat)]


def _symbol(kind, r, y0, y1, mat):
    """● ▲ ■: i simboli delle tre uscite, in piedi e centrati."""
    if kind == 0:
        pts = [(math.cos(math.tau * i / 18) * r, math.sin(math.tau * i / 18) * r) for i in range(18)]
    elif kind == 1:
        pts = [(-r, -r * 0.85), (r, -r * 0.85), (0, r)]
    else:
        pts = [(-r * 0.85, -r * 0.85), (r * 0.85, -r * 0.85), (r * 0.85, r * 0.85), (-r * 0.85, r * 0.85)]
    return kit.plate(pts, y0, y1, mat)


def rarity_sorter():
    """Smistatore per rarità: un portale con la stella grande; sotto, le stelle della soglia."""
    paint = "paint_machine_rarity_sorter"
    objs = body(2.44, 2.44, 0.52, paint) + _deck(2.1, 2.1, 0.53)
    for lane in lanes(2):
        objs += mouth(1.22, BACK, lane)
        for side in (FRONT, LEFT, RIGHT):
            objs += chute(1.22, side, lane, edge=1.5)
    for s in (-1, 1):
        objs.append(rbox((0.2, 0.3, 0.42), (s * 0.95, -0.5, 0.72), 0.04, paint, segments=1))
        objs.append(rbox((0.26, 0.36, 0.05), (s * 0.95, -0.5, 0.57), 0.015, STEEL, segments=1))
    objs.append(rbox((2.16, 0.34, 0.2), (0, -0.5, 0.94), 0.05, CREAM, segments=2))
    star = kit.star(0, 1.16, 0.27, -0.6, -0.4, "plastic_glossy_yellow")
    objs.append(star)
    objs.append(kit.star(0, 1.16, 0.33, -0.56, -0.44, paint))
    # ai lati vanno le rare, davanti il resto: stelle sulle fiancate, carta semplice davanti
    for side in (LEFT, RIGHT):
        objs += turned([kit.star(0, 0.34, 0.12, 1.22, 1.245, YELLOW)], side)
    objs += turned([kit.plate([(-0.08, 0.23), (0.08, 0.23), (0.08, 0.45), (-0.08, 0.45)], 1.22, 1.24, "paper_cream")], FRONT)
    pipeline.join(objs, "Body")
    for i in range(6):
        x = (i - 2.5) * 0.3
        part([kit.star(0, 0, 0.085, 0.165, 0.185, "emissive_sign"), kit.star(0, 0, 0.085, -0.185, -0.165, "emissive_sign")],
             "Star%d" % i, (x, -0.5, 0.94))
    part([disc(0.16, 0.0, 0.05, STEEL, 14), rbox((0.12, 0.62, 0.07), (0, 0.36, 0.06), 0.025, YELLOW, segments=1),
          flat([(-0.2, 0.6), (0.2, 0.6), (0, 0.86)], 0.03, 0.09, YELLOW)], "Pointer", (0, 0.1, 0.555))


def programmable_sorter():
    """Smistatore programmabile: la torre con lo schermo e gli adesivi, un braccio che posa le carte in
    tre vaschette, ognuna col colore e il simbolo della sua uscita."""
    paint = "paint_machine_programmable_sorter"
    objs = body(2.44, 3.94, 0.52, paint) + _deck(2.14, 3.6, 0.53)
    for lane in lanes(2):
        objs += mouth(1.97, BACK, lane)
        objs += chute(1.97, FRONT, lane, edge=2.25)
    for side in (LEFT, RIGHT):
        for lane in lanes(3):
            objs += chute(1.22, side, lane, edge=1.5)
    # la torre
    objs += [rbox((1.7, 0.72, 0.74), (0, -1.36, 0.88), 0.07, paint, segments=2),
             rbox((1.8, 0.82, 0.08), (0, -1.36, 1.26), 0.03, CREAM, segments=1),
             screen(0, -0.99, 0.97, 1.0, 0.4), screen(0, -1.73, 0.97, 0.7, 0.3, BACK)]
    for i, color in enumerate(("plastic_red", YELLOW, "plastic_leaf")):
        objs.append(lathe([(0.05, 0), (0.05, 0.03), (0.035, 0.042)], (0, 0, 0), color, 10))
        pipeline._place(objs[-1], (0.68, -1.0, 0.82 + i * 0.13), (-90, 0, 0))
    # gli adesivi attaccati sui fianchi della torre
    stickers = [(-0.18, 0.72, "plastic_red", 0), (0.12, 0.8, YELLOW, 2), (-0.08, 1.0, "plastic_leaf", 1),
                (0.2, 1.06, "plastic_sky", 0)]
    for side in (LEFT, RIGHT):
        for along, z, color, kind in stickers:
            white = _symbol(0, 0.105, 0, 0.008, "paper_white")
            mark = _symbol(kind, 0.07, 0.008, 0.014, color)
            sticker = pipeline.join([white, mark], "sticker")
            pipeline._place(sticker, (0, 0, 0), (0, 10 * (kind - 1), 0))
            pipeline._place(sticker, (0, 0, 0), (0, 0, -90 * side))
            pipeline._place(sticker, (0.85 if side == RIGHT else -0.85, -1.36 + along, z))
            objs.append(sticker)
    # le vaschette e i cartelli delle uscite: sinistra ●, destra ▲, davanti ■
    exits = [(LEFT, 0, "plastic_blue", (-0.72, 0.25)), (RIGHT, 1, "plastic_orange", (0.72, 0.25)),
             (FRONT, 2, "plastic_purple", (0, 1.25))]
    for side, kind, color, at in exits:
        objs.append(frustum((0.4, 0.46), (0.5, 0.56), 0.56, 0.7, color, at, 0.035))
        reach = 1.97 if side == FRONT else 1.22
        plate = [rbox((0.44, 0.05, 0.4), (0, reach - 0.06, 0.72), 0.03, color, segments=1),
                 _symbol(kind, 0.13, reach - 0.036, reach - 0.026, "paper_white")]
        back = _symbol(kind, 0.13, reach - 0.094, reach - 0.084, "paper_white")
        for symbol in (plate[1], back):
            pipeline._place(symbol, (0, 0, 0.74))
        objs += turned(plate + [back], side)
    pipeline.join(objs, "Body")
    # il braccio passa sopra i bordi delle vaschette
    part([disc(0.17, 0.0, 0.29, STEEL, 14), rbox((0.14, 0.72, 0.09), (0, 0.32, 0.33), 0.03, CREAM, segments=1),
          kit.rod((0, 0.66, 0.33), (0, 0.66, 0.23), 0.03, STEEL, 8),
          lathe([(0.1, 0.17), (0.05, 0.24)], (0, 0.66, 0), "plastic_red", 12)], "Pointer", (0, 0.25, 0.56))


def collector():
    """Raccoglitore: il grande album aperto sul leggio, con le carte nelle tasche."""
    paint = "paint_machine_collector"
    objs = body(1.0, 2.44, 0.5, paint)
    objs += mouth(1.22, BACK) + chute(1.22, FRONT, edge=1.5)
    objs.append(kit.side_plate([(-0.72, 0.48), (-0.72, 0.6), (0.62, 0.92), (0.72, 0.48)], -0.3, 0.3, "wood_dark"))
    tilt = math.degrees(math.atan2(0.32, 1.34))
    colors = ["plastic_red", "plastic_blue", "plastic_leaf", "plastic_purple", "plastic_orange", "plastic_cyan"]
    book = [rbox((0.12, 1.36, 0.05), (0, 0, 0.03), 0.02, "fabric_burgundy", segments=1)]
    for s in (-1, 1):
        leaf = [rbox((0.6, 1.36, 0.035), (s * 0.31, 0, 0.018), 0.012, "fabric_burgundy", segments=1),
                rbox((0.55, 1.26, 0.06), (s * 0.29, 0, 0.062), 0.015, "paper_cream", segments=1)]
        for i in range(6):
            x, y = s * (0.17 + 0.25 * (i % 2)), -0.4 + 0.4 * (i // 2)
            leaf.append(rbox((0.2, 0.32, 0.008), (x, y, 0.095), 0, "paper_white"))
            if not (s == 1 and i == 5):  # una tasca ancora vuota
                leaf.append(rbox((0.15, 0.16, 0.008), (x, y + 0.04, 0.101), 0, colors[(i * 5 + (s > 0) * 2) % 6]))
        leaf = pipeline.join(leaf, "leaf")
        pipeline._place(leaf, (0, 0, 0), (0, -s * 9, 0))
        book.append(leaf)
    book = pipeline.join(book, "book")
    pipeline._place(book, (0, -0.05, 0.775), (tilt, 0, 0))
    objs.append(book)
    # segnalibro d'oro
    objs.append(rbox((0.08, 0.3, 0.02), (0.1, -0.83, 0.575), 0.005, "paint_gold", segments=1, rot=(tilt + 12, 0, 0)))
    pipeline.join(objs, "Body")
    page = [rbox((0.52, 1.2, 0.012), (0.27, 0, 0), 0, "paper_white"),
            rbox((0.18, 0.28, 0.02), (0.16, 0.3, 0), 0, "plastic_magenta"),
            rbox((0.18, 0.28, 0.02), (0.38, -0.2, 0), 0, "plastic_sky")]
    holder = bpy.data.objects.new("Spine", None)
    bpy.context.collection.objects.link(holder)
    holder.location = (0, -0.07, 0.875)
    holder.rotation_euler = (math.radians(tilt), 0, 0)
    for obj in page:
        pipeline._place(obj, (0, 0, 0), (0, -14, 0))
    part(page, "Page", (0, 0, 0), holder)


def duplicator():
    """Duplicatore: una fotocopiatrice enorme, con la luce che passa sotto il vetro e il coperchio."""
    paint = "paint_machine_duplicator"
    objs = body(2.44, 3.94, 0.56, paint)
    for lane in lanes(2):
        objs += mouth(1.97, BACK, lane)
        objs += chute(1.97, FRONT, lane, edge=2.25)
    for side in (LEFT, RIGHT):
        for lane in lanes(3):
            objs += chute(1.22, side, lane, edge=1.5)
    # il corpo di sopra, con la vasca del vetro
    objs += [rbox((2.1, 3.3, 0.24), (0, -0.05, 0.66), 0.06, "plastic_cream", segments=2),
             rbox((1.72, 2.3, 0.07), (0, -0.4, 0.79), 0.02, paint, segments=1),
             rbox((1.52, 2.1, 0.02), (0, -0.4, 0.822), 0, DARK)]
    # il pannello davanti, inclinato: schermo, tasto verde, tasto rosso
    objs.append(kit.side_plate([(0.86, 0.76), (0.86, 1.02), (1.0, 1.02), (1.5, 0.8), (1.5, 0.76)], -0.95, 0.95, paint))
    slope = math.degrees(math.atan2(0.22, 0.5))
    objs.append(screen(-0.42, 1.25, 0.925, 0.62, 0.26, FRONT, 90 - slope))
    for x, color, r in ((0.2, "plastic_leaf", 0.12), (0.52, "plastic_red", 0.09), (0.76, YELLOW, 0.06)):
        button = lathe([(r, 0), (r, 0.045), (r - 0.02, 0.06)], (0, 0, 0), color, 14)
        pipeline._place(button, (x, 1.25, 0.905), (-slope, 0, 0))
        objs.append(button)
    # la pila dei fogli copiati, dietro ai fianchi del pannello
    for i in range(3):
        objs.append(rbox((0.24, 0.42, 0.02), (0.92, 0.6, 0.8 + i * 0.022), 0, "paper_white", rot=(0, 0, 5 * (i - 1))))
    pipeline.join(objs, "Body")
    part([rbox((1.46, 0.12, 0.018), (0, 0, 0), 0, "emissive_cold"), rbox((1.5, 0.05, 0.03), (0, -0.085, 0), 0, STEEL)],
         "Scanner", (0, -0.4, 0.842))
    # il coperchio, incernierato dietro
    part([rbox((1.76, 2.2, 0.09), (0, 1.1, 0.045), 0.035, "plastic_cream", segments=2),
          rbox((1.5, 1.95, 0.02), (0, 1.1, -0.006), 0, "paper_white"),
          rbox((0.7, 0.09, 0.06), (0, 2.2, 0.04), 0.02, DARK, segments=1),
          kit.rod((-0.8, 0, 0.03), (0.8, 0, 0.03), 0.05, STEEL, 8)], "Lid", (0, -1.52, 0.86))


def _truck(y0, y1, mat, x=0.0, z=0.0, s=1.0):
    """Un camioncino di profilo, da cartello."""
    def at(points):
        return [(x + px * s, z + pz * s) for px, pz in points]
    objs = [kit.plate(at([(-0.3, 0), (0.08, 0), (0.08, 0.26), (-0.3, 0.26)]), y0, y1, mat),
            kit.plate(at([(0.1, 0), (0.3, 0), (0.3, 0.12), (0.22, 0.2), (0.1, 0.2)]), y0, y1, mat)]
    for wx in (-0.18, 0.18):
        pts = [(wx + math.cos(math.tau * i / 10) * 0.065, -0.02 + math.sin(math.tau * i / 10) * 0.065) for i in range(10)]
        objs.append(kit.plate(at(pts), y0 - 0.004, y1 + 0.004, DARK))
    return objs


def vehicle_belt():
    """Nastro al veicolo: una rampa che sale verso il garage, col cartello del camioncino."""
    paint = "paint_machine_vehicle_belt"
    objs = [rbox((0.94, 2.38, 0.08), (0, 0, 0.04), 0.015, DARK, segments=1)]
    objs.append(kit.side_plate([(-1.22, 0.05), (-1.22, 0.36), (-1.0, 0.38), (1.1, 0.68), (1.22, 0.68), (1.22, 0.05)],
                               -0.42, 0.42, DARK))
    for s in (-1, 1):
        objs.append(kit.side_plate([(-1.22, 0.05), (-1.22, 0.42), (-1.0, 0.46), (1.1, 0.78), (1.22, 0.78), (1.22, 0.05)],
                                   s * 0.46 - 0.045, s * 0.46 + 0.045, paint))
        objs.append(kit.side_plate([(-1.22, 0.42), (-1.22, 0.45), (-1.0, 0.49), (1.1, 0.81), (1.22, 0.81), (1.22, 0.78),
                                    (1.1, 0.78), (-1.0, 0.46)], s * 0.46 - 0.05, s * 0.46 + 0.05, YELLOW))
    # la gomma che sale: come quella dei nastri
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    rows = [(-1.2, 0.375, 1.0), (-1.0, 0.395, 0.87), (1.1, 0.695, -0.53)]
    verts = [[bm.verts.new((x, y, z)) for x in (-0.41, 0.41)] for y, z, _ in rows]
    for i in range(2):
        face = bm.faces.new((verts[i][0], verts[i][1], verts[i + 1][1], verts[i + 1][0]))
        for loop, (u, v) in zip(face.loops, ((-0.207, rows[i][2]), (1.207, rows[i][2]), (1.207, rows[i + 1][2]), (-0.207, rows[i + 1][2]))):
            loop[uv].uv = (u, v)
    mesh = bpy.data.meshes.new("band")
    bm.to_mesh(mesh)
    bm.free()
    band = bpy.data.objects.new("band", mesh)
    bpy.context.collection.objects.link(band)
    mesh.materials.append(pipeline.material("belt_band"))
    objs.append(band)
    # il portello in cima e il cartello
    for s in (-1, 1):
        objs.append(rbox((0.1, 0.12, 0.42), (s * 0.44, 1.12, 0.92), 0.025, CREAM, segments=1))
    objs.append(rbox((1.04, 0.14, 0.42), (0, 1.12, 1.0), 0.04, paint, segments=2))
    objs += _truck(1.035, 1.05, "paper_white", 0, 0.92, 1.0) + _truck(1.19, 1.205, "paper_white", 0, 0.92, 1.0)
    for lane in lanes(2):
        for side in (LEFT, RIGHT):
            objs += mouth(0.5, side, lane, h=0.24)
    objs += mouth(1.22, BACK, h=0.24) + mouth(1.22, FRONT, h=0.24)
    pipeline.join(objs, "Body")


def display_feeder():
    """Alimentatore espositori: una vetrinetta da negozio con la tenda a righe e le carte che girano."""
    paint = "paint_machine_display_feeder"
    objs = body(1.0, 2.44, 0.36, paint) + [rbox((1.06, 2.5, 0.05), (0, 0, 0.375), 0.02, CREAM, segments=1)]
    for lane in lanes(2):
        for side in (LEFT, RIGHT):
            objs += mouth(0.5, side, lane, h=0.22)
    objs += mouth(1.22, BACK, h=0.22) + mouth(1.22, FRONT, h=0.22)
    for sx in (-1, 1):
        for sy in (-1, 1):
            objs.append(kit.rod((sx * 0.42, sy * 1.02, 0.39), (sx * 0.42, sy * 1.02, 0.98), 0.03, "paint_gold", 8))
    # la tenda a due falde, a righe larghe
    n, y0, step = 8, -1.24, 2.48 / 8
    for i in range(n):
        a, b = y0 + i * step, y0 + (i + 1) * step
        mat = paint if i % 2 == 0 else CREAM
        objs.append(kit.plate([(-0.66, 0.84), (-0.66, 0.94), (0, 1.16), (0.66, 0.94), (0.66, 0.84), (0.6, 0.92), (0, 1.12),
                               (-0.6, 0.92)], a, b, mat))
    objs.append(rbox((0.1, 2.52, 0.07), (0, 0, 1.16), 0.02, "paint_gold", segments=1))
    pipeline.join(objs, "Body")
    for i, y in enumerate((-0.55, 0.55)):
        spin = [disc(0.3, 0.0, 0.04, "paint_gold", 16), kit.rod((0, 0, 0.02), (0, 0, 0.6), 0.02, STEEL, 6)]
        for k, color in enumerate(("plastic_red", "plastic_blue", YELLOW)):
            holder = card(0.24, 0.34, ("plastic_red", "plastic_blue", "plastic_purple", "plastic_leaf", YELLOW,
                                       "plastic_cyan")[k + 3 * i], (0, 0, 0))
            pipeline._place(holder, (0, 0.17, 0.26), (8, 0, 0))
            pipeline._place(holder, (0, 0, 0), (0, 0, 120 * k))
            spin.append(holder)
        part(spin, "Carousel%d" % i, (0, y, 0.4))


def shipping_hub():
    """Centralina di spedizione: l'armadietto con lo schermo, la parabola che gira e la spia."""
    paint = "paint_machine_shipping_hub"
    objs = body(0.96, 0.8, 0.86, paint, bevel=0.07)
    objs += [rbox((1.04, 0.88, 0.07), (0, 0, 0.88), 0.03, CREAM, segments=1), screen(0, 0.41, 0.62, 0.6, 0.28),
             screen(0, -0.41, 0.62, 0.6, 0.28, BACK)]
    for side in (FRONT, BACK):
        keys = []
        for i, color in enumerate(("plastic_leaf", YELLOW, "plastic_orange", "plastic_red")):
            keys.append(rbox((0.1, 0.03, 0.07), ((i - 1.5) * 0.15, 0.405, 0.34), 0.01, color, segments=1))
        objs += turned(keys, side)
    for side in (LEFT, RIGHT):
        objs += turned(_truck(0.48, 0.495, "paper_white", 0, 0.42, 0.9), side)
    # il pacco pronto da spedire, appoggiato sopra
    objs += [rbox((0.34, 0.3, 0.22), (-0.28, -0.12, 1.025), 0.015, "wood_light", segments=1, rot=(0, 0, 12)),
             rbox((0.07, 0.31, 0.226), (-0.28, -0.12, 1.025), 0, YELLOW, rot=(0, 0, 12)),
             kit.rod((0.2, 0.0, 0.9), (0.2, 0.0, 1.16), 0.035, STEEL, 8)]
    pipeline.join(objs, "Body")
    bowl = lathe([(0.03, -0.02), (0.14, 0.02), (0.25, 0.12), (0.27, 0.12), (0.15, 0.0), (0.03, -0.05)],
                          (0, 0, 0), CREAM, 16)
    rod = kit.rod((0, 0, 0), (0, 0, 0.18), 0.014, STEEL, 6)
    tip = pipeline.ball((0.035, 0.035, 0.035), (0, 0, 0.19), "plastic_red", 8, 6)
    dish = pipeline.join([bowl, rod, tip], "dish")
    pipeline._place(dish, (0, 0.03, 0.06), (-58, 0, 0))
    part([dish, disc(0.05, 0, 0.05, DARK, 10)], "Dish", (0.2, 0, 1.15))
    part([disc(0.055, -0.03, 0.0, DARK, 10), pipeline.ball((0.045, 0.045, 0.06), (0, 0, 0.02), "emissive_red", 10, 6)],
         "Beacon", (0.4, 0.3, 0.945))


UPPER, FORE = 0.62, 0.55  # le due ossa del braccio


def _arm(name, at, paint):
    """Un braccio dritto in su: `Turret` gira, `Upper`, `Fore` e `Hand` si piegano in avanti."""
    turret = part([disc(0.27, 0, 0.1, DARK, 18), disc(0.22, 0.09, 0.2, paint, 18),
                   rbox((0.1, 0.24, 0.26), (-0.13, 0, 0.24), 0.03, paint, segments=1),
                   rbox((0.1, 0.24, 0.26), (0.13, 0, 0.24), 0.03, paint, segments=1),
                   kit.rod((-0.2, 0, 0.27), (0.2, 0, 0.27), 0.075, YELLOW, 10)], "Turret" + name, at)
    upper = part([rbox((0.15, 0.17, UPPER + 0.1), (0, 0, UPPER / 2), 0.05, paint, segments=2),
                  kit.rod((-0.14, 0, UPPER), (0.14, 0, UPPER), 0.085, DARK, 10),
                  kit.rod((0, -0.12, 0.1), (0, -0.1, UPPER - 0.1), 0.028, STEEL, 6)], "Upper" + name, (0, 0, 0.27), turret)
    fore = part([rbox((0.12, 0.13, FORE), (0, 0, FORE / 2), 0.04, CREAM, segments=2),
                 rbox((0.13, 0.14, 0.08), (0, 0, FORE * 0.55), 0.02, YELLOW, segments=1),
                 kit.rod((-0.09, 0, FORE), (0.09, 0, FORE), 0.06, DARK, 8)], "Fore" + name, (0, 0, UPPER), upper)
    hand = [rbox((0.2, 0.1, 0.05), (0, 0, 0.07), 0.015, DARK, segments=1)]
    for s in (-1, 1):
        hand.append(kit.plate([(s * 0.06, 0.08), (s * 0.12, 0.08), (s * 0.13, 0.17), (s * 0.05, 0.24), (s * 0.08, 0.16)],
                              -0.035, 0.035, "plastic_red"))
    part(hand, "Hand" + name, (0, 0, FORE), fore)


def robot_arm():
    """Braccio meccanico: Mk1 ha il braccio in mezzo (A), Mk2 i due ai lati (B, C), Mk3 tutti e tre."""
    paint = "paint_machine_robot_arm"
    objs = body(2.44, 2.44, 0.36, "plastic_dark", bevel=0.05)
    objs += [rbox((2.3, 2.3, 0.06), (0, 0, 0.37), 0.02, CREAM, segments=1),
             rbox((1.9, 0.62, 0.05), (0, 0.72, 0.41), 0.015, STEEL, segments=1),
             rbox((1.9, 0.4, 0.05), (0, -0.92, 0.41), 0.015, STEEL, segments=1)]
    for lane in lanes(2):
        objs += mouth(1.22, BACK, lane, h=0.24) + chute(1.22, FRONT, lane, edge=1.5, high=0.22)
    for side in (LEFT, RIGHT):
        objs += turned(hazard(-1.1, 1.1, 1.215, 0.1, 0.3, n=9), side)
    # la bustina già tagliata sul banco davanti
    objs.append(rbox((0.05, 0.62, 0.02), (0.6, 0.72, 0.44), 0, YELLOW))
    objs.append(rbox((0.05, 0.62, 0.02), (-0.6, 0.72, 0.44), 0, YELLOW))
    pipeline.join(objs, "Body")
    _arm("A", (0, -0.1, 0.4), paint)
    _arm("B", (-0.78, -0.1, 0.4), paint)
    _arm("C", (0.78, -0.1, 0.4), paint)


def unpacking_line():
    """Linea automatica: un tunnel aperto ai lati con rulli, lame e ventose, e tre scivoli davanti."""
    paint = "paint_machine_unpacking_line"
    objs = body(3.94, 6.94, 0.5, paint, bevel=0.06)
    objs += [rbox((3.7, 6.7, 0.05), (0, 0, 0.51), 0.015, DARK, segments=1)]
    for lane in lanes(3):
        objs += chute(3.47, FRONT, lane, edge=3.75)
    # le centine e il tetto
    ys = [-3.1, -1.05, 1.05, 3.1]
    for y in ys:
        for s in (-1, 1):
            objs.append(rbox((0.2, 0.26, 1.24), (s * 1.8, y, 1.12), 0.04, CREAM, segments=1))
    objs += [rbox((3.94, 6.7, 0.2), (0, 0, 1.8), 0.07, paint, segments=2),
             rbox((3.0, 5.9, 0.06), (0, 0, 1.68), 0.02, DARK, segments=1)]
    for s in (-1, 1):
        objs += turned(hazard(-3.2, 3.2, 1.965, 0.14, 0.36, n=14), RIGHT if s > 0 else LEFT)
        objs.append(rbox((0.06, 5.6, 0.05), (s * 1.2, 0, 1.64), 0, "emissive_warm"))
    # sul tetto: tre camini, il lampeggiante e il tubo che pesca dal deposito
    for x, y in ((-1.0, -1.8), (-1.0, -0.9), (-1.0, 0.0)):
        objs.append(lathe([(0.2, 1.88), (0.2, 2.06), (0.26, 2.08), (0.26, 2.14), (0.2, 2.16)], (x, y, 0), STEEL, 12))
    path = [(0.7, 0.6, 1.95), (0.7, -1.4, 1.95), (0.7, -2.7, 1.9), (0.7, -3.28, 1.5), (0.7, -3.32, 0.8), (0.7, -3.3, 0.45)]
    for a, b in zip(path, path[1:]):
        objs.append(kit.rod(a, b, 0.2, "plastic_orange", 10))
    for p in path[1:-1]:
        objs.append(pipeline.ball((0.23, 0.23, 0.23), p, DARK, 10, 6))
    # il quadro di comando sul fianco
    objs += [rbox((0.16, 0.8, 0.86), (1.84, 0, 1.0), 0.04, CREAM, segments=1), screen(1.93, 0, 1.18, 0.5, 0.26, RIGHT),
             rbox((0.04, 0.16, 0.16), (1.935, -0.16, 0.84), 0.02, "plastic_red", segments=1),
             rbox((0.04, 0.16, 0.16), (1.935, 0.16, 0.84), 0.02, "plastic_leaf", segments=1)]
    pipeline.join(objs, "Body")
    for i in range(6):
        part(roller(3.3, 0.07), "Roller%d" % i, (0, -2.75 + i * 1.1, 0.58))
    # due lame a stella che tagliano le bustine
    for i, y in enumerate((-2.0, -0.35)):
        teeth = []
        for k in range(20):
            a = math.tau * k / 20
            r = 0.36 if k % 2 == 0 else 0.28
            teeth.append((math.cos(a) * r, math.sin(a) * r))
        saws = [kit.rod((-1.5, 0, 0), (1.5, 0, 0), 0.04, DARK, 8)]
        for x in (-0.75, 0.75):
            saws.append(kit.side_plate(teeth, x - 0.02, x + 0.02, STEEL))
            saws.append(kit.rod((x - 0.05, 0, 0), (x + 0.05, 0, 0), 0.11, "plastic_red", 8))
        part(saws, "Blade%d" % i, (0, y, 1.12))
        for s in (-1, 1):
            strut = kit.rod((s * 1.42, y, 1.12), (s * 1.42, y, 1.7), 0.05, STEEL, 6)
            strut.name = "strut"
    # le ventose che separano le carte
    cups = [rbox((3.0, 0.2, 0.1), (0, 0, 0), 0.03, YELLOW, segments=1)]
    for x in (-1.1, 0, 1.1):
        cups += [kit.rod((x, 0, 0), (x, 0, -0.18), 0.04, STEEL, 8),
                 lathe([(0.13, -0.3), (0.05, -0.17)], (x, 0, 0), "plastic_red", 12),
                 kit.rod((x, 0, 0), (x, 0, 0.32), 0.05, STEEL, 8)]
    part(cups, "Cups", (0, 1.9, 1.32))
    struts = [o for o in bpy.data.objects if o.name.startswith("strut")]
    pipeline.join([bpy.data.objects["Body"]] + struts, "Body")


BUILDERS = [belt, fast_belt, express_belt, floor_arrow_in, floor_arrow_out] + [globals()[name] for name in MACHINES]

if __name__ == "__main__":
    pipeline.build_all(BUILDERS, BUDGET)
