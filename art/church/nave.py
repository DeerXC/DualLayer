"""The church and its porch (DESIGN 6.12, 7.2; island/solids/church.py): a nave of warm lime on the church square, a
terracotta gable along it, five round-headed lancets down each side with buttresses between them. Its east front has a
rose window, a string course at the eave, three blind arches in the gable under a raking cornice with blocks, and a
stone cross. The porch before the door: four piers with an arch from one to the next, and on their flat roof (the
collider's) a gable of tiles over a field painted the blue of the niche inside, with gold stars: the mark of the door
from far.

Inside, the nave is one room, picture-book as the hut's: lime walls over an ochre dado, a floor of flags in two greys, oak trusses under the
roof, and behind the altar (a prop of the finds, as the pews are) a niche in the wall, painted blue with gold stars. The windows stand in the depth of
the wall, their openings a step wider inside; their panes toward the room, and the candles, are parts/church.py's.

The fair's evening: green garlands with flowers swag between the windows and over the door, the doors open to the square, the windows dark.
"""
import math
import random

from mathutils import Matrix, Vector

import furnish
import kit
from island import furniture as F
from island import spec
from island.solids import church as CH
from island.solids import tower as TS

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
# the sill of the front's south light outside, over the floor: over the porch's roof, which cut the light in two (inside
# it is whole)
SOUTH_LIGHT = 4.72
# UNITS: metres: half its width, how far out, the height of its front and of the slope over it
BUTTRESS = dict(half=0.26, out=0.26, top=5.3, cap=0.6)
# the cornice up the gable: its depth, how far out, from one block under it to the next
RAKE = dict(deep=0.34, out=0.13, step=0.46)
# the arches between the piers: over the paving, their rise; the wall over them, the width of their ring
PORCH_ARCH = dict(spring=2.25, rise=0.6, thick=0.4, ring=0.2)
# the gable on the porch: how far it reaches past the roof, its rise, the tiles, the cornice under them
PORCH_GABLE = dict(side=0.22, front=0.18, rise=0.98, tiles=0.12, band=0.18)

LIME = (0.88, 0.80, 0.66)
INNER = (0.92, 0.88, 0.80)
DADO = (0.78, 0.62, 0.40)
DRESSED = (0.80, 0.76, 0.68)
ROOF = (0.68, 0.42, 0.32)
OAK = (0.42, 0.31, 0.22)
FLAGS = ((0.64, 0.60, 0.52), (0.59, 0.55, 0.47))
RUNNER = ((0.46, 0.20, 0.18), (0.74, 0.62, 0.40))              # its field, its border
NICHE, STAR = (0.30, 0.42, 0.66), (0.94, 0.78, 0.38)
LEAD = (0.24, 0.24, 0.27)
LEAF = (0.36, 0.45, 0.37)                                          # the leaves of the door: the green of kit.DOOR two steps lighter, since they stand open in the room, where no sun comes
GARLAND, BLOOM = (0.30, 0.46, 0.24), ((0.90, 0.30, 0.30), (0.96, 0.84, 0.40), (0.92, 0.92, 0.88))


def materials():
    return dict(lime=kit.flat("wash_church_A", LIME), inner=kit.flat("wash_church_in_A", INNER), dado=kit.flat("wash_church_dado_A", DADO),
                dressed=kit.flat("stone_church_A", DRESSED), roof=kit.flat("tile_church_A", ROOF),
                roof_under=kit.flat("roof_church_under", (0.50, 0.38, 0.30), both=True), oak=kit.flat("timber_church_A", OAK),
                flag0=kit.flat("stone_church_flag0", FLAGS[0]), flag1=kit.flat("stone_church_flag1", FLAGS[1]),
                glass=kit.flat("glass", kit.GLASS), door=kit.flat("door_church", LEAF),
                lead=kit.flat("iron_church_lead", LEAD), blind=kit.flat("stone_church_blind_A",
                        tuple(0.74 * c for c in LIME)), niche=kit.flat("paint_church_niche", NICHE),
                star=kit.flat("paint_church_star", STAR),
                garland=kit.flat("leaf_church_garland", GARLAND), leaf=[kit.flat("leaf_church_garland_%d" % k, kit.lighter(GARLAND, f), both=True) for k, f in enumerate((0.04, 0.16))], bloom=[kit.flat("geranium_church_%d" % k, c) for k, c in enumerate(BLOOM)])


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


