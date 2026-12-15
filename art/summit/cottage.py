"""The keeper's cottage on the summit (DESIGN 8.5, Q4; island/solids/cottage.py): one room of lime-washed walls on a footing of rubble under a gable of
terracotta, its door on the north from the keeper's path, two windows toward the sea in the south wall. A plain volume (DESIGN 6.12): the walls one
colour, quiet trim a step lighter (the frames of the door and the windows), and one contrast of hue, a sage green, on the shutters and the door.

Inside, the child's room, picture-book as the hut's (the model): the iron bed along the west wall under a blanket knitted in the island's pattern with
the red band of the lighthouse (DESIGN 6.7), the desk and a stool under the east window, the slate between the windows with the chalk map of the
question (finds 'chalk map': the island, the bell tower drawn on it, a cross at its foot: the hideout), the child's short cloak on a peg by the door;
the supper table is a prop of the finds.

A, the fair's evening: the door stands open, the shutters folded back, the cloak still on its peg (the child went out without it). B, twelve years on:
the south slope of the roof has come down, so the south half of the room is under the sky and obeys the ledger (DESIGN 3.9): the iron bed rusted and
standing, its mattress and blanket gone; the raw desk rotted to stubs; the chalk washed off the slate, a ghost of a line left; the south tie beam gone,
two stubs in the walls. Under the north slope, which leans on the north wall, things are kept: the north tie beam (the gulls of the finds nest on it),
the cloak, grey. The door has fallen in, the shutters hang or are gone.
"""
import math
import random

from mathutils import Matrix

import kit
from island import spec
from island.solids import cottage as CS

C = spec.COTTAGE
FLOOR, EAVE, HALF, W, D = CS.FLOOR, CS.EAVE, CS.HALF, CS.WALL, CS.D
X, Y = CS.cottage_x, CS.cottage_y
OPEN = D / 2                                                     # B: v under this is under the sky (the south slope fell)

WASH = {"A": (0.86, 0.80, 0.70), "B": (0.70, 0.70, 0.66)}       # a warm lime, the lightest value of the summit; B greyed
RUBBLE = {"A": (0.58, 0.54, 0.48), "B": (0.48, 0.46, 0.42)}
ROOF = {"A": (0.68, 0.45, 0.35), "B": (0.56, 0.44, 0.38)}       # terracotta of a middle value (6.12)
ROOF_UNDER = (0.56, 0.42, 0.34)
TRIM = (0.46, 0.56, 0.44)                                        # the one contrast of hue: a sage green across from the warm lime, about 0.2 under it
FLOORBOARD = {"A": (0.60, 0.48, 0.36), "B": (0.42, 0.40, 0.37)}
TIMBER = {"A": (0.46, 0.35, 0.25), "B": (0.32, 0.29, 0.26)}
SLATE = (0.22, 0.24, 0.25)
CHALK = (0.92, 0.91, 0.86)
BED_IRON = (0.24, 0.30, 0.38)                                    # the bed's iron, painted a dark blue
RUST = (0.38, 0.22, 0.14)
BLANKET, BAND = (0.82, 0.78, 0.68), (0.72, 0.20, 0.18)           # the island's knit, and the red band of the lighthouse
MATTRESS = (0.74, 0.72, 0.66)
CLOAK = {"A": (0.54, 0.36, 0.26), "B": (0.48, 0.44, 0.40)}       # the child's short cloak (6.7); B kept under the leaning roof, grey


def materials(moment):
    s = moment
    return dict(wash=kit.flat("wash_cottage_" + s, WASH[s]), tone=kit.flat("wash_cottage_tone_" + s, kit.lighter(WASH[s])),
                rubble=kit.flat("rubble_cottage_" + s, RUBBLE[s]), roof=kit.flat("tile_cottage_" + s, ROOF[s]),
                roof_under=kit.flat("roof_under_cottage", ROOF_UNDER, both=True), trim=kit.flat("trim_cottage", TRIM),
                door=kit.flat("door_cottage", TRIM), floor=kit.flat("boards_cottage_" + s, FLOORBOARD[s]),
                timber=kit.flat("timber_cottage_" + s, TIMBER[s]), slate=kit.flat("stone_cottage_slate", SLATE),
                chalk=kit.flat("paint_cottage_chalk", CHALK), glass=kit.flat("glass", kit.GLASS),
                bed=kit.flat("iron_cottage_bed", BED_IRON), rust=kit.flat("iron_cottage_rust", RUST),
                blanket=kit.flat("cloth_cottage_blanket", BLANKET), band=kit.flat("cloth_cottage_band", BAND),
                mattress=kit.flat("cloth_cottage_mattress", MATTRESS), cloak=kit.flat("cloth_cottage_cloak_" + s, CLOAK[s], both=True),
                iron=kit.flat("iron", kit.IRON))


