"""The furniture of the rooms (docs/DESIGN.md 6.9, One set of furniture): one form of each thing, for the rooms made by hand and for those of the generator alike.

Each function draws into a frame `at`: parts/goods.py At in the generator, art/harbour/furnish.py Pen in Blender. The origin is the middle of the thing's place on the floor, u to the right
of who stands before it, its front toward -v, w up. UNITS: metres. What differs from room to room is given: the size, the wood, the turn; a seed only shuffles what lies on a board.
Nothing here is solid: what stops a body is the box of island/solids or of the scene that places the thing.
"""
import math
from typing import NamedTuple

from .parts.blocks import tone


class Wood(NamedTuple):
    """The two tones of a piece: its posts and edges, its boards; `role` a role of the materials (mesh.ROLES): paint keeps more of its colour as `trim`."""
    frame: tuple
    board: tuple
    role: str = "wood"


OAK = Wood((0.52, 0.37, 0.24), (0.64, 0.47, 0.31))
STRAW, LINEN, WOOL = (0.76, 0.64, 0.42), (0.80, 0.76, 0.66), (0.72, 0.68, 0.58)
IRON, STEEL, BRASS = (0.16, 0.17, 0.19), (0.44, 0.44, 0.43), (0.74, 0.58, 0.32)
SPINES = ((0.52, 0.24, 0.20), (0.26, 0.36, 0.46), (0.34, 0.42, 0.32), (0.68, 0.54, 0.34))      # the bindings of books: brick, blue, green, ochre


def chair(at, wood=OAK, seat=STRAW, size=1.0):
    """A kitchen chair: legs that spread a little, a woven seat, a back of three slats that leans."""
    s = size
    w, d, high = 0.205 * s, 0.195 * s, 0.45 * s
    for a in (-1, 1):
        at.bar(wood.role, (a * (w + 0.02), -d - 0.02, 0.0), (a * w, -d, high), 0.021 * s, wood.frame, n=6)
        at.line(wood.role, [(a * (w + 0.02), d + 0.035, 0.0), (a * w, d, high), (a * (w - 0.012), d + 0.085 * s, 0.94 * s)], 0.021 * s, wood.frame, n=6)
        at.bar(wood.role, (a * (w + 0.01), -d - 0.01, 0.22 * s), (a * (w + 0.01), d + 0.018, 0.22 * s), 0.013, wood.frame, n=5)
    for v, h in ((-d - 0.012, 0.17), (d + 0.02, 0.27)):
        at.bar(wood.role, (-w - 0.01, v, h * s), (w + 0.01, v, h * s), 0.013, wood.frame, n=5)
    at.box("cloth", -w - 0.022, w + 0.022, -d - 0.022, d + 0.016, high - 0.022, high + 0.022, seat)
    for h in (0.60, 0.74, 0.88):
        lean = d + 0.085 * s * (h * s - high) / (0.94 * s - high)
        at.sub(0.0, lean, h * s, tilt=-0.17).box(wood.role, -w + 0.005, w - 0.005, -0.011, 0.011, -0.038, 0.038, wood.board)


def stool(at, wood=OAK, high=0.44, r=0.17):
    """A stool of three legs under a round seat."""
    at.lathe(wood.role, 0.0, 0.0, ((0.0, high - 0.045), (r - 0.012, high - 0.045), (r, high - 0.033), (r, high - 0.010), (r - 0.012, high), (0.0, high)), wood.board, n=18)
    for k in range(3):
        a = 2 * math.pi * k / 3 + 0.5
        at.bar(wood.role, (1.05 * r * math.cos(a), 1.05 * r * math.sin(a), 0.0), (0.62 * r * math.cos(a), 0.62 * r * math.sin(a), high - 0.04), 0.021, wood.frame, n=6)


def plank_seat(at, wide, deep, high, wood=OAK):
    """A bench: a thick board on two ends, a rail between them."""
    a, b = 0.5 * wide, 0.5 * deep
    at.box(wood.role, -a, a, -b, b, high - 0.05, high, wood.board)
    for s in (-1, 1):
        at.box(wood.role, *sorted((s * (a - 0.12), s * (a - 0.18))), -b + 0.03, b - 0.03, 0.0, high - 0.05, wood.frame)
    at.box(wood.role, -a + 0.15, a - 0.15, -0.02, 0.02, 0.45 * high, 0.45 * high + 0.07, wood.frame)


