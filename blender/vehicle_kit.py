"""I pezzi dei veicoli (`models/vehicles.py`, `models/courier_rides.py`): scocche, vetri, ruote, parafanghi,
fari e il carico.

Il davanti è +Y, che in Godot è −Z: la cabina guarda la saracinesca del garage e il carico il varco. L'origine è
a terra. Quello che si muove (ruote, eliche, portelli) è un oggetto a parte con l'origine sul perno: `part`.
"""

import math
import random

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

import pipeline
import shop_kit as kit
from pipeline import rbox

CREAM, DARK, STEEL, GOLD, TYRE = "paint_cream", "plastic_dark", "paint_steel", "paint_gold", "rubber_dark"
GLASS, YELLOW = "window_pane", "plastic_glossy_yellow"
FACING = {"+z": (0, 0, 0), "+y": (-90, 0, 0), "-y": (90, 0, 0), "+x": (0, 90, 0), "-x": (0, -90, 0)}
ON_WHEELS = -0.3  # chi sta a terra non si guarda mai da sotto
LOW = -1  # quanto si può guardare da sotto, per tutto il modello (vedi `hollow`)


# --- montaggio --------------------------------------------------------------------------------

def sharp(obj, angle=35):
    pipeline._activate(obj)
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(angle))
    return obj


def part(objs, name, at=(0, 0, 0), rot=(0, 0, 0), parent=None, low=None):
    """Unisce i pezzi in un oggetto col perno in `at`: i pezzi sono disegnati attorno al perno. Toglie le facce che
    non si vedono da nessuna parte; `low` è quanto si può guardare da sotto (vedi `hollow`). Le normali pesate
    tengono piatte le facce grandi accanto agli smussi."""
    obj = pipeline.join(objs, name, parent)
    hollow(obj, low)
    mod = obj.modifiers.new("normals", "WEIGHTED_NORMAL")
    mod.keep_sharp = True
    pipeline._activate(obj)
    bpy.ops.object.modifier_apply(modifier=mod.name)
    obj.location = at
    obj.rotation_euler = [math.radians(a) for a in rot]
    return obj


def _around(count):
    """Direzioni sparse in modo uniforme sulla sfera."""
    turn = math.pi * (3 - math.sqrt(5))
    out = []
    for i in range(count):
        z = 1 - 2 * (i + 0.5) / count
        r = math.sqrt(1 - z * z)
        out.append(Vector((math.cos(turn * i) * r, math.sin(turn * i) * r, z)))
    return out


def hollow(obj, low=None):
    """Toglie le facce coperte dal resto del pezzo: fondi, tappi e quello che sta dentro alla scocca. `low` è la
    pendenza più bassa da cui si guarda (0 di lato, −1 da sotto): chi sta a terra non si vede mai da sotto."""
    low = LOW if low is None else low
    rng = random.Random(1)
    mesh = obj.data
    clear = {i for i, m in enumerate(mesh.materials) if m.name == "glass"}
    solid = [list(p.vertices) for p in mesh.polygons if p.material_index not in clear]
    tree = BVHTree.FromPolygons([v.co for v in mesh.vertices], solid)
    ways = [d for d in _around(90) if d.z > low]
    bm = bmesh.new()
    bm.from_mesh(mesh)
    hidden = []
    for face in bm.faces:
        n = face.normal
        middle = face.calc_center_median()
        spots = [middle] + [middle.lerp(v.co, 0.97) for v in face.verts]
        for _ in range(min(60, int(face.calc_area() * 250))):
            a, b = rng.choice(face.verts).co, rng.choice(face.verts).co
            spots.append(middle.lerp(a.lerp(b, rng.random()), rng.random()))
        if not any(d.dot(n) > 0.03 and tree.ray_cast(p + n * 0.0015, d)[0] is None for p in spots for d in ways):
            hidden.append(face)
    bmesh.ops.delete(bm, geom=hidden, context="FACES")
    bm.to_mesh(mesh)
    bm.free()


