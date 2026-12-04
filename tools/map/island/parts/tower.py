"""The bell tower (docs/DESIGN.md 8.4, 8.5, 7.6): hollow, with a door on the square, a stair of level landings round its wall up to the belfry, the bell and its gold wheel.

The stair: ten flights of 1.3 m, one along each wall in turn (east going north, north going west, west going south, south going east), with a level landing of 1 m by 1 m in each corner:
a flight is 2.2 m long and rises 1.3 m (30 degrees). The belfry floor is the landing at the top and the slab over the middle, the west wall and the south wall; the east and north walls
are open over the last flights (a parapet of 0.95 m closes them: a ledge). The floor of the ground room is the square's level; the door is the one place a body enters.
"""
import numpy as np

from .. import spec
from ..mesh import P
from .blocks import slab, tone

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
    """The walls of the tower: a door on the south face, and in the belfry two openings in each face. Solid."""
    cx, cy = b['c']
    w = b['w']; th = spec.TOWER['wall']
    z_open0, z_open1 = spec.TOWER['belfry']
    d0, d1 = spec.TOWER['door']
    zd = 24.6 + spec.TOWER['door_h']
    with mesh.part('plaster'):
        def seg(x0, x1, y0, y1, z0, z1):
            if x1 - x0 > 0.02 and y1 - y0 > 0.02 and z1 - z0 > 0.02:
                mesh.box((0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)), (x1 - x0, y1 - y0, z1 - z0), 0.0, col)
        xa, xb, ya, yb = cx - w / 2, cx + w / 2, cy - w / 2, cy + w / 2
        # the south face: a door, and above it the wall up to the belfry
        seg(xa, d0, ya, ya + th, zbot, z_open0); seg(d1, xb, ya, ya + th, zbot, z_open0); seg(d0, d1, ya, ya + th, zd, z_open0)
        # the other three faces: whole up to the belfry
        seg(xa, xb, yb - th, yb, zbot, z_open0)
        seg(xa, xa + th, ya + th, yb - th, zbot, z_open0); seg(xb - th, xb, ya + th, yb - th, zbot, z_open0)
        # the belfry: piers at the corners and between two openings of 1.2 m on each face, a band over them
        piers = [(-w / 2, -w / 2 + 1.0), (-0.3, 0.3), (w / 2 - 1.0, w / 2)]
        for (u0, u1) in piers:
            seg(cx + u0, cx + u1, ya, ya + th, z_open0, z_open1); seg(cx + u0, cx + u1, yb - th, yb, z_open0, z_open1)
            seg(xa, xa + th, cy + u0, cy + u1, z_open0, z_open1); seg(xb - th, xb, cy + u0, cy + u1, z_open0, z_open1)
        seg(xa, xb, ya, ya + th, z_open1, eave); seg(xa, xb, yb - th, yb, z_open1, eave)
        seg(xa, xa + th, ya + th, yb - th, z_open1, eave); seg(xb - th, xb, ya + th, yb - th, z_open1, eave)
        seg(xa + th, xb - th, ya + th, yb - th, eave - 0.45, eave)                                  # the ceiling of the belfry, under the spire


def stair(mesh, b):
    """The stair: ten flights and eleven landings, the belfry floor, the parapets."""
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


def belfry(mesh, b, moment):
    """The belfry floor (the middle, the west strip and the south strip), the parapets on the two open sides, the bell on its beam and the gold wheel at the foot of the tower."""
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
        mesh.box((cx, cy, zb + 0.1), (0.14, 1.9, 0.14), 0.0, tone(WOOD, 0.6))                      # the clapper stays, its rope gone: a bar across the lip of the bell


def wheel_xy(b):
    """The place of the gold wheel: on the west wall of the ground room, at the height of a hand."""
    x0, x1, y0, y1 = interior(b)
    return x0 + 0.25, 0.5 * (y0 + y1) + 0.2


def floor(mesh, b):
    """The floor of the ground room: the level of the square, 0.2 m over the ground that the tower stands on."""
    x0, x1, y0, y1 = interior(b)
    with mesh.part('paving'):
        mesh.box((0.5 * (x0 + x1), 0.5 * (y0 + y1), 24.6 - 0.1), (x1 - x0, y1 - y0, 0.2), 0.0, (0.66, 0.60, 0.52))
