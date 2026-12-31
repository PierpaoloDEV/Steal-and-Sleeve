"""PROTOTIPO (#228): attrezzi per modellare le creature delle carte e fotografarle in Blender.

Le creature guardano verso -Y, Z in alto, alte circa 3 unità.
"""
import bisect
import math
import random

import bmesh
import bpy
from mathutils import Euler, Matrix
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree


def rgb(h):
    """Esadecimale sRGB -> colore lineare."""
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return V([x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c])


def mix(a, b, t):
    t = max(0.0, min(1.0, t))
    return a * (1 - t) + b * t


def step(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------- materiali

# True: colori piatti a tre toni e tratteggio, da disegno (serve EEVEE); le linee le fa Freestyle
DRAWN = False


def toon(name, color=None, glow=0.0, shine=0.0):
    """Materiale da disegno: luce a tre gradini, ombra virata al viola, tratteggio nelle ombre."""
    m = bpy.data.materials.new("MAT_" + name)
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()

    def node(kind, **values):
        n = t.nodes.new("ShaderNode" + kind)
        for k, v in values.items():
            setattr(n, k, v)
        return n
    if color is None:
        a = node("Attribute")
        a.attribute_name = "Col"
        base = a.outputs["Color"]
    else:
        a = node("RGB")
        a.outputs[0].default_value = (*rgb(color), 1)
        base = a.outputs[0]
    out = node("OutputMaterial")
    em = node("Emission")
    t.links.new(em.outputs[0], out.inputs[0])
    if glow:
        t.links.new(base, em.inputs[0])
        em.inputs[1].default_value = 1.1
        return m

    def ramp(source, stops):
        q = node("ValToRGB")
        q.color_ramp.interpolation = "CONSTANT"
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
    d = node("BsdfDiffuse")
    d.inputs[0].default_value = (1, 1, 1, 1)
    s2 = node("ShaderToRGB")
    t.links.new(d.outputs[0], s2.inputs[0])
    # il bordo dell'ombra trema un po', come a pennello
    co = node("TexCoord")
    no = node("TexNoise")
    no.inputs["Scale"].default_value = 5.0
    t.links.new(co.outputs["Object"], no.inputs["Vector"])
    wob = node("Math", operation="MULTIPLY_ADD")
    t.links.new(no.outputs[0], wob.inputs[0])
    wob.inputs[1].default_value = 0.16
    wob.inputs[2].default_value = -0.08
    add = node("Math", operation="ADD")
    t.links.new(s2.outputs[0], add.inputs[0])
    t.links.new(wob.outputs[0], add.inputs[1])
    tone = ramp(add.outputs[0], [(0.0, 0.0), (0.2, 0.5), (0.5, 1.0)])
    dark = mixer(base, (0.34, 0.24, 0.5, 1), 1.0, "MULTIPLY")
    col = mixer(dark, base, tone)
    # tratteggio a inchiostro solo dove e scuro
    wave = node("TexWave", bands_direction="DIAGONAL")
    wave.inputs["Scale"].default_value = 26.0
    wave.inputs["Distortion"].default_value = 1.2
    t.links.new(co.outputs["Window"], wave.inputs["Vector"])
    line = ramp(wave.outputs[0], [(0.0, 1.0), (0.24, 0.0)])
    shadow = ramp(add.outputs[0], [(0.0, 0.5), (0.13, 0.0)])
    hatch = mixer((0.0, 0.0, 0.0, 1), line, shadow, "MIX")
    col = mixer(col, (0.018, 0.01, 0.03, 1), hatch)
    if shine:
        g = node("BsdfGlossy")
        g.inputs["Roughness"].default_value = 0.22
        s3 = node("ShaderToRGB")
        t.links.new(g.outputs[0], s3.inputs[0])
        col = mixer(col, (1, 1, 1, 1), ramp(s3.outputs[0], [(0.0, 0.0), (0.75, min(shine, 0.85))]))
    t.links.new(col, em.inputs[0])
    return m


def skin(name, bump="", scale=14.0, strength=0.25, rough=0.5, sss=0.12, coat=0.0, metal=0.0, ao=0.65):
    """Colore dai vertici (attributo Col), pieghe più scure, grana opzionale: scales o noise."""
    if DRAWN:
        return toon(name, shine=coat)
    m = bpy.data.materials.new("MAT_" + name)
    m.use_nodes = True
    t = m.node_tree
    p = next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED")
    a = t.nodes.new("ShaderNodeAttribute")
    a.attribute_name = "Col"
    dark = t.nodes.new("ShaderNodeHueSaturation")
    dark.inputs["Saturation"].default_value = 1.25
    dark.inputs["Value"].default_value = 1 - ao
    occ = t.nodes.new("ShaderNodeAmbientOcclusion")
    occ.inputs["Distance"].default_value = 0.35
    mx = t.nodes.new("ShaderNodeMix")
    mx.data_type = "RGBA"
    fac, lo, hi = mx.inputs[0], mx.inputs[6], mx.inputs[7]
    t.links.new(a.outputs["Color"], dark.inputs["Color"])
    t.links.new(occ.outputs["AO"], fac)
    t.links.new(dark.outputs["Color"], lo)
    t.links.new(a.outputs["Color"], hi)
    t.links.new(mx.outputs[2], p.inputs["Base Color"])
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    p.inputs["Subsurface Weight"].default_value = sss
    p.inputs["Subsurface Radius"].default_value = (0.25, 0.12, 0.08)
    p.inputs["Coat Weight"].default_value = coat
    p.inputs["Coat Roughness"].default_value = 0.15
    if bump:
        co = t.nodes.new("ShaderNodeTexCoord")
        if bump == "scales":
            tex = t.nodes.new("ShaderNodeTexVoronoi")
            out = tex.outputs["Distance"]
        else:
            tex = t.nodes.new("ShaderNodeTexNoise")
            out = tex.outputs[0]
        tex.inputs["Scale"].default_value = scale
        b = t.nodes.new("ShaderNodeBump")
        b.inputs["Strength"].default_value = strength
        b.inputs["Distance"].default_value = 0.03
        b.invert = bump == "scales"
        t.links.new(co.outputs["Object"], tex.inputs["Vector"])
        t.links.new(out, b.inputs["Height"])
        t.links.new(b.outputs["Normal"], p.inputs["Normal"])
    return m


_flat = {}


def flat(color, rough=0.4, metal=0.0, coat=0.0, glow=0.0, sss=0.0):
    key = (color, rough, metal, coat, glow, sss)
    if key not in _flat and DRAWN:
        _flat[key] = toon(color, color, glow, coat)
    if key not in _flat:
        m = bpy.data.materials.new("MAT_" + color)
        m.use_nodes = True
        p = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        c = (*rgb(color), 1)
        p.inputs["Base Color"].default_value = c
        p.inputs["Roughness"].default_value = rough
        p.inputs["Metallic"].default_value = metal
        p.inputs["Coat Weight"].default_value = coat
        p.inputs["Subsurface Weight"].default_value = sss
        p.inputs["Subsurface Radius"].default_value = (0.2, 0.08, 0.05)
        p.inputs["Emission Color"].default_value = c
        p.inputs["Emission Strength"].default_value = glow
        _flat[key] = m
    return _flat[key]


# ---------------------------------------------------------------- forme

def link(name, mesh, mat=None):
    o = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(o)
    if mat:
        mesh.materials.clear()
        mesh.materials.append(mat)
    return o


def smooth(mesh):
    mesh.shade_smooth()
    return mesh


def curve(pts, per=10):
    """Catmull-Rom su punti (x, y, z, raggio)."""
    pts = [tuple(p) for p in pts]
    if len(pts) < 3:
        a, b = pts
        return [tuple(a[k] + (b[k] - a[k]) * i / per for k in range(4)) for i in range(per + 1)]
    q = [tuple(2 * a - b for a, b in zip(pts[0], pts[1]))] + pts
    q.append(tuple(2 * a - b for a, b in zip(pts[-1], pts[-2])))
    out = []
    for i in range(1, len(q) - 2):
        for j in range(per):
            t = j / per
            out.append(tuple(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t
                                    + (3 * b - a - 3 * c + d) * t ** 3)
                             for a, b, c, d in zip(q[i - 1], q[i], q[i + 1], q[i + 2])))
    out.append(pts[-1])
    return out


