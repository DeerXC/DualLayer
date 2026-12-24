"""The church and its porch (DESIGN 7.2; island/solids/church.py): a plain nave of warm lime on the church square, a terracotta gable along
it, a rose window and two lancets over the porch on its east front, five round-headed lancets down each side; the porch before the door, four
piers of dressed stone under a flat roof.

Inside, the nave is one room, picture-book as the hut's: lime walls over an ochre dado, a floor of flags in two greys, oak trusses under the
roof, and behind the altar (a prop of the finds, as the pews are) a niche in the wall, painted blue with gold stars. The windows stand in the depth of
the wall, their openings a step wider inside; their panes toward the room, and the candles, are parts/church.py's.

A, the fair's evening: green garlands with flowers swag between the windows and over the door, the doors open to the square, the windows dark.
B, twelve years on: the church was kept (stone and a sound roof keep), the lime greyed; the doors stand open; the garlands are gone.
"""
import math
import random

from mathutils import Matrix

import kit
from island import spec
from island.solids import church as CH

C = spec.CHURCH
PAD = spec.CHURCH_FLOOR
EAVE = PAD + spec.CHURCH_EAVE
X0, X1, Y0, Y1, TH = CH.X0, CH.X1, CH.Y0, CH.Y1, CH.TH
CX, CY = 0.5 * (X0 + X1), 0.5 * (Y0 + Y1)
PITCH = math.radians(spec.HOUSE["roof"]["pitch"][1] + 1.0)       # a degree over the plan's steepest gable, so the art's roof covers its collider
OVER = spec.HOUSE["roof"]["over"] + 0.12
RISE = (C["d"] / 2 + OVER) * math.tan(PITCH)                       # the ridge over the eave line, measured from the roof's edge
WIN = spec.CHURCH_WINDOWS
DEEP, HALF = WIN["deep"], 0.5 * TH                                 # from the outside to the glass, and to the pane of the room (parts/church.py nave_panes), the middle of the wall
STEP = 0.12                                                        # how much wider the opening is on the room's side of the glass
APSE = dict(half=1.6, foot=1.2, spring=4.0, deep=0.3)              # the niche behind the altar: half its width, its sill and the spring of its arch over the floor
JAMB = 0.2                                                         # the width of the door's jambs

LIME = {"A": (0.88, 0.80, 0.66), "B": (0.72, 0.70, 0.65)}
INNER = {"A": (0.92, 0.88, 0.80), "B": (0.74, 0.73, 0.70)}
DADO = {"A": (0.78, 0.62, 0.40), "B": (0.60, 0.54, 0.46)}
DRESSED = {"A": (0.80, 0.76, 0.68), "B": (0.66, 0.65, 0.62)}
ROOF = {"A": (0.68, 0.42, 0.32), "B": (0.56, 0.42, 0.36)}
OAK = {"A": (0.42, 0.31, 0.22), "B": (0.36, 0.31, 0.26)}
FLAGS = ((0.64, 0.61, 0.56), (0.55, 0.52, 0.48))
NICHE, STAR = (0.30, 0.42, 0.66), (0.94, 0.78, 0.38)
LEAD = (0.24, 0.24, 0.27)
LEAF = (0.36, 0.45, 0.37)                                          # the leaves of the door: the green of kit.DOOR two steps lighter, since they stand open in the room, where no sun comes
GARLAND, BLOOM = (0.30, 0.46, 0.24), ((0.90, 0.30, 0.30), (0.96, 0.84, 0.40), (0.92, 0.92, 0.88))


def materials(moment):
    s = moment
    return dict(lime=kit.flat("wash_church_" + s, LIME[s]), inner=kit.flat("wash_church_in_" + s, INNER[s]), dado=kit.flat("wash_church_dado_" + s, DADO[s]),
                dressed=kit.flat("stone_church_" + s, DRESSED[s]), roof=kit.flat("tile_church_" + s, ROOF[s]),
                roof_under=kit.flat("roof_church_under", (0.50, 0.38, 0.30), both=True), oak=kit.flat("timber_church_" + s, OAK[s]),
                flag0=kit.flat("stone_church_flag0", FLAGS[0]), flag1=kit.flat("stone_church_flag1", FLAGS[1]),
                glass=kit.flat("glass", kit.GLASS), door=kit.flat("door_church", LEAF),
                lead=kit.flat("iron_church_lead", LEAD), niche=kit.flat("paint_church_niche", NICHE), star=kit.flat("paint_church_star", STAR),
                garland=kit.flat("leaf_church_garland", GARLAND), bloom=[kit.flat("geranium_church_%d" % k, c) for k, c in enumerate(BLOOM)])


