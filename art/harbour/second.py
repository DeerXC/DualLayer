"""The art of the second street (DESIGN 7: the flat roofs walked as a street): the two houses whose roof terrace is level with the lane behind and the
three boat sheds whose roofs are one walk.

The plan's solids stay the colliders (world.objects keeps them under the art), so whatever a body stands on or is stopped by is drawn where the plan has it:
a walked roof and its parapets to the centimetre (plan.ROOF_HOUSES, WALK_PARAPET), a shed's roof at plan.SHEDROOF_Z. Every number of a solid comes from
plan.py; the numbers here are of what is only drawn.

Each building is built in its own frame (u along the row, v into the hill from its front, z over the sea) and is one object.
"""
import math
import random

from mathutils import Matrix

from island import spec

import kit
import plan
import planhouse
import trades

PAD = plan.QUAY_Z
FOOT = 0.4                         # the foot of the walls, in the ground under the quay

TIMBER = (0.40, 0.33, 0.26)
TERRACE = (0.74, 0.50, 0.38)       # the cotto tiles of a roof terrace
TILE = dict(size=0.3, joint=0.018, tone=0.62)   # UNITS: metres: a tile's side, the width of the joint between two, and the joint's tone of the tile's colour
SCREED = (0.70, 0.68, 0.64)        # the lime screed of a shed roof


class Building:
    """One building of the quay row: its frame from x0, x1 (lots.QUAY_ROW) and the y of its front-centre (lots.quay_frame), square to the curve of the quay."""

    def __init__(self, name, tag, p, depth, seed):
        self.name, self.tag, self.seed = name, tag, seed
        self.wash, _roof, self.trim, self.shutters = planhouse.quay_look(tag)      # its colours (spec.QUAY_LOOK, DESIGN 6.12); its roof is walked
        self.w, self.d = p["x1"] - p["x0"], depth
        xm = (p["x0"] + p["x1"]) / 2
        self.angle = math.atan(-0.007 * (xm - 11.0))
        self.frame = Matrix.Translation((xm, p["front_y"], 0.0)) @ Matrix.Rotation(self.angle, 4, "Z")


class Walked(Building):
    """A house of two floors whose roof terrace is a way (plan.ROOF_HOUSES): `balcony` puts doors onto a balcony across its first floor, `vine` a bougainvillea over its
    parapet there."""

    def __init__(self, name, tag, seed, balcony=False, vine=None):
        p = plan.ROOF_HOUSES[tag]
        super().__init__(name, tag, p, plan.HOUSE_D, seed)
        self.roof, self.storeys = p["roof"], p["storeys"]
        self.balcony, self.vine = balcony, vine


WALKED = [Walked("corner", "corner", 61), Walked("sea_roof", "sea_roof", 67, balcony=True, vine=0.7)]
SHEDS = [Building("shed1", "shed1", plan.SHEDS["shed1"], plan.SHED_D, 71), Building("shed2", "shed2", plan.SHEDS["shed2"], plan.SHED_D, 73),
         Building("shed3", "shed3", plan.SHEDS["shed3"], plan.SHED_D, 79)]


def materials(M):
    """The materials of the second street over the row's: timber (the office's and the hut's), the terrace's tiles, the sheds' screed."""
    return dict(M, timber=kit.flat("timber", TIMBER), terrace=kit.flat("terrace", TERRACE),
                terrace_joint=kit.flat("terrace_joint", tuple(c * TILE["tone"] for c in TERRACE)),
                terrace_screed=kit.flat("terrace_screed", SCREED))


def own(M, B):
    """The building's own over the street's materials (6.12): its wash, the tone of its trim a step lighter (painted as the wall: wash_), its one contrast
    of hue (the palette's role trim) and the mouldings of the plain houses (planhouse.mouldings)."""
    low = kit.flat("wash_low_" + B.name, B.wash)      # the parapets of the roof: baked without their neighbours (tools/art/export.py), so without the lane and the arch house at their ends. The dark
    low["alone"] = True                               # band that the game paints where the map darkens toward a foot (paintwork.hlsli PaintSide) is for a high wall: on 0.7 m it was a blot
    return dict(M, wash=kit.flat("wash_" + B.name, B.wash), low=low, tone=kit.flat("wash_tone_" + B.name, kit.lighter(B.wash)),
                trim=kit.flat("trim_" + B.name, B.trim), **planhouse.mouldings(B.name, B.wash))