def table(at, wide=1.4, deep=0.8, high=0.74, wood=OAK):
    """A table: a top of four boards over an apron, square legs set in from its edge, a rail low down between them."""
    a, b, leg = 0.5 * wide, 0.5 * deep, 0.035
    for k in range(4):
        at.box(wood.role, -a, a, -b + 0.25 * deep * k + 0.003, -b + 0.25 * deep * (k + 1) - 0.003, high - 0.042, high, tone(wood.board, (1.0, 0.95, 1.04, 0.97)[k]))
    u, v = a - 0.09, b - 0.08
    at.box(wood.role, -u, u, -v, v, high - 0.135, high - 0.042, wood.frame)
    for su in (-1, 1):
        for sv in (-1, 1):
            at.box(wood.role, su * u - leg, su * u + leg, sv * v - leg, sv * v + leg, 0.0, high - 0.042, wood.frame)
        at.box(wood.role, su * u - 0.02, su * u + 0.02, -v, v, 0.15, 0.205, wood.frame)
    at.box(wood.role, -u, u, -0.02, 0.02, 0.15, 0.205, wood.frame)


def cupboard(at, wide, deep, high, wood=OAK, panel=None, doors=2):
    """A cupboard: a plinth, the body, a top that stands out, doors with a frame round their sunk panels (`panel`: their colour; two where the door is as tall as a person) and a knob each."""
    a, b, panel = 0.5 * wide, 0.5 * deep, panel or wood.board
    at.box(wood.role, -a + 0.03, a - 0.03, -b + 0.04, b, 0.0, 0.09, tone(wood.frame, 0.8))
    at.box(wood.role, -a, a, -b, b, 0.09, high - 0.045, wood.frame)
    at.box(wood.role, -a - 0.03, a + 0.03, -b - 0.03, b, high - 0.045, high, wood.board)
    step = (wide - 0.06) / doors
    for k in range(doors):
        u0, u1, w0, w1 = -a + 0.03 + step * k + 0.008, -a + 0.03 + step * (k + 1) - 0.008, 0.13, high - 0.085
        at.box(wood.role, u0, u1, -b - 0.010, -b, w0, w1, panel)
        edge = min(0.085, 0.2 * (u1 - u0))
        for a0, a1 in ((u0, u0 + edge), (u1 - edge, u1)):
            at.box(wood.role, a0, a1, -b - 0.034, -b - 0.008, w0, w1, wood.frame)
        rails = (w0, w0 + 0.42 * (w1 - w0), w1 - edge) if w1 - w0 > 1.2 else (w0, w1 - edge)
        for w in rails:
            at.box(wood.role, u0 + edge - 0.004, u1 - edge + 0.004, -b - 0.034, -b - 0.008, w, w + edge, wood.frame)
        knob = u1 - 0.035 if k < 0.5 * doors else u0 + 0.035
        at.bar("iron", (knob, -b - 0.030, 0.5 * (w0 + w1)), (knob, -b - 0.060, 0.5 * (w0 + w1)), 0.016, BRASS, n=10)


def shelf(at, wide, deep, high, boards, wood=OAK, top=True):
    """Open shelves: two sides, `boards` boards the same way apart (the lowest a hand over the floor), a top that stands out. Returns the heights of the boards and the clear height over each."""
    a, b, t = 0.5 * wide, 0.5 * deep, 0.028
    for s in (-1, 1):
        at.box(wood.role, *sorted((s * a, s * (a - t))), -b, b, 0.0, high - t, wood.frame)
    at.box(wood.role, -a + t, a - t, b - 0.012, b, 0.06, high - t, tone(wood.board, 0.80))
    if top:
        at.box(wood.role, -a - 0.02, a + 0.02, -b - 0.02, b, high - t, high, wood.frame)
    step = (high - 0.06 - t) / boards
    for k in range(boards):
        at.box(wood.role, -a + t, a - t, -b, b, 0.06 + step * k, 0.06 + step * k + t, wood.board)
    return [(0.06 + step * k + t, step - t) for k in range(boards)]


def books(at, u0, u1, high, rng, deep=0.2, spines=SPINES):
    """Books on a board from u0 to u1, their backs at v = 0 toward the front: in sets of one binding and one height, since single books of every colour are noise and a few broad blocks are read at once.
    WHY the trim: a cloth keeps so little colour that the bindings were one grey."""
    u, last = u0, None
    while True:
        k = int(rng.integers(len(spines)))
        k = (k + 1) % len(spines) if k == last else k
        t, h, last = rng.uniform(0.035, 0.055), high * rng.uniform(0.72, 0.94), k
        for i in range(int(rng.integers(3, 6))):
            if u + t > u1:
                return
            at.box("trim", u + 0.0015, u + t - 0.0015, 0.012 * (i % 2), deep, 0.0, h - 0.004 * (i % 3), tone(spines[k], (1.0, 0.93, 1.05)[i % 3]))
            u += t


