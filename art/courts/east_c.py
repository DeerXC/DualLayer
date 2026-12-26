"""Direction c of the houses round the east court (look.py): the gallery house. Narrow high gables; toward the sea a stack of timber galleries on brackets, open below for work and
glazed above for the light, in one colour of joinery against a pale wall; an arch at the ground where work goes in and out.

    sayo      the high one: arch, open loggia, glazed balcony and a gable of its own over one axis; three lanterns in the loggia: a bare frame, one half painted, one finished
    ana       the broad one: a slender gable over an open gallery and a glazed bay on the ground, paper flowers on threads in it; a calm wall, a low wing toward the sea
    stall_w   the low one: a serving hatch on the court with its steamers, its shutter the awning; toward the market a pair of windows with a rail, and a store door at its foot
    stall_e   the slim one: a glazed box over the harbour with a telescope in it, a house that looks out

What shines in the evening is lit by the lights of the houses (directions.py `lights`) and never shines of its own, so it is a plain thing by day.
Numbers of a house stand in its own function; the lantern and the flower come first. Heights in metres over the floor of the court.
"""
import math

from mathutils import Matrix, Vector

import kit
import planhouse
from parts import House, Opening, beam, bench, blind, caps, chimney, flags, foot, frame, gabled, gallery, glazing, hood, knee, lamp, leaf, plate, pot, rail, ridge_of, slope, small_roof, stool, walls, window

GREEN, BLUE, BRICK, SLATE = (0.15, 0.41, 0.35), (0.18, 0.36, 0.55), (0.55, 0.27, 0.20), (0.29, 0.38, 0.40)
TILE = (0.70, 0.41, 0.30)
LOOK = dict(sayo=((0.95, 0.84, 0.70), GREEN), ana=((0.95, 0.92, 0.84), BLUE), stall_w=((0.98, 0.89, 0.68), BRICK), stall_e=((0.96, 0.92, 0.83), SLATE))
LEAF = dict(sayo=(0.17, 0.44, 0.37), ana=(0.23, 0.42, 0.62), stall_w=(0.60, 0.30, 0.22), stall_e=(0.32, 0.42, 0.44))          # the leaf of the door, a step lighter than the joinery
CREAM, CANE = (0.98, 0.83, 0.55), (0.86, 0.64, 0.35)
MILK = (0.55, 0.62, 0.72)                                               # the milk glass over a lit door: slate blue in the shade of noon, warm by the light before it
PAPER, CORAL, HEART = (0.99, 0.94, 0.82), (0.88, 0.40, 0.36), (0.95, 0.78, 0.36)


# ---------------------------------------------------------------------------------------------------- the signs
def lantern(b, M, u, v, z, r, high, stage):
    """A lantern of `high` metres hung by its top at z, at a stage of its making: 0 the bare frame of cane, 1 papered and painted on one side, 2 finished."""
    n, m = 8, 16
    ring = [(z - 0.08 - high * k / n, r * (0.55 + 0.45 * math.sin(math.pi * (0.08 + 0.84 * k / n)))) for k in range(n + 1)]
    at = [[(u + q * math.cos(2 * math.pi * k / m), v + q * math.sin(2 * math.pi * k / m), zz) for k in range(m)] for zz, q in ring]
    for one, two in zip(at, at[1:]):
        row = at.index(one)
        for k in range(m):
            x = (k + 1) % m
            if stage == 0:
                if k % 2 == 0:
                    b.tube(M["cane"], one[k], two[k], 0.011, n=4)
                if row % 2 == 0:
                    b.tube(M["cane"], one[k], one[x], 0.011, n=4)
            else:
                red = row in (3, 4) and (stage == 2 or 8 <= k <= 11)
                b.quad(M["red"] if red else M["paper"], [one[k], two[k], two[x], one[x]])
    for zz in (z - 0.08, z - 0.08 - high):
        b.tube(M["cane"] if stage == 0 else M["iron"], (u, v, zz - 0.02), (u, v, zz + 0.02), r * 0.62, n=10)
    b.tube(M["iron"], (u, v, z - 0.06), (u, v, z + 0.02), 0.010, n=4)


