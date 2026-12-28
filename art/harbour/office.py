"""The harbour office (DESIGN 8.8; island/parts/harbour.py office), the one civic building of the quay: a pale block of two floors under a roof whose
ridge runs along the quay, its door on the quay and, 4.0 m up, the loading door of the upper room on a stone landing under a tiled hood. The landing is
plain stone. A stone stair hangs on the front up to the landing, an iron screen beside its foot; the gate and the upper door are things of the town file, locked
by day and blown open in the storm night (island/parts/radio_room.py). The door of the ground floor stands open and the shutters are folded back.

Its look follows DESIGN 6.12 in the colours of spec.QUAY_LOOK: a mint wall with the mouldings of the plain houses (a light stone base course, a string
course at the upper floor, quoins, a cornice over the painted shadow of the eave), windows of white panes on stone sills, the grey teal of the doors,
the shutters and the sign, and a slate roof of two smooth slopes at 40 degrees with an edge and a lighter ridge cap. The tiled hood, the landing and
the stair keep their detail: the player stands on and under them.

The plan's solids stay the colliders (world.objects keeps them under the art): the walls are the plan's walls, 0.4 m thick, so the rooms are hollow and
walked; the landing, its corbels, the treads, the doors, the floor of the upper room, the desk and the furniture of the two rooms (rooms()) stand on the
solids of island/solids/office.py, the same blocks the generator emits as the colliders, and the numbers are spec.OFFICE itself. What is only drawn
(a chair, a lamp, the ledgers) is small or stands against a wall.
"""
import math
import random

from mathutils import Matrix, Vector

from island import spec
from island.parts import radio_room as RR
from island.solids import office as OS
from island.solids import parts as SP

import kit
import parts as P
import planhouse

O = spec.OFFICE
PL = spec.PLAIN
PAD = spec.QUAY_Z
WASH, TILE, TRIM, _SHUTTERS = planhouse.quay_look("office")       # its mint wall, slate roof and teal doors and shutters (spec.QUAY_LOOK, DESIGN 6.12)
# the rooms: the furniture; paper; the ledgers' spines; the lifebelt; the lit glass of the one lamp
# the rooms are of one family of colour, warm wood under a cream wall, and have one accent, the teal of the office's doors: it marks what the room is for (the radio's place)
WOOD_IN = (0.62, 0.40, 0.21)                                      # what stands in the room
WOOD_DARK = (0.42, 0.25, 0.14)                                    # its frame: beams, panels of the wall, plinths and cornices
FLOOR = (0.72, 0.52, 0.31)                                        # the planks, lighter than what stands on them
LINING = (0.97, 0.88, 0.74)
ACCENT = (0.18, 0.43, 0.43)
HATCH = dict(x=((0.02, 1.02), (2.70, 3.58)), v=(0.15, 0.50), open=100.0)      # the roof lights, over the floor and over the table: x of each, from and to of the way up the front slope, degrees a lid stands open
PANEL = 0.86                                                      # UNITS: metres: how high the wood on the walls of the upper room is
PAPER = (0.98, 0.92, 0.72)
CHART = (0.95, 0.86, 0.62)                                        # the chart of the harbour on the north wall: its paper (the land) and its sea
CHART_SEA = (0.50, 0.68, 0.68)
SPINES = ((0.52, 0.24, 0.16), (0.44, 0.30, 0.20), (0.68, 0.50, 0.28), ACCENT)      # the last one stands in few places
ROW = (0, 0, 1, 1, 2)                                             # what a set of ledgers is bound in, by chance: never the accent
BELT = ((0.78, 0.24, 0.18), (0.92, 0.90, 0.84))
LIT = (0.98, 0.80, 0.50)
RUG = (ACCENT, (0.80, 0.70, 0.52))                                # the rug under the radio's table: field, border
RUG_WARM = (0.64, 0.33, 0.18)                                     # ... and the field of the one before the press
NAVY = (0.16, 0.27, 0.46)        # the field of the shield and of the board over the door: a step the mint wall does not have
BRASS = (0.72, 0.56, 0.24)
RADIO, RADIO_PANEL = (0.24, 0.46, 0.44), (0.80, 0.76, 0.60)                # the radio's enamel, and its panel a step lighter


def frames():
    """The frame of each wall, u along its outer face, v into the wall, z over the sea (the kit's frame of a front): south (the front), east, north, west."""
    x0, x1, y0, d = O["x0"], O["x1"], O["y0"], O["depth"]
    xm, ym = (x0 + x1) / 2, y0 + d / 2
    return dict(south=Matrix.Translation((xm, y0, 0.0)),
                east=Matrix.Translation((x1, ym, 0.0)) @ Matrix.Rotation(math.pi / 2, 4, "Z"),
                north=Matrix.Translation((xm, y0 + d, 0.0)) @ Matrix.Rotation(math.pi, 4, "Z"),
                west=Matrix.Translation((x0, ym, 0.0)) @ Matrix.Rotation(-math.pi / 2, 4, "Z"))


def side_windows(name):
    """The windows of the walls the plan only paints (harbour.office windows: two floors): (u, sill, height) in the wall's frame, as tall as the front's. None on
    the west, which stands 0.3 m from the corner house, and none on the north, which holds the bank (spec.OFFICE shelves)."""
    rows = dict(east=(-2.4, 0.0, 2.4), north=(), west=())[name]
    return [(u, z, h) for (z, h) in ((PAD + 0.9, 1.6), (PAD + O["sill"] + 1.0, 1.4)) for u in rows]


def shelves():
    """The shelves of the north wall (spec.OFFICE shelves): (u, from, high, how far into the wall), u from the middle of the house: the same in the frame of the
    front and of the back."""
    return [(u, PAD + floor + z, h, into) for (floor, z, h, into) in O["shelves"]["floors"] for u in O["shelves"]["at"]]


def treads():
    """The treads of the stair (OS.stair_treads): (u from, u to, top z) in the front's frame, from the foot to the landing."""
    xm = (O["x0"] + O["x1"]) / 2
    return [(a - xm, b - xm, top) for a, b, top in OS.stair_treads()]


def front(blk, xm):
    """A block of the solids in the front's frame: (u0, u1, v0, v1, z0, z1), v out of the wall negative."""
    return (blk.x0 - xm, blk.x1 - xm, blk.y0 - O["y0"], blk.y1 - O["y0"], blk.z0, blk.z1)


def landing(b, Mm, xm, sill):
    """The stone landing on its corbels (the plan's blocks) and the tiled hood over the door: parts of the library."""
    P.landing(b, Mm, front(OS.landing()[0], xm), [xc - xm for xc in SP.corbel_us(O["landing"])], sill)
    H = O["hood"]
    P.hood(b, Mm, H["x"][0] - xm, H["x"][1] - xm, sill + H["z"], H["out"], math.radians(H["pitch"]), H["t"])


def stair(b, Mm, xm):
    """The stair, its rail and the fixed screen beside its gate: parts of the library. The gate's leaf and the upper door move, so they are things of the town file
    (island/parts/radio_room.py)."""
    T = treads()
    st, rh = O["stair"], O["rail"]["h"]
    out = st["out"]
    la, lb = O["landing"]["x"][0] - xm, O["landing"]["x"][1] - xm
    lv, sill = -O["landing"]["out"] + 0.025, PAD + O["sill"]
    P.stair(b, Mm, st, T)
    v = -out + 0.025
    P.railing(b, Mm, [(T[k][0] + 0.06, v, T[k][2]) for k in range(0, len(T), 3)],                         # the stair's: a post on every third tread
              [((T[0][0] + 0.06, v, T[0][2]), (T[-1][1], v, T[-1][2]))], rh)
    P.railing(b, Mm, [(la + (lb - la) * k / 4, lv, sill) for k in range(5)],                              # the landing's, and its end over the stair
              [((la, lv, sill), (lb, lv, sill)), ((la + 0.025, lv, sill), (la + 0.025, -out, sill))], rh)
    foot, top = st["foot"] - xm, PAD + O["gate"]["h"]
    P.gate(b, Mm, ((foot, v), (T[O["gate"]["screen"] - 1][1], v)), PAD, top)                                # the screen along the first treads


