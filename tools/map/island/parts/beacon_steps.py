"""The stones of the stair round the lighthouse (docs/DESIGN.md 6.12): its treads, the flags of its landing and of its head, the slabs on its parapet and on the walls of the court, laid with the tools of the island's other stairs
(parts/flights.py). Drawn, not solid: the body walks the slope of parts/beacon.py. WHY a module of its own: Blender's Python, which the art is baked with, imports beacon.py and has no shapely.
"""
import math

import numpy as np
from shapely.geometry import Point

from .. import land as L, spec
from ..geo import seeded
from ..solids import beacon as S
from . import flights
from .stonework import Heap, Relief, along_row, corner_shade, footprint

B = spec.BEACON
KIND = {**L.STAIR_KIND['all'], **L.STAIR_KIND['beacon']}
WALL = {**L.STAIR_WALL['all'], **L.STAIR_WALL['beacon']}


def on_ring(r, deg):
    return np.array(S.tower_at(r, deg, 0.0)[:2])


def ring_treads():
    """The treads as wedges between the shaft (their left end) and the parapet, from the foot up; the last goes on as the head of the stair, level with the court."""
    s, rows = B['stair'], S.oil_treads()
    out = []
    for i, (a, b, z) in enumerate(rows):
        b = s['top'] + s['over'] if i + 1 == len(rows) else b
        out.append(flights.Tread(on_ring(s['bed'], a), on_ring(s['inner'], a), on_ring(s['bed'], b), on_ring(s['inner'], b), z, z + s['low'] / s['steps']))
    return out


def ring_flags(heap, a, b, outer, z, rng):
    """Flags in rings round the shaft from the azimuth a to b, out to the radius `outer(deg)`, over the dark of their joints."""
    bed, g = B['stair']['bed'], KIND['joint'] / 2
    turn = S.cuts(a, b)
    for p, q in zip(turn, turn[1:]):
        heap.face([(*on_ring(r, d), z - 0.02) for r, d in ((bed, p), (outer(p), p), (outer(q), q), (bed, q))], (0, 0, 1), 'joint', 1.0, [0.7] * 4)
    share = np.linspace(0.0, 1.0, 1 + int(round((outer(b) - bed) / np.mean(KIND['flag']))))
    kinks, before = [row[0] for row in (*B['stair']['wide'], *B['court'])], None
    for f0, f1 in zip(share, share[1:]):
        edge = lambda f, d: bed + (outer(d) - bed) * f
        mid = edge((f0 + f1) / 2, b)
        cuts = along_row(math.radians(b - a) * mid, KIND['flag'], rng, before)
        before = cuts
        for s0, s1 in zip(cuts, cuts[1:]):
            d0, d1 = (a + math.degrees(v / mid) for v in (s0 + g, s1 - g))
            turn = S.cuts(d0, d1, kinks)
            c = [*(on_ring(edge(f1, d) - g, d) for d in turn), *(on_ring(edge(f0, d) + g, d) for d in turn[::-1])]          # round the bend with the wall: straight sides left wedges between two rings
            flights.flag(heap, c, z + rng.uniform(-1, 0) * KIND['uneven'], KIND, float(flights.tones(rng, KIND)), rng, side=0.05)


def parapet_line():
    """The line of the parapet, from the shaft along the wall at the end of the landing and round to the post of the court, as a run of slabs."""
    s = B['stair']
    half = (s['r'] - s['inner']) / 2
    first = s['end'] + math.degrees(0.5 * S.END_WALL / s['r'])
    turn = S.cuts(first, s['top'] - 0.5, [s['foot'], *S.edges(), *(row[0] for row in s['wide'])])
    c = [on_ring(s['bed'], first), *(on_ring(S.outer(d) - half, d) for d in turn)]
    out = [np.array([math.cos(math.radians(d)), math.sin(math.radians(d))]) for d in turn]
    side = np.array([out[0][1], -out[0][0]])                                       # across the end wall, away from the landing
    n = [-side, -side - out[0], *(-v for v in out[1:])]                            # at the corner the cut of the joint goes across both
    tops = [S.line(d) + S.parapet_tops(d)[0] for d in turn]
    return flights.Run.along_line(c, n, [tops[0], *tops])