def walls(b, Mm):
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
        ob = kit.cut_block("church_%s_A" % name, Mm[mat], frame, u0, u1, v0, v1, z0, EAVE, cuts)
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
    leaf("east", "lime", east, Y0 + HALF, Y1 - HALF, v0, vm, foot, door_cut(v0, vm) + light(south_light, front["half"],
            SOUTH_LIGHT, front["z"][1], v0, vm) + rose(rr, v0, vm))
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
            for k in range(21):
                z = PAD + 0.31 + k * 0.36
                lu, lv = (0.5, 0.32) if k % 2 == 0 else (0.32, 0.5)
                sx, sy = (1 if x == X0 else -1), (1 if y == Y0 else -1)
                b.box(Mm["dressed"], min(x, x + sx * lu) - 0.02, max(x, x + sx * lu) + 0.02,
                      min(y, y + sy * lv) - 0.02, max(y, y + sy * lv) + 0.02, z, z + 0.345)
    course(b, Mm["dressed"])
    for x, s in ((X0, 1), (X1, -1)):                                           # the gables: outside and in
        for xx, wind in ((x, s < 0), (x + s * TH, s > 0)):
            m = Mm["lime"] if xx == x else Mm["inner"]
            bm = b.bm(m)
            pts = [(xx, Y0, EAVE), (xx, Y1, EAVE), (xx, CY, EAVE + RISE - OVER * math.tan(PITCH))]
            bm.faces.new([bm.verts.new(p) for p in (pts if wind else pts[::-1])])


def plate(b, mat, face, pts, out, back=0.0):
    """A flat stone on a face: its outline [(along, up)], anticlockwise as seen, its front `out` proud, its edges back
    to `back`."""
    b.quad(mat, [face(u, z, out) for u, z in pts])
    for (ua, za), (ub, zb) in zip(pts, pts[1:] + pts[:1]):
        b.quad(mat, [face(ua, za, back), face(ub, zb, back), face(ub, zb, out), face(ua, za, out)])


def bar(b, mat, face, u0, u1, z0, z1, out, back=0.0):
    plate(b, mat, face, [(u0, z0), (u1, z0), (u1, z1), (u0, z1)], out, back)


def buttresses(b, Mm):
    """A buttress at every second gap between the lancets and at the front's free corner: a stepped foot, a plain front
    and a slope of stone on it."""
    B, F, xs = BUTTRESS, faces(), side_windows()
    mids = [0.5 * (p + q) for p, q in zip(xs, xs[1:])][::2]
    wide = 2 * B["half"]
    at = [(F["s_out"], x - B["half"], x + B["half"]) for x in mids]
    at += [(F["n_out"], 2 * CX - x - B["half"], 2 * CX - x + B["half"]) for x in mids]
    # the two at the corner meet round it
    at += [(F["s_out"], X1 - wide, X1), (F["e_out"], Y0 - B["out"], Y0 + wide)]
    for f, u0, u1 in at:
        z1, z2, d = PAD + B["top"], PAD + B["top"] + B["cap"], B["out"]
        bar(b, Mm["lime"], f, u0, u1, PAD - 0.6, z1, d)
        bar(b, Mm["dressed"], f, u0 - 0.06, u1 + 0.06, PAD - 0.6, PAD + 0.55, d + 0.07)
        bar(b, Mm["dressed"], f, u0 - 0.05, u1 + 0.05, z1 - 0.14, z1, d + 0.06)
        b.quad(Mm["dressed"], [f(u0 - 0.05, z1, d + 0.06), f(u1 + 0.05, z1, d + 0.06), f(u1 + 0.05, z2, 0.0),
                               f(u0 - 0.05, z2, 0.0)])
        b.quad(Mm["dressed"], [f(u0 - 0.05, z1, 0.0), f(u0 - 0.05, z1, d + 0.06), f(u0 - 0.05, z2, 0.0)])
        b.quad(Mm["dressed"], [f(u1 + 0.05, z1, d + 0.06), f(u1 + 0.05, z1, 0.0), f(u1 + 0.05, z2, 0.0)])