def radio(b, Mm, z1, xm):
    """The radio on the table (spec.OFFICE radio), its face to the south: a case of enamelled steel on four feet, the panel, the ring of the dial and the slot of the scale (what
    shines in them is the thing `radio`), the cloth of the loudspeaker behind its slats, three knobs; the earphones and the microphone beside it, and the wire of the aerial up
    to the front wall, where its bracket is outside (spec.AERIAL lead)."""
    R = O["radio"]
    (a, c), (v0, v1), h = (R["x"][0] - xm, R["x"][1] - xm), R["v"], R["h"]
    case, panel, dark = Mm["radio"], Mm["radio_panel"], Mm["iron"]
    for u in (a + 0.05, c - 0.11):
        for v in (v0 + 0.04, v1 - 0.1):
            b.box(dark, u, u + 0.06, v, v + 0.06, z1, z1 + 0.03)
    b.box(case, a, c, v0, v1, z1 + 0.03, z1 + h - 0.03)
    b.box(case, a + 0.03, c - 0.03, v0 + 0.03, v1 - 0.03, z1 + h - 0.03, z1 + h)                           # its top a step in, the edge softened
    b.box(panel, a + 0.03, c - 0.03, v0 - 0.008, v0, z1 + 0.06, z1 + h - 0.05)
    dx, _dy, dz = RR.dial()
    b.tube(Mm["brass"], (dx - xm, v0, dz), (dx - xm, v0 - 0.022, dz), 0.125, n=20)
    su, sz = c - 0.30, z1 + 0.36
    b.box(dark, su - 0.215, su + 0.215, v0 - 0.012, v0 - 0.008, sz - 0.04, sz + 0.04)
    b.box(dark, su - 0.215, su + 0.02, v0 - 0.012, v0 - 0.008, z1 + 0.09, z1 + 0.29)                        # the loudspeaker
    for k in range(5):
        b.box(panel, su - 0.215, su + 0.02, v0 - 0.02, v0 - 0.012, z1 + 0.105 + 0.038 * k, z1 + 0.122 + 0.038 * k)
    for (u, z, r) in ((su + 0.09, z1 + 0.235, 0.028), (su + 0.175, z1 + 0.235, 0.028), (su + 0.132, z1 + 0.135, 0.045)):
        b.tube(dark, (u, v0 - 0.008, z), (u, v0 - 0.045, z), r, n=28)
        b.box(panel, u - 0.003, u + 0.003, v0 - 0.049, v0 - 0.045, z, z + 0.85 * r)                          # its pointer
    for k in range(4):                                                                                    # a row of switches under the scale
        su_ = su - 0.19 + 0.055 * k
        b.tube(dark, (su_, v0 - 0.008, z1 + 0.305), (su_, v0 - 0.03, z1 + 0.313), 0.007, n=6)
    for u in (a + 0.016, c - 0.016):                                                                      # a handle at each end of the face, a screw at each corner of the panel
        for z in (z1 + 0.17, z1 + 0.29):
            b.tube(Mm["iron_grey"], (u, v0, z), (u, v0 - 0.04, z), 0.0075, n=6)
        b.tube(Mm["iron_grey"], (u, v0 - 0.04, z1 + 0.16), (u, v0 - 0.04, z1 + 0.30), 0.0075, n=6)
    for u in (a + 0.05, c - 0.05):
        for z in (z1 + 0.08, z1 + h - 0.07):
            b.tube(dark, (u, v0 - 0.008, z), (u, v0 - 0.012, z), 0.0075, n=8)
    # the earphones lie before it, the microphone stands on its foot at the other end
    eu, ev = a - 0.02, v0 - 0.17
    for s in (-1, 1):
        b.tube(dark, (eu + 0.075 * s, ev, z1), (eu + 0.075 * s, ev, z1 + 0.035), 0.042, n=32)
    arc = [(eu + 0.075 * math.cos(t), ev + 0.13 * math.sin(t), z1 + 0.025) for t in (math.pi * k / 12 for k in range(13))]
    for p, q in zip(arc, arc[1:]):
        b.tube(Mm["iron_grey"], p, q, 0.009, n=8)
    mu, mv = c + 0.14, v0 + 0.02
    b.tube(dark, (mu, mv, z1), (mu, mv, z1 + 0.025), 0.06, n=32)
    b.tube(Mm["iron_grey"], (mu, mv, z1 + 0.025), (mu, mv - 0.01, z1 + 0.2), 0.009, n=12)
    b.tube(dark, (mu, mv + 0.012, z1 + 0.225), (mu, mv - 0.045, z1 + 0.24), 0.033, n=28)
    def cable(pts, r):                                                                                    # through its points in one curve
        line = [Vector(p) for p in pts]
        for _ in range(2):                                                                                # its corners cut twice
            line = line[:1] + [x for p, q in zip(line, line[1:]) for x in (p.lerp(q, 0.25), p.lerp(q, 0.75))] + line[-1:]
        for p, q in zip(line, line[1:]):
            b.tube(dark, p, q, r, n=5)
    cable([(eu + 0.115, ev, z1 + 0.012), (eu + 0.2, ev - 0.03, z1 + 0.006), (eu + 0.3, v0 - 0.08, z1 + 0.006), (eu + 0.33, v0 - 0.004, z1 + 0.05)], 0.004)
    cable([(mu, mv + 0.05, z1 + 0.012), (mu + 0.01, mv + 0.16, z1 + 0.006), (mu - 0.06, mv + 0.2, z1 + 0.006), (c, mv + 0.18, z1 + 0.07)], 0.004)
    lu, lz = spec.AERIAL["lead"][0] - xm, spec.AERIAL["lead"][2] - 0.1
    # the aerial's wire hangs along the slope of the roof and over the back of the case into it
    cable([(c - 0.1, v1 - 0.002, z1 + 0.3), (c - 0.1, v1 + 0.07, z1 + 0.36), (c - 0.09, v1 + 0.04, z1 + h + 0.12), (0.5 * (c + lu), 2.2, z1 + h + 0.22), (lu, 1.2, lz - 0.45), (lu, O["wall"], lz)], 0.006)
    b.box(Mm["iron_grey"], lu - 0.05, lu + 0.05, O["wall"], O["wall"] + 0.03, lz - 0.06, lz + 0.06)


def materials(M):
    """The office's own: its wash, the tone a step lighter (painted as the wall: wash_), the teal of the doors and shutters, the mouldings of the plain
    houses (planhouse.mouldings), the roof, and the things of its two rooms."""
    return dict(M, wash=kit.flat("wash_office_A", WASH), tone=kit.flat("wash_office_tone_A", kit.lighter(WASH)),
                trim=kit.flat("trim_office_A", TRIM), roof=kit.flat("tile_office_A", TILE),
                roof_under=kit.flat("roof_under_office", kit.ROOF_UNDER, both=True), ridge=kit.flat("tile_office_ridge_A", kit.lighter(TILE, 0.2)),
                **planhouse.mouldings("office_A", WASH),
                wood_in=kit.flat("indoor_office_wood_A", WOOD_IN), wood_dark=kit.flat("indoor_office_dark_A", WOOD_DARK), floor=[kit.flat("indoor_office_floor_%d_A" % k, tuple(c * s for c in FLOOR)) for k, s in enumerate((0.90, 0.97, 1.05))],
                lining=kit.flat("lining_office_A", LINING), panel=kit.flat("indoor_office_panel_A", WOOD_DARK), chart=kit.flat("office_chart_A", CHART), chart_sea=kit.flat("office_chart_sea", CHART_SEA),
                paper=kit.flat("office_paper_A", PAPER), lit=kit.flat("lamp_glass_office", LIT),
                rug=kit.flat("lining_office_rug_A", RUG[0]), rug_edge=kit.flat("lining_office_rug_edge_A", RUG[1]),
                navy=kit.flat("trim_office_navy_A", NAVY), globe=kit.flat("lining_office_globe_A", ACCENT), rug_warm=kit.flat("lining_office_rug_warm_A", RUG_WARM), brass=kit.flat("office_brass", BRASS),
                spines=[kit.flat("lining_office_spine_%d_A" % k, c) for k, c in enumerate(SPINES)],
                worn_spines=[[kit.flat("lining_office_spine_%d_%d_A" % (k, j), tuple(x * s for x in c)) for j, s in enumerate((0.84, 0.94, 1.06))] for k, c in enumerate(SPINES)],
                radio=kit.flat("trim_office_radio_A", RADIO), radio_panel=kit.flat("office_radio_panel_A", RADIO_PANEL),
                belt_red=kit.flat("office_belt_red_A", BELT[0]), belt_white=kit.flat("office_belt_white_A", BELT[1]))


