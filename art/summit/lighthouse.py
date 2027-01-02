"""The inside of the lighthouse (DESIGN 8.11, 5.2, 7.13; island/parts/lighthouse.py): the rooms that are entered and the room of the keeper's log. The outside, the shaft with its court and its
stair, the gallery's arches and the lantern, is drawn by the plan (parts/beacon.py). The generator's tower stays the collider of the rooms (a round tower is not made of the plan's boxes): every
surface the body touches (the walls, the floors, the ladder, the furniture, the gallery) is drawn on its own numbers (spec.LIGHT, KEEPER, LAMP, radius(), strips()).

Three lime-washed rooms: the ground room; the keeper's room with its bed, its table, a ladder, the box of the clock's weight under the ceiling and two windows that are holes through the wall; up top the lamp room,
the great lens on an open iron stand (dark glass: the game lights it, src/scene/Lamps.h AddLantern), and round it the flags of the gallery. The crank, the weight and its rope move, so they are not
here: data/clockwork.tsv.

The fair's evening: the door open, the keeper's lectern with the log closed on it, his stool and oil can by the lens.
"""
import math
import random

import bmesh
import numpy as np
from mathutils import Matrix

import furnish
import kit
from island import furniture as FN
from island import spec
from island.parts import lighthouse as LH

L = spec.LIGHT
CX, CY = spec.LIGHTHOUSE
F = L["floor"]
TOP = spec.LIGHT_TOP
N = LH.N
GLASS_R = spec.LANTERN["r"]                                       # the circle of the panes
SILL_R = GLASS_R + 0.20                                           # how far out the stones under the low wall of the lantern go
K, G = spec.KEEPER, spec.LAMP
LOW, HIGH = L["room"]                                              # the floor and the ceiling of the keeper's room, over F
# the windows: the side of the tower, the foot over the ground room's floor and the height, whether a room looks out of it
WINDOWS = ((8, 15.75, 0.95), (13, 15.75, 0.95))
WINDOW = dict(turn=5.0, room=0.72)    # half its width outside, in degrees round the tower (one side of SIDES); its width in the room, metres
BOARD = 0.8 / 3                       # UNITS: metres: the width of a floor board, three to the hatch

STONE = (0.74, 0.66, 0.55)
WASH = (0.80, 0.76, 0.68)         # the lime inside
REVEAL = (1.0, 0.98, 0.93)        # and of the sides of a window: lighter, as the light of the day falls on them, or the hole has no depth
OAK = (0.52, 0.39, 0.27)          # under the roof
IRON = (0.13, 0.15, 0.16)         # painted iron
BRASS = (0.78, 0.60, 0.30)
LENS = (0.80, 0.92, 0.90)
PRISM = ((0.40, 0.72, 0.74), (0.60, 0.84, 0.82))                # the prisms over the lens: glass in the light, two tones, ring by ring
FLAG = ((0.66, 0.60, 0.51), (0.62, 0.56, 0.47), (0.70, 0.64, 0.54))
ROPE = kit.ROPE
# the pawl of the crank's ratchet wheel (data/clockwork.tsv): the wheel's x, its pin on the housing and its tip in the teeth (north, over the floor); metres from the axis
PAWL = dict(x=-0.92, foot=(0.36, 0.96), tip=(0.295, 1.085))
BLANKET, BAND = (0.30, 0.42, 0.52), (0.72, 0.20, 0.18)
# the floor of the ground room, UNITS: metres: each ring of flags from its inner radius on and how many it has, and the width of a joint
GROUND = dict(rings=((0.62, 6), (1.52, 9), (2.50, 13)), joint=0.03)
BED = (0.36, 0.32, 0.27)              # the mortar they lie in
DADO, RAIL, DADO_HIGH = (0.50, 0.57, 0.58), (0.68, 0.72, 0.70), 0.82      # the painted foot of the walls (UNITS: metres high) and its rail
RUG, RUG_EDGE = (0.62, 0.27, 0.20), (0.76, 0.60, 0.40)


def materials():
    return dict(
        shell=kit.flat("stone_lighthouse_A", STONE),
        dressed=kit.flat("stone_lighthouse_dressed_A", kit.lighter(STONE)),
        block1=kit.flat("stone_lighthouse_block1_A", kit.lighter(STONE, 0.20)),
        block2=kit.flat("stone_lighthouse_block2_A", tuple(0.92 * c for c in STONE)),
        joint=kit.flat("stone_lighthouse_joint_A", tuple(0.80 * c for c in STONE)),
        bare=kit.flat("stone_lighthouse_bare_A", tuple(0.93 * c for c in STONE)),
        worn=kit.flat("stone_lighthouse_worn_A", tuple(0.86 * c for c in STONE)),
        stain=kit.flat("stone_lighthouse_stain_A", tuple(0.94 * c for c in STONE)),
        wash=kit.flat("wash_lighthouse_A", WASH),
        flag0=kit.flat("stone_lighthouse_flag0", FLAG[0]),
        flag1=kit.flat("stone_lighthouse_flag1", FLAG[1]), flag2=kit.flat("stone_lighthouse_flag2", FLAG[2]), bed=kit.flat("stone_lighthouse_bed", BED),
        oak=kit.flat("boards_lighthouse_A", OAK),
        plank=kit.flat("boards_lighthouse_plank", tuple(0.92 * c for c in OAK)),
        oak_dark=kit.flat("boards_lighthouse_dark_A", tuple(0.8 * c for c in OAK)),
        trap=kit.flat("boards_lighthouse_trap", tuple(min(1.0, 1.55 * c) for c in OAK)), trap_dim=kit.flat("boards_lighthouse_trap_dim", tuple(min(1.0, 1.42 * c) for c in OAK)),
        dado=kit.flat("trim_lighthouse_dado", DADO), rail=kit.flat("trim_lighthouse_rail", RAIL),
        stripe=kit.flat("paint_lighthouse_stripe", (0.82, 0.34, 0.24)),
        blanket=kit.flat("cloth_lighthouse_blanket", BLANKET),
        enamel=kit.flat("paint_lighthouse_enamel", (0.92, 0.91, 0.86)),
        sun=kit.flat("paint_lighthouse_sun", (0.93, 0.70, 0.28)),
        iron=kit.flat("iron_lighthouse_A", IRON),
        brass=kit.flat("iron_lighthouse_brass_A", BRASS),
        lens=kit.flat("glass_lighthouse_lens", LENS, both=True), prism0=kit.flat("trim_lighthouse_prism0", PRISM[0]), prism1=kit.flat("trim_lighthouse_prism1", PRISM[1]),
        door=kit.flat("door_lighthouse", kit.DOOR),
        casing=kit.flat("paint_lighthouse_casing", kit.PAINT),
        reveal=kit.flat("wash_lighthouse_reveal", REVEAL),
        paper=kit.flat("paint_lighthouse_paper", (0.86, 0.82, 0.70)),
    )


