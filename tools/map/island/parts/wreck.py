"""The wrecked boat of the storm night (docs/DESIGN.md 8.8): a fishing boat thrown on the beach west of the sea gate, against the ledge of a small reef. It lies there
in the night of a broken aerial only (town/__init__.py of_the_night); the ledge is the island's and stands in every prop state (`reef`).

It is one of the harbour's boats, lofted by the same rows (boats.py) and larger: heeled on its side, its planks broken in on the side that is up, the mast snapped and
fallen over the low side with its sail. The hull is made level at the origin, u toward the bow, v to port, w up from the waterline, then turned and set down (`turned`);
the sail and the loose planks lie on the sand and are made there. The numbers are spec.WRECK's.
"""
import math

import numpy as np

from .. import spec
from ..mesh import P, Mesh
from .boats import SECTION, STATIONS, lofted_hull
from .blocks import tone
from .boulders import stone

W = spec.WRECK
SCALE = {k: spec.BOAT[k] * W['scale'] for k in ('length', 'beam', 'depth')}
PLANK = tone(P['wood'], 0.9)


def reef(mesh):
    """The stones of the ledge, solid; each is named by its top, as what shows over the water is what matters, and reaches down into the bed."""
    with mesh.part('rock', True):
        for k, (x, y, r, flat, top) in enumerate(W['stones']):
            rng = np.random.default_rng(W['seed'] + k)
            stone(mesh, (x, y, top - r * flat), r, rng, W['rough'], flat, 0.5, tone(P['rock'], rng.uniform(*W['tone'])))


def turned(points):
    """Points (..., 3) of the boat's own frame where it lies: the heel about its length, then the trim, then the heading."""
    heel, trim, head = (math.radians(W[k]) for k in ('heel', 'trim', 'heading'))
    about_u = np.array([[1, 0, 0], [0, math.cos(heel), -math.sin(heel)], [0, math.sin(heel), math.cos(heel)]])
    about_v = np.array([[math.cos(trim), 0, -math.sin(trim)], [0, 1, 0], [math.sin(trim), 0, math.cos(trim)]])
    about_w = np.array([[math.cos(head), -math.sin(head), 0], [math.sin(head), math.cos(head), 0], [0, 0, 1]])
    return np.asarray(points, float) @ (about_w @ about_v @ about_u).T + W['at']


def side(u, up, s):
    """The point of the hull's side `s` (1 port, -1 starboard) at `u` (-1 the stern, 1 the bow) and `up` (0 the keel .. 1 the gunwale), on the faces of
    boats.lofted_hull."""
    half = SCALE['beam'] / 2 * (1 - max(u, 0.0) ** 2) * (1 - 0.3 * max(-u, 0.0) ** 2)
    gunwale = SCALE['depth'] * (0.4 + 0.12 * u * u + 0.06 * max(u, 0.0))
    keel = SCALE['depth'] * 0.6 * (1 - 0.35 * u * u)
    j = min(int((1.0 - up) * (len(SECTION) - 1)), len(SECTION) - 2)
    f = (1.0 - up) * (len(SECTION) - 1) - j
    points = [(a * half, h * (gunwale if h > 0 else keel)) for a, h in SECTION[j:j + 2]]
    v, w = ((1 - f) * p + f * q for p, q in zip(*points))
    return u * SCALE['length'] / 2, s * v, w


def station(i):
    return -1.0 + 2.0 * i / STATIONS


def hole(m):
    """What is left where the planks are broken in: their ends, long and short, from both sides, and the ribs that stood behind them."""
    s = W['hole'][0][1]
    u0, u1 = station(min(i for i, _s in W['hole'])), station(max(i for i, _s in W['hole']) + 1)
    n = len(W['ends'])
    for k, (a, b) in enumerate(W['ends']):                              # from the keel up; how far each end reaches in, a share of the hole
        low, high = (k + 0.04) / n, (k + 0.96) / n
        colour = W['strake'] if high > 1.0 - 1.0 / (len(SECTION) - 1) else W['bottom']
        for edge, reach in ((u0, a), (u1, -b)):
            tip = edge + reach * (u1 - u0)
            m.quad(side(edge, low, s), side(tip, low, s), side(tip, high, s), side(edge, high, s), colour)
            torn = tip + math.copysign(W['splinter'][k % len(W['splinter'])], reach)       # and a point at the end, at the one edge or the other
            m.tri(side(tip, low, s), side(torn, low + (0.2 + 0.6 * (k % 2)) * (high - low), s), side(tip, high, s), colour)
    for u in np.linspace(u0, u1, 5)[1:-1]:
        rib = [np.multiply(side(u, up, s), (1.0, 0.96, 1.0)) for up in (0.03, 0.34, 0.66, 0.97)]
        for p, q, r in zip(rib, rib[1:], (0.05, 0.045, 0.012)):           # broken to a point at the top
            m.tube(p, q, 0.05, r, tone(PLANK, 0.75), n=4)


