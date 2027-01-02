"""Who works behind the five open arches of the quay (docs/DESIGN.md 6.5; spec.TRADES): the leaves of their doors and what stands in the rooms, by moment (world.Shared.by_moment).

Before the storm one leaf of each is folded back and the other stands ajar; in the storm both are shut, barred and banked with sand, so the night does not draw the rooms. Only what shines
is made twice: lit for the evening, dark for noon and the festival night. The walls are art (art/harbour/trades.py). Each shop has one large thing in the middle of its arch that names the trade from across the quay, a few on the back wall, and the
floor between them free. The trades are of people the town has: the boats of the four fishermen, Iwa's chairs, the lanterns of the committee of the fair.
Nothing here is solid: the solid of the house is closed from wall to wall, and what stands in the arch is where a body stops.
"""
import math

import numpy as np

from .. import furniture as F, lots, spec
from . import boats, goods as G
from .blocks import tone

OAK = F.Wood((0.50, 0.35, 0.23), (0.63, 0.46, 0.30), 'wood_in')
RAW = F.Wood((0.70, 0.54, 0.35), (0.80, 0.64, 0.43), 'wood_in')
CREAM, RED, GOLD, BLUE, TEAL = G.CREAM, G.RED, G.GOLD, G.BLUE, (0.20, 0.44, 0.42)
LEAVES = dict(boats=(0.24, 0.36, 0.48), joiner=(0.30, 0.46, 0.58), cafe=(0.18, 0.40, 0.33), lanterns=(0.24, 0.40, 0.58), chandler=(0.18, 0.48, 0.48))
OPEN = (100.0, 62.0)                      # degrees: the leaf folded back against the wall of the room, and the one ajar
PLANK, THICK = 0.175, 0.045               # UNITS: metres: the boards of a leaf


def shop_frame(mesh, tag):
    """The frame of a house of the quay row: u along its front from the middle, v into it, w over the quay."""
    x0, x1 = next((r[0], r[1]) for r in lots.QUAY_ROW if r[5].get('tag') == tag)
    t, _n, c = lots.quay_frame(0.5 * (x0 + x1))
    return G.At(mesh, (c[0], c[1], spec.QUAY_Z), math.atan2(t[1], t[0]))


def shop_lamps():
    """The lamps of the five as the town file has them: (x, y, z, range, strength, flicker, the states each is dark in)."""
    out = []
    for tag, shop in spec.TRADES.items():
        (u, v, drop, reach, strength), high = shop['lamp'], shop['room'][4]
        out.append((*shop_frame(None, tag).pt(u, v, high - drop - 0.10), reach, strength, 0.02, ('storm', 'festival', 'noon')))
    return out


def shop_daylight():
    """The day that comes in at the five arches, as spec.DAYLIGHT has the rooms': (x, y, z, range, strength), a little inside each arch."""
    return [(*shop_frame(None, tag).pt(shop['arch'][0], shop['room'][2] + 0.9, 1.9), 13.0, 8.5) for tag, shop in spec.TRADES.items()]


# ---------------------------------------------------------------------------------------------------- the leaves
def arch_leaf(at, r, spring, side, degrees, colour, rng):
    """One leaf of an arched door, hung at `side` of the arch whose springing is the origin's height 0 + `spring`, swung `degrees` into the room: boards, two rails, iron straps."""
    hinge = at.sub(side * (r - 0.012), 0.0, 0.0, -side * math.radians(degrees))
    n = math.ceil((r - 0.02) / PLANK)
    edge = np.linspace(0.0, r - 0.02, n + 1)
    head = spring + np.sqrt(np.maximum(r * r - (r - edge) ** 2, 0.0)) * 0.985
    for k in range(n):
        a, b = edge[k] + 0.003, edge[k + 1] - 0.003
        col, out = tone(colour, (0.94, 1.05)[rng.integers(2)]), 0.004 * (k % 2)
        p = [(-side * u, v, w) for v in (out, out + THICK) for u, w in ((a, 0.03), (b, 0.03), (b, head[k + 1]), (a, head[k]))]
        for f in ((0, 1, 2, 3), (5, 4, 7, 6), (1, 5, 6, 2), (4, 0, 3, 7), (3, 2, 6, 7)):
            hinge.quad('trim', *((p[i] for i in f) if side < 0 else (p[i] for i in f[::-1])), col)
    for w in (0.38, 0.62 * spring + 0.45):
        for v0, v1 in ((-0.022, 0.004), (THICK, THICK + 0.022)):
            hinge.box('trim', *sorted((-side * 0.05, -side * (r - 0.07))), v0, v1, w, w + 0.13, tone(colour, 0.84))
        hinge.box('iron', *sorted((-side * 0.02, -side * 0.55)), -0.030, -0.022, w + 0.04, w + 0.09, F.IRON)


