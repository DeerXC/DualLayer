"""The lock keeper's hut (DESIGN 8.1 P3, 8.2; island/solids/hut.py), beside the sea gate: one room of lime-washed walls on a rubble plinth under a hip roof
of terracotta, its door on the east side up two steps, a window by the door toward the pier and two toward the gate, green shutters as on the quay row.
Inside, the room of a man who lives alone at his work: his bed along the west wall, the stove and its flue in the north-east corner, the tide table
over the bed, a coil of rope and his oilskin on pegs, the high shelf on the north wall (P3); his table and supper are a prop of the finds.

In A the fair is on: the door stands open, the shutters are folded back, the lamp hangs unlit from the tie beam, the kettle is on the stove. In B twelve
years after the storm, the storm's sea stood `HUT_BOX tide` over the floor inside and out, and every thing obeys that line (DESIGN 3.9): what stood
under it is salted or gone (the bed's mattress, the oilskin that hung to the floor, the kettle; the stove rusted, the floor stained), what hung over it
is still there, grey (the tide table, the rope, the shelf). The roof still stands, as P3 needs. He is still here: a lamp burns on the sill of the window
by the door and the lamp over the door is lit (q1.town_lamps), so the windows shine past the heap from the pier (DESIGN 10.6).

The walls are the plan's, hollow; the floor, the steps, the bed and the stove stand on the blocks of island/solids/hut.py, the same blocks the generator
keeps as the colliders, and the numbers are spec.HUT itself. What is only drawn stands against a wall or out of reach.
"""
import math
import random

from mathutils import Matrix, Vector

from island import spec
from island.solids import hut as HS

import kit
import parts as P

H = spec.HUT
BOX = spec.HUT_BOX
PAD = spec.QUAY_Z
FLOOR, EAVE, HALF, W = HS.FLOOR, HS.EAVE, HS.HALF, HS.WALL
D = H["d"]
TIDE = FLOOR + BOX["tide"]                                       # the storm's line, the same inside and out (P3)
WASH = {"A": (0.89, 0.87, 0.80), "B": (0.70, 0.70, 0.66)}       # lime white with a cool touch; in B greyed by twelve winters
RUBBLE = (0.56, 0.52, 0.46)
RUBBLE_DARK = (0.42, 0.39, 0.35)
TIMBER = (0.46, 0.35, 0.25)
TIMBER_B = (0.30, 0.27, 0.24)                                    # the floor and the bed of B, soaked and dried twelve years
RUST = (0.36, 0.20, 0.12)
BLANKET = (0.42, 0.46, 0.52)
OILSKIN = (0.64, 0.54, 0.30)
CHART = {"A": (0.86, 0.82, 0.70), "B": (0.64, 0.59, 0.46)}
ROPE_B = (0.56, 0.52, 0.46)
LAMP_LIT = (0.98, 0.80, 0.50)


def frames():
    """The frame of each wall, u along its outer face, v into the wall, z over the sea (the kit's frame of a front): south, east, north, west."""
    xm, ym = HS.x(0.0), HS.y(D / 2)
    return dict(south=Matrix.Translation((xm, HS.y(0.0), 0.0)),
                east=Matrix.Translation((HS.x(HALF), ym, 0.0)) @ Matrix.Rotation(math.pi / 2, 4, "Z"),
                north=Matrix.Translation((xm, HS.y(D), 0.0)) @ Matrix.Rotation(math.pi, 4, "Z"),
                west=Matrix.Translation((HS.x(-HALF), ym, 0.0)) @ Matrix.Rotation(-math.pi / 2, 4, "Z"))


def openings(name):
    """The windows of a wall as (u, sill z, height, width) in its frame, and its door as (u0, u1) or None. The east wall's u is v of the hut less half its depth."""
    wins = [(m if wall == "south" else m - D / 2, z0, z1 - z0, w) for wall, m, w, z0, z1 in HS.hut_windows() if wall == name]
    door = (H["door"][0] - D / 2, H["door"][1] - D / 2) if name == "east" else None
    return wins, door


