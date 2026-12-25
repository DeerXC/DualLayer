"""The rock as it is drawn (docs/DESIGN.md 7.13). The plan's surface of the rock (the ground's triangles and the faces of the cliffs, parts/cliffs.py) is
drawn by the terrain's shader, smooth, in the rock's colour of the map of the kinds: the mass. On it, where it is steep, stand rocks of a kit, large and
run into each other and into the face, as the cliffs of a stylised game are assembled from a few sculpted rocks; they are solid, so the body and the camera
are stopped by them.

    feet        the foot of every bed, from under the sea to over the summit, each bed its own thickness (the lines of the cliffs' faces, parts/cliffs.py)
    wave        the slow wave of the beds over the island, on the grid of heights
    grid_level  the height of the grid's points measured across the beds: their height, the dip to the east and the wave
    kit         the shapes of the rocks: boxes cut by planes
    rocks       the rocks: for each its place, its frame on the face, its size and its shape
    rock_mesh   their triangles
    occlusion   how much of the sky a point of a rock loses to the rocks beside it and to the mass it stands in
    as_drawn    the rocks as they are drawn: cut fine enough to hold the occlusion, without what lies inside a neighbour
    island_rock the island's rocks: those on the steep rock, on the feet of the houses (parts/houses.py) and the boulders (parts/boulders.py)

The numbers are land.KIT, land.ROCKS, land.FOOT_ROCKS and land.CONTACT; the beds' are land.BEDS and the dip is land.CLIFF's.
"""
import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates
from scipy.spatial import cKDTree
from shapely import contains_xy
from shapely.geometry import LineString, Point, box
from shapely.ops import unary_union

from .. import ground as G, land as L, spec, terrain as T

_CACHE = {}


def feet():
    """The level of the foot of every bed, rising: each bed's thickness drawn once (the same beds every build), thin (BEDS thin) or thick (BEDS thick) by chance,
    `thin_share` of them thin: a thickness drawn evenly between 0.6 and 1.6 m read as ruled, beds of about one size."""
    if 'levels' not in _CACHE:
        b = L.BEDS
        rng = np.random.default_rng(b['seed'])
        lo, hi = b['span']
        n = int(np.ceil((hi - lo) / b['thin'][0])) + 1
        size = np.where(rng.random(n) < b['thin_share'], rng.uniform(*b['thin'], n), rng.uniform(*b['thick'], n))
        _CACHE['levels'] = lo + np.concatenate([[0.0], np.cumsum(size)])
    return _CACHE['levels']


def wave():
    """The wave of the beds at the points of the grid of heights [j, i]: smooth noise of BEDS wave_size, BEDS wave m at one standard deviation."""
    if 'wave' not in _CACHE:
        b = L.BEDS
        w = gaussian_filter(np.random.default_rng(b['seed'] + 1).standard_normal(T.GX.shape), b['wave_size'] / T.RES)
        _CACHE['wave'] = w / w.std() * b['wave']
    return _CACHE['wave']


def at_grid(field, x, y):
    """A field of the grid of heights read at points (x, y), between its four nearest points (bilinear)."""
    return map_coordinates(field, [(np.asarray(y) - T.Y0) / T.RES, (np.asarray(x) - T.X0) / T.RES], order=1, mode='nearest')


def grid_level(H):
    """The level of the points of the grid of heights, whose heights are H (parts/cliffs.py draws its lines on it)."""
    return H + L.CLIFF['dip'] * T.GX + wave()


def steep(slope):
    """How much of the beds rock of this slope (degrees) shows: none under BEDS gentle[0], all over gentle[1]. On gentle rock the levels cross the ground's
    cells of 0.5 m at a slant, and the beds cut them into a saw of facets (the mule road, the market: round 2 of game shots)."""
    return T.smooth(*L.BEDS['gentle'], slope)