def shut(at, r, spring, colour, rng):
    """Both leaves shut against the storm, a bar across them and sand before the sill."""
    for side in (-1, 1):
        arch_leaf(at, r, spring, side, 0.0, tone(colour, 0.9), rng)
    at.box('wood', -r + 0.02, r - 0.02, -0.085, -0.03, 1.12, 1.29, tone(OAK.board, 0.85))
    for u in (-0.55 * r, 0.55 * r):
        at.box('iron', u - 0.03, u + 0.03, -0.095, -0.02, 1.07, 1.34, F.IRON)
    n = round(2 * r / 0.5)
    for row, count in enumerate((n, n - 1)):
        for k in range(count):
            u = (k - 0.5 * (count - 1)) * 0.5
            at.ball('cloth', u, -0.16, 0.06 + 0.13 * row, (0.27, 0.13, 0.085), tone(G.SACK, (0.72, 0.80)[(k + row) % 2]), n=10)


# ---------------------------------------------------------------------------------------------------- what every shop has of
def shop_lamp(looks, shop, colour):
    """The lamp of a shop on its cord (spec.TRADES lamp), in each of its looks."""
    u, v, drop, *_ = shop['lamp']
    for o, lit in looks:
        F.lamp(o.sub(u, v, shop['room'][4]), drop, colour, lit=lit)


def cup(at, colour, r=0.038):
    """A cup on its saucer."""
    at.lathe('trim', 0.0, 0.0, ((0.0, 0.004), (1.75 * r, 0.012), (1.8 * r, 0.016), (0.0, 0.010)), CREAM, n=12)
    at.lathe('trim', 0.0, 0.0, ((0.55 * r, 0.012), (0.95 * r, 0.035), (r, 0.075), (0.88 * r, 0.075), (0.85 * r, 0.060), (0.0, 0.060)), colour, n=12)


def jar(at, r, high, colour, lid=F.BRASS):
    """A jar or a tin with its lid."""
    at.lathe('trim', 0.0, 0.0, ((0.92 * r, 0.0), (r, 0.01), (r, 0.84 * high), (0.9 * r, 0.88 * high)), colour, n=14)
    at.lathe('iron', 0.0, 0.0, ((0.96 * r, 0.86 * high), (0.96 * r, 0.97 * high), (0.0, high)), lid, n=14)


def shavings(at, wide, deep, count, rng):
    """Curls of the plane on the floor: small open rings."""
    for _ in range(count):
        c = at.sub(rng.normal(0.0, 0.3 * wide), rng.normal(0.0, 0.3 * deep), 0.0, rng.uniform(0.0, 6.3))
        r = rng.uniform(0.018, 0.032)
        ring = [(0.0, r * math.cos(a), r + r * math.sin(a)) for a in np.linspace(-1.2, 3.6, 7)]
        col = tone((0.90, 0.74, 0.50), rng.uniform(0.9, 1.05))
        for p, q in zip(ring, ring[1:]):
            for s in (1, -1):
                a, b = (p, q) if s > 0 else (q, p)
                c.quad('wood_in', (-0.022, *a[1:]), (0.022, *a[1:]), (0.022, *b[1:]), (-0.022, *b[1:]), col)


def leaning(at, count, long, rng, lean=0.17, wood=RAW):
    """Boards that lean on the wall behind the origin."""
    for k in range(count):
        b = at.sub(0.17 * k + rng.uniform(-0.02, 0.02), -lean * long - 0.03 * (k % 2), 0.0, 0.0, -math.asin(lean))
        b.box(wood.role, -0.07, 0.07, -0.012, 0.012, 0.0, long * rng.uniform(0.88, 1.0), tone(wood.board, rng.choice((0.92, 1.0, 1.06))))


