"""Facciate dei negozi, livelli 1–6, e porta (SPEC §3.1 e §12.6, guida di stile §5).

Un `.glb` per livello con tre oggetti: `Wall` il muro coi vani (nelle traverse il codice lo
ridipinge), `Inside` la parete vista da dentro, `Front` vetrine, cornici, fascia e zoccolo nel colore
del livello. Il fronte è −Y, l'origine è a terra al centro del filo della facciata. Dalla facciata
sporgono al massimo 5 cm: insegna, tende e arredo sono in `shop_fronts.py`.
La porta (`shop_door.glb`) ha l'origine sul cardine; `Paint` prende il colore del livello nella scena.
Lancio: blender -b -P blender/models/shop_facades.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pipeline  # noqa: E402
import shop_kit as kit  # noqa: E402
from shop_kit import DOOR_TOP, FASCIA, LEVELS, OUT, box  # noqa: E402

# Le vetrine di ogni livello: centro, base, larghezza, altezza, e com'è divisa. Le tende di
# `shop_fronts.py` stanno sulle stesse.
WINDOWS = {
    1: [(-1.3, 0.62, 3.4, 1.55)],
    2: [(-1.2, 0.5, 6.2, 1.7)],
    3: [(-3.55, 0.56, 4.0, 1.66), (1.15, 0.56, 4.0, 1.66)],
    4: [(-5.1, 0.3, 3.5, 1.95), (-1.3, 0.3, 3.5, 1.95), (2.5, 0.3, 3.5, 1.95)],
    5: [(-7.0, 0.5, 3.1, 1.78), (-3.25, 0.5, 3.1, 1.78), (0.5, 0.5, 3.1, 1.78), (4.25, 0.5, 3.1, 1.78)],
    6: [(-7.7, 0.3, 4.0, 1.98), (-3.4, 0.3, 4.0, 1.98), (0.9, 0.3, 4.0, 1.98), (5.2, 0.3, 4.0, 1.98)],
}
STYLE = {1: dict(mullions=1, transom=True), 2: dict(mullions=2), 3: dict(mullions=1, transom=True),
         4: dict(), 5: dict(mullions=1, arch=True), 6: dict(mullions=1)}
BUDGET = {1: 3000, 2: 3000, 3: 4000, 4: 4500, 5: 5000, 6: 6000}


def facade(level):
    look = LEVELS[level]
    half, top = look["half"], look["top"]
    outer = half + kit.WALL
    d0, d1 = kit.door_span(half)
    openings = [(x - w / 2, x + w / 2, z, z + h) for x, z, w, h in WINDOWS[level]]
    door = (d0, d1, 0, DOOR_TOP)
    wall = kit.wall(-outer, outer, 0, top, 0, kit.RECESS, openings + [door], look["wall"])
    wall.name = wall.data.name = "Wall"
    inside = kit.wall(-outer, outer, 0, top, kit.RECESS, kit.WALL, [door], look["inside"])
    inside.name = inside.data.name = "Inside"

    parts = []
    for i, (x, z, w, h) in enumerate(WINDOWS[level]):
        parts += kit.showcase(x, z, w, h, level, i * 2 + level, **STYLE[level])
    # Lo zoccolo si ferma ai lati della porta; al livello 3 è a scacchi.
    base = 0.3 if level in (4, 6) else 0.42
    for a, b in ((-outer + 0.02, d0 - 0.02), (d1, outer - 0.02)):  # le testate stanno dentro lesene e contorno
        parts.append(box((a + b) / 2, 0, b - a, base, -OUT * 0.7, 0.01, look["plinth"], 0))
        if level == 3:
            n = round((b - a) / 0.42)
            for i in range(0, n, 2):
                s = (b - a) / n
                parts.append(box(a + s * (i + 0.5), 0.02, s - 0.01, base - 0.04, -OUT * 0.85, 0, "paint_cream", 0))
    # Lesene ai bordi, dove cominciano le palazzine, e tra una vetrina e l'altra.
    for side in (-1, 1):
        parts.append(box(side * (outer - 0.11), 0, 0.22, FASCIA[0], -OUT, 0.01, look["paint"] if level != 4 else "paint_steel"))
    row = WINDOWS[level]
    for (x, _, w, _), (x2, _, w2, _) in zip(row, row[1:]):
        gap = (x2 - w2 / 2) - (x + w / 2)
        parts.append(box((x + w / 2 + x2 - w2 / 2) / 2, base, gap * 0.6, FASCIA[0] - base, -OUT, 0.01, look["trim"]))
    # Contorno della porta: dal lato del cardine lascia posto al battente aperto.
    parts.append(box(d0 - 0.075, 0, 0.15, FASCIA[0], -OUT, 0.03, look["trim"]))
    parts.append(box(d1 + 0.115, 0, 0.15, FASCIA[0], -OUT, 0.03, look["trim"]))
    parts.append(box((d0 + d1) / 2, DOOR_TOP, d1 - d0, FASCIA[0] - DOOR_TOP, -OUT, 0.03, look["trim"]))
    # Fascia del colore del negozio e cornice.
    parts.append(box(0, FASCIA[0], 2 * outer, FASCIA[1] - FASCIA[0], -OUT * 0.8, 0.01, look["paint"]))
    parts.append(box(0, FASCIA[0], 2 * outer, 0.06, -OUT, 0.01, look["trim"], 0))
    parts.append(box(0, FASCIA[1], 2 * outer, 3.02 - FASCIA[1], -OUT, 0.01, look["trim"], 0.01))
    if level == 6:
        # Il secondo piano: finestre a nastro tra montanti d'acciaio e una fascia gialla in cima.
        parts.append(box(0, 3.3, 2 * outer - 1.2, 0.95, -0.02, 0.01, "window_pane", 0))
        n = 9
        for i in range(n + 1):
            x = -(outer - 0.6) + (2 * outer - 1.2) * i / n
            parts.append(box(x, 3.02, 0.12, 3.2, -OUT, 0.01, "paint_steel"))
        parts.append(box(0, 3.24, 2 * outer - 1.2, 0.08, -OUT * 0.9, 0.01, "paint_steel", 0))
        parts.append(box(0, 4.24, 2 * outer - 1.2, 0.08, -OUT * 0.9, 0.01, "paint_steel", 0))
        parts.append(box(0, 6.22, 2 * outer, top - 6.22, -OUT, 0.01, look["paint"]))
    front = pipeline.join(parts, "Front")
    total = sum(kit.count(o) for o in (wall, inside, front))
    if total > BUDGET[level]:
        raise SystemExit("Facciata %d: %d triangoli, il budget è %d" % (level, total, BUDGET[level]))
    print("facciata %d: %d triangoli" % (level, total))


def door():
    """Il battente: telaio e zoccolo dipinti, vetro, maniglia d'ottone più grande del vero."""
    y0, y1 = -0.03, 0.03
    # un dito più piccola del vano: le facciate la rialzano di 5,5 cm, così aprendosi non tocca il marciapiede
    high = DOOR_TOP - 0.075
    paint = [box(-0.085, 0, 0.17, high, y0, y1, "paint_shop"), box(-1.085, 0, 0.17, high, y0, y1, "paint_shop"),
             box(-0.585, 1.965, 0.83, high - 1.965, y0, y1, "paint_shop", 0), box(-0.585, 0, 0.83, 0.565, y0, y1, "paint_shop", 0)]
    pipeline.join(paint, "Paint")
    parts = [box(-0.585, 0.065, 0.62, 0.38, y0 - 0.012, y1 + 0.012, "paint_cream")]
    glass = [kit.pane(-0.585, 0.565, 0.83, 1.4, 0.0, "glass_clear")]
    back = kit.pane(-0.585, 0.565, 0.83, 1.4, 0.0, "glass_clear")
    back.data.flip_normals()
    glass.append(back)
    for y in (-0.075, 0.075):
        parts.append(kit.rod((-1.085, y, 0.865), (-1.085, y, 1.345), 0.024, "metal_brass", 8))
        for z in (0.915, 1.295):
            parts.append(kit.rod((-1.085, 0, z), (-1.085, y, z), 0.018, "metal_brass", 6))
    pipeline.join(parts + glass, "Fittings")


if __name__ == "__main__":
    for number in LEVELS:
        pipeline.empty_scene()
        facade(number)
        name = "shop_facade_l%d" % number
        pipeline.export(pipeline.path("assets", "models", name + ".glb"),
                        pipeline.path("blender", "models", name + ".blend"))
    pipeline.empty_scene()
    door()
    pipeline.export(pipeline.path("assets", "models", "shop_door.glb"),
                    pipeline.path("blender", "models", "shop_door.blend"))
