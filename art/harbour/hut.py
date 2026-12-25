"""The lock keeper's hut (DESIGN 8.8; island/solids/hut.py), beside the sea gate: one room of lime-washed walls on a plinth of rubble under a hip
roof, its door on the east side up two steps, a window by the door toward the pier and two toward the gate. A plain volume (DESIGN 6.12) in the colours of
spec.QUAY_LOOK: a cream wall, a brick roof of four smooth slopes at 40 degrees, windows of white panes on stone sills; the mouldings of the plain houses
(quoins, the painted shadow under the eave and a cornice) and the frames of the windows and the door a step lighter, and one contrast of hue, a blue, on
the shutters of the two south windows and the door; the detail is at the door, at the eye's height (its frame, the step, the lamp).
Inside, the room of a man who lives alone at his work: his bed along the west wall, the stove and its flue in the north-east corner, the tide table
over the bed, a coil of rope and his oilskin on pegs, the high shelf on the north wall; his table and supper are a prop of the finds.

The fair is on: the door stands open, the shutters are folded back, the lamp hangs unlit from the tie beam, the kettle is on the stove.

The walls are the plan's, hollow; the floor, the steps, the bed and the stove stand on the blocks of island/solids/hut.py, the same blocks the generator
keeps as the colliders, and the numbers are spec.HUT itself. What is only drawn stands against a wall or out of reach.
"""
import math

from mathutils import Matrix, Vector

from island import spec
from island.solids import hut as HS

import kit
import planhouse

H = spec.HUT
ROOM = spec.HUT["room"]
PAD = spec.QUAY_Z
FLOOR, EAVE, HALF, W = HS.FLOOR, HS.EAVE, HS.HALF, HS.WALL
D = H["d"]
WASH, TILE, TRIM, _SHUTTERS = planhouse.quay_look("hut")        # a cream lime wall, a brick roof, grey blue shutters and door (spec.QUAY_LOOK, DESIGN 6.12)
PL = spec.PLAIN
RUBBLE = (0.56, 0.52, 0.46)                                      # the plinth
FRAME = 0.08                                                     # the flat frame round a window, of the wall's tone
TIMBER = (0.46, 0.35, 0.25)
BLANKET = (0.42, 0.46, 0.52)
OILSKIN = (0.64, 0.54, 0.30)
CHART = (0.86, 0.82, 0.70)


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


def materials(M):
    """The hut's own: its wash and the tone of its trim (painted as the wall: wash_), the mouldings of the plain houses (planhouse.mouldings), the plinth,
    the roof, the contrast of hue (trim_), timber, cloth and paper."""
    return dict(M, wash=kit.flat("wash_hut_A", WASH), tone=kit.flat("wash_hut_tone_A", kit.lighter(WASH)), rubble=kit.flat("rubble_hut_A", RUBBLE),
                roof=kit.flat("tile_hut_A", TILE), roof_under=kit.flat("roof_under_hut", kit.ROOF_UNDER, both=True),
                ridge=kit.flat("tile_hut_ridge_A", kit.lighter(TILE, 0.2)), trim=kit.flat("trim_hut_A", TRIM), **planhouse.mouldings("hut_A", WASH),
                timber=kit.flat("timber_hut_A", TIMBER),
                rug=kit.flat("cloth_hut_rug", (0.40, 0.22, 0.19)), rug_edge=kit.flat("cloth_hut_rug_edge", (0.38, 0.32, 0.26)),
                blanket=kit.flat("cloth_hut_blanket", BLANKET), oilskin=kit.flat("cloth_hut_oilskin", OILSKIN),
                chart=kit.flat("cloth_hut_chart_A", CHART))


# ---------------------------------------------------------------------------------------------------- the walls
def walls(Mm, reveal):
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
        kit.cut_block("hut_%s_A" % name, Mm["wash"], F[name], -half, half, 0.0, W, z0, EAVE, cuts)


def plinth(b, Mm, half, door):
    """The plinth: one block a little proud of the wall from the quay to `plinth` over the floor, broken by the door (6.12: a plain band, not stones)."""
    top = FLOOR + H["plinth"]
    for a, c in ([(-half - 0.05, door[0]), (door[1], half + 0.05)] if door else [(-half - 0.05, half + 0.05)]):
        b.box(Mm["rubble"], a, c, -0.05, 0.0, PAD - 0.05, top)


