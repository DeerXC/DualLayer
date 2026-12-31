"""The lock keeper's hut (DESIGN 8.8; island/solids/hut.py), beside the sea gate: one room of lime-washed walls on a plinth of rubble under a hip
roof, its door on the east side up two steps, a window by the door toward the pier and two toward the gate. A plain volume (DESIGN 6.12) in the colours of
spec.QUAY_LOOK: a cream wall, a brick roof of four smooth slopes at 40 degrees, windows of white panes on stone sills; the mouldings of the plain houses
(quoins, the painted shadow under the eave and a cornice) and the frames of the windows and the door a step lighter, and one contrast of hue, a blue, on
the shutters of the two south windows and the door; the detail is at the door, at the eye's height (its frame, the step, the lamp).
Inside, the room of a man who lives alone at his work: his bed along the west wall, the stove and its flue on the north wall, the tide table
over the bed, his oilskin on a peg between the windows, his cupboard and his sea chest; his table and supper are a prop of the finds.

The fair is on: the door stands open, the shutters are folded back, the lamp hangs unlit from the ridge over the table, the kettle is on the stove.

The walls are the plan's, hollow; the floor, the steps, the bed and the stove stand on the blocks of island/solids/hut.py, the same blocks the generator
keeps as the colliders, and the numbers are spec.HUT itself. What is only drawn stands against a wall or out of reach.
"""
import math

from mathutils import Matrix, Vector

from island import furniture as F
from island import spec
from island.solids import hut as HS

import furnish
import kit
import planhouse

H = spec.HUT
TABLE = spec.HUT["table"]
PAD = spec.QUAY_Z
FLOOR, EAVE, HALF, W = HS.FLOOR, HS.EAVE, HS.HALF, HS.WALL
D = H["d"]
WASH, TILE, TRIM, _SHUTTERS = planhouse.quay_look("hut")        # a cream lime wall, a brick roof, grey blue shutters and door (spec.QUAY_LOOK, DESIGN 6.12)
PL = spec.PLAIN
RUBBLE = (0.56, 0.52, 0.46)                                      # the plinth
FRAME = 0.08                                                     # the flat frame round a window, of the wall's tone
TIMBER = (0.46, 0.35, 0.25)
WOOD = F.Wood((0.42, 0.30, 0.20), (0.56, 0.41, 0.27))
PAINT = (0.24, 0.34, 0.42)                                       # the blue of his door, indoors: the cupboard's panels, the lamp, the kettle
BLANKET, STRIPE = (0.42, 0.24, 0.20), (0.74, 0.66, 0.52)
RUG = ((0.36, 0.42, 0.46), (0.66, 0.60, 0.48))                   # its field, its border
WHEEL = (0.62, 0.28, 0.20)
OILSKIN = (0.68, 0.50, 0.10)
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
                under=kit.flat("timber_hut_under", (0.20, 0.15, 0.11)), lid=kit.flat("timber_hut_lid", WOOD.board),
                board=kit.flat("trim_hut_board", PAINT), wheel=kit.flat("trim_hut_wheel", WHEEL), chart=kit.flat("cloth_hut_chart_A", CHART), ink=kit.flat("cloth_hut_ink", (0.34, 0.38, 0.42)))


# ---------------------------------------------------------------------------------------------------- the walls
def walls(Mm):
    """The plan's four walls, hollow, the door cut through the east one and the windows into the south and east ones."""
    fronts = frames()

    def cut(u, z, h, w):
        return (Matrix.Translation((u, (W - 0.3) / 2, z + h / 2)) @ Matrix.Diagonal((w, W + 0.7, h, 1)), 0.0)

    z0 = PAD - 0.3
    for name in ("south", "north", "east", "west"):
        wins, door = openings(name)
        cuts = [cut(*wn) for wn in wins]
        if door:
            top = FLOOR + H["door_h"]
            cuts.append((Matrix.Translation(((door[0] + door[1]) / 2, W / 2, (FLOOR + top) / 2)) @ Matrix.Diagonal((door[1] - door[0], W + 1.0, top - FLOOR, 1)), 0.0))
        half = HALF if name in ("south", "north") else D / 2 - W
        kit.cut_block("hut_%s_A" % name, Mm["wash"], fronts[name], -half, half, 0.0, W, z0, EAVE, cuts)


