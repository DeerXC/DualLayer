"""The scenes of the slice: what the rows of island/finds.py look like (docs/DESIGN.md 9).

A scene is a few low-poly props that tell what a person was doing, with no text. Big props (a stall, a table, barrels) are
solid; small ones, cloth, planting and lights are only drawn. `dress` makes every scene of the island; `scene_lamps` gives the lights of the scenes that have one.
"""
import math
import zlib

import numpy as np

from .. import furniture, land as L, spec
from ..geo import spline
from ..mesh import LANTERN, P, below
from .blocks import stop, stop_top, street_lamp, tone
from . import goods as G, harbour, looks, stalls, tubs

WARM = (1.0, 0.78, 0.46)
TARRED = (0.28, 0.2, 0.14)
WATER = (0.24, 0.42, 0.44)


def box(mesh, role, x, y, z, sx, sy, sz, col, ang=0.0, solid=True, e=0.0, **kw):
    """A box standing on z (its base), centred on (x, y)."""
    with mesh.part(role, solid):
        mesh.box((x, y, z + sz / 2), (sx, sy, sz), ang, col, e=e, **kw)


def post(mesh, role, x, y, z, h, r, col, solid=False, n=8):
    with mesh.part(role, solid):
        mesh.cyl((x, y), r, r, z, z + h, col, n=n)


def glow(mesh, x, y, z, s=0.14, col=WARM):
    """A small light that is seen: a lit box (it is never stood on)."""
    box(mesh, 'lit', x, y, z, s, s, s, col, solid=False, e=1.0)


def table_supper(mesh, x, y, z, rng, plates=2, candle=True, papers=False, laid=True, spare=None, **_):
    """A table laid for supper, with chairs and a candle (`candle` False: none, for a table in the wind); `papers`: the accounts of the fair lie open at its other end; `laid` False: what stands on it is a thing that is seen from close by (parts/home.py supper_thing);
    `spare`: a chair of nobody's at this place (from the middle), pushed in square."""
    with mesh.part('wood'), mesh.collider():
        mesh.box((x, y, z + 0.37), (1.4, 0.8, 0.74), 0.0, P['wood'])
    at, linen = G.At(mesh, (x, y, z)), (0.62, 0.60, 0.46)
    furniture.table(at)
    end = 0.2 if papers else 0.62                                            # the cloth: over the whole table, or its west end beside the papers
    at.box('cloth', -0.62, end, -0.41, 0.41, 0.741, 0.752, linen)
    for s in (-1, 1):
        furniture.hem(at.sub(0.5 * (end - 0.62), s * 0.404, 0.752, 0.0 if s < 0 else math.pi), end + 0.62, 0.2, linen)
        at.box('trim', -0.62, end, *sorted((s * 0.36, s * 0.33)), 0.7522, 0.7535, G.BLUE)
    top = 0.752
    places = ((-0.36, -0.2, -0.36, -0.72), (0.0, 0.2, 0.0, 0.72), (0.38, -0.2, 0.38, -0.72)) if not papers else ((-0.4, -0.2, -0.4, -0.72), (-0.1, 0.2, -0.1, 0.72), (0.02, -0.22, 0.2, -0.76))
    if plates == 1:                                                           # one sits at the end: a wall may stand close behind the long side
        places = ((-0.42, -0.1, -0.86, 0.0),)
    for k in range(plates):
        u, v, cu, cv = places[k]
        back = math.pi / 2 if not cv else 0.0 if cv > 0 else math.pi           # the way the back of the chair looks
        furniture.chair(at.sub(cu, cv, 0.0, back + rng.uniform(-0.35, 0.35)))
        if not laid:
            continue
        G.plate(at.sub(u, v, top), 0.13)
        G.bowl(at.sub(u, v, top + 0.012), 0.085, G.GLAZE[k % 2], (0.80, 0.50, 0.26))
        at.bar('iron', (u + 0.17, v - 0.07, top + 0.006), (u + 0.17, v + 0.08, top + 0.006), 0.007, (0.66, 0.66, 0.66), n=4)
        at.lathe('trim', u - 0.17, v + 0.06, ((0.028, top), (0.036, top + 0.09), (0.03, top + 0.09), (0.0, top + 0.05)), G.GLAZE[1], n=8)
    if spare:
        furniture.chair(at.sub(*spare, 0.0, 0.0 if spare[1] > 0 else math.pi))
    if laid:
        G.loaf(at.sub(-0.28, 0.24, top, 0.3), 0.3, 0.11, rng)
        G.jug(at.sub(-0.55, 0.26, top), 0.24, G.GLAZE[0])
    if papers:
        for k, (u, v, turn) in enumerate(((0.36, -0.02, 0.12), (0.55, 0.16, -0.2), (0.52, -0.22, 0.4))):
            sheet = at.sub(u, v, 0.742 + 0.004 * k, turn)
            sheet.box('cloth', -0.1, 0.1, -0.14, 0.14, 0.0, 0.003, (0.94, 0.91, 0.82))
            for r in range(5):
                sheet.box('cloth', -0.075, 0.075 - 0.03 * (r % 3), 0.09 - 0.045 * r, 0.1 - 0.045 * r, 0.003, 0.004, (0.24, 0.24, 0.34))
        for k, col in enumerate((G.BLUE, G.RED)):
            at.sub(0.52, 0.3, 0.742 + 0.045 * k, 0.1 - 0.25 * k).box('trim', -0.14, 0.14, -0.09, 0.09, 0.0, 0.043, col)
    if candle:
        u, v = (0.16, 0.05) if papers else (0.2, 0.0)
        if laid:
            at.lathe('iron', u, v, ((0.06, top), (0.06, top + 0.012), (0.018, top + 0.02), (0.018, top + 0.05), (0.03, top + 0.055), (0.0, top + 0.055)), (0.62, 0.50, 0.26), n=10)
            at.lathe('cloth', u, v, ((0.014, top + 0.05), (0.014, top + 0.17), (0.0, top + 0.175)), (0.95, 0.92, 0.84), n=8)
        glow(mesh, x + u, y + v, z + top + 0.18, 0.025, (1.0, 0.7, 0.35))


def planters(mesh, x, y, z, rng, herbs, **_):
    """Pots of herbs: the pots are drawn here, the herbs are small shrubs of the plants (land.PLANTS herbs), added to the list `herbs` as (x, y, z, size)."""
    for k in range(4):
        px, py = x - 1.0 + 0.66 * k, y + rng.uniform(-0.25, 0.25)
        tubs.pot(mesh, px, py, z, 0.22, 0.38, solid=False)
        herbs.append((px, py, z + 0.38, L.PLANTS['herbs'] * rng.uniform(0.85, 1.15)))


def paper_lanterns(mesh, x, y, z, rng, **_):
    """The fair's paper lanterns along the mole (A): poles on its harbour side, a rope strung between them that sags, and round lanterns hung from it,
    each on its own short string, so that nothing floats."""
    lt = spec.MOLE_LANTERNS
    pts = spline(spec.MOLE, 120)
    poles = []
    for i, p in enumerate(pts):
        if not lt['x'][0] < p[0] < lt['x'][1]:
            continue
        if poles and math.hypot(p[0] - poles[-1][0], p[1] - poles[-1][1]) < lt['span']:
            continue
        d = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]
        nrm = np.array([-d[1], d[0]]) / max(np.hypot(*d), 1e-9)
        if nrm[1] < 0:
            nrm = -nrm                                                    # toward the harbour
        poles.append(p + nrm * (spec.MOLE_WIDTH / 2 - 0.25))
    top = spec.MOLE_TOP + lt['pole']
    colours = [(1.0, 0.45, 0.3), (1.0, 0.8, 0.4), (0.9, 0.5, 0.6)]
    for k, q in enumerate(poles):
        post(mesh, 'wood', q[0], q[1], spec.MOLE_TOP, lt['pole'] + 0.1, 0.05, tone(P['wood'], 0.8))
        if k == 0:
            continue
        a = poles[k - 1]
        rope = []
        for j in range(9):                                               # the rope: a parabola, near enough to the catenary of a light rope
            t = j / 8
            rope.append((a[0] + (q[0] - a[0]) * t, a[1] + (q[1] - a[1]) * t, top - lt['sag'] * 4 * t * (1 - t)))
        with mesh.part('cloth', False):
            for j in range(8):
                mesh.tube(rope[j], rope[j + 1], 0.012, 0.012, (0.35, 0.3, 0.25), n=4, cap=False)
        for j in (3, 5):                                                 # two lanterns in each span, under the rope
            r = rope[j]
            with mesh.hung(LANTERN, None, below(r)):
                with mesh.part('cloth', False):
                    mesh.tube(r, (r[0], r[1], r[2] - 0.25), 0.006, 0.006, (0.35, 0.3, 0.25), n=3, cap=False)
                with mesh.part('lit', False):                              # round in the middle, gathered at the ends
                    c = colours[(k + j) % 3]
                    mesh.cyl((r[0], r[1]), 0.08, 0.17, r[2] - 0.6, r[2] - 0.42, c, n=8, e=1.0)
                    mesh.cyl((r[0], r[1]), 0.17, 0.08, r[2] - 0.42, r[2] - 0.25, c, n=8, e=1.0)