def roof(b, Mm):
    """The roof on the plan's slopes (OS.roof) as one soft mass (6.12): each slope a slab a little over the plan's, its underside and its edges all round,
    a lighter cap along the ridge. No tiles: the eye sees this roof only from the quay, edge on, or from far."""
    t = 0.10                                                       # how far the slopes stand over the plan's faces
    lift, drop = Vector((0, 0, t)), Vector((0, 0, 0.01))
    slopes, _gables = OS.roof()
    v0, v1 = HATCH["v"]
    A, B, _C, D = (Vector(p) for p in slopes[0])
    on = lambda x, v: Vector((x, *((A + (D - A) * v).yz)))                 # the point of the front slope at x, the part v of the way from the eave to the ridge
    at = [A.x, *(x for hole in HATCH["x"] for x in hole), B.x]             # the slope between its holes, and under and over each
    parts = [(p, q, 0, 1) for p, q in zip(at[::2], at[1::2])] + [(*hole, *part) for hole in HATCH["x"] for part in ((0, v0), (v1, 1))]
    front = [[on(p, low), on(q, low), on(q, high), on(p, high)] for p, q, low, high in parts]
    for f in (*front, slopes[1]):
        f = [Vector(p) for p in f]
        b.quad(Mm["roof"], [p + lift for p in f])
        b.quad(Mm["roof_under"], [p - drop for p in reversed(f)])
        for p, q in zip(f, f[1:] + f[:1]):                         # counter-clockwise from above: each edge's face looks out
            b.quad(Mm["roof"], [p - drop, q - drop, q + lift, p + lift])
    x0, x1, ov = O["x0"], O["x1"], O["eave_out"]
    ym = O["y0"] + O["depth"] / 2
    top = slopes[0][2][2] + t
    b.box(Mm["ridge"], x0 - ov - 0.05, x1 + ov + 0.05, ym - 0.12, ym + 0.12, top - 0.06, top + 0.08)


def hatch(b, Mm, x0, x1):
    """A roof light (HATCH) from x0 to x1: a kerb round its hole in the front slope and its lid of two panes thrown open on the hinge at its upper edge. WHY open: a pane
    throws a shadow like a tile, and what it is for is the sun of noon on the table."""
    A, _B, _C, D = (Vector(p) for p in OS.roof()[0][0])
    pitch, (v0, v1) = math.radians(O["pitch"]), HATCH["v"]
    at = lambda v: A + (D - A) * v
    low, high, xm = at(v0), at(v1), (x0 + x1) / 2
    long, wide, t = (high - low).length, x1 - x0, 0.07
    m = Matrix.Translation((xm, *((low + high) / 2).yz)) @ Matrix.Rotation(pitch, 4, "X")
    for u, v, su, sv in ((-wide / 2, 0, t, long + t), (wide / 2, 0, t, long + t), (0, -long / 2, wide + t, t), (0, long / 2, wide + t, t)):
        b.cube(Mm["frame"], m @ Matrix.Translation((u, v, 0.06)), (su, sv, 0.34))
    lid = Matrix.Translation((xm, *high.yz)) @ Matrix.Rotation(pitch - math.radians(HATCH["open"]), 4, "X") @ Matrix.Translation((0, -long / 2, 0.24))
    for u, v, su, sv in ((-wide / 2, 0, t, long + t), (0, 0, 0.05, long), (wide / 2, 0, t, long + t), (0, -long / 2, wide + t, t), (0, long / 2, wide + t, t)):
        b.cube(Mm["frame"], lid @ Matrix.Translation((u, v, 0)), (su, sv, 0.05))
    b.cube(Mm["glass"], lid, (wide, long, 0.02))


