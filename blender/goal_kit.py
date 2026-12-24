"""Gli attrezzi per i modelli grandi della città: villa, yacht, castello, isola, cancelli e fondali (#146).

Qui le coordinate sono **quelle di Godot** (x, y in alto, z), le stesse delle scene in
`scenes/city/visual/`: un pezzo si scrive dove sta nella scena, senza rigirare gli assi a mente;
la conversione per Blender la fa `Sculpt.build`. Una `Sculpt` raccoglie tanti pezzi in una mesh
sola, coi materiali della libreria, senza operatori di Blender: un'isola intera si rifà in pochi
secondi. Gli smussi sono piani a 45° con le normali delle facce grandi, così sembrano tondi con
44 triangoli per scatola invece dei 300 di un bevel a tre segmenti.
"""

import math
import random

import bpy
from mathutils import Matrix, Vector

import pipeline

UP = Vector((0, 1, 0))


def rot(rx=0.0, ry=0.0, rz=0.0):
    """La rotazione di un pezzo in gradi: prima attorno a z, poi a x, poi a y (come in Godot)."""
    return (Matrix.Rotation(math.radians(ry), 4, "Y") @ Matrix.Rotation(math.radians(rx), 4, "X")
            @ Matrix.Rotation(math.radians(rz), 4, "Z"))


def ngon(n, r, phase=0.0, squash=1.0):
    """Un poligono regolare di `n` lati (antiorario)."""
    return [(math.cos(phase + 2 * math.pi * i / n) * r, math.sin(phase + 2 * math.pi * i / n) * r * squash) for i in range(n)]


def arch(w, h, n=6, x=0.0, y=0.0):
    """Il contorno di un vano ad arco largo `w` e alto `h` in tutto, con la base in (x, y)."""
    r = w / 2
    spring = max(h - r, 0.0)
    return ([(x - r, y), (x + r, y)] + [(x + math.cos(math.pi * i / n) * r, y + spring + math.sin(math.pi * i / n) * (h - spring))
                                        for i in range(n + 1)])


def rect(w, h, x=0.0, y=0.0):
    """Un rettangolo con la base centrata in (x, y)."""
    return [(x - w / 2, y), (x + w / 2, y), (x + w / 2, y + h), (x - w / 2, y + h)]


def star(r, points=5, inner=0.45, phase=math.pi / 2):
    return [(math.cos(phase + math.pi * i / points) * r * (1 if i % 2 == 0 else inner),
             math.sin(phase + math.pi * i / points) * r * (1 if i % 2 == 0 else inner)) for i in range(points * 2)]


