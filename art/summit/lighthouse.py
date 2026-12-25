"""The lighthouse (DESIGN 8.11, 5.2, 6.3; island/parts/lighthouse.py): the landmark of the first frame and the room of the keeper's log, drawn over the
generator's tower, which stays its collider (a round tower is not made of the plan's boxes): every surface the body touches (the walls, the floors,
the ladder, the furniture, the gallery) is drawn on the generator's own numbers (spec.LIGHT, KEEPER, LAMP, radius(), strips()).

The tower of grey weathered stone (6.3: a white one would glow against the night sky) is round outside (SIDES), its
trim a step lighter: a moulded base, a lowest stage of coursed blocks, moulded string courses, a portal with a rising
sun over the door, a table of brackets and small arches under the gallery; a few stones stand out of the plain shaft,
and the rain has left stains under the courses. Inside are three lime-washed rooms: the ground room; the keeper's
room with its bed, its table, the casing of the clock's weight, a ladder and two windows that are holes through the wall,
their panes facing out alone; up top the lamp room, a low iron parapet and glass above it, two doors in it (east and
west, their leaves folded back), the great lens on an open iron stand (dark glass: the game lights it, src/scene/Lamps.h
AddLantern), a ribbed copper dome gone green with a vent and a wind vane on it. Three more windows are seen from outside
only: nothing is built behind them. The crank, the weight and its rope move, so they are not here: data/clockwork.tsv.

The fair's evening: the door open, the keeper's lectern with the log closed on it, his stool and oil can by the lens. The glass of the lamp room is told by its
bars, not drawn.
"""
import math
import random

import bmesh
from mathutils import Matrix

import kit
from island import spec
from island.parts import lighthouse as LH

L = spec.LIGHT
CX, CY = spec.LIGHTHOUSE
F = L["floor"]
TOP = spec.LIGHT_TOP
N = LH.N
GLASS_R = 2.35                                                    # the glass wall's radius (lighthouse.lamp_room)
K, G = spec.KEEPER, spec.LAMP
LOW, HIGH = L["room"]                                              # the floor and the ceiling of the keeper's room, over F
DOORS = {0, 17, 8, 9}                                              # the sides of it left open: a door on the east and one on the west (the same)
# the windows: the side of the tower, the foot over the ground room's floor and the height, whether a room looks out of it
WINDOWS = ((8, 6.314, 1.1, False), (14, 12.521, 1.1, False), (2, 4.762, 1.1, False), (8, 15.75, 0.95, True),
           (13, 15.75, 0.95, True))
WINDOW = dict(turn=5.0, room=0.72)    # half its width outside, in degrees round the tower (one side of SIDES); its width in the room, metres
BOARD = 0.8 / 3                       # UNITS: metres: the width of a floor board, three to the hatch

# the sides of the tower as drawn outside, four to each of the collider's: a chord lies 4 mm in the arc, and the walls
# inside stay the collider's
SIDES = 72
# UNITS: metres: the moulded base, (out of the wall, over the floor) from its foot up
BASE = ((0.15, -0.3), (0.15, 0.52), (0.08, 0.62), (0.08, 0.78), (0.13, 0.82), (0.13, 0.93), (0.0, 1.02))
# the door's surround: half its width, how much shorter every other stone of a jamb is; the lintel; how far it stands
# out of the tower at its middle; the width of the arch, the rays of the sun in it
PORTAL = dict(half=1.02, step=0.12, lintel=(2.4, 2.72), out=0.07, ring=0.26, rays=5)
# the coursed stage: from, to, its rows, the degrees a block takes, the joint and the relief in metres
BLOCKS = dict(z=(1.02, 4.1), rows=6, wide=(8.5, 13.0), joint=0.03, out=0.04)
# the string courses: (foot, height, how far out)
COURSES = ((4.1, 0.26, 0.10), (8.86, 0.3, 0.13), (11.0, 0.3, 0.13), (15.1, 0.22, 0.09), (17.05, 0.26, 0.12))
# the places where the plaster is off the shaft: (degrees round the tower, how wide in degrees, the foot, its courses);
# clear of the windows and the string courses
STONES = ((78, 40, 4.9, 6), (205, 46, 4.9, 6), (312, 34, 5.0, 6), (338, 44, 12.2, 5), (240, 34, 11.9, 5),
          (110, 40, 12.6, 5))
COURSED = 0.38                                                     # the height of one of their courses
# the streaks under the courses and the three sills: (degrees, how wide in degrees, from what height, how long the
# longest streak is)
STAINS = ((40, 9, 4.62, 0.3), (160, 9, 6.15, 1.2), (280, 9, 12.2, 0.9), (10, 14, 8.86, 1.5), (120, 12, 8.86, 1.0),
          (262, 16, 8.86, 1.7), (60, 14, 17.05, 1.3), (190, 16, 17.05, 1.6), (308, 12, 17.05, 1.2), (20, 12, 15.1, 1.3),
          (150, 14, 15.1, 1.7))
# the brackets under the gallery, one to each of the collider's sides: their foot, the spring and the crown of the
# arches between them, how far out they reach, their width
TABLE = dict(foot=17.31, spring=17.62, crown=17.9, out=0.6, wide=0.26)
# the roof's (radius, height over the lamp room's floor)
DOME = ((2.72, 2.62), (2.50, 2.74), (2.36, 3.02), (2.14, 3.36), (1.80, 3.72), (1.34, 4.02), (0.80, 4.24), (0.44, 4.32))
RIBS = 12

STONE = (0.62, 0.60, 0.56)
BAND = (0.82, 0.34, 0.24)        # the red band (DESIGN 6.7: the island's knit takes it)
WASH = (0.80, 0.76, 0.68)         # the lime inside
OAK = (0.52, 0.39, 0.27)          # under the roof
IRON = (0.13, 0.15, 0.16)         # painted iron
COPPER = (0.36, 0.54, 0.48)       # the roof's verdigris: the one contrast of hue on the grey
BRASS = (0.78, 0.60, 0.30)
LENS = (0.80, 0.92, 0.90)
FLAG = ((0.56, 0.54, 0.50), (0.50, 0.48, 0.45))
ROPE = kit.ROPE
# the pawl of the crank's ratchet wheel (data/clockwork.tsv): the wheel's x, its pin on the housing and its tip in the teeth (north, over the floor); metres from the axis
PAWL = dict(x=-0.92, foot=(0.36, 0.96), tip=(0.295, 1.085))
LINEN, BLANKET = (0.88, 0.84, 0.75), (0.30, 0.42, 0.52)


