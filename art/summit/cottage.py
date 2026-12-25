"""The keeper's cottage on the summit (DESIGN 8.11; island/solids/cottage.py): one room of lime-washed walls on a footing of rubble under a gable of
terracotta, its door on the north from the keeper's path, two windows toward the sea in the south wall. A plain volume (DESIGN 6.12): the walls one
colour, quiet trim a step lighter (the frames of the door and the windows), and one contrast of hue, a sage green, on the shutters and the door.

Inside, the child's room, picture-book as the hut's (the model): the iron bed along the west wall under a blanket knitted in the island's pattern with
the red band of the lighthouse (DESIGN 6.7), the desk and a stool under the east window, the slate between the windows, wiped clean, the child's short
cloak on a peg by the door;
the supper table is a prop of the finds.

The fair's evening: the door stands open, the shutters folded back, the cloak still on its peg (the child went out without it).
"""
import random

from mathutils import Matrix

import kit
import planhouse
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
SLATE = (0.22, 0.24, 0.25)
CHALK = (0.92, 0.91, 0.86)
BED_IRON = (0.24, 0.30, 0.38)                                    # the bed's iron, painted a dark blue
BLANKET, BAND = (0.82, 0.78, 0.68), (0.72, 0.20, 0.18)           # the island's knit, and the red band of the lighthouse
MATTRESS = (0.74, 0.72, 0.66)
CLOAK = (0.54, 0.36, 0.26)       # the child's short cloak (6.7)


def materials():
    return dict(wash=kit.flat("wash_cottage_A", WASH), tone=kit.flat("wash_cottage_tone_A", kit.lighter(WASH)),
                rubble=kit.flat("rubble_cottage_A", RUBBLE), roof=kit.flat("tile_cottage_A", ROOF),
                roof_under=kit.flat("roof_under_cottage", ROOF_UNDER, both=True), trim=kit.flat("trim_cottage", TRIM),
                door=kit.flat("door_cottage", TRIM), floor=kit.flat("boards_cottage_A", FLOORBOARD),
                timber=kit.flat("timber_cottage_A", TIMBER), slate=kit.flat("stone_cottage_slate", SLATE),
                chalk=kit.flat("paint_cottage_chalk", CHALK), glass=kit.flat("glass", kit.GLASS), frame=kit.flat("casing_white", spec.PLAIN["frame"]),
                bed=kit.flat("iron_cottage_bed", BED_IRON),
                blanket=kit.flat("cloth_cottage_blanket", BLANKET), band=kit.flat("cloth_cottage_band", BAND),
                mattress=kit.flat("cloth_cottage_mattress", MATTRESS), cloak=kit.flat("cloth_cottage_cloak_A", CLOAK, both=True),
                iron=kit.flat("iron", kit.IRON))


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
    """The two south windows: a frame of the wall's tone, a sill, the panes of the other houses in the depth of the wall, seen through from the room (planhouse.panes), and two
    shutters folded back."""
    for u, w, z0, z1 in CS.cottage_windows():
        planhouse.panes(b, Mm, X(u), z0, w, z1 - z0, Y(PANE), clear=True)
        box(b, Mm["tone"], u - w / 2 - 0.08, u + w / 2 + 0.08, -0.05, 0.0, z1, z1 + 0.08)
        box(b, Mm["tone"], u - w / 2 - 0.12, u + w / 2 + 0.12, -0.12, 0.02, z0 - 0.07, z0)   # the sill
        for s in (-1, 1):
            box(b, Mm["tone"], u + s * w / 2 - (0.08 if s > 0 else 0.0), u + s * w / 2 + (0.0 if s > 0 else -0.08) + (0.08 if s < 0 else 0.0),
                -0.05, 0.0, z0, z1)
            hu = u + s * w / 2                                                        # folded back flat on the wall
            box(b, Mm["trim"], min(hu, hu + s * w / 2), max(hu, hu + s * w / 2), -0.06, -0.03, z0, z1)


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


