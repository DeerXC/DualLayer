"""The church and its porch (DESIGN 8.4, Q3; island/solids/church.py): a plain nave of warm lime on the church square, a terracotta gable along
it, a rose window and two lancets over the porch on its east front, five round-headed lancets down each side; the porch before the door, four
piers of dressed stone under a flat roof, and in A the fair's timber steps up its east side to that roof (the bell rope's cleat is there).

Inside, the nave is one room, picture-book as the hut's: lime walls over an ochre dado, a floor of flags in two greys, oak trusses under the
roof, and behind the altar (a prop of the finds, as the pews are) a painted niche, blue with gold stars.

A, the fair's evening: green garlands with flowers swag between the windows and over the door, the doors open to the square, the windows dark.
B, twelve years on, the night the island sheltered here: the church was kept (DESIGN 3.9: stone and a sound roof keep), the lime greyed; the
doors stand open, a lamp burns by them and candles on the sills, so every other window is lit from inside; the garlands are gone; of the fair's
steps only pale stubs are left (raw timber, 10.7).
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
CY = 0.5 * (Y0 + Y1)
PITCH = math.radians(spec.HOUSE["roof"]["pitch"][1] + 1.0)       # a degree over the plan's steepest gable, so the art's roof covers its collider
OVER = spec.HOUSE["roof"]["over"] + 0.12
RISE = (C["d"] / 2 + OVER) * math.tan(PITCH)                       # the ridge over the eave line, measured from the roof's edge
WIN = spec.CHURCH_WINDOWS
NATURAL = ("s_out", "n_in", "e_out")

LIME = {"A": (0.88, 0.80, 0.66), "B": (0.72, 0.70, 0.65)}
INNER = {"A": (0.92, 0.88, 0.80), "B": (0.74, 0.73, 0.70)}
DADO = {"A": (0.78, 0.62, 0.40), "B": (0.60, 0.54, 0.46)}
DRESSED = {"A": (0.80, 0.76, 0.68), "B": (0.66, 0.65, 0.62)}
ROOF = {"A": (0.68, 0.42, 0.32), "B": (0.56, 0.42, 0.36)}
OAK = {"A": (0.42, 0.31, 0.22), "B": (0.36, 0.31, 0.26)}
FLAGS = ((0.64, 0.61, 0.56), (0.55, 0.52, 0.48))
NICHE, STAR = (0.30, 0.42, 0.66), (0.94, 0.78, 0.38)
GARLAND, BLOOM = (0.30, 0.46, 0.24), ((0.90, 0.30, 0.30), (0.96, 0.84, 0.40), (0.92, 0.92, 0.88))
STEP_WOOD, STUB = (0.58, 0.44, 0.30), (0.80, 0.74, 0.62)


def materials(moment):
    s = moment
    return dict(lime=kit.flat("wash_church_" + s, LIME[s]), inner=kit.flat("wash_church_in_" + s, INNER[s]), dado=kit.flat("wash_church_dado_" + s, DADO[s]),
                dressed=kit.flat("stone_church_" + s, DRESSED[s]), roof=kit.flat("tile_church_" + s, ROOF[s]),
                roof_under=kit.flat("roof_church_under", (0.50, 0.38, 0.30), both=True), oak=kit.flat("timber_church_" + s, OAK[s]),
                flag0=kit.flat("stone_church_flag0", FLAGS[0]), flag1=kit.flat("stone_church_flag1", FLAGS[1]),
                glass=kit.flat("glass", kit.GLASS), lit=kit.flat("lamp_glass_church", kit.LAMP_GLASS), door=kit.flat("door_church", kit.DOOR),
                niche=kit.flat("paint_church_niche", NICHE), star=kit.flat("paint_church_star", STAR),
                garland=kit.flat("leaf_church_garland", GARLAND), bloom=[kit.flat("geranium_church_%d" % k, c) for k, c in enumerate(BLOOM)],
                iron=kit.flat("iron", kit.IRON), step=kit.flat("timber_church_step", STEP_WOOD), stub=kit.flat("timber_church_stub", STUB))


def side_windows():
    """The lancets down each long wall (houses.church_walls): their middles in x."""
    s = WIN["side"]
    L = C["w"]
    n = max(s["least"], int((L - 1.5) / s["every"]))
    return [X0 + 0.75 + (k + 0.5) * (L - 1.5) / n for k in range(n)]


def lancet(b, mat, frame_mat, face, c, half, z0, z1, out):
    """A round-headed lancet on a wall face: the glass (a rectangle and its half-round head) a hair off the face, and a dressed frame round it.
    `face` maps (along, up) to a point on the face, `out` is how far off it."""
    def ring(r, n=8):
        return [face(c + r * math.cos(math.pi * k / n), z1 + r * math.sin(math.pi * k / n), out) for k in range(n + 1)]
    bm = b.bm(mat)
    bm.faces.new([bm.verts.new(p) for p in (face(c - half, z0, out), face(c + half, z0, out), face(c + half, z1, out), face(c - half, z1, out))])
    head = ring(half)
    ctr = bm.verts.new(face(c, z1, out))
    for p, q in zip(head, head[1:]):
        bm.faces.new([ctr, bm.verts.new(p), bm.verts.new(q)])
    fm = b.bm(frame_mat)                                                       # the frame: jambs, sill and the arch's ring, 0.12 wide
    f = 0.12
    for (a0, a1, b0, b1) in ((c - half - f, c - half, z0 - f, z1), (c + half, c + half + f, z0 - f, z1), (c - half - f, c + half + f, z0 - f, z0)):
        fm.faces.new([fm.verts.new(p) for p in (face(a0, b0, out + 0.01), face(a1, b0, out + 0.01), face(a1, b1, out + 0.01), face(a0, b1, out + 0.01))])
    inner, outer = ring(half), ring(half + f)
    for p0, p1, q0, q1 in zip(inner, inner[1:], outer, outer[1:]):
        fm.faces.new([fm.verts.new(v) for v in (q0, q1, p1, p0)])


def faces():
    """The wall faces as maps (along, up, off) -> a point: the south and north outsides and insides, the east front's outside and inside. Drawn in
    (along, up) order a face winds toward -y on the south's outside and the north's inside and toward +x on the east's outside; the others are drawn
    mirrored about the window's middle (NATURAL)."""
    return dict(
        s_out=lambda a, z, o: (a, Y0 - o, z), s_in=lambda a, z, o: (a, Y0 + TH + o, z),
        n_out=lambda a, z, o: (a, Y1 + o, z), n_in=lambda a, z, o: (a, Y1 - TH - o, z),
        e_out=lambda a, z, o: (X1 + o, a, z), e_in=lambda a, z, o: (X1 - TH - o, a, z),
        w_in=lambda a, z, o: (X0 + TH + o, a, z))