def materials():
    return dict(shell=kit.flat("stone_lighthouse_A", STONE), band=kit.flat("stone_lighthouse_band_A", BAND),
                dressed=kit.flat("stone_lighthouse_dressed_A",
                                 kit.lighter(STONE)), turned=kit.flat("stone_lighthouse_turned_A",
                        kit.lighter(STONE)),
                block0=kit.flat("stone_lighthouse_block0_A",
                                kit.lighter(STONE, 0.10)), block1=kit.flat("stone_lighthouse_block1_A",
                        kit.lighter(STONE, 0.20)),
                block2=kit.flat("stone_lighthouse_block2_A",
                                tuple(0.92 * c for c in STONE)), joint=kit.flat("stone_lighthouse_joint_A",
                        tuple(0.80 * c for c in STONE)),
                bare=kit.flat("stone_lighthouse_bare_A", tuple(0.93 * c for c in STONE)), worn=kit.flat("stone_lighthouse_worn_A", tuple(0.86 * c for c in STONE)),
                stain=kit.flat("stone_lighthouse_stain_A",
                               tuple(0.94 * c for c in STONE)),
                wash=kit.flat("wash_lighthouse_A", WASH),
                flag0=kit.flat("stone_lighthouse_flag0", FLAG[0]), flag1=kit.flat("stone_lighthouse_flag1", FLAG[1]),
                oak=kit.flat("boards_lighthouse_A", OAK), plank=kit.flat("boards_lighthouse_plank", tuple(0.92 * c for c in OAK)),
                oak_dark=kit.flat("boards_lighthouse_dark_A", tuple(0.8 * c for c in OAK)),
                linen=kit.flat("cloth_lighthouse_linen", LINEN), blanket=kit.flat("cloth_lighthouse_blanket", BLANKET),
                enamel=kit.flat("paint_lighthouse_enamel", (0.92, 0.91, 0.86)), sun=kit.flat("paint_lighthouse_sun", (0.93, 0.70, 0.28)),
                iron=kit.flat("iron_lighthouse_A", IRON), copper=kit.flat("roof_lighthouse_A", COPPER),
                rib=kit.flat("roof_lighthouse_rib_A",
                             kit.lighter(COPPER, 0.18)), brass=kit.flat("iron_lighthouse_brass_A", BRASS),
                lens=kit.flat("glass_lighthouse_lens", LENS, both=True),
                glass=kit.flat("glass", kit.GLASS), door=kit.flat("door_lighthouse", kit.DOOR), rope=kit.flat("rope_lighthouse_A", ROPE),
                casing=kit.flat("paint_lighthouse_casing", kit.PAINT),
                paper=kit.flat("paint_lighthouse_paper", (0.86, 0.82, 0.70)))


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


def windows():
    """[(its side, the height of its foot and of its head over the ground room's floor, whether a room looks out of it)]."""
    return [(side, foot, foot + high, room) for side, foot, high, room in WINDOWS]


def window(b, Mm, side, z0, z1, room_side, za, zb):
    """A window: a hole through the wall, a step wider on the inner side; its reveals of dressed stone, a sill on two
    brackets and a frame under a hood outside, and in the middle of the wall the glass in its casing. The glass faces out
    alone, and a face turned away is not drawn, so the eye in the room looks out through the hole. `room_side`: a room is
    behind it, and its wall between the heights za and zb is drawn round the hole. The hole in the round wall outside is
    shell()'s."""
    f = Facet(side)
    d, half = -L["wall"], WINDOW["room"] / 2
    ea, eb, e0, e1 = (f.edge(z, d) for z in (za, zb, z0, z1))
    if room_side:                                                                # the wall of the room round the hole: under it, over it, and its two sides
        for q in ([(-ea, za), (ea, za), (e0, z0), (-e0, z0)], [(-e1, z1), (e1, z1), (eb, zb), (-eb, zb)],
                  [(-e0, z0), (-half, z0), (-half, z1), (-e1, z1)], [(half, z0), (e0, z0), (e1, z1), (half, z1)]):
            b.quad(Mm["wash"], [f.at(u, z, d) for u, z in q][::-1])
    turn = math.radians(WINDOW["turn"])
    room = [f.at(u, z, d) for u, z in ((-half, z0), (half, z0), (half, z1), (-half, z1))]
    out = [wall_at(f.a + t, z) for t, z in ((-turn, z0), (turn, z0), (turn, z1), (-turn, z1))]
    # the wall outside is round: its foot and its head have a point more
    middle = [wall_at(f.a, z0), None, wall_at(f.a, z1), None]
    for k in range(4):                                                           # the reveals
        n = (k + 1) % 4
        b.quad(Mm["dressed"], [p for p in (out[k], middle[k], out[n], room[n], room[k]) if p])

    def deep(p, q, share):
        return tuple(x + (y - x) * share for x, y in zip(p, q))
    pane = [deep(o, r, 0.45) for o, r in zip(out, room)]
    b.quad(Mm["glass"], pane)
    for k in range(4):
        b.tube(Mm["casing"], pane[k], pane[(k + 1) % 4], 0.035, n=4)
    b.tube(Mm["casing"], deep(pane[0], pane[1], 0.5), deep(pane[3], pane[2], 0.5), 0.022, n=4)
    for s in (0.36, 0.70):
        b.tube(Mm["casing"], deep(pane[0], pane[3], s), deep(pane[1], pane[2], s), 0.022, n=4)
    m = 1.0 / LH.radius(z0)                                                        # a metre round the wall, in radians
    # the jambs: long and short stones in turn
    for k in range(4):
        w = 0.30 if k % 2 == 0 else 0.20
        h0, h1 = z0 + (z1 - z0) * k / 4, z0 + (z1 - z0) * (k + 1) / 4
        for s in (-1, 1):
            block(b, Mm["turned"], *sorted((f.a + s * turn, f.a + s * (turn + w * m))), h0, h1, 0.05)
    block(b, Mm["turned"], f.a - turn - 0.30 * m, f.a + turn + 0.30 * m, z1, z1 + 0.22, 0.06)
    block(b, Mm["turned"], f.a - turn - 0.38 * m, f.a + turn + 0.38 * m, z1 + 0.22, z1 + 0.32, 0.15)      # the hood
    # the sill, on its brackets
    block(b, Mm["turned"], f.a - turn - 0.36 * m, f.a + turn + 0.36 * m, z0 - 0.13, z0, 0.15)
    for s in (-1, 1):
        block(b, Mm["turned"], f.a + s * turn - 0.08 * m, f.a + s * turn + 0.08 * m, z0 - 0.36, z0 - 0.13, 0.10)
    if room_side:
        f.slab(b, Mm["dressed"], -half - 0.04, half + 0.04, z0 - 0.06, z0, -L["wall"] - 0.05, -L["wall"] + 0.02)


