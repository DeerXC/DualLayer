"""The ground of the market made by hand (DESIGN 7.13, 6.12): the paving of the market square and the dry-stone terraces of the orchard, laid over the
generator's ground, which stays the collider and the drawn base. Every measure is the plan's (land.PAVED, spec.SQUARE_Z, spec.ORCHARD).

The paving lies a hair over the square's floor (PAVE_LIFT: the body stands at the floor, its feet 1.5 cm in the stone, which does not show), large slabs
in courses along the square with joints of mortar between them, a border of long dark slabs with a gutter inside it, and a band of paler stone from the
sea stair to the hall's arch: the axis the player arrives on. Without the border the floor ran evenly to every wall and read as unfinished. The orchard's terraces are the plan's solids (roofs.orchard, kept as the collider) with faces of dry stone, courses of uneven
stones a little proud of each other, and a top of earth.

B (twelve years on): the stone greyer and darker in the rain, slabs gone (the mortar bed shows) and some tilted; the terraces' earth gone
to rough grass, a few stones of their faces fallen to the foot. No mesh of the ground takes the occlusion map (kit.MAPPED): the town's map is full.
"""
import math
import random

from mathutils import Matrix

import kit
import plan
from island import land, palette, spec

PAVE_LIFT = 0.015                  # the top of a slab over the square's floor: the lip at its edge no taller than a joint
SLAB = (0.9, 0.6, 0.05)            # a slab: along the square, across it, its thickness
JOINT = 0.025                      # the gap of mortar between two slabs
PAVING = ((0.69, 0.66, 0.60), (0.62, 0.59, 0.54), (0.75, 0.71, 0.63))      # the tones of the slabs: a warm grey limestone
AXIS = (0.80, 0.755, 0.655)          # the paler band from the sea stair to the arch
AXIS_W = 1.8                       # its width
BORDER = ((0.47, 0.47, 0.47), (0.43, 0.43, 0.44))      # the course of long slabs round the square, open where the pale band goes through it: a dark grey, since
                                                       # a brown one read as a strip of bare sand
BORDER_SLAB = (1.35, 0.45)         # one of them: along the side, across it
GUTTER = 0.09                      # the open line between the border and the field, where the rain runs
BED = (0.27, 0.26, 0.26)           # what shows in it and in the joints of the border: a bed a hair over the drawn ground (BED_LIFT), whose sand colour stood there before
BED_LIFT = 0.005
MORTAR = (0.44, 0.41, 0.37)
DRY = ((0.66, 0.62, 0.55), (0.58, 0.55, 0.50), (0.72, 0.67, 0.58), (0.52, 0.49, 0.45))   # the stones of a dry wall
GRASS = tuple(int(palette.GROUND["grass"][k:k + 2], 16) / 255 for k in (1, 3, 5))
COURSE = 0.28                      # the height of a course of dry stone
FACE_DEPTH = 1.9                   # how far down a terrace's face is built in stones (the rest is in the ground)


def greyer(colour):
    """Stone after twelve winters in the rain (B): toward a cool grey, darker."""
    return tuple(0.8 * (0.6 * c + 0.4 * g) for c, g in zip(colour, (0.55, 0.56, 0.57)))


def materials(moment):
    def of(colour):
        return colour if moment == "A" else greyer(colour)
    M = {"mortar": kit.flat("stone_mortar_" + moment, of(MORTAR)), "axis": kit.flat("stone_axis_" + moment, of(AXIS)),
         "border0": kit.flat("stone_border0_" + moment, of(BORDER[0])), "border1": kit.flat("stone_border1_" + moment, of(BORDER[1])),
         "bed": kit.flat("stone_bed_" + moment, of(BED)),
         "grass": kit.flat("stone_orchard_top_" + moment, GRASS)}
    for k, c in enumerate(PAVING):
        M["pave%d" % k] = kit.flat("stone_pave%d_%s" % (k, moment), of(c))
    for k, c in enumerate(DRY):
        M["dry%d" % k] = kit.flat("stone_dry%d_%s" % (k, moment), of(c))
    return M


