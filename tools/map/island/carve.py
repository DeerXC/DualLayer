"""Cutting the ways into the ground: each way gets a profile (its ends pinned, its grade held) and the ground round it follows."""
import numpy as np
from scipy.ndimage import distance_transform_edt, gaussian_filter, gaussian_filter1d
from scipy.spatial import cKDTree
import shapely
from shapely import contains_xy
from shapely.geometry import LineString, Polygon

from . import land as L, terrain as T, ways as Wy, spec
from .geo import densify, resample, smooth_line, length_along


def grade_limit(z, ds, gmax, pin0=True, pin1=True):
    """The profile nearest to z that climbs no more than gmax per metre, with the pinned ends kept: cone bounds, then clamps forward and back (vectorised)."""
    n = len(z); lim = gmax * ds; i = np.arange(n)
    lo = np.full(n, -1e9); hi = np.full(n, 1e9)
    if pin0:
        lo = np.maximum(lo, z[0] - lim * i); hi = np.minimum(hi, z[0] + lim * i)
    if pin1:
        lo = np.maximum(lo, z[-1] - lim * (n - 1 - i)); hi = np.minimum(hi, z[-1] + lim * (n - 1 - i))
    bad = lo > hi
    if bad.any():
        raise ValueError('the two pinned ends are %.2f m apart in height over %.1f m: steeper than %.3f' % (abs(z[-1] - z[0]), ds * (n - 1), gmax))
    z = np.clip(z, lo, hi)
    for _ in range(30):
        # forward: z[k] <= min over j<=k of z[j] + lim*(k-j), and >= max of z[j] - lim*(k-j)  (a running min/max of z - lim*i)
        up = np.minimum.accumulate(z - lim * i) + lim * i
        dn = np.maximum.accumulate(z + lim * i) - lim * i
        z = np.clip(np.clip(z, dn, up), lo, hi)
        r = z[::-1]
        up = np.minimum.accumulate(r - lim * i) + lim * i
        dn = np.maximum.accumulate(r + lim * i) - lim * i
        z = np.clip(np.clip(r, dn, up), lo[::-1], hi[::-1])[::-1]
        if np.all(np.abs(np.diff(z)) <= lim + 1e-9):
            break
    return z


def resolve(pin, carved, p_end):
    """A pinned height: a number, or the height of another way at its point nearest to p_end."""
    if pin is None:
        return None
    if isinstance(pin, tuple):
        o = carved[pin[1]]
        return float(o['z'][int(np.argmin(np.hypot(*(o['p'] - p_end).T)))])
    return float(pin)


