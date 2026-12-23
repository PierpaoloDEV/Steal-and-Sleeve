"""Le forme dei personaggi (guida di stile §2, `blender/README.md`, "Personaggi").

Un personaggio è fatto di **superfici ad anelli** (`Skin`): il busto e la testa sono pile di
ellissi più o meno squadrate, e ogni vestito è un pezzo della stessa superficie staccato di pochi
millimetri (`wrap`): grembiuli, giacche, cinture, capelli e fasce seguono da soli la forma che
coprono e hanno il bordo netto. Braccia, gambe e scarpe sono tubi ad anelli (`tube`).

Le misure sono quelle del personaggio di riferimento, alto 1,67 m (`character.BONES`); `finish`
lo scala perché gli occhi stiano a 1,62 m, l'altezza del cono visivo, ed esporta.
Assi di Blender: X a sinistra del personaggio, −Y davanti, Z in alto.
"""

import math

import bmesh
import bpy
from mathutils import Matrix, Vector

import character
import pipeline

EYES = 1.62
EYES_ABOVE_NECK = 0.255  # come EYE_Y in skin.gdshader
SCALE = EYES / (character.NECK + EYES_ABOVE_NECK)

ball = pipeline.ball


def rbox(size, center, bevel, mat, segments=2, rot=(0, 0, 0)):
    """Come `pipeline.rbox`, con uno smusso più leggero: sui personaggi sono tutti pezzi piccoli."""
    return pipeline.rbox(size, center, bevel, mat, segments, rot)


# --- Superfici ---------------------------------------------------------------------------------

def _mix(a, b, c, d, t):
    """Curva liscia (Catmull-Rom) tra `b` e `c`."""
    return 0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)


class Skin:
    """Superficie ad anelli orizzontali: `rings` è una lista di (z, mezza larghezza, mezza
    profondità, y del centro, esponente), dal basso in alto. Esponente 2 = ellisse, 3 = squadrata."""

    def __init__(self, rings):
        self.rings = rings

    def ring(self, z):
        r = self.rings
        if z <= r[0][0]:
            return r[0][1:]
        if z >= r[-1][0]:
            return r[-1][1:]
        i = next(i for i in range(len(r) - 1) if r[i][0] <= z <= r[i + 1][0])
        t = (z - r[i][0]) / (r[i + 1][0] - r[i][0])
        a, b, c, d = r[max(0, i - 1)], r[i], r[i + 1], r[min(len(r) - 1, i + 2)]
        return tuple(_mix(a[k], b[k], c[k], d[k], t) for k in range(1, 5))

    def point(self, z, degrees, off=0.0):
        """Il punto alla quota `z`; 0° è davanti, 90° la sinistra del personaggio."""
        rx, ry, cy, n = self.ring(z)
        s, c = math.sin(math.radians(degrees)), math.cos(math.radians(degrees))
        e = 2.0 / n
        x = math.copysign(abs(s) ** e, s) * (max(rx, 0) + off)
        y = -math.copysign(abs(c) ** e, c) * (max(ry, 0) + off)
        return Vector((x, y + cy, z))


def _object(name, bm, mat, angle=50):
    mesh = bpy.data.meshes.new(name)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    mesh.materials.append(pipeline.material(mat))
    pipeline._activate(obj)
    if angle is None:
        mesh.shade_smooth()
    else:
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(angle))
    return obj


def _bridge(bm, rows, closed):
    for a, b in zip(rows, rows[1:]):
        n = len(a)
        for i in range(n if closed else n - 1):
            j = (i + 1) % n
            bm.faces.new((a[i], a[j], b[j], b[i]))


def solid(skin, zs, mat, seg=22, off=0.0, angle=None):
    """La superficie chiusa in alto e in basso, con un anello per ogni quota di `zs`."""
    bm = bmesh.new()
    rows = [[bm.verts.new(skin.point(z, 360 * i / seg, off)) for i in range(seg)] for z in zs]
    _bridge(bm, rows, True)
    for row, z in ((rows[0], zs[0]), (rows[-1], zs[-1])):
        centre = bm.verts.new(sum((v.co for v in row), Vector()) / seg)
        for i in range(seg):
            bm.faces.new((row[i], row[(i + 1) % seg], centre))
    return _object("solid", bm, mat, angle)