def pad(at, role, u0, u1, v0, v1, w0, w1, colour, round_=0.06, n=5):
    """Something soft that lies: a slab whose edges are drawn in and whose top swells a little (a mattress, a pillow, a blanket). Its underside is not made."""
    cu, cv, a, b = 0.5 * (u0 + u1), 0.5 * (v0 + v1), 0.5 * (u1 - u0), 0.5 * (v1 - v0)
    r = min(round_, a, b)
    corner = [(math.cos(0.5 * math.pi * i / n), math.sin(0.5 * math.pi * i / n)) for i in range(n + 1)]

    def ring(inset, w):
        c = max(r - inset, 0.002)
        pts = []
        for (su, sv), turn in zip(((1, 1), (-1, 1), (-1, -1), (1, -1)), range(4)):
            for x, y in corner:
                x, y = ((x, y), (-y, x), (-x, -y), (y, -x))[turn]
                pts.append((cu + su * (a - r) + c * x, cv + sv * (b - r) + c * y, w))
        return pts
    h = w1 - w0
    e = min(r * 0.7, 0.45 * h)
    rings = [ring(0.35 * e, w0), ring(0.0, w0 + 0.45 * h), ring(0.08 * e, w1 - 0.75 * e), ring(0.45 * e, w1 - 0.22 * e), ring(1.15 * e, w1)]
    for low, top in zip(rings, rings[1:]):
        for i in range(len(low)):
            j = (i + 1) % len(low)
            at.quad(role, low[i], low[j], top[j], top[i], colour)
    top = rings[-1]
    for i in range(len(top)):
        at.tri(role, top[i], top[(i + 1) % len(top)], (cu, cv, w1 + 0.06 * h), colour)


def iron_bed(at, long, wide, high, iron, blanket, band=None, sheet=LINEN):
    """An iron bed along u, its head at -u: a bowed rail with bars at each end, a mattress, a pillow, the sheet turned down over a blanket with a band across it."""
    a, b, lie = 0.5 * long, 0.5 * wide, high - 0.17
    for s, h in ((-1, high + 0.48), (1, high + 0.20)):
        u = s * (a - 0.025)
        bow = [(u, b * math.cos(math.pi * k / 8), h - 0.16 + 0.16 * math.sin(math.pi * k / 8)) for k in range(9)]
        at.line("iron", [(u, b, 0.0), *bow, (u, -b, 0.0)], 0.019, iron, n=6)
        at.bar("iron", (u, -b, lie), (u, b, lie), 0.014, iron, n=5)
        for k in range(1, 6):
            v = b * (1.0 - k / 3.0)
            at.bar("iron", (u, v, lie), (u, v, h - 0.16 + 0.16 * math.sqrt(max(0.0, 1.0 - (v / b) ** 2))), 0.008, iron, n=4)
    for s in (-1, 1):
        at.bar("iron", (-a + 0.025, s * (b - 0.02), lie), (a - 0.025, s * (b - 0.02), lie), 0.018, iron, n=5)
    pad(at, "cloth", -a + 0.05, a - 0.05, -b + 0.03, b - 0.03, lie, high - 0.02, sheet)
    fold = -a + 0.62
    pad(at, "cloth", fold, a - 0.045, -b - 0.005, b + 0.005, lie - 0.10, high, blanket)
    pad(at, "cloth", fold - 0.10, fold + 0.07, -b - 0.008, b + 0.008, lie - 0.08, high + 0.010, tone(sheet, 1.06), 0.03)
    if band:
        pad(at, "cloth", a - 0.50, a - 0.34, -b - 0.008, b + 0.008, lie - 0.101, high + 0.004, band, 0.02)
    pad(at, "cloth", -a + 0.09, -a + 0.47, -b + 0.12, b - 0.12, high - 0.03, high + 0.095, tone(sheet, 1.08), 0.10)


