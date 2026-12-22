"""The room under the ground of the church's side of the island (DESIGN 8.11): the cellar under its mound at the foot of the bell stair (Q4's
hideout), drawn over the generator's boxes (parts/q4.py cellar), which stay its collider; its numbers are spec's (BELLSTAIR).

The cellar: rubble walls, a ceiling of beams and boards, a door of dressed jambs and a timber lintel in its front wall under a grassed mound.
A: a floor of boards, the fair's crates stacked across its back (the colliders), the child's paper lantern burned out at their foot. B: the floor
has fallen into the pit under it (a floor of A only: the lantern's circle holds it), board ends left along the walls; the slats of the crates
thrown out on the landing, the child's blanket and lantern, chalk drawings on the side wall.
"""
import math
import random

from mathutils import Matrix

import kit
from island import spec

BS = spec.BELLSTAIR

RUBBLE = ((0.50, 0.46, 0.40), (0.44, 0.41, 0.37), (0.56, 0.52, 0.46))


def materials(moment):
    s = moment
    return dict(rub=[kit.flat("rubble_cellar%d" % k, c) for k, c in enumerate(RUBBLE)], mortar=kit.flat("rubble_mortar", (0.30, 0.28, 0.26)),
                beam=kit.flat("timber_cellar_" + s, (0.36, 0.28, 0.20)), boards=kit.flat("boards_cellar_" + s, (0.50, 0.40, 0.30)), crate=kit.flat("crate_cellar", kit.CRATE),
                crate_band=kit.flat("crate_cellar_band", (0.40, 0.30, 0.20)), paper=kit.flat("cloth_cellar_lantern", (0.86, 0.80, 0.66)),
                scorch=kit.flat("cloth_cellar_scorch", (0.22, 0.18, 0.15)), blanket=kit.flat("cloth_cellar_blanket", (0.52, 0.40, 0.30)),
                chalk=kit.flat("paint_cellar_chalk", (0.90, 0.88, 0.82)), pit=kit.flat("rock_cellar_pit", (0.06, 0.06, 0.07)),
                grass=kit.flat("ground_cellar_mound", (0.40, 0.46, 0.28)), slat=kit.flat("crate_cellar_slat", (0.42, 0.38, 0.33)))


def coursed(b, mats, face, a0, a1, z0, z1, rng, course=0.4, length=(0.45, 0.8), skip=None, out=0.012):
    """A wall face of stones in courses: `face` maps (along, up, off) to a point; each stone a thin box a hair off the face, its tone from `mats`.
    Behind them a backing of mortar on the face itself, so the joints show mortar and not the void behind the plan's wall."""
    p0, p1 = face(a0, z0, 0.0), face(a1, z1, 0.002)
    b.box(mats[-1], min(p0[0], p1[0]), max(p0[0], p1[0]), min(p0[1], p1[1]), max(p0[1], p1[1]), min(p0[2], p1[2]), max(p0[2], p1[2]))
    mats = mats[:-1]
    z = z0
    k = 0
    while z < z1 - 0.05:
        h = min(course, z1 - z)
        a = a0 - (0.3 if k % 2 else 0.0)
        while a < a1 - 0.02:
            L = rng.uniform(*length)
            s0, s1 = max(a, a0), min(a + L, a1)
            if s1 - s0 > 0.06 and not (skip and skip(s0, s1, z, z + h)):
                p0, p1 = face(s0 + 0.012, z + 0.012, 0.0), face(s1 - 0.012, z + h - 0.012, out)
                b.box(rng.choice(mats), min(p0[0], p1[0]), max(p0[0], p1[0]), min(p0[1], p1[1]), max(p0[1], p1[1]), min(p0[2], p1[2]), max(p0[2], p1[2]))
            a += L
        z += h
        k += 1


