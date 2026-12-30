"""The keeper's cottage on the summit (DESIGN 8.11; island/solids/cottage.py): one room of lime-washed walls on a footing of rubble under a gable of
terracotta, its door on the north from the keeper's path, a window of two lights toward the sea in the south wall. A plain volume (DESIGN 6.12): the walls one
colour, quiet trim a step lighter (the frames of the door and the windows), and one contrast of hue, a sage green, on the shutters and the door.

Inside, a room for a father who is up in the tower and a girl of ten (DESIGN 9, The rooms): the door looks at the supper table under the window, a prop of the finds; the child's bed
and shelf stand along the west wall under her drawing (parts/home.py), the stove and the dresser on the east one. The furniture is the island's one set (island/furniture.py).

The fair's evening: the door stands open, the shutters folded back, the cloak still on its peg (the child went out without it).
"""
import math

import numpy as np
from mathutils import Matrix

import furnish
import kit
import planhouse
from island import furniture as F
from island import spec
from island.solids import cottage as CS

C = spec.COTTAGE
FLOOR, EAVE, HALF, W, D = CS.FLOOR, CS.EAVE, CS.HALF, CS.WALL, CS.D
X, Y = CS.cottage_x, CS.cottage_y
RIDGE = D / 2                                                    # the ridge's v
PANE = 0.12                                                      # how far the panes of a window lie back in the wall

WASH = (0.86, 0.80, 0.70)       # a warm lime, the lightest value of the summit
RUBBLE = (0.58, 0.54, 0.48)
ROOF = (0.68, 0.45, 0.35)       # terracotta of a middle value (6.12)
ROOF_UNDER = (0.56, 0.42, 0.34)
TRIM = (0.46, 0.56, 0.44)                                        # the one contrast of hue: a sage green across from the warm lime, about 0.2 under it
FLOORBOARD = (0.60, 0.48, 0.36)
TIMBER = (0.46, 0.35, 0.25)
DADO, RAIL = (0.60, 0.64, 0.54), (0.74, 0.74, 0.64)              # the painted foot of the walls and its rail
BED_IRON = (0.24, 0.30, 0.38)                                    # the bed's iron, painted a dark blue
BLANKET, BAND = (0.82, 0.78, 0.68), (0.72, 0.20, 0.18)           # the island's knit, and the red band of the lighthouse
SAGE = (0.52, 0.56, 0.44)                                        # the panels of the dresser
RUG, RUG_EDGE = (0.62, 0.27, 0.20), (0.76, 0.60, 0.40)           # the one warm floor of the room, under the table
MAT, MAT_EDGE = (0.44, 0.52, 0.56), (0.70, 0.68, 0.60)
SHADE, PLATE, ENAMEL = (0.22, 0.36, 0.44), (0.88, 0.86, 0.78), (0.80, 0.78, 0.70)      # blue enamel, glazed plates, cream enamel
BOOTS = (0.72, 0.54, 0.22)
CLOAK = (0.54, 0.36, 0.26)       # the child's short cloak (6.7)


def materials():
    return dict(wash=kit.flat("wash_cottage_A", WASH), tone=kit.flat("wash_cottage_tone_A", kit.lighter(WASH)),
                rubble=kit.flat("rubble_cottage_A", RUBBLE), roof=kit.flat("tile_cottage_A", ROOF),
                roof_under=kit.flat("roof_under_cottage", ROOF_UNDER, both=True), trim=kit.flat("trim_cottage", TRIM),
                door=kit.flat("door_cottage", TRIM), floor=kit.flat("boards_cottage_A", FLOORBOARD),
                timber=kit.flat("timber_cottage_A", TIMBER), dado=kit.flat("trim_cottage_dado", DADO), rail=kit.flat("trim_cottage_rail", RAIL),
                glass=kit.flat("glass", kit.GLASS), frame=kit.flat("casing_white", spec.PLAIN["frame"]))