def trestle(at, wide, high, wood=OAK):
    """A trestle: a beam on four splayed legs."""
    at.box(wood.role, -0.5 * wide, 0.5 * wide, -0.045, 0.045, high - 0.09, high, wood.board)
    for s in (-1, 1):
        for d in (-1, 1):
            at.bar(wood.role, (s * (0.5 * wide - 0.08), d * 0.20, 0.0), (s * (0.5 * wide - 0.12), d * 0.02, high - 0.05), 0.026, wood.frame, n=5)
        at.bar(wood.role, (s * (0.5 * wide - 0.09), -0.14, 0.28 * high), (s * (0.5 * wide - 0.09), 0.14, 0.28 * high), 0.016, wood.frame, n=4)


def shop_counter(at, half, deep, high, colour):
    """The counter in an arch: a front of sunk panels under a thick board."""
    v = 0.5 * deep
    at.box('trim', -half, half, -v, v, 0.0, high - 0.05, colour)
    n = round(2 * half / 0.62)
    for k in range(n):
        a, b = -half + 2 * half * k / n + 0.06, -half + 2 * half * (k + 1) / n - 0.06
        at.box('trim', a, b, -v - 0.018, -v, 0.16, high - 0.17, tone(colour, 1.16))
    at.box('trim', -half - 0.01, half + 0.01, -v - 0.025, v, 0.0, 0.09, tone(colour, 0.7))
    at.box(OAK.role, -half - 0.02, half + 0.02, -v - 0.07, v + 0.05, high - 0.05, high, OAK.board)


# ---------------------------------------------------------------------------------------------------- the five
def cafe(at, shop, rng, looks):
    """Coffee over a counter in the arch: cups, a mill, a cake under nothing but her eyes; behind it a wall of cups."""
    (_u0, u1, _v0, v1, high), (_c, r, _s, _d) = shop['room'], shop['arch']
    c = at.sub(0.0, 0.33, 0.0)
    shop_counter(c, r - 0.03, 0.40, 1.0, TEAL)
    F.kettle(c.sub(-0.92, 0.04, 1.0, 0.4), (0.70, 0.30, 0.22), 0.12)
    for k, col in enumerate((CREAM, BLUE, CREAM)):
        cup(c.sub(-0.52 + 0.17 * k, -0.07 + 0.03 * (k % 2), 1.0), col)
    mill = c.sub(0.18, 0.05, 1.0)                                                                 # the coffee mill: a box with a drawer, a bowl, a crank
    mill.box(OAK.role, -0.08, 0.08, -0.08, 0.08, 0.0, 0.15, OAK.frame)
    mill.box(OAK.role, -0.05, 0.05, -0.088, -0.08, 0.03, 0.09, OAK.board)
    mill.lathe('iron', 0.0, 0.0, ((0.02, 0.15), (0.075, 0.21), (0.065, 0.21), (0.0, 0.18)), F.BRASS, n=14)
    mill.line('iron', [(0.0, 0.0, 0.18), (0.0, 0.0, 0.25), (0.13, 0.03, 0.25), (0.13, 0.03, 0.29)], 0.009, F.IRON)
    stand = c.sub(0.72, -0.01, 1.0)                                                               # the cake on its stand, two pieces gone
    stand.lathe('trim', 0.0, 0.0, ((0.07, 0.0), (0.02, 0.03), (0.02, 0.09), (0.18, 0.11), (0.18, 0.125), (0.0, 0.125)), CREAM, n=20)
    G.cheese(stand.sub(0.0, 0.0, 0.125, 1.1), 0.145, 0.085)
    b = at.sub(0.0, v1 - 0.20, 0.0)
    for k, (w, _clear) in enumerate(F.shelf(b, 3.3, 0.30, 2.3, 5, OAK)):
        if k == 0:
            for j in range(4):
                G.sack(b.sub(-1.15 + 0.74 * j, -0.05, w), 0.15, 0.32, (0.36, 0.22, 0.14))
        elif k in (1, 4):
            for j in range(9):
                jar(b.sub(-1.40 + 0.35 * j, -0.03, w), 0.075, (0.20, 0.27, 0.23)[j % 3], ((0.74, 0.30, 0.22), CREAM, (0.28, 0.46, 0.44), GOLD)[(j + k) % 4])
        else:
            for j in range(13):
                cup(b.sub(-1.45 + 0.24 * j, -0.05, w), (CREAM, BLUE, CREAM, (0.80, 0.42, 0.34), CREAM)[(j + k) % 5], 0.050)
    F.stove(at.sub(u1 - 0.38, 1.75, 0.0, -0.5 * math.pi))
    F.cooking_pot(at.sub(u1 - 0.38, 1.62, 0.80), (0.32, 0.48, 0.58), 0.13, 0.17)
    shop_lamp(looks, shop, (0.24, 0.42, 0.38))


