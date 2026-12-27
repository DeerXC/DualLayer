"""The wrecked boat of the storm night (docs/DESIGN.md 8.8): a fishing boat sunk by its stern before the quay, where the harbour's boats lie in the other night. It is
there in the night of a broken aerial only (town/__init__.py of_the_night).

It is one of the harbour's boats, built by the same hands (boats.py) and larger: heeled toward the quay, its planks broken in on that side, the mast snapped and
fallen over it with its sail. The hull is made level at the origin, u toward the bow, v to port, w up from the waterline, then turned and set down (`turned`);
the sail hangs into the water and is made there. The numbers are spec.WRECK's.
"""
import math

import numpy as np

from .. import fleet, spec
from ..mesh import P, Mesh
from .boats import FLOOR, Hull, POST, POSTS, STATIONS, row_faces, hull_section, lofted_hull, planks_inside, planks_outside, round_pole, rudder
from .blocks import tone

W = spec.WRECK
SCALE = {k: spec.BOAT[k] * W['scale'] for k in ('length', 'beam', 'depth', 'bow')}
HULL = Hull(0.0, 0.0, 0.0, fleet.YARD, SCALE)
LOOK = dict(fleet.BASE, seed=W['seed'], gone=W['hole'], **W['look'])
PLANK = tone(P['wood'], 0.9)
PLANK_THICK = 0.045


def turned(points, w=W):
    """Points (..., 3) of the own frame of the boat `w` (a dict as spec.WRECK) where it lies: the heel about its length, then the trim, then the heading."""
    heel, trim, head = (math.radians(w[k]) for k in ('heel', 'trim', 'heading'))
    about_u = np.array([[1, 0, 0], [0, math.cos(heel), -math.sin(heel)], [0, math.sin(heel), math.cos(heel)]])
    about_v = np.array([[math.cos(trim), 0, -math.sin(trim)], [0, 1, 0], [math.sin(trim), 0, math.cos(trim)]])
    about_w = np.array([[math.cos(head), -math.sin(head), 0], [math.sin(head), math.cos(head), 0], [0, 0, 1]])
    return np.asarray(points, float) @ (about_w @ about_v @ about_u).T + w['at']


def hole(m):
    """What is left where the planks are broken in: the ends of each strake, long and short, from both sides, as thick as a plank and torn across in teeth; behind them the keel, which held, and the ribs
    that stand on it, broken at their own heights."""
    s, i0, i1, broken = W['hole']
    t0, t1 = HULL.t[i0], HULL.t[i1]
    teeth = W['splinter']
    pale = tone(fleet.BARE, 1.1)                                        # the wood inside a torn plank
    face = lambda t, k: HULL.side(t, k, s, 0.012)
    back = lambda t, k: HULL.side(t, k, s, 0.012 - PLANK_THICK)

    def quad(points, col, turn):
        m.quad(*(points if turn else points[::-1]), col)
    for j, ends in zip(range(broken), W['ends']):
        ks = np.linspace(j + 0.03, j + 0.97, len(teeth))
        colour = LOOK['sheer'] if j == 0 else LOOK['hull'] if j < fleet.YARD['boot'] else LOOK['boot']
        for edge, reach, fore in ((t0, ends[0], True), (t1, -ends[1], False)):
            tips = [edge + reach * (t1 - t0) + math.copysign(teeth[(e * (1 + j % 2) + j) % len(teeth)], reach) for e in range(len(teeth))]
            turn = (s > 0) == fore
            for (a, k0), (b, k1) in zip(zip(tips, ks), zip(tips[1:], ks[1:])):
                quad([face(edge, k0), face(a, k0), face(b, k1), face(edge, k1)], colour, turn)
                quad([back(edge, k1), back(b, k1), back(a, k0), back(edge, k0)], LOOK['inside'], turn)
                quad([face(a, k0), back(a, k0), back(b, k1), face(b, k1)], pale, turn)
            for tip, k, upper in ((tips[0], ks[0], True), (tips[-1], ks[-1], False)):      # the long edges
                quad([face(edge, k), back(edge, k), back(tip, k), face(tip, k)], tone(colour, 0.7), turn == upper)
    around = HULL.t[max(i0 - 4, 0):i1 + 5]                              # the bilge that shows behind the hole: the far side from the rail, the near one from under the break
    for far, top, off in ((-s, 0.3, -0.05), (s, broken, -0.012)):
        row_faces(m, HULL, [[HULL.side(t, k, far, off) for k in np.linspace(top, 7.0, 6)] for t in around], lambda i, j: tone(LOOK['inside'], (0.62, 0.52, 0.45, 0.4, 0.36)[j]), turned=far > 0)
    dark = tone(PLANK, 0.75)
    for t, top in zip(np.linspace(t0, t1, len(W['ribs']) + 2)[1:-1], W['ribs']):
        rib = [HULL.side(t, k, s, -0.09) for k in np.linspace(6.0, 7.0 * (1.0 - top), 6)]
        for p, q in zip(rib, rib[1:]):
            round_pole(m, HULL, p, q, 0.045, 0.045, dark, n=6)
        lean = np.subtract(rib[-1], rib[-2]) / np.linalg.norm(np.subtract(rib[-1], rib[-2]))
        for off, high in ((-0.02, 0.10), (0.02, 0.05)):                 # the torn wood on the break
            round_pole(m, HULL, np.add(rib[-1], (off, 0.0, 0.0)), np.add(rib[-1], (off, 0.0, 0.0)) + lean * high, 0.022, 0.006, pale, n=5)


