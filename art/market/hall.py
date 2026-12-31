"""The market hall (DESIGN 7.8, 7.12, 8.10), the landmark of the market, made on the solids of the plan (landmarks.market_hall, which the game keeps as the
collider): a tall arcade on the square whose arch leads into a short passage that is a dead end, over it the upper hall with its loggia on the square,
its door on an outside stair from the hall lane, a gable roof and the clock turret. Every measure is spec's (HALL, HALL_UPPER, SQUARE_Z) or plan.py's.

The frame: u along the front from the middle of the hall (x - HALL c x), v into the hall from the face of its front (y - its front's y), z metres over
the sea.
"""
import math
import random

import numpy as np
from mathutils import Matrix, Vector

import furnish
import kit
import plan
from island import furniture as F
from island import spec
from island.parts import goods
from island.solids import hall as HS

WASH = (0.90, 0.75, 0.54)          # a warm ochre lime, the market's largest wall
TRIM = (0.40, 0.52, 0.54)          # a grey teal across from it (6.12), about 0.2 under it in value: the doors and the shutters
DIAL = (0.94, 0.90, 0.78)          # the clock's face (the generator's)
REVEAL, FRAME = 0.22, 0.08
WIN = (0.8, 2.8, 3.4)              # the tall windows of the arcade's piers: width, height, sill over the square (the generator's glass)
WIN_U = (4.0, 5.6)                 # their middles each side of the arch
CUPBOARD = (0.44, 0.32, 0.22)      # the committee's furniture: a dark walnut, under the wall's value
FLOOR = ((0.86, 0.70, 0.51), (0.80, 0.64, 0.46), (0.91, 0.76, 0.57))   # the boards of the upper floor: a warm wood in three tones, against the cool light that comes in over the sea
DADO = 0.98                        # the painted boarding round the hall's walls: its height over the floor
PLANK = (0.62, 0.50, 0.36)         # raw boards: the trestle, the bench's seat, the shelves
PAPER = (0.90, 0.86, 0.74)         # the notices of the fair and the ledgers' pages
TAG = (0.66, 0.58, 0.44)           # the numbers of the let stalls: strips of plain wood, darker than the page of the ledger
LANTERNS = ((0.95, 0.89, 0.74), (0.80, 0.24, 0.20), (0.92, 0.70, 0.24), (0.22, 0.42, 0.58))   # the paper of the fair's lanterns (island/parts/goods.py)
FLAGS = spec.HALL_UPPER["bunting"]["colours"]                               # the bunting: red, ochre, blue (the fair's, the one place they are bright)
MEASURE = (0.90, 0.60, 0.13)       # the pale wood of the measures; of copper they were pink in the cool light of the noon indoors
LEDGERS = ((0.54, 0.22, 0.16), (0.24, 0.36, 0.44), (0.66, 0.48, 0.22))  # the spines of the ledgers
WALNUT, RAW = F.Wood(CUPBOARD, (0.56, 0.42, 0.28)), F.Wood((0.54, 0.43, 0.31), PLANK)      # the committee's cupboards; tables and benches of raw boards
SLATE = (0.15, 0.25, 0.30)         # the board of the stalls in the passage
LAMP_PAPER = (1.0, 0.82, 0.48)     # a lantern's paper with the light in it (island/parts/goods.py)
LIT_WEST = -2.0                    # the fair's lanterns west of this u burn: a warm end of the hall round the committee's supper, the rest still to be lit


def materials():
    key = "hall_A"
    return dict(paint=kit.flat("paint", kit.PAINT), casing=kit.flat("casing", kit.PAINT), glass=kit.flat("glass", kit.GLASS),
                stone=kit.flat("stone", kit.STONE), iron=kit.flat("iron", kit.IRON), iron_grey=kit.flat("iron_grey", kit.IRON_GREY),
                pot=kit.flat("pot", kit.POT), cheek=kit.flat("stone_hall_cheek", (0.80, 0.74, 0.64)),      # the stone of the lanes' walls, across from which it stands
                step=kit.flat("step", kit.STEP), step_nose=kit.flat("step_nose", kit.STEP_NOSE),
                wash=kit.flat("wash_" + key, WASH), tone=kit.flat("wash_tone_" + key, kit.lighter(WASH)),
                trim=kit.flat("trim_" + key, TRIM), door=kit.flat("door_" + key, TRIM), base=kit.flat("base_" + key, kit.BASE),
                beam=kit.flat("timber_hall_beam", (0.30, 0.24, 0.18)), dial=kit.flat("paint_dial_" + key, DIAL),
                roof=kit.flat("tile_" + key, kit.TERRACOTTA), roof_under=kit.flat("roof_under_market", kit.ROOF_UNDER, both=True),
                ridge=kit.flat("tile_market_ridge", kit.TERRACOTTA_RIDGE), slate=kit.flat("roof_slate_hall", (0.42, 0.44, 0.47)),
                wood=kit.flat("boards_hall_A", CUPBOARD),
                plank=kit.flat("timber_hall_A", PLANK),
                paper=kit.flat("cloth_hall_paper_A", PAPER),
                rope=kit.flat("rope_hall", kit.ROPE),
                gap=kit.flat("timber_hall_gap", (0.52, 0.39, 0.27)), lamp_paper=kit.flat("lamp_glass_paper", LAMP_PAPER, both=True), dado=kit.flat("trim_hall_dado_A", (0.44, 0.60, 0.60)), rail=kit.flat("trim_hall_rail_A", (0.62, 0.74, 0.72)),
                night=kit.flat("trim_hall_night", (0.17, 0.26, 0.44), both=True), sea=kit.flat("trim_hall_sea", (0.32, 0.54, 0.68), both=True),
                **{"floor%d" % k: kit.flat("boards_hall_floor%d" % k, c) for k, c in enumerate(FLOOR)},
                **{"paper%d" % k: kit.flat("trim_hall_lantern%d" % k, c, both=True) for k, c in enumerate(LANTERNS)},
                **{"flag%d" % k: kit.flat("trim_hall_flag%d_A" % k, c, both=True) for k, c in enumerate(FLAGS)})


