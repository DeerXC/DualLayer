"""The art of the second street (DESIGN 7: the flat roofs walked as a street; planks in A, fallen roofs as ramps in B): the two houses whose roof terrace is
level with the lane behind, the three boat sheds whose roofs are one walk, and what the storm left of the corner house and of the second and third sheds.

The plan's solids stay the colliders (world.objects keeps them under the art), so whatever a body stands on or is stopped by is drawn where the plan has it:
a walked roof and its parapets to the centimetre (plan.ROOF_HOUSES, WALK_PARAPET), a ramp of rubble on the plan's slope with its stones a few centimetres
over it, a broken wall top never over the plan's (a dip shows a wall that is lower than its solid by no more than DIP). Every number of a solid comes from
plan.py; the numbers here are of what is only drawn.

Each building is built in its own frame (u along the row, v into the hill from its front, z over the sea): A and B are two objects in the same place, of
their own moments, which the exporter keeps apart (tools/art/export.py bakes each moment's occlusion without the other's).
"""
import math
import random

from mathutils import Matrix

from island import spec

import kit
import plan

PAD = plan.QUAY_Z
FOOT = 0.4                         # the foot of the walls, in the ground under the quay (the plan's ruins start their boxes there too)
DIP = 0.3                          # how far a broken wall top may fall under its solid
STORM = spec.ART["harbour"]["storm"]   # the storm's line over the quay, the harbour's (the same night, the same sea)

RUBBLE = (0.62, 0.58, 0.52)
RUBBLE_DARK = (0.48, 0.44, 0.40)
TIMBER = (0.40, 0.33, 0.26)
TERRACE = (0.74, 0.50, 0.38)       # the cotto tiles of a roof terrace
TILE = dict(size=0.3, joint=0.018, tone=0.62)   # UNITS: metres: a tile's side, the width of the joint between two, and the joint's tone of the tile's colour
SCREED = (0.70, 0.68, 0.64)        # the lime screed of a shed roof
TIDE_MARK = (0.50, 0.46, 0.38)     # the damp under the storm's line


def jitter(u, v, amp, seed=0.0):
    """A height between 0 and amp that is the same wherever (u, v) is the same: two grids that share a row join without a crack."""
    x = math.sin(u * 12.9898 + v * 78.233 + seed * 37.719) * 43758.5453
    return amp * (x - math.floor(x))


class Building:
    """One building of the quay row: its frame from x0, x1 (lots.QUAY_ROW) and the y of its front-centre (lots.quay_frame), square to the curve of the quay."""

    def __init__(self, name, tag, p, depth, wash, trim, seed):
        self.name, self.tag, self.wash, self.trim, self.seed = name, tag, wash, trim, seed
        self.w, self.d = p["x1"] - p["x0"], depth
        xm = (p["x0"] + p["x1"]) / 2
        self.angle = math.atan(-0.007 * (xm - 11.0))
        self.frame = Matrix.Translation((xm, p["front_y"], 0.0)) @ Matrix.Rotation(self.angle, 4, "Z")


class Walked(Building):
    """A house of two floors whose roof terrace is a way (plan.ROOF_HOUSES): `balcony` puts doors onto a balcony across its first floor."""

    def __init__(self, name, tag, wash, trim, seed, balcony=False, vine=None):
        p = plan.ROOF_HOUSES[tag]
        super().__init__(name, tag, p, plan.HOUSE_D, wash, trim, seed)
        self.roof, self.storeys = p["roof"], p["storeys"]
        self.balcony, self.vine = balcony, vine


# each with its wall and its one contrast of hue (DESIGN 6.12; the rule of look.HOUSES: across the wheel from the wall, about 0.2 under it in value)
WALKED = [Walked("corner", "corner", (0.86, 0.74, 0.56), (0.48, 0.58, 0.68), 61),
          Walked("sea_roof", "sea_roof", (0.70, 0.80, 0.74), (0.80, 0.60, 0.36), 67, balcony=True, vine=1.7)]
SHEDS = [Building("shed1", "shed1", plan.SHEDS["shed1"], plan.SHED_D, (0.80, 0.66, 0.48), (0.42, 0.52, 0.60), 71),
         Building("shed2", "shed2", plan.SHEDS["shed2"], plan.SHED_D, (0.66, 0.70, 0.66), (0.66, 0.42, 0.34), 73),
         Building("shed3", "shed3", plan.SHEDS["shed3"], plan.SHED_D, (0.84, 0.64, 0.56), (0.36, 0.54, 0.54), 79)]
MOMENT = {"corner": "A", "sea_roof": "AB", "shed1": "AB", "shed2": "A", "shed3": "A"}       # the fallen ones (spec.FALLEN_B) stand in A only


def materials(M, base):
    """The materials of the second street over the row's: rubble, timber, the terrace's tiles, the sheds' screed, the damp under the tide line."""
    return dict(M, rubble=kit.flat("rubble", RUBBLE), rubble_dark=kit.flat("rubble_dark", RUBBLE_DARK),
                timber=kit.flat("timber", TIMBER), terrace=kit.flat("terrace", TERRACE),
                terrace_joint=kit.flat("terrace_joint", tuple(c * TILE["tone"] for c in TERRACE)),
                terrace_screed=kit.flat("terrace_screed", SCREED), base_tide=kit.flat("base_tide", TIDE_MARK), base_colour=base)


