"""The things of the market made by hand (DESIGN 6.12, 3.9): the fair's stalls on the square in A and what twelve years left of them in B, and the plants
of the square and the orchard. Nothing here takes the occlusion map (kit.MAPPED): the town's map is full, and small things read by their own shape.

A: each stall a counter of boards on the plan's place (plan.STALLS; the generator's counter stays as the collider), four poles, a striped awning
sloping up to the back with a scalloped edge, and its goods (crates of fruit, baskets); pots of geraniums beside some. B: the fair was not held
again; at two of the places a pole and the rotten top board of a counter lie on the paving, and grass grows in the joints of the square and thick
on the orchard's terraces.
"""
import math
import random

from mathutils import Matrix

import ground
import kit
import plan
from island import land, spec

COUNTER = (2.2, 1.2, 1.1)          # the generator's counter (fair.fair_things): along x, along y, high
POLES = (2.3, 2.8)                 # the height of the front and the back poles over the floor
AWNING_Y = (-0.9, 0.7)             # the awning's front and back edge from the counter's middle
STRIPES = ((0.82, 0.22, 0.18), (0.95, 0.88, 0.70), (0.20, 0.42, 0.55), (0.92, 0.72, 0.22))     # the fair's colours (fair.FAIR_STRIPES)
TIMBER = (0.55, 0.42, 0.30)
FRUIT = ((0.95, 0.55, 0.12), (0.95, 0.85, 0.25), (0.45, 0.62, 0.22), (0.62, 0.18, 0.20))       # oranges, lemons, greens, plums
BASKET = (0.70, 0.56, 0.34)
GRASS = ((0.52, 0.56, 0.30), (0.62, 0.60, 0.34), (0.42, 0.50, 0.26))


def materials(moment):
    M = {"timber": kit.flat("timber_stall_" + moment, TIMBER), "timber_dark": kit.flat("timber_stall_dark_" + moment, kit.faded(TIMBER)),
         "basket": kit.flat("crate_basket_" + moment, BASKET), "crate": kit.flat("crate_market_" + moment, kit.CRATE),
         "crate_b": kit.flat("crate_market_b_" + moment, kit.CRATE_B), "pot": kit.flat("pot_market_" + moment, kit.POT),
         "leaf": kit.flat("leaf_market_" + moment, kit.LEAF), "geranium": kit.flat("geranium_market_" + moment, kit.GERANIUM)}
    for k, c in enumerate(STRIPES):
        M["cloth%d" % k] = kit.flat("cloth_stall%d_%s" % (k, moment), c, both=True)
    for k, c in enumerate(FRUIT):
        M["fruit%d" % k] = kit.flat("paint_fruit%d_%s" % (k, moment), c)
    for k, c in enumerate(GRASS):
        M["grass%d" % k] = kit.flat("leaf_grass%d_%s" % (k, moment), c if moment == "A" else kit.faded(c))
    return M


def stall(b, M, x, y, z, k, rng):
    """One stall of the fair (A): the counter's boards, the poles, the awning in two of the fair's colours and the goods on the counter."""
    hx, hy, h = COUNTER[0] / 2, COUNTER[1] / 2, COUNTER[2]
    b.box(M["timber_dark"], x - hx + 0.05, x + hx - 0.05, y - hy + 0.05, y + hy - 0.05, z, z + h - 0.06)       # the body, set in from the boards
    for j in range(7):                                                                                    # the front of upright boards
        u0 = x - hx + j * COUNTER[0] / 7
        b.box(M["timber"], u0 + 0.01, u0 + COUNTER[0] / 7 - 0.01, y - hy, y - hy + 0.04, z, z + h - 0.06 - rng.uniform(0, 0.03))
    b.box(M["timber"], x - hx - 0.06, x + hx + 0.06, y - hy - 0.08, y + hy + 0.04, z + h - 0.06, z + h)        # the top board
    c = (k + 1) % 4                                                                                       # the second colour of its awning
    for sx in (-1.0, 1.0):                                                                                # the poles, front and back
        b.tube(M["timber"], (x + sx * 1.05, y - 0.8, z), (x + sx * 1.05, y - 0.8, z + POLES[0] + 0.05), 0.04, n=6)
        b.tube(M["timber"], (x + sx * 1.05, y + 0.6, z), (x + sx * 1.05, y + 0.6, z + POLES[1] + 0.05), 0.04, n=6)
    y0, y1 = y + AWNING_Y[0], y + AWNING_Y[1]
    z0, z1 = z + POLES[0], z + POLES[1]
    n = 8
    for j in range(n):                                                                                    # the awning's stripes, along y
        xa, xb = x - 1.15 + j * 2.3 / n, x - 1.15 + (j + 1) * 2.3 / n
        mat = M["cloth%d" % (k % 4)] if j % 2 == 0 else M["cloth%d" % c]
        sag = 0.06
        b.quad(mat, [(xa, y0, z0), (xb, y0, z0), (xb, y1, z1), (xa, y1, z1)])
        b.quad(mat, [(xa, y0, z0), (xb, y0, z0), (0.5 * (xa + xb), y0 - 0.02, z0 - 0.22 - sag)])     # the scalloped front edge, a point each stripe
    top = z + h
    for j in range(3):                                                                                    # the goods: crates of fruit on the counter
        cx = x - 0.7 + j * 0.7
        b.box(M["crate"], cx - 0.28, cx + 0.28, y - 0.45, y + 0.05, top, top + 0.14)
        fm = M["fruit%d" % rng.randrange(len(FRUIT))]
        for _ in range(9):
            b.sphere(fm, (cx + rng.uniform(-0.2, 0.2), y - 0.2 + rng.uniform(-0.18, 0.18), top + 0.16 + rng.uniform(0, 0.05)), 0.055, subdiv=1)
    b.tube(M["basket"], (x + 0.75, y + 0.3, top), (x + 0.75, y + 0.3, top + 0.2), 0.2, n=10, r2=0.26)        # a basket at the back corner
    if rng.random() < 0.7:                                                                                # the stock: crates stacked behind the counter
        kit.crates(b, M, x - 0.6, y + hy + 0.35, z, rng.uniform(-0.15, 0.15), rng, n=3)


