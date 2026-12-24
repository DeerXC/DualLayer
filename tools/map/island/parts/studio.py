"""The door of the photo studio (docs/DESIGN.md 5.2, 8.11; spec.STUDIO): what a baked piece cannot be, because it changes.

The front, the windows and the dark room behind them are art/harbour/studio.py; the solid of the house (houses.house) is closed from wall to wall, so nobody walks in. The door is a
thing of the town file with no line of text, so no hand uses it: the finale opens it with town::Things::Set("studio door", true, ...) (src/scene/Things.h), as the beats open the
tin box. Shut it is locked before the storm and forced open by the sea in the storm night; open it stands wide in every state.
"""
import math

from .. import lots, spec
from .blocks import tone
from .looks import CUBE, CYLINDER

S = spec.STUDIO
IRON = (0.20, 0.21, 0.23)
BLIND = (0.80, 0.75, 0.64)              # the blind behind the pane, drawn
STORM_TONE = 0.72                       # what stands out in the storm night is painted darker, as the aerial is (parts/aerial.py pole)


def front():
    """(tangent, normal into the house, the front's middle) of the studio's front: the plan's of its house (lots.quay_frame)."""
    x0, x1 = next((r[0], r[1]) for r in lots.QUAY_ROW if r[5].get("tag") == S["tag"])
    return lots.quay_frame(0.5 * (x0 + x1))


def spot(u, v, z):
    """The island's (x, y, z) of a point of the studio: u along the front, v into the house, z over the quay."""
    t, n, c = front()
    p = c + u * t + v * n
    return float(p[0]), float(p[1]), spec.QUAY_Z + z


def turn():
    """The turn of the front about the vertical, radians."""
    t = front()[0]
    return math.atan2(t[1], t[0])


def red_leaf(shade):
    """The parts of the leaf, its u from the middle with the hinge at -u, its outer side at -v, its z from its foot: under the lock two panels between stiles and rails with a
    letter slot over them, over it a pane with its blind drawn and the knob."""
    D = S["door"]
    w, h, t = D["u"][1] - D["u"][0] - 0.03, D["h"] - 0.03, D["t"]
    red, dark = D["colour"], tone(D["colour"], 0.80)

    def box(u0, u1, z0, z1, thick, colour):
        return (CUBE, (0.5 * (u0 + u1), 0.0, 0.5 * (z0 + z1)), (u1 - u0, thick, z1 - z0), 0.0, 0.0, tone(colour, shade), 0.0)
    a, b, lock, top = -0.5 * w, 0.5 * w, D["lock"], h - 0.14
    under = [box(a, a + 0.12, 0.0, lock, t, red), box(b - 0.12, b, 0.0, lock, t, red), box(a + 0.12, b - 0.12, 0.0, 0.22, t, red), box(a + 0.12, b - 0.12, lock - 0.16, lock, t, red),
             box(-0.05, 0.05, 0.22, lock - 0.16, t, red), box(a + 0.12, b - 0.12, 0.22, lock - 0.16, 0.5 * t, dark), box(-0.14, 0.14, lock - 0.10, lock - 0.06, 1.12 * t, IRON)]
    over = [box(a, a + 0.12, lock, h, t, red), box(b - 0.12, b, lock, h, t, red), box(a + 0.12, b - 0.12, top, h, t, red), box(a + 0.12, b - 0.12, lock, top, 0.3 * t, BLIND),
            box(-0.015, 0.015, lock, top, 0.8 * t, red), box(a + 0.12, b - 0.12, 1.55, 1.58, 0.8 * t, red),
            (CYLINDER, (b - 0.06, 0.0, lock + 0.06), (0.055, 0.055, t + 0.10), 0.0, 0.5 * math.pi, tone(IRON, 1.6 * shade), 0.0)]
    return (0.0, lock, under), (lock, h, over)


def leaf_boxes(state, moment, degrees):
    """The leaf turned `degrees` into the house round its hinge, as two boxes of the thing, under and over the lock. WHY two: a box keeps its look farther the bigger it is
    (Things.h LookDistance), and the whole leaf as one was drawn part by part as far as the market, over the 512 parts near an eye."""
    D = S["door"]
    w, hinge = D["u"][1] - D["u"][0] - 0.03, D["u"][0] + 0.015
    a = math.radians(degrees)
    out = []
    for z0, z1, parts in red_leaf(STORM_TONE if moment == "B" else 1.0):
        mid = 0.5 * (z0 + z1)
        c = spot(hinge + 0.5 * w * math.cos(a), D["deep"] + 0.5 * w * math.sin(a), 0.03 + mid)
        look = [(shape, (u, v, z - mid), *rest) for shape, (u, v, z), *rest in parts]
        out.append((state, moment, "studio leaf", c, (0.5 * w, 0.5 * D["t"], 0.5 * (z1 - z0)), turn() + a, look))
    return out


def door_things():
    """The door as a thing of the town file: state 0 locked (A) and forced by the sea (B), state 1 opened from inside, in both."""
    D = S["door"]
    boxes = [b for how in ((0, "A", 0.0), (0, "B", D["forced"]), (1, "A", D["open"]), (1, "B", D["open"])) for b in leaf_boxes(*how)]
    return [dict(name="studio door", verb="open", handle=tuple(map(float, boxes[0][3])), boxes=boxes, item="", after="", text="")]