def broken_hull(m):
    """The boat in its own frame: what is drawn, and as its collider the closed hull, so that no foot gets into it."""
    planks_outside(m, HULL, LOOK)
    planks_inside(m, HULL, LOOK)
    hole(m)
    rudder(m, HULL, LOOK)
    for t in POSTS:
        top = HULL.edge(t)[1]
        round_pole(m, HULL, (t * SCALE['length'] / 2, 0.0, FLOOR * SCALE['depth']), (t * SCALE['length'] / 2, 0.0, top + 0.26), 1.3 * POST, 1.3 * POST, LOOK['rail'], n=8)
    foot, end = W['mast']
    m.box((foot[0], 0.0, FLOOR * SCALE['depth'] + 0.07), (0.55, 0.36, 0.14), 0.0, tone(PLANK, 0.8))      # the step the mast stands in
    m.tube((foot[0], 0.0, -0.1), foot, 0.10, 0.08, LOOK['spar'], n=8)
    m.tube(foot, end, 0.08, 0.05, LOOK['spar'], n=8)
    for u, v, high in W['fibres']:                                      # the torn wood that stands at the break
        m.tube((foot[0] + u, v, foot[2] - 0.12), (foot[0] + 1.6 * u, 1.6 * v, foot[2] + high), 0.035, 0.004, tone(fleet.BARE, 1.1), n=4)
    size = SCALE['length'], SCALE['beam'], SCALE['depth']
    with m.collider(), m.part('wood', True):
        put = lofted_hull(m, (0, 0, 0), *size, 0.0, PLANK, PLANK, PLANK, bow=SCALE['bow'])
        rims = [(t * size[0] / 2, *hull_section(t, *size[1:], SCALE['bow'])[:2]) for t in np.linspace(-1.0, 1.0, STATIONS + 1)]
        for (u0, h0, g0), (u1, h1, g1) in zip(rims, rims[1:]):          # the lid, gunwale to gunwale
            m.quad(put(u0, h0, g0), put(u0, -h0, g0), put(u1, -h1, g1), put(u1, h1, g1), PLANK)


def sail(mesh):
    """The sail under the fallen mast: it hangs from the wood into the water in folds that run down from the mast; its edge is ragged, and it is torn
    open from below (a cell of `torn` is column, first row that is gone)."""
    S = W['sail']
    a, b = turned(W['mast'])
    out = np.array([b[1] - a[1], a[0] - b[0], 0.0]) / np.hypot(*(b - a)[:2])       # level, across the mast: the side it lies on
    rng = np.random.default_rng(W['seed'])
    along, down = S['cells']
    torn = dict(S['torn'])
    points = np.zeros((along + 1, down + 1, 3))
    for i in range(along + 1):
        s = S['from'] + (S['to'] - S['from']) * i / along
        wide = S['wide'] * (1.0 - 0.45 * i / along) * rng.uniform(0.8, 1.0)
        for j in range(down + 1):
            t = j / down
            p = a + (b - a) * s + out * wide * t
            hang = p[2] - S['fall'] * (1.0 - math.exp(-3.0 * t))          # steep at the mast, flat under the water
            points[i, j] = (p[0], p[1], max(hang, S['sand']) + S['fold'] * math.sin(math.pi * min(1.3 * t, 1.0)) * (i % 2))      # a fold is a column up and a column down; it is gone where the cloth floats
    with mesh.part('cloth', False):
        for i in range(along):
            for j in range(down):
                if j < torn.get(i, down):
                    mesh.quad(points[i, j], points[i + 1, j], points[i + 1, j + 1], points[i, j + 1], S['colour'])


def set_down(mesh, local, w=W):
    """Adds `local`, made in the own frame of the boat `w`, where it lies."""
    mesh.V += list(turned(local.V, w))
    for column in ('C', 'E', 'K', 'S', 'R', 'X'):
        getattr(mesh, column).extend(getattr(local, column))


def boat(mesh):
    """The wreck where it lies; its sail is a thing of its own, a cloth seen from both sides."""
    local = Mesh()
    with local.part('wood', False):
        broken_hull(local)
    set_down(mesh, local)