def walls(b, Mm, moment):
    """The nave's walls on their solids (the plan's boxes, lime outside), a lime skin inside over an ochre dado, quoins and the plinth course of
    dressed stone, the gables up to the roof."""
    for bl in CH.nave_walls(PAD - 0.6, PAD, EAVE):
        b.box(Mm["lime"], bl.x0, bl.x1, bl.y0, bl.y1, bl.z0, bl.z1)
    e = 0.006                                                                  # the inside: a skin a few mm in from the solid's faces
    for (x0, x1, y0, y1) in ((X0 + TH, X1 - TH, Y0 + TH, Y0 + TH + e), (X0 + TH, X1 - TH, Y1 - TH - e, Y1 - TH), (X0 + TH, X0 + TH + e, Y0 + TH, Y1 - TH)):
        b.box(Mm["dado"], x0, x1, y0, y1, PAD, PAD + 1.2)
        b.box(Mm["inner"], x0, x1, y0, y1, PAD + 1.2, EAVE)
    for (ya, yb) in ((Y0 + TH, CH.DA), (CH.DB, Y1 - TH)):
        b.box(Mm["dado"], X1 - TH - e, X1 - TH, ya, yb, PAD, PAD + 1.2)
        b.box(Mm["inner"], X1 - TH - e, X1 - TH, ya, yb, PAD + 1.2, EAVE)
    b.box(Mm["inner"], X1 - TH - e, X1 - TH, CH.DA, CH.DB, PAD + CH.DH, EAVE)
    for x in (X0, X1):                                                         # the quoins, long and short in turn
        for y in (Y0, Y1):
            for k in range(11):
                z = PAD + 0.2 + k * 0.72
                lu, lv = (0.5, 0.28) if k % 2 == 0 else (0.28, 0.5)
                sx, sy = (1 if x == X0 else -1), (1 if y == Y0 else -1)
                b.box(Mm["dressed"], min(x, x + sx * lu) - 0.02, max(x, x + sx * lu) + 0.02, min(y, y + sy * lv) - 0.02, max(y, y + sy * lv) + 0.02, z, z + 0.36)
    b.box(Mm["dressed"], X0 - 0.06, X1 + 0.06, Y0 - 0.06, Y1 + 0.06, PAD - 0.6, PAD + 0.3)   # the plinth course, round the outside
    for x, s in ((X0, 1), (X1, -1)):                                           # the gables: outside and in
        for xx, wind in ((x, s < 0), (x + s * TH, s > 0)):
            m = Mm["lime"] if xx == x else Mm["inner"]
            bm = b.bm(m)
            pts = [(xx, Y0, EAVE), (xx, Y1, EAVE), (xx, CY, EAVE + RISE - OVER * math.tan(PITCH))]
            bm.faces.new([bm.verts.new(p) for p in (pts if wind else pts[::-1])])


