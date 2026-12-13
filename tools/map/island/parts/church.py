"""The church square on the island and the third question (docs/DESIGN.md 8.4): why was the bell silent?

Static: the porch before the door of the church, with a flat roof 3.6 m up; the fair's timber steps up its east side (A: solid; B: pale stubs, what raw timber is after twelve years); and
the tower, its stair, its belfry and its bell (parts/tower.py).

The things of the question (src/scene/Things.h):
    bell rope    TAKE the rope from the gold cleat of the porch roof, in A: in B it hangs from the cleat, down the porch, and lies across the square to the door of the tower (it has lasted twelve years)
    bell wheel   GIVE the rope at the gold wheel of the bell, in the tower: the rope is on the wheel in both moments; in B the church was the island's shelter that night and its people
                 kept it: candles lit in the nave, a lamp at the door
Reads (the table of finds): the note at the foot of the steps (A), the rope across the square (B), the ringer (A), the names on the wall of the crypt (B, a reward).
"""
import math

import numpy as np

from .. import spec
from ..mesh import P
from . import tower
from ..solids import church as CH
from .blocks import emit_block, tone

STONE = tuple(np.array(P['stone']) * 0.92)
TIMBER = tuple(np.array(P['wood']) * 0.85)
PALE = (0.80, 0.74, 0.62)


def porch(mesh, moment):
    """The porch (solids/church.py) and the fair's steps up to its roof (A), or their stubs (B). Under the hand-made art (spec.ART church pieces
    'porch') it is the art's collider."""
    p = spec.PORCH
    z0 = CH.PORCH_FOOT
    top = p['roof_top']
    with mesh.part('stone'):
        for bl in CH.porch_piers():                                                    # four piers (the wall of the church is the fifth side)
            emit_block(mesh, bl, STONE)
        r = CH.porch_roof()
        mesh.box((0.5 * (r.x0 + r.x1), 0.5 * (r.y0 + r.y1), 0.5 * (r.z0 + r.z1)), (r.x1 - r.x0, r.y1 - r.y0, r.z1 - r.z0), 0.0, STONE, tone(P['stone'], 1.05))
    s = spec.PORCH_STEPS
    if moment == 'A':
        with mesh.part('wood'):
            mesh.wedge((s['x'], s['y0']), (s['x'], s['y1']), s['w'], s['z0'], top, z0 - 0.6, TIMBER, tone(P['wood'], 1.0))
        with mesh.part('wood', False):                                                                           # the treads, drawn
            n = 18
            for k in range(1, n):
                f = k / n
                y = s['y0'] + (s['y1'] - s['y0']) * f
                z = s['z0'] + (top - s['z0']) * f
                mesh.box((s['x'], y, z + 0.02), (s['w'] + 0.06, 0.05, 0.06), 0.0, tone(P['wood'], 0.7))
    else:
        with mesh.part('wood', False):                                                                           # B: four pale stubs where the posts of the steps stood
            for k in range(4):
                y = s['y0'] + (s['y1'] - s['y0']) * (k + 0.5) / 4
                for sx in (-0.6, 0.6):
                    mesh.cyl((s['x'] + sx, y), 0.09, 0.08, s['z0'] - 0.2, s['z0'] + 0.3, PALE, n=6)


def church_static(mesh, t, blds, moment):
    """Inside the bell tower: its floor, its stair, its belfry and its bell (parts/tower.py). Under the hand-made art (spec.ART church pieces
    'belfry') it is the art's collider."""
    b = next(x for x in blds if x['kind'] == 'tower')
    tower.floor(mesh, b)
    tower.stair(mesh, b)
    tower.belfry(mesh, b, moment)


def cleat_xy():
    p = spec.PORCH
    return p['x1'] - 0.25, 0.5 * (p['y0'] + p['y1'])