def materials(M, moment):
    """The hut's own: its wash, the rubble of the plinth, timber dry or soaked, rust, cloth, paper and the lit glass of B."""
    s = moment
    return dict(M, wash=kit.plaster("wash_hut_" + s, WASH[s], seed=2.7 if s == "A" else 2.9),
                rubble=kit.flat("rubble_hut_" + s, RUBBLE, 0.25, 4.0), rubble_dark=kit.flat("rubble_hut_dark_" + s, RUBBLE_DARK, 0.2, 5.0),
                timber=kit.flat("timber_hut_" + s, TIMBER if s == "A" else TIMBER_B, 0.15, 6.0), rust=kit.flat("iron_hut_rust_" + s, RUST, 0.2, 8.0),
                blanket=kit.flat("cloth_hut_blanket", BLANKET, 0.1, 5.0), oilskin=kit.flat("cloth_hut_oilskin", OILSKIN, 0.12, 4.0),
                chart=kit.flat("cloth_hut_chart_" + s, CHART[s], 0.06), rope_b=kit.flat("rope_hut_" + s, ROPE_B, 0.1, 8.0),
                lit=kit.flat("lamp_glass_hut", LAMP_LIT), tide=kit.flat("base_hut_tide_" + s, (0.50, 0.50, 0.47), 0.15, 2.0))


# ---------------------------------------------------------------------------------------------------- the walls
def walls(Mm, moment, reveal):
    """The plan's four walls, hollow, the door cut through the east one and the windows into the south and east ones."""
    F = frames()

    def cut(u, z, h, w):
        return (Matrix.Translation((u, (reveal - 0.5) / 2, z + h / 2)) @ Matrix.Diagonal((w, reveal + 0.5, h, 1)), 0.0)

    z0 = PAD - 0.3
    for name in ("south", "north", "east", "west"):
        wins, door = openings(name)
        cuts = [cut(*wn) for wn in wins]
        if door:
            top = FLOOR + H["door_h"]
            cuts.append((Matrix.Translation(((door[0] + door[1]) / 2, W / 2, (FLOOR + top) / 2)) @ Matrix.Diagonal((door[1] - door[0], W + 1.0, top - FLOOR, 1)), 0.0))
        half = HALF if name in ("south", "north") else D / 2 - W
        kit.cut_block("hut_%s_%s" % (name, moment), Mm["wash"], F[name], -half, half, 0.0, W, z0, EAVE, cuts, moment=moment)


def plinth(b, Mm, rng, half, door):
    """The rubble facing of a wall from the quay to `plinth` over the floor: courses of rough stones, each a little proud and turned, round the door."""
    top = FLOOR + H["plinth"]
    z = PAD - 0.05
    while z < top - 0.05:
        tall = rng.uniform(0.16, 0.26)
        u = -half + rng.uniform(-0.1, 0.0)
        while u < half:
            long_ = rng.uniform(0.22, 0.48)
            u1 = min(u + long_, half)
            if not (door and door[0] - 0.05 < (u + u1) / 2 < door[1] + 0.05):
                out = rng.uniform(0.02, 0.06)
                m = Matrix.Translation(((u + u1) / 2, -out / 2 + 0.01, z + tall / 2)) @ Matrix.Rotation(rng.uniform(-0.06, 0.06), 4, "Y")
                b.cube(Mm["rubble_dark"] if rng.random() < 0.35 else Mm["rubble"], m, (u1 - u - 0.025, out + 0.02, tall - 0.025))
            u = u1
        z += tall
    for a, c in ([(-half - 0.02, door[0]), (door[1], half + 0.02)] if door else [(-half - 0.02, half + 0.02)]):
        b.box(Mm["stone"], a, c, -0.08, 0.0, top, top + 0.06)                                    # a coping of flat stones over it, not across the door