def square(moment):
    """The paving of the market square in one moment, over land.PAVED square, short of the first tread of the sea stair (plan.PAVED_CUT): a slab over it
    lay 8 cm above the tread, and a foot there was seen sunk in the stone."""
    x0, y0, x1, y1 = land.PAVED["square"]
    cut0, cut1, cut_y = plan.PAVED_CUT
    hall_x = spec.HALL["c"][0]
    z = spec.SQUARE_Z + PAVE_LIFT
    M = materials(moment)
    b = kit.Builder(Matrix())
    rng = random.Random(83)
    for xa, xb, ya in ((x0, cut0, y0), (cut0, cut1, cut_y), (cut1, x1, y0)):
        b.box(M["mortar"], xa, xb, ya, y1, z - SLAB[2] - 0.01, z - SLAB[2] + 0.005)

    def slab(mat, xa, xb, ya, yb):
        top = z + rng.uniform(-0.004, 0.004)
        b.box(mat, xa + JOINT / 2, xb - JOINT / 2, ya + JOINT / 2, yb - JOINT / 2, top - SLAB[2], top)

    ax0, ax1 = hall_x - AXIS_W / 2, hall_x + AXIS_W / 2
    long, deep = BORDER_SLAB
    inner = cut_y + deep                                                                         # the south side steps back before the sea stair; its inner line is one
    south = [(xa, xb, ya, inner) for xa, xb, ya in ((x0, cut0, y0), (cut0, ax0, cut_y), (ax1, cut1, cut_y), (cut1, x1, y0))]
    for xa, xb, ya, yb in south + [(x0, ax0, y1 - deep, y1), (ax1, x1, y1 - deep, y1)]:          # the border: south and north, then the ends
        b.box(M["bed"], xa, xb, ya - (GUTTER if yb == y1 else 0.0), yb + (0.0 if yb == y1 else GUTTER), z - SLAB[2], spec.SQUARE_Z + BED_LIFT)
        n = max(1, round((xb - xa) / long))
        for k in range(n):
            slab(M["border%d" % rng.randrange(2)], xa + (xb - xa) * k / n, xa + (xb - xa) * (k + 1) / n, ya, yb)
    for xa in (x0, x1 - deep):
        gut = GUTTER if xa == x0 else -GUTTER
        b.box(M["bed"], min(xa, xa + gut), max(xa + deep, xa + deep + gut), y0, y1, z - SLAB[2], spec.SQUARE_Z + BED_LIFT)
        n = round((y1 - deep - inner) / long)
        step = (y1 - deep - inner) / n
        for k in range(n):
            slab(M["border%d" % rng.randrange(2)], xa, xa + deep, inner + k * step, inner + (k + 1) * step)
    rows = round((y1 - cut_y) / SLAB[1])
    for r in range(rows):                                                                        # the axis, two slabs wide, through the border
        for xa in (ax0, hall_x):
            slab(M["axis"], xa, xa + AXIS_W / 2, cut_y + (y1 - cut_y) * r / rows, cut_y + (y1 - cut_y) * (r + 1) / rows)
    fy0, fy1 = inner + GUTTER, y1 - deep - GUTTER
    rows = round((fy1 - fy0) / SLAB[1])
    sx, sy = SLAB[0], (fy1 - fy0) / rows
    for fx0, fx1 in ((x0 + deep + GUTTER, ax0), (ax1, x1 - deep - GUTTER)):                      # the field on both sides of it
        for r in range(rows):
            x = fx0 - (r % 2) * sx / 2                                                           # a running bond
            while x < fx1 - 1e-3:
                xa, xb = max(x, fx0), min(x + sx, fx1)
                x += sx
                if xb - xa < 0.15 or (moment == "B" and rng.random() < 0.07):                    # in B a slab gone: the mortar bed shows
                    continue
                ya, yb = fy0 + r * sy, fy0 + (r + 1) * sy
                mat = M["pave%d" % rng.randrange(len(PAVING))]
                if moment == "B" and rng.random() < 0.06:                                        # a slab lifted on one edge
                    c = Matrix.Translation((0.5 * (xa + xb), 0.5 * (ya + yb), z - SLAB[2] / 2 + 0.03)) @ Matrix.Rotation(rng.uniform(-0.06, 0.06), 4, "X")
                    b.cube(mat, c, (xb - xa - JOINT, yb - ya - JOINT, SLAB[2]))
                    continue
                slab(mat, xa, xb, ya, yb)
    b.objects("square_" + moment, moment=moment)