def windows(b, Mm, moment):
    """The lancets of the long walls and the east front, and the rose: glass outside and in (B: every other one lit by the candles inside)."""
    F = faces()
    s, fr = WIN["side"], WIN["front"]
    for k, x in enumerate(side_windows()):
        for side, (fo, fi) in enumerate((("s_out", "s_in"), ("n_out", "n_in"))):
            lit = moment == "B" and (k + side) % 2 == 0
            g = Mm["lit"] if lit else Mm["glass"]
            z0, z1 = PAD + s["z"][0], PAD + s["z"][1] - s["half"]
            for key in (fo, fi):
                f = F[key]
                wf = f if key in NATURAL else (lambda a, z, o, f=f: f(2 * x - a, z, o))
                lancet(b, g, Mm["dressed"], wf, x, s["half"], z0, z1, 0.02)
            if lit:                                                            # the candle on the sill inside
                y = Y0 + TH + 0.12 if side == 0 else Y1 - TH - 0.12
                b.tube(Mm["dressed"], (x, y, z0 - 0.02), (x, y, z0 + 0.18), 0.035, n=6)
                b.sphere(Mm["lit"], (x, y, z0 + 0.24), 0.04)
    for sg in (-1, 1):                                                         # the east front's lancets, beside the porch
        y = CY + sg * fr["off"]
        g = Mm["lit"] if moment == "B" and sg > 0 else Mm["glass"]
        for key in ("e_out", "e_in"):
            f = F[key]
            wf = f if key in NATURAL else (lambda a, z, o, f=f, y=y: f(2 * y - a, z, o))
            lancet(b, g, Mm["dressed"], wf, y, fr["half"], PAD + fr["z"][0], PAD + fr["z"][1] - fr["half"], 0.02)
    zr, rr, nr = WIN["rose"]                                                   # the rose: a wheel of glass in a dressed ring, with spokes
    g = Mm["lit"] if moment == "B" else Mm["glass"]
    for xx, d in ((X1 + 0.02, 1), (X1 - TH - 0.02, -1)):
        c = (xx, CY, PAD + zr)
        pts = [(xx, CY + rr * math.cos(2 * math.pi * k / 24), PAD + zr + rr * math.sin(2 * math.pi * k / 24)) for k in range(24)]
        bm = b.bm(g)
        cv = bm.verts.new(c)
        for p, q in zip(pts, pts[1:] + pts[:1]):
            bm.faces.new([cv, bm.verts.new(p), bm.verts.new(q)] if d > 0 else [cv, bm.verts.new(q), bm.verts.new(p)])
        for k in range(nr):
            a = 2 * math.pi * k / nr
            b.tube(Mm["dressed"], (xx + d * 0.02, CY, PAD + zr), (xx + d * 0.02, CY + rr * math.cos(a), PAD + zr + rr * math.sin(a)), 0.035, n=4)
        for p, q in zip(pts, pts[1:] + pts[:1]):
            b.tube(Mm["dressed"], (p[0] + d * 0.02, p[1], p[2]), (q[0] + d * 0.02, q[1], q[2]), 0.08, n=4)


