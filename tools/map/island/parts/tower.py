"""The bell tower (docs/DESIGN.md 7.6, 7.8): hollow, with a door on the square, a stair of level landings round its wall up to the belfry and the bell.

The stair: ten flights of 1.3 m, one along each wall in turn (east going north, north going west, west going south, south going east), with a level landing of 1 m by 1 m in each corner:
a flight is 2.2 m long and rises 1.3 m (30 degrees). The belfry floor is the landing at the top and the slab over the middle, the west wall and the south wall; the east and north walls
are open over the last flights (a parapet of 0.95 m closes them: a ledge). The floor of the ground room is the square's level; the door is the one place a body enters.
"""
import numpy as np

from .. import spec
from ..mesh import P
from ..solids import tower as TS
from .blocks import emit_block, slab, tone

STONE = tuple(np.array(P['stone']) * 0.95)
WOOD = tuple(np.array(P['wood']) * 0.75)
BRONZE = (0.55, 0.40, 0.22)


def interior(b):
    """(x0, x1, y0, y1) of the inside of the tower."""
    cx, cy = b['c']
    h = b['w'] / 2 - spec.TOWER['wall']
    return cx - h, cx + h, cy - h, cy + h


def landing_xy(b, k):
    """The centre of corner landing k (0 south-east, 1 north-east, 2 north-west, 3 south-west, then again)."""
    x0, x1, y0, y1 = interior(b)
    L = spec.TOWER['landing']
    return [(x1 - L / 2, y0 + L / 2), (x1 - L / 2, y1 - L / 2), (x0 + L / 2, y1 - L / 2), (x0 + L / 2, y0 + L / 2)][k % 4]


def landing_z(k):
    return 24.6 + spec.TOWER['rise'] * k


def tower_shell(mesh, b, zbot, eave, col):
    """The walls of the tower (island/solids/tower.py): a door on the south face, and in the belfry two openings in each face. Solid."""
    with mesh.part('plaster'):
        for bl in TS.tower_walls(zbot, eave):
            emit_block(mesh, bl, col)


def stair(mesh, b):
    """The stair: ten flights and eleven landings, each flight with its rail on the well's side. The rail is solid: beside the ninth flight, whose steps rise past the
    belfry floor's edge, a body half off the flight was lifted by it with its head into the floor's slab, and hung there."""
    T = spec.TOWER
    L, wd, th = T['landing'], T['stair_w'], 0.45
    with mesh.part('wood'):
        for k in range(T['flights'] + 1):                                                           # the landings (level, 0.45 m thick)
            x, y = landing_xy(b, k)
            mesh.box((x, y, landing_z(k) - th / 2), (L, L, th), 0.0, WOOD, tone(P['wood'], 1.05))
        for k in range(T['flights']):                                                               # the flights, each from the edge of one landing to the edge of the next
            (xa, ya), (xb, yb) = landing_xy(b, k), landing_xy(b, k + 1)
            u = np.array([xb - xa, yb - ya]); u /= np.linalg.norm(u)
            p0 = np.array([xa, ya]) + u * L / 2; p1 = np.array([xb, yb]) - u * L / 2
            slab(mesh, p0, p1, wd, landing_z(k) - th, landing_z(k + 1) - th, th, WOOD, tone(P['wood'], 1.05))
            high, edge = T['rail']
            well = np.array([-u[1], u[0]]) * (wd / 2 - edge)                                         # the stair turns left round the well
            slab(mesh, p0 + well, p1 + well, 2 * edge, landing_z(k), landing_z(k + 1), high, P['dark'])


def belfry(mesh, b):
    """The belfry floor (the middle, the west strip and the south strip), the parapets on the two open sides, the bell on its beam."""
    x0, x1, y0, y1 = interior(b)
    L = spec.TOWER['landing']
    zt = landing_z(spec.TOWER['flights'])
    th = 0.4
    with mesh.part('wood'):
        for (a0, a1, b0, b1) in ((x0, x0 + L, y0, y1), (x0 + L, x1, y0, y0 + L), (x0 + L, x1 - L, y0 + L, y1 - L)):
            mesh.box((0.5 * (a0 + a1), 0.5 * (b0 + b1), zt - th / 2), (a1 - a0, b1 - b0, th), 0.0, WOOD, tone(P['wood'], 1.05))
        for (a0, a1, b0, b1) in ((x1 - L - 0.12, x1 - L, y0 + L, y1 - L), (x0 + L, x1 - L, y1 - L - 0.12, y1 - L)):      # parapets on the edge of the floor over the open stairwell (0.95 m: a ledge)
            mesh.box((0.5 * (a0 + a1), 0.5 * (b0 + b1), zt + 0.475), (a1 - a0, b1 - b0, 0.95), 0.0, tone(WOOD, 0.9))
    cx, cy = b['c']
    zb = zt + 0.9
    with mesh.part('iron'):                                                                         # the bell: a beam over the middle and a bronze bell hanging from it
        mesh.box((cx, cy, spec.TOWER['belfry'][1] - 0.4), (3.6, 0.3, 0.3), 0.0, tone(WOOD, 0.7))
        mesh.cyl((cx, cy), 0.8, 0.42, zb, zb + 1.4, BRONZE, n=14, capcol=tone(BRONZE, 0.8))
        mesh.cyl((cx, cy), 0.12, 0.12, zb + 1.4, spec.TOWER['belfry'][1] - 0.4, P['dark'], n=6)
    with mesh.part('wood', False):
        mesh.box((cx, cy, zb + 0.1), (0.14, 1.9, 0.14), 0.0, tone(WOOD, 0.6))                      # the clapper: a bar across the lip of the bell


def floor(mesh, b):
    """The floor of the ground room: the level of the square, 0.2 m over the ground that the tower stands on."""
    x0, x1, y0, y1 = interior(b)
    with mesh.part('paving'):
        mesh.box((0.5 * (x0 + x1), 0.5 * (y0 + y1), 24.6 - 0.1), (x1 - x0, y1 - y0, 0.2), 0.0, (0.66, 0.60, 0.52))
