"""The lighthouse (DESIGN 8.11, 5.2, 6.3; island/parts/lighthouse.py): the landmark of the first frame and the room of the keeper's log, drawn over the
generator's tower, which stays its collider (a round tower is not made of the plan's boxes): every surface the body touches (the walls, the newel,
the stair, the floor of the lamp room, the gallery) is drawn on the generator's own numbers (spec.LIGHT, radius(), stair_line()).

The tower of grey weathered stone (6.3: a white one would glow against the night sky) is round outside (SIDES), its
trim a step lighter: a moulded base, a lowest stage of coursed blocks, moulded string courses, a portal with a rising
sun over the door, a table of brackets and small arches under the gallery; a few stones stand out of the plain shaft,
and the rain has left stains under the courses. Three windows are cut through the wall beside the stair. Inside it is
lime-washed, the stair a spiral of oak treads round the newel with a rope for a handrail; up top the lamp room, a low
iron parapet and glass above it, two doors in it (east and west, their leaves folded back), the great lens on its brass
pedestal (dark glass: the game lights it, src/scene/Lamps.h AddLantern), a ribbed copper dome gone green with a vent
and a wind vane on it.

A, the fair's evening: the door open, the keeper's lectern with the log closed on it (the log of B is a thing of the town file), his stool and oil can
by the lens. B: the stone keeps, the iron goes (rust: the parapet, the rail, a post bent, a length of it
gone), the glass (five panes broken out: the glass is told by its bars, not drawn), the door (fallen in), the rope (rotted to lengths); the oak under the roof keeps, greyed; gulls nest on
the gallery.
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
DOORS = {0, 17, 8, 9}                                              # the sides of it left open: a door on the east and one on the west (the same)
WINDOWS = ((8, 1, 0.0), (14, 2, 0.0), (2, 0, 0.0))                 # the windows of the stair: the side of the tower, the turn of the stair under it, how far it is moved up
# UNITS: metres, `turn` degrees: half its width outside, round the tower (one side of SIDES); its width in the room, its
# height, its foot over the tread
WINDOW = dict(turn=5.0, room=0.72, high=1.1, sill=0.55)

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
# B: bare stone where the red paint fell: (degrees, wide, height, half its height)
PEELED = ((5, 14, 9.9, 0.45), (48, 10, 10.3, 0.3), (96, 16, 9.6, 0.4), (205, 18, 10.0, 0.5), (285, 12, 9.7, 0.4),
          (330, 9, 10.4, 0.28))
# the brackets under the gallery, one to each of the collider's sides: their foot, the spring and the crown of the
# arches between them, how far out they reach, their width
TABLE = dict(foot=17.31, spring=17.62, crown=17.9, out=0.6, wide=0.26)
# the roof's (radius, height over the lamp room's floor)
DOME = ((2.72, 2.62), (2.50, 2.74), (2.36, 3.02), (2.14, 3.36), (1.80, 3.72), (1.34, 4.02), (0.80, 4.24), (0.44, 4.32))
RIBS = 12

STONE = {"A": (0.62, 0.60, 0.56), "B": (0.52, 0.52, 0.51)}
BAND = {"A": (0.82, 0.34, 0.24), "B": (0.66, 0.36, 0.30)}        # the red band (DESIGN 6.7: the island's knit takes it), faded in B
WASH = {"A": (0.80, 0.76, 0.68), "B": (0.64, 0.64, 0.61)}         # the lime inside
OAK = {"A": (0.52, 0.39, 0.27), "B": (0.42, 0.38, 0.33)}          # under the roof: kept, greyed
IRON = {"A": (0.13, 0.15, 0.16), "B": (0.36, 0.21, 0.13)}         # painted iron; B rust
COPPER = {"A": (0.36, 0.54, 0.48), "B": (0.30, 0.44, 0.40)}       # the roof's verdigris: the one contrast of hue on the grey
BRASS = {"A": (0.78, 0.60, 0.30), "B": (0.44, 0.44, 0.34)}
LENS = (0.80, 0.92, 0.90)
FLAG = ((0.56, 0.54, 0.50), (0.50, 0.48, 0.45))
ROPE = {"A": kit.ROPE, "B": (0.58, 0.54, 0.46)}


def materials(moment):
    s = moment
    return dict(shell=kit.flat("stone_lighthouse_" + s, STONE[s]), band=kit.flat("stone_lighthouse_band_" + s, BAND[s]),
                dressed=kit.flat("stone_lighthouse_dressed_" + s,
                                 kit.lighter(STONE[s])), turned=kit.flat("stone_lighthouse_turned_" + s,
                        kit.lighter(STONE[s])),
                block0=kit.flat("stone_lighthouse_block0_" + s,
                                kit.lighter(STONE[s], 0.10)), block1=kit.flat("stone_lighthouse_block1_" + s,
                        kit.lighter(STONE[s], 0.20)),
                block2=kit.flat("stone_lighthouse_block2_" + s,
                                tuple(0.92 * c for c in STONE[s])), joint=kit.flat("stone_lighthouse_joint_" + s,
                        tuple(0.80 * c for c in STONE[s])),
                bare=kit.flat("stone_lighthouse_bare_" + s, tuple(0.93 * c for c in STONE[s])), worn=kit.flat("stone_lighthouse_worn_" + s, tuple(0.86 * c for c in STONE[s])),
                stain=kit.flat("stone_lighthouse_stain_" + s,
                               tuple(0.94 * c for c in STONE[s])),
                wash=kit.flat("wash_lighthouse_" + s, WASH[s]),
                flag0=kit.flat("stone_lighthouse_flag0", FLAG[0]), flag1=kit.flat("stone_lighthouse_flag1", FLAG[1]),
                oak=kit.flat("boards_lighthouse_" + s, OAK[s]), oak_dark=kit.flat("boards_lighthouse_dark_" + s, tuple(0.8 * c for c in OAK[s])),
                nose=kit.flat("boards_lighthouse_nose_" + s, kit.lighter(OAK[s], 0.25)),
                iron=kit.flat("iron_lighthouse_" + s, IRON[s]), copper=kit.flat("roof_lighthouse_" + s, COPPER[s]),
                rib=kit.flat("roof_lighthouse_rib_" + s,
                             kit.lighter(COPPER[s], 0.18)), brass=kit.flat("iron_lighthouse_brass_" + s, BRASS[s]),
                lens=kit.flat("glass_lighthouse_lens", LENS, both=True),
                glass=kit.flat("glass", kit.GLASS), door=kit.flat("door_lighthouse", kit.DOOR), rope=kit.flat("rope_lighthouse_" + s, ROPE[s]),
                casing=kit.flat("paint_lighthouse_casing", kit.PAINT), newel=kit.flat("trim_lighthouse_newel_" + s, WASH[s]),      # (no occlusion map: its faces are 18 m high and 0.4 m wide, and the map drew scallops across them)
                paper=kit.flat("paint_lighthouse_paper", (0.86, 0.82, 0.70)), nest=kit.flat("cloth_lighthouse_nest", (0.50, 0.44, 0.34)),
                gull=kit.flat("paint_lighthouse_gull", (0.90, 0.90, 0.88)))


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
    """[(its side, the height of its foot and of its head over the ground room's floor)] of the stair's windows."""
    out = []
    for side, turn, up in WINDOWS:
        foot = LH.stair_point(360.0 * side / N, turn)[2] - F + WINDOW["sill"] + up
        out.append((side, foot, foot + WINDOW["high"]))
    return out


def window(b, Mm, side, z0, z1, za, zb):
    """A window of the stair: a hole through the wall between the levels za and zb, a step wider on the room's side;
    its reveals of dressed stone, a sill on two brackets and a frame under a hood outside, and in the middle of the
    wall the glass in its casing. The hole in the round wall outside is shell()'s."""
    f = Facet(side)
    d, half = -L["wall"], WINDOW["room"] / 2
    ea, eb, e0, e1 = (f.edge(z, d) for z in (za, zb, z0, z1))
    # the wall of the room round the hole: under it, over it, and its two sides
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
    b.quad(Mm["glass"], pane[::-1])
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
    r = WINDOW["room"] / 2
    f.slab(b, Mm["dressed"], -r - 0.04, r + 0.04, z0 - 0.06, z0, -L["wall"] - 0.05, -L["wall"] + 0.02)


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


def stains(b, Mm, moment, rng):
    """What the rain left under the courses and the sills: two broad streaks side by side, one shorter, flat in
    colour; longer in B."""
    longer = 1.0 if moment == "A" else 1.3
    for deg, wide, top, long in STAINS:
        streaks = [(0.32 * wide, 0.30 * wide, long * longer),
                   (0.74 * wide, 0.22 * wide, long * longer * rng.uniform(0.45, 0.7))]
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
    if moment == "B":
        for deg, wide, z, tall in PEELED:                                        # bare stone where the red paint fell
            n = 8
            a = [math.radians(deg + wide * (k / n - 0.5)) for k in range(n + 1)]
            h = [tall * math.sin(math.pi * k / n) ** 0.5 for k in range(n + 1)]
            strip(b, Mm["shell"], [wall_at(t, z - y * rng.uniform(0.7, 1.0), 0.022) for t, y in zip(a, h)],
                  [wall_at(t, z + y * rng.uniform(0.6, 1.0) + 0.001, 0.022) for t, y in zip(a, h)])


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


def shell(b, Mm, moment):
    """The tower's walls on the generator's radii: the outer stone and the red band, the lime inside, the door's gap and the windows' left; the newel."""
    zs = [z for z in LH.levels() if z not in (13.0, 16.0)]                       # (they lie on the straight line from 11 m up: one face, so a window fits into it)
    door = int(round(L["door_deg"] / (360.0 / N))) % N
    in_door = lambda i, k: i == door and zs[k + 1] <= 2.4 + 1e-6 and zs[k] >= -1e-6
    holes = {}
    for side, z0, z1 in windows():
        k = max(j for j in range(len(zs) - 1) if zs[j] < z0)
        if z1 + 0.05 > zs[k + 1]:
            raise ValueError("a window of the stair crosses the level %.1f" % zs[k + 1])
        holes[side, k] = (z0, z1)
        window(b, Mm, side, z0, z1, zs[k], zs[k + 1])
    open_at = lambda i, k: in_door(i, k) or (i, k) in holes
    # the round outside: a ring at each level and at each window's foot and head
    outer = sorted({*zs, *(z for hole in holes.values() for z in hole), *BLOCKS["z"]})
    turn = 2 * math.pi / SIDES
    gaps = [(side_angle(door), side_angle(door + 1), 0.0, 2.4)] + [(Facet(side).a - math.radians(WINDOW["turn"]),
                                                                    Facet(side).a + math.radians(WINDOW["turn"]), z0,
    z1) for side, z0, z1 in windows()]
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
    lathe(b.bm(Mm["wash"]), [(LH.radius(z) - L["wall"], F + z) for z in zs], False, open_at)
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
    turned(b, Mm["newel"], F - 0.05, TOP + 0.2, L["core"], n=14)
    # the base ends in the portal's stones: the way in stays level
    clear = math.asin((PORTAL["half"] - PORTAL["step"] - 0.05) / LH.radius(0.0))
    moulding(b, Mm["turned"], BASE, clear, 2 * math.pi - clear)
    for foot_z, high, out in COURSES:
        moulding(b, Mm["turned"], ((0.0, foot_z), (0.4 * out, foot_z + 0.12 * high), (0.4 * out, foot_z + 0.4 * high),
                                   (out, foot_z + 0.55 * high), (out, foot_z + 0.85 * high), (0.0, foot_z + high)))
    # one of its own: the rope and the nests keep their places
    rng = random.Random(17)
    lower_stage(b, Mm, rng)
    shaft_stones(b, Mm, rng)
    stains(b, Mm, moment, rng)
    b.quad(Mm["dressed"], [polar(r, a, F + 0.012) for r, a in ((foot - L["wall"], a0), (foot + 0.08, a0), (foot + 0.08, a1), (foot - L["wall"], a1))])      # and its sill, in the floor
    gallery_table(b, Mm)


def door_leaf(b, Mm, moment):
    """The door's leaf of planks: A open into the room, square to the wall; B fallen in on the floor."""
    a1 = side_angle(1)
    ri = LH.radius(0.0) - L["wall"]
    hx, hy, _ = polar(ri, a1, F)
    if moment == "A":
        b.cube(Mm["door"], Matrix.Translation((hx - 0.6, hy - 0.05, F + 1.15)), (1.2, 0.06, 2.3))
    else:
        b.cube(Mm["door"], Matrix.Translation((hx - 1.0, hy - 0.4, F + 0.04)) @ Matrix.Rotation(0.3, 4, "Z"), (2.2, 1.15, 0.06))


def floor(b, Mm):
    """The ground room's floor of flags: rings of slabs in two greys round the newel."""
    ri = LH.radius(0.0) - L["wall"]
    rs = [L["core"], 1.8, 2.7, ri]
    for k in range(len(rs) - 1):
        n = 6 + 6 * k
        for i in range(n):
            a0, a1 = 2 * math.pi * (i + 0.5 * k) / n, 2 * math.pi * (i + 1 + 0.5 * k) / n
            m = Mm["flag0"] if (i + k) % 2 == 0 else Mm["flag1"]
            bm = b.bm(m)
            p = [polar(rs[k] + 0.02, a0 + 0.01, F + 0.01), polar(rs[k + 1] - 0.02, a0 + 0.01, F + 0.01),
                 polar(rs[k + 1] - 0.02, a1 - 0.01, F + 0.01), polar(rs[k] + 0.02, a1 - 0.01, F + 0.01)]
            bm.faces.new([bm.verts.new(q) for q in p])


def stair(b, Mm, moment, rng):
    """The treads on the generator's swept stair (its top at the line's height), the soffit under them, and a rope on the wall for a handrail."""
    p, z, th = LH.stair_line()
    w = L["stair_w"]
    for i in range(len(p)):
        a = th[i]
        t = Matrix.Translation((p[i][0], p[i][1], z[i] - 0.09)) @ Matrix.Rotation(a, 4, "Z")
        b.cube(Mm["oak"], t, (w, 0.44, 0.2))                                     # a gap between treads, and a pale worn nosing on each:
        b.cube(Mm["nose"], t @ Matrix.Translation((0.0, 0.2, 0.08)), (w, 0.06, 0.06))   # the spiral's rhythm, seen from below
    bm = b.bm(Mm["oak_dark"])                                                    # the soffit: a helix strip 0.4 under the treads, seen from below
    r0, r1 = L["stair_r"] - w / 2, L["stair_r"] + w / 2
    for i in range(0, len(p) - 2, 2):
        a0, a1 = th[i], th[i + 2]
        q = [polar(r0, a0, z[i] - 0.4), polar(r0, a1, z[i + 2] - 0.4), polar(r1, a1, z[i + 2] - 0.4), polar(r1, a0, z[i] - 0.4)]
        bm.faces.new([bm.verts.new(v) for v in q])
    for i in range(0, len(p) - 4, 4):                                             # the rope, on iron eyes in the wall; in B rotted to lengths
        if moment == "B" and rng.random() < 0.35:
            continue
        ra = LH.radius(z[i] - F) - L["wall"] - 0.1
        rb = LH.radius(z[i + 4] - F) - L["wall"] - 0.1
        a = polar(ra, th[i], z[i] + 0.9)
        c = polar(rb, th[i + 4], z[i + 4] + 0.9)
        mid = tuple(0.5 * (u + v) for u, v in zip(a, c))
        mid = (mid[0], mid[1], mid[2] - 0.08)                                     # a little sag between the eyes
        b.tube(Mm["rope"], a, mid, 0.025, n=4)
        b.tube(Mm["rope"], mid, c, 0.025, n=4)
        b.tube(Mm["iron"], a, polar(ra + 0.1, th[i], z[i] + 0.9), 0.015, n=4)
        b.tube(Mm["iron"], c, polar(rb + 0.1, th[i + 4], z[i + 4] + 0.9), 0.015, n=4)   # an eye at each end: a length whose neighbour has rotted away still hangs on two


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


def lamp_room(b, Mm, moment, rng):
    """The floor ring of planks, the gallery and its corbelled slab, the rail, the parapet and the glass, the copper roof, the great lens."""
    r_in = LH.radius(TOP - F) - L["wall"]
    th_end = (math.radians(L["start_deg"]) + 2 * math.pi * L["revs"]) % (2 * math.pi)
    span = 2 * math.pi - math.radians(200.0)
    n = 24
    for i in range(n):                                                           # the floor: radial planks, two tones (lighthouse.lamp_room's ring)
        a0, a1 = th_end + span * i / n, th_end + span * (i + 1) / n
        bm = b.bm(Mm["oak"] if i % 2 == 0 else Mm["oak_dark"])
        bm.faces.new([bm.verts.new(q) for q in (polar(L["core"], a0, TOP), polar(r_in, a0, TOP), polar(r_in, a1, TOP), polar(L["core"], a1, TOP))])
        bm.faces.new([bm.verts.new(q) for q in (polar(L["core"], a1, TOP - 0.4), polar(r_in, a1, TOP - 0.4), polar(r_in, a0, TOP - 0.4), polar(L["core"], a0, TOP - 0.4))])
    for a in (th_end, th_end + span):                                            # the cut edges over the stair
        bm = b.bm(Mm["oak_dark"])
        bm.faces.new([bm.verts.new(q) for q in (polar(L["core"], a, TOP), polar(r_in, a, TOP), polar(r_in, a, TOP - 0.4), polar(L["core"], a, TOP - 0.4))])
    gr = L["gallery_r"]
    # (it ends within the wall: from the wall's inner side its edge came through the lime as a broken line)
    ring_band(b, Mm["joint"], r_in + 0.25, gr - 0.012, TOP - 0.4, TOP - 0.012, n=36)
    gallery_flags(b, Mm, r_in + 0.3 + FLAGS["joint"], gr)                       # (a joint round the sill of the lantern too)
    # the sill of the lantern, over the top of the wall: between the wall and the foot of the glass the sky showed from
    # the stair, a thin slit all round
    ring_band(b, Mm["dressed"], GLASS_R * math.cos(math.pi / 18) - 0.05, r_in + 0.3, TOP - 0.12, TOP + 0.006, n=36,
              inner=True)
    posts = 24                                                                   # the rail: posts, a top rail and a middle one; B rust, one post bent, a length gone
    for k in range(posts):
        a = 2 * math.pi * k / posts
        foot = polar(gr - 0.1, a, TOP)
        head = polar(gr - 0.1 + (0.35 if moment == "B" and k == 7 else 0.0), a, TOP + 1.0)
        b.tube(Mm["iron"], foot, head, 0.035, n=4)
        b.sphere(Mm["iron"], (head[0], head[1], head[2] + 0.05), 0.055, subdiv=3)
        if moment == "B" and k in (15, 16):
            continue
        a2 = 2 * math.pi * (k + 1) / posts
        for h in (1.0, 0.5):
            b.tube(Mm["iron"], polar(gr - 0.1, a, TOP + h), polar(gr - 0.1, a2, TOP + h), 0.025 if h == 1.0 else 0.015, n=4)
    broken = {3, 6, 10, 11, 14} if moment == "B" else set()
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
        if k in broken:                                                          # B: a shard left in the foot of a broken pane
            bm = b.bm(Mm["glass"])
            z0 = TOP + 0.8
            t = [polar(GLASS_R, a0, z0), polar(GLASS_R, a1, z0), polar(GLASS_R, a0 + 0.4 * (a1 - a0), z0 + 0.45)]
            bm.faces.new([bm.verts.new(v) for v in t])
            bm.faces.new([bm.verts.new(v) for v in t[::-1]])
        b.tube(Mm["iron"], polar(GLASS_R, a0, TOP + 1.6), polar(GLASS_R, a1, TOP + 1.6), 0.03, n=4)
    ring_band(b, Mm["iron"], GLASS_R - 0.06, GLASS_R + 0.07, TOP + 2.28, TOP + 2.41, n=18, inner=True)      # the ring beam on the heads of the posts, over the doors too
    ring_band(b, Mm["copper"], 0.0, 2.65, TOP + 2.4, TOP + 2.6, n=24)            # the ceiling
    dome(b, Mm)
    turned(b, Mm["brass"], TOP, TOP + 0.25, 0.42)                                 # the great lens on its pedestal: brass rings round the glass prisms
    for k in range(7):
        h0, h1 = TOP + 0.3 + 0.23 * k, TOP + 0.3 + 0.23 * (k + 1)
        m = (k + 0.5 - 3.5) / 3.5
        r = 0.62 * (1.0 - 0.22 * m * m)                                           # smaller than the generator's 0.9 (not a solid): the room breathes
        b.tube(Mm["lens"], (CX, CY, h0 + 0.02), (CX, CY, h1 - 0.02), r, n=16)
        b.tube(Mm["brass"], (CX, CY, h1 - 0.02), (CX, CY, h1 + 0.02), r + 0.03, n=16)
    turned(b, Mm["brass"], TOP + 1.9, TOP + 2.05, 0.42)
    lx, ly = LH.keeper_things([])[1]
    a = math.atan2(ly - CY, lx - CX)
    if moment == "A":                                                            # the keeper's lectern, the log closed on it; his stool and oil can
        t = Matrix.Translation((lx, ly, TOP)) @ Matrix.Rotation(a, 4, "Z")
        b.cube(Mm["oak"], t @ Matrix.Translation((0, 0, 0.5)), (0.08, 0.08, 1.0))
        b.cube(Mm["oak"], t @ Matrix.Translation((0, 0, 1.02)) @ Matrix.Rotation(-0.35, 4, "Y"), (0.36, 0.44, 0.04))
        b.cube(Mm["paper"], t @ Matrix.Translation((0.01, 0, 1.07)) @ Matrix.Rotation(-0.35, 4, "Y"), (0.24, 0.32, 0.05))
        sx, sy, _ = polar(1.25, a - 0.1, TOP)                                     # (the way from the stair to the west door stays free)
        b.box(Mm["oak"], sx - 0.18, sx + 0.18, sy - 0.18, sy + 0.18, TOP + 0.42, TOP + 0.46)
        for du, dv in ((-0.15, -0.15), (0.12, -0.15), (-0.15, 0.12), (0.12, 0.12)):
            b.box(Mm["oak"], sx + du, sx + du + 0.03, sy + dv, sy + dv + 0.03, TOP, TOP + 0.42)
        ox, oy, _ = polar(2.0, a + 0.24, TOP)
        b.tube(Mm["brass"], (ox, oy, TOP), (ox, oy, TOP + 0.3), 0.11, n=8, r2=0.07)
        b.tube(Mm["brass"], (ox, oy, TOP + 0.3), (ox + 0.12, oy, TOP + 0.4), 0.015, n=4)
    else:                                                                        # gulls nest on the gallery, out of the wind on its lee
        for k, da in enumerate((0.0, 0.5)):
            nx, ny, _ = polar(3.2, math.radians(200.0) + da, TOP)
            kit.pile(b, Mm["nest"], nx, ny, TOP, 0.35, 0.3, 0.14, rng, n=4)
            if k == 0:
                b.sphere(Mm["gull"], (nx, ny, TOP + 0.28), 0.14, subdiv=1)
                b.tube(Mm["gull"], (nx, ny, TOP + 0.28), (nx + 0.25, ny, TOP + 0.33), 0.08, n=6, r2=0.03)


def build():
    """Both moments of the lighthouse."""
    for moment in ("A", "B"):
        rng = random.Random(53)
        Mm = materials(moment)
        b = kit.Builder(Matrix.Identity(4))
        shell(b, Mm, moment)
        door_leaf(b, Mm, moment)
        floor(b, Mm)
        stair(b, Mm, moment, rng)
        lamp_room(b, Mm, moment, rng)
        # the turned surfaces: weld so they shade round
        for mat in ("shell", "band", "joint", "wash"):
            bm = b.bm(Mm[mat])
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
        b.objects("lighthouse_" + moment, smooth=(Mm["shell"].name, Mm["band"].name, Mm["wash"].name, Mm["lens"].name,
                                                  Mm["copper"].name,
                                                       *(Mm[m].name for m in ("joint", "bare", "turned",
                                                               "stain"))), moment=moment)