def flower(b, M, kind, u, v, z, r, turn=0.0, thread=None):
    """A flower of cut paper with its face to the outside (-v), less than 3 cm thick, on a thread up to the height `thread`. Its kind is a row of FLOWERS."""
    rings, heart = FLOWERS[kind]
    for ring, (n, size, wide, tip, colour) in enumerate(rings):
        half = math.pi / n * wide
        for k in range(n):
            a, out = turn + ring * math.pi / n + 2 * math.pi * k / n, 0.006 * ring + 0.003 * (k % 2)
            outline = ((a, 0.04), (a - half, 0.62), (a - half * tip, 0.93), (a, 1.0), (a + half * tip, 0.93), (a + half, 0.62))
            b.quad(M[colour], [(u + r * size * q * math.cos(t), v - out, z + r * size * q * math.sin(t)) for t, q in outline])
    b.quad(M["heart"], [(u + r * heart * math.cos(math.pi * k / 5), v - 0.022, z + r * heart * math.sin(math.pi * k / 5)) for k in range(10)])
    if thread:
        b.tube(M["iron"], (u, v + 0.004, z), (u, v + 0.004, thread), 0.0035, n=3)


# a flower: its rings from the outside in, each (petals, size, width of a petal, how blunt its tip is, colour), and the size of its heart
FLOWERS = dict(
    dahlia=(((13, 1.0, 1.05, 0.45, "red"), (11, 0.74, 1.05, 0.45, "coral"), (8, 0.46, 1.05, 0.5, "rose")), 0.13),
    camellia=(((5, 1.0, 1.12, 0.75, "coral"), (5, 0.68, 1.1, 0.75, "rose")), 0.2),
    daisy=(((9, 1.0, 0.72, 0.6, "petal"),), 0.27),
    poppy=(((4, 1.0, 1.15, 0.85, "red"),), 0.22),
    star=(((6, 1.0, 0.95, 0.05, "gold"), (6, 0.5, 0.9, 0.05, "paper")), 0.12),
    cosmos=(((8, 1.0, 0.95, 0.85, "rose"),), 0.16),
)