def side_windows():
    """The lancets down each long wall (houses.church_walls): their middles in x."""
    s = WIN["side"]
    L = C["w"]
    n = max(s["least"], int((L - 1.5) / s["every"]))
    return [X0 + 0.75 + (k + 0.5) * (L - 1.5) / n for k in range(n)]


def ring(b, mat, face, c, z0, spring, r0, r1, out):
    """A flat moulding of dressed stone round an arched opening, `out` proud of the face, from r0 to r1 out of its middle; with a sill unless z0 is None (a whole circle)."""
    n = 24 if z0 is None else 10
    turn = 2 * math.pi if z0 is None else math.pi
    arc = [(math.cos(turn * k / n), math.sin(turn * k / n)) for k in range(n + 1)]
    quads = [((c + r0 * ca, spring + r0 * sa), (c + r1 * ca, spring + r1 * sa), (c + r1 * cb, spring + r1 * sb), (c + r0 * cb, spring + r0 * sb))
             for (ca, sa), (cb, sb) in zip(arc, arc[1:])]
    if z0 is not None:
        w = r1 - r0
        quads += [((a, lo), (e, lo), (e, hi), (a, hi)) for a, e, lo, hi in ((c - r1, c - r0, z0, spring), (c + r0, c + r1, z0, spring), (c - r1, c + r1, z0 - w, z0))]
    for q in quads:
        b.quad(mat, [face(u, z, out) for u, z in q])
        for (ua, za), (ub, zb) in zip(q, q[1:] + q[:1]):                       # its thickness, back to the face
            b.quad(mat, [face(ua, za, 0.0), face(ub, zb, 0.0), face(ub, zb, out), face(ua, za, out)])


def glazing(b, Mm, face, c, half, z0, z1):
    """An arched light on its plane `face` (offset 0), as the outside sees it: the glass, and the lead of both panes: a bar down its middle and one every half metre."""
    r, spring = half, z1 - half
    head = [(c + r * math.cos(math.pi * k / 8), spring + r * math.sin(math.pi * k / 8)) for k in range(9)]
    bm = b.bm(Mm["glass"])
    ctr = bm.verts.new(face(c, 0.5 * (z0 + z1), 0.0))
    rim = [bm.verts.new(face(u, z, 0.0)) for u, z in [(c - half, z0), (c + half, z0)] + head]
    for p, q in zip(rim, rim[1:] + rim[:1]):
        bm.faces.new([ctr, p, q])
    rows = [z0 + 0.5 * k for k in range(1, 20) if z0 + 0.5 * k < spring + 0.1]
    for off in (0.012, DEEP - HALF - 0.022):                                   # before the glass, and before the pane of the room
        b.tube(Mm["lead"], face(c, z0, off), face(c, z1, off), 0.013, n=4)
        for z in rows:
            b.tube(Mm["lead"], face(c - half, z, off), face(c + half, z, off), 0.013, n=4)


def faces():
    """The wall faces as maps (along, up, off) -> a point, all wound toward the one who looks at them: along runs to his right. The outsides; the step round each window
    on the room's side (HALF into the wall); the face of the west wall."""
    return dict(
        s_out=lambda a, z, o: (a, Y0 - o, z), n_out=lambda a, z, o: (2 * CX - a, Y1 + o, z), e_out=lambda a, z, o: (X1 + o, a, z),
        s_in=lambda a, z, o: (2 * CX - a, Y0 + HALF + o, z), n_in=lambda a, z, o: (a, Y1 - HALF - o, z), e_in=lambda a, z, o: (X1 - HALF - o, 2 * CY - a, z),
        w_in=lambda a, z, o: (X0 + TH + o, a, z))