def add_tube(bm, pts, per=10, seg=20, squash=1.0):
    """Tubo a sezione variabile con le punte tonde."""
    c = curve(pts, per)
    pos = [V(p[:3]) for p in c]
    rad = [max(p[3], 0.002) for p in c]
    tan = [(pos[min(i + 1, len(pos) - 1)] - pos[max(i - 1, 0)]).normalized() for i in range(len(pos))]
    rings = [(pos[0] - tan[0] * rad[0] * math.sin(a), rad[0] * math.cos(a), tan[0]) for a in (1.35, 1.0, 0.6, 0.3)]
    rings += list(zip(pos, rad, tan))
    rings += [(pos[-1] + tan[-1] * rad[-1] * math.sin(a), rad[-1] * math.cos(a), tan[-1]) for a in (0.3, 0.6, 1.0, 1.35)]
    up = V((0, 0, 1)) if abs(tan[0].z) < 0.9 else V((1, 0, 0))
    prev = None
    first = None
    for p, r, t in rings:
        up = (up - t * up.dot(t)).normalized()
        side = t.cross(up)
        ring = [bm.verts.new(p + (side * math.cos(k * math.tau / seg) + up * math.sin(k * math.tau / seg) * squash) * r)
                for k in range(seg)]
        if prev:
            for k in range(seg):
                bm.faces.new((prev[k], prev[(k + 1) % seg], ring[(k + 1) % seg], ring[k]))
        else:
            first = ring
        prev = ring
    bm.faces.new(first[::-1])
    bm.faces.new(prev)


