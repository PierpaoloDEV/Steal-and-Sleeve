"""L'agente immobiliare del cancello (SPEC §2.1, guida di stile §2): abito verde petrolio, cravatta
rossa, fazzoletto, baffetti da venditore e cappello a tesa larga, più lunga davanti.
Le forme vengono da `people.py`; lancio: blender -b -P blender/models/agent.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import math  # noqa: E402

import bmesh  # noqa: E402

import hair as H  # noqa: E402
import people as P  # noqa: E402
import pipeline  # noqa: E402

pipeline.empty_scene()
SUIT, RED = "fabric_teal", "fabric_red"

agent = P.Person("Body", P.torso_skin(chest=1.0, belly=1.04, waist=0.98), P.head_skin(jaw=0.99, width=0.97, chin=0.014))
t = agent.torso
agent.body("fabric_shirt", SUIT)
agent.trousers(SUIT)
agent.shoes("wood_dark", "rubber_dark")
agent.long_sleeves(SUIT)
agent.hands()

# La giacca: falde aperte sotto il bottone, scollo profondo, risvolti, taschini.
jacket = P.Skin([(0.44, 0.296, 0.256, 0, 2.2), (0.56, 0.282, 0.244, 0, 2.2), (0.68,) + t.ring(0.68)] + [r for r in t.rings if r[0] > 0.7])
opening = ((0.465, 24), (0.50, 17), (0.56, 10), (0.63, 3), (0.68, 0), (0.77, 0), (0.80, 1.5), (0.88, 10), (0.96, 17), (1.04, 24), (1.10, 31), (1.138, 38))
agent.add(P.wrap(jacket, [(z, a, 360 - a, 0.008) for z, a in opening], SUIT, 26, lined=True), P.trunk)
agent.shirt_collar("fabric_shirt", out=0.012)
agent.add(P.tie(t, RED, bottom=0.82), P.trunk)
for s in (-1, 1):
    agent.add(P.wrap(t, [(0.785, s * 1, s * 4, 0.016), (0.85, s * 7, s * 19, 0.018), (0.93, s * 14, s * 32, 0.019), (0.985, s * 19, s * 42, 0.019),
                         (1.000, s * 20, s * 32, 0.019), (1.06, s * 26, s * 42, 0.019), (1.11, s * 32, s * 52, 0.018), (1.15, s * 41, s * 66, 0.016)], SUIT, 5, 0.012), P.trunk)
    agent.add(P.wrap(jacket, [(0.59, s * 36, s * 66, 0.022), (0.625, s * 36, s * 66, 0.022)], SUIT, 6, 0.012), P.trunk)
for z in (0.74, 0.67):
    agent.add(P.place(P.ball((0.015, 0.009, 0.015), (0, 0, 0), "metal_brass", 8, 6), t, z, 4, 0.022), P.trunk)
# Il fazzoletto a due punte e la targhetta d'oro dell'agenzia.
for a, roll in ((40, -16), (45, 14)):
    agent.add(P.place(P.rbox((0.032, 0.008, 0.044), (0, 0, 0), 0.004, RED, segments=1), t, 0.955, a, 0.022, 45 + roll), "spine")
agent.add(P.wrap(t, [(0.915, 34, 52, 0.020), (0.945, 34, 52, 0.020)], SUIT, 6, 0.012), "spine")
agent.add(P.place(P.rbox((0.090, 0.012, 0.036), (0, 0, 0), 0.006, "metal_gold"), t, 0.93, -43, 0.024), "spine")
agent.add(P.place(P.rbox((0.064, 0.005, 0.010), (0, 0, 0), 0.001, "plastic_dark", segments=1), t, 0.93, -43, 0.031), "spine")

agent.face((0.050, 0.070, 0.048))
agent.add(H.hair_short(agent.head) + H.moustache_pencil(agent.head), "head")


def brim(mat):
    """La tesa: larga dietro e ai lati, più lunga davanti dove punta in giù."""
    bm = bmesh.new()
    seg, layers = 30, []
    for up in (0.0, 0.014):
        rows = []
        for k in range(5):
            f = k / 4
            row = []
            for i in range(seg):
                a = 2 * math.pi * i / seg
                front = max(0.0, math.cos(a))
                reach = 0.115 + 0.060 * front ** 1.5
                side = abs(math.sin(a))
                z = 1.545 + up * (1 - 0.3 * f) - 0.030 * front ** 2 * f * f + 0.030 * side ** 3 * f * f + 0.018 * max(0, -math.cos(a)) * f
                row.append(bm.verts.new((math.sin(a) * (0.200 + reach * f), -math.cos(a) * (0.186 + reach * f), z)))
            rows.append(row)
        P._bridge(bm, rows, True)
        layers.append(rows)
    P._bridge(bm, [layers[0][-1], layers[1][-1]], True)
    P._bridge(bm, [layers[0][0], layers[1][0]], True)
    return P._object("brim", bm, mat, 50)


crown = P.Skin([(1.545, 0.212, 0.198, 0, 2), (1.60, 0.208, 0.196, 0, 2), (1.68, 0.188, 0.182, 0, 2), (1.735, 0.168, 0.164, 0, 2), (1.755, 0.140, 0.136, 0, 2), (1.762, 0.02, 0.02, 0, 2)])
top = P.solid(crown, [1.545, 1.58, 1.62, 1.66, 1.70, 1.725, 1.742, 1.752, 1.758, 1.762], SUIT, 32)
for v in top.data.vertices:
    # La piega in cima e i due pizzichi davanti.
    if v.co.z > 1.66:
        k = min(1.0, (v.co.z - 1.66) / 0.08)
        v.co.z -= 0.040 * k * math.exp(-(v.co.x / 0.055) ** 2)
        if v.co.y < 0:
            v.co.x *= 1 - 0.30 * k * min(1.0, -v.co.y / 0.15)
hat = [top, brim(SUIT), P.wrap(crown, [(1.562, 0, 360, 0.0), (1.585, 0, 360, 0.0), (1.608, 0, 360, 0.0)], RED, 32, 0.012)]
P.tilt(hat, -4, (0, 0, 1.55))
agent.prop("Hat", hat, "head")

P.finish("agent", [agent])