def polar(r, a, z):
    return (CX + r * math.cos(a), CY + r * math.sin(a), z)


def side_angle(i):
    """The edge between side i - 1 and side i of the tower (side i centred on 360 i / N degrees, as the generator's)."""
    return 2 * math.pi * i / N - math.pi / N


class Facet:
    """Side i of the tower's wall, a flat face that leans in as the tower narrows: a point u along it, at the height z over the ground room's floor, d out of the wall's outer face."""

    def __init__(self, i):
        self.a = 2 * math.pi * i / N

    def at(self, u, z, d=0.0):
        r = (LH.radius(z) + d) * math.cos(math.pi / N)
        ca, sa = math.cos(self.a), math.sin(self.a)
        return (CX + r * ca - u * sa, CY + r * sa + u * ca, F + z)

    def edge(self, z, d=0.0):
        """Half the width of the face at the height z, d out."""
        return (LH.radius(z) + d) * math.sin(math.pi / N)

    def slab(self, b, mat, u0, u1, z0, z1, d0, d1):
        """A box on the face, leaning with it."""
        near, far = ([self.at(u, z, d) for u, z in ((u0, z0), (u1, z0), (u1, z1), (u0, z1))] for d in (d0, d1))
        for q in (far, near[::-1], *([near[k], near[(k + 1) % 4], far[(k + 1) % 4], far[k]] for k in range(4))):
            b.quad(mat, q)


def window(b, Mm, side, z0, z1, za, zb):
    """A window of the keeper's room: a hole through the wall, a step wider on the inner side, its reveals limed, its bars, the boards round it and its sill, with the wall of the room between the
    heights za and zb round it. The frame and the pane outside are the plan's (parts/lighthouse.py shaft_openings), drawn from their outer side alone, so the eye
    in the room looks out through the hole."""
    f = Facet(side)
    d, half = -L["wall"], WINDOW["room"] / 2
    ea, eb, e0, e1 = (f.edge(z, d) for z in (za, zb, z0, z1))
    for q in ([(-ea, za), (ea, za), (e0, z0), (-e0, z0)], [(-e1, z1), (e1, z1), (eb, zb), (-eb, zb)],                # under the hole, over it, and its two sides
              [(-e0, z0), (-half, z0), (-half, z1), (-e1, z1)], [(half, z0), (e0, z0), (e1, z1), (half, z1)]):
        b.quad(Mm["wash"], [f.at(u, z, d) for u, z in q][::-1])
    turn = math.radians(WINDOW["turn"])
    room = [f.at(u, z, d) for u, z in ((-half, z0), (half, z0), (half, z1), (-half, z1))]
    out = [wall_at(f.a + t, z) for t, z in ((-turn, z0), (turn, z0), (turn, z1), (-turn, z1))]
    middle = [wall_at(f.a, z0), None, wall_at(f.a, z1), None]                    # the wall outside is round: its foot and its head have a point more
    for k in range(4):                                                           # the reveals, a lime of their own, since the wall's is welded and shaded round: in blotched stone they read from the side as a wall behind the bars
        n = (k + 1) % 4
        edge = tuple(0.5 * (p + q) for p, q in zip(room[k], room[n]))            # each piece reaches the room, or it counts as outdoors (town/indoors.py looks_in)
        for p, q in ((out[k], out[n]), (out[n], room[n]), (room[k], out[k])):
            b.quad(Mm["reveal"], [p, q, edge])
        if middle[k]:
            b.quad(Mm["dressed"], [out[k], middle[k], out[n]])                   # the sliver to the round of the wall outside

    def deep(p, q, share):
        return tuple(x + (y - x) * share for x, y in zip(p, q))
    pane = [deep(o, r, 0.45) for o, r in zip(out, room)]                         # half way in: from beside the window no sky is seen, and the bars alone say what the hole is
    for k in range(4):
        b.tube(Mm["casing"], pane[k], pane[(k + 1) % 4], 0.035, n=4)
    b.tube(Mm["casing"], deep(pane[0], pane[1], 0.5), deep(pane[3], pane[2], 0.5), 0.022, n=4)
    for s in (0.36, 0.70):
        b.tube(Mm["casing"], deep(pane[0], pane[3], s), deep(pane[1], pane[2], s), 0.022, n=4)
    f.slab(b, Mm["dressed"], -half - 0.04, half + 0.04, z0 - 0.06, z0, -L["wall"] - 0.05, -L["wall"] + 0.02)
    for u0, u1, za, zb in ((-half - 0.06, -half, z0, z1 + 0.06), (half, half + 0.06, z0, z1 + 0.06), (-half, half, z1, z1 + 0.06)):      # the boards round it on the wall
        f.slab(b, Mm["casing"], u0, u1, za, zb, d - 0.025, d + 0.02)


def wall_at(a, z, d=0.0):
    """A point of the round wall: at the angle a, the height z over the ground room's floor, d out of the wall."""
    return polar(LH.radius(z) + d, a, F + z)


def lathe(bm, rings, outward, skip=lambda i, k: False):
    """A surface of revolution on the tower's sides: `rings` the (r, z) of each ring, faces out or in, shared vertices so it shades smooth."""
    v = [[bm.verts.new(polar(r, side_angle(i), z)) for i in range(N)] for r, z in rings]
    for k in range(len(rings) - 1):
        for i in range(N):
            if skip(i, k):
                continue
            j = (i + 1) % N
            f = [v[k][i], v[k][j], v[k + 1][j], v[k + 1][i]]
            bm.faces.new(f if outward else f[::-1])


def ring_band(b, mat, r0, r1, z0, z1, n=N, gap=None, inner=False):
    """A course round the tower: a ring from r0 out to r1, between z0 and z1 (its top, bottom and outer face, the inner one too where a room sees it), open on the side `gap`."""
    bm = b.bm(mat)
    for i in range(n):
        if i == gap:
            continue
        a0, a1 = 2 * math.pi * i / n - math.pi / n, 2 * math.pi * (i + 1) / n - math.pi / n
        p = [polar(r1, a0, z0), polar(r1, a1, z0), polar(r1, a1, z1), polar(r1, a0, z1)]
        bm.faces.new([bm.verts.new(q) for q in p])
        bm.faces.new([bm.verts.new(q) for q in (polar(r0, a0, z1), polar(r1, a0, z1), polar(r1, a1, z1), polar(r0, a1, z1))])
        bm.faces.new([bm.verts.new(q) for q in (polar(r0, a1, z0), polar(r1, a1, z0), polar(r1, a0, z0), polar(r0, a0, z0))])
        if inner:
            bm.faces.new([bm.verts.new(q) for q in (polar(r0, a1, z0), polar(r0, a0, z0), polar(r0, a0, z1), polar(r0, a1, z1))])