def wall_at(a, z, d=0.0):
    """A point of the round wall: at the angle a, the height z over the ground room's floor, d out of the wall."""
    return polar(LH.radius(z) + d, a, F + z)


def strip(b, mat, low, high):
    """A band of quads between two rows of points, `low` and `high` from left to right as seen: its points are shared
    along it and with nothing else, so it shades round, with a sharp edge above and below."""
    bm = b.bm(mat)
    lo, hi = [bm.verts.new(p) for p in low], [bm.verts.new(p) for p in high]
    for k in range(len(lo) - 1):
        bm.faces.new([lo[k], lo[k + 1], hi[k + 1], hi[k]])


def arc(a0, a1):
    """The angles from a0 to a1 at the tower's sides, about."""
    n = max(1, int(math.ceil((a1 - a0) / (2 * math.pi / SIDES) - 0.25)))
    return [a0 + (a1 - a0) * k / n for k in range(n + 1)]


def block(b, mat, a0, a1, z0, z1, out, flat=False):
    """A stone in the round wall, from the angle a0 to a1 and the height z0 to z1, `out` proud of it, its edges sharp.
    Its face follows the wall; `flat`: it is cut flat from edge to edge, so the light falls on each stone as a whole
    and the edge of the shade goes round them in steps."""
    t = [a0, a1] if flat else arc(a0, a1)
    wall, face = (lambda z: [wall_at(a, z, -0.01) for a in t]), (lambda z: [wall_at(a, z, out) for a in t])
    strip(b, mat, face(z0), face(z1))
    strip(b, mat, face(z1), wall(z1))
    strip(b, mat, wall(z0), face(z0))
    for a, k in ((a0, 0), (a1, -1)):
        q = [wall_at(a, z0, -0.01), wall_at(a, z0, out), wall_at(a, z1, out), wall_at(a, z1, -0.01)]
        b.quad(mat, q if k == 0 else q[::-1])


def moulding(b, mat, profile, a0=0.0, a1=2 * math.pi):
    """A profile [(out of the wall, height)], from its foot up, run round the tower from the angle a0 to a1: round along
    it, sharp between its members."""
    t = arc(a0, a1)
    for (d0, z0), (d1, z1) in zip(profile, profile[1:]):
        strip(b, mat, [wall_at(a, z0, d0) for a in t], [wall_at(a, z1, d1) for a in t])


def lower_stage(b, Mm, rng):
    """The coursed stage: rows of blocks in three near tones over a darker joint, each row's joints away from those of
    the row under it, up to the portal's stones."""
    z0, z1 = BLOCKS["z"]
    high = (z1 - z0) / BLOCKS["rows"]
    ends = []
    for row in range(BLOCKS["rows"]):
        foot, head = z0 + high * row, z0 + high * (row + 1)
        # the blocks go in behind the portal: its jambs, then its arch
        over = 0.5 * (foot + head) - PORTAL["lintel"][1]
        jamb, arch = PORTAL["half"] - PORTAL["step"] - 0.03, PORTAL["half"] - 0.02
        half = jamb if over < 0 else math.sqrt(max(0.0, arch ** 2 - over ** 2)) - 0.1
        clear = math.asin(max(0.0, half) / LH.radius(foot))
        at, last, last_ends = clear, 2 * math.pi - clear, ends
        ends = []
        while at < last - 1e-6:
            wide = math.radians(rng.uniform(*BLOCKS["wide"]))
            if any(abs(at + wide - e) < math.radians(3.0) for e in last_ends):
                wide += math.radians(4.0)
            to = at + wide
            if last - to < math.radians(7.0):                                    # the last stone, or the last two
                to = last if last - at < math.radians(13.0) else 0.5 * (at + last)
            j = 0.5 * BLOCKS["joint"] / LH.radius(foot)
            block(b, Mm[rng.choice(("block0", "block0", "block1", "block2"))], at + j, to - j,
                  foot + 0.5 * BLOCKS["joint"], head - 0.5 * BLOCKS["joint"], BLOCKS["out"], flat=True)
            ends.append(to)
            at = to


def shaft_stones(b, Mm, rng):
    """The bare stones of the plain shaft: a few courses in a ragged patch where the plaster is off, so the wall is told
    as stone without a grid over all of it."""
    for deg, wide, foot, rows in STONES:
        reach = [math.radians(0.5 * wide * (rng.uniform(0.72, 1.0) if row % 2 else rng.uniform(0.4, 0.62)))
                 for row in range(rows)]
        for row, half in enumerate(reach):
            ends = [-half]
            while half - ends[-1] > math.radians(13.0):
                ends.append(ends[-1] + math.radians(rng.uniform(7.0, 12.0)))
            ends.append(half)
            z, a = foot + row * COURSED, math.radians(deg)
            for a0, a1 in zip(ends, ends[1:]):
                if a1 - a0 > math.radians(3.0):
                    block(b, Mm[rng.choice(("block0", "block1", "block2", "block0"))], a + a0 + 0.003, a + a1 - 0.003,
                          z + 0.012, z + COURSED - 0.012, 0.038, flat=True)
        n = int(wide / 1.5)
        most = max(reach) + math.radians(1.2)
        angles = [most * (2 * k / n - 1) for k in range(n + 1)]
        low, high = [], []
        for t in angles:                                                         # the edge of the plaster round them
            on = [row for row, half in enumerate(reach) if half + math.radians(1.3) > abs(t)]
            low.append(foot + min(on) * COURSED - rng.uniform(0.02, 0.10))
            high.append(foot + (max(on) + 1) * COURSED + rng.uniform(0.02, 0.10))
        turn = math.radians(deg)
        strip(b, Mm["bare"], [wall_at(turn + t, z, 0.012) for t, z in zip(angles, low)],
              [wall_at(turn + t, z, 0.012) for t, z in zip(angles, high)])


