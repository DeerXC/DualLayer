"""The lock keeper's hut (DESIGN 8.1 P3, 8.2; island/solids/hut.py), beside the sea gate: one room of lime-washed walls on a plinth of rubble under a hip
roof, its door on the east side up two steps, a window by the door toward the pier and two toward the gate. A plain volume (DESIGN 6.12): the walls one
colour, the roof four smooth slopes of one middle value, the windows a hole with a stone sill; quiet trim of the wall's tone a step lighter (quoins, the
frames of the windows and the door), and one contrast of hue, a grey blue, on the shutters of the two south windows and the door; the detail is at the
door, at the eye's height (its frame, the step, the lamp).
Inside, the room of a man who lives alone at his work: his bed along the west wall, the stove and its flue in the north-east corner, the tide table
over the bed, a coil of rope and his oilskin on pegs, the high shelf on the north wall (P3); his table and supper are a prop of the finds.

In A the fair is on: the door stands open, the shutters are folded back, the lamp hangs unlit from the tie beam, the kettle is on the stove. In B twelve
years after the storm, the storm's sea stood `HUT_BOX tide` over the floor inside, and every thing obeys that line (DESIGN 3.9): what stood under it is
salted or gone (the bed's mattress, the oilskin that hung to the floor, the kettle; the stove rusted, the floor stained), what hung over it is still
there, grey (the tide table, the rope, the shelf). Outside its line is the harbour's (spec.ART harbour storm, over the quay), the line of every wall of the row.
The roof still stands, as P3 needs. He is still here: a lamp burns on the sill of the window by the door and the lamp over the door is lit
(q1.town_lamps), so the windows shine past the heap from the pier (DESIGN 10.6).

The walls are the plan's, hollow; the floor, the steps, the bed and the stove stand on the blocks of island/solids/hut.py, the same blocks the generator
keeps as the colliders, and the numbers are spec.HUT itself. What is only drawn stands against a wall or out of reach.
"""
import math
import random

from mathutils import Matrix, Vector

from island import spec
from island.solids import hut as HS

import kit

H = spec.HUT
BOX = spec.HUT_BOX
PAD = spec.QUAY_Z
FLOOR, EAVE, HALF, W = HS.FLOOR, HS.EAVE, HS.HALF, HS.WALL
D = H["d"]
TIDE = FLOOR + BOX["tide"]                                       # the storm's line inside (P3)
TIDE_OUT = PAD + spec.ART["harbour"]["storm"]                                    # and outside, the harbour's: the floor stands over the quay, the room filled higher
WASH = {"A": (0.82, 0.74, 0.64), "B": (0.70, 0.70, 0.66)}       # a warm lime of a middle value (the light gives the hue, 6.10); in B greyed by twelve winters
RUBBLE = {"A": (0.56, 0.52, 0.46), "B": (0.46, 0.43, 0.38)}     # the plinth; in B under the line, stained
ROOF = {"A": (0.68, 0.45, 0.35), "B": (0.58, 0.45, 0.39)}       # terracotta of a middle value, one mass (6.12); in B weathered
ROOF_UNDER = (0.58, 0.42, 0.34)                                  # the underside of the eave, a little darker than the slopes, not the darkest thing
RIDGE = (0.74, 0.54, 0.44)                                       # the ridge's caps, a little lighter: the one line on the roof
TRIM = (0.42, 0.54, 0.62)                                        # the one contrast of hue: a grey blue across from the warm lime, about 0.2 under its value (6.12);
                                                                 # one colour for both moments, as on the row: the palette fits B from it
