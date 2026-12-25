"""What tells of the family at home (docs/DESIGN.md 8.11, 5.1; spec.HOME), in the keeper's cottage (island/solids/cottage.py, whose frame is used here: u east, v north):

    the key hooks      a board of hooks beside the door. The studio's spare key went missing long ago: its hook is empty in every state, and the pale shape of the bunch is left on the board
    the drawings       Sora's, in coloured chalk on the wall over the bed: Mum with her camera, a small one holding her hand, and the photo studio with the sign of a camera. No writing
    the note           Teru's to Sora, on the table from the festival night on

The drawings and the board stand there in every state, as a wall does not change with the story; the two are things to read in the storm night alone. Their words are drafts.
"""
import math

import numpy as np

from .. import spec
from ..solids import cottage as CS
from .blocks import tone
from .looks import CUBE, CYLINDER, INK, PAPER

H = spec.HOME
SHADES = (0.93, 1.0, 1.07)                             # how the colour of a stick of chalk varies along a line: in steps, as each shade is a material of the town file
HOOK_LINE = "THE KEY HOOKS. ONLY THE SPARE KEY OF THE STUDIO IS MISSING."          # what the two say when they are read: drafts, for the author to correct
DRAWINGS_LINE = "SORA'S CHALK. MUM, AND THE PHOTO STUDIO."
BOARD, BRASS, KEY, PALE = (0.34, 0.42, 0.44), (0.74, 0.58, 0.32), (0.56, 0.54, 0.50), (0.45, 0.55, 0.57)
RING = 0.022                                           # UNITS: metres: the radius of a bunch's ring at size 1
HOOK = (0.028, 0.018), (0.004, 0.026), (0.0, 0.040), (0.016, 0.050)      # a hook from the board out: over its foot, off the board
BLUE, BRICK, GREEN, OCHRE = (0.16, 0.26, 0.46), (0.70, 0.24, 0.20), (0.24, 0.44, 0.30), (0.80, 0.42, 0.06)      # Sora's chalks, darker than the lime of the wall


class Wall:
    """A wall of the room as a sheet: `a` metres to the right of a reader who faces it, `w` metres over the floor, `out` metres off it."""

    def __init__(self, origin, right, out):
        self.o, self.r, self.n = np.array(origin, float), np.array(right, float), np.array(out, float)

    def at(self, a, w, out=0.0):
        return self.o + a * self.r + (0.0, 0.0, w) + out * self.n

    def stroke(self, m, p, q, wide, colour, out):
        """A straight stroke `wide` thick from p to q (a, w)."""
        p, q = np.asarray(p, float), np.asarray(q, float)
        long = np.linalg.norm(q - p)
        off = 0.5 * wide * np.array([p[1] - q[1], q[0] - p[0]]) / long
        m.quad(*[tuple(self.at(*x, out)) for x in (p - off, q - off, q + off, p + off)], colour)


def door_wall():
    """The inner face of the north wall, from the middle of the door to the east."""
    return Wall((CS.cottage_x(0.0), CS.cottage_y(CS.D - CS.WALL), CS.FLOOR), (1.0, 0.0, 0.0), (0.0, -1.0, 0.0))


def bed_wall():
    """The inner face of the west wall, from the south wall to the north."""
    return Wall((CS.cottage_x(-CS.HALF + CS.WALL), CS.cottage_y(CS.WALL), CS.FLOOR), (0.0, 1.0, 0.0), (1.0, 0.0, 0.0))


# ---------------------------------------------------------------------------------------------------- the key hooks

def hook_places():
    """(a, w) of the hooks on the wall by the door, from the left."""
    k = H["hooks"]
    return [(k["from"] + i * k["step"], k["high"]) for i in range(k["count"])]


def fanned(keys, big):
    """The keys of a bunch as they hang from its ring, seen from the hook (a, w): for each the foot of its bow, the way it points, and its length."""
    r = RING * big
    out = []
    for i in range(keys):
        lean = math.radians(-24.0 + 48.0 * (i + 0.5) / keys)
        d = (math.sin(lean), -math.cos(lean))
        out.append(((0.5 * r * d[0], -1.4 * r), d, (0.085 + 0.012 * (i % 3)) * big))
    return out


