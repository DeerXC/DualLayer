"""How far a heavy thing reaches out over nothing (docs/DESIGN.md "The audit of sense", the rule `borne`).

The rule `stands` (sense.py) asks of a piece one touch that leads down to the ground. A house whose back half lay on a cliff and whose front half lay on air passed it: a corner is a touch.
Here the pieces are cut into columns of `cell`, and each column is asked how far the weight goes sideways, through what is drawn, before it comes to a column that is carried:

    carried   a column whose foot lies on the ground, on rock or in the water, and one that meets a carried column of another piece over or under it
    corbelled a column from which the underside that shows goes down toward a carried one, in a straight line, at least as far as it goes in: a bracket, a pier that goes back in steps
    spanned   a column between two of its own piece in one line, within `span`, is as far as the worse of the two: an arch, a beam, a floor from wall to wall
    borne     what is left of the way is no longer than what its kind bears: masonry little (`mass`), a thin slab or a ledge more (`slab`)

    footed    a post, a pier or a buttress (`post`) has something under most of its foot. One that is laid round a wall passes all of the above, for the wall carries it and it stands out of it by a hand:
              where the ground falls beside the wall its foot hangs in the air all the same (unfooted)

Timber, iron and cloth reach out on purpose (a yard, a crane, an awning) and are left to `stands`, as is what no column of its own holds. What is left is gathered into places. No name is excepted: a pier, an arch or a bracket under a thing is found by its shape.
"""
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components, dijkstra
from shapely import contains_xy
from shapely.geometry import MultiPoint

from . import terrain as T

# UNITS: metres, square metres
BORNE = dict(
    cell=0.2,                    # the side of a column
    near=0.3,                    # two surfaces one over the other that are nearer than this meet
    span=7.0, turn=15,           # the widest arch or beam, sought in lines every `turn` degrees: the houses of the quay do not stand square to the grid
    rounds=6,                    # what a span carries may carry the next one: asked this many times
    heavy=('stone', 'masonry', 'plaster', 'limewash'), rock=('rock', 'sculpted', 'thing'), green=('foliage', 'flower'),
    mass=0.55, slab=0.62, thick=0.5,      # how far each reaches out; a mass is at least `thick` high over its underside
    corbel=5.0,                  # the farthest a corbel is followed back
    area=0.25,                   # a smaller place is a trim
    # what is asked for its foot: at least `thick` and at most `wide` in plan, `high` or more; the foot is asked every `step`, a point with nothing for `gap` under it is open (what goes less than a `joint` lower than the foot is not under it), and `open` is the share that may be.
    # A foot more than `sunk` under the map's ground is in a bank, drawn or not. Higher than `over` the ground it is a part of a building (a chimney, a pinnacle)
    post=dict(thick=0.25, wide=1.2, high=0.8, step=0.06, gap=0.12, joint=0.03, sunk=0.3, open=0.4, over=2.5),
)
WAYS = ((1, 0), (0, 1), (1, 1), (1, -1))      # the four neighbours of a column (the other four are its neighbours the other way)


def columns(tw, rules=BORNE):
    """The pieces of a sense.Town as columns: the codes (sorted; piece, column), the piece, the column (i, j), its middle (x, y), its lowest and highest point."""
    kept = ~np.isin(tw.piece_role[tw.pt_piece], rules['green'])
    p, piece = tw.pts[kept].astype(float), tw.pt_piece[kept].astype(np.int64)
    q = np.floor(p[:, :2] / rules['cell']).astype(np.int64) + 4096
    code, at = np.unique((piece << 26) | (q[:, 0] << 13) | q[:, 1], return_inverse=True)
    lo, hi = np.full(len(code), np.inf), np.full(len(code), -np.inf)
    np.minimum.at(lo, at, p[:, 2])
    np.maximum.at(hi, at, p[:, 2])
    i, j = (code >> 13) & 8191, code & 8191
    return code, code >> 26, i, j, (i - 4095.5) * rules['cell'], (j - 4095.5) * rules['cell'], lo, hi