def turned(b, mat, a, c, r, n=12):
    """An upright tube (a cylinder) from height a to c at the axis."""
    b.tube(mat, (CX, CY, a), (CX, CY, c), r, n=n)


def shell(b, Mm):
    """The inside of the tower's walls on the generator's radii: the lime of the rooms, the door's gap and the windows' left."""
    zs = [z for z in LH.levels() if -1.0 <= z and z not in (13.0, 16.0)]         # (they lie on the straight line from 11 m up: one face, so a window fits into it)
    door = int(round(L["door_deg"] / (360.0 / N))) % N
    in_door = lambda i, k: i == door and zs[k + 1] <= 2.4 + 1e-6 and zs[k] >= -1e-6
    room = (LOW - 0.1, TOP - F)                                                  # the wall of the keeper's room: from under its floor up to the lamp room's
    for side, foot_z, high in WINDOWS:
        window(b, Mm, side, foot_z, foot_z + high, *room)
    inner = lambda z: (LH.radius(z) - L["wall"], F + z)
    lathe(b.bm(Mm["wash"]), [inner(z) for z in (*(z for z in zs if z < L["ground"]), L["ground"] + 0.05)], False, in_door)
    looks_out = {side for side, _foot, _high in WINDOWS}
    lathe(b.bm(Mm["wash"]), [inner(z) for z in room], False, lambda i, _k: i in looks_out)
    # the door: the reveals and the underside of the lintel, of dressed stone
    a0, a1 = side_angle(door), side_angle(door + 1)
    ro, ri = LH.radius(2.4), LH.radius(2.4) - L["wall"]
    bm = b.bm(Mm["dressed"])
    foot = LH.radius(0.0)                                                        # the wall leans: a reveal is wider at its foot, or a slit is open beside it
    for a in (a0, a1):
        bm.faces.new([bm.verts.new(p) for p in (polar(foot - L["wall"], a, F), polar(foot, a, F), polar(ro, a, F + 2.4), polar(ri, a, F + 2.4))][:: 1 if a == a1 else -1])
    bm.faces.new([bm.verts.new(q) for q in (polar(ri, a1, F + 2.4), polar(ri, a0, F + 2.4), polar(ro, a0, F + 2.4),
                                            polar(ro, a1, F + 2.4))])
    b.quad(Mm["dressed"], [polar(r, a, F + 0.012) for r, a in ((foot - L["wall"], a0), (foot + 0.08, a0), (foot + 0.08, a1), (foot - L["wall"], a1))])      # and its sill, in the floor


def door_leaf(b, Mm):
    """The door's leaf of planks, folded back against the wall north of it: square to the wall it stood before the eye in half the room."""
    a1 = side_angle(1)
    ri = LH.radius(0.0) - L["wall"]
    turn = math.asin(0.6 / ri)                                                    # half the angle that the leaf spans on the round wall: it stands off its chord, since the wall leans in over it
    mx, my, _ = polar(ri * math.cos(turn) - 0.28, a1 + turn, F)
    b.cube(Mm["door"], Matrix.Translation((mx, my, F + 1.15)) @ Matrix.Rotation(a1 + turn + 0.5 * math.pi, 4, "Z"), (1.2, 0.05, 2.3))


def floor(b, Mm):
    """The ground room's floor (GROUND): a round stone in the middle and three rings of large flags with curved edges round it, one width of joint between all of them, on a bed of dark mortar
    that goes on under the wall. Rejected: flags with straight edges and nothing under them, which left wedges between the rings where the grass was seen."""
    foot = LH.radius(0.0)
    disc = lambda mat, r, z: b.quad(Mm[mat], [polar(r, 2 * math.pi * k / 72, F + z) for k in range(72)])
    disc("bed", foot - 0.05, 0.004)
    disc("flag0", GROUND["rings"][0][0] - GROUND["joint"], 0.012)
    rng = random.Random(7)
    for course, ((r0, count), r1) in enumerate(zip(GROUND["rings"], [r for r, _ in GROUND["rings"][1:]] + [foot - L["wall"]])):
        cuts = [2 * math.pi * (k + 0.5 * course + rng.uniform(-0.12, 0.12)) / count for k in range(count)]
        for k, (a0, a1) in enumerate(zip(cuts, cuts[1:] + [cuts[0] + 2 * math.pi])):
            around = []
            for r, way in ((r1 - (GROUND["joint"] if r1 < 3.0 else 0.0), 1), (r0, -1)):       # the outer edge from a0 to a1, the inner one back
                half = 0.5 * GROUND["joint"] / r
                n = max(2, round(math.degrees(a1 - a0) / 5))
                around += [polar(r, a0 + half + (a1 - a0 - 2 * half) * q / n, F + 0.012) for q in range(n + 1)][::way]
            b.quad(Mm["flag%d" % ((k + course) % 3)], around)


def boards(b, Mm, z, r, holes=(), up=True):
    """The boards of a round floor at the height z over the ground room's, seen from above (`up`) or from below: the generator's strips, each of the board it lies in, two near tones in turn."""
    first = K["hatch"][2]
    cuts = [first + BOARD * k for k in range(-9, 22) if abs(first + BOARD * k) < r - 0.05]
    for q in LH.strips(r, holes, [-r + 0.01, *cuts, r - 0.01]):
        number = math.floor((0.5 * (q[0][1] + q[2][1]) - first) / BOARD)
        points = [(CX + u, CY + v, F + z) for u, v in q]
        b.quad(Mm["oak" if number % 2 == 0 else "plank"], points if up else points[::-1])


def at_axis(b, mat, x0, x1, y0, y1, z0, z1):
    """A box in metres from the tower's axis and over the ground room's floor."""
    b.box(mat, CX + x0, CX + x1, CY + y0, CY + y1, F + z0, F + z1)


def beams(b, Mm, z, r, ys):
    """Beams under a ceiling at the height z, from wall to wall, east and west."""
    for y in ys:
        x = math.sqrt(r * r - y * y)
        at_axis(b, Mm["oak_dark"], -x, x, y - 0.08, y + 0.08, z - 0.14, z + 0.01)


