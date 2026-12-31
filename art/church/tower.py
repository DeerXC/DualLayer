"""The bell tower (DESIGN 7.6, 7.8; island/solids/tower.py, island/parts/tower.py): a campanile of warm dressed stone
beside the lime church, the stone being what sets it apart; quoins and string courses a step lighter, a row of small
arches under each course, slit windows up its stair, a few stones that stand out of the wall and patches where the face
is off; a belfry with two round-headed openings on each face, a cornice on blocks with a pinnacle on each corner, and a
pyramid of terracotta that flares at its foot, a dormer on each side, an iron cross on its tip.

Inside, picture-book as the hut's: walls of lime over an ochre dado as in the nave, a floor of flags (the tally is a prop of the finds), oak landings in
the corners and flights of steps along the walls round the open well, a rail of oak on its open side, up to the belfry's floor and its bell, bronze
on an oak headstock, its clapper hanging inside; its rope down the middle of the well to where the ringer stands (DESIGN 9, The rooms).

The fair's evening: the door open, the bell bronze.
"""
import math
import random

from mathutils import Matrix, Vector

import furnish
import kit
from island import furniture as F
from island import spec
from island.parts import tower as TP
from island.solids import church as CH
from island.solids import tower as TS

T = spec.TOWER
CX, CY = TS.CX, TS.CY
XA, XB, YA, YB, TH, W = TS.XA, TS.XB, TS.YA, TS.YB, TS.TH, TS.W
EAVE = spec.CHURCH_FLOOR + T["top"]
FLOOR = spec.CHURCH_Z
ROPE, COAT, BOOTS = (0.70, 0.62, 0.46), (0.28, 0.34, 0.42), (0.40, 0.27, 0.17)
MAT = dict(r=0.84, braid=0.07, straw=((0.66, 0.53, 0.32), (0.62, 0.49, 0.29)), edge=(0.68, 0.24, 0.20))      # the mat he stands on: a braid of straw sewn round
# and round, with one round of red; in rings of the grip's three colours it was a target
GRIP = ((0.76, 0.22, 0.17), (0.96, 0.93, 0.85), (0.20, 0.38, 0.62))      # the wool round the rope
B = dict(c=spec.BELL_TOWER, w=W)                                   # the plan's building, as parts/tower.py takes it
SP = spec.SPIRE
# the foot of the middle string course, between two slits of the stair
MIDDLE = 32.0
# the small arches under a course: from one to the next, the panel's height, how far out, a foot's width
ARCHES = dict(wide=0.47, high=0.40, out=0.07, foot=0.10)
CORNER = (0.62, 0.42)                                              # the quoins: a long side and a short one, in turn
# where the flare of the roof ends: over its foot, and what is left there of its half width
SPIRE_BREAK = (0.72, 0.80)

STONE = (0.76, 0.64, 0.50)        # warm dressed stone
DRESSED = (0.86, 0.78, 0.66)
ROOF = (0.68, 0.40, 0.30)
OAK = (0.44, 0.32, 0.22)
BELL = (0.66, 0.46, 0.22)         # bronze
OAK_IN = (0.42, 0.30, 0.20)       # indoors, of old oak: as light as the walls, the great slope of the stair was louder than the rope before it
LINING, DADO = (0.97, 0.89, 0.76), (0.88, 0.76, 0.58)                     # the room's lime, and the ochre foot of it that the nave has too
SKIN = 0.03                       # how thick the lime lies on the inner walls: the corner stones of the church come 2 cm through the west one
REVEAL = 0.12                     # from the outer face of the wall to where the lime of the doorway begins
DADO_TOP = 1.2                    # over the floor, as in the nave
FLAG = (0.64, 0.58, 0.46)          # one warm stone: in two tones the floor was a board of squares and the strongest thing of the room