def window(b, Mm, u, z, w, h, reveal, state):
    """A window: its glass of many panes in white bars at the back of the hole (planhouse.panes), a stone sill, a flat frame of the wall's tone, and two
    flat plank leaves (`state` 'open' folded back on the wall, 'shut' in the hole, or None)."""
    planhouse.panes(b, Mm, u, z, w, h, reveal - 0.04)
    S = PL["sill"]
    b.box(Mm["sill"], u - w / 2 - S["past"], u + w / 2 + S["past"], -S["out"], reveal, z - S["h"], z)
    for (u0, u1, z0, z1) in ((u - w / 2 - FRAME, u - w / 2, z, z + h), (u + w / 2, u + w / 2 + FRAME, z, z + h), (u - w / 2 - FRAME, u + w / 2 + FRAME, z + h, z + h + FRAME)):
        b.box(Mm["tone"], u0, u1, -0.008, 0.0, z0, z1)
    for side in (-1, 1):
        if state == "open":
            b.box(Mm["trim"], *sorted((u + side * (w / 2 + FRAME), u + side * (w + FRAME))), -0.05, -0.01, z, z + h)
        elif state == "shut":
            b.box(Mm["trim"], *sorted((u, u + side * w / 2)), reveal - 0.12, reveal - 0.08, z, z + h)


def door_lamp(b, Mm, u, g):
    """The lamp over the door: a straight iron arm out of the wall and the lantern under its end, its globe at g."""
    out = H["lamp"][1]
    b.box(Mm["iron"], u - 0.02, u + 0.02, -out, 0.0, g + 0.2, g + 0.24)
    b.tube(Mm["iron"], (u, -out, g - 0.1), (u, -out, g + 0.2), 0.12, n=6, r2=0.07)
    b.sphere(Mm["paint"], (u, -out, g), 0.08)


def faces(Mm, reveal):
    """Each wall's face: the plinth, the windows (shutters on the south ones only), the quoins at its two corners,
    and at the door its frame, sill, step, lamp and leaf."""
    for name, frame in frames().items():
        b = kit.Builder(frame)
        half = HALF if name in ("south", "north") else D / 2
        wins, door = openings(name)
        plinth(b, Mm, half, door)
        for u, z, h, w in wins:
            window(b, Mm, u, z, w, h, reveal, None if name == "east" else "open")                          # the keeper is in, his shutters open
        Q = PL["quoin"]
        for s in (-1, 1):                                                                          # the quoins, long and short in turn, plinth to eave
            z, k = FLOOR + H["plinth"] + Q["gap"], 0
            while z + Q["h"] < EAVE - PL["eave"]["h"]:
                reach = Q["long"] if k % 2 == 0 else Q["short"]
                b.box(Mm["quoin"], min(s * half, s * (half - reach)), max(s * half, s * (half - reach)), -Q["out"], 0.0, z, z + Q["h"])
                z += Q["h"] + Q["gap"]
                k += 1
        b.box(Mm["eave"], -half, half, -0.004, 0.0, EAVE - PL["eave"]["h"], EAVE)                   # the soft shadow under the eave, and a cornice over it
        kit.cornice(b, dict(Mm, paint=Mm["cornice"]), 2 * half + 0.02, EAVE, steps=PL["cornice"][:2])
        if door:
            s = H["step"]
            d0, d1 = door
            b.box(Mm["step"], d0 - s["pad"], d1 + s["pad"], -s["out"], 0.0, PAD - 0.3, FLOOR - s["rise"])               # the step, the solid's
            b.box(Mm["step_nose"], d0 - s["pad"], d1 + s["pad"], -s["out"] - 0.03, -s["out"] + 0.08, FLOOR - s["rise"] - 0.06, FLOOR - s["rise"] + 0.01)
            b.box(Mm["stone"], d0 - 0.05, d1 + 0.05, -0.04, W, FLOOR - 0.04, FLOOR + 0.01)                              # the worn sill of the door
            top = FLOOR + H["door_h"]
            for (u0, u1, zz0, zz1) in ((d0 - 0.14, d0, FLOOR, top), (d1, d1 + 0.14, FLOOR, top), (d0 - 0.14, d1 + 0.14, top, top + 0.14)):
                b.box(Mm["tone"], u0, u1, -0.008, 0.0, zz0, zz1)
            lv, _out, lz = H["lamp"]
            door_lamp(b, Mm, lv - D / 2, FLOOR + lz)
            leaf = Matrix.Translation((d1 - 0.03, W + (d1 - d0) / 2 - 0.02, FLOOR + H["door_h"] / 2)) @ Matrix.Rotation(math.pi / 2, 4, "Z")      # the door open, swung in against the north jamb
            b.cube(Mm["trim"], leaf, (d1 - d0 - 0.04, 0.05, H["door_h"] - 0.04))
        b.objects("hut_%s_face_A" % name)