def ladder(b, Mm, at, foot, floor_over, head):
    """An upright ladder in its solid (lighthouse.ladder): two stiles from `foot` to `head`, the rungs between the floor at `foot` and the one at `floor_over`."""
    D = K["ladder"]
    x, y, thin = at["x"], at["y"], 0.5 * D["thick"]
    for s in (-D["stile"], D["stile"]):
        at_axis(b, Mm["oak_dark"], x - thin, x + thin, y + s - thin, y + s + thin, foot, head)
    steps = int(round((floor_over - foot) / D["rung"]))                          # the upper floor is the last of them
    for z in (foot + D["rung"] * k for k in range(1, steps)):
        b.tube(Mm["oak"], (CX + x, CY + y - D["stile"], F + z), (CX + x, CY + y + D["stile"], F + z), 0.015, n=6)


def trap(b, Mm, x0, x1, y0, y1, z, side):
    """A shut trap in the face of a floor (`side` 1) or a ceiling (-1) at the height z: five boards across those of the floor and paler, a dark joint round them in a border of dark oak, two iron
    straps, an iron ring. WHY paler: of the wood of the floor it was not seen from across the room, and the rail stood round bare boards. Rejected: the blue of the wainscot, taken for a mirror or water."""
    lift = lambda h: sorted((z, z + side * h))
    at_axis(b, Mm["iron"], x0, x1, y0, y1, *lift(0.010))
    edge, gap = 0.055, 0.012
    for q in ((x0, x0 + edge, y0, y1), (x1 - edge, x1, y0, y1), (x0 + edge, x1 - edge, y0, y0 + edge), (x0 + edge, x1 - edge, y1 - edge, y1)):
        at_axis(b, Mm["oak_dark"], *q, *lift(0.018))
    inner = x0 + edge + gap
    wide = (x1 - edge - gap - inner) / 5
    for k in range(5):
        at_axis(b, Mm["trap" if k % 2 == 0 else "trap_dim"], inner + wide * k, inner + wide * (k + 1) - 0.005, y0 + edge + gap, y1 - edge - gap, *lift(0.021))
    for y in (y0 + 0.16, y1 - 0.16):
        at_axis(b, Mm["iron"], x0 + 0.02, x1 - 0.02, y - 0.022, y + 0.022, *lift(0.028))
    x, y, r = x0 + 0.17, 0.5 * (y0 + y1), 0.06
    ring = [(CX + x + r * math.cos(math.pi * k / 6), CY + y + r * math.sin(math.pi * k / 6), F + z + side * 0.031) for k in range(13)]
    for p, q in zip(ring, ring[1:]):
        b.tube(Mm["iron"], p, q, 0.011, n=5)


def ground_room(b, Mm, pen):
    """Over the flags a ceiling of boards on two beams, a ladder to a shut trap in it, the keeper's watch board on the wall across from the door."""
    z = L["ground"]
    r = LH.radius(z) - L["wall"] + 0.05
    boards(b, Mm, z, r, up=False)
    beams(b, Mm, z, r, (-1.2, 1.2))
    up = K["up"]
    ladder(b, Mm, up, 0.0, z, z)
    dado(b, Mm, 0.0, door=0)
    trap(b, Mm, up["x"] + 0.10, up["x"] + 0.90, up["y"] - 0.40, up["y"] + 0.40, z, -1)
    watch_board(pen)
    coast_picture(pen)
    spare_lens(pen)


def spare_lens(pen):
    """The old lens of the tower on its stand, the one large thing of the ground room (spec.KEEPER spare): a belt of thick glass with rings of prisms over and under it in hoops of brass,
    clean and bright above, the lowest rings still dull; the rag over the edge of the stand, the tin and the brush beside it."""
    S = K["spare"]
    at = pen.sub(CX + S["at"][0], CY + S["at"][1], F, 0.35)
    foot, high = S["stand"], S["high"]
    for a in (0.0, 0.5 * math.pi):                                                # a low stand of two crossed beams on four legs, a round top
        leg = at.sub(0.0, 0.0, 0.0, a)
        for s in (-1, 1):
            leg.box("wood", *sorted((s * 0.27, s * 0.35)), -0.04, 0.04, 0.0, foot - 0.05, FN.OAK.frame)
        leg.box("wood", -0.30, 0.30, -0.03, 0.03, 0.14, 0.20, FN.OAK.frame)
    at.lathe("wood", 0.0, 0.0, ((0.0, foot - 0.055), (0.45, foot - 0.055), (0.46, foot - 0.045), (0.46, foot), (0.0, foot)), FN.OAK.board, n=32)
    n, step = 9, (high - foot - 0.06) / 9
    for k in range(n):
        z, mid = foot + 0.03 + step * k, abs(k - 4) / 4.0
        r = 0.36 * math.sqrt(1.0 - 0.62 * mid ** 2)
        dull = 0.62 if k < 2 else 1.0
        col = tuple(dull * c + (1.0 - dull) * 0.42 for c in PRISM[1 if k == 4 else k % 2])
        bulge = 0.055 if k == 4 else 0.035
        at.lathe("trim", 0.0, 0.0, ((r - 0.03, z + 0.012), (r + 0.35 * bulge, z + 0.02), (r + bulge, z + 0.5 * step), (r + 0.35 * bulge, z + step - 0.02), (r - 0.03, z + step - 0.012)), col, n=32)
        at.lathe("iron", 0.0, 0.0, ((r - 0.03, z - 0.012), (r + 0.020, z - 0.012), (r + 0.020, z + 0.014), (r - 0.03, z + 0.014)), FN.BRASS, n=32)
    r = 0.36 * math.sqrt(1.0 - 0.62)
    at.lathe("iron", 0.0, 0.0, ((r + 0.02, high - 0.045), (r + 0.02, high - 0.015), (0.10, high), (0.0, high)), FN.BRASS, n=32)
    for k in range(4):                                                             # the uprights that the hoops hang on
        a = 0.5 * math.pi * k + 0.25 * math.pi
        line = [((0.36 * math.sqrt(1.0 - 0.62 * t * t) + 0.035) * math.cos(a), (0.36 * math.sqrt(1.0 - 0.62 * t * t) + 0.035) * math.sin(a), foot + (high - foot - 0.03) * 0.5 * (t + 1.0)) for t in np.linspace(-1.0, 1.0, 9)]
        at.line("iron", line, 0.012, FN.BRASS, n=6)
    rag = at.sub(-0.08, -0.455, foot, 0.1)
    rag.box("cloth", -0.11, 0.11, -0.012, 0.08, 0.0, 0.010, (0.86, 0.80, 0.66))
    rag.box("cloth", -0.11, 0.11, -0.020, -0.010, -0.19, 0.008, (0.80, 0.74, 0.60))