def materials():
    Mm = dict(stone=kit.flat("stone_tower_A", STONE), dressed=kit.flat("stone_tower_dressed_A", DRESSED, both=True),
                roof=kit.flat("tile_tower_A", ROOF), oak=kit.flat("timber_tower_A", OAK),
                oak_top=kit.flat("boards_tower_A", kit.lighter(OAK, 0.12)), bell=kit.flat("iron_tower_bell_A", BELL),
                lining=kit.flat("lining_tower_A", LINING), dado=kit.flat("lining_tower_dado_A", DADO),
                stair=kit.flat("indoor_tower_stair_A", OAK_IN), stair_top=kit.flat("indoor_tower_step_A", kit.lighter(OAK_IN, 0.14)),
                iron=kit.flat("iron", kit.IRON), glass=kit.flat("glass", kit.GLASS), door=kit.flat("door_tower", kit.DOOR),
                stones=[kit.flat("stone_tower_block%d_A" % k, c, both=True) for k,
                        c in enumerate((tuple(0.92 * c for c in STONE), kit.lighter(STONE, 0.12),
                                        kit.lighter(STONE, 0.24)))],
                shutter=kit.flat("timber_tower_dark_A", tuple(0.6 * c for c in OAK)),
                joint=kit.flat("stone_tower_joint_A", tuple(0.92 * c for c in STONE), both=True),
                flag=kit.flat("stone_tower_flag", FLAG))
    for name in ("lining", "dado", "stair", "stair_top"):                      # the walls meet the floor and the stair in a shade
        Mm[name]["occlusion"] = True
    return Mm


def faces():
    """The tower's eight wall faces as maps (along, up, off) -> point: four outside, four inside (both-sided materials draw on them)."""
    return [lambda a, z, o: (CX + a, YA - o, z), lambda a, z, o: (CX + a, YA + TH + o, z),
            lambda a, z, o: (CX + a, YB + o, z), lambda a, z, o: (CX + a, YB - TH - o, z),
            lambda a, z, o: (XA - o, CY + a, z), lambda a, z, o: (XA + TH + o, CY + a, z),
            lambda a, z, o: (XB + o, CY + a, z), lambda a, z, o: (XB - TH - o, CY + a, z)]


def walls(b, Mm):
    """The walls on their solids, quoins, the string courses at the belfry's sill and head, the cornice. The tower's south-west corner stands in the church's east wall: up
    to the church's eave nothing of it goes past the half of that wall that is the church's (nave.py)."""
    xc, yc, zc = CH.X1 - 0.5 * CH.TH + 0.01, CH.Y1, spec.CHURCH_FLOOR + spec.CHURCH_EAVE
    for bl in TS.tower_walls(FLOOR - 0.6, EAVE):
        if bl.x0 < xc and bl.y0 < yc:
            split = min(bl.y1, yc)
            b.box(Mm["stone"], xc, bl.x1, bl.y0, split, bl.z0, zc)
            b.box(Mm["stone"], bl.x0, bl.x1, bl.y0, split, zc, bl.z1)
            if split < bl.y1:
                b.box(Mm["stone"], bl.x0, bl.x1, split, bl.y1, bl.z0, bl.z1)
        else:
            b.box(Mm["stone"], bl.x0, bl.x1, bl.y0, bl.y1, bl.z0, bl.z1)
    for x in (XA, XB):
        for y in (YA, YB):
            for k in range(int((EAVE - 0.1 - FLOOR - 0.3) / 0.44)):
                z = FLOOR + 0.3 + k * 0.44
                if x == XA and y == YA and z < zc + 2.0:                       # in the church's wall and under its roof
                    continue
                lu, lv = CORNER if k % 2 == 0 else CORNER[::-1]
                sx, sy = (1 if x == XA else -1), (1 if y == YA else -1)
                b.box(Mm["dressed"], min(x, x + sx * lu) - 0.04 * (sx > 0), max(x, x + sx * lu) + 0.04 * (sx < 0),
                      min(y, y + sy * lv) - 0.04 * (sy > 0), max(y, y + sy * lv) + 0.04 * (sy < 0), z, z + 0.42)
    for z0, z1, out in ((TS.OPEN0 - 0.2, TS.OPEN0, 0.08), (TS.OPEN1 + 0.4, TS.OPEN1 + 0.55, 0.08),
                        (EAVE - 0.1, EAVE + 0.08, 0.14), (EAVE + 0.08, EAVE + 0.3, 0.30),
                        (FLOOR - 0.6, FLOOR + 0.16, 0.14), (FLOOR + 0.16, FLOOR + 0.3, 0.07), (MIDDLE, MIDDLE + 0.1,
                                0.07), (MIDDLE + 0.1, MIDDLE + 0.22, 0.12)):
        # a course under the church's eave starts at its wall
        west, south = (CH.X1, yc) if z1 < zc else (XA - out, YA)
        for (x0, x1, y0, y1) in ((west, XB + out, YA - out, YA), (XA - out, XB + out, YB, YB + out), (XA - out, XA, south, YB), (XB, XB + out, YA, YB)):
            b.box(Mm["dressed"], x0, x1, y0, y1, z0, z1)


