"""PROTOTIPO USA E GETTA (#90): modelli in stile cartoon smussato.

Lancio: blender -b -P prototypes/cartoon_style/blender/build.py
Esporta in prototypes/cartoon_style/models/: clerk, shelf, pack, counter, room.
Ogni parte ha un materiale vero (plastica, tessuto, legno, metallo), niente palette.
"""

import math
import os

import bmesh
import bpy
from mathutils import Euler, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, "..", "models"))
os.makedirs(OUT, exist_ok=True)

SHOP = "#2f9c8c"  # colore del negozio (verde acqua)
STATS = []


def lin(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


def mat(name, col, rough=0.6, metal=0.0, emit=None, strength=0.0, coat=0.0):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    try:
        m.use_nodes = True
    except Exception:
        pass
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (*lin(col), 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if coat:
        b.inputs["Coat Weight"].default_value = coat
    if emit:
        b.inputs["Emission Color"].default_value = (*lin(emit), 1)
        b.inputs["Emission Strength"].default_value = strength
    return m


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def activate(o):
    for s in bpy.context.selected_objects:
        s.select_set(False)
    bpy.context.view_layer.objects.active = o
    o.select_set(True)


def finish(o, angle=35):
    activate(o)
    for m in list(o.modifiers):
        bpy.ops.object.modifier_apply(modifier=m.name)
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(angle))
    return o


def place(o, loc, rot):
    o.rotation_euler = Euler([math.radians(a) for a in rot])
    o.location = loc
    activate(o)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)


def rbox(size, loc, r, m, segs=3, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1)
    o = bpy.context.active_object
    o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    if r > 0:
        b = o.modifiers.new("bevel", "BEVEL")
        b.width = r
        b.segments = segs
        b.use_clamp_overlap = True
    o.data.materials.append(m)
    finish(o)
    place(o, loc, rot)
    return o


def ball(scale, loc, m, seg=32, rings=16, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=rings, radius=1)
    o = bpy.context.active_object
    o.scale = scale
    bpy.ops.object.transform_apply(scale=True)
    o.data.materials.append(m)
    o.data.shade_smooth()
    place(o, loc, rot)
    return o


def capsule(r, length, loc, m, rot=(0, 0, 0), sy=1.0, seg=24, rings=12):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=rings, radius=r)
    o = bpy.context.active_object
    bm = bmesh.new()
    bm.from_mesh(o.data)
    for v in bm.verts:
        if v.co.z > 1e-4:
            v.co.z += length / 2
        elif v.co.z < -1e-4:
            v.co.z -= length / 2
        v.co.y *= sy
    bm.to_mesh(o.data)
    bm.free()
    o.data.materials.append(m)
    o.data.shade_smooth()
    place(o, loc, rot)
    return o


def cyl(r, h, loc, m, bevel=0.0, verts=32, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=h)
    o = bpy.context.active_object
    if bevel:
        b = o.modifiers.new("bevel", "BEVEL")
        b.width = bevel
        b.segments = 3
        b.use_clamp_overlap = True
    o.data.materials.append(m)
    finish(o, 40)
    place(o, loc, rot)
    return o


def cut(o, axis, values):
    """Taglia la mesh con piani perpendicolari ad `axis`: servono bordi dove finisce un grembiule."""
    bm = bmesh.new()
    bm.from_mesh(o.data)
    no = Vector([1.0 if i == axis else 0.0 for i in range(3)])
    for v in values:
        co = Vector((0, 0, 0))
        co[axis] = v
        geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
        bmesh.ops.bisect_plane(bm, geom=geom, plane_co=co, plane_no=no)
    bm.to_mesh(o.data)
    bm.free()


def shell(src, grow, keep, m, thick=0.01):
    """Copia ingrandita di `src`, solo le facce dove keep(centro) è vero: grembiuli, visiere."""
    o = src.copy()
    o.data = src.data.copy()
    o.data.materials.clear()
    o.data.materials.append(m)
    bpy.context.collection.objects.link(o)
    c = Vector(src.location)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    center = sum((v.co for v in bm.verts), Vector()) / len(bm.verts)
    for v in bm.verts:
        v.co = center + (v.co - center) * grow
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if not keep(f.calc_center_median())], context="FACES")
    bm.to_mesh(o.data)
    bm.free()
    if thick:
        s = o.modifiers.new("solid", "SOLIDIFY")
        s.thickness = thick
        s.offset = 1
        finish(o, 60)
    return o


def join(objs, name):
    activate(objs[0])
    for o in objs[1:]:
        o.select_set(True)
    bpy.ops.object.join()
    o = bpy.context.active_object
    o.name = name
    o.data.name = name
    return o


