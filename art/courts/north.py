"""The houses of the north courts (look.py): tobi and hamo on the north-west court, shira on the north-east. White and pale sea green; ox-blood on tobi's door alone.
The hill shades this side for much of the day, so the walls are light, each house has one deep opening with a lit room behind it, and the roof edges stand against the sky.

    tobi      the high one, a gable at the end of the court: over the door a stage under an arch, with a curtain and the costume of a king on its stand; a child's door beside the large one
    hamo      the broad one, a long roof that runs down toward the sea: a pair of windows with a robe in each, a door of two leaves, a double seat under a vine
    shira     the one on the way: a kitchen with its own roof and chimney, open over a counter where the dumplings lie at each stage of the work

Numbers of a house stand in its own function; the parts of this court come first. Heights in metres over the floor of the court.
"""
import math

import bpy
from mathutils import Matrix, Vector

import kit
import planhouse
from parts import (House, Opening, balcony, beam, bench, caps, chimney, door, flags, foot, frame, gabled, gallery, knee, lamp, leaf, lit_panes, pergola, plate, prism, slope,
                   small_roof, walls, window)

TILE = (0.70, 0.41, 0.30)
WHITE, PALE = (0.98, 0.93, 0.82), (0.79, 0.90, 0.82)                    # the two walls of the court: lime white, and pale sea green
CHALK = (0.985, 0.932, 0.81)                                            # tobi's white, a little warmer: the hill shades that front
SEA, DEEP, OXBLOOD = (0.25, 0.50, 0.47), (0.16, 0.43, 0.41), (0.72, 0.24, 0.18)     # joinery, the shutters of hamo, the one red door
LEAF, LEAF_BLUE = (0.30, 0.58, 0.53), (0.31, 0.48, 0.66)                # the other doors: light enough to keep their colour in the evening
PANE = (0.22, 0.31, 0.45)                                               # an unlit pane, painted: the glass of the game mirrors the bright band over the horizon in the evening
LOOK = dict(tobi=(CHALK, SEA), hamo=(PALE, DEEP), shira=(WHITE, SEA))
CREAM, CORAL, GOLD, BLUE, INDIGO = (0.97, 0.92, 0.80), (0.86, 0.36, 0.32), (0.95, 0.74, 0.26), (0.16, 0.42, 0.72), (0.22, 0.31, 0.56)
ROOM = (0.91, 0.78, 0.53)                                               # the lit room behind a deep opening


# ---------------------------------------------------------------------------------------------------- parts of this court
def colour(h, name, rgb):
    """A dyed cloth or paper, drawn from both sides: the role of petals, the one that keeps a strong colour (palette.py ALBEDO)."""
    return h.material("geranium_" + name, rgb, both=True)


def lit(h):
    """The light of a room, for what is seen through a deep opening."""
    if "lit" not in h.M:
        h.M["lit"] = h.material("lamp_glass_room", ROOM)
    return h.M["lit"]


def fanlight(h, o, high=0.32, across=3):
    """The row of plain panes over a door."""
    planhouse.panes(h.on(o.face, o.out), h.M, o.u, o.z + o.h - high, o.w, high, o.depth - 0.06, grid=(across, 1))


def clear(h):
    """What is thin or hung (frames, shutters, rails, cloth, iron) hides no sky in the bake: the wall under it was written black, and at 8 cm a pixel that showed as a dark halo round it.
    The bake sees the shader, the game only the colour kept beside it (kit.flat)."""
    for m in {*h.M.values(), *(m for m in bpy.data.materials if m.name.split(".")[0].endswith("_" + h.tag))}:
        if m.name.startswith(("stone_light", "trim", "casing", "paint", "geranium", "iron")):
            nodes, links = m.node_tree.nodes, m.node_tree.links
            out = next(n for n in nodes if n.type == "OUTPUT_MATERIAL")
            links.new(nodes.new("ShaderNodeBsdfTransparent").outputs[0], out.inputs["Surface"])


def french(h, u, z, w, high, v, face="front", grid=(2, 4)):
    """A glazed door with a round head at the back of a deep opening, the lit room behind its bars."""
    b, M, spring = h.on(face), h.M, z + high - w / 2
    lit(h)
    lit_panes(b, M, u, z, w, spring - z, v - 0.05, grid)
    b.quad(M["lit"], [(p, v - 0.012, q) for p, q in kit.arch_points(u, spring, w / 2)])
    pts = kit.arch_points(u, spring, w / 2, n=12)
    for (ua, za), (uc, zc) in zip(pts, pts[1:]):
        beam(b, M["frame"], (ua, v - 0.05, za), (uc, v - 0.05, zc), 0.06, 0.05)
    b.box(M["frame"], u - 0.02, u + 0.02, v - 0.08, v - 0.02, spring, z + high)


def catslide(h, ridge_u, left, pitch, over, openings, verge=0.32):
    """The body of a house with its gable to the court and the ridge off the middle: the wall is `left` high at u0, the slope to u1 long and low. Returns the z of the ridge."""
    tilt = math.tan(math.radians(pitch))
    top = left + (ridge_u - h.u0) * tilt
    right = top - (h.u1 - ridge_u) * tilt
    cuts = [(Matrix.Translation((ridge_u, h.d / 2, top + 0.03)) @ Matrix.Rotation(s * math.radians(pitch), 4, "Y") @ Matrix.Translation((0, 0, 10)) @ Matrix.Diagonal((40, 40, 20, 1)), 0.0)
            for s in (-1, 1)]
    walls(h, openings, (h.u0, h.u1, 0.0, h.d, h.foot - 0.6, top + 0.5), more=cuts)
    b, M, f, k = h.on("house"), h.M, -verge, h.d + verge
    lo, hi = h.u0 - over, h.u1 + over
    slope(b, M, (hi, f, right - over * tilt), (hi, k, right - over * tilt), (ridge_u, k, top), (ridge_u, f, top), wall=over)
    slope(b, M, (lo, k, left - over * tilt), (lo, f, left - over * tilt), (ridge_u, f, top), (ridge_u, k, top), wall=over)
    caps(b, M, (ridge_u, f - 0.04, top), (ridge_u, k + 0.04, top))
    fall = Vector((0, 0, -0.13))
    for v in (-0.03, h.d + 0.03):
        for u, z in ((h.u0, left), (h.u1, right)):
            beam(b, M["cornice"], Vector((u, v, z)) + fall, Vector((ridge_u, v, top)) + fall, 0.07, 0.17)
    return top