def own(M, B):
    """The building's own over the street's materials (6.12): its wash, the tone of its trim a step lighter (painted as the wall: wash_), its one contrast
    of hue (the palette's role trim) and its base. One colour for both moments: a building of both is one object, and the palette fits B from it."""
    return dict(M, wash=kit.flat("wash_" + B.name, B.wash), tone=kit.flat("wash_tone_" + B.name, kit.lighter(B.wash)),
                trim=kit.flat("trim_" + B.name, B.trim), base=kit.flat("base_" + B.name, M["base_colour"]))


# ---------------------------------------------------------------------------------------------------- surfaces of rubble
def surface(b, mat, us, vs, height):
    """Quads over the grid us x vs, each corner at height(u, v), facing up."""
    z = [[height(u, v) for u in us] for v in vs]
    for j in range(len(vs) - 1):
        for i in range(len(us) - 1):
            b.quad(mat, [(us[i], vs[j], z[j][i]), (us[i + 1], vs[j], z[j][i + 1]), (us[i + 1], vs[j + 1], z[j + 1][i + 1]), (us[i], vs[j + 1], z[j + 1][i])])


def side(b, mat, pts, base, out):
    """The face from a line of points (u, v, z) down to `base`, facing `out` ('+u', '-u', '+v', '-v'); the points run along the edge in increasing u or v."""
    flip = out in ("-u", "+v")
    for (ua, va, za), (ub, vb, zb) in zip(pts, pts[1:]):
        quad = [(ua, va, base), (ub, vb, base), (ub, vb, zb), (ua, va, za)]
        b.quad(mat, quad[::-1] if flip else quad)


def steps(a, b, step):
    """Points from a to b no further apart than `step`, both ends kept."""
    n = max(1, math.ceil((b - a) / step))
    return [a + (b - a) * k / n for k in range(n + 1)]


def ramp_height(v0, v1, z0, z1):
    """The plan's ramp (blocks.Frame.ramp): z0 at v0 rising to z1 at v1, level past either end."""
    return lambda v: z0 + (z1 - z0) * min(max((v - v0) / (v1 - v0), 0.0), 1.0)


def stones(b, M, rng, n, us, vs, height, size=(0.18, 0.5)):
    """Loose stones lying on a surface, half sunk into it."""
    for _ in range(n):
        u, v = rng.uniform(*us), rng.uniform(*vs)
        s = [rng.uniform(*size) for _ in range(3)]
        s[2] *= 0.6
        m = Matrix.Translation((u, v, height(u, v) + s[2] * 0.15)) @ Matrix.Rotation(rng.uniform(0, math.pi), 4, "Z") @ Matrix.Rotation(rng.uniform(-0.3, 0.3), 4, "X")
        b.cube(M["rubble_dark"] if rng.random() < 0.4 else M["rubble"], m, s)


def timbers(b, M, rng, n, us, vs, height, thick=0.15, length=(1.4, 2.8)):
    """Beams thrown down on a surface, each end laid on it where it falls (held inside us and vs), so a beam follows the slope."""
    for _ in range(n):
        u, v = rng.uniform(*us), rng.uniform(*vs)
        turn, L = rng.uniform(0, math.pi), rng.uniform(*length)
        ends = []
        for s in (-0.5, 0.5):
            eu = min(max(u + math.cos(turn) * L * s, us[0]), us[1])
            ev = min(max(v + math.sin(turn) * L * s, vs[0]), vs[1])
            ends.append((eu, ev, height(eu, ev) + thick * 0.4))
        b.tube(M["timber"], ends[0], ends[1], thick * 0.7, n=4)


def broken_wall(b, M, u0, u1, v0, v1, top, rng, dip=DIP, step=0.45):
    """A wall standing to `top` with its head broken: pieces along its length each a little lower (never over top), the core of rubble showing on each."""
    along_u = (u1 - u0) >= (v1 - v0)
    a0, a1 = (u0, u1) if along_u else (v0, v1)
    cuts = steps(a0, a1, step)
    for a, c in zip(cuts, cuts[1:]):
        t = top - rng.uniform(0.0, dip)
        box = (a, c, v0, v1) if along_u else (u0, u1, a, c)
        b.box(M["wash"], box[0], box[1], box[2], box[3], FOOT, t - 0.06)
        b.box(M["rubble"], box[0] + 0.01, box[1] - 0.01, box[2] + 0.01, box[3] - 0.01, t - 0.06, t)


def storm_line(M, frame, name, spans, foot):
    """B: the storm's line on a front that stands in B, from `foot` (the top of its base) to the harbour's line over the quay (6.12), for each (u0, u1)
    of `spans`; an object of B of its own, so a building drawn once for both moments keeps it in B only."""
    b = kit.Builder(frame)
    for (u0, u1) in spans:
        b.box(M["base_tide"], u0, u1, -0.034, -0.03, foot, PAD + STORM)
    b.objects(name + "_storm", moment="B")