def set_origin(o, p):
    bpy.context.scene.cursor.location = p
    activate(o)
    bpy.ops.object.origin_set(type="ORIGIN_CURSOR")


def parent(child, par):
    child.parent = par
    child.matrix_parent_inverse = par.matrix_world.inverted()


def export(name):
    tris = 0
    for o in bpy.data.objects:
        if o.type == "MESH":
            tris += sum(len(p.vertices) - 2 for p in o.data.polygons)
    mats = len([m for m in bpy.data.materials if m.users])
    STATS.append((name, tris, mats))
    for o in bpy.data.objects:
        o.select_set(True)
    bpy.ops.export_scene.gltf(
        filepath=os.path.join(OUT, name + ".glb"),
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=True,
    )


# --- materiali condivisi (la "libreria" che sostituirebbe la palette) ---
def materials():
    return {
        "skin": mat("skin", "#f2c29b", 0.55),
        "nose": mat("nose", "#f0a084", 0.5),
        "shirt": mat("shirt_fabric", "#ece6d6", 0.9),
        "apron": mat("apron_fabric", SHOP, 0.85),
        "stripe": mat("stripe_fabric", "#fff4dc", 0.85),
        "pants": mat("pants_fabric", "#3d4a6e", 0.9),
        "shoe": mat("shoe_rubber", "#33303b", 0.7),
        "cap": mat("cap_fabric", SHOP, 0.8),
        "badge": mat("badge_plastic", "#ffd23f", 0.25, coat=0.5),
        "visor": mat("visor", "#151a28", 0.12, 0.3),
        "wood": mat("wood_light", "#d8a06a", 0.55),
        "wood_dark": mat("wood_dark", "#8a5a3b", 0.45, coat=0.4),
        "paint": mat("painted_wood", SHOP, 0.45),
        "cream": mat("plastic_cream", "#f4ead2", 0.3, coat=0.3),
        "dark": mat("plastic_dark", "#3a3644", 0.4),
        "metal": mat("metal_steel", "#c8ccd4", 0.3, 1.0),
        "gold": mat("metal_gold", "#e6c069", 0.25, 1.0),
        "screen": mat("screen", "#0f2a22", 0.2, emit="#6ff2b0", strength=3.0),
        "peg": mat("pegboard", "#efe0c2", 0.8),
        "foil": mat("pack_foil", "#d94a3c", 0.28, 0.85),
        "label": mat("pack_label", "#fffaf0", 0.5),
        "plaster": mat("wall_plaster", "#f2e3cb", 0.95),
        "wainscot": mat("wall_wainscot", "#5e8f7c", 0.5),
        "trim": mat("trim_cream", "#fbf3e1", 0.4),
        "floor": mat("floor", "#e8dcc4", 0.4),
        "ceiling": mat("ceiling", "#fbf6ec", 0.95),
        "glass": mat("glass", "#cfe8ff", 0.05, emit="#eaf6ff", strength=1.5),
    }


# --- commesso: corpo a fagiolo, testa con visiera, cappellino ---
def build_clerk():
    reset()
    M = materials()
    body_parts = []
    for s in (-1, 1):
        body_parts.append(rbox((0.13, 0.25, 0.09), (s * 0.1, -0.035, 0.045), 0.04, M["shoe"]))
        body_parts.append(capsule(0.075, 0.28, (s * 0.1, 0, 0.29), M["pants"]))
    torso = capsule(0.27, 0.36, (0, 0, 0.78), M["shirt"], sy=0.85)
    cut(torso, 2, [0.5 + i * 0.04 for i in range(17)])
    cut(torso, 0, [-0.13, 0.13])
    body_parts.append(torso)
    body_parts.append(shell(torso, 1.03, lambda c: c.y < -0.02 and (c.z < 0.9 or (abs(c.x) < 0.13 and c.z < 1.12)), M["apron"], 0.008))
    body_parts.append(shell(torso, 1.045, lambda c: c.y < -0.02 and 0.62 < c.z < 0.67, M["stripe"], 0.006))
    body_parts.append(rbox((0.09, 0.02, 0.045), (0.11, -0.245, 0.93), 0.008, M["badge"], rot=(-8, 0, 0)))
    for s in (-1, 1):
        body_parts.append(capsule(0.065, 0.32, (s * 0.315, 0, 0.9), M["shirt"], rot=(0, s * -8, 0)))
        body_parts.append(ball((0.075, 0.075, 0.08), (s * 0.34, -0.01, 0.66), M["skin"]))
    body = join(body_parts, "clerk")

    head_c = 1.42
    skull = ball((0.22, 0.2, 0.21), (0, 0, head_c), M["skin"])
    visor = shell(
        skull, 1.04,
        lambda c: c.y < -0.08 and head_c - 0.02 < c.z < head_c + 0.11,
        M["visor"], 0.012,
    )
    visor.name = "visor"
    # UV proiettate dal davanti: u = destra/sinistra, v = basso/alto della fascia
    uv = visor.data.uv_layers.active or visor.data.uv_layers.new()
    for loop in visor.data.loops:
        co = visor.data.vertices[loop.vertex_index].co
        uv.data[loop.index].uv = ((co.x + 0.2) / 0.4, (co.z - (head_c - 0.03)) / 0.15)
    head_parts = [skull]
    head_parts.append(ball((0.055, 0.06, 0.05), (0, -0.215, head_c - 0.06), M["nose"]))
    dome = ball((0.235, 0.215, 0.21), (0, 0, head_c + 0.02), M["cap"])
    bm = bmesh.new()
    bm.from_mesh(dome.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < head_c + 0.115], context="VERTS")
    bm.to_mesh(dome.data)
    bm.free()
    s = dome.modifiers.new("solid", "SOLIDIFY")
    s.thickness = 0.015
    finish(dome, 60)
    head_parts.append(dome)
    head_parts.append(rbox((0.3, 0.22, 0.024), (0, -0.27, head_c + 0.12), 0.011, M["cap"], rot=(-8, 0, 0)))
    head_parts.append(ball((0.022, 0.022, 0.015), (0, 0, head_c + 0.235), M["cap"]))
    head = join(head_parts, "head")
    set_origin(head, (0, 0, 1.2))
    set_origin(visor, (0, 0, 1.2))
    parent(head, body)
    parent(visor, head)
    export("clerk")