class Sculpt:
    """Una mesh che cresce pezzo dopo pezzo. `with s.at(...)` sposta e gira i pezzi che seguono."""

    def __init__(self, seed=1):
        self.verts, self.faces, self.normals, self.mats = [], [], [], []
        self.names = []
        self.stack = [Matrix.Identity(4)]
        self.rng = random.Random(seed)

    # --- dove ---------------------------------------------------------------------------------
    def at(self, x=0.0, y=0.0, z=0.0, ry=0.0, rx=0.0, rz=0.0, scale=1.0):
        return _Frame(self, Matrix.Translation((x, y, z)) @ rot(rx, ry, rz) @ Matrix.Scale(scale, 4))

    def mirror_z(self):
        """I pezzi che seguono allo specchio rispetto a z = 0."""
        return _Frame(self, Matrix.Scale(-1, 4, (0, 0, 1)))

    # --- il deposito --------------------------------------------------------------------------
    def add(self, verts, faces, mat, smooth=35.0, normals=None):
        """Aggiunge una mesh. `normals` è una normale per angolo di faccia; senza, si sfumano gli
        spigoli tra facce che girano meno di `smooth` gradi."""
        m = self.stack[-1]
        flip = m.to_3x3().determinant() < 0
        turn = m.to_3x3().inverted().transposed()
        points = [m @ Vector(v) for v in verts]
        if normals is None:
            normals = _smooth(verts, faces, smooth)
        if mat not in self.names:
            self.names.append(mat)
        slot = self.names.index(mat)
        base = len(self.verts)
        self.verts.extend(points)
        for face, corner in zip(faces, normals):
            loop = [base + i for i in face]
            turned = [(turn @ Vector(n)).normalized() for n in corner]
            if flip:
                loop.reverse()
                turned.reverse()
            self.faces.append(loop)
            self.normals.append(turned)
            self.mats.append(slot)

    # --- le forme -----------------------------------------------------------------------------
    def box(self, x, y, z, sx, sy, sz, mat, bevel=0.03, ry=0.0, rx=0.0, rz=0.0, taper=(1.0, 1.0), skip=""):
        """Una scatola smussata centrata in (x, y, z). `taper` stringe il lato di sopra lungo x e z;
        `skip` toglie i lati che non si vedono (una parola fra -x +x -y +y -z +z, separate da spazi)."""
        h = (sx / 2, sy / 2, sz / 2)
        b = min(bevel, min(h) * 0.98)
        m = Matrix.Translation((x, y, z)) @ rot(rx, ry, rz)
        hidden = set()
        for side in skip.split():
            hidden.add(("xyz".index(side[1]), -1 if side[0] == "-" else 1))

        def corner(s, axis):
            p = [s[i] * (h[i] if i == axis else h[i] - b) for i in range(3)]
            if p[1] > 0:
                p[0] *= taper[0]
                p[2] *= taper[1]
            return m @ Vector(p)

        if b <= 0:
            keys = [(a, c, d) for a in (-1, 1) for c in (-1, 1) for d in (-1, 1)]
            points = []
            for s in keys:
                p = [s[i] * h[i] for i in range(3)]
                if p[1] > 0:
                    p[0] *= taper[0]
                    p[2] *= taper[1]
                points.append(m @ Vector(p))
            faces = [[keys.index(k) for k in _side(axis, sign)] for axis in range(3) for sign in (-1, 1) if (axis, sign) not in hidden]
            self.add(points, faces, mat, 1.0)
            return
        ids, points, normals = {}, [], []
        axes = [m.to_3x3() @ Vector([1.0 if i == a else 0.0 for i in range(3)]) for a in range(3)]
        for a in (-1, 1):
            for c in (-1, 1):
                for d in (-1, 1):
                    for axis in range(3):
                        ids[(a, c, d), axis] = len(points)
                        points.append(corner((a, c, d), axis))
                        normals.append(axes[axis] * (a, c, d)[axis])
        faces = []
        for axis in range(3):
            for sign in (-1, 1):
                if (axis, sign) not in hidden:
                    faces.append([ids[k, axis] for k in _side(axis, sign)])
        for axis in range(3):  # gli spigoli paralleli ad `axis`
            u, v = (axis + 1) % 3, (axis + 2) % 3
            for su in (-1, 1):
                for sv in (-1, 1):
                    if (u, su) in hidden or (v, sv) in hidden:
                        continue
                    lo, hi = [0, 0, 0], [0, 0, 0]
                    lo[u] = hi[u] = su
                    lo[v] = hi[v] = sv
                    lo[axis], hi[axis] = -1, 1
                    quad = [ids[tuple(lo), u], ids[tuple(lo), v], ids[tuple(hi), v], ids[tuple(hi), u]]
                    faces.append(quad if su * sv > 0 else quad[::-1])
        for a in (-1, 1):
            for c in (-1, 1):
                for d in (-1, 1):
                    if (0, a) in hidden or (1, c) in hidden or (2, d) in hidden:
                        continue
                    tri = [ids[(a, c, d), 0], ids[(a, c, d), 1], ids[(a, c, d), 2]]
                    faces.append(tri if a * c * d > 0 else tri[::-1])
        self.add(points, faces, mat, normals=[[normals[i] for i in f] for f in faces])

    def slab(self, x, y, z, sx, sy, sz, mat, bevel=0.03, **more):
        """Come `box`, ma `y` è la quota della base."""
        self.box(x, y + sy / 2, z, sx, sy, sz, mat, bevel, **more)

    def lathe(self, profile, x, y, z, mat, n=12, squash=1.0, ry=0.0, rx=0.0, rz=0.0, smooth=50.0, phase=0.0):
        """Un solido di rotazione attorno a y: `profile` è la lista dei (raggio, quota) dal basso."""
        m = Matrix.Translation((x, y, z)) @ rot(rx, ry, rz)
        points, faces, rings = [], [], []
        for r, h in profile:
            if r <= 1e-5:
                rings.append([len(points)])
                points.append(m @ Vector((0, h, 0)))
                continue
            rings.append(list(range(len(points), len(points) + n)))
            for i in range(n):
                a = phase + 2 * math.pi * i / n
                points.append(m @ Vector((math.cos(a) * r, h, -math.sin(a) * r * squash)))
        for low, high in zip(rings, rings[1:]):
            for i in range(n):
                j = (i + 1) % n
                if len(low) == 1:
                    faces.append([low[0], high[j], high[i]])
                elif len(high) == 1:
                    faces.append([low[i], low[j], high[0]])
                else:
                    faces.append([low[i], low[j], high[j], high[i]])
        if len(rings[0]) > 1:
            faces.append(rings[0][::-1])
        if len(rings[-1]) > 1:
            faces.append(rings[-1][:])
        self.add(points, faces, mat, smooth)

    def rod(self, a, b, r, mat, n=8, r1=None):
        """Un tondino da `a` a `b`; `r1` è il raggio in fondo."""
        a, b = Vector(a), Vector(b)
        self.tube([a, b], [r, r if r1 is None else r1], mat, n)

    def tube(self, path, radius, mat, n=8, smooth=50.0):
        """Un tubo lungo `path`; `radius` è un numero o un raggio per punto."""
        path = [Vector(p) for p in path]
        radii = radius if isinstance(radius, (list, tuple)) else [radius] * len(path)
        points, faces = [], []
        side = None
        for i, p in enumerate(path):
            ahead = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
            if side is None:
                side = ahead.cross(UP if abs(ahead.y) < 0.9 else Vector((1, 0, 0))).normalized()
            side = (side - ahead * side.dot(ahead)).normalized()
            up = side.cross(ahead)
            for k in range(n):
                t = 2 * math.pi * k / n
                points.append(p + (side * math.cos(t) + up * math.sin(t)) * radii[i])
        for i in range(len(path) - 1):
            for k in range(n):
                j = (k + 1) % n
                faces.append([i * n + j, i * n + k, (i + 1) * n + k, (i + 1) * n + j])
        faces.append(list(range(n)))
        faces.append([len(points) - n + k for k in range(n)][::-1])
        self.add(points, faces, mat, smooth)

    def ball(self, x, y, z, radii, mat, n=10, rings=6, ry=0.0, rx=0.0, rz=0.0, lumpy=0.0):
        """Un ellissoide; `lumpy` lo rende bitorzoluto (chiome, sassi)."""
        radii = radii if isinstance(radii, (list, tuple)) else (radii, radii, radii)
        m = Matrix.Translation((x, y, z)) @ rot(rx, ry, rz)
        points, faces = [], []

        def put(p):
            k = 1.0 + (self.rng.uniform(-lumpy, lumpy) if lumpy else 0.0)
            points.append(m @ Vector((p[0] * radii[0] * k, p[1] * radii[1] * k, p[2] * radii[2] * k)))

        put((0, -1, 0))
        for r in range(1, rings):
            t = math.pi * r / rings
            for i in range(n):
                a = 2 * math.pi * (i + 0.5 * (r % 2)) / n
                put((math.sin(t) * math.cos(a), -math.cos(t), -math.sin(t) * math.sin(a)))
        put((0, 1, 0))
        top = len(points) - 1
        for i in range(n):
            j = (i + 1) % n
            faces.append([0, 1 + j, 1 + i])
            faces.append([top, top - n + i, top - n + j])
        for r in range(rings - 2):
            a, b = 1 + r * n, 1 + (r + 1) * n
            for i in range(n):
                j = (i + 1) % n
                if r % 2 == 0:  # l'anello di sopra è mezzo passo indietro
                    faces.append([a + i, a + j, b + j])
                    faces.append([a + i, b + j, b + i])
                else:
                    faces.append([a + i, a + j, b + i])
                    faces.append([a + j, b + j, b + i])
        self.add(points, faces, mat, 180.0 if lumpy < 0.12 else 50.0)

    def prism(self, outline, a, b, mat, axis="z", bevel=0.0, smooth=35.0, caps="ab"):
        """Estrude il contorno piano `outline` (antiorario visto dal lato positivo dell'asse) da `a` a
        `b`. Il contorno è in (x, y) per l'asse z, in (z, y) per l'asse x, in (x, z) per l'asse y.
        `bevel` smussa i bordi delle due facce, `caps` dice quali facce chiudere."""
        if _area(outline) < 0:
            outline = outline[::-1]
        place = {"z": lambda p, h: Vector((p[0], p[1], h)), "x": lambda p, h: Vector((h, p[1], -p[0])),
                 "y": lambda p, h: Vector((p[0], h, -p[1]))}[axis]
        if axis in "xy":  # (z, y) e (x, z): si specchia il contorno per restare destrorsi
            outline = [(-p[0], p[1]) if axis == "x" else (p[0], -p[1]) for p in outline][::-1]
        n = len(outline)
        points, faces, normals = [], [], []
        inner = _inset(outline, bevel) if bevel > 0 else outline
        end = {"z": Vector((0, 0, 1)), "x": Vector((1, 0, 0)), "y": Vector((0, 1, 0))}[axis]
        sides = []
        for i in range(n):
            p, q = outline[i], outline[(i + 1) % n]
            sides.append((place((q[1] - p[1], p[0] - q[0]), 0)).normalized())

        def soft(i, k):
            """La normale del lato `i` al suo estremo `k` (0 o 1), sfumata col vicino."""
            other = sides[(i - 1) % n] if k == 0 else sides[(i + 1) % n]
            if sides[i].angle(other, 0.0) < math.radians(smooth):
                return (sides[i] + other).normalized()
            return sides[i]

        def band(low, high, zl, zh, nl, nh):
            for i in range(n):
                j = (i + 1) % n
                base = len(points)
                points.extend([place(low[i], zl), place(low[j], zl), place(high[j], zh), place(high[i], zh)])
                faces.append([base, base + 1, base + 2, base + 3])
                s0, s1 = soft(i, 0), soft(i, 1)
                normals.append([nl or s0, nl or s1, nh or s1, nh or s0])

        if bevel > 0 and "a" in caps:
            band(inner, outline, a, a + bevel, -end, None)
        band(outline, outline, a + (bevel if "a" in caps else 0), b - (bevel if "b" in caps else 0), None, None)
        if bevel > 0 and "b" in caps:
            band(outline, inner, b - bevel, b, None, end)
        if "a" in caps:
            base = len(points)
            points.extend(place(p, a) for p in inner)
            faces.append([base + i for i in range(n)][::-1])
            normals.append([-end] * n)
        if "b" in caps:
            base = len(points)
            points.extend(place(p, b) for p in inner)
            faces.append([base + i for i in range(n)])
            normals.append([end] * n)
        self.add(points, faces, mat, normals=normals)

    def ring(self, outer, inner, a, b, mat, bevel=0.02, back=False):
        """Una cornice nel piano (x, y) tra due contorni con gli stessi punti, spessa da z = `a` a `b`."""
        n = len(outer)
        points, faces, normals = [], [], []
        z = Vector((0, 0, 1))
        out_in = _inset(outer, bevel)
        in_out = _inset(inner, -bevel)

        def side(poly, i, sign):
            p, q = poly[i], poly[(i + 1) % n]
            return Vector((q[1] - p[1], p[0] - q[0], 0)).normalized() * sign

        def quad(ps, ns):
            base = len(points)
            points.extend(Vector(p) for p in ps)
            faces.append([base, base + 1, base + 2, base + 3])
            normals.append(ns)

        for i in range(n):
            j = (i + 1) % n
            so, si = side(outer, i, 1), side(inner, i, -1)
            quad([(*out_in[i], b), (*out_in[j], b), (*in_out[j], b), (*in_out[i], b)], [z] * 4)
            quad([(*outer[i], b - bevel), (*outer[j], b - bevel), (*out_in[j], b), (*out_in[i], b)], [so, so, z, z])
            quad([(*outer[i], a), (*outer[j], a), (*outer[j], b - bevel), (*outer[i], b - bevel)], [so] * 4)
            quad([(*in_out[i], b), (*in_out[j], b), (*inner[j], b - bevel), (*inner[i], b - bevel)], [z, z, si, si])
            quad([(*inner[i], b - bevel), (*inner[j], b - bevel), (*inner[j], a), (*inner[i], a)], [si] * 4)
            if back:
                quad([(*outer[j], a), (*outer[i], a), (*inner[i], a), (*inner[j], a)], [-z] * 4)
        self.add(points, faces, mat, normals=normals)

    def sheet(self, rows, mat, thick=0.0, smooth=60.0, closed=False):
        """Una superficie da una griglia di punti; con `thick` ha anche il rovescio, spostato in giù."""
        count = len(rows[0])
        points = [Vector(p) for row in rows for p in row]
        faces = []
        for r in range(len(rows) - 1):
            for c in range(count if closed else count - 1):
                d = (c + 1) % count
                faces.append([r * count + c, r * count + d, (r + 1) * count + d, (r + 1) * count + c])
        self.add(points, faces, mat, smooth)
        if thick:
            self.add([p - Vector((0, thick, 0)) for p in points], [f[::-1] for f in faces], mat, smooth)

    # --- pezzi pronti -------------------------------------------------------------------------
    def slope(self, eave_a, eave_b, top_b, top_a, mat, courses=5, lip=0.07, thick=0.12):
        """Una falda a file di tegole: da `eave_a`-`eave_b` (la gronda) a `top_a`-`top_b` (il colmo, i
        due punti possono coincidere). Ogni fila sporge di `lip` su quella sotto. Gronda antioraria
        vista da fuori."""
        a, b, c, d = Vector(eave_a), Vector(eave_b), Vector(top_b), Vector(top_a)
        normal = (b - a).cross(d - a if (d - a).length > 1e-4 else c - a).normalized()
        points, faces = [], []
        for i in range(courses):
            t0, t1 = i / courses, (i + 1) / courses
            low_a, low_b = a.lerp(d, t0), b.lerp(c, t0)
            high_a, high_b = a.lerp(d, t1), b.lerp(c, t1)
            base = len(points)
            drop = normal * (thick if i == 0 else 0.0)
            points.extend([low_a - drop, low_b - drop, low_b + normal * lip, low_a + normal * lip, high_b, high_a])
            faces.append([base, base + 1, base + 2, base + 3])
            if (high_b - high_a).length > 1e-4:
                faces.append([base + 3, base + 2, base + 4, base + 5])
            else:
                faces.append([base + 3, base + 2, base + 4])
        self.add(points, faces, mat, 1.0)

    def hip_roof(self, x, y, z, sx, sz, h, mat, ridge=None, over=0.5, courses=5, soffit="paint_cream", cap=None, cap_r=0.13):
        """Un tetto a padiglione sopra il rettangolo sx × sz; il colmo va lungo il lato più lungo."""
        cap = cap or mat
        hx, hz = sx / 2 + over, sz / 2 + over
        along_x = sx >= sz
        half = abs(hx - hz) if ridge is None else ridge / 2
        p = [(x - hx, y, z + hz), (x + hx, y, z + hz), (x + hx, y, z - hz), (x - hx, y, z - hz)]
        r0, r1 = ((x - half, y + h, z), (x + half, y + h, z)) if along_x else ((x, y + h, z + half), (x, y + h, z - half))
        if along_x:
            tops = [(r0, r1), (r1, r1), (r1, r0), (r0, r0)]
        else:
            tops = [(r0, r0), (r0, r1), (r1, r1), (r1, r0)]
        for i in range(4):
            a, b = p[i], p[(i + 1) % 4]
            self.slope(a, b, tops[i][1], tops[i][0], mat, courses)
            self.rod(Vector(a) + Vector((0, 0.03, 0)), Vector(tops[i][0]) + Vector((0, 0.05, 0)), cap_r, cap, 6)
        if half > 0.05:
            self.rod(Vector(r0) + Vector((0, 0.05, 0)), Vector(r1) + Vector((0, 0.05, 0)), cap_r * 1.15, cap, 6)
        self.box(x, y - 0.16, z, hx * 2 - 0.1, 0.16, hz * 2 - 0.1, soffit, 0.03, skip="+y")

    def gable_roof(self, x, y, z, sx, sz, h, mat, over=0.35, courses=4, cap=None, soffit="paint_cream", cap_r=0.11):
        """Un tetto a due falde col colmo lungo x."""
        cap = cap or mat
        hx, hz = sx / 2 + over, sz / 2 + over
        top = y + h
        self.slope((x - hx, y, z + hz), (x + hx, y, z + hz), (x + hx, top, z), (x - hx, top, z), mat, courses)
        self.slope((x + hx, y, z - hz), (x - hx, y, z - hz), (x - hx, top, z), (x + hx, top, z), mat, courses)
        self.prism([(z - hz, y - 0.12), (z + hz, y - 0.12), (z, top - 0.12)], x - hx + 0.06, x + hx - 0.06, soffit, axis="x")
        self.rod((x - hx - 0.05, top + 0.04, z), (x + hx + 0.05, top + 0.04, z), cap_r, cap, 6)

    def window(self, x, y, w, h, frame="paint_cream", pane="window_pane", shutters=None, sill=True, round_top=False,
               bars=(1, 1), deep=0.14, head=False, t=0.13):
        """Una finestra nel piano (x, y) che guarda verso +z, con la base in (x, y): cornice grossa che
        sporge, vetro, `bars` montanti e traversi, davanzale, architrave e scuri."""
        outer = arch(w + 2 * t, h + t, 6, x, y) if round_top else rect(w + 2 * t, h + 2 * t, x, y - t)
        inner = arch(w, h, 6, x, y) if round_top else rect(w, h, x, y)
        if round_top:
            outer = [(p[0], p[1]) for p in outer]
        self.ring(outer, inner, 0.0, deep, frame, 0.03)
        self.add([(*p, 0.035) for p in inner], [list(range(len(inner)))], pane)
        for i in range(bars[0]):
            bx = x - w / 2 + w * (i + 1) / (bars[0] + 1)
            self.box(bx, y + h / 2, 0.06, 0.07, h, 0.07, frame, 0.015, skip="-z -y +y")
        for i in range(bars[1]):
            by = y + h * (i + 1) / (bars[1] + 1)
            self.box(x, by, 0.06, w, 0.07, 0.07, frame, 0.015, skip="-z -x +x")
        if sill:
            self.box(x, y - t - 0.03, 0.12, w + 2 * t + 0.24, 0.14, 0.3, frame, 0.035, skip="-z")
        if head and not round_top:
            self.box(x, y + h + t + 0.07, 0.11, w + 2 * t + 0.2, 0.16, 0.28, frame, 0.04, skip="-z")
        if shutters:
            leaf = w * 0.52
            tall = h + 0.08 if not round_top else h * 0.8
            for side in (-1, 1):
                cx = x + side * (w / 2 + t + leaf / 2 + 0.03)
                self.box(cx, y + tall / 2 - 0.02, 0.06, leaf, tall, 0.09, shutters, 0.025, skip="-z")
                for k in range(3):
                    self.box(cx, y + tall * (0.2 + 0.29 * k), 0.12, leaf * 0.72, tall * 0.13, 0.05, shutters, 0.02, skip="-z", rx=-14)

    def baluster(self, x, y, z, h, mat, n=6, r=0.09):
        self.lathe([(r, 0), (r, h * 0.1), (r * 0.5, h * 0.18), (r * 0.95, h * 0.42), (r * 0.45, h * 0.78), (r * 0.85, h * 0.9), (r * 0.85, h)],
                   x, y, z, mat, n, smooth=60)

    def balustrade(self, a, b, y, mat, h=0.95, step=0.5, post=True):
        """Una balaustra bassa a colonnine da `a` a `b` (punti (x, z)) alla quota `y`."""
        ax, az, bx, bz = a[0], a[1], b[0], b[1]
        length = math.hypot(bx - ax, bz - az)
        turn = -math.degrees(math.atan2(bz - az, bx - ax))
        with self.at((ax + bx) / 2, y, (az + bz) / 2, ry=turn):
            self.box(0, 0.06, 0, length, 0.12, 0.26, mat, 0.03)
            self.box(0, h - 0.07, 0, length + 0.06, 0.14, 0.3, mat, 0.045)
            count = max(1, round(length / step) - 1)
            for i in range(count):
                self.baluster(-length / 2 + length * (i + 1) / (count + 1), 0.1, 0, h - 0.22, mat)
            if post:
                for side in (-1, 1):
                    self.box(side * length / 2, (h + 0.1) / 2, 0, 0.32, h + 0.1, 0.32, mat, 0.04)

    def rail(self, path, y, mat, h=0.95, step=1.3, r=0.03, bars=2):
        """Una ringhiera a tubi lungo `path` (punti (x, z)), coi montanti ogni `step` metri."""
        for k in range(bars):
            height = y + h * (k + 1) / bars
            self.tube([(p[0], height, p[1]) for p in path], r if k == bars - 1 else r * 0.7, mat, 6 if k == bars - 1 else 4)
        for a, b in zip(path, path[1:]):
            length = math.hypot(b[0] - a[0], b[1] - a[1])
            count = max(1, round(length / step))
            for i in range(count):
                t = i / count
                x, z = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
                self.rod((x, y, z), (x, y + h, z), r * 0.9, mat, 4)
        self.rod((path[-1][0], y, path[-1][1]), (path[-1][0], y + h, path[-1][1]), r * 0.9, mat, 4)

    def pennants(self, a, b, mats, count=7, size=0.45, sag=0.5, rope="paper_cream"):
        """Una fila di bandierine tra due punti, con la pancia della corda."""
        a, b = Vector(a), Vector(b)

        def on(t):
            return a.lerp(b, t) - Vector((0, sag * 4 * t * (1 - t), 0))

        self.tube([on(i / 6) for i in range(7)], 0.018, rope, 4)
        for i in range(count):
            t = (i + 0.5) / count
            half = 0.36 / count
            p, q = on(t - half), on(t + half)
            tip = (p + q) / 2 - Vector((0, size, 0))
            self.add([p, q, tip, p, q, tip], [[0, 2, 1], [3, 4, 5]], mats[i % len(mats)], 1.0)

    def flag(self, x, y, z, h, w, mat, pole="metal_gold", tall=0.62, r=0.05, ry=0.0, tail=True):
        """Un'asta alta `h` con la bandiera a onda larga `w` verso +x (girata di `ry`)."""
        with self.at(x, y, z, ry=ry):
            self.rod((0, 0, 0), (0, h, 0), r, pole, 6)
            self.ball(0, h + r, 0, r * 2.2, pole, 8, 5)
            rows = []
            for i in range(6):
                t = i / 5
                wave = math.sin(t * 5.2) * 0.12 * w * t
                cut = 0.0 if not tail or i < 5 else 0.0
                rows.append([(r + t * w, h - tall * w * 0.02 - tall * w * (0.5 + 0.5 * (1 - 0.15 * t)) - 0.05 * w * t + cut, wave),
                             (r + t * w, h - 0.02 - 0.05 * w * t, wave)])
            # davanti e dietro: la stoffa si vede dai due lati
            flat = [p for row in rows for p in row]
            faces = [[i * 2, i * 2 + 2, i * 2 + 3, i * 2 + 1] for i in range(5)]
            self.add(flat, faces, mat, 60)
            self.add(flat, [f[::-1] for f in faces], mat, 60)

    # --- piante e sassi -----------------------------------------------------------------------
    def cypress(self, x, y, z, h, mat="fir_green", r=None, trunk="wood_walnut"):
        r = r or h * 0.14
        self.rod((x, y, z), (x, y + h * 0.14, z), r * 0.28, trunk, 6)
        k = [self.rng.uniform(0.94, 1.06) for _ in range(6)]
        self.lathe([(0, h * 0.07), (r * 0.72 * k[0], h * 0.1), (r * k[1], h * 0.26), (r * 0.94 * k[2], h * 0.45), (r * 0.72 * k[3], h * 0.66),
                    (r * 0.4 * k[4], h * 0.85), (0, h)], x, y, z, mat, 9, ry=self.rng.uniform(0, 40), smooth=180)

    def tree(self, x, y, z, h, mat="plastic_leaf", trunk="wood_walnut", spread=0.42, blobs=4, light=None):
        """Un albero a chioma tonda, di palle bitorzolute."""
        top = Vector((x + self.rng.uniform(-0.2, 0.2), y + h * 0.55, z + self.rng.uniform(-0.2, 0.2)))
        self.tube([(x, y, z), ((x + top.x) / 2 + 0.05, y + h * 0.28, (z + top.z) / 2), top], [h * 0.05, h * 0.038, h * 0.032], trunk, 7)
        r = h * spread * 0.62
        self.ball(top.x, y + h * 0.72, top.z, (r, r * 0.86, r), mat, 9, 6, lumpy=0.06, ry=self.rng.uniform(0, 90))
        for i in range(blobs):
            a = 2 * math.pi * i / blobs + self.rng.uniform(-0.3, 0.3)
            k = self.rng.uniform(0.5, 0.68)
            self.ball(top.x + math.cos(a) * r * 0.75, y + h * self.rng.uniform(0.56, 0.72), top.z + math.sin(a) * r * 0.75, (r * k, r * k * 0.85, r * k),
                      light if light and i % 2 else mat, 8, 5, lumpy=0.06, ry=self.rng.uniform(0, 90))

    def umbrella_pine(self, x, y, z, h, mat="plastic_leaf", light=None, trunk="wood_walnut"):
        """Il pino a ombrello: tronco alto che si apre in tre rami, chiome piatte."""
        lean = self.rng.uniform(-0.35, 0.35)
        fork = Vector((x + lean, y + h * 0.62, z + lean * 0.4))
        self.tube([(x, y, z), (x + lean * 0.3, y + h * 0.3, z), fork], [h * 0.045, h * 0.034, h * 0.03], trunk, 7)
        r = h * 0.34
        turn = self.rng.uniform(0, 2)
        for i in range(3):
            a = turn + 2 * math.pi * i / 3
            tip = fork + Vector((math.cos(a) * r * 0.62, h * 0.2, math.sin(a) * r * 0.62))
            self.rod(fork - Vector((0, 0.1, 0)), tip, h * 0.022, trunk, 5, h * 0.014)
            self.ball(tip.x, tip.y + h * 0.04, tip.z, (r * 0.72, h * 0.095, r * 0.72), light if light and i == 1 else mat, 9, 5, lumpy=0.05)
        self.ball(fork.x, fork.y + h * 0.31, fork.z, (r * 0.85, h * 0.11, r * 0.85), mat, 10, 5, lumpy=0.05)

    def fir(self, x, y, z, h, mat="fir_green", snow=None, trunk="wood_walnut", n=9, tiers=3):
        self.rod((x, y, z), (x, y + h * 0.2, z), h * 0.045, trunk, 6)
        for i in range(tiers):
            t = i / tiers
            r = h * 0.27 * (1 - t * 0.66)
            low, high = h * (0.14 + 0.27 * i * 3 / tiers), h * (0.14 + 0.27 * i * 3 / tiers + 0.42)
            high = min(high, h) if i < tiers - 1 else h
            turn = self.rng.uniform(0, 40)
            self.lathe([(r * 0.55, low + h * 0.03), (r, low), (r * 0.62, low + (high - low) * 0.42), (0, high)], x, y, z, mat, n, ry=turn, smooth=60)
            if snow:
                self.lathe([(r * 0.72, low + (high - low) * 0.33), (r * 0.6, low + (high - low) * 0.47), (0, high + h * 0.015)], x, y, z, snow, n, ry=turn, smooth=60)

    def bush(self, x, y, z, r, mat="plastic_leaf", flower=None, count=3):
        for i in range(count):
            a = 2 * math.pi * i / count + self.rng.uniform(0, 1)
            k = self.rng.uniform(0.6, 0.85)
            self.ball(x + math.cos(a) * r * 0.45, y + r * k * 0.7, z + math.sin(a) * r * 0.45, (r * k, r * k * 0.9, r * k), mat, 8, 5, lumpy=0.07)
        if flower:
            for i in range(5):
                a = 2 * math.pi * i / 5 + 0.4
                self.ball(x + math.cos(a) * r * 0.75, y + r * self.rng.uniform(0.8, 1.15), z + math.sin(a) * r * 0.75, r * 0.15, flower, 6, 4)

    def rock(self, x, y, z, size, mat="rock_grey", n=7, rings=5, lumpy=0.17):
        size = size if isinstance(size, (list, tuple)) else (size, size * 0.72, size)
        self.ball(x, y, z, size, mat, n, rings, ry=self.rng.uniform(0, 360), lumpy=lumpy)

    def palm(self, x, y, z, h, lean=(0.8, 0.0), leaves=8, size=2.6, trunk="wood_light", leaf="palm_green", leaf2=None, nuts="wood_walnut", r=0.2):
        """Una palma col tronco curvo ad anelli e le foglie piegate in due che ricadono."""
        path, radii = [], []
        for i in range(7):
            t = i / 6
            path.append((x + lean[0] * t * t, y + h * t, z + lean[1] * t * t))
            radii.append(r * (1.25 - 0.55 * t) * (1.0 if i % 2 else 1.16))
        self.tube(path, radii, trunk, 7, smooth=70)
        top = Vector(path[-1])
        turn = self.rng.uniform(0, 1)
        for i in range(leaves):
            a = turn + 2 * math.pi * i / leaves + self.rng.uniform(-0.12, 0.12)
            self.frond(top, a, size * self.rng.uniform(0.88, 1.1), (0.55 if i % 2 else 0.28) * size, leaf2 if leaf2 and i % 2 else leaf)
        for i in range(3):
            a = turn + i * 2.1
            self.ball(top.x + math.cos(a) * r * 1.3, top.y - r * 0.9, top.z + math.sin(a) * r * 1.3, r * 0.85, nuts, 6, 4)

    def frond(self, base, angle, length, rise, mat, width=0.36, steps=5):
        """Una foglia larga piegata sulla nervatura, che sale e ricade; ha il rovescio."""
        out = Vector((math.cos(angle), 0, math.sin(angle)))
        side = Vector((-out.z, 0, out.x))
        rows = []
        for i in range(steps + 1):
            t = i / steps
            mid = Vector(base) + out * (length * (t - 0.12 * t * t)) + UP * (rise * math.sin(min(t * 2.2, math.pi) * 0.5 + 0) * 0.8 - length * 0.62 * t * t)
            half = length * width * 0.5 * (0.25 + 1.6 * t * (1 - t) + 0.35 * (1 - abs(2 * t - 0.8)) * (t < 1)) if i < steps else 0.02
            drop = UP * (half * 0.55)
            rows.append([mid - side * half - drop, mid, mid + side * half - drop])
        points = [p for row in rows for p in row]
        faces = []
        for r in range(steps):
            for c in range(2):
                faces.append([r * 3 + c, r * 3 + c + 1, (r + 1) * 3 + c + 1, (r + 1) * 3 + c])
        test = (points[1] - points[0]).cross(points[4] - points[0])
        if test.y < 0:
            faces = [f[::-1] for f in faces]
        self.add(points, faces, mat, 60)
        self.add([p - UP * 0.02 for p in points], [f[::-1] for f in faces], mat, 60)

    # --- cose da spiaggia e da giardino -------------------------------------------------------
    def parasol(self, x, y, z, r, h, mats, n=8):
        """Un ombrellone a spicchi di due colori, con la balza."""
        for i in range(n):
            a, b = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
            p, q = (x + math.cos(a) * r, y, z - math.sin(a) * r), (x + math.cos(b) * r, y, z - math.sin(b) * r)
            mid = [((u[0] - x) * 0.55 + x, y + h * 0.62, (u[2] - z) * 0.55 + z) for u in (p, q)]
            low = [(u[0], y - 0.2, u[2]) for u in (p, q)]
            points = [low[0], low[1], q, p, mid[1], mid[0], (x, y + h, z)]
            faces = [[0, 1, 2, 3], [3, 2, 4, 5], [5, 4, 6]]
            self.add(points, faces, mats[i % 2], 50)
            self.add([(u[0], u[1] - 0.015, u[2]) for u in points], [f[::-1] for f in faces], mats[i % 2], 50)
        self.ball(x, y + h + 0.06, z, 0.09, "metal_gold", 7, 5)

    def donut(self, x, y, z, big, small, mats, n=12, m=7, upright=False):
        """Una ciambella a spicchi di due colori: sdraiata, o in piedi nel piano (x, y)."""
        for i in range(n):
            pair = []
            for k in (i, i + 1):
                a = 2 * math.pi * k / n
                row = []
                for j in range(m):
                    t = 2 * math.pi * j / m
                    d = big + small * math.cos(t)
                    if upright:
                        row.append((x + math.cos(a) * d, y + math.sin(a) * d, z + small * math.sin(t)))
                    else:
                        row.append((x + math.cos(a) * d, y + small * math.sin(t), z - math.sin(a) * d))
                pair.append(row)
            self.sheet(pair[::-1], mats[(i // 2) % len(mats)], closed=True)

    def sale_sign(self, x, y, z, w, h, frame="paint_tomato", bulbs=6):
        """Il cartello IN VENDITA sulla facciata: tavola w × h che guarda −X, cornice con le lampadine.
        Le parole le mette la scena, a x − 0,08."""
        with self.at(x + 0.06, y, z, ry=-90):
            self.box(0, 0, 0, w + 0.1, h + 0.1, 0.18, "paper_cream", 0.03)
            self.ring(rect(w + 0.5, h + 0.5, 0, -h / 2 - 0.25), rect(w, h, 0, -h / 2), -0.1, 0.24, frame, 0.06, back=True)
            for i in range(bulbs):
                for side in (-1, 1):
                    self.ball(-w / 2 + w * (i + 0.5) / bulbs, side * (h / 2 + 0.125), 0.25, 0.075, "emissive_warm", 6, 4)

    def dome(self, x, z, rx, h, rz, mat, n=16, base=0.0):
        """Una collina tonda da sfondo, con la quota `h` in cima."""
        points, faces = [], []
        levels = ((1.0, -0.04), (0.8, 0.3), (0.55, 0.68), (0.28, 0.93))
        for r, k in levels:
            for i in range(n):
                a = 2 * math.pi * i / n
                points.append((x + math.cos(a) * rx * r, base + h * k, z - math.sin(a) * rz * r))
        points.append((x, base + h, z))
        for level in range(len(levels) - 1):
            for i in range(n):
                j = (i + 1) % n
                faces.append([level * n + i, level * n + j, (level + 1) * n + j, (level + 1) * n + i])
        last = (len(levels) - 1) * n
        for i in range(n):
            faces.append([last + i, last + (i + 1) % n, len(points) - 1])
        self.add(points, faces, mat, 180)

    def plain(self, mat, y=-0.4, inner=0.0, outer=900.0, n=20, x=60.0, z=0.0):
        """La terra (o il mare) che arriva all'orizzonte sotto la città: senza, oltre i palazzi si vede il vuoto."""
        points = [(x, y, z)] + [(x + math.cos(2 * math.pi * i / n) * outer, y, z - math.sin(2 * math.pi * i / n) * outer) for i in range(n)]
        self.add(points, [[0, 1 + i, 1 + (i + 1) % n] for i in range(n)], mat)

    # --- uscita -------------------------------------------------------------------------------
    def count(self):
        return sum(len(f) - 2 for f in self.faces)

    def build(self, name, origin=(0, 0, 0), parent=None, turn=False):
        """L'oggetto di Blender `name` con l'origine (Godot) in `origin`. Con `turn` l'oggetto è girato di
        90° attorno a y (il disegno non cambia): i pavimenti a doghe corrono così lungo x."""
        o = Vector(origin)
        if turn:
            self.verts = [Vector((-v.z, v.y, v.x)) for v in self.verts]
            self.normals = [[Vector((-n.z, n.y, n.x)) for n in corner] for corner in self.normals]
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata([((v.x - o.x), -(v.z - o.z), (v.y - o.y)) for v in self.verts], [], self.faces)
        for mat in self.names:
            mesh.materials.append(pipeline.material(mat))
        mesh.polygons.foreach_set("material_index", self.mats)
        mesh.polygons.foreach_set("use_smooth", [True] * len(self.faces))
        mesh.normals_split_custom_set([(n.x, -n.z, n.y) for corner in self.normals for n in corner])
        mesh.update()
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(obj)
        obj.location = (o.x, -o.z, o.y)
        obj.rotation_euler[2] = math.radians(90) if turn else 0.0
        obj.parent = parent
        return obj


class _Frame:
    def __init__(self, sculpt, matrix):
        self.sculpt, self.matrix = sculpt, matrix

    def __enter__(self):
        self.sculpt.stack.append(self.sculpt.stack[-1] @ self.matrix)
        return self.sculpt

    def __exit__(self, *_):
        self.sculpt.stack.pop()


def _side(axis, sign):
    """I quattro angoli (−1/+1 per asse) del lato `sign` di `axis`, antiorari visti da fuori."""
    u, v = (axis + 1) % 3, (axis + 2) % 3
    corners = []
    for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        s = [0, 0, 0]
        s[axis], s[u], s[v] = sign, a, b
        corners.append(tuple(s))
    return corners if sign > 0 else corners[::-1]


def _area(poly):
    return sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(poly, poly[1:] + poly[:1])) / 2


def _inset(poly, d):
    """Il contorno (antiorario) spostato verso dentro di `d`."""
    n, out = len(poly), []
    for i in range(n):
        a, b, c = poly[i - 1], poly[i], poly[(i + 1) % n]
        u, v = Vector((b[0] - a[0], b[1] - a[1])), Vector((c[0] - b[0], c[1] - b[1]))
        if u.length < 1e-6 or v.length < 1e-6:
            out.append(tuple(b))
            continue
        u.normalize()
        v.normalize()
        nu, nv = Vector((-u.y, u.x)), Vector((-v.y, v.x))
        mid = nu + nv
        k = d / max(0.35, (1 + nu.dot(nv)))
        out.append((b[0] + mid.x * k, b[1] + mid.y * k))
    return out


def _smooth(verts, faces, angle):
    points = [Vector(v) for v in verts]
    flat = []
    for f in faces:
        n = Vector((0, 0, 0))
        for i in range(len(f)):
            p, q = points[f[i]], points[f[(i + 1) % len(f)]]
            n += p.cross(q)
        flat.append(n)
    around = {}
    for i, f in enumerate(faces):
        for v in f:
            around.setdefault(v, []).append(i)
    limit = math.cos(math.radians(angle))
    unit = [n.normalized() if n.length > 1e-12 else Vector((0, 1, 0)) for n in flat]
    out = []
    for i, f in enumerate(faces):
        corner = []
        for v in f:
            total = Vector((0, 0, 0))
            for k in around[v]:
                if k == i or unit[k].dot(unit[i]) >= limit:
                    total += flat[k]
            corner.append(total.normalized() if total.length > 1e-12 else unit[i])
        out.append(corner)
    return out


def export(name, parts, budget):
    """Esporta `parts` (nome dell'oggetto → `Sculpt`) in `<name>.glb`. Le parti `Planks…` hanno le doghe lungo x."""
    pipeline.empty_scene()
    for part, sculpt in parts.items():
        sculpt.build(part, turn=part.startswith("Planks"))
        print("  %-16s %6d triangoli" % (part, sculpt.count()))
    total = pipeline.triangles()
    if total > budget:
        raise SystemExit("%s: %d triangoli, il budget è %d" % (name, total, budget))
    pipeline.export(pipeline.path("assets", "models", name + ".glb"), pipeline.path("blender", "models", name + ".blend"))