# ---------------------------------------------------------------------------------------------------- the four houses
def sayo(h):
    M, mid = h.M, 0.76                                                  # the axis of the arch and the galleries, away from the corner where the lane comes in
    g0, g1, out = mid - 1.42, mid + 1.42, 0.80
    porch = 0.32                                                        # WHY: the hill lies behind the front, so the depth of the arch is won before the wall
    arch = Opening("front", "arch", mid, 0.0, 1.8, 2.45, arch=True, depth=0.52, out=porch)
    french = [Opening("front", "french", mid + s * 0.66, 2.92, 0.9, 1.95, depth=0.25) for s in (-1, 1)]
    ground, upper = Opening("front", "window", -1.62, 1.45, 0.52, 0.72, depth=0.28), Opening("front", "window", -1.62, 3.95, 0.70, 1.35, depth=0.28)
    attic = Opening("front", "window", 0.0, 9.2, 0.6, 0.85, arch=True, depth=0.25)
    sides = [Opening(face, "window", u, z, w, high, depth=0.28) for face, u in (("end0", 1.05), ("end1", -0.6)) for z, w, high in ((3.9, 0.85, 1.45), (6.95, 0.6, 0.8))]
    back = [Opening("back", "window", 0.4, 6.6, 0.85, 1.3, depth=0.28)]
    gabled(h, (h.u0, h.u1, 0.0, h.d), h.eave, 38.0, h.over, False, [arch._replace(depth=0.2, out=0.0), ground, upper, attic] + french + sides + back)
    walls(h, [arch], (mid - 1.21, mid + 1.21, -porch, 0.1, h.foot - 0.6, 2.62))
    b = h.on("front")
    # the arch: a screen of doors in its shade
    v, spring = 0.12, arch.spring
    kit.plank_doors(b, M, M["door"], mid - 0.56, mid + 0.56, v, 0.16, spring + 0.12, h.rng)
    for s in (-1, 1):
        blind(b, M, mid + s * 0.735, 0.75, 0.33, spring - 0.63, v, grid=(1, 2))
        b.box(M["trim"], *sorted((mid + s * 0.58, mid + s * 0.91)), v, v + 0.05, 0.1, 0.75)
        b.box(M["trim"], *sorted((mid + s * 0.55, mid + s * 0.62)), v - 0.05, v + 0.03, 0.1, spring + 0.12)
    b.box(M["trim"], mid - 0.91, mid + 0.91, v - 0.05, v + 0.03, spring + 0.10, spring + 0.20)
    b.quad(M["milk"], [(u, v, z) for u, z in kit.arch_points(mid, spring + 0.2, 0.70)])
    for a in (45, 90, 135):
        b.tube(M["frame"], (mid, v - 0.01, spring + 0.2), (mid + 0.70 * math.cos(math.radians(a)), v - 0.01, spring + 0.2 + 0.70 * math.sin(math.radians(a))), 0.025, n=4)
    b.box(M["step"], mid - 0.90, mid + 0.90, -porch - 0.02, 0.25, -0.2, 0.16)
    frame(h, arch, "stone")
    lamp(h, "front", g1 + 0.12, 1.98)
    # the galleries over it
    gallery(h, "front", g0, g1, 2.9, 5.0, out, 3, False)
    gallery(h, "front", g0, g1, 5.12, 7.05, out, 3, True, joists=False)
    for u in (g0 + 0.1, g1 - 0.1):
        knee(b, M, u, 2.7, out - 0.05, 1.0, wide=0.17)
    for o in french:
        glazing(b, M, o.u, o.z, o.w, o.h, o.depth - 0.04, grid=(2, 4))
    half, over, eave = (g1 - g0) / 2, 0.24, 7.08
    top, wall = ridge_of(half, eave, 38.0, over), eave + over * math.tan(math.radians(38.0))
    r = kit.Builder(h.frame @ Matrix.Translation((mid, 0.0, 0.0)))
    slope(r, M, (-half - over, 0.0, eave), (-half - over, -out - 0.22, eave), (0, -out - 0.22, top), (0, 0.0, top), (False, True), full=True)
    slope(r, M, (half + over, -out - 0.22, eave), (half + over, 0.0, eave), (0, 0.0, top), (0, -out - 0.22, top), (True, False), full=True)
    caps(r, M, (0, -out - 0.26, top), (0, 0.0, top))
    r.quad(M["trim"], [(-half, 0.06 - out, eave - 0.05), (half, 0.06 - out, eave - 0.05), (half, 0.06 - out, wall), (0, 0.06 - out, top), (-half, 0.06 - out, wall)])
    for s in (-1, 1):
        beam(r, M["trim"], (s * half, 0.03 - out, wall - 0.10), (0, 0.03 - out, top - 0.10), 0.08, 0.13)
    r.box(M["trim"], -0.05, 0.05, -out, 0.06 - out, eave, top - 0.1)
    r.objects(h.name("gablet"))
    # the sign: three lanterns at three stages, the finished one to the right
    for u, z, r, high, stage in ((-0.92, 4.72, 0.15, 0.35, 0), (-0.12, 4.86, 0.19, 0.45, 1), (0.86, 4.76, 0.26, 0.60, 2)):
        lantern(b, M, mid + u, -0.50, z, r, high, stage)
        b.tube(M["iron"], (mid + u, -0.50, z), (mid + u, -0.50, 4.90), 0.008, n=4)
    b.box(M["timber"], g0 + 0.1, g1 - 0.1, -0.53, -0.47, 4.86, 4.93)
    # by the arch: the brushes on their rail, a shelf with the paints and what ran down from it, the stool
    x = -0.93
    b.box(M["timber"], x - 0.30, x + 0.30, -0.04, 0.0, 1.62, 1.70)
    for k, (long, tip) in enumerate(((0.34, "red"), (0.27, "heart"), (0.38, "iron"), (0.30, "red"), (0.24, "trim"))):
        u = x - 0.22 + 0.11 * k
        end = 1.66 - long                                                                                                # a stick, the ferrule, blunt bristles that flare to their end, the paint on them
        b.tube(M["cane"], (u, -0.055, 1.66), (u, -0.055, end), 0.011, n=6)
        b.tube(M["iron"], (u, -0.055, end + 0.01), (u, -0.055, end - 0.035), 0.017, n=8, r2=0.020)
        b.tube(M["rim"], (u, -0.055, end - 0.035), (u, -0.055, end - 0.075), 0.021, n=8, r2=0.028)
        b.tube(M[tip], (u, -0.055, end - 0.075), (u, -0.055, end - 0.125), 0.028, n=8, r2=0.033)
    b.box(M["sill"], x - 0.33, x + 0.33, -0.24, 0.02, 0.86, 0.93)
    for u, colour, run in ((-0.2, "red", 0.30), (0.02, "heart", 0.17), (0.21, "trim", 0.24)):
        b.tube(M["pot"], (x + u, -0.12, 0.93), (x + u, -0.12, 1.03), 0.055, n=8, r2=0.065)
        b.tube(M[colour], (x + u, -0.12, 1.03), (x + u, -0.12, 1.035), 0.055, n=8)
        b.box(M[colour], x + u - 0.018, x + u + 0.022, -0.246, -0.238, 0.86, 0.94)
        b.box(M[colour], x + u - 0.012, x + u + 0.012, -0.007, 0.0, 0.86 - run, 0.86)
    stool(b, M, x - 0.12, -0.19)
    # the plain strip beside them, the ends, the chimney
    window(h, ground, panes=(2, 2))
    for u in (-0.12, 0.0, 0.12):
        b.tube(M["iron"], (ground.u + u, 0.05, ground.z), (ground.u + u, 0.05, ground.z + ground.h), 0.012, n=5)
    window(h, upper, shutters="open")
    window(h, attic, panes=(2, 2), surround=None)
    for o in sides + back:
        window(h, o, panes=(2, 3) if o.h > 1 else (2, 2), shutters="open" if o.h > 1.4 else None)
    s = h.on("end0")
    s.box(M["wash"], -1.75, -0.65, -0.34, 0.1, h.foot - 0.6, 6.2)
    plate(s, M["wash"], [(-1.75, 6.2), (-0.65, 6.2), (-0.88, 6.75), (-1.52, 6.75)], -0.34, 0.1)
    s.box(M["wash"], -1.52, -0.88, -0.34, 0.3, 6.7, 11.2)
    s.box(M["ridge"], -1.60, -0.80, -0.42, 0.38, 11.2, 11.3)
    for u in (-1.36, -1.04):
        s.tube(M["pot"], (u, -0.02, 11.3), (u, -0.02, 11.7), 0.12, n=9, r2=0.09)
    foot(h, "front", h.u0, h.u1, [(mid - 1.21, mid + 1.21)])
    foot(h, "front", mid - 1.21, mid + 1.21, [(mid - 1.13, mid + 1.13)], base=porch)
    foot(h, "end1", -h.d / 2, h.d / 2)
    flags(h, h.u0 + 0.1, h.u1, 1.15)