def bar(b, mat, f, a0, a1, z0, z1, out, back=0.0):
    """A stone on a face of the tower (its materials draw both sides: no winding to keep)."""
    front = [(a0, z0), (a1, z0), (a1, z1), (a0, z1)]
    b.quad(mat, [f(a, z, out) for a, z in front])
    for (a, z), (c, y) in zip(front, front[1:] + front[:1]):
        b.quad(mat, [f(a, z, back), f(c, y, back), f(c, y, out), f(a, z, out)])


def free(k, z):
    """From where to where along the outer face k (faces()) the tower stands free of the church at the height z:
    between the quoins, and on the south and the west face clear of the nave's roof."""
    lo, hi = -W / 2 + CORNER[0], W / 2 - CORNER[0]
    if z < spec.CHURCH_FLOOR + spec.CHURCH_EAVE + 2.6:
        lo = {0: CH.X1 + 0.55 - CX, 4: CH.Y1 + 0.75 - CY}.get(k, lo)
    return lo, hi


def arch_rows(b, Mm):
    """A row of small arches under the middle course and under the belfry's sill: a thin wall on the tower's face with
    round holes, so each course has a deep shadow."""
    A, F = ARCHES, faces()
    for top in (MIDDLE, TS.OPEN0 - 0.2):
        for k in (0, 2, 4, 6):
            lo, hi = free(k, top)
            n = int(round((hi - lo) / A["wide"]))
            step = (hi - lo) / n
            for i in range(n):
                c, r = lo + (i + 0.5) * step, 0.5 * step - 0.5 * A["foot"]
                spring = top - 0.08 - r
                for a in (c - r - 0.5 * A["foot"], c + r):
                    bar(b, Mm["dressed"], F[k], a, a + 0.5 * A["foot"], top - A["high"], top, A["out"])
                arc = [(c - r * math.cos(math.pi * j / 6), spring + r * math.sin(math.pi * j / 6)) for j in range(7)]
                for p, q in zip(arc, arc[1:]):
                    b.quad(Mm["dressed"], [F[k](*p, A["out"]), F[k](*q, A["out"]), F[k](q[0], top, A["out"]),
                                           F[k](p[0], top, A["out"])])
                    b.quad(Mm["dressed"], [F[k](*p, 0.0), F[k](*q, 0.0), F[k](*q, A["out"]), F[k](*p, A["out"])])


# the patches of bare stone: (the face of faces(), the middle along it, the foot, how wide, the courses)
PATCHES = ((6, -0.95, 29.2, 1.7, 5), (0, -0.6, 34.6, 1.8, 4), (4, 0.7, 34.8, 1.8, 4), (2, 0.6, 33.4, 1.9, 5))


def weathered(b, Mm):
    """A ragged patch of bare stones in the plain wall of each face, over the reach of a hand."""
    F, rng, high = faces(), random.Random(23), 0.36
    for k, middle, foot, wide, rows in PATCHES:
        reach = [0.5 * wide * (0.55 + 0.45 * math.sin(math.pi * (row + 0.7) / (rows + 0.4)) * rng.uniform(0.8, 1.0))
                 for row in range(rows)]
        for row, half in enumerate(reach):
            z, ends = foot + row * high, [-half]
            while half - ends[-1] > 0.85:
                ends.append(ends[-1] + rng.uniform(0.42, 0.78))
            ends.append(half)
            for a0, a1 in zip(ends, ends[1:]):
                if a1 - a0 > 0.16:
                    bar(b, rng.choice(Mm["stones"]), F[k], middle + a0 + 0.012, middle + a1 - 0.012,
                        z + 0.012, z + high - 0.012, 0.035)
        n, most = int(wide / 0.1), max(reach) + 0.07
        along = [most * (2 * i / n - 1) for i in range(n + 1)]
        low, top = [], []
        for a in along:                                                        # the ragged edge of the face round them
            on = [row for row, half in enumerate(reach) if half + 0.08 > abs(a)]
            low.append(foot + min(on) * high - rng.uniform(0.02, 0.09))
            top.append(foot + (max(on) + 1) * high + rng.uniform(0.02, 0.09))
        for a, c, l0, l1, t0, t1 in zip(along, along[1:], low, low[1:], top, top[1:]):
            q = ((middle + a, l0), (middle + c, l1), (middle + c, t1), (middle + a, t0))
            b.quad(Mm["joint"], [F[k](u, z, 0.012) for u, z in q])