def plinth(b, Mm, half, door):
    """The plinth: one block a little proud of the wall from the quay to `plinth` over the floor, broken by the door (6.12: a plain band, not stones)."""
    top = FLOOR + H["plinth"]
    for a, c in ([(-half - 0.05, door[0]), (door[1], half + 0.05)] if door else [(-half - 0.05, half + 0.05)]):
        b.box(Mm["rubble"], a, c, -0.05, 0.0, PAD - 0.05, top)


def window(b, Mm, u, z, w, h, reveal, state):
    """A window: its glass of many panes in white bars at the back of the hole (planhouse.panes), a stone sill, a flat frame of the wall's tone, and two
    flat plank leaves (`state` 'open' folded back on the wall, 'shut' in the hole, or None)."""
    planhouse.panes(b, Mm, u, z, w, h, reveal - 0.04, clear=True)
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
            leaf = Matrix.Translation((d1 + (d1 - d0) / 2 + 0.01, W + 0.05, FLOOR + H["door_h"] / 2))      # the door open, folded back on the wall: square to it, it hid half the room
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
    px, py = HS.x((u0 + u1) / 2), HS.y(v1 - 0.10)                 # at the back of the plate, clear of its two rings
    iron = Mm["iron_grey"]
    b.tube(iron, (px, py, FLOOR + h), (px, py, FLOOR + h + 0.04), 0.095, n=16)
    b.tube(iron, (px, py, FLOOR + h), (px, py, EAVE + H["rise"] + 0.3), 0.07, n=10)
    b.tube(iron, (px, py, EAVE + H["rise"] + 0.3), (px, py, EAVE + H["rise"] + 0.42), 0.16, n=10, r2=0.02)