def court_lines():
    """The lines of the walls round the court, each as a run of slabs."""
    out, W = [], B['wall']
    for a, b, _foot in B['walls']:
        turn = S.cuts(a, b, [row[0] for row in B['court']])
        c = np.array([on_ring(S.value_at(B['court'], d) - W['thick'] / 2, d) for d in turn])
        u = np.array([flights.unit(v) for v in np.diff(c, axis=0)])
        u = np.array([flights.unit(v) for v in np.concatenate([u[:1], u[:-1] + u[1:], u[-1:]])])
        out.append(flights.Run.along_line(c, np.stack([-u[:, 1], u[:, 0]], 1), np.full(len(c), S.FLOOR + W['high'])))
    return out


def steps_of(t):
    """The stones: (triangles, normals, shades of the corners, family of each, tone of each), as flights.stairs_of."""
    s, heap, rng, rows = B['stair'], Heap(), seeded('stones of a stair', 'lighthouse'), ring_treads()
    within = lambda d: S.outer(d) - (s['r'] - s['inner'])
    held = [(True, True)] * len(rows)
    flights.stone_flight(heap, t, rows[:-1], held, KIND, rng)
    head = rows[-1]
    front = flights.Tread(head.a0, head.b0, head.at(0.0, KIND['border']), head.at(1.0, KIND['border']), head.top, head.below)
    flights.stone_flight(heap, t, [front], held, KIND, rng)
    first = S.oil_treads()[-1][0]
    first += (s['top'] + s['over'] - first) * KIND['border'] / head.deep
    wall = lambda d: within(d) if d < s['top'] else S.value_at(B['court'], d) - B['wall']['thick']
    ring_flags(heap, first, s['flags'], wall, S.FLOOR + L.FLAGGED['over'], rng)
    ring_flags(heap, s['end'] + math.degrees(S.END_WALL / s['r']), s['foot'] + 1.0, within, S.LOW, rng)
    run = parapet_line()
    flights.coping(heap, run, WALL, rng)
    for line in court_lines():
        flights.coping(heap, line, {**WALL, 'thick': B['wall']['thick'], 'cap': B['wall']['cap']}, rng)

    x, y = spec.LIGHTHOUSE
    relief = Relief(t, (x - 9.0, y - 9.0, x + 9.0, y + 9.0), L.STONE_SHADE['cell'])
    turn = S.cuts(s['end'], s['top'] + s['over'])
    for a, b in zip(turn, turn[1:]):
        relief.put(footprint(on_ring(s['bed'], a), on_ring(within(a), a), on_ring(within(b), b), on_ring(s['bed'], b)), S.LOW if b <= s['foot'] + 0.5 else S.FLOOR - 0.002, over=False)
    for tr in rows[:-1]:
        relief.put(footprint(tr.a0, tr.b0, tr.a1, tr.b1), tr.top - 0.002, over=False)
    relief.put(Point(x, y).buffer(spec.LIGHT['r0'] - 0.1), S.FLOOR + 10.0)
    for i in range(len(run.c) - 1):
        a, b, o = run.c[i], run.c[i + 1], (s['r'] - s['inner']) / 2
        relief.put(footprint(a - run.n[i] * o, a + run.n[i] * o, b + run.n[i + 1] * o, b - run.n[i + 1] * o), max(run.top[i], run.top[i + 1]))
    tris, normals, dims, family, tone = heap.arrays()
    print('stair of the lighthouse: %d treads, %d triangles' % (len(rows), len(tris)))
    return tris, normals, corner_shade(relief, tris, normals, dims), family, tone