# --- scaffale da parete: legno smussato, pannello forato, insegna ---
def build_shelf():
    reset()
    M = materials()
    W, D, H = 1.2, 0.42, 1.85
    p = []
    for s in (-1, 1):
        p.append(rbox((0.05, D, H), (s * (W - 0.05) / 2, 0, H / 2), 0.018, M["wood"]))
    p.append(rbox((W - 0.1, 0.03, H - 0.1), (0, D / 2 - 0.02, H / 2), 0.008, M["peg"]))
    p.append(rbox((W - 0.06, D - 0.04, 0.1), (0, 0, 0.05), 0.02, M["dark"]))
    for z in (0.12, 0.55, 0.98, 1.41):
        p.append(rbox((W - 0.1, D - 0.05, 0.03), (0, -0.01, z - 0.015), 0.01, M["wood"]))
        p.append(rbox((W - 0.1, 0.02, 0.04), (0, -D / 2 + 0.02, z + 0.005), 0.008, M["trim"]))
    p.append(rbox((W + 0.04, 0.08, 0.22), (0, -0.05, H + 0.1), 0.035, M["paint"]))
    p.append(rbox((W - 0.02, 0.09, 0.03), (0, -0.05, H + 0.04), 0.01, M["trim"]))
    join(p, "shelf")
    export("shelf")


def build_pack():
    reset()
    M = materials()
    p = [rbox((0.11, 0.022, 0.16), (0, 0, 0.08), 0.009, M["foil"])]
    for z in (0.006, 0.154):
        p.append(rbox((0.116, 0.01, 0.016), (0, 0, z), 0.004, M["foil"], segs=2))
    p.append(rbox((0.112, 0.024, 0.045), (0, 0, 0.1), 0.006, M["label"], segs=2))
    join(p, "pack")
    export("pack")


def build_counter():
    reset()
    M = materials()
    p = [
        rbox((1.6, 0.6, 0.9), (0, 0, 0.5), 0.04, M["paint"]),
        rbox((1.56, 0.56, 0.1), (0, 0.01, 0.05), 0.02, M["dark"]),
        rbox((1.72, 0.72, 0.06), (0, 0, 0.98), 0.025, M["wood_dark"]),
        rbox((1.62, 0.02, 0.07), (0, -0.3, 0.72), 0.01, M["trim"]),
        rbox((1.62, 0.02, 0.025), (0, -0.3, 0.62), 0.008, M["trim"]),
    ]
    # registratore di cassa
    p.append(rbox((0.42, 0.34, 0.12), (0.42, 0.05, 1.07), 0.035, M["cream"]))
    for i in range(3):
        for j in range(3):
            p.append(rbox((0.05, 0.05, 0.025), (0.33 + i * 0.065, -0.03 + j * 0.06, 1.135), 0.01, M["dark"], segs=2))
    p.append(rbox((0.08, 0.17, 0.025), (0.57, 0.03, 1.135), 0.01, M["badge"], segs=2))
    p.append(rbox((0.36, 0.09, 0.2), (0.42, 0.16, 1.24), 0.03, M["cream"], rot=(-18, 0, 0)))
    p.append(rbox((0.27, 0.01, 0.11), (0.42, 0.112, 1.255), 0.004, M["screen"], segs=2, rot=(-18, 0, 0)))
    # campanello
    p.append(cyl(0.07, 0.02, (-0.5, -0.05, 1.02), M["dark"], 0.006))
    bell = ball((0.06, 0.06, 0.05), (-0.5, -0.05, 1.03), M["gold"])
    bm = bmesh.new()
    bm.from_mesh(bell.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < 1.029], context="VERTS")
    bm.to_mesh(bell.data)
    bm.free()
    p.append(bell)
    p.append(ball((0.012, 0.012, 0.012), (-0.5, -0.05, 1.085), M["gold"], seg=12, rings=8))
    join(p, "counter")
    export("counter")