def walls(b, Mm, moment):
    """The nave's walls on their solids, each in two halves of its thickness with their openings cut: lime outside, the room's lime inside, over an ochre dado; quoins
    and the plinth course of dressed stone, the gables up to the roof."""
    side, front, (zr, rr, _n) = WIN["side"], WIN["front"], WIN["rose"]
    foot = PAD - 0.6

    def light(c, half, z0, z1, v0, v1, wider=0.0):
        return kit.arch_cuts(c, 2 * (half + wider), PAD + z1 - half, PAD + z0 - wider, v0 - 0.1, v1 + 0.1)

    def rose(r, v0, v1):
        return [(Matrix.Translation((CY, 0.5 * (v0 + v1), PAD + zr)) @ Matrix.Rotation(math.pi / 2, 4, "X") @ Matrix.Diagonal((1, 1, v1 - v0 + 0.2, 1)), r)]

    def door_cut(v0, v1):
        w, h = CH.DB - CH.DA, CH.DH + 1.0
        return [(Matrix.Translation((0.5 * (CH.DA + CH.DB), 0.5 * (v0 + v1), PAD + CH.DH - 0.5 * h)) @ Matrix.Diagonal((w, v1 - v0 + 0.2, h, 1)), 0.0)]

    def leaf(name, mat, frame, u0, u1, v0, v1, z0, cuts):
        """Half of a wall's thickness with its openings, its edges sharp: the halves and the walls meet flush."""
        ob = kit.cut_block("church_%s_%s" % (name, moment), Mm[mat], frame, u0, u1, v0, v1, z0, EAVE, cuts, moment=moment)
        for soft in ("soft", "normals"):
            ob.modifiers.remove(ob.modifiers[soft])
    I = Matrix.Identity(4)
    xs = side_windows()
    for name, v0, v1, w0, w1 in (("south", Y0, Y0 + HALF, Y0 + HALF, Y0 + TH), ("north", Y1 - HALF, Y1, Y1 - TH, Y1 - HALF)):
        leaf(name, "lime", I, X0, X1, v0, v1, foot, [c for x in xs for c in light(x, side["half"], *side["z"], v0, v1)])
        leaf(name + "_in", "inner", I, X0 + HALF, X1 - HALF, w0, w1, PAD - 0.1, [c for x in xs for c in light(x, side["half"], *side["z"], w0, w1, STEP)])
    east = Matrix(((0, -1, 0, 0), (1, 0, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)))    # along y, out of the wall -x: a wall that runs north
    v0, vm, v1 = -X1, -X1 + HALF, -X1 + TH
    south_light, north_niche = CY - front["off"], CY + front["off"]            # the light north of the door would look into the tower: a niche for candles in its place
    leaf("east", "lime", east, Y0 + HALF, Y1 - HALF, v0, vm, foot, door_cut(v0, vm) + light(south_light, front["half"], *front["z"], v0, vm) + rose(rr, v0, vm))
    leaf("east_in", "inner", east, Y0 + TH, Y1 - TH, vm, v1, PAD - 0.1,
         door_cut(vm, v1) + rose(rr + STEP, vm, v1) + [c for y in (south_light, north_niche) for c in light(y, front["half"], *front["z"], vm, v1, STEP)])
    a = APSE
    b.box(Mm["lime"], X0, X0 + TH - a["deep"], Y0 + HALF, Y1 - HALF, foot, EAVE)
    leaf("west_in", "inner", east, Y0 + TH, Y1 - TH, -X0 - TH, -X0 - TH + a["deep"], PAD - 0.1,
         kit.arch_cuts(CY, 2 * a["half"], PAD + a["spring"], PAD + a["foot"], -X0 - TH - 0.1, -X0 - TH + a["deep"] + 0.1))
    e, top, bar = 0.015, PAD + 1.2, 0.035                                      # the dado, a skin over the inside, and the rail along its top
    for (x0, x1, y0, y1) in ((X0 + TH, X1 - TH, Y0 + TH, Y0 + TH + e), (X0 + TH, X1 - TH, Y1 - TH - e, Y1 - TH), (X0 + TH, X0 + TH + e, Y0 + TH, Y1 - TH),
                             (X1 - TH - e, X1 - TH, Y0 + TH, CH.DA), (X1 - TH - e, X1 - TH, CH.DB, Y1 - TH)):
        b.box(Mm["dado"], x0, x1, y0, y1, PAD, top)
        b.box(Mm["oak"], x0 - bar * (x1 == X1 - TH and x0 > X0 + TH), x1 + bar * (x0 == X0 + TH and x1 < X1 - TH),
              y0 - bar * (y1 == Y1 - TH and y0 > Y0 + TH + 1), y1 + bar * (y0 == Y0 + TH and y1 < Y0 + TH + 1), top - 0.05, top + 0.03)
    for x in (X0, X1):                                                         # the quoins, long and short in turn
        for y in (Y0, Y1):
            for k in range(11):
                z = PAD + 0.2 + k * 0.72
                lu, lv = (0.5, 0.28) if k % 2 == 0 else (0.28, 0.5)
                sx, sy = (1 if x == X0 else -1), (1 if y == Y0 else -1)
                b.box(Mm["dressed"], min(x, x + sx * lu) - 0.02, max(x, x + sx * lu) + 0.02, min(y, y + sy * lv) - 0.02, max(y, y + sy * lv) + 0.02, z, z + 0.36)
    course(b, Mm["dressed"])
    for x, s in ((X0, 1), (X1, -1)):                                           # the gables: outside and in
        for xx, wind in ((x, s < 0), (x + s * TH, s > 0)):
            m = Mm["lime"] if xx == x else Mm["inner"]
            bm = b.bm(m)
            pts = [(xx, Y0, EAVE), (xx, Y1, EAVE), (xx, CY, EAVE + RISE - OVER * math.tan(PITCH))]
            bm.faces.new([bm.verts.new(p) for p in (pts if wind else pts[::-1])])


