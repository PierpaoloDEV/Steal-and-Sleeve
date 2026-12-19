"""Scheletro e animazioni condivisi da tutti i personaggi (guida di stile §2, `blender/README.md`).

Ogni personaggio è una mesh sola pesata su questo scheletro di 16 ossa, con le stesse
animazioni: chi ne aggiunge uno nuovo cambia solo le forme (vedi `models/clerk.py`).
Le giunture sono in metri per il personaggio di riferimento, alto 1,67 m prima della scala:
`armature(scale)` le ingrandisce per il personaggio vero, le animazioni sono rotazioni e non
dipendono dalla scala (tranne il molleggio della radice, che la segue).

Assi di Blender: X a sinistra del personaggio, −Y davanti, Z in alto.
"""

import math

import bpy
from mathutils import Euler, Quaternion, Vector

FPS = 30

# Nome → (testa, coda, genitore, deforma). Lato sinistro "_l" a +X, destro "_r" a −X.
BONES = {
    "root": ((0, 0, 0), (0, 0, 0.2), None, False),
    "hips": ((0, 0, 0.55), (0, 0, 0.8), "root", True),
    "spine": ((0, 0, 0.8), (0, 0, 1.2), "hips", True),
    "head": ((0, 0, 1.2), (0, 0, 1.6), "spine", True),
}
for _side, _x in (("l", 1), ("r", -1)):
    BONES.update({
        "upper_arm_" + _side: ((_x * 0.3, 0, 1.1), (_x * 0.33, 0, 0.88), "spine", True),
        "forearm_" + _side: ((_x * 0.33, 0, 0.88), (_x * 0.345, 0, 0.69), "upper_arm_" + _side, True),
        "hand_" + _side: ((_x * 0.345, 0, 0.69), (_x * 0.35, 0, 0.6), "forearm_" + _side, True),
        "thigh_" + _side: ((_x * 0.1, 0, 0.5), (_x * 0.1, 0, 0.25), "hips", True),
        "shin_" + _side: ((_x * 0.1, 0, 0.25), (_x * 0.1, 0, 0.06), "thigh_" + _side, True),
        "foot_" + _side: ((_x * 0.1, 0, 0.06), (_x * 0.1, -0.14, 0.04), "shin_" + _side, True),
    })

# Il collo, il perno della testa, nel personaggio di riferimento.
NECK = BONES["head"][0][2]


def joint(name, scale=1.0):
    """La testa dell'osso `name`, già scalata."""
    return Vector(BONES[name][0]) * scale


def armature(scale=1.0, name="armature"):
    """Lo scheletro condiviso, alto `scale` volte quello di riferimento."""
    data = bpy.data.armatures.new(name)
    rig = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(rig)
    for other in bpy.context.selected_objects:
        other.select_set(False)
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    for bone_name, (head, tail, parent, deform) in BONES.items():
        bone = data.edit_bones.new(bone_name)
        bone.head = Vector(head) * scale
        bone.tail = Vector(tail) * scale
        bone.roll = 0.0
        bone.use_deform = deform
        if parent:
            bone.parent = data.edit_bones[parent]
    bpy.ops.object.mode_set(mode="OBJECT")
    for pose_bone in rig.pose.bones:
        pose_bone.rotation_mode = "QUATERNION"
    return rig


def smooth(a, b, x):
    """0 sotto `a`, 1 sopra `b`, morbido in mezzo."""
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def limb(z, upper, lower, joint_z, blend):
    """Pesi di un arto lungo Z: `upper` sopra la giuntura, `lower` sotto, sfumati di `blend`."""
    w = smooth(joint_z - blend, joint_z + blend, z)
    return {upper: w, lower: 1.0 - w}


def bind(obj, rule):
    """Pesa ogni vertice di `obj`: `rule` è il nome di un osso (rigido) o una funzione
    `co → {osso: peso}` sulle coordinate del vertice nel mondo (personaggio di riferimento)."""
    groups = {}
    for vertex in obj.data.vertices:
        co = obj.matrix_world @ vertex.co
        weights = {rule: 1.0} if isinstance(rule, str) else rule(co)
        for bone, w in weights.items():
            if w <= 1e-4:
                continue
            if bone not in groups:
                groups[bone] = obj.vertex_groups.get(bone) or obj.vertex_groups.new(name=bone)
            groups[bone].add([vertex.index], w, "REPLACE")


def attach(obj, rig):
    """Mette la mesh sullo scheletro con il modificatore Armature (i gruppi ci sono già)."""
    obj.parent = rig
    mod = obj.modifiers.new("armature", "ARMATURE")
    mod.object = rig


def attach_to_bone(obj, rig, bone):
    """Un oggetto rigido che segue un osso (il telefono nella mano): in Godot è un
    `BoneAttachment3D`."""
    world = obj.matrix_world.copy()
    obj.parent = rig
    obj.parent_type = "BONE"
    obj.parent_bone = bone
    obj.matrix_world = world


