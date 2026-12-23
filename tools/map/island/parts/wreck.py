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
from .boats import SECTION, STATIONS, hull_section, lofted_hull, raked
from .blocks import tone
from .boulders import stone

W = spec.WRECK
SCALE = {k: spec.BOAT[k] * W['scale'] for k in ('length', 'beam', 'depth')}
PLANK = tone(P['wood'], 0.9)
PLANK_THICK = 0.045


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
    half, gunwale, keel = hull_section(u, SCALE['beam'], SCALE['depth'])
    j = min(int((1.0 - up) * (len(SECTION) - 1)), len(SECTION) - 2)
    f = (1.0 - up) * (len(SECTION) - 1) - j
    points = [(raked(u, h) * SCALE['length'] / 2, a * half, h * (gunwale if h > 0 else keel)) for a, h in SECTION[j:j + 2]]
    along, v, w = ((1 - f) * p + f * q for p, q in zip(*points))
    return along, s * v, w


def station(i):
    return -1.0 + 2.0 * i / STATIONS


def inner(u, up, s):
    """The point of the planks' inner side behind side(u, up, s)."""
    along, v, w = side(u, up, s)
    return along, v - s * PLANK_THICK * min(1.0, abs(v) / 0.2), w + PLANK_THICK * (1.0 - up)


def hole(m):
    """What is left where the planks are broken in: their ends, long and short, from both sides, each as thick as a plank and torn across in teeth; behind them the
    keel, which held, and the ribs that stand on it, broken at their own heights."""
    s = W['hole'][0][1]
    u0, u1 = station(min(i for i, _s in W['hole'])), station(max(i for i, _s in W['hole']) + 1)
    n, teeth = len(W['ends']), W['splinter']
    pale = tone(PLANK, 1.35)                                            # the wood inside a torn plank
    bilge = 1.0 / (len(SECTION) - 1)
    for i in sorted(i for i, _s in W['hole']):                          # the planks under the bilge held
        a, b = station(i), station(i + 1)
        m.quad(side(a, 0.0, s), side(b, 0.0, s), side(b, bilge, s), side(a, bilge, s), W['bottom'])
    for k, (a, b) in enumerate(W['ends']):                              # from the bilge up; how far each end reaches in, a share of the hole
        ups = bilge + (1.0 - bilge) * np.linspace((k + 0.03) / n, (k + 0.97) / n, len(teeth))
        colour = W['strake'] if ups[-1] > 1.0 - 1.0 / (len(SECTION) - 1) else W['bottom']
        for edge, reach in ((u0, a), (u1, -b)):
            tips = [edge + reach * (u1 - u0) + math.copysign(teeth[(j * (1 + k % 2) + k) % len(teeth)], reach) for j in range(len(teeth))]
            for (t0, up0), (t1, up1) in zip(zip(tips, ups), zip(tips[1:], ups[1:])):
                m.quad(side(edge, up0, s), side(t0, up0, s), side(t1, up1, s), side(edge, up1, s), colour)
                m.quad(inner(edge, up1, s), inner(t1, up1, s), inner(t0, up0, s), inner(edge, up0, s), W['inside'])
                m.quad(side(t0, up0, s), inner(t0, up0, s), inner(t1, up1, s), side(t1, up1, s), pale)
            for tip, up in ((tips[0], ups[0]), (tips[-1], ups[-1])):    # the long edges
                m.quad(side(edge, up, s), inner(edge, up, s), inner(tip, up, s), side(tip, up, s), tone(colour, 0.7))
    dark = tone(PLANK, 0.75)
    keel = [(x, 0.0, w + 0.05) for x, _v, w in (side(u, 0.0, s) for u in (u0 - 0.1, u1 + 0.1))]
    m.tube(*keel, 0.09, 0.09, dark, n=6)
    for u, top in zip(np.linspace(u0, u1, len(W['ribs']) + 2)[1:-1], W['ribs']):
        rib = [(x, v * 0.86, w + 0.09 * (1.0 - up)) for up in (0.0, 0.17, 0.34, 0.5, 0.67, top) for x, v, w in (side(u, up, s),)]
        for p, q in zip(rib, rib[1:]):
            m.tube(p, q, 0.05, 0.05, dark, n=5)
        lean = np.subtract(rib[-1], rib[-2]) / np.linalg.norm(np.subtract(rib[-1], rib[-2]))
        for off, high in ((-0.02, 0.10), (0.02, 0.05)):                 # the torn wood on the break
            m.tube(np.add(rib[-1], (off, 0.0, 0.0)), np.add(rib[-1], (off, 0.0, 0.0)) + lean * high, 0.025, 0.012, pale, n=4)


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
            mesh.box((x, y, z), (long, 0.17, PLANK_THICK), math.radians(angle), W['strake'] if tilt else PLANK, tilt=(math.radians(tilt), 0.0))