def add_ball(bm, at, size, rot=(0, 0, 0), sub=4):
    size = V((size,) * 3) if isinstance(size, (int, float)) else V(size)
    mat = Matrix.Translation(V(at)) @ Euler([math.radians(a) for a in rot]).to_matrix().to_4x4() @ Matrix.Diagonal((*size, 1))
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0, matrix=mat)


def mesh_of(bm, name="m"):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m = bpy.data.meshes.new(name)
    bm.to_mesh(m)
    bm.free()
    return smooth(m)


def tube(name, pts, mat, per=10, seg=20, squash=1.0):
    bm = bmesh.new()
    add_tube(bm, pts, per, seg, squash)
    return link(name, mesh_of(bm), mat)


def ball(name, at, size, mat, rot=(0, 0, 0)):
    bm = bmesh.new()
    add_ball(bm, at, size, rot)
    return link(name, mesh_of(bm), mat)


def box(name, size, mat, at=(0, 0, 0), rot=(0, 0, 0), bevel=0.04, parent=None):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((*size, 1)))
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=min(bevel, min(size) * 0.45), segments=3, affect="EDGES", profile=0.5)
    return place(link(name, mesh_of(bm), mat), at, rot, parent)


def lathe(name, profile, mat, at=(0, 0, 0), rot=(0, 0, 0), seg=48, parent=None):
    """Solido di rotazione: profilo (raggio, z)."""
    bm = bmesh.new()
    prev = None
    for r, z in profile:
        ring = [bm.verts.new((max(r, 0.001) * math.cos(k * math.tau / seg), max(r, 0.001) * math.sin(k * math.tau / seg), z))
                for k in range(seg)]
        if prev:
            for k in range(seg):
                bm.faces.new((prev[k], prev[(k + 1) % seg], ring[(k + 1) % seg], ring[k]))
        prev = ring
    o = link(name, mesh_of(bm), mat)
    b = o.modifiers.new("b", "BEVEL")
    b.width, b.segments, b.limit_method = 0.03, 3, "ANGLE"
    return place(o, at, rot, parent)


def place(o, at, rot, parent=None):
    o.location = at
    o.rotation_euler = [math.radians(a) for a in rot]
    if parent:
        o.parent = parent
    return o


def empty(at, rot=(0, 0, 0), scale=1.0):
    o = bpy.data.objects.new("pivot", None)
    bpy.context.scene.collection.objects.link(o)
    o.scale = (scale,) * 3
    return place(o, at, rot)


