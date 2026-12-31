"""Le illustrazioni del set Verdure Arrabbiate (#228): le verdure, i luoghi e una funzione per ogni carta.

    uv run --no-project --with pillow blender/cards/make.py VER <cartella> 1-30

I numeri sono quelli stampati sulle carte (da 1 a 120). `veg("carota", ...)` fa una verdura in piedi in
(0, 0, 0) che guarda -Y; ogni luogo ha il terreno a z = 0. La scena segue il titolo della carta.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bmesh  # noqa: E402
import bpy  # noqa: E402
import ink_kit as k  # noqa: E402
from ink_kit import V, ball, box, empty, flat, lathe, mix, rgb, step, tube  # noqa: E402
from mathutils import Euler, Matrix, noise  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402
from monsters import EYES, INK, MOUTHS, arm, posed, teeth  # noqa: E402
from props import (PAPER, balloons, bucket, bulb, chair, coins, crown, notes, shades, sparks, strokes, umbrella, zeds)  # noqa: E402

LEAF = ("5fbf4a", "1f6b3a")
FACES = {
    **MOUTHS,
    "ringhio": dict(mouth="ringhio", mouth_w=0.52, mouth_h=0.19, mouth_v=-0.38),
    "ghigno": dict(mouth="ghigno", mouth_w=0.5, mouth_v=-0.34),
    "lingua": dict(mouth="grande", mouth_w=0.46, mouth_h=0.26, mouth_v=-0.38, tongue=True),
}
RINGS = math.tau


def turn(at=(0, 0, 0), rot=(0, 0, 0)):
    return Matrix.Translation(V(at)) @ Euler([math.radians(a) for a in rot]).to_matrix().to_4x4()


# ---------------------------------------------------------------- forme

def cutout(points, color, at=(0, 0, 0), rot=(0, 0, 0), size=1.0, thick=0.06, glow=0, parent=None):
    """Una sagoma piatta rivolta verso la camera: fulmini, fiamme, scoppi."""
    bm = bmesh.new()
    front = [bm.verts.new((x * size, -thick / 2, z * size)) for x, z in points]
    back = [bm.verts.new((x * size, thick / 2, z * size)) for x, z in points]
    bm.faces.new(front)
    bm.faces.new(back[::-1])
    for i in range(len(points)):
        j = (i + 1) % len(points)
        bm.faces.new((front[i], back[i], back[j], front[j]))
    mesh = k.mesh_of(bm)
    mesh.shade_flat()
    return k.place(k.link("sagoma", mesh, flat(color, glow=glow)), at, rot, parent)


def burst(at, size, color, spikes=12, seed=1, inner=0.62, rot=0):
    """Lo scoppio a punte dei fumetti."""
    rng = random.Random(seed)
    pts = []
    for i in range(spikes * 2):
        a = i * math.pi / spikes
        r = (1 if i % 2 else inner) * rng.uniform(0.85, 1.12)
        pts.append((math.cos(a) * r, math.sin(a) * r))
    return cutout(pts, color, at, (0, rot, 0), size, glow=1)


def frond(at, along, normal, length, width, c1, c2, wave=0.12, waves=5, bend=0.3, tip=0.75, seed=0, name="foglia"):
    """Una foglia larga col bordo ondulato e la costa chiara: cavoli, lattughe, bietole."""
    along, normal = V(along).normalized(), V(normal)
    normal = (normal - along * normal.dot(along)).normalized()
    side = along.cross(normal)
    lo, hi, rib = rgb(c1), rgb(c2), rgb("e6f2c0")
    rows, cols = 34, 18
    bm = bmesh.new()
    layer = bm.verts.layers.float_color.new("Col")
    prev = None
    for i in range(rows + 1):
        t = i / rows
        w = width * (math.sin(math.pi * min(1, t ** tip * 0.88 + 0.1)) ** 0.55)
        ring = []
        for j in range(cols + 1):
            s = j / cols * 2 - 1
            edge = abs(s) ** 2.5
            p = V(at) + along * length * (t - 0.06 * edge) + normal * bend * length * (t * t) + side * w * s
            p += normal * (math.sin(t * waves * math.tau + s * 2 + seed) * wave * length * edge - (1 - edge) * 0.12 * w + abs(s) * 0.1 * w)
            v = bm.verts.new(p)
            c = mix(lo, hi, step(0.0, 1.0, t * 0.55 + abs(s) * 0.5))
            v[layer] = (*mix(rib, c, step(0.05, 0.13, abs(s) + t * 0.05)), 1)
            ring.append(v)
        if prev:
            for j in range(cols):
                bm.faces.new((prev[j], prev[j + 1], ring[j + 1], ring[j]))
        prev = ring
    m = bpy.data.meshes.new(name)
    bm.to_mesh(m)
    bm.free()
    o = k.link(name, k.smooth(m), k.skin(name, line=c2))
    s = o.modifiers.new("s", "SOLIDIFY")
    s.thickness = 0.03
    return o


def leaves(rows, c1=LEAF[1], c2="8fdc5a", sharp=False, coat=0.0):
    """Foglie semplici: (punto, verso, normale, lunghezza, mezza larghezza)."""
    a, b = rgb(c1), rgb(c2)
    return k.feathers("foglie", [(*r, lambda q: mix(a, b, q)) for r in rows], k.skin("foglie", coat, line=c2), sharp=sharp)


class Front:
    """Il davanti di una forma fatta di palle e tubi: u e v vanno da -1 a 1 sulla faccia, il punto è sulla pelle."""

    def __init__(self, balls, tubes, cz, rx, rz, cx=0.0):
        bm = bmesh.new()
        for b in balls:
            k.add_ball(bm, *b)
        for t in tubes:
            k.add_tube(bm, t)
        self.bvh = BVHTree.FromBMesh(bm)
        bm.free()
        self.c, self.rx, self.rz, self.m = V((cx, 0, cz)), rx, rz, Matrix()

    def ray(self, start, way):
        hit = self.bvh.ray_cast(V(start), V(way))
        return hit[0]

    def at(self, u, v, out=0.0):
        x, z = self.c.x + u * self.rx, self.c.z + v * self.rz
        for q in (1, 0.9, 0.75, 0.5):
            p = self.ray((x * q, -20, self.c.z + (z - self.c.z) * q), (0, 1, 0))
            if p:
                return V((x, p.y - out, z))
        return V((x, -out, z))

    def side(self, z, s):
        p = self.ray((s * 9, 0, z), (-s, 0, 0))
        return abs(p.x) if p else 0.3

    def top(self, x=0.0, y=0.0):
        p = self.ray((x, y, 20), (0, 0, -1))
        return p.z if p else self.c.z + self.rz

    def world(self, u, v, out=0.0):
        """Lo stesso punto dopo aver alzato e inclinato il corpo."""
        return self.m @ self.at(u, v, out)


def cut(front, f):
    """L'ellissoide che scava la bocca."""
    if f["mouth"] == "o":
        return [(front.at(0, f["mouth_v"]), (0.22 * front.rx, front.rx * 0.45, 0.24 * front.rx), (0, 0, 0))]
    if f["mouth"] in ("grande", "ringhio"):
        return [(front.at(0, f["mouth_v"]), (f["mouth_w"] * front.rx, front.rx * 0.45, f["mouth_h"] * front.rz), (0, 0, 0))]
    return []


def features(front, skin_object, m, f, eyes, open_, tilt, look, iris, pupil, lower, brows, brow_color):
    """Occhi, sopracciglia e bocca su una pelle già fatta."""
    rx, rz, s = front.rx, front.rz, front.rx / 1.2
    for u, v, r in eyes:
        er = r * rx / 1.25
        p = front.at(u, v)
        p.y += er * 0.3
        side = 1 if u > 0.05 else -1 if u < -0.05 else 0
        k.eye(p, er, V(look) + V((u * 0.12, 0, 0)), m, open_, -tilt * side, iris, lower=lower, pupil=pupil)
        if brows and v < 0.5:
            slope = math.radians(tilt * 1.05)
            c = p + V((0, -er * 0.86, er * (0.98 if open_ > 0.6 else 0.8)))
            if side:
                a, b = V((-side * math.cos(slope), 0.1, -math.sin(slope))) * er * 0.95, V((side * math.cos(slope), 0.42, math.sin(slope))) * er * 1.0
                tube("sopracciglio", [(*(c + a), 0.32 * er), (*(c + V((0, -0.03, 0.12 * er))), 0.29 * er), (*(c + b), 0.1 * er)], flat(brow_color), seg=12)
            else:
                d = er * 0.95
                tube("sopracciglio", [(*(c + V((-d, 0.3 * er, 0.28 * er))), 0.1 * er), (*(c + V((0, -0.02, -0.08 * er))), 0.24 * er), (*(c + V((d, 0.3 * er, 0.28 * er))), 0.1 * er)], flat(brow_color), seg=12)
    kind, mv = f["mouth"], f["mouth_v"]
    if kind == "grande":
        mw, mh = f["mouth_w"] * rx, f["mouth_h"] * rz
        rows, n = [], max(3, round(f["mouth_w"] * 9))
        for i in range(n):
            t = (i + 0.5) / n * 1.7 - 0.85
            z = mh * math.sqrt(1 - t * t)
            for q, long in ((1, 0.52), (-1, 0.36)):
                if q < 0 and (i % 2 or f.get("tongue")):
                    continue
                a = front.at(t * f["mouth_w"], mv + q * z / rz * 0.98, -0.05)
                rows.append((a, a + V((0, -0.02, -q * mh * long * (1.15 if i % 2 else 0.85))), 0.4 * mw * 1.7 / n))
        teeth(rows)
        c = front.at(0, mv)
        if f.get("tongue"):
            e = front.at(0, mv - f["mouth_h"] * 1.1)
            tube("lingua", [(c.x, c.y + 0.3 * rx, c.z - mh * 0.4, mw * 0.5), (e.x, min(c.y, e.y) - 0.1, e.z + 0.05, mw * 0.48), (e.x + 0.05, e.y - 0.14, e.z - mh * 1.0, mw * 0.4)], flat("ff7f96", coat=0.6), squash=0.4)
        else:
            ball("lingua", c + V((0, rx * 0.12, -mh * 0.62)), (mw * 0.55, rx * 0.34, mh * 0.34), flat("ff7f96", coat=0.6))
    elif kind == "ringhio":
        n = 6
        for i in range(n):
            t = ((i + 0.5) / n * 2 - 1) * 0.86
            half = f["mouth_h"] * math.sqrt(1 - t * t) * 0.92
            for q in (1, -1):
                a = front.at(t * f["mouth_w"], mv + q * half * 0.5)
                box("dente", (f["mouth_w"] * rx * 1.72 / n * 0.94, 0.16, half * rz * 0.93), flat("fffaf0", coat=0.5), (a.x, a.y + 0.03, a.z), bevel=0.04 * s)
    elif kind != "o":
        line = {"sorriso": (0.16, -0.02, -0.08, -0.02, 0.16), "storta": (-0.08, 0.03, -0.05, 0.05, -0.06), "broncio": (-0.14, 0.0, 0.05, 0.0, -0.14), "ghigno": (-0.02, -0.07, -0.05, 0.04, 0.2)}[kind]
        pts = []
        for i, z in enumerate(line):
            q = front.at((i / 2 - 1) * f["mouth_w"], mv + z)
            pts.append((q.x, q.y - 1.0, q.z))
        k.smile(skin_object, pts, 0.038 * s, flat(INK), 0.0)
        for u in (-0.55, 0.55):
            if kind == "ghigno" and u < 0:
                continue
            q = front.at(u * f["mouth_w"], mv + line[1 if u < 0 else 3])
            up = 1 if kind == "broncio" else -1
            teeth([(q - V((0, 0, up * 0.03)), q + V((0, -0.03, up * 0.24 * s)), 0.085 * s)])


# ---------------------------------------------------------------- le verdure
# Ognuna ha la base a z = 0 ed è alta h e larga w. Dà la forma (palle e tubi), dove sta la faccia, dove si
# attaccano braccia e gambe, il colore punto per punto e le foglie (`dress`).

def shaded(p, n, top, low, h):
    return mix(low, top, step(-0.65, 0.45, n.z + (p.z - h * 0.4) * 0.12))


def calyx(z, r, n=6, drop=0.35, stem=0.6, size=0.24, color=LEAF, lean=0.15, x=0.0):
    """Il picciolo con le foglioline a stella."""
    rows = []
    for i in range(n):
        a = i * math.tau / n - math.pi / 2 + 0.3
        d = V((math.cos(a), math.sin(a), 0))
        rows.append((V((x, 0, z + 0.03)) + d * 0.05, d + V((0, 0, 0.25)), V((0, 0, 1)) - d * 0.2, r, size))
    o = leaves(rows, color[1], color[0], sharp=False)
    for f in o.data.vertices:
        d = math.hypot(f.co.x - x, f.co.y)
        f.co.z -= drop * (d / r) ** 2
    tube("picciolo", [(x, 0, z - 0.1, 0.15), (x + lean * 0.4, 0, z + stem * 0.6, 0.11), (x + lean * 1.6, -0.05, z + stem, 0.14)], flat(color[1], coat=0.2))


def tuft(z, n=9, long=1.4, width=0.17, spread=0.9, c1=LEAF[1], c2="7fd64a", seed=2, sharp=False, x=0.0):
    """Un ciuffo di foglie dritte in cima."""
    rng = random.Random(seed)
    rows = []
    for i in range(n):
        a = (i / max(1, n - 1) * 2 - 1) * spread
        d = V((math.sin(a), rng.uniform(-0.35, 0.3), math.cos(a)))
        rows.append(((x + a * 0.1, 0, z - 0.1), d, V((0.1 * a, -1, 0.3)), long * rng.uniform(0.78, 1.1), width))
    leaves(rows, c1, c2, sharp)


def carota(w, h, **_):
    r = w / 2
    tubes = [[(0.05, 0, 0.1, 0.07), (0, 0, h * 0.16, r * 0.42), (0, 0, h * 0.42, r * 0.78), (0, 0, h * 0.72, r), (0, 0, h * 0.9, r * 0.82)]]

    def paint(p, n, top, low):
        c = shaded(p, n, top, low, h)
        ring = math.sin(p.z * 8.5 + 1.2 * noise.noise(V((p.x * 1.3, p.y * 1.3, p.z * 0.5))))
        return mix(c, low, step(0.9, 0.97, ring) * step(0.1, 0.5, noise.noise(V((p.x * 1.6, p.z * 2.4, 4))) + 0.35) * 0.85)

    def dress(front):
        rng = random.Random(3)
        z = front.top() - 0.12
        rows = []
        for i in range(8):
            a = -0.95 + i * 0.27
            d = V((math.sin(a), rng.uniform(-0.2, 0.25), math.cos(a) + 0.25)).normalized()
            long = rng.uniform(1.15, 1.6)
            tube("gambo", [(0, 0, z, 0.07), (*(V((0, 0, z)) + d * long * 0.9), 0.03)], flat("4fa83e"), per=3, seg=8)
            side = d.cross(V((0, -1, 0)))
            for j in range(1, 7):
                q = V((0, -0.02, z)) + d * long * (0.22 + j * 0.13)
                for s in (-1, 1):
                    rows.append((q, d * 0.8 + side * s * 0.9, V((0, -1, 0)), 0.42 - j * 0.028, 0.085))
            rows.append((V((0, 0, z)) + d * long * 0.88, d, V((0, -1, 0)), 0.4, 0.09))
        leaves(rows, "2f8a34", "8fe04f")
    return dict(tubes=tubes, face=(h * 0.62, r * 0.88, h * 0.29), shoulder=0.5, hip=0.17, paint=paint, dress=dress)


def melanzana(w, h, **_):
    r = w / 2
    balls = [((0, 0, r), (r, r * 0.95, r))]
    tubes = [[(0, 0, r, r * 0.86), (0, 0, h * 0.58, r * 0.76), (0.05, 0, h * 0.8, r * 0.56), (0.12, 0, h * 0.92, r * 0.42)]]

    def dress(front):
        calyx(front.top(0.12) - 0.02, r * 0.95, 6, 0.75, 0.6, 0.3, x=0.12, lean=0.3)
    return dict(balls=balls, tubes=tubes, face=(h * 0.42, r * 0.88, h * 0.31), shoulder=0.44, hip=0.16, dress=dress, coat=0.8)


def lobes(n, r, h, mid=0.44, wide=0.6, squeeze=0.95):
    return [((math.cos(a) * r * mid, math.sin(a) * r * mid * squeeze, h / 2), (r * wide, r * wide * squeeze, h / 2), (0, 0, 0)) for a in (i * math.tau / n - math.pi / 2 for i in range(n))]


def pomodoro(w, h, ribs=6, **_):
    r = w / 2
    balls = lobes(ribs, r, h, 0.4, 0.6) + [((0, 0, h / 2), (r * 0.9, r * 0.86, h * 0.44))]

    def dress(front):
        calyx(front.top() - 0.03, r * 0.85, 6, 0.32, 0.5, 0.2)
    return dict(balls=balls, face=(h * 0.5, r * 0.86, h * 0.43), shoulder=0.46, hip=0.16, dress=dress, coat=0.75)


def peperone(w, h, **_):
    r = w / 2
    balls = []
    for i in range(4):
        a = i * math.tau / 4 - math.pi / 4
        x, y = math.cos(a) * r * 0.42, math.sin(a) * r * 0.4
        balls += [((x, y, h * 0.7), (r * 0.62, r * 0.6, h * 0.29)), ((x * 0.95, y * 0.95, h * 0.36), (r * 0.52, r * 0.5, h * 0.36))]

    def dress(front):
        calyx(front.top() - 0.02, r * 0.5, 5, 0.1, 0.8, 0.26, lean=0.35)
    return dict(balls=balls, face=(h * 0.56, r * 0.86, h * 0.36), shoulder=0.5, hip=0.14, dress=dress, coat=0.8)


def zucca(w, h, ribs=9, **_):
    r = w / 2
    balls = lobes(ribs, r, h, 0.56, 0.44)

    def paint(p, n, top, low):
        a = (math.atan2(p.y, p.x) + math.pi / 2) * ribs / math.tau
        return mix(shaded(p, n, top, low, h), low, step(0.36, 0.5, abs(a - round(a))) * 0.7)

    def dress(front):
        z = front.top() - 0.15
        tube("picciolo", [(0, 0, z, 0.3), (0.05, 0, z + 0.4, 0.2), (0.35, -0.05, z + 0.85, 0.22)], flat("6f8a3a", coat=0.2))
        tube("viticcio", [(0.1 + 0.3 * t / 5 + 0.17 * math.cos(t), -0.1 + 0.05 * math.sin(t), z + 0.35 + 0.17 * math.sin(t) + t * 0.03, 0.035) for t in range(16)], flat("5fbf4a"), per=3, seg=8)
        frond((-0.1, 0, z + 0.2), (-1, -0.2, 0.5), (0.3, -0.7, 0.6), 1.1, 0.5, "3f9a3f", "7fd04a", 0.05, 3)
    return dict(balls=balls, face=(h * 0.5, r * 0.82, h * 0.42), shoulder=0.5, hip=0.14, paint=paint, dress=dress, coat=0.4)


def lumps(c, size, n, r, keep=lambda d: True, seed=1):
    """Bitorzoli tondi sparsi con ordine su un ellissoide."""
    rng = random.Random(seed)
    out = []
    for i in range(n):
        z = 1 - 2 * (i + 0.5) / n
        a = i * 2.39996
        d = V((math.cos(a) * math.sqrt(1 - z * z), math.sin(a) * math.sqrt(1 - z * z), z))
        if keep(d):
            out.append((V(c) + V([d[j] * size[j] for j in range(3)]), r * rng.uniform(0.85, 1.2)))
    return out


def cavolfiore(w, h, **_):
    r = w / 2
    size = (r * 0.84, r * 0.8, h * 0.44)
    c = (0, 0, h * 0.54)
    keep = lambda d: not (d.y < -0.25 and (d.x / 0.72) ** 2 + ((d.z + 0.1) / 0.72) ** 2 < 1)  # noqa: E731
    balls = [(c, (r * 0.92, r * 0.92, h * 0.44))] + lumps(c, size, 80, 0.27 * r, keep)

    def paint(p, n, top, low):
        q = noise.noise(p * 5)
        return mix(shaded(p, n, top, low, h), low, step(0.1, 0.5, q) * 0.25 * step(-0.2, 0.3, n.z + 0.3))

    def dress(front):
        for i, a in enumerate((-172, -140, -40, -8, 40, 90, 140)):
            d = V((math.cos(math.radians(a)), math.sin(math.radians(a)), 0))
            frond(d * r * 0.55 + V((0, 0, 0.05)), d * 0.75 + V((0, 0, 0.85)), -d + V((0, 0, 0.3)) if i in (1, 2) else V((-d.x * 0.5, -1, 0.3)), h * (0.72 if i in (1, 2) else 0.95), r * 0.62, "3f9a3f", "8fd65a", 0.05, 3, bend=-0.25, seed=i)
    return dict(balls=balls, face=(h * 0.5, r * 0.8, h * 0.36), shoulder=0.38, hip=0.12, paint=paint, dress=dress, soft=3, coat=0.0)


def aglio(w, h, **_):
    r = w / 2
    balls = lobes(7, r, h * 0.72, 0.5, 0.5) + [((0, 0, h * 0.38), (r * 0.86, r * 0.84, h * 0.34))]
    tubes = [[(0, 0, h * 0.5, r * 0.6), (0, 0, h * 0.72, r * 0.3), (0.06, 0, h * 0.9, r * 0.17), (0.16, 0, h * 1.04, r * 0.15)]]

    def paint(p, n, top, low):
        c = shaded(p, n, top, low, h)
        a = math.atan2(p.y, p.x)
        return mix(c, rgb("b06ac0"), step(0.82, 0.97, math.sin(a * 21 + math.sin(p.z * 2))) * 0.5 * step(h * 0.1, h * 0.5, p.z))

    def dress(front):
        for i in range(9):
            a = i * 0.7
            tube("radichetta", [(math.cos(a) * 0.15, math.sin(a) * 0.15, 0.08, 0.04), (math.cos(a) * 0.3, math.sin(a) * 0.3, -0.18, 0.012)], flat("c9a878"), per=2, seg=6)
    return dict(balls=balls, tubes=tubes, face=(h * 0.36, r * 0.84, h * 0.31), shoulder=0.36, hip=0.12, paint=paint, dress=dress, coat=0.4)


def cipolla(w, h, sprout=True, **_):
    r = w / 2
    balls = [((0, 0, h * 0.42), (r, r * 0.96, h * 0.41))]
    tubes = [[(0, 0, h * 0.5, r * 0.7), (0, 0, h * 0.8, r * 0.33), (0, 0, h * 0.95, r * 0.14), (0.05, 0, h * 1.02, r * 0.1)]]

    def paint(p, n, top, low):
        a = math.atan2(p.y, p.x)
        return mix(shaded(p, n, top, low, h), low, step(0.86, 0.97, math.sin(a * 18 + 0.5 * math.sin(p.z * 3))) * 0.55)

    def dress(front):
        for i in range(10):
            a = i * 0.63
            tube("radichetta", [(math.cos(a) * 0.12, math.sin(a) * 0.12, 0.05, 0.035), (math.cos(a) * 0.35, math.sin(a) * 0.3, -0.2, 0.01)], flat("e8d5a8"), per=2, seg=6)
        if sprout:
            for i, (a, q) in enumerate(((-28, 1.2), (4, 1.6), (32, 1.1))):
                d = V((math.sin(math.radians(a)), 0, math.cos(math.radians(a))))
                p = V((0.03, 0, h * 0.96))
                tube("germoglio", [(*p, 0.13), (*(p + d * q * 0.6), 0.12), (*(p + d * q + V((0.12 * (i - 1), 0, -0.05))), 0.02)], flat("6fc84a", coat=0.3))
    return dict(balls=balls, tubes=tubes, face=(h * 0.41, r * 0.86, h * 0.36), shoulder=0.42, hip=0.1, paint=paint, dress=dress, coat=0.65)


def broccolo(w, h, head=("3f9a4a", "164a30"), **_):
    r = w / 2
    s = r * 0.62
    tubes = [[(0, 0, s * 0.7, s * 0.92), (0, 0, h * 0.3, s * 0.95), (0, 0, h * 0.62, s * 1.12)]] + [[(0, 0, h * 0.45, s * 0.6), (q * r * 0.8, 0, h * 0.74, s * 0.4)] for q in (-1, 1)]

    def dress(front):
        c = V((0, 0.05, h * 0.82))
        top, low = rgb(head[0]), rgb(head[1])
        balls = [(c + V((0, 0, 0.1)), (r * 0.9, r * 0.8, h * 0.2))]
        for i, (x, y, z, q) in enumerate(((-0.75, -0.1, -0.02, 0.46), (-0.38, -0.45, 0.05, 0.46), (0.12, -0.5, 0.0, 0.47), (0.6, -0.35, 0.04, 0.45), (0.82, 0.1, 0.0, 0.42), (-0.45, 0.0, 0.42, 0.5), (0.1, -0.1, 0.58, 0.54), (0.5, 0.05, 0.4, 0.46))):
            a = c + V((x * r, y * r, z * r))
            balls.append((a, q * r))
            balls += lumps(a, (q * r * 0.92,) * 3, 26, q * r * 0.27, seed=i)
        k.body("cime", balls, [], lambda p, n: mix(low, top, step(-0.5, 0.6, n.z + 0.5 * noise.noise(p * 6))), k.skin("cime", line=head[0]), soft=3)
        frond((-s * 0.8, 0, h * 0.12), (-0.8, -0.3, 0.7), (0.5, -0.6, 0.3), h * 0.36, 0.32, "2f8a48", "6fc05a", 0.05, 3)
    return dict(tubes=tubes, face=(h * 0.36, s * 1.02, h * 0.27), shoulder=0.3, hip=0.12, dress=dress, coat=0.2)


def mais(w, h, **_):
    r = w / 2
    tubes = [[(0, 0, r * 0.7, r * 0.8), (0, 0, h * 0.35, r * 0.97), (0, 0, h * 0.65, r * 0.92), (0, 0, h * 0.9, r * 0.5), (0, 0, h * 0.98, r * 0.22)]]

    def dress(front):
        bm = bmesh.new()
        layer = None
        rng = random.Random(5)
        rows, cols = round(h / 0.27), 17
        cols_ = ["ffe04a", "f7c22e", "ffd23a"]
        groups = {c: bmesh.new() for c in cols_}
        for j in range(1, rows):
            z = j * h / rows
            half = front.side(z, 1)
            if half < 0.12:
                continue
            for i in range(cols):
                a = (i + 0.5 * (j % 2)) * math.tau / cols
                x, y = math.cos(a) * half * 0.98, math.sin(a) * half * 0.98
                u, v = x / (front.rx * 1.02), (z - front.c.z) / (front.rz * 1.05)
                if y < 0 and u * u + v * v < 1:
                    continue
                k.add_ball(groups[rng.choice(cols_)], (x, y, z), (half * 0.21, half * 0.21, 0.155), sub=2)
        bm.free()
        for c, g in groups.items():
            k.link("chicchi", k.mesh_of(g), flat(c, coat=0.6))
        for i, a in enumerate((-165, -128, -52, -15, 60, 120)):
            d = V((math.cos(math.radians(a)), math.sin(math.radians(a)), 0))
            leaves([(d * r * 0.6 + V((0, 0, 0.0)), d * 0.75 + V((0, 0, 1)), d + V((0, 0, 0.2)), h * (0.52 if i in (1, 2) else 0.85), 0.5 * r)], "3f9a3f", "a8dc5a", sharp=True)
        for i in range(9):
            a = -0.9 + i * 0.22
            z = front.top() - 0.05
            tube("barba", [(0, 0, z, 0.05), (math.sin(a) * 0.4, -0.05, z + 0.35 * math.cos(a) + 0.1, 0.045), (math.sin(a) * 0.95, -0.12, z + 0.45 * math.cos(a) - 0.05, 0.015)], flat("c9803a"), seg=8)
    return dict(tubes=tubes, face=(h * 0.56, r * 0.8, h * 0.27), shoulder=0.4, hip=0.12, dress=dress, coat=0.4)


def bulbo(w, h, tail=0.55, split=None, **_):
    """Ravanello, rapa e barbabietola: una palla con la radice a coda."""
    r = w / 2
    balls = [((0, 0, h * 0.54), (r, r * 0.95, h * 0.44))]
    tubes = [[(0, 0, h * 0.3, r * 0.5), (0.02, -0.02, h * 0.06, r * 0.18), (0.14, -0.06, -tail * 0.5, 0.05), (0.02, -0.1, -tail, 0.015)]]

    def paint(p, n, top, low):
        c = shaded(p, n, top, low, h)
        if split:
            edge = h * split[1] + 0.12 * noise.noise(V((p.x * 2, p.y * 2, 1)))
            c = mix(mix(rgb(split[2]), rgb(split[0]), step(-0.6, 0.4, n.z)), c, step(edge - 0.14, edge + 0.1, p.z))
        return c
    return dict(balls=balls, tubes=tubes, face=(h * 0.54, r * 0.86, h * 0.38), shoulder=0.52, hip=0.2, paint=paint, coat=0.65)


def ravanello(w, h, **_):
    d = bulbo(w, h, split=("fff4f0", 0.24, "d8a8c0"))

    def dress(front):
        z = front.top() - 0.1
        for i, (a, q) in enumerate(((-52, 1.25), (-18, 1.6), (16, 1.5), (50, 1.2))):
            e = V((math.sin(math.radians(a)), -0.1, math.cos(math.radians(a))))
            frond((0, 0, z), e, (0, -1, 0.2), q, 0.34, "3f9a3f", "8fdc5a", 0.05, 3, bend=0.12, tip=1.3, seed=i)
    return {**d, "dress": dress}


def rapa(w, h, **_):
    d = bulbo(w, h, split=("fbf6ea", 0.55, "b8a8c8"))

    def dress(front):
        z = front.top() - 0.1
        for i, (a, q) in enumerate(((-60, 1.0), (-25, 1.45), (8, 1.6), (38, 1.35), (66, 0.95))):
            e = V((math.sin(math.radians(a)), 0.05, math.cos(math.radians(a))))
            frond((0, 0, z), e, (0, -1, 0.2), q, 0.26, "2f8a48", "6fc85a", 0.08, 4, bend=0.15, tip=1.5, seed=i)
    return {**d, "dress": dress}


def barbabietola(w, h, **_):
    d = bulbo(w, h, 0.7)

    def paint(p, n, top, low):
        return mix(shaded(p, n, top, low, h), low, step(0.88, 0.97, math.sin(p.z * 11 + noise.noise(p) * 2)) * 0.6 * step(h * 0.72, h * 0.8, p.z))

    def dress(front):
        z = front.top() - 0.12
        for i, (a, q) in enumerate(((-46, 1.5), (-14, 1.85), (20, 1.7), (50, 1.4))):
            e = V((math.sin(math.radians(a)), 0, math.cos(math.radians(a))))
            tube("gambo", [(0, 0, z, 0.12), (*(V((0, 0, z)) + e * q * 0.45), 0.08), (*(V((0, 0, z)) + e * q * 0.9), 0.04)], flat("d0306a", coat=0.4))
            frond(V((0, 0.03, z)) + e * q * 0.32, e, (0, -1, 0.2), q * 0.75, 0.33, "2f7a3f", "5fb04a", 0.07, 4, bend=0.12, seed=i)
    return {**d, "paint": paint, "dress": dress}


def porro(w, h, **_):
    r = w / 2
    balls = [((0, 0, r * 0.7), (r * 1.02, r, r * 0.72))]
    tubes = [[(0, 0, r * 0.6, r * 0.86), (0, 0, h * 0.4, r * 0.84), (0, 0, h * 0.75, r * 0.86), (0, 0, h * 0.95, r * 0.92)]]

    def paint(p, n, top, low):
        c = shaded(p, n, rgb("fffbea"), rgb("a8b88a"), h)
        c = mix(c, shaded(p, n, top, low, h), step(h * 0.55, h * 1.0, p.z + 0.12 * noise.noise(p * 2)))
        return mix(c, low, step(0.9, 0.98, math.sin(math.atan2(p.y, p.x) * 16)) * 0.3)

    def dress(front):
        z = h * 0.86
        for i, (a, q, y) in enumerate(((-58, 1.7, 0.1), (58, 1.7, 0.1), (-30, 2.0, 0.0), (30, 1.95, 0.0), (0, 1.9, 0.15))):
            e = V((math.sin(math.radians(a)), y, math.cos(math.radians(a))))
            leaves([(V((math.sin(math.radians(a)) * r * 0.6, y, z)), e, V((-e.x, -1, 0.4)), q, r * 0.48)], "2f7f58", "7fd08a")
        for i in range(12):
            a = i * 0.53
            tube("radichetta", [(math.cos(a) * r * 0.4, math.sin(a) * r * 0.4, 0.08, 0.035), (math.cos(a) * r * 0.75, math.sin(a) * r * 0.7, -0.22, 0.01)], flat("e8d5a8"), per=2, seg=6)
    return dict(balls=balls, tubes=tubes, face=(h * 0.55, r * 0.86, r * 1.0), shoulder=0.32, hip=0.08, paint=paint, dress=dress, coat=0.4)


def carciofo(w, h, tips=None, **_):
    r = w / 2
    balls = [((0, 0, h * 0.45), (r * 0.86, r * 0.84, h * 0.44))]
    tubes = [[(0, 0, h * 0.5, r * 0.7), (0, 0, h * 0.82, r * 0.42), (0, 0, h * 0.95, r * 0.2)]]

    def dress(front):
        rows = []
        for j in range(7):
            z = h * (0.08 + j * 0.135)
            half = max(0.12, front.side(z, 1))
            n = 11 if j < 5 else 7
            for i in range(n):
                a = (i + 0.5 * (j % 2)) * math.tau / n
                d = V((math.cos(a), math.sin(a), 0))
                p = d * half * 0.96 + V((0, 0, z))
                u, v = p.x / (front.rx * 1.0), (z + 0.3 - front.c.z) / (front.rz * 1.12)
                if d.y < 0.1 and u * u + v * v < 1:
                    continue
                rows.append((p, V((0, 0, 1)) + d * (0.28 if z < h * 0.55 else -0.12), d + V((0, 0, 0.2)), h * 0.27, 0.36 * r))
        leaves(rows, tips and tips[0] or "4f9a58", tips and tips[1] or "a8d878")
    return dict(balls=balls, tubes=tubes, face=(h * 0.44, r * 0.74, h * 0.31), shoulder=0.4, hip=0.12, dress=dress, coat=0.2)


def patata(w, h, bumps=5, seed=1, **_):
    r = w / 2
    rng = random.Random(seed)
    balls = [((-0.06 * w, 0, h * 0.62), (r * 0.88, r * 0.84, h * 0.37)), ((0.06 * w, 0, h * 0.33), (r * 0.98, r * 0.9, h * 0.33))]
    for i in range(bumps):
        a = rng.choice((-1, 1)) * rng.uniform(0.75, 1.25) + math.pi / 2
        a = i * math.tau / max(1, bumps) + rng.uniform(-0.2, 0.2) + 0.5
        balls.append(((math.cos(a) * r * 0.86, rng.uniform(-0.15, 0.2), h * 0.5 + math.sin(a) * h * 0.42), r * rng.uniform(0.22, 0.34)))

    def paint(p, n, top, low):
        q = noise.noise(p * 2.6 + V((seed, 0, 0)))
        return mix(shaded(p, n, top, low, h), low, step(0.42, 0.5, q) * 0.8)

    def dress(front):
        for i, (u, z) in enumerate(((0.35, 0.99), (-0.3, 0.97))):
            x = u * r
            q = front.top(x)
            tube("germoglio", [(x, 0, q - 0.08, 0.09), (x + 0.05, -0.02, q + 0.28, 0.07), (x + 0.14 * (1 if u > 0 else -1), -0.05, q + 0.5, 0.05)], flat("c8e08a"))
            leaves([((x + 0.1 * (1 if u > 0 else -1), -0.05, q + 0.4), (s * 0.8, -0.1, 0.7), (0, -1, 0.4), 0.36, 0.13) for s in (-1, 1)])
    return dict(balls=balls, face=(h * 0.52, r * 0.82, h * 0.4), shoulder=0.46, hip=0.14, paint=paint, dress=dress, coat=0.0)


def zenzero(w, h, **_):
    r = w / 2
    balls = [((0, 0, h * 0.5), (r * 0.8, r * 0.72, h * 0.36)), ((0.05, 0, h * 0.24), (r * 0.72, r * 0.68, h * 0.24))]
    tubes = [[(0.2 * r, 0, h * 0.7, r * 0.42), (0.55 * r, 0, h * 0.92, r * 0.34), (0.6 * r, 0, h * 1.05, r * 0.3)], [(-0.4 * r, 0, h * 0.65, r * 0.36), (-0.75 * r, 0, h * 0.82, r * 0.28), (-0.72 * r, 0, h * 0.95, r * 0.22)],
             [(0.5 * r, 0, h * 0.4, r * 0.4), (0.95 * r, 0, h * 0.5, r * 0.3), (1.12 * r, 0, h * 0.62, r * 0.24)], [(-0.5 * r, 0, h * 0.25, r * 0.35), (-1.0 * r, 0, h * 0.3, r * 0.27)]]

    def paint(p, n, top, low):
        return mix(shaded(p, n, top, low, h), low, step(0.9, 0.97, math.sin((p.z + abs(p.x) * 0.5) * 10 + noise.noise(p) * 3)) * 0.6)
    return dict(balls=balls, tubes=tubes, face=(h * 0.48, r * 0.74, h * 0.33), shoulder=0.42, hip=0.12, paint=paint, dress=None, coat=0.0)


def peperoncino(w, h, **_):
    r = w / 2
    tubes = [[(0.75 * w, 0, 0.05, 0.03), (0.42 * w, 0, h * 0.06, r * 0.36), (0.08 * w, 0, h * 0.2, r * 0.72), (0, 0, h * 0.45, r * 0.96), (0, 0, h * 0.72, r), (0, 0, h * 0.88, r * 0.74)]]

    def dress(front):
        z = front.top()
        lathe("cappuccio", [(r * 0.9, -0.42), (r * 0.72, -0.12), (r * 0.3, 0.06), (0, 0.1)], flat("4fa83e", coat=0.4), (0, 0, z))
        tube("picciolo", [(0, 0, z, 0.13), (-0.05, 0, z + 0.5, 0.1), (-0.4, -0.05, z + 0.95, 0.13)], flat("3f8a34", coat=0.4))
    return dict(tubes=tubes, face=(h * 0.58, r * 0.88, h * 0.3), shoulder=0.42, hip=0.2, dress=dress, coat=0.9)


def zucchina(w, h, flower=True, **_):
    r = w / 2
    tubes = [[(0.06, 0, r * 0.85, r * 0.86), (0, 0, h * 0.3, r), (-0.05, 0, h * 0.65, r * 0.9), (0, 0, h * 0.93, r * 0.72)]]

    def paint(p, n, top, low):
        c = shaded(p, n, top, low, h)
        c = mix(c, rgb("c8e88a"), step(0.55, 0.8, math.sin(math.atan2(p.y, p.x) * 9)) * 0.45)
        return mix(c, rgb("e0f2a8"), step(0.42, 0.5, noise.noise(p * 5.5)) * 0.6)

    def dress(front):
        z = front.top() - 0.05
        if flower:
            rows = [((0, 0, z), V((math.sin(a) * 0.8, math.cos(a) * 0.5, 1)), V((-math.sin(a), -math.cos(a), 0.2)), 1.15, 0.34) for a in (i * math.tau / 6 for i in range(6))]
            leaves(rows, "e8761e", "ffd84a")
            tube("collo", [(0, 0, z - 0.1, 0.3), (0, 0, z + 0.2, 0.2)], flat("6fb04a"), per=2)
        else:
            tube("picciolo", [(0, 0, z - 0.1, 0.3), (0.05, 0, z + 0.4, 0.22)], flat("8fb04a", coat=0.2), per=2, seg=8)
    return dict(tubes=tubes, face=(h * 0.6, r * 0.88, r * 1.15), shoulder=0.38, hip=0.1, paint=paint, dress=dress, coat=0.6)


def cetriolo(w, h, **_):
    r = w / 2
    tubes = [[(-0.12, 0, r * 0.8, r * 0.82), (0.05, 0, h * 0.35, r), (0.05, 0, h * 0.7, r * 0.96), (-0.1, 0, h * 0.93, r * 0.62)]]

    def paint(p, n, top, low):
        c = shaded(p, n, top, low, h)
        return mix(c, rgb("d8ec9a"), step(h * 0.34, h * 0.05, p.z + 0.3 * math.sin(math.atan2(p.y, p.x) * 8)) * 0.8)

    def dress(front):
        rng = random.Random(4)
        for i in range(70):
            z, a = rng.uniform(0.12, 0.95) * h, rng.uniform(0, math.tau)
            half = front.side(z, 1)
            x, y = math.cos(a) * half * 0.97, math.sin(a) * half * 0.97
            if y > 0.4 or (y < 0 and (x / front.rx) ** 2 + ((z - front.c.z) / front.rz) ** 2 < 1.05):
                continue
            ball("puntino", (x, y, z), 0.075, flat("8fd06a", coat=0.4))
        z = front.top(-0.1)
        ball("fiore", (-0.1, 0, z), (0.16, 0.16, 0.1), flat("c9a84a"))
        for i in range(5):
            a = i * math.tau / 5
            ball("petalo", (-0.1 + math.cos(a) * 0.25, math.sin(a) * 0.25, z + 0.06), (0.2, 0.2, 0.06), flat("ffe04a"), (0, 0, 0))
    return dict(tubes=tubes, face=(h * 0.6, r * 0.88, r * 1.1), shoulder=0.38, hip=0.1, paint=paint, dress=dress, coat=0.7)


def asparago(w, h, **_):
    r = w / 2
    tubes = [[(0, 0, r * 0.75, r * 0.82), (0, 0, h * 0.4, r * 0.86), (0, 0, h * 0.68, r * 0.95), (0, 0, h * 0.82, r * 0.98), (0, 0, h * 0.96, r * 0.55), (0, 0, h * 1.03, r * 0.15)]]

    def paint(p, n, top, low):
        c = shaded(p, n, top, low, h)
        return mix(mix(rgb("a88ab8"), rgb("f0ecc8"), step(-0.6, 0.4, n.z)), c, step(0.0, h * 0.3, p.z))

    def dress(front):
        rows = []
        for j in range(5):
            z = h * (0.75 + j * 0.055)
            half = max(0.14, front.side(z, 1))
            for i in range(8):
                a = (i + 0.5 * (j % 2)) * math.tau / 8
                d = V((math.cos(a), math.sin(a), 0))
                rows.append((d * half * 0.93 + V((0, 0, z)), V((0, 0, 1)) - d * 0.25, d, h * 0.15, r * 0.36))
        for z, a in ((0.2, -150), (0.3, -35), (0.12, -80)):
            d = V((math.cos(math.radians(a)), math.sin(math.radians(a)), 0))
            rows.append((d * front.side(h * z, 1) * 0.95 + V((0, 0, h * z)), V((0, 0, 1)) + d * 0.1, d, h * 0.13, r * 0.36))
        leaves(rows, "6a5aa0", "8fcf5a", sharp=True)
    return dict(tubes=tubes, face=(h * 0.53, r * 0.86, h * 0.2), shoulder=0.32, hip=0.08, paint=paint, dress=dress, coat=0.4)


def finocchio(w, h, **_):
    r = w / 2
    balls = [((0, 0, h * 0.34), (r * 0.82, r * 0.8, h * 0.33)), ((-0.36 * r, 0, h * 0.36), (r * 0.62, r * 0.6, h * 0.36)), ((0.36 * r, 0, h * 0.36), (r * 0.62, r * 0.6, h * 0.36))]
    tubes = [[(q * r * 0.4, 0, h * 0.5, r * 0.36), (q * r * 0.75, 0, h * 0.78, r * 0.25), (q * r * (1.0 + 0.1 * abs(q)), 0, h * z, r * 0.2)] for q, z in ((-1, 0.95), (0, 1.05), (1, 0.9))]

    def paint(p, n, top, low):
        c = shaded(p, n, top, low, h)
        c = mix(c, rgb("a8d878"), step(h * 0.55, h * 0.8, p.z))
        return mix(c, rgb("a8c890"), step(0.88, 0.97, math.sin(math.atan2(p.x, h * 1.1 - p.z) * 26)) * 0.6)

    def dress(front):
        rows = []
        rng = random.Random(3)
        for q, z in ((-1, 0.95), (0, 1.05), (1, 0.9)):
            for i in range(11):
                a = rng.uniform(-1.1, 1.1) + q * 0.4
                p = V((q * r * (1.0 + 0.1 * abs(q)), 0, h * z))
                rows.append((p, V((math.sin(a), rng.uniform(-0.4, 0.3), math.cos(a))), V((0, -1, 0.2)), rng.uniform(0.6, 1.05), 0.05))
        leaves(rows, "3f9a3f", "9fe05a")
    return dict(balls=balls, tubes=tubes, face=(h * 0.34, r * 0.82, h * 0.29), shoulder=0.34, hip=0.1, paint=paint, dress=dress, coat=0.5)


def cavolo(w, h, leaf=("4f9f4a", "a8dc6a"), n=7, open_leaf=0.5, **_):
    r = w / 2
    balls = [((0, 0, h * 0.5), (r * 0.86, r * 0.84, h * 0.46))]

    def paint(p, n_, top, low):
        q = V((p.x, 0, p.z - h * 0.05))
        a = math.atan2(q.x, q.z)
        return mix(shaded(p, n_, top, low, h), rgb("f0f8d0"), step(0.93, 0.99, math.cos(a * 11)) * 0.6)

    def dress(front):
        for i, a in enumerate((165, 130, 90, 50, 15, 110, 70)[:n] + (-128, -52, -90)):
            d = V((math.cos(math.radians(a)), math.sin(math.radians(a)), 0))
            near = a < 0
            frond(d * r * (0.62 if near else 0.45) + V((0, 0, 0.0)), d * (0.45 if near else 0.6) + V((0, 0, 1)), d + V((0, 0, 0.2)) if near else V((-d.x * 0.35, -1, 0.3)), h * (0.36 if near else 1.25), r * (0.5 if near else 0.72), leaf[0], leaf[1], 0.018, 3, bend=0.3 if near else -open_leaf * 0.3, seed=i)
    return dict(balls=balls, face=(h * 0.52, r * 0.78, h * 0.4), shoulder=0.4, hip=0.1, paint=paint, dress=dress, coat=0.3)


def lattuga(w, h, leaf=("5fae3a", "c8ec6a"), **_):
    r = w / 2
    balls = [((0, 0, h * 0.4), (r * 0.76, r * 0.72, h * 0.38))]
    tubes = [[(0, 0, h * 0.4, r * 0.6), (0, 0, h * 0.72, r * 0.5)]]

    def dress(front):
        for i, (a, out, long, wide) in enumerate(((172, 0.75, 1.0, 0.55), (140, 0.62, 1.15, 0.6), (90, 0.4, 1.3, 0.6), (40, 0.62, 1.15, 0.6), (8, 0.75, 1.0, 0.55), (118, 0.28, 1.4, 0.55), (62, 0.28, 1.36, 0.55), (-130, 1.0, 0.4, 0.42), (-50, 1.0, 0.4, 0.42), (-90, 1.0, 0.36, 0.42))):
            d = V((math.cos(math.radians(a)), math.sin(math.radians(a)), 0))
            near = a < 0
            frond(d * r * (0.5 if near else 0.25), d * (0.5 if near else out) + V((0, 0, 1)), d + V((0, 0, 0.2)) if near else V((-d.x * 0.35, -1, 0.3)), h * long, r * wide, leaf[0], leaf[1], 0.022 if near else 0.04, 4, bend=0.3 if near else -0.2, seed=i)
    return dict(balls=balls, tubes=tubes, face=(h * 0.44, r * 0.7, h * 0.33), shoulder=0.34, hip=0.1, dress=dress, coat=0.2)


def sedano(w, h, **_):
    r = w / 2
    tubes = []
    for x, y, z in ((-0.62, 0.1, 0.93), (0.62, 0.1, 0.9), (-0.22, -0.18, 1.0), (0.24, -0.18, 0.97), (0, 0.3, 1.05)):
        tubes.append([(x * r * 0.75, y * r, r * 0.45, r * 0.44), (x * r * 0.85, y * r, h * 0.4, r * 0.42), (x * r * 1.0, y * r, h * 0.7, r * 0.36), (x * r * 1.5, y * r, h * z, r * 0.2)])
    balls = [((0, 0, h * 0.42), (r * 0.72, r * 0.52, h * 0.3))]

    def paint(p, n, top, low):
        c = mix(shaded(p, n, rgb("f4f8d8"), rgb("a8b890"), h), shaded(p, n, top, low, h), step(0, h * 0.4, p.z))
        return mix(c, low, step(0.9, 0.98, math.sin(p.x * 26)) * 0.35)

    def dress(front):
        rng = random.Random(6)
        rows = []
        for x, z in ((-0.93, 0.93), (0.93, 0.9), (-0.33, 1.0), (0.36, 0.97), (0, 1.05)):
            for i in range(7):
                a = -1.2 + i * 0.4 + x * 0.3
                rows.append((V((x * r, -0.1, h * z)), V((math.sin(a), rng.uniform(-0.4, 0.2), math.cos(a))), V((0, -1, 0.2)), rng.uniform(0.5, 0.8), 0.17))
        leaves(rows, "3f9a34", "a8e05a")
    return dict(balls=balls, tubes=tubes, face=(h * 0.46, r * 0.82, h * 0.27), shoulder=0.36, hip=0.08, paint=paint, dress=dress, coat=0.4)


# forma, larghezza, altezza, colore chiaro e scuro, colore di braccia e gambe
KINDS = {
    "carota": (carota, 2.3, 3.9, "ff8a1f", "c23a1a", LEAF),
    "melanzana": (melanzana, 2.5, 3.7, "7a3fb8", "2a1450", LEAF),
    "pomodoro": (pomodoro, 2.9, 2.6, "f23a24", "96142a", LEAF),
    "peperone": (peperone, 2.6, 3.2, "f2c41e", "c06a14", LEAF),
    "zucca": (zucca, 3.2, 2.6, "f98a1e", "b03c18", ("7fa83a", "3f5f2a")),
    "cavolfiore": (cavolfiore, 2.9, 2.9, "fffaea", "b0a0c0", ("8fcf5a", "3f8a48")),
    "aglio": (aglio, 2.7, 3.1, "fffaf0", "b4a6cc", ("e0c8d8", "8f6aa0")),
    "cipolla": (cipolla, 2.7, 3.0, "e8963a", "9c4a1c", ("8fd05a", "3f8a3a")),
    "broccolo": (broccolo, 3.1, 3.7, "a8d86a", "4f8f48", ("7fc05a", "2f7a48")),
    "mais": (mais, 2.2, 3.9, "ffd84a", "d08a1e", ("7fc84a", "2f7a3a")),
    "ravanello": (ravanello, 2.6, 2.7, "f0306a", "8f1450", LEAF),
    "rapa": (rapa, 2.9, 2.5, "b04ac0", "5f2080", ("6fc05a", "2a6f48")),
    "barbabietola": (barbabietola, 2.6, 2.7, "b8285f", "560a36", ("d8406f", "7a1444")),
    "porro": (porro, 1.8, 3.9, "7fc86a", "2f7f58", ("a8dc8a", "4f9a68")),
    "carciofo": (carciofo, 2.9, 3.3, "9fcf6a", "4a7a58", ("7fae5a", "4a5a68")),
    "patata": (patata, 2.7, 3.3, "e0a85a", "8f5a34", ("c98a48", "7a4a34")),
    "zenzero": (zenzero, 2.5, 3.2, "ecc07a", "a0683a", ("e0b06a", "935c3a")),
    "peperoncino": (peperoncino, 1.9, 4.0, "f22a1e", "8f0f26", LEAF),
    "zucchina": (zucchina, 1.9, 3.9, "4fa04a", "1a5540", ("8fd05a", "3f8a48")),
    "cetriolo": (cetriolo, 1.95, 3.8, "3f9a48", "145038", ("9fdc6a", "3f8f4a")),
    "asparago": (asparago, 1.7, 4.2, "8fcf5a", "3f7f48", ("b8dc7a", "5f8f58")),
    "finocchio": (finocchio, 2.8, 3.3, "fbfdee", "a8bca8", ("a8dc78", "5a9a58")),
    "cavolo": (cavolo, 3.0, 2.7, "c8ec8a", "6aa858", ("8fcf5a", "3f8a48")),
    "lattuga": (lattuga, 3.0, 3.0, "e4f6a0", "8fbf58", ("a8dc5a", "4f9a3a")),
    "sedano": (sedano, 2.1, 3.7, "b0e06a", "4f9a48", ("9fd85a", "4a8f3f")),
}


def limbs(torso_arms, torso_legs, hands, feet, size, colors, shoes=None, barefoot=True):
    """Braccia e gambe in una pelle sola. feet: (attacco, piede, inclinazione della punta in su, giro)."""
    top, low = (rgb(c) for c in colors)
    balls, tubes, boots = [], [], []
    for shoulder, (side, point, kind) in zip(torso_arms, hands):
        b, t = arm(shoulder, point, side, size, kind)
        balls += b
        tubes += t
    for hip, (side, point, pitch, yaw) in zip(torso_legs, feet):
        hip, point = V(hip), V(point)
        m = turn(point, (-pitch, 0, yaw))
        knee = (hip + point) / 2 + V((side * 0.12, -0.18, 0.02)) * size
        tubes.append([(*hip, 0.24 * size), (*knee, 0.17 * size), (*(m @ V((0, 0.08 * size, 0.02))), 0.17 * size)])
        foot = [(m @ V((0, -0.12, 0)) * 1, (0.3 * size, 0.46 * size, 0.2 * size), (-pitch, 0, yaw))]
        if shoes:
            boots.append((foot + [(m @ V((0, -0.32 * size, 0.04 * size)), (0.33 * size, 0.33 * size, 0.24 * size), (-pitch, 0, yaw))],
                          [(*(m @ V((0, 0.1 * size, 0))), 0.27 * size), (*(m @ V((0, 0.12 * size, 0.55 * size))), 0.29 * size)]))
        elif barefoot:
            balls += foot
            balls += [(m @ (V((i * 0.19, -0.47 + abs(i) * 0.06, -0.02)) * size), 0.14 * size) for i in (-1, 0, 1)]
    if balls or tubes:
        k.body("arti", balls, tubes, lambda p, n: mix(low, top, step(-0.65, 0.45, n.z)), k.skin("arti", 0.3, line=colors[0]), voxel=0.034, soft=6)
    for b, t in boots:
        c, d = rgb(shoes), rgb(shoes) * 0.45
        k.body("stivale", b, [t], lambda p, n, c=c, d=d: mix(d, c, step(-0.6, 0.4, n.z)), k.skin("stivale", 0.8, line=shoes), voxel=0.034, soft=5)


def veg(kind, eyes=2, mouth="urlo", right=None, left=None, more=(), feet=True, w=None, h=None, color=None, limb=None, lift=None, lean=(0, 0, 0),
        open_=0.62, tilt=22, look=(0, -1, 0), iris="2f8fd0", pupil=0.4, brows=True, shoes=None, face=None, arms=1.0, bare=False, **shape):
    """Una verdura arrabbiata. right e left sono (x, y, z, mano) per chi guarda la carta, coi piedi a z = 0; more altre
    braccia. feet: True in piedi, "seduto", None niente gambe, o due piedi (x, y, z, punta in su, giro), prima il destro.
    lift alza il corpo, lean lo inclina; face=(giù, scala) sposta e stringe la faccia. bare: senza foglie.
    Dà la pelle e il `Front`; `front.world(u, v, out)` è un punto della faccia."""
    make, w0, h0, top, low, green = KINDS[kind]
    w, h = w or w0, h or h0
    s = make(w, h, **shape)
    size = min(1.15, (w / 2.4) ** 0.5) * arms
    if color:
        top, low = color
    balls, tubes = s.get("balls", []), s.get("tubes", [])
    cz, rx, rz = s["face"]
    if face:
        cz, rx, rz = cz + face[0], rx * face[1], rz * face[1]
    front = Front(balls, tubes, cz, rx, rz)
    f = {**FACES[mouth], **{q: shape[q] for q in ("mouth_w", "mouth_h", "mouth_v", "tongue") if q in shape}}
    lower = 0.0
    if open_ == "dorme":
        open_, lower, tilt = 0.12, 0.8, 0
    if lift is None:
        lift = 0.12 if feet == "seduto" else 0.72 * size if feet else 0.0
    m = turn((0, 0, lift), lean)
    a, b = rgb(top), rgb(low)
    skin_ = k.skin("pelle", s.get("coat", 0.4), line=top)
    with posed((0, 0, lift), lean):
        k.LID[0], k.LID[1] = a * 0.92, b
        paint = s.get("paint")
        o = k.body(kind, balls, tubes, (lambda p, n: paint(p, n, a, b)) if paint else (lambda p, n: shaded(p, n, a, b, h)), skin_, soft=s.get("soft", 7), mouths=cut(front, f))
        spec = [(u, v, r) for u, v, r in (EYES[eyes] if not isinstance(eyes, tuple) else eyes)]
        features(front, o, skin_, f, spec, open_, tilt, look, iris, pupil, lower, brows, shape.get("brow") or (limb or green)[1])
        if s["dress"] and not bare:
            s["dress"](front)
    front.m = m
    hands, arms_ = [], []
    for side, p in [(1, right), (-1, left)] + [(1 if q[0] > 0 else -1, q) for q in more]:
        if p:
            z = h * (p[4] if len(p) > 4 else s["shoulder"])
            hands.append((side, p[:3], p[3]))
            arms_.append(m @ V((side * front.side(z, side) * 0.86, -0.1 * w, z)))
    steps, legs = [], []
    if feet:
        hz = h * s["hip"]
        hx = max(0.22, min(0.3 * w, front.side(hz, 1) * 0.6))
        if feet is True:
            feet = ((hx + 0.06, -0.28, 0.17 * size), (-hx - 0.06, -0.28, 0.17 * size))
        elif feet == "seduto":
            q = front.side(h * 0.25, 1)
            feet = ((q * 0.8, -w * 0.5 - 0.75, 0.3, 82), (-q * 0.8, -w * 0.5 - 0.75, 0.3, 82))
            hz = max(hz, 0.3)
        for side, p in zip((1, -1), feet):
            if p:
                steps.append((side, p[:3], p[3] if len(p) > 3 else 0, p[4] if len(p) > 4 else side * 10))
                legs.append(m @ V((side * hx, -0.05 * w, hz)))
    limbs(arms_, legs, hands, steps, size, limb or green, shoes)
    return o, front


def head(at, r, color, eyes=2, mouth="riso", size=(1, 1, 1), open_=0.75, tilt=18, look=(0, -1, 0), iris="2f8fd0", pupil=0.42, brows=True, rot=(0, 0, 0), extra=None):
    """Una faccia tonda senza corpo: piselli, pomodorini, spicchi d'aglio."""
    top, low = (rgb(c) for c in color)
    s = V(size) * r
    front = Front([((0, 0, 0), s)], [], 0, s.x * 0.95, s.z * 0.95)
    skin_ = k.skin("pelle", 0.6, line=color[0])
    f = FACES[mouth]
    lower = 0.0
    if open_ == "dorme":
        open_, lower, tilt = 0.12, 0.8, 0
    with posed(at, rot):
        k.LID[0], k.LID[1] = top * 0.92, low
        o = k.body("testa", [((0, 0, 0), s)], [], lambda p, n: mix(low, top, step(-0.65, 0.45, n.z)), skin_, voxel=0.03, soft=3, mouths=cut(front, f))
        features(front, o, skin_, f, EYES[eyes], open_, tilt, look, iris, pupil, lower, brows, "2c2030")
        if extra:
            extra(front)
    return o


PEA = ("a8e04a", "3f8f34")


def pod(n=4, long=5.0, r=0.62, faces=(), peas=True, color=("5fb83e", "1f6b34"), pea=PEA, gap=1.0, back=True):
    """Il baccello aperto coi piselli in fila lungo Z, centrato in (0, 0, 0). faces: un dizionario di `head` per pisello."""
    top, low = (rgb(c) for c in color)
    half = long / 2
    bm = bmesh.new()
    rows, cols = 40, 16
    prev = None
    for i in range(rows + 1):
        t = i / rows * 2 - 1
        w = r * 1.35 * max(0.02, (1 - abs(t) ** 2.6)) ** 0.62
        ring = []
        for j in range(cols + 1):
            a = math.pi * (j / cols) * 1.16 - math.pi * 0.08
            ring.append(bm.verts.new((math.cos(a) * w * gap * 1.05, math.sin(a) * w * 1.0 - 0.1, t * half)))
        if prev:
            for j in range(cols):
                bm.faces.new((prev[j], prev[j + 1], ring[j + 1], ring[j]))
        prev = ring
    mesh = k.mesh_of(bm)
    k.paint(mesh, lambda p, q: mix(mix(low, top, step(-0.7, 0.5, p.x / r * 0.6 + q.z * 0.4 + 0.2)), rgb("c8ec7a"), step(0.05, -0.05, p.y) * 0.6))
    o = k.link("baccello", mesh, k.skin("baccello", 0.4, line=color[0]))
    s = o.modifiers.new("s", "SOLIDIFY")
    s.thickness = 0.13
    for sign in (1, -1):
        z = sign * half
        if sign > 0:
            tube("picciolo", [(0, 0, z - 0.1, 0.1), (0.05, 0, z + 0.25, 0.08), (0.25, 0, z + 0.5, 0.09)], flat(color[1]))
            leaves([((0, 0, z - 0.02), (math.sin(a), -0.2, math.cos(a) * 0.4 - 0.25), (0, -0.6, 1), 0.5, 0.15) for a in (-1.7, -0.9, 0.9, 1.7)])
        else:
            tube("punta", [(0, 0, z + 0.08, 0.06), (-0.05, 0, z - 0.3, 0.01)], flat(color[1]))
    span = long * 0.74
    for i in range(n if peas else 0):
        z = span / 2 - i * span / max(1, n - 1)
        q = r * (1.0 if abs(z) < span * 0.4 else 0.86)
        spec = faces[i % len(faces)] if faces else {}
        head((0, -0.42 * r, z), q, pea, **spec)


# ---------------------------------------------------------------- pezzi di scena

def sky(color="8fd2f0", y=9.0):
    box("cielo", (34, 0.1, 30), flat(color, glow=1), (0, y, 6), bevel=0.01)


def cloud(x, z, s=1.0, color="ffffff", y=8.6):
    for dx, dz, r in ((-1.0, 0, 0.55), (-0.3, 0.3, 0.75), (0.5, 0.22, 0.68), (1.15, 0, 0.5), (0, -0.1, 0.6)):
        ball("nuvola", (x + dx * s, y, z + dz * s), (r * s, 0.12, r * s), flat(color, glow=1))


def bolt(x, z, s=1.0, y=8.3, rot=0, color="fff04a"):
    cutout([(0.1, 1.5), (0.75, 1.5), (0.35, 0.45), (0.8, 0.45), (-0.45, -1.6), (-0.02, -0.15), (-0.5, -0.15)], color, (x, y, z), (0, rot, 0), s, glow=1)


def rain(n=60, seed=1, color="b8dcf4", y=(-1.5, 5)):
    rng = random.Random(seed)
    for _ in range(n):
        x, z, q = rng.uniform(-4.5, 4.5), rng.uniform(0, 8.5), rng.uniform(*y)
        tube("pioggia", [(x, q, z, 0.018), (x - 0.14, q, z - 0.55, 0.018)], flat(color, glow=1), per=1, seg=5)


def hail(n=26, seed=1, ground=16, keep=lambda x, z: True):
    """Chicchi di grandine grossi come noci: in aria con la scia, a terra a mucchietti."""
    rng = random.Random(seed)
    ice = flat("eaf8ff", coat=0.9)
    for _ in range(n):
        x, y, z, r = rng.uniform(-3.6, 3.6), rng.uniform(-0.6, 3.5), rng.uniform(0.8, 7.6), rng.uniform(0.1, 0.24)
        if not keep(x, z):
            continue
        ball("grandine", (x, y, z), (r, r * 0.92, r * 1.05), ice, (rng.uniform(0, 90), 0, rng.uniform(0, 90)))
        tube("scia", [(x + 0.05, y + 0.1, z + r * 1.4, 0.03), (x + 0.2, y + 0.1, z + r * 1.4 + 0.6, 0.012)], flat("ffffff", glow=1), per=1, seg=6)
    for _ in range(ground):
        x, y, r = rng.uniform(-3.2, 3.2), rng.uniform(-2.4, 3), rng.uniform(0.12, 0.26)
        ball("grandine", (x, y, r * 0.8), r, ice)


def fence(y=4.0, color="f4ead4", x0=-9, x1=9):
    for i in range(int((x1 - x0) / 0.62)):
        x = x0 + i * 0.62
        cutout([(-0.21, 0), (0.21, 0), (0.21, 1.35), (0, 1.62), (-0.21, 1.35)], color, (x, y, 0), thick=0.1)
    for z in (0.45, 1.05):
        box("traversa", (x1 - x0, 0.08, 0.16), flat(color), ((x0 + x1) / 2, y + 0.1, z), bevel=0.02)


def sprout(at, s=1.0, seed=1, c=("3f9a3f", "9fe05a"), n=6):
    """Una piantina bassa."""
    rng = random.Random(seed)
    leaves([(V(at), V((math.cos(a), math.sin(a) * 0.8, rng.uniform(0.7, 1.4))), V((-math.cos(a), -math.sin(a), 0.8)), s * rng.uniform(0.6, 0.95), 0.16 * s) for a in (i * math.tau / n + rng.uniform(-0.3, 0.3) for i in range(n))], *c)


def furrows(soil="8a5238", ridge="a8663f", wave=0.0, plants=True, step_=1.45, y0=-5.0, y1=7.5, seed=1, skip=1.0):
    """La terra a solchi che corre verso l'orizzonte; con `wave` i solchi vanno storti."""
    box("terra", (30, 26, 0.3), flat(soil), (0, 4, -0.33), bevel=0.01)
    way = lambda y: wave * (math.sin(y * 0.85) + 0.5 * math.sin(y * 1.9))  # noqa: E731
    rng = random.Random(seed)
    for i in range(-5, 6):
        x = i * step_
        n = 26 if wave else 6
        tube("solco", [(x + way(y0 + (y1 - y0) * j / n), y0 + (y1 - y0) * j / n, -0.28, 0.5 + 0.03 * math.sin(j * 2.2 + i)) for j in range(n + 1)], flat(ridge), per=3, seg=18, squash=0.72)
        if plants:
            for j in range(5):
                y = 1.6 + j * 1.25 + (i % 2) * 0.4
                if abs(x) < skip and y < 2.2:
                    continue
                sprout((x + way(y), y, 0.02), rng.uniform(0.75, 1.05), i * 7 + j, rng.choice((("3f9a3f", "9fe05a"), ("2f8a48", "7fd06a"))))


def hills(a="7fb84a", b="5f9f48", far="8fb8a0"):
    for x, y, r, h, c in ((-6, 8.6, 6, 2.6, far), (5, 8.7, 7, 3.2, far), (0.5, 8.2, 7, 1.7, a), (-7, 7.9, 5, 1.6, b), (7.5, 7.9, 5, 1.4, b)):
        ball("collina", (x, y, 0), (r, 0.3, h), flat(c))


def stone(at, s=1.0, color="b0a8a8"):
    ball("sasso", at, (0.34 * s, 0.28 * s, 0.22 * s), flat(color, coat=0.1))


def tree(x, y, s=1.0, leaf="5fae48", trunk="8a5a3a"):
    tube("tronco", [(x, y, 0, 0.2 * s), (x + 0.05, y, 1.4 * s, 0.15 * s)], flat(trunk), per=2)
    for dx, dz, r in ((-0.5, 1.7, 0.6), (0.45, 1.75, 0.62), (0, 2.25, 0.7)):
        ball("chioma", (x + dx * s, y, dz * s), (r * s, r * s * 0.7, r * s), flat(leaf))


def house(at, s=1.0, wall="fff0d0", roof="d9553c", parent=None):
    """Una casetta di campagna."""
    t = empty(at, (0, 0, 0), s)
    t.parent = parent
    box("muro", (1.6, 1.0, 1.2), flat(wall), (0, 0, 0.6), parent=t, bevel=0.02)
    cutout([(-1.05, 0), (1.05, 0), (0, 0.95)], roof, (0, -0.02, 1.15), thick=1.2, parent=t)
    box("porta", (0.36, 0.06, 0.7), flat("7a4a2c"), (-0.35, -0.52, 0.36), parent=t, bevel=0.02)
    box("finestra", (0.4, 0.06, 0.4), flat("7fd0e8", coat=0.6), (0.35, -0.52, 0.65), parent=t, bevel=0.02)
    box("camino", (0.24, 0.3, 0.6), flat("b0583c"), (0.55, 0, 1.9), parent=t, bevel=0.02)
    return t


def planks(y=1.7, color=("c98a4c", "b87a3f", "d49a5c"), width=1.05, line="7a4a2c", high=14):
    """Una parete di assi."""
    rng = random.Random(3)
    for i in range(-8, 9):
        box("asse", (width - 0.04, 0.2, high), flat(rng.choice(color)), (i * width, y + 0.1, high / 2 - 0.5), bevel=0.02)
        for _ in range(2):
            z = rng.uniform(0.8, 7.5)
            lathe("nodo", [(0, 0), (0.1, 0), (0.1, 0.02), (0, 0.02)], flat(line), (i * width + rng.uniform(-0.3, 0.3), y - 0.01, z), (90, 0, 0), seg=16)


def tiles(a="f2ead8", b="9fd0c8", y=1.6, z0=0.0, size=0.8, rows=13, seed=1):
    """Le piastrelle della cucina."""
    box("muro", (18, 0.1, 14), flat("b8a890"), (0, y + 0.1, 6), bevel=0.01)
    rng = random.Random(seed)
    for i in range(-7, 8):
        for j in range(rows):
            box("piastrella", (size - 0.04, 0.08, size - 0.04), flat(b if (i + j) % 2 == 0 and rng.random() < 0.8 else a, coat=0.3), (i * size, y, z0 + (j + 0.5) * size), bevel=0.02)


def floor(a="d9b48a", b="b98d66", y1=1.6, size=0.9):
    for i in range(-6, 7):
        for j in range(10):
            box("mattonella", (size - 0.02, size - 0.02, 0.1), flat(a if (i + j) % 2 else b), (i * size, y1 - (j + 0.5) * size, -0.05), bevel=0.012)


# ---------------------------------------------------------------- oggetti

def pot(at, size=1.0, color="d9483c", rot=(0, 0, 0), water="7fd0e8", deep=1.5):
    """La pentola, col bordo e i manici; `water` è il colore di quello che c'è dentro."""
    t = empty(at, rot, size)
    c = flat(color, coat=0.7)
    lathe("pentola", [(0, 0), (1.25, 0), (1.35, 0.15), (1.35, deep), (1.48, deep), (1.48, deep + 0.1), (1.25, deep + 0.1), (1.25, 0.2), (0, 0.2)], c, parent=t)
    if water:
        lathe("acqua", [(0, 0), (1.26, 0), (1.26, 0.04), (0, 0.04)], flat(water, coat=0.8), (0, 0, deep - 0.18), parent=t)
    for s in (-1, 1):
        tube("manico", [(s * 1.33, -0.3, deep - 0.25, 0.09), (s * 1.75, -0.25, deep - 0.2, 0.09), (s * 1.75, 0.25, deep - 0.2, 0.09), (s * 1.33, 0.3, deep - 0.25, 0.09)], flat("3a3448", coat=0.5)).parent = t
    return t


def lid(at, size=1.0, rot=(0, 0, 0), color="d9483c"):
    t = empty(at, rot, size)
    lathe("coperchio", [(0, 0.42), (0.6, 0.36), (1.15, 0.16), (1.45, 0.1), (1.45, 0), (0, 0)], flat(color, coat=0.7), parent=t)
    lathe("pomello", [(0, 0.4), (0.12, 0.4), (0.12, 0.55), (0.26, 0.62), (0.22, 0.8), (0, 0.84)], flat("3a3448", coat=0.5), parent=t)


def steam(spots, color="ffffff"):
    """Sbuffi di vapore: (x, y, z, raggio)."""
    for x, y, z, r in spots:
        for dx, dz, q in ((0, 0, 1), (-0.8, -0.35, 0.7), (0.8, -0.3, 0.75), (0.25, 0.65, 0.65)):
            ball("vapore", (x + dx * r, y, z + dz * r), (q * r, q * r * 0.4, q * r), flat(color, glow=1))


def drops(spots, r=0.1, color="7fd0e8"):
    for x, y, z in spots:
        tube("goccia", [(x, y, z - r * 0.3, r), (x, y, z + r * 1.2, r * 0.55), (x, y, z + r * 2.4, 0.01)], flat(color, coat=0.8), per=4, seg=12)


def ladle(at, rot=(0, 0, 0), size=1.0, kind="mestolo", color="c98a4c"):
    """Mestolo, forchetta, coltello o cucchiaio, col manico verso l'alto."""
    t = empty(at, rot, size)
    m = flat(color, coat=0.6)
    if kind == "forchetta":
        for x in (-0.24, -0.08, 0.08, 0.24):
            tube("rebbio", [(x, 0, -0.75, 0.03), (x, 0, -0.1, 0.055)], m, per=2, seg=8).parent = t
        tube("base", [(-0.24, 0, -0.08, 0.06), (0, 0, 0.1, 0.11), (0.24, 0, -0.08, 0.06)], m).parent = t
        tube("manico", [(0, 0, 0.1, 0.09), (0, 0, 0.8, 0.055), (0, 0, 2.4, 0.09)], m).parent = t
    elif kind == "coltello":
        cutout([(-0.05, 0.3), (0.22, 0.3), (0.22, -1.1), (0.1, -1.4), (-0.05, -1.55)], "dfe6f2", thick=0.05, parent=t)
        tube("manico", [(0.06, 0, 0.3, 0.11), (0.06, 0, 1.3, 0.13)], flat("4a2c24", coat=0.4), per=3).parent = t
    elif kind == "cucchiaio":
        ball("conca", (0, 0, -0.35), (0.34, 0.1, 0.46), m).parent = t
        tube("manico", [(0, 0, 0.0, 0.08), (0, 0, 2.2, 0.08)], m, per=2).parent = t
    else:
        lathe("conca", [(0, -0.42), (0.3, -0.36), (0.48, -0.05), (0.5, 0.05), (0.42, 0.02), (0, -0.25)], m, (0, -0.2, 0), parent=t)
        tube("manico", [(0, 0.24, 0, 0.07), (0, 0.27, 0.8, 0.07), (0, 0.27, 2.2, 0.07), (0, 0.05, 2.45, 0.06)], m).parent = t
    return t


def bottle(at, rot=(0, 0, 0), size=1.0, kind="olio"):
    """Olio, aceto, sale o pepe: le figure sull'etichetta dicono cos'è."""
    t = empty(at, rot, size)
    if kind in ("sale", "pepe"):
        lathe("corpo", [(0, 0), (0.42, 0), (0.36, 0.9), (0, 0.9)], flat("f4f6fb" if kind == "sale" else "5a4048", coat=0.6), parent=t)
        lathe("tappo", [(0.36, 0.88), (0.4, 0.95), (0.3, 1.2), (0, 1.28)], flat("b4bccf", coat=0.8), parent=t)
        for x in (-0.12, 0, 0.12):
            ball("foro", (x, -0.28, 1.17), 0.035, flat(INK)).parent = t
        cutout([(0, 0.2), (0.16, 0), (0, -0.2), (-0.16, 0)], "4a90d9" if kind == "sale" else "e2b03a", (0, -0.41, 0.45), parent=t)
        return t
    c = {"olio": "d8c030", "aceto": "8f2440"}[kind]
    lathe("vetro", [(0, 0), (0.42, 0), (0.45, 0.1), (0.45, 1.1), (0.16, 1.55), (0.14, 2.05), (0, 2.05)], flat(c, coat=0.9), parent=t)
    lathe("tappo", [(0, 2.02), (0.18, 2.02), (0.18, 2.2), (0, 2.22)], flat("c98a4c" if kind == "olio" else "2c2030"), parent=t)
    lathe("etichetta", [(0.462, 0.3), (0.462, 0.95)], flat(PAPER), parent=t)
    if kind == "olio":
        for x, z in ((-0.08, 0.58), (0.1, 0.7)):
            ball("oliva", (x, -0.46, z), (0.09, 0.04, 0.12), flat("5f8f34")).parent = t
    else:
        for i, (x, z) in enumerate(((0, 0.5), (-0.09, 0.64), (0.09, 0.64), (0, 0.76), (-0.17, 0.77), (0.17, 0.77))):
            ball("acino", (x, -0.46, z), (0.09, 0.05, 0.09), flat("6a2a8f")).parent = t
    return t


def can(at, rot=(0, 0, 0), size=1.0, color="46b8a4"):
    """L'annaffiatoio, col becco verso +X."""
    t = empty(at, rot, size)
    tin, edge = flat(color, coat=0.7), flat("e8c04a", coat=0.7)
    lathe("annaffiatoio", [(0, 0), (0.95, 0), (0.85, 1.4), (0.72, 1.4), (0.72, 1.3), (0, 1.3)], tin, parent=t)
    for z in (0.12, 1.28):
        lathe("fascia", [(0.9 if z > 1 else 0.98, z - 0.07), (0.93 if z > 1 else 1.0, z), (0.9 if z > 1 else 0.98, z + 0.07)], edge, parent=t)
    tube("becco", [(0.8, 0, 0.35, 0.24), (1.5, 0, 0.85, 0.17), (2.05, 0, 1.5, 0.14)], tin).parent = t
    lathe("rosetta", [(0.12, 0), (0.42, 0.28), (0.42, 0.36), (0, 0.42)], edge, (2.0, 0, 1.42), (0, 42, 0), parent=t)
    tube("manico", [(-0.8, 0, 1.2, 0.09), (-1.45, 0, 1.35, 0.09), (-1.5, 0, 0.65, 0.09), (-0.9, 0, 0.3, 0.09)], tin).parent = t
    tube("manico", [(0.6, 0, 1.38, 0.08), (0.45, 0, 1.95, 0.08), (-0.35, 0, 1.95, 0.08), (-0.6, 0, 1.38, 0.08)], tin).parent = t
    return t


def spray(start, end, n=5, spread=0.5, color="8fdcf8", r=0.05):
    """Zampilli da `start` a `end`, che si allargano."""
    a, b = V(start), V(end)
    for i in range(n):
        q = (i / max(1, n - 1) - 0.5) * 2
        e = b + V((q * spread, 0, 0))
        mid = (a + e) / 2 + V((q * spread * 0.2, 0, 0.25 * abs(b.x - a.x)))
        tube("acqua", [(*(a + V((q * 0.14, -0.02, 0))), r), (*mid, r * 1.2), (*e, r * 0.8)], flat(color, glow=1), per=5, seg=8)
        ball("goccia", e + V((0.05 * q, -0.05, -0.18)), (r * 1.4, r * 1.4, r * 2), flat(color, glow=1))


def puddle(x, y, w, d, color="7fc8ec"):
    for i, (dx, dy, q) in enumerate(((0, 0, 1), (-0.6, 0.12, 0.6), (0.62, -0.1, 0.55))):
        ball("pozza", (x + dx * w, y + dy * d, 0.02 + i * 0.004), (w * q, d * q, 0.05), flat(color, coat=0.7))


def crate(at, rot=(0, 0, 0), size=1.0, w=2.2, d=1.3, h=0.9, color="d9a35c"):
    """La cassetta di legno del mercato, vuota."""
    t = empty(at, rot, size)
    a, b = flat(color), flat("b87a3f")
    for y in (-d / 2, d / 2):
        for i in range(3):
            box("listello", (w, 0.07, h / 3 - 0.05), a, (0, y, h * (i + 0.5) / 3), parent=t, bevel=0.02)
    for x in (-w / 2, w / 2):
        for i in range(3):
            box("listello", (0.07, d, h / 3 - 0.05), a, (x, 0, h * (i + 0.5) / 3), parent=t, bevel=0.02)
        for y in (-d / 2 - 0.05, d / 2 + 0.05):
            box("spigolo", (0.14, 0.07, h + 0.06), b, (x * 0.93, y, h / 2), parent=t, bevel=0.02)
    box("fondo", (w, d, 0.06), b, (0, 0, 0.03), parent=t, bevel=0.01)
    return t


def flame(at, s=1.0, rot=0, y=0.0):
    """Una fiamma da fumetto, in tre strati."""
    x, y0, z = at
    shape = [(-0.42, 0.05), (-0.55, 0.5), (-0.4, 0.95), (-0.34, 0.68), (-0.12, 1.25), (-0.05, 1.75), (0.18, 1.2), (0.3, 0.85), (0.4, 1.1), (0.56, 0.5), (0.4, 0.05), (0, -0.12)]
    for i, (c, q) in enumerate((("f0431e", 1.0), ("ff9a1e", 0.72), ("ffe86a", 0.42))):
        cutout([(a * q, b * q) for a, b in shape], c, (x, y0 - i * 0.05, z), (0, rot, 0), s, glow=1)


def fire_breath(start, end, width=0.7):
    """La fiammata di un drago: da `start` si allarga fino a `end`."""
    a, b = V(start), V(end)
    d = b - a
    ang = -math.degrees(math.atan2(d.z, d.x))
    n = d.length
    for i, (c, q) in enumerate((("f0431e", 1.0), ("ff9a1e", 0.7), ("ffe86a", 0.4))):
        w = width * q
        pts = [(0, -0.08), (n * 0.3, -w * 0.45), (n * 0.62 * (0.7 + 0.3 * q), -w * 0.95), (n * 0.6 * q + n * 0.12, -w * 0.62), (n * (0.45 + 0.5 * q), -w * 0.75), (n * (0.4 + 0.42 * q), -w * 0.3), (n * (0.4 + 0.62 * q), -0.02), (n * (0.4 + 0.4 * q), w * 0.3),
               (n * (0.42 + 0.5 * q), w * 0.8), (n * (0.3 + 0.38 * q), w * 0.6), (n * 0.55 * (0.7 + 0.3 * q), w * 1.0), (n * 0.3, w * 0.5), (0, 0.08)]
        cutout(pts, c, a + V((0, -i * 0.05, 0)), (0, ang, 0), glow=1)


def scarf(front, color="e2382e", v=-0.86, s=1.0, side=1):
    """Una sciarpa attorno al corpo sotto la faccia; `front` è quello che dà `veg`."""
    z = front.c.z + v * front.rz
    half = front.side(z, 1) * 1.04
    c = flat(color)
    q = [front.m @ V((math.cos(a) * half, math.sin(a) * half, z + 0.05 * math.sin(a * 2))) for a in (i * math.tau / 16 for i in range(17))]
    tube("sciarpa", [(*p, 0.17 * s) for p in q], c, per=3)
    a = front.m @ V((side * half * 0.55, -half * 0.9, z))
    tube("capo", [(*a, 0.16 * s), (*(a + V((side * 0.25, -0.12, -0.5)) * s), 0.18 * s), (*(a + V((side * 0.55, -0.1, -0.85)) * s), 0.17 * s)], c, squash=0.5)


def beanie(front, color="4a90d9", band="fffaf0", s=1.0, x=0.0, down=0.25):
    """Il berretto di lana col pompon."""
    p = front.m @ V((x, 0, front.top(x) - down))
    lathe("berretto", [(0.72 * s, 0), (0.68 * s, 0.35 * s), (0.4 * s, 0.72 * s), (0, 0.85 * s)], flat(color), p)
    lathe("risvolto", [(0.68 * s, -0.08 * s), (0.8 * s, 0), (0.8 * s, 0.24 * s), (0.68 * s, 0.3 * s)], flat(band), p)
    ball("pompon", p + V((0, 0, 0.95 * s)), 0.24 * s, flat(band))


def straw_hat(at, s=1.0, rot=(0, 0, 0), band="e2382e"):
    t = empty(at, rot, s)
    lathe("paglia", [(1.35, -0.02), (1.3, 0.05), (0.72, 0.08), (0.62, 0.55), (0.5, 0.68), (0, 0.72)], flat("f2cf62"), parent=t)
    lathe("sotto", [(0, -0.01), (1.35, -0.02)], flat("c99a3a"), parent=t)
    lathe("nastro", [(0.735, 0.1), (0.7, 0.32)], flat(band), parent=t)
    return t


def crow(at, rot=(0, 0, 0), size=1.0, mouth_open=False, wings="chiuse", look=(0, -1, 0), open_=0.8, legs=True):
    """Una cornacchia col becco verso -Y."""
    black, beak = flat("35304e", coat=0.5), flat("f2a52e", coat=0.4)
    with posed(at, rot, size):
        k.lids("453f63", "2c2840")
        k.body("cornacchia", [((0, 0.1, 0.55), (0.42, 0.55, 0.42)), ((0, -0.2, 1.08), (0.34, 0.34, 0.33))], [[(0, 0.4, 0.5, 0.26), (0, 1.0, 0.3, 0.13)]], lambda p, n: mix(rgb("1c1830"), rgb("4f4872"), step(-0.4, 0.7, n.z)), k.skin("piume", 0.5, line="6a5ab0"), soft=4)
        for s in (-1, 1):
            k.eye((s * 0.16, -0.43, 1.18), 0.13, V(look), k.skin("palpebra"), open_, tilt=-18 * s, iris="ffd23a")
            if legs:
                tube("zampa", [(s * 0.16, 0.05, 0.25, 0.045), (s * 0.18, -0.02, 0, 0.045), (s * 0.18, -0.25, -0.03, 0.03)], beak, per=2, seg=8)
        for q in ((0.05, -0.06) if mouth_open else (0.0,)):
            tube("becco", [(0, -0.42, 1.03 + q, 0.12), (0, -0.72, 1.0 + q * 3, 0.07), (0, -0.98, 0.94 + q * 5, 0.015)], beak, per=4)
        k.feathers("ciuffo", [((x, -0.15, 1.36), (x * 2, 0.3, 1), (0, -1, 0.3), 0.32, 0.05, lambda q: rgb("4f4872")) for x in (-0.08, 0, 0.08)], k.skin("ciuffo"), sharp=True)
        for s in (-1, 1):
            if wings == "chiuse":
                ball("ala", (s * 0.4, 0.2, 0.58), (0.1, 0.52, 0.3), black, (-14, 0, 0))
            else:
                k.feathers("ala", [((s * (0.3 + i * 0.2), 0.1, 0.8 + i * 0.09), (s * (0.5 + i * 0.12), 0, 0.25 - (5 - i) * 0.24), (0, -1, 0.2), 0.95 + 0.1 * i, 0.15, lambda q: mix(rgb("2c2840"), rgb("5f578a"), q)) for i in range(6)], k.skin("ala"))
                tube("osso", [(s * 0.25, 0.1, 0.75, 0.15), (s * 0.8, 0.1, 1.05, 0.12), (s * 1.4, 0.1, 1.3, 0.07)], black)


def scarecrow(at=(0, 0, 0), rot=(0, 0, 0), size=1.0, coat="4a78b8", hat=True, face="cucita", arms=True):
    """Lo spaventapasseri: palo, giacca con le toppe, testa di sacco cucita."""
    straw = flat("f0c94a")
    with posed(at, rot, size):
        wood = flat("8a5a3a")
        tube("palo", [(0, 0.1, 0, 0.1), (0, 0.1, 4.2, 0.1)], wood, per=2)
        if arms:
            tube("traversa", [(-2.3, 0.1, 3.05, 0.08), (2.3, 0.1, 3.05, 0.08)], wood, per=2)
        k.body("giacca", [((0, 0, 2.55), (0.72, 0.42, 0.75)), ((0, 0, 1.9), (0.8, 0.45, 0.5))], [[(0, 0, 3.02, 0.36), (s * 1.0, 0, 3.05, 0.33), (s * 1.8, 0, 3.0, 0.36)] for s in ((-1, 1) if arms else ())], lambda p, n: mix(rgb(coat) * 0.4, rgb(coat), step(-0.6, 0.4, n.z + 0.3)), k.skin("giacca", line=coat), soft=5)
        for x, z, c in ((-0.35, 2.0, "e2b03a"), (0.32, 2.6, "e2563a")):
            box("toppa", (0.4, 0.05, 0.4), flat(c), (x, -0.45, z), (8, 10, 0), bevel=0.02)
        for x in ((-1, 1) if arms else ()):
            leaves([((x * 2.05, 0, 3.0), (x, 0.1 * i, -0.5 + i * 0.25), (0, -1, 0.1), 0.7, 0.045) for i in range(-3, 5)], "d8a02e", "ffe27a", sharp=True)
        leaves([((x * 0.2, -0.1, 1.55), (x * 0.18, -0.15, -1), (0, -1, 0), 0.65, 0.06) for x in range(-3, 4)], "d8a02e", "ffe27a", sharp=True)
        ball("testa", (0, 0, 3.85), (0.62, 0.56, 0.66), flat("e0b87a"))
        for s in (-1, 1):
            a = (s * 0.24, -0.53, 3.98)
            for q in (-1, 1):
                tube("croce", [(a[0] - 0.1, a[1], a[2] - 0.1 * q, 0.03), (a[0] + 0.1, a[1], a[2] + 0.1 * q, 0.03)], flat(INK), per=2, seg=6)
        if face == "urlo":
            ball("bocca", (0, -0.5, 3.6), (0.2, 0.1, 0.2), flat(INK))
        else:
            tube("bocca", [(-0.3, -0.5, 3.68, 0.025), (0, -0.56, 3.58, 0.025), (0.3, -0.5, 3.68, 0.025)], flat(INK), seg=6)
            for i in range(-2, 3):
                tube("punto", [(i * 0.12, -0.56, 3.53, 0.02), (i * 0.12, -0.56, 3.68, 0.02)], flat(INK), per=2, seg=6)
        leaves([((x * 0.13, -0.05, 4.25), (x * 0.35, -0.3, 0.1 - abs(x) * 0.25), (0, -1, 0.4), 0.55, 0.05) for x in range(-4, 5)], "d8a02e", "ffe27a", sharp=True)
        if hat:
            straw_hat((0, 0.02, 4.3), 0.8, (0, 6, 0))


def snowman(at, s=1.0, nose=True, hat=True):
    with posed(at, size=s):
        white = flat("ffffff", coat=0.2)
        for z, r in ((0.6, 0.75), (1.55, 0.56), (2.3, 0.42)):
            ball("neve", (0, 0, z), r, white)
        for x in (-0.14, 0.14):
            ball("occhio", (x, -0.38, 2.42), 0.055, flat(INK))
        for z in (1.35, 1.65):
            ball("bottone", (0, -0.55, z), 0.07, flat(INK))
        if nose:
            tube("naso", [(0, -0.38, 2.28, 0.09), (0.05, -0.85, 2.25, 0.01)], flat("ff8a1f"), per=3)
        if hat:
            lathe("cilindro", [(0.55, 0), (0.55, 0.07), (0.34, 0.08), (0.34, 0.6), (0, 0.6)], flat("4a3f63"), (0, 0, 2.62))


def snow(n=60, seed=2):
    rng = random.Random(seed)
    for _ in range(n):
        ball("fiocco", (rng.uniform(-4.5, 4.5), rng.uniform(-1.2, 6), rng.uniform(0.2, 8)), rng.uniform(0.05, 0.11), flat("ffffff", glow=1))


def worm(points, r=0.2, color="f08a9a", eyes=True):
    """Un lombrico; il muso è l'ultimo punto."""
    o = tube("lombrico", [(*p, r * (0.6 if i == 0 else 1)) for i, p in enumerate(points)], flat(color, coat=0.5), per=8)
    p, q = V(points[-1]), V(points[-2])
    d = (p - q).normalized()
    if eyes:
        for s in (-1, 1):
            ball("occhio", p + d * r * 0.4 + V((s * r * 0.45, -r * 0.8, r * 0.35)), r * 0.36, flat("ffffff", coat=0.8))
            ball("pupilla", p + d * r * 0.4 + V((s * r * 0.45, -r * 1.1, r * 0.35)), r * 0.17, flat(INK))
    return o


def snail(at, rot=(0, 0, 0), s=1.0, shell="d9703c", swirl="ffd28a"):
    """Una lumaca che va verso +X, di profilo."""
    with posed(at, rot, s):
        skin_ = flat("c8b87a", coat=0.6)
        tube("corpo", [(-1.9, 0, 0.12, 0.08), (-1.0, 0, 0.2, 0.26), (0.6, 0, 0.26, 0.32), (1.4, 0, 0.6, 0.3), (1.7, 0, 1.25, 0.32)], skin_, squash=0.9)
        for y in (-0.16, 0.16):
            tube("corno", [(1.75, y, 1.45, 0.07), (1.9, y * 1.8, 2.05, 0.055)], skin_)
            ball("occhio", (1.92, y * 1.9, 2.15), 0.18, flat("fbf7ee", coat=0.9))
            ball("pupilla", (2.0, y * 1.9 - 0.13, 2.15), 0.09, flat(INK))
        tube("sorriso", [(1.72, -0.31, 1.12, 0.03), (1.85, -0.27, 1.05, 0.03), (1.97, -0.17, 1.12, 0.03)], flat(INK), seg=6)
        ball("guscio", (-0.35, 0, 1.25), (1.15, 0.62, 1.1), flat(shell, coat=0.6))
        tube("spirale", [(-0.35 + 0.95 * q * math.cos(a), -0.62 * math.sqrt(max(0, 1 - 0.75 * q * q)) - 0.02, 1.25 + 0.92 * q * math.sin(a), 0.055) for a, q in ((i * 0.42, 1 - i / 34) for i in range(33))], flat(swirl), per=3, seg=8)


def wheel(at, r=0.6, rot=(90, 0, 0), color="e2382e", parent=None, spokes=6):
    t = empty(at, rot)
    t.parent = parent
    tube("gomma", [(math.cos(a) * r, math.sin(a) * r, 0, 0.1) for a in (i * math.tau / 20 for i in range(21))], flat("3a3448"), per=3, seg=10).parent = t
    ball("mozzo", (0, 0, 0), (0.13, 0.13, 0.12), flat(color)).parent = t
    for i in range(spokes):
        a = i * math.tau / spokes
        tube("raggio", [(0, 0, 0, 0.035), (math.cos(a) * r, math.sin(a) * r, 0, 0.035)], flat(color), per=1, seg=6).parent = t


def milestone(at, s=1.0):
    """La pietra del chilometro zero, con lo zero."""
    t = empty(at, (0, 0, 0), s)
    box("pietra", (1.15, 0.5, 1.5), flat("f4f0e6"), (0, 0, 0.75), parent=t, bevel=0.06)
    lathe("cima", [(0, -0.25), (0.575, -0.25), (0.575, 0.25), (0, 0.25)], flat("e2382e"), (0, 0, 1.5), (90, 0, 0), parent=t)
    tube("zero", [(0.22 * math.cos(a), -0.28, 0.85 + 0.33 * math.sin(a), 0.06) for a in (i * math.tau / 16 for i in range(17))], flat(INK), per=3, seg=8).parent = t


def cloche(at, s=1.0, rot=(0, 0, 0)):
    t = empty(at, rot, s)
    lathe("campana", [(1.5, 0), (1.48, 0.1), (1.35, 0.7), (0.85, 1.2), (0, 1.38)], flat("cfd6e6", coat=0.9), parent=t)
    ball("pomello", (0, 0, 1.52), 0.18, flat("f0b93a", coat=0.9)).parent = t


# ---------------------------------------------------------------- i luoghi

STORM = ("5a5f8f", "7a7fb0", "3f4470")


def orto(when="temporale", wave=0.0, plants=True, fence_=True, seed=1, skip=1.0):
    """L'orto a solchi: sotto il temporale, al sole, al tramonto o di notte."""
    tint = {"temporale": "5f66a0", "sole": "8fd8f4", "tramonto": "ffb45e", "notte": "2a2f6e"}[when]
    sky(tint)
    rng = random.Random(seed)
    if when == "temporale":
        for x, z, s, c in ((-3.0, 9.3, 1.5, "3f4478"), (2.6, 9.8, 1.7, "3f4478"), (-0.4, 9.9, 1.3, "4a5088"), (-4.2, 7.9, 0.9, "7a80b4"), (4.0, 8.2, 1.0, "7a80b4")):
            cloud(x, z, s, c)
        bolt(-2.6 if seed % 2 else 2.8, 6.4, 1.15, y=8.4, rot=-8)
        rain(46, seed)
        hills("4f7f58", "3f6a52", "4a5a80")
    elif when == "sole":
        ball("sole", (3.0, 8.7, 8.9), (1.0, 0.1, 1.0), flat("ffe04a", glow=1))
        for i in range(12):
            a = i * math.tau / 12
            tube("raggio", [(3.0 + math.cos(a) * 1.25, 8.7, 8.9 + math.sin(a) * 1.25, 0.08), (3.0 + math.cos(a) * 1.7, 8.7, 8.9 + math.sin(a) * 1.7, 0.03)], flat("ffe04a", glow=1), per=1, seg=6)
        cloud(-2.8, 8.4 + rng.uniform(-0.6, 0.8), 1.0)
        hills()
    elif when == "tramonto":
        ball("sole", (-1.6, 8.7, 3.9), (1.9, 0.1, 1.9), flat("ff6f4a", glow=1))
        for x, z, s in ((2.8, 8.6, 1.0), (-3.2, 7.6, 0.8), (0.6, 9.8, 0.7)):
            cloud(x, z, s, "ffd89a")
        hills("a8783a", "8a5a3f", "c97a5a")
    else:
        ball("luna", (2.7, 8.7, 8.8), (0.95, 0.1, 0.95), flat("fff0a8", glow=1))
        for _ in range(24):
            ball("stella", (rng.uniform(-5, 5), 8.8, rng.uniform(4.5, 10.5)), rng.uniform(0.04, 0.09), flat("fff8d8", glow=1))
        hills("2f5f5a", "284a55", "3a4a80")
    dark = when in ("temporale", "notte")
    furrows("6a4238" if dark else "8a5238", "8a5640" if dark else "b06c42", wave, plants, seed=seed, skip=skip)
    if fence_:
        fence(5.2, "b8b4d0" if dark else "f8ecd0")


def campo(when="oro"):
    """Il campo di grano dello spaventapasseri: al tramonto, di giorno, nel cielo rosa o con la luna."""
    tint, sun, puff, far, x0, z0, r0 = {"oro": ("ffd07a", "fff0a0", "fff2d0", "c9825a", 2.4, 6.4, 1.5), "giorno": ("8fdcf4", "fff04a", "ffffff", "8fb8a0", -2.6, 9.0, 0.9),
                                        "rosa": ("f8a0b0", "ffe0a0", "ffd4dc", "9a6a9a", -1.7, 4.6, 1.9), "notte": ("343a80", "fff4c0", "4f5598", "3f4a88", 2.5, 8.6, 1.0)}[when]
    sky(tint)
    ball("sole", (x0, 8.7, z0), (r0, 0.1, r0), flat(sun, glow=1))
    for x, z, s in ((-2.8 if x0 > 0 else 2.6, 8.9, 1.1), (3.6 if x0 > 0 else -3.8, 9.6 if x0 > 0 else 7.6, 0.7)):
        cloud(x, z, s, puff)
    if when == "notte":
        for i in range(18):
            ball("stella", (-4.6 + (i * 2.63) % 9, 8.8, 5 + (i * 1.71) % 5.5), 0.06, flat("fff8d8", glow=1))
    hills("d8a03a", "c08a34", far)
    box("terra", (30, 26, 0.3), flat("c98f3f"), (0, 4, -0.17), bevel=0.01)
    rng = random.Random(4)
    rows = []
    for j in range(9):
        for i in range(34):
            x = -6 + i * 0.36 + rng.uniform(-0.12, 0.12)
            rows.append(((x, 1.7 + j * 0.62, 0), (rng.uniform(-0.12, 0.2), -0.05, 1), (0, -1, 0), rng.uniform(1.0, 1.55), 0.07))
    for i in range(20):
        rows.append(((rng.choice((-1, 1)) * rng.uniform(2.0, 3.4), rng.uniform(-1.5, 1.4), 0), (rng.uniform(-0.2, 0.2), -0.05, 1), (0, -1, 0), rng.uniform(0.5, 1.0), 0.07))
    leaves(rows, "b8782a", "ffd95a", sharp=True)


def serra():
    """La serra: vetri, bancali di vasi e una pianta che sale."""
    sky("bfeaf0", 6.0)
    cloud(-2.6, 7.6, 0.9, y=5.8)
    cloud(2.2, 5.9, 0.7, y=5.8)
    for x, r, h, c in ((-4, 3.6, 2.4, "8fc46a"), (3.4, 4, 2.9, "7fb45a")):
        ball("cespuglio", (x, 5.4, 0), (r, 0.3, h), flat(c))
    white = flat("f4fbf4", coat=0.4)
    for x in (-4.2, -2.1, 0, 2.1, 4.2):
        box("montante", (0.13, 0.13, 9), white, (x, 2.4, 4.5), bevel=0.02)
        tube("arco", [(x, 2.4, 6.2, 0.07), (x * 0.9, 0.5, 7.6, 0.07), (x * 0.8, -2, 8.4, 0.07)], white, per=4, seg=8)
    for z in (1.5, 3.1, 4.7, 6.2):
        box("traversa", (9, 0.12, 0.11), white, (0, 2.38, z), bevel=0.02)
    for x, z in ((-3.3, 5.3), (-1.2, 3.8), (0.8, 5.3), (3.0, 3.8)):
        for q in (0, 0.22):
            tube("riflesso", [(x + q - 0.25, 2.3, z - 0.35, 0.03), (x + q + 0.25, 2.3, z + 0.35, 0.03)], flat("ffffff", glow=1), per=1, seg=6)
    floor("d8cfc0", "b8ae9f", 2.4, 1.1)
    for s in (-1, 1):
        box("bancale", (2.0, 1.0, 0.12), flat("a8733f"), (s * 2.8, 1.7, 1.5), bevel=0.02)
        for q in (-0.8, 0.8):
            box("gamba", (0.12, 0.8, 1.45), flat("8a5a34"), (s * 2.8 + q, 1.7, 0.72), bevel=0.02)
        for i in range(3):
            x = s * 2.8 - 0.65 + i * 0.65
            lathe("vaso", [(0, 0), (0.2, 0), (0.3, 0.45), (0, 0.42)], flat("d9683c"), (x, 1.5, 1.56), seg=24)
            sprout((x, 1.5, 1.95), 0.75, i + s * 3)


def mercato(awning=("e2382e", "fff6e4")):
    """Il banco del mercato: tenda a strisce, cassette piene, la bilancia."""
    sky("f7dfb0", 7.0)
    for x, w, h, c in ((-4.3, 2.8, 8, "e8a07a"), (-1.6, 2.4, 6.8, "f0c890"), (1.2, 2.9, 7.6, "d98f7a"), (4.2, 2.8, 7, "e8c08a")):
        box("palazzo", (w, 0.3, h), flat(c), (x, 6.5, h / 2), bevel=0.02)
        for q in (-0.6, 0.6):
            for j in range(3):
                box("finestra", (0.55, 0.1, 0.8), flat("7fa8b8"), (x + q, 6.3, h - 1.1 - j * 1.6), bevel=0.02)
    floor("c9bfb4", "b0a59c", 6.0, 1.3)
    for i in range(-5, 6):
        cutout([(-0.36, 1.2), (0.36, 1.2), (0.36, 0.1), (0.2, -0.12), (0, -0.2), (-0.2, -0.12), (-0.36, 0.1)], awning[i % 2], (i * 0.72, 1.0, 6.1), (-38, 0, 0), thick=0.05)
    for x in (-3.3, 3.3):
        tube("palo", [(x, 1.4, 0, 0.08), (x, 1.4, 6.6, 0.08)], flat("8a5a3a"), per=2)
    box("banco", (6.8, 1.5, 0.16), flat("b87a3f"), (0, 2.3, 2.0), bevel=0.03)
    box("telo", (6.8, 0.08, 1.9), flat("4f9a6a"), (0, 1.58, 1.0), bevel=0.02)
    rng = random.Random(5)
    for x, c, r in ((-2.6, "f2583a", 0.24), (0.0, "ffd23a", 0.26), (2.55, "8f63ea", 0.24)):
        crate((x, 2.1, 2.1), (22, 0, 0), 0.95, 2.2, 1.0, 0.6)
        for i in range(12):
            ball("merce", (x - 0.8 + (i % 6) * 0.32, 1.95 + (i // 6) * 0.42, 2.75 + (i // 6) * 0.2), r, flat(c, coat=0.7))


def capanno(day=True):
    """Il capanno degli attrezzi."""
    planks()
    floor("a87a4f", "966a42", 1.7, 1.2)
    box("telaio", (2.2, 0.2, 1.9), flat("f4e4c0"), (-1.9, 1.62, 5.0), bevel=0.04)
    box("vetro", (1.85, 0.1, 1.55), flat("9fe0f0" if day else "2f3a78", glow=1), (-1.9, 1.52, 5.0), bevel=0.02)
    for s in ((0.09, 0.1, 1.6), (1.9, 0.1, 0.09)):
        box("croce", s, flat("f4e4c0"), (-1.9, 1.45, 5.0), bevel=0.01)
    steel, wood = flat("b8c0d0", coat=0.7), flat("d9a35c")
    box("rastrelliera", (3.4, 0.14, 0.2), flat("7a4a2c"), (1.7, 1.55, 5.9), bevel=0.02)
    tube("manico", [(0.7, 1.4, 5.8, 0.06), (0.7, 1.4, 3.3, 0.06)], wood, per=2)
    box("rastrello", (0.95, 0.1, 0.12), steel, (0.7, 1.4, 3.3), bevel=0.02)
    for i in range(6):
        tube("dente", [(0.3 + i * 0.16, 1.4, 3.28, 0.03), (0.3 + i * 0.16, 1.36, 2.98, 0.015)], steel, per=1, seg=6)
    tube("manico", [(1.9, 1.4, 5.8, 0.07), (1.9, 1.4, 3.9, 0.07)], wood, per=2)
    cutout([(-0.32, 0.5), (0.32, 0.5), (0.3, -0.25), (0, -0.62), (-0.3, -0.25)], "b8c0d0", (1.9, 1.36, 3.5), thick=0.08)
    tube("falce", [(2.9, 1.4, 5.7, 0.07), (2.85, 1.4, 5.0, 0.07)], wood, per=2)
    tube("lama", [(2.85, 1.4, 5.0, 0.08), (2.35, 1.4, 4.6, 0.09), (2.4, 1.4, 4.0, 0.07), (2.85, 1.4, 3.75, 0.01)], steel, squash=0.4)
    for x, z, c in ((-2.9, 0, "d9683c"), (-2.9, 0.62, "d9683c"), (2.85, 0, "e0a03c")):
        lathe("vaso", [(0, 0), (0.42, 0), (0.58, 0.75), (0.66, 0.75), (0.66, 0.92), (0, 0.9)], flat(c), (x, 0.9, z))


def fire(x, y, z):
    for i in range(9):
        a = i * math.tau / 9
        tube("gas", [(x + math.cos(a) * 0.55, y + math.sin(a) * 0.4, z, 0.07), (x + math.cos(a) * 0.68, y + math.sin(a) * 0.5, z + 0.28, 0.01)], flat("4ab8ff", glow=1), per=1, seg=8)


def cucina(seed=1, a="fff4dc", b="f2a87a", shelf=True):
    """La cucina: piastrelle, mensola coi barattoli, mestoli appesi e il piano dei fornelli (z = 0)."""
    tiles(a, b, 2.6, seed=seed)
    box("piano", (18, 8.4, 0.3), flat("d8d2de", coat=0.5), (0, -1.6, -0.17), bevel=0.04)
    if shelf:
        box("mensola", (7.4, 0.7, 0.14), flat("b87a3f"), (0, 2.2, 5.5), bevel=0.03)
        rng = random.Random(seed)
        x = -2.9
        while x < 3:
            c, h = rng.choice(("e2563a", "f2c230", "6fb04a", "4a90d9", "c9683c")), rng.uniform(0.6, 1.0)
            lathe("barattolo", [(0, 0), (0.3, 0), (0.32, h - 0.1), (0.24, h), (0, h)], flat(c, coat=0.8), (x, 2.15, 5.58))
            lathe("tappo", [(0, h), (0.28, h), (0.28, h + 0.12), (0, h + 0.12)], flat(PAPER), (x, 2.15, 5.58))
            x += rng.uniform(0.75, 1.0)
        tube("barra", [(-3.4, 2.3, 5.0, 0.05), (3.4, 2.3, 5.0, 0.05)], flat("b4bccf", coat=0.8), per=2)
        for x, q in ((-2.7, "mestolo"), (-2.0, "forchetta"), (2.1, "cucchiaio"), (2.8, "mestolo")):
            ladle((x, 2.2, 2.9), (0, 0, 0), 0.85, q, "b4bccf")


def fornello(x=0.0, y=-0.3, lit=True, s=1.0):
    """Un fornello acceso sotto quello che c'è in (x, y)."""
    iron = flat("3a3448", coat=0.4)
    lathe("bruciatore", [(0, 0), (0.62 * s, 0), (0.55 * s, 0.16), (0, 0.18)], iron, (x, y, 0))
    for q in (0, 90):
        box("griglia", (3.0 * s, 0.12, 0.1), iron, (x, y, 0.42), (0, 0, q + 45), bevel=0.02)
    if lit:
        fire(x, y, 0.14)


def frigo():
    """Dentro il frigo: ripiani di vetro, uova, latte, formaggio e una luce gelata."""
    ice, white = flat("c8ecf6", coat=0.3), flat("f2fbff", coat=0.4)
    box("fondo", (9, 0.2, 14), ice, (0, 2.6, 5), bevel=0.01)
    for s in (-1, 1):
        box("fianco", (0.4, 6, 14), white, (s * 3.75, 0, 5), bevel=0.1).visible_shadow = False
    box("base", (9, 7, 0.3), white, (0, -0.5, -0.17), bevel=0.05)
    for z in (4.6, 7.2):
        box("ripiano", (7.2, 2.0, 0.12), flat("a8dcec", coat=0.8), (0, 1.7, z), bevel=0.03).visible_shadow = False
        box("bordo", (7.2, 0.1, 0.2), white, (0, 0.68, z), bevel=0.03).visible_shadow = False
    lathe("lampadina", [(0, 0), (0.45, 0), (0.4, 0.16), (0, 0.2)], flat("fff8c0", glow=1), (0, 2.45, 6.4), (90, 0, 0))
    # sul ripiano: uova, formaggio, vasetti
    box("portauova", (2.2, 0.8, 0.25), flat("b8a89a"), (-2.1, 1.4, 4.8), bevel=0.05)
    for i in range(4):
        ball("uovo", (-2.9 + i * 0.52, 1.3, 5.1), (0.21, 0.21, 0.29), flat("f4d8b8", coat=0.3))
    o = cutout([(-0.8, 0), (0.8, 0), (0.8, 0.75)], "ffd23a", (0.4, 1.4, 4.68), thick=0.7)
    for x, z in ((0.35, 0.2), (0.62, 0.42), (0.05, 0.12)):
        ball("buco", (0.4 + x, 1.04, 4.68 + z), (0.09, 0.05, 0.09), flat("d89a1e"))
    for x, c in ((1.9, "e2382e"), (2.6, "8f63ea")):
        lathe("vasetto", [(0, 0), (0.28, 0), (0.3, 0.7), (0.24, 0.8), (0, 0.8)], flat(c, coat=0.9), (x, 1.4, 4.66))
        lathe("tappo", [(0, 0), (0.29, 0), (0.29, 0.14), (0, 0.14)], flat("f4d04a"), (x, 1.4, 5.46))
    # il cartone del latte, con la mucca
    t = empty((-2.65, 0.9, 0), (0, 0, 12), 1.0)
    box("latte", (1.15, 1.1, 2.3), flat("fffaf0"), (0, 0, 1.15), parent=t, bevel=0.03)
    cutout([(-0.57, 0), (0.57, 0), (0, 0.55)], "4a90d9", (0, 0, 2.3), thick=1.1, parent=t)
    box("fascia", (1.17, 1.12, 0.5), flat("4a90d9"), (0, 0, 0.3), parent=t, bevel=0.02)
    for x, z, r in ((-0.2, 1.5, 0.22), (0.25, 1.2, 0.17), (0.15, 1.8, 0.14)):
        ball("macchia", (x, -0.55, z), (r, 0.03, r * 0.85), flat(INK)).parent = t
    for x in (-3.2, -1.2, 1.4, 3.1):
        tube("ghiacciolo", [(x, 0.62, 4.5, 0.09), (x, 0.62, 4.0, 0.015)], flat("ffffff", coat=0.9), per=2, seg=8)


def compost(night=False):
    """La compostiera: assi, bucce, torsoli e lombrichi."""
    sky("9fd8c0" if not night else "2f3a6e")
    hills("6fa84a", "5a9448", "8fc0a0")
    fence(5.2)
    box("terra", (30, 26, 0.3), flat("7fa84a"), (0, 4, -0.17), bevel=0.01)
    for i in range(3):
        box("asse", (7.6, 0.16, 0.85), flat(("a8733f", "97642f", "b87f48")[i]), (0, 1.9, 0.5 + i * 0.98), (0, (-1, 0.5, -0.6)[i], 0), bevel=0.03)
    for x in (-3.0, 0, 3.0):
        box("palo", (0.3, 0.3, 3.6), flat("7a4a2c"), (x, 1.75, 1.7), bevel=0.04)
    rng = random.Random(7)
    ball("mucchio", (0, 0.9, -0.6), (4.6, 1.6, 1.5), flat("6a4432"))
    for i in range(60):
        x, y = rng.uniform(-3.4, 3.4), rng.uniform(-0.9, 1.0)
        z = -0.6 + 1.5 * math.sqrt(max(0.16, 1 - (x / 4.6) ** 2 - ((y - 0.9) / 1.6) ** 2))
        ball("resto", (x, y, max(0.05, z)), (rng.uniform(0.12, 0.3), 0.14, 0.09), flat(rng.choice(("c98a3c", "8fb04a", "e2763a", "f0d9a0", "7a5a3a", "d94a3a"))), (rng.uniform(-30, 30), rng.uniform(-40, 40), rng.uniform(0, 180)))
    apple_core((-2.35, -1.5, 0.15), (0, 70, 20))
    peel((2.3, -1.6, 0.25))
    for x, y, z in ((-2.0, 0.0, 3.6), (1.9, 0.1, 4.6), (2.5, 0.2, 3.7), (-2.6, 0.2, 5.0)):
        ball("mosca", (x, y, z), 0.09, flat(INK))
        for s in (-1, 1):
            ball("ala", (x + s * 0.1, y, z + 0.1), (0.1, 0.03, 0.06), flat("e8f4ff", glow=1), (0, s * -30, 0))


def apple_core(at, rot=(0, 0, 0), s=1.0):
    t = empty(at, rot, s)
    lathe("torsolo", [(0, -0.42), (0.3, -0.42), (0.34, -0.25), (0.13, 0), (0.34, 0.25), (0.3, 0.42), (0, 0.4)], flat("fff0c0"), parent=t)
    for z in (-0.36, 0.36):
        lathe("buccia", [(0, -0.1), (0.3, -0.1), (0.36, 0.08), (0, 0.1)], flat("e2382e", coat=0.5), (0, 0, z), parent=t)
    tube("picciolo", [(0, 0, 0.4, 0.03), (0.06, 0, 0.7, 0.03)], flat("7a4a2c"), per=2, seg=6).parent = t


def peel(at, s=1.0):
    p = V(at)
    for a in (0, 90, 180, 270):
        d = V((math.cos(math.radians(a + 20)), math.sin(math.radians(a + 20)) * 0.8, 0)) * s
        tube("buccia", [(*(p + V((0, 0, 0.1 * s))), 0.12 * s), (*(p + d * 0.42 + V((0, 0, 0.05 * s))), 0.1 * s), (*(p + d * 0.75 + V((0, 0, -0.16 * s))), 0.04 * s)], flat("ffd23a"), squash=0.5)


def pozzo(hose=True):
    """L'angolo dell'acqua: muretto, rubinetto, tubo arrotolato e pozzanghere."""
    sky("a8e4f0", 6)
    for x, r, h, c in ((-3.6, 3.0, 4.6, "7fbf5a"), (3.2, 3.4, 5.2, "6fb052"), (0, 3, 4.0, "8fcf6a")):
        ball("siepe", (x, 4.8, 0.5), (r, 0.5, h), flat(c))
    box("prato", (30, 20, 0.3), flat("8fcf5a"), (0, 2, -0.17), bevel=0.01)
    rng = random.Random(3)
    for j in range(7):
        for i in range(-5, 6):
            box("mattone", (0.98, 0.5, 0.42), flat(rng.choice(("d9825a", "c96f4c", "e39a70"))), (i * 1.02 + (j % 2) * 0.51, 2.2, 0.22 + j * 0.45), bevel=0.04)
    box("copertina", (12, 0.75, 0.2), flat("e8dcc8"), (0, 2.2, 3.35), bevel=0.05)
    brass = flat("f0b93a", coat=0.8)
    tube("rubinetto", [(2.2, 1.95, 2.3, 0.13), (2.2, 1.5, 2.3, 0.13), (2.2, 1.35, 2.2, 0.13), (2.2, 1.35, 1.9, 0.12)], brass, per=4)
    box("chiave", (0.7, 0.12, 0.14), flat("e2382e", coat=0.6), (2.2, 1.55, 2.62), bevel=0.05)
    if hose:
        for i in range(3):
            tube("gomma", [(-2.5 + math.cos(a) * 0.72, 1.7 - i * 0.12, 2.0 + math.sin(a) * 0.72, 0.09) for a in (q * math.tau / 16 for q in range(17))], flat("3fa85a", coat=0.6), per=3, seg=10)
    puddle(1.9, -1.7, 0.75, 0.45)
    rows = []
    for i in range(60):
        rows.append(((rng.uniform(-3.4, 3.4), rng.uniform(-2.6, 1.8), 0), (rng.uniform(-0.4, 0.4), 0, 1), (0, -1, 0), rng.uniform(0.2, 0.42), 0.045))
    leaves(rows, "4f9a3a", "b0e86a", sharp=True)


def tavola(cloth=("e2483c", "fff6ea"), wall_="8fc8b8"):
    """La tavola apparecchiata: tovaglia a quadri (z = 0) e la sala sfocata dietro."""
    box("parete", (20, 0.2, 14), flat(wall_), (0, 5, 5), bevel=0.01)
    for x in (-3.0, 3.0):
        box("quadro", (1.9, 0.12, 1.5), flat("8a5a3a"), (x, 4.85, 5.6), bevel=0.03)
        box("tela", (1.6, 0.1, 1.2), flat("ffe8b0"), (x, 4.78, 5.6), bevel=0.02)
        for q, c in ((-0.35, "f2583a"), (0.1, "ffb52e"), (0.45, "6fb04a")):
            ball("frutto", (x + q, 4.72, 5.45), (0.28, 0.05, 0.28), flat(c))
    tube("filo", [(0, 3.5, 7.0, 0.03), (0, 3.5, 12, 0.03)], flat(INK), per=1, seg=6)
    lathe("lume", [(0.95, 0), (0.9, 0.08), (0.25, 0.7), (0, 0.72)], flat("ffb52e"), (0, 3.5, 6.4))
    ball("luce", (0, 3.5, 6.4), 0.26, flat("fff8c0", glow=1))
    for i in range(-8, 9):
        for j in range(12):
            box("quadretto", (0.78, 0.78, 0.1), flat(cloth[(i + j) % 2]), (i * 0.78, 3.4 - j * 0.78, -0.06), bevel=0.004)


def bowl(at, s=1.0, color="4a90d9", band="fffaf0", rot=(0, 0, 0)):
    t = empty(at, rot, s)
    lathe("insalatiera", [(0, 0), (0.7, 0), (1.35, 0.5), (1.75, 1.25), (1.62, 1.28), (1.2, 0.6), (0, 0.25)], flat(color, coat=0.7), parent=t)
    lathe("fascia", [(1.56, 0.8), (1.7, 1.08)], flat(band, coat=0.6), parent=t)
    return t


def neve():
    """L'orto d'inverno, sotto la neve."""
    sky("a8c4ec")
    for x, z, s in ((-2.8, 9.0, 1.2), (3.0, 8.4, 1.0)):
        cloud(x, z, s, "dfeafc")
    for x, y, r, h, c in ((-6, 8.6, 6, 2.9, "c4d8f4"), (5, 8.7, 7, 3.6, "b4ccf0"), (0.5, 8.2, 7, 1.9, "e4effc")):
        ball("collina", (x, y, 0), (r, 0.3, h), flat(c))
    box("neve", (30, 26, 0.3), flat("f4f9ff"), (0, 4, -0.17), bevel=0.01)
    for i in range(-3, 4):
        ball("mucchio", (i * 1.5, 2.6 + (i % 2) * 0.6, -0.1), (0.95, 0.6, 0.35), flat("ffffff"))
    fence(5.0, "b88a6a")
    for i in range(-14, 15):
        ball("neve", (i * 0.62 - 0.03, 5.0, 1.55), (0.28, 0.16, 0.13), flat("ffffff"))
    for x, y, s in ((-3.1, 6.2, 1.2), (3.4, 6.4, 1.0)):
        for j in range(3):
            lathe("abete", [(0, 1.5), (0.95 - j * 0.24, 0), (0, 0)], flat("3f8068"), (x, y, (0.6 + j * 0.95) * s))
            lathe("neve", [(0, 1.55), (0.5 - j * 0.12, 0.72), (0, 0.7)], flat("ffffff"), (x, y, (0.6 + j * 0.95) * s))
    snow()


def spiaggia():
    """La spiaggia d'agosto."""
    sky("6fd0f4")
    ball("sole", (-2.8, 8.7, 8.8), (1.0, 0.1, 1.0), flat("fff04a", glow=1))
    cloud(2.4, 9.0, 0.9)
    box("mare", (34, 0.2, 5.2), flat("2f9fd8", glow=1), (0, 8.4, 1.2), bevel=0.01)
    rng = random.Random(2)
    for i in range(16):
        x, z = rng.uniform(-6, 6), rng.uniform(1.6, 3.5)
        tube("onda", [(x - 0.4, 8.2, z, 0.03), (x, 8.2, z + 0.08, 0.05), (x + 0.4, 8.2, z, 0.03)], flat("d8f6ff", glow=1), seg=6)
    cutout([(-0.8, 0), (0.8, 0), (0.55, -0.35), (-0.55, -0.35)], "e2382e", (3.2, 8.1, 4.0), glow=1)
    cutout([(0, 0.05), (0.75, 0.1), (0, 1.5)], "ffffff", (3.2, 8.1, 4.0), glow=1)
    box("sabbia", (34, 26, 0.3), flat("f6dc9a"), (0, -4.6, -0.17), bevel=0.01)
    box("riva", (34, 0.5, 0.06), flat("ffffff", glow=1), (0, 8.0, 0.02), bevel=0.02)
    for i in range(22):
        ball("sassolino", (rng.uniform(-3.4, 3.4), rng.uniform(-2.8, 4), 0.0), (0.07, 0.06, 0.04), flat(rng.choice(("ffffff", "e8a87a", "c9a860"))))


def autunno():
    """Il viale d'autunno, con le foglie che cadono."""
    sky("ffe0a8")
    hills("d8803a", "c9682e", "e0a860")
    box("terra", (30, 26, 0.3), flat("c98a4a"), (0, 4, -0.17), bevel=0.01)
    for x, y, s, c in ((-3.0, 3.4, 1.7, "e2602e"), (3.1, 3.8, 1.8, "f0a02e"), (0.8, 6.8, 1.5, "d8482e")):
        tree(x, y, s, c, "6a4438")
    rng = random.Random(8)
    for i in range(46):
        air = i < 16
        p = (rng.uniform(-3.4, 3.4), rng.uniform(-2.4, 2.8), rng.uniform(1, 7) if air else 0.04)
        cutout([(0, -0.22), (0.17, -0.05), (0.1, 0.1), (0, 0.26), (-0.1, 0.1), (-0.17, -0.05)], rng.choice(("e2482e", "f2a02e", "ffd04a", "c9602e")), p, (rng.uniform(-40, 40) if air else 90, rng.uniform(0, 360), rng.uniform(0, 180)), 1.0, 0.03)


def ring(a="4a5aa8", ropes=("e2382e", "fffaf0", "4a90d9")):
    """Il quadrato del pugilato, col pubblico al buio."""
    sky("3a3468", 6)
    rng = random.Random(6)
    for j in range(4):
        for i in range(-7, 8):
            ball("pubblico", (i * 0.85 + (j % 2) * 0.4, 5.6 - j * 0.3, 4.2 - j * 0.85), (0.38, 0.2, 0.45), flat(rng.choice(("4f4688", "5a509a", "453c78"))))
    for x in (-2.6, 2.6):
        cutout([(-0.35, 0), (0.35, 0), (2.4 * -x / 2.6 + 1.6, -9), (2.4 * -x / 2.6 - 1.6, -9)], "5a549a", (x, 5.0, 10.5), glow=1)
    box("tappeto", (14, 9, 0.3), flat("e8dcc8"), (0, 0, -0.17), bevel=0.02)
    for i, z in enumerate((1.4, 2.3, 3.2)):
        tube("corda", [(-7, 2.4, z, 0.08), (0, 2.5, z - 0.06, 0.08), (7, 2.4, z, 0.08)], flat(ropes[i]), per=4)
    for x, c in ((-3.0, "e2382e"), (3.0, "4a90d9")):
        tube("palo", [(x, 2.4, 0, 0.14), (x, 2.4, 3.7, 0.14)], flat("b4bccf", coat=0.6), per=2)
        box("angolo", (0.5, 0.4, 2.4), flat(c, coat=0.4), (x, 2.2, 2.3), bevel=0.08)


def fiera(c=("e2382e", "ffd23a")):
    """La sagra di paese: festoni di bandierine e tende."""
    sky("8fdcd8")
    cloud(-2.4, 9.2, 1.0)
    hills("8fcf5a", "7fbf52", "a8d8b0")
    box("prato", (30, 26, 0.3), flat("9fd866"), (0, 4, -0.17), bevel=0.01)
    for x, a in ((-3.3, c[0]), (3.4, "4a90d9")):
        for i in range(-3, 4):
            cutout([(-0.24, 0), (0.24, 0), (0.24, 2.3), (-0.24, 2.3)], a if i % 2 else "fffaf0", (x + i * 0.48, 5.0, 0))
        cutout([(-2.0, 0), (2.0, 0), (0, 1.7)], a, (x, 4.9, 2.3))
        cutout([(0, 0), (0.7, 0.2), (0, 0.42)], "ffd23a", (x, 4.9, 4.0))
    for y, z0, dip in ((1.6, 7.0, 0.7), (3.2, 6.3, 0.6)):
        line = lambda x: z0 - dip * (1 - (x / 4.5) ** 2)  # noqa: E731
        tube("filo", [(x * 0.9, y, line(x * 0.9), 0.02) for x in range(-5, 6)], flat(INK), seg=5)
        for i in range(-8, 9):
            x = i * 0.52
            cutout([(-0.2, 0), (0.2, 0), (0, -0.5)], ("e2382e", "ffd23a", "4a90d9", "4fae5c")[i % 4], (x, y - 0.03, line(x)))


def podium(x=0.0, y=0.0, h=1.2):
    box("podio", (2.6, 1.8, h), flat("ffd23a", coat=0.4), (x, y, h / 2), bevel=0.05)
    box("podio", (2.2, 1.7, h * 0.6), flat("cfd6e6", coat=0.4), (x - 2.35, y, h * 0.3), bevel=0.05)
    box("podio", (2.2, 1.7, h * 0.42), flat("d98a5a", coat=0.4), (x + 2.35, y, h * 0.21), bevel=0.05)
    cutout([(math.cos(a) * r, math.sin(a) * r) for a, r in ((math.pi / 2 + i * math.pi / 5, 0.42 if i % 2 == 0 else 0.18) for i in range(10))], "fffaf0", (x, y - 0.93, h * 0.5))


def sottoterra():
    """Sotto terra, in sezione: radici, sassi, lombrichi; in alto l'erba e uno spicchio di cielo."""
    sky("8fd8f4")
    box("terra", (24, 0.4, 20), flat("8a5238"), (0, 2.2, -4.1), bevel=0.02)
    box("strato", (24, 0.3, 1.0), flat("5a3428"), (0, 2.05, 5.55), bevel=0.02)
    rows, rng = [], random.Random(5)
    for i in range(70):
        rows.append(((-5 + i * 0.145, 2.0, 5.9), (rng.uniform(-0.4, 0.4), -0.1, 1), (0, -1, 0), rng.uniform(0.3, 0.75), 0.06))
    leaves(rows, "3f8f34", "a8e05a", sharp=True)
    for i in range(26):
        ball("sasso", (rng.uniform(-4, 4), 1.95, rng.uniform(-1.6, 4.9)), (rng.uniform(0.12, 0.42), 0.12, rng.uniform(0.1, 0.3)), flat(rng.choice(("b08a78", "a07560", "c9a890", "6f4434"))), (0, rng.uniform(-30, 30), 0))
    box("galleria", (8, 1.2, 0.3), flat("6f4030"), (0, 1.2, -0.2), bevel=0.05)
    for x, z in ((-3.0, 5.0), (2.7, 5.0), (0.9, 5.0)):
        tube("radice", [(x, 1.9, z, 0.1), (x + 0.2, 1.8, z - 0.7, 0.07), (x - 0.1, 1.8, z - 1.4, 0.05), (x + 0.15, 1.8, z - 1.9, 0.015)], flat("e0c090"))
        tube("radice", [(x + 0.1, 1.85, z - 0.5, 0.05), (x + 0.5, 1.8, z - 1.0, 0.035), (x + 0.6, 1.8, z - 1.4, 0.01)], flat("e0c090"))


def strada(when="sole"):
    """La strada di campagna che parte dal chilometro zero."""
    sky({"sole": "8fe0f0", "sera": "ffa86a"}[when])
    cloud(2.7, 8.9, 1.0, "ffffff" if when == "sole" else "ffe0b0")
    cloud(-3.4, 7.6, 0.8, "ffffff" if when == "sole" else "ffe0b0")
    hills("8fcf5a", "7abf50", "8fb8c8")
    box("prato", (30, 26, 0.3), flat("8fca58"), (0, 4, -0.18), bevel=0.01)
    pts = [(-2.6, 7.6, 0.45), (-1.6, 5.0, 0.8), (0.3, 2.4, 1.5), (0.4, -0.5, 2.4), (0.1, -5, 3.6)]
    line = k.curve([(x, y, 0, w) for x, y, w in pts], 8)
    bm = bmesh.new()
    prev = None
    for x, y, _, w in line:
        ring_ = [bm.verts.new((x - w, y, 0)), bm.verts.new((x + w, y, 0))]
        if prev:
            bm.faces.new((prev[0], prev[1], ring_[1], ring_[0]))
        prev = ring_
    k.link("strada", k.mesh_of(bm), flat("e8c890"))
    for x, y, _, w in line[2::3]:
        ball("sassolino", (x + w * 0.8, y, 0.02), (0.1, 0.1, 0.06), flat("b89a78"))
        ball("sassolino", (x - w * 0.6, y - 0.4, 0.02), (0.13, 0.1, 0.06), flat("c9a884"))
    house((-3.0, 5.6, 0), 1.25)
    for x, y, s in ((3.3, 4.6, 1.3), (-4.2, 4.6, 1.1)):
        tree(x, y, s)


# ---------------------------------------------------------------- le carte

def card_1():
    """Patbipone della Grandinata: lo scolapasta come elmetto. Ha anche i buchi."""
    orto("temporale", seed=1)
    hail(30, 3)
    yield
    b, f = veg("pomodoro", 2, "ringhio", (1.75, -0.7, 3.5, "presa"), (-1.75, -0.7, 3.4, "presa"), look=(0.3, -1, 0.7), iris="ffb52e", shoes="4a90d9", bare=True)
    t = empty((0, 0, 3.02), (0, 0, 0), 1.0)
    steel = flat("cfd6e6", coat=0.9)
    lathe("scolapasta", [(1.62, 0), (1.62, 0.12), (1.45, 0.14), (1.3, 0.75), (0.8, 1.2), (0, 1.3)], steel, parent=t)
    for s in (-1, 1):
        tube("manico", [(s * 1.55, -0.3, 0.05, 0.08), (s * 2.0, -0.35, 0.05, 0.08), (s * 2.0, 0.35, 0.05, 0.08), (s * 1.55, 0.3, 0.05, 0.08)], steel).parent = t
    for j, (r, z) in enumerate(((1.36, 0.42), (1.17, 0.78), (0.8, 1.1))):
        for i in range(9 - j):
            a = math.pi * (1.08 + 0.84 * i / (8 - j))
            ball("buco", (math.cos(a) * r, math.sin(a) * r, z), 0.075, flat(INK)).parent = t
    for x, z, a in ((-0.9, 4.75, 130), (0.6, 4.9, 60)):
        ball("grandine", (x, -0.4, z + 0.25), 0.22, flat("eaf8ff", coat=0.9))
        strokes((x, -0.5, z), (a - 30, a, a + 30), 0.4, 0.7)
    return dict(target=(0, 0, 2.6), lens=73)


def card_2():
    """Rizziffo Mai Lessato: fuori dalla pentola con un salto."""
    cucina()
    fornello()
    pot((0, -0.3, 0.45), 1.05)
    steam(((-1.9, 0.6, 3.0, 0.4), (2.0, 0.6, 3.4, 0.45)))
    yield
    with posed((0.1, -0.5, 1.6), (0, 12, 0), 0.82):
        veg("carota", 2, "urlo", (1.7, -0.7, 4.3, "aperta", 0.6), (-1.75, -0.6, 3.7, "aperta", 0.55), feet=((1.35, -0.6, 0.9, 20), (-0.75, 0.15, 0.15, -20)), open_=0.95, pupil=0.3, tilt=16, look=(0.2, -1, -0.2))
    drops(((-1.5, -1.2, 2.7), (1.6, -1.3, 2.6), (-0.8, -1.5, 3.1), (1.1, -1.5, 3.4), (-2.0, -1.0, 3.7)), 0.13)
    for a in (150, 110, 70, 30):
        d = V((math.cos(math.radians(a)), 0, math.sin(math.radians(a))))
        tube("schizzo", [(*(V((0, -0.6, 2.0)) + d * 1.0), 0.12), (*(V((0, -0.6, 1.9)) + d * 1.9), 0.02)], flat("8fdcf8", glow=1), per=2)
    return dict(target=(0.05, 0, 3.4), lens=66)


def card_3():
    """Morccorello del Solco Storto: il trattore l'ha guidato lui, e si vede."""
    orto("sole", 0.75, seed=3, skip=2.6)
    yield
    with posed((0.1, -0.4, 0.1), (0, 6, 28), 0.92):
        red = flat("e2382e", coat=0.7)
        box("cofano", (1.2, 2.0, 0.9), red, (0, -1.1, 1.35), bevel=0.15)
        for x in (-0.36, 0.36):
            lathe("faro", [(0, 0), (0.2, 0), (0.17, 0.1), (0, 0.13)], flat("fff2a0", glow=1), (x, -2.12, 1.5), (90, 0, 0))
        for i in range(3):
            box("griglia", (0.6, 0.06, 0.07), flat(INK), (0, -2.12, 1.05 + i * 0.14), bevel=0.01)
        box("sedile", (1.5, 1.4, 0.4), red, (0, 0.6, 1.15), bevel=0.1)
        tube("scarico", [(0.35, -1.3, 1.7, 0.09), (0.35, -1.3, 2.6, 0.09)], flat("5a5468", coat=0.5), per=2)
        steam(((0.6, -1.3, 3.1, 0.22), (1.0, -1.2, 3.6, 0.3)), "e4dcea")
        for x in (-1.05, 1.05):
            for y, r in ((0.6, 1.0), (-1.5, 0.58)):
                lathe("ruota", [(0, -0.2), (r * 0.9, -0.2), (r, -0.1), (r, 0.1), (r * 0.9, 0.2), (0, 0.2)], flat("3a3448", coat=0.2), (x, y, r), (0, 90, 0))
                lathe("cerchio", [(0, -0.24), (r * 0.5, -0.24), (r * 0.5, 0.24), (0, 0.24)], flat("ffd23a", coat=0.5), (x, y, r), (0, 90, 0))
        with posed((0, 0.35, 1.3), (0, -10, -14), 0.86):
            veg("carota", 2, "riso", (0.75, -1.5, 1.3, "presa", 0.35), (-1.7, -0.3, 3.2, "presa"), feet=None, open_=0.7, look=(-0.3, -1, 0))
        tube("volante", [(0.05 + 0.42 * math.cos(a), -0.72 + 0.1 * math.sin(a), 2.2 + 0.35 * math.sin(a), 0.055) for a in (i * math.tau / 14 for i in range(15))], flat(INK), per=3, seg=8)
    return dict(eye_at=(-0.8, -11.5, 4.2), target=(0, 0, 2.75), lens=66)


def card_4():
    """Speccodorso a Chilometro Zero: fa l'autostop. Da qui a qui."""
    strada()
    milestone((1.75, -0.4, 0), 1.25)
    yield
    with posed((-0.55, -0.4, 0), (0, -7, 0)):
        veg("patata", 2, "ghigno", None, (-1.75, -0.8, 1.6, "presa"), iris="2f9f5a", open_=0.55, shoes="e2382e")
        veg_thumb((1.75, -1.1, 3.3))
        t = empty((-1.75, -0.9, 1.0), (-24, 16, 0), 0.8)
        tube("bastone", [(0, 0, -1.0, 0.07), (0, 0, 3.6, 0.07)], flat("8a5a3a"), per=2).parent = t
        ball("fagotto", (-0.05, 0, 3.6), (0.55, 0.45, 0.5), flat("e2483c")).parent = t
        for x, z in ((-0.25, 3.7), (0.12, 3.45), (0.2, 3.85)):
            ball("pallino", (x, -0.42, z), 0.08, flat(PAPER)).parent = t
    return dict(target=(0.05, 0, 2.7), lens=70)


def veg_thumb(at, shoulder=(1.0, -0.3, 2.4), colors=("c98a48", "7a4a34"), s=1.0):
    """Il braccio col pollice in su."""
    top, low = (rgb(c) for c in colors)
    h = V(at)
    e = (h + V(shoulder)) / 2 + V((0.25, -0.1, -0.5))
    balls = [(h, (0.3 * s, 0.24 * s, 0.27 * s))] + [(h + V((-0.16, -0.18, 0.15 - i * 0.13)) * s, (0.17 * s, 0.12 * s, 0.085 * s)) for i in range(4)]
    k.body("pollice", balls, [[(*shoulder, 0.22 * s), (*e, 0.17 * s), (*h, 0.17 * s)], [(*(h + V((0, 0, 0.15)) * s), 0.13 * s), (*(h + V((0.05, 0, 0.62)) * s), 0.12 * s)]], lambda p, n: mix(low, top, step(-0.65, 0.45, n.z)), k.skin("arti", 0.3, line=colors[0]), soft=5)


def card_5():
    """Trulapone il Bitorzoluto: conta i bitorzoli allo specchio. Ne è spuntato un altro."""
    capanno()
    yield
    t = empty((1.75, 0.3, 0), (0, 0, -24), 0.95)
    lathe("cornice", [(0.95, -0.08), (1.15, -0.08), (1.15, 0.08), (0.95, 0.08), (0.95, -0.08)], flat("f0b93a", coat=0.8), (0, 0, 3.2), (90, 0, 0), parent=t)
    lathe("specchio", [(0, 0), (0.97, 0)], flat("bfeaf4", coat=0.9), (0, -0.02, 3.2), (90, 0, 0), parent=t)
    for q in (-0.3, 0.05):
        tube("riflesso", [(q - 0.2, -0.05, 3.3, 0.035), (q + 0.25, -0.05, 3.85, 0.035)], flat("ffffff", glow=1), per=1, seg=6).parent = t
    tube("piede", [(0, 0, 2.05, 0.1), (0, 0, 0.1, 0.1)], flat("f0b93a", coat=0.8), per=2).parent = t
    ball("base", (0, 0, 0.06), (0.7, 0.45, 0.1), flat("f0b93a", coat=0.8)).parent = t
    with posed((-0.85, -0.6, 0), (0, 0, 20), 0.9):
        veg("patata", "storti", "oh", (1.55, -1.4, 1.9, "punta", 0.4), (-1.6, -0.5, 1.6, "aperta"), bumps=9, seed=3, w=2.6, open_=0.98, pupil=0.3, tilt=-12, look=(0.7, -1, 0.1), iris="8a3fd0", color=("e8b060", "96502e"))
    return dict(target=(0.1, 0, 2.6), lens=72)


def card_6():
    """Blagazilla dello Spaventapasseri: ha preso il posto. E il cappello."""
    campo()
    yield
    wood = flat("8a5a3a")
    tube("palo", [(0, 0.5, 0, 0.13), (0, 0.5, 4.5, 0.13)], wood, per=2)
    tube("traversa", [(-2.4, 0.5, 2.85, 0.1), (2.4, 0.5, 2.85, 0.1)], wood, per=2)
    with posed((0, -0.2, 1.7), (0, -5, 0), 0.88):
        b, f = veg("zucca", 2, "riso", (2.45, -0.3, 1.55, "aperta", 0.52), (-2.45, -0.3, 1.3, "aperta", 0.52), feet=((0.55, -0.2, -1.0, -35), (-0.5, -0.2, -1.05, -35)), lift=0, open_=0.75, bare=True)
        straw_hat(V((0, 0, 2.4)), 1.05, (0, 7, 0), "4a90d9")
    crow((2.2, -0.35, 3.5), (0, 0, -20), 0.72, look=(-0.5, -1, 0))
    return dict(target=(0, 0, 3.0), lens=66)


def card_7():
    """Cicnepone Senza Condimento: "No, grazie". Lo dice con la mano."""
    tavola()
    bottle((2.15, -0.6, 0.9), (0, -58, 0), 1.25)
    for i in range(4):
        ball("olio", (0.62 - 0.05 * i, -0.8, 2.75 - i * 0.24), (0.09, 0.09, 0.13), flat("f0d83a", coat=0.9))
    yield
    with posed((-0.85, -0.3, 0), (0, -9, 14), 0.9):
        veg("lattuga", 2, "muso", (2.0, -1.0, 2.3, "aperta", 0.42), (-1.65, -0.9, 1.6, "presa"), open_=0.45, tilt=26, look=(0.8, -1, 0.1), iris="e2762e")
    return dict(target=(0.1, 0, 2.7), lens=68)


def card_8():
    """Morbibrax dello Spaventapasseri: con le cornacchie ha fatto amicizia."""
    campo("giorno")
    yield
    veg("melanzana", 2, "ghigno", (1.95, -0.5, 2.9, "aperta", 0.45), (-1.7, -0.95, 1.5, "presa"), iris="ffd23a", open_=0.6, look=(0.6, -1, 0.3), lean=(0, -4, 0))
    crow((1.85, -0.5, 3.2), (0, 0, -35), 0.85, look=(-0.4, -1, 0))
    crow((0.5, -0.05, 4.98), (0, -4, 25), 0.6, look=(0.5, -1, -0.4))
    return dict(target=(0.2, 0, 2.95), lens=68)


def card_9():
    """Bronzilla a Chilometro Zero: il viaggio più corto della sua vita."""
    orto("sole", seed=9)
    ball("buca", (-1.3, -0.4, 0.0), (0.85, 0.55, 0.12), flat("3a2028"))
    for i in range(9):
        a = i * math.tau / 9
        ball("zolla", (-1.3 + math.cos(a) * 0.95, -0.4 + math.sin(a) * 0.62, 0.05), (0.26, 0.22, 0.17), flat("a8663f"))
    yield
    with posed((0.45, -0.5, 0), (0, 5, -24)):
        veg("carota", 2, "ringhio", (1.6, -0.75, 1.1, "presa", 0.45), (-1.5, -0.8, 3.3, "aperta"), feet=((0.5, -0.7, 0.35, 35), (-0.45, 0.2, 0.17, -10)), color=("a05ad0", "4f2080"), iris="ffd23a", w=2.1)
        box("valigia", (1.2, 0.5, 0.85), flat("d9823c", coat=0.3), (1.65, -0.8, 0.5), (0, 4, 0), bevel=0.08)
        for x in (1.3, 2.0):
            box("cinghia", (0.13, 0.54, 0.88), flat("7a4028"), (x, -0.8, 0.5), (0, 4, 0), bevel=0.02)
        tube("maniglia", [(1.4, -0.8, 0.95, 0.05), (1.45, -0.8, 1.15, 0.05), (1.85, -0.8, 1.15, 0.05), (1.9, -0.8, 0.95, 0.05)], flat("7a4028"))
    for i, (x, y) in enumerate(((-0.75, -1.0), (-0.4, -0.75))):
        ball("orma", (x, y, 0.1), (0.14, 0.22, 0.03), flat("5a3428"))
    return dict(target=(0.05, 0, 2.75), lens=68)


def card_10():
    """Sgragapone dello Spaventapasseri: travestimento perfetto, dice lui."""
    campo()
    scarecrow((1.75, 1.3, 0), (0, 0, 0), 0.95, "c9583c")
    yield
    with posed((-0.5, -0.6, 0), size=0.88):
        b, f = veg("rapa", 2, "boh", (1.95, -0.5, 2.0, "aperta", 0.6), (-1.95, -0.5, 2.0, "aperta", 0.6), open_=0.85, tilt=-14, look=(0.9, -1, 0.1), iris="2fa86a", h=2.7, bare=True)
        straw_hat((0, 0, 3.25), 1.0, (0, -9, 0))
        for s in (-1, 1):
            leaves([((s * 2.0, -0.45, 1.95), (s, -0.3, -0.7 + i * 0.3), (0, -1, 0.1), 0.6, 0.05) for i in range(6)], "d8a02e", "ffe27a", sharp=True)
        leaves([((x * 0.16, -0.2, 3.3), (x * 0.4, -0.7, -0.15), (0, -1, 0.4), 0.75, 0.06) for x in (-5, -4, -3, 3, 4, 5)], "d8a02e", "ffe27a", sharp=True)
    return dict(target=(0.1, 0, 2.7), lens=70)


def card_11():
    """Trutognac Mai Lessato: il gas lo chiude lui."""
    cucina(2, "f4f0e4", "8fd0c4")
    yield
    box("cucina", (7.4, 0.3, 1.5), flat("e8ecf4", coat=0.5), (0, -2.2, 0.55), bevel=0.06)
    for x, a in ((-2.1, 0), (-0.95, 0), (2.1, 0)):
        lathe("manopola", [(0, 0), (0.3, 0), (0.27, 0.2), (0, 0.22)], flat("3a3448", coat=0.5), (x, -2.36, 0.75), (90, 0, 0))
        box("tacca", (0.06, 0.06, 0.26), flat("e2382e"), (x, -2.6, 0.85), bevel=0.01)
    with posed((-0.1, -0.7, 0.35), (0, 8, 0), 0.95):
        veg("broccolo", 2, "ghigno", (1.15, -2.0, 1.0, "presa", 0.34), (-1.9, -0.5, 2.5, "presa", 0.34), feet=None, open_=0.5, look=(0.4, -1, -0.5), iris="e2382e")
    lathe("manopola", [(0, 0), (0.38, 0), (0.34, 0.24), (0, 0.26)], flat("e2382e", coat=0.6), (1.05, -2.36, 0.95), (90, 0, 0))
    tube("giro", [(1.05 + 0.62 * math.cos(a), -2.6, 0.95 + 0.62 * math.sin(a), 0.05) for a in (2.6, 3.2, 3.8, 4.4, 5.0, 5.6)], flat("ffffff", glow=1), seg=8)
    return dict(target=(0, 0, 2.75), lens=70)


def card_12():
    """Blazzignac il Bitorzoluto: a furia di yoga si è fatto un nodo."""
    serra()
    yield
    ball("tappetino", (0, -0.7, 0.03), (1.9, 1.1, 0.05), flat("8f63ea"))
    with posed((0, -0.4, 0.0), (0, 0, 0), 1.0):
        veg("zenzero", 1, "muso", (0.55, -1.0, 5.0, "aperta", 0.7), (-1.6, -1.2, 0.9, "aperta"), more=((-0.35, -1.0, 4.9, "aperta", 0.7),), feet=((1.95, -0.7, 2.5, 60, 30), (-1.95, -0.7, 2.3, 60, -30)), lift=0.1, open_=0.5, iris="2f9f5a")
    return dict(target=(0, 0, 2.75), lens=70)


def card_13():
    """Sperugnac del Solco Storto: per lui è dritto. È il metro che è sbagliato."""
    orto("tramonto", 0.7, seed=13, skip=2.6)
    yield
    t = empty((0.9, -1.75, 1.6), (0, -34, 0), 1.0)
    yellow = flat("ffd23a", coat=0.4)
    for i in range(5):
        a = 24 if i % 2 else -24
        t2 = empty((-1.6 + i * 0.78, 0, 0), (0, a, 0))
        t2.parent = t
        box("metro", (0.95, 0.07, 0.24), yellow, parent=t2, bevel=0.02)
        for q in range(-3, 4):
            box("tacca", (0.025, 0.08, 0.1 if q % 2 else 0.15), flat(INK), (q * 0.12, 0, 0.06), parent=t2, bevel=0.002)
    with posed((-0.35, -0.2, 0), (0, -6, 10)):
        veg("rapa", "storti", "boh", (1.7, -1.3, 2.35, "presa"), (-1.3, -1.55, 0.95, "presa"), open_=0.6, look=(0.5, -1, -0.4), iris="e2762e", shoes="4fae5c")
        lathe("matita", [(0, 0), (0.07, 0.12), (0.07, 1.0), (0, 1.0)], flat("e2382e"), (1.6, -1.45, 1.95), (0, 20, 0), seg=8)
    return dict(target=(0.1, 0, 2.35), lens=72)


def card_14():
    """Sgratonocchio della Grandinata: un chicco fuori, un chicco dentro. Popcorn."""
    orto("temporale", seed=2)
    hail(26, 6)
    yield
    veg("mais", 2, "oh", (1.7, -0.8, 3.9, "aperta"), (-1.65, -0.8, 1.4, "aperta"), open_=1.0, pupil=0.26, tilt=-14, look=(0.4, -1, 0.7), iris="4a90d9", lean=(0, -7, 0))
    rng = random.Random(4)
    for x, y, z, s in ((1.35, -1.2, 5.3, 1.2), (-1.5, -1.1, 4.7, 1.1), (2.1, -1.3, 2.4, 1.0), (-2.0, -1.2, 3.0, 1.15), (0.55, -1.3, 6.0, 0.95), (-0.9, -1.8, 0.35, 1.0), (1.3, -2.0, 0.3, 1.1)):
        for i in range(6):
            a = i * 1.05
            ball("popcorn", (x + math.cos(a) * 0.2 * s, y + 0.05 * (i % 2), z + math.sin(a) * 0.17 * s), rng.uniform(0.15, 0.21) * s, flat("fffbe8"))
        ball("popcorn", (x + 0.03, y - 0.13, z + 0.04), 0.2 * s, flat("fffbe8"))
        ball("chicco", (x - 0.1, y - 0.2, z - 0.28 * s), (0.13 * s, 0.1, 0.08 * s), flat("d08a2e"))
    strokes((-1.5, -1.2, 4.7), (100, 140, 180), 0.5, 0.8)
    strokes((1.35, -1.3, 5.3), (0, 40, 80), 0.55, 0.85)
    return dict(target=(0, 0, 3.0), lens=67)


def card_15():
    """Gnozzidorso a Chilometro Zero: quattro posti, zero fermate."""
    strada()
    yield
    with posed((0.05, -0.6, 2.0), (0, -8, 0), 1.0):
        with posed((0, 0, 0), (0, 90, 0), 0.98):
            pod(4, 5.6, 0.86, peas=False)
        for i, (e, m, o, l, c) in enumerate(((2, "ringhio", 0.6, (0.6, -1, 0), "2f8fd0"), (1, "oh", 0.95, (0.4, -1, 0.3), "e2762e"), (2, "muso", 0.35, (0, -1, 0), "8a3fd0"), (2, "riso", 0.75, (-0.3, -1, 0.2), "2f9f5a"))):
            x = 1.8 - i * 1.2
            head((x, -0.55, 0.3), 0.62, ("c8ec5a", "5f9f34"), e, m, open_=o, look=l, iris=c)
        lathe("volante", [(0.3, -0.05), (0.38, 0), (0.3, 0.05), (0.26, 0), (0.3, -0.05)], flat(INK), (2.35, -1.05, 0.1), (60, 0, 20))
        for x in (-1.45, 1.45):
            lathe("ruota", [(0, -0.16), (0.58, -0.16), (0.66, 0), (0.58, 0.16), (0, 0.16)], flat("3a3448", coat=0.3), (x, -0.75, -1.05), (90, 0, 0))
            lathe("cerchio", [(0, 0), (0.32, 0), (0.28, 0.08), (0, 0.1)], flat("ffd23a", coat=0.6), (x, -0.9, -1.05), (90, 0, 0))
        steam(((-3.1, -0.3, -0.5, 0.25), (-3.0, -0.3, 0.3, 0.16)))
    return dict(target=(0, 0, 2.6), lens=64)


def card_16():
    """Plognac Mai Lessato: finché ci sta seduto lui, lì dentro non si cuoce nessuno."""
    cucina(3, "fff4dc", "8fc0e0")
    fornello()
    pot((0, -0.3, 0.45), 1.15, "4a90d9")
    yield
    lid((0, -0.3, 2.3), 1.12, (0, 5, 0), "4a90d9")
    with posed((0, -0.35, 2.55), (0, 5, 0), 0.8):
        veg("patata", 2, "ringhio", (1.6, -0.9, 0.3, "presa", 0.36), (-1.6, -0.9, 0.3, "presa", 0.36), feet="seduto", open_=0.5, tilt=28, iris="e2382e", seed=2)
    steam(((-1.95, -0.7, 2.7, 0.3), (2.0, -0.7, 2.9, 0.32), (-2.3, -0.7, 3.4, 0.2)))
    drops(((-0.9, -1.7, 4.9), (1.0, -1.7, 5.0)), 0.09)
    return dict(target=(0, 0, 3.05), lens=68)


def card_17():
    """Buzzirello della Grandinata: si lamentava che mancava il ghiaccio."""
    orto("temporale", seed=5)
    hail(24, 9, keep=lambda x, z: not (0.8 < x < 2.6 and 2.5 < z < 5))
    yield
    chair((-0.35, 0.3, -0.35), (-12, 0, 0), 1.25, "ffd23a")
    with posed((-0.35, -0.2, 0.95), (-10, -5, 0), 0.92):
        b, f = veg("ravanello", 2, "ghigno", (1.75, -0.9, 2.2, "presa"), (-1.65, -0.6, 0.9, "aperta"), feet="seduto", brows=False)
        shades(f.world(0, 0.27, 0.4), 1.05)
    lathe("bicchiere", [(0, 0), (0.28, 0), (0.46, 0.95), (0.4, 0.95), (0.36, 0.75), (0, 0.75)], flat("ff9d5c", coat=0.8), (1.3, -1.55, 2.95))
    for x, y, z in ((1.15, -1.6, 3.85), (1.45, -1.65, 3.9), (1.3, -1.5, 4.1)):
        ball("ghiaccio", (x, y, z), 0.19, flat("eaf8ff", coat=0.9))
    tube("cannuccia", [(1.4, -1.5, 3.2, 0.04), (1.75, -1.5, 4.6, 0.04)], flat("e2382e"), per=2, seg=6)
    strokes((1.3, -1.6, 4.0), (60, 100, 140), 0.5, 0.8)
    return dict(target=(0.1, 0, 2.9), lens=69)


def card_18():
    """Sgragagnac del Solco Storto: curva a destra, curva a sinistra, curva sbagliata."""
    orto("sole", 0.9, seed=8, skip=2.6)
    yield
    with posed((0.2, -0.5, 1.9), (0, 118, 0), 0.98):
        with posed((0, 0, -1.6)):
            veg("pomodoro", 2, "urlo", (1.95, -0.6, 2.4, "aperta"), (-1.9, -0.6, 2.8, "aperta"), feet=((0.95, -0.7, -0.2, 0), (-1.2, -0.6, 0.1, 0)), lift=0.3, open_=1.0, pupil=0.24, tilt=-10, color=("ffb02e", "c0561a"), iris="2f9f5a")
    for x, z, r in ((-1.9, 0.35, 0.3), (-2.45, 0.6, 0.2), (-2.4, 0.15, 0.22)):
        steam(((x, -0.9, z, r),), "e0c8a8")
    for i in range(3):
        a0 = 150 + i * 4
        tube("giro", [(0.2 + (2.35 + i * 0.14) * math.cos(math.radians(a)), -0.7, 1.9 + (2.35 + i * 0.14) * math.sin(math.radians(a)), 0.045) for a in range(a0 - 40 + i * 12, a0 + 26 - i * 10, 8)], flat("ffffff", glow=1), per=2, seg=6)
    return dict(target=(0.05, 0, 2.4), lens=68)


def card_19():
    """Spenemino della Grandinata: tutte fuori campo."""
    orto("temporale", seed=7)
    hail(18, 12)
    yield
    with posed((-0.25, -0.2, 0), (0, -8, 12)):
        veg("zucca", 2, "ringhio", (1.75, -1.15, 2.6, "presa", 0.5), (-1.8, -0.7, 1.5, "presa", 0.5), w=2.9, open_=0.7, look=(0.5, -1, 0.7), iris="2f9f5a", shoes="e2382e")
        ladle((2.0, -1.4, 3.5), (0, 200, 0), 0.95, "cucchiaio")
        cutout([(-1.05, 0), (1.05, 0), (0.95, 0.25), (0.6, 0.6), (0, 0.72), (-0.6, 0.6), (-0.95, 0.25)], "4a90d9", (0, -0.6, 3.05), thick=1.6)
        box("visiera", (1.7, 0.9, 0.1), flat("e2382e"), (0, -1.65, 3.08), (-10, 0, 0), bevel=0.04)
    burst((2.15, -1.0, 5.1), 0.75, "ffe04a", 10)
    ball("grandine", (2.15, -1.2, 5.1), 0.3, flat("eaf8ff", coat=0.9))
    return dict(target=(0.2, 0, 2.95), lens=67)


def card_20():
    """Rigaffo il Piccante: ha detto solo "buonasera"."""
    orto("notte", seed=2)
    yield
    with posed((-0.95, -0.3, 0), (0, 0, 40)):
        b, f = veg("peperoncino", 2, "urlo", (1.45, -0.6, 1.7, "aperta"), (-1.5, -0.7, 2.7, "aperta"), iris="ffb52e", tilt=26, lean=(0, -6, 0))
        m = f.world(0, -0.4, 0.1)
    fire_breath((-0.25, -1.75, 2.35), (2.75, -1.8, 3.25), 1.1)
    return dict(target=(0.1, 0, 2.95), lens=66)


def card_21():
    """Trurudorso a Chilometro Zero: tre metri di gara, col vaso al piede."""
    strada()
    yield
    t = empty((0, -0.5, 0.45), (0, 14, 0), 1.0)
    lathe("vaso", [(0, 0), (0.85, 0), (1.15, 1.15), (1.3, 1.15), (1.3, 1.5), (0, 1.45)], flat("d9683c", coat=0.2), parent=t)
    ball("terra", (0, 0, 1.45), (1.12, 1.12, 0.18), flat("6a4432")).parent = t
    with posed((0.35, -0.5, 1.75), (0, 14, -18), 0.8):
        veg("broccolo", 2, "ringhio", (1.8, -0.9, 2.2, "presa", 0.34), (-1.8, -0.7, 0.9, "presa", 0.34), feet=None, open_=0.7, look=(0.6, -1, 0), iris="2f8fd0", head=("5a9a3a", "2a5a30"))
    for x, z in ((-1.7, 0.3), (-2.2, 0.5)):
        steam(((x, -0.6, z, 0.25),), "e8d8b8")
    strokes((0, -0.8, 0.35), (200, 215, 325, 340), 1.2, 1.7)
    for i in range(3):
        tube("scia", [(-2.6 + i * 0.1, -0.6, 2.6 + i * 0.7, 0.045), (-1.7 + i * 0.12, -0.6, 2.6 + i * 0.7, 0.045)], flat("ffffff", glow=1), per=1, seg=6)
    return dict(target=(0.05, 0, 2.95), lens=67)


def card_22():
    """Frotoffo Mai Lessato: chi vuole il minestrone passi sul suo coperchio."""
    cucina(4, "f8ead0", "e2805a")
    yield
    with posed((-0.1, -0.2, 0), (0, 6, -10)):
        veg("zucchina", 2, "ringhio", (1.75, -0.7, 4.2, "presa", 0.5), (-1.6, -1.3, 1.6, "presa", 0.36), feet=((0.75, -0.8, 0.17), (-0.7, 0.1, 0.17)), tilt=28, iris="ffb52e")
        lid((-1.65, -1.5, 1.55), 0.68, (82, 0, 0), "e2483c")
        ladle((1.8, -0.95, 4.7), (0, 200, 0), 0.95, "forchetta", "b4bccf")
    return dict(target=(0.05, 0, 3.15), lens=66)


def card_23():
    """Tarumino Senza Condimento: "Ma si bussa!"."""
    tavola(("4a90d9", "fff6ea"), "f0b88a")
    yield
    veg("pomodoro", 2, "oh", (0.45, -2.0, 1.25, "presa", 0.36), (-0.4, -2.0, 1.35, "presa", 0.36), lift=1.0, open_=1.0, pupil=0.28, tilt=-20, look=(0.1, -1, 0), iris="2f9f8a", color=("ff5a4a", "a82040"), feet=((0.35, -0.5, 0.17, 0, -18), (-0.35, -0.5, 0.17, 0, 18)), bare=True)
    frond((0.05, -1.9, 1.5), (0.05, -0.1, -1), (0, -1, 0.1), 1.35, 0.7, "3f9a3f", "8fd65a", 0.02, 3, bend=0.05)
    for s in (-1, 1):
        ball("rossore", (s * 0.98, -1.12, 2.0), (0.2, 0.06, 0.13), flat("ff9a9a"))
    drops(((1.35, -1.0, 3.2), (-1.35, -1.0, 3.3)), 0.1)
    return dict(target=(0, 0, 2.3), lens=76)


def card_24():
    """Tatognac Senza Condimento: nell'insalata non c'entra. Non ci vuole entrare."""
    tavola(("4fae5c", "fff6ea"), "f2d080")
    bowl((0, 0, 0), 1.35)
    for x, y, c in ((-1.1, -0.9, "e2483c"), (0.9, -0.8, "e2483c"), (1.3, 0.4, "ff8a1f"), (-1.4, 0.4, "ff8a1f")):
        ball("fetta", (x, y, 1.6), (0.42, 0.42, 0.12), flat(c, coat=0.5), (20, 20, 0))
    for i in range(7):
        a = i * 0.9
        frond((math.cos(a) * 1.3, math.sin(a) * 1.0, 1.1), (math.cos(a), math.sin(a), 1.1), (-math.cos(a), -math.sin(a), 0.4), 1.4, 0.55, "5fae3a", "c8ec6a", 0.04, 4, bend=-0.2, seed=i)
    yield
    with posed((0, -0.2, 2.9), (0, 0, 0), 0.82):
        veg("cetriolo", 2, "urlo", (1.75, -0.7, 3.9, "aperta"), (-1.75, -0.7, 3.7, "aperta"), feet=((1.9, -0.9, -0.6, 35, 50), (-1.95, -0.9, -0.5, 35, -50)), lift=0, open_=1.0, pupil=0.26, tilt=-14, look=(0, -1, -0.7), iris="ffb52e")
    for s in (-1, 1):
        ladle((s * 2.3, -0.4, 4.6), (0, s * 24 + 0, 0), 1.0, "forchetta" if s > 0 else "cucchiaio", "c98a4c")
    return dict(eye_at=(-0.8, -11.5, 4.6), target=(0, 0, 3.3), lens=64)


def card_25():
    """Trularello il Bitorzoluto: un cerotto per ogni bitorzolo. Ne servono altri."""
    capanno()
    yield
    veg("cetriolo", 2, "muso", (1.4, -1.3, 2.4, "presa"), (-1.65, -0.8, 1.5, "aperta"), w=2.3, open_=0.45, tilt=-20, look=(0.4, -1, -0.2), iris="8a3fd0", lean=(0, 5, 0))
    for x, z, a in ((-0.75, 4.05, 30), (0.55, 4.35, -35), (-0.55, 1.85, 40), (0.45, 1.5, -25), (0.95, 3.65, 60)):
        t = empty((x, -1.12 * math.sqrt(max(0.15, 1 - (x / 1.2) ** 2)), z), (0, a, x * 28))
        box("cerotto", (0.62, 0.05, 0.22), flat("ffd0a0"), parent=t, bevel=0.02)
        box("garza", (0.2, 0.06, 0.2), flat("fff4e0"), (0, -0.01, 0), parent=t, bevel=0.01)
    t = empty((1.55, -1.7, 2.55), (0, -20, 10))
    box("cerotto", (1.15, 0.06, 0.36), flat("ffd0a0"), parent=t, bevel=0.03)
    box("garza", (0.36, 0.07, 0.32), flat("fff4e0"), (0, -0.01, 0), parent=t, bevel=0.01)
    box("scatola", (1.0, 0.7, 0.75), flat("fffaf0"), (-1.75, -1.5, 0.38), (0, 0, 18), bevel=0.04)
    for q in ((0.42, 0.72, 0.14), (0.14, 0.72, 0.42)):
        box("croce", q, flat("e2382e"), (-1.75, -1.52, 0.4), (0, 0, 18), bevel=0.01)
    return dict(target=(-0.05, 0, 2.75), lens=69)


def card_26():
    """Frotoldo Senza Condimento: previsioni: olio, con schiarite."""
    tavola(("8f63ea", "fff6ea"), "8fd0b0")
    bottle((-0.9, -0.3, 7.0), (0, 145, 0), 1.35)
    rng = random.Random(3)
    for i in range(14):
        drops(((rng.uniform(-1.9, 1.9), rng.uniform(-1.4, -0.2), rng.uniform(4.6, 6.0)),), rng.uniform(0.08, 0.14), "f0d83a")
    yield
    veg("finocchio", 2, "muso", (1.2, -1.45, 2.4, "presa"), (-1.65, -0.8, 1.3, "presa"), open_=0.4, tilt=24, look=(-0.2, -1, 0.5), iris="2f8fd0", h=2.9)
    umbrella((0.85, -1.35, 3.8), (0, -16, 0), "e2382e", 1.35)
    for x, z in ((-0.4, 5.1), (0.9, 5.3), (2.4, 4.8)):
        ball("schizzo", (x, -1.8, z), (0.16, 0.1, 0.07), flat("f0d83a", coat=0.8))
    ball("pozza", (-2.0, -1.3, 0.02), (0.7, 0.4, 0.04), flat("f0d83a", coat=0.8))
    return dict(target=(0.05, 0, 3.0), lens=66)


def card_27():
    """Cicccoldo Mai Lessato: in frigo da tre settimane, e ci sta benone."""
    frigo()
    yield
    b, f = veg("cavolfiore", 2, "riso", (1.7, -0.95, 2.6, "aperta"), (-1.6, -1.1, 1.0, "presa"), open_=0.5, tilt=10, iris="4a90d9", shoes="8f63ea", face=(0.12, 1.0))
    beanie(f, "e2563a", s=1.15, down=0.35)
    scarf(f, "ffd23a", -1.0)
    return dict(target=(0.05, 0, 2.75), lens=70)


def card_28():
    """Plofotto il Piccante: ha assaggiato il cugino."""
    mercato()
    yield
    b, f = veg("peperone", 2, "lingua", (1.65, -0.95, 1.5, "presa"), (-1.6, -0.8, 3.2, "aperta"), color=("f03424", "8f1028"), open_=0.98, pupil=0.24, tilt=-12, iris="ffb52e")
    t = empty((1.75, -1.35, 1.5), (0, 35, 0), 0.85)
    tube("peperoncino", [(0, 0, -0.3, 0.2), (0.02, 0, 0.3, 0.24), (0.05, 0, 0.6, 0.22)], flat("ff7a1e", coat=0.8)).parent = t
    tube("picciolo", [(0, 0, -0.4, 0.1), (0.05, 0, -0.85, 0.06)], flat("3f8a34"), per=2).parent = t
    for s in (-1, 1):
        for i, r in enumerate((0.16, 0.24, 0.32)):
            steam(((s * (1.45 + i * 0.42), -0.4, 3.55 + i * 0.36, r),))
    flame((-0.35, -0.2, 4.0), 0.7, -14)
    flame((0.55, -0.2, 3.95), 0.6, 16)
    drops(((-1.2, -1.3, 2.4), (1.25, -1.4, 3.0)), 0.11)
    return dict(target=(0, 0, 2.85), lens=68)


def card_29():
    """Sgrambaffo Mai Lessato: ha dichiarato guerra al minestrone."""
    cucina(5, "eef4f0", "f0c05a")
    yield
    with posed((-0.15, -0.3, 0), (0, 5, 0)):
        b, f = veg("cipolla", 2, "urlo", (1.75, -0.9, 2.7, "presa", 0.5), (-1.6, -1.2, 2.1, "presa", 0.45), color=("c03a78", "5f1040"), tilt=26, iris="ffd23a", sprout=False)
        pot((0, 0, 4.9), 0.92, "4fae5c", (180, 0, 0), water=None, deep=1.15)
        ladle((1.8, -1.15, 3.1), (0, 186, 0), 1.0, "mestolo", "b4bccf")
        for q in (-1, 1):
            tube("guerra", [(q * 0.75, -1.12, 1.95, 0.05), (q * 1.12, -0.85, 1.85, 0.05)], flat("ffd23a"), per=2, seg=8)
        lathe("tagliere", [(0, 0), (0.75, 0), (0.75, 0.14), (0, 0.14)], flat("d9a35c"), (-1.65, -1.55, 2.1), (90, 0, 0))
        lathe("anello", [(0.45, 0.14), (0.5, 0.17), (0.55, 0.14)], flat("a8693c"), (-1.65, -1.56, 2.1), (90, 0, 0))
    return dict(target=(0, 0, 3.0), lens=66)


def card_30():
    """Patffo il Piccante: non è lui che pizzica, è l'aria."""
    pozzo()
    yield
    with posed((-0.3, -0.4, 0), (0, 10, 0)):
        veg("ravanello", 2, "lingua", (1.9, -0.6, 3.4, "presa"), (-1.75, -0.8, 1.1, "aperta"), open_=0.95, pupil=0.26, tilt=-20, look=(0.5, -1, 0.6), iris="4a90d9")
        bucket((2.05, -0.75, 4.1), (0, -118, 0), 1.0, "4a90d9")
    spray((1.3, -1.0, 3.95), (0.35, -1.55, 3.2), 4, 0.3)
    drops(((-1.0, -1.7, 3.3), (1.3, -1.7, 2.4), (-1.6, -1.5, 2.6)), 0.11)
    steam(((-1.9, -0.5, 4.0, 0.25), (-1.2, -0.4, 4.6, 0.18)))
    return dict(target=(0.15, 0, 2.8), lens=68)


def card_31():
    """Bronfoldo dello Spaventapasseri: "BU!" Chi spaventa chi?"""
    campo("notte")
    yield
    with posed((1.05, 0.2, 0.5), (0, 14, -14), 0.76):
        scarecrow(coat="4f9a6a", face="urlo", hat=False)
    straw_hat((1.6, 0.1, 5.3), 0.7, (0, 24, 0))
    strokes((1.6, 0.0, 4.2), (60, 90, 120), 0.65, 0.9)
    with posed((-1.1, -1.0, 0), (0, 10, 42), 0.78):
        veg("broccolo", 2, "urlo", (1.7, -0.9, 3.0, "aperta", 0.34), (-1.7, -0.9, 3.0, "aperta", 0.34), open_=0.9, tilt=24, iris="e2382e", feet=((0.6, -0.9, 0.17), (-0.6, 0.3, 0.17)))
    return dict(target=(0.1, 0, 3.0), lens=65)


def card_32():
    """Rifopone a Chilometro Zero: tre euro al chilo? Offesissima."""
    mercato(("4fae5c", "fff6e4"))
    yield
    with posed((0, -0.5, 0.0), (0, -4, 0)):
        with posed((0, 0.1, 0.65)):
            veg("zucca", 2, "muso", (1.75, -1.25, 0.65, "presa", 0.45), (-1.75, -1.25, 0.65, "presa", 0.45), feet=None, w=2.9, open_=0.4, tilt=30, iris="2f9f5a", color=("f2b03a", "a85a1e"))
        crate((0, 0, 0), (0, 0, 0), 1.35, 2.6, 1.7, 0.85)
        t = empty((0.95, -1.75, 1.05), (0, 10, 0), 1.0)
        cutout([(-0.6, -0.4), (0.6, -0.4), (0.6, 0.4), (0, 0.62), (-0.6, 0.4)], "ffe86a", parent=t)
        ball("occhiello", (0, -0.04, 0.42), (0.07, 0.04, 0.07), flat(INK)).parent = t
        for i in range(3):
            lathe("moneta", [(0, 0), (0.17, 0), (0.17, 0.05), (0, 0.05)], flat("f7a81e", coat=0.8), (-0.32 + i * 0.32, -0.05, 0.0), (90, 0, 0), seg=20, parent=t)
    return dict(target=(0, 0, 2.45), lens=72)


def card_33():
    """Bronmbapone il Bitorzoluto: ne schiaccia uno di qua, ne esce uno di là."""
    fiera()
    yield
    with posed((-0.1, -0.3, 0)):
        veg("zucca", "storti", "ringhio", (1.75, -0.8, 2.05, "aperta", 0.5), (-1.95, -0.6, 2.3, "aperta", 0.5), w=2.8, h=3.0, ribs=7, color=("b8c84a", "4f7a3a"), open_=0.8, look=(0.8, -1, 0.3), iris="e2762e", limb=("e2a03a", "9a5a24"))
        rng = random.Random(6)
        for i in range(20):
            a = rng.uniform(0, math.pi)
            x, z = math.cos(a) * 1.28, 2.2 + math.sin(a) * 1.15
            if abs(x) > 0.75 or z > 3.2:
                ball("bitorzolo", (x, -0.55, z), rng.uniform(0.14, 0.24), flat(rng.choice(("d8a83a", "8fae3f")), coat=0.4))
        ball("bitorzolone", (1.35, -0.4, 3.35), (0.55, 0.5, 0.55), flat("f0b83a", coat=0.6))
        strokes((1.35, -0.7, 3.35), (-10, 25, 60, 95), 0.72, 1.05)
    return dict(target=(0.05, 0, 2.7), lens=68)


def card_34():
    """Grunerello Senza Condimento: l'insalatiera l'ha scambiata per la vasca."""
    tavola(("f2a03a", "fff6ea"), "a8c8e8")
    yield
    with posed((0, -0.2, 1.15), (0, -5, 0), 0.95):
        b, f = veg("cavolo", 2, "ghigno", (1.6, -1.35, 2.4, "presa", 0.55), (-2.05, -0.7, 1.1, "aperta", 0.45), feet=((1.95, -1.3, 0.8, 80), (1.35, -1.6, 0.75, 80)), lift=0, open_=0.4, tilt=8, iris="2fa86a", color=("b87ad0", "5f2f88"), leaf=("6a3a90", "c890e0"), limb=("c08ad8", "6a3a90"))
        ladle((1.6, -1.6, 2.7), (0, 200, 0), 0.75, "cucchiaio", "d9a35c")
    bowl((0, -0.2, 0), 1.35, "4fae9a")
    bubbles_ = ((-1.5, -1.6, 1.9, 0.28), (-0.9, -1.9, 1.75, 0.35), (-0.2, -2.0, 1.75, 0.3), (0.3, -2.0, 1.85, 0.22), (1.9, -1.3, 2.0, 0.26), (-2.0, -1.0, 2.0, 0.22), (-1.7, -0.6, 4.9, 0.2), (1.9, -0.8, 4.4, 0.16))
    for x, y, z, r in bubbles_:
        ball("bolla", (x, y, z), r, flat("e8fbff", coat=0.95))
    return dict(target=(0, 0, 2.6), lens=68)


def card_35():
    """Ritognac dello Spaventapasseri: balla solo con chi sa stare in piedi."""
    campo("rosa")
    notes(((-2.2, -0.4, 5.3, -12), (1.9, -0.4, 5.9, 10), (2.3, -0.3, 1.4, 15)), "9c2a5a")
    yield
    with posed((1.0, 0.15, 0.1), (0, -10, -16), 0.92):
        scarecrow(coat="b84a7a")
    with posed((-1.05, -0.75, 0.0), (0, 14, 30), 0.88):
        veg("cetriolo", 2, "riso", (1.6, -0.9, 3.6, "presa", 0.5), (-1.5, -0.6, 1.1, "aperta"), feet=((0.55, -0.4, 0.17), (-1.35, 0.1, 0.85, -40)), open_=0.4, tilt=4, look=(0.7, -1, 0.3), iris="e2382e")
        ball("rosa", (0.72, -1.2, 2.78), (0.2, 0.15, 0.19), flat("e2382e", coat=0.4))
        tube("gambo", [(-0.35, -1.12, 2.55, 0.035), (0.6, -1.2, 2.75, 0.035)], flat("2f7a3a"), per=2, seg=6)
    return dict(target=(0, 0, 2.95), lens=66)


def card_36():
    """Plofopone dello Spaventapasseri: un cappotto solo per due."""
    campo("giorno")
    yield
    with posed((0, -0.2, 0), (0, 4, 0)):
        with posed((0, 0, 2.55), (0, -6, 0), 0.72):
            b, f = veg("patata", 2, "boh", None, None, feet=None, open_=0.7, look=(0.8, -1, 0), iris="2f8fd0", seed=5)
            straw_hat((0, 0, 3.35), 1.05, (0, 10, 0), "4fae5c")
        with posed((0, -0.05, 0.0), size=0.72):
            veg("ravanello", 2, "oh", None, None, open_=1.0, pupil=0.3, tilt=-12, iris="2f9f5a", bare=True, h=2.5, look=(-0.5, -1, 0.2))
        c, d = rgb("a86a3f"), rgb("5a3428")
        coat = lambda p, n: mix(d, c, step(-0.6, 0.4, n.z + 0.35))  # noqa: E731
        k.body("cappotto", [((0, 0.05, 2.75), (0.95, 0.75, 0.42))], [[(s * 0.75, -0.05, 2.75, 0.36), (s * 1.05, -0.1, 1.9, 0.42), (s * 1.15, -0.05, 0.9, 0.5)] for s in (-1, 1)] + [[(s * 0.8, 0, 2.75, 0.32), (s * 1.6, -0.2, 2.3, 0.3), (s * 1.95, -0.6, 1.9, 0.32)] for s in (-1, 1)] + [[(0, 0.75, 2.6, 0.7), (0, 0.8, 0.9, 0.7)]], coat, k.skin("cappotto", line="a86a3f"), soft=6)
        for x, z in ((-0.62, 2.35), (0.62, 2.35)):
            ball("bottone", (x, -0.62, z), 0.1, flat("f0b93a", coat=0.7))
        limbs([(1.9, -0.55, 1.95), (-1.9, -0.55, 1.95)], [], [(1, (2.2, -0.85, 1.6), "aperta"), (-1, (-2.2, -0.85, 1.6), "aperta")], [], 0.9, ("c98a48", "7a4a34"))
        for s in (-1, 1):
            cutout([(0, 0), (s * 0.75, 0.25), (s * 0.55, -0.55)], "8a5232", (0, -0.78, 2.85), thick=0.1)
    return dict(target=(0, 0, 2.8), lens=69)


def card_37():
    """Sgrazzimino Fuori Stagione: maturo a gennaio. Pessima idea."""
    neve()
    yield
    b, f = veg("pomodoro", 2, "ringhio", (1.0, -1.75, 1.3, "presa", 0.4), (-1.0, -1.75, 1.3, "presa", 0.4), look=(0.2, -1, -0.1), open_=0.55, tilt=-22, iris="4a90d9", shoes="8a5a3a", feet=((0.45, -0.4, 0.17, 0, -20), (-0.45, -0.4, 0.17, 0, 20)), bare=True, face=(0.25, 0.92), color=("e8485a", "7a1a48"))
    beanie(f, "4a90d9", s=1.2, down=0.3)
    scarf(f, "ffd23a", -0.92, 1.15, -1)
    for s in (-1, 1):
        for q in range(3):
            tube("brivido", [(s * (1.75 + q * 0.2), -0.6, 2.5 + 0.22 * j, 0.035) if j % 2 else (s * (1.88 + q * 0.2), -0.6, 2.5 + 0.22 * j, 0.035) for j in range(4)], flat("4a78c8", glow=1), seg=6)
    tube("ghiacciolo", [(0.0, -1.5, 2.15, 0.09), (0, -1.52, 1.85, 0.01)], flat("d8f4ff", coat=0.9), per=2)
    return dict(target=(0, 0, 2.45), lens=72)


def card_38():
    """Frobinocchio Fuori Stagione: a ottobre lavora, ad agosto no."""
    spiaggia()
    umbrella((1.35, 0.9, 4.2), (0, 12, 0), "ffd23a", 1.75)
    tube("asta", [(0.95, 0.9, 0, 0.08), (1.35, 0.9, 2.2, 0.08)], flat("8c4a2b"), per=2)
    yield
    box("telo", (3.6, 3.0, 0.06), flat("e2483c"), (-0.1, -1.0, 0.03), (0, 0, 4), bevel=0.02)
    for q in (-1.2, 0, 1.2):
        box("riga", (0.45, 3.02, 0.07), flat(PAPER), (-0.1 + q, -1.0, 0.035), (0, 0, 4), bevel=0.01)
    with posed((-0.2, -0.5, 0.05), (-14, -4, 0), 0.95):
        b, f = veg("zucca", 2, "riso", (1.85, -0.8, 2.0, "presa"), (-1.85, -0.3, 0.6, "aperta"), feet="seduto", brows=False)
        shades(f.world(0, 0.27, 0.42), 1.2)
        ball("cocco", (1.95, -1.15, 2.1), (0.45, 0.42, 0.42), flat("8a5a3a"))
        lathe("polpa", [(0, 0), (0.4, 0), (0.36, 0.06), (0, 0.04)], flat("fffaf0"), (1.95, -1.15, 2.38))
        tube("cannuccia", [(2.0, -1.15, 2.3, 0.04), (2.2, -1.15, 3.0, 0.04)], flat("4a90d9"), per=2, seg=6)
    return dict(target=(0, 0, 2.6), lens=69)


def card_39():
    """Frobilauro il Bitorzoluto: dovevate vedere l'altro."""
    ring()
    yield
    with posed((0, -0.4, 0), (0, -5, 8)):
        b, f = veg("patata", 2, "ringhio", None, None, bumps=8, seed=9, tilt=26, iris="e2382e", shoes="e2382e", limb=("e0a85a", "8f5a34"), feet=((0.85, -0.8, 0.17), (-0.8, 0.0, 0.17)), color=("e8b86a", "9a5f34"))
        for x, y, z in ((1.45, -1.6, 2.6), (-1.35, -1.75, 2.2)):
            limbs([(0.95 * (1 if x > 0 else -1), -0.3, 2.3)], [], [(1 if x > 0 else -1, (x, y + 0.15, z - 0.1), "presa")], [], 1.05, ("e0a85a", "8f5a34"))
            ball("guantone", (x, y - 0.15, z + 0.15), (0.6, 0.55, 0.62), flat("e2382e", coat=0.8))
            ball("pollice", (x - 0.45 * (1 if x > 0 else -1), y - 0.35, z + 0.1), (0.24, 0.26, 0.36), flat("e2382e", coat=0.8))
            lathe("polsino", [(0.36, 0), (0.42, 0.26), (0.34, 0.26)], flat("fffaf0"), (x * 1.0, y + 0.02, z - 0.55))
        ball("bernoccolo", (-0.55, -0.25, 4.05), (0.4, 0.36, 0.42), flat("f0808a", coat=0.5))
        for a in (0, 90):
            box("cerotto", (0.5, 0.05, 0.16), flat("ffe0b8"), (0.75, -1.02, 3.55), (0, 45 + a, 24), bevel=0.02)
    for x, z in ((-1.25, 5.3), (-0.4, 5.65), (0.4, 5.35)):
        cutout([(math.cos(a) * r, math.sin(a) * r) for a, r in ((math.pi / 2 + i * math.pi / 5, 0.28 if i % 2 == 0 else 0.12) for i in range(10))], "ffd23a", (x, -0.6, z), glow=1)
    return dict(target=(0, 0, 2.9), lens=68)


def card_40():
    """Patzzibrax della Grandinata: il primo che spinge resta fuori."""
    orto("temporale", seed=4)
    hail(26, 15)
    yield
    with posed((0.05, -0.5, 2.7), (0, 9, 0), 1.12):
        pod(4, 5.0, 0.72, gap=0.92, faces=[dict(mouth="oh", eyes=2, open_=1.0, pupil=0.28, tilt=-14, look=(0.4, -1, 0.8)), dict(mouth="muso", eyes=2, open_=0.45, look=(0, -1, 0.9)), dict(mouth="urlo", eyes=2, tilt=26, iris="e2382e"), dict(mouth="boh", eyes=1, open_=0.9, look=(-0.6, -1, 0.3), iris="2f9f5a")])
    limbs([(0.75, -0.6, 3.2), (-0.6, -0.6, 2.6), (0.6, -0.6, 1.9)], [(0.05, -0.5, 0.7), (-0.35, -0.5, 0.7)], [(1, (1.9, -1.1, 4.0), "aperta"), (-1, (-1.75, -1.0, 3.2), "aperta"), (1, (1.7, -1.1, 1.3), "presa")], [(1, (0.5, -0.9, 0.17), 0, 10), (-1, (-0.75, -0.8, 0.17), 0, -10)], 0.95, ("8fd84a", "2f7a3a"))
    ball("grandine", (1.9, -1.35, 4.35), 0.26, flat("eaf8ff", coat=0.9))
    return dict(target=(0.05, 0, 2.95), lens=66)


def card_41():
    """Truccozilla dello Spaventapasseri: niente spavento. Solo lacrime."""
    campo("giorno")
    crow((1.75, -0.6, 0.05), (0, 0, -30), 1.25, mouth_open=True, look=(-0.4, -1, 0.3), open_=0.45)
    for x, s in ((1.45, -1), (2.05, 1)):
        for i in range(4):
            ball("lacrima", (x + s * (0.12 + i * 0.17), -1.35, 1.75 + 0.35 * math.sin(i * 0.9)), (0.08, 0.06, 0.12), flat("7fd0e8", coat=0.8))
    puddle(1.75, -1.7, 0.7, 0.3)
    yield
    with posed((-0.75, -0.3, 0), (0, -5, 10)):
        veg("cipolla", 2, "ghigno", (1.5, -1.2, 1.3, "aperta"), (-1.55, -0.9, 1.3, "presa"), open_=0.5, look=(0.7, -1, -0.3), iris="8a3fd0")
    return dict(target=(0.1, 0, 2.55), lens=69)


def card_42():
    """Tatto il Bitorzoluto: primo premio, categoria bernoccoli."""
    fiera(("8f63ea", "ffd23a"))
    podium(0, -0.2)
    yield
    with posed((0, -0.3, 1.2), size=0.92):
        b, f = veg("cavolfiore", 2, "riso", (1.65, -0.9, 3.7, "presa", 0.42), (-1.55, -1.2, 1.4, "presa"), color=("fff0b8", "b8907a"), open_=0.55, tilt=12, iris="2f9f5a", look=(0.2, -1, 0.2))
        gold = flat("f7c23a", coat=0.9)
        lathe("coppa", [(0, 0), (0.35, 0), (0.3, 0.12), (0.08, 0.2), (0.08, 0.5), (0.4, 0.75), (0.5, 1.25), (0.42, 1.25), (0, 0.9)], gold, (1.65, -1.2, 3.65))
        for s in (-1, 1):
            tube("ansa", [(1.65 + s * 0.45, -1.2, 4.75, 0.05), (1.65 + s * 0.8, -1.2, 4.7, 0.05), (1.65 + s * 0.72, -1.2, 4.4, 0.05), (1.65 + s * 0.35, -1.2, 4.35, 0.05)], gold)
        p = f.world(0.62, -0.98, 0.3)
        for s in (-1, 1):
            cutout([(0, 0), (s * 0.12, -0.6), (s * 0.24, -0.5), (s * 0.34, -0.6), (s * 0.2, 0)], "4a90d9", p + V((0, 0.05, 0)))
        burst(p, 0.34, "e2382e", 12, inner=0.85)
        ball("bottone", p + V((0, -0.06, 0)), (0.17, 0.05, 0.17), flat("ffd23a", coat=0.6))
    return dict(target=(0.05, 0, 3.35), lens=66)


def card_43():
    """Trufolauro il Bitorzoluto: la bilancia mente. Mente sempre."""
    mercato(("f2a03a", "fff6e4"))
    yield
    box("bilancia", (2.9, 1.9, 0.45), flat("e2483c", coat=0.6), (0, -0.4, 0.23), bevel=0.12)
    box("pedana", (2.5, 1.5, 0.1), flat("cfd6e6", coat=0.8), (0, -0.3, 0.5), bevel=0.04)
    lathe("quadrante", [(0, 0), (0.62, 0), (0.62, 0.1), (0, 0.1)], flat("fffaf0", coat=0.4), (0, -1.38, 0.32), (70, 0, 0))
    lathe("anello", [(0.6, 0), (0.7, 0), (0.7, 0.14), (0.6, 0.14)], flat("5a5468"), (0, -1.38, 0.32), (70, 0, 0))
    tube("ago", [(0, -1.52, 0.33, 0.05), (0.42, -1.42, 0.52, 0.02)], flat("e2382e"), per=2, seg=8)
    with posed((0, -0.2, 0.55), (10, 0, 0)):
        veg("pomodoro", 2, "urlo", (1.7, -0.8, 3.0, "aperta"), (-1.7, -0.8, 3.0, "aperta"), w=3.2, h=2.5, ribs=9, open_=0.95, pupil=0.28, tilt=16, look=(0, -1, -0.8), iris="2f9f5a", color=("f2603a", "8f2030"))
    return dict(target=(0, 0, 2.5), lens=70)


def card_44():
    """Frodorso il Piccante: per lui è una sdraio con riscaldamento."""
    cucina(6, "f4ead8", "c97ab0")
    fornello(0, -0.6, True, 1.7)
    for x in (-1.1, -0.4, 0.3, 1.0):
        flame((x, -1.0, 0.35), 0.62, 0)
    yield
    with posed((-1.55, -0.6, 1.35), (0, 62, 0), 0.9):
        b, f = veg("peperoncino", 2, "ghigno", (1.0, -0.9, 4.2, "aperta", 0.7), (-1.55, -0.7, 3.0, "presa", 0.5), feet=((0.75, -0.6, -0.7, 10), (-0.35, -0.9, -0.55, 10)), lift=0.2, color=("7fd04a", "1f7a3f"), limb=("e2563a", "8f2430"), brows=False)
        shades(f.world(0, 0.27, 0.34), 0.75)
    return dict(target=(0.1, 0, 2.65), lens=68)


def card_45():
    """Bugaffo della Grandinata: e adesso chi glielo dice al cielo di smettere? Lui."""
    orto("temporale", seed=9)
    hail(26, 21)
    yield
    with posed((0, -0.3, 0), (0, 5, 0)):
        b, f = veg("cavolo", 2, "urlo", (1.65, -0.7, 4.5, "presa", 0.55), (-1.65, -1.0, 1.1, "presa"), tilt=30, look=(0.4, -1, 0.9), iris="ffb52e", shoes="ffd23a")
    burst((1.85, -0.6, 5.6), 0.5, "fff04a", 9)
    return dict(target=(0.05, 0, 2.95), lens=67)


def card_46():
    """Mornenocchio il Piccante: l'alito, soprattutto."""
    fiera(("4fae5c", "ffd23a"))
    yield
    with posed((-0.95, -0.2, 0), (0, 4, 34)):
        veg("aglio", 2, "urlo", (1.4, -1.1, 1.6, "aperta"), (-1.55, -0.8, 1.2, "presa"), open_=0.4, tilt=14, iris="2f9f5a", mouth_h=0.42)
    for x, z, r in ((0.25, 1.5, 0.24), (0.85, 1.85, 0.4), (1.65, 2.5, 0.55), (2.1, 3.5, 0.4)):
        steam(((x, -1.45 + x * 0.1, z, r),), "a8e04a")
    with posed((0.2, -1.9, 0.5), (0, 80, 0), 0.4):
        veg("pomodoro", 2, "oh", (1.8, -0.7, 2.8, "aperta"), (-1.8, -0.7, 2.6, "aperta"), open_=0.12, tilt=0)
    return dict(target=(0.15, 0, 2.6), lens=68)


def card_47():
    """Speneldo dello Spaventapasseri: assunto. Lo stipendio è in cornacchie."""
    campo("rosa")
    yield
    with posed((0, -0.1, 0), size=0.95):
        veg("porro", 2, "muso", (2.35, -0.35, 2.65, "aperta", 0.5), (-2.35, -0.35, 2.55, "aperta", 0.5), open_=0.4, tilt=28, look=(0.6, -1, 0.4), iris="e2762e", w=2.0)
        for x, z, a, q in ((1.25, 2.55, -20, 0.62), (1.9, 2.72, 10, 0.55), (-1.3, 2.5, 25, 0.66), (-2.05, 2.68, 0, 0.5)):
            crow((x, -0.4, z), (0, 0, a), q, look=(-0.3 if x > 0 else 0.3, -1, 0))
        crow((0.05, -0.75, 4.55), (0, 0, 10), 0.6)
    return dict(target=(0, 0, 3.15), lens=64)


def card_48():
    """Froruzilla Senza Condimento: in guardia, pepe!"""
    tavola(("e2483c", "fff6ea"), "e8c890")
    with posed((1.75, -0.4, 0.15), (0, 14, 0), 1.25):
        bottle((0, 0, 0), kind="pepe")
    tube("stecchino", [(1.25, -1.0, 1.4, 0.05), (0.2, -1.4, 3.0, 0.02)], flat("e8c890"), per=2, seg=8)
    yield
    with posed((-0.95, -0.4, 0), (0, 10, 34), 0.98):
        veg("carota", 2, "ringhio", (1.65, -1.0, 2.1, "presa", 0.5), (-1.5, -0.2, 3.9, "aperta", 0.55), feet=((0.95, -0.9, 0.17), (-0.75, 0.6, 0.17, -20)), color=("ffc83a", "c9782a"), look=(0.4, -1, -0.1), iris="2f9fd0")
    tube("lama", [(0.35, -1.75, 2.15, 0.05), (1.75, -1.3, 3.3, 0.02)], flat("cfd6e6", coat=0.9), per=2, seg=8)
    burst((1.0, -1.7, 2.78), 0.32, "fff04a", 8)
    return dict(target=(0.1, 0, 2.95), lens=67)


def card_49():
    """Bugazilla Senza Condimento: l'aceto è mosso, ma si rema."""
    tavola(("4a90d9", "8fc8f0"), "ffd8a0")
    puddle(0, -0.9, 3.6, 1.6, "b83a5a")
    for x, y in ((-2.2, -2.0), (0.4, -2.3), (2.1, -1.9), (-0.9, -1.75)):
        tube("onda", [(x - 0.4, y, 0.1, 0.04), (x - 0.15, y, 0.24, 0.05), (x + 0.1, y, 0.12, 0.04), (x + 0.35, y, 0.24, 0.05), (x + 0.6, y, 0.1, 0.02)], flat("f08aa0", glow=1), seg=6)
    yield
    with posed((0, -0.4, 0.1), (0, -9, 0)):
        with posed((-0.1, 0, 1.0), size=0.9):
            veg("ravanello", 2, "ringhio", (1.55, -1.4, 1.7, "presa"), (0.45, -1.7, 1.15, "presa"), feet=None, look=(0.8, -1, 0), iris="ffb52e", tilt=24, lean=(0, 8, 0))
        bowl((0, 0, 0), 1.15, "ffd23a", "e2483c")
        ladle((1.05, -1.95, 2.1), (0, -38, 0), 1.15, "forchetta", "b4bccf")
    drops(((2.3, -1.9, 1.0), (2.0, -2.0, 1.4), (-2.1, -1.5, 1.2)), 0.12, "e2607a")
    return dict(target=(0.05, 0, 2.55), lens=68)


def card_50():
    """Patnezilla Senza Condimento: il piatto è suo, il tovagliolo anche. Buonanotte."""
    tavola(("4fae5c", "fff6ea"))
    lathe("piatto", [(0, 0.02), (1.9, 0.02), (2.55, 0.22), (2.5, 0.28), (1.85, 0.1), (0, 0.1)], flat("fffaf0", coat=0.6), (0, -0.2, 0))
    ladle((-2.75, -0.5, 0.1), (90, 0, 184), 1.1, "forchetta", "b4bccf")
    ladle((2.75, -0.4, 0.1), (90, 0, 180), 1.1, "coltello")
    yield
    with posed((0.1, -2.0, 0.95), (-86, 0, 8), 0.95):
        veg("melanzana", 2, "boh", (1.6, -0.6, 3.6, "aperta", 0.5), (-1.45, -0.7, 0.9, "aperta"), feet=((0.6, -0.3, -0.75, 40), (-0.6, -0.3, -0.75, 40)), lift=0, open_="dorme", color=("8a4fc8", "34185a"))
        frond((0.05, -1.35, 1.25), (0, 0.12, -1), (0, -1, 0), 1.9, 1.6, "ffd8d8", "f26a7a", 0.012, 3, bend=0.0, tip=0.45, name="tovagliolo")
    zeds((0.9, 1.1, 1.9), 1.25)
    return dict(eye_at=(-0.4, -8.8, 9.5), target=(0, 0.1, 0.5), lens=66)


def card_51():
    """Spezzildo a Chilometro Zero: dal campo al banco, ventidue centimetri. Verificati."""
    mercato(("4a90d9", "fff6e4"))
    yield
    veg("carciofo", 2, "boh", (1.75, -1.25, 1.65, "presa"), (-1.75, -1.25, 1.6, "presa"), open_=0.5, tilt=18, look=(0.4, -1, -0.5), iris="8a3fd0", shoes="e2382e")
    box("nastro", (3.4, 0.05, 0.3), flat("ffd23a", coat=0.3), (0, -1.65, 1.62), (0, -1, 0), bevel=0.01)
    for i in range(-10, 11):
        box("tacca", (0.03, 0.06, 0.2 if i % 5 == 0 else 0.1), flat(INK), (i * 0.15, -1.66, 1.7 - (0.03 if i % 5 == 0 else 0) + i * 0.003), bevel=0.002)
    ball("rotella", (1.95, -1.6, 1.65), (0.42, 0.22, 0.42), flat("e2382e", coat=0.6))
    return dict(target=(0, 0, 2.6), lens=70)


def card_52():
    """Tagadorso Fuori Stagione: si è fatto il pupazzo a sua immagine."""
    neve()
    yield
    with posed((1.5, 0.3, 0), size=0.95):
        snowman((0, 0, 0), 1.0, False, False)
        for x, y, z, r in ((-0.35, 0, 2.62, 0.24), (0, -0.05, 2.78, 0.28), (0.35, 0, 2.62, 0.24), (-0.18, -0.2, 2.68, 0.22), (0.2, -0.2, 2.68, 0.22)):
            ball("neve", (x, y, z), r, flat("ffffff"))
        for s in (-1, 1):
            tube("sopracciglio", [(s * 0.05, -0.45, 2.48, 0.04), (s * 0.28, -0.38, 2.62, 0.03)], flat(INK), per=2, seg=6)
            tube("ramo", [(s * 0.45, 0, 1.6, 0.05), (s * 1.05, -0.1, 2.0, 0.04)], flat("7a4a2c"), per=2, seg=6)
        tube("bocca", [(-0.16, -0.4, 2.15, 0.03), (0, -0.43, 2.2, 0.03), (0.16, -0.4, 2.15, 0.03)], flat(INK), seg=6)
    with posed((-0.95, -0.7, 0), (0, 0, 16), 0.92):
        b, f = veg("cavolfiore", 2, "ghigno", (1.75, -0.7, 2.5, "aperta"), (-1.5, -1.1, 1.3, "presa"), open_=0.55, look=(0.8, -1, 0.1), iris="2f9f5a", shoes="e2382e")
        scarf(f, "e2382e", -1.0, 1.1, -1)
        ball("palla", (-1.5, -1.45, 1.5), 0.36, flat("ffffff"))
    return dict(target=(0.15, 0, 2.55), lens=68)


def card_53():
    """Sgraneffo Senza Condimento: il sale è finito. Era l'unico che gli piaceva."""
    tavola(("ffd23a", "fff6ea"), "b8a8e0")
    yield
    with posed((-0.25, -0.2, 0), (0, -6, 0)):
        veg("sedano", 2, "muso", (1.55, -1.1, 4.0, "presa", 0.5), (-1.1, -1.35, 1.7, "aperta"), open_=0.6, tilt=-22, look=(0.6, -1, 0.7), iris="4a90d9")
        bottle((1.6, -1.45, 4.75), (0, 172, 0), 1.1, "sale")
    for x, z in ((1.75, 2.85), (1.95, 2.35)):
        ball("granello", (x, -1.5, z), 0.05, flat("ffffff", glow=1))
    ball("lacrima", (0.35, -1.25, 2.3), (0.1, 0.07, 0.17), flat("7fd0e8", coat=0.9))
    return dict(target=(0.15, 0, 3.05), lens=67)


def card_54():
    """Sgranerello Fuori Stagione: pista nera, carota arancione."""
    neve()
    yield
    ball("pendio", (0.5, 0.3, -2.4), (6.5, 2.2, 2.9), flat("ffffff"), (0, 14, 0))
    with posed((0, -0.7, 1.0), (0, 24, 26), 0.92):
        b, f = veg("carota", 2, "urlo", (1.6, -0.5, 2.0, "presa"), (-1.6, -0.6, 2.6, "presa"), feet=((0.45, -0.3, 0.2), (-0.45, -0.3, 0.2)), open_=0.98, pupil=0.27, tilt=-14, look=(0.4, -1, -0.2), iris="2f9f5a", shoes="4a90d9")
        scarf(f, "8f63ea", -1.05, 1.0, -1)
        for x in (-0.5, 0.5):
            tube("sci", [(x, 1.5, 0.0, 0.1), (x, -1.4, 0.0, 0.12), (x, -2.1, 0.12, 0.11), (x, -2.45, 0.5, 0.05)], flat("e2382e", coat=0.7), squash=0.5)
        for x, z, q in ((1.6, 2.0, 1), (-1.6, 2.6, -1)):
            tube("racchetta", [(x, -0.6, z + 0.25, 0.05), (x + q * 0.35, 0.3, z - 1.7, 0.04)], flat("5a5468"), per=2, seg=8)
    for x, y, z, r in ((-1.9, -0.8, 1.6, 0.3), (-2.3, -0.7, 2.2, 0.22), (-1.5, -1.2, 1.1, 0.26), (-2.5, -0.9, 1.4, 0.2)):
        steam(((x, y, z, r),))
    return dict(target=(0.1, 0, 3.0), lens=64)


def card_55():
    """Bronruffo a Chilometro Zero: si vende da solo, e tira sul prezzo."""
    mercato(("8f63ea", "fff6e4"))
    yield
    with posed((-0.2, -0.2, 0.85), size=0.95):
        veg("rapa", 2, "riso", (1.7, -1.35, 2.6, "presa", 0.55), (-1.65, -1.15, 1.2, "aperta"), feet=None, open_=0.55, iris="2f9f5a", color=("e2609a", "8f2a68"))
    box("banchetto", (4.6, 1.2, 0.16), flat("b87a3f"), (0, -1.5, 1.35), bevel=0.03)
    box("telo", (4.4, 0.1, 1.35), flat("f2a03a"), (0, -2.0, 0.65), bevel=0.02)
    for i in range(-3, 4):
        cutout([(-0.33, 0), (0.33, 0), (0, -0.5)], "fff6e4", (i * 0.66, -2.08, 1.28))
    steel = flat("cfd6e6", coat=0.8)
    c = V((1.45, -1.75, 3.55))
    tube("gancio", [(*(c + V((0, 0, 0.35))), 0.05), (*(c + V((0, 0, 0.0))), 0.05)], steel, per=2)
    tube("asta", [(*(c + V((-0.95, 0, 0.16))), 0.05), (*(c + V((0.95, 0, -0.16))), 0.05)], flat("f0b93a", coat=0.8), per=2)
    for s in (-1, 1):
        e = c + V((s * 0.9, 0, -s * 0.15))
        for q in (-0.35, 0.35):
            tube("filo", [(*e, 0.018), (*(e + V((q, 0, -0.9))), 0.018)], steel, per=1, seg=5)
        lathe("piatto", [(0, -0.12), (0.3, -0.08), (0.45, 0.05), (0, 0)], steel, e + V((0, 0, -0.92)))
    coins(((2.35, -1.75, 2.55, 3),))
    ball("ravanello", c + V((-0.9, -0.05, -0.6)), 0.22, flat("e2305a", coat=0.7))
    return dict(target=(0.15, 0, 2.95), lens=66)


def card_56():
    """Ploganocchio della Grandinata: il chicco più grosso l'ha trovato lui. Con la testa."""
    orto("temporale", seed=6)
    hail(20, 30)
    yield
    with posed((0, -0.2, 0), (0, -9, 0)):
        veg("melanzana", "storti", "lingua", (1.65, -0.8, 1.5, "aperta"), (-1.7, -0.7, 1.7, "aperta"), h=3.3, open_=0.7, tilt=-22, look=(0.3, -1, 0.5), iris="2fa86a", bare=True, feet=((0.45, -0.5, 0.17, 0, -28), (-0.45, -0.5, 0.17, 0, 28)))
        ball("grandinone", (0.15, -0.1, 4.85), (0.95, 0.9, 0.9), flat("d8f0ff", coat=0.95), (0, 0, 20))
        for a in (200, 340):
            d = V((math.cos(math.radians(a)), 0, math.sin(math.radians(a))))
            tube("crepa", [(*(V((0.15, -0.95, 4.8)) + d * 0.1), 0.02), (*(V((0.15, -0.88, 4.85)) + d * 0.5), 0.02)], flat("5a88c8"), per=2, seg=5)
    for i, (x, z) in enumerate(((-1.55, 4.4), (-1.3, 5.6), (1.0, 5.9), (1.45, 4.6))):
        cutout([(math.cos(a) * r, math.sin(a) * r) for a, r in ((math.pi / 2 + j * math.pi / 5, 0.3 if j % 2 == 0 else 0.13) for j in range(10))], "ffd23a", (x, -0.8, z), (0, i * 20, 0), glow=1)
    return dict(target=(0, 0, 3.1), lens=66)


def card_57():
    """Bumbamino il Piccante: due maracas e il condominio non dorme più."""
    fiera(("e2382e", "f2a03a"))
    notes(((-2.1, -0.3, 5.2, -14), (2.1, -0.3, 5.6, 12)), "7a2a8a")
    yield
    with posed((0, -0.3, 0), (0, -10, 0), 0.96):
        b, f = veg("peperoncino", 2, "urlo", (1.65, -0.8, 4.0, "presa", 0.55), (-1.6, -0.9, 2.6, "presa", 0.5), feet=((1.3, -0.5, 0.75, 20), (-0.35, -0.4, 0.17)), color=("ffc02e", "c9601e"), open_=0.7, iris="8a3fd0", bare=True)
        straw_hat((0, 0, 4.72), 1.25, (0, 12, 0), "4fae5c")
        for x, z, a, c in ((1.7, 4.2, 20, "e2382e"), (-1.65, 2.8, -30, "4a90d9")):
            t = empty((x, -1.1, z), (0, a, 0))
            tube("manico", [(0, 0, -0.4, 0.07), (0, 0, 0.4, 0.07)], flat("c98a4c"), per=2).parent = t
            ball("maraca", (0, 0, 0.75), (0.38, 0.36, 0.48), flat(c, coat=0.7)).parent = t
            lathe("riga", [(0.375, 0.68), (0.39, 0.75), (0.375, 0.82)], flat("ffd23a"), parent=t)
    strokes((1.95, -1.2, 5.0), (0, 40, 80), 0.6, 0.85)
    strokes((-2.0, -1.2, 3.45), (110, 150, 190), 0.6, 0.85)
    return dict(target=(0, 0, 3.05), lens=65)


def card_58():
    """Trubiffo Mai Lessato: il mazzo era legato. Lui no."""
    cucina(7, "eaf0f4", "8fc86a")
    pot((1.9, 1.0, 0), 0.75, "8f63ea")
    yield
    with posed((-0.1, -0.3, 0), (0, 7, 0)):
        veg("asparago", 2, "ringhio", (1.65, -0.7, 3.7, "presa", 0.4), (-1.65, -0.7, 3.6, "presa", 0.4), w=1.9, tilt=28, iris="e2382e", feet=((0.8, -0.5, 0.17), (-0.8, -0.5, 0.17)))
    cord = flat("e8c890")
    for a, z in ((0, 1.6), (0.5, 1.3)):
        for s in (-1, 1):
            tube("spago", [(s * 0.7, -0.9, z, 0.06), (s * 1.35, -1.1, z + 0.35 - a, 0.06), (s * 1.75, -1.2, z - 0.1, 0.055), (s * 2.15, -1.2, z + 0.25, 0.03)], cord)
    strokes((0, -1.2, 1.5), (0, 180, -22, 202), 1.2, 1.5)
    for x, a in ((-2.2, -64), (2.3, 70)):
        with posed((x, -0.9, 0.35), (0, a, 0), 0.45):
            veg("asparago", 2, "oh", None, None, feet=None, open_=0.12, tilt=0, brows=False)
    return dict(target=(0, 0, 3.05), lens=66)


def card_59():
    """Plogagnac dello Spaventapasseri: l'altalena c'era già."""
    campo("rosa")
    with posed((-1.35, 0.5, 0.2), (0, 7, 0), 1.35):
        scarecrow(coat="5a8a4a")
    yield
    with posed((1.05, -0.4, 0.35), (0, -20, 0), 0.8):
        veg("aglio", 2, "riso", (0.45, -0.3, 5.0, "presa", 0.55), (-0.35, -0.3, 5.0, "presa", 0.55), feet=((1.3, -0.8, 0.5, 40), (0.3, -0.9, 0.25, 40)), open_=0.9, pupil=0.45, iris="2f8fd0", tilt=8, look=(0.2, -1, 0.3))
    for i in range(3):
        tube("scia", [(2.15 + i * 0.17, -0.5, 0.9 + i * 0.1, 0.045), (2.4 + i * 0.12, -0.5, 1.7 + i * 0.05, 0.045)], flat("ffffff", glow=1), per=2, seg=6)
    return dict(target=(-0.1, 0, 3.0), lens=64)


def card_60():
    """Spegaldo dello Spaventapasseri: il chicco è suo e non si discute."""
    campo("giorno")
    yield
    with posed((-0.95, -0.3, 0), (0, -13, 26), 0.92):
        veg("mais", 2, "ringhio", (1.5, -1.3, 2.5, "presa", 0.42), (0.75, -1.6, 2.35, "presa", 0.42), feet=((0.95, -0.9, 0.17, 15), (-0.4, 0.3, 0.17)), tilt=28, look=(0.7, -1, 0), iris="2f9f5a")
    with posed((2.0, -1.0, 1.35), (0, 12, -62), 1.15):
        crow((0, 0, 0), mouth_open=False, wings="aperte", look=(-0.5, -1, 0), open_=0.6)
    tube("foglia tirata", [(-0.05, -1.75, 2.4, 0.1), (0.6, -1.7, 2.5, 0.09), (1.15, -1.45, 2.55, 0.05)], flat("8fd04a"), squash=0.5)
    strokes((0.6, -1.8, 2.5), (60, 90, 120), 0.3, 0.55)
    return dict(target=(0.15, 0, 2.95), lens=65)


def card_61():
    """Tazzipone a Chilometro Zero: a questa velocità ci mette tre giorni. Ha chiamato un taxi."""
    strada()
    yield
    snail((-0.1, -0.4, 0), (0, 0, 0), 1.3)
    with posed((-0.55, -0.45, 2.85), (0, -8, 22), 0.72):
        veg("melanzana", 2, "muso", (1.35, -1.3, 1.5, "punta", 0.42), (-1.5, -1.0, 1.0, "presa"), feet=((0.95, -1.2, -0.7, 10), (-0.95, -1.2, -0.7, 10)), lift=0, open_=0.4, tilt=28, look=(0.6, -1, -0.2), iris="ffb52e")
        box("borsa", (0.9, 0.5, 0.65), flat("d9823c"), (-1.55, -1.05, 0.55), (0, 6, 0), bevel=0.08)
    tube("bava", [(-2.5, -0.5, 0.03, 0.1), (-3.6, -0.4, 0.03, 0.12)], flat("d8f0e8", coat=0.9), per=3, squash=0.3)
    return dict(target=(0.1, 0, 3.0), lens=66)


def card_62():
    """Spezzitto a Chilometro Zero: la mappa dice "sei qui". Non gli basta."""
    strada("sera")
    milestone((2.0, 0.6, 0), 1.2)
    yield
    with posed((-0.2, -0.3, 0), (0, -5, 0)):
        veg("sedano", "storti", "boh", (1.3, -1.45, 1.75, "presa", 0.34), (-1.35, -1.45, 1.75, "presa", 0.34), open_=0.85, tilt=-14, look=(0.3, -1, -0.7), iris="2f8fd0", h=3.9, face=(0.35, 1.0))
        for i in range(4):
            t = empty((-1.05 + i * 0.7, -1.72 + (0.07 if i % 2 else 0), 1.35), (-16, 0, 16 if i % 2 else -16))
            box("mappa", (0.72, 0.03, 1.35), flat("fff2cc" if i % 2 else "ffe8a8"), parent=t, bevel=0.005)
            ball("bosco", (0.05, -0.02, 0.35 - i * 0.2), (0.22, 0.02, 0.16), flat("8fca58")).parent = t
            tube("via", [(-0.34, -0.03, -0.1 + 0.12 * (i % 2), 0.03), (0, -0.03, 0.0, 0.03), (0.34, -0.03, 0.02 - 0.12 * (i % 2), 0.03)], flat("e2763a"), per=3, seg=6).parent = t
        for q in ((-1, 1), (1, 1)):
            tube("croce", [(0.75 - 0.12 * q[0], -1.82, 1.1, 0.04), (0.75 + 0.12 * q[0], -1.82, 1.35, 0.04)], flat("e2382e"), per=1, seg=6)
    return dict(target=(0.1, 0, 3.0), lens=66)


def card_63():
    """Buldo Senza Condimento: strike."""
    tavola(("f2c89a", "e8b47a"), "5a4a8f")
    for x, y, a, kind_ in ((0.9, 0.6, 32, "olio"), (1.9, 0.2, 55, "aceto"), (0.1, 1.2, -18, "sale"), (2.3, 1.0, 10, "pepe")):
        bottle((x, y, 0.5 if kind_ in ("olio", "aceto") else 1.5), (0, a, 0), 1.1, kind_)
    burst((1.35, 1.6, 1.6), 1.5, "ffe04a", 13, 4)
    yield
    with posed((-1.0, -0.8, 0), (0, 14, 24), 0.9):
        veg("cipolla", 2, "riso", (1.7, -1.0, 1.5, "aperta"), (-1.7, 0.2, 2.9, "aperta", 0.5), feet=((0.7, -0.9, 0.17), (-1.4, 0.7, 0.75, -40)), color=("fff4ea", "b8a0c0"), look=(0.7, -1, -0.2), iris="2f9f5a", open_=0.7)
    ball("oliva", (1.15, -1.0, 0.55), 0.55, flat("6f9f3a", coat=0.8))
    ball("peperoncino", (0.95, -1.5, 0.65), (0.15, 0.08, 0.15), flat("e2382e"))
    for i in range(3):
        tube("scia", [(-0.2 + i * 0.1, -1.35, 0.3 + i * 0.27, 0.04), (0.45, -1.35, 0.3 + i * 0.27, 0.04)], flat("ffffff", glow=1), per=1, seg=6)
    return dict(target=(0.15, 0, 2.55), lens=67)


def card_64():
    """Truruzilla del Solco Storto: scava da martedì. L'uscita era dall'altra parte."""
    sottoterra()
    worm([(-3.2, 1.0, 4.1), (-2.7, 0.9, 4.5), (-2.2, 0.8, 4.1), (-1.8, 0.7, 4.4)], 0.2)
    yield
    with posed((-0.15, -0.3, 0), (0, 12, -20)):
        b, f = veg("patata", 2, "ringhio", (1.65, -1.0, 2.4, "presa", 0.5), (0.95, -1.55, 1.55, "presa", 0.4), iris="ffb52e", shoes="e2b03a", feet=((0.95, -0.6, 0.17), (-0.85, 0.1, 0.17)), bare=True, color=("d8984a", "7f4a2c"), seed=4)
        t = V((0, 0, 0))
        lathe("casco", [(1.12, 0), (1.0, 0.5), (0.6, 0.85), (0, 0.95)], flat("ffd23a", coat=0.7), (-0.15, 0, 3.55))
        ball("lampada", (-0.1, -1.05, 3.95), 0.26, flat("fffbe0", glow=1))
        lathe("fascio", [(0.27, 0), (0.33, 0.12), (0.27, 0.12)], flat("5a5468"), (-0.1, -0.95, 3.95), (90, 0, 0))
    tube("manico", [(0.5, -1.9, 1.35, 0.07), (2.05, -1.55, 2.95, 0.07)], flat("c98a4c"), per=2)
    cutout([(-0.36, 0.45), (0.36, 0.45), (0.34, -0.3), (0, -0.7), (-0.34, -0.3)], "b8c0d0", (2.25, -1.55, 3.2), (0, 224, 0), 0.95, 0.1)
    for x, y, z, r in ((2.3, -1.3, 4.2, 0.16), (1.7, -1.4, 4.35, 0.12), (2.5, -1.2, 3.8, 0.11), (1.2, -1.4, 4.0, 0.09)):
        ball("zolla", (x, y, z), r, flat("a8663f"))
    return dict(target=(0.1, 0, 2.6), lens=68)


def card_65():
    """Truganocchio il Bitorzoluto: non sono bitorzoli. Sono muscoli."""
    fiera(("4a90d9", "ffd23a"))
    yield
    with posed((0, -0.3, 0), (0, 4, 0), 0.98):
        veg("zenzero", 2, "ringhio", (1.75, -0.7, 3.2, "presa", 0.5), (-1.9, -0.7, 3.5, "presa", 0.5), w=2.8, arms=1.15, iris="4a90d9", tilt=26, feet=((0.8, -0.5, 0.17, 0, 25), (-0.8, -0.5, 0.17, 0, -25)))
        for s, x, z in ((1, 1.62, 2.45), (-1, -1.68, 2.55)):
            ball("bicipite", (x, -0.45, z), (0.34, 0.3, 0.32), flat("e8b870", coat=0.3))
        iron = flat("4a4460", coat=0.6)
        tube("bilanciere", [(-2.55, -0.95, 3.85, 0.07), (0, -0.9, 4.35, 0.07), (2.5, -0.95, 3.55, 0.07)], flat("cfd6e6", coat=0.8))
        for x, z in ((2.35, 3.6), (-2.4, 3.9)):
            for q, r in ((0, 0.62), (0.2, 0.48)):
                lathe("disco", [(0, -0.08), (r, -0.08), (r, 0.08), (0, 0.08)], flat("e2382e" if q == 0 else "ffd23a", coat=0.5), (x + (q if x > 0 else -q), -0.95, z), (0, 90, 0))
    drops(((-0.7, -1.4, 4.4), (0.9, -1.4, 4.6)), 0.1)
    return dict(target=(0, 0, 2.9), lens=57)


def card_66():
    """Plogazilla dell'Annaffiatoio: doccia tiepida, foglia per foglia."""
    pozzo()
    yield
    can((-1.75, -0.1, 5.0), (0, 22, 0), 0.95, "f2a03a")
    for i in range(12):
        rngx = 0.1 + (i % 4) * 0.27
        tube("acqua", [(rngx + 0.2, -0.75, 5.35 - (i // 4) * 0.42, 0.035), (rngx + 0.25, -0.8, 5.05 - (i // 4) * 0.42, 0.035)], flat("8fdcf8", glow=1), per=1, seg=6)
    with posed((0.4, -0.5, 0), (0, 3, -8), 0.95):
        veg("lattuga", 2, "riso", (1.95, -0.8, 3.0, "presa", 0.4), (-1.7, -1.1, 1.3, "aperta", 0.4), open_="dorme", leaf=("8a3f6a", "d88ab0"), color=("f0f4b0", "a8b058"), limb=("c8dc7a", "7a8a48"))
        t = empty((2.0, -1.05, 3.1), (0, 30, 0), 0.9)
        box("spazzola", (0.32, 0.22, 1.1), flat("8f63ea", coat=0.5), parent=t, bevel=0.06)
        for i in range(5):
            tube("setola", [(-0.15, 0, -0.4 + i * 0.2, 0.05), (-0.42, 0, -0.4 + i * 0.2, 0.04)], flat(PAPER), per=1, seg=6).parent = t
    for x, y, z, r in ((-0.3, -1.5, 1.2, 0.2), (0.1, -1.7, 0.95, 0.27), (0.65, -1.7, 1.05, 0.22), (1.1, -1.6, 0.9, 0.3), (-1.4, -1.2, 3.6, 0.18), (2.1, -1.2, 4.6, 0.15), (-1.9, -1.2, 2.6, 0.12)):
        ball("bolla", (x, y, z), r, flat("e8fbff", coat=0.95))
    return dict(target=(0, 0, 3.15), lens=64)


def card_67():
    """Trururello dell'Annaffiatoio: occupato!"""
    pozzo()
    yield
    with posed((0, -0.4, 1.7), (0, -9, 0), 0.9):
        veg("peperoncino", 2, "urlo", (1.45, -1.0, 2.6, "presa", 0.4), (-1.35, -1.0, 1.2, "presa", 0.3), feet=None, color=("ff7a1e", "a8301e"), tilt=26, iris="2f9f5a", look=(0.2, -1, -0.2))
        ladle((1.5, -1.2, 3.2), (0, 192, 0), 0.7, "cucchiaio", "b4bccf")
    can((0, -0.4, 0), (0, 0, 0), 1.42, "4a90d9")
    for x, z in ((1.2, 2.25), (-1.35, 2.3), (1.6, 2.7)):
        drops(((x, -1.5, z),), 0.12)
    return dict(target=(0.15, 0, 3.0), lens=65)


def card_68():
    """Bronrulauro della Grandinata: cinque chicchi in aria e nessuno in testa."""
    orto("temporale", seed=11)
    hail(14, 33)
    yield
    with posed((0, -0.3, 0), (0, 3, 0)):
        veg("aglio", 2, "oh", (1.65, -1.2, 2.3, "aperta", 0.38), (-1.65, -1.2, 2.7, "aperta", 0.38), open_=0.9, look=(0.1, -1, 1.1), iris="8a3fd0", tilt=8, feet=((0.35, -0.5, 1.0, 10), (-0.35, -0.3, 0.17)), color=("fbeaf4", "a07ab8"), shoes="4fae5c")
        for x, z in ((1.95, 3.1), (1.6, 4.6), (0.55, 5.6), (-0.65, 5.7), (-1.65, 4.75), (-1.95, 3.6)):
            ball("grandine", (x, -1.35, z), 0.27, flat("eaf8ff", coat=0.95))
        tube("giro", [(1.95 * math.cos(a) * 0.86, -1.2, 3.1 + 2.1 * math.sin(a), 0.03) for a in (0.75 + i * 0.13 for i in range(5))], flat("ffffff", glow=1), seg=6)
        tube("giro", [(1.95 * math.cos(a) * 0.86, -1.2, 3.1 + 2.1 * math.sin(a), 0.03) for a in (1.95 + i * 0.13 for i in range(5))], flat("ffffff", glow=1), seg=6)
    return dict(target=(0, 0, 3.05), lens=66)


def card_69():
    """Plobidorso a Chilometro Zero: consegna in giornata. È già arrivata."""
    strada()
    yield
    with posed((0.05, -0.3, 0), (0, -5, 0)):
        van = flat("ffd23a", coat=0.7)
        box("cassone", (2.6, 1.9, 2.0), flat("fff6e4", coat=0.5), (-0.95, 0.1, 1.75), bevel=0.12)
        box("muso", (1.5, 1.8, 1.0), van, (1.15, 0.1, 1.15), bevel=0.2)
        box("cofano", (0.75, 1.7, 0.6), van, (2.05, 0.1, 0.95), bevel=0.2)
        box("riga", (2.62, 1.92, 0.35), van, (-0.95, 0.1, 1.1), bevel=0.03)
        for x in (0.42, 1.75):
            tube("montante", [(x, -0.72, 1.6, 0.07), (x - (0.22 if x > 1 else 0), -0.72, 2.75, 0.07)], van, per=2)
        box("tettuccio", (1.65, 1.8, 0.16), van, (0.98, 0.1, 2.8), bevel=0.06)
        for x in (-1.4, 1.45):
            lathe("ruota", [(0, -0.16), (0.52, -0.16), (0.6, 0), (0.52, 0.16), (0, 0.16)], flat("3a3448", coat=0.3), (x, -0.9, 0.55), (90, 0, 0))
            lathe("cerchio", [(0, 0), (0.28, 0), (0, 0.08)], flat("cfd6e6", coat=0.7), (x, -1.06, 0.55), (90, 0, 0))
        ball("faro", (2.42, -0.55, 1.0), (0.12, 0.2, 0.2), flat("fff2a0", glow=1))
        # sulla fiancata: carota e pomodoro
        ball("tondo", (-0.95, -0.85, 2.05), (0.55, 0.04, 0.55), flat("8fca58"))
        ball("pomodoro", (-0.95, -0.9, 2.0), (0.32, 0.04, 0.3), flat("e2382e"))
        cutout([(-0.25, 0.05), (0, -0.05), (0.25, 0.05), (0.1, 0.08), (0.05, 0.25), (-0.05, 0.25), (-0.1, 0.08)], "2f7a3a", (-0.95, -0.96, 2.22))
        with posed((0.95, -0.55, 1.35), (0, 6, 10), 0.62):
            veg("cipolla", 2, "urlo", (2.0, -0.9, 2.4, "presa", 0.5), (-1.5, -1.0, 0.5, "presa"), feet=None, w=2.4, h=2.7, tilt=28, iris="e2382e", look=(0.5, -1, 0))
        steam(((-2.6, -0.3, 0.6, 0.24), (-2.65, -0.2, 1.1, 0.15)))
        for i, (x, c, r) in enumerate(((-1.6, "ff8a1f", 0.3), (-1.0, "8f63ea", 0.34), (-0.4, "4fae5c", 0.3))):
            ball("carico", (x, -0.1, 2.95), (r, r, r * 1.2), flat(c, coat=0.6))
            sprout((x, -0.1, 3.2), 0.5, i)
        for z in (2.85, 3.05):
            tube("corda", [(-2.15, -0.7, z - 0.1, 0.03), (-0.9, -0.75, z + 0.1, 0.03), (0.25, -0.7, z - 0.1, 0.03)], flat("e8c890"), seg=6)
    return dict(target=(0, 0, 2.6), lens=66)


def card_70():
    """Tanepone del Solco Storto: ha piovuto nel solco. Rafting."""
    orto("sole", 0.8, seed=4, skip=2.6)
    puddle(0, -1.0, 3.4, 1.5, "6fc0ea")
    tube("fiume", [(0.3, 0, -0.02, 1.6), (-0.6, 2.2, -0.02, 0.9), (0.5, 4.2, -0.02, 0.6), (-0.3, 6.5, -0.02, 0.4)], flat("6fc0ea", coat=0.5), squash=0.04)
    yield
    with posed((0, -0.6, 1.5), (0, -14, 0)):
        with posed((0, 0, -0.3), (-14, 90, 0)):
            pod(5, 5.0, 0.72, peas=False)
        for i, (e, m, o, l) in enumerate(((2, "urlo", 0.98, (0.5, -1, 0)), (2, "muso", 0.4, (0.3, -1, 0)), (1, "riso", 0.8, (0, -1, 0.3)), (2, "oh", 1.0, (0.4, -1, -0.5)))):
            head((1.62 - i * 1.08, -0.35, 0.3 + 0.12 * (i % 2)), 0.6, PEA, e, m, open_=o, look=l, tilt=-14 if m == "oh" else 22, iris=("e2382e", "2f8fd0", "e2762e", "8a3fd0")[i])
        limbs([(1.2, -0.7, 0.2), (0.9, -0.7, 0.2), (-1.1, -0.7, 0.2)], [], [(1, (2.3, -1.6, 0.75), "presa"), (1, (1.75, -1.6, -0.15), "presa"), (-1, (-1.6, -1.0, 1.6), "aperta")], [], 0.8, LEAF)
        tube("remo", [(2.6, -1.75, 1.25, 0.06), (1.35, -1.75, -0.8, 0.06)], flat("c98a4c"), per=2)
        ball("pala", (1.17, -1.75, -1.1), (0.24, 0.08, 0.42), flat("e2483c", coat=0.4), (0, 32, 0))
    for x, z, r in ((-2.2, 0.55, 0.2), (2.35, 0.9, 0.18), (0.2, 0.3, 0.22), (1.9, 0.4, 0.24)):
        drops(((x, -1.9, z), (x + 0.3, -1.9, z + 0.4)), r * 0.6)
    return dict(target=(0, 0, 2.55), lens=66)


def card_71():
    """Blarello dell'Annaffiatoio: vuole crescere entro stasera."""
    pozzo()
    yield
    with posed((-0.55, -0.4, 0), (0, -5, 0), 0.93):
        veg("mais", 2, "muso", (1.35, -0.9, 5.4, "presa", 0.5), (-1.55, -1.0, 1.5, "presa"), open_=0.35, tilt=18, look=(0.2, -1, 0.9), iris="2f9f5a", h=3.6, shoes="e2382e")
    can((1.75, -0.7, 5.05), (0, 28, 180), 0.72, "e2607a")
    for i in range(9):
        x = -0.35 + (i % 3) * 0.26
        tube("acqua", [(x + 0.1, -0.95, 5.35 - (i // 3) * 0.3, 0.035), (x + 0.05, -0.95, 5.1 - (i // 3) * 0.3, 0.035)], flat("8fdcf8", glow=1), per=1, seg=6)
    # il metro sul muretto per vedere quanto cresce
    box("asta", (0.32, 0.1, 5.2), flat("ffd23a"), (-2.35, 0.2, 2.6), bevel=0.02)
    for i in range(16):
        box("tacca", (0.12 if i % 2 else 0.22, 0.12, 0.04), flat(INK), (-2.28, 0.19, 0.3 + i * 0.31), bevel=0.003)
    puddle(-0.4, -1.2, 1.2, 0.5)
    return dict(target=(0, 0, 3.0), lens=65)


def card_72():
    """Ploccoffo dell'Annaffiatoio: il becco suona in si bemolle."""
    pozzo(hose=False)
    notes(((1.9, -0.5, 5.6, 10), (-2.2, -0.4, 5.4, -14), (0.9, -0.2, 6.3, 5)), "5a2a8a")
    yield
    with posed((-0.75, -0.4, 0), (0, -10, 32), 0.92):
        veg("zucchina", 2, "oh", (1.25, -1.6, 2.35, "presa", 0.4), (0.35, -1.75, 2.0, "presa", 0.4), open_="dorme", feet=((0.7, -0.8, 0.45, 35), (-0.5, 0.0, 0.17)), color=("f2c83a", "b0761e"), limb=("8fd05a", "3f8a48"))
    with posed((1.15, -1.75, 2.35), (0, -12, 0), 0.72):
        gold = flat("f7c23a", coat=0.9)
        tube("becco", [(-1.55, 0, 0.55, 0.13), (-0.7, 0, 0.6, 0.14), (0.0, 0, 0.75, 0.2)], gold)
        lathe("campana", [(0.18, 0), (0.24, 0.35), (0.42, 0.75), (0.9, 1.15), (0.82, 1.16), (0.3, 0.7)], gold, (-0.15, 0, 0.72), (0, 78, 0))
        lathe("serbatoio", [(0, 0), (0.6, 0), (0.55, 0.85), (0, 0.85)], flat("46b8a4", coat=0.7), (-0.35, 0.05, -0.55))
        tube("manico", [(0.2, 0, 0.1, 0.07), (0.75, 0, 0.1, 0.07), (0.75, 0, -0.45, 0.07), (0.25, 0, -0.5, 0.07)], flat("46b8a4", coat=0.7))
    return dict(target=(0.15, 0, 3.0), lens=66)


def card_73():
    """Frofolauro dell'Annaffiatoio: chi è asciutto è un nemico."""
    pozzo(hose=False)
    yield
    with posed((-0.65, -0.2, 0), (0, -6, 26), 0.95):
        veg("pomodoro", 2, "riso", (1.35, -1.55, 1.7, "presa", 0.45), (0.3, -1.95, 1.35, "presa", 0.42), tilt=28, open_=0.55, look=(0.4, -1, 0), iris="2f9f5a", feet=((0.8, -0.8, 0.17), (-0.9, 0.2, 0.17)), shoes="ffd23a")
    green = flat("3fa85a", coat=0.6)
    tube("tubo", [(2.2, 1.0, 2.0, 0.1), (2.5, 0.2, 0.9, 0.1), (1.4, -0.6, 0.12, 0.1), (-0.8, -1.9, 0.12, 0.1), (-0.8, -2.2, 0.8, 0.1), (-0.2, -2.05, 1.3, 0.1), (0.75, -1.9, 1.7, 0.1)], green)
    lathe("lancia", [(0.16, 0), (0.16, 0.35), (0.1, 0.7), (0.14, 0.8), (0, 0.8)], flat("f0b93a", coat=0.8), (0.7, -1.9, 1.68), (0, 62, 0))
    for i in range(6):
        a = 0.18 + i * 0.1
        tube("getto", [(1.4, -1.95, 2.05, 0.07), (2.0, -2.05, 2.2 + i * 0.16, 0.09), (2.95, -2.2, 2.1 + i * 0.42, 0.13)], flat("8fdcf8" if i % 2 else "c8f0ff", glow=1), seg=8)
    drops(((1.6, -2.2, 3.4), (2.1, -2.2, 4.2), (2.3, -2.2, 1.6), (1.5, -2.2, 1.35)), 0.14)
    return dict(target=(0.2, 0, 2.55), lens=67)


def card_74():
    """Blabildo il Bitorzoluto: uno spicchio se ne va di casa. "Fai come credi"."""
    strada("sera")
    yield
    with posed((-0.65, -0.1, 0), (0, -3, 8), 0.98):
        veg("aglio", 2, "muso", (1.45, -1.0, 2.0, "aperta"), (-1.45, -1.1, 1.0, "presa"), open_=0.5, tilt=-18, look=(0.8, -1, -0.5), iris="2f8fd0", w=3.0)
    with posed((1.65, -1.3, 0), (0, 6, -28), 0.5):
        with posed((0, 0, 0.7)):
            head((0, 0, 1.25), 1.15, ("fffaf0", "b4a6cc"), 2, "ringhio", (0.95, 0.9, 1.2), tilt=28, iris="e2382e", look=(0.3, -1, 0.1))
            tube("punta", [(0, 0, 2.4, 0.3), (0.05, 0, 2.9, 0.12), (0.2, 0, 3.15, 0.03)], flat("fffaf0"))
        limbs([(0.95, -0.2, 1.8), (-0.95, -0.2, 1.8)], [(0.35, -0.1, 0.9), (-0.35, -0.1, 0.9)], [(1, (1.55, -0.8, 1.0), "presa"), (-1, (-1.4, -0.6, 2.9), "aperta")], [(1, (0.6, -0.7, 0.3), 25, 10), (-1, (-0.5, 0.1, 0.17), 0, -10)], 1.1, ("e0c8d8", "8f6aa0"))
        box("valigia", (1.1, 0.5, 0.8), flat("e2483c", coat=0.3), (1.75, -0.95, 0.45), bevel=0.08)
        tube("maniglia", [(1.5, -0.95, 0.85, 0.05), (1.55, -0.95, 1.05, 0.05), (1.95, -0.95, 1.05, 0.05), (2.0, -0.95, 0.85, 0.05)], flat("7a2028"))
    return dict(target=(0.25, 0, 2.7), lens=60)


def card_75():
    """Ribimino il Piccante: tre fiammelle e nessuna scottatura. Finora."""
    fiera(("8f63ea", "e2382e"))
    yield
    with posed((0, -0.3, 0), (0, -4, 0), 0.95):
        veg("cipolla", 2, "riso", (1.65, -1.1, 2.3, "aperta", 0.42), (-1.65, -1.1, 1.9, "aperta", 0.42), color=("e2483c", "8a1f34"), look=(0.3, -1, 0.9), open_=0.8, iris="ffd23a", feet=((0.6, -0.4, 0.17), (-1.15, -0.4, 0.8, 30)), sprout=False)
        for x, z, s, r in ((1.75, 2.75, 0.62, 0), (1.45, 4.55, 0.66, 30), (0.0, 5.3, 0.7, -8), (-1.5, 4.2, 0.64, -34), (-1.75, 2.35, 0.6, 0)):
            flame((x, -1.35, z), s, r)
    return dict(target=(0, 0, 3.05), lens=66)


def card_76():
    """Rifozilla il Bitorzoluto: una stiratina e torna liscia."""
    capanno()
    yield
    with posed((-0.2, -0.3, 0), (0, -5, 0)):
        veg("zucchina", 2, "ringhio", (1.15, -1.55, 1.9, "presa", 0.42), (-1.6, -0.8, 2.6, "aperta"), w=2.2, open_=0.6, tilt=-16, look=(0.4, -1, -0.8), iris="e2762e", color=("6fae4a", "2a5f3a"), flower=False)
        for x, z, r in ((-0.95, 3.7, 0.26), (0.98, 3.9, 0.3), (-0.6, 4.55, 0.24), (-0.95, 1.75, 0.27), (0.75, 1.1, 0.2), (0.45, 4.7, 0.2)):
            ball("bitorzolo", (x, -0.35, z), r, flat("8fc85a", coat=0.5))
    t = empty((0.55, -1.75, 1.55), (-78, 12, 0), 0.95)
    lathe("piastra", [(0, 0), (0.62, 0), (0.6, 0.1), (0, 0.1)], flat("cfd6e6", coat=0.9), parent=t).scale = (0.85, 1.35, 1)
    ball("ferro", (0, 0.1, 0.12), (0.5, 0.72, 0.32), flat("e2382e", coat=0.7)).parent = t
    tube("manico", [(0, 0.55, 0.35, 0.09), (0, 0.45, 0.72, 0.1), (0, -0.2, 0.72, 0.1), (0, -0.45, 0.3, 0.08)], flat("3a3448", coat=0.5)).parent = t
    steam(((-0.35, -1.9, 1.15, 0.2), (1.35, -1.9, 1.0, 0.22), (1.55, -1.7, 2.4, 0.16)))
    return dict(target=(0, 0, 2.95), lens=67)


def card_77():
    """Mormino Fuori Stagione: d'agosto albero di Natale, d'inverno pannocchia."""
    neve()
    yield
    b, f = veg("mais", 2, "riso", (1.7, -0.8, 3.3, "aperta"), (-1.65, -0.9, 1.4, "presa"), open_=0.7, iris="2f9f5a", shoes="e2382e")
    colors = ("e2382e", "4a90d9", "4fae5c", "f26ab0", "fff04a")
    for z0, z1, y in ((1.35, 1.85, 0), (4.0, 4.35, 0)):
        pts = []
        for i in range(13):
            a = math.pi * (1.02 + 0.96 * i / 12)
            z = z0 + (z1 - z0) * i / 12
            half = f.side(z - 0.7, 1) + 0.22
            pts.append((math.cos(a) * half, math.sin(a) * half - 0.05, z))
        tube("filo", [(*p, 0.035) for p in pts], flat("1f5f3a"), per=3, seg=6)
        for i, p in enumerate(pts[1::2]):
            ball("lucina", V(p) + V((0, -0.1, -0.12)), (0.13, 0.13, 0.18), flat(colors[i % 5], glow=1))
    cutout([(math.cos(a) * r, math.sin(a) * r) for a, r in ((math.pi / 2 + i * math.pi / 5, 0.5 if i % 2 == 0 else 0.21) for i in range(10))], "ffd23a", (0, -0.25, 5.35), glow=1, thick=0.14)
    for x, c, r in ((-1.9, "4a90d9", "ffd23a"), (1.85, "e2382e", "fffaf0")):
        box("pacco", (0.9, 0.8, 0.8), flat(c, coat=0.3), (x, -1.2, 0.4), (0, 0, 14), bevel=0.03)
        for q in ((0.16, 0.82, 0.82), (0.92, 0.82, 0.14)):
            box("nastro", q, flat(r), (x, -1.2, 0.4), (0, 0, 14), bevel=0.01)
        for s in (-1, 1):
            ball("fiocco", (x + s * 0.16, -1.2, 0.9), (0.18, 0.1, 0.12), flat(r), (0, s * -25, 0))
    return dict(target=(0, 0, 2.95), lens=67)


def card_78():
    """Cicbilauro il Bitorzoluto: basta un mattarello e molta pazienza."""
    cucina(8, "fbeedd", "e28aa8")
    yield
    with posed((-0.1, -0.3, 0), (0, 8, 0)):
        b, f = veg("barbabietola", 2, "ringhio", (1.6, -1.65, 1.35, "presa", 0.45), (-1.6, -1.65, 1.35, "presa", 0.45), open_=0.5, tilt=26, look=(0, -1, -0.5), iris="ffd23a", face=(0.25, 0.86))
        for x, z, r in ((-1.2, 2.9, 0.26), (1.25, 2.6, 0.24), (0.95, 3.15, 0.2), (-0.8, 3.25, 0.2), (-1.3, 2.1, 0.22), (1.3, 1.8, 0.2)):
            ball("bitorzolo", (x, -0.3, z), r, flat("c83a72", coat=0.6))
        wood = flat("e8b878", coat=0.4)
        lathe("mattarello", [(0, -1.05), (0.34, -1.05), (0.36, 0), (0.34, 1.05), (0, 1.05)], wood, (0, -1.8, 1.35), (0, 90, 0))
        for s in (-1, 1):
            lathe("manico", [(0.1, 0), (0.14, 0.3), (0.13, 0.55), (0, 0.6)], flat("b87a3f", coat=0.4), (s * 1.05, -1.8, 1.35), (0, s * 90, 0))
    for x, z, r in ((-2.1, 0.3, 0.3), (2.0, 0.35, 0.34), (2.35, 1.1, 0.2)):
        steam(((x, -1.2, z, r),), "fffaf0")
    return dict(target=(0, 0, 2.55), lens=69)


def card_79():
    """Bronlapone del Solco Storto: tutti in fila! Be', quasi tutti."""
    orto("tramonto", 0.6, plants=False, seed=5)
    yield
    for x, y, a, m, o in ((-2.05, 1.0, -4, "muso", 0.4), (-0.95, 0.9, 3, "boh", 0.6), (2.0, 1.0, 5, "muso", 0.35)):
        with posed((x, y, 0), (0, a, 0), 0.72):
            veg("asparago", 2, m, None, None, feet=None, open_=o, look=(0.7 if x < 0.5 else -0.7, -1, 0), w=1.6, h=4.6)
    with posed((0.5, -0.9, 0), (0, 21, 0), 0.9):
        veg("asparago", "storti", "lingua", (1.5, -0.6, 3.2, "aperta", 0.4), (-1.5, -0.6, 2.2, "aperta", 0.4), feet=((0.5, -0.4, 0.17), (-1.0, -0.5, 0.85, 30)), open_=0.95, tilt=-10, iris="e2382e", color=("c88ad8", "6a3f90"), limb=("d8a0e0", "7a4f98"), look=(-0.2, -1, 0.2))
    return dict(target=(0.15, 0, 2.75), lens=60)


def card_80():
    """Brongamino del Solco Storto: una ruota sola, così sbaglia la metà."""
    orto("sole", 0.85, seed=6, skip=2.6)
    yield
    with posed((0.05, -0.5, 0), (0, 11, 0)):
        wheel((0, -0.1, 1.0), 0.92, (90, 0, 24), "e2382e", spokes=8)
        for s in (-1, 1):
            tube("forcella", [(s * 0.22, -0.1, 1.0, 0.06), (s * 0.18, 0, 2.15, 0.07)], flat("cfd6e6", coat=0.8), per=2)
            box("pedale", (0.4, 0.3, 0.1), flat("3a3448"), (s * 0.5, -0.35 - 0.1 * s, 1.0 + s * 0.4), bevel=0.02)
        ball("sellino", (0, 0, 2.25), (0.42, 0.55, 0.14), flat("3a3448", coat=0.5))
        with posed((0, -0.05, 2.25), (0, -4, 0), 0.74):
            veg("melanzana", 2, "urlo", (2.0, -0.6, 2.6, "aperta"), (-2.0, -0.6, 2.2, "aperta"), feet=((0.8, -0.6, -1.05, 10), (-0.8, -0.4, -2.05, -10)), lift=0, open_=0.98, pupil=0.27, tilt=-14, look=(0.2, -1, -0.6), iris="2fa86a", color=("e8e0f4", "8f78b0"))
    for i in range(3):
        tube("scia", [(-2.4, -0.6, 1.2 + i * 0.5, 0.04), (-1.7 - i * 0.1, -0.6, 1.25 + i * 0.5, 0.04)], flat("ffffff", glow=1), per=1, seg=6)
    return dict(target=(0.1, 0, 3.05), lens=65)


def card_81():
    """Froffo a Chilometro Zero: primo, dopo una gara di zero chilometri."""
    strada()
    for x, y in ((-2.3, 0.6), (2.45, 0.6)):
        for i in range(8):
            box("traguardo", (0.32, 0.2, 0.5), flat("fffaf0" if i % 2 else INK), (x, y, 0.25 + i * 0.5), bevel=0.02)
    for i in range(15):
        for j in range(2):
            box("striscione", (0.34, 0.1, 0.34), flat("fffaf0" if (i + j) % 2 else INK), (-2.3 + i * 0.34, 0.6, 4.35 + j * 0.34), bevel=0.01)
    yield
    with posed((0.05, -0.9, 0.35), (0, 9, 0), 1.02):
        veg("barbabietola", 2, "urlo", (1.75, -0.7, 3.9, "aperta", 0.5), (-1.75, -0.7, 3.7, "aperta", 0.5), feet=((1.0, -1.1, 0.7, 30), (-0.75, 0.4, 0.0, -30)), open_=0.8, iris="ffd23a", shoes="ffd23a", tilt=18)
    tube("nastro", [(-2.7, 0.0, 1.9, 0.09), (-1.6, -1.6, 1.5, 0.1), (0, -2.45, 1.45, 0.1), (1.6, -1.7, 1.55, 0.1), (2.7, -0.2, 2.1, 0.09)], flat("e2382e"), squash=0.3)
    rng = random.Random(7)
    for i in range(24):
        cutout([(-0.07, -0.05), (0.07, -0.05), (0.07, 0.05), (-0.07, 0.05)], rng.choice(("ffd23a", "e2382e", "4a90d9", "f26ab0")), (rng.uniform(-2.7, 2.7), -1.6, rng.uniform(4.6, 6.4)), (0, rng.uniform(0, 90), 0), 1.2, glow=1)
    return dict(target=(0.05, 0, 2.95), lens=66)


def card_82():
    """Sgralaffo Fuori Stagione: doppio axel, tripla caduta."""
    neve()
    puddle(0, -0.9, 3.6, 1.7, "bfe8fa")
    for i, (x, y) in enumerate(((-1.6, -1.8), (0.9, -2.0), (1.9, -0.9))):
        tube("solco", [(x - 0.5, y, 0.1, 0.02), (x, y - 0.12, 0.1, 0.025), (x + 0.5, y + 0.05, 0.1, 0.02)], flat("ffffff", glow=1), seg=6)
    yield
    with posed((-0.15, -0.6, 0.3), (0, 24, 0), 0.95):
        b, f = veg("melanzana", 2, "riso", (1.75, -0.6, 3.4, "aperta", 0.5), (-1.75, -0.6, 2.5, "aperta", 0.45), feet=((0.25, -0.35, 0.1), (-1.9, -0.2, 1.75, 0, -80)), open_="dorme", shoes="fffaf0", color=("9a4fd0", "3a1860"))
        steel = flat("cfd6e6", coat=0.9)
        box("lama", (0.08, 1.0, 0.16), steel, (0.25, -0.45, -0.22), (0, 0, 10), bevel=0.02)
        box("lama", (1.0, 0.08, 0.16), steel, (-2.05, -0.25, 1.4), (0, 0, 10), bevel=0.02)
        scarf(f, "e2382e", -1.0, 1.1, -1)
        lathe("tutu", [(1.15, 0.0), (1.95, -0.12), (1.95, -0.08), (1.1, 0.1)], flat("ffb8d8"), (0, 0, 1.35))
    return dict(target=(0.0, 0, 2.85), lens=65)


def card_83():
    """Ciclamino Senza Condimento: il burro in testa non l'ha chiesto."""
    tavola(("4a90d9", "fff6ea"), "f2b8a0")
    lathe("piatto", [(0, 0.02), (1.9, 0.02), (2.6, 0.25), (2.55, 0.32), (1.85, 0.1), (0, 0.1)], flat("fffaf0", coat=0.6), (0, -0.3, 0))
    yield
    with posed((-0.05, -0.3, 0.1), (0, 5, 0)):
        veg("mais", 2, "ringhio", (1.65, -0.9, 1.6, "presa"), (-1.65, -0.9, 1.6, "presa"), tilt=32, open_=0.5, look=(0, -1, 0.9), iris="e2382e", bare=False, h=3.7, w=2.4)
        butter = flat("fff09a", coat=0.8)
        box("burro", (1.35, 0.95, 0.5), butter, (0.05, -0.1, 4.95), (0, -10, 8), bevel=0.1)
        for x, z, l in ((-0.5, 4.75, 0.85), (-0.1, 4.7, 0.5), (0.35, 4.75, 1.05), (0.7, 4.8, 0.6)):
            y = -0.75 - 0.12 * l
            tube("colata", [(x, -0.4, z, 0.14), (x, y, z - l * 0.6, 0.13), (x, y - 0.12, z - l, 0.16)], butter)
    steam(((-1.75, -0.4, 4.4, 0.22), (1.85, -0.4, 4.5, 0.24)))
    return dict(target=(0, 0, 2.95), lens=67)


def card_84():
    """Sgrabiffo della Grandinata: quindici a zero per lui."""
    orto("temporale", seed=13)
    hail(16, 40)
    yield
    with posed((-0.45, -0.3, 0.45), (0, -15, 10), 0.95):
        veg("porro", 2, "urlo", (2.1, -0.8, 3.75, "presa", 0.42), (-1.6, -0.6, 1.4, "aperta", 0.4), w=2.1, feet=((0.7, -0.7, 0.3, 20), (-1.1, 0.0, 0.7, -35)), tilt=26, iris="e2762e", look=(0.6, -1, 0.5), shoes="fffaf0")
        lathe("fascia", [(0.98, 0), (1.04, 0.1), (1.04, 0.28), (0.98, 0.36)], flat("e2382e"), (0, 0, 3.85))
    t = empty((1.2, -1.3, 4.6), (0, 26, 0), 1.0)
    red = flat("4a90d9", coat=0.6)
    tube("telaio", [(0.62 * math.cos(a), 0, 0.8 + 0.78 * math.sin(a), 0.075) for a in (i * math.tau / 20 for i in range(21))], red, per=3).parent = t
    tube("manico", [(0, 0, 0.05, 0.08), (0, 0, -0.95, 0.1)], flat("8c4a2b"), per=2).parent = t
    for i in range(-3, 4):
        q = i * 0.16
        tube("corda", [(q, 0, 0.8 - 0.74 * math.sqrt(max(0, 1 - (q / 0.6) ** 2)), 0.014), (q, 0, 0.8 + 0.74 * math.sqrt(max(0, 1 - (q / 0.6) ** 2)), 0.014)], flat(PAPER), per=1, seg=5).parent = t
        z = i * 0.2
        w = 0.58 * math.sqrt(max(0, 1 - (z / 0.76) ** 2))
        tube("corda", [(-w, 0, 0.8 + z, 0.014), (w, 0, 0.8 + z, 0.014)], flat(PAPER), per=1, seg=5).parent = t
    burst((1.35, -1.15, 5.6), 0.42, "fff04a", 9)
    ball("grandine", (1.4, -1.55, 5.6), 0.25, flat("eaf8ff", coat=0.95))
    return dict(target=(0.15, 0, 3.15), lens=63)


def card_85():
    """Sgralapone il Piccante: accende lui, cuoce lui, mangia lui."""
    orto("notte", seed=5)
    for a in (-35, 5, 40):
        tube("ceppo", [(1.45 - math.cos(math.radians(a)) * 0.8, -1.3 + math.sin(math.radians(a)) * 0.5, 0.18, 0.17), (1.45 + math.cos(math.radians(a)) * 0.8, -1.3 - math.sin(math.radians(a)) * 0.5, 0.2, 0.16)], flat("7a4a2c"), per=2)
    flame((1.45, -1.35, 0.3), 1.0)
    yield
    tube("tronco", [(-2.3, 0.1, 0.45, 0.45), (0.4, 0.1, 0.45, 0.45)], flat("8a5a3a"), per=2)
    with posed((-0.85, -0.2, 0.75), (0, 4, 24), 0.88):
        veg("zenzero", 2, "ghigno", (1.6, -1.2, 1.7, "presa", 0.42), (-1.55, -0.9, 0.9, "presa"), feet=((0.8, -1.4, -0.65, 10), (-0.6, -1.4, -0.65, 10)), lift=0, open_=0.5, look=(0.7, -1, -0.1), iris="ffb52e", color=("f0b878", "a05a3a"))
    tube("stecco", [(0.55, -1.7, 2.2, 0.045), (1.75, -1.55, 2.85, 0.035)], flat("c98a4c"), per=2, seg=8)
    for x, z in ((1.55, 2.74), (1.92, 2.94)):
        ball("dolcetto", (x, -1.55, z), (0.24, 0.22, 0.2), flat("fff4ea", coat=0.2), (0, -28, 0))
    for x, z in ((1.1, 3.9), (1.9, 4.4), (1.5, 5.0), (2.2, 3.7)):
        ball("scintilla", (x, -1.0, z), 0.06, flat("ffb02e", glow=1))
    return dict(target=(0.05, 0, 2.6), lens=68)


def card_86():
    """Truzzidorso dell'Annaffiatoio: idromassaggio monoposto."""
    pozzo()
    yield
    with posed((-0.15, -0.3, 1.55), (0, -7, 0), 0.96):
        b, f = veg("aglio", 2, "riso", (1.75, -0.95, 1.15, "aperta", 0.3), (-1.75, -0.95, 1.1, "aperta", 0.3), feet=None, open_="dorme", face=(0.35, 0.92))
        p = f.world(0, 0.55, 0.1)
        lathe("asciugamano", [(0.62, 0), (0.75, 0.15), (0.66, 0.55), (0.3, 0.8), (0, 0.85)], flat("f26ab0"), (0.05, 0, 2.55))
        ball("nodo", (0.05, -0.6, 2.95), (0.25, 0.2, 0.2), flat("ff9ad0"))
    can((-0.15, -0.3, 0), (0, 0, 0), 1.55, "ffd23a")
    for x, y, z, r in ((-1.0, -1.35, 2.3, 0.28), (-0.5, -1.55, 2.25, 0.33), (0.1, -1.6, 2.3, 0.27), (0.65, -1.45, 2.25, 0.3), (1.1, -1.1, 2.3, 0.22), (-2.1, -0.8, 4.3, 0.2), (2.0, -0.6, 5.0, 0.16), (1.7, -0.8, 5.5, 0.1), (-1.6, -0.6, 5.2, 0.13)):
        ball("bolla", (x, y, z), r, flat("e8fbff", coat=0.95))
    return dict(target=(0.1, 0, 3.0), lens=66)


def card_87():
    """Morzzimino Mai Lessato: l'acqua bolle? E lui ci fa surf."""
    cucina(9, "f0f0e4", "6fb8d8")
    pot((0, 0.4, 0), 1.75, "e2483c", deep=1.0)
    yield
    wave = flat("6fc8ee", coat=0.6)
    tube("onda", [(-2.6, -0.5, 1.6, 0.5), (-1.2, -0.7, 1.7, 0.6), (0.4, -0.7, 2.1, 0.7), (1.7, -0.6, 3.1, 0.62), (2.1, -0.6, 4.4, 0.42), (1.5, -0.7, 5.1, 0.25), (0.95, -0.8, 4.85, 0.08)], wave, squash=0.8)
    for x, z, r in ((0.95, 4.75, 0.2), (1.25, 5.15, 0.24), (1.75, 5.2, 0.2), (0.75, 4.45, 0.13)):
        ball("schiuma", (x, -0.95, z), r, flat("ffffff"))
    t = empty((-0.35, -1.0, 2.25), (0, -17, 0))
    ball("mestolo", (0, 0, 0), (1.75, 0.5, 0.13), flat("d9a35c", coat=0.6)).parent = t
    tube("manico", [(-1.6, 0, 0, 0.11), (-2.4, 0, 0.15, 0.09)], flat("d9a35c", coat=0.6), per=2).parent = t
    with posed((-0.4, -1.0, 2.3), (0, -12, 16), 0.74):
        veg("finocchio", 2, "riso", (2.0, -0.6, 2.8, "aperta", 0.45), (-2.0, -0.6, 2.1, "aperta", 0.45), feet=((1.0, -0.2, 0.2, 0, 30), (-1.0, -0.2, 0.3, 0, 10)), open_=0.8, look=(0.3, -1, 0), iris="2f9f5a")
    steam(((-2.3, -0.2, 3.2, 0.3), (2.3, 0.2, 5.8, 0.3)))
    drops(((-1.9, -1.5, 2.5), (0.6, -1.7, 1.6), (1.6, -1.6, 2.2)), 0.14)
    return dict(target=(0, 0, 3.3), lens=62)


def card_88():
    """Cicbimino dello Spaventapasseri: bara lui o bara la cornacchia?"""
    campo("notte")
    yield
    box("cassa", (2.4, 1.3, 0.14), flat("d9a35c"), (0.1, -1.4, 1.35), bevel=0.03)
    box("cassa", (2.1, 1.1, 1.3), flat("b87a3f"), (0.1, -1.4, 0.65), bevel=0.03)
    for i in range(3):
        box("listello", (2.14, 1.14, 0.3), flat("d9a35c"), (0.1, -1.4, 0.25 + i * 0.42), bevel=0.02)
    with posed((-1.35, -0.3, 0.2), (0, -5, 30), 0.85):
        veg("sedano", 2, "ghigno", (1.35, -1.5, 2.2, "presa", 0.36), (-1.5, -0.6, 1.3, "presa"), feet=None, open_=0.42, look=(0.9, -1, -0.1), iris="2f9f5a", lift=0.5)
    with posed((1.7, -0.45, 1.2), (0, 0, -42), 1.35):
        crow((0, 0, 0), look=(-0.6, -1, -0.2), open_=0.45)
    colors = ("e2483c", "4a90d9", "ffd23a", "4fae5c")
    for i in range(4):
        cutout([(-0.24, 0), (0.24, 0), (0.24, 0.72), (-0.24, 0.72)], colors[i], (-0.35 + i * 0.12, -1.95 - i * 0.02, 2.05), (0, -28 + i * 20, 0), 1.0, 0.03)
        cutout([(-0.16, 0.1), (0.16, 0.1), (0.16, 0.6), (-0.16, 0.6)], PAPER, (-0.35 + i * 0.12, -1.97 - i * 0.02, 2.05), (0, -28 + i * 20, 0), 1.0, 0.03)
    for i, x in enumerate((0.55, 0.95)):
        box("carta", (0.42, 0.62, 0.03), flat(colors[i]), (x, -1.6, 1.45 + i * 0.01), (0, 0, 12 - i * 30), bevel=0.01)
        box("carta", (0.3, 0.46, 0.03), flat(PAPER), (x, -1.6, 1.46 + i * 0.01), (0, 0, 12 - i * 30), bevel=0.01)
    return dict(target=(0.05, 0, 2.75), lens=66)


def card_89():
    """Gnorello Senza Condimento: servito freddo, come la vendetta."""
    tavola(("3a3468", "8f63ea"), "e2a03a")
    yield
    lathe("vassoio", [(0, 0.05), (2.1, 0.05), (2.5, 0.22), (2.45, 0.3), (2.0, 0.14), (0, 0.14)], flat("cfd6e6", coat=0.9), (0, -0.4, 0))
    with posed((-0.05, -0.4, 0.15), size=0.92):
        veg("broccolo", 2, "riso", (1.3, -0.8, 4.95, "presa", 0.33), (-1.6, -1.1, 1.6, "aperta", 0.32), tilt=26, open_=0.55, iris="e2382e", color=("c8d8f0", "6f7fb0"), limb=("b0c4ec", "5a6aa0"), head=("5a7ad0", "24306a"))
    cloche((0.75, -0.4, 5.05), 0.92, (0, 24, 0))
    burst((0, 1.6, 2.9), 3.1, "ffe88a", 16, 5, 0.72)
    return dict(target=(0.05, 0, 3.2), lens=64)


def card_90():
    """Frombabrax del Solco Storto: il bue era in ferie."""
    orto("tramonto", 0.7, seed=8, skip=2.6)
    yield
    with posed((0.5, -0.8, 0), (0, 17, 14), 0.95):
        veg("cipolla", 2, "ringhio", (1.5, -1.2, 1.2, "presa"), (0.1, -1.75, 1.0, "presa"), feet=((1.05, -0.9, 0.17), (-1.0, 0.4, 0.3, -30)), tilt=30, open_=0.6, iris="4a90d9", color=("f2c83a", "a8661e"))
        tube("giogo", [(-1.4, -0.5, 2.1, 0.12), (-0.8, -1.3, 1.45, 0.12), (0.6, -1.55, 1.35, 0.12), (1.35, -0.9, 1.5, 0.12)], flat("8c4a2b"))
    for y in (-0.5, 0.2):
        tube("corda", [(-0.7, y - 0.6, 1.6, 0.05), (-1.7, y * 0.5 + 0.4, 1.1, 0.05), (-2.2, 0.4, 0.8, 0.05)], flat("e8c890"), seg=8)
    cutout([(-0.5, 0.5), (0.35, 0.6), (0.6, 0.0), (0.2, -0.5), (-0.4, -0.35)], "b8c0d0", (-2.2, 0.3, 0.5), (0, 0, 0), 1.0, 0.2)
    tube("stegola", [(-2.1, 0.4, 0.7, 0.09), (-2.5, 0.5, 1.5, 0.08), (-2.9, 0.5, 2.1, 0.08)], flat("8c4a2b"))
    drops(((1.9, -1.5, 3.4), (-0.4, -1.5, 3.9), (1.6, -1.5, 4.0)), 0.13)
    return dict(target=(0.05, 0, 2.55), lens=67)


def card_91():
    """Sgraccobrax della Grandinata: pista di ghiaccio non prevista."""
    orto("temporale", seed=15)
    hail(22, 44, 6)
    yield
    with posed((0.35, -0.6, 1.9), (0, -62, 8), 0.95):
        veg("peperone", 2, "urlo", (1.8, -0.7, 3.6, "aperta"), (-1.8, -0.7, 2.9, "aperta"), feet=((1.1, -0.8, -0.1, 30), (-0.9, -0.8, -0.35, 30)), lift=0.2, open_=1.0, pupil=0.24, tilt=-16, color=("f27a1e", "a8381a"), iris="2f9f5a", look=(0.2, -1, 0.3))
    rng = random.Random(3)
    for i in range(16):
        ball("grandine", (0.2 + rng.uniform(-1.6, 2.2), -1.5 + rng.uniform(-0.5, 0.6), 0.18 + rng.uniform(0, 0.25)), rng.uniform(0.16, 0.26), flat("eaf8ff", coat=0.95))
    strokes((1.7, -1.4, 1.0), (-20, 10, 40), 0.9, 1.3)
    return dict(target=(-0.2, 0, 2.7), lens=60)


def card_92():
    """Morgaldo del Solco Storto: l'hanno piantato, sì, ma al contrario."""
    orto("sole", 0.7, seed=12, skip=2.6)
    yield
    with posed((0, -0.5, 4.75), (0, 176, 0), 0.98):
        veg("zucchina", 2, "ringhio", (1.65, -0.8, 3.4, "aperta", 0.5), (-1.65, -0.8, 3.6, "aperta", 0.5), feet=((0.9, -0.5, -0.8, 30), (-0.5, -0.7, -1.0, -20)), lift=0.0, tilt=24, iris="e2762e", look=(0.1, -1, 0.3), bare=True, w=2.1, h=4.7)
    rng = random.Random(5)
    for i in range(16):
        a = i * math.tau / 16
        ball("zolla", (math.cos(a) * 1.3, -0.5 + math.sin(a) * 0.9, 0.1), (rng.uniform(0.25, 0.42), 0.3, rng.uniform(0.2, 0.36)), flat("a8663f"))
    crow((-1.0, -0.6, 5.75), (0, 0, 20), 0.75, look=(0.4, -1, -0.7))
    return dict(target=(0, 0, 3.2), lens=62)


def card_93():
    """Cicfopone Mai Lessato: calcio d'angolo."""
    cucina(10, "fff0d8", "9fcf7a")
    with posed((1.55, -0.6, 1.0), (0, 40, 0), 0.85):
        pot((0, 0, 0), 1.0, "f2a03a", water=None)
    lid((2.0, -0.4, 5.0), 0.72, (0, 48, 0), "f2a03a")
    yield
    with posed((-0.95, -0.6, 0), (0, -19, 10), 0.95):
        veg("barbabietola", 2, "urlo", (1.5, -0.6, 3.6, "aperta"), (-1.75, -0.6, 2.7, "presa"), feet=((1.9, -1.0, 1.0, 10, 55), (-0.45, -0.3, 0.17)), tilt=28, iris="ffd23a", shoes="4a90d9")
    burst((0.95, -1.0, 1.25), 0.55, "fff04a", 10)
    for x, z, a in ((2.0, 2.9, 40), (2.55, 3.3, 20), (1.5, 3.4, 70), (2.5, 2.3, 0)):
        d = V((math.cos(math.radians(a)), 0, math.sin(math.radians(a))))
        tube("schizzo", [(*(V((x, -1.0, z)) - d * 0.3), 0.06), (*V((x, -1.0, z)), 0.15), (*(V((x, -1.0, z)) + d * 0.35), 0.02)], flat("8fdcf8", glow=1))
    drops(((1.4, -1.2, 4.1), (2.3, -1.2, 4.0)), 0.12)
    return dict(target=(-0.35, 0, 3.0), lens=58)


def card_94():
    """Cicccozilla del Solco Storto: sradicarsi da soli, istruzioni."""
    orto("notte", 0.5, seed=14, skip=2.2)
    yield
    with posed((0, -0.5, -0.15), (0, 10, 0), 1.1):
        veg("ravanello", 2, "ringhio", (1.75, -1.0, 0.55, "aperta", 0.55), (-1.75, -1.0, 0.8, "aperta", 0.55), feet=None, tilt=30, open_=0.7, look=(0.1, -1, 0.6), iris="4a90d9", h=3.2, w=2.7)
    rng = random.Random(9)
    for i in range(18):
        a = i * math.tau / 18
        ball("zolla", (math.cos(a) * 1.5, -0.5 + math.sin(a) * 1.05, 0.05), (rng.uniform(0.3, 0.5), 0.36, rng.uniform(0.25, 0.42)), flat(rng.choice(("8a5640", "7a4a38"))))
    for x, z, r in ((-2.0, 1.7, 0.16), (2.1, 1.5, 0.18), (-1.6, 2.6, 0.12), (1.8, 2.8, 0.13), (2.45, 2.3, 0.1)):
        ball("zolla", (x, -1.1, z), r, flat("8a5640"))
    strokes((0, -0.8, 1.6), (25, 45, 135, 155), 2.0, 2.45, "fff0a8")
    return dict(target=(0, 0, 2.55), lens=68)


def card_95():
    """Morlaffo il Piccante: decollo riuscito. L'atterraggio si vedrà."""
    orto("sole", seed=16)
    yield
    with posed((0.35, -0.6, 2.5), (0, 24, 0), 0.8):
        veg("peperoncino", 2, "riso", (1.4, -0.7, 4.2, "presa", 0.6), (-1.55, -0.7, 1.6, "aperta", 0.45), feet=((0.75, -0.5, -0.3, -30), (-0.5, -0.5, -0.5, -30)), lift=0, open_=0.7, look=(0.4, -1, 0.7), iris="2f9f5a", tilt=24)
    flame((1.25, -0.35, 2.5), 1.35, 186)
    steam(((0.6, -0.5, 0.7, 0.42), (1.4, -0.9, 0.4, 0.42), (-0.2, -0.7, 0.35, 0.36), (2.1, -0.7, 0.45, 0.32)), "f4e8dc")
    return dict(target=(0.1, 0, 3.4), lens=61)


def card_96():
    """Taccodorso dell'Annaffiatoio: due litri per bicipite."""
    pozzo()
    yield
    with posed((0, -0.4, 0), (0, 0, 0), 0.92):
        veg("cavolo", 2, "ringhio", (1.15, -0.8, 4.4, "presa", 0.5), (-1.25, -0.8, 4.4, "presa", 0.5), arms=1.15, tilt=32, iris="e2382e", feet=((1.0, -0.4, 0.17, 0, 22), (-1.0, -0.4, 0.17, 0, -22)), limb=("a8dc5a", "4a7a30"), open_=0.6)
    can((-0.1, -0.7, 4.22), (0, 5, 0), 1.15, "e2483c")
    drops(((-1.3, -1.5, 3.5), (1.35, -1.5, 3.6), (2.4, -0.9, 5.2), (2.55, -0.9, 4.6)), 0.12)
    strokes((0, -0.8, 5.0), (165, 180, 195), 2.0, 2.35)
    return dict(target=(0.1, 0, 3.3), lens=62)


def card_97():
    """Cicrudorso il Piccante: la griglia? Tiepida."""
    fiera(("e2382e", "4fae5c"))
    yield
    iron = flat("4a4460", coat=0.5)
    lathe("braciere", [(0, 0.9), (1.2, 1.0), (1.75, 1.35), (1.9, 1.75), (1.75, 1.75), (0, 1.5)], iron, (0, -0.4, 0)).scale = (1.25, 0.8, 1)
    for s in (-1, 1):
        tube("gamba", [(s * 1.2, -0.4, 1.1, 0.09), (s * 1.75, -0.8, 0, 0.08)], iron, per=2)
    for i in range(-5, 6):
        ball("brace", (i * 0.36, -1.35 + 0.05 * abs(i), 1.72), (0.22, 0.2, 0.15), flat("ff7a2e" if i % 2 else "e2382e", glow=1))
    for x in (-1.7, -0.95, 0.95, 1.7):
        flame((x, -1.5, 1.6), 0.5)
    for i in range(-6, 7):
        tube("grata", [(i * 0.36, -1.5, 2.0, 0.045), (i * 0.36, 0.7, 2.0, 0.045)], flat("cfd6e6", coat=0.8), per=1, seg=8)
    with posed((1.4, -0.45, 2.78), (0, -84, 0), 0.92):
        b, f = veg("peperone", 2, "ghigno", (1.35, -0.8, 3.9, "presa", 0.65), (-1.0, -1.2, 1.0, "aperta", 0.5), feet=((0.75, -0.8, -0.65, 20), (-0.1, -0.9, -0.55, 20)), lift=0, open_=0.35, tilt=6, iris="2f9f5a", look=(-0.7, -1, 0))
    for x in (-0.5, 0.35, 1.2):
        steam(((x - 0.3, 0.3, 4.9 + 0.3 * math.sin(x * 3), 0.2),))
    return dict(target=(0, 0, 2.95), lens=66)


def card_98():
    """Ciclalauro Fuori Stagione: è maturo ad aprile. Siamo a novembre."""
    autunno()
    yield
    with posed((-0.25, -0.3, 0), (0, 12, -6)):
        b, f = veg("asparago", 2, "muso", (1.35, -1.0, 3.5, "presa", 0.42), (-1.45, -0.9, 1.6, "aperta"), w=1.85, tilt=26, open_=0.45, look=(0.4, -1, 0.3), iris="e2762e", feet=((0.8, -0.8, 0.17), (-0.6, 0.0, 0.3, -25)))
        scarf(f, "8f63ea", -1.35, 1.0, -1)
    # l'ombrello rovesciato dal vento
    t = empty((1.55, -1.2, 4.0), (0, 20, 0), 1.0)
    tube("asta", [(0, 0, -0.9, 0.05), (0, 0, 1.6, 0.05)], flat("8c4a2b"), per=2).parent = t
    tube("manico", [(0, 0, -0.9, 0.06), (0.05, 0, -1.15, 0.06), (0.25, 0, -1.15, 0.06), (0.28, 0, -0.95, 0.05)], flat("8c4a2b")).parent = t
    umbrella((1.95, -1.2, 5.0), (0, 20, 0), "4a90d9", 1.2)
    for i, (x, z) in enumerate(((-1.9, 4.6), (-2.3, 3.4), (-1.7, 2.6))):
        tube("vento", [(x - 0.4, -0.5, z, 0.03), (x + 0.2, -0.5, z + 0.12, 0.04), (x + 0.75, -0.5, z, 0.04), (x + 0.75, -0.5, z + 0.25, 0.035), (x + 0.55, -0.5, z + 0.2, 0.02)], flat("ffffff", glow=1), seg=6)
    return dict(target=(0.1, 0, 3.2), lens=62)


def card_99():
    """Patneffo Fuori Stagione: costume, ciambella e zero crema solare."""
    spiaggia()
    yield
    with posed((0, -0.4, 0), (0, -6, 0), 0.97):
        veg("lattuga", 2, "urlo", (1.75, -0.7, 3.9, "aperta", 0.42), (-1.8, -0.7, 3.4, "aperta", 0.42), feet=((1.15, -0.7, 0.75, 30), (-0.5, -0.4, 0.17)), open_=0.8, tilt=16, iris="e2762e", h=3.2)
        n = 24
        for i in range(n):
            a = i * math.tau / n
            b_ = (i + 1) * math.tau / n
            tube("ciambella", [(math.cos(q) * 1.45, math.sin(q) * 1.4, 1.25, 0.36) for q in (a, (a + b_) / 2, b_)], flat("ff5a8a" if (i // 3) % 2 else "fffaf0", coat=0.7), per=2)
        with posed((1.35, -1.25, 1.5), (0, 0, 40), 0.8):
            tube("collo", [(0, 0, 0, 0.3), (0.05, -0.1, 0.55, 0.22), (0.0, -0.25, 0.95, 0.24)], flat("ffd23a", coat=0.7))
            ball("testa", (0, -0.3, 1.1), (0.34, 0.36, 0.32), flat("ffd23a", coat=0.7))
            tube("becco", [(0, -0.6, 1.05, 0.14), (0, -0.9, 1.0, 0.1)], flat("ff7a1e", coat=0.6), per=2, squash=0.5)
            for s in (-1, 1):
                ball("occhio", (s * 0.15, -0.58, 1.22), 0.06, flat(INK, coat=0.9))
    return dict(target=(0, 0, 2.95), lens=65)


def card_100():
    """Grufomino Mai Lessato: ha chiesto acqua fredda e ghiaccio. Gliel'hanno data."""
    cucina(11, "e8f0f8", "8f9fe0")
    fornello(lit=False)
    yield
    with posed((0, -0.3, 1.35), (0, 5, 0), 0.95):
        b, f = veg("carciofo", 2, "riso", (1.75, -1.0, 1.0, "aperta", 0.32), (-1.45, -0.9, 3.6, "presa", 0.36), feet=None, brows=False, open_=0.55, tilt=8, face=(0.45, 0.95), iris="2f9f5a", tips=("6a5ab0", "c0b0f0"), color=("c8b8f0", "6a5a9f"), limb=("b0a0e0", "5a4a90"), w=2.6)
        p = f.world(0, 0.27, 0.42)
        for s in (-1, 1):
            lathe("maschera", [(0.36, 0), (0.46, 0), (0.46, 0.14), (0.36, 0.14), (0.36, 0)], flat("e2382e", coat=0.6), p + V((s * 0.4, 0.15, 0)), (90, 0, 0))
        tube("boccaglio", [(-1.45, -1.05, 1.9, 0.09), (-1.5, -1.05, 3.3, 0.09), (-1.35, -1.05, 4.6, 0.09)], flat("ffd23a", coat=0.6), per=4)
        lathe("anello", [(0.13, 0), (0.16, 0.25), (0.13, 0.5)], flat("e2382e"), (-1.38, -1.05, 4.3))
    pot((0, -0.3, 0.45), 1.3, "46b8a4", deep=1.25)
    for x, y, a in ((-0.95, -1.75, 20), (-0.2, -1.9, -14), (0.6, -1.85, 34), (1.2, -1.5, 5)):
        box("cubetto", (0.46, 0.42, 0.42), flat("d8f4ff", coat=0.95), (x, y, 2.2), (a, a, a * 2), bevel=0.06)
    return dict(target=(0, 0, 3.15), lens=65)


def card_101():
    """Gnototto Fuori Stagione: la slitta è di là. Lui è di qua."""
    neve()
    with posed((1.95, 0.4, 0.9), (0, -52, 20), 0.9):
        for y in (-0.4, 0.4):
            tube("pattino", [(-1.3, y, 0, 0.06), (0.9, y, 0, 0.06), (1.35, y, 0.3, 0.06), (1.2, y, 0.65, 0.05)], flat("e2382e", coat=0.6))
        for i in range(4):
            box("asse", (0.42, 1.1, 0.09), flat("d9a35c"), (-1.0 + i * 0.5, 0, 0.4), bevel=0.02)
    yield
    ball("cumulo", (-0.35, -0.2, -0.1), (2.2, 1.3, 1.2), flat("ffffff"))
    with posed((-0.4, -1.0, 4.3), (0, 190, 0), 0.95):
        b, f = veg("peperone", 2, "boh", (1.7, -0.7, 2.8, "aperta", 0.45), (-1.7, -0.7, 2.6, "aperta", 0.45), feet=((1.0, -0.5, -0.7, 20), (-0.7, -0.5, -1.0, 0)), lift=0, color=("5fb84a", "1f6a3f"), limb=("f2c41e", "b0721a"), open_=0.5, tilt=20, iris="ffb52e", look=(0.2, -1, 0.3), bare=True, h=3.4, shoes="8f63ea")
    for x, y, r in ((-1.3, -1.6, 0.6), (-0.5, -1.9, 0.62), (0.35, -1.8, 0.58), (0.95, -1.4, 0.5)):
        ball("neve", (x, y, 0.15), (r, r * 0.7, r * 0.85), flat("ffffff"))
    for x, z in ((-2.0, 1.6), (1.2, 1.7), (-1.7, 2.3), (1.5, 2.6)):
        ball("schizzo", (x, -1.2, z), 0.13, flat("ffffff"))
    return dict(target=(0.1, 0, 2.95), lens=66)


def card_102():
    """Spemino il Piccante: auguri! Ora arretrate tutti di due metri."""
    tavola(("f26ab0", "fff6ea"), "8f9fe0")
    balloons((2.2, 1.2, 5.4), (2.1, 1.2, 2.0))
    yield
    with posed((-1.0, -0.2, 0), (0, 6, 34), 0.88):
        veg("peperoncino", 2, "oh", (1.45, -0.9, 1.5, "aperta"), (-1.5, -0.6, 3.7, "aperta", 0.5), color=("a04ad8", "46186f"), limb=("f2a03a", "a8501e"), open_=0.6, look=(0.5, -1, -0.3), iris="ffd23a", mouth_h=0.3)
        lathe("cappellino", [(0.5, 0), (0, 1.15)], flat("ffd23a", coat=0.4), (0, -0.05, 4.95))
        ball("pompon", (0, -0.05, 6.1), 0.17, flat("e2382e"))
    for z, r, c in ((0, 1.15, "fff0d0"), (0.75, 0.8, "ffb0cc")):
        lathe("torta", [(0, 0), (r, 0), (r, 0.7), (0, 0.72)], flat(c, coat=0.3), (1.5, -1.0, z + 0.05))
        for i in range(12):
            a = i * math.tau / 12
            ball("panna", (1.5 + math.cos(a) * r * 0.95, -1.0 + math.sin(a) * r * 0.95, z + 0.75), 0.17, flat("ffffff"))
    for x, y in ((1.05, -1.1), (1.5, -1.3), (1.95, -1.1)):
        tube("candela", [(x, y, 1.5, 0.07), (x, y, 2.1, 0.07)], flat("4a90d9"), per=2)
    fire_breath((-0.3, -1.6, 2.28), (2.6, -1.75, 2.62), 0.6)
    return dict(target=(0.1, 0, 2.95), lens=65)


def card_103():
    """Morlapone Fuori Stagione: bob a quattro. Il quinto è rimasto in dispensa."""
    neve()
    yield
    ball("pista", (0.3, 0.4, -2.9), (6.5, 2.4, 3.3), flat("ffffff"), (0, 16, 0))
    with posed((0, -1.0, 1.9), (0, 22, 0), 1.02):
        with posed((0, 0, -0.25), (-12, 90, 0)):
            pod(4, 5.6, 0.82, peas=False, color=("e2483c", "8a1f30"))
        for i, (e, m, o, l, c, q) in enumerate(((2, "ringhio", 0.6, (0.4, -1, 0), "2f8fd0", "4a90d9"), (2, "urlo", 1.0, (0.4, -1, 0.1), "8a3fd0", "ffd23a"), (1, "oh", 1.0, (0.3, -1, 0.3), "e2762e", "f26ab0"), (2, "lingua", 0.9, (-0.4, -1, 0), "2f9f5a", "8f63ea"))):
            x, z = 1.75 - i * 1.18, 0.42 + 0.08 * (i % 2)
            head((x, -0.45, z), 0.62, PEA, e, m, open_=o, look=l, iris=c, tilt=-12 if o == 1.0 else 24)
            lathe("casco", [(0.64, -0.05), (0.62, 0.15), (0.4, 0.45), (0, 0.56)], flat(q, coat=0.8), (x, -0.4, z + 0.28), (14, 0, 0))
        for y in (-0.7, 0.4):
            tube("lama", [(-1.9, y, -1.2, 0.05), (1.7, y, -1.2, 0.05), (2.3, y, -0.95, 0.05), (2.4, y, -0.7, 0.04)], flat("cfd6e6", coat=0.9))
            for x in (-1.2, 1.2):
                tube("attacco", [(x, y * 0.6, -0.7, 0.06), (x, y, -1.2, 0.05)], flat("5a5468"), per=1, seg=8)
    for x, z, r in ((-2.4, 2.5, 0.3), (-2.0, 1.9, 0.24), (2.3, 0.3, 0.28), (1.7, 0.2, 0.22), (-2.6, 3.3, 0.18)):
        steam(((x, -1.3, z, r),))
    return dict(target=(0.1, 0, 2.6), lens=58)


def card_104():
    """Patmbaffo della Grandinata: cavaliere, scudo e coperchio."""
    orto("temporale", seed=17)
    hail(20, 51)
    bolt(1.75, 6.9, 1.0, y=0.2, rot=6)
    yield
    with posed((-0.1, -0.4, 0), (0, -5, 0)):
        steel = ("a8b4cc", "e8eefa")
        b, f = veg("carciofo", 2, "ringhio", (1.65, -0.8, 4.1, "presa", 0.48), (-1.6, -1.3, 1.75, "presa", 0.36), tips=("6a7a98", "dfe8f8"), color=("b8c8a0", "5a6a68"), limb=("a8b8d8", "4a5478"), shoes="8a94b0", tilt=30, iris="e2382e", h=3.5)
        lid((-1.55, -1.6, 1.8), 0.68, (84, 0, 0), "4a90d9")
        ladle((1.72, -1.05, 4.6), (0, 180, 0), 1.0, "coltello")
        t = f.world(0, 0, 0)
        leaves([((0, 0.05, 4.45), (-0.9 + i * 0.12, 0.1, 1.0 - i * 0.06), (0, -1, 0.1), 1.3 - i * 0.08, 0.11) for i in range(5)], "a01e2e", "ff6a5a")
    for a in (-60, -20, 20):
        d = V((math.sin(math.radians(a + 20)), 0, math.cos(math.radians(a + 20))))
    strokes((1.7, -1.0, 5.9), (20, 60, 120, 160), 0.35, 0.65, "fff04a")
    return dict(target=(-0.15, 0, 3.15), lens=58)


def card_105():
    """Tanezilla Mai Lessato: oggi cucina lui. Menù: uno stivale."""
    cucina(12, "fff4dc", "d87a6a")
    yield
    with posed((-0.85, 0.1, 0), (0, -4, 14), 0.98):
        b, f = veg("cipolla", 2, "ghigno", (1.65, -1.2, 3.1, "presa", 0.5), (-1.5, -1.1, 1.3, "presa"), open_=0.5, tilt=26, look=(0.7, -1, -0.2), iris="2f9f5a", sprout=False)
        white = flat("ffffff", coat=0.2)
        lathe("fascia", [(0.62, 0), (0.66, 0.65), (0, 0.65)], white, (0, 0, 3.4))
        for x, y, z, r in ((0, 0, 4.4, 0.6), (-0.55, 0, 4.25, 0.45), (0.55, 0, 4.25, 0.45), (-0.25, -0.35, 4.3, 0.42), (0.3, -0.35, 4.3, 0.42)):
            ball("cuffia", (x, y, z), r, white)
    fornello(1.6, -0.9)
    pot((1.6, -0.9, 0.45), 0.85, "4a90d9", water="b07a3a", deep=1.2)
    # lo stivale di gomma, a testa in su: gambale fuori dall'acqua, punta verso di noi
    boot = flat("ffd23a", coat=0.8)
    with posed((1.55, -1.0, 1.75), (24, 10, 0), 0.95):
        lathe("gambale", [(0.4, 0.2), (0.38, 0.6), (0.46, 1.1), (0.56, 1.45), (0.46, 1.45), (0.36, 1.1), (0, 1.0)], boot, (-0.35, 0, 0))
        lathe("fodera", [(0, 1.3), (0.47, 1.3), (0.47, 1.34), (0, 1.34)], flat(INK), (-0.35, 0, 0))
        lathe("bordo", [(0.46, 1.4), (0.6, 1.36), (0.62, 1.48), (0.58, 1.56), (0.46, 1.56), (0.46, 1.4)], flat("e2382e", coat=0.6), (-0.35, 0, 0))
        ball("stella", (-0.35, -0.42, 0.85), (0.16, 0.06, 0.16), flat("e2382e"))
        ball("tallone", (-0.35, 0, 0.3), (0.42, 0.36, 0.36), boot)
        ball("punta", (0.45, -0.02, 0.26), (0.75, 0.42, 0.32), boot)
        box("suola", (1.85, 0.72, 0.16), flat("e2382e"), (0.25, 0, -0.02), bevel=0.06)
        box("tacco", (0.45, 0.62, 0.2), flat("e2382e"), (-0.4, 0, -0.16), bevel=0.05)
    ladle((0.55, -1.35, 2.35), (0, 14, 0), 0.8, "mestolo", "b4bccf")
    steam(((2.55, -0.9, 3.5, 0.26), (2.3, -0.8, 4.4, 0.3)))
    return dict(target=(0.2, 0, 2.95), lens=62)


def card_106():
    """Plobilauro il Piccante: ha vinto la gara di peperoncini. Il premio è un estintore."""
    fiera(("f2a03a", "e2382e"))
    yield
    with posed((-0.55, -0.3, 0), (0, -8, 12), 0.98):
        b, f = veg("rapa", 2, "urlo", (1.55, -1.5, 1.15, "presa", 0.42), (-1.7, -0.8, 2.6, "aperta"), color=("f24a3a", "9c1a34"), open_=1.0, pupil=0.22, tilt=-16, iris="4a90d9", h=3.1)
        m = f.world(0, -0.35, 0.2)
    flame((-0.62, -2.0, 1.72), 0.4, 8)
    steam(((-2.1, -0.4, 4.2, 0.3), (0.95, -0.4, 4.35, 0.32)))
    red = flat("e2382e", coat=0.8)
    lathe("estintore", [(0, 0), (0.5, 0), (0.52, 0.1), (0.52, 1.5), (0.3, 1.85), (0.14, 1.95), (0.14, 2.15), (0, 2.15)], red, (1.75, -1.2, 0))
    box("etichetta", (0.55, 0.06, 0.6), flat(PAPER), (1.72, -1.7, 0.85), (0, 0, 4), bevel=0.02)
    drops(((1.72, -1.78, 0.75),), 0.12)
    box("leva", (0.6, 0.16, 0.12), flat(INK), (1.65, -1.2, 2.25), (0, -14, 0), bevel=0.03)
    tube("tubo", [(1.9, -1.2, 2.1, 0.08), (2.5, -1.3, 2.4, 0.08), (2.3, -1.6, 3.2, 0.08), (1.55, -1.75, 3.15, 0.08)], flat(INK), seg=10)
    lathe("cono", [(0.08, 0), (0.24, 0.5), (0.2, 0.5)], flat(INK), (1.6, -1.75, 3.15), (0, -100, 0))
    for x, z, r in ((0.75, 3.0, 0.24), (0.3, 2.8, 0.32), (0.95, 2.65, 0.16)):
        steam(((x, -1.95, z, r),), "e8f4ff")
    for i, (x, y) in enumerate(((-1.9, -1.7), (-1.4, -2.0), (-2.3, -1.3), (0.6, -2.1))):
        tube("avanzo", [(x, y, 0.1, 0.1), (x + 0.25, y, 0.12, 0.07), (x + 0.45, y + 0.1, 0.14, 0.02)], flat("e2382e", coat=0.7))
        ball("picciolo", (x - 0.12, y, 0.12), 0.1, flat("3f8a34"))
    return dict(target=(0.15, 0, 2.7), lens=66)


def card_107():
    """Rignac dello Spaventapasseri: le cornacchie adesso sono la sua flotta."""
    sky("8fdcf4")
    for x, z, s in ((-2.6, 8.6, 1.1), (3.0, 7.0, 0.9), (-3.4, 4.4, 0.8), (2.6, 2.6, 1.0)):
        cloud(x, z, s)
    for x, y, r, h, c in ((-5, 8.4, 6, 0.9, "d8a03a"), (4, 8.4, 7, 1.3, "e8b84a"), (0, 8.1, 9, 0.2, "c08a34")):
        ball("campi", (x, y, -0.4), (r, 0.3, h), flat(c))
    box("campo", (30, 26, 0.3), flat("e8b84a"), (0, 4, -0.17), bevel=0.01)
    with posed((-3.2, 7.4, 0.1), size=0.45):
        scarecrow()
    yield
    with posed((0.1, -0.4, 1.3), (-8, 14, 26), 2.0):
        crow((0, 0, 0), wings="aperte", look=(0.3, -1, 0), open_=0.55, legs=False)
    with posed((-0.05, 0.1, 3.6), (0, 10, 8), 0.7):
        veg("finocchio", 2, "urlo", (1.75, -0.6, 3.1, "presa", 0.4), (-1.5, -1.0, 0.9, "presa"), feet=((1.0, -0.9, -0.3, 0, 30), (-1.0, -0.9, -0.3, 0, -30)), lift=0, iris="e2382e", tilt=24, look=(0.3, -1, 0.1))
        tube("asta", [(1.75, -0.85, 2.0, 0.06), (1.75, -0.85, 5.0, 0.06)], flat("8a5a3a"), per=2)
        cutout([(0, 0), (-1.3, 0.15), (-1.05, 0.5), (-1.3, 0.9), (0, 0.8)], "e2382e", (1.75, -0.85, 4.05), thick=0.05)
    with posed((-2.0, 1.4, 5.5), (0, 0, 30), 0.65):
        crow((0, 0, 0), wings="aperte", legs=False)
    with posed((2.35, 1.4, 5.9), (0, 0, 20), 0.55):
        crow((0, 0, 0), wings="aperte", legs=False)
    return dict(target=(0, 0, 3.2), lens=60)


def card_108():
    """Gnolarello dell'Annaffiatoio: piove solo su di lui. È personale."""
    pozzo()
    can((-0.7, 0.2, 6.0), (0, 30, 0), 1.0, "8f63ea")
    yield
    with posed((0.15, -0.4, 0), (0, 0, -4), 0.98):
        b, f = veg("cavolfiore", 2, "muso", (1.55, -1.25, 1.7, "presa", 0.4), (-1.55, -1.25, 1.7, "presa", 0.4), open_=0.32, tilt=30, look=(-0.2, -1, 0.3), iris="4a90d9", color=("e8ecff", "8a90c8"), shoes="ffd23a")
        p = f.world(0, 1.0, 0)
        lathe("cuffia", [(1.28, -0.25), (1.35, -0.15), (1.15, 0.35), (0.7, 0.68), (0, 0.8)], flat("ffb0d0", coat=0.6), (0, 0, 3.35))
        for i in range(12):
            a = math.pi * (1 + i / 11)
            ball("balza", (math.cos(a) * 1.32, math.sin(a) * 1.3, 3.17), 0.17, flat("ff8ab8", coat=0.6))
        for x, z, c in ((-0.6, 3.75, "ffffff"), (0.1, 3.9, "ffffff"), (0.7, 3.7, "ffffff")):
            ball("pois", (x, -0.95 if abs(x) > 0.3 else -0.85, z), 0.12, flat(c))
    for i in range(14):
        x, z = 0.15 + (i % 5 - 2) * 0.35, 5.5 - (i // 5) * 0.4
        drops(((x + 0.7, -0.6, z),), 0.08, "5ab8f0")
    drops(((-1.45, -1.3, 2.9), (1.8, -1.3, 2.7), (-1.6, -1.2, 1.0)), 0.13)
    puddle(0.1, -1.2, 1.7, 0.7)
    return dict(target=(-0.05, 0, 3.2), lens=60)


def card_109():
    """Grugagnac Mai Lessato: salto in alto, nuovo record della cucina."""
    cucina(13, "f4f0e4", "f0b84a")
    fornello(0.1, -0.2)
    pot((0.1, -0.2, 0.45), 1.05, "8f63ea")
    steam(((-1.5, 0.3, 2.7, 0.32), (1.75, 0.3, 2.9, 0.35)))
    yield
    with posed((2.15, -0.9, 3.6), (0, -70, 12), 0.82):
        veg("sedano", 2, "ringhio", (0.6, -1.2, 5.2, "aperta", 0.6), (-1.1, -0.9, 1.0, "presa", 0.42), feet=((0.9, -0.6, -0.5, 20), (-0.45, -0.6, -0.8, 0)), lift=0, tilt=24, iris="e2382e", look=(-0.6, -1, 0.2))
    t = V((1.1, -1.65, 2.5))
    tube("asta", [(-2.3, -1.4, 0.1, 0.08), (-0.9, -1.55, 1.7, 0.08), (0.2, -1.65, 2.55, 0.08), (1.35, -1.7, 3.05, 0.08)], flat("c98a4c", coat=0.4))
    strokes((0.3, -1.0, 2.0), (250, 270, 290), 0.3, 0.6)
    return dict(target=(0.3, 0, 3.1), lens=57)


def card_110():
    """Zumlarello dell'Annaffiatoio: quattro cannucce, un solo becco, nessuna educazione."""
    pozzo()
    yield
    can((1.35, -0.3, 0), (0, 0, 180), 1.15, "f26ab0")
    with posed((-1.0, -0.8, 3.0), (0, 14, 14), 1.0):
        pod(4, 5.2, 0.68, faces=[dict(mouth="oh", eyes=2, open_=0.5, look=(0.7, -1, -0.5)), dict(mouth="ringhio", eyes=2, open_=0.6, look=(0.4, -1, 0.8), iris="e2382e"), dict(mouth="oh", eyes=1, open_=0.9, look=(0.7, -1, -0.2), iris="2f9f5a"), dict(mouth="muso", eyes=2, open_=0.4, look=(0.2, -1, 0.9))], color=("8fd04a", "2f7a34"))
    limbs([(-0.35, -1.0, 3.4), (-1.75, -1.0, 2.6)], [(-1.15, -0.9, 0.75), (-1.75, -0.9, 0.7)], [(1, (0.75, -1.5, 3.5), "aperta"), (-1, (-2.2, -1.5, 1.6), "presa")], [(1, (-0.9, -1.2, 0.17), 0, 10), (-1, (-2.0, -1.2, 0.17), 0, -10)], 0.9, ("8fd84a", "2f7a3a"))
    tube("cannuccia", [(-0.35, -1.75, 4.6, 0.055), (0.45, -1.7, 4.75, 0.055), (0.95, -1.0, 3.2, 0.055), (1.25, -0.35, 1.9, 0.05)], flat("e2382e", coat=0.5), seg=10)
    return dict(target=(0, 0, 3.0), lens=62)


def card_111():
    """Patladorso della Grandinata: finalmente qualcosa di croccante."""
    orto("temporale", seed=18)
    hail(30, 60, keep=lambda x, z: z > 4.2 or abs(x) > 1.6)
    yield
    with posed((0, -0.4, 0), (-16, 0, 0), 1.02):
        veg("cavolfiore", 2, "urlo", (1.85, -0.7, 3.5, "aperta", 0.42), (-1.85, -0.7, 3.5, "aperta", 0.42), color=("ffd8f0", "a06ab0"), limb=("d88ad0", "7a3f88"), open_=0.9, look=(0, -1, 1.1), iris="ffb52e", mouth_h=0.44, mouth_w=0.66, tilt=14, h=3.2, w=3.0, shoes="4fae5c")
    ice = flat("eaf8ff", coat=0.95)
    for x, y, z, r in ((0.05, -2.1, 2.1, 0.25), (-0.3, -2.0, 3.9, 0.22), (0.4, -1.9, 4.7, 0.25), (-0.05, -1.8, 5.5, 0.2)):
        ball("boccone", (x, y, z), r, ice)
    for s in (-1, 1):
        strokes((s * 1.0, -2.0, 1.9), (0, 30, -30) if s > 0 else (180, 150, 210), 0.35, 0.6)
    return dict(target=(0, 0, 2.95), lens=64)


def card_112():
    """Grubrax dell'Annaffiatoio: ha lasciato aperto il becco. Tutto calcolato."""
    pozzo(hose=False)
    can((-1.9, 1.0, 5.2), (0, 34, 0), 0.95, "e2483c")
    yield
    wave = flat("5abff0", coat=0.7)
    tube("onda", [(-3.6, -0.3, 0.5, 0.7), (-1.6, -0.5, 0.7, 0.85), (0.2, -0.5, 0.9, 0.9), (1.7, -0.4, 1.8, 0.85), (2.5, -0.4, 3.2, 0.6), (2.2, -0.5, 4.2, 0.35), (1.6, -0.6, 4.2, 0.12)], wave, squash=0.8)
    tube("cascata", [(0.05, 0.6, 6.05, 0.2), (0.3, 0.2, 3.8, 0.3), (0.2, 0.0, 1.3, 0.45)], flat("a8e4fa", coat=0.5))
    for x, z, r in ((1.6, 4.05, 0.24), (1.95, 4.4, 0.26), (2.4, 4.3, 0.22), (1.35, 3.75, 0.15), (-2.2, 1.5, 0.25), (-1.5, 1.65, 0.2)):
        ball("schiuma", (x, -0.95, z), r, flat("ffffff"))
    with posed((0.2, -1.25, 1.85), (0, -15, 0)):
        ball("tavola", (0, 0, 0), (1.85, 0.5, 0.12), flat("ffd23a", coat=0.8))
        box("riga", (2.6, 0.2, 0.05), flat("e2382e"), (0, -0.15, 0.1), bevel=0.02)
    with posed((0.15, -1.2, 1.95), (0, -8, 24), 0.7):
        b, f = veg("cetriolo", 2, "urlo", (1.75, -0.6, 3.2, "aperta", 0.45), (-1.75, -0.6, 2.6, "aperta", 0.45), feet=((0.9, -0.3, 0.17, 0, 40), (-0.95, -0.2, 0.17, 0, 20)), brows=False)
        shades(f.world(0, 0.27, 0.32), 0.82)
    drops(((-1.9, -1.8, 2.7), (1.0, -1.9, 1.9), (0.7, -1.9, 2.6)), 0.15)
    return dict(target=(0, 0, 3.0), lens=60)


def card_113():
    """Sgrarumino Fuori Stagione: ferie d'agosto, a febbraio. Il pupazzo di neve fa il bagnino."""
    neve()
    with posed((-1.95, 1.0, 0), size=0.98):
        snowman((0, 0, 0), 1.0, True, False)
        shades((0, -0.42, 2.45), 0.42)
        lathe("bandana", [(0.44, 0), (0.42, 0.12), (0.2, 0.3), (0, 0.34)], flat("e2382e"), (0, 0, 2.52))
        tube("fischietto", [(-0.05, -0.42, 2.05, 0.06), (0.25, -0.5, 1.6, 0.03)], flat("ffd23a"), per=2, seg=8)
    umbrella((1.75, 0.7, 4.7), (0, 10, 0), "f26ab0", 1.7)
    tube("asta", [(1.35, 0.7, 0, 0.09), (1.75, 0.7, 2.6, 0.09)], flat("8c4a2b"), per=2)
    yield
    wood = flat("e8b878", coat=0.3)
    for y in (-1.5, -0.3):
        tube("sdraio", [(-1.75, y, 0.55, 0.09), (0.3, y, 0.75, 0.09), (1.9, y, 2.9, 0.09)], wood, per=4)
        for x, z in ((-1.4, 0.55), (0.4, 0.8)):
            tube("gamba", [(x, y, z, 0.08), (x + 0.1, y, 0, 0.08)], wood, per=1)
    tela = [(-1.75, 0.6), (0.3, 0.8), (1.9, 2.95)]
    for i in range(8):
        a = i / 8
        p = k.curve([(x, 0, z, 0.1) for x, z in tela], 4)
        q, r = p[i], p[i + 1]
        d = V(r[:3]) - V(q[:3])
        box("tela", (d.length + 0.05, 1.15, 0.07), flat("4a90d9" if i % 2 else "fffaf0"), (V(q[:3]) + V(r[:3])) / 2 + V((0, -0.9, 0)), (0, -math.degrees(math.atan2(d.z, d.x)), 0), bevel=0.01)
    with posed((-0.55, -1.1, 0.95), (0, 47, 0), 0.92):
        b, f = veg("zucchina", 2, "ghigno", (1.1, -0.9, 4.6, "aperta", 0.6), (-1.6, -0.9, 2.9, "presa", 0.5), feet=((0.45, -0.9, -0.55, 60), (-0.55, -0.9, -0.35, 60)), lift=0.1, brows=False, w=2.0, h=4.2)
        shades(f.world(0, 0.27, 0.34), 0.86)
        lathe("costume", [(0.98, 0), (1.04, 0.3), (1.03, 0.75), (0.98, 0.95)], flat("ff5a3a"), (0, 0, 0.5))
        for i in range(7):
            a = math.pi * (1.05 + 0.9 * i / 6)
            ball("fiore", (math.cos(a) * 1.02, math.sin(a) * 1.02, 0.85 + 0.25 * (i % 2)), 0.12, flat("ffd23a"))
    c = V((-0.35, -2.25, 3.15))
    lathe("bicchiere", [(0, 0), (0.24, 0), (0.38, 0.7), (0.33, 0.7), (0, 0.6)], flat("f28ab8", coat=0.9), c + V((0, 0, 0.0)))
    tube("cannuccia", [(*(c + V((0.05, 0, 0.4))), 0.035), (*(c + V((0.3, 0, 1.15))), 0.035)], flat("e2382e"), per=1, seg=6)
    t = empty(c + V((-0.22, 0, 0.75)), (0, -20, 0), 0.3)
    lathe("ombrellino", [(0, 0.8), (0.9, 0.3), (0.85, 0.3), (0, 0.65)], flat("ffd23a"), parent=t)
    for x, y, s in ((2.1, -2.0, 1), (1.6, -2.2, -1)):
        ball("infradito", (x, y, 0.06), (0.2, 0.42, 0.06), flat("8f63ea"), (0, 0, s * 12))
    return dict(target=(0.2, 0, 2.85), lens=59)


def card_114():
    """Patfoffo del Solco Storto: il solco l'ha fatto lui, a forza di crescere."""
    orto("tramonto", 0.9, seed=20, skip=2.4)
    yield
    way = [(-0.2, 6.6, 0.3), (1.6, 6.0, 0.36), (2.3, 4.9, 0.42), (0.6, 4.0, 0.46), (-1.9, 3.3, 0.5), (-2.3, 2.1, 0.54), (-0.4, 1.3, 0.58), (1.9, 0.7, 0.62), (2.2, -0.6, 0.64), (0.9, -1.5, 0.64), (-0.4, -1.7, 0.6)]
    bm_top, bm_low = rgb("fffbea"), rgb("a8b88a")
    o = tube("porro", [(x, y, r * 0.75, r) for x, y, r in way], k.skin("porro", 0.4, line="7fc86a"), per=10, seg=28)
    k.paint(o.data, lambda p, n: mix(mix(bm_low, bm_top, step(-0.5, 0.5, n.z)), mix(rgb("1f6f4a"), rgb("6fc86a"), step(-0.5, 0.5, n.z)), step(0.4, 3.6, p.y + 0.15 * math.sin(p.x * 9))))
    leaves([((-0.2, 6.6, 0.4), (-0.8, 0.2 * i, 0.5 + 0.35 * i), (0, -1, 0.3), 2.0, 0.34) for i in range(-1, 4)], "2f7f58", "7fd08a")
    with posed((-1.0, -2.3, 0.1), (-22, 4, 6), 0.74):
        veg("porro", 2, "ringhio", (2.05, -0.9, 1.5, "aperta", 0.3), (-1.5, -0.8, 2.9, "presa", 0.32), feet=None, w=2.3, h=3.5, tilt=30, iris="e2382e", look=(0.3, -1, 0))
    for x, y in ((-1.9, -2.1), (1.4, -2.0), (0.9, -2.4), (-0.9, -2.5), (2.2, -1.5)):
        ball("zolla", (x, y, 0.1), (0.36, 0.3, 0.24), flat("a8663f"))
    with posed((2.0, 0.6, 1.35), size=0.75):
        crow((0, 0, 0), (0, 0, -20), look=(-0.6, -1, 0.2))
    return dict(eye_at=(-0.6, -10.2, 9.4), target=(0.1, 0.6, 1.3), lens=54)


def card_115():
    """Patzziffo il Bitorzoluto: una montagna. C'è chi ha già piantato la bandiera."""
    sky("ffc88a")
    for x, z, s in ((-2.8, 4.2, 0.9), (3.0, 3.4, 1.0), (2.6, 8.8, 0.8), (-3.0, 8.0, 0.7)):
        cloud(x, z, s, "fff0dc")
    hills("b8784a", "9a5f44", "c98a7a")
    box("terra", (30, 26, 0.3), flat("9a6040"), (0, 4, -0.17), bevel=0.01)
    yield
    with posed((0, 0.3, 0), (0, 0, 0), 1.0):
        b, f = veg("patata", 3, "urlo", (2.15, -1.5, 1.5, "aperta", 0.4), (-2.15, -1.5, 1.7, "presa", 0.4), feet=((1.0, -1.0, 0.25), (-1.0, -1.0, 0.25)), lift=0.35, w=4.1, h=4.9, bumps=12, seed=12, tilt=26, iris="e2762e", bare=True, color=("d8a060", "6f4434"), face=(-0.35, 0.8), open_=0.7)
        grass = flat("8fca58")
        for x, z, r in ((0.35, 5.1, 0.62), (-1.35, 4.55, 0.45), (1.55, 4.3, 0.42)):
            ball("prato", (x, -0.1, z), (r, r * 0.8, r * 0.3), grass)
        tree(-1.35, -0.1, 0.01)
        with posed((-1.35, -0.1, 4.6), size=0.42):
            tree(0, 0, 1.0)
        with posed((1.65, -0.3, 4.35), size=0.42):
            tree(0, 0, 0.9, "4f9a5a")
        house((0.0, 0.2, 5.15), 0.42)
        # la cordata: un ravanello con la bandiera
        with posed((0.85, -0.45, 5.05), (0, 6, 0), 0.24):
            veg("ravanello", 2, "riso", (1.7, -0.7, 3.0, "presa"), (-1.6, -0.7, 2.8, "aperta"), open_=0.9, shoes="4a90d9")
            tube("asta", [(1.75, -0.9, 1.0, 0.09), (1.75, -0.9, 6.0, 0.09)], flat("8a5a3a"), per=1)
            cutout([(0, 0), (1.9, -0.6), (0, -1.3)], "e2382e", (1.75, -0.9, 6.0), thick=0.1)
        tube("corda", [(1.0, -0.8, 5.15, 0.03), (1.75, -1.15, 4.0, 0.03), (1.95, -1.55, 3.2, 0.03)], flat("fff0c0"), seg=6)
        with posed((1.95, -1.5, 2.75), (0, -24, 0), 0.22):
            veg("carota", 2, "oh", (0.4, -1.2, 5.6, "presa", 0.6), (-1.5, -0.8, 3.6, "aperta"), feet=((0.8, -0.6, 0.6, 20), (-0.9, -0.6, 0.2, 20)), open_=1.0)
    return dict(target=(0, 0, 3.15), lens=61)


def card_116():
    """Trumbadorso dell'Annaffiatoio: l'asilo. Al primo che piange, doppia razione."""
    serra()
    yield
    with posed((-0.35, 0.1, 0.0), (0, -4, 10), 1.05):
        b, f = veg("carciofo", 2, "ghigno", (1.55, -1.1, 3.3, "presa", 0.48), (-1.6, -0.9, 1.6, "aperta"), h=3.6, open_=0.5, tilt=22, look=(0.6, -1, -0.6), iris="8a3fd0")
        p = f.world(0.0, -1.25, 0.12)
        for s in (-1, 1):
            cutout([(0, 0), (s * 0.45, 0.25), (s * 0.45, -0.25)], "e2382e", p, thick=0.12)
        ball("nodo", p, (0.12, 0.1, 0.12), flat("e2382e"))
        m = f.world(0.33, 0.27, 0.42)
        lathe("monocolo", [(0.4, 0), (0.46, 0), (0.46, 0.08), (0.4, 0.08), (0.4, 0)], flat("f0b93a", coat=0.9), m, (90, 0, 0))
        tube("catenella", [(*(m + V((0.42, 0.05, -0.1))), 0.02), (*(m + V((0.7, 0.2, -0.8))), 0.02), (*(m + V((0.55, 0.3, -1.4))), 0.02)], flat("f0b93a", coat=0.8), seg=6)
    can((1.35, -1.35, 3.0), (0, 32, 0), 0.52, "4a90d9")
    for i in range(6):
        tube("acqua", [(2.42 + (i % 3) * 0.12, -1.5, 3.0 - (i // 3) * 0.42, 0.03), (2.45 + (i % 3) * 0.12, -1.55, 2.7 - (i // 3) * 0.42, 0.03)], flat("5ab8f0", glow=1), per=1, seg=6)
    for x, c, e, m, o, t in ((-1.85, "d9683c", 2, "urlo", 0.4, -20), (-0.6, "4a90d9", 1, "riso", 0.9, 0), (0.65, "f2c230", 2, "muso", 0.5, 26), (1.95, "8f63ea", 2, "oh", 0.95, -14)):
        y = -2.0 + 0.1 * abs(x)
        lathe("vasetto", [(0, 0), (0.36, 0), (0.48, 0.62), (0.54, 0.62), (0.54, 0.78), (0, 0.74)], flat(c, coat=0.2), (x, y, 0))
        with posed((x, y, 0.7), size=0.36):
            veg("carciofo", e, m, None, None, feet=None, open_=o, tilt=t, look=(0.2, -1, 0.6), h=2.9)
    drops(((-2.1, -2.75, 1.25), (-1.55, -2.75, 1.25)), 0.07)
    return dict(target=(0.05, 0, 2.75), lens=63)


def card_117():
    """Truzzimino del Solco Storto: rodeo. Ecco chi fa i solchi storti."""
    orto("sole", 0.6, seed=21, skip=2.6)
    yield
    rose = flat("f08a9a", coat=0.6)
    body_ = [(-2.6, 0.6, -0.4, 0.55), (-2.2, 0.3, 1.0, 0.6), (-1.1, 0.0, 1.95, 0.66), (0.1, -0.2, 1.5, 0.7), (0.9, -0.4, 1.0, 0.7), (1.75, -0.6, 1.9, 0.68), (1.85, -0.8, 3.1, 0.62)]
    tube("lombricone", body_, rose, per=10, seg=28)
    line = k.curve(body_, 10)
    for i in range(6, len(line) - 6, 5):
        p, q = V(line[i][:3]), V(line[i + 1][:3])
        lathe("anello", [(line[i][3] * 1.0, -0.05), (line[i][3] * 1.05, 0), (line[i][3] * 1.0, 0.05)], flat("d8667e", coat=0.5), p, [math.degrees(a) for a in (q - p).to_track_quat("Z", "Y").to_euler()], seg=28)
    k.lids("f08a9a", "b04a68")
    for s in (-1, 1):
        k.eye((1.85 + s * 0.3, -1.25, 3.45), 0.3, (0.2, -1, 0.3), k.skin("palpebra"), 0.95, tilt=12 * s, iris="2f9f5a", pupil=0.3)
    ball("bocca", (1.9, -1.4, 2.85), (0.26, 0.12, 0.2), flat("5a1428"))
    with posed((-0.35, -0.45, 1.75), (0, -14, 14), 0.8):
        b, f = veg("barbabietola", 2, "urlo", (1.55, -1.1, 2.0, "presa", 0.5), (-1.35, -0.6, 4.6, "presa", 0.55), feet=((0.85, -1.35, -0.1, 0, 20), (-1.0, -1.15, 0.1, 0, -30)), lift=0.1, tilt=26, iris="ffd23a", shoes="8a5a3a", bare=True)
        straw_hat((0, 0, 2.75), 1.05, (0, -10, 0), "4a90d9")
        c = f.world(0, -1.02, 0.1)
        cutout([(-0.75, 0.3), (0.75, 0.3), (0, -0.55)], "ffd23a", c + V((0, -0.05, 0)), thick=0.1)
    tube("redini", [(0.95, -1.4, 3.3, 0.05), (1.3, -1.35, 2.9, 0.05), (1.75, -1.5, 2.6, 0.05)], flat("8c4a2b"), seg=8)
    loop = [(-2.0 + 0.95 * math.cos(a), -0.8, 6.0 + 0.32 * math.sin(a), 0.05) for a in (i * math.tau / 20 for i in range(21))]
    tube("lazo", loop, flat("e8c890"), per=3, seg=8)
    tube("lazo", [(-1.1, -0.8, 5.95, 0.05), (-1.6, -0.85, 5.6, 0.05), (-2.05, -0.9, 5.2, 0.05)], flat("e8c890"), seg=8)
    for x, y in ((-2.5, -0.2), (-1.9, -0.4), (-2.9, -0.5), (0.6, -1.2), (1.2, -1.3)):
        ball("zolla", (x, y, 0.1), (0.4, 0.3, 0.28), flat("a8663f"))
    return dict(target=(-0.1, 0, 3.15), lens=60)


def card_118():
    """Trubildo dell'Annaffiatoio: ammiraglio della pozzanghera. Avanti tutta, becco a dritta."""
    sky("ffb48a")
    ball("sole", (-1.9, 8.7, 3.6), (1.7, 0.1, 1.7), flat("fff0a0", glow=1))
    for x, z, s in ((2.8, 8.6, 1.1), (-3.0, 7.8, 0.8)):
        cloud(x, z, s, "ffe4d0")
    hills("6fa85a", "5a9050", "a87a90")
    box("acqua", (30, 24, 0.3), flat("4aa8dc", coat=0.4), (0, 3, -0.17), bevel=0.01)
    rng = random.Random(4)
    for i in range(16):
        x, y = rng.uniform(-4, 4), rng.uniform(-2.8, 5.5)
        tube("onda", [(x - 0.45, y, 0.03, 0.03), (x, y, 0.13, 0.045), (x + 0.45, y, 0.03, 0.03)], flat("c8f0ff", glow=1), seg=6)
    for x, y, s in ((-3.0, 4.0, 1.0), (3.2, 4.6, 1.2)):
        for q in (-0.2, 0.05, 0.3):
            tube("canna", [(x + q, y, 0, 0.05), (x + q * 1.6, y, 2.0 * s, 0.04)], flat("5a9a48"), per=2, seg=6)
            ball("spiga", (x + q * 1.6, y, 2.0 * s), (0.11, 0.11, 0.34), flat("8a5a3a"))
    yield
    with posed((-0.25, -0.5, -0.25), (0, -7, 0), 1.0):
        can((0, 0, 0), (0, 0, 0), 1.4, "e2483c")
        for i in range(3):
            lathe("oblo", [(0.16, 0), (0.24, 0), (0.24, 0.08), (0.16, 0.08), (0.16, 0)], flat("f0b93a", coat=0.8), (-0.65 + i * 0.65, -1.28 + 0.12 * abs(i - 1), 1.05), (90, 0, (i - 1) * 28))
            ball("vetro", (-0.65 + i * 0.65, -1.27 + 0.12 * abs(i - 1), 1.05), (0.17, 0.05, 0.17), flat("bfeaf4", coat=0.9))
        tube("albero", [(-0.95, 0.5, 1.7, 0.08), (-0.95, 0.5, 6.1, 0.07)], flat("8a5a3a"), per=2)
        cutout([(0, 0), (1.3, -0.2), (1.0, -0.55), (1.3, -0.95), (0, -0.85)], "4a90d9", (-2.25, 0.5, 6.1), thick=0.06)
        ball("goccia", (-1.7, 0.42, 5.6), (0.16, 0.05, 0.22), flat("fffaf0"))
        with posed((0.0, -0.15, 1.75), (0, 5, 0), 0.92):
            b, f = veg("peperone", 2, "urlo", (1.75, -0.7, 3.0, "aperta", 0.5), (-1.55, -1.3, 1.5, "presa", 0.45), feet=None, tilt=28, iris="4a90d9", look=(0.6, -1, 0.1), color=("ffd23a", "c0701a"), bare=True)
            navy, gold = flat("2c3a7a", coat=0.3), flat("f7c23a", coat=0.8)
            cutout([(-1.5, 0.12), (-0.8, 0.08), (0, 0), (0.8, 0.08), (1.5, 0.12), (1.0, 0.65), (0.4, 1.05), (0, 1.15), (-0.4, 1.05), (-1.0, 0.65)], "2c3a7a", (0, -0.55, 3.0), thick=0.7)
            tube("gallone", [(-1.45, -0.95, 3.2, 0.06), (0, -0.98, 3.08, 0.06), (1.45, -0.95, 3.2, 0.06)], gold)
            ball("coccarda", (0, -1.0, 3.6), (0.24, 0.08, 0.24), gold)
            for s in (-1, 1):
                ball("spallina", (s * 1.22, -0.4, 2.0), (0.38, 0.36, 0.16), gold, (0, s * 18, 0))
            t = empty((-1.55, -1.7, 1.55), (0, 0, 0))
            tube("timone", [(0.55 * math.cos(a), 0, 0.55 * math.sin(a), 0.075) for a in (i * math.tau / 16 for i in range(17))], flat("8c4a2b", coat=0.4), per=3).parent = t
            for i in range(4):
                a = i * math.pi / 4
                d = V((math.cos(a), 0, math.sin(a))) * 0.8
                tube("razza", [(*(-d), 0.05), (*d, 0.05)], flat("8c4a2b", coat=0.4), per=1, seg=8).parent = t
    spray((2.95, -0.7, 2.1), (3.3, -0.9, 0.5), 5, 0.4, "c8f0ff", 0.06)
    for x in (-1.9, -1.0, 0.1, 1.2):
        ball("schiuma", (x, -1.9 + 0.25 * abs(x + 0.4), 0.05), (0.55, 0.25, 0.2), flat("ffffff"))
    return dict(target=(0.05, 0, 3.15), lens=56)


def card_119():
    """Buccodorso a Chilometro Zero: perché andare al mercato, se il podere ce l'hai in testa?"""
    sky("8fe0f4")
    ball("sole", (-2.9, 8.7, 8.8), (0.9, 0.1, 0.9), flat("ffe04a", glow=1))
    for x, z, s in ((3.0, 7.6, 1.0), (-3.4, 5.6, 0.8), (2.9, 4.2, 0.7)):
        cloud(x, z, s)
    hills("7fc05a", "6aad50", "8fb8a8")
    box("prato", (30, 26, 0.3), flat("8fca58"), (0, 4, -0.17), bevel=0.01)
    for x, y, s in ((-3.4, 5.0, 0.45), (3.3, 5.2, 0.5), (2.4, 6.0, 0.4), (-2.4, 6.2, 0.4)):
        tree(x, y, s)
    house((-1.6, 6.4, 0), 0.5)
    yield
    with posed((0, 0.1, 0), (0, -3, 0)):
        b, f = veg("rapa", 2, "ringhio", (2.35, -1.3, 2.0, "aperta", 0.5), (-2.35, -1.3, 2.2, "presa", 0.5), feet=((1.35, -1.2, 0.75, 25), (-1.1, -0.7, 0.25)), lift=0.95, w=4.3, h=3.3, bare=True, tilt=28, iris="e2762e", color=("b04ad0", "4f1a78"), limb=("8a5a8f", "4a2458"), look=(0.2, -1, -0.1))
        z = 4.05
        ball("prato", (0, 0, z), (1.95, 1.5, 0.38), flat("8fca58"))
        ball("terra", (0, 0, z - 0.14), (2.05, 1.6, 0.36), flat("8a5238"))
        rng = random.Random(2)
        for i in range(12):
            a = math.pi * (1.0 + i / 11)
            x, y = math.cos(a) * 2.0, math.sin(a) * 1.55
            tube("radice", [(x, y, z - 0.15, 0.06), (x * 1.04, y * 1.04, z - 0.4, 0.04), (x * 1.0, y * 1.05, z - 0.4 - rng.uniform(0.15, 0.5), 0.01)], flat("6a3f2c"), per=3, seg=8)
        house((-0.75, 0.1, z + 0.28), 0.78)
        with posed((0.95, 0.35, z + 0.2), size=0.72):
            tree(0, 0, 1.0)
            for x, q in ((-0.45, 1.75), (0.35, 1.9), (0.0, 2.45), (0.6, 1.5), (-0.1, 1.5)):
                ball("mela", (x, -0.45, q), 0.12, flat("e2382e", coat=0.7))
        for i in range(8):
            cutout([(-0.07, 0), (0.07, 0), (0.07, 0.3), (0, 0.4), (-0.07, 0.3)], "fffaf0", (0.15 + i * 0.2, -1.15 + i * 0.09, z + 0.15), thick=0.04)
        tube("filo", [(-1.3, -0.9, z + 0.9, 0.015), (-0.4, -1.1, z + 0.78, 0.015), (0.3, -1.1, z + 0.9, 0.015)], flat(INK), seg=5)
        for x, c in ((-1.05, "e2382e"), (-0.6, "ffd23a"), (-0.1, "4a90d9")):
            box("panno", (0.26, 0.03, 0.3), flat(c), (x, -1.05, z + 0.66), bevel=0.01)
        for x in (-1.3, 0.3):
            tube("paletto", [(x, -1.0, z, 0.03), (x, -1.0, z + 0.92, 0.03)], flat("8a5a3a"), per=1, seg=6)
        steam(((-0.15, 0.1, z + 2.35, 0.14), (0.1, 0.1, z + 2.7, 0.18)))
    for x, y, r in ((1.45, -1.9, 0.3), (2.0, -1.6, 0.22), (0.9, -2.1, 0.2)):
        steam(((x, y, 0.35, r),), "e8dcb8")
    return dict(eye_at=(-0.8, -11.5, 2.6), target=(0, 0, 3.2), lens=58)


def card_120():
    """Frombapone Fuori Stagione: il re di tutte le stagioni. Il sole lo tiene lui."""
    box("inverno", (17, 0.1, 30), flat("7f9fe0", glow=1), (-8.5 - 0.55, 9, 6), bevel=0.01)
    box("estate", (17, 0.1, 30), flat("ffc23a", glow=1), (8.5 - 0.55, 8.98, 6), bevel=0.01)
    for a in range(-60, 90, 24):
        d = V((math.cos(math.radians(a)), 0, math.sin(math.radians(a))))
        n = V((-d.z, 0, d.x))
        pts = [V((0, 0, 0)), d * 14 + n * 1.3, d * 14 - n * 1.3]
        cutout([(max(0, p.x), p.z) for p in pts], "ffdc6a", (-0.5, 8.8, 3.2), glow=1)
    for x, y, r, h, c in ((-5.5, 8.4, 5, 3.3, "e4effc"), (-3, 8.2, 3, 1.9, "ffffff")):
        ball("collina", (x, y, 0), (r, 0.3, h), flat(c))
    for x, y, r, h, c in ((5.5, 8.4, 5, 3.0, "8fca58"), (3, 8.2, 3.1, 1.8, "6fb04a")):
        ball("collina", (x, y, 0), (r, 0.3, h), flat(c))
    box("neve", (15, 26, 0.3), flat("f4f9ff"), (-7.8, 4, -0.17), bevel=0.01)
    box("prato", (15, 26, 0.3), flat("9fd866"), (7.2, 4, -0.17), bevel=0.01)
    for j in range(3):
        lathe("abete", [(0, 1.5), (0.95 - j * 0.24, 0), (0, 0)], flat("3f8068"), (-2.9, 4.6, 0.6 + j * 0.95))
        lathe("neve", [(0, 1.55), (0.5 - j * 0.12, 0.72), (0, 0.7)], flat("ffffff"), (-2.9, 4.6, 0.6 + j * 0.95))
    tree(3.0, 4.6, 1.5)
    rng = random.Random(8)
    for _ in range(34):
        ball("fiocco", (rng.uniform(-4.4, -0.9), rng.uniform(0.5, 6), rng.uniform(0.3, 8.5)), rng.uniform(0.06, 0.13), flat("ffffff", glow=1))
    for x, y, c in ((1.7, -2.0, "f26ab0"), (2.4, -1.4, "e2382e"), (2.0, 1.4, "ffffff"), (2.7, 0.4, "f26ab0")):
        for i in range(6):
            a = i * math.tau / 6
            ball("petalo", (x + math.cos(a) * 0.13, y - 0.04, 0.45 + math.sin(a) * 0.13), (0.1, 0.05, 0.1), flat(c))
        ball("cuore", (x, y - 0.1, 0.45), 0.08, flat("ffd23a"))
        tube("gambo", [(x, y, 0, 0.03), (x, y, 0.4, 0.03)], flat("3f9a3f"), per=1, seg=6)
    yield
    with posed((0, -0.3, 0), (0, 0, 0)):
        b, f = veg("zucca", 3, "urlo", (2.0, -0.9, 4.3, "aperta", 0.55), (-2.05, -0.9, 3.7, "aperta", 0.55), w=3.9, h=3.2, ribs=11, tilt=28, iris="e2382e", open_=0.75, bare=True, shoes="8f63ea", feet=((0.95, -0.7, 0.2, 0, 15), (-0.95, -0.7, 0.2, 0, -15)))
        # il mantello, metà neve e metà foglie
        for s, c1, c2 in ((-1, "4a6ac8", "a8c4f4"), (1, "3f9a3f", "b0e86a")):
            frond((s * 0.6, 0.9, 3.7), (s * 0.45, 0.25, -1), (0, -1, 0.1), 3.7, 1.55, c1, c2, 0.02, 3, bend=0.0, tip=0.7, name="mantello")
        tube("picciolo", [(0, 0, 3.7, 0.3), (0.05, 0, 4.2, 0.2)], flat("6f8a3a"), per=2)
        crown((0, -0.1, 4.0), (0, 6, 0), 1.35)
        sun = V((2.05, -1.0, 5.35))
        ball("sole", sun, 0.62, flat("ffe04a", glow=1))
        for i in range(12):
            a = i * math.tau / 12
            d = V((math.cos(a), 0, math.sin(a)))
            tube("raggio", [(*(sun + d * 0.75), 0.09), (*(sun + d * (1.12 if i % 2 else 0.98)), 0.02)], flat("ff9a1e", glow=1), per=2, seg=8)
        ice = V((-2.05, -1.0, 4.75))
        ball("palla di neve", ice, 0.5, flat("ffffff", coat=0.4))
        for a in (0, 60, 120):
            d = V((math.cos(math.radians(a)), 0, math.sin(math.radians(a))))
            tube("cristallo", [(*(ice + V((0, -0.5, 0)) - d * 0.36), 0.045), (*(ice + V((0, -0.5, 0)) + d * 0.36), 0.045)], flat("4a90d9"), per=1, seg=8)
    return dict(target=(0, 0, 3.0), lens=58)


if __name__ == "__main__":
    k.draw_cards("VER", globals())