def boats_(at, shop, rng, looks):
    """A skiff on trestles, its bow to the quay, half painted; oars and boards along the walls."""
    (u0, u1, _v0, v1, _high), (cu, _r, _s, _d) = shop['room'], shop['arch']
    o = at.sub(cu + 0.05, 2.05, 0.0)
    for v in (-0.80, 0.75):
        trestle(o.sub(0.0, v, 0.0), 1.25, 0.56)
    way = math.atan2(o.axes[1, 0], o.axes[0, 0]) - 0.5 * math.pi
    with at.mesh.part('trim', False):
        place = boats.lofted_hull(at.mesh, o.pt(0.0, 0.0, 0.93), 3.1, 1.20, 0.42, way, (0.22, 0.46, 0.62), (0.86, 0.74, 0.54), (0.74, 0.58, 0.38), bow=0.5)
    with at.mesh.part('wood_in', False):
        for u in (-0.75, 0.05, 0.75):
            at.mesh.tube(place(u, -0.46, 0.12), place(u, 0.46, 0.12), 0.05, 0.05, OAK.board, n=4)
    shavings(at.sub(cu - 0.5, 0.95, 0.04), 1.1, 0.7, 26, rng)
    jar(at.sub(cu + 1.0, 1.05, 0.03), 0.11, 0.20, (0.22, 0.46, 0.62), (0.22, 0.46, 0.62))
    at.bar(OAK.role, (cu + 1.02, 1.03, 0.22), (cu + 1.14, 0.98, 0.42), 0.014, RAW.board, n=5)        # the brush stands in the blue
    leaning(at.sub(u0 + 0.10, 2.6, 0.03, 0.5 * math.pi), 6, 2.9, rng)
    wall = at.sub(0.0, v1 - 0.05, 0.0)
    for k in range(3):                                                                                # oars over one another on two pegs each
        w = 2.35 + 0.24 * k
        wall.bar('wood_in', (-1.5, -0.04, w), (1.05, -0.04, w), 0.022, RAW.board, n=7)
        wall.box('trim', 1.05, 1.62, -0.05, -0.03, w - 0.07, w + 0.07, ((0.80, 0.34, 0.26), CREAM, (0.22, 0.46, 0.62))[k])
    wall.quad('cloth', (-1.35, -0.06, 0.95), (0.95, -0.06, 1.05), (0.55, -0.10, 2.20), (-1.20, -0.06, 2.24), (0.66, 0.27, 0.19))          # a sail hung to dry
    wall.bar('wood_in', (-1.38, -0.09, 2.24), (0.75, -0.11, 2.20), 0.03, RAW.board, n=7)
    bench = at.sub(u1 - 0.40, 2.6, 0.0, -0.5 * math.pi)
    F.table(bench, 2.1, 0.62, 0.86, OAK)
    for k, col in enumerate(((0.80, 0.34, 0.26), CREAM, TEAL, GOLD)):
        jar(bench.sub(-0.75 + 0.27 * k, 0.12, 0.86), 0.085, 0.17, col, col)
    shop_lamp(looks, shop, (0.30, 0.42, 0.50))