def faces(Mm, moment, rng, reveal, frame_w):
    """Each wall's face: the plinth, the windows with their shutters, the storm's line and the fallen patches of wash in B, the lamp and step at the door."""
    for name, frame in frames().items():
        b = kit.Builder(frame)
        half = HALF if name in ("south", "north") else D / 2
        wins, door = openings(name)
        plinth(b, Mm, random.Random(rng.random()), half, door)
        for k, (u, z, h, w) in enumerate(wins):
            lit = moment == "B"
            if moment == "A":
                state = "open"
            else:
                state = "open" if name == "east" else ("shut" if k == 0 else None)       # the window by the door stays open: his light is seen
            kit.window(b, dict(Mm, glass=Mm["lit"]) if lit else Mm, u, z, w, h, reveal, frame_w, state, rng)
        if moment == "B":
            spans = [(-half, door[0]), (door[1], half)] if door else [(-half, half)]
            for a, c in spans:                                                                     # under the line the wash is stained, its top ragged where the sea stood
                u = a
                while u < c - 1e-3:
                    u1 = min(u + rng.uniform(0.25, 0.6), c)
                    t = TIDE + rng.uniform(-0.05, 0.04)
                    b.box(Mm["tide"], u, u1, -0.004, 0.0, FLOOR + H["plinth"] + 0.06, t - 0.02)
                    b.box(Mm["base_tide"], u, u1, -0.006, 0.0, t - 0.02, t)
                    u = u1
            for _ in range(3):                                                                     # where the wash has fallen, the rubble under it
                pu, pz = rng.uniform(-half + 0.4, half - 0.9), rng.uniform(TIDE + 0.2, EAVE - 0.9)
                if not any(abs(pu + 0.25 - u) < w / 2 + 0.5 for (u, _z, _h, w) in wins) and not (door and door[0] - 0.6 < pu < door[1] + 0.2):
                    ring = [(pu + 0.25 + math.cos(a) * rng.uniform(0.18, 0.32), pz + 0.2 + math.sin(a) * rng.uniform(0.14, 0.24)) for a in (i * math.pi / 4 for i in range(8))]
                    for p0, p1 in zip(ring, ring[1:] + ring[:1]):                                  # the bare patch, a ragged shape of bare rubble
                        b.quad(Mm["rubble_dark"], [(pu + 0.25, -0.003, pz + 0.2), (p0[0], -0.003, p0[1]), (p1[0], -0.003, p1[1])])
                    for _k in range(4):                                                            # stones in it
                        su, sz = pu + rng.uniform(0.05, 0.3), pz + rng.uniform(0.05, 0.25)
                        b.box(Mm["rubble"], su, su + rng.uniform(0.1, 0.18), -0.008, 0.0, sz, sz + rng.uniform(0.06, 0.12))
        if door:
            s = H["step"]
            d0, d1 = door
            b.box(Mm["step"], d0 - s["pad"], d1 + s["pad"], -s["out"], 0.0, PAD - 0.3, FLOOR - s["rise"])               # the step, the solid's
            b.box(Mm["step_nose"], d0 - s["pad"], d1 + s["pad"], -s["out"] - 0.03, -s["out"] + 0.08, FLOOR - s["rise"] - 0.06, FLOOR - s["rise"] + 0.01)
            b.box(Mm["stone"], d0 - 0.05, d1 + 0.05, -0.04, W, FLOOR - 0.04, FLOOR + 0.01)                              # the worn sill of the door
            top = FLOOR + H["door_h"]
            for (u0, u1, zz0, zz1) in ((d0 - 0.14, d0, FLOOR, top), (d1, d1 + 0.14, FLOOR, top), (d0 - 0.14, d1 + 0.14, top, top + 0.14)):
                b.box(Mm["paint"], u0, u1, -0.008, 0.0, zz0, zz1)
            lv, _out, lz = H["lamp"]
            kit.wall_lamp(b, Mm, lv - D / 2, FLOOR + lz + 0.78)                                    # its globe at the light of q1.town_lamps
            if moment == "A":                                                                      # the door open, swung in against the north jamb
                leaf = Matrix.Translation((d1 - 0.03, W + (d1 - d0) / 2 - 0.02, FLOOR + H["door_h"] / 2)) @ Matrix.Rotation(math.pi / 2, 4, "Z")
                b.cube(Mm["door"], leaf, (d1 - d0 - 0.04, 0.05, H["door_h"] - 0.04))
            else:                                                                                  # ajar, its paint gone, hanging a little
                turn, L = 0.9, d1 - d0 - 0.06                                                     # swung in from its hinge on the north jamb
                leaf = (Matrix.Translation((d1 - math.cos(turn) * L / 2, W + 0.03 + math.sin(turn) * L / 2, FLOOR + H["door_h"] / 2 - 0.02))
                        @ Matrix.Rotation(math.pi - turn, 4, "Z") @ Matrix.Rotation(0.02, 4, "Y"))
                b.cube(Mm["timber"], leaf, (L, 0.05, H["door_h"] - 0.08))
        b.objects("hut_%s_face_%s" % (name, moment), moment=moment)