# ---------------------------------------------------------------------------------------------------- the houses of the walked roofs
def walked_house(M, H, reveal, frame_w, win_w):
    """A house whose roof is a way: two floors, an arch on the quay as deep as the plan's with its doors at the back, windows (or doors onto a balcony) on
    the first floor, a low cornice, and on the roof the plan's terrace: cotto tiles, a parapet on the front and the sides on the line of the walls, a round
    coping, none on the back (the lane). Its trim is of the wall's tone, its doors and shutters of its contrast of hue (6.12)."""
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
    cuts += kit.arch_cuts(0.0, 2 * r, spring, FOOT - 0.5, -0.5, A["depth"])
    moment = MOMENT[H.tag]
    kit.cut_block(H.name + "_body", M["wash"], H.frame, -w / 2, w / 2, 0.0, d, FOOT, top, cuts, moment=moment)
    b = kit.Builder(H.frame)
    for k, (x, z, ww, h, f) in enumerate(windows):
        kit.window(b, M, x, z, ww, h, reveal, frame_w, "shut" if (k + H.seed) % 4 == 3 else "open", rng, box=not H.balcony)
    if H.balcony:
        kit.balcony(b, M, -w / 2 + 0.35, w / 2 - 0.35, PAD + gh, rng=rng)
    dv = A["depth"]                                                                                      # the doors at the back of the arch, a fanlight over them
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
    b.box(M["stone"], -r - 0.05, r + 0.05, -0.2, dv, PAD - 0.05, PAD + 0.02)                           # a worn stone sill through the arch
    b.box(M["base"], -w / 2, w / 2, -0.03, 0.0, FOOT + 0.3, PAD + 0.9)
    z = PAD + gh - 0.12                                                                                  # one band, over the ground floor
    b.box(M["tone"], -w / 2, w / 2, -0.02, 0.0, z, z + 0.22)
    kit.cornice(b, dict(M, paint=M["tone"]), w + 0.02, top, steps=((0.05, 0.08), (0.10, 0.06)))
    z, k = PAD + 0.9, 0
    while z < top - 0.5:                                                                                 # quoins on the free east corner
        reach = 0.4 if k % 2 == 0 else 0.26
        b.box(M["tone"], w / 2 - reach, w / 2, -0.012, 0.0, z, z + 0.36)
        z += 0.4
        k += 1
    P = plan.WALK_PARAPET                                                                                # the plan's terrace: parapets on the edge's line
    t, ph = P["thick"], P["h"]
    for (u0, u1, v0, v1) in ((-w / 2 - t / 2, w / 2 + t / 2, -t / 2, t / 2), (-w / 2 - t / 2, -w / 2 + t / 2, 0.0, d), (w / 2 - t / 2, w / 2 + t / 2, 0.0, d)):
        b.box(M["wash"], u0, u1, v0, v1, top, top + ph)
    for a, c in (((-w / 2, 0.0), (w / 2, 0.0)), ((-w / 2, 0.0), (-w / 2, d)), ((w / 2, 0.0), (w / 2, d))):
        b.tube(M["tone"], (*a, top + ph), (*c, top + ph), P["coping"], n=8)
    for s in (-1, 1):
        b.sphere(M["tone"], (s * w / 2, 0.0, top + ph), P["coping"] * 1.02)
    b.box(M["terrace"], -w / 2 + t / 2, w / 2 - t / 2, t / 2, d, top, top + 0.012)
    j = TILE["joint"] / 2                                                                               # the joints of the tiles: one plain face read as a bare slab,
    for k in range(1, int((w - t) / TILE["size"])):                                                      # and the bench on it as a bench on a roof (the audit of sense)
        u = -w / 2 + t / 2 + k * TILE["size"]
        b.box(M["terrace_joint"], u - j, u + j, t / 2, d, top + 0.012, top + 0.014)
    for k in range(1, int((d - t / 2) / TILE["size"])):
        v = t / 2 + k * TILE["size"]
        b.box(M["terrace_joint"], -w / 2 + t / 2, w / 2 - t / 2, v - j, v + j, top + 0.012, top + 0.014)
    kit.downpipe(b, M, w / 2 - 0.22, top + 0.3, foot=PAD)
    kit.wall_lamp(b, M, -r - 0.45, PAD + 3.0)
    kit.potted(b, M, r + 0.4, -0.3, PAD, rng, 0.22)
    kit.potted(b, M, -r - 0.4, -0.3, PAD, rng, 0.18, None)
    if H.vine is not None:
        kit.bougainvillea(b, M, H.vine, 0.0, PAD, top - 0.4, rng, spread=0.8)
    b.objects(H.name, smooth=("leaf", "leaf_dark", "geranium", "bougainvillea"), moment=moment)
    if "B" in moment:
        storm_line(M, H.frame, H.name, ((-w / 2, -r), (r, w / 2)), PAD + 0.9)