def watch_board(pen):
    """The keeper's board of the lamp, beside the ladder: a row for each day of the week, a peg for each watch of the night. The rows of the days that are over are pegged, the last one to the half."""
    a, w = 2.0 * math.pi * 8 / N, 1.72                                           # the middle of a side of the tower: across a corner the wall came through the board
    r = (LH.radius(w + 0.40) - L["wall"]) * math.cos(math.pi / N) - 0.045     # clear of the wall at its top, where the tower is narrower; its frame reaches back to the wall below
    at = pen.sub(CX + r * math.cos(a), CY + r * math.sin(a), F + w, a - 0.5 * math.pi)
    at.box("wood", -0.44, 0.44, -0.02, 0.13, -0.40, 0.40, FN.OAK.frame)
    at.box("trim", -0.39, 0.39, -0.03, -0.018, -0.35, 0.35, (0.88, 0.80, 0.62))
    for day in range(7):
        z = 0.28 - 0.093 * day
        at.box("wood", -0.36, 0.36, -0.034, -0.029, z - 0.044, z - 0.038, FN.OAK.frame)
        for watch in range(5):
            over = day < 4 or day == 4 and watch < 2
            u = -0.27 + 0.135 * watch
            at.bar("trim", (u, -0.028, z), (u, -0.060 if over else -0.033, z), 0.024 if over else 0.011, BAND if over else FN.OAK.frame, n=12)


def coast_picture(pen):
    """The island as a ship sees it, painted and framed on the wall between the board and the oilskins: the sea, the hill in two tones, the white tower and its light. Its broad shapes give the
    long bare wall one thing to rest on."""
    a, w, wide, high = 2.0 * math.pi * 5 / N, 1.68, 1.02, 0.66
    r = (LH.radius(w + 0.5 * high) - L["wall"]) * math.cos(math.pi / N) - 0.045
    at = pen.sub(CX + r * math.cos(a), CY + r * math.sin(a), F + w, a - 0.5 * math.pi)
    at.box("wood", -0.5 * wide - 0.05, 0.5 * wide + 0.05, -0.02, 0.11, -0.5 * high - 0.05, 0.5 * high + 0.05, FN.OAK.frame)
    sky, sea, far, near, white = (0.88, 0.80, 0.62), (0.22, 0.46, 0.56), (0.44, 0.58, 0.52), (0.26, 0.42, 0.36), (0.95, 0.93, 0.86)
    half, foot, horizon = 0.5 * wide, -0.5 * high, -0.08
    at.box("sheet", -half, half, -0.026, -0.018, foot, 0.5 * high, sky)
    at.box("sheet", -half, half, -0.030, -0.024, foot, horizon, sea)
    hills = ((far, 0.032, ((-0.40, 0.0), (-0.24, 0.10), (-0.06, 0.15), (0.14, 0.22), (0.26, 0.20), (0.38, 0.07), (0.44, 0.0))),
             (near, 0.034, ((-0.34, 0.0), (-0.20, 0.05), (0.0, 0.07), (0.12, 0.12), (0.28, 0.06), (0.41, 0.0))))
    for col, out, line in hills:
        for (u0, h0), (u1, h1) in zip(line, line[1:]):
            at.quad("sheet", (u0, -out, horizon), (u1, -out, horizon), (u1, -out, horizon + h1), (u0, -out, horizon + h0), col)
    at.box("sheet", 0.175, 0.205, -0.037, -0.030, horizon + 0.20, horizon + 0.31, white)
    at.box("sheet", 0.172, 0.208, -0.038, -0.030, horizon + 0.31, horizon + 0.335, BAND)
    for u0, u1, z in ((-0.34, -0.12, -0.15), (0.05, 0.34, -0.19), (-0.22, 0.02, -0.25)):      # the swell, in three strokes
        at.box("sheet", u0, u1, -0.033, -0.028, z, z + 0.012, white)


def keeper_room(b, Mm, pen):
    """The keeper's room: five large things (the bed, the table, the two windows, the ladder), and on them a logbook, two cups and a child's drawing. The wall behind the trap stays bare."""
    boards(b, Mm, LOW, LH.radius(LOW) - L["wall"] + 0.05)
    r = LH.radius(HIGH) - L["wall"] + 0.05
    boards(b, Mm, HIGH, r, (LH.hatch(),), up=False)
    beams(b, Mm, HIGH, r, (-0.75, 0.95))
    trap(b, Mm, *K["trap"], LOW, 1)
    hole_rail(b, Mm, K["trap"], K["trap"][1], LOW)
    ladder(b, Mm, K["ladder"], LOW, L["top"], L["top"] + K["ladder"]["over"])
    casing(b, Mm)
    dado(b, Mm, LOW)
    furnished(pen)
    table_things(b, Mm)
    drawing(b, Mm)


def casing(b, Mm):
    """The box under the ceiling that the weight comes down into, on the axis: boards between four posts, an iron band, a floor."""
    s, high = K["shaft"]
    middle = HIGH - 0.5 * high
    b.cube(Mm["oak_dark"], Matrix.Translation((CX, CY, F + HIGH - high - 0.02)), (2 * s + 0.06, 2 * s + 0.06, 0.04))
    for turn in range(4):
        t = Matrix.Translation((CX, CY, F)) @ Matrix.Rotation(0.5 * math.pi * turn, 4, "Z")
        for k in range(3):
            b.cube(Mm["oak" if (k + turn) % 2 else "plank"], t @ Matrix.Translation((s - 0.03, 0.14 * (k - 1), middle)), (0.03, 0.138, high))
        b.cube(Mm["oak_dark"], t @ Matrix.Translation((s - 0.03, s - 0.03, middle)), (0.06, 0.06, high))
        b.cube(Mm["iron"], t @ Matrix.Translation((s + 0.002, 0.0, HIGH - 0.52)), (0.012, 2 * s + 0.016, 0.05))