def door(b, Mm, moment):
    """The door: jambs and a lintel of dressed stone, a half-round tympanum over the lintel in a ring of voussoirs; two leaves open inward."""
    da, db, dh = CH.DA, CH.DB, CH.DH
    cy, r = 0.5 * (da + db), 0.5 * (db - da)
    for y0, y1 in ((da - 0.2, da), (db, db + 0.2)):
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
    w = 0.5 * (db - da)
    for y, s in ((da, 1), (db, -1)):                                           # the leaves, open into the nave against the reveal
        b.box(Mm["door"], X1 - TH - w, X1 - TH, y + s * 0.02 - (0.06 if s < 0 else 0.0), y + s * 0.02 + (0.06 if s > 0 else 0.0), PAD + 0.02, PAD + dh - 0.05)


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
    """The flags of the floor, the painted niche behind the altar; A the fair's garlands, B a lamp by the door."""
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
    xn = X0 + TH + 0.012                                                       # the niche: a half-round headed panel of blue on the west wall, gold stars
    bm = b.bm(Mm["niche"])
    r = 1.6
    pts = [(xn, CY + r * math.cos(math.pi * k / 12), PAD + 4.0 + r * math.sin(math.pi * k / 12)) for k in range(13)]
    bm.faces.new([bm.verts.new(p) for p in ((xn, CY - r, PAD + 1.2), (xn, CY + r, PAD + 1.2), (xn, CY + r, PAD + 4.0), (xn, CY - r, PAD + 4.0))])
    cv = bm.verts.new((xn, CY, PAD + 4.0))
    for p, q in zip(pts, pts[1:]):
        bm.faces.new([cv, bm.verts.new(p), bm.verts.new(q)])
    for k in range(16):
        y, z = CY + rng.uniform(-1.4, 1.4), PAD + rng.uniform(1.6, 5.0)
        if z > PAD + 4.0 and abs(y - CY) > math.sqrt(max(0.0, r * r - (z - PAD - 4.0) ** 2)) - 0.15:
            continue
        b.box(Mm["star"], xn, xn + 0.01, y - 0.09, y + 0.09, z - 0.09, z + 0.09)
    if moment == "A":                                                          # the garlands, swagged between the lancets of both walls and over the door
        xs = [X0 + TH + 0.3] + side_windows() + [X1 - TH - 0.3]
        for y in (Y0 + TH + 0.08, Y1 - TH - 0.08):
            for xa, xb in zip(xs, xs[1:]):
                swag(b, Mm, (xa, y, PAD + 2.1), (xb, y, PAD + 2.1), 0.45, rng)
        swag(b, Mm, (X1 - TH - 0.08, CH.DA - 0.3, PAD + CH.DH + 0.5), (X1 - TH - 0.08, CH.DB + 0.3, PAD + CH.DH + 0.5), 0.35, rng)
    else:                                                                      # the lamp by the door, on a hook in the wall inside
        lx, ly, lz = CH.DOOR_LAMP                                              # where the plan lights it (parts/church.py)
        b.tube(Mm["iron"], (X1 - TH, ly, PAD + lz + 0.6), (lx, ly, PAD + lz + 0.6), 0.015, n=4)
        b.tube(Mm["iron"], (lx, ly, PAD + lz + 0.6), (lx, ly, PAD + lz + 0.35), 0.012, n=4)
        b.box(Mm["iron"], lx - 0.1, lx + 0.1, ly - 0.1, ly + 0.1, PAD + lz, PAD + lz + 0.03)
        b.box(Mm["lit"], lx - 0.08, lx + 0.08, ly - 0.08, ly + 0.08, PAD + lz + 0.03, PAD + lz + 0.3)
        b.box(Mm["iron"], lx - 0.1, lx + 0.1, ly - 0.1, ly + 0.1, PAD + lz + 0.3, PAD + lz + 0.35)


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