class Hall:
    """The measures of the hall in its frame, from spec."""

    def __init__(self):
        (cx, cy), self.w, self.d = spec.HALL["c"], spec.HALL["w"], spec.HALL["d"]
        self.frame = Matrix.Translation((cx, cy - self.d / 2, 0.0))
        self.cy = self.d / 2                                             # the middle of the depth, in v
        u = spec.HALL_UPPER
        self.sq, self.floor, self.top = spec.SQUARE_Z, u["floor"], u["floor"] + u["wall"]
        self.z0 = self.sq - 0.4
        self.aw, self.ah = spec.HALL["arch"]
        self.door = tuple(x - cx for x in u["door"])
        sx, sya, syb = u["stair"]
        self.stair = (sx - cx, sya - (cy - self.d / 2), syb - (cy - self.d / 2))
        self.roof, self.turret = spec.HALL["roof"], spec.HALL["turret"]


def free_end(Mm, h):
    """The east end of the hall over the stall stair (spec.PLAIN["free_ends"]): it looks on the stair and has no window, since the upper hall's stack of forms stands against it."""
    b = kit.Builder(h.frame @ Matrix.Translation((h.w / 2, h.d / 2, h.sq)) @ Matrix.Rotation(math.pi / 2, 4, "Z"))
    M = dict(Mm, course=Mm["tone"], sill=Mm["stone"], **kit.end_materials("hall_A", WASH))
    kit.free_end(b, M, -h.d / 2, h.d / 2, spec.PLAIN["free_ends"]["hall"], random.Random(17))
    b.objects("hall_end_A")


def body(Mm, h):
    """The arcade's storey as one block to the upper floor: the passage cut through to the door at its back, a round head over the arch (a recess, the
    lintel's solid is behind it) and the tall windows."""
    r = h.aw / 2
    cuts = [(Matrix.Translation((0.0, (h.d - 0.4 - 0.5) / 2, (h.z0 + h.sq + h.ah) / 2)) @ Matrix.Diagonal((h.aw, h.d - 0.4 + 0.5, h.sq + h.ah - h.z0, 1)), 0.0)]
    cuts += kit.arch_cuts(0.0, h.aw, h.sq + h.ah, h.sq, -0.5, 0.3)
    ww, wh, sill = WIN
    for s in (-1, 1):
        for u in WIN_U:
            cuts.append((Matrix.Translation((s * u, (REVEAL - 0.5) / 2, h.sq + sill + wh / 2)) @ Matrix.Diagonal((ww, REVEAL + 0.5, wh, 1)), 0.0))
    kit.cut_block("hall_body_A", Mm["wash"], h.frame, -h.w / 2, h.w / 2, 0.0, h.d, h.z0, h.floor, cuts)


