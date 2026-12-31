"""The market hall with its clock, a landmark that tells the player where he is (docs/DESIGN.md 7.8); the lighthouse is parts/lighthouse.py.
"""
import math
import numpy as np

from .. import land, spec
from ..mesh import P, plaster
from ..solids import hall as HS
from . import edges
from .blocks import emit_block, emit_furniture, tone

def market_hall(mesh, rng, t):
    """The market hall (docs/DESIGN.md 7.5, 7.12): a tall arcade on the square with a short passage that is a dead end (the way `hallin`), over it the upper hall with its loggia on
    the square, its door on an outside stair from the hall lane, a gable roof and the clock turret. The parapet of the loggia is 0.95 m high: nobody
    falls over it."""
    (cx, cy), w, d = spec.HALL['c'], spec.HALL['w'], spec.HALL['d']
    sq = spec.SQUARE_Z
    u = spec.HALL_UPPER
    floor, top = u['floor'], u['floor'] + u['wall']
    col = plaster((0.84, 0.70, 0.52), rng)
    stone = tuple(np.array(P['stone']) * 0.9)
    aw, ah = spec.HALL['arch']
    R, Tu = spec.HALL['roof'], spec.HALL['turret']
    x0, x1, y0, y1 = cx - w / 2, cx + w / 2, cy - d / 2, cy + d / 2
    with mesh.part('plaster'):
        for b in HS.arcade() + HS.upper_walls():                                                                                    # the piers, the lintel, the upper walls
            emit_block(mesh, b, col)
    with mesh.part('stone'):
        for b in HS.loggia():                                                                                                       # the parapet, the columns, the architrave
            emit_block(mesh, b, stone)
    with mesh.part('wood', False):
        for x in HS.column_xs():                                                                                                    # the tie beams, from the architrave over each column to the back wall
            mesh.box((x, 0.5 * (y0 + y1), top - spec.TIE / 2), (spec.TIE, y1 - y0 - 0.4, spec.TIE), 0, tuple(np.array(P['wood']) * 0.6))
        for sg in (-1, 1):
            mesh.box((cx + sg * (aw / 2 + 0.1), y0 - 0.1, sq + ah / 2), (0.7, 0.4, ah), 0, stone)
    with mesh.part('wood'):
        emit_block(mesh, HS.passage_door(), P['dark'])                                                                             # the door at the back of the passage, shut
        for b in HS.committee_furniture('A'):                                                                                       # the committee's cupboard, trestle, bench
            emit_furniture(mesh, b, tuple(np.array(P['wood']) * 0.7))
    with mesh.part('iron', False):
        for k in range(10):                                                                                                         # the arch: a half disc above the opening
            a0 = math.pi * k / 10; a1 = math.pi * (k + 1) / 10
            mesh.tri((cx, y0 - 0.02, sq + ah), (cx - aw / 2 * math.cos(a0), y0 - 0.02, sq + ah + aw / 2 * math.sin(a0)),
                     (cx - aw / 2 * math.cos(a1), y0 - 0.02, sq + ah + aw / 2 * math.sin(a1)), P['dark'], 0, 0.2)
    rc = P['roof'][0]; hh = R['rise']
    with mesh.part('roof'):                                                                                                         # a gable roof, ridge along x
        for sg in (-1, 1):
            mesh.quad((x0 - R['over_x'], cy + sg * (d / 2 + R['over_y']), top), (x1 + R['over_x'], cy + sg * (d / 2 + R['over_y']), top),
                      (x1 + R['over_x'], cy, top + hh), (x0 - R['over_x'], cy, top + hh), tuple(np.array(rc) * (1.0 if sg < 0 else 0.95)), 0, 0.9)
    with mesh.part('plaster'):
        for sg in (-1, 1):
            mesh.tri((cx + sg * w / 2, y0, top), (cx + sg * w / 2, y1, top), (cx + sg * w / 2, cy, top + hh), col, 0, 0.8)
        mesh.box((cx, cy + Tu['base'], top + hh + Tu['h'] / 2 - 0.2), (Tu['side'], Tu['side'], Tu['h']), 0, col)                                                          # the clock turret
    with mesh.part('roof'):
        mesh.cone((cx, cy + Tu['base']), Tu['spire'][0], top + hh + Tu['h'] - 0.2, top + hh + Tu['h'] - 0.2 + Tu['spire'][1], P['slate'], n=4)
    with mesh.part('stone', False):
        dw, dz0, dz1 = Tu['dial']
        dy = cy + Tu['base'] - Tu['side'] / 2 - 0.02
        mesh.quad((cx - dw / 2, dy, top + hh + dz0), (cx + dw / 2, dy, top + hh + dz0), (cx + dw / 2, dy, top + hh + dz1),
                  (cx - dw / 2, dy, top + hh + dz1), (0.94, 0.9, 0.78), 0, 0.2)
    with mesh.part('glass', False):
        for sgx in (-1, 1):                                                                                                         # tall windows of the arcade's piers
            for k in range(2):
                x = cx + sgx * (3.0 + k * 1.6 + 1.0)
                mesh.quad((x - 0.4, y0 - 0.05, sq + 3.4), (x + 0.4, y0 - 0.05, sq + 3.4), (x + 0.4, y0 - 0.05, sq + 6.2), (x - 0.4, y0 - 0.05, sq + 6.2), P['glass'], 0, 0.2, 0.3)
    hall_stair(mesh, t, col)


def hall_lane(t):
    """The height of the hall lane where the outside stair of the hall meets it."""
    x, _, yb = spec.HALL_UPPER['stair']
    lane = next(w for w in t['ways'] if w['id'] == 'halllane')
    return float(lane['z'][int(np.argmin(np.hypot(*(lane['p'] - np.array([x, yb])).T)))])


def hall_stair(mesh, t, col):
    """The outside stair from the hall lane down to the door of the upper hall (a short wedge, 24 degrees); the walls beside it are hall_cheeks."""
    u = spec.HALL_UPPER
    x, ya, yb = u['stair']
    zl = hall_lane(t)
    with mesh.part('stone'):
        mesh.wedge((x, ya), (x, yb), 2.0, u['floor'], zl, u['floor'] - 1.5, tuple(np.array(P['stone']) * 0.95), tuple(np.array(P['stone']) * 1.1))


def hall_cheeks(mesh, t):
    """The two walls that hold the hill on each side of the hall's outside stair, laid and capped as those beside the flights of the lanes (edges.cheek)."""
    u, c = spec.HALL_UPPER, spec.HALL_UPPER['cheek']
    x, ya, yb = u['stair']
    top = hall_lane(t) + c['high']
    for sg in (-1, 1):
        at, across = x + sg * (1.0 + 0.5 * c['thick']), np.array([sg, 0.0])
        ends = [(np.array([at, y]), across) for y in (ya - c['past'][0], yb + c['past'][1])]
        edges.cheek(mesh, u['floor'] - 1.5, c['thick'], ends, (top, top), tone(P['stone'], 0.95), tone(P['stone'], land.ROAD_WALL['cap_tone']))