def body(name, size, center):
    """La scatola di collisione: in Godot diventa lo `StaticBody3D` che il garage cerca (`Cab`, `Bed`)."""
    obj = rbox(size, center, 0, DARK)
    obj.name = obj.data.name = name + "-convcolonly"
    return obj


def mirrored(make):
    """I pezzi fatti da `make(lato)` per i due fianchi, lato −1 e +1."""
    return [obj for s in (-1, 1) for obj in _listed(make(s))]


def _listed(objs):
    return objs if isinstance(objs, list) else [objs]


# --- forme ------------------------------------------------------------------------------------

def loft(sections, mat, bands=None, steps=4, angle=35):
    """Scocca lungo Y fatta di rettangoli arrotondati, ognuno (y, mezza larghezza, z sotto, z sopra, raggio).
    `bands` dà un materiale a ogni tratto tra due sezioni. Tornando indietro con sezioni più strette si fa
    l'interno di un cassone aperto."""
    bm = bmesh.new()
    names = [mat] + [m for m in dict.fromkeys(bands or []) if m != mat]
    rings = []
    for y, hw, z0, z1, r in sections:
        r = min(r, hw, (z1 - z0) / 2)
        ring = []
        for turn, (sx, top) in enumerate(((1, True), (-1, True), (-1, False), (1, False))):
            cx, cz = sx * (hw - r), (z1 - r) if top else (z0 + r)
            for i in range(steps):
                a = math.pi / 2 * (turn + i / (steps - 1))
                ring.append(bm.verts.new((cx + math.cos(a) * r, y, cz + math.sin(a) * r)))
        rings.append(ring)
    count = len(rings[0])
    for b, (low, high) in enumerate(zip(rings, rings[1:])):
        for i in range(count):
            j = (i + 1) % count
            bm.faces.new((low[i], low[j], high[j], high[i])).material_index = names.index(bands[b]) if bands else 0
    for ring, name in ((rings[0], bands[0] if bands else mat), (rings[-1], bands[-1] if bands else mat)):
        bm.faces.new(ring).material_index = names.index(name)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    obj = kit._mesh(bm, mat)
    for name in names[1:]:
        obj.data.materials.append(pipeline.material(name))
    return sharp(obj, angle)


class Hull:
    """Scocca disegnata di fianco: `profile` sono i punti (y, z), e la mezza larghezza passa da `wide[0]` alla
    quota `low` a `wide[1]` alla quota `high`. Vetri e pannelli si appoggiano da soli sui fianchi."""

    def __init__(self, profile, wide, low, high, mat, bevel=0.06, segments=2):
        self.wide, self.low, self.high = wide, low, high
        bm = bmesh.new()
        rings = [[bm.verts.new((s * self.half(z), y, z)) for y, z in profile] for s in (-1, 1)]
        for i in range(len(profile)):
            j = (i + 1) % len(profile)
            bm.faces.new((rings[0][i], rings[0][j], rings[1][j], rings[1][i]))
        for ring in rings:
            bm.faces.new(ring)
        self.obj = kit._mesh(bm, mat)
        mod = self.obj.modifiers.new("bevel", "BEVEL")
        mod.width, mod.segments, mod.use_clamp_overlap = bevel, segments, True
        mod.limit_method, mod.angle_limit = "ANGLE", math.radians(28)
        pipeline._activate(self.obj)
        bpy.ops.object.modifier_apply(modifier=mod.name)
        sharp(self.obj)

    def half(self, z):
        t = (z - self.low) / (self.high - self.low)
        return self.wide[0] + (self.wide[1] - self.wide[0]) * t

    def side(self, s, points, mat, thick=0.012, corner=0.05):
        """Pannello sul fianco `s`, punti (y, z)."""
        lean = (self.wide[0] - self.wide[1]) / (self.high - self.low)
        return panel([(s * (self.half(z) - 0.002), y, z) for y, z in rounded(points, corner)], (s, 0, lean), thick, mat)

    def slope(self, a, b, mat, inset=0.07, thick=0.012, corner=0.06, front=True):
        """Vetro sulla faccia tra i punti (y, z) `a` in basso e `b` in alto, davanti o dietro."""
        wa, wb = self.half(a[1]) - inset, self.half(b[1]) - inset
        flat = rounded([(-wa, 0), (wa, 0), (wb, 1), (-wb, 1)], corner, (1, math.dist(a, b)))
        n = (0, b[1] - a[1], a[0] - b[0]) if front else (0, a[1] - b[1], b[0] - a[0])
        return panel([(x, a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) for x, t in flat], n, thick, mat)


