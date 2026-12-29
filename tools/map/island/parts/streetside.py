"""What gives a bare wall of a street its use (docs/DESIGN.md 6.12, 9): windows with louvred shutters, plank doors and lanterns on brackets, by the table spec.STREETSIDE.

The gables of the row, the hall and the sheds were built for the side their art looks at, and along the lanes behind them stood walls of 40 square metres with nothing on them.
Each thing is put on the wall that is drawn (island/drawn.py), and turned to it: two rays 0.5 m apart give the wall's own direction, so the table needs a direction by the eye only.
Nothing here is solid: no part stands more than 0.3 m out of the wall where a body walks. A lantern is a lamp of the town (`lights`), one of the few of the evening (DESIGN 10.2).
"""
import math

from .. import spec
from ..mesh import P
from . import goods as G
from .blocks import tone

FRAME = tone(P['stone'], 1.12)
FLAME = (0.0, -0.42, -0.02)                # the light of a lantern in the frame of its bracket


def furnish(mesh, faces):
    """Makes the table; returns the lanterns' lights, (x, y, z, the nights each is dark), and the names of the rows that found no wall: the checks hold those empty."""
    lamps, bare = [], []
    for k, (kind, x, y, z, deg, more) in enumerate(spec.STREETSIDE):
        at = on_the_wall(mesh, faces, x, y, z, math.radians(deg))
        if at is None:
            bare.append('streetside %d %s' % (k, kind))
            continue
        lit = MAKE[kind](at, **more)
        if lit:
            lamps.append((*at.pt(*lit), more.get('dark', ('storm',))))
    return lamps, bare


def on_the_wall(mesh, faces, x, y, z, way):
    """The frame of a thing on the wall drawn near (x, y) at the height z, its u along the wall, its v into it; None where one of the two rays meets no wall."""
    n, side = (math.cos(way), math.sin(way)), 0.25
    hits = [faces.on_wall(x - n[1] * s * side, y + n[0] * s * side, z + 0.6, n, 0.8, 1.2) for s in (-1, 1)]
    if None in hits:
        return None
    (ax, ay), (bx, by) = hits
    return G.At(mesh, (0.5 * (ax + bx), 0.5 * (ay + by), z), math.atan2(by - ay, bx - ax))


def shuttered_window(at, colour=0, shut=False, flowers=None, wide=0.84, high=1.24, **_):
    """A window on its sill z: a frame of the pale stone, dark panes behind a white cross, two louvred leaves folded back on the wall, or shut; `flowers`: a box of them on the sill."""
    u, leaf = 0.5 * wide, tone(spec.PLAIN['trims'][colour], 1.0)
    for a, b, w0, w1 in ((-u - 0.10, -u, 0.0, high), (u, u + 0.10, 0.0, high), (-u - 0.10, u + 0.10, high, high + 0.12)):
        at.box('stone', a, b, -0.05, 0.02, w0, w1, FRAME)
    at.box('stone', -u - 0.16, u + 0.16, -0.13, 0.02, -0.09, 0.0, FRAME)
    if shut:
        leaves = ((-u, 0.0, -0.045), (0.0, u, -0.045))
    else:
        at.box('glass', -u, u, -0.012, 0.0, 0.0, high, P['glass'])
        for a, b, w0, w1 in ((-0.02, 0.02, 0.0, high), (-u, u, 0.62 * high - 0.02, 0.62 * high + 0.02), (-u, -u + 0.04, 0.0, high), (u - 0.04, u, 0.0, high), (-u, u, 0.0, 0.04), (-u, u, high - 0.04, high)):
            at.box('trim', a, b, -0.03, -0.01, w0, w1, (0.93, 0.92, 0.87))
        leaves = ((-2 * u - 0.12, -u - 0.12, -0.05), (u + 0.12, 2 * u + 0.12, -0.05))
    for a, b, v in leaves:
        for c, d, w0, w1 in ((a, a + 0.06, 0.0, high), (b - 0.06, b, 0.0, high), (a, b, 0.0, 0.07), (a, b, high - 0.07, high), (a, b, 0.5 * high - 0.035, 0.5 * high + 0.035)):
            at.box('shutter', c + 0.004, d - 0.004, v, 0.0, w0, w1, leaf)
        for k in range(14):                                                                  # the slats, each a little under the one over it
            w = 0.07 + (high - 0.14) * (k + 0.5) / 14
            at.box('shutter', a + 0.06, b - 0.06, v + 0.012, 0.0, w - 0.03, w + 0.022, tone(leaf, (0.86, 0.94)[k % 2]))
    if flowers is not None:
        at.box('wood', -u, u, -0.30, -0.12, -0.10, 0.08, tone(P['wood'], 1.05))
        for k in range(5):
            G.bouquet(at.sub(-0.8 * u + 0.4 * u * k, -0.21, 0.02), 0.11, G.BLOOMS[flowers], _rng(k))


def plank_door(at, colour=0, wide=0.92, high=2.02, framed=False, **_):
    """A door on its floor z: a leaf of planks with two iron straps and a ring in a frame of stone, a step before it; `framed`: the house has both."""
    u, leaf = 0.5 * wide, spec.PLAIN['trims'][colour]
    for a, b, w0, w1 in () if framed else ((-u - 0.14, -u, 0.0, high), (u, u + 0.14, 0.0, high), (-u - 0.18, u + 0.18, high, high + 0.18)):
        at.box('stone', a, b, -0.08, 0.02, w0, w1, FRAME)
    for k in range(6):
        at.box('wood', -u + wide * k / 6 + 0.004, -u + wide * (k + 1) / 6 - 0.004, -0.035, 0.0, 0.02, high, tone(leaf, (0.94, 1.03)[k % 2]))
    for w in (0.35, high - 0.42):
        at.box('iron', -u, u - 0.18, -0.048, -0.034, w, w + 0.06, P['dark'])
    at.line('iron', [(u - 0.12 + 0.045 * math.cos(a), -0.055, 1.02 + 0.045 * math.sin(a)) for a in (0.0, 1.05, 2.09, 3.14, 4.19, 5.24, 6.28)], 0.008, P['dark'], n=4)
    if not framed:
        at.box('stone', -u - 0.2, u + 0.2, -0.36, 0.0, -0.3, 0.04, P['stone'])


def bracket_lantern(at, **_):
    """A lantern on an iron bracket, the bracket's foot at z: a cage of iron with its warm glass under a small hood. The place of its light."""
    iron, out = (0.15, 0.14, 0.15), FLAME[1]
    at.box('iron', -0.05, 0.05, -0.02, 0.0, 0.0, 0.34, iron)
    at.line('iron', ((0.0, -0.01, 0.30), (0.0, out, 0.30)), 0.014, iron, n=5)
    at.line('iron', ((0.0, -0.01, 0.04), (0.0, 0.5 * out, 0.12), (0.0, 0.8 * out, 0.30)), 0.010, iron, n=5)
    at.lathe('iron', 0.0, out, ((0.05, -0.12), (0.07, -0.09), (0.085, 0.13), (0.15, 0.13), (0.03, 0.24), (0.0, 0.30)), iron, n=8)
    with at.mesh.part('lit', False):
        x, y, z = at.pt(0.0, out, 0.0)
        at.mesh.cyl((x, y), 0.078, 0.092, z - 0.08, z + 0.12, G.LAMP_PAPER, n=8, cap=False, e=0.9)
    return FLAME


def _rng(k):
    """The draws of the k-th flower of a box: every box is planted alike."""
    import numpy as np
    return np.random.default_rng(400 + k)


MAKE = dict(window=shuttered_window, door=plank_door, lantern=bracket_lantern)
