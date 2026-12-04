"""The landmarks that tell the player where he is: the lighthouse on the summit and the market hall with its clock (docs/DESIGN.md 7.8).
"""
import math
import numpy as np

from .. import terrain as T, spec
from ..mesh import P, plaster

def lighthouse(mesh, H):
    x, y = spec.LIGHTHOUSE
    z0 = T.height_at(H, x, y) - 0.4
    stone = (0.88, 0.84, 0.76); band = (0.78, 0.40, 0.30)
    with mesh.part('stone'):
        for k in range(18):      # a ring wall round the foot
            a0, a1 = 2 * math.pi * k / 18, 2 * math.pi * (k + 1) / 18
            mesh.quad((x + 4.2 * math.cos(a0), y + 4.2 * math.sin(a0), z0 - 1.5), (x + 4.2 * math.cos(a1), y + 4.2 * math.sin(a1), z0 - 1.5),
                      (x + 4.2 * math.cos(a1), y + 4.2 * math.sin(a1), z0 + 0.9), (x + 4.2 * math.cos(a0), y + 4.2 * math.sin(a0), z0 + 0.9), P['stone'], 0, 0.8)
        mesh.cyl((x, y), 3.0, 2.5, z0 - 1.0, z0 + 3.0, stone, n=20, k=0.7)
        mesh.cyl((x, y), 2.5, 2.0, z0 + 3.0, z0 + 8.0, stone, n=20, k=0.7)
        mesh.cyl((x, y), 1.85, 1.7, z0 + 10.0, z0 + 14.0, stone, n=20, k=0.7)
        mesh.cyl((x, y), 2.7, 2.7, z0 + 14.0, z0 + 14.35, P['dark'], n=20, k=0.4, capcol=P['stone'])
    with mesh.part('plaster'):
        mesh.cyl((x, y), 2.0, 1.85, z0 + 8.0, z0 + 10.0, band, n=20, k=0.7)
    with mesh.part('glass'):
        mesh.cyl((x, y), 1.15, 1.15, z0 + 14.35, z0 + 16.6, P['glass'], n=14, k=0.2, cap=False)      # the dark lamp room
    with mesh.part('iron'):
        mesh.cyl((x, y), 1.4, 1.4, z0 + 16.6, z0 + 16.8, P['dark'], n=14, k=0.4)
    with mesh.part('roof'):
        mesh.cone((x, y), 1.5, z0 + 16.8, z0 + 18.6, P['slate'], n=14, k=0.6)