def room(b, Mm, rng):
    """The floor, the tie beams, the bed, the desk and stool, the slate, the cloak on its peg."""
    e = HALF - W
    u = -e
    while u < e - 1e-3:                                                               # the floor, boards along v
        box(b, Mm["floor"], u + 0.004, min(u + 0.22, e) - 0.004, W, D - W, FLOOR - 0.02, FLOOR + 0.012)
        u += 0.22
    for v in CS.ties():
        box(b, Mm["timber"], -HALF, HALF, v - spec.TIE / 2, v + spec.TIE / 2, EAVE, EAVE + spec.TIE)
    u0, u1, v0, v1, top = C["bed"]                                                    # the iron bed: rails, legs, a head and a foot of bars
    iron = Mm["bed"]
    z = FLOOR + top
    for vv in (v0 + 0.03, v1 - 0.03):
        b.tube(iron, (X(u0), Y(vv), z - 0.1), (X(u1), Y(vv), z - 0.1), 0.025, n=5)
    for uu, h in ((u0 + 0.03, 0.85), (u1 - 0.03, 0.6)):
        for vv in (v0 + 0.03, v1 - 0.03):
            b.tube(iron, (X(uu), Y(vv), FLOOR), (X(uu), Y(vv), FLOOR + h), 0.03, n=5)
        b.tube(iron, (X(uu), Y(v0 + 0.03), FLOOR + h - 0.04), (X(uu), Y(v1 - 0.03), FLOOR + h - 0.04), 0.025, n=5)
        for k in range(1, 5):
            vv = v0 + (v1 - v0) * k / 5
            b.tube(iron, (X(uu), Y(vv), z - 0.1), (X(uu), Y(vv), FLOOR + h - 0.04), 0.012, n=4)
    box(b, Mm["mattress"], u0 + 0.06, u1 - 0.06, v0 + 0.06, v1 - 0.06, z - 0.12, z + 0.02)
    box(b, Mm["blanket"], u0 + 0.05, u1 - 0.3, v0 + 0.04, v1 - 0.04, z + 0.02, z + 0.07)
    box(b, Mm["band"], u0 + 0.5, u0 + 0.62, v0 + 0.035, v1 - 0.035, z + 0.02, z + 0.075)   # the red band across it
    box(b, Mm["mattress"], u1 - 0.32, u1 - 0.08, v0 + 0.2, v1 - 0.2, z + 0.02, z + 0.12)   # the pillow, at the head (east)
    u0, u1, v0, v1, top = C["desk"]                                                   # the desk and its stool
    box(b, Mm["timber"], u0, u1, v0, v1, FLOOR + top - 0.04, FLOOR + top)
    for uu, vv in ((u0 + 0.03, v0 + 0.03), (u1 - 0.08, v0 + 0.03), (u0 + 0.03, v1 - 0.08), (u1 - 0.08, v1 - 0.08)):
        box(b, Mm["timber"], uu, uu + 0.05, vv, vv + 0.05, FLOOR, FLOOR + top - 0.04)
    box(b, Mm["timber"], u0 + 0.2, u0 + 0.55, v1 + 0.15, v1 + 0.5, FLOOR + 0.42, FLOOR + 0.46)   # the stool
    for uu, vv in ((u0 + 0.22, v1 + 0.17), (u0 + 0.5, v1 + 0.17), (u0 + 0.22, v1 + 0.45), (u0 + 0.5, v1 + 0.45)):
        box(b, Mm["timber"], uu, uu + 0.03, vv, vv + 0.03, FLOOR, FLOOR + 0.42)
    box(b, Mm["mattress"], u0 + 0.15, u0 + 0.5, v0 + 0.2, v0 + 0.45, FLOOR + top, FLOOR + top + 0.005)   # a drawing, and the box of chalks
    box(b, Mm["chalk"], u0 + 0.6, u0 + 0.75, v0 + 0.3, v0 + 0.38, FLOOR + top, FLOOR + top + 0.04)
    u0, u1, v0, v1, top = C["wardrobe"]                                               # the wardrobe, the shelf of books and toys, a rug before the slate
    box(b, Mm["timber"], u0 - 0.03, u1, v0 - 0.03, v1 + 0.03, FLOOR, FLOOR + 0.12)
    box(b, Mm["door"], u0, u1, v0, v1, FLOOR + 0.12, FLOOR + top - 0.08)
    box(b, Mm["timber"], u0 - 0.05, u1, v0 - 0.05, v1 + 0.05, FLOOR + top - 0.08, FLOOR + top)
    vm = (v0 + v1) / 2
    for (a, c) in ((v0 + 0.06, vm - 0.015), (vm + 0.015, v1 - 0.06)):
        box(b, Mm["timber"], u0 - 0.02, u0, a, c, FLOOR + 0.2, FLOOR + top - 0.16)
    box(b, Mm["mattress"], u0 + 0.08, u1 - 0.08, v0 + 0.15, v0 + 0.75, FLOOR + top, FLOOR + top + 0.28)   # a hat box on it
    u0, u1, v0, v1, top = C["shelf"]
    for vv in (v0, v1 - 0.04):
        box(b, Mm["timber"], u0, u1, vv, vv + 0.04, FLOOR, FLOOR + top)
    for k in range(4):
        zz = FLOOR + 0.08 + 0.45 * k
        box(b, Mm["timber"], u0, u1, v0, v1, zz, zz + 0.03)
        if k == 3:
            b.sphere(Mm["band"], (X(u0 + 0.2), Y(v0 + 0.35), zz + 0.17), 0.14, subdiv=2)   # a ball, a toy boat on the top board
            box(b, Mm["bed"], u0 + 0.08, u0 + 0.3, v0 + 0.7, v0 + 1.1, zz + 0.03, zz + 0.12)
            b.tube(Mm["timber"], (X(u0 + 0.19), Y(v0 + 0.9), zz + 0.12), (X(u0 + 0.19), Y(v0 + 0.9), zz + 0.42), 0.012, n=4)
            box(b, Mm["mattress"], u0 + 0.185, u0 + 0.195, v0 + 0.72, v0 + 0.9, zz + 0.16, zz + 0.4)
            continue
        vv = v0 + 0.07
        while vv < v0 + (0.55 + 0.15 * k):
            t, h = rng.uniform(0.04, 0.07), rng.uniform(0.2, 0.3)
            box(b, rng.choice((Mm["band"], Mm["bed"], Mm["blanket"], Mm["trim"])), u0 + 0.03, u1 - 0.05, vv, vv + t, zz + 0.03, zz + 0.03 + h)
            vv += t + 0.006
        box(b, Mm["timber"], u0 + 0.04, u1 - 0.06, v1 - 0.5, v1 - 0.12, zz + 0.03, zz + 0.25)   # a box of things
    su0, su1, _, _ = CS.slate()
    box(b, Mm["timber"], su0 - 0.3, su1 + 0.3, W + 0.25, W + 1.75, FLOOR + 0.012, FLOOR + 0.022)
    box(b, Mm["bed"], su0 - 0.12, su1 + 0.12, W + 0.43, W + 1.57, FLOOR + 0.022, FLOOR + 0.026)
    su0, su1, sz0, sz1 = CS.slate()                                                  # the slate on the south wall's inner face
    box(b, Mm["timber"], su0 - 0.05, su1 + 0.05, W, W + 0.03, sz0 - 0.05, sz1 + 0.05)
    box(b, Mm["slate"], su0, su1, W + 0.03, W + 0.05, sz0, sz1)
    pu, pv, pz = -0.95, D - W - 0.02, FLOOR + 1.55                                   # the peg by the door, and the child's cloak on it
    b.tube(Mm["timber"], (X(pu), Y(pv), pz), (X(pu), Y(pv - 0.12), pz + 0.03), 0.02, n=4)
    kit.drape(b, Mm["cloak"], (X(pu - 0.2), Y(pv - 0.1), pz), (X(pu + 0.2), Y(pv - 0.1), pz), (0.0, -1.0), 0.7, rng, folds=1.5, cols=6, rows=4,
              depth=0.05, fan=0.2)


def build():
    """The cottage."""
    rng = random.Random(97)
    Mm = materials()
    b = kit.Builder(Matrix.Identity(4))
    walls(b, Mm)
    windows(b, Mm)
    door(b, Mm)
    roof(b, Mm)
    room(b, Mm, rng)
    b.objects("cottage_A", smooth=(Mm["cloak"].name,))
