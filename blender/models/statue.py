"""La Statua d'oro del giocatore (SPEC §9.8, #146): è il ladro di `player.glb`, messo in posa col braccio
alto e una carta in mano, tutto d'oro e alto un metro. Poi la basetta del marciapiede e la rotatoria col
piedistallo. Se il giocatore cambia aspetto basta rilanciare lo script.
Lancio: blender -b -P blender/models/statue.py [-- statue plinth monument]
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import bpy  # noqa: E402
import goal_kit as kit  # noqa: E402
import pipeline  # noqa: E402
from goal_kit import Sculpt  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

BUDGET = 5000
GOLD, MARBLE, GREY = "metal_gold", "stone_white", "stone_grey"
# osso → giri (asse di Blender, gradi) attorno alla sua testa, in ordine dal tronco alle mani
POSE = (("spine", (("Z", -8),)), ("head", (("Z", 14), ("X", -8))),
        ("thigh_l", (("Y", -9),)), ("thigh_r", (("Y", 9),)),
        ("upper_arm_r", (("Y", 148), ("X", 8))), ("forearm_r", (("Y", 18),)),
        ("upper_arm_l", (("Y", -48), ("X", 14))), ("forearm_l", (("Y", 104),)), ("hand_l", (("Y", 18),)))


def statue():
    pipeline.empty_scene()
    bpy.ops.import_scene.gltf(filepath=pipeline.path("assets", "models", "player.glb"))
    rig = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    if rig.animation_data:
        rig.animation_data_clear()
    for bone in rig.pose.bones:
        bone.matrix_basis = Matrix.Identity(4)
    for name, turns in POSE:
        bone = rig.pose.bones[name]
        for axis, angle in turns:
            bpy.context.view_layer.update()
            head = Matrix.Translation(bone.head)
            bone.matrix = head @ Matrix.Rotation(math.radians(angle), 4, axis) @ head.inverted() @ bone.matrix
    bpy.context.view_layer.update()
    graph = bpy.context.evaluated_depsgraph_get()
    source = bpy.data.objects["Body"]
    body = source.evaluated_get(graph)
    mesh = bpy.data.meshes.new_from_object(body, depsgraph=graph)
    mesh.transform(source.matrix_world)
    hand = rig.matrix_world @ rig.pose.bones["hand_r"].tail
    thief = bpy.data.objects.new("Statue", mesh)
    for old in list(bpy.data.objects):
        if old != thief:
            bpy.data.objects.remove(old)
    bpy.context.scene.collection.objects.link(thief)
    gold = bpy.data.materials.get(GOLD) or bpy.data.materials.new(GOLD)
    mesh.materials.clear()
    mesh.materials.append(gold)
    mesh.polygons.foreach_set("material_index", [0] * len(mesh.polygons))
    bpy.context.view_layer.objects.active = thief
    weld = thief.modifiers.new("Weld", "WELD")
    weld.merge_threshold = 0.0005
    thin = thief.modifiers.new("Thin", "DECIMATE")
    thin.ratio = 4500 / max(1, sum(len(p.vertices) - 2 for p in mesh.polygons))
    with bpy.context.temp_override(object=thief, active_object=thief, selected_objects=[thief]):
        bpy.ops.object.modifier_apply(modifier="Weld")
        bpy.ops.object.modifier_apply(modifier="Thin")
        thief.select_set(True)
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(50))
    # la carta, tenuta in alto (coordinate di Godot: y su, z avanti)
    card = Sculpt(1)
    with card.at(hand.x, hand.z, -hand.y + 0.03, rz=12):
        card.box(0, 0.13, 0, 0.27, 0.38, 0.035, GOLD, 0.012)
        card.ring(kit.rect(0.23, 0.34, 0, -0.04), kit.rect(0.18, 0.29, 0, -0.015), 0.015, 0.03, GOLD, 0.004)
        with card.at(0, 0.13, 0):
            card.prism(kit.star(0.075), 0.015, 0.035, GOLD, caps="b")
    held = card.build("Card")
    with bpy.context.temp_override(object=thief, active_object=thief, selected_objects=[thief, held], selected_editable_objects=[thief, held]):
        bpy.ops.object.join()
    points = [v.co for v in thief.data.vertices]
    low, high = min(p.z for p in points), max(p.z for p in points)
    feet = [p for p in points if p.z < low + 0.12]
    middle = Vector((sum(p.x for p in feet) / len(feet), sum(p.y for p in feet) / len(feet), low))
    thief.data.transform(Matrix.Scale(1.0 / (high - low), 4) @ Matrix.Translation(-middle))
    thief.data.validate()
    total = pipeline.triangles()
    print("  Statue %d triangoli" % total)
    if total > BUDGET:
        raise SystemExit("statue: %d triangoli, il budget è %d" % (total, BUDGET))
    pipeline.export(pipeline.path("assets", "models", "statue.glb"), pipeline.path("blender", "models", "statue.blend"))


def plinth():
    s = Sculpt(2)
    s.slab(0, 0, 0, 0.9, 0.1, 0.9, GREY, 0.03, skip="-y")
    s.slab(0, 0.09, 0, 0.78, 0.17, 0.78, MARBLE, 0.03)
    s.slab(0, 0.25, 0, 0.84, 0.05, 0.84, GOLD, 0.015)
    s.box(0, 0.175, 0.395, 0.4, 0.1, 0.03, GOLD, 0.012, skip="-z")
    for x in (-0.33, 0.33):
        s.ball(x, 0.175, 0.39, 0.03, GOLD, 7, 5)
    kit.export("statue_plinth", {"Plinth": s}, BUDGET)


def roundabout():
    s = Sculpt(3)
    # il cordolo a conci, il prato bombato e i fiori
    n = 24
    for i in range(n):
        a = 2 * math.pi * i / n
        s.box(math.cos(a) * 2.32, 0.1, math.sin(a) * 2.32, 0.28, 0.24, 0.59, MARBLE if i % 2 else "paint_tomato", 0.04, ry=-math.degrees(a), skip="-y")
    s.lathe([(2.24, 0.1), (2.1, 0.17), (1.5, 0.24), (0, 0.26)], 0, 0, 0, "plastic_leaf", 24, smooth=60)
    flowers = ("plastic_red", "plastic_glossy_yellow", "plastic_white", "plastic_pink")
    for i in range(28):
        a = 2 * math.pi * i / 28
        s.ball(math.cos(a) * 1.98, 0.24, math.sin(a) * 1.98, 0.095, flowers[i % 4], 6, 4)
        if i % 2 == 0:
            s.ball(math.cos(a + 0.11) * 1.8, 0.27, math.sin(a + 0.11) * 1.8, (0.15, 0.13, 0.15), "plastic_green", 6, 4, lumpy=0.08)
    return s


def pedestal():
    s = Sculpt(4)
    s.slab(0, 0, 0, 2.2, 0.3, 2.2, GREY, 0.05, skip="-y")
    s.slab(0, 0.29, 0, 2.06, 0.14, 2.06, GOLD, 0.03)
    s.slab(0, 0.42, 0, 1.94, 1.12, 1.94, MARBLE, 0.05)
    s.slab(0, 1.52, 0, 2.06, 0.12, 2.06, GOLD, 0.03)
    s.slab(0, 1.63, 0, 2.2, 0.22, 2.2, MARBLE, 0.05)
    for ry in (90, -90):
        with s.at(0, 0, 0, ry=ry):  # la targa, dove stanno le scritte
            s.ring(kit.rect(1.68, 0.74, 0, 0.73), kit.rect(1.54, 0.6, 0, 0.8), 0.96, 1.01, GOLD, 0.015)
            s.box(0, 1.1, 0.975, 1.54, 0.6, 0.015, "paper_cream", 0, skip="-z")
    for ry in (0, 180):
        with s.at(0, 1.0, 0, ry=ry):  # le corone d'alloro con la stella
            s.prism(kit.star(0.24), 0.965, 1.02, GOLD, bevel=0.015, caps="b")
            for side in (-1, 1):
                for i in range(7):
                    a = math.radians(-80 + i * 25)
                    s.ball(side * math.cos(a) * 0.4, math.sin(a) * 0.4, 0.985, (0.05, 0.1, 0.03), GOLD, 6, 4)
    for x in (-1, 1):
        for z in (-1, 1):
            s.box(x * 0.93, 0.98, z * 0.93, 0.16, 1.1, 0.16, GREY, 0.04)
    return s


if __name__ == "__main__":
    asked = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["statue", "plinth", "monument"]
    if "statue" in asked:
        statue()
    if "plinth" in asked:
        plinth()
    if "monument" in asked:
        kit.export("statue_roundabout", {"Roundabout": roundabout()}, BUDGET)
        kit.export("statue_pedestal", {"Pedestal": pedestal()}, BUDGET)