def ground_under(tw, H, column, x, y, rules=BORNE):
    """The height of the ground as it is drawn in each of these columns: at an edge of a cliff the map of heights stands up to a metre and more over the triangles, and a foot in the air there
    counted as buried. Where no ground is drawn (under a house, in a room) it is the map's."""
    ground = np.full(len(x), -np.inf)
    land = (x > T.X0) & (x < T.X1) & (y > T.Y0) & (y < T.Y1)
    ground[land] = T.surface(H, x[land], y[land])
    q = np.floor(tw.terrain[:, :2] / rules['cell']).astype(np.int64) + 4096
    drawn = np.full(1 << 26, -np.inf, np.float32)
    np.maximum.at(drawn, (q[:, 0] << 13) | q[:, 1], tw.terrain[:, 2])
    return np.where(np.isfinite(drawn[column]), drawn[column], ground)


def reaches(tw, H, sea, rules=BORNE):
    """(the columns, the graph of what meets what, the ground under each, how far each column reaches out)."""
    code, piece, i, j, x, y, lo, hi = cols = columns(tw, rules)
    n = len(code)
    column = (i << 13) | j
    ground = ground_under(tw, H, column, x, y, rules)
    carried = (lo - ground <= rules['near']) | (lo < sea + 0.05) | np.isin(tw.piece_role[piece], rules['rock'])

    def beside(which, di, dj):
        """The column of the same piece that lies (di, dj) from each of `which`, and whether there is one."""
        want = (piece[which] << 26) | ((i[which] + di) << 13) | (j[which] + dj)
        at = np.minimum(np.searchsorted(code, want), n - 1)
        return at, code[at] == want

    a, b, far = [], [], []
    every = np.arange(n)
    for di, dj in WAYS:                                              # inside a piece the weight goes sideways, and that is counted
        at, there = beside(every, di, dj)
        a.append(every[there]); b.append(at[there]); far.append(np.full(there.sum(), rules['cell'] * np.hypot(di, dj)))
    order = np.lexsort((lo, column))
    for step in range(1, n):                                         # from piece to piece it goes down where they meet, and that is free
        p, q = order[:-step], order[step:]
        same = column[p] == column[q]
        if not same.any():
            break
        meet = same & (lo[q] <= hi[p] + rules['near'])
        a.append(p[meet]); b.append(q[meet]); far.append(np.full(meet.sum(), 1e-6))
    a, b, far = np.concatenate(a), np.concatenate(b), np.concatenate(far)
    graph = coo_matrix((far, (a, b)), shape=(n, n)).tocsr()

    given = np.where(carried, 1e-6, np.inf)                          # how far a column is from what carries it without a way through its neighbours

    def settle():
        """The shortest way of each column to one that is given: from one more node, n, that hangs on all of those."""
        has = np.flatnonzero(np.isfinite(given))
        whole = coo_matrix((np.concatenate([far, given[has]]), (np.concatenate([a, np.full(len(has), n)]), np.concatenate([b, has]))), shape=(n + 1, n + 1)).tocsr()
        return dijkstra(whole, directed=False, indices=n)[:n]
    if not carried.any():
        return cols, graph, ground, np.full(n, np.inf)

    # The underside that shows in a column of the map: of the lowest heavy piece that does not stand on the ground.
    heavy = np.flatnonzero(np.isin(tw.piece_role[piece], rules['heavy']) & ~carried)
    order = heavy[np.argsort(-lo[heavy], kind='stable')]             # the lowest is written last, and stays
    lowest = np.full(1 << 26, -1, np.int32)
    lowest[column[order]] = order

    reach = first = settle()
    # What happens in a group of columns where nothing heavy is too far out changes nothing for the rest: only the other groups are looked at again. Pieces that meet at a column
    # that is not carried, and all the columns of a piece, are one group.
    near = (first[a] > rules['cell'] / 2) & (first[b] > rules['cell'] / 2)
    _, group = connected_components(coo_matrix((np.ones(near.sum() + n), (np.append(a[near], every), np.append(b[near], n + piece))), shape=(n + int(piece.max()) + 1,) * 2), directed=False)
    asked = np.zeros(len(group), bool)
    asked[group[np.flatnonzero(np.isin(tw.piece_role[piece], rules['heavy']) & (first > rules['mass']))]] = True
    asked = asked[group[:n]]
    on = asked[a] | asked[b]
    a, b, far = a[on], b[on], far[on]
    given = np.where(asked, given, first + 1e-9)                     # the reach of the others stays as it is
    for _ in range(rules['rounds']):
        left = np.flatnonzero(asked & (reach > rules['cell'] / 2))
        better = np.full(len(left), np.inf)
        for turn in np.radians(np.arange(0, 180, rules['turn'])):
            ends = np.full((2, len(left)), np.inf)
            for side, sign in enumerate((1, -1)):
                for k in range(1, int(rules['span'] / rules['cell'])):
                    at, there = beside(left, sign * round(k * np.cos(turn)), sign * round(k * np.sin(turn)))
                    ends[side] = np.where(there, np.minimum(ends[side], reach[at]), ends[side])
            better = np.minimum(better, ends.max(axis=0))            # a span is as good as the worse of its two ends
        out = np.flatnonzero((reach[left] > rules['mass']) & (lowest[column[left]] >= 0))
        better[out[corbelled(left[out], i, j, lo, lowest, first, rules)]] = 0.0
        gain = (better <= rules['mass']) & (better < reach[left] - 1e-3)
        if not gain.any():
            break
        given[left[gain]] = better[gain] + 1e-6
        reach = np.where(asked, settle(), first)
    return cols, graph, ground, reach