def corner_ruin(M, H):
    """B: the corner house after the storm (ruins.corner_house_b). Its front and south half are a slope of rubble from the quay to the first floor; the
    west wall and the north of the east wall stand to the roof, broken at their heads; the back wall is the ledge to the lane, its top flat (it is walked);
    the storm's line is the harbour's, on the outer faces of the side walls (the sea never reached the first floor); beams and stones lie on the slope, a shutter and a piece of the parapet with its coping."""
    rng = random.Random(H.seed + 500)
    M = own(M, H)
    R, z1 = plan.RUINS["corner"], plan.CORNER["floor1"]
    t, w, d = R["wall"], H.w, H.d
    h = w / 2
    v0, v1 = R["ramp"]
    back = d - R["back"]
    on = ramp_height(v0, v1, PAD, z1)
    us = steps(-h + t, h - t, 0.45)
    vs = steps(v0, back, 0.45)
    height = lambda u, v: on(v) + jitter(u, v, 0.07 if v < v1 else 0.03, H.seed)
    b = kit.Builder(H.frame)
    surface(b, M["rubble"], us, vs, height)
    for edge, out in ((-h + t, "-u"), (h - t, "+u")):
        side(b, M["rubble"], [(edge, v, height(edge, v)) for v in vs], FOOT, out)
    side(b, M["rubble"], [(u, v0, height(u, v0)) for u in us], FOOT, "-v")
    for i in range(int((h - t) * 2 / 0.32)):                                                             # the floor's tiles where it held, broken at the edge
        for j in range(int((back - v1 - 0.3) / 0.32)):
            if rng.random() < 0.68 - 0.3 * (j == 0):
                u, v = -h + t + 0.05 + i * 0.32, v1 + 0.3 + j * 0.32
                b.box(M["terrace"], u, u + 0.3, v, v + 0.3, z1 + 0.02, z1 + 0.045)
    sv, sz = R["stump"]
    broken_wall(b, M, -h, -h + t, 0.0, d, z1 + R["side"], rng)
    broken_wall(b, M, h - t, h, 0.0, sv, sz, rng)
    broken_wall(b, M, h - t, h, sv, d, z1 + R["side"], rng)
    ledge = z1 + plan.CORNER["ledge"]
    b.box(M["wash"], -h, h, back, d, FOOT, ledge - 0.06)                                                 # the back wall: its head is walked, so level
    b.box(M["rubble"], -h, h, back, d, ledge - 0.06, ledge)
    for (u0, u1) in ((-h - 0.004, -h), (h, h + 0.004)):                                                 # the damp under the storm's line on the side walls
        b.box(M["base_tide"], u0, u1, 0.0, d, PAD + 0.9, PAD + STORM)
    for v in steps(0.6, v1 - 0.6, 0.6):                                                                  # the stubs of the fallen floor's joists, where a wall
        for edge, s in ((-h + t, 1), (h - t, -1)):                                                       # stands to hold them and the slope is under them
            if on(v) < z1 - 0.6 and (s > 0 or v > sv):
                b.box(M["timber"], min(edge, edge + s * 0.25), max(edge, edge + s * 0.25), v - 0.07, v + 0.07, z1 - 0.25, z1 - 0.07)
    stones(b, M, rng, 20, (-h + t + 0.2, h - t - 0.2), (v0 + 0.3, v1), height)
    timbers(b, M, rng, 6, (-h + t + 0.1, h - t - 0.1), (v0 + 0.5, v1), height, 0.16, (1.6, 3.0))
    v = v0 + 1.0                                                                                         # a piece of the parapet with its coping, at the foot of the slope
    m = Matrix.Translation((-0.4, v, height(-0.4, v) + 0.12)) @ Matrix.Rotation(0.5, 4, "Z") @ Matrix.Rotation(0.25, 4, "Y")
    b.cube(M["wash"], m, (1.0, 0.22, 0.45))
    b.cube(M["tone"], m @ Matrix.Translation((0.0, 0.0, 0.25)), (1.0, 0.2, 0.08))
    v = v0 + 3.4                                                                                         # a shutter, flat on the slope
    m = Matrix.Translation((0.5, v, height(0.5, v) + 0.06)) @ Matrix.Rotation(-0.7, 4, "Z") @ Matrix.Rotation(math.atan((z1 - PAD) / (v1 - v0)), 4, "X")
    b.cube(M["trim"], m, (0.45, 1.3, 0.04))
    b.objects(H.name + "_ruin", moment="B")