def paint(mesh, fn):
    a = mesh.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    data = []
    for v in mesh.vertices:
        data += [*fn(v.co, v.normal), 1.0]
    a.data.foreach_set("color", data)


def body(name, balls, tubes, color, mat, voxel=0.03, soft=10, mouths=()):
    """Fonde palle e tubi in una pelle sola, scava le bocche, la dipinge punto per punto.

    mouths: (centro, misure, rotazione) di ellissoidi scavati; dentro il colore è bocca.
    """
    bm = bmesh.new()
    for b in balls:
        add_ball(bm, *b)
    for t in tubes:
        add_tube(bm, t)
    o = link(name, mesh_of(bm))
    r = o.modifiers.new("r", "REMESH")
    r.mode, r.voxel_size = "VOXEL", voxel
    s = o.modifiers.new("s", "SMOOTH")
    s.factor, s.iterations = 0.5, soft
    cutters = []
    for at, size, rot in mouths:
        c = ball("cut", at, size, None, rot)
        c.hide_render = True
        cutters.append(c)
        k = o.modifiers.new("k", "BOOLEAN")
        k.operation, k.object, k.solver = "DIFFERENCE", c, "EXACT"
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    mesh = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    o.modifiers.clear()
    o.data = smooth(mesh)
    inv = []
    for (at, size, rot), c in zip(mouths, cutters):
        size = V((size,) * 3) if isinstance(size, (int, float)) else V(size)
        m = Matrix.Translation(V(at)) @ Euler([math.radians(a) for a in rot]).to_matrix().to_4x4() @ Matrix.Diagonal((*size, 1))
        inv.append(m.inverted())
        bpy.data.objects.remove(c)
    inside, throat = rgb("a8324a"), rgb("3a0d1c")

    def full(p, n):
        for m in inv:
            q = m @ p
            if q.length < 1.012:
                return mix(inside, throat, step(0.2, 0.9, q.y))
        return color(p, n)
    paint(mesh, full)
    mesh.materials.clear()
    mesh.materials.append(mat)
    return o


def eye(at, r, look, lid=None, open_=0.5, tilt=0.0, iris="3b2a4a", lower=0.0, pupil=0.5):
    """Occhio lucido: bianco, iride, pupilla, due riflessi e palpebra. open_ 1 = spalancato."""
    at, look = V(at), V(look).normalized()
    q = look.to_track_quat("-Y", "Z").to_matrix().to_4x4()
    base = Matrix.Translation(at) @ q
    ball("eye", at, r, flat("fbf7ee", 0.12, coat=1.0, sss=0.05))

    def cap(radius, angle, mat):
        bm = bmesh.new()
        seg, rings = 40, 10
        prev = [bm.verts.new(base @ V((0, -radius, 0)))]
        for i in range(1, rings + 1):
            a = angle * i / rings
            ring = [bm.verts.new(base @ (V((math.sin(a) * math.cos(k * math.tau / seg), -math.cos(a), math.sin(a) * math.sin(k * math.tau / seg))) * radius))
                    for k in range(seg)]
            for k in range(seg):
                if i == 1:
                    bm.faces.new((prev[0], ring[k], ring[(k + 1) % seg]))
                else:
                    bm.faces.new((prev[k], ring[k], ring[(k + 1) % seg], prev[(k + 1) % seg]))
            prev = ring
        link("iris", mesh_of(bm), mat)
    cap(r * 1.008, pupil * 1.25, flat("1c1424", 0.1, coat=1.0))
    cap(r * 1.014, pupil * 1.1, flat(iris, 0.1, coat=1.0))
    cap(r * 1.02, pupil * 0.66, flat("120c18", 0.08, coat=1.0))
    for x, z, s in ((-0.3, 0.34, 0.15), (0.22, -0.2, 0.07)):
        d = V((x, -1, z)).normalized()
        ball("glint", base @ (d * r * 0.98), r * s, flat("ffffff", 0.2, glow=2.5))
    if lid is None:
        return
    for sign, amount in ((1, open_), (-1, 1 - lower)):
        if amount >= 0.98:
            continue
        # la palpebra copre tutto quello che sta sopra un piano per il centro, inclinato
        ang = math.radians(75 * amount - 5 if sign > 0 else 78 * amount)
        nrm = V((math.sin(math.radians(tilt)) * 0.9, math.sin(ang), math.cos(ang) * 1.0)).normalized()
        if sign < 0:
            nrm.z = -nrm.z
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=5, radius=r * 1.09)
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, 0), plane_no=nrm, clear_inner=True)
        bmesh.ops.transform(bm, matrix=base, verts=bm.verts)
        o = link("lid", mesh_of(bm), lid)
        paint(o.data, lambda p, n: mix(LID[0], LID[1], 0.25))
        w = o.modifiers.new("s", "SOLIDIFY")
        w.thickness, w.offset = r * 0.09, 0