def ana(h):
    M, out = h.M, 0.30                                                   # the bay stands so far before the wall
    b0, b1 = -2.95, -0.72
    mid = (b0 + b1) / 2
    entrance = Opening("front", "door", 0.30, 0.14, 1.0, 2.25, depth=0.26)
    tall = Opening("front", "window", 1.05, 3.75, 0.95, 1.55, depth=0.28)
    others = [Opening("end0", "window", -0.6, 3.75, 0.95, 1.45, depth=0.28), Opening("end1", "window", -1.4, 3.9, 0.65, 0.95, depth=0.28)] + \
        [Opening("back", "window", u, 3.75, 0.85, 1.3, depth=0.28) for u in (-1.3, 1.3)]
    over_bay = Matrix.Translation((b1 - 5.0, 0.0, 11.6)) @ Matrix.Diagonal((10.0, h.d, 10.0, 1.0))                    # what of the body would stand over the roof of the bay
    top = gabled(h, (h.u0, h.u1, 0.0, h.d), h.eave, 36.0, h.over, True, [entrance, tall] + others, start=b1 + 0.05, more=[(over_bay, 0.0)])
    french = Opening("front", "french", mid, 2.95, 1.2, 1.95, depth=0.2, out=out)
    attic = Opening("front", "window", mid, 6.45, 0.55, 0.8, arch=True, depth=0.24, out=out)
    gabled(h, (b0, b1, -out, h.d / 2 + 0.1), top - ridge_of((b1 - b0) / 2, 0.0, 40.0, 0.34), 40.0, 0.34, False, [french, attic], verge=0.30, ends=(True, False))
    # the glazed bay with the flowers, on a base of the wall itself, and the open gallery over it
    g0, g1, deep, z0, z1 = mid - 0.98, mid + 0.98, 0.62, 0.42, 2.62
    b = h.on("front", out)
    b.box(M["wash"], g0 + 0.03, g1 - 0.03, 0.03 - deep, 0.02, -0.5, z0)
    b.box(M["stone"], g0 - 0.05, g1 + 0.05, -deep - 0.06, 0.02, z0 - 0.07, z0 + 0.01)
    gallery(h, "front", g0, g1, z0 + 0.01, z1, deep, 2, "room", base=out, grid=(2, 3), joists=False)
    u0, u1, over, floor = g0 - 0.10, g1 + 0.10, 0.95, 2.86
    gallery(h, "front", u0, u1, floor, floor + 2.12, over, 3, False, base=out)
    glazing(b, M, french.u, french.z, french.w, french.h, french.depth - 0.04, grid=(2, 4))
    small_roof(h, "front", u0, u1, floor + 2.14, floor + 2.78, over + 0.24, base=out)
    b.box(M["glow"], g0 + 0.06, g1 - 0.06, -0.015, 0.0, z0 + 0.05, z1 - 0.06)                                     # the back of the room, the lightest and warmest wall of the court
    # the sign: paper flowers on threads at two depths; the right sash is nearly empty, its flowers are still to be cut
    for k, (kind, u, z, r, back) in enumerate((("dahlia", -0.62, 2.06, 0.225, 0.13), ("daisy", -0.27, 1.72, 0.15, 0.10), ("camellia", -0.74, 1.52, 0.17, 0.30), ("star", -0.16, 2.20, 0.10, 0.32),
                                                ("poppy", -0.40, 1.36, 0.12, 0.14), ("cosmos", 0.33, 2.02, 0.13, 0.28), ("daisy", 0.72, 1.62, 0.08, 0.12))):
        flower(b, M, kind, mid + u, back - deep, z, r, turn=k * 0.7, thread=z1 - 0.05)
    b.box(M["bench"], mid - 0.86, mid + 0.86, 0.10 - deep, 0.0, 1.04, 1.09)                                        # her table: a roll of paper, a flower half made
    b.tube(M["coral"], (mid + 0.30, -0.22, 1.16), (mid + 0.74, -0.30, 1.16), 0.055, n=10)
    b.tube(M["paper"], (mid + 0.42, -0.36, 1.13), (mid + 0.80, -0.34, 1.13), 0.035, n=8)
    window(h, attic, panes=(2, 2), surround=None)
    # the door and the calm wall
    leaf(h, entrance, lit=True)
    hood(h, entrance.u, 1.36, 2.62)
    lamp(h, "front", 1.12, 2.12)
    window(h, tall, shutters="open")
    for o in others:
        window(h, o, panes=(2, 3) if o.h > 1 else (2, 2), shutters="open" if o.h > 1.4 else None)
    # the low wing toward the sea
    w0, w1, f, k, tilt, eave = h.u1 - 0.05, h.u1 + 1.5, 1.7, 4.9, math.radians(24.0), 2.45
    high = eave + (w1 - w0 + 0.3) * math.tan(tilt)
    small = Opening("front", "window", h.u1 + 0.72, 1.15, 0.5, 0.65, depth=0.25, out=-f)
    cut = Matrix.Translation((w1 + 0.3, 0, eave + 0.03)) @ Matrix.Rotation(tilt, 4, "Y") @ Matrix.Translation((0, 0, 5)) @ Matrix.Diagonal((20, 40, 10, 1))
    walls(h, [small], (w0, w1, f, k, h.foot - 1.6, high + 0.3), more=[(cut, 0.0)])
    slope(h.on("house"), M, (w1 + 0.3, f - 0.22, eave), (w1 + 0.3, k + 0.22, eave), (w0, k + 0.22, high), (w0, f - 0.22, high), full=True)
    window(h, small, panes=(2, 2))
    chimney(h, 1.7, 3.4, 0.62, h.ridge + 0.75, cap="pots")
    foot(h, "front", b1, h.u1, [(entrance.u - 0.68, entrance.u + 0.68), (2.0, 2.9)])
    foot(h, "end0", -h.d / 2, h.d / 2)
    foot(h, "end1", -h.d / 2, h.d / 2)
    flags(h, b1 - 0.1, h.u1 - 0.9, 1.1)
    h.on("end0").plant("bougainvillea", 1.15, 0.0, 0.0, 1.0)
    pot(h, 2.16, size=0.5, z=0.50, wide=0.75)                               # on the seat: at the foot of the wall it would stand before the drawing
    f = h.on("front")                                                      # left on the seat: a basket of cut paper, and one flower on the ground
    f.tube(M["cane"], (2.62, -0.22, 0.47), (2.62, -0.22, 0.62), 0.11, n=10, r2=0.15)
    f.tube(M["coral"], (2.62, -0.22, 0.60), (2.62, -0.22, 0.64), 0.13, n=7, r2=0.05)
    bench(h, "front", 2.45, 0.9, kind="wash")                              # the seat of the court, in the shade of the pine