# ---------------------------------------------------------------------------------------------------- the roof
def roof(b, Mm, moment, rng):
    """The hip roof on the plan's faces (HS.hut_roof): a board under each face, rows of half-round tiles running down it to the eave or the hip, caps along
    the ridge and the four hips. In B a few tiles have slipped or gone; the roof still keeps the room dry."""
    slopes, ends = HS.hut_roof()
    for f in list(slopes) + list(ends):
        b.quad(Mm["roof_under"], [Vector(p) - Vector((0, 0, 0.01)) for p in f])
    o, r, rise = H["eave"], H["ridge"], H["rise"]
    ex, ey = HALF + o, D / 2 + o                                   # the eave's half sizes about the middle
    cx, cy = HS.x(0.0), HS.y(D / 2)
    tile = 0.21
    missing = 0.06 if moment == "B" else 0.0

    def row(a, c, k):
        if not P.kept(rng, missing):
            return
        lift = Vector((0, 0, 0.03 if k % 2 == 0 else 0.07))
        b.tube(Mm["tile"] if k % 2 == 0 else Mm["tile_b"], Vector(a) + lift, Vector(c) + lift, tile * (0.62 if k % 2 == 0 else 0.55), n=6)

    n = int(2 * ex / tile)
    for k in range(n):                                             # the south and north slopes: rows along y up to the ridge or the hip
        u = -ex + (k + 0.5) * 2 * ex / n
        t = 1.0 if abs(u) <= r else (ex - abs(u)) / (ex - r)       # how far up the slope the hip lets the row run
        if t <= 0.05:
            continue
        for s in (-1, 1):
            a = (cx + u, cy + s * ey, EAVE)
            c = (cx + u, cy + s * (ey - t * ey), EAVE + t * rise)
            row(a, c, k)
    n = int(2 * ey / tile)
    for k in range(n):                                             # the east and west ends: rows along x up to the hips
        v = -ey + (k + 0.5) * 2 * ey / n
        t = (ey - abs(v)) / ey
        if t <= 0.05:
            continue
        for s in (-1, 1):
            a = (cx + s * ex, cy + v, EAVE)
            c = (cx + s * (ex - t * (ex - r)), cy + v, EAVE + t * rise)
            row(a, c, k)
    top = EAVE + rise + 0.1
    b.tube(Mm["tile_b"], (cx - r - 0.05, cy, top), (cx + r + 0.05, cy, top), 0.12, n=7)                                  # the ridge
    for sx in (-1, 1):
        for sy in (-1, 1):
            b.tube(Mm["tile_b"], (cx + sx * ex, cy + sy * ey, EAVE + 0.08), (cx + sx * r, cy, top), 0.1, n=6)             # the hips
    for s in (-1, 1):                                              # a tie beam across the room under the roof, from wall to wall
        b.box(Mm["timber"], cx + s * 0.9 - 0.08, cx + s * 0.9 + 0.08, HS.y(W), HS.y(D - W), EAVE - 0.22, EAVE - 0.04)


def flue(b, Mm, moment):
    """The stove's iron pipe up through the north slope, with a cap; rusted in B, its cap gone."""
    u0, u1, v0, v1, h = H["stove"]
    px, py = HS.x((u0 + u1) / 2), HS.y((v0 + v1) / 2)
    iron = Mm["iron_grey"] if moment == "A" else Mm["rust"]
    b.tube(iron, (px, py, FLOOR + h), (px, py, EAVE + H["rise"] + 0.3), 0.07, n=10)
    if moment == "A":
        b.tube(iron, (px, py, EAVE + H["rise"] + 0.3), (px, py, EAVE + H["rise"] + 0.42), 0.16, n=10, r2=0.02)