# --- Animazioni ---
#
# Le pose sono rotazioni in gradi attorno agli assi del mondo (X sinistra, Y dietro, Z su),
# relative all'osso padre come se fosse a riposo: "upper_arm_r": (-60, 0, 0) porta il braccio
# destro in avanti di 60°. Un osso che non c'è resta a riposo. Attenti al verso: attorno a X
# un osso che punta in giù (braccia, gambe) va avanti coi gradi negativi, uno che punta in su
# (busto, testa) si piega avanti coi gradi positivi.


def _basis(rig, bone, degrees):
    rest = rig.data.bones[bone].matrix_local.to_quaternion()
    world = Euler([math.radians(d) for d in degrees], "XYZ").to_quaternion()
    return rest.inverted() @ world @ rest


def _key(rig, frame, pose, bob):
    for pose_bone in rig.pose.bones:
        degrees = pose.get(pose_bone.name, (0, 0, 0))
        pose_bone.rotation_quaternion = _basis(rig, pose_bone.name, degrees)
        pose_bone.keyframe_insert("rotation_quaternion", frame=frame)
    root = rig.pose.bones["root"]
    # Il molleggio della radice, in metri del personaggio: la radice punta in su, quindi la
    # sua Y locale è la Z del mondo.
    root.location = Vector((0, bob, 0))
    root.keyframe_insert("location", frame=frame)


def action(rig, name, keys, scale=1.0):
    """Crea l'animazione `name`: `keys` è una lista di (secondi, posa, molleggio in metri).

    L'animazione finisce in una traccia NLA col suo nome, così l'export la porta in Godot.
    """
    rig.animation_data_create()
    act = bpy.data.actions.new(name)
    act.use_fake_user = True
    rig.animation_data.action = act
    for seconds, pose, bob in keys:
        _key(rig, round(seconds * FPS), pose, bob * scale)
    end = round(keys[-1][0] * FPS)
    act.frame_range = (0, end)
    act.use_frame_range = True
    track = rig.animation_data.nla_tracks.new()
    track.name = name
    track.strips.new(name, 0, act)
    track.mute = True
    rig.animation_data.action = None
    return act


def _mirror(pose):
    """La stessa posa con destra e sinistra scambiate (rotazioni attorno a Y e Z invertite)."""
    out = {}
    for bone, (x, y, z) in pose.items():
        if bone.endswith("_l"):
            bone = bone[:-2] + "_r"
        elif bone.endswith("_r"):
            bone = bone[:-2] + "_l"
        out[bone] = (x, -y, -z)
    return out


def _both(pose_l):
    """Una posa del lato sinistro copiata a specchio sul destro."""
    out = dict(pose_l)
    out.update(_mirror({k: v for k, v in pose_l.items() if k.endswith("_l")}))
    return out


# Braccia giù lungo i fianchi, un po' aperte.
ARMS_DOWN = _both({"upper_arm_l": (0, -4, 0), "forearm_l": (-6, 0, 0)})


def _with(base, **bones):
    out = dict(base)
    out.update(bones)
    return out