def profile(t, d, carved):
    """The line of a way every land.WAY_STEP m and its height there."""
    p = np.array(d['pts'], float)
    if d['kind'] != 'stair' and d.get('flat') is None and len(p) >= 4:
        p = smooth_line(p, 0.6)
    p = resample(densify(p, L.WAY_STEP), L.WAY_STEP)                # equal steps along the line: a grade is metres of height per metre of line
    if d.get('swing'):                                             # after the line is laid: a point moved in the line's own curve would move every other one
        w = d['swing']
        p[:, 1] += w['by'] * np.cos(0.5 * np.pi * np.clip((p[:, 0] - w['at']) / w['reach'], -1.0, 1.0)) ** 2
    n = len(p); ds = float(length_along(p)[-1] / max(n - 1, 1))
    zs = resolve(d.get('zs'), carved, p[0]); ze = resolve(d.get('ze'), carved, p[-1])
    s_ = length_along(p)
    zt = T.sample(t['Hc'], p[:, 0], p[:, 1])
    if d.get('flat') is not None:
        z = np.full(n, float(d['flat']))
    elif d.get('heights'):
        at = [(s_[int(np.argmin(np.hypot(p[:, 0] - x, p[:, 1] - y)))], z_) for x, y, z_ in d['heights']]
        at = ([] if zs is None else [(0.0, zs)]) + at + ([] if ze is None else [(s_[-1], ze)])
        z = np.interp(s_, *zip(*at))
        steep = float(np.abs(np.diff(z)).max() / ds)
        if steep > spec.GRADE[d['kind']] + 0.01:
            raise ValueError('%s: its heights ask for a grade of %.3f, over the %.3f of a %s' % (d['id'], steep, spec.GRADE[d['kind']], d['kind']))
    elif d['kind'] == 'stair':
        z0 = zs if zs is not None else float(zt[0])
        z1 = ze if ze is not None else float(zt[-1])
        level = [d.get('landing', (0.0, 0.0))] + (turn_landings(d['pts'], d['w']) if d.get('turns') else [])
        climb = s_ - sum(np.clip(s_ - lo, 0.0, hi - lo) for lo, hi in level)       # level parts (from s to s): the climb is spread over the rest
        z = z0 + (z1 - z0) * climb / climb[-1]
    else:
        z = gaussian_filter1d(zt, L.WAY_CUT['blur'] / ds, mode='nearest')
        lam = min(L.WAY_CUT['pull'], 0.5 * s_[-1])                                     # each pinned end pulls the ground's own profile to its height over this length, with a smooth fall-off
        f0 = 1.0 - (lambda u: 3 * u * u - 2 * u ** 3)(np.clip(s_ / lam, 0.0, 1.0))
        f1 = 1.0 - (lambda u: 3 * u * u - 2 * u ** 3)(np.clip((s_[-1] - s_) / lam, 0.0, 1.0))
        z = z + (0.0 if zs is None else (zs - z[0])) * f0 + (0.0 if ze is None else (ze - z[-1])) * f1
        for (hx, hy, hz) in d.get('hints', []):
            j = int(np.argmin(np.hypot(p[:, 0] - hx, p[:, 1] - hy)))
            z = z + (hz - z[j]) * np.exp(-np.abs(s_ - s_[j]) / L.WAY_CUT['hint'])
        if zs is not None and ze is not None and not d.get('hints'):          # a road pinned at both ends and with no hint goes one way only: no rise over its end and fall back
            z = np.clip(z, min(zs, ze), max(zs, ze))
            z = np.maximum.accumulate(z) if ze >= zs else np.minimum.accumulate(z)
        z = grade_limit(z, ds, spec.GRADE[d['kind']], pin0=zs is not None, pin1=ze is not None)
    w = dict(d); w['p'] = p; w['z'] = z; w['len'] = float(s_[-1])
    w['maxgrade'] = float(np.abs(np.diff(z)).max() / ds) if n > 1 else 0.0                           # per metre of line (the steps of the line are equal)
    return w


def turn_landings(pts, width):
    """[(from s, to s)]: the level part at each turn of a stair along the line `pts`. Two flights of `width` that meet at an angle a cover each other up to
    width / 2 / tan(a / 2) from the turn. While both climbed there, the inner edge of the lower one lay up to 2 m under the upper one, and the line of the treads,
    rounded at the turn, ran over both: a fan of spikes. Level as far as they cover each other, the turn is one landing. A turn of less than a right angle has
    none: the flights cover each other less than half a width, and a level part that short is one tread longer than the rest."""
    pts = np.asarray(pts, float)
    s = np.r_[0.0, np.cumsum(np.hypot(*np.diff(pts, axis=0).T))]
    out = []
    for i in range(1, len(pts) - 1):
        a, b = pts[i - 1] - pts[i], pts[i + 1] - pts[i]
        between = np.arccos(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b)))
        r = width / 2 / np.tan(between / 2)
        if between < np.pi / 2:
            out.append((s[i] - r, s[i] + r))
    return out


def interpolated_height(p, z, q, idx):
    """The height of the way at each point q (N, 2), whose nearest vertex of the line p is idx: the height at the foot of the perpendicular on the nearer of the two segments at that vertex,
    interpolated between the two ends. The nearest vertex alone gives a staircase (the height jumps by two steps of the way where the vertices and the cells of the ground do not line up),
    and a jump of 0.55 m in 0.5 m is a wall to the body, not a ramp (the net-loft passage could not be climbed for it)."""
    n = len(p)
    best = z[idx].astype(float).copy()
    dbest = np.hypot(*(p[idx] - q).T)
    for off in (-1, 1):
        j = np.clip(idx + off, 0, n - 1)
        a = p[idx]; b = p[j]
        ab = b - a
        L2 = np.maximum((ab * ab).sum(1), 1e-12)
        s = np.clip(((q - a) * ab).sum(1) / L2, 0.0, 1.0)
        foot = a + ab * s[:, None]
        d = np.hypot(*(foot - q).T)
        zz = z[idx] + (z[j] - z[idx]) * s
        better = d < dbest - 1e-9
        best = np.where(better, zz, best)
        dbest = np.where(better, d, dbest)
    return best