def wrap(skin, rows, mat, cols=16, thick=0.012, angle=50, lined=False, root=0.018):
    """Un pezzo di stoffa posato su `skin`. `rows` sono le righe dal basso in alto:
    (z, da che angolo, a che angolo, distanza dalla superficie). Un giro di 360° si chiude.
    Il rovescio c'è solo con `lined`, dove si vede (gonne, capelli lunghi): il resto tocca il corpo,
    e il suo bordo affonda di `root` verso la superficie perché non resti un filo di vuoto."""
    closed = abs(rows[0][2] - rows[0][1]) >= 359.9
    bm = bmesh.new()
    layers = []
    for extra in (0.0 if lined else -root, thick):
        grid = []
        for z, a0, a1, off in rows:
            n = cols if closed else cols + 1
            grid.append([bm.verts.new(skin.point(z, a0 + (a1 - a0) * i / cols, off + extra)) for i in range(n)])
        if extra > 0 or lined:
            _bridge(bm, grid, closed)
        layers.append(grid)
    inner, outer = layers
    for k in (0, -1):
        _bridge(bm, [inner[k], outer[k]], closed)
    if not closed:
        for k in (0, -1):
            _bridge(bm, [[r[k] for r in inner], [r[k] for r in outer]], False)
    obj = _object("wrap", bm, mat, None)
    # Il bordo si arrotonda: niente spigoli vivi (guida di stile §1).
    mod = obj.modifiers.new("bevel", "BEVEL")
    mod.width = thick * 0.35
    mod.segments = 1
    mod.limit_method = "ANGLE"
    mod.angle_limit = math.radians(60)
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(angle))
    return obj


def steps(a, b, n):
    return [a + (b - a) * i / n for i in range(n + 1)]


def tube(rings, mat, seg=16, close=True, angle=None):
    """Tubo ad anelli orizzontali: (x, y, z, mezza larghezza, mezza profondità)."""
    bm = bmesh.new()
    rows = []
    for x, y, z, rx, ry in rings:
        rows.append([bm.verts.new((x + math.cos(2 * math.pi * i / seg) * rx,
                                   y + math.sin(2 * math.pi * i / seg) * ry, z)) for i in range(seg)])
    _bridge(bm, rows, True)
    if close:
        for row in (rows[0], rows[-1]):
            centre = bm.verts.new(sum((v.co for v in row), Vector()) / seg)
            for i in range(seg):
                bm.faces.new((row[i], row[(i + 1) % seg], centre))
    return _object("tube", bm, mat, angle)


def strip(points, width, thick, mat, up=(0, 0, 1), taper=None):
    """Una striscia piatta che passa per `points` (bretelle, tracolle, visiere): `up` è la
    direzione dello spessore in ogni punto, o una lista di direzioni."""
    bm = bmesh.new()
    rows = []
    points = [Vector(p) for p in points]
    for i, p in enumerate(points):
        ahead = (points[min(i + 1, len(points) - 1)] - points[max(i - 1, 0)]).normalized()
        n = Vector(up[i] if isinstance(up, list) else up).normalized()
        side = ahead.cross(n).normalized()
        n = side.cross(ahead).normalized()
        w = (taper[i] if taper else width) / 2
        rows.append([bm.verts.new(p + side * (w * sx) + n * (thick * sn))
                     for sx, sn in ((-1, 0), (-0.86, 1), (0.86, 1), (1, 0))])
    _bridge(bm, rows, True)
    bm.faces.new(rows[0])
    bm.faces.new(rows[-1])
    return _object("strip", bm, mat, 40)


