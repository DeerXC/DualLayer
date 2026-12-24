"""The bell tower (DESIGN 7.6, 7.8; island/solids/tower.py, island/parts/tower.py): a campanile of warm dressed stone beside the lime church,
the stone being what sets it apart; quoins and string courses a step lighter, slit windows up its stair, a belfry with two round-headed openings
on each face, a cornice and a pyramid of terracotta with an iron cross.

Inside, picture-book as the hut's: a floor of flags (the tally is a prop of the finds), oak landings in
the corners and flights of steps along the walls round the open well, an iron rail on its open side, up to the belfry's floor and its bell, bronze
on an oak headstock, its clapper hanging inside.

A, the fair's evening: the door open, the bell bronze. B, twelve years on: the tower stands (stone, a sound roof), the oak greyed, the
bell gone green; the door stands ajar.
"""
import math
import random

from mathutils import Matrix

import kit
from island import spec
from island.parts import tower as TP
from island.solids import church as CH
from island.solids import tower as TS

T = spec.TOWER
CX, CY = TS.CX, TS.CY
XA, XB, YA, YB, TH, W = TS.XA, TS.XB, TS.YA, TS.YB, TS.TH, TS.W
EAVE = spec.CHURCH_FLOOR + T["top"]
FLOOR = spec.CHURCH_Z
B = dict(c=spec.BELL_TOWER, w=W)                                   # the plan's building, as parts/tower.py takes it
SP = spec.SPIRE

STONE = {"A": (0.76, 0.64, 0.50), "B": (0.64, 0.58, 0.52)}        # warm dressed stone; B greyed
DRESSED = {"A": (0.86, 0.78, 0.66), "B": (0.72, 0.68, 0.63)}
ROOF = {"A": (0.68, 0.40, 0.30), "B": (0.56, 0.42, 0.36)}
OAK = {"A": (0.44, 0.32, 0.22), "B": (0.38, 0.34, 0.30)}
BELL = {"A": (0.66, 0.46, 0.22), "B": (0.36, 0.52, 0.44)}         # bronze; B verdigris
FLAGS = ((0.62, 0.58, 0.52), (0.54, 0.50, 0.46))


def materials(moment):
    s = moment
    return dict(stone=kit.flat("stone_tower_" + s, STONE[s]), dressed=kit.flat("stone_tower_dressed_" + s, DRESSED[s], both=True),
                roof=kit.flat("tile_tower_" + s, ROOF[s]), oak=kit.flat("timber_tower_" + s, OAK[s]),
                oak_top=kit.flat("boards_tower_" + s, kit.lighter(OAK[s], 0.12)), bell=kit.flat("iron_tower_bell_" + s, BELL[s]),
                iron=kit.flat("iron", kit.IRON), glass=kit.flat("glass", kit.GLASS), door=kit.flat("door_tower", kit.DOOR),
                flag0=kit.flat("stone_tower_flag0", FLAGS[0]), flag1=kit.flat("stone_tower_flag1", FLAGS[1]))


def faces():
    """The tower's eight wall faces as maps (along, up, off) -> point: four outside, four inside (both-sided materials draw on them)."""
    return [lambda a, z, o: (CX + a, YA - o, z), lambda a, z, o: (CX + a, YA + TH + o, z),
            lambda a, z, o: (CX + a, YB + o, z), lambda a, z, o: (CX + a, YB - TH - o, z),
            lambda a, z, o: (XA - o, CY + a, z), lambda a, z, o: (XA + TH + o, CY + a, z),
            lambda a, z, o: (XB + o, CY + a, z), lambda a, z, o: (XB - TH - o, CY + a, z)]