def normal(p, H):
    """The ground's normal blurred over BEDS normal_blur m at points p (n, 3), and its slope in degrees."""
    Hb = gaussian_filter(H, L.BEDS['normal_blur'] / T.RES)
    gy, gx = np.gradient(Hb, T.RES)
    n = np.stack([at_grid(-gx, p[:, 0], p[:, 1]), at_grid(-gy, p[:, 0], p[:, 1]), np.ones(len(p))], 1)
    slope = np.degrees(np.arccos(1.0 / np.linalg.norm(n, axis=1)))
    return n / np.linalg.norm(n, axis=1, keepdims=True), slope


def kit():
    """The kit of rocks: KIT `count` shapes, each (points (n, 3), triangles (m, 3) wound to look out, planes (k, 4): normal and distance), inside the box of half a metre each way. A shape is a
    box cut by planes, as a sculptor's first pass: a plane across some of its twelve edges (each its own depth), across some of its corners, and a few
    large cuts anywhere; every plane a little out of true. What is left is a rock of large flat faces of many sizes, none parallel."""
    if 'kit' in _CACHE:
        return _CACHE['kit']
    from scipy.spatial import ConvexHull, HalfspaceIntersection
    k = L.KIT
    rng = np.random.default_rng(k['seed'])
    out = []
    for _ in range(k['count']):
        normals, depth = [], []
        for axis in range(3):                                                 # the six faces of the box
            for sign in (-1.0, 1.0):
                normals.append(np.eye(3)[axis] * sign); depth.append(1.0)
        for a1 in range(3):                                                   # its twelve edges
            for a2 in range(a1 + 1, 3):
                for s1 in (-1.0, 1.0):
                    for s2 in (-1.0, 1.0):
                        if rng.random() < k['edges']:
                            normals.append(np.eye(3)[a1] * s1 + np.eye(3)[a2] * s2); depth.append(rng.uniform(*k['edge']))
        for sx in (-1.0, 1.0):                                                # its eight corners
            for sy in (-1.0, 1.0):
                for sz in (-1.0, 1.0):
                    if rng.random() < k['corners']:
                        normals.append(np.array([sx, sy, sz])); depth.append(rng.uniform(*k['corner']))
        for _cut in range(k['cuts']):                                         # the large cuts
            normals.append(rng.standard_normal(3)); depth.append(rng.uniform(*k['cut']))
        n = np.array(normals) + rng.normal(0.0, k['untrue'], (len(normals), 3)) * (np.arange(len(normals)) >= 6)[:, None]
        n /= np.linalg.norm(n, axis=1, keepdims=True)
        reach = np.abs(n).sum(1) * 0.5                                        # how far the box of half a metre reaches along each normal
        half = np.concatenate([n, -(reach * np.array(depth))[:, None]], 1)    # n x - d <= 0
        pts = HalfspaceIntersection(half, np.zeros(3)).intersections
        hull = ConvexHull(pts)
        tri = hull.simplices.copy()
        flip = (np.cross(pts[tri[:, 1]] - pts[tri[:, 0]], pts[tri[:, 2]] - pts[tri[:, 0]]) * hull.equations[:, :3]).sum(1) < 0
        tri[flip] = tri[flip][:, ::-1]
        out.append((pts, tri, np.unique(np.round(hull.equations, 6), axis=0)))
    _CACHE['kit'] = out
    return out