def mole_lamp(mesh, x, y, z, rng, **_):
    """The harbour lamp on the mole, lit."""
    street_lamp(mesh, x, y, z, 2.6, WARM)


def lamp_stand(mesh, x, y, z, rng, **_):
    """A lantern set down on the ground: its glass shines, and it is no lamp of the town (not in LIT). The strings over the quay light the place."""
    lantern(mesh, x, y, z)


def stall(mesh, x, y, z, rng, goods='fish', awning='red', foot=1, **_):
    """A stall of the fair on the quay (parts/stalls.py), a lit lantern under its awning."""
    stalls.fair_stall(mesh, x, y, z, goods, awning, rng, *spec.QUAY_COUNTER, lamp=True, foot=foot)


def stall_wreck(mesh, x, y, z, rng, goods='fish', awning='red', **_):
    """What the wave left of a stall of the quay (parts/stalls.py thrown)."""
    stalls.thrown(mesh, x, y, z, goods, awning, rng, *spec.QUAY_COUNTER)


def barrel_down(mesh, x, y, z, rng, **_):
    """A barrel on its side, as the water left it."""
    stop(mesh, x, y + 0.2, z, 0.7, 0.9, ang=0.35)
    G.barrel(G.At(mesh, (x, y + 0.2, z + 0.32), 0.35, 0.5 * math.pi))


def barrels(mesh, x, y, z, rng, **_):
    for u, v in ((-0.35, 0.0), (0.35, 0.0), (-0.35, 0.6)):
        with mesh.part('wood'), mesh.collider():
            mesh.cyl((x + u, y + v), 0.34, 0.3, z, z + 0.85, G.CASK, n=10)
        G.barrel(G.At(mesh, (x + u, y + v, z + 0.42), rng.uniform(0.0, math.pi)))


def mooring_ring(mesh, x, y, z):
    """An iron ring for a boat's line, as it is set in the stone of a quay: a plate let into the stone, a staple, and the ring standing in it."""
    with mesh.part('iron', False):
        mesh.box((x, y, z + 0.01), (0.2, 0.12, 0.04), 0.0, P['dark'])
        ring = [(x + 0.1 * math.cos(a), y, z + 0.13 + 0.1 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 9)]
        mesh.line(ring, 0.015, P['dark'], n=4)


def rings(mesh, x, y, z, rng, **_):
    for k in range(3):
        mooring_ring(mesh, x + 2.4 * k, y, z)


def rope_coil(mesh, x, y, z, rng, **_):
    """A tarred rope laid down in rings, its end beside it."""
    at = G.At(mesh, (x, y, z), rng.uniform(0.0, math.pi))
    G.coil(at, 0.42, 4, 0.03, TARRED)
    at.line('cloth', [(0.42, 0.0, 0.03), (0.6, 0.12, 0.03), (0.72, 0.34, 0.03), (0.66, 0.55, 0.03)], 0.03, TARRED)


def cradle(mesh, x, y, z, rng, **_):
    """The old cradle of the slipway: two rails laid on the slope of the slipway, from the quay down into the water."""
    with mesh.part('iron', False):
        for sx in (-0.8, 0.8):
            ya, yb = y + 3.3, y - 1.7
            mesh.box((x + sx, ya, harbour.slipway_z(ya) + 0.04), (0.1, 0.1, 0.08), 0.0, (0.3, 0.26, 0.24))            # the stop at the head of the rail
            mesh.line([(x + sx, yy, harbour.slipway_z(yy) + 0.04) for yy in np.linspace(ya, yb, 6)], 0.045, (0.3, 0.26, 0.24), n=4, cap=True)


def cat_saucer(mesh, x, y, z, rng, **_):
    """The saucer that is put down for the cat, with milk in it."""
    with mesh.part('stone', False):
        mesh.cyl((x, y), 0.07, 0.115, z + 0.012, z + 0.045, (0.90, 0.88, 0.82), n=16)
        mesh.cyl((x, y), 0.09, 0.09, z + 0.045, z + 0.049, (0.97, 0.96, 0.92), n=16)


def bench(mesh, x, y, z, rng, facing=0.0, soil=None, **_):
    """A plank bench, its seat open to the south, turned by `facing` (radians, counter-clockwise from above)."""
    c, s = math.cos(facing), math.sin(facing)
    stop(mesh, x, y, z, 1.8, 0.5, facing, soil)
    box(mesh, 'wood', x, y, z + 0.42, 1.8, 0.45, 0.08, tone(P['wood'], 1.0), facing, solid=False)
    box(mesh, 'wood', x - 0.2 * s, y + 0.2 * c, z + 0.5, 1.8, 0.06, 0.42, tone(P['wood'], 1.0), facing, solid=False)       # the back, standing on the seat's back edge
    for sx in (-0.7, 0.7):
        box(mesh, 'wood', x + sx * c, y + sx * s, z, 0.1, 0.4, 0.42, tone(P['wood'], 0.7), facing, solid=False)


def garland_bench(mesh, x, y, z, rng, facing=0.0, soil=None, **_):
    """Where the garlands of the fair are made: a bench with the last one begun, its loose end on the ground, two that are done beside it, the
    flowers in pails, the leaves that were cut off, and the hat of whoever is away for a moment. Seen from the front u runs along the seat."""
    bench(mesh, x, y, z, rng, facing, soil)
    at = G.At(mesh, (x, y, z), facing)
    seat = 0.5
    loose = np.array([(-0.14, -0.03, seat + 0.03), (0.02, -0.10, seat + 0.03), (0.16, -0.24, seat + 0.01), (0.19, -0.285, 0.30), (0.20, -0.33, 0.06), (0.05, -0.52, 0.03),
                          (-0.22, -0.50, 0.03), (-0.30, -0.66, 0.03), (-0.05, -0.76, 0.03)])
    for _ in range(2):                                                        # its corners rounded: each stretch cut at a quarter from both ends
        loose = np.vstack([loose[:1], np.stack([0.75 * loose[:-1] + 0.25 * loose[1:], 0.25 * loose[:-1] + 0.75 * loose[1:]], axis=1).reshape(-1, 3), loose[-1:]])
    G.garland(at, loose, rng)
    round_ = np.linspace(0.0, 2 * math.pi, 19)                                # done: one leans on the back, the other lies on the seat
    G.garland(at.sub(-0.36, 0.105, seat + 0.18, 0.0, -0.30), [(0.16 * math.cos(a), 0.0, 0.16 * math.sin(a)) for a in round_], rng)
    G.garland(at, [(-0.68 + 0.13 * math.cos(a), -0.03 + 0.12 * math.sin(a), seat + 0.022) for a in round_], rng)
    for u, v, r, col in ((-1.16, -0.10, 0.125, G.BLOOMS[0]), (-1.08, -0.46, 0.105, G.BLOOMS[1])):
        G.bouquet(at.sub(u, v, 0.0), r, col, rng)
    G.basket(at.sub(0.36, 0.0, seat), 0.15, 0.15, handle=True)
    for k in range(9):
        a, q = 2.4 * k, 0.115 * math.sqrt(k / 9)
        at.ball('flower', 0.36 + q * math.cos(a), q * math.sin(a), seat + 0.15, (0.032, 0.032, 0.026), G.BLOOMS[k % 4], n=6)
    G.straw_hat(at.sub(0.69, -0.02, seat, 0.4), 0.18)
    for s in (-1, 1):                                                         # the scissors, a little open
        at.bar('iron', (-0.02, 0.10 + 0.012 * s, seat + 0.008), (-0.18, 0.10 - 0.020 * s, seat + 0.008), 0.006, (0.62, 0.65, 0.68), n=4)
        at.line('iron', [(0.015 + 0.026 * math.cos(a), 0.10 + 0.030 * s + 0.022 * math.sin(a), seat + 0.008) for a in np.linspace(0.0, 2 * math.pi, 9)], 0.005, P['dark'], n=4)
    for k in range(26):                                                       # what was cut off, most of it under the hands: leaves, and a petal here and there
        (u, v), a = rng.normal((-0.12, -0.40), (0.17, 0.12)), rng.uniform(0.0, 2 * math.pi)
        c, s, petal = math.cos(a), math.sin(a), k % 5 == 0
        long, wide, w = (0.022, 0.010, 0.010) if petal else (rng.uniform(0.045, 0.07), 0.010, 0.008)
        at.quad('flower' if petal else 'foliage', (u, v, w), (u + 0.4 * long * c + wide * s, v + 0.4 * long * s - wide * c, w), (u + long * c, v + long * s, w + 0.008),
                (u + 0.4 * long * c - wide * s, v + 0.4 * long * s + wide * c, w), G.BLOOMS[k % 4] if petal else G.shade(G.LEAF, rng))