# ---------------------------------------------------------------------------------------------------- the boat sheds
def shed(M, S):
    """A boat shed in A (and the first in both): a wide arch of plank doors for the boats with a stone ring, a stone band along the edge of the roof
    flush with it (the roof is walked from shed to shed and has no parapet), the screed of the roof, spouts, a lamp, a mooring ring and a coil of rope.
    The doors and the board over them are its contrast of hue (6.12)."""
    rng = random.Random(S.seed)
    M = own(M, S)
    w, d, top = S.w, S.d, plan.SHEDROOF_Z
    aw = min(2.8, w - 2.0)
    r = aw / 2
    spring = PAD + 1.9
    moment = MOMENT[S.tag]
    kit.cut_block(S.name + "_body", M["wash"], S.frame, -w / 2, w / 2, 0.0, d, FOOT, top, kit.arch_cuts(0.0, aw, spring, FOOT - 0.5, -0.5, 0.35), moment=moment)
    b = kit.Builder(S.frame)
    kit.plank_doors(b, M, M["trim"], -r, r, 0.30, PAD, spring + r, rng)
    kit.arch_ring(b, dict(M, paint=M["stone"]), 0.0, aw, spring, rng, foot=PAD)
    b.box(M["stone"], -r - 0.1, r + 0.1, -0.22, 0.32, PAD - 0.05, PAD + 0.03)
    b.box(M["base"], -w / 2, w / 2, -0.03, 0.0, FOOT + 0.3, PAD + 0.7)
    b.box(M["stone"], -w / 2 - 0.04, w / 2 + 0.04, -0.05, 0.0, top - 0.2, top)                          # the band along the roof's edge, its top the roof's
    for s in (-1, 1):
        b.box(M["stone"], min(s * w / 2, s * (w / 2 + 0.04)), max(s * w / 2, s * (w / 2 + 0.04)), 0.0, d, top - 0.2, top)
    b.box(M["terrace_screed"], -w / 2, w / 2, 0.0, d, top, top + 0.01)
    for s in (-1, 1):
        u = s * (w / 2 - 0.55)
        b.tube(M["pot"], (u, 0.1, top - 0.12), (u, -0.45, top - 0.2), 0.06, n=6)
    b.box(M["trim"], -0.5, 0.5, -0.02, 0.0, spring + r + 0.25, spring + r + 0.6)                       # a board over the arch for the owner's name
    kit.wall_lamp(b, M, -r - 0.55, PAD + 3.0)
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
    b.objects(S.name, moment=moment)
    if "B" in moment:
        storm_line(M, S.frame, S.name, ((-w / 2, -r - 0.1), (r + 0.1, w / 2)), PAD + 0.7)


def middle_shed_ruin(M, S):
    """B: the second shed after the storm (ruins.middle_shed_b). Its east end stands to the roof, joists broken off at its west face and a slab of the
    roof hanging there; the rest is low walls round the heap of its roof: beams, slabs of screed and the planks of its doors."""
    rng = random.Random(S.seed + 500)
    M = own(M, S)
    R, fall, top = plan.RUINS["shed2"], plan.SHED2_FALL, plan.SHEDROOF_Z
    t, w, d = R["wall"], S.w, S.d
    h = w / 2
    b = kit.Builder(S.frame)
    b.box(M["wash"], fall, h, 0.0, d, FOOT, top)
    b.box(M["stone"], h, h + 0.04, 0.0, d, top - 0.2, top)
    b.box(M["stone"], fall, h + 0.04, -0.05, 0.0, top - 0.2, top)
    b.box(M["terrace_screed"], fall + 0.04, h, 0.0, d, top, top + 0.01)
    b.box(M["rubble"], fall - 0.01, fall, 0.1, d - 0.1, top - 0.25, top - 0.02)                         # the broken edge of the roof slab
    for v in steps(0.5, d - 0.5, 0.7):
        b.box(M["timber"], fall - rng.uniform(0.2, 0.6), fall, v - 0.07, v + 0.07, top - 0.42, top - 0.25)
    m = Matrix.Translation((fall - 0.35, d * 0.55, top - 0.75)) @ Matrix.Rotation(-1.1, 4, "Y")          # a slab of the roof hanging from the edge
    b.cube(M["terrace_screed"], m, (1.2, 1.6, 0.12))
    broken_wall(b, M, -h, fall, d - t, d, R["back"], rng)
    broken_wall(b, M, -h, -h + t, 0.0, d - t, R["west"], rng)
    broken_wall(b, M, -h + t, fall, 0.0, t, R["front"], rng)
    us, vs = steps(-h + t, fall, 0.45), steps(t, d - t, 0.45)
    height = lambda u, v: R["heap"] - 0.05 + jitter(u, v, 0.14, S.seed)
    surface(b, M["rubble"], us, vs, height)
    stones(b, M, rng, 10, (-h + t + 0.2, fall - 0.2), (t + 0.2, d - t - 0.2), height)
    timbers(b, M, rng, 5, (-h + t + 0.2, fall - 0.2), (t + 0.3, d - t - 0.3), height)
    for _ in range(3):
        u, v = rng.uniform(-h + 0.9, fall - 0.7), rng.uniform(1.0, d - 1.0)
        m = Matrix.Translation((u, v, height(u, v) + 0.1)) @ Matrix.Rotation(rng.uniform(0, math.pi), 4, "Z") @ Matrix.Rotation(rng.uniform(0.2, 0.5), 4, "X")
        b.cube(M["terrace_screed"], m, (rng.uniform(0.8, 1.4), rng.uniform(0.6, 1.1), 0.12))
    for k in range(4):                                                                                   # planks of the doors, thrown over the front wall
        u, v = -1.4 + k * 0.35 + rng.uniform(-0.1, 0.1), 0.9 + rng.uniform(-0.2, 0.3)
        m = Matrix.Translation((u, v, height(u, v) + 0.05)) @ Matrix.Rotation(rng.uniform(-0.5, 0.5) + 1.5, 4, "Z")
        b.cube(M["trim"], m, (rng.uniform(1.2, 2.2), 0.15, 0.04))
    b.box(M["base_tide"], h, h + 0.004, 0.0, d, PAD + 0.9, PAD + STORM)                                # the storm's line on the end that stands
    b.objects(S.name + "_ruin", moment="B")
    storm_line(M, S.frame, S.name + "_ruin", ((fall, h),), PAD + 0.9)