def box(b, mat, u0, u1, v0, v1, z0, z1):
    """A box given in the cottage's frame."""
    b.box(mat, X(u0), X(u1), Y(v0), Y(v1), z0, z1)


def walls(b, Mm, moment):
    """The walls on their solids, the footing of rubble showing a hand over the ground, quoins a step lighter at the corners."""
    for bl in CS.cottage_walls():
        if bl.what == "footing":                                                     # under the floor, and a band of it round the outside
            b.box(Mm["rubble"], bl.x0, bl.x1, bl.y0, bl.y1, bl.z0, bl.z1 - 0.02)
            for u0, u1, v0, v1 in ((-HALF - 0.06, HALF + 0.06, -0.06, 0.0), (-HALF - 0.06, HALF + 0.06, D, D + 0.06),
                                   (-HALF - 0.06, -HALF, 0.0, D), (HALF, HALF + 0.06, 0.0, D)):
                box(b, Mm["rubble"], u0, u1, v0, v1, bl.z0, bl.z1 + 0.25)
        else:
            b.box(Mm["wash"], bl.x0, bl.x1, bl.y0, bl.y1, max(bl.z0, FLOOR + 0.25), bl.z1)
    for u, v in ((-HALF, 0.0), (HALF, 0.0), (-HALF, D), (HALF, D)):          # the quoins, long and short in turn
        for k in range(4):
            z = FLOOR + 0.35 + k * 0.62
            lu, lv = (0.42, 0.24) if k % 2 == 0 else (0.24, 0.42)
            su, sv = (1 if u < 0 else -1), (1 if v == 0.0 else -1)
            box(b, Mm["tone"], min(u, u + su * lu) - 0.015, max(u, u + su * lu) + 0.015, min(v, v + sv * lv) - 0.015, max(v, v + sv * lv) + 0.015,
                z, z + 0.3)


def windows(b, Mm, moment, rng):
    """The two south windows: a frame of the wall's tone, a sill, the glass outside and in, and two shutters (A folded back; B one hanging, one gone)."""
    for k, (u, w, z0, z1) in enumerate(CS.cottage_windows()):
        for v0, v1 in ((-0.03, 0.0), (W, W + 0.03)):                             # the glass, seen from outside and from the room
            box(b, Mm["glass"], u - w / 2, u + w / 2, v0, v1, z0, z1)
        box(b, Mm["tone"], u - w / 2 - 0.08, u + w / 2 + 0.08, -0.05, 0.0, z1, z1 + 0.08)
        box(b, Mm["tone"], u - w / 2 - 0.12, u + w / 2 + 0.12, -0.12, 0.02, z0 - 0.07, z0)   # the sill
        for s in (-1, 1):
            box(b, Mm["tone"], u + s * w / 2 - (0.08 if s > 0 else 0.0), u + s * w / 2 + (0.0 if s > 0 else -0.08) + (0.08 if s < 0 else 0.0),
                -0.05, 0.0, z0, z1)
            if moment == "B" and (k + (s > 0)) % 2 == 0:
                continue                                                              # a shutter gone
            hu = u + s * w / 2
            if moment == "A":                                                         # folded back flat on the wall
                box(b, Mm["trim"], min(hu, hu + s * w / 2), max(hu, hu + s * w / 2), -0.06, -0.03, z0, z1)
            else:                                                                     # hanging from its upper hinge, skewed
                p = [(X(hu), Y(-0.05), z1), (X(hu + s * w * 0.5), Y(-0.35), z1 - 0.1), (X(hu + s * w * 0.4), Y(-0.4), z0 + 0.15), (X(hu), Y(-0.05), z0 + 0.3)]
                b.quad(Mm["trim"], p if s > 0 else p[::-1])
                b.quad(Mm["trim"], p[::-1] if s > 0 else p)


def door(b, Mm, moment):
    """The door in the north wall: its frame of the wall's tone; A the leaf of planks open outward onto the path; B fallen in on the floor."""
    d0, d1 = C["door"]
    top = FLOOR + C["door_h"]
    for u in (d0 - 0.1, d1):
        box(b, Mm["tone"], u, u + 0.1, D, D + 0.04, FLOOR, top + 0.1)
    box(b, Mm["tone"], d0 - 0.1, d1 + 0.1, D, D + 0.04, top, top + 0.12)
    box(b, Mm["rubble"], d0 - 0.15, d1 + 0.15, D - 0.05, D + 0.35, FLOOR, FLOOR + 0.03)   # the threshold stone
    w = d1 - d0
    if moment == "A":                                                                 # open outward onto the keeper's path, square to the wall east of it
        box(b, Mm["door"], d1 + 0.02, d1 + 0.07, D + 0.02, D + w, FLOOR + 0.03, top - 0.03)
    else:                                                                             # fallen into the room, on the floor
        box(b, Mm["door"], d0 + 0.05, d1 + 0.05, D - W - 2.0, D - W - 0.1, FLOOR + 0.03, FLOOR + 0.08)


