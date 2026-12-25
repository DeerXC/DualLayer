"""What tells of the sea watch in the storm night (docs/DESIGN.md 8.9): the lines of old storms' water on a wall of the harbour, and Suzu's bag with the letters she never sent.

The lines are cut into the corner house's pier beside the way along the quay and stand there in every state (`water_lines`); in the storm night they are a thing to read.
The bag lies on a form of the market's upper hall in the storm night alone (`bag`), one letter beside it the look of the thing that is read. The words of both are drafts.
"""
import math

import numpy as np

from .. import spec
from ..solids import hall
from .aerial import curve_through
from .blocks import tone
from .looks import CUBE, PAPER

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


def shoe(mesh, x, y, z, turn):
    """A girl's shoe, its toe toward -x: a flat sole, the leather rounded over the toe, the dark opening behind."""
    leather, ca, sa = (0.30, 0.19, 0.15), math.cos(turn), math.sin(turn)

    def oval(off, up, sx, sy):
        return [(x + (px + off) * ca - py * sa, y + (px + off) * sa + py * ca, z + up) for px, py, _z in soft_ring(0.0, 0.0, 0.0, sx, sy, 0.8)]
    rows = [oval(0.0, 0.0, 0.225, 0.082), oval(0.0, 0.016, 0.225, 0.082), oval(0.005, 0.045, 0.205, 0.078), oval(0.032, 0.070, 0.140, 0.066)]
    for low, top, colour in zip(rows, rows[1:], (tone(leather, 0.6), leather, leather)):
        between(mesh, low, top, colour)
    filled(mesh, rows[-1], tone(leather, 0.35))


def bag(mesh):
    """A cloth bag that stands open, its strap fallen over the form, and beside it what she changed out of: a folded skirt, a blouse with its ribbon, her shoes on the floor."""
    fx, y, z = form()
    x = fx - B["back"]
    wide, deep, high = B["size"]
    canvas, dark, inside = B["canvas"], tone(B["canvas"], 0.72), tone(B["canvas"], 0.35)

    def round_bag(share, up, sag=0.0):
        """A ring of the bag, `share` of its size, `up` over the form; `sag`: how far the middles of its long sides hang under its ends."""
        return [(px, py, pz - sag * (1.0 - abs(py - y) / (0.5 * wide * share))) for px, py, pz in soft_ring(x, y, z + up, deep * share, wide * share, 0.42)]
    with mesh.part("cloth", False):
        rings = [round_bag(0.94, 0.0), round_bag(1.0, 0.03), round_bag(1.0, 0.45 * high), round_bag(0.95, 0.80 * high, 0.015), round_bag(0.92, high, 0.035)]
        for low, top in zip(rings, rings[1:]):
            between(mesh, low, top, canvas)
        lip = round_bag(0.80, high - 0.008, 0.035)
        between(mesh, rings[-1], lip, dark)
        well = round_bag(0.76, 0.55 * high)
        between(mesh, well, lip, inside, inward=True)
        filled(mesh, well, inside)
        side = x + 0.5 * deep
        points = [np.array(p) for p in ((side - 0.012, y + 0.36 * wide, z + 0.90 * high), (side + 0.012, y + 0.36 * wide, z + 0.45 * high), (side + 0.05, y + 0.42 * wide, z + 0.02), (fx + 0.205, y + 0.40 * wide, z + 0.008),
                                        (fx + 0.216, y + 0.18 * wide, z - 0.13), (fx + 0.216, y - 0.06 * wide, z - 0.17), (fx + 0.214, y - 0.24 * wide, z - 0.10), (fx + 0.200, y - 0.40 * wide, z + 0.008),
                                        (side + 0.04, y - 0.42 * wide, z + 0.02), (side + 0.012, y - 0.36 * wide, z + 0.45 * high), (side - 0.012, y - 0.36 * wide, z + 0.90 * high))]
        line = curve_through(points[0] - (0.0, 0.0, 0.05), points, 3)
        for a, b in zip(line, line[1:]):
            mesh.tube(a, b, 0.011, 0.011, dark, n=5, cap=False)
        x, cy = fx, y - B["clothes"]
        folded(mesh, x, cy, z, 0.30, 0.36, 0.075, (0.24, 0.30, 0.46))
        folded(mesh, x + 0.005, cy + 0.01, z + 0.075, 0.27, 0.32, 0.055, (0.94, 0.93, 0.88))
        top = z + 0.132
        for s in (-1, 1):                                                                 # the wide collar of the blouse, turned toward the door
            mesh.quad((x - 0.11, cy + 0.01, top), (x + 0.02, cy + 0.01, top), (x + 0.02, cy + 0.01 + 0.13 * s, top), (x - 0.11, cy + 0.01 + 0.13 * s, top), (0.24, 0.30, 0.46))
            mesh.quad((x - 0.11, cy + 0.01 + 0.13 * s, top), (x + 0.02, cy + 0.01 + 0.13 * s, top), (x + 0.02, cy + 0.01, top), (x - 0.11, cy + 0.01, top), (0.24, 0.30, 0.46))
    with mesh.part("flower", False):                                                      # her ribbon: a bow and its two tails
        red, bx, by = (0.86, 0.18, 0.16), x + 0.045, cy + 0.01
        for s in (-1, 1):
            mesh.blob(np.array([bx, by + 0.045 * s, top + 0.012]), 0.034, 0.45, red, np.random.default_rng(3), colvar=0.0)
            tail = [(bx, by, top + 0.006), (bx + 0.075, by + 0.022 * s, top + 0.004), (bx + 0.080, by + 0.055 * s, top + 0.004), (bx + 0.008, by + 0.018 * s, top + 0.006)]
            mesh.quad(*tail, red)
            mesh.quad(*tail[::-1], red)
        mesh.box((bx, by, top + 0.014), (0.024, 0.022, 0.024), 0.0, red)
        letters(mesh)
    with mesh.part("wood", False):
        for s in (-1, 1):
            shoe(mesh, x + 0.34, cy + 0.055 * s, hall.FLOOR, 0.10 * s)