def market_hall(mesh, rng, t):
    """The market hall (docs/DESIGN.md 14, map v5): a tall arcade on the square with a short passage that is a dead end (the way `hallin`), over it the upper hall with its loggia on
    the square, its door on an outside stair from the hall lane, a gable roof and the clock turret. The upper floor is a floor of the second street: the body climbs the parapet of
    the loggia from nowhere (it is 0.95 m, a ledge) and drops from it to the square (a fall of 7.7 m costs a recovery, no more)."""
    (cx, cy), w, d = spec.HALL['c'], spec.HALL['w'], spec.HALL['d']
    sq = spec.SQUARE_Z
    u = spec.HALL_UPPER
    floor, top = u['floor'], u['floor'] + u['wall']
    z0 = sq - 0.4
    col = plaster((0.84, 0.70, 0.52), rng)
    stone = tuple(np.array(P['stone']) * 0.9)
    aw, ah = 3.4, 4.0
    x0, x1, y0, y1 = cx - w / 2, cx + w / 2, cy - d / 2, cy + d / 2
    with mesh.part('plaster'):
        mesh.box((cx - aw / 2 - (w / 2 - aw / 2) / 2, cy, (z0 + floor) / 2), (w / 2 - aw / 2, d, floor - z0), 0, col)             # the two piers of the arcade, from the walls to the arch ...
        mesh.box((cx + aw / 2 + (w / 2 - aw / 2) / 2, cy, (z0 + floor) / 2), (w / 2 - aw / 2, d, floor - z0), 0, col)
        mesh.box((cx, cy, (sq + ah + floor) / 2), (aw, d, floor - (sq + ah)), 0, col)                                               # ... and the lintel over the arch
        d0, d1 = u['door']
        for (a0, a1) in ((x0, d0), (d1, x1)):                                                                                       # the back wall of the upper hall, with its door
            mesh.box((0.5 * (a0 + a1), y1 - 0.2, floor + u['wall'] / 2), (a1 - a0, 0.4, u['wall']), 0, col)
        mesh.box((0.5 * (d0 + d1), y1 - 0.2, floor + 2.75), (d1 - d0, 0.4, u['wall'] - 2.3), 0, col)
        for xx in (x0 + 0.2, x1 - 0.2):                                                                                             # the side walls
            mesh.box((xx, cy, floor + u['wall'] / 2), (0.4, d, u['wall']), 0, col)
    with mesh.part('stone'):
        mesh.box((cx, y0 + 0.15, floor + 0.475), (w, 0.3, 0.95), 0, stone)                                                          # the parapet of the loggia: a ledge
        for k in range(5):                                                                                                          # its columns
            mesh.box((x0 + 1.5 + k * (w - 3.0) / 4, y0 + 0.2, floor + u['wall'] / 2), (0.5, 0.5, u['wall']), 0, stone)
        mesh.box((cx, y0 + 0.2, top - 0.15), (w, 0.5, 0.3), 0, stone)                                                              # the architrave
        for sg in (-1, 1):
            mesh.box((cx + sg * (aw / 2 + 0.1), y0 - 0.1, sq + ah / 2), (0.7, 0.4, ah), 0, stone)
    with mesh.part('wood'):
        mesh.box((cx, y1 - 0.2, sq + ah / 2), (aw, 0.4, ah), 0, P['dark'])                                                         # the door at the back of the passage, shut
    with mesh.part('iron', False):
        for k in range(10):                                                                                                         # the arch: a half disc above the opening
            a0 = math.pi * k / 10; a1 = math.pi * (k + 1) / 10
            mesh.tri((cx, y0 - 0.02, sq + ah), (cx - aw / 2 * math.cos(a0), y0 - 0.02, sq + ah + aw / 2 * math.sin(a0)),
                     (cx - aw / 2 * math.cos(a1), y0 - 0.02, sq + ah + aw / 2 * math.sin(a1)), P['dark'], 0, 0.2)
    rc = P['roof'][0]; hh = 2.6
    with mesh.part('roof'):                                                                                                         # a gable roof, ridge along x
        for sg in (-1, 1):
            mesh.quad((x0 - 0.4, cy + sg * (d / 2 + 0.5), top), (x1 + 0.4, cy + sg * (d / 2 + 0.5), top),
                      (x1 + 0.4, cy, top + hh), (x0 - 0.4, cy, top + hh), tuple(np.array(rc) * (1.0 if sg < 0 else 0.95)), 0, 0.9)
    with mesh.part('plaster'):
        for sg in (-1, 1):
            mesh.tri((cx + sg * w / 2, y0, top), (cx + sg * w / 2, y1, top), (cx + sg * w / 2, cy, top + hh), col, 0, 0.8)
        mesh.box((cx, cy - 0.2, top + hh + 1.1), (1.8, 1.8, 2.6), 0, col)                                                          # the clock turret
    with mesh.part('roof'):
        mesh.cone((cx, cy - 0.2), 1.5, top + hh + 2.4, top + hh + 4.6, P['slate'], n=4)
    with mesh.part('stone', False):
        mesh.quad((cx - 0.5, cy - 1.12, top + hh + 0.9), (cx + 0.5, cy - 1.12, top + hh + 0.9), (cx + 0.5, cy - 1.12, top + hh + 1.9),
                  (cx - 0.5, cy - 1.12, top + hh + 1.9), (0.94, 0.9, 0.78), 0, 0.2)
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