def chandler(at, shop, rng, looks):
    """What a boat needs: rope in coils on the table of the arch and from the beam, lanterns, floats, oilskins."""
    (u0, u1, v0, v1, high), (_c, r, _s, _d) = shop['room'], shop['arch']
    c = at.sub(0.0, 0.24, 0.0)
    shop_counter(c, r - 0.04, 0.42, 0.66, (0.26, 0.40, 0.52))
    for u, col in ((-0.95, G.ROPE), (-0.30, (0.84, 0.44, 0.28)), (0.35, G.ROPE)):
        G.coil(c.sub(u, 0.0, 0.66), 0.20, 4, 0.030, col)
    for o, lit in looks:
        for u in (0.82, 1.12):
            hurricane(o.sub(u, 0.24 + 0.03 * (u > 1), 0.66), lit)
    beam = high - 0.16
    for k, (u, col) in enumerate(((-1.25, (0.80, 0.30, 0.24)), (-0.62, CREAM), (0.62, CREAM), (1.25, (0.80, 0.30, 0.24)))):      # net buoys on their ropes
        v = v0 + 0.45 + 0.22 * (k % 2)
        at.bar('cloth', (u, v, beam), (u, v, 2.72), 0.012, G.ROPE, n=4)
        for a, b, tint in ((0.0, 0.5, CREAM), (0.5, 1.0, col if k % 3 == 0 else BLUE)):
            at.lathe('trim', u, v, [(0.15 * math.sin(math.pi * t), 2.42 + 0.32 * t) for t in np.linspace(a, b, 5)], tint, n=14)
    b = at.sub(0.0, v1 - 0.22, 0.0)
    for k, (w, _clear) in enumerate(F.shelf(b, 2.7, 0.36, 2.3, 4, OAK)):
        if k == 0:
            for j in range(4):
                G.coil(b.sub(-1.0 + 0.67 * j, 0.0, w), 0.15, 5, 0.028, (G.ROPE, (0.70, 0.56, 0.38))[j % 2])
        elif k == 1:
            for j, col in enumerate((CREAM, (0.80, 0.34, 0.26), CREAM, BLUE)):
                G.bolt(b.sub(-0.98 + 0.66 * j, 0.0, w, 0.0), 0.56, 0.11, col)
        elif k == 2:
            for j in range(7):
                G.glass_float(b.sub(-1.14 + 0.38 * j, 0.0, w), 0.125, G.GLASS_FLOATS[j % 3])
        else:
            for j in range(10):
                jar(b.sub(-1.2 + 0.265 * j, 0.0, w), 0.09, (0.18, 0.24)[j % 2], ((0.80, 0.34, 0.26), GOLD, TEAL, CREAM)[(j * 3) % 4])
    wall = at.sub(u1 - 0.06, 1.75, 1.95, -0.5 * math.pi)
    F.pegs(wall, [(-0.55, 0.0), (0.05, 0.0), (0.65, 0.0)], OAK)
    for u, col in ((-0.55, (0.94, 0.74, 0.20)), (0.05, (0.94, 0.74, 0.20)), (0.65, (0.30, 0.42, 0.48))):
        F.coat(wall.sub(u, -0.08, 0.0), 1.15, 0.52, col, role='trim')
    G.barrel(at.sub(u0 + 0.45, 2.05, 0.44))
    G.coil(at.sub(u0 + 0.45, 2.05, 0.86), 0.20, 3, 0.03)
    shop_lamp(looks, shop, (0.28, 0.42, 0.52))


def hurricane(at, lit):
    """A ship's lantern of brass: a font, a glass, a cap, two wires and a ring."""
    at.lathe('trim', 0.0, 0.0, ((0.085, 0.0), (0.095, 0.02), (0.085, 0.08), (0.045, 0.10)), F.BRASS, n=14)
    at.lathe('lit' if lit else 'glass', 0.0, 0.0, ((0.045, 0.10), (0.065, 0.15), (0.045, 0.24)), G.LAMP_PAPER if lit else (0.88, 0.90, 0.84), n=14)
    at.lathe('trim', 0.0, 0.0, ((0.055, 0.24), (0.075, 0.26), (0.035, 0.31), (0.0, 0.33)), F.BRASS, n=14)
    for s in (-1, 1):
        at.line('iron', [(s * 0.085, 0.0, 0.04), (s * 0.095, 0.0, 0.16), (s * 0.055, 0.0, 0.28)], 0.007, F.BRASS, n=5)
    at.line('iron', [(0.08 * math.cos(a), 0.0, 0.31 + 0.10 * math.sin(a)) for a in np.linspace(0.0, math.pi, 7)], 0.006, F.BRASS, n=5)