def belfry_arches(b, Mm):
    """The round heads of the belfry's openings: the wall filled in over each half-round on all eight faces, and a ring of voussoirs outside."""
    spans = [(TS.PIERS[0][1], TS.PIERS[1][0]), (TS.PIERS[1][1], TS.PIERS[2][0])]
    F = faces()
    for k, f in enumerate(F):
        outside = k % 2 == 0
        for u0, u1 in spans:
            c, r = 0.5 * (u0 + u1), 0.5 * (u1 - u0)
            spring = TS.OPEN1 - r
            arc = [(c + r * math.cos(math.pi * i / 8), spring + r * math.sin(math.pi * i / 8)) for i in range(9)]
            bm = b.bm(Mm["dressed"])                                          # both-sided: no winding to keep per face
            for corner, part in (((u1, TS.OPEN1), arc[:5]), ((u0, TS.OPEN1), arc[4:])):
                for p, q in zip(part, part[1:]):
                    bm.faces.new([bm.verts.new(f(*corner, 0.005)), bm.verts.new(f(*p, 0.005)), bm.verts.new(f(*q, 0.005))])
            if outside:
                wide = [(c + (r + 0.24) * math.cos(math.pi * i / 8),
                         spring + (r + 0.24) * math.sin(math.pi * i / 8)) for i in range(9)]
                # the ring, a hand proud, its inner and its outer edge
                for p, q, y, x in zip(arc, arc[1:], wide[1:], wide):
                    b.quad(Mm["dressed"], [f(*w, 0.07) for w in (p, x, y, q)])
                    b.quad(Mm["dressed"], [f(*p, 0.0), f(*q, 0.0), f(*q, 0.07), f(*p, 0.07)])
                    b.quad(Mm["dressed"], [f(*x, 0.0), f(*y, 0.0), f(*y, 0.07), f(*x, 0.07)])
                bar(b, Mm["dressed"], f, c - 0.09, c + 0.09, TS.OPEN1 - 0.04, TS.OPEN1 + 0.3, 0.13)
        if outside:
            for a0, a1 in TS.PIERS:                                           # the course the arches stand on
                bar(b, Mm["dressed"], f, a0 - (0.06 if a0 > -W / 2 else 0.0), a1 + (0.06 if a1 < W / 2 else 0.0),
                    spring - 0.16, spring, 0.09)


# the slit windows up the stair: the face (faces()), the height of their middle
SLITS = ((6, 28.4), (2, 31.0), (4, 33.6), (0, 30.2), (6, 35.8))


def slits(b, Mm):
    """Slit windows up the stair: dark glass in a dressed frame, outside and in."""
    F = faces()
    for k, z in SLITS:
        for f in (F[k], lambda a, up, o, wall=F[k + 1]: wall(a, up, SKIN + o)):
            bm = b.bm(Mm["dressed"])
            bm.faces.new([bm.verts.new(f(*p, 0.01)) for p in ((-0.22, z - 0.65), (0.22, z - 0.65), (0.22, z + 0.65), (-0.22, z + 0.65))])
            bm = b.bm(Mm["glass"])
            q = [f(*p, 0.02) for p in ((-0.1, z - 0.5), (0.1, z - 0.5), (0.1, z + 0.5), (-0.1, z + 0.5))]
            bm.faces.new([bm.verts.new(v) for v in q])
            bm.faces.new([bm.verts.new(v) for v in q[::-1]])