def furnished(pen):
    """The furniture of the keeper's room (island/furniture.py): the bed under the north wall, its head to the west, the table by the west window with the chair he got up from, a rug, a few books."""
    x0, x1, y0, y1, high = K["bed"]
    FN.iron_bed(pen.sub(CX + 0.5 * (x0 + x1), CY + 0.5 * (y0 + y1), F + LOW), x1 - x0, y1 - y0, high, FN.IRON, BLANKET, BAND)
    book = pen.sub(CX + 0.42, CY + 0.5 * (y0 + y1) - 0.12, F + LOW + high + 0.012, 0.35)         # the book he fell asleep over, face down on the blanket
    for s in (-1, 1):
        book.sub(0.068 * s, 0.0, 0.012, tilt=0.0).box("cloth", -0.066, 0.066, -0.10, 0.10, 0.0, 0.016, BAND)
    x0, x1, y0, y1, high = K["table"]
    y = 0.5 * (y0 + y1)
    FN.table(pen.sub(CX + 0.5 * (x0 + x1), CY + y, F + LOW, 0.5 * math.pi), y1 - y0, x1 - x0, high)
    FN.rug(pen.sub(CX - 1.12, CY + y, F + LOW + 0.004, 0.5 * math.pi), 1.5, 1.05, RUG, RUG_EDGE)
    FN.chair(pen.sub(CX - 1.06, CY + y - 0.12, F + LOW + 0.012, -0.5 * math.pi - 0.45))
    a = math.radians(124.0)                                                      # the board of books by the head of the bed
    r = LH.radius(LOW + 1.3) - L["wall"] - 0.13
    board = pen.sub(CX + r * math.cos(a), CY + r * math.sin(a), F + LOW + 1.28, a - 0.5 * math.pi)
    board.box("wood", -0.36, 0.36, -0.11, 0.11, -0.03, 0.0, FN.OAK.board)
    for u in (-0.26, 0.26):
        board.box("wood", u - 0.015, u + 0.015, -0.07, 0.11, -0.14, -0.03, FN.OAK.frame)
    FN.books(board.sub(0.0, -0.08, 0.0), -0.33, 0.12, 0.28, np.random.default_rng(8), 0.17)


def dado(b, Mm, z, door=None):
    """The foot of a round room's wall painted as high as a table, with a rail over it, open on the side `door`."""
    lathe(b.bm(Mm["dado"]), [(LH.radius(h) - L["wall"] - 0.012, F + h) for h in (z, z + DADO_HIGH)], False, lambda i, _k: i == door)
    r = LH.radius(z + DADO_HIGH) - L["wall"]
    ring_band(b, Mm["rail"], r - 0.032, r + 0.02, F + z + DADO_HIGH, F + z + DADO_HIGH + 0.045, gap=door, inner=True)
    if door is not None:                                                          # a post at each jamb of the door: it closes the ends of the paint and the rail
        for a, way in ((side_angle(door), -1), (side_angle(door + 1), 1)):
            half, high = 0.035, DADO_HIGH + 0.045
            at = a + way * half / r
            b.cube(Mm["rail"], Matrix.Translation(polar(LH.radius(z + 0.5 * high) - L["wall"] - 0.012, at, F + z + 0.5 * high)) @ Matrix.Rotation(at, 4, "Z"), (0.06, 2 * half, high))


def table_things(b, Mm):
    """On the table by the west window: the logbook open, two cups, the smaller one Sora's."""
    x0, x1, y0, y1, high = K["table"]
    top = LOW + high
    book = Matrix.Translation((CX + x1 - 0.22, CY + y0 + 0.34, F + top)) @ Matrix.Rotation(0.18, 4, "Z")
    b.cube(Mm["door"], book @ Matrix.Translation((0.0, 0.0, 0.006)), (0.30, 0.46, 0.012))
    for v in (-1, 1):
        b.cube(Mm["paper"], book @ Matrix.Translation((0.0, 0.108 * v, 0.022)), (0.27, 0.205, 0.02))
        for line in range(5 if v < 0 else 3):
            b.cube(Mm["iron"], book @ Matrix.Translation((-0.09 + 0.04 * line, 0.108 * v, 0.0325)), (0.004, 0.15, 0.002))
    foot = F + top
    for x, y, r, tall, stripe in ((x0 + 0.20, y1 - 0.17, 0.045, 0.10, "blanket"), (x0 + 0.34, y1 - 0.28, 0.036, 0.07, "stripe")):
        x, y = CX + x, CY + y
        b.tube(Mm["enamel"], (x, y, foot), (x, y, foot + tall), r, n=12)
        b.tube(Mm[stripe], (x, y, foot + tall - 0.025), (x, y, foot + tall - 0.012), r + 0.002, n=12)
        b.tube(Mm["oak_dark"], (x, y, foot + tall), (x, y, foot + tall + 0.001), r - 0.008, n=12)
        b.box(Mm["enamel"], x + r - 0.004, x + r + 0.022, y - 0.006, y + 0.006, foot + 0.3 * tall, foot + 0.8 * tall)


def drawing(b, Mm):
    """A child's drawing on the wall over the bed: the sea, the sun, the tower with its gallery and its light, two who hold hands."""
    f, z, wall = Facet(4), LOW + 1.32, -L["wall"]
    for mat, u0, u1, z0, z1, over in (("paper", -0.20, 0.20, 0.0, 0.30, 0), ("blanket", -0.19, 0.19, 0.01, 0.08, 1), ("sun", -0.15, -0.09, 0.21, 0.27, 1),
                                      ("block2", 0.07, 0.12, 0.08, 0.25, 1), ("casing", 0.065, 0.125, 0.245, 0.255, 2), ("sun", 0.075, 0.115, 0.25, 0.275, 1),
                                      ("door", -0.06, -0.03, 0.08, 0.17, 1), ("stripe", 0.0, 0.025, 0.08, 0.14, 1), ("iron", -0.03, 0.0, 0.125, 0.131, 1),
                                      ("oak_dark", -0.057, -0.033, 0.17, 0.195, 1), ("oak_dark", 0.002, 0.023, 0.14, 0.163, 1)):
        f.slab(b, Mm[mat], u0, u1, z + z0, z + z1, wall - 0.004 - 0.002 * over, wall)


def well(b, mat, x0, x1, y0, y1, z0, z1):
    """The four sides of an opening from the height z0 to z1, seen from within it."""
    around = [(CX + x, CY + y) for x, y in ((x0, y0), (x0, y1), (x1, y1), (x1, y0))]
    for p, q in zip(around, around[1:] + around[:1]):
        b.quad(mat, [(*p, F + z0), (*q, F + z0), (*q, F + z1), (*p, F + z1)])


def hatch(b, Mm):
    """The hatch in the lamp room's floor: the sides of the opening, a border of dark oak, the iron rail on the three sides without the ladder (lighthouse.hole_rail)."""
    z = L["top"]
    x0, x1, y0, y1 = LH.hatch()
    well(b, Mm["oak_dark"], x0, x1, y0, y1, HIGH, z)
    for q in ((x0 - 0.06, x0, y0 - 0.06, y1 + 0.06), (x1, x1 + 0.06, y0 - 0.06, y1 + 0.06), (x0, x1, y0 - 0.06, y0), (x0, x1, y1, y1 + 0.06)):
        at_axis(b, Mm["oak_dark"], *q, z - 0.02, z + 0.008)
    hole_rail(b, Mm, (x0, x1, y0, y1), x0, z)