def box(b, mat, u0, u1, v0, v1, z0, z1):
    """A box given in the cottage's frame."""
    b.box(mat, X(u0), X(u1), Y(v0), Y(v1), z0, z1)


def walls(b, Mm):
    """The walls on their solids, the footing of rubble showing a hand over the ground, quoins a step lighter at the corners."""
    for bl in CS.cottage_walls():
        if bl.what == "footing":                                                     # under the floor, and a band of it round the outside
            b.box(Mm["rubble"], bl.x0, bl.x1, bl.y0, bl.y1, bl.z0, bl.z1 - 0.02)
            for u0, u1, v0, v1 in ((-HALF - 0.06, HALF + 0.06, -0.06, 0.0), (-HALF - 0.06, HALF + 0.06, D, D + 0.06),
                                   (-HALF - 0.06, -HALF, 0.0, D), (HALF, HALF + 0.06, 0.0, D)):
                box(b, Mm["rubble"], u0, u1, v0, v1, bl.z0, bl.z1 + 0.25)
        else:
            z0 = max(bl.z0, FLOOR + 0.25)
            holes = [(X(u - w / 2), X(u + w / 2), s, t) for u, w, s, t in CS.cottage_windows()] if bl.what == "south" else []
            x = bl.x0
            for a, c, sill, top in holes:                                             # the wall left of each window, under it and over it
                b.box(Mm["wash"], x, a, bl.y0, bl.y1, z0, bl.z1)
                b.box(Mm["wash"], a, c, bl.y0, bl.y1, z0, sill)
                b.box(Mm["wash"], a, c, bl.y0, bl.y1, top, bl.z1)
                x = c
            b.box(Mm["wash"], x, bl.x1, bl.y0, bl.y1, z0, bl.z1)
    for u, v in ((-HALF, 0.0), (HALF, 0.0), (-HALF, D), (HALF, D)):          # the quoins, long and short in turn
        for k in range(4):
            z = FLOOR + 0.35 + k * 0.62
            lu, lv = (0.42, 0.24) if k % 2 == 0 else (0.24, 0.42)
            su, sv = (1 if u < 0 else -1), (1 if v == 0.0 else -1)
            box(b, Mm["tone"], min(u, u + su * lu) - 0.015, max(u, u + su * lu) + 0.015, min(v, v + sv * lv) - 0.015, max(v, v + sv * lv) + 0.015,
                z, z + 0.3)


def windows(b, Mm):
    """The two lights of the south window: a frame of the wall's tone, a sill, the panes of the other houses in the depth of the wall, seen through from the room (planhouse.panes), and two
    shutters folded back, each as wide as its light."""
    for u, w, z0, z1 in CS.cottage_windows():
        planhouse.panes(b, Mm, X(u), z0, w, z1 - z0, Y(PANE), clear=True)
        box(b, Mm["tone"], u - w / 2 - 0.08, u + w / 2 + 0.08, -0.05, 0.0, z1, z1 + 0.08)
        box(b, Mm["tone"], u - w / 2 - 0.12, u + w / 2 + 0.12, -0.12, 0.02, z0 - 0.07, z0)   # the sill
        for s in (-1, 1):
            box(b, Mm["tone"], *sorted((u + s * w / 2, u + s * (w / 2 + 0.08))), -0.05, 0.0, z0, z1)
    lights = CS.cottage_windows()
    for s, (u, w, z0, z1) in ((-1, lights[0]), (1, lights[-1])):                      # folded back flat on the wall, on the outer sides
        box(b, Mm["trim"], *sorted((u + s * w / 2, u + s * 1.5 * w)), -0.06, -0.03, z0, z1)