# ---------------------------------------------------------------------------------------------------- the roof
def roof(b, Mm):
    """The hip roof on the plan's faces (HS.hut_roof) as one soft mass (6.12): the four slopes a little over the plan's, the underside of the eave, the
    edge of the eave all round, a cap along the ridge; the tie beams across the room under it. No tiles: the eye never comes near this roof."""
    t = 0.08                                                       # how far the slopes stand over the plan's faces
    lift = Vector((0, 0, t))
    slopes, ends = HS.hut_roof()
    for f in list(slopes) + list(ends):
        b.quad(Mm["roof"], [Vector(p) + lift for p in f])
        b.quad(Mm["roof_under"], [Vector(p) - Vector((0, 0, 0.01)) for p in reversed(f)])
    sw, se, re_, rw = slopes[0]
    ne, nw = slopes[1][0], slopes[1][1]
    ring = [sw, se, ne, nw]                                        # the eave's corners, counter-clockwise from above: each edge's face looks out
    for p, q in zip(ring, ring[1:] + ring[:1]):
        p, q = Vector(p), Vector(q)
        b.quad(Mm["roof"], [p - Vector((0, 0, 0.01)), q - Vector((0, 0, 0.01)), q + lift, p + lift])
    cy, top = HS.y(D / 2), EAVE + H["rise"] + t
    r = H["ridge"]
    b.box(Mm["ridge"], HS.x(-r - 0.1), HS.x(r + 0.1), cy - 0.09, cy + 0.09, top - 0.06, top + 0.07)
    cx = HS.x(0.0)
    for s in (-1, 1):                                              # a tie beam across the room under the roof, from wall to wall
        b.box(Mm["timber"], cx + s * 0.9 - 0.08, cx + s * 0.9 + 0.08, HS.y(W), HS.y(D - W), EAVE - 0.22, EAVE - 0.04)


def flue(b, Mm):
    """The stove's iron pipe up through the north slope, with a cap."""
    u0, u1, v0, v1, h = H["stove"]
    px, py = HS.x((u0 + u1) / 2), HS.y((v0 + v1) / 2)
    iron = Mm["iron_grey"]
    b.tube(iron, (px, py, FLOOR + h), (px, py, EAVE + H["rise"] + 0.3), 0.07, n=10)
    b.tube(iron, (px, py, EAVE + H["rise"] + 0.3), (px, py, EAVE + H["rise"] + 0.42), 0.16, n=10, r2=0.02)