def cut(t, w, protect, done):
    """Cut a way into the ground: its own width level with it, a shoulder that blends back to the ground. The shoulder never changes the ground of a way cut before
    (`done`: their corridors), so a way does not undermine the lane beside it. A stair is cut level `flight` m past its edges, over such a corridor too but not over
    the other way itself (t['walked']): the ground between two points of the grid is a slope, and with one of them beside the flight its edge fell by up to 1.5 m."""
    H = t['Hc']; p, z = w['p'], w['z']
    half = w['w'] / 2
    sh = L.WAY_CUT['street'] if w['kind'] in ('street', 'ramp') else L.WAY_CUT['other']
    mn = p.min(0) - half - sh - 1; mx = p.max(0) + half + sh + 1
    win = T.window((mn[0], mn[1], mx[0], mx[1]))
    gx = T.GX[win]; gy = T.GY[win]
    dist, idx = cKDTree(p).query(np.c_[gx.ravel(), gy.ravel()])
    dist = dist.reshape(gx.shape); idx = idx.reshape(gx.shape)
    wgt = np.clip((half + sh - dist) / sh, 0, 1); wgt = wgt * wgt * (3 - 2 * wgt)
    full = half + L.WAY_CUT['flight'] if w['kind'] == 'stair' else half
    wgt = np.where(dist <= full, 1.0, wgt)
    sub = H[win]
    ok = t['land'][win] & ~protect[win] & ~(done[win] & (dist > full)) & ~(t['walked'][win] & (dist > half))
    zc = interpolated_height(p, z, np.c_[gx.ravel(), gy.ravel()], idx.ravel()).reshape(gx.shape)
    H[win] = np.where(ok, sub * (1 - wgt) + zc * wgt, sub)
    done[win] |= dist <= max(full, half + L.WAY_CUT['corridor'])
    t['walked'][win] |= dist <= half
    if w['kind'] == 'stair':
        t['flights'][win] |= ok & (dist <= full)


def quay_at(x, y):
    """True at the points (arrays x, y) of the quay's level ground: from its face (and `out` in front of it, land.QUAY_LEVEL) to `inland` m inland. The map of the kinds of
    ground takes the quay from here too (ground.kinds)."""
    face = T.quay_face(x)
    out = np.full(np.shape(x), L.QUAY_LEVEL['out'])
    for g0, g1 in spec.QUAY_STONE['gaps']:
        out[(x >= g0) & (x <= g1)] = L.QUAY_LEVEL['gap']
    (qx0, qx1), inland = L.QUAY_LEVEL['x'], L.QUAY_LEVEL['inland']
    return (x >= qx0) & (x <= qx1) & (y >= face - out) & (y <= face + inland)


def run():
    """The ground with every way cut into it: t['ways'] in the order of ways.ways()."""
    t = T.ground()
    H = t['Hc']
    T.flatten_poly(t, Wy.SQUARE, spec.SQUARE_Z, L.SQUARE_EASE['square'])             # ground made level first
    T.flatten_poly(t, Wy.HALL, spec.SQUARE_Z, L.SQUARE_EASE['hall'])
    T.flatten_poly(t, Wy.CHURCH_SQ, spec.CHURCH_Z, L.SQUARE_EASE['church'])
    quay = quay_at(T.GX, T.GY)
    H[:] = np.where(quay, spec.QUAY_Z, H)
    t['quay'] = quay
    # the foot of a stair that rises from the quay stands on the quay: the quay is raised under it (a platform of the quay's own stone, a step and a half deep) instead of being fixed
    # at the height of the sea quay, which would leave the stair floating over it. The stairs that start on the quay are those whose first point is on it.
    for d0 in Wy.ways():
        if d0['id'] in L.QUAY_STAIR_FOOT['ways']:
            x0, y0 = d0['pts'][0]
            quay = quay & ~((np.abs(T.GX - x0) <= d0['w'] / 2 + L.QUAY_STAIR_FOOT['side']) & (T.GY >= y0 - L.QUAY_STAIR_FOOT['back']))
    protect = quay.copy()
    for poly in (Wy.SQUARE, Wy.HALL, Wy.CHURCH_SQ):
        protect |= contains_xy(poly.buffer(0.2), T.GX, T.GY)
    carved = {}
    done = np.zeros(H.shape, bool)
    t['walked'], t['flights'] = np.zeros(H.shape, bool), np.zeros(H.shape, bool)       # the ways themselves; the ground cut level for a stair, past its edges too
    for d in Wy.ways():
        w = profile(t, d, carved)
        if not d.get('nocarve'):
            cut(t, w, protect, done)
        carved[d['id']] = w
    t['ways'] = list(carved.values())
    t['protect'] = protect
    drop_shoulders(t)
    ease_crossings(t)
    return t


