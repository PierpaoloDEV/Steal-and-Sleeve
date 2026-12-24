"""Pezzi leggeri per la strada, le traverse e la Fiera (`models/street.py`, `hardware_store.py`, `comics.py`,
`gallery.py`, `fair.py`).

Un `Batch` raccoglie tanti pezzi in una mesh sola, un materiale per superficie: sono luoghi grandi, fatti di
centinaia di parti, e ogni oggetto in più in Godot è un disegno in più. Ogni pezzo ha lo smusso già dentro
(guida di stile §1). Il fronte è −Y; `at` sposta e gira tutto quello che si aggiunge dopo.
"""

import math
import random

import bmesh
import bpy
from mathutils import Matrix, Vector

import pipeline


def oval(w, h, sides=20, power=2.0, x=0.0, z=0.0):
    """Contorno ovale; con `power` più di 2 diventa un rettangolo dagli angoli tondi (nuvolette)."""
    out = []
    for i in range(sides):
        a = 2 * math.pi * (i + 0.5) / sides
        c, s = math.cos(a), math.sin(a)
        out.append((x + math.copysign(abs(c) ** (2 / power), c) * w / 2,
                    z + math.copysign(abs(s) ** (2 / power), s) * h / 2))
    return out


def burst(w, h, points, deep=0.72, x=0.0, z=0.0, seed=1):
    """Scoppio da fumetto: una stella ovale con le punte un po' irregolari."""
    dice = random.Random(seed)
    out = []
    for i in range(points * 2):
        a = math.pi * i / points + math.pi / 2
        k = dice.uniform(0.92, 1.08) if i % 2 == 0 else deep
        out.append((x + math.cos(a) * w / 2 * k, z + math.sin(a) * h / 2 * k))
    return out


def star(r, x=0.0, z=0.0, inner=0.48, points=5):
    return [(x + math.cos(math.pi / 2 + i * math.pi / points) * (r if i % 2 == 0 else r * inner),
             z + math.sin(math.pi / 2 + i * math.pi / points) * (r if i % 2 == 0 else r * inner))
            for i in range(points * 2)]


def circle(r, sides=12, x=0.0, z=0.0, start=0.0, turn=2 * math.pi):
    full = turn > 2 * math.pi - 1e-6
    return [(x + math.cos(start + turn * i / sides) * r, z + math.sin(start + turn * i / sides) * r)
            for i in range(sides if full else sides + 1)]


def gear(r, teeth, x=0.0, z=0.0, tooth=0.2):
    """Ingranaggio: denti larghi e pochi."""
    out = []
    step = 2 * math.pi / teeth
    for i in range(teeth):
        a = i * step
        for k, da in ((1 - tooth, -0.27), (1.0, -0.17), (1.0, 0.17), (1 - tooth, 0.27)):
            out.append((x + math.cos(a + da * step) * r * k, z + math.sin(a + da * step) * r * k))
    return out


def rect(w, h, x=0.0, z=0.0, cut=0.0):
    """Rettangolo col centro in (x, z), cogli angoli tagliati di `cut`."""
    a, b = w / 2, h / 2
    if cut <= 0:
        return [(x - a, z - b), (x + a, z - b), (x + a, z + b), (x - a, z + b)]
    return [(x - a + cut, z - b), (x + a - cut, z - b), (x + a, z - b + cut), (x + a, z + b - cut),
            (x + a - cut, z + b), (x - a + cut, z + b), (x - a, z + b - cut), (x - a, z - b + cut)]