# ---------------------------------------------------------------------------------------------------- inside
def room(b, Mm):
    """The floor of planks, the bed and the stove on their solids, the high shelf, what hangs on the walls, the lamp."""
    e = HALF - W
    timber = Mm["timber"]
    u = -e
    while u < e - 1e-3:                                            # the floor, boards along v
        b.box(timber, HS.x(u) + 0.004, HS.x(min(u + 0.2, e)) - 0.004, HS.y(W), HS.y(D - W), FLOOR - 0.02, FLOOR + 0.012)
        u += 0.2
    bed, stove, cup, chest = HS.furniture()
    # his cupboard, as tall as the door: a plinth, the body, a cornice, two doors, a jug and a basket on top
    b.box(timber, cup.x0, cup.x1 + 0.03, cup.y0 - 0.03, cup.y1 + 0.03, cup.z0, cup.z0 + 0.12)
    b.box(Mm["door"], cup.x0, cup.x1, cup.y0, cup.y1, cup.z0 + 0.12, cup.z1 - 0.08)
    b.box(timber, cup.x0, cup.x1 + 0.05, cup.y0 - 0.05, cup.y1 + 0.05, cup.z1 - 0.08, cup.z1)
    cm = (cup.y0 + cup.y1) / 2
    for a, c in ((cup.y0 + 0.06, cm - 0.015), (cm + 0.015, cup.y1 - 0.06)):
        b.box(timber, cup.x1, cup.x1 + 0.02, a, c, cup.z0 + 0.2, cup.z1 - 0.16)
    b.tube(Mm["cloth_white"], (cup.x0 + 0.28, cup.y0 + 0.3, cup.z1), (cup.x0 + 0.28, cup.y0 + 0.3, cup.z1 + 0.3), 0.12, n=8, r2=0.07)
    b.tube(Mm["rope"], (cup.x0 + 0.28, cup.y1 - 0.3, cup.z1), (cup.x0 + 0.28, cup.y1 - 0.3, cup.z1 + 0.22), 0.16, n=8, r2=0.2)
    # his sea chest under the window: the box, a lid with iron bands
    b.box(timber, chest.x0, chest.x1, chest.y0, chest.y1, chest.z0, chest.z1 - 0.07)
    b.box(Mm["door"], chest.x0 - 0.015, chest.x1 + 0.015, chest.y0, chest.y1 + 0.015, chest.z1 - 0.07, chest.z1)
    for t in (chest.x0 + 0.15, chest.x1 - 0.2):
        b.box(Mm["iron"], t, t + 0.05, chest.y0, chest.y1 + 0.017, chest.z0 + 0.02, chest.z1 - 0.07)
    b.box(timber, bed.x0, bed.x1, bed.y0, bed.y0 + 0.06, bed.z0, bed.z1 + 0.1)                     # the bed's foot board; its head board stands high
    b.box(timber, bed.x0, bed.x1, bed.y1 - 0.06, bed.y1, bed.z1 + 0.25, bed.z1 + 0.6)
    # a rug under the table, wood stacked by the stove, pans over it
    tu, tv = ROOM["table"][0] - 0.4, ROOM["table"][1]
    b.box(Mm["rug_edge"], HS.x(tu - 1.25), HS.x(tu + 1.25), HS.y(tv - 0.95), HS.y(tv + 0.95), FLOOR + 0.012, FLOOR + 0.022)
    b.box(Mm["rug"], HS.x(tu - 1.05), HS.x(tu + 1.05), HS.y(tv - 0.75), HS.y(tv + 0.75), FLOOR + 0.022, FLOOR + 0.026)
    for k in range(9):
        lay, at = k // 3, k % 3
        b.tube(timber, (stove.x0 - 0.75, stove.y0 + 0.12 + 0.17 * at + 0.08 * (lay % 2), FLOOR + 0.08 + 0.15 * lay),
               (stove.x0 - 0.2, stove.y0 + 0.12 + 0.17 * at + 0.08 * (lay % 2), FLOOR + 0.08 + 0.15 * lay), 0.075, n=6)
    b.box(Mm["iron"], stove.x0 - 0.7, stove.x1, HS.y(D - W) - 0.03, HS.y(D - W), FLOOR + 1.75, FLOOR + 1.79)
    for k in range(3):
        px = stove.x0 - 0.55 + 0.4 * k
        b.tube(Mm["iron_grey"], (px, HS.y(D - W) - 0.06, FLOOR + 1.36 + 0.05 * k), (px, HS.y(D - W) - 0.02, FLOOR + 1.36 + 0.05 * k), 0.15 - 0.02 * k, n=10)
        b.tube(Mm["iron"], (px, HS.y(D - W) - 0.03, FLOOR + 1.5), (px, HS.y(D - W) - 0.03, FLOOR + 1.76), 0.012, n=4)
    b.box(timber, bed.x0, bed.x1, bed.y0, bed.y1, bed.z0 + 0.12, bed.z0 + 0.3)                      # the bed's frame on four legs
    for (px, py) in ((bed.x0, bed.y0), (bed.x1 - 0.08, bed.y0), (bed.x0, bed.y1 - 0.08), (bed.x1 - 0.08, bed.y1 - 0.08)):
        b.box(timber, px, px + 0.08, py, py + 0.08, bed.z0, bed.z0 + 0.12)
    b.box(timber, bed.x0, bed.x1, bed.y1 - 0.06, bed.y1, bed.z0, bed.z1 + 0.25)                    # its head board
    b.box(Mm["blanket"], bed.x0 + 0.03, bed.x1 - 0.03, bed.y0 + 0.03, bed.y1 - 0.08, bed.z0 + 0.3, bed.z1)
    b.box(Mm["cloth_white"], bed.x0 + 0.1, bed.x1 - 0.1, bed.y1 - 0.5, bed.y1 - 0.1, bed.z1, bed.z1 + 0.1)
    iron = Mm["iron"]
    b.box(iron, stove.x0 + 0.04, stove.x1 - 0.04, stove.y0 + 0.04, stove.y1 - 0.04, stove.z0 + 0.15, stove.z1)                  # the stove, its legs, its door
    for (px, py) in ((stove.x0 + 0.06, stove.y0 + 0.06), (stove.x1 - 0.12, stove.y0 + 0.06), (stove.x0 + 0.06, stove.y1 - 0.12), (stove.x1 - 0.12, stove.y1 - 0.12)):
        b.box(iron, px, px + 0.06, py, py + 0.06, stove.z0, stove.z0 + 0.15)
    b.box(Mm["iron_grey"], stove.x0 + 0.02, stove.x0 + 0.04, stove.y0 + 0.15, stove.y1 - 0.15, stove.z0 + 0.3, stove.z0 + 0.6)
    kx, ky = (stove.x0 + stove.x1) / 2 - 0.12, (stove.y0 + stove.y1) / 2 - 0.12                    # the kettle on it
    b.tube(Mm["iron_grey"], (kx, ky, stove.z1), (kx, ky, stove.z1 + 0.2), 0.11, n=10, r2=0.07)
    su, sv = ROOM["shelf_size"]                                                                    # the high shelf
    u_ = ROOM["shelf"]
    wall, top = HS.y(D - W), FLOOR + ROOM["shelf_h"]
    b.box(timber, HS.x(u_ - su / 2), HS.x(u_ + su / 2), wall - sv, wall, top - 0.06, top)
    for s in (-1, 1):
        bx = HS.x(u_ + s * (su / 2 - 0.1))
        b.box(timber, bx - 0.03, bx + 0.03, wall - 0.3, wall, top - 0.4, top - 0.06)
    wx = HS.x(-e)                                                                                  # the tide table over the bed, in its frame
    cy = (bed.y0 + bed.y1) / 2
    b.box(Mm["door"], wx, wx + 0.012, cy - 0.42, cy + 0.42, FLOOR + 1.3, FLOOR + 2.1)
    b.box(Mm["chart"], wx + 0.012, wx + 0.02, cy - 0.38, cy + 0.38, FLOOR + 1.34, FLOOR + 2.06)
    sy = HS.y(W)                                                                                   # the rope on its peg between the south windows
    px = HS.x(-0.1)
    b.box(timber, px - 0.02, px + 0.02, sy, sy + 0.15, FLOOR + 1.78, FLOOR + 1.82)
    for k in range(4):
        rr = 0.24 - 0.03 * k
        pts = [Vector((px + rr * math.sin(2 * math.pi * i / 16), sy + 0.1 + 0.03 * k, FLOOR + 1.8 - rr + rr * math.cos(2 * math.pi * i / 16))) for i in range(17)]
        for a, c in zip(pts, pts[1:]):
            b.tube(Mm["rope"], a, c, 0.03, n=5)
    ex = HS.x(e)                                                                                   # his oilskin on a peg by the door
    cv = HS.y(H["door"][1] + 0.35)
    b.box(timber, ex - 0.15, ex, cv - 0.02, cv + 0.02, FLOOR + 1.78, FLOOR + 1.82)
    b.cube(Mm["oilskin"], Matrix.Translation((ex - 0.12, cv, FLOOR + 1.3)) @ Matrix.Rotation(0.05, 4, "Y"), (0.12, 0.48, 1.0))
    b.sphere(Mm["oilskin"], (ex - 0.13, cv, FLOOR + 1.82), 0.12)
    lx, ly = HS.x(ROOM["table"][0] - 0.5) - 0.4, HS.y(ROOM["table"][1])                            # the lamp hangs unlit from the tie beam over the table
    lx = min((HS.x(0.0) - 0.9, HS.x(0.0) + 0.9), key=lambda beam: abs(beam - lx))          # under the tie beam nearest the table (roof): 0.3 m beside it,
    b.tube(Mm["iron"], (lx, ly, EAVE - 0.13), (lx, ly, EAVE - 0.6), 0.01, n=4)                # its chain went up to nothing
    b.tube(Mm["iron"], (lx, ly, EAVE - 0.85), (lx, ly, EAVE - 0.6), 0.09, n=6, r2=0.06)
    b.sphere(Mm["glass"], (lx, ly, EAVE - 0.75), 0.07)


def build(M, reveal, frame_w):
    """The hut (`frame_w`, the row's painted window frame, is not used: the hut's frames are its own, of the wall's tone)."""
    Mm = materials(M)
    walls(Mm, reveal)
    faces(Mm, reveal)
    b = kit.Builder(Matrix.Identity(4))
    roof(b, Mm)
    flue(b, Mm)
    room(b, Mm)
    b.objects("hut_A")