def east_shed_ruin(M, S):
    """B: the third shed after the storm (ruins.east_shed_b). Its roof came down into it as a slope of rubble along its east side, from the quay to the
    level of the roofs where its back stood (the way up to the second street in B); stumps of its walls; a door leaf at the foot of the slope."""
    rng = random.Random(S.seed + 500)
    M = own(M, S)
    R, r, top = plan.RUINS["shed3"], plan.EAST_SHED_RAMP, plan.SHEDROOF_Z
    t, w, d = R["wall"], S.w, S.d
    h = w / 2
    u0, u1 = h - (r["u1"] - r["u0"]) - t, h - t
    on = ramp_height(r["v0"], r["v1"], PAD, top)
    height = lambda u, v: on(v) + jitter(u, v, 0.07 if v < r["v1"] else 0.04, S.seed)
    b = kit.Builder(S.frame)
    us, vs = steps(u0, u1, 0.45), steps(r["v0"], r["v1"], 0.45)
    surface(b, M["rubble"], us, vs, height)
    side(b, M["rubble"], [(u0, v, height(u0, v)) for v in vs], FOOT, "-u")
    side(b, M["rubble"], [(u1, v, height(u1, v)) for v in vs], FOOT, "+u")
    side(b, M["rubble"], [(u, r["v0"], height(u, r["v0"])) for u in us], FOOT, "-v")
    west = steps(-h, u0, 0.45)[:-1] + [us[0]]                                                            # the level where the back stood: it shares the slope's
    lus, lvs = west[:-1] + us + [h], [vs[-1]] + steps(r["v1"], d, 0.45)[1:]                              # top row, point for point, so they join without a crack
    surface(b, M["rubble"], lus, lvs, height)
    side(b, M["rubble"], [(u, lvs[0], height(u, lvs[0])) for u in west], FOOT, "-v")
    b.box(M["wash"], -h, h, d - t, d, FOOT, top - 0.02)                                                  # the back and the two back corners still stand
    b.box(M["wash"], -h, -h + t, r["v1"], d, FOOT, top - 0.02)
    b.box(M["wash"], h - t, h, r["v1"], d, FOOT, top - 0.02)
    broken_wall(b, M, -h, -h + t, 0.0, R["west"][0], R["west"][1], rng)
    broken_wall(b, M, u0 - t, u0, 0.0, r["v1"] - R["inner"][0], R["inner"][1], rng)
    stones(b, M, rng, 16, (u0 + 0.2, u1 - 0.2), (r["v0"] + 0.3, r["v1"]), height)
    timbers(b, M, rng, 6, (u0 + 0.2, u1 - 0.2), (r["v0"] + 0.6, r["v1"]), height, 0.14)
    stones(b, M, rng, 8, (-h + t + 0.2, u0 - t - 0.2), (0.3, r["v1"] - 0.3), lambda u, v: PAD, (0.15, 0.35))
    m = Matrix.Translation((-1.3, -0.6, PAD + 0.03)) @ Matrix.Rotation(0.3, 4, "Z")                     # a leaf of its doors, flat on the quay
    b.cube(M["trim"], m, (1.3, 2.4, 0.05))
    b.objects(S.name + "_ruin", moment="B")


def battered(b, mat, edge, inward, height, foot=0.35, lean=0.4, rng_seed=7.0):
    """The core of a heap's face behind the pieces it is made of (packed): from `foot` inside the solid's edge on the quay up to the surface, `lean` to
    `lean` + 0.2 m inside it at the top (the same hash as the surface, so neighbouring faces agree). Seen only in the gaps between the pieces."""
    base, tops = [], []
    for (u, v) in edge:
        t = lean + jitter(u, v, 0.2, rng_seed)
        base.append((u + inward[0] * foot, v + inward[1] * foot))
        tops.append((u + inward[0] * t, v + inward[1] * t))
    for (pa, pb, ta, tb) in zip(base, base[1:], tops, tops[1:]):
        quad = [(pa[0], pa[1], PAD - 0.05), (pb[0], pb[1], PAD - 0.05), (tb[0], tb[1], height(*tb)), (ta[0], ta[1], height(*ta))]
        ccw = (pb[0] - pa[0]) * inward[1] - (pb[1] - pa[1]) * inward[0] > 0
        b.quad(mat, quad if ccw else quad[::-1])