def stains(b, Mm, rng):
    """What the rain left under the courses and the sills: two broad streaks side by side, one shorter, flat in
    colour."""
    for deg, wide, top, long in STAINS:
        streaks = [(0.32 * wide, 0.30 * wide, long),
                   (0.74 * wide, 0.22 * wide, long * rng.uniform(0.45, 0.7))]
        n = int(wide / 0.7)
        angles, low = [], []
        for k in range(n + 1):
            u = wide * k / n
            deep = [0.05]
            deep += [y - w * 0.04 * (1 - math.sqrt(1 - ((u - c) / w) ** 2)) for c, w, y in streaks if abs(u - c) < w]
            angles.append(math.radians(deg - wide / 2 + u))
            low.append(top - max(deep))
        least = 11.0 if top > 11.0 else 0.0                                      # none runs over the red band
        strip(b, Mm["stain"], [wall_at(a, max(z, least), 0.018) for a, z in zip(angles, low)],
              [wall_at(a, top, 0.018) for a in angles])


def portal(b, Mm):
    """The door's surround: jambs of long and short stones, a lintel under a small cornice, over it an arch of nine
    stones round a rising sun, the light of the house. Its front is a plane that leans in with the tower, so toward its
    sides it stands free of the round wall and throws a shadow."""
    P, reveal = PORTAL, math.sin(math.pi / N)

    def at(u, z, d):
        return (CX + LH.radius(z) + d, CY + u, F + z)

    def stone(mat, front, d, back=-0.45):
        """A stone with the outline `front` [(along, height)], anticlockwise as seen from the road, d out."""
        near, far = [at(u, z, d) for u, z in front], [at(u, z, back) for u, z in front]
        b.quad(Mm[mat], near)
        for k in range(len(near)):
            n = (k + 1) % len(near)
            b.quad(Mm[mat], [far[k], far[n], near[n], near[k]])

    def box(mat, u0, u1, z0, z1, d):
        stone(mat, [(u0, z0), (u1, z0), (u1, z1), (u0, z1)], d)
    foot, head = P["lintel"]
    for s in (-1, 1):
        for k in range(5):
            z0, z1 = foot * k / 5, foot * (k + 1) / 5
            wide = P["half"] - (P["step"] if k % 2 else 0.0)
            q = [(LH.radius(z0) * reveal, z0 + 0.008), (wide, z0 + 0.008), (wide, z1 - 0.008),
                 (LH.radius(z1) * reveal, z1 - 0.008)]
            stone("dressed", q if s > 0 else [(-u, z) for u, z in q][::-1],
                  P["out"] + (0.02 if k == 0 else 0.0 if k % 2 else 0.012))
    box("dressed", -P["half"] - 0.04, P["half"] + 0.04, foot, head - 0.1, P["out"] + 0.03)
    box("dressed", -P["half"] - 0.12, P["half"] + 0.12, head - 0.1, head, P["out"] + 0.12)
    r1 = P["half"] - 0.02
    r0 = r1 - P["ring"]

    def on(r, deg):
        return (r * math.cos(math.radians(deg)), head + r * math.sin(math.radians(deg)))
    # the field, the rays on it, the disc they come from
    stone("block2", [on(r0 + 0.02, 180 * k / 12) for k in range(13)], P["out"] - 0.06)
    for k in range(P["rays"]):
        a = 180 * (k + 0.5) / P["rays"]
        stone("block1", [on(0.30, a - 5), on(r0 - 0.03, a - 9), on(r0 - 0.03, a + 9), on(0.30, a + 5)], P["out"] - 0.02)
    stone("dressed", [on(0.24, 180 * k / 8) for k in range(9)], P["out"] + 0.01)
    for k in range(9):                                                           # the arch, its keystone larger
        key = k == 4
        a0, a1 = 20 * k + (0.5 if not key else -1.5), 20 * (k + 1) - (0.5 if not key else -1.5)
        ro = r1 + (0.12 if key else 0.0)
        stone("dressed", [on(r0 - (0.03 if key else 0.0), a0), on(ro, a0), on(ro, (a0 + a1) / 2), on(ro, a1),
                          on(r0 - (0.03 if key else 0.0), a1), on(r0, (a0 + a1) / 2)],
              P["out"] + (0.07 if key else 0.03))


def gallery_table(b, Mm):
    """What carries the gallery: a bracket under each side with a hollow curve, small arches from one to the next, and
    the slab's edge moulded over them."""
    T = TABLE
    top, mat, out = TOP - F - 0.4, Mm["turned"], T["out"]
    # out, height
    curve = [(0.10 + (out - 0.10) * (1 - math.cos(0.5 * math.pi * k / 5)),
              T["foot"] + (T["crown"] - T["foot"]) * math.sin(0.5 * math.pi * k / 5)) for k in range(6)]
    for i in range(N):
        a = 2 * math.pi * (i + 0.5) / N
        w = 0.5 * T["wide"]
        ta, ca = (-math.sin(a), math.cos(a)), (math.cos(a), math.sin(a))

        def at(d, z, u):
            r = LH.radius(z) + d
            return (CX + r * ca[0] + u * ta[0], CY + r * ca[1] + u * ta[1], F + z)
        side = [(-0.05, T["foot"])] + curve + [(out, top), (-0.05, top)]
        b.quad(Mm["dressed"], [at(d, z, -w) for d, z in side])
        b.quad(Mm["dressed"], [at(d, z, w) for d, z in side][::-1])
        front = side[:-1]
        for p, q in zip(front, front[1:]):
            b.quad(Mm["dressed"], [at(*p, -w), at(*p, w), at(*q, w), at(*q, -w)])
        # the arch to the next bracket
        a0, a1 = a + w / (LH.radius(top) + out), a + 2 * math.pi / N - w / (LH.radius(top) + out)
        n = 8
        t = [a0 + (a1 - a0) * k / n for k in range(n + 1)]
        h = [T["spring"] + (T["crown"] - T["spring"]) * math.sqrt(max(0.0,
                                                                      1 - (2 * k / n - 1) ** 2)) for k in range(n + 1)]
        strip(b, mat, [wall_at(x, z, out - 0.04) for x, z in zip(t, h)], [wall_at(x, top, out - 0.04) for x in t])
        strip(b, mat, [wall_at(x, z, out - 0.24) for x, z in zip(t, h)], [wall_at(x, z, out - 0.04) for x, z in zip(t,
                h)])
    r = L["gallery_r"] - LH.radius(TOP - F)
    z = TOP - F
    moulding(b, mat, ((out - 0.06, z - 0.42), (r + 0.02, z - 0.34), (r + 0.02, z - 0.24), (r + 0.09, z - 0.20),
                      (r + 0.09, z - 0.05), (r + 0.04, z), (r - 0.08, z + 0.005)))