def rope_path(n=10):
    """The points of the rope of B: from the cleat down the porch face and across the square to the door of the tower, as (x, y, z)."""
    cx, cy = cleat_xy()
    top = spec.PORCH['roof_top']
    d0, d1 = spec.TOWER['door']
    door = (0.5 * (d0 + d1), spec.BELL_TOWER[1] - spec.TOWER['w'] / 2 - 0.6)
    pts = [(cx, cy, top + 0.15), (cx + 0.15, cy, top - 1.2), (cx + 0.3, cy, 24.9)]
    for k in range(1, n + 1):
        f = k / n
        pts.append((cx + 0.3 + (door[0] - cx - 0.3) * f + 0.25 * math.sin(f * 5), cy + (door[1] - cy) * f, 24.65))
    return pts


def church_things(t, blds):
    """The two things of the question, for the town file."""
    out = []
    cx, cy = cleat_xy()
    top = spec.PORCH['roof_top']
    boxes = [(0, 'AB', 'cleat', (cx, cy, top + 0.12), (0.12, 0.2, 0.12), 0.0, 'cleat'), (1, 'AB', 'cleat', (cx, cy, top + 0.12), (0.12, 0.2, 0.12), 0.0, 'cleat'),
             (0, 'A', 'rope', (cx - 0.05, cy, top + 0.3), (0.22, 0.2, 0.16), 0.0, 'rope coil')]                               # A: the rope coiled on the cleat
    pts = rope_path()
    for (x0, y0, z0), (x1, y1, z1) in zip(pts[:-1], pts[1:]):                                                # B: the rope hangs and lies across the square
        n = max(1, int(math.hypot(x1 - x0, y1 - y0, z1 - z0) / 0.45))
        for k in range(n):
            f = (k + 0.5) / n
            boxes.append((0, 'B', 'rope', (x0 + (x1 - x0) * f, y0 + (y1 - y0) * f, z0 + (z1 - z0) * f), (0.09, 0.09, 0.09), 0.0, 'rope bead'))
    out.append(dict(name='bell rope', verb='take', handle=(cx - 0.4, cy, top + 1.0), item='bell rope', after='', boxes=boxes,
                    text='THE ROPE OF THE BELL, TIED TO THE GOLD CLEAT FOR THE FAIR. IT COMES OFF IN A COIL.'))
    b = next(x for x in blds if x['kind'] == 'tower')
    wx, wy = tower.wheel_xy(b)
    zw = 24.6 + 1.5
    x0, x1, y0, y1 = tower.interior(b)
    nave = [(-44.0, 3.0), (-48.0, 3.0), (-44.0, 7.0), (-48.0, 7.0), (-51.5, 5.0), (-41.5, 5.0)]
    after = [(1, 'AB', 'rope', (wx + 0.05, wy, zw + 0.0), (0.2, 0.2, 0.2), 0.0, 'rope coil'), (1, 'AB', 'rope', (wx + 0.2, wy + 0.5, zw - 0.9), (0.07, 0.07, 0.9), 0.0, 'rope drop'),
             (1, 'AB', 'rope', (wx + 0.4, wy + 0.5, 24.62), (0.3, 0.3, 0.06), 0.0, 'rope coil')]
    after += [(1, 'B', 'lamp', (x, y, spec.CHURCH_FLOOR + 1.0), (0.06, 0.06, 0.12)) for x, y in nave]                      # B: the church kept: candles lit in the nave
    lx, ly, lz = CH.DOOR_LAMP
    after += [(1, 'B', 'lamp', (lx, ly, spec.CHURCH_FLOOR + lz + 0.165), (0.1, 0.1, 0.15))]                   # ... and the lamp by its door, in the art's lantern (art/church/nave.py)
    out.append(dict(name='bell wheel', verb='give', handle=(wx + 0.6, wy, zw), item='bell rope', after='',
                    boxes=[(0, 'AB', 'wheel', (wx, wy, zw), (0.08, 0.5, 0.5), 0.0, 'wheel')] + [(1, 'AB', 'wheel', (wx, wy, zw), (0.08, 0.5, 0.5), 0.0, 'wheel')] + after,
                    text='THE ROPE IS TIED TO THE GOLD WHEEL. THE BELL CAN RING.|THE GOLD WHEEL WANTS A ROPE.'))
    return out