FRAME = 0.08                                                     # the flat frame round a window, of the wall's tone
QUOIN = (0.36, 0.22, 0.30)                                       # the quoins: the long and the short reach from a corner, the height of one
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
    """The hut's own: its wash and the tone of its trim (painted as the wall: wash_), the plinth, the roof, the contrast of hue (trim_), timber dry or soaked, rust, cloth, paper and the lit glass of B."""
    s = moment
    return dict(M, wash=kit.flat("wash_hut_" + s, WASH[s]), tone=kit.flat("wash_hut_tone_" + s, kit.lighter(WASH[s])), rubble=kit.flat("rubble_hut_" + s, RUBBLE[s]),
                roof=kit.flat("tile_hut_" + s, ROOF[s]), roof_under=kit.flat("roof_under_hut", ROOF_UNDER, both=True), ridge=kit.flat("tile_hut_ridge", RIDGE),
                trim=kit.flat("trim_hut_" + s, TRIM),
                timber=kit.flat("timber_hut_" + s, TIMBER if s == "A" else TIMBER_B), rust=kit.flat("iron_hut_rust_" + s, RUST),
                rug=kit.flat("cloth_hut_rug", (0.40, 0.22, 0.19)), rug_edge=kit.flat("cloth_hut_rug_edge", (0.38, 0.32, 0.26)),
                blanket=kit.flat("cloth_hut_blanket", BLANKET), oilskin=kit.flat("cloth_hut_oilskin", OILSKIN),
                chart=kit.flat("cloth_hut_chart_" + s, CHART[s]), rope_b=kit.flat("rope_hut_" + s, ROPE_B),
                lit=kit.flat("lamp_glass_hut", LAMP_LIT), tide=kit.flat("base_hut_tide_" + s, (0.50, 0.50, 0.47)))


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


def plinth(b, Mm, half, door):
    """The plinth: one block a little proud of the wall from the quay to `plinth` over the floor, broken by the door (6.12: a plain band, not stones)."""
    top = FLOOR + H["plinth"]
    for a, c in ([(-half - 0.05, door[0]), (door[1], half + 0.05)] if door else [(-half - 0.05, half + 0.05)]):
        b.box(Mm["rubble"], a, c, -0.05, 0.0, PAD - 0.05, top)


def window(b, Mm, u, z, w, h, reveal, state, ajar=None):
    """A window: its glass at the back of the hole parted in four by a plain casing, a stone sill, a flat frame of the wall's tone, and two flat plank
    leaves (`state` 'open' folded back on the wall, 'shut' in the hole, or None). `ajar` (a random.Random): the window stands open, its glazed
    leaves swung into the room (kit.casement_ajar)."""
    if ajar is not None:
        kit.casement_ajar(b, Mm, u, z, w, h, reveal, ajar)
    else:
        b.box(Mm["glass"], u - w / 2, u + w / 2, reveal - 0.02, reveal + 0.02, z, z + h)
        b.box(Mm["casing"], u - 0.03, u + 0.03, reveal - 0.06, reveal - 0.02, z, z + h)
        b.box(Mm["casing"], u - w / 2, u + w / 2, reveal - 0.06, reveal - 0.02, z + h * 0.6 - 0.03, z + h * 0.6 + 0.03)
    b.box(Mm["stone"], u - w / 2 - 0.08, u + w / 2 + 0.08, -0.07, reveal, z - 0.07, z)
    for (u0, u1, z0, z1) in ((u - w / 2 - FRAME, u - w / 2, z, z + h), (u + w / 2, u + w / 2 + FRAME, z, z + h), (u - w / 2 - FRAME, u + w / 2 + FRAME, z + h, z + h + FRAME)):
        b.box(Mm["tone"], u0, u1, -0.008, 0.0, z0, z1)
    for side in (-1, 1):
        if state == "open":
            b.box(Mm["trim"], *sorted((u + side * (w / 2 + FRAME), u + side * (w + FRAME))), -0.05, -0.01, z, z + h)
        elif state == "shut":
            b.box(Mm["trim"], *sorted((u, u + side * w / 2)), reveal - 0.12, reveal - 0.08, z, z + h)


def door_lamp(b, Mm, u, g):
    """The lamp over the door: a straight iron arm out of the wall and the lantern under its end, its globe at g (the light of q1.town_lamps)."""
    out = H["lamp"][1]
    b.box(Mm["iron"], u - 0.02, u + 0.02, -out, 0.0, g + 0.2, g + 0.24)
    b.tube(Mm["iron"], (u, -out, g - 0.1), (u, -out, g + 0.2), 0.12, n=6, r2=0.07)
    b.sphere(Mm["paint"], (u, -out, g), 0.08)