def course(b, mat):
    """The plinth course: a bar along the foot of each wall, `out` proud of it and `into` it, so the floor inside stays free. It ends at the jambs of the door."""
    out, into, z0, z1 = 0.06, 0.1, PAD - 0.6, PAD + 0.3
    x0, x1, y0, y1 = X0 - out, X1 + out, Y0 - out, Y1 + out
    for box in ((x0, x1, y0, Y0 + into), (x0, x1, Y1 - into, y1), (x0, X0 + into, Y0 + into, Y1 - into), (X1 - into, x1, Y0 + into, CH.DA - JAMB), (X1 - into, x1, CH.DB + JAMB, Y1 - into)):
        b.box(mat, *box, z0, z1)


def windows(b, Mm):
    """The lancets of the long walls and the light south of the door, and the rose: the glass in the depth of the wall with its leads, a frame on the outside and one on the step inside."""
    F = faces()
    s, fr = WIN["side"], WIN["front"]
    for x in side_windows():
        for out, inside, at, back in (("s_out", "s_in", x, 2 * CX - x), ("n_out", "n_in", 2 * CX - x, x)):
            one_light(b, Mm, F[out], F[inside], at, back, s)
    one_light(b, Mm, F["e_out"], F["e_in"], CY - fr["off"], CY + fr["off"], fr)
    ring(b, Mm["dressed"], lambda a, z, o: (X1 - TH - o, 2 * CY - a, z), CY - fr["off"], PAD + fr["z"][0] - STEP, PAD + fr["z"][1] - fr["half"],
         fr["half"] + STEP, fr["half"] + STEP + 0.08, 0.02)                    # the niche north of the door, framed on the wall
    zr, rr, nr = WIN["rose"]                                                   # the rose: a wheel of glass in a dressed ring, with spokes
    pane = [F["e_out"](CY + rr * math.cos(2 * math.pi * k / 24), PAD + zr + rr * math.sin(2 * math.pi * k / 24), -DEEP) for k in range(24)]
    bm = b.bm(Mm["glass"])
    cv = bm.verts.new(F["e_out"](CY, PAD + zr, -DEEP))
    rim = [bm.verts.new(p) for p in pane]
    for p, q in zip(rim, rim[1:] + rim[:1]):
        bm.faces.new([cv, p, q])
    for k, x in ((k, x) for k in range(nr) for x in (X1 - DEEP, X1 - HALF - 0.01)):   # the tracery, one before each pane
        a = 2 * math.pi * k / nr
        b.tube(Mm["dressed"], (x, CY, PAD + zr), (x, CY + rr * math.cos(a), PAD + zr + rr * math.sin(a)), 0.045, n=6)
    for r, thick, x in ((rr * 0.66, 0.035, X1 - DEEP), (rr * 0.66, 0.035, X1 - HALF - 0.01)):      # a ring of it, and a boss in the middle
        pts = [(x, CY + r * math.cos(2 * math.pi * k / 24), PAD + zr + r * math.sin(2 * math.pi * k / 24)) for k in range(24)]
        for p, q in zip(pts, pts[1:] + pts[:1]):
            b.tube(Mm["dressed"], p, q, thick, n=4)
    b.tube(Mm["dressed"], (X1 - HALF - 0.08, CY, PAD + zr), (X1 - DEEP + 0.07, CY, PAD + zr), 0.2, n=12)
    ring(b, Mm["dressed"], F["e_out"], CY, None, PAD + zr, rr, rr + 0.14, 0.05)
    ring(b, Mm["dressed"], F["e_in"], CY, None, PAD + zr, rr - 0.02, rr + STEP, 0.02)


