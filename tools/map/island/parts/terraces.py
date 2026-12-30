"""The walls of the terraces (docs/DESIGN.md 7.13): each step of a terrace is a built dry-stone wall along its line of equal height, with a pale cap and
a shaded foot, standing on the lower tread and holding the upper one. The height field keeps the level treads and a step between them (terrain.terrace); the wall is a
solid built over that step, so the body stands on its cap; a step over 1.35 m is a wall to it (DESIGN 7.4).

    plan           the pieces of wall: the lines of the steps (terrain.terrace), kept where the step is a ledge, no way or house has cut it and none is near
    ease           the ground eased to a slope where a step goes on past the end of its wall
    near           the ground near the walls (what an olive keeps clear of)
    slide          the ground's vertices near a wall pulled in plan to its face or its back, so the step of the ground lies inside the wall
    terrace_walls  the walls as triangles

The numbers are land.TERRACE_WALL. The tiers of the capes (5 m, terrain.tiers) are not walled: they are rock, part of the relief, and become rock faces with the cliffs (step 6).
"""
import numpy as np
import shapely
from scipy.ndimage import distance_transform_edt, gaussian_filter, maximum_filter, minimum_filter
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
    step is a wall (`low` m or more) and no more than one rise, the ground on both sides is still as the terraces left it (a way's cut or a house's eases the step into a slope, where a wall would stand on nothing), and it is clear of the ways, the houses and the
    orchard's own terraces."""
    c = L.TERRACE_WALL
    H = t['Hc']
    ways = t['ways']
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


def ease(t, pieces):
    """The ground t['Hc'] eased to a slope of grass where a step has no wall (beside a way or a house, or too short for one): past the end of its wall the step went on as a bare face a cell
    wide. Smoothed over `ease` m within `ease_reach` m of the line of the step, fading over the outer half of it; the ways, the houses, the ground along a wall and any place where the
    ground falls more than `ease_most` m (a cliff, the narrow terraces of the steep hillside) stay as they are."""
    c, H = L.TERRACE_WALL, t['Hc']
    walls = unary_union([LineString(pc['p']).buffer(c['ease_reach'], cap_style='flat') for pc in pieces + t['cut_walls']])
    bare = unary_union([LineString(line) for line, _rise in t['steps']]).difference(walls)
    away = distance_transform_edt(~shapely.contains_xy(bare.buffer(T.RES), T.GX, T.GY)) * T.RES
    size = 2 * int(round(c['ease_reach'] / T.RES)) + 1
    free = ~(t['kept'] | t['footprint'] | t['hole']) & t['land'] & ~shapely.contains_xy(walls, T.GX, T.GY)
    free &= maximum_filter(H, size) - minimum_filter(H, size) <= c['ease_most']
    share = np.clip(2.0 * (1.0 - away / c['ease_reach']), 0.0, 1.0) * free
    H += share * (gaussian_filter(H, c['ease'] / T.RES) - H)


def near(pieces, reach):
    """The ground within `reach` m of the line of a wall, as one prepared shape (what a plant keeps clear of, parts/planting.py)."""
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


def terrace_walls(mesh, pieces, batter):
    """Each piece as a solid: a battered face from under the lower tread to the cap, its foot shaded, and over it the slabs of the cap (lay_cap). The face leans back
    `batter` m for a metre. The back of the wall is in the ground and is not drawn; each end is closed."""
    c = L.TERRACE_WALL
    stone = P['stone']
    col_face, col_shade = (tone(stone, c['tone'][k]) for k in ('face', 'shade'))
    for pc in pieces:
        p, top, low = pc['p'], pc['top'], pc['low']
        m = miter_offsets(p)                                                     # to the left, scaled at a turn so the faces of two segments meet on the mitre
        cap_top, cap_bot = top + c['cap'], top + c['cap'] - c['cap_thick']
        foot = low - c['foot']
        lean = batter * (cap_bot - foot)
        F_top = p - m * c['front']                                               # the face under the cap, and at the foot (leaning out by the batter)
        F_foot = p - m * (c['front'] + lean[:, None])
        s = np.clip((low + c['shade'] - foot) / (cap_bot - foot), 0.0, 1.0)[:, None]
        F_shade = F_foot + (F_top - F_foot) * s
        z_shade = low + c['shade']
        back = p + m * c['back']

        def P3(xy, z, i):
            return (float(xy[i, 0]), float(xy[i, 1]), float(z[i]))
        with mesh.part('masonry', True):
            for i in range(len(p) - 1):
                j = i + 1
                out = np.r_[-(m[i] + m[j]) / 2, 0.0]                              # the side the face looks to: the lower tread
                face(mesh, P3(F_foot, foot, i), P3(F_foot, foot, j), P3(F_shade, z_shade, j), P3(F_shade, z_shade, i), out, col_shade)
                face(mesh, P3(F_shade, z_shade, i), P3(F_shade, z_shade, j), P3(F_top, cap_bot, j), P3(F_top, cap_bot, i), out, col_face)
            for i, sg in ((0, -1.0), (len(p) - 1, 1.0)):                        # the two ends
                tv = p[min(i + 1, len(p) - 1)] - p[max(i - 1, 0)]
                out = np.r_[tv / max(np.hypot(*tv), 1e-9) * sg, 0.0]
                face(mesh, P3(F_foot, foot, i), P3(F_top, cap_bot, i), P3(back, cap_bot, i), P3(back, foot, i), out, col_face)
        lay_cap(mesh, p, m, cap_top)