def lanterns(at, shop, _rng, looks):
    """The paper lanterns of the fair: three rows from the beams, one half made on the table in the arch, the rolls of paper behind."""
    (u0, u1, v0, v1, high), (_c, r, _s, _d) = shop['room'], shop['arch']
    colours = (CREAM, (0.88, 0.34, 0.24), GOLD, (0.92, 0.56, 0.50))
    for j, v in enumerate((v0 + 0.52, v0 + 1.57, v0 + 2.60)):
        for k in range(5 - j % 2):
            u = (k - 0.5 * (4 - j % 2)) * 0.74
            col, size = colours[(k + 2 * j) % 4], (0.19, 0.16)[(k + j) % 2]
            top = high - 0.14 - (0.06, 0.32)[(k + j) % 2]
            at.bar('cloth', (u, v, high - 0.14), (u, v, top), 0.006, F.IRON, n=3)
            for o, lit in looks:                                                                     # the paper warm from within, or pale in the day
                over, share = (G.LAMP_PAPER, 0.25) if lit else ((1.0, 0.97, 0.90), 0.72)
                G.barrel_lantern(o.sub(u, v, top), size, tuple(share * a + (1.0 - share) * b for a, b in zip(col, over)), long=1.35, lit=lit)
    c = at.sub(0.0, 0.24, 0.0)
    shop_counter(c, r - 0.04, 0.46, 0.70, (0.58, 0.28, 0.24))
    bare = c.sub(-0.62, 0.0, 0.70)                                                              # one half made: hoops of split bamboo, the paper up to its middle
    for k in range(9):
        t = (k + 0.5) / 9
        ring = 0.20 * math.sqrt(1.0 - 0.72 * (2 * t - 1.0) ** 2)
        bare.line(RAW.role, [(ring * math.cos(a), ring * math.sin(a), 0.03 + 0.44 * t) for a in np.linspace(0.0, 2 * math.pi, 15)], 0.006, RAW.frame, n=4)
    bare.lathe('trim', 0.0, 0.0, [(0.198 * math.sqrt(1.0 - 0.72 * (2 * t - 1.0) ** 2), 0.03 + 0.44 * t) for t in np.linspace(0.04, 0.5, 6)], CREAM, n=18)
    G.bowl(c.sub(-0.16, -0.06, 0.70), 0.075, (0.34, 0.48, 0.58), (0.94, 0.92, 0.84))
    for k, col in enumerate(((0.88, 0.34, 0.24), GOLD, CREAM)):
        G.bolt(c.sub(0.52, 0.10 - 0.11 * k, 0.70, 0.03 * k), 0.78, 0.05, col)
    b = at.sub(0.0, v1 - 0.20, 0.0)
    for k, (w, _clear) in enumerate(F.shelf(b, 3.0, 0.32, 1.6, 3, OAK)):
        for j in range(3):
            for i in range(3 - (k == 2)):
                G.bolt(b.sub(-0.95 + 0.95 * j, 0.06 - 0.12 * i, w, 0.0), 0.84, 0.055, colours[(i + j + k) % 4])
    drum = at.sub(u1 - 0.62, 1.95, 0.0)                                                                  # Nishi's second drum on its stand
    for s in (-1, 1):
        drum.box(OAK.role, *sorted((s * 0.26, s * 0.32)), -0.28, 0.28, 0.0, 0.42, OAK.frame)
    body = drum.sub(0.0, -0.32, 0.74, 0.0, -0.5 * math.pi)
    body.lathe('wood_in', 0.0, 0.0, ((0.30, 0.0), (0.36, 0.18), (0.37, 0.32), (0.36, 0.46), (0.30, 0.64)), (0.56, 0.24, 0.16), n=22)
    for w, way in ((0.0, -1), (0.64, 1)):
        body.lathe('trim', 0.0, 0.0, ((0.315, w - 0.02), (0.315, w + 0.02)), F.IRON, n=22)
        body.lathe('trim', 0.0, 0.0, (((0.0, w - 0.012), (0.30, w - 0.012)) if way < 0 else ((0.30, w + 0.012), (0.0, w + 0.012))), (0.93, 0.87, 0.74), n=22)


