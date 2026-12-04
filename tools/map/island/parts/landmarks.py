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


def market_hall(mesh, rng):
    """The hall with its arch and its clock turret: the arch is a short passage, a dead end with a closed door at its back (the way `hallin`)."""
    (cx, cy), w, d = spec.HALL['c'], spec.HALL['w'], spec.HALL['d']
    sq = spec.SQUARE_Z
    z0 = sq - 0.4; eave = sq + 7.0
    col = plaster((0.84, 0.70, 0.52), rng)
    aw, ah = 3.4, 4.0
    with mesh.part('plaster'):
        mesh.box((cx - (w / 2 + aw / 2) / 2 - aw / 4, cy, (z0 + eave) / 2), (w / 2 - aw / 2, d, eave - z0), 0, col)
        mesh.box((cx + (w / 2 + aw / 2) / 2 + aw / 4, cy, (z0 + eave) / 2), (w / 2 - aw / 2, d, eave - z0), 0, col)
        mesh.box((cx, cy, (z0 + sq + ah + eave) / 2), (aw, d, eave - (sq + ah)), 0, col)
    with mesh.part('wood'):
        mesh.box((cx, cy + d / 2 - 0.2, sq + ah / 2), (aw, 0.4, ah), 0, P['dark'])      # the door at the back of the passage, shut
    with mesh.part('iron', False):
        for k in range(10):      # the arch: a half disc above the opening
            a0 = math.pi * k / 10; a1 = math.pi * (k + 1) / 10
            mesh.tri((cx, cy - d / 2 - 0.02, sq + ah), (cx - aw / 2 * math.cos(a0), cy - d / 2 - 0.02, sq + ah + aw / 2 * math.sin(a0)),
                     (cx - aw / 2 * math.cos(a1), cy - d / 2 - 0.02, sq + ah + aw / 2 * math.sin(a1)), P['dark'], 0, 0.2)
    with mesh.part('stone'):
        for sg in (-1, 1):
            mesh.box((cx + sg * (aw / 2 + 0.1), cy - d / 2 - 0.1, sq + ah / 2), (0.7, 0.4, ah), 0, tuple(np.array(P['stone']) * 0.9))
    rc = P['roof'][0]; hh = 2.6      # a gable roof, ridge along x
    with mesh.part('roof'):
        for sg in (-1, 1):
            mesh.quad((cx - w / 2 - 0.4, cy + sg * (d / 2 + 0.4), eave), (cx + w / 2 + 0.4, cy + sg * (d / 2 + 0.4), eave),
                      (cx + w / 2 + 0.4, cy, eave + hh), (cx - w / 2 - 0.4, cy, eave + hh), tuple(np.array(rc) * (1.0 if sg < 0 else 0.95)), 0, 0.9)
    with mesh.part('plaster'):
        for sg in (-1, 1):
            mesh.tri((cx + sg * w / 2, cy - d / 2, eave), (cx + sg * w / 2, cy + d / 2, eave), (cx + sg * w / 2, cy, eave + hh), col, 0, 0.8)
        mesh.box((cx, cy - 0.2, eave + hh + 1.1), (1.8, 1.8, 2.6), 0, col)      # the clock turret
    with mesh.part('roof'):
        mesh.cone((cx, cy - 0.2), 1.5, eave + hh + 2.4, eave + hh + 4.6, P['slate'], n=4)
    with mesh.part('stone', False):
        mesh.quad((cx - 0.5, cy - 1.12, eave + hh + 0.9), (cx + 0.5, cy - 1.12, eave + hh + 0.9), (cx + 0.5, cy - 1.12, eave + hh + 1.9),
                  (cx - 0.5, cy - 1.12, eave + hh + 1.9), (0.94, 0.9, 0.78), 0, 0.2)
    with mesh.part('glass', False):
        for sgx in (-1, 1):      # windows over the arcade
            for k in range(2):
                x = cx + sgx * (3.0 + k * 1.6 + 1.0)
                mesh.quad((x - 0.4, cy - d / 2 - 0.05, sq + 3.4), (x + 0.4, cy - d / 2 - 0.05, sq + 3.4), (x + 0.4, cy - d / 2 - 0.05, sq + 5.4),
                          (x - 0.4, cy - d / 2 - 0.05, sq + 5.4), P['glass'], 0, 0.2, 0.3)