def cap_cuts(go, corners, rng):
    """Where the slabs of a cap meet, in metres along the wall: at its ends and its corners, and between them in slabs of about land.TERRACE_WALL `slab` m, uneven by chance."""
    long = L.TERRACE_WALL['slab']
    cuts = [go[0]]
    for a, b in zip(corners[:-1], corners[1:]):
        n = max(1, int(round((b - a) / long)))
        cuts += [a + (b - a) * (k + (rng.uniform(-0.2, 0.2) if k < n else 0.0)) / n for k in range(1, n + 1)]
    return np.array(cuts)


def lay_cap(mesh, p, m, z):
    """The cap of a wall along the line p (N, 2), `m` its offsets to the left, `z` the height of its top at each point: long slabs a little proud of the upper tread and past the
    face, laid by hand (`uneven` m up or down, in or out), their edges broken (`chamfer`), so that the sun finds each of them."""
    c = L.TERRACE_WALL
    col = tone(P['stone'], c['tone']['cap'])
    rng = np.random.default_rng([int(v) for v in np.abs(np.r_[p[0], p[-1]]) * 100])
    step = np.diff(p, axis=0)
    long = np.hypot(*step.T)
    go = np.r_[0.0, np.cumsum(long)]
    way = step / long[:, None]
    turns = np.abs(way[:-1, 0] * way[1:, 1] - way[:-1, 1] * way[1:, 0]) > 0.12      # a corner of more than 7 degrees: the slabs meet on its mitre
    cuts = cap_cuts(go, np.r_[0.0, go[1:-1][turns], go[-1]], rng)
    at = lambda v, s: np.stack([np.interp(s, go, v[:, k]) for k in (0, 1)], -1)
    up, e, thick = np.array([0.0, 0.0, 1.0]), c['chamfer'], c['cap_thick']
    with mesh.part('stone', True):
        for a, b in zip(cuts[:-1], cuts[1:]):
            s = np.array([a, b])
            q, side, high = at(p, s), at(m, s), np.interp(s, go, z) + rng.uniform(-1, 1) * c['uneven']
            run = np.hypot(*(q[1] - q[0]))
            along = np.r_[(q[1] - q[0]) / run, 0.0]
            proud = c['front'] + c['overhang'] + rng.uniform(-1, 1) * c['uneven']
            flat = lambda inset: [q[k] + side[k] * w + along[:2] * (inset if k == 0 else -inset)      # its corners in plan: the front of both ends, then the back
                                  for k, w in ((0, inset - proud), (1, inset - proud), (1, c['back'] - inset), (0, c['back'] - inset))]
            ring = lambda inset, drop: [np.r_[v, high[k] - drop] for k, v in zip((0, 1, 1, 0), flat(inset))]      # one height across a joint: held flat, a slab cut on a mitre rose over its neighbour
            crown, brow, sole = ring(e, 0.0), ring(0.0, e), ring(0.0, thick)
            shade = tone(col, rng.uniform(*c['slab_tone']))
            face(mesh, *crown, up, shade)
            face(mesh, *sole, -up, shade)
            for k in range(4):
                j = (k + 1) % 4
                out = (sole[k] + sole[j]) / 2 - sum(sole) / 4
                face(mesh, brow[k], brow[j], crown[j], crown[k], out + up * np.linalg.norm(out), shade)
                face(mesh, sole[k], sole[j], brow[j], brow[k], out, shade)