def faces(Mm, moment, rng, reveal):
    """Each wall's face: the plinth, the windows (shutters on the south ones only: the east one, lit in B, stays clear), the quoins at its two corners,
    the storm's line in B, and at the door its frame, sill, step, lamp and leaf."""
    for name, frame in frames().items():
        b = kit.Builder(frame)
        half = HALF if name in ("south", "north") else D / 2
        wins, door = openings(name)
        plinth(b, Mm, half, door)
        for k, (u, z, h, w) in enumerate(wins):
            if name == "east":
                state = None
            else:
                state = "open" if moment == "A" else ("shut" if k == 0 else None)     # B: one shut, one gone
            window(b, dict(Mm, glass=Mm["lit"]) if moment == "B" else Mm, u, z, w, h, reveal, state,
                   ajar=random.Random(k + 11) if moment == "A" and state == "open" else None)       # A: the keeper is in, his south windows stand open
        for s in (-1, 1):                                                                          # the quoins, long and short in turn, plinth to eave
            z, k = FLOOR + H["plinth"] + 0.04, 0
            while z + QUOIN[2] < EAVE - 0.1:
                reach = QUOIN[k % 2]
                b.box(Mm["tone"], min(s * half, s * (half - reach)), max(s * half, s * (half - reach)), -0.012, 0.0, z, z + QUOIN[2])
                z += QUOIN[2] + 0.04
                k += 1
        if moment == "B":
            spans = [(-half, door[0]), (door[1], half)] if door else [(-half, half)]
            for a, c in spans:                                                                     # over the plinth a band of damp, its top a little uneven
                u = a
                while u < c - 1e-3:
                    u1 = min(u + rng.uniform(0.6, 1.2), c)
                    t = TIDE_OUT + rng.uniform(-0.03, 0.03)
                    b.box(Mm["tide"], u, u1, -0.004, 0.0, FLOOR + H["plinth"], t - 0.02)
                    b.box(Mm["base_tide"], u, u1, -0.006, 0.0, t - 0.02, t)
                    u = u1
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
            if moment == "A":                                                                      # the door open, swung in against the north jamb
                leaf = Matrix.Translation((d1 - 0.03, W + (d1 - d0) / 2 - 0.02, FLOOR + H["door_h"] / 2)) @ Matrix.Rotation(math.pi / 2, 4, "Z")
                b.cube(Mm["trim"], leaf, (d1 - d0 - 0.04, 0.05, H["door_h"] - 0.04))
            else:                                                                                  # ajar, its paint gone, hanging a little
                turn, L = 0.9, d1 - d0 - 0.06                                                     # swung in from its hinge on the north jamb
                leaf = (Matrix.Translation((d1 - math.cos(turn) * L / 2, W + 0.03 + math.sin(turn) * L / 2, FLOOR + H["door_h"] / 2 - 0.02))
                        @ Matrix.Rotation(math.pi - turn, 4, "Z") @ Matrix.Rotation(0.02, 4, "Y"))
                b.cube(Mm["timber"], leaf, (L, 0.05, H["door_h"] - 0.08))
        b.objects("hut_%s_face_%s" % (name, moment), moment=moment)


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
    bed, stove, cup, chest = HS.furniture()
    # his cupboard, as tall as the door: a plinth, the body, a cornice, two doors, a jug and a basket on top; B: stained under the line, a door hangs open
    b.box(timber, cup.x0, cup.x1 + 0.03, cup.y0 - 0.03, cup.y1 + 0.03, cup.z0, cup.z0 + 0.12)
    b.box(Mm["door"], cup.x0, cup.x1, cup.y0, cup.y1, cup.z0 + 0.12, cup.z1 - 0.08)
    b.box(timber, cup.x0, cup.x1 + 0.05, cup.y0 - 0.05, cup.y1 + 0.05, cup.z1 - 0.08, cup.z1)
    cm = (cup.y0 + cup.y1) / 2
    for k, (a, c) in enumerate(((cup.y0 + 0.06, cm - 0.015), (cm + 0.015, cup.y1 - 0.06))):
        if moment == "B" and k == 0:
            b.box(timber, cup.x1, cup.x1 + 0.4, a, a + 0.02, cup.z0 + 0.2, cup.z1 - 0.16)
        else:
            b.box(timber, cup.x1, cup.x1 + 0.02, a, c, cup.z0 + 0.2, cup.z1 - 0.16)
    if moment == "A":
        b.tube(Mm["cloth_white"], (cup.x0 + 0.28, cup.y0 + 0.3, cup.z1), (cup.x0 + 0.28, cup.y0 + 0.3, cup.z1 + 0.3), 0.12, n=8, r2=0.07)
        b.tube(Mm["rope"], (cup.x0 + 0.28, cup.y1 - 0.3, cup.z1), (cup.x0 + 0.28, cup.y1 - 0.3, cup.z1 + 0.22), 0.16, n=8, r2=0.2)
    else:
        b.box(Mm["base_tide"], cup.x1 + 0.02, cup.x1 + 0.024, cm, cup.y1, cup.z0 + 0.12, TIDE)
    # his sea chest under the window: the box, a lid with iron bands (B: the lid thrown back against the wall)
    b.box(timber, chest.x0, chest.x1, chest.y0, chest.y1, chest.z0, chest.z1 - 0.07)
    if moment == "A":
        b.box(Mm["door"], chest.x0 - 0.015, chest.x1 + 0.015, chest.y0, chest.y1 + 0.015, chest.z1 - 0.07, chest.z1)
    else:
        b.box(Mm["door"], chest.x0 - 0.015, chest.x1 + 0.015, chest.y0, chest.y0 + 0.06, chest.z1 - 0.07, chest.z1 + 0.42)
    for t in (chest.x0 + 0.15, chest.x1 - 0.2):
        b.box(Mm["iron"] if moment == "A" else Mm["rust"], t, t + 0.05, chest.y0, chest.y1 + 0.017, chest.z0 + 0.02, chest.z1 - 0.07)
    b.box(timber, bed.x0, bed.x1, bed.y0, bed.y0 + 0.06, bed.z0, bed.z1 + 0.1)                     # the bed's foot board; its head board stands high
    b.box(timber, bed.x0, bed.x1, bed.y1 - 0.06, bed.y1, bed.z1 + 0.25, bed.z1 + 0.6)
    if moment == "A":                                                                              # A: a rug under the table, wood stacked by the stove, pans over it
        tu, tv = BOX["table"][0] - 0.4, BOX["table"][1]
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
        lx, ly = HS.x(BOX["table"][0] - 0.5) - 0.4, HS.y(BOX["table"][1])
        lx = min((HS.x(0.0) - 0.9, HS.x(0.0) + 0.9), key=lambda beam: abs(beam - lx))          # under the tie beam nearest the table (roof): 0.3 m beside it,
        b.tube(Mm["iron"], (lx, ly, EAVE - 0.13), (lx, ly, EAVE - 0.6), 0.01, n=4)                # its chain went up to nothing
        b.tube(Mm["iron"], (lx, ly, EAVE - 0.85), (lx, ly, EAVE - 0.6), 0.09, n=6, r2=0.06)
        b.sphere(Mm["glass"], (lx, ly, EAVE - 0.75), 0.07)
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
    """Both moments of the hut (`frame_w`, the row's painted window frame, is not used: the hut's frames are its own, of the wall's tone)."""
    rng = random.Random(71)
    for moment in ("A", "B"):
        Mm = materials(M, moment)
        walls(Mm, moment, reveal)
        faces(Mm, moment, random.Random(rng.random()), reveal)
        b = kit.Builder(Matrix.Identity(4))
        roof(b, Mm)
        flue(b, Mm, moment)
        room(b, Mm, moment, random.Random(79))
        b.objects("hut_" + moment, moment=moment)
