"""What tells of the sea watch in the storm night (docs/DESIGN.md 8.9): the lines of old storms' water on a wall of the harbour, and Suzu's bag with the letters she never sent.

The lines are cut into the corner house's pier beside the way along the quay and stand there in every state (`water_lines`); in the storm night they are a thing to read.
The bag lies on a form of the market's upper hall in the storm night alone (`bag_thing`), one letter before it. The words of both are drafts.
"""
import math

import numpy as np

from .. import spec
from ..solids import hall
from . import pieces
from .blocks import tone
from .looks import CUBE

W, B = spec.WATER_LINES, spec.SUZU_BAG
MARKS = "THE LINES OF OLD HIGH WATER. THE HIGHEST IS OVER MY HEAD."          # what the two say when they are read: drafts, for the author to correct
LETTERS = "SUZU'S BAG. LETTERS TO ME. SHE SENT NONE OF THEM."
CUT, LIP = (0.16, 0.19, 0.24), (0.95, 0.93, 0.86)      # a stroke of the chisel, painted dark; the pale edge under it


def water_lines(mesh, faces):
    """The lines on the wall that is drawn (drawn.Faces): for each the level, a small triangle standing on its point over it, and the strokes of a date that no longer reads.
    Returns what found no wall, as the other hung things do (world.objects `homeless`): the pier is of the house's own mesh, so without the art there is none."""
    x0, x1 = W["x"]
    bare = []

    def depth(x, z):
        t = faces.first((x, W["from"], z), (0.0, 1.0, 0.0), 3.0)
        return None if t is None else W["from"] + t - 0.008

    def stroke(a, b, wide, colour):
        """A straight stroke `wide` thick from a to b (x, z), in pieces that each lie on their own part of the wall: its corner strip, its plaster and the stones of the arch stand at different depths."""
        a, b = np.asarray(a, float), np.asarray(b, float)
        n = max(1, math.ceil(np.linalg.norm(b - a) / 0.035))
        way = (b - a) / np.linalg.norm(b - a)
        off = 0.5 * wide * np.array([-way[1], way[0]])
        for k in range(n):
            p, q = a + (b - a) * k / n, a + (b - a) * (k + 1) / n
            y = depth(*(0.5 * (p + q)))
            if y is None:
                bare.append("storm marks")
                continue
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
    return bare[:1]


def form():
    """(x, y, z): the place on the form in the upper hall that the bag stands on, on its top."""
    u0, u1, _v0, v1, top = spec.HALL_UPPER["furniture"][B["on"]]
    return hall.CX + 0.5 * (u0 + u1), hall.Y0 + v1 - B["end"], hall.FLOOR + top


def soft_ring(x, y, z, sx, sy, square=0.55, n=16):
    """The points of a rounded rectangle sx by sy round (x, y) at height z: `square` 1 is an ellipse, near 0 a sharp corner."""
    out = []
    for k in range(n):
        t = 2.0 * math.pi * (k + 0.5) / n
        out.append((x + 0.5 * sx * math.copysign(abs(math.cos(t)) ** square, math.cos(t)), y + 0.5 * sy * math.copysign(abs(math.sin(t)) ** square, math.sin(t)), z))
    return out


def between(mesh, low, top, colour, inward=False):
    """The wall between two rings, seen from outside (or from inside)."""
    n = len(low)
    for k in range(n):
        a, b, c, d = low[k], low[(k + 1) % n], top[(k + 1) % n], top[k]
        mesh.quad(*((b, a, d, c) if inward else (a, b, c, d)), colour)


def filled(mesh, points, colour):
    """A ring filled, seen from above."""
    middle = tuple(np.mean(points, axis=0))
    for k in range(len(points)):
        mesh.tri(middle, points[k], points[(k + 1) % len(points)], colour)


def folded(mesh, x, y, z, sx, sy, high, colour):
    """A folded piece of cloth: a soft slab, its edges round, with the line of the fold along them."""
    rings = [soft_ring(x, y, z + f * high, s * sx, s * sy, 0.35) for f, s in ((0.0, 0.95), (0.25, 1.0), (0.47, 1.0), (0.5, 0.965), (0.53, 1.0), (0.78, 1.0), (1.0, 0.94))]
    for k, (low, top) in enumerate(zip(rings, rings[1:])):
        between(mesh, low, top, tone(colour, 0.7) if k in (2, 3) else colour)
    filled(mesh, rings[-1], colour)


def lines_thing():
    """The lines as a mark to read, before the wall at the height of the breast."""
    x = 0.5 * sum(W["x"])
    level = W["lines"][-1][0]
    last = [(CUBE, (0.0, 0.0, 0.0), (0.013, 0.004, 0.06), 0.0, 0.0, tone(CUT, 0.72), 0.0)]            # the last stroke of the highest line's date: a mark without a look is drawn as its box
    return dict(name="storm marks", verb="read", handle=(x, W["stand"], spec.QUAY_Z + 1.0), item="", after="", text=MARKS,
                boxes=[(0, "B", "mark", (W["x"][0] + 0.40, W["face"], spec.QUAY_Z + level + 0.058), (0.01, 0.005, 0.03), 0.0, last)])


def bag_thing():
    """The bag as a mark to read: a cloth bag that stands open, letters in it, and beside it what she changed out of: a folded skirt, a blouse with its ribbon, her shoes on the floor
    (art/close/things.py). Its box is the one letter that lies on the form before the bag, inside the loop of the strap: the view of a sheet (scene/SheetView.h) has it in the middle
    and the whole bag over it."""
    fx, y, z = form()
    x, turn = fx - B["back"], 0.12
    middle = (fx + B["letter"], y, z + 0.004)

    def there(name, at):
        return pieces.close_look(name, pieces.beside(middle, turn, at), -turn)
    look = pieces.close_look("letter", (0.0, 0.0, -0.0022), 0.5 * math.pi) + there("suzu bag", (x, y, z)) + there("clothes", (fx, y - B["clothes"], z)) + there("shoes", (fx + 0.34, y - B["clothes"], hall.FLOOR))
    return dict(name="suzu bag", verb="read", handle=(fx + 0.3, y, hall.FLOOR + 1.0), item="", after="", text=LETTERS,
                boxes=[(0, "B", "mark", middle, (0.06, 0.085, 0.004), turn, look)])
