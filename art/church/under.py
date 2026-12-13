"""The rooms under the ground of the church's side of the island (DESIGN 8.4, 8.5): the crypt at the end of the cave stair (Q3's reward) and the cellar
under its mound at the foot of the bell stair (Q4's hideout). Both are drawn over the generator's boxes (parts/underground.py crypt, parts/q4.py
cellar), which stay their colliders; their numbers are spec's (CRYPT_HALL, BELLSTAIR).

The crypt: ashlar walls in courses of two greys, a low barrel vault with transverse ribs under the plan's flat ceiling, flags, burial niches in the
end walls. A: bare and dry. B, after the night the island sheltered here: the names of that night written on its north wall in charcoal (the
reward 'crypt names'); the candles and the coffins are props of the finds.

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

H = spec.CRYPT_HALL
CZ = spec.CRYPT_Z
BS = spec.BELLSTAIR

ASHLAR = ((0.56, 0.54, 0.50), (0.48, 0.46, 0.43))
RUBBLE = ((0.50, 0.46, 0.40), (0.44, 0.41, 0.37), (0.56, 0.52, 0.46))


def materials(moment):
    s = moment
    return dict(ash0=kit.flat("stone_crypt0", ASHLAR[0]), ash1=kit.flat("stone_crypt1", ASHLAR[1]),
                vault=kit.flat("stone_crypt_vault", (0.60, 0.58, 0.54), both=True), rib=kit.flat("stone_crypt_rib", (0.66, 0.63, 0.58)),
                flag0=kit.flat("stone_crypt_flag0", (0.52, 0.50, 0.46)), flag1=kit.flat("stone_crypt_flag1", (0.46, 0.44, 0.41)),
                niche=kit.flat("paint_crypt_niche", (0.12, 0.12, 0.13)), charcoal=kit.flat("paint_crypt_names", (0.10, 0.09, 0.08)),
                rub=[kit.flat("rubble_cellar%d" % k, c) for k, c in enumerate(RUBBLE)], mortar=kit.flat("rubble_mortar", (0.30, 0.28, 0.26)), beam=kit.flat("timber_cellar_" + s, (0.36, 0.28, 0.20)),
                boards=kit.flat("boards_cellar_" + s, (0.50, 0.40, 0.30)), crate=kit.flat("crate_cellar", kit.CRATE),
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


def crypt(b, Mm, moment, rng):
    """The crypt hall: ashlar on the four inner faces (the doorway kept), flags, the vault and its ribs, niches, and in B the names."""
    x0, x1, y0, y1, hh = H["x0"], H["x1"], H["y0"], H["y1"], H["height"]
    d0, d1 = H["door"]
    ash = [Mm["ash0"], Mm["ash1"], Mm["mortar"]]
    spring = CZ + 1.9
    faces = ((lambda a, z, o: (a, y1 - o, z), x0, x1, None), (lambda a, z, o: (x0 + o, a, z), y0, y1, None), (lambda a, z, o: (x1 - o, a, z), y0, y1, None),
             (lambda a, z, o: (a, y0 + o, z), x0, x1, lambda s0, s1, za, zb: s1 > d0 and s0 < d1))
    for f, a0, a1, skip in faces:
        coursed(b, ash, f, a0, a1, CZ, spring, rng, skip=skip)
    i = 0
    x = x0
    while x < x1 - 1e-3:                                                    # the flags
        y, j = y0, 0
        while y < y1 - 1e-3:
            b.box(Mm["flag0"] if (i + j) % 2 == 0 else Mm["flag1"], x + 0.01, min(x + 0.75, x1) - 0.01, y + 0.01, min(y + 0.85, y1) - 0.01, CZ, CZ + 0.012)
            y += 0.85
            j += 1
        x += 0.75
        i += 1
    n = 8                                                                   # the barrel vault along x, under the plan's flat ceiling
    top = CZ + hh - 0.05
    arc = [(y0 + (y1 - y0) * k / n, spring + (top - spring) * math.sin(math.pi * k / n)) for k in range(n + 1)]
    bm = b.bm(Mm["vault"])
    for (ya, za), (yb, zb) in zip(arc, arc[1:]):
        bm.faces.new([bm.verts.new(p) for p in ((x0, ya, za), (x1, ya, za), (x1, yb, zb), (x0, yb, zb))])
    for xx in (x0, x1):                                                     # the vault's ends: the end walls filled up from the springing
        bm = b.bm(Mm["vault"])
        for (ya, za), (yb, zb) in zip(arc, arc[1:]):
            bm.faces.new([bm.verts.new(p) for p in ((xx, ya, spring), (xx, yb, spring), (xx, yb, zb), (xx, ya, za))])
    for k in range(1, 4):                                                   # transverse ribs
        x = x0 + (x1 - x0) * k / 4
        for (ya, za), (yb, zb) in zip(arc, arc[1:]):
            b.tube(Mm["rib"], (x, ya, za - 0.04), (x, yb, zb - 0.04), 0.07, n=4)
    for xx, s in ((x0, 1), (x1, -1)):                                       # burial niches in the end walls, two by two
        for yc in (y0 + 1.0, y1 - 1.0):
            for zc in (CZ + 0.55, CZ + 1.35):
                b.box(Mm["niche"], min(xx, xx + s * 0.02), max(xx, xx + s * 0.02), yc - 0.45, yc + 0.45, zc - 0.25, zc + 0.25)
                b.box(Mm["rib"], min(xx, xx + s * 0.04), max(xx, xx + s * 0.04), yc - 0.52, yc + 0.52, zc - 0.32, zc - 0.25)
    if moment == "B":                                                       # the names of that night, row on row on the north wall
        for row in range(7):
            z = CZ + 0.75 + 0.17 * row
            x = x0 + 0.6 + rng.uniform(0.0, 0.3)
            while x < x1 - 0.8:
                L = rng.uniform(0.25, 0.6)
                b.box(Mm["charcoal"], x, x + L, y1 - 0.025, y1 - 0.012, z, z + 0.05)
                if rng.random() < 0.5:                                      # a stroke up, as a capital
                    b.box(Mm["charcoal"], x, x + 0.025, y1 - 0.025, y1 - 0.012, z, z + 0.11)
                x += L + rng.uniform(0.12, 0.3)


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
    for k in range(30):                                                     # tufts on the mound
        tx, ty = rng.uniform(x0 - w, x1 + w), rng.uniform(fy0, y1 + w)
        b.tube(Mm["grass"], (tx, ty, roof + 0.46), (tx + rng.uniform(-0.05, 0.05), ty, roof + 0.62), 0.05, n=3, r2=0.0)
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


def build_crypt():
    for moment in ("A", "B"):
        rng = random.Random(41)
        Mm = materials(moment)
        b = kit.Builder(Matrix.Identity(4))
        crypt(b, Mm, moment, rng)
        b.objects("crypt_" + moment, moment=moment)


def build_cellar():
    for moment in ("A", "B"):
        rng = random.Random(43)
        Mm = materials(moment)
        b = kit.Builder(Matrix.Identity(4))
        cellar(b, Mm, moment, rng)
        b.objects("cellar_" + moment, moment=moment)