def arcade(b, Mm, h, rng):
    """The front of the arcade: the stone base, the jambs of the arch (stone pilasters, the generator's), its ring and keystone, the fanlight in its head,
    the passage's door at its back, the tall windows, a band at the upper floor and the lamp of the hall over the arch."""
    r = h.aw / 2
    spring = h.sq + h.ah
    kit.base_course(b, Mm["base"], -h.w / 2, h.w / 2, 0.04, h.z0, h.sq + 0.6, [(-r, r, h.sq, spring)])
    for s in (-1, 1):
        b.box(Mm["stone"], s * (r + 0.1) - 0.35, s * (r + 0.1) + 0.35, -0.3, 0.1, h.sq, spring)
        for k in range(int(h.ah / 0.5)):                                 # the pilaster's courses, a hair proud of each other
            z = h.sq + 0.5 * k
            b.box(Mm["stone"], s * (r + 0.1) - 0.37, s * (r + 0.1) + 0.37, -0.32, -0.3, z + 0.03, z + 0.47)
    kit.arch_ring(b, dict(Mm, paint=Mm["stone"]), 0.0, h.aw, spring, rng, foot=spring)
    end = h.d - HS.PASSAGE_END                                           # the walls of the passage painted as high as those of the hall over it
    for s in (-1, 1):
        for mat, low, high, out in (("dado", 0.0, DADO, 0.012), ("rail", DADO, DADO + 0.05, 0.035)):
            b.box(Mm[mat], *sorted((s * r, s * (r - out))), 0.1, end, h.sq + low, h.sq + high)
    pts = kit.arch_points(0.0, spring, r)                                 # the fanlight: glass behind iron bars fanning from the middle
    for (ua, za), (ub, zb) in zip(pts, pts[1:]):
        b.quad(Mm["glass"], [(0.0, 0.28, spring), (ua, 0.28, za), (ub, 0.28, zb)])
    for k in range(7):
        a = math.pi * k / 6
        b.tube(Mm["iron"], (0.0, 0.25, spring), (r * math.cos(a), 0.25, spring + r * math.sin(a)), 0.02, n=5)
    b.box(Mm["iron"], -r, r, 0.22, 0.28, spring - 0.03, spring + 0.03)
    kit.plank_doors(b, Mm, Mm["door"], -r, r, h.d - HS.PASSAGE_END - 0.05, h.sq, h.sq + h.ah, random.Random(7))
    ww, wh, sill = WIN
    k = 0
    for s in (-1, 1):
        for u in WIN_U:
            state = "open" if k % 3 else "shut"
            kit.window(b, Mm, s * u, h.sq + sill, ww, wh, REVEAL, FRAME, state, rng)
            k += 1
    b.box(Mm["tone"], -h.w / 2, h.w / 2, -0.03, 0.0, h.floor - 0.25, h.floor + 0.02)
    for s, edge in ((-1, -h.w / 2), (1, h.w / 2)):                       # quoins up the arcade's corners
        z, k = h.sq + 0.7, 0
        while z < h.floor - 0.6:
            reach = 0.5 if k % 2 == 0 else 0.32
            b.box(Mm["tone"], min(edge, edge - s * reach), max(edge, edge - s * reach), -0.012, 0.0, z, z + 0.44)
            z += 0.5
            k += 1


def stall_board(b, h):
    """The board of the stalls on the wall across from the clerk's counter: a slate in a frame of wood, a peg for each stall of the fair, the numbers of those that are let hung on
    them, two pegs still bare. One tag alone is red: with eighteen in three colours the board was the loudest thing in the room. The one thing on that wall (DESIGN 9, The rooms). Returns the materials to draw smooth."""
    pen = furnish.Pen(b, "hall", (0.0, 0.0, 0.0))
    at = pen.sub(h.aw / 2, 0.5 * (h.d - HS.PASSAGE_END) + 0.2, h.sq + 1.85, -math.pi / 2)
    wide, high, frame = 2.3, 1.15, 0.09
    with b.hung(1.0, 0.0, 0.0):
        at.box("wood", -wide / 2, wide / 2, -0.03, 0.0, -high / 2, high / 2, SLATE)
        for u0, u1, w0, w1 in ((-1, 1, 1, 1), (-1, 1, -1, -1), (-1, -1, -1, 1), (1, 1, -1, 1)):
            a, c = sorted((u0 * wide / 2, u1 * wide / 2)), sorted((w0 * high / 2, w1 * high / 2))
            at.box("wood", a[0] - frame / 2, a[1] + frame / 2, -0.06, 0.0, c[0] - frame / 2, c[1] + frame / 2, CUPBOARD)
        at.box("wood", -wide / 2 - 0.08, wide / 2 + 0.08, -0.11, 0.0, -high / 2 - 0.09, -high / 2 - 0.045, CUPBOARD)      # the ledge under it, the chalk and the cloth on it
        at.bar("trim", (0.62, -0.075, -high / 2 - 0.033), (0.72, -0.07, -high / 2 - 0.033), 0.010, PAPER, n=8)
        at.box("cloth", 0.80, 0.98, -0.10, -0.02, -high / 2 - 0.045, -high / 2 - 0.015, FLAGS[0])
        for k in range(10):
            row, col = divmod(k, 5)
            u, w = -0.80 + 0.40 * col, 0.30 - 0.46 * row
            at.bar("trim", (u, -0.03, w), (u, -0.07, w + 0.01), 0.010, F.BRASS, n=8)
            if k in (6, 9):
                continue
            colour = FLAGS[0] if k == 3 else TAG
            at.box("trim", u - 0.095, u + 0.095, -0.05, -0.035, w - 0.25, w - 0.02, colour)
            at.box("trim", u - 0.05, u + 0.05, -0.053, -0.05, w - 0.14, w - 0.115, SLATE)                                  # the stroke of its number, too small to read
            at.box("trim", u - 0.05, u + (0.05, 0.02, 0.035)[k % 3], -0.053, -0.05, w - 0.18, w - 0.16, SLATE)
    return furnish.round_names(pen)


