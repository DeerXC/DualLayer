"""What is under the rock (docs/DESIGN.md 7.5, 7.7, 8.4): the sea caves and the stair that climbs through the headland to the crypt.

The ground is a height field, so a tunnel cannot be dug in it: it is built as its own solids (a floor that is the way, two walls, a ceiling) and the cells of the ground that its volume
would cut through are taken out (`holes`), which opens the mouth in the cliff. Everywhere else the ground lies over the tunnel (`clearance` holds it). The ways that it follows are
`caveramp`, `cavestair` and `crypt` of ways.py (underground: not streets of the town file); the line is the way of ways.py with a level landing at every turn, where the height does not change,
so that a corner is a flat square and never a fold: a stair that turns on a slope has a step.
"""
import numpy as np
from shapely import contains_xy
from shapely.geometry import LineString, Point

from .. import spec, terrain as T
from ..geo import densify
from ..mesh import P
from .blocks import prism_along, tone

WIDTH = 2.4              # clear width of the stair tunnel
HEIGHT = 2.6             # clear height over the floor, measured straight up
CEIL = 0.4               # the ceiling slab
WALL = 0.5
FLOOR = 0.9              # the floor slab is this deep under the way
LAND = 2.2               # the level landing at a turn: this far on each side of the corner (more than the half width of the tunnel with its walls, 1.7 m: a mitre must not fold)
TURN = 15.0              # a change of direction of more than this many degrees is a turn (a landing: even a gentle bend would fold the mitre of the walls)
STONE = tuple(np.array(P['stone']) * 0.78)
HALL = dict(x0=-47.0, x1=-41.0, y0=7.0, y1=10.4)           # the crypt: a level hall 6 m by 3.4 m at the end of the stair, floor at spec.CRYPT_Z
DOOR = (-45.0, -43.0)                                      # the doorway of the stair in the south wall of the hall
WAYS = (('caveramp', 'cavestair'),)


def way(t, wid):
    return next(w for w in t['ways'] if w['id'] == wid)


def landed(pts, z0, z1, land=LAND, turn=TURN):
    """The points of a polyline every 0.5 m and a height for each: z0 at the start, z1 at the end, rising evenly except on the landings (level, `land` metres either side of a turn)."""
    p = densify(np.asarray(pts, float), 0.5)
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    d = np.diff(np.asarray(pts, float), axis=0)
    ang = np.degrees(np.arctan2(d[:, 1], d[:, 0]))
    flat = np.zeros(len(p), bool)
    corner_s = np.r_[0, np.cumsum(np.hypot(*d.T))]
    for k in range(1, len(pts) - 1):
        if abs((ang[k] - ang[k - 1] + 180) % 360 - 180) > turn:
            flat |= np.abs(s - corner_s[k]) < land - 1e-6
    step = np.where(flat[1:] & flat[:-1], 0.0, np.diff(s))
    climbed = np.r_[0, np.cumsum(step)]
    return p, z0 + (z1 - z0) * climbed / max(climbed[-1], 1e-9)


def line(t):
    """The tunnel as one line and its heights: the points of the ramp and of the stair as one polyline (a turn at their junction needs its landing too), from the height of the first to
    that of the last, rising evenly except on the landings."""
    pts = np.concatenate([way(t, WAYS[0][0])['pts'], way(t, WAYS[0][1])['pts'][1:]])
    return landed(pts, float(way(t, WAYS[0][0])['z'][0]), float(way(t, WAYS[0][1])['z'][-1]))


def stations(p, z):
    """The points of the line that the solids are built on: every point of a slope, and of a level landing only its two ends and its corner. (Nearer stations would fold the mitre of the
    corner: the offset of the walls from the line, 1.7 m, is more than the half metre between two points.)"""
    keep = np.ones(len(p), bool)
    level = np.r_[False, np.abs(np.diff(z)) < 1e-9]
    level = level & np.r_[np.abs(np.diff(z)) < 1e-9, False]                # a point with level ground on both sides
    d = np.diff(p, axis=0)
    ang = np.arctan2(d[:, 1], d[:, 0])
    turns = np.r_[False, np.abs(np.angle(np.exp(1j * np.diff(ang)))) > np.radians(4.0), False]
    keep &= ~(level & ~turns)
    return p[keep], z[keep]