def walls(b, Mm, moment):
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
            for k in range(int((EAVE - FLOOR) / 0.7)):
                z = FLOOR + 0.1 + k * 0.7
                if x == XA and y == YA and z < zc + 2.0:                       # in the church's wall and under its roof
                    continue
                lu, lv = (0.45, 0.25) if k % 2 == 0 else (0.25, 0.45)
                sx, sy = (1 if x == XA else -1), (1 if y == YA else -1)
                b.box(Mm["dressed"], min(x, x + sx * lu) - 0.02, max(x, x + sx * lu) + 0.02, min(y, y + sy * lv) - 0.02, max(y, y + sy * lv) + 0.02, z, z + 0.34)
    for z0, z1, out in ((TS.OPEN0 - 0.2, TS.OPEN0, 0.08), (TS.OPEN1 + 0.4, TS.OPEN1 + 0.55, 0.06), (EAVE - 0.1, EAVE + 0.3, 0.25), (FLOOR - 0.6, FLOOR + 0.3, 0.06)):
        west, south = (CH.X1, yc) if z1 < zc else (XA - out, YA)               # the foot's course starts at the church's wall
        for (x0, x1, y0, y1) in ((west, XB + out, YA - out, YA), (XA - out, XB + out, YB, YB + out), (XA - out, XA, south, YB), (XB, XB + out, YA, YB)):
            b.box(Mm["dressed"], x0, x1, y0, y1, z0, z1)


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
                for p, q in zip(arc, arc[1:]):
                    b.tube(Mm["dressed"], f(p[0], p[1], 0.03), f(q[0], q[1], 0.03), 0.07, n=4)


def slits(b, Mm):
    """Slit windows up the stair: dark glass in a dressed frame, outside and in."""
    F = faces()
    for k, z in ((6, 28.4), (2, 31.0), (4, 33.6), (0, 30.2), (6, 35.8)):
        for f in (F[k], F[k + 1]):
            bm = b.bm(Mm["dressed"])
            bm.faces.new([bm.verts.new(f(*p, 0.01)) for p in ((-0.22, z - 0.65), (0.22, z - 0.65), (0.22, z + 0.65), (-0.22, z + 0.65))])
            bm = b.bm(Mm["glass"])
            q = [f(*p, 0.02) for p in ((-0.1, z - 0.5), (0.1, z - 0.5), (0.1, z + 0.5), (-0.1, z + 0.5))]
            bm.faces.new([bm.verts.new(v) for v in q])
            bm.faces.new([bm.verts.new(v) for v in q[::-1]])


def door(b, Mm, moment):
    """The door in the south face: a dressed frame and lintel; the leaf open into the room (A) or ajar (B)."""
    d0, d1, zd = TS.D0, TS.D1, TS.ZD
    for x0, x1 in ((d0 - 0.18, d0), (d1, d1 + 0.18)):
        b.box(Mm["dressed"], x0, x1, YA - 0.05, YA + 0.01, FLOOR, zd)
    b.box(Mm["dressed"], d0 - 0.25, d1 + 0.25, YA - 0.07, YA + 0.01, zd, zd + 0.3)
    w = d1 - d0
    if moment == "A":
        b.box(Mm["door"], d0, d0 + 0.05, YA + TH, YA + TH + w, FLOOR + 0.02, zd - 0.05)
    else:
        a = math.radians(30.0)
        t = Matrix.Translation((d0, YA + TH, FLOOR + 0.02 + (zd - 0.07 - FLOOR) / 2)) @ Matrix.Rotation(-a, 4, "Z") @ Matrix.Translation((w / 2, 0.025, 0.0))
        b.cube(Mm["door"], t, (w, 0.05, zd - 0.07 - FLOOR))


def spire(b, Mm):
    """The pyramid of tiles over the cornice, a ball and an iron cross on its tip."""
    h = W / 2 + 0.3
    z0, z1 = EAVE + SP["foot"], EAVE + SP["top"]
    corners = [(CX - h, CY - h), (CX + h, CY - h), (CX + h, CY + h), (CX - h, CY + h)]
    for (xa, ya), (xb, yb) in zip(corners, corners[1:] + corners[:1]):
        bm = b.bm(Mm["roof"])                                                 # each side a triangle, wound outward (corners anticlockwise)
        bm.faces.new([bm.verts.new(v) for v in ((xa, ya, z0), (xb, yb, z0), (CX, CY, z1))])
        b.tube(Mm["roof"], (xa, ya, z0), (CX, CY, z1), 0.07, n=4)
    b.box(Mm["roof"], CX - h, CX + h, CY - h, CY + h, z0 - 0.05, z0)
    b.sphere(Mm["bell"], (CX, CY, z1 + 0.15), 0.18, subdiv=2)
    b.tube(Mm["iron"], (CX, CY, z1 + 0.3), (CX, CY, z1 + 1.9), 0.05, n=6)
    b.tube(Mm["iron"], (CX - 0.45, CY, z1 + 1.45), (CX + 0.45, CY, z1 + 1.45), 0.05, n=6)