def gable(b, Mm):
    """The gable of the front: a string course at the eave, the cornice up both slopes under the tiles with a block at
    each step, three blind arches between, and a cross on the ridge. It ends at the tower's south face."""
    f, t, R = faces()["e_out"], math.tan(PITCH), RAKE
    end = spec.BELL_TOWER[1] - 0.5 * spec.TOWER["w"]
    bar(b, Mm["dressed"], f, Y0 - 0.02, end, EAVE - 0.30, EAVE - 0.16, 0.07)
    bar(b, Mm["dressed"], f, Y0 - 0.02, end, EAVE - 0.16, EAVE + 0.02, 0.15)
    # the underside of the tiles over the wall
    line = lambda y: EAVE + (min(y, 2 * CY - y) - Y0) * t
    for deep, out in ((R["deep"], R["out"]), (0.14, R["out"] + 0.09)):
        plate(b, Mm["dressed"], f, [(Y0, EAVE), (Y0 + deep / t, EAVE), (CY, line(CY) - deep), (CY, line(CY))], out)
        plate(b, Mm["dressed"], f, [(CY, line(CY) - deep), (end, line(end) - deep), (end, line(end)), (CY, line(CY))],
              out)
    n = int((CY - Y0 - 1.0) / R["step"])
    for k in range(n + 1):
        for y in (CY - 0.3 - k * R["step"], CY + 0.3 + k * R["step"]):
            if y + 0.1 < end:
                low = min(line(y - 0.09), line(y + 0.09)) - R["deep"]
                bar(b, Mm["dressed"], f, y - 0.09, y + 0.09, low - 0.17, low + 0.1, R["out"] - 0.03)
    for c, high in ((CY - 0.62, 1.25), (CY, 1.55), (CY + 0.62, 1.25)):
        half, foot = 0.2, EAVE + 0.42
        spring = EAVE + high - half
        arch = [(c + half * math.cos(math.pi * k / 8), spring + half * math.sin(math.pi * k / 8)) for k in range(9)]
        b.quad(Mm["blind"], [f(u, z, 0.008) for u, z in [(c - half, foot), (c + half, foot)] + arch])
        ring(b, Mm["dressed"], f, c, foot, spring, half, half + 0.1, 0.06)
    top, x = line(CY) + 0.26, X1 + 0.2                                         # the cross on the ridge's end
    b.box(Mm["dressed"], x - 0.16, x + 0.16, CY - 0.2, CY + 0.2, top - 0.12, top + 0.16)
    b.box(Mm["dressed"], x - 0.06, x + 0.06, CY - 0.075, CY + 0.075, top + 0.16, top + 1.2)
    b.box(Mm["dressed"], x - 0.06, x + 0.06, CY - 0.34, CY + 0.34, top + 0.72, top + 0.87)


def course(b, mat):
    """The plinth course: a bar along the foot of each wall, `out` proud of it and `into` it, so the floor inside stays free. It ends at the jambs of the door and within the
    walls of the bell tower, whose room lies behind the corner of the church."""
    out, into, z0, z1 = 0.06, 0.1, PAD - 0.6, PAD + 0.3
    x0, x1, y0, y1 = X0 - out, X1 + out, Y0 - out, Y1 + out
    for box in ((x0, x1, y0, Y0 + into), (x0, TS.XA + 0.5 * TS.TH, Y1 - into, y1), (x0, X0 + into, Y0 + into, Y1 - into), (X1 - into, x1, Y0 + into, CH.DA - JAMB), (X1 - into, x1, CH.DB + JAMB, TS.YA + 0.5 * TS.TH)):
        b.box(mat, *box, z0, z1)