def measures(b, h):
    """The clerk's measures over his counter: a shelf on the wall and on it five of wood with iron hoops, each smaller than the one before. Goods are not kept here, and a measure of the market is
    what a seller is held to. Returns the materials to draw smooth."""
    pen = furnish.Pen(b, "hall", (0.0, 0.0, 0.0))
    at = pen.sub(-h.aw / 2, spec.HALL_COUNTER[1] - (spec.HALL["c"][1] - h.d / 2), h.sq + 1.62, math.pi / 2)
    with b.hung(-1.0, 0.0, 0.0):
        at.box("wood", -0.92, 0.92, -0.28, 0.0, -0.05, 0.0, CUPBOARD)
        for u in (-0.70, 0.70):
            at.box("wood", u - 0.03, u + 0.03, -0.20, 0.0, -0.22, -0.05, CUPBOARD)
    u = -0.78
    for r, high in ((0.135, 0.34), (0.115, 0.28), (0.095, 0.22), (0.077, 0.17), (0.060, 0.12)):
        u += r
        at.lathe("trim", u, -0.14, ((r, 0.0), (r, high - 0.03), (r + 0.010, high - 0.02), (r + 0.010, high), (r - 0.008, high), (r - 0.012, 0.35 * high), (0.0, 0.35 * high)), MEASURE, n=28)
        for w in (0.16, 0.74):                                                    # two hoops and a handle: with none they were flower pots
            at.lathe("iron", u, -0.14, ((r, w * high), (r + 0.006, w * high + 0.003), (r + 0.006, w * high + 0.022), (r, w * high + 0.025)), F.IRON, n=28)
        ear = [(u + 0.05 * r, -0.14 - r - 0.55 * r * math.sin(math.pi * k / 8), high * (0.30 + 0.40 * k / 8)) for k in range(9)]
        at.line("iron", ear, 0.09 * r, F.IRON, n=8)
        u += r + 0.13
    return furnish.round_names(pen)


def loggia(b, Mm, h):
    """The upper hall, open on the square: its side walls and its back wall with the door to the outside stair (the plan's solids), the parapet (of
    0.95 m), five columns and the architrave, a floor of stone, the tie beams to the back wall."""
    w2, d, f, top = h.w / 2, h.d, h.floor, h.top
    d0, d1 = h.door
    for s in (-1, 1):
        b.box(Mm["wash"], s * w2 - (0.4 if s > 0 else 0.0), s * w2 + (0.4 if s < 0 else 0.0), 0.0, d, f, top)
    for a0, a1 in ((-w2, d0), (d1, w2)):
        b.box(Mm["wash"], a0, a1, d - 0.4, d, f, top)
    b.box(Mm["wash"], d0, d1, d - 0.4, d, f + 2.3, top)
    for (u0, u1, z0, z1) in ((d0 - 0.14, d0, f, f + 2.44), (d1, d1 + 0.14, f, f + 2.44), (d0, d1, f + 2.3, f + 2.44)):
        b.box(Mm["stone"], u0, u1, d - 0.44, d - 0.4, z0, z1)
    b.box(Mm["stone"], -w2, w2, 0.0, 0.3, f, f + 0.95)
    b.box(Mm["tone"], -w2 - 0.02, w2 + 0.02, -0.04, 0.34, f + 0.95, f + 1.03)                # the parapet's coping
    cols = [-w2 + 1.5 + k * (h.w - 3.0) / 4 for k in range(5)]
    for u in cols:
        b.box(Mm["stone"], u - 0.25, u + 0.25, -0.05, 0.45, f, top)
        b.box(Mm["stone"], u - 0.32, u + 0.32, -0.12, 0.52, top - 0.5, top - 0.3)           # a plain capital
        b.box(Mm["stone"], u - 0.3, u + 0.3, -0.1, 0.5, f + 0.95, f + 1.1)                   # its foot on the coping
        b.box(Mm["beam"], u - spec.TIE / 2, u + spec.TIE / 2, 0.45, d - 0.4, top - spec.TIE, top)
    b.box(Mm["stone"], -w2, w2, -0.05, 0.45, top - 0.3, top)
    floor(b, Mm, -w2 + 0.4, w2 - 0.4, 0.3, d - 0.4, f)
    kit.cornice(b, dict(Mm, paint=Mm["tone"]), h.w + 0.04, top + 0.12, steps=((0.08, 0.10), (0.16, 0.08)))


