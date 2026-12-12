"""The walls of the terraces (docs/DESIGN.md 7.13, 14 The ground step 5): each step of a terrace is a built dry-stone wall along its line of equal height, with a pale cap and
a shaded foot, standing on the lower tread and holding the upper one. The height field keeps the level treads and a step between them (terrain.terrace); the wall is a
solid built over that step, so the body stands on its cap and climbs it as a ledge (DESIGN 7.4).

    plan           the pieces of wall: the lines of the steps (terrain.terrace), kept where the step is a ledge, no way or house has cut it and none is near
    near           the ground near the walls (what an olive keeps clear of)
    slide          the ground's vertices near a wall pulled in plan to its face or its back, so the step of the ground lies inside the wall
    terrace_walls  the walls as triangles

The numbers are land.TERRACE_WALL. The tiers of the capes (5 m, terrain.tiers) are not walled: they are rock, part of the relief, and become rock faces with the cliffs (step 6).
"""
import numpy as np
import shapely
from shapely.geometry import LineString
from shapely.ops import unary_union

from .. import land as L, terrain as T, spec
from ..mesh import P
from .blocks import miter_offsets, tone


def nearest(p):
    """(iy, ix): the point of the grid nearest to each of the points p (N, 2)."""
    return (np.clip(np.rint((p[:, 1] - T.Y0) / T.RES).astype(int), 0, T.NY - 1), np.clip(np.rint((p[:, 0] - T.X0) / T.RES).astype(int), 0, T.NX - 1))


def normals(p):
    """The unit normal to the left of a polyline at each of its points (along the mean of the segments beside it)."""
    d = np.gradient(p, axis=0)
    d = d / np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
    return np.stack([-d[:, 1], d[:, 0]], 1)


def runs(ok):
    """The [start, end) of each run of True in a boolean array."""
    edges = np.flatnonzero(np.diff(np.r_[0, ok.astype(int), 0]))
    return list(zip(edges[::2], edges[1::2]))


def plan(t, blds):
    """The pieces of wall: dicts of p (N, 2) along the line of the step, the upper tread on its left, `top` and `low` (N,) the heights of the upper and the lower tread.

    A line of a step is sampled every `every` m; a tread is read at the point of the grid nearest to `tread` m from the line, which lies on that side of the line and
    within a cell's diagonal of it, so on the tread even where the treads are narrow (on the steep hillside a tread is 1.2 m wide). A point keeps its wall where: the
    step is a ledge (`low` m or more) and no more than one rise, the ground on both sides is still as the terraces left it (a way's cut or a house's eases the step into a slope, where a wall would stand on nothing), and it is clear of the ways, the houses and the
    orchard's own terraces."""
    c = L.TERRACE_WALL
    H = t['Hc']
    ways = [w for w in t['ways'] if not w.get('underground')]
    orchard = [shapely.box(o['x0'], o['y0'], o['x1'], o['y1']) for o in spec.ORCHARD]
    clear = unary_union([LineString(w['p']).buffer(w['w'] / 2 + c['way']) for w in ways] + [b['poly'].buffer(c['house']) for b in blds] +
                        [o.buffer(c['house']) for o in orchard])
    shapely.prepare(clear)
    out = []
    for line, rise in t['steps']:
        ls = LineString(line).simplify(c['simplify'])
        if ls.length < c['length']:
            continue
        p = shapely.get_coordinates(shapely.line_interpolate_point(ls, np.linspace(0.0, ls.length, int(np.ceil(ls.length / c['every'])) + 1)))
        n = normals(p)
        lo, up = nearest(p - n * c['tread']), nearest(p + n * c['tread'])
        low, top = H[lo], H[up]
        uncut = (np.abs(low - t['uncut'][lo]) <= c['uncut']) & (np.abs(top - t['uncut'][up]) <= c['uncut'])
        iy, ix = nearest(p)
        ok = ((top - low >= c['low']) & (top - low <= rise + c['uncut']) & uncut & t['land'][iy, ix] & ~t['hole'][iy, ix] & ~t['lane'][iy, ix] &
              ~shapely.contains_xy(clear, *(p - n * (c['front'] + c['overhang'])).T) & ~shapely.contains_xy(clear, *(p + n * c['back']).T))
        for a, b in runs(ok):
            q = p[a:b]
            if b - a >= 2 and np.hypot(*np.diff(q, axis=0).T).sum() >= c['length']:
                out.append(dict(p=q, top=top[a:b], low=low[a:b]))
    return out