def dome(b, Mm):
    """The lamp room's roof: a gutter, a dome of copper with its ribs, the vent of the lamp's smoke, a ball and a wind
    vane."""
    n = 48
    ring = lambda r, z: [polar(r, 2 * math.pi * k / n, TOP + z) for k in range(n + 1)]
    bm = b.bm(Mm["copper"])
    rows = [[bm.verts.new(p) for p in ring(r, z)[:-1]] for r, z in DOME]
    for lo, hi in zip(rows, rows[1:]):
        for k in range(n):
            bm.faces.new([lo[k], lo[(k + 1) % n], hi[(k + 1) % n], hi[k]])
    # the gutter: the drip of the eave
    for (r0, z0), (r1, z1) in (((2.60, 2.40), (2.82, 2.46)), ((2.82, 2.46), (2.82, 2.60)),
                               ((2.82, 2.60), (2.68, 2.63))):
        strip(b, Mm["copper"], ring(r0, z0), ring(r1, z1))
    for k in range(RIBS):
        a = 2 * math.pi * (k + 0.5) / RIBS
        for (r0, z0), (r1, z1) in zip(DOME, DOME[1:]):
            b.tube(Mm["rib"], polar(r0, a, TOP + z0), polar(r1, a, TOP + z1), 0.05, n=4)
    # the vent: its foot, its drum, its hat
    for r0, z0, r1, z1 in ((0.56, 4.28, 0.50, 4.40), (0.36, 4.40, 0.36, 4.74), (0.62, 4.74, 0.10, 5.04)):
        b.tube(Mm["rib"], (CX, CY, TOP + z0), (CX, CY, TOP + z1), r0, n=16, r2=r1)
    b.sphere(Mm["copper"], (CX, CY, TOP + 5.14), 0.17, subdiv=2)
    b.tube(Mm["iron"], (CX, CY, TOP + 5.2), (CX, CY, TOP + 6.0), 0.035, n=4)
    # the vane: an arrow into the wind of the evening
    z, a = TOP + 5.66, math.radians(38.0)
    ux, uy = math.cos(a), math.sin(a)
    at = lambda u, h: (CX + u * ux, CY + u * uy, z + h)
    b.tube(Mm["iron"], at(-0.62, 0.0), at(0.62, 0.0), 0.028, n=4)
    for q in ([at(0.5, -0.17), at(0.92, 0.0), at(0.5, 0.17)], [at(-0.72, -0.20), at(-0.36, -0.05), at(-0.36, 0.05),
                                                               at(-0.72, 0.20), at(-0.62, 0.0)]):
        b.quad(Mm["iron"], q)
        b.quad(Mm["iron"], q[::-1])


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
    """The tower's walls on the generator's radii: the outer stone and the red band, the lime inside the two rooms, the door's gap and the windows' left."""
    zs = [z for z in LH.levels() if z not in (13.0, 16.0)]                       # (they lie on the straight line from 11 m up: one face, so a window fits into it)
    door = int(round(L["door_deg"] / (360.0 / N))) % N
    in_door = lambda i, k: i == door and zs[k + 1] <= 2.4 + 1e-6 and zs[k] >= -1e-6
    room = (LOW - 0.1, TOP - F)                                                  # the wall of the keeper's room: from under its floor up to the lamp room's
    for side, z0, z1, room_side in windows():
        if any(z0 < z < z1 + 0.05 for z in zs):
            raise ValueError("a window crosses a level of the wall")
        window(b, Mm, side, z0, z1, room_side, *room)
    # the round outside: a ring at each level and at each window's foot and head
    outer = sorted({*zs, *(z for w in windows() for z in w[1:3]), *BLOCKS["z"]})
    turn = 2 * math.pi / SIDES
    gaps = [(side_angle(door), side_angle(door + 1), 0.0, 2.4)] + [(Facet(side).a - math.radians(WINDOW["turn"]),
                                                                    Facet(side).a + math.radians(WINDOW["turn"]), z0,
    z1) for side, z0, z1, _room in windows()]
    for lo, hi in zip(outer, outer[1:]):
        middle = 0.5 * (lo + hi)
        mat = "joint" if BLOCKS["z"][0] - 0.05 < middle < BLOCKS["z"][1] else "band" if 9.0 < middle < 11.0 else "shell"
        bm = b.bm(Mm[mat])
        for k in range(SIDES):
            a = (k + 0.5) * turn
            if any(abs((a - 0.5 * (g0 + g1) + math.pi) % (2 * math.pi) - math.pi) < 0.5 * (g1 - g0) and h0 < middle < h1 for g0, g1, h0, h1 in gaps):
                continue
            bm.faces.new([bm.verts.new(wall_at(k * turn + x, z)) for x, z in ((0.0, lo), (turn, lo), (turn, hi), (0.0,
                    hi))])
    inner = lambda z: (LH.radius(z) - L["wall"], F + z)
    lathe(b.bm(Mm["wash"]), [inner(z) for z in (*(z for z in zs if z < L["ground"]), L["ground"] + 0.05)], False, in_door)
    looks_out = {side for side, _z0, _z1, room_side in windows() if room_side}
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
    portal(b, Mm)
    # the base ends in the portal's stones: the way in stays level
    clear = math.asin((PORTAL["half"] - PORTAL["step"] - 0.05) / LH.radius(0.0))
    moulding(b, Mm["turned"], BASE, clear, 2 * math.pi - clear)
    for foot_z, high, out in COURSES:
        moulding(b, Mm["turned"], ((0.0, foot_z), (0.4 * out, foot_z + 0.12 * high), (0.4 * out, foot_z + 0.4 * high),
                                   (out, foot_z + 0.55 * high), (out, foot_z + 0.85 * high), (0.0, foot_z + high)))
    rng = random.Random(17)
    lower_stage(b, Mm, rng)
    shaft_stones(b, Mm, rng)
    stains(b, Mm, rng)
    b.quad(Mm["dressed"], [polar(r, a, F + 0.012) for r, a in ((foot - L["wall"], a0), (foot + 0.08, a0), (foot + 0.08, a1), (foot - L["wall"], a1))])      # and its sill, in the floor
    gallery_table(b, Mm)