def tunnel(mesh, t, moment):
    """The tunnel: a floor that is the way, two walls and a ceiling, each one continuous solid along the line."""
    half = WIDTH / 2
    p, z = stations(*line(t))
    with mesh.part('stone'):
        prism_along(mesh, p, z, -half - WALL, half + WALL, -FLOOR, 0.0, STONE, tone(P['stone'], 0.95), caps=False, every=1)
        prism_along(mesh, p, z, half, half + WALL, -0.2, HEIGHT + 0.4, STONE, caps=False, every=1)
        prism_along(mesh, p, z, -half - WALL, -half, -0.2, HEIGHT + 0.4, STONE, caps=False, every=1)
        prism_along(mesh, p, z, -half - WALL, half + WALL, HEIGHT, HEIGHT + CEIL, tone(STONE, 0.9), caps=False, every=1)


def crypt(mesh, t, moment):
    """The crypt hall: a floor, walls and a ceiling at 2.6 m. The stair comes in through the doorway in the middle of its south wall."""
    h = HALL
    z = spec.CRYPT_Z
    cx, cy = 0.5 * (h['x0'] + h['x1']), 0.5 * (h['y0'] + h['y1'])
    wh = HEIGHT + 0.6
    sx, sy = h['x1'] - h['x0'] + 2 * WALL, h['y1'] - h['y0'] + 2 * WALL
    with mesh.part('stone'):
        mesh.box((cx, cy, z - FLOOR / 2), (sx, sy, FLOOR), 0.0, STONE)
        mesh.box((cx, cy, z + HEIGHT + CEIL / 2), (sx, sy, CEIL), 0.0, tone(STONE, 0.9))
        mesh.box((cx, h['y1'] + WALL / 2, z + wh / 2), (sx, WALL, wh), 0.0, STONE)                                            # north
        for xx in (h['x0'] - WALL / 2, h['x1'] + WALL / 2):                                                                  # west, east
            mesh.box((xx, cy, z + wh / 2), (WALL, h['y1'] - h['y0'], wh), 0.0, STONE)
        for (x0, x1) in ((h['x0'] - WALL, DOOR[0]), (DOOR[1], h['x1'] + WALL)):                                              # the south wall, with the doorway between
            mesh.box((0.5 * (x0 + x1), h['y0'] - WALL / 2, z + wh / 2), (x1 - x0, WALL, wh), 0.0, STONE)


def holes(t):
    """The cells of the ground that the tunnel would cut through: the mouth in the cliff (a cell whose ground is not over the ceiling is taken out)."""
    mask = np.zeros(t['Hc'].shape, bool)
    lp, lz = line(t)
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(lp, axis=0).T))]
    ln = LineString(lp)
    near = ln.buffer(WIDTH / 2 + WALL + 0.3, cap_style=2)                      # flat ends: nothing is taken out beyond the start of the tunnel
    win = T.window(near.bounds)
    cells = contains_xy(near, T.GX[win], T.GY[win])
    xs, ys = T.GX[win][cells], T.GY[win][cells]
    zf = np.interp([ln.project(Point(x, y)) for x, y in zip(xs, ys)], d, lz)
    cut = np.zeros(cells.shape, bool)
    cut[cells] = t['Hc'][win][cells] < zf + HEIGHT + CEIL + 0.3
    mask[win] = cut
    return mask


def clearance(t):
    """The least height of the ground over the top of the ceiling of the tunnel, outside the holes (metres): 0.3 or more is the rule (not the first metre: the landing of the cliff stair)."""
    h = holes(t)
    lp, lz = line(t)
    worst = 99.0
    for p, z in list(zip(lp, lz))[2:]:
        iy, ix = T.cell(p[0], p[1])
        if not h[iy, ix]:
            worst = min(worst, float(t['Hc'][iy, ix]) - (float(z) + HEIGHT + CEIL))
    return worst