def rocks(plan, H, room, b=L.ROCKS, facing=None):
    """The rocks on the triangles `plan` (n, 3, 3) of the steep rock: a dict of arrays, one row a rock: `at` its middle, `t`, `u`, `n` its frame (along the
    face, up it, out of it), `size` its length, height and depth along them, `shape` its shape of the kit, `var` its share of chance. `room`: for points, the
    metres to the nearest way, house or cellar. `b`: the numbers, land.ROCKS or those of a kind of rock that differs from it.
    `facing` (n, 3): the normals of the triangles where they are not the ground's (the feet of the houses), all steep.

    Points are drawn by chance on the rock; a point takes a rock as long as chance gives (ROCKS sizes), but no longer than the room there allows (`room`
    of ROCKS: a rock stands out of the face by a share of its depth, and keeps off what is built), turned to the face (the ground's normal blurred over
    BEDS normal_blur) with its length along the beds, then turned out of true. The long ones are placed first; a rock keeps `apart` of the two lengths
    from every other, so neighbours run into each other and no joint is a straight gap. A rock is sunk `sunk` of its depth into the face."""
    rng = np.random.default_rng(b['seed'])
    area = 0.5 * np.linalg.norm(np.cross(plan[:, 1] - plan[:, 0], plan[:, 2] - plan[:, 0]), axis=1)
    pick = rng.choice(len(plan), int(area.sum() / b['per']), p=area / area.sum())
    r = rng.random((len(pick), 2))
    r = np.where((r.sum(1) > 1)[:, None], 1 - r, r)
    p = plan[pick, 0] + (plan[pick, 1] - plan[pick, 0]) * r[:, :1] + (plan[pick, 2] - plan[pick, 0]) * r[:, 1:]
    n, slope = normal(p, H) if facing is None else (facing[pick], np.full(len(pick), 90.0))
    kind = rng.choice(len(b['sizes']), len(p), p=[share for share, _lo, _hi in b['sizes']])
    size = np.array([rng.uniform(b['sizes'][j][1], b['sizes'][j][2]) for j in kind])
    size = np.minimum(size, (room(p) - b['room'][0]) * b['room'][1])
    ok = (steep(slope) > b['least']) & (size >= b['sizes'][-1][1])
    p, n, size = p[ok], n[ok], size[ok]
    order = np.argsort(-size, kind='stable')
    cell = b['sizes'][0][2]
    taken, keep = {}, []
    for i in order:
        c = tuple(np.floor(p[i] / cell).astype(int))
        near = [j for dx in (-1, 0, 1) for dy in (-1, 0, 1) for dz in (-1, 0, 1) for j in taken.get((c[0] + dx, c[1] + dy, c[2] + dz), ())]
        if not near or (np.linalg.norm(p[near] - p[i], axis=1) > b['apart'] * (size[i] + size[near])).all():
            taken.setdefault(c, []).append(i)
            keep.append(i)
    keep = np.array(sorted(keep))
    p, n, size = p[keep], n[keep], size[keep]
    m = len(p)
    t = np.stack([-n[:, 1], n[:, 0], np.zeros(m)], 1)
    t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9)
    u = np.cross(n, t)
    for about, most in zip('nut', b['turn']):                                 # out of true: about the face's normal (the bed tips), its upright, its length
        ang = np.radians(rng.uniform(-most, most, m))[:, None]
        if about == 'n':
            t, u = t * np.cos(ang) + u * np.sin(ang), u * np.cos(ang) - t * np.sin(ang)
        elif about == 'u':
            t, n = t * np.cos(ang) + n * np.sin(ang), n * np.cos(ang) - t * np.sin(ang)
        else:
            u, n = u * np.cos(ang) + n * np.sin(ang), n * np.cos(ang) - u * np.sin(ang)
    high = size * np.where(rng.random(m) < b['pillars'][0], rng.uniform(*b['pillars'][1:], m), rng.uniform(*b['high'], m))
    deep = np.minimum(size, high) * rng.uniform(*b['deep'], m)
    at = p - n * (deep * (b['sunk'] - 0.5))[:, None]
    return dict(at=at, t=t, u=u, n=n, size=np.stack([size, high, deep], 1), shape=rng.integers(0, L.KIT['count'], m), var=rng.random(m))


def joined(*groups):
    """Groups of rocks (as `rocks` gives them) as one; a rock's `var` keeps its own chance."""
    return {k: np.concatenate([g[k] for g in groups]) for k in groups[0]}