def door_leaf(b, Mm):
    """The door's leaf of planks, open into the room, square to the wall."""
    a1 = side_angle(1)
    ri = LH.radius(0.0) - L["wall"]
    hx, hy, _ = polar(ri, a1, F)
    b.cube(Mm["door"], Matrix.Translation((hx - 0.6, hy - 0.05, F + 1.15)), (1.2, 0.06, 2.3))


def floor(b, Mm):
    """The ground room's floor of flags: rings of slabs in two greys."""
    ri = LH.radius(0.0) - L["wall"]
    rs = [0.0, 0.9, 1.8, 2.7, ri]
    for k in range(len(rs) - 1):
        n = 6 * max(1, k)
        for i in range(n):
            a0, a1 = 2 * math.pi * (i + 0.5 * k) / n, 2 * math.pi * (i + 1 + 0.5 * k) / n
            m = Mm["flag0"] if (i + k) % 2 == 0 else Mm["flag1"]
            bm = b.bm(m)
            p = [polar(rs[k] + 0.02, a0 + 0.01, F + 0.01), polar(rs[k + 1] - 0.02, a0 + 0.01, F + 0.01),
                 polar(rs[k + 1] - 0.02, a1 - 0.01, F + 0.01), polar(rs[k] + 0.02, a1 - 0.01, F + 0.01)]
            bm.faces.new([bm.verts.new(q) for q in p])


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
    """A shut trap in the face of a floor (`side` 1) or a ceiling (-1) at the height z: its boards, two iron straps, an iron ring."""
    lift = lambda h: sorted((z, z + side * h))
    at_axis(b, Mm["oak_dark"], x0, x1, y0, y1, *lift(0.015))
    for x in (x0 + 0.12, x1 - 0.12):
        at_axis(b, Mm["iron"], x - 0.025, x + 0.025, y0 + 0.03, y1 - 0.03, *lift(0.022))
    x, y, r = 0.5 * (x0 + x1), y0 + 0.14, 0.05
    ring = [(CX + x + r * math.cos(math.pi * k / 4), CY + y + r * math.sin(math.pi * k / 4), F + z + side * 0.024) for k in range(9)]
    for p, q in zip(ring, ring[1:]):
        b.tube(Mm["iron"], p, q, 0.008, n=4)


def ground_room(b, Mm):
    """Over the flags a ceiling of boards on two beams, a ladder to a shut trap in it."""
    z = L["ground"]
    r = LH.radius(z) - L["wall"] + 0.05
    boards(b, Mm, z, r, up=False)
    beams(b, Mm, z, r, (-1.2, 1.2))
    up = K["up"]
    ladder(b, Mm, up, 0.0, z, z)
    trap(b, Mm, up["x"] + 0.10, up["x"] + 0.90, up["y"] - 0.40, up["y"] + 0.40, z, -1)


def keeper_room(b, Mm):
    """The keeper's room: five large things (the bed, the table, the windows, the casing of the weight, the ladder), and on them a logbook, two cups and a child's drawing."""
    boards(b, Mm, LOW, LH.radius(LOW) - L["wall"] + 0.05)
    r = LH.radius(HIGH) - L["wall"] + 0.05
    boards(b, Mm, HIGH, r, (LH.hatch(),), up=False)
    beams(b, Mm, HIGH, r, (-0.75, 0.95))
    trap(b, Mm, *K["trap"], LOW, 1)
    hole_rail(b, Mm, K["trap"], K["trap"][1], LOW)
    ladder(b, Mm, K["ladder"], LOW, L["top"], L["top"] + K["ladder"]["over"])
    casing(b, Mm)
    bed(b, Mm)
    table(b, Mm)
    drawing(b, Mm)


def casing(b, Mm):
    """The casing that the weight runs down in, on the axis: boards between four posts, two iron bands."""
    s, middle, high = K["shaft"], 0.5 * (LOW + HIGH), HIGH - LOW
    for turn in range(4):
        t = Matrix.Translation((CX, CY, F)) @ Matrix.Rotation(0.5 * math.pi * turn, 4, "Z")
        for k in range(3):
            b.cube(Mm["oak" if (k + turn) % 2 else "plank"], t @ Matrix.Translation((s - 0.03, 0.14 * (k - 1), middle)), (0.03, 0.138, high))
        b.cube(Mm["oak_dark"], t @ Matrix.Translation((s - 0.03, s - 0.03, middle)), (0.06, 0.06, high))
        for z in (LOW + 0.45, HIGH - 0.60):
            b.cube(Mm["iron"], t @ Matrix.Translation((s + 0.002, 0.0, z)), (0.012, 2 * s + 0.016, 0.05))


def bed(b, Mm):
    """The bed under the north wall, its head to the west: a frame, the mattress, a blanket with the sheet turned down over it, a pillow."""
    x0, x1, y0, y1, high = K["bed"]
    for x, top in ((x0, high + 0.42), (x1 - 0.05, high + 0.12)):
        at_axis(b, Mm["oak_dark"], x, x + 0.05, y0, y1, LOW + 0.10, LOW + top)
        for y in (y0, y1 - 0.06):
            at_axis(b, Mm["oak_dark"], x, x + 0.06, y, y + 0.06, LOW, LOW + top + 0.05)
    at_axis(b, Mm["oak"], x0 + 0.05, x1 - 0.05, y0 + 0.01, y1 - 0.01, LOW + 0.20, LOW + 0.34)
    at_axis(b, Mm["linen"], x0 + 0.05, x1 - 0.05, y0 + 0.03, y1 - 0.03, LOW + 0.34, LOW + high)
    at_axis(b, Mm["blanket"], x0 + 0.62, x1 - 0.045, y0 + 0.005, y1 - 0.02, LOW + 0.26, LOW + high + 0.025)
    at_axis(b, Mm["linen"], x0 + 0.50, x0 + 0.68, y0 + 0.003, y1 - 0.018, LOW + 0.30, LOW + high + 0.032)
    pillow = Matrix.Translation((CX + x0 + 0.27, CY + 0.5 * (y0 + y1), F + LOW + high + 0.05)) @ Matrix.Rotation(-0.12, 4, "Y")
    b.cube(Mm["linen"], pillow, (0.34, 0.54, 0.11))