def lookout(b, Mm, eave):
    """The lookout over the front eave (spec.OFFICE lookout), in the front's frame: a boarded foot that comes out of the slope, four posts with a rail, open to all sides, and in it
    the signal lamp of the harbour; a pointed roof of the house's tile, a vane in the shape of an arrow. Open and not glazed: the game's glass is a mirror, and the lamp in it
    would not be seen from the quay."""
    L = O["lookout"]
    u, v, h = L["x"] - (O["x0"] + O["x1"]) / 2, L["v"], L["half"]
    z0, zf, ze, zp = eave, eave + L["floor"], eave + L["eave"], eave + L["point"]
    b.box(Mm["frame"], u - h, u + h, v - h, v + h, z0, zf)
    for z in (zf - 0.09, ze - 0.12):
        b.box(Mm["trim"], u - h - 0.05, u + h + 0.05, v - h - 0.05, v + h + 0.05, z, z + 0.1)
    n = 7
    for k in range(1, n):                                                       # the joints of the boards of its foot, toward the quay and the square
        s = u - h + 2 * h * k / n
        for face in (v - h, v + h):
            b.box(Mm["tone"], s - 0.012, s + 0.012, face - 0.008, face + 0.008, z0, zf - 0.09)
    for su in (-1, 1):
        for sv in (-1, 1):
            b.box(Mm["frame"], u + su * h - 0.07, u + su * h + 0.07, v + sv * h - 0.07, v + sv * h + 0.07, zf, ze)
    for s in (-1, 1):
        for z in (zf + 0.42, zf + 0.22):
            b.box(Mm["frame"], u - h, u + h, v + s * h - 0.03, v + s * h + 0.03, z, z + 0.05)
            b.box(Mm["frame"], u + s * h - 0.03, u + s * h + 0.03, v - h, v + h, z, z + 0.05)
    zl = zf + 0.5
    b.tube(Mm["iron"], (u, v, zf), (u, v, zl), 0.12, n=8)                       # the signal lamp on its stand, between two iron plates
    b.tube(Mm["lit"], (u, v, zl), (u, v, zl + 0.5), 0.26, n=12)
    for z, r in ((zl - 0.03, 0.32), (zl + 0.5, 0.32)):
        b.tube(Mm["iron"], (u, v, z), (u, v, z + 0.05), r, n=12)
    e = h + 0.28
    corners = [Vector((u + p * e, v + q * e, ze)) for p, q in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    top = Vector((u, v, zp))
    b.quad(Mm["roof_under"], corners[::-1])
    for p, q in zip(corners, corners[1:] + corners[:1]):
        up = Vector((0, 0, 0.1))
        b.quad(Mm["roof"], [p, q, q + up, p + up])
        b.quad(Mm["roof"], [p + up, q + up, top])
    b.tube(Mm["iron"], top - Vector((0, 0, 0.1)), top + Vector((0, 0, 0.95)), 0.025, n=6)
    b.tube(Mm["brass"], top + Vector((0, 0, 0.08)), top + Vector((0, 0, 0.26)), 0.09, n=10)
    z = zp + 0.75
    b.box(Mm["brass"], u - 0.45, u + 0.4, v - 0.012, v + 0.012, z - 0.02, z + 0.02)
    b.box(Mm["brass"], u + 0.2, u + 0.45, v - 0.012, v + 0.012, z - 0.12, z + 0.12)
    b.quad(Mm["brass"], [(u - 0.42, v - 0.014, z - 0.13), (u - 0.42, v - 0.014, z + 0.13), (u - 0.7, v - 0.014, z)])
    b.quad(Mm["brass"], [(u - 0.42, v + 0.014, z + 0.13), (u - 0.42, v + 0.014, z - 0.13), (u - 0.7, v + 0.014, z)])


def shield(b, Mm, sill):
    """The sign of the harbour on the front (spec.OFFICE shield): a white ring round a field of the sea's blue with a brass anchor, read from the far side of the basin where the
    board over the door is a line."""
    S = O["shield"]
    u, z, r = S["x"] - (O["x0"] + O["x1"]) / 2, sill + S["z"], S["r"]
    for mat, rr, out in (("frame", r, 0.06), ("navy", 0.84 * r, 0.075)):
        b.tube(Mm[mat], (u, 0.0, z), (u, -out, z), rr, n=28)
    m, f = Mm["brass"], -0.10
    b.box(m, u - 0.04, u + 0.04, f, -0.07, z - 0.36, z + 0.26)                  # the shank, the stock, the ring, the arms with their flukes
    b.box(m, u - 0.2, u + 0.2, f, -0.07, z + 0.14, z + 0.2)

    def arc(cx, cz, rr, a0, a1, n, half):
        at = [a0 + (a1 - a0) * k / n for k in range(n + 1)]
        for a, c in zip(at, at[1:]):
            pts = [(cx + q * math.cos(t), f, cz + q * math.sin(t)) for q, t in ((rr - half, a), (rr + half, a), (rr + half, c), (rr - half, c))]
            b.quad(m, pts)
    arc(u, z + 0.33, 0.075, 0.0, 2 * math.pi, 12, 0.025)
    arc(u, z - 0.06, 0.28, math.radians(195), math.radians(345), 10, 0.035)
    for s in (-1, 1):
        x, y = u + s * 0.27, z - 0.12
        tri = [(x - 0.09, f, y - 0.03), (x + 0.09, f, y - 0.03), (x + s * 0.03, f, y + 0.12)]
        b.quad(m, tri)


# ---------------------------------------------------------------------------------------------------- the two rooms
def chair(b, mat, u, v, z, turn=0.0):
    """A plain chair whose seat's middle is (u, v), on the floor z, its back to +v turned by `turn`."""
    m = Matrix.Translation((u, v, z)) @ Matrix.Rotation(turn, 4, "Z")
    for (a, c, z0, z1) in ((-0.2, -0.2, 0.0, 0.45), (0.17, -0.2, 0.0, 0.45), (-0.2, 0.17, 0.0, 0.92), (0.17, 0.17, 0.0, 0.92)):
        b.cube(mat, m @ Matrix.Translation((a + 0.015, c + 0.015, (z0 + z1) / 2)), (0.035, 0.035, z1 - z0))
    b.cube(mat, m @ Matrix.Translation((0.0, 0.0, 0.46)), (0.44, 0.42, 0.04))   # the seat
    b.cube(mat, m @ Matrix.Translation((0.0, 0.2, 0.78)), (0.4, 0.03, 0.18))    # the back's rail


def ledger_sets(Mm, v0, v1, rng):
    """The ledgers of a board from v0 to v1: (from, thick, high, material, how far back). They stand in sets of one binding, height and thickness, since a shelf of single books of every colour is
    noise and a few broad blocks are read at once; a gap between two sets, and the last ledger of a set now and then drawn out a little."""
    v = v0
    while v < v1:
        shades, t, h, n = Mm["worn_spines"][rng.choice(ROW)], rng.uniform(0.07, 0.10), rng.uniform(0.23, 0.29), rng.randint(4, 7)
        for k in range(n):
            if v + t > v1:
                return
            yield v, t, h - rng.uniform(0.0, 0.012), rng.choice(shades), 0.05 if k == n - 1 else rng.uniform(0.015, 0.03)
            v += t + 0.006
        v += rng.choice((0.0, 0.05, 0.14))


def books(b, Mm, v0, v1, u0, u1, z, rng, fill=0.8):
    """A row of ledgers standing on a board at z, along v from v0 over `fill` of the way to v1, u0 to u1 deep (a shelf on the west wall)."""
    for at, t, h, mat, back in ledger_sets(Mm, v0, v0 + fill * (v1 - v0), rng):
        b.box(mat, u0 + 0.03, u1 - 0.02 - back, at, at + t, z, z + h)


def ledger_shelves(b, Mm, wall):
    """The shelves of the north wall, whose inner face is `wall`: a sill, boards, ledgers in rows of uneven length, a box of papers here and there; two sides and a top
    where they hang on the wall."""
    N, rng = O["shelves"], random.Random(59)
    for k, (u, z, h, into) in enumerate(shelves()):
        back = wall + into - N["deep"]                                             # the front edge of the boards
        u0, u1, step = u - N["wide"] / 2, u + N["wide"] / 2, h / N["boards"]
        b.box(Mm["timber"], u0 - 0.06, u1 + 0.06, back - 0.05, back + 0.02 if into else wall, z - 0.06, z)
        if into:
            b.box(Mm["wood_dark"], u0, u1, wall + into - 0.02, wall + into, z, z + h)                       # (the back of the hole in the wall)
        else:
            b.box(Mm["timber"], u0 - 0.06, u1 + 0.06, back - 0.03, wall, z + h, z + h + 0.05)
            for a in (u0 - 0.04, u1):
                b.box(Mm["timber"], a, a + 0.04, back, wall, z, z + h)
        for row in range(N["boards"]):
            zz = z + step * row
            b.box(Mm["wood_in"], u0, u1, back + 0.01, back + N["deep"], zz, zz + 0.03)
            if (k + row) % 4 == 2:
                b.box(Mm["crate"], u1 - 0.55, u1 - 0.12, back + 0.03, back + N["deep"] - 0.02, zz + 0.03, zz + 0.29)
            at, end = u0 + 0.04, u0 + N["wide"] * (0.38 if (k + row) % 4 == 2 else rng.uniform(0.6, 0.95))
            for v, t, tall, mat, in_ in ledger_sets(Mm, at, end, rng):
                b.box(mat, v, v + t, back + in_, back + N["deep"] - 0.02, zz + 0.03, zz + 0.03 + tall)


def rooms(b, Mm, xm):
    """The ground floor and the upper room on their solids (OS.rooms, OS.floors), in the front's frame. Few large things, one warm
    lamp, one focus: the desk under the lit lamp."""
    W, d, hw = O["wall"], O["depth"], (O["x1"] - O["x0"]) / 2
    e0, e1, f0, back = -hw + W, hw - W, W, d - W                                  # the inner faces: west, east, south, north
    sill = PAD + O["sill"]
    ceil = sill - O["slab"]
    eave = PAD + O["height"]
    blk = {k.what: front(k, xm) for k in OS.floors() + OS.rooms()}
    wood, timber = Mm["wood_in"], Mm["timber"]
    iron = Mm["iron"]

    ledger_shelves(b, Mm, back)
    # ---- the ground floor: planks, the beams of the ceiling
    u = e0
    while u < e1 - 1e-3:
        b.box(timber, u + 0.004, min(u + 0.18, e1) - 0.004, f0, back, PAD - 0.01, PAD + 0.018)
        u += 0.18
    for uc in (-3.0, -1.0, 1.0, 3.0):                                             # the joists under the upper floor, along v
        b.box(timber, uc - 0.09, uc + 0.09, f0, back, ceil - 0.2, ceil)
    # the desk (the plan's): its top, a drawer front, its legs; the chair behind it
    k0, k1, v0, v1, _, dz = blk["desk"]
    b.box(Mm["door"], k0, k1, v0, v1, dz - 0.05, dz)
    b.box(Mm["door"], k0 + 0.05, k1 - 0.05, v0 + 0.02, v1 - 0.02, dz - 0.25, dz - 0.05)
    for (a, c) in ((k0 + 0.04, v0 + 0.04), (k1 - 0.1, v0 + 0.04), (k0 + 0.04, v1 - 0.1), (k1 - 0.1, v1 - 0.1)):
        b.box(Mm["door"], a, a + 0.06, c, c + 0.06, PAD, dz - 0.25)
    cu = (k0 + k1) / 2
    chair(b, wood, cu + 0.2, v1 + 0.4, PAD + 0.018, turn=0.15)
    b.box(Mm["spines"][0], k1 - 0.45, k1 - 0.1, v1 - 0.4, v1 - 0.12, dz, dz + 0.06)            # a ledger shut at the back of the desk
    # the stove (the plan's), its door, its legs, the flue up and through the east wall over the window; the kettle
    s0, s1, t0, t1, z0, z1 = blk["stove"]
    b.box(iron, s0 + 0.03, s1 - 0.03, t0 + 0.03, t1 - 0.03, z0 + 0.14, z1 - 0.03)
    b.box(iron, s0, s1, t0, t1, z1 - 0.04, z1)
    for (a, c) in ((s0 + 0.05, t0 + 0.05), (s1 - 0.11, t0 + 0.05), (s0 + 0.05, t1 - 0.11), (s1 - 0.11, t1 - 0.11)):
        b.box(iron, a, a + 0.06, c, c + 0.06, z0, z0 + 0.14)
    b.box(Mm["iron_grey"], s0 + 0.12, s1 - 0.12, t0 + 0.01, t0 + 0.03, z0 + 0.3, z0 + 0.62)
    fu, fv, fz = s1 - 0.15, (t0 + t1) / 2, PAD + 2.75                           # at the back of the stove, toward the east wall
    b.tube(iron, (fu, fv, z1), (fu, fv, fz + 0.07), 0.07, n=8)
    b.tube(iron, (fu - 0.07, fv, fz), (e1, fv, fz), 0.07, n=8)
    b.tube(Mm["iron_grey"], (s0 + 0.22, fv, z1), (s0 + 0.22, fv, z1 + 0.2), 0.11, n=10, r2=0.07)
    b.tube(Mm["iron_grey"], (s0 + 0.22, fv - 0.08, z1 + 0.14), (s0 + 0.22, fv - 0.22, z1 + 0.2), 0.02, n=5)
    # the tall shelf (the plan's) on the west wall: two sides, five boards; ledgers and boxes
    h0, h1, g0, g1, z0, z1 = blk["shelf"]
    for g in (g0, g1 - 0.04):
        b.box(wood, h0, h1, g, g + 0.04, z0, z1)
    for k, zz in enumerate((z0 + 0.1, z0 + 0.62, z0 + 1.14, z0 + 1.66, z1 - 0.03)):
        b.box(wood, h0, h1, g0, g1, zz, zz + 0.03)
        if zz > z1 - 0.1:
            continue
        r2 = random.Random(7 + k)
        books(b, Mm, g0 + 0.05, g1 - 0.05, h0, h1, zz + 0.03, r2, fill=0.55)
        b.box(Mm["crate"], h0 + 0.03, h1 - 0.04, g1 - 0.9, g1 - 0.45, zz + 0.03, zz + 0.3)   # a box of papers
    # the chart of the harbour on the north wall between its shelves; the lifebelt on the east wall
    c0, c1, cz0, cz1 = -2.3, -0.7, PAD + 1.45, PAD + 2.55
    # the sea of the chart, the island's coast and the mole on it, the soundings
    b.box(Mm["door"], c0 - 0.05, c1 + 0.05, back - 0.008, back, cz0 - 0.05, cz1 + 0.05)
    b.box(Mm["chart"], c0, c1, back - 0.012, back - 0.008, cz0, cz1)
    b.box(Mm["chart_sea"], c0 + 0.08, c1 - 0.08, back - 0.016, back - 0.012, cz0 + 0.08, cz1 - 0.08)
    for (a, c, z0, z1) in ((c0 + 0.08, c0 + 0.7, cz1 - 0.45, cz1 - 0.08), (c0 + 0.7, c0 + 1.05, cz1 - 0.3, cz1 - 0.08), (c0 + 0.5, c0 + 0.58, cz0 + 0.45, cz1 - 0.45)):
        b.box(Mm["chart"], a, c, back - 0.02, back - 0.016, z0, z1)
    for k in range(5):
        b.box(Mm["door"], c0 + 0.9 + 0.09 * k, c0 + 0.94 + 0.09 * k, back - 0.02, back - 0.016, cz0 + 0.25 + 0.07 * (k % 3), cz0 + 0.29 + 0.07 * (k % 3))
    bv, bz, br = 3.05, PAD + 1.75, 0.3
    for k in range(8):
        a0, a1 = 2 * math.pi * k / 8, 2 * math.pi * (k + 1) / 8
        p = (e1 - 0.06, bv + br * math.cos(a0), bz + br * math.sin(a0))
        q = (e1 - 0.06, bv + br * math.cos(a1), bz + br * math.sin(a1))
        b.tube(Mm["belt_red"] if k % 2 == 0 else Mm["belt_white"], p, q, 0.06, n=6)
    # the bench of those who wait (the plan's) under the east windows: a seat on three ends; over it, on the pier, the board of notices
    d0, d1, w0, w1, z0, z1 = blk["bench"]
    b.box(wood, d0, d1, w0, w1, z1 - 0.05, z1)
    for w in (w0 + 0.05, (w0 + w1) / 2 - 0.03, w1 - 0.11):
        b.box(wood, d0 + 0.04, d1, w, w + 0.06, z0, z1 - 0.05)
    ev = sorted(u_ + d / 2 for (u_, z_, h_) in side_windows("east") if z_ < sill)
    n0, n1, nz = ev[1] + 0.72, ev[2] - 0.72, PAD + 1.25
    b.box(Mm["door"], e1 - 0.02, e1, n0, n1, nz, nz + 1.0)
    for (a, c, z_a, z_c) in ((0.06, 0.4, 0.5, 0.92), (0.46, 0.72, 0.42, 0.9), (0.78, 1.08, 0.55, 0.94), (0.1, 0.5, 0.08, 0.4), (0.6, 1.0, 0.1, 0.34)):
        b.box(Mm["paper"], e1 - 0.026, e1 - 0.02, n0 + a * (n1 - n0) / 1.16, n0 + c * (n1 - n0) / 1.16, nz + z_a, nz + z_c)
    # the cupboard (the plan's) on a pier of the north wall: a plinth, the body, a cornice, two doors
    p0, p1, q0, q1, z0, z1 = blk["cupboard"]
    b.box(timber, p0 - 0.03, p1 + 0.03, q0 - 0.03, q1, z0, z0 + 0.14)
    b.box(wood, p0, p1, q0, q1, z0 + 0.14, z1 - 0.1)
    b.box(timber, p0 - 0.06, p1 + 0.06, q0 - 0.06, q1, z1 - 0.1, z1)
    pm = (p0 + p1) / 2
    for (a, c) in ((p0 + 0.08, pm - 0.02), (pm + 0.02, p1 - 0.08)):
        b.box(Mm["door"], a, c, q0 - 0.02, q0, z0 + 0.22, z1 - 0.18)
        b.box(wood, a + 0.1, c - 0.1, q0 - 0.03, q0 - 0.02, z0 + 1.2, z1 - 0.28)
    # a rug under the desk, oilskins on pegs by the door, a coal box by the stove
    b.box(Mm["rug_edge"], k0 - 0.7, k1 + 0.7, v0 - 0.5, v1 + 1.2, PAD + 0.018, PAD + 0.028)
    b.box(Mm["rug"], k0 - 0.52, k1 + 0.52, v0 - 0.32, v1 + 1.02, PAD + 0.028, PAD + 0.032)
    b.box(wood, k0 - 0.3, k0 + 1.3, f0, f0 + 0.03, PAD + 1.7, PAD + 1.8)
    for k, mat in enumerate((Mm["spines"][3], Mm["spines"][2], Mm["spines"][3])):
        pu = k0 - 0.05 + 0.5 * k
        b.tube(Mm["iron"], (pu, f0 + 0.03, PAD + 1.75), (pu, f0 + 0.12, PAD + 1.77), 0.015, n=5)
        b.tube(mat, (pu, f0 + 0.12, PAD + 0.7), (pu, f0 + 0.12, PAD + 1.62), 0.24, n=8, r2=0.13)   # an oilskin: wide at the hem, its hood on the peg
        b.sphere(mat, (pu, f0 + 0.13, PAD + 1.68), 0.13)
    s0, s1, t0, t1, _, _ = blk["stove"]
    b.box(wood, s1 + 0.2, s1 + 0.75, t0, t1, PAD + 0.018, PAD + 0.4)
    b.box(Mm["iron"], s1 + 0.24, s1 + 0.71, t0 + 0.04, t1 - 0.04, PAD + 0.4, PAD + 0.44)
    # the lamp hung over the desk: lit for the fair
    lx, ly, lz = OS.room_lamp("ground_room")
    lu, lv = lx - xm, ly - O["y0"]
    b.tube(Mm["iron"], (lu, lv, ceil - 0.2), (lu, lv, lz + 0.2), 0.01, n=4)
    b.tube(Mm["iron"], (lu, lv, lz + 0.12), (lu, lv, lz + 0.22), 0.16, n=10, r2=0.04)
    b.tube(Mm["lit"], (lu, lv, lz - 0.1), (lu, lv, lz + 0.12), 0.07, n=8, r2=0.05)
    b.tube(Mm["iron"], (lu, lv, lz - 0.14), (lu, lv, lz - 0.1), 0.08, n=8)

    # ---- the upper room: the floor of the plan on its planks, the tie beams and rafters under the roof
    dark = Mm["wood_dark"]
    b.box(dark, *blk["upper floor"])
    u = e0
    while u < e1 - 1e-3:
        uu, k = min(u + 0.34, e1), (int(round((u - e0) / 0.34)) * 7 + 3) % 5 % 3            # (no two planks beside each other alike)
        b.box(Mm["floor"][k], u + 0.004, uu - 0.004, f0, back, sill - 0.004, sill + 0.006)
        u = uu
    tanp, ov = math.tan(math.radians(O["pitch"])), O["eave_out"]
    under = eave + (d / 2 + ov) * tanp - 0.06                                     # the roof's underside at the ridge (OS.roof), less a little
    for uc in (-2.8, 0.0, 2.8):                                                   # three trusses: a tie beam at the eave, a king post, two braces
        b.box(dark, uc - 0.13, uc + 0.13, f0, back, eave - 0.26, eave)
        b.box(dark, uc - 0.09, uc + 0.09, d / 2 - 0.09, d / 2 + 0.09, eave, under - 0.24)
        for sg in (-1.0, 1.0):
            b.tube(dark, (uc, d / 2 + sg * 2.2, eave), (uc, d / 2 + sg * 0.1, eave + 1.25), 0.08, n=4)
    for vv, rr, mat in ((d / 2 - 1.5, 0.05, wood), (d / 2 - 1.2, 0.17, Mm["paper"]), (d / 2 + 1.4, 0.05, wood), (d / 2 + 1.6, 0.045, wood)):
        b.tube(mat, (-3.6, vv, eave + rr), (3.4 - 4.0 * rr, vv, eave + rr), rr, n=8)   # laid up on the tie beams: spars, oars, a furled sail
    for (a, c) in ((e0, e0 + 0.12), (e1 - 0.12, e1)):                             # the plate on each side wall that the gable stands on
        b.box(dark, a, c, f0, back, eave - 0.2, eave + 0.02)
    b.box(dark, e0, e1, d / 2 - 0.09, d / 2 + 0.09, under - 0.24, under)       # the ridge beam
    uc = e0 + 0.3
    while uc < e1:                                                                # the rafters of both slopes, under the roof's plane
        for vv in (f0, back):
            b.tube(dark, (uc, vv, eave + (f0 + ov) * tanp - 0.06), (uc, d / 2, under - 0.02), 0.06, n=4)
        uc += 1.2
    # ---- the upper room's things: large pieces on the walls, the table with the radio the focus, rugs that make two places of the floor
    def rug(mat, u0, u1, v0, v1):
        b.box(Mm["rug_edge"], u0, u1, v0, v1, sill + 0.006, sill + 0.022)
        b.box(mat, u0 + 0.14, u1 - 0.14, v0 + 0.14, v1 - 0.14, sill + 0.022, sill + 0.028)

    # the table (the plan's) by the door: a thick top on an apron and six turned legs, the radio on it, the lamp; two chairs, a stool
    a0, a1, c0, c1, z0, z1 = blk["table"]
    rug(Mm["rug"], a0 - 0.9, min(a1 + 0.6, e1 - 0.12), c0 - 0.8, c1 + 1.1)
    b.box(wood, a0 - 0.05, a1 + 0.05, c0 - 0.05, c1 + 0.05, z1 - 0.09, z1)
    b.box(dark, a0 + 0.08, a1 - 0.08, c0 + 0.08, c1 - 0.08, z1 - 0.24, z1 - 0.09)
    for a in (a0 + 0.1, (a0 + a1) / 2 - 0.05, a1 - 0.2):
        for c in (c0 + 0.1, c1 - 0.2):
            b.box(wood, a, a + 0.13, c, c + 0.13, z0, z1 - 0.24)
    b.box(dark, a0 + 0.12, a1 - 0.12, (c0 + c1) / 2 - 0.04, (c0 + c1) / 2 + 0.04, z0 + 0.14, z0 + 0.2)
    radio(b, Mm, z1, xm)
    b.box(Mm["spines"][0], a1 - 0.45, a1 - 0.15, c1 - 0.32, c1 - 0.1, z1, z1 + 0.06)                         # a ledger, and beside it the sheets not yet written on
    cu0, cu1, cv0, cv1 = a1 - 1.32, a1 - 0.55, c0 + 0.12, c0 + 0.68                                         # the chart of the day under the lamp, held down by its rule and a cup
    b.box(Mm["chart"], cu0, cu1, cv0, cv1, z1, z1 + 0.006)
    b.box(Mm["chart_sea"], cu0 + 0.06, cu1 - 0.2, cv0 + 0.06, cv1 - 0.06, z1 + 0.006, z1 + 0.009)
    b.box(Mm["brass"], cu0 + 0.05, cu0 + 0.55, cv0 + 0.1, cv0 + 0.15, z1 + 0.009, z1 + 0.024)
    b.tube(Mm["spines"][0], (cu1 - 0.08, cv1 - 0.08, z1 + 0.006), (cu1 - 0.08, cv1 - 0.08, z1 + 0.12), 0.05, n=16)
    chair(b, wood, sum(O["radio"]["x"]) / 2 - xm, c0 - 0.42, sill, turn=math.pi)                            # before the radio, its back to the windows of the front
    chair(b, wood, (a0 + a1) / 2 + 0.55, c1 + 0.55, sill, turn=0.25)
    su, sv = a0 - 0.5, c0 + 0.5                                                   # a three-legged stool at its end
    b.tube(wood, (su, sv, sill + 0.44), (su, sv, sill + 0.5), 0.19, n=10)
    for k in range(3):
        ang = 2.1 * k + 0.4
        b.tube(wood, (su + 0.17 * math.cos(ang), sv + 0.17 * math.sin(ang), sill), (su + 0.1 * math.cos(ang), sv + 0.1 * math.sin(ang), sill + 0.44), 0.025, n=5)
    lx, ly, lz = OS.room_lamp("upper_room")
    lu, lv = lx - xm, ly - O["y0"]
    b.tube(Mm["iron"], (lu, lv, z1), (lu, lv, z1 + 0.06), 0.08, n=28)
    b.tube(Mm["glass"], (lu, lv, z1 + 0.06), (lu, lv, z1 + 0.3), 0.06, n=28, r2=0.045)
    b.tube(Mm["iron"], (lu, lv, z1 + 0.3), (lu, lv, z1 + 0.36), 0.04, n=28, r2=0.015)

    # the press (the plan's) on the north wall: a plinth, the body, a cornice, two panelled doors, rolled charts on top;
    # a rug in front of it
    p0, p1, q0, q1, z0, z1 = blk["press"]
    rug(Mm["rug_warm"], p0 - 0.3, p1 + 0.3, q0 - 2.3, q0 - 0.25)
    b.box(dark, p0 - 0.03, p1 + 0.03, q0 - 0.03, q1, z0, z0 + 0.14)
    b.box(wood, p0, p1, q0, q1, z0 + 0.14, z1 - 0.1)
    b.box(dark, p0 - 0.06, p1 + 0.06, q0 - 0.06, q1, z1 - 0.1, z1)
    pm = (p0 + p1) / 2
    for (a, c) in ((p0 + 0.08, pm - 0.02), (pm + 0.02, p1 - 0.08)):
        b.box(dark, a, c, q0 - 0.02, q0, z0 + 0.22, z1 - 0.18)
        for (zz0, zz1) in ((z0 + 0.32, z0 + 1.1), (z0 + 1.2, z1 - 0.28)):
            b.box(wood, a + 0.1, c - 0.1, q0 - 0.03, q0 - 0.02, zz0, zz1)
    for a in (pm - 0.07, pm + 0.05):
        b.box(Mm["brass"], a, a + 0.02, q0 - 0.045, q0 - 0.03, z0 + 1.1, z0 + 1.22)
    for k in range(6):
        rr = 0.055 + 0.012 * (k % 2)
        b.tube(Mm["paper"], (p0 + 0.15 + 0.14 * k, q0 + 0.12, z1 + rr), (p0 + 1.3 + 0.14 * k, q1 - 0.12, z1 + rr), rr, n=6)

    # the rack of ledgers (the plan's) on the west wall: two sides, a middle upright, seven boards full of the years' ledgers
    h0, h1, g0, g1, z0, z1 = blk["ledgers"]
    for g in (g0, (g0 + g1) / 2 - 0.03, g1 - 0.06):
        b.box(wood, h0, h1, g, g + 0.06, z0, z1)
    b.box(dark, h0, h1 + 0.04, g0 - 0.04, g1 + 0.04, z1, z1 + 0.07)
    for k in range(7):
        zz = z0 + 0.08 + 0.36 * k
        b.box(wood, h0, h1, g0, g1, zz, zz + 0.04)
        for half, (ga, gb) in enumerate(((g0 + 0.07, (g0 + g1) / 2 - 0.04), ((g0 + g1) / 2 + 0.04, g1 - 0.07))):
            r2 = random.Random(31 + 2 * k + half)
            if (k + half) % 4 == 3:
                b.box(Mm["crate"], h0 + 0.03, h1 - 0.05, ga + 0.2, ga + 1.0, zz + 0.04, zz + 0.3)
            else:
                books(b, Mm, ga, gb, h0, h1, zz + 0.04, r2, fill=r2.uniform(0.7, 0.98))

    # the rack of rolled charts (the plan's) on the north wall: pigeonholes, a roll in most
    n0, n1, m0, m1, z0, z1 = blk["charts"]
    b.box(dark, n0, n1, m1 - 0.03, m1, z0, z1)
    cols, rows = 6, 5
    for k in range(cols + 1):
        a = n0 + (n1 - n0 - 0.05) * k / cols
        b.box(wood, a, a + 0.05, m0, m1, z0, z1)
    for k in range(rows + 1):
        zz = z0 + 0.1 + (z1 - z0 - 0.15) * k / rows
        b.box(wood, n0, n1, m0, m1, zz, zz + 0.05)
    r2 = random.Random(43)
    for i in range(cols):
        for k in range(rows):
            ca = n0 + (n1 - n0 - 0.05) * (i + 0.5) / cols + 0.025
            zz = z0 + 0.15 + (z1 - z0 - 0.15) * k / rows
            for j in range(r2.choice((0, 1, 2, 2, 3))):
                rr = r2.uniform(0.045, 0.06)
                at = ca + (j - 1) * 0.12
                b.tube(Mm["paper"] if j % 2 == 0 else Mm["chart"], (at, m0 - r2.uniform(0.0, 0.06), zz + rr), (at, m1 - 0.05, zz + rr), rr, n=6)

    # the chest of chart drawers (the plan's) on the east wall: a top, six wide drawers with brass pulls; on it a globe and ledgers; over it a chart
    d0, d1, w0, w1, z0, z1 = blk["drawers"]
    b.box(wood, d0, d1, w0, w1, z0, z1 - 0.05)
    b.box(dark, d0 - 0.05, d1, w0 - 0.05, w1 + 0.05, z1 - 0.05, z1)
    for k in range(6):
        zz = z0 + 0.08 + (z1 - z0 - 0.16) * k / 6
        b.box(dark, d0 - 0.015, d0, w0 + 0.06, w1 - 0.06, zz, zz + (z1 - z0 - 0.16) / 6 - 0.025)
        for w in (w0 + 0.6, w1 - 0.7):
            b.box(Mm["brass"], d0 - 0.03, d0 - 0.015, w, w + 0.1, zz + 0.06, zz + 0.08)
    gw = w0 + 0.45
    b.tube(wood, ((d0 + d1) / 2, gw, z1), ((d0 + d1) / 2, gw, z1 + 0.12), 0.14, n=8, r2=0.04)
    b.sphere(Mm["globe"], ((d0 + d1) / 2, gw, z1 + 0.36), 0.25, subdiv=2)
    b.tube(Mm["brass"], ((d0 + d1) / 2, gw, z1 + 0.1), ((d0 + d1) / 2, gw, z1 + 0.64), 0.012, n=4)
    for k in range(4):
        b.box(Mm["spines"][k % 3], d0 + 0.12 + 0.02 * (k % 2), d1 - 0.1, w1 - 0.75, w1 - 0.35, z1 + 0.07 * k, z1 + 0.07 * (k + 1))
    ev = sorted(u_ + d / 2 for (u_, z_, h_) in side_windows("east") if z_ > sill)    # the chart hangs on the pier between two of the east windows
    k0, k1, cz0, cz1 = ev[1] + 0.62, ev[2] - 0.62, sill + 1.3, sill + 2.9
    face = e1 - 0.015                                                             # (of the lining)
    b.box(dark, face - 0.012, face, k0 - 0.06, k1 + 0.06, cz0 - 0.06, cz1 + 0.06)
    b.box(Mm["chart"], face - 0.018, face - 0.012, k0, k1, cz0, cz1)
    b.box(Mm["chart_sea"], face - 0.024, face - 0.018, k0 + 0.1, k1 - 0.45, cz0 + 0.12, cz1 - 0.6)

    # the chests of records (the plan's) on the west wall, two side by side with their iron bands; ledgers left on one, a third chest before them
    h0, h1, g0, g1, z0, z1 = blk["chests"]
    gm = (g0 + g1) / 2
    for (a, c) in ((g0, gm - 0.04), (gm + 0.04, g1)):
        b.box(wood, h0, h1, a, c, z0, z1 - 0.08)
        b.box(dark, h0 - 0.012, h1 + 0.012, a - 0.012, c + 0.012, z1 - 0.08, z1)
        for t in (a + 0.14, c - 0.2):
            b.box(Mm["iron"], h0 - 0.014, h1 + 0.014, t, t + 0.05, z0 + 0.02, z1 - 0.08)
    for k in range(3):
        b.box(Mm["spines"][(k + 1) % 3], h0 + 0.15, h0 + 0.55, g0 + 0.2 + 0.03 * k, g0 + 0.5 + 0.03 * k, z1 + 0.06 * k, z1 + 0.06 * (k + 1))


DORMERS = (-1.0, 2.0)                                            # x of the dormers on the front slope, over the windows of the upper room and clear of the hood


class Slope:
    """The front slope of the roof as planhouse.dormer reads a house's: a gable along the front from the eave at the overhang's edge up to the ridge."""

    def __init__(self, eave, d):
        self.kind, self.along, self.over, self.d = "gable", True, O["eave_out"], d
        self.eave = eave
        self.ridge = eave + (d / 2 + O["eave_out"]) * math.tan(math.radians(O["pitch"]))


def build(M, reveal, frame_w):
    """The office (`frame_w`, the row's painted window frame, is not used: the office's frames are its own, of the wall's tone)."""
    F = frames()
    w, d, W = O["x1"] - O["x0"], O["depth"], O["wall"]
    hw, xm = w / 2, (O["x0"] + O["x1"]) / 2
    eave, z0 = PAD + O["height"], PAD - 0.3
    gd = (O["door"][0] - xm, O["door"][1] - xm)
    ud = (O["upper"][0] - xm, O["upper"][1] - xm)
    door_top, sill = PAD + O["door_h"], PAD + O["sill"]
    up_top = sill + O["upper_h"]
    front_windows = [(x - xm, z, h) for (x, z, h) in O["windows"]]
    la, lb = O["landing"]["x"][0] - xm, O["landing"]["x"][1] - xm
    rise = (d / 2) * math.tan(math.radians(O["pitch"]))

    def win_cut(u, z, h):
        return (Matrix.Translation((u, (W - 0.3) / 2, z + h / 2)) @ Matrix.Diagonal((1.0, W + 0.7, h, 1)), 0.0)

    rng = random.Random(83)
    Mm = materials(M)
    wash = Mm["wash"]
    # ---- the walls: the plan's, hollow, the two doors cut through the front and the windows cut into every wall
    cuts = [(Matrix.Translation(((gd[0] + gd[1]) / 2, W / 2, (z0 - 0.2 + door_top) / 2)) @ Matrix.Diagonal((gd[1] - gd[0], W + 1.0, door_top - z0 + 0.2, 1)), 0.0),
            (Matrix.Translation(((ud[0] + ud[1]) / 2, W / 2, (sill + up_top) / 2)) @ Matrix.Diagonal((ud[1] - ud[0], W + 1.0, up_top - sill, 1)), 0.0)]
    cuts += [win_cut(*wn) for wn in front_windows]
    kit.cut_block("office_south_A", wash, F["south"], -hw, hw, 0.0, W, z0, eave, cuts)
    kit.cut_block("office_north_A", wash, F["north"], -hw, hw, 0.0, W, z0, eave,
                  [(Matrix.Translation((u, W - into / 2 + 0.25, z + h / 2)) @ Matrix.Diagonal((O["shelves"]["wide"], into + 0.5, h, 1)), 0.0) for (u, z, h, into) in shelves() if into])
    for name in ("east", "west"):
        kit.cut_block("office_%s_A" % name, wash, F[name], -d / 2 + W, d / 2 - W, 0.0, W, z0, eave,
                      [win_cut(*wn) for wn in side_windows(name)])
    # ---- the lining of the upper room: panels of dark wood up to the sills of the windows, cream over them to the eave, on every inner face
    shelf_cuts = [(Matrix.Translation((u, W, z + h / 2)) @ Matrix.Diagonal((O["shelves"]["wide"], 1.0, h, 1)), 0.0) for (u, z, h, into) in shelves() if into]
    for name, half, holes in (("south", hw - W, cuts), ("north", hw - W, shelf_cuts), ("east", d / 2 - W, [win_cut(*wn) for wn in side_windows("east")]), ("west", d / 2 - W, [])):
        for part, mat, low, high, out in (("panel", Mm["panel"], sill, sill + PANEL, 0.03), ("lining", Mm["lining"], sill + PANEL, eave, 0.015), ("rail", Mm["panel"], sill + PANEL - 0.05, sill + PANEL + 0.05, 0.06)):
            kit.cut_block("office_%s_%s_A" % (name, part), mat, F[name], -half, half, W - 0.01, W + out, low, high, holes)
    for name, wins in (("south", front_windows), ("east", side_windows("east")), ("west", side_windows("west"))):        # a casing of wood in the hole of each of its windows
        b = kit.Builder(F[name], soft=0.012)
        for u, z, h in wins:
            if z < sill:
                continue
            for u0, u1, z0_, z1_ in ((u - 0.5, u - 0.47, z, z + h), (u + 0.47, u + 0.5, z, z + h), (u - 0.5, u + 0.5, z + h - 0.03, z + h), (u - 0.5, u + 0.5, z, z + 0.03)):
                b.box(Mm["wood_in"], u0, u1, 0.12, W + 0.05, z0_, z1_)
            for u0, u1, z0_, z1_ in ((u - 0.62, u - 0.48, z - 0.12, z + h + 0.12), (u + 0.48, u + 0.62, z - 0.12, z + h + 0.12), (u - 0.62, u + 0.62, z + h - 0.02, z + h + 0.12), (u - 0.7, u + 0.7, z - 0.12, z + 0.02)):
                b.box(Mm["wood_in"], u0, u1, W + 0.01, W + 0.06, z0_, z1_)
        b.objects("office_%s_casing_A" % name)
    # ---- each wall's face: windows, the base, and the trim of the wall's tone: a band at the upper floor, the cornice, quoins at the corners
    for name, frame in F.items():
        b = kit.Builder(frame)
        half = hw if name in ("south", "north") else d / 2
        wins = front_windows if name == "south" else side_windows(name)
        for u, z, h in wins:
            planhouse.window(b, Mm, u, z, 1.0, h, "open", rng, box=name == "south" and z < PAD + 2.0, clear=True)   # the office is at work, its shutters open
        spans = [(-half, gd[0]), (gd[1], half)] if name == "south" else [(-half, half)]
        B, C, Q = PL["base"], PL["course"], PL["quoin"]
        for (a, c) in spans:
            b.box(Mm["base"], a, c, -B["out"], 0.0, z0 + 0.3, PAD + B["h"])
        courses = [(-half, la)] if name == "south" else [(-half, half)]                                   # (on the front it stops at the landing)
        for (a, c) in courses:
            b.box(Mm["course"], a, c, -C["out"], 0.0, sill - 0.3 - C["h"], sill - 0.3)
        if name in ("south", "north"):
            b.box(Mm["eave"], -half, half, -0.004, 0.0, eave - PL["eave"]["h"], eave)
            kit.cornice(b, dict(Mm, paint=Mm["cornice"]), w + 0.02, eave, steps=PL["cornice"])
        for s in (-1, 1):
            z, k = PAD + B["h"] + Q["gap"], 0
            while z + Q["h"] < eave - 0.3:                                                           # long and short in turn
                reach = Q["long"] if k % 2 == 0 else Q["short"]
                b.box(Mm["quoin"], min(s * half, s * (half - reach)), max(s * half, s * (half - reach)), -Q["out"], 0.0, z, z + Q["h"])
                z += Q["h"] + Q["gap"]
                k += 1
        b.objects("office_%s_face_A" % name)
    # ---- the gables over the east and west walls, and the roof
    b = kit.Builder(F["south"])
    for s in (-1, 1):
        for inner in (False, True):                                                                  # the outer face looks out (+u east, -u west), the inner in
            u = s * (hw - W) if inner else s * hw
            pts = [(u, 0.0, eave), (u, d, eave), (u, d / 2, eave + rise), (u, d / 2, eave + rise)]   # in this order a face looks to +u
            b.quad(Mm["lining"] if inner else wash, pts if (s > 0) != inner else pts[::-1])
    r = kit.Builder(Matrix.Identity(4))
    roof(r, Mm)
    for x0, x1 in HATCH["x"]:
        hatch(r, Mm, x0, x1)
    r.objects("office_roof_A")
    r = kit.Builder(F["south"])
    lookout(r, Mm, eave)
    r.objects("office_lookout_A")
    r = kit.Builder(F["south"])
    for u in DORMERS:                                                                                # dormers on the slope over the quay (planhouse.dormer)
        planhouse.dormer(r, Mm, Slope(eave, d), u - xm)
    r.objects("office_dormers_A")
    b.objects("office_gables_A")
    # ---- the front: the doors, the landing and its hood, the stair, the sign, the lamp
    b = kit.Builder(F["south"])
    b.box(Mm["stone"], ud[0] - 0.05, ud[1] + 0.05, -0.02, W, sill - 0.03, sill + 0.005)                  # the worn threshold of the upper door
    b.box(Mm["stone"], gd[0] - 0.05, gd[1] + 0.05, -0.12, W, PAD - 0.05, PAD + 0.02)                 # and the worn step of the door
    for (a, c, z_, top) in ((gd[0], gd[1], PAD, door_top), (ud[0], ud[1], sill, up_top)):            # surrounds of the wall's tone
        for (u0, u1, zz0, zz1) in ((a - 0.16, a, z_, top), (c, c + 0.16, z_, top), (a - 0.16, c + 0.16, top, top + 0.16)):
            b.box(Mm["tone"], u0, u1, -0.008, 0.0, zz0, zz1)
    landing(b, Mm, xm, sill)
    shield(b, Mm, sill)
    stair(b, Mm, xm)
    g0, g1 = gd[0] - 0.25, gd[1] + 0.25                                                               # the sign over the door
    sign = Matrix.Translation(((g0 + g1) / 2, -0.04, door_top + 0.42))
    b.cube(Mm["frame"], sign, (g1 - g0 + 0.1, 0.04, 0.5))                                            # the board: blue in a white rim, blank as the studio's until its words are written
    b.cube(Mm["navy"], sign @ Matrix.Translation((0.0, -0.022, 0.0)), (g1 - g0 - 0.02, 0.02, 0.38))
    kit.wall_lamp(b, Mm, gd[0] - 0.3, kit.LAMP_Z)
    # the door open, its leaf swung in against the west jamb
    leaf = Matrix.Translation((gd[0] + 0.03, W + (gd[1] - gd[0]) / 2, PAD + O["door_h"] / 2 - 0.01))
    b.cube(Mm["trim"], leaf, (0.05, gd[1] - gd[0] - 0.04, O["door_h"] - 0.04))
    b.objects("office_front_A")
    worn = {Mm[k]: kit.flat("indoor_office_%s_rim_A" % k, kit.lighter(c, 0.12)) for k, c in (("wood_in", WOOD_IN), ("wood_dark", WOOD_DARK))}
    r = kit.Builder(F["south"], soft=0.025, rims=worn)                                                 # ---- inside: the two rooms
    rooms(r, Mm, xm)
    r.objects("office_rooms_A")