# ---------------------------------------------------------------------------------------------------- the houses of the walked roofs
def walked_house(M, H, reveal, win_w):
    """A house whose roof is a way: two floors, an arch on the quay as deep as the plan's with its doors at the back, windows (or doors onto a balcony) on
    the first floor, a low cornice, and on the roof the plan's terrace: cotto tiles, a parapet on the front and the sides on the line of the walls under a flat
    coping of the light stone, none on the back (the lane). Its trim is of the wall's tone, its doors and shutters of its contrast of hue (6.12)."""
    rng = random.Random(H.seed)
    M = own(M, H)
    w, d, top = H.w, H.d, H.roof
    gh = (top - PAD) / H.storeys
    A = plan.DOOR_ARCH
    r = min(A["width"], w - A["margin"]) / 2
    spring = PAD + gh - A["head"] - r
    bays = max(1, round(w / 2.3))
    windows = []
    for f in range(1, H.storeys):
        floor = PAD + f * gh
        for k in range(bays):
            x = w * (k + 0.5) / bays - w / 2 + rng.uniform(-0.02, 0.02)
            windows.append((x, floor + 0.05, win_w, 2.15, f) if H.balcony else (x, floor + 0.85, win_w, 1.45, f))
    cuts = [(Matrix.Translation((x, (reveal - 0.5) / 2, z + h / 2)) @ Matrix.Diagonal((ww, reveal + 0.5, h, 1)), 0.0) for (x, z, ww, h, _f) in windows]
    trade = H.tag in spec.TRADES
    cuts += trades.cuts(H.tag, PAD) if trade else kit.arch_cuts(0.0, 2 * r, spring, FOOT - 0.5, -0.5, A["depth"])
    kit.cut_block(H.name + "_body", M["wash"], H.frame, -w / 2, w / 2, 0.0, d, FOOT, top, cuts)
    b = kit.Builder(H.frame)
    for k, (x, z, ww, h, f) in enumerate(windows):
        planhouse.window(b, M, x, z, ww, h, ("shut" if (k + H.seed) % 4 == 3 else "open") if H.shutters else None, rng, box=not H.balcony)
    if H.balcony:
        kit.balcony(b, M, -w / 2 + 0.35, w / 2 - 0.35, PAD + gh)
    dv = A["depth"]
    if trade:
        trades.line(b, H.tag, PAD)
    else:                                                                                               # the doors at the back of the arch, a fanlight over them
        b.box(M["trim"], -r, r, dv - 0.06, dv, PAD - 0.02, spring)
        for s in (-1, 1):
            for z0, z1 in ((PAD + 0.15, PAD + 0.95), (PAD + 1.1, spring - 0.12)):
                b.box(M["trim"], min(s * 0.08, s * (r - 0.1)), max(s * 0.08, s * (r - 0.1)), dv - 0.09, dv - 0.06, z0, z1)
        b.box(M["glass"], -r, r, dv - 0.05, dv - 0.02, spring, spring + r)
        for k in range(7):
            a = math.pi * k / 6
            b.tube(M["iron"], (0.0, dv - 0.08, spring), (r * 0.95 * math.cos(a), dv - 0.08, spring + r * 0.95 * math.sin(a)), 0.012, n=4)
        b.box(M["tone"], -r, r, dv - 0.1, dv - 0.05, spring - 0.06, spring)
    kit.arch_ring(b, dict(M, paint=M["tone"]), 0.0, 2 * r, spring, rng, foot=PAD + 0.9)
    if H.tag == "corner":                                                                               # the joiner
        kit.hanging_sign(b, M, r + 0.45, kit.LAMP_Z - 0.3, "chair")
    b.box(M["stone"], -r - 0.05, r + 0.05, -0.2, dv, PAD - 0.05, PAD + 0.02)                           # a worn stone sill through the arch
    PL = spec.PLAIN
    B, C, Q = PL["base"], PL["course"], PL["quoin"]
    kit.base_course(b, M["base"], -w / 2, w / 2, B["out"], FOOT + 0.3, PAD + B["h"], [(-r, r, PAD - 0.05, spring + r)])
    for f in range(1, H.storeys):                                                                        # a string course at each floor
        z = PAD + f * gh
        b.box(M["course"], -w / 2, w / 2, -C["out"], 0.0, z - C["h"] / 2, z + C["h"] / 2)
    kit.cornice(b, dict(M, paint=M["cornice"]), w + 0.02, top, steps=PL["cornice"][:2])
    z, k = PAD + B["h"] + Q["gap"], 0
    while z + Q["h"] < top - 0.3:                                                                        # quoins on the free east corner, long and short in turn
        reach = Q["long"] if k % 2 == 0 else Q["short"]
        b.box(M["quoin"], w / 2 - reach, w / 2, -Q["out"], 0.0, z, z + Q["h"])
        z += Q["h"] + Q["gap"]
        k += 1
    P = plan.WALK_PARAPET                                                                                # the plan's terrace: parapets on the edge's line
    t, ph = P["thick"], P["h"]
    for (u0, u1, v0, v1) in ((-w / 2 - t / 2, w / 2 + t / 2, -t / 2, t / 2), (-w / 2 - t / 2, -w / 2 + t / 2, 0.0, d), (w / 2 - t / 2, w / 2 + t / 2, 0.0, d)):
        b.box(M["low"], u0, u1, v0, v1, top, top + ph)
    c, past = P["coping"], d + 0.03                                                                     # flat slabs as on the walls of the lane; they end past the wall: with both ends
    for (u0, u1, v0, v1) in ((-w / 2 - c, w / 2 + c, -c, c), (-w / 2 - c, -w / 2 + c, c, past), (w / 2 - c, w / 2 + c, c, past)):      # in one plane the two colours shimmered
        b.box(M["stone"], u0, u1, v0, v1, top + ph, top + ph + c)
    b.box(M["terrace"], -w / 2 + t / 2, w / 2 - t / 2, t / 2, d, top, top + 0.012)
    j = TILE["joint"] / 2                                                                               # the joints of the tiles: one plain face read as a bare slab,
    for k in range(1, int((w - t) / TILE["size"])):                                                      # and the bench on it as a bench on a roof (the audit of sense)
        u = -w / 2 + t / 2 + k * TILE["size"]
        b.box(M["terrace_joint"], u - j, u + j, t / 2, d, top + 0.012, top + 0.014)
    for k in range(1, int((d - t / 2) / TILE["size"])):
        v = t / 2 + k * TILE["size"]
        b.box(M["terrace_joint"], -w / 2 + t / 2, w / 2 - t / 2, v - j, v + j, top + 0.012, top + 0.014)
    kit.downpipe(b, M, w / 2 - 0.22, top + 0.3, foot=PAD)
    kit.wall_lamp(b, M, -r - 0.45, kit.LAMP_Z)
    kit.potted(b, M, r + 0.4, -0.3, PAD, 0.22)
    kit.potted(b, M, -r - 0.4, -0.3, PAD, 0.18, "shrub")
    if H.vine is not None:
        b.plant("crest", H.vine, -t / 2 - 0.02, top + ph + P["coping"])                          # over the parapet, above the doors of the balcony
    b.objects(H.name)


