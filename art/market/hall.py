"""The market hall (DESIGN 7.8, 7.12, 8.3), the landmark of the market, made on the solids of the plan (landmarks.market_hall, which the game keeps as the
collider): a tall arcade on the square whose arch leads into a short passage that is a dead end, over it the upper hall with its loggia on the square,
its door on an outside stair from the hall lane, a gable roof and the clock turret. Every measure is spec's (HALL, HALL_UPPER, SQUARE_Z) or plan.py's.

The frame: u along the front from the middle of the hall (x - HALL c x), v into the hall from the face of its front (y - its front's y), z metres over
the sea. B: the wash and the trim faded (kit.faded), the tall windows shut or bare, the passage door grey, the fanlight's glass gone; what stands under
the roof (the tie beams, the clock) is still there (DESIGN 3.9, Keeping).
"""
import math
import random

from mathutils import Matrix, Vector

import kit
import office
import plan
from island import spec
from island.solids import hall as HS

WASH = (0.90, 0.75, 0.54)          # a warm ochre lime, the market's largest wall
TRIM = (0.40, 0.52, 0.54)          # a grey teal across from it (6.12), about 0.2 under it in value: the doors and the shutters
DIAL = (0.94, 0.90, 0.78)          # the clock's face (the generator's)
REVEAL, FRAME = 0.22, 0.08
WIN = (0.8, 2.8, 3.4)              # the tall windows of the arcade's piers: width, height, sill over the square (the generator's glass)
WIN_U = (4.0, 5.6)                 # their middles each side of the arch
CUPBOARD = (0.44, 0.32, 0.22)      # the committee's furniture: a dark walnut, under the wall's value; B faded under the roof, still sound (DESIGN 3.9)
PLANK = (0.62, 0.50, 0.36)         # raw boards: the trestle, the bench's seat, the shelves
PAPER = (0.90, 0.86, 0.74)         # the notices of the fair and the ledgers' pages
FLAGS = ((0.78, 0.22, 0.20), (0.86, 0.66, 0.24), (0.30, 0.46, 0.68))   # the bunting: red, ochre, blue (the fair's, the one place they are bright)
LEDGERS = ((0.46, 0.26, 0.22), (0.30, 0.36, 0.30), (0.50, 0.42, 0.30))  # the spines of the ledgers
DROPPING = (0.86, 0.85, 0.80)      # B: what the pigeons in the rafters left


def materials(moment):
    def of(colour):
        return colour if moment == "A" else kit.faded(colour)
    key = "hall_" + moment
    return dict(paint=kit.flat("paint", kit.PAINT), casing=kit.flat("casing", kit.PAINT), glass=kit.flat("glass", kit.GLASS),
                stone=kit.flat("stone", kit.STONE), iron=kit.flat("iron", kit.IRON), iron_grey=kit.flat("iron_grey", kit.IRON_GREY),
                pot=kit.flat("pot", kit.POT), leaf=kit.flat("leaf", kit.LEAF), geranium=kit.flat("geranium", kit.GERANIUM),
                step=kit.flat("step", kit.STEP), step_nose=kit.flat("step_nose", kit.STEP_NOSE),
                wash=kit.flat("wash_" + key, of(WASH)), tone=kit.flat("wash_tone_" + key, kit.lighter(of(WASH))),
                trim=kit.flat("trim_" + key, of(TRIM)), door=kit.flat("door_" + key, of(TRIM)), base=kit.flat("base_" + key, of(kit.BASE)),
                beam=kit.flat("timber_hall_beam", (0.30, 0.24, 0.18)), dial=kit.flat("paint_dial_" + key, of(DIAL)),
                roof=kit.flat("tile_" + key, office.ROOF[moment]), roof_under=kit.flat("roof_under_market", office.ROOF_UNDER, both=True),
                ridge=kit.flat("tile_market_ridge", office.RIDGE), slate=kit.flat("roof_slate_hall", (0.42, 0.44, 0.47)),
                wood=kit.flat("boards_hall_" + moment, CUPBOARD if moment == "A" else kit.faded(CUPBOARD)),
                plank=kit.flat("timber_hall_" + moment, PLANK if moment == "A" else kit.faded(PLANK)),
                paper=kit.flat("cloth_hall_paper_" + moment, PAPER if moment == "A" else kit.faded(PAPER)),
                rope=kit.flat("rope_hall", kit.ROPE), dropping=kit.flat("paint_hall_dropping", DROPPING),
                **{"flag%d" % k: kit.flat("cloth_hall_flag%d_%s" % (k, moment), c if moment == "A" else kit.faded(c), both=True) for k, c in enumerate(FLAGS)},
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
    b.box(Mm["base"], -h.w / 2, h.w / 2, -0.04, 0.0, h.z0, h.sq + 0.6)
    for s in (-1, 1):
        b.box(Mm["stone"], s * (r + 0.1) - 0.35, s * (r + 0.1) + 0.35, -0.3, 0.1, h.sq, spring)
        for k in range(int(h.ah / 0.5)):                                 # the pilaster's courses, a hair proud of each other
            z = h.sq + 0.5 * k
            b.box(Mm["stone"], s * (r + 0.1) - 0.37, s * (r + 0.1) + 0.37, -0.32, -0.3, z + 0.03, z + 0.47)
    kit.arch_ring(b, dict(Mm, paint=Mm["stone"]), 0.0, h.aw, spring, rng, foot=spring)
    if moment == "A":                                                     # the fanlight: glass behind iron bars fanning from the middle
        pts = kit.arch_points(0.0, spring, r)
        for (ua, za), (ub, zb) in zip(pts, pts[1:]):
            b.quad(Mm["glass"], [(0.0, 0.28, spring), (ub, 0.28, zb), (ua, 0.28, za)])
    for k in range(7):
        a = math.pi * k / 6
        b.tube(Mm["iron"], (0.0, 0.25, spring), (r * math.cos(a), 0.25, spring + r * math.sin(a)), 0.02, n=5)
    b.box(Mm["iron"], -r, r, 0.22, 0.28, spring - 0.03, spring + 0.03)
    kit.plank_doors(b, Mm, Mm["door"], -r, r, h.d - 0.45, h.sq, h.sq + h.ah, random.Random(7))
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
    """The upper hall, open on the square: its side walls and its back wall with the door to the outside stair (the plan's solids), the parapet (a ledge of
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
    b.box(Mm["step"], -w2 + 0.4, w2 - 0.4, 0.3, d - 0.4, f - 0.02, f + 0.01)                  # the floor
    kit.cornice(b, dict(Mm, paint=Mm["tone"]), h.w + 0.04, top + 0.12, steps=((0.08, 0.10), (0.16, 0.08)))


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
        for j in range(3):                                                                # three heaps of flags folded on the board, one hanging over
            kit.pile(b, Mm["flag%d" % j], u0 + 0.38 + 0.62 * j, 0.5 * (v0 + v1), f + top, 0.28, 0.3, 0.16, rng, n=4)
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
        pu = HS.column_xs()[0] - cx                                                    # under the pigeons' beam (finds 'hall pigeons'), what they left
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
        b = kit.Builder(h.frame)
        arcade(b, Mm, h, moment, rng)
        loggia(b, Mm, h, moment)
        room(b, Mm, h, moment, rng)
        roof(b, Mm, h)
        stair(b, Mm, h)
        b.objects("hall_" + moment, moment=moment)