def corbelled(which, i, j, lo, lowest, first, rules):
    """Which of these columns lie on a corbel: in one of the lines the underside that shows sinks at least as far as the line has gone in, but for `mass`, until it comes to a piece that the ground or the rock carries
    there (`first`: the reach before any corbel or span, else one corbel would carry the next and a single step a whole front)."""
    found = np.zeros(len(which), bool)
    start = lo[lowest[(i[which] << 13) | j[which]]]
    for turn in np.radians(np.arange(0, 360, rules['turn'])):
        going = np.flatnonzero(~found)
        for k in range(1, int(rules['corbel'] / rules['cell'])):
            at = lowest[((i[which[going]] + round(k * np.cos(turn))) << 13) | (j[which[going]] + round(k * np.sin(turn)))]
            sunk = start[going] - lo[at]
            on = (at >= 0) & (sunk >= k * rules['cell'] - rules['mass'])
            going, at, sunk = going[on], at[on], sunk[on]
            foot = (first[at] <= 1.5 * rules['cell']) & (sunk >= k * rules['cell'])
            found[going[foot]] = True
            going = going[~foot]
            if not len(going):
                break
    return found


def unborne(tw, H, sea, rules=BORNE):
    """The places where something reaches out farther than it bears: (area, reach, x, y, z of the underside, height over the ground, the roles), the largest first."""
    (_code, piece, i, j, x, y, lo, hi), graph, ground, reach = reaches(tw, H, sea, rules)
    role = tw.piece_role[piece]
    column = (i << 13) | j
    heavy = np.isin(role, rules['heavy'])
    _, at = np.unique(column, return_inverse=True)
    left = np.flatnonzero(heavy & np.isfinite(reach) & (reach > rules['mass']))
    if not len(left):
        return []
    _, group = connected_components(graph[left][:, left], directed=False)
    out = []
    for g in range(group.max() + 1):
        k = left[group == g]
        under = np.full(at.max() + 1, np.inf); over = np.full(at.max() + 1, -np.inf)
        np.minimum.at(under, at[k], lo[k]); np.maximum.at(over, at[k], hi[k])
        cells = np.unique(at[k])
        most = reach[k].max()
        mass = np.median(over[cells] - under[cells]) >= rules['thick']
        area = len(cells) * rules['cell'] ** 2
        if area < rules['area'] or not mass and most <= rules['slab']:
            continue
        low = k[lo[k].argmin()]
        out.append((area, float(most), float(x[k].mean()), float(y[k].mean()), float(lo[low]), float(lo[low] - ground[low]), sorted(set(role[k].tolist()))))
    return sorted(out, reverse=True)