def door(b, Mm):
    """The door in the north wall: its frame of the wall's tone, the leaf of planks open outward onto the path."""
    d0, d1 = C["door"]
    top = FLOOR + C["door_h"]
    for u in (d0 - 0.1, d1):
        box(b, Mm["tone"], u, u + 0.1, D, D + 0.04, FLOOR, top + 0.1)
    box(b, Mm["tone"], d0 - 0.1, d1 + 0.1, D, D + 0.04, top, top + 0.12)
    box(b, Mm["rubble"], d0 - 0.15, d1 + 0.15, D - 0.05, D + 0.35, FLOOR, FLOOR + 0.03)   # the threshold stone
    w = d1 - d0
    # open outward onto the keeper's path, square to the wall east of it
    box(b, Mm["door"], d1 + 0.02, d1 + 0.07, D + 0.02, D + w, FLOOR + 0.03, top - 0.03)


def gable(b, Mm):
    """The two gables up to the ridge, each a face outside and a face inside the room."""
    rise = C["rise"]
    for s in (-1, 1):
        u = s * HALF
        pts = [(X(u), Y(0.0), EAVE), (X(u), Y(D), EAVE), (X(u), Y(RIDGE), EAVE + rise)]
        inner = [(x - s * W, y, z) for (x, y, z) in pts]
        bm = b.bm(Mm["wash"])
        bm.faces.new([bm.verts.new(p) for p in (pts if s > 0 else pts[::-1])])
        bm.faces.new([bm.verts.new(p) for p in (inner[::-1] if s > 0 else inner)])


def roof(b, Mm):
    """The roof on its solids' quads, a tile's thickness over them and the underside of the eave; the ridge's caps."""
    lift = 0.12
    for q in CS.cottage_roof("A"):
        top = [(x, y, z + lift) for (x, y, z) in q]
        b.quad(Mm["roof"], top)
        b.quad(Mm["roof_under"], list(reversed(q)))
        for p, r, pt, rt in zip(q, q[1:] + q[:1], top, top[1:] + top[:1]):
            b.quad(Mm["roof"], [p, r, rt, pt])
    o, rise = C["over"], C["rise"]
    box(b, Mm["roof"], -HALF - o - 0.04, HALF + o + 0.04, RIDGE - 0.13, RIDGE + 0.13, EAVE + rise + 0.02, EAVE + rise + 0.2)
    gable(b, Mm)