def near(pieces, reach):
    """The ground within `reach` m of the line of a wall, as one prepared shape (what an olive keeps clear of, planting.olives)."""
    zone = unary_union([LineString(pc['p']).buffer(reach) for pc in pieces])
    shapely.prepare(zone)
    return zone


def slide(t, pieces):
    """(DX, DY): how far each vertex of the ground's grid is moved in plan (ground.triangles). The step of the height field lies between a vertex of the lower tread and
    one of the upper, up to a cell's diagonal (0.71 m) apart, anywhere near the line; such a vertex within `slide` m of a wall is pulled to the wall's face (a vertex of the
    lower tread: one beside a point of the grid higher by half a ledge) or its back (of the upper tread: beside one lower), so that every triangle that climbs the step lies
    inside the wall. The treads are level, so the pull changes no height that is seen. A vertex past either end of a piece is left (the step goes on there without a wall),
    and so is one that two walls would pull (on a tread narrower than a cell's diagonal it is the foot of one step and the top of the next)."""
    c = L.TERRACE_WALL
    H = t['Hc']
    pad = np.pad(H, 1, mode='edge')
    around = np.stack([pad[1 + dy:1 + dy + H.shape[0], 1 + dx:1 + dx + H.shape[1]] for dy in (-1, 0, 1) for dx in (-1, 0, 1)])
    foot_of = around.max(0) - H > c['low'] / 2              # beside a higher point: the lower tread of a step
    top_of = H - around.min(0) > c['low'] / 2               # beside a lower point: the upper tread of a step
    DX, DY = np.zeros(H.shape), np.zeros(H.shape)
    pulls = np.zeros(H.shape, np.int32)
    IY, IX = np.indices(H.shape)
    for pc in pieces:
        ls = LineString(pc['p'])
        win = T.window(ls.buffer(c['slide']).bounds)
        iy, ix = IY[win].ravel(), IX[win].ravel()
        g = np.stack([T.GX[iy, ix], T.GY[iy, ix]], 1)
        pts = shapely.points(g)
        d = shapely.distance(ls, pts)
        s = shapely.line_locate_point(ls, pts)
        sel = (d < c['slide']) & (s > 1e-6) & (s < ls.length - 1e-6)
        g, d, s, iy, ix = g[sel], d[sel], s[sel], iy[sel], ix[sel]
        q = shapely.get_coordinates(shapely.line_interpolate_point(ls, s))
        ahead = shapely.get_coordinates(shapely.line_interpolate_point(ls, np.minimum(s + 0.05, ls.length)))
        v = g - q
        upper = (ahead - q)[:, 0] * v[:, 1] - (ahead - q)[:, 1] * v[:, 0] > 0          # on the left of the line: the upper tread
        limit = np.where(upper, c['back'], c['front'])
        pull = (d > limit) & np.where(upper, top_of[iy, ix], foot_of[iy, ix])
        moved = q + v / np.maximum(d, 1e-9)[:, None] * limit[:, None]
        DX[iy[pull], ix[pull]] = (moved - g)[pull, 0]
        DY[iy[pull], ix[pull]] = (moved - g)[pull, 1]
        pulls[iy[pull], ix[pull]] += 1
    DX[pulls > 1] = 0.0
    DY[pulls > 1] = 0.0
    return DX, DY