def hem(at, wide, drop, colour, role="cloth"):
    """The side of a table cloth: it falls from the origin toward -v's side of the table, straight at its edge and in a few soft folds."""
    n = max(6, int(wide / 0.06))

    def out(k, w):
        return -0.006 - (0.014 + 0.012 * math.sin(2.1 * k) + 0.008 * math.sin(3.7 * k + 1.0)) * w
    for w0, w1 in ((0.0, 0.5), (0.5, 1.0)):
        for k in range(n):
            u0, u1 = (-0.5 * wide + wide * i / n for i in (k, k + 1))
            at.quad(role, (u0, out(k, w1), -drop * w1), (u1, out(k + 1, w1), -drop * w1), (u1, out(k + 1, w0), -drop * w0), (u0, out(k, w0), -drop * w0), tone(colour, (1.0, 0.95)[k // 2 % 2]))


def rug(at, wide, deep, field, edge, high=0.012):
    """A woven rug: a field in a broad edge, a fringe at its two short ends."""
    a, b = 0.5 * wide, 0.5 * deep
    at.box("cloth", -a, a, -b, b, 0.0, high, edge)
    at.box("cloth", -a + 0.11, a - 0.11, -b + 0.11, b - 0.11, high, high + 0.003, field)
    n = int(deep / 0.07)
    for s in (-1, 1):
        for k in range(n):
            v = -b + deep * (k + 0.5) / n
            at.box("cloth", *sorted((s * a, s * (a + 0.055))), v - 0.013, v + 0.013, 0.0, 0.006, tone(edge, 1.1))


def lamp(at, drop, shade, lit=False):
    """A lamp of enamelled iron hung from the origin `drop` down on its cord: a wide shade, pale inside, and its globe; unlit it is glass, which the nights light as they do a window."""
    at.bar("iron", (0.0, 0.0, 0.0), (0.0, 0.0, 0.20 - drop), 0.006, IRON, n=4)
    at.lathe("trim", 0.0, 0.0, ((0.215, -drop), (0.222, 0.012 - drop), (0.150, 0.075 - drop), (0.055, 0.125 - drop), (0.034, 0.200 - drop), (0.0, 0.205 - drop)), shade, n=24)
    at.lathe("trim", 0.0, 0.0, ((0.0, 0.120 - drop), (0.050, 0.118 - drop), (0.145, 0.070 - drop), (0.215, -drop)), (0.94, 0.91, 0.82), n=24)
    at.lathe("lit" if lit else "glass", 0.0, 0.0, ((0.0, -0.015 - drop), (0.036, 0.005 - drop), (0.052, 0.045 - drop), (0.036, 0.085 - drop), (0.0, 0.095 - drop)), (0.98, 0.86, 0.55) if lit else (0.90, 0.88, 0.78), n=12)


def stove(at, wide=0.56, deep=0.52, high=0.80):
    """A cooking stove of iron on four feet: the plate with its two rings, the door of the fire with its slots, the ash drawer, a rail along the front."""
    a, b, door = 0.5 * wide, 0.5 * deep, tone(IRON, 1.9)
    for su in (-1, 1):
        for sv in (-1, 1):
            at.bar("iron", (su * (a - 0.03), sv * (b - 0.03), 0.0), (su * (a - 0.07), sv * (b - 0.07), 0.16), 0.022, IRON, n=6)
    at.box("iron", -a + 0.02, a - 0.02, -b + 0.02, b - 0.02, 0.14, high - 0.03, IRON)
    at.box("iron", -a, a, -b, b, high - 0.035, high, tone(IRON, 1.5))
    for u in (-0.5 * a, 0.5 * a):
        at.lathe("iron", u, 0.0, ((0.36 * a, high), (0.36 * a, high + 0.006), (0.0, high + 0.006)), door, n=18)
    half, foot, spring = 0.62 * a, 0.33, 0.50                                   # the door: an arch, as an oven's
    arch = [(half, foot), *((half * math.cos(math.pi * k / 10), spring + half * math.sin(math.pi * k / 10)) for k in range(11)), (-half, foot)]
    v = -b - 0.008
    for p, q in zip(arch, arch[1:]):
        at.tri("iron", (0.0, v, spring), (*q[:1], v, q[1]), (*p[:1], v, p[1]), door)
        at.quad("iron", (p[0], v, p[1]), (q[0], v, q[1]), (q[0], v + 0.03, q[1]), (p[0], v + 0.03, p[1]), IRON)
    at.tri("iron", (0.0, v, spring), (half, v, foot), (-half, v, foot), door)
    for k in (-1, 0, 1):                                                       # the slots the fire is seen through
        at.box("trim", 0.42 * half * k - 0.017, 0.42 * half * k + 0.017, v - 0.004, v, spring - 0.03, spring + 0.075, (0.86, 0.40, 0.16))
    at.bar("iron", (0.72 * half, v - 0.022, foot + 0.05), (0.72 * half, v - 0.022, foot + 0.14), 0.010, BRASS, n=6)
    at.box("iron", -half, half, -b, -b + 0.025, 0.19, 0.29, door)
    at.lathe("iron", 0.0, -b - 0.012, ((0.0, 0.228), (0.016, 0.234), (0.016, 0.246), (0.0, 0.252)), BRASS, n=10)
    for s in (-1, 1):
        at.bar("iron", (s * (a - 0.03), -b - 0.045, high - 0.055), (s * (a - 0.03), -b, high - 0.055), 0.007, STEEL, n=5)
    at.bar("iron", (-a, -b - 0.045, high - 0.055), (a, -b - 0.045, high - 0.055), 0.010, STEEL, n=6)


def kettle(at, colour, r=0.105):
    """A kettle: a belly, a lid with its knob, a spout to +u, a handle over it."""
    at.lathe("trim", 0.0, 0.0, ((0.86 * r, 0.0), (r, 0.03), (0.98 * r, 0.075), (0.62 * r, 0.130), (0.58 * r, 0.140), (0.18 * r, 0.156), (0.10 * r, 0.168), (0.17 * r, 0.182), (0.0, 0.190)), colour, n=20)
    at.bar("trim", (0.86 * r, 0.0, 0.055), (1.62 * r, 0.0, 0.135), 0.021, colour, n=8, r1=0.011)
    at.line("iron", [(0.78 * r * math.cos(t), 0.0, 0.115 + 0.115 * math.sin(t)) for t in (math.pi * k / 8 for k in range(9))], 0.007, IRON, n=5)


def cooking_pot(at, colour, r=0.12, high=0.13):
    """A cooking pot with a lid and two ears."""
    at.lathe("trim", 0.0, 0.0, ((0.94 * r, 0.0), (r, 0.015), (r, high), (1.05 * r, high + 0.004), (1.02 * r, high + 0.012), (0.55 * r, high + 0.030), (0.12 * r, high + 0.034), (0.16 * r, high + 0.056), (0.0, high + 0.060)), colour, n=20)
    for s in (-1, 1):
        at.line("iron", [(s * r, -0.03, high - 0.03), (s * (r + 0.03), -0.02, high - 0.03), (s * (r + 0.03), 0.02, high - 0.03), (s * r, 0.03, high - 0.03)], 0.006, IRON, n=5)


def pegs(at, places, wood=OAK, high=0.09):
    """A board on a wall with a peg at each (u, w): the frame looks out of the wall along -v, its w = 0 the middle of the board."""
    us = [u for u, _w in places]
    at.box(wood.role, min(us) - 0.12, max(us) + 0.12, -0.02, 0.0, -0.5 * high, 0.5 * high, wood.board)
    for u, w in places:
        at.bar(wood.role, (u, -0.015, w), (u, -0.10, w + 0.022), 0.012, wood.frame, n=6)
        at.bar(wood.role, (u, -0.092, w + 0.020), (u, -0.108, w + 0.024), 0.019, wood.frame, n=10)


def coat(at, long, wide, colour, role="cloth"):
    """A coat or a cloak on a peg at the origin, on a wall behind it (+v): it falls in folds from the shoulders and flares to its hem. `role`: `trim` for an oilskin, whose yellow a cloth does not keep."""
    n, rows = 16, ((0.0, 0.30, 0.055, 0.0), (-0.06, 0.62, 0.085, 0.1), (-0.30 * long, 0.78, 0.100, 0.5), (-0.65 * long, 0.90, 0.115, 0.9), (-long, 1.0, 0.130, 1.0))
    grid = []
    for w, wide_, out, fold in rows:
        row = []
        for k in range(n + 1):
            t = math.pi * k / n
            f = 1.0 + 0.16 * fold * math.cos(5 * t * 2)
            row.append((-0.5 * wide * wide_ * math.cos(t), -0.02 - out * math.sin(t) ** 0.7 * f, w + (0.012 * math.cos(10 * t) if w == -long else 0.0)))
        grid.append(row)
    for top, low in zip(grid, grid[1:]):
        for k in range(n):
            at.quad(role, low[k], low[k + 1], top[k + 1], top[k], colour)
    for k in range(n):
        at.tri(role, grid[0][k], grid[0][k + 1], (0.0, -0.02, 0.015), colour)


def boots(at, colour, size=1.0):
    """A pair of rubber boots, one a little before the other."""
    for s, v, turn in ((-1, 0.0, 0.10), (1, -0.05, -0.16)):
        b = at.sub(s * 0.065 * size, v, 0.0, turn)
        b.lathe("trim", 0.0, 0.05 * size, ((0.040 * size, 0.0), (0.046 * size, 0.02 * size), (0.040 * size, 0.08 * size), (0.047 * size, 0.24 * size), (0.040 * size, 0.24 * size), (0.0, 0.16 * size)), colour, n=14)
        pad(b, "trim", -0.044 * size, 0.044 * size, -0.15 * size, 0.09 * size, 0.0, 0.085 * size, colour, 0.042 * size)