def unfooted(tw, H, rules=BORNE):
    """The posts whose foot hangs: (the share of the foot that is open, x, y, z of the foot, height over the ground, the role), the worst first."""
    P, out = rules['post'], []
    low, high = tw.tri.min(axis=1), tw.tri.max(axis=1)
    ground = tw.kind == 1                                            # sense.TERRAIN
    earth = ground | np.isin(tw.role, rules['rock'])                 # a foot under its surface is in it
    deep = tw.low[np.maximum(tw.piece, 0)]                           # how low the piece of a triangle goes
    for k in np.flatnonzero(np.isin(tw.piece_role, rules['heavy'])):
        p = tw.points(k)
        size = np.ptp(p, axis=0)
        if size[2] < P['high'] or size[:2].max() > 1.5 * P['wide']:
            continue
        box = MultiPoint(p[:, :2]).minimum_rotated_rectangle
        if box.geom_type != 'Polygon':
            continue
        sides = np.linalg.norm(np.diff(np.array(box.exterior.coords)[:3], axis=0), axis=1)
        z = p[:, 2].min()
        plan = MultiPoint(p[p[:, 2] < z + P['joint']][:, :2]).convex_hull.buffer(-0.02)
        if sides.min() < P['thick'] or sides.max() > P['wide'] or plan.is_empty:
            continue
        x0, y0, x1, y1 = plan.bounds
        x, y = (g.ravel() for g in np.meshgrid(np.arange(x0, x1, P['step']), np.arange(y0, y1, P['step'])))
        inside = contains_xy(plan, x, y)
        x, y = x[inside], y[inside]
        if not len(x):
            continue
        land = T.surface(H, x, y)
        over = float(z - np.median(land))
        if over > P['over']:
            continue
        about = (low[:, 0] < x1) & (high[:, 0] > x0) & (low[:, 1] < y1) & (high[:, 1] > y0) & (tw.piece != k) & (earth | (tw.piece > 0) & (deep < z - P['joint']))      # (what ends at the same height hangs with it)
        held, bare = land > z + P['sunk'], np.ones(len(x), bool)      # `bare`: no ground is drawn there (under a house), the map's counts
        for t in np.flatnonzero(about & (ground | (high[:, 2] > z - P['gap']) & (earth | (low[:, 2] < z + P['gap'])))):
            a, b, c = tw.tri[t]
            (ux, uy), (vx, vy) = b[:2] - a[:2], c[:2] - a[:2]
            area = ux * vy - uy * vx
            if abs(area) < 1e-9:
                continue
            u, v = ((x - a[0]) * vy - (y - a[1]) * vx) / area, ((y - a[1]) * ux - (x - a[0]) * uy) / area
            on = (u >= 0) & (v >= 0) & (u + v <= 1)
            at = a[2] + u * (b[2] - a[2]) + v * (c[2] - a[2])
            held |= on & (at > z - P['gap']) & (earth[t] | (at < z + P['gap']))
            bare &= ~(on & ground[t])
        share = 1.0 - (held | bare & (land > z - P['gap'])).mean()
        if share > P['open']:
            out.append((float(share), float(x.mean()), float(y.mean()), float(z), over, str(tw.piece_role[k])))
    return sorted(out, reverse=True)