def windows(b, Mm):
    """The lancets of the long walls and the light south of the door, and the rose: the glass in the depth of the wall with its leads, a frame on the outside and one on the step inside."""
    F = faces()
    s, fr = WIN["side"], WIN["front"]
    for x in side_windows():
        for out, inside, at, back in (("s_out", "s_in", x, 2 * CX - x), ("n_out", "n_in", 2 * CX - x, x)):
            one_light(b, Mm, F[out], F[inside], at, back, s)
    south = dict(fr, z=(SOUTH_LIGHT, fr["z"][1]))
    one_light(b, Mm, F["e_out"], F["e_in"], CY - fr["off"], CY + fr["off"], south, inner=fr["z"][0])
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


def one_light(b, Mm, out, inside, at, back, size, inner=None):
    """One arched light: its glass and leads, the frame on the outside of the wall and the one on the step inside.
    `at`, `back`: its middle along the face as each side counts it; `inner`: its sill in the room where that is lower
    than outside."""
    half, (z0, z1) = size["half"], size["z"]
    glazing(b, Mm, lambda a, z, o: out(a, z, o - DEEP), at, half, PAD + z0, PAD + z1)
    ring(b, Mm["dressed"], out, at, PAD + z0, PAD + z1 - half, half, half + 0.12, 0.03)
    ring(b, Mm["dressed"], inside, back, PAD + (z0 if inner is None else inner), PAD + z1 - half, half - 0.01,
         half + 0.07, 0.03)


def door(b, Mm):
    """The door: jambs and a lintel of dressed stone between two shafts; two leaves open inward."""
    da, db, dh = CH.DA, CH.DB, CH.DH
    for y0, y1 in ((da - JAMB, da), (db, db + JAMB)):
        b.box(Mm["dressed"], X1 - 0.02, X1 + 0.06, y0, y1, PAD, PAD + dh)
    b.box(Mm["dressed"], X1 - 0.02, X1 + 0.08, da - 0.25, db + 0.25, PAD + dh, PAD + dh + 0.22)
    # a shaft before each jamb, on a base and under a capital, up to the porch's ceiling
    foot = CH.PORCH_FOOT
    top = CH.porch_roof().z0
    for y in (da - JAMB - 0.13, db + JAMB + 0.13):
        b.box(Mm["dressed"], X1 - 0.02, X1 + 0.28, y - 0.14, y + 0.14, foot - 0.2, foot + 0.24)
        b.tube(Mm["dressed"], (X1 + 0.13, y, foot + 0.24), (X1 + 0.13, y, foot + 0.32), 0.13, n=12)
        b.tube(Mm["dressed"], (X1 + 0.13, y, foot + 0.32), (X1 + 0.13, y, top - 0.34), 0.085, n=12)
        b.tube(Mm["dressed"], (X1 + 0.13, y, top - 0.34), (X1 + 0.13, y, top - 0.14), 0.09, n=12, r2=0.15)
        b.box(Mm["dressed"], X1 - 0.02, X1 + 0.29, y - 0.16, y + 0.16, top - 0.14, top)
    for leaf in CH.door_leaves(PAD):                                           # the leaves, open into the nave against the reveal
        b.box(Mm["door"], *leaf[2:])


