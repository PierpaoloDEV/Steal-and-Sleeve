"""Gli scaffali dei negozi nello stile cartoon (guida di stile §1 e §3), larghi quanto serve:
aperti davanti (−Y), quattro ripiani di legno chiaro con il bordo crema, fianchi di legno,
zoccolo di plastica scura, schienale crema a metà profondità (le bustine ci stanno appoggiate, e da
vicino il ripiano di sopra non le copre) e fascia in alto del colore del negozio (`paint_shop`).

I ripiani stanno dove poggiano le bustine: le quote `SHELVES` sono quelle dei `PackSpot` delle
scene (`scenes/city/visual/shelf*.tscn`); `test/visual/visual_scenes_test.gd` controlla che
nessuna bustina entri nel modello.
"""

import pipeline

D, H = 0.4, 1.8
SIDE = 0.05  # spessore dei fianchi
BACK = 0.03  # spessore dello schienale
SHELF = 0.03  # spessore dei ripiani
INSIDE = 0.2  # quanto è profondo un ripiano, dal davanti allo schienale
PANEL = INSIDE - D / 2  # il davanti dello schienale (y)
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
    # schienale
    parts.append(rbox((inner, BACK, H - PLINTH - 0.005), (0, PANEL + BACK / 2, (H + PLINTH - 0.005) / 2), 0.008, "plastic_cream"))
    # zoccolo, un po' rientrato
    parts.append(rbox((inner, D - BACK - 0.02, PLINTH), (0, -BACK / 2, PLINTH / 2), 0.015, "plastic_dark"))
    # montanti tra le campate
    for i in range(1, bays):
        x = -width / 2 + i * width / bays
        parts.append(rbox((0.05, 0.04, H - PLINTH - 0.02), (x, PANEL - 0.01, (H + PLINTH) / 2), 0.01, "wood_light"))
    # ripiani con il bordo davanti
    depth = D - BACK
    for z in SHELVES:
        parts.append(rbox((inner, INSIDE - 0.01, SHELF), (0, (PANEL - D / 2 + 0.03) / 2, z - SHELF / 2), 0.01, "wood_light"))
        parts.append(rbox((inner, 0.02, 0.045), (0, -D / 2 + 0.01, z - SHELF / 2 + 0.005), 0.008, "paint_cream"))
    # cielo e fascia del colore del negozio, in alto davanti
    parts.append(rbox((inner, depth - 0.01, SHELF), (0, -BACK / 2 + 0.005, H - SHELF / 2), 0.01, "wood_light"))
    parts.append(rbox((inner, 0.06, HEADER - 0.005), (0, -D / 2 + 0.03, H - (HEADER + 0.005) / 2), 0.02, "paint_shop"))
    parts.append(rbox((inner, 0.07, 0.025), (0, -D / 2 + 0.035, H - HEADER - 0.0125), 0.008, "paint_cream"))

    shelf = pipeline.join(parts, name)
    # La collisione è cava come il mobile: mirando una bustina si passa tra i ripiani.
    boxes = [((width, D / 2 - PANEL, H), (0, (PANEL + D / 2) / 2, H / 2)),
             ((width, INSIDE, PLINTH + SHELF), (0, PANEL - INSIDE / 2, (PLINTH + SHELF) / 2)),
             ((width, INSIDE, HEADER + 0.025), (0, PANEL - INSIDE / 2, H - (HEADER + 0.025) / 2))]
    boxes += [((SIDE, INSIDE, H), (side * (width - SIDE) / 2, PANEL - INSIDE / 2, H / 2)) for side in (-1, 1)]
    boxes += [((width, INSIDE, SHELF), (0, PANEL - INSIDE / 2, z - SHELF / 2)) for z in SHELVES[1:]]
    pipeline.join([rbox(size, at, 0, "plastic_dark") for size, at in boxes], name + "_hitbox-colonly", parent=shelf)
    pipeline.export(
        pipeline.path("assets", "models", name + ".glb"),
        pipeline.path("blender", "models", name + ".blend"),
    )
