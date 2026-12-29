"""The walls of the cuts (docs/DESIGN.md 7.13): where a way is cut into a bank, a built dry-stone wall stands along the way and holds it, as at a road in the hills. The body of the wall
is that of the terraces (terraces.terrace_walls): a few straight faces that lean back a little, under a pale cap. Over it the hill goes on behind a narrow ledge.

    hold    the pieces of wall, found on the ground beside the ways, and the ground made to fit them: level with the way before a wall, level with its top behind it

The line of a wall is a line of equal distance from the ways, drawn straight within `simplify` m: a line that followed the ground cell by cell bent the face like a curtain. The numbers are land.CUT_WALL.
"""
import numpy as np
import shapely
from scipy.ndimage import binary_closing, distance_transform_edt, gaussian_filter, gaussian_filter1d
from shapely.geometry import LineString
from skimage.measure import find_contours

from .. import land as L, terrain as T
from .beds import at_grid
from .terraces import normals, runs


def ways_edges(level):
    """The lines that run `off` m beside the level ways (a mask of the grid), each as points (N, 2) with the ways on its right: straight pieces, their corners kept."""
    c = L.CUT_WALL
    away = (distance_transform_edt(~level) - distance_transform_edt(level)) * T.RES
    away = gaussian_filter(away, c['round'] / T.RES)
    gy, gx = np.gradient(away, T.RES)
    for rc in find_contours(away, c['off']):
        line = LineString(np.stack([T.X0 + rc[:, 1] * T.RES, T.Y0 + rc[:, 0] * T.RES], 1)).simplify(c['simplify'])
        if line.length < c['length']:
            continue
        p = shapely.get_coordinates(line.segmentize(c['every']))
        n = normals(p)
        up = at_grid(gx, p[:, 0], p[:, 1]) * n[:, 0] + at_grid(gy, p[:, 0], p[:, 1]) * n[:, 1]
        yield p if up.sum() > 0 else p[::-1]


def hold(t):
    """The pieces of wall, as terraces.plan gives them (p, top, low), and the ground t['Hc'] cut and filled to them. A point of a line keeps its wall where the ground rises `rise` m or more
    over the way within `reach` m behind it, off the houses, the flights, the terraces, the other ways and the plants put by hand. No wall is over `most` m: a higher cut is a wall with the
    rock over it."""
    c, H = L.CUT_WALL, t['Hc']
    level = (t['lane'] | t['quay']) & ~t['stairm']
    way = H[tuple(distance_transform_edt(~level, return_distances=False, return_indices=True))]
    keep = distance_transform_edt(~(t['footprint'] | t['terraced'] | t['hole'])) * T.RES - c['house']
    keep = np.minimum(keep, distance_transform_edt(~(t['stairm'] | t['flights'])) * T.RES - c['flight'])
    for _kind, x, y, _size in L.PLANTS['placed']:
        keep = np.minimum(keep, np.hypot(T.GX - x, T.GY - y) - c['plant'])
    for x0, y0, x1, y1 in L.OPEN_SLOTS:
        keep = np.where((T.GX > x0) & (T.GX < x1) & (T.GY > y0) & (T.GY < y1), 0.0, keep)
    around = distance_transform_edt(~(t['lane'] | t['quay'])) * T.RES
    out = []
    for p in ways_edges(level):
        n = normals(p)
        at = lambda f, d: at_grid(f, *(p + n * d).T)
        low = at(way, 0.0)
        high = np.max([at(H, d) for d in np.arange(0.0, c['reach'] + 0.01, 0.25)], axis=0)
        clear = np.min([at(keep, d) for d in (-0.3, 0.0, 0.5, c['ledge'])], axis=0) > 0.0
        clear &= (at(around, c['ledge']) > c['off']) & (at(t['land'].astype(float), c['ledge']) > 0.5)
        ok = clear & (high - low > c['rise'])
        ok = binary_closing(np.pad(ok, 2), np.ones(3, bool))[2:-2] & clear & (high - low > 0.5 * c['rise'])
        for a, b in runs(ok):
            q = p[a:b]
            if b - a < 3 or LineString(q).length < c['length']:
                continue
            tall = gaussian_filter1d(np.minimum(high - low, c['most'])[a:b], 1.5, mode='nearest')
            top = low[a:b] + tall                                             # a coping does not sag between two higher places: a hollow is filled to the lower of them, `sag` m at most
            top = np.minimum(np.minimum(np.maximum.accumulate(top), np.maximum.accumulate(top[::-1])[::-1]), top + c['sag'])
            out.append(dict(p=q, low=gaussian_filter1d(low[a:b], 1.0, mode='nearest'), top=top, front=c['off'] + T.RES, ledge=c['ledge'], off_house=c['ground']))
    for w in c['placed']:
        corners = np.array([w['a'], *w.get('by', ()), w['b']])
        p = shapely.get_coordinates(LineString(corners).segmentize(c['every']))
        go, at = (np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(q, axis=0).T))]) for q in (p, corners))
        low, top = (np.interp(go, at if np.size(w[k]) == len(at) else (0.0, at[-1]), np.broadcast_to(w[k], max(np.size(w[k]), 2))) for k in ('low', 'top'))
        out.append(dict(p=p, low=low, top=top, front=w['front'], ledge=w.get('ledge', c['ledge']), off_house=w.get('house', c['house']), alone=w.get('alone', False), flush=w.get('flush', False)))
    houses = distance_transform_edt(~t['footprint']) * T.RES
    for pc in out:
        ls = LineString(pc['p'])
        win = T.window(ls.buffer(max(pc['ledge'], pc['front']) + T.RES).bounds)
        pts = shapely.points(T.GX[win], T.GY[win])
        s, d = shapely.line_locate_point(ls, pts), shapely.distance(ls, pts)
        q, ahead = (shapely.get_coordinates(shapely.line_interpolate_point(ls, np.minimum(s + e, ls.length)).ravel()).reshape(*s.shape, 2) for e in (0.0, 0.05))
        left = (ahead - q)[..., 0] * (T.GY[win] - q[..., 1]) - (ahead - q)[..., 1] * (T.GX[win] - q[..., 0]) > 0
        along = shapely.line_locate_point(ls, shapely.points(pc['p']))
        inside = (s > 1e-6) & (s < ls.length - 1e-6) & ~t['kept'][win] & (houses[win] > pc['off_house'])
        H[win] = np.where(inside & left & (d <= pc['ledge']), np.interp(s, along, pc['top']), H[win])
        H[win] = np.where(inside & ~left & (d <= pc['front']), np.minimum(H[win], np.interp(s, along, pc['low'])), H[win])
    return out
