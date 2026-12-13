"""The market hall with its clock, a landmark that tells the player where he is (docs/DESIGN.md 7.8); the lighthouse is parts/lighthouse.py.
"""
import math
import numpy as np

from .. import spec
from ..mesh import P, plaster
from ..solids import hall as HS
from .blocks import emit_block

def market_hall(mesh, rng, t, moment):
    """The market hall (docs/DESIGN.md 7.5, 7.12): a tall arcade on the square with a short passage that is a dead end (the way `hallin`), over it the upper hall with its loggia on
    the square, its door on an outside stair from the hall lane, a gable roof and the clock turret. The upper floor is a floor of the second street: the body climbs the parapet of
    the loggia from nowhere (it is 0.95 m, a ledge) and drops from it to the square (a fall of 7.7 m costs a recovery, no more)."""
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
        for b in HS.loggia():                                                                                                       # the parapet (a ledge), the columns, the architrave
            emit_block(mesh, b, stone)
    with mesh.part('wood', False):
        for x in HS.column_xs():                                                                                                    # the tie beams, from the architrave over each column to the back wall
            mesh.box((x, 0.5 * (y0 + y1), top - spec.TIE / 2), (spec.TIE, y1 - y0 - 0.4, spec.TIE), 0, tuple(np.array(P['wood']) * 0.6))
        for sg in (-1, 1):
            mesh.box((cx + sg * (aw / 2 + 0.1), y0 - 0.1, sq + ah / 2), (0.7, 0.4, ah), 0, stone)
    with mesh.part('wood'):
        emit_block(mesh, HS.passage_door(), P['dark'])                                                                             # the door at the back of the passage, shut
        for b in HS.committee_furniture(moment):                                                                                    # the committee's cupboard, trestle, bench
            emit_block(mesh, b, tuple(np.array(P['wood']) * 0.7))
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


def hall_stair(mesh, t, col):
    """The outside stair from the hall lane down to the door of the upper hall (a short wedge, 24 degrees), and the cheek walls that hold the hill on each side of it."""
    u = spec.HALL_UPPER
    x, ya, yb = u['stair']
    lane = next(w for w in t['ways'] if w['id'] == 'halllane')
    zl = float(lane['z'][int(np.argmin(np.hypot(*(lane['p'] - np.array([x, yb])).T)))])
    with mesh.part('stone'):
        mesh.wedge((x, ya), (x, yb), 2.0, u['floor'], zl, u['floor'] - 1.5, tuple(np.array(P['stone']) * 0.95), tuple(np.array(P['stone']) * 1.1))
        for sg in (-1, 1):
            mesh.box((x + sg * 1.15, 0.5 * (ya + yb), 0.5 * (u['floor'] - 1.5 + zl + 1.0)), (0.3, yb - ya + 0.4, zl + 1.0 - (u['floor'] - 1.5)), 0, tuple(np.array(P['stone']) * 0.85))