# --- angolo di negozio: pavimento, due pareti con boiserie, finestra, soffitto ---
def build_room():
    reset()
    M = materials()
    H = 3.2
    p = [rbox((8, 8, 0.1), (0, 0, -0.05), 0, M["floor"])]
    p[0].name = "floor"
    walls = []
    walls.append(rbox((8, 0.2, H), (0, 3.1, H / 2), 0, M["plaster"]))
    # parete sinistra con la finestra (y da -1 a 1, z da 0.9 a 2.4)
    walls.append(rbox((0.2, 3.0, H), (-4.1, -2.5, H / 2), 0, M["plaster"]))
    walls.append(rbox((0.2, 2.2, H), (-4.1, 2.1, H / 2), 0, M["plaster"]))
    walls.append(rbox((0.2, 2.0, 0.9), (-4.1, 0, 0.45), 0, M["plaster"]))
    walls.append(rbox((0.2, 2.0, H - 2.4), (-4.1, 0, (H + 2.4) / 2), 0, M["plaster"]))
    walls.append(rbox((8.4, 8.4, 0.15), (0, 0, H + 0.075), 0, M["ceiling"]))
    # boiserie, battiscopa e cornice
    walls.append(rbox((7.9, 0.05, 1.0), (0, 2.985, 0.5), 0.01, M["wainscot"]))
    walls.append(rbox((7.9, 0.07, 0.05), (0, 2.975, 1.02), 0.02, M["trim"]))
    walls.append(rbox((7.9, 0.08, 0.1), (0, 2.97, 0.05), 0.02, M["trim"]))
    for y0, y1 in ((-4.0, -1.1), (1.1, 3.0)):
        L = y1 - y0
        c = (y0 + y1) / 2
        walls.append(rbox((0.05, L, 1.0), (-3.985, c, 0.5), 0.01, M["wainscot"]))
        walls.append(rbox((0.07, L, 0.05), (-3.975, c, 1.02), 0.02, M["trim"]))
        walls.append(rbox((0.08, L, 0.1), (-3.97, c, 0.05), 0.02, M["trim"]))
    # pannelli della boiserie sul fondo
    for i in range(9):
        walls.append(rbox((0.7, 0.03, 0.6), (-3.5 + i * 0.85, 2.96, 0.52), 0.02, M["wainscot"]))
    # telaio della finestra
    fr = M["trim"]
    walls.append(rbox((0.26, 2.12, 0.08), (-4.0, 0, 0.9), 0.025, fr))
    walls.append(rbox((0.26, 2.12, 0.08), (-4.0, 0, 2.4), 0.025, fr))
    for y in (-1.02, 0, 1.02):
        walls.append(rbox((0.24, 0.07, 1.5), (-4.0, y, 1.65), 0.02, fr))
    walls.append(rbox((0.22, 2.0, 0.05), (-4.0, 0, 1.65), 0.015, fr))
    walls.append(rbox((0.34, 2.3, 0.06), (-3.92, 0, 0.86), 0.025, fr))
    join(walls, "walls")
    # lampade a soffitto
    lamps = []
    for x in (-1.5, 1.5):
        lamps.append(cyl(0.01, 0.5, (x, 0.5, H - 0.25), M["dark"]))
        shade = ball((0.28, 0.28, 0.2), (x, 0.5, H - 0.5), M["paint"])
        bm = bmesh.new()
        bm.from_mesh(shade.data)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < H - 0.52], context="VERTS")
        bm.to_mesh(shade.data)
        bm.free()
        s = shade.modifiers.new("solid", "SOLIDIFY")
        s.thickness = 0.015
        finish(shade, 60)
        lamps.append(shade)
        lamps.append(ball((0.08, 0.08, 0.08), (x, 0.5, H - 0.5), mat("bulb", "#fff3d6", 0.3, emit="#fff0c8", strength=6.0)))
    join(lamps, "lamps")
    export("room")


build_clerk()
build_shelf()
build_pack()
build_counter()
build_room()
print("STATS name, triangoli, materiali")
for s in STATS:
    print("STATS", *s)
