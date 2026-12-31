"""Le illustrazioni del set Scarabocchi dell'Ultimo Banco (#228): disegni da quaderno che prendono vita a scuola.

    uv run --no-project --with pillow blender/cards/make.py SCA <cartella> 51 97 113

I numeri sono quelli stampati sulle carte (da 1 a 120). Ogni luogo ha il pavimento a z = 0 e il
protagonista verso (0, 0, 0), che guarda -Y. La scena segue il titolo della carta: "della Lavagna"
sta alla lavagna, "Senza Compiti" ha una scusa, "della Gita Annullata" era già pronto a partire.

Uno scarabocchio (`scara`) è una sagoma disegnata per punti (`gonfio`), con braccia e gambe a
stecchino. Il pastello è qui (`pastello` sostituisce `ink_kit.toon`): quello comune è troppo pallido
sotto i quadretti. `flat` è per quello che sta davanti, `sf` per gli sfondi, che lasciano vedere più
carta. Quello che si crea con `muto=True` non ha il contorno a matita: gesso, tratteggi, lineette.
"""
import math
import os
import random
import sys
from types import SimpleNamespace

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bmesh  # noqa: E402
import bpy  # noqa: E402
import ink_kit as k  # noqa: E402
import monsters  # noqa: E402
import numpy as np  # noqa: E402
from ink_kit import V, ball, box, empty, flat, lathe, mix, rgb, step, tube  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402
from monsters import INK, posed  # noqa: E402
from props import coins, crown, umbrella  # noqa: E402
from set_par import cape, chunk, no_shadow, view, wing  # noqa: E402

# i cinque colori del set (SPEC §7.1), più accesi, e gli altri pastelli dell'astuccio: chiaro e scuro
monsters.COLORS.update({
    "blu": ("3f78f5", "2448b8"), "rosso": ("f5483c", "b82440"), "giallo": ("ffd22a", "ef9a1c"), "verde": ("43bf5e", "1f8050"), "grafite": ("7c8298", "4a4e68"),
    "arancio": ("ff8f2e", "d9561c"), "viola": ("a066f2", "6a34c0"), "rosa": ("ff85bd", "dc4a90"), "azzurro": ("58c8f7", "2a8ad6"), "turchese": ("27c9b4", "10848c"),
    "lime": ("b2e03c", "68a828"), "marrone": ("c4803f", "8a4e2a"), "pesca": ("ffc295", "f08c62"), "panna": ("fff0c8", "ecc088"), "bianco": ("ffffff", "c4d2f0"),
    "fucsia": ("f552b8", "b02490"), "notte": ("4a4a9a", "2c2a68"),
})
WHITE, RED, BLUE, YELLOW, GREEN, GOLD, WOOD, PENCIL = "ffffff", "f0382e", "2f5fe0", "ffd22a", "3fb55a", "f7bc2a", "d9a05c", "4a4e62"


def tinta(c):
    return monsters.COLORS[c][0] if c in monsters.COLORS else c


# ---------------------------------------------------------------- il pastello

_toon, _ink = k.toon, k.ink


def pastello(name, color=None, glow=0.0, shine=0.0, image=None, line=None, fondo=False):
    """Pastello premuto forte: tratti di carta tra un segno e l'altro, tratti più scuri, ombre tratteggiate
    dello stesso colore. Con `fondo` la mano è più leggera."""
    if image:
        return _toon(name, color, glow, shine, image, line)
    m = bpy.data.materials.new("MAT_" + name)
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()

    def node(kind, **values):
        n = t.nodes.new("ShaderNode" + kind)
        for q, v in values.items():
            setattr(n, q, v)
        return n

    def ramp(source, stops, kind="LINEAR"):
        q = node("ValToRGB")
        q.color_ramp.interpolation = kind
        e = q.color_ramp.elements
        while len(e) < len(stops):
            e.new(0.5)
        for el, (at, v) in zip(e, stops):
            el.position, el.color = at, (v, v, v, 1)
        t.links.new(source, q.inputs[0])
        return q.outputs[0]

    def mixer(a, b, fac, blend="MIX"):
        q = node("Mix", data_type="RGBA", blend_type=blend)
        for sock, v in ((q.inputs[0], fac), (q.inputs[6], a), (q.inputs[7], b)):
            if isinstance(v, (float, tuple)):
                sock.default_value = v
            else:
                t.links.new(v, sock)
        return q.outputs[2]
    if color is None:
        a = node("Attribute")
        a.attribute_name = "Col"
        base = a.outputs["Color"]
    else:
        a = node("RGB")
        a.outputs[0].default_value = (*rgb(color), 1)
        base = a.outputs[0]
    co = node("TexCoord")
    # ogni pastello ha la sua inclinazione, come quando si gira il foglio
    turn = {0: -38, 1: 36, 2: -58, 3: 58}[(int(color, 16) if color else 0) % 4]

    def hatch(scale, angle, detail=2.0):
        q = node("Mapping")
        q.inputs["Scale"].default_value = (k.SIZE[0] / k.SIZE[1], 1, 0)
        t.links.new(co.outputs["Window"], q.inputs[0])
        r = node("Mapping")
        r.inputs["Rotation"].default_value = (0, 0, math.radians(angle))
        t.links.new(q.outputs[0], r.inputs[0])
        s = node("Mapping")
        s.inputs["Scale"].default_value = (*scale, 0)
        s.inputs["Location"].default_value = (int(color or "0", 16) % 97, int(color or "0", 16) % 89, 0)
        t.links.new(r.outputs[0], s.inputs[0])
        n = node("TexNoise")
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = 1.0, detail
        t.links.new(s.outputs[0], n.inputs["Vector"])
        return n.outputs[0]
    grain = hatch((7, 120), turn)
    # tratti ripassati, poi quelli dove la punta non ha toccato
    soft = mixer(base, base, 1.0, "MULTIPLY") if color is None or max(rgb(color)) < 0.98 or min(rgb(color)) < 0.8 else base
    base = mixer(base, soft, ramp(grain, [(0.0, 0.5), (0.36, 0.4), (0.45, 0.0)] if not fondo else [(0.0, 0.25), (0.42, 0.0)]))
    paper = (*rgb("fffef8"), 1)
    q = 0.35 if color and max(rgb(color)) < 0.12 else 1
    base = mixer(base, paper, ramp(grain, [(0.52, 0.0), (0.6, 0.16 * q), (0.7, 0.5 * q)] if not fondo else [(0.38, 0.12), (0.52, 0.3), (0.64, 0.54)]))
    out, em = node("OutputMaterial"), node("Emission")
    t.links.new(em.outputs[0], out.inputs[0])
    if glow:
        t.links.new(base, em.inputs[0])
        return m
    d = node("BsdfDiffuse")
    d.inputs[0].default_value = (1, 1, 1, 1)
    s2 = node("ShaderToRGB")
    t.links.new(d.outputs[0], s2.inputs[0])
    light = s2.outputs[0]
    dark = mixer(base, (0.6, 0.52, 0.8, 1) if not fondo else (0.72, 0.68, 0.9, 1), 1.0, "MULTIPLY")
    col = mixer(dark, base, ramp(light, [(0.0, 0.0), (0.16, 0.45), (0.42, 1.0)], "CONSTANT"))
    # le ombre a matita: tratti incrociati a quelli del pastello
    line_ = ramp(hatch((5, 95), turn + 75, 1.0), [(0.44, 0.75 if not fondo else 0.4), (0.52, 0.0)])
    where = ramp(light, [(0.0, 1.0), (0.16, 0.6), (0.42, 0.0)], "CONSTANT")
    col = mixer(col, mixer(dark, (0.16, 0.14, 0.3, 1), 0.65), mixer((0.0, 0.0, 0.0, 1), line_, where))
    t.links.new(col, em.inputs[0])
    return m


def matita(creature):
    """I contorni: più neri e più grossi di `ink_kit.ink`, e niente contorno a quello che è `muto`."""
    creature = [o for o in creature if o.type == "MESH"]
    _ink([o for o in creature if not o.get("muto")])
    s = bpy.context.scene
    col = bpy.data.collections.new("scena")
    s.collection.children.link(col)
    for o in s.objects:
        if o.type == "MESH" and o not in creature and not o.get("muto"):
            col.objects.link(o)
    for ls, q in zip(bpy.context.view_layer.freestyle_settings.linesets, (1.75, 1.35)):
        if ls.name.startswith("scena"):
            ls.collection, ls.collection_negation = col, "INCLUSIVE"
        st = ls.linestyle
        st.thickness *= q
        st.alpha, st.color = 0.95, (0.03, 0.026, 0.06)
        for t in st.thickness_modifiers:
            t.value_max = st.thickness


k.toon, k.ink = pastello, matita


def sf(color, glow=0):
    """Pastello leggero, per gli sfondi."""
    key = (color, "fondo", glow)
    if key not in k._flat:
        k._flat[key] = pastello(color, color, glow, fondo=True)
    return k._flat[key]


def zitto(o):
    o["muto"] = 1
    return o


# ---------------------------------------------------------------- le sagome

def liscio(pts, per=6):
    """Curva chiusa che passa dai punti (x, z)."""
    n, out = len(pts), []
    for i in range(n):
        a, b, c, d = (pts[(i + q) % n] for q in (-1, 0, 1, 2))
        for j in range(per):
            t = j / per
            out.append(tuple(0.5 * (2 * q1 + (q2 - q0) * t + (2 * q0 - 5 * q1 + 4 * q2 - q3) * t * t + (3 * q1 - q0 - 3 * q2 + q3) * t ** 3) for q0, q1, q2, q3 in zip(a, b, c, d)))
    return out


def gira(pts, at=(0, 0), s=1.0, rot=0.0):
    a = math.radians(rot)
    sx, sz = s if isinstance(s, tuple) else (s, s)
    return [(at[0] + x * sx * math.cos(a) - z * sz * math.sin(a), at[1] + x * sx * math.sin(a) + z * sz * math.cos(a)) for x, z in pts]


def tondo(rx, rz=None, at=(0, 0), wob=0.06, n=10, seed=1, rot=0):
    """Un cerchio fatto a mano, che non torna mai."""
    rng = random.Random(seed)
    rz = rz or rx
    return gira(liscio([(math.cos(i * math.tau / n) * rx * (1 + rng.uniform(-wob, wob)), math.sin(i * math.tau / n) * rz * (1 + rng.uniform(-wob, wob))) for i in range(n)], 5), at, 1, rot)


def raggi(n, r1, r2, at=(0, 0), rot=90, wob=0.0, seed=1, morbido=True, sz=1.0):
    """Stella, sole o macchia: n punte tra r1 e r2."""
    rng = random.Random(seed)
    pts = []
    for i in range(2 * n):
        a = math.radians(rot) + i * math.pi / n
        r = (r1 if i % 2 else r2) * (1 + rng.uniform(-wob, wob))
        pts.append((at[0] + math.cos(a) * r, at[1] + math.sin(a) * r * sz))
    return liscio(pts, 5) if morbido else pts


def quadro(w, h, at=(0, 0), storto=0.0, tondi=0.16, seed=1, rot=0):
    """Un rettangolo a mano libera con gli angoli smussati."""
    rng = random.Random(seed)
    c = [(q * w / 2 + rng.uniform(-storto, storto), p * h / 2 + rng.uniform(-storto, storto)) for q, p in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    out = []
    for i in range(4):
        a, b, d = V((*c[i - 1], 0)), V((*c[i], 0)), V((*c[(i + 1) % 4], 0))
        p, q = b + (a - b).normalized() * tondi, b + (d - b).normalized() * tondi
        for j in range(5):
            t = j / 4
            out.append(tuple((p * (1 - t) ** 2 + b * 2 * t * (1 - t) + q * t * t)[:2]))
    return gira(out, at, 1, rot)


def gonfio(pts, t=0.8, R=0.5, y=0.0, voxel=0.07):
    """La sagoma presa per i bordi e gonfiata: t lo spessore in mezzo, R quanto dista dal bordo il punto pieno."""
    bm = bmesh.new()
    rows = [[bm.verts.new((x, q * t / 2, z)) for x, z in pts] for q in (-1, 1)]
    bm.faces.new(rows[0])
    bm.faces.new(rows[1][::-1])
    n = len(pts)
    for i in range(n):
        bm.faces.new((rows[0][i], rows[1][i], rows[1][(i + 1) % n], rows[0][(i + 1) % n]))
    o = k.link("sagoma", k.mesh_of(bm))
    r = o.modifiers.new("r", "REMESH")
    r.mode, r.voxel_size = "VOXEL", voxel
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    mesh = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    bpy.data.objects.remove(o)
    co = np.empty(len(mesh.vertices) * 3)
    mesh.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    a = np.array(pts)
    b = np.roll(a, -1, 0) - a
    p = co[:, None, [0, 2]] - a[None]
    q = np.clip((p * b[None]).sum(2) / np.maximum((b * b).sum(1), 1e-9)[None], 0, 1)
    d = np.sqrt(((p - q[..., None] * b[None]) ** 2).sum(2)).min(1)
    co[:, 1] = co[:, 1] * (0.3 + 0.7 * np.sqrt(1 - (1 - np.clip(d / R, 0, 1)) ** 2)) + y
    mesh.vertices.foreach_set("co", co.ravel())
    return mesh


def pezzo(pts, color, at=(0, 0, 0), rot=(0, 0, 0), size=1.0, t=0.12, R=0.0, parent=None, muto=False, mat=None):
    """Una sagoma da sola: piatta come cartoncino, o gonfia con R."""
    if R:
        mesh = k.smooth(gonfio(pts, t, R, voxel=0.05))
    else:
        bm = bmesh.new()
        f = bm.faces.new([bm.verts.new((x, -t / 2, z)) for x, z in pts])
        up = bmesh.ops.extrude_face_region(bm, geom=[f])["geom"]
        bmesh.ops.translate(bm, verts=[v for v in up if isinstance(v, bmesh.types.BMVert)], vec=(0, t, 0))
        mesh = k.mesh_of(bm)
        mesh.shade_flat()
    o = k.link("pezzo", mesh, mat or flat(tinta(color)))
    o.scale = (size,) * 3 if not isinstance(size, tuple) else size
    if muto:
        zitto(o)
    return k.place(o, at, rot, parent)


def linee(rows, color=PENCIL, r=0.05, parent=None, muto=False, glow=1, per=6, seg=8, mat=None, at=(0, 0, 0), rot=(0, 0, 0)):
    """Tratti di matita, gesso o penna: ogni riga è una lista di punti (x, y, z) o (x, z)."""
    bm = bmesh.new()
    for row in rows:
        row = [p if len(p) > 2 else (p[0], 0, p[1]) for p in row]
        k.add_tube(bm, [(*p[:3], p[3] if len(p) > 3 else r) for p in row], per if len(row) > 2 else 2, seg)
    o = k.link("linea", k.mesh_of(bm), mat or flat(tinta(color), glow=glow))
    if muto:
        zitto(o)
    return k.place(o, at, rot, parent)


# ---------------------------------------------------------------- lo scarabocchio

class Corpo:
    """Dove sta la superficie: ci si appoggiano faccia, toppe, mani e piedi."""

    def __init__(self, bm):
        self.bvh = BVHTree.FromBMesh(bm)

    def _hit(self, a, d):
        return self.bvh.ray_cast(V(a), V(d))[0]

    def front(self, x, z, out=0.0):
        h = self._hit((x, -30, z), (0, 1, 0))
        return V((x, (h.y if h else 0) - out, z))

    def top(self, x=0.0, out=0.0, y=0.0):
        h = self._hit((x, y, 30), (0, 0, -1))
        return V((x, y, (h.z if h else 0) + out))

    def sotto(self, x):
        h = self._hit((x, 0, -30), (0, 0, 1))
        return V((x, 0, h.z if h else 0.5))

    def lato(self, q, z):
        h = self._hit((q * 30, 0, z), (-q, 0, 0))
        return V((h.x if h else 0, 0, z))


OCCHI = {
    2: ((-0.42, 0, 0.36), (0.42, 0, 0.36)), "storti": ((-0.4, -0.04, 0.28), (0.42, 0.08, 0.46)), 1: ((0, 0.05, 0.58),), 3: ((-0.62, -0.04, 0.29), (0, 0.16, 0.34), (0.62, -0.04, 0.29)),
    "vicini": ((-0.3, 0, 0.33), (0.31, 0.04, 0.35)), "lati": ((-0.7, 0, 0.34), (0.7, 0, 0.34)),
}
PIEDI = {
    "piedi": ((-0.42, -0.1, 0), (0.42, -0.1, 0)), "largo": ((-0.95, -0.1, 0), (0.95, -0.1, 0)), "corsa": ((-1.0, 0.2, 0.75), (0.75, -0.2, 0)), "corsa2": ((-0.75, -0.2, 0), (1.0, 0.2, 0.75)),
    "salto": ((-0.95, -0.2, 0.5), (0.95, -0.2, 0.35)), "seduto": ((-0.6, -1.3, 0.15), (0.6, -1.3, 0.15)), "x": ((0.35, -0.2, 0), (-0.35, -0.1, 0)),
}


def mano(p, verso, tipo, color=PENCIL, r=0.1, s=1.0):
    """Una mano da omino: dita a stecchino, pugno o dito puntato."""
    p, d = V(p), V(verso).normalized()
    n = d.cross(V((0, 1, 0)))
    n = n.normalized() if n.length > 0.05 else V((1, 0, 0))
    c = flat(tinta(color))
    if tipo == "presa":
        ball("pugno", p, 0.24 * s, c)
        for i in (-1, 0, 1):
            ball("nocca", p + V((0, -0.17, i * 0.15)) * s, 0.12 * s, c)
        return
    ball("palmo", p, 0.17 * s, c)
    for a in {"aperta": (-62, -22, 18, 58), "tre": (-45, 0, 45), "punta": (0,)}[tipo]:
        q = d * math.cos(math.radians(a)) + n * math.sin(math.radians(a))
        tube("dito", [(*p, r * s), (*(p + q * (0.62 if tipo == "punta" else 0.46) * s), r * 0.85 * s)], c, per=2, seg=12)


def braccio(a, p, tipo="aperta", color=PENCIL, r=0.1, piega=0.3, s=1.0):
    a, p = V(a), V(p)
    m = (a + p) / 2 + V((0.0, -0.1, -piega))
    tube("braccio", [(*a, r), (*m, r), (*p, r)], flat(tinta(color)), per=8, seg=12)
    mano(p, p - m, tipo, color, r, s)


def occhio(at, r, look=(0, -1, 0), open_=0.95, tilt=0, lid=None, iris=INK, pupil=0.42, lower=0.0):
    """Un occhio da disegno: palla bianca e puntino. open_ "x", "chiuso", "felice" e "vortice" sono solo segni."""
    x, y, z = at
    y -= r * 0.1
    if open_ == "x":
        linee([[(x - r * 0.6, y, z - r * 0.6), (x + r * 0.6, y, z + r * 0.6)], [(x - r * 0.6, y, z + r * 0.6), (x + r * 0.6, y, z - r * 0.6)]], INK, r * 0.2)
    elif open_ in ("chiuso", "felice"):
        q = 1 if open_ == "felice" else -1
        linee([[(x - r * 0.75, y, z - q * r * 0.25), (x, y - 0.03, z + q * r * 0.4), (x + r * 0.75, y, z - q * r * 0.25)]], INK, r * 0.18)
    elif open_ == "vortice":
        ball("occhio", (x, y + r * 0.35, z), (r, r * 0.6, r), flat(WHITE))
        linee([[(x + math.cos(i * 0.7) * r * 0.052 * i, y - r * 0.3, z + math.sin(i * 0.7) * r * 0.052 * i) for i in range(17)]], INK, r * 0.09)
    else:
        k.eye((x, y + r * 0.4, z), r, look, lid, open_, tilt, tinta(iris), lower=lower, pupil=pupil)


def toppa(s, pts, color, out=0.03, mat=None, anelli=4, muto=False):
    """Una macchia di colore appoggiata sulla pelle: `pts` nel piano (x, z), tonda o quasi."""
    n = len(pts)
    cx, cz = sum(p[0] for p in pts) / n, sum(p[1] for p in pts) / n
    bm = bmesh.new()
    rows = [[bm.verts.new(s.front(cx + (x - cx) * i / anelli, cz + (z - cz) * i / anelli, out)) for x, z in pts] for i in range(1, anelli + 1)]
    c = bm.verts.new(s.front(cx, cz, out))
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((c, rows[0][i], rows[0][j]))
        for a, b in zip(rows, rows[1:]):
            bm.faces.new((a[i], b[i], b[j], a[j]))
    o = k.link("toppa", k.mesh_of(bm), mat or flat(tinta(color)))
    return zitto(o) if muto else o


def sulla(s, rows, color=INK, r=0.05, out=0.0, muto=False):
    """Tratti disegnati sulla pelle: righe di punti (x, z)."""
    return linee([[s.front(x, z, out) for x, z in (k_[:2] for k_ in k.curve([(*p, 0, 0) for p in row], 4))] for row in rows], color, r, muto=muto, per=2)


def bocca(s, tipo, x, z, w, denti=WHITE):
    """La bocca appoggiata sulla pelle, larga 2w."""
    dentro, lingua = "7a1f3c", "ff7f96"
    r = max(0.045, 0.085 * w)

    def arco(h, n=9, w_=1.0):
        return [(x + (i / (n - 1) * 2 - 1) * w * w_, z + h * ((i / (n - 1) * 2 - 1) ** 2 - 0.5) * w) for i in range(n)]

    def mezza(h):
        """Una D sdraiata: il bordo di sopra quasi dritto."""
        up = [(x + (i / 8 * 2 - 1) * w, z + 0.3 * w + 0.12 * w * (i / 8 * 2 - 1) ** 2) for i in range(9)]
        return up[::-1] + [(x - math.cos(i * math.pi / 10) * w, z + 0.36 * w - math.sin(i * math.pi / 10) * h * w) for i in range(1, 10)]
    if tipo in ("riso", "muso", "boh", "dritta", "zigzag", "smorfia"):
        rows = {"riso": arco(0.62), "muso": arco(-0.62), "boh": [(x + (i / 6 * 2 - 1) * w, z + (0.16 if i % 2 else -0.12) * w) for i in range(7)], "dritta": arco(0.0),
                "zigzag": [(x + (i / 8 * 2 - 1) * w, z + (0.2 if i % 2 else -0.2) * w) for i in range(9)], "smorfia": [(x - w, z - 0.1 * w), (x - 0.2 * w, z - 0.12 * w), (x + 0.5 * w, z + 0.05 * w), (x + w, z + 0.45 * w)]}[tipo]
        if tipo == "zigzag":
            linee([[s.front(*a), s.front(*b)] for a, b in zip(rows, rows[1:])], INK, r)
        else:
            sulla(s, [rows], INK, r)
    elif tipo in ("denti", "ghigno"):
        # la fila di denti a quadretti, come li disegnano tutti
        up = 0.4 if tipo == "ghigno" else 0.0
        c = lambda u: up * w * (u * u - 0.4)  # noqa: E731
        top = [(x + u * w, z + c(u) + 0.3 * w * math.sqrt(max(0.0, 1 - u ** 4))) for u in (i / 8 - 1 for i in range(17))]
        low = [(x + u * w, z + c(u) - 0.3 * w * math.sqrt(max(0.0, 1 - u ** 4))) for u in (i / 8 - 1 for i in range(1, 16))]
        toppa(s, top + low[::-1], denti, 0.04)
        rows = [[(x + u * w, z + c(u) - 0.29 * w * math.sqrt(1 - u ** 4)), (x + u * w, z + c(u) + 0.29 * w * math.sqrt(1 - u ** 4))] for u in (-0.66, -0.33, 0, 0.33, 0.66)]
        sulla(s, rows + [[(x + u * w * 0.98, z + c(u)) for u in (-1, -0.5, 0, 0.5, 1)]], INK, r * 0.55, 0.05)
        sulla(s, [(top + low[::-1] + top[:1])], INK, r * 0.75, 0.03)
    elif tipo in ("risata", "dentoni", "lingua", "zanne"):
        pts = mezza(1.0)
        toppa(s, pts, dentro, 0.03)
        toppa(s, tondo(w * 0.5, w * 0.24, (x + 0.05 * w, z - 0.36 * w), 0.02), lingua, 0.05)
        if tipo == "zanne":
            for q in (-0.6, -0.2, 0.2, 0.6):
                toppa(s, [(x + (q - 0.17) * w, z + 0.31 * w), (x + (q + 0.17) * w, z + 0.31 * w), (x + q * w, z - 0.12 * w)], denti, 0.06, anelli=2)
        elif tipo == "dentoni":
            for q in (-0.17, 0.18):
                toppa(s, quadro(0.33 * w, 0.42 * w, (x + q * w, z + 0.12 * w), 0.01, 0.06), denti, 0.06, anelli=2)
        else:
            toppa(s, [(x - 0.8 * w, z + 0.33 * w), (x + 0.8 * w, z + 0.33 * w), (x + 0.66 * w, z + 0.08 * w), (x - 0.66 * w, z + 0.08 * w)], denti, 0.06, anelli=2)
        sulla(s, [pts + pts[:1]], INK, r * 0.75, 0.02)
        if tipo == "lingua":
            p = s.front(x + 0.25 * w, z - 0.35 * w, 0.06)
            tube("lingua", [(*p, 0.26 * w), (p.x + 0.04, p.y - 0.12, p.z - 0.4 * w, 0.28 * w), (p.x + 0.06, p.y - 0.08, p.z - 0.8 * w, 0.2 * w)], flat(lingua), squash=0.4)
    elif tipo in ("urlo", "oh"):
        a, b = (0.8, 0.95) if tipo == "urlo" else (0.3, 0.36)
        pts = tondo(a * w, b * w, (x, z), 0.05, 10, 3)
        toppa(s, pts, dentro, 0.03)
        if tipo == "urlo":
            toppa(s, tondo(a * w * 0.6, b * w * 0.3, (x, z - 0.5 * w), 0.03), lingua, 0.05)
            toppa(s, [(x - 0.45 * w, z + 0.72 * w), (x + 0.45 * w, z + 0.72 * w), (x + 0.42 * w, z + 0.44 * w), (x - 0.42 * w, z + 0.44 * w)], denti, 0.06, anelli=2)
        sulla(s, [pts + pts[:1]], INK, r * 0.75, 0.02)


def scara(forme, color, occhi=2, umore="riso", faccia=(0, 2.4, 1.0), dx=None, sx=None, gambe="piedi", tubi=(), palle=(), motivo=None, arti=PENCIL, scarpe=RED, spalla=0.42,
          anca=0.45, r=0.1, look=(0, -1, 0), open_=0.95, tilt=0, iris=INK, pupil=0.42, lower=0.0, ciglia=None, guance=None, altre=(), bz=-0.72, bw=0.55, s_mano=1.0, voxel=0.042, piega=0.3, naso=None, capelli=None):
    """Uno scarabocchio. `forme`: (punti, spessore, R[, y]) da fondere, con tubi e palle di `ink_kit`.
    faccia: (x, z, scala) in mezzo agli occhi; dx e sx: (x, y, z, tipo[, spalla da 0 a 1]) la mano a destra e a sinistra
    di chi guarda; gambe: un nome di PIEDI o due punti; motivo(p, n): il colore in quel punto, o None.
    ciglia: gradi di inclinazione (positivi = arrabbiato); capelli: quanti ciuffi a stecchino."""
    bm = bmesh.new()
    for f in forme:
        mesh = gonfio(*f)
        bm.from_mesh(mesh)
        bpy.data.meshes.remove(mesh)
    for b in palle:
        chunk(bm, *b)
    for t in tubi:
        k.add_tube(bm, t)
    s = Corpo(bm)
    zs = [v.co.z for v in bm.verts]
    lo, hi = min(zs), max(zs)
    top, low = (rgb(c) for c in monsters.COLORS[color])
    k.LID[0], k.LID[1] = top * 0.9, low
    o = k.link("scarabocchio", k.mesh_of(bm))
    m = o.modifiers.new("r", "REMESH")
    m.mode, m.voxel_size = "VOXEL", voxel
    q = o.modifiers.new("s", "SMOOTH")
    q.factor, q.iterations = 0.5, 6
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    mesh = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    o.modifiers.clear()
    o.data = k.smooth(mesh)

    def paint(p, n):
        c = motivo(p, n) if motivo else None
        if c is None:
            return mix(low, top, step(-0.25, 0.45, (p.z - lo) / (hi - lo)))
        return rgb(tinta(c)) if isinstance(c, str) else c
    k.paint(mesh, paint)
    pelle = k.skin("pelle")
    mesh.materials.clear()
    mesh.materials.append(pelle)
    s.lo, s.hi, s.o = lo, hi, o

    fx, fz, fs = faccia
    if occhi:
        es = OCCHI[occhi] if not isinstance(occhi, (list, tuple)) else occhi
        for i, e in enumerate(es):
            u, v, er = e[:3]
            p = s.front(fx + u * fs, fz + v * fs)
            q = open_[i] if isinstance(open_, (list, tuple)) else open_
            occhio(p, er * fs, V(look) + V((u * -0.15, 0, 0)), q, tilt * (-1 if u > 0.05 else 1 if u < -0.05 else 0), pelle, iris, pupil, lower)
            if ciglia is not None:
                a = math.radians(ciglia) * (1 if u > 0 else -1)
                w = er * fs * 0.95
                c = V((p.x, p.y - er * fs * 0.75, p.z + er * fs * 1.28))
                linee([[c + V((-w * math.cos(a), 0.08, -w * math.sin(a))), c, c + V((w * math.cos(a), 0.08, w * math.sin(a)))]], INK, 0.075 * fs)
    if umore:
        bocca(s, umore, fx, fz + bz * fs, bw * fs)
    if guance:
        for q in (-1, 1):
            gx, gz = fx + q * 0.82 * fs, fz - 0.48 * fs
            sulla(s, [[(gx + math.cos(i * 0.9) * 0.012 * i * fs, gz + math.sin(i * 0.9) * 0.01 * i * fs) for i in range(17)]], guance if isinstance(guance, str) else "ff6a9a", 0.03 * fs, 0.01, muto=True)
    if naso:
        ball("naso", s.front(fx, fz - 0.33 * fs), (0.17 * fs, 0.15 * fs, 0.14 * fs), flat(tinta(naso)))
    if capelli:
        rows = []
        for i in range(capelli):
            u = (i / max(1, capelli - 1) * 2 - 1) if capelli > 1 else 0
            a = s.top(fx + u * 0.5 * fs, -0.05)
            rows.append([a, a + V((u * 0.2, 0, 0.3)) * fs, a + V((u * 0.55 + 0.1 * (-1) ** i, 0, 0.55 + 0.1 * (i % 2))) * fs])
        linee(rows, arti if arti else INK, 0.055, glow=0)
    mani = [(q, p) for q, p in ((1, dx), (-1, sx)) if p] + [(1 if p[0] > fx else -1, p) for p in altre]
    for q, p in mani:
        z = lo + (hi - lo) * (p[4] if len(p) > 4 else spalla)
        a = s.lato(q, z)
        a.x -= q * 0.08
        braccio(a, p[:3], p[3], arti, r, piega, s_mano)
    if gambe:
        for q, f in zip((-1, 1), PIEDI[gambe] if isinstance(gambe, str) else gambe):
            f = V(f)
            a = s.sotto(fx * 0 + q * anca) + V((0, 0, 0.12))
            zam = [(*a, r), (*((a + f) / 2 + V((q * 0.08, -0.08 if gambe != "seduto" else -0.1, 0.05 if gambe != "seduto" else 0.35))), r), (*(f + V((0, 0.05, 0.14))), r)]
            tube("gamba", zam, flat(tinta(arti)), per=6, seg=12)
            if scarpe:
                ball("scarpa", f + V((q * 0.1, -0.16, 0.13)), (0.27, 0.36, 0.17), flat(tinta(scarpe)))
    return s


# motivi della pelle

def righe(color, passo=0.6, quanto=0.5, storte=0.0):
    return lambda p, n: color if (p.z + storte * p.x + 0.05 * math.sin(p.x * 5)) % passo < passo * quanto else None


def pois(color, passo=0.75, r=0.2, davanti=True):
    def f(p, n):
        j = round(p.z / passo)
        x = p.x + (passo / 2 if j % 2 else 0)
        return color if (x - round(x / passo) * passo) ** 2 + (p.z - j * passo) ** 2 < r * r else None
    return f


def sotto(z, color, onde=0.0):
    return lambda p, n: color if p.z < z + onde * math.sin(p.x * 6) else None


def pancia(color="panna", x=0.0, z=1.4, w=0.7, h=0.8):
    return lambda p, n: color if n.y < -0.1 and ((p.x - x) / w) ** 2 + ((p.z - z) / h) ** 2 < 1 else None


def insieme(*fns):
    def f(p, n):
        for q in fns:
            c = q(p, n)
            if c is not None:
                return c
    return f


# ---------------------------------------------------------------- segni: gesso, penna rossa, lineette

CIFRE = {
    "0": [[(0, .5), (-.27, .2), (-.25, -.25), (0, -.5), (.27, -.2), (.24, .25), (0, .5)]], "1": [[(-.2, .22), (.06, .5)], [(.06, .5), (.04, -.5)]],
    "2": [[(-.25, .25), (0, .5), (.25, .22), (0, -.15), (-.27, -.48)], [(-.27, -.48), (.28, -.46)]], "3": [[(-.22, .42), (.08, .5), (.2, .24), (-.05, .03)], [(-.05, .03), (.27, -.2), (.05, -.5), (-.25, -.38)]],
    "4": [[(.05, .5), (-.28, -.12)], [(-.28, -.12), (.3, -.1)], [(.13, .15), (.1, -.5)]], "5": [[(.25, .48), (-.18, .46)], [(-.18, .46), (-.22, .06)], [(-.22, .06), (.12, .12), (.27, -.18), (.05, -.48), (-.25, -.38)]],
    "6": [[(.2, .5), (-.15, .2), (-.26, -.2), (0, -.5), (.25, -.25), (.05, .02), (-.22, -.15)]], "7": [[(-.27, .45), (.27, .47)], [(.27, .47), (-.05, -.5)]],
    "8": [[(0, .02), (-.22, .25), (0, .5), (.22, .25), (0, .02), (-.27, -.24), (0, -.5), (.27, -.24), (0, .02)]], "9": [[(.23, .2), (0, .02), (-.23, .25), (0, .5), (.23, .25), (.18, -.15), (-.05, -.5)]],
    "+": [[(-.25, 0), (.25, 0)], [(0, .25), (0, -.25)]], "-": [[(-.25, 0), (.25, 0)]], "=": [[(-.25, .12), (.25, .12)], [(-.25, -.12), (.25, -.12)]], "x": [[(-.18, .18), (.18, -.18)], [(-.18, -.18), (.18, .18)]],
    ":": [[(0, .18), (0, .14)], [(0, -.14), (0, -.18)]], "/": [[(-.2, -.5), (.2, .5)]], "?": [[(-.24, .22), (-.05, .5), (.24, .3), (.02, 0), (0, -.18)], [(0, -.44), (0, -.48)]], "!": [[(0, .5), (0, -.16)], [(0, -.44), (0, -.48)]],
    "%": [[(-.25, -.45), (.25, .45)], [(-.2, .42), (-.3, .28), (-.16, .2), (-.08, .34), (-.2, .42)], [(.2, -.2), (.08, -.32), (.2, -.45), (.3, -.32), (.2, -.2)]],
    "r": [[(-.35, .05), (-.2, -.02)], [(-.2, -.02), (-.05, -.5)], [(-.05, -.5), (.08, .5)], [(.08, .5), (.45, .5)]], "X": [[(-.38, .42), (.38, -.42)], [(-.38, -.42), (.38, .42)]], "v": [[(-.35, .05), (-.1, -.4)], [(-.1, -.4), (.42, .5)]],
    "|": [[(0, .5), (0, -.5)]], " ": [],
}


def scritta(at, testo, size=1.0, color=WHITE, r=0.06, rot=(0, 0, 0), parent=None, muto=True, seed=1, passo=0.72):
    """Cifre e segni scritti a mano, rivolti verso -Y e centrati in `at`. `r` è già in unità della scena."""
    rng = random.Random(seed)
    rows = []
    for i, c in enumerate(testo):
        x0, z0 = (i - (len(testo) - 1) / 2) * passo, rng.uniform(-0.05, 0.05)
        rows += [[((x0 + x) * size, (z0 + z) * size) for x, z in row] for row in CIFRE[c]]
    return linee(rows, color, r, parent, muto, at=at, rot=rot)


def campitura(color, x0=-2.6, x1=2.6, z0=0.6, z1=6.6, y=2.5, r=0.24, passo=0.44, tilt=0.45, seed=1):
    """Uno zigzag di pastello sul foglio, per far staccare la creatura."""
    rng = random.Random(seed)
    pts, x, su = [], x0, True
    while x < x1:
        q = rng.uniform(-0.25, 0.25)
        pts.append((x + (tilt if su else -tilt), y, (z1 if su else z0) + q))
        x, su = x + passo / 2, not su
    linee([[a, b] for a, b in zip(pts, pts[1:])], color, r, muto=True, mat=sf(tinta(color), 1), seg=10)


def lineette(at, angoli, vicino, lontano, color=PENCIL, r=0.055, y=0.0):
    x, y0, z = at
    linee([[(x + math.cos(a) * vicino, y0 + y, z + math.sin(a) * vicino), (x + math.cos(a) * lontano, y0 + y, z + math.sin(a) * lontano)] for a in map(math.radians, angoli)], color, r, muto=True)


def scie(rows, color=PENCIL, y=-1.0, r=0.05):
    """Le righe della corsa: (x da, x a, z)."""
    linee([[(a, y, z), (b, y, z)] for a, b, z in rows], color, r, muto=True)


def zeta(at, size=1.0, color=BLUE, n=3):
    x, y, z = at
    rows = []
    for i in range(n):
        q, cx, cz = size * (0.15 + 0.06 * i), x + i * 0.42 * size, z + i * 0.5 * size
        rows += [[(cx - q, y, cz + q), (cx + q, y, cz + q)], [(cx + q, y, cz + q), (cx - q, y, cz - q)], [(cx - q, y, cz - q), (cx + q, y, cz - q)]]
    linee(rows, color, 0.06 * size, muto=True)


def ghirigoro(at, r=1.0, giri=9, color=PENCIL, seed=1, spesso=0.05, sz=1.0, muto=True, glow=1):
    """Lo scarabocchio vero: una matassa di tratti."""
    rng = random.Random(seed)
    pts = []
    for i in range(giri * 8):
        a = i * math.tau / 8
        q = r * (0.55 + 0.45 * math.sin(i * 0.37 + rng.uniform(0, 0.7)))
        pts.append((at[0] + math.cos(a + i * 0.05) * q, at[1] + rng.uniform(-0.06, 0.06), at[2] + math.sin(a) * q * sz))
    return linee([pts], color, spesso, muto=muto, per=3, seg=6, glow=glow)


def gocce(spots, size=1.0, color="58c8f7"):
    for x, y, z in spots:
        pezzo(gira(liscio([(0, 0.5), (0.2, 0.05), (0.16, -0.22), (0, -0.3), (-0.16, -0.22), (-0.2, 0.05)], 4), s=size), color, (x, y, z), t=0.1)


def cuori(spots, color=RED):
    for x, y, z, s in spots:
        pezzo(gira(liscio([(0, 0.35), (0.35, 0.62), (0.68, 0.35), (0.5, -0.1), (0, -0.62), (-0.5, -0.1), (-0.68, 0.35), (-0.35, 0.62)], 5), s=s), color, (x, y, z), t=0.12)


def stelle(spots, color=YELLOW):
    for x, y, z, s in spots:
        pezzo(raggi(5, 0.42, 1.0, morbido=False), color, (x, y, z), size=s, t=0.12 / s)


def note(spots, color=PENCIL):
    for x, y, z, s in spots:
        for q in (0, 0.5):
            ball("nota", (x + q * s, y, z), (0.18 * s, 0.1, 0.14 * s), flat(tinta(color)))
        linee([[(x + 0.15 * s, y, z), (x + 0.15 * s, y, z + 0.75 * s)], [(x + 0.65 * s, y, z), (x + 0.65 * s, y, z + 0.8 * s)], [(x + 0.12 * s, y, z + 0.75 * s), (x + 0.68 * s, y, z + 0.8 * s)]], color, 0.055 * s, glow=0)


def fumo(at, size=1.0, color=WHITE, seed=1):
    """Una nuvoletta di polvere disegnata."""
    pezzo(gira(nuvola_pts(seed), s=size), color, at, t=0.3, R=0.25)


def nuvola_pts(seed=1, n=9, sz=0.62):
    """Una nuvola: tanti archi tondi in giro."""
    rng = random.Random(seed)
    pts = []
    for i in range(n):
        big = rng.uniform(0.2, 0.36)
        for j in range(7):
            a, r = (i + j / 7) * math.tau / n, 0.84 + big * math.sin(math.pi * j / 7) ** 0.7
            pts.append((math.cos(a) * r, math.sin(a) * r * sz))
    return pts


def pozza(x, y, r, color="58c8f7", seed=1, lunga=0.62):
    """Una pozza per terra, vista dalla camera."""
    return pezzo(raggi(8, r * 0.78, r, sz=lunga, wob=0.1, seed=seed), color, (x, y, 0.04), (-90, 0, 0), t=0.05)


# ---------------------------------------------------------------- l'astuccio e lo zaino

def matitona(at, rot=(0, 0, 0), size=1.0, color="giallo", lunga=3.0, rotta=False, gomma=True, parent=None):
    """Una matita con la punta nell'origine e il corpo verso +Z."""
    t = empty(at, rot, size)
    t.parent = parent
    c, d = monsters.COLORS.get(color, (color, color))
    if rotta:
        linee([[(0.03, 0, 0.45), (0.25, 0, 0.3), (0.1, 0, 0.1), (0.35, 0, -0.1)]], PENCIL, 0.05, t, glow=0)
        lathe("punta", [(0.1, 0.42), (0.32, 0.78), (0, 0.78)], flat("ffdba6"), parent=t, seg=12)
    else:
        lathe("mina", [(0, 0), (0.12, 0.26), (0, 0.26)], flat("4a4a60" if color in ("giallo", "grafite") else c), parent=t, seg=12)
        lathe("punta", [(0.12, 0.26), (0.32, 0.78), (0, 0.78)], flat("ffdba6"), parent=t, seg=12)
    lathe("legno", [(0, 0.76), (0.33, 0.78), (0.33, 0.78 + lunga), (0, 0.78 + lunga)], flat(c), parent=t, seg=6)
    if gomma:
        lathe("ghiera", [(0.35, 0.78 + lunga), (0.35, 1.05 + lunga), (0, 1.05 + lunga)], flat("c9cfe0"), parent=t, seg=16)
        lathe("gomma", [(0.33, 1.05 + lunga), (0.33, 1.32 + lunga), (0.2, 1.45 + lunga), (0, 1.47 + lunga)], flat("ff8fae"), parent=t, seg=16)
    return t


def penna(at, rot=(0, 0, 0), size=1.0, color=BLUE, lunga=2.2, parent=None):
    t = empty(at, rot, size)
    t.parent = parent
    lathe("punta", [(0, 0), (0.05, 0.02), (0.14, 0.36), (0, 0.36)], flat("c9cfe0"), parent=t, seg=16)
    lathe("fusto", [(0, 0.34), (0.17, 0.36), (0.19, 0.34 + lunga), (0, 0.34 + lunga)], flat(tinta(color)), parent=t, seg=16)
    lathe("tappo", [(0.2, 0.34 + lunga), (0.2, 0.6 + lunga), (0, 0.62 + lunga)], flat(INK), parent=t, seg=16)
    return t


def foglio(at, rot=(0, 0, 0), size=1.0, segni="righe", w=1.0, h=1.35, voto=None, color=WHITE, parent=None, seed=1, ink=BLUE):
    """Un compito. segni: righe, conti, quadretti, niente; voto: una cifra in rosso."""
    rng = random.Random(seed)
    t = empty(at, rot, size)
    t.parent = parent
    pezzo(quadro(w, h, storto=0.03, tondi=0.03, seed=seed), color, t=0.05, parent=t)
    if segni == "righe":
        linee([[(-w * 0.38 + q * w * 0.76 / 5, -0.04, h * 0.34 - i * 0.2 + rng.uniform(-0.03, 0.03)) for q in range(6 - (i % 3 == 2) * 2)] for i in range(int(h * 0.75 / 0.2))], ink, 0.024, t, True)
    elif segni == "conti":
        for i, c in enumerate(("2+2=5", "3x3=6", "7-9=1")[:int(h / 0.42)]):
            scritta((-0.05, -0.05, h * 0.32 - i * 0.38), c, 0.26, ink, 0.022, parent=t, seed=i, passo=0.8)
    elif segni == "quadretti":
        linee([[(x, -0.035, -h * 0.47), (x, -0.035, h * 0.47)] for x in (-0.3, -0.1, 0.1, 0.3)] + [[(-w * 0.47, -0.035, z), (w * 0.47, -0.035, z)] for z in (-0.5, -0.3, -0.1, 0.1, 0.3, 0.5)], "9cc0ec", 0.014, t, True)
    if voto:
        scritta((0.02, -0.08, -0.1), voto, 0.75, RED, 0.06, parent=t, rot=(0, 8, 0))
    return t


def quaderno(at, rot=(0, 0, 0), size=1.0, color=RED, aperto=False, etichetta=True, parent=None, w=1.25, h=1.65):
    """Un quaderno chiuso, con l'etichetta, o aperto verso chi guarda."""
    t = empty(at, rot, size)
    t.parent = parent
    if aperto:
        for q in (-1, 1):
            u = empty((0, 0, 0), (0, 0, q * 14))
            u.parent = t
            pezzo(quadro(w, h, (q * w / 2, 0), tondi=0.05), color, (0, 0.06, 0), t=0.05, parent=u)
            pezzo(quadro(w * 0.94, h * 0.94, (q * w * 0.49, 0), tondi=0.03), WHITE, t=0.06, parent=u)
            linee([[(q * w * 0.12, -0.05, z), (q * w * 0.85, -0.05, z)] for z in (0.5, 0.25, 0, -0.25, -0.5)], "7fa8e8", 0.02, u, True)
        return t
    pezzo(quadro(w, h, tondi=0.08), color, t=0.16, parent=t)
    pezzo(quadro(0.12, h, (-w / 2 + 0.08, 0), tondi=0.03), INK, (0, -0.02, 0), t=0.16, parent=t)
    if etichetta:
        pezzo(quadro(w * 0.6, h * 0.26, (0.06, h * 0.2), tondi=0.05), WHITE, (0, -0.09, 0), t=0.05, parent=t)
        linee([[(-0.18, -0.13, h * 0.23), (0.3, -0.13, h * 0.23)], [(-0.18, -0.13, h * 0.15), (0.2, -0.13, h * 0.15)]], PENCIL, 0.02, t, True)
    return t


def libri(at, n=4, size=1.0, seed=1, colors=(RED, "2fa8e0", YELLOW, "43bf5e", "a066f2", "ff8f2e"), rot=0):
    rng = random.Random(seed)
    t = empty(at, (0, 0, rot), size)
    z = 0
    for i in range(n):
        h, w, a, c = rng.uniform(0.26, 0.42), rng.uniform(1.3, 1.65), rng.uniform(-10, 10), colors[(i + seed) % len(colors)]
        box("pagine", (w * 0.96, 1.0, h * 0.75), flat("fff6dc"), (0.03, -0.02, z + h / 2), (0, 0, a), 0.02, t)
        for q in (0.06, h - 0.06):
            box("copertina", (w, 1.08, 0.1), flat(c), (0, 0, z + q), (0, 0, a), 0.02, t)
        z += h
    return t


def aereo(at, rot=(0, 0, 0), size=1.0, color=WHITE, sotto_="b8cdf2"):
    """Un aeroplanino di carta con la punta verso +X."""
    t = empty(at, rot, size)
    pezzo([(1.15, 0.02), (-0.9, 0.75), (-0.6, 0.08)], color, (0, 0.06, 0), t=0.06, parent=t)
    pezzo([(1.15, 0), (-0.6, 0.1), (-0.8, -0.55), (-0.45, -0.3)], sotto_, (0, -0.04, 0), t=0.06, parent=t)
    pezzo([(1.15, 0), (-0.45, -0.3), (-0.95, -0.05), (-0.62, 0.12)], color, (0, -0.12, 0), t=0.06, parent=t)
    return t


def barchetta(at, size=1.0, rot=(0, 0, 0), color=WHITE, segni=None):
    """La barchetta, o il cappello, di carta."""
    t = empty(at, rot, size)
    pezzo([(-0.62, 0.35), (0.62, 0.35), (0, 1.35)], color, (0, 0.05, 0), t=0.12, parent=t)
    pezzo([(-1.0, 0), (1.0, 0), (1.15, 0.5), (0, 0.42), (-1.15, 0.5)], color, (0, -0.06, 0), t=0.2, parent=t)
    linee([[(-0.9, -0.18, 0.12), (0.9, -0.18, 0.12)]], "9cc0ec", 0.022, t, True)
    if segni:
        scritta((0, -0.05, 0.78), segni, 0.42, RED, 0.05, parent=t)
    return t


def mela(at, size=1.0, rot=(0, 0, 0), morso=False, color=RED, parent=None):
    t = empty(at, rot, size)
    t.parent = parent
    pts = [(0, 0.42), (0.38, 0.58), (0.68, 0.3), (0.62, -0.2), (0.32, -0.58), (0, -0.48), (-0.32, -0.58), (-0.62, -0.2), (-0.68, 0.3), (-0.38, 0.58)]
    if morso:
        pts = pts[:2] + [(0.52, 0.42), (0.3, 0.28), (0.42, 0.1), (0.26, -0.05), (0.52, -0.22), (0.5, -0.38)] + pts[4:]
        pezzo(liscio(pts, 4), "fff3c4", t=0.4, R=0.3, parent=t)
        pezzo(gira(liscio(pts, 4), (-0.09, 0), 0.97), color, (0, -0.08, 0), t=0.45, R=0.3, parent=t)
    else:
        pezzo(liscio(pts, 5), color, t=0.8, R=0.5, parent=t)
    linee([[(0, 0, 0.4), (0.08, 0, 0.75)]], "8a5a2a", 0.05, t, glow=0)
    pezzo(liscio([(0.06, 0.6), (0.3, 0.85), (0.6, 0.8), (0.35, 0.6)], 4), GREEN, t=0.08, parent=t)
    return t


def mappamondo(at, size=1.0, rot=(0, 0, 0), base=True, giro=0, terre=True):
    """Il globo ha il centro nell'origine, raggio 1."""
    t = empty(at, rot, size)
    o = ball("mare", (0, 0, 0), 1.0, flat("4ab4f2"))
    o.parent = t
    if terre:
        s = Corpo(_bm(o.data))
        for i, (x, z, rx, rz) in enumerate(((-0.42, 0.35, 0.3, 0.26), (-0.28, -0.4, 0.17, 0.3), (0.32, 0.12, 0.24, 0.42), (0.5, 0.58, 0.26, 0.14), (0.55, -0.5, 0.18, 0.12))):
            toppa(s, tondo(rx, rz, (x, z), 0.25, 8, i + 2, giro), "6fce4a", 0.01).parent = t
    if base:
        tube("arco", [(math.sin(math.radians(a)) * 1.18, 0, math.cos(math.radians(a)) * 1.18, 0.07) for a in range(20, 201, 20)], flat(GOLD), seg=10).parent = t
        lathe("piede", [(0, -1.75), (0.65, -1.75), (0.55, -1.55), (0.1, -1.5), (0.1, -1.1), (0, -1.1)], flat("b8703a"), parent=t)
    return t


def _bm(mesh):
    bm = bmesh.new()
    bm.from_mesh(mesh)
    return bm


def cartaccia(at, r=0.4, color=WHITE, seed=1):
    """Una palla di carta appallottolata."""
    rng = random.Random(seed)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r)
    for v in bm.verts:
        v.co *= rng.uniform(0.78, 1.12)
    o = k.link("cartaccia", k.mesh_of(bm), flat(color))
    o.data.shade_flat()
    o.location = at
    return o


def zaino(at, size=1.0, color="viola", rot=(0, 0, 0), aperto=False, tasca="giallo", parent=None):
    """Uno zaino visto di fronte, fondo nell'origine."""
    t = empty(at, rot, size)
    t.parent = parent
    pezzo(quadro(1.7, 1.9, (0, 0.95), 0.05, 0.5), color, t=0.95, R=0.4, parent=t)
    pezzo(quadro(1.15, 0.75, (0, 0.5), 0.03, 0.2), tasca, (0, -0.42, 0), t=0.4, R=0.2, parent=t)
    linee([[(-0.4, -0.68, 0.7), (0.4, -0.68, 0.7)]], INK, 0.04, t)
    linee([[(-0.25, 0, 1.85), (-0.2, 0, 2.15), (0.2, 0, 2.15), (0.25, 0, 1.85)]], INK, 0.07, t, glow=0)
    if not aperto:
        linee([[(-0.68, -0.44, 1.25), (0, -0.52, 1.35), (0.68, -0.44, 1.25)]], INK, 0.04, t)
    return t


def pallone(at, r=0.6, colors=(WHITE, RED)):
    o = ball("pallone", at, r, k.skin("pallone"))
    a, b = (rgb(tinta(c)) for c in colors)
    c = V(at)
    k.paint(o.data, lambda p, n: b if math.sin(math.atan2((p - c).x, -(p - c).y) * 3 + (p - c).z * 1.2) > 0.1 else a)
    return o


def campanella(at, size=1.0, rot=(0, 0, 0), color=GOLD, parent=None):
    """La campanella della scuola, con la cima nell'origine."""
    t = empty(at, rot, size)
    t.parent = parent
    lathe("campana", [(0, 0), (0.28, -0.05), (0.42, -0.4), (0.5, -0.8), (0.75, -1.1), (0.75, -1.22), (0, -1.15)], flat(color), parent=t)
    ball("batacchio", (0, 0, -1.28), 0.19, flat("8a5a2a")).parent = t
    tube("anello", [(0.18 * math.cos(i * math.tau / 10), 0, 0.12 + 0.18 * math.sin(i * math.tau / 10), 0.05) for i in range(11)], flat("8a5a2a"), per=2, seg=8).parent = t
    return t


def orologio(at, r=0.9, ore=12, minuti=55, rot=(0, 0, 0), color=RED, parent=None):
    t = empty(at, rot, r)
    t.parent = parent
    pezzo(tondo(1, wob=0.03), color, t=0.3, parent=t)
    pezzo(tondo(0.82, wob=0.02), WHITE, (0, -0.1, 0), t=0.2, parent=t)
    linee([[(math.sin(a) * 0.62, -0.22, math.cos(a) * 0.62), (math.sin(a) * 0.74, -0.22, math.cos(a) * 0.74)] for a in (i * math.tau / 12 for i in range(12))], INK, 0.035, t, True)
    linee([[(0, -0.25, 0), (math.sin(a) * q, -0.25, math.cos(a) * q)] for a, q in ((math.radians(ore * 30 + minuti / 2), 0.36), (math.radians(minuti * 6), 0.58))], INK, 0.06, t, True)
    return t


def cartello(at, segno="X", rot=(0, 0, 0), size=1.0, color=WHITE, ink=RED, asta=2.2, w=1.5, h=1.1):
    """Un cartello su un bastone, con un segno a mano. L'origine è al centro del cartello."""
    t = empty(at, rot, size)
    if asta:
        tube("asta", [(0, 0.05, 0, 0.07), (0, 0.05, -h / 2 - asta, 0.07)], flat(WOOD), per=2, seg=10).parent = t
    pezzo(quadro(w, h, storto=0.05, tondi=0.08), color, t=0.1, parent=t)
    if segno:
        scritta((0, -0.09, 0), segno, h * 0.72, ink, 0.075, parent=t)
    return t


def sole_faccia(at, r=0.9, umore="riso", color="giallo", occhiali=False, look=(0.3, -1, -0.3)):
    """Il sole all'angolo del foglio, con la sua faccia."""
    x, y, z = at
    pezzo(raggi(11, r * 1.15, r * 1.6, rot=5, wob=0.05), "ffb02a", (x, y + 0.1, z), t=0.1)
    with posed(at):
        pts = tondo(r, wob=0.03)
        o = pezzo(pts, color, t=0.5, R=0.4)
        s = Corpo(_bm(o.data))
        if occhiali:
            linee([[(-0.6 * r, -0.4, 0.22 * r), (0.6 * r, -0.4, 0.22 * r)]], INK, 0.05)
            for q in (-1, 1):
                pezzo(tondo(0.27 * r, 0.22 * r, (q * 0.34 * r, 0.12 * r)), INK, (0, -0.4, 0), t=0.1)
        else:
            for q in (-1, 1):
                occhio(s.front(q * 0.34 * r, 0.15 * r), 0.24 * r, look, 0.95)
        bocca(s, umore, 0, -0.35 * r, 0.42 * r)


# ---------------------------------------------------------------- le comparse

def amico(at, size=1.0, color="azzurro", forma="tondo", umore="oh", look=(0, -1, 0), open_=0.95, rot=0, gambe=True, su=False, occhi=2, seed=1, capelli=0):
    """Uno scarabocchino di contorno: sagoma piccola, occhi, bocca e gli stecchini."""
    with posed(at, (0, rot, 0), size):
        z = 1.05
        pts = {"tondo": tondo(0.62, 0.6, (0, z), 0.07, seed=seed), "quadro": quadro(1.1, 1.2, (0, z), 0.08, 0.15, seed), "goccia": liscio([(0, z + 0.95), (0.35, z + 0.2), (0.6, z - 0.25), (0.3, z - 0.62), (-0.3, z - 0.62), (-0.6, z - 0.25), (-0.35, z + 0.2)], 5),
               "triangolo": liscio([(0, z + 0.8), (0.28, z + 0.2), (0.75, z - 0.55), (0, z - 0.6), (-0.75, z - 0.55), (-0.28, z + 0.2)], 5), "stella": raggi(5, 0.45, 0.85, (0, z)), "macchia": raggi(8, 0.5, 0.78, (0, z), wob=0.12, seed=seed)}[forma]
        o = pezzo(pts, color, t=0.7, R=0.4)
        k.LID[0], k.LID[1] = (rgb(c) for c in monsters.COLORS[color])
        s = Corpo(_bm(o.data))
        for u, v, r in OCCHI[occhi]:
            occhio(s.front(u * 0.6, z + 0.12 + v * 0.6), r * 0.62, look, open_, lid=k.skin("palpebra") if not isinstance(open_, str) and open_ < 0.9 else None)
        if umore:
            bocca(s, umore, 0, z - 0.28, 0.27)
        if gambe:
            linee([[(q * 0.25, 0, z - 0.5), (q * 0.27, -0.03, 0.05)] for q in (-1, 1)] + [[(q * 0.24, 0, 0.05), (q * 0.45, -0.12, 0.05)] for q in (-1, 1)], PENCIL, 0.06, glow=0)
        linee([[(q * 0.52, 0, z - 0.1), (q * 0.78, -0.05, z + (0.1 if su else -0.35)), (q * 0.95, -0.08, z + (0.6 if su else -0.5))] for q in (-1, 1)], PENCIL, 0.06, glow=0)
        if capelli:
            linee([[(u * 0.3, 0, z + 0.5), (u * 0.5, 0, z + 0.85)] for u in (i / max(1, capelli - 1) * 2 - 1 for i in range(capelli))], PENCIL, 0.05, glow=0)


def verme(points, r=0.2, color="rosa", look=(0, -1, 0), umore="riso"):
    """Un vermetto lungo i punti (x, y, z), con la testa sull'ultimo."""
    tube("verme", [(*p, r) for p in points], flat(tinta(color)))
    x, y, z = points[-1]
    ball("testa", (x, y, z), r * 1.35, flat(tinta(color)))
    for q in (-1, 1):
        occhio((x + q * r * 0.6, y - r * 1.0, z + r * 0.4), r * 0.62, look)
    linee([[(x - r * 0.5, y - r * 1.35, z - r * 0.35), (x, y - r * 1.4, z - r * 0.6), (x + r * 0.5, y - r * 1.35, z - r * 0.35)]], INK, r * 0.14)


def uccello(at, size=1.0, color="azzurro", rot=0, ali="giu", look=(0, -1, 0), umore=0.95):
    """Un uccellino tondo col becco."""
    with posed(at, (0, rot, 0), size):
        o = pezzo(liscio([(0, 0.75), (0.45, 0.6), (0.6, 0.15), (0.42, -0.35), (0, -0.5), (-0.42, -0.35), (-0.6, 0.15), (-0.45, 0.6)], 5), color, t=0.8, R=0.5)
        s = Corpo(_bm(o.data))
        for q in (-1, 1):
            occhio(s.front(q * 0.24, 0.32), 0.19, look, umore)
            z = {"giu": -0.15, "su": 0.75}[ali]
            pezzo(liscio([(q * 0.5, 0.25), (q * 0.9, z + 0.25), (q * 1.0, z), (q * 0.7, z * 0.5 - 0.1), (q * 0.45, -0.05)], 4), monsters.COLORS[color][1], t=0.14)
        lathe("becco", [(0, 0), (0.15, 0), (0, 0.36)], flat("ff8f2e"), s.front(0, 0.08, -0.05), (90, 0, 0), seg=10)
        linee([[(q * 0.15, 0, -0.45), (q * 0.17, -0.02, -0.75)] for q in (-1, 1)], "ff8f2e", 0.05, glow=0)
        linee([[(0, 0, 0.72), (0.05, 0, 0.95)], [(0.05, 0, 0.72), (0.2, 0, 0.92)]], PENCIL, 0.04, glow=0)


# ---------------------------------------------------------------- i luoghi

def stanza(muro="cfe6fb", pavimento="f6dcae", zoccolo=None, y=4.6, righe_=None):
    """Una parete e un pavimento; zoccolo: (colore, altezza) della fascia bassa."""
    box("pavimento", (40, 26, 0.2), sf(pavimento), (0, 0, -0.1), bevel=0.01)
    box("parete", (40, 0.3, 24), sf(muro), (0, y + 0.15, 12), bevel=0.01)
    if zoccolo:
        box("zoccolo", (40, 0.16, zoccolo[1]), sf(zoccolo[0]), (0, y - 0.06, zoccolo[1] / 2), bevel=0.02)
    if righe_:
        for i in range(-5, 6):
            box("asse", (0.06, 16, 0.02), sf(righe_), (i * 1.3, -2, 0.01), bevel=0.005)


def finestra(at=(2.0, 4.5, 5.6), w=1.9, h=2.3, cielo_="8fd6fb", telaio="ffffff", cosa=None):
    x, y, z = at
    box("telaio", (w + 0.3, 0.16, h + 0.3), sf(telaio), at, bevel=0.03)
    box("vetro", (w, 0.18, h), sf(cielo_, 1), (x, y - 0.03, z), bevel=0.01)
    if cosa == "sole":
        zitto(ball("sole", (x + w * 0.2, y - 0.1, z + h * 0.2), (0.4, 0.05, 0.4), flat("ffc81e", glow=1)))
        lineette((x + w * 0.2, y - 0.15, z + h * 0.2), range(0, 360, 45), 0.5, 0.72, "ffb01e")
    elif cosa == "pioggia":
        rng = random.Random(3)
        linee([[(x + a, y - 0.15, z + b), (x + a - 0.1, y - 0.15, z + b - 0.35)] for a, b in ((rng.uniform(-w * 0.4, w * 0.4), rng.uniform(-h * 0.25, h * 0.45)) for _ in range(12))], "3f78f5", 0.03, muto=True)
    elif cosa == "luna":
        zitto(ball("luna", (x + w * 0.15, y - 0.1, z + h * 0.15), (0.42, 0.05, 0.42), flat("ffe98a", glow=1)))
    box("montante", (0.1, 0.24, h), sf(telaio), at, bevel=0.01)
    box("traversa", (w, 0.24, 0.1), sf(telaio), at, bevel=0.01)


def banco(at=(0, 0, 0), size=1.0, color="ffbf5e", w=2.6, rot=(0, 0, 0), h=1.5, segni=True):
    """Un banco: il piano sta a z = h."""
    t = empty(at, rot, size)
    box("piano", (w, 1.3, 0.2), flat(color), (0, 0, h - 0.1), parent=t, bevel=0.05)
    box("sottobanco", (w * 0.88, 1.05, 0.34), flat("d98f3c"), (0, 0.08, h - 0.36), parent=t, bevel=0.03)
    for q in (-1, 1):
        for y in (-0.5, 0.5):
            tube("gamba", [(q * (w / 2 - 0.16), y, h - 0.2, 0.07), (q * (w / 2 - 0.08), y, 0, 0.07)], flat("5f7fae"), per=2, seg=10).parent = t
    return t


def sedia(at, size=1.0, color="43bf5e", rot=(0, 0, 0)):
    t = empty(at, rot, size)
    box("sedile", (1.2, 1.0, 0.12), flat(color), (0, 0, 0.95), parent=t, bevel=0.05)
    box("schienale", (1.2, 0.12, 0.6), flat(color), (0, 0.45, 2.0), parent=t, bevel=0.06)
    for x in (-0.48, 0.48):
        tube("gamba", [(x, 0.45, 0, 0.06), (x, 0.45, 2.2, 0.06)], flat("5f7fae"), per=2, seg=8).parent = t
        tube("gamba", [(x, -0.4, 0, 0.06), (x, -0.4, 0.95, 0.06)], flat("5f7fae"), per=2, seg=8).parent = t
    return t


def aula(muro="ffe9a8", pavimento="f2c78e", finestra_="sole", cartina=True, zoccolo="8fd0b0", fila=True):
    """L'aula vista dall'ultimo banco: finestra, cartina, i banchi davanti."""
    stanza(muro, pavimento, (zoccolo, 1.9))
    if finestra_:
        finestra((2.15, 4.5, 5.7), cosa=finestra_, cielo_="6f86d8" if finestra_ == "luna" else "a9bfe0" if finestra_ == "pioggia" else "8fd6fb")
    if cartina:
        box("cartina", (2.5, 0.08, 1.9), sf("9ad8f8"), (-2.1, 4.4, 5.8), bevel=0.01)
        for i, (x, z, r) in enumerate(((-2.7, 6.0, 0.36), (-2.0, 5.5, 0.44), (-1.5, 6.2, 0.3))):
            pezzo(tondo(r, r * 0.8, wob=0.3, seed=i + 1), "7ed05a", (x, 4.33, z), t=0.04, mat=sf("7ed05a"))
        for z in (4.8, 6.8):
            tube("bastone", [(-3.45, 4.35, z, 0.07), (-0.75, 4.35, z, 0.07)], sf(WOOD), per=2, seg=8)
    if fila:
        for x in (-3.0, 3.0):
            banco((x, 2.6, 0), 0.85)


def lavagna(formule=(("2+2=5", 6.3), ("7x8=54", 5.2)), muro="ffd9a0", pavimento="d9b98a", x=0.0, w=6.0, h=3.6, z=4.9, y=4.4, size=0.8, gessi=True):
    """La parete con la lavagna; formule: (cifre, altezza[, x])."""
    stanza(muro, pavimento, ("c98a5a", 1.4))
    box("cornice", (w + 0.4, 0.2, h + 0.4), sf("c07a3a"), (x, y, z), bevel=0.04)
    box("lavagna", (w, 0.22, h), flat("2f7a62"), (x, y - 0.03, z), bevel=0.01)
    for i, f in enumerate(formule):
        scritta((f[2] if len(f) > 2 else x, y - 0.22, f[1]), f[0], size, "f8fff6", 0.05, seed=i + 1)
    if gessi:
        box("mensola", (w * 0.8, 0.4, 0.1), sf("c07a3a"), (x, y - 0.25, z - h / 2 - 0.12), bevel=0.02)
        for i, c in enumerate((WHITE, "ff9ac0", "ffe05a")):
            tube("gesso", [(x + 1.0 + i * 0.4, y - 0.35, z - h / 2 + 0.02, 0.07), (x + 1.3 + i * 0.4, y - 0.35, z - h / 2 + 0.02, 0.07)], flat(c), per=2, seg=8)


def corridoio(muro="bfe8d4", pavimento="f4e2b4", porte=("ff9a5a", "6fb0f5"), attaccapanni=True, quadri=False):
    """Il corridoio della scuola: porte, attaccapanni coi cappotti, mattonelle."""
    stanza(muro, pavimento, ("7cc4a4", 2.2))
    for i in range(-4, 5):
        for j in range(-4, 4):
            if (i + j) % 2:
                box("mattonella", (1.3, 1.3, 0.02), sf("e8a86a"), (i * 1.3, j * 1.3, 0.01), bevel=0.004)
    for x, c in zip((-3.0, 3.0), porte):
        if c:
            box("porta", (1.9, 0.14, 4.4), sf(c), (x, 4.5, 2.2), bevel=0.04)
            box("vetro", (0.9, 0.16, 1.0), sf("dff2fc"), (x, 4.46, 3.3), bevel=0.03)
            ball("maniglia", (x - 0.65 * (1 if x > 0 else -1), 4.36, 2.0), 0.13, sf(GOLD))
    if attaccapanni:
        box("asse", (3.4, 0.12, 0.3), sf(WOOD), (0, 4.5, 5.3), bevel=0.03)
        for x, c in ((-1.2, "f5665a"), (0.05, "5aa0f5"), (1.25, "ffcf3a")):
            pezzo(liscio([(-0.12, 0.1), (0.12, 0.1), (0.55, -0.4), (0.62, -1.9), (-0.62, -1.9), (-0.55, -0.4)], 4), c, (x, 4.3, 5.2), t=0.2, mat=sf(c))


def palestra(muro="ffd7b0", pavimento="f2b86a", canestro=True, spalliere=True):
    """La palestra: spalliere, canestro, le righe del campo."""
    stanza(muro, pavimento, ("5f9fe0", 1.7))
    for x0, y0, x1, y1, c in ((-9, 1.2, 9, 1.2, "ffffff"), (-2.0, -8, -2.6, 4, "3f78f5"), (2.0, -8, 2.6, 4, "f5483c")):
        zitto(tube("riga", [(x0, y0, 0.0, 0.07), (x1, y1, 0.0, 0.07)], sf(c, 1), per=2, seg=6))
    if spalliere:
        for x in (-3.4, -1.6):
            box("montante", (0.16, 0.2, 6.2), sf("c98a4a"), (x, 4.4, 3.6), bevel=0.02)
        for i in range(9):
            tube("piolo", [(-3.4, 4.35, 1.0 + i * 0.66, 0.08), (-1.6, 4.35, 1.0 + i * 0.66, 0.08)], sf("e0a45a"), per=2, seg=8)
    if canestro:
        box("tabellone", (2.3, 0.14, 1.6), sf("ffffff"), (2.1, 4.3, 6.2), bevel=0.04)
        box("riquadro", (0.9, 0.16, 0.7), sf("f5665a"), (2.1, 4.26, 6.0), bevel=0.02)
        tube("ferro", [(2.1 + math.cos(i * math.tau / 12) * 0.5, 3.75 + math.sin(i * math.tau / 12) * 0.45, 5.55, 0.06) for i in range(13)], flat("f5483c"), per=2, seg=8)
        linee([[(2.1 + q * 0.48, 3.6, 5.5), (2.1 + q * 0.28, 3.6, 4.8)] for q in (-1, -0.4, 0.2, 0.8)] + [[(2.1 - q * 0.48, 3.6, 5.5), (2.1 - q * 0.28, 3.6, 4.8)] for q in (-1, -0.4, 0.2, 0.8)], WHITE, 0.035)


def mensa(muro="d4f0b8", pavimento="ffe2ba", banco_=True):
    """La mensa: il bancone coi pentoloni e i vassoi."""
    stanza(muro, pavimento, ("ffb05a", 1.4))
    if banco_:
        box("bancone", (12, 1.0, 2.2), sf("8fc4f0"), (0, 3.7, 1.1), bevel=0.05)
        box("piano", (12, 1.2, 0.16), sf("e6ecf6"), (0, 3.65, 2.28), bevel=0.03)
        for x, c in ((-2.8, "f5665a"), (0.2, "ffcf3a"), (3.0, "6fd07a")):
            lathe("pentolone", [(0, 0), (0.75, 0), (0.8, 1.0), (0.7, 1.0), (0, 0.9)], sf("b4bfd6"), (x, 3.6, 2.36), seg=24)
            ball("pappa", (x, 3.6, 3.3), (0.68, 0.6, 0.3), sf(c))
        box("cappa", (13, 0.6, 1.1), sf("b4bfd6"), (0, 4.2, 7.2), bevel=0.05)


def cortile(cielo_="9adcfb", prato="9ddb6a", campana=False, scuola=True, albero=True):
    """Il cortile della ricreazione."""
    box("cielo", (60, 0.1, 40), sf(cielo_, 1), (0, 14, 12), bevel=0.01)
    box("prato", (60, 34, 0.2), sf(prato), (0, 0, -0.1), bevel=0.01)
    if scuola:
        box("scuola", (6.4, 1.0, 4.4), sf("ffb884"), (2.6, 9, 2.2), bevel=0.04)
        pezzo([(-3.7, 0), (3.7, 0), (2.6, 1.6), (-2.6, 1.6)], RED, (2.6, 8.7, 4.4), t=1.2, mat=sf("f07060"))
        for x in (0.6, 2.6, 4.6):
            box("finestra", (0.9, 0.1, 1.1), sf("d8f2ff"), (x, 8.45, 2.9), bevel=0.02)
    if albero:
        tube("tronco", [(-3.0, 6, 0, 0.42), (-3.05, 6, 1.8, 0.32), (-2.95, 6, 3.6, 0.26)], sf("b8753a"), seg=14)
        pezzo(gira(nuvola_pts(3, 9, 0.85), s=1.9), GREEN, (-3.0, 5.6, 4.9), t=0.8, R=0.5, mat=sf("5fc46a"))
    for x, z, s in ((0.4, 9.4, 1.1), (-4.6, 9.9, 0.8)):
        pezzo(gira(nuvola_pts(int(x * 5) + 9), s=s), WHITE, (x, 13, z), t=0.1, mat=sf("ffffff", 1))
    if campana:
        for i, (x, y) in enumerate(((0, -1.6), (-0.9, 0.6), (0.9, 0.6), (0, 2.8))):
            linee([[(x + a * 0.86, y + b * 1.05, 0.04), (x + c * 0.86, y + d * 1.05, 0.04)] for a, b, c, d in ((-1, -1, 1, -1), (1, -1, 1, 1), (1, 1, -1, 1), (-1, 1, -1, -1))], WHITE, 0.045, muto=True)
            scritta((x + (0.4 if not i else 0), y, 0.06), str(i + 1), 0.95, WHITE, 0.055, rot=(-90, 0, 0)).scale = (0.6, 1, 1.5)


def pagina(color="ffe27a", margine=True, doodle=True, y=3.0, **kw):
    """La pagina del quaderno: carta bianca, margine rosso, una campitura di pastello e i disegnini attorno."""
    box("foglio", (40, 0.2, 40), sf("fffffb", 1), (0, y + 0.4, 8), bevel=0.01)
    box("foglio", (40, 24, 0.2), sf("fffffb"), (0, 0, -0.12), bevel=0.01)
    if color:
        campitura(color, y=y, **kw)
    if margine:
        zitto(tube("margine", [(-2.95, y + 0.25, -2, 0.035), (-2.95, y + 0.25, 14, 0.035)], flat("ff6a6a", glow=1), per=2, seg=6))
    if doodle:
        linee([[(x + a, y, z + b) for a, b in q] for x, z, q in ((2.3, 7.0, [(math.cos(i * 0.8) * 0.055 * i, math.sin(i * 0.8) * 0.055 * i) for i in range(12)]), (-2.1, 7.4, [(-0.4, 0), (-0.2, 0.3), (0, 0), (0.2, 0.3), (0.4, 0)]))], BLUE, 0.04, muto=True)


def prato_disegnato(cielo_="8fdcfb", terra="8fd65a", montagne=True, casa=False):
    """Il paesaggio da prima elementare: due montagne, il prato, la casetta."""
    box("cielo", (60, 0.1, 40), sf(cielo_, 1), (0, 14, 12), bevel=0.01)
    box("prato", (60, 34, 0.2), sf(terra), (0, 0, -0.1), bevel=0.01)
    if montagne:
        for x, h, w, c in ((-3.8, 6.6, 4.2, "a58ae0"), (2.8, 7.8, 5.0, "8f9cf0")):
            pezzo([(-w, 0), (w, 0), (w * 0.1, h), (-w * 0.12, h * 0.97)], c, (x, 11, 0), t=0.3, mat=sf(c))
            pezzo([(-w * 0.36, h * 0.72), (-w * 0.12, h * 0.6), (0.02 * w, h * 0.72), (w * 0.2, h * 0.62), (w * 0.38, h * 0.72), (w * 0.1, h), (-w * 0.12, h * 0.97)], WHITE, (x, 10.8, 0), t=0.2, mat=sf("ffffff", 1))
    if casa:
        casetta((-2.7, 6.0, 0), 1.2)


def casetta(at, size=1.0, muro="ffd98a", tetto=RED):
    t = empty(at, (0, 0, 0), size)
    pezzo(quadro(2.0, 1.8, (0, 0.9), 0.05, 0.04), muro, t=0.5, parent=t, mat=sf(muro))
    pezzo([(-1.3, 1.75), (1.3, 1.75), (0.05, 2.9)], tetto, (0, -0.05, 0), t=0.6, parent=t, mat=sf(tetto))
    pezzo(quadro(0.5, 0.95, (0, 0.47), tondi=0.05), WOOD, (0, -0.3, 0), t=0.06, parent=t)
    for x in (-0.62, 0.62):
        pezzo(quadro(0.42, 0.42, (x, 1.15), tondi=0.04), "bfeaff", (0, -0.3, 0), t=0.06, parent=t)


def cameretta(muro="6a70c8", pavimento="b8a0d8", luna=True, letto=False):
    """La cameretta la sera prima: finestra con la luna, la lampada, i poster."""
    stanza(muro, pavimento, ("5058a8", 0.5))
    finestra((2.1, 4.5, 5.8), 1.9, 2.2, "3f4aa0", "f2e2c0", "luna" if luna else None)
    for x, z, c, s in ((-2.3, 6.2, "ffd25a", 1), (-2.5, 4.0, "ff9ac0", 0.75)):
        box("poster", (1.5 * s, 0.06, 1.9 * s), sf(c), (x, 4.45, z), (0, 4, 0), bevel=0.01)
        pezzo(raggi(5, 0.2, 0.5, morbido=False), WHITE, (x, 4.38, z), t=0.03, mat=sf("ffffff", 1))


def bagno(muro="d8f4f6", pavimento="b8dce8", porte=True):
    """I bagni della scuola: piastrelle, porte, lavandino."""
    stanza(muro, pavimento, ("7cd0d8", 2.4))
    linee([[(x, 4.38, 0), (x, 4.38, 12)] for x in (i * 0.9 - 4.5 for i in range(11))] + [[(-6, 4.38, z), (6, 4.38, z)] for z in (0.8 + i * 0.9 for i in range(11))], "ffffff", 0.025, muto=True)
    if porte:
        for x, c in ((-2.9, "ff9ac0"), (2.9, "8fb8ff")):
            box("porta", (2.2, 0.16, 5.0), sf(c), (x, 4.2, 3.1), bevel=0.04)
            ball("maniglia", (x - (0.8 if x > 0 else -0.8), 4.05, 2.9), 0.14, sf(GOLD))


def presidenza(muro="e8a0a8", pavimento="c89ad0", coppe=True):
    """L'ufficio del preside: carta da parati, coppe, tende."""
    stanza(muro, pavimento, ("a8586a", 2.0))
    for i in range(-3, 4):
        box("riga", (0.42, 0.04, 14), sf("f6c4c4"), (i * 1.4, 4.42, 9.0), bevel=0.005)
    if coppe:
        box("mensola", (6.4, 0.7, 0.16), sf("b8703a"), (0, 4.1, 6.9), bevel=0.03)
        for x, s in ((-2.2, 1.0), (-0.9, 0.7), (1.0, 0.8), (2.2, 1.05)):
            lathe("coppa", [(0, 0), (0.34, 0), (0.3, 0.12), (0.08, 0.3), (0.1, 0.5), (0.4, 0.85), (0.46, 1.35), (0, 1.3)], sf(GOLD), (x, 4.0, 7.0), seg=20).scale = (s,) * 3


def pullman(at, size=1.0, color="ffc52e", rot=(0, 0, 0), porta=True, luci=True):
    """Il pullman della gita, di fianco, disegnato col righello di un altro."""
    t = empty(at, rot, size)
    pezzo(quadro(5.4, 2.5, (0, 1.85), 0.08, 0.4), color, t=1.4, parent=t)
    pezzo(quadro(5.4, 0.3, (0, 1.35), 0.02, 0.05), RED, (0, -0.72, 0), t=0.06, parent=t)
    for i in range(4):
        pezzo(quadro(0.95, 0.85, (-1.95 + i * 1.15, 2.35), 0.04, 0.1), "bfeaff", (0, -0.74, 0), t=0.06, parent=t)
    if porta:
        pezzo(quadro(0.75, 1.75, (2.2, 1.75), 0.03, 0.08), "bfeaff", (0, -0.74, 0), t=0.06, parent=t)
    for x in (-1.6, 1.5):
        pezzo(tondo(0.58, wob=0.03, at=(x, 0.58)), INK, (0, -0.72, 0), t=0.3, parent=t)
        pezzo(tondo(0.27, wob=0.05, at=(x, 0.58)), "d8deec", (0, -0.9, 0), t=0.1, parent=t)
    return t


def gita(tempo="pioggia", strada="8f98b0", bus=True):
    """Il piazzale della partenza, sotto l'acqua."""
    c = {"pioggia": "9fb4d8", "sole": "9adcfb", "sera": "ffb08a"}[tempo]
    box("cielo", (60, 0.1, 40), sf(c, 1), (0, 14, 12), bevel=0.01)
    box("strada", (60, 34, 0.2), sf(strada), (0, 0, -0.1), bevel=0.01)
    box("marciapiede", (60, 1.2, 0.3), sf("d8dcea"), (0, 7.6, 0.1), bevel=0.05)
    if bus:
        pullman((0.9, 5.4, 0), 1.15)
    if tempo == "pioggia":
        for x, z, s in ((-2.6, 9.0, 1.3), (1.6, 9.6, 1.6)):
            pezzo(gira(nuvola_pts(int(z)), s=s), "7c88b0", (x, 9, z), t=0.4, mat=sf("8590b8"))
        rng = random.Random(5)
        linee([[(x, y, z), (x - 0.14, y, z - 0.55)] for x, y, z in ((rng.uniform(-4, 4), rng.uniform(1.5, 6), rng.uniform(0.5, 9)) for _ in range(46))], "3f78f5", 0.035, muto=True)


def cielo(color="8fdcfb", nuvole=((-2.4, 7.0, 1.0), (2.6, 5.2, 1.2), (-2.2, 1.4, 1.3))):
    box("cielo", (60, 0.1, 50), sf(color, 1), (0, 9, 6), bevel=0.01)
    for i, (x, z, s) in enumerate(nuvole):
        pezzo(gira(nuvola_pts(i + 2), s=s), WHITE, (x, 6, z), t=0.2, mat=sf("ffffff", 1))


def biblioteca(muro="c89468", ripiani=4, seed=2):
    """Gli scaffali della biblioteca."""
    stanza(muro, "e0b47c")
    rng = random.Random(seed)
    for j in range(ripiani):
        z = 0.6 + j * 2.05
        box("ripiano", (12, 0.9, 0.16), sf("a8683a"), (0, 4.1, z), bevel=0.02)
        x = -4.6
        while x < 4.6:
            w, h = rng.uniform(0.28, 0.5), rng.uniform(1.1, 1.65)
            box("libro", (w, 0.6, h), sf(rng.choice(("f5665a", "5aa0f5", "ffd23a", "6fc87a", "b48af0", "ff9a4a", "fff0c8"))), (x + w / 2, 4.1, z + 0.08 + h / 2), (0, rng.choice((0, 0, 0, 7)), 0), bevel=0.02)
            x += w + 0.04


# ---------------------------------------------------------------- le carte

def card_1():
    """Bubilauro il Rimandato: a settembre si interroga al mare, lui si porta avanti."""
    aula(finestra_="sole")
    yield
    s = scara([(tondo(1.35, 1.3, (0, 3.1), 0.08, 9, 2), 1.7, 1.0), (tondo(0.85, 0.75, (0, 1.75), 0.05), 1.2, 0.7)], "azzurro", 2, None, (0, 3.35, 1.15), dx=(1.75, -1.0, 2.2, "aperta"), sx=(-1.75, -1.0, 2.3, "aperta"), gambe=None, capelli=3, open_=0.8, look=(0, -1, -0.3))
    linee([[(-0.98, -1.0, 3.35), (-0.55, -1.25, 3.85), (0.55, -1.25, 3.85), (0.98, -1.0, 3.35), (0.5, -1.25, 2.88), (-0.5, -1.25, 2.88), (-0.98, -1.0, 3.35)]], RED, 0.12, glow=0)
    tube("boccaglio", [(0.2, -1.15, 2.6, 0.1), (1.2, -0.95, 2.7, 0.1), (1.45, -0.5, 3.6, 0.11), (1.45, -0.4, 4.9, 0.12)], flat(YELLOW))
    for i in range(8):
        a = i * math.tau / 8
        tube("ciambella", [(math.cos(a + q * math.tau / 32) * 1.2, math.sin(a + q * math.tau / 32) * 1.0 - 0.1, 1.95, 0.32) for q in range(5)], flat(RED if i % 2 else WHITE), per=3)
    banco((0, -1.2, 0), 1.0, w=4.0, h=1.45)
    libri((-1.2, -1.2, 1.45), 3, 0.8, 2)
    foglio((1.0, -1.65, 1.5), (-62, 0, 8), 0.95, "conti", voto="4")
    return view((0, 0, 2.9), 68)


def card_18():
    """Rirurello Senza Compiti: il cane li ha mangiati davvero. Erano al ragù."""
    pagina("ffe27a")
    yield
    corpo = liscio([(-1.5, 0.9), (-1.2, 1.9), (0.2, 2.0), (1.3, 1.9), (1.5, 0.9), (0.9, 0.7), (-0.9, 0.7)], 5)
    testa = liscio([(-1.6, 3.3), (-1.3, 4.3), (-0.4, 4.7), (0.6, 4.3), (0.8, 3.3), (0.4, 2.5), (-0.5, 2.3), (-1.3, 2.5)], 5)
    s = scara([(corpo, 1.2, 0.6), (testa, 1.5, 0.9, -0.2)], "marrone", "storti", "zanne", (-0.4, 3.75, 1.05), gambe=None, tubi=[[(-0.4, 0, 1.6, 0.6), (-0.4, 0, 2.6, 0.6)], [(1.3, 0, 1.6, 0.18), (1.9, 0, 2.2, 0.15), (1.8, 0, 3.0, 0.1)]], open_=0.9, look=(0.4, -1, 0.2), naso=INK, bw=0.75, guance=True)
    for q in (-1, 1):
        pezzo(liscio([(0, 0.4), (0.35, 0.1), (0.4, -0.8), (0, -1.1), (-0.3, -0.7), (-0.25, 0.1)], 5), "8a4e2a", (-0.4 + q * 1.2, -0.4, 3.9), (0, q * -8, 0), 1.0, t=0.25, R=0.2)
    linee([[(x, y, 1.0), (x + d, y - 0.1, 0.1)] for x, y, d in ((-1.0, -0.3, -0.1), (-0.5, 0.3, 0.1), (0.3, -0.3, 0), (0.8, 0.3, 0), (1.15, -0.2, 0.15))], PENCIL, 0.1, glow=0)
    foglio((-0.15, -1.35, 2.55), (0, -22, 0), 0.95, "righe")
    for x, z, a in ((1.7, 3.9, 20), (2.0, 1.0, -30), (-2.1, 1.7, 40), (1.5, 5.3, -15)):
        pezzo([(-0.25, -0.2), (0.1, -0.28), (0.28, 0.05), (0.05, 0.1), (0, 0.27), (-0.22, 0.15)], WHITE, (x, -0.8, z), (0, a, 0), 1.0, t=0.04)
    return view((0, 0, 2.8), 68)


def card_46():
    """Blalatto della Lavagna: due per tre fa quello che vuole lui."""
    corridoio()
    yield
    s = scara([(quadro(3.6, 2.9, (0, 3.5), 0.06, 0.2), 0.7, 0.2)], "verde", 2, "ghigno", (0.0, 3.9, 1.1), dx=(2.3, -1.0, 4.6, "presa"), sx=(-2.2, -0.8, 2.0, "aperta"), gambe="largo", anca=1.2, open_=0.6, tilt=15, ciglia=18, motivo=lambda p, n: "c07a3a" if abs(p.x) > 1.58 or abs(p.z - 3.5) > 1.22 else "2f7a62", bw=0.8)
    scritta((-0.05, -0.5, 2.5), "2x3=7", 0.5, WHITE, 0.045)
    tube("gesso", [(2.3, -1.2, 4.5, 0.13), (2.45, -1.2, 5.3, 0.13)], flat(WHITE), per=2)
    return view((0, 0, 3.0), 66)


def card_94():
    """Taccolauro della Lavagna: disegnato col gesso, sputa polvere e nessuno respira."""
    lavagna((("9-4=6", 6.4, -1.6), ("3+3=9", 5.4, 1.7)))
    yield
    for q in (-1, 1):
        pezzo(liscio([(0, 0), (q * 0.9, 1.5), (q * 1.9, 1.7), (q * 1.75, 0.9), (q * 1.95, 0.2), (q * 1.35, 0.15), (q * 1.1, -0.5), (q * 0.6, -0.2)], 4), "ff85bd", (-0.35 + q * 0.6, 0.6, 2.4), t=0.18)
    corpo = liscio([(-0.75, 3.0), (-1.3, 1.9), (-1.35, 0.7), (-0.9, 0.15), (0.9, 0.15), (1.35, 0.7), (1.3, 1.9), (0.75, 3.0)], 5)
    testa = liscio([(-1.3, 3.5), (-1.35, 4.5), (-0.8, 5.2), (0.2, 5.3), (0.95, 4.8), (1.6, 4.4), (1.85, 3.8), (1.5, 3.1), (0.5, 2.8), (-0.7, 2.85)], 5)
    with posed((-0.45, 0, 0)):
        s = scara([(corpo, 1.7, 0.9), (testa, 1.6, 0.8, -0.3)], "viola", ((-0.5, 0, 0.42), (0.42, 0.05, 0.42)), None, (0.05, 4.5, 1.0), gambe=((-0.6, -0.7, 0), (0.6, -0.7, 0)), scarpe="6a34b8", dx=(1.6, -1.2, 1.5, "tre", 0.35), sx=(-1.6, -1.0, 1.4, "tre", 0.35), arti="6a34b8", motivo=pancia("ffe49a", 0.0, 1.2, 0.75, 1.0), look=(0.6, -1, -0.3), open_=0.7, tilt=14, ciglia=12, tubi=[[(-0.9, 0.3, 0.6, 0.45), (-1.6, 0.3, 0.4, 0.3), (-1.9, 0.0, 0.9, 0.16), (-1.75, 0.0, 1.3, 0.05)]])
        for x in (0.95, 1.35):
            zitto(pezzo(tondo(0.09, 0.06), INK, s.front(x, 4.05, 0.02), t=0.05))
        bocca(s, "oh", 1.0, 3.45, 0.5)
        for q, x in ((-1, -0.75), (1, 0.35)):
            pezzo(liscio([(-0.2, 0), (0.2, 0), (q * 0.25, 0.85)], 4), WHITE, (x, 0, 5.1), t=0.25, R=0.1)
        pezzo(liscio([(-0.25, 0), (-0.1, 0.5), (0.05, 0.1), (0.2, 0.5), (0.3, 0)], 3), "ff85bd", (-0.2, 0, 5.2), t=0.2)
    # la fiammata: polvere di gesso, in quattro gusti
    for i, (x, z, r, c) in enumerate(((1.15, 3.1, 0.4, YELLOW), (1.6, 2.65, 0.55, "ff85bd"), (1.75, 1.9, 0.68, "a8e4fa"), (1.55, 1.05, 0.72, "b2e03c"), (1.95, 0.45, 0.6, WHITE))):
        fumo((x, -1.5 - i * 0.12, z), r, c, i + 2)

    return view((0, 0, 2.95), 60)


def card_2():
    """Zumlazilla Interrogato a Sorpresa: il dito cade sempre dove non deve."""
    lavagna((("5x5=", 5.6),), muro="ffd0b0")
    yield
    pts = liscio([(-1.0, 1.2), (-1.15, 2.4), (-0.8, 3.2), (0, 3.4), (0.8, 3.2), (1.15, 2.4), (1.0, 1.2), (0, 0.95)], 5)
    with posed((0.35, -0.5, 0)):
        scara([(pts, 1.4, 0.8), (tondo(0.62, at=(-1.1, 3.45), wob=0.05), 0.5, 0.3), (tondo(0.62, at=(1.1, 3.45), wob=0.05, seed=4), 0.5, 0.3)], "giallo", 2, "zigzag", (0, 2.55, 1.05), gambe=None, dx=(1.5, -0.7, 1.7, "aperta"), sx=(-1.5, -0.7, 1.7, "aperta"), look=(-0.5, -1, 1.0), pupil=0.24, open_=1,
              motivo=lambda p, n: "ff9ab8" if any((p.x - x) ** 2 + (p.z - 3.45) ** 2 < 0.14 for x in (-1.12, 1.12)) else None)
    banco((0.35, -1.4, 0), 0.9, w=3.4)
    lineette((0.35, -0.8, 2.6), (-12, 8, 172, 188), 1.75, 2.1, INK)
    gocce(((-1.25, -1.3, 4.0), (1.95, -1.3, 3.6)), 0.8)
    # il ditone
    with posed((-1.35, -0.9, 5.15), (0, 32, 0), 1.0):
        scara([], "pesca", None, None, gambe=None, palle=[((0, 0, 1.0), (0.85, 0.5, 0.75))], tubi=[[(0.3, 0, 0.8, 0.3), (0.35, 0, -0.1, 0.27), (0.35, 0, -0.75, 0.24)], [(-0.1, -0.25, 0.7, 0.28), (-0.1, -0.4, 0.3, 0.26), (-0.1, -0.1, 0.35, 0.2)], [(-0.5, -0.2, 0.75, 0.26), (-0.5, -0.38, 0.4, 0.24), (-0.5, -0.1, 0.45, 0.2)], [(0, 0, 1.3, 0.55), (0, 0, 2.6, 0.55)]])
        lathe("manica", [(0, 0), (0.75, 0), (0.7, 2.0), (0, 2.0)], flat(RED), (0, 0, 1.85))
    return view((0, 0, 3.0), 68)


def card_3():
    """Tanetto del Diario Firmato: l'inchiostro ce l'ha di suo."""
    cameretta()
    yield
    man = liscio([(0, 6.0), (0.55, 5.2), (1.05, 4.2), (1.1, 3.2), (0.7, 2.5), (-0.7, 2.5), (-1.1, 3.2), (-1.05, 4.2), (-0.55, 5.2)], 5)
    tent = [[(x, 0, 2.7, 0.3), (x * 1.5, -0.4, 1.9, 0.24), (x * 2.0 + d, -0.6, 1.0, 0.2), (x * 2.2 + d * 2.4, -0.7, 0.45, 0.1)] for x, d in ((-0.75, -0.1), (-0.35, -0.25), (0.3, 0.2))]
    scara([(man, 1.5, 0.9), (liscio([(0, 5.9), (1.3, 5.0), (0.9, 4.6), (0, 4.9), (-0.9, 4.6), (-1.3, 5.0)], 4), 0.3, 0.2, 0.1)], "fucsia", 2, "riso", (0, 3.65, 1.1), gambe=None, tubi=tent + [[(0.75, 0, 2.7, 0.3), (1.5, -0.4, 2.3, 0.24), (1.75, -1.0, 2.7, 0.2), (1.45, -1.5, 2.95, 0.16)], [(-0.9, 0, 2.9, 0.26), (-1.8, -0.3, 3.0, 0.2), (-2.1, -0.4, 3.8, 0.16), (-1.8, -0.4, 4.2, 0.08)]], look=(0.7, -1, -0.8), open_=0.7, guance=True, motivo=pois("ffc2ea", 0.9, 0.15))
    quaderno((0.55, -1.9, 1.0), (-38, 0, 0), 1.15, "3f78f5", True)
    linee([[(0.55 + 0.15 * i, -2.2 + (0.25 if i % 2 else 0) * 0.3, 1.25 + (0.3 if i % 2 else 0)) for i in range(7)]], INK, 0.05, muto=True)
    penna((1.35, -2.0, 1.65), (0, 12, 0), 0.8, RED)
    for x, z, r, q in ((-1.6, 0.2, 0.4, 2), (2.0, 0.15, 0.3, 5)):
        pezzo(raggi(7, r * 0.6, r, sz=0.4, wob=0.2, seed=q), "2c2a68", (x, -1.6, z), t=0.05)
    return view((0, 0, 3.0), 66)


def card_4():
    """Zumccobrax il Rimandato: lo rimandano, e torna. Lo rimandano, e torna."""
    cielo("8fdcfb", ((-2.3, 7.4, 1.0), (2.3, 0.9, 1.3), (-2.4, 0.6, 1.0)))
    yield
    with posed((0.1, 0, 3.1), (0, -14, 0)):
        pts = liscio([(-2.5, -1.7), (-2.1, 0.0), (-1.0, 1.5), (0.0, 1.9), (1.0, 1.5), (2.1, 0.0), (2.5, -1.7), (1.9, -2.0), (1.3, -0.8), (0.55, 0.1), (0, 0.3), (-0.55, 0.1), (-1.3, -0.8), (-1.9, -2.0)], 5)
        scara([(pts, 0.9, 0.5)], "arancio", "storti", "risata", (0, 1.15, 0.85), gambe=None, bw=0.5, bz=-0.62, motivo=lambda p, n: ("d9561c", "ffd22a")[int(abs(p.x) * 2.6) % 2] if abs(p.x) > 1.25 else None, look=(0.5, -1, -0.2), dx=(1.7, -0.9, 1.6, "aperta", 0.55), sx=(-1.6, -0.9, 1.9, "aperta", 0.55))
    foglio((1.95, -0.6, 5.5), (0, 16, 0), 0.9, "conti", voto="4")
    linee([[(math.cos(math.radians(a)) * q, 0.3, 3.0 + math.sin(math.radians(a)) * q * 1.1) for a in range(b, b + 60, 12)] for q, b in ((2.55, 115), (2.55, 290), (2.2, 120), (2.2, 296))], BLUE, 0.05, muto=True)
    return view((0, 0, 3.1), 64)


def card_5():
    """Blatonocchio della Lavagna: gli mancava un braccio. Se l'e disegnato."""
    lavagna((("8-3=4", 6.3, -1.0),), h=4.4, z=4.6, w=6.4)
    braccio_ = [[(1.0, 4.1, 3.1), (1.8, 4.1, 3.5), (2.2, 4.1, 4.5)], [(1.0, 4.1, 2.75), (2.0, 4.1, 3.1), (2.5, 4.1, 4.4)]]
    linee(braccio_ + [[(2.35, 4.1, 4.75), (2.35 + math.cos(a) * 0.62, 4.1, 4.75 + math.sin(a) * 0.62)] for a in (0.4, 1.0, 1.6, 2.2)], WHITE, 0.06, muto=True)
    yield
    s = scara([(quadro(1.9, 3.7, (-0.6, 2.6), 0.08, 0.5), 1.5, 0.8)], "rosa", 2, "lingua", (-0.6, 3.3, 1.0), gambe="piedi", scarpe=BLUE, sx=(-2.1, -1.0, 1.6, "aperta"), look=(1.0, -0.8, 0.5), motivo=lambda p, n: "ffffff" if p.z > 4.05 + 0.12 * math.sin(p.x * 9) else None, guance=True)
    braccio(s.lato(1, 2.6), (1.45, -0.6, 3.3), "presa")
    tube("gessetto", [(1.45, -0.85, 3.1, 0.13), (1.7, -0.7, 3.9, 0.12)], flat(WHITE), per=2)
    lineette((1.8, -0.7, 4.1), (20, 60, 100), 0.25, 0.55, YELLOW)
    return view((0, 0, 3.0), 68)


def card_6():
    """Rizziffo dell'Ultima Ora: si sveglia da solo, quando suona."""
    aula("c9d6f8", finestra_="sole", zoccolo="9fb4e8")
    orologio((-0.1, 4.2, 6.4), 0.75, 1, 40)
    yield
    banco((0, -0.9, 0), 1.05, w=4.4, h=1.7)
    with posed((0, -0.7, 0.6)):
        scara([(liscio([(-1.75, 1.2), (-1.6, 2.4), (-0.8, 3.2), (0.4, 3.3), (1.3, 2.7), (1.7, 1.7), (1.5, 1.15)], 5), 1.5, 0.9)], "marrone", None, None, gambe=None, tubi=[[(1.2, -0.3, 1.7, 0.34), (2.1, -0.7, 1.4, 0.28), (2.2, -1.0, 0.5, 0.24)], [(-1.2, -0.3, 1.6, 0.34), (-2.0, -0.7, 1.4, 0.28), (-2.1, -1.0, 0.7, 0.24)]])
        with posed((-0.15, -0.75, 2.05), (0, -14, 0)):
            t = scara([(tondo(1.25, 1.05, wob=0.05), 1.1, 0.7)], "marrone", [(-0.5, 0.05, 0.3), (0.5, 0.05, 0.3)], None, (0, 0.05, 1), gambe=None, motivo=lambda p, n: "ffe2b0" if (p.x / 0.95) ** 2 + ((p.z + 0.05) / 0.72) ** 2 < 1 and not any((abs(p.x) - 0.5) ** 2 * 0.7 + (p.z - 0.02) ** 2 * 2.4 < 0.13 for _ in (0,)) else None, open_="chiuso")
            ball("naso", t.front(0, -0.2), (0.22, 0.16, 0.17), flat(INK))
            bocca(t, "riso", 0, -0.52, 0.34)
    for x in (2.2, -2.1):
        linee([[(x + d, -1.75, 1.0), (x + d * 1.6, -1.85, 0.55)] for d in (-0.14, 0, 0.14)], "fff0c8", 0.08, glow=0)
    gocce(((-0.65, -1.75, 1.75),), 1.0)
    zeta((0.75, -0.8, 4.35), 1.35)
    return view((0, 0, 3.0), 68)


def card_7():
    """Frolalauro della Gita Annullata: ha pensato a tutto. Tranne che all'avviso."""
    gita(bus=True)
    yield
    with posed((0, 0.9, 1.35)):
        zaino((0, 0, 0), 1.95, "rosso", tasca="arancio")
        for z, c in ((4.15, "43bf5e"), (4.75, "3f78f5")):
            tube("rotolo", [(-1.5, 0, z, 0.36), (1.5, 0, z, 0.36)], flat(c), per=2)
            for q in (-1, 1):
                pezzo(tondo(0.24), "ffe9b0", (q * 0.9, -0.4, z), t=0.05)
        tube("manico", [(1.75, -0.3, 1.8, 0.09), (1.9, -0.35, 2.9, 0.09)], flat(INK), per=2)
        lathe("padella", [(0, 0), (0.62, 0), (0.68, 0.16), (0, 0.12)], flat("7c8298"), (1.75, -0.35, 1.3), (90, 0, 0))
        matitona((-1.7, -0.3, 1.6), (0, -8, 0), 0.6, "azzurro", 2.4)
    with posed((0, -0.9, 0)):
        scara([(liscio([(-0.95, 0.75), (-1.05, 1.8), (-0.6, 2.7), (0, 2.85), (0.6, 2.7), (1.05, 1.8), (0.95, 0.75), (0, 0.55)], 5), 1.3, 0.8)], "lime", 2, "muso", (0, 2.0, 0.95), gambe="x", scarpe="2f8a4a", look=(0.1, -1, 0.9), open_=0.8, dx=(1.35, -0.7, 2.1, "presa"), sx=(-1.35, -0.7, 2.1, "presa"), capelli=2)
    gocce(((-1.6, -1.2, 5.3), (1.5, -1.4, 6.0), (2.2, -1.2, 4.2)), 0.8)
    return view((0, 0, 3.2), 62)


def card_8():
    """Cicgabrax il Copione: non sta copiando. Ha solo il collo lungo."""
    aula(cartina=False)
    yield
    amico((1.75, -1.1, 1.35), 1.15, "azzurro", "quadro", "muso", (-0.3, -1, 0.9), 0.6, capelli=3, gambe=False)
    banco((1.75, -1.9, 0), 0.85, w=2.5)
    foglio((1.75, -2.35, 1.38), (-60, 0, 0), 0.8, "conti")
    collo = [(-1.6, 0, 1.6, 0.62), (-1.75, 0, 3.0, 0.46), (-1.5, 0, 4.6, 0.4), (-0.7, -0.1, 5.35, 0.38), (0.3, -0.3, 5.1, 0.4)]
    with posed((-0.1, 0, 0)):
        s = scara([(liscio([(-0.3, 5.75), (0.6, 5.75), (1.25, 5.2), (1.75, 4.55), (1.35, 4.0), (0.6, 4.3), (-0.3, 4.6), (-0.6, 5.2)], 5), 1.1, 0.6, -0.3)], "giallo", [(-0.18, 0, 0.36), (0.5, 0.02, 0.36)], None, (0.35, 5.2, 1.0), gambe=None, tubi=[collo, [(-0.1, -0.1, 5.6, 0.1), (-0.25, -0.1, 6.2, 0.09)], [(0.45, -0.1, 5.7, 0.1), (0.5, -0.1, 6.25, 0.09)], [(-0.3, 0.0, 5.5, 0.2), (-0.95, 0.0, 5.75, 0.16), (-1.15, 0, 5.6, 0.05)]], palle=[((-1.55, 0, 1.6), (1.0, 0.75, 0.8))],
                  look=(0.75, -0.9, -1.3), open_=0.75, motivo=lambda p, n: "c4803f" if math.sin(p.x * 5.2 + 0.7 * math.sin(p.z * 3)) * math.sin(p.z * 4.6 + p.x) > 0.42 and not (p.x > -0.55 and p.z > 4.2) else None)
        for x in (-0.25, 0.5):
            ball("corno", (x, -0.1, 6.32), 0.19, flat("8a4e2a"))
        sulla(s, [[(0.75, 4.55), (1.1, 4.45), (1.45, 4.55)]], INK, 0.06)
        for x in (1.3, 1.5):
            ball("narice", s.front(x, 4.8, 0.0), 0.06, flat(INK))
        linee([[(x, y, 1.1), (x + d, y - 0.1, 0.05)] for x, y, d in ((-2.2, -0.2, -0.1), (-1.8, 0.3, 0), (-1.2, -0.3, 0.05), (-0.85, 0.3, 0.1))], "c4803f", 0.13, glow=0)
    return view((0, 0, 3.0), 62)


def card_9():
    """Brongaldo della Gita Annullata: il pullman ha la febbre. Un'altra volta."""
    gita("sera", bus=False)
    yield
    s = scara([(quadro(3.7, 4.2, (0, 2.9), 0.08, 0.7), 2.0, 0.6)], "giallo", None, "boh", (0, 3.0, 1.2), gambe=None, bz=-0.75, bw=0.6, motivo=lambda p, n: "f5483c" if 1.05 < p.z < 1.3 else "bfeaff" if abs(p.x) < 1.5 and 2.75 < p.z < 4.15 and n.y < -0.5 else None, palle=[((-1.95, -0.1, 3.9), (0.25, 0.2, 0.4)), ((1.95, -0.1, 3.9), (0.25, 0.2, 0.4))])
    for q in (-1, 1):
        occhio(s.front(q * 0.68, 3.45), 0.52, (0.2, -1, 0.2), 0.45, q * -16, k.skin("palpebra"))
        lathe("ruota", [(0, -0.25), (0.62, -0.25), (0.62, 0.25), (0, 0.25)], flat(INK), (q * 1.25, -0.4, 0.55), (0, 90, 0), seg=24)
        ball("faro", s.front(q * 1.3, 1.65), (0.3, 0.14, 0.3), flat("fff6b0"))
    # cerotto, borsa del ghiaccio, termometro
    t = empty((-1.25, -1.05, 2.35), (0, 35, 0))
    pezzo(quadro(1.0, 0.36, tondi=0.16), "ffc295", t=0.08, parent=t)
    pezzo(quadro(0.34, 0.34, tondi=0.03), "fff0dc", (0, -0.05, 0), t=0.08, parent=t)
    pezzo(liscio([(-0.9, 0), (-0.95, 0.5), (-0.4, 0.85), (0, 1.1), (0.4, 0.85), (0.95, 0.5), (0.9, 0)], 5), "58c8f7", (0.1, -0.3, 4.95), (0, 6, 0), t=0.8, R=0.4)
    ball("tappo", (0.02, -0.3, 6.1), (0.24, 0.2, 0.16), flat(RED))
    tube("termometro", [(0.35, -1.0, 2.2, 0.1), (1.5, -1.5, 2.45, 0.1)], flat(WHITE), per=2)
    ball("bulbo", (1.55, -1.52, 2.46), 0.17, flat(RED))
    pozza(0.4, -1.1, 1.7, "5f6a88")
    lineette((0.1, -0.5, 6.0), (30, 150), 0.9, 1.2, RED)
    return view((0, 0, 3.1), 66)


def card_10():
    """Buforello della Lavagna: cancella tutto. Soprattutto l'aria."""
    lavagna((("6x6=66", 6.0, -0.9),))
    yield
    with posed((0, 0, 0), (0, 7, 0)):
        s = scara([(quadro(3.5, 1.9, (0, 2.75), 0.06, 0.35), 1.5, 0.6)], "blu", ((-0.5, 0, 0.42), (0.5, 0, 0.42)), "urlo", (0, 3.2, 1.0), gambe="largo", anca=0.9, bz=-0.75, bw=0.62, dx=(2.3, -0.8, 3.3, "aperta"), sx=(-2.35, -0.8, 3.4, "aperta"), motivo=lambda p, n: "ffe9b8" if p.z < 2.15 else "ffd22a" if p.z < 2.3 else None, open_="chiuso", scarpe=YELLOW)
    for x, y, z, r, q in ((-1.9, -0.9, 1.2, 0.75, 1), (1.8, -1.0, 1.0, 0.85, 2), (0.1, -1.6, 0.9, 0.7, 3), (-2.1, -0.3, 5.0, 0.6, 4), (2.1, -0.2, 5.1, 0.7, 5), (0.6, 0.4, 5.6, 0.8, 6)):
        fumo((x, y, z), r, ("ffffff", "ffd6e6", "fff2b8")[q % 3], q)
    gocce(((-0.95, -1.6, 2.2), (1.0, -1.6, 2.0)), 0.55)
    return view((0, 0, 3.0), 66)


def card_11():
    """Zumffo il Copione: ripete tutto quello che scrivi. A voce alta."""
    aula("d8f0c8", cartina=False)
    yield
    amico((-1.6, -0.9, 0.75), 1.3, "pesca", "tondo", "muso", (0.8, -1, 0.6), 0.55, capelli=4, gambe=False)
    banco((-1.5, -1.7, 0), 0.85, w=2.6)
    foglio((-1.5, -2.2, 1.4), (-60, 0, 0), 0.75, "conti")
    corpo = liscio([(0.9, 6.0), (1.75, 5.6), (2.0, 4.6), (1.95, 3.2), (1.5, 2.0), (0.9, 1.6), (0.3, 2.2), (0.0, 3.4), (0.0, 4.8), (0.25, 5.7)], 5)
    s = scara([(corpo, 1.5, 0.8)], "verde", ((-0.36, 0, 0.36), (0.42, 0.04, 0.4)), None, (0.95, 5.0, 1.0), gambe=None, tubi=[[(1.5, 0.2, 2.3, 0.3), (1.9, 0.3, 1.2, 0.24), (2.0, 0.3, 0.2, 0.1)]], look=(-0.9, -1, -0.8), open_=0.85, motivo=lambda p, n: "ffd22a" if (p.x - 0.95) ** 2 / 0.4 + (p.z - 2.9) ** 2 / 1.1 < 1 and n.y < 0 else None)
    pezzo(liscio([(0.0, 0.32), (0.4, 0.1), (0.3, -0.35), (-0.05, -0.75), (-0.2, -0.35), (-0.4, 0.1)], 5), "ff8f2e", s.front(0.92, 4.6, 0.15), t=0.6, R=0.3)
    for q, x in ((-1, 0.0), (1, 2.0)):
        pezzo(liscio([(0, 0), (q * 0.7, 0.4), (q * 0.95, -0.5), (q * 0.6, -1.6), (q * 0.05, -1.2)], 5), "1f8050", (x, -0.15, 4.1), t=0.2)
    linee([[(0.95, 0, 5.9), (0.6, 0, 6.6)], [(1.0, 0, 5.95), (1.0, 0, 6.8)], [(1.05, 0, 5.9), (1.45, 0, 6.55)]], RED, 0.1, glow=0)
    linee([[(x, -0.3, 1.75), (x, -0.6, 1.25)] for x in (0.7, 1.15)], "ff8f2e", 0.1, glow=0)
    tube("trespolo", [(0.1, -0.6, 1.2, 0.1), (1.9, -0.6, 1.2, 0.1)], flat(WOOD), per=2)
    tube("trespolo", [(1.0, -0.5, 1.2, 0.1), (1.0, -0.5, 0, 0.1)], flat(WOOD), per=2)
    # ripete a voce alta
    pezzo(liscio([(-1.1, 0.5), (0, 0.66), (1.1, 0.5), (1.2, 0), (1.0, -0.5), (0.6, -0.6), (0.75, -1.05), (0.1, -0.62), (-1.0, -0.5), (-1.2, 0)], 4), WHITE, (-1.3, -0.4, 5.6), t=0.08)
    scritta((-1.3, -0.5, 5.63), "3x3=6", 0.55, BLUE, 0.05)
    return view((0, 0, 3.1), 64)


def card_12():
    """Brontobrax il Copione: ci vede benissimo. I compiti degli altri."""
    aula("f8d0b8", finestra_="luna", cartina=False)
    yield
    corpo = liscio([(-1.55, 5.4), (-0.9, 5.0), (0, 5.05), (0.9, 5.0), (1.55, 5.4), (1.6, 4.0), (1.75, 2.4), (1.2, 0.9), (0, 0.6), (-1.2, 0.9), (-1.75, 2.4), (-1.6, 4.0)], 5)
    s = scara([(corpo, 1.8, 1.0)], "viola", None, None, gambe=None, motivo=lambda p, n: ("d9c0ff" if math.sin(p.x * 8 + (int(p.z * 2.4) % 2) * 3.1) * 0.12 + (p.z * 2.4) % 1 > 0.35 else "a066f2") if (p.x / 1.1) ** 2 + ((p.z - 2.1) / 1.35) ** 2 < 1 and n.y < 0 else None)
    for q in (-1, 1):
        a = s.front(q * 0.62, 4.1)
        lathe("canna", [(0, 0), (0.52, 0), (0.6, 0.9), (0.48, 0.9), (0.45, 0.6), (0, 0.6)], flat("4a5068"), (a.x, a.y + 0.1, a.z), (90, 0, 0))
        occhio((a.x, a.y - 0.55, a.z), 0.44, (-0.5, -1, -0.9), 0.95, pupil=0.3)
        lathe("ghiera", [(0.52, 0.86), (0.66, 0.86), (0.66, 0.98), (0.52, 0.98), (0.52, 0.86)], flat(YELLOW), (a.x, a.y + 0.1, a.z), (90, 0, 0))
        linee([[(q * 0.5 + d, -0.6, 0.7), (q * 0.5 + d * 1.7, -0.9, 0.25)] for d in (-0.15, 0, 0.15)], "ff8f2e", 0.09, glow=0)
        pezzo(liscio([(0, 0), (q * 0.55, -0.3), (q * 0.75, -1.4), (q * 0.35, -2.2), (-q * 0.1, -1.2)], 5), "6a34c0", (q * 1.55, -0.35, 4.0), t=0.25, R=0.2)
    lathe("becco", [(0, 0), (0.24, 0.05), (0, 0.6)], flat("ff8f2e"), s.front(0, 3.5, -0.05), (110, 0, 0), seg=12)
    box("ponte", (0.4, 0.4, 0.2), flat("4a5068"), (0, s.front(0, 4.1).y - 0.35, 4.1))
    with posed((-1.75, -2.0, -0.3), size=0.8):
        amico((0, 0, 0), 1.0, "giallo", "goccia", "oh", (0.6, -1, 0.9), 0.95)
    return view((0, 0, 3.0), 66)


def card_13():
    """Patbipone dell'Ultima Ora: le lancette vanno piano, lui da una mano."""
    corridoio("f8d0dc", attaccapanni=False)
    yield
    s = scara([(tondo(2.0, at=(0, 3.4), wob=0.03, n=12), 1.0, 0.35)], "rosso", None, None, gambe="largo", anca=0.8, scarpe=YELLOW, motivo=lambda p, n: "ffffff" if p.x ** 2 + (p.z - 3.4) ** 2 < 2.55 and n.y < -0.3 else None, dx=(1.6, -1.1, 3.0, "presa", 0.4), sx=(-2.3, -0.8, 2.3, "aperta", 0.4))
    linee([[s.front(math.sin(a) * 1.35, 3.4 + math.cos(a) * 1.35, 0.02), s.front(math.sin(a) * 1.55, 3.4 + math.cos(a) * 1.55, 0.02)] for a in (i * math.tau / 12 for i in range(12))], INK, 0.05, muto=True)
    for q in (-1, 1):
        occhio(s.front(q * 0.52, 3.75), 0.42, (0.9, -1, 0.6), 0.7, q * -14, k.skin("palpebra"))
        tube("campanello", [(q * 0.8, 0, 5.1, 0.5), (q * 1.15, 0, 5.5, 0.42)], flat(YELLOW), per=4)
    bocca(s, "denti", 0, 2.75, 0.62)
    y = s.front(0, 3.4).y - 0.18
    linee([[(0, y, 3.4), (1.55, y - 0.15, 3.0)]], INK, 0.1, glow=0)
    linee([[(0, y, 3.4), (-0.55, y, 2.35)]], INK, 0.12, glow=0)
    ball("perno", (0, y - 0.05, 3.4), 0.17, flat(RED))
    linee([[(math.sin(math.radians(a)) * 2.4, 0, 3.4 + math.cos(math.radians(a)) * 2.4) for a in range(35, 88, 9)]], BLUE, 0.07, muto=True)
    linee([[(2.15, 0, 3.75), (2.42, 0, 3.42)], [(2.42, 0, 3.42), (2.62, 0, 3.8)]], BLUE, 0.07, muto=True)
    gocce(((-1.6, -0.8, 5.2), (1.75, -0.8, 5.1)), 0.7)
    return view((0, 0, 3.1), 66)


def card_14():
    """Spefolauro dell'Ultima Ora: alla sesta ora si passa allo stato liquido."""
    aula("ffe2b8")
    orologio((-0.2, 4.2, 6.5), 0.7, 12, 58, color=BLUE)
    yield
    with posed((0, 0.3, 0)):
        sedia((0, 0.3, 0), 1.7, "ff8f2e")
    pts = liscio([(-1.5, 4.0), (-0.6, 4.6), (0.6, 4.55), (1.5, 4.0), (1.7, 2.9), (1.9, 2.0), (1.75, 0.9), (1.45, 0.75), (1.25, 1.7), (0.9, 1.8), (0.75, 0.35), (0.4, 0.3), (0.25, 1.5), (-0.15, 1.6), (-0.4, 1.0), (-0.75, 1.0), (-0.9, 1.7), (-1.2, 1.6), (-1.35, 0.15), (-1.8, 0.15), (-1.8, 1.8), (-1.75, 2.9)], 5)
    s = scara([(pts, 1.3, 0.45, -0.75)], "lime", ((-0.55, 0.08, 0.42), (0.5, -0.12, 0.36)), "boh", (0, 3.35, 1.1), gambe=None, open_=0.35, tilt=-20, look=(0.1, -1, -0.5), bw=0.6, altre=[(2.25, -1.6, 2.9, "aperta", 0.6), (-2.2, -1.6, 2.7, "aperta", 0.6)], arti="68a828", piega=0.7)
    pozza(-0.1, -1.2, 2.2, "b2e03c")
    return view((0, 0, 3.0), 68)


def card_15():
    """Blagaffo il Giustificato: trentanove di febbre. Il termometro era nel te."""
    cameretta("7fc4e8", luna=False)
    yield
    box("testiera", (4.4, 0.3, 2.9), flat("c4803f"), (0, 0.8, 2.6), bevel=0.2)
    pezzo(liscio([(-1.7, 2.1), (-1.8, 3.6), (0, 3.9), (1.8, 3.6), (1.7, 2.1)], 5), WHITE, (0, 0.4, 0.1), t=0.8, R=0.4)
    s = scara([(tondo(1.4, 1.35, (0, 3.2), 0.05), 1.6, 1.0)], "rosso", 2, None, (0, 3.35, 1.15), gambe=None, open_=0.5, tilt=-14, look=(0.9, -1, -0.5), guance="b82440")
    sulla(s, [[(-0.45, 2.55), (-0.1, 2.4), (0.35, 2.55)]], INK, 0.07)
    tube("termometro", [(0.3, -1.05, 2.5, 0.1), (1.35, -1.6, 2.95, 0.1)], flat(WHITE), per=2)
    ball("bulbo", (1.4, -1.62, 2.97), 0.16, flat(RED))
    pezzo(liscio([(-0.75, 0), (-0.85, 0.4), (-0.35, 0.72), (0, 0.95), (0.35, 0.72), (0.85, 0.4), (0.75, 0)], 5), "58c8f7", (0, -0.2, 4.4), (0, -6, 0), t=0.7, R=0.35)
    ball("tappo", (-0.08, -0.2, 5.4), (0.2, 0.18, 0.14), flat(YELLOW))
    # la coperta a toppe
    m = lambda p, n: ("ffd22a", "43bf5e", "3f78f5", "ff85bd")[(int(p.x * 1.1 + 9) + int(p.z * 1.25 + 9)) % 4]  # noqa: E731
    scara([(quadro(4.4, 2.4, (0, 1.05), 0.08, 0.35), 1.6, 0.5, -0.9)], "blu", None, None, gambe=None, motivo=m)
    for x, z, a in ((-1.6, -1.95, 1.9), (1.75, -1.95, 1.85)):
        mano((x, -1.75, 2.1), (0, 0, 1), "presa", PENCIL)
    pezzo(quadro(0.95, 0.65, tondi=0.12), "5a5f78", (1.75, -2.05, 2.55), (0, -10, 0), t=0.18)
    pezzo(quadro(0.5, 0.42, tondi=0.03), "b2e03c", (1.75, -2.17, 2.56), (0, -10, 0), t=0.08)
    zitto(ball("tasto", (2.1, -2.2, 2.5), 0.06, flat(RED)))
    return view((0, 0, 2.9), 68)


def card_16():
    """Sgratolauro della Gita Annullata: al porto non ci si va. Ci si naviga da qui."""
    aula("a8e4e0", finestra_="pioggia", cartina=False, zoccolo="5fb0d8", fila=False)
    linee([[(-4 + i * 0.5, 4.3, 1.5 + (0.22 if i % 2 else 0)) for i in range(18)]], WHITE, 0.05, muto=True)
    yield
    # il banco rovesciato, con la scopa per albero
    box("scafo", (4.2, 1.7, 0.3), flat("ffbf5e"), (0, -0.4, 0.5), (0, 0, 0), 0.08)
    box("fianco", (4.4, 0.16, 0.85), flat("d98f3c"), (0, -1.3, 0.75), (0, 0, 0), 0.05)
    for x in (-1.9, 1.9):
        tube("gamba", [(x, -1.1, 0.6, 0.09), (x * 1.06, -1.1, 1.9, 0.09)], flat("5f7fae"), per=2)
    tube("albero", [(1.25, 0.2, 0.6, 0.1), (1.25, 0.2, 6.2, 0.1)], flat(WOOD), per=2)
    pezzo(liscio([(-1.9, 5.9), (0, 5.7), (1.2, 5.9), (1.3, 4.6), (1.1, 3.2), (0, 3.45), (-1.7, 3.2), (-1.6, 4.6)], 4), WHITE, (0.35, 0.35, 0.05), t=0.08)
    scritta((1.55, 0.2, 4.7), "X", 1.1, RED, 0.1, (0, 8, 0))
    with posed((-0.65, -0.35, 0.65)):
        s = scara([(liscio([(-0.95, 0.4), (-1.0, 1.6), (-0.7, 2.6), (0, 2.9), (0.7, 2.6), (1.0, 1.6), (0.95, 0.4)], 5), 1.3, 0.8)], "turchese", None, "risata", (0, 1.95, 1.0), gambe=None, sx=(-1.5, -0.9, 1.0, "aperta"), dx=(1.1, -1.1, 2.3, "presa"), motivo=righe("ffffff", 0.55, 0.5), bw=0.5)
        occhio(s.front(-0.38, 2.0), 0.36, (0.6, -1, 0.1))
        a = s.front(0.42, 2.02)
        tube("cannocchiale", [(a.x - 0.1, a.y + 0.1, a.z, 0.27), (1.05, -1.4, 2.4, 0.3), (1.75, -1.9, 2.75, 0.36)], flat("c4803f"), per=4)
        lathe("vetro", [(0, 0), (0.33, 0), (0.33, 0.05), (0, 0.05)], flat("bfeaff"), (1.78, -1.95, 2.77), (65, 0, 55))
        barchetta((0, -0.1, 2.75), 1.15, (0, -5, 0), segni="4")
    for i, x in enumerate((-2.3, -1.2, 0, 1.2, 2.3)):
        pezzo(liscio([(-0.8, -0.4), (-0.75, 0.1), (-0.3, 0.42), (0.2, 0.3), (0.05, 0.12), (0.3, 0.0), (0.8, 0.05), (0.8, -0.4)], 4), ("3f78f5", "58c8f7")[i % 2], (x, -1.75 - 0.1 * (i % 2), 0.45), t=0.1)
    return view((0, 0, 3.05), 64)


def card_17():
    """Gnobidorso del Diario Firmato: la chiave ce l'ha lui. Buona fortuna."""
    cameretta("9a78d8")
    yield
    s = scara([(quadro(3.3, 3.9, (0, 2.95), 0.07, 0.35), 1.3, 0.4)], "rosa", 2, "ghigno", (0.1, 3.95, 1.1), dx=(2.15, -1.0, 4.9, "presa", 0.6), sx=(-2.1, -1.0, 1.7, "aperta"), look=(0.8, -1, 0.4), open_=0.55, tilt=12, ciglia=14, motivo=lambda p, n: "dc4a90" if p.x < -1.2 else "ffffff" if p.x > 1.45 else None, bz=-0.8, scarpe="6a34c0")
    a = s.front(0.1, 1.85, 0.05)
    tube("arco", [(a.x - 0.36, a.y, a.z + 0.1, 0.09), (a.x - 0.36, a.y, a.z + 0.62, 0.09), (a.x, a.y, a.z + 0.92, 0.09), (a.x + 0.36, a.y, a.z + 0.62, 0.09), (a.x + 0.36, a.y, a.z + 0.1, 0.09)], flat("c9cfe0"))
    pezzo(quadro(1.15, 0.95, tondi=0.2), YELLOW, a, t=0.4, R=0.2)
    pezzo(tondo(0.13), INK, (a.x, a.y - 0.22, a.z + 0.08), t=0.05)
    linee([[(a.x, a.y - 0.22, a.z), (a.x, a.y - 0.22, a.z - 0.25)]], INK, 0.07)
    # la chiave
    tube("chiave", [(2.15, -1.25, 4.6, 0.09), (2.2, -1.25, 5.6, 0.09)], flat(YELLOW), per=2)
    tube("chiave", [(2.22 + math.cos(i * math.tau / 10) * 0.3, -1.25, 5.9 + math.sin(i * math.tau / 10) * 0.3, 0.09) for i in range(11)], flat(YELLOW), per=2)
    for z in (4.62, 4.32):
        box("dente", (0.36, 0.14, 0.12), flat(YELLOW), (2.3, -1.3, z - 0.2))
    tube("chiave", [(2.12, -1.3, 4.1, 0.09), (2.15, -1.25, 4.7, 0.09)], flat(YELLOW), per=2)
    cuori(((-1.0, -0.85, 1.45, 0.34),), "a066f2")
    stelle(((1.1, -0.85, 1.3, 0.3),))
    return view((0.05, 0, 3.15), 64)


def card_19():
    """Morlalauro Interrogato a Sorpresa: alla lavagna ci arriva da solo, a salti."""
    aula("d8c8f8")
    yield
    banco((0, -0.6, 0), 1.0, w=3.0)
    pts = [(0.28 * (1 if i % 2 else -1) * 1.6, -0.6, 1.55 + i * 0.2, 0.08) for i in range(11)]
    tube("molla", pts, flat("7c8298"), per=4, seg=10)
    with posed((0, -0.6, 2.9), (0, 10, 0)):
        scara([(raggi(9, 1.05, 1.5, (0, 1.5), wob=0.08, seed=3), 1.5, 0.8)], "fucsia", 2, "urlo", (0, 1.75, 1.05), gambe=((-0.95, -0.7, -0.1), (0.95, -0.7, 0.1)), dx=(1.75, -0.8, 2.9, "aperta"), sx=(-1.75, -0.8, 2.9, "aperta"), pupil=0.2, open_=1, capelli=4, scarpe=YELLOW)
    for x, z, a in ((-1.9, 2.4, 30), (1.8, 2.6, -24)):
        matitona((x, -1.0, z), (0, a, 0), 0.45, "verde" if x < 0 else "arancio", 2.0)
    foglio((-2.0, -0.6, 5.7), (0, -20, 0), 0.7)
    lineette((0, -0.9, 1.6), (10, 30, 150, 170), 1.7, 2.15, INK)
    return view((0, 0, 3.4), 62)


def card_20():
    """Trulamino della Ricreazione: e il panino piu buono. Per questo corre."""
    cortile()
    yield
    for x, c, f, r in ((-2.1, "viola", "tondo", 8), (-1.0, "azzurro", "quadro", 6)):
        amico((x, 1.4, 0.2), 1.15, c, f, "risata", (1, -1, 0.2), 0.95, r, su=True, seed=3)
    with posed((0.5, -0.6, 0.35), (0, 10, 22), 0.95):
        pane = liscio([(-1.5, 0.9), (1.5, 0.9), (1.35, 1.35), (0.15, 3.9), (-0.15, 3.9), (-1.35, 1.35)], 4)
        s = scara([(pane, 1.0, 0.35)], "pesca", 2, "urlo", (0, 2.3, 0.95), gambe=((-1.2, -0.3, 0.3), (1.0, -0.4, 0.1)), anca=0.6, dx=(1.5, -0.9, 3.3, "aperta"), sx=(-1.5, -0.7, 2.9, "aperta"), look=(-0.9, -1, 0.1), bz=-0.85, bw=0.45, pupil=0.26, motivo=lambda p, n: "c4803f" if n.y > -0.45 else None)
        for dy, z, c, e in ((0.55, 0.0, "43bf5e", 1.08), (0.75, 0.0, "f5483c", 1.0), (0.95, 0.0, "ffd22a", 1.05), (1.25, 0.0, "ffc295", 1.0)):
            pezzo(gira(pane, (0, 2.2 * (1 - e)), e), c, (0.1 * dy, dy, z), t=0.22)
        pezzo(liscio([(-1.6, 1.0), (-1.2, 0.72), (-0.8, 0.95), (-0.3, 0.68), (0.2, 0.95), (0.7, 0.68), (1.2, 0.92), (1.65, 0.75), (1.5, 1.15), (-1.5, 1.15)], 4), "43bf5e", (0, 0.42, 0), t=0.12)
    fumo((-0.9, -1.0, 0.35), 0.5)
    scie(((-0.9, -0.2, 0.9), (-1.3, -0.4, 4.2)), WHITE, -1.4)
    return view((0, 0, 2.8), 66)


def card_21():
    """Grugarello Interrogato a Sorpresa: se non ti muovi, il registro non ti vede."""
    stanza("4a4a9a", "3a3a80", ("35357a", 1.6))
    pezzo([(-0.5, 9.5), (0.5, 9.5), (2.9, 0.0), (-2.9, 0.0)], "ffe98a", (0, 2.0, 0), t=0.02, muto=True, mat=sf("8f88b8", 1))
    zitto(ball("luce", (0, -0.4, 0.0), (2.7, 1.5, 0.05), sf("fff0a8", 1)))
    yield
    pts = raggi(15, 1.55, 2.15, (0, 2.0), wob=0.07, seed=2, morbido=False)
    s = scara([(pts, 1.5, 0.9), (tondo(1.25, 1.1, (0, 1.75), 0.04), 1.7, 0.8, -0.35)], "marrone", 2, "zigzag", (0, 2.0, 1.0), gambe=((-0.5, -0.7, 0), (0.5, -0.7, 0)), scarpe="8a4e2a", dx=(1.0, -1.7, 1.25, "aperta", 0.3), sx=(-1.0, -1.7, 1.25, "aperta", 0.3), pupil=0.18, open_=1, naso=INK, motivo=lambda p, n: "ffe2b0" if (p.x / 1.15) ** 2 + ((p.z - 1.75) / 1.0) ** 2 < 1 and p.y < -0.4 else None, bw=0.42)
    gocce(((-1.35, -1.2, 3.75), (1.4, -1.2, 3.6)), 0.75)
    lathe("lampada", [(0, 0), (1.0, 0), (0.42, 0.9), (0.2, 1.1), (0, 1.1)], flat(RED), (0, 0.8, 6.35))
    ball("bulbo", (0, 0.7, 6.3), (0.5, 0.5, 0.3), flat("fff6b0", glow=1))
    return view((0, 0, 3.0), 66)


def card_22():
    """Patccotto della Ricreazione: para tutto. Anche la merenda degli altri."""
    cortile(scuola=False)
    yield
    for x, c, d in ((-2.45, "arancio", "blu"), (2.45, "blu", "giallo")):
        zaino((x, 0.9, 0), 1.05, c, tasca=d)
    with posed((0, 0, 1.1), (0, -24, 0)):
        testa = liscio([(-1.5, 2.3), (-1.35, 3.2), (-0.75, 3.45), (0, 3.1), (0.75, 3.45), (1.35, 3.2), (1.5, 2.3), (1.0, 1.7), (0, 1.5), (-1.0, 1.7)], 5)
        s = scara([(testa, 1.4, 0.8), (tondo(0.85, 0.9, (0, 1.0)), 1.2, 0.7)], "verde", ((-0.75, 0.72, 0.42), (0.75, 0.72, 0.42)), "risata", (0, 2.45, 1.0), gambe=((-1.7, -0.1, -0.35), (1.5, 0.2, -0.7)), arti="1f8050", dx=(2.1, -0.6, 3.6, "aperta", 0.35), sx=(-1.9, -0.6, 2.0, "aperta", 0.3), bz=-0.3, bw=0.9, look=(0.9, -1, 0.7), motivo=pancia("e8f8a8", 0, 0.9, 0.55, 0.65), scarpe="1f8050", s_mano=1.25)
    cartaccia((1.75, -1.0, 5.45), 0.5)
    lineette((1.75, -1.0, 5.45), (10, 50, 90, 130), 0.65, 0.95, INK)
    return view((0, 0, 3.0), 64)


def card_23():
    """Plotozilla Interrogato a Sorpresa: assente. Lo dice lui, da dentro lo zaino."""
    aula("ffc8b8", cartina=True)
    yield
    corpo = liscio([(0.1, 3.9), (1.2, 4.5), (2.2, 3.9), (2.4, 2.9), (1.6, 2.2), (0.6, 2.2), (0.0, 2.9)], 5)
    scara([(corpo, 1.8, 1.0)], "notte", None, None, gambe=None, tubi=[[(0.4, -0.1, 3.4, 0.45), (-0.4, -0.3, 4.4, 0.3), (-1.3, -0.5, 4.2, 0.26), (-1.5, -0.6, 3.0, 0.26), (-1.45, -0.6, 2.0, 0.28)]], motivo=lambda p, n: "ffc295" if p.x < -0.05 and p.z > 1 else None)
    for i in range(7):
        pezzo(liscio([(0, 0), (0.35, 0.25), (0.9, 0.2), (1.0, -0.1), (0.4, -0.25)], 4), ("4a4a9a", "ffffff", "6a6ac0")[i % 3], (2.0 + 0.05 * i, -0.3 + 0.1 * i, 2.8 + i * 0.22), (0, 50 - i * 20, 0), 0.8, t=0.12)
    linee([[(1.0, -0.2, 2.4), (0.85, -0.35, 1.2), (1.0, -0.2, 0.1)], [(1.7, 0.1, 2.4), (1.95, -0.1, 1.2), (1.75, 0.1, 0.1)]] + [[(x, -0.2, 0.08), (x + d, -0.7, 0.04)] for x in (1.0, 1.75) for d in (-0.3, 0.05, 0.4)], "ff8f2e", 0.1, glow=0)
    zaino((-1.45, -0.5, 0), 1.25, "rosso", aperto=True, tasca="giallo")
    tube("bocca", [(-1.45 + math.cos(i * math.tau / 12) * 0.62, -0.55 + math.sin(i * math.tau / 12) * 0.4, 2.3, 0.12) for i in range(13)], flat("b82440"))
    scritta((-0.2, -0.6, 5.55), "?", 0.9, RED, 0.08)
    scritta((-2.0, -0.6, 5.2), "?", 0.7, BLUE, 0.07)
    # le uova, che ci hanno creduto
    ball("uovo", (0.2, -1.6, 0.45), (0.42, 0.4, 0.52), flat("fff0c8"))
    for q in (-1, 1):
        occhio((0.2 + q * 0.15, -1.95, 0.6), 0.14, (0, -1, 0.8))
    linee([[(0.05, -2.0, 0.3), (0.2, -2.03, 0.26), (0.35, -2.0, 0.3)]], INK, 0.03)
    return view((0, 0, 2.9), 66)


def card_24():
    """Plofodorso della Gita Annullata: chiusa da ieri sera, col pigiama dentro."""
    gita("sole", bus=False)
    pullman((3.6, 7.0, 0), 0.8)
    yield
    s = scara([(quadro(3.7, 2.8, (0, 2.1), 0.08, 0.35), 1.4, 0.5)], "arancio", ((-0.5, 0, 0.42), (0.5, 0, 0.42)), "urlo", (0, 2.6, 1.05), gambe=((-0.8, -0.5, 0), (0.8, -0.5, 0)), scarpe="8a4e2a", look=(0.2, -1, 0.7), open_=0.65, tilt=-22, ciglia=-22, bw=0.6, bz=-0.95, dx=(1.95, -1.1, 1.2, "aperta"), sx=(-1.95, -1.1, 1.2, "aperta"), motivo=lambda p, n: "8a4e2a" if abs(abs(p.x) - 1.45) < 0.16 else None)
    tube("manico", [(-0.6, 0, 3.45, 0.13), (-0.55, 0, 4.0, 0.13), (0.55, 0, 4.0, 0.13), (0.6, 0, 3.45, 0.13)], flat("8a4e2a"))
    for q in (-1, 1):
        linee([[(q * (0.72 + 0.12 * i), -1.0 - 0.12 * i, 2.4 - 0.28 * i * i * 0.4) for i in range(6)]], "58c8f7", 0.1, glow=0)
        pezzo(quadro(0.3, 0.42, tondi=0.05), YELLOW, (q * 1.45, -0.75, 3.05), t=0.15)
    pozza(0, -1.9, 2.2)
    pezzo(liscio([(0, 0.1), (0.8, 0.25), (1.0, -0.2), (0.75, -0.6), (0.1, -0.35)], 4), "a066f2", (1.7, 0.0, 3.4), (0, 20, 0), t=0.12)
    aereo((-1.6, 0.8, 6.0), (0, -12, 0), 0.75)
    return view((0, 0, 2.7), 66)


def card_25():
    """Gruccotto della Lavagna: lo hanno cancellato solo a meta."""
    lavagna((("1+1=3", 6.6, -1.4),), h=5.0, z=4.4, w=6.4, gessi=False)
    # le gambe sono ancora di gesso
    linee([[(-0.6, 4.1, 2.6), (-0.75, 4.1, 2.2), (-0.9, 4.1, 1.95), (-1.35, 4.1, 1.95)], [(0.65, 4.1, 2.6), (0.7, 4.1, 2.2), (0.8, 4.1, 1.95), (1.25, 4.1, 1.95)]], WHITE, 0.07, muto=True)
    yield
    s = scara([(liscio([(-1.3, 2.6), (-1.5, 3.8), (-1.1, 5.0), (0, 5.4), (1.1, 5.0), (1.5, 3.8), (1.3, 2.6), (0.6, 2.75), (0, 2.55), (-0.6, 2.75)], 5), 1.4, 0.8)], "azzurro", "storti", "smorfia", (0, 4.2, 1.15), gambe=None, dx=(1.6, -1.6, 1.55, "presa", 0.35), sx=(-1.7, -1.5, 1.6, "presa", 0.35), look=(0.2, -1, -0.7), capelli=5, motivo=lambda p, n: "ffffff" if p.z < 2.95 + 0.12 * math.sin(p.x * 9) else None)
    linee([[(-1.2, -0.2, 2.6), (-0.9, 0.8, 2.3), (-0.6, 0.0, 2.7), (-0.2, 0.7, 2.3), (0.2, 0, 2.6), (0.6, 0.6, 2.35), (1.0, 0, 2.6)]], WHITE, 0.06, muto=True)
    box("mensola", (5.2, 0.7, 0.24), flat("c07a3a"), (0, -1.5, 1.2), bevel=0.05)
    for x, c in ((-0.6, "ff9ac0"), (0.4, "ffe05a")):
        tube("gesso", [(x, -1.7, 1.42, 0.1), (x + 0.5, -1.75, 1.42, 0.1)], flat(c), per=2)
    fumo((0.1, -0.6, 2.2), 0.55)
    fumo((-1.3, -0.4, 2.3), 0.4, seed=4)
    fumo((1.3, -0.4, 2.3), 0.42, seed=6)
    return view((0, 0, 3.2), 66)


def card_26():
    """Plombagnac il Giustificato: niente ginnastica fino al 2040."""
    corridoio("ffe0a0", porte=("6fd0a0", "f58fb0"))
    yield
    testa = liscio([(-1.15, 5.7), (-0.75, 4.75), (0, 4.9), (0.75, 4.75), (1.15, 5.7), (1.35, 4.2), (0.75, 3.3), (0, 2.85), (-0.75, 3.3), (-1.35, 4.2)], 5)
    s = scara([(testa, 1.3, 0.7), (tondo(0.72, 0.95, (0, 2.3)), 1.1, 0.6)], "arancio", 2, "riso", (0, 4.15, 0.95), gambe=None, tubi=[[(0.7, 0.3, 2.0, 0.24), (1.6, 0.4, 1.7, 0.36), (2.1, 0.3, 2.6, 0.34), (2.0, 0.2, 3.3, 0.08)]], open_=0.55, look=(0.4, -1, 0), guance=True, motivo=lambda p, n: "ffffff" if (p.z < 3.95 - abs(p.x) * 0.5 and p.z > 2.95 and n.y < -0.1 and p.x < 1.3) or (p.z > 2.75 and p.x > 1.5) or ((p.x / 0.42) ** 2 + ((p.z - 2.2) / 0.62) ** 2 < 1 and n.y < 0) else None)
    ball("naso", s.front(0, 3.45), (0.17, 0.14, 0.13), flat(INK))
    linee([[(-0.35, 0, 1.6), (-0.4, -0.1, 0.2)]], PENCIL, 0.1, glow=0)
    ball("scarpa", (-0.45, -0.25, 0.16), (0.27, 0.36, 0.17), flat(BLUE))
    # il gesso, che ormai e un album
    g = scara([], "bianco", None, None, gambe=None, tubi=[[(0.4, -0.1, 1.75, 0.42), (0.6, -0.6, 1.0, 0.46), (0.7, -0.95, 0.42, 0.42)]], palle=[((0.72, -1.25, 0.38), (0.4, 0.5, 0.34))])
    cuori(((0.5, g.front(0.5, 1.35).y - 0.04, 1.3, 0.2),))
    stelle(((0.72, g.front(0.72, 0.85).y - 0.04, 0.85, 0.2),), BLUE)
    for q in (-1, 1):
        x = q * 1.3
        for d in (-0.16, 0.16):
            tube("stampella", [(x + d + q * 0.3, -0.8, 0.0, 0.07), (x + d, -0.5, 3.0, 0.07)], flat(WOOD), per=2)
        box("appoggio", (0.75, 0.24, 0.2), flat(RED), (x, -0.5, 3.05))
        braccio(s.lato(q, 2.75), (x + q * 0.1, -0.75, 1.95), "presa")
    return view((0, 0, 3.0), 66)


def card_27():
    """Gnotonocchio del Diario Firmato: firma leggibile, con quattro dita e un cuscinetto."""
    pagina("ffc2dc")
    yield
    testa = liscio([(-1.45, 5.5), (-0.85, 4.75), (0, 4.8), (0.85, 4.75), (1.45, 5.5), (1.6, 4.0), (1.0, 2.9), (0, 2.65), (-1.0, 2.9), (-1.6, 4.0)], 5)
    s = scara([(testa, 1.4, 0.8), (liscio([(-0.9, 2.9), (0.9, 2.9), (1.2, 1.2), (0.9, 0.5), (-0.9, 0.5), (-1.2, 1.2)], 5), 1.2, 0.7)], "grafite", 2, None, (0, 3.95, 1.05), gambe=((-0.6, -0.7, 0), (0.6, -0.7, 0)), scarpe="4a4e68", tubi=[[(-0.8, 0.2, 1.0, 0.24), (-2.0, 0.2, 0.9, 0.2), (-2.3, 0.2, 1.9, 0.17), (-1.9, 0.2, 2.4, 0.08)], [(0.8, -0.1, 2.3, 0.3), (1.7, -0.6, 2.6, 0.28), (1.9, -0.9, 3.6, 0.3)]], palle=[((1.92, -1.0, 3.9), (0.5, 0.35, 0.45))], iris="43bf5e", look=(0.7, -1, 0.0), open_=0.6, motivo=insieme(lambda p, n: "2f5fe0" if p.x > 1.35 and p.z > 3.2 and p.x + p.z > 5.05 else None, righe("4a4e68", 0.62, 0.35, 0.0), ))
    sulla(s, [[(-0.35, 3.2), (-0.17, 3.05), (0, 3.25)], [(0, 3.25), (0.17, 3.05), (0.35, 3.2)]], INK, 0.055)
    ball("naso", s.front(0, 3.4), (0.15, 0.12, 0.1), flat("ff85bd"))
    linee([[(q * 0.55, -0.75, 3.3 + d), (q * 1.75, -0.75, 3.35 + d * 3)] for q in (-1, 1) for d in (-0.08, 0.06)], INK, 0.03)
    for x, z in ((1.92, 3.85), (1.62, 4.2), (1.87, 4.3), (2.15, 4.2)):
        pezzo(tondo(0.18 if z < 4 else 0.1), "ffc2dc", (x, -1.38, z), t=0.06)
    quaderno((-0.75, -1.9, 0.9), (-32, 0, 0), 1.15, "43bf5e", True)
    for x, z, a in ((-1.4, 0.95, -10), (-0.15, 1.0, 15), (2.0, 5.6, 20), (-2.0, 6.0, -20)):
        t = empty((x, -2.35 if z < 2 else -0.3, z), (-32 if z < 2 else 0, a, 0), 0.75 if z < 2 else 1.0)
        for u, v, r in ((0, 0, 0.25), (-0.28, 0.32, 0.11), (0, 0.4, 0.11), (0.28, 0.32, 0.11)):
            pezzo(tondo(r, r * 0.85, (u, v)), BLUE, t=0.04, parent=t, muto=True)
    return view((0, 0, 3.05), 66)


def card_28():
    """Truzziffo della Ricreazione: la corda e lui. Si diverte un mondo."""
    cortile(scuola=True, albero=False)
    yield
    amico((-1.75, -1.6, 0), 1.0, "azzurro", "quadro", "riso", (1, -1, 0.6), su=True, capelli=3)
    amico((1.75, -1.6, 0), 1.0, "giallo", "triangolo", "riso", (-1, -1, 0.6), su=True, seed=4)
    amico((0, 0.6, 1.1), 1.25, "rosso", "tondo", "risata", (0, -1, -0.4), su=True, seed=2, capelli=2)
    pts = [(math.cos(math.radians(a)) * 2.35, -0.7 - 0.5 * math.sin(math.radians(a)), 1.6 + math.sin(math.radians(a)) * 3.6, 0.36) for a in range(182, -5, -20)]
    pts = [(-1.9, -0.6, 1.3, 0.12)] + pts + [(1.95, -0.6, 1.3, 0.12)]
    s = scara([(tondo(1.15, 0.85, (0, 5.3), 0.04), 1.2, 0.7, -1.1)], "rosa", "vicini", "lingua", (0, 5.5, 1.0), gambe=None, tubi=[pts], bz=-0.5, look=(0.2, -1, 0.1), motivo=lambda p, n: "dc4a90" if abs(p.x) > 1.05 and (math.atan2(p.z - 1.6, p.x) * 6.0) % 1 < 0.3 else None)
    linee([[(q * 2.75, -0.5, 1.6 + 1.2 * i), (q * 2.85, -0.5, 2.1 + 1.2 * i)] for q in (-1, 1) for i in range(3)], WHITE, 0.05, muto=True)
    return view((0, 0, 3.15), 62)


def card_29():
    """Patccomino Senza Compiti: li ha cercati. Ha trovato una famiglia di tarme."""
    pagina("a8e8c8")
    yield
    s = scara([(quadro(3.1, 3.4, (0, 2.5), 0.08, 0.7), 1.7, 0.7)], "viola", 2, "dentoni", (0, 3.2, 1.1), gambe="piedi", scarpe="ff8f2e", dx=(2.1, -1.0, 1.5, "aperta"), sx=(-2.1, -1.0, 1.5, "aperta"), look=(0.5, -1, 0.8), open_=0.8, tilt=-14, ciglia=-18)
    pezzo(quadro(1.7, 0.85, (0, 1.35), 0.03, 0.2), YELLOW, (0, -0.85, 0), t=0.35, R=0.2)
    linee([[(-0.6, -1.07, 1.6), (0.6, -1.07, 1.6)]], INK, 0.05)
    # la patta aperta, e dentro il buio
    pezzo(liscio([(-1.35, 4.05), (0, 4.45), (1.35, 4.05), (0.9, 3.95), (0, 4.0), (-0.9, 3.95)], 4), INK, (0, -0.5, 0.05), t=0.4)
    pezzo(liscio([(-1.4, 4.1), (-1.2, 5.3), (0, 5.6), (1.2, 5.3), (1.4, 4.1), (0, 4.4)], 5), "6a34c0", (0, 0.3, 0), t=0.3, R=0.2)
    for x, z, a, s_ in ((-1.6, 5.9, -15, 1.0), (0.2, 6.35, 10, 0.85), (1.75, 5.6, 25, 0.95)):
        t = empty((x, -0.5, z), (0, a, 0), s_)
        for q in (-1, 1):
            pezzo(liscio([(0, 0), (q * 0.35, 0.42), (q * 0.6, 0.25), (q * 0.35, -0.05), (q * 0.45, -0.32), (q * 0.15, -0.25)], 4), "d8c49a", t=0.06, parent=t)
        tube("corpo", [(0, -0.05, 0.2, 0.09), (0, -0.05, -0.25, 0.06)], flat("8a6a4a"), per=2).parent = t
        linee([[(0, -0.05, 0.25), (-0.14, -0.05, 0.48)], [(0, -0.05, 0.25), (0.14, -0.05, 0.48)]], INK, 0.025, t)
    linee([[(-0.9 + 0.3 * i, -0.6, 4.9 + 0.35 * i + 0.15 * (i % 2)) for i in range(4)]], PENCIL, 0.03, muto=True)
    return view((0, 0, 3.2), 64)


def card_30():
    """Bunebrax dell'Ultima Ora: contagia l'intero piano con uno sbadiglio."""
    biblioteca()
    yield
    muso = liscio([(-1.7, 1.9), (-1.6, 0.9), (0, 0.6), (1.6, 0.9), (1.7, 1.9), (1.35, 3.3), (1.0, 4.9), (0.5, 5.4), (-0.5, 5.4), (-1.0, 4.9), (-1.35, 3.3)], 5)
    s = scara([(muso, 2.0, 1.0), (tondo(0.38, at=(-0.95, 5.5)), 0.5, 0.3, 0.2), (tondo(0.38, at=(0.95, 5.5)), 0.5, 0.3, 0.2)], "azzurro", None, None, gambe=None, motivo=lambda p, n: "ffb8d4" if (abs(p.x) - 0.97) ** 2 + (p.z - 5.5) ** 2 < 0.05 else None, dx=(2.0, -1.0, 3.5, "aperta", 0.3), sx=(-2.0, -1.0, 1.1, "aperta", 0.3), arti="2a8ad6")
    for q in (-1, 1):
        occhio(s.front(q * 0.45, 4.65), 0.34, open_="chiuso")
        ball("narice", s.front(q * 0.4, 3.85), (0.13, 0.08, 0.17), flat("2a6ab0"))
    pts = tondo(1.25, 1.2, (0, 2.25), 0.04, 12)
    toppa(s, pts, "8a2444", 0.03)
    toppa(s, tondo(0.8, 0.45, (0, 1.6)), "ff7f96", 0.06)
    toppa(s, tondo(0.16, 0.24, (0, 3.0)), "ff7f96", 0.06)
    sulla(s, [pts + pts[:1]], INK, 0.07, 0.03)
    for x, z in ((-0.7, 1.3), (0.7, 1.3), (-0.65, 3.05), (0.65, 3.05)):
        p = s.front(x, z, 0.08)
        pezzo(quadro(0.34, 0.42, tondi=0.1), WHITE, p, t=0.2)
    gocce(((-0.85, -1.2, 4.5), (0.9, -1.2, 4.5)), 0.7)
    libri((-1.9, -1.7, 0), 3, 0.7, 3)
    return view((0, 0, 3.0), 66)


def card_31():
    """Patlamino il Rimandato: lo mandano fuori, e rimbalza dentro."""
    corridoio("d8e8ff", porte=(None, None), attaccapanni=False)
    box("porta", (3.0, 0.2, 5.6), sf("ff9a5a"), (-1.2, 4.4, 2.8), bevel=0.05)
    box("vetro", (1.2, 0.24, 1.3), sf("dff2fc"), (-1.2, 4.36, 4.2), bevel=0.03)
    ball("maniglia", (-0.1, 4.2, 2.6), 0.17, sf(GOLD))
    yield
    with posed((0.75, -0.9, 0.55), (0, 18, 0), (1.0, 1, 0.92)):
        s = scara([], "rosso", 2, "risata", (0, 1.8, 1.1), gambe=((-1.1, -0.6, -0.2), (0.9, -0.9, -0.3)), palle=[((0, 0, 1.55), (1.6, 1.3, 1.6))], scarpe=YELLOW, dx=(1.9, -1.0, 2.9, "aperta"), sx=(-1.9, -0.9, 2.6, "aperta"), look=(-0.4, -1, 0.3), bw=0.6, motivo=lambda p, n: "ffffff" if abs(p.z - 1.55 + p.x * 0.35) < 0.24 and False else "ffd22a" if abs(p.x * 0.35 + p.z - 2.72) < 0.14 or abs(p.x * 0.35 + p.z - 0.42) < 0.14 else None)
    lineette((-1.2, -0.6, 1.0), (165, 190, 215), 0.35, 0.9, INK)
    return view((0.3, 0, 2.9), 60)


def card_32():
    """Spembalauro della Ricreazione: a campana parte avvantaggiato."""
    cortile(campana=True, albero=False)
    yield
    corpo = liscio([(-1.5, 3.4), (-0.9, 4.2), (0.2, 4.2), (1.0, 3.8), (1.8, 4.1), (1.5, 3.2), (0.7, 2.7), (-0.6, 2.6)], 5)
    s = scara([(corpo, 1.4, 0.7), (tondo(0.72, 0.62, (-0.85, 6.05)), 1.0, 0.5, -0.2)], "rosa", ((-0.32, 0, 0.36), (0.34, 0.04, 0.36)), None, (-0.8, 6.2, 0.9), gambe=None, tubi=[[(-1.0, 0, 3.6, 0.42), (-1.75, -0.05, 4.4, 0.27), (-1.3, -0.1, 5.1, 0.24), (-0.55, -0.15, 5.45, 0.24), (-0.75, -0.2, 6.0, 0.3)]], look=(0.2, -1, -0.9), open_=0.85, motivo=lambda p, n: "dc4a90" if p.x > 0.75 and math.sin(p.x * 9 + p.z * 7) > 0.3 else None)
    pezzo(liscio([(-0.32, 0.3), (0.32, 0.3), (0.3, -0.1), (0.05, -0.5), (-0.35, -0.75), (-0.2, -0.3)], 5), YELLOW, s.front(-0.85, 5.72, 0.12), t=0.4, R=0.2)
    pezzo(liscio([(-0.6, 0.35), (0.3, 0.5), (1.1, 0.2), (0.9, -0.4), (0, -0.5)], 5), "dc4a90", (0.3, -0.75, 3.5), (0, -10, 0), t=0.2, R=0.15)
    tube("zampa", [(0.0, -0.1, 2.8, 0.11), (0.1, -0.3, 1.5, 0.11), (-0.05, -0.5, 0.12, 0.11)], flat(RED))
    tube("zampa", [(0.4, -0.1, 2.8, 0.11), (1.0, -0.7, 1.9, 0.11), (1.7, -0.5, 1.75, 0.11)], flat(RED))
    linee([[(-0.05, -0.5, 0.08), (-0.05 + d, -1.05, 0.05)] for d in (-0.4, 0, 0.4)] + [[(1.7, -0.5, 1.75), (2.15, -0.6, 1.75 + d)] for d in (-0.3, 0, 0.3)], RED, 0.1, glow=0)
    pezzo(tondo(0.3, 0.24, wob=0.15), "7c8298", (1.5, -1.7, 0.15), t=0.2)
    lineette((-0.05, -0.6, 0.25), (150, 170, 10, 30), 0.6, 0.95, WHITE)
    return view((0, 0, 3.3), 60)


def card_33():
    """Grugatto il Giustificato: dodici metri di garza. Per un taglietto di carta."""
    bagno()
    yield
    s = scara([(tondo(1.3, 1.2, (0, 3.7), 0.05), 1.5, 0.9), (tondo(1.05, 1.15, (0, 1.9), 0.05), 1.3, 0.8)], "turchese", 2, "muso", (0, 3.75, 1.1), gambe="piedi", scarpe=WHITE, look=(0.5, -1, -0.3), open_=0.7, tilt=-16, bw=0.4, bz=-0.62,
              motivo=lambda p, n: None if (p.z > 3.05 and p.z < 4.25 and abs(p.x) < 0.95 and n.y < 0) or (p.z + 0.35 * p.x + 0.06 * math.sin(p.x * 4)) % 0.42 < 0.04 else "ffffff" if (p.z + 0.35 * p.x) % 0.42 < 0.36 else "c4d2f0", dx=(1.8, -1.1, 2.6, "presa"), sx=(-1.8, -0.9, 2.2, "aperta"))
    lathe("rotolo", [(0.2, -0.5), (0.55, -0.5), (0.55, 0.5), (0.2, 0.5), (0.2, -0.5)], flat(WHITE), (1.85, -1.35, 2.75), (0, 82, -20))
    tube("cartone", [(1.3, -1.35, 2.72, 0.16), (2.45, -1.4, 2.8, 0.16)], flat("c4803f"), per=2)
    pezzo(liscio([(-0.4, 1.0), (0.4, 1.0), (0.45, 0.2), (0.7, -0.6), (0.4, -1.6), (-0.4, -1.5), (0.0, -0.7), (-0.3, 0.1)], 5), WHITE, (1.8, -1.75, 1.75), t=0.05)
    linee([[(-1.0, -0.4, 4.6), (-1.6, -0.5, 5.2), (-1.3, -0.5, 5.8), (-1.9, -0.5, 6.2)]], WHITE, 0.14, glow=0)
    # il taglietto
    linee([[(-1.95, -1.3, 2.75), (-1.95, -1.3, 3.25)]], WHITE, 0.13, glow=0)
    lineette((-1.95, -1.3, 3.2), (50, 90, 130), 0.3, 0.6, RED)
    pozza(-1.3, -1.6, 0.7, WHITE, 3)
    return view((0, 0, 3.1), 66)


def card_34():
    """Burumino della Ricreazione: agitare prima dell'uso. Ecco, basta cosi."""
    mensa()
    yield
    with posed((0, -0.3, 0.1), (0, -8, 0)):
        s = scara([(quadro(2.5, 3.9, (0, 2.75), 0.07, 0.18), 1.6, 0.35)], "azzurro", 2, "urlo", (0, 3.35, 1.05), gambe="largo", anca=0.6, scarpe=YELLOW, dx=(1.7, -1.2, 1.6, "aperta"), sx=(-1.7, -1.2, 1.7, "aperta"), pupil=0.22, open_=1, bw=0.5, motivo=lambda p, n: "ff8f2e" if p.z < 1.9 else "ffffff" if p.z < 2.05 or p.z > 4.45 else None)
        for x, z in ((-0.55, 1.5), (0.5, 1.35)):
            pezzo(tondo(0.33, wob=0.04), "ffb84a", (x, -0.85, z), t=0.08)
            linee([[(x, -0.92, z), (x + math.cos(a) * 0.26, -0.92, z + math.sin(a) * 0.26)] for a in (i * math.tau / 6 for i in range(6))], WHITE, 0.03, muto=True)
        tube("cannuccia", [(0.5, 0, 4.6, 0.14), (0.55, 0, 5.4, 0.14)], flat(RED), per=2)
        tube("cannuccia", [(0.55, 0, 5.4, 0.14), (1.15, -0.1, 5.85, 0.14)], flat(WHITE), per=2)
    tube("schizzo", [(0.45, -0.4, 5.85, 0.12), (1.2, -0.5, 6.15, 0.17), (1.95, -0.6, 5.7, 0.2), (2.3, -0.7, 4.6, 0.22), (2.35, -0.8, 3.4, 0.05)], flat("ff8f2e"))
    gocce(((1.75, -0.8, 6.4), (2.5, -0.8, 5.7), (2.0, -0.8, 3.9), (2.45, -0.8, 2.7), (1.45, -0.8, 5.5)), 0.7, "ff8f2e")
    amico((-1.95, -1.3, 0), 0.95, "rosa", "goccia", "oh", (0.8, -1, 0.9), seed=2)
    pozza(0.8, -1.5, 1.4, "ff8f2e")
    return view((0, 0, 3.05), 63)


def card_35():
    """Grubirello del Diario Firmato: firma tutto. Non e richiesto."""
    corridoio("ffcfe4", porte=("8fb8ff", "ffcf5a"), attaccapanni=False)
    yield
    s = scara([(raggi(5, 1.05, 2.15, (0, 2.9), wob=0.03), 1.5, 0.7)], "giallo", None, "ghigno", (0, 3.05, 1.1), gambe=((-0.8, -0.4, 0), (0.8, -0.4, 0)), anca=1.0, scarpe=RED, sx=(-1.95, -1.2, 2.2, "presa", 0.55), dx=(1.7, -1.1, 4.1, "aperta", 0.6), bz=-0.6, bw=0.5)
    y = s.front(0, 3.2).y - 0.1
    for q in (-1, 1):
        pezzo(tondo(0.46, 0.38, wob=0.05), INK, (q * 0.48, y, 3.25), t=0.14)
        linee([[(q * 0.62, y - 0.1, 3.4), (q * 0.42, y - 0.1, 3.18)]], WHITE, 0.04, muto=True)
    linee([[(-0.2, y, 3.35), (0.2, y, 3.35)]], INK, 0.07)
    penna((-1.95, -1.35, 1.55), (0, -14, 0), 0.65, BLUE)
    for x, c, f, q in ((-1.75, "azzurro", "goccia", 2), (0.05, "viola", "tondo", 3), (1.75, "verde", "quadro", 5)):
        amico((x, -2.0, -0.38), 0.95, c, f, "risata", (0.1 - x * 0.2, -0.6, 1), su=True, gambe=False, seed=q)
    quaderno((0.95, -2.1, 1.0), (0, 10, 0), 0.5, RED, True)
    foglio((-1.0, -1.9, 0.95), (0, -10, 0), 0.6, "niente")
    linee([[(-1.25 + i * 0.1, -2.0, 0.95 + (0.12 if i % 2 else -0.05)) for i in range(6)]], BLUE, 0.03, muto=True)
    stelle(((-2.1, 0.5, 5.6, 0.4), (2.1, 0.5, 5.9, 0.45), (0.2, 0.5, 6.0, 0.3)), "ffffff")
    return view((0, 0, 2.9), 62)


def card_36():
    """Blanelauro il Giustificato: a destra, a sinistra, e pure in mezzo."""
    pagina(None)
    yield
    # un paragrafo vivo, stretto tra due righelli
    zs = [0.95 + i * 0.44 for i in range(9)]
    forme = [(quadro(2.9, 0.36, (0, z), 0.0, 0.16), 0.7, 0.18) for z in zs]
    s = scara(forme, "blu", ((-0.45, 0, 0.42), (0.45, 0, 0.42)), "denti", (0, 3.75, 1.15), gambe=((-0.6, -0.2, 0), (0.6, -0.2, 0)), voxel=0.04, look=(0.0, -1, 0), pupil=0.3, open_=1, tubi=[[(0, 0.15, 1.0, 0.12), (0, 0.15, 4.4, 0.12)]], ciglia=-20, scarpe=RED, bz=-0.95, bw=0.62)
    for q in (-1, 1):
        t = empty((q * 1.95, -0.3, 2.9), (0, 0, 0))
        pezzo(quadro(0.75, 5.2, tondi=0.06), YELLOW, t=0.18, parent=t)
        linee([[(-q * 0.36, -0.12, -2.4 + i * 0.2), (-q * (0.02 if i % 5 == 0 else 0.18), -0.12, -2.4 + i * 0.2)] for i in range(25)], INK, 0.022, t, True)
        mano((q * 1.72, -0.75, 3.3 + q * 0.4), (q, 0, 0), "presa", BLUE)
        linee([[(q * 2.75, -0.3, z), (q * 2.45, -0.3, z)] for z in (1.6, 2.9, 4.2)], RED, 0.07, muto=True)
        linee([[(q * 2.45, -0.3, z), (q * 2.58, -0.3, z + d)] for z in (1.6, 2.9, 4.2) for d in (-0.14, 0.14)], RED, 0.07, muto=True)
    gocce(((-1.0, -0.6, 5.35), (1.05, -0.6, 5.5)), 0.8)
    return view((0, 0, 2.95), 66)


def card_37():
    """Gruccorello il Copione: copia i compiti, il banco e la libreria."""
    biblioteca()
    yield
    corpo = liscio([(-1.5, 2.2), (-1.1, 3.5), (0.1, 4.2), (1.0, 3.9), (1.5, 4.9), (1.75, 4.1), (2.0, 3.0), (1.5, 2.2), (0.6, 1.9), (-0.6, 1.8)], 5)
    cols = ("f5665a", "5aa0f5", "ffd23a", "6fc87a", "b48af0", "ff9a4a")
    s = scara([(corpo, 1.4, 0.7)], "lime", None, None, (1.0, 3.0, 1.0), gambe=None, tubi=[[(-1.2, 0.1, 2.5, 0.42), (-2.1, 0.1, 2.3, 0.3), (-2.2, 0.0, 1.2, 0.22), (-1.5, -0.1, 0.95, 0.18), (-1.35, -0.1, 1.6, 0.14), (-1.75, -0.1, 1.6, 0.08)]],
              motivo=lambda p, n: ("241c2b" if (p.x + 5) % 0.42 < 0.05 else cols[int((p.x + 5) / 0.42) * 5 % 6]) if p.x < 0.35 + 0.12 * math.sin(p.z * 6) else "68a828" if (p.x - 0.4) % 0.6 < 0.14 and p.z > 3.2 else None)
    a = s.front(1.15, 3.35)
    ball("torretta", a, (0.55, 0.5, 0.55), k.skin("t")).data
    k.paint(bpy.context.scene.objects[-1].data, lambda p, n: rgb("9ccc30"))
    occhio((a.x, a.y - 0.42, a.z), 0.4, (-1.0, -0.7, 0.5), 0.95, pupil=0.34)
    sulla(s, [[(0.95, 2.55), (1.4, 2.5), (1.85, 2.75)]], INK, 0.07)
    box("ripiano", (6.5, 1.0, 0.24), flat("a8683a"), (0, -0.4, 0.95), bevel=0.04)
    linee([[(x, -0.5, 2.2), (x + d, -0.8, 1.6), (x + d * 0.4, -0.95, 1.1)] for x, d in ((-0.8, -0.25), (-0.1, 0.25), (0.8, -0.2), (1.5, 0.25))], "68a828", 0.16, glow=0)
    foglio((0.35, -1.15, 1.75), (-10, -8, 0), 0.8, "conti")
    braccio((1.6, -0.5, 2.4), (1.25, -1.4, 1.75), "presa", "68a828")
    matitona((1.05, -1.6, 1.35), (0, 24, 0), 0.42, "rosso", 2.2)
    libri((-1.9, -0.6, 1.07), 2, 0.5, 4)
    return view((0, 0, 2.9), 66)


def card_38():
    """Sperurello il Copione: stesso compito, stessi errori, stessa macchia."""
    aula("cfeee0", cartina=False, finestra_=None)
    scritta((0, 4.3, 6.2), "=", 1.6, RED, 0.1)
    yield
    for q in (-1, 1):
        with posed((q * 1.4, -0.1, 0.7), (0, q * 3, 0)):
            scara([(tondo(1.15, 1.25, (0, 2.2), 0.06, 9, 5), 1.4, 0.8)], "arancio" if q < 0 else "azzurro", "storti", "smorfia", (0, 2.4, 0.95), gambe=None, look=(1.0, -1, -0.4), capelli=4, dx=(0.75, -1.35, 1.15, "presa", 0.25), sx=(-0.8, -1.3, 1.0, "aperta", 0.25), motivo=lambda p, n: "3a3a7a" if (p.x + 0.6) ** 2 + (p.z - 3.0) ** 2 < 0.045 else None)
        banco((q * 1.4, -1.3, 0), 1.0, w=2.6)
        foglio((q * 1.4 - 0.1, -1.75, 1.56), (-58, 0, 0), 0.85, "conti", voto="4")
        matitona((q * 1.4 + 0.65, -1.8, 1.6), (0, 26, 0), 0.4, "giallo", 2.0)
    return view((0, 0, 2.6), 60)


def card_39():
    """Morzzildo della Gita Annullata: la montagna l'ha fatta con quello che c'era."""
    aula("ffe0b0", cartina=False, zoccolo="ffb884", fila=False)
    yield
    banco((-0.9, 0.3, 0), 0.95, w=2.6)
    banco((1.1, 0.3, 0), 0.95, w=2.6)
    banco((0.1, 0.25, 1.43), 0.85, w=2.6)
    with posed((0.1, 0.1, 2.7), size=0.92):
        s = scara([(liscio([(-0.95, 0.4), (-1.1, 1.5), (-0.7, 2.45), (0, 2.6), (0.7, 2.45), (1.1, 1.5), (0.95, 0.4)], 5), 1.4, 0.8)], "rosso", 2, "risata", (0, 1.75, 1.0), gambe=((-0.55, -0.4, 0.02), (0.55, -0.4, 0.02)), scarpe="8a4e2a", dx=(1.55, -0.7, 2.5, "presa"), sx=(-1.6, -0.8, 0.9, "aperta"), bw=0.5, look=(0.4, -1, 0.3))
        lathe("casco", [(0.98, 0), (0.92, 0.45), (0.5, 0.85), (0, 0.95)], flat(YELLOW), (0, 0, 2.05), seg=24)
        zitto(ball("luce", (0, -0.98, 2.45), (0.2, 0.12, 0.2), flat("fffbe0", glow=1)))
    tube("asta", [(1.55, -0.65, 3.6, 0.07), (1.6, -0.65, 6.3, 0.07)], flat(WOOD), per=2)
    pezzo(liscio([(0, 0.5), (0.5, 0.62), (1.05, 0.45), (1.0, -0.2), (0.5, -0.05), (0, -0.25)], 4), BLUE, (1.6, -0.65, 5.75), t=0.08)
    tube("corda", [(-0.5, -0.8, 3.5, 0.06), (-1.2, -1.0, 2.4, 0.06), (-0.9, -1.0, 1.2, 0.06), (-1.9, -1.4, 0.05, 0.06)], flat(RED))
    amico((-1.9, -1.8, 0), 0.8, "azzurro", "tondo", "oh", (0.7, -0.8, 1), seed=6)
    pezzo(gira(nuvola_pts(4), s=0.75), WHITE, (-1.75, 0.6, 4.6), t=0.2)
    return view((0, 0, 3.1), 62)


def card_40():
    """Plofolauro il Giustificato: dal dentista ci e andato. Come testimone."""
    stanza("c4ecf0", "e4f0f4", ("8fd4dc", 2.0))
    finestra((-2.0, 4.5, 5.6), cosa="sole")
    yield
    dente = liscio([(-1.5, 4.8), (-0.8, 5.4), (0, 5.05), (0.8, 5.4), (1.5, 4.8), (1.65, 3.6), (1.3, 2.4), (1.1, 1.2), (0.75, 0.75), (0.45, 1.3), (0, 2.0), (-0.45, 1.3), (-0.75, 0.75), (-1.1, 1.2), (-1.3, 2.4), (-1.65, 3.6)], 5)
    s = scara([(dente, 1.6, 0.8)], "bianco", 2, "boh", (0, 3.9, 1.1), gambe=((-0.95, -0.3, 0), (0.95, -0.3, 0)), anca=0.76, scarpe=BLUE, dx=(2.0, -0.9, 3.0, "aperta"), sx=(-2.0, -0.9, 2.6, "aperta"), look=(0.6, -1, 0.2), open_=0.7, tilt=-18, guance=True, bw=0.42)
    # il fazzoletto annodato in testa
    tube("fazzoletto", [(math.sin(math.radians(a)) * 1.72, -0.35 - 0.45 * abs(math.cos(math.radians(a))), 4.0 + math.cos(math.radians(a)) * 1.42, 0.2) for a in range(0, 361, 24)], flat(RED), squash=0.6)
    for q in (-1, 1):
        pezzo(liscio([(0, 0), (q * 0.35, 0.65), (q * 0.75, 0.6), (q * 0.6, 0.05)], 4), RED, (0, -0.8, 5.5), t=0.2, R=0.12)
    lineette((1.75, -0.6, 3.7), (-30, 0, 30), 0.35, 0.7, RED)
    # il trapano, che aspetta
    lathe("lampada", [(0, 0), (0.95, 0), (0.75, 0.3), (0, 0.45)], flat(YELLOW), (1.75, 0.8, 5.9), (0, 20, 0))
    tube("braccio", [(1.9, 0.8, 6.3, 0.08), (2.4, 1.2, 7.5, 0.08)], flat("7c8298"), per=2)
    foglio((-2.1, -1.1, 3.35), (0, -12, 0), 0.7, "righe")
    return view((0, 0, 3.05), 66)


def card_41():
    """Blaruldo della Gita Annullata: e stata lei. E lo rifarebbe."""
    prato_disegnato("a8c0ec", "8fd06a", casa=True)
    yield
    with posed((0, 0, 4.3)):
        s = scara([(gira(nuvola_pts(6, 8, 0.7), s=2.35), 1.7, 0.8)], "grafite", 2, "ghigno", (0, 0.35, 1.3), gambe=None, look=(-0.2, -1, -1.0), open_=0.6, tilt=16, ciglia=18, dx=(2.4, -0.9, -1.3, "aperta", 0.45), sx=(-2.4, -0.9, -1.2, "aperta", 0.45), bw=0.62, motivo=lambda p, n: "a8b0cc" if p.z > 0.9 else None)
    rng = random.Random(4)
    linee([[(x, y, z), (x - 0.16, y, z - 0.6)] for x, y, z in ((rng.uniform(-2.2, 2.2), rng.uniform(-1, 1), rng.uniform(0.7, 2.9)) for _ in range(24))], BLUE, 0.06, muto=True)
    pezzo([(0.1, 0.9), (0.55, 0.9), (0.25, 0.25), (0.6, 0.25), (-0.25, -0.95), (0.0, -0.1), (-0.35, -0.1)], YELLOW, (0.2, -1.1, 2.15), size=0.95, t=0.15)
    for x, c, f, r in ((-1.6, "arancio", "quadro", -6), (0.0, "rosa", "tondo", 4), (1.55, "lime", "goccia", 6)):
        amico((x, -1.7, 0), 0.9, c, f, "muso", (0, -0.6, 1), rot=r, seed=3)
    umbrella((1.75, -1.75, 1.6), (0, 6, 0), RED, 0.62)
    zaino((-0.75, -2.0, 0), 0.4, "azzurro")
    return view((0, 0, 3.0), 62)


def card_42():
    """Sgraccomino il Rimandato: al mittente, tre volte."""
    corridoio("ffe8b4", porte=("a88ae8", None), attaccapanni=False)
    yield
    with posed((0, 0, 0), (0, 4, 0)):
        s = scara([(quadro(3.6, 3.1, (0, 2.5), 0.06, 0.12), 2.2, 0.3)], "marrone", ((-0.5, 0, 0.42), (0.5, 0, 0.42)), "muso", (-0.1, 3.3, 1.05), gambe="corsa2", anca=0.9, scarpe=BLUE, dx=(2.3, -0.8, 1.7, "aperta"), sx=(-2.3, -0.8, 2.9, "aperta"), look=(-0.6, -1, 0.3), open_=0.55, bw=0.5, bz=-0.8, motivo=lambda p, n: "e8c48a" if abs(p.x - 0.0) < 0.24 and (p.z > 3.95 or p.z < 1.2) else None)
        f = s.front(1.2, 3.55).y - 0.06
        for x, z, a, c in ((1.25, 3.5, 12, RED), (-1.25, 1.55, -16, BLUE), (0.75, 1.5, 8, RED)):
            t = empty((x, f, z), (0, a, 0), 1.0)
            linee([[(math.cos(i * math.tau / 14) * 0.42, 0, math.sin(i * math.tau / 14) * 0.36) for i in range(15)], [(-0.2, 0, 0.0), (0.22, 0, 0.0)], [(-0.2, 0, 0.0), (-0.05, 0, 0.13)], [(-0.2, 0, 0.0), (-0.05, 0, -0.13)]], c, 0.05, t, True)
        for x in (-0.55, -0.25):
            pezzo(quadro(0.0 + 0.44, 0.5, storto=0.02, tondi=0.02), "ff9ac0" if x < -0.4 else "8fd6fb", (x + 0.15, f - 0.02, 1.55), (0, x * 20, 0), t=0.04)
    linee([[(1.3 * math.cos(a), 0.6, 4.9 + math.sin(a) * 1.0) for a in (math.radians(q) for q in range(0, 181, 20))]], RED, 0.13, muto=True)
    pezzo([(-0.5, 0.3), (0.5, 0.3), (0, -0.45)], RED, (-1.3, 0.6, 4.75), t=0.1, muto=True)
    fumo((-2.0, -0.6, 0.4), 0.5)
    fumo((-2.4, -0.2, 0.9), 0.35, seed=3)
    return view((0, 0, 2.75), 64)


def card_43():
    """Grutognac il Copione: un occhio al compito di destra, uno a quello di sinistra."""
    aula("e4d4fa", cartina=False, finestra_=None, fila=False)
    yield
    for q, c, f in ((-1, "arancio", "quadro"), (1, "verde", "tondo")):
        amico((q * 1.95, 0.9, 0.7), 1.0, c, f, "riso" if q > 0 else "muso", (q * 0.3, -1, -0.8), 0.5, capelli=3, gambe=False)
        banco((q * 1.95, 0.0, 0), 0.8, w=2.3)
        foglio((q * 1.95, -0.35, 1.28), (-50, 0, 0), 0.85, "conti")
    corpo = liscio([(-1.9, 0.15), (-1.7, 0.75), (-0.6, 0.9), (0.6, 0.9), (1.4, 0.7), (1.5, 0.15)], 5)
    with posed((0.1, -1.7, 0)):
        s = scara([(corpo, 1.1, 0.4), (tondo(1.25, at=(-0.35, 1.65), wob=0.03), 1.2, 0.6, 0.35)], "giallo", None, "ghigno", (1.05, 1.0, 0.95), gambe=None, tubi=[[(0.95, 0, 0.6, 0.5), (1.0, -0.1, 1.2, 0.45)], [(0.8, -0.1, 1.4, 0.14), (0.3, -0.1, 3.4, 0.13), (-0.9, -0.1, 3.9, 0.12), (-1.55, 0.2, 3.1, 0.13)], [(1.15, -0.1, 1.4, 0.14), (1.2, -0.1, 3.2, 0.13), (1.75, -0.1, 3.75, 0.12), (1.95, 0.2, 3.0, 0.13)]], bz=-0.05, bw=0.5, palle=[((1.05, -0.15, 1.0), (0.72, 0.55, 0.7))], motivo=lambda p, n: ("ff85bd" if (math.atan2(p.z - 1.65, p.x + 0.35) / math.tau * 1.0 + math.hypot(p.x + 0.35, p.z - 1.65) * 1.7) % 1 < 0.5 else "f552b8") if math.hypot(p.x + 0.35, p.z - 1.65) < 1.24 and p.x < 0.55 and p.y > -0.75 else None)
        occhio((-1.6, 0.0, 2.75), 0.46, (-0.2, -1, -0.62), 0.95, pupil=0.4)
        occhio((2.0, 0.0, 2.65), 0.46, (0.1, -1, -0.62), 0.95, pupil=0.4)
    return view((0, 0, 2.6), 62)


def card_44():
    """Frozziffo della Ricreazione: meta per uno. Il verme ha scelto l'altra meta."""
    cortile(scuola=False)
    yield
    pts = liscio([(0, 4.4), (0.9, 4.75), (1.85, 4.1), (1.95, 2.8), (1.3, 1.3), (0.5, 0.9), (0, 1.1), (-0.5, 0.9), (-1.3, 1.3), (-1.95, 2.8), (-1.85, 4.1), (-0.9, 4.75)], 5)
    s = scara([(pts, 2.0, 1.0)], "rosso", 2, "risata", (-0.2, 3.2, 1.1), gambe="piedi", scarpe=GREEN, sx=(-2.3, -0.9, 3.9, "aperta"), dx=(2.1, -1.2, 2.0, "aperta", 0.35), look=(0.8, -1, 0.35), guance="b82440", bw=0.55)
    linee([[(0, 0, 4.3), (0.1, 0, 5.1)]], "8a5a2a", 0.13, glow=0)
    pezzo(liscio([(0.1, 4.8), (0.6, 5.5), (1.5, 5.5), (1.0, 4.85)], 5), GREEN, t=0.2, R=0.12)
    toppa(s, tondo(0.42, 0.38, (1.15, 3.95)), "8a1c30", 0.02)
    p = s.front(1.15, 3.95)
    verme([(p.x, p.y + 0.3, p.z), (p.x + 0.2, p.y - 0.35, p.z + 0.1), (p.x + 0.7, p.y - 0.4, p.z + 0.55), (p.x + 0.8, p.y - 0.45, p.z + 1.2)], 0.25, "lime", (-0.8, -1, -0.5))
    cuori(((2.2, -0.6, 6.3, 0.32),), "ff85bd")
    # il panino, diviso
    with posed((2.1, -1.45, 2.45), (0, 10, 0), 0.62):
        for z, c in ((0, "e8a85a"), (0.2, "43bf5e"), (0.36, "ffd22a"), (0.55, "e8a85a")):
            box("fetta", (1.2, 0.7, 0.2), flat(c), (0, 0, z), bevel=0.07)
    return view((0, 0, 3.15), 64)


def card_45():
    """Frobitto Interrogato a Sorpresa: aveva studiato, ma si e sciolto."""
    lavagna((("8x7=", 5.9),), muro="ffc4c0")
    yield
    lathe("cono", [(0, 0), (1.05, 2.3), (1.12, 2.3), (1.12, 2.55), (0, 2.5)], flat("f2b45a"), (0, 0, 0.35), seg=28)
    linee([[(-0.95 + i * 0.42, -1.12 + 0.3 * abs(i - 2.2), 2.6), (-0.3 + i * 0.13, -0.42, 1.0)] for i in range(5)], "c07a2a", 0.035, muto=True)
    pts = liscio([(-1.55, 3.2), (-1.4, 4.4), (-0.7, 5.3), (0.1, 5.75), (0.75, 5.2), (1.45, 4.4), (1.55, 3.2), (1.4, 2.3), (1.1, 1.9), (0.95, 2.6), (0.5, 2.6), (0.35, 1.5), (0.0, 1.4), (-0.15, 2.5), (-0.6, 2.6), (-0.8, 2.0), (-1.15, 1.8), (-1.3, 2.4)], 5)
    s = scara([(pts, 2.2, 0.9, -0.1)], "rosa", 2, "zigzag", (0, 4.0, 1.1), gambe=None, dx=(2.0, -1.1, 2.5, "aperta", 0.4), sx=(-2.0, -1.1, 2.9, "aperta", 0.4), pupil=0.26, open_=1, tilt=-20, ciglia=-20, look=(0.1, -1, 0.5), motivo=lambda p, n: "ffffff" if p.z > 5.0 + 0.1 * math.sin(p.x * 8) else None)
    ball("ciliegia", (0.12, -0.1, 5.95), 0.3, flat(RED))
    linee([[(0.12, -0.1, 6.2), (0.35, -0.1, 6.65)]], GREEN, 0.05, glow=0)
    gocce(((0.2, -1.2, 0.75), (-1.7, -0.9, 4.9), (1.75, -0.9, 4.8)), 0.8, "ff85bd")
    pozza(0, -0.6, 1.7, "ff85bd")
    tube("gambette", [(-0.3, 0.0, 0.5, 0.1), (-0.5, -0.3, 0.1, 0.1)], flat(PENCIL), per=2)
    tube("gambette", [(0.3, 0.0, 0.5, 0.1), (0.5, -0.3, 0.1, 0.1)], flat(PENCIL), per=2)
    return view((0, 0, 3.15), 66)


def card_47():
    """Ritognac Senza Compiti: la prima pagina e bianca. Anche le altre."""
    aula("d4e4ff", cartina=True, finestra_=None)
    yield
    s = scara([(quadro(1.5, 3.6, (0, 2.8), 0.05, 0.3), 1.1, 0.5)], "rosso", 2, "boh", (0, 3.9, 0.95), gambe="piedi", scarpe=BLUE, look=(-0.7, -1, 0.5), open_=0.85, tilt=-12, ciglia=-18, bw=0.4)
    # si apre come un cappotto
    for q in (-1, 1):
        t = empty((q * 0.7, -0.35, 2.55), (0, q * 3, q * 14))
        pezzo(quadro(1.75, 3.0, (q * 0.85, 0), 0.03, 0.1), RED, (0, 0.05, 0), t=0.1, parent=t)
        pezzo(quadro(1.6, 2.8, (q * 0.82, 0), 0.03, 0.06), WHITE, (0, -0.06, 0), t=0.1, parent=t)
        linee([[(q * 0.12, -0.14, z), (q * 1.55, -0.14, z)] for z in (i * 0.26 - 1.05 for i in range(9))], "8fb8ee", 0.02, t, True)
        for z in (-1.0, -0.4, 0.2, 0.8):
            tube("anello", [(q * -0.15, -0.1, z, 0.045), (q * 0.0, -0.25, z + 0.04, 0.045), (q * 0.14, -0.13, z, 0.045)], flat("7c8298"), per=4, seg=8).parent = t
        mano((q * 2.35, -0.95, 3.6), (0, 0, 1), "presa")
    gocce(((-1.1, -0.8, 4.9), (1.15, -0.8, 5.05), (1.0, -0.8, 4.3)), 0.75)
    linee([[(1.35, -1.0, 2.2), (1.55, -1.0, 2.35), (1.4, -1.0, 2.5)]], INK, 0.03, muto=True)
    verme([(0.35, -1.5, 0.3), (0.9, -1.6, 0.45), (1.4, -1.6, 0.25), (1.7, -1.6, 0.7)], 0.16, "lime", (-1, -1, 1), "boh")
    return view((0, 0, 2.95), 64)


def card_48():
    """Spetonocchio il Giustificato: partita ieri, e quasi arrivata."""
    corridoio("c8f0d0", porte=("ff9a5a", None), attaccapanni=False)
    orologio((1.7, 4.3, 6.2), 0.8, 10, 20)
    yield
    guscio = liscio([(-1.9, 1.35), (-1.7, 2.7), (-0.6, 3.8), (0.6, 3.75), (1.6, 2.7), (1.75, 1.35), (0, 1.1)], 5)
    with posed((-0.3, 0, 0)):
        scara([(guscio, 2.0, 1.0)], "arancio", None, None, gambe=None, motivo=lambda p, n: "d9561c" if min(abs((p.x * 0.9 + p.z * 0.55) % 1.1 - 0.55), abs((p.x * 0.9 - p.z * 0.55) % 1.1 - 0.55)) < 0.07 else None)
        s = scara([(tondo(0.95, 0.9, (1.6, 3.35), 0.05), 1.2, 0.7, -0.45)], "lime", 2, "dentoni", (1.65, 3.5, 0.85), gambe=None, tubi=[[(1.0, 0, 1.6, 0.4), (1.7, -0.2, 2.0, 0.38), (1.65, -0.4, 3.0, 0.38)], [(-1.2, -0.4, 1.4, 0.36), (-1.4, -0.7, 0.5, 0.34), (-1.4, -0.8, 0.2, 0.36)], [(0.7, -0.5, 1.4, 0.36), (0.9, -0.9, 0.5, 0.34), (0.95, -1.0, 0.2, 0.36)], [(-1.6, 0, 1.5, 0.25), (-2.2, 0, 1.3, 0.04)]], open_=0.55, look=(-0.3, -1, 0.3), bw=0.45)
        sveglia = empty((-0.15, -1.15, 2.4), (0, -6, 0), 0.75)
        pezzo(tondo(0.8, wob=0.03), BLUE, t=0.25, parent=sveglia)
        pezzo(tondo(0.62, wob=0.03), WHITE, (0, -0.1, 0), t=0.2, parent=sveglia)
        linee([[(0, -0.24, 0), (0.0, -0.24, 0.45)], [(0, -0.24, 0), (0.3, -0.24, 0.12)]], INK, 0.06, sveglia, True)
        zaino((-0.4, 0.2, 3.55), 0.75, "viola", (0, -8, 0))
    foglio((2.25, -1.2, 1.5), (0, 12, 0), 0.75)
    scie(((-2.7, -2.0, 0.7),), INK)

    return view((0, 0, 2.75), 64)


def card_49():
    """Gnolauro il Copione: bigliettini? Quali bigliettini?"""
    corridoio("bcd4f0", porte=(None, "7a8ad8"), attaccapanni=False)
    yield
    s = scara([(tondo(1.15, 1.05, (0, 4.4), 0.06), 1.4, 0.8), (quadro(1.7, 2.6, (0, 2.3), 0.04, 0.4), 1.1, 0.6)], "viola", 2, "ghigno", (0, 4.45, 1.0), gambe="piedi", scarpe=INK, look=(0.9, -1, 0.1), open_=0.5, tilt=10, ciglia=12, bw=0.48)
    rng = random.Random(3)
    for q in (-1, 1):
        t = empty((q * 0.75, -0.3, 2.4), (0, q * 4, q * 12))
        pezzo(liscio([(0, 1.2), (q * 1.35, 1.35), (q * 1.65, 0), (q * 1.75, -1.75), (q * 0.1, -1.7)], 5), "c4803f", (0, 0.02, 0), t=0.16, parent=t)
        pezzo(gira(liscio([(0, 1.1), (q * 1.25, 1.2), (q * 1.5, 0), (q * 1.55, -1.55), (q * 0.1, -1.5)], 5)), "f2d29a", (0, -0.09, 0), t=0.1, parent=t)
        for i, (x, z) in enumerate(((0.45, 0.75), (1.0, 0.75), (0.5, 0.05), (1.1, -0.05), (0.55, -0.7), (1.15, -0.85))):
            foglio((q * x, -0.2, z), (0, rng.uniform(-16, 16), 0), 0.42, "conti" if i % 2 else "righe", parent=t, color=(WHITE, "fff27a", "ffc2dc")[i % 3], seed=i)
        mano((q * 2.15, -0.85, 3.45), (0, 0, 1), "presa")
        pezzo(liscio([(0, 0.6), (q * 0.7, 0.35), (q * 0.55, -0.25), (0.0, -0.55)], 4), "a8642a", (q * 0.25, -0.75, 3.35), t=0.12)
    lathe("cappello", [(0, 0), (1.35, 0.02), (1.4, 0.14), (0.85, 0.16), (0.75, 0.85), (0, 0.8)], flat("c4803f"), (0, 0, 5.15), (6, 4, 0), seg=30)
    lathe("nastro", [(0.87, 0.15), (0.9, 0.15), (0.85, 0.4), (0.8, 0.4)], flat(INK), (0, 0, 5.15), (6, 4, 0), seg=30)
    foglio((0.9, -1.2, 0.35), (-50, 0, 25), 0.5, "conti")
    return view((0, 0, 3.05), 65)


def card_50():
    """Bucconocchio il Copione: copia pure il busto. Il busto non approva."""
    presidenza("a8d8c8", "e8c89a", coppe=False)
    yield
    # il busto
    lathe("piedistallo", [(0, 0), (0.95, 0), (0.95, 0.25), (0.65, 0.4), (0.65, 1.7), (0.95, 1.85), (0.95, 2.1), (0, 2.1)], flat("dfe3f0"), (-1.55, 0.2, 0), seg=30)
    with posed((-1.55, 0.1, 2.05)):
        s = scara([(tondo(0.85, 0.95, (0, 1.8), 0.05), 1.2, 0.6), (liscio([(-1.05, 0), (-0.95, 0.6), (-0.3, 1.0), (0.3, 1.0), (0.95, 0.6), (1.05, 0)], 5), 1.0, 0.4)], "bianco", 2, "muso", (0, 1.9, 0.75), gambe=None, open_=0.45, ciglia=20, look=(1, -1, 0), iris="7c8298", bw=0.4)
        tube("baffi", [(-0.45, -0.72, 1.5, 0.04), (0, -0.8, 1.62, 0.13), (0.45, -0.72, 1.5, 0.04)], flat("c4d2f0"))
        for a in range(20, 161, 28):
            ball("ricciolo", (math.cos(math.radians(a)) * 0.78, -0.15, 1.85 + math.sin(math.radians(a)) * 0.85), 0.27, flat("e6ebf8"))
    # la scimmia nella stessa posa
    for q, x in ((1, 1.45),):
        box("sgabello", (1.7, 1.2, 0.2), flat(RED), (x, 0, 1.3), bevel=0.05)
        for d in (-0.65, 0.65):
            tube("gamba", [(x + d, -0.3, 1.2, 0.08), (x + d * 1.15, -0.35, 0, 0.08)], flat(WOOD), per=2)
        with posed((x, -0.2, 1.35)):
            m = scara([(tondo(0.95, 0.95, (0, 2.35), 0.04), 1.3, 0.7), (tondo(0.38, at=(-1.05, 2.4)), 0.4, 0.2), (tondo(0.38, at=(1.05, 2.4)), 0.4, 0.2), (tondo(0.8, 0.85, (0, 0.85)), 1.1, 0.6)], "marrone", "vicini", "muso", (0, 2.55, 0.9), gambe=((-0.8, -0.8, 0.1), (0.8, -0.8, 0.1)), scarpe=None, arti="8a4e2a", ciglia=20, open_=0.45, look=(-1, -1, 0), dx=(0.75, -1.0, 1.5, "presa", 0.3), sx=(-1.15, -0.6, 0.6, "aperta", 0.3), tubi=[[(0.6, 0.3, 0.5, 0.15), (1.4, 0.3, 0.3, 0.13), (1.6, 0.3, 1.2, 0.11), (1.25, 0.3, 1.5, 0.08)]], bw=0.42, motivo=lambda p, n: "ffd9a8" if n.y < 0 and (((abs(p.x) - 0.3) / 0.42) ** 2 + ((p.z - 2.6) / 0.42) ** 2 < 1 or (p.x / 0.68) ** 2 + ((p.z - 1.95) / 0.42) ** 2 < 1 or (abs(p.x) - 1.07) ** 2 + (p.z - 2.4) ** 2 < 0.05) else None)
            tube("baffi", [(-0.42, -0.78, 2.05, 0.04), (0, -0.86, 2.16, 0.12), (0.42, -0.78, 2.05, 0.04)], flat("8a4e2a"))
            for a in range(20, 161, 28):
                ball("ricciolo", (math.cos(math.radians(a)) * 0.85, -0.15, 2.45 + math.sin(math.radians(a)) * 0.85), 0.28, flat("8a4e2a"))
    return view((0, 0, 2.9), 62)


def card_51():
    """Patrunocchio Senza Compiti: ci ha fatto una barca. Galleggia, che e gia un sei."""
    cortile("b8d4f4", scuola=True, albero=False)
    linee([[(x, 3, z), (x - 0.12, 3, z - 0.5)] for x, z in ((-2.6, 7), (-1.4, 5.8), (0.2, 7.4), (1.9, 6.4), (2.8, 7.5), (-2.9, 4.6), (2.7, 4.4))], BLUE, 0.04, muto=True)
    yield
    pozza(0, -0.2, 3.4, "58c8f7", 2, 0.75)
    with posed((0, 0, 1.0), (0, -5, 0)):
        s = scara([(liscio([(-0.95, 0.5), (-1.15, 1.9), (-0.75, 3.0), (0, 3.2), (0.75, 3.0), (1.15, 1.9), (0.95, 0.5)], 5), 1.4, 0.8)], "verde", 2, "risata", (0, 2.2, 1.05), gambe=None, dx=(1.9, -1.0, 2.5, "presa"), sx=(-1.8, -0.8, 3.0, "aperta"), look=(0.4, -1, 0.3), motivo=righe("b2e03c", 0.7, 0.35), bw=0.52)
        # la barca di compiti
        pezzo([(-2.4, 1.35), (-1.45, 1.0), (1.45, 1.0), (2.4, 1.35), (1.55, -0.35), (-1.55, -0.35)], WHITE, (0, -1.05, 0), t=0.14)
        pezzo([(-2.3, 1.2), (2.3, 1.2), (1.5, -0.2), (-1.5, -0.2)], "c4d2f0", (0, 0.5, 0), t=0.1)
        scritta((-0.75, -1.2, 0.42), "3x3", 0.55, BLUE, 0.045)
        scritta((0.95, -1.2, 0.4), "=6", 0.55, BLUE, 0.045)
        linee([[(-1.65, -1.2, 0.0), (1.6, -1.2, 0.0)]], "8fb8ee", 0.03, muto=True)
        barchetta((0, -0.1, 3.05), 0.95, (0, 6, 0), segni="6")
        matitona((1.95, -1.3, -0.9), (0, 4, 0), 0.72, "arancio", 4.2)
    for x, y in ((-1.9, -1.5), (0.1, -1.8), (1.6, -1.45)):
        linee([[(x - 0.5, y, 0.12), (x - 0.25, y, 0.24), (x, y, 0.12), (x + 0.25, y, 0.24), (x + 0.5, y, 0.12)]], WHITE, 0.05, muto=True)
    return view((0, 0, 2.85), 62)


def card_52():
    """Plobrax dell'Ultima Ora: tre mesi di scavi, con il cucchiaio della mensa."""
    corridoio("ffd4a8", porte=("6fb0f5", None), attaccapanni=False)
    cartello((2.0, 4.2, 5.4), None, asta=0, color=GREEN, w=1.8, h=1.0)
    linee([[(1.5, 4.05, 5.4), (2.5, 4.05, 5.4)], [(2.2, 4.05, 5.65), (2.5, 4.05, 5.4)], [(2.2, 4.05, 5.15), (2.5, 4.05, 5.4)]], WHITE, 0.08, muto=True)
    yield
    zitto(ball("buca", (0, -0.4, 0.0), (1.9, 1.1, 0.06), flat("4a3020")))
    s = scara([(liscio([(-1.35, 0.1), (-1.5, 1.6), (-1.1, 2.9), (0, 3.4), (1.1, 2.9), (1.5, 1.6), (1.35, 0.1)], 5), 1.7, 1.0, -0.3)], "notte", ((-0.36, 0, 0.27), (0.36, 0, 0.27)), "dentoni", (0, 2.5, 1.0), gambe=None, dx=(1.95, -1.1, 3.3, "presa", 0.55), sx=(-1.95, -1.1, 1.0, "aperta", 0.5), look=(0.5, -1, 0.3), arti="ffc295", r=0.14, s_mano=1.35, bz=-0.95, bw=0.42)
    tube("muso", [(0, -1.0, 2.1, 0.42), (0, -1.55, 2.15, 0.26)], flat("ffc295"), per=3)
    ball("naso", (0, -1.8, 2.17), 0.2, flat("ff85bd"))
    lathe("casco", [(1.2, 0), (1.05, 0.55), (0.5, 0.95), (0, 1.0)], flat(YELLOW), (0, -0.2, 2.95), (4, -5, 0), seg=26)
    zitto(ball("luce", (0.02, -1.25, 3.5), (0.24, 0.12, 0.24), flat("fffbe0", glow=1)))
    tube("cucchiaio", [(1.95, -1.3, 2.7, 0.08), (2.0, -1.3, 4.3, 0.08)], flat("c9cfe0"), per=2)
    pezzo(tondo(0.32, 0.45, wob=0.02), "c9cfe0", (2.02, -1.3, 4.7), t=0.2, R=0.15)
    rng = random.Random(4)
    for i in range(16):
        a = rng.uniform(0, math.tau)
        ball("zolla", (math.cos(a) * 2.0, -0.5 + math.sin(a) * 1.15, 0.12), (rng.uniform(0.25, 0.42), 0.3, rng.uniform(0.18, 0.36)), flat("a8683a"))
    box("mattonella", (1.2, 1.1, 0.14), flat("e8a86a"), (-2.05, -1.2, 0.75), (0, -58, 10), bevel=0.02)
    return view((0, 0, 2.75), 66)


def card_53():
    """Mordorso dell'Ultima Ora: pulisce per terra. Con la testa."""
    corridoio("d8f0f4", porte=("ff9ac0", "a8d86a"), attaccapanni=False)
    for x in (-1.2, 0.2, 1.6):
        sedia((x, 3.6, 0), 0.8, ("3f78f5", "f5483c", "ffd22a")[int(x + 1.3)])
    yield
    with posed((-0.3, 0, 0), (0, 10, 0)):
        tube("manico", [(0, 0, 3.4, 0.17), (0, 0, 6.6, 0.17)], flat("e2a050"), per=2)
        s = scara([(tondo(1.05, 1.15, (0, 2.75), 0.05), 1.4, 0.8)], "turchese", 2, "ghigno", (0, 2.95, 1.0), gambe=None, dx=(1.75, -0.8, 3.7, "aperta"), sx=(-1.75, -0.8, 3.2, "aperta"), look=(0.6, -1, -0.2), open_=0.7, bw=0.48)
        rows = []
        for i in range(17):
            a = i * math.tau / 17
            x, y = math.cos(a), math.sin(a)
            tube("frangia", [(x * 0.7, y * 0.5, 1.9, 0.2), (x * 1.3, y * 0.9 - 0.1, 1.1, 0.23), (x * 1.75 + 0.1 * math.sin(i * 2.0), y * 1.2 - 0.2, 0.16, 0.2)], flat((WHITE, "d8e4f8", "ffd9ea")[i % 3]))
    lathe("secchio", [(0, 0), (0.6, 0), (0.78, 1.1), (0.68, 1.1), (0, 0.9)], flat(RED), (1.85, -1.1, 0), seg=26)
    ball("acqua", (1.85, -1.1, 1.0), (0.66, 0.6, 0.1), flat("58c8f7"))
    for x, z, r in ((1.6, 1.5, 0.2), (2.05, 1.75, 0.26), (1.9, 2.3, 0.16), (-2.0, 1.4, 0.2), (-2.2, 2.0, 0.14)):
        ball("bolla", (x, -1.2, z), r, flat("d4f2ff"))
    cartaccia((-2.0, -1.5, 0.25), 0.3)
    lineette((-1.8, -1.0, 0.4), (160, 180, 200), 0.5, 0.9, "58c8f7")
    return view((0, 0, 3.0), 64)


def card_54():
    """Speccolauro il Rimandato: a settembre, poi giu, poi di nuovo a settembre."""
    pagina("a8dcfb")
    yield
    with posed((-1.1, -0.2, 5.9), (0, 172, 0), 0.8):
        scara([], "pesca", None, None, gambe=None, palle=[((0, 0, 0.7), (0.7, 0.45, 0.6))], tubi=[[(0, 0, 0.4, 0.55), (0, 0, -1.6, 0.5)], [(0.3, 0, 0.9, 0.24), (0.45, 0, 1.9, 0.2)], [(-0.15, -0.2, 1.0, 0.24), (-0.3, -0.45, 1.2, 0.2), (-0.3, -0.4, 0.8, 0.18)], [(-0.5, -0.1, 0.6, 0.2), (-0.75, -0.4, 0.95, 0.18)]])
        lathe("manica", [(0, 0), (0.75, 0), (0.7, 1.6), (0, 1.6)], flat(BLUE), (0, 0, -2.4))
    tube("spago", [(-1.3, -0.3, 4.5, 0.035), (-0.7, -0.1, 4.75, 0.035), (0.2, 0, 4.2, 0.035), (0.35, 0.1, 3.0, 0.035)], flat(INK), per=6, seg=8)
    with posed((0.35, 0, 0.55), (0, 12, 0)):
        s = scara([(tondo(1.65, at=(0, 1.7), wob=0.02, n=12), 1.0, 0.35, -0.35)], "verde", 2, "risata", (0, 1.95, 1.15), gambe=((-0.7, -0.5, -0.3), (0.9, -0.5, -0.1)), scarpe=RED, dx=(1.85, -1.0, 0.7, "aperta"), sx=(-2.0, -1.0, 1.0, "aperta"), look=(-0.5, -1, 0.9), bw=0.55, motivo=lambda p, n: "ffd22a" if math.hypot(p.x, p.z - 1.7) > 1.32 else None)
        lathe("disco", [(0, 0), (1.55, 0), (1.55, 0.35), (0, 0.4)], flat("1f8050"), (0, 0.75, 1.7), (90, 0, 0), seg=36)
    linee([[(2.45, 0, 1.2), (2.5, 0, 2.2), (2.45, 0, 3.1)], [(2.45, 0, 3.1), (2.2, 0, 2.8)], [(2.45, 0, 3.1), (2.68, 0, 2.8)], [(-2.1, 0, 3.0), (-2.15, 0, 2.1), (-2.1, 0, 1.2)], [(-2.1, 0, 1.2), (-2.35, 0, 1.5)], [(-2.1, 0, 1.2), (-1.85, 0, 1.5)]], RED, 0.08, muto=True)
    return view((0, 0, 3.0), 66)


def card_55():
    """Blazzitto il Giustificato: la strada era allagata. Lui ha dato una mano."""
    corridoio("d4d8f8", porte=("ffcf5a", "6fd0a0"))
    yield
    testa = tondo(1.15, 1.05, (0.1, 4.3), 0.05)
    corpo = liscio([(-1.9, 2.5), (-1.2, 2.3), (-0.4, 2.9), (0.8, 3.0), (1.35, 2.2), (1.1, 1.2), (0, 0.85), (-1.1, 1.1)], 5)
    s = scara([(testa, 1.4, 0.8, -0.1), (corpo, 1.5, 0.8)], "giallo", 2, None, (0.15, 4.5, 1.0), tubi=[[(0.15, 0, 3.7, 0.6), (0.25, 0, 3.0, 0.62), (0.2, 0, 2.3, 0.8)]], gambe=((-0.45, -0.4, 0.1), (0.75, -0.4, 0.1)), arti="ff8f2e", scarpe=None, look=(0.3, -1, 0.1), open_=0.75, tilt=-10)
    pezzo(liscio([(-0.7, 0.05), (-0.3, 0.3), (0.3, 0.3), (0.7, 0.05), (0.4, -0.25), (0, -0.32), (-0.4, -0.25)], 5), "ff8f2e", s.front(0.15, 3.9, 0.15), t=0.6, R=0.25)
    sulla(s, [[(0.4, 2.3), (0.9, 1.9), (0.45, 1.55), (0.0, 1.8)]], "ef9a1c", 0.05)
    for x in (-0.45, 0.8):
        tube("stivale", [(x, -0.35, 1.0, 0.33), (x, -0.4, 0.35, 0.32), (x + 0.02, -0.85, 0.22, 0.26)], flat(RED), per=5)
        lathe("bordo", [(0.3, 0), (0.42, 0), (0.42, 0.14), (0.3, 0.14)], flat(WHITE), (x, -0.35, 0.98), seg=20)
    umbrella((1.55, -0.8, 4.7), (0, 12, 0), BLUE, 1.15)
    braccio(s.lato(1, 2.3), (1.45, -1.0, 3.2), "presa", "ff8f2e")
    pozza(0.1, -1.1, 2.4)
    gocce(((-1.6, -0.8, 5.1), (-1.9, -0.8, 3.7), (-2.1, -1.0, 1.6), (-0.6, -1, 6.1)), 0.75)
    pezzo(liscio([(-0.6, 0), (-0.15, 0.28), (0.35, 0.05), (0.65, 0.3), (0.6, -0.25), (0.35, -0.02), (-0.15, -0.25)], 5), "ff8f2e", (-1.7, -1.9, 0.4), (0, 14, 0), t=0.3, R=0.15)
    ball("occhietto", (-2.05, -2.08, 0.48), 0.06, flat(INK))
    return view((0, 0, 3.15), 62)


def card_56():
    """Froruldo della Gita Annullata: il picnic si fa. Si sposta di trenta metri."""
    corridoio("cfeecb", porte=("f58fb0", "ffcf5a"))
    yield
    s = scara([(tondo(1.45, 1.3, (0, 4.0), 0.05), 1.5, 0.9), (tondo(0.48, at=(-1.15, 5.15)), 0.6, 0.3, 0.1), (tondo(0.48, at=(1.15, 5.15)), 0.6, 0.3, 0.1), (tondo(1.5, 1.5, (0, 1.75), 0.05), 1.6, 0.9)], "marrone", 2, "risata", (0, 4.25, 1.05), gambe=((-1.35, -1.3, 0.3), (1.35, -1.3, 0.3)), arti="8a4e2a", scarpe="8a4e2a", dx=(1.9, -1.3, 3.0, "presa", 0.5), sx=(-1.85, -1.1, 2.6, "aperta", 0.5), r=0.16, s_mano=1.2, look=(0.6, -1, -0.4), naso=INK, bw=0.5, bz=-0.85, motivo=lambda p, n: "ffd9a8" if (abs(p.x) - 1.16) ** 2 + (p.z - 5.15) ** 2 < 0.08 or n.y < 0 and (p.x / 0.8) ** 2 + ((p.z - 3.55) / 0.55) ** 2 < 1 or n.y < 0 and (p.x / 0.95) ** 2 + ((p.z - 1.75) / 1.0) ** 2 < 1 else None)
    # la tovaglia a quadri
    for i in range(6):
        for j in range(4):
            box("quadro", (0.85, 0.62, 0.05), flat(RED if (i + j) % 2 else WHITE), (-2.12 + i * 0.85, -2.9 + j * 0.62, 0.03), bevel=0.005)
    pane = [(-0.55, 0), (0.55, 0), (0, 0.85)]
    for dy, c, e in ((0, "ffc295", 1), (0.12, GREEN, 1.08), (0.22, YELLOW, 1.03), (0.34, "ffc295", 1)):
        pezzo(gira(pane, s=e), c, (1.95, -1.65 + dy, 3.05), (0, 8, 0), t=0.1)
    # le formiche portano via il resto
    for i, x in enumerate((-1.9, -1.0, -0.1)):
        for q, r in ((-0.2, 0.15), (0, 0.11), (0.2, 0.16)):
            ball("formica", (x + q, -2.1, 0.4), r, flat(INK))
        linee([[(x + q, -2.1, 0.35), (x + q * 1.4, -2.2, 0.1)] for q in (-0.18, 0, 0.18)], INK, 0.03, glow=0)
        for q in (-1, 1):
            zitto(ball("occhio", (x + 0.24 + q * 0.06, -2.25, 0.46), 0.05, flat(WHITE)))
    mela((-1.9, -2.1, 0.8), 0.42, (0, 10, 0))
    pezzo(gira(pane, s=0.7), "ffc295", (-1.0, -2.1, 0.6), t=0.25)
    ball("ciliegia", (-0.1, -2.1, 0.75), 0.2, flat(RED))
    return view((0, 0, 2.8), 64)


def card_57():
    """Froruffo della Gita Annullata: al museo doveva incontrare suo nonno."""
    gita("sole", bus=False)
    yield
    corpo = liscio([(-2.4, 0.9), (-1.2, 1.3), (-0.6, 0.7), (0.7, 0.7), (1.0, 1.9), (0.7, 3.0), (0.55, 3.5), (1.9, 3.7), (2.1, 4.5), (1.5, 5.3), (0.2, 5.6), (-0.9, 5.1), (-1.1, 4.0), (-1.1, 2.7), (-1.6, 1.9), (-2.5, 1.5)], 5)
    s = scara([(corpo, 1.6, 0.8)], "verde", ((-0.45, 0.05, 0.4), (0.42, 0.05, 0.4)), None, (0.3, 4.85, 1.0), gambe=None, look=(0.4, -1, 0.5), open_=0.7, tilt=-20, ciglia=-20, tubi=[[(-0.4, -0.3, 1.2, 0.5), (-0.5, -0.5, 0.5, 0.36), (-0.4, -0.8, 0.2, 0.34)], [(0.5, -0.3, 1.2, 0.5), (0.6, -0.5, 0.5, 0.36), (0.75, -0.8, 0.2, 0.34)]], motivo=insieme(pancia("e8f8a8", 0.15, 1.9, 0.55, 1.0), pois("1f8050", 0.8, 0.13)))
    sulla(s, [[(0.3, 3.85), (0.9, 4.1), (1.5, 4.0), (1.95, 4.15)]], INK, 0.07)
    for x in (0.7, 1.15, 1.6):
        p = s.front(x, 4.05, 0.03)
        pezzo([(-0.13, 0), (0.13, 0), (0, -0.28)], WHITE, p, t=0.08)
    for i, (x, z, a) in enumerate(((-0.72, 5.12, -40), (-0.98, 4.4, -72), (-1.0, 3.5, -88), (-1.02, 2.7, -70), (-1.6, 1.85, -40))):
        pezzo([(-0.3, 0), (0.3, 0), (0, 0.55)], "ff8f2e", (x, 0.1, z), (0, a, 0), t=0.2)
    braccio((0.75, -0.5, 2.9), (1.55, -1.1, 2.7), "tre", "1f8050", 0.13)
    braccio((0.0, -0.8, 2.8), (0.65, -1.35, 2.3), "tre", "1f8050", 0.13)
    # la foto del nonno
    t = empty((2.0, -1.3, 2.65), (0, 12, 0), 0.9)
    pezzo(quadro(1.15, 1.45, tondi=0.04), WHITE, t=0.08, parent=t)
    pezzo(quadro(0.92, 1.0, (0, 0.12), tondi=0.03), "9ad8f8", (0, -0.05, 0), t=0.05, parent=t)
    pezzo(gira(corpo, (0.05, -0.3), 0.15), "fff0c8", (0, -0.09, 0), t=0.03, parent=t)
    zitto(ball("occhio", (0.1, -0.12, 0.42), 0.035, flat(INK))).parent = t
    zaino((-1.9, -1.2, 0), 0.65, "rosso")
    gocce(((1.25, -1.0, 4.4),), 0.6)
    return view((0, 0, 3.0), 62)


def card_58():
    """Plofomino Interrogato a Sorpresa: sta cercando la gomma. Da martedi."""
    aula("f4d8a0", cartina=False, finestra_=None, fila=False)
    lineette((0, 3.5, 5.6), range(200, 345, 28), 0.9, 1.7, RED)
    scritta((0, 3.5, 6.0), "!", 1.2, RED, 0.12)
    yield
    banco((0, -0.3, 0), 1.45, w=3.4, h=1.9)
    with posed((0, -0.75, 0)):
        s = scara([(liscio([(-1.35, 0.05), (-1.3, 1.1), (-0.7, 1.75), (0, 1.85), (0.7, 1.75), (1.3, 1.1), (1.35, 0.05)], 5), 1.6, 0.9)], "fucsia", 2, "boh", (0, 1.05, 1.0), gambe=None, dx=(1.0, -1.2, 0.25, "aperta", 0.2), sx=(-1.0, -1.2, 0.25, "aperta", 0.2), look=(0.1, -1, 0.9), pupil=0.26, open_=1, bz=-0.62, bw=0.35)
    # i chewing gum attaccati sotto, e il quaderno sopra
    for x, c in ((-1.4, "ff85bd"), (-0.5, "b2e03c"), (1.1, "ff85bd")):
        tube("gomma", [(x, -1.25, 2.1, 0.17), (x + 0.03, -1.27, 1.85, 0.07), (x + 0.02, -1.27, 1.7, 0.1)], flat(c), per=4)
    quaderno((-1.1, -0.7, 2.86), (-78, 0, 10), 0.9, BLUE)
    libri((1.4, -0.4, 2.75), 2, 0.75, 3)
    foglio((0.2, -1.3, 2.45), (-20, 0, 4), 0.6, "conti", voto="4")
    gocce(((-1.7, -1.4, 1.6), (1.75, -1.4, 1.55)), 0.65)
    return view((0, 0, 2.6), 70)


def card_59():
    """Ritolauro della Lavagna: la geometria e tutta una trappola."""
    lavagna((), muro="ffe0b8", h=4.8, z=4.5, w=6.4)
    c = V((0.0, 4.1, 4.3))
    rag = [V((math.cos(a), 0, math.sin(a))) for a in (math.radians(q) for q in range(0, 360, 45))]
    linee([[c, c + d * 3.0] for d in rag] + [[c + rag[i] * r, c + rag[(i + 1) % 8] * r] for r in (0.8, 1.5, 2.15) for i in range(8)], WHITE, 0.035, muto=True)
    for x, z, q in ((2.2, 6.2, "90"), (-2.3, 2.7, "45")):
        scritta((x, 4.05, z), q, 0.5, "ffe05a", 0.045)
    yield
    linee([[(0, 0, 8.5), (0, 0, 4.4)]], WHITE, 0.05, glow=0)
    s = scara([(tondo(1.35, 1.25, (0, 3.1), 0.04), 1.7, 1.0)], "notte", 3, "zanne", (0, 3.35, 1.1), gambe=None, look=(0.2, -1, -0.2), bw=0.55, motivo=None, bz=-0.85)
    for q in (-1, 1):
        for i, (a, b, c_) in enumerate((((1.7, 4.7), (2.3, 4.2), 3.6), ((2.0, 3.9), (2.5, 3.0), 3.3), ((1.9, 3.0), (2.4, 1.6), 2.9), ((1.5, 2.2), (1.7, 0.7), 2.5))):
            linee([[(q * 1.1, 0, c_), (q * a[0], -0.4, a[1]), (q * b[0], -0.6, b[1])]], INK, 0.09, glow=0)
        ball("scarpina", (q * 1.72, -0.65, 0.65), (0.22, 0.28, 0.15), flat(RED))
        ball("scarpina", (q * 2.42, -0.65, 1.55), (0.22, 0.28, 0.15), flat(RED))
    # la squadra e il goniometro, presi al volo
    t = empty((2.25, -0.9, 4.5), (0, 20, 0), 0.75)
    for p, q in (((-0.6, -0.5), (0.7, -0.5)), ((0.7, -0.5), (-0.6, 0.9)), ((-0.6, 0.9), (-0.6, -0.5))):
        tube("squadra", [(p[0], 0, p[1], 0.13), (q[0], 0, q[1], 0.13)], flat(YELLOW), per=2, seg=8).parent = t
    pezzo([(math.cos(math.radians(a)) * 0.6, math.sin(math.radians(a)) * 0.6) for a in range(0, 181, 15)] + [(math.cos(math.radians(a)) * 0.32, 0.08 + math.sin(math.radians(a)) * 0.25) for a in range(180, -1, -20)], "a8e8ff", (-2.2, -0.9, 4.3), (0, -16, 0), t=0.1)
    return view((0, 0, 3.3), 59)


def card_60():
    """Cicccognac il Rimandato: stesso banco dalla prima elementare. Non esce piu."""
    aula("ffd8dc", fila=False)
    yield
    testa = liscio([(-1.3, 4.9), (-0.7, 5.6), (0.7, 5.6), (1.3, 4.9), (1.15, 3.7), (0, 3.2), (-1.15, 3.7)], 5)
    s = scara([(testa, 1.5, 0.8, -0.2), (tondo(1.0, 1.15, (-1.85, 4.7), 0.08), 0.4, 0.3, 0.1), (tondo(1.0, 1.15, (1.85, 4.7), 0.08, seed=5), 0.4, 0.3, 0.1), (tondo(1.65, 1.5, (0, 2.3), 0.04), 1.8, 1.0, 0.2)], "azzurro", 2, None, (0, 4.75, 1.0), gambe=None, look=(0.2, -1, 0.2), open_=0.6, tilt=-14, ciglia=-10, tubi=[[(0, -0.7, 4.1, 0.36), (0.05, -1.15, 3.3, 0.3), (0.35, -1.45, 2.5, 0.26), (0.95, -1.5, 2.3, 0.2), (1.2, -1.45, 2.8, 0.17)], [(-1.1, -0.4, 1.5, 0.45), (-1.75, -0.9, 0.9, 0.42), (-1.7, -1.0, 0.3, 0.45)], [(1.1, -0.4, 1.5, 0.45), (1.75, -0.9, 0.9, 0.42), (1.7, -1.0, 0.3, 0.45)]], motivo=lambda p, n: "ffb8d4" if ((abs(p.x) - 1.9) / 0.65) ** 2 + ((p.z - 4.65) / 0.75) ** 2 < 1 and abs(p.x) > 1.25 and n.y < 0 else "ffffff" if p.z < 0.42 and abs(p.x) > 1.2 and math.sin(p.x * 14) > -0.2 and n.y < -0.3 else None)
    sulla(s, [[(-0.6, 3.75), (-0.42, 3.62), (-0.3, 3.68)]], INK, 0.06)
    banco((0, -1.35, 0.75), 0.62, w=2.7, color=YELLOW)
    matitona((1.18, -1.75, 2.3), (0, -30, 0), 0.32, "rosso", 1.8)
    foglio((-0.3, -1.75, 1.72), (-55, 0, -5), 0.55, "conti", voto="4")
    barchetta((0.05, -0.6, 5.35), 0.7, (0, -8, 0), segni="4")
    return view((0, 0, 3.1), 62)


def card_61():
    """Cicrubrax Interrogato a Sorpresa: a domanda risponde con una domanda."""
    lavagna((("?+?=?", 6.2),), muro="d8c4f8", x=0.0)
    yield
    curva = [(-1.25, 0, 4.2, 0.55), (-1.15, 0, 5.3, 0.58), (0, 0, 5.95, 0.62), (1.2, 0, 5.3, 0.62), (1.15, 0, 4.2, 0.6), (0.25, 0, 3.3, 0.55), (0.05, 0, 2.2, 0.5)]
    s = scara([], "rosso", ((-0.4, 0, 0.36), (0.42, 0.06, 0.42)), "smorfia", (0.25, 5.05, 1.0), gambe=None, tubi=[curva], palle=[((0.25, -0.05, 4.95), (1.05, 0.62, 0.95)), ((0.05, 0, 0.75), (0.65, 0.55, 0.62))], look=(-0.5, -1, -0.8), ciglia=None, bz=-0.62, bw=0.42, dx=(1.7, -1.0, 2.5, "aperta", 0.36), sx=(-1.5, -1.0, 2.1, "punta", 0.36))
    amico((-1.6, -1.5, 0), 1.0, "giallo", "goccia", "boh", (0.7, -1, 0.9), 0.95, seed=2)
    gocce(((-2.2, -1.5, 2.2), (-1.0, -1.6, 2.4)), 0.6)
    return view((0, 0, 3.35), 62)


def card_62():
    """Trucconocchio il Rimandato: arriva settembre, lui e ancora a giugno."""
    aula("ffd8a0", cartina=False)
    yield
    s = scara([(quadro(3.1, 3.6, (0, 2.9), 0.06, 0.15), 0.9, 0.3)], "bianco", None, "risata", (0, 2.55, 1.1), gambe="largo", anca=0.8, scarpe="ff8f2e", dx=(2.1, -1.1, 3.9, "presa"), sx=(-2.1, -0.9, 2.2, "aperta"), bw=0.55, motivo=lambda p, n: RED if p.z > 3.85 else None, bz=-0.55)
    for x in (-0.9, 0, 0.9):
        tube("anello", [(x, -0.3, 4.5, 0.07), (x, -0.25, 4.95, 0.07), (x, 0.25, 4.95, 0.07), (x, 0.3, 4.5, 0.07)], flat("7c8298"), per=4)
    scritta((0, s.front(0, 4.2).y - 0.05, 4.22), "30-6", 0.55, WHITE, 0.06)
    y = s.front(0, 3.2).y - 0.08
    for q in (-1, 1):
        pezzo(tondo(0.5, 0.4, wob=0.05), INK, (q * 0.55, y, 3.2), t=0.12)
        linee([[(q * 0.55 + 0.15, y - 0.1, 3.36), (q * 0.55 - 0.05, y - 0.1, 3.14)]], WHITE, 0.045, muto=True)
    linee([[(-0.2, y, 3.3), (0.2, y, 3.3)]], INK, 0.07)
    # il gelato, e i fogli che volano via
    lathe("cono", [(0, 0), (0.32, 0.8), (0, 0.8)], flat("f2b45a"), (2.1, -1.35, 3.6), (0, 8, 0), seg=18)
    for x, z, c in ((-0.12, 1.0, "ff85bd"), (0.2, 1.05, "b2e03c"), (0.05, 1.4, "fff0c8")):
        ball("pallina", (2.2 + x, -1.35, 3.6 + z), 0.32, flat(c))
    for x, z, a, c in ((-2.0, 5.7, -20, "31-8"), (-2.2, 4.2, 14, "1-9"), (1.2, 6.0, 12, "15-7")):
        t = empty((x, -0.4, z), (0, a, 0), 0.8)
        pezzo(quadro(1.1, 1.15, storto=0.04, tondi=0.04), WHITE, t=0.05, parent=t)
        pezzo(quadro(1.1, 0.3, (0, 0.42), tondi=0.03), RED, (0, -0.03, 0), t=0.05, parent=t)
        scritta((0, -0.08, -0.12), c, 0.36, INK, 0.035, parent=t, passo=0.78)
    return view((0, 0, 3.1), 62)


def card_63():
    """Bumbadorso della Gita Annullata: il mare no. La sabbia se l'e portata da casa."""
    aula("bfe8fa", cartina=False, fila=False, zoccolo="7fd0e8")
    yield
    pezzo(liscio([(-3.4, 0), (-2.4, 0.5), (-0.8, 0.75), (0.9, 0.7), (2.4, 0.45), (3.4, 0), (0, -0.3)], 6), "ffdf9a", (0, -0.6, 0), t=3.0, R=1.2)
    s = scara([(liscio([(-1.75, 2.0), (-1.2, 2.9), (0, 3.2), (1.2, 2.9), (1.75, 2.0), (1.1, 1.2), (0, 1.0), (-1.1, 1.2)], 5), 1.5, 0.9, -0.6)], "rosso", None, "risata", (0, 2.1, 1.0), gambe=None, bz=-0.2, bw=0.6)
    for q in (-1, 1):
        linee([[(q * 0.5, -0.7, 2.95), (q * 0.6, -0.8, 3.75)]], "b82440", 0.12, glow=0)
        occhio((q * 0.62, -0.85, 4.0), 0.4, (0.2, -1, 0.1), 0.6, 0, None)
        for i in range(3):
            linee([[(q * (1.2 + 0.05 * i), -0.7, 1.75 - i * 0.2), (q * (2.0 - i * 0.1), -1.0, 1.85 - i * 0.35), (q * (2.3 - i * 0.2), -1.2, 1.0 - i * 0.25)]], "b82440", 0.12, glow=0)
        c = V((q * 2.05, -1.0, 3.55))
        linee([[(q * 1.4, -0.7, 2.4), (q * 2.0, -0.9, 2.6), tuple(c)]], "b82440", 0.17, glow=0)
        pezzo(liscio([(-0.45, -0.1), (-0.55, 0.45), (-0.3, 0.95), (-0.08, 0.45), (0.1, 0.42), (0.4, 0.95), (0.55, 0.4), (0.4, -0.1), (0, -0.3)], 5), "f5483c", c, (0, q * 10, 0), t=0.5, R=0.25)
    # la palma di cartone, l'ombrellone e il secchiello
    umbrella((-0.9, 0.7, 4.8), (0, -10, 0), YELLOW, 1.7)
    lathe("secchiello", [(0, 0), (0.36, 0), (0.5, 0.75), (0.42, 0.75), (0, 0.65)], flat(BLUE), (1.55, -1.9, 0.35), (0, 8, 0), seg=22)
    tube("manico", [(1.1, -1.9, 1.05, 0.04), (1.6, -1.9, 1.5, 0.04), (2.1, -1.9, 1.05, 0.04)], flat(BLUE))
    for x, w in ((-1.9, 0.5), (-1.05, 0.38)):
        lathe("castello", [(0, 0), (w * 1.1, 0), (w * 0.85, 0.75), (0, 0.75)], flat("ffcf7a"), (x, -1.9, 0.25), seg=20)
    pezzo([(0, 0), (0.55, 0.2), (0, 0.4)], RED, (-1.9, -1.9, 1.25), t=0.05)
    linee([[(-1.9, -1.9, 0.95), (-1.9, -1.9, 1.7)]], INK, 0.035)
    return view((0, 0, 3.0), 62)


def card_64():
    """Spegabrax del Diario Firmato: e la firma della mamma. La mamma e una gallina."""
    pagina("ffd08a")
    yield
    corpo = liscio([(-2.0, 3.9), (-1.5, 3.0), (-0.5, 3.1), (0.1, 3.9), (0.3, 5.1), (0.9, 5.6), (1.6, 5.2), (1.7, 4.3), (1.6, 2.9), (0.9, 1.7), (-0.4, 1.4), (-1.5, 1.9), (-2.1, 2.9)], 5)
    s = scara([(corpo, 1.7, 0.9)], "bianco", ((-0.33, 0, 0.32), (0.38, 0.05, 0.36)), None, (0.95, 4.85, 1.0), gambe=None, look=(-0.2, -1, -0.9), open_=0.6, tilt=12, ciglia=14)
    pezzo(liscio([(-0.3, 0.1), (0, 0.28), (0.3, 0.1), (0, -0.4)], 4), "ff8f2e", s.front(0.98, 4.4, 0.1), t=0.6, R=0.25)
    pezzo(liscio([(-0.16, 0.1), (0.16, 0.1), (0.22, -0.4), (0, -0.55), (-0.22, -0.4)], 4), RED, s.front(0.98, 3.9, 0.08), t=0.25, R=0.12)
    pezzo(liscio([(-0.6, 0), (-0.55, 0.55), (-0.25, 0.3), (0, 0.75), (0.2, 0.3), (0.55, 0.55), (0.55, 0)], 4), RED, (0.95, 0, 5.4), t=0.35, R=0.15)
    pezzo(liscio([(-0.9, 0.3), (-0.1, 0.45), (0.7, 0.1), (0.4, -0.45), (-0.2, -0.3), (-0.4, -0.6), (-0.8, -0.25)], 5), "c4d2f0", (-0.35, -0.95, 2.75), t=0.25, R=0.15)
    for x, d in ((-0.35, -0.1), (0.75, 0.3)):
        linee([[(x, -0.2, 1.6), (x + d * 0.5, -0.5, 0.9), (x + d, -0.9, 0.35)]] + [[(x + d, -0.9, 0.35), (x + d + q, -1.35, 0.25)] for q in (-0.45, 0, 0.45)], "ff8f2e", 0.12, glow=0)
    # il diario per terra, con gli sgorbi
    with posed((0.5, -1.55, 0.06), (-72, 0, 0)):
        quaderno((0, 0, 0.0), size=1.55, color=RED, aperto=True)
        rng = random.Random(2)
        for x, z, a in ((0.6, 0.35, 10), (1.4, -0.2, 40), (1.0, -0.7, -20), (0.45, -0.4, 70)):
            linee([[(x, -0.12, z), (x + math.cos(math.radians(a + q)) * 0.42, -0.12, z + math.sin(math.radians(a + q)) * 0.42)] for q in (50, 90, 130)], INK, 0.05, muto=True)
    lathe("calamaio", [(0, 0), (0.42, 0), (0.42, 0.5), (0.2, 0.62), (0.2, 0.8), (0, 0.75)], flat("2c2a68"), (-1.95, -1.5, 0), seg=22)
    pozza(-1.6, -1.9, 0.75, "2c2a68", 5)
    return view((0.05, 0, 2.9), 62)


def card_65():
    """Spelapone Interrogato a Sorpresa: ha sentito il suo cognome. Poi piu niente."""
    box("pavimento", (30, 30, 0.2), sf("ffe0a8"), (0, 0, -0.1), bevel=0.01)
    for i in range(-4, 5):
        for j in range(-4, 6):
            if (i + j) % 2:
                box("mattonella", (1.5, 1.5, 0.02), sf("ffb884"), (i * 1.5, j * 1.5, 0.01), bevel=0.004)
    yield
    with posed((0, -1.9, 0.75), (-90, 0, 0)):
        s = scara([(liscio([(-1.0, 0.3), (-1.3, 1.6), (-1.1, 2.9), (0, 3.5), (1.1, 2.9), (1.3, 1.6), (1.0, 0.3)], 5), 1.4, 0.9)], "azzurro", 2, "lingua", (0, 2.35, 1.1), gambe=((-0.9, -0.1, -0.75), (0.9, -0.1, -0.75)), dx=(2.1, 0.1, 2.9, "aperta"), sx=(-2.1, 0.1, 2.9, "aperta"), open_="x", scarpe=RED, capelli=4, bw=0.42)
    # le stelline girano, il registro resta aperto
    stelle([(math.cos(a) * 1.6, 2.5 + math.sin(a) * 0.7, 2.6, 0.32) for a in (i * math.tau / 5 for i in range(5))])
    for x, y, c, f, r in ((-2.0, -3.0, "verde", "quadro", 14), (2.0, -3.1, "rosa", "tondo", -14)):
        with posed((x, y, 0.1), (-45, 0, 0)):
            amico((0, 0, 0), 0.95, c, f, "oh", (-x * 0.3, -0.8, 0.9), rot=r, seed=3)
    with posed((-1.9, 3.6, 0.1), (-80, 0, 0)):
        quaderno((0, 0, 0), (0, 14, 0), 0.9, GREEN, True)
    with posed((2.1, 3.3, 0.1), (-80, 0, 0)):
        penna((0, 0, 0), (0, 40, 0), 0.8, RED)
    return view((0, -0.35, 0.3), 58, (0, -8.4, 9.6))


def card_66():
    """Gruffo Interrogato a Sorpresa: presente. Di cartone, ma presente."""
    aula("d0ecc4", cartina=False, finestra_=None)
    box("porta", (1.9, 0.14, 4.6), sf("ff9a5a"), (2.4, 4.4, 2.3), bevel=0.04)
    ball("maniglia", (1.75, 4.25, 2.2), 0.13, sf(GOLD))
    yield
    # la controfigura
    banco((-1.35, -0.4, 0), 0.95, w=2.7)
    tube("bastone", [(-1.35, 0.35, 1.0, 0.08), (-1.35, 0.35, 3.0, 0.08)], flat(WOOD), per=2)
    pezzo(tondo(1.15, 1.2, (0, 0), 0.05, seed=4), "e8c48a", (-1.35, 0.2, 3.2), t=0.1)
    linee([[(-1.35 + math.cos(a) * 1.02, 0.12, 3.2 + math.sin(a) * 1.05) for a in (i * math.tau / 16 for i in range(17))], [(-1.85, 0.12, 2.85), (-1.35, 0.12, 2.55), (-0.85, 0.12, 2.85)]] + [[(-1.35 + u * 0.5, 0.12, 4.15), (-1.35 + u * 0.8, 0.12, 4.75)] for u in (-0.8, 0, 0.8)], INK, 0.055, muto=True)
    for q in (-1, 1):
        zitto(pezzo(tondo(0.17), INK, (-1.35 + q * 0.38, 0.12, 3.45), t=0.04))
    # l'originale, in punta di piedi
    with posed((1.15, -1.3, 0), (0, 10, -14)):
        scara([(tondo(0.98, 1.05, (0, 2.3), 0.05, seed=4), 1.4, 0.8)], "verde", 2, "smorfia", (0, 2.5, 1.0), gambe=((-0.75, 0.3, 0.45), (0.65, -0.4, 0.1)), scarpe=None, dx=(1.35, -0.8, 3.3, "punta"), sx=(-1.2, -0.9, 1.5, "presa"), look=(-0.9, -1, 0.2), capelli=3, open_=0.8, bw=0.42)
        for x in (-1.35, -0.95):
            ball("scarpa", (x, -1.05, 1.1), (0.2, 0.42, 0.17), flat(RED), (60, 0, 0))
    linee([[(1.9, -1.6, 0.5), (2.1, -1.6, 0.42)], [(0.3, -1.6, 0.35), (0.1, -1.6, 0.42)]], INK, 0.04, muto=True)
    return view((0.1, 0, 2.75), 62)


def card_67():
    """Zumrutto il Copione: copia dallo specchio. E viene tutto al contrario."""
    bagno("c8f0e4", porte=False)
    box("cornice", (3.4, 0.2, 3.7), sf(GOLD), (1.0, 4.2, 5.0), bevel=0.08)
    box("specchio", (3.0, 0.24, 3.3), sf("d4f4ff", 1), (1.0, 4.15, 5.0), bevel=0.02)
    lathe("lavandino", [(0, 0), (0.9, 0), (1.15, 0.7), (1.0, 0.75), (0, 0.5)], sf("ffffff"), (1.0, 3.4, 2.1), seg=24)
    with posed((0.95, 3.9, 3.0), size=(-0.95, 0.2, 0.95)):
        scara([(tondo(1.1, 1.2, (0, 1.6), 0.06, seed=6), 1.2, 0.7)], "viola", "storti", "lingua", (0, 1.75, 0.95), gambe=None, look=(0.4, -1, -0.1), capelli=3)
    yield
    with posed((-1.0, -0.8, 0), (0, 0, 10)):
        scara([(tondo(1.25, 1.35, (0, 2.6), 0.06, seed=6), 1.5, 0.9)], "viola", "storti", "lingua", (0.0, 2.85, 1.05), gambe="piedi", scarpe=GREEN, look=(1.0, -0.8, 0.6), capelli=3, dx=(1.6, -1.0, 1.4, "presa"), sx=(-1.5, -0.8, 1.7, "aperta"), bw=0.45)
    t = foglio((1.45, -1.75, 1.8), (0, -8, 0), 1.35, "niente")
    for i, c in enumerate(("5=2+2", "6=3x3")):
        o = scritta((0, -0.05, 0.35 - i * 0.45), c, 0.28, BLUE, 0.026, parent=t)
        o.scale = (-1, 1, 1)
    o = scritta((0, -0.05, -0.55), "7=1-9", 0.28, BLUE, 0.026, parent=t)
    o.scale = (-1, 1, 1)
    matitona((0.62, -1.9, 1.3), (0, -60, 0), 0.4, "giallo", 1.5)
    return view((0, 0, 3.1), 62)


def card_68():
    """Plorunocchio il Rimandato: a settembre. Non aveva chiesto di quale anno."""
    aula("e4d8c0", finestra_="sole", zoccolo="b8a890", fila=False)

    yield
    s = scara([(tondo(1.25, 1.3, (0, 3.5), 0.05), 1.5, 0.9)], "pesca", 2, None, (0, 3.7, 1.05), gambe=None, open_=0.4, tilt=-18, look=(0.2, -1, -0.1), naso="ff85bd")
    banco((0, -0.6, 0), 1.0, w=3.6, h=1.7)
    barba = liscio([(-1.2, 0.35), (-0.55, 0.12), (0, 0.3), (0.55, 0.12), (1.2, 0.35), (1.15, -0.7), (0.75, -1.9), (0.95, -2.7), (0.3, -3.2), (-0.2, -2.6), (-0.55, -3.1), (-0.6, -2.0), (-1.1, -0.8)], 5)
    pezzo(barba, WHITE, (0, -1.25, 3.0), t=0.7, R=0.35)
    linee([[(x, -1.72, 2.5), (x * 0.9 + 0.1, -1.72, 1.7), (x * 0.8, -1.72, 0.9)] for x in (-0.6, -0.15, 0.35, 0.7)], "9aa8cc", 0.035, muto=True)
    for q in (-1, 1):
        pezzo(liscio([(0, 0), (q * 0.5, 0.22), (q * 1.0, 0.02), (q * 0.55, -0.2)], 4), WHITE, (0, -1.62, 3.1), t=0.25, R=0.12)
        pezzo(liscio([(-0.35, 0), (0, 0.22), (0.35, 0), (0, -0.05)], 4), WHITE, (q * 0.45, -0.92, 4.28), (0, q * -14, 0), t=0.15)
    # la ragnatela tra banco e testa, il ragno di compagnia
    linee([[(1.15, -0.4, 4.1), (1.9, -0.7, 1.75)], [(1.2, -0.4, 3.5), (1.9, -0.7, 2.6)], [(1.3, -0.5, 3.8), (1.4, -0.55, 3.0), (1.8, -0.65, 2.2)], [(1.5, -0.5, 3.4), (1.6, -0.6, 2.7), (1.85, -0.7, 2.0)]], WHITE, 0.03, muto=True)
    ball("ragno", (1.75, -0.9, 3.1), 0.2, flat(INK))
    linee([[(1.75, -0.9, 3.1), (1.75, -0.9, 5.2)]] + [[(1.75, -0.9, 3.1), (1.75 + q * 0.3, -1.0, 3.25 - 0.15 * i), (1.75 + q * 0.38, -1.0, 2.95 - 0.15 * i)] for q in (-1, 1) for i in range(3)], INK, 0.025)
    mano((-1.35, -1.35, 1.95), (0, 0, 1), "presa")
    matitona((-1.35, -1.55, 1.7), (0, -12, 0), 0.4, "rosso", 0.5)
    libri((1.35, -0.7, 1.7), 2, 0.6, 5)
    barchetta((0, -0.1, 4.65), 0.85, (0, 6, 0), "fff0c8")
    return view((0, 0, 3.0), 64)


def card_69():
    """Gnoldo della Gita Annullata: il campeggio c'e. Tra il canestro e la spalliera."""
    palestra()
    yield
    tenda = liscio([(-2.6, 0.05), (-1.5, 2.3), (-0.12, 5.0), (0.12, 5.0), (1.5, 2.3), (2.6, 0.05), (0, 0.0)], 5)
    s = scara([(tenda, 2.4, 1.6)], "verde", ((-0.44, 0, 0.42), (0.44, 0, 0.42)), None, (0, 2.95, 1.0), gambe=((-1.6, -1.0, 0), (1.6, -1.0, 0)), scarpe="8a4e2a", dx=(1.95, -1.1, 3.0, "presa", 0.45), sx=(-2.3, -1.1, 2.9, "aperta", 0.45), look=(0.2, -1, -0.2), open_=0.7, anca=1.6, motivo=righe("b2e03c", 1.0, 0.35))
    apre = [(-0.95, 0.1), (0.95, 0.1), (0.4, 1.4), (0, 2.1), (-0.4, 1.4)]
    toppa(s, apre, "3a2a50", 0.04)
    for q in (-1, 1):
        pezzo(liscio([(0, 1.95), (q * 0.45, 1.35), (q * 1.45, 0.1), (q * 0.95, 0.05), (q * 0.35, 1.2)], 4), "ffd22a", (0, s.front(0.5, 0.7).y - 0.12, 0), t=0.15)
    zitto(ball("lanterna", (1.95, -1.35, 2.35), 0.32, flat("fff08a", glow=1)))
    tube("manico", [(1.7, -1.35, 2.5, 0.05), (1.95, -1.35, 3.0, 0.05), (2.2, -1.35, 2.5, 0.05)], flat(INK))
    lineette((1.95, -1.35, 2.35), (0, -45, -90, -135, 180), 0.45, 0.65, YELLOW)
    # il falo di matite
    for a in (-55, 0, 55):
        matitona((0.1 - a * 0.006, -2.2, 0.2), (0, 90 + a * 0.3, a), 0.32, ("giallo", "rosso", "azzurro")[(a + 55) // 55], 2.0)
    for c, w, h in (("ff8f2e", 0.5, 1.1), (YELLOW, 0.3, 0.7)):
        pezzo(gira(liscio([(-0.8, 0.0), (-0.9, 0.5), (-0.4, 0.45), (0, 1.0), (0.35, 0.45), (0.9, 0.55), (0.8, 0.0)], 4), s=(w, h)), c, (-0.05, -2.3 - w * 0.1, 0.25), t=0.1)
    return view((0, 0, 2.7), 62)


def card_70():
    """Sgratonocchio della Lavagna: cento volte. Con otto braccia sono dodici e mezzo."""
    lavagna((("111111", 6.5), ("111111", 5.5)), muro="ffc8d8", w=7.0, h=4.6, z=4.8, size=0.75)
    yield
    testa = liscio([(-1.3, 2.7), (-1.55, 4.0), (-0.9, 5.1), (0, 5.4), (0.9, 5.1), (1.55, 4.0), (1.3, 2.7), (0, 2.3)], 5)
    tent = []
    fini = ((-2.35, 5.4), (-2.5, 4.0), (-2.35, 2.5), (-1.7, 0.9), (2.35, 5.4), (2.5, 4.0), (2.35, 2.5), (1.7, 0.9))
    for i, (x, z) in enumerate(fini):
        q = 1 if x > 0 else -1
        tent.append([(q * 0.8, 0, 2.7, 0.36), (q * 1.4, -0.35, 2.3 + (z - 2.7) * 0.15, 0.27), (x * 0.92, -0.7, (z + 2.2) / 2, 0.22), (x, -0.95, z, 0.15)])
    s = scara([(testa, 1.6, 1.0)], "arancio", 2, "zigzag", (0, 3.8, 1.15), gambe=None, tubi=tent, look=(0.1, -1, 0.9), ciglia=16, open_=0.7, tilt=10, motivo=pois("ffd22a", 0.8, 0.13), bw=0.5)
    for i, (x, z) in enumerate(fini):
        c = (WHITE, "ff9ac0", "ffe05a", "a8e8ff")[i % 4]
        tube("gesso", [(x - 0.05, -1.2, z - 0.2, 0.12), (x + 0.12, -1.2, z + 0.5, 0.12)], flat(c), per=2)
    gocce(((-1.0, -0.9, 5.7), (1.05, -0.9, 5.8)), 0.65)
    return view((0, 0, 3.2), 60)


def card_71():
    """Spefodorso della Ricreazione: la merendina non cadeva. Adesso sono in due."""
    corridoio("ffd8a8", porte=(None, "8fb8ff"), attaccapanni=False)
    yield
    box("cassa", (4.2, 1.6, 6.0), flat(RED), (-0.15, 0.6, 3.1), bevel=0.12)
    box("dentro", (2.9, 0.3, 4.4), flat("3a3a7a"), (-0.5, -0.25, 3.5), bevel=0.04)
    for z in (4.7,):
        box("ripiano", (2.9, 0.4, 0.1), flat("c9cfe0"), (-0.5, -0.35, z), bevel=0.02)
        for i, c in enumerate(("ffd22a", "43bf5e", "ff85bd", "ff8f2e")):
            pezzo(quadro(0.5, 0.72, storto=0.03, tondi=0.08), c, (-1.55 + i * 0.7, -0.5, z + 0.42), t=0.2)
    with posed((-0.5, -0.5, 1.35)):
        s = scara([(gira(tondo(1.3, 1.45, (0, 1.6), 0.05, 9, 7), s=(1.02, 1.0)), 0.9, 0.35)], "lime", "storti", "smorfia", (0, 1.95, 1.1), gambe=None, look=(0.7, -1, 0.9), open_=0.9, bw=0.5, bz=-0.8)
        for x, z in ((-1.05, 2.5), (1.05, 0.75)):
            mano((x, -0.62, z), (-0.2, 0, 1), "aperta", "68a828", 0.11)
    zitto(linee([[(-1.8, -0.75, 4.2), (-1.4, -0.75, 5.0)], [(-1.75, -0.75, 3.4), (-1.1, -0.75, 4.7)]], WHITE, 0.05, muto=True))
    box("tasti", (0.75, 0.2, 1.8), flat("c9cfe0"), (1.4, -0.28, 4.2), bevel=0.05)
    for i in range(6):
        scritta((1.23 + 0.34 * (i % 2), -0.42, 4.75 - 0.5 * (i // 2)), str(i + 1), 0.3, INK, 0.035)
    box("fessura", (0.5, 0.2, 0.12), flat(INK), (1.4, -0.3, 2.8), bevel=0.02)
    box("sportello", (2.7, 0.3, 0.6), flat(INK), (-0.5, -0.25, 0.75), bevel=0.05)
    for x in (-1.6, 1.4):
        box("piede", (0.5, 1.2, 0.2), flat(INK), (x, 0.5, 0.05), bevel=0.03)
    amico((2.1, -1.6, 0), 1.0, "azzurro", "tondo", "risata", (-0.9, -1, 0.6), seed=4, su=True, capelli=2)
    return view((0.1, 0, 3.1), 62)


def card_72():
    """Froccognac dell'Ultima Ora: suona la campanella. Lui e gia sui tetti."""
    cielo("ffc89a", ((-2.3, 6.8, 0.9), (2.5, 5.0, 1.0)))
    for x, c, h in ((-2.4, "a58ae0", 1.6), (0.4, "ff9a5a", 1.0), (2.8, "6fb0f5", 1.8)):
        box("casa", (2.4, 1, 6), sf(c), (x, 5, h - 3), bevel=0.03)
        pezzo([(-1.5, 0), (1.5, 0), (0, 1.1)], RED, (x, 4.6, h), t=0.6, mat=sf("f07060"))
    yield
    with posed((0.1, 0, 3.6), (0, 22, 0)):
        sedia((0, 0.5, -1.9), 1.5, "3f78f5")
        s = scara([(tondo(1.2, 1.25, (0, 1.0), 0.05, 9, 3), 1.5, 0.9)], "giallo", 2, "risata", (0, 1.2, 1.1), gambe=((-0.65, -1.2, -0.7), (0.65, -1.2, -0.7)), dx=(1.7, -0.6, 2.3, "aperta"), sx=(-1.7, -0.6, 2.1, "aperta"), bw=0.55, look=(0.3, -1, 0.6), capelli=5)
        for q in (-0.5, 0.5):
            lathe("razzo", [(0, 0), (0.25, 0), (0.3, 1.2), (0.0, 1.6)], flat(RED), (q, -0.4, -1.7), seg=18)
            for c, w, h in (("ff8f2e", 0.4, 1.5), (YELLOW, 0.22, 0.95)):
                pezzo(gira(liscio([(-0.7, 0), (-0.95, -0.3), (-0.4, -0.65), (0, -1.0), (0.4, -0.65), (0.95, -0.3), (0.7, 0)], 4), s=(w, h)), c, (q, -0.45 - w * 0.3, -1.65), t=0.12)
    for x, z, r, q in ((-1.6, 0.4, 0.7, 2), (-0.9, 0.0, 0.8, 4), (-2.1, -0.3, 0.6, 6)):
        fumo((x, -0.6, z), r, seed=q)
    for x, z, a in ((1.9, 1.7, 30), (-2.0, 5.3, -20)):
        foglio((x, -0.5, z), (0, a, 0), 0.6, "conti")
    return view((0, 0, 3.0), 60)


def card_73():
    """Riganocchio il Rimandato: in scienze sa tutto. E che non si sente, da li."""
    lavagna((("9x9=18", 6.4),), muro="c8e4fa", y=4.4)
    yield
    banco((0, -0.3, 0), 1.25, w=3.0, h=1.0)
    lathe("vaso", [(0, 0), (1.2, 0), (1.95, 0.9), (2.05, 1.9), (1.55, 3.0), (1.6, 3.15), (1.4, 3.15), (0, 2.6)], flat("a8e4fa"), (0, -0.2, 1.28), seg=40)
    # il pesce sta davanti all'acqua, come lo disegnerebbe chiunque
    with posed((0.05, -2.25, 2.95), (0, -6, 0)):
        corpo = liscio([(-1.0, 0.0), (-0.5, 0.68), (0.4, 0.72), (1.0, 0.2), (1.0, -0.25), (0.4, -0.65), (-0.5, -0.6)], 5)
        coda = liscio([(-0.8, 0.0), (-1.55, 0.7), (-1.35, 0.0), (-1.55, -0.65)], 4)
        s = scara([(corpo, 0.7, 0.5), (coda, 0.3, 0.2)], "viola", ((-0.32, 0.05, 0.36), (0.4, 0.08, 0.4)), "oh", (0.35, 0.18, 0.75), gambe=None, open_=0.8, tilt=-14, look=(0.2, -1, 0.6), bz=-0.65, bw=0.6, motivo=pois("ffd22a", 0.42, 0.1))
        pezzo(liscio([(-0.5, 0), (0, 0.55), (0.5, 0.35), (0.4, 0)], 4), "ffd22a", (0, 0, 0.62), t=0.12)
        barchetta((0.3, -0.1, 0.62), 0.42, (0, 8, 0), segni=None)
        braccio((0.55, -0.35, -0.35), (1.15, -0.4, -0.75), "presa", "6a34b8", 0.07, 0.1, 0.7)
        foglio((1.35, -0.5, -0.6), (0, 10, 0), 0.55, "conti", voto="3")
    for x, z, r in ((-1.0, 3.9, 0.16), (0.95, 4.15, 0.12), (0.4, 4.55, 0.18), (1.25, 3.5, 0.1)):
        ball("bolla", (x, -2.0, z), r, flat(WHITE))
    lathe("orlo", [(1.38, 0), (1.62, 0), (1.62, 0.14), (1.38, 0.14), (1.38, 0)], flat("d8f6ff"), (0, -0.2, 4.36), seg=40)
    gocce(((-2.0, -1.0, 4.6), (1.9, -1.0, 4.9)), 0.7)
    return view((0, 0, 3.0), 64)


def card_74():
    """Spebilauro Interrogato a Sorpresa: si e gonfiato. E la sua unica risposta."""
    palestra("ffd0dc", "f4c48a", canestro=False)
    yield

    s = scara([], "giallo", ((-0.62, 0, 0.44), (0.62, 0, 0.44)), "oh", (0, 3.4, 1.15), gambe=((-0.6, -0.4, 0), (0.6, -0.4, 0)), scarpe=BLUE, palle=[((0, 0, 3.05), (2.0, 1.5, 1.95))], look=(0.1, -1, 0.5), open_=1, pupil=0.24, bz=-0.95, bw=0.75, guance=True, motivo=lambda p, n: "fff6d8" if p.z < 2.3 + 0.1 * math.sin(p.x * 5) else "ef9a1c" if noise_(p) else None, anca=0.5)
    for i in range(18):
        a = i * math.tau / 18
        p = V((math.cos(a) * 1.92, 0.1, 3.05 + math.sin(a) * 1.87))
        d = V((math.cos(a), -0.1, math.sin(a)))
        tube("spina", [(*p, 0.17), (*(p + d * 0.55), 0.02)], flat("ef9a1c"), per=2, seg=10)
    for x, z in ((-1.25, 4.2), (1.25, 4.2), (0, 4.75), (-1.55, 2.6), (1.55, 2.6), (-0.8, 1.7), (0.8, 1.7), (0, 1.45)):
        p = s.front(x, z)
        tube("spina", [(*p, 0.15), (p.x * 1.12, p.y - 0.5, p.z + (z - 3.05) * 0.16, 0.02)], flat("ef9a1c"), per=2, seg=10)
    for q in (-1, 1):
        pezzo(liscio([(0, 0.3), (q * 0.65, 0.55), (q * 0.75, 0), (q * 0.6, -0.45), (0, -0.25)], 4), "ff8f2e", (q * 1.95, -0.2, 2.95), t=0.2, R=0.12)
    # i bottoni saltati
    for x, z, c in ((-2.2, 5.6, RED), (2.2, 5.4, BLUE), (1.9, 0.7, RED)):
        pezzo(tondo(0.22), c, (x, -1.0, z), t=0.1)
        lineette((x, -1.0, z), (200, 230) if x > 0 else (-20, -50), 0.32, 0.6, INK)
    return view((0, 0, 3.0), 62)


def noise_(p):
    """Macchie sparse, per le pelli a chiazze."""
    from mathutils import noise
    return noise.noise(p * 1.7 + V((4, 0, 0))) > 0.24


def card_75():
    """Gruldo Interrogato a Sorpresa: qui non c'e nessuno. Solo cappotti."""
    corridoio("cfe8d8", porte=(None, None), attaccapanni=False)
    box("asse", (12, 0.2, 0.45), sf(WOOD), (0, 4.45, 6.3), bevel=0.03)
    yield
    for x, c, d in ((-2.05, "ff8f2e", "d9561c"), (2.05, "3f78f5", "2448b8")):
        pezzo(liscio([(-0.25, 0), (0.25, 0), (0.95, -0.8), (1.1, -3.6), (-1.1, -3.6), (-0.95, -0.8)], 5), c, (x, 0.5, 5.7), t=0.7, R=0.35)
        linee([[(x, 0.08, 5.0), (x + 0.03, 0.08, 2.2)]], d, 0.05, glow=0)
        for z in (4.4, 3.7, 3.0):
            pezzo(tondo(0.1), YELLOW, (x - 0.2, 0.05, z), t=0.06)
        tube("gancio", [(x, 0.6, 5.65, 0.08), (x, 0.4, 6.1, 0.08), (x, 0.0, 6.0, 0.08)], flat("7c8298"))
    pts = liscio([(-0.35, 5.75), (0.35, 5.75), (1.15, 4.9), (1.3, 3.2), (1.2, 1.7), (0.6, 1.55), (0, 1.75), (-0.6, 1.55), (-1.2, 1.7), (-1.3, 3.2), (-1.15, 4.9)], 5)
    s = scara([(pts, 1.4, 0.7, -0.3)], "fucsia", 2, "dritta", (0, 4.35, 1.05), gambe=((-0.45, -0.5, 0.75), (0.45, -0.5, 0.75)), scarpe=YELLOW, dx=(1.35, -0.9, 1.9, "tre", 0.72), sx=(-1.35, -0.9, 1.9, "tre", 0.72), look=(0.95, -1, 0.1), open_=0.9, bw=0.38, piega=-0.1)
    tube("gancio", [(0, 0.1, 5.6, 0.09), (0.02, 0.1, 6.3, 0.09), (0.3, 0.0, 6.4, 0.09), (0.32, 0.0, 6.1, 0.09)], flat("7c8298"))
    for z in (3.1, 2.5):
        pezzo(tondo(0.13), YELLOW, s.front(0, z, 0.03), t=0.08)
    gocce(((-0.85, -1.2, 5.45), (0.9, -1.2, 5.6)), 0.6)
    lineette((0, -0.6, 0.85), (-150, -30), 0.95, 1.25, INK)
    return view((0, 0, 3.4), 64)


def card_76():
    """Bronmbabrax Senza Compiti: li hanno presi loro. Lo giura."""
    prato_disegnato("5a62b8", "6fae7a", montagne=True)
    stelle([(x, 9, z, 0.18) for x, z in ((-3.0, 8.4), (-0.6, 9.2), (1.5, 8.2), (3.4, 9.4), (-3.8, 6.4), (3.8, 7.2))], "fff6b0")
    yield
    pezzo([(-0.75, 5.0), (0.75, 5.0), (1.75, 0.0), (-1.75, 0.0)], "d8f8a0", (0.75, 0.6, 0), t=0.03, muto=True, mat=sf("d4f59a", 1))
    with posed((0.75, 0.2, 5.15), (0, -8, 0)):
        lathe("disco", [(0, -0.3), (0.8, -0.3), (1.95, 0.05), (1.9, 0.2), (0.85, 0.5), (0, 0.5)], flat("a066f2"), seg=40)
        lathe("cupola", [(0.85, 0.42), (0.8, 0.9), (0.45, 1.25), (0, 1.35)], flat("a8e4fa"), seg=28)
        for i in range(7):
            a = math.pi + i * math.pi / 6
            ball("lucina", (math.cos(a) * 1.6, math.sin(a) * 1.6, 0.05), 0.16, flat((YELLOW, "ff85bd")[i % 2]))
        occhio((-0.22, -0.72, 0.95), 0.2, (0, -1, -0.9))
        occhio((0.22, -0.72, 0.95), 0.2, (0, -1, -0.9))
    quaderno((0.85, -0.4, 3.45), (0, 22, 0), 0.7, RED)
    foglio((1.35, -0.5, 2.45), (0, -20, 0), 0.6, "conti")
    matitona((0.35, -0.4, 2.3), (0, 30, 0), 0.32, "giallo", 2.0)
    with posed((-1.1, -1.0, 0)):
        s = scara([(liscio([(-0.95, 0.75), (-1.15, 1.8), (-0.7, 2.8), (0, 3.0), (0.7, 2.8), (1.15, 1.8), (0.95, 0.75), (0, 0.5)], 5), 1.4, 0.8)], "arancio", 2, "urlo", (0, 2.1, 1.0), gambe="piedi", scarpe=BLUE, dx=(1.35, -0.8, 3.4, "punta"), sx=(-1.35, -0.6, 3.1, "aperta"), look=(0.8, -1, 0.9), pupil=0.3, open_=1, bw=0.42, capelli=3)
    return view((0, 0, 3.2), 60)


def card_77():
    """Plonenocchio del Diario Firmato: la firma si doma. O ti doma lei."""
    pagina("ffb8b0")
    firma = [(-3.3, 0.7), (-2.5, 2.2), (-2.0, 0.7), (-1.4, 1.9), (-1.0, 0.6), (-0.2, 1.4), (0.2, 0.55), (1.0, 1.2), (1.5, 0.6), (3.4, 0.9)]
    linee([[(x, 1.2, z - 0.3) for x, z in firma]], BLUE, 0.11, muto=True)
    yield
    with posed((-0.05, -0.2, 2.2), (0, 62, 0), 1.45):
        penna((0, 0, -1.7), (0, 0, 0), 1.35, BLUE, 2.3)
    with posed((0.15, -0.7, 2.3), (0, 14, 0)):
        s = scara([(tondo(1.2, 1.25, (0, 1.55), 0.06, 9, 8), 1.5, 0.9)], "rosso", 2, "risata", (0, 1.75, 1.1), gambe=((-0.95, -0.6, -0.55), (0.95, -0.6, -0.35)), scarpe="8a4e2a", dx=(1.0, -0.9, 0.35, "presa", 0.3), sx=(-1.9, -0.6, 3.1, "presa", 0.55), look=(0.4, -1, 0.0), bw=0.58)
        lathe("cappello", [(0, 0), (1.35, 0.1), (1.45, 0.32), (0.75, 0.16), (0.7, 0.85), (0.3, 0.72), (0, 0.8)], flat("c4803f"), (0, -0.05, 2.55), (6, -6, 0), seg=30)
        lathe("nastro", [(0.76, 0.18), (0.8, 0.18), (0.76, 0.4), (0.72, 0.4)], flat(YELLOW), (0, -0.05, 2.55), (6, -6, 0), seg=30)
    tube("lazo", [(-1.0, -0.9, 5.45, 0.05), (-1.6, -0.9, 6.0, 0.05), (-2.4, -0.7, 5.7, 0.05), (-2.6, -0.9, 6.4, 0.05), (-1.8, -1.0, 6.75, 0.05), (-1.1, -0.9, 6.4, 0.05), (-1.25, -0.9, 5.7, 0.05)], flat("f2b45a"))
    for x, z, r in ((-2.0, 0.3, 0.22), (-1.4, 0.05, 0.15), (-2.4, 0.9, 0.14)):
        pezzo(raggi(7, r * 0.6, r, wob=0.2), BLUE, (x, -0.5, z), t=0.05)
    lineette((0.2, -0.8, 1.4), (-60, -40, -20), 1.3, 1.7, INK)
    return view((0.05, 0, 3.2), 69)


def card_78():
    """Gnombazilla della Ricreazione: sull'altalena a bilico non trova mai nessuno."""
    cortile("a8e0fc")
    yield
    with posed((0.05, 0, 0.9), (0, 15, 0)):
        box("asse", (6.0, 0.8, 0.2), flat(RED), (0, -0.3, 0.55), bevel=0.05)
    pezzo([(-0.7, 0), (0.7, 0), (0, 1.35)], YELLOW, (0, -0.3, 0), t=0.6)
    with posed((1.15, -0.4, 0.95), (0, 6, 0)):
        corpo = liscio([(-1.9, 1.2), (-1.5, 2.5), (-0.2, 3.2), (1.1, 2.7), (1.6, 1.7), (2.0, 2.4), (1.9, 3.1), (1.4, 3.3), (2.2, 3.7), (2.9, 3.3), (2.5, 2.2), (2.0, 0.9), (0.9, 0.1), (-1.1, 0.1)], 5)
        s = scara([(gira(corpo, s=0.93), 2.0, 1.1)], "blu", ((-0.55, 0, 0.36), (0.45, 0, 0.36)), "risata", (-0.55, 1.75, 1.05), gambe=None, look=(-0.6, -1, 0.9), bw=0.65, bz=-0.7, motivo=lambda p, n: "dff0ff" if p.z < 0.72 + 0.05 * math.sin(p.x * 14) else None, guance=True)
        pezzo(liscio([(0, 0.2), (0.75, -0.2), (0.7, -0.85), (0.1, -0.4)], 5), "2448b8", (0.75, -1.0, 1.15), t=0.25, R=0.15)
        for a in (-0.5, 0, 0.5):
            tube("spruzzo", [(-0.15, 0, 2.95, 0.09), (-0.15 + a * 0.5, 0, 3.5, 0.11), (-0.15 + a * 1.5, 0, 3.6 - abs(a) * 0.5, 0.12)], flat("a8e4fa"))
    amico((-1.75, -0.6, 5.15), 0.95, "rosa", "tondo", "urlo", (0.4, -1, -0.8), rot=-24, su=True, seed=2, capelli=3)
    amico((-0.75, 0.2, 6.0), 0.8, "lime", "quadro", "urlo", (0.4, -1, -0.8), rot=18, su=True, seed=4)
    linee([[(x, -0.4, z), (x, -0.4, z - 0.9)] for x, z in ((-2.3, 4.9), (-1.8, 4.7), (-0.9, 5.7), (-0.55, 5.5))], WHITE, 0.05, muto=True)
    return view((0, 0, 3.4), 56)


def card_79():
    """Rifozilla del Diario Firmato: la firma e vera. L'inchiostro, invece, e ketchup."""
    cameretta("5a6ab8")
    yield
    s = scara([], "giallo", None, None, gambe=((-0.65, -0.3, 0), (0.65, -0.3, 0)), scarpe=INK, tubi=[[(math.cos(math.radians(a)) * 1.75, 0, 4.3 + math.sin(math.radians(a)) * 1.75, 0.3) for a in range(0, 361, 24)], [(0, 0, 2.5, 0.34), (0, 0, 0.75, 0.46)]], dx=(1.7, -1.1, 1.9, "presa", 0.28), sx=(-1.75, -0.9, 1.3, "aperta", 0.28), anca=0.25, motivo=lambda p, n: "8a4e2a" if p.z < 2.35 else None)
    pezzo(tondo(1.55, wob=0.01, n=16), "d4f4ff", (0, 0.1, 4.3), t=0.12)
    occhio((0, -0.15, 4.35), 1.05, (0.5, -1, -0.65), 0.72, 10, None, iris="43bf5e", pupil=0.5)
    linee([[(-0.95, -0.7, 5.55), (0, -0.8, 5.75), (0.95, -0.7, 5.45)]], INK, 0.16)
    linee([[(-0.55, -0.35, 3.15), (0, -0.4, 3.0), (0.6, -0.35, 3.2)]], INK, 0.07)
    lathe("cappello", [(0, 0), (1.15, 0), (1.0, 0.18), (0.85, 0.2), (0.75, 0.75), (0.35, 0.98), (0, 1.0)], flat("a8642a"), (0, 0, 6.0), (4, 5, 0), seg=30)
    for q in (-1, 1):
        pezzo(liscio([(0, 0), (q * 1.05, 0.05), (q * 0.95, 0.28), (0, 0.3)], 3), "8a4e2a", (0, -0.3, 6.0), (0, 5 + q * 6, 0), t=0.2)
    quaderno((1.45, -1.5, 1.35), (-16, 10, 0), 0.8, RED, True)
    linee([[(1.6 + 0.1 * i, -1.8, 1.35 + (0.14 if i % 2 else -0.05)) for i in range(7)]], RED, 0.04, muto=True)
    # la bottiglia, prova numero uno
    lathe("bottiglia", [(0, 0), (0.36, 0), (0.36, 0.8), (0.14, 1.1), (0.08, 1.45), (0, 1.45)], flat(RED), (-1.8, -1.5, 0), seg=20)
    pezzo(quadro(0.5, 0.5, tondi=0.08), WHITE, (-1.8, -1.92, 0.45), t=0.05)
    pezzo(tondo(0.17), RED, (-1.8, -1.97, 0.45), t=0.04)
    scritta((-1.2, -1.7, 0.4), "1", 0.55, YELLOW, 0.06)
    return view((0, 0, 3.35), 60)


def card_80():
    """Sgraladorso della Lavagna: l'unico numero che sta in piedi da solo."""
    lavagna((("7+1=9", 6.2, -0.1),), muro="d4c8fa")
    yield
    anelli = [[(math.cos(math.radians(a)) * r, 0, z + math.sin(math.radians(a)) * r, 0.42) for a in range(0, 361, 24)] for r, z in ((1.0, 4.55), (1.2, 2.2))]
    s = scara([], "turchese", ((-0.42, 0, 0.42), (0.42, 0, 0.42)), None, (0, 5.05, 1.0), gambe=((-0.8, -0.4, 0), (0.8, -0.4, 0)), scarpe=RED, tubi=anelli, palle=[((0, 0.05, 4.55), (0.8, 0.3, 0.8))], dx=(2.25, -0.9, 4.2, "aperta", 0.55), sx=(-2.25, -0.9, 4.2, "aperta", 0.55), look=(0.2, -1, 0.9), anca=0.6, motivo=righe("ffd22a", 0.8, 0.3, 0.6))
    bocca(s, "risata", 0, 3.45, 0.52)
    for i, (c, x, z, a, col) in enumerate((("3", -2.4, 5.4, -15, RED), ("5", -1.35, 6.5, -8, YELLOW), ("0", 0.1, 6.95, 0, "ff8f2e"), ("4", 1.5, 6.45, 10, "ff85bd"), ("7", 2.45, 5.4, 16, "b2e03c"))):
        scritta((x, -0.9, z), c, 0.85, col, 0.13, (0, a, 0), muto=False)
    lineette((0, -0.9, 5.0), (150, 30), 1.75, 2.1, WHITE)
    return view((0, 0, 3.5), 65)


def card_81():
    """Bronrello del Diario Firmato: firmare qui. Chi ha il coraggio."""
    cameretta("d87a9a", "c8a0d0")
    yield
    # il diario coccodrillo: la copertina fa da mascella
    with posed((0.1, 0, 0.4)):
        for a, z in ((0, 0.9), (-30, 1.5)):
            with posed((-2.0, 0, z), (0, a, 0)):
                scara([(quadro(4.3, 0.95 if a else 1.05, (2.1, 0), 0.05, 0.2), 1.7, 0.4)], "verde", None, None, gambe=None, motivo=lambda p, n: "ffd22a" if n.y < -0.5 and p.x > 3.75 else None)
                box("pagine", (3.7, 1.5, 0.3), flat("fff6dc"), (2.2, -0.02, 0.5 if not a else -0.5), bevel=0.05)
                for i in range(7):
                    x, q = 0.75 + i * 0.5, 1 if not a else -1
                    lathe("dente", [(0, 0), (0.2, 0), (0, 0.55)], flat(WHITE), (x, -0.72, q * 0.55), (0 if q > 0 else 180, 0, 0), seg=10)
        pezzo(liscio([(0.9, 1.4), (2.0, 1.7), (3.0, 2.1), (3.5, 2.7), (2.8, 2.8), (1.5, 2.0)], 5), "ff7f96", (-1.6, -0.1, 0.35), t=0.6, R=0.25)
    for q, x in ((-1, -1.05), (1, 0.05)):
        ball("torretta", (x, -0.3, 3.35 + 0.33 * (q + 1)), 0.6, flat(tinta("verde")))
        k.LID[0], k.LID[1] = rgb("43bf5e"), rgb("1f8050")
        occhio((x, -0.75, 3.4 + 0.33 * (q + 1)), 0.48, (0.9, -1, -0.1), 0.6, q * -18, k.skin("palpebra"), iris="ff8f2e", pupil=0.4)
    linee([[(-1.5, 0, 1.0), (-1.7, -0.3, 0.1)], [(1.3, 0, 1.0), (1.5, -0.3, 0.1)]], PENCIL, 0.12, glow=0)
    for x in (-1.75, 1.6):
        ball("scarpa", (x, -0.5, 0.14), (0.3, 0.42, 0.18), flat(RED))
    penna((1.85, -1.1, 2.6), (0, 24, 0), 0.75, BLUE)
    linee([[(1.7, -1.05, 1.95), (1.8, -1.05, 2.15), (1.9, -1.05, 1.95), (2.0, -1.05, 2.2), (2.15, -1.05, 1.95)]], INK, 0.04)
    amico((2.1, -1.9, 0), 0.75, "giallo", "tondo", "oh", (-0.8, -1, 0.9), seed=5)
    return view((0.15, 0, 3.0), 58)


def card_82():
    """Spembazilla Senza Compiti: erano nella tasca dei jeans. A sessanta gradi."""
    prato_disegnato(casa=True)
    yield
    for x in (-2.7, 2.7):
        tube("palo", [(x, 0.3, 0, 0.12), (x, 0.3, 6.1, 0.12)], flat(WOOD), per=2)
    tube("filo", [(-3.6, 0.2, 6.0, 0.05), (-2.7, 0.2, 5.95, 0.05), (0, 0.2, 5.35, 0.05), (2.7, 0.2, 5.95, 0.05), (3.6, 0.2, 6.0, 0.05)], flat(INK))
    s = scara([(liscio([(-1.45, 5.35), (0, 5.2), (1.45, 5.35), (1.6, 3.8), (1.5, 2.2), (1.7, 1.2), (0.9, 1.45), (0.2, 1.05), (-0.6, 1.45), (-1.6, 1.1), (-1.5, 2.6), (-1.6, 4.0)], 5), 0.55, 0.3)], "bianco", 2, "boh", (0, 3.75, 1.1), gambe=((-0.55, -0.3, 0.35), (0.5, -0.3, 0.2)), dx=(2.1, -0.8, 1.9, "aperta", 0.45), sx=(-2.1, -0.8, 1.8, "aperta", 0.45), open_=0.5, tilt=-20, ciglia=-20, look=(0.1, -1, -0.5), scarpe=None, bw=0.5)
    for z, w in ((4.75, 1.1), (2.45, 1.15), (2.05, 0.9)):
        sulla(s, [[(-w + i * w / 4, z + 0.05 * (-1) ** i) for i in range(9)]], BLUE, 0.045, 0.01, True)
    for x, z in ((-0.75, 2.3), (0.45, 1.95), (1.0, 2.35), (-0.2, 1.95)):
        p = s.front(x, z, 0.02)
        tube("colatura", [(*p, 0.05), (p.x, p.y - 0.02, p.z - 0.5, 0.06), (p.x, p.y - 0.02, p.z - 0.65, 0.08)], flat(BLUE), seg=8)
    for x in (-1.15, 1.15):
        box("molletta", (0.22, 0.4, 0.75), flat(RED if x < 0 else YELLOW), (x, 0.0, 5.45), (0, x * 4, 0), bevel=0.05)
    gocce(((-0.9, -0.5, 0.7), (0.4, -0.5, 0.5), (1.3, -0.5, 0.85)), 0.6, BLUE)
    pozza(0.1, -0.9, 1.4, "8fc4ff")
    # i calzini, vicini di filo
    for x, c in ((-2.15, "ff85bd"), (2.1, "43bf5e")):
        pezzo(liscio([(-0.25, 0.1), (0.25, 0.1), (0.25, -0.9), (0.75, -1.3), (0.6, -1.65), (0.0, -1.6), (-0.25, -1.1)], 5), c, (x, 0.05, 5.65), t=0.25, R=0.12)
    return view((0, 0, 3.1), 60)


def card_83():
    """Frolazilla del Diario Firmato: buongiorno, sono la mamma. Tutte e tre."""
    presidenza("f0c08a", "d8a0a8")
    yield
    with posed((0, 0, 0.1), (0, 3, 0)):
        cappotto = liscio([(-0.7, 4.2), (0.7, 4.2), (1.25, 3.2), (1.5, 1.4), (1.65, 0.45), (0.45, 0.4), (0, 0.55), (-0.45, 0.4), (-1.65, 0.45), (-1.5, 1.4), (-1.25, 3.2)], 5)
        pezzo(cappotto, "a066f2", t=1.4, R=0.6)
        s = scara([(tondo(1.05, 1.0, (0, 5.0), 0.05, seed=3), 1.4, 0.8)], "azzurro", 2, "ghigno", (0, 5.1, 0.95), gambe=None, open_=0.75, look=(0.2, -1, 0), bw=0.45)
        # i due che stanno sotto
        for z, c, u in ((3.15, "giallo", "smorfia"), (1.55, "rosa", "muso")):
            o = ball("socio", (0, -0.75, z), (0.72, 0.5, 0.68), flat(tinta(c)))
            q = Corpo(_bm(o.data))

            for e in (-1, 1):
                occhio(q.front(e * 0.28, z + 0.15), 0.24, (0.5, -1, 0.7 if u == "muso" else -0.4))
            bocca(q, u, 0, z - 0.27, 0.28)
        for x, z in ((-0.02, 2.38), (0.0, 0.85), (0, 3.95)):
            pezzo(tondo(0.15), YELLOW, (0, -0.85, z), t=0.12)
        # parrucca, rossetto e borsetta
        pezzo(gira(nuvola_pts(5, 9, 0.75), s=1.3), "c4803f", (0, 0.35, 5.55), t=0.8, R=0.4)
        lathe("cappellino", [(0, 0), (0.85, 0), (0.8, 0.12), (0.5, 0.15), (0.45, 0.55), (0, 0.55)], flat(RED), (0.1, -0.1, 6.15), (0, 8, 0), seg=26)
        for q in (-1, 1):
            ball("orecchino", (q * 1.08, -0.3, 4.55), 0.15, flat(YELLOW))
        braccio((1.1, -0.2, 3.3), (2.1, -1.0, 3.9), "aperta")
        braccio((-1.1, -0.2, 3.3), (-1.95, -0.9, 2.5), "presa")
        pezzo(quadro(1.0, 0.7, tondi=0.12), RED, (-2.0, -1.1, 1.6), t=0.35, R=0.15)
        tube("tracolla", [(-2.35, -1.1, 1.9, 0.05), (-1.97, -1.1, 2.5, 0.05), (-1.62, -1.1, 1.9, 0.05)], flat(INK))
    for q in (-1, 1):
        tube("gamba", [(q * 0.5, -0.2, 0.7, 0.11), (q * 0.55, -0.35, 0.1, 0.11)], flat(PENCIL), per=2)
        ball("scarpa", (q * 0.62, -0.6, 0.15), (0.26, 0.4, 0.18), flat(RED if q > 0 else BLUE))
    return view((0, 0, 3.4), 65)


def card_84():
    """Trumbalauro dell'Ultima Ora: mancano dodici minuti. Li conta sul muro."""
    stanza("a8b0c8", "8a90b0", ("7a82a8", 1.2))
    for i in range(3):
        x = -2.5 + i * 1.9
        linee([[(x + j * 0.26, 4.3, 8.7), (x + j * 0.26 + 0.05, 4.3, 7.8)] for j in range(4)] + [[(x - 0.2, 4.3, 7.95), (x + 1.0, 4.3, 8.6)]], WHITE, 0.055, muto=True)
    finestra((0.0, 4.5, 4.4), 2.0, 1.6, "ffc07a", "d8dcea")
    yield
    s = scara([(liscio([(-1.35, 0.6), (-1.5, 2.4), (-1.1, 3.9), (0, 4.4), (1.1, 3.9), (1.5, 2.4), (1.35, 0.6)], 5), 1.5, 0.9)], "bianco", 2, "muso", (0, 3.1, 1.1), gambe=((-0.6, -0.5, 0), (0.6, -0.5, 0)), scarpe=INK, open_=0.45, tilt=-22, look=(0.1, -1, 0.3), motivo=righe("5a6080", 0.62, 0.5), capelli=2, bw=0.45)
    # le sbarre sono matite, righelli e una penna
    for x, c in ((-2.15, "rosso"), (-1.25, "giallo"), (1.25, "verde"), (2.15, "azzurro")):
        matitona((x, -1.8, 6.55), (180, 0, 0), 1.0, c, 5.0, gomma=False)
    for z in (0.6, 5.55):
        box("traversa", (6.6, 0.3, 0.34), flat("c4803f"), (0, -1.8, z), bevel=0.05)
    for q in (-1, 1):
        braccio((q * 1.35, -0.3, 2.3), (q * 1.25, -2.15, 2.5), "presa")
    # la palla al piede
    ball("palla", (1.45, -2.6, 0.45), 0.5, flat("5a6080"))
    tube("catena", [(1.05, -2.5, 0.35, 0.07), (0.75, -2.4, 0.12, 0.07), (0.6, -1.4, 0.15, 0.07)], flat(INK))
    scritta((1.45, -3.12, 0.45), "12", 0.42, WHITE, 0.05)
    return view((0, 0, 3.3), 59)


def card_85():
    """Bronbrax il Copione: nella scuola di fronte sono gia al problema tre."""
    box("cielo", (60, 0.1, 40), sf("5a62b0", 1), (0, 14, 12), bevel=0.01)
    box("tetto", (60, 9, 0.2), sf("d87a6a"), (0, 0, -0.1), bevel=0.01)
    box("scuola", (4.6, 1, 14), sf("8a8ad8"), (2.8, 9, -2.2), bevel=0.04)
    for x in (1.6, 3.6):
        for z in (0.8, 2.8):
            box("finestra", (1.1, 0.1, 1.2), flat("ffe98a", glow=1), (x, 8.45, z), bevel=0.02)
    stelle([(x, 13, z, 0.2) for x, z in ((-4.5, 9.4), (-1.8, 11), (0.9, 9.8), (4.4, 10.8), (-5.0, 5.4), (-1.4, 6.6))], "fff6b0")
    zitto(ball("luna", (-3.6, 13, 8.3), (0.9, 0.1, 0.9), flat("ffe98a", glow=1)))
    yield
    with posed((-0.95, 0, 0)):
        s = scara([(tondo(1.45, 1.55, (0, 2.6), 0.06, 9, 3), 1.7, 1.0)], "rosa", None, "smorfia", (0.05, 2.2, 1.1), gambe="piedi", scarpe=YELLOW, bz=-0.35, bw=0.45, motivo=pois("dc4a90", 0.8, 0.15), sx=(-1.7, -1.1, 1.3, "presa"), capelli=4)
        a = s.front(0.15, 3.1)
        tube("telescopio", [(a.x - 0.1, a.y + 0.25, a.z, 0.36), (1.0, -1.35, 3.55, 0.38)], flat("4a5068"), per=2, seg=26)
        tube("telescopio", [(0.95, -1.33, 3.52, 0.46), (2.3, -1.6, 4.25, 0.5)], flat(YELLOW), per=2, seg=26)
        tube("telescopio", [(2.2, -1.58, 4.2, 0.58), (2.95, -1.75, 4.6, 0.62)], flat(RED), per=2, seg=26)
        occhio((a.x - 0.62, a.y - 0.05, a.z + 0.42), 0.4, open_="chiuso")
        for d in (-0.75, 0, 0.75):
            tube("treppiede", [(1.45, -1.4, 3.4, 0.08), (1.45 + d, -1.5 - abs(d) * 0.4, 0.05, 0.08)], flat(WOOD), per=2)
    foglio((-2.2, -1.55, 1.7), (0, -12, 0), 0.8, "conti")
    return view((0, 0, 3.0), 60)


def card_86():
    """Frombaldo della Ricreazione: gli hanno detto di non farla scoppiare. Obbedisce."""
    cortile("9adcfb")
    yield
    ball("gomma", (0.1, -0.2, 5.3), (1.75, 1.5, 1.65), flat("ff85bd"))
    linee([[(-1.05, -1.3, 5.9), (-0.7, -1.45, 6.3), (-0.2, -1.4, 6.5)]], WHITE, 0.09, muto=True)
    with posed((0.05, -0.2, 0.7), (0, 6, 0)):
        s = scara([(tondo(1.2, 1.15, (0, 1.9), 0.05, 9, 5), 1.5, 0.9)], "verde", 2, None, (0, 1.8, 1.05), gambe=((-0.75, -0.3, -0.35), (0.95, -0.2, -0.1)), scarpe=BLUE, dx=(1.9, -0.8, 2.3, "aperta"), sx=(-1.9, -0.8, 1.6, "aperta"), look=(0.1, -1, 1.0), pupil=0.3, open_=1, guance=True)
        tube("labbra", [(math.cos(i * math.tau / 12) * 0.3, -0.75, 2.72 + math.sin(i * math.tau / 12) * 0.2, 0.12) for i in range(13)], flat("1f8050"), per=3)
        ball("gomma", (0, -0.7, 2.95), (0.3, 0.3, 0.4), flat("ff85bd"))
    for x, c, f in ((-1.9, "giallo", "quadro"), (2.0, "arancio", "tondo")):
        amico((x, 0.4, 0), 0.95, c, f, "risata", (-x * 0.3, -0.8, 1), su=True, seed=4)
    uccello((2.15, -0.5, 4.9), 0.7, "blu", ali="su", look=(-1, -1, 0.2))
    return view((0, 0, 3.4), 58)


def card_87():
    """Buccodorso Senza Compiti: li ha fatti con l'inchiostro invisibile. Tutti."""
    biblioteca("8a78c8")
    box("notte", (30, 0.1, 30), sf("6a62b8", 1), (0, 5.5, 8), bevel=0.01)
    yield
    lenz = liscio([(-1.5, 0.7), (-1.75, 2.6), (-1.35, 4.5), (0, 5.5), (1.35, 4.5), (1.75, 2.6), (1.7, 0.7), (1.15, 1.25), (0.6, 0.6), (0.05, 1.2), (-0.5, 0.6), (-1.0, 1.25)], 5)
    s = scara([(lenz, 1.6, 0.9)], "bianco", 2, "risata", (0, 3.85, 1.2), gambe=None, dx=(2.2, -1.3, 3.1, "presa", 0.5), sx=(-2.2, -1.2, 4.3, "aperta", 0.55), look=(0.6, -1, -0.4), arti="7c8298", bw=0.55, guance=True)
    foglio((1.55, -1.75, 1.9), (0, 8, 0), 1.35, "niente")
    # la lampada fa apparire tutto
    with posed((2.0, -1.75, 3.6), (0, 190, 0)):
        lathe("torcia", [(0, 0), (0.2, 0), (0.2, 0.7), (0.36, 0.95), (0.36, 1.1), (0, 1.1)], flat(RED), (0, 0, -0.5), seg=20)
    pezzo([(-0.25, 0), (0.25, 0), (0.75, -1.5), (-0.85, -1.5)], "fff6a0", (1.85, -1.85, 2.95), (0, 10, 0), t=0.02, muto=True, mat=sf("fff08a", 1))
    linee([[(1.1 + 0.18 * i, -1.95, z + (0.05 if i % 2 else -0.05)) for i in range(5)] for z in (1.5, 1.8, 2.1)], "d8dff0", 0.03, muto=True)
    scritta((-2.1, -0.8, 2.6), "?", 0.8, YELLOW, 0.08)
    stelle(((-2.2, -0.5, 6.0, 0.22), (0.9, -0.5, 6.3, 0.26), (2.3, -0.5, 5.3, 0.2)))
    return view((0, 0, 3.2), 67)


def card_88():
    """Talauro della Gita Annullata: il planetario e chiuso. La stanza dei cartoni no."""
    box("cielo", (60, 0.1, 50), sf("4a50a8", 1), (0, 9, 6), bevel=0.01)
    stelle([(x, 8, z, s) for x, z, s in ((-2.9, 7.6, 0.25), (-1.2, 8.4, 0.18), (2.9, 6.6, 0.3), (3.4, 2.4, 0.2), (-3.3, 3.8, 0.22), (1.6, 8.6, 0.2), (-3.0, 0.2, 0.25))], "fff6b0")
    for x, z, r, c in ((2.6, 8.3, 0.7, "ffb84a"), (-3.2, 5.7, 0.45, "ff85bd")):
        pezzo(tondo(r), c, (x, 7, z), t=0.2, mat=sf(c))
        linee([[(x + math.cos(a) * r * 1.6, 6.8, z + math.sin(a) * r * 0.4 + math.cos(a) * 0.2) for a in (i * math.tau / 16 for i in range(17))]], WHITE, 0.05, muto=True)
        linee([[(x, 7, z + r), (x, 7, 12)]], WHITE, 0.025, muto=True)
    yield
    with posed((0.05, 0, 0.8), (0, 14, 0)):
        scafo = liscio([(-1.3, 0), (-1.5, 1.6), (-1.35, 3.4), (-0.7, 4.9), (0, 5.7), (0.7, 4.9), (1.35, 3.4), (1.5, 1.6), (1.3, 0)], 5)
        s = scara([(scafo, 2.2, 1.2)], "panna", None, None, gambe=None, motivo=lambda p, n: "f5483c" if p.z > 4.45 else "d9a05c" if n.y > -5 else None)
        for x, z, a in ((-0.6, 1.0, 8), (0.55, 0.75, -20)):
            pezzo(quadro(1.0, 0.2, tondi=0.02), "e8d4a0", s.front(x, z, 0.05), (0, a, 0), t=0.05)
        for q in (-1, 1):
            pezzo(liscio([(0, 1.6), (q * 1.25, 0.3), (q * 1.3, -0.7), (0, 0.1)], 4), RED, (q * 1.2, 0, 0.3), t=0.25)
        # l'oblo, e chi lo guida
        a = s.front(0, 2.95)
        lathe("oblo", [(1.05, -0.2), (1.3, -0.2), (1.3, 0.25), (1.05, 0.25), (1.05, -0.2)], flat("7c8298"), (0, a.y, 2.95), (90, 0, 0), seg=36)
        with posed((0, a.y + 0.2, 2.9)):
            scara([(tondo(1.02, 0.98, (0, 0), 0.02), 1.2, 0.6)], "azzurro", 2, "risata", (0, 0.12, 0.9), gambe=None, look=(0.4, -1, 0.4), capelli=None, bw=0.55)
            lathe("casco", [(0.98, 0), (0.9, 0.4), (0.5, 0.75), (0, 0.85)], flat("c9cfe0"), (0, 0.1, 0.5), seg=24)
        for c, w, h in (("ff8f2e", 1.0, 1.7), (YELLOW, 0.6, 1.05)):
            pezzo(gira(liscio([(-0.7, 0), (-1.0, -0.35), (-0.55, -0.5), (-0.4, -0.85), (0, -0.6), (0.3, -1.0), (0.5, -0.5), (1.0, -0.35), (0.7, 0)], 4), s=(w, h)), c, (0, -0.2 - w * 0.2, 0.05), t=0.12)
    return view((0, 0, 3.25), 66)


def card_89():
    """Cicccolauro della Gita Annullata: il pullman parte. In verticale."""
    cielo("8fdcfb", ((-2.6, 6.2, 0.9), (2.7, 3.4, 1.1), (-2.5, 1.2, 1.2)))
    for x, h, c in ((-3.4, 1.0, "9ddb6a"), (0.5, 0.6, "8fd06a"), (4.0, 1.1, "9ddb6a")):
        ball("collina", (x, 8, -2.8), (3.4, 1.0, 1.8 + h), sf(c))
    yield
    nodo = V((0.1, -0.2, 3.5))
    rng = random.Random(3)
    for i, (x, z, c) in enumerate(((-1.5, 6.1, RED), (-0.5, 6.6, YELLOW), (0.6, 6.75, BLUE), (1.6, 6.2, "43bf5e"), (-1.0, 5.4, "ff85bd"), (0.1, 5.7, "ff8f2e"), (1.15, 5.45, "a066f2"))):
        ball("palloncino", (x, 0.2 * (i % 3), z), (0.58, 0.5, 0.7), flat(c))
        linee([[(x, 0.1, z - 0.68), tuple((V((x, 0, z - 0.7)) + nodo) / 2 + V((0.05, 0, -0.1))), tuple(nodo)]], INK, 0.025)
    with posed((0.1, -0.3, 0.3), (0, -10, 0)):
        pts = quadro(4.6, 2.3, (0, 1.4), 0.07, 0.45)
        s = scara([(pts, 1.7, 0.6)], "giallo", None, "risata", (1.0, 1.35, 1.0), gambe=None, bw=0.6, bz=-0.55, motivo=lambda p, n: "f5483c" if 0.48 < p.z < 0.7 else "bfeaff" if 1.55 < p.z < 2.25 and p.x < 0.1 and abs((p.x + 5) % 1.0 - 0.5) < 0.37 and n.y < -0.4 else None, tubi=[[(-0.6, 0, 2.4, 0.12), (-0.05, 0, 3.0, 0.12), (0.5, 0, 2.4, 0.12)]])
        for x in (0.65, 1.55):
            occhio(s.front(x, 1.85), 0.4, (0.3, -1, 0.5))
        for x in (-1.45, 1.35):
            lathe("ruota", [(0, -0.18), (0.52, -0.18), (0.52, 0.18), (0, 0.18)], flat(INK), (x, -0.75, 0.25), (90, 0, 0), seg=26)
            pezzo(tondo(0.24), "d8deec", (x, -0.98, 0.25), t=0.08)
        for i, c in enumerate(("lime", "rosa")):
            with posed((-1.4 + i * 1.0, -0.8, 1.72), size=0.42):
                scara([(tondo(0.75, 0.75, (0, 0.45)), 0.8, 0.5)], c, 2, "risata", (0, 0.5, 0.75), gambe=None)
        for q, x in ((-1, -2.3), (1, 2.35)):
            braccio((x, -0.2, 1.4), (x + q * 0.35, -0.7, 2.5), "aperta")
    uccello((-2.1, -0.4, 4.2), 0.65, "blu", ali="su", look=(1, -1, 0.2))
    return view((0.05, 0, 3.4), 56)


def card_90():
    """Sgralapone dell'Ultima Ora: sveglissimo. Tiene tutto su con due matite."""
    aula("c4ccf4", finestra_="luna", cartina=False, fila=False, zoccolo="8f9ce0")
    orologio((-1.9, 4.2, 6.7), 0.8, 1, 57)
    yield
    s = scara([(liscio([(-2.2, -0.6), (-2.3, 2.2), (-1.8, 4.2), (0, 5.0), (1.8, 4.2), (2.3, 2.2), (2.2, -0.6)], 5), 2.2, 1.3)], "lime", None, "boh", (0, 2.7, 1.6), gambe=None, bw=0.55, bz=-0.95, capelli=5)
    for q in (-1, 1):
        a = s.front(q * 0.85, 3.05)
        occhio((a.x, a.y, a.z), 0.78, (q * -0.15, -1, 0), 0.95, pupil=0.26)
        # le venuzze del sonno
        linee([[(a.x + q * 0.72, a.y - 0.28, a.z + d), (a.x + q * 0.52, a.y - 0.52, a.z + d * 0.7)] for d in (-0.25, 0.05, 0.3)], "ff85bd", 0.03, muto=True)
        matitona((a.x + q * 0.18, a.y - 0.85, a.z - 0.72), (0, q * 3, 0), 0.38, ("rosso", "giallo")[q > 0], 2.0)
        tube("palpebra", [(a.x - 0.72, a.y - 0.35, a.z + 0.52, 0.15), (a.x, a.y - 0.62, a.z + 0.98, 0.17), (a.x + 0.72, a.y - 0.35, a.z + 0.52, 0.15)], flat("68a828"))
        tube("occhiaia", [(a.x - 0.6, a.y - 0.35, a.z - 0.62, 0.07), (a.x, a.y - 0.55, a.z - 0.95, 0.09), (a.x + 0.6, a.y - 0.35, a.z - 0.62, 0.07)], flat("68a828"))
    banco((0, -1.8, -0.5), 1.2, w=4.2, h=1.0)
    for q in (-1, 1):
        mano((q * 1.7, -2.1, 0.95), (0, -0.3, 1), "aperta", PENCIL, 0.13, 1.3)
    foglio((0.1, -2.4, 0.76), (-60, 0, 5), 0.9, "righe")
    return view((0, 0, 2.9), 64)


def card_91():
    """Grutorello il Copione: cinque compiti uguali. Cinque alunni uguali."""
    aula("c8e8ff", cartina=False, finestra_=None, fila=False, zoccolo="ffc27a")
    def sagoma():
        return liscio([(-0.62, 4.3), (0, 4.65), (0.62, 4.3), (0.7, 3.5), (0.45, 3.0), (0.6, 2.75), (1.32, 3.0), (1.32, 2.5), (0.62, 2.2), (0.85, 0.75), (0.3, 0.7), (0, 1.4), (-0.3, 0.7), (-0.85, 0.75), (-0.62, 2.2), (-1.32, 2.5), (-1.32, 3.0), (-0.6, 2.75), (-0.45, 3.0), (-0.7, 3.5)], 4)
    yield
    for x, c in ((-2.0, "bianco"), (2.0, "panna")):
        with posed((x, 0.5, 1.4)):
            scara([(sagoma(), 0.14, 0.05)], c, 2, "ghigno", (0, 3.8, 0.75), gambe=None, look=(-0.2 * x, -1, 0), bw=0.4)
    with posed((0, -1.1, -0.65), size=1.12):
        s = scara([(sagoma(), 0.9, 0.4)], "arancio", 2, "ghigno", (0, 3.75, 0.85), gambe=None, look=(0.6, -1, 0.2), bw=0.42, capelli=3)
    # le forbici, colpevoli
    t = empty((1.65, -1.9, 1.5), (0, -28, 0), 1.0)
    for q in (-1, 1):
        pezzo([(-0.1, 0), (0.1, 0), (0.14 * q, 1.5)], "d8deec", (0, 0, 0), (0, q * 12, 0), t=0.08, parent=t)
        zitto(tube("anello", [(q * 0.3 + math.cos(a) * 0.27, 0, -0.42 + math.sin(a) * 0.33, 0.08) for a in (i * math.tau / 14 for i in range(15))], flat(RED), per=2)).parent = t
    for x, y, a in ((-1.5, -1.8, 20), (-0.7, -2.4, 70), (0.5, -2.3, 10), (-2.0, -2.3, 50)):
        pezzo([(-0.2, -0.1), (0.2, -0.05), (0.05, 0.18)], WHITE, (x, y, 0.05), (-90, 0, a), t=0.04)
    return view((0, 0, 3.0), 60)


def card_92():
    """Buganocchio Senza Compiti: erano tanti. Hanno scaldato tutta la sera."""
    prato_disegnato("4a4f9a", "4f8a68")
    zitto(ball("luna", (2.6, 10, 9.0), (0.8, 0.1, 0.8), flat("ffe98a", glow=1)))
    stelle([(x, 9, z, 0.17) for x, z in ((-3.2, 8.8), (-1.2, 9.6), (0.8, 8.4), (-2.2, 7.0), (3.6, 7.2))], "fff6b0")
    yield
    with posed((-0.95, 0.2, 0)):
        tube("tronco", [(-1.5, 0.2, 0.4, 0.42), (1.3, 0.2, 0.4, 0.42)], flat(WOOD), per=2)
        s = scara([(liscio([(-1.2, 0.9), (-1.35, 2.4), (-1.0, 3.9), (0, 4.4), (1.0, 3.9), (1.35, 2.4), (1.2, 0.9)], 5), 1.5, 0.9)], "turchese", 2, "risata", (0, 3.1, 1.1), gambe="seduto", scarpe=YELLOW, dx=(1.6, -1.2, 2.5, "presa"), sx=(-1.5, -1.0, 1.7, "aperta"), look=(0.8, -1, -0.3), bw=0.5, motivo=sotto(1.4, "ffd98a", 0.1))
    matitona((0.6, -1.5, 2.45), (0, 62, 0), 0.34, "giallo", 5.2)
    pezzo(quadro(0.5, 0.42, tondi=0.14), WHITE, (1.95, -1.6, 3.2), (0, 62, 0), t=0.4, R=0.12)
    pezzo(quadro(0.2, 0.4, tondi=0.08), "c4803f", (1.8, -1.84, 3.12), (0, 62, 0), t=0.03)
    for i, (x, z, a, v) in enumerate(((0.95, 0.35, -70, "3"), (1.6, 0.25, 85, "4"), (2.05, 0.45, 60, None), (1.4, 0.6, -20, "2"))):
        foglio((x, -1.35 - i * 0.05, z), (-20, a, 0), 0.75, "conti", voto=v, seed=i)
    for c, w, h, y in (("f5483c", 1.0, 2.35, -1.75), ("ff8f2e", 0.78, 1.75, -1.9), (YELLOW, 0.48, 1.1, -2.05)):
        pezzo(gira(liscio([(-0.7, 0), (-0.95, 0.4), (-0.6, 0.65), (-0.4, 0.5), (-0.1, 1.0), (0.25, 0.55), (0.5, 0.78), (0.9, 0.35), (0.7, 0)], 4), s=(w, h)), c, (1.5, y, 0.1), t=0.1)
    for x, z in ((1.1, 4.6), (1.9, 5.3), (1.4, 6.0)):
        pezzo(quadro(0.28, 0.32, storto=0.08), "ffb84a", (x, -1.0, z), (0, x * 30, 0), t=0.04)
    return view((0, 0, 3.0), 66)


def card_93():
    """Ciccconocchio Interrogato a Sorpresa: scende quando finisce l'ora."""
    aula("ffc8b0", cartina=False, finestra_=None, zoccolo="e8886a")
    lineette((0.0, 4.2, 4.6), range(0, 360, 30), 3.2, 4.4, "ffe9a0", r=0.08)
    yield
    with posed((0.1, 0, 0), (0, 5, 0)):
        tube("filo", [(0, 0, 9.5, 0.06), (0, 0, 6.6, 0.06)], flat(INK), per=2)
        lathe("lampada", [(0, 1.0), (0.25, 1.0), (0.4, 0.75), (1.35, 0), (1.3, -0.06), (0, 0.4)], flat("43bf5e"), (0, 0, 5.75), seg=32)
        gatto = raggi(17, 1.12, 1.5, (0, 3.55), wob=0.14, seed=4, sz=1.05, morbido=False)
        s = scara([(gatto, 1.3, 0.6)], "blu", ((-0.52, 0, 0.5), (0.52, 0, 0.5)), None, (0, 3.75, 1.05), gambe=((-0.95, -0.7, 1.2), (0.95, -0.7, 1.0)), scarpe=None, arti="2448b8", anca=0.6, open_=1, pupil=0.2, look=(0.1, -1, -0.6), dx=(1.15, -0.4, 5.95, "tre", 0.6), sx=(-1.15, -0.4, 5.95, "tre", 0.6), tubi=[])
        for q in (-1, 1):
            pezzo(liscio([(-0.35, 0), (q * 0.15, 0.85), (0.35, 0)], 3), "3f78f5", (q * 0.75, -0.1, 4.7), (0, q * 12, 0), t=0.3, R=0.1)
            pezzo(liscio([(-0.2, 0), (q * 0.1, 0.5), (0.2, 0)], 3), "ff9ac0", (q * 0.76, -0.32, 4.8), (0, q * 12, 0), t=0.06)
            linee([[(q * 0.45, -0.9, 3.05 + d), (q * 1.5, -1.0, 3.15 + d * 3)] for d in (-0.1, 0, 0.1)], INK, 0.03, muto=True)
        a = s.front(0, 3.15, 0.05)
        pezzo([(-0.15, 0.1), (0.15, 0.1), (0, -0.1)], "ff85bd", a, t=0.1)
        bocca(s, "zigzag", 0, 2.75, 0.4)
        tube("coda", [(0.8, 0.3, 2.7, 0.22), (1.7, 0.2, 2.3, 0.28), (2.0, 0.1, 3.2, 0.32), (1.9, 0.1, 4.1, 0.05)], flat("3f78f5"))
    # sotto, chi ha fatto la domanda
    for x, c, f in ((-1.6, "giallo", "quadro"), (1.75, "rosa", "triangolo")):
        amico((x, -1.4, -0.0), 0.9, c, f, "oh", (-x * 0.3, -0.8, 1), su=x > 0, seed=3)
    scritta((-1.55, -1.4, 2.5), "?", 0.8, RED, 0.09)
    return view((0, 0, 3.35), 60)


def card_95():
    """Cicbignac il Giustificato: ha salvato un gatto. Il gatto non voleva."""
    box("cielo", (60, 0.1, 50), sf("ffb8a0", 1), (0, 9, 6), bevel=0.01)
    zitto(ball("sole", (1.5, 8.6, 6.4), (2.3, 0.1, 2.3), flat("ffe07a", glow=1)))
    rng = random.Random(6)
    for i in range(7):
        h = rng.uniform(1.0, 3.6)
        box("palazzo", (1.5, 0.6, 8), sf(("8a7ad8", "a58ae0", "7a92e8")[i % 3]), (-4.6 + i * 1.5, 7, h - 5.2), bevel=0.02)
        for z in (h - 1.7, h - 2.6):
            for x in (-0.3, 0.3):
                box("luce", (0.28, 0.1, 0.36), flat("ffe98a", glow=1), (-4.6 + i * 1.5 + x, 6.65, z), bevel=0.01)
    yield
    with posed((0, 0, 0.6), (0, 14, 0)):
        pezzo(liscio([(-0.9, 3.0), (0.9, 3.0), (0.6, 1.5), (-0.2, 0.2), (-1.0, -0.4), (-1.5, 0.3), (-2.3, -0.2), (-2.4, 1.0), (-1.7, 2.2)], 5), RED, (0, 0.7, 0.4), t=0.2)
        s = scara([(liscio([(-1.15, 3.7), (0, 4.1), (1.15, 3.7), (1.2, 2.4), (0.7, 1.0), (0, 0.6), (-0.7, 1.0), (-1.2, 2.4)], 5), 1.4, 0.8)], "blu", 2, "ghigno", (0, 3.05, 1.05), gambe=((-0.8, 0.2, -0.45), (0.3, -0.3, -0.6)), scarpe=YELLOW, dx=(1.35, -0.9, 5.3, "presa"), sx=(-1.35, -0.8, 1.6, "presa"), look=(0.5, -1, 0.5), bw=0.52)
        a = s.front(0, 1.45, 0.05)
        pezzo(raggi(5, 0.36, 0.55, morbido=False), YELLOW, a, t=0.1)
        scritta((a.x, a.y - 0.1, a.z), "1", 0.5, RED, 0.06)
        # il gatto, sul cucuzzolo
        with posed((-0.15, -0.15, 3.95), (0, -10, 0), 0.72):
            g = scara([(liscio([(-0.95, 0.2), (-1.0, 1.1), (-0.95, 1.95), (-0.45, 1.5), (0.45, 1.5), (0.95, 1.95), (1.0, 1.1), (0.95, 0.2), (0, 0)], 4), 1.0, 0.5)], "arancio", 2, "muso", (0, 0.95, 0.85), gambe=((-0.55, -0.5, -0.25), (0.55, -0.5, -0.25)), scarpe="ff8f2e", arti="d9561c", open_=0.55, tilt=16, look=(0, -1, 0), tubi=[[(0.8, 0.2, 0.4, 0.15), (1.5, 0.1, 0.6, 0.15), (1.6, 0.0, 1.4, 0.13), (1.3, 0, 1.7, 0.08)]], motivo=righe("d9561c", 0.55, 0.3), bw=0.3)
            for q in (-1, 1):
                linee([[(q * 0.4, -0.75, 0.75 + d), (q * 1.15, -0.8, 0.8 + d * 2.5)] for d in (-0.1, 0.1)], INK, 0.035, muto=True)
    lineette((-0.8, -0.3, 0.6), (200, 220, 240), 1.0, 1.7, WHITE)
    return view((0, 0, 3.4), 63)


def card_96():
    """Truccobrax del Diario Firmato: la firma compare. La mamma, quando lo scopre, anche."""
    cameretta("4a4aa8", "7a68c0")
    yield
    s = scara([(liscio([(-0.8, 4.4), (0, 4.6), (0.8, 4.4), (1.1, 3.4), (1.5, 1.6), (1.9, 0.25), (0, 0.1), (-1.9, 0.25), (-1.5, 1.6), (-1.1, 3.4)], 5), 1.7, 0.9)], "viola", 2, "ghigno", (0, 3.75, 1.0), gambe=((-0.6, -0.7, 0), (0.6, -0.7, 0)), scarpe=YELLOW, dx=(1.75, -1.2, 3.6, "presa", 0.58), sx=(-1.7, -1.1, 2.6, "aperta", 0.58), look=(0.8, -1, 0.2), bw=0.42, anca=0.4)
    lathe("tesa", [(0, 0.05), (1.5, 0.0), (1.5, 0.12), (0, 0.25)], flat("3f3aa0"), (0, 0, 4.45), (6, -6, 0), seg=34)
    tube("cappello", [(0, 0, 4.5, 0.95), (0.05, 0, 5.3, 0.62), (0.15, 0, 6.1, 0.36), (-0.35, -0.1, 6.65, 0.14), (-0.7, -0.15, 6.4, 0.05)], flat("3f3aa0"), seg=26)
    stelle(((-0.35, -0.95, 5.0, 0.2), (0.4, -0.75, 5.45, 0.15), (-0.75, -0.2, 6.3, 0.2)))
    pezzo(liscio([(-0.75, 0.25), (0, 0.1), (0.75, 0.25), (0.5, -0.7), (0.05, -1.75), (-0.45, -0.75)], 5), WHITE, (0, -0.95, 2.95), t=0.3, R=0.15)
    # la piuma
    pezzo(liscio([(0, 0), (0.42, 0.6), (0.38, 1.6), (0.05, 2.4), (-0.3, 1.6), (-0.22, 0.6)], 5), "a8e4fa", (1.8, -1.45, 3.7), (0, 14, 0), t=0.1)
    linee([[(1.72, -1.55, 3.0), (1.85, -1.55, 3.9), (2.25, -1.55, 5.7)]], INK, 0.045)
    # la firma che vola
    fi = [(1.7, 2.95), (1.1, 2.2), (0.8, 1.2), (1.4, 0.8), (1.9, 1.5), (1.3, 1.9), (0.4, 1.0), (-0.1, 0.8), (0.2, 1.7), (-0.4, 1.8), (-0.7, 0.8), (-1.2, 0.9), (-1.0, 1.8), (-1.7, 1.7), (-2.2, 0.9)]
    linee([[(x, -1.75, z - 0.1) for x, z in fi]], "ffd22a", 0.085, muto=False)
    stelle(((-2.2, -1.5, 3.8, 0.22), (-1.9, -1.0, 5.2, 0.16), (2.15, -1.7, 2.3, 0.16), (-2.3, -1.6, 0.4, 0.16), (0.9, -0.5, 6.4, 0.18)))
    return view((0, 0, 3.3), 68)


def card_97():
    """Sgraruldo il Rimandato: tre mesi sul davanzale. Nessuno l'ha annaffiato, e studiato meno."""
    stanza("ffcf7a", "e8a05a", ("ffa85a", 1.3))
    finestra((0.0, 4.5, 6.0), 4.6, 4.2, "8fdcfb", "ffffff")
    zitto(ball("sole", (0.9, 4.2, 6.8), (1.0, 0.06, 1.0), flat("ffc81e", glow=1)))
    lineette((0.9, 4.1, 6.8), range(0, 360, 30), 1.2, 1.6, "ffb01e", r=0.08)
    yield
    lathe("vaso", [(0, 0), (0.95, 0), (1.25, 1.25), (1.4, 1.25), (1.4, 1.65), (0, 1.6)], flat("e87a4a"), (-0.1, 0, 0), seg=30)
    s = scara([(liscio([(-1.0, 1.4), (-1.15, 3.4), (-0.9, 4.7), (0, 5.2), (0.9, 4.7), (1.15, 3.4), (1.0, 1.4)], 5), 1.6, 0.9)], "verde", 2, "lingua", (-0.05, 3.65, 1.1), gambe=None, open_=0.5, tilt=-14, look=(0.4, -1, 0), bw=0.5, tubi=[[(-0.9, 0, 2.5, 0.38), (-1.75, -0.1, 2.6, 0.38), (-1.85, -0.1, 3.7, 0.36)], [(0.9, 0, 2.2, 0.36), (1.65, -0.1, 2.35, 0.36), (1.75, -0.1, 3.1, 0.34)]], motivo=righe("2fa050", 0.45, 0.25, 0.1))
    rng = random.Random(4)
    for i in range(16):
        x, z = rng.uniform(-0.95, 0.95), rng.choice((1.95, 2.3, 2.6, 4.6, 4.8))
        p = s.front(x, z)
        if p:
            linee([[(p.x - 0.09, p.y - 0.06, p.z + 0.09), (p.x + 0.09, p.y - 0.12, p.z - 0.05)], [(p.x + 0.09, p.y - 0.06, p.z + 0.1), (p.x - 0.07, p.y - 0.12, p.z - 0.07)]], WHITE, 0.03, muto=True)
    pezzo(raggi(6, 0.22, 0.45), "ff85bd", (-0.3, -0.25, 5.35), t=0.2, R=0.08)
    ball("polline", (-0.3, -0.4, 5.35), 0.16, flat(YELLOW))
    # il ventilatorino e l'annaffiatoio, vuoto
    t = empty((1.85, -1.5, 1.9), (0, 0, -25), 0.72)
    tube("asta", [(0, 0.1, 0, 0.1), (0, 0.1, -2.1, 0.1)], flat("7c8298"), per=2).parent = t
    lathe("base", [(0, 0), (0.7, 0), (0.5, 0.25), (0, 0.25)], flat("3f78f5"), (0, 0.1, -2.6), seg=22, parent=t)
    for i in range(3):
        pezzo(gira(liscio([(0, 0), (0.35, 0.35), (0.3, 0.85), (-0.1, 0.9), (-0.15, 0.4)], 4), rot=i * 120), "a8e4fa", (0, -0.1, 0), t=0.06, parent=t)
    tube("gabbia", [(math.cos(i * math.tau / 24) * 1.0, -0.1, math.sin(i * math.tau / 24) * 1.0, 0.06) for i in range(25)], flat("3f78f5"), per=2).parent = t
    ball("perno", (0, -0.2, 0), 0.17, flat("3f78f5")).parent = t
    for x, z in ((-1.75, 5.1), (1.35, 5.2)):
        gocce(((x, -0.8, z),), 0.7)
    for i, (x, y) in enumerate(((-1.7, -1.4), (-1.0, -1.9))):
        pezzo(liscio([(-0.3, 0), (0, 0.2), (0.35, 0), (0, -0.18)], 4), "c4803f", (x, y, 0.06), (-80, 0, i * 40), t=0.05)
    return view((0, 0, 3.15), 66)


def card_98():
    """Sgraccotto il Rimandato: il quattro va via. Un po' anche lui."""
    pagina("a8e0ff")
    yield
    gomma = quadro(2.9, 4.3, (0, 2.9), 0.07, 0.55, 3)
    with posed((0, 0, 0), (0, -6, 0)):
        s = scara([(gomma, 1.4, 0.6)], "rosa", 2, "smorfia", (0, 2.85, 1.15), gambe="largo", scarpe=RED, look=(0.4, -1, 1.1), open_=0.95, bw=0.5, bz=-0.95, dx=(1.0, -1.35, 4.75, "presa"), sx=(-1.95, -0.9, 2.0, "aperta"), motivo=lambda p, n: "3f78f5" if p.z < 1.75 + 0.06 * math.sin(p.x * 9) else "ffc8de" if (p.x - 0.55) ** 2 + (p.z - 4.35) ** 2 < 0.35 else None)
        a = s.front(-0.25, 4.35)
        scritta((-0.3, a.y - 0.05, 4.35), "4", 1.25, RED, 0.12)
        # la fetta di gomma con cui si gratta
        pezzo(quadro(0.85, 0.5, storto=0.05, tondi=0.12), "ffb8d4", (0.85, -1.6, 4.55), (0, -30, 0), t=0.4, R=0.12)
    rng = random.Random(8)
    for i in range(18):
        x, z = rng.uniform(0.6, 2.3), rng.uniform(3.0, 5.6)
        tube("briciola", [(x, -1.6, z, 0.06), (x + 0.1, -1.6, z + 0.09, 0.08), (x + 0.22, -1.6, z + 0.02, 0.04)], flat("ff85bd"), seg=8)
    for i in range(14):
        x, y = rng.uniform(-2.0, 2.2), rng.uniform(-2.3, -1.0)
        tube("briciola", [(x, y, 0.08, 0.06), (x + 0.12, y, 0.14, 0.08), (x + 0.24, y, 0.08, 0.04)], flat("ff85bd"), seg=8)
    lineette((0.75, -1.7, 4.6), (20, 50, 80, 110), 0.75, 1.1, INK)
    for x, z, a in ((-2.0, 5.6, -15), (2.05, 1.7, 14)):
        scritta((x, -0.5, z), "4", 0.8, "f5a0a0", 0.07, (0, a, 0))
    return view((0, 0, 3.0), 67)


def card_99():
    """Zumfonocchio del Diario Firmato: noi, il re di casa nostra, approviamo."""
    presidenza("c84a5a", "b86a80", coppe=False)
    for x in (-2.7, 2.7):
        pezzo(liscio([(-0.9, 8), (0.9, 8), (0.7, 4), (0.95, 0), (-0.95, 0), (-0.7, 4)], 5), "8a3fd8", (x, 3.6, 0), t=0.4, R=0.2, mat=sf("a066f2"))
    yield
    s = scara([(liscio([(-1.35, 0.4), (-1.6, 2.4), (-1.1, 4.0), (0, 4.4), (1.1, 4.0), (1.6, 2.4), (1.35, 0.4)], 5), 1.7, 1.0)], "giallo", 2, "ghigno", (0, 3.45, 1.1), gambe=None, dx=(1.75, -1.6, 3.2, "presa"), sx=(-1.7, -1.5, 1.95, "aperta"), look=(0.4, -1, -0.6), bw=0.45, guance=True, open_=0.7)
    crown((0, 0.0, 4.35), (0, -7, 0), 1.35)
    pezzo(gira(nuvola_pts(6, 13, 0.4), s=(1.55, 1.25)), WHITE, (0, -0.55, 2.0), t=0.7, R=0.35)
    for x, z in ((-0.9, 2.1), (-0.35, 1.75), (0.35, 1.8), (0.9, 2.15)):
        zitto(pezzo(liscio([(-0.06, 0.12), (0.06, 0.12), (0.03, -0.14)], 3), INK, (x, -0.98, z), t=0.05))
    banco((0, -1.5, 0), 1.0, "a8642a", w=4.4, h=1.35)
    with posed((-0.05, -2.0, 1.72), (-52, 0, -4)):
        pezzo(quadro(2.5, 1.5, storto=0.05, tondi=0.06), "fff0c0", t=0.06)
        for z in (-0.8, 0.8):
            tube("rotolo", [(-1.35, 0, z, 0.16), (1.35, 0, z, 0.16)], flat("f2d48a"), per=2)
        linee([[(-1.0 + i * 0.12, -0.06, z + (0.04 if i % 2 else -0.04)) for i in range(int(n))] for z, n in ((0.4, 15), (0.15, 13), (-0.1, 8))], INK, 0.025, muto=True)
        pezzo(raggi(9, 0.34, 0.45, wob=0.08), RED, (0.65, -0.08, -0.25), t=0.1)
        pezzo(raggi(5, 0.1, 0.24, morbido=False), "b82440", (0.65, -0.16, -0.25), t=0.05)
    lathe("timbro", [(0, 0), (0.42, 0), (0.42, 0.25), (0.14, 0.4), (0.12, 0.8), (0.24, 1.05), (0.15, 1.25), (0, 1.3)], flat(GOLD), (1.7, -1.85, 2.45), (0, 12, 0), seg=26)
    lineette((1.65, -2.0, 2.2), (-150, -110, -70, -30), 0.4, 0.75, INK)
    lathe("candela", [(0, 0), (0.2, 0), (0.2, 0.7), (0, 0.7)], flat(RED), (-1.75, -1.7, 1.45), seg=18)
    pezzo(liscio([(0, 0), (0.14, 0.2), (0, 0.5), (-0.14, 0.2)], 4), "ffb84a", (-1.75, -1.7, 2.2), t=0.12)
    return view((0, 0, 3.2), 60)


def card_100():
    """Gnombaldo Senza Compiti: li aveva buttati. Sono tornati."""
    aula("a8c4f0", cartina=False, finestra_="luna", zoccolo="7a9ae0")
    yield
    spigoli = raggi(12, 1.55, 1.85, (0, 4.1), wob=0.1, seed=5, morbido=False, sz=0.95)
    s = scara([(spigoli, 1.7, 0.6), (raggi(9, 1.05, 1.3, (0, 2.2), wob=0.1, seed=2, morbido=False), 1.3, 0.5)], "bianco", 2, "zanne", (0, 4.35, 1.3), gambe=None, open_=0.8, tilt=16, ciglia=16, look=(0, -1, -0.6), bw=0.75, bz=-0.75)
    for z, w in ((5.35, 0.8), (4.35, 0.35), (2.2, 0.8), (1.95, 0.9)):
        for q in ((-1, 1) if z == 4.35 else (1,)):
            x0 = q * 1.25 if z == 4.35 else 0
            sulla(s, [[(x0 - w * 0.4 + i * w / 8, z + 0.05 * (-1) ** i) for i in range(8)]], BLUE, 0.03, 0.01, True)
    sulla(s, [[(-1.3, 3.6), (-0.95, 3.85), (-0.9, 3.4)], [(1.2, 5.0), (0.95, 4.95), (1.1, 5.25)], [(-0.7, 2.5), (-0.4, 2.2), (-0.5, 1.8)]], "9aa8cc", 0.03, 0.01, True)
    for q in (-1, 1):
        for i, (x, y, z, r) in enumerate(((1.35, -0.3, 2.75, 0.42), (1.75, -0.7, 3.1, 0.38), (2.0, -1.1, 3.75, 0.5))):
            cartaccia((q * x, y, z + (0.9 if q > 0 and i == 2 else 0.35 if q > 0 and i == 1 else 0)), r, seed=i + 3 + q)
    scritta((0.45, s.front(0.45, 5.4).y - 0.06, 5.35), "3", 0.6, RED, 0.06)
    # il cestino
    lathe("cestino", [(0, 0), (0.95, 0), (1.3, 1.6), (1.38, 1.6), (1.38, 1.75), (0, 1.5)], flat("3f78f5"), (0, 0, 0), seg=30)
    linee([[(math.cos(a) * 0.97, math.sin(a) * 0.97, 0.05), (math.cos(a) * 1.32, math.sin(a) * 1.32, 1.6)] for a in (math.radians(q) for q in range(190, 351, 20))], "2448b8", 0.04, muto=True)
    for x, y, r in ((-1.7, -1.6, 0.36), (1.75, -1.2, 0.3)):
        cartaccia((x, y, 0.3), r, seed=int(x * 9) + 40)
    amico((1.55, -2.1, 0), 0.68, "rosso", "tondo", "urlo", (-0.5, -0.7, 1), su=True, seed=3)
    return view((0, 0, 3.05), 58)


def card_101():
    """Rilapone del Diario Firmato: la firma c'e. Anche sul muro, sulla porta e sul gatto."""
    stanza("fff2cc", "ffc89a", ("ffffff", 0.6))
    for i, (x, z, r, c) in enumerate(((-2.4, 7.2, 0.9, RED), (0.1, 8.3, 0.8, BLUE), (2.6, 7.0, 0.95, "43bf5e"), (-3.0, 3.6, 0.8, "ff8f2e"), (3.1, 3.4, 0.8, "a066f2"))):
        ghirigoro((x, 4.35, z), r, 3, c, i, 0.07, 0.8)
    linee([[(-3.4 + i * 0.42, 4.35, 5.4 + (0.45 if i % 2 else -0.2)) for i in range(17)]], "ff5cb0", 0.09, muto=True)
    yield
    with posed((-0.15, 0, 0)):
        s = scara([(tondo(1.55, 1.45, (0, 3.75), 0.04, 10, 4), 1.7, 1.0), (tondo(1.15, 1.1, (0, 1.6), 0.03), 1.6, 0.9)], "pesca", 2, None, (0, 3.95, 1.25), gambe=((-1.2, -1.1, 0.25), (1.2, -1.1, 0.25)), scarpe="ffb48a", arti="ffb48a", anca=0.5, spalla=0.35, dx=(1.95, -1.0, 4.3, "presa", 0.32), sx=(-1.7, -1.0, 1.7, "aperta", 0.32), look=(0.6, -1, 0.5), guance=True, open_=1, motivo=lambda p, n: "ffffff" if p.z < 1.55 - 0.25 * abs(p.x) + 0.25 else None, r=0.15)
        tube("ciuffo", [(0, -0.3, 5.1, 0.09), (0.1, -0.4, 5.6, 0.08), (0.45, -0.4, 5.6, 0.07), (0.4, -0.4, 5.3, 0.05)], flat("c4803f"))
        a = s.front(0, 3.2, 0.08)
        pezzo(tondo(0.42, 0.34, wob=0.02), "3f78f5", a, t=0.12)
        tube("anello", [(math.cos(i * math.tau / 14) * 0.22, a.y - 0.2, a.z + math.sin(i * math.tau / 14) * 0.22, 0.06) for i in range(15)], flat(YELLOW), per=2)
        a = s.front(0, 1.2, 0.05)
        pezzo(tondo(0.14), YELLOW, a, t=0.08)
    matitona((1.8, -1.3, 4.5), (180, 12, 0), 0.62, "rosso", 1.4, gomma=False)
    linee([[(1.95 - 0.02 * i, -1.6, 5.6 + 0.12 * (i % 2)) for i in range(2)]], RED, 0.08)
    for x, y, c, a in ((-1.9, -1.6, "azzurro", 60), (1.6, -2.0, "verde", -50), (-0.4, -2.3, "giallo", 85)):
        matitona((x, y, 0.2), (0, 90, a), 0.42, c, 1.4, gomma=False)
    return view((0, 0, 3.15), 65)


def card_102():
    """Patldo Senza Compiti: otto scuse, una per braccio. Nessuna e buona."""
    aula("ffe08a", cartina=False, finestra_=None, fila=False, zoccolo="ffb46a")
    yield
    testa = liscio([(-1.0, 2.0), (-1.4, 3.0), (-1.35, 4.3), (0, 5.2), (1.35, 4.3), (1.4, 3.0), (1.0, 2.0), (0, 1.6)], 5)
    fini = ((-1.95, 5.6), (-2.05, 3.8), (-2.0, 2.1), (-1.2, 0.7), (1.95, 5.6), (2.05, 3.8), (2.0, 2.1), (1.2, 0.7))
    tent = []
    for x, z in fini:
        q = 1 if x > 0 else -1
        tent.append([(q * 0.55, 0, 2.2, 0.36), (q * 1.2, -0.3, 1.8 + (z - 2) * 0.12, 0.28), (x * 0.98, -0.6, (z + 1.7) / 2, 0.21), (x * 0.93, -0.85, z - 0.35, 0.14)])
    s = scara([(testa, 1.7, 1.0)], "fucsia", 2, "dentoni", (0, 3.55, 1.2), gambe=None, tubi=tent, look=(0.4, -1, 0.6), open_=0.9, tilt=-12, ciglia=-14, bw=0.45)
    y = -1.25
    orologio((-1.9, y, 5.75), 0.5, 7, 40)
    lathe("gomma", [(0.26, -0.12), (0.52, -0.12), (0.52, 0.12), (0.26, 0.12), (0.26, -0.12)], flat(INK), (-2.0, y, 3.9), (90, 0, 0), seg=26)
    foglio((-1.9, y, 2.0), (0, -12, 0), 0.7, "righe")
    pezzo([(-0.2, 0.3), (0.1, 0.15), (0.05, 0.42), (0.4, 0.5), (0.5, 0.2)], "ffe08a", (-1.85, y - 0.08, 2.15), t=0.06, muto=True)
    # termometro, cane, ombrello rotto, casco
    tube("termometro", [(-1.25, -1.6, 0.35, 0.13), (-1.05, -1.6, 1.25, 0.08)], flat(WHITE), per=2)
    ball("mercurio", (-1.27, -1.62, 0.3), 0.18, flat(RED))
    umbrella((1.85, y + 0.2, 6.1), (0, 16, 0), BLUE, 0.62)
    with posed((1.95, y, 3.55), size=0.52):
        scara([(liscio([(-0.7, 0.2), (-0.75, 1.2), (0, 1.5), (0.75, 1.2), (0.7, 0.2), (0, 0)], 4), 0.8, 0.4), (tondo(0.32, 0.6, (-0.85, 0.75), 0.03), 0.3, 0.2, -0.1), (tondo(0.32, 0.6, (0.85, 0.75), 0.03), 0.3, 0.2, -0.1)], "marrone", 2, "lingua", (0, 0.85, 0.85), gambe=None, naso=INK)
    matitona((1.85, y, 1.9), (0, -35, 0), 0.5, "azzurro", 1.3, rotta=True)

    mela((1.15, -1.6, 0.6), 0.55, morso=True)
    return view((0, 0, 3.25), 69)


def card_103():
    """Morfoffo della Lavagna: cancellare tocca a lui. Il gesso sa di limone."""
    lavagna((("8+8=1", 6.6, 0.35),), muro="ffcfa0")
    yield
    corpo = liscio([(-1.9, 0.6), (-2.05, 1.7), (-1.6, 2.9), (-1.5, 3.7), (-0.95, 4.0), (-0.4, 3.5), (0.4, 3.5), (0.95, 4.0), (1.5, 3.7), (1.6, 2.9), (2.05, 1.7), (1.9, 0.6), (0, 0.25)], 5)
    with posed((-0.1, -0.4, 0)):
        s = scara([(corpo, 1.8, 1.1)], "verde", None, None, gambe=((-1.4, -1.1, 0.1), (1.4, -1.1, 0.1)), scarpe="68a828", arti="1f8050", anca=0.9, dx=(1.95, -1.3, 1.5, "tre", 0.4), sx=(-1.95, -1.3, 1.5, "tre", 0.4), motivo=insieme(sotto(1.15, "e8f8a8", 0.05), pois("1f8050", 0.85, 0.14)), guance=True, faccia=(0, 3.0, 1.2))
        for q in (-1, 1):
            occhio((q * 0.98, -0.75, 3.6), 0.52, (q * -0.4, -1, 0.9), 0.85, q * -8, None)
        a = s.front(0, 2.3)
        linee([[(-1.25, a.y + 0.12, 2.55), (-0.6, a.y - 0.03, 2.2), (0, a.y - 0.05, 2.1), (0.6, a.y - 0.03, 2.2), (1.25, a.y + 0.12, 2.55)]], INK, 0.07)
        tube("lingua", [(0.1, a.y + 0.1, 2.15, 0.26), (0.25, a.y - 0.6, 2.0, 0.27), (1.4, a.y - 0.7, 2.7, 0.24), (2.0, -0.5, 4.3, 0.23), (1.7, 0.6, 5.4, 0.25), (1.0, 1.6, 5.9, 0.36)], flat("ff7f96"))
    # la striscia pulita, bagnata
    linee([[(-2.5, 4.2, 6.75), (-1.0, 4.2, 6.35), (0.6, 4.2, 6.5)], [(-2.4, 4.2, 5.6), (-1.2, 4.2, 5.75), (-0.4, 4.2, 5.5)]], "7ac8a8", 0.16, muto=True)
    gocce(((-0.9, 0.5, 5.2), (0.35, 0.5, 5.35), (-1.8, 0.5, 5.5)), 0.65)
    for x, z, r, c in ((-1.95, 0.5, 0.4, "fff6b0"), (2.0, 0.45, 0.35, WHITE)):
        fumo((x, -1.9, z), r, c, 3)
    return view((0, 0, 3.0), 70)


def card_104():
    """Morrubrax della Lavagna: cerchi perfetti. La verifica era di storia."""
    pagina("ffd0e4", y=3.4)
    for r in (0.9, 1.5, 2.1, 2.7):
        linee([[(math.cos(a) * r, math.sin(a) * r - 0.6, 0.04) for a in (i * math.tau / 40 for i in range(41))]], BLUE, 0.05, muto=True)
    yield
    with posed((-0.1, -0.6, 0), (0, 4, 0)):
        s = scara([(tondo(1.05, 1.05, (0, 4.45), 0.03), 1.4, 0.8)], "azzurro", 2, "riso", (0, 4.5, 1.05), gambe=None, open_=0.45, look=(0.3, -1, -0.2), ciglia=-8, dx=(0.55, -0.4, 6.5, "tre", 0.4), sx=(-0.55, -0.4, 6.5, "tre", 0.4), guance=True, piega=0.75, bw=0.4)
        tube("collo", [(0, 0, 3.6, 0.3), (0, 0, 2.7, 0.42)], flat(tinta("azzurro")), per=2)
        # il tutu
        pezzo(raggi(14, 1.45, 1.75, (0, 0), sz=0.3, wob=0.03), "ff85bd", (0, 0, 2.75), t=1.6, R=0.4)
        pezzo(raggi(12, 1.1, 1.35, (0, 0), sz=0.24, wob=0.03), "ffc0dc", (0, -0.35, 2.92), t=1.2, R=0.3)
        # le gambe sono quelle del compasso
        tube("gamba", [(-0.25, 0, 3.0, 0.2), (0, 0, 0.7, 0.15), (0.0, 0, 0.0, 0.02)], flat("8a93a8"), per=3)
        tube("gamba", [(0.3, 0, 3.0, 0.2), (1.55, -0.3, 1.95, 0.17)], flat("8a93a8"), per=2)
        box("morsetto", (0.4, 0.4, 0.4), flat(YELLOW), (1.55, -0.3, 1.95), (0, 45, 0), bevel=0.05)
        matitona((1.95, -0.35, 1.62), (0, -52, 0), 0.4, "rosso", 1.2)
        lathe("perno", [(0, 0), (0.22, 0), (0.22, 0.3), (0, 0.3)], flat(YELLOW), (0, 0, 5.4), seg=18)
    note(((-1.9, -0.8, 5.3, 0.7), (1.75, -0.8, 5.1, 0.6), (-2.0, -0.8, 3.0, 0.5)))
    stelle(((2.0, -0.8, 3.5, 0.18), (-1.5, -0.8, 6.3, 0.16)))
    return view((0, 0, 3.4), 70)


def card_105():
    """Plofoldo dell'Ultima Ora: gli ultimi granelli li spinge lui."""
    aula("ffb89a", cartina=False, finestra_="sole", zoccolo="e88a7a", fila=False)
    orologio((-1.95, 4.2, 6.9), 0.8, 12, 59)
    yield
    for z in (0.55, 5.5):
        box("piatto", (3.5, 1.6, 0.4), flat(WOOD), (0, 0, z), bevel=0.12)
    for x in (-1.6, 1.6):
        tube("colonna", [(x, 0.4, 0.7, 0.13), (x, 0.4, 5.4, 0.13)], flat(GOLD), per=2)
    vetro = liscio([(-1.25, 5.3), (1.25, 5.3), (1.3, 4.4), (0.75, 3.5), (0.28, 3.0), (0.75, 2.5), (1.3, 1.6), (1.25, 0.75), (-1.25, 0.75), (-1.3, 1.6), (-0.75, 2.5), (-0.28, 3.0), (-0.75, 3.5), (-1.3, 4.4)], 4)
    s = scara([(vetro, 1.3, 0.6)], "azzurro", 2, None, (0, 4.45, 1.05), gambe=((-0.8, -0.5, 0), (0.8, -0.5, 0)), scarpe=RED, anca=0.8, spalla=0.5, dx=(2.15, -1.0, 4.4, "aperta", 0.68), sx=(-2.15, -1.0, 4.4, "aperta", 0.68), look=(0.0, -1, -1.0), open_=1, pupil=0.3, motivo=lambda p, n: "ffc95a" if p.z < 1.95 - 0.42 * abs(p.x) + 0.05 * math.sin(p.x * 9) else "c4ecff" if p.z < 3.0 else "ffc95a" if 3.0 <= p.z < 3.55 else "a8e4fa")
    bocca(s, "smorfia", 0, 3.85, 0.3)
    a = s.front(0, 2.7)
    linee([[(0, a.y - 0.03, 3.0 - i * 0.24), (0, a.y - 0.16, 2.88 - i * 0.24)] for i in range(4)], "ffb01e", 0.05, muto=True)
    gocce(((-0.95, -1.0, 5.95), (1.0, -1.0, 6.05)), 0.7)
    zaino((1.95, -1.5, 0), 0.6, "rosso")
    for q in (-1, 1):
        lineette((q * 2.0, -1.0, 5.3), (90 - q * 30, 90 - q * 60), 0.1, 0.4, INK)
    return view((0, 0, 3.2), 69)


def card_106():
    """Taruffo dell'Ultima Ora: ai blocchi di partenza dalle otto e dieci."""
    corridoio("ffe08a", porte=(None, None), attaccapanni=False)
    box("porta", (3.0, 0.2, 6.0), sf("43bf5e"), (1.5, 4.4, 3.0), bevel=0.05)
    box("luce", (1.7, 0.24, 1.9), sf("dff6ff", 1), (1.5, 4.36, 4.4), bevel=0.03)
    campanella((-1.7, 4.0, 8.0), 1.0)
    lineette((-1.7, 3.9, 7.2), (200, 160, 20, -20), 0.95, 1.4, RED)
    for x in (-3.3, -1.1, 1.1, 3.3):
        zitto(tube("corsia", [(x, -8, 0.03, 0.07), (x * 0.9, 4, 0.03, 0.07)], sf("ffffff", 1), per=2, seg=6))
    yield
    with posed((-1.0, -0.2, 0.15), (0, 20, 0)):
        corpo = liscio([(-1.7, 2.0), (-1.5, 3.2), (-0.4, 3.9), (0.8, 3.95), (1.4, 3.2), (1.2, 2.3), (0.3, 1.8), (-0.9, 1.6)], 5)
        s = scara([(corpo, 1.6, 0.9)], "rosso", 2, "smorfia", (0.45, 3.1, 1.05), gambe=None, look=(0.7, -1, 0.1), open_=0.75, tilt=14, ciglia=14, bw=0.45, bz=-0.5)
        with posed((-0.85, 0.35, 3.2), (0, -30, 0)):
            zaino((0, 0, 0), 0.85, "azzurro")
    for p in (((0.1, -0.6, 1.9), (0.0, -1.2, 0.34)), ((1.0, -0.5, 1.9), (1.3, -1.0, 0.34))):
        braccio(p[0], p[1], "tre", PENCIL, 0.12, 0.15)
    tube("gamba", [(-1.2, 0, 2.2, 0.13), (-0.9, -0.7, 1.1, 0.13), (-1.6, -0.5, 0.65, 0.13)], flat(PENCIL))
    tube("gamba", [(-1.35, 0.3, 2.5, 0.13), (-1.7, 0.1, 1.5, 0.13), (-2.2, 0.1, 0.7, 0.13)], flat(PENCIL))
    for x, y, z in ((-1.65, -0.55, 0.55), (-2.2, 0.05, 0.6)):
        ball("scarpa", (x, y, z), (0.26, 0.34, 0.42), flat(YELLOW), (0, -30, 0))
        pezzo([(-0.6, 0), (0.45, 0), (-0.35, 0.75)], BLUE, (x - 0.15, y + 0.05, 0.0), t=0.4)
    gocce(((1.75, -0.9, 4.5), (1.1, -0.9, 4.9)), 0.6)
    amico((1.95, 0.9, 0), 0.8, "lime", "tondo", "oh", (-0.7, -1, 0.3), seed=2)
    return view((-0.1, 0, 3.0), 60)


def card_107():
    """Talabrax dell'Ultima Ora: mancano cinque minuti. Da un po'."""
    aula("d8e4c0", cartina=False, finestra_="sole", zoccolo="a8c890", fila=False)
    orologio((-1.95, 4.2, 7.0), 0.85, 12, 55)
    yield
    banco((0, -0.7, 0), 1.0, w=4.2, h=1.7)
    s = scara([(liscio([(-1.8, 1.8), (-1.7, 3.1), (-1.0, 4.4), (0, 4.8), (1.0, 4.4), (1.7, 3.1), (1.8, 1.8)], 5), 1.7, 1.0)], "grafite", 2, "dritta", (0, 3.35, 1.25), gambe=None, open_=0.4, look=(-0.4, -1, 0.5), bw=0.4, motivo=lambda p, n: "7cc04a" if noise_(p * 0.9) or p.z > 4.35 + 0.15 * math.sin(p.x * 7) else None)
    # l'erba e i fiori
    rng = random.Random(3)
    for i in range(13):
        x = -1.55 + i * 0.26
        z = s.top(x).z
        tube("erba", [(x, 0, z - 0.08, 0.07), (x + rng.uniform(-0.15, 0.15), -0.05, z + rng.uniform(0.3, 0.55), 0.015)], flat("43bf5e"), per=3, seg=8)
    for x, c in ((-1.3, "ff85bd"), (1.35, YELLOW)):
        z = s.top(x).z
        tube("stelo", [(x, -0.1, z, 0.045), (x * 1.15, -0.1, z + 0.75, 0.045)], flat("1f8050"), seg=8)
        pezzo(raggi(6, 0.16, 0.34), c, (x * 1.15, -0.15, z + 0.85), t=0.12, R=0.05)
        ball("cuore", (x * 1.15, -0.25, z + 0.85), 0.11, flat("ff8f2e"))
    # il nido
    for i in range(3):
        tube("nido", [(math.cos(a) * (0.62 + i * 0.05) + 0.1, math.sin(a) * 0.5 - 0.1, 4.85 + i * 0.13 + 0.03 * math.sin(a * 5), 0.11) for a in (j * math.tau / 14 for j in range(15))], flat(("a8642a", "c4803f", "8a5a2a")[i]), per=2, seg=10)
    uccello((0.1, -0.05, 5.6), 0.72, "arancio", look=(-0.3, -1, -0.4))
    # radici sul banco, edera sulle gambe, lumaca
    for q in (-1, 1):
        for d in (0, 0.5):
            tube("radice", [(q * (1.2 + d * 0.5), -0.8, 2.1, 0.15), (q * (1.4 + d), -1.6, 1.85, 0.11), (q * (1.3 + d), -1.95, 1.2, 0.08), (q * (1.55 + d), -1.9, 0.5, 0.03)], flat("8a5a2a"))
    for x, z in ((-1.9, 1.2), (-1.65, 0.75), (1.8, 1.3), (1.5, 0.8), (2.0, 0.6)):
        pezzo(liscio([(0, -0.2), (0.2, 0.05), (0, 0.25), (-0.2, 0.05)], 3), "43bf5e", (x, -2.1, z), (0, x * 30, 0), t=0.06)
    foglio((0.0, -1.7, 1.86), (-65, 0, 6), 0.8, "conti")
    verme([(-0.6, -2.0, 1.95), (-0.35, -2.0, 2.25), (-0.1, -2.0, 1.98), (0.2, -2.05, 2.3)], 0.13, "lime")
    return view((0, 0, 3.15), 60)


def card_108():
    """Burello il Giustificato: lo spazio per la firma era piccolo. L'ha ignorato."""
    pagina("b8f0c8")
    fi = [(-2.9, 5.9), (-2.1, 6.8), (-1.7, 5.7), (-1.2, 6.7), (-0.9, 5.8), (0.0, 6.6), (0.6, 5.9), (1.3, 6.7), (2.0, 6.2), (2.3, 5.2), (1.4, 4.7), (0.3, 5.1), (-1.0, 4.6), (-2.1, 4.9), (-2.5, 4.0), (-1.9, 3.1), (-1.6, 2.0), (-1.9, 1.0), (-1.2, 0.35)]
    linee([[(x * 1.05, 2.6, z + 0.9) if z > 4.3 else (x * 1.0, 1.0 - (4.3 - z) * 0.45, z + 0.35) for x, z in fi]], BLUE, 0.13, muto=True)
    yield
    with posed((0.45, -0.7, 0.15), (0, -14, 0)):
        lungo = liscio([(-0.95, 1.3), (-1.0, 3.2), (-0.9, 4.7), (0, 5.05), (0.9, 4.7), (1.0, 3.2), (0.95, 1.3), (0, 1.1)], 5)
        s = scara([(lungo, 1.6, 0.9)], "blu", 2, "risata", (0, 3.45, 1.1), gambe=None, dx=(1.55, -0.9, 4.3, "aperta"), sx=(-1.6, -0.9, 2.3, "aperta"), look=(-0.5, -1, 0.5), bw=0.52, motivo=lambda p, n: "ffd22a" if 1.95 < p.z < 2.15 else None)
        # il pennino e il cappuccio
        pezzo(liscio([(-0.62, 1.3), (0.62, 1.3), (0.55, 0.75), (0.0, -0.15), (-0.55, 0.75)], 4), GOLD, (0, -0.1, 0), t=0.5, R=0.2)
        linee([[(0, -0.42, 0.85), (0, -0.38, 0.05)]], INK, 0.045, muto=True)
        zitto(pezzo(tondo(0.13), INK, (0, -0.4, 0.92), t=0.04))
        tube("gancio", [(0.75, -0.4, 4.6, 0.09), (1.12, -0.5, 4.5, 0.09), (1.12, -0.5, 3.9, 0.09)], flat(GOLD))
        lathe("cilindro", [(0, 0), (0.95, 0), (0.95, 0.12), (0.58, 0.14), (0.62, 0.95), (0, 0.95)], flat("2c2a68"), (0, 0, 4.9), (0, 6, 0), seg=28)
    pozza(0.45, -1.1, 0.75, BLUE, 3)
    gocce(((-0.6, -1.2, 0.9), (1.5, -1.2, 0.8)), 0.7, BLUE)
    # la riga dove andava messa
    linee([[(1.0 + i * 0.3, -2.2, 0.35), (1.18 + i * 0.3, -2.2, 0.35)] for i in range(4)], INK, 0.04, muto=True)
    scritta((0.75, -2.2, 0.5), "X", 0.36, RED, 0.05)
    return view((0, 0, 3.35), 58)


def quadretti(base="ffffff", riga="6fb0f5", passo=0.32):
    """La pelle a quadretti."""
    return lambda p, n: riga if min(p.x % passo, p.z % passo) < 0.055 else base


def card_109():
    """Patccobrax il Giustificato: nato su un quaderno a quadretti, durante la verifica di matematica."""
    aula("ffc4d0", cartina=False, finestra_="sole", fila=False, zoccolo="e890a8")
    yield
    banco((0, -0.9, 0), 1.15, w=3.8, h=1.0)
    # il quaderno e il guscio di carta strappata
    with posed((0, -1.55, 1.42), (-68, 0, 0)):
        for q in (-1, 1):
            pezzo(quadro(1.95, 1.9, (q * 1.0, 0), 0.02, 0.05), RED, (0, 0.06, 0), t=0.08)
            pezzo(quadro(1.82, 1.75, (q * 0.95, 0), 0.02, 0.05), WHITE, (0, -0.02, 0), t=0.08)
            linee([[(q * 0.95 - 0.8 + i * 0.27, -0.08, -0.8), (q * 0.95 - 0.8 + i * 0.27, -0.08, 0.8)] for i in range(7)] + [[(q * 0.95 - 0.85, -0.08, -0.7 + i * 0.27), (q * 0.95 + 0.85, -0.08, -0.7 + i * 0.27)] for i in range(6)], "8fc0f8", 0.018, muto=True)
    corpo = quadro(2.7, 3.0, (0, 3.35), 0.05, 0.5, 4)
    s = scara([(corpo, 1.5, 0.7, -0.6)], "bianco", ((-0.5, 0.05, 0.48), (0.55, -0.02, 0.42)), "risata", (0, 3.6, 1.2), gambe=None, dx=(2.05, -1.2, 5.2, "aperta", 0.5), sx=(-2.05, -1.2, 5.0, "aperta", 0.5), look=(0.2, -1, 0.4), bw=0.6, motivo=quadretti(), guance=True)
    pezzo(liscio([(x, 0.0 if i % 2 else 0.55) for i, x in enumerate((-1.9, -1.45, -1.0, -0.55, -0.1, 0.35, 0.8, 1.25, 1.7))] + [(1.75, -0.75), (0, -1.0), (-1.75, -0.75)], 2), WHITE, (0.05, -1.75, 2.1), t=0.12)
    # il cappellino del compleanno: un pezzo di pagina
    pezzo(liscio([(-0.75, 0), (0.75, 0.05), (0.35, 0.35), (0.05, 0.75), (-0.4, 0.4)], 2), WHITE, (0.1, -0.7, 4.75), (0, 8, 0), t=0.5, R=0.15)
    # i numeri che lo festeggiano
    for i, (c, x, z, a, col) in enumerate((("7", -1.9, 6.4, -14, RED), ("+", -0.95, 6.9, 0, "43bf5e"), ("3", 0.05, 6.45, 6, BLUE), ("=", 0.95, 6.95, 0, "ff8f2e"), ("9", 1.85, 6.5, 12, "a066f2"))):
        scritta((x, -0.6, z), c, 0.75, col, 0.11, (0, a, 0), muto=False)
    matitona((-1.75, -2.0, 1.55), (0, 74, 0), 0.4, "verde", 2.0)
    foglio((1.65, -2.35, 1.5), (-40, 14, 0), 0.62, "conti", voto="9")
    return view((0, 0, 3.4), 58)


def card_110():
    """Cicruldo della Lavagna: tre firme diverse. Tutte sue."""
    lavagna((("1+1+1=1", 6.9),), muro="c8b8f4", h=3.4, z=5.4)
    yield
    corpo = liscio([(-1.6, 0.5), (-1.7, 1.6), (-1.1, 2.5), (1.1, 2.5), (1.7, 1.6), (1.6, 0.5), (0, 0.3)], 5)
    colli = [[(-0.75, 0, 2.2, 0.36), (-1.35, -0.1, 3.0, 0.32), (-1.55, -0.1, 3.7, 0.34)], [(0, 0, 2.2, 0.38), (0.05, 0, 3.4, 0.34), (0, 0, 4.4, 0.36)], [(0.75, 0, 2.2, 0.36), (1.35, -0.1, 3.0, 0.32), (1.55, -0.1, 3.6, 0.34)]]
    s = scara([(corpo, 1.6, 0.9)], "turchese", None, None, gambe=((-0.9, -0.8, 0), (0.9, -0.8, 0)), scarpe="148890", arti="148890", tubi=colli, motivo=insieme(pois("148890", 0.75, 0.13)))
    teste = ((-1.5, 4.05, 0.72, "ghigno", 0.6, 16, (0.4, -1, -0.8)), (0.0, 5.0, 0.85, "risata", 0.95, 0, (0, -1, -0.7)), (1.5, 3.95, 0.72, "lingua", 0.5, -16, (-0.4, -1, -0.8)))
    for i, (x, z, r, u, ap, ti, lo) in enumerate(teste):
        with posed((x, -0.25, z), (0, x * 5, 0)):
            t = scara([(tondo(r, r * 0.88, (0, 0), 0.04, seed=i + 2), 1.0, 0.6)], "turchese", 2, u, (0, 0.12, 0.78), gambe=None, open_=ap, tilt=ti, look=lo, bw=0.36, capelli=(2, None, 4)[i])
            if i == 0:
                linee([[(q * 0.27 + math.cos(a) * 0.3, -0.92, 0.12 + math.sin(a) * 0.3) for a in (j * math.tau / 16 for j in range(17))] for q in (-1, 1)], INK, 0.045, muto=True)
            if i == 1:
                lathe("cilindro", [(0, 0), (0.75, 0), (0.75, 0.1), (0.45, 0.12), (0.48, 0.75), (0, 0.75)], flat(RED), (0.05, 0, 0.68), (0, 6, 0), seg=26)
    # la giustificazione gigante e le tre penne
    with posed((0, -1.75, 1.25), (-14, 0, 0)):
        pezzo(quadro(3.3, 2.0, storto=0.03, tondi=0.05), WHITE, t=0.08)
        linee([[(-1.4, -0.07, z), (1.4, -0.07, z)] for z in (0.75, 0.55)], "c4d2f0", 0.025, muto=True)
        linee([[(-1.35 + i * 0.12, -0.08, 0.05 + (0.2 if i % 2 else -0.08)) for i in range(7)]], BLUE, 0.05, muto=True)
        linee([[(-0.35 + 0.35 * math.cos(a) * (1 - a / 30) + a * 0.045, -0.08, -0.45 + 0.24 * math.sin(a)) for a in (i * 0.6 for i in range(26))]], RED, 0.05, muto=True)
        linee([[(0.75, -0.08, 0.2), (0.95, -0.08, -0.15), (1.15, -0.08, 0.25), (1.05, -0.08, -0.25), (1.45, -0.08, 0.0)], [(0.7, -0.08, -0.3), (1.45, -0.08, -0.25)]], "43bf5e", 0.05, muto=True)
    for a, p, c, r in (((-1.5, -0.4, 1.7), (-1.75, -2.1, 1.75), BLUE, -20), ((0.35, -0.8, 2.3), (0.45, -2.0, 1.55), RED, 12), ((1.5, -0.4, 1.7), (1.9, -2.1, 1.75), "43bf5e", 24)):
        braccio(a, p, "presa", "148890", 0.1)
        penna((p[0] + r * 0.004, p[1] - 0.15, p[2] + 0.15), (0, r, 0), 0.42, c)
    return view((0, 0, 3.2), 63)


def card_111():
    """Brongnac il Copione: l'aeroplanino del 1999. Leggenda."""
    presidenza("f0b86a", "d88a6a", coppe=False)
    # la foto ricordo: la maestra e il bersaglio
    box("cornice", (3.4, 0.2, 2.9), sf(GOLD), (-1.4, 4.35, 6.6), bevel=0.08)
    box("foto", (2.9, 0.24, 2.4), sf("fff6dc", 1), (-1.4, 4.3, 6.6), bevel=0.01)
    pezzo(gira(nuvola_pts(4, 9, 0.75), (0, 0.0), 0.72), "c4803f", (-1.6, 4.12, 6.75), t=0.05, mat=sf("d89a5a"))
    pezzo(tondo(0.52, 0.58, wob=0.03), "ffd8b0", (-1.6, 4.05, 6.5), t=0.05, mat=sf("ffe0c0"))
    linee([[(-1.8, 3.95, 6.65), (-1.72, 3.95, 6.55)], [(-1.8, 3.95, 6.55), (-1.72, 3.95, 6.65)], [(-1.46, 3.95, 6.65), (-1.38, 3.95, 6.55)], [(-1.46, 3.95, 6.55), (-1.38, 3.95, 6.65)], [(-1.75, 3.95, 6.2), (-1.6, 3.95, 6.28), (-1.42, 3.95, 6.2)]], INK, 0.03, muto=True)
    aereo((-0.75, 3.9, 7.2), (0, 155, 0), 0.62)
    yield
    # il podio
    lathe("podio", [(0, 0), (2.0, 0), (2.0, 0.55), (1.7, 0.6), (1.7, 1.15), (0, 1.15)], flat(WHITE), (0.1, 0, 0), seg=40)
    pezzo(quadro(1.9, 0.62, tondi=0.08), GOLD, (0.1, -1.8, 0.6), t=0.12)
    scritta((0.1, -1.95, 0.6), "1999", 0.48, INK, 0.055)
    with posed((0.1, -0.1, 1.05)):
        s = scara([(liscio([(-1.15, 0.7), (-1.4, 1.9), (-1.05, 3.1), (0, 3.45), (1.05, 3.1), (1.4, 1.9), (1.15, 0.7), (0, 0.5)], 5), 1.5, 0.9)], "rosso", 2, "ghigno", (0, 2.4, 1.1), gambe="piedi", scarpe=INK, dx=(1.75, -0.9, 3.2, "aperta"), sx=(-1.45, -0.9, 1.1, "presa"), open_=0.6, look=(0.5, -1, 0.3), bw=0.5, motivo=sotto(1.0, "3f78f5", 0.04))
        # medaglie
        for x, z, c in ((-0.6, 0.95, GOLD), (-0.15, 0.85, "c9cfe0"), (0.3, 0.92, GOLD)):
            a = s.front(x, z, 0.05)
            pezzo([(-0.13, 0.35), (0.13, 0.35), (0.06, 0), (-0.06, 0)], BLUE, a, t=0.05)
            pezzo(tondo(0.17, wob=0.02), c, (a.x, a.y - 0.05, a.z - 0.1), t=0.08)
        aereo((0.05, -0.15, 3.85), (0, -14, 0), 1.35)
    # i fan
    for x, c, f in ((-1.95, "azzurro", "tondo"), (2.05, "lime", "quadro")):
        amico((x, -1.7, 0), 0.8, c, f, "risata", (-x * 0.35, -0.7, 1), su=True, seed=5)
    stelle(((2.1, -0.6, 5.4, 0.25), (1.7, -0.6, 6.3, 0.18), (-2.2, -0.6, 3.3, 0.18)))
    return view((0.05, 0, 3.3), 58)


def card_112():
    """Spetobrax Senza Compiti: sa tutte le risposte. Solo nell'intervallo."""
    cortile("a8e4ff", albero=True)
    yield
    with posed((-0.15, 0.1, 0)):
        # la lampadina che ha in testa e la testa
        bulbo = liscio([(-0.7, 2.2), (-1.0, 3.0), (-1.7, 3.9), (-1.6, 5.2), (0, 6.0), (1.6, 5.2), (1.7, 3.9), (1.0, 3.0), (0.7, 2.2)], 5)
        s = scara([(bulbo, 1.8, 1.1)], "giallo", 2, "risata", (0, 4.25, 1.25), gambe=((-0.55, -0.4, 0), (0.55, -0.4, 0)), scarpe=RED, dx=(1.95, -1.0, 3.0, "punta", 0.18), sx=(-1.9, -1.0, 2.9, "aperta", 0.18), look=(0.3, -1, 0.7), bw=0.6, anca=0.35, open_=1, motivo=lambda p, n: "fff3a8" if p.z > 3.0 and p.x < -0.6 and p.z > 4.6 else None)
        for i in range(3):
            lathe("filetto", [(0, 0), (0.82 - i * 0.08, 0), (0.86 - i * 0.08, 0.14), (0.82 - i * 0.08, 0.28), (0, 0.28)], flat("9aa3b8"), (0, 0, 2.05 - i * 0.3), seg=28)
        lineette((0, -0.2, 4.4), (18, 42, 66, 90, 114, 138, 162), 2.0, 2.35, "ffb01e", r=0.08)
    # le risposte, tutte giuste
    for x, z, c, w, a in ((-1.7, 6.75, "7x8=56", 1.75, -6), (1.6, 6.85, "9x9=81", 1.75, 6), (1.75, 2.2, "2+2=4", 1.4, 5)):
        t = empty((x, -0.9, z), (0, a, 0), 0.95)
        pezzo(gira(nuvola_pts(int(z), 11, 0.55), s=(w * 0.72, 0.62)), WHITE, t=0.12, parent=t)
        scritta((0, -0.05, 0), c, 0.38, BLUE, 0.04, parent=t, passo=0.72)
    # e nessuno che ascolta
    pallone((-1.75, -1.7, 1.75), 0.36)
    amico((-1.75, -1.6, 0), 0.8, "rosa", "tondo", "risata", (0.0, -0.5, 1), su=True, seed=3, capelli=3)
    amico((0.75, -2.0, 0), 0.72, "verde", "quadro", "lingua", (-1, -0.6, 0.6), su=True, seed=3)
    campanella((2.15, 0.3, 5.6), 0.62, (0, 16, 0))
    return view((0, 0, 3.4), 61)


def card_113():
    """Tanedorso il Rimandato: ha copiato dal vicino. Il vicino era una finestra."""
    stanza("ffe2a0", "f0bf88", ("9ad8b0", 1.4))
    x0, z0 = 1.15, 5.15
    box("telaio", (3.3, 0.2, 4.0), sf("ffffff"), (x0, 4.45, z0), bevel=0.05)
    box("vetro", (2.9, 0.24, 3.6), sf("8fd6fb", 1), (x0, 4.4, z0), bevel=0.01)
    box("prato", (2.9, 0.26, 0.9), sf("8fd65a"), (x0, 4.38, z0 - 1.35), bevel=0.01)
    zitto(ball("sole", (x0 + 0.8, 4.2, z0 + 1.1), (0.42, 0.06, 0.42), flat("ffc81e", glow=1)))
    lineette((x0 + 0.8, 4.15, z0 + 1.1), range(0, 360, 45), 0.52, 0.72, "ffb01e")
    box("tronco", (0.24, 0.1, 1.0), sf(WOOD), (x0 - 0.7, 4.2, z0 - 0.75), bevel=0.02)
    pezzo(gira(nuvola_pts(3), (0, 0), 0.72), "43bf5e", (x0 - 0.7, 4.15, z0 + 0.1), t=0.06, mat=sf("6fce6a"))
    box("croce", (0.12, 0.3, 3.7), sf("ffffff"), (x0, 4.3, z0), bevel=0.02)
    box("croce", (3.0, 0.3, 0.12), sf("ffffff"), (x0, 4.3, z0), bevel=0.02)
    for q in (-1, 1):
        pezzo(liscio([(-0.5, 2.3), (0, 2.3), (0.5, 2.3), (0.45, 1.0), (0.22, 0), (0.45, -1.0), (0.5, -2.2), (0, -2.1), (-0.5, -2.2), (-0.45, -1.0), (-0.22, 0), (-0.45, 1.0)], 3), "ff9a5a", (x0 + q * 1.95, 4.0, z0), t=0.2, mat=sf("ff9a5a"))
    yield
    banco((-0.2, -0.9, 0), 1.0, w=3.9, h=1.35)
    with posed((-1.15, 0.0, 0), (0, 13, 0)):
        s = scara([(liscio([(-1.15, 1.2), (-1.3, 2.6), (-0.95, 4.0), (0.1, 4.6), (1.1, 3.9), (1.25, 2.5), (1.1, 1.2)], 5), 1.6, 0.9)], "azzurro", 2, "lingua", (0.15, 3.2, 1.15), gambe=None, look=(1.0, -0.75, 0.75), bw=0.42, capelli=3, open_=1)
    braccio((0.15, -0.4, 2.2), (0.6, -2.1, 1.55), "presa")
    braccio((-2.0, -0.4, 2.1), (-1.6, -1.7, 1.75), "aperta")
    # il compito: tale e quale al vicino
    with posed((1.2, -1.95, 1.75), (-22, 8, 0), 0.95):
        pezzo(quadro(1.9, 1.75, storto=0.02, tondi=0.04), WHITE, t=0.07)
        linee([[(-0.7, -0.08, -0.65), (0.7, -0.08, -0.65), (0.7, -0.08, 0.7), (-0.7, -0.08, 0.7), (-0.7, -0.08, -0.65)][i:i + 2] for i in range(4)] + [[(0, -0.08, -0.65), (0, -0.08, 0.7)], [(-0.7, -0.08, 0.03), (0.7, -0.08, 0.03)]], BLUE, 0.04, muto=True)
        pezzo(tondo(0.17), YELLOW, (0.36, -0.08, 0.38), t=0.04)
        linee([[(-0.35, -0.08, -0.6), (-0.35, -0.08, -0.15)]], WOOD, 0.05, muto=True)
        pezzo(tondo(0.24, wob=0.12), "43bf5e", (-0.35, -0.1, 0.05), t=0.04)
        linee([[(-0.65, -0.08, -0.55), (-0.3, -0.08, -0.5), (0.1, -0.08, -0.57), (0.65, -0.08, -0.5)]], "43bf5e", 0.05, muto=True)
    matitona((0.62, -2.4, 1.6), (0, -34, 0), 0.34, "rosso", 1.4)
    scritta((1.75, -1.9, 3.15), "0", 0.75, RED, 0.09, (0, 10, 0))
    uccello((-1.95, 0.3, 5.7), 0.6, "rosa", ali="su", look=(1, -1, -0.6))
    return view((0, 0, 3.1), 59)


def card_114():
    """Zumccozilla della Ricreazione: matita spezzata da settembre. Per principio."""
    cortile("ffc89a", "a8d86a", albero=False)
    lineette((0, 8, 6.0), range(0, 181, 18), 4.0, 9.0, "ffe6b0", r=0.22)
    yield
    # il mucchio di matite spezzate
    rng = random.Random(9)
    cc = ("giallo", "rosso", "azzurro", "verde", "arancio", "rosa")
    for i in range(17):
        x = -2.1 + (i % 9) * 0.52 + rng.uniform(-0.1, 0.1)
        z = 0.42 if i < 9 else 0.9
        x = x if i < 9 else -1.5 + (i - 9) * 0.42
        matitona((x, -0.9 + rng.uniform(-0.5, 0.4), z), (rng.uniform(-10, 10), rng.uniform(65, 115), rng.uniform(-30, 30)), 0.5, cc[i % 6], 1.3, rotta=i % 2 == 0)
    corpo = liscio([(-1.6, 1.1), (-1.85, 2.5), (-1.35, 3.6), (-1.15, 4.9), (0, 5.4), (1.15, 4.9), (1.35, 3.6), (1.85, 2.5), (1.6, 1.1), (0, 0.8)], 5)
    s = scara([(corpo, 1.9, 1.1)], "verde", 2, None, (0, 4.4, 1.15), gambe=((-0.95, -1.4, 0.95), (0.95, -1.4, 0.95)), scarpe="1f8050", arti="1f8050", anca=1.2, r=0.17, dx=(1.75, -1.2, 5.1, "presa", 0.55), sx=(-1.75, -1.2, 5.1, "presa", 0.55), open_=0.6, tilt=16, ciglia=16, look=(0, -1, -0.1), motivo=insieme(pancia("e8f8a8", 0, 2.3, 0.95, 1.1)))
    bocca(s, "zanne", 0, 3.55, 0.7)
    for x in (-0.7, 0, 0.7):
        pezzo([(-0.28, 0), (0.28, 0), (0, 0.7)], "ff8f2e", (x, 0.1, s.top(x).z - 0.12), (0, x * 28, 0), t=0.25)
    # le due meta
    matitona((-1.8, -1.45, 5.0), (180, 14, 0), 0.8, "giallo", 1.7, rotta=True)
    matitona((1.72, -1.45, 5.05), (0, 14, 0), 0.8, "giallo", 1.2, rotta=True)
    lineette((0, -1.0, 6.3), (35, 65, 90, 115, 145), 0.55, 1.0, RED)
    # il cartello della protesta
    for x, c, f in ((-1.95, "rosa", "goccia"), (2.0, "azzurro", "tondo")):
        amico((x, -2.0, 0), 0.72, c, f, "risata", (-x * 0.3, -0.7, 1), su=True, seed=2)
    return view((0, 0, 3.35), 57)


def card_115():
    """Gnombabrax della Ricreazione: ha girato il mappamondo. L'Australia e in Norvegia."""
    aula("c4b8f8", cartina=False, finestra_=None, fila=False, zoccolo="9a86e0")
    yield
    tube("arco", [(math.cos(math.radians(a)) * 2.15 - 0.05, 0, 2.75 + math.sin(math.radians(a)) * 2.15, 0.12) for a in range(-100, 91, 10)], flat(GOLD))
    lathe("base", [(0, 0), (1.2, 0), (1.1, 0.25), (0.25, 0.4), (0.2, 0.7), (0, 0.7)], flat("a8642a"), (-0.1, 0, 0), seg=30)
    mappamondo((-0.05, 0, 2.75), 1.9, (0, 18, 0), base=False, giro=60)
    # le righe del giro
    for z, w in ((3.6, 1.75), (2.8, 2.1), (1.9, 1.85)):
        linee([[(math.cos(math.radians(a)) * w * 1.08, math.sin(math.radians(a)) * w * 1.08, z) for a in range(205, 320, 12)]], WHITE, 0.055, muto=True)
    # aggrappato in cima
    with posed((0.0, -0.25, 4.55), (0, -20, 0), 0.92):
        scara([(tondo(1.05, 0.95, (0, 0.95), 0.05, 9, 4), 1.3, 0.8)], "arancio", 2, "risata", (0, 1.1, 1.05), gambe=((-1.9, 0.2, 0.55), (-1.75, 0.0, 1.35)), scarpe=BLUE, dx=(0.95, -0.9, -0.1, "presa"), sx=(-0.55, -1.0, -0.15, "presa"), look=(0.6, -1, -0.6), bw=0.5, capelli=5)
    # i continenti che partono
    for i, (x, z, r, a) in enumerate(((-2.0, 3.9, 0.42, 20), (2.1, 5.3, 0.5, -30), (-2.05, 1.3, 0.38, 70))):
        pezzo(raggi(8, r * 0.7, r, wob=0.22, seed=i + 5), "6fce4a", (x, -1.3, z), (0, a, 0), t=0.14)
        lineette((x, -1.3, z), (180 - a, 200 - a) if x > 0 else (-10, 15), r + 0.1, r + 0.4, INK)
    # l'Australia, col canguro e la sciarpa
    with posed((1.45, -1.9, 0.75)):
        pezzo(liscio([(-1.0, 0.1), (-0.6, 0.45), (0, 0.3), (0.3, 0.5), (0.9, 0.1), (0.8, -0.4), (0.2, -0.3), (-0.5, -0.45)], 4), "ffb84a", (0, 0, -0.25), t=0.3, R=0.1)
        s = scara([(liscio([(-0.45, 0.1), (-0.55, 0.75), (-0.15, 1.3), (-0.3, 1.75), (-0.2, 2.4), (0.0, 1.95), (0.12, 2.4), (0.25, 1.9), (0.65, 1.65), (0.6, 1.4), (0.2, 1.25), (0.35, 0.6), (0.3, 0.1)], 4), 0.6, 0.35)], "marrone", ((0.0, 0, 0.17), (0.33, 0.02, 0.17)), None, (0.03, 1.72, 1.0), gambe=((-0.2, -0.5, 0.05), (0.3, -0.5, 0.05)), scarpe="8a4e2a", arti="8a4e2a", tubi=[[(-0.4, 0.1, 0.4, 0.16), (-0.85, 0.1, 0.2, 0.12), (-1.0, 0, 0.6, 0.05)]], look=(-0.5, -1, 0.6))
        tube("sciarpa", [(-0.25, -0.1, 1.3, 0.13), (0.05, -0.42, 1.25, 0.14), (0.35, -0.1, 1.32, 0.13)], flat(RED))
        tube("sciarpa", [(0.0, -0.42, 1.25, 0.12), (-0.1, -0.5, 0.75, 0.12)], flat(RED), per=2)
    for x, z in ((0.55, 2.9), (2.2, 3.4), (2.3, 1.9), (0.5, 1.7)):
        linee([[(x + math.cos(a) * 0.15, -2.2, z + math.sin(a) * 0.15), (x - math.cos(a) * 0.15, -2.2, z - math.sin(a) * 0.15)] for a in (0, 1.05, 2.1)], WHITE, 0.035, muto=True)
    return view((0, 0, 3.3), 63)


def card_116():
    """Trufopone della Ricreazione: una mela alla maestra. Mangiata durante la lezione."""
    lavagna((("1-1=0", 6.6),), muro="ffc8a0")
    yield
    with posed((0, 0.1, 0.2)):
        corpo = liscio([(-1.35, 1.4), (-1.75, 2.5), (-1.4, 3.7), (-1.35, 4.7), (-0.6, 5.35), (0.6, 5.35), (1.35, 4.7), (1.4, 3.7), (1.75, 2.5), (1.35, 1.4)], 5)
        s = scara([(corpo, 1.8, 1.1)], "viola", 2, None, (0, 4.65, 1.15), gambe=None, open_=0.45, look=(0.7, -1, 0.0), guance=True, sx=(-1.75, -1.5, 2.6, "aperta"), dx=(1.75, -1.5, 3.2, "presa"), capelli=2, motivo=sotto(1.9, "6a34b8", 0.05))
        # la bocca piena
        ball("guancione", (0.62, -0.85, 3.95), (0.55, 0.45, 0.48), flat("a066f2"))
        ball("guancione", (-0.62, -0.85, 3.95), (0.5, 0.42, 0.44), flat("a066f2"))
        linee([[(-0.32, -1.15, 3.72), (-0.1, -1.2, 3.82), (0.1, -1.2, 3.72), (0.32, -1.15, 3.82)]], INK, 0.07)
        # il tovagliolo
        pezzo(liscio([(-0.95, 0.35), (0, 0.15), (0.95, 0.35), (0.7, -0.5), (0, -1.2), (-0.7, -0.5)], 4), WHITE, (0, -1.05, 3.05), t=0.12, R=0.05)
        for x, z in ((-0.35, 2.75), (0.3, 2.9), (0.0, 2.4), (-0.05, 3.0)):
            pezzo(raggi(6, 0.06, 0.11, wob=0.2), "b2e03c", (x, -1.16, z), t=0.03)
    banco((0, -1.4, 0), 1.15, "c4803f", w=4.0, h=1.05)
    # il torsolo gigante
    with posed((1.75, -1.95, 3.35), (0, 10, 0), 1.0):
        pezzo(liscio([(-0.5, 0.75), (0, 0.6), (0.5, 0.75), (0.45, 0.45), (0.2, 0.2), (0.18, -0.2), (0.42, -0.5), (0.2, -0.75), (-0.2, -0.75), (-0.42, -0.5), (-0.18, -0.2), (-0.2, 0.2), (-0.45, 0.45)], 4), "fff0b8", t=0.45, R=0.2)
        for z in (0.68, -0.68):
            pezzo(liscio([(-0.5, 0.1), (0, -0.05 if z > 0 else 0.08), (0.5, 0.1), (0.4, -0.12), (0, -0.18), (-0.4, -0.12)], 4), RED, (0, -0.05, z), t=0.5, R=0.12)
        tube("picciolo", [(0, 0, 0.65, 0.06), (0.1, 0, 1.1, 0.06)], flat("8a5a2a"))
        pezzo(liscio([(0, 0), (0.3, 0.2), (0.6, 0.1), (0.3, -0.08)], 4), "43bf5e", (0.08, -0.05, 0.95), t=0.08)
        for q in (-1, 1):
            pezzo(liscio([(0, 0.12), (0.06, -0.05), (0, -0.12), (-0.06, -0.05)], 3), "8a4e2a", (q * 0.08, -0.26, 0.05), t=0.05)
    # il piatto, le briciole, e il verme sfrattato
    lathe("piatto", [(0, 0), (0.6, 0), (0.95, 0.15), (0.9, 0.2), (0.55, 0.08), (0, 0.08)], flat(WHITE), (-0.3, -2.0, 1.3), seg=30)
    for x in (-0.6, -0.35, -0.05, 0.1):
        pezzo(raggi(6, 0.07, 0.13, wob=0.2, seed=int(x * 10) + 20), (RED, "fff0b8")[int(x * 10) % 2], (x, -2.3, 1.55), t=0.1)
    verme([(-1.9, -2.1, 1.5), (-1.65, -2.1, 1.85), (-1.4, -2.1, 1.5), (-1.25, -2.15, 1.75), (-1.2, -2.2, 2.2)], 0.17, "lime", (0.6, -1, 0.7), "muso")
    pezzo(quadro(0.5, 0.32, tondi=0.05), "8a4e2a", (-1.95, -2.4, 1.62), t=0.2)
    return view((0, 0, 3.3), 58)


def card_117():
    """Gruccodorso della Lavagna: interrogato, ha risposto con uno scarabocchio. Sette."""
    lavagna((), muro="ffd98a", w=7.4, h=4.8, z=5.2, gessi=False)
    for i, (x, z, r, c) in enumerate(((-1.6, 6.9, 0.85, "ffffff"), (0.4, 7.4, 0.7, "ff9ac0"), (2.2, 6.6, 0.8, "a8e8ff"))):
        ghirigoro((x, 4.1, z), r, 4, c, i, 0.055, 0.8)
    yield
    # lui: un gomitolo di gesso che fa l'inchino
    with posed((-0.25, -0.2, 0.15)):
        s = scara([(tondo(1.45, 1.35, (0, 2.9), 0.07, 10, 5), 1.7, 1.0)], "fucsia", ((-0.5, 0.05, 0.5), (0.5, -0.02, 0.44)), "risata", (0, 3.1, 1.2), gambe="x", scarpe=YELLOW, dx=(1.75, -1.0, 4.3, "presa"), sx=(-1.8, -1.0, 2.1, "aperta"), look=(0.4, -1, 0.4), bw=0.6)
        for i, (r, c) in enumerate(((1.62, "f552b8"), (1.72, "ff8f2e"), (1.55, "ffd22a"))):
            linee([[(math.cos(a) * r * (1 + 0.07 * math.sin(a * 3 + i)), 0.1 + 0.5 * math.sin(a * 2 + i * 2) * 0.4, 2.9 + math.sin(a) * r * 0.95 * (1 + 0.06 * math.cos(a * 4 + i * 2))) for a in (j * math.tau / 30 for j in range(31))]], c, 0.085, muto=True)
        linee([[(0.3, 0, 4.4), (0.6, 0, 5.0), (0.0, 0, 5.3), (-0.5, 0, 4.9), (-0.1, 0, 4.7), (0.4, 0, 5.4), (0.9, 0, 5.8)]], "f552b8", 0.1, glow=0)
    tube("gesso", [(1.35, -1.4, 4.35, 0.12), (1.65, -1.4, 5.15, 0.12)], flat(WHITE), per=2)
    # il voto, con la coccarda
    with posed((1.75, -1.6, 1.75), (0, 8, 0)):
        for q in (-1, 1):
            pezzo([(-0.22, 0), (0.22, 0), (0.25, -1.25), (0, -1.0), (-0.25, -1.25)], BLUE, (q * 0.28, 0.08, -0.4), (0, -q * 14, 0), t=0.06)
        pezzo(raggi(14, 0.78, 0.92, wob=0.02), YELLOW, t=0.14)
        pezzo(tondo(0.62, wob=0.02), WHITE, (0, -0.1, 0), t=0.06)
        scritta((0, -0.18, 0), "7", 0.85, RED, 0.1)
    # applausi e fiori
    for x, c, f in ((-1.85, "azzurro", "triangolo"), (-0.75, "lime", "tondo")):
        amico((x, -2.2, -0.05), 0.72, c, f, "risata", (0.3, -0.6, 1), su=True, seed=6)
    for x, z, a in ((-2.0, 4.8, 30), (0.2, 6.3, -20), (2.2, 3.4, -40)):
        t = empty((x, -1.2, z), (0, a, 0), 0.9)
        tube("stelo", [(0, 0, 0, 0.04), (0.03, 0, -0.7, 0.04)], flat("43bf5e"), per=2, seg=8).parent = t
        pezzo(raggi(6, 0.14, 0.3), ("ff85bd", RED, "ff8f2e")[int(z) % 3], t=0.12, parent=t)
        ball("cuore", (0, -0.1, 0), 0.1, flat(YELLOW)).parent = t
    return view((0, 0, 3.3), 63)


def card_118():
    """Sgrabipone il Giustificato: il cappello era un compito in classe. Con un bel quattro."""
    gita("sole", strada="b8d884", bus=False)
    for x, h in ((-3.0, 1.6), (0.4, 1.0), (3.4, 1.9)):
        ball("collina", (x, 9, 0), (2.8, 1, h), sf("9ddb6a"))
    yield
    # il cavallo a dondolo: una matita con la testa
    with posed((0.05, 0, 0), (0, -6, 0)):
        for y in (-0.75, 0.45):
            tube("dondolo", [(-2.1, y, 0.75, 0.13), (-1.2, y, 0.25, 0.13), (0, y, 0.1, 0.13), (1.2, y, 0.25, 0.13), (2.1, y, 0.75, 0.13)], flat(RED))
        cavallo = liscio([(-1.6, 1.4), (-1.7, 2.2), (-0.6, 2.4), (0.5, 2.25), (1.05, 3.2), (1.0, 4.0), (1.25, 4.45), (1.45, 4.0), (2.15, 3.55), (2.25, 3.05), (1.75, 2.95), (1.65, 2.2), (1.2, 1.35), (0, 1.2)], 5)
        c = scara([(cavallo, 1.0, 0.55)], "panna", ((0, 0, 0.27),), None, (1.5, 3.65, 1.0), gambe=None, look=(0.4, -1, -0.3), open_=0.8, tubi=[[(q * 1.15, y, 1.7, 0.27), (q * 1.3, y, 0.35, 0.22)] for q in (-1, 1) for y in (-0.35, 0.25)], motivo=pois("c4803f", 0.9, 0.2))
        linee([[(1.65, -0.55, 3.15), (1.95, -0.52, 3.12), (2.1, -0.5, 3.25)]], INK, 0.05)
        pezzo(liscio([(0.95, 4.4), (0.55, 3.9), (0.75, 3.6), (0.3, 3.2), (0.55, 2.8), (0.15, 2.4), (0.75, 2.5), (1.1, 3.3), (1.15, 4.2)], 3), "c4803f", (0.05, 0.05, 0), t=0.5, R=0.15)
        tube("coda", [(-1.6, 0, 2.0, 0.12), (-2.1, 0, 2.2, 0.2), (-2.3, 0, 1.4, 0.05)], flat("c4803f"))
        linee([[(1.9, -0.55, 3.35), (1.1, -0.75, 2.95), (0.35, -1.0, 3.2)]], RED, 0.05)
        with posed((-0.45, -0.2, 1.75)):
            s = scara([(liscio([(-1.0, 0.5), (-1.15, 1.6), (-0.9, 2.8), (0, 3.15), (0.9, 2.8), (1.15, 1.6), (1.0, 0.5)], 5), 1.4, 0.8)], "blu", 2, "ghigno", (0, 2.15, 1.05), gambe=((-0.2, -1.0, -0.75), (0.7, -1.0, -0.6)), scarpe=INK, dx=(0.85, -0.95, 1.4, "presa"), sx=(-1.55, -0.8, 3.0, "presa"), look=(0.7, -1, 0.1), open_=0.7, tilt=10, ciglia=12, bw=0.42)
            linee([[(-0.85, -0.55, 1.35), (0, -0.85, 0.95), (0.85, -0.6, 0.55)]], RED, 0.12, glow=0)
            for q in (-1, 1):
                pezzo(raggi(8, 0.24, 0.36), GOLD, (q * 1.0, -0.45, 1.6), t=0.16)
            # il cappello, con tutto il compito ancora sopra
            t = empty((0, -0.35, 2.85), (0, -5, 0), 1.0)
            pezzo([(-1.5, 0.0), (0, 1.6), (1.5, 0.0)], WHITE, t=0.55, parent=t)
            pezzo([(-1.6, -0.12), (1.6, -0.12), (1.45, 0.38), (-1.45, 0.38)], "e8eefb", (0, -0.3, 0), t=0.1, parent=t)
            linee([[(-1.2 + i * 0.13, -0.4, 0.13 + (0.05 if i % 2 else -0.05)) for i in range(19)]], BLUE, 0.03, t, True)
            scritta((0, -0.42, 0.82), "4", 0.95, RED, 0.1, parent=t)
    matitona((-2.0, -1.2, 5.9), (180, -8, 0), 0.62, "giallo", 2.4)
    for x, z, r in ((-2.0, 0.3, 0.4), (-1.5, 0.05, 0.3)):
        fumo((x, -1.5, z), r, WHITE, 4)
    return view((0, 0, 3.45), 57)


def card_119():
    """Pattopone il Giustificato: mai interrogato. Il dito, quando arriva a lui, gira."""
    aula("a8d8c8", cartina=False, finestra_="sole", zoccolo="6ab8a0", fila=False)
    yield
    # il banco piu lontano del mondo
    banco((-0.35, -0.6, 0), 1.0, w=3.7, h=1.5)
    with posed((-0.55, 0.1, 0), (0, -9, 0)):
        s = scara([(liscio([(-1.2, 1.3), (-1.4, 2.4), (-1.05, 3.7), (0, 4.15), (1.05, 3.7), (1.4, 2.4), (1.2, 1.3)], 5), 1.6, 0.95)], "arancio", None, "riso", (0, 3.0, 1.1), gambe=None, bw=0.45, bz=-0.55, capelli=4, motivo=righe("ffd22a", 0.75, 0.25))
        y = s.front(0.45, 3.15).y - 0.12
        for q in (-1, 1):
            pezzo(liscio([(-0.48, 0.24), (0.48, 0.24), (0.4, -0.2), (0, -0.34), (-0.4, -0.2)], 4), INK, (q * 0.52, y, 3.15), t=0.12)
            linee([[(q * 0.52 + 0.18, y - 0.1, 3.3), (q * 0.52 - 0.02, y - 0.1, 3.06)]], WHITE, 0.045, muto=True)
        linee([[(-0.2, y, 3.3), (0.2, y, 3.3)], [(-1.0, y + 0.1, 3.32), (-1.25, y + 0.7, 3.4)], [(1.0, y + 0.1, 3.32), (1.25, y + 0.7, 3.4)]], INK, 0.07)
        # le mani dietro la nuca
        for q in (-1, 1):
            tube("braccio", [(q * 1.2, 0, 2.3, 0.1), (q * 1.95, 0.0, 3.2, 0.1), (q * 0.9, 0.35, 3.8, 0.1)], flat(PENCIL))
    # i piedi sul banco
    for x, r in ((0.35, 10), (1.0, 18)):
        tube("gamba", [(x - 0.7, -0.6, 1.9, 0.13), (x - 0.1, -1.3, 2.15, 0.13), (x, -1.7, 1.85, 0.13)], flat(PENCIL))
        ball("suola", (x + 0.05, -1.95, 2.1), (0.3, 0.17, 0.45), flat(RED), (-14, r, 0))
        zitto(pezzo(tondo(0.16, 0.2), WHITE, (x + 0.05, -2.14, 2.2), (0, r, 0), t=0.03))
    # l'aureola
    zitto(tube("aureola", [(-0.75 + math.cos(a) * 0.85, 0.1 + math.sin(a) * 0.5, 5.0 + math.sin(a) * 0.12, 0.09) for a in (i * math.tau / 24 for i in range(25))], flat("ffd22a", glow=1), per=2))
    # il dito che ci ripensa
    tube("dito", [(2.9, -0.6, 6.7, 0.42), (1.9, -0.7, 6.6, 0.4), (1.0, -0.8, 6.15, 0.38), (0.75, -0.9, 5.5, 0.36), (1.2, -1.0, 4.95, 0.35), (1.85, -1.05, 4.6, 0.33), (2.05, -1.1, 3.9, 0.3)], flat("ffcfa0"), seg=24)
    pezzo(tondo(0.2, 0.26, wob=0.02), "ffe8dc", (2.05, -1.42, 3.95), t=0.06)
    lathe("polsino", [(0, 0), (0.62, 0), (0.62, 0.7), (0, 0.7)], flat(BLUE), (2.35, -0.6, 6.68), (0, 84, 0), seg=26)
    amico((1.7, -1.6, 0), 0.92, "rosa", "quadro", "urlo", (0, -0.6, 1), su=True, seed=4, capelli=3)
    # il cocktail di succo
    lathe("bicchiere", [(0, 0), (0.24, 0), (0.32, 0.65), (0, 0.6)], flat("ff8f2e"), (-1.7, -1.3, 1.62), seg=20)
    linee([[(-1.7, -1.35, 1.9), (-1.5, -1.35, 2.65)]], RED, 0.05)
    stelle(((-2.1, -0.4, 5.6, 0.2), (0.1, -0.4, 5.9, 0.16), (-1.6, -0.4, 6.3, 0.16)))
    return view((0, 0, 3.35), 58)


def card_120():
    """Fronenocchio Senza Compiti: la campanella suona quando lo decide lui."""
    corridoio("8fc8f8", porte=("ffd25a", "ff85bd"), attaccapanni=False)
    lineette((0, 4.1, 5.2), range(0, 360, 20), 3.0, 5.0, "ffffff", r=0.1)
    yield
    # la corda, la trave e lui, che e la campana
    box("trave", (6.4, 0.5, 0.45), flat(WOOD), (0, 0.2, 7.0), bevel=0.06)
    with posed((0, 0, 6.7), (0, 13, 0)):
        tube("gancio", [(0, 0, 0.2, 0.14), (0, 0, -0.5, 0.14)], flat("8a5a2a"), per=2)
        camp = liscio([(-0.55, -0.6), (-1.05, -0.95), (-1.25, -2.0), (-1.45, -3.1), (-2.05, -3.75), (-1.95, -4.05), (0, -4.15), (1.95, -4.05), (2.05, -3.75), (1.45, -3.1), (1.25, -2.0), (1.05, -0.95), (0.55, -0.6)], 5)
        s = scara([(camp, 2.0, 1.1)], "giallo", 2, "risata", (0, -1.75, 1.25), gambe=((-0.55, -0.4, -5.15), (0.75, -0.4, -5.05)), scarpe=RED, dx=(2.1, -1.0, -1.3, "presa", 0.55), sx=(-2.05, -1.0, -1.7, "aperta", 0.55), look=(0.3, -1, 0.0), bw=0.65, bz=-0.75, guance=True, open_=0.85, tilt=10, ciglia=10, motivo=lambda p, n: "e89a1c" if -3.45 < p.z < -3.2 or -3.75 < p.z < -3.62 else None)
        crown((0, -0.05, -0.75), (0, -8, 0), 1.05)
        ball("batacchio", (0.1, -0.2, -4.4), 0.42, flat("8a5a2a"))
    # l'orologio lo tiene in mano lui
    orologio((-1.75, -1.7, 5.75), 0.62, 10, 10, (0, -8, 0))
    # le onde del suono
    for q in (-1, 1):
        for i in range(3):
            linee([[(q * (1.95 + 0.22 * i) + q * 0.22 * math.cos(a), -0.8, 2.5 + math.sin(a) * (0.4 + 0.2 * i)) for a in (math.radians(d) for d in range(-60, 61, 15))]], RED, 0.06, muto=True)
    # la fuga
    for x, c, f, r in ((-1.85, "rosa", "tondo", 12), (-0.65, "azzurro", "goccia", -8), (0.75, "lime", "quadro", 10), (1.9, "viola", "triangolo", -10)):
        amico((x, -2.1, 0.05), 0.72, c, f, "risata", (0.2, -0.8, 0.9), rot=r, su=True, seed=int(x * 3) + 9)
    for x, z, a in ((-0.9, 1.9, 20), (1.9, 4.2, -24)):
        foglio((x + 0.2, -1.6, z + 0.1), (0, a, 0), 0.42, "conti") if x > 0 else None
    return view((0, 0, 3.45), 63)


if __name__ == "__main__":
    k.draw_cards("SCA", globals())