def drop_shoulders(t):
    """The ground cut level past the edge of a flight (land.WAY_CUT `flight`), taken down again at the points with a way beside them that lies `least` m lower or more (land.WAY_SLIDE):
    between a flight and a lane there is room for one such point or two, and each stood in front of the flight's wall as a spike as high as the treads. The step from the flight to
    the lane is then one line, which way_slide pulls into the wall."""
    H = t['Hc']
    grid = np.c_[T.GX.ravel(), T.GY.ravel()]
    for w in t['ways']:
        if w['kind'] != 'stair' or w.get('nocarve'):
            continue
        off = cKDTree(w['p']).query(grid)[0].reshape(H.shape)
        others = np.pad(np.where(t['walked'] & (off > w['w'] / 2), H, np.inf), 1, constant_values=np.inf)
        low = np.min([others[1 + dj:1 + dj + H.shape[0], 1 + di:1 + di + H.shape[1]] for dj in (-1, 0, 1) for di in (-1, 0, 1)], axis=0)       # the lowest of the ways beside each point
        shoulder = t['flights'] & ~t['walked'] & (off <= w['w'] / 2 + L.WAY_CUT['flight']) & (low < H - L.WAY_SLIDE['least'])
        H[shoulder] = low[shoulder]


def ease_crossings(t):
    """Where a lane crosses a flight that still climbs (land.CROSSING: the flight, the lane), the lower half of the lane stood over the treads beside it, a bare
    step along the flight's edge. There the lane falls to the flight: over `ease` m beside the flight its ground goes from the height of the treads to
    the lane's own, only where the lane is the higher one. Rejected: a landing as deep as the lane, because the flight has no room for it: what is
    left of its climb would be steeper than a stair may be (spec.GRADE_DEG)."""
    H = t['Hc']
    ways = {w['id']: w for w in t['ways']}
    for c in L.CROSSING:
        flight, lane = ways[c['flight']], ways[c['lane']]
        q = np.c_[T.GX.ravel(), T.GY.ravel()]
        off, near = cKDTree(flight['p']).query(q)
        on_lane = cKDTree(lane['p']).query(q)[0] <= lane['w'] / 2 + L.WAY_CUT['corridor']
        beside = off - flight['w'] / 2                                            # metres from the flight's edge; under 0 on it
        sel = on_lane & (beside > 0) & (beside < c['ease']) & (near > 0) & (near < len(flight['p']) - 1)      # (its two ends are the quay's and the square's)
        tread = interpolated_height(flight['p'], flight['z'], q[sel], near[sel])
        ground = H.ravel()[sel]
        H.ravel()[sel] = np.where(ground > tread, tread + (ground - tread) * T.smooth(0.0, c['ease'], beside[sel]), ground)


