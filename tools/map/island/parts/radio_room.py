"""The way up to the radio room of the harbour office and what is read there (docs/DESIGN.md 8.8, 7.3; spec.OFFICE): what a baked piece cannot be, because it changes with the state.

The stone stair stands in every state. By day the gate at its foot is chained and the upper door shut; the storm night has blown both open. They are things of the town file
with no line of text, so no hand uses them: each has a box for the days and one for the storm night, and the solids of a state follow its boxes (src/scene/Things.h).
The notice that the harbour is closed hangs at the door below in the night of a mended aerial.
The radio is a thing for the light of its dial (art/harbour/office.py draws its body); the log paper is two things in one place, the noise while the aerial of the night is
bent and the warning once it stands straight (parts/aerial.py).
"""
import math

import numpy as np

from .. import spec
from ..solids import office as OS
from .aerial import rod
from .blocks import tone
from .looks import CUBE, CYLINDER, INK, PAPER, SPHERE

O = spec.OFFICE
IRON = (0.20, 0.21, 0.23)
LEAF = spec.PLAIN["trims"][spec.QUAY_LOOK["office"][2]]          # the teal of the office's doors
LIT = (1.0, 0.78, 0.44)                                          # the dial: the one warm accent of what shines (town/materials.py "lamp")
GLOW = 0.6                                                       # the shine of the dial: under it its marks and needle stay dark
STORM_TONE = 0.72                                                # what stands out in the storm night is painted darker, as the aerial is (parts/aerial.py pole)


def gate_leaf(chained):
    """The leaf of the gate, `along` its v from the hinge at -v: bars with a spear's head, three rails; by day the board, the chain and its lock on the outer side (-u)."""
    long, h = O["stair"]["out"], O["gate"]["h"]
    out = []
    for k in range(7):
        v = (k / 6 - 0.5) * (long - 0.04)
        out += [(CYLINDER, (0.0, v, -0.05), (0.026, 0.026, h - 0.1), 0.0, 0.0, IRON, 0.0), (SPHERE, (0.0, v, 0.5 * h - 0.09), (0.032, 0.032, 0.18), 0.0, 0.0, IRON, 0.0)]
    for z in (0.12, 1.2, h - 0.3):
        out.append(rod((0.0, -0.5 * long, z - 0.5 * h), (0.0, 0.5 * long, z - 0.5 * h), 0.017, IRON))
    if chained:
        out += [(CUBE, (-0.03, -0.02, 1.42 - 0.5 * h), (0.02, 0.46, 0.34), 0.0, 0.0, LEAF, 0.0), (CUBE, (-0.042, -0.02, 1.42 - 0.5 * h), (0.006, 0.36, 0.06), 0.0, 0.0, PAPER, 0.0),
                rod((-0.03, 0.46, 1.05 - 0.5 * h), (-0.03, 0.30, 0.98 - 0.5 * h), 0.02, tone(IRON, 1.8)), (CUBE, (-0.04, 0.30, 0.92 - 0.5 * h), (0.05, 0.09, 0.11), 0.0, 0.0, tone(IRON, 1.8), 0.0)]
    return out


def door_leaf(w):
    """A leaf of the upper door `w` wide, along its u: planks, two rails and a brace on the inner side (+v), the straps of the hinges on the outer."""
    h, t = O["upper_h"] - 0.03, O["leaves"]["t"]
    out = [(CUBE, ((k + 0.5) * w / 3 - 0.5 * w, 0.0, 0.0), (w / 3 - 0.008, 0.6 * t, h), 0.0, 0.0, tone(LEAF, 1.0 - 0.05 * (k % 2)), 0.0) for k in range(3)]
    for z in (-0.33 * h, 0.33 * h):
        out += [(CUBE, (0.0, 0.4 * t, z), (w - 0.06, 0.2 * t, 0.14), 0.0, 0.0, tone(LEAF, 0.85), 0.0), (CUBE, (0.0, -0.36 * t, z), (w - 0.1, 0.1 * t, 0.05), 0.0, 0.0, IRON, 0.0)]
    return out


def shaded(parts):
    return [(*p[:5], tone(p[5], STORM_TONE), p[6]) for p in parts]