def table(b, Mm):
    """The table by the west window: the logbook open on it, two cups, the smaller one Sora's."""
    x0, x1, y0, y1, high = K["table"]
    top = LOW + high
    at_axis(b, Mm["oak"], x0, x1, y0, y1, top - 0.04, top)
    at_axis(b, Mm["oak_dark"], x0 + 0.05, x1 - 0.05, y0 + 0.05, y1 - 0.05, top - 0.13, top - 0.04)
    for x in (x0 + 0.03, x1 - 0.09):
        for y in (y0 + 0.03, y1 - 0.09):
            at_axis(b, Mm["oak_dark"], x, x + 0.06, y, y + 0.06, LOW, top - 0.04)
    book = Matrix.Translation((CX + x1 - 0.22, CY + y0 + 0.34, F + top)) @ Matrix.Rotation(0.18, 4, "Z")
    b.cube(Mm["door"], book @ Matrix.Translation((0.0, 0.0, 0.006)), (0.30, 0.46, 0.012))
    for v in (-1, 1):
        b.cube(Mm["paper"], book @ Matrix.Translation((0.0, 0.108 * v, 0.022)), (0.27, 0.205, 0.02))
        for line in range(5 if v < 0 else 3):
            b.cube(Mm["iron"], book @ Matrix.Translation((-0.09 + 0.04 * line, 0.108 * v, 0.0325)), (0.004, 0.15, 0.002))
    foot = F + top
    for x, y, r, tall, stripe in ((x0 + 0.20, y1 - 0.17, 0.045, 0.10, "blanket"), (x0 + 0.34, y1 - 0.28, 0.036, 0.07, "band")):
        x, y = CX + x, CY + y
        b.tube(Mm["enamel"], (x, y, foot), (x, y, foot + tall), r, n=12)
        b.tube(Mm[stripe], (x, y, foot + tall - 0.025), (x, y, foot + tall - 0.012), r + 0.002, n=12)
        b.tube(Mm["oak_dark"], (x, y, foot + tall), (x, y, foot + tall + 0.001), r - 0.008, n=12)
        b.box(Mm["enamel"], x + r - 0.004, x + r + 0.022, y - 0.006, y + 0.006, foot + 0.3 * tall, foot + 0.8 * tall)