def rounded(points, r, scale=(1, 1), steps=2):
    """Il poligono `points` con gli angoli arrotondati di `r`; `scale` porta le due coordinate in metri."""
    if r <= 0:
        return points
    pts = [Vector((p[0] * scale[0], p[1] * scale[1])) for p in points]
    out = []
    for i, p in enumerate(pts):
        a, b = pts[i - 1] - p, pts[(i + 1) % len(pts)] - p
        cut = min(r, a.length * 0.45, b.length * 0.45)
        p0, p1 = p + a.normalized() * cut, p + b.normalized() * cut
        for k in range(steps + 1):
            t = k / steps
            q = p0 * (1 - t) ** 2 + p * 2 * t * (1 - t) + p1 * t ** 2
            out.append((q.x / scale[0], q.y / scale[1]))
    return out


def panel(points, normal, thick, mat):
    """Lastra sottile appoggiata su una faccia: niente retro, che non si vede mai."""
    n = Vector(normal).normalized() * thick
    bm = bmesh.new()
    base = [bm.verts.new(p) for p in points]
    top = [bm.verts.new(Vector(p) + n) for p in points]
    face = bm.faces.new(top)
    face.normal_update()
    if face.normal.dot(n) < 0:
        face.normal_flip()
        order = -1
    else:
        order = 1
    for i in range(len(points)):
        j = (i + 1) % len(points)
        quad = (base[i], base[j], top[j], top[i])
        bm.faces.new(quad if order > 0 else quad[::-1])
    mesh = bpy.data.meshes.new("panel")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("panel", mesh)
    bpy.context.collection.objects.link(obj)
    mesh.materials.append(pipeline.material(mat))
    return obj


def face(points, mat):
    """Una faccia sola, che guarda dalla parte da cui i punti girano in senso antiorario."""
    mesh = bpy.data.meshes.new("face")
    mesh.from_pydata(points, [], [tuple(range(len(points)))])
    obj = bpy.data.objects.new("face", mesh)
    bpy.context.collection.objects.link(obj)
    mesh.materials.append(pipeline.material(mat))
    return obj


def turned(profile, at, mat, facing="+z", sides=12, angle=35):
    """Solido di rotazione, punti (raggio, quota lungo l'asse), che guarda verso `facing`."""
    obj = pipeline.lathe(profile, at, mat, sides, rot=FACING[facing])
    # il profilo può anche scendere (ugelli, campane): fuori resta fuori
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(obj.data)
    bm.free()
    return sharp(obj, angle)


def dome(r, h, at, mat, facing="+z", sides=12, base=0.0):
    """Cupolina: fari, lampeggianti, borchie."""
    return turned([(r, -base), (r, 0), (r * 0.7, h * 0.72)], at, mat, facing, sides, 60)


def tube(points, r, mat, sides=8):
    """Tubo piegato che passa per `points`, con le curve chiuse."""
    pts = [Vector(p) for p in points]
    bm = bmesh.new()
    rings = []
    up = Vector((0, 0, 1))
    for i, p in enumerate(pts):
        way = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        if abs(way.dot(up)) > 0.95:
            up = Vector((1, 0, 0))
        u = way.cross(up).normalized()
        up = u.cross(way).normalized()
        rings.append([bm.verts.new(p + (u * math.cos(a) + up * math.sin(a)) * r)
                      for a in (math.tau * k / sides for k in range(sides))])
    for a, b in zip(rings, rings[1:]):
        for k in range(sides):
            j = (k + 1) % sides
            bm.faces.new((a[k], a[j], b[j], b[k]))
    bm.faces.new(rings[0])
    bm.faces.new(rings[-1])
    return sharp(kit._mesh(bm, mat), 61)