def inside(b, Mm, moment):
    """The flags of the ground room, the landings and the flights of steps with a rail on the well's side, the belfry's floor and parapets."""
    x0, x1, y0, y1 = TP.interior(B)
    for i in range(4):
        for j in range(4):
            b.box(Mm["flag0"] if (i + j) % 2 == 0 else Mm["flag1"], x0 + i + 0.01, x0 + i + 0.99, y0 + j + 0.01, y0 + j + 0.99, FLOOR + 0.001, FLOOR + 0.012)
    L, wd, th = T["landing"], T["stair_w"], 0.45
    for k in range(T["flights"] + 1):
        x, y = TP.landing_xy(B, k)
        z = TP.landing_z(k)
        b.box(Mm["oak"], x - L / 2, x + L / 2, y - L / 2, y + L / 2, z - th, z - 0.03)
        b.box(Mm["oak_top"], x - L / 2 + 0.01, x + L / 2 - 0.01, y - L / 2 + 0.01, y + L / 2 - 0.01, z - 0.03, z + 0.005)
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
            b.cube(Mm["oak_top"], t, (run / n + 0.01, wd, 0.24))
        nx, ny = -uy, ux                                                      # the stringer under the flight, seen from the well
        a0 = (p0[0] - nx * wd / 2, p0[1] - ny * wd / 2)
        a1 = (p0[0] + nx * wd / 2, p0[1] + ny * wd / 2)
        e0 = (a0[0] + ux * run, a0[1] + uy * run)
        e1 = (a1[0] + ux * run, a1[1] + uy * run)
        bm = b.bm(Mm["oak"])
        for q in (((*a1, za - th), (*a0, za - th), (*e0, zb - th), (*e1, zb - th)),):
            bm.faces.new([bm.verts.new(v) for v in q])
        mid = (CX, CY)                                                        # the rail: on the side toward the middle of the well
        side = 1 if (nx * (mid[0] - p0[0]) + ny * (mid[1] - p0[1])) > 0 else -1
        ra = (p0[0] + side * nx * (wd / 2 - 0.04), p0[1] + side * ny * (wd / 2 - 0.04))
        re = (ra[0] + ux * run, ra[1] + uy * run)
        b.tube(Mm["iron"], (*ra, za), (*ra, za + 0.95), 0.025, n=4)
        b.tube(Mm["iron"], (*re, zb), (*re, zb + 0.95), 0.025, n=4)
        b.tube(Mm["iron"], (*ra, za + 0.95), (*re, zb + 0.95), 0.02, n=4)
    zt = TP.landing_z(T["flights"])
    for (a0, a1, b0, b1) in ((x0, x0 + L, y0, y1), (x0 + L, x1, y0, y0 + L), (x0 + L, x1 - L, y0 + L, y1 - L)):
        b.box(Mm["oak"], a0, a1, b0, b1, zt - 0.4, zt - 0.03)
        b.box(Mm["oak_top"], a0 + 0.01, a1 - 0.01, b0 + 0.01, b1 - 0.01, zt - 0.03, zt + 0.005)
    for (a0, a1, b0, b1) in ((x1 - L - 0.12, x1 - L, y0 + L, y1 - L), (x0 + L, x1 - L, y1 - L - 0.12, y1 - L)):
        b.box(Mm["oak"], a0, a1, b0, b1, zt, zt + 0.95)


def bell(b, Mm, moment):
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
    """Both moments of the tower's shell (the plan's house tagged 'tower')."""
    for moment in ("A", "B"):
        Mm = materials(moment)
        b = kit.Builder(Matrix.Identity(4))
        walls(b, Mm, moment)
        belfry_arches(b, Mm)
        slits(b, Mm)
        door(b, Mm, moment)
        spire(b, Mm)
        b.objects("tower_" + moment, moment=moment)


def build_belfry():
    """Both moments of the tower's inside: the floor, the stair, the belfry's floor and its bell."""
    for moment in ("A", "B"):
        Mm = materials(moment)
        b = kit.Builder(Matrix.Identity(4))
        inside(b, Mm, moment)
        bell(b, Mm, moment)
        b.objects("belfry_" + moment, moment=moment)
