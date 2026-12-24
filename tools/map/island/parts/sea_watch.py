"""What tells of the sea watch in the storm night (docs/DESIGN.md 8.9): the lines of old storms' water on a wall of the harbour.

The lines are cut into the corner house's pier beside the way along the quay and stand there in every state (`water_lines`); in the storm night they are a thing to read.
The words are the author's (`GAP`).
"""
import math

import numpy as np

from .. import spec
from .blocks import tone
from .looks import CUBE

W = spec.WATER_LINES
GAP = "?"                                       # a line that the author has not written yet: the game shows it as it is
CUT, LIP = (0.16, 0.19, 0.24), (0.95, 0.93, 0.86)      # a stroke of the chisel, painted dark; the pale edge under it


def water_lines(mesh, faces):
    """The lines on the wall that is drawn (drawn.Faces): for each the level, a small triangle standing on its point over it, and the strokes of a date that no longer reads."""
    x0, x1 = W["x"]

    def depth(x, z):
        t = faces.first((x, W["from"], z), (0.0, 1.0, 0.0), 3.0)
        if t is None:
            raise SystemExit("a line of old water has no wall at x %.2f, %.2f m over the quay (spec.WATER_LINES)" % (x, z - spec.QUAY_Z))
        return W["from"] + t - 0.008

    def stroke(a, b, wide, colour):
        """A straight stroke `wide` thick from a to b (x, z), in pieces that each lie on their own part of the wall: its corner strip, its plaster and the stones of the arch stand at different depths."""
        a, b = np.asarray(a, float), np.asarray(b, float)
        n = max(1, math.ceil(np.linalg.norm(b - a) / 0.035))
        way = (b - a) / np.linalg.norm(b - a)
        off = 0.5 * wide * np.array([-way[1], way[0]])
        for k in range(n):
            p, q = a + (b - a) * k / n, a + (b - a) * (k + 1) / n
            y = depth(*(0.5 * (p + q)))
            mesh.quad(*[(x, y, z) for x, z in (p - off, q - off, q + off, p + off)], colour)
    with mesh.part("trim", False):
        for k, (level, fade, strokes) in enumerate(W["lines"]):
            z = spec.QUAY_Z + level
            slip = 0.006 * (k % 3 - 1)                                      # no two are quite level
            dark = tuple(c + (w - c) * fade for c, w in zip(CUT, W["wall"]))
            pale = tuple(c + (w - c) * fade for c, w in zip(LIP, W["wall"]))
            stroke((x0, z - 0.018 - slip), (x1, z - 0.018 + slip), 0.016, pale)
            stroke((x0, z - slip), (x1, z + slip), 0.022, dark)
            m = x0 + 0.075
            for a, b in (((m, z + 0.02), (m - 0.045, z + 0.095)), ((m, z + 0.02), (m + 0.045, z + 0.095))):
                stroke(*((b, a) if b[0] < a[0] else (a, b)), 0.014, dark)
            stroke((m - 0.052, z + 0.095), (m + 0.052, z + 0.095), 0.014, dark)
            for j, high in enumerate(strokes):
                x = m + 0.12 + 0.052 * j
                stroke((x, z + 0.028), (x + 0.012 * ((j + k) % 3 - 1), z + 0.028 + high), 0.013, dark)


def lines_thing():
    """The lines as a mark to read, before the wall at the height of the breast."""
    x = 0.5 * sum(W["x"])
    level = W["lines"][-1][0]
    last = [(CUBE, (0.0, 0.0, 0.0), (0.013, 0.004, 0.06), 0.0, 0.0, tone(CUT, 0.72), 0.0)]            # the last stroke of the highest line's date: a mark without a look is drawn as its box
    return dict(name="storm marks", verb="read", handle=(x, W["stand"], spec.QUAY_Z + 1.0), item="", after="", text=GAP,
                boxes=[(0, "B", "mark", (W["x"][0] + 0.40, W["face"], spec.QUAY_Z + level + 0.058), (0.01, 0.005, 0.03), 0.0, last)])
