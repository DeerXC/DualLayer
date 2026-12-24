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
    island_rock the island's rocks and their colours

The numbers are land.KIT and land.ROCKS; the beds' are land.BEDS and the dip is land.CLIFF's.
"""
import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates
from shapely import contains_xy
from shapely.geometry import LineString, box
from shapely.ops import unary_union

from .. import ground as G, land as L, spec, terrain as T
from ..mesh import P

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
    """The kit of rocks: KIT `count` shapes, each (points (n, 3), triangles (m, 3) wound to look out), inside the box of half a metre each way. A shape is a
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
        out.append((pts, tri))
    _CACHE['kit'] = out
    return out


def rocks(plan, H, room):
    """The rocks on the triangles `plan` (n, 3, 3) of the steep rock: a dict of arrays, one row a rock: `at` its middle, `t`, `u`, `n` its frame (along the
    face, up it, out of it), `size` its length, height and depth along them, `shape` its shape of the kit, `var` its share of chance. `room`: for points, the
    metres to the nearest way, house or cellar in plan.

    Points are drawn by chance on the rock; a point takes a rock as long as chance gives (ROCKS sizes), but no longer than the room there allows (`room`
    of ROCKS: a rock stands out of the face by a share of its depth, and keeps off what is built), turned to the face (the ground's normal blurred over
    BEDS normal_blur) with its length along the beds, then turned out of true. The long ones are placed first; a rock keeps `apart` of the two lengths
    from every other, so neighbours run into each other and no joint is a straight gap. A rock is sunk `sunk` of its depth into the face."""
    b = L.ROCKS
    rng = np.random.default_rng(b['seed'])
    area = 0.5 * np.linalg.norm(np.cross(plan[:, 1] - plan[:, 0], plan[:, 2] - plan[:, 0]), axis=1)
    pick = rng.choice(len(plan), int(area.sum() / b['per']), p=area / area.sum())
    r = rng.random((len(pick), 2))
    r = np.where((r.sum(1) > 1)[:, None], 1 - r, r)
    p = plan[pick, 0] + (plan[pick, 1] - plan[pick, 0]) * r[:, :1] + (plan[pick, 2] - plan[pick, 0]) * r[:, 1:]
    n, slope = normal(p, H)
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


def rock_mesh(rk):
    """The triangles (n, 3, 3) of the rocks `rk` and, for each, the number of its rock."""
    tris, of = [], []
    shapes = kit()
    for s, (pts, tri) in enumerate(shapes):
        for i in np.flatnonzero(rk['shape'] == s):
            q = pts * rk['size'][i]
            w = rk['at'][i] + q[:, :1] * rk['t'][i] + q[:, 1:2] * rk['u'][i] + q[:, 2:] * rk['n'][i]
            tris.append(w[tri]); of.append(np.full(len(tri), i))
    return np.concatenate(tris), np.concatenate(of)


def rock_colours(rk, of, tris):
    """The colour of each triangle: the rock's colour in one of ROCKS `tones`, by the chance of its rock, and by where the face looks, from `under` (a face
    that looks down: little of the sky reaches it) to `top` in `steps` even steps (each tone is a material of the town file). A rock of one tone lost its
    faces in the shade, where the sun does not tell them apart."""
    b = L.ROCKS
    step = np.array(b['tones'])[(rk['var'] * len(b['tones'])).astype(int)]
    nrm = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    up = np.rint((nrm[:, 2] / np.linalg.norm(nrm, axis=1) + 1.0) / 2.0 * (b['steps'] - 1)) / (b['steps'] - 1)
    return np.array(P['rock'])[None, :] * (step[of] * (b['under'] + (b['top'] - b['under']) * up))[:, None]


def island_rock(t, gv, kinds, art):
    """The island's rocks: (their triangles, their colours). They stand on the steep rock: the ground's triangles `gv` that the map of the kinds `kinds`
    draws as rock (ground.drawn_as_rock) and the faces of the cliffs. `art`: for points (n, 2 or 3), whether an area of art draws its own rock there
    (world.in_art_ground): left out."""
    from scipy.ndimage import distance_transform_edt
    gv = np.asarray(gv, np.float64)
    faces = np.asarray(t['cliffs']['tris'], np.float64)
    plan = np.concatenate([gv[G.drawn_as_rock(kinds, gv) & ~art(gv.mean(axis=1))], faces[~art(faces.mean(axis=1))]])
    if not len(plan):
        return np.zeros((0, 3, 3)), np.zeros((0, 3))
    x0, x1, y0, y1 = spec.BELLSTAIR['room']                                   # the cellar under its mound: a rock on the mound came through its roof
    ways = unary_union([LineString(w['p']).buffer(w['w'] / 2) for w in t['ways']] + [box(x0, y0, x1, y1)])
    off = distance_transform_edt(~(t['lane'] | t['quay'] | t['footprint'] | contains_xy(ways, T.GX, T.GY))) * T.RES
    rk = rocks(plan, t['Hc'], lambda q: at_grid(off, q[:, 0], q[:, 1]))
    tris, of = rock_mesh(rk)
    return tris, rock_colours(rk, of, tris)
