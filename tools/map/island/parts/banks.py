"""The banks beside the ways (docs/DESIGN.md 7.13): where the ground itself stands steep beside a way, and neither a wall of a cut (cutwalls.py) nor the rock
(sculpted.py) has room before it, the ground is a wall: its face is laid stone and its brim carries a coping.

    bank_faces  which triangles of the ground are such a face
    walled      which of them are walls: the others, with no house and no wall near, are bare rock
    lay_coping  the slabs along the brims of the walls

WHY the face and not the map of the kinds: that map is laid on the ground from above, so a sheer face lies in one line of it, and one texel of grass or earth was
drawn down the whole height as a stripe. The shape, the ways and the collider stay as they are. The numbers are land.BANKS.
"""
import numpy as np
import shapely
from scipy.ndimage import distance_transform_edt, maximum_filter, minimum_filter
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from shapely.geometry import LineString

from .. import land as L, terrain as T
from ..mesh import P
from .beds import at_grid
from .blocks import miter_offsets, tone
from .terraces import runs


def bank_faces(tris, t):
    """Which triangles (n, 3, 3) of the ground are the face of a held bank: steeper than `steep`, within `reach` m of a way in plan and `up` m of it in height, where the
    ground rises no more than `most` m (a higher face is rock), outside the boxes `leave`."""
    c, H = L.BANKS, t['Hc']
    away, near = distance_transform_edt(~(t['lane'] | t['quay']), return_indices=True)
    mid = tris.mean(axis=1)
    n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    steep = np.abs(n[:, 2]) < np.cos(np.radians(c['steep'])) * np.linalg.norm(n, axis=1)
    out = np.zeros(len(tris), bool)
    k = np.flatnonzero(steep)
    x, y = mid[k, 0], mid[k, 1]
    size = 2 * int(round(c['window'] / T.RES)) + 1
    rise = maximum_filter(H, size) - minimum_filter(H, size)
    iy, ix = np.clip(np.rint((y - T.Y0) / T.RES).astype(int), 0, T.NY - 1), np.clip(np.rint((x - T.X0) / T.RES).astype(int), 0, T.NX - 1)
    way = H[near[0][iy, ix], near[1][iy, ix]]
    out[k] = (at_grid(away * T.RES, x, y) < c['reach']) & (np.abs(mid[k, 2] - way) < c['up']) & (rise[iy, ix] < c['most']) & t['land'][iy, ix]
    for x0, y0, x1, y1 in c['leave']:
        out[k] &= ~((x > x0) & (x < x1) & (y > y0) & (y < y1))
    return large(tris, out, steep, c)


def large(tris, face, steep, c):
    """The faces that are walls: pieces of `area` m2 and `high` m or more (a smaller one is a lump in the slope), of which the share `sheer` stands steeper than `upright` degrees
    and which bend no more than `bend` (0 a plane, 1 a ring): on a slope or round a boulder the courses follow the folds like paper. A steep triangle between two of a piece belongs to it, or a hole of earth stood in the wall."""
    k = np.flatnonzero(steep)
    if not len(k):
        return face
    _, corner = np.unique(np.round(tris[k].reshape(-1, 3), 3), axis=0, return_inverse=True)
    corner = corner.reshape(-1, 3)
    for _ in range(2):
        shared = np.bincount(corner[face[k]].ravel(), minlength=corner.max() + 1) > 0
        face[k[shared[corner].all(axis=1)]] = True
    f = np.flatnonzero(face[k])
    graph = coo_matrix((np.ones(3 * len(f)), (np.repeat(np.arange(len(f)), 3), len(f) + corner[f].ravel())), shape=(len(f) + corner.max() + 1,) * 2)
    piece = connected_components(graph, directed=False)[1][:len(f)]
    tri = tris[k[f]]
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]) / 2
    own = np.linalg.norm(n, axis=1)
    area = np.bincount(piece, own)
    sheer = np.bincount(piece, own * (np.abs(n[:, 2]) < np.cos(np.radians(c['upright'])) * own)) / area
    level = n[:, :2] / np.linalg.norm(n[:, :2], axis=1)[:, None] * own[:, None]
    bend = 1.0 - np.hypot(*(np.bincount(piece, level[:, k]) for k in (0, 1))) / area
    top, low = np.full(len(area), -np.inf), np.full(len(area), np.inf)
    np.maximum.at(top, piece, tri[..., 2].max(axis=1)); np.minimum.at(low, piece, tri[..., 2].min(axis=1))
    out = np.zeros(len(tris), bool)
    good = (area >= c['area']) & (top - low >= c['high']) & (sheer >= c['sheer']) & (bend <= c['bend'])
    out[k[f[good[piece]]]] = True
    return out