def one_light(b, Mm, out, inside, at, back, size):
    """One arched light: its glass and leads, the frame on the outside of the wall and the one on the step inside. `at`, `back`: its middle along the face as each side counts it."""
    half, (z0, z1) = size["half"], size["z"]
    glazing(b, Mm, lambda a, z, o: out(a, z, o - DEEP), at, half, PAD + z0, PAD + z1)
    ring(b, Mm["dressed"], out, at, PAD + z0, PAD + z1 - half, half, half + 0.12, 0.03)
    ring(b, Mm["dressed"], inside, back, PAD + z0, PAD + z1 - half, half - 0.01, half + 0.07, 0.03)


def door(b, Mm, moment):
    """The door: jambs and a lintel of dressed stone, a half-round tympanum over the lintel in a ring of voussoirs; two leaves open inward."""
    da, db, dh = CH.DA, CH.DB, CH.DH
    cy, r = 0.5 * (da + db), 0.5 * (db - da)
    for y0, y1 in ((da - JAMB, da), (db, db + JAMB)):
        b.box(Mm["dressed"], X1 - 0.02, X1 + 0.06, y0, y1, PAD, PAD + dh)
    b.box(Mm["dressed"], X1 - 0.02, X1 + 0.08, da - 0.25, db + 0.25, PAD + dh, PAD + dh + 0.22)
    z = PAD + dh + 0.22
    bm = b.bm(Mm["niche"])                                                     # the tympanum, painted the niche's blue
    pts = [(X1 + 0.03, cy + r * math.cos(math.pi * k / 10), z + r * math.sin(math.pi * k / 10)) for k in range(11)]
    cv = bm.verts.new((X1 + 0.03, cy, z))
    for p, q in zip(pts, pts[1:]):
        bm.faces.new([cv, bm.verts.new(p), bm.verts.new(q)])
    for k in range(9):                                                         # its ring of voussoirs
        a0, a1 = math.pi * k / 9, math.pi * (k + 1) / 9
        p = [(cy + rr * math.cos(a), z + rr * math.sin(a)) for rr, a in ((r, a0), (r + 0.25, a0), (r + 0.25, a1), (r, a1))]
        bm = b.bm(Mm["dressed"])
        bm.faces.new([bm.verts.new((X1 + 0.06, y, zz)) for y, zz in p])
    for leaf in CH.door_leaves(PAD):                                           # the leaves, open into the nave against the reveal
        b.box(Mm["door"], *leaf[2:])