def porch(b, Mm, moment, rng):
    """The porch on its solids: piers with a base and a capital, the flat roof with a cornice; the fair's steps (A) or their stubs (B)."""
    for bl in CH.porch_piers():
        b.box(Mm["dressed"], bl.x0, bl.x1, bl.y0, bl.y1, bl.z0, bl.z1)
        b.box(Mm["dressed"], bl.x0 - 0.08, bl.x1 + 0.08, bl.y0 - 0.08, bl.y1 + 0.08, CH.PORCH_FOOT, CH.PORCH_FOOT + 0.3)
        b.box(Mm["dressed"], bl.x0 - 0.1, bl.x1 + 0.1, bl.y0 - 0.1, bl.y1 + 0.1, bl.z1 - 0.25, bl.z1)
    r = CH.porch_roof()
    b.box(Mm["dressed"], r.x0, r.x1, r.y0, r.y1, r.z0, r.z1)
    b.box(Mm["dressed"], r.x0, r.x1 + 0.12, r.y0 - 0.12, r.y1 + 0.12, r.z1 - 0.12, r.z1)       # the cornice's lip
    s = spec.PORCH_STEPS
    top = spec.PORCH["roof_top"]
    if moment == "A":                                                          # a timber stair: two stringers, treads, a rail on its open side
        n = 18
        for sx in (-s["w"] / 2, s["w"] / 2 - 0.08):
            p0 = (s["x"] + sx + 0.04, s["y0"], s["z0"])
            p1 = (s["x"] + sx + 0.04, s["y1"], top)
            b.tube(Mm["step"], (p0[0], p0[1], p0[2] - 0.1), (p1[0], p1[1], p1[2] - 0.1), 0.06, n=4)
        for k in range(1, n):
            f = k / n
            y = s["y0"] + (s["y1"] - s["y0"]) * f
            z = s["z0"] + (top - s["z0"]) * f
            b.box(Mm["step"], s["x"] - s["w"] / 2, s["x"] + s["w"] / 2, y - 0.14, y + 0.14, z - 0.05, z + 0.03)
        for k in range(0, n + 1, 3):
            f = k / n
            y = s["y0"] + (s["y1"] - s["y0"]) * f
            z = s["z0"] + (top - s["z0"]) * f
            b.tube(Mm["step"], (s["x"] + s["w"] / 2, y, z), (s["x"] + s["w"] / 2, y, z + 0.95), 0.03, n=4)
        b.tube(Mm["step"], (s["x"] + s["w"] / 2, s["y0"], s["z0"] + 0.95), (s["x"] + s["w"] / 2, s["y1"], top + 0.95), 0.03, n=4)
    else:
        for k in range(4):
            y = s["y0"] + (s["y1"] - s["y0"]) * (k + 0.5) / 4
            for sx in (-0.6, 0.6):
                b.tube(Mm["stub"], (s["x"] + sx, y, s["z0"] - 0.2), (s["x"] + sx, y, s["z0"] + rng.uniform(0.15, 0.35)), 0.085, n=6, r2=0.07)


def build_church():
    """Both moments of the church (the plan's house tagged 'church')."""
    for moment in ("A", "B"):
        rng = random.Random(31)
        Mm = materials(moment)
        b = kit.Builder(Matrix.Identity(4))
        walls(b, Mm, moment)
        windows(b, Mm, moment)
        door(b, Mm, moment)
        roof(b, Mm, moment)
        nave_inside(b, Mm, moment, rng)
        b.objects("church_" + moment, moment=moment)


def build_porch():
    """Both moments of the porch and the fair's steps."""
    for moment in ("A", "B"):
        rng = random.Random(37)
        Mm = materials(moment)
        b = kit.Builder(Matrix.Identity(4))
        porch(b, Mm, moment, rng)
        b.objects("porch_" + moment, moment=moment)