def broken_hull(m):
    """The boat in its own frame: what is drawn, and as its collider the closed hull, so that no foot gets into it."""
    size = SCALE['length'], SCALE['beam'], SCALE['depth']
    lofted_hull(m, (0, 0, 0), *size, 0.0, W['strake'], W['bottom'], W['inside'], gone=W['hole'])
    hole(m)
    us = [station(i) for i in range(STATIONS)]                          # on the hull's own sections, so that no line leaves its faces
    for s in (1, -1):                                                   # the wale under the gunwale and a seam of the planks
        for up, r in ((0.80, 0.035), (0.50, 0.018)):
            for a, b in zip(us, us[1:]):
                if not any(h == s and a < station(i + 1) - 1e-6 and b > station(i) + 1e-6 for i, h in W['hole']):
                    m.tube(side(a, up, s), side(b, up, s), r, r, tone(PLANK, 0.7), n=3, cap=False)
    for u in (-0.45, 0.0):                                              # the thwarts
        x, v, w = side(u, 0.86, 1)
        m.box((x, 0.0, w), (0.28, 2 * v * 0.92, 0.07), 0.0, tone(PLANK, 1.1))
    foot, end = W['mast']
    m.tube((foot[0], 0.0, -0.1), foot, 0.10, 0.08, tone(PLANK, 1.1))
    m.tube(foot, end, 0.08, 0.05, tone(PLANK, 1.1))
    for u, v, high in W['fibres']:                                      # the torn wood that stands at the break
        m.tube((foot[0] + u, v, foot[2] - 0.12), (foot[0] + 1.6 * u, 1.6 * v, foot[2] + high), 0.035, 0.004, tone(PLANK, 1.4), n=3)
    with m.collider(), m.part('wood', True):
        lofted_hull(m, (0, 0, 0), *size, 0.0, W['strake'], W['bottom'], PLANK)
        for i in range(STATIONS):                                       # the lid, gunwale to gunwale
            m.quad(side(station(i), 1.0, 1), side(station(i), 1.0, -1), side(station(i + 1), 1.0, -1), side(station(i + 1), 1.0, 1), PLANK)


def sail(mesh):
    """The sail under the fallen mast: it hangs from the wood, reaches the sand and lies there in folds that run down from the mast; its edge is ragged, and it is torn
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
        wide = S['wide'] * (1.0 - 0.45 * i / along) * rng.uniform(0.6, 1.0)
        for j in range(down + 1):
            t = j / down
            p = a + (b - a) * s + out * wide * t
            hang = p[2] - S['fall'] * (1.0 - math.exp(-3.0 * t))          # steep at the mast, flat where it reaches the sand
            points[i, j] = (p[0], p[1], max(hang, S['sand']) + S['fold'] * t * (i % 2))      # a fold is a column up and a column down
    with mesh.part('cloth', False):
        for i in range(along):
            for j in range(down):
                if j < torn.get(i, down):
                    mesh.quad(points[i, j], points[i + 1, j], points[i + 1, j + 1], points[i, j + 1], S['colour'])


def boat(mesh):
    """The wreck where it lies: the hull, the sail, and the planks thrown on the sand."""
    local = Mesh()
    with local.part('wood', False):
        broken_hull(local)
    mesh.V += list(turned(local.V))
    for column in ('C', 'E', 'K', 'S', 'R', 'X'):
        getattr(mesh, column).extend(getattr(local, column))
    sail(mesh)
    with mesh.part('wood', False):
        for x, y, z, long, angle, tilt in W['planks']:
            mesh.box((x, y, z), (long, 0.17, 0.035), math.radians(angle), W['strake'] if tilt else PLANK, tilt=(math.radians(tilt), 0.0))
