"""The church square on the island (docs/DESIGN.md 7.2, 7.8): the porch before the door of the church, with a flat roof 3.6 m up, and the tower, its
stair, its belfry and its bell (parts/tower.py).
"""
import numpy as np

from ..mesh import P
from . import tower
from ..solids import church as CH
from .blocks import emit_block, tone

STONE = tuple(np.array(P['stone']) * 0.92)


def porch(mesh):
    """The porch (solids/church.py). Under the hand-made art (spec.ART church pieces 'porch') it is the art's collider."""
    with mesh.part('stone'):
        for bl in CH.porch_piers():                                                    # four piers (the wall of the church is the fifth side)
            emit_block(mesh, bl, STONE)
        r = CH.porch_roof()
        mesh.box((0.5 * (r.x0 + r.x1), 0.5 * (r.y0 + r.y1), 0.5 * (r.z0 + r.z1)), (r.x1 - r.x0, r.y1 - r.y0, r.z1 - r.z0), 0.0, STONE, tone(P['stone'], 1.05))


def church_static(mesh, t, blds):
    """Inside the bell tower: its floor, its stair, its belfry and its bell (parts/tower.py). Under the hand-made art (spec.ART church pieces
    'belfry') it is the art's collider."""
    b = next(x for x in blds if x['kind'] == 'tower')
    tower.floor(mesh, b)
    tower.stair(mesh, b)
    tower.belfry(mesh, b)