def stall_w(h):
    M, d = h.M, h.d
    entrance = Opening("front", "door", -1.05, 0.14, 0.9, 2.2, depth=0.26)
    hatch = Opening("front", "hatch", 0.78, 1.0, 1.26, 1.2, depth=0.6)
    eye = Opening("front", "window", 0.0, 3.2, 0.55, 0.8, arch=True, depth=0.24)
    pair = [Opening("back", "window", u, 0.30, 0.84, 1.80, depth=0.26) for u in (-0.68, 0.68)]
    attic = Opening("back", "window", 0.0, 3.05, 0.5, 0.7, arch=True, depth=0.24)
    ends = [Opening("end1", "window", 0.3, 1.1, 0.8, 1.2, depth=0.28), Opening("end0", "window", 0.6, 1.1, 0.8, 1.2, depth=0.28)]
    gabled(h, (h.u0, h.u1, 0.0, d), h.eave, 38.0, h.over, False, [entrance, hatch, eye, attic] + pair + ends)
    leaf(h, entrance, light=0.3)
    lamp(h, "front", -0.24, 2.02)
    b = h.on("front")
    # the hatch: a counter of stone, a shelf with bowls, the shutter propped up as an awning
    a, c, top = hatch.u - hatch.w / 2, hatch.u + hatch.w / 2, hatch.z + hatch.h
    b.box(M["stone"], a - 0.12, c + 0.12, -0.30, hatch.depth, hatch.z - 0.12, hatch.z)
    for u in (a + 0.12, c - 0.12):
        b.box(M["stone"], u - 0.07, u + 0.07, -0.18, 0.0, hatch.z - 0.42, hatch.z - 0.12)
    b.box(M["blind"], a, c, hatch.depth - 0.05, hatch.depth, hatch.z, top)
    b.box(M["timber"], a, c, hatch.depth - 0.25, hatch.depth, hatch.z + 0.66, hatch.z + 0.70)
    for u, r, n in ((hatch.u - 0.28, 0.24, 3), (hatch.u + 0.27, 0.19, 1)):                                        # the sign: round steamers of cane, a stack and one just taken off it
        for k in range(n):
            b.tube(M["cane"], (u, 0.02, hatch.z + 0.15 * k), (u, 0.02, hatch.z + 0.15 * k + 0.12), r, n=14)
            b.tube(M["rim"], (u, 0.02, hatch.z + 0.15 * k + 0.12), (u, 0.02, hatch.z + 0.15 * k + 0.15), r + 0.012, n=14)
        if n > 1:
            b.tube(M["cane"], (u, 0.02, hatch.z + 0.15 * n), (u, 0.02, hatch.z + 0.15 * n + 0.07), r, n=14, r2=r * 0.35)
        else:
            for x, y in ((-0.08, 0.05), (0.08, 0.06), (0.0, -0.08)):
                b.sphere(M["paper"], (u + x, 0.02 + y, hatch.z + 0.17), 0.065)
    for k, colour in enumerate(("trim", "paper", "trim", "red")):
        u, z = a + 0.18 + k * (hatch.w - 0.36) / 3, hatch.z + 0.70
        b.tube(M[colour], (u, hatch.depth - 0.14, z), (u, hatch.depth - 0.14, z + 0.09), 0.05, n=10, r2=0.10)
    frame(h, hatch, "trim", 0.08, 0.03)
    tilt, n = math.radians(24.0), 6
    board = Matrix.Translation((hatch.u, -0.04, top + 0.10)) @ Matrix.Rotation(tilt, 4, "X")
    for k in range(n):
        b.cube(M["trim"], board @ Matrix.Translation((-hatch.w / 2 + (k + 0.5) * hatch.w / n, -0.45, 0.0)), (hatch.w / n - 0.012, 0.90, 0.045))
    for v in (-0.2, -0.76):
        b.cube(M["trim"], board @ Matrix.Translation((0, v, 0.04)), (hatch.w - 0.06, 0.09, 0.04))
    for u in (a + 0.04, c - 0.04):
        b.tube(M["iron"], (u, -0.02, top - 0.55), (u, -0.74, top + 0.10 - 0.74 * math.tan(tilt)), 0.014, n=5)
    b.tube(M["cane"], (-0.30, -0.24, 0.30), (-0.20, -0.02, 1.45), 0.014, n=6)                                      # the broom, left where the sweeping stopped
    b.tube(M["rim"], (-0.325, -0.29, 0.02), (-0.30, -0.24, 0.32), 0.10, n=8, r2=0.03)
    for o in (eye, attic):
        window(h, o, panes=(2, 2), surround=None)
    for o in ends:
        window(h, o, shutters="open")
    # toward the market: the pair of windows with a rail, the store door in its arch at the foot
    k = h.on("back")
    for o in pair:
        window(h, o, panes=(2, 4))
        rail(k, M, o.u, o.w, o.z)
    out, low = 1.05, -4.90                                                                                          # the porch comes out past the rubble foot of the house, which hid the leaf
    store = Opening("back", "arch", 0.0, low, 1.2, 2.1, arch=True, depth=0.35, out=out)
    walls(h, [store], (-1.12, 1.12, d - 0.1, d + out, h.foot - 0.6, low + 2.50))
    s = h.on("back", out)
    kit.plank_doors(s, M, h.material("store_door", LEAF["stall_w"]), -0.62, 0.62, 0.29, low, low + 2.12, h.rng)
    frame(h, store, "stone")
    s.box(M["stone"], -1.20, 1.20, -0.08, out, low + 2.50, low + 2.60)
    s.box(M["step"], -0.62, 0.62, -0.06, 0.35, low - 0.4, low + 0.03)
    s.box(M["pot"], -0.55, 0.55, 0.08, 0.34, low + 2.58, low + 2.78)
    s.plant("geraniums", 0.0, 0.2, low + 2.77)
    lamp(h, "back", -0.94, low + 1.78, base=out)                                                                     # (u of the back runs against the house's: 0.94 in `lights`)
    foot(h, "front", h.u0, h.u1, [(entrance.u - 0.62, entrance.u + 0.62)])
    flags(h, h.u0, h.u1, 1.0)


