"""The places of the town (the ends of the ways, and the named places that the game, the map and the tests look for) and its streets (the ways).
"""
import math

import numpy as np

from island import lots, spec, terrain as T, ways as Wy
from island.parts import stage


# named places of the plan that the game, the map and the tests look for; each renames the place of the net within 1.2 m of it, or is added
def named_places(t):
    ways = {w["id"]: w for w in t["ways"]}

    def on(wid, x, y):
        w = ways[wid]
        i = int(np.argmin(np.hypot(w["p"][:, 0] - x, w["p"][:, 1] - y)))
        return float(w["p"][i][0]), float(w["p"][i][1]), float(w["z"][i])
    o = spec.OFFICE
    px, py = spec.PIER_X, T.quay_face(spec.PIER_X) - spec.PIER_LEN + 0.2       # the last bollard of the pier
    lt, ln, lo = lots.quay_frame(0.5 * sum(spec.SHEDS[0]))                     # the net loft, in the frame of the first shed (roofs.loft)
    lx, ly = lo + ln * 0.5 * (spec.LOFT['v0'] + spec.LOFT['v1'])
    b = spec.NIGHT_BENCH                                                       # before the seat of the keeper's bench as the storm left it
    bx, by = b["at"][0] + b["stand"] * math.sin(b["facing"]), b["at"][1] - b["stand"] * math.cos(b["facing"])
    return [("the quay (start)", *on("quay_e", 11.0, T.quay_face(11.0) + 3.3)), ("head of the sea stair", 15.0, -9.0, spec.SQUARE_Z), ("the mule road", *on("muleroad", -14.0, -10.5)),
            ("tops of the boat sheds", 35.0, -16.5, spec.SHEDROOF_Z), ("the net loft", float(lx), float(ly), spec.SHEDROOF_Z), ("harbour office", 0.5 * (o["x0"] + o["x1"]) + 1.0, o["y0"] + 4.0, spec.QUAY_Z),
            ("the upper room of the office", 0.5 * (o["x0"] + o["x1"]), o["y0"] + 4.0, spec.QUAY_Z + o["sill"]), ("slipway", *on("slip", 41.7, T.quay_face(41.7) - 0.5)),
            ("warehouse lane", *on("lowlane", 24.0, -9.6)), ("pier end", px, py, spec.QUAY_Z),
            ("the sea gate", *spec.GATE_STAND, spec.QUAY_Z), ("the lock keeper's hut", spec.HUT["c"][0] + spec.HUT["w"] / 2 + 0.6, spec.HUT["c"][1], 1.6),
            ("the market hall", *on("hallin", 15.0, 0.8)), ("the lighthouse door", *on("lighthouseroad", *spec.LIGHTHOUSE_DOOR)), ("the church", *on("church_in", -45.0, 4.0)),
            *((name, *at) for name, at in zip(("the lit sail", "the lit sail's side", "the lit sail's top"), stage.lit_place())),
            ("the north landing", *on("cliffpath_n", 4.0, 49.5)), ("keeper bench night", bx, by, on("northup", bx, by)[2])]


def places_of(t):
    """A place at every end of a way (ends within a metre of each other are one place), named after the way, and the named places of the plan."""
    ways = {w["id"]: w for w in t["ways"]}

    def rank(wid):
        return (ways[wid]["kind"] == "stair", -ways[wid]["w"])          # a place is named after the widest way there that is not a stair
    ends = [(float(w["p"][i][0]), float(w["p"][i][1]), float(w["z"][i]), w["id"]) for w in t["ways"] for i in (0, len(w["p"]) - 1)]
    places, used = [], {}
    for x, y, z, wid in sorted(ends, key=lambda e: rank(e[3])):
        if any(math.hypot(p[1] - x, p[2] - y) < 0.8 and abs(p[3] - z) < 1.5 for p in places):
            continue
        base = ways[wid]["name"] or wid
        used[base] = used.get(base, 0) + 1
        places.append([base if used[base] == 1 else "%s (%d)" % (base, used[base]), x, y, z])
    for name, x, y, z in named_places(t):
        near = [p for p in places if math.hypot(p[1] - x, p[2] - y) < 1.2 and abs(p[3] - z) < 1.5]
        if near:
            min(near, key=lambda p: math.hypot(p[1] - x, p[2] - y))[0] = name
        else:
            places.append([name, x, y, z])
    return [(n, float(x), float(z), float(y)) for n, x, y, z in places]            # the game's (x, up, z)


def streets_of(t):
    """The ways the island walks (ways.py: not a closed one) as streets of the town file, every 1.5 m, at the height a body walks there. `kind` is the shape (0 street,
    1 stair, 2 lane) and, in bits 2 to 5, the prop states the way is open in (ways.states)."""
    out = []
    for w in t["ways"]:
        if w.get("closed"):
            continue
        idx = list(range(0, len(w["p"]), 3))
        if idx[-1] != len(w["p"]) - 1:
            idx.append(len(w["p"]) - 1)
        pts = np.array([[w["p"][i][0], w["z"][i], w["p"][i][1]] for i in idx], np.float32)
        shape = 1 if w["kind"] == "stair" else 2 if w["w"] <= 2.4 else 0
        out.append((w["name"] or w["id"], shape | Wy.states(w) << 2, float(w["w"]), pts))
    return out
