"""The second street of the harbour (docs/DESIGN.md 7.5, 7.12): what stands on the roofs and between the levels, as solids the body goes up.

    shed_crates   the fair's crates stacked from the quay to the roof of the second shed (each 1.1 m over the last: looked at, not climbed)
    roof_walls     the walls round the back and the west of the roof of the first shed
    loft           the net loft, a hut on the roof of the first shed: its walls, a pitched roof, a door toward the roofs
    loft_life      the hoist, the floats, the pennant and the lantern on it
    orchard        the three terraces of the orchard over the warehouse lane: dry-stone walls, 1.3 to 1.7 m each , a floor of earth
"""
import math

import numpy as np
from shapely.geometry import box as sbox

from .. import spec
from ..mesh import LANTERN, P, PENNANT, below
from . import goods as G
from .blocks import Frame, tone
from .fair import crate_stack



def crane_crates(mesh, shed, rng):
    """The fair's crates by the crane, three blocks of them."""
    f = Frame(shed)
    for k, c in enumerate(spec.CRATES):
        centre = f.pt(0.5 * (c['u0'] + c['u1']), 0.5 * (c['v0'] + c['v1']))
        crate_stack(mesh, centre, f.ang, (c['u1'] - c['u0'], c['v1'] - c['v0']), spec.QUAY_Z, c['top'], rng, cloth=k == 1)


def loft(mesh, shed):
    """The net loft on the roof of the first shed: its four timber walls with the door toward the roofs, its roof, and the mending bench and the
    basket of floats inside. Under the hand-made art (spec.ART harbour pieces 'loft') these are its collider and art/harbour/loft.py
    draws it on the same numbers (spec.LOFT, copied in its plan.py)."""
    f = Frame(shed)
    z0 = spec.SHEDROOF_Z
    l = spec.LOFT
    z1 = z0 + l['wall']
    wall = tone(P['wood'], 0.8)
    t = l['thick']
    with mesh.part('wood'):
        f.box(mesh, l['u0'], l['u0'] + t, l['v0'], l['v1'], z0, z1, wall)                  # west
        f.box(mesh, l['u1'] - t, l['u1'], l['v0'], l['v1'], z0, z1, wall)                  # east
        f.box(mesh, l['u0'], l['u1'], l['v1'] - t, l['v1'], z0, z1, wall)                  # north
        d0, d1 = l['door']
        f.box(mesh, l['u0'], d0, l['v0'], l['v0'] + t, z0, z1, wall)                       # south, with the door between
        f.box(mesh, d1, l['u1'], l['v0'], l['v0'] + t, z0, z1, wall)
        f.box(mesh, d0, d1, l['v0'], l['v0'] + t, z0 + l['door_h'], z1, wall)
    # the roof: two slopes from the eaves over the front and the back to a ridge along the front, and a gable over each side wall
    e, slope = l['eave'], math.tan(math.radians(l['pitch']))
    vm = 0.5 * (l['v0'] + l['v1'])
    u0, u1, v0, v1 = l['u0'] - e, l['u1'] + e, l['v0'] - e, l['v1'] + e
    ridge = z1 + (vm - v0) * slope
    roof = tone(P['roof'][1], 0.9)

    def at(u, v, z):
        return (*f.pt(u, v), z)

    with mesh.part('roof'):
        mesh.quad(at(u0, v0, z1), at(u1, v0, z1), at(u1, vm, ridge), at(u0, vm, ridge), roof, 0, 0.9)
        mesh.quad(at(u1, v1, z1), at(u0, v1, z1), at(u0, vm, ridge), at(u1, vm, ridge), roof, 0, 0.9)
    with mesh.part('wood'):
        for u in (l['u0'], l['u1']):
            mesh.tri(at(u, l['v0'], z1), at(u, l['v1'], z1), at(u, vm, z1 + (vm - l['v0']) * slope), wall, 0, 0.8)
        for what in ('bench', 'basket'):                                                   # what stands inside and stops the body
            u0_, u1_, v0_, v1_, top = l[what]
            f.box(mesh, u0_, u1_, v0_, v1_, z0, z0 + (top if top > spec.STEP else spec.BLOCK), wall)