def stall_e(h):
    M, d = h.M, h.d
    entrance = Opening("front", "door", -0.50, 0.14, 0.86, 2.2, depth=0.26)
    beside = Opening("front", "window", 0.68, 1.15, 0.50, 0.85, depth=0.26)
    tall = Opening("front", "window", 0.0, 3.35, 0.72, 1.45, depth=0.28)
    eye = Opening("front", "window", 0.0, 5.55, 0.42, 0.62, arch=True, depth=0.22)
    low = Opening("back", "window", 0.0, 0.25, 0.9, 1.6, depth=0.26)
    attic = Opening("back", "window", 0.0, 5.35, 0.5, 0.75, arch=True, depth=0.22)
    ends = [Opening("end0", "window", 0.9, 3.35, 0.8, 1.35, depth=0.28), Opening("end0", "window", -1.5, 1.2, 0.55, 0.7, depth=0.28), Opening("end1", "window", -0.9, 3.35, 0.8, 1.35, depth=0.28)]
    gabled(h, (h.u0, h.u1, 0.0, d), h.eave, 40.0, h.over, False, [entrance, beside, tall, eye, low, attic] + ends)
    leaf(h, entrance)
    f = h.on("front")
    f.box(M["stone"], entrance.u - 0.70, entrance.u + 0.70, -0.24, 0.02, 2.56, 2.64)                               # a slab over the door and no roof: the canopy is ana's
    f.box(M["stone"], entrance.u - 0.62, entrance.u + 0.62, -0.15, 0.02, 2.49, 2.56)
    lamp(h, "front", 0.20, 2.02)
    window(h, beside, panes=(2, 2))
    bench(h, "front", 0.76, 0.84, kind="wash")
    f.box(M["cloth"], 0.52, 0.94, -0.40, -0.10, 0.47, 0.55)                                                        # the cushion and the cup of whoever sat here to look at the sea
    f.tube(M["paper"], (1.05, -0.25, 0.47), (1.05, -0.25, 0.56), 0.04, n=8)
    window(h, tall, shutters="open")
    for o in (eye, attic):
        window(h, o, panes=(2, 2), surround=None)
    for o in ends:
        window(h, o, panes=(2, 3) if o.h > 1 else (2, 2), shutters="open" if o.h > 1.1 else None)
    # toward the harbour: a plain window, and the glazed box over it with the telescope
    k = h.on("back")
    window(h, low, panes=(2, 3))
    rail(k, M, low.u, low.w, low.z)
    k.box(M["cloth"], -0.34, 0.06, -0.150, -0.137, low.z + 0.02, low.z + 0.52)                                      # a towel over the rail
    k.box(M["cloth"], -0.34, 0.06, -0.150, -0.10, low.z + 0.515, low.z + 0.53)
    z0, z1, out = 2.42, 4.45, 0.95
    gallery(h, "back", -1.1, 1.1, z0, z1, out, 2, "room")
    small_roof(h, "back", -1.1, 1.1, z1 + 0.02, z1 + 0.63, 1.2)
    for u in (-1.0, 1.0):
        knee(k, M, u, z0 - 0.20, 0.9, 1.0, wide=0.16)
    head = (0.30, -0.50, z0 + 1.18)
    for t in (0.5, 2.6, 4.7):
        k.tube(M["rim"], (head[0] + 0.24 * math.cos(t), head[1] + 0.24 * math.sin(t), z0), head, 0.017, n=5)
    k.tube(M["brass"], (0.62, -0.34, z0 + 1.06), (0.02, -0.62, z0 + 1.32), 0.042, n=8, r2=0.062)
    chimney(h, h.chimney["u"], h.chimney["v"], h.chimney["side"], h.chimney["top"], cap="pots")
    foot(h, "front", h.u0, h.u1, [(entrance.u - 0.60, entrance.u + 0.60), (0.32, 1.2)])
    foot(h, "end0", -d / 2, d / 2)
    flags(h, h.u0 + 0.2, h.u1 - 0.35, 0.75)


def build_house(tag, frame):
    wash, trim = LOOK[tag]
    h = House(tag, frame, wash, trim, tile=TILE, seed=len(tag))
    h.dark_panes()
    for name, look, colour in (("door", "door_leaf", LEAF[tag]), ("milk", "geranium_milk", MILK), ("glow", "geranium_glow", (1.0, 0.85, 0.58)), ("blind", "geranium_blind", CREAM),
                               ("cane", "geranium_cane", CANE), ("rim", "geranium_rim", (0.62, 0.40, 0.20)), ("cloth", "cloth_blue", (0.52, 0.64, 0.74))):
        h.M[name] = h.material(look, colour)
    for name, colour in (("paper", PAPER), ("petal", (1.0, 0.88, 0.62)), ("red", (0.80, 0.24, 0.20)), ("coral", CORAL), ("rose", (0.97, 0.66, 0.60)), ("gold", (0.96, 0.74, 0.30)), ("heart", HEART)):
        h.M[name] = h.material("geranium_%s" % name, colour, both=True)
    dict(sayo=sayo, ana=ana, stall_w=stall_w, stall_e=stall_e)[tag](h)
    h.finish()