def packed(b, M, rng, p, q, inward, height):
    """A face of the heap from p to q filled with what it is made of: courses of stone, slabs of wall, beam ends and planks from the quay up to the top, each
    piece turned and tipped a little and set 0.04 to 0.3 m back from the solid's edge, its corners never out of it, so the face reads as a pile, not a wall."""
    L = math.hypot(q[0] - p[0], q[1] - p[1])
    du, dv = (q[0] - p[0]) / L, (q[1] - p[1]) / L
    z = PAD - 0.02
    while True:
        band = rng.uniform(0.22, 0.48)
        s = rng.uniform(0.0, 0.3)
        while s < L - 0.1:
            n = min(rng.uniform(0.35, 1.1), L - s)
            t = s + n / 2
            u, v = p[0] + du * t, p[1] + dv * t
            top = min(z + band, height(u, v) - 0.06)
            if top - z > 0.08:
                turn, tip = rng.uniform(-0.09, 0.09), rng.uniform(-0.06, 0.06)
                depth = rng.uniform(0.25, 0.45)
                off = 0.04 + n / 2 * abs(math.sin(turn)) + (top - z) * abs(math.sin(tip)) + rng.uniform(0.0, 0.1)   # turned and tipped, still inside
                cu, cv = u + inward[0] * (off + depth / 2), v + inward[1] * (off + depth / 2)
                low = z < PAD + 0.9
                pick = rng.random()
                if pick < (0.55 if low else 0.25):
                    mat, size = M["rubble_dark"] if rng.random() < 0.5 else M["rubble"], (n * 0.9, depth, top - z)
                elif pick < 0.7:
                    mat, size = M["wash"], (n * 0.95, depth * 0.6, top - z)                              # a slab of the house's wall
                elif pick < 0.85:
                    mat, size = M["timber"], (min(n, 0.28), depth * 1.4, min(top - z, 0.24))             # a beam's end
                else:
                    mat, size = M["terrace"], (n * 0.9, depth, min(top - z, 0.12))                       # a stack of tiles
                m = Matrix.Translation((cu, cv, z + size[2] / 2)) @ Matrix.Rotation(math.atan2(dv, du) + turn, 4, "Z") @ Matrix.Rotation(tip, 4, "X")
                b.cube(mat, m, size)
            s += n + rng.uniform(0.0, 0.08)
        z += band
        if z > max(height(p[0] + du * t, p[1] + dv * t) for t in (0.0, L / 2, L)) - 0.1:
            break