# i due colori delle palpebre della creatura che si sta facendo
LID = [V((1, 1, 1)), V((0, 0, 0))]


def lids(a, b="1c1424"):
    LID[0], LID[1] = rgb(a), rgb(b)


def fur(o, count, length, comb, color, mat, radius=0.012, seed=1, points=6, curl=0.1):
    """Pelo vero sulla pelle. length(p) in unità, comb(p, n) dove va, color(p, n)."""
    rng = random.Random(seed)
    mesh = o.data
    mesh.calc_loop_triangles()
    tris = mesh.loop_triangles
    total, acc = 0.0, []
    for t in tris:
        total += t.area
        acc.append(total)

    roots = []
    while len(roots) < count:
        t = tris[bisect.bisect(acc, rng.random() * total) % len(tris)]
        a, b = rng.random(), rng.random()
        if a + b > 1:
            a, b = 1 - a, 1 - b
        v = [mesh.vertices[i] for i in t.vertices]
        p = v[0].co + (v[1].co - v[0].co) * a + (v[2].co - v[0].co) * b
        roots.append((p, t.normal.copy()))
    pos, cols, rads, n = [], [], [], 0
    for p, nrm in roots:
        size = length(p)
        if size <= 0.01:
            continue
        size *= rng.uniform(0.7, 1.15)
        d = V(comb(p, nrm))
        # le ciocche: chi nasce vicino piega nello stesso verso
        k = V((math.sin(p.x * 9 + p.z * 5), math.sin(p.y * 8 + p.x * 4), math.sin(p.z * 7 + p.y * 6))) * curl
        d = (d + k + V((rng.gauss(0, 0.07), rng.gauss(0, 0.07), rng.gauss(0, 0.07)))).normalized()
        q, dirn = p - nrm * 0.02, (nrm * 0.75 + d * 0.5).normalized()
        c = color(p, nrm) * rng.uniform(0.8, 1.12)
        for i in range(points):
            pos += tuple(q)
            rads.append(radius * (1 - (i / (points - 1)) ** 1.6 * 0.92))
            dirn = (dirn + d * 0.55).normalized()
            q = q + dirn * size / (points - 1)
        cols += [*c, 1.0]
        n += 1
    h = bpy.data.hair_curves.new("fur")
    h.add_curves([points] * n)
    h.position_data.foreach_set("vector", pos)
    h.attributes.new("radius", "FLOAT", "POINT").data.foreach_set("value", rads)
    h.attributes.new("Col", "FLOAT_COLOR", "CURVE").data.foreach_set("color", cols)
    h.materials.append(mat)
    f = bpy.data.objects.new("fur", h)
    bpy.context.scene.collection.objects.link(f)
    return f


def feather(bm, at, along, normal, length, width, layer, color, bend=0.15, sharp=False):
    """Una penna: foglia curva, più chiara in punta."""
    along, normal = V(along).normalized(), V(normal)
    normal = (normal - along * normal.dot(along)).normalized()
    side = along.cross(normal)
    rows = 9
    prev = None
    for i in range(rows + 1):
        t = i / rows
        w = width * (1 - t) ** 0.75 if sharp else width * (math.sin(math.pi * min(1, (t * 0.86 + 0.1))) ** 0.7)
        c = V(at) + along * length * t + normal * bend * length * math.sin(t * 2.2)
        ring = [bm.verts.new(c + side * w * s - normal * abs(s) * width * 0.3) for s in (-1, -0.5, 0, 0.5, 1)]
        for v, s in zip(ring, (-1, -0.5, 0, 0.5, 1)):
            col = color(t) * (0.86 if s == 0 else 1.0)
            v[layer] = (*col, 1)
        if prev:
            for k in range(4):
                bm.faces.new((prev[k], prev[k + 1], ring[k + 1], ring[k]))
        prev = ring