def gate_boxes():
    """Shut across the foot of the stair; in the storm night swung round its outer post and thrown back against the screen."""
    x, out, h = O["stair"]["foot"], O["stair"]["out"], O["gate"]["h"]
    t = O["rail"]["thick"]
    half = (0.5 * t, 0.5 * out, 0.5 * h)
    hinge = np.array([x - 0.5 * t, O["y0"] - out - 0.5 * t])
    a = math.radians(O["gate"]["ajar"])
    way = np.array([math.cos(a), -math.sin(a)])
    c = hinge + 0.5 * out * way
    z = spec.QUAY_Z + 0.5 * h
    return [(0, "A", "gate", (x - 0.5 * t, O["y0"] - 0.5 * out, z), half, 0.0, gate_leaf(True)),
            (0, "B", "gate", (float(c[0]), float(c[1]), z), half, math.atan2(-way[0], way[1]), shaded(gate_leaf(False)))]


def door_boxes():
    """The two leaves in the depth of the wall; in the storm night blown into the room, each round its own hinge."""
    (u0, u1), L = O["upper"], O["leaves"]
    w = 0.5 * (u1 - u0) - 0.02
    y = O["y0"] + L["deep"]
    z = OS.SILL_Z + 0.5 * O["upper_h"]
    half = (0.5 * w, 0.5 * L["t"], 0.5 * O["upper_h"] - 0.015)
    out = []
    for x, sign, blown in ((u0 + 0.02, 1, L["blown"][0]), (u1 - 0.02, -1, L["blown"][1])):
        for moment, turn in (("A", 0.0), ("B", sign * math.radians(blown))):
            c = (x + 0.5 * w * sign * math.cos(turn), y + 0.5 * w * sign * math.sin(turn), z)
            out.append((0, moment, "leaf", c, half, turn, door_leaf(w) if moment == "A" else shaded(door_leaf(w))))
    return out


def table_z():
    """The top of the table that the radio and the log paper are on."""
    return OS.SILL_Z + O["upper_room"]["table"][4]


def dial():
    """(x, y, z) of the middle of the radio's dial, on its face."""
    R = O["radio"]
    return R["x"][0] + 0.27, O["y0"] + R["v"][0], table_z() + 0.27


def radio_box():
    """The radio as what stops the body and what shines: the round dial with its marks and needle, and the scale of the stations."""
    (x0, x1), (v0, v1), h = O["radio"]["x"], O["radio"]["v"], O["radio"]["h"]
    c = np.array([0.5 * (x0 + x1), O["y0"] + 0.5 * (v0 + v1), table_z() + 0.5 * h])
    d = np.array(dial()) - c
    look = [rod(d - (0, 0.030, 0), d - (0, 0.012, 0), 0.105, LIT)[:6] + (GLOW,)]
    for k in range(5):                                                # the marks of the dial, and its needle
        a = math.radians(-70.0 + 35.0 * k)
        p = d + (0.085 * math.sin(a), -0.032, 0.085 * math.cos(a) - 0.02)
        look.append(rod(p, p - (0.022 * math.sin(a), 0.0, 0.022 * math.cos(a)), 0.004, INK))
    look.append(rod(d + (0.0, -0.034, -0.04), d + (-0.045, -0.034, 0.055), 0.005, (0.62, 0.16, 0.10)))
    s = np.array([x1 - 0.30, O["y0"] + v0, table_z() + 0.36]) - c     # the scale of the stations, a lit strip with its pointer
    look.append((CUBE, tuple(s - (0.0, 0.018, 0.0)), (0.40, 0.012, 0.055), 0.0, 0.0, LIT, GLOW))
    look += [(CUBE, tuple(s + (0.07 * k, -0.025, 0.012)), (0.006, 0.004, 0.02), 0.0, 0.0, INK, 0.0) for k in range(-2, 3)]
    look.append((CUBE, tuple(s + (-0.075, -0.026, 0.0)), (0.008, 0.004, 0.055), 0.0, 0.0, (0.62, 0.16, 0.10), 0.0))
    return (0, "AB", "radio", tuple(c), (0.5 * (x1 - x0) - 0.01, 0.5 * (v1 - v0) - 0.01, 0.5 * h - 0.01), 0.0, look)