def cellar(b, Mm, moment, rng):
    """The cellar: rubble inside and on its front, a door, the ceiling's beams and boards, the mound's grass; A the floor, the crates and the
    burned-out lantern; B the pit, board ends, the slats on the landing, the blanket, the lantern and the chalk drawings."""
    x0, x1, y0, y1 = BS["room"]
    z, roof, w = BS["floor"], BS["roof"], BS["wall"]
    fy0 = BS["landing"][1]
    dx0, dx1 = BS["x"] - BS["door"] / 2, BS["x"] + BS["door"] / 2
    rub = Mm["rub"] + [Mm["mortar"]]
    low = z - 0.3
    if moment == "B":                                                       # in B the walls go down into the pit: plain dark faces below the floor's line
        for (a0, a1, b0, b1) in ((x0, x1, y1 - 0.01, y1), (x0, x0 + 0.01, y0, y1), (x1 - 0.01, x1, y0, y1), (x0, x1, y0, y0 + 0.01)):
            b.box(rub[1], a0, a1, b0, b1, z - 3.0, low)
    for f, a0, a1, skip in ((lambda a, zz, o: (a, y1 - o, zz), x0, x1, None), (lambda a, zz, o: (x0 + o, a, zz), y0, y1, None),
                            (lambda a, zz, o: (x1 - o, a, zz), y0, y1, None),
                            (lambda a, zz, o: (a, y0 + o, zz), x0, x1, lambda s0, s1, za, zb: s1 > dx0 and s0 < dx1 and za < z + 2.2)):
        coursed(b, rub, f, a0, a1, low, roof, rng, course=0.3, length=(0.25, 0.55))
    coursed(b, rub, lambda a, zz, o: (a, fy0 - o, zz), x0 - w, x1 + w, z - 0.2, roof + 0.4, rng, course=0.3, length=(0.25, 0.55),
            skip=lambda s0, s1, za, zb: s1 > dx0 - 0.15 and s0 < dx1 + 0.15 and za < z + 2.45)
    for xx in (dx0 - 0.15, dx1):                                            # the door: dressed jambs and a timber lintel
        b.box(rub[2], xx, xx + 0.15, fy0 - 0.06, y0, z, z + 2.2)
    b.box(Mm["beam"], dx0 - 0.3, dx1 + 0.3, fy0 - 0.08, y0, z + 2.2, z + 2.45)
    for k in range(5):                                                      # the ceiling: beams across, boards over them
        x = x0 + 0.3 + k * (x1 - x0 - 0.6) / 4
        b.box(Mm["beam"], x - 0.09, x + 0.09, y0, y1, roof - 0.2, roof - 0.02)
    b.box(Mm["boards"], x0, x1, y0, y1, roof - 0.02, roof)
    b.box(Mm["grass"], x0 - w - 0.1, x1 + w + 0.1, fy0 - 0.1, y1 + w + 0.1, roof + 0.4, roof + 0.47)
    # the other three sides of the mound in the rubble of its front: they stop under the grass, which hung in the air over the plan's walls without them
    for f, a0, a1 in ((lambda a, zz, o: (x0 - w - o, a, zz), fy0, y1 + w), (lambda a, zz, o: (x1 + w + o, a, zz), fy0, y1 + w), (lambda a, zz, o: (a, y1 + w + o, zz), x0 - w, x1 + w)):
        coursed(b, rub, f, a0, a1, z - 0.2, roof + 0.4, rng, course=0.3, length=(0.25, 0.55))
    cy0, cy1 = BS["crates"]
    if moment == "A":
        x = x0
        while x < x1 - 1e-3:                                                # the floor's boards, along y
            b.box(Mm["boards"], x + 0.005, min(x + 0.2, x1) - 0.005, fy0, cy1, z - 0.04, z)
            x += 0.2
        for k in range(4):                                                  # the crates on their colliders, slatted
            for j in range(2):
                cx, cz = x0 + 0.4 + 0.8 * k, z + 0.4 + 0.8 * j
                b.box(Mm["crate"], cx - 0.38, cx + 0.38, cy0 + 0.02, cy1 - 0.02, cz - 0.38, cz + 0.38)
                for dz in (-0.2, 0.2):
                    b.box(Mm["crate_band"], cx - 0.385, cx + 0.385, cy0 + 0.01, cy0 + 0.03, cz + dz - 0.03, cz + dz + 0.03)
                b.box(Mm["crate_band"], cx - 0.385, cx - 0.33, cy0 + 0.01, cy0 + 0.03, cz - 0.38, cz + 0.38)
                b.box(Mm["crate_band"], cx + 0.33, cx + 0.385, cy0 + 0.01, cy0 + 0.03, cz - 0.38, cz + 0.38)
        lx, ly = BS["x"] + 0.2, cy0 - 0.6                                   # the paper lantern, burned out, crumpled at the crates' foot
        b.tube(Mm["paper"], (lx, ly, z), (lx + 0.05, ly, z + 0.26), 0.16, n=8, r2=0.11)
        b.tube(Mm["scorch"], (lx + 0.05, ly, z + 0.26), (lx + 0.06, ly, z + 0.3), 0.11, n=8, r2=0.05)
        b.tube(Mm["beam"], (lx + 0.06, ly, z + 0.3), (lx + 0.35, ly + 0.1, z + 0.45), 0.012, n=4)
    else:
        b.box(Mm["pit"], x0, x1, fy0, y1, z - 3.1, z - 3.0)                 # the pit's black bottom, far down
        for xx, s in ((x0, 1), (x1, -1)):                                   # board ends left along the side walls, and a joist stub
            for k in range(7):
                yy = y0 + 0.2 + k * 0.5
                L = rng.uniform(0.1, 0.45)
                b.box(Mm["boards"], min(xx, xx + s * L), max(xx, xx + s * L), yy, yy + 0.18, z - 0.04, z)
            b.box(Mm["beam"], min(xx, xx + s * 0.3), max(xx, xx + s * 0.3), y0 + 1.5, y0 + 1.65, z - 0.24, z - 0.04)
        for k in range(9):                                                  # the crates' slats, thrown out on the landing
            sx, sy, a = BS["x"] + rng.uniform(-0.7, 0.7), rng.uniform(BS["landing"][0], fy0 - 0.1), rng.uniform(0, 3)
            t = Matrix.Translation((sx, sy, z + 0.02)) @ Matrix.Rotation(a, 4, "Z")
            b.cube(Mm["slat"], t, (rng.uniform(0.4, 0.8), 0.1, 0.03))
        t = Matrix.Translation((x0 + 0.9, cy0 - 0.8, z + 0.03)) @ Matrix.Rotation(0.3, 4, "Z")
        b.cube(Mm["blanket"], t, (1.1, 0.9, 0.05))                          # the child's blanket and lantern, on the floor the lantern holds
        lx, ly = x1 - 0.7, cy0 - 0.7
        b.tube(Mm["paper"], (lx, ly, z), (lx, ly, z + 0.26), 0.14, n=8, r2=0.11)
        cx = x0 + 0.012                                                     # the chalk drawings on the side wall: a sun, a house, two figures
        def line(pts, r=0.01):
            for (y_, z_), (y2, z2) in zip(pts, pts[1:]):
                b.tube(Mm["chalk"], (cx, y_, z_), (cx, y2, z2), r, n=3)
        base = cy0 - 1.8
        line([(base + 0.15 * math.cos(2 * math.pi * k / 8), z + 1.6 + 0.15 * math.sin(2 * math.pi * k / 8)) for k in range(9)])
        line([(base + 0.6, z + 0.9), (base + 0.6, z + 1.2), (base + 0.8, z + 1.4), (base + 1.0, z + 1.2), (base + 1.0, z + 0.9), (base + 0.6, z + 0.9)])
        for fy in (base + 1.4, base + 1.7):
            line([(fy, z + 0.9), (fy + 0.06, z + 1.05), (fy + 0.12, z + 0.9)])
            line([(fy + 0.06, z + 1.05), (fy + 0.06, z + 1.25)])
            line([(fy, z + 1.18), (fy + 0.12, z + 1.18)])
            line([(fy + 0.06 + 0.05 * math.cos(2 * math.pi * k / 6), z + 1.31 + 0.05 * math.sin(2 * math.pi * k / 6)) for k in range(7)])


def build_cellar():
    for moment in ("A", "B"):
        rng = random.Random(43)
        Mm = materials(moment)
        b = kit.Builder(Matrix.Identity(4))
        cellar(b, Mm, moment, rng)
        b.objects("cellar_" + moment, moment=moment)