def joiner(at, shop, rng, looks):
    """Iwa's chairs: one on the bench behind the leaves, without its back yet, the others on the wall, boards and shavings."""
    (u0, u1, _v0, v1, high), (_c, _r, _s, deep) = shop['room'], shop['arch']
    bench = at.sub(0.0, 1.95, 0.0)
    F.table(bench, 1.7, 0.62, 0.72, OAK)
    bench.box(OAK.role, 0.52, 0.74, -0.44, -0.31, 0.46, 0.72, OAK.frame)                                   # the vice and its screw
    bench.bar('iron', (0.63, -0.52, 0.60), (0.63, -0.44, 0.60), 0.018, F.STEEL, n=8)
    bench.bar(OAK.role, (0.51, -0.50, 0.60), (0.75, -0.50, 0.60), 0.012, RAW.frame, n=6)
    F.chair(bench.sub(-0.20, 0.0, 0.72, -0.35), RAW, RAW.board, 0.95)
    plane = bench.sub(0.42, -0.10, 0.72, 0.3)
    plane.box(OAK.role, -0.13, 0.13, -0.035, 0.035, 0.0, 0.065, OAK.frame)
    plane.box('iron', -0.02, 0.01, -0.025, 0.025, 0.06, 0.12, F.STEEL)
    for k, u in enumerate((-0.82, 0.0, 0.82)):                                                                 # finished ones hang by their backs, seats to the wall's foot
        hung = at.sub(u, v1 - 0.34, 1.62, math.pi)
        F.chair(hung, (OAK, RAW, F.Wood((0.24, 0.42, 0.52), (0.30, 0.50, 0.60), 'trim'))[k], size=0.92)
        at.bar(OAK.role, (u - 0.28, v1 - 0.05, 2.02), (u + 0.28, v1 - 0.05, 2.02), 0.02, OAK.frame, n=6)
    leaning(at.sub(u0 + 0.06, 3.0, 0.03, 0.5 * math.pi), 5, 2.3, rng)
    wall = at.sub(u1 - 0.06, 2.5, 1.55, -0.5 * math.pi)
    for k, (u, long) in enumerate(((-0.7, 0.55), (-0.1, 0.42))):                                                # saws
        wall.quad('trim', (u, -0.02, 0.0), (u + long, -0.02, 0.07), (u + long, -0.02, 0.13), (u, -0.02, 0.20), (0.72, 0.74, 0.74))
        wall.box(RAW.role, u - 0.12, u + 0.02, -0.035, -0.005, 0.02, 0.18, RAW.frame)
    shavings(at.sub(-0.2, 1.35, 0.035), 1.3, 0.5, 46, rng)
    shop_lamp(looks, shop, (0.36, 0.46, 0.44))


SHOPS = dict(cafe=cafe, boats=boats_, chandler=chandler, lanterns=lanterns, joiner=joiner)


def shops(by_moment):
    """The five in the meshes of their moments: the open rooms, what shines in them by its two looks, the storm's shut leaves."""
    for n, (tag, shop) in enumerate(spec.TRADES.items()):
        cu, r, spring, deep = shop['arch']
        colour, rng = LEAVES[shop['what']], np.random.default_rng(80 + n)
        at = shop_frame(by_moment['A'], tag)
        for side, degrees in zip((-1, 1), OPEN):
            arch_leaf(at.sub(cu, deep, 0.0), r, spring, side, degrees, colour, rng)
        looks = [(shop_frame(by_moment[moment], tag), lit) for moment, lit in (('noon+festival', False), ('evening', True))]
        SHOPS[shop['what']](at, shop, rng, looks)
        shut(shop_frame(by_moment['B'], tag).sub(cu, deep, 0.0), r, spring, colour, rng)