def floor(b, Mm, u0, u1, v0, v1, f):
    """The upper floor: broad boards along the hall on a dark bed, each row's joints off those of the next, a hair of the bed showing between two."""
    b.box(Mm["gap"], u0, u1, v0, v1, f - 0.02, f + 0.004)
    rng, rows = random.Random(23), 19
    for r in range(rows):
        a, c = v0 + (v1 - v0) * r / rows + 0.006, v0 + (v1 - v0) * (r + 1) / rows - 0.006
        cuts = [u0] + [u0 + (1.1 if r % 2 else 2.6) + 3.0 * k + rng.uniform(-0.35, 0.35) for k in range(4)] + [u1]
        tone = rng.randrange(3)
        for p, q in zip(cuts, cuts[1:]):
            tone = (tone + rng.choice((1, 2))) % 3
            b.quad(Mm["floor%d" % tone], [(p + 0.005, a, f + 0.01), (q - 0.005, a, f + 0.01), (q - 0.005, c, f + 0.01), (p + 0.005, c, f + 0.01)])


def boarding(b, Mm, h):
    """The painted boarding round the three walls of the upper hall, as high as a chair's back: upright boards, a foot and a rail, broken at the door."""
    f, top, wall = h.floor, h.floor + DADO, h.d - 0.4
    w = h.w / 2 - 0.4

    def run(a, c, put):
        """`put(s0, s1, out, z0, z1, mat)`: a box from s0 to s1 along the wall, `out` proud of it."""
        n = max(1, round((c - a) / 0.2))
        put(a, c, 0.012, f, top, "gap")
        for k in range(n):
            put(a + (c - a) * k / n + 0.006, a + (c - a) * (k + 1) / n - 0.006, 0.026, f + 0.1, top - 0.05, "dado")
        put(a, c, 0.045, f, f + 0.13, "rail")
        put(a, c, 0.06, top - 0.06, top, "rail")

    def back(s0, s1, out, z0, z1, mat):
        b.box(Mm[mat], s0, s1, wall - out, wall, z0, z1)
    run(-w, h.door[0] - 0.16, back)
    run(h.door[1] + 0.16, w, back)
    for s in (-1, 1):
        run(0.5, wall, lambda s0, s1, out, z0, z1, mat, s=s: b.box(Mm[mat], *sorted((s * w, s * (w - out))), s0, s1, z0, z1))


def lantern(b, Mm, u, v, z, r, mat):
    """A paper lantern of the fair, its paper of the material `mat`, hung with its cord's top at z: a barrel of paper between two dark rings, a tassel."""
    b.tube(Mm["rope"], (u, v, z - 0.1), (u, v, z), 0.008, n=4)
    shape = ((0.5, 0.0), (0.86, 0.16), (1.0, 0.38), (1.0, 0.62), (0.86, 0.84), (0.5, 1.0))
    foot, tall = z - 0.1 - 2.3 * r, 2.3 * r
    for (r0, s0), (r1, s1) in zip(shape, shape[1:]):
        b.tube(Mm[mat], (u, v, foot + tall * s0), (u, v, foot + tall * s1), r0 * r, n=12, r2=r1 * r)
    for zz in (foot, foot + tall):
        b.tube(Mm["iron"], (u, v, zz - 0.012), (u, v, zz + 0.012), 0.54 * r, n=12)
    b.tube(Mm["paper2"], (u, v, foot - 0.13), (u, v, foot), 0.022, n=4, r2=0.01)


