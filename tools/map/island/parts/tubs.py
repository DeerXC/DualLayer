"""What holds the plants of the paving (DESIGN 6.13, land.PLANTS tubs): a clay pot, a planter of boards, a pit in the paving with a kerb of stone, a seat of stone round a tree. They are solid, so the
body goes round them; the plants in them are rows of parts/planting.py.
"""
import math

from shapely import affinity
from shapely.geometry import box

from .. import land as L, spec, terrain as T
from ..mesh import P
from .blocks import stop, tone

CLAY = (0.72, 0.42, 0.28)
EARTH = (0.33, 0.27, 0.21)
SINK = 0.05                  # metres a holder goes into the paving, which the art draws a little over or under the plan's ground


def tubs(t):
    """(kind, size, holder, x, y, the ground, the turn in radians) of each row of land.PLANTS tubs."""
    return [(kind, size, holder, x, y, T.height_at(t['Hc'], x, y), math.radians(turn)) for kind, x, y, size, holder, turn in L.PLANTS['tubs']]


def roots(tub):
    """Where the plants of a tub stand: (x, y, the top of the earth)."""
    _kind, _size, holder, x, y, z, turn = tub
    h = L.PLANTS['holders'][holder]
    return [(x + s * math.cos(turn), y + s * math.sin(turn), z + h['h'] - L.PLANTS['holders']['soil']) for s in h['at']]


def tub_square(tub):
    """The outline of a square holder in plan."""
    _kind, _size, holder, x, y, _z, turn = tub
    return affinity.rotate(box(*(v + s * L.PLANTS['holders'][holder]['side'] / 2 for s in (-1, 1) for v in (x, y))), turn, use_radians=True)


def pot(mesh, x, y, z, r, h, solid=True):
    """A clay pot, narrower at its foot, with a thick rim and earth in it."""
    with mesh.part('trim', solid):
        mesh.cyl((x, y), 0.68 * r, 0.94 * r, z - SINK, z + 0.84 * h, CLAY, n=16, cap=False)
        mesh.cyl((x, y), 1.04 * r, 1.04 * r, z + 0.84 * h, z + h, tone(CLAY, 1.08), n=16)
    with mesh.part('stone', False):
        mesh.cyl((x, y), 0.86 * r, 0.86 * r, z + h - 0.02, z + h + 0.004, EARTH, n=16)


def draw_tubs(mesh, t):
    """Every holder of the island."""
    for _kind, _size, holder, x, y, z, turn in tubs(t):
        h = L.PLANTS['holders'][holder]
        if holder == 'pot':
            pot(mesh, x, y, z, h['r'], h['h'])
            continue
        if holder == 'planter':
            long, wide, board, role, col = h['long'], h['wide'], 0.05, 'wood', tone(P['wood'], 1.25)
        else:
            long, wide, board, role, col = h['side'], h['side'], h['kerb'], 'stone', tone(P['stone'], 1.05)
        sink = SINK
        if holder == 'seat':                                                # built stone: its foot goes down to the lowest ground under it
            sink += max(z - min(float(T.surface(t['Hc'], *p)) for p in tub_square((_kind, _size, holder, x, y, z, turn)).exterior.coords), 0.0)
        mid, tall = z + 0.5 * (h['h'] - sink), h['h'] + sink
        c, s = math.cos(turn), math.sin(turn)
        blocks = h['h'] > spec.STEP / 2                                     # a planter stops the body; the kerb of a pit is walked over
        if blocks:
            stop(mesh, x, y, z, long, wide, turn)
        with mesh.part(role, not blocks):
            for side in (-1, 1):                                            # the two long boards, then the two ends between them
                off = side * 0.5 * (wide - board)
                mesh.box((x - s * off, y + c * off, mid), (long, board, tall), turn, col)
                off = side * 0.5 * (long - board)
                mesh.box((x + c * off, y + s * off, mid), (board, wide - 2 * board, tall), turn, col)
        soil = h['h'] - L.PLANTS['holders']['soil']
        with mesh.part('stone', not blocks):
            mesh.box((x, y, z + 0.5 * (soil - SINK)), (long - 2 * board, wide - 2 * board, soil + SINK), turn, EARTH)
