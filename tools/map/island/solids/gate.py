"""The sea gate's solids (DESIGN 8.1, Q1; spec.SEA_GATE): two square stone piers with their caps, the iron truss between the caps, and what moves when the
lock keeper opens the gate: the portcullis and the two counterweights that pull it up.

parts/harbour.py emits the piers and the truss as colliders, parts/q1.py makes the portcullis and the weights the boxes of the thing `sea gate` (shut and
open); art/harbour/gate.py draws on the same blocks. The opening runs along y between the piers (spec.GATE_Y); "in" is toward the harbour (+x), where the
weights hang, so that the player on the quay sees what lifts the gate.
"""
from .. import spec
from . import Block

G = spec.SEA_GATE
X = spec.SEA_GATE_X
Y0, Y1 = spec.GATE_Y


def piers():
    """Each pier from under the water to its top, a wider batter at its foot, and its cap."""
    p, c = G["pier"], G["cap"]
    h, o = p["half"], c["over"]
    out = []
    for y in (Y0, Y1):
        out += [Block("stone", "pier", X - h, X + h, y - h, y + h, p["base"], p["top"]),
                Block("stone", "batter", X - h - 0.1, X + h + 0.1, y - h - 0.1, y + h + 0.1, p["base"], p["base"] + p["batter"]),
                Block("stone", "cap", X - h - o, X + h + o, y - h - o, y + h + o, p["top"], p["top"] + c["t"])]
    return out


def truss():
    """The truss from cap to cap: its two chords on each side of the opening's line, top and bottom (the posts and braces are only drawn)."""
    t, h = G["truss"], G["pier"]["half"]
    out = []
    for dx in (-t["x"], t["x"]):
        for z in t["z"]:
            out.append(Block("iron", "chord", X + dx - t["chord"] / 2, X + dx + t["chord"] / 2, Y0 + h, Y1 - h, z - t["chord"] / 2, z + t["chord"] / 2))
    return out


def portcullis_at(opened):
    """The portcullis across the opening, a gap from each pier: down, or lifted by `lift` when the gate is open."""
    q, h = G["portcullis"], G["pier"]["half"]
    up = q["lift"] if opened else 0.0
    return Block("iron", "portcullis", X - q["half"], X + q["half"], Y0 + h + q["gap"], Y1 - h - q["gap"], q["z"][0] + up, q["z"][1] + up)


def weights(opened):
    """The two counterweights, one on each pier's harbour face: high while the gate is down, dropped by the lift when it is open."""
    w, h = G["weight"], G["pier"]["half"]
    top = w["top"] - (G["portcullis"]["lift"] if opened else 0.0)
    x0 = X + h + 0.05
    return [Block("iron", "weight", x0, x0 + 2 * w["half"][1], y - w["half"][0], y + w["half"][0], top - 2 * w["half"][2], top) for y in (Y0, Y1)]



def chains(opened):
    """The chains, as long as the state makes them: from each pulley on the truss down to the portcullis, and from each pier's cap down to its weight."""
    q, w, p = G["portcullis"], G["weight"], G["pulley"]
    t = 0.03
    mid = 0.5 * (Y0 + Y1)
    top = portcullis_at(opened).z1
    out = [Block("iron", "chain", X - t, X + t, mid + s * p["y"] - t, mid + s * p["y"] + t, top, p["z"]) for s in (-1, 1)]
    cap = G["pier"]["top"] + G["cap"]["t"]
    for b in weights(opened):
        xc = 0.5 * (b.x0 + b.x1)
        out.append(Block("iron", "chain", xc - t, xc + t, 0.5 * (b.y0 + b.y1) - t, 0.5 * (b.y0 + b.y1) + t, b.z1, cap))
    return out