def face(mesh, a, b, c_, d, out, col):
    """A quad a b c d, turned so that it faces `out` (its triangles are wound anticlockwise seen from that side)."""
    nrm = np.cross(np.subtract(b, a), np.subtract(c_, a))
    if float(np.dot(nrm, out)) < 0:
        a, b, c_, d = d, c_, b, a
    mesh.quad(a, b, c_, d, col)


def terrace_walls(mesh, pieces):
    """Each piece as a solid: a battered face from under the lower tread to the cap, its foot shaded, and over it a pale cap a little proud of the upper tread and past
    the face. The back of the wall is in the ground and is not drawn; each end is closed."""
    c = L.TERRACE_WALL
    stone = P['stone']
    col_face, col_cap, col_shade = (tone(stone, c['tone'][k]) for k in ('face', 'cap', 'shade'))
    up = np.array([0.0, 0.0, 1.0])
    with mesh.part('stone', True):
        for pc in pieces:
            p, top, low = pc['p'], pc['top'], pc['low']
            m = miter_offsets(p)                                                 # to the left, scaled at a turn so the faces of two segments meet on the mitre
            cap_top, cap_bot = top + c['cap'], top + c['cap'] - c['cap_thick']
            foot = low - c['foot']
            lean = c['batter'] * (cap_bot - foot)
            F_top = p - m * c['front']                                           # the face under the cap, and at the foot (leaning out by the batter)
            F_foot = p - m * (c['front'] + lean[:, None])
            s = np.clip((low + c['shade'] - foot) / (cap_bot - foot), 0.0, 1.0)[:, None]
            F_shade = F_foot + (F_top - F_foot) * s
            z_shade = low + c['shade']
            C_front, C_back = p - m * (c['front'] + c['overhang']), p + m * c['back']

            def P3(xy, z, i):
                return (float(xy[i, 0]), float(xy[i, 1]), float(z[i] if np.ndim(z) else z))
            for i in range(len(p) - 1):
                j = i + 1
                out = np.r_[-(m[i] + m[j]) / 2, 0.0]                              # the side the face looks to: the lower tread
                face(mesh, P3(F_foot, foot, i), P3(F_foot, foot, j), P3(F_shade, z_shade, j), P3(F_shade, z_shade, i), out, col_shade)
                face(mesh, P3(F_shade, z_shade, i), P3(F_shade, z_shade, j), P3(F_top, cap_bot, j), P3(F_top, cap_bot, i), out, col_face)
                face(mesh, P3(C_front, cap_bot, i), P3(C_front, cap_bot, j), P3(C_front, cap_top, j), P3(C_front, cap_top, i), out, col_cap)
                face(mesh, P3(F_top, cap_bot, i), P3(F_top, cap_bot, j), P3(C_front, cap_bot, j), P3(C_front, cap_bot, i), -up, col_cap)   # under the overhang
                face(mesh, P3(C_front, cap_top, i), P3(C_front, cap_top, j), P3(C_back, cap_top, j), P3(C_back, cap_top, i), up, col_cap)
                face(mesh, P3(C_back, cap_bot, i), P3(C_back, cap_bot, j), P3(C_back, cap_top, j), P3(C_back, cap_top, i), -out, col_cap)
            for i, sg in ((0, -1.0), (len(p) - 1, 1.0)):                        # the two ends
                tv = p[min(i + 1, len(p) - 1)] - p[max(i - 1, 0)]
                out = np.r_[tv / max(np.hypot(*tv), 1e-9) * sg, 0.0]
                face(mesh, P3(F_foot, foot, i), P3(F_top, cap_bot, i), P3(C_back, cap_bot, i), P3(C_back, foot, i), out, col_face)
                face(mesh, P3(C_front, cap_bot, i), P3(C_front, cap_top, i), P3(C_back, cap_top, i), P3(C_back, cap_bot, i), out, col_cap)