def door(b, Mm):
    """The door in the south face: a dressed frame and lintel; the leaf open into the room."""
    d0, d1, zd = TS.D0, TS.D1, TS.ZD
    for x0, x1 in ((d0 - 0.18, d0), (d1, d1 + 0.18)):
        b.box(Mm["dressed"], x0, x1, YA - 0.05, YA + 0.01, FLOOR, zd)
    b.box(Mm["dressed"], d0 - 0.25, d1 + 0.25, YA - 0.07, YA + 0.01, zd, zd + 0.3)
    b.box(Mm["door"], d1 + 0.03, d1 + 0.03 + d1 - d0, YA + TH + SKIN + 0.03, YA + TH + SKIN + 0.08, FLOOR + 0.02, zd - 0.05)      # folded back on the wall under the landing: square to it, it hid the stair


def spire(b, Mm):
    """What stands on the cornice's blocks: a pinnacle on each corner, the pyramid of tiles with a flare at its foot and
    a small dormer on each side, a ball and an iron cross on its tip."""
    h, z0, z1 = W / 2 + 0.34, EAVE + SP["foot"], EAVE + SP["top"]
    F = faces()
    for k in (0, 2, 4, 6):                                                     # the blocks under the cornice
        for i in range(9):
            a = -W / 2 + 0.2 + (W - 0.4) * i / 8
            bar(b, Mm["dressed"], F[k], a - 0.09, a + 0.09, EAVE - 0.14, EAVE + 0.08, 0.26)
    up, left = SPIRE_BREAK
    rows = [(h, z0), (h * left, z0 + up), (0.0, z1)]
    ring = lambda r, z: [(CX - r, CY - r, z), (CX + r, CY - r, z), (CX + r, CY + r, z), (CX - r, CY + r, z)]
    for (r0, y0), (r1, y1) in zip(rows, rows[1:]):
        lo, hi = ring(r0, y0), ring(r1, y1)
        # each side wound outward (corners anticlockwise)
        for k in range(4):
            n = (k + 1) % 4
            b.quad(Mm["roof"], [lo[k], lo[n], hi[n], hi[k]] if r1 else [lo[k], lo[n], hi[k]])
            b.tube(Mm["roof"], lo[k], hi[k], 0.08, n=4)
    b.box(Mm["roof"], CX - h, CX + h, CY - h, CY + h, z0 - 0.05, z0)
    # the dormers: a dark opening in a stone front under a gable of its own
    for k in range(4):
        t = Matrix.Translation((CX, CY, z0)) @ Matrix.Rotation(0.5 * math.pi * k, 4, "Z")
        at = lambda x, y, z: tuple(t @ Vector((x, y, z)))
        out, half, foot, top = 2.30, 0.40, 1.0, 1.85
        b.cube(Mm["stone"], t @ Matrix.Translation((out - 0.6, 0.0, 0.5 * (foot + top))), (1.2, 2 * half, top - foot))
        b.quad(Mm["stone"], [at(out, -half, top), at(out, half, top), at(out, 0.0, top + 0.42)])
        b.cube(Mm["shutter"], t @ Matrix.Translation((out + 0.005, 0.0, foot + 0.48)), (0.03, 0.42, 0.62))
        b.cube(Mm["dressed"], t @ Matrix.Translation((out + 0.04, 0.0, foot + 0.12)), (0.16, 0.66, 0.1))
        for s in (-1, 1):
            q = [at(out + 0.14, s * (half + 0.14), top - 0.12), at(out + 0.14, 0.0, top + 0.5),
                 at(0.6, 0.0, top + 0.5), at(0.6, s * (half + 0.14), top - 0.12)]
            b.quad(Mm["roof"], q if s < 0 else q[::-1])
            b.tube(Mm["roof"], q[0], q[1], 0.05, n=4)
    for sx in (-1, 1):                                                         # the pinnacles
        for sy in (-1, 1):
            x, y = CX + sx * (W / 2 + 0.02), CY + sy * (W / 2 + 0.02)
            b.box(Mm["dressed"], x - 0.27, x + 0.27, y - 0.27, y + 0.27, z0 - 0.02, z0 + 0.75)
            b.box(Mm["dressed"], x - 0.34, x + 0.34, y - 0.34, y + 0.34, z0 + 0.75, z0 + 0.88)
            foot = [(x + u * 0.27, y + v * 0.27, z0 + 0.88) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            for k in range(4):
                b.quad(Mm["dressed"], [foot[k], foot[(k + 1) % 4], (x, y, z0 + 1.85)])
            b.sphere(Mm["dressed"], (x, y, z0 + 1.88), 0.1)
    b.sphere(Mm["bell"], (CX, CY, z1 + 0.15), 0.18, subdiv=2)
    b.tube(Mm["iron"], (CX, CY, z1 + 0.3), (CX, CY, z1 + 1.9), 0.05, n=6)
    b.tube(Mm["iron"], (CX - 0.45, CY, z1 + 1.45), (CX + 0.45, CY, z1 + 1.45), 0.05, n=6)


def limed(b, Mm):
    """The lime on the inner walls up to the belfry's floor and round into the doorway, the ochre dado at its foot with a rail of oak along its top."""
    x0, x1, y0, y1 = TP.interior(B)
    d0, d1, zd, head, top = TS.D0, TS.D1, TS.ZD, TP.landing_z(T["flights"]), FLOOR + DADO_TOP

    def wall(mat, p, q, z0, z1):
        """A sheet from p to q along a wall, the room on its right."""
        b.quad(mat, [(*p, z0), (*q, z0), (*q, z1), (*p, z1)])

    def round_the_room(off):
        """The ways along the walls `off` before them, from one jamb of the door to the other."""
        a, c, d, e = (x0 + off, y0 + off), (x0 + off, y1 - off), (x1 - off, y1 - off), (x1 - off, y0 + off)
        return (((d0, y0 + off), a), (a, c), (c, d), (d, e), (e, (d1, y0 + off)))
    for mat, off, z0, z1 in ((Mm["lining"], SKIN, FLOOR, head), (Mm["dado"], SKIN + 0.01, FLOOR, top)):
        for p, q in round_the_room(off):
            wall(mat, p, q, z0, z1)
    wall(Mm["lining"], (d1, y0 + SKIN), (d0, y0 + SKIN), zd, head)
    out = YA + REVEAL                                                          # the jambs and the soffit of the door
    for x, face in ((d0 + 0.012, 1), (d1 - 0.012, -1)):
        ends = ((x, out), (x, y0 + SKIN + 0.01))
        wall(Mm["lining"], *ends[::face], FLOOR, zd)
        b.quad(Mm["dressed"], [(x - face * 0.012, out, FLOOR), (x, out, FLOOR), (x, out, zd), (x - face * 0.012, out, zd)])
    b.quad(Mm["lining"], [(d0, out, zd - 0.012), (d0, y0 + SKIN, zd - 0.012), (d1, y0 + SKIN, zd - 0.012), (d1, out, zd - 0.012)])
    for ((ax, ay), _), (_, (cx, cy)) in zip(round_the_room(SKIN), round_the_room(SKIN + 0.03)):
        b.box(Mm["stair"], min(ax, cx), max(ax, cx), min(ay, cy), max(ay, cy), top, top + 0.05)


def well_string(b, mat, p0, u, run, across, ends, high):
    """The board along the well's side of a flight, from under its steps to over their noses: without it the ends of the steps were a row of loose blocks. From
    `p0` along `u` for `run`, between the two offsets `across`, `high` below and over the slope through the heights `ends`."""
    n = (-u[1], u[0])
    at = lambda i, j, k: (p0[0] + u[0] * run * i + n[0] * across[j], p0[1] + u[1] * run * i + n[1] * across[j], ends[i] + high[k])
    for face in ("100 110 111 101", "010 000 001 011", "110 010 011 111", "000 100 101 001", "001 101 111 011", "010 110 100 000"):
        b.quad(mat, [at(*map(int, corner)) for corner in face.split()])


def inside(b, Mm):
    """The flags of the ground room, the landings and the flights of steps with a rail on the well's side, the belfry's floor and parapets."""
    x0, x1, y0, y1 = TP.interior(B)
    b.box(Mm["joint"], x0, x1, y0, y1, FLOOR - 0.02, FLOOR + 0.004)               # (what a joint between two flags shows)
    for i in range(4):
        for j in range(4):
            b.box(Mm["flag"], x0 + i + 0.01, x0 + i + 0.99, y0 + j + 0.01, y0 + j + 0.99, FLOOR + 0.001, FLOOR + 0.012)
    L, wd, th = T["landing"], T["stair_w"], 0.45
    for k in range(T["flights"] + 1):
        x, y = TP.landing_xy(B, k)
        z = TP.landing_z(k)
        b.box(Mm["stair"], x - L / 2, x + L / 2, y - L / 2, y + L / 2, z - th, z - 0.03)
        b.box(Mm["stair_top"], x - L / 2 + 0.01, x + L / 2 - 0.01, y - L / 2 + 0.01, y + L / 2 - 0.01, z - 0.03, z + 0.005)
    n = 7
    for k in range(T["flights"]):
        (xa, ya), (xb, yb) = TP.landing_xy(B, k), TP.landing_xy(B, k + 1)
        ux, uy = (xb - xa), (yb - ya)
        Ln = math.hypot(ux, uy)
        ux, uy = ux / Ln, uy / Ln
        p0 = (xa + ux * L / 2, ya + uy * L / 2)
        run = Ln - L
        za, zb = TP.landing_z(k), TP.landing_z(k + 1)
        ang = math.atan2(uy, ux)
        for i in range(n):                                                    # the steps: their tops on the plan's ramp, half a riser each way
            f0, f1 = i / n, (i + 1) / n
            cx_, cy_ = p0[0] + ux * run * (f0 + f1) / 2, p0[1] + uy * run * (f0 + f1) / 2
            ztop = za + (zb - za) * (f0 + f1) / 2
            t = Matrix.Translation((cx_, cy_, ztop - 0.12)) @ Matrix.Rotation(ang, 4, "Z")
            b.cube(Mm["stair_top"], t, (run / n + 0.01, wd, 0.24))
        nx, ny = -uy, ux
        a0 = (p0[0] - nx * wd / 2, p0[1] - ny * wd / 2)
        a1 = (p0[0] + nx * wd / 2, p0[1] + ny * wd / 2)
        e0 = (a0[0] + ux * run, a0[1] + uy * run)
        e1 = (a1[0] + ux * run, a1[1] + uy * run)
        b.quad(Mm["stair"], [(*a0, za - th), (*a1, za - th), (*e1, zb - th), (*e0, zb - th)])      # the board under the flight, its face down to who stands below
        mid = (CX, CY)                                                        # the rail: on the side toward the middle of the well
        side = 1 if (nx * (mid[0] - p0[0]) + ny * (mid[1] - p0[1])) > 0 else -1
        well_string(b, Mm["stair"], p0, (ux, uy), run, (wd / 2 - 0.05, wd / 2 + 0.03), (za, zb), (-th, 0.13))
        ra = (p0[0] + side * nx * (wd / 2 - 0.04), p0[1] + side * ny * (wd / 2 - 0.04))
        re = (ra[0] + ux * run, ra[1] + uy * run)
        for (x, y), z in ((ra, za), (re, zb)):                                # of the oak of the board: thin and of black iron it was the hardest line of the room
            b.tube(Mm["stair"], (x, y, z), (x, y, z + 0.95), 0.035, n=12)
            b.sphere(Mm["stair"], (x, y, z + 0.95), 0.045, subdiv=2)
        b.tube(Mm["stair"], (*ra, za + 0.95), (*re, zb + 0.95), 0.036, n=12)
    zt = TP.landing_z(T["flights"])
    for (a0, a1, b0, b1) in ((x0, x0 + L, y0, y1), (x0 + L, x1, y0, y0 + L), (x0 + L, x1 - L, y0 + L, y1 - L)):
        b.box(Mm["stair"], a0, a1, b0, b1, zt - 0.4, zt - 0.03)
        b.box(Mm["stair_top"], a0 + 0.01, a1 - 0.01, b0 + 0.01, b1 - 0.01, zt - 0.03, zt + 0.005)
    for (a0, a1, b0, b1) in ((x1 - L - 0.12, x1 - L, y0 + L, y1 - L), (x0 + L, x1 - L, y1 - L - 0.12, y1 - L)):
        b.box(Mm["stair"], a0, a1, b0, b1, zt, zt + 0.95)


def ringer(b):
    """Where the bell is rung from: the rope down the middle of the well with its striped grip, the round mat under it, and the ringer's coat on the west wall, his boots under it. Returns the materials to draw smooth."""
    pen = furnish.Pen(b, "ringer", (CX, CY, FLOOR))
    top = TP.landing_z(T["flights"]) - 0.4 - FLOOR
    pen.bar("cloth", (0.0, 0.0, 0.80), (0.0, 0.0, top), 0.022, ROPE, n=12)
    pen.lathe("trim", 0.0, 0.0, ((0.020, 0.74), (0.050, 0.78), (0.056, 0.83), (0.044, 0.88), (0.022, 0.91)), ROPE, n=14)      # the knot at its end
    for k, colour in enumerate(GRIP * 2):                                     # the woollen grip: a hand's width of each colour
        low = 1.25 + 0.13 * k
        pen.lathe("trim", 0.0, 0.0, ((0.056, low), (0.074, low + 0.03), (0.074, low + 0.10), (0.056, low + 0.13)), colour, n=24)
    n = round(MAT["r"] / MAT["braid"])
    for k in range(n):                                                        # the mat, flat on the floor: nothing to walk round
        r0, r1 = k * MAT["braid"], (k + 1) * MAT["braid"]
        pen.lathe("trim", 0.0, 0.0, ((r1, 0.012), (r1, 0.028), (r1 - 0.012, 0.033), (r0 + 0.012, 0.033), (r0, 0.028)), MAT["edge"] if k == n - 2 else MAT["straw"][k % 2], n=48)
    hung = pen.sub(XA + TH + SKIN - CX, 0.35, 1.75, math.pi / 2)
    F.pegs(hung, ((-0.42, 0.0), (0.0, 0.0), (0.42, 0.0)))
    F.coat(hung.sub(0.42, -0.05, 0.0), 1.05, 0.48, COAT)
    F.boots(hung.sub(0.36, -0.17, -1.75), BOOTS)
    return furnish.round_names(pen)


def bell(b, Mm):
    """The bell on its headstock under the beam: a bronze profile turned from its crown to its lip, the clapper inside."""
    zt = TP.landing_z(T["flights"])
    zb = zt + 0.9
    beam = TS.OPEN1 - 0.4
    b.box(Mm["oak"], CX - 1.8, CX + 1.8, CY - 0.15, CY + 0.15, beam - 0.15, beam + 0.15)
    b.box(Mm["oak"], CX - 0.5, CX + 0.5, CY - 0.18, CY + 0.18, zb + 1.45, beam - 0.15)          # the headstock
    prof = [(0.80, 0.0), (0.74, 0.12), (0.58, 0.4), (0.48, 0.8), (0.44, 1.2), (0.36, 1.4)]
    for (r0, h0), (r1, h1) in zip(prof, prof[1:]):
        b.tube(Mm["bell"], (CX, CY, zb + h0), (CX, CY, zb + h1), r0, n=16, r2=r1)
    b.tube(Mm["bell"], (CX, CY, zb - 0.05), (CX, CY, zb + 0.05), 0.84, n=16, r2=0.82)            # the lip's bead
    b.tube(Mm["iron"], (CX, CY, zb + 1.2), (CX, CY, zb + 0.35), 0.03, n=6)                          # the clapper, still
    b.sphere(Mm["iron"], (CX, CY, zb + 0.3), 0.11, subdiv=1)


def build_tower():
    """The tower's shell (the plan's house tagged 'tower')."""
    Mm = materials()
    b = kit.Builder(Matrix.Identity(4))
    walls(b, Mm)
    arch_rows(b, Mm)
    weathered(b, Mm)
    belfry_arches(b, Mm)
    slits(b, Mm)
    door(b, Mm)
    spire(b, Mm)
    b.objects("tower_A")


def build_belfry():
    """The tower's inside: the floor, the stair, the belfry's floor and its bell."""
    Mm = materials()
    b = kit.Builder(Matrix.Identity(4))
    limed(b, Mm)
    inside(b, Mm)
    bell(b, Mm)
    smooth = ringer(b)
    b.objects("belfry_A", smooth=smooth)