# ---------------------------------------------------------------------------------------------------- inside
def room(b, Mm, moment, rng):
    """The floor of planks, the bed and the stove on their solids, the high shelf, what hangs on the walls, the lamp; in B the line inside and what the
    sea left of each thing (DESIGN 3.9)."""
    e = HALF - W
    timber = Mm["timber"]
    u = -e
    while u < e - 1e-3:                                            # the floor, boards along v
        b.box(timber, HS.x(u) + 0.004, HS.x(min(u + 0.2, e)) - 0.004, HS.y(W), HS.y(D - W), FLOOR - 0.02, FLOOR + 0.012)
        u += 0.2
    bed, stove = HS.furniture()
    b.box(timber, bed.x0, bed.x1, bed.y0, bed.y1, bed.z0 + 0.12, bed.z0 + 0.3)                      # the bed's frame on four legs
    for (px, py) in ((bed.x0, bed.y0), (bed.x1 - 0.08, bed.y0), (bed.x0, bed.y1 - 0.08), (bed.x1 - 0.08, bed.y1 - 0.08)):
        b.box(timber, px, px + 0.08, py, py + 0.08, bed.z0, bed.z0 + 0.12)
    b.box(timber, bed.x0, bed.x1, bed.y1 - 0.06, bed.y1, bed.z0, bed.z1 + 0.25)                    # its head board
    if moment == "A":
        b.box(Mm["blanket"], bed.x0 + 0.03, bed.x1 - 0.03, bed.y0 + 0.03, bed.y1 - 0.08, bed.z0 + 0.3, bed.z1)
        b.box(Mm["cloth_white"], bed.x0 + 0.1, bed.x1 - 0.1, bed.y1 - 0.5, bed.y1 - 0.1, bed.z1, bed.z1 + 0.1)
    else:                                                                                          # the mattress gone; slats, two of them broken
        for k in range(6):
            if k not in (2, 3):
                yy = bed.y0 + 0.1 + k * (bed.y1 - bed.y0 - 0.3) / 5
                b.box(timber, bed.x0 + 0.04, bed.x1 - 0.04, yy, yy + 0.09, bed.z0 + 0.3, bed.z0 + 0.33)
    iron = Mm["iron"] if moment == "A" else Mm["rust"]
    b.box(iron, stove.x0 + 0.04, stove.x1 - 0.04, stove.y0 + 0.04, stove.y1 - 0.04, stove.z0 + 0.15, stove.z1)                  # the stove, its legs, its door
    for (px, py) in ((stove.x0 + 0.06, stove.y0 + 0.06), (stove.x1 - 0.12, stove.y0 + 0.06), (stove.x0 + 0.06, stove.y1 - 0.12), (stove.x1 - 0.12, stove.y1 - 0.12)):
        b.box(iron, px, px + 0.06, py, py + 0.06, stove.z0, stove.z0 + 0.15)
    b.box(Mm["iron_grey"] if moment == "A" else iron, stove.x0 + 0.02, stove.x0 + 0.04, stove.y0 + 0.15, stove.y1 - 0.15, stove.z0 + 0.3, stove.z0 + 0.6)
    if moment == "A":                                                                              # the kettle on it
        kx, ky = (stove.x0 + stove.x1) / 2 - 0.12, (stove.y0 + stove.y1) / 2 - 0.12
        b.tube(Mm["iron_grey"], (kx, ky, stove.z1), (kx, ky, stove.z1 + 0.2), 0.11, n=10, r2=0.07)
    su, sv = BOX["shelf_size"]                                                                     # the high shelf of P3, over the line
    u_ = BOX["shelf"][0]
    wall, top = HS.y(D - W), FLOOR + BOX["shelf_h"]
    b.box(timber, HS.x(u_ - su / 2), HS.x(u_ + su / 2), wall - sv, wall, top - 0.06, top)
    for s in (-1, 1):
        bx = HS.x(u_ + s * (su / 2 - 0.1))
        b.box(timber, bx - 0.03, bx + 0.03, wall - 0.3, wall, top - 0.4, top - 0.06)
    wx = HS.x(-e)                                                                                  # the tide table over the bed, in its frame
    cy = (bed.y0 + bed.y1) / 2
    ch = 0.0 if moment == "A" else 0.08                                                            # B: its lower edge torn away
    b.box(Mm["door"], wx, wx + 0.012, cy - 0.42, cy + 0.42, FLOOR + 1.3, FLOOR + 2.1)
    b.box(Mm["chart"], wx + 0.012, wx + 0.02, cy - 0.38, cy + 0.38, FLOOR + 1.34 + ch, FLOOR + 2.06)
    sy = HS.y(W)                                                                                   # the rope on its peg between the south windows
    px = HS.x(-0.1)
    b.box(timber, px - 0.02, px + 0.02, sy, sy + 0.15, FLOOR + 1.78, FLOOR + 1.82)
    for k in range(4):
        rr = 0.24 - 0.03 * k
        pts = [Vector((px + rr * math.sin(2 * math.pi * i / 16), sy + 0.1 + 0.03 * k, FLOOR + 1.8 - rr + rr * math.cos(2 * math.pi * i / 16))) for i in range(17)]
        for a, c in zip(pts, pts[1:]):
            b.tube(Mm["rope"] if moment == "A" else Mm["rope_b"], a, c, 0.03, n=5)
    ex = HS.x(e)                                                                                   # his oilskin on a peg by the door; in B only the peg
    cv = HS.y(H["door"][1] + 0.35)
    b.box(timber, ex - 0.15, ex, cv - 0.02, cv + 0.02, FLOOR + 1.78, FLOOR + 1.82)
    if moment == "A":
        b.cube(Mm["oilskin"], Matrix.Translation((ex - 0.12, cv, FLOOR + 1.3)) @ Matrix.Rotation(0.05, 4, "Y"), (0.12, 0.48, 1.0))
        b.sphere(Mm["oilskin"], (ex - 0.13, cv, FLOOR + 1.82), 0.12)
    if moment == "A":                                                                              # the lamp hangs unlit from the tie beam over the table
        lx, ly = HS.x(BOX["table"][0] - 0.5), HS.y(BOX["table"][1])
        b.tube(Mm["iron"], (lx - 0.4, ly, EAVE - 0.13), (lx - 0.4, ly, EAVE - 0.6), 0.01, n=4)
        b.tube(Mm["iron"], (lx - 0.4, ly, EAVE - 0.85), (lx - 0.4, ly, EAVE - 0.6), 0.09, n=6, r2=0.06)
        b.sphere(Mm["glass"], (lx - 0.4, ly, EAVE - 0.75), 0.07)
    else:                                                                                          # his lamp burns on the sill of the window by the door
        (u, z, h, w), = [wn for wn in openings("east")[0]]
        ly = HS.y(u + D / 2)
        b.tube(Mm["iron"], (ex - 0.12, ly, z), (ex - 0.12, ly, z + 0.06), 0.07, n=8)
        b.tube(Mm["lit"], (ex - 0.12, ly, z + 0.06), (ex - 0.12, ly, z + 0.24), 0.06, n=8, r2=0.05)
        b.tube(Mm["iron"], (ex - 0.12, ly, z + 0.24), (ex - 0.12, ly, z + 0.3), 0.04, n=6, r2=0.01)
        for (x0, x1, y0, y1) in ((-e, e, W, W + 0.01), (-e, e, D - W - 0.01, D - W), (-e, -e + 0.01, W, D - W), (e - 0.01, e, W, H["door"][0]), (e - 0.01, e, H["door"][1], D - W)):
            b.box(Mm["tide"], HS.x(x0), HS.x(x1), HS.y(y0), HS.y(y1), FLOOR, TIDE - 0.03)          # the line inside, on every wall but the door
            b.box(Mm["base_tide"], HS.x(x0), HS.x(x1), HS.y(y0) - 0.002, HS.y(y1) + 0.002, TIDE - 0.03, TIDE)


def build(M, reveal, frame_w):
    """Both moments of the hut."""
    rng = random.Random(71)
    for moment in ("A", "B"):
        Mm = materials(M, moment)
        walls(Mm, moment, reveal)
        faces(Mm, moment, random.Random(rng.random()), reveal, frame_w)
        b = kit.Builder(Matrix.Identity(4))
        roof(b, Mm, moment, random.Random(73))
        flue(b, Mm, moment)
        room(b, Mm, moment, random.Random(79))
        b.objects("hut_" + moment, moment=moment)