def hole_rail(b, Mm, hole, end, z):
    """The iron rail round an opening in a floor at the height z, in its solid (lighthouse.hole_rail): four posts, a rail and a thinner one half way up on three sides."""
    x0, x1, y0, y1 = hole
    over, out = K["ladder"]["over"], 0.02
    near, far = (x1 - out, x0 - out) if end == x0 else (x0 + out, x1 + out)
    corners = [(CX + x, CY + y) for x, y in ((near, y0 - out), (far, y0 - out), (far, y1 + out), (near, y1 + out))]
    for x, y in corners:
        b.tube(Mm["iron"], (x, y, F + z), (x, y, F + z + over), 0.022, n=6)
    for p, q in zip(corners, corners[1:]):
        for h, r in ((over, 0.022), (0.5 * over, 0.013)):
            b.tube(Mm["iron"], (*p, F + z + h), (*q, F + z + h), r, n=6)


def great_lamp(b, Mm):
    """The lens on its open stand over the hole that the weight goes down through."""
    z = lambda h: TOP + h
    s, r, high = G["hole"], G["r"], G["high"]
    low = HIGH - K["shaft"][1] + 0.01                                             # as deep as the box under the ceiling of the room below (casing)
    well(b, Mm["iron"], -s, s, -s, s, low, L["top"])
    b.quad(Mm["iron"], [(CX + u * s, CY + v * s, F + low) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    for q in ((-s - 0.05, -s, -s - 0.05, s + 0.05), (s, s + 0.05, -s - 0.05, s + 0.05), (-s, s, -s - 0.05, -s), (-s, s, s, s + 0.05)):      # its brass rim
        at_axis(b, Mm["brass"], *q, L["top"] - 0.02, L["top"] + 0.02)
    for k in range(4):                                                           # four legs, a foot under each, a brace from each to the plate
        a = math.radians(45 + 90 * k)
        b.tube(Mm["iron"], polar(r - 0.04, a, z(0.0)), polar(r - 0.09, a, z(high - 0.04)), 0.03, n=6)
        b.tube(Mm["iron"], polar(r - 0.04, a, z(0.0)), polar(r - 0.04, a, z(0.04)), 0.06, n=8)
        b.tube(Mm["iron"], polar(r - 0.08, a, z(high - 0.26)), polar(r - 0.26, a, z(high - 0.05)), 0.014, n=4)
    turned(b, Mm["iron"], z(high - 0.05), z(high), r, n=24)
    rings = G["rings"]                                                           # KEEP IN SYNC: src/scene/Lamps.h kLens
    turned(b, Mm["brass"], z(high), z(rings[0][0] + 0.012), rings[0][2] + 0.05, n=24)
    for k, (h0, h1, r0, r1) in enumerate(rings):                                 # a ring of glass, a thinner one of brass over it
        middle = 2 <= k <= 4
        b.tube(Mm["lens"] if middle else Mm["prism%d" % (k % 2)], (CX, CY, z(h0 + 0.012)), (CX, CY, z(h1 - 0.012)), r0 - 0.01, n=24, r2=r1 - 0.01)
        over = max(r1, rings[k + 1][2]) if k + 1 < len(rings) else r1
        turned(b, Mm["brass"], z(h1 - 0.012), z(h1 + 0.012), over + 0.02, n=24)
    for k in range(8):                                                           # the brass up its sides, from the foot to the head
        a = math.radians(22.5 + 45 * k)
        for h0, h1, r0, r1 in rings:
            b.tube(Mm["brass"], polar(r0 + 0.006, a, z(h0)), polar(r1 + 0.006, a, z(h1)), 0.014, n=6)
    tall = rings[-1][1]
    pipe = spec.LANTERN["inner"][1] + spec.LANTERN["inner"][2]
    turned(b, Mm["brass"], z(tall), z(tall + 0.16), 0.20, n=16)
    turned(b, Mm["brass"], z(tall + 0.16), z(pipe), 0.10, n=12)                  # the pipe of the lamp's smoke, up to the vent of the dome

def clockwork(b, Mm):
    """What holds the parts that move (data/clockwork.tsv): the housing of the clockwork on its foot, the plate on it where the winder's left hand lies, the axle of the crank in its bearing
    with the pawl of its ratchet wheel, the gear under the plate of the lens, and the shaft from there to the drum of the rope."""
    cx, cy, cz = G["crank"]["at"]
    x0, x1, y0, y1, foot, head = G["case"]
    top = L["top"]
    at_axis(b, Mm["iron"], x0, x1, y0, y1, top + foot, top + head)
    at_axis(b, Mm["brass"], x0 - 0.01, x1 + 0.01, y0 - 0.01, y1 + 0.01, top + head, top + head + 0.02)
    at_axis(b, Mm["brass"], x0 - 0.008, x0, cy - 0.13, cy + 0.13, top + foot + 0.08, top + head - 0.08)
    x, y = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
    b.tube(Mm["iron"], (CX + x, CY + y, TOP), (CX + x, CY + y, TOP + foot), 0.09, n=10)
    b.tube(Mm["iron"], (CX + x, CY + y, TOP), (CX + x, CY + y, TOP + 0.03), 0.17, n=16)
    north, up = G["hold"]                                                        # the plate for the hand: its face over the end of the axle, its head round
    face, half = CX + cx, 0.045
    outline = [(-half, head - 0.10), (half, head - 0.10)] + [(half * math.cos(math.pi * k / 8), up + 0.03 + half * math.sin(math.pi * k / 8)) for k in range(9)]
    near, far = ([(x, CY + cy + north + v, TOP + h) for v, h in outline] for x in (face, face + 0.03))
    b.quad(Mm["iron"], near[::-1])
    b.quad(Mm["iron"], far)
    for k in range(len(outline)):
        n = (k + 1) % len(outline)
        b.quad(Mm["iron"], [near[k], near[n], far[n], far[k]])
    b.box(Mm["iron"], face + 0.02, CX + x0 + 0.01, CY + cy + north - 0.03, CY + cy + north + 0.03, TOP + head - 0.09, TOP + head - 0.03)
    bearing = x0 + 0.08                                                          # the bearing on the housing, the axle through it, the gear at the stand
    at_axis(b, Mm["iron"], bearing - 0.02, bearing + 0.02, cy - 0.03, cy + 0.03, top + head, top + cz)
    b.tube(Mm["brass"], (CX + bearing - 0.03, CY + cy, TOP + cz), (CX + bearing + 0.03, CY + cy, TOP + cz), 0.042, n=10)
    gear = -G["r"] + 0.13
    b.tube(Mm["iron"], (CX + gear, CY + cy, TOP + cz), (CX + cx + 0.03, CY + cy, TOP + cz), 0.02, n=8)
    drum = G["drum"]
    at_axis(b, Mm["iron"], gear - 0.07, gear + 0.07, drum["y"] - 0.05, cy + 0.08, top + drum["high"] - 0.05, top + G["high"] - 0.04)
    end = drum["half"] + 0.05                                                    # the far end of the drum's shaft, in a hanger from the plate
    b.tube(Mm["iron"], (CX + gear, CY + drum["y"], TOP + drum["high"]), (CX + end, CY + drum["y"], TOP + drum["high"]), 0.014, n=8)
    at_axis(b, Mm["iron"], end - 0.02, end, drum["y"] - 0.03, drum["y"] + 0.03, top + drum["high"] - 0.03, top + G["high"] - 0.04)
    wheel = CX + PAWL["x"]                                                       # the pawl: a bar from its pin on the housing up into the teeth
    b.tube(Mm["iron"], (wheel, CY + PAWL["foot"][0], TOP + PAWL["foot"][1]), (wheel, CY + PAWL["tip"][0], TOP + PAWL["tip"][1]), 0.011, n=6)
    b.tube(Mm["brass"], (wheel - 0.03, CY + PAWL["foot"][0], TOP + PAWL["foot"][1]), (wheel + 0.03, CY + PAWL["foot"][0], TOP + PAWL["foot"][1]), 0.02, n=8)


FLAGS = dict(kerb=0.34, joint=0.022, deep=0.03, tones=("bare", "worn", "shell", "block2", "bare", "worn", "stain", "shell", "block2"))


def gallery_flags(b, Mm, r_in, gr):
    """The gallery's floor as a mason lays a ring: radial slabs from the lantern out to a kerb of longer stones, in the tones of one quarry, a dark joint
    round each (metres: the kerb's width, a joint, the edge of a slab that shows over it). The outline keeps the 36 sides of the slab they lie on."""
    step = 2 * math.pi / 36
    kerb = gr - FLAGS["kerb"]
    for course, (r0, r1, sides, first) in enumerate(((r_in, kerb - FLAGS["joint"], 2, 0), (kerb, gr, 3, 1))):
        for k in range(36 // sides):
            bm = b.bm(Mm["block1"] if course else Mm[FLAGS["tones"][k % len(FLAGS["tones"])]])
            angles = [(first + k * sides + j - 0.5) * step for j in range(sides + 1)]

            def edge(r):                                                         # the slab's corners at radius r, half a joint in from its neighbours
                side = 0.5 * FLAGS["joint"] / r
                return [polar(r, a, TOP) for a in (angles[0] + side, *angles[1:-1], angles[-1] - side)]

            around = edge(r0)[::-1] + edge(r1)
            bm.faces.new([bm.verts.new(q) for q in around])
            bm = b.bm(Mm["joint"])
            for p, q in zip(around, around[1:] + around[:1]):                    # its edges down into the joint, as dark: in the slab's own tone the low sun lit them
                low = [(x, y, z - FLAGS["deep"]) for x, y, z in (p, q)]
                bm.faces.new([bm.verts.new(v) for v in (p, low[0], low[1], q)])


def lamp_room(b, Mm, pen):
    """The floor of boards with the hatch, the flags of the gallery, the sill of the lantern, the great lens and the keeper's things."""
    r_in = LH.radius(TOP - F) - L["wall"]
    s = G["hole"]
    boards(b, Mm, L["top"], r_in + 0.05, (LH.hatch(), (-s, s, -s, s)))
    hatch(b, Mm)
    gr = L["gallery_r"]
    # (it ends within the wall: from the wall's inner side its edge came through the lime as a broken line)
    ring_band(b, Mm["joint"], r_in + 0.12, gr - 0.012, TOP - 0.4, TOP - 0.012, n=36)
    ring_band(b, Mm["joint"], SILL_R - 0.03, r_in + 0.12, TOP - 0.15, TOP - 0.012, n=36)      # (under the joint round the sill)
    gallery_flags(b, Mm, SILL_R + FLAGS["joint"], gr)                       # (a joint round the sill of the lantern too)
    # the sill of the lantern, over the top of the wall: between the wall and the foot of the glass the sky showed from
    # below, a thin slit all round
    ring_band(b, Mm["dressed"], GLASS_R * math.cos(math.pi / 18) - 0.05, SILL_R, TOP - 0.12, TOP + 0.006, n=36,
              inner=True)
    great_lamp(b, Mm)
    clockwork(b, Mm)
    lx, ly = LH.keeper_things([])[1]
    a = math.atan2(ly - CY, lx - CX)
    t = Matrix.Translation((lx, ly, TOP)) @ Matrix.Rotation(a, 4, "Z")            # the keeper's lectern, the log closed on it; his stool and oil can
    b.cube(Mm["oak"], t @ Matrix.Translation((0, 0, 0.5)), (0.08, 0.08, 1.0))
    b.cube(Mm["oak"], t @ Matrix.Translation((0, 0, 1.02)) @ Matrix.Rotation(-0.35, 4, "Y"), (0.36, 0.44, 0.04))
    b.cube(Mm["paper"], t @ Matrix.Translation((0.01, 0, 1.07)) @ Matrix.Rotation(-0.35, 4, "Y"), (0.24, 0.32, 0.05))
    sx, sy, _ = polar(1.25, a - 0.1, TOP)                                     # (the way to the west door stays free)
    FN.stool(pen.sub(sx, sy, TOP))
    ox, oy, _ = polar(2.0, a + 0.24, TOP)
    b.tube(Mm["brass"], (ox, oy, TOP), (ox, oy, TOP + 0.3), 0.11, n=8, r2=0.07)
    b.tube(Mm["brass"], (ox, oy, TOP + 0.3), (ox + 0.12, oy, TOP + 0.4), 0.015, n=4)


def build():
    """The lighthouse."""
    Mm = materials()
    b = kit.Builder(Matrix.Identity(4))
    shell(b, Mm)
    door_leaf(b, Mm)
    floor(b, Mm)
    pen = furnish.Pen(b, "lighthouse", (0.0, 0.0, 0.0))
    ground_room(b, Mm, pen)
    keeper_room(b, Mm, pen)
    lamp_room(b, Mm, pen)
    # the turned surfaces: weld so they shade round
    for mat in ("joint", "wash"):
        bm = b.bm(Mm[mat])
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    b.objects("lighthouse_A", smooth=tuple(Mm[m].name for m in ("shell", "wash", "lens", "joint", "bare", "stain")) + furnish.round_names(pen))