def gable(b, Mm, v0):
    """The two gables up to the ridge (from v0: 0 the whole triangle, OPEN its north half), each a face outside and a face inside the room."""
    rise = C["rise"]
    for s in (-1, 1):
        u = s * HALF
        pts = [(X(u), Y(v0), EAVE), (X(u), Y(D), EAVE), (X(u), Y(OPEN), EAVE + rise)]
        inner = [(x - s * W, y, z) for (x, y, z) in pts]
        bm = b.bm(Mm["wash"])
        bm.faces.new([bm.verts.new(p) for p in (pts if s > 0 else pts[::-1])])
        bm.faces.new([bm.verts.new(p) for p in (inner[::-1] if s > 0 else inner)])


def roof(b, Mm, moment):
    """The roof on its solids' quads, a tile's thickness over them and the underside of the eave; the ridge's caps in A; in B the torn edge at the ridge
    and two rafters broken off over the open half."""
    lift = 0.12
    for q in CS.cottage_roof(moment):
        top = [(x, y, z + lift) for (x, y, z) in q]
        b.quad(Mm["roof"], top)
        b.quad(Mm["roof_under"], list(reversed(q)))
        for p, r, pt, rt in zip(q, q[1:] + q[:1], top, top[1:] + top[:1]):
            b.quad(Mm["roof"], [p, r, rt, pt])
    o, rise = C["over"], C["rise"]
    if moment == "A":
        box(b, Mm["roof"], -HALF - o - 0.04, HALF + o + 0.04, OPEN - 0.13, OPEN + 0.13, EAVE + rise + 0.02, EAVE + rise + 0.2)
        gable(b, Mm, 0.0)
    else:
        rng = random.Random(101)
        u = -HALF - C["over"]
        while u < HALF + C["over"]:                                                   # the torn edge of the slope at the ridge: tiles broken off unevenly
            w = rng.uniform(0.18, 0.3)
            box(b, Mm["roof"], u, u + w - 0.02, OPEN - rng.uniform(0.05, 0.3), OPEN + 0.05, EAVE + rise - 0.05, EAVE + rise + rng.uniform(0.05, 0.16))
            u += w
        ru0, ru1 = 0.4, 2.2                                                           # a section of the south slope fallen in where the desk stood: its foot on
        head, foot = (W + 0.05, EAVE - 1.3), (2.7, FLOOR + 0.05)                     # the floor, its head caught on the south wall's top
        top = [(X(ru0), Y(head[0]), head[1]), (X(ru1), Y(head[0]), head[1] + 0.2), (X(ru1 + 0.1), Y(foot[0]), foot[1]), (X(ru0 - 0.1), Y(foot[0] - 0.15), foot[1])]
        b.quad(Mm["roof"], top)
        b.quad(Mm["roof_under"], top[::-1])
        for k in range(1, 7):                                                         # the courses of its tiles, broken: each a ridge over part of the slab
            f = k / 7 + rng.uniform(-0.03, 0.03)
            g0, g1 = rng.uniform(0.0, 0.35), rng.uniform(0.6, 1.0)
            p0 = [top[0][i] + f * (top[3][i] - top[0][i]) for i in range(3)]
            p1 = [top[1][i] + f * (top[2][i] - top[1][i]) for i in range(3)]
            a0 = [p0[i] + g0 * (p1[i] - p0[i]) for i in range(3)]
            a1 = [p0[i] + g1 * (p1[i] - p0[i]) for i in range(3)]
            b.tube(Mm["roof"], (a0[0], a0[1], a0[2] + 0.04), (a1[0], a1[1], a1[2] + 0.04 + rng.uniform(-0.03, 0.05)), 0.045, n=4)
        for k in range(14):                                                           # loose tiles round its foot, tilted every way
            cu, cv = rng.uniform(-0.6, 2.4), rng.uniform(1.6, 2.6)
            a0, t = rng.uniform(0.0, math.pi), rng.uniform(0.0, 0.5)
            du, dv = 0.16 * math.cos(a0), 0.16 * math.sin(a0)
            z = FLOOR + 0.02 + rng.uniform(0.0, 0.12)
            q = [(X(cu - du + dv * 0.6), Y(cv - dv - du * 0.6), z), (X(cu + du + dv * 0.6), Y(cv + dv - du * 0.6), z + t * 0.2),
                 (X(cu + du - dv * 0.6), Y(cv + dv + du * 0.6), z + t * 0.2 + 0.03), (X(cu - du - dv * 0.6), Y(cv - dv + du * 0.6), z + 0.03)]
            b.quad(Mm["roof"], q)
            b.quad(Mm["roof_under"], q[::-1])
        for u in (-1.2, 1.0):                                                         # rafters broken off at the ridge, over the open half
            b.tube(Mm["timber"], (X(u), Y(OPEN + 0.1), EAVE + rise - 0.05), (X(u + 0.1), Y(OPEN - 0.9), EAVE + rise - 0.55), 0.06, n=4)
        gable(b, Mm, 0.0)                                                             # the gables of stone stand; only the slope fell