def pew_garlands(mesh, x, y, z, rng, **_):
    """The garlands that are done: a ring on the end of every pew, at the aisle (spec.PEWS)."""
    w = spec.PEWS
    for cx in w['rows']:
        for side, end in zip((1, -1), w['aisle']):                            # the south rows end before the aisle, the north ones behind it
            at = G.At(mesh, (cx + 0.02, end + side * 0.03, z + w['back'] - 0.40), math.pi if side > 0 else 0.0)
            G.garland(at, [(0.13 * math.cos(a), 0.0, 0.13 * math.sin(a)) for a in np.linspace(0.0, 2 * math.pi, 17)], rng)
            at.bar('trim', (0.0, 0.012, 0.13), (0.0, 0.012, 0.19), 0.006, G.BLUE, n=4)                                   # the ribbon it hangs by


def trough(mesh, x, y, z, rng, soil=None, **_):
    """A stone trough full of water with a ring to tie a mule to, and the iron pump at its end: a post on the ground, its spout over the water, its handle at the back."""
    stop(mesh, x, y, z, 1.8, 0.6, soil=soil)
    stone, wall, high = tone(P['stone'], 0.85), 0.1, 0.5
    for u, v, long, deep in ((0.0, -0.25, 1.8, wall), (0.0, 0.25, 1.8, wall), (-0.85, 0.0, wall, 0.4), (0.85, 0.0, wall, 0.4)):
        box(mesh, 'stone', x + u, y + v, z, long, deep, high, stone, solid=False)
    at, iron = G.At(mesh, (x, y, z)), (0.24, 0.34, 0.32)
    at.box('stone', -0.8, 0.8, -0.2, 0.2, 0.0, high - 0.08, WATER)
    at.lathe('iron', 1.1, 0.0, ((0.13, 0.0), (0.13, 0.05), (0.075, 0.08), (0.075, 0.72), (0.10, 0.74), (0.10, 0.98), (0.03, 1.06), (0.0, 1.10)), iron, n=12)
    at.line('iron', ((1.05, 0.0, 0.84), (0.84, 0.0, 0.84), (0.76, 0.0, 0.78), (0.74, 0.0, 0.68)), 0.035, iron, n=8)
    at.line('iron', ((1.1, 0.0, 1.06), (1.24, 0.0, 1.10), (1.42, 0.0, 0.96), (1.50, 0.0, 0.70)), 0.018, iron, n=6)
    at.line('iron', [(-0.55 + 0.07 * math.sin(a), -0.29 - 0.01 * math.cos(a), 0.3 + 0.07 * math.cos(a)) for a in np.linspace(0.0, 2.0 * math.pi, 13)], 0.01, P['dark'], n=5)


def net_mender(mesh, x, y, z, rng, **_):
    """The net on the deck of the pier and the box its mender sits on. (A flat sheet as wide as the pier hid its planks and stood out past its edge.)"""
    G.heaped_net(mesh, (x - 0.05, y + 0.25, z), 0.0, (0.42, 0.72, 0.23), rng, G.TANNED, G.CORK)
    box(mesh, 'wood', x + 0.2, y - 0.8, z, 0.5, 0.5, 0.45, tone(P['wood'], 0.8), solid=False)


def stone_pile(mesh, x, y, z, rng, **_):
    """The mason's place at noon: a squared block on two battens, half cut, two finished ones set square on each other beside it, and his tools: a mallet and a chisel on the block, a bucket."""
    stop(mesh, x + 0.06, y, z, 1.75, 0.6)
    at, stone = G.At(mesh, (x, y, z), 0.12), P['stone']
    for u in (-0.62, -0.18):
        at.box('wood', u - 0.04, u + 0.04, -0.3, 0.3, 0.0, 0.08, tone(P['wood'], 0.9))
    at.box('stone', -0.78, -0.02, -0.25, 0.25, 0.08, 0.40, tone(stone, 0.92))
    at.box('stone', 0.24, 0.90, -0.24, 0.24, 0.0, 0.30, tone(stone, 0.86))
    at.sub(0.57, 0.0, 0.30, 0.09).box('stone', -0.32, 0.32, -0.22, 0.22, 0.004, 0.29, tone(stone, 0.95))
    at.bar('iron', (-0.62, -0.08, 0.415), (-0.40, -0.02, 0.415), 0.012, P['dark'])
    m = at.sub(-0.24, 0.05, 0.40, 0.7)
    m.bar('wood', (-0.05, 0.0, 0.05), (0.22, 0.0, 0.02), 0.014, tone(P['wood'], 1.15))
    m.box('wood', -0.10, -0.01, -0.07, 0.07, 0.0, 0.10, tone(P['wood'], 0.8))
    at.lathe('wood', 0.02, 0.48, ((0.10, 0.0), (0.13, 0.24), (0.115, 0.24), (0.11, 0.17), (0.0, 0.17)), tone(P['wood'], 0.95), n=12)
    at.line('iron', [(0.02 + 0.125 * math.cos(a), 0.48, 0.23 + 0.13 * math.sin(a)) for a in np.linspace(0.0, math.pi, 7)], 0.007, P['dark'], n=4)


