"""The walls of the cuts (docs/DESIGN.md 7.13): where a way is cut into a bank, a built dry-stone wall stands along the way and holds it, as at a road in the hills. The body of the wall
is that of the terraces (terraces.terrace_walls): a few straight faces that lean back a little, under a pale cap. Over it the hill goes on behind a narrow ledge.

    hold    the pieces of wall, found on the ground beside the ways, and the ground made to fit them: level with the way before a wall, level with its top behind it
    winged  the same pieces as they are built: a free end goes round a corner and into the bank

The line of a wall is a line of equal distance from the ways, drawn straight within `simplify` m: a line that followed the ground cell by cell bent the face like a curtain. The numbers are land.CUT_WALL.
"""
import numpy as np
import shapely
from scipy.ndimage import binary_closing, distance_transform_edt, gaussian_filter, gaussian_filter1d
from shapely.geometry import LineString, Point
from shapely.ops import unary_union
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
    for filled in L.HOLLOWS['of']:                                              # the bank of a filled hollow rises from its road and needs no wall
        keep = np.where(shapely.contains_xy(shapely.Polygon(filled), T.GX, T.GY), 0.0, keep)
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
            out.append(dict(p=q, low=gaussian_filter1d(low[a:b], 1.0, mode='nearest'), top=top, front=c['off'] + T.RES, ledge=c['ledge'], off_house=c['ground'], bare=False))
    for w in c['placed']:
        corners = np.array([w['a'], *w.get('by', ()), w['b']])
        p = shapely.get_coordinates(LineString(corners).segmentize(c['every']))
        go, at = (np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(q, axis=0).T))]) for q in (p, corners))
        low, top = (np.interp(go, at if np.size(w[k]) == len(at) else (0.0, at[-1]), np.broadcast_to(w[k], max(np.size(w[k]), 2))) for k in ('low', 'top'))
        out.append(dict(p=p, low=low, top=top, front=w['front'], ledge=w.get('ledge', c['ledge']), off_house=w.get('house', c['house']), alone=w.get('alone', False), flush=w.get('flush', False), onto=w.get('onto'), dressed=w.get('dressed'), bare=w.get('bare', False)))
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


def winged(t, blds, beside):
    """The pieces of t['cut_walls'] as they are built. A free end (no other wall, no side of a flight in `beside` within `near` m of it) goes round a corner and on into the bank, step by step
    until the ground or the rock before it stands as high as its top, `turn` m at most and off the houses and the ways: cut off square it showed its thickness and the bank behind it."""
    c = L.CUT_WALL
    lines = [LineString(pc['p']) for pc in t['cut_walls']]
    flights = unary_union(beside)
    off = unary_union([b['poly'] for b in blds] + [LineString(w['p']).buffer(w['w'] / 2) for w in t['ways']])
    lies = lambda q: max(float(T.surface(t['Hc'], *q)), float(t['rock'].height(q[None, 0], q[None, 1])[0]))
    out = []
    for k, pc in enumerate(t['cut_walls']):
        p, low, top = pc['p'], pc['low'], pc['top']
        if pc.get('onto'):
            p, low, top = np.vstack([p, pc['onto']]), np.append(low, low[-1]), np.append(top, top[-1])
        others = unary_union([line for j, line in enumerate(lines) if j != k])
        for first in (True, False):
            e, inner = (0, 1) if first else (-1, -2)
            end = Point(p[e])
            if min(end.distance(others), end.distance(flights)) < c['near']:
                continue
            away = (p[e] - p[inner]) / np.hypot(*(p[e] - p[inner]))              # past the end, and to the left of the line: into the bank
            into = np.array([away[1], -away[0]]) if first else np.array([-away[1], away[0]])
            more, feet = [], []
            for go in np.arange(c['turn_step'], c['turn'] + 1e-6, c['turn_step']):
                q = p[e] + into * go
                if Point(q).distance(off) < c['turn_off'] or Point(q).distance(others) < c['turn_off']:
                    break
                ground = lies(q + away * c['turn_step'])
                more.append(q)
                feet.append(min(ground, top[e], *(lies(q + away * out) for out in (0.0, 0.3, 0.8))) - c['turn_foot'])
                if ground >= top[e]:
                    break
            if len(more) and top[e] - lies(p[e] + away * c['turn_step'] + into * c['turn_step']) > c['turn_high']:
                more, feet = np.array(more), np.array(feet)
                more, feet, tops = (more[::-1], feet[::-1], np.full(len(feet), top[e])) if first else (more, feet, np.full(len(feet), top[e]))
                low = low.copy()                                                         # the corner stands on the lowest ground round it: on a slope its foot hung as a point
                low[e] = min(low[e], *(lies(p[e] + away * u + into * v) for u in (0.0, 0.4, 0.8) for v in (-0.6, -0.3, 0.0))) - c['turn_foot']
                p, low, top = (np.concatenate([a, b] if first else [b, a]) for a, b in ((more, p), (feet, low), (tops, top)))
        # beside a corner that was let down the foot stood as a dark peak where the next point still had the height of an upper way: no point stands over both its neighbours
        flat = np.r_[low[0], np.minimum(low[1:-1], np.maximum(low[:-2], low[2:])), low[-1]]
        out.append(dict(pc, p=p, low=np.where(low - flat > c['turn_foot'], flat, low), top=top))
    return out