def roof(b, Mm):
    """The gable along the nave: two slopes of tile with their underside, the ridge's caps, the verges; oak trusses inside on the walls."""
    x0, x1 = X0 - 0.3, X1 + 0.3
    yl, yr = Y0 - OVER, Y1 + OVER
    zr = EAVE + RISE - OVER * math.tan(PITCH) + 0.12
    ze = EAVE - OVER * math.tan(PITCH) + 0.12
    corner, within = TS.YA + 0.1, TS.XA + 0.5 * TS.TH                          # the bell tower stands in the north slope: from its south wall on the slope ends within its west one
    up = lambda y: zr - (zr - ze) * abs(y - CY) / (yr - CY)
    for y0, y1, east in ((CY, yl, x1), (CY, corner, x1), (corner, yr, within)):          # from the ridge down
        q = [(x0, y1, up(y1)), (east, y1, up(y1)), (east, y0, up(y0)), (x0, y0, up(y0))]
        if y1 > CY:
            q = q[::-1]
        b.quad(Mm["roof"], q)
        b.quad(Mm["roof_under"], [(p[0], p[1], p[2] - 0.12) for p in q[::-1]])
    for y, east in ((yl, x1), (yr, within)):
        eave = [(x0, y, ze - 0.12), (east, y, ze - 0.12), (east, y, ze), (x0, y, ze)]
        b.quad(Mm["roof"], eave if y == yl else [eave[1], eave[0], eave[3], eave[2]])
    b.box(Mm["roof"], x0 - 0.05, x1 + 0.05, CY - 0.16, CY + 0.16, zr - 0.05, zr + 0.14)
    for x, y in ((x0, yl), (x0, yr), (x1, yl), (x1, corner)):                  # the verges: the slopes' ends, closed
        end = [(x, y, up(y) - 0.12), (x, CY, zr - 0.12), (x, CY, zr), (x, y, up(y))]
        b.quad(Mm["roof"], end if (x == x1) == (y == yl) else end[::-1])
        b.tube(Mm["roof"], (x, y, up(y)), (x, CY, zr), 0.08, n=4)
    for k in range(6):                                                         # the trusses: a tie beam, a king post and two rafters
        x = X0 + TH + 1.2 + k * (C["w"] - 2 * TH - 2.4) / 5
        b.box(Mm["oak"], x - 0.12, x + 0.12, Y0 + TH, Y1 - TH, EAVE - 0.3, EAVE)
        top = EAVE + (C["d"] / 2 - TH) * math.tan(PITCH) - 0.05
        b.box(Mm["oak"], x - 0.1, x + 0.1, CY - 0.1, CY + 0.1, EAVE, top)
        for y in (Y0 + TH, Y1 - TH):
            b.tube(Mm["oak"], (x, y, EAVE - 0.05), (x, CY, top), 0.1, n=4)


def nave_inside(b, Mm, rng):
    """The flags of the floor, the painted niche behind the altar; the fair's garlands."""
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
    pen = furnish.Pen(b, "church", (0.5 * (spec.PEWS["rows"][0] + spec.PEWS["rows"][-1]), 0.5 * sum(spec.PEWS["aisle"]), PAD + 0.03))
    F.rug(pen, spec.PEWS["rows"][-1] - spec.PEWS["rows"][0] + 2.0, 1.05, *RUNNER)      # the runner up the aisle: it leads the eye to the altar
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
    xs = [X0 + TH + 0.3] + side_windows() + [X1 - TH - 0.3]                    # the garlands, swagged between the lancets of both walls and over the door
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


def swag(b, Mm, a, c, sag, rng, n=16):
    """A garland hung from a to c, sagging `sag` in the middle: a cord, sprigs of leaves close along it that hang and point every way, and flowers among them. A round green
    rope read as a pipe."""
    a, c = Vector(a), Vector(c)

    def on(f):
        return a.lerp(c, f) - Vector((0.0, 0.0, sag * 4 * f * (1 - f)))
    for k in range(n):
        b.tube(Mm["garland"], on(k / n), on((k + 1) / n), 0.018, n=4)
    along, up = (c - a).normalized(), Vector((0.0, 0.0, 1.0))
    room = along.cross(up)
    if room.dot(Vector((CX, CY, a.z)) - a) < 0:                                # out of the wall, into the nave
        room = -room
    for end in (a, c):                                                         # the nail it hangs on
        b.tube(Mm["lead"], end - room * 0.08, end + room * 0.03, 0.014, n=8)
    count = int((c - a).length / 0.022)
    for k in range(count):
        p, turn = on((k + 0.5) / count), rng.uniform(-0.6, math.pi + 0.6)      # round the cord, from up over the room to down; none grows into the wall
        out = (up * math.cos(turn) + room * max(0.12, math.sin(turn)) + along * rng.uniform(-0.9, 0.9)).normalized()
        side = out.cross(room if abs(out.dot(room)) < 0.8 else up).normalized()
        long, wide = rng.uniform(0.08, 0.13), rng.uniform(0.020, 0.030)
        b.quad(Mm["leaf"][k % 2], [p, p + out * 0.45 * long + side * wide, p + out * long, p + out * 0.45 * long - side * wide])
    for k in range(1, n, 2):
        p = on(k / n) + room * 0.06 + up * rng.uniform(-0.05, 0.03)
        colour = Mm["bloom"][rng.randrange(3)]
        for q in range(5):                                                     # a flower of five petals, its middle the origin of them
            t = 2 * math.pi * q / 5
            b.sphere(colour, p + (along * math.cos(t) + up * math.sin(t)) * 0.032, 0.024)