def dry_face(b, M, rng, frame_pts, length, z_top, moment):
    """A face of dry stone from z_top down FACE_DEPTH, along `length` from a corner: courses of stones of uneven length, each a little proud; in B a
    few stones of the top course gone. `frame_pts`: (origin x, y, along x, y, out x, y) of the face."""
    ox, oy, ax, ay, nx, ny = frame_pts
    ang = math.atan2(ay, ax)
    z = z_top
    k = 0
    while z > z_top - FACE_DEPTH:
        h = COURSE * rng.uniform(0.7, 1.3)
        s = -rng.uniform(0.0, 0.3) if k % 2 else 0.0
        while s < length - 1e-3:
            ln = min(rng.uniform(0.28, 0.62), length - s)
            if moment == "B" and k == 0 and rng.random() < 0.12:
                s += ln
                continue
            a = max(s, 0.0)
            proud = rng.uniform(0.0, 0.035)
            hs = h * rng.uniform(0.7, 1.0)                                   # each stone its own height, sitting on the course below: no brick
            cu = 0.5 * (a + s + ln)
            c = (ox + ax * cu + nx * (proud / 2 + 0.01), oy + ay * cu + ny * (proud / 2 + 0.01), z - h + hs / 2)
            tilt = Matrix.Rotation(rng.uniform(-0.05, 0.05), 4, "Y")
            b.cube(M["dry%d" % rng.randrange(len(DRY))], Matrix.Translation(c) @ Matrix.Rotation(ang, 4, "Z") @ tilt,
                   (s + ln - a - 0.03, proud + 0.04, hs - 0.025))
            s += ln
        z -= h
        k += 1


def orchard(moment):
    """The terraces of the orchard (spec.ORCHARD) in one moment: their faces of dry stone to the south and at both ends, a cap of flat stones along the
    south edge, and the top, of the colour of the island's grass, which stands on it (tools/map/island/parts/grass.py). The last terrace stands free to the
    north too and has a face there. A core of mortar fills each behind its faces, so no gap between two stones shows a hollow."""
    M = materials(moment)
    b = kit.Builder(Matrix())
    rng = random.Random(89)
    below = None                                                          # the top of the terrace in front (south) of this one: where its fallen stones lie
    for t in spec.ORCHARD:
        x0, x1, y0, y1, top = t["x0"], t["x1"], t["y0"], t["y1"], t["top"]
        b.box(M["grass"], x0 + 0.02, x1 - 0.02, y0 + 0.02, y1 - 0.02, top - 0.02, top + 0.012)
        b.box(M["mortar"], x0 + 0.02, x1 - 0.02, y0 + 0.02, y1 - 0.02, top - FACE_DEPTH - 0.3, top - 0.02)
        if t is spec.ORCHARD[-1]:
            dry_face(b, M, random.Random(97), (x1, y1, -1.0, 0.0, 0.0, 1.0), x1 - x0, top + 0.03, moment)      # the north face: no cap over it, so its stones reach the rim
        dry_face(b, M, rng, (x0, y0, 1.0, 0.0, 0.0, -1.0), x1 - x0, top - 0.06, moment)                # the south face
        dry_face(b, M, rng, (x0, y1, 0.0, -1.0, -1.0, 0.0), y1 - y0, top - 0.06, moment)               # the west end
        dry_face(b, M, rng, (x1, y0, 0.0, 1.0, 1.0, 0.0), y1 - y0, top - 0.06, moment)                 # the east end
        x = x0
        while x < x1 - 1e-3:                                                                          # the cap: flat stones along the south edge
            ln = min(rng.uniform(0.5, 0.9), x1 - x)
            b.box(M["dry%d" % rng.randrange(len(DRY))], x + 0.01, x + ln - 0.01, y0 - 0.06, y0 + 0.32, top - 0.06, top + 0.03)
            x += ln
        if moment == "B" and below is not None:                                                      # stones fallen onto the terrace in front
            for _ in range(5):
                fx = rng.uniform(x0 + 0.3, x1 - 0.3)
                s = rng.uniform(0.25, 0.4)
                b.cube(M["dry%d" % rng.randrange(len(DRY))], Matrix.Translation((fx, y0 - rng.uniform(0.5, 1.2), below + s * 0.2)) @
                       Matrix.Rotation(rng.uniform(0, math.pi), 4, "Z"), (s, s * 0.7, s * 0.5))
        below = top
    b.objects("orchard_" + moment, moment=moment)


def build_square():
    for moment in ("A", "B"):
        square(moment)


def build_orchard():
    for moment in ("A", "B"):
        orchard(moment)