def way_slide(t, walls):
    """(DX, DY): the pull `walls` of the walls of the terraces, and with it how far each point of the ground's grid is moved in plan at the edges of the ways of the drawn form (ground.triangles; land.WAY_SLIDE). A way that
    runs across the grid leaves it at another place in every cell, so the foot of its bank and the brim of a drop beside it wandered by up to a cell and were drawn as teeth. The points
    of the way beside a step are pulled out to its edge and those past it to just behind that line, as at the walls of the terraces
    (terraces.slide), so the edge runs along the way and the step lies in the wall that stands there. A point that two ways pull is left, and so are the corners of a cell that the two pulls together would fold."""
    S = L.WAY_SLIDE
    H = t['Hc']
    on_form = contains_xy(Polygon(L.FORM_AT['region']), T.GX, T.GY)
    DX, DY = np.zeros(H.shape), np.zeros(H.shape)
    pulls = np.zeros(H.shape, np.int32)
    for w in t['ways']:
        if w.get('nocarve') or w.get('closed') or w.get('plaza'):
            continue
        ls = LineString(w['p'])
        line = w['w'] / 2 + S['edge']
        win = T.window(ls.buffer(line + 3 * T.RES).bounds)
        g = np.stack([T.GX[win].ravel(), T.GY[win].ravel()], 1)
        pts = shapely.points(g)
        off, s = shapely.distance(ls, pts), shapely.line_locate_point(ls, pts)
        q = shapely.get_coordinates(shapely.line_interpolate_point(ls, s))
        shape = T.GX[win].shape
        o, h = off.reshape(shape), H[win]
        steps = np.zeros(shape, bool)                                            # the points with a neighbour across the line that lies higher or lower
        for dj, di in ((0, 1), (1, 0), (1, 1), (1, -1)):
            a = (slice(0, shape[0] - dj), slice(max(0, -di), shape[1] - max(0, di)))
            b = (slice(dj, None), slice(max(0, di), shape[1] - max(0, -di)))
            across = ((o[a] <= line) != (o[b] <= line)) & (np.abs(h[a] - h[b]) >= S['least'])
            steps[a] |= across; steps[b] |= across
        beside = (s > 1e-6) & (s < ls.length - 1e-6)
        pull = steps.ravel() & beside & (np.abs(off - line) < S['reach']) & (off > 1e-6) & on_form[win].ravel()
        to = np.where(off <= line, line, np.maximum(off, line + S['wide']))
        move = (q + (g - q) / np.maximum(off, 1e-9)[:, None] * to[:, None] - g) * pull[:, None]
        pull = pull.reshape(shape)
        DX[win] = np.where(pull, move[:, 0].reshape(shape), DX[win])
        DY[win] = np.where(pull, move[:, 1].reshape(shape), DY[win])
        pulls[win] += pull
    for off in (DX, DY):
        off[(pulls > 1) | (walls[0] != 0) | (walls[1] != 0)] = 0.0
    for _ in range(4):                                                         # (a corner left at its place can fold the next cell)
        X, Y = T.GX + walls[0] + DX, T.GY + walls[1] + DY
        c = [(X[r, s], Y[r, s]) for r, s in ((np.s_[:-1], np.s_[:-1]), (np.s_[:-1], np.s_[1:]), (np.s_[1:], np.s_[1:]), (np.s_[1:], np.s_[:-1]))]     # the corners of the cells, in turn
        folded = np.zeros(c[0][0].shape, bool)
        for k in range(4):
            (ax, ay), (bx, by), (cx, cy) = c[k - 1], c[k], c[(k + 1) % 4]
            folded |= (bx - ax) * (cy - by) - (by - ay) * (cx - bx) < 0.02 * T.RES ** 2
        for r in (np.s_[:-1], np.s_[1:]):
            for s in (np.s_[:-1], np.s_[1:]):
                DX[r, s][folded] = 0.0
                DY[r, s][folded] = 0.0
    return walls[0] + DX, walls[1] + DY