def porch_arch(b, Mm, f, u0, u1, thick):
    """An arch between two piers, from u0 to u1 along the face `f`: the wall over it, both its sides and the underside,
    and a ring of stones on the outside."""
    A = PORCH_ARCH
    spring, top = CH.PORCH_FOOT + A["spring"], CH.porch_roof().z0
    c, half, n = 0.5 * (u0 + u1), 0.5 * (u1 - u0), 12
    on = lambda more, k, m=n: (c - (half + more) * math.cos(math.pi * k / m),
                               spring + (A["rise"] + more) * math.sin(math.pi * k / m))
    for k in range(n):
        p, q = on(0.0, k), on(0.0, k + 1)
        wall = [p, q, (q[0], top), (p[0], top)]
        b.quad(Mm["dressed"], [f(u, z, 0.0) for u, z in wall])
        b.quad(Mm["dressed"], [f(u, z, -thick) for u, z in wall[::-1]])
        b.quad(Mm["dressed"], [f(*p, -thick), f(*q, -thick), f(*q, 0.0), f(*p, 0.0)])
    stones = 11
    for k in range(stones):
        key = k == stones // 2
        a0, a1 = k + (0.03 if not key else -0.05), k + 1 - (0.03 if not key else -0.05)
        w = A["ring"]
        plate(b, Mm["dressed"], f, [on(w, a0, stones), on(0.0, a0, stones), on(0.0, 0.5 * (a0 + a1), stones),
                                    on(0.0, a1, stones), on(w, a1, stones), on(w, 0.5 * (a0 + a1), stones)],
              0.14 if key else 0.08)


