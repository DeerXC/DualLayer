"""The market hall (DESIGN 7.8, 7.12, 8.10), the landmark of the market, made on the solids of the plan (landmarks.market_hall, which the game keeps as the
collider): a tall arcade on the square whose arch leads into a short passage that is a dead end, over it the upper hall with its loggia on the square,
its door on an outside stair from the hall lane, a gable roof and the clock turret. Every measure is spec's (HALL, HALL_UPPER, SQUARE_Z) or plan.py's.

The frame: u along the front from the middle of the hall (x - HALL c x), v into the hall from the face of its front (y - its front's y), z metres over
the sea. B: the wash and the trim faded (kit.faded), the tall windows shut or bare, the passage door grey, the fanlight's glass gone; what stands under
the roof (the tie beams, the clock) is still there.
"""
import math
import random

from mathutils import Matrix, Vector

import kit
import plan
from island import spec
from island.solids import hall as HS

WASH = (0.90, 0.75, 0.54)          # a warm ochre lime, the market's largest wall
TRIM = (0.40, 0.52, 0.54)          # a grey teal across from it (6.12), about 0.2 under it in value: the doors and the shutters
DIAL = (0.94, 0.90, 0.78)          # the clock's face (the generator's)
REVEAL, FRAME = 0.22, 0.08
WIN = (0.8, 2.8, 3.4)              # the tall windows of the arcade's piers: width, height, sill over the square (the generator's glass)
WIN_U = (4.0, 5.6)                 # their middles each side of the arch
CUPBOARD = (0.44, 0.32, 0.22)      # the committee's furniture: a dark walnut, under the wall's value; B faded under the roof, still sound
FLOOR = ((0.86, 0.70, 0.51), (0.80, 0.64, 0.46), (0.91, 0.76, 0.57))   # the boards of the upper floor: a warm wood in three tones, against the cool light that comes in over the sea
DADO = 0.98                        # the painted boarding round the hall's walls: its height over the floor
PLANK = (0.62, 0.50, 0.36)         # raw boards: the trestle, the bench's seat, the shelves
PAPER = (0.90, 0.86, 0.74)         # the notices of the fair and the ledgers' pages
LANTERNS = ((0.95, 0.89, 0.74), (0.80, 0.24, 0.20), (0.92, 0.70, 0.24), (0.22, 0.42, 0.58))   # the paper of the fair's lanterns (island/parts/goods.py)
FLAGS = ((0.78, 0.22, 0.20), (0.86, 0.66, 0.24), (0.30, 0.46, 0.68))   # the bunting: red, ochre, blue (the fair's, the one place they are bright)
LEDGERS = ((0.46, 0.26, 0.22), (0.30, 0.36, 0.30), (0.50, 0.42, 0.30))  # the spines of the ledgers
LAMP_PAPER = (1.0, 0.82, 0.48)     # a lantern's paper with the light in it (island/parts/goods.py)
LIT_WEST = -2.0                    # the fair's lanterns west of this u burn: a warm end of the hall round the committee's supper, the rest still to be lit
DROPPING = (0.86, 0.85, 0.80)      # B: what the pigeons in the rafters left


