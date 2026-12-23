"""Gli scaffali dei negozi nello stile cartoon (guida di stile §1 e §3), larghi quanto serve:
aperti davanti (−Y), quattro ripiani di legno chiaro con il bordo crema, fianchi di legno,
zoccolo di plastica scura, schienale crema e fascia in alto del colore del negozio (`paint_shop`).

I ripiani stanno dove poggiano le bustine: le quote `SHELVES` sono quelle dei `PackSpot` delle
scene (`scenes/city/visual/shelf*.tscn`); `test/visual/visual_scenes_test.gd` controlla che
nessuna bustina entri nel modello.
"""

import pipeline

D, H = 0.4, 1.8
SIDE = 0.05  # spessore dei fianchi
BACK = 0.03  # spessore dello schienale
SHELF = 0.03  # spessore dei ripiani
SHELVES = (0.1, 0.5, 0.9, 1.3)  # la faccia di sopra di ogni ripiano
PLINTH = SHELVES[0] - SHELF  # altezza dello zoccolo
HEADER = 0.2  # altezza della fascia in alto


def build(name, width, bays=1):
    """Costruisce lo scaffale `name` largo `width`; tra una campata e l'altra delle `bays` c'è un
    montante sottile contro lo schienale, che non interrompe i ripiani."""
    pipeline.empty_scene()
    rbox = pipeline.rbox
    inner = width - 2 * SIDE
    parts = []
    for side in (-1, 1):
        parts.append(rbox((SIDE, D, H), (side * (width - SIDE) / 2, 0, H / 2), 0.02, "wood_light"))
    # schienale, dietro (+Y)
    parts.append(rbox((inner, BACK, H - PLINTH), (0, (D - BACK) / 2, (H + PLINTH) / 2), 0.008, "paint_cream"))
    # zoccolo, un po' rientrato
    parts.append(rbox((inner, D - BACK - 0.02, PLINTH), (0, -BACK / 2, PLINTH / 2), 0.015, "plastic_dark"))
    # montanti tra le campate
    for i in range(1, bays):
        x = -width / 2 + i * width / bays
        parts.append(rbox((0.05, 0.04, H - PLINTH - 0.02), (x, D / 2 - BACK - 0.02, (H + PLINTH) / 2), 0.01, "wood_light"))
    # ripiani con il bordo davanti
    depth = D - BACK
    for z in SHELVES:
        parts.append(rbox((inner, depth - 0.02, SHELF), (0, -BACK / 2 + 0.01, z - SHELF / 2), 0.01, "wood_light"))
        parts.append(rbox((inner, 0.02, 0.045), (0, -D / 2 + 0.01, z - SHELF / 2 + 0.005), 0.008, "paint_cream"))
    # cielo e fascia del colore del negozio, in alto davanti
    parts.append(rbox((inner, depth, SHELF), (0, -BACK / 2, H - SHELF / 2), 0.01, "wood_light"))
    parts.append(rbox((inner, 0.06, HEADER), (0, -D / 2 + 0.03, H - HEADER / 2), 0.02, "paint_shop"))
    parts.append(rbox((inner, 0.07, 0.025), (0, -D / 2 + 0.035, H - HEADER - 0.0125), 0.008, "paint_cream"))

    shelf = pipeline.join(parts, name)
    pipeline.box_object(name + "_hitbox-colonly", (width, D, H), (0, 0, 0), "plastic_dark", parent=shelf)
    pipeline.export(
        pipeline.path("assets", "models", name + ".glb"),
        pipeline.path("blender", "models", name + ".blend"),
    )