def room(b, Mm, pen, rng):
    """The floor, the tie beams, the painted foot of the walls, and three places: the table's under the window that the door looks at (a find, parts/scenes.py), the child's along the west
    wall, the kitchen's on the east one. The middle of the floor and the wall beside the bed stay bare."""
    e = HALF - W
    u = -e
    while u < e - 1e-3:                                                               # the floor, boards along v
        box(b, Mm["floor"], u + 0.004, min(u + 0.26, e) - 0.004, W, D - W, FLOOR - 0.02, FLOOR + 0.012)
        u += 0.26
    for v in CS.ties():
        box(b, Mm["timber"], -HALF, HALF, v - spec.TIE / 2, v + spec.TIE / 2, EAVE, EAVE + spec.TIE)
    dado(b, Mm)

    def at(u, v, w=0.012, turn=0.0):
        """The frame of a thing on the floor whose back looks to `turn` (quarters from the north, to the west)."""
        return pen.sub(X(u), Y(v), FLOOR + w, 0.5 * math.pi * turn)

    def middle(what):
        u0, u1, v0, v1, top = C[what]
        return 0.5 * (u0 + u1), 0.5 * (v0 + v1), u1 - u0, v1 - v0, top
    # the table's place: a rug, and the lamp over it on the south beam
    tu, tv = (a - o for a, o in zip(spec.HOME["supper"]["at"], (X(0.0), Y(0.0))))
    F.rug(at(tu, tv + 0.05), 2.2, 1.9, RUG, RUG_EDGE)
    F.lamp(pen.sub(X(tu), Y(CS.ties()[0]), EAVE), 1.02, SHADE)
    # the child's place: her bed under her drawing, a mat, a low shelf of books with a boat and a ball, her cloak on the low peg and her boots under it
    u, v, wide, long, top = middle("bed")
    F.iron_bed(at(u, v, 0.0, 1.0), long, wide, top, BED_IRON, BLANKET, BAND)
    F.rug(at(u + 0.92, v + 0.1, turn=1.0), 1.1, 0.62, MAT, MAT_EDGE)
    u, v, deep, wide, top = middle("shelf")
    low = at(u, v, 0.0, 1.0)
    boards = F.shelf(low, wide, deep, top, 2, F.OAK)
    for k, ((w, high), (a, c)) in enumerate(zip(boards, ((-0.45, 0.30), (-0.12, 0.45)))):
        F.books(low.sub(0.0, -0.5 * deep + 0.03, w), a, c, min(high, 0.31), rng, deep - 0.06)
    w = boards[0][0]
    low.box("wood", -0.44, -0.16, -0.12, 0.12, boards[1][0], boards[1][0] + 0.17, F.OAK.board)               # a box of her things
    boat(low.sub(-0.16, 0.0, top, 0.25))
    ball = low.sub(0.30, 0.0, top)
    ball.lathe("trim", 0.0, 0.0, [(0.115 * math.cos(t), 0.115 + 0.115 * math.sin(t)) for t in (math.pi * (k / 10 - 0.5) for k in range(11))], BAND, n=20)
    wall = pen.sub(X(0.0), Y(D - W), FLOOR)
    pegs = C["pegs"]
    F.pegs(wall.sub(0.0, 0.0, pegs[0][1]), [(u, 0.0) for u, _w in pegs[:-1]], F.OAK)                         # two high ones, bare: both who hang a coat there are out
    F.pegs(wall.sub(0.0, 0.0, pegs[-1][1]), [(pegs[-1][0], 0.0)], F.OAK)
    F.coat(wall.sub(pegs[-1][0], -0.075, pegs[-1][1]), 0.66, 0.44, CLOAK)
    F.boots(at(pegs[-1][0] - 0.02, D - W - 0.17), BOOTS, 0.86)
    # the kitchen's: the dresser with its plates over it, the stove, the pot of the supper and the kettle on it
    u, v, deep, wide, top = middle("dresser")
    F.cupboard(at(u, v, 0.0, -1.0), wide, deep, top, F.OAK, SAGE, doors=2)
    plates(at(e - 0.11, v, 0.0, -1.0), wide - 0.06)
    u, v, deep, wide, top = middle("stove")
    F.stove(at(u, v, 0.0, -1.0), wide, deep, top)
    F.cooking_pot(at(u + 0.10, v + 0.12, top), ENAMEL, 0.115, 0.13)
    F.kettle(at(u - 0.08, v - 0.13, top, 2.0), SHADE)
    flue(pen, u + 0.17, v - 0.02, FLOOR + top)


def dado(b, Mm):
    """The foot of the walls, painted as high as a table and closed by a rail: one calm colour under the lime, from which the furniture stands out. Its boards stop at the door."""
    e, high = HALF - W, FLOOR + C["dado"]
    d0, d1 = C["door"]
    for u0, u1, v0, v1 in ((-e, e, W, W + 0.015), (-e, -e + 0.015, W, D - W), (e - 0.015, e, W, D - W), (-e, d0, D - W - 0.015, D - W), (d1, e, D - W - 0.015, D - W)):
        box(b, Mm["dado"], u0, u1, v0, v1, FLOOR, high)
        out = 0.018
        a, c = (0.0, out) if u1 - u0 > v1 - v0 else (out, 0.0)
        box(b, Mm["rail"], u0 - (a if u1 == e and u0 > 0 else 0.0), u1 + a * (u0 == -e), v0 - (c if v1 == D - W and v0 > W + 0.1 else 0.0), v1 + c * (v0 == W), high, high + 0.045)