def materials(moment):
    def of(colour):
        return colour if moment == "A" else kit.faded(colour)
    key = "hall_" + moment
    return dict(paint=kit.flat("paint", kit.PAINT), casing=kit.flat("casing", kit.PAINT), glass=kit.flat("glass", kit.GLASS),
                stone=kit.flat("stone", kit.STONE), iron=kit.flat("iron", kit.IRON), iron_grey=kit.flat("iron_grey", kit.IRON_GREY),
                pot=kit.flat("pot", kit.POT),
                step=kit.flat("step", kit.STEP), step_nose=kit.flat("step_nose", kit.STEP_NOSE),
                wash=kit.flat("wash_" + key, of(WASH)), tone=kit.flat("wash_tone_" + key, kit.lighter(of(WASH))),
                trim=kit.flat("trim_" + key, of(TRIM)), door=kit.flat("door_" + key, of(TRIM)), base=kit.flat("base_" + key, of(kit.BASE)),
                beam=kit.flat("timber_hall_beam", (0.30, 0.24, 0.18)), dial=kit.flat("paint_dial_" + key, of(DIAL)),
                roof=kit.flat("tile_" + key, kit.TERRACOTTA[moment]), roof_under=kit.flat("roof_under_market", kit.ROOF_UNDER, both=True),
                ridge=kit.flat("tile_market_ridge", kit.TERRACOTTA_RIDGE), slate=kit.flat("roof_slate_hall", (0.42, 0.44, 0.47)),
                wood=kit.flat("boards_hall_" + moment, CUPBOARD if moment == "A" else kit.faded(CUPBOARD)),
                plank=kit.flat("timber_hall_" + moment, PLANK if moment == "A" else kit.faded(PLANK)),
                panel=kit.flat("timber_hall_panel", (0.56, 0.42, 0.28)),
                paper=kit.flat("cloth_hall_paper_" + moment, PAPER if moment == "A" else kit.faded(PAPER)),
                rope=kit.flat("rope_hall", kit.ROPE), dropping=kit.flat("paint_hall_dropping", DROPPING),
                gap=kit.flat("timber_hall_gap", (0.52, 0.39, 0.27)), lamp_paper=kit.flat("lamp_glass_paper", LAMP_PAPER, both=True), dado=kit.flat("trim_hall_dado_" + moment, of((0.44, 0.60, 0.60))), rail=kit.flat("trim_hall_rail_" + moment, of((0.62, 0.74, 0.72))),
                night=kit.flat("trim_hall_night", (0.17, 0.26, 0.44), both=True), sea=kit.flat("trim_hall_sea", (0.32, 0.54, 0.68), both=True),
                **{"floor%d" % k: kit.flat("boards_hall_floor%d" % k, c) for k, c in enumerate(FLOOR)},
                **{"paper%d" % k: kit.flat("trim_hall_lantern%d" % k, c, both=True) for k, c in enumerate(LANTERNS)},
                **{"flag%d" % k: kit.flat("trim_hall_flag%d_%s" % (k, moment), c if moment == "A" else kit.faded(c), both=True) for k, c in enumerate(FLAGS)},
                **{"ledger%d" % k: kit.flat("cloth_hall_ledger%d_%s" % (k, moment), c if moment == "A" else kit.faded(c)) for k, c in enumerate(LEDGERS)})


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


def free_end(Mm, h, moment):
    """The east end of the hall over the stall stair (spec.PLAIN["free_ends"]): it looks on the stair and has no window, since the upper hall's stack of forms stands against it."""
    b = kit.Builder(h.frame @ Matrix.Translation((h.w / 2, h.d / 2, h.sq)) @ Matrix.Rotation(math.pi / 2, 4, "Z"))
    wash = WASH if moment == "A" else kit.faded(WASH)
    M = dict(Mm, course=Mm["tone"], sill=Mm["stone"], **kit.end_materials("hall_" + moment, wash))
    kit.free_end(b, M, -h.d / 2, h.d / 2, spec.PLAIN["free_ends"]["hall"], random.Random(17))
    b.objects("hall_end_" + moment, moment=moment)


def body(Mm, h, moment):
    """The arcade's storey as one block to the upper floor: the passage cut through to the door at its back, a round head over the arch (a recess, the
    lintel's solid is behind it) and the tall windows."""
    r = h.aw / 2
    cuts = [(Matrix.Translation((0.0, (h.d - 0.4 - 0.5) / 2, (h.z0 + h.sq + h.ah) / 2)) @ Matrix.Diagonal((h.aw, h.d - 0.4 + 0.5, h.sq + h.ah - h.z0, 1)), 0.0)]
    cuts += kit.arch_cuts(0.0, h.aw, h.sq + h.ah, h.sq, -0.5, 0.3)
    ww, wh, sill = WIN
    for s in (-1, 1):
        for u in WIN_U:
            cuts.append((Matrix.Translation((s * u, (REVEAL - 0.5) / 2, h.sq + sill + wh / 2)) @ Matrix.Diagonal((ww, REVEAL + 0.5, wh, 1)), 0.0))
    kit.cut_block("hall_body_" + moment, Mm["wash"], h.frame, -h.w / 2, h.w / 2, 0.0, h.d, h.z0, h.floor, cuts, moment=moment)