STAMP, ADDRESS = (0.38, 0.50, 0.62), (0.24, 0.24, 0.34)


def letters(mesh):
    """The letters in the mouth of the bag, a bundle and one that has slipped, each with its red edge, a stamp and the lines of an address; the rearmost shows the edges of its flap behind."""
    x, y, z = form()
    x, z = x - B["back"], z + B["size"][2]
    for k, (u, v, w, lean) in enumerate(((-0.03, 0.02, 0.055, 0.05), (-0.018, 0.0, 0.045, -0.04), (-0.006, 0.015, 0.05, 0.02), (0.008, -0.01, 0.035, -0.10), (0.024, 0.045, 0.02, 0.16))):
        ca, sa = math.cos(lean), math.sin(lean)
        shade = 0.88 + 0.04 * (k % 3)
        rows = [((0.0, 0.0, 0.0), (0.004, 0.165, 0.115), tone(PAPER, shade), 0.0), ((0.004, 0.06, 0.035), (0.002, 0.022, 0.028), STAMP, 0.0), ((0.004, -0.02, 0.028), (0.002, 0.09, 0.006), ADDRESS, 0.0),
                ((0.004, -0.02, 0.008), (0.002, 0.075, 0.006), ADDRESS, 0.0), ((0.0, 0.0, 0.054), (0.006, 0.165, 0.007), (0.72, 0.26, 0.22), 0.0)]
        if k == 0:
            rows += [((-0.004, 0.041 * side, 0.034), (0.002, 0.09, 0.004), tone(PAPER, 0.5), 0.52 * side) for side in (-1, 1)]
        for (du, dv, dw), size, colour, tilt in rows:
            mesh.box((x + u + du * ca - dv * sa, y + v + du * sa + dv * ca, z + w + dw), size, lean, colour, tilt=(0.0, tilt))


def lines_thing():
    """The lines as a mark to read, before the wall at the height of the breast."""
    x = 0.5 * sum(W["x"])
    level = W["lines"][-1][0]
    last = [(CUBE, (0.0, 0.0, 0.0), (0.013, 0.004, 0.06), 0.0, 0.0, tone(CUT, 0.72), 0.0)]            # the last stroke of the highest line's date: a mark without a look is drawn as its box
    return dict(name="storm marks", verb="read", handle=(x, W["stand"], spec.QUAY_Z + 1.0), item="", after="", text=MARKS,
                boxes=[(0, "B", "mark", (W["x"][0] + 0.40, W["face"], spec.QUAY_Z + level + 0.058), (0.01, 0.005, 0.03), 0.0, last)])


def bag_thing():
    """The bag as a mark to read: its look is the one letter that lies on the form before the bag, inside the loop of the strap: the view of a sheet (TownSession LookAtSheet) has it in the middle and the whole bag over it (the rest is in `bag`: the parts of looks near an eye are few,
    tests/test_things.cpp)."""
    x, y, z = form()
    look = [(CUBE, (0.0, 0.0, 0.0), (0.115, 0.165, 0.005), 0.0, 0.0, PAPER, 0.0), (CUBE, (0.035, 0.06, 0.003), (0.028, 0.022, 0.002), 0.0, 0.0, STAMP, 0.0),
            (CUBE, (0.0, -0.01, 0.003), (0.007, 0.09, 0.002), 0.0, 0.0, ADDRESS, 0.0)]
    return dict(name="suzu bag", verb="read", handle=(x + 0.3, y, hall.FLOOR + 1.0), item="", after="", text=LETTERS,
                boxes=[(0, "B", "mark", (x + B["letter"], y, z + 0.004), (0.06, 0.085, 0.004), 0.12, look)])