def porch(b, Mm):
    """The porch on its solids: piers with a base and a capital, an arch over each open side, the flat roof with a
    cornice on blocks, and on it the gable."""
    piers = CH.porch_piers()
    for bl in piers:
        b.box(Mm["dressed"], bl.x0, bl.x1, bl.y0, bl.y1, bl.z0, bl.z1)
        for out, z0, z1 in ((0.10, 0.0, 0.22), (0.05, 0.22, 0.36),
                            (0.05, PORCH_ARCH["spring"] - 0.24, PORCH_ARCH["spring"] - 0.12),
        (0.10, PORCH_ARCH["spring"] - 0.12, PORCH_ARCH["spring"])):
            b.box(Mm["dressed"], bl.x0 - out, bl.x1 + out, bl.y0 - out, bl.y1 + out, CH.PORCH_FOOT + z0,
                  CH.PORCH_FOOT + z1)
    west, east = piers[0], piers[1]
    south, north = piers[0], piers[2]
    front, thick = 0.5 * (east.x0 + east.x1) + 0.5 * PORCH_ARCH["thick"], PORCH_ARCH["thick"]
    porch_arch(b, Mm, lambda a, z, o: (front + o, a, z), south.y1, north.y0, thick)
    side = 0.5 * (south.y0 + south.y1) - 0.5 * thick
    porch_arch(b, Mm, lambda a, z, o: (a, side - o, z), west.x1, east.x0, thick)
    side_n = 0.5 * (north.y0 + north.y1) + 0.5 * thick
    porch_arch(b, Mm, lambda a, z, o: (-a, side_n + o, z), -east.x0, -west.x1, thick)
    r = CH.porch_roof()
    b.box(Mm["dressed"], r.x0, r.x1, r.y0, r.y1, r.z0, r.z1)
    b.box(Mm["dressed"], r.x0, r.x1 + 0.05, r.y0 - 0.05, r.y1 + 0.05, r.z0 + 0.12, r.z1 - 0.12)
    # the cornice's lip, and the blocks that carry it
    b.box(Mm["dressed"], r.x0, r.x1 + 0.14, r.y0 - 0.14, r.y1 + 0.14, r.z1 - 0.12, r.z1)
    n = 13
    for k in range(n):
        y = r.y0 + 0.08 + (r.y1 - r.y0 - 0.16) * k / (n - 1)
        b.box(Mm["dressed"], r.x1, r.x1 + 0.11, y - 0.07, y + 0.07, r.z1 - 0.25, r.z1 - 0.12)
    n = 9
    for k in range(n):
        x = X1 + 0.2 + (r.x1 - X1 - 0.28) * k / (n - 1)
        for y0, y1 in ((r.y0 - 0.11, r.y0), (r.y1, r.y1 + 0.11)):
            b.box(Mm["dressed"], x - 0.07, x + 0.07, y0, y1, r.z1 - 0.25, r.z1 - 0.12)
    # the gable, its ridge out from the church's wall
    G = PORCH_GABLE
    y0, y1, ym, foot = r.y0 - G["side"], r.y1 + G["side"], 0.5 * (r.y0 + r.y1), r.z1 - 0.03
    t = G["rise"] / (ym - y0)
    face = lambda a, z, o: (X1 + o, a, z)
    reach = r.x1 + G["front"] - X1
    tiles = lambda y: foot + (min(y, 2 * ym - y) - y0) * t
    for a, c in ((y0, ym), (ym, y1)):
        plate(b, Mm["roof"], face, [(a, tiles(a)), (c, tiles(c)), (c, tiles(c) + G["tiles"]),
                                    (a, tiles(a) + G["tiles"])], reach)
    b.box(Mm["roof"], X1, X1 + reach + 0.03, ym - 0.09, ym + 0.09, tiles(ym) + 0.06, tiles(ym) + G["tiles"] + 0.05)
    flat = r.z1
    # where the line `deep` under the tiles meets the flat roof
    cut = lambda deep: y0 + (flat - foot + deep) / t
    left = [(cut(0.0), flat), (cut(G["band"]), flat), (ym, tiles(ym) - G["band"]), (ym, tiles(ym))]
    for band in (left, [(2 * ym - y, z) for y, z in left][::-1]):
        plate(b, Mm["dressed"], face, band, r.x1 + 0.08 - X1, back=r.x1 - 0.3 - X1)
    x = r.x1 - 0.05
    b.quad(Mm["niche"], [(x, cut(0.05), flat), (x, 2 * ym - cut(0.05), flat), (x, ym, tiles(ym) - 0.05)])
    for y, up, size in ((ym, 0.33, 0.23), (ym - 0.62, 0.2, 0.11), (ym + 0.62, 0.2, 0.11), (ym - 1.05, 0.12, 0.07),
                        (ym + 1.05, 0.12, 0.07)):
        star(b, Mm["star"], x + 0.012, y, flat + up, size, 0.0)


def build_church():
    """The church (the plan's house tagged 'church')."""
    rng = random.Random(31)
    Mm = materials()
    b = kit.Builder(Matrix.Identity(4))
    walls(b, Mm)
    buttresses(b, Mm)
    gable(b, Mm)
    windows(b, Mm)
    door(b, Mm)
    roof(b, Mm)
    nave_inside(b, Mm, rng)
    b.objects("church_A")


def build_porch():
    """The porch."""
    Mm = materials()
    b = kit.Builder(Matrix.Identity(4))
    porch(b, Mm)
    b.objects("porch_A")