def rock_mesh(rk):
    """The triangles (n, 3, 3) of the rocks `rk` and, for each, the number of its rock."""
    tris, of = [], []
    shapes = kit()
    for s, (pts, tri, _planes) in enumerate(shapes):
        for i in np.flatnonzero(rk['shape'] == s):
            q = pts * rk['size'][i]
            w = rk['at'][i] + q[:, :1] * rk['t'][i] + q[:, 1:2] * rk['u'][i] + q[:, 2:] * rk['n'][i]
            tris.append(w[tri]); of.append(np.full(len(tri), i))
    return np.concatenate(tris), np.concatenate(of)


def rock_tones(rk, of, tris):
    """The tone of each triangle, a part of the rock's colour: one of ROCKS `tones` by the chance of its rock, times where the face looks, from `under` (a face
    that looks down: little of the sky reaches it) to `top` in `steps` even steps (each tone is a material of the town file)."""
    b = L.ROCKS
    step = np.array(b['tones'])[(rk['var'] * len(b['tones'])).astype(int)]
    nrm = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    up = np.rint((nrm[:, 2] / np.linalg.norm(nrm, axis=1) + 1.0) / 2.0 * (b['steps'] - 1)) / (b['steps'] - 1)
    return step[of] * (b['under'] + (b['top'] - b['under']) * up)


def fine(tris, side):
    """The triangles (n, 3, 3) cut into even smaller ones whose sides are at most `side` m, and for each the number of the one it is a part of."""
    longest = np.linalg.norm(tris - np.roll(tris, 1, axis=1), axis=2).max(axis=1)
    cuts = np.maximum(np.ceil(longest / side).astype(int), 1)
    out, of = [], []
    for k in np.unique(cuts):
        own = np.flatnonzero(cuts == k)
        # the weights of the second and the third corner at the corners of the k * k parts: those that stand as the whole does, then those turned round
        parts = [((i, j), (i + 1, j), (i, j + 1)) for i in range(k) for j in range(k - i)]
        parts += [((i + 1, j), (i + 1, j + 1), (i, j + 1)) for i in range(k) for j in range(k - i - 1)]
        w = np.array(parts, float) / k                                        # (k * k, 3, 2)
        a, b, c = (tris[own, q][:, None, None, :] for q in range(3))
        out.append((a + (b - a) * w[None, :, :, :1] + (c - a) * w[None, :, :, 1:]).reshape(-1, 3, 3))
        of.append(np.repeat(own, k * k))
    return np.concatenate(out or [tris[:0]]), np.concatenate(of or [np.zeros(0, int)])


def within(rk, i, p):
    """How far the points p (n, 3) lie from the surface of rock i, in metres: under 0 inside it. The largest of the distances from its planes, which is the
    distance itself in front of a face and a little less than it off an edge."""
    size = rk['size'][i]
    planes = kit()[rk['shape'][i]][2]                                          # (m, 4): n x + d is 0 on the face of the shape of the kit
    q = (p - rk['at'][i]) @ np.stack([rk['t'][i], rk['u'][i], rk['n'][i]]).T
    n = planes[:, :3] / size                                                   # the same planes for the rock stretched to its size
    return ((q @ n.T + planes[:, 3]) / np.linalg.norm(n, axis=1)).max(axis=1)