def bunch(m, wall, a, w, keys, tag, big):
    """A bunch on the hook at (a, w): a ring, its keys fanned a little, each with a bow, a shaft and a bit, and a wooden tag in bands of the colours `tag`."""
    out, r = 0.030, RING * big

    def rod(p, q, thick, colour, o=out):
        more = 0.4 * thick * (np.subtract(q, p) / np.linalg.norm(np.subtract(q, p)))      # each a little into the next: no gap at a bend
        m.tube(wall.at(*(p - more), o), wall.at(*(q + more), o), thick, thick, colour, n=6)

    def ring(c, radius, thick, colour, o=out, n=12):
        for i in range(n):
            t0, t1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
            rod((c[0] + radius * math.cos(t0), c[1] + radius * math.sin(t0)), (c[0] + radius * math.cos(t1), c[1] + radius * math.sin(t1)), thick, colour, o)
    ring((a, w - r), r, 0.0035, BRASS)
    for i, (foot, d, long) in enumerate(fanned(keys, big)):
        o, side, top = out + 0.006 * (i % 2), (-d[1], d[0]), (a + foot[0], w + foot[1])

        def along(s, t=0.0, top=top, d=d, side=side):
            return top[0] + s * d[0] + t * side[0], top[1] + s * d[1] + t * side[1]
        colour = tone((BRASS, KEY)[i % 2], 0.92 + 0.08 * (i % 3))
        ring(along(0.014 * big), 0.013 * big, 0.0035, colour, o, n=8)
        rod(along(0.027 * big), along(long), 0.0042, colour, o)
        for s in (0.006, 0.020):
            rod(along(long - s), along(long - s, 0.015 * big), 0.0042, colour, o)
    if tag:
        with m.part("wood", False):
            c = a + 0.044 * big
            m.tube(wall.at(a + 0.4 * r, w - 1.8 * r, out), wall.at(c, w - 0.052 * big, out), 0.002, 0.002, INK, n=4)
            for i, colour in enumerate(tag):
                h = 0.022 * big
                p = wall.at(c, w - 0.052 * big - (i + 0.5) * h, out)
                m.box(p, (0.026 * big, 0.012, h), 0.0, colour)


def key_board(m):
    """The board with its hooks and the bunches that hang there in every state: the hook `empty` hangs bare."""
    k, wall = H["hooks"], door_wall()
    places = hook_places()
    mid, half = 0.5 * (places[0][0] + places[-1][0]), 0.5 * (places[-1][0] - places[0][0]) + k["margin"]
    with m.part("wood", False):
        top = k["high"] + k["over"]
        m.box(wall.at(mid, top - 0.5 * k["board"], 0.009), (2 * half, 0.018, k["board"]), 0.0, BOARD)
        m.box(wall.at(mid, top + 0.008, 0.016), (2 * half + 0.03, 0.034, 0.016), 0.0, tone(BOARD, 1.2))
    with m.part("iron", False):
        for i, (a, w) in enumerate(places):
            for (h0, o0), (h1, o1) in zip(HOOK, HOOK[1:]):
                m.tube(wall.at(a, w + h0, o0), wall.at(a, w + h1, o1), 0.0055, 0.0055, BRASS, n=6)
            m.tube(wall.at(a, w + 0.028, 0.018), wall.at(a, w + 0.028, 0.021), 0.014, 0.014, tone(BRASS, 0.8), n=10)      # the plate it is screwed on by
            if i != k["empty"]:
                keys, tag, big = k["bunches"][i]
                bunch(m, wall, a, w, keys, {"green": (GREEN,) * 2, "ochre": (OCHRE,) * 2, "": ()}[tag], big)


def trace():
    """The shape the missing bunch has left on the board, from its hook (a, w): the discs (centre, radius) of its ring and the bows, the bars (from, to, width) of the shafts and the bits."""
    k = H["hooks"]
    keys, _tag, big = k["bunches"][k["empty"]]
    r = RING * big
    discs, bars = [((0.0, -r), 1.15 * r)], []
    for foot, d, long in fanned(keys, big):
        foot, d, side = np.array(foot), np.array(d), np.array((-d[1], d[0]))
        discs.append((foot + 0.014 * big * d, 0.018 * big))
        bit = foot + (long - 0.013) * d
        bars += [(foot + 0.02 * big * d, foot + long * d, 0.012 * big), (bit, bit + 0.02 * big * side, 0.022)]
    return discs, bars