class Batch:
    def __init__(self):
        self.bm = bmesh.new()
        self.mats = []
        self.closed = []
        self.m = Matrix.Identity(4)

    # --- dove -------------------------------------------------------------------------------

    def at(self, x=0.0, y=0.0, z=0.0, turn=0.0, scale=1.0):
        """Da qui in poi i pezzi sono attorno a (x, y, z), girati di `turn` gradi attorno a Z."""
        self.m = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Scale(scale, 4)
        return self

    def _mat(self, name):
        if name not in self.mats:
            self.mats.append(name)
        return self.mats.index(name)

    def _verts(self, points):
        return [self.bm.verts.new(self.m @ Vector(p)) for p in points]

    def _face(self, verts, mat, closed=True):
        face = self.bm.faces.new(verts)
        face.material_index = mat
        if closed:
            self.closed.append(face)
        return face

    # --- pezzi pieni ------------------------------------------------------------------------

    def box(self, center, size, mat, bevel=0.0, rot=(0, 0, 0), skip=""):
        """Scatola con lo smusso `bevel`; `skip` toglie le facce che non si vedono: `b` sotto, `t` sopra,
        `f` davanti (−Y), `r` dietro."""
        turn = Matrix.Translation(center) @ Matrix.Rotation(math.radians(rot[2]), 4, "Z") \
            @ Matrix.Rotation(math.radians(rot[1]), 4, "Y") @ Matrix.Rotation(math.radians(rot[0]), 4, "X")
        half = [s / 2 for s in size]
        k = self._mat(mat)
        c = min(bevel, min(half) * 0.9)
        gone = {{"b": (2, -1), "t": (2, 1), "f": (1, -1), "r": (1, 1)}[s] for s in skip}
        made = {}

        def vert(signs, axis):
            key = (signs, axis if c > 0 else 0)
            if key not in made:
                p = [signs[i] * (half[i] - (0 if i == axis or c <= 0 else c)) for i in range(3)]
                made[key] = self.bm.verts.new(self.m @ (turn @ Vector(p)))
            return made[key]

        def corner(axis, sign, u, v):
            signs = [0, 0, 0]
            signs[axis] = sign
            signs[(axis + 1) % 3] = u
            signs[(axis + 2) % 3] = v
            return tuple(signs)

        faces = []
        for axis in range(3):
            for sign in (-1, 1):
                if (axis, sign) in gone:
                    continue
                faces.append([vert(corner(axis, sign, u, v), axis) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
        if c > 0:
            for axis in range(3):  # gli spigoli lungo `axis`
                a, b = (axis + 1) % 3, (axis + 2) % 3
                for u in (-1, 1):
                    for v in (-1, 1):
                        ends = [corner(axis, s, u, v) for s in (-1, 1)]
                        faces.append([vert(ends[0], a), vert(ends[1], a), vert(ends[1], b), vert(ends[0], b)])
            for sx in (-1, 1):
                for sy in (-1, 1):
                    for sz in (-1, 1):
                        faces.append([vert((sx, sy, sz), i) for i in range(3)])
        # Con una faccia tolta il guscio è aperto: le normali si danno a mano, verso fuori.
        middle = self.m @ Vector(center)
        for verts in faces:
            face = self._face(verts, k, closed=False)
            face.normal_update()
            if face.normal.dot(face.calc_center_median() - middle) < 0:
                face.normal_flip()

    def prism(self, points, a, b, mat, axis="y", bevel=0.0):
        """Sagoma estrusa: `axis` y (disegnata sul fronte, punti x z), x (di fianco, y z) o z (in pianta, x y).
        `bevel` smussa lo spigolo del capo `a`, quello che si vede."""
        k = self._mat(mat)

        def place(p, d):
            return {"y": (p[0], d, p[1]), "x": (d, p[0], p[1]), "z": (p[0], p[1], d)}[axis]

        rings = [[place(p, b) for p in points]]
        if bevel > 0:
            step = math.copysign(min(bevel, abs(b - a) * 0.8), b - a)
            rings += [[place(p, a + step) for p in points], [place(p, a) for p in _shrink(points, bevel)]]
        else:
            rings.append([place(p, a) for p in points])
        loops = [self._verts(ring) for ring in rings]
        n = len(points)
        for low, high in zip(loops, loops[1:]):
            for i in range(n):
                j = (i + 1) % n
                self._face((low[i], low[j], high[j], high[i]), k)
        self._face(loops[0], k)
        self._face(loops[-1], k)

    def flat(self, points, z, mat):
        """Disegno per terra, visto solo da sopra: punti (x, y)."""
        face = self._face(self._verts([(x, y, z) for x, y in points]), self._mat(mat), closed=False)
        face.normal_update()
        if face.normal.z < 0:
            face.normal_flip()

    def decal(self, points, y, mat):
        """Disegno piatto sul fronte, visto solo da davanti: punti (x, z)."""
        k = self._mat(mat)
        verts = self._verts([(p[0], y, p[1]) for p in points])
        face = self._face(verts, k, closed=False)
        face.normal_update()
        if face.normal.dot(self.m.to_3x3() @ Vector((0, -1, 0))) < 0:
            face.normal_flip()

    def lathe(self, profile, center, mat, sides=10, axis="z", caps=True):
        """Solido di rotazione: (raggio, quota) dal basso in alto, attorno a Z, X o Y."""
        k = self._mat(mat)
        cx, cy, cz = center

        def place(r, a, h):
            u, v = math.cos(a) * r, math.sin(a) * r
            return {"z": (cx + u, cy + v, cz + h), "x": (cx + h, cy + u, cz + v), "y": (cx + u, cy + h, cz + v)}[axis]

        rows = [self._verts([place(r, 2 * math.pi * (i + 0.5) / sides, h) for i in range(sides)]) for r, h in profile]
        for low, high in zip(rows, rows[1:]):
            for i in range(sides):
                j = (i + 1) % sides
                self._face((low[i], low[j], high[j], high[i]), k)
        if caps:
            for row, (r, _) in ((rows[0], profile[0]), (rows[-1], profile[-1])):
                if r > 0.004:
                    self._face(row, k)

    def ball(self, radii, center, mat, sides=10, rings=6):
        k = self._mat(mat)
        c = Vector(center)
        rows = [self._verts([c + Vector((math.cos(2 * math.pi * i / sides) * math.sin(math.pi * r / rings) * radii[0],
                                         math.sin(2 * math.pi * i / sides) * math.sin(math.pi * r / rings) * radii[1],
                                         -math.cos(math.pi * r / rings) * radii[2])) for i in range(sides)])
                for r in range(1, rings)]
        low, high = self._verts([c - Vector((0, 0, radii[2])), c + Vector((0, 0, radii[2]))])
        for i in range(sides):
            j = (i + 1) % sides
            self._face((low, rows[0][j], rows[0][i]), k)
            self._face((high, rows[-1][i], rows[-1][j]), k)
            for a, b in zip(rows, rows[1:]):
                self._face((a[i], a[j], b[j], b[i]), k)

    def tube(self, points, radius, mat, sides=6, caps=True):
        """Tubo lungo una spezzata; `radius` un numero o uno per punto."""
        k = self._mat(mat)
        path = [Vector(p) for p in points]
        radii = radius if isinstance(radius, (list, tuple)) else [radius] * len(path)
        rows = []
        side = None
        for i, p in enumerate(path):
            along = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
            if side is None:
                side = along.cross(Vector((0, 0, 1)) if abs(along.z) < 0.9 else Vector((1, 0, 0))).normalized()
            side = (side - along * side.dot(along)).normalized()
            up = along.cross(side)
            rows.append(self._verts([p + (side * math.cos(2 * math.pi * j / sides)
                                          + up * math.sin(2 * math.pi * j / sides)) * radii[i] for j in range(sides)]))
        for low, high in zip(rows, rows[1:]):
            for i in range(sides):
                j = (i + 1) % sides
                self._face((low[i], low[j], high[j], high[i]), k)
        if caps:
            self._face(rows[0], k)
            self._face(rows[-1], k)

    def hoop(self, center, radius, thick, mat, axis="z", sides=14, around=4, turn=2 * math.pi, start=0.0):
        """Anello, o arco se `turn` è meno di un giro."""
        full = turn > 2 * math.pi - 1e-6
        c = Vector(center)
        points = []
        for i in range(sides + 1):
            a = start + turn * i / sides
            u, v = math.cos(a) * radius, math.sin(a) * radius
            points.append(c + Vector({"z": (u, v, 0), "y": (u, 0, v), "x": (0, u, v)}[axis]))
        self.tube(points, thick, mat, around, caps=not full)

    # --- teli -------------------------------------------------------------------------------

    def sheet(self, rows, mat, toward=None):
        """Telo: una griglia di punti. Senza `toward` si vede da tutte e due le parti, se no solo da lì."""
        k = self._mat(mat)
        for back in ((False, True) if toward is None else (False,)):
            grid = [self._verts(row) for row in rows]
            for a, b in zip(grid, grid[1:]):
                for i in range(len(a) - 1):
                    quad = (a[i], a[i + 1], b[i + 1], b[i])
                    if (quad[0].co - quad[3].co).length < 1e-6:
                        quad = quad[:3]
                    elif (quad[1].co - quad[2].co).length < 1e-6:
                        quad = (quad[0], quad[1], quad[3])
                    face = self._face(quad, k, closed=False)
                    face.normal_update()
                    if toward is not None:
                        if face.normal.dot(self.m.to_3x3() @ Vector(toward)) < 0:
                            face.normal_flip()
                    elif back:
                        face.normal_flip()

    def bunting(self, a, b, sag, flags, mats, size=0.6, first=0, rope="plastic_dark"):
        """Filo di bandierine tra `a` e `b`, che pende di `sag` in mezzo."""
        a, b = Vector(a), Vector(b)

        def point(t):
            return a.lerp(b, t) - Vector((0, 0, sag * 4 * t * (1 - t)))

        self.tube([point(i / 8) for i in range(9)], 0.016, rope, 3, caps=False)
        for i in range(flags):
            t0, t1 = (i + 0.12) / flags, (i + 0.88) / flags
            p, q = point(t0), point(t1)
            tip = (p + q) / 2 - Vector((0, 0, size))
            k = self._mat(mats[(i + first) % len(mats)])
            for order in ((p, q, tip), (q, p, tip)):
                self._face(self._verts(order), k, closed=False)

    # --- fine -------------------------------------------------------------------------------

    def finish(self, name, parent=None, location=(0, 0, 0), angle=38):
        bmesh.ops.recalc_face_normals(self.bm, faces=[f for f in self.closed if f.is_valid])
        mesh = bpy.data.meshes.new(name)
        self.bm.to_mesh(mesh)
        self.bm.free()
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(obj)
        for mat in self.mats:
            obj.data.materials.append(pipeline.material(mat))
        obj.parent = parent
        obj.location = location
        pipeline._activate(obj)
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(angle))
        print("  %s: %d triangoli, %d materiali" % (name, sum(len(p.vertices) - 2 for p in mesh.polygons), len(self.mats)))
        return obj


def _shrink(points, by):
    """La sagoma ristretta di `by`, spostando ogni punto lungo la bisettrice."""
    n = len(points)
    area = sum(points[i][0] * points[(i + 1) % n][1] - points[(i + 1) % n][0] * points[i][1] for i in range(n))
    turn = 1 if area > 0 else -1
    out = []
    for i, (x, z) in enumerate(points):
        (ax, az), (bx, bz) = points[i - 1], points[(i + 1) % n]
        d0 = Vector((x - ax, z - az)).normalized()
        d1 = Vector((bx - x, bz - z)).normalized()
        n0, n1 = Vector((-d0.y, d0.x)) * turn, Vector((-d1.y, d1.x)) * turn
        mid = n0 + n1
        k = by / max(0.35, mid.length_squared / 2) if mid.length > 1e-6 else 0
        out.append((x + mid.x * k, z + mid.y * k))
    return out


def group(name, location=(0, 0, 0), parent=None):
    """Un nodo vuoto: in Godot è il `Node3D` che il codice cerca per nome."""
    obj = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(obj)
    obj.location = location
    obj.parent = parent
    return obj


def body(parent, name, size, center):
    """Scatola di collisione, figlia di `parent`."""
    box = pipeline.rbox(size, center, 0, "plastic_grey")
    box.name = box.data.name = name + "-convcolonly"
    box.parent = parent
    return box