def fair_store(b, Mm, h, block):
    """What the committee keeps for the fair: lanterns under the tie beams, two crates of them below the parapet (`block`: u0, u1, v0, v1, the top), the
    painted cloth of the night and the moon on the east end wall."""
    f = h.floor
    under = h.top - spec.TIE
    for k, x in enumerate(HS.column_xs()):                              # over the committee's table, at the west end, three abreast and lit; the rest one by one along the middle
        u = x - spec.HALL["c"][0]
        for v in (1.35, 2.75, 4.25) if u < LIT_WEST else (2.75,):
            lantern(b, Mm, u, v, under, 0.2 if v == 2.75 else 0.16, "lamp_paper" if u < LIT_WEST else "paper%d" % (k % 4))
    u0, u1, v0, v1, top = block
    wide = (u1 - u0) / 2
    for c in range(2):
        a, e = u0 + c * wide + 0.02, u0 + (c + 1) * wide - 0.02
        slat = (top - 0.1) / 4
        b.box(Mm["gap"], a + 0.02, e - 0.02, v0 + 0.02, v1 - 0.02, f, f + 0.6 * top)
        for j in range(4):
            for s0, s1, t0, t1 in ((a, e, v0, v0 + 0.02), (a, e, v1 - 0.02, v1), (a, a + 0.02, v0, v1), (e - 0.02, e, v0, v1)):
                b.box(Mm["plank"], s0, s1, t0, t1, f + j * slat + 0.012, f + (j + 1) * slat - 0.012)
        for s0 in (a - 0.004, e - 0.056):
            for t0 in (v0 - 0.004, v1 - 0.056):
                b.box(Mm["wood"], s0, s0 + 0.06, t0, t0 + 0.06, f, f + top - 0.08)
        for j in range(3):                                               # folded lanterns, flat as plates, on their sides in the straw
            lu, r = a + 0.16 + 0.2 * j, 0.17
            b.tube(Mm["paper%d" % ((j + 2 * c + 1) % 4)], (lu, 0.5 * (v0 + v1), f + top - 0.19), (lu + 0.12, 0.5 * (v0 + v1), f + top - 0.17), r, n=12)
    w = h.w / 2 - 0.4
    y0, y1, z0, z1, n = 1.5, 4.9, f + 1.12, f + 2.62, 24                 # the painted cloth: the night over the sea, in soft folds from a pole
    b.tube(Mm["plank"], (w - 0.06, y0 - 0.12, z1 + 0.02), (w - 0.06, y1 + 0.12, z1 + 0.02), 0.025, n=6)

    def fold(v):
        return w - 0.05 - 0.02 * math.sin(11.0 * v)
    for j in range(n):
        a, c = y0 + (y1 - y0) * j / n, y0 + (y1 - y0) * (j + 1) / n
        ha, hc = (z0 + 0.42 + 0.06 * abs(math.sin(2.8 * v)) for v in (a, c))
        for lo_a, hi_a, lo_c, hi_c, mat in ((z0, ha, z0, hc, "sea"), (ha, ha + 0.045, hc, hc + 0.045, "paper0"), (ha + 0.045, z1, hc + 0.045, z1, "night")):
            b.quad(Mm[mat], [(fold(a), a, lo_a), (fold(a), a, hi_a), (fold(c), c, hi_c), (fold(c), c, lo_c)])
    b.tube(Mm["paper0"], (w - 0.085, 3.9, z0 + 1.05), (w - 0.08, 3.9, z0 + 1.05), 0.24, n=20)


def roof(b, Mm, h):
    """The gable roof of the plan, its ridge along the front: two slopes from the eaves at the overhang's edge to the ridge over the middle of the depth,
    the gables following the slopes, the turret on the ridge with its pyramid of slate and the clock's face toward the square."""
    R, T = h.roof, h.turret
    ox, oy, rise = R["over_x"], R["over_y"], R["rise"]
    top, d = h.top, h.d
    a, c = -h.w / 2 - ox, h.w / 2 + ox
    slope = rise / (d / 2 + oy)
    t, lift, drop = 0.12, Vector((0, 0, 0.12)), Vector((0, 0, 0.01))
    for v_edge in (-oy, d + oy):
        f = [Vector((a, v_edge, top)), Vector((c, v_edge, top)), Vector((c, d / 2, top + rise)), Vector((a, d / 2, top + rise))]
        if v_edge > 0:
            f.reverse()
        b.quad(Mm["roof"], [p + lift for p in f])
        b.quad(Mm["roof_under"], [p - drop for p in reversed(f)])
        for p, q in zip(f, f[1:] + f[:1]):
            b.quad(Mm["roof"], [p - drop, q - drop, q + lift, p + lift])
    b.box(Mm["ridge"], a - 0.05, c + 0.05, d / 2 - 0.14, d / 2 + 0.14, top + rise + t - 0.06, top + rise + t + 0.1)
    e = oy * slope
    for u, s in ((-h.w / 2, -1), (h.w / 2, 1)):
        pts = [(u, 0.0, top), (u, d, top), (u, d, top + e), (u, d / 2, top + rise), (u, 0.0, top + e)]
        b.bm(Mm["wash"]).faces.new([b.bm(Mm["wash"]).verts.new(p) for p in (pts if s > 0 else pts[::-1])])
        inner = [(u - s * 0.4, v, z) for (u, v, z) in pts]                     # and its face inside the upper hall, seen through the loggia
        b.bm(Mm["wash"]).faces.new([b.bm(Mm["wash"]).verts.new(p) for p in (inner[::-1] if s > 0 else inner)])
    vt = h.cy + T["base"]
    half = T["side"] / 2
    z0, z1 = top + rise - 0.6, top + rise + T["h"] - 0.2
    b.box(Mm["wash"], -half, half, vt - half, vt + half, z0, z1)
    b.box(Mm["tone"], -half - 0.08, half + 0.08, vt - half - 0.08, vt + half + 0.08, z1 - 0.14, z1)
    sr, sh = T["spire"]
    k = sr / math.sqrt(2.0)                                                # the pyramid's corners over the turret's (the plan's is turned 45 degrees)
    corners = [(-k, vt - k), (k, vt - k), (k, vt + k), (-k, vt + k)]
    apex = (0.0, vt, z1 + sh)
    for (u0, v0), (u1, v1) in zip(corners, corners[1:] + corners[:1]):
        b.quad(Mm["slate"], [(u0, v0, z1), (u1, v1, z1), apex, apex])
    b.quad(Mm["slate"], [(u, v, z1) for (u, v) in reversed(corners)])
    dw, dz0, dz1 = T["dial"]
    zc, rr = top + rise + 0.5 * (dz0 + dz1), 0.5 * min(dw, dz1 - dz0)
    face_v = vt - half - 0.02
    n = 16
    for i in range(n):                                                     # the round face of the clock, and its two hands at ten to two
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        b.quad(Mm["dial"], [(0.0, face_v, zc), (rr * math.cos(a1), face_v, zc + rr * math.sin(a1)), (rr * math.cos(a0), face_v, zc + rr * math.sin(a0)),
                            (0.0, face_v, zc)])
    b.tube(Mm["iron"], (0.0, face_v - 0.02, zc), (-0.28, face_v - 0.02, zc + 0.2), 0.025, n=4)
    b.tube(Mm["iron"], (0.0, face_v - 0.02, zc), (0.18, face_v - 0.02, zc + 0.12), 0.03, n=4)
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        p0 = Vector(((rr + 0.08) * math.cos(a0), face_v - 0.01, zc + (rr + 0.08) * math.sin(a0)))
        p1 = Vector(((rr + 0.08) * math.cos(a1), face_v - 0.01, zc + (rr + 0.08) * math.sin(a1)))
        q0 = Vector((rr * math.cos(a0), face_v - 0.01, zc + rr * math.sin(a0)))
        q1 = Vector((rr * math.cos(a1), face_v - 0.01, zc + rr * math.sin(a1)))
        b.quad(Mm["stone"], [q0, q1, p1, p0])