def pale_trace(m):
    """The trace as it is seen before the storm; in the storm night it is the look of the mark to read (hook_thing)."""
    k, wall = H["hooks"], door_wall()
    hook = np.array(hook_places()[k["empty"]])
    discs, bars = trace()
    with m.part("wood", False):
        for c, r in discs:
            m.tube(wall.at(*(hook + c), 0.0185), wall.at(*(hook + c), 0.020), r, r, PALE, n=16)
        for p, q, wide in bars:
            wall.stroke(m, hook + p, hook + q, wide, PALE, 0.020)


def hook_thing():
    """The empty place as a mark to read in the storm night: the trace, paler than the board, where the sun of years has not reached it."""
    k, wall = H["hooks"], door_wall()
    a, w = hook_places()[k["empty"]]
    middle = 0.07 * k["bunches"][k["empty"]][2]
    c = wall.at(a, w - middle, 0.019)

    def disc(at, radius):
        return CYLINDER, (at[0], 0.0, middle + at[1]), (2 * radius, 2 * radius, 0.002), 0.0, 0.5 * math.pi, PALE, 0.0

    def bar(p, q, wide):
        """A flat bar from p to q in the plane of the board: turned a quarter, a part has the way off the wall as its own u, and tilts round that."""
        way = np.subtract(q, p)
        at = 0.5 * np.add(p, q)
        return CUBE, (at[0], 0.0, middle + at[1]), (0.002, wide, float(np.linalg.norm(way))), 0.5 * math.pi, -math.atan2(way[0], way[1]), PALE, 0.0
    discs, bars = trace()
    look = [disc(*d) for d in discs] + [bar(*b) for b in bars]
    x, y, _z = wall.at(a, 0.0, k["stand"])
    return dict(name="key hook", verb="read", handle=(x, y, CS.FLOOR + 1.0), item="", after="", text=HOOK_LINE,
                boxes=[(0, "B", "mark", tuple(c), (0.05, 0.002, middle), 0.0, look)])


# ---------------------------------------------------------------------------------------------------- Sora's drawings

def oval(cx, cy, rx, ry, t0=0.0, t1=360.0, n=14):
    """Points of an ellipse round (cx, cy) from the angle t0 to t1 (degrees), as a hand draws one."""
    return [(cx + rx * math.cos(math.radians(t0 + (t1 - t0) * i / n)), cy + ry * math.sin(math.radians(t0 + (t1 - t0) * i / n))) for i in range(n + 1)]


def scribble(x0, x1, y0, y1, step):
    """One zigzag that fills a rectangle, as a child colours one in."""
    n = max(2, int((y1 - y0) / step))
    return [(x1 if i % 2 else x0, y0 + (y1 - y0) * i / n) for i in range(n + 1)]