def arch(x, y, z, r, w, mat, start=0, end=180, thick=0.045, steps=8):
    """Parafango: una fascia bombata larga `w` attorno al mozzo (y, z), da `start` a `end` gradi (0 è davanti)."""
    bm = bmesh.new()
    cross = [(-w / 2, 0), (-w / 2, thick * 0.6), (-w / 4, thick), (w / 4, thick), (w / 2, thick * 0.6), (w / 2, 0)]
    rings = []
    for i in range(steps + 1):
        a = math.radians(start + (end - start) * i / steps)
        rings.append([bm.verts.new((x + dx, y + math.cos(a) * (r + dr), z + math.sin(a) * (r + dr)))
                      for dx, dr in cross])
    for a, b in zip(rings, rings[1:]):
        for k in range(len(cross)):
            j = (k + 1) % len(cross)
            bm.faces.new((a[k], a[j], b[j], b[k]))
    bm.faces.new(rings[0])
    bm.faces.new(rings[-1])
    return sharp(kit._mesh(bm, mat), 45)


def well(s, x, y, z, r, floor=0.0):
    """Il passaruota: mezzo disco scuro sul fianco, da cui sporge la ruota."""
    points = [(s * x, y + math.cos(math.pi * i / 10) * r, z + math.sin(math.pi * i / 10) * r) for i in range(11)]
    if floor < z:
        points += [(s * x, y - r, floor), (s * x, y + r, floor)]
    return panel(points, (s, 0, 0), 0.01, DARK)


# --- ruote ------------------------------------------------------------------------------------

def wheel(r, w, rim=STEEL, cap=STEEL, bolts=4, sides=12, disc=0.6):
    """Una ruota attorno all'origine, che guarda verso +X: coprimozzo e bulloni fanno vedere che gira."""
    h = w / 2
    objs = [turned([(r, -h), (r, h - 0.05), (r * 0.9, h), (r * disc, h - 0.025)], (0, 0, 0), TYRE, "+x", sides, 40),
            turned([(r * disc, h - 0.024), (r * disc * 0.82, h - 0.004)], (0, 0, 0), rim, "+x", sides, 25)]
    if cap:
        objs.append(turned([(r * 0.2, h - 0.01), (r * 0.16, h + 0.02)], (0, 0, 0), cap, "+x", 8, 25))
    for i in range(bolts):
        a = math.tau * i / bolts
        y, z = math.cos(a) * r * 0.36, math.sin(a) * r * 0.36
        k = r * 0.075
        objs.append(face([(h + 0.004, y + k, z), (h + 0.004, y, z + k), (h + 0.004, y - k, z), (h + 0.004, y, z - k)], DARK))
    return part(objs, "Wheel")


def wheels(make, spots):
    """Mette `Wheel`, `Wheel2`… nei punti (x, y, z): la stessa mesh, girata sui due fianchi."""
    first = make()
    for i, (x, y, z) in enumerate(spots):
        obj = first if i == 0 else first.copy()
        if i > 0:
            bpy.context.collection.objects.link(obj)
        obj.name = "Wheel" if i == 0 else "Wheel%d" % (i + 1)
        obj.location = (x, y, z)
        obj.rotation_euler = (0, 0, 0 if x > 0 else math.pi)


# --- disegni e luci ---------------------------------------------------------------------------

def lamp(x, y, z, r, glass="glass_glow", ring=STEEL, facing="+y", sides=12, deep=0.05):
    """Faro tondo con la cornice."""
    return [turned([(r * 1.22, -0.06), (r * 1.22, deep * 0.8), (r * 1.08, deep), (r, deep * 0.7)], (x, y, z), ring, facing, sides),
            _shift(dome(r, r * 0.4, (x, y, z), glass, facing, sides), facing, deep * 0.6)]


def _shift(obj, facing, by):
    axis = {"x": 0, "y": 1, "z": 2}[facing[1]]
    offset = [0, 0, 0]
    offset[axis] = by if facing[0] == "+" else -by
    pipeline._place(obj, offset)
    return obj