def plates(at, wide):
    """The rack over the dresser: two boards on the wall, plates leaning on the lower one, cups on the upper."""
    a = 0.5 * wide
    for w in (1.36, 1.72):
        at.box("wood", -a, a, -0.11, 0.11, w, w + 0.028, F.OAK.board)
    for s in (-1, 1):
        at.box("wood", *sorted((s * a, s * (a - 0.028))), -0.11, 0.11, 1.26, 1.82, F.OAK.frame)
    for k in range(4):
        p = at.sub(-a + 0.17 + 0.215 * k, 0.035, 1.392 + 0.098, 0.0, math.radians(76))
        p.lathe("trim", 0.0, 0.0, ((0.0, 0.0), (0.060, 0.0), (0.098, 0.014), (0.096, 0.019), (0.060, 0.007), (0.0, 0.007)), PLATE, n=22)
        p.lathe("trim", 0.0, 0.0, ((0.088, 0.0165), (0.080, 0.0135)), SHADE, n=22)
    for k, colour in enumerate((SHADE, SHADE, BAND)):                                                       # three cups: two of a kind, and the child's
        r, tall = (0.036, 0.075) if k < 2 else (0.030, 0.058)
        at.lathe("trim", -a + 0.20 + 0.17 * k, -0.01, ((0.8 * r, 1.748), (r, 1.76), (r, 1.748 + tall), (0.86 * r, 1.748 + tall), (0.80 * r, 1.765), (0.0, 1.765)), colour, n=16)


def boat(at):
    """A toy boat: a hull whittled to a point, a mast, a sail."""
    line = ((-0.13, 0.036), (-0.06, 0.050), (0.04, 0.045), (0.15, 0.002))
    for (u0, v0), (u1, v1) in zip(line, line[1:]):
        for s in (-1, 1):
            q = [(u0, s * 0.6 * v0, 0.0), (u1, s * 0.6 * v1, 0.0), (u1, s * v1, 0.055), (u0, s * v0, 0.055)]
            at.quad("trim", *(q if s < 0 else q[::-1]), BED_IRON)
        at.quad("trim", (u0, -v0, 0.055), (u1, -v1, 0.055), (u1, v1, 0.055), (u0, v0, 0.055), F.OAK.board)
    at.quad("trim", (-0.13, 0.0216, 0.0), (-0.13, -0.0216, 0.0), (-0.13, -0.036, 0.055), (-0.13, 0.036, 0.055), BED_IRON)
    at.bar("wood", (0.02, 0.0, 0.05), (0.02, 0.0, 0.31), 0.006, F.OAK.frame)
    at.box("cloth", -0.10, 0.015, -0.002, 0.002, 0.085, 0.27, F.LINEN)


def flue(pen, u, v, foot):
    """The stove's pipe, up through the roof, a cowl over its end."""
    top = EAVE + C["rise"] * (1.0 - abs(v - RIDGE) / RIDGE) + 0.95
    at = pen.sub(X(u), Y(v), 0.0)
    at.bar("iron", (0, 0, foot), (0, 0, top), 0.062, F.IRON, n=12)
    for z in (foot + 0.55, foot + 1.35):
        at.bar("iron", (0, 0, z), (0, 0, z + 0.03), 0.069, F.STEEL, n=12)
    at.bar("iron", (0, 0, top + 0.05), (0, 0, top + 0.13), 0.125, F.IRON, n=12, r1=0.02)
    for s in (-1, 1):
        at.bar("iron", (0.05 * s, 0, top - 0.02), (0.05 * s, 0, top + 0.06), 0.008, F.IRON, n=4)


def build():
    """The cottage."""
    rng = np.random.default_rng(97)
    Mm = materials()
    b = kit.Builder(Matrix.Identity(4))
    walls(b, Mm)
    windows(b, Mm)
    door(b, Mm)
    roof(b, Mm)
    pen = furnish.Pen(b, "cottage", (0.0, 0.0, 0.0))
    room(b, Mm, pen, rng)
    b.objects("cottage_A", smooth=furnish.round_names(pen))