def occlusion(rk, p, n, of, H):
    """(how much of the sky each point p (m, 3) of the rocks sees, 0 .. 1; whether it lies inside another rock or in the mass). `n` its face's normal, `of` its rock.

    From the point steps are taken out along the normal (land.CONTACT steps). In the open the nearest surface is as far off as the step is long; what is missing
    of that is something beside the point that hides a part of the sky. The steps weigh less the longer they are. The distances to the
    rocks are known (`within`), and to the mass it is the height over the ground times the cosine of its slope, so no ray is cast."""
    c = L.CONTACT
    steps = np.array(c['steps'])
    weight = np.array(c['weights'])
    gy, gx = np.gradient(gaussian_filter(H, L.BEDS['normal_blur'] / T.RES), T.RES)
    cosine = 1.0 / np.sqrt(1.0 + gx ** 2 + gy ** 2)

    def mass(q):
        return (q[:, 2] - at_grid(H, q[:, 0], q[:, 1])) * at_grid(cosine, q[:, 0], q[:, 1])
    out = p[:, None, :] + n[:, None, :] * np.r_[0.0, steps][None, :, None]      # the point itself, then the steps out from it: (m, 1 + steps, 3)
    near = mass(out.reshape(-1, 3)).reshape(out.shape[:2])
    half = np.linalg.norm(rk['size'], axis=1) / 2
    order = np.argsort(of, kind='stable')
    first = np.searchsorted(of[order], np.arange(len(half) + 1))
    tree = cKDTree(rk['at'])
    for i in range(len(half)):
        mine = order[first[i]:first[i + 1]]
        if not len(mine):
            continue
        q = p[mine]
        for j in tree.query_ball_point(rk['at'][i], half[i] + half.max() + steps[-1]):
            if j == i:
                continue
            hit = mine[((q - rk['at'][j]) ** 2).sum(axis=1) < (half[j] + 2 * steps[-1]) ** 2]        # the points whose longest step can come near rock j
            if len(hit):
                near[hit] = np.minimum(near[hit], within(rk, j, out[hit].reshape(-1, 3)).reshape(len(hit), -1))
    hidden = np.clip(1.0 - near[:, 1:] / steps, 0.0, 1.0) @ weight
    return 1.0 - (1.0 - c['least']) * np.clip(hidden, 0.0, 1.0), near[:, 0] < -c['buried']


def as_drawn(rk, H):
    """The rocks as they are drawn: (triangles (n, 3, 3), their normals (n, 3), the tone of each, the sky each corner sees (n, 3)). They are cut twice as coarse as
    CONTACT `side` first, and to `side` only where the shade changes by more than `step` over a triangle that is not all in the deep shade (`deep`): the open middle of a large face stays a few triangles.
    A triangle whose three corners lie inside a neighbour or in the mass is left out: nobody sees it."""
    c = L.CONTACT
    tris, of = rock_mesh(rk)
    nrm = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-12)

    def shaded(cut, part):
        seen, buried = occlusion(rk, cut.reshape(-1, 3), np.repeat(nrm[part], 3, axis=0), np.repeat(of[part], 3), H)
        keep = ~buried.reshape(-1, 3).all(axis=1)
        return cut[keep], part[keep], seen.reshape(-1, 3)[keep]
    cut, part, seen = shaded(*fine(tris, 2 * c['side']))
    again = (np.ptp(seen, axis=1) > c['step']) & (seen.max(axis=1) > c['deep'])
    finer, own = fine(cut[again], c['side'])
    finer, finer_part, finer_seen = shaded(finer, part[again][own])
    cut, part, seen = (np.concatenate([a[~again], b]) for a, b in ((cut, finer), (part, finer_part), (seen, finer_seen)))
    return cut, nrm[part], rock_tones(rk, of, tris)[part], seen