def cards(s, x, y, z, h, colors=("plastic_red", "plastic_purple", "plastic_blue"), spread=22):
    """Il marchio della ditta sul fianco `s`: un ventaglio di carte con la stella."""
    objs = []
    w = h * 0.68
    count = len(colors)
    for i, color in enumerate(colors):
        a = math.radians((i - (count - 1) / 2) * -spread)
        deep = 0.008 + 0.009 * i

        def spot(u, v):
            u2, v2 = u * math.cos(a) - v * math.sin(a), u * math.sin(a) + v * math.cos(a)
            return s * x, y + u2 * -s, z - h * 0.5 + v2

        def shape(points, d, mat):
            objs.append(panel([spot(u, v) for u, v in points], (s, 0, 0), d, mat))

        shape(rounded([(-w / 2, 0), (w / 2, 0), (w / 2, h), (-w / 2, h)], h * 0.1), deep, "plastic_white")
        k = 0.4
        shape(rounded([(-w * k, h * 0.07), (w * k, h * 0.07), (w * k, h * 0.93), (-w * k, h * 0.93)], h * 0.06),
              deep + 0.004, color)
    points = []
    for i in range(10):
        t = math.pi / 2 + i * math.pi / 5
        r = h * (0.24 if i % 2 == 0 else 0.12)
        points.append(spot(math.cos(t) * r, h * 0.52 + math.sin(t) * r))
    objs.append(panel(points, (s, 0, 0), 0.008 + 0.009 * (count - 1) + 0.01, YELLOW))
    return objs


# --- il carico --------------------------------------------------------------------------------

CARTON, KRAFT, TAPE = 0, 1, 2  # i primi colori di `cargo.tres`; gli altri sono quelli delle confezioni
WRAPS = (3, 4, 5, 6, 7)
COLORS = 8


def _carton(size, at, spin, color, seen, cut=0.025):
    """Uno scatolone col nastro adesivo, o la confezione di un box con l'etichetta. Gli spigoli che si vedono sono
    smussati, il fondo non c'è."""
    w, d, h = (v / 2 for v in size)
    if not seen:
        objs = [(rbox(size, (0, 0, 0), 0, "cargo"), color)]
    else:
        bm = bmesh.new()

        def ring(inset, z):
            a, b, c = w - inset, d - inset, cut
            return [bm.verts.new((x, y, z)) for x, y in ((a, -b + c), (a, b - c), (a - c, b), (-a + c, b), (-a, b - c),
                                                         (-a, -b + c), (-a + c, -b), (a - c, -b))]

        low, high = ring(0, -h), ring(0, h - cut)
        top = [bm.verts.new((x, y, h)) for x, y in ((w - cut, -d + cut), (w - cut, d - cut), (-w + cut, d - cut), (-w + cut, -d + cut))]
        for i in range(8):
            bm.faces.new((low[i], low[(i + 1) % 8], high[(i + 1) % 8], high[i]))
        for i in range(4):
            j = (i + 1) % 4
            bm.faces.new((high[2 * i], high[2 * i + 1], top[j], top[i]))
            bm.faces.new((high[2 * i + 1], high[(2 * i + 2) % 8], top[j]))
        bm.faces.new(top)
        mesh = bpy.data.meshes.new("carton")
        bm.to_mesh(mesh)
        bm.free()
        box = bpy.data.objects.new("carton", mesh)
        bpy.context.collection.objects.link(box)
        mesh.materials.append(pipeline.material("cargo"))
        objs = [(box, color)]
        # nastro sopra e davanti, o la fascia larga della confezione
        band = w * (0.2 if color < 2 else 0.6)
        end = h - cut - (h * 0.7 if color < 2 else h * 1.3)
        lid = [(-band, -d + cut, h + 0.004), (band, -d + cut, h + 0.004), (band, d - cut, h + 0.004), (-band, d - cut, h + 0.004)]
        front = [(-band, -d - 0.004, end), (band, -d - 0.004, end), (band, -d - 0.004, h - cut), (-band, -d - 0.004, h - cut)]
        for flat in (lid, front):
            quad = bpy.data.meshes.new("tape")
            quad.from_pydata(flat, [], [(0, 1, 2, 3)])
            tape = bpy.data.objects.new("tape", quad)
            bpy.context.collection.objects.link(tape)
            quad.materials.append(pipeline.material("cargo"))
            objs.append((tape, TAPE))
    for obj, _ in objs:
        pipeline._place(obj, at, spin)
    return objs