def curtain(b, mats, jamb, side, reach, waist, z0, v, head, rows=14, cols=12):
    """Half of a stage curtain, tied back at its jamb: `side` -1 at the left jamb, 1 at the right; `reach` its width at the head, `waist` the z of the tie; `head(u)`: the z of its top.
    Stripes of the colours `mats` in turn."""
    def wide(t):
        """The part of `reach` it covers at t, 0 at the head, 1 at the foot."""
        tie = 0.66
        return 0.30 + 0.70 * (1 - math.sin(math.pi / 2 * t / tie)) if t < tie else 0.30 + 0.16 * math.sin(math.pi / 2 * (t - tie) / (1 - tie))
    grid = []
    for r in range(rows + 1):
        t, line = r / rows, []
        for k in range(cols + 1):
            s = k / cols
            z = head(jamb - side * reach * s)
            line.append((jamb - side * reach * wide(t) * s, v + 0.05 * math.cos(math.pi * k), z + (z0 - z) * t + 0.10 * s * math.sin(math.pi * t)))
        grid.append(line)
    for r in range(rows):
        for k in range(cols):
            q = [grid[r][k], grid[r][k + 1], grid[r + 1][k + 1], grid[r + 1][k]]
            b.quad(mats[(k // 2) % len(mats)], q if side > 0 else q[::-1])
    b.tube(mats[0], (jamb, v - 0.09, waist), (jamb - side * reach * 0.34, v - 0.09, waist - 0.05), 0.035, n=6)


def star(b, mat, u, z, r, v0, v1):
    """A star of five points."""
    plate(b, mat, [(u + q * math.sin(math.pi * k / 5), z + q * math.cos(math.pi * k / 5)) for k, q in ((k, r if k % 2 == 0 else 0.43 * r) for k in range(10))], v0, v1)


def costume(b, M, cloth, tunic, gold, paper, dark, u, v, z, top):
    """The costume of a king on its stand: a cross-bar through the sleeves of the tunic, the cape spread behind and open at the front, a paper mask with a crown over it.
    `z`: the foot of the stand, `top`: the cross-bar."""
    b.tube(M["timber"], (u, v, z), (u, v, top + 0.30), 0.024, n=6)
    b.box(M["timber"], u - 0.26, u + 0.26, v - 0.03, v + 0.03, z, z + 0.05)
    b.box(M["timber"], u - 0.03, u + 0.03, v - 0.24, v + 0.24, z, z + 0.05)
    b.tube(M["timber"], (u - 0.74, v, top - 0.03), (u + 0.74, v, top - 0.03), 0.02, n=6)
    rows, cols, low = 8, 20, 1.10                                       # the cape, a sheet in folds from shoulder to shoulder
    grid = []
    for j in range(rows + 1):
        t = j / rows
        half = 0.25 + 0.47 * t ** 0.75
        grid.append([(u + half * s, v + 0.17 - 0.13 * s * s + 0.045 * t * math.cos(6 * math.pi * s), top + 0.05 * (1 - abs(s)) - low * t) for s in (2 * k / cols - 1 for k in range(cols + 1))])
    for j in range(rows):
        for k in range(cols):
            b.quad(gold if j == rows - 1 else cloth, [grid[j + 1][k], grid[j + 1][k + 1], grid[j][k + 1], grid[j][k]])
    n, rings = 20, []                                                   # the tunic: a bell with a belt
    for t, r in ((0.0, 0.13), (0.05, 0.20), (0.42, 0.17), (0.50, 0.17), (0.92, 0.30), (1.0, 0.315)):
        rings.append([(u + r * (1 + 0.07 * t * math.cos(8 * a)) * math.cos(a), v + 0.55 * r * (1 + 0.07 * t * math.cos(8 * a)) * math.sin(a), top + 0.05 - 0.98 * t) for a in (2 * math.pi * k / n for k in range(n))])
    for j, (p, q) in enumerate(zip(rings, rings[1:])):
        for k in range(n):
            b.quad(gold if j in (2, 4) else tunic, [q[k], q[(k + 1) % n], p[(k + 1) % n], p[k]])
    for s in (-1, 1):
        b.tube(tunic, (u + s * 0.13, v, top - 0.02), (u + s * 0.58, v, top - 0.07), 0.085, n=10, r2=0.135)
        b.tube(paper, (u + s * 0.58, v, top - 0.07), (u + s * 0.66, v, top - 0.08), 0.142, n=10, r2=0.148)
        b.tube(cloth, (u + s * 0.02, v - 0.10, top + 0.02), (u + s * 0.27, v + 0.02, top + 0.02), 0.045, n=8, r2=0.06)      # the edge of the cape over the shoulders
    star(b, gold, u, top - 0.02, 0.075, v - 0.165, v - 0.13)
    face = top + 0.25
    plate(b, paper, [(u + 0.135 * math.cos(a), face + (0.17 if math.sin(a) < 0 else 0.13) * math.sin(a)) for a in (2 * math.pi * k / 18 for k in range(18))], v - 0.10, v - 0.06)
    for s in (-1, 1):
        plate(b, dark, [(u + s * 0.055 + 0.034 * math.cos(a), face + 0.01 + 0.022 * math.sin(a)) for a in (2 * math.pi * k / 10 for k in range(10))], v - 0.106, v - 0.099)
    plate(b, tunic, [(u + 0.05 * x, face - 0.085 + y) for x, y in ((-1, 0.015), (-0.5, -0.008), (0.5, -0.008), (1, 0.015), (0.5, -0.03), (-0.5, -0.03))], v - 0.106, v - 0.099)
    crown = [(u - 0.15, face + 0.08), (u + 0.15, face + 0.08), (u + 0.18, face + 0.29), (u + 0.09, face + 0.18), (u, face + 0.33), (u - 0.09, face + 0.18), (u - 0.18, face + 0.29)]
    plate(b, gold, crown, v - 0.125, v - 0.095)


def rail_cloth(b, cloth, gold, chalk, u, half, out, mid, z, wide=0.62, drop=0.50):
    """A length of cloth over the rail of a round balcony (round_balcony: `half`, `out`, its middle `mid`, the top of its rail z): two stars are sewn on, a third is only drawn in chalk."""
    def at(x):
        return -out * math.sqrt(max(0.0, 1 - ((x - mid) / half) ** 2)) - 0.05
    n = 10
    xs = [u - wide / 2 + wide * k / n for k in range(n + 1)]
    for k, (a, c) in enumerate(zip(xs, xs[1:])):
        fa, fc = (0.012 * (i % 2) for i in (k, k + 1))
        b.quad(cloth, [(a, at(a) - fa, z - drop + 0.10 * a), (c, at(c) - fc, z - drop + 0.10 * c), (c, at(c), z + 0.05), (a, at(a), z + 0.05)])
        b.quad(cloth, [(a, at(a), z + 0.05), (c, at(c), z + 0.05), (c, at(c) + 0.13, z + 0.05), (a, at(a) + 0.13, z + 0.05)])
    for x, y in ((u - 0.17, z - 0.14), (u + 0.03, z - 0.29)):
        star(b, gold, x, y, 0.085, at(x) - 0.045, at(x) - 0.018)
    x, y = u + 0.20, z - 0.13
    ring = [(x + q * math.sin(math.pi * k / 5), y + q * math.cos(math.pi * k / 5)) for k, q in ((k, 0.085 if k % 2 == 0 else 0.037) for k in range(10))]
    for p, q in zip(ring, ring[1:] + ring[:1]):
        b.tube(chalk, (p[0], at(x) - 0.03, p[1]), (q[0], at(x) - 0.03, q[1]), 0.007, n=4)


def robe(b, cloth, band, sash, u, v, z, long=1.36, sleeves=(-1, 1)):
    """A festival robe on a pole through its sleeves: the body in folds, the crossed collar, deep sleeves that hang free under the arm, a sash with a knot and a loose end.
    `z`: the pole; `sleeves`: the sides that have theirs sewn on already."""
    body, arm, hang = 0.20, 0.43, 0.74
    for k in range(8):
        a, c = -body + 2 * body * k / 8, -body + 2 * body * (k + 1) / 8
        va, vc = (0.022 * math.cos(math.pi * i) for i in (k, k + 1))
        for mat, lift, z0, z1 in ((cloth, 0.0, z - long, z + 0.02), (band, 0.008, z - long, z - long + 0.10)):
            b.quad(mat, [(u + a * 1.12, v + va - lift, z0), (u + c * 1.12, v + vc - lift, z0), (u + c, v + vc * 0.3 - lift, z1), (u + a, v + va * 0.3 - lift, z1)])
    for s in (-1, 1):
        if s in sleeves:                                                    # its lower corners round, held to the body at the shoulder only
            shape = [(body - 0.01, 0.02), (arm, 0.0), (arm + 0.01, -hang + 0.10), (arm - 0.04, -hang + 0.02), (body + 0.10, -hang), (body + 0.05, -hang + 0.06), (body + 0.035, -0.26), (body - 0.01, -0.24)]
            for mat, pts, lift in ((cloth, shape, 0.03), (band, [(arm - 0.045, 0.0), (arm + 0.002, 0.0), (arm + 0.012, -hang + 0.10), (arm - 0.035, -hang + 0.07)], 0.036)):
                q = [(u + s * x, v - lift, z + y) for x, y in pts]
                b.quad(mat, q if s < 0 else q[::-1])
        pts = [(u + s * 0.12, v - 0.035, z + 0.03), (u + s * 0.05, v - 0.035, z + 0.03), (u - s * 0.05, v - 0.04, z - 0.56), (u + s * 0.03, v - 0.04, z - 0.56)]
        b.quad(band, pts if s < 0 else pts[::-1])
    b.box(sash, u - body - 0.02, u + body + 0.02, v - 0.06, v + 0.045, z - 0.68, z - 0.53)
    b.cube(sash, Matrix.Translation((u + 0.07, v - 0.085, z - 0.61)) @ Matrix.Rotation(0.5, 4, "Y"), (0.10, 0.05, 0.12))
    for x, low, lean in ((0.05, 1.10, -0.03), (0.10, 0.92, 0.06)):
        b.quad(sash, [(u + x + lean - 0.04, v - 0.085, z - low), (u + x + lean + 0.045, v - 0.085, z - low - 0.03), (u + x + 0.03, v - 0.08, z - 0.60), (u + x - 0.03, v - 0.08, z - 0.60)])


def awning(h, face, u0, u1, high, low, out, mats):
    """An awning of cloth over a door, stitched of strips in the colours `mats` in turn, on an iron frame: it sags a little and ends in scallops."""
    b, M, n, rows = h.on(face), h.M, 2 * round((u1 - u0) / 0.42) + 1, 5
    def at(x, t):
        return (x, -0.02 - out * t, high + (low - high) * t - 0.05 * math.sin(math.pi * t))
    for k in range(n):
        a, c, mat = u0 + (u1 - u0) * k / n, u0 + (u1 - u0) * (k + 1) / n, mats[k % len(mats)]
        for j in range(rows):
            b.quad(mat, [at(a, (j + 1) / rows), at(c, (j + 1) / rows), at(c, j / rows), at(a, j / rows)])
        r = (c - a) / 2
        b.quad(mat, [(a, -0.03 - out, low)] + [(a + r - r * math.cos(t), -0.03 - out, low - 0.12 - 0.09 * math.sin(t)) for t in (math.pi * i / 6 for i in range(7))] + [(c, -0.03 - out, low)])
    for x in (u0 + 0.02, u1 - 0.02):
        b.tube(M["iron"], (x, -0.02 - out, low - 0.02), (x, 0.0, low - 0.30), 0.014, n=6)
        b.tube(M["iron"], (x, -0.02 - out, low - 0.02), (x, 0.0, high - 0.03), 0.014, n=6)
    b.tube(M["iron"], (u0, -0.02 - out, low - 0.02), (u1, -0.02 - out, low - 0.02), 0.016, n=6)


def globe(h, face, u, z):
    """A round lamp that hangs from a bent iron arm."""
    b, M = h.on(face), h.M
    M["lamp"] = h.material("lamp_glass", kit.LAMP_GLASS)
    arc = [(u, -0.34 * math.sin(t), z + 0.30 + 0.16 * math.sin(2 * t) + 0.02 * t) for t in (math.pi / 2 * k / 8 for k in range(9))]
    for p, q in zip(arc, arc[1:]):
        b.tube(M["iron"], p, q, 0.014, n=5)
    b.tube(M["iron"], (u, -0.34, z + 0.33), (u, -0.34, z + 0.10), 0.010, n=5)
    b.tube(M["iron"], (u, -0.34, z + 0.09), (u, -0.34, z + 0.15), 0.075, n=10, r2=0.03)
    b.sphere(M["lamp"], (u, -0.34, z), 0.115, subdiv=2)


def round_balcony(h, face, u, z, half, out, rail=0.62):
    """A stage front: a floor that swells out of the wall in half an ellipse, with a low rail of close bars."""
    b, M, n = h.on(face), h.M, 14
    line = [(u - half * math.cos(math.pi * k / n), -out * math.sin(math.pi * k / n)) for k in range(n + 1)]
    wall = [(u + half, 0.05), (u - half, 0.05)]
    prism(b, M["timber"], line + wall, z - 0.16, z - 0.05)
    prism(b, M["trim"], [(u + (x - u) * 1.03, y * 1.03) for x, y in line] + wall, z - 0.06, z)
    for (ua, va), (uc, vc) in zip(line, line[1:]):
        for zz, r in ((z + rail, 0.06), (z + 0.09, 0.04)):
            beam(b, M["trim"], (ua, va, zz), (uc, vc, zz), r, r)
        for f in (0.0, 0.5):
            p, q = ua + (uc - ua) * f, va + (vc - va) * f
            b.box(M["trim"], p - 0.012, p + 0.012, q - 0.012, q + 0.012, z, z + rail)


def leaves(h, o, mats, light=0.34):
    """A door of two leaves, each of its own colour (`mats`), a row of panes over them, the frame of stone and one broad step."""
    b, M, v, top = h.on(o.face, o.out), h.M, o.depth - 0.10, o.z + o.h - light
    fanlight(h, o, light, 4)
    for s, mat in zip((-1, 1), mats):
        a, c = sorted((o.u + s * 0.006, o.u + s * o.w / 2))
        b.box(mat, a, c, v, v + 0.06, o.z, top)
        for z0, z1 in ((o.z + 0.16, o.z + 0.78), (o.z + 0.92, top - 0.14)):
            b.box(mat, a + 0.10, c - 0.10, v - 0.03, v, z0, z1)
        b.tube(M["iron"], (o.u + s * 0.075, v - 0.05, o.z + 0.98), (o.u + s * 0.075, v - 0.05, o.z + 1.20), 0.016, n=6)
    frame(h, o, "stone", 0.17, 0.04)
    b.box(M["step"], o.u - o.w / 2 - 0.35, o.u + o.w / 2 + 0.35, -0.42, o.depth, -0.2, o.z + 0.01)


def entry(h, o, light=0.32):
    """A door and its one broad step."""
    fanlight(h, o, light)
    door(h, o._replace(h=o.h - light), surround=None)
    frame(h, o, "stone", 0.16, 0.04)
    h.on(o.face, o.out).box(h.M["step"], o.u - o.w / 2 - 0.3, o.u + o.w / 2 + 0.3, -0.34, 0.03, -0.2, o.z + 0.01)


def apron(b, cloth, band, u, z):
    """An apron on its hook by the door: the loop, the bib, the skirt in folds with a pocket. The cook is just inside."""
    for s in (-1, 1):
        b.tube(band, (u + s * 0.10, -0.03, z - 0.14), (u, -0.05, z), 0.010, n=5)
    b.sphere(band, (u, -0.05, z + 0.01), 0.022)
    b.quad(cloth, [(u - 0.15, -0.03, z - 0.40), (u + 0.15, -0.03, z - 0.40), (u + 0.11, -0.03, z - 0.13), (u - 0.11, -0.03, z - 0.13)])
    n = 8
    for k in range(n):
        x, y = k / n - 0.5, (k + 1) / n - 0.5
        vx, vy = (-0.035 - 0.022 * (i % 2) for i in (k, k + 1))
        b.quad(cloth, [(u + 0.44 * x, vx - 0.01, z - 0.98), (u + 0.44 * y, vy - 0.01, z - 0.98), (u + 0.32 * y, vy, z - 0.40), (u + 0.32 * x, vx, z - 0.40)])
    b.box(band, u - 0.165, u + 0.165, -0.065, -0.02, z - 0.425, z - 0.385)
    b.box(band, u - 0.09, u + 0.09, -0.074, -0.066, z - 0.70, z - 0.54)


def grain(b, rng, dark, pale, u0, u1, v, z0, z1, every=0.026):
    """The grain of upright boards, painted on a face at v: thin streaks of unequal length, a step darker or lighter than the wood. For a door in the role of petals, which has no pattern."""
    n = max(2, round((u1 - u0) / every))
    for k in range(n):
        x, wide = u0 + (u1 - u0) * (k + rng.uniform(0.25, 0.75)) / n, rng.uniform(0.003, 0.007)
        a = z0 + (z1 - z0) * rng.uniform(0.0, 0.35)
        c = a + (z1 - a) * rng.uniform(0.45, 1.0)
        b.quad(pale if k % 3 == 1 else dark, [(x - wide, v - 0.002, a), (x + wide, v - 0.002, a), (x + wide * 0.5, v - 0.002, c), (x - wide * 0.5, v - 0.002, c)])


def red_door(h, o):
    """The shared leaf (parts.leaf) in the strong red: its sunk panels a step darker, a line of shade under each rail, the grain of the wood over all of it."""
    leaf(h, o)
    b, v = h.on(o.face, o.out), o.depth - 0.10
    sunk, dark, pale = (colour(h, "door_" + name, tuple(c * f for c in OXBLOOD)) for name, f in (("sunk", 0.86), ("dark", 0.74), ("pale", 1.12)))
    a, c, top, s = o.u - o.w / 2, o.u + o.w / 2, o.z + o.h - 0.32, 0.12              # the numbers of parts.leaf
    m0, m1 = o.z + 0.78, o.z + 0.95
    for u0, u1, z0, z1 in ((a + s, o.u - 0.045, m1, top - 0.13), (o.u + 0.045, c - s, m1, top - 0.13), (a + s, c - s, o.z + 0.2, m0)):
        b.box(sunk, u0, u1, v + 0.027, v + 0.031, z0, z1)
        b.box(dark, u0, u1, v + 0.024, v + 0.031, z1 - 0.022, z1)
        b.box(dark, u0, u0 + 0.012, v + 0.024, v + 0.031, z0, z1)
        if z0 > m0:
            grain(b, h.rng, dark, pale, u0 + 0.02, u1 - 0.01, v + 0.027, z0, z1 - 0.03)
    for u0, u1, w, z0, z1 in ((a + s + 0.08, c - s - 0.08, v + 0.012, o.z + 0.28, m0 - 0.08), (a + 0.01, a + s - 0.01, v, o.z, top), (c - s + 0.01, c - 0.09, v, o.z, top)):
        grain(b, h.rng, dark, pale, u0, u1, w, z0, z1)


def child_door(h, o):
    """A door for somebody small: one leaf of three boards under a round head, a knob at her height and a gold star."""
    b, M, v, half = h.on(o.face), h.M, o.depth - 0.08, o.w / 2
    b.quad(M["small"], [(u, v, z) for u, z in kit.arch_points(o.u, o.spring, half)])
    for k in range(3):
        a = o.u - half + k * o.w / 3
        b.box(M["small"], a + 0.006, a + o.w / 3 - 0.006, v - 0.012 - 0.006 * (k % 2), v + 0.05, o.z, o.spring)
    for z in (o.z + 0.16, o.spring - 0.06):
        b.box(M["small"], o.u - half, o.u + half, v - 0.045, v, z, z + 0.09)
    b.sphere(M["iron"], (o.u + half - 0.10, v - 0.06, o.z + 0.52), 0.032)
    star(b, colour(h, "gold", GOLD), o.u, o.spring + 0.13, 0.115, v - 0.03, v - 0.002)
    frame(h, o, "stone")
    b.box(M["step"], o.u - half - 0.1, o.u + half + 0.1, -0.30, o.depth, -0.2, o.z + 0.01)


def dumplings(b, tray, dough, u, v, z, r, rings):
    """A round tray of cane with dumplings in `rings` ((how many, how far out), ...)."""
    b.tube(tray, (u, v, z), (u, v, z + 0.035), r, n=18, r2=r * 1.05)
    for count, out in rings:
        for k in range(count):
            a = 2 * math.pi * k / count + out * 5.0
            p, q = u + out * math.cos(a), v + out * math.sin(a)
            for z0, z1, r0, r1 in ((0.030, 0.050, 0.050, 0.064), (0.050, 0.080, 0.064, 0.058), (0.080, 0.100, 0.058, 0.036), (0.100, 0.108, 0.036, 0.014)):
                b.tube(dough, (p, q, z + z0), (p, q, z + z1), r0, n=12, r2=r1)
            b.sphere(dough, (p, q, z + 0.110), 0.014)


# ---------------------------------------------------------------------------------------------------- the three houses
def tobi(h):
    M, mid = h.M, 0.30                                                  # the axis of the stage
    M["door"], M["small"] = colour(h, "door_red", OXBLOOD), h.material("door_small", LEAF)       # the red one keeps its strong colour (role of petals), the child's is of the joinery
    entrance = Opening("front", "door", 0.30, 0.14, 1.0, 2.2, depth=0.30)
    small = Opening("front", "door", -1.22, 0.10, 0.62, 1.22, arch=True, depth=0.24)
    stage = Opening("front", "stage", mid, 2.95, 2.3, 2.45, arch=True, depth=1.1)
    attic = Opening("front", "window", 0.0, 6.35, 0.5, 0.75, arch=True, depth=0.24)
    sides = [Opening("end1", "window", 0.7, 3.3, 0.9, 1.5, depth=0.28), Opening("end1", "window", -1.2, 1.2, 0.6, 0.75, depth=0.28), Opening("end0", "window", 0.9, 4.0, 0.7, 1.0, depth=0.28),
             Opening("back", "window", 0.0, 3.6, 0.85, 1.3, depth=0.28)]
    gabled(h, (h.u0, h.u1, 0.0, h.d), h.eave, h.pitch, h.over, False, [entrance, small, stage, attic] + sides)
    b = h.on("front")
    # the stage: an arch, the lit doorway behind, the curtain tied back, the costume on its stand
    frame(h, stage, "stone")
    french(h, mid, stage.z, 1.2, 2.1, stage.depth)
    b.box(M["boards"], stage.u - 1.13, stage.u + 1.13, 0.0, stage.depth, stage.z - 0.02, stage.z + 0.015)
    round_balcony(h, "front", mid, stage.z, 1.42, 0.72)
    for u in (mid - 1.15, mid + 1.15):
        knee(b, M, u, stage.z - 0.16, 0.42, 0.62, wide=0.12)
    r = stage.w / 2 - 0.03
    red, cream, gold = colour(h, "curtain", (0.72, 0.24, 0.22)), colour(h, "cream", CREAM), colour(h, "gold", GOLD)
    for s in (-1, 1):
        curtain(b, (red, cream), mid + s * r, s, 0.74, 3.85, stage.z + 0.03, 0.22, lambda u: stage.spring + math.sqrt(max(0.0, r * r - (u - mid) ** 2)) - 0.02)
    cape = colour(h, "cape", BLUE)
    costume(b, M, cape, colour(h, "tunic", (0.86, 0.33, 0.26)), gold, cream, h.material("iron_eyes", (0.16, 0.15, 0.18)), mid, -0.20, stage.z, 4.66)
    rail_cloth(b, cape, gold, cream, mid - 0.78, 1.42, 0.72, mid, stage.z + 0.62)
    # the two doors
    red_door(h, entrance)
    lamp(h, "front", 1.80, 1.98)
    child_door(h, small)
    boot = h.material("bench_boot", (0.36, 0.24, 0.18))                     # a small pair of boots, left where they were pulled off
    for u, v, turn in ((-0.62, -0.20, 0.2), (-0.46, -0.30, -0.5)):
        at = Matrix.Translation((u, v, 0.03)) @ Matrix.Rotation(turn, 4, "Z")
        b.cube(boot, at @ Matrix.Translation((0, 0, 0.035)), (0.085, 0.20, 0.07))
        b.cube(boot, at @ Matrix.Translation((0, 0.05, 0.13)), (0.085, 0.10, 0.17))
    window(h, attic, panes=(2, 2), surround=None)
    for o in sides:
        window(h, o, panes=(2, 3) if o.h > 1 else (2, 2), shutters="open" if o.h > 1.2 else None, surround="round")
    chimney(h, h.chimney["u"], h.chimney["v"], h.chimney["side"], h.chimney["top"], cap="pots")
    foot(h, "front", h.u0, h.u1, [(small.u - 0.55, small.u + 0.55), (entrance.u - 0.68, entrance.u + 0.68)])
    foot(h, "end0", -h.d / 2, h.d / 2)
    flags(h, h.u0, h.u1, 1.2)


def hamo(h):
    M, axis = h.M, -1.0                                                 # the ridge, the pair of windows and the door of two leaves
    entrance = Opening("front", "door", axis, 0.14, 1.5, 2.2, depth=0.34)
    pair = [Opening("front", "robe", axis + s * 0.55, 3.28, 0.9, 1.95, arch=True, depth=0.42) for s in (-1, 1)]
    low = Opening("front", "window", 1.85, 1.12, 1.0, 1.2, depth=0.28)
    sides = [Opening("end1", "window", -0.6, 1.0, 0.85, 1.25, depth=0.28), Opening("end0", "window", 0.4, 2.95, 0.85, 1.35, depth=0.28), Opening("end0", "window", 1.3, 1.1, 0.6, 0.75, depth=0.28)]
    over_sea = Opening("back", "french", -axis, 2.72, 1.0, 1.95, depth=0.25)
    top = catslide(h, axis, h.eave + h.over * math.tan(math.radians(h.pitch)), h.pitch, h.over, [entrance, low, over_sea] + pair + sides)
    b = h.on("front")
    # the pair of windows: one sill, a slim post between them, a robe in each
    for o in pair:
        frame(h, o, "stone")
        french(h, o.u, o.z, o.w - 0.02, o.h - 0.01, o.depth, grid=(2, 3))
    b.box(M["stone"], axis - 1.32, axis + 1.32, -0.16, 0.42, 3.18, 3.28)
    M["door"] = h.material("door_green", LEAF)
    robes = ((colour(h, "indigo", INDIGO), colour(h, "cream", CREAM), colour(h, "coral", CORAL)), (colour(h, "coral", CORAL), colour(h, "cream", CREAM), colour(h, "gold", GOLD)))
    for o, mats, long, sleeves in zip(pair, robes, (1.42, 1.02), ((-1, 1), (-1,))):      # the coral one is short, and its right sleeve is not sewn on yet
        b.tube(M["timber"], (o.u - 0.45, 0.10, 4.90), (o.u + 0.45, 0.10, 4.90), 0.02, n=6)
        robe(b, *mats, o.u, 0.10, 4.88, long, sleeves)
    u, coral, cream = pair[1].u + 0.13, robes[1][0], robes[1][1]             # that sleeve waits over the sill, its cuff down
    folds = [(u - 0.15 + 0.05 * k, 0.012 * (k % 2), 3.05 + 0.022 * k) for k in range(7)]       # it bends over the edge in soft folds, its lower edge aslant
    for (x0, f0, z0), (x1, f1, z1) in zip(folds, folds[1:]):
        line = [((x, 0.20, 3.30), (x, -0.13, 3.30), (x, -0.172 - f / 2, 3.28), (x, -0.176 - f, z + 0.06), (x + 0.012, -0.178 - f, z)) for x, f, z in ((x0, f0, z0), (x1, f1, z1))]
        for m, (p, q) in enumerate(zip(line[0], line[0][1:])):
            b.quad(cream if m == 3 else coral, [line[0][m + 1], line[1][m + 1], line[1][m], line[0][m]])
    # the door of two leaves under its own awning
    leaves(h, entrance, (M["door"], h.material("door_blue", LEAF_BLUE)))
    awning(h, "front", axis - 1.02, axis + 1.02, 3.02, 2.66, 0.85, (cream, colour(h, "awning", (0.24, 0.55, 0.50))))
    globe(h, "front", 0.40, 2.02)
    # the double seat under the vine
    window(h, low, shutters="open", panes=(2, 3), surround="round")
    pergola(h, (1.0, 3.15, -1.35, 0.0), 2.42)
    for u, size in ((1.72, 0.58), (2.72, 0.66)):
        h.on("house").plant("curtain", u, -1.35, 2.66, size)
    b.box(M["wash"], 1.05, 2.75, -0.42, 0.0, -0.2, 0.40)
    for u in (1.0, 1.92):
        b.box(M["stone"], u, u + 0.88, -0.46, 0.0, 0.40, 0.48)
    # the end toward the open sea: a climber on its wires between the windows
    s = h.on("end0")
    for z in (0.75, 1.45, 2.15):
        s.tube(M["iron"], (-1.35, -0.05, z), (0.85, -0.05, z), 0.008, n=4)
    for u in (-1.35, -0.25, 0.85):
        s.tube(M["iron"], (u, -0.05, 0.3), (u, -0.05, 2.55), 0.008, n=4)
    s.plant("ivy", -0.25, 0.0, -0.2, 1.02)
    # the sides and the glazed gallery over the north sea
    for o in sides:
        window(h, o, panes=(2, 3) if o.h > 1 else (2, 2), shutters="open" if o.h > 1.1 else None, surround="round")
    window(h, over_sea, panes=(2, 4), sill=False, surround=None)
    green, M["trim"] = M["trim"], M["frame"]
    gallery(h, "back", -axis - 1.35, -axis + 1.35, 2.7, 4.72, 0.95, 3, True)
    M["trim"] = green
    small_roof(h, "back", -axis - 1.35, -axis + 1.35, 4.74, 5.32, 1.2)
    for u in (-axis - 1.23, -axis + 1.23):
        knee(h.on("back"), M, u, 2.5, 0.9, 1.0)
    chimney(h, -2.1, 3.2, 0.55, top + 0.45, foot=4.0, cap="pots")
    foot(h, "front", h.u0, h.u1, [(entrance.u - 0.95, entrance.u + 0.95), (1.02, 2.78)])
    flags(h, h.u0, h.u1, 1.6)


def shira(h):
    M = h.M
    M["door"] = h.material("door_leaf", LEAF)
    entrance = Opening("front", "door", 0.85, 0.14, 1.0, 2.2, depth=0.30)
    low = Opening("front", "window", -1.55, 1.12, 1.0, 1.25, depth=0.28)
    tall, little = Opening("front", "window", -1.55, 3.35, 0.95, 1.5, depth=0.28), Opening("front", "window", 1.45, 3.75, 0.65, 0.85, depth=0.28)
    east = Opening("end1", "window", -0.1, 4.55, 0.8, 1.45, arch=True, depth=0.28)
    west = [Opening("end0", "window", -0.6, 3.35, 0.9, 1.45, depth=0.28), Opening("end0", "window", -0.9, 1.1, 0.7, 0.9, depth=0.28)]
    over_sea = Opening("back", "french", 0.6, 2.75, 1.1, 2.0, depth=0.25)
    gabled(h, (h.u0, h.u1, 0.0, h.d), h.eave, h.pitch, h.over, True, [entrance, low, tall, little, east, over_sea] + west)
    b = h.on("front")
    # the kitchen: a low house of its own at the end of the large one, open over a counter; its chimney stands at the end toward the way
    w0, w1, f, k = h.u1 - 0.05, 5.15, 0.55, 4.0
    hatch = Opening("front", "hatch", 4.02, 0.92, 1.7, 1.32, depth=1.0, out=-f)
    gabled(h, (w0, w1, f, k), 2.42, 36.0, 0.38, True, [hatch], verge=0.24, ends=(False, True))
    e = h.on("end1", w1 - h.u1)
    e.box(M["wash"], -0.95, 0.45, -0.42, 0.1, h.foot - 0.6, 2.3)
    plate(e, M["wash"], [(-0.95, 2.3), (0.45, 2.3), (0.08, 3.3), (-0.58, 3.3)], -0.42, 0.1)
    e.box(M["wash"], -0.58, 0.08, -0.42, 0.20, 3.2, 5.5)
    e.box(M["ridge"], -0.66, 0.16, -0.50, 0.28, 5.5, 5.6)
    for u in (-0.42, -0.08):
        e.tube(M["pot"], (u, -0.11, 5.6), (u, -0.11, 6.0), 0.12, n=9, r2=0.09)
    c = h.on("front", -f)
    a0, a1, z = hatch.u - hatch.w / 2, hatch.u + hatch.w / 2, hatch.z
    lit(h)
    lit_panes(c, M, hatch.u, z + 0.12, hatch.w - 0.02, hatch.h - 0.14, 0.96, (4, 2))
    c.box(M["lit"], a0 - 0.01, a0 + 0.012, 0.36, 0.95, z + 0.12, z + hatch.h - 0.06)     # and the side that is seen from the way
    c.box(M["timber"], a0 + 0.012, a0 + 0.17, 0.30, 0.95, z + 0.98, z + 1.02)
    for v, r in ((0.42, 0.07), (0.60, 0.08), (0.80, 0.07)):
        c.tube(M["trim"], (a0 + 0.095, v, z + 1.02), (a0 + 0.095, v, z + 1.10), r * 0.5, n=10, r2=r)
    c.box(M["boards"], a0, a1, -0.56, 0.42, z - 0.07, z)                     # the counter, a flap let down in the morning
    for u in (a0 + 0.15, a1 - 0.15):
        beam(c, M["trim"], (u, 0.0, z - 0.52), (u, -0.46, z - 0.09), 0.06, 0.06)
    frame(h, hatch, "trim", 0.10, 0.03)
    c.box(M["tone"], a0, a1, 0.42, 1.0, z - 0.05, z + 0.12)                 # the stove, with the tower of steamers on it
    cane, lid, dough = colour(h, "cane", (0.90, 0.68, 0.38)), colour(h, "lid", (0.64, 0.42, 0.20)), colour(h, "dough", (0.95, 0.87, 0.72))
    for u, r, n in ((a0 + 0.53, 0.32, 4), (a1 - 0.36, 0.25, 2)):
        for j in range(n):
            y = z + 0.12 + 0.17 * j
            c.tube(cane, (u, 0.70, y), (u, 0.70, y + 0.14), r, n=16)
            c.tube(lid, (u, 0.70, y + 0.135), (u, 0.70, y + 0.17), r + 0.015, n=16)
        c.tube(cane, (u, 0.70, z + 0.12 + 0.17 * n), (u, 0.70, z + 0.21 + 0.17 * n), r, n=16, r2=r * 0.4)
        c.sphere(lid, (u, 0.70, z + 0.23 + 0.17 * n), 0.04)
    dumplings(c, cane, dough, a0 + 0.36, -0.22, z, 0.30, ((9, 0.21), (4, 0.09)))
    dumplings(c, cane, dough, a0 + 1.02, -0.16, z, 0.27, ((5, 0.19),))
    for u, v in ((a1 - 0.30, -0.36), (a1 - 0.14, -0.20), (a1 - 0.33, -0.13)):   # the rounds of dough, not yet filled, and the rolling pin
        c.tube(dough, (u, v, z), (u, v, z + 0.012), 0.075, n=12)
    c.tube(lid, (a1 - 0.45, 0.10, z + 0.03), (a1 - 0.08, 0.02, z + 0.03), 0.028, n=8)
    logs = h.material("trunk_logs", (0.62, 0.48, 0.34))                     # the wood of the stove, stacked beside the chimney
    for j in range(19):                                                     # from the ground, which falls away toward the sea
        for i in range(5 - j % 2):
            u, y = -1.68 + 0.155 * (i + 0.5 * (j % 2)), -2.15 + 0.15 * j
            e.tube(logs, (u, -0.34 - 0.02 * ((i * 3 + j) % 3), y), (u, 0.0, y), 0.074, n=8)
    # one low roof over the door, on to the kitchen
    entry(h, entrance)
    small_roof(h, "front", -0.05, h.u1 - 0.1, 2.52, 3.02, 0.78, verge=0.08)
    for u in (0.06, 1.66):
        knee(b, M, u, 2.58, 0.66, 0.6, wide=0.09)
    lamp(h, "front", 1.98, 1.96)
    apron(b, colour(h, "apron", CORAL), colour(h, "cream", CREAM), 2.56, 1.66)
    # the calm side
    window(h, low, shutters="open", surround="round")
    window(h, tall, shutters="open", surround="round")
    window(h, little, panes=(2, 2), surround="round")
    window(h, east, panes=(2, 3), surround="stone")
    for o in west:
        window(h, o, panes=(2, 3) if o.h > 1 else (2, 2), shutters="open" if o.h > 1.1 else None, surround="round")
    window(h, over_sea, panes=(2, 4), sill=False, surround="round")
    h.on("end0").plant("ivy", 1.35, -0.1, -1.6, 1.35)
    timber, M["timber"] = M["timber"], M["trim"]
    balcony(h, "back", -0.7, 1.9, 2.75, 0.95, "timber")
    M["timber"] = timber
    bench(h, "front", -1.55, 1.6, kind="wash")
    foot(h, "front", h.u0, h.u1, [(-2.38, -0.72), (entrance.u - 0.68, entrance.u + 0.68)])
    foot(h, "front", w0 + 0.1, w1, base=-f)
    foot(h, "end1", -1.8, -0.95, base=w1 - h.u1)
    flags(h, h.u0, h.u1, 0.9)


def build_house(tag, row):
    wash, trim = LOOK[tag]
    h = House(tag, row, wash, trim, tile=TILE, seed=len(tag))
    h.M["glass"], h.M["round"], h.M["frame"] = h.material("paint_pane", PANE), h.material("casing_round", kit.lighter(wash)), h.material("casing_white", (0.95, 0.95, 0.93))
    dict(tobi=tobi, hamo=hamo, shira=shira)[tag](h)
    h.finish()
    clear(h)