def crates(mesh, x, y, z, rng, **_):
    """The apples of the fair (A): two open crates heaped with them, a third on one of the two, a cloth over its edge, some that rolled off. The three boxes are what stops the body."""
    at = G.At(mesh, (x, y, z))
    for u, w in ((-0.3, 0.0), (0.3, 0.0), (-0.3, 0.5)):
        with mesh.part('wood'), mesh.collider():
            mesh.box((x + u, y, z + w + 0.25), (0.55, 0.55, 0.5), 0.0, P['wood'])
        c = at.sub(u, 0.0, w, rng.uniform(-0.03, 0.03))
        G.open_crate(c, 0.53, 0.53, 0.42 if u > 0 or w else 0.48, G.shade(G.CRATE, rng), rng, slats=4)
        if u > 0 or w:
            G.heap(c, 0.48, 0.48, 0.39, 0.058, (G.APPLE, G.APPLE, (0.86, 0.36, 0.20)), rng, leaves=0.2, layers=1)
    edge = at.sub(-0.3, -0.28, 0.93)
    for j in range(8):                                                       # the cloth: in folds over the front of the upper crate
        a, b = -0.22 + 0.04 * j, -0.18 + 0.04 * j
        va, vb = -0.02 * (j % 2), -0.02 * ((j + 1) % 2)
        edge.quad('trim', (a, 0.2, 0.05), (b, 0.2, 0.05), (b, vb, 0.0), (a, va, 0.0), (G.BLUE, G.CREAM)[(j // 2) % 2])
        edge.quad('trim', (a, va, 0.0), (b, vb, 0.0), (b, vb - 0.02, -0.26 + 0.04 * (j % 3)), (a, va - 0.02, -0.26 + 0.04 * (j % 3)), (G.BLUE, G.CREAM)[(j // 2) % 2])
    for u, v in ((-0.12, 0.36), (0.66, 0.12), (0.74, -0.14)):                 # on the side of the square: before the crates its edge falls to the lane
        at.ball('flower', u, v, 0.045, (0.052, 0.052, 0.05), G.APPLE, n=8)


def on_wall(mesh, role, x, y, z, nrm, w, d, h, col, solid=False, e=0.0):
    """A box on the face of a wall: (x, y) is the point on the face, nrm its outward normal; the box is w wide along the wall, d deep (out of it), h high from z; its back is on the face."""
    nx, ny = nrm
    ang = math.atan2(nx, -ny)                                    # the long side along the wall
    cx, cy = x + nx * d / 2, y + ny * d / 2
    with mesh.part(role, solid):
        mesh.box((cx, cy, z + h / 2), (w, d, h), ang, col, e=e)


def shrine(mesh, x, y, z, rng, facing=(0.0, -1.0), pier=False, soil=None, **_):
    """A wayside shrine, one form on the whole island: a little house of pale stone, open to the front and pierced on both sides, under a gable of red tiles, a candle under glass and a cup of flowers in it. On a wall it stands
    on a bracket of stone; `pier`: no wall there is as high as it (dress), and it stands on a shaft of laid stone, down to the lowest ground under its corners (`soil(x, y)`).
    Rejected: a dark box on a grey post, which was taken for a meter or a letter box."""
    nx, ny = facing
    at = G.At(mesh, (x, y, z), math.atan2(nx, -ny))                                     # u along the wall, -v out of it
    pale, deep = tone(P['stone'], 1.06), 0.40
    if pier:
        foot = min([z] + [soil(x - ny * a + nx * o, y + nx * a + ny * o) - PIER_SUNK for a in (-0.26, 0.26) for o in (0.0, 0.42)])
        at.box('masonry', -0.26, 0.26, -0.42, 0.0, foot - z, 0.88, tone(P['stone'], 0.95))
        round_it = [(x - ny * a + nx * o, y + nx * a + ny * o) for a in np.linspace(-0.6, 0.6, 7) for o in np.linspace(-0.3, 0.7, 6)]
        with mesh.collider():                                                                            # one body for all of it, so high that nobody steps on its roof from the bank behind
            on_wall(mesh, 'stone', x, y, foot, facing, 0.76, 0.44, stop_top(z + 1.9, round_it, soil) - foot, P['stone'], solid=True)
    else:
        at.box('stone', -0.22, 0.22, -0.26, 0.0, 0.72, 0.88, tone(P['stone'], 0.95))
    at.box('stone', -0.38, 0.38, -deep - 0.06, 0.0, 0.88, 0.96, P['stone'])                      # the sill, the two cheeks, the back, the head
    for s in (-1, 1):
        cheek = sorted((s * 0.34, s * 0.25))                                                    # each with an opening, so that the candle is seen along the way from both sides
        for v0, v1, w0, w1 in ((-deep, 0.0, 0.96, 1.02), (-deep, 0.0, 1.38, 1.46), (-deep, -deep + 0.08, 1.02, 1.38), (-0.10, 0.0, 1.02, 1.38)):
            at.box('stone', *cheek, v0, v1, w0, w1, pale)
    at.box('stone', -0.25, 0.25, -0.06, 0.0, 0.96, 1.46, (0.56, 0.42, 0.34))
    at.box('stone', -0.34, 0.34, -deep, 0.0, 1.46, 1.54, pale)
    tile = P['roof'][0]
    at.quad('stone', (-0.34, -deep, 1.54), (0.34, -deep, 1.54), (0.0, -deep, 1.76), (0.0, -deep, 1.76), pale)
    for s in (-1, 1):                                                                            # the two slopes of the roof, a slab each
        a, b = (s * 0.46, 1.50), (0.0, 1.80)
        for w, col in ((0.0, tile), (-0.045, tone(tile, 0.8))):
            q = [(a[0], -deep - 0.08, a[1] + w), (a[0], 0.0, a[1] + w), (b[0], 0.0, b[1] + w), (b[0], -deep - 0.08, b[1] + w)]
            at.quad('roof', *(q if (s > 0) == (w == 0.0) else q[::-1]), col)
        q = [(a[0], -deep - 0.08, a[1] - 0.045), (b[0], -deep - 0.08, b[1] - 0.045), (b[0], -deep - 0.08, b[1]), (a[0], -deep - 0.08, a[1])]
        at.quad('roof', *(q if s < 0 else q[::-1]), tone(tile, 0.9))
        q = [(a[0], 0.0, a[1] - 0.045), (a[0], -deep - 0.08, a[1] - 0.045), (a[0], -deep - 0.08, a[1]), (a[0], 0.0, a[1])]
        at.quad('roof', *(q if s < 0 else q[::-1]), tone(tile, 0.9))
    iron, lamp = spec.STREET_LAMP['iron'], at.sub(SHRINE_LAMP[1], -SHRINE_LAMP[0], 0.96)                            # the candle stands under glass, in a small lantern of the pattern of the street's (spec.STREET_LAMP)
    lamp.lathe('iron', 0.0, 0.0, ((0.085, 0.0), (0.085, 0.02), (0.06, 0.035)), iron, n=6)
    lamp.lathe('lit', 0.0, 0.0, ((0.055, 0.035), (0.072, 0.22)), WARM, n=6)
    lamp.lathe('iron', 0.0, 0.0, ((0.092, 0.22), (0.092, 0.235), (0.045, 0.285), (0.022, 0.30), (0.0, 0.33)), iron, n=6)
    for k in range(6):
        c, s = math.cos(math.pi * k / 3), math.sin(math.pi * k / 3)
        lamp.bar('iron', (0.058 * c, 0.058 * s, 0.03), (0.075 * c, 0.075 * s, 0.225), 0.006, iron, n=4)
    at.lathe('trim', -0.14, -0.22, ((0.03, 0.96), (0.045, 1.04), (0.0, 1.04)), G.GLAZE[0], n=8)
    G.bouquet(at.sub(-0.14, -0.22, 1.0), 0.07, G.BLOOMS[int(rng.integers(4))], rng)


def ledger_desk(mesh, x, y, z, rng, ang=0.0, **_):      # (the keyword against_wall of the table goes to **_)
    """The counter of the market hall, its front to -v: a thick top of three boards that stands out over a front of upright boards in a frame, the board at the edge pale where hands and
    crates have rubbed it, the foot dark from shoes; on it the ledgers, one open. Rejected: one bare box, which read as a stand-in."""
    at, wood = G.At(mesh, (x, y, z), ang), tone(P['wood'], 0.85)
    with mesh.part('wood'), mesh.collider():
        mesh.box((x, y, z + 0.475), (2.0, 0.7, 0.95), ang, wood)
    at.box('wood', -0.96, 0.96, -0.26, 0.34, 0.0, 0.88, tone(wood, 0.7))                          # the dark body behind the boards
    for v0, v1, f in ((-0.35, -0.13, 1.22), (-0.125, 0.105, 1.0), (0.11, 0.35, 0.95)):
        at.box('wood', -1.03, 1.03, v0, v1, 0.88, 0.95, tone(wood, f))
    for k in range(6):
        u = -0.9 + 0.3 * k
        at.box('wood', u + 0.005, u + 0.295, -0.285, -0.26, 0.12, 0.80, tone(wood, (0.94, 1.02, 0.98)[k % 3]))
    for u0, u1, w0, w1, f in ((-1.0, -0.9, 0.0, 0.88, 0.86), (0.9, 1.0, 0.0, 0.88, 0.86), (-0.9, 0.9, 0.80, 0.88, 0.86), (-0.9, 0.9, 0.0, 0.12, 0.62)):
        at.box('wood', u0, u1, -0.31, -0.26, w0, w1, tone(wood, f))
    paper, cover = (0.90, 0.86, 0.74), ((0.42, 0.20, 0.16), (0.20, 0.30, 0.36))
    for k, (u, high) in enumerate(((0.62, 0.0), (0.60, 0.055))):                                   # two shut ones, and the open one before the stool of the clerk
        at.box('cloth', u - 0.15, u + 0.15, -0.10, 0.12, 0.95 + high, 1.0 + high, cover[k])
    at.box('cloth', -0.34, 0.24, -0.24, 0.14, 0.95, 0.962, cover[0])
    for u0, u1 in ((-0.32, -0.055), (-0.045, 0.22)):
        at.box('plaster', u0, u1, -0.22, 0.12, 0.962, 0.985, paper)
    scales = at.sub(-0.68, 0.04, 0.95)                                                             # the scales of the market: a foot, a post, the beam, a pan on each side, one lower
    scales.lathe('trim', 0.0, 0.0, ((0.10, 0.0), (0.10, 0.02), (0.03, 0.04), (0.016, 0.08), (0.016, 0.44), (0.028, 0.46), (0.0, 0.49)), furniture.BRASS, n=18)
    scales.bar('trim', (-0.20, 0.0, 0.41), (0.20, 0.0, 0.45), 0.012, furniture.BRASS, n=8)
    for u, w in ((-0.20, 0.41), (0.20, 0.45)):
        for a in (0.5, 2.6, 4.7):
            scales.bar('iron', (u, 0.0, w), (u + 0.085 * math.cos(a), 0.085 * math.sin(a), w - 0.26), 0.0025, furniture.IRON, n=4)
        scales.lathe('trim', u, 0.0, ((0.0, w - 0.285), (0.06, w - 0.28), (0.095, w - 0.255), (0.088, w - 0.255), (0.0, w - 0.272)), furniture.BRASS, n=18)
    for a in (0.3, 2.4, 4.5):                                                                      # apples on the lower pan
        scales.lathe('trim', -0.20 + 0.042 * math.cos(a), 0.042 * math.sin(a), ((0.0, 0.135), (0.026, 0.142), (0.037, 0.166), (0.028, 0.192), (0.0, 0.198)), (0.72, 0.24, 0.16), n=12)


def sign(mesh, x, y, z, rng, facing=(0.0, -1.0), **_):
    """A shop sign on a bracket from a wall: an iron arm out of the face, a board hung from its end."""
    on_wall(mesh, 'iron', x, y, z + 2.3, facing, 0.06, 0.9, 0.06, P['dark'])
    on_wall(mesh, 'wood', x + facing[0] * 0.8, y + facing[1] * 0.8, z + 1.6, facing, 0.9, 0.05, 0.55, tone(P['wood'], 0.7))


def ladders_baskets(mesh, x, y, z, rng, **_):
    """A ladder and three baskets: the ladder stands leaning, its feet on the floor."""
    with mesh.part('wood', False):
        col = tone(P['wood'], 0.8)
        for sy in (-0.22, 0.22):                                                           # the two rails, from the floor up and over
            mesh.tube((x - 1.25, y + sy, z), (x - 0.6, y + sy, z + 2.3), 0.035, 0.03, col, n=4)
        for k in range(1, 7):                                                             # the rungs
            f = k / 7.0
            mesh.tube((x - 1.25 + 0.65 * f, y - 0.22, z + 2.3 * f), (x - 1.25 + 0.65 * f, y + 0.22, z + 2.3 * f), 0.02, 0.02, col, n=4)
    for k in range(3):
        post(mesh, 'wood', x + 0.5 * k, y + 0.6, z, 0.4, 0.22, (0.66, 0.54, 0.34), solid=False)


def well(mesh, x, y, z, rng, soil=None, **_):
    """A well in a court: a round wall under a coping, the dark water in it, two posts with a roof of tiles over the windlass, a bucket on its rope and another on the coping."""
    round_it = [(x + r * math.cos(a), y + r * math.sin(a)) for r in (0.8, 1.0) for a in np.linspace(0.0, 2.0 * math.pi, 16, endpoint=False)]
    with mesh.part('stone'), mesh.collider():
        mesh.cyl((x, y), 0.8, 0.8, z, stop_top(z, round_it, soil), P['stone'], n=12)
    at, wood, tile = G.At(mesh, (x, y, z)), tone(P['wood'], 0.95), P['roof'][0]
    at.lathe('masonry', 0.0, 0.0, ((0.80, -0.2), (0.78, 0.74)), tone(P['stone'], 0.95), n=20)
    at.lathe('stone', 0.0, 0.0, ((0.78, 0.74), (0.86, 0.74), (0.86, 0.85), (0.56, 0.85), (0.56, 0.35)), P['stone'], n=20)
    at.lathe('stone', 0.0, 0.0, ((0.56, 0.35), (0.0, 0.35)), (0.10, 0.15, 0.17), n=20)
    for s in (-1, 1):
        at.box('wood', s * 0.70 - 0.05, s * 0.70 + 0.05, -0.05, 0.05, 0.85, 2.25, wood)
        for w, col in ((0.0, tile), (-0.05, tone(tile, 0.8))):                                       # the roof's two slopes, over and under
            q = [(-0.95, s * 0.62, 2.12 + w), (0.95, s * 0.62, 2.12 + w), (0.95, 0.0, 2.5 + w), (-0.95, 0.0, 2.5 + w)]
            at.quad('roof', *(q if (s < 0) == (w == 0.0) else q[::-1]), col)
        q = [(-0.95, s * 0.62, 2.07), (0.95, s * 0.62, 2.07), (0.95, s * 0.62, 2.12), (-0.95, s * 0.62, 2.12)]
        at.quad('wood', *(q if s < 0 else q[::-1]), tone(wood, 0.8))
        for e in (-1, 1):
            at.bar('wood', (e * 0.70, 0.0, 2.38), (e * 0.70, s * 0.5, 2.10), 0.03, wood)
    at.bar('wood', (-0.72, 0.0, 1.72), (0.72, 0.0, 1.72), 0.055, tone(wood, 1.1), n=9)
    at.line('iron', ((0.72, 0.0, 1.72), (0.86, 0.0, 1.72), (0.86, 0.0, 1.48), (0.98, 0.0, 1.48)), 0.014, P['dark'])
    at.bar('cloth', (0.0, 0.0, 1.70), (0.0, 0.0, 1.28), 0.012, (0.62, 0.54, 0.40), n=4)
    for u, v, w in ((0.0, 0.0, 0.98), (-0.45, -0.54, 0.85)):
        at.lathe('wood', u, v, ((0.0, w), (0.10, w), (0.135, w + 0.24), (0.12, w + 0.24), (0.115, w + 0.19), (0.0, w + 0.19)), tone(wood, 1.15), n=12)
        at.line('iron', [(u + 0.13 * math.cos(a), v, w + 0.22 + 0.12 * math.sin(a)) for a in np.linspace(0.0, math.pi, 7)], 0.007, P['dark'], n=4)


def beehives(mesh, x, y, z, rng, **_):
    """Three straw hives on a stone bench."""
    box(mesh, 'stone', x, y, z, 2.4, 0.6, 0.45, tone(P['stone'], 0.9))
    for k in range(3):
        with mesh.part('wood', False):
            mesh.cyl((x - 0.8 + 0.8 * k, y), 0.3, 0.12, z + 0.45, z + 0.95, (0.84, 0.7, 0.36), n=8, capcol=(0.8, 0.66, 0.34))


def oilskins(mesh, x, y, z, rng, ang=0.0, **_):
    """The keeper's oilskins on their pegs in the ground room of the lighthouse, `ang` the way along the wall: two of four hang there, yellow and wet, his boots under them. The
    board fits on one flat side of the wall."""
    at = G.At(mesh, (x, y, z), ang)
    us = (-0.46, -0.12, 0.22, 0.46)
    furniture.pegs(at.sub(0.0, 0.0, 1.72), [(u, 0.0) for u in us])
    for u, col in ((us[0], (0.68, 0.50, 0.10)), (us[1], (0.62, 0.45, 0.10))):
        furniture.coat(at.sub(u, -0.075, 1.72), 1.02, 0.52, col, 'trim')
    furniture.boots(at.sub(us[3] - 0.10, -0.20, 0.0), (0.20, 0.23, 0.25), 1.1)


def lamp_bench(mesh, x, y, z, rng, ang=0.0, **_):
    """The keeper's work bench, its back to `ang` + 90 degrees: a hand lamp taken apart to be cleaned, the lantern he works by, folded rags; the cans of oil stand under it, his stool is pushed back."""
    at = G.At(mesh, (x, y, z), ang)
    with mesh.part('wood'), mesh.collider():
        mesh.box((x, y, z + 0.43), (1.7, 0.62, 0.86), ang, P['wood'])
    brass, top = furniture.BRASS, 0.86
    furniture.table(at, 1.7, 0.62, top)
    furniture.stool(at.sub(0.42, -0.72, 0.0))
    body = at.sub(-0.12, -0.06, top)                                                     # the lamp: its bowl, the burner, and the glass laid beside it on a rag
    body.lathe('trim', 0.0, 0.0, ((0.075, 0.0), (0.08, 0.012), (0.03, 0.03), (0.026, 0.07), (0.085, 0.11), (0.09, 0.15), (0.05, 0.185), (0.034, 0.19), (0.034, 0.215), (0.0, 0.215)), brass, n=20)
    at.box('cloth', 0.10, 0.52, -0.20, 0.10, top, top + 0.008, (0.66, 0.62, 0.52))
    at.bar('trim', (0.18, -0.05, top + 0.045), (0.42, -0.05, top + 0.045), 0.036, (0.74, 0.80, 0.78), n=14, r1=0.026)
    at.lathe('trim', 0.44, 0.03, ((0.034, top + 0.008), (0.040, top + 0.03), (0.022, top + 0.045), (0.0, top + 0.045)), brass, n=14)
    G.cloth_pile(at.sub(0.70, 0.12, top, 0.15), 0.24, 0.18, ((0.62, 0.30, 0.24), (0.70, 0.66, 0.56), (0.36, 0.46, 0.52)))
    lan = at.sub(-0.62, 0.05, top)                                                       # the storm lantern that burns
    lan.lathe('iron', 0.0, 0.0, ((0.075, 0.0), (0.08, 0.05), (0.05, 0.065), (0.05, 0.075), (0.0, 0.075)), furniture.IRON, n=16)
    lan.lathe('lit', 0.0, 0.0, ((0.045, 0.075), (0.062, 0.12), (0.055, 0.17), (0.036, 0.20)), WARM, n=16)
    lan.lathe('iron', 0.0, 0.0, ((0.05, 0.20), (0.058, 0.21), (0.03, 0.245), (0.0, 0.25)), furniture.IRON, n=16)
    lan.line('iron', [(0.075 * math.cos(t), 0.0, 0.10 + 0.21 * math.sin(t)) for t in (math.pi * k / 10 for k in range(11))], 0.005, furniture.IRON)
    at.box('wood', -0.52, 0.52, 0.14, 0.40, 1.42, 1.45, furniture.OAK.board)                # over it a board with the spare glasses
    for u in (-0.36, 0.36):
        at.box('wood', u - 0.018, u + 0.018, 0.18, 0.40, 1.28, 1.42, furniture.OAK.frame)
    for u, r in ((-0.34, 0.075), (-0.12, 0.06), (0.06, 0.06)):
        at.lathe('trim', u, 0.27, ((0.55 * r, 1.45), (r, 1.45 + r), (0.95 * r, 1.45 + 1.5 * r), (0.45 * r, 1.45 + 3.0 * r), (0.45 * r, 1.45 + 4.2 * r), (0.0, 1.45 + 4.0 * r)), (0.70, 0.78, 0.76), n=16)
    G.cloth_pile(at.sub(0.33, 0.27, 1.45), 0.22, 0.17, ((0.70, 0.66, 0.56), (0.62, 0.30, 0.24)))
    for u, r, high, col in ((-0.52, 0.12, 0.34, brass), (-0.24, 0.105, 0.28, (0.24, 0.36, 0.38)), (0.02, 0.105, 0.28, (0.24, 0.36, 0.38))):      # the cans
        can = at.sub(u, 0.06, 0.0)
        can.lathe('trim', 0.0, 0.0, ((r, 0.0), (r, high), (0.35 * r, high + 0.07), (0.30 * r, high + 0.10), (0.0, high + 0.10)), col, n=18)
        can.bar('trim', (0.5 * r, -0.03, high + 0.02), (1.15 * r, -0.09, high + 0.13), 0.012, col, n=6, r1=0.007)


PEW_OAK = (0.66, 0.47, 0.29)


def pews(mesh, x, y, z, rng, **_):
    """The pews of the nave (spec.PEWS): rows across it that face the altar in the west, on both sides of the aisle of the door's line; each a seat on
    its ends and a back, of light oak: in the brown
    of the doors they lay as one dark mass across the nave at noon."""
    w = spec.PEWS
    c, wall = spec.CHURCH, spec.CHURCH['wall']
    y_s, y_n = c['c'][1] - c['d'] / 2 + wall + w['clear'], c['c'][1] + c['d'] / 2 - wall - w['clear']
    for cx in w['rows']:
        for a0, a1 in ((y_s, w['aisle'][0]), (w['aisle'][1], y_n)):
            cy, long = (a0 + a1) / 2, a1 - a0
            stop(mesh, cx + 0.02, cy, z, w['deep'] + 0.12, long)
            box(mesh, 'wood', cx, cy, z + w['seat'] - 0.3, w['deep'], long, 0.3, PEW_OAK, solid=False)
            box(mesh, 'wood', cx + w['deep'] / 2, cy, z, 0.08, long, w['back'], tone(PEW_OAK, 0.93), solid=False)
            for end in (-1, 1):
                box(mesh, 'wood', cx + 0.02, cy + end * (long / 2 - 0.04), z, w['deep'] + 0.12, 0.08, w['back'] - 0.2, tone(PEW_OAK, 0.86), solid=False)


def altar(mesh, x, y, z, rng, **_):
    box(mesh, 'stone', x, y, z, 0.9, 2.0, 1.0, tone(P['stone'], 0.95))
    box(mesh, 'cloth', x, y, z + 1.0, 1.0, 2.1, 0.04, (0.88, 0.84, 0.76), solid=False)
    box(mesh, 'wood', x - 0.3, y, z + 1.04, 0.06, 0.06, 0.6, tone(P['wood'], 0.7), solid=False)       # a small cross standing on the cloth
    box(mesh, 'wood', x - 0.3, y, z + 1.44, 0.06, 0.3, 0.06, tone(P['wood'], 0.7), solid=False)


def tally(mesh, x, y, z, rng, facing=(0.0, -1.0), **_):
    """The ringer's tally on the wall of the tower, cut by hand: four strokes and a fifth across them, each a little longer, shorter or more aslant than the last; the last row stops at
    three. Rejected: thirty equal upright bars, which read as the slots of a vent."""
    ax, ay = -facing[1], facing[0]
    at = G.At(mesh, (x, y, z), math.atan2(ay, ax))
    out, ink = (1.0 if at.pt(0.0, 1.0, 0.0)[0] * facing[0] + at.pt(0.0, 1.0, 0.0)[1] * facing[1] > x * facing[0] + y * facing[1] else -1.0), (0.24, 0.19, 0.16)
    for r in range(3):
        for five in range(3 if r < 2 else 2):
            u0, w0 = 0.42 * five + rng.uniform(-0.02, 0.02), 1.40 + 0.21 * r
            left = 3 if (r, five) == (2, 1) else 4
            for k in range(left):
                u, lean = u0 + 0.055 * k + rng.uniform(-0.006, 0.006), rng.uniform(-0.014, 0.014)
                at.bar('plaster', (u, 0.004 * out, w0 + rng.uniform(-0.012, 0.012)), (u + lean, 0.004 * out, w0 + rng.uniform(0.115, 0.145)), 0.008, ink, n=5)
            if left == 4:
                at.bar('plaster', (u0 - 0.035, 0.008 * out, w0 + rng.uniform(0.02, 0.04)), (u0 + 0.20, 0.008 * out, w0 + rng.uniform(0.09, 0.12)), 0.008, ink, n=5)


def candles(mesh, x, y, z, rng, facing=(0.0, -1.0), pier=False, **_):
    """Candles in their dishes, burned down unevenly, in groups on a ledge on a wall (a stone ledge on the face, 0.15 m deep), its middle at (x, y).
    `pier`: no wall there is as high as the ledge (dress): 'floor', the ledge is the top of a low stone bench from the floor; 'top', their floor is the top of
    a wall: they stand on it."""
    ax, ay = -facing[1], facing[0]
    up = 0.0 if pier == 'top' else 0.9                                  # on the top of a wall they stand on its stone, with no ledge
    if pier == 'floor':
        on_wall(mesh, 'stone', x, y, z, facing, 1.7, 0.18, 0.85, tone(P['stone'], 0.8))
    if pier != 'top':
        on_wall(mesh, 'stone', x, y, z + 0.85, facing, 1.8, 0.2, 0.05, tone(P['stone'], 0.9))
    at = G.At(mesh, (x + facing[0] * 0.09 - ax * 0.7, y + facing[1] * 0.09 - ay * 0.7, z + up), math.atan2(ay, ax))
    for u, v, r, high in ((0.0, 0.0, 0.035, 0.16), (0.11, 0.03, 0.03, 0.09), (0.36, -0.01, 0.04, 0.2), (0.47, 0.03, 0.03, 0.12), (0.57, -0.02, 0.035, 0.06), (0.95, 0.0, 0.035, 0.13), (1.07, 0.02, 0.03, 0.07)):
        at.lathe('iron', u, v, ((r + 0.025, 0.0), (r + 0.03, 0.012), (0.0, 0.012)), P['dark'], n=10)
        at.lathe('plaster', u, v, ((r, 0.012), (0.95 * r, high), (0.5 * r, high - 0.008), (0.0, high - 0.008)), (0.93, 0.89, 0.78), n=10)
        at.line('iron', [(u, v, high - 0.01), (u + 0.004, v, high + 0.018)], 0.003, P['dark'], n=4)


BUILDERS = {k: v for k, v in dict(well=well, beehives=beehives, oilskins=oilskins, lamp_bench=lamp_bench, pews=pews, altar=altar, tally=tally, candles=candles, table_supper=table_supper, planters=planters,
                                  paper_lanterns=paper_lanterns, mole_lamp=mole_lamp, lamp_stand=lamp_stand, stall=stall, stall_wreck=stall_wreck, barrel_down=barrel_down, barrels=barrels,
                                  rings=rings, rope_coil=rope_coil, cradle=cradle, cat_saucer=cat_saucer, bench=bench, garland_bench=garland_bench, pew_garlands=pew_garlands, trough=trough, net_mender=net_mender, stone_pile=stone_pile, crates=crates,
                                  shrine=shrine, ledger_desk=ledger_desk, sign=sign, ladders_baskets=ladders_baskets).items()}

SHRINE_LAMP = (0.23, 0.05)          # UNITS: metres: where the lantern of a shrine stands: out of the wall, along it
# the scenes that carry a light: prop -> (height, range, intensity)
LIT = dict(candles=(1.1, 5.0, 5.0), table_supper=(1.75, 10.0, 4.9), lamp_bench=(1.75, 10.0, 4.9), shrine=(1.1, 5.0, 6.0), mole_lamp=(2.9, 12.0, 14.0))


# How a prop is held (the cure for things that float: where a prop is, is decided by what holds it, not by a number):
#   STAND  stands on a floor: a bench, a barrel, a table, a well (the floor under its place, `ground`)
#   WALL   hangs on a wall: a niche, a shrine, a sign, a tally, a lamp bracket: it is put on the face of the nearest wall (a building's outline, within 1.5 m of its place),
#          its back against the wall, turned to face out, at the height of its place over the floor that is at the foot of that wall; with no wall in reach it is not made (and the plan fails)
STAND, WALL = 'stand', 'wall'
PIER_SUNK = 0.1                    # UNITS: metres: how far the pier of a shrine goes into the lowest ground under it
PIER = ('shrine', 'candles')       # what stands on a stone pier of its own where no wall is as high as it: a wayside shrine, a ledge of candles
MOUNT = dict(shrine=WALL, sign=WALL, tally=WALL, candles=WALL)


def snap_to_wall(x, y, walls, reach=1.5):
    """(x, y, nx, ny, d): the point on the outline of the nearest building to (x, y), the outward normal there, and the distance to it; None when there is no wall within `reach` metres.
    `walls` is a list of shapely polygons (the footprints of the buildings and the towers)."""
    from shapely.geometry import Point
    from shapely.ops import nearest_points
    best = None
    pt = Point(x, y)
    for poly in walls:
        d = poly.exterior.distance(pt)
        if d <= reach and (best is None or d < best[0]):
            best = (d, poly)
    if best is None:
        return None
    d, poly = best
    q = nearest_points(poly.exterior, pt)[0]
    c = poly.centroid
    n = np.array([q.x - c.x, q.y - c.y])
    # the normal of the edge that the point is on (not the direction from the centre: a long wall near a corner would lean): the two outline points either side of q
    ring = np.array(poly.exterior.coords)[:-1]
    k = int(np.argmin([LineString_dist(ring[i], ring[(i + 1) % len(ring)], q.x, q.y) for i in range(len(ring))]))
    e = ring[(k + 1) % len(ring)] - ring[k]
    nrm = np.array([e[1], -e[0]]); nrm = nrm / max(np.linalg.norm(nrm), 1e-9)
    if nrm @ n < 0:
        nrm = -nrm
    return float(q.x), float(q.y), float(nrm[0]), float(nrm[1]), float(d)


def LineString_dist(a, b, x, y):
    ab = b - a
    t = np.clip(((np.array([x, y]) - a) @ ab) / max(ab @ ab, 1e-12), 0.0, 1.0)
    return float(np.hypot(*(a + ab * t - np.array([x, y]))))


def dress(mesh, finds, ground, walls=(), seed=40, faces=None, herbs=None, soil=None, by_moment=None):
    """Every scene of the island (the finds in A, and those of the night that are there alone), each with its own generator, so that a change to one leaves the others as they were.

    A scene is held in one of two ways (MOUNT): it stands on a floor or it hangs on a wall. `ground(x, y, z)` is (x, y, z) of the nearest floor of the
    world (within 1.6 m of the place of the table, within spec.FIND_REACH of the height of what holds it, finds.settle); `walls` are the outlines of the buildings; `soil(x, y)` is the height of the drawn ground. A prop that has nothing to be held by is not made,
    and the name goes into the list that is returned, which the checks hold empty: a prop in the air or in the ground was the fault of 24 of 83, and a niche 2 to 5 m
    from the nearest wall, in the air, was most of what the author saw (the table of finds gave the place in the lane, and a lane has no wall at its centre).
    """
    homeless = []
    herbs = [] if herbs is None else herbs                                    # what grows in the pots of the scenes (planters)
    hang = spec.HANG

    def drawn(sn, h):
        """The mount `sn` (x, y, nx, ny) at height h, on the face that is drawn there (drawn.Faces): the plan's outline is the collider's, and a
        wall that a piece of art draws stands a little behind it. None when nothing is drawn there."""
        if faces is None:
            return sn[:4]
        at = faces.on_wall(sn[0], sn[1], h, (sn[2], sn[3]), hang['out'], hang['reach'])
        return None if at is None else (at[0], at[1], sn[2], sn[3])
    for f in finds:
        if not f.prop or ('A' not in f.moments and not f.alone):
            continue
        how = MOUNT.get(f.prop, STAND)
        at = ground(f.xy[0], f.xy[1], f.z)
        if at is None:
            homeless.append(f.id)
            continue
        x, y, z = at
        args = dict(f.args)
        if how == WALL:
            face = args.pop('face', None)                                    # the way a pier looks that stands free, its back `free` m behind the place of the table (the edge of a road)
            sn = None if face else snap_to_wall(x, y, walls, reach=args.pop('reach', 1.6))
            plan_sn = sn
            sn = sn and drawn(sn, z + args.get('up', hang['at'].get(f.prop, 1.5)))
            if sn is None and f.prop in PIER:                                # no wall as high as it: it stands on a pier of its own, against the low wall if there is one
                low = plan_sn and drawn(plan_sn, z + hang['low'])
                top = None if low else plan_sn and drawn(plan_sn, z - hang['low'])   # its floor is the top of the wall itself (the cemetery's): it stands on it
                if top:
                    sn = (top[0] - top[2] * hang['in'], top[1] - top[3] * hang['in'], top[2], top[3])
                else:
                    sn = low or (x, y) + (tuple(plan_sn[2:4]) if plan_sn else (0.0, -1.0))
                    if face:
                        sn = (x - face[0] * hang['free'], y - face[1] * hang['free'], *face)
                args['pier'] = 'top' if top else 'floor'
            if sn is None:
                homeless.append(f.id + ' (no wall)')
                continue
            x, y = sn[0] + sn[2] * 0.03, sn[1] + sn[3] * 0.03
            args['facing'] = (sn[2], sn[3])                                  # the outward normal: the prop faces away from the wall
        mesh.mark('prop', f.id, x, y, z)
        args['herbs'], args['soil'] = herbs, soil
        into = by_moment[f.moments] if by_moment is not None and f.alone else mesh      # a mesh of the moment the find is in (world.Shared.by_moment)
        BUILDERS[f.prop](into, x, y, z, np.random.default_rng(seed + zlib.crc32(f.id.encode())), **args)   # by the name, not the place in the list: a new find shifts no other prop
    return homeless


def room_lamps(mesh, finds, faces):
    """The lamps of the rooms (spec.ROOM_LAMPS) and of the key buildings' doors (spec.DOOR_LAMPS): each a chain from the ceiling drawn over its place (a ray up: island/drawn.py), an iron cage
    and its lit glass. ((x, y, z, name) of the light for each that hangs, the names of those with no ceiling). The rooms had no lamp of their own:
    a room 5 to 18 m from the nearest light read as a box (the author's review, 2026-12-14)."""
    R = spec.ROOM_LAMPS
    by = {f.id: f for f in finds}
    hung, none = [], []
    for name, at, (dx, dy) in R['rooms']:
        x, y, floor = (dx, dy, spec.FLOORS[at]) if at in spec.FLOORS else (by[at].xy[0] + dx, by[at].xy[1] + dy, by[at].z)
        up = faces.first((x, y, floor + 1.0), (0.0, 0.0, 1.0), R['reach'])
        if up is None:
            none.append('%s lamp (no ceiling)' % name)
            continue
        top = floor + 1.0 + up
        z = min(floor + R['hang'], top - R['drop'])
        if z < floor + R['clear']:
            none.append('%s lamp (the ceiling is too low)' % name)
            continue
        with mesh.part('iron', False):
            mesh.box((x, y, (z + 0.3 + top) / 2), (0.025, 0.025, top - z - 0.3), 0.0, P['dark'])          # the chain, from the ceiling
        lantern(mesh, x, y, z)
        hung.append((x, y, z + 0.14, name))
    D = spec.DOOR_LAMPS
    for name, at, (dx, dy), (nx, ny) in D['doors']:                         # the pair at a key building's door, each on its bracket from the drawn wall
        z = by[at].z + D['height']
        for side in (-1, 1):
            px, py = dx - ny * side * D['aside'], dy + nx * side * D['aside']
            wall = faces.on_wall(px, py, z + 0.3, (nx, ny), D['out'], D['reach'])
            if wall is None:
                none.append('%s lantern (no wall)' % name)
                continue
            x, y = wall[0] + nx * D['arm'], wall[1] + ny * D['arm']
            with mesh.part('iron', False):
                mesh.box(((wall[0] + x) / 2, (wall[1] + y) / 2, z + 0.34), (D['arm'] + 0.06 if nx else 0.03, D['arm'] + 0.06 if ny else 0.03, 0.03), 0.0, P['dark'])
            lantern(mesh, x, y, z)
            hung.append((x, y, z + 0.14, name))
    return hung, none


def lantern(mesh, x, y, z):
    """An iron cage with its glass, hung with its foot at z: a cap, a foot, four bars; the glass shines."""
    with mesh.part('iron', False):
        mesh.box((x, y, z + 0.29), (0.2, 0.2, 0.03), 0.0, P['dark'])
        mesh.box((x, y, z + 0.01), (0.16, 0.16, 0.03), 0.0, P['dark'])
        for sx, sy in ((-1, -1), (-1, 1), (1, -1), (1, 1)):
            mesh.box((x + sx * 0.075, y + sy * 0.075, z + 0.15), (0.02, 0.02, 0.27), 0.0, P['dark'])
    glow(mesh, x, y, z + 0.08, 0.12)


def room_lights(hung):
    """The lights of the rooms' lamps as the town file has them, from what hangs (world.Shared.room_lamps): (x, y, z, range, intensity, flicker,
    the nights it is dark: spec.LAMP_NIGHTS), one for each lamp."""
    R = spec.ROOM_LAMPS
    return [(x, y, z, R['range'], R['intensity'], 0.08, () if name in spec.LAMP_NIGHTS['storm_lit'] else ('storm',)) for x, y, z, name in hung]


def scene_lamps(finds, marks):
    """The lights of the scenes, as the town file has them: (x, y, z, range, intensity, flicker, the nights it is dark); their colour is the palette's accent. A light is where its scene was
    put (`marks`, world.Shared.marks: the props as dress mounted them), not at the place of the table: a candle on a wall is lit on that wall."""
    at = {key: (x, y, z) for kind, key, x, y, z in marks if kind == 'prop'}
    out = []
    for f in finds:
        if f.prop in LIT and f.id in at and f.args.get('candle', True):
            x, y, z = at[f.id]
            h, r, i = LIT[f.prop]
            if f.prop == 'shrine':                                               # in its lantern, which stands this far out of the wall (shrine)
                (fx, fy), out_of, along = f.args['face'], *SHRINE_LAMP
                x, y = x + fx * out_of - fy * along, y + fy * out_of + fx * along
            out.append((x, y, z + h, r, i, 0.12, f.args.get('dark', () if f.prop in spec.LAMP_NIGHTS['storm_lit'] else ('storm',))))
    return out


def read_things(walls, finds_):
    """The marks of the table of finds (island/finds.py) that are read: a clue, a reward or a mark with a line of its own, as things of the town file.

    A mark with a look (its `look`, island/parts/looks.py MOUNTS) is held as a prop is: a tablet on the face of the nearest of `walls` (world.wall_faces) within looks.WALL_REACH,
    turned to the reader (inside a room, on the inner face of its wall), at the height of a hand; a thing that lies or stands on the floor of its place. A tablet with no wall in reach stops the build, as a prop with nothing
    to hold it does. The handle stays where the table puts it: in front of the wall, where the body stands to read."""
    out = []
    for f in finds_:
        if not f.read:
            continue
        x, y = f.xy
        z = f.z
        look = f.args.get('look', '')
        if look:
            how, half = looks.MOUNTS[look]
            if how == 'wall':
                sn = snap_to_wall(x, y, walls, reach=looks.WALL_REACH)
                if sn is None:
                    raise SystemExit('the mark %r has no wall within %.1f m to hang on (island/finds.py)' % (f.id, looks.WALL_REACH))
                qx, qy, nx, ny, d = sn
                if (x - qx) * nx + (y - qy) * ny < 0.0:            # the reader stands inside the outline (a room): the mark is on the inner face of the wall
                    nx, ny = -nx, -ny
                    step = min(looks.WALL_THICK, d - 0.2)
                    qx, qy = qx + nx * step, qy + ny * step
                proud = f.args.get('proud', 0.0)                    # metres that a pier stands out of the wall there
                at = (qx + nx * proud, qy + ny * proud, z + 1.1)    # a hand
                yaw = math.atan2(-nx, ny)                           # its +v, its face, toward the reader
            else:
                at, yaw = (x, y, z + half[2]), f.args.get('look_yaw', 0.0)
            boxes = [(0, m, 'mark', at, half, yaw, look) for m in ('A', 'B') if m in f.moments]
        else:
            boxes = [(0, m, 'mark', (x, y, z + 0.9), (0.16, 0.16, 0.05), 0.0) for m in ('A', 'B') if m in f.moments]
        out.append(dict(name=f.id, verb='read', handle=(x, y, z + 1.0), boxes=boxes, item=f.question, after=f.after, text=f.read))
    return out