def island_rock(t, gv, kinds, art, feet):
    """The island's rocks (as `rocks` gives them). They stand on the steep rock: the ground's triangles `gv` that the map of the kinds `kinds`
    draws as rock (ground.drawn_as_rock) and the faces of the cliffs; on the feet of the houses, `feet` (triangles, parts/houses.py rock_feet); and as boulders on the
    grass. `art`: for points (n, 2 or 3), whether an area of art draws its own rock there (world.in_art_ground): left out."""
    from scipy.ndimage import distance_transform_edt
    from . import boulders
    gv = np.asarray(gv, np.float64)
    faces = np.asarray(t['cliffs']['tris'], np.float64)
    mid = gv.mean(axis=1)
    terraced = at_grid(t['terraced'].astype(float), mid[:, 0], mid[:, 1]) > 0.5     # a bank of a terrace is earth: a rock in it came through the dry wall beside it
    plan = np.concatenate([gv[G.drawn_as_rock(kinds, gv) & ~terraced & ~art(mid)], faces[~art(faces.mean(axis=1))]])
    x0, x1, y0, y1 = spec.BELLSTAIR['room']                                   # the cellar under its mound: a rock on the mound came through its roof; and the tower's round room
    kept = unary_union([box(x0, y0, x1, y1), Point(spec.LIGHTHOUSE).buffer(spec.LIGHT['r0'])])
    ways = t['lane'] | t['quay'] | contains_xy(unary_union([LineString(w['p']).buffer(w['w'] / 2) for w in t['ways']]), T.GX, T.GY)
    kept = contains_xy(kept, T.GX, T.GY)
    built = distance_transform_edt(~(t['footprint'] | kept)) * T.RES
    house, rooms = distance_transform_edt(~t['footprint']) * T.RES, distance_transform_edt(~kept) * T.RES
    off_ways = distance_transform_edt(~ways) * T.RES
    each = [contains_xy(LineString(w['p']).buffer(w['w'] / 2), T.GX, T.GY) for w in t['ways']]
    each = [m for m in each + [ways & ~np.any(each, axis=0)] if m.any()]        # every way by itself, and the squares and the quay together

    off_each = []                                                               # for every way: the metres in plan to it, and the height of its nearest point
    for m in each:
        off, (jy, jx) = distance_transform_edt(~m, return_indices=True)
        off_each.append((off * T.RES, t['Hc'][jy, jx]))

    def beside(q):
        """The metres in plan from points q to the nearest way."""
        return at_grid(off_ways, q[:, 0], q[:, 1])

    def built_or_way(q):
        """The metres in plan from points q to what is built, or to the nearest way."""
        return np.minimum(at_grid(built, q[:, 0], q[:, 1]), beside(q))

    def over_the_way(q):
        """The metres from points q to what is built, and to the nearest way: over the heads of those who walk it in space, not in plan. WHY: a cliff that stands
        at the edge of a road is no distance from it in plan at any height, and stayed a bare sheet from its foot to its top."""
        iy, ix = np.rint((q[:, 1] - T.Y0) / T.RES).astype(int), np.rint((q[:, 0] - T.X0) / T.RES).astype(int)
        clear = np.full(len(q), np.inf)
        for off, near in off_each:                                              # each way by itself: beside a stair over a lane, the height over the lane alone let rocks onto the stair
            over = np.maximum(q[:, 2] - near[iy, ix] - L.ROAD_ROCKS['head'], 0.0)
            clear = np.minimum(clear, np.hypot(at_grid(off, q[:, 0], q[:, 1]), over))
        return np.minimum.reduce([at_grid(house, q[:, 0], q[:, 1]) - L.ROAD_ROCKS['house'], at_grid(rooms, q[:, 0], q[:, 1]), clear])

    trodden = distance_transform_edt(~(ways | kept)) * T.RES   # a rock of a house's foot keeps off the ways, and stands on the house
    near = beside(plan.mean(axis=1)) < L.ROAD_ROCKS['reach']
    groups = [rocks(plan[~near], t['Hc'], built_or_way), rocks(plan[near], t['Hc'], over_the_way, dict(L.ROCKS, **L.ROAD_ROCKS)), boulders.as_rocks(t['boulders'])]
    if len(feet):
        out = np.cross(feet[:, 1] - feet[:, 0], feet[:, 2] - feet[:, 0])
        groups.append(rocks(feet, t['Hc'], lambda q: at_grid(trodden, q[:, 0], q[:, 1]), dict(L.ROCKS, **L.FOOT_ROCKS),
                            out / np.linalg.norm(out, axis=1, keepdims=True)))
    return joined(*groups)