# a line of the drawing: its colour, its width, its points (metres from the lower left corner of the drawing)
DRAWING = [
    # the studio: a house with a sign in the shape of a camera on an arm, a window full of small pictures, a red door
    (BLUE, 0.016, [(0.06, 0.02), (0.05, 0.44), (0.62, 0.45), (0.61, 0.02)]), (BRICK, 0.016, [(0.0, 0.43), (0.34, 0.68), (0.68, 0.44)]), (BRICK, 0.011, [(0.10, 0.47), (0.34, 0.63), (0.57, 0.48), (0.18, 0.49), (0.34, 0.59), (0.49, 0.49)]),
    (BRICK, 0.013, [(0.43, 0.02), (0.43, 0.30), (0.55, 0.31), (0.55, 0.02)]), (BRICK, 0.012, scribble(0.45, 0.535, 0.03, 0.29, 0.026)),
    (BLUE, 0.012, [(0.11, 0.13), (0.11, 0.33), (0.37, 0.34), (0.37, 0.12), (0.11, 0.13)]),
    (OCHRE, 0.010, [(0.14, 0.25), (0.14, 0.31), (0.21, 0.31), (0.21, 0.25), (0.14, 0.25)]), (GREEN, 0.010, [(0.25, 0.25), (0.25, 0.31), (0.33, 0.31), (0.33, 0.24), (0.25, 0.25)]),
    (BRICK, 0.010, [(0.15, 0.15), (0.15, 0.21), (0.22, 0.21), (0.22, 0.15), (0.15, 0.15)]), (OCHRE, 0.010, [(0.26, 0.15), (0.26, 0.21), (0.33, 0.20), (0.33, 0.15), (0.26, 0.15)]),
    (BLUE, 0.013, [(0.62, 0.385), (0.79, 0.38)]), (BLUE, 0.009, [(0.70, 0.38), (0.70, 0.34)]), (BLUE, 0.014, [(0.65, 0.22), (0.65, 0.31), (0.68, 0.31), (0.69, 0.335), (0.73, 0.335), (0.74, 0.31), (0.77, 0.31), (0.77, 0.22), (0.65, 0.22)]), (BRICK, 0.012, oval(0.71, 0.265, 0.028, 0.028, n=10)),
    # Mum: long hair, a round face with a smile, a yellow dress, her camera before her on its strap
    (BLUE, 0.013, oval(1.02, 0.66, 0.072, 0.080)), (BRICK, 0.010, oval(1.02, 0.655, 0.036, 0.036, 205.0, 335.0, 6)), (BLUE, 0.014, oval(0.995, 0.675, 0.004, 0.012, 0.0, 300.0, 4)), (BLUE, 0.014, oval(1.045, 0.675, 0.004, 0.012, 0.0, 300.0, 4)),
    (BLUE, 0.020, [(0.945, 0.50), (0.925, 0.60), (0.94, 0.72), (1.00, 0.765), (1.06, 0.76), (1.105, 0.71), (1.115, 0.60), (1.10, 0.50)]), (BLUE, 0.014, [(0.955, 0.52), (0.945, 0.68), (0.98, 0.74), (1.05, 0.745), (1.09, 0.69), (1.09, 0.53)]),
    (OCHRE, 0.016, [(0.99, 0.565), (0.90, 0.20), (1.15, 0.19), (1.05, 0.565), (0.99, 0.565)]), (OCHRE, 0.013, [(1.00, 0.52), (1.05, 0.50), (0.975, 0.45), (1.075, 0.42), (0.955, 0.37), (1.095, 0.34), (0.935, 0.29), (1.115, 0.265), (0.915, 0.225)]),
    (BLUE, 0.013, [(0.985, 0.19), (0.98, 0.03), (0.95, 0.02)]), (BLUE, 0.013, [(1.075, 0.19), (1.08, 0.03), (1.115, 0.02)]),
    (BLUE, 0.013, [(0.985, 0.50), (0.90, 0.42), (0.97, 0.40)]), (BLUE, 0.013, [(1.065, 0.50), (1.18, 0.36), (1.245, 0.29)]),
    (BRICK, 0.014, [(0.97, 0.37), (0.97, 0.45), (1.07, 0.45), (1.07, 0.37), (0.97, 0.37)]), (BRICK, 0.012, oval(1.02, 0.41, 0.022, 0.022, n=8)),
    # the small one at her hand
    (BLUE, 0.012, oval(1.34, 0.37, 0.058, 0.060)), (BRICK, 0.009, oval(1.34, 0.365, 0.026, 0.026, 205.0, 335.0, 5)), (BLUE, 0.013, oval(1.32, 0.38, 0.003, 0.009, 0.0, 300.0, 4)), (BLUE, 0.013, oval(1.362, 0.38, 0.003, 0.009, 0.0, 300.0, 4)),
    (BLUE, 0.016, [(1.285, 0.40), (1.30, 0.435), (1.335, 0.44), (1.36, 0.425), (1.385, 0.435), (1.398, 0.39)]),
    (GREEN, 0.014, [(1.30, 0.30), (1.29, 0.13), (1.40, 0.13), (1.38, 0.30), (1.30, 0.30)]), (GREEN, 0.012, scribble(1.305, 1.385, 0.14, 0.29, 0.03)),
    (BLUE, 0.012, [(1.30, 0.28), (1.245, 0.29)]), (BLUE, 0.012, [(1.385, 0.28), (1.45, 0.20)]), (BLUE, 0.012, [(1.32, 0.13), (1.315, 0.03), (1.29, 0.02)]), (BLUE, 0.012, [(1.37, 0.13), (1.375, 0.03), (1.40, 0.02)]),
    # the sun over them
    (OCHRE, 0.015, oval(0.84, 0.88, 0.060, 0.058)), *((OCHRE, 0.012, [(0.84 + 0.085 * math.cos(t), 0.88 + 0.085 * math.sin(t)), (0.84 + 0.13 * math.cos(t), 0.88 + 0.125 * math.sin(t))]) for t in np.linspace(0.2, 0.2 + 2 * math.pi, 9)[:-1]),
]
GROUND = (GREEN, 0.018, [(-0.03, 0.005), (0.32, -0.008), (0.71, 0.004), (1.10, -0.006), (1.50, 0.006)])      # the line they stand on: the thing that is read has it as its look