# ---------------------------------------------------------------------------------------------------- inside
def room(b, Mm):
    """The floor of planks and the things of the room on their solids, from the island's one set of furniture (island/furniture.py). Returns the materials to draw smooth."""
    pen = furnish.Pen(b, "hut", (0.0, 0.0, 0.0))
    e = HALF - W
    timber = Mm["timber"]
    b.box(Mm["under"], HS.x(-e), HS.x(e), HS.y(W), HS.y(D - W), FLOOR - 0.03, FLOOR + 0.004)       # (what a joint between two planks shows)
    u = -e
    while u < e - 1e-3:                                            # the floor, boards along v
        b.box(timber, HS.x(u) + 0.002, HS.x(min(u + 0.24, e)) - 0.002, HS.y(W), HS.y(D - W), FLOOR - 0.02, FLOOR + 0.012)
        u += 0.24
    bed, stove, cup, chest = HS.furniture()

    def of(k, ang):
        """The frame of a piece that fills the block `k`, its front turned by `ang`, and its size: wide, deep, high."""
        size = (k.x1 - k.x0, k.y1 - k.y0) if ang == 0.0 else (k.y1 - k.y0, k.x1 - k.x0)
        return pen.sub((k.x0 + k.x1) / 2, (k.y0 + k.y1) / 2, k.z0 + 0.012, ang), (*size, k.z1 - k.z0)

    at, size = of(bed, -math.pi / 2)                               # the bed along the west wall, its head to the north, the tide table over it
    F.iron_bed(at, *size, F.IRON, BLANKET, STRIPE)
    wx, cy = HS.x(-e), (bed.y0 + bed.y1) / 2
    with b.hung(-1.0, 0.0, 0.0):
        b.box(Mm["board"], wx, wx + 0.012, cy - 0.46, cy + 0.46, FLOOR + 1.26, FLOOR + 2.06)
        b.box(Mm["chart"], wx + 0.012, wx + 0.02, cy - 0.41, cy + 0.41, FLOOR + 1.31, FLOOR + 2.01)
        for k in range(6):                                             # its lines, a column for each half of the month
            for v0 in (cy - 0.35, cy + 0.04):
                b.box(Mm["ink"], wx + 0.02, wx + 0.022, v0, v0 + 0.31, FLOOR + 1.40 + 0.085 * k, FLOOR + 1.425 + 0.085 * k)
    at, size = of(cup, math.pi / 2)
    F.cupboard(at, *size, WOOD, PAINT)
    # his sea chest under the window: the box, a lid with iron bands
    b.box(timber, chest.x0, chest.x1, chest.y0, chest.y1, chest.z0, chest.z1 - 0.07)
    b.box(Mm["lid"], chest.x0 - 0.015, chest.x1 + 0.015, chest.y0, chest.y1 + 0.015, chest.z1 - 0.07, chest.z1)
    for t in (chest.x0 + 0.15, chest.x1 - 0.2):
        b.box(Mm["iron"], t, t + 0.05, chest.y0, chest.y1 + 0.017, chest.z0 + 0.02, chest.z1 - 0.07)
    F.rug(pen.sub(HS.x(TABLE[0]), HS.y(TABLE[1]), FLOOR + 0.012), 2.3, 1.7, *RUG)
    at, size = of(stove, 0.0)
    F.stove(at, *size)
    F.kettle(at.sub(-0.13, -0.10, size[2], 2.4), PAINT)
    for k in range(5):                                             # the wood for the evening beside it
        lay, n = divmod(k, 3)
        v = stove.y0 + 0.14 + 0.16 * n + 0.08 * lay
        b.tube(timber, (stove.x0 - 0.62, v, FLOOR + 0.085 + 0.14 * lay), (stove.x0 - 0.14, v, FLOOR + 0.085 + 0.14 * lay), 0.075, n=12)
    hung = pen.sub(HS.x(-0.1), HS.y(W), FLOOR + 1.72, math.pi)                                     # his oilskin between the south windows
    F.pegs(hung, ((-0.16, 0.0), (0.16, 0.0)), WOOD)
    F.coat(hung.sub(0.16, -0.05, 0.0), 1.0, 0.46, OILSKIN, "trim")
    crank = [hung.pt(-0.16, -0.06, w) for w in (0.03, -0.42)]            # on the other peg the crank of the sea gate, which is his work
    for p, q, r in ((crank[0], crank[1], 0.022), (crank[1], hung.pt(-0.38, -0.06, -0.42), 0.022), (hung.pt(-0.38, -0.06, -0.42), hung.pt(-0.38, -0.06, -0.62), 0.03)):
        b.tube(Mm["iron"], p, q, r, n=12)
    gx, gy, gz, gr = stove.x0 - 1.15, HS.y(D - W), FLOOR + 1.50, 0.46  # the hand wheel of the gate before this one, on two hooks of the north wall, which was bare from the door
    rim = [(gx + gr * math.cos(math.pi * k / 16), gy - 0.07, gz + gr * math.sin(math.pi * k / 16)) for k in range(33)]
    for p, q in zip(rim, rim[1:]):
        b.tube(Mm["wheel"], p, q, 0.036, n=10)
    for k in range(6):
        a = math.pi * (k + 0.5) / 3
        b.tube(Mm["wheel"], (gx, gy - 0.07, gz), (gx + gr * math.cos(a), gy - 0.07, gz + gr * math.sin(a)), 0.024, n=10)
    b.tube(Mm["iron"], (gx, gy - 0.13, gz), (gx, gy, gz), 0.075, n=16)
    for s in (-0.24, 0.24):
        b.box(Mm["iron"], gx + s - 0.015, gx + s + 0.015, gy - 0.12, gy, gz + 0.33, gz + 0.36)
    ridge = EAVE + H["rise"]                                       # the lamp hangs from the ridge over the table
    F.lamp(pen.sub(HS.x(TABLE[0]), HS.y(TABLE[1]), ridge), ridge - FLOOR - 1.95, PAINT)
    return furnish.round_names(pen)


def build(M, reveal, frame_w):
    """The hut (`frame_w`, the row's painted window frame, is not used: the hut's frames are its own, of the wall's tone)."""
    Mm = materials(M)
    walls(Mm)
    faces(Mm, reveal)
    b = kit.Builder(Matrix.Identity(4))
    roof(b, Mm)
    flue(b, Mm)
    smooth = room(b, Mm)
    b.objects("hut_A", smooth=smooth)
