"""The grass (DESIGN 6.13): where a tuft stands, how high, how it leans, as rows of the town file that the game draws as blades (src/render/Grass.h, shaders/grass.hlsli).

The numbers are land.GRASS. A tuft needs ground of the kind grass (ground.kinds), and keeps off the ways, the doors, the houses, the finds and everything drawn that stands on
the ground (`covered`). The ground's edges are moved by a brush of noise on the GPU, so a tuft may stand in the band where an edge moves; the game folds each blade whose root the
drawn ground is not grass under.

Every draw is made for the whole square of the grid it belongs to, kept or not (`draws`), so a change of the ground moves only the tufts on it (DESIGN 7.10).
"""
import math
from typing import NamedTuple

import numpy as np
import shapely
from scipy.ndimage import distance_transform_edt, gaussian_filter, map_coordinates
from scipy.spatial import cKDTree
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

from .. import ground as G, land as L, spec, terrain as T
from ..geo import seeded
from . import beacon

BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]])     # each prefix of the order is spread evenly over the 4 x 4 places


class Tufts(NamedTuple):
    """The tufts, an array for each number, sorted by square (row by row from the south, each from the west) and by `order` in a square."""
    foot: np.ndarray        # (n, 3): the middle of the tuft on the ground, the island's axes
    normal: np.ndarray      # (n, 3): the ground's
    height: np.ndarray      # metres: of a blade of the tuft
    radius: np.ndarray      # metres: how far its roots stand from the middle
    facing: np.ndarray      # radians from east toward north: the way its clump leans
    lean: np.ndarray        # radians: how far
    order: np.ndarray       # 0 .. 1: far off only the tufts of a small order are drawn
    tone: np.ndarray        # -1 .. 1: how light its clump is
    ears: np.ndarray        # True: a tuft with ears of seed over its blades
    bed: np.ndarray         # True: on the top of a thing (a terrace of the orchard), where the map of the kinds does not say grass
    wild: np.ndarray        # True: in B only, when no one keeps the place
    seed: np.ndarray        # a whole number for the turns of its blades
    square: np.ndarray      # (n, 2): the square it is drawn with (iy, ix)


def draws(name, per, n):
    """(ny * per, nx * per, n) numbers from 0 to 1: `per` x `per` places in each square of the island, each square with a generator of its own."""
    size = L.GRASS['square']
    nx, ny = math.ceil((T.X1 - T.X0) / size), math.ceil((T.Y1 - T.Y0) / size)
    rows = [np.concatenate([seeded(L.GRASS['seed'], name, i, j).random((per, per, n)) for i in range(nx)], axis=1) for j in range(ny)]
    return np.concatenate(rows, axis=0)


