"""The sea gate's solids (DESIGN 8.8; spec.SEA_GATE), two square stone piers with their caps, the girders between the caps, the leaf
across the opening and the two counterweights that pull it up, each where it is in a moment (spec.GATE_RAISED), the stones between the quay's pier and the quay, and the rail before the winch.

parts/harbour.py emits them as colliders (sea_gate); parts/seagate.py draws its stones and iron on the same numbers. The opening runs along y between the piers
(spec.GATE_Y); "in" is toward the harbour (+x), where the weights hang, so that the player on the quay sees what lifts the gate.
"""
from .. import spec
from . import Block

G = spec.SEA_GATE
X = spec.SEA_GATE_X
Y0, Y1 = spec.GATE_Y


def piers():
    """Each pier from under the water to its top, wider below the line of the quay, and its cap."""
    p, c = G["pier"], G["cap"]
    h, o, w = p["half"], c["over"], p["half"] + spec.GATE_WORK["stone"]["foot_out"]
    out = []
    for y in (Y0, Y1):
        out += [Block("stone", "pier", X - h, X + h, y - h, y + h, p["base"], p["top"]),
                Block("stone", "foot", X - w, X + w, y - w, y + w, p["base"], spec.GATE_WORK["stone"]["foot"]),
                Block("stone", "cap", X - h - o, X + h + o, y - h - o, y + h + o, p["top"], p["top"] + c["t"])]
    return out


def girders():
    """The two girders from cap to cap, one on each side of the grille's way up."""
    k, h = spec.GATE_WORK["girder"], G["pier"]["half"]
    z = G["pier"]["top"] + G["cap"]["t"]
    return [Block("iron", "girder", X + s * k["x"] - 0.1, X + s * k["x"] + 0.1, Y0 + h, Y1 - h, z, z + k["end"]) for s in (-1, 1)]


def leaf(raised):
    """The leaf across the opening, a gap from each pier, `raised` over its place when it is down."""
    q, h = G["leaf"], G["pier"]["half"]
    return Block("wood", "leaf", X - q["half"], X + q["half"], Y0 + h + q["gap"], Y1 - h - q["gap"], q["z"][0] + raised, q["z"][1] + raised)


def axle_y(y, inn):
    """Where the axle of a pier lies: the chain that falls from its large wheel holds the leaf 0.4 m inside its edge."""
    return y + inn * (G["pier"]["half"] + G["leaf"]["gap"] + 0.4 - spec.GATE_WORK["wheel"]["lift"]["r"])


def weights(raised):
    """The two counterweights, each before its pier's harbour face under the far side of its small wheel: high while the leaf is down, and lower by less than it is `raised`."""
    w = G["weight"]
    top = w["top"] - axle_turn(raised) * spec.GATE_WORK["wheel"]["weight"]
    x, r = weight_x(), spec.GATE_WORK["wheel"]["weight"]
    return [Block("iron", "weight", x - w["half"][1], x + w["half"][1], y - w["half"][0], y + w["half"][0], top - 2 * w["half"][2], top)
            for y in (axle_y(Y0, 1) - r, axle_y(Y1, -1) + r)]


def axle_turn(raised):
    """The angle by which the axles have turned for the leaf to be `raised`: both wheels sit on them."""
    return raised / spec.GATE_WORK["wheel"]["lift"]["r"]


def weight_x():
    """The middle of a counterweight and of the wheel its chain runs over."""
    return X + G["pier"]["half"] + 0.05 + G["weight"]["half"][1]


def wing_floor():
    """(x0, x1, y0, y1) of the stones between the quay's pier and the end of the quay."""
    return spec.GATE_WORK["wing"]["floor"]


def wing():
    """These stones as blocks, level with the coping of the quay."""
    top = spec.QUAY_Z + spec.QUAY_STONE["lip"]
    return [Block("stone", "wing", x0, x1, y0, y1, spec.QUAY_STONE["foot"], top) for x0, x1, y0, y1 in wing_floor()]


def winch_rail():
    """The rail as blocks, one for each length."""
    t = 0.05
    return [Block("iron", "rail", min(a[0], b[0]) - t, max(a[0], b[0]) + t, min(a[1], b[1]) - t, max(a[1], b[1]) + t, spec.QUAY_Z, spec.QUAY_Z + spec.GATE_WORK["wing"]["rail"]) for a, b in rail_lines()]


def rail_lines():
    """The rail before the winch and the hole of the gate: ((x, y), (x, y)) of each length."""
    return spec.GATE_WORK["wing"]["lines"]