def walled(tris, face, t, blds):
    """Which triangles of the faces are laid stone: those of a piece that comes within `held` m of a house or of a wall of a cut. WHY: a wall in a slope with nothing to hold and
    nothing to join read as a mistake; the same face as bare rock belongs to the hill."""
    k = np.flatnonzero(face)
    out = np.zeros(len(tris), bool)
    if not len(k):
        return out
    _, corner = np.unique(np.round(tris[k].reshape(-1, 3), 3), axis=0, return_inverse=True)
    corner = corner.reshape(-1, 3)
    graph = coo_matrix((np.ones(3 * len(k)), (np.repeat(np.arange(len(k)), 3), len(k) + corner.ravel())), shape=(len(k) + corner.max() + 1,) * 2)
    piece = connected_components(graph, directed=False)[1][:len(k)]
    built = shapely.union_all([b['poly'] for b in blds] + [LineString(np.array(w['p'])[:, :2]) for w in t['cut_walls']])
    near = shapely.distance(shapely.points(tris[k].mean(axis=1)[:, :2]), built) < L.BANKS['held']
    out[k] = np.bincount(piece, near)[piece] > 0
    return out


def brims(tris, face):
    """The upper edges of the faces: lines (N, 3), the bank on their left, where a triangle of a face meets ground that is none over its foot."""
    key = np.round(tris, 3)
    edges = {}
    for i in np.flatnonzero(face):
        for a, b, low in ((0, 1, 2), (1, 2, 0), (2, 0, 1)):
            p, q = tuple(key[i, a]), tuple(key[i, b])
            edges.setdefault(frozenset((p, q)), []).append((p, q, key[i, low]))
    lines = []
    for ends, uses in edges.items():
        if len(uses) != 1 or len(ends) < 2:
            continue                                                       # inside the face
        p, q, low = uses[0]
        if min(p[2], q[2]) > low[2] + 0.05 and np.hypot(q[0] - p[0], q[1] - p[1]) > 0.02:
            out = np.array(low[:2]) - np.array(p[:2])                      # the side the face falls to
            side = (q[0] - p[0]) * out[1] - (q[1] - p[1]) * out[0]
            lines.append((q, p) if side > 0 else (p, q))
    if not lines:
        return []
    merged = shapely.line_merge(shapely.MultiLineString([[a, b] for a, b in lines]), directed=True)
    return [np.array(g.coords) for g in shapely.get_parts(merged)]


def lay_coping(mesh, tris, face, t):
    """Slabs of stone along every brim longer than `length` m, none on a way or a flight."""
    c = L.BANKS
    away, near = distance_transform_edt(~(t['lane'] | t['quay'] | t['flights']), return_indices=True)
    level = t['Hc'][tuple(near)]                                           # of the nearest way: one far under a brim is the way that the wall stands beside
    col = tone(P['stone'], L.TERRACE_WALL['tone']['cap'])
    for line in brims(tris, face):
        s = LineString(line).simplify(c['simplify'])
        if s.length < c['length']:
            continue
        p = shapely.get_coordinates(s.segmentize(0.5), include_z=True)
        flat = LineString(line[:, :2])                                     # the heights of the brim itself: straightened in plan alone, a slab hung over a dip
        go = np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(line[:, :2], axis=0).T))])
        p[:, 2] = np.interp(shapely.line_locate_point(flat, shapely.points(p[:, :2])), go, line[:, 2])
        free = (at_grid(away * T.RES, p[:, 0], p[:, 1]) > c['clear']) | (p[:, 2] - at_grid(level, p[:, 0], p[:, 1]) > c['high'])
        run = np.hypot(*np.diff(p[:, :2], axis=0).T)
        gentle = np.abs(np.diff(p[:, 2])) < c['fall'] * run                    # a slab lies on a brim, it does not hang down one
        free &= np.append(gentle, True) & np.insert(gentle, 0, True)
        for a, b in runs(free):
            if np.hypot(*np.diff(p[a:b, :2], axis=0).T).sum() >= c['length']:
                slabs(mesh, p[a:b], col)


def slabs(mesh, p, col):
    """The slabs of one line p (N, 3)."""
    c = L.BANKS
    m = miter_offsets(p[:, :2])
    front, back = p[:, :2] - m * c['proud'], p[:, :2] + m * c['deep']
    top, low = p[:, 2] + c['over'], p[:, 2] + c['over'] - c['thick']
    at = lambda xy, z, i: (float(xy[i, 0]), float(xy[i, 1]), float(z[i]))
    with mesh.part('stone', False):
        for i in range(len(p) - 1):
            j = i + 1
            mesh.quad(at(front, top, i), at(front, top, j), at(back, top, j), at(back, top, i), col)
            mesh.quad(at(front, low, i), at(front, low, j), at(front, top, j), at(front, top, i), col)
            mesh.quad(at(back, low, j), at(back, low, i), at(back, top, i), at(back, top, j), col)
            mesh.quad(at(back, low, i), at(back, low, j), at(front, low, j), at(front, low, i), col)
        for i, turn in ((0, 1), (len(p) - 1, -1)):
            q = [at(front, low, i), at(front, top, i), at(back, top, i), at(back, low, i)][::turn]
            mesh.quad(*q, col)