def fill_beside(t, blds):
    """Fill the slots that the cuts of the houses dug beside the ways (land.BESIDE): a cell within BESIDE['way'] m of a way's edge and within HOUSE_CUT['margin'] m of a
    footprint (outside it) is raised to BESIDE['under'] m under the way's height there (never lowered). A house is cut level at its door and the cut eases out round it; the
    way beside it is kept, so where the two are closer than the cut's margin a strip of ground between them was left metres under the way, a slot along the road. The fill
    stays a little under the way, so that the treads of a stair stand clear over it, and never comes nearer than BESIDE['eave'] m under the eave of a house within the
    margin: where the way looks down on a roof, ground up to the way would bury the roof's edge and make the roof a floor (DESIGN 2, principle 3). A drop deeper than BESIDE['deep'] m is not a slot but a
    height between the way and the house, kept for a wall or a foot of the house of its own (DESIGN 14, the ground). The ways laid over things rather than cut
    into the ground (`nocarve`: the pier, the roofs of the sheds) and those under the rock are not filled to. A house on a plinth leaves the ground as it is and dug no slot, so on the drawn form
    nothing is filled beside one: at its corner the fill stood as a block of earth 3 m high."""
    H = t['Hc']
    house = np.zeros(H.shape, bool)
    eave = np.full(H.shape, -1e9)                                     # the highest eave of the houses within the margin of each cell
    for b in blds:
        if b['plinth'] and contains_xy(Polygon(L.FORM_AT['region']), *b['c']):
            continue
        win = T.window(b['poly'].buffer(L.HOUSE_CUT['margin']).bounds)
        house[win] |= contains_xy(b['poly'], T.GX[win], T.GY[win])
        near = contains_xy(b['poly'].buffer(L.HOUSE_CUT['margin']), T.GX[win], T.GY[win])
        eave[win] = np.where(near, np.maximum(eave[win], b['eave']), eave[win])
    near_house = ~house & (distance_transform_edt(~house) * T.RES <= L.HOUSE_CUT['margin'])
    free = t['land'] & ~t['kept'] & near_house
    for w in t['ways']:
        if w.get('nocarve'):
            continue
        p, z = w['p'], w['z']
        half = w['w'] / 2; reach = half + L.BESIDE['way']
        win = T.window((p[:, 0].min() - reach, p[:, 1].min() - reach, p[:, 0].max() + reach, p[:, 1].max() + reach))
        gx = T.GX[win]; gy = T.GY[win]
        dist, idx = cKDTree(p).query(np.c_[gx.ravel(), gy.ravel()])
        strip = free[win] & (dist.reshape(gx.shape) <= reach)
        if not strip.any():
            continue
        zc = interpolated_height(p, z, np.c_[gx[strip], gy[strip]], idx.reshape(gx.shape)[strip]) - L.BESIDE['under']
        sub = H[win]
        zc = np.minimum(zc, eave[win][strip] - L.BESIDE['eave'])
        shallow = zc - sub[strip] <= L.BESIDE['deep']
        sub[strip] = np.where(shallow, np.maximum(sub[strip], zc), sub[strip])
        H[win] = sub


def fill_hollows(t):
    """Fill the hollows of land.HOLLOWS up to a slope that rises from the road beside them: the ground is only raised, never cut, and no way is touched."""
    c, H = L.HOLLOWS, t['Hc']
    level = t['lane'] & ~t['stairm']
    away, near = distance_transform_edt(~level, return_indices=True)
    slope = gaussian_filter(H[tuple(near)] - c['under'] + c['rise'] * away * T.RES, c['blur'] / T.RES)
    for outline in c['of']:
        inside = contains_xy(Polygon(outline), T.GX, T.GY) & ~t['lane'] & ~t['footprint'] & t['land']
        H[:] = np.where(inside, np.maximum(H, slope), H)


def fill_behind(t, blds):
    """Fill the slots behind the buildings of land.BEHIND (`of`: tags, or kinds): where the ground behind the back wall drops more than `held` m under the bank, the
    ground just past `deep` m from the wall, it is raised to `under` m under the bank. A body (0.7 m across) that fell from the lane into a slot that narrow
    was wedged between the bank and the wall, neither standing nor falling. The fill runs along the whole back wall: a fill of a part of it was a dam, and
    the rest of the slot a pit without its way out. Beside a flat roof (the sheds, walked already) it stops `under` m under the roof's edge, beside another BESIDE['eave'] m
    under the eave, as fill_beside does. t['filled'] marks the raised cells: a stone apron covers their seam with the wall (parts/edges.py aprons)."""
    B = L.BEHIND
    H = t['Hc']
    t['filled'] = np.zeros(H.shape, bool)
    for b in blds:
        if b.get('tag', b['kind']) not in B['of']:
            continue
        win = T.window(b['poly'].buffer(B['deep'] + 1.0).bounds)
        dx, dy = T.GX[win] - b['c'][0], T.GY[win] - b['c'][1]
        along = dx * b['t'][0] + dy * b['t'][1]
        back = -(dx * b['front'][0] + dy * b['front'][1]) - b['d'] / 2             # metres behind the back wall
        beside = np.abs(along) <= b['w'] / 2 + B['past']
        strip = beside & (back > 0) & (back <= B['deep']) & t['land'][win] & ~t['kept'][win]
        bank = beside & (back > B['deep']) & (back <= B['deep'] + 2 * T.RES)
        sub = H[win]
        near = distance_transform_edt(~bank, return_distances=False, return_indices=True)
        level = sub[tuple(near)] - B['under']                                    # under the bank's point nearest to each cell
        fill = np.minimum(level, b['eave'] - (B['under'] if b['roof'] == 'flat' else L.BESIDE['eave']))
        low = strip & (level - sub > B['held']) & (fill > sub)
        H[win] = np.where(low, fill, sub)
        t['filled'][win] |= low