def feathers(name, rows, mat, sharp=False):
    """rows: elenco di (punto, verso, normale, lunghezza, larghezza, colore(t))."""
    bm = bmesh.new()
    layer = bm.verts.layers.float_color.new("Col")
    for at, along, normal, length, width, color in rows:
        feather(bm, at, along, normal, length, width, layer, color, sharp=sharp)
    m = bpy.data.meshes.new(name)
    bm.to_mesh(m)
    bm.free()
    o = link(name, smooth(m), mat)
    s = o.modifiers.new("s", "SOLIDIFY")
    s.thickness = 0.015
    return o


def on_skin(o, at, toward):
    """Il punto della pelle partendo da `at` verso `toward`, con la normale."""
    bvh = BVHTree.FromPolygons([v.co for v in o.data.vertices], [p.vertices[:] for p in o.data.polygons])
    hit = bvh.ray_cast(V(at), V(toward).normalized())
    return (hit[0], hit[1]) if hit[0] else (V(at), V(toward))


def smile(o, pts, r, mat, lift=0.0):
    """Una riga di bocca appoggiata sulla pelle: i punti si proiettano verso +Y."""
    bvh = BVHTree.FromPolygons([v.co for v in o.data.vertices], [p.vertices[:] for p in o.data.polygons])
    out = []
    for x, y, z in pts:
        hit = bvh.ray_cast(V((x, y, z)), V((0, 1, 0)))
        p = hit[0] + V((0, -lift, 0)) if hit[0] else V((x, y, z))
        out.append((*p, r))
    out[0] = (*out[0][:3], r * 0.5)
    out[-1] = (*out[-1][:3], r * 0.5)
    return tube("mouth", out, mat)


# ---------------------------------------------------------------- foto

def light(kind, at, target, energy, color, size):
    d = bpy.data.lights.new("LGT", kind)
    d.energy, d.color = energy, rgb(color)
    if kind == "AREA":
        d.size = size
    o = bpy.data.objects.new("LGT", d)
    bpy.context.scene.collection.objects.link(o)
    o.location = at
    o.rotation_euler = (V(target) - V(at)).to_track_quat("-Z", "Y").to_euler()


def gpu():
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "HIP", "CUDA"):
        try:
            prefs.compute_device_type = kind
            prefs.get_devices()
            if any(x.type == kind for x in prefs.devices):
                for x in prefs.devices:
                    x.use = x.type == kind
                s.cycles.device = "GPU"
                break
        except TypeError:
            pass


def shoot(path, eye_at, target, lens, rim, rim_power=1.0, size=1024, samples=128, ambient=0.55):
    s = bpy.context.scene
    d = bpy.data.cameras.new("CAM")
    d.lens = lens
    c = bpy.data.objects.new("CAM", d)
    s.collection.objects.link(c)
    c.location = eye_at
    c.rotation_euler = (V(target) - V(eye_at)).to_track_quat("-Z", "Y").to_euler()
    s.camera = c
    light("AREA", (-4.5, -6, 7), target, 900, "fff0dc", 3.5)
    light("AREA", (6, -5, 2.5), target, 230, "bcd4ff", 5)
    light("AREA", (-4.5, 4.5, 4), target, 900 * rim_power, rim, 2)
    light("AREA", (4.8, 4, 3.4), target, 1100 * rim_power, rim, 2)
    w = bpy.data.worlds.new("W")
    s.world = w
    w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value = (0.75, 0.8, 1.0, 1)
    bg.inputs[1].default_value = ambient
    gpu()
    s.cycles.samples = samples
    s.cycles.use_denoising = True
    s.render.film_transparent = True
    s.render.resolution_x = s.render.resolution_y = size
    s.render.resolution_percentage = 100
    s.view_settings.view_transform = "Standard"
    s.render.image_settings.file_format = "PNG"
    s.render.image_settings.color_mode = "RGBA"
    s.render.filepath = path
    bpy.ops.render.render(write_still=True)