def drawing(b, Mm):
    """A child's drawing on the wall over the bed: the sea, the sun, the tower with its red band and its light, two who hold hands."""
    f, z, wall = Facet(4), LOW + 1.32, -L["wall"]
    for mat, u0, u1, z0, z1, over in (("paper", -0.20, 0.20, 0.0, 0.30, 0), ("blanket", -0.19, 0.19, 0.01, 0.08, 1), ("sun", -0.15, -0.09, 0.21, 0.27, 1),
                                      ("block2", 0.07, 0.12, 0.08, 0.25, 1), ("band", 0.07, 0.12, 0.15, 0.18, 2), ("sun", 0.075, 0.115, 0.25, 0.275, 1),
                                      ("door", -0.06, -0.03, 0.08, 0.17, 1), ("band", 0.0, 0.025, 0.08, 0.14, 1), ("iron", -0.03, 0.0, 0.125, 0.131, 1),
                                      ("copper", -0.057, -0.033, 0.17, 0.195, 1), ("copper", 0.002, 0.023, 0.14, 0.163, 1)):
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
    well(b, Mm["iron"], -s, s, -s, s, LOW + 0.5, L["top"])
    b.quad(Mm["iron"], [(CX + u * s, CY + v * s, F + LOW + 0.5) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    for q in ((-s - 0.05, -s, -s - 0.05, s + 0.05), (s, s + 0.05, -s - 0.05, s + 0.05), (-s, s, -s - 0.05, -s), (-s, s, s, s + 0.05)):      # its brass rim
        at_axis(b, Mm["brass"], *q, L["top"] - 0.02, L["top"] + 0.02)
    for k in range(4):                                                           # four legs, a foot under each, a brace from each to the plate
        a = math.radians(45 + 90 * k)
        b.tube(Mm["iron"], polar(r - 0.04, a, z(0.0)), polar(r - 0.09, a, z(high - 0.04)), 0.03, n=6)
        b.tube(Mm["iron"], polar(r - 0.04, a, z(0.0)), polar(r - 0.04, a, z(0.04)), 0.06, n=8)
        b.tube(Mm["iron"], polar(r - 0.08, a, z(high - 0.26)), polar(r - 0.26, a, z(high - 0.05)), 0.014, n=4)
    turned(b, Mm["iron"], z(high - 0.05), z(high), r, n=24)
    lens, foot, head = G["lens"]
    turned(b, Mm["brass"], z(high), z(foot), lens + 0.03, n=24)
    band = (head - foot) / 7
    for k in range(7):                                                           # KEEP IN SYNC: src/scene/Lamps.h kLanternAt, LanternAcross
        h0, h1 = z(foot + band * k), z(foot + band * (k + 1))
        m = (k + 0.5 - 3.5) / 3.5
        wide = lens * (1.0 - 0.22 * m * m)
        b.tube(Mm["lens"], (CX, CY, h0 + 0.012), (CX, CY, h1 - 0.012), wide, n=16)
        b.tube(Mm["brass"], (CX, CY, h1 - 0.012), (CX, CY, h1 + 0.012), wide + 0.02, n=16)
    turned(b, Mm["brass"], z(head + 0.012), z(head + 0.05), 0.30, n=16)
    turned(b, Mm["brass"], z(head + 0.05), z(2.41), 0.09, n=12)                  # the pipe of the lamp's smoke, to the vent of the dome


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


def leaf(b, Mm, hinge, end):
    """A leaf of the lamp room's doors, folded back outside over the next pane: a frame, an iron panel in its foot. The glass is not drawn, as in the lantern."""
    r = GLASS_R + 0.09
    foot, head, mid = TOP + 0.05, TOP + 2.3, TOP + 0.8
    for a in (hinge, end):
        b.tube(Mm["iron"], polar(r, a, foot), polar(r, a, head), 0.03, n=4)
    for z in (foot, mid, head):
        b.tube(Mm["iron"], polar(r, hinge, z), polar(r, end, z), 0.03, n=4)
    q = [polar(r, hinge, foot), polar(r, end, foot), polar(r, end, mid), polar(r, hinge, mid)]
    b.quad(Mm["iron"], q)
    b.quad(Mm["iron"], q[::-1])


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


def lamp_room(b, Mm):
    """The floor of boards with the hatch, the gallery and its corbelled slab, the rail, the parapet and the glass, the copper roof, the great lens."""
    r_in = LH.radius(TOP - F) - L["wall"]
    s = G["hole"]
    boards(b, Mm, L["top"], r_in + 0.05, (LH.hatch(), (-s, s, -s, s)))
    hatch(b, Mm)
    gr = L["gallery_r"]
    # (it ends within the wall: from the wall's inner side its edge came through the lime as a broken line)
    ring_band(b, Mm["joint"], r_in + 0.25, gr - 0.012, TOP - 0.4, TOP - 0.012, n=36)
    gallery_flags(b, Mm, r_in + 0.3 + FLAGS["joint"], gr)                       # (a joint round the sill of the lantern too)
    # the sill of the lantern, over the top of the wall: between the wall and the foot of the glass the sky showed from
    # below, a thin slit all round
    ring_band(b, Mm["dressed"], GLASS_R * math.cos(math.pi / 18) - 0.05, r_in + 0.3, TOP - 0.12, TOP + 0.006, n=36,
              inner=True)
    posts = 24                                                                   # the rail: posts, a top rail and a middle one
    for k in range(posts):
        a = 2 * math.pi * k / posts
        foot = polar(gr - 0.1, a, TOP)
        head = polar(gr - 0.1, a, TOP + 1.0)
        b.tube(Mm["iron"], foot, head, 0.035, n=4)
        b.sphere(Mm["iron"], (head[0], head[1], head[2] + 0.05), 0.055, subdiv=3)
        a2 = 2 * math.pi * (k + 1) / posts
        for h in (1.0, 0.5):
            b.tube(Mm["iron"], polar(gr - 0.1, a, TOP + h), polar(gr - 0.1, a2, TOP + h), 0.025 if h == 1.0 else 0.015, n=4)
    for k in range(18):                                                          # the lantern: a low iron parapet, glass over it, its two doors (two sides each) open
        a0, a1 = 2 * math.pi * k / 18, 2 * math.pi * (k + 1) / 18
        if not {k, (k - 1) % 18} <= DOORS:                                       # no bar in the middle of a door
            b.tube(Mm["iron"], polar(GLASS_R, a0, TOP), polar(GLASS_R, a0, TOP + 2.4), 0.05, n=4)
        if k in DOORS:
            leaf(b, Mm, *((a0, a0 - (a1 - a0)) if (k + 1) % 18 in DOORS else (a1, a1 + (a1 - a0))))
            continue
        bm = b.bm(Mm["iron"])                                                    # the parapet; the glass over it is not drawn (the town's glass is a dark
        q = [polar(GLASS_R, a0, TOP), polar(GLASS_R, a1, TOP), polar(GLASS_R, a1, TOP + 0.8), polar(GLASS_R, a0, TOP + 0.8)]   # pane, and
        bm.faces.new([bm.verts.new(v) for v in q])                               # here the sky is seen through it): the bars say glass, the
        bm.faces.new([bm.verts.new(v) for v in q[::-1]])                         # generator's panes still hold the body
        b.tube(Mm["iron"], polar(GLASS_R, a0, TOP + 1.6), polar(GLASS_R, a1, TOP + 1.6), 0.03, n=4)
    ring_band(b, Mm["iron"], GLASS_R - 0.06, GLASS_R + 0.07, TOP + 2.28, TOP + 2.41, n=18, inner=True)      # the ring beam on the heads of the posts, over the doors too
    ring_band(b, Mm["copper"], 0.0, 2.65, TOP + 2.4, TOP + 2.6, n=24)            # the ceiling
    dome(b, Mm)
    great_lamp(b, Mm)
    clockwork(b, Mm)
    lx, ly = LH.keeper_things([])[1]
    a = math.atan2(ly - CY, lx - CX)
    t = Matrix.Translation((lx, ly, TOP)) @ Matrix.Rotation(a, 4, "Z")            # the keeper's lectern, the log closed on it; his stool and oil can
    b.cube(Mm["oak"], t @ Matrix.Translation((0, 0, 0.5)), (0.08, 0.08, 1.0))
    b.cube(Mm["oak"], t @ Matrix.Translation((0, 0, 1.02)) @ Matrix.Rotation(-0.35, 4, "Y"), (0.36, 0.44, 0.04))
    b.cube(Mm["paper"], t @ Matrix.Translation((0.01, 0, 1.07)) @ Matrix.Rotation(-0.35, 4, "Y"), (0.24, 0.32, 0.05))
    sx, sy, _ = polar(1.25, a - 0.1, TOP)                                     # (the way to the west door stays free)
    b.box(Mm["oak"], sx - 0.18, sx + 0.18, sy - 0.18, sy + 0.18, TOP + 0.42, TOP + 0.46)
    for du, dv in ((-0.15, -0.15), (0.12, -0.15), (-0.15, 0.12), (0.12, 0.12)):
        b.box(Mm["oak"], sx + du, sx + du + 0.03, sy + dv, sy + dv + 0.03, TOP, TOP + 0.42)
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
    ground_room(b, Mm)
    keeper_room(b, Mm)
    lamp_room(b, Mm)
    # the turned surfaces: weld so they shade round
    for mat in ("shell", "band", "joint", "wash"):
        bm = b.bm(Mm[mat])
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    b.objects("lighthouse_A", smooth=tuple(Mm[m].name for m in ("shell", "band", "wash", "lens", "copper", "joint", "bare", "turned", "stain")))