def covered(t, things):
    """[iy, ix] in cells of land.GRASS cover['cell'] m: True where one of the drawn triangles `things` (n, 3, 3) lies on the ground or stands on it. The triangles are walked in
    steps under a cell, and the points between `under` and `over` metres of the ground mark theirs."""
    c = L.GRASS['cover']
    s = c['cell']
    out = np.zeros((round((T.Y1 - T.Y0) / s), round((T.X1 - T.X0) / s)), bool)
    tri = np.asarray(things, float)
    ground = T.sample(t['Hc'], tri[..., 0], tri[..., 1])
    near = (tri[..., 2].min(axis=1) < ground.max(axis=1) + c['over'] + 2.0) & (tri[..., 2].max(axis=1) > ground.min(axis=1) + c['under'] - 2.0)
    tri = tri[near]
    longest = np.sqrt(((tri - np.roll(tri, 1, axis=1)) ** 2).sum(axis=2).max(axis=1))
    steps = np.maximum(np.ceil(longest / (0.9 * s)).astype(int), 1)
    for n in np.unique(steps):
        some = tri[steps == n]
        u, v = np.meshgrid(np.arange(n + 1) / n, np.arange(n + 1) / n)
        u, v = u[u + v <= 1 + 1e-9], v[u + v <= 1 + 1e-9]
        for part in np.array_split(some, max(1, len(some) * len(u) // 2000000)):
            p = (part[:, None, 0] * (1 - u - v)[None, :, None] + part[:, None, 1] * u[None, :, None] + part[:, None, 2] * v[None, :, None]).reshape(-1, 3)
            iy, ix = ((p[:, 1] - T.Y0) / s).astype(int), ((p[:, 0] - T.X0) / s).astype(int)
            ok = (iy >= 0) & (iy < out.shape[0]) & (ix >= 0) & (ix < out.shape[1])
            p, iy, ix = p[ok], iy[ok], ix[ok]
            over = p[:, 2] - T.surface(t['Hc'], p[:, 0], p[:, 1])
            on = (over > c['under']) & (over < c['over'])
            out[iy[on], ix[on]] = True
    return out


def kept_clear(t, blds, doors):
    """What no tuft stands in, as one prepared shape: the ways, the houses with their plinth, the lighthouse, the ground
    before each door and the finds."""
    g = L.GRASS
    soft = L.GROUND['earth'] + L.GROUND['lanes']                        # on bare earth and sand the map of kinds alone says where grass is (ground.grass_at_foot), but not on their steps
    earth = [LineString(w['p']).buffer(w['w'] / 2 - g['into_earth']) for w in t['ways'] if w['id'] in soft and w['kind'] == 'stair']
    hard = [LineString(w['p']).buffer(w['w'] / 2 + L.GROUND['pave_wider']) for w in t['ways'] if w['id'] not in soft]
    houses = [b['poly'].buffer(L.PLINTH['out'] + g['house']) for b in blds]
    d = g['door']
    before = []
    for x, y, nx, ny in doors:
        side = np.array([-ny, nx]) * d['wide'] / 2
        a, n = np.array([x, y]), np.array([nx, ny]) * d['deep']
        before.append(Polygon([a - side, a + side, a + side + n, a - side + n]))
    for b in blds:
        if 'tag' in b:
            n, a = np.array(b['front']), np.array(b['t']) * b['w'] / 2
            m = np.array(b['c']) + n * b['d'] / 2
            before.append(Polygon([m - a, m + a, m + a + n * g['front'], m - a + n * g['front']]))
    tower = beacon.taken().buffer(g['house'])
    shape = unary_union(earth + hard + houses + before + [tower] + [Point(*f.xy).buffer(g['find']) for f in t['finds']])
    shapely.prepare(shape)
    return shape


def clumps(x, y, patch, foot, rim):
    """(which way and how far it leans, its share of the height, its tone, whether it is in the clump) of each point, from the clump whose middle is nearest: one in each cell of
    the grid of land.GRASS clump. `patch`, `foot`, `rim`: 0 .. 1, how thick the grass is there and how near a wall's foot and an edge of the grass are."""
    g = L.GRASS
    c = g['clump']
    r = draws('clump', c['per'], 7)
    j, i = np.mgrid[0:r.shape[0], 0:r.shape[1]]
    s = g['square'] / c['per']
    mx, my = T.X0 + (i + r[..., 0]) * s, T.Y0 + (j + r[..., 1]) * s
    away, k = cKDTree(np.c_[mx.ravel(), my.ravel()]).query(np.c_[x, y])
    r = r.reshape(-1, 7)[k]
    lo, hi = c['spread']
    radius = (c['radius'][0] + (c['radius'][1] - c['radius'][0]) * patch) * (lo + (hi - lo) * r[:, 5]) + c['foot'] * foot + c['edge'] * rim
    there = r[:, 6] > c['bare'] * (1.0 - 0.6 * patch) * (1.0 - np.maximum(foot, rim))
    u = np.clip(away / radius, 0.0, 1.0)
    out = np.arctan2(y - my.ravel()[k], x - mx.ravel()[k])                    # a blade leans away from the middle of its clump, more at its rim
    dx, dy = c['lean'] * u * np.cos(out) + c['comb'] * np.cos(2 * math.pi * r[:, 2]), c['lean'] * u * np.sin(out) + c['comb'] * np.sin(2 * math.pi * r[:, 2])
    lo, hi = c['height']
    return dx, dy, (lo + (hi - lo) * r[:, 3]) * (1.0 - c['dome'] * u ** 2 * (1.0 - rim)), 2.0 * r[:, 4] - 1.0, there & (away < radius)


def beds():
    """The tops of the solids that grass grows on: (x0, y0, x1, y1, height), the terraces of the orchard and the mound over the cellar (art/church/under.py)."""
    b = spec.BELLSTAIR
    x0, x1, y0, y1 = b['room']
    w = b['wall']
    return [(o['x0'], o['y0'], o['x1'], o['y1'], o['top']) for o in spec.ORCHARD] + [(x0 - w, b['landing'][1], x1 + w, y1 + w, b['roof'] + 0.47)]


def tufts(t, blds, floor, things, doors=()):
    """Every tuft of the island (Tufts). `floor`: the drawn triangles of the ground, `things`: the drawn triangles that are not the ground, `doors`: (x, y, nx, ny), the middle of each door and its way out."""
    g = L.GRASS
    per = g['per']
    r = draws('tuft', per, 6)
    j, i = np.mgrid[0:r.shape[0], 0:r.shape[1]]
    s = g['square'] / per
    order = (BAYER[j % 4, i % 4] + r[..., 2]) / 16.0
    x, y = (T.X0 + (i + r[..., 0]) * s).ravel(), (T.Y0 + (j + r[..., 1]) * s).ravel()
    keep = (x < T.X1 - T.RES) & (y < T.Y1 - T.RES)
    cells = np.stack([(j // per).ravel(), (i // per).ravel()], axis=1)
    x, y, order, r, cells = x[keep], y[keep], order.ravel()[keep], r.reshape(-1, 6)[keep], cells[keep]

    # ---- the ground: its kind, how near its edges are, its slope
    kinds = G.kinds(t)
    texel = L.GROUND['texel']
    grass = kinds == G.KIND['grass']
    inside = distance_transform_edt(grass) * texel - distance_transform_edt(~grass) * texel       # metres from the nearest edge, over 0 in the grass

    def at(field, cell):
        """A field of square cells read at the tufts, between its four nearest middles."""
        return map_coordinates(np.asarray(field, float), ((y - T.Y0) / cell - 0.5, (x - T.X0) / cell - 0.5), order=1, mode='nearest')

    edge = at(inside, texel)
    H = t['Hc']
    z = T.surface(H, x, y)
    e = 0.25
    fall = np.stack([T.surface(H, x - e, y) - T.surface(H, x + e, y), T.surface(H, x, y - e) - T.surface(H, x, y + e), np.full(len(x), 2 * e)], axis=1)
    normal = fall / np.linalg.norm(fall, axis=1, keepdims=True)
    clear = distance_transform_edt(~covered(t, near_grass(things, inside))) * g['cover']['cell']
    from_things = at(clear, g['cover']['cell'])
    on_bed = np.zeros(len(x), bool)
    for x0, y0, x1, y1, top in beds():
        m = g['bed']
        on = (x > x0 + m) & (x < x1 - m) & (y > y0 + m) & (y < y1 - m)
        z[on], normal[on], on_bed[on] = top, (0.0, 0.0, 1.0), True
    hole = np.zeros(H.shape, bool)
    hole |= t['hole']
    cliffs = t['cliffs']['cells']
    hole[:cliffs.shape[0], :cliffs.shape[1]] |= cliffs
    iy, ix = ((y - T.Y0) / T.RES).astype(int), ((x - T.X0) / T.RES).astype(int)
    fits = (edge > g['edge']) & (normal[:, 2] > math.cos(math.radians(g['slope']))) & (z > g['above']) & (from_things > g['thing']) & ~hole[iy, ix] & t['land'][iy, ix]
    fits = (fits | on_bed) & ~shapely.contains_xy(kept_clear(t, blds, list(doors) + list(g['doors'])), x, y)

    # ---- how thick and how high: in patches, at the foot of rock and walls, along the edges, low beside a way
    noise = gaussian_filter(np.random.default_rng(g['seed']).standard_normal(H.shape), g['patch'] / T.RES)
    patch = np.clip(0.5 + noise / (3.0 * noise.std()), 0.0, 1.0)
    patch = map_coordinates(patch, ((y - T.Y0) / T.RES, (x - T.X0) / T.RES), order=1)
    near = distance_transform_edt(~np.isin(kinds, (G.KIND['rock'], G.KIND['wall']))) * texel
    foot = np.exp(-np.minimum(np.maximum(at(near, texel), 0.0), np.maximum(from_things - g['thing'], 0.0)) / g['foot'])
    foot[on_bed] = 0.0
    rim = np.where(on_bed, 0.0, np.exp(-np.maximum(edge, 0.0) / g['rim']['fall']))
    dx, dy, tall, tone, there = clumps(x, y, patch, foot, rim)
    down = np.gradient(gaussian_filter(inside, 1.0), texel)                                     # (along y, along x): away from the edge, into the grass
    dx, dy = dx - g['rim']['lean'] * rim * at(down[1], texel), dy - g['rim']['lean'] * rim * at(down[0], texel)
    ways = unary_union([LineString(w['p']).buffer(w['w'] / 2) for w in t['ways']])
    beside = np.full(len(x), 99.0)
    beside[fits] = shapely.distance(shapely.points(x[fits], y[fits]), ways)
    trodden = np.where(on_bed, 0.0, 1.0 - np.clip(beside / g['trodden'], 0.0, 1.0))             # 1 at the edge of a way, 0 past its reach
    h = g['height']
    height = (h['low'] + (h['high'] - h['low']) * patch + h['foot'] * foot) * tall * (1.0 - h['trodden'] * trodden) * (0.85 + 0.3 * r[:, 3])
    ears = r[:, 4] < g['ears'] * patch * (1.0 - trodden)
    radius = np.where(on_bed, g['radius'], np.clip(np.minimum(edge + g['edge_reach'], from_things), g['least_radius'], g['radius']))
    p = np.flatnonzero(fits & there & (r[:, 5] < g['full']))
    drawn = on_floor(floor, x[p], y[p], z[p])
    ok = on_bed[p] | (np.abs(drawn - z[p]) < g['off'])
    z[p] = np.where(on_bed[p], z[p], drawn)
    p = p[ok]
    reach, least = g['alone']
    p = p[cKDTree(np.c_[x[p], y[p]]).query_ball_point(np.c_[x[p], y[p]], reach, return_length=True) > least]     # (each counts itself)
    grown = Tufts(np.stack([x, y, z - g['sink']], axis=1)[p], normal[p], np.clip(height, *h['limits'])[p], radius[p], np.arctan2(dy, dx)[p], np.hypot(dx, dy)[p], order[p],
                  tone[p], ears[p], on_bed[p], np.zeros(len(p), bool), (r[p, 3] * (1 << 24)).astype(np.uint32), cells[p])
    every = Tufts(*(np.concatenate(both) for both in zip(grown, joints(things), rim_of(t, blds, things, list(doors) + list(g['doors'])))))
    return Tufts(*(a[np.lexsort((every.order, every.square[:, 1], every.square[:, 0]))] for a in every))


def on_paving(p, z, rng, things, g, wild):
    """Tufts by hand on level paving at the places `p` (n, 2), clear of what is drawn on it: `g` their radius and heights (land.GRASS joints, rim_of)."""
    tri = np.asarray(things, float)
    lo, hi = p.min(axis=0) - 1.0, p.max(axis=0) + 1.0
    low = tri[(tri[..., 2].max(axis=1) > z + 0.08) & (tri[..., 2].min(axis=1) < z + 1.0)][..., :2]
    low = low[((low.max(axis=1) > lo) & (low.min(axis=1) < hi)).all(axis=1)]
    lines = shapely.union_all(shapely.linestrings(np.concatenate([low, low[:, :1]], axis=1)))
    p = p[shapely.distance(shapely.points(p), lines) > g['radius'] + 0.05] if len(low) else p
    n = len(p)
    size = L.GRASS['square']
    return Tufts(np.c_[p, np.full(n, z + g.get('up', 0.0))], np.tile((0.0, 0.0, 1.0), (n, 1)), rng.uniform(*g['height'], n), np.full(n, g['radius']), rng.uniform(0, 2 * math.pi, n),
                 rng.uniform(0.0, 0.3, n), rng.random(n), rng.uniform(-1, 1, n), np.zeros(n, bool), np.ones(n, bool), np.full(n, wild), rng.integers(1 << 24, size=n).astype(np.uint32),
                 np.stack([(p[:, 1] - T.Y0) // size, (p[:, 0] - T.X0) // size], axis=1).astype(int))


def rim_of(t, blds, things, doors):
    """The tufts at the rim of the church square (land.GRASS rim_of): in clumps along the edge of its paving, none in a way, before a door, in a house or at a find, and only where the
    ground is still level with the square."""
    g, rng = L.GRASS['rim_of'], seeded(L.GRASS['seed'], 'rim')
    (cx, cy), r = L.PAVED['church']
    places = []
    for k in range(int(2 * math.pi * r / g['every'])):
        middle, some, off = k * g['every'] / r, int(rng.integers(*g['tufts'])), rng.normal(0.0, 1.0, (g['tufts'][1], 2))
        if rng.random() < g['gap']:
            continue
        for along, across in off[:some]:
            a, out = middle + g['spread'] * along / r, r - g['at'] + g['wander'] * np.clip(across, -1.0, 1.0)
            places.append((cx + out * math.cos(a), cy + out * math.sin(a)))
    p = np.array(places)
    level = np.abs(T.surface(t['Hc'], p[:, 0], p[:, 1]) - spec.CHURCH_Z) < g['level']
    p = p[level & ~shapely.contains_xy(kept_clear(t, blds, doors), p[:, 0], p[:, 1])]
    return on_paving(p, spec.CHURCH_Z, rng, things, g, False)


def on_floor(floor, x, y, z):
    """The height of the drawn ground at each point: of the triangles over it in the plan, the one nearest to `z`; infinite where none is drawn. The mesh of the ground merges the
    squares of the grid, so it lies a few centimetres off the heights."""
    tri = np.asarray(floor, float)
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    tri, n = tri[np.abs(n[:, 2]) > 1e-9], n[np.abs(n[:, 2]) > 1e-9]
    i, k = shapely.STRtree(shapely.polygons(tri[..., :2])).query(shapely.points(x, y), predicate='intersects')
    height = tri[k, 0, 2] - ((x[i] - tri[k, 0, 0]) * n[k, 0] + (y[i] - tri[k, 0, 1]) * n[k, 1]) / n[k, 2]
    out = np.full(len(x), np.inf)
    first = np.lexsort((np.abs(height - z[i]), i))                      # by point, the nearest height first
    of, at = np.unique(i[first], return_index=True)
    out[of] = height[first][at]
    return out


def near_grass(things, inside):
    """The triangles of `things` that reach the grass: the others cannot stand on it, and walking them would take most of the time. `inside`: as in tufts."""
    tri = np.asarray(things, float)
    lo, hi = tri[..., :2].min(axis=1), tri[..., :2].max(axis=1)
    mid, reach = (lo + hi) / 2, np.linalg.norm(hi - lo, axis=1) / 2 + 1.5
    texel = L.GROUND['texel']
    iy, ix = np.clip(((mid[:, 1] - T.Y0) / texel).astype(int), 0, inside.shape[0] - 1), np.clip(((mid[:, 0] - T.X0) / texel).astype(int), 0, inside.shape[1] - 1)
    return tri[inside[iy, ix] > -reach]


def joints(things):
    """The tufts of the market square that stand in B only (land.GRASS joints): on the joints between its slabs, clear of what is drawn on it."""
    g, rng = L.GRASS['joints'], seeded(L.GRASS['seed'], 'joints')
    x0, y0, x1, y1 = L.PAVED['square']
    z = spec.SQUARE_Z
    places = []
    for _ in range(g['patches']):
        px, py = rng.uniform(x0 + g['inset'], x1 - g['inset']), rng.uniform(y0 + g['inset'], y1 - g['inset'])
        for _ in range(int(rng.integers(*g['tufts']))):
            row = round((py + rng.normal(0.0, g['spread'][1]) - y0) / g['course'])
            places.append((px + rng.normal(0.0, g['spread'][0]), y0 + row * g['course']))
    p = np.array(places)
    ok = (p > (x0 + g['radius'], y0 + g['radius'])).all(axis=1) & (p < (x1 - g['radius'], y1 - g['radius'])).all(axis=1) & (np.abs(p[:, 0] - spec.HALL['c'][0]) > g['axis'])
    return on_paving(p[ok], z, rng, things, g, True)