def heap(M):
    """B: the heap across the quay (T1, q1.heap) drawn as what fell there: the corner house's front came down onto the wreck the sea threw against it. Over
    each row of the plan's solid (plan.HEAP_ROWS) a slope of rubble a little under its top, its faces steep; on the land side slabs of the house's sand
    wash, its front standing on edge at the end that faces the start with a window frame and a hanging shutter; roof tiles and beams over all of it; on the
    sea side the planks and ribs of a boat's hull and a mast laid along the top. Nothing stands more than a hand over the solid, nothing outside it."""
    rng = random.Random(613)
    M = own(M, WALKED[0])
    boat = kit.flat("heap_boat", (0.24, 0.40, 0.52))
    strake = kit.flat("heap_strake", (0.70, 0.28, 0.20))
    b = kit.Builder(Matrix.Identity(4))
    rows = plan.HEAP_ROWS
    tops = []
    for k, (a, c, y, h, zt) in enumerate(rows):
        y0, y1 = y - h / 2, y + h / 2
        us, vs = steps(a, c, 0.45), steps(y0, y1, 0.45)
        height = (lambda zt_: lambda u, v: zt_ - 0.13 + jitter(u, v, 0.1, 613.0))(zt)
        tops.append(height)
        surface(b, M["rubble"], us, vs, height)
        battered(b, M["rubble_dark"], [(a, v) for v in vs], (1.0, 0.0), height)
        recede = (0.2 + 0.04 * (k % 3)) * 2.8 + 0.05 if 3 <= k <= 6 else 0.4                           # behind the fallen front, where there is one
        battered(b, M["rubble_dark"], [(c, v) for v in vs], (-1.0, 0.0), height, lean=recede)
        battered(b, M["rubble_dark"], [(u, y0) for u in us], (0.0, 1.0), height)
        battered(b, M["rubble_dark"], [(u, y1) for u in us], (0.0, -1.0), height)
        packed(b, M, rng, (a, y0), (a, y1), (1.0, 0.0), height)                                          # what the faces are made of, piece on piece
        if not 3 <= k <= 6:
            packed(b, M, rng, (c, y0), (c, y1), (-1.0, 0.0), height)
        for (yy, n, other) in ((y0, (0.0, 1.0), rows[k - 1] if k else None), (y1, (0.0, -1.0), rows[k + 1] if k + 1 < len(rows) else None)):
            spans = [(a, c)] if other is None else [(a, min(c, other[0])), (max(a, other[1]), c)]    # the part of this end no neighbour row covers
            for (u0, u1) in spans:
                if u1 - u0 > 0.15:
                    packed(b, M, rng, (u0, yy), (u1, yy), n, height)
        inside = (a + 0.25, c - 0.25)
        stones(b, M, rng, 9, inside, (y0 + 0.1, y1 - 0.1), height)
        timbers(b, M, rng, 1 + k % 2, inside, (y0 + 0.1, y1 - 0.1), height, length=(1.2, 2.6))
        for _ in range(10):                                                                              # roof tiles, broken
            u, v = rng.uniform(*inside), rng.uniform(y0 + 0.1, y1 - 0.1)
            m = Matrix.Translation((u, v, height(u, v) + 0.02)) @ Matrix.Rotation(rng.uniform(0, math.pi), 4, "Z") @ Matrix.Rotation(rng.uniform(-0.4, 0.4), 4, "X")
            b.cube(M["terrace"], m, (rng.uniform(0.18, 0.3), rng.uniform(0.12, 0.2), 0.03))
        if k >= 4:                                                                                       # slabs of the house's walls, half buried
            for _ in range(2):
                L = min(rng.uniform(1.0, 1.9), c - a - 0.6)
                u, v = rng.uniform(a + L / 2 + 0.2, c - L / 2 - 0.2), y
                m = Matrix.Translation((u, v, height(u, v) - 0.04)) @ Matrix.Rotation(rng.uniform(-0.5, 0.5), 4, "Z") @ Matrix.Rotation(rng.uniform(-0.25, 0.25), 4, "Y")
                b.cube(M["wash"], m, (L, h * 0.8, 0.2))
    front = {4: "window", 5: "shutter", 6: "window"}                                                       # the house's front, broken in pieces fallen against
    for k in range(3, 7):                                                                                # the end that faces the start, one at each row's end
        a, c, y, h, zt = rows[k]
        lean = 0.2 + 0.04 * (k % 3)
        tall = (zt - 0.2 - PAD) / math.cos(lean)
        slab = Matrix.Translation((c - 0.02, y, PAD - 0.02)) @ Matrix.Rotation(-lean, 4, "Y")            # its outer foot on the solid's edge, its head leaning in
        b.cube(M["wash"], slab @ Matrix.Translation((-0.11, 0.0, tall / 2)), (0.22, h - 0.08, tall))
        b.cube(M["base"], slab @ Matrix.Translation((-0.1, 0.0, 0.45)), (0.22, h - 0.07, 0.9))
        w = slab @ Matrix.Translation((0.01, 0.0, 1.7))
        if front.get(k) == "window":                                                                     # a window of it, frame and glass
            for (dy, dz, sy, sz) in ((0.0, 0.55, 0.62, 0.07), (0.0, -0.55, 0.62, 0.07), (0.28, 0.0, 0.07, 1.15), (-0.28, 0.0, 0.07, 1.15)):
                b.cube(M["tone"], w @ Matrix.Translation((0.0, dy, dz)), (0.05, sy, sz))
            b.cube(M["glass"], w, (0.02, 0.5, 1.04))
        elif front.get(k) == "shutter":                                                                  # a shutter left on one hinge
            b.cube(M["trim"], w @ Matrix.Translation((0.04, 0.1, -0.2)) @ Matrix.Rotation(0.35, 4, "X"), (0.04, 0.42, 1.1))
    for k in range(3):                                                                                   # the sea end: a boat's hull side, its planks and ribs
        a, c, y, h, zt = rows[k]
        for j in range(3):
            v = y - h / 2 + 0.15 + j * 0.28
            u0, u1 = a + 0.4 + 0.3 * k, c - 0.5
            b.tube(strake if j == 0 else boat, (u0, v, tops[k](u0, v) + 0.06), (u1, v, tops[k](u1, v) + 0.06), 0.07, n=4)
        for u in steps(a + 0.8, c - 0.8, 0.9):
            v = y - h / 2 + 0.1
            b.tube(M["timber"], (u, v, tops[k](u, v)), (u, v + h * 0.6, zt + 0.08), 0.05, n=4)
    (a1, c1, y1_, _h, _z), (a6, c6, y6, _h6, _z6) = rows[1], rows[6]                                      # a mast laid along the top
    p0, p1 = (a1 + 0.6, y1_), (c6 - 0.8, y6)
    b.tube(M["timber"], (*p0, tops[1](*p0) + 0.1), (*p1, tops[6](*p1) + 0.1), 0.13, n=6)
    b.objects("heap", smooth=(), moment="B")


def build(M, base, reveal, frame_w, win_w):
    """Every piece of the second street, A and B."""
    M = materials(M, base)
    for H in WALKED:
        walked_house(M, H, reveal, frame_w, win_w)
    for S in SHEDS:
        shed(M, S)
    corner_ruin(M, WALKED[0])
    middle_shed_ruin(M, SHEDS[1])
    east_shed_ruin(M, SHEDS[2])
    heap(M)