def add_animations(rig, scale=1.0):
    """Le animazioni comuni (nomi fissi, vedi `blender/README.md`). La testa che gira e guarda
    in basso non è qui: la muove il codice, sopra l'animazione."""
    bpy.context.scene.render.fps = FPS
    # Fermo: respira, le braccia dondolano appena.
    breathe_in = _with(ARMS_DOWN, spine=(2, 0, 0), upper_arm_l=(0, -6, 0), upper_arm_r=(0, 6, 0))
    action(rig, "idle", [(0, ARMS_DOWN, 0), (1.2, breathe_in, 0.006), (2.4, ARMS_DOWN, 0)], scale)

    # Cammina: un ciclo di 1 s sono due passi, 1,5 m alla velocità 1 (vedi README).
    def step(side, sign):
        other = "r" if side == "l" else "l"
        return _with(
            ARMS_DOWN,
            hips=(0, 0, 6 * sign), spine=(3, 0, -9 * sign),
            **{
                "thigh_" + side: (-28, 0, 0), "shin_" + side: (8, 0, 0), "foot_" + side: (10, 0, 0),
                "thigh_" + other: (22, 0, 0), "shin_" + other: (30, 0, 0), "foot_" + other: (-8, 0, 0),
                "upper_arm_" + side: (24, 0, 0), "forearm_" + side: (-4, 0, 0),
                "upper_arm_" + other: (-26, 0, 0), "forearm_" + other: (-22, 0, 0),
            })

    def passing(side):
        other = "r" if side == "l" else "l"
        return _with(ARMS_DOWN, spine=(3, 0, 0), **{
            "thigh_" + side: (0, 0, 0), "thigh_" + other: (-8, 0, 0), "shin_" + other: (45, 0, 0),
        })

    action(rig, "walk", [
        (0.0, step("l", 1), 0.0), (0.25, passing("l"), 0.03),
        (0.5, step("r", -1), 0.0), (0.75, passing("r"), 0.03), (1.0, step("l", 1), 0.0),
    ], scale)

    # Telefono: la mano destra davanti al petto, il pollice che scorre.
    phone = _with(ARMS_DOWN, spine=(4, 0, 0),
                  upper_arm_r=(-28, 0, 14), forearm_r=(-95, 0, 0), hand_r=(10, 0, 0),
                  upper_arm_l=(-20, 0, -18), forearm_l=(-70, 0, 0))
    scroll = _with(phone, hand_r=(18, 0, 6), forearm_r=(-100, 0, 0))
    action(rig, "phone", [(0, phone, 0), (0.6, scroll, 0), (1.0, phone, 0), (2.2, phone, 0.004),
                          (2.6, scroll, 0), (3.0, phone, 0)], scale)

    # Lavora: le mani avanti in basso (la cassa al bancone, lo scaffale da sistemare).
    work = _with(ARMS_DOWN, spine=(10, 0, 0),
                 upper_arm_l=(-35, 0, 0), forearm_l=(-40, 0, 0),
                 upper_arm_r=(-35, 0, 0), forearm_r=(-40, 0, 0))
    work_l = _with(work, forearm_l=(-55, 0, 0), hand_l=(-15, 0, 0))
    work_r = _with(work, forearm_r=(-55, 0, 0), hand_r=(-15, 0, 0))
    action(rig, "work", [(0, work, 0), (0.5, work_l, 0), (1.0, work, 0), (1.5, work_r, 0),
                         (2.0, work, 0)], scale)

    # Sorpresa: un saltello all'indietro, le braccia in su e aperte.
    jump = _with(ARMS_DOWN, spine=(-12, 0, 0), head=(-10, 0, 0),
                 upper_arm_l=(0, -55, 0), forearm_l=(-60, 0, 0),
                 upper_arm_r=(0, 55, 0), forearm_r=(-60, 0, 0),
                 thigh_l=(-10, 0, 0), thigh_r=(-10, 0, 0), shin_l=(20, 0, 0), shin_r=(20, 0, 0))
    action(rig, "surprise", [(0, ARMS_DOWN, 0), (0.12, jump, 0.07), (0.45, jump, 0.02),
                             (0.8, ARMS_DOWN, 0)], scale)

    # Richiamo ("EHI!"): si sporge avanti e punta il dito, l'altra mano sul fianco.
    point = _with(ARMS_DOWN, hips=(0, 0, 8), spine=(10, 0, 8), head=(-8, 0, 0),
                  upper_arm_r=(-85, 0, -10), forearm_r=(-5, 0, 0), hand_r=(-10, 0, 0),
                  upper_arm_l=(0, -30, 0), forearm_l=(-70, 0, 40))
    shake = _with(point, forearm_r=(-20, 0, 0))
    action(rig, "shout", [(0, ARMS_DOWN, 0), (0.15, point, 0.01), (0.35, shake, 0),
                          (0.55, point, 0), (0.75, shake, 0), (1.1, ARMS_DOWN, 0)], scale)

    # Prende per il colletto: braccio destro teso in alto davanti, il sinistro spinge.
    grab = _with(ARMS_DOWN, spine=(-4, 0, 0),
                 upper_arm_r=(-80, 0, -8), forearm_r=(-25, 0, 0), hand_r=(-30, 0, 0),
                 upper_arm_l=(-60, 0, -10), forearm_l=(-30, 0, 0))
    tug = _with(grab, upper_arm_r=(-74, 0, -4), spine=(-7, 0, 4))
    action(rig, "grab", [(0, grab, 0), (0.25, tug, 0.005), (0.5, grab, 0)], scale)


ANIMATIONS = ["idle", "walk", "phone", "work", "surprise", "shout", "grab"]
LOOPING = ["idle", "walk", "phone", "work", "grab"]


def export(glb, blend=None):
    """Esporta personaggio e animazioni (`.glb` senza immagini) e salva il `.blend`."""
    import os
    import pipeline
    os.makedirs(os.path.dirname(glb), exist_ok=True)
    if blend:
        bpy.ops.wm.save_as_mainfile(filepath=blend)
    bpy.ops.export_scene.gltf(
        filepath=glb,
        export_format="GLB",
        export_yup=True,
        export_apply=True,
        export_image_format="NONE",
        export_skins=True,
        export_animations=True,
        export_animation_mode="NLA_TRACKS",
        export_force_sampling=True,
        export_frame_step=1,
        export_texcoords=True,
    )
    print("Esportato", glb, "-", pipeline.triangles(), "triangoli")