def room(b, Mm, moment, rng):
    """The floor, the tie beams, the bed, the desk and stool, the slate with the chalk map, the cloak on its peg; in B what the open sky left."""
    e = HALF - W
    u = -e
    while u < e - 1e-3:                                                               # the floor, boards along v
        box(b, Mm["floor"], u + 0.004, min(u + 0.22, e) - 0.004, W, D - W, FLOOR - 0.02, FLOOR + 0.012)
        u += 0.22
    for v in CS.ties():
        if moment == "B" and v < OPEN:                                               # the south tie gone with its slope: two stubs in the walls
            for s in (-1, 1):
                box(b, Mm["timber"], s * e - (0.25 if s > 0 else 0.0), s * e + (0.25 if s < 0 else 0.0), v - spec.TIE / 2, v + spec.TIE / 2, EAVE, EAVE + spec.TIE)
            continue
        box(b, Mm["timber"], -HALF, HALF, v - spec.TIE / 2, v + spec.TIE / 2, EAVE, EAVE + spec.TIE)
    u0, u1, v0, v1, top = C["bed"]                                                    # the iron bed: rails, legs, a head and a foot of bars
    iron = Mm["bed"] if moment == "A" else Mm["rust"]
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
    if moment == "A":
        box(b, Mm["mattress"], u0 + 0.06, u1 - 0.06, v0 + 0.06, v1 - 0.06, z - 0.12, z + 0.02)
        box(b, Mm["blanket"], u0 + 0.05, u1 - 0.3, v0 + 0.04, v1 - 0.04, z + 0.02, z + 0.07)
        box(b, Mm["band"], u0 + 0.5, u0 + 0.62, v0 + 0.035, v1 - 0.035, z + 0.02, z + 0.075)   # the red band across it
        box(b, Mm["mattress"], u1 - 0.32, u1 - 0.08, v0 + 0.2, v1 - 0.2, z + 0.02, z + 0.12)   # the pillow, at the head (east)
    else:                                                                             # the mattress gone; the spring's slats, rusted, two dropped
        for k in range(6):
            uu = u0 + 0.15 + k * (u1 - u0 - 0.3) / 5
            if k in (2, 4):
                continue
            b.tube(Mm["rust"], (X(uu), Y(v0 + 0.03), z - 0.1), (X(uu), Y(v1 - 0.03), z - 0.1), 0.015, n=4)
    u0, u1, v0, v1, top = C["desk"]                                                   # the desk and its stool; in B stubs of their legs and a stain
    if moment == "A":
        box(b, Mm["timber"], u0, u1, v0, v1, FLOOR + top - 0.04, FLOOR + top)
        for uu, vv in ((u0 + 0.03, v0 + 0.03), (u1 - 0.08, v0 + 0.03), (u0 + 0.03, v1 - 0.08), (u1 - 0.08, v1 - 0.08)):
            box(b, Mm["timber"], uu, uu + 0.05, vv, vv + 0.05, FLOOR, FLOOR + top - 0.04)
        box(b, Mm["timber"], u0 + 0.2, u0 + 0.55, v1 + 0.15, v1 + 0.5, FLOOR + 0.42, FLOOR + 0.46)   # the stool
        for uu, vv in ((u0 + 0.22, v1 + 0.17), (u0 + 0.5, v1 + 0.17), (u0 + 0.22, v1 + 0.45), (u0 + 0.5, v1 + 0.45)):
            box(b, Mm["timber"], uu, uu + 0.03, vv, vv + 0.03, FLOOR, FLOOR + 0.42)
        box(b, Mm["mattress"], u0 + 0.15, u0 + 0.5, v0 + 0.2, v0 + 0.45, FLOOR + top, FLOOR + top + 0.005)   # a drawing, and the box of chalks
        box(b, Mm["chalk"], u0 + 0.6, u0 + 0.75, v0 + 0.3, v0 + 0.38, FLOOR + top, FLOOR + top + 0.04)
    else:
        for uu, vv in ((u0 + 0.03, v0 + 0.03), (u1 - 0.08, v1 - 0.08)):
            box(b, Mm["timber"], uu, uu + 0.05, vv, vv + 0.05, FLOOR, FLOOR + 0.12)
        box(b, Mm["rust"], u0 + 0.2, u1 - 0.1, v0 + 0.1, v1 - 0.1, FLOOR + 0.013, FLOOR + 0.016)   # the stain of its iron nails
    if moment == "A":                                                                 # A: the wardrobe, the shelf of books and toys, a rug before the slate
        u0, u1, v0, v1, top = C["wardrobe"]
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
        su0, su1, _, _ = CS.chalk_board()
        box(b, Mm["timber"], su0 - 0.3, su1 + 0.3, W + 0.25, W + 1.75, FLOOR + 0.012, FLOOR + 0.022)
        box(b, Mm["bed"], su0 - 0.12, su1 + 0.12, W + 0.43, W + 1.57, FLOOR + 0.022, FLOOR + 0.026)
    su0, su1, sz0, sz1 = CS.chalk_board()                                            # the slate on the south wall's inner face, and the chalk map
    box(b, Mm["timber"], su0 - 0.05, su1 + 0.05, W, W + 0.03, sz0 - 0.05, sz1 + 0.05)
    box(b, Mm["slate"], su0, su1, W + 0.03, W + 0.05, sz0, sz1)
    cz, cu = 0.5 * (sz0 + sz1), 0.5 * (su0 + su1)
    cv = W + 0.055

    def chalk_line(pts, r=0.008):
        for (a0, a1), (c0, c1) in zip(pts, pts[1:]):
            b.tube(Mm["chalk"], (X(cu + a0), Y(cv), cz + a1), (X(cu + c0), Y(cv), cz + c1), r, n=3)
    if moment == "A":
        isle = [(-0.55, -0.2), (-0.35, 0.3), (0.0, 0.38), (0.4, 0.25), (0.6, -0.05), (0.35, -0.35), (-0.2, -0.38), (-0.55, -0.2)]
        chalk_line(isle)                                                              # the island
        chalk_line([(-0.25, -0.1), (-0.25, 0.12), (-0.15, 0.22), (-0.05, 0.12), (-0.05, -0.1), (-0.25, -0.1)])   # the bell tower
        chalk_line([(0.3, 0.0), (0.3, 0.2), (0.36, 0.28), (0.42, 0.2), (0.42, 0.0)])   # the lighthouse
        chalk_line([(-0.05, 0.1), (0.0, 0.1), (0.0, 0.03), (0.05, 0.03), (0.05, -0.04), (0.1, -0.04), (0.1, -0.1)])   # the stair beside it
        chalk_line([(-0.02, -0.18), (0.12, -0.3)], 0.012)                             # a cross under the stair: the hideout (finds 'chalk map')
        chalk_line([(-0.02, -0.3), (0.12, -0.18)], 0.012)
        chalk_line([(0.36, -0.02), (0.2, -0.12), (0.0, -0.2), (-0.12, -0.26)], 0.005)   # the way there, dotted by the hand
    else:
        chalk_line([(-0.35, 0.3), (0.0, 0.38), (0.25, 0.3)], 0.005)                  # a ghost of the coast, the rest washed off
    pu, pv, pz = -0.95, D - W - 0.02, FLOOR + 1.55                                   # the peg by the door, and the child's cloak on it
    b.tube(Mm["timber"], (X(pu), Y(pv), pz), (X(pu), Y(pv - 0.12), pz + 0.03), 0.02, n=4)
    kit.drape(b, Mm["cloak"], (X(pu - 0.2), Y(pv - 0.1), pz), (X(pu + 0.2), Y(pv - 0.1), pz), (0.0, -1.0), 0.7, rng, folds=1.5, cols=6, rows=4,
              depth=0.05, fan=0.2)


def build():
    """Both moments of the cottage."""
    for moment in ("A", "B"):
        rng = random.Random(97)
        Mm = materials(moment)
        b = kit.Builder(Matrix.Identity(4))
        walls(b, Mm, moment)
        windows(b, Mm, moment, rng)
        door(b, Mm, moment)
        roof(b, Mm, moment)
        room(b, Mm, moment, rng)
        b.objects("cottage_" + moment, smooth=(Mm["cloak"].name,), moment=moment)