# ---------------------------------------------------------------------------------------------------- the boat sheds
SIGNS = dict(shed1="lantern", shed3="anchor")      # the lanterns of the fair; the ship's chandler by the crane


def shed(M, S):
    """A boat shed: a wide arch of plank doors for the boats with a stone ring, a stone band along the edge of the roof
    flush with it (the roof is walked from shed to shed and has no parapet), the screed of the roof, spouts, a lamp, a mooring ring and a coil of rope.
    The doors and the board over them are its contrast of hue (6.12)."""
    rng = random.Random(S.seed)
    M = own(M, S)
    w, d, top = S.w, S.d, plan.SHEDROOF_Z
    aw = min(2.8, w - 2.0)
    r = aw / 2
    spring = PAD + 1.9
    kit.cut_block(S.name + "_body", M["wash"], S.frame, -w / 2, w / 2, 0.0, d, FOOT, top, trades.cuts(S.tag, PAD) if S.tag in spec.TRADES else kit.arch_cuts(0.0, aw, spring, FOOT - 0.5, -0.5, 0.35))
    b = kit.Builder(S.frame)
    if S.tag in spec.TRADES:
        trades.line(b, S.tag, PAD)
    else:
        kit.plank_doors(b, M, M["trim"], -r, r, 0.30, PAD, spring + r, rng)
    kit.arch_ring(b, dict(M, paint=M["stone"]), 0.0, aw, spring, rng, foot=PAD)
    b.box(M["stone"], -r - 0.1, r + 0.1, -0.22, 0.32, PAD - 0.05, PAD + 0.03)
    kit.base_course(b, M["base"], -w / 2, w / 2, spec.PLAIN["base"]["out"], FOOT + 0.3, PAD + spec.PLAIN["base"]["h"], [(-r, r, PAD - 0.05, spring + r)])
    b.box(M["stone"], -w / 2 - 0.04, w / 2 + 0.04, -0.05, 0.0, top - 0.2, top)                          # the band along the roof's edge, its top the roof's
    for s in (-1, 1):
        b.box(M["stone"], min(s * w / 2, s * (w / 2 + 0.04)), max(s * w / 2, s * (w / 2 + 0.04)), 0.0, d, top - 0.2, top)
    b.box(M["terrace_screed"], -w / 2, w / 2, 0.0, d, top, top + 0.01)
    for s in (-1, 1):
        u = s * (w / 2 - 0.55)
        b.tube(M["pot"], (u, 0.1, top - 0.12), (u, -0.45, top - 0.2), 0.06, n=6)
    b.box(M["trim"], -0.5, 0.5, -0.02, 0.0, spring + r + 0.25, spring + r + 0.6)                       # a board over the arch for the owner's name
    kit.wall_lamp(b, M, -r - 0.55, kit.LAMP_Z)
    if S.name in SIGNS:
        kit.hanging_sign(b, M, r + 0.6, kit.LAMP_Z - 0.3, SIGNS[S.name])
    cu, cz = r + 0.45, PAD + 0.95                                                                        # an iron ring to moor to, beside the doors
    pts = [(cu + 0.11 * math.cos(2 * math.pi * k / 10), -0.05, cz + 0.11 * math.sin(2 * math.pi * k / 10)) for k in range(11)]
    for a, c in zip(pts, pts[1:]):
        b.tube(M["iron"], a, c, 0.015, n=4)
    cu, cz = -r - 0.7, PAD + 1.5                                                                         # a coil of rope on a peg
    pts = [(cu + 0.22 * math.cos(2 * math.pi * k / 12), -0.08, cz + 0.28 * math.sin(2 * math.pi * k / 12)) for k in range(13)]
    for ring in range(3):
        for a, c in zip(pts, pts[1:]):
            b.tube(M["rope"], (a[0], a[1] - 0.04 * ring, a[2]), (c[0], c[1] - 0.04 * ring, c[2]), 0.03, n=5)
    for _ in range(3):                                                                                   # where the plaster has fallen, the stone under it
        u, z = rng.uniform(-w / 2 + 0.3, w / 2 - 0.8), rng.uniform(PAD + 0.8, top - 1.0)
        if abs(u) > r + 0.3 or z > spring + r + 0.7:
            b.box(M["stone"], u, u + rng.uniform(0.25, 0.5), -0.01, 0.0, z, z + rng.uniform(0.15, 0.3))
    b.objects(S.name)


def build(M, reveal, win_w):
    """Every piece of the second street."""
    M = materials(M)
    for H in WALKED:
        walked_house(M, H, reveal, win_w)
    for S in SHEDS:
        shed(M, S)