def stall_left(b, M, x, y, z, rng):
    """What twelve years left of a stall (B): a pole and the top board of its counter lying on the paving."""
    b.cube(M["timber_dark"], Matrix.Translation((x + rng.uniform(-0.3, 0.3), y, z + 0.04)) @ Matrix.Rotation(rng.uniform(-0.4, 0.4), 4, "Z"),
           (COUNTER[0] + 0.1, 0.3, 0.05))
    p = Matrix.Translation((x + 0.4, y - 0.9, z + 0.05)) @ Matrix.Rotation(rng.uniform(0.2, 1.2), 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "Y")
    b.cube(M["timber_dark"], p, (0.08, 0.08, POLES[0]))


def tuft(b, M, x, y, z, rng, h=0.25, blades=5, r=0.03):
    """A tuft of grass: cones of foot radius `r` leaning out from one foot."""
    mat = M["grass%d" % rng.randrange(len(GRASS))]
    for _ in range(blades):
        a = rng.uniform(0, 2 * math.pi)
        lean = rng.uniform(0.1, 0.45) * h
        hh = h * rng.uniform(0.6, 1.1)
        b.tube(mat, (x, y, z - 0.01), (x + lean * math.cos(a), y + lean * math.sin(a), z + hh), r, n=3, r2=0.002)


def square(moment):
    """The things of the square in one moment."""
    M = materials(moment)
    b = kit.Builder(Matrix())
    rng = random.Random(97)
    z = spec.SQUARE_Z
    for k, (x, y) in enumerate(plan.STALLS):
        if moment == "A":
            stall(b, M, x, y, z, k, rng)
            if k % 2 == 0:
                kit.potted(b, M, x - COUNTER[0] / 2 - 0.4, y - 0.3, z, rng, r=0.2)
        elif k % 2 == 1:
            stall_left(b, M, x, y, z + 0.015, rng)
    if moment == "B":                                                                                     # grass along the joints of the paving, in patches
        x0, y0, x1, y1 = land.PAVED["square"]
        hall_x = spec.HALL["c"][0]
        for _ in range(16):
            px, py = rng.uniform(x0 + 0.5, x1 - 0.5), rng.uniform(y0 + 0.5, y1 - 0.5)
            if abs(px - hall_x) < 1.2:                                                                    # none on the axis, where the steps of the few still go
                continue
            for _ in range(rng.randint(3, 7)):                                                            # a patch: tufts on the joints near one point
                jy = y0 + round((py + rng.gauss(0, 0.5) - y0) / ground.SLAB[1]) * ground.SLAB[1]          # on a joint between two courses
                tuft(b, M, px + rng.gauss(0, 0.6), jy, z + 0.015, rng, h=rng.uniform(0.15, 0.32), blades=6, r=0.06)
    b.objects("stalls_" + moment, moment=moment)


def orchard(moment):
    """The grass of the orchard's terraces: short and dry in A (the ground under the olives is kept), thick and tall in B."""
    M = materials(moment)
    b = kit.Builder(Matrix())
    rng = random.Random(101)
    for t in spec.ORCHARD:
        area = (t["x1"] - t["x0"]) * (t["y1"] - t["y0"])
        count = int(area * (0.6 if moment == "A" else 2.2))
        for _ in range(count):
            x, y = rng.uniform(t["x0"] + 0.2, t["x1"] - 0.2), rng.uniform(t["y0"] + 0.35, t["y1"] - 0.2)
            h = rng.uniform(0.12, 0.25) if moment == "A" else rng.uniform(0.3, 0.6)
            tuft(b, M, x, y, t["top"], rng, h=h, blades=5 if moment == "A" else 7)
    b.objects("grass_" + moment, moment=moment)


def build_stalls():
    for moment in ("A", "B"):
        square(moment)


def build_grass():
    for moment in ("A", "B"):
        orchard(moment)