def loft_life(mesh, shed, rng):
    """What tells the net loft from a shed, only drawn: a hoist over the ridge with a net in its hook and a pennant on its mast, floats in the fair's colours on strings
    beside the door, and a lit lantern under the eave."""
    f, l, h = Frame(shed), spec.LOFT, spec.LOFT_HOIST
    at = G.At(mesh, (*f.pt(0.0, l['v0']), spec.SHEDROOF_Z), f.ang)
    wood, iron = tone(G.PLANK, 0.8), (0.16, 0.15, 0.16)
    mid = 0.5 * (l['v1'] - l['v0'])
    ridge = l['wall'] + (mid + l['eave']) * math.tan(math.radians(l['pitch']))
    u, top = h['u'], ridge + h['over']
    at.bar('wood', (u, mid, ridge - 0.3), (u, mid, top + h['mast']), 0.06, wood, n=7, r1=0.035)          # the mast on the ridge and the beam it carries out over the front
    at.bar('wood', (u, mid + 0.5, top), (u, -h['out'], top), 0.06, wood, n=6)
    at.bar('iron', (u, mid, top + 0.9), (u, -h['out'] + 0.1, top + 0.03), 0.014, iron, n=4)
    at.bar('cloth', (u, -h['out'] + 0.12, top), (u, -h['out'] + 0.12, 2.75), 0.014, (0.62, 0.54, 0.42), n=4)
    for k, (r0, r1, w0, w1) in enumerate(((0.04, 0.10, 2.75, 2.55), (0.10, 0.20, 2.55, 2.2), (0.20, 0.24, 2.2, 1.85), (0.24, 0.16, 1.85, 1.6), (0.16, 0.03, 1.6, 1.5))):   # the net gathered in the hook
        at.lathe('trim', u, -h['out'] + 0.12, ((r1, w1), (r0, w0)), tone((0.58, 0.52, 0.40), (1.0, 0.84)[k % 2]), n=10)
    for k in range(7):
        a = 0.9 * k
        at.ball('flower', u + 0.21 * math.cos(a), -h['out'] + 0.12 + 0.21 * math.sin(a), 2.05 + 0.09 * (k % 3), (0.07, 0.07, 0.07), (G.RED, G.CREAM, G.GOLD)[k % 3])
    tip = top + h['mast']
    ax, ay, _az = at.pt(u, mid, tip)
    with mesh.hung(PENNANT, at.axes @ np.array([1.0, 0.0, 0.0]), lambda p: math.hypot(p[0] - ax, p[1] - ay)):
        for k in range(5):                                                                                # the pennant
            a, b, wa, wb = 0.26 * k, 0.26 * (k + 1), 0.24 * (1 - k / 5), 0.24 * (1 - (k + 1) / 5)
            at.quad('trim', (u + a, mid, tip - 0.05), (u + b, mid, tip - 0.05), (u + b, mid, tip - 0.05 - wb), (u + a, mid, tip - 0.05 - wa), G.RED if k % 2 == 0 else G.CREAM)
    for u0 in (-1.5, -1.2, 0.95):                                                                         # floats on strings from nails under the eave
        with mesh.hung(LANTERN, None, below(at.pt(u0, -0.07, 2.5))):
            at.bar('cloth', (u0, -0.07, 2.5), (u0, -0.07, 0.8), 0.01, (0.62, 0.54, 0.42), n=3)
            for k in range(7):
                at.lathe('flower', u0, -0.1, ((0.05, 0.9 + 0.22 * k), (0.085, 0.98 + 0.22 * k), (0.05, 1.06 + 0.22 * k), (0.0, 1.06 + 0.22 * k)),
                         (G.RED, G.CREAM, G.GOLD, G.BLUE)[(k + rng.integers(3)) % 4], n=8)
    at.bar('iron', (-0.85, 0.0, 2.45), (-0.85, -0.42, 2.5), 0.016, iron)
    G.barrel_lantern(at.sub(-0.85, -0.4, 2.52), 0.13, lit=True, hangs=True)


def roof_walls(mesh, shed):
    """The walls round the back, the west and the north of the east side of the roof of the first shed (spec.ROOF_WALLS): laid stone under a coping, as high as the parapet of the lane
    behind, so from the lane it is one low wall and over it stands the sea."""
    f, r = Frame(shed), spec.ROOF_WALLS
    z0, z1, t = spec.SHEDROOF_Z - 0.3, spec.SHEDROOF_Z + r['top'], r['thick']
    stone, cap = tone(P['stone'], 0.95), tone(P['stone'], 1.0)
    for u0, u1, v0, v1 in ((r['west'], r['east'], r['back'] - t, r['back']), (r['west'], r['west'] + t, r['front'], r['back'] - t), (r['east'] - t, r['east'], r['side'], r['back'] - t)):
        with mesh.collider(), mesh.part('stone'):                              # higher than it is drawn: from the parapet of the roof beside it one could step onto it
            f.box(mesh, u0, u1, v0, v1, z0, z1 + r['stop'], stone)
        with mesh.part('masonry', False):
            f.box(mesh, u0, u1, v0, v1, z0, z1, stone)
        with mesh.part('stone', False):
            f.box(mesh, u0 - r['lip'], u1 + r['lip'], v0 - r['lip'], v1 + r['lip'], z1, z1 + r['cap'], cap)


def orchard_footprints():
    """(polygon, top) of each terrace: the ground under it is cut down to a metre under its top."""
    return [(sbox(t['x0'], t['y0'], t['x1'], t['y1']), t['top']) for t in spec.ORCHARD]


def orchard(mesh, rng):
    """The terraces of the orchard: a dry-stone wall each, taller than a step and shorter than a wall (7.4), a floor of earth."""
    for k, t in enumerate(spec.ORCHARD):
        cx, cy = 0.5 * (t['x0'] + t['x1']), 0.5 * (t['y0'] + t['y1'])
        base = t['top'] - 3.4
        stone = tone(P['stone'], 0.86 + 0.05 * k)
        with mesh.part('stone'):
            mesh.box((cx, cy, 0.5 * (base + t['top'] - 0.03)), (t['x1'] - t['x0'], t['y1'] - t['y0'], t['top'] - 0.03 - base), 0.0, stone, bottom=False)
        with mesh.part('grass'):
            mesh.box((cx, cy, t['top'] - 0.015), (t['x1'] - t['x0'] - 0.1, t['y1'] - t['y0'] - 0.1, 0.03), 0.0, tone(P['grass'], 0.92 - 0.05 * k), bottom=False)