def room(b, Mm, h):
    """The fair committee's upper hall from the island's one set of furniture (island/furniture.py), each piece on its block of island/solids/hall.py. The table and the supper under the
    lit lanterns are a prop of the finds. Returns the materials to draw smooth."""
    f = h.floor
    cx, y0 = spec.HALL["c"][0], spec.HALL["c"][1] - h.d / 2
    blocks = {bl.what: bl for bl in HS.committee_furniture("A")}
    pen, rng = furnish.Pen(b, "hall", (0.0, 0.0, 0.0)), np.random.default_rng(41)

    def of(name, ang=0.0):
        """The frame of a piece that fills the block `name`, its front turned by `ang`, and its size: wide, deep, high."""
        k = blocks[name]
        size = (k.x1 - k.x0, k.y1 - k.y0) if ang == 0.0 else (k.y1 - k.y0, k.x1 - k.x0)
        return pen.sub((k.x0 + k.x1) / 2 - cx, (k.y0 + k.y1) / 2 - y0, f, ang), (*size, k.z1 - f)
    at, (wide, deep, high) = of("cupboard")                                            # the ledgers of the market, a part of each board
    for k, (w, clear) in enumerate(F.shelf(at, wide, deep, high, 5, WALNUT)):
        fill = (0.9, 0.6, 0.8, 0.9, 0.5)[k]
        u0 = 0.06 - wide / 2 if k % 2 == 0 else wide * (0.5 - fill)
        F.books(at.sub(0.0, 0.08 - deep / 2, w), u0, u0 + fill * wide - 0.1, 0.92 * clear, rng, deep - 0.16, LEDGERS)
    at, size = of("press", math.pi / 2)                                                # the press behind the committee's table
    F.cupboard(at, *size, WALNUT)
    at, size = of("bench")                                                             # the bench along the back wall, the notices of the fair over it
    F.plank_seat(at, *size, RAW)
    k, wall = blocks["bench"], h.d - 0.4
    u0, u1 = k.x0 - cx + 0.2, k.x1 - cx - 0.2
    with b.hung(0.0, 1.0, 0.0):
        b.box(Mm["plank"], u0 - 0.06, u1 + 0.06, wall - 0.05, wall, f + 1.14, f + 2.16)
        b.box(Mm["wood"], u0, u1, wall - 0.06, wall - 0.05, f + 1.2, f + 2.1)
        for j in range(3):
            a = u0 + 0.12 + 0.5 * j
            b.box(Mm["paper"], a, a + 0.38, wall - 0.075, wall - 0.06, f + 1.36, f + 1.98)
            b.box(Mm["flag%d" % j], a + 0.04, a + 0.34, wall - 0.079, wall - 0.075, f + 1.68, f + 1.94)      # a bill of the fair: its picture, a lantern in it, and the lines under it
            b.tube(Mm["paper0"], (a + 0.19, wall - 0.079, f + 1.81), (a + 0.19, wall - 0.083, f + 1.81), 0.075, n=18)
            for q in range(4):
                b.box(Mm["wood"], a + 0.05, a + (0.33, 0.30, 0.33, 0.22)[q], wall - 0.079, wall - 0.075, f + 1.60 - 0.055 * q, f + 1.615 - 0.055 * q)
    for name in ("form1", "form2"):                                                    # the forms in rows before the committee's table
        at, size = of(name, math.pi / 2)
        F.plank_seat(at, *size, RAW)
    at, (wide, deep, high) = of("trestle")                                             # the bunting that is still to be hung, folded, an end of it over the edge
    F.table(at, wide, deep, high, RAW)
    red, ochre, blue = FLAGS
    for u, colours in ((-0.62, (blue, ochre, red)), (-0.16, (red, blue))):
        goods.cloth_pile(at.sub(u, 0.04, high), 0.36, 0.32, colours)
    F.hem(at.sub(0.52, -deep / 2 - 0.004, high + 0.006), 0.40, 0.34, red, "trim")
    goods.cloth_pile(at.sub(0.52, 0.02, high), 0.40, deep - 0.06, (red,))
    k = blocks["trestle"]                                                              # two lines of it along the hall under the tie beams, the second still being hung: its end comes down to the table
    lay = (k.x0 - cx + 0.5, k.y0 - y0 + 0.2, f + high)
    bunting = spec.HALL_UPPER["bunting"]
    inner, front = ([(u, v, f + w) for u, v, w in bunting[key]] for key in ("inner", "front"))
    for line, blown in ((inner, False), ([*front, lay], True)):
        for part, (p, q) in enumerate(zip(line, line[1:])):
            p, q = Vector(p), Vector(q)
            b.tube(Mm["rope"], p, q, 0.012, n=6)
            if blown and part == 0:
                continue                                                                   # its flags move in the wind: the generator's (parts/fair.py hall_bunting)
            n = max(1, round((q - p).length / bunting["step"]))
            for i in range(n):
                a, c = p.lerp(q, (i + 0.1) / n), p.lerp(q, (i + 0.8) / n)
                b.quad(Mm["flag%d" % (i % 3)], [a, c, 0.5 * (a + c) - Vector((0.0, 0.0, bunting["long"] if p.z == q.z else 0.3))])
    return furnish.round_names(pen)