def paper(clear):
    """The log paper on the table, its top to the north, as the one who sits before the radio reads it. Noise: rows that a needle drew, thin lines up and down that say nothing. Clear: even
    lines and a red bar under the heading."""
    out = [(CUBE, (0.0, 0.0, 0.0), (0.30, 0.42, 0.006), 0.0, 0.0, tone(PAPER, 0.75), 0.0), (CUBE, (0.0, 0.165, 0.004), (0.20, 0.016, 0.003), 0.0, 0.0, INK, 0.0)]
    if clear:
        out.append((CUBE, (0.0, 0.125, 0.004), (0.24, 0.022, 0.003), 0.0, 0.0, (0.66, 0.20, 0.14), 0.0))
        return out + [(CUBE, (-0.5 * (0.24 - w), 0.07 - 0.045 * k, 0.004), (w, 0.012, 0.003), 0.0, 0.0, INK, 0.0) for k, w in enumerate((0.24, 0.22, 0.24, 0.17, 0.23, 0.12))]
    high = (0.55, 1.0, 0.35, 0.8, 0.5, 1.0, 0.7, 0.3, 0.9, 0.45)      # the trace of a needle: each row one thin line up and down, its peaks high and low in no rhythm
    for row, count in enumerate((6, 6, 6, 5)):                        # the last row breaks off
        points = [(-0.115 + 0.038 * k, 0.095 - 0.075 * row + (0.03 if k % 2 else -0.03) * high[(3 * row + k) % 10], 0.004) for k in range(count + 1)]
        out += [rod(a, b, 0.0022, INK) for a, b in zip(points, points[1:])]
    return out


def notice():
    """The paper that closes the harbour, on the wall beside the office's door, written in haste with a broad brush: a red bar, two large lines, three small ones and the seal."""
    w, h = O["notice"]["w"], O["notice"]["h"]
    red = (0.66, 0.20, 0.14)

    def mark(u, v, long, high, colour):
        return (CUBE, (u * w, -0.006, v * h), (long * w, 0.004, high * h), 0.0, 0.0, colour, 0.0)
    return [(CUBE, (0.0, 0.0, 0.0), (w, 0.008, h), 0.0, 0.0, tone(PAPER, 0.85), 0.0), mark(0.0, 0.42, 0.86, 0.05, red),
            mark(0.0, 0.27, 0.78, 0.11, INK), mark(-0.04, 0.10, 0.70, 0.11, INK), mark(-0.03, -0.09, 0.72, 0.03, INK), mark(-0.08, -0.18, 0.62, 0.03, INK),
            mark(-0.14, -0.27, 0.50, 0.03, INK), mark(0.30, -0.33, 0.20, 0.15, red)]


# the lines of the log paper and of the notice (their Japanese in data/text_ja.tsv)
NOISE = "THE LOG: 17:30 NOISE. 18:00 NOISE. 19:00 NOISE. NOTHING ELSE."
CLEAR = "THE LOG: 17:30 STORM WARNING FROM THE MAINLAND, LANDFALL AROUND MIDNIGHT. ALL BOATS CALLED BACK. THE FESTIVAL ENDS BY NINE."
CLOSED = "A PAPER BY THE DOOR: STORM WARNING. THE HARBOUR IS CLOSED. NO BOAT GOES OUT."


def room_things():
    """The gate of the stair, the upper door, the radio, the two log papers and the notice at the door below, as things of the town file."""
    lx, lv = O["log"]
    N = O["notice"]
    at = (lx, O["y0"] + lv, table_z() + 0.004)
    front = O["y0"] + O["upper_room"]["table"][2]                     # the south edge of the table, where the reader stands

    def fixed(name, boxes):
        return dict(name=name, verb="open", handle=tuple(map(float, boxes[0][3])), boxes=boxes, item="", after="", text="")

    def log(name, after, text, clear):
        return dict(name=name, verb="read", handle=(lx, front - 0.1, OS.SILL_Z + 1.0), boxes=[(0, "B", "mark", at, (0.15, 0.21, 0.004), 0.08, paper(clear))], item="", after=after, text=text)
    return [fixed("office gate", gate_boxes()), fixed("office door", door_boxes()), fixed("radio", [radio_box()]),
            log("log paper noise", "!aerial night", NOISE, False), log("log paper clear", "aerial night", CLEAR, True),
            dict(name="harbour notice", verb="read", handle=(N["x"], O["y0"] - 0.5, spec.QUAY_Z + 1.0), item="", after="aerial night", text=CLOSED,
                 boxes=[(0, "B", "mark", (N["x"], O["y0"] - 0.012, spec.QUAY_Z + N["z"]), (0.5 * N["w"], 0.01, 0.5 * N["h"]), 0.0, notice())])]
