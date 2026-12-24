"""The lighthouse (DESIGN 8.11, 5.2, 6.3; island/parts/lighthouse.py): the landmark of the first frame and the room of the keeper's log, drawn over the
generator's tower, which stays its collider (a round tower is not made of the plan's boxes): every surface the body touches (the walls, the newel,
the stair, the floor of the lamp room, the gallery) is drawn on the generator's own numbers (spec.LIGHT, radius(), stair_line()).

The tower of grey weathered stone (6.3: a white one would glow against the night sky), smooth as a turned thing, with dressed courses a step lighter:
a plinth (open at the door), string courses round the red band, corbels under the gallery, three windows cut through the wall beside the stair. Inside it is lime-washed, the stair a spiral of oak treads round the newel
with a rope for a handrail; up top the lamp room, a low iron parapet and glass above it, two doors in it (east and west, their leaves
folded back), the great lens on its brass pedestal (dark glass: the game lights it, src/scene/Lamps.h AddLantern), a copper roof gone green with a ball on its tip.

A, the fair's evening: the door open, the keeper's lectern with the log closed on it (the log of B is a thing of the town file), his stool and oil can
by the lens. B, twelve years on: the stone keeps, the iron goes (rust: the parapet, the rail, a post bent, a length of it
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
WINDOW = dict(out=0.56, room=0.72, high=1.1, sill=0.55)            # UNITS: metres: its width outside and in the room, its height, its foot over the tread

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
                dressed=kit.flat("stone_lighthouse_dressed_" + s, kit.lighter(STONE[s])), wash=kit.flat("wash_lighthouse_" + s, WASH[s]),
                flag0=kit.flat("stone_lighthouse_flag0", FLAG[0]), flag1=kit.flat("stone_lighthouse_flag1", FLAG[1]),
                oak=kit.flat("boards_lighthouse_" + s, OAK[s]), oak_dark=kit.flat("boards_lighthouse_dark_" + s, tuple(0.8 * c for c in OAK[s])),
                nose=kit.flat("boards_lighthouse_nose_" + s, kit.lighter(OAK[s], 0.25)),
                iron=kit.flat("iron_lighthouse_" + s, IRON[s]), copper=kit.flat("roof_lighthouse_" + s, COPPER[s]),
                brass=kit.flat("iron_lighthouse_brass_" + s, BRASS[s]), lens=kit.flat("glass_lighthouse_lens", LENS, both=True),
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
    """A window of the stair: a hole through the wall between the levels za and zb, a step wider on the room's side; its reveals of dressed stone, a sill, a flat
    frame outside, and in the middle of the wall the glass in its casing."""
    f = Facet(side)
    faces = {}
    for face, d, half, mat in (("out", 0.0, WINDOW["out"] / 2, "shell"), ("room", -L["wall"], WINDOW["room"] / 2, "wash")):
        hole = [(-half, z0), (half, z0), (half, z1), (-half, z1)]
        faces[face] = [f.at(u, z, d) for u, z in hole]
        ea, eb, e0, e1 = (f.edge(z, d) for z in (za, zb, z0, z1))
        for q in ([(-ea, za), (ea, za), (e0, z0), (-e0, z0)], [(-e1, z1), (e1, z1), (eb, zb), (-eb, zb)],      # the wall round the hole: under it, over it, and its two sides
                  [(-e0, z0), (-half, z0), (-half, z1), (-e1, z1)], [(half, z0), (e0, z0), (e1, z1), (half, z1)]):
            p = [f.at(u, z, d) for u, z in q]
            b.quad(Mm[mat], p if face == "out" else p[::-1])
    out, room = faces["out"], faces["room"]
    for k in range(4):                                                           # the reveals
        n = (k + 1) % 4
        b.quad(Mm["dressed"], [out[k], out[n], room[n], room[k]])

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
    h = WINDOW["out"] / 2
    for u0, u1, a, c in ((-h - 0.12, -h, z0, z1 + 0.14), (h, h + 0.12, z0, z1 + 0.14), (-h, h, z1, z1 + 0.14)):
        f.slab(b, Mm["dressed"], u0, u1, a, c, -0.02, 0.035)
    f.slab(b, Mm["dressed"], -h - 0.18, h + 0.18, z0 - 0.1, z0, -0.02, 0.09)
    r = WINDOW["room"] / 2
    f.slab(b, Mm["dressed"], -r - 0.04, r + 0.04, z0 - 0.06, z0, -L["wall"] - 0.05, -L["wall"] + 0.02)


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
    for mat, lo, hi in (("shell", 0, 4), ("band", 4, 5), ("shell", 5, len(zs) - 1)):
        lathe(b.bm(Mm[mat]), [(LH.radius(z), F + z) for z in zs[lo:hi + 1]], True, lambda i, k: open_at(i, k + lo))
    lathe(b.bm(Mm["wash"]), [(LH.radius(z) - L["wall"], F + z) for z in zs], False, open_at)
    a0, a1 = side_angle(door), side_angle(door + 1)                              # the door: lintel and reveals of dressed stone, a step proud
    ro, ri = LH.radius(2.4), LH.radius(2.4) - L["wall"]
    bm = b.bm(Mm["dressed"])
    foot = LH.radius(0.0)                                                        # the wall leans: a reveal is wider at its foot, or a slit is open beside it
    for a in (a0, a1):
        bm.faces.new([bm.verts.new(p) for p in (polar(foot - L["wall"], a, F), polar(foot, a, F), polar(ro, a, F + 2.4), polar(ri, a, F + 2.4))][:: 1 if a == a1 else -1])
    for p in ((polar(ro + 0.03, a0, F + 2.4), polar(ro + 0.03, a1, F + 2.4), polar(ro + 0.03, a1, F + 2.95), polar(ro + 0.03, a0, F + 2.95)),
              (polar(ri, a1, F + 2.4), polar(ri, a0, F + 2.4), polar(ro, a0, F + 2.4), polar(ro, a1, F + 2.4))):
        bm.faces.new([bm.verts.new(q) for q in p])
    turned(b, Mm["newel"], F - 0.05, TOP + 0.2, L["core"], n=14)
    for z0, z1, out in ((-0.3, 0.35, 0.08), (8.85, 9.0, 0.07), (11.0, 11.15, 0.07)):  # the plinth and the courses round the band
        ring_band(b, Mm["dressed"], LH.radius(z1) - 0.05, LH.radius(z1) + out, F + z0, F + z1, gap=door if z0 < 0.0 else None)      # the plinth is open at the door: it stood 0.35 m high across the way in
    b.quad(Mm["dressed"], [polar(r, a, F + 0.012) for r, a in ((foot - L["wall"], a0), (foot + 0.08, a0), (foot + 0.08, a1), (foot - L["wall"], a1))])      # and its sill, in the floor
    for k in range(N):                                                           # corbels under the gallery's overhang
        a = 2 * math.pi * (k + 0.5) / N
        r = LH.radius(TOP - F - 0.4)
        b.cube(Mm["dressed"], Matrix.Translation(polar(r + 0.25, a, TOP - 0.7)) @ Matrix.Rotation(a, 4, "Z"), (0.5, 0.3, 0.6))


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
    ring_band(b, Mm["dressed"], r_in - 0.02, gr, TOP - 0.4, TOP, n=36)
    posts = 24                                                                   # the rail: posts, a top rail and a middle one; B rust, one post bent, a length gone
    for k in range(posts):
        a = 2 * math.pi * k / posts
        foot = polar(gr - 0.1, a, TOP)
        head = polar(gr - 0.1 + (0.35 if moment == "B" and k == 7 else 0.0), a, TOP + 1.0)
        b.tube(Mm["iron"], foot, head, 0.03, n=4)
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
    ring_band(b, Mm["copper"], 0.0, 2.65, TOP + 2.4, TOP + 2.6, n=24)            # the cornice and the copper roof, its ball and its rod
    b.tube(Mm["copper"], (CX, CY, TOP + 2.6), (CX, CY, TOP + 4.5), 2.65, n=24, r2=0.25)
    b.sphere(Mm["copper"], (CX, CY, TOP + 4.75), 0.32, subdiv=2)
    b.tube(Mm["iron"], (CX, CY, TOP + 5.0), (CX, CY, TOP + 6.0), 0.02, n=4)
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
        for mat in ("shell", "band", "wash"):                                    # the turned surfaces: weld so they shade round
            bm = b.bm(Mm[mat])
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
        b.objects("lighthouse_" + moment, smooth=(Mm["shell"].name, Mm["band"].name, Mm["wash"].name, Mm["lens"].name, Mm["copper"].name), moment=moment)