def stair(b, Mm, h):
    """The outside stair from the upper hall's door up to the hall lane, in steps over the plan's wedge, between two cheek walls with a cap."""
    su, v0, v1 = h.stair
    z0, z1 = h.floor, plan.HALL_LANE_Z
    n = max(1, round((z1 - z0) / 0.17))
    run = (v1 - v0) / n
    for k in range(n):
        za = z0 + (z1 - z0) * (k + 1) / n
        b.box(Mm["step"], su - 1.0, su + 1.0, v0 + k * run, v1, z0 - 1.5, za - 0.04)
        b.box(Mm["step_nose"], su - 1.0, su + 1.0, v0 + k * run - 0.03, v0 + k * run + 0.25, za - 0.04, za)
    bm = b.bm(Mm["step_nose"])                                                   # the stone at its head: level with the last step on one side, on the other it lies on the lane,
    across = ((-1.3, 17.03), (-1.0, 17.08), (0.0, 17.25), (1.0, 17.375), (1.3, 17.39), (1.75, 17.39))        # which falls to the west (metres from its middle, its height there): bare rock lay between them, and beside the east wall
    sill, near, far, foot = ([bm.verts.new((su + u, v, h)) for u, h in row] for v, row in (
        (v1 - 0.01, [(u, z1 - 0.4) for u, _h in across]), (v1 - 0.01, [(u, z1 + 0.004) for u, _h in across]), (v1 + 0.42, across), (v1 + 0.42, [(u, h - 0.3) for u, h in across])))
    for k in range(len(across) - 1):
        bm.faces.new((sill[k], sill[k + 1], near[k + 1], near[k]))
        bm.faces.new((near[k], near[k + 1], far[k + 1], far[k]))
        bm.faces.new((far[k], far[k + 1], foot[k + 1], foot[k]))
    for s in (-1, 1):
        u = su + s * 1.15
        b.box(Mm["cheek"], u - 0.15, u + 0.15, v0 - 0.2, v1 + 0.2, z0 - 1.5, z1 + 1.0)
        b.box(Mm["cheek"], u - 0.2, u + 0.2, v0 - 0.25, v1 + 0.25, z1 + 1.0, z1 + 1.08)


def build():
    """The hall."""
    h = Hall()
    rng = random.Random(41)
    Mm = materials()
    body(Mm, h)
    free_end(Mm, h)
    b = kit.Builder(h.frame)
    arcade(b, Mm, h, rng)
    loggia(b, Mm, h)
    smooth = room(b, Mm, h)
    boarding(b, Mm, h)
    bl = next(q for q in HS.committee_furniture("A") if q.what == "crates")
    cx, y0 = spec.HALL["c"][0], spec.HALL["c"][1] - h.d / 2
    fair_store(b, Mm, h, (bl.x0 - cx, bl.x1 - cx, bl.y0 - y0, bl.y1 - y0, bl.z1 - h.floor))
    roof(b, Mm, h)
    stair(b, Mm, h)
    b.objects("hall_A", smooth=(*smooth, *stall_board(b, h), *measures(b, h)))