def arcade(b, Mm, h, moment, rng):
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
    if moment == "A":                                                     # the fanlight: glass behind iron bars fanning from the middle
        pts = kit.arch_points(0.0, spring, r)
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
            state = ("open" if k % 3 else "shut") if moment == "A" else ("shut" if k % 2 else None)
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


def loggia(b, Mm, h, moment):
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
    painted cloth of the night and the moon on the east end wall, coils of rope and garlands on pegs."""
    f, wall = h.floor, h.d - 0.4
    under = h.top - spec.TIE
    k = 0
    for x in HS.column_xs():
        for v in (1.35, 2.75, 4.25):
            if (k * 7) % 5 != 3:                                         # a few of the hooks are bare
                u = x - spec.HALL["c"][0]                                 # those over the committee's table, at the west end, are lit
                lantern(b, Mm, u, v, under, (0.17, 0.2, 0.15)[k % 3], "lamp_paper" if u < LIT_WEST else "paper%d" % ((k * 3 + k // 4) % 4))
            k += 1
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
    for j, u in enumerate((3.5, 4.1, 4.7, 5.3)):                         # pegs on the back wall: rope, a garland of flags, rope
        z = f + 1.95
        b.tube(Mm["wood"], (u, wall, z), (u, wall - 0.12, z + 0.02), 0.02, n=6)
        r = 0.2 if j % 2 == 0 else 0.13
        for ring in range(3):
            pts = [(u + (r - 0.025 * ring) * math.sin(2 * math.pi * q / 14), wall - 0.05 - 0.02 * ring, z - 1.35 * r + 1.35 * (r - 0.025 * ring) * math.cos(2 * math.pi * q / 14)) for q in range(15)]
            for p, q in zip(pts, pts[1:]):
                b.tube(Mm["rope"], p, q, 0.018, n=5)
        for q in range(7 if j % 2 else 0):
            s = 0.045 * (q - 3)
            b.quad(Mm["flag%d" % (q % 3)], [(u + s - 0.07, wall - 0.09 - 0.008 * q, z - 0.05 * (q % 2)), (u + s + 0.07, wall - 0.09 - 0.008 * q, z - 0.05 * (q % 2)), (u + 1.8 * s, wall - 0.09 - 0.008 * q, z - 0.5 - 0.06 * (q % 3))])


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


def room(b, Mm, h, moment, rng):
    """The fair committee's upper hall (finds: its table and supper in A, the pigeons in the rafters of B): the cupboard of the ledgers, the trestle of
    the fair's bunting with a coil of rope beside it, the bench along the back wall and the notices of the fair over it, each on its block of
    island/solids/hall.py. B, twelve years under the roof: the cupboard and the bench kept and grey, the cupboard's doors hanging and ledgers fallen;
    the trestle gone with the fair, a rag of bunting where it stood; the pigeons' droppings under their tie beam."""
    f = h.floor
    blocks = {bl.what: bl for bl in HS.committee_furniture(moment)}
    cx, y0 = spec.HALL["c"][0], spec.HALL["c"][1] - h.d / 2

    def local(bl):
        return bl.x0 - cx, bl.x1 - cx, bl.y0 - y0, bl.y1 - y0, bl.z1 - f
    u0, u1, v0, v1, top = local(blocks["cupboard"])                                    # the cupboard: a carcass, shelves of ledgers, two doors
    b.box(Mm["wood"], u0, u1, v0 + 0.06, v1, f, f + top)
    b.box(Mm["wood"], u0 - 0.04, u1 + 0.04, v0, v1 + 0.0, f + top - 0.08, f + top)
    b.box(Mm["wood"], u0 + 0.05, u1 - 0.05, v0 + 0.0, v0 + 0.06, f, f + 0.12)        # its plinth
    for k, z in enumerate((0.45, 0.95, 1.45)):
        b.box(Mm["plank"], u0 + 0.06, u1 - 0.06, v0 + 0.01, v0 + 0.06, f + z - 0.03, f + z)
        n = 9 if moment == "A" else 5
        uu = u0 + 0.1
        for j in range(n):                                                             # the ledgers standing on it, spines out
            wdt = rng.uniform(0.05, 0.09)
            hgt = rng.uniform(0.28, 0.4)
            lean = moment == "B" and j == n - 1
            b.box(Mm["ledger%d" % ((j + k) % 3)], uu, uu + (hgt if lean else wdt), v0 + 0.02, v0 + 0.08 + 0.1, f + z, f + z + (wdt if lean else hgt))
            uu += wdt + 0.01
    w = 0.5 * (u1 - u0) - 0.03
    for s, turn in ((-1, 100 if moment == "A" else 120), (1, 0 if moment == "A" else 160)):   # the doors: A the left one open; B both, one sagging
        hu = u0 + 0.02 if s < 0 else u1 - 0.02
        a = math.radians(turn)
        du, dv = (math.cos(a), -math.sin(a)) if s < 0 else (-math.cos(a), -math.sin(a))
        sag = 0.12 if (moment == "B" and s > 0) else 0.0
        p, q = (hu, v0 - 0.01), (hu + du * w, v0 - 0.01 + dv * w)
        b.quad(Mm["wood"], [(p[0], p[1], f + 0.14), (q[0], q[1], f + 0.14 - sag), (q[0], q[1], f + top - 0.1 - sag), (p[0], p[1], f + top - 0.1)])
        b.quad(Mm["wood"], [(p[0], p[1], f + top - 0.1), (q[0], q[1], f + top - 0.1 - sag), (q[0], q[1], f + 0.14 - sag), (p[0], p[1], f + 0.14)])
        for z_a, z_c in ((0.24, 0.92), (1.04, top - 0.2)):                             # its two raised panels, on both faces
            lo, hi = (hu + du * 0.09, v0 - 0.01 + dv * 0.09), (hu + du * (w - 0.09), v0 - 0.01 + dv * (w - 0.09))
            for out in (-0.012, 0.012):
                ou, ov = -dv * out, du * out
                face = [(lo[0] + ou, lo[1] + ov, f + z_a - sag), (hi[0] + ou, hi[1] + ov, f + z_a - sag), (hi[0] + ou, hi[1] + ov, f + z_c - sag), (lo[0] + ou, lo[1] + ov, f + z_c - sag)]
                b.quad(Mm["panel"], face if (out > 0) == (s > 0) else face[::-1])
    for j in range(3):                                                                 # rolled bills of the fair and a box on its top
        b.tube(Mm["paper%d" % j], (u0 + 0.12, v0 + 0.16 + 0.13 * j, f + top + 0.05), (u0 + 0.85, v0 + 0.12 + 0.13 * j, f + top + 0.05), 0.05, n=8)
    b.box(Mm["ledger0"], u1 - 0.46, u1 - 0.06, v0 + 0.08, v1 - 0.06, f + top, f + top + 0.2)
    if moment == "B":                                                                  # two ledgers fallen out on the floor, open
        for j, (lu, lv) in enumerate(((u0 + 0.15, v0 - 0.55), (u0 + 0.75, v0 - 0.4))):
            b.box(Mm["ledger%d" % j], lu, lu + 0.5, lv, lv + 0.36, f + 0.01, f + 0.04)
            b.box(Mm["paper"], lu + 0.02, lu + 0.48, lv + 0.02, lv + 0.34, f + 0.04, f + 0.05)
    u0, u1, v0, v1, top = local(blocks["bench"])                                       # the bench along the back wall
    b.box(Mm["plank"], u0, u1, v0, v1, f + top - 0.05, f + top)
    for pu in (u0 + 0.1, u1 - 0.16):
        if moment == "B" and pu > u0 + 0.5:
            b.box(Mm["plank"], pu - 0.1, pu + 0.5, v0 - 0.3, v0 - 0.24, f, f + 0.06)    # a leg come off, lying by it
            b.box(Mm["plank"], pu, pu + 0.06, v0 + 0.05, v1 - 0.05, f + top - 0.25, f + top - 0.05)
            continue
        b.box(Mm["plank"], pu, pu + 0.06, v0 + 0.05, v1 - 0.05, f, f + top - 0.05)
    nu0, nu1 = u0 + 0.2, u1 - 0.2                                                      # the notice board of the fair over it
    wall = h.d - 0.4
    b.box(Mm["plank"], nu0 - 0.06, nu1 + 0.06, wall - 0.05, wall, f + 1.14, f + 2.16)        # its frame, and the board inside it
    b.box(Mm["wood"], nu0, nu1, wall - 0.06, wall - 0.05, f + 1.2, f + 2.1)
    for j in range(3 if moment == "A" else 2):                                           # the notices, B the two left half fallen
        pu = nu0 + 0.15 + j * 0.6
        hgt = 0.6 if moment == "A" else 0.32
        b.box(Mm["paper"], pu, pu + 0.42, wall - 0.075, wall - 0.06, f + 2.0 - hgt, f + 2.0)
    u0, u1, v0, v1, top = local(blocks["press"])                                       # the press on the west end wall: a plinth, the body, a cornice, two doors
    b.box(Mm["wood"], u0, u1 + 0.03, v0 - 0.03, v1 + 0.03, f, f + 0.12)
    b.box(Mm["wood"], u0, u1, v0, v1, f + 0.12, f + top - 0.08)
    b.box(Mm["wood"], u0, u1 + 0.05, v0 - 0.05, v1 + 0.05, f + top - 0.08, f + top)
    vm = 0.5 * (v0 + v1)
    for (a, c) in ((v0 + 0.06, vm - 0.015), (vm + 0.015, v1 - 0.06)):
        b.box(Mm["plank"], u1, u1 + 0.02, a, c, f + 0.2, f + top - 0.16)
        for z_a, z_c in ((0.3, 1.0), (1.12, top - 0.26)):
            b.box(Mm["panel"], u1 + 0.02, u1 + 0.032, a + 0.09, c - 0.09, f + z_a, f + z_c)
        b.sphere(Mm["iron"], (u1 + 0.04, vm + (0.07 if a > vm else -0.07), f + 1.06), 0.022)
    for name in ("form1", "form2"):                                                    # the forms in rows before the committee's table: a board on two ends
        u0, u1, v0, v1, top = local(blocks[name])
        b.box(Mm["plank"], u0, u1, v0, v1, f + top - 0.05, f + top)
        for pv in (v0 + 0.15, v1 - 0.21):
            b.box(Mm["plank"], u0 + 0.04, u1 - 0.04, pv, pv + 0.06, f, f + top - 0.05)
    u0, u1, v0, v1, top = local(blocks["stack"])                                       # the spare forms stacked on the east end wall, three high
    for k in range(3):
        z = f + (top / 3) * k
        b.box(Mm["plank"], u0 + 0.05 * (k % 2), u1, v0 + 0.1 * k, v1 - 0.06 * k, z + top / 3 - 0.05, z + top / 3)
        for pv in (v0 + 0.1 * k + 0.15, v1 - 0.06 * k - 0.21):
            b.box(Mm["plank"], u0 + 0.08, u1 - 0.04, pv, pv + 0.06, z, z + top / 3 - 0.05)
    if moment == "A":                                                                  # A: the fair's bunting strung along the hall under the tie beams
        for (sv, sz) in ((1.9, 2.85), (3.9, 2.95)):
            b.tube(Mm["rope"], (-6.4, sv, f + sz), (6.4, sv, f + sz), 0.012, n=4)
            for k in range(25):
                fu = -6.1 + 0.5 * k
                b.quad(Mm["flag%d" % (k % 3)], [(fu, sv, f + sz), (fu + 0.34, sv, f + sz), (fu + 0.17, sv, f + sz - 0.4)])
    if "trestle" in blocks:                                                            # A: the trestle of the bunting, folded flags on it
        u0, u1, v0, v1, top = local(blocks["trestle"])
        b.box(Mm["plank"], u0, u1, v0, v1, f + top - 0.04, f + top)
        for pu in (u0 + 0.2, u1 - 0.2):
            for sv in (-1, 1):
                b.tube(Mm["plank"], (pu, 0.5 * (v0 + v1), f + top - 0.04), (pu, 0.5 * (v0 + v1) + sv * 0.32, f), 0.03, n=4)
        for j in range(3):                                                                # three stacks of flags folded on the board, the ends of each stack's string over its edge
            su, sv, z = u0 + 0.38 + 0.62 * j, 0.5 * (v0 + v1), f + top
            for q in range((4, 6, 3)[j]):
                du, dv = rng.uniform(-0.02, 0.02), rng.uniform(-0.02, 0.02)
                b.box(Mm["flag%d" % ((j + q) % 3)], su - 0.2 + du, su + 0.2 + du, sv - 0.17 + dv, sv + 0.17 + dv, z + 0.035 * q, z + 0.035 * (q + 1) - 0.004)
            for q in range(0 if j == 1 else 3):
                a = su - 0.18 + 0.13 * q
                b.quad(Mm["flag%d" % ((j + q + 1) % 3)], [(a, v0 - 0.012, z - 0.02), (a + 0.12, v0 - 0.012, z - 0.02), (a + 0.06, v0 - 0.016, z - 0.24 - 0.03 * (q % 2))])
        kit.drape(b, Mm["flag1"], (u0 + 0.75, v0, f + top + 0.02), (u0 + 1.25, v0, f + top + 0.02), (0.0, -1.0), 0.5, rng, folds=1.5, cols=5,
                  rows=3, depth=0.05)
        cu, cv = u1 + 0.45, 0.5 * (v0 + v1)                                            # a coil of rope on the floor beside it
        for ring in range(4):
            pts = [(cu + (0.3 - 0.03 * ring) * math.cos(2 * math.pi * k / 12), cv + (0.3 - 0.03 * ring) * math.sin(2 * math.pi * k / 12), f + 0.03 + 0.05 * ring)
                   for k in range(13)]
            for a, c in zip(pts, pts[1:]):
                b.tube(Mm["rope"], a, c, 0.03, n=5)
    else:                                                                              # B: a rag of the bunting where the trestle stood
        tu0, tu1, tv0, tv1, _ = spec.HALL_UPPER["furniture"]["trestle"]
        kit.pile(b, Mm["flag1"], tu0 + 0.9, 0.5 * (tv0 + tv1), f + 0.01, 0.45, 0.3, 0.12, rng, n=4)
        pu = HS.column_xs()[0] - cx                                                    # under the first tie beam, what the pigeons on it left
        for _ in range(7):
            du, dv = rng.uniform(-0.3, 0.3), rng.uniform(2.0, h.d - 1.6)
            r = rng.uniform(0.06, 0.12)
            b.box(Mm["dropping"], pu + du - r, pu + du + r, dv - r, dv + r, f + 0.01, f + 0.016)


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
    for s in (-1, 1):
        u = su + s * 1.15
        b.box(Mm["stone"], u - 0.15, u + 0.15, v0 - 0.2, v1 + 0.2, z0 - 1.5, z1 + 1.0)
        b.box(Mm["tone"], u - 0.2, u + 0.2, v0 - 0.25, v1 + 0.25, z1 + 1.0, z1 + 1.08)


def build():
    """The hall in both moments."""
    h = Hall()
    for moment in ("A", "B"):
        rng = random.Random(41)
        Mm = materials(moment)
        body(Mm, h, moment)
        free_end(Mm, h, moment)
        b = kit.Builder(h.frame)
        arcade(b, Mm, h, moment, rng)
        loggia(b, Mm, h, moment)
        room(b, Mm, h, moment, rng)
        boarding(b, Mm, h)
        bl = next(q for q in HS.committee_furniture(moment) if q.what == "crates")
        cx, y0 = spec.HALL["c"][0], spec.HALL["c"][1] - h.d / 2
        fair_store(b, Mm, h, (bl.x0 - cx, bl.x1 - cx, bl.y0 - y0, bl.y1 - y0, bl.z1 - h.floor))
        roof(b, Mm, h)
        stair(b, Mm, h)
        b.objects("hall_" + moment, moment=moment)