def roof(b, Mm, moment):
    """The gable along the nave: two slopes of tile with their underside, the ridge's caps, the verges; oak trusses inside on the walls."""
    x0, x1 = X0 - 0.3, X1 + 0.3
    yl, yr = Y0 - OVER, Y1 + OVER
    zr = EAVE + RISE - OVER * math.tan(PITCH) + 0.12
    ze = EAVE - OVER * math.tan(PITCH) + 0.12
    for y in (yl, yr):
        q = [(x0, y, ze), (x1, y, ze), (x1, CY, zr), (x0, CY, zr)]
        if y == yr:
            q = q[::-1]
        b.quad(Mm["roof"], q)
        b.quad(Mm["roof_under"], [(p[0], p[1], p[2] - 0.12) for p in q[::-1]])
        b.quad(Mm["roof"], [(x0, y, ze - 0.12), (x1, y, ze - 0.12), (x1, y, ze), (x0, y, ze)] if y == yl else [(x1, y, ze - 0.12), (x0, y, ze - 0.12), (x0, y, ze), (x1, y, ze)])
    b.box(Mm["roof"], x0 - 0.05, x1 + 0.05, CY - 0.16, CY + 0.16, zr - 0.05, zr + 0.14)
    for x in (x0, x1):                                                         # the verges: the slopes' ends
        for y in (yl, yr):
            b.tube(Mm["roof"], (x, y, ze), (x, CY, zr), 0.08, n=4)
    for k in range(6):                                                         # the trusses: a tie beam, a king post and two rafters
        x = X0 + TH + 1.2 + k * (C["w"] - 2 * TH - 2.4) / 5
        b.box(Mm["oak"], x - 0.12, x + 0.12, Y0 + TH, Y1 - TH, EAVE - 0.3, EAVE)
        top = EAVE + (C["d"] / 2 - TH) * math.tan(PITCH) - 0.05
        b.box(Mm["oak"], x - 0.1, x + 0.1, CY - 0.1, CY + 0.1, EAVE, top)
        for y in (Y0 + TH, Y1 - TH):
            b.tube(Mm["oak"], (x, y, EAVE - 0.05), (x, CY, top), 0.1, n=4)