def sweep(points, sizes, mat, seg=8, up=(0, 0, 1)):
    """Un cordone che passa per `points`, chiuso ai due capi: `sizes` è il raggio in ogni punto, o
    la coppia (di lato, lungo `up`). Baffi, manici, cordoni."""
    bm = bmesh.new()
    points = [Vector(p) for p in points]
    rows = []
    for i, p in enumerate(points):
        ahead = (points[min(i + 1, len(points) - 1)] - points[max(i - 1, 0)]).normalized()
        side = ahead.cross(Vector(up)).normalized()
        over = side.cross(ahead).normalized()
        size = sizes[i] if isinstance(sizes, (list, tuple)) else sizes
        a, b = size if isinstance(size, tuple) else (size, size)
        rows.append([bm.verts.new(p + side * math.cos(t) * a + over * math.sin(t) * b)
                     for t in (2 * math.pi * k / seg for k in range(seg))])
    _bridge(bm, rows, True)
    bm.faces.new(rows[0])
    bm.faces.new(rows[-1])
    return _object("sweep", bm, mat, 60)


def along(skin, path, off, n=2):
    """Punti e direzioni in fuori lungo `path` (quota, angolo), ammorbiditi: per `strip`."""
    points, ups = [], []
    last = len(path) - 1
    for i in range(last * n + 1):
        k, t = min(i // n, last - 1), (i - min(i // n, last - 1) * n) / n
        four = [path[min(last, max(0, k + j))] for j in (-1, 0, 1, 2)]
        z, a = (_mix(*[p[c] for p in four], t) for c in (0, 1))
        p, out = on(skin, z, a, off)
        points.append(p)
        ups.append(out)
    return points, ups


def on(skin, z, degrees, off=0.0):
    """Punto e direzione in fuori di `skin`: per posarci bottoni, targhette e strisce."""
    p = skin.point(z, degrees, off)
    side = skin.point(z, degrees + 2) - skin.point(z, degrees - 2)
    up = skin.point(z + 0.01, degrees) - skin.point(z - 0.01, degrees)
    return p, side.cross(up).normalized()


def place(obj, skin, z, degrees, off=0.0, roll=0.0):
    """Posa su `skin` un oggetto modellato all'origine con il fronte verso −Y."""
    p, out = on(skin, z, degrees, off)
    back = -out
    side = back.cross(Vector((0, 0, 1))).normalized()
    turn = Matrix((side, back, side.cross(back))).transposed().to_4x4()
    obj.matrix_world = Matrix.Translation(p) @ turn @ Matrix.Rotation(math.radians(roll), 4, "Y")
    pipeline._activate(obj)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return obj


def tilt(objs, degrees, pivot):
    """Inclina `objs` attorno all'asse X (positivo = in avanti)."""
    m = Matrix.Translation(pivot) @ Matrix.Rotation(math.radians(degrees), 4, "X") @ Matrix.Translation(-Vector(pivot))
    for obj in objs:
        obj.data.transform(m)
    return objs


# --- Pesi --------------------------------------------------------------------------------------

def side_of(co):
    return "l" if co.x > 0 else "r"


def legs(co):
    s = side_of(co)
    return character.limb(co.z, "thigh_" + s, "shin_" + s, 0.25, 0.06)


def arms(co):
    s = side_of(co)
    return character.limb(co.z, "upper_arm_" + s, "forearm_" + s, 0.88, 0.05)


def trunk(co):
    return character.limb(co.z, "spine", "hips", 0.82, 0.12)


def robe(co):
    """Una gonna lunga: dai fianchi in giù segue un po' la coscia del suo lato, senza strapparsi in mezzo."""
    down = 0.75 * (1 - character.smooth(0.20, 0.60, co.z))
    left = character.smooth(-0.16, 0.16, co.x)
    out = {bone: w * (1 - down) for bone, w in trunk(co).items()}
    out.update({"thigh_l": down * left, "thigh_r": down * (1 - left)})
    return out


def on_side(bone):
    return lambda co: {"%s_%s" % (bone, side_of(co)): 1.0}


def face_uv(obj, nose=False):
    """Le UV che legge lo shader della pelle: UV = (x, altezza sul collo), UV2 = (profondità
    verso il davanti, 1 sul naso). Blender rovescia la V nell'export, qui si mette 1 − v."""
    mesh = obj.data
    while len(mesh.uv_layers) < 2:
        mesh.uv_layers.new()
    face, extra = mesh.uv_layers[0], mesh.uv_layers[1]
    face.name, extra.name = "UVMap", "UV2"
    for loop in mesh.loops:
        co = obj.matrix_world @ mesh.vertices[loop.vertex_index].co
        face.data[loop.index].uv = (co.x, 1.0 - (co.z - character.NECK))
        extra.data[loop.index].uv = (-co.y, 1.0 - (1.0 if nose else 0.0))


# --- Il personaggio ----------------------------------------------------------------------------

def torso_skin(chest=1.0, belly=1.0, waist=1.0, depth=1.0, square=2.2):
    """Il busto a fagiolo; `belly` gonfia la pancia, `chest` allarga le spalle."""
    front = -0.03 * (belly - 1.0) / 0.2
    return Skin([
        (0.46, 0.165, 0.150, 0, 2.2),
        (0.52, 0.222 * waist, 0.195 * depth, 0, 2.2),
        (0.62, 0.250 * belly, 0.215 * depth * belly, front, square),
        (0.74, 0.258 * belly, 0.222 * depth * belly, front, square),
        (0.88, 0.250 * (belly + chest) / 2, 0.212 * depth * (belly + 1) / 2, front * 0.6, square),
        (1.00, 0.246 * chest, 0.195 * depth, 0, square),
        (1.08, 0.226 * chest, 0.168 * depth, 0, square),
        (1.14, 0.170 * chest, 0.130, 0, 2.1),
        (1.18, 0.112, 0.100, 0, 2),
        (1.215, 0.088, 0.086, 0, 2),
        (1.26, 0.084, 0.082, 0, 2),
    ])


def head_skin(jaw=1.0, width=1.0, square=2.1, chin=0.0):
    """La testa: il cranio è uguale per tutti (così cappelli e capelli stanno bene a ognuno),
    cambiano guance (`jaw`) e mento (`chin`, in metri verso il basso)."""
    rings = []
    for i in range(17):
        a = math.pi * i / 16
        up = -math.cos(a)
        low = max(0.0, -up)
        r = math.sin(a) ** (0.8 if up < 0 else 0.92)
        cheek = 1.0 + (jaw - 1.0) * math.sin(min(1.0, low * 1.25) * math.pi) + 0.03 * low
        w = 1.0 + (width - 1.0) * low
        rings.append((1.42 + 0.21 * up - chin * low, 0.222 * r * cheek * w, 0.203 * r * (1 + (cheek - 1) * 0.6),
                      -0.008 * low, square if up < 0.2 else 2.1))
    return Skin(rings)


class Person:
    """Raccoglie le parti di un personaggio: `add` ne pesa una sullo scheletro, `prop` crea un
    oggetto a parte attaccato a un osso (cappelli, capelli, chiavi, telefono)."""

    def __init__(self, name, torso, head):
        self.name, self.torso, self.head = name, torso, head
        self.parts, self.props = [], []

    def add(self, objs, rule, nose=False, whole=True):
        """Pesa `objs` con `rule`; con `whole` ogni parte sta tutta da un lato, senza (le gonne) il lato
        lo decide ogni vertice."""
        for obj in objs if isinstance(objs, (list, tuple)) else [objs]:
            face_uv(obj, nose)
            # Il lato lo decide la parte intera: un risvolto largo può sfiorare la mezzeria.
            xs = [v.co.x for v in obj.data.vertices]
            middle = (min(xs) + max(xs)) / 2
            character.bind(obj, rule if isinstance(rule, str) or not whole else lambda co: rule(Vector((middle, co.y, co.z))))
            self.parts.append(obj)

    def prop(self, name, objs, bone):
        for obj in objs:
            face_uv(obj)
        self.props.append((pipeline.join(objs, name), bone))

    # Le parti uguali per tutti.

    def body(self, mat, below=None, split=0.62, top=None):
        """Il busto; sotto la quota `split` è del materiale `below` (il bacino dei pantaloni). `top` è la
        camicia che si vede dentro il colletto."""
        zs = steps(0.46, 1.25, 16)
        obj = solid(self.torso, zs, mat)
        if below:
            obj.data.materials.append(pipeline.material(below))
            for face in obj.data.polygons:
                if face.center.z < split:
                    face.material_index = 1
        if top:
            obj.data.materials.append(pipeline.material(top))
            for face in obj.data.polygons:
                if face.center.z > 1.15:
                    face.material_index = len(obj.data.materials) - 1
        self.add(obj, trunk)

    def face(self, nose=(0.055, 0.06, 0.05), nose_z=1.36):
        zs = [r[0] for r in self.head.rings]
        self.add(solid(self.head, zs[:1] + steps(zs[0] + 0.006, zs[-1] - 0.004, 13) + zs[-1:], "skin", seg=24), "head")
        self.add(tube([(0, 0.005, z, r, r) for z, r in ((1.17, 0.08), (1.21, 0.078), (1.26, 0.085))], "skin"), "head")
        front = self.head.point(nose_z, 0).y
        self.add(ball(nose, (0, front - nose[1] * 0.3, nose_z), "skin", 16, 10), "head", nose=True)
        for s in (-1, 1):
            x = self.head.point(1.41, 90).x
            self.add(ball((0.024, 0.036, 0.052), (s * (x + 0.008), 0.02, 1.41), "skin", 10, 8, rot=(0, s * 8, s * -18)), "head")
            self.add(ball((0.012, 0.02, 0.03), (s * (x + 0.027), 0.014, 1.412), "skin", 8, 6, rot=(0, s * 8, s * -18)), "head", nose=True)

    def trousers(self, mat, width=1.0, cuff=None):
        for s in (-1, 1):
            rings = [(s * 0.1, 0, z, k * width, k * width * 1.06) for z, k in (
                (0.10, 0.082), (0.16, 0.080), (0.20, 0.080), (0.23, 0.081), (0.26, 0.083), (0.29, 0.085),
                (0.34, 0.087), (0.42, 0.090), (0.50, 0.092), (0.56, 0.080))]
            self.add(tube(rings, mat, 14), legs)
            self.add(tube([(s * 0.1, 0, z, k * width, k * width * 1.06) for z, k in (
                (0.085, 0.084), (0.091, 0.095), (0.118, 0.095), (0.125, 0.084))],
                cuff or mat, 14, angle=50), on_side("shin"))

    def shoes(self, mat="rubber_dark", sole="plastic_cream", size=1.0):
        for s in (-1, 1):
            x = s * 0.103
            base = solid(Skin([(0.0, 0.074, 0.134, -0.045, 2.5), (0.005, 0.080, 0.141, -0.045, 2.5),
                               (0.024, 0.080, 0.141, -0.045, 2.5), (0.030, 0.074, 0.134, -0.045, 2.5)]),
                         [0, 0.005, 0.024, 0.030], sole, 14, angle=45)
            upper = solid(Skin([(0.024, 0.072, 0.132, -0.045, 2.4), (0.045, 0.074, 0.132, -0.045, 2.3),
                                (0.070, 0.069, 0.116, -0.034, 2.2), (0.092, 0.062, 0.088, -0.014, 2.1),
                                (0.108, 0.056, 0.064, 0.004, 2.0), (0.125, 0.052, 0.056, 0.006, 2.0)]),
                          [0.024, 0.045, 0.058, 0.070, 0.082, 0.092, 0.102, 0.125], mat, 14)
            for obj in (base, upper):
                obj.data.transform(Matrix.Translation((x, 0, 0)) @ Matrix.Scale(size, 4))
                self.add(obj, on_side("foot"))

    def _arm(self, s, z):
        """L'asse del braccio alla quota `z`: segue le ossa, la spalla rientra nel busto."""
        if z > 1.06:
            return s * (0.302 - (z - 1.06) * 0.55)
        if z > 0.88:
            return s * (0.33 - (z - 0.88) / 0.18 * 0.028)
        return s * (0.33 + (0.88 - z) / 0.19 * 0.015)

    def _tube_arm(self, s, sizes, mat, seg=14, angle=None):
        return tube([(self._arm(s, z), 0, z, r, r * 1.04) for z, r in sizes], mat, seg, angle=angle)

    def short_sleeves(self, mat, width=1.0):
        """Maniche corte col risvolto e avambracci nudi."""
        w = width
        for s in (-1, 1):
            self.add(self._tube_arm(s, [(0.875, 0.055 * w), (0.885, 0.066 * w), (0.92, 0.076 * w), (0.97, 0.082 * w),
                                        (1.02, 0.086 * w), (1.07, 0.086 * w), (1.11, 0.077 * w), (1.14, 0.058 * w), (1.156, 0.03 * w)], mat),
                     on_side("upper_arm"))
            self.add(self._tube_arm(s, [(0.868, 0.070 * w), (0.875, 0.083 * w), (0.905, 0.084 * w),
                                        (0.912, 0.070 * w)], mat, 14, 50), on_side("upper_arm"))
            self.add(self._tube_arm(s, [(0.67, 0.036), (0.70, 0.040), (0.75, 0.045), (0.80, 0.049), (0.84, 0.050),
                                        (0.87, 0.050), (0.90, 0.050), (0.94, 0.048)], "skin"), arms)

    def long_sleeves(self, mat, width=1.0, cuff=None):
        w = width
        for s in (-1, 1):
            self.add(self._tube_arm(s, [(0.715, 0.052 * w), (0.74, 0.060 * w), (0.78, 0.063 * w), (0.82, 0.066 * w), (0.845, 0.068 * w),
                                        (0.865, 0.069 * w), (0.885, 0.070 * w), (0.905, 0.072 * w), (0.93, 0.075 * w), (0.97, 0.079 * w),
                                        (1.02, 0.085 * w), (1.07, 0.086 * w), (1.11, 0.077 * w), (1.14, 0.058 * w), (1.156, 0.03 * w)], mat), arms)
            self.add(self._tube_arm(s, [(0.696, 0.055 * w), (0.703, 0.067 * w), (0.742, 0.068 * w),
                                        (0.75, 0.056 * w)], cuff or mat, 14, 50), on_side("forearm"))
            self.add(self._tube_arm(s, [(0.66, 0.036), (0.73, 0.040)], "skin"), on_side("forearm"))

    def hands(self, mat="skin"):
        """Mani a pallina col pollice, senza dita."""
        for s in (-1, 1):
            self.add(ball((0.050, 0.068, 0.076), (s * 0.348, -0.008, 0.635), mat, 14, 9), on_side("hand"))
            self.add(ball((0.024, 0.026, 0.046), (s * 0.326, -0.066, 0.650), mat, 9, 6, rot=(28, 0, 0)), on_side("hand"))

    def phone(self):
        self.prop("Phone", [
            rbox((0.07, 0.014, 0.13), (-0.33, -0.075, 0.63), 0.006, "plastic_dark"),
            rbox((0.058, 0.004, 0.11), (-0.33, -0.083, 0.63), 0.002, "emissive_screen"),
        ], "hand_r")

    def shirt_collar(self, mat, z=1.165, open_by=14, out=0.0):
        """Il colletto: due alette che si aprono davanti."""
        neck = Skin([(1.12, 0.150, 0.128, 0, 2), (1.16, 0.118, 0.106, 0, 2), (1.20, 0.094, 0.092, 0, 2), (1.24, 0.090, 0.090, 0, 2)])
        self.add(wrap(neck, [(z - 0.030, open_by + 14, 346 - open_by, 0.010 + out), (z, open_by, 360 - open_by, 0.012 + out),
                             (z + 0.045, open_by - 6, 366 - open_by, 0.006)], mat, 20, 0.012), "spine")


def bowtie(mat, y, z):
    """Il papillon, col nodo in `z`."""
    out = [ball((0.017, 0.015, 0.018), (0, y - 0.004, z), mat, 8, 6)]
    for s in (-1, 1):
        wing = Skin([(0, 0.010, 0.010, 0, 2), (0.02, 0.018, 0.012, 0, 2), (0.05, 0.034, 0.016, 0, 2.4),
                     (0.066, 0.034, 0.014, 0, 2.4), (0.074, 0.024, 0.008, 0, 2.4)])
        obj = solid(wing, [0, 0.02, 0.036, 0.05, 0.066, 0.074], mat, 10)
        obj.data.transform(Matrix.Translation((0, y, z)) @ Matrix.Rotation(s * math.radians(90), 4, "Y"))
        out.append(obj)
    return out


def tie(torso, mat, top=1.135, bottom=0.80, off=0.012):
    """La cravatta sul busto, col nodo sotto il colletto."""
    zs = steps(bottom, top, 9)
    points, ups = [], []
    for z in zs:
        p, out = on(torso, z, 0, off)
        points.append(p)
        ups.append(out)
    widths = [0.012, 0.074, 0.080, 0.074, 0.068, 0.062, 0.056, 0.050, 0.044, 0.038]
    p, _ = on(torso, top + 0.008, 0, off + 0.016)
    return [strip(points, 0.07, 0.012, mat, ups, widths),
            rbox((0.056, 0.032, 0.046), p, 0.012, mat, rot=(-30, 0, 0))]


def visor(mat, z, rx, ry, length, spread=76, drop=0.03, thick=0.012, cy=0.0):
    """La visiera: una falda curva che esce dal davanti della fascia (rx, ry)."""
    bm = bmesh.new()
    cols, layers = 12, []
    for dz in (0.0, thick):
        grid = []
        for k in range(4):
            t = k / 3
            row = []
            for i in range(cols + 1):
                a = math.radians(-spread + 2 * spread * i / cols)
                reach = length * t * math.cos(a * 90 / spread) ** 0.8
                x, y = math.sin(a) * (rx + reach * 0.25), cy - math.cos(a) * ry - reach
                curve = 0.016 * (1 - math.cos(a * 1.1))
                row.append(bm.verts.new((x, y, z + dz * (1 - 0.35 * t) - drop * t * t - curve * (0.5 + t))))
            grid.append(row)
        _bridge(bm, grid, False)
        layers.append(grid)
    lo, hi = layers
    for k in (0, -1):
        _bridge(bm, [lo[k], hi[k]], False)
        _bridge(bm, [[r[k] for r in lo], [r[k] for r in hi]], False)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
    return _object("visor", bm, mat, 50)


def brim(mat, z, inner, reach, sides=0.042, front=0.0, seg=28, thick=0.014):
    """La falda di un cappello: esce di `reach` dalla fascia `inner` (rx, ry), alzata di `sides` ai lati
    e più lunga di `front` sul davanti, dove punta in giù."""
    bm = bmesh.new()
    layers = []
    for up in (0.0, thick):
        rows = []
        for k in range(4):
            f, row = k / 3, []
            for i in range(seg):
                a = 2 * math.pi * i / seg
                ahead = max(0.0, math.cos(a)) ** 1.5
                out = (reach + front * ahead) * f
                h = z + up + (sides * abs(math.sin(a)) ** 3 - 0.018 * abs(math.cos(a)) - 0.4 * front * ahead) * f * f
                row.append(bm.verts.new((math.sin(a) * (inner[0] + out), -math.cos(a) * (inner[1] + out), h)))
            rows.append(row)
        _bridge(bm, rows, True)
        layers.append(rows)
    for k in (0, -1):
        _bridge(bm, [layers[0][k], layers[1][k]], True)
    return _object("brim", bm, mat, 50)


def finish(name, bodies, props=(), scale=SCALE, far=None):
    """Scala, monta sullo scheletro ed esporta. `bodies`: lista di `Person`; ognuno diventa una
    mesh pesata col suo nome. Gli oggetti `prop` diventano figli del loro osso. `scale` cambia la
    statura. `far` (triangoli del corpo, triangoli di un `prop`) aggiunge a ogni pezzo la sua versione
    leggera, col nome che finisce in `Far`."""
    everything = []
    rigid = list(props)
    for person in bodies:
        mesh = pipeline.join(person.parts, person.name)
        everything.append(mesh)
        rigid += person.props
    if far:
        everything += [lighter(mesh, far[0]) for mesh in everything]
        rigid += [(lighter(obj, far[1]), bone) for obj, bone in rigid if obj.name != "Phone"]
    for obj in everything + [p[0] for p in rigid]:
        obj.data.transform(Matrix.Scale(scale, 4))
    rig = character.armature(scale)
    for mesh in everything:
        character.attach(mesh, rig)
    for obj, bone in rigid:
        # L'origine al centro del pezzo: un berretto che vola via gira su sé stesso.
        middle = sum((Vector(c) for c in obj.bound_box), Vector()) / 8
        obj.data.transform(Matrix.Translation(-middle))
        obj.matrix_world = Matrix.Translation(middle)
        character.attach_to_bone(obj, rig, bone)
    character.add_animations(rig, scale)
    for obj in everything + [p[0] for p in rigid]:
        print("TRIANGOLI", obj.name, count(obj))
    character.export(pipeline.path("assets", "models", name + ".glb"),
                     pipeline.path("blender", "models", name + ".blend"))


def lighter(obj, triangles):
    """La copia di `obj` con al più `triangles` triangoli, per chi si vede da lontano (la folla)."""
    copy = obj.copy()
    copy.data = obj.data.copy()
    copy.name = copy.data.name = obj.name + "Far"
    bpy.context.collection.objects.link(copy)
    pipeline._activate(copy)
    # Due stoffe sulla stessa superficie si staccano: così il loro confine resta dritto.
    bm = bmesh.new()
    bm.from_mesh(copy.data)
    seams = [e for e in bm.edges if len({f.material_index for f in e.link_faces}) > 1]
    bmesh.ops.split_edges(bm, edges=seams)
    bm.to_mesh(copy.data)
    bm.free()
    mod = copy.modifiers.new("lighter", "DECIMATE")
    mod.ratio = min(1.0, triangles / count(obj))
    mod.use_collapse_triangulate = True
    bpy.ops.object.modifier_apply(modifier=mod.name)
    return copy


def wearables(name, pieces, bone):
    """Accessori che il gioco accende da solo, senza scheletro: `pieces` è una lista di (nome, parti).
    Escono in `<name>.glb` con l'origine sull'osso `bone`; in Godot la radice è un `BoneAttachment3D`."""
    pivot = character.joint(bone)
    for piece, objs in pieces:
        obj = pipeline.join(objs, piece)
        obj.data.transform(Matrix.Scale(SCALE, 4) @ Matrix.Translation(-pivot))
        print("TRIANGOLI", piece, count(obj))
    pipeline.export(pipeline.path("assets", "models", name + ".glb"), pipeline.path("blender", "models", name + ".blend"))


def loft(rings, mat, seg=24, close=(False, False), angle=None):
    """Una superficie che va da davanti a dietro (cappucci, sacchi): anelli (y, z del centro, mezza
    larghezza, mezza altezza)."""
    bm = bmesh.new()
    rows = [[bm.verts.new((math.sin(2 * math.pi * i / seg) * rx, y, z + math.cos(2 * math.pi * i / seg) * rz)) for i in range(seg)]
            for y, z, rx, rz in rings]
    _bridge(bm, rows, True)
    for shut, row in zip(close, (rows[0], rows[-1])):
        if shut:
            bm.faces.new(row)
    return _object("loft", bm, mat, angle)


def count(obj):
    return sum(len(p.vertices) - 2 for p in obj.data.polygons)