def cargo(cartons):
    """Il carico, un pezzo solo per `Bed/Cargo`. Il codice lo schiaccia in altezza quanto è pieno il veicolo, e lo
    shader `cargo.gdshader` lo rilegge così: gli scatoloni restano interi e compaiono uno alla volta.
    Per questo ogni vertice porta il colore (u) e il turno (v) nella prima UV, la quota dal fondo nella seconda.
    `cartons` sono (misure, centro, rotazione, colore, si vede), nell'ordine in cui compaiono."""
    objs = []
    for i, (size, at, spin, color, seen) in enumerate(cartons):
        for obj, tint in _carton(size, at, spin, color, seen):
            for layer in list(obj.data.uv_layers):
                obj.data.uv_layers.remove(layer)
            uv = obj.data.uv_layers.new(name="UVMap")
            for loop in uv.data:
                loop.uv = ((tint + 0.5) / COLORS, 1 - i / len(cartons))
            obj.data.uv_layers.new(name="Height")
            objs.append(obj)
    obj = pipeline.join(objs, "Cargo")
    low = Vector([min(v.co[k] for v in obj.data.vertices) for k in range(3)])
    high = Vector([max(v.co[k] for v in obj.data.vertices) for k in range(3)])
    middle = (low + high) / 2
    height = obj.data.uv_layers["Height"].data
    for loop in obj.data.loops:
        height[loop.index].uv = (obj.data.vertices[loop.vertex_index].co.z - low.z, 0)
    for v in obj.data.vertices:
        v.co -= middle
    obj.location = middle
    return obj


def stack(half, y0, y1, z, layers, across, along, seed=1, seen_rows=99, wraps=0.45, messy=5, open_top=False):
    """Scatoloni a strati tra `y0` (in fondo, verso la cabina) e `y1` (verso chi carica): `layers` sono le
    altezze degli strati. Solo le ultime `seen_rows` file (e lo strato in
    cima, se il cassone è scoperto) hanno smussi e nastro: le altre
    si vedono poco."""
    rng = random.Random(seed)
    out = []
    for k, tall in enumerate(layers):
        # Gli strati pari e dispari sono sfalsati, come una pila vera.
        cols = across + (k % 2)
        cells = []
        for row in range(along):
            for col in range(cols):
                w, d = 2 * half / cols, (y1 - y0) / along
                x, y = -half + w * (col + 0.5), y0 + d * (row + 0.5)
                seen = row >= along - seen_rows or (k == len(layers) - 1 and open_top)
                color = rng.choice(WRAPS) if rng.random() < wraps else rng.choice((CARTON, KRAFT))
                spin = (0, 0, rng.uniform(-messy, messy))
                high = tall * rng.uniform(0.86, 1.0) if k == len(layers) - 1 else tall - 0.004
                cells.append(((w - 0.045, abs(d) - 0.045, high), (x, y, z + high / 2), spin, color, seen))
        rng.shuffle(cells)
        out += cells
        z += tall
    return cargo(out)


def sack(size, base=(0, 0, 0)):
    """Il sacco del Corriere, coi lacci: la base è l'origine."""
    x, y, z = base
    k = size
    return [turned([(0.10 * k, 0.0), (0.2 * k, 0.03 * k), (0.235 * k, 0.13 * k), (0.2 * k, 0.26 * k), (0.10 * k, 0.36 * k),
                    (0.055 * k, 0.40 * k), (0.11 * k, 0.48 * k), (0.07 * k, 0.485 * k)], (x, y, z), "fabric_cream", "+z", 14, 60),
            turned([(0.068 * k, 0.385 * k), (0.078 * k, 0.40 * k), (0.068 * k, 0.415 * k)], (x, y, z), "plastic_red", "+z", 10, 70)]