def nave_inside(b, Mm, moment, rng):
    """The flags of the floor, the painted niche behind the altar; A the fair's garlands."""
    fx0, fx1, fy0, fy1 = X0 + TH, X1 - TH, Y0 + TH, Y1 - TH
    i = 0
    x = fx0
    while x < fx1 - 1e-3:
        y = fy0
        j = 0
        while y < fy1 - 1e-3:
            b.box(Mm["flag0"] if (i + j) % 2 == 0 else Mm["flag1"], x + 0.01, min(x + 1.0, fx1) - 0.01, y + 0.01, min(y + 1.0, fy1) - 0.01, PAD + 0.02, PAD + 0.03)
            y += 1.0
            j += 1
        x += 1.0
        i += 1
    a = APSE                                                                   # the niche: its back painted blue, gold stars in rows on it, a moulding round it
    xn = X0 + TH - a["deep"] + 0.004
    r, z0, spring = a["half"], PAD + a["foot"], PAD + a["spring"]
    bm = b.bm(Mm["niche"])
    cv = bm.verts.new((xn, CY, spring))
    rim = [bm.verts.new((xn, y, z)) for y, z in [(CY - r, z0), (CY + r, z0)] + [(CY + r * math.cos(math.pi * k / 12), spring + r * math.sin(math.pi * k / 12)) for k in range(13)]]
    for p, q in zip(rim, rim[1:] + rim[:1]):
        bm.faces.new([cv, p, q])
    for row in range(8):                                                       # every row half a step beside the one under it; large and small in turn
        for col in range(-3, 4):
            y, z = CY + 0.56 * col + 0.28 * (row % 2) + rng.uniform(-0.05, 0.05), z0 + 0.35 + 0.52 * row + rng.uniform(-0.05, 0.05)
            size = (0.13, 0.075)[(col + row // 2) % 2]
            over = max(0.0, z - spring)
            if abs(y - CY) > math.sqrt(max(0.0, (r - 0.2) ** 2 - over ** 2)):
                continue
            star(b, Mm["star"], xn + 0.012, y, z, size, rng.uniform(-0.15, 0.15))
    ring(b, Mm["dressed"], faces()["w_in"], CY, z0, spring, r, r + 0.16, 0.05)
    if moment == "A":                                                          # the garlands, swagged between the lancets of both walls and over the door
        xs = [X0 + TH + 0.3] + side_windows() + [X1 - TH - 0.3]
        for y in (Y0 + TH + 0.08, Y1 - TH - 0.08):
            for xa, xb in zip(xs, xs[1:]):
                swag(b, Mm, (xa, y, PAD + 2.1), (xb, y, PAD + 2.1), 0.45, rng)
        swag(b, Mm, (X1 - TH - 0.08, CH.DA - 0.3, PAD + CH.DH + 0.5), (X1 - TH - 0.08, CH.DB + 0.3, PAD + CH.DH + 0.5), 0.35, rng)


def star(b, mat, x, y, z, size, turn):
    """A star of five points painted on a wall that looks along +x: `size` from its middle to a point, `turn` from upright."""
    pts = [(size * (1.0 if k % 2 == 0 else 0.42), math.pi / 2 + turn + math.pi * k / 5) for k in range(10)]
    bm = b.bm(mat)
    mid = bm.verts.new((x, y, z))
    rim = [bm.verts.new((x, y + r * math.cos(a), z + r * math.sin(a))) for r, a in pts]
    for p, q in zip(rim, rim[1:] + rim[:1]):
        bm.faces.new([mid, p, q])


def swag(b, Mm, a, c, sag, rng, n=8):
    """A garland hung from a to c, sagging `sag` in the middle: a green rope of leaves with flowers along it."""
    pts = []
    for k in range(n + 1):
        f = k / n
        pts.append(tuple(a[i] + f * (c[i] - a[i]) for i in range(3)))
        pts[-1] = (pts[-1][0], pts[-1][1], pts[-1][2] - sag * 4 * f * (1 - f))
    for p, q in zip(pts, pts[1:]):
        b.tube(Mm["garland"], p, q, 0.07, n=5)
    for p in pts[1:-1]:
        b.sphere(Mm["bloom"][rng.randrange(3)], (p[0], p[1], p[2] - 0.04), 0.06)


def porch(b, Mm):
    """The porch on its solids: piers with a base and a capital, the flat roof with a cornice."""
    for bl in CH.porch_piers():
        b.box(Mm["dressed"], bl.x0, bl.x1, bl.y0, bl.y1, bl.z0, bl.z1)
        b.box(Mm["dressed"], bl.x0 - 0.08, bl.x1 + 0.08, bl.y0 - 0.08, bl.y1 + 0.08, CH.PORCH_FOOT, CH.PORCH_FOOT + 0.3)
        b.box(Mm["dressed"], bl.x0 - 0.1, bl.x1 + 0.1, bl.y0 - 0.1, bl.y1 + 0.1, bl.z1 - 0.25, bl.z1)
    r = CH.porch_roof()
    b.box(Mm["dressed"], r.x0, r.x1, r.y0, r.y1, r.z0, r.z1)
    b.box(Mm["dressed"], r.x0, r.x1 + 0.12, r.y0 - 0.12, r.y1 + 0.12, r.z1 - 0.12, r.z1)       # the cornice's lip


def build_church():
    """Both moments of the church (the plan's house tagged 'church')."""
    for moment in ("A", "B"):
        rng = random.Random(31)
        Mm = materials(moment)
        b = kit.Builder(Matrix.Identity(4))
        walls(b, Mm, moment)
        windows(b, Mm)
        door(b, Mm, moment)
        roof(b, Mm, moment)
        nave_inside(b, Mm, moment, rng)
        b.objects("church_" + moment, moment=moment)


def build_porch():
    """Both moments of the porch."""
    for moment in ("A", "B"):
        Mm = materials(moment)
        b = kit.Builder(Matrix.Identity(4))
        porch(b, Mm)
        b.objects("porch_" + moment, moment=moment)
