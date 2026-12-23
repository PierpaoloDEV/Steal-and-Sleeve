"""Il personaggio segnaposto: il primo commesso (#95), oggi la base di clienti, Banda, incappucciati e
giocatore finché non hanno il loro modello (#138). Nello stile cartoon, sullo scheletro condiviso e con le
animazioni comuni di `character.py`: corpo a fagiolo, grembiule e cappellino del colore del
negozio (`fabric_shop`), camicia crema, pantaloni blu, scarpe scure, nasone e faccia dipinta
dallo shader della pelle (`skin`). Il telefono sta nella mano destra (`Phone`).

Le forme sono quelle del prototipo approvato (#90), alto 1,67 m; il modello finale è scalato
di `SCALE` perché gli occhi stiano a 1,62 m, l'altezza del cono visivo (`Clerk.EYES_HEIGHT`).
Lancio: blender -b -P blender/models/plain_person.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import bmesh  # noqa: E402
import bpy  # noqa: E402

import character  # noqa: E402
import pipeline  # noqa: E402

EYES = 1.62
SCALE = EYES / (character.NECK + 0.255)  # 0,255: gli occhi sopra il collo (skin.gdshader)

pipeline.empty_scene()
rbox, ball, capsule = pipeline.rbox, pipeline.ball, pipeline.capsule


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
    return obj


def part(obj, rule, nose=False):
    """Una parte del corpo: UV della pelle e pesi sullo scheletro."""
    face_uv(obj, nose)
    character.bind(obj, rule)
    return obj


def side_of(co):
    return "l" if co.x > 0 else "r"


def legs(co):
    s = side_of(co)
    return character.limb(co.z, "thigh_" + s, "shin_" + s, 0.25, 0.06)


def arms(co):
    s = side_of(co)
    return character.limb(co.z, "upper_arm_" + s, "forearm_" + s, 0.88, 0.06)


def trunk(co):
    return character.limb(co.z, "spine", "hips", 0.82, 0.12)


parts = []
for s in (-1, 1):
    parts.append(part(rbox((0.13, 0.25, 0.09), (s * 0.1, -0.035, 0.045), 0.04, "rubber_dark"),
                      lambda co: {"foot_" + side_of(co): 1.0}))
    parts.append(part(capsule(0.075, 0.28, (s * 0.1, 0, 0.29), "fabric_pants"), legs))

torso = capsule(0.27, 0.36, (0, 0, 0.78), "fabric_shirt", squash_y=0.85)
pipeline.cut(torso, 2, [0.5 + i * 0.04 for i in range(17)])
pipeline.cut(torso, 0, [-0.13, 0.13])
apron = pipeline.shell(torso, 1.03, lambda c: c.y < -0.02 and (c.z < 0.9 or (abs(c.x) < 0.13 and c.z < 1.12)),
                       "fabric_shop", 0.008)
stripe = pipeline.shell(torso, 1.045, lambda c: c.y < -0.02 and 0.62 < c.z < 0.67, "fabric_cream", 0.006)
badge = rbox((0.09, 0.02, 0.045), (0.11, -0.245, 0.93), 0.008, "plastic_glossy_yellow", rot=(-8, 0, 0))
for obj in (torso, apron, stripe, badge):
    parts.append(part(obj, trunk))

for s in (-1, 1):
    parts.append(part(capsule(0.065, 0.32, (s * 0.315, 0, 0.9), "fabric_shirt", rot=(0, s * -8, 0)), arms))
    parts.append(part(ball((0.075, 0.075, 0.08), (s * 0.34, -0.01, 0.66), "skin"),
                      lambda co: {"hand_" + side_of(co): 1.0}))

# Testa: cranio di pelle (la faccia è dello shader), nasone, cappellino con la visiera.
head_c = 1.42
parts.append(part(ball((0.22, 0.2, 0.21), (0, 0, head_c), "skin"), "head"))
parts.append(part(ball((0.055, 0.06, 0.05), (0, -0.215, head_c - 0.06), "skin"), "head", nose=True))
dome = ball((0.235, 0.215, 0.21), (0, 0, head_c + 0.02), "fabric_shop")
bm = bmesh.new()
bm.from_mesh(dome.data)
bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < head_c + 0.115], context="VERTS")
bm.to_mesh(dome.data)
bm.free()
solid = dome.modifiers.new("solid", "SOLIDIFY")
solid.thickness = 0.015
pipeline._activate(dome)
bpy.ops.object.modifier_apply(modifier=solid.name)
parts.append(part(dome, "head"))
parts.append(part(rbox((0.3, 0.22, 0.024), (0, -0.27, head_c + 0.12), 0.011, "fabric_shop", rot=(-8, 0, 0)), "head"))
parts.append(part(ball((0.022, 0.022, 0.015), (0, 0, head_c + 0.235), "fabric_shop"), "head"))

body = pipeline.join(parts, "clerk")

# Il telefono nella mano destra, con lo schermo verso il palmo.
phone = pipeline.join([
    rbox((0.07, 0.014, 0.13), (-0.33, -0.075, 0.63), 0.006, "plastic_dark"),
    rbox((0.058, 0.004, 0.11), (-0.33, -0.083, 0.63), 0.002, "emissive_screen"),
], "Phone")

for obj in (body, phone):
    obj.scale = (SCALE, SCALE, SCALE)
    pipeline._activate(obj)
    bpy.ops.object.transform_apply(scale=True)

rig = character.armature(SCALE)
character.attach(body, rig)
character.attach_to_bone(phone, rig, "hand_r")
character.add_animations(rig, SCALE)

character.export(
    pipeline.path("assets", "models", "plain_person.glb"),
    pipeline.path("blender", "models", "plain_person.blend"),
)