def chalk_lines(m):
    """The drawing on the wall, each line in pieces that thicken and thin as chalk does; a later line lies a little over an earlier one."""
    d, wall = H["drawing"], bed_wall()
    rng = np.random.default_rng(d["seed"])
    with m.part("trim", False):
        for k, (colour, wide, points) in enumerate(DRAWING):
            for p, q in zip(points, points[1:]):
                p, q = np.asarray(p, float), np.asarray(q, float)
                n = max(1, round(np.linalg.norm(q - p) / d["piece"]))
                for i in range(n):
                    a, b = p + (q - p) * (i - 0.06) / n, p + (q - p) * (i + 1.06) / n
                    wall.stroke(m, *((x[0] + d["at"][0], x[1] + d["at"][1]) for x in (a, b)), d["thick"] * wide * rng.uniform(0.78, 1.12), tone(colour, rng.choice(SHADES)), 0.003 + 0.00008 * k)


def drawing_thing():
    """The drawing as a mark to read in the storm night, from beside the bed: its box is as large as the drawing, for the view that reads it
    (scene/SheetView.h), and its look is the line of the ground under the figures."""
    d, wall = H["drawing"], bed_wall()
    colour, wide, points = GROUND
    mid, w, up = d["at"][0] + 0.75, d["at"][1], 0.50      # the drawing is 1.5 wide and 1.0 high
    look = []
    for (a0, h0), (a1, h1) in zip(points, points[1:]):                        # the box is turned to the wall: its u runs to the south, its v off the wall
        look.append((CUBE, (0.75 - 0.5 * (a0 + a1), 0.0, 0.5 * (h0 + h1) - up), (a1 - a0 + 0.01, 0.002, d["thick"] * wide), 0.0, 0.0, colour, 0.0))
    x, y, _z = wall.at(d["reader"][1], 0.0, d["reader"][0])
    return dict(name="chalk drawings", verb="read", handle=(x, y, CS.FLOOR + 1.0), item="", after="", text=DRAWINGS_LINE,
                boxes=[(0, "B", "mark", tuple(wall.at(mid, w + up, 0.004)), (0.75, 0.002, up), -0.5 * math.pi, look)])


# ---------------------------------------------------------------------------------------------------- the note

def note(m):
    """Teru's note to Sora on the table, a pencil over it: a sheet with a fold and a few lines that no eye can read as words."""
    n = H["note"]
    (x, y), z, turn = n["at"], CS.FLOOR + n["high"], math.radians(n["turn"])
    ca, sa = math.cos(turn), math.sin(turn)
    wide, deep = n["size"]

    def at(a, b, h=0.0):
        return x + a * ca - b * sa, y + a * sa + b * ca, z + h
    with m.part("trim", False):
        for lo, hi, lift, shade in ((-0.5, 0.0, (0.004, 0.001), 1.0), (0.0, 0.5, (0.001, 0.010), 1.05)):
            m.quad(at(-0.5 * wide, lo * deep, lift[0]), at(0.5 * wide, lo * deep, lift[0]), at(0.5 * wide, hi * deep, lift[1]), at(-0.5 * wide, hi * deep, lift[1]), tone(PAPER, shade))
        for k, share in enumerate(n["lines"]):
            if not share:
                continue                                                        # the gap before the last line
            b = (0.36 - 0.13 * k) * deep
            h = 0.0015 + (0.001 + 0.009 * b / (0.5 * deep) if b > 0 else 0.001 - 0.003 * b / (0.5 * deep))
            m.box(at((share - 1.0) * 0.4 * wide, b, h), (0.8 * wide * share, 0.004, 0.001), turn, INK)
    with m.part("wood", False):
        m.tube(at(0.10 * wide, -0.42 * deep, 0.010), at(0.62 * wide, -0.05 * deep, 0.010), 0.004, 0.004, OCHRE, n=6)


def standing(m):
    """What is there in every state."""
    key_board(m)
    chalk_lines(m)


def things():
    return [hook_thing(), drawing_thing()]
